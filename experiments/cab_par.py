import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from coverage_alert_budget import run
saifi = float(sys.argv[1]); k = int(sys.argv[2]); budgets = (3, 12, 52)
runs = [run(saifi, k, s, budgets=budgets) for s in range(10)]
for method in ("oracle", "native_nan"):
    cells = []
    for fa in budgets:
        a = np.array([r[method][1][fa] for r in runs]); cells.append(f"{a.mean():.3f}+-{a.std():.3f}")
    print(f"SAIFI {saifi} sensors {k} {method}: " + " | ".join(cells), flush=True)
