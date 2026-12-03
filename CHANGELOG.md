# Changelog

Every release, and every change made in response to a reported problem or suggestion, is recorded here.

## 0.2.0 (3 December 2026) - three tools added

- Tool 6, `thermal_estimate.py`: melt-pool size and cooling rate from the Rosenthal moving point-source solution;
  weld heat input and t8/5 cooling time with thick- and thin-plate relations. Thirteen unit tests against limits
  with known answers. Not compared with measurements.
- Tool 7, `risk_score.py`: logistic-regression risk score fitted on development builds only, frozen in a
  specification file and applied without refitting. Eight unit tests. Synthetic data only.
- Tool 8, `early_stop_value.py`: energy and machine time saved or lost by an alarm, from its detection rate,
  false alarms and lead time; reads a Tool 1 report. Eight unit tests against a case worked by hand.

## 0.1.0 (3 December 2026) - initial public draft

- Tool 1, `am_indicator_eval.py`: detection rate, false alarms per 100 layers evaluated, lead time and
  calibration for an indicator and a fixed-threshold baseline; thresholds set on development builds, results
  reported on held-out builds, intervals by resampling builds. Twelve unit tests against cases worked by hand.
  Synthetic example data only; not yet applied to public benchmark data.
- Tool 2, Energy per Acceptable Part Worksheet v0.1: six periods; example with made-up numbers; formulas
  checked against an independent calculation.
- Tool 4, `study_record.py`: data register with SHA-256 checksums, data dictionary draft and check, analysis
  plan template and lock. Seven unit tests.
- Tool 5, `baseline_alarm.py`: fixed-limit alarm fitted on in-control development layers (sigma or percentile
  rule, optional robust statistics and EWMA smoothing), frozen in a specification file and applied without
  refitting. Nine unit tests against values worked by hand.
- Tool 3, Weld DfM Review Checklist v0.1: 43 questions in nine groups, 23 marked High priority; not yet
  revised from field use.
