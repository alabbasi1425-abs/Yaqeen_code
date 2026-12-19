# YAQEEN grid_sim: results of the reference model (synthetic)

All results come from simulation. Official inputs: SERA 2024 SAIDI/SAIFI per region and the SAGC (May 2026) frequency/voltage limits. Everything electrical, the cause mix, the restoration times and the hazard sensitivities are ASSUMED (see the module docstrings).

## 1. Calibration check against SERA (400,000 feeder-years per region)

| Region | SAIFI SERA | SAIFI model | CAIDI SERA | CAIDI model | SAIDI SERA | SAIDI model |
|---|---|---|---|---|---|---|
| Jazan | 4.41 | 4.41 | 33.2 | 33.2 | 146.5 | 146.4 |
| Najran | 2.85 | 2.85 | 28.0 | 28.1 | 79.9 | 80.0 |
| Asir | 2.65 | 2.65 | 34.6 | 34.6 | 91.8 | 91.7 |
| Al-Baha | 2.20 | 2.20 | 40.7 | 40.7 | 89.6 | 89.6 |
| Al-Jouf | 2.23 | 2.23 | 54.0 | 53.9 | 120.5 | 119.9 |
| Hail | 2.06 | 2.06 | 55.5 | 55.3 | 114.2 | 113.9 |
| Northern Borders | 2.16 | 2.16 | 46.8 | 46.7 | 101.0 | 101.0 |
| Riyadh | 0.96 | 0.96 | 56.1 | 56.1 | 53.9 | 53.7 |
| Tabuk | 1.07 | 1.07 | 54.4 | 54.4 | 58.2 | 58.2 |
| Eastern Province | 1.09 | 1.09 | 52.5 | 52.5 | 57.2 | 57.1 |
| Madinah | 1.24 | 1.24 | 31.7 | 31.8 | 39.4 | 39.4 |
| Makkah | 1.67 | 1.67 | 49.5 | 49.4 | 82.6 | 82.4 |
| Qassim | 1.31 | 1.31 | 61.6 | 61.6 | 80.7 | 80.8 |

The model reproduces SERA by construction (calibration). This checks the code, not the assumptions.

## 2. Electrical state and protection per region (design point = 60% of rated ampacity, balanced fault at the feeder end)

| Region | Conductor | Feeder km | Head current A | V end of primary (pu) | V secondary (pu) | Losses % | Fault current kA | Relay time s | Dist. bus sag (pu) |
|---|---|---|---|---|---|---|---|---|---|
| Jazan | Merlin | 8 | 283 | 0.978 | 0.992 | 2.8 | 1.99 | 0.88 | 0.83 |
| Najran | Merlin | 10 | 283 | 0.964 | 0.977 | 3.5 | 1.63 | 1.06 | 0.85 |
| Asir | Merlin | 10 | 283 | 0.965 | 0.978 | 3.4 | 1.65 | 1.05 | 0.87 |
| Al-Baha | Merlin | 10 | 283 | 0.965 | 0.978 | 3.4 | 1.65 | 1.05 | 0.87 |
| Al-Jouf | Merlin | 10 | 283 | 0.964 | 0.977 | 3.5 | 1.63 | 1.06 | 0.85 |
| Hail | Merlin | 10 | 283 | 0.965 | 0.977 | 3.4 | 1.64 | 1.05 | 0.86 |
| Northern Borders | Merlin | 10 | 283 | 0.964 | 0.976 | 3.5 | 1.62 | 1.07 | 0.85 |
| Riyadh | Merlin | 8 | 283 | 0.979 | 0.993 | 2.8 | 2.02 | 0.87 | 0.85 |
| Tabuk | Merlin | 10 | 283 | 0.965 | 0.977 | 3.5 | 1.64 | 1.06 | 0.86 |
| Eastern Province | Merlin | 8 | 283 | 0.979 | 0.993 | 2.8 | 2.02 | 0.87 | 0.85 |
| Madinah | Merlin | 10 | 283 | 0.966 | 0.978 | 3.4 | 1.66 | 1.05 | 0.87 |
| Makkah | Merlin | 8 | 283 | 0.979 | 0.993 | 2.8 | 2.02 | 0.87 | 0.85 |
| Qassim | Merlin | 10 | 283 | 0.965 | 0.978 | 3.4 | 1.65 | 1.05 | 0.87 |

## 3. System frequency after loss of generation (H=4 s, droop 5%, assumed UFLS 59.3/59.0/58.7 Hz)

| Lost generation | Initial RoCoF Hz/s | Nadir Hz | Steady state Hz | UFLS stages | Load shed | Time below 59.9 Hz (s) |
|---|---|---|---|---|---|---|
| 3% | -0.20 | 59.85 | 59.91 | 0 | 0% | 2 |
| 5% | -0.33 | 59.74 | 59.86 | 0 | 0% | 60 |
| 10% | -0.66 | 59.48 | 59.71 | 0 | 0% | 60 |
| 15% | -1.00 | 59.25 | 59.71 | 1 | 5% | 60 |
| 20% | -1.33 | 59.09 | 59.57 | 1 | 5% | 60 |
| 30% | -1.98 | 58.80 | 59.57 | 2 | 15% | 60 |

SAGC clause 2.10.2: normal band 59.9-60.1 Hz; Table 1 allows 57.0 Hz and above for the listed times. A governor-only response settles outside the normal band for losses of 5% and more, so restoration to the band needs secondary control, which is not modelled.

## 4. Outage predictor (100 feeders x 8 years x 13 regions, last 2 years held out)

Test feeder-days: 949,000; interruptions: 5,182; base rate per feeder-day: 0.0055.

| Metric | Model | Ceiling (generator's own hazard) |
|---|---|---|
| ROC-AUC | 0.720 | 0.722 |
| PR-AUC (base rate 0.0055) | 0.027 | |
| Interruptions warned of at 3 false alerts per feeder-year | 11% | 11% |
| Interruptions warned of at 12 false alerts per feeder-year | 22% | 22% |
| Interruptions warned of at 52 false alerts per feeder-year | 44% | 45% |

Duration given an interruption (5,182 test events): MAE 26.9 min with the model vs 28.6 min predicting the regional mean; R2 on log duration 0.05 vs -0.09.

| Region | Predicted interruptions/feeder-year | Observed | SERA SAIFI | Predicted risk min/feeder-year | Observed | SERA SAIDI |
|---|---|---|---|---|---|---|
| Jazan | 4.07 | 4.21 | 4.41 | 132 | 131 | 146 |
| Najran | 3.00 | 2.79 | 2.85 | 90 | 78 | 80 |
| Asir | 2.51 | 2.52 | 2.65 | 86 | 85 | 92 |
| Al-Baha | 2.45 | 2.38 | 2.20 | 102 | 107 | 90 |
| Al-Jouf | 2.17 | 2.30 | 2.23 | 114 | 120 | 120 |
| Hail | 2.13 | 2.10 | 2.06 | 114 | 114 | 114 |
| Northern Borders | 2.13 | 2.06 | 2.16 | 96 | 100 | 101 |
| Riyadh | 1.03 | 0.99 | 0.96 | 55 | 54 | 54 |
| Tabuk | 1.11 | 1.04 | 1.07 | 58 | 61 | 58 |
| Eastern Province | 1.16 | 1.03 | 1.09 | 61 | 52 | 57 |
| Madinah | 1.29 | 1.27 | 1.24 | 41 | 43 | 39 |
| Makkah | 1.79 | 1.75 | 1.67 | 87 | 87 | 83 |
| Qassim | 1.37 | 1.45 | 1.31 | 79 | 89 | 81 |

How to read this: the occurrence model reaches the ceiling set by the assumed hazard, so it recovers the assumed relationships and nothing more. The absolute recall values depend on the assumed hazard sensitivities and must not be quoted as field performance. The duration model gains little over the regional mean because restoration time is mostly random in the assumed model.

Run time: 460 s.