"""Effect of the section-transfer check on SAIDI and SAIFI, 13 regions (AI controller + early warning).
Cases (tie feeder behaviour after a permanent fault in a feeder zone, correct zone located):
  no tie        : a_tie 0
  assumed 0.5   : the earlier assumption, each zone below the fault restored with probability 0.5
  module 0.2/0.4/0.6 : zones the tie can carry from the capacity and voltage check of grid_sim.section_transfer, with the
                  neighbouring feeder loaded to 0.2 / 0.4 / 0.6 of its thermal limit (ASSUMPTION, no published value),
                  own load drawn from the daily curve of the panel
  full tie      : a_tie 1.0 (upper bound: every zone below the fault is always restored)
Writes SECTION_TRANSFER_EFFECT.md / .csv."""
import csv, os, time
import numpy as np
from . import ai_controller as A, interventions as I
from .regions import REGION_NAMES

HERE = os.path.dirname(os.path.abspath(__file__))
T = I.TARGET
SEEDS = (7, 8, 9)
CASES = [("no tie", dict(a_tie=0.0)), ("assumed 0.5", dict(a_tie=0.5)),
         ("module 0.2", dict(tie_mode="module", alt_share=0.2)), ("module 0.4", dict(tie_mode="module", alt_share=0.4)),
         ("module 0.6", dict(tie_mode="module", alt_share=0.6)), ("full tie", dict(a_tie=1.0))]


def mean_idx(ctrl, region, ov):
    r = [A.regional_indices(region, ctrl, early_warning_recall=A.EW_RECALL_SERA, ov=ov, seed=s, n=30000) for s in SEEDS]
    return float(np.mean([x["SAIDI1"] for x in r])), float(np.mean([x["SAIFI1"] for x in r]))


def main():
    t0 = time.time(); rows = []
    for r in REGION_NAMES:
        c = A.AIController(r)
        row = dict(region=r)
        for name, ov in CASES:
            row[name + " SAIDI"], row[name + " SAIFI"] = mean_idx(c, r, ov)
        rows.append(row)
    with open(os.path.join(HERE, "SECTION_TRANSFER_EFFECT.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    names = [n for n, _ in CASES]
    L = ["# Effect of the section-transfer check on SAIDI and SAIFI (13 regions)", "",
         f"AI controller + early warning; targets SAIDI <= {T['saidi']} min and SAIFI <= {T['saifi']}. Mean of 3 simulation seeds.",
         "module x: zones the tie can carry from the capacity and voltage check, neighbouring feeder loaded to x of its thermal limit (assumption).", "",
         "## SAIDI (min)", "", "| Region | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for q in rows: L.append(f"| {q['region']} | " + " | ".join(f"{q[n + ' SAIDI']:.1f}" for n in names) + " |")
    L += ["", "## SAIFI", "", "| Region | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for q in rows: L.append(f"| {q['region']} | " + " | ".join(f"{q[n + ' SAIFI']:.2f}" for n in names) + " |")
    L += ["", "## Regions meeting both targets", ""]
    for n in names:
        k = sum(q[n + " SAIDI"] <= T["saidi"] and q[n + " SAIFI"] <= T["saifi"] for q in rows)
        L.append(f"- {n}: {k} of 13")
    L += ["", "Simulation on our circuit model and assumptions; not field performance. " f"Run time {time.time()-t0:.0f} s."]
    open(os.path.join(HERE, "SECTION_TRANSFER_EFFECT.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
