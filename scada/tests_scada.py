import unittest
from scada.engine import Scada


def run(sc, seconds, dt=5):
    for _ in range(int(seconds / dt)):
        sc.step(dt)
    return sc.snapshot()


class TestScada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Scada("Jazan")   # trains the AI once

    def test_normal_state(self):
        s = Scada("Jazan").snapshot()
        self.assertEqual(s["supply"], ["main"] * 4)
        self.assertAlmostEqual(s["served_pct"], 100.0)
        self.assertTrue(0.95 < s["v_bus"] < 1.06)

    def test_operator_can_open_and_close(self):
        sc = Scada("Jazan"); sc.operate("CB3", False)
        self.assertEqual(sc.snapshot()["supply"], [None] * 4)
        sc.step(10); sc.operate("CB3", True)
        self.assertEqual(sc.snapshot()["supply"], ["main"] * 4)
        sc.operate("S2", False)
        self.assertEqual(sc.snapshot()["supply"], ["main", "main", None, None])
        sc.operate("TIE", True)
        self.assertEqual(sc.snapshot()["supply"], ["main", "main", "tie", "tie"])

    def test_transient_fault_reclosed_by_ai(self):
        sc = Scada("Jazan"); sc.inject("feeder", node=3, rf=1.0, transient=True)
        s = run(sc, 30, dt=1)
        self.assertEqual(s["supply"], ["main"] * 4)
        self.assertEqual(s["saifi"], 0.0); self.assertGreater(s["maifi"], 0.0)

    def test_permanent_fault_isolated_and_restored(self):
        sc = Scada("Jazan"); sc.load_mode = "manual"; sc.load_manual = 0.7   # light load: the tie feeder can carry zone D
        sc.inject("feeder", node=6, rf=2.0, transient=False)
        s = run(sc, 600)
        self.assertEqual(s["supply"][0:2], ["main", "main"])
        self.assertIsNone(s["supply"][2])                # faulted zone stays dead until repair
        self.assertEqual(s["supply"][3], "tie")
        self.assertGreater(s["served_pct"], 70.0)

    def test_crew_repair_returns_to_normal(self):
        sc = Scada("Jazan"); sc.inject("feeder", node=6, rf=2.0, transient=False)
        s = run(sc, 5 * 3600, dt=30)
        self.assertEqual(s["supply"], ["main"] * 4)
        self.assertIsNone(s["fault"]); self.assertGreater(s["saidi"], 0.0)

    def test_ai_off_leaves_feeder_dead_until_operator_acts(self):
        sc = Scada("Jazan"); sc.ai_mode = "off"; sc.inject("feeder", node=6, rf=2.0, transient=False)
        s = run(sc, 900)
        self.assertEqual(s["supply"], [None] * 4)
        self.assertEqual(s["queue"], [])

    def test_advisory_waits_for_approval(self):
        sc = Scada("Jazan"); sc.ai_mode = "advisory"; sc.inject("feeder", node=6, rf=2.0, transient=False)
        self.assertTrue(sc.snapshot()["advice"])
        s = run(sc, 300); self.assertEqual(s["supply"], [None] * 4)
        sc.approve(); s = run(sc, 300); self.assertNotEqual(s["supply"], [None] * 4)

    def test_ai_beats_manual_on_customer_minutes(self):
        def go(mode):
            sc = Scada("Jazan", seed=3); sc.ai_mode = mode; sc.inject("feeder", node=6, rf=2.0, transient=False)
            if mode == "off":
                sc.dispatch_crew()
            return run(sc, 6 * 3600, dt=30)["saidi"]
        self.assertLess(go("auto"), go("off"))

    def test_upstream_loss_and_generation_trip(self):
        sc = Scada("Riyadh"); sc.inject("upstream")
        self.assertEqual(sc.snapshot()["supply"], [None] * 4)
        sc.repair(); sc.step(10); self.assertEqual(sc.snapshot()["supply"], ["main"] * 4)
        sc.trip_generator(0.15); s = sc.step(5)
        self.assertLess(s["freq"], 60.0)

    def test_overload_trips_breaker(self):
        sc = Scada("Jazan"); sc.load_mode = "manual"; sc.load_manual = 2.2; sc.ai_mode = "off"
        s = run(sc, 120, dt=10)
        self.assertFalse(s["switches"]["CB3"])


class TestIndicators(unittest.TestCase):
    def test_indicators_name_the_zone_and_restore_the_rest(self):
        for seed in (1, 2, 3):
            sc = Scada("Jazan", seed=seed); sc.fpi = True; sc.load_mode = "manual"; sc.load_manual = 0.7
            sc.inject("feeder", node=6, rf=2.0, transient=False)
            s = run(sc, 600)
            self.assertEqual(s["fault"]["ai"]["zone"], 2)
            self.assertEqual(s["supply"][:2], ["main", "main"]); self.assertIsNone(s["supply"][2]); self.assertEqual(s["supply"][3], "tie")


class TestSectionTransfer(unittest.TestCase):
    def test_heavy_load_keeps_the_tie_open_and_says_why(self):
        sc = Scada("Jazan"); sc.load_mode = "manual"; sc.load_manual = 1.16
        sc.inject("feeder", node=6, rf=2.0, transient=False)
        s = run(sc, 600)
        self.assertFalse(s["switches"]["TIE"])
        self.assertIsNone(s["supply"][3])
        self.assertEqual(s["transfer"]["restored"], [])
        self.assertTrue(any("Section transfer" in l["text"] for l in s["log"]))
        why = s["transfer"]["no_transfer_reason"]
        self.assertIn("end voltage", why)            # capacity is enough here; the voltage band is what blocks it
        self.assertTrue(any(why in l["text"] for l in s["log"]))

    def test_light_load_transfers_and_reports_the_check(self):
        sc = Scada("Jazan"); sc.load_mode = "manual"; sc.load_manual = 0.7
        sc.inject("feeder", node=6, rf=2.0, transient=False)
        s = run(sc, 600)
        self.assertEqual(s["transfer"]["restored"], ["D"])
        self.assertGreaterEqual(s["transfer"]["end_voltage_pu"], 0.95)
        self.assertLessEqual(s["transfer"]["transferred_mva"], s["transfer"]["spare_mva"])

    def test_never_worse_than_no_transfer(self):
        # with the module the number of zones supplied is never below the case where the tie stays open
        for scale in (0.5, 0.7, 1.0, 1.16):
            sc = Scada("Jazan"); sc.load_mode = "manual"; sc.load_manual = scale
            sc.inject("feeder", node=6, rf=2.0, transient=False)
            s = run(sc, 600)
            self.assertGreaterEqual(sum(1 for x in s["supply"] if x), 2)


class TestHistory(unittest.TestCase):
    def test_every_event_is_saved_with_a_date(self):
        import tempfile, os, csv
        d = tempfile.mkdtemp(); path = os.path.join(d, "h.csv")
        sc = Scada("Jazan"); sc.history_path = path
        sc.inject("feeder", node=6, rf=2.0, transient=False); run(sc, 300)
        rows = list(csv.DictReader(open(path, encoding="utf-8")))
        self.assertGreaterEqual(len(rows), 4)
        self.assertTrue(all(r["date_time"][:2] == "20" for r in rows))
        self.assertTrue(any(r["level"] == "ALARM" and "TRIPPED" in r["text"] for r in rows))
        self.assertTrue(any(r["level"] == "AI" for r in rows))
    def test_http_download(self):
        from scada import server
        import tempfile, os
        server.HISTORY = os.path.join(tempfile.mkdtemp(), "h.csv"); server.SIM["s"] = None
        c = server.app.test_client(); c.get("/api/state")
        c.post("/api/fault", json={"kind": "feeder", "node": 6, "rf": 2.0, "transient": False})
        r = c.get("/api/history"); self.assertEqual(r.status_code, 200); self.assertIn(b"date_time", r.data)
        server.SIM["s"] = None


class TestLiveLink(unittest.TestCase):
    """Closed loop through the live-link protocol with the stand-in plant (not Simulink)."""
    def pump(self, sc, gain=1.04):
        from scada.live_plant_stub import measure
        sc.live_ingest(measure(sc.live_commands(), gain_i=gain))

    def test_protection_waits_for_plant_and_uses_its_measurement(self):
        sc = Scada("Jazan"); sc.live_enable(True); self.pump(sc)
        sc.inject("feeder", node=6, rf=2.0, transient=False)
        self.assertTrue(sc.sw["CB3"])                                                                  # no trip yet
        t0 = sc.t; sc.step(30); self.assertEqual(sc.t, t0)                                           # time stands still
        self.assertTrue(sc.snapshot()["live"]["awaiting"])
        self.pump(sc, gain=1.04)                                                                      # plant answers
        self.assertFalse(sc.sw["CB3"])
        f = sc.fault
        self.assertTrue(f["measured"]); self.assertEqual(f["diag"]["source"], "plant")
        true_i = sc.plant.primary_signature(6, 2.0, sc.scale_now())[0] * sc.plant.rated
        self.assertAlmostEqual(f["i_fault_a"] / true_i, 1.04, places=2)                               # engine used the plant's number

    def test_closed_loop_with_plant_measurements_ends_in_normal_state(self):
        sc = Scada("Jazan"); sc.live_enable(True); self.pump(sc)
        sc.inject("feeder", node=6, rf=2.0, transient=False); self.pump(sc)
        for _ in range(720):                       # 6 h in 30 s steps, plant answers every state change
            sc.step(30); self.pump(sc)
        s = sc.snapshot()
        self.assertEqual(s["supply"], ["main"] * 4); self.assertIsNone(s["fault"])
        self.assertGreater(s["saidi"], 0.0)

    def test_dead_plant_falls_back(self):
        import time
        sc = Scada("Jazan"); sc.live_enable(True)
        sc.inject("feeder", node=6, rf=2.0, transient=False)
        sc.awaiting = time.time() - 25
        sc.step(5)
        self.assertFalse(sc.live); self.assertFalse(sc.sw["CB3"])

    def test_http_protocol(self):
        from scada import server
        from scada.live_plant_stub import measure
        server.SIM["s"] = Scada("Jazan"); c = server.app.test_client()
        c.post("/api/live/enable", json={"enabled": True})
        cmd = c.get("/api/live/commands").get_json()
        self.assertTrue(cmd["live_enabled"]); self.assertEqual(cmd["switches"]["CB3"], True)
        r = c.post("/api/live/measure", json=measure(cmd)).get_json()
        self.assertTrue(r["synced"])
        self.assertEqual(c.post("/api/live/measure", json={"x": 1}).status_code, 400)
        server.SIM["s"] = None


if __name__ == "__main__":
    unittest.main()
