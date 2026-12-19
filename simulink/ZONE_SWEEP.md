# Zone classification on the same faults through two plants (Jazan)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 36/40 (90%), within one zone 40/40 (100%)
- Simulink plant, raw values: exact zone 10/40 (25%), within one zone 24/40 (60%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 23/40 (58%), within one zone 38/40 (95%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 6095 | 4967 | 0.591 | 0.763 | A | A | A | A |
| s1 | 1 | 4860 | 4003 | 0.752 | 0.858 | A | A | A | A |
| s1 | 2 | 3214 | 2811 | 0.890 | 0.943 | A | A | A | A |
| s1 | 5 | 1492 | 1474 | 0.971 | 1.005 | A | A | A | A |
| s1 | 10 | 775 | 854 | 0.990 | 1.022 | A | A | A | C |
| s2 | 0.5 | 4631 | 3443 | 0.661 | 0.847 | A | A | A | A |
| s2 | 1 | 3929 | 2943 | 0.762 | 0.897 | A | A | A | A |
| s2 | 2 | 2832 | 2249 | 0.876 | 0.952 | A | A | A | A |
| s2 | 5 | 1424 | 1311 | 0.965 | 1.003 | A | A | A | B |
| s2 | 10 | 758 | 800 | 0.988 | 1.021 | A | A | A | C |
| s3 | 0.5 | 3731 | 2628 | 0.716 | 0.893 | B | B | A | B |
| s3 | 1 | 3285 | 2325 | 0.783 | 0.923 | B | B | A | B |
| s3 | 2 | 2515 | 1873 | 0.873 | 0.961 | B | B | A | B |
| s3 | 5 | 1357 | 1180 | 0.960 | 1.003 | B | B | A | C |
| s3 | 10 | 742 | 752 | 0.986 | 1.021 | B | C | A | C |
| s4 | 0.5 | 3123 | 2132 | 0.757 | 0.921 | B | B | A | B |
| s4 | 1 | 2816 | 1928 | 0.804 | 0.941 | B | B | A | B |
| s4 | 2 | 2254 | 1611 | 0.874 | 0.968 | B | B | A | C |
| s4 | 5 | 1293 | 1076 | 0.956 | 1.004 | B | B | A | C |
| s4 | 10 | 726 | 712 | 0.984 | 1.020 | B | C | A | C |
| s5 | 0.5 | 2685 | 1793 | 0.788 | 0.940 | C | C | B | C |
| s5 | 1 | 2462 | 1648 | 0.822 | 0.954 | C | C | A | C |
| s5 | 2 | 2036 | 1413 | 0.878 | 0.975 | C | C | A | C |
| s5 | 5 | 1232 | 990 | 0.953 | 1.005 | C | C | A | D |
| s5 | 10 | 710 | 676 | 0.982 | 1.020 | C | C | B | D |
| s6 | 0.5 | 2355 | 1552 | 0.813 | 0.953 | C | C | A | C |
| s6 | 1 | 2185 | 1443 | 0.839 | 0.964 | C | C | B | D |
| s6 | 2 | 1854 | 1263 | 0.883 | 0.981 | C | C | A | C |
| s6 | 5 | 1174 | 919 | 0.951 | 1.006 | C | C | A | D |
| s6 | 10 | 694 | 646 | 0.981 | 1.020 | C | D | B | D |
| s7 | 0.5 | 2097 | 1369 | 0.832 | 0.964 | D | D | B | D |
| s7 | 1 | 1964 | 1285 | 0.852 | 0.972 | D | D | A | C |
| s7 | 2 | 1699 | 1142 | 0.889 | 0.985 | D | D | A | D |
| s7 | 5 | 1120 | 858 | 0.950 | 1.007 | D | D | A | D |
| s7 | 10 | 678 | 619 | 0.980 | 1.020 | D | D | B | C |
| s8 | 0.5 | 1889 | 1229 | 0.848 | 0.972 | D | D | A | D |
| s8 | 1 | 1783 | 1162 | 0.864 | 0.978 | D | D | A | D |
| s8 | 2 | 1567 | 1046 | 0.894 | 0.989 | D | D | A | D |
| s8 | 5 | 1070 | 807 | 0.949 | 1.008 | D | D | A | C |
| s8 | 10 | 662 | 595 | 0.979 | 1.020 | D | C | B | C |
