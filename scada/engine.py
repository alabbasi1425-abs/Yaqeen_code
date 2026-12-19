"""SCADA engine: one region's circuit with operable breakers, fault injection and the AI controller.

Everything shown by the panel is computed here from the grid_sim circuit model (power flow,
fault current, IDMT relay time, frequency response) and from the trained AI controller.
Three operating modes for the AI: off (manual), advisory (it proposes, the operator approves),
auto (it acts). Simulation time advances only when the panel calls step().

Layout: GEN -> 380 kV line -> CB1 -> bulk transformer -> 132 kV line -> CB2 -> distribution
transformer -> 13.8 kV bus -> CB3 -> feeder zones A,B,C,D (2 sections each) with sectionalizing
switches S1,S2,S3 between zones -> TIE (normally open) to a neighbouring feeder.
ASSUMED (not measured): 2,500 consumers per zone, neighbouring feeder at 0.97 pu, the AI
timing constants in ai_controller.ASSUMPTIONS, crew times from the calibrated outage model.
"""
import csv
import datetime
import math
import os
import time
import numpy as np
from grid_sim import network, outages, frequency, ai_controller as A
from grid_sim import section_transfer as ST
from grid_sim.regions import REGIONS, REGION_NAMES

N_ZONES = 4
CUST_PER_ZONE = 2500
LV_CUSTOMERS = 250
ZONE_NAMES = ["A", "B", "C", "D"]
SWITCHES = ["CB1", "CB2", "CB3", "S1", "S2", "S3", "TIE"]
TIE_V = 0.97
SUSTAINED_S = 300.0
OVERLOAD_PU = 1.15
OVERLOAD_HOLD_S = 30.0
# Section transfer (grid_sim.section_transfer). ASSUMPTIONS, no published value:
ALT_LOAD_SHARE = 0.2      # load of the neighbouring feeder as a share of its thermal limit
CRITICAL_SHARE = 0.01     # critical customers (hospital, water, telecom) share of each zone (class table of grid_sim.load_management)
_CONTROLLERS = {}


def controller(region):
    if region not in _CONTROLLERS:
        _CONTROLLERS[region] = A.AIController(region, n_train=6000)
    return _CONTROLLERS[region]


class Scada:
    def __init__(self, region="Jazan", seed=1):
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.history_path = None          # set by the server: every log line is also appended to this CSV with its date
        self.load_region(region)

    # ------------------------------------------------------------ setup
    def load_region(self, region):
        self.region = region
        self.ctrl = controller(region)
        self.plant = self.ctrl.plant
        self.ch = self.plant.ch
        self.kb = self.plant.kb
        self.t = 0.0
        self.sw = {k: True for k in SWITCHES}; self.sw["TIE"] = False
        self.fault = None                 # dict(kind, node, zone, rf, transient, active, i_fault_a, v_sag_pu)
        self.upstream_loss = False
        self.load_mode = "auto"; self.load_manual = 1.0
        self.load_factor = 1.0            # load transfer / shedding multiplier
        self.ai_mode = "auto"
        self.tie_available = True
        self.queue = []                   # scheduled actions: dict(t, action, text, source)
        self.advice = None                # pending plan in advisory mode
        self.log = []; self.alarms = []
        self.out_since = {z: None for z in range(N_ZONES)}
        self.lv_out_since = None
        self.saifi_cust = 0.0; self.saidi_cm = 0.0; self.maifi_cust = 0.0
        self.freq_event = None            # dict(t0, series, nadir, shed)
        self.overload_timer = 0.0
        self.crew = None                  # dict(eta_t, zone_hint, note)
        self.history = []
        self.fpi = False                  # fault passage indicators at the sectionalizers (zone read directly)
        self.live = False                 # True: head current / bus voltage come from an external plant (Simulink)
        self.ext = None                   # last external measurement: dict(sid, i_head_a, v_bus_pu, wall)
        self.awaiting = None              # wall time since which a protection decision waits for the plant
        self.cal = outages.calibration(region)
        self.last_transfer = None
        self._note("INFO", f"Region {region} loaded. Normal configuration.")
        self._tick_measure()

    def reset(self):
        self.load_region(self.region)

    # ------------------------------------------------------------ helpers
    def _note(self, level, text):
        self.log.append(dict(t=round(self.t, 1), level=level, text=text))
        if level in ("ALARM", "WARN"):
            self.alarms.append(dict(t=round(self.t, 1), level=level, text=text))
        self.log = self.log[-300:]; self.alarms = self.alarms[-60:]
        if self.history_path:
            try:
                new = not os.path.exists(self.history_path)
                with open(self.history_path, "a", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    if new:
                        w.writerow(["date_time", "region", "sim_time_s", "level", "text"])
                    w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), self.region, round(self.t, 1), level, text])
            except OSError:
                pass

    def scale_now(self):
        if self.load_mode == "manual":
            base = self.load_manual
        else:
            hour = (12.0 + self.t / 3600.0) % 24.0
            base = 0.95 + 0.30 * math.sin(2 * math.pi * (hour - 9.0) / 24.0)
        return base * self.load_factor

    def _reach(self):
        main_ok = self.sw["CB1"] and self.sw["CB2"] and not self.upstream_loss
        s = {1: self.sw["S1"], 2: self.sw["S2"], 3: self.sw["S3"]}
        reach_main, reach_tie = [], []
        for z in range(N_ZONES):
            reach_main.append(main_ok and self.sw["CB3"] and all(s[k] for k in range(1, z + 1)))
            reach_tie.append(self.tie_available and self.sw["TIE"] and all(s[k] for k in range(z + 1, N_ZONES)))
        return main_ok, reach_main, reach_tie

    # ------------------------------------------------------------ live link to an external plant
    def state_id(self):
        sw = "".join("1" if self.sw[k] else "0" for k in SWITCHES)
        f = self.fault
        fs = f"{f['node']}@{round(f['rf'], 3)}" if (f and f["active"] and f["kind"] == "feeder") else "-"
        return f"{sw}|{fs}|{int(self.upstream_loss)}|{int(self.tie_available)}|{round(self.scale_now() * 20) / 20:.2f}"

    def _ext_ok(self):
        return self.ext is not None and self.ext["sid"] == self.state_id()

    def live_enable(self, on):
        self.live = bool(on)
        if not on:
            self.awaiting = None
        self._note("INFO", "LIVE LINK " + ("ENABLED: measurements come from the external plant model (Simulink)." if on else "DISABLED: internal Python circuit model."))

    def live_commands(self):
        f = self.fault
        feeder = bool(f and f["active"] and f["kind"] == "feeder")
        return dict(live_enabled=self.live, sid=self.state_id(), t=round(self.t, 1), region=self.region,
                    switches=dict(self.sw), tie_available=self.tie_available, upstream_loss=self.upstream_loss,
                    load_scale=round(round(self.scale_now() * 20) / 20, 2),
                    fault=dict(node=f["node"], zone=f["zone"], rf_ohm=f["rf"]) if feeder else None,
                    rated_a=round(self.plant.rated, 1))

    def live_ingest(self, m):
        self.ext = dict(sid=str(m["sid"]), i_head_a=float(m["i_head_a"]), v_bus_pu=float(m["v_bus_pu"]), wall=time.time())
        if self.awaiting is not None and self._ext_ok():
            self.awaiting = None
            self._protection(); self._outage_tracking()

    def supply(self):
        _, rm, rt = self._reach()
        return ["main" if rm[z] else ("tie" if rt[z] else None) for z in range(N_ZONES)]

    # ------------------------------------------------------------ protection
    def _protection(self):
        """Fault energized from a source trips that source's breaker (sectionalizers do not interrupt)."""
        for _ in range(3):
            f = self.fault
            if not f or not f["active"] or f["kind"] != "feeder":
                return
            _, rm, rt = self._reach()
            z = f["zone"]
            if rm[z] and self.live:
                if not self._ext_ok():
                    if self.awaiting is None:
                        self.awaiting = time.time()
                    return                                # time stands still until the plant reports this state
                self.awaiting = None
                f["i_fault_a"] = self.ext["i_head_a"]; f["v_sag_pu"] = self.ext["v_bus_pu"]; f["measured"] = True
                pickup = network.RELAY_PICKUP_FACTOR * self.plant.rated
                if f["i_fault_a"] < pickup:
                    if not f.get("below_pickup_noted"):
                        f["below_pickup_noted"] = True
                        self._note("WARN", f"Plant reports head current {f['i_fault_a']:.0f} A, below relay pickup {pickup:.0f} A: no trip.")
                    return
            if rm[z]:
                self._trip("CB3", "feeder fault in zone " + ZONE_NAMES[z])
            elif rt[z]:
                self._trip("TIE", "feeder fault in zone " + ZONE_NAMES[z] + " (tie supply)")
            else:
                return

    def _trip(self, sw, why):
        f = self.fault
        pickup = network.RELAY_PICKUP_FACTOR * self.plant.rated
        trip_s = network.idmt_time_s(f["i_fault_a"], pickup) + network.BREAKER_TIME_S if f else 0.1
        self.sw[sw] = False
        self._note("ALARM", f"{sw} TRIPPED by protection: {why}. Fault current {f['i_fault_a']:.0f} A, "
                            f"bus voltage {f['v_sag_pu']:.2f} pu, trip time {trip_s:.2f} s.")
        if f["transient"]:
            f["active"] = False                       # arc extinguishes while de-energized
            self._note("INFO", "Fault cleared itself after de-energizing (transient). Supply is still off until a breaker is closed.")
        self._on_trip(sw)

    def _on_trip(self, sw):
        f = self.fault
        if self.ai_mode == "off":
            self._note("INFO", "AI is OFF: operator action required (reclose, isolate, dispatch crew).")
            return
        was_retrip = f is not None and f.get("fdir_done")
        diag = f.get("diag") if f else None
        if not diag:
            if f.get("measured"):
                # The controller was trained on fault voltages expressed against a 1.0 pu source (grid_sim.primary_signature);
                # an external plant reports volts against its own source set point (V_SRC = 1.04 pu), so we express the
                # measured bus voltage relative to that source before the classifier sees it. Measured on 40 faults in
                # Jazan this restores zone accuracy from 30% to 65% (see simulink/ZONE_SWEEP.md).
                diag = A.diagnose_measured(self.ctrl, f["i_fault_a"] / self.plant.rated, f["v_sag_pu"] / A.network.V_SRC, scale=self.scale_now())
                diag["source"] = "plant"
            else:
                diag = A.diagnose(self.ctrl, "feeder", node=f["node"], rf_ohm=f["rf"], scale=self.scale_now(), storm=0.0, wind=5.0, rng=self.rng)
            if self.fpi and diag["class_idx"] <= 3 and self.rng.random() < 0.95:
                diag.update(zone=f["zone"], class_idx=f["zone"], class_name=A.CLASSES[f["zone"]], confidence=1.0, source="indicators")
                self._note("AI", f"Fault passage indicators place the fault in zone {ZONE_NAMES[f['zone']]}.")
            f["diag"] = diag
            self._note("AI", f"Diagnosis: {diag['class_name']} (confidence {diag['confidence']:.2f}); "
                             f"fault {'likely transient' if diag['transient'] else 'judged permanent'}. "
                             f"Measured{' by the plant model' if diag.get('source') == 'plant' else ''}: head current {diag['i_head_a']:.0f} A, bus {diag['v_bus_pu']:.2f} pu.")
        if was_retrip:
            self._note("AI", "Re-trip after isolation: the fault is not where the AI placed it. Holding; crew patrols the full feeder.")
            self._schedule_crew(zone_hint=None, wrong=True)
            return
        if f.get("planned"):
            return
        f["planned"] = True
        plan = self._plan(diag)
        if self.ai_mode == "advisory":
            self.advice = plan
            self._note("AI", "Plan proposed (advisory mode). Waiting for operator approval.")
        else:
            self._enqueue(plan)

    # ------------------------------------------------------------ AI plan
    def _crew_minutes(self, zone_hint, wrong=False):
        D = float(outages.sustained_duration(self.rng, self.cal["mean_min"]["primary_fault"], 1)[0])
        loc = D * A.ASSUMPTIONS["s_loc"]; rest = D - loc; Z = A.ASSUMPTIONS["n_zones"]
        if zone_hint is None:
            return D if not wrong else rest + loc * (1 + 1.0 / Z)
        if self.fault and zone_hint == self.fault["zone"]:
            return rest + loc / Z
        return rest + loc * (1 + 1.0 / Z)

    def _transfer_plan(self, zp):
        """Which zones below the fault the tie feeder can take, from its spare capacity and the voltage band.
        Curtailment is not modelled in the panel (it would change the customer count), so it is switched off here."""
        zone_mva = math.sqrt(3) * ST.V_LL_KV * self.plant.rated / 1000.0 * self.scale_now() / N_ZONES
        mk = lambda: ST.Section(zone_mva, CUST_PER_ZONE, CRITICAL_SHARE, r_ohm=0.30, x_ohm=0.60)
        feeder = ST.Feeder([mk() for _ in range(N_ZONES)])
        alt_zone = ST.S_LIMIT_MVA * ALT_LOAD_SHARE / N_ZONES
        alt = ST.Feeder([ST.Section(alt_zone, CUST_PER_ZONE, CRITICAL_SHARE, r_ohm=0.30, x_ohm=0.60) for _ in range(N_ZONES)])
        pl = ST.plan_transfer(feeder, alt, zp, allow_curtailment=False)
        self.last_transfer = dict(fault_zone=ZONE_NAMES[zp], restored=[ZONE_NAMES[i] for i in pl.restored],
                                  transferred_mva=round(pl.transferred_mva, 2), spare_mva=round(ST.spare_capacity_mva(alt), 2),
                                  end_voltage_pu=round(pl.end_voltage_pu, 3), no_transfer_reason=None)
        if not pl.restored:
            # why even the smallest block (the zone next to the tie) does not fit: capacity first, then the voltage band
            spare = ST.spare_capacity_mva(alt)
            v_try = ST.alt_end_voltage_pu(alt, [ST.Section(zone_mva, 0, r_ohm=0.30, x_ohm=0.60)])
            if zone_mva > spare:
                why = f"zone load {zone_mva:.1f} MVA exceeds the spare capacity {spare:.1f} MVA"
            else:
                why = (f"zone load {zone_mva:.1f} MVA would pull the end voltage of the tie feeder to {v_try:.3f} pu, "
                       f"outside the {ST.V_BAND[0]:.2f}-{ST.V_BAND[1]:.2f} pu band (spare capacity {spare:.1f} MVA)")
            self.last_transfer["no_transfer_reason"] = why
        return pl

    def _plan(self, diag):
        steps = []; Aas = A.ASSUMPTIONS
        zp = diag["zone"]
        if diag["transient"]:
            steps.append(dict(dt=1.5, action=("close", "CB3"), text="Auto-reclose CB3 (AI judged the fault transient)", cond="always"))
        t_iso = Aas["t_isolate_min"] * 60.0
        if zp is not None:
            up = f"S{zp}" if zp >= 1 else None
            dn = f"S{zp + 1}" if zp <= 2 else None
            for sw in (up, dn):
                if sw:
                    steps.append(dict(dt=t_iso, action=("open", sw), text=f"Isolate zone {ZONE_NAMES[zp]}: open {sw}", cond="fault"))
            if zp >= 1:
                steps.append(dict(dt=t_iso + 5, action=("close", "CB3"), text="Restore upstream zones: close CB3", cond="fault"))
            if zp <= 2:
                pl = self._transfer_plan(zp)
                lt = self.last_transfer
                if pl.restored:
                    first = pl.restored[0]
                    if first > zp + 1:       # part of the block does not fit: cut it off at S<first> so the tie feeds only what it can carry
                        steps.append(dict(dt=t_iso + 8, action=("open", f"S{first}"), text=f"Section transfer: open S{first} so the tie feeder carries only zones {ZONE_NAMES[first]}-{ZONE_NAMES[-1]}", cond="fault"))
                    names = "-".join([ZONE_NAMES[first], ZONE_NAMES[-1]]) if first < N_ZONES - 1 else ZONE_NAMES[first]
                    steps.append(dict(dt=t_iso + 10, action=("close", "TIE"),
                                      text=f"Restore zones {names} from the tie feeder: close TIE (spare {lt['spare_mva']:.1f} MVA, transfers {lt['transferred_mva']:.1f} MVA, end voltage {lt['end_voltage_pu']:.3f} pu)", cond="fault"))
                else:
                    self._note("WARN", f"Section transfer: the tie feeder cannot take any zone ({lt['no_transfer_reason']}). TIE stays open.")
        steps.append(dict(dt=0.0, action=("crew", zp), text="Dispatch crew to zone " + (ZONE_NAMES[zp] if zp is not None else "?"), cond="always"))
        return steps

    def _enqueue(self, plan):
        for p in plan:
            if p["action"][0] == "crew":
                self._schedule_crew(zone_hint=p["action"][1])
            else:
                self.queue.append(dict(t=self.t + p["dt"], action=p["action"], text=p["text"], source="AI", cond=p["cond"]))
        self.queue.sort(key=lambda q: q["t"])

    def _schedule_crew(self, zone_hint, wrong=False, manual=False):
        mins = self._crew_minutes(zone_hint, wrong)
        self.crew = dict(eta_t=self.t + mins * 60.0, zone_hint=zone_hint, minutes=mins)
        self._note("INFO", f"Crew dispatched{' (operator)' if manual else ''}; estimated repair {mins:.0f} min "
                           f"({'zone patrol' if zone_hint is not None and not wrong else 'full feeder patrol'}).")

    def approve(self):
        if self.advice:
            self._enqueue(self.advice); self._note("INFO", "Operator approved the AI plan."); self.advice = None

    # ------------------------------------------------------------ operator commands
    def operate(self, sw, close, source="OPERATOR"):
        if sw not in self.sw:
            raise ValueError("unknown switch")
        if self.sw[sw] == close:
            return
        self.sw[sw] = close
        self._note("CMD", f"{source}: {sw} {'CLOSED' if close else 'OPENED'}")
        self._protection()
        self._outage_tracking()

    def inject(self, kind, node=6, rf=2.0, transient=True):
        if self.fault and self.fault["active"]:
            raise ValueError("a fault is already present; repair it first")
        scale = self.scale_now()
        if kind == "feeder":
            node = int(node); zone = (node - 1) // 2
            ih, vb = self.plant.primary_signature(node, rf, scale)
            self.fault = dict(kind="feeder", node=node, zone=zone, rf=float(rf), transient=bool(transient), active=True,
                              i_fault_a=ih * self.plant.rated, v_sag_pu=vb)
            self._note("ALARM", f"FAULT on feeder section {node} (zone {ZONE_NAMES[zone]}), {'transient' if transient else 'permanent'} (truth hidden from the AI).")
            self._protection()
            self._outage_tracking()
        elif kind == "lv":
            self.fault = dict(kind="lv", node=0, zone=2, rf=0.0, transient=False, active=True, i_fault_a=0.0, v_sag_pu=1.0)
            self.lv_out_since = self.t
            self._note("ALARM", f"LV fault at a distribution transformer: {LV_CUSTOMERS} consumers out.")
            if self.ai_mode != "off":
                d = A.diagnose(self.ctrl, "lv", scale=scale, rng=self.rng)
                self._note("AI", f"Diagnosis: {d['class_name']} (confidence {d['confidence']:.2f}). Crew sent straight to the transformer.")
                mins = float(outages.sustained_duration(self.rng, self.cal["mean_min"]["secondary_fault"], 1)[0]) * (1 - A.ASSUMPTIONS["crew_gain"])
                self.crew = dict(eta_t=self.t + mins * 60.0, zone_hint=None, minutes=mins)
                self._note("INFO", f"Crew dispatched; estimated repair {mins:.0f} min.")
        elif kind == "upstream":
            self.upstream_loss = True
            self.fault = dict(kind="upstream", node=0, zone=0, rf=0.0, transient=False, active=True, i_fault_a=0.0, v_sag_pu=0.0)
            self._note("ALARM", "LOSS OF SUPPLY from upstream (132 kV / bulk). All zones dead.")
            if self.ai_mode != "off":
                d = A.diagnose(self.ctrl, "upstream", scale=scale, rng=self.rng)
                self._note("AI", f"Diagnosis: {d['class_name']} (confidence {d['confidence']:.2f}).")
                if self.rng.random() < A.ASSUMPTIONS["a_alt"]:
                    self.queue.append(dict(t=self.t + 240.0, action=("alt", None), text="Transfer to alternative source", source="AI", cond="always"))
                    self._note("AI", "Alternative source available: transfer in 4 min.")
                else:
                    mins = float(outages.sustained_duration(self.rng, self.cal["mean_min"]["upstream_trip"], 1)[0])
                    self.crew = dict(eta_t=self.t + mins * 60.0, zone_hint=None, minutes=mins)
                    self._note("AI", f"No alternative source. Utility restoration estimated {mins:.0f} min.")
        else:
            raise ValueError("unknown fault kind")

    def trip_generator(self, loss=0.1):
        sim = frequency.simulate(float(loss))
        self.freq_event = dict(t0=self.t, t=np.asarray(sim["t"]), f=np.asarray(sim["f"]), nadir=sim["nadir_hz"], f_ss=sim["f_ss_hz"],
                               shed=sim["shed_pu"], stages=sim["stages"])
        d = A.diagnose(self.ctrl, "generation", scale=self.scale_now(), rng=self.rng, loss=float(loss)) if self.ai_mode != "off" else None
        self._note("ALARM", f"GENERATION LOSS of {100*loss:.0f}% of system load. Nadir {sim['nadir_hz']:.2f} Hz, settling {sim['f_ss_hz']:.2f} Hz, UFLS shed {sim['shed_pu']:.2f} pu.")
        if d:
            self._note("AI", f"Diagnosis: {d['class_name']} (confidence {d['confidence']:.2f}); no feeder action needed.")

    def repair(self):
        if not self.fault:
            return
        self._note("CMD", "OPERATOR: fault repaired / cleared")
        self.fault["active"] = False
        if self.fault["kind"] == "upstream":
            self.upstream_loss = False
        if self.fault["kind"] == "lv":
            self._lv_restore()
        self.crew = None
        self.fault = None

    def dispatch_crew(self, zone=None):
        self._schedule_crew(zone_hint=zone, manual=True)

    def normalize(self, source="OPERATOR"):
        for k in ("S1", "S2", "S3", "CB1", "CB2"):
            self.sw[k] = True
        self.sw["TIE"] = False
        self.sw["CB3"] = True
        self._note("CMD", f"{source}: return to normal configuration")
        self._protection()

    # ------------------------------------------------------------ simulation step
    def step(self, dt):
        dt = float(dt)
        if self.live and self.awaiting is not None:
            if time.time() - self.awaiting > 20.0:
                self._note("WARN", "External plant did not answer within 20 s: live link switched off, internal model used.")
                self.live = False; self.awaiting = None; self._protection()
            else:
                return self.snapshot()                # time stands still while waiting for the plant
        end = self.t + dt
        while self.t < end - 1e-9:
            soon = bool(self.queue) and min(q["t"] for q in self.queue) - self.t < 15.0
            h = min(end - self.t, 1.0 if soon else 10.0)
            self.t += h
            self._run_queue()
            self._crew_check()
            self._overload_check(h)
            self._outage_tracking()
            self._tick_measure()
        return self.snapshot()

    def _run_queue(self):
        due = [q for q in self.queue if q["t"] <= self.t]
        self.queue = [q for q in self.queue if q["t"] > self.t]
        for q in due:
            kind, arg = q["action"]
            fault_remains = bool(self.fault and (self.fault["active"] or self.fault["kind"] != "feeder"))
            all_supplied = all(s is not None for s in self.supply())
            if q["cond"] == "fault" and (not fault_remains) and all_supplied:
                continue
            if kind == "close":
                if arg == "CB3" and q["cond"] == "always":
                    self._note("AI", q["text"])
                    self.operate("CB3", True, source="AI")
                    f = self.fault
                    if f and f["active"] and f["kind"] == "feeder":
                        self._note("WARN", "Reclose failed: the fault is permanent. Lockout.")
                    elif f and not f["active"]:
                        self._note("INFO", "Reclose successful: supply restored (momentary interruption).")
                        self.fault = None; self.queue = [x for x in self.queue if x["cond"] != "fault"]; self.crew = None
                else:
                    self._note("AI", q["text"])
                    if self.fault is not None:
                        self.fault["fdir_done"] = True
                    self.operate(arg, True, source="AI")
            elif kind == "open":
                self._note("AI", q["text"]); self.operate(arg, False, source="AI")
            elif kind == "xfer":
                self._note("AI", q["text"]); self.load_factor = 0.7; self.operate("CB3", True, source="AI")
            elif kind == "alt":
                self._note("AI", q["text"]); self.upstream_loss = False; self.fault = None; self.crew = None

    def _crew_check(self):
        if self.crew and self.t >= self.crew["eta_t"]:
            self._note("INFO", "Crew has repaired the fault.")
            f = self.fault
            self.crew = None
            if f:
                f["active"] = False
                if f["kind"] == "upstream":
                    self.upstream_loss = False
                if f["kind"] == "lv":
                    self._lv_restore()
                self.fault = None
            self.queue = [q for q in self.queue if q["cond"] != "fault"]
            if self.ai_mode != "off" and (not all(self.sw[k] for k in ("S1", "S2", "S3", "CB3")) or self.sw["TIE"]):
                self.normalize(source="AI")

    def _lv_restore(self):
        if self.lv_out_since is not None:
            d = self.t - self.lv_out_since
            if d > SUSTAINED_S:
                self.saifi_cust += LV_CUSTOMERS; self.saidi_cm += d / 60.0 * LV_CUSTOMERS
            else:
                self.maifi_cust += LV_CUSTOMERS
            self.lv_out_since = None

    def _overload_check(self, h):
        if not self.sw["CB3"]:
            self.overload_timer = 0.0
            return
        m = self.meas
        if m["i_head_a"] > OVERLOAD_PU * self.plant.rated:
            self.overload_timer += h
            if self.overload_timer >= OVERLOAD_HOLD_S:
                self.sw["CB3"] = False; self.overload_timer = 0.0
                self._note("ALARM", f"CB3 OVERLOAD TRIP: head current {m['i_head_a']:.0f} A above {OVERLOAD_PU:.2f} x rated {self.plant.rated:.0f} A.")
                if self.ai_mode != "off":
                    d = A.diagnose(self.ctrl, "overload", scale=self.scale_now(), rng=self.rng)
                    self._note("AI", f"Diagnosis: {d['class_name']} (confidence {d['confidence']:.2f}). Transferring 30% of load to the neighbour, then reclosing.")
                    self.queue.append(dict(t=self.t + 120.0, action=("xfer", None), text="Load transfer 30% and reclose", source="AI", cond="always"))
        else:
            self.overload_timer = 0.0

    def _outage_tracking(self):
        sup = self.supply()
        for z in range(N_ZONES):
            if sup[z] is None and self.out_since[z] is None:
                self.out_since[z] = self.t
            elif sup[z] is not None and self.out_since[z] is not None:
                d = self.t - self.out_since[z]
                if d > SUSTAINED_S:
                    self.saifi_cust += CUST_PER_ZONE; self.saidi_cm += d / 60.0 * CUST_PER_ZONE
                else:
                    self.maifi_cust += CUST_PER_ZONE
                self.out_since[z] = None

    # ------------------------------------------------------------ measurements
    def _tick_measure(self, record=True):
        scale = self.scale_now()
        main_ok, rm, rt = self._reach()
        ch = self.ch; n = len(ch.z); kb = self.kb
        mask = np.zeros(n)
        for z in range(N_ZONES):
            if rm[z]:
                mask[kb + 2 * z + 1: kb + 2 * z + 3] = 1.0
        if rm[N_ZONES - 1]:
            mask[-1] = 1.0
        if main_ok:
            V, I_br, S = ch._solve_raw(scale, mask=mask)
            V = np.abs(V); i_a = np.abs(I_br) * network.i_base_a(13.8)
            for k in range(n):
                i_a[k] = abs(I_br[k]) * network.i_base_a(ch.kv[k])
        else:
            V = np.zeros(n); i_a = np.zeros(n)
        for z in range(N_ZONES):
            if not rm[z]:
                V[kb + 2 * z + 1: kb + 2 * z + 3] = 0.0; i_a[kb + 2 * z + 1: kb + 2 * z + 3] = 0.0
        if not rm[N_ZONES - 1]:
            V[-1] = 0.0; i_a[-1] = 0.0
        # tie-fed zones: separate sweep from the neighbouring feeder end
        tie_nodes = [2 * z + k for z in range(N_ZONES) if (not rm[z]) and rt[z] for k in (1, 2)]
        p_tie = 0.0
        if tie_nodes:
            order = sorted(tie_nodes, reverse=True)           # from the tie end inwards
            Sn = {k: scale * ch.s_total_pu * ch.load_w[kb + k] * (0.95 + 0.312j) for k in order}
            Vn = {k: TIE_V + 0j for k in order}
            for _ in range(60):
                Il = {k: np.conj(Sn[k] / Vn[k]) for k in order}
                cum = 0; Ibr = {}
                for k in reversed(order):                      # far end first
                    cum += Il[k]; Ibr[k] = cum
                prev = TIE_V + 0j
                for k in order:
                    zbr = ch.z[kb + min(k + 1, 8)]
                    prev = prev - zbr * Ibr[k]; Vn[k] = prev
            for k in order:
                V[kb + k] = abs(Vn[k]); i_a[kb + k] = abs(Ibr[k]) * network.i_base_a(13.8)
            p_tie = float(sum(np.real(Sn[k]) for k in order)) * network.SBASE
        head = float(i_a[ch.i_head_idx]) if rm[0] else 0.0
        src = "internal"
        if self.live and rm[0] and self._ext_ok():
            head = self.ext["i_head_a"]; V[kb] = self.ext["v_bus_pu"]; src = "plant"
        sup = self.supply()
        served = sum(CUST_PER_ZONE for s in sup if s) + (0 if self.lv_out_since is not None else 0)
        total = CUST_PER_ZONE * N_ZONES
        p_main = float(np.real(np.sum(S[np.asarray(mask) > 0]))) * network.SBASE if main_ok and mask.sum() > 0 else 0.0
        f = 60.0 + 0.004 * math.sin(self.t / 7.0)
        fe = self.freq_event
        if fe:
            tt = self.t - fe["t0"]
            if tt <= fe["t"][-1]:
                f = float(np.interp(tt, fe["t"], fe["f"]))
            elif tt <= fe["t"][-1] + 180:
                f = float(fe["f"][-1] + (60.0 - fe["f"][-1]) * (tt - fe["t"][-1]) / 180.0)
            else:
                self.freq_event = None
        names = list(ch.names)
        self.meas = dict(V=V, i_a=i_a, names=names, i_head_a=head, v_bus=float(V[kb]), p_mw=p_main + p_tie,
                         served_pct=100.0 * served / total, freq=f, scale=scale, sup=sup, main_ok=main_ok, src=src)
        if record:
            self.history.append(dict(t=round(self.t, 1), i_head=round(head, 1), v_bus=round(float(V[kb]), 4), freq=round(f, 4),
                                     p_mw=round(p_main + p_tie, 2), served=round(100.0 * served / total, 1)))
            self.history = self.history[-400:]

    # ------------------------------------------------------------ output
    def snapshot(self):
        self._tick_measure(record=False)
        m = self.meas; ch = self.ch
        total_c = CUST_PER_ZONE * N_ZONES
        nodes = []
        for i, nm in enumerate(m["names"]):
            nodes.append(dict(name=nm, kv=float(ch.kv[i]), v_pu=round(float(m["V"][i]), 4), v_kv=round(float(m["V"][i] * ch.kv[i]), 2),
                              i_a=round(float(m["i_a"][i]), 1)))
        sup = m["sup"]
        out_now_cust = sum(CUST_PER_ZONE for s in sup if s is None) + (LV_CUSTOMERS if self.lv_out_since is not None else 0)
        # include ongoing outages in running indices (only those already above 5 min)
        run_saifi = self.saifi_cust; run_cm = self.saidi_cm
        for z, t0 in self.out_since.items():
            if t0 is not None and self.t - t0 > SUSTAINED_S:
                run_saifi += CUST_PER_ZONE; run_cm += (self.t - t0) / 60.0 * CUST_PER_ZONE
        if self.lv_out_since is not None and self.t - self.lv_out_since > SUSTAINED_S:
            run_saifi += LV_CUSTOMERS; run_cm += (self.t - self.lv_out_since) / 60.0 * LV_CUSTOMERS
        f = self.fault
        return dict(
            region=self.region, regions=REGION_NAMES, t=round(self.t, 1), clock=self._clock(), switches=self.sw, supply=sup,
            nodes=nodes, rated_a=round(self.plant.rated, 1), i_head_a=round(m["i_head_a"], 1), loading_pct=round(100 * m["i_head_a"] / self.plant.rated, 1),
            v_bus=round(m["v_bus"], 4), freq=round(m["freq"], 4), p_mw=round(m["p_mw"], 2), load_scale=round(m["scale"], 3),
            served_pct=round(m["served_pct"], 1), customers_out=out_now_cust, total_customers=total_c,
            saifi=round(run_saifi / total_c, 4), saidi=round(run_cm / total_c, 3), maifi=round(self.maifi_cust / total_c, 4),
            baseline=dict(saifi=REGIONS[self.region]["saifi"], saidi=REGIONS[self.region]["saidi"]),
            fault=None if not f else dict(kind=f["kind"], node=f["node"], zone=f["zone"], active=f["active"], i_fault_a=round(f["i_fault_a"], 0),
                                          v_sag_pu=round(f["v_sag_pu"], 3), transient=f["transient"], ai=f.get("diag")),
            live=dict(enabled=self.live, synced=self._ext_ok(), awaiting=self.awaiting is not None, source=m.get("src", "internal"),
                      age_s=None if not self.ext else round(time.time() - self.ext["wall"], 1)),
            fpi=self.fpi, ai_mode=self.ai_mode, advice=[dict(dt=p["dt"], text=p["text"]) for p in (self.advice or [])],
            queue=[dict(in_s=round(q["t"] - self.t, 0), text=q["text"]) for q in self.queue],
            crew=None if not self.crew else dict(eta_min=round(max(self.crew["eta_t"] - self.t, 0) / 60.0, 1)),
            transfer=self.last_transfer, tie_available=self.tie_available, load_mode=self.load_mode, load_factor=self.load_factor,
            log=self.log[-60:], alarms=self.alarms[-12:], history=self.history[-240:],
            freq_event=None if not self.freq_event else dict(nadir=round(float(self.freq_event["nadir"]), 2), shed=round(float(self.freq_event["shed"]), 2)),
        )

    def _clock(self):
        s = int(12 * 3600 + self.t) % 86400
        return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"
