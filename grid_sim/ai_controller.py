"""AI controller closed on the circuit model: detect, classify, locate, act.

For every simulated event the circuit model (network.Chain) produces what the protection
and metering would see: head current, distribution-bus voltage, frequency deviation and
rate of change. Gradient-boosted classifiers learn, from simulated labelled events with
measurement noise, to answer three questions at the moment of the trip:
  1. what happened?   (feeder fault / LV fault / loss of supply upstream / overload / generation loss)
  2. where?           (which quarter of the feeder: zones A..D, between sectionalizers)
  3. will it clear by itself?  (transient or permanent -> permit auto-reclose or lock out)
The controller then acts (reclose, isolate and restore by switching, transfer load, send the
right crew), and the SERA indices are recomputed from what each customer actually
experienced under IEEE Std 1366 counting (an interruption counts only above 5 minutes).

What is MEASURED here (classification accuracy, localisation accuracy, transient recall) is
measured on events the model never saw in training, but the events come from OUR circuit
model and OUR assumptions about faults; it is not field performance.
What is ASSUMED is listed in ASSUMPTIONS below; each one is a scenario input.
"""
import math
import numpy as np
from scipy.optimize import brentq
from sklearn.ensemble import HistGradientBoostingClassifier
from . import network, outages, load_management, section_transfer
from .regions import REGIONS, REGION_NAMES

ASSUMPTIONS = dict(
    p_transient=0.70,        # share of feeder faults that clear by themselves (cited external range 60-90%)
    s_loc=0.40,              # share of a feeder-fault restoration spent finding the fault
    t_isolate_min=3.0,       # remote switching time after detection (< 5 min, so not a counted interruption)
    tie_mode="assumed",     # "assumed": a_tie below; "module": zones the tie can take from grid_sim.section_transfer (capacity and voltage check)
    alt_share=0.40,          # module mode: load of the neighbouring feeder as a share of its thermal limit (no published value)
    a_tie=0.50,              # probability a tie feeder with spare capacity exists to restore the downstream zones
    a_alt=0.30,              # probability an alternative source exists after an upstream trip
    a_load_transfer=0.50,    # probability a load transfer re-energises an overload trip within 5 minutes
    crew_gain=0.20,          # shorter restoration of an LV fault when the crew is sent straight to the transformer
    warn_action=0.50,        # share of early warnings that end in a pre-emptive action that prevents the fault
    n_zones=4,               # sectionalizers split the 8 feeder sections into 4 zones of 2 sections
    # reinforcement levers (all default off; scenario inputs, not measurements)
    p_fpi=0.0,               # share of feeder faults whose zone is read directly from fault passage indicators at the sectionalizers
    lv_auto=0.0,             # share of LV faults restored within 5 min by a self-resetting / remotely closable LV breaker
    gen_restore=0.0,         # share of under-frequency load shedding restored automatically within 5 min after frequency recovers
    lm_avail=0.0,            # share of overload / load-shedding events where priority load management works (remote load control exists)
)
CLASSES = ["feeder_zone_A", "feeder_zone_B", "feeder_zone_C", "feeder_zone_D",
           "lv_fault", "upstream_loss", "overload", "generation_loss"]
CAUSE_OF = {0: "primary_fault", 1: "primary_fault", 2: "primary_fault", 3: "primary_fault",
            4: "secondary_fault", 5: "upstream_trip", 6: "overload_trip", 7: "generation_shortfall"}
CAUSE_TO_CLASS = {"secondary_fault": 4, "upstream_trip": 5, "overload_trip": 6, "generation_shortfall": 7}
FEATURE_NAMES = ["i_head_pu_rated", "v_bus_pu", "df_hz", "rocof_hz_s", "pre_loading", "storm", "wind_ms"]
NOISE = dict(i_rel=0.03, v_abs=0.01, f_abs=0.02)   # CT 3%, VT 1%, frequency 0.02 Hz (ASSUMED)


class Plant:
    """Circuit side: cumulative impedances from the Chain, used to build event signatures."""
    def __init__(self, region):
        self.region = region
        self.ch = network.Chain(region)
        self.kb = self.ch.names.index("DIST_SUBSTATION_13.8kV")
        self.cum = np.cumsum(self.ch.z)
        self.z_bus = self.cum[self.kb]
        self.i_base = network.i_base_a(13.8)
        self.rated = network.rated_a(region)
        self.zbase13 = 13.8 ** 2 / network.SBASE
        w = self.ch.load_w[self.kb + 1: self.kb + 1 + network.N_FEEDER_NODES]
        zw = w.reshape(ASSUMPTIONS["n_zones"], -1).sum(axis=1)
        self.zone_w = zw / zw.sum()

    def primary_signature(self, node, rf_ohm, scale):
        """Fault at feeder section `node` (1..8) through fault resistance rf_ohm: (I_head/rated, V_bus)."""
        k = self.kb + node
        zf = self.cum[k] + rf_ohm / self.zbase13
        i_head_a = abs(1.0 / zf) * self.i_base
        v_bus = abs((zf - self.z_bus) / zf)
        return i_head_a / self.rated, v_bus

    def lv_signature(self, scale):
        """LV fault at the secondary: the referred current stays near load level."""
        zf = self.cum[-1]
        i = min(abs(1.0 / zf) * self.i_base, 4.0 * self.rated)
        sol = self.ch.solve(scale)
        return max(sol["i_head_a"], i * 0.1) / self.rated, 0.99


def compensation_sar(d_min):
    """Index of the SERA guaranteed-standard compensation for one unplanned interruption of d_min minutes, per consumer:
    nothing up to 3 hours, then SAR 50 plus SAR 50 for each further full hour [14] (our reading of the rule; the scope of the
    standard and the exact rounding are not verified). An index for comparing cases, not a payment forecast."""
    d = np.asarray(d_min, float)
    return np.where(d <= 180.0, 0.0, 50.0 + 50.0 * np.floor((d - 180.0) / 60.0))


def _draw_events(plant, n, rng, class_probs=None):
    """Simulate n events: draw class, location, fault resistance, load, weather, transient flag,
    and return the measurements the controller would see."""
    if class_probs is None:
        sh = {c: outages.CAUSES[c]["share"] for c in outages.CAUSES}
        class_probs = np.array([sh["primary_fault"] / 4] * 4 + [sh["secondary_fault"], sh["upstream_trip"],
                                                                 sh["overload_trip"], sh["generation_shortfall"]])
        class_probs = class_probs / class_probs.sum()
    cls = rng.choice(8, size=n, p=class_probs)
    scale = np.clip(rng.lognormal(0, 0.25, n), 0.4, 1.7)
    storm = (rng.random(n) < 0.10).astype(float)
    wind = rng.gamma(2, 3, n)
    rf = np.exp(rng.normal(np.log(2.0), 1.0, n))
    X = np.zeros((n, len(FEATURE_NAMES))); node = np.zeros(n, int)
    loading_cache = {}
    for i in range(n):
        c = cls[i]
        s = round(float(scale[i]), 2)
        if s not in loading_cache:
            loading_cache[s] = plant.ch.solve(s)["i_head_a"] / plant.rated
        pre = loading_cache[s]
        df, rocof = 0.0, 0.0
        if c <= 3:
            node[i] = 2 * c + rng.integers(1, 3)
            ih, vb = plant.primary_signature(node[i], rf[i], scale[i])
        elif c == 4:
            ih, vb = plant.lv_signature(scale[i])
        elif c == 5:
            ih, vb = 0.0, 0.0
        elif c == 6:
            ih = rng.uniform(1.15, 1.7); vb = rng.uniform(0.88, 0.95)
        else:
            ih = pre; vb = rng.uniform(0.95, 1.0)
            loss = rng.uniform(0.05, 0.25)
            df = -0.35 * loss / 0.1 * rng.uniform(1.0, 1.6) * 1.0
            rocof = -60.0 * loss / (2 * 4.0)
        ih = ih * (1 + NOISE["i_rel"] * rng.standard_normal())
        vb = vb + NOISE["v_abs"] * rng.standard_normal()
        df = df + NOISE["f_abs"] * rng.standard_normal()
        rocof = rocof + 0.02 * rng.standard_normal()
        X[i] = [ih, vb, df, rocof, pre, storm[i], wind[i]]   # fault resistance is NOT a feature: a relay cannot measure it
    return X, cls, node, storm, wind, rf


def _transient_prob(storm, wind, rf, a0):
    z = a0 + 1.0 * storm + 0.04 * wind - 0.30 * np.log(rf / 2.0)
    return 1.0 / (1.0 + np.exp(-z))


def _calibrate_transient(storm, wind, rf, target):
    return brentq(lambda a0: _transient_prob(storm, wind, rf, a0).mean() - target, -10, 10)


class AIController:
    """Three learned models: event class (+zone), transient vs permanent."""

    def __init__(self, region, seed=0, n_train=12000):
        self.region = region
        self.plant = Plant(region)
        rng = np.random.default_rng(seed)
        X, cls, node, storm, wind, rf = _draw_events(self.plant, n_train, rng)
        self.a0 = _calibrate_transient(storm, wind, rf, ASSUMPTIONS["p_transient"])
        trans = rng.random(n_train) < _transient_prob(storm, wind, rf, self.a0)
        self.clf = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.08, max_iter=150, random_state=seed)
        self.clf.fit(X, cls)
        m = cls <= 3
        self.tr = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.08, max_iter=120, random_state=seed)
        self.tr.fit(X[m], trans[m])

    def evaluate(self, seed=123, n=6000):
        """Held-out accuracy on events the models have not seen."""
        rng = np.random.default_rng(seed)
        X, cls, node, storm, wind, rf = _draw_events(self.plant, n, rng)
        trans = rng.random(n) < _transient_prob(storm, wind, rf, self.a0)
        pred = self.clf.predict(X)
        m = cls <= 3
        pt = self.tr.predict(X[m])
        out = dict(n=n, class_accuracy=float((pred == cls).mean()),
                   cause_accuracy=float(np.mean([CAUSE_OF[a] == CAUSE_OF[b] for a, b in zip(pred, cls)])),
                   zone_accuracy=float((pred[m] == cls[m]).mean()),
                   zone_within_one=float((np.abs(pred[m] - cls[m]) <= 1).mean()),
                   transient_accuracy=float((pt == trans[m]).mean()),
                   transient_recall=float(pt[trans[m]].mean()), permanent_recall=float((~pt[~trans[m]]).mean()))
        return out

    def control_events(self, n=20000, seed=7, equipped=True, early_warning_recall=0.0, oracle=False, ov=None):
        """Per-event outcome of the controller. Returns per-class mean (sustained count, minutes) per event,
        customer-weighted, plus the baseline (count 1, minutes = restoration draw)."""
        A = {**ASSUMPTIONS, **(ov or {})}
        rng = np.random.default_rng(seed)
        plant = self.plant
        X, cls, node, storm, wind, rf = _draw_events(plant, n, rng)
        trans = rng.random(n) < _transient_prob(storm, wind, rf, self.a0)
        pred = self.clf.predict(X)
        pred_tr = np.zeros(n, bool)
        pred_tr[cls <= 3] = self.tr.predict(X[cls <= 3])
        if oracle:                                                # perfect classifier: upper bound, shows what AI errors cost
            pred, pred_tr = cls.copy(), trans.copy()
        cal = outages.calibration(self.region)
        D = {c: outages.sustained_duration(rng, cal["mean_min"][c], n) for c in outages.CAUSES}
        zw = plant.zone_w; Z = A["n_zones"]
        cnt = np.zeros(n); mins = np.zeros(n); base_cnt = np.ones(n); base_min = np.zeros(n)
        comp = np.zeros(n); base_comp = np.zeros(n)
        prevented = rng.random(n) < early_warning_recall * A["warn_action"]
        for i in range(n):
            c = cls[i]; cause = CAUSE_OF[c]; d = D[cause][i]
            base_min[i] = d; base_comp[i] = float(compensation_sar(d))
            if not equipped:
                cnt[i], mins[i] = 1.0, d
                continue
            if c <= 3:
                if prevented[i]:
                    continue
                if trans[i] and pred_tr[i]:
                    continue                                    # auto-reclose succeeds: momentary
                zt, zp = c, int(pred[i]) if pred[i] <= 3 else -1
                if A["p_fpi"] > 0 and rng.random() < A["p_fpi"]:
                    zp = zt                                    # fault passage indicators name the zone
                out = np.zeros(Z, bool); t = np.full(Z, d)
                if A["tie_mode"] == "module" and zt < Z - 1:
                    hour = rng.random() * 24.0                          # own load from the daily curve of the panel (0.65 to 1.25)
                    sc = 0.95 + 0.30 * math.sin(2 * math.pi * (hour - 9.0) / 24.0)
                    tie_zones = section_transfer.restorable_zones(zt, round(sc * 20) / 20, A["alt_share"], Z, plant.rated)
                locate = d * A["s_loc"]; rest = d - locate
                if zp == zt:                                      # correct zone: patrol only 1/Z of the line
                    crew = rest + locate / Z
                elif zp >= 0:                                     # wrong zone first, then the whole feeder
                    crew = rest + locate * (1.0 + 1.0 / Z)
                else:                                             # classed as non-feeder event: full patrol
                    crew = d
                for z in range(Z):
                    if z < zt:
                        remote_ok = zp >= 0 and zp <= zt and z < zp if zp >= 0 else False
                        t[z] = A["t_isolate_min"] if remote_ok else crew
                    elif z == zt:
                        t[z] = crew
                    else:
                        if A["tie_mode"] == "module":
                            tie = (zp == zt) and (z in tie_zones)
                        else:
                            tie = (zp == zt) and (rng.random() < A["a_tie"])
                        t[z] = A["t_isolate_min"] if tie else crew
                counted = t > outages.MOMENTARY_LIMIT_MIN
                cnt[i] = float((zw * counted).sum()); mins[i] = float((zw * t * counted).sum())
                comp[i] = float((zw * compensation_sar(t) * counted).sum())
            elif c == 4:
                if A["lv_auto"] > 0 and rng.random() < A["lv_auto"]:
                    continue
                crew_ok = pred[i] == 4
                dd = d * (1 - A["crew_gain"]) if crew_ok else d
                cnt[i], mins[i] = 1.0, max(dd, outages.MOMENTARY_LIMIT_MIN + 1e-9)
                comp[i] = float(compensation_sar(dd))
            elif c == 5:
                if pred[i] == 5 and rng.random() < A["a_alt"]:
                    continue
                cnt[i], mins[i] = 1.0, d; comp[i] = float(compensation_sar(d))
            elif c == 6:
                if prevented[i]:
                    continue
                if pred[i] == 6 and rng.random() < A["a_load_transfer"]:
                    continue
                if A["lm_avail"] > 0 and rng.random() < A["lm_avail"]:
                    fr = load_management.overload_curtail(X[i, 0])      # curtail low-priority load instead of tripping
                    cnt[i], mins[i] = fr, d * fr; comp[i] = fr * float(compensation_sar(d))
                    continue
                cnt[i], mins[i] = 1.0, d; comp[i] = float(compensation_sar(d))
            else:
                if A["gen_restore"] > 0 and rng.random() < A["gen_restore"]:
                    continue
                if A["lm_avail"] > 0 and rng.random() < A["lm_avail"]:
                    loss = float(np.clip(-X[i, 3] / 7.5, 0.05, 0.25))   # lost generation estimated from the measured RoCoF
                    fr = load_management.ufls_customer_ratio(loss)      # priority shedding vs uniform shedding
                    cnt[i], mins[i] = fr, d * fr; comp[i] = fr * float(compensation_sar(d))
                    continue
                cnt[i], mins[i] = 1.0, d; comp[i] = float(compensation_sar(d))
        out = {}
        for k in range(8):
            m = cls == k
            out[k] = dict(count=float(cnt[m].mean()), minutes=float(mins[m].mean()), base_minutes=float(base_min[m].mean()), comp=float(comp[m].mean()), base_comp=float(base_comp[m].mean()), n=int(m.sum()))
        return out


def regional_indices(region, controller=None, early_warning_recall=0.0, seed=7, n=20000, ov=None):
    """SAIFI/SAIDI/CAIDI before and after the AI controller on the non-automated share x of feeders."""
    cal = outages.calibration(region)
    R = REGIONS[region]; x = 1.0 - R["auto"]
    ctrl = controller or AIController(region)
    res = ctrl.control_events(n=n, seed=seed, equipped=True, early_warning_recall=early_warning_recall, ov=ov)
    # fold the four feeder zones into the primary-fault cause; others one-to-one
    def merge(ks):
        tot = sum(res[k]["n"] for k in ks)
        return (sum(res[k]["count"] * res[k]["n"] for k in ks) / tot, sum(res[k]["minutes"] * res[k]["n"] for k in ks) / tot,
                sum(res[k]["base_minutes"] * res[k]["n"] for k in ks) / tot,
                sum(res[k]["comp"] * res[k]["n"] for k in ks) / tot, sum(res[k]["base_comp"] * res[k]["n"] for k in ks) / tot)
    by_cause = {"primary_fault": merge([0, 1, 2, 3]), "secondary_fault": merge([4]), "upstream_trip": merge([5]),
                "overload_trip": merge([6]), "generation_shortfall": merge([7])}
    p = ASSUMPTIONS["p_transient"]
    saifi0 = saidi0 = saifi1 = saidi1 = comp0 = comp1 = 0.0
    for cause, lam in cal["rate_per_year"].items():
        m = cal["mean_min"][cause]
        c1, mn1, b, cp1, cpb = by_cause[cause]
        saifi0 += lam; saidi0 += lam * m; comp0 += lam * cpb
        if cause == "primary_fault":
            keep = R["auto"] * (1 - p)                          # already-automated feeders: baseline behaviour
            norm = 1 - p * R["auto"]
            saifi1 += lam * (keep + x * c1) / norm
            saidi1 += lam * (keep * m + x * mn1 * (m / b)) / norm
            comp1 += lam * (keep * cpb + x * cp1) / norm
        else:
            saifi1 += lam * ((1 - x) + x * c1)
            saidi1 += lam * ((1 - x) * m + x * mn1 * (m / b))
            comp1 += lam * ((1 - x) * cpb + x * cp1)
    return dict(SAIFI0=saifi0, SAIDI0=saidi0, SAIFI1=saifi1, SAIDI1=saidi1, COMP0=comp0, COMP1=comp1,
                CAIDI0=saidi0 / saifi0, CAIDI1=saidi1 / saifi1)


# Recall of the early-warning model at 12 false alerts per feeder-year when the fault rate is set from SERA SAIFI
# (experiments/coverage_alert_budget.py, Contribution 1(d)). Used for every regional result in the chapter.
EW_RECALL_SERA = 0.12
_EW_CACHE = {}


def early_warning_recall(budget=12, seed=0):
    """Recall of the 24 h outage early-warning model at `budget` false alerts per feeder-year
    (grid_sim.predict on a simulated feeder-day dataset)."""
    if (budget, seed) not in _EW_CACHE:
        from . import dataset, predict
        df = dataset.make_dataset(n_feeders=40, n_years=8, seed=seed)
        _EW_CACHE[(budget, seed)] = predict.run(df)["recall"][budget]
    return _EW_CACHE[(budget, seed)]


def trace_event(controller, node=6, rf_ohm=2.0, scale=1.0, storm=0.0, wind=5.0, restoration_min=40.0):
    """One worked event from measurement to action, for the report."""
    pl = controller.plant
    ih, vb = pl.primary_signature(node, rf_ohm, scale)
    pre = pl.ch.solve(scale)["i_head_a"] / pl.rated
    x = np.array([[ih, vb, 0.0, 0.0, pre, storm, wind]])
    k = int(controller.clf.predict(x)[0]); pr = controller.clf.predict_proba(x)[0]
    tr = bool(controller.tr.predict(x)[0])
    pickup = network.RELAY_PICKUP_FACTOR * pl.rated
    t_relay = network.idmt_time_s(ih * pl.rated, pickup) + network.BREAKER_TIME_S
    return dict(true_section=node, true_zone=CLASSES[(node - 1) // 2], i_head_a=ih * pl.rated, i_head_over_rated=ih,
                v_bus_pu=vb, relay_trip_s=t_relay, ai_class=CLASSES[k], ai_confidence=float(pr.max()),
                ai_says_transient=tr, restoration_min=restoration_min)


def event_features(plant, kind, node=0, rf_ohm=2.0, scale=1.0, storm=0.0, wind=5.0, rng=None, loss=0.1):
    """Measurements the controller would see for ONE event (kind: feeder | lv | upstream | overload | generation)."""
    rng = rng or np.random.default_rng()
    pre = plant.ch.solve(round(float(scale), 2))["i_head_a"] / plant.rated
    df = rocof = 0.0
    if kind == "feeder":
        ih, vb = plant.primary_signature(node, rf_ohm, scale)
    elif kind == "lv":
        ih, vb = plant.lv_signature(scale)
    elif kind == "upstream":
        ih, vb = 0.0, 0.0
    elif kind == "overload":
        ih, vb = max(1.2, pre), 0.92
    else:
        ih, vb = pre, 0.97
        df = -0.35 * loss / 0.1 * 1.3
        rocof = -60.0 * loss / (2 * 4.0)
    ih = ih * (1 + NOISE["i_rel"] * rng.standard_normal())
    vb = vb + NOISE["v_abs"] * rng.standard_normal()
    df = df + NOISE["f_abs"] * rng.standard_normal()
    rocof = rocof + 0.02 * rng.standard_normal()
    return np.array([[ih, vb, df, rocof, pre, storm, wind]]), dict(i_head_a=ih * plant.rated, v_bus_pu=vb)


def _classify(controller, X, meas):
    k = int(controller.clf.predict(X)[0]); pr = controller.clf.predict_proba(X)[0]
    out = dict(class_idx=k, class_name=CLASSES[k], confidence=float(pr.max()), **meas)
    out["transient"] = bool(controller.tr.predict(X)[0]) if k <= 3 else False
    out["zone"] = k if k <= 3 else None
    return out


def diagnose(controller, kind, node=0, rf_ohm=2.0, scale=1.0, storm=0.0, wind=5.0, rng=None, loss=0.1):
    X, meas = event_features(controller.plant, kind, node, rf_ohm, scale, storm, wind, rng, loss)
    return _classify(controller, X, meas)


def diagnose_measured(controller, i_head_pu, v_bus_pu, scale=1.0, storm=0.0, wind=5.0, df=0.0, rocof=0.0):
    """Diagnosis from values MEASURED by an external plant (e.g. the Simulink model). No truth enters:
    the features are exactly the ones used in training (head current / rated, bus voltage, df, rocof,
    pre-fault loading, storm flag, wind)."""
    pre = controller.plant.ch.solve(round(float(scale), 2))["i_head_a"] / controller.plant.rated
    X = np.array([[float(i_head_pu), float(v_bus_pu), float(df), float(rocof), pre, float(storm), float(wind)]])
    return _classify(controller, X, dict(i_head_a=float(i_head_pu) * controller.plant.rated, v_bus_pu=float(v_bus_pu)))
