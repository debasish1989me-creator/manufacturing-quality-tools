#!/usr/bin/env python3
"""baseline_alarm - a reproducible fixed-threshold alarm for a per-layer process reading.

A new monitoring method should be compared with the simple alarm a plant could set up today:
"raise an alarm when this reading goes beyond a fixed limit". This tool makes that simple
alarm precise and repeatable, in two steps:

  fit     Learns the limit from in-control layers of the development builds only, and writes it,
          with every choice that went into it, to a small specification file.
  apply   Applies that frozen specification to any builds, without re-learning anything.

The output of `apply` is ready for Tool 1 (am_indicator_eval.py), which scores the alarm.

Standard library only; Python 3.9 or later. Version 0.1.0. MIT License.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import statistics
import sys
from typing import Dict, List, Optional, Sequence, Tuple

__version__ = "0.1.0"
MAD_TO_SIGMA = 1.4826          # scales the median absolute deviation to a standard deviation for normal data
DEV = "development"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ----------------------------------------------------------------------------- reading the files
def read_builds(path: str) -> Dict[str, Tuple[str, Optional[int]]]:
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            raw = (row.get("defect_observable_layer") or "").strip()
            out[row["build_id"].strip()] = (row["split"].strip().lower(), int(raw) if raw else None)
    return out


def read_layers(path: str, column: str) -> Tuple[List[str], List[Dict[str, str]]]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        for need in ("build_id", "layer", column):
            if need not in fields:
                raise ValueError(f"{path} has no column '{need}'")
        return fields, list(reader)


# ----------------------------------------------------------------------------- the signal
def ewma(values: Sequence[float], lam: float) -> List[float]:
    """Exponentially weighted moving average, restarted at each build's first reading.

    z[0] = x[0];  z[t] = lam * x[t] + (1 - lam) * z[t-1].  lam = 1 gives the raw reading back.
    """
    out: List[float] = []
    for x in values:
        out.append(x if not out else lam * x + (1.0 - lam) * out[-1])
    return out


def signal_by_build(rows: Sequence[Dict[str, str]], column: str, lam: float) -> List[float]:
    """The alarm signal for every row, in the order of `rows`. Layers are smoothed in layer order within each build."""
    index: Dict[str, List[Tuple[int, int]]] = {}
    for i, r in enumerate(rows):
        index.setdefault(r["build_id"].strip(), []).append((int(r["layer"]), i))
    out = [0.0] * len(rows)
    for order in index.values():
        order.sort()
        for (_, i), z in zip(order, ewma([float(rows[i][column]) for _, i in order], lam)):
            out[i] = z
    return out


# ----------------------------------------------------------------------------- the limit
def nearest_rank_percentile(values: Sequence[float], p: float) -> float:
    """Smallest value that at least p percent of the values do not exceed (nearest-rank definition)."""
    v = sorted(values)
    k = max(1, math.ceil(p / 100.0 * len(v)))
    return v[k - 1]


def limit(reference: Sequence[float], rule: str, k: float, percentile: float, robust: bool, direction: str) -> dict:
    """Centre, spread and the fixed limit. direction 'high': alarm when signal >= limit; 'low': when signal <= limit."""
    if len(reference) < 2:
        raise ValueError("fewer than two in-control development layers: no limit can be set")
    if robust:
        centre = statistics.median(reference)
        spread = MAD_TO_SIGMA * statistics.median([abs(x - centre) for x in reference])
    else:
        centre = statistics.fmean(reference)
        spread = statistics.stdev(reference)
    if rule == "sigma":
        value = centre + k * spread if direction == "high" else centre - k * spread
    elif rule == "percentile":
        value = nearest_rank_percentile(reference, percentile) if direction == "high" else nearest_rank_percentile(reference, 100.0 - percentile)
    else:
        raise ValueError("rule must be 'sigma' or 'percentile'")
    return {"centre": centre, "spread": spread, "limit": value}


def alarm(z: float, lim: float, direction: str) -> bool:
    return z >= lim if direction == "high" else z <= lim


# ----------------------------------------------------------------------------- fit and apply
def fit(layers_csv: str, builds_csv: str, column: str, horizon: int, rule: str = "sigma", k: float = 3.0, percentile: float = 99.0,
        robust: bool = False, lam: float = 1.0, direction: str = "high", today: Optional[str] = None) -> dict:
    if not 0.0 < lam <= 1.0:
        raise ValueError("--ewma must be greater than 0 and at most 1")
    builds = read_builds(builds_csv)
    _, rows = read_layers(layers_csv, column)
    z = signal_by_build(rows, column, lam)
    reference, used = [], set()
    for r, zi in zip(rows, z):
        bid = r["build_id"].strip()
        if bid not in builds:
            raise ValueError(f"build '{bid}' in {layers_csv} is not listed in {builds_csv}")
        split, defect = builds[bid]
        if split != DEV:
            continue                                   # held-out builds never influence the limit
        layer = int(r["layer"])
        if defect is not None and layer >= defect - horizon:
            continue                                   # layers in or after the warning window are not in-control
        reference.append(zi)
        used.add(bid)
    lim = limit(reference, rule, k, percentile, robust, direction)
    hits = sum(1 for x in reference if alarm(x, lim["limit"], direction))
    return {
        "tool": f"baseline_alarm {__version__}",
        "created": today or dt.date.today().isoformat(),
        "reading_column": column,
        "signal": "raw reading" if lam == 1.0 else f"EWMA of the reading, lambda {lam:g}, restarted each build",
        "ewma_lambda": lam,
        "rule": (f"centre {'+' if direction == 'high' else '-'} {k:g} x spread" if rule == "sigma"
                 else f"{percentile:g}th percentile of in-control layers" if direction == "high"
                 else f"{100 - percentile:g}th percentile of in-control layers"),
        "centre_and_spread": "median and 1.4826 x MAD" if robust else "mean and sample standard deviation",
        "direction": direction,
        "alarm_when": f"signal {'>=' if direction == 'high' else '<='} limit",
        "centre": lim["centre"], "spread": lim["spread"], "limit": lim["limit"],
        "horizon_layers": horizon,
        "reference": {"development_builds": len(used), "in_control_layers": len(reference),
                      "alarms_on_reference_per_100_layers": 100.0 * hits / len(reference)},
        "inputs": {"layers_file_sha256": sha256(layers_csv), "builds_file_sha256": sha256(builds_csv)},
    }


def apply(spec: dict, layers_csv: str, out_csv: str, out_column: str = "baseline_value") -> dict:
    column, lam, lim, direction = spec["reading_column"], spec["ewma_lambda"], spec["limit"], spec["direction"]
    fields, rows = read_layers(layers_csv, column)
    for name in (out_column, "baseline_alarm"):
        if name in fields and name != column:
            raise ValueError(f"{layers_csv} already has a column '{name}'; choose another --out-column or remove it")
    z = signal_by_build(rows, column, lam)
    out_fields = fields + [c for c in (out_column, "baseline_alarm") if c not in fields]
    n_alarm = 0
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=out_fields)
        w.writeheader()
        for r, zi in zip(rows, z):
            a = alarm(zi, lim, direction)
            n_alarm += a
            r[out_column] = f"{zi:.6g}"
            r["baseline_alarm"] = "1" if a else "0"
            w.writerow(r)
    return {"layers": len(rows), "alarm_layers": n_alarm, "builds": len({r['build_id'].strip() for r in rows})}


# ----------------------------------------------------------------------------- command line
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit", help="learn the fixed limit from in-control layers of development builds")
    f.add_argument("--layers", required=True, help="CSV with build_id, layer and the reading column")
    f.add_argument("--builds", required=True, help="CSV: build_id, split, defect_observable_layer")
    f.add_argument("--column", required=True, help="name of the reading column")
    f.add_argument("--horizon", type=int, required=True, help="layers before a defect that are not treated as in-control")
    f.add_argument("--rule", choices=("sigma", "percentile"), default="sigma")
    f.add_argument("--k", type=float, default=3.0, help="for --rule sigma: limit = centre + k x spread")
    f.add_argument("--percentile", type=float, default=99.0, help="for --rule percentile")
    f.add_argument("--robust", action="store_true", help="use median and MAD instead of mean and standard deviation")
    f.add_argument("--ewma", type=float, default=1.0, help="smoothing weight lambda, 0 < lambda <= 1 (1 = no smoothing)")
    f.add_argument("--direction", choices=("high", "low"), default="high", help="does a high or a low reading mean trouble?")
    f.add_argument("--spec", default="baseline_spec.json")
    a = sub.add_parser("apply", help="apply a frozen specification to a layers file")
    a.add_argument("--spec", default="baseline_spec.json")
    a.add_argument("--layers", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--out-column", default="baseline_value")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "fit":
            spec = fit(args.layers, args.builds, args.column, args.horizon, args.rule, args.k, args.percentile, args.robust, args.ewma, args.direction)
            with open(args.spec, "w", encoding="utf-8") as fh:
                json.dump(spec, fh, indent=2)
            ref = spec["reference"]
            print(f"Signal ....... {spec['signal']}")
            print(f"Rule ......... {spec['rule']} ({spec['centre_and_spread']})")
            print(f"Centre {spec['centre']:.6g}   spread {spec['spread']:.6g}   LIMIT {spec['limit']:.6g}   ({spec['alarm_when']})")
            print(f"Learned from {ref['in_control_layers']} in-control layers of {ref['development_builds']} development builds; "
                  f"{ref['alarms_on_reference_per_100_layers']:.2f} alarms per 100 of those layers")
            print(f"Specification written to {args.spec}. Do not refit after looking at held-out builds.")
        else:
            with open(args.spec, encoding="utf-8") as fh:
                spec = json.load(fh)
            res = apply(spec, args.layers, args.out, args.out_column)
            print(f"{res['alarm_layers']} alarm layers in {res['layers']} layers of {res['builds']} builds; written to {args.out}")
            print(f"To score it with Tool 1:  --baseline-threshold {spec['limit']:.6g} --baseline-direction {spec['direction']}")
    except (ValueError, OSError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
