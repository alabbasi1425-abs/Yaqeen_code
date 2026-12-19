"""Before / after the AI controller on the same 40 faults, seen through the Python circuit and the Simulink plant.
Permanent faults only. Before = no automation: the feeder trips and every customer waits for the crew (restoration time d).
After  = controller: zone read from head current + bus voltage, remote isolation, healthy zones restored in t_isolate (3 min),
         tie to the downstream zones available with probability a_tie (EXPECTED value used, not a random draw).
d = Jazan mean sustained fault duration from outages.calibration (derived from SERA SAIDI/SAIFI).
Run from the project root: python simulink/before_after.py"""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
if os.environ.get('YQ_LEGACY_RAVEN'):
    import legacy_raven  # noqa: F401
from grid_sim import ai_controller as A, outages
from scada.live_plant_stub import measure
here = os.path.dirname(os.path.abspath(__file__)); region = "Jazan"
ctrl = A.AIController(region, n_train=6000); rated = ctrl.plant.rated
zw = ctrl.plant.zone_w; Z = A.ASSUMPTIONS["n_zones"]; ti = A.ASSUMPTIONS["t_isolate_min"]; atie = A.ASSUMPTIONS["a_tie"]; sl = A.ASSUMPTIONS["s_loc"]
d = outages.calibration(region)["mean_min"]["primary_fault"]
S = list(csv.DictReader(open(os.path.join(here, "zone_sweep_states.csv"))))
sim = {r["name"]: r for r in csv.DictReader(open(os.path.join(here, "simulink_zone_sweep.csv")))}

def after(zt, zp):
    """expected (share of customers counted, customer-minutes per customer) for permanent fault in zone zt, zone predicted zp"""
    locate = d * sl; rest = d - locate
    crew = rest + locate / Z if zp == zt else (rest + locate * (1 + 1 / Z) if zp >= 0 else d)
    cnt = mins = 0.0
    for z in range(Z):
        if z < zt: opts = [(1.0, ti if (zp >= 0 and zp <= zt and z < zp) else crew)]
        elif z == zt: opts = [(1.0, crew)]
        else: opts = [(atie, ti), (1 - atie, crew)] if zp == zt else [(1.0, crew)]
        for p, t in opts:
            if t > outages.MOMENTARY_LIMIT_MIN: cnt += zw[z] * p; mins += zw[z] * p * t
    return cnt, mins
rows = []
for s in S:
    n = int(s["fault_node"]); rf = float(s["rf_ohm"]); tz = (n - 1) // 2
    m = measure(dict(sid=s["name"], region=region, switches={k: True for k in ("CB1", "CB2", "CB3", "S1", "S2", "S3")} | {"TIE": False},
                     upstream_loss=False, tie_available=True, load_scale=1.0, fault=dict(node=n, zone=tz, rf_ohm=rf)))
    zp_py = A.diagnose_measured(ctrl, m["i_head_a"] / rated, m["v_bus_pu"] / A.network.V_SRC)["class_idx"]
    r = sim[s["name"]]; zp_sm = A.diagnose_measured(ctrl, float(r["i_head_a"]) / rated, float(r["v_bus_pu"]) / A.network.V_SRC)["class_idx"]
    c1, m1 = after(tz, zp_py if zp_py <= 3 else -1); c2, m2 = after(tz, zp_sm if zp_sm <= 3 else -1)
    rows.append((c1, m1, c2, m2))
R = np.array(rows)
out = ["| Case | Customers interrupted > 5 min | Customer-minutes per customer |", "|---|---|---|",
       f"| Before AI (no automation) | 100% | {d:.1f} |",
       f"| After AI, Python circuit | {100*R[:,0].mean():.0f}% | {R[:,1].mean():.1f} |",
       f"| After AI, Simulink plant (voltage corrected) | {100*R[:,2].mean():.0f}% | {R[:,3].mean():.1f} |"]
print(f"d = {d:.2f} min"); print("\n".join(out))
open(os.path.join(here, "BEFORE_AFTER.md"), "w").write("# Before / after the AI controller, 40 permanent faults, Jazan\n\n" + "\n".join(out) + "\n")
