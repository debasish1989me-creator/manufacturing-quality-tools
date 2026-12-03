"""Builds Energy_per_Acceptable_Part_Worksheet_v0.1.xlsx (requires openpyxl).

The workbook is the tool; this script only makes it reproducible. `reference()` repeats
every formula in Python so the workbook can be checked against an independent calculation.
"""
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

VERSION = "0.1"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"Energy_per_Acceptable_Part_Worksheet_v{VERSION}.xlsx")
KWH_PER_THERM = 29.3071        # 1 therm = 100,000 Btu
KWH_PER_MMBTU = 293.071        # 1 MMBtu = 1,000,000 Btu
PERIODS = 6
COLS = [get_column_letter(3 + i) for i in range(PERIODS)]      # C..H

# (row, label, unit, kind)   kind: "in" input, "pct" input shown as percent, "text" input text
INPUTS = [
    (5, "Period (name it: week, month, job or lot)", "", "text"),
    (7, "Parts started", "parts", "in"),
    (8, "Parts accepted at first inspection", "parts", "in"),
    (9, "Parts accepted after rework", "parts", "in"),
    (10, "Parts scrapped", "parts", "in"),
    (13, "Process electricity (machines making the part)", "kWh", "in"),
    (14, "Auxiliary electricity (preheat, post-processing, chillers, compressed air)", "kWh", "in"),
    (15, "Natural gas", "therms", "in"),
    (16, "Other fuel or purchased heat", "MMBtu", "in"),
    (17, "Of the energy above, the part spent on rework", "kWh", "in"),
    (18, "Share of a part's energy already spent when scrap is found", "%", "pct"),
    (21, "Material issued", "kg", "in"),
    (22, "Material contained in accepted parts", "kg", "in"),
    (25, "Energy price (blended)", "$/kWh", "in"),
    (26, "Material price", "$/kg", "in"),
]
HEADS = {4: "WHAT YOU ENTER", 6: "Parts", 12: "Energy", 20: "Material (optional)", 24: "Prices (optional)", 28: "WHAT THE SHEET WORKS OUT"}
# (row, label, unit, formula with {c} = period column, number format)
RESULTS = [
    (29, "Parts not yet accounted for (work in progress, or a counting error)", "parts", '=IF({c}7="","",{c}7-{c}8-{c}9-{c}10)', "0"),
    (30, "Total energy", "kWh", f'=IF({{c}}7="","",{{c}}13+{{c}}14+{{c}}15*{KWH_PER_THERM}+{{c}}16*{KWH_PER_MMBTU})', "#,##0"),
    (31, "Acceptable parts", "parts", '=IF({c}7="","",{c}8+{c}9)', "0"),
    (32, "ENERGY PER ACCEPTABLE PART", "kWh/part", '=IF(N({c}31)>0,{c}30/{c}31,"")', "#,##0.00"),
    (33, "Energy per part started, rework excluded", "kWh/part", '=IF(N({c}7)>0,({c}30-{c}17)/{c}7,"")', "#,##0.00"),
    (34, "First-pass yield", "%", '=IF(N({c}7)>0,{c}8/{c}7,"")', "0.0%"),
    (35, "Final yield", "%", '=IF(N({c}7)>0,{c}31/{c}7,"")', "0.0%"),
    (36, "Scrap rate", "%", '=IF(N({c}7)>0,{c}10/{c}7,"")', "0.0%"),
    (37, "Rework rate", "%", '=IF(N({c}7)>0,{c}9/{c}7,"")', "0.0%"),
    (38, "Energy spent on parts that were scrapped", "kWh", '=IF(N({c}7)>0,{c}10*{c}33*{c}18,"")', "#,##0"),
    (39, "Energy spent on scrap and rework together", "kWh", '=IF(N({c}7)>0,{c}38+{c}17,"")', "#,##0"),
    (40, "Share of all energy that went to scrap and rework", "%", '=IF(N({c}30)>0,{c}39/{c}30,"")', "0.0%"),
    (41, "Material yield", "%", '=IF(N({c}21)>0,{c}22/{c}21,"")', "0.0%"),
    (42, "Material not in accepted parts", "kg", '=IF(N({c}21)>0,{c}21-{c}22,"")', "#,##0.0"),
    (43, "Energy cost per acceptable part", "$/part", '=IF(AND(N({c}31)>0,N({c}25)>0),{c}32*{c}25,"")', "#,##0.00"),
    (44, "Cost of energy spent on scrap and rework", "$", '=IF(AND(N({c}7)>0,N({c}25)>0),{c}39*{c}25,"")', "#,##0"),
    (45, "Cost of material not in accepted parts", "$", '=IF(AND(N({c}21)>0,N({c}26)>0),{c}42*{c}26,"")', "#,##0"),
    (47, "Change in energy per acceptable part since the first period", "%", None, "+0.0%;-0.0%;0.0%"),
]

EXAMPLE = {   # illustrative numbers only - not measurements from any plant
    "C": ["Month 1", 200, 168, 14, 18, 5200, 2100, 310, 0, 640, 1.0, 1450, 1010, 0.11, 6.5],
    "D": ["Month 2", 210, 185, 12, 13, 5350, 2150, 322, 0, 520, 1.0, 1500, 1120, 0.11, 6.5],
    "E": ["Month 3", 205, 188, 9, 8, 5150, 2080, 315, 0, 380, 0.8, 1460, 1150, 0.11, 6.5],
}


def reference(v):
    """The same arithmetic as the workbook, for one period. v = the 15 inputs in INPUTS order."""
    _, started, first, rew, scrap, proc, aux, therms, mmbtu, e_rew, share, m_in, m_out, p_e, p_m = v
    total = proc + aux + therms * KWH_PER_THERM + mmbtu * KWH_PER_MMBTU
    ok = first + rew
    per_started = (total - e_rew) / started
    e_scrap = scrap * per_started * share
    return {29: started - first - rew - scrap, 30: total, 31: ok, 32: total / ok, 33: per_started, 34: first / started,
            35: ok / started, 36: scrap / started, 37: rew / started, 38: e_scrap, 39: e_scrap + e_rew,
            40: (e_scrap + e_rew) / total, 41: m_out / m_in, 42: m_in - m_out, 43: total / ok * p_e,
            44: (e_scrap + e_rew) * p_e, 45: (m_in - m_out) * p_m}


BOLD = Font(bold=True)
WHITE = Font(bold=True, color="FFFFFF")
HEAD = PatternFill("solid", fgColor="1F3A5F")
SUB = PatternFill("solid", fgColor="DCE6F1")
INPUT = PatternFill("solid", fgColor="FFF8DC")
KEY = PatternFill("solid", fgColor="E2EFDA")
THIN = Side(style="thin", color="BBBBBB")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def sheet(ws, title, example=None):
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = ("Yellow cells are yours to fill in. Everything else is calculated. One column per period; "
                "leave unused columns empty.")
    ws.column_dimensions["A"].width = 68
    ws.column_dimensions["B"].width = 10
    for c in COLS:
        ws.column_dimensions[c].width = 13
    for r, text in HEADS.items():
        ws.cell(r, 1, text)
        big = text.isupper()
        for col in range(1, 3 + PERIODS):
            ws.cell(r, col).fill = HEAD if big else SUB
            ws.cell(r, col).font = WHITE if big else BOLD
    for i, (r, label, unit, kind) in enumerate(INPUTS):
        ws.cell(r, 1, label)
        ws.cell(r, 2, unit)
        for c in COLS:
            cell = ws[f"{c}{r}"]
            cell.fill, cell.border = INPUT, BOX
            if kind == "pct":
                cell.number_format = "0%"
                cell.value = 1
            if kind == "text":
                cell.alignment = Alignment(horizontal="center")
                cell.font = BOLD
            if example and c in example:
                cell.value = example[c][i]
    for r, label, unit, formula, fmt in RESULTS:
        ws.cell(r, 1, label)
        ws.cell(r, 2, unit)
        for n, c in enumerate(COLS):
            cell = ws[f"{c}{r}"]
            cell.border, cell.number_format = BOX, fmt
            if r == 47:
                cell.value = "" if n == 0 else f'=IF(AND(N($C$32)>0,N({c}32)>0),{c}32/$C$32-1,"")'
            else:
                cell.value = formula.format(c=c)
            if r == 32:
                cell.fill, cell.font = KEY, BOLD
        if r == 32:
            ws.cell(r, 1).font = BOLD
            ws.cell(r, 1).fill = ws.cell(r, 2).fill = KEY
    ws.freeze_panes = "C6"


README = [
    ("Energy per Acceptable Part Worksheet", "h"),
    (f"Version {VERSION} - initial public draft. Free to use, copy and change (CC BY 4.0).", ""),
    ("", ""),
    ("What it is for", "b"),
    ("A plant's energy bill is usually divided by the number of parts made. That hides the energy spent on parts that were "
     "scrapped or had to be reworked. This sheet divides the energy by the parts that were actually accepted, and shows how much "
     "of the energy went to scrap and rework.", ""),
    ("", ""),
    ("How to use it", "b"),
    ("1. Open the 'Worksheet' tab. Choose a period (a week, a month, a job, a lot) and use one column for it.", ""),
    ("2. Enter the part counts for that period: started, accepted first time, accepted after rework, scrapped.", ""),
    ("3. Enter the energy used for those parts. Use meter readings where you have them; a careful estimate is better than a blank, "
     "but note which it is. Gas and other fuels are converted to kWh for you.", ""),
    ("4. Enter how much of that energy was spent on rework, if you can separate it. If you cannot, leave it at zero - the result is "
     "then a lower bound on the energy lost to quality problems.", ""),
    ("5. Leave 'share of a part's energy already spent when scrap is found' at 100% if scrap is found at final inspection. "
     "Lower it if scrap is usually caught part-way through.", ""),
    ("6. Read row 32, energy per acceptable part, and row 40, the share of energy that went to scrap and rework. Compare periods.", ""),
    ("", ""),
    ("What it does not do", "b"),
    ("It does not measure anything; it only organises numbers you supply, and it is as good as those numbers.", ""),
    ("It is not an energy audit and does not replace one. It does not claim any saving.", ""),
    ("Comparing two periods is fair only if the product mix, part size and the way energy was measured stayed the same.", ""),
    ("The 'Example' tab uses made-up numbers to show the layout. They describe no real plant.", ""),
    ("", ""),
    ("Formulas", "b"),
    ("Total energy (kWh) = process electricity + auxiliary electricity + therms x 29.3071 + MMBtu x 293.071", ""),
    ("Acceptable parts = accepted at first inspection + accepted after rework", ""),
    ("Energy per acceptable part = total energy / acceptable parts", ""),
    ("Energy per part started, rework excluded = (total energy - rework energy) / parts started", ""),
    ("Energy spent on scrapped parts = parts scrapped x energy per part started x share already spent when scrap is found", ""),
    ("Share of energy to scrap and rework = (energy on scrapped parts + rework energy) / total energy", ""),
    ("First-pass yield = accepted at first inspection / started.   Final yield = acceptable / started.", ""),
    ("Material yield = material in accepted parts / material issued", ""),
    ("", ""),
    ("Problems and suggestions: please open an issue in the public repository this file came from.", ""),
]


def main():
    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    ws.column_dimensions["A"].width = 120
    for i, (text, kind) in enumerate(README, start=1):
        c = ws.cell(i, 1, text)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if kind == "h":
            c.font = Font(bold=True, size=15)
        if kind == "b":
            c.font = BOLD
    sheet(wb.create_sheet("Worksheet"), "Energy per acceptable part")
    sheet(wb.create_sheet("Example"), "Example - made-up numbers, not from any plant", EXAMPLE)
    wb.properties.title = "Energy per Acceptable Part Worksheet"
    wb.properties.creator = "Debasish Adhikary"
    wb.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
