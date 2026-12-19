"""The MATLAB/Simulink model was last run with the parameters exported when Jazan used the Raven (1/0 ACSR) conductor.
To compare the Python circuit with that Simulink run on identical electrical data, this module restores that
conductor for the comparison only. After re-exporting (export_for_matlab.py, now Merlin) and re-running MATLAB,
delete the import of this module from zone_sweep_score.py and before_after.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ieee738
from grid_sim import regions
ieee738.CONDUCTOR_TYPES["Raven"] = {"diameter_m": 0.0101, "resistance_25c_ohm_per_m": 5.469e-4, "resistance_75c_ohm_per_m": 7.36e-4,
                                    "rated_ampacity_a": 219.0, "normal_max_c": 75.0, "emergency_max_c": 90.0}
regions.REGIONS["Jazan"]["conductor"] = "Raven"
