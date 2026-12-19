"""Load management on top of the AI controller: effect on SAIDI/SAIFI in all 13 regions, Jazan sensitivity,
and protection of critical customers. Writes LOAD_MANAGEMENT_RESULTS.md / .csv.
Every load-class share and the availability of remote load control are scenario inputs (ASSUMED), not data."""
import csv, os, time
import numpy as np
from . import ai_controller as A, interventions as I, load_management as LM, frequency
from .regions import REGION_NAMES

HERE = os.path.dirname(os.path.abspath(__file__))
T = I.TARGET
SEEDS = (7, 8, 9)
LM_ON = dict(lm_avail=0.8)


def idx(ctrl, region, ew, ov):
    r = [A.regional_indices(region, ctrl, early_warning_recall=ew, ov=ov, seed=s, n=30000) for s in SEEDS]
    return dict(SAIDI=float(np.mean([x["SAIDI1"] for x in r])), SAIFI=float(np.mean([x["SAIFI1"] for x in r])),
                SAIDI0=r[0]["SAIDI0"], SAIFI0=r[0]["SAIFI0"])


def ok(v):
    return v["SAIDI"] <= T["saidi"] and v["SAIFI"] <= T["saifi"]


def critical_table():
    """Critical customers interrupted per event: uniform / baseline behaviour against priority load management."""
    rows = []
    for g in (0.05, 0.15, 0.25):
        s = LM.ufls_shed(g)
        rows.append((f"generation loss {int(g*100)}% (UFLS sheds {s*100:.0f}% of load)", s, LM.critical_curtailed(s) * LM.CLASSES[-1][2]))
    for ld in (1.2, 1.5, 1.7):
        need = 1 - 1 / ld
        rows.append((f"overload at {ld:.1f} x rating (curtail {need*100:.0f}% of load)", 1.0, LM.critical_curtailed(need) * LM.CLASSES[-1][2]))
    return rows


def main():
    t0 = time.time(); ew = A.EW_RECALL_SERA
    rows = []; ctrls = {}
    for r in REGION_NAMES:
        c = A.AIController(r); ctrls[r] = c
        a = idx(c, r, ew, {}); b = idx(c, r, ew, LM_ON)
        rows.append(dict(region=r, SAIDI0=a["SAIDI0"], SAIFI0=a["SAIFI0"], SAIDI_ai=a["SAIDI"], SAIFI_ai=a["SAIFI"], meets_ai=ok(a),
                         SAIDI_lm=b["SAIDI"], SAIFI_lm=b["SAIFI"], meets_lm=ok(b)))
    with open(os.path.join(HERE, "LOAD_MANAGEMENT_RESULTS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    yn = lambda b: "yes" if b else "no"

    # Jazan sensitivity
    jc = ctrls["Jazan"]; sens = []
    base = idx(jc, "Jazan", ew, {})
    sens.append(("AI controller alone", base))
    for av in (0.3, 0.5, 0.8, 1.0):
        sens.append((f"+ load management, remote control works in {int(av*100)}% of events", idx(jc, "Jazan", ew, dict(lm_avail=av))))
    saved = LM.CLASSES
    LM.CLASSES = [("industrial / large interruptible", 0.15, 0.10), ("commercial", 0.25, 0.15), ("residential", 0.52, 0.74), ("critical (hospital, water, telecom)", 0.08, 0.01)]
    sens.append(("+ load management 80%, large customers are 10% of customers (not 3%)", idx(jc, "Jazan", ew, LM_ON)))
    LM.CLASSES = [("industrial / large interruptible", 0.05, 0.03), ("commercial", 0.15, 0.12), ("residential", 0.72, 0.84), ("critical (hospital, water, telecom)", 0.08, 0.01)]
    sens.append(("+ load management 80%, only 20% of load is curtailable (not 40%)", idx(jc, "Jazan", ew, LM_ON)))
    LM.CLASSES = saved
    sens.append(("+ load management 80% and indicators + LV breakers (P2)", idx(jc, "Jazan", ew, dict(LM_ON, p_fpi=0.95, lv_auto=0.5))))
    sens.append(("P2 without load management (for comparison)", idx(jc, "Jazan", ew, dict(p_fpi=0.95, lv_auto=0.5))))

    L = ["# Load management on top of the AI controller", "",
         "What it does: when an overload or an under-frequency load-shedding event forces load off, the controller curtails low-priority load first "
         "(industrial / large interruptible, then commercial, then residential, critical last) instead of tripping the whole feeder or shedding all customers alike. "
         "The load removed is the same, so the frequency response does not change; fewer customers lose supply.", "",
         "## Assumed priority classes (scenario inputs, not data)", "", "| Class | Share of feeder load | Share of customers |", "|---|---|---|"]
    for n, ld, cu in LM.CLASSES:
        L.append(f"| {n} | {ld*100:.0f}% | {cu*100:.0f}% |")
    L += ["", f"Remote load control assumed to work in 80% of the overload / load-shedding events (lm_avail 0.8). UFLS stages as in grid_sim.frequency (assumed NERC/ERCOT-style pattern, {frequency.UFLS_STAGES}).", "",
          f"## All 13 regions (AI controller + early warning, with and without load management; mean of 3 seeds)", "",
          "| Region | SAIDI before | SAIFI before | AI: SAIDI | AI: SAIFI | AI meets? | + LM: SAIDI | + LM: SAIFI | + LM meets? |", "|---|---|---|---|---|---|---|---|---|"]
    for q in rows:
        L.append(f"| {q['region']} | {q['SAIDI0']:.1f} | {q['SAIFI0']:.2f} | {q['SAIDI_ai']:.1f} | {q['SAIFI_ai']:.2f} | {yn(q['meets_ai'])} | {q['SAIDI_lm']:.1f} | {q['SAIFI_lm']:.2f} | {yn(q['meets_lm'])} |")
    L += ["", f"Regions meeting both targets: AI alone {sum(q['meets_ai'] for q in rows)} of 13, with load management {sum(q['meets_lm'] for q in rows)} of 13.", "",
          "## Jazan: sensitivity of the load-management result", "", "| Case | SAIDI (min) | SAIFI | meets both targets? |", "|---|---|---|---|"]
    for n, v in sens:
        L.append(f"| {n} | {v['SAIDI']:.1f} | {v['SAIFI']:.2f} | {yn(ok(v))} |")
    L += ["", "## Critical customers protected", "",
          "Critical customers (hospitals, water pumping, telecom; 1% of customers in our class table) interrupted per event, as a percentage of ALL customers; baseline = uniform shedding or feeder trip.", "",
          "| Event | Baseline | With load management |", "|---|---|---|"]
    for n, b, w in critical_table():
        L.append(f"| {n} | {b*LM.CLASSES[-1][2]*100:.2f}% of all customers | {w*100:.2f}% of all customers |")
    L += ["", "Simulation on our circuit model and assumptions; the class table and the availability of remote load control are scenario inputs. "
          f"Run time {time.time()-t0:.0f} s."]
    open(os.path.join(HERE, "LOAD_MANAGEMENT_RESULTS.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
