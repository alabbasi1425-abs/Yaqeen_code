"""Can zone accuracy on single line-to-ground (SLG) faults be recovered?
Zone task only (4 zones, feeder faults). Same simplified signature model as retrain_unbalanced.py
(Z1=Z2, Z0=m*Z1, m ~ U[2,5], range from Carson equations (see chapter), single source). Noise: A.NOISE for current/voltage; residual-current channel
(3I0) noise ASSUMED = 3% relative + 2% of rated absolute.
Variants (all tested on balanced / SLG / mixed held-out sets, fault type never given):
  A  baseline: features [I_head, V_bus], trained on mixture
  B  + residual current 3I0 (what a relay ground element measures)
  C  two-stage with 3I0: fault-type classifier, then one zone model per type
  D  two-stage WITHOUT 3I0 (type inferred from I_head, V_bus only)
Run from project root: python experiments/slg_features_twostage.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as H
from grid_sim import ai_controller as A

def draw(pl, n, rng, kind):
    node = rng.integers(1, 9, n); zone = (node - 1) // 2
    rf = np.exp(rng.normal(np.log(2.0), 1.0, n))
    slg = (rng.random(n) < (0.5 if kind == "mixed" else float(kind == "slg")))
    m = rng.uniform(2, 5, n)
    k = pl.kb + node; z1 = pl.cum[k]
    ib = abs(1.0 / (z1 + rf / pl.zbase13)) * pl.i_base / pl.rated
    vb = abs((z1 + rf / pl.zbase13 - pl.z_bus) / (z1 + rf / pl.zbase13))
    ia = 3.0 / ((2 + m) * z1 + 3 * rf / pl.zbase13)
    isl = abs(ia) * pl.i_base / pl.rated; vsl = abs(1.0 - ia * pl.z_bus * (2 + m) / 3)
    ih = np.where(slg, isl, ib); v = np.where(slg, vsl, vb)
    i0 = np.where(slg, isl, 0.0)
    ih = ih * (1 + A.NOISE["i_rel"] * rng.standard_normal(n)); v = v + A.NOISE["v_abs"] * rng.standard_normal(n)
    i0 = i0 * (1 + 0.03 * rng.standard_normal(n)) + 0.02 * rng.standard_normal(n)
    return np.c_[ih, v], i0[:, None], zone, slg

def sc(p, y): return 100 * (p == y).mean(), 100 * (abs(p - y) <= 1).mean()
mk = lambda: H(max_depth=4, learning_rate=0.08, max_iter=150, random_state=0)
rows = []
for region in ("Jazan", "Riyadh"):
    pl = A.Plant(region); rng = np.random.default_rng(1)
    X, i0, z, s = draw(pl, 12000, rng, "mixed")
    Xi = np.c_[X, i0]
    mA = mk().fit(X, z); mB = mk().fit(Xi, z)
    tC = mk().fit(Xi, s); tD = mk().fit(X, s)
    zs = {t: (mk().fit(Xi[s == t], z[s == t]), mk().fit(X[s == t], z[s == t])) for t in (False, True)}
    def two(tm, Xt, use_i0, Xz):
        t = tm.predict(Xt); out = np.zeros(len(Xt), int)
        for tv in (False, True):
            idx = t == tv
            if idx.any(): out[idx] = zs[tv][0 if use_i0 else 1].predict(Xz[idx] if use_i0 else Xz[idx][:, :2])
        return out, t
    for test in ("balanced", "slg", "mixed"):
        Xt, i0t, zt, st = draw(pl, 6000, np.random.default_rng(99), test); Xti = np.c_[Xt, i0t]
        pC, tp = two(tC, Xti, True, Xti); pD, tq = two(tD, Xt, False, Xt)
        res = {"A": mA.predict(Xt), "B": mB.predict(Xti), "C": pC, "D": pD}
        for v, p in res.items():
            e, w = sc(p, zt); rows.append((region, test, v, e, w))
        print(region, test, "type acc with 3I0: %.1f%%, without: %.1f%%" % (100 * (tp == st).mean(), 100 * (tq == st).mean()), flush=True)
L = ["| Region | Tested on | Variant | Zone exact | Within one |", "|---|---|---|---|---|"]
for r in rows: L.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:.0f}% | {r[4]:.0f}% |")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "slg_features_twostage_RESULTS.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
