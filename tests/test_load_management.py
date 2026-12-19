"""Tests of the priority load-management unit. Run: python -m unittest tests.test_load_management -v"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from grid_sim import load_management as LM, ai_controller as A

CURTAILABLE = sum(c[1] for c in LM.CLASSES[:2])      # industrial + commercial load share


class TestLoadManagement(unittest.TestCase):
    def test_priority_interrupts_fewer_customers_than_uniform_while_low_priority_load_lasts(self):
        for f in np.linspace(0.01, CURTAILABLE, 40):
            self.assertLessEqual(LM.customers_curtailed(f), f + 1e-12)

    def test_beyond_low_priority_load_priority_is_not_better_for_customer_count(self):
        # residential customers carry less load each than industrial ones, so deep shedding interrupts more customers
        self.assertGreater(LM.customers_curtailed(0.9), 0.9)

    def test_all_load_curtailed_interrupts_everyone(self):
        self.assertAlmostEqual(LM.customers_curtailed(1.0), 1.0)

    def test_critical_load_is_curtailed_last(self):
        self.assertEqual(LM.critical_curtailed(CURTAILABLE + LM.CLASSES[2][1] - 1e-6), 0.0)
        self.assertAlmostEqual(LM.critical_curtailed(1.0), 1.0)

    def test_overload_curtailment_is_smaller_than_a_feeder_trip(self):
        for ld in (1.15, 1.3, 1.7):
            self.assertTrue(0 < LM.overload_curtail(ld) < 1.0)
        self.assertEqual(LM.overload_curtail(1.0), 0.0)

    def test_ufls_ratio_below_one(self):
        for g in (0.05, 0.15, 0.25):
            self.assertTrue(0 < LM.ufls_customer_ratio(g) <= 1.0)

    def test_default_off_and_load_management_lowers_saifi(self):
        self.assertEqual(A.ASSUMPTIONS["lm_avail"], 0.0)
        c = A.AIController("Madinah")
        base = A.regional_indices("Madinah", c, ov={}, seed=3, n=8000)
        lm = A.regional_indices("Madinah", c, ov=dict(lm_avail=0.8), seed=3, n=8000)
        self.assertLess(lm["SAIFI1"], base["SAIFI1"])


if __name__ == "__main__":
    unittest.main()
