"""Does retraining on single-line-to-ground (SLG) signatures restore zone accuracy?
Signature model (SIMPLIFIED, single source, symmetrical components): Z1 = Z2, Z0 = m*Z1, m in [2, 5], range from Carson equations.
  SLG faulted-phase current  Ia = 3E / ((2+m) Zf1 + 3 Rf);  faulted-phase bus voltage  Va = E - Ia * Zb1 * (2+m)/3.
Training sets: 'balanced' (original), 'mixed' (50% balanced, 50% SLG, fault type NOT given to the model).
Test sets (held-out events with measurement noise and random fault resistance): balanced, SLG, mixed.
Run from the project root:  python experiments/retrain_unbalanced.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from grid_sim import ai_controller as A
MODE = {"kind": "balanced", "rng": np.random.default_rng(5)}
_orig = A.Plant.primary_signature
def sig(self, node, rf_ohm, scale):
    kind = MODE["kind"]
    slg = kind == "slg" or (kind == "mixed" and MODE["rng"].random() < 0.5)
    if not slg: return _orig(self, node, rf_ohm, scale)
    m = MODE["rng"].uniform(2.0, 5.0); k = self.kb + node
    z1 = self.cum[k]; ia_c = 3.0 / ((2 + m) * z1 + 3 * rf_ohm / self.zbase13)
    return abs(ia_c) * self.i_base / self.rated, abs(1.0 - ia_c * self.z_bus * (2 + m) / 3)
A.Plant.primary_signature = sig
rows = []
for region in ("Jazan", "Riyadh"):
    for train in ("balanced", "mixed"):
        MODE["kind"] = train; ctrl = A.AIController(region, n_train=12000)
        for test in ("balanced", "slg", "mixed"):
            MODE["kind"] = test; r = ctrl.evaluate(n=6000)
            rows.append((region, train, test, r["zone_accuracy"], r["zone_within_one"], r["cause_accuracy"]))
            print(rows[-1], flush=True)
L = ["| Region | Trained on | Tested on | Zone exact | Zone within one | Cause correct |", "|---|---|---|---|---|---|"]
for r in rows: L.append(f"| {r[0]} | {r[1]} | {r[2]} | {100*r[3]:.1f}% | {100*r[4]:.1f}% | {100*r[5]:.1f}% |")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "retrain_unbalanced_RESULTS.md"), "w").write("\n".join(L) + "\n")
