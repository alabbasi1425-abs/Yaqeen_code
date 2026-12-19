# Sparse-telemetry ablation — measured results (10 seeds, synthetic data)
Script: experiments/sparse_telemetry_ablation.py (about 9 min to run).
Same split, each method trained AND tested under the same sensor coverage.
Oracle = all 9 nodes monitored (upper bound). Values: mean over 10 seeds.

| sensors/9 | mean-impute ROC / PR | native-NaN GB ROC / PR | topology-propagation ROC / PR | oracle ROC / PR |
|---|---|---|---|---|
| 5 | 0.676 / 0.200 | 0.677 / 0.202 | 0.690 / 0.215 | 0.697 / 0.234 |
| 3 | 0.664 / 0.179 | 0.666 / 0.182 | 0.685 / 0.202 | 0.697 / 0.234 |
| 2 | 0.659 / 0.169 | 0.661 / 0.172 | 0.681 / 0.196 | 0.697 / 0.234 |
| 1 | 0.654 / 0.158 | 0.656 / 0.161 | 0.683 / 0.202 | 0.697 / 0.234 |

Caveat: the generator makes voltage a smooth function of feeder position
(voltage-drop physics) so propagation has real structure to exploit by
construction. Result = size of the effect under that assumption, not
performance on a real utility network. Needs validation on real telemetry.
