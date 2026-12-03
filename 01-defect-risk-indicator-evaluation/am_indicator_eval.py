#!/usr/bin/env python3
"""am_indicator_eval - score a layer-wise defect-risk indicator against a fixed-threshold baseline.

The tool answers four questions about a monitoring signal for layer-by-layer
(additive) manufacturing, using measures that are fixed before the data are seen:

  1. Detection rate       - of the builds that turned out defective, how many were flagged in time?
  2. False alarms         - how many alarms per 100 layers evaluated were raised without cause?
  3. Lead time            - how many layers of warning did a correct alarm give?
  4. Calibration          - when the indicator says "30% risk", is it right about 30% of the time?

Thresholds are set on development builds only and the results are reported on
held-out builds only. Standard library only; Python 3.9 or later.

Version 0.1.0. MIT License. See README.md for the definitions and limits.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import statistics
import sys
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

__version__ = "0.1.0"

DEV, HELD = "development", "heldout"


# ----------------------------------------------------------------------------- data
@dataclass
class Build:
    build_id: str
    split: str
    defect_layer: Optional[int]                 # layer at which the defect is observable by conventional inspection
    layers: List[Tuple[int, float, float]] = field(default_factory=list)   # (layer, indicator_score, baseline_value)

    @property
    def defective(self) -> bool:
        return self.defect_layer is not None

    def evaluated(self) -> List[Tuple[int, float, float]]:
        """Layers that count. Once a defect is observable, later layers are not evaluated."""
        if self.defect_layer is None:
            return self.layers
        return [r for r in self.layers if r[0] <= self.defect_layer]


def load(builds_csv: str, layers_csv: str) -> Dict[str, Build]:
    builds: Dict[str, Build] = {}
    with open(builds_csv, newline="", encoding="utf-8-sig") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            bid = row["build_id"].strip()
            split = row["split"].strip().lower()
            if split not in (DEV, HELD):
                raise ValueError(f"{builds_csv} line {i}: split must be '{DEV}' or '{HELD}', got '{row['split']}'")
            if bid in builds:
                raise ValueError(f"{builds_csv} line {i}: duplicate build_id '{bid}'")
            raw = (row.get("defect_observable_layer") or "").strip()
            builds[bid] = Build(bid, split, int(raw) if raw else None)
    with open(layers_csv, newline="", encoding="utf-8-sig") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            bid = row["build_id"].strip()
            if bid not in builds:
                raise ValueError(f"{layers_csv} line {i}: build_id '{bid}' is not listed in {builds_csv}")
            builds[bid].layers.append((int(row["layer"]), float(row["indicator_score"]), float(row["baseline_value"])))
    for b in builds.values():
        if not b.layers:
            raise ValueError(f"build '{b.build_id}' has no layers in {layers_csv}")
        b.layers.sort()
        if b.defective and not any(r[0] == b.defect_layer for r in b.layers):
            raise ValueError(f"build '{b.build_id}': defect_observable_layer {b.defect_layer} is not among its layers")
    return builds


# ----------------------------------------------------------------------------- definitions
def is_positive(layer: int, defect_layer: Optional[int], horizon: int) -> bool:
    """A layer is 'positive' when a defect becomes observable within the next `horizon` layers."""
    return defect_layer is not None and defect_layer - horizon <= layer <= defect_layer


def evaluate(builds: Sequence[Build], alarm: Callable[[Tuple[int, float, float]], bool], horizon: int) -> dict:
    """Detection rate, false alarms per 100 layers evaluated, and lead time for one alarm rule."""
    n_def = n_det = n_layers = n_false = 0
    leads: List[int] = []
    for b in builds:
        first_true = None
        for row in b.evaluated():
            n_layers += 1
            if alarm(row):
                if is_positive(row[0], b.defect_layer, horizon):
                    if first_true is None:
                        first_true = row[0]
                else:
                    n_false += 1
        if b.defective:
            n_def += 1
            if first_true is not None:
                n_det += 1
                leads.append(b.defect_layer - first_true)
    return {
        "builds": len(builds),
        "defective_builds": n_def,
        "detected_builds": n_det,
        "detection_rate": (n_det / n_def) if n_def else None,
        "layers_evaluated": n_layers,
        "false_alarm_layers": n_false,
        "false_alarms_per_100_layers": (100.0 * n_false / n_layers) if n_layers else None,
        "lead_time_layers_median": statistics.median(leads) if leads else None,
        "lead_time_layers_min": min(leads) if leads else None,
        "lead_time_layers_max": max(leads) if leads else None,
    }


def threshold_for_budget(builds: Sequence[Build], column: int, horizon: int, budget_per_100: float) -> float:
    """Lowest threshold whose false alarms per 100 layers evaluated, on these builds, do not exceed the budget.

    Only layers that are not 'positive' can produce a false alarm. The rule is: alarm when value >= threshold.
    """
    negatives: List[float] = []
    n_layers = 0
    for b in builds:
        for row in b.evaluated():
            n_layers += 1
            if not is_positive(row[0], b.defect_layer, horizon):
                negatives.append(row[column])
    if not negatives:
        raise ValueError("no development layers available to set a threshold")
    allowed = int(math.floor(budget_per_100 * n_layers / 100.0 + 1e-12))
    negatives.sort(reverse=True)
    if allowed >= len(negatives):
        return negatives[-1]
    # strictly above the (allowed+1)-th largest value, so ties cannot exceed the budget
    return math.nextafter(negatives[allowed], math.inf)


def calibration(builds: Sequence[Build], horizon: int, bins: int = 10) -> Optional[dict]:
    """Brier score, expected calibration error and a reliability table for the indicator score.

    Meaningful only when indicator_score is a probability in [0, 1]. Returns None otherwise.
    """
    pairs = [(row[1], 1.0 if is_positive(row[0], b.defect_layer, horizon) else 0.0) for b in builds for row in b.evaluated()]
    if not pairs or any(p < 0.0 or p > 1.0 for p, _ in pairs):
        return None
    n = len(pairs)
    brier = sum((p - y) ** 2 for p, y in pairs) / n
    base = sum(y for _, y in pairs) / n
    table, ece = [], 0.0
    for k in range(bins):
        lo, hi = k / bins, (k + 1) / bins
        cell = [(p, y) for p, y in pairs if (lo <= p < hi) or (k == bins - 1 and p == 1.0)]
        if not cell:
            table.append({"bin": f"{lo:.1f}-{hi:.1f}", "layers": 0, "mean_score": None, "observed_rate": None})
            continue
        mp = sum(p for p, _ in cell) / len(cell)
        my = sum(y for _, y in cell) / len(cell)
        ece += len(cell) / n * abs(mp - my)
        table.append({"bin": f"{lo:.1f}-{hi:.1f}", "layers": len(cell), "mean_score": mp, "observed_rate": my})
    return {
        "layers": n,
        "positive_layer_rate": base,
        "brier_score": brier,
        "brier_score_of_constant_base_rate": base * (1 - base),
        "expected_calibration_error": ece,
        "reliability_table": table,
    }


def bootstrap(builds: Sequence[Build], rules: Dict[str, Callable], horizon: int, n: int, seed: int) -> dict:
    """Percentile 95% intervals from resampling whole builds (layers within a build are not independent)."""
    rng = random.Random(seed)
    keys = ("detection_rate", "false_alarms_per_100_layers", "lead_time_layers_median")
    draws: Dict[str, Dict[str, List[float]]] = {name: {k: [] for k in keys} for name in list(rules) + ["difference"]}
    names = list(rules)
    for _ in range(n):
        sample = [builds[rng.randrange(len(builds))] for _ in builds]
        res = {name: evaluate(sample, rule, horizon) for name, rule in rules.items()}
        for name in names:
            for k in keys:
                if res[name][k] is not None:
                    draws[name][k].append(res[name][k])
        if len(names) == 2:
            for k in keys:
                a, b = res[names[0]][k], res[names[1]][k]
                if a is not None and b is not None:
                    draws["difference"][k].append(a - b)

    def interval(v: List[float]):
        if len(v) < max(20, n // 10):
            return None                                   # too few usable resamples to state an interval
        v = sorted(v)
        return [v[int(0.025 * (len(v) - 1))], v[int(math.ceil(0.975 * (len(v) - 1)))]]

    return {name: {k: interval(v) for k, v in d.items()} for name, d in draws.items()}


# ----------------------------------------------------------------------------- study
def run_study(builds: Dict[str, Build], horizon: int, budget: Optional[float], indicator_threshold: Optional[float],
              baseline_threshold: Optional[float], baseline_direction: str = "high", n_boot: int = 2000, seed: int = 12345) -> dict:
    sign = 1.0 if baseline_direction == "high" else -1.0
    work = [Build(b.build_id, b.split, b.defect_layer, [(l, s, sign * v) for l, s, v in b.layers]) for b in builds.values()]
    dev = [b for b in work if b.split == DEV]
    held = [b for b in work if b.split == HELD]
    if not held:
        raise ValueError("no held-out builds: nothing to report")
    given = {"indicator": indicator_threshold is not None, "baseline": baseline_threshold is not None}
    if not all(given.values()):
        if budget is None:
            raise ValueError("give either both thresholds, or a false-alarm budget to set them on the development builds")
        if not dev:
            raise ValueError("thresholds must be set on development builds, and there are none")
        if indicator_threshold is None:
            indicator_threshold = threshold_for_budget(dev, 1, horizon, budget)
        if baseline_threshold is None:
            baseline_threshold = sign * threshold_for_budget(dev, 2, horizon, budget)
    from_budget = f"set on {len(dev)} development builds at a budget of {budget:g} false alarms per 100 layers" if budget is not None else ""
    source = "; ".join(f"{name}: {'given in advance' if g else from_budget}" for name, g in given.items())
    t_ind, t_base = indicator_threshold, sign * baseline_threshold
    rules = {"indicator": lambda r: r[1] >= t_ind, "baseline": lambda r: r[2] >= t_base}
    out = {
        "tool": f"am_indicator_eval {__version__}",
        "protocol": {
            "horizon_layers": horizon,
            "alarm_rule_indicator": f"indicator_score >= {indicator_threshold:.6g}",
            "alarm_rule_baseline": f"baseline_value {'>=' if sign > 0 else '<='} {baseline_threshold:.6g}",
            "thresholds": source,
            "reported_on": f"{len(held)} held-out builds",
            "bootstrap_resamples": n_boot,
            "bootstrap_seed": seed,
        },
        "heldout": {name: evaluate(held, rule, horizon) for name, rule in rules.items()},
        "calibration_indicator_heldout": calibration(held, horizon),
        "intervals_95": bootstrap(held, rules, horizon, n_boot, seed) if n_boot else None,
    }
    if dev:
        out["development"] = {name: evaluate(dev, rule, horizon) for name, rule in rules.items()}
    return out


def fmt(x, digits=2) -> str:
    if x is None:
        return "n/a"
    return f"{x:.{digits}f}" if isinstance(x, float) else str(x)


def text_report(res: dict) -> str:
    p, h, ci = res["protocol"], res["heldout"], res.get("intervals_95") or {}
    L = [f"DEFECT-RISK INDICATOR EVALUATION   ({res['tool']})", "",
         "Protocol (fixed before the held-out builds were scored)",
         f"  Horizon ............. a layer is positive if the defect becomes observable within the next {p['horizon_layers']} layers",
         f"  Indicator alarm ..... {p['alarm_rule_indicator']}",
         f"  Baseline alarm ...... {p['alarm_rule_baseline']}",
         f"  Thresholds .......... {p['thresholds']}",
         f"  Reported on ......... {p['reported_on']}", ""]
    i, b = h["indicator"], h["baseline"]
    L += [f"Held-out builds: {i['builds']}  |  defective: {i['defective_builds']}  |  layers evaluated: {i['layers_evaluated']}", ""]

    def interval(name, key, digits):
        v = (ci.get(name) or {}).get(key)
        return f"[{v[0]:.{digits}f}, {v[1]:.{digits}f}]" if v else "n/a"

    rows = [("Detection rate", "detection_rate", 3), ("False alarms per 100 layers", "false_alarms_per_100_layers", 2),
            ("Median lead time (layers)", "lead_time_layers_median", 1)]
    L.append(f"  {'Measure':<30}{'Indicator':>12}{'95% interval':>20}{'Baseline':>12}{'95% interval':>20}{'Difference (95%)':>22}")
    for label, key, d in rows:
        iv, bv = i[key], b[key]
        iv = float(iv) if iv is not None else None
        bv = float(bv) if bv is not None else None
        L.append(f"  {label:<30}{fmt(iv, d):>12}{interval('indicator', key, d):>20}{fmt(bv, d):>12}{interval('baseline', key, d):>20}{interval('difference', key, d):>22}")
    L += ["", f"  Detected builds: indicator {i['detected_builds']} of {i['defective_builds']}, baseline {b['detected_builds']} of {b['defective_builds']}",
          f"  Lead time range (layers): indicator {fmt(i['lead_time_layers_min'])}-{fmt(i['lead_time_layers_max'])}, baseline {fmt(b['lead_time_layers_min'])}-{fmt(b['lead_time_layers_max'])}",
          "  Difference = indicator minus baseline. An interval that contains 0 does not show a difference.", ""]
    c = res["calibration_indicator_heldout"]
    if c is None:
        L.append("Calibration: not computed (indicator_score is not a probability between 0 and 1).")
    else:
        L += ["Calibration of the indicator on held-out layers",
              f"  Brier score {c['brier_score']:.4f}  (a constant forecast of the base rate {c['positive_layer_rate']:.3f} scores {c['brier_score_of_constant_base_rate']:.4f}; lower is better)",
              f"  Expected calibration error {c['expected_calibration_error']:.4f}",
              f"  {'Score bin':<12}{'Layers':>8}{'Mean score':>12}{'Observed rate':>15}"]
        for r in c["reliability_table"]:
            if r["layers"]:
                L.append(f"  {r['bin']:<12}{r['layers']:>8}{r['mean_score']:>12.3f}{r['observed_rate']:>15.3f}")
    L += ["", "This report states measured values only. It does not show that any plant has adopted the indicator,",
          "and results on one data set do not transfer to another machine, material or process without re-testing."]
    return "\n".join(L)


# ----------------------------------------------------------------------------- synthetic example
def make_example(out_dir: str, seed: int = 7, n_builds: int = 40) -> None:
    """Writes SYNTHETIC data so the tool can be tried. The numbers describe no real machine or build."""
    rng = random.Random(seed)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "builds.csv"), "w", newline="", encoding="utf-8") as fb, \
         open(os.path.join(out_dir, "layers.csv"), "w", newline="", encoding="utf-8") as fl:
        wb, wl = csv.writer(fb), csv.writer(fl)
        wb.writerow(["build_id", "split", "defect_observable_layer"])
        wl.writerow(["build_id", "layer", "indicator_score", "baseline_value"])
        for k in range(n_builds):
            bid = f"SYN-{k + 1:03d}"
            n = rng.randint(150, 300)
            defect = rng.randint(60, n - 10) if rng.random() < 0.4 else None
            wb.writerow([bid, DEV if k < n_builds // 2 else HELD, defect if defect else ""])
            drift = 0.0
            for layer in range(1, n + 1):
                onset = 0.0
                if defect and layer > defect - 25:
                    onset = min(1.0, (layer - (defect - 25)) / 25.0)          # trouble builds up over 25 layers
                drift = 0.8 * drift + 0.2 * (onset * 3.0 + rng.gauss(0, 0.6))  # smoothed signal
                score = 1.0 / (1.0 + math.exp(-(drift * 2.2 - 3.2)))
                raw = 100.0 + onset * 6.0 + rng.gauss(0, 4.0)                  # noisy single-layer reading
                wl.writerow([bid, layer, f"{score:.4f}", f"{raw:.2f}"])
    with open(os.path.join(out_dir, "SYNTHETIC_DATA_README.txt"), "w", encoding="utf-8") as f:
        f.write("These files were generated by `am_indicator_eval.py make-example` with a random-number generator.\n"
                "They are synthetic and exist only to show the file layout and let the tool be run.\n"
                "They are not measurements, and results computed from them say nothing about any real indicator.\n")


# ----------------------------------------------------------------------------- command line
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ev = sub.add_parser("evaluate", help="score an indicator and a baseline on held-out builds")
    ev.add_argument("--builds", required=True, help="CSV: build_id, split, defect_observable_layer")
    ev.add_argument("--layers", required=True, help="CSV: build_id, layer, indicator_score, baseline_value")
    ev.add_argument("--horizon", type=int, required=True, help="layers of warning the indicator is meant to give")
    ev.add_argument("--fa-budget", type=float, help="false alarms per 100 layers allowed when setting thresholds on development builds")
    ev.add_argument("--indicator-threshold", type=float)
    ev.add_argument("--baseline-threshold", type=float)
    ev.add_argument("--baseline-direction", choices=("high", "low"), default="high", help="does a high or a low baseline value mean trouble?")
    ev.add_argument("--bootstrap", type=int, default=2000)
    ev.add_argument("--seed", type=int, default=12345)
    ev.add_argument("--json", help="also write the full result to this file")
    ex = sub.add_parser("make-example", help="write synthetic example data")
    ex.add_argument("--out", default="example")
    ex.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(argv)
    if a.cmd == "make-example":
        make_example(a.out, a.seed)
        print(f"synthetic example written to {a.out}")
        return 0
    if a.horizon < 0:
        ap.error("--horizon must be 0 or more")
    try:
        res = run_study(load(a.builds, a.layers), a.horizon, a.fa_budget, a.indicator_threshold, a.baseline_threshold,
                        a.baseline_direction, a.bootstrap, a.seed)
    except (ValueError, KeyError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(text_report(res))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
