# Zone classification on the same faults through two plants (Jazan)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 36/40 (90%), within one zone 40/40 (100%)
- Simulink plant, raw values: exact zone 16/40 (40%), within one zone 32/40 (80%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 30/40 (75%), within one zone 39/40 (98%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 6095 | 6128 | 0.591 | 0.609 | A | A | A | A |
| s1 | 1 | 4860 | 4925 | 0.752 | 0.768 | A | A | A | A |
| s1 | 2 | 3214 | 3358 | 0.890 | 0.905 | A | A | A | A |
| s1 | 5 | 1492 | 1713 | 0.971 | 0.992 | A | A | A | A |
| s1 | 10 | 775 | 1020 | 0.990 | 1.014 | A | A | A | B |
| s2 | 0.5 | 4631 | 4678 | 0.661 | 0.683 | A | A | A | A |
| s2 | 1 | 3929 | 3992 | 0.762 | 0.782 | A | A | A | A |
| s2 | 2 | 2832 | 2949 | 0.876 | 0.894 | A | A | A | A |
| s2 | 5 | 1424 | 1623 | 0.965 | 0.985 | A | A | A | A |
| s2 | 10 | 758 | 993 | 0.988 | 1.011 | A | A | A | B |
| s3 | 0.5 | 3731 | 3775 | 0.716 | 0.742 | B | B | B | B |
| s3 | 1 | 3285 | 3339 | 0.783 | 0.807 | B | B | B | B |
| s3 | 2 | 2515 | 2612 | 0.873 | 0.894 | B | B | A | B |
| s3 | 5 | 1357 | 1538 | 0.960 | 0.980 | B | B | A | B |
| s3 | 10 | 742 | 966 | 0.986 | 1.009 | B | C | A | B |
| s4 | 0.5 | 3123 | 3174 | 0.757 | 0.784 | B | B | B | B |
| s4 | 1 | 2816 | 2876 | 0.804 | 0.830 | B | B | B | B |
| s4 | 2 | 2254 | 2346 | 0.874 | 0.897 | B | B | B | B |
| s4 | 5 | 1293 | 1463 | 0.956 | 0.977 | B | B | A | C |
| s4 | 10 | 726 | 942 | 0.984 | 1.007 | B | C | A | D |
| s5 | 0.5 | 2685 | 2738 | 0.788 | 0.817 | C | C | B | C |
| s5 | 1 | 2462 | 2523 | 0.822 | 0.850 | C | C | B | C |
| s5 | 2 | 2036 | 2125 | 0.878 | 0.903 | C | C | B | C |
| s5 | 5 | 1232 | 1393 | 0.953 | 0.975 | C | C | A | C |
| s5 | 10 | 710 | 920 | 0.982 | 1.006 | C | C | A | D |
| s6 | 0.5 | 2355 | 2414 | 0.813 | 0.842 | C | C | C | C |
| s6 | 1 | 2185 | 2254 | 0.839 | 0.867 | C | C | B | C |
| s6 | 2 | 1854 | 1946 | 0.883 | 0.910 | C | C | B | C |
| s6 | 5 | 1174 | 1332 | 0.951 | 0.974 | C | C | A | C |
| s6 | 10 | 694 | 900 | 0.981 | 1.005 | C | D | A | C |
| s7 | 0.5 | 2097 | 2159 | 0.832 | 0.862 | D | D | C | C |
| s7 | 1 | 1964 | 2036 | 0.852 | 0.881 | D | D | C | D |
| s7 | 2 | 1699 | 1794 | 0.889 | 0.916 | D | D | C | D |
| s7 | 5 | 1120 | 1275 | 0.950 | 0.974 | D | D | A | C |
| s7 | 10 | 678 | 881 | 0.980 | 1.004 | D | D | A | C |
| s8 | 0.5 | 1889 | 1958 | 0.848 | 0.878 | D | D | C | D |
| s8 | 1 | 1783 | 1862 | 0.864 | 0.893 | D | D | C | D |
| s8 | 2 | 1567 | 1668 | 0.894 | 0.922 | D | D | C | D |
| s8 | 5 | 1070 | 1225 | 0.949 | 0.974 | D | D | A | C |
| s8 | 10 | 662 | 864 | 0.979 | 1.003 | D | C | A | C |
