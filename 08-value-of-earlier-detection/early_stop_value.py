#!/usr/bin/env python3
"""early_stop_value - what an earlier alarm is worth, in energy and machine time.

An alarm that catches a failing build early saves the layers that would otherwise have been built on top
of the defect. An alarm that cries wolf costs the time spent checking. This tool does that arithmetic for a
plant's own numbers, so the question "is this monitoring method worth having here?" has an answer in
kilowatt-hours and machine-hours instead of in model accuracy.

It takes three things about the alarm (detection rate, false alarms per 100 layers, lead time), which Tool 1
measures, and a few things about the plant (layers per build, energy and time per layer, how often builds
fail). It can read the alarm's numbers straight from a Tool 1 report.

It is a planning calculation with stated assumptions, not a measurement and not a promise of savings.

Standard library only; Python 3.9 or later. Version 0.1.0. MIT License.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

__version__ = "0.1.0"


def evaluate(layers_per_build: float, kwh_per_layer: float, minutes_per_layer: float, defect_rate: float,
             defect_position: float, detection_rate: float, lead_time_layers: float, false_alarms_per_100_layers: float,
             check_minutes: float, builds: float = 100.0, found_without_monitoring: str = "end", idle_kw: float = 0.0) -> dict:
    """All quantities are totals for `builds` builds.

    defect_position            where in the build the defect becomes observable, as a fraction (0-1)
    found_without_monitoring   "end": a failing build runs to the end before the defect is found
                               "observable": someone notices and stops it at the layer it becomes observable
    idle_kw                    power the machine draws while paused for a check
    """
    for name, v in (("defect_rate", defect_rate), ("defect_position", defect_position), ("detection_rate", detection_rate)):
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"{name} must be between 0 and 1")
    if min(layers_per_build, kwh_per_layer, minutes_per_layer, builds) <= 0 or min(lead_time_layers, false_alarms_per_100_layers, check_minutes, idle_kw) < 0:
        raise ValueError("sizes must be greater than 0 and rates, times and powers must not be negative")
    if found_without_monitoring not in ("end", "observable"):
        raise ValueError("found_without_monitoring must be 'end' or 'observable'")
    n = layers_per_build
    defective = builds * defect_rate
    good = builds - defective
    observable_layer = defect_position * n
    without = n if found_without_monitoring == "end" else observable_layer        # layers a failing build runs with no alarm
    stopped_at = max(0.0, observable_layer - lead_time_layers)                     # layers it runs when the alarm catches it
    caught = defective * detection_rate
    missed = defective - caught

    layers_before = good * n + defective * without
    layers_after = good * n + caught * stopped_at + missed * without
    layers_saved = layers_before - layers_after                                    # = caught * (without - stopped_at)
    false_alarms = false_alarms_per_100_layers / 100.0 * layers_after
    checks = false_alarms + caught                                                 # every alarm is checked once
    check_min = checks * check_minutes
    check_kwh = check_min / 60.0 * idle_kw
    kwh_before = layers_before * kwh_per_layer
    kwh_after = layers_after * kwh_per_layer + check_kwh
    min_before = layers_before * minutes_per_layer
    min_after = layers_after * minutes_per_layer + check_min
    # false-alarm rate at which the time saved is exactly used up by checking (None if it never is)
    spare_min = layers_saved * minutes_per_layer - caught * check_minutes
    breakeven = (100.0 * spare_min / (layers_after * check_minutes)) if (check_minutes > 0 and layers_after > 0) else None
    return {
        "builds": builds, "good_builds": good, "failing_builds": defective, "failing_builds_caught": caught,
        "layers_saved": layers_saved, "false_alarms": false_alarms, "checks": checks,
        "energy_kwh_before": kwh_before, "energy_kwh_after": kwh_after, "energy_kwh_saved": kwh_before - kwh_after,
        "machine_hours_before": min_before / 60.0, "machine_hours_after": min_after / 60.0,
        "machine_hours_saved": (min_before - min_after) / 60.0,
        "energy_per_good_build_before": (kwh_before / good) if good else None,
        "energy_per_good_build_after": (kwh_after / good) if good else None,
        "breakeven_false_alarms_per_100_layers": breakeven,
    }


def from_report(path: str, which: str) -> dict:
    """Detection rate, false alarms per 100 layers and median lead time of one alarm from a Tool 1 JSON report."""
    with open(path, encoding="utf-8") as f:
        rep = json.load(f)
    h = rep["heldout"][which]
    if h["detection_rate"] is None or h["false_alarms_per_100_layers"] is None:
        raise ValueError(f"the report has no detection or false-alarm figure for the {which}")
    return {"detection_rate": h["detection_rate"], "false_alarms_per_100_layers": h["false_alarms_per_100_layers"],
            "lead_time_layers": h["lead_time_layers_median"] or 0.0}


def text(res: dict, label: str) -> str:
    g = res["good_builds"]
    L = [f"{label}",
         f"  Per {res['builds']:g} builds: {res['failing_builds']:g} fail, {res['failing_builds_caught']:.1f} caught early; "
         f"{res['false_alarms']:.1f} false alarms; {res['checks']:.1f} checks in all",
         f"  {'':<28}{'Without':>12}{'With alarm':>12}{'Saved':>12}",
         f"  {'Energy (kWh)':<28}{res['energy_kwh_before']:>12,.0f}{res['energy_kwh_after']:>12,.0f}{res['energy_kwh_saved']:>12,.0f}",
         f"  {'Machine time (hours)':<28}{res['machine_hours_before']:>12,.1f}{res['machine_hours_after']:>12,.1f}{res['machine_hours_saved']:>12,.1f}"]
    if g:
        L.append(f"  {'Energy per good build (kWh)':<28}{res['energy_per_good_build_before']:>12,.1f}{res['energy_per_good_build_after']:>12,.1f}"
                 f"{res['energy_per_good_build_before'] - res['energy_per_good_build_after']:>12,.1f}")
    b = res["breakeven_false_alarms_per_100_layers"]
    if b is not None:
        L.append(f"  Checking uses up all the time saved at {b:.2f} false alarms per 100 layers." if b > 0
                 else "  Even with no false alarms, checking costs more time than stopping early saves.")
    if res["machine_hours_saved"] < 0:
        L.append("  With these numbers the alarm costs more machine time than it saves.")
    return "\n".join(L)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--layers-per-build", type=float, required=True)
    ap.add_argument("--kwh-per-layer", type=float, required=True, help="energy used per layer, kWh")
    ap.add_argument("--minutes-per-layer", type=float, required=True)
    ap.add_argument("--defect-rate", type=float, required=True, help="fraction of builds that fail (0-1)")
    ap.add_argument("--defect-position", type=float, default=0.5, help="where in the build the defect becomes observable (0-1)")
    ap.add_argument("--check-minutes", type=float, required=True, help="pause needed to check one alarm")
    ap.add_argument("--idle-kw", type=float, default=0.0, help="power drawn while paused for a check")
    ap.add_argument("--builds", type=float, default=100.0)
    ap.add_argument("--found-without-monitoring", choices=("end", "observable"), default="end")
    ap.add_argument("--report", help="Tool 1 JSON report: compares the indicator with the baseline alarm")
    ap.add_argument("--detection-rate", type=float)
    ap.add_argument("--false-alarms-per-100-layers", type=float)
    ap.add_argument("--lead-time-layers", type=float)
    a = ap.parse_args(argv)
    plant = dict(layers_per_build=a.layers_per_build, kwh_per_layer=a.kwh_per_layer, minutes_per_layer=a.minutes_per_layer,
                 defect_rate=a.defect_rate, defect_position=a.defect_position, check_minutes=a.check_minutes, builds=a.builds,
                 found_without_monitoring=a.found_without_monitoring, idle_kw=a.idle_kw)
    try:
        print("VALUE OF EARLIER DETECTION  (planning calculation, not a measurement)")
        print(f"  Assumes: a failing build is otherwise found at {'the end of the build' if a.found_without_monitoring == 'end' else 'the layer the defect becomes observable'}; "
              f"every alarm is checked once ({a.check_minutes:g} min); a confirmed alarm stops the build; a false alarm does not.\n")
        if a.report:
            for which in ("indicator", "baseline"):
                alarm = from_report(a.report, which)
                print(text(evaluate(**plant, **alarm), f"{which.capitalize()}: detection {alarm['detection_rate']:.2f}, "
                           f"{alarm['false_alarms_per_100_layers']:.2f} false alarms per 100 layers, lead {alarm['lead_time_layers']:g} layers") + "\n")
        else:
            if None in (a.detection_rate, a.false_alarms_per_100_layers, a.lead_time_layers):
                ap.error("give --report, or all of --detection-rate, --false-alarms-per-100-layers and --lead-time-layers")
            print(text(evaluate(**plant, detection_rate=a.detection_rate, false_alarms_per_100_layers=a.false_alarms_per_100_layers,
                                lead_time_layers=a.lead_time_layers), "Alarm as entered"))
    except (ValueError, OSError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
