# Tool 8: Value of earlier detection

`early_stop_value.py` works out what an alarm is worth in a plant's own terms: kilowatt-hours and
machine-hours, per hundred builds.

An alarm that catches a failing build early saves the layers that would have been built on top of the defect.
An alarm that cries wolf costs the time spent checking it. Which effect wins depends on the plant: how long a
build is, how often builds fail, how long a check takes. This tool does that arithmetic.

## What you enter

| About the plant | About the alarm |
|---|---|
| Layers per build, energy and minutes per layer | Detection rate |
| Fraction of builds that fail, and where in the build the defect shows | False alarms per 100 layers |
| Minutes to check one alarm; idle power during a check | Lead time in layers |

The three alarm figures are exactly what [Tool 1](../01-defect-risk-indicator-evaluation/) measures. Pass its
JSON report with `--report` and the tool compares the indicator with the baseline alarm side by side.

## Use

```
python early_stop_value.py --layers-per-build 250 --kwh-per-layer 0.4 --minutes-per-layer 1.2 --defect-rate 0.1 \
       --check-minutes 5 --detection-rate 0.8 --false-alarms-per-100-layers 1.0 --lead-time-layers 20

python early_stop_value.py --layers-per-build 250 --kwh-per-layer 0.4 --minutes-per-layer 1.2 --defect-rate 0.1 \
       --check-minutes 5 --report ../01-defect-risk-indicator-evaluation/example/example_report.json

python -m unittest -v
```

It reports energy and machine time with and without the alarm, energy per good build, and the false-alarm
rate at which checking uses up all the time the alarm saves. If the alarm costs more than it saves, it says so.

## The arithmetic

For `B` builds of `N` layers, with a fraction `d` failing and the defect observable at layer `fN`:

    layers a failing build runs with no alarm      w = N  (found at the end)  or  fN  (found when observable)
    layers it runs when the alarm catches it       s = max(0, fN − lead time)
    layers saved                                   B·d·(detection rate)·(w − s)
    false alarms                                   (false alarms per 100 layers / 100) × layers run
    checks                                         false alarms + failing builds caught
    energy saved                                   layers saved × energy per layer − check time × idle power
    machine time saved                             layers saved × minutes per layer − checks × minutes per check

## Assumptions, stated plainly

- Every alarm is checked once. A confirmed alarm stops the build; a false alarm does not.
- A failing build is scrapped, not repaired.
- Defects are counted one per failing build, at an average position in the build.
- The detection rate, false-alarm rate and lead time measured on one data set are assumed to hold in the
  plant. They may not: re-test on the plant's own machine and material first.

It is a planning calculation, not a measurement, and not a promise of savings. Eight unit tests check the
arithmetic against a case worked by hand. The example report it can read is built from synthetic data.
