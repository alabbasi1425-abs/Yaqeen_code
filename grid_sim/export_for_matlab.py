"""Writes the CSV files the MATLAB scripts read, so Python stays the single source of
parameters, and a table of expected values to compare the Simulink results against.
Usage: python -m grid_sim.export_for_matlab
"""
import pathlib
import numpy as np, pandas as pd
from . import network, outages
from .regions import REGIONS, REGION_NAMES

OUT = pathlib.Path(__file__).resolve().parents[1] / "simulink"


def main():
    rows, exp, cause = [], [], []
    for i, r in enumerate(REGION_NAMES, 1):
        R = REGIONS[r]; ch = network.Chain(r); c = network.conductor(r)
        mid, end = network.feeder_protection(r, "PRIMARY_4"), network.feeder_protection(r, "PRIMARY_8")
        s = ch.solve(1.0)
        rows.append(dict(idx=i, region=r.replace(" ", "_"), saifi=R["saifi"], saidi=R["saidi"], caidi=R["caidi"], auto=R["auto"],
                         tx_km=R["tx_km"], feeder_km=R["feeder_km"], conductor=R["conductor"],
                         r_feeder_ohm_km=c["resistance_25c_ohm_per_m"] * 1000, x_feeder_ohm_km=0.38,
                         rated_a=network.rated_a(r), s_feeder_mva=ch.s_total_pu * network.SBASE,
                         sec_rating_mva=ch.sec_rating_mva, pickup_a=end["pickup_a"],
                         t_clear_mid_s=mid["clear_s"], t_clear_end_s=end["clear_s"]))
        exp.append(dict(idx=i, region=r.replace(" ", "_"), head_current_a=s["i_head_a"], v_end_primary_pu=s["V"][-2], v_secondary_pu=s["V"][-1],
                        v_dist_bus_pu=s["V"][network.Chain(r).names.index("DIST_SUBSTATION_13.8kV")],
                        i_fault_mid_ka=mid["i_fault_a"] / 1000, i_fault_end_ka=end["i_fault_a"] / 1000,
                        sag_dist_bus_end_fault_pu=end["dist_bus_sag_pu"], loss_pct=100 * s["losses_pu"] / s["p_load_pu"]))
        cal = outages.calibration(r)
        for cn, m in cal["mean_min"].items():
            cause.append(dict(idx=i, region=r.replace(" ", "_"), cause=cn, rate_per_year=cal["rate_per_year"][cn], mean_min=m))
    OUT.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "yq_region_params.csv", index=False)
    pd.DataFrame(exp).to_csv(OUT / "yq_expected_values.csv", index=False)
    pd.DataFrame(cause).to_csv(OUT / "yq_cause_means.csv", index=False)
    print("written to", OUT)


if __name__ == "__main__":
    main()
