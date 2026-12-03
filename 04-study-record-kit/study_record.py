#!/usr/bin/env python3
"""study_record - keep a study on public data checkable by other people.

Three small jobs, each of which answers a question a reader of a study will ask:

  register    "Exactly which files did you use, and are mine the same?"
              Records where each data file came from and its SHA-256 checksum, and re-checks them later.
  dictionary  "What does each column mean?"
              Drafts a data dictionary from a CSV file (type, range, missing values) and
              reports which columns still lack a unit or a description.
  lock        "Did you decide how to judge the result before you saw it?"
              Records the checksum of the written analysis plan and reports if the plan changes afterwards.

Standard library only; Python 3.9 or later. Version 0.1.0. MIT License.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import sys
from typing import Dict, List, Optional, Sequence

__version__ = "0.1.0"

REGISTER_FIELDS = ["dataset", "publisher", "source_url", "licence_or_terms", "date_accessed", "file", "bytes", "sha256", "note"]
DICT_FIELDS = ["file", "column", "type", "rows", "missing", "distinct", "minimum", "maximum", "example", "unit", "description", "defined_by"]
DISTINCT_CAP = 1000


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_rows(path: str) -> List[Dict[str, str]]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_rows(path: str, fields: Sequence[str], rows: Sequence[Dict[str, str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


# ----------------------------------------------------------------------------- register
def files_under(path: str) -> List[str]:
    if os.path.isfile(path):
        return [path]
    out = []
    for root, dirs, names in os.walk(path):
        dirs.sort()
        out += [os.path.join(root, n) for n in sorted(names)]
    return out


def register_add(register: str, path: str, dataset: str, publisher: str, url: str, licence: str, accessed: str, note: str = "") -> int:
    dt.date.fromisoformat(accessed)                       # raises ValueError on a malformed date
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("source_url must start with http:// or https://")
    files = files_under(path)
    if not files:
        raise ValueError(f"no files found at {path}")
    base = os.path.dirname(os.path.abspath(register))
    rows = read_rows(register)
    known = {r["file"]: r for r in rows}
    added = 0
    for f in files:
        rel = os.path.relpath(os.path.abspath(f), base).replace("\\", "/")
        if os.path.abspath(f) == os.path.abspath(register):
            continue
        row = {"dataset": dataset, "publisher": publisher, "source_url": url, "licence_or_terms": licence, "date_accessed": accessed,
               "file": rel, "bytes": str(os.path.getsize(f)), "sha256": sha256(f), "note": note}
        if rel in known:
            if known[rel]["sha256"] != row["sha256"]:
                raise ValueError(f"{rel} is already registered with a different checksum; a changed file needs a new name or a note, not an overwrite")
            continue
        rows.append(row)
        added += 1
    write_rows(register, REGISTER_FIELDS, rows)
    return added


def register_verify(register: str) -> Dict[str, List[str]]:
    base = os.path.dirname(os.path.abspath(register))
    res: Dict[str, List[str]] = {"ok": [], "changed": [], "missing": [], "incomplete": []}
    for r in read_rows(register):
        p = os.path.join(base, r["file"])
        if any(not (r.get(k) or "").strip() for k in ("dataset", "publisher", "source_url", "licence_or_terms", "date_accessed")):
            res["incomplete"].append(r["file"])
        if not os.path.exists(p):
            res["missing"].append(r["file"])
        elif sha256(p) != r["sha256"]:
            res["changed"].append(r["file"])
        else:
            res["ok"].append(r["file"])
    return res


# ----------------------------------------------------------------------------- dictionary
def kind(values: List[str]) -> str:
    if not values:
        return "empty"
    try:
        [int(v) for v in values]
        return "integer"
    except ValueError:
        pass
    try:
        [float(v) for v in values]
        return "number"
    except ValueError:
        return "text"


def dictionary_draft(csv_path: str, out: str) -> int:
    """Adds or refreshes the measured facts for each column; units and descriptions already written are kept."""
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        data: Dict[str, List[str]] = {c: [] for c in cols}
        n = 0
        for row in reader:
            n += 1
            for c in cols:
                v = (row.get(c) or "").strip()
                if v:
                    data[c].append(v)
    name = os.path.basename(csv_path)
    rows = read_rows(out)
    kept = {(r["file"], r["column"]): r for r in rows}
    rows = [r for r in rows if r["file"] != name]
    for c in cols:
        vals = data[c]
        t = kind(vals)
        lo = hi = ""
        if t in ("integer", "number"):
            nums = [float(v) for v in vals]
            lo, hi = f"{min(nums):g}", f"{max(nums):g}"
        distinct = len(set(vals))
        old = kept.get((name, c), {})
        rows.append({"file": name, "column": c, "type": t, "rows": str(n), "missing": str(n - len(vals)),
                     "distinct": str(distinct) if distinct <= DISTINCT_CAP else f">{DISTINCT_CAP}",
                     "minimum": lo, "maximum": hi, "example": vals[0] if vals else "",
                     "unit": old.get("unit", ""), "description": old.get("description", ""), "defined_by": old.get("defined_by", "")})
    write_rows(out, DICT_FIELDS, rows)
    return len(cols)


def dictionary_check(path: str) -> List[str]:
    """Columns that a reader could not interpret yet. Text columns need no unit; write 'none' for unitless numbers."""
    todo = []
    for r in read_rows(path):
        need = ["description"] + (["unit"] if r["type"] in ("integer", "number") else [])
        gaps = [k for k in need if not (r.get(k) or "").strip()]
        if gaps:
            todo.append(f"{r['file']}: {r['column']} - missing {' and '.join(gaps)}")
    return todo


# ----------------------------------------------------------------------------- lock
def lock_path(plan: str) -> str:
    return os.path.splitext(plan)[0] + ".lock.json"


def lock_write(plan: str, now: Optional[dt.datetime] = None) -> dict:
    lp = lock_path(plan)
    if os.path.exists(lp):
        raise ValueError(f"{lp} already exists. A locked plan is not re-locked; record changes in the plan's deviations section "
                         f"and lock the amended plan under a new file name.")
    text = open(plan, encoding="utf-8").read()
    blanks = text.count("[TO BE FILLED IN]")
    if blanks:
        raise ValueError(f"the plan still has {blanks} item(s) marked [TO BE FILLED IN]; a plan with open choices cannot be locked")
    rec = {"plan_file": os.path.basename(plan), "sha256": sha256(plan),
           "locked_utc": (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "tool": f"study_record {__version__}",
           "note": "The time above is this computer's clock. Independent proof of the date is the public commit that contains this file."}
    with open(lp, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2)
    return rec


def lock_check(plan: str) -> bool:
    with open(lock_path(plan), encoding="utf-8") as f:
        rec = json.load(f)
    return sha256(plan) == rec["sha256"]


# ----------------------------------------------------------------------------- command line
def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("register-add", help="record data files, their source and checksums")
    a.add_argument("path", help="a downloaded file, or a folder of them")
    a.add_argument("--register", default="data_register.csv")
    a.add_argument("--dataset", required=True, help="name of the data set as its publisher calls it")
    a.add_argument("--publisher", required=True)
    a.add_argument("--url", required=True, help="page the files were downloaded from")
    a.add_argument("--licence", required=True, help="licence or terms of use stated by the publisher")
    a.add_argument("--accessed", required=True, help="date downloaded, YYYY-MM-DD")
    a.add_argument("--note", default="")
    v = sub.add_parser("register-verify", help="check that registered files are present and unchanged")
    v.add_argument("--register", default="data_register.csv")
    d = sub.add_parser("dictionary", help="draft or refresh a data dictionary from a CSV file")
    d.add_argument("csv")
    d.add_argument("--out", default="data_dictionary.csv")
    c = sub.add_parser("dictionary-check", help="list columns that still lack a unit or description")
    c.add_argument("--dictionary", default="data_dictionary.csv")
    l = sub.add_parser("lock", help="lock the written analysis plan, or check a locked plan")
    l.add_argument("plan")
    l.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "register-add":
            n = register_add(args.register, args.path, args.dataset, args.publisher, args.url, args.licence, args.accessed, args.note)
            print(f"{n} file(s) added to {args.register}")
        elif args.cmd == "register-verify":
            res = register_verify(args.register)
            print(f"{len(res['ok'])} unchanged, {len(res['changed'])} changed, {len(res['missing'])} missing, {len(res['incomplete'])} with incomplete source details")
            for k in ("changed", "missing", "incomplete"):
                for f in res[k]:
                    print(f"  {k.upper()}: {f}")
            return 1 if (res["changed"] or res["missing"] or res["incomplete"]) else 0
        elif args.cmd == "dictionary":
            print(f"{dictionary_draft(args.csv, args.out)} column(s) written to {args.out}; now fill in unit, description and defined_by")
        elif args.cmd == "dictionary-check":
            todo = dictionary_check(args.dictionary)
            print(f"{len(todo)} column(s) still need attention")
            for t in todo:
                print("  " + t)
            return 1 if todo else 0
        elif args.cmd == "lock":
            if args.check:
                same = lock_check(args.plan)
                print("UNCHANGED since it was locked" if same else "CHANGED since it was locked")
                return 0 if same else 1
            rec = lock_write(args.plan)
            print(f"locked {rec['plan_file']}  sha256 {rec['sha256']}  at {rec['locked_utc']}")
            print("Commit the plan and its .lock.json to the public repository before scoring any held-out build.")
    except (ValueError, OSError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
