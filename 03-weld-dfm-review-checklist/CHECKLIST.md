# Design-for-Manufacturing Review Checklist for Welded Pressure Components

Version 0.1 (initial public draft). The same list, ready to fill in, is in `Weld_DfM_Review_Checklist_v0.1.xlsx`.

**What this is.** A list of questions for a design review of a welded pressure component (a boiler part, a pressure vessel, a header or a piping spool) before the drawings are released to the shop. Its purpose is to find, on paper, the features that are hard to weld, hard to inspect, or likely to distort, while they are still cheap to change.

**What this is not.** It is not a code compliance check and contains no code limits. The code of construction named in the contract (for example the ASME Boiler and Pressure Vessel Code or ASME B31 piping codes), the manufacturer's quality system, qualified welding procedures and the Authorized Inspector govern. A 'Yes' on every line does not make a design acceptable; a 'No' is a prompt to look, not a finding of non-compliance.

**How to use it.** Fill in the header. Answer each question Yes, No, Open or N/A with the drawing in front of you and, where possible, with someone from welding and someone from quality control in the room. Write the action and the owner next to every No and Open. Close High-priority items before release.

**Status.** Version 0.1 is an initial public draft written from general fabrication practice. It has not yet been revised from field use. Corrections and suggestions are welcome through the public repository.

## A. Joint access and welding position

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| A1 | High | Can the welder reach every joint with the torch or electrode at a workable angle, with room for hands, helmet and a clear line of sight? | A joint that cannot be reached properly is the most common cause of lack of fusion and repair. |
| A2 | High | Where a joint is to be welded from both sides or back-gouged, can the second side be reached? If not, is a one-sided detail deliberately chosen and noted? | A two-sided detail that can only be welded from one side leaves an unsound root. |
| A3 | Medium | Are joints placed so that most welding is flat or horizontal, or can the assembly be turned or positioned to make it so? | Out-of-position welding is slower and has a higher repair rate. |
| A4 | High | Are the last welds made in a confined or closed space identified, with a planned way to make and examine them? | Closing seams are the hardest to weld and inspect, and are often discovered late. |
| A5 | Medium | Is there room for fit-up aids (clamps, strongbacks, alignment dogs) and for removing them afterwards? | Fit-up that cannot be held produces mismatch and uneven root openings. |

## B. Joint design and preparation

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| B1 | High | Is each joint type and preparation shown on the drawing (groove angle, root opening, root face) and covered by a welding procedure the shop is qualified to use? | Details left to the shop vary from job to job; a detail outside the qualified procedures stops the job. |
| B2 | High | Where parts of different thickness are joined, is a transition detail shown? | Abrupt thickness changes concentrate stress and are hard to weld and examine. |
| B3 | Medium | Are weld sizes no larger than the design needs? | Oversized welds add heat, distortion, time and consumables without adding required strength. |
| B4 | High | Are welding symbols complete and unambiguous: side, size, length, contour, shop or field? | An incomplete symbol is settled on the shop floor, not by the designer. |
| B5 | Medium | Have joint details been standardised across the assembly to limit the number of preparations and procedures? | Fewer variations mean fewer set-ups and fewer mistakes. |

## C. Weld layout and spacing

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| C1 | High | Are welds kept clear of each other (seams staggered, nozzles and attachments kept off main seams where practical), and is every unavoidable crossing or close approach flagged for the code check? | Overlapping welds stack heat-affected zones and complicate examination. |
| C2 | High | Are welds kept out of formed regions such as knuckles and tight bends where practical, and flagged where not? | Formed regions are already strained and thinned. |
| C3 | High | Are openings spaced so that their reinforcement and welds do not overlap, and has the layout been referred for the code calculation? | Opening spacing is governed by the code of construction, not by this checklist. |
| C4 | Medium | Are welds attaching lugs, clips, supports and insulation pins to pressure parts detailed, and located away from seams? | Small attachment welds on pressure parts are a frequent source of cracks and rework. |
| C5 | Medium | Are small-bore connections grouped and oriented so each one can be welded and examined? | Closely packed couplings shield one another from the welder and the inspector. |

## D. Distortion and heat

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| D1 | Medium | Where distortion matters, is weld metal balanced about the neutral axis (double-sided preparations, symmetric layout)? | Unbalanced weld shrinkage bows and twists the part. |
| D2 | High | Do critical dimensions and flatness tolerances allow for weld shrinkage, with machining after welding where tolerances are tight? | Tolerances that ignore shrinkage are met only by rework. |
| D3 | Medium | Is a welding sequence, restraint or fixture identified for assemblies prone to distortion (thin shells, long seams, large flanges)? | Sequence chosen at the bench is rarely the one that limits distortion. |
| D4 | High | Where material and thickness may call for preheat, interpass control or post-weld heat treatment, is that identified at the design stage, with furnace size, supports and access for local heating considered? | Heat-treatment needs found after fabrication can require cutting the part apart. |
| D5 | Medium | Are gasket faces, threads and machined surfaces protected from, or finished after, welding and heat treatment? | Spatter, scale and movement ruin finished surfaces. |

## E. Access for examination

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| E1 | High | Can every weld that needs visual examination be seen at the stage when it must be examined, including the root or inside surface where required? | A weld that cannot be seen cannot be accepted. |
| E2 | High | For welds needing radiographic or ultrasonic examination, is there access for the source and film or for the probe scanning surfaces, and is the joint geometry suitable for the method? | Some joint shapes cannot be examined volumetrically at all; that must be known before the detail is fixed. |
| E3 | Medium | For liquid-penetrant or magnetic-particle examination, can the surface be reached and cleaned? | Surface methods need a clean, reachable surface. |
| E4 | High | Are hold points set for welds that later steps will cover or enclose, so they are examined before they are closed in? | Once enclosed, a weld can be examined only by taking the assembly apart. |
| E5 | High | Are examination requirements (method, extent, acceptance standard) stated on the drawing or traveller rather than implied? | Unstated requirements are discovered at final inspection. |

## F. Materials, forming and cutting

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| F1 | High | Can the shop form, roll and weld the chosen materials and thicknesses with qualified procedures and available consumables? | A material the shop is not qualified to weld delays the job by weeks. |
| F2 | Medium | Do bend radii, rolled diameters and plate sizes fit the shop's equipment and the material's limits? | Designs beyond the equipment's range are subcontracted or redesigned late. |
| F3 | Medium | Do flat patterns nest on standard plate sizes, with seams placed to limit scrap and weld length? | Seam placement decides both material waste and the amount of welding. |
| F4 | High | Are joints between dissimilar metals identified, with a specific procedure and filler, and service concerns referred to the responsible engineer? | Dissimilar joints need their own procedure and can fail in service if treated as ordinary. |
| F5 | Medium | Can material identification (heat numbers, marking transfer) be kept after cutting, and is the marking location shown? | Lost traceability can mean scrapping sound material. |

## G. Assembly sequence and handling

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| G1 | High | Has the fabrication sequence been thought through so that no step blocks a later weld, examination or internal installation? | Blocked steps are found only when the part is already welded up. |
| G2 | High | Can internals (tubes, baffles, refractory, linings) be installed and inspected through the openings provided? | Openings sized for service are not always large enough for building. |
| G3 | Medium | Are lifting, turning and support during fabrication considered, and are temporary attachments identified together with their removal and examination? | Temporary attachments leave arc strikes and tears if not planned. |
| G4 | Medium | Does the finished assembly fit the shop doors, cranes, heat-treatment furnace and transport limits? | An assembly that cannot leave the shop must be split with field welds. |
| G5 | Medium | Are field welds kept to a minimum and placed where they can be reached and examined on site? | Field welds are made in worse conditions than shop welds. |

## H. Testing, service and maintenance

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| H1 | High | Are vents, drains and test connections provided so the unit can be filled, vented and drained for the pressure test? | Trapped air and undrained water make the test unsafe or inconclusive. |
| H2 | High | Can the unit be supported under test weight, and can the joints be seen during the test (not painted, insulated or enclosed beforehand)? | Joints must be visible to be checked for leakage. |
| H3 | High | Are inspection openings, manways and handholes provided and reachable for in-service inspection and cleaning? | Equipment that cannot be inspected in service is retired early or runs at risk. |
| H4 | Medium | Can parts that wear or need replacing (gaskets, tubes, burner parts) be removed without cutting pressure welds? | Maintenance that needs welding on pressure parts needs code repairs. |

## I. Drawing communication

| ID | Priority | Review question (Yes is the answer you want) | Why it matters |
|---|---|---|---|
| I1 | Medium | Do the drawings give one clear set of dimensions and datums for layout, with tight tolerances only where function needs them? | Duplicate or chained dimensions produce conflicting parts. |
| I2 | High | Are the code of construction and edition, design conditions, materials and examination stated in the notes, so the shop does not have to infer them? | The shop builds to what is written. |
| I3 | Medium | Are changes since the last shop release marked and listed, with their effect on welding and examination? | Unmarked revisions are built to the old drawing. |
| I4 | Medium | Have welding, fitting and quality-control personnel reviewed the design before release, with their comments recorded? | The people who build and inspect the part see problems the model does not show. |

