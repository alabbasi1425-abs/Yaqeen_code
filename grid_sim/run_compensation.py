"""Index of guaranteed-standard compensation, 13 regions, before and with the AI controller (+ early warning).
Rule used per consumer and unplanned interruption (SERA guaranteed standards [14], our reading): nothing up to 3 hours, then
SAR 50 plus SAR 50 for each further full hour. The index is expected SAR per consumer per feeder-year on the non-automated share
of feeders, with the SAME interruption model as SAIDI/SAIFI. It is NOT a payment forecast: the scope of the standard, the
rounding and the spread of restoration times (lognormal, SIGMA_LN assumed) have no verified basis. Sensitivity to the spread is shown.
Writes COMPENSATION_RESULTS.md / .csv."""
import csv, os, time
import numpy as np
from . import ai_controller as A, outages
from .regions import REGION_NAMES

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = (7, 8, 9)
SIGMAS = (0.6, 0.9, 1.2)


def run(ctrl, region, sigma):
    old = outages.SIGMA_LN; outages.SIGMA_LN = sigma
    try:
        r = [A.regional_indices(region, ctrl, early_warning_recall=A.EW_RECALL_SERA, seed=s, n=30000) for s in SEEDS]
    finally:
        outages.SIGMA_LN = old
    return {k: float(np.mean([x[k] for x in r])) for k in ("COMP0", "COMP1", "SAIDI0", "SAIDI1")}


def main():
    t0 = time.time(); rows = []
    for r in REGION_NAMES:
        c = A.AIController(r)
        row = dict(region=r)
        for sg in SIGMAS:
            v = run(c, r, sg)
            row[f"comp0_{sg}"], row[f"comp1_{sg}"] = v["COMP0"], v["COMP1"]
            row[f"saidi_cut_{sg}"] = 100 * (1 - v["SAIDI1"] / v["SAIDI0"])
        rows.append(row)
    with open(os.path.join(HERE, "COMPENSATION_RESULTS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    L = ["# Compensation index, 13 regions", "",
         "Index = expected SAR per consumer per feeder-year on the non-automated share of feeders under the SERA 3-hour rule (50 + 50 per further full hour), same interruption model as SAIDI/SAIFI. Mean of 3 seeds. Not a payment forecast.",
         "Spread of restoration times (lognormal sigma, assumed): 0.9 is the model default; 0.6 and 1.2 are sensitivity cases.", "",
         "| Region | Before (SAR) | With AI (SAR) | Change | SAIDI change | Change at sigma 0.6 | Change at sigma 1.2 |", "|---|---|---|---|---|---|---|"]
    ch = lambda a, b: 100 * (b / a - 1) if a > 0 else float("nan")
    for q in rows:
        L.append(f"| {q['region']} | {q['comp0_0.9']:.2f} | {q['comp1_0.9']:.2f} | {ch(q['comp0_0.9'], q['comp1_0.9']):+.0f} % | {-q['saidi_cut_0.9']:+.0f} % | "
                 f"{ch(q['comp0_0.6'], q['comp1_0.6']):+.0f} % | {ch(q['comp0_1.2'], q['comp1_1.2']):+.0f} % |")
    for sg in SIGMAS:
        c = [ch(q[f'comp0_{sg}'], q[f'comp1_{sg}']) for q in rows]
        L.append(""); L.append(f"sigma {sg}: change {min(c):+.0f} % to {max(c):+.0f} % (mean {np.nanmean(c):+.0f} %)")
    L += ["", f"Run time {time.time()-t0:.0f} s. Simulation on our model and assumptions."]
    open(os.path.join(HERE, "COMPENSATION_RESULTS.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
