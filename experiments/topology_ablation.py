"""
Experiment: does adding REAL feeder-topology information (distance from
substation, downstream consumer count) to the model's features improve
fault prediction, compared to the current 5-feature model that ignores
position in the network entirely?

Physical motivation (real, not invented): voltage drop along a
distribution feeder increases with electrical distance from the
substation (V_drop proportional to I x Z x distance) — a standard
distribution-engineering fact. Segments further from the substation
also tend to have longer real-world fault exposure (more conductor
length, more weather/vegetation exposure). So a synthetic feeder-level
dataset where these effects are present is a defensible test of
whether topology-aware features add real value — tested honestly,
not assumed.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, precision_recall_curve, auc as sk_auc

N_SEGMENTS = 9
N_SAMPLES_PER_SEGMENT = 3000


def pr_auc(y_true, scores):
    p, r, _ = precision_recall_curve(y_true, scores)
    return sk_auc(r, p)


def make_dataset(rng, use_topology_effect: bool):
    rows = []
    for _ in range(N_SAMPLES_PER_SEGMENT):
        for seg in range(N_SEGMENTS):
            distance = seg / (N_SEGMENTS - 1)  # 0 = at substation, 1 = end of line
            downstream_consumers = (N_SEGMENTS - seg) * 150  # more segments left = more downstream consumers

            temp = rng.normal(32, 8)
            wind = rng.gamma(2, 3)
            load_ratio = np.clip(rng.normal(0.55, 0.15), 0.1, 1.4)
            frequency_hz = 60.0 + rng.normal(0, 0.03)
            voltage_dev_pct = rng.normal(0, 1.5)
            base_fault_rate = 0.04

            if use_topology_effect:
                # real physics: voltage drop grows with distance from substation
                voltage_dev_pct -= distance * rng.uniform(1.5, 3.5)
                # real-world pattern: more exposure (line length/weather) further out
                base_fault_rate = 0.02 + distance * 0.05

            fault = rng.random() < base_fault_rate
            rows.append({
                "temp": temp, "wind": wind, "load_ratio": load_ratio,
                "voltage_dev_pct": voltage_dev_pct, "frequency_hz": frequency_hz,
                "distance_from_substation": distance,
                "downstream_consumers": downstream_consumers,
                "fault": int(fault),
            })
    return pd.DataFrame(rows)


rng = np.random.default_rng(42)
df = make_dataset(rng, use_topology_effect=True)

baseline_features = ["temp", "wind", "load_ratio", "voltage_dev_pct", "frequency_hz"]
topo_features = baseline_features + ["distance_from_substation", "downstream_consumers"]

idx_tr, idx_te = train_test_split(df.index, test_size=0.3, random_state=1, stratify=df["fault"])
train, test = df.loc[idx_tr], df.loc[idx_te]

print("Fault rate in this synthetic benchmark:", df["fault"].mean().round(4))
print()

print("=== BASELINE (5 features, current model, no topology awareness) ===")
gb_base = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, random_state=1)
gb_base.fit(train[baseline_features], train["fault"])
proba_base = gb_base.predict_proba(test[baseline_features])[:, 1]
print(f"ROC-AUC={roc_auc_score(test['fault'], proba_base):.4f}  PR-AUC={pr_auc(test['fault'], proba_base):.4f}")

print()
print("=== TOPOLOGY-AWARE (7 features: + distance_from_substation, downstream_consumers) ===")
gb_topo = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.05, random_state=1)
gb_topo.fit(train[topo_features], train["fault"])
proba_topo = gb_topo.predict_proba(test[topo_features])[:, 1]
print(f"ROC-AUC={roc_auc_score(test['fault'], proba_topo):.4f}  PR-AUC={pr_auc(test['fault'], proba_topo):.4f}")

print()
print("=== Feature importances (topology-aware model) ===")
for f, imp in sorted(zip(topo_features, gb_topo.feature_importances_), key=lambda x: -x[1]):
    print(f"  {f}: {imp:.4f}")
