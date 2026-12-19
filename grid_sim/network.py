"""Per-region radial chain in per-unit (100 MVA base), steady state, balanced.

Chain (all electrical values ASSUMED, typical): generation source (Thevenin, SCC)
 -> 380 kV transmission line -> 380/132 kV bulk transformer -> 132 kV subtransmission
 line -> 132/13.8 kV distribution transformer -> 13.8 kV primary feeder (8 load nodes,
 conductor from the project's IEEE 738 table) -> 13.8/0.38 kV secondary transformer
 -> LV line -> consumers.

Method: backward/forward sweep (standard for radial distribution networks), constant-
power loads. Faults are balanced three-phase approximations (unbalanced faults need
sequence networks; the Simulink model covers those).
"""
import sys, pathlib
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import ieee738  # noqa: E402  (project module: IEEE Std 738 simplified)

from .regions import REGIONS

SBASE = 100.0          # MVA
V_SRC = 1.04           # generation-bus voltage set point (pu), ASSUMED (SAGC allows +-5% at 380 kV)
SCC_MVA = 20000.0      # short-circuit capacity at the generation bus, ASSUMED
N_FEEDER_NODES = 8
DESIGN_LOADING = 0.60  # feeder head current at scale 1.0 = 60% of rated ampacity, ASSUMED
TAP_SEC = 1.05         # fixed no-load tap boost on secondary (13.8/0.38 kV) transformers, ASSUMED
RELAY_TMS = 0.15       # IEC standard-inverse relay time multiplier, ASSUMED
RELAY_PICKUP_FACTOR = 1.3
BREAKER_TIME_S = 0.08


def z_ohm(r, x, kv):
    return complex(r, x) / (kv ** 2 / SBASE)


def z_xfmr(r_pct, x_pct, mva):
    return complex(r_pct, x_pct) / 100.0 * (SBASE / mva)


def i_base_a(kv):
    return SBASE * 1e6 / (np.sqrt(3) * kv * 1e3)


def conductor(region):
    return ieee738.CONDUCTOR_TYPES[REGIONS[region]["conductor"]]


def ampacity_a(region, ambient_c, wind_ms, tmax_c=75.0):
    """Steady-state ampacity from the IEEE 738 heat balance at conductor temp tmax."""
    c = conductor(region)
    d, r25 = c["diameter_m"], c["resistance_25c_ohm_per_m"]
    q = (ieee738.convective_heat_loss_w_per_m(wind_ms, tmax_c, ambient_c, d)
         + ieee738.radiative_heat_loss_w_per_m(tmax_c, ambient_c, d)
         - ieee738.solar_heat_gain_w_per_m(d))
    return float(np.sqrt(max(q, 0.0) / ieee738.resistance_ohm_per_m(tmax_c, r25, c.get("resistance_75c_ohm_per_m"))))


def rated_a(region):
    return conductor(region)["rated_ampacity_a"]


class Chain:
    """Series impedance z[k] feeds node k from node k-1 (z[0] from the ideal source)."""
    def __init__(self, region):
        R = REGIONS[region]
        c = conductor(region)
        r_feeder = c["resistance_25c_ohm_per_m"] * 1000.0      # ohm/km (positive sequence, approx at 25C)
        L = R["feeder_km"]
        names, z, kv, load_w = [], [], [], []

        def add(n, zz, k, w=0.0):
            names.append(n); z.append(zz); kv.append(k); load_w.append(w)

        add("GEN_380kV", complex(100.0 / SCC_MVA / np.sqrt(1 + 15 ** 2), 100.0 / SCC_MVA * 15 / np.sqrt(1 + 15 ** 2)), 380.0)
        add("TRANSMISSION_380kV", R["tx_km"] * z_ohm(0.03, 0.32, 380.0), 380.0)
        add("BULK_132kV", z_xfmr(0.3, 12.0, 400.0), 132.0)
        add("SUBTRANS_132kV", 30.0 * z_ohm(0.08, 0.40, 132.0), 132.0)
        add("DIST_SUBSTATION_13.8kV", z_xfmr(0.5, 12.0, 60.0), 13.8)
        for i in range(N_FEEDER_NODES):
            add(f"PRIMARY_{i + 1}", (L / N_FEEDER_NODES) * z_ohm(r_feeder, 0.38, 13.8), 13.8, 1.0)
        add("SECONDARY_0.38kV", z_xfmr(1.2, 5.0, 1.0) + z_ohm(0.01, 0.005, 0.38), 0.38, 1.0)
        self.region, self.names, self.z, self.kv = region, names, np.array(z, complex), np.array(kv)
        w = np.array(load_w); self.load_w = w / w.sum()
        self.i_head_idx = names.index("PRIMARY_1")
        # Calibrate the load so that, at scale 1.0, the feeder head carries DESIGN_LOADING x rated current.
        target_pu = DESIGN_LOADING * rated_a(region) / i_base_a(13.8)
        self.s_total_pu = target_pu
        for _ in range(12):
            # secondary transformer sized to be 60% loaded at the design point (ASSUMED);
            # its impedance on the 100 MVA base follows from that rating.
            rating_mva = max(self.s_total_pu * SBASE * self.load_w[-1] / 0.6, 0.05)
            self.sec_rating_mva = rating_mva
            self.z[-1] = z_xfmr(1.2, 5.0, rating_mva) + z_ohm(0.004, 0.002, 0.38) / rating_mva
            i_head = abs(self._solve_raw(1.0)[1][self.i_head_idx])
            self.s_total_pu *= target_pu / i_head

    def _solve_raw(self, scale, iters=200, tol=1e-12, mask=None):
        n = len(self.z)
        S = scale * self.s_total_pu * self.load_w * (0.95 + 0.312j)   # pf ~0.95 lagging
        if mask is not None:
            S = S * np.asarray(mask, float)                             # energized-load mask (used by the SCADA panel)
        V = np.full(n, V_SRC, complex)
        for _ in range(iters):
            I_load = np.conj(S / V)
            I_up = I_load.copy(); I_up[-1] = I_load[-1] * TAP_SEC       # ideal transformer: V_sec = TAP*V_pri, so I_pri = TAP*I_sec
            I_br = np.cumsum(I_up[::-1])[::-1]
            I_br[-1] = I_load[-1]                                         # current in the secondary element itself
            Vn = np.empty(n, complex); prev = V_SRC
            for k in range(n):
                prev = (TAP_SEC * prev if k == n - 1 else prev) - self.z[k] * I_br[k]
                Vn[k] = prev
            if np.max(np.abs(Vn - V)) < tol:
                V = Vn; break
            V = Vn
        return V, I_br, S

    def solve(self, scale):
        """Returns dict with node voltages (pu), feeder head current (A), losses (pu MW)."""
        V, I_br, S = self._solve_raw(scale)
        i_head = abs(I_br[self.i_head_idx]) * i_base_a(13.8)
        losses = float(np.real(np.sum(self.z * np.abs(I_br) ** 2)))
        p_src = float(np.real(V_SRC * np.conj(I_br[0])))
        return dict(V=np.abs(V), names=self.names, i_head_a=i_head, losses_pu=losses,
                    p_load_pu=float(np.real(S).sum()), p_src_pu=p_src,
                    vmin=float(np.abs(V[self.i_head_idx:]).min()))

    def fault_current_a(self, node_name):
        """Balanced 3-phase fault current at a node (pre-fault voltage 1.0 pu)."""
        k = self.names.index(node_name)
        zth = np.abs(np.sum(self.z[: k + 1]))
        return float(1.0 / zth * i_base_a(self.kv[k]))

    def sag_at_dist_bus(self, node_name):
        """Voltage (pu) at the distribution-substation bus during a bolted fault at node_name."""
        k = self.names.index(node_name); kb = self.names.index("DIST_SUBSTATION_13.8kV")
        # bolted fault: the bus sits at the divider between the source side (z up to the bus)
        # and the fault side (z from the bus to the fault); V_bus = z_fault_side / z_total.
        z_to_bus, z_total = np.sum(self.z[: kb + 1]), np.sum(self.z[: k + 1])
        return float(abs((z_total - z_to_bus) / z_total)) if k >= kb else 0.0


def idmt_time_s(i_fault_a, pickup_a, tms=RELAY_TMS):
    """IEC 60255 standard inverse: t = TMS * 0.14 / ((I/Is)^0.02 - 1). inf if below pickup."""
    m = i_fault_a / pickup_a
    if m <= 1.0:
        return float("inf")
    return tms * 0.14 / (m ** 0.02 - 1.0)


def feeder_protection(region, fault_node="PRIMARY_8"):
    ch = Chain(region)
    pickup = RELAY_PICKUP_FACTOR * rated_a(region)
    i_f = ch.fault_current_a(fault_node)
    t = idmt_time_s(i_f, pickup)
    return dict(i_fault_a=i_f, pickup_a=pickup, relay_s=t,
                clear_s=t + BREAKER_TIME_S if np.isfinite(t) else float("inf"),
                dist_bus_sag_pu=ch.sag_at_dist_bus(fault_node))
