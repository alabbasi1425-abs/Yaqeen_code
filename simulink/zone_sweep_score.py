"""Scores the AI zone classifier on the SAME 40 faults seen through two plants:
  (a) the Python circuit (grid_sim)   (b) the Simulink plant (simulink_zone_sweep.csv from yq_zone_sweep.m).
No truth enters the classifier: it gets head current and bus voltage only (diagnose_measured).
Run from the project root:  python simulink/zone_sweep_score.py [Jazan] [simulink_csv] [out_md]      Writes ZONE_SWEEP.md."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if os.environ.get('YQ_LEGACY_RAVEN'):
    import legacy_raven  # noqa: F401  (only to compare with the first MATLAB run, which used the Raven export)
from grid_sim import ai_controller as A
from scada.live_plant_stub import measure

here = os.path.dirname(os.path.abspath(__file__))
region = sys.argv[1] if len(sys.argv) > 1 else "Jazan"
ctrl = A.AIController(region, n_train=6000)
S = list(csv.DictReader(open(os.path.join(here, "zone_sweep_states.csv"))))
p = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "simulink_zone_sweep.csv")
sim = {r["name"]: r for r in csv.DictReader(open(p))} if os.path.exists(p) else {}
rated = ctrl.plant.rated
rows = []
for s in S:
    n = int(s["fault_node"]); rf = float(s["rf_ohm"]); tz = (n - 1) // 2
    cmd = dict(sid=s["name"], region=region, switches={k: True for k in ("CB1", "CB2", "CB3", "S1", "S2", "S3")} | {"TIE": False},
               upstream_loss=False, tie_available=True, load_scale=1.0, fault=dict(node=n, zone=tz, rf_ohm=rf))
    m = measure(cmd)
    vpy = m["v_bus_pu"] / A.network.V_SRC          # the stub plant reports volts against its 1.04 pu source; undo it for the Python circuit
    dp = A.diagnose_measured(ctrl, m["i_head_a"] / rated, vpy, scale=1.0)
    row = dict(name=s["name"], node=n, rf=rf, tz=tz, pi=m["i_head_a"], pv=vpy, pz=dp["class_idx"])
    r = sim.get(s["name"])
    if r and r["i_head_a"] not in ("", "NaN"):
        si, sv = float(r["i_head_a"]), float(r["v_bus_pu"])
        ds = A.diagnose_measured(ctrl, si / rated, sv, scale=1.0)                       # raw Simulink values
        dn = A.diagnose_measured(ctrl, si / rated, sv / A.network.V_SRC, scale=1.0)     # voltage against the 1.04 pu source
        row.update(si=si, sv=sv, sz=ds["class_idx"], nz=dn["class_idx"])
    rows.append(row)

def acc(key):
    rr = [r for r in rows if key in r and r[key] <= 3]
    n = len(rows if key == "pz" else [r for r in rows if "sz" in r])
    ex = sum(r[key] == r["tz"] for r in rows if key in r)
    w1 = sum(abs(r[key] - r["tz"]) <= 1 for r in rows if key in r)
    return ex, w1, n
L = [f"# Zone classification on the same faults through two plants ({region})", "",
     "The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.", ""]
ep, wp, npy = acc("pz")
L.append(f"- Python circuit: exact zone {ep}/{npy} ({100*ep/npy:.0f}%), within one zone {wp}/{npy} ({100*wp/npy:.0f}%)")
if sim:
    es, ws, ns = acc("sz")
    L.append(f"- Simulink plant, raw values: exact zone {es}/{ns} ({100*es/ns:.0f}%), within one zone {ws}/{ns} ({100*ws/ns:.0f}%)")
    en_, wn_, nn_ = acc("nz")
    L.append(f"- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone {en_}/{nn_} ({100*en_/nn_:.0f}%), within one zone {wn_}/{nn_} ({100*wn_/nn_:.0f}%)")
    L.append("- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.")
L += ["", "| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |", "|---|---|---|---|---|---|---|---|---|---|"]
Z = "ABCD"
for r in rows:
    L.append(f"| s{r['node']} | {r['rf']:g} | {r['pi']:.0f} | {r.get('si', float('nan')):.0f} | {r['pv']:.3f} | {r.get('sv', float('nan')):.3f} | {Z[r['tz']]} | {A.CLASSES[r['pz']][-1]} | {A.CLASSES[r['sz']][-1] if 'sz' in r else '-'} | {A.CLASSES[r['nz']][-1] if 'nz' in r else '-'} |")
open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(here, "ZONE_SWEEP.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L[:6]))
