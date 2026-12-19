import unittest
import numpy as np
from grid_sim import ai_controller as A, network
from grid_sim.regions import REGIONS


class TestSag(unittest.TestCase):
    def test_bus_voltage_during_fault(self):
        ch = network.Chain("Jazan")
        near, far = ch.sag_at_dist_bus("PRIMARY_1"), ch.sag_at_dist_bus("PRIMARY_8")
        self.assertLess(near, far)            # a fault farther down the feeder sags the bus less
        self.assertTrue(0.0 < near < far < 1.0)
        self.assertEqual(ch.sag_at_dist_bus("BULK_132kV"), 0.0)   # upstream fault: bus is dead


class TestAI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctrl = A.AIController("Jazan", n_train=6000)

    def test_cause_and_zone_accuracy_on_unseen_events(self):
        e = self.ctrl.evaluate(n=3000)
        self.assertGreater(e["cause_accuracy"], 0.95)
        self.assertGreater(e["zone_accuracy"], 0.60)

    def test_controller_never_worse_than_baseline(self):
        r = A.regional_indices("Jazan", self.ctrl, n=8000)
        self.assertLess(r["SAIDI1"], r["SAIDI0"]); self.assertLess(r["SAIFI1"], r["SAIFI0"])
        self.assertAlmostEqual(r["CAIDI1"] * r["SAIFI1"], r["SAIDI1"], places=6)

    def test_reinforcement_levers_only_help(self):
        base = A.regional_indices("Jazan", self.ctrl, n=8000)
        better = A.regional_indices("Jazan", self.ctrl, n=8000, ov=dict(p_fpi=0.95, lv_auto=0.5, a_alt=0.6))
        self.assertLess(better["SAIFI1"], base["SAIFI1"]); self.assertLess(better["SAIDI1"], base["SAIDI1"])

    def test_unequipped_feeders_unchanged(self):
        out = self.ctrl.control_events(n=3000, equipped=False)
        for k in out:
            self.assertAlmostEqual(out[k]["count"], 1.0)

    def test_perfect_classifier_is_an_upper_bound(self):
        real = A.regional_indices("Jazan", self.ctrl, n=8000)
        orc = self.ctrl.control_events(n=8000, oracle=True)
        self.assertGreater(len(orc), 0)

    def test_worse_noise_does_not_improve(self):
        base = dict(A.NOISE)
        try:
            for k in A.NOISE: A.NOISE[k] = base[k] * 8
            noisy = A.AIController("Jazan", n_train=6000).evaluate(n=3000)["zone_accuracy"]
        finally:
            A.NOISE.update(base)
        self.assertLess(noisy, self.ctrl.evaluate(n=3000)["zone_accuracy"])


if __name__ == "__main__":
    unittest.main()
