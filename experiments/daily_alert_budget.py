import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_curve, roc_auc_score
from scipy.optimize import brentq

def gen(rng, n, intercept):
    temp = rng.normal(32, 8, n).clip(5, 50); wind = rng.gamma(2, 3, n)
    load = rng.beta(2, 3, n) * 1.3
    volt = rng.normal(0, 2.2, n) + 3.0 * np.maximum(load - 0.85, 0)
    freq = 60 + rng.normal(0, 0.04, n) - 0.6 * np.maximum(load - 0.9, 0)
    dist = rng.uniform(0, 1, n)
    logit = (intercept + 0.55 * np.abs(volt) + 6.0 * np.maximum(np.abs(freq - 60) - 0.1, 0)
             + 2.1 * np.maximum(load - 0.85, 0) + 0.035 * np.maximum(temp - 38, 0) + 0.02 * wind + 0.9 * dist)
    X = np.c_[temp, wind, load, volt, freq, dist]
    return X, 1 / (1 + np.exp(-logit))

def run(saifi, seed=0, n=400000):
    target = saifi / 365.0                 # faults per feeder-day (whole-feeder trip, SAIFI = faults per feeder-year)
    rng = np.random.default_rng(seed)
    f = lambda b: gen(np.random.default_rng(99), 200000, b)[1].mean() - target
    b = brentq(f, -30, 5)
    X, p = gen(rng, n, b); y = rng.binomial(1, p)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.4, random_state=1, stratify=y)
    gb = GradientBoostingClassifier(n_estimators=150, max_depth=2, learning_rate=0.05, random_state=1).fit(Xtr, ytr)
    s = gb.predict_proba(Xte)[:, 1]
    fpr, tpr, _ = roc_curve(yte, s)
    print(f'\nSAIFI {saifi}: prevalence per feeder-day {y.mean():.4f}  ROC-AUC {roc_auc_score(yte, s):.3f}  test positives {int(yte.sum())}')
    print('  false alerts/feeder-year | FPR      | recall (faults caught 24h ahead)')
    for fa in (3, 12, 52, 365 * 0.1):
        t = fa / (365 * (1 - y.mean()))
        i = np.searchsorted(fpr, t); i = min(i, len(tpr) - 1)
        print(f'  {fa:>10.0f}               | {fpr[i]:.4f}  | {tpr[i]:.3f}')
for s in (1.58, 4.41):
    run(s)
