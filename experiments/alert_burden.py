import sys, numpy as np, pandas as pd
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from model import _make_region_frame, REGION_SAIDI, FEATURES, LOW_AUTOMATION_REGIONS
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_curve, roc_auc_score
rng = np.random.default_rng(42)
df = pd.concat([_make_region_frame(r, s, 6000, rng) for r, s in REGION_SAIDI.items()], ignore_index=True)
dfb = df[~df['sparse']]
Xtr, Xte, ytr, yte = train_test_split(dfb[FEATURES], dfb['fault'], test_size=0.3, random_state=1, stratify=dfb['fault'])
gb = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, random_state=1).fit(Xtr, ytr)
p = gb.predict_proba(Xte)[:, 1]
fpr, tpr, thr = roc_curve(yte, p)
print('synthetic prevalence', round(float(dfb['fault'].mean()), 4), ' ROC-AUC', round(roc_auc_score(yte, p), 3))
W = 365 * 48  # 30-minute windows per feeder-year
pi_syn = float(yte.mean())
def at_fpr(t):
    i = np.searchsorted(fpr, t); return float(tpr[min(i, len(tpr)-1)]), float(fpr[min(i, len(fpr)-1)])
print('\nRecall available at a chosen false-positive rate (synthetic test set):')
for t in (0.001, 0.003, 0.01, 0.03, 0.05):
    r, f = at_fpr(t); print(f'  FPR<={t:.3f}: recall {r:.3f}')
# Official SAIFI 2024 (interruptions / consumer / year) -> faults per feeder-year, whole-feeder trip (no automation) => lambda = SAIFI
for name, saifi in (('Kingdom avg', 1.58), ('Jazan', 4.41), ('Riyadh', 0.96)):
    pi_real = saifi / W
    print(f'\n{name}: SAIFI {saifi} -> ~{saifi:.2f} faults/feeder-year -> prevalence per 30-min window = {pi_real:.2e} (synthetic data uses {pi_syn:.3f}; ratio {pi_syn/pi_real:.0f}x)')
    print('  FPR  recall  false alerts/feeder-year  precision(real prevalence)  1 true alert per N alerts')
    for t in (0.0005, 0.001, 0.003, 0.01, 0.0446):
        r, f = at_fpr(t)
        fa = f * (1 - pi_real) * W
        prec = r * pi_real / (r * pi_real + f * (1 - pi_real))
        print(f'  {f:.4f}  {r:.3f}  {fa:8.1f}   {prec:.4f}   {1/prec:8.0f}')
