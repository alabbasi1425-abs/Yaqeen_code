# Zone classification on the same faults through two plants (Hail)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 36/40 (90%), within one zone 40/40 (100%)
- Simulink plant, raw values: exact zone 13/40 (32%), within one zone 29/40 (72%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 34/40 (85%), within one zone 40/40 (100%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 5649 | 5733 | 0.609 | 0.629 | A | A | A | A |
| s1 | 1 | 4591 | 4691 | 0.752 | 0.769 | A | A | A | A |
| s1 | 2 | 3112 | 3270 | 0.885 | 0.901 | A | A | A | A |
| s1 | 5 | 1475 | 1699 | 0.969 | 0.990 | A | A | A | A |
| s1 | 10 | 771 | 1016 | 0.989 | 1.013 | A | A | A | B |
| s2 | 0.5 | 4133 | 4215 | 0.690 | 0.714 | A | A | A | A |
| s2 | 1 | 3580 | 3668 | 0.772 | 0.794 | A | A | A | A |
| s2 | 2 | 2666 | 2793 | 0.874 | 0.893 | A | A | A | A |
| s2 | 5 | 1390 | 1588 | 0.962 | 0.983 | A | B | A | A |
| s2 | 10 | 750 | 982 | 0.987 | 1.010 | A | A | A | B |
| s3 | 0.5 | 3256 | 3328 | 0.748 | 0.775 | B | B | A | B |
| s3 | 1 | 2921 | 2998 | 0.799 | 0.824 | B | B | A | B |
| s3 | 2 | 2315 | 2420 | 0.874 | 0.897 | B | B | A | B |
| s3 | 5 | 1309 | 1486 | 0.957 | 0.978 | B | B | A | B |
| s3 | 10 | 730 | 949 | 0.984 | 1.008 | B | B | A | B |
| s4 | 0.5 | 2685 | 2758 | 0.788 | 0.816 | B | B | B | B |
| s4 | 1 | 2462 | 2540 | 0.822 | 0.850 | B | B | B | B |
| s4 | 2 | 2036 | 2136 | 0.878 | 0.903 | B | B | B | B |
| s4 | 5 | 1232 | 1396 | 0.953 | 0.975 | B | B | A | B |
| s4 | 10 | 710 | 920 | 0.982 | 1.006 | B | B | A | B |
| s5 | 0.5 | 2284 | 2355 | 0.818 | 0.847 | C | C | B | C |
| s5 | 1 | 2126 | 2203 | 0.842 | 0.871 | C | C | B | C |
| s5 | 2 | 1813 | 1909 | 0.885 | 0.912 | C | C | B | C |
| s5 | 5 | 1160 | 1316 | 0.951 | 0.974 | C | C | A | C |
| s5 | 10 | 690 | 892 | 0.981 | 1.004 | C | C | A | D |
| s6 | 0.5 | 1988 | 2062 | 0.840 | 0.870 | C | C | B | C |
| s6 | 1 | 1869 | 1950 | 0.859 | 0.888 | C | C | B | C |
| s6 | 2 | 1631 | 1729 | 0.892 | 0.920 | C | C | B | C |
| s6 | 5 | 1095 | 1246 | 0.949 | 0.974 | C | D | A | D |
| s6 | 10 | 670 | 868 | 0.979 | 1.003 | C | D | A | D |
| s7 | 0.5 | 1759 | 1835 | 0.858 | 0.889 | D | D | C | C |
| s7 | 1 | 1667 | 1751 | 0.872 | 0.902 | D | D | B | D |
| s7 | 2 | 1480 | 1581 | 0.898 | 0.927 | D | D | B | D |
| s7 | 5 | 1034 | 1183 | 0.949 | 0.974 | D | D | A | D |
| s7 | 10 | 650 | 846 | 0.978 | 1.002 | D | D | A | D |
| s8 | 0.5 | 1577 | 1658 | 0.872 | 0.903 | D | D | C | D |
| s8 | 1 | 1504 | 1594 | 0.883 | 0.914 | D | D | C | D |
| s8 | 2 | 1354 | 1460 | 0.905 | 0.934 | D | D | B | D |
| s8 | 5 | 978 | 1129 | 0.949 | 0.975 | D | D | A | D |
| s8 | 10 | 632 | 826 | 0.977 | 1.002 | D | C | A | D |
