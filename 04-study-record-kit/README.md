# Tool 4: Study record kit

`study_record.py` keeps a study on public data checkable by people who were not there. It does three jobs,
each of which answers a question a careful reader will ask.

| Command | Reader's question | What it produces |
|---|---|---|
| `register-add`, `register-verify` | Exactly which files did you use, and are mine the same? | `data_register.csv`: data set, publisher, source page, terms of use, date downloaded, and the size and SHA-256 checksum of every file. `register-verify` reports any file that is missing or has changed. |
| `dictionary`, `dictionary-check` | What does each column mean? | `data_dictionary.csv`: for every column, its type, range, missing values and an example, with blank `unit`, `description` and `defined_by` fields for you to complete. `dictionary-check` lists what is still blank. |
| `lock`, `lock --check` | Did you decide how to judge the result before you saw it? | `ANALYSIS_PLAN.lock.json`: the checksum of your written analysis plan. `--check` reports whether the plan has changed since. |

It works for any study that uses downloaded files; nothing in it is specific to one data source.

## Use

```
# after downloading a public data set into data/
python study_record.py register-add data/ --dataset "Name the publisher gives it" --publisher "Publishing agency" \
       --url https://page-you-downloaded-from --licence "Terms stated by the publisher" --accessed 2026-12-02
python study_record.py register-verify

python study_record.py dictionary data/some_table.csv
#   ...open data_dictionary.csv and fill in unit, description, defined_by...
python study_record.py dictionary-check

#   ...copy ANALYSIS_PLAN_TEMPLATE.md to ANALYSIS_PLAN.md and fill it in...
python study_record.py lock ANALYSIS_PLAN.md
python study_record.py lock ANALYSIS_PLAN.md --check

python -m unittest -v
```

## Rules the tool enforces

- A registered file that has changed cannot quietly replace its record; it must be registered under a new name.
- Re-running `dictionary` refreshes the measured facts but never erases a unit or description you wrote.
- A plan that still contains `[TO BE FILLED IN]` cannot be locked, and a locked plan cannot be locked again.
  Changes go in an amended plan with its deviations listed.

## Limits

- The lock time is your own computer's clock. The independent proof of *when* the plan was fixed is the public
  commit that contains the plan and its lock file, so commit them before scoring any held-out build.
- The register records what the publisher's page said when you downloaded; it does not check the publisher's
  terms for you. Read them.
- The dictionary reads CSV files. It measures columns; it cannot know what they mean. That part is yours.
- `ANALYSIS_PLAN_TEMPLATE.md` is a template. In version 0.1 no plan has been filled in or locked in this repository.
