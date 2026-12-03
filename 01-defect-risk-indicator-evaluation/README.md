# Tool 1: Defect-risk indicator evaluation

`am_indicator_eval.py` scores a layer-by-layer monitoring signal ("the indicator") against a plain
fixed-threshold alarm ("the baseline") and reports four measures that are fixed before the data are seen.

It is for anyone who has a per-layer signal from an additive-manufacturing build (or any process that advances
in countable steps) and wants a straight answer to: *is this alarm better than the simple one we already have?*

## The four measures, in plain terms

| Measure | Question it answers | Definition used |
|---|---|---|
| Detection rate | Does it catch real problems? | Defective builds with at least one alarm inside the warning window, divided by all defective builds. |
| False alarms per 100 layers | How often does it warn without cause? | Alarm layers outside any warning window, divided by all layers evaluated, times 100. |
| Lead time | How early does it warn? | Layers between the first correct alarm and the layer where the defect becomes observable by conventional inspection. |
| Calibration | Can its stated level of concern be trusted? | Brier score, expected calibration error and a reliability table of the score against what happened. |

Three choices make these definitions precise. They are yours to make, but make them **before** scoring the held-out builds:

1. **Horizon (`--horizon`).** The number of layers of warning the indicator is meant to give. A layer is
   "positive" if the defect becomes observable within the next *horizon* layers. An alarm on a positive layer is
   correct; an alarm anywhere else is a false alarm, including one raised too early in a build that later failed.
2. **False-alarm budget (`--fa-budget`).** Both thresholds are set on the *development* builds so that neither
   alarm exceeds this many false alarms per 100 layers there. The two alarms are then compared at a matched budget.
3. **Development and held-out builds.** Each build is one or the other. Thresholds come from development builds
   only; every reported number comes from held-out builds only.

Layers after the defect is observable are not evaluated: by then conventional inspection would have found it.

Intervals are 95% percentile intervals from resampling whole builds, because layers inside one build are not
independent. With few builds the intervals are wide, and the report says `n/a` where too few resamples are usable.

## Input files

`builds.csv`, one row per build:

```
build_id,split,defect_observable_layer
B001,development,
B002,development,214
B003,heldout,187
```

`split` is `development` or `heldout`. Leave `defect_observable_layer` empty for a build with no defect.

`layers.csv`, one row per layer:

```
build_id,layer,indicator_score,baseline_value
B001,1,0.031,99.2
B001,2,0.040,101.7
```

`indicator_score` should be a probability between 0 and 1 if you want calibration reported. `baseline_value` is
the raw reading the fixed threshold is applied to; use `--baseline-direction low` if a low reading means trouble.

## Run it

```
python am_indicator_eval.py make-example --out example
python am_indicator_eval.py evaluate --builds example/builds.csv --layers example/layers.csv --horizon 20 --fa-budget 1.0 --json report.json
python -m unittest -v
```

The first line writes **synthetic** data so you can try the tool. `example/example_report.txt` is the output of
the second line on that synthetic data. It shows the report layout; it is not a result about anything real.

To use thresholds you have already fixed, pass `--indicator-threshold` and `--baseline-threshold` instead of `--fa-budget`.
You can also give one and let the budget set the other, for example a baseline limit frozen with
[Tool 5](../05-fixed-threshold-baseline/). The report states where each threshold came from.

## Limits

- The tool scores an indicator; it does not build one, and it does not read images or machine logs.
- It handles one defect event per build (the first observable one).
- A good score on one data set does not transfer to another machine, material or process without re-testing.
- A result with an interval that includes zero does not show a difference. Report it that way.
- Version 0.1 has not yet been applied to public benchmark data. That is the next step.
