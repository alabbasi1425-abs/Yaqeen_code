# Load management on top of the AI controller

What it does: when an overload or an under-frequency load-shedding event forces load off, the controller curtails low-priority load first (industrial / large interruptible, then commercial, then residential, critical last) instead of tripping the whole feeder or shedding all customers alike. The load removed is the same, so the frequency response does not change; fewer customers lose supply.

## Assumed priority classes (scenario inputs, not data)

| Class | Share of feeder load | Share of customers |
|---|---|---|
| industrial / large interruptible | 15% | 3% |
| commercial | 25% | 12% |
| residential | 52% | 84% |
| critical (hospital, water, telecom) | 8% | 1% |

Remote load control assumed to work in 80% of the overload / load-shedding events (lm_avail 0.8). UFLS stages as in grid_sim.frequency (assumed NERC/ERCOT-style pattern, [(59.3, 0.05), (59.0, 0.1), (58.7, 0.1)]).

## All 13 regions (AI controller + early warning, with and without load management; mean of 3 seeds)

| Region | SAIDI before | SAIFI before | AI: SAIDI | AI: SAIFI | AI meets? | + LM: SAIDI | + LM: SAIFI | + LM meets? |
|---|---|---|---|---|---|---|---|---|
| Jazan | 146.5 | 4.41 | 49.4 | 1.64 | no | 46.7 | 1.50 | no |
| Najran | 79.9 | 2.85 | 31.0 | 1.18 | yes | 29.7 | 1.10 | yes |
| Asir | 91.8 | 2.65 | 35.7 | 1.10 | yes | 34.3 | 1.03 | yes |
| Al-Baha | 89.6 | 2.20 | 34.8 | 0.91 | yes | 33.5 | 0.85 | yes |
| Al-Jouf | 120.4 | 2.23 | 40.4 | 0.83 | yes | 38.2 | 0.76 | yes |
| Hail | 114.2 | 2.06 | 38.5 | 0.77 | yes | 36.4 | 0.70 | yes |
| Northern Borders | 101.0 | 2.16 | 33.8 | 0.80 | yes | 32.0 | 0.73 | yes |
| Riyadh | 53.9 | 0.96 | 23.4 | 0.43 | yes | 22.7 | 0.41 | yes |
| Tabuk | 58.2 | 1.07 | 22.6 | 0.44 | yes | 21.6 | 0.41 | yes |
| Eastern Province | 57.2 | 1.09 | 24.9 | 0.49 | yes | 24.1 | 0.47 | yes |
| Madinah | 39.3 | 1.24 | 15.3 | 0.51 | yes | 14.7 | 0.48 | yes |
| Makkah | 82.6 | 1.67 | 36.0 | 0.75 | yes | 34.8 | 0.72 | yes |
| Qassim | 80.7 | 1.31 | 31.4 | 0.54 | yes | 30.2 | 0.51 | yes |

Regions meeting both targets: AI alone 12 of 13, with load management 12 of 13.

## Jazan: sensitivity of the load-management result

| Case | SAIDI (min) | SAIFI | meets both targets? |
|---|---|---|---|
| AI controller alone | 49.4 | 1.64 | no |
| + load management, remote control works in 30% of events | 48.4 | 1.59 | no |
| + load management, remote control works in 50% of events | 47.7 | 1.55 | no |
| + load management, remote control works in 80% of events | 46.7 | 1.50 | no |
| + load management, remote control works in 100% of events | 46.0 | 1.46 | yes |
| + load management 80%, large customers are 10% of customers (not 3%) | 47.6 | 1.55 | no |
| + load management 80%, only 20% of load is curtailable (not 40%) | 47.6 | 1.55 | no |
| + load management 80% and indicators + LV breakers (P2) | 32.9 | 1.18 | yes |
| P2 without load management (for comparison) | 35.7 | 1.32 | yes |

## Critical customers protected

Critical customers (hospitals, water pumping, telecom; 1% of customers in our class table) interrupted per event, as a percentage of ALL customers; baseline = uniform shedding or feeder trip.

| Event | Baseline | With load management |
|---|---|---|
| generation loss 5% (UFLS sheds 5% of load) | 0.05% of all customers | 0.00% of all customers |
| generation loss 15% (UFLS sheds 5% of load) | 0.05% of all customers | 0.00% of all customers |
| generation loss 25% (UFLS sheds 15% of load) | 0.15% of all customers | 0.00% of all customers |
| overload at 1.2 x rating (curtail 17% of load) | 1.00% of all customers | 0.00% of all customers |
| overload at 1.5 x rating (curtail 33% of load) | 1.00% of all customers | 0.00% of all customers |
| overload at 1.7 x rating (curtail 41% of load) | 1.00% of all customers | 0.00% of all customers |

Simulation on our circuit model and assumptions; the class table and the availability of remote load control are scenario inputs. Run time 114 s.
