"""Run the AI controller on all 13 regions (Jazan first). Writes AI_RESULTS.md / .csv / .png."""
import csv, os, time
import numpy as np
from . import ai_controller as A, interventions as I
from .regions import REGIONS, REGION_NAMES

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = I.TARGET


def main():
    t0 = time.time()
    ew = A.EW_RECALL_SERA
    order = ["Jazan"] + [r for r in REGION_NAMES if r != "Jazan"]
    rows, ev_rows = [], {}
    for r in order:
        c = A.AIController(r)
        ev = c.evaluate(); ev_rows[r] = ev
        a = A.regional_indices(r, c)
        b = A.regional_indices(r, c, early_warning_recall=ew)
        s3 = I.indices(r, I.SCENARIOS["S3 reclosers + indicators"])
        rows.append(dict(region=r, SAIDI0=a["SAIDI0"], SAIFI0=a["SAIFI0"], SAIDI_ai=a["SAIDI1"], SAIFI_ai=a["SAIFI1"],
                         SAIDI_ai_ew=b["SAIDI1"], SAIFI_ai_ew=b["SAIFI1"], SAIDI_s3=s3["SAIDI"], SAIFI_s3=s3["SAIFI"],
                         saved_min=a["SAIDI0"] - b["SAIDI1"], saved_pct=100 * (1 - b["SAIDI1"] / a["SAIDI0"]),
                         saifi_pct=100 * (1 - b["SAIFI1"] / a["SAIFI0"]),
                         meets=(b["SAIDI1"] <= TARGET["saidi"]) and (b["SAIFI1"] <= TARGET["saifi"])))
    with open(os.path.join(HERE, "AI_RESULTS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    c = A.AIController("Jazan"); tr = A.trace_event(c)
    L = ["# AI controller on the circuit model: detection, location, action", "",
         "Events come from the circuit model (head current, bus voltage, frequency). Classifiers are trained on simulated events with measurement noise and scored on events they never saw.",
         "Assumptions (scenario inputs, not measurements): " + ", ".join(f"{k}={v}" for k, v in A.ASSUMPTIONS.items()) + ".",
         f"Early-warning recall used: {ew:.2f} at 12 false alerts per feeder-year (grid_sim.predict, simulated data).", "",
         "## Worked event (Jazan, fault at feeder section 6, 2 ohm fault resistance)", "",
         f"- Circuit: head current {tr['i_head_a']:.0f} A ({tr['i_head_over_rated']:.1f} x rated), bus voltage {tr['v_bus_pu']:.2f} pu, relay trips in {tr['relay_trip_s']:.2f} s.",
         f"- AI: class {tr['ai_class']} (confidence {tr['ai_confidence']:.2f}); true zone {tr['true_zone']}; transient verdict: {tr['ai_says_transient']}.", "",
         "## Held-out accuracy of the AI (events never seen in training)", "",
         "| Region | event class | cause only | feeder zone | zone within 1 | transient accuracy | transient recall | permanent recall |", "|---|---|---|---|---|---|---|---|"]
    for r in order:
        e = ev_rows[r]
        L.append(f"| {r} | {100*e['class_accuracy']:.1f}% | {100*e['cause_accuracy']:.1f}% | {100*e['zone_accuracy']:.1f}% | {100*e['zone_within_one']:.1f}% | {100*e['transient_accuracy']:.1f}% | {100*e['transient_recall']:.1f}% | {100*e['permanent_recall']:.1f}% |")
    L += ["", "## Result: SAIDI and SAIFI before and after (non-automated feeders equipped)", "",
          "| Region | SAIDI before | with AI | + early warning | saved min / % | SAIFI before | with AI + warning | meets 69 min and 1.48? | S3 devices only (SAIDI) |", "|---|---|---|---|---|---|---|---|---|"]
    for q in rows:
        L.append(f"| {q['region']} | {q['SAIDI0']:.1f} | {q['SAIDI_ai']:.1f} | {q['SAIDI_ai_ew']:.1f} | {q['saved_min']:.1f} / {q['saved_pct']:.0f}% | {q['SAIFI0']:.2f} | {q['SAIFI_ai_ew']:.2f} | {'yes' if q['meets'] else 'no'} | {q['SAIDI_s3']:.1f} |")
    # ablations on Jazan
    cj = A.AIController("Jazan")
    base = A.regional_indices("Jazan", cj, early_warning_recall=ew)
    keep = dict(A.ASSUMPTIONS)
    abl = [("AI controller + early warning (as above)", dict(), base)]
    for name, ch in (("no tie feeders (a_tie 0)", dict(a_tie=0.0)), ("no alternative source (a_alt 0)", dict(a_alt=0.0)),
                     ("no load transfer (a_load_transfer 0)", dict(a_load_transfer=0.0)), ("fewer transient faults (p_transient 0.4)", dict(p_transient=0.40)),
                     ("less locating time (s_loc 0.25)", dict(s_loc=0.25))):
        A.ASSUMPTIONS.update(ch)
        try:
            cc = A.AIController("Jazan"); abl.append((name, ch, A.regional_indices("Jazan", cc, early_warning_recall=ew)))
        finally:
            A.ASSUMPTIONS.clear(); A.ASSUMPTIONS.update(keep)
    L += ["", "## Jazan: how much each assumption matters", "", "| Case | SAIDI | SAIFI |", "|---|---|---|"]
    for name, _, v in abl:
        L.append(f"| {name} | {v['SAIDI1']:.1f} ({100*(1-v['SAIDI1']/v['SAIDI0']):.0f}% saved) | {v['SAIFI1']:.2f} |")
    # noise robustness
    nz = dict(A.NOISE)
    L += ["", "## Jazan: sensitivity of the AI to measurement noise", "", "| Noise multiplier | zone accuracy | SAIDI with AI |", "|---|---|---|"]
    for mult in (1, 3, 6):
        for k in A.NOISE: A.NOISE[k] = nz[k] * mult
        try:
            cn = A.AIController("Jazan"); e = cn.evaluate(); v = A.regional_indices("Jazan", cn, early_warning_recall=ew)
            L.append(f"| x{mult} | {100*e['zone_accuracy']:.1f}% | {v['SAIDI1']:.1f} |")
        finally:
            A.NOISE.update(nz)
    L += ["", f"Run time {time.time()-t0:.0f} s. Everything above is simulation on our circuit model and our assumptions; it is not field performance."]
    open(os.path.join(HERE, "AI_RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    srt = sorted(rows, key=lambda q: -q["SAIDI0"]); x = np.arange(len(srt)); wd = 0.27
    fig, ax = plt.subplots(figsize=(10, 5), dpi=150)
    for i, (key, col, lab) in enumerate((("SAIDI0", "#9AA3AD", "Baseline (SERA 2024)"), ("SAIDI_s3", "#2F6FB5", "Devices only (reclosers + indicators)"), ("SAIDI_ai_ew", "#0B2A4A", "AI controller + early warning"))):
        ax.bar(x + (i - 1) * (wd + 0.02), [q[key] for q in srt], wd, color=col, label=lab)
    ax.axhline(TARGET["saidi"], color="black", lw=1, ls="--"); ax.text(len(srt) - 0.5, TARGET["saidi"] + 2, "target 69 min", ha="right", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels([q["region"] for q in srt], rotation=30, ha="right", fontsize=9); ax.set_ylabel("SAIDI (min/year)")
    ax.set_title("Outage minutes per year: baseline, devices only, AI controller (simulation)", fontsize=11, loc="left")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(HERE, "AI_SAIDI.png"))


if __name__ == "__main__":
    main()
