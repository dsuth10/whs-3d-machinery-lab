# Toyota 8FG25 Australian modelling reference

*Prepared 12 December 2026. Research window: 12 December 2026, 4:00:44–4:05:16 pm AEST (Brisbane). This is a source index and modelling brief, not a licensed image pack. No source images or files have been copied into this repository.*

## Target variant

**Recommended reference target: Australian Toyota 32-8FG25, 2.5 t, 4Y petrol/LPG dual fuel, 8-Series four-wheel counterbalance forklift.** TMHA’s Australian customer story identifies a 32-8FG25 and says that specific truck runs LPG and gasoline. The story photo/caption is an Australian example of the exact nominal model. [TMHA: ClarkSolutions’ 32-8FG25](https://www.toyotamaterialhandling.com.au/press-room/2024/clarksolutions-uses-toyota-material-handling-to-help-expand-business/)

The 2024 Toyota catalogue gives specifications under the broader 8FG25 model code; it does not identify the Australian customer truck’s full build code, mast, tyre option or attachments. Use the catalogue’s 8FG25 column for baseline dimensions, and use the 32-8FG25 story only for the dual-fuel Australian variant. Toyota’s Australian range page separates the 1.0–3.5 t 8-Series four-wheel forklift from the 2.0–3.25 t petrol/LPG **cushion-tyre** model. Do not substitute the cushion-tyre 8FGK25 for the conventional 8FG25 target. [TMHA engine counterbalance range](https://www.toyotamaterialhandling.com.au/products/engine-counterbalance/)

The `32-` prefix appears in Toyota Australia’s example, but the reviewed public source does not explain all code differences. Do not infer that an unverified `30-8FG25` and `32-8FG25` are geometrically interchangeable.

## Verified dimensions and configuration

Toyota’s 8-page [8FG/8FD catalogue, Cat. 8FG/8FD10-35(E)2404](https://www.toyotamaterialhandling.com.au/media/ifjlxsxm/catalog-8fg_8fd10-35_e_2404.pdf), is the main dimensional source. The table and the top/side dimension diagram are on **PDF p. 1** (printed page not numbered). Use the 8FG25 column, not the adjacent 8FGK25 column.

| Reference | 8FG25 value | Modelling note |
|---|---:|---|
| Rated capacity / load centre | 2,500 kg / 500 mm | Rated configuration descriptor; not a physical dimension. |
| Overall width | 1,150 mm | Diagram dimension A. |
| Outside turning radius | 2,280 mm | Diagram dimension B; not the overall vehicle length. |
| Overhead guard height | 2,110 mm | Diagram dimension C. |
| Length to fork face | 2,620 mm | Diagram dimension D; forks extend beyond the fork-face reference. Do not call this overall length. |
| Engine | Toyota 4Y petrol; 2,237 cc; 40 kW at 2,400 rpm; 162 N·m at 1,800 rpm | The Australian 32-8FG25 story specifies LPG and gasoline dual fuel for its individual truck. The catalogue calls the engine gasoline and does not give LPG equipment dimensions. |

The same catalogue distinguishes the similar **8FGK25 cushion-tyre** model: 1,155 mm wide, 2,090 mm outside turning radius, 2,085 mm guard height and 2,420 mm length to fork face. These are not the 8FG25 baseline. Catalogue dimensions may vary with market/build; Toyota says availability/specifications are market-dependent and photos may be enhanced or vary in colour. [Catalogue PDF, p. 1](https://www.toyotamaterialhandling.com.au/media/ifjlxsxm/catalog-8fg_8fd10-35_e_2404.pdf#page=1)

**Existing-pack reconciliation:** [au-heavy-machinery-3d-whs-research-pack.md](../../au-heavy-machinery-3d-whs-research-pack.md) cites a third-party-hosted Nov 2008 Toyota sheet for mast heights, fork size/spread, wheelbase, tyres, tread and operating weight, and mentions 2,635 mm length to fork face. The current Toyota Australia catalogue gives **2,620 mm** for 8FG25. Prefer the manufacturer’s 2,620 mm figure for this baseline. The other detailed measurements from the 2008 sheet are not verified by the official sources in this reference; keep them out of the model specification until TMHA supplies a matching build sheet.

## Visual references and views

| Source and page | What it supports | Limit |
|---|---|---|
| [Toyota 8FG/8FD catalogue, PDF p. 1](https://www.toyotamaterialhandling.com.au/media/ifjlxsxm/catalog-8fg_8fd10-35_e_2404.pdf#page=1) | Dimension diagrams: top and side; front width, turning radius, guard height and length to fork face. | Line drawing is for the family; not a component-level engineering drawing. |
| [Toyota 8FG/8FD catalogue, PDF p. 2](https://www.toyotamaterialhandling.com.au/media/ifjlxsxm/catalog-8fg_8fd10-35_e_2404.pdf#page=2) | Toyota 8-Series product photos, including a `25` model marking; useful rear/side three-quarter and side appearance. | Global-family marketing images; not evidence of the exact Australian fuel bottle, tyre, mast or option fitment. |
| [TMHA Torque, “Toyota forklifts lift observatory to new heights”, magazine p. 7](https://www.toyotamaterialhandling.com.au/torque/2016/summer/files/assets/common/downloads/publication.pdf#page=4) | Australian 8FG25 with orange body, dark/black guard, mast and forks; three-quarter outdoor context. Article identifies it as a 2.5 t 8FG25. | One view, with people and another machine in frame; older individual unit. Use for identity and broad appearance, not dimensions. |
| [TMHA ClarkSolutions story, 2024](https://www.toyotamaterialhandling.com.au/press-room/2024/clarksolutions-uses-toyota-material-handling-to-help-expand-business/) | Australian 32-8FG25 dual-fuel identification, SAS reference and a company photo. | One configured customer truck; accessories and branding may be customer-specific. |
| [TMHA 8-Series product range](https://www.toyotamaterialhandling.com.au/products/engine-counterbalance/) | Current Australian product-family separation: four-wheel 8-Series versus cushion-tyre 8-Series. | Range page is not a dimensioned 8FG25 datasheet. |

**Colour:** Toyota’s catalogue photograph and Australian press images show orange body/counterweight panels with dark grey/blue or black chassis/overhead guard, black tyres and a dark mast/forks. Treat those as photographed appearance only. The catalogue expressly warns that print/photo colour may differ and some photos may be enhanced. No official paint code, RGB/hex value or material finish was found. Match by visual judgement only and record the values as an authoring assumption, not Toyota colour data.

**Useful component and layout cues:** catalogue PDF p. 2 shows the operator compartment, guard, mast, forks, rear counterweight and tyres. PDF p. 3 depicts entry step/assist grip, operator seat and visibility relationships; it states the ORS seat adjusts 150 mm fore/aft. PDF p. 4 shows steering/controls and optional mini-lever/joystick layouts. PDF p. 5 illustrates SAS/OPS and safety functions. These pages inform shape and placement, but they do not dimension those components; features vary by market and option. [Catalogue, pp. 2–5](https://www.toyotamaterialhandling.com.au/media/ifjlxsxm/catalog-8fg_8fd10-35_e_2404.pdf#page=2)

## Missing manufacturer data

No exact Australian 32-8FG25 engineering drawing, CAD, GLB, operator’s manual, bill of materials or multi-view ortho pack was located in the checked official pages. No verified component dimensions were found for the mast stages/rails, forks and fork spread, wheelbase, axle tread, tyres, seat, steering axle, LPG bottle/bracket, cylinders, guard bar spacing or counterweight profile. Toyota’s Australian customer story describes a separate 8FG25 with a 5.5 m mast, demonstrating that mast choice is build-specific; do not use that as the target’s default mast height. [TMHA 2026 mast example](https://www.toyotamaterialhandling.com.au/press-room/2026/toyota-forklifts-reliability-helps-drive-success-for-garage-door-solutions/)

Request the serial/build-code-specific technical sheet and permissioned orthographic images from TMHA before claiming exact detailed dimensions or a manufacturer-accurate mast/fuel system. Until then, mark the mast, tyres, seat, LPG bottle, hoses and all unmeasured proportions as **assumptions** and keep them editable.

## Explicit modelling assumptions

- Base silhouette follows the 8FG25 (not 8FGK25) side and top proportions in the 2024 catalogue.
- For the Australian demonstration, depict a 32-8FG25 petrol/LPG truck. A rear LPG bottle is plausible for this dual-fuel configuration, but its size, bracket, orientation and exact position are **not specified** in the sources reviewed.
- Use a conventional mast/fork arrangement and unladen nominal fork position as an illustrative baseline only. Mast type/height, fork dimensions/spread, guard details, tyres and all attachments need a build sheet or remain declared assumptions.
- Use orange, dark grey/black and black as appearance cues from Toyota photographs, not a measured or licensed colour palette.
- Do not add customer logos, people, serial plates or legible decals from the reference photos. Keep trademark and safety-label geometry generic unless Toyota authorises its reproduction.

## Copyright and use limits

TMHA’s [Conditions of Use, section 2](https://www.toyotamaterialhandling.com.au/conditions-of-use/) permits viewing/downloading directly accessible information and printing pages for personal, non-commercial use. It reserves rights and prohibits copying, republishing, distribution, adaptation or upload of site content without prior written permission (and any other rights-holder permission). The catalogue also states “All rights reserved by Toyota Industries Corporation” (PDF p. 1). This file therefore contains source links and paraphrased facts only; it embeds no Toyota photos, brochure pages or other copyrighted uploads. Obtain written permission before putting source images, Toyota logos/decals or adapted Toyota marketing artwork into a shared/public test pack or model deliverable.

## Source-use checklist for modelling handover

1. Start from the catalogue’s 8FG25 column and p. 1 diagrams; never copy adjacent 8FGK25 figures.
2. Use the Australian 32-8FG25 story only to establish the local dual-fuel variant and visual context; do not lift the image into the repository.
3. Keep known measurements and assumptions in separate fields/notes in the eventual model brief. Record that only width, outside turning radius, overhead guard height and length-to-fork-face are manufacturer-verified here.
4. Treat the result as an original representative model until Toyota provides exact build data and written content permissions. Safety-critical geometry, controls, decals and any teaching claim need separate verification against the target truck’s own documentation.

