# Intervention scenarios: outage minutes (SAIDI) before and after

Baseline = SERA 2024 official regional SAIDI/SAIFI. Intervention effects are ASSUMPTIONS (see interventions.py);
this is scenario analysis, not a prediction. Cost tiers are relative placeholders (FPI 1, recloser 2, FDIR 3), not prices.
Targets (SERA 2025 report, national): SAIDI 69 min, SAIFI 1.48, applied to each region as our framing.

## Step 1 - Jazan

| Scenario | cost | SAIFI | CAIDI | SAIDI | saved min | saved % | sens. range of saved min |
|---|---|---|---|---|---|---|---|
| S0 baseline | 0 | 4.41 | 33.2 | 146.5 | 0.0 | 0% | - |
| S1 fault indicators | 1 | 4.41 | 27.9 | 123.2 | 23.3 | 16% | 10 to 43 (median 21) |
| S2 reclosers | 2 | 2.26 | 32.5 | 73.5 | 72.9 | 50% | 40 to 84 (median 65) |
| S3 reclosers + indicators | 3 | 2.26 | 29.2 | 66.0 | 80.4 | 55% | 46 to 94 (median 76) |
| S4 full (+ isolation/restoration) | 6 | 1.71 | 30.1 | 51.3 | 95.2 | 65% | 68 to 105 (median 95) |
| S5 S4 + early warning, load and dispatch | 8 | 1.41 | 28.1 | 39.6 | 106.8 | 73% | 83 to 116 (median 107) |

Monte Carlo check (Jazan, 500 feeders x 200 years): SAIDI 146.7 -> 66.1 min under S3 (analytic 146.5 -> 66.0); SAIFI 4.41 -> 2.26.

## Step 2 - all 13 regions, SAIDI (min/year)

| Region | baseline | S1 | S2 | S3 low-cost | S4 full | saved S3 (min / %) | saved S4 (min / %) | S3 meets SAIDI+SAIFI target? | S4 meets? | S5 SAIDI | S5 saved (min / %) | S5 meets? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Jazan | 146.5 | 123.2 | 73.5 | 66.0 | 51.3 | 80.4 / 55% | 95.2 / 65% | no | no | 39.6 | 106.8 / 73% | yes |
| Najran | 79.9 | 69.5 | 43.1 | 39.3 | 31.6 | 40.6 / 51% | 48.4 / 61% | no | yes | 24.6 | 55.3 / 69% | yes |
| Asir | 91.8 | 79.8 | 49.5 | 45.1 | 36.2 | 46.6 / 51% | 55.5 / 61% | yes | yes | 28.3 | 63.5 / 69% | yes |
| Al-Baha | 89.6 | 77.8 | 48.3 | 44.1 | 35.4 | 45.5 / 51% | 54.2 / 61% | yes | yes | 27.6 | 61.9 / 69% | yes |
| Al-Jouf | 120.4 | 101.3 | 60.5 | 54.3 | 42.2 | 66.2 / 55% | 78.3 / 65% | yes | yes | 32.6 | 87.9 / 73% | yes |
| Hail | 114.2 | 96.1 | 57.3 | 51.5 | 40.0 | 62.7 / 55% | 74.2 / 65% | yes | yes | 30.9 | 83.3 / 73% | yes |
| Northern Borders | 101.0 | 85.0 | 50.7 | 45.5 | 35.4 | 55.5 / 55% | 65.6 / 65% | yes | yes | 27.3 | 73.7 / 73% | yes |
| Riyadh | 53.9 | 47.9 | 30.8 | 28.4 | 23.4 | 25.5 / 47% | 30.5 / 57% | yes | yes | 18.4 | 35.5 / 66% | yes |
| Tabuk | 58.2 | 50.6 | 31.4 | 28.6 | 23.0 | 29.6 / 51% | 35.2 / 61% | yes | yes | 18.0 | 40.3 / 69% | yes |
| Eastern Province | 57.2 | 50.9 | 32.7 | 30.1 | 24.8 | 27.1 / 47% | 32.4 / 57% | yes | yes | 19.5 | 37.7 / 66% | yes |
| Madinah | 39.3 | 34.2 | 21.2 | 19.4 | 15.5 | 20.0 / 51% | 23.8 / 61% | yes | yes | 12.1 | 27.2 / 69% | yes |
| Makkah | 82.6 | 73.4 | 47.2 | 43.5 | 35.8 | 39.1 / 47% | 46.8 / 57% | yes | yes | 28.2 | 54.4 / 66% | yes |
| Qassim | 80.7 | 70.1 | 43.5 | 39.7 | 31.9 | 41.0 / 51% | 48.8 / 61% | yes | yes | 24.9 | 55.8 / 69% | yes |

## SAIFI (interruptions/year)

| Region | baseline | S3 | S4 | S5 |
|---|---|---|---|---|
| Jazan | 4.41 | 2.26 | 1.71 | 1.41 |
| Najran | 2.85 | 1.54 | 1.20 | 1.00 |
| Asir | 2.65 | 1.43 | 1.12 | 0.93 |
| Al-Baha | 2.20 | 1.19 | 0.93 | 0.77 |
| Al-Jouf | 2.23 | 1.14 | 0.86 | 0.71 |
| Hail | 2.06 | 1.06 | 0.80 | 0.66 |
| Northern Borders | 2.16 | 1.11 | 0.84 | 0.69 |
| Riyadh | 0.96 | 0.54 | 0.44 | 0.36 |
| Tabuk | 1.07 | 0.58 | 0.45 | 0.38 |
| Eastern Province | 1.09 | 0.62 | 0.50 | 0.41 |
| Madinah | 1.24 | 0.67 | 0.52 | 0.44 |
| Makkah | 1.67 | 0.95 | 0.76 | 0.63 |
| Qassim | 1.31 | 0.71 | 0.55 | 0.46 |

## Which scenario saves most minutes per cost unit (share of 144 assumption combinations)

- Jazan: S1 fault indicators 28%, S2 reclosers 72%
- Najran: S1 fault indicators 22%, S2 reclosers 78%
- Riyadh: S1 fault indicators 14%, S2 reclosers 86%
