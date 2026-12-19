# Effect of the section-transfer check on SAIDI and SAIFI (13 regions)

AI controller + early warning; targets SAIDI <= 69.0 min and SAIFI <= 1.48. Mean of 3 simulation seeds.
module x: zones the tie can carry from the capacity and voltage check, neighbouring feeder loaded to x of its thermal limit (assumption).

## SAIDI (min)

| Region | no tie | assumed 0.5 | module 0.2 | module 0.4 | module 0.6 | full tie |
|---|---|---|---|---|---|---|
| Jazan | 52.3 | 49.4 | 50.6 | 52.3 | 52.3 | 46.4 |
| Najran | 32.5 | 31.0 | 31.6 | 32.5 | 32.5 | 29.5 |
| Asir | 37.4 | 35.7 | 36.4 | 37.4 | 37.4 | 33.9 |
| Al-Baha | 36.5 | 34.8 | 35.5 | 36.5 | 36.5 | 33.1 |
| Al-Jouf | 42.9 | 40.4 | 41.3 | 42.8 | 42.8 | 37.9 |
| Hail | 40.8 | 38.5 | 39.3 | 40.7 | 40.7 | 36.1 |
| Northern Borders | 35.9 | 33.8 | 34.6 | 35.8 | 35.8 | 31.7 |
| Riyadh | 24.4 | 23.4 | 23.8 | 24.4 | 24.4 | 22.5 |
| Tabuk | 23.7 | 22.6 | 23.0 | 23.7 | 23.7 | 21.5 |
| Eastern Province | 25.9 | 24.9 | 25.3 | 25.9 | 25.9 | 23.9 |
| Madinah | 16.0 | 15.3 | 15.6 | 16.1 | 16.1 | 14.6 |
| Makkah | 37.3 | 36.0 | 36.5 | 37.4 | 37.4 | 34.5 |
| Qassim | 32.9 | 31.4 | 32.0 | 32.9 | 32.9 | 29.8 |

## SAIFI

| Region | no tie | assumed 0.5 | module 0.2 | module 0.4 | module 0.6 | full tie |
|---|---|---|---|---|---|---|
| Jazan | 1.76 | 1.64 | 1.69 | 1.77 | 1.77 | 1.52 |
| Najran | 1.25 | 1.18 | 1.21 | 1.25 | 1.25 | 1.10 |
| Asir | 1.17 | 1.10 | 1.13 | 1.17 | 1.17 | 1.03 |
| Al-Baha | 0.97 | 0.91 | 0.93 | 0.97 | 0.97 | 0.85 |
| Al-Jouf | 0.89 | 0.83 | 0.86 | 0.89 | 0.89 | 0.77 |
| Hail | 0.83 | 0.77 | 0.79 | 0.83 | 0.83 | 0.71 |
| Northern Borders | 0.86 | 0.80 | 0.83 | 0.86 | 0.86 | 0.74 |
| Riyadh | 0.46 | 0.43 | 0.44 | 0.46 | 0.46 | 0.41 |
| Tabuk | 0.47 | 0.44 | 0.45 | 0.47 | 0.47 | 0.41 |
| Eastern Province | 0.52 | 0.49 | 0.50 | 0.52 | 0.52 | 0.47 |
| Madinah | 0.55 | 0.51 | 0.53 | 0.55 | 0.55 | 0.48 |
| Makkah | 0.79 | 0.75 | 0.77 | 0.79 | 0.79 | 0.71 |
| Qassim | 0.58 | 0.54 | 0.56 | 0.58 | 0.58 | 0.51 |

## Regions meeting both targets

- no tie: 12 of 13
- assumed 0.5: 12 of 13
- module 0.2: 12 of 13
- module 0.4: 12 of 13
- module 0.6: 12 of 13
- full tie: 12 of 13

Simulation on our circuit model and assumptions; not field performance. Run time 232 s.
