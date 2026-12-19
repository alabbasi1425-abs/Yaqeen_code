# Zone classification on the same faults through two plants (Al-Jouf)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 38/40 (95%), within one zone 40/40 (100%)
- Simulink plant, raw values: exact zone 14/40 (35%), within one zone 30/40 (75%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 34/40 (85%), within one zone 39/40 (98%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 5502 | 5593 | 0.593 | 0.613 | A | A | A | A |
| s1 | 1 | 4509 | 4612 | 0.739 | 0.756 | A | A | A | A |
| s1 | 2 | 3084 | 3242 | 0.877 | 0.893 | A | A | A | A |
| s1 | 5 | 1471 | 1695 | 0.967 | 0.987 | A | A | A | A |
| s1 | 10 | 770 | 1015 | 0.988 | 1.012 | A | A | A | B |
| s2 | 0.5 | 4052 | 4138 | 0.677 | 0.700 | A | A | A | A |
| s2 | 1 | 3525 | 3616 | 0.760 | 0.782 | A | A | A | A |
| s2 | 2 | 2642 | 2770 | 0.866 | 0.885 | A | A | A | A |
| s2 | 5 | 1386 | 1584 | 0.959 | 0.979 | A | B | A | A |
| s2 | 10 | 750 | 981 | 0.986 | 1.008 | A | A | A | B |
| s3 | 0.5 | 3205 | 3280 | 0.736 | 0.763 | B | B | A | B |
| s3 | 1 | 2883 | 2962 | 0.788 | 0.814 | B | B | A | B |
| s3 | 2 | 2295 | 2402 | 0.866 | 0.889 | B | B | A | B |
| s3 | 5 | 1305 | 1482 | 0.954 | 0.974 | B | B | A | B |
| s3 | 10 | 729 | 948 | 0.983 | 1.006 | B | B | A | B |
| s4 | 0.5 | 2650 | 2725 | 0.778 | 0.806 | B | B | B | B |
| s4 | 1 | 2434 | 2514 | 0.813 | 0.840 | B | B | B | B |
| s4 | 2 | 2020 | 2121 | 0.871 | 0.896 | B | B | B | B |
| s4 | 5 | 1228 | 1393 | 0.950 | 0.971 | B | B | A | B |
| s4 | 10 | 709 | 919 | 0.981 | 1.004 | B | B | A | D |
| s5 | 0.5 | 2259 | 2332 | 0.809 | 0.838 | C | C | B | C |
| s5 | 1 | 2105 | 2184 | 0.834 | 0.863 | C | C | B | C |
| s5 | 2 | 1799 | 1897 | 0.878 | 0.905 | C | C | B | C |
| s5 | 5 | 1157 | 1312 | 0.948 | 0.970 | C | C | A | C |
| s5 | 10 | 689 | 892 | 0.979 | 1.002 | C | C | A | D |
| s6 | 0.5 | 1968 | 2044 | 0.832 | 0.862 | C | C | B | C |
| s6 | 1 | 1853 | 1935 | 0.851 | 0.880 | C | C | C | C |
| s6 | 2 | 1619 | 1719 | 0.886 | 0.913 | C | C | B | C |
| s6 | 5 | 1091 | 1242 | 0.946 | 0.970 | C | C | A | C |
| s6 | 10 | 669 | 867 | 0.978 | 1.001 | C | D | A | D |
| s7 | 0.5 | 1744 | 1821 | 0.851 | 0.881 | D | D | C | C |
| s7 | 1 | 1654 | 1739 | 0.865 | 0.895 | D | D | B | D |
| s7 | 2 | 1471 | 1572 | 0.893 | 0.921 | D | D | C | D |
| s7 | 5 | 1031 | 1180 | 0.946 | 0.970 | D | D | B | D |
| s7 | 10 | 649 | 845 | 0.977 | 1.000 | D | D | A | D |
| s8 | 0.5 | 1565 | 1647 | 0.865 | 0.896 | D | D | C | D |
| s8 | 1 | 1494 | 1584 | 0.877 | 0.907 | D | D | C | D |
| s8 | 2 | 1346 | 1452 | 0.899 | 0.928 | D | D | B | D |
| s8 | 5 | 975 | 1126 | 0.946 | 0.971 | D | D | B | D |
| s8 | 10 | 631 | 825 | 0.976 | 1.000 | D | D | A | D |
