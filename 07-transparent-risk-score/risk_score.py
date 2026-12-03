#!/usr/bin/env python3
"""risk_score - a transparent defect-risk score from per-layer features.

Turns a handful of per-layer readings ("features") into one number between 0 and 1: the estimated
probability that a defect becomes observable within the next few layers. The model is ordinary logistic
regression, chosen because a plant engineer can read it: each feature has one weight, and the weight says
how much the odds of trouble change when that feature rises.

  fit     Learns the weights from the development builds only, and writes them to a specification file.
  apply   Applies the frozen specification to any builds and adds an `indicator_score` column.

The output of `apply` is ready for Tool 1 (am_indicator_eval.py), which tests the score on held-out builds
against a fixed-threshold baseline. This tool does not say whether the score is any good; Tool 1 does.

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
DEV = "development"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def solve(a: List[List[float]], b: List[float]) -> List[float]:
    """Solves a x = b by Gaussian elimination with partial pivoting."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            raise ValueError("the features are linearly dependent; remove a redundant feature or use --ridge greater than 0")
        m[col], m[piv] = m[piv], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            for cc in range(col, n + 1):
                m[r][cc] -= f * m[col][cc]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][cc] * x[cc] for cc in range(r + 1, n))) / m[r][r]
    return x


def fit_logistic(xs: Sequence[Sequence[float]], ys: Sequence[int], ridge: float = 1.0, max_iter: int = 100, tol: float = 1e-9) -> Tuple[List[float], bool, int]:
    """Logistic regression by Newton's method. xs are standardized features; returns [intercept, w1, ...].

    `ridge` penalises large weights (not the intercept), which keeps the fit finite when a feature
    separates the classes perfectly.
    """
    n, d = len(xs), len(xs[0]) + 1
    w = [0.0] * d
    w[0] = math.log((sum(ys) + 0.5) / (n - sum(ys) + 0.5))
    for it in range(1, max_iter + 1):
        grad = [0.0] * d
        hess = [[0.0] * d for _ in range(d)]
        for x, y in zip(xs, ys):
            row = [1.0] + list(x)
            p = sigmoid(sum(wi * xi for wi, xi in zip(w, row)))
            s = p * (1.0 - p)
            for i in range(d):
                grad[i] += (y - p) * row[i]
                for j in range(i, d):
                    hess[i][j] += s * row[i] * row[j]
        for i in range(d):
            for j in range(i):
                hess[i][j] = hess[j][i]
            if i > 0:
                grad[i] -= ridge * w[i]
                hess[i][i] += ridge
            hess[i][i] += 1e-12
        step = solve(hess, grad)
        w = [wi + si for wi, si in zip(w, step)]
        if max(abs(s) for s in step) < tol:
            return w, True, it
    return w, False, max_iter


# ----------------------------------------------------------------------------- files
def read_builds(path: str) -> Dict[str, Tuple[str, Optional[int]]]:
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            raw = (row.get("defect_observable_layer") or "").strip()
            out[row["build_id"].strip()] = (row["split"].strip().lower(), int(raw) if raw else None)
    return out


def read_layers(path: str, features: Sequence[str]) -> Tuple[List[str], List[Dict[str, str]]]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        for need in ["build_id", "layer", *features]:
            if need not in fields:
                raise ValueError(f"{path} has no column '{need}'")
        return fields, list(reader)


def fit(layers_csv: str, builds_csv: str, features: Sequence[str], horizon: int, ridge: float = 1.0, today: Optional[str] = None) -> dict:
    if not features:
        raise ValueError("name at least one feature column")
    builds = read_builds(builds_csv)
    _, rows = read_layers(layers_csv, features)
    xs, ys, used = [], [], set()
    for r in rows:
        bid = r["build_id"].strip()
        if bid not in builds:
            raise ValueError(f"build '{bid}' in {layers_csv} is not listed in {builds_csv}")
        split, defect = builds[bid]
        layer = int(r["layer"])
        if split != DEV or (defect is not None and layer > defect):
            continue                       # held-out builds are never used; layers after the defect are not evaluated
        xs.append([float(r[f]) for f in features])
        ys.append(1 if (defect is not None and defect - horizon <= layer <= defect) else 0)
        used.add(bid)
    if len(used) < 2:
        raise ValueError("at least two development builds are needed to fit a score")
    if sum(ys) == 0 or sum(ys) == len(ys):
        raise ValueError("the development layers are all positive or all negative; nothing can be learned")
    means = [statistics.fmean(col) for col in zip(*xs)]
    sds = [statistics.pstdev(col) for col in zip(*xs)]
    if any(s == 0 for s in sds):
        flat = [f for f, s in zip(features, sds) if s == 0]
        raise ValueError(f"feature(s) with no variation on the development builds: {', '.join(flat)}")
    z = [[(v - m) / s for v, m, s in zip(row, means, sds)] for row in xs]
    w, converged, iterations = fit_logistic(z, ys, ridge)
    probs = [sigmoid(w[0] + sum(wi * zi for wi, zi in zip(w[1:], row))) for row in z]
    eps = 1e-15
    loss = -sum(y * math.log(max(p, eps)) + (1 - y) * math.log(max(1 - p, eps)) for y, p in zip(ys, probs)) / len(ys)
    base = sum(ys) / len(ys)
    return {
        "tool": f"risk_score {__version__}",
        "created": today or dt.date.today().isoformat(),
        "model": "logistic regression on standardized features",
        "features": list(features),
        "feature_mean": means, "feature_sd": sds,
        "intercept": w[0], "weights": w[1:],
        "odds_ratio_per_sd": [math.exp(x) for x in w[1:]],
        "ridge": ridge, "horizon_layers": horizon,
        "fit": {"development_builds": len(used), "layers": len(ys), "positive_layers": sum(ys), "positive_rate": base,
                "log_loss": loss, "log_loss_of_constant_base_rate": -(base * math.log(base) + (1 - base) * math.log(1 - base)),
                "converged": converged, "iterations": iterations},
        "inputs": {"layers_file_sha256": sha256(layers_csv), "builds_file_sha256": sha256(builds_csv)},
    }


def score(spec: dict, values: Sequence[float]) -> float:
    z = spec["intercept"] + sum(w * (v - m) / s for w, v, m, s in zip(spec["weights"], values, spec["feature_mean"], spec["feature_sd"]))
    return sigmoid(z)


def apply(spec: dict, layers_csv: str, out_csv: str, out_column: str = "indicator_score") -> dict:
    fields, rows = read_layers(layers_csv, spec["features"])
    if out_column in fields:
        raise ValueError(f"{layers_csv} already has a column '{out_column}'; choose another --out-column or remove it")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields + [out_column])
        w.writeheader()
        for r in rows:
            r[out_column] = f"{score(spec, [float(r[c]) for c in spec['features']]):.6f}"
            w.writerow(r)
    return {"layers": len(rows), "builds": len({r["build_id"].strip() for r in rows})}


# ----------------------------------------------------------------------------- command line
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit", help="learn the weights from the development builds")
    f.add_argument("--layers", required=True, help="CSV with build_id, layer and the feature columns")
    f.add_argument("--builds", required=True, help="CSV: build_id, split, defect_observable_layer")
    f.add_argument("--features", required=True, help="comma-separated names of the feature columns")
    f.add_argument("--horizon", type=int, required=True, help="layers of warning the score is meant to give")
    f.add_argument("--ridge", type=float, default=1.0, help="penalty on large weights; 0 turns it off")
    f.add_argument("--spec", default="risk_score_spec.json")
    a = sub.add_parser("apply", help="apply a frozen specification to a layers file")
    a.add_argument("--spec", default="risk_score_spec.json")
    a.add_argument("--layers", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--out-column", default="indicator_score")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "fit":
            spec = fit(args.layers, args.builds, [c.strip() for c in args.features.split(",") if c.strip()], args.horizon, args.ridge)
            with open(args.spec, "w", encoding="utf-8") as fh:
                json.dump(spec, fh, indent=2)
            ft = spec["fit"]
            print(f"Learned from {ft['layers']} layers of {ft['development_builds']} development builds ({ft['positive_layers']} positive layers).")
            print(f"  {'Feature':<28}{'Weight':>10}{'Odds x per 1 sd rise':>24}")
            for name, w, o in zip(spec["features"], spec["weights"], spec["odds_ratio_per_sd"]):
                print(f"  {name:<28}{w:>10.3f}{o:>24.2f}")
            print(f"  Log loss {ft['log_loss']:.4f}  (a constant forecast of the base rate scores {ft['log_loss_of_constant_base_rate']:.4f}; lower is better)")
            if not ft["converged"]:
                print("  WARNING: the fit did not converge; raise --ridge or check the features.")
            print(f"Specification written to {args.spec}. This is the fit on development builds; test it on held-out builds with Tool 1.")
        else:
            with open(args.spec, encoding="utf-8") as fh:
                spec = json.load(fh)
            res = apply(spec, args.layers, args.out, args.out_column)
            print(f"score written for {res['layers']} layers of {res['builds']} builds to {args.out}")
    except (ValueError, OSError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
