"""Writes the parameters the live Simulink model is built from, taken from the same grid_sim circuit the
Python side uses, so both plants have the same impedances and loads.
Run from the project root:  python simulink/export_live_params.py
Upstream chain (380 kV line, transformers, 132 kV line) is collapsed to a Thevenin source at the 13.8 kV bus;
the 0.38 kV secondary load is lumped on feeder section 8 (its series impedance is neglected)."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from grid_sim import network, ai_controller as A
from grid_sim.regions import REGION_NAMES

here = os.path.dirname(os.path.abspath(__file__))
bus_rows, fe_rows = [], []
for reg in REGION_NAMES:
    plant = A.Plant(reg); ch = plant.ch; kb = plant.kb
    zb = plant.z_bus                                   # pu on SBASE, Thevenin impedance at the 13.8 kV bus
    scc = network.SBASE / abs(zb); xr = zb.imag / zb.real
    bus_rows.append(dict(region=reg, e_pu=network.V_SRC, scc_mva=round(scc, 2), xr=round(xr, 2), rated_a=round(plant.rated, 1),
                         pickup_a=round(network.RELAY_PICKUP_FACTOR * plant.rated, 1), tie_pu=0.97, kv=13.8))
    zbase = 13.8 ** 2 / network.SBASE
    for k in range(1, 9):
        z = ch.z[kb + k] * zbase
        w = ch.load_w[kb + k] + (ch.load_w[-1] if k == 8 else 0.0)
        s = ch.s_total_pu * w * (0.95 + 0.312j) * network.SBASE
        fe_rows.append(dict(region=reg, section=k, r_ohm=round(z.real, 5), x_ohm=round(z.imag, 5), p_mw=round(s.real, 5), q_mvar=round(s.imag, 5)))
for name, rows in (("yq_live_bus.csv", bus_rows), ("yq_live_feeder.csv", fe_rows)):
    with open(os.path.join(here, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("written", len(bus_rows), "regions")
