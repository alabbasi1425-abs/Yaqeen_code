# Zone classification on the same faults through two plants (Northern Borders)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 34/40 (85%), within one zone 39/40 (98%)
- Simulink plant, raw values: exact zone 13/40 (32%), within one zone 29/40 (72%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 34/40 (85%), within one zone 40/40 (100%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 5432 | 5525 | 0.586 | 0.605 | A | A | A | A |
| s1 | 1 | 4468 | 4573 | 0.732 | 0.749 | A | A | A | A |
| s1 | 2 | 3070 | 3228 | 0.873 | 0.888 | A | A | A | A |
| s1 | 5 | 1469 | 1693 | 0.966 | 0.985 | A | A | A | A |
| s1 | 10 | 770 | 1015 | 0.988 | 1.011 | A | A | A | B |
| s2 | 0.5 | 4013 | 4101 | 0.670 | 0.693 | A | A | A | A |
| s2 | 1 | 3499 | 3591 | 0.755 | 0.776 | A | A | A | A |
| s2 | 2 | 2631 | 2758 | 0.862 | 0.881 | A | A | A | A |
| s2 | 5 | 1384 | 1582 | 0.958 | 0.977 | A | B | A | A |
| s2 | 10 | 749 | 981 | 0.985 | 1.007 | A | A | A | B |
| s3 | 0.5 | 3180 | 3257 | 0.730 | 0.757 | B | B | A | B |
| s3 | 1 | 2865 | 2945 | 0.783 | 0.809 | B | B | A | B |
| s3 | 2 | 2285 | 2392 | 0.862 | 0.885 | B | B | A | B |
| s3 | 5 | 1303 | 1480 | 0.952 | 0.972 | B | B | A | B |
| s3 | 10 | 729 | 948 | 0.983 | 1.005 | B | B | A | B |
| s4 | 0.5 | 2633 | 2709 | 0.773 | 0.801 | B | B | B | B |
| s4 | 1 | 2421 | 2502 | 0.809 | 0.836 | B | B | B | B |
| s4 | 2 | 2012 | 2114 | 0.868 | 0.892 | B | B | B | B |
| s4 | 5 | 1226 | 1391 | 0.948 | 0.970 | B | B | A | B |
| s4 | 10 | 708 | 919 | 0.981 | 1.003 | B | B | A | B |
| s5 | 0.5 | 2247 | 2321 | 0.804 | 0.833 | C | C | B | C |
| s5 | 1 | 2095 | 2174 | 0.830 | 0.858 | C | C | B | C |
| s5 | 2 | 1793 | 1890 | 0.875 | 0.901 | C | C | B | C |
| s5 | 5 | 1155 | 1310 | 0.946 | 0.968 | C | C | A | C |
| s5 | 10 | 688 | 891 | 0.979 | 1.001 | C | B | A | D |
| s6 | 0.5 | 1959 | 2035 | 0.828 | 0.858 | C | C | B | C |
| s6 | 1 | 1845 | 1928 | 0.847 | 0.876 | C | C | B | C |
| s6 | 2 | 1614 | 1714 | 0.883 | 0.910 | C | D | B | C |
| s6 | 5 | 1089 | 1241 | 0.945 | 0.968 | C | C | A | D |
| s6 | 10 | 668 | 867 | 0.977 | 1.000 | C | D | A | D |
| s7 | 0.5 | 1736 | 1815 | 0.847 | 0.877 | D | D | C | C |
| s7 | 1 | 1648 | 1733 | 0.862 | 0.891 | D | D | B | D |
| s7 | 2 | 1466 | 1568 | 0.890 | 0.918 | D | C | B | D |
| s7 | 5 | 1029 | 1178 | 0.944 | 0.968 | D | D | B | D |
| s7 | 10 | 649 | 844 | 0.976 | 0.999 | D | D | A | D |
| s8 | 0.5 | 1559 | 1642 | 0.862 | 0.892 | D | D | C | D |
| s8 | 1 | 1488 | 1579 | 0.874 | 0.904 | D | D | C | D |
| s8 | 2 | 1342 | 1449 | 0.897 | 0.925 | D | D | B | D |
| s8 | 5 | 974 | 1124 | 0.944 | 0.969 | D | D | B | D |
| s8 | 10 | 630 | 824 | 0.975 | 0.998 | D | B | A | D |
