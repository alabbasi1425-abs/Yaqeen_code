# Zone classification on the same faults through two plants (Makkah)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 33/40 (82%), within one zone 39/40 (98%)
- Simulink plant, raw values: exact zone 16/40 (40%), within one zone 31/40 (78%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 32/40 (80%), within one zone 39/40 (98%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 6365 | 6384 | 0.617 | 0.636 | A | A | A | A |
| s1 | 1 | 4999 | 5058 | 0.774 | 0.790 | A | A | A | A |
| s1 | 2 | 3257 | 3400 | 0.902 | 0.918 | A | A | A | A |
| s1 | 5 | 1497 | 1718 | 0.975 | 0.997 | A | B | A | A |
| s1 | 10 | 776 | 1021 | 0.991 | 1.016 | A | A | A | B |
| s2 | 0.5 | 4789 | 4827 | 0.683 | 0.706 | A | A | A | A |
| s2 | 1 | 4028 | 4084 | 0.781 | 0.802 | A | A | A | A |
| s2 | 2 | 2870 | 2986 | 0.888 | 0.907 | A | A | A | A |
| s2 | 5 | 1429 | 1629 | 0.969 | 0.990 | A | A | A | A |
| s2 | 10 | 760 | 994 | 0.989 | 1.014 | A | C | A | B |
| s3 | 0.5 | 3835 | 3872 | 0.736 | 0.762 | B | B | B | B |
| s3 | 1 | 3356 | 3406 | 0.800 | 0.825 | B | B | B | B |
| s3 | 2 | 2549 | 2644 | 0.884 | 0.906 | B | B | A | B |
| s3 | 5 | 1363 | 1544 | 0.964 | 0.986 | B | B | A | B |
| s3 | 10 | 743 | 967 | 0.987 | 1.012 | B | C | A | D |
| s4 | 0.5 | 3196 | 3242 | 0.775 | 0.802 | B | B | B | B |
| s4 | 1 | 2870 | 2926 | 0.819 | 0.846 | B | B | B | B |
| s4 | 2 | 2282 | 2373 | 0.885 | 0.909 | B | B | B | B |
| s4 | 5 | 1299 | 1469 | 0.960 | 0.983 | B | C | A | C |
| s4 | 10 | 727 | 944 | 0.986 | 1.010 | B | C | A | C |
| s5 | 0.5 | 2739 | 2787 | 0.804 | 0.833 | C | C | B | C |
| s5 | 1 | 2504 | 2562 | 0.836 | 0.865 | C | C | B | C |
| s5 | 2 | 2060 | 2148 | 0.889 | 0.915 | C | C | B | C |
| s5 | 5 | 1238 | 1399 | 0.958 | 0.981 | C | C | A | C |
| s5 | 10 | 711 | 921 | 0.984 | 1.009 | C | C | A | C |
| s6 | 0.5 | 2396 | 2452 | 0.827 | 0.856 | C | C | C | C |
| s6 | 1 | 2219 | 2284 | 0.851 | 0.880 | C | C | B | C |
| s6 | 2 | 1874 | 1965 | 0.893 | 0.920 | C | C | B | C |
| s6 | 5 | 1180 | 1337 | 0.956 | 0.980 | C | C | A | C |
| s6 | 10 | 695 | 901 | 0.983 | 1.008 | C | D | A | C |
| s7 | 0.5 | 2129 | 2189 | 0.845 | 0.875 | D | D | C | C |
| s7 | 1 | 1991 | 2061 | 0.864 | 0.894 | D | D | C | D |
| s7 | 2 | 1717 | 1810 | 0.898 | 0.926 | D | D | C | D |
| s7 | 5 | 1126 | 1280 | 0.955 | 0.980 | D | D | A | D |
| s7 | 10 | 679 | 882 | 0.982 | 1.007 | D | D | A | C |
| s8 | 0.5 | 1916 | 1983 | 0.860 | 0.890 | D | D | C | D |
| s8 | 1 | 1805 | 1883 | 0.875 | 0.905 | D | D | C | D |
| s8 | 2 | 1583 | 1682 | 0.903 | 0.932 | D | D | B | D |
| s8 | 5 | 1075 | 1230 | 0.954 | 0.979 | D | D | A | D |
| s8 | 10 | 663 | 866 | 0.981 | 1.006 | D | C | A | C |
