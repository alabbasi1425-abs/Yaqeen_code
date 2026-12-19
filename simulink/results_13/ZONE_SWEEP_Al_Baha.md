# Zone classification on the same faults through two plants (Al-Baha)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 34/40 (85%), within one zone 39/40 (98%)
- Simulink plant, raw values: exact zone 13/40 (32%), within one zone 29/40 (72%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 34/40 (85%), within one zone 40/40 (100%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 5725 | 5805 | 0.617 | 0.637 | A | A | A | A |
| s1 | 1 | 4634 | 4732 | 0.759 | 0.777 | A | A | A | A |
| s1 | 2 | 3126 | 3284 | 0.889 | 0.906 | A | A | A | A |
| s1 | 5 | 1477 | 1701 | 0.971 | 0.992 | A | A | A | A |
| s1 | 10 | 771 | 1016 | 0.990 | 1.014 | A | A | A | B |
| s2 | 0.5 | 4174 | 4254 | 0.697 | 0.721 | A | A | A | A |
| s2 | 1 | 3607 | 3694 | 0.778 | 0.800 | A | A | A | A |
| s2 | 2 | 2678 | 2804 | 0.878 | 0.897 | A | A | A | A |
| s2 | 5 | 1392 | 1590 | 0.963 | 0.984 | A | B | A | A |
| s2 | 10 | 751 | 982 | 0.987 | 1.011 | A | B | A | B |
| s3 | 0.5 | 3282 | 3352 | 0.754 | 0.781 | B | B | A | B |
| s3 | 1 | 2940 | 3015 | 0.804 | 0.830 | B | B | A | B |
| s3 | 2 | 2324 | 2429 | 0.877 | 0.901 | B | B | A | B |
| s3 | 5 | 1311 | 1488 | 0.958 | 0.980 | B | B | A | B |
| s3 | 10 | 730 | 950 | 0.985 | 1.009 | B | B | A | B |
| s4 | 0.5 | 2703 | 2774 | 0.793 | 0.822 | B | B | B | B |
| s4 | 1 | 2476 | 2553 | 0.827 | 0.855 | B | B | B | B |
| s4 | 2 | 2044 | 2144 | 0.882 | 0.907 | B | B | B | B |
| s4 | 5 | 1234 | 1398 | 0.955 | 0.977 | B | B | A | B |
| s4 | 10 | 710 | 920 | 0.983 | 1.007 | B | B | A | B |
| s5 | 0.5 | 2297 | 2367 | 0.822 | 0.852 | C | C | B | C |
| s5 | 1 | 2136 | 2212 | 0.846 | 0.875 | C | C | B | C |
| s5 | 2 | 1819 | 1915 | 0.888 | 0.915 | C | C | B | C |
| s5 | 5 | 1162 | 1318 | 0.952 | 0.976 | C | C | A | C |
| s5 | 10 | 690 | 893 | 0.981 | 1.005 | C | B | A | D |
| s6 | 0.5 | 1997 | 2071 | 0.844 | 0.875 | C | C | B | C |
| s6 | 1 | 1877 | 1958 | 0.862 | 0.892 | C | C | B | C |
| s6 | 2 | 1636 | 1734 | 0.895 | 0.923 | C | D | B | C |
| s6 | 5 | 1096 | 1248 | 0.951 | 0.976 | C | C | A | C |
| s6 | 10 | 670 | 869 | 0.980 | 1.004 | C | D | A | D |
| s7 | 0.5 | 1767 | 1842 | 0.862 | 0.893 | D | D | C | C |
| s7 | 1 | 1674 | 1757 | 0.875 | 0.906 | D | D | B | D |
| s7 | 2 | 1485 | 1585 | 0.901 | 0.930 | D | D | B | D |
| s7 | 5 | 1036 | 1185 | 0.950 | 0.976 | D | D | A | D |
| s7 | 10 | 651 | 846 | 0.979 | 1.004 | D | D | A | D |
| s8 | 0.5 | 1584 | 1664 | 0.875 | 0.907 | D | D | C | D |
| s8 | 1 | 1510 | 1598 | 0.886 | 0.917 | D | D | C | D |
| s8 | 2 | 1358 | 1463 | 0.907 | 0.937 | D | D | B | D |
| s8 | 5 | 980 | 1130 | 0.950 | 0.977 | D | D | B | D |
| s8 | 10 | 632 | 826 | 0.978 | 1.003 | D | B | A | C |
