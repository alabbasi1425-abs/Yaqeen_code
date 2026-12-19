# Zone classification on the same faults through two plants (Madinah)

The classifier sees head current and bus voltage only. 8 sections x 5 fault resistances (0.5, 1, 2, 5, 10 ohm), load x1.0.

- Python circuit: exact zone 32/40 (80%), within one zone 40/40 (100%)
- Simulink plant, raw values: exact zone 13/40 (32%), within one zone 30/40 (75%)
- Simulink plant, bus voltage expressed against its 1.04 pu source (as the controller was trained): exact zone 34/40 (85%), within one zone 40/40 (100%)
- Cause: grid_sim.primary_signature computes fault voltage against a 1.0 pu source; the Simulink source is set to V_SRC = 1.04 pu, so its voltages read about 0.03 pu higher in every fault. The normalisation is a unit convention (like kV and kI), not a retrain.

| fault | Rf | I Python (A) | I Simulink (A) | V Python | V Simulink | true zone | AI Python | AI Simulink raw | AI Simulink normalised |
|---|---|---|---|---|---|---|---|---|---|
| s1 | 0.5 | 5803 | 5879 | 0.626 | 0.646 | A | A | A | A |
| s1 | 1 | 4676 | 4772 | 0.766 | 0.784 | A | A | A | A |
| s1 | 2 | 3140 | 3298 | 0.893 | 0.910 | A | A | A | A |
| s1 | 5 | 1478 | 1703 | 0.972 | 0.993 | A | A | A | A |
| s1 | 10 | 771 | 1017 | 0.990 | 1.015 | A | A | A | B |
| s2 | 0.5 | 4217 | 4294 | 0.704 | 0.728 | A | A | A | A |
| s2 | 1 | 3635 | 3720 | 0.784 | 0.806 | A | A | A | A |
| s2 | 2 | 2690 | 2816 | 0.882 | 0.902 | A | A | A | A |
| s2 | 5 | 1394 | 1592 | 0.965 | 0.986 | A | B | A | A |
| s2 | 10 | 751 | 983 | 0.988 | 1.012 | A | A | A | B |
| s3 | 0.5 | 3308 | 3377 | 0.760 | 0.787 | B | B | A | B |
| s3 | 1 | 2959 | 3033 | 0.809 | 0.835 | B | B | A | B |
| s3 | 2 | 2334 | 2439 | 0.881 | 0.905 | B | B | A | B |
| s3 | 5 | 1312 | 1490 | 0.960 | 0.982 | B | B | A | B |
| s3 | 10 | 731 | 950 | 0.985 | 1.010 | B | C | A | B |
| s4 | 0.5 | 2721 | 2791 | 0.799 | 0.827 | B | B | B | B |
| s4 | 1 | 2490 | 2566 | 0.832 | 0.860 | B | B | B | B |
| s4 | 2 | 2052 | 2151 | 0.885 | 0.911 | B | B | B | B |
| s4 | 5 | 1236 | 1400 | 0.956 | 0.979 | B | C | A | C |
| s4 | 10 | 711 | 921 | 0.984 | 1.008 | B | C | A | B |
| s5 | 0.5 | 2310 | 2379 | 0.827 | 0.857 | C | C | B | C |
| s5 | 1 | 2147 | 2222 | 0.851 | 0.880 | C | C | B | C |
| s5 | 2 | 1826 | 1921 | 0.891 | 0.919 | C | C | B | C |
| s5 | 5 | 1164 | 1319 | 0.954 | 0.978 | C | C | A | C |
| s5 | 10 | 690 | 893 | 0.982 | 1.006 | C | C | A | D |
| s6 | 0.5 | 2007 | 2080 | 0.849 | 0.879 | C | C | B | C |
| s6 | 1 | 1886 | 1965 | 0.866 | 0.896 | C | C | B | C |
| s6 | 2 | 1642 | 1739 | 0.898 | 0.926 | C | D | B | C |
| s6 | 5 | 1098 | 1249 | 0.953 | 0.978 | C | D | A | C |
| s6 | 10 | 671 | 869 | 0.981 | 1.005 | C | D | A | D |
| s7 | 0.5 | 1774 | 1849 | 0.865 | 0.897 | D | D | C | C |
| s7 | 1 | 1680 | 1763 | 0.879 | 0.909 | D | D | B | D |
| s7 | 2 | 1490 | 1589 | 0.904 | 0.933 | D | D | B | D |
| s7 | 5 | 1037 | 1186 | 0.952 | 0.978 | D | D | A | D |
| s7 | 10 | 651 | 847 | 0.980 | 1.005 | D | D | A | D |
| s8 | 0.5 | 1590 | 1669 | 0.879 | 0.910 | D | D | C | D |
| s8 | 1 | 1515 | 1603 | 0.890 | 0.920 | D | D | C | D |
| s8 | 2 | 1362 | 1467 | 0.910 | 0.940 | D | D | C | D |
| s8 | 5 | 982 | 1132 | 0.952 | 0.978 | D | D | A | D |
| s8 | 10 | 632 | 827 | 0.979 | 1.004 | D | C | A | D |
