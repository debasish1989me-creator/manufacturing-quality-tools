"""Builds Weld_DfM_Review_Checklist_v0.1.xlsx and CHECKLIST.md from the list below (requires openpyxl)."""
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

VERSION = "0.1"
HERE = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(HERE, f"Weld_DfM_Review_Checklist_v{VERSION}.xlsx")
MD = os.path.join(HERE, "CHECKLIST.md")
H, M = "High", "Medium"

# Every question is written so that "Yes" is the answer you want.
AREAS = [
 ("A", "Joint access and welding position", [
  (H, "Can the welder reach every joint with the torch or electrode at a workable angle, with room for hands, helmet and a clear line of sight?",
      "A joint that cannot be reached properly is the most common cause of lack of fusion and repair."),
  (H, "Where a joint is to be welded from both sides or back-gouged, can the second side be reached? If not, is a one-sided detail deliberately chosen and noted?",
      "A two-sided detail that can only be welded from one side leaves an unsound root."),
  (M, "Are joints placed so that most welding is flat or horizontal, or can the assembly be turned or positioned to make it so?",
      "Out-of-position welding is slower and has a higher repair rate."),
  (H, "Are the last welds made in a confined or closed space identified, with a planned way to make and examine them?",
      "Closing seams are the hardest to weld and inspect, and are often discovered late."),
  (M, "Is there room for fit-up aids (clamps, strongbacks, alignment dogs) and for removing them afterwards?",
      "Fit-up that cannot be held produces mismatch and uneven root openings."),
 ]),
 ("B", "Joint design and preparation", [
  (H, "Is each joint type and preparation shown on the drawing (groove angle, root opening, root face) and covered by a welding procedure the shop is qualified to use?",
      "Details left to the shop vary from job to job; a detail outside the qualified procedures stops the job."),
  (H, "Where parts of different thickness are joined, is a transition detail shown?",
      "Abrupt thickness changes concentrate stress and are hard to weld and examine."),
  (M, "Are weld sizes no larger than the design needs?",
      "Oversized welds add heat, distortion, time and consumables without adding required strength."),
  (H, "Are welding symbols complete and unambiguous: side, size, length, contour, shop or field?",
      "An incomplete symbol is settled on the shop floor, not by the designer."),
  (M, "Have joint details been standardised across the assembly to limit the number of preparations and procedures?",
      "Fewer variations mean fewer set-ups and fewer mistakes."),
 ]),
 ("C", "Weld layout and spacing", [
  (H, "Are welds kept clear of each other (seams staggered, nozzles and attachments kept off main seams where practical), and is every unavoidable crossing or close approach flagged for the code check?",
      "Overlapping welds stack heat-affected zones and complicate examination."),
  (H, "Are welds kept out of formed regions such as knuckles and tight bends where practical, and flagged where not?",
      "Formed regions are already strained and thinned."),
  (H, "Are openings spaced so that their reinforcement and welds do not overlap, and has the layout been referred for the code calculation?",
      "Opening spacing is governed by the code of construction, not by this checklist."),
  (M, "Are welds attaching lugs, clips, supports and insulation pins to pressure parts detailed, and located away from seams?",
      "Small attachment welds on pressure parts are a frequent source of cracks and rework."),
  (M, "Are small-bore connections grouped and oriented so each one can be welded and examined?",
      "Closely packed couplings shield one another from the welder and the inspector."),
 ]),
 ("D", "Distortion and heat", [
  (M, "Where distortion matters, is weld metal balanced about the neutral axis (double-sided preparations, symmetric layout)?",
      "Unbalanced weld shrinkage bows and twists the part."),
  (H, "Do critical dimensions and flatness tolerances allow for weld shrinkage, with machining after welding where tolerances are tight?",
      "Tolerances that ignore shrinkage are met only by rework."),
  (M, "Is a welding sequence, restraint or fixture identified for assemblies prone to distortion (thin shells, long seams, large flanges)?",
      "Sequence chosen at the bench is rarely the one that limits distortion."),
  (H, "Where material and thickness may call for preheat, interpass control or post-weld heat treatment, is that identified at the design stage, with furnace size, supports and access for local heating considered?",
      "Heat-treatment needs found after fabrication can require cutting the part apart."),
  (M, "Are gasket faces, threads and machined surfaces protected from, or finished after, welding and heat treatment?",
      "Spatter, scale and movement ruin finished surfaces."),
 ]),
 ("E", "Access for examination", [
  (H, "Can every weld that needs visual examination be seen at the stage when it must be examined, including the root or inside surface where required?",
      "A weld that cannot be seen cannot be accepted."),
  (H, "For welds needing radiographic or ultrasonic examination, is there access for the source and film or for the probe scanning surfaces, and is the joint geometry suitable for the method?",
      "Some joint shapes cannot be examined volumetrically at all; that must be known before the detail is fixed."),
  (M, "For liquid-penetrant or magnetic-particle examination, can the surface be reached and cleaned?",
      "Surface methods need a clean, reachable surface."),
  (H, "Are hold points set for welds that later steps will cover or enclose, so they are examined before they are closed in?",
      "Once enclosed, a weld can be examined only by taking the assembly apart."),
  (H, "Are examination requirements (method, extent, acceptance standard) stated on the drawing or traveller rather than implied?",
      "Unstated requirements are discovered at final inspection."),
 ]),
 ("F", "Materials, forming and cutting", [
  (H, "Can the shop form, roll and weld the chosen materials and thicknesses with qualified procedures and available consumables?",
      "A material the shop is not qualified to weld delays the job by weeks."),
  (M, "Do bend radii, rolled diameters and plate sizes fit the shop's equipment and the material's limits?",
      "Designs beyond the equipment's range are subcontracted or redesigned late."),
  (M, "Do flat patterns nest on standard plate sizes, with seams placed to limit scrap and weld length?",
      "Seam placement decides both material waste and the amount of welding."),
  (H, "Are joints between dissimilar metals identified, with a specific procedure and filler, and service concerns referred to the responsible engineer?",
      "Dissimilar joints need their own procedure and can fail in service if treated as ordinary."),
  (M, "Can material identification (heat numbers, marking transfer) be kept after cutting, and is the marking location shown?",
      "Lost traceability can mean scrapping sound material."),
 ]),
 ("G", "Assembly sequence and handling", [
  (H, "Has the fabrication sequence been thought through so that no step blocks a later weld, examination or internal installation?",
      "Blocked steps are found only when the part is already welded up."),
  (H, "Can internals (tubes, baffles, refractory, linings) be installed and inspected through the openings provided?",
      "Openings sized for service are not always large enough for building."),
  (M, "Are lifting, turning and support during fabrication considered, and are temporary attachments identified together with their removal and examination?",
      "Temporary attachments leave arc strikes and tears if not planned."),
  (M, "Does the finished assembly fit the shop doors, cranes, heat-treatment furnace and transport limits?",
      "An assembly that cannot leave the shop must be split with field welds."),
  (M, "Are field welds kept to a minimum and placed where they can be reached and examined on site?",
      "Field welds are made in worse conditions than shop welds."),
 ]),
 ("H", "Testing, service and maintenance", [
  (H, "Are vents, drains and test connections provided so the unit can be filled, vented and drained for the pressure test?",
      "Trapped air and undrained water make the test unsafe or inconclusive."),
  (H, "Can the unit be supported under test weight, and can the joints be seen during the test (not painted, insulated or enclosed beforehand)?",
      "Joints must be visible to be checked for leakage."),
  (H, "Are inspection openings, manways and handholes provided and reachable for in-service inspection and cleaning?",
      "Equipment that cannot be inspected in service is retired early or runs at risk."),
  (M, "Can parts that wear or need replacing (gaskets, tubes, burner parts) be removed without cutting pressure welds?",
      "Maintenance that needs welding on pressure parts needs code repairs."),
 ]),
 ("I", "Drawing communication", [
  (M, "Do the drawings give one clear set of dimensions and datums for layout, with tight tolerances only where function needs them?",
      "Duplicate or chained dimensions produce conflicting parts."),
  (H, "Are the code of construction and edition, design conditions, materials and examination stated in the notes, so the shop does not have to infer them?",
      "The shop builds to what is written."),
  (M, "Are changes since the last shop release marked and listed, with their effect on welding and examination?",
      "Unmarked revisions are built to the old drawing."),
  (M, "Have welding, fitting and quality-control personnel reviewed the design before release, with their comments recorded?",
      "The people who build and inspect the part see problems the model does not show."),
 ]),
]

SCOPE = [
    "What this is. A list of questions for a design review of a welded pressure component (a boiler part, a pressure vessel, "
    "a header or a piping spool) before the drawings are released to the shop. Its purpose is to find, on paper, the features "
    "that are hard to weld, hard to inspect, or likely to distort, while they are still cheap to change.",
    "What this is not. It is not a code compliance check and contains no code limits. The code of construction named in the "
    "contract (for example the ASME Boiler and Pressure Vessel Code or ASME B31 piping codes), the manufacturer's quality "
    "system, qualified welding procedures and the Authorized Inspector govern. A 'Yes' on every line does not make a design "
    "acceptable; a 'No' is a prompt to look, not a finding of non-compliance.",
    "How to use it. Fill in the header. Answer each question Yes, No, Open or N/A with the drawing in front of you and, "
    "where possible, with someone from welding and someone from quality control in the room. Write the action and the owner "
    "next to every No and Open. Close High-priority items before release.",
    "Status. Version 0.1 is an initial public draft written from general fabrication practice. It has not yet been "
    "revised from field use. Corrections and suggestions are welcome through the public repository.",
]

BOLD = Font(bold=True)
WHITE = Font(bold=True, color="FFFFFF")
HEAD = PatternFill("solid", fgColor="1F3A5F")
SUB = PatternFill("solid", fgColor="DCE6F1")
INPUT = PatternFill("solid", fgColor="FFF8DC")
THIN = Side(style="thin", color="BBBBBB")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")


def main():
    wb = Workbook()
    rm = wb.active
    rm.title = "Read me"
    rm.column_dimensions["A"].width = 120
    rm["A1"] = "Design-for-Manufacturing Review Checklist for Welded Pressure Components"
    rm["A1"].font = Font(bold=True, size=15)
    rm["A2"] = f"Version {VERSION} - initial public draft. Free to use, copy and change (CC BY 4.0)."
    for i, text in enumerate(SCOPE, start=4):
        rm.cell(i, 1, text).alignment = WRAP
        rm.row_dimensions[i].height = 62

    ws = wb.create_sheet("Review")
    for col, w in zip("ABCDEFGH", (7, 62, 44, 10, 11, 40, 16, 13)):
        ws.column_dimensions[col].width = w
    ws["A1"] = "Weld DfM review"
    ws["A1"].font = Font(bold=True, size=14)
    for r, label in enumerate(("Job / component", "Drawing no. and revision", "Code of construction (from contract)", "Reviewers", "Date"), start=2):
        ws.cell(r, 1, label).font = BOLD
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
        ws.cell(r, 3).fill = INPUT
    head = 8
    for c, t in enumerate(("ID", "Review question (Yes is the answer you want)", "Why it matters", "Priority", "Answer", "Comment / action", "Owner", "Closed (date)"), start=1):
        cell = ws.cell(head, c, t)
        cell.fill, cell.font, cell.alignment, cell.border = HEAD, WHITE, WRAP, BOX
    dv = DataValidation(type="list", formula1='"Yes,No,Open,N/A"', allow_blank=True)
    ws.add_data_validation(dv)
    r = head + 1
    first = r
    for code, area, items in AREAS:
        ws.cell(r, 1, code).font = BOLD
        ws.cell(r, 2, area).font = BOLD
        for c in range(1, 9):
            ws.cell(r, c).fill = SUB
        r += 1
        for n, (prio, q, why) in enumerate(items, start=1):
            for c, v in enumerate((f"{code}{n}", q, why, prio), start=1):
                cell = ws.cell(r, c, v)
                cell.alignment, cell.border = WRAP, BOX
            for c in (5, 6, 7, 8):
                ws.cell(r, c).fill, ws.cell(r, c).border, ws.cell(r, c).alignment = INPUT, BOX, WRAP
            dv.add(ws.cell(r, 5))
            r += 1
    last = r - 1
    ws.freeze_panes = ws.cell(head + 1, 3)
    ws.print_title_rows = f"{head}:{head}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    sm = wb.create_sheet("Summary")
    sm.column_dimensions["A"].width = 58
    sm.column_dimensions["B"].width = 12
    sm["A1"] = "Summary (calculated from the Review tab)"
    sm["A1"].font = Font(bold=True, size=14)
    rng_a, rng_p, rng_q = f"Review!$E${first}:$E${last}", f"Review!$D${first}:$D${last}", f"Review!$A${first}:$A${last}"
    total = sum(len(items) for _, _, items in AREAS)
    rows = [("Questions in the checklist", total),
            ("Answered", f'=COUNTIF({rng_a},"Yes")+COUNTIF({rng_a},"No")+COUNTIF({rng_a},"Open")+COUNTIF({rng_a},"N/A")'),
            ("Not yet answered", "=B3-B4"),
            ("Yes", f'=COUNTIF({rng_a},"Yes")'), ("No", f'=COUNTIF({rng_a},"No")'),
            ("Open", f'=COUNTIF({rng_a},"Open")'), ("N/A", f'=COUNTIF({rng_a},"N/A")'),
            ("High-priority questions answered No or Open", f'=COUNTIFS({rng_p},"High",{rng_a},"No")+COUNTIFS({rng_p},"High",{rng_a},"Open")'),
            ("High-priority questions not yet answered", f'=COUNTIF({rng_p},"High")-COUNTIFS({rng_p},"High",{rng_a},"Yes")-COUNTIFS({rng_p},"High",{rng_a},"No")-COUNTIFS({rng_p},"High",{rng_a},"Open")-COUNTIFS({rng_p},"High",{rng_a},"N/A")')]
    for i, (k, v) in enumerate(rows, start=3):
        sm.cell(i, 1, k).border = BOX
        sm.cell(i, 2, v).border = BOX
    sm["A13"] = "No overall score is given on purpose: one unresolved High-priority item can matter more than forty Yes answers."
    sm["A13"].alignment = WRAP
    sm["A14"] = "This summary counts answers. It is not a statement that the design meets any code."
    wb.properties.title = "Weld DfM Review Checklist"
    wb.properties.creator = "Debasish Adhikary"
    wb.save(XLSX)

    with open(MD, "w", encoding="utf-8") as f:
        f.write(f"# Design-for-Manufacturing Review Checklist for Welded Pressure Components\n\nVersion {VERSION} (initial public draft). "
                f"The same list, ready to fill in, is in `Weld_DfM_Review_Checklist_v{VERSION}.xlsx`.\n\n")
        for text in SCOPE:
            head_, rest = text.split(". ", 1)
            f.write(f"**{head_}.** {rest}\n\n")
        for code, area, items in AREAS:
            f.write(f"## {code}. {area}\n\n| ID | Priority | Review question (Yes is the answer you want) | Why it matters |\n|---|---|---|---|\n")
            for n, (prio, q, why) in enumerate(items, start=1):
                f.write(f"| {code}{n} | {prio} | {q} | {why} |\n")
            f.write("\n")
    print("wrote", XLSX, "and", MD, "|", total, "questions,", sum(1 for _, _, it in AREAS for p, _, _ in it if p == H), "high priority")


if __name__ == "__main__":
    main()
