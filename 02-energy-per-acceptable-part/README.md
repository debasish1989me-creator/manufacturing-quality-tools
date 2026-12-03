# Tool 2: Energy per acceptable part worksheet

**Download:** `Energy_per_Acceptable_Part_Worksheet_v0.1.xlsx` (opens in Excel, LibreOffice Calc or Google Sheets).

A plant's energy use is usually divided by the number of parts made. That hides the energy spent on parts that
were scrapped or reworked. This worksheet divides energy by the parts that were actually **accepted**, and shows
what share of the energy went to scrap and rework.

## What you enter (per week, month, job or lot)

- Parts started, accepted at first inspection, accepted after rework, scrapped.
- Electricity for the process and for auxiliaries; natural gas and other fuel if used (converted to kWh for you).
- The energy spent on rework, if you can separate it.
- Optional: material issued and material in accepted parts; energy and material prices.

## What it works out

| Result | Formula |
|---|---|
| Total energy (kWh) | process + auxiliary + therms × 29.3071 + MMBtu × 293.071 |
| **Energy per acceptable part** | total energy ÷ (accepted first time + accepted after rework) |
| Energy per part started, rework excluded | (total energy − rework energy) ÷ parts started |
| Energy spent on scrapped parts | parts scrapped × energy per part started × share already spent when scrap is found |
| Share of energy to scrap and rework | (energy on scrapped parts + rework energy) ÷ total energy |
| First-pass yield, final yield, scrap rate, rework rate | counts ÷ parts started |
| Material yield | material in accepted parts ÷ material issued |

Six period columns sit side by side, with the change in energy per acceptable part since the first period.

## Limits

- The sheet measures nothing. It is as good as the counts and meter readings put into it; mark estimates as estimates.
- It is not an energy audit and claims no saving.
- Periods compare fairly only if product mix, part size and the way energy was measured stayed the same.
- If rework energy cannot be separated and is left at zero, the scrap-and-rework share is a lower bound.
- The `Example` tab uses made-up numbers to show the layout. They describe no real plant.

## Checking it

`build_worksheet.py` rebuilds the workbook and repeats every formula in Python (`reference()`), so the
spreadsheet can be checked against an independent calculation. For version 0.1 the 51 calculated cells of the
example were recalculated in Excel and matched the Python values.
