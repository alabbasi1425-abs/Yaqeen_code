"""All 13 regions: AI controller alone, then with the reinforcement package. Writes ALL_REGIONS_RESULTS.md / .csv.
Package P2 = fault passage indicators (p_fpi 0.95) + self-resetting LV breakers (lv_auto 0.5).
Package P5 = P2 + second source (a_alt 0.6) + more ties (a_tie 0.8) + automatic restoration after load shedding (gen_restore 0.8).
Targets are SERA's national 2025 figures (69 min, 1.48) applied to every region as our framing."""
import csv, os, time
import numpy as np
from . import ai_controller as A, interventions as I
from .regions import REGION_NAMES

HERE = os.path.dirname(os.path.abspath(__file__))
T = I.TARGET
P2 = dict(p_fpi=0.95, lv_auto=0.5)
P5 = dict(p_fpi=0.95, lv_auto=0.5, a_alt=0.6, a_tie=0.8, gen_restore=0.8)
SEEDS = (7, 8, 9)


def mean_idx(ctrl, region, ew, ov):
    r = [A.regional_indices(region, ctrl, early_warning_recall=ew, ov=ov, seed=s, n=30000) for s in SEEDS]
    return dict(SAIDI0=r[0]["SAIDI0"], SAIFI0=r[0]["SAIFI0"], SAIDI=float(np.mean([x["SAIDI1"] for x in r])), SAIFI=float(np.mean([x["SAIFI1"] for x in r])))


def ok(v):
    return v["SAIDI"] <= T["saidi"] and v["SAIFI"] <= T["saifi"]


def main():
    t0 = time.time(); ew = A.EW_RECALL_SERA
    rows = []
    for r in REGION_NAMES:
        c = A.AIController(r)
        a = mean_idx(c, r, ew, {}); p2 = mean_idx(c, r, ew, P2); p5 = mean_idx(c, r, ew, P5)
        rows.append(dict(region=r, SAIDI0=a["SAIDI0"], SAIFI0=a["SAIFI0"], SAIDI_ai=a["SAIDI"], SAIFI_ai=a["SAIFI"], meets_ai=ok(a),
                         SAIDI_p2=p2["SAIDI"], SAIFI_p2=p2["SAIFI"], meets_p2=ok(p2), SAIDI_p5=p5["SAIDI"], SAIFI_p5=p5["SAIFI"], meets_p5=ok(p5)))
    with open(os.path.join(HERE, "ALL_REGIONS_RESULTS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    yn = lambda b: "yes" if b else "no"
    L = ["# All 13 regions against the targets", "",
         f"Targets: SAIDI <= {T['saidi']} min and SAIFI <= {T['saifi']} (SERA 2025 national figures, applied to every region). Baseline = SERA 2024 per region. Mean of 3 simulation seeds.", "",
         "AI = AI controller + early warning. P2 = AI + fault passage indicators + self-resetting LV breakers. P5 = P2 + second source + more ties + automatic restoration after load shedding.", "",
         "| Region | SAIDI before | SAIFI before | AI: SAIDI | AI: SAIFI | AI meets? | P2: SAIDI | P2: SAIFI | P2 meets? | P5: SAIDI | P5: SAIFI | P5 meets? |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for q in rows:
        L.append(f"| {q['region']} | {q['SAIDI0']:.1f} | {q['SAIFI0']:.2f} | {q['SAIDI_ai']:.1f} | {q['SAIFI_ai']:.2f} | {yn(q['meets_ai'])} | {q['SAIDI_p2']:.1f} | {q['SAIFI_p2']:.2f} | {yn(q['meets_p2'])} | {q['SAIDI_p5']:.1f} | {q['SAIFI_p5']:.2f} | {yn(q['meets_p5'])} |")
    L += ["", f"Regions meeting both targets: AI {sum(q['meets_ai'] for q in rows)} of 13, P2 {sum(q['meets_p2'] for q in rows)} of 13, P5 {sum(q['meets_p5'] for q in rows)} of 13.",
          "Simulation on our circuit model and assumptions (self-clearing share 70%, isolation time 3 min, lever sizes as listed); not field performance. "
          f"Run time {time.time()-t0:.0f} s."]
    open(os.path.join(HERE, "ALL_REGIONS_RESULTS.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
