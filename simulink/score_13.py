"""Scores the AI zone classifier on the Simulink measurements of all regions (results_13/zone_sweep_<Region>.csv).
Run from the project root:  python simulink/score_13.py   Writes simulink/results_13/SCORE_13.md"""
import os, re, subprocess, sys, csv
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, "results_13")
regions = [r["region"] for r in csv.DictReader(open(os.path.join(here, "yq_live_bus.csv")))]
L = ["# Zone accuracy on 40 faults per region: Python circuit vs Simulink plant", "",
     "| Region | Python exact / within one | Simulink raw exact / within one | Simulink normalised exact / within one |", "|---|---|---|---|"]
for r in regions:
    tag = re.sub("[^A-Za-z0-9]", "_", r); p = os.path.join(out, f"zone_sweep_{tag}.csv")
    if not os.path.exists(p):
        L.append(f"| {r} | no Simulink file | | |"); continue
    md = os.path.join(out, f"ZONE_SWEEP_{tag}.md")
    subprocess.run([sys.executable, os.path.join(here, "zone_sweep_score.py"), r, p, md], check=True, capture_output=True)
    t = open(md).read()
    g = lambda k: re.search(k + r".*?exact zone (\d+/\d+) \((\d+)%\), within one zone (\d+/\d+) \((\d+)%\)", t)
    a, b, c = g("Python circuit"), g("Simulink plant, raw values"), g("Simulink plant, bus voltage")
    f = lambda m: f"{m.group(2)}% / {m.group(4)}%" if m else "-"
    L.append(f"| {r} | {f(a)} | {f(b)} | {f(c)} |"); print(r, f(a), f(b), f(c))
open(os.path.join(out, "SCORE_13.md"), "w").write("\n".join(L) + "\n"); print("wrote SCORE_13.md")
