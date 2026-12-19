import unittest
import numpy as np
from grid_sim import network, frequency, outages, dataset
from grid_sim.regions import REGIONS, REGION_NAMES


class TestRegions(unittest.TestCase):
    def test_thirteen_regions_and_ieee1366_identity(self):
        self.assertEqual(len(REGIONS), 13)
        for r in REGIONS.values():
            # IEEE 1366: SAIDI = SAIFI x CAIDI (CAIDI is derived, so this checks the rounding only)
            self.assertAlmostEqual(r["saifi"] * r["caidi"], r["saidi"], delta=0.02 * r["saidi"])


class TestNetwork(unittest.TestCase):
    def test_power_balance_all_regions(self):
        for r in REGION_NAMES:
            for sc in (0.3, 1.0, 1.5):
                s = network.Chain(r).solve(sc)
                self.assertAlmostEqual(s["p_src_pu"], s["p_load_pu"] + s["losses_pu"], places=9)

    def test_design_point_current(self):
        for r in REGION_NAMES:
            s = network.Chain(r).solve(1.0)
            self.assertAlmostEqual(s["i_head_a"] / network.rated_a(r), network.DESIGN_LOADING, places=3)

    def test_voltage_drops_with_load_and_stays_physical(self):
        for r in REGION_NAMES:
            ch = network.Chain(r)
            v1, v2 = ch.solve(0.5)["vmin"], ch.solve(1.5)["vmin"]
            self.assertLess(v2, v1)
            self.assertTrue(0.7 < v2 < 1.05)

    def test_single_element_analytic(self):
        # one series element + one load: V_end = V_src - z*I with I = conj(S/V_end)
        ch = network.Chain("Riyadh")
        s = ch.solve(1.0)
        V, I_br, S = ch._solve_raw(1.0)
        k = ch.names.index("PRIMARY_4")
        v_prev = V[k - 1]
        self.assertAlmostEqual(abs(v_prev - ch.z[k] * I_br[k]), abs(V[k]), places=9)

    def test_ampacity_matches_rated_at_rating_basis(self):
        # the IEEE 738 conductor table is calibrated to published ampacity at 25 C, 0.61 m/s, 75 C
        for r in REGION_NAMES:
            self.assertAlmostEqual(network.ampacity_a(r, 32.0, 0.6) / network.rated_a(r), 1.0, delta=0.01)

    def test_hotter_means_lower_ampacity(self):
        self.assertLess(network.ampacity_a("Riyadh", 45, 1.0), network.ampacity_a("Riyadh", 20, 1.0))

    def test_idmt_formula(self):
        # t = 0.14*TMS/((I/Is)^0.02 - 1): at 10x pickup, TMS 0.15 -> 0.4455 s (hand calculation)
        self.assertAlmostEqual(network.idmt_time_s(1000.0, 100.0, 0.15), 0.14 * 0.15 / (10 ** 0.02 - 1), places=9)
        self.assertEqual(network.idmt_time_s(90.0, 100.0), float("inf"))

    def test_fault_current_larger_near_source(self):
        ch = network.Chain("Hail")
        self.assertGreater(ch.fault_current_a("PRIMARY_1"), ch.fault_current_a("PRIMARY_8"))


class TestFrequency(unittest.TestCase):
    def test_initial_rocof_analytic(self):
        r = frequency.simulate(0.10, H=4.0, D=0.0, R=1e9, headroom=0.0, ufls=[], t_end=2.0)
        self.assertAlmostEqual(r["rocof0_hz_s"], -0.10 * 60 / (2 * 4.0), delta=0.01)

    def test_steady_state_droop_analytic(self):
        r = frequency.simulate(0.05, H=4.0, D=1.0, R=0.05, headroom=0.25, ufls=[], t_end=80.0)
        self.assertAlmostEqual(r["f_ss_hz"] - 60.0, -0.05 / (1 / 0.05 + 1.0) * 60.0, delta=0.01)

    def test_ufls_triggers_only_for_large_loss(self):
        self.assertEqual(len(frequency.simulate(0.05)["stages"]), 0)
        self.assertGreaterEqual(len(frequency.simulate(0.25)["stages"]), 1)

    def test_nadir_monotonic_in_loss(self):
        n = [frequency.simulate(g, ufls=[])["nadir_hz"] for g in (0.02, 0.05, 0.10, 0.15)]
        self.assertTrue(all(a > b for a, b in zip(n, n[1:])))


class TestOutages(unittest.TestCase):
    def test_calibration_reproduces_sera(self):
        rng = np.random.default_rng(1)
        for r in REGION_NAMES:
            ix = outages.indices(outages.simulate_years(r, 300000, rng))
            R = REGIONS[r]
            self.assertAlmostEqual(ix["SAIFI"] / R["saifi"], 1.0, delta=0.02)
            self.assertAlmostEqual(ix["CAIDI"] / R["caidi"], 1.0, delta=0.03)
            self.assertAlmostEqual(ix["SAIDI"] / R["saidi"], 1.0, delta=0.04)

    def test_all_events_sustained(self):
        sim = outages.simulate_years("Jazan", 20000, np.random.default_rng(2))
        self.assertTrue((sim["events"]["minutes"] > outages.MOMENTARY_LIMIT_MIN).all())

    def test_cause_shares_sum_to_one(self):
        self.assertAlmostEqual(sum(c["share"] for c in outages.CAUSES.values()), 1.0)

    def test_automation_shortens_automatable_causes_relative_to_others(self):
        # same SERA CAIDI target: more automation must make automatable causes (primary faults)
        # faster RELATIVE to non-automatable ones (secondary faults)
        ratios = []
        saved = REGIONS["Riyadh"]["auto"]
        try:
            for a in (0.0, 0.2, 0.5):
                REGIONS["Riyadh"]["auto"] = a
                m = outages.calibration("Riyadh")["mean_min"]
                ratios.append(m["primary_fault"] / m["secondary_fault"])
        finally:
            REGIONS["Riyadh"]["auto"] = saved
        self.assertTrue(ratios[0] > ratios[1] > ratios[2])


class TestDataset(unittest.TestCase):
    def test_hazard_calibrated_to_saifi(self):
        df = dataset.make_dataset(n_feeders=40, n_years=8, seed=3)
        for i, r in enumerate(REGION_NAMES):
            rate = df[df.region == i].outage.mean() * 365
            self.assertAlmostEqual(rate / REGIONS[r]["saifi"], 1.0, delta=0.12)   # sampling noise at this size
            self.assertAlmostEqual(df[df.region == i].p_true.mean() * 365 / REGIONS[r]["saifi"], 1.0, delta=0.02)

    def test_event_durations_sustained_and_mean_caidi(self):
        df = dataset.make_dataset(n_feeders=40, n_years=8, seed=3)
        for i, r in enumerate(REGION_NAMES):
            d = df[(df.region == i) & (df.outage == 1)].duration_min
            self.assertTrue((d > 5).all())
            self.assertAlmostEqual(d.mean() / REGIONS[r]["caidi"], 1.0, delta=0.01)


if __name__ == "__main__":
    unittest.main()
