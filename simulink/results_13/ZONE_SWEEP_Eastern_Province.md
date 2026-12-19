# Zone classification on the same faults through two plants (Eastern Province)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 35/40 (88%), within one zone 40/40 (100%)
- Simulink plant, raw values: exact zone 16/40 (40%), within one zone 30/40 (75%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 32/40 (80%), within one zone 40/40 (100%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 6421 | 6437 | 0.623 | 0.642 | A | A | A | A |
| s1 | 1 | 5028 | 5085 | 0.778 | 0.794 | A | A | A | A |
| s1 | 2 | 3265 | 3408 | 0.904 | 0.921 | A | A | A | A |
| s1 | 5 | 1498 | 1720 | 0.975 | 0.998 | A | B | A | A |
| s1 | 10 | 776 | 1021 | 0.991 | 1.017 | A | A | A | B |
| s2 | 0.5 | 4822 | 4858 | 0.688 | 0.711 | A | A | A | A |
| s2 | 1 | 4048 | 4103 | 0.785 | 0.806 | A | A | A | A |
| s2 | 2 | 2878 | 2994 | 0.891 | 0.910 | A | A | A | A |
| s2 | 5 | 1430 | 1630 | 0.969 | 0.991 | A | A | A | A |
| s2 | 10 | 760 | 994 | 0.989 | 1.014 | A | A | A | B |
| s3 | 0.5 | 3856 | 3892 | 0.740 | 0.766 | B | B | B | B |
| s3 | 1 | 3371 | 3419 | 0.803 | 0.828 | B | B | B | B |
| s3 | 2 | 2555 | 2650 | 0.887 | 0.909 | B | B | A | B |
| s3 | 5 | 1364 | 1545 | 0.965 | 0.987 | B | B | A | B |
| s3 | 10 | 744 | 967 | 0.987 | 1.012 | B | C | A | B |
| s4 | 0.5 | 3211 | 3256 | 0.778 | 0.806 | B | B | B | B |
| s4 | 1 | 2881 | 2937 | 0.822 | 0.849 | B | B | B | B |
| s4 | 2 | 2288 | 2379 | 0.888 | 0.912 | B | B | B | B |
| s4 | 5 | 1300 | 1470 | 0.961 | 0.984 | B | B | A | C |
| s4 | 10 | 727 | 944 | 0.986 | 1.011 | B | C | A | C |
| s5 | 0.5 | 2750 | 2798 | 0.807 | 0.836 | C | C | B | C |
| s5 | 1 | 2512 | 2570 | 0.839 | 0.868 | C | C | B | C |
| s5 | 2 | 2065 | 2152 | 0.891 | 0.917 | C | C | B | C |
| s5 | 5 | 1239 | 1400 | 0.958 | 0.982 | C | C | A | C |
| s5 | 10 | 711 | 921 | 0.985 | 1.009 | C | B | A | C |
| s6 | 0.5 | 2405 | 2460 | 0.830 | 0.859 | C | C | C | C |
| s6 | 1 | 2226 | 2291 | 0.854 | 0.883 | C | C | B | C |
| s6 | 2 | 1879 | 1969 | 0.895 | 0.922 | C | C | B | D |
| s6 | 5 | 1181 | 1338 | 0.957 | 0.981 | C | C | A | C |
| s6 | 10 | 695 | 901 | 0.983 | 1.008 | C | D | A | C |
| s7 | 0.5 | 2136 | 2195 | 0.848 | 0.878 | D | D | C | C |
| s7 | 1 | 1997 | 2066 | 0.867 | 0.896 | D | D | C | D |
| s7 | 2 | 1721 | 1814 | 0.900 | 0.928 | D | D | B | D |
| s7 | 5 | 1127 | 1281 | 0.955 | 0.981 | D | D | A | D |
| s7 | 10 | 679 | 882 | 0.982 | 1.008 | D | D | A | C |
| s8 | 0.5 | 1921 | 1988 | 0.862 | 0.893 | D | D | C | D |
| s8 | 1 | 1810 | 1887 | 0.877 | 0.907 | D | D | C | D |
| s8 | 2 | 1586 | 1685 | 0.905 | 0.934 | D | D | B | D |
| s8 | 5 | 1076 | 1231 | 0.955 | 0.981 | D | D | A | D |
| s8 | 10 | 664 | 866 | 0.981 | 1.007 | D | D | A | C |
