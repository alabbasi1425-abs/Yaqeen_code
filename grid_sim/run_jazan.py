"""Jazan reinforcement on top of the AI controller. Writes JAZAN_RESULTS.md / .csv / JAZAN_SAIFI.png.
Every lever is a scenario input (not a measurement); the model is our circuit + outage simulation."""
import csv, os, time
import numpy as np
from . import ai_controller as A, interventions as I

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    ("J0  AI controller + early warning (S5 level)", {}),
    ("J1  + fault passage indicators at the sectionalizers", dict(p_fpi=0.95)),
    ("J2  + self-resetting LV breakers at transformers", dict(p_fpi=0.95, lv_auto=0.5)),
    ("J3  + second source for upstream trips", dict(p_fpi=0.95, lv_auto=0.5, a_alt=0.6)),
    ("J4  + more tie feeders with spare capacity", dict(p_fpi=0.95, lv_auto=0.5, a_alt=0.6, a_tie=0.8)),
    ("J5  + automatic restoration after load shedding", dict(p_fpi=0.95, lv_auto=0.5, a_alt=0.6, a_tie=0.8, gen_restore=0.8)),
]
SEEDS = (7, 8, 9)


def idx(ctrl, ew, ov):
    r = [A.regional_indices("Jazan", ctrl, early_warning_recall=ew, ov=ov, seed=s, n=30000) for s in SEEDS]
    return dict(SAIDI=float(np.mean([x["SAIDI1"] for x in r])), SAIFI=float(np.mean([x["SAIFI1"] for x in r])),
                SAIDI0=r[0]["SAIDI0"], SAIFI0=r[0]["SAIFI0"], spread=float(np.ptp([x["SAIFI1"] for x in r])))


def main():
    t0 = time.time()
    ew = A.EW_RECALL_SERA
    ctrl = A.AIController("Jazan")
    res = [(n, ov, idx(ctrl, ew, ov)) for n, ov in STEPS]
    T = I.TARGET
    L = ["# Jazan: reinforcing the AI controller to meet both SERA targets", "",
         f"Baseline (SERA 2024): SAIDI {res[0][2]['SAIDI0']:.1f} min, SAIFI {res[0][2]['SAIFI0']:.2f}. Targets: {T['saidi']} min and {T['saifi']}.",
         "Where the remaining interruptions come from after the AI controller (J0): feeder faults 0.63 of 1.62 per consumer-year, LV transformer faults 0.44, upstream trips 0.33, "
         "overloads 0.11, generation shortfall 0.13. The AI cannot act on LV faults, and its zone accuracy is 68%, so the measures below go where it is weakest.", "",
         "## Cumulative steps (mean of 3 simulation seeds)", "", "| Step | SAIDI (min) | SAIFI | meets both targets? |", "|---|---|---|---|"]
    rows = []
    for n, ov, v in res:
        ok = v["SAIDI"] <= T["saidi"] and v["SAIFI"] <= T["saifi"]
        L.append(f"| {n} | {v['SAIDI']:.1f} | {v['SAIFI']:.2f} | {'yes' if ok else 'no'} |")
        rows.append(dict(step=n, SAIDI=round(v["SAIDI"], 2), SAIFI=round(v["SAIFI"], 3), meets=ok))
    with open(os.path.join(HERE, "JAZAN_RESULTS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    L += ["", "Seed-to-seed spread of SAIFI is at most " + f"{max(v['spread'] for _, _, v in res):.2f}" + ".", "",
          "## What each lever assumes", "",
          "- Fault passage indicators (p_fpi 0.95): 95% of feeder faults have their zone read directly from indicators instead of estimated from head measurements.",
          "- Self-resetting LV breakers (lv_auto 0.5): half of LV faults are restored within 5 minutes without a crew (counted as momentary).",
          "- Second source (a_alt 0.6 instead of 0.3): an alternative supply exists after 60% of upstream trips.",
          "- Tie feeders (a_tie 0.8 instead of 0.5): spare-capacity tie available for 80% of faults.",
          "- Automatic restoration (gen_restore 0.8): 80% of load-shedding events are restored within 5 minutes.", ""]
    # sensitivity of the leanest package that meets both targets
    pick = next((i for i, (n, ov, v) in enumerate(res) if v["SAIDI"] <= T["saidi"] and v["SAIFI"] <= T["saifi"] - 0.1), 3)
    name, ov0, base = res[pick]
    L += [f"## Sensitivity of {name.split()[0]} (the first step that meets both targets with a margin of 0.1)", "", "| Case | SAIDI | SAIFI | meets? |", "|---|---|---|---|",
          f"| as above | {base['SAIDI']:.1f} | {base['SAIFI']:.2f} | {'yes' if base['SAIFI'] <= T['saifi'] else 'no'} |"]
    cases = [("indicators work half the time (p_fpi 0.5)", dict(p_fpi=0.5)), ("self-resetting LV breakers help a quarter (lv_auto 0.25)", dict(lv_auto=0.25)),
             ("second source only 45% (a_alt 0.45)", dict(a_alt=0.45)), ("no tie feeders (a_tie 0)", dict(a_tie=0.0))]
    for nm, ch in cases:
        if all(k in ov0 or k == "a_tie" for k in ch):
            v = idx(ctrl, ew, {**ov0, **ch}); L.append(f"| {nm} | {v['SAIDI']:.1f} | {v['SAIFI']:.2f} | {'yes' if v['SAIFI'] <= T['saifi'] else 'no'} |")
    keep = dict(A.ASSUMPTIONS); nz = dict(A.NOISE)
    try:
        A.ASSUMPTIONS.update(p_transient=0.40); cc = A.AIController("Jazan")
        v = idx(cc, ew, ov0); L.append(f"| fewer self-clearing faults (p_transient 0.4) | {v['SAIDI']:.1f} | {v['SAIFI']:.2f} | {'yes' if v['SAIFI'] <= T['saifi'] else 'no'} |")
    finally:
        A.ASSUMPTIONS.clear(); A.ASSUMPTIONS.update(keep)
    try:
        for k in A.NOISE: A.NOISE[k] = nz[k] * 3
        cc = A.AIController("Jazan"); v = idx(cc, ew, ov0)
        L.append(f"| measurement noise x3 | {v['SAIDI']:.1f} | {v['SAIFI']:.2f} | {'yes' if v['SAIFI'] <= T['saifi'] else 'no'} |")
    finally:
        A.NOISE.update(nz)
    L += ["", f"Run time {time.time()-t0:.0f} s. Simulation on our circuit model and assumptions, not field performance."]
    open(os.path.join(HERE, "JAZAN_RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
        lab = [n.split()[0] for n, _, _ in res]
        for a, key, tgt, ttl in ((ax[0], "SAIFI", T["saifi"], "SAIFI (interruptions per consumer-year)"), (ax[1], "SAIDI", T["saidi"], "SAIDI (minutes per consumer-year)")):
            vals = [v[key] for _, _, v in res]
            a.bar(lab, vals, color=["#2F6FB5"] * len(vals)); a.axhline(tgt, color="#0B2A4A", ls="--"); a.text(len(vals) - 0.5, tgt, f" target {tgt}", va="bottom", ha="right", color="#0B2A4A")
            a.set_title(ttl, fontsize=10); a.spines[["top", "right"]].set_visible(False)
            for i, x in enumerate(vals): a.text(i, x, f"{x:.2f}" if key == "SAIFI" else f"{x:.0f}", ha="center", va="bottom", fontsize=8)
        fig.suptitle("Jazan: AI controller plus reinforcement steps (simulation)", fontsize=11)
        fig.tight_layout(); fig.savefig(os.path.join(HERE, "JAZAN_SAIFI.png"), dpi=150)
    except Exception as e:
        print("chart skipped:", e)


if __name__ == "__main__":
    main()
