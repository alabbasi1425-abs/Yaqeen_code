# All 13 regions against the targets

Targets: SAIDI <= 69.0 min and SAIFI <= 1.48 (SERA 2025 national figures, applied to every region). Baseline = SERA 2024 per region. Mean of 3 simulation seeds.

AI = AI controller + early warning. P2 = AI + fault passage indicators + self-resetting LV breakers. P5 = P2 + second source + more ties + automatic restoration after load shedding.

| Region | SAIDI before | SAIFI before | AI: SAIDI | AI: SAIFI | AI meets? | P2: SAIDI | P2: SAIFI | P2 meets? | P5: SAIDI | P5: SAIFI | P5 meets? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Jazan | 146.5 | 4.41 | 49.4 | 1.64 | no | 35.7 | 1.32 | yes | 28.6 | 1.00 | yes |
| Najran | 79.9 | 2.85 | 31.0 | 1.18 | yes | 24.4 | 1.00 | yes | 20.9 | 0.82 | yes |
| Asir | 91.8 | 2.65 | 35.7 | 1.10 | yes | 28.0 | 0.93 | yes | 24.2 | 0.76 | yes |
| Al-Baha | 89.6 | 2.20 | 34.8 | 0.91 | yes | 27.3 | 0.77 | yes | 23.6 | 0.63 | yes |
| Al-Jouf | 120.4 | 2.23 | 40.4 | 0.83 | yes | 29.3 | 0.67 | yes | 23.5 | 0.51 | yes |
| Hail | 114.2 | 2.06 | 38.5 | 0.77 | yes | 27.8 | 0.62 | yes | 22.2 | 0.47 | yes |
| Northern Borders | 101.0 | 2.16 | 33.8 | 0.80 | yes | 24.5 | 0.65 | yes | 19.7 | 0.49 | yes |
| Riyadh | 53.9 | 0.96 | 23.4 | 0.43 | yes | 19.2 | 0.38 | yes | 17.1 | 0.32 | yes |
| Tabuk | 58.2 | 1.07 | 22.6 | 0.44 | yes | 17.7 | 0.38 | yes | 15.3 | 0.31 | yes |
| Eastern Province | 57.2 | 1.09 | 24.9 | 0.49 | yes | 20.4 | 0.43 | yes | 18.2 | 0.37 | yes |
| Madinah | 39.3 | 1.24 | 15.3 | 0.51 | yes | 12.0 | 0.44 | yes | 10.3 | 0.36 | yes |
| Makkah | 82.6 | 1.67 | 36.0 | 0.75 | yes | 29.4 | 0.66 | yes | 26.2 | 0.56 | yes |
| Qassim | 80.7 | 1.31 | 31.4 | 0.54 | yes | 24.6 | 0.46 | yes | 21.2 | 0.38 | yes |

Regions meeting both targets: AI 12 of 13, P2 13 of 13, P5 13 of 13.
Simulation on our circuit model and assumptions (self-clearing share 70%, isolation time 3 min, lever sizes as listed); not field performance. Run time 121 s.
