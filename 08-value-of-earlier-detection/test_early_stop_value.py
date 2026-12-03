"""Checks the arithmetic against a case worked by hand.  Run:  python -m unittest -v"""
import json
import os
import tempfile
import unittest

import early_stop_value as ev

# 100 builds of 200 layers; 10 fail, the defect observable half-way (layer 100).
# The alarm catches 8 of the 10, 20 layers early (so they stop at layer 80), with 1 false alarm per 100 layers.
PLANT = dict(layers_per_build=200, kwh_per_layer=0.5, minutes_per_layer=1.0, defect_rate=0.10, defect_position=0.5,
             check_minutes=5.0, builds=100)
ALARM = dict(detection_rate=0.8, lead_time_layers=20, false_alarms_per_100_layers=1.0)


class ByHand(unittest.TestCase):
    def test_failing_builds_otherwise_run_to_the_end(self):
        r = ev.evaluate(**PLANT, **ALARM)
        # before: 100 builds x 200 layers = 20,000 layers
        # after:  90 x 200 + 8 x 80 + 2 x 200 = 19,040 layers  -> 960 saved  (= 8 x (200 - 80))
        self.assertAlmostEqual(r["layers_saved"], 960)
        self.assertAlmostEqual(r["false_alarms"], 190.4)           # 1% of 19,040 layers
        self.assertAlmostEqual(r["checks"], 198.4)                 # plus the 8 true alarms
        self.assertAlmostEqual(r["energy_kwh_before"], 10000)
        self.assertAlmostEqual(r["energy_kwh_after"], 9520)        # 19,040 x 0.5, no idle power
        self.assertAlmostEqual(r["energy_kwh_saved"], 480)
        self.assertAlmostEqual(r["machine_hours_before"], 20000 / 60)
        self.assertAlmostEqual(r["machine_hours_after"], (19040 + 198.4 * 5) / 60)
        self.assertAlmostEqual(r["machine_hours_saved"], (960 - 992) / 60)      # checking costs more time than is saved
        self.assertAlmostEqual(r["energy_per_good_build_before"], 10000 / 90)
        self.assertAlmostEqual(r["energy_per_good_build_after"], 9520 / 90)
        # break-even: (960 min saved - 8 checks x 5 min) / (19,040 layers x 5 min) x 100
        self.assertAlmostEqual(r["breakeven_false_alarms_per_100_layers"], 100 * 920 / (19040 * 5))

    def test_found_at_the_observable_layer(self):
        r = ev.evaluate(**PLANT, **ALARM, found_without_monitoring="observable")
        self.assertAlmostEqual(r["layers_saved"], 8 * (100 - 80))  # only the lead time is saved
        self.assertAlmostEqual(r["energy_kwh_before"], (90 * 200 + 10 * 100) * 0.5)

    def test_idle_power_during_checks_counts_as_energy(self):
        r = ev.evaluate(**PLANT, **ALARM, idle_kw=3.0)
        self.assertAlmostEqual(r["energy_kwh_after"], 9520 + 198.4 * 5 / 60 * 3.0)

    def test_an_alarm_that_never_fires_changes_nothing(self):
        r = ev.evaluate(**PLANT, detection_rate=0.0, lead_time_layers=0, false_alarms_per_100_layers=0.0)
        self.assertEqual(r["layers_saved"], 0)
        self.assertEqual(r["energy_kwh_saved"], 0)
        self.assertEqual(r["machine_hours_saved"], 0)

    def test_lead_time_cannot_stop_a_build_before_it_starts(self):
        r = ev.evaluate(**PLANT, detection_rate=1.0, lead_time_layers=500, false_alarms_per_100_layers=0.0)
        self.assertAlmostEqual(r["layers_saved"], 10 * 200)

    def test_fewer_false_alarms_is_never_worse(self):
        a = ev.evaluate(**PLANT, detection_rate=0.8, lead_time_layers=20, false_alarms_per_100_layers=2.0)
        b = ev.evaluate(**PLANT, detection_rate=0.8, lead_time_layers=20, false_alarms_per_100_layers=0.2)
        self.assertGreater(b["machine_hours_saved"], a["machine_hours_saved"])
        self.assertEqual(a["energy_kwh_saved"], b["energy_kwh_saved"])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            ev.evaluate(**{**PLANT, "defect_rate": 1.5}, **ALARM)
        with self.assertRaises(ValueError):
            ev.evaluate(**{**PLANT, "layers_per_build": 0}, **ALARM)

    def test_reads_a_tool_1_report(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "report.json")
            report = ({"heldout": {"indicator": {"detection_rate": 0.8, "false_alarms_per_100_layers": 1.0, "lead_time_layers_median": 20},
                                   "baseline": {"detection_rate": 0.5, "false_alarms_per_100_layers": 1.0, "lead_time_layers_median": None}}})
            with open(p, "w") as f:
                json.dump(report, f)
            self.assertEqual(ev.from_report(p, "indicator"), {"detection_rate": 0.8, "false_alarms_per_100_layers": 1.0, "lead_time_layers": 20})
            self.assertEqual(ev.from_report(p, "baseline")["lead_time_layers"], 0.0)


if __name__ == "__main__":
    unittest.main()
