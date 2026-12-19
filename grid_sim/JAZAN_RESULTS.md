# Jazan: reinforcing the AI controller to meet both SERA targets

Baseline (SERA 2024): SAIDI 146.5 min, SAIFI 4.41. Targets: 69.0 min and 1.48.
Where the remaining interruptions come from after the AI controller (J0): feeder faults 0.63 of 1.62 per consumer-year, LV transformer faults 0.44, upstream trips 0.33, overloads 0.11, generation shortfall 0.13. The AI cannot act on LV faults, and its zone accuracy is 68%, so the measures below go where it is weakest.

## Cumulative steps (mean of 3 simulation seeds)

| Step | SAIDI (min) | SAIFI | meets both targets? |
|---|---|---|---|
| J0  AI controller + early warning (S5 level) | 49.4 | 1.64 | no |
| J1  + fault passage indicators at the sectionalizers | 43.3 | 1.52 | no |
| J2  + self-resetting LV breakers at transformers | 35.7 | 1.32 | yes |
| J3  + second source for upstream trips | 32.8 | 1.20 | yes |
| J4  + more tie feeders with spare capacity | 30.4 | 1.10 | yes |
| J5  + automatic restoration after load shedding | 28.6 | 1.00 | yes |

Seed-to-seed spread of SAIFI is at most 0.02.

## What each lever assumes

- Fault passage indicators (p_fpi 0.95): 95% of feeder faults have their zone read directly from indicators instead of estimated from head measurements.
- Self-resetting LV breakers (lv_auto 0.5): half of LV faults are restored within 5 minutes without a crew (counted as momentary).
- Second source (a_alt 0.6 instead of 0.3): an alternative supply exists after 60% of upstream trips.
- Tie feeders (a_tie 0.8 instead of 0.5): spare-capacity tie available for 80% of faults.
- Automatic restoration (gen_restore 0.8): 80% of load-shedding events are restored within 5 minutes.

## Sensitivity of J2 (the first step that meets both targets with a margin of 0.1)

| Case | SAIDI | SAIFI | meets? |
|---|---|---|---|
| as above | 35.7 | 1.32 | yes |
| indicators work half the time (p_fpi 0.5) | 38.3 | 1.38 | yes |
| self-resetting LV breakers help a quarter (lv_auto 0.25) | 39.5 | 1.42 | yes |
| no tie feeders (a_tie 0) | 39.8 | 1.49 | no |
| fewer self-clearing faults (p_transient 0.4) | 56.0 | 2.13 | no |
| measurement noise x3 | 35.8 | 1.33 | yes |

Run time 2116 s. Simulation on our circuit model and assumptions, not field performance.
