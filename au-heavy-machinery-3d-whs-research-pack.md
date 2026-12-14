# Australian heavy-machinery research pack for a 3D WHS training workflow: counterbalance forklift, tipper and excavator

*Prepared 12 Dec 2026 (AEST) for Douglas Sutherland. Researcher: Dossier. Sources were read on 12 Dec 2026 unless a date is given.*

## Question / source

Joshua asked, on Douglas's behalf, for a pack of publicly available specifications, WHS guidance and open-licensed visual or 3D assets for exact, common machinery models used in Australia. The pack will feed an AI + ComfyUI workflow that builds manipulatable 3D models with clickable safety hotspots. Three categories were requested, with one or two well-documented models each:

1. Counterbalance forklift
2. Tip truck (tipper)
3. Excavator

**Models selected**

| Category | Primary model | Second model | Why |
|---|---|---|---|
| Forklift | Toyota 8FG25 (8-Series, petrol/LPG, 2.5 t) | Hyster H2.5FT "Fortens" (diesel, 2.5 t) | Toyota publishes an Australian brochure. Hyster publishes an APAC brochure that an Australian dealer also hosts. |
| Tipper | Isuzu NPR 45-155 Tipper (Ready to Work) | Hino 300 Series 616 Tipper (Built to Go) | Both have Australian factory spec sheets and factory tipper bodies. |
| Excavator | Kubota U55-4 (5.5 t) | Cat 305 CR (5.7 t) | Kubota's Australian site, brochure and operator's manual are public. Cat's Australian product page has a full spec list. |

**How to read this pack.** "Verified" means I read the figure in the cited document this session. Where two documents disagree, I give both. Nothing is estimated. A hotspot marked **[derived]** is my suggestion built from the cited hazard guidance, not a manufacturer statement. Each hotspot row names its source.

## Executive summary

- **Specs.** All six models have a primary-source spec document, either manufacturer-hosted or in the case of Hyster a dealer-hosted copy of the manufacturer sheet. Gaps are stated in the tables.
  - The Toyota Australian brochure has no operating weight or lift height. Those come from an older 2008 Toyota datasheet hosted by a third party.
  - Isuzu's tipper sheet has no body dimensions. Hino's tipper body dimensions come from a dealer-hosted MY20 sheet.
  - Kubota's brochure has no tip-over or lift chart that I could extract.
- **WHS guidance.** Safe Work Australia, WorkSafe Queensland, the Office of the Federal Safety Commissioner and SafeWork NSW cover all three machine types. The Queensland powerline rule is the most important single number: **3 m for operating plant up to 132 kV**, whether operated by an untrained person, or by an authorised person without a safety observer. This is now in the **Electrical Safety Regulation 2026**, which replaced the 2013 Regulation on 1 Sept 2026. The brief cited the 2013 Regulation, so use the 2026 one.
- **Hotspots.** Section 4 gives 41 clickable hotspot rows, with the zone or component, the hazard or check, a sizing anchor from the spec sheets, and the source.
- **Open assets.** No exact-model open 3D file exists for any of the six models (details in section 3.3). The nearest are generic or sibling Sketchfab models under CC BY, several with doubtful provenance (game rips, AI-generated). There are good open photos for Kubota U55-4 and KX057-4, and public-domain (CC0) photos of Cat 305-series machines. Forklift and tipper photos are sibling-only.
- **Main caution.** Where I found a CC0 photo, prefer it as ComfyUI input. CC BY-SA photos can carry share-alike obligations into derived images, which is a licensing question I have not resolved.

## Findings

### 1. Quick-reference comparison

| Item | Toyota 8FG25 | Hyster H2.5FT | Isuzu NPR 45-155 Tipper | Hino 300 616 Tipper | Kubota U55-4 | Cat 305 CR |
|---|---|---|---|---|---|---|
| Rated capacity | 2,500 kg @ 500 mm load centre | 2,500 kg @ 500 mm | 2.3 m³ body; GVM 4,500 or 5,500 kg | GVM 4,499 kg (option 5,500) | Bucket breakout 4,315 kgf | Bucket digging force 49.2 kN |
| Power | 4Y petrol/LPG, 2,237 cc, 40 kW @ 2,400 rpm | Yanmar 4TNE92 diesel, 2,659 cc, 33.9 kW @ 2,700 rpm | Isuzu 4HK1-TCN diesel, 5,193 cc, 114 kW | Hino N04C-WN diesel, 4.0 L, 110 kW | Kubota V2607-DI diesel, 2,615 cc, 47.6 HP gross (35.5 kW) | Cat C1.7 Turbo diesel, 1.662 L, 33.6 kW net |
| Weight | 3,560 kg (2008 sheet) | 3,902 kg service weight | 3,245 kg as supplied; GVM 4,500/5,500 | Chassis only 2,755–2,795 kg (MY20 sheet) | 5,380 kg canopy / 5,470 kg cab | 5,754 kg operating |
| Key height | Overhead guard 2,110 mm | Overhead guard 2,160 mm | Not published | Overall height 2,100 mm (MY20 sheet) | 2,550 mm | 2,550 mm shipping |
| Turning | 2,280 mm outside radius | 2,216 mm turning radius | 10.2 m kerb to kerb | 9.6 m kerb to kerb (MY20 616 STD) | Tail turning radius 1,045 mm | Tail swing 1,095 mm (1,200 mm with counterweight) |
| Lift/dump/dig | Max fork height 3,000 mm standard mast (4,500 mm 3-stage mast common in AU hire) | Lift 3,250 mm; extended 3,900 mm | Tip raise 20 s / lower 20 s | Tip angle 60° (MY20 sheet) | Dig depth 3,630 mm; dump height 4,005 mm | Dig depth 3,420 mm (std stick); dump clearance 3,700 mm |

### 2. Per-model specifications

#### 2.1 Forklifts

**Toyota 8FG25 (Toyota 8-Series, petrol/LPG 4Y, 2.5 t)**

| Spec | Value | Source |
|---|---|---|
| Load capacity / load centre | 2,500 kg / 500 mm | Toyota Material Handling Australia catalogue "8FG/8FD 1.0 to 3.5 ton", Cat.8FG/8FD10-35(E)2404 [S1] |
| Overall width | 1,150 mm | [S1] |
| Outside turning radius | 2,280 mm | [S1] |
| Overhead guard height | 2,110 mm | [S1] |
| Length to fork face | 2,620 mm | [S1] |
| Engine | Toyota 4Y, 2,237 cc, 40 kW @ 2,400 rpm (43 kW @ 2,600 for 8FG30/J35 only), 162 N·m @ 1,800 rpm | [S1]. The brochure labels the 4Y "gasoline". The Toyota product page names it "Petrol / LPG" [S2]. |
| Total weight | 3,560 kg (30-8FG25), 3,600 kg (32-8FG25) | Older Toyota datasheet S-EF025-1B, Nov 2008, hosted by a third party [S3] |
| Max fork height / free lift | 3,000 mm / 155 mm (standard FV mast) | [S3] |
| Mast lowered / extended | 1,995 mm / 4,220 mm | [S3] |
| Tilt (forward/back) | 6° / 11° | [S3] |
| Fork size, spread | 42 × 120 × 1,070 mm; spread 240–1,020 mm | [S3] |
| Wheelbase; tyres | 1,650 mm; front 7.00-12-12PR, rear 6.00-9-10PR | [S3] |
| Tread front/rear | 960 / 965 mm | [S3] |
| Rear overhang; counterweight height | 520 mm; 1,090 mm | [S3] |
| Overhead guard clearance; backrest height | 1,055 mm; 1,220 mm | [S3] |
| Travel speed, full load | 18.0 km/h forward and reverse (30-8FG25) | [S3] |
| Safety systems (brochure) | System of Active Stability (SAS), Operator Presence Sensing (OPS), optional travel and load handling control | [S1] |

*Read the Toyota table with care.* The web-extracted text of the catalogue table is garbled and merges the 8FGK25 and 8FG25 columns. I read the column positions from the PDF layout. The 8FG25 values (width 1,150, turning radius 2,280, overhead guard 2,110) match the 2008 datasheet [S3]. Length to fork face differs between them (2,620 mm in 2024, 2,635 mm in 2008).

*Conflicting dealer data.* A dealer listing (Central Coast Forklifts) gives a tare of 5,249 kg and a 4,500 mm lift for one hire unit [S4]. That is a specific unit with a 3-stage mast, not an OEM figure. Another dealer page (Forklogic) gives lift height 4,500 mm, lowered height 2,110 mm and width 1,150 mm for a hire unit with a container mast [S5]. Treat the weight as 3,560–3,600 kg for the bare truck and ask Toyota for a current sheet before relying on it.

**Hyster H2.5FT "Fortens" (2.5 t, diesel)**

| Spec | Value | Source |
|---|---|---|
| Rated capacity / load centre | 2.5 t / 500 mm | Hyster APAC brochure "H2.0-3.5FT Fortens" [S6] |
| Service weight | 3,902 kg (APAC brochure). The Adaptalift-hosted "ver9" sheet says 3,961 kg. A dealer hire page repeats 3,902 kg. | [S6], [S7], [S8] |
| Wheelbase | 1,623 mm | [S6] |
| Lift (h3) / free lift | 3,250 mm / 140 mm | [S6] |
| Mast lowered / extended | 2,170 mm / 3,900 mm | [S7] |
| Overhead guard height | 2,160 mm | [S6] |
| Overall length / length to fork face | 3,559 mm / 2,559 mm | [S6] |
| Overall width | 1,157 mm (single front tyres); 1,317 and 1,601 mm are the other listed widths | [S6] |
| Forks | 40 × 100 × 1,000 mm | [S6] |
| Turning radius (Wa) | 2,216 mm | [S6]. A dealer page quotes the same number [S8]. |
| Tread front / rear | 965 / 967 mm | [S6] |
| Tilt (forward/back) | 6° / 5° | [S6] |
| Engine | Yanmar 4TNE92, 4 cyl, 2,659 cc, 33.9 kW (ISO 1585) @ 2,700 rpm, diesel; Stage IIIB noted on the cover | [S6] |
| Travel speed laden / unladen | 16.9 / 18.0 km/h | [S6] |
| Fuel tank | 52.8 L | [S6] |

The H2.5FT appears as diesel only in these two sheets. An LPG option is listed for the H2.0FT (Mazda 2.2 L) only [S7]. Hyster's EMEA technical guide [S9] is the same series.

#### 2.2 Tippers

**Isuzu NPR 45-155 Tipper (Ready to Work)**

| Spec | Value | Source |
|---|---|---|
| GVM / GCM | 4,500 or 5,500 kg / 9,000 kg | Isuzu Australia spec sheet ARK1448 10/21 [S10] |
| Towing (at 4,500 kg GVM) | 4,500 kg | [S10] |
| Engine | Isuzu 4HK1-TCN, 4 cyl, 5,193 cc, 114 kW (155 PS) @ 2,600 rpm, 419 Nm @ 1,600–2,600 rpm; ADR 80/03 (Euro V) | [S10] |
| Transmission | 6-speed manual or 6-speed AMT | [S10] |
| Weight as supplied | Front 1,785 kg, rear 1,460 kg, total 3,245 kg (with 10 L fuel) | [S10] |
| Axle ratings | Front 2,360 kg, rear 4,480 kg | [S10] |
| Implied payload | About 1,255 kg at 4,500 GVM and about 2,255 kg at 5,500 GVM. These are my subtraction from [S10] and exclude driver, fuel and accessories. | computed |
| Body | All-steel with drop sides; auto-release two-way tailgate; auto-release body lockdown hook; shovel rack; rope rails; 2.3 m³; deck 3.2 mm, side/front/tail plates 2.3 mm; 20 s raise / 20 s lower | [S10] |
| Turning circle (kerb to kerb) | 10.2 m | [S10] |
| Steering wheel lock angle | 43° inside / 33° outside | [S10] |
| Tyres | 195/85R16 | [S10] |
| Cab | Manual tilt to 45° with torsion bar assistance; ECE-R29 cab | [S10] |
| Safety systems | AEB, FCW, DWS, LDW, TMW (traffic movement warning), ESC, ASR, ABS, speed limiter, HSA (manual only), cab tilt warning, reversing camera, reverse alarm, heated powered main mirrors plus separate convex spot mirrors | [S10] |
| Tip control | In-cab tip body raise/lower lever with a safety release mechanism | [S10] |

Not published in the sheet: body length, width, tip angle, overall dimensions and wheelbase. **Currency caution:** the sheet is dated Oct 2021. Isuzu Australia now advertises an "all-new N Series" with an NPR 45-175 and 10 tipper models [S11]. I could not confirm whether the NPR 45-155 Tipper is still in production. Ask Isuzu which tipper sheet is current.

**Hino 300 Series 616 Tipper (Built to Go)**

| Spec | Value | Source |
|---|---|---|
| GVM / GCM | 4,499 kg (option 5,500 kg) / GVM + 3,500 kg | Hino Australia key specifications page [S12] |
| Engine | Hino N04C-WN, 4.009 L diesel, 110 kW (150 hp) @ 2,700 rpm, 440 Nm @ 1,300–2,200 rpm; Euro 6 (ADR 80/04) | [S12] |
| Transmission | 6-speed automatic | [S12] |
| Wheelbases; max nominal body length | 2.5 m and 2.8 m; 3.0 m | [S12] |
| Safety systems | Pre-Collision System with AEB and pedestrian detection, VSC, LDWS, reverse camera, reverse buzzer, 2 flat main mirrors plus 2 convex spotter mirrors, ECE-R29 cab | [S12] |
| Steering angle | STD cab 39° inside / 35° outside; Wide cab 51° inside / 36° outside | [S12] |
| Tyres | 185/85R16 (STD), 195/85R16 (Wide) | [S12] |
| Fuel tank | 70 L STD / 80 L Wide per the page layout (the extracted table is ambiguous) | [S12] |
| Tipper body (MY20 sheet, older Euro 5 model) | 616 STD 2,525 wheelbase: 1.9 m³; internal 3,000 × 1,750 mm; sides and tailgate 370 mm high; tip angle 60°; cylinder 100 × 350 mm; lever in cab; overall length 4,760 mm, width 1,880 mm, height 2,100 mm; kerb-to-kerb 9,600 mm | [S13] |
| Tipper body, 616 Wide 2,810 wheelbase (MY20) | 2.1 m³; internal 3,100 × 1,900 mm; tip angle 60°; overall length 5,115 mm; width 1,995 mm | [S13] |

The tipper body dimensions come from a dealer-hosted copy of the Hino MY20 tipper range sheet, which describes an earlier Euro 5 model. The current Hino page [S12] has no body dimensions. Do not mix the two when modelling.

#### 2.3 Excavators

**Kubota U55-4 (5.5 t, tight/zero tail swing)**

| Spec | Value | Source |
|---|---|---|
| Engine | Kubota V2607-DI diesel, 4 cyl, 2,615 cc, 47.6 HP gross (35.5 kW) / 45.4 HP net (33.8 kW) @ 2,200 rpm; Interim Tier 4 | Kubota Australia product page [S14]; brochure Cat. No. 8915B-01-AA, ©2019 [S15] |
| Operating weight | Canopy 5,380 kg; cab 5,470 kg; angle-blade versions 5,570 / 5,660 kg (rubber tracks, with 75 kg operator) | [S14], [S15] |
| Overall L × W × H | 5,500 × 1,960 × 2,550 mm | [S14] |
| Min ground clearance | 310 mm | [S14] |
| Max dig depth / vertical dig depth | 3,630 mm / 2,830 mm | [S14] |
| Max dig height / dump height | 5,665 mm / 4,005 mm | [S14] |
| Max dig radius (ground / overall) | 5,960 mm / 6,105 mm | [S14] |
| Min turning radius (w/o swing / with swing) | 2,460 mm / 2,020 mm | [S14] |
| Min tail turning radius | 1,045 mm | [S14] |
| Boom swing angle | Left 70° / right 55° | [S14] |
| Swing speed | 9.3 rpm | [S14] |
| Breakout force | Bucket 4,315 kgf; arm 2,770 kgf | [S14] |
| Blade | 1,960 mm wide, 410 mm high; lifts 440 mm, drops 405 mm | [S14] |
| Track length / tumbler distance / shoe width | 2,500 / 1,990 / 400 mm | [S14] |
| Travel speed | 2.8 km/h low, 4.9 km/h high | [S14] |
| Fuel / hydraulic system | 68 L / 79 L | [S14] |
| Allowable slope | Climbing 36% (20°); crossing 27% (15°) | Operator's manual (KX057-4 / U55-4) [S16] |

The brochure carries the notice: "This information is sourced from overseas and may not necessarily apply locally." Confirm with a local Kubota dealer.

**Cat 305 CR (5.7 t)**, Cat Australia product page [S17]

| Spec | Value |
|---|---|
| Engine | Cat C1.7 Turbo diesel, 1.662 L, 33.6 kW net / 36.1 kW gross @ 2,400 rpm; EU Stage V |
| Operating weight | 5,754 kg; range 5,006–5,764 kg depending on cab/canopy, tracks, stick and counterweight |
| Dig depth | 3,420 mm (standard stick, 1,351 mm); 3,670 mm (long stick, 1,601 mm) |
| Max reach at ground level | 5,590 mm standard; 5,835 mm long |
| Max dig height / max dump clearance | 5,215 mm / 3,700 mm standard; 5,355 mm / 3,845 mm long |
| Tail swing | 1,095 mm without counterweight; 1,200 mm with |
| Overall shipping height / length | 2,550 mm; 5,305 mm (std stick) or 5,340 mm (long stick) |
| Track width / ground clearance | 1,980 mm / 335 mm |
| Boom swing | Right 34.1° (865 mm); left 24.2° (615 mm) |
| Blade | 1,980 mm wide; lift 400 mm; depth 650 mm |
| Hydraulics | Pump flow 133 L/min; equipment and travel pressure 265 bar; auxiliary 80 L/min primary |
| Digging force | Bucket 49.2 kN; stick 28.3 kN standard / 25.2 kN long |
| Travel speed | 5 km/h high, 2.8 km/h low |
| Protective structures | ROPS ISO 12117-2:2008; top guard ISO 10262:1998 Level I |

The Cat page says the canopy is "not available in some regions". An older sibling, the 305.5E2 (2015), has a Cat Specalog [S18]; I did not use it for figures.

### 3. WHS guidance (Queensland first)

#### 3.1 Queensland legal anchors

- **Powerline exclusion zones.** The **Electrical Safety Regulation 2026** (SL 2026 No. 113) commenced on **1 Sept 2026** and replaced the 2013 Regulation. The consolidated PDF I read was "current as at 20 November 2026" [S19]. Schedule 2 gives these distances (mm) for **overhead uninsulated lines**:

| Line voltage | Untrained person | Operating plant (untrained operator) | Vehicle (untrained operator) |
|---|---|---|---|
| Low voltage (no consultation) | 3,000 | 3,000 | 600 |
| Above LV to 33 kV (no consultation) | 3,000 | 3,000 | 900 |
| Above 33 kV to 132 kV | 3,000 | 3,000 | 2,100 |
| Above 132 kV to 220 kV | 4,500 | 6,000 | 2,900 |
| Above 330 kV to 500 kV | 6,000 | 8,000 | 4,400 |

  - With consultation with the person in control of the line, the LV and up-to-33 kV figures for untrained persons fall to 1,000 and 2,000 mm. The operating-plant figure stays 3,000.
  - Authorised or instructed persons get shorter distances, but only with a safety observer or another safe system. Without one, they are treated as untrained [S19].
  - **Tipper rule.** Schedule 10 of the Regulation says a tip truck tipping a load is operating plant, but a tip truck travelling between sites is a vehicle [S19].
  - WorkSafe Queensland summarises this as 3 m for most powerlines (up to 132 kV), 6 m for 132–330 kV and 8 m above 330 kV [S20].
  - The 2020 Electrical Safety Code of Practice reproduces the same table as Appendix B, based on the 2013 Regulation. It also gives a tip-truck case study: a tip tray raised into an 11,000 V line, bringing the line down onto a worker [S21].
  - **Ambiguity I could not resolve:** whether a forklift with a raised mast counts as "operating plant". The Regulation defines operating plant by whether its operation can materially change its distance from the line [S19]. Treat a raised mast and load as operating plant unless an electrical safety adviser says otherwise.

- **Forklift licence.** A forklift operator must hold a high risk work forklift licence [S22].
- **Documents behind WorkSafe Queensland's own site.** Direct GET requests to worksafe.qld.gov.au returned 403 from this box and from the fetch tool, though HEAD requests returned 200. I read the Queensland forklift guide, the exclusion-zones page and the tip-truck alert from Internet Archive snapshots (2024–2025). The WorkSafe Queensland excavator-bucket alert and earthmoving inspector guide were read only as search-result excerpts. See the caveats.

#### 3.2 Hazard guidance by machine

**Forklifts** (WorkSafe Queensland guide [S23]; Safe Work Australia guide [S24] and information sheet [S25])
- **Tip-over** is the biggest danger. Causes include fast turning, braking or accelerating while cornering, uneven loads, forks raised while travelling, driving across slopes, and jumping from an unstable truck [S23], [S25].
- **Pedestrians.** Most forklift incidents involve pedestrians. Separate pedestrian and forklift routes, minimise blind spots, and highlight intersections [S25]. Be aware of blind spots created by the mast and other parts of the forklift, and of tail-end swing [S23].
- **Stopping distances** (Monash University Accident Research Centre data for a 2.5 t forklift, reproduced in [S23]): at 6 km/h at least 3 m; at 12 km/h 7–8 m; at 18 km/h 11–14 m.
- **Loading docks.** Mark a line at least 2 m from an exposed edge and declare the area between the line and the edge an exclusion zone [S24].
- **Pre-start check.** Safe Work Australia lists: rating plates, lift and tilt systems, steering and brakes, tyres, guarding, warning devices, fork arms, liquid levels, gas cylinders and their securing, and seat belts [S24]. WorkSafe Queensland's checklist adds seating, fluids, capacity data plate, mast chains and guides, hydraulic hoses, tines, seatbelt and guards [S23].
- **LPG.** Be aware of fumes and carbon monoxide poisoning when operating propane-powered forklifts indoors [S25].
- **Seatbelt.** Use it; it keeps the operator in the cab in a tip-over [S25].

**Tippers**
- **Rollover during unloading** on soft or sloping ground; crush under a raised tray when hydraulics fail; pedestrians hit by mobile plant; raised tray striking overhead powerlines (WorkSafe Queensland alert, last updated 2 Dec 2024 [S26]).
- **Controls in that alert:** manufacturer slope limits provided to drivers; exclusion zones around unloading; a spotter where overhead obstructions exist; unloading zones located away from powerlines; and a well-designed, manufacturer-supplied prop to hold a raised tray before anyone works under it [S26].
- **Office of the Federal Safety Commissioner fact sheet** (2024): poor visibility and blind spots, overloading, uneven load, rollover when tipping, and stuck loads shifting the centre of gravity. Controls include body-up alarms, tailgate interlocks, load-holding valves, controls placed so nobody must stand under a raised body, and not moving the vehicle with the body raised [S27].
- **SafeWork NSW** (2018): never work under a raised load or close to the tailgate with the body inclined, because a closed tailgate can fail suddenly and engulf a worker [S28].

**Excavators**
- **WorkSafe Queensland** (Nov 2022 incident, alert 10 Mar 2023): a bucket detached from a quick-hitch and struck a worker. The alert lists overturn, falling objects, operator ejection and collisions with workers as hazards of powered mobile plant [S29].
- **Slewing:** pedestrians are at risk from the dipper arm, the bucket and the counterweight [S29].
- **Safe Work Australia Excavation Work Code** (licensed CC BY-NC 4.0): specific controls are required before using excavators near overhead powerlines. Operators of powered mobile plant often have severely restricted visibility of nearby ground workers. Use two-way acknowledgement communication and high-visibility clothing, and keep plant away from excavation edges unless ground support has been designed for the load [S30]. The code's Figure 4, which shows operator blind spots, is a drawing that did not extract as text. I cannot quote its dimensions.
- **Kubota operator's manual** [S16]: wear the seat belt; check overhead clearance from electric wires; check for pipes and buried cables before digging; allow nobody in the working range; let others know before swinging; check surroundings; do not swing the bucket downhill; lower the blade when digging; keep away from trench edges; check the blade is in front of you before driving, or the tracks reverse in response to the levers; it also has a "Safety for children" section.
- **Kubota daily checks:** walk around for damage and wear; coolant, fuel, engine oil and hydraulic fluid; air filter; grease points; lamps and indicators; seat belt and ROPS/FOPS; safety labels [S16].
- **Safe Work Australia** also asks for daily operator pre-start checks and periodic competent-person inspection [S30].

**No Australian manufacturer operator's manual was publicly available for four of the six models.** Not found: Toyota 8FG25, Hyster H2.5FT, Isuzu NPR 45-155 (only US 2007 and dealer-listed manuals appeared), Hino 300, and Cat 305 CR. Only the Kubota U55-4 manual is public (a US-English edition, Code No. RD368-8121-5 in one hosted copy; the Kubota Australia file carries a different cover) [S16]. For the others, use Safe Work Australia and WorkSafe Queensland guidance plus brochure safety features.

#### 3.3 Open assets: summary

- No open 3D model (GLB/glTF/OBJ/FBX/STEP) exists for any of the six exact models. I searched Sketchfab (downloadable, CC-licensed) and Poly Haven (522 models; nothing relevant). I did not search Wikimedia Commons or other repositories for 3D files.
- Photo coverage: Kubota U55-4 and KX057-4 are well covered on Wikimedia Commons. Cat 305-series photos are CC0. Toyota and Hyster photos are sibling or older generation only. Isuzu and Hino tipper photos are siblings.
- All Sketchfab models below were confirmed downloadable and CC BY (or flagged otherwise) through the Sketchfab API on 12 Dec 2026.

### 4. Hotspot maps for the 3D workflow

Anchor values are in millimetres from the cited spec sheet. Every [derived] row is my suggestion.

#### 4.1 Forklift (Toyota 8FG25; Hyster H2.5FT differences in brackets)

| ID | Zone / component | Hotspot type | Hazard or check | Anchor | Source |
|---|---|---|---|---|---|
| FL-01 | Overhead guard | Component | Falling objects. Check guard intact and unmodified. | Toyota 2,110 mm [Hyster 2,160 mm] | [S24], [S23], [S1], [S6] |
| FL-02 | Mast and carriage | Component + zone | Blind spots created by the mast. Pinch/crush at mast and carriage. Check chains and guides for wear. | Lowered 1,995 mm / extended 4,220 mm (standard mast, 2008 sheet) [Hyster 2,170 / 3,900 mm] | [S23], [S3], [S7] |
| FL-03 | Fork tines | Component | Cracks, wear, bent tines. Carry low and tilted slightly back. Nobody walks under raised tines. | 42 × 120 × 1,070 mm [Hyster 40 × 100 × 1,000 mm] | [S23], [S25], [S3], [S6] |
| FL-04 | Load capacity data plate and backrest | Component | Plate must be fitted, legible and correct. Do not exceed capacity. | 2,500 kg @ 500 mm; backrest 1,220 mm (2008 sheet) | [S23], [S24], [S1], [S3] |
| FL-05 | Operator seat, seat belt, presence sensor | Component | Wear the belt. Never jump from a tipping truck. | Toyota Operator Presence Sensing | [S25], [S1] |
| FL-06 | Rear counterweight and tail swing zone | Zone | Tail swings wide on turns. Keep pedestrians clear. Rear steer. | Rear overhang 520 mm; counterweight height 1,090 mm (2008 sheet) | [S23], [S3] |
| FL-07 | Turning circle zone | Zone | Tight turns at speed cause tip-over. | Toyota 2,280 mm outside radius [Hyster 2,216 mm] | [S25], [S1], [S6] |
| FL-08 | Pedestrian separation / stopping distance zone | Zone | Walkways separate from forklift routes. Stopping needs at least 3 m at 6 km/h and 11–14 m at 18 km/h. | Toyota max 18 km/h | [S23], [S25], [S3] |
| FL-09 | Loading dock edge | Zone | Keep the truck at least 2 m back from an exposed edge. | 2,000 mm | [S24] |
| FL-10 | LPG cylinder and mounting (Toyota only) | Component | Check cylinder and securing. Carbon monoxide risk indoors. | LPG cylinder at rear [derived position] | [S24], [S25] |
| FL-11 | Hydraulic hoses and lift cylinders | Component | Leaks. Hose failure can drop a raised load. | n/a | [S23], [S24] |
| FL-12 | Tyres | Component | Wear, damage, pressure. Under-inflation reduces stability. | Front 7.00-12, rear 6.00-9 (2008 sheet) [Hyster 7.00 × 12 / 6.00 × 9] | [S23], [S24], [S3], [S7] |
| FL-13 | Horn, lights, reversing alarm, mirrors | Component | Warning devices work. Use horn at doorways and blind corners. | n/a | [S23], [S24] |
| FL-14 | Overhead zone above raised mast | Zone | Powerlines, doors, overhead obstructions. Keep 3 m from lines up to 132 kV if working as operating plant. | 3,000 mm; mast extended 4,220 mm | [S23], [S19], [S3] |

#### 4.2 Tipper (Isuzu NPR 45-155; Hino 616 differences in brackets)

| ID | Zone / component | Hotspot type | Hazard or check | Anchor | Source |
|---|---|---|---|---|---|
| TP-01 | Space above the raised tray | Zone | Raised tray striking overhead powerlines. A tipping tip truck is operating plant: 3 m exclusion up to 132 kV. Use a spotter. | 3,000 mm | [S19], [S21], [S26] |
| TP-02 | Underside of raised tray / chassis rails | Zone | Crush if hydraulics fail. Fit and use the manufacturer's prop before anyone works under. | n/a | [S26], [S27] |
| TP-03 | Tailgate and rear fall zone | Zone + component | Tailgate may release suddenly. Material can engulf anyone close. Keep a rear exclusion zone while tipping. | Auto-release two-way tailgate [Hino single gate, auto release] | [S28], [S10], [S13] |
| TP-04 | Body-to-chassis pinch point | Component | Leaning over the chassis rail or reaching between body and chassis. | n/a | [S26], [S28] |
| TP-05 | Hoist cylinder and hydraulic lines | Component | Creep, leaks, hose failure. Check before use. | 20 s up / 20 s down [Hino cylinder 100 × 350 mm, tip angle 60°] | [S26], [S10], [S13] |
| TP-06 | In-cab tip lever | Component | Lever with safety release. Do not drive with the body raised. Check any body-up indicator. | Isuzu lever with safety release | [S10], [S27] |
| TP-07 | Ground under the truck | Zone | Soft or sloping ground causes overturn. Get manufacturer slope limit. | n/a | [S26], [S27] |
| TP-08 | Mirrors and cab sight lines | Zone | Blind spots at front, sides and rear. | Isuzu heated powered main mirrors plus convex spot mirrors. [Hino 2 flat main plus 2 convex spotter mirrors] | [S27], [S10], [S12] |
| TP-09 | Rear reversing zone | Zone | Reverse with a spotter or traffic controller. Camera and alarm are aids, not controls. | Reverse camera and alarm on both | [S26], [S10], [S12] |
| TP-10 | Cab tilt and engine bay | Component | Tilt the cab only when the area is clear. | Isuzu 45° tilt with cab tilt warning | [S10] |
| TP-11 | Load area and ratings plate | Component | Overloading and uneven load. Axle ratings. | Isuzu GVM 4,500/5,500; front 2,360 kg, rear 4,480 kg. [Hino GVM 4,499 kg] | [S27], [S10], [S12] |
| TP-12 | Wheels, tyres, brakes | Component | Mechanical failure. Pre-start check. | 195/85R16 [Hino 185/85R16 or 195/85R16] | [S27], [S10], [S12] |
| TP-13 | Steps and rope rails | Component | Slips when climbing on the vehicle [derived]. | Non-slip side steps (Isuzu) | [S10] |

#### 4.3 Excavator (Kubota U55-4; Cat 305 CR in brackets)

| ID | Zone / component | Hotspot type | Hazard or check | Anchor | Source |
|---|---|---|---|---|---|
| EX-01 | Upper-structure swing and counterweight | Zone | Struck by the counterweight or dipper while slewing. | Tail turning radius 1,045 mm [Cat 1,095 / 1,200 mm] | [S29], [S14], [S17] |
| EX-02 | Front working envelope | Zone | Bucket and arm sweep. Nobody inside the working range. | Max dig radius 6,105 mm [Cat max reach 5,755 mm std stick] | [S16], [S14], [S17] |
| EX-03 | Boom swing offset | Zone | Boom swings sideways beyond the tracks. | Left 70°, right 55° [Cat right 34.1°, left 24.2°] | [S14], [S17] |
| EX-04 | Bucket, quick-hitch and pins | Component | Bucket can detach. Do a "bump test" and confirm the hitch lock before work. | n/a | [S29] |
| EX-05 | Space above boom and bucket | Zone | Overhead powerlines. 3 m exclusion for operating plant up to 132 kV. | Max dig height 5,665 mm [Cat 5,215 mm] | [S16], [S19], [S14], [S17] |
| EX-06 | Ground under the bucket | Zone | Buried cables and pipes. Check before digging. | Max dig depth 3,630 mm [Cat 3,420 mm] | [S16], [S30], [S14] |
| EX-07 | Operator blind spots | Zone | Restricted view of nearby ground workers. Use two-way acknowledgement. | Rear-view mirrors fitted (U55-4) | [S30], [S16] |
| EX-08 | ROPS/FOPS and seat belt | Component | Wear the belt. Do not modify the structure. Inspect for damage. | Cat ROPS ISO 12117-2:2008; top guard ISO 10262 Level I | [S16], [S17] |
| EX-09 | Excavation edge | Zone | Ground may give way under the machine. Do not park near edges. | n/a | [S16], [S30] |
| EX-10 | Slope zone | Zone | Tip-over on slopes. Do not swing the bucket downhill. | Climb 20°, cross 15° (Kubota manual) | [S16] |
| EX-11 | Dozer blade and travel direction | Component | If the blade is behind you, controls reverse. | Blade 1,960 mm wide | [S16], [S14] |
| EX-12 | Lock lever and controls | Component | Lock levers before starting and before leaving. | Pilot control lock lever | [S16] |
| EX-13 | Hydraulic hoses, grease points, fluids | Component | Leaks and low fluid. Daily walk-around. | Cat hydraulic system 265 bar | [S16], [S17] |
| EX-14 | Child exclusion zone | Zone | Keep children out and shut the machine down if they enter. Relevant to a school site. | n/a | [S16] |

## Open-licensed photos and 3D models

Licence terms are exactly what the host showed on 12 Dec 2026. Commons licences came from the Wikimedia API; Sketchfab licences came from the Sketchfab API; the Flickr pages link to CC BY 2.0. Attribution is required for every CC BY and CC BY-SA item. Do not use any NC-licensed item commercially.

### Photos (Wikimedia Commons unless noted)

| Model | Link | Licence | Match |
|---|---|---|---|
| Kubota U55-4 | https://commons.wikimedia.org/wiki/Category:Kubota_U55-4 (8 files) | CC BY-SA 4.0 (most) and CC BY-SA 2.0 | Exact model, multiple angles |
| Kubota KX057-4 | https://commons.wikimedia.org/wiki/Category:Kubota_KX057-4 (6 files) | CC BY-SA 4.0/3.0, CC BY 4.0; one file CC0 | Sibling to U55-4 (same 5.5 t class). Brochure covers both. |
| Kubota KX057-4, Arlington MA (Daderot) | https://commons.wikimedia.org/wiki/File:Kubota_KX057-4_-_Arlington,_MA.jpg | CC0 | KX057-4 |
| Cat 305-series (Daderot) | https://commons.wikimedia.org/wiki/File:CAT_305_CR_-_Arlington,_MA.jpg | CC0 | Labelled 305 CR by the uploader. My visual check showed a yellow machine whose decal appears to read 305.5, so treat it as 305-series, not confirmed as the current 305 CR. |
| Cat 305E2 CR / 305.5E2 CR | https://commons.wikimedia.org/wiki/Category:Caterpillar_305E2_CR and https://commons.wikimedia.org/wiki/File:CAT_305.5_E2_CR_-_Arlington,_MA.jpg | CC0 (Daderot files); CC BY-SA 4.0 (others); one CC BY 4.0 | Older sibling of the 305 CR |
| Toyota 8-Series forklift | https://commons.wikimedia.org/wiki/File:Toyota_L%26F_Geneo_006.JPG | CC BY-SA 3.0 | Description says "Geneo 25 ... 2.5 t class ( 8F**25 )". My visual check shows a "25 Geneo" badge. Sibling only. |
| Toyota 8-Series (small image) | https://commons.wikimedia.org/wiki/File:Toyota_8-series.jpg | CC BY-SA 3.0 | 350 × 290 px, low resolution |
| Hyster forklift | https://commons.wikimedia.org/wiki/File:Hyster_2.50.jpg | CC BY-SA 4.0 | An old Hyster 2.50 ("HYSTER 250" on counterweight). **Not the Fortens H2.5FT.** Generic sibling only. |
| Hyster Fortis H80FT | https://commons.wikimedia.org/wiki/File:Hyster_H80FT_Fortis_Model.jpg | CC BY-SA 4.0 (author HysterMarketing) | 8 t, a larger Hyster. Not H2.5FT. |
| Isuzu NPR tipper (Australia) | https://commons.wikimedia.org/wiki/File:Isuzu_NPR_300_Medium_Tipper_with_EuroIV.jpg | **GFDL 1.2 only** (author Bidgee) | Euro IV-era NPR 300 tipper. Not a CC licence. GFDL is copyleft and requires a copy of the licence. |
| Isuzu NPR 45-65-190 / 75-190 Tipper 2017 | https://www.flickr.com/photos/142430281@N07/46913656892 and https://www.flickr.com/photos/142430281@N07/32024690937 | CC BY 2.0 (Flickr, David Nealon) | 2017 NPR tippers, siblings of the 45-155. Flickr shows the licence link. |
| Hino 300 (Australian) | https://commons.wikimedia.org/wiki/File:2010_Hino_300_truck_-_NSW_Police_(9603469138).jpg | CC BY 2.0 (sv1ambo) | A 2010 Hino 300 (NSW Police RBT truck, **not a tipper**). Only an exterior reference for the cab. |
| Hino Dutro dump (Japan, sibling) | https://commons.wikimedia.org/wiki/File:OSAKA_AUTO_MESSE_2015_(9)_-_HINO_DUTRO_DUMP.JPG | CC0 | Japanese Dutro, same truck family. Not the Australian specification. |
| Hino Dutro X Dump | https://commons.wikimedia.org/wiki/File:Hino_Dutro_X_Dump_for_Tokyo_Auto_Salon_2015.jpg | CC BY-SA 4.0 (Comyu) | Show-car dump body. |
| Hino 300 Series Hybrid | https://commons.wikimedia.org/wiki/File:Hino_300_Series_Hybrid_-_Tokyo_Motor_Show_2013.jpg | CC0 | Cab exterior only. |

### 3D models (Sketchfab; all verified downloadable via the API)

| Item | Link | Licence | Match and caution |
|---|---|---|---|
| Forklift "based on a Toyota model" | https://sketchfab.com/3d-models/forklift-f550f917394449578f5930a46512f169 | CC BY 4.0 | 10.7k faces. Generic. Author says Toyota-based; model not stated. |
| Forklift "from Toyota" (tasraven) | https://sketchfab.com/3d-models/forklift-77a9000b8b584a16b739810fde725037 | CC BY 4.0 | 34k faces, game-ready. Generic. |
| Toyota cushion forklift scan | https://sketchfab.com/3d-models/day-105-toyota-cushion-fork-lift-367a48c66476400d8069e7f9f977f7c9 | **CC BY-NC-SA 4.0** | A 7FGCU30 cushion-tyre truck. Non-commercial and share-alike. Do not treat as open for general use. |
| 2017 Isuzu NPR | https://sketchfab.com/3d-models/2017-isuzu-npr-47c66a3c8b424a699db3fa072567d269 | CC BY 4.0 on the page | Description says it is "a traffic car from Euro Truck Simulator 2". **Provenance doubtful:** likely extracted from a commercial game. Avoid. |
| Isuzu TX Tipper truck | https://sketchfab.com/3d-models/isuzu-tx-tipper-truck-716ed002ef0e4f5abc2d4ded74e050ca | CC BY 4.0 | Description says AI-generated. Not an NPR. |
| Hino 300 (teenlin3) | https://sketchfab.com/3d-models/hino-300-875fb312fe9d4ac78c8f04a1b2b9b53c | CC BY 4.0 | AI-generated per description; 1.49M faces. |
| Hino Truck 300 series Euro 5 (Malaysia version) | https://sketchfab.com/3d-models/hino-truck-300-series-euro5-acabf9d2e31a4421ad4bd854da94b512 | CC BY 4.0 | 1.37M faces; origin not stated. |
| Japanese Dump Truck | https://sketchfab.com/3d-models/japanese-dump-truck-bdd68dcc73be430dbffff61017c95fb8 | CC BY 4.0 | Mitsubishi Fuso Super Great based, 18.8k faces, separate dump box object. Heavier than the 300-series tippers but a usable articulation reference. |
| Kubota excavator photogrammetry | https://sketchfab.com/3d-models/construction-site-kubota-excavator-photoccan-34bf49cf67574ed4b84cc7d22e375aa2 | CC BY 4.0 | Scan of an unspecified Kubota, 763k faces. Not a U55-4. |
| Kubota KX161-3 scan | https://sketchfab.com/3d-models/kubota-kx161-3-midi-excavator-9dd39f027dce45a599bfe8346abb055e | **CC BY-NC 4.0** | Larger midi model. Non-commercial. Flagged. |
| Mini Excavator (doty_aecom) | https://sketchfab.com/3d-models/mini-excavator-ff658f6d9c054dbd814233a24c70df6a | CC BY 4.0 | Generic, 43.7k faces, published Apr 2026. |
| Excavator (CAT) / CAT Excavator | https://sketchfab.com/3d-models/excavator-cat-5f195244108c46e495a1e78040f02f7e and https://sketchfab.com/3d-models/cat-excavator-6ba452371a384b928900dfc1f70009ba | CC BY 4.0 | Fan-built or scanned; model not stated. Not a 305 CR. Description of the first mentions JCB tags. |

No Hyster, Toyota 8FG25, Kubota U55-4 or Cat 305 CR model appeared in the Sketchfab results. No Creative Commons CAD (STEP) files turned up in my searches. Manufacturer CAD is normally proprietary; I did not search GrabCAD or manufacturer portals.

**Practical route for exact models.** Use the multi-angle CC0 and CC BY-SA photos above as ComfyUI image-to-3D input for the Kubota U55-4 and Cat 305 series. For the Toyota 8FG25, Hyster H2.5FT, Isuzu NPR 45-155 and Hino 616 Tipper, you have only sibling photos. Either generate from the sibling photos and label the result as "representative", or photograph a machine you have permission to photograph. Use the spec dimensions (sections 2 and 4) to rescale whatever you generate.

## Evidence & sources

All entries below returned HTTP 200 to a HEAD or GET request this session, except where noted. Toyota, Hyster, Isuzu, Hino, Kubota and Cat figures come from these documents.

| Ref | Source | Supports |
|---|---|---|
| S1 | https://www.toyotamaterialhandling.com.au/media/ifjlxsxm/catalog-8fg_8fd10-35_e_2404.pdf (Toyota Material Handling Australia catalogue, Cat.8FG/8FD10-35(E)2404, printed Japan) | 8FG25 capacity, width, turning radius, overhead guard, length to fork face, 4Y engine, SAS/OPS |
| S2 | https://toyotamaterialhandling-international.com/products/engine-counterbalance-trucks/8fg-d/8fg25--toyota-8-series-petrol---lpg-2-5t-4y-engine | "Petrol / LPG 2.5t 4Y" description and safety features |
| S3 | http://www.grarasulin.com/wp-content/uploads/2017/11/%D7%9E%D7%A4%D7%A8%D7%98-%D7%98%D7%9B%D7%A0%D7%99-1.pdf (Toyota datasheet S-EF025-1B, Nov 2008, third-party host; this host closed one connection during my live-check but loaded fully through the fetch tool) | Weight, mast heights, forks, wheelbase, speeds, tyres |
| S4 | https://centralcoastforklifts.com.au/forklift/53-toyota-32-8fg25/ (dealer listing; seen in a search result, not opened) | Conflicting tare and 4,500 mm lift for one hire unit |
| S5 | https://forklogic.com.au/product/toyota-8fg25-forklift-hire | Dealer lift height, lowered height |
| S6 | https://www.hyster.com/globalassets/coms/hyster/apac/product%20brochures/ic-pneumatic/h2.0-3.5ft-brochure.pdf | H2.5FT service weight, dimensions, engine |
| S7 | https://www.adaptalift.com.au/aalg-admin/resources/used/hyster-h2-0-3-5ftver9.pdf | Mast heights, LPG H2.0FT, conflicting weight |
| S8 | https://quotor.com.au/hire/hyster-h2-5-counterbalance-forklift/ | Dealer hire page repeating 3,902 kg and 2,216 mm |
| S9 | https://www.hyster.com/globalassets/coms/hyster/emea/documents/trucks-literature/internal-combustion-trucks-pneumatic-tyre/h2.0-3.5ft/h2.0-3.5ft-p177-td-05-2020-dsl-eu-rev13-en.pdf | EMEA technical guide, same series (not used for figures) |
| S10 | https://www.isuzu.com.au/Media/Isuzu_Files/Spec_Sheets/Current_spec_sheets/NPR%2045_55-155%20TIPPER_ARK1366_v02.pdf (ARK1448 10/21) | Isuzu NPR 45-155 Tipper specs |
| S11 | https://www.isuzu.com.au/our-range/series/n-series/ | Current range ("all-new N Series", NPR 45-175, 10 tipper models) |
| S12 | https://www.hino.com.au/uploads/spec/hino-300-btg-tipper-616-wide/ ; https://www.hino.com.au/300/specifications/ | Hino 616 Tipper specs and safety features |
| S13 | https://directaccessandequipment.com.au/equipment/civil/tip-truck/HSMY20BTGTipperRange-1223.pdf (dealer-hosted Hino MY20 tipper range) | Tipper body dimensions, tip angle |
| S14 | https://kubota.com.au/product/excavator-u55-4 | U55-4 dimensions and working range |
| S15 | https://media.ahsgroup.com.au/uploads/Kubota_Excavator-U55-4.pdf (Cat. No. 8915B-01-AA) | U55-4 brochure cross-check |
| S16 | https://media.kubota.io/uploads/Kubota-Excavators-U55-4-Manual.pdf (listed at https://kubota.com.au/service/manuals/excavators) | Operator's manual: safe operation, daily checks, slope angles |
| S17 | https://www.cat.com/en_AU/products/new/equipment/excavators/mini-excavators/113180.html | Cat 305 CR specs |
| S18 | https://s7d2.scene7.com/is/content/Caterpillar/C10773748 | 305.5E2 Specalog (not used for figures) |
| S19 | https://www.legislation.qld.gov.au/view/whole/pdf/inforce/current/sl-2026-0113 (Electrical Safety Regulation 2026, current as at 20 Nov 2026; CC BY 4.0) | Schedule 2 distances, Schedule 10 tip truck examples, commencement 1 Sept 2026 |
| S20 | https://www.worksafe.qld.gov.au/safety-and-prevention/hazards/electricity/powerlines-and-electrical-cables/exclusion-zones (read from an archived snapshot; the archived text still cites the 2013 Regulation) | 3 m / 6 m / 8 m summary |
| S21 | https://www.electricalsafety.qld.gov.au/sites/default/files/2020-09/es-code-of-practice-working-near-overhead-underground-electric-lines.pdf (Electrical Safety Code of Practice 2020, ESOPDF029, commenced 2 Jan 2020) | Appendix B tables, safety observer zone, tip-truck 11 kV case study |
| S22 | https://www.safeworkaustralia.gov.au/system/files/documents/1703/forklifts-information-sheet.pdf (July 2014) | Licence, traffic, tip-over causes, pre-start |
| S23 | https://www.worksafe.qld.gov.au/__data/assets/pdf_file/0021/21459/forklift-safety-reducing-risks-guide.pdf (read from an archived snapshot; © State of Queensland 2019, CC BY 4.0; developed by SafeWork SA 2010) | Forklift hazards, stopping distances, checklists |
| S24 | https://www.safeworkaustralia.gov.au/system/files/documents/1703/industrial-lift-trucks-general-guide.pdf | Pre-start checks, dock edge 2 m rule |
| S25 | Same as S22 | Operating guidance, LPG fumes, seat belt |
| S26 | https://www.worksafe.qld.gov.au/news-and-events/alerts/workplace-health-and-safety-alerts/2024/working-near-or-on-tip-trucks-and-tipper-trailers (archived snapshot; page "last updated 2 December 2024") | Tipper hazards and controls |
| S27 | https://www.fsc.gov.au/sites/default/files/2024-04/OFSC%20Tipper%20Truck%20Operations%20Factsheet%20-%20Final.pdf | Tipper risk factors and controls |
| S28 | https://www.safework.nsw.gov.au/safety-alerts/safety-alerts/tailgates-on-tipper-trucks (5 Dec 2018) | Tailgate and engulfment hazard |
| S29 | https://www.worksafe.qld.gov.au/news-and-events/alerts/incident-alerts/2023/excavator-bucket-strikes-construction-worker (10 Mar 2023; page returned 200 to a HEAD request but could not be read here; I used the search excerpt only) | Bucket detachment, slewing hazards |
| S30 | https://www.safeworkaustralia.gov.au/sites/default/files/2022-10/model-cop-excavation-work%2007102022.pdf (Excavation Work model Code of Practice; **CC BY-NC 4.0**) | Powerline controls, blind spots, edge control, pre-start |

Also read but not cited above: Safe Work Australia's model code on managing plant (CC BY 4.0), at https://www.safeworkaustralia.gov.au/sites/default/files/2024-11/model_code_of_practice-managing_the_risks_of_plant_in_the_workplace-nov24.pdf.

Link-check note: a second pass with a non-browser User-Agent got HTTP 403 or timed out on several Safe Work Australia, FSC and electricalsafety.qld.gov.au PDFs, yet earlier downloads of the same files succeeded. I treat these as flaky host behaviour and not dead links.

## Caveats & open questions

1. **No open 3D model for any exact model.** See the 3D table. Several of the nearest are game rips, AI-generated or non-commercial. Whether a CC BY-SA photo can be turned into a freely shareable 3D model is a licensing question I have not resolved (share-alike may carry over to derivatives). Prefer the CC0 photos where you can.
2. **WorkSafe Queensland content was read from archived copies or search excerpts**, because direct requests got HTTP 403. The wording may have changed since. The excavator-bucket alert and the earthmoving inspector guide were not read in full. Re-read them in a browser before quoting.
3. **The Queensland regulation changed.** The brief named the Electrical Safety Regulation 2013. The 2026 Regulation replaced it on 1 Sept 2026. The distances I read are the same, but the 2020 Code of Practice and some WorkSafe pages still refer to 2013. Whether the Code has been updated for the new Regulation is unverified.
4. **Forklift "operating plant" status.** I could not confirm whether a forklift with a raised mast is "operating plant" for the 3 m rule. Ask the Electrical Safety Office.
5. **Toyota 8FG25.** The Australian brochure has no weight or lift height, and the 2008 datasheet is an older generation (length to fork face differs by 15 mm). Dealer figures conflict. The brochure's table needed column-position reading, with moderate confidence.
6. **Hyster H2.5FT.** Service weight conflicts (3,902 vs 3,961 kg) between versions of the same series. LPG variant not found for the 2.5 t.
7. **Isuzu NPR 45-155 Tipper.** The sheet is from Oct 2021 and the N Series has since been renewed; no body dimensions are published. The implied payload is my own subtraction.
8. **Hino 616 Tipper.** Body dimensions are from a MY20 dealer-hosted sheet (Euro 5), not the current Euro 6 model.
9. **Kubota U55-4.** The brochure itself says figures come from overseas. The only public manual I found is a US-English edition, and the Kubota Australia file's cover did not extract.
10. **Operator manuals** for Toyota 8FG25, Hyster H2.5FT, Isuzu, Hino and Cat 305 CR were not publicly available to me. The hotspots for these rely on generic WHS guidance plus brochure safety features.
11. **Excavator and tipper exclusion distances for pedestrians.** None of the sources I read gives a fixed metre distance. Safe Work Australia's blind-spot figure did not extract as text. Size those zones from the working radius and a site risk assessment, not a statutory number.
12. **Image identity.** Commons titles are uploader-supplied. I viewed four images (Cat 305, Toyota Geneo, Hyster 2.50, Isuzu NPR tipper). The others are unchecked.
13. **Sketchfab licences** can change and each page should be rechecked on the day of download. A CC BY label on a model made from someone else's game assets does not make it safe to use.
14. **Image model licensing for brand marks.** Manufacturer logos and trade dress appear in most photos and models. I did not review trademark use.
15. **Open question for Douglas:** should the training scenes show the exact models, or are representative models acceptable? That decides how much effort the sibling-only categories need.

## Further reading

- Safe Work Australia, traffic management guides: https://www.safeworkaustralia.gov.au/system/files/documents/1703/traffic-management-guide-warehousing.pdf
- WorkSafe Queensland powerline pages and "Look up and Live" (Energex/Ergon Energy) for site-specific line maps.
- Safe Work Australia, model Code of Practice: Managing the risks of plant in the workplace (CC BY 4.0), link above.
- Wikimedia Commons Category:Toyota forklifts and Category:Hyster forklifts for further sibling photos.
