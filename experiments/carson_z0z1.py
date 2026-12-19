"""Z0/Z1 of a 13.8 kV overhead line from Carson's equations (modified form, Kersting 2017).
z_ii = r_i + 0.00158836 f + j 0.00202237 f [ln(1/GMR_i) + 7.6786 + 0.5 ln(rho/f)]   ohm/mile (GMR, D in ft)
z_ij =       0.00158836 f + j 0.00202237 f [ln(1/D_ij)  + 7.6786 + 0.5 ln(rho/f)]
Z1 = z_s - z_m, Z0 = z_s + 2 z_m (transposed line, three wires, earth return, no neutral conductor).
Phase spacing 2.5, 4.5 and 7.0 ft (Kersting test configuration). Run: python experiments/carson_z0z1.py"""
import numpy as np
# GMR (ft) from the Prysmian TransPowr ACSR catalogue (US edition); r (ohm/mile) at 50 C, the mean of the
# published AC resistances at 25 C and 75 C (Canada edition) converted from ohm/km
COND = {"Merlin": (0.0220, (0.1728 + 0.2068) / 2 * 1.609344), "Quail": (0.0072, (0.4344 + 0.594) / 2 * 1.609344)}
def ratio(gmr, r, rho, f=60.0, D=(2.5, 4.5, 7.0)):
    c = 7.6786 + 0.5 * np.log(rho / f); re = 0.00158836 * f; x = 0.00202237 * f
    zs = r + re + 1j * x * (np.log(1 / gmr) + c)
    zm = np.mean([re + 1j * x * (np.log(1 / d) + c) for d in D])
    return abs(zs + 2 * zm) / abs(zs - zm)
if __name__ == "__main__":
    for n, (g, r) in COND.items():
        print(n, {rho: round(ratio(g, r, rho), 2) for rho in (10, 100, 1000)})
