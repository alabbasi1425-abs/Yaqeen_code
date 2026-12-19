"""Compares the Python circuit (grid_sim) with the Simulink plant on the same reference states.
Run from the project root:  python simulink/compare_plants.py [Jazan]
Without simulink_selftest.csv it writes the Python reference only (python_reference.csv).
With it, it writes COMPARISON.md: head current and bus voltage side by side, with the percentage difference.
Differences are expected where the two plants differ by construction (constant-impedance vs constant-power
loads, collapsed upstream chain, lumped 0.38 kV load); this report is how those differences are quantified."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scada.live_plant_stub import measure

here = os.path.dirname(os.path.abspath(__file__))
region = sys.argv[1] if len(sys.argv) > 1 else "Jazan"
S = list(csv.DictReader(open(os.path.join(here, "selftest_states.csv"))))
ref = {}
for s in S:
    n = int(s["fault_node"])
    cmd = dict(sid=s["name"], region=region,
               switches={k: bool(int(s[k.lower()])) for k in ("CB1", "CB2", "CB3", "S1", "S2", "S3", "TIE")},
               upstream_loss=bool(int(s["upstream_loss"])), tie_available=True, load_scale=float(s["load_scale"]),
               fault=dict(node=n, zone=(n - 1) // 2, rf_ohm=float(s["rf_ohm"])) if n else None)
    m = measure(cmd)
    ref[s["name"]] = (m["i_head_a"], m["v_bus_pu"])
with open(os.path.join(here, "python_reference.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["name", "i_head_a", "v_bus_pu"])
    for k, (i, v) in ref.items(): w.writerow([k, round(i, 2), round(v, 4)])
print("python reference written for", region)
p = os.path.join(here, "simulink_selftest.csv")
if not os.path.exists(p):
    for k, (i, v) in ref.items(): print(f"{k:16s} I {i:9.1f} A  V {v:.3f} pu")
    sys.exit(0)
sim = {r["name"]: r for r in csv.DictReader(open(p))}
lines = [f"# Python circuit vs Simulink plant ({region})", "",
         "| State | I head Python (A) | I head Simulink (A) | diff | V bus Python (pu) | V bus Simulink (pu) | diff |", "|---|---|---|---|---|---|---|"]
for k, (i, v) in ref.items():
    r = sim.get(k)
    if not r: continue
    si, sv = float(r["i_head_a"]), float(r["v_bus_pu"])
    lines.append(f"| {k} | {i:.0f} | {si:.0f} | {100*(si-i)/max(i,1e-9):+.1f}% | {v:.3f} | {sv:.3f} | {100*(sv-v)/max(v,1e-9):+.1f}% |")
open(os.path.join(here, "COMPARISON.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
