"""Zone classification when the faults are single-line-to-ground (SLG) instead of balanced three-phase.
The classifier was trained on balanced three-phase signatures. Here the SAME 40 faults (8 sections x 5 fault resistances)
are re-expressed as SLG faults with symmetrical components: positive = negative sequence impedance Z1, zero sequence Z0 = m*Z1
(m from Carson equations: 2.9 to 5.3 without a neutral wire, lower with a multigrounded neutral). Faulted-phase current  Ia = 3E / ((2+m) Zf1 + 3 Rf);
faulted-phase bus voltage  Va = E - Ia * Zb1 * (2+m)/3.  The relay sees Ia; the voltage meter sees Va (magnitude).
Run from the project root:  python experiments/unbalanced_fault_check.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from grid_sim import ai_controller as A
rows = []
for region in ("Jazan", "Riyadh"):
    ctrl = A.AIController(region, n_train=6000); pl = ctrl.plant
    for m in (2.0, 3.0, 4.0, 5.0):
        ex3 = exS = w3 = wS = n = 0
        for node in range(1, 9):
            for rf in (0.5, 1, 2, 5, 10):
                tz = (node - 1) // 2; k = pl.kb + node
                z1 = pl.cum[k]; zb = pl.z_bus; rfp = rf / pl.zbase13
                i3, v3 = pl.primary_signature(node, rf, 1.0)
                ia = abs(3.0 / ((2 + m) * z1 + 3 * rfp)) * pl.i_base / pl.rated
                ia_c = 3.0 / ((2 + m) * z1 + 3 * rfp); va = abs(1.0 - ia_c * zb * (2 + m) / 3)
                z3 = A.diagnose_measured(ctrl, i3, v3)["class_idx"]; zS = A.diagnose_measured(ctrl, ia, va)["class_idx"]
                ex3 += z3 == tz; exS += zS == tz; w3 += abs(z3 - tz) <= 1 and z3 <= 3; wS += abs(zS - tz) <= 1 and zS <= 3; n += 1
        rows.append((region, m, ex3, w3, exS, wS, n))
L = ["| Region | Z0/Z1 (assumed) | Three-phase: exact / within one zone | Single-line-to-ground: exact / within one zone |", "|---|---|---|---|"]
for r in rows: L.append(f"| {r[0]} | {r[1]:g} | {100*r[2]/r[6]:.0f}% / {100*r[3]/r[6]:.0f}% | {100*r[4]/r[6]:.0f}% / {100*r[5]/r[6]:.0f}% |")
print("\n".join(L)); open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "unbalanced_fault_RESULTS.md"), "w").write("\n".join(L) + "\n")
