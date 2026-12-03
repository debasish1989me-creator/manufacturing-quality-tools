"""Checks the formulas against limits and values that can be worked by hand.  Run:  python -m unittest -v"""
import math
import unittest

import thermal_estimate as t

K, RHO, C = 20.0, 8000.0, 500.0          # round illustrative numbers, not a property database
ALPHA = K / (RHO * C)


class Rosenthal(unittest.TestCase):
    def test_stationary_source_is_a_hemisphere(self):
        # v = 0:  T - T0 = q / (2 pi k R), so the melt isotherm is a hemisphere of radius q / (2 pi k dT)
        mp = t.melt_pool(q=100.0, v=0.0, k=K, rho=RHO, c=C, t0=300.0, t_melt=1700.0)
        radius = 100.0 / (2 * math.pi * K * 1400.0)
        for key, want in (("tail_m", radius), ("front_m", radius), ("depth_m", radius), ("width_m", 2 * radius)):
            self.assertAlmostEqual(mp[key] / want, 1.0, places=5)

    def test_tail_length_does_not_depend_on_speed(self):
        a = t.melt_pool(100.0, 0.1, K, RHO, C, 300.0, 1700.0)["tail_m"]
        b = t.melt_pool(100.0, 1.0, K, RHO, C, 300.0, 1700.0)["tail_m"]
        self.assertAlmostEqual(a, b)

    def test_boundary_is_at_the_melting_temperature(self):
        mp = t.melt_pool(200.0, 0.8, K, RHO, C, 300.0, 1700.0)
        self.assertAlmostEqual(t.temperature_rise(-mp["tail_m"], 0.0, 200.0, 0.8, K, ALPHA), 1400.0, places=3)
        self.assertAlmostEqual(t.temperature_rise(mp["front_m"], 0.0, 200.0, 0.8, K, ALPHA), 1400.0, places=3)

    def test_fast_source_approaches_the_known_width_limit(self):
        # at high speed the width tends to sqrt(8 q / (pi e rho c v dT))
        q, v, dT = 400.0, 3.0, 1400.0
        mp = t.melt_pool(q, v, K, RHO, C, 300.0, 1700.0)
        limit = math.sqrt(8 * q / (math.pi * math.e * RHO * C * v * dT))
        self.assertGreater(mp["peclet"], 5.0)
        self.assertAlmostEqual(mp["width_m"] / limit, 1.0, delta=0.05)

    def test_faster_travel_gives_a_narrower_pool_and_more_power_a_wider_one(self):
        w = lambda q, v: t.melt_pool(q, v, K, RHO, C, 300.0, 1700.0)["width_m"]
        self.assertLess(w(200.0, 1.0), w(200.0, 0.5))
        self.assertGreater(w(300.0, 0.5), w(200.0, 0.5))

    def test_cooling_rate_matches_the_derivative_of_the_solution(self):
        q, v, t0 = 200.0, 0.8, 300.0
        x = -2.0e-4                                              # a point on the centreline behind the source
        temp = t0 + t.temperature_rise(x, 0.0, q, v, K, ALPHA)
        dx = 1e-9                                                # the point moves back at speed v as time passes
        slope = (t.temperature_rise(x - dx, 0.0, q, v, K, ALPHA) - t.temperature_rise(x + dx, 0.0, q, v, K, ALPHA)) / (2 * dx)
        self.assertAlmostEqual(-v * slope / t.cooling_rate_thick(temp, q, v, K, t0), 1.0, places=4)

    def test_cooling_rate_by_hand(self):
        # 2 pi * 20 * 0.5 * (1000)^2 / 100 = 2 pi * 1e5
        self.assertAlmostEqual(t.cooling_rate_thick(1300.0, 100.0, 0.5, 20.0, 300.0), 2 * math.pi * 1e5)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            t.melt_pool(100.0, 0.5, K, RHO, C, 1700.0, 300.0)


class Welding(unittest.TestCase):
    def test_heat_input_by_hand(self):
        # 0.8 * 25 V * 200 A / 0.005 m/s = 800,000 J/m = 0.8 kJ/mm
        self.assertAlmostEqual(t.heat_input(25.0, 200.0, 0.005, 0.8), 800000.0)
        with self.assertRaises(ValueError):
            t.heat_input(25.0, 200.0, 0.0)

    def test_t85_thick_by_hand(self):
        # q' / (2 pi k) * (1/480 - 1/780), with q' = 800,000 J/m and k = 40
        want = 800000.0 / (2 * math.pi * 40.0) * (1 / 480.0 - 1 / 780.0)
        self.assertAlmostEqual(t.t85_thick(800000.0, 40.0, 20.0), want)

    def test_t85_equals_the_integral_of_the_cooling_rate(self):
        ql, k, rho, c, h, t0 = 800000.0, 40.0, 7800.0, 500.0, 0.008, 20.0
        v = 0.005; q = ql * v
        n, thick, thin = 20000, 0.0, 0.0
        for i in range(n):                                       # midpoint rule on dt = dT / (cooling rate)
            temp = 500.0 + (i + 0.5) * 300.0 / n
            thick += (300.0 / n) / t.cooling_rate_thick(temp, q, v, k, t0)
            thin += (300.0 / n) / t.cooling_rate_thin(temp, q, v, k, rho, c, h, t0)
        self.assertAlmostEqual(thick / t.t85_thick(ql, k, t0), 1.0, places=5)
        self.assertAlmostEqual(thin / t.t85_thin(ql, k, rho, c, h, t0), 1.0, places=5)

    def test_preheat_lengthens_cooling_time(self):
        self.assertGreater(t.t85_thick(800000.0, 40.0, 150.0), t.t85_thick(800000.0, 40.0, 20.0))

    def test_regime(self):
        self.assertEqual(t.regime(1.2), "thick")
        self.assertEqual(t.regime(0.4), "thin")
        self.assertEqual(t.regime(0.75), "intermediate")
        thin = t.weld(25.0, 200.0, 0.005, 0.8, 40.0, 7800.0, 500.0, 0.003, 20.0)
        thick = t.weld(25.0, 200.0, 0.005, 0.8, 40.0, 7800.0, 500.0, 0.050, 20.0)
        self.assertEqual((thin["regime"], thick["regime"]), ("thin", "thick"))
        self.assertEqual(thin["t85_s"], thin["t85_thin_s"])
        self.assertEqual(thick["t85_s"], thick["t85_thick_s"])


if __name__ == "__main__":
    unittest.main()
