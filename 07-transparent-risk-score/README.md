# Tool 7: Transparent defect-risk score

`risk_score.py` turns a few per-layer readings ("features") into one number between 0 and 1: the estimated
probability that a defect becomes observable within the next few layers. That number is the
`indicator_score` that [Tool 1](../01-defect-risk-indicator-evaluation/) tests.

The model is ordinary logistic regression, on purpose. Each feature gets one weight, and the report says how
much the odds of trouble change when that feature rises by one standard deviation. A plant engineer can read
it, question it, and check it by hand. A method nobody on the floor can explain is hard to act on.

## Two steps

**`fit`** learns the weights from the *development builds only*. Held-out builds are never read. Layers after a
defect is observable are left out. It writes `risk_score_spec.json`: the features, their means and standard
deviations, the weights, the fit statistics and checksums of the input files.

**`apply`** applies that frozen specification to any layers file and adds an `indicator_score` column. It
learns nothing.

## Use

```
python risk_score.py fit --layers features.csv --builds builds.csv --features reading,reading_smooth,line_energy --horizon 20
python risk_score.py apply --layers features.csv --out scored.csv
python -m unittest -v
```

`builds.csv` has the same layout as in Tool 1 (`build_id, split, defect_observable_layer`). The layers file
needs `build_id`, `layer` and the feature columns you name; other columns pass through untouched.

The features are yours to supply. They can be measured readings, smoothed readings, or physics-based
quantities such as the line energy or cooling rate from [Tool 6](../06-thermal-process-estimate/).

`--ridge` (default 1) penalises large weights. It keeps the fit finite when a feature separates the classes
perfectly, which happens easily with few defective builds. Set it to 0 to turn it off.

## What the fit report means, and does not mean

`fit` prints the log loss on the development builds next to the log loss of a constant forecast. A lower
number means the score describes the development builds better than a constant would. **It does not mean the
score works.** A model always looks better on the data it was fitted to. Only the held-out test in Tool 1 says
whether it catches real problems, how often it warns without cause, and how early.

## Limits

- It builds a score from features; it does not extract features from images or machine logs.
- A straight-line model in the features. If risk depends on a combination of readings, add that combination
  as a feature, and say in the analysis plan that you did.
- With few defective builds the weights are uncertain. The specification states how many positive layers and
  builds it was fitted on.
- Eight unit tests check the fit against cases with a known answer (a yes/no feature has a closed-form
  solution; an uninformative feature gets no weight). Version 0.1 has been run on synthetic data only.
