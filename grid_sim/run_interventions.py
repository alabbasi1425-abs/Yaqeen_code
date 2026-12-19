"""Run the intervention scenarios: Jazan first, then all 13 regions. Writes INTERVENTIONS_RESULTS.md/.csv/.png."""
import csv, os
import numpy as np
from . import interventions as I
from .regions import REGION_NAMES, REGIONS

HERE = os.path.dirname(os.path.abspath(__file__))
S0, S2, S3, S4 = "S0 baseline", "S2 reclosers", "S3 reclosers + indicators", "S4 full (+ isolation/restoration)"
S5 = "S5 S4 + early warning, load and dispatch"


def main():
    rows = I.table()
    by = {(r["region"], r["scenario"]): r for r in rows}
    with open(os.path.join(HERE, "INTERVENTIONS_RESULTS.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    L = ["# Intervention scenarios: outage minutes (SAIDI) before and after", "",
         "Baseline = SERA 2024 official regional SAIDI/SAIFI. Intervention effects are ASSUMPTIONS (see interventions.py);",
         "this is scenario analysis, not a prediction. Cost tiers are relative placeholders (FPI 1, recloser 2, FDIR 3), not prices.",
         "Targets (SERA 2025 report, national): SAIDI 69 min, SAIFI 1.48, applied to each region as our framing.", "",
         "## Step 1 - Jazan", "", "| Scenario | cost | SAIFI | CAIDI | SAIDI | saved min | saved % | sens. range of saved min |", "|---|---|---|---|---|---|---|---|"]
    for n in I.SCENARIOS:
        r = by[("Jazan", n)]
        sens = "-" if n == S0 else "%.0f to %.0f (median %.0f)" % (lambda t: (t[0], t[2], t[1]))(I.sensitivity("Jazan", n))
        L.append(f"| {n} | {r['cost_units']} | {r['SAIFI']:.2f} | {r['CAIDI']:.1f} | {r['SAIDI']:.1f} | {r['saved_min']:.1f} | {r['saved_pct']:.0f}% | {sens} |")
    mc0, mf0 = I.monte_carlo("Jazan", S0, n_feeders=500, n_years=200)
    mc3, mf3 = I.monte_carlo("Jazan", S3, n_feeders=500, n_years=200)
    L += ["", f"Monte Carlo check (Jazan, 500 feeders x 200 years): SAIDI {mc0.mean():.1f} -> {mc3.mean():.1f} min under S3 "
          f"(analytic {by[('Jazan', S0)]['SAIDI']:.1f} -> {by[('Jazan', S3)]['SAIDI']:.1f}); SAIFI {mf0.mean():.2f} -> {mf3.mean():.2f}.", "",
          "## Step 2 - all 13 regions, SAIDI (min/year)", "", "| Region | baseline | S1 | S2 | S3 low-cost | S4 full | saved S3 (min / %) | saved S4 (min / %) | S3 meets SAIDI+SAIFI target? | S4 meets? | S5 SAIDI | S5 saved (min / %) | S5 meets? |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in REGION_NAMES:
        g = lambda n: by[(r, n)]
        ok = lambda n: "yes" if g(n)["meets_saidi"] and g(n)["meets_saifi"] else "no"
        L.append(f"| {r} | {g(S0)['SAIDI']:.1f} | {g('S1 fault indicators')['SAIDI']:.1f} | {g(S2)['SAIDI']:.1f} | {g(S3)['SAIDI']:.1f} | {g(S4)['SAIDI']:.1f} | "
                 f"{g(S3)['saved_min']:.1f} / {g(S3)['saved_pct']:.0f}% | {g(S4)['saved_min']:.1f} / {g(S4)['saved_pct']:.0f}% | {ok(S3)} | {ok(S4)} | {g(S5)['SAIDI']:.1f} | {g(S5)['saved_min']:.1f} / {g(S5)['saved_pct']:.0f}% | {ok(S5)} |")
    L += ["", "## SAIFI (interruptions/year)", "", "| Region | baseline | S3 | S4 | S5 |", "|---|---|---|---|---|"]
    for r in REGION_NAMES:
        L.append(f"| {r} | {by[(r, S0)]['SAIFI']:.2f} | {by[(r, S3)]['SAIFI']:.2f} | {by[(r, S4)]['SAIFI']:.2f} | {by[(r, S5)]['SAIFI']:.2f} |")
    L += ["", "## Which scenario saves most minutes per cost unit (share of 144 assumption combinations)", ""]
    for r in ("Jazan", "Najran", "Riyadh"):
        L.append(f"- {r}: " + ", ".join(f"{n} {100*v:.0f}%" for n, v in I.best_per_cost(r).items() if v > 0))
    open(os.path.join(HERE, "INTERVENTIONS_RESULTS.md"), "w").write("\n".join(L) + "\n")

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    order = sorted(REGION_NAMES, key=lambda r: -by[(r, S0)]["SAIDI"])
    x = np.arange(len(order)); wd = 0.27
    fig, ax = plt.subplots(figsize=(10, 5), dpi=150)
    for i, (n, c, lab) in enumerate(((S0, "#9AA3AD", "Baseline (SERA 2024)"), (S3, "#2F6FB5", "Low-cost: reclosers + fault indicators"), (S4, "#0B2A4A", "Full: + isolation/restoration"))):
        ax.bar(x + (i - 1) * (wd + 0.02), [by[(r, n)]["SAIDI"] for r in order], wd, color=c, label=lab)
    ax.axhline(I.TARGET["saidi"], color="black", lw=1, ls="--"); ax.text(len(order) - 0.5, I.TARGET["saidi"] + 2, "target 69 min", ha="right", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels(order, rotation=30, ha="right", fontsize=9); ax.set_ylabel("SAIDI (min/year)")
    ax.set_title("Outage minutes per year by region: before and after (assumed effect sizes)", fontsize=11, loc="left")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(HERE, "INTERVENTIONS_SAIDI.png"))
    nat = lambda n: np.mean([by[(r, n)]["SAIDI"] for r in REGION_NAMES])
    print("\n".join(L)); print("simple mean over regions:", {n: round(nat(n), 1) for n in (S0, S3, S4)})


if __name__ == "__main__":
    main()
