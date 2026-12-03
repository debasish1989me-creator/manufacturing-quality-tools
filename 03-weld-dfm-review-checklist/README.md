# Tool 3: Design-for-manufacturing review checklist for welded pressure components

**Download:** `Weld_DfM_Review_Checklist_v0.1.xlsx`, or read the questions in [CHECKLIST.md](CHECKLIST.md).

Forty-three review questions, in nine groups, for a design review of a welded pressure component (a boiler
part, a pressure vessel, a header, a piping spool) **before** drawings are released to the shop. The aim is to
find on paper the features that are hard to weld, hard to inspect or likely to distort, while they are cheap to change.

| Group | Questions |
|---|---|
| A. Joint access and welding position | 5 |
| B. Joint design and preparation | 5 |
| C. Weld layout and spacing | 5 |
| D. Distortion and heat | 5 |
| E. Access for examination | 5 |
| F. Materials, forming and cutting | 5 |
| G. Assembly sequence and handling | 5 |
| H. Testing, service and maintenance | 4 |
| I. Drawing communication | 4 |

Each question is written so that **Yes** is the answer you want, comes with one line on why it matters, and is
marked High or Medium priority. The workbook has an answer list (Yes / No / Open / N/A), space for the action
and its owner, and a summary tab that counts answers and the High-priority items still unresolved.

## This is not a code check

The checklist contains no code limits and does not replace any. The code of construction named in the contract
(for example the ASME Boiler and Pressure Vessel Code or the ASME B31 piping codes), the manufacturer's quality
system, qualified welding procedures and the Authorized Inspector govern. A Yes on every line does not make a
design acceptable, and a No is a prompt to look, not a finding of non-compliance.

No overall score is given, on purpose: one unresolved High-priority item can matter more than forty Yes answers.

## Status

Version 0.1 is an initial public draft written from general fabrication practice, using generic rules only and no
employer's designs. It has not yet been revised from field use. If a question is wrong, unclear or missing for
your kind of work, please open an issue.

`build_checklist.py` rebuilds both the workbook and `CHECKLIST.md` from one list, so they cannot drift apart.
