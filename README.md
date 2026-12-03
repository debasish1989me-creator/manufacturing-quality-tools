# Manufacturing Quality Tools

Free tools for manufacturers, laboratories and service bureaus who want to find defect risk earlier and to
measure quality the way a plant pays for failure: in scrap, rework and energy per acceptable part.

Everything here is free to use, copy and change. No registration, no data leaves your computer.

| # | Tool | What it does | What you need |
|---|------|--------------|---------------|
| 1 | [Defect-risk indicator evaluation](01-defect-risk-indicator-evaluation/) | Scores a layer-by-layer monitoring signal against a simple fixed-threshold alarm on four measures fixed in advance: detection rate, false alarms per 100 layers, lead time and calibration. | Python 3.9+ (no other packages) |
| 2 | [Energy per acceptable part worksheet](02-energy-per-acceptable-part/) | Turns part counts and energy readings into energy per accepted part, and shows the share of energy spent on scrap and rework. | Excel or any spreadsheet program |
| 3 | [Weld design-for-manufacturing review checklist](03-weld-dfm-review-checklist/) | 43 review questions for welded pressure components, to find features that are hard to weld, hard to inspect or likely to distort before drawings are released. | Excel, or read it as a web page |
| 4 | [Study record kit](04-study-record-kit/) | Keeps a study on public data checkable: a register of every data file with its source and checksum, a data dictionary drafted from the files, and a lock on the written analysis plan so it cannot change after results are seen. | Python 3.9+ (no other packages) |
| 5 | [Reproducible fixed-threshold baseline](05-fixed-threshold-baseline/) | Builds the plain "reading beyond a fixed limit" alarm that a new method must beat, learned from in-control development layers only and frozen in a specification file. | Python 3.9+ (no other packages) |

## Status: version 0.1, an initial public draft

Please read this before relying on anything here.

- **Tool 1 has been tested for arithmetic, not for usefulness.** Its definitions are checked against cases worked
  by hand (`python -m unittest`). It has **not** yet been run on public benchmark measurement data, and no
  result about any real indicator is reported in this repository. The example data are synthetic.
- **Tool 2** only organises numbers you supply. It is not an energy audit and claims no saving.
- **Tools 4 and 5** are likewise tested for arithmetic only (`python -m unittest` in each folder). No data
  register, data dictionary, analysis plan or baseline for real data is included yet.
- **Tool 3** is a list of questions drawn from general fabrication practice. It is **not** a code compliance
  check, contains no code limits, and has not yet been revised from field use.
- No manufacturer or agency has adopted or endorsed these tools.

## How they fit together

They follow one idea. An alarm is worth having only if it catches real problems, does not cry wolf, and comes
early enough to act on (Tool 1). Whether catching problems earlier pays is visible only if energy and material
are counted against the parts that were actually accepted (Tool 2). And many defects are designed in before any
part is made, so the cheapest place to remove them is the design review (Tool 3).

Tools 4, 5 and 1 form one chain for testing a monitoring method honestly: record exactly which public files are
used and fix the analysis plan in writing (Tool 4); build the plain alarm the method has to beat, without looking
at the test builds (Tool 5); then score both on held-out builds with measures fixed in advance (Tool 1).

## Planned next

- Run Tool 1 on public additive-manufacturing benchmark measurement data released by the National Institute of
  Standards and Technology, with the analysis plan posted before the held-out builds are scored, and publish
  the result whether or not the indicator does better than the baseline.
- The data register, data dictionary and locked analysis plan for that study, produced with Tool 4, and the
  frozen baseline specification produced with Tool 5.
- Version 2 of Tools 2 and 3, revised from the problems and suggestions people report.

## Reporting problems

Open an issue in this repository. Every change made in response is recorded in [CHANGELOG.md](CHANGELOG.md).

## Licence and citation

Code is under the [MIT License](LICENSE). The worksheet, the checklist and the documentation are under
[Creative Commons Attribution 4.0](LICENSE-docs.md). To cite, see [CITATION.cff](CITATION.cff).

Author: Debasish Adhikary, M.E. This is independent work carried out on the author's own time. It uses no
employer or customer data and is not a product of any employer.
