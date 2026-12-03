#!/usr/bin/env python3
"""thermal_estimate - first-order thermal estimates for a moving heat source (laser track or weld pass).

Uses the classical point-source conduction solution of Rosenthal (1946) for a heat source moving at
constant speed over a thick body, and the cooling-rate relations derived from it for thick and thin plate.

  meltpool   melt-pool length, width and depth, and the cooling rate at a chosen temperature
  weld       heat input per unit length, cooling time from 800 to 500 degrees C (t8/5), and which
             plate regime (thick or thin) applies

These are estimates for comparing settings and for sanity-checking a monitoring signal. They are not a
substitute for measurement, simulation, or a qualified welding procedure. See README.md for the limits.

SI units throughout unless a prompt says otherwise. Standard library only; Python 3.9 or later.
Version 0.1.0. MIT License.
"""
from __future__ import annotations

import argparse
import math
import sys
from typing import Optional, Sequence

__version__ = "0.1.0"
TWO_PI = 2.0 * math.pi


# ----------------------------------------------------------------------------- Rosenthal thick-body solution
def temperature_rise(xi: float, r: float, q: float, v: float, k: float, alpha: float) -> float:
    """T - T0 at a point, in the frame moving with the source.

    xi     distance ahead of the source along the travel direction (negative = behind), m
    r      distance from the travel line, sqrt(y^2 + z^2), m
    q      heat absorbed by the part, W          v      travel speed, m/s
    k      thermal conductivity, W/(m K)         alpha  thermal diffusivity k/(rho c), m^2/s

        T - T0 = q / (2 pi k R) * exp(-v (R + xi) / (2 alpha)),   R = sqrt(xi^2 + r^2)
    """
    R = math.hypot(xi, r)
    if R == 0.0:
        return math.inf
    return q / (TWO_PI * k * R) * math.exp(-v * (R + xi) / (2.0 * alpha))


def _bisect(f, lo: float, hi: float, n: int = 200) -> float:
    """Root of a decreasing function with f(lo) > 0 > f(hi)."""
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def melt_pool(q: float, v: float, k: float, rho: float, c: float, t0: float, t_melt: float) -> dict:
    """Size of the region hotter than t_melt. Depth equals half the width for a surface point source."""
    if not (q > 0 and v >= 0 and k > 0 and rho > 0 and c > 0 and t_melt > t0):
        raise ValueError("need q, k, rho, c > 0, v >= 0 and t_melt > t0")
    alpha = k / (rho * c)
    dT = t_melt - t0
    tail = q / (TWO_PI * k * dT)                               # behind the source the exponential term is 1
    front = tail if v == 0 else _bisect(lambda x: temperature_rise(x, 0.0, q, v, k, alpha) - dT, 1e-15 * tail, tail)

    def half_width(xi: float) -> float:
        if temperature_rise(xi, 0.0, q, v, k, alpha) <= dT:
            return 0.0
        return _bisect(lambda r: temperature_rise(xi, r, q, v, k, alpha) - dT, 0.0, tail * 1.000001)

    # widest point lies between the tail and the front; golden-section search on a single-peaked function
    a, b = -tail, front
    g = (math.sqrt(5.0) - 1.0) / 2.0
    x1, x2 = b - g * (b - a), a + g * (b - a)
    f1, f2 = half_width(x1), half_width(x2)
    for _ in range(120):
        if f1 < f2:
            a, x1, f1 = x1, x2, f2
            x2 = a + g * (b - a); f2 = half_width(x2)
        else:
            b, x2, f2 = x2, x1, f1
            x1 = b - g * (b - a); f1 = half_width(x1)
    r_max = max(f1, f2)
    return {"length_m": tail + front, "tail_m": tail, "front_m": front, "width_m": 2.0 * r_max, "depth_m": r_max,
            "peclet": v * r_max / (2.0 * alpha), "diffusivity_m2_s": alpha}


# ----------------------------------------------------------------------------- cooling rates on the centreline
def cooling_rate_thick(t: float, q: float, v: float, k: float, t0: float) -> float:
    """K/s at temperature t behind the source, thick body (3-D heat flow):  2 pi k v (t - t0)^2 / q"""
    return TWO_PI * k * v * (t - t0) ** 2 / q


def cooling_rate_thin(t: float, q: float, v: float, k: float, rho: float, c: float, h: float, t0: float) -> float:
    """K/s at temperature t, thin plate of thickness h (2-D heat flow):  2 pi k rho c (v h / q)^2 (t - t0)^3"""
    return TWO_PI * k * rho * c * (v * h / q) ** 2 * (t - t0) ** 3


# ----------------------------------------------------------------------------- welding quantities
def heat_input(voltage: float, current: float, speed: float, efficiency: float = 1.0) -> float:
    """Net heat input per unit length, J/m:  efficiency x voltage x current / travel speed"""
    if speed <= 0:
        raise ValueError("travel speed must be greater than 0")
    return efficiency * voltage * current / speed


def t85_thick(q_len: float, k: float, t0: float) -> float:
    """Seconds to cool from 800 to 500 C, thick plate. q_len in J/m, t0 in C."""
    return q_len / (TWO_PI * k) * (1.0 / (500.0 - t0) - 1.0 / (800.0 - t0))


def t85_thin(q_len: float, k: float, rho: float, c: float, h: float, t0: float) -> float:
    """Seconds to cool from 800 to 500 C, thin plate of thickness h (m)."""
    return (q_len / h) ** 2 / (4.0 * math.pi * k * rho * c) * (1.0 / (500.0 - t0) ** 2 - 1.0 / (800.0 - t0) ** 2)


def relative_thickness(h: float, rho: float, c: float, t_c: float, t0: float, q_len: float) -> float:
    """Dimensionless plate thickness  h * sqrt(rho c (t_c - t0) / q_len)  used to choose the regime."""
    return h * math.sqrt(rho * c * (t_c - t0) / q_len)


def regime(tau: float) -> str:
    """Commonly used rule: thick-plate relation above about 0.9, thin-plate below about 0.6, neither in between."""
    if tau > 0.9:
        return "thick"
    if tau < 0.6:
        return "thin"
    return "intermediate"


def weld(voltage, current, speed, efficiency, k, rho, c, h, t0) -> dict:
    if t0 >= 500.0:
        raise ValueError("initial or preheat temperature must be below 500 C for a t8/5 estimate")
    ql = heat_input(voltage, current, speed, efficiency)
    tau = relative_thickness(h, rho, c, 550.0, t0, ql)
    thick, thin = t85_thick(ql, k, t0), t85_thin(ql, k, rho, c, h, t0)
    reg = regime(tau)
    return {"heat_input_J_per_m": ql, "heat_input_kJ_per_mm": ql / 1e6, "relative_thickness": tau, "regime": reg,
            "t85_thick_s": thick, "t85_thin_s": thin,
            "t85_s": thick if reg == "thick" else thin if reg == "thin" else None}


# ----------------------------------------------------------------------------- command line
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("meltpool", help="melt-pool size and cooling rate for a moving point source on a thick body")
    m.add_argument("--power", type=float, required=True, help="beam or arc power, W")
    m.add_argument("--absorptivity", type=float, default=1.0, help="fraction of the power absorbed by the part (0-1)")
    m.add_argument("--speed", type=float, required=True, help="travel speed, m/s")
    m.add_argument("--k", type=float, required=True, help="thermal conductivity, W/(m K)")
    m.add_argument("--rho", type=float, required=True, help="density, kg/m^3")
    m.add_argument("--cp", type=float, required=True, help="specific heat, J/(kg K)")
    m.add_argument("--t0", type=float, required=True, help="initial or preheat temperature")
    m.add_argument("--tmelt", type=float, required=True, help="melting temperature, same scale as --t0")
    m.add_argument("--rate-at", type=float, help="temperature at which to report the cooling rate (default: --tmelt)")
    w = sub.add_parser("weld", help="heat input and t8/5 cooling time for an arc weld pass")
    w.add_argument("--voltage", type=float, required=True, help="arc voltage, V")
    w.add_argument("--current", type=float, required=True, help="welding current, A")
    w.add_argument("--speed", type=float, required=True, help="travel speed, mm/s")
    w.add_argument("--efficiency", type=float, default=1.0, help="arc efficiency (0-1), process dependent")
    w.add_argument("--k", type=float, required=True, help="thermal conductivity, W/(m K)")
    w.add_argument("--rho", type=float, required=True, help="density, kg/m^3")
    w.add_argument("--cp", type=float, required=True, help="specific heat, J/(kg K)")
    w.add_argument("--thickness", type=float, required=True, help="plate thickness, mm")
    w.add_argument("--t0", type=float, default=20.0, help="initial or preheat temperature, C")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "meltpool":
            if not 0 < a.absorptivity <= 1:
                raise ValueError("--absorptivity must be between 0 and 1")
            q = a.power * a.absorptivity
            mp = melt_pool(q, a.speed, a.k, a.rho, a.cp, a.t0, a.tmelt)
            t = a.rate_at if a.rate_at is not None else a.tmelt
            print("MOVING POINT SOURCE ON A THICK BODY (Rosenthal conduction solution)")
            print(f"  Absorbed power ............ {q:.4g} W   at {a.speed:.4g} m/s   (line energy {q / a.speed if a.speed else float('inf'):.4g} J/m)")
            print(f"  Melt-pool length .......... {mp['length_m'] * 1e6:.1f} um   (behind the source {mp['tail_m'] * 1e6:.1f}, ahead {mp['front_m'] * 1e6:.1f})")
            print(f"  Melt-pool width ........... {mp['width_m'] * 1e6:.1f} um")
            print(f"  Melt-pool depth ........... {mp['depth_m'] * 1e6:.1f} um   (half the width, for a surface point source)")
            if a.speed > 0:
                print(f"  Cooling rate at {t:g} ...... {cooling_rate_thick(t, q, a.speed, a.k, a.t0):.3g} K/s on the centreline")
            print("  First-order estimate: constant properties, conduction only, no latent heat, no keyhole.")
        else:
            r = weld(a.voltage, a.current, a.speed / 1000.0, a.efficiency, a.k, a.rho, a.cp, a.thickness / 1000.0, a.t0)
            print("ARC WELD PASS")
            print(f"  Net heat input ............ {r['heat_input_kJ_per_mm']:.3f} kJ/mm")
            print(f"  Relative plate thickness .. {r['relative_thickness']:.2f}   -> {r['regime']} plate")
            print(f"  t8/5, thick-plate relation  {r['t85_thick_s']:.1f} s")
            print(f"  t8/5, thin-plate relation . {r['t85_thin_s']:.1f} s")
            if r["t85_s"] is None:
                print("  Neither relation is reliable at this thickness; the true value lies between the two.")
            else:
                print(f"  Estimate to use ........... {r['t85_s']:.1f} s")
            print("  Estimate only. It does not replace a qualified welding procedure or the code of construction.")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
