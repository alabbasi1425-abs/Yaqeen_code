# AI controller on the circuit model: detection, location, action

Events come from the circuit model (head current, bus voltage, frequency). Classifiers are trained on simulated events with measurement noise and scored on events they never saw.
Assumptions (scenario inputs, not measurements): p_transient=0.7, s_loc=0.4, t_isolate_min=3.0, a_tie=0.5, a_alt=0.3, a_load_transfer=0.5, crew_gain=0.2, warn_action=0.5, n_zones=4, p_fpi=0.0, lv_auto=0.0, gen_restore=0.0, lm_avail=0.0.
Early-warning recall used: 0.12 at 12 false alerts per feeder-year (grid_sim.predict, simulated data).

## Worked event (Jazan, fault at feeder section 6, 2 ohm fault resistance)

- Circuit: head current 1854 A (3.9 x rated), bus voltage 0.88 pu, relay trips in 1.02 s.
- AI: class feeder_zone_D (confidence 0.55); true zone feeder_zone_C; transient verdict: True.

## Held-out accuracy of the AI (events never seen in training)

| Region | event class | cause only | feeder zone | zone within 1 | transient accuracy | transient recall | permanent recall |
|---|---|---|---|---|---|---|---|
| Jazan | 81.8% | 99.4% | 75.4% | 95.6% | 69.0% | 97.6% | 5.2% |
| Najran | 83.2% | 99.2% | 77.3% | 96.1% | 69.1% | 97.9% | 5.0% |
| Asir | 82.1% | 99.2% | 75.7% | 95.9% | 69.1% | 97.7% | 5.1% |
| Al-Baha | 82.1% | 99.2% | 75.7% | 95.9% | 69.1% | 97.7% | 5.1% |
| Al-Jouf | 83.2% | 99.2% | 77.3% | 96.1% | 69.1% | 97.9% | 5.0% |
| Hail | 82.7% | 99.2% | 76.6% | 96.1% | 69.1% | 97.9% | 4.9% |
| Northern Borders | 83.4% | 99.2% | 77.6% | 96.3% | 69.0% | 97.8% | 4.5% |
| Riyadh | 81.2% | 99.4% | 74.5% | 95.3% | 69.0% | 97.8% | 4.8% |
| Tabuk | 83.1% | 99.2% | 77.1% | 96.3% | 68.8% | 97.7% | 4.2% |
| Eastern Province | 81.0% | 99.4% | 74.2% | 95.1% | 69.1% | 97.9% | 4.8% |
| Madinah | 82.3% | 99.2% | 76.1% | 95.9% | 69.2% | 98.0% | 4.9% |
| Makkah | 81.2% | 99.4% | 74.5% | 95.3% | 69.0% | 97.8% | 4.8% |
| Qassim | 82.1% | 99.2% | 75.7% | 95.9% | 69.1% | 97.7% | 5.1% |

## Result: SAIDI and SAIFI before and after (non-automated feeders equipped)

| Region | SAIDI before | with AI | + early warning | saved min / % | SAIFI before | with AI + warning | meets 69 min and 1.48? | S3 devices only (SAIDI) |
|---|---|---|---|---|---|---|---|---|
| Jazan | 146.5 | 50.7 | 49.4 | 97.0 / 66% | 4.41 | 1.65 | no | 66.0 |
| Najran | 79.9 | 31.6 | 30.9 | 49.0 / 61% | 2.85 | 1.18 | yes | 39.3 |
| Asir | 91.8 | 36.4 | 35.8 | 55.9 / 61% | 2.65 | 1.10 | yes | 45.1 |
| Al-Baha | 89.6 | 35.5 | 35.0 | 54.6 / 61% | 2.20 | 0.92 | yes | 44.1 |
| Al-Jouf | 120.4 | 41.3 | 40.3 | 80.2 / 67% | 2.23 | 0.83 | yes | 54.3 |
| Hail | 114.2 | 39.1 | 38.3 | 76.0 / 66% | 2.06 | 0.77 | yes | 51.5 |
| Northern Borders | 101.0 | 34.6 | 33.9 | 67.2 / 66% | 2.16 | 0.81 | yes | 45.5 |
| Riyadh | 53.9 | 23.8 | 23.6 | 30.3 / 56% | 0.96 | 0.44 | yes | 28.4 |
| Tabuk | 58.2 | 23.0 | 22.7 | 35.5 / 61% | 1.07 | 0.44 | yes | 28.6 |
| Eastern Province | 57.2 | 25.4 | 25.0 | 32.2 / 56% | 1.09 | 0.49 | yes | 30.1 |
| Madinah | 39.3 | 15.6 | 15.4 | 24.0 / 61% | 1.24 | 0.52 | yes | 19.4 |
| Makkah | 82.6 | 36.4 | 36.1 | 46.5 / 56% | 1.67 | 0.76 | yes | 43.5 |
| Qassim | 80.7 | 32.0 | 31.5 | 49.2 / 61% | 1.31 | 0.55 | yes | 39.7 |

## Jazan: how much each assumption matters

| Case | SAIDI | SAIFI |
|---|---|---|
| AI controller + early warning (as above) | 49.4 (66% saved) | 1.65 |
| no tie feeders (a_tie 0) | 52.3 (64% saved) | 1.77 |
| no alternative source (a_alt 0) | 52.5 (64% saved) | 1.77 |
| no load transfer (a_load_transfer 0) | 51.3 (65% saved) | 1.74 |
| fewer transient faults (p_transient 0.4) | 78.2 (47% saved) | 2.64 |
| less locating time (s_loc 0.25) | 50.2 (66% saved) | 1.65 |

## Jazan: sensitivity of the AI to measurement noise

| Noise multiplier | zone accuracy | SAIDI with AI |
|---|---|---|
| x1 | 75.4% | 49.4 |
| x3 | 54.4% | 54.8 |
| x6 | 43.2% | 56.9 |

Run time 50 s. Everything above is simulation on our circuit model and our assumptions; it is not field performance.
