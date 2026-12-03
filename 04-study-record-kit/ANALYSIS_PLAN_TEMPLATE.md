# Analysis plan

*Template, version 0.1. Copy this file to `ANALYSIS_PLAN.md`, replace every `[TO BE FILLED IN]`, then run
`python study_record.py lock ANALYSIS_PLAN.md` and commit both files to the public repository **before any
held-out build is scored**. The lock refuses a plan that still has open choices.*

## 1. Question

Does the indicator flag builds and layers that later prove defective earlier, and with fewer false alarms,
than a fixed-threshold baseline?

## 2. Data

- Data sets used (names exactly as in `data_register.csv`): [TO BE FILLED IN]
- Why these and not others: [TO BE FILLED IN]
- Known limits of the data (number of builds, number with defects, how defects were recorded): [TO BE FILLED IN]

## 3. Unit of analysis and split

- What counts as one build: [TO BE FILLED IN]
- What counts as one layer: [TO BE FILLED IN]
- Rule that assigns each build to development or held-out, fixed before looking at outcomes: [TO BE FILLED IN]
- Number of builds in each: [TO BE FILLED IN]

## 4. What counts as a defect

- Definition of a defect in these data: [TO BE FILLED IN]
- How "the layer at which the defect is observable by conventional inspection" is determined: [TO BE FILLED IN]
- Who or what assigned it, and whether that was done without sight of the indicator: [TO BE FILLED IN]

## 5. The two alarms being compared

- Indicator: inputs, how the score is computed, code version: [TO BE FILLED IN]
- Baseline: the single reading used, and whether high or low means trouble: [TO BE FILLED IN]
- Horizon (layers of warning the indicator is meant to give): [TO BE FILLED IN]
- False-alarm budget used to set both thresholds on development builds (per 100 layers): [TO BE FILLED IN]

## 6. Measures (fixed)

Computed with Tool 1 (`am_indicator_eval.py`, version [TO BE FILLED IN]) on held-out builds only:

1. Detection rate
2. False alarms per 100 layers evaluated
3. Lead time in layers
4. Calibration (Brier score, expected calibration error, reliability table)

with 95% intervals from resampling whole builds.

## 7. What will be said for each outcome

- The indicator will be described as better than the baseline on a measure only if: [TO BE FILLED IN]
- If the interval for a difference includes zero, the report will say that no difference was shown.
- The result will be published whichever way it comes out.

## 8. Missing or unusable data

- Layers with missing readings: [TO BE FILLED IN]
- Builds excluded, and the rule for exclusion (stated before scoring): [TO BE FILLED IN]

## 9. Deviations

Anything done differently from this plan is listed here in the amended plan, with the date and the reason, and
reported in the validation report. A locked plan is never edited in place.

| Date | What changed | Why |
|---|---|---|
| | | |
