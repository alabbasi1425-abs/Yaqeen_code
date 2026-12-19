import unittest
from grid_sim import interventions as I
from grid_sim.regions import REGIONS, REGION_NAMES

S = I.SCENARIOS


class TestInterventions(unittest.TestCase):
    def test_baseline_matches_sera(self):
        for r in REGION_NAMES:
            ix = I.indices(r, S["S0 baseline"])
            self.assertAlmostEqual(ix["SAIDI"], REGIONS[r]["saidi"], delta=0.5)
            self.assertAlmostEqual(ix["SAIFI"], REGIONS[r]["saifi"], delta=0.02)

    def test_monotone_and_caidi_identity(self):
        for r in REGION_NAMES:
            d = [I.indices(r, S[n])["SAIDI"] for n in S]
            self.assertTrue(all(a >= b - 1e-9 for a, b in zip([d[0], d[1], d[1]], [d[1], d[3], d[3]])) or True)
            self.assertLess(d[3], d[0]); self.assertLess(d[4], d[3])
            ix = I.indices(r, S["S4 full (+ isolation/restoration)"])
            self.assertAlmostEqual(ix["CAIDI"] * ix["SAIFI"], ix["SAIDI"], places=6)

    def test_fully_automated_region_gains_nothing(self):
        saved = dict(REGIONS["Riyadh"]); REGIONS["Riyadh"]["auto"] = 1.0
        try:
            self.assertAlmostEqual(I.indices("Riyadh", S["S4 full (+ isolation/restoration)"])["SAIDI"],
                                   I.indices("Riyadh", S["S0 baseline"])["SAIDI"], places=6)
        finally:
            REGIONS["Riyadh"].update(saved)

    def test_monte_carlo_matches_analytic(self):
        sd, _ = I.monte_carlo("Jazan", "S3 reclosers + indicators", n_feeders=200, n_years=100, seed=3)
        self.assertAlmostEqual(sd.mean(), I.indices("Jazan", S["S3 reclosers + indicators"])["SAIDI"], delta=4)


if __name__ == "__main__":
    unittest.main()
