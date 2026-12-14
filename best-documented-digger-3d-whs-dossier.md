# Best-documented digger for a 3D WHS hotspot model: Kubota KX080-4 (8-tonne tracked excavator)

*Prepared for Douglas Sutherland, 12 December 2026 (Brisbane time). Researcher: Dossier.*

## Question / source

Douglas asked for a specific digger that has "lots of really good data" so the school's AI and ComfyUI workflow can build an accurate, manipulatable 3D model with clickable safety hotspots. It should look impressive. Joshua relayed the brief, which set four pillars of public data:

1. an official spec sheet with dimensional drawings;
2. a public OEM operator's or safety manual;
3. an open-licensed 3D model (CC0, CC BY, CC BY-SA, or free official CAD/BIM) of the exact model;
4. open-licensed multi-angle photos of the exact model.

The earlier pack (au-heavy-machinery-3d-whs-research-pack.md) found no open 3D model for any of six machines and only one public operator's manual (Kubota U55-4). This dossier screens other diggers and picks one hero.

**How I worked.** I used Sketchfab's public API, the Wikimedia Commons API, manufacturer pages, and the PDFs themselves. I downloaded and read the Kubota KX080-4 manual and US brochure, and I looked at the manual's decal and parts pages as images. All cited URLs returned HTTP 200 on 12 Dec 2026 (see the Evidence section for what each supports). I did not run any 3D reconstruction.

## Executive summary

**Hero pick: Kubota KX080-4** (8.3 t class, V3307 engine, dozer blade, cab). It is not a perfect four-for-four. Nothing I found is. But it is the best-documented machine I screened on the pillars that matter most for WHS hotspots and visual accuracy.

- **Manual (strong).** Kubota's own US operator's manual for the KX080-4 is downloadable from Kubota's Brandfolder CDN (138 pages, part RD828-8121-8). It includes a labelled line drawing of every major component (arm, bucket links, cylinders, dozer, cab, track) and full-page, part-numbered safety decals, including the overhead-electric-wires DANGER decal.
- **Photos (strong).** Three CC0 photos of an exact KX080-4 (by W.carter, Sweden) and five CC BY-SA 4.0 photos of KX080-4 or its direct variants, up to 6000 × 4000 px. They are casual site photos, not a turntable set.
- **Spec and drawings (good, with a gap).** The manual has a technical data table. The US brochure (KX080-4 Super Series 2) has plan and side dimensions. The EU brochure for the KX080-4α2 has a working-range drawing and lift tables. I could read its text but could not download the PDF to inspect the drawing itself.
- **Open 3D (the gap).** No open or downloadable 3D model of any KX080 exists on Sketchfab, and I found no Kubota CAD or BIM download. The only exact-model open mesh among my candidates is for a different machine, the Hyundai R235LCR-9A (CC BY photoscan).

**Runners-up:** Hyundai R235LCR-9A (the only exact-model open 3D mesh, but no open photos and a third-party-hosted manual) and Cat 320 Next Generation (best Australian spec sheet and a full OEM manual, but only a sibling 3D model).

**Key caution for the 3D goal.** A photoscan is one fused, un-rigged mesh. A "manipulatable" model with moving boom, arm, bucket and swing needs a separate, articulated build. For that, the KX080-4's manual drawings and photos are more useful than a scan.

## Findings

### 1. Candidate screen

I screened Kubota (KX080-4, U55-4, KX057-4), Cat 320, Hyundai R235LCR-9A, Komatsu PC210LC, Volvo EC220E, JCB 3CX and Liebherr R 926. Three went to a full check.

| Pillar | **Kubota KX080-4 (hero)** | Hyundai R235LCR-9A | Cat 320 Next Gen (320/323) |
|---|---|---|---|
| Size and look | 8.3 t, dozer blade, cab. Common compact-plus class | 23 t crawler. Most imposing | About 22.6 t (49,800 lb per Cat's page). Iconic, very common in Australia |
| 1. Spec sheet and drawings | Technical data in manual (exact model). US brochure has plan and side dimensions (Super Series 2 variant). EU brochure has working range and lift tables (α2 variant) | Brochure with "Dimensions & Working Range" (hosted by a third party). Manual has Specifications, Working range, Lifting capacities, Dimension and weight sections | Official Cat Australia product page and Australian/NZ technical specification (AEXQ3763-01). I confirmed only that the files load and the page headline numbers; I did not read the drawings |
| 2. Public OEM manual | **Yes, OEM-hosted** (Kubota Brandfolder). 138 pp., decal pages, parts drawing | Full 213-page Hyundai manual, but hosted by an aftermarket parts reseller, not Hyundai | Full 530-page Cat manual (M0068104-12, Nov 2020), hosted by an Australian hire company, not Cat. Cat's own site offers previews and sales |
| 3. Open 3D | **None found for KX080.** A Kubota photoscan (CC BY) exists but the model is not identified | **Exact model.** Photoscan, CC BY, 1.5 M triangles (raw scan, not rigged) | Sibling only. "caterpillar 320 dl" (CC BY, 970 k triangles, 2018) is an older 320D L, with no provenance notes |
| 4. Open photos | **8 verified** (3 CC0, 5 CC BY-SA 4.0) | **None found** on Commons in three searches | Commons has a Caterpillar 320 category (about 30 files). I did not verify generation or licences |
| Verdict | Best on manual + photos + WHS content. Missing 3D | Best if you want a real mesh as a starting point. Weak on photos and manual provenance | Best Australian spec and manual. Weak on open 3D and photos |

**Screened out:**

- **Komatsu PC210LC.** Commons has CC0 and CC BY-SA 2.0 photos, but I did not look for a public manual or a 3D model, so it is untested.
- **Kubota U55-4.** Already covered in the earlier pack, with a manual but no 3D.
- **Volvo EC220E and Liebherr R 926.** Nothing downloadable on Sketchfab and no Commons photos found.
- **JCB 3CX.** A backhoe loader with a CC BY student model on Sketchfab (Kyle Burton, 2019). I did not check its fidelity or manual.

Many Sketchfab "excavator" models are CC BY, but most are generic, game-style or of unknown make. I excluded them and flagged the non-commercial ones (for example "KUBOTA KX161-3 MIDI EXCAVATOR", CC BY-NC, 2.9 M triangles).

### 2. Hero data pack: Kubota KX080-4

**Naming caution.** The KX080-4 family has several variants, and the sources I found cover different ones:

| Source | Variant | Notes |
|---|---|---|
| Operator's manual | KX080-4 (engine V3307-CR-TE4) | Exact-model manual. US edition |
| US brochure (Cat. No. 8922-01-US, ©2019) | KX080-4 Super Series 2 (S2), engine V3307-CR-TE5 | Newer emissions variant; weights and some dimensions differ slightly |
| EU brochure | KX080-4α2 | Includes working range and lifting capacity. A direct sibling, not the same text as the manual |

#### 2a. Specifications and drawings

Values below are from the **operator's manual technical data table** (exact KX080-4) unless marked.

| Item | Value | Source |
|---|---|---|
| Operating weight (with operator) | Cab, rubber tracks 8,290 kg; steel 450 mm 8,340 kg; steel 600 mm 8,470 kg. Angle-blade cab: rubber 8,680 kg; steel 450 mm 8,730 kg | Manual p. 2 |
| Engine | Kubota V3307-CR-TE4, water-cooled 4-cylinder diesel, 3,331 cc; 49.7 kW gross (66.6 hp), 46.5 kW net (62.3 hp) at 2,000 rpm; low idle 1,000 rpm | Manual p. 2 |
| Swing speed | 9.5 rpm | Manual p. 2 |
| Travel speed | 4.9 km/h fast, 2.7 km/h slow | Manual p. 2 |
| Allowable slopes | Climbing 36% (20°); crossing 27% (15°) | Manual p. 2 and safe operation p. -3 |
| Dozer blade | 2,200 × 500 mm (angle blade 2,200 × 510 mm; angle ±25°, 0.44 rad) | Manual p. 2 |
| Boom swing angle | Left 70° (1.22 rad), right 60° (1.05 rad) | Manual p. 2 |
| Auxiliary circuit | 100 L/min theoretical, 20.6 MPa | Manual p. 2 |
| Fuel tank | 115 L | Manual p. 2 |
| Ground pressure (with operator) | 28.1–38.6 kPa depending on track (36.0 kPa for the rubber-track cab) | Manual p. 2 |
| Overall length / height / width | 6,450 / 2,540 / 2,200 mm | US brochure, S2 variant |
| Min. ground clearance; tumbler distance; crawler length | 355 mm; 2,300 mm; 2,900 mm | US brochure, S2 variant |
| Min. front swivel radius with boom swing (L/R) | 2,050 / 2,380 mm | EU brochure, α2 variant |
| Max digging force | Arm 38.1 kN (3,880 kgf); bucket 65.2 kN (6,650 kgf) | EU brochure, α2 variant |
| Lift capacity | Tables by lift-point height and radius, over-front and over-side, blade up/down, for 1,750 mm and 2,100 mm arms | EU brochure, α2 variant. Decal RD819-5749-2 in the manual carries a load chart |

**Not verified:** tail-swing radius, max dig depth, max dig height and max dig reach. The EU brochure's working-range figures were extracted as unlabelled numbers (for example 7,300/7,060, 5,250/5,010, 6,450/6,410 mm), and I could not match them to dimension letters without the drawing. Read these off the PDF's working-range diagram, not off my text.

**Drawings available**

| View | Where | What it shows |
|---|---|---|
| Plan and side, overall dimensions | US brochure, page 1 (I viewed it) | Plan view of machine with 770/590 mm and 2,200 mm dimensions, side view with 6,450 mm length, 2,540 mm height, 2,300 mm tumbler, 500 mm blade height |
| Side line art with part callouts (18 items) | Manual p. 3 (I viewed it) | Labelled: arm, bucket cylinder, bucket links 1–3, bucket, boom cylinder, dozer cylinder and blade, arm cylinder, boom, work light, cabin, seat, swing bracket, track, sprocket, idler, angle blade |
| Working range and lift tables | EU brochure (α2) | Text confirms a WORKING RANGE section and a LIFTING CAPACITY section. I did not view the drawing |

There is no front or rear orthographic view in anything I found.

#### 2b. OEM manual and WHS highlights

**Manual:** Kubota KX080-4 Operator's Manual, English (U.S.A.), part RD828-8121-8, 138 pages. It is on Kubota's own Brandfolder CDN. It is the US edition, so some wording (for example "Diggers Hotline … 811 (WI)", ISO/OSHA references) is US-specific. Australian rules govern Queensland use.

What the manual gives for hotspots:

- **Decals.** Safe operation pp. -8 to -14 (PDF pages 18 to 24) are full-page decal sheets. I viewed pp. -8 and -9:
  - CAUTION general decal RD819-5728-1.
  - **DANGER RD809-5736-1:** "To avoid serious injury or death: check overhead clearance with electric wires" (drawing of an excavator touching a line).
  - WARNING RD809-5738-2: attachment impact hazard, keep the attachment away from cab and machine; failure to do so may damage the boom, cylinder, hydraulic hoses or cab.
  - CAUTION RB238-5732-1: control-pattern selector.
  - CAUTION RD609-5765-1: mount and dismount safely, three points of contact, handrail and step.
  - CAUTION RC418-5753-1: lock the pilot control lever before leaving the cab.
  - WARNING RD819-5749-2: tip-over and load chart.
  - WARNING RD809-5727-1: travel direction. Know where the dozer blade is, because the tracks move opposite to the drive levers when the blade is at the rear. "You could be crushed."
  - CAUTION RD458-5737-1: engine stop.
  - Each decal sheet also has cab-interior drawings with numbered mounting positions. I did not view pp. -10 to -14, so I have not verified those decals.
- **Safe operation text** (examples; page numbers are the manual's own):
  - Overhead clearance and buried cables (p. -2).
  - "Do not allow any persons within the working range" (p. -2).
  - Dozer blade in front before driving (p. -3).
  - Do not swing the bucket downhill (p. -3).
  - Slope limits of 20° climbing and 15° across (p. -3).
  - Safety for children (p. -4).
  - Do not use the cab-roof hooks for lifting the machine (p. -5).
  - Hydraulic injection hazard: pin-hole leaks "can be totally invisible"; check with wood or cardboard, not hands (p. -6).
  - DPF regeneration makes the muffler and exhaust very hot (p. -7).
- **Daily checks.** Manual p. 66 onward, the "walk-round" section. It covers coolant recovery tank, fuel, engine oil, and the checks listed in the "Checking the devices" section on seat belt, ROPS/OPG, safety and warning labels, and a fire extinguisher stored in the utility box.
- **Quick attach.** The manual's only safety-rule reference is that attachments, "particularly those utilizing quick attach systems", must be securely mounted (p. -2). It does not have a detailed quick-hitch pre-use test in the parts I read.
- **Visibility.** I found only the night-work lighting caution and the instruction to look behind and down when reversing (p. -4). **There is no blind-spot diagram in the parts I read**, unlike Cat's manual, which has a "Visibility Information" section (p. 36).
- **Emergency egress.** An emergency hammer for breaking the window if the front window will not open, and a pinch/crush warning when opening the front window.

**Queensland WHS context** (carried over from the earlier pack, where I read the regulation; I re-checked today only that the URL still loads):

- Under Schedule 2 of the *Electrical Safety Regulation 2026* (SL 2026 No. 113, commenced 1 Sept 2026), the exclusion zone for operating plant up to 132 kV is 3 m (3,000 mm) for an untrained or unobserved operator. WorkSafe Queensland summarises it as 3 m for most lines, 6 m for 132–330 kV and 8 m above 330 kV. Treat the "3 m up to 132 kV" figure as correct for training purposes, and confirm the table against the regulation before publishing.
- Safe Work Australia's model Code of Practice: Excavation Work (CC BY-NC 4.0) covers blind spots, edge control, and pre-starts. Non-commercial licence: check suitability before reuse.
- Use Dial Before You Dig for buried services in Queensland. The manual's US "811" reference does not apply.

#### 2c. Clickable 3D safety hotspots (anchored to KX080-4 components)

Anchors use the manual's part numbers (p. 3 drawing, items 1–18). "Decal" entries are verified from the manual pages I viewed.

| ID | Component or zone (manual item) | Hazard and message | Basis |
|---|---|---|---|
| HS-01 | Space above boom and arm (items 1, 10) | Overhead power lines. 3 m exclusion up to 132 kV in Qld. DANGER decal RD809-5736-1 | Manual p. -8; Qld regulation |
| HS-02 | Swing envelope around cab, boom and counterweight (item 12, rear) | Nobody in the working range; announce before swinging; front swivel radius 2,050 / 2,380 mm | Manual pp. -2, 38; EU brochure |
| HS-03 | Dozer blade (items 8, 18) | Check blade is in front before driving, or controls reverse; lower blade when digging. WARNING decal RD809-5727-1 | Manual pp. -3, -9 |
| HS-04 | Tracks, sprocket, idler (items 15–17) | Crush and run-over zone; slope limits 20° / 15°; do not dismantle the track-tensioner spring | Manual pp. -3, -6 |
| HS-05 | Cab, ROPS/OPG and seat belt (items 12, 13) | Wear belt; no modification of ROPS; ROPS to ISO 12117-2; keep body inside the protective envelope | Manual pp. -1, -7 |
| HS-06 | Pilot control lock lever and movable console | Lock before leaving; console raised disables levers during entry and exit. Decal RC418-5753-1 | Manual p. -9; US brochure |
| HS-07 | Steps and handrail | Three points of contact; never jump on or off. Decal RD609-5765-1 | Manual p. -9 |
| HS-08 | Boom, arm and bucket cylinders and hoses (items 2, 6, 7, 9) | High-pressure oil injection; invisible pin-hole leaks; check with cardboard, not hands | Manual p. -6 |
| HS-09 | Attachment and cab front (items 1–5, 12) | Attachment impact hazard to boom, cylinders, hoses, cab. WARNING decal RD809-5738-2 | Manual p. -8 |
| HS-10 | Bucket links and quick attach (items 3–5) | Attachment must be securely mounted before use | Manual p. -2 |
| HS-11 | Front cab window | Pinch and crush when opening; emergency hammer location | Manual, cab-window section just before p. 38 (exact page not recorded) |
| HS-12 | DPF muffler and exhaust (engine bay) | Very hot during regeneration; keep clear of flammables; inhibit switch for flammable areas | Manual p. -7; US brochure |
| HS-13 | Radiator and coolant recovery tank (side cover) | Hot coolant; open only when cool; check recovery tank between FULL and LOW | Manual p. 66 |
| HS-14 | Battery and fuel filler | No smoking or sparks; engine off when refuelling; remove ground cable first | Manual p. -6 |
| HS-15 | Utility box (rear cover) | Fire extinguisher stored here | Manual p. 66 |
| HS-16 | Cab-roof hooks | Not for lifting the machine | Manual p. -5 |
| HS-17 | Load-chart decal (cab interior) | Tip-over limits by radius and height. Decal RD819-5749-2 | Manual p. -9 |
| HS-18 | Whole-site zone: child exclusion | Keep children out; shut down if they enter; never carry them | Manual p. -4 |

#### 2d. Open 3D models

| Candidate | Exact model? | Licence (Sketchfab API, 12 Dec 2026) | Verdict |
|---|---|---|---|
| None for Kubota KX080 | n/a | n/a | Sketchfab search "kubota kx080" returned nothing. I found no Kubota CAD or BIM download. BIMobject's earthmoving category is a generic page, and I did not find a Kubota file there |
| "Construction Site – Kubota Excavator Photoccan" by Cody Setchfield (2021) | **Unidentified Kubota model** | CC BY | Photoscan, 763 k triangles, 447 k vertices, drone video. Usable only as a rough reference, not as KX080-4 |
| "KUBOTA KX161-3 MIDI EXCAVATOR" by Epic_Tree_Store | KX161-3 (different model) | **CC BY-NC** | Non-commercial. 2.9 M triangles. Avoid |

For comparison, the **Hyundai R235LCR-9A** scan (Air Digital, 2023, CC BY, 751 k vertices, 1.5 M triangles, taken in Bathurst, New Brunswick) is the only open mesh I found that is exact to its model. Its description includes a donation request; the licence field still reads CC BY. Treat as "attribution required".

#### 2e. Open reference photos (exact KX080-4 and direct variants)

All via Wikimedia Commons. I read metadata from the Commons API and looked at 500 px thumbnails of eight files. Angles are my reading of those thumbnails, so check before relying on them.

| # | File | Licence | Size | Author, date | Exact model | View |
|---|---|---|---|---|---|---|
| 1 | A_Kubota_KX080-4_excavator.jpg | **CC0** | 4556 × 2980 | W.carter, 2018-05-19, Brastad, Sweden | KX080-4 | Front three-quarter, boom raised |
| 2 | Hydraulics_near_the_bucket_on_a_Kubota_KX080-4_excavator.jpg | **CC0** | 3195 × 4759 | W.carter, 2018-05-19 | KX080-4 | Detail: bucket linkage and hydraulics |
| 3 | Side_of_a_Kubota_KX080-4_excavator.jpg | **CC0** | 4719 × 3146 | W.carter, 2018-05-19 | KX080-4 | Despite the title, a close-up of the KX080-4 badge on the side panel, not a full side view |
| 4 | Kubota_KX080-4_Snow.jpg | CC BY-SA 4.0 | 5184 × 3456 | Xavier Caré, 2016-12-10 | KX080-4 | Side/rear three-quarter, boom extended |
| 5 | Kubota_KX080-4_à_Bourg-de-Thizy_(France).jpg | CC BY-SA 4.0 | 4032 × 3016 | Sebleouf, 2019-07-12 | KX080-4 | Front three-quarter, dozer blade in foreground |
| 6 | Prinses_Margriettunnel,_kraan_Kubota_KX080-4_(actm.)_01.jpg | CC BY-SA 4.0 | 5004 × 3410 | Agnes Monkelbaan, 2024-07-28 | KX080-4 | Three-quarter, cab side, boom folded |
| 7 | Kubota_KX080.jpg | CC BY-SA 4.0 | 4800 × 3200 | Bene Riobó, 2025-07-16 | "KX080" (generation not stated) | Side/rear. Treat as sibling |
| 8 | Kubota_KX080_bei_Hechingerstraße_76_Tübingen_01.jpg | CC BY-SA 4.0 | 6000 × 4000 | Giftzwerg 88, 2026-04-24 | KX080-4α2 (variant) | Side view including cab. Sibling variant |

Page URL pattern: https://commons.wikimedia.org/wiki/File:<file name>. Files #1, #2, #3 use CC0, so no attribution is needed (it is still courteous). The CC BY-SA files require attribution and share-alike.

**Coverage gaps:** I found no clean rear, front-on, or true left/right elevation, and no cab-interior photo. Three more Tübingen files (02, 05, 06) appeared in search, but their metadata requests were rate-limited, so I have not verified them.

#### 2f. Feeding the pack into ComfyUI and 3D reconstruction

1. **Scale and proportion.** Use the US brochure plan and side drawing as a measuring reference: 6,450 mm long, 2,540 mm high, 2,200 mm wide, 2,300 mm tumbler, 2,900 mm crawler, 500 mm blade height. These come from the S2 variant, so use the manual's blade, boom-swing and weight figures for the base KX080-4. Use the manual p. 3 line art for component names and joint positions.
2. **Texture and look.** Use the three CC0 photos as primary references, because they impose no licence conditions. Add the CC BY-SA images only if you are comfortable with share-alike on outputs. That is a legal question for the school, and I have not answered it.
3. **Articulation.** A moving boom, arm, bucket, dozer and 360° swing needs a modelled hierarchy: track frame, upper structure, boom, arm, bucket links, bucket, dozer. The manual's labelled drawing gives that breakdown. Do not expect a photoscan to articulate.
4. **Hotspots.** Place the 18 hotspots in the list above as empties or named nodes on the modelled parts. Decal hotspots can open a re-drawn, school-made version of the decal text (do not embed Kubota's decal artwork).
5. **A realistic route to a mesh** (my suggestion, untested): build a clean low-poly rigged model from the line drawings and photos, and use the Hyundai or unidentified Kubota scans only for "does this look right" comparisons.

## Evidence & sources

All URLs below returned HTTP 200 when I checked on 12 Dec 2026.

| Source | URL | Supports |
|---|---|---|
| Kubota KX080-4 Operator's Manual (English, U.S.A.), RD828-8121-8, 138 pp. | https://cdn.bfldr.com/JXWPO0W5/as/jh2g9vvnrqm4vr43zg9h54/KX080-4-Operator-Manual-English | Tech data, parts drawing, decals, safe-operation text, daily checks. Downloaded and read (text and page images) |
| Kubota KX080-4 Super Series 2 brochure (Cat. No. 8922-01-US, ©2019) | https://www.kubotausa.com/docs/default-source/brochure-sheets/final-kx080-brochure-(1).pdf?sfvrsn=9bcecd28_8 | Overall dimensions, S2 spec table. Downloaded; page 1 viewed |
| Kubota KX080-4α2 EU brochure | https://ke.kubota-eu.com/constructionmachinery/wp-content/uploads/sites/4/2016/11/Kubota-KX080-4alpha2-EN.pdf | Working range, lift tables, digging force, swivel radius. Read as extracted text only |
| Kubota EU KX080-4α product page | https://kbm.kubota-eu.com/constructionmachinery/en/products/kx080-4%CE%B1/ | Existence of the variant page. Not used for figures |
| Kubota Australia manuals page | https://kubota.com.au/service/manuals/excavators | Australia lists U55-4, KX057-4, KX080-3S, KX080-5 manuals. KX080-4 is not listed |
| Wikimedia Commons files (Section 2e), licences from the Commons API | https://commons.wikimedia.org/wiki/File:A_Kubota_KX080-4_excavator.jpg and the others by file name | Photo licences, authors, sizes, dates |
| Sketchfab: Hyundai R 235 LCR-9 A Excavator | https://sketchfab.com/3d-models/hyundai-r-235-lcr-9-a-excavator-9b5e226497744fd68770c649ed39e693 | Exact-model CC BY photoscan |
| Sketchfab: Construction Site – Kubota Excavator Photoccan | https://sketchfab.com/3d-models/construction-site-kubota-excavator-photoccan-34bf49cf67574ed4b84cc7d22e375aa2 | CC BY, unidentified Kubota |
| Sketchfab: caterpillar 320 dl | https://sketchfab.com/3d-models/caterpillar-320-dl-6a257766a5d9429fa434ae0720aa88c2 | CC BY, sibling-only 3D for Cat 320 |
| Hyundai R235LCR-9A operator's manual (mirror) | https://hd.buyaftermarketparts.com/all-7-urls_data/url_data_1/eng/parts/om/R235LCR-9A/R235LCR-9A.pdf | 213 pp., contents and foreword read. Third-party host |
| Hyundai R235LCR-9A brochure (third-party host) and Hyundai CE product page | https://cdn.base.parameter1.com/files/base/acbm/fcp/document/2014/08/Hyundai_235LCR_9A_rev0(13.03)-web.pdf ; https://www.hyundai-ce.com/en/products/view?productsSeq=419 | Dimensions and working range exist |
| Cat 320 (Australia) product page and technical specification AEXQ3763-01 | https://www.cat.com/en_AU/products/new/equipment/excavators/medium-excavators/126532.html ; https://s7d2.scene7.com/is/content/Caterpillar/CM20240927-7135e-30612 | Official Australian spec. Not read in detail |
| Cat 320/323 Operation and Maintenance Manual M0068104-12 (hire-company host) | https://hammerhire.com.au/assets/files/hire-excavators/cat-operator-manual-320-323.pdf | 530 pp., has Visibility Information and Electrical Power Lines decal. Downloaded; contents and grep read |
| Queensland Electrical Safety Regulation 2026 | https://www.legislation.qld.gov.au/view/whole/pdf/inforce/current/sl-2026-0113 | 3 m / 132 kV exclusion zone. Read in the earlier pack; URL re-checked only |
| Safe Work Australia model Code of Practice: Excavation Work | https://www.safeworkaustralia.gov.au/sites/default/files/2022-10/model-cop-excavation-work%2007102022.pdf | Blind spots, edge control, powerline controls. CC BY-NC 4.0. Not re-read today |

## Caveats & open questions

- **No pillar-3 winner.** The hero has no open 3D model. If Douglas needs a real mesh to start from, the Hyundai R235LCR-9A is the only exact-model option found, but it is a raw 1.5 M-triangle scan with no open photos and a manual hosted by a parts reseller.
- **Variants.** Manual (KX080-4), US brochure (S2) and EU brochure (α2) describe three variants. Only the manual figures are exact to the base KX080-4. Flag any dimension taken from the brochures.
- **Australian availability.** Kubota Australia's current manuals page lists the KX080-3S and KX080-5, not the KX080-4. The KX080-4 is a global machine and the photos are European, so it is not shown to be an Australian-supply model. If "local" matters, the KX080-5 is the current Australian equivalent, and its manual and brochure are on Kubota Australia's page. I did not check them.
- **US-edition manual.** Some wording (811, OSHA) is US. The Queensland powerline figures come from an earlier reading of the regulation. WorkSafe Queensland pages were not accessible directly last time.
- **Decal pages only partly viewed.** I viewed pp. -8 and -9. Pages -10 to -14 hold more decals I did not inspect.
- **EU working-range drawing not viewed.** I could not download that PDF in the sandbox. Tail-swing radius, dig depth and reach are therefore unverified.
- **Visibility.** No blind-spot diagram in the KX080-4 manual parts I read. The Cat 320 manual does have a Visibility Information section.
- **Copyright and branding.** OEM manuals and brochures are publicly downloadable but not open-licensed. Use their facts and measurements, but do not republish their drawings or decal artwork. Kubota's logo and livery are trade marks. This is not legal advice.
- **Photo angles are from thumbnails.** Check each file at full size.
- **Not tested.** No ComfyUI or reconstruction run. The ComfyUI notes are suggestions.
- **Other candidates thinly checked.** Komatsu PC210LC photos exist but I did not look for a manual or 3D model. Cat 320 photo licences and generations are unverified.
- **File housekeeping.** My working files are in /workspace/digger-dossier/ (downloaded PDFs, extracted text, thumbnails). A background command also wrote regenerated .txt extractions next to some existing PDFs in /workspace. I deleted nothing.

## Further reading

- Kubota Australia's KX080-5 pages, if the school wants a currently supplied Australian model.
- Cat 320 manual "Visibility Information" and "Electrical Power Lines" sections, for blind-spot and powerline hotspot wording.
- Safe Work Australia, model Code of Practice: Excavation Work (linked above).
