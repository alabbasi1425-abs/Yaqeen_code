"""Runs the whole reference model and writes grid_sim/RESULTS.md.
Usage:  python -m grid_sim.run_all            (about 2-4 minutes)
"""
import pathlib, time
import numpy as np
from . import network, frequency, outages, dataset, predict
from .regions import REGIONS, REGION_NAMES

OUT = pathlib.Path(__file__).with_name("RESULTS.md")


def main(n_feeders=100, n_years=8):
    t0 = time.time(); L = []
    w = L.append
    w("# YAQEEN grid_sim: results of the reference model (synthetic)\n")
    w("All results come from simulation. Official inputs: SERA 2024 SAIDI/SAIFI per region and the SAGC (May 2026) frequency/voltage limits. "
      "Everything electrical, the cause mix, the restoration times and the hazard sensitivities are ASSUMED (see the module docstrings).\n")

    w("## 1. Calibration check against SERA (400,000 feeder-years per region)\n")
    w("| Region | SAIFI SERA | SAIFI model | CAIDI SERA | CAIDI model | SAIDI SERA | SAIDI model |\n|---|---|---|---|---|---|---|")
    rng = np.random.default_rng(0)
    for r in REGION_NAMES:
        ix = outages.indices(outages.simulate_years(r, 400000, rng)); R = REGIONS[r]
        w(f"| {r} | {R['saifi']:.2f} | {ix['SAIFI']:.2f} | {R['caidi']:.1f} | {ix['CAIDI']:.1f} | {R['saidi']:.1f} | {ix['SAIDI']:.1f} |")
    w("\nThe model reproduces SERA by construction (calibration). This checks the code, not the assumptions.\n")

    w("## 2. Electrical state and protection per region (design point = 60% of rated ampacity, balanced fault at the feeder end)\n")
    w("| Region | Conductor | Feeder km | Head current A | V end of primary (pu) | V secondary (pu) | Losses % | Fault current kA | Relay time s | Dist. bus sag (pu) |\n|---|---|---|---|---|---|---|---|---|---|")
    for r in REGION_NAMES:
        ch = network.Chain(r); s = ch.solve(1.0); p = network.feeder_protection(r)
        w(f"| {r} | {REGIONS[r]['conductor']} | {REGIONS[r]['feeder_km']} | {s['i_head_a']:.0f} | {s['V'][-2]:.3f} | {s['V'][-1]:.3f} | {100*s['losses_pu']/s['p_load_pu']:.1f} | {p['i_fault_a']/1000:.2f} | {p['relay_s']:.2f} | {p['dist_bus_sag_pu']:.2f} |")
    w("\n## 3. System frequency after loss of generation (H=4 s, droop 5%, assumed UFLS 59.3/59.0/58.7 Hz)\n")
    w("| Lost generation | Initial RoCoF Hz/s | Nadir Hz | Steady state Hz | UFLS stages | Load shed | Time below 59.9 Hz (s) |\n|---|---|---|---|---|---|---|")
    for g in (0.03, 0.05, 0.10, 0.15, 0.20, 0.30):
        r = frequency.simulate(g)
        w(f"| {int(g*100)}% | {r['rocof0_hz_s']:.2f} | {r['nadir_hz']:.2f} | {r['f_ss_hz']:.2f} | {len(r['stages'])} | {100*r['shed_pu']:.0f}% | {r['t_below_599']:.0f} |")
    w("\nSAGC clause 2.10.2: normal band 59.9-60.1 Hz; Table 1 allows 57.0 Hz and above for the listed times. "
      "A governor-only response settles outside the normal band for losses of 5% and more, so restoration to the band needs secondary control, which is not modelled.\n")

    w(f"## 4. Outage predictor ({n_feeders} feeders x {n_years} years x 13 regions, last 2 years held out)\n")
    df = dataset.make_dataset(n_feeders=n_feeders, n_years=n_years, seed=0)
    res = predict.run(df)
    w(f"Test feeder-days: {res['n_test']:,}; interruptions: {res['n_pos']:,}; base rate per feeder-day: {res['base_rate']:.4f}.\n")
    w("| Metric | Model | Ceiling (generator's own hazard) |\n|---|---|---|")
    w(f"| ROC-AUC | {res['auc']:.3f} | {res['ceiling_auc']:.3f} |")
    w(f"| PR-AUC (base rate {res['base_rate']:.4f}) | {res['pr_auc']:.3f} | |")
    for fa in predict.BUDGETS:
        w(f"| Interruptions warned of at {fa} false alerts per feeder-year | {100*res['recall'][fa]:.0f}% | {100*res['ceiling_recall'][fa]:.0f}% |")
    d = res["duration"]
    w(f"\nDuration given an interruption ({d['n_events']:,} test events): MAE {d['mae_model']:.1f} min with the model vs {d['mae_regional_mean']:.1f} min predicting the regional mean; "
      f"R2 on log duration {d['r2_log_model']:.2f} vs {d['r2_log_regional_mean']:.2f}.\n")
    w("| Region | Predicted interruptions/feeder-year | Observed | SERA SAIFI | Predicted risk min/feeder-year | Observed | SERA SAIDI |\n|---|---|---|---|---|---|---|")
    for (r, ph, ob, sf), (_, rk, ro, sd) in zip(res["calibration"], res["risk"]):
        w(f"| {r} | {ph:.2f} | {ob:.2f} | {sf:.2f} | {rk:.0f} | {ro:.0f} | {sd:.0f} |")
    w("\nHow to read this: the occurrence model reaches the ceiling set by the assumed hazard, so it recovers the assumed relationships and nothing more. "
      "The absolute recall values depend on the assumed hazard sensitivities and must not be quoted as field performance. "
      "The duration model gains little over the regional mean because restoration time is mostly random in the assumed model.\n")
    w(f"Run time: {time.time()-t0:.0f} s.")
    OUT.write_text("\n".join(L), encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
