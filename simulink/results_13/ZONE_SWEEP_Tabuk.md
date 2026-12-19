# Zone classification on the same faults through two plants (Tabuk)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 36/40 (90%), within one zone 39/40 (98%)
- Simulink plant, raw values: exact zone 13/40 (32%), within one zone 29/40 (72%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 34/40 (85%), within one zone 40/40 (100%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 5575 | 5662 | 0.601 | 0.621 | A | A | A | A |
| s1 | 1 | 4550 | 4652 | 0.746 | 0.762 | A | A | A | A |
| s1 | 2 | 3098 | 3256 | 0.881 | 0.897 | A | A | A | A |
| s1 | 5 | 1473 | 1697 | 0.968 | 0.988 | A | A | A | A |
| s1 | 10 | 770 | 1016 | 0.989 | 1.012 | A | A | A | B |
| s2 | 0.5 | 4092 | 4176 | 0.684 | 0.707 | A | A | A | A |
| s2 | 1 | 3552 | 3642 | 0.766 | 0.788 | A | A | A | A |
| s2 | 2 | 2654 | 2781 | 0.870 | 0.889 | A | A | A | A |
| s2 | 5 | 1388 | 1586 | 0.961 | 0.981 | A | B | A | A |
| s2 | 10 | 750 | 982 | 0.986 | 1.009 | A | A | A | B |
| s3 | 0.5 | 3230 | 3304 | 0.742 | 0.769 | B | B | A | B |
| s3 | 1 | 2902 | 2980 | 0.793 | 0.819 | B | B | A | B |
| s3 | 2 | 2305 | 2411 | 0.870 | 0.893 | B | B | A | B |
| s3 | 5 | 1307 | 1484 | 0.955 | 0.976 | B | B | A | B |
| s3 | 10 | 730 | 949 | 0.984 | 1.007 | B | B | A | B |
| s4 | 0.5 | 2668 | 2741 | 0.783 | 0.811 | B | B | B | B |
| s4 | 1 | 2448 | 2527 | 0.818 | 0.845 | B | B | B | B |
| s4 | 2 | 2028 | 2129 | 0.875 | 0.900 | B | B | B | B |
| s4 | 5 | 1230 | 1395 | 0.952 | 0.973 | B | B | A | B |
| s4 | 10 | 709 | 920 | 0.982 | 1.005 | B | B | A | B |
| s5 | 0.5 | 2272 | 2344 | 0.813 | 0.843 | C | C | B | C |
| s5 | 1 | 2115 | 2193 | 0.838 | 0.867 | C | C | B | C |
| s5 | 2 | 1806 | 1903 | 0.882 | 0.908 | C | C | B | C |
| s5 | 5 | 1159 | 1314 | 0.949 | 0.972 | C | C | A | C |
| s5 | 10 | 689 | 892 | 0.980 | 1.003 | C | B | A | D |
| s6 | 0.5 | 1978 | 2053 | 0.836 | 0.866 | C | C | B | C |
| s6 | 1 | 1861 | 1943 | 0.855 | 0.884 | C | C | B | C |
| s6 | 2 | 1625 | 1724 | 0.889 | 0.916 | C | C | B | C |
| s6 | 5 | 1093 | 1244 | 0.948 | 0.972 | C | C | A | D |
| s6 | 10 | 669 | 868 | 0.979 | 1.002 | C | D | A | D |
| s7 | 0.5 | 1751 | 1828 | 0.854 | 0.885 | D | D | C | C |
| s7 | 1 | 1661 | 1745 | 0.869 | 0.899 | D | D | B | D |
| s7 | 2 | 1475 | 1577 | 0.896 | 0.924 | D | D | B | D |
| s7 | 5 | 1032 | 1181 | 0.947 | 0.972 | D | D | A | D |
| s7 | 10 | 650 | 845 | 0.977 | 1.001 | D | D | A | D |
| s8 | 0.5 | 1571 | 1653 | 0.869 | 0.899 | D | D | C | D |
| s8 | 1 | 1499 | 1589 | 0.880 | 0.910 | D | D | C | D |
| s8 | 2 | 1350 | 1456 | 0.902 | 0.931 | D | D | B | D |
| s8 | 5 | 977 | 1127 | 0.947 | 0.973 | D | D | B | D |
| s8 | 10 | 631 | 825 | 0.976 | 1.001 | D | B | A | D |
