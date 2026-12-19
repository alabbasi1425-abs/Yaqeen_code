YAQEEN - Simulink only, all 13 regions
1. Open MATLAB in this folder (simulink). Needs Simulink + Simscape Electrical (Specialized Power Systems).
2. Delete YAQEEN_Live.slx if it exists (the script rebuilds the plant for every region).
3. Type:   yq_run_13          (one region:  yq_run_13({'Riyadh'}) )
4. Send back the folder results_13 (measurements_13_regions.csv, calibration_13_regions.csv, status_13_regions.csv, zone_sweep_*.csv)
   and any error text printed in the MATLAB window.
Not run by the author (no MATLAB here). yq_build_live reports every block/parameter name that fails.
