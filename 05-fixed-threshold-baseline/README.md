# Tool 5: Reproducible fixed-threshold baseline

`baseline_alarm.py` builds the simple alarm that any new monitoring method has to beat: *raise an alarm when a
per-layer reading goes beyond a fixed limit.* It makes that alarm precise, so that two people starting from the
same files get the same limit, and it freezes the limit so it cannot drift after results are seen.

A comparison is only as fair as its baseline. A baseline tuned loosely, or tuned after looking at the test
builds, makes any new method look good. This tool removes both problems.

## Two steps

**`fit`** learns the limit from *in-control layers of development builds only*:

- held-out builds are never read for this purpose;
- in a build that later failed, layers inside the warning window (`--horizon`) and after it are left out, so the
  limit describes normal running, not the run-up to a defect.

It writes `baseline_spec.json`: the reading used, the smoothing, the rule, the centre, spread and limit, how many
layers and builds it was learned from, and SHA-256 checksums of the input files.

**`apply`** applies that frozen specification to any layers file. It learns nothing. It adds two columns,
`baseline_value` (the signal) and `baseline_alarm` (0 or 1), and prints the options to pass to Tool 1.

## Choices, all recorded in the specification

| Option | Meaning | Default |
|---|---|---|
| `--rule sigma --k 3` | limit = centre + k × spread | k = 3 |
| `--rule percentile --percentile 99` | limit = that percentile of in-control layers (nearest rank) | |
| `--robust` | centre = median, spread = 1.4826 × median absolute deviation, instead of mean and standard deviation | off |
| `--ewma 0.3` | smooth the reading first: z = λ·x + (1 − λ)·z_previous, restarted at each build's first layer | 1 (no smoothing) |
| `--direction low` | a low reading means trouble (limit = centre − k × spread) | high |

## Use, with Tool 1

```
python baseline_alarm.py fit --layers layers.csv --builds builds.csv --column melt_pool_reading --horizon 20 --ewma 0.3
python baseline_alarm.py apply --layers layers.csv --out layers_scored.csv

# then score it (Tool 1); the limit is the one printed by `apply`
python ../01-defect-risk-indicator-evaluation/am_indicator_eval.py evaluate --builds builds.csv --layers layers_scored.csv \
       --horizon 20 --fa-budget 1.0 --baseline-threshold <limit>

python -m unittest -v
```

`builds.csv` has the same layout as in Tool 1 (`build_id, split, defect_observable_layer`). The layers file needs
`build_id`, `layer` and the reading column you name; other columns pass through untouched.

## Limits

- One reading, one fixed limit. That is the point: it is the plain alarm, not a clever one.
- The limit suits the machine, material and settings it was learned on. Refit for a different process, as a new
  specification, on that process's own development builds.
- EWMA smoothing delays the signal by a few layers; a smaller λ smooths more and reacts later.
- With few in-control layers the limit is uncertain. The specification states how many were used.
- Version 0.1 has been run on synthetic example data only. Nine unit tests check the arithmetic against values
  worked by hand.
