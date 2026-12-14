# Cat 950 • Where the model comes from

For Bronwyn’s demonstration · 13 December 2026 · Independent modelling study

Open the [saved technical specifications](references/Cat-950-Technical-Specifications.pdf) at **page 4**. Point out the two columns and follow Standard Lift. On **page 11**, count to the third numeric column. It is the 3.10 m³ general-purpose pin-on bucket with bolt-on cutting edges. The next column fits teeth instead. That choice alone changes the reference length by 175 mm.

## Record of the source

- [Caterpillar Australia product page](https://www.cat.com/en_AU/products/new/equipment/wheel-loaders/medium-wheel-loaders/130307.html) and [original manufacturer PDF](https://s7d2.scene7.com/is/content/Caterpillar/CM20251120-e0de0-28a64). Retrieved 13 December 2026 AEST.
- Caterpillar 950 Wheel Loader Technical Specifications, AEXQ4424-00, November 2025, build 14C. Page 108 includes Aus-NZ in the regional coverage. The sheet describes several configurations.
- Original file, 108 pages, 8,475,393 bytes. SHA-256 `56420793b7fbb37f6ff18cd89ba8760c9a6a6bb849ae75b640e784ddb6cc7915`.
- [Page 4 reference image](references/page-004.png) and [six official gallery photos with URLs and checksums](references/gallery.tsv). Photos illustrate surface details and can show other options. Keep this folder local. The public site links to Caterpillar.

## Presenter’s page guide

| What to point to | Manufacturer reference | Modelling target |
|---|---|---|
| Configuration | Page 2, weight footnote | Standard Z-bar linkage, Bridgestone 23.5R25 VJT L3 radial tyres, 3.1 m³ general-purpose bucket with bolt-on cutting edges |
| Axles and centre joint | Page 4, callouts 1, 8–10 | Axle centre 734 mm above ground, rear axle to counterweight 1,942 mm and to hitch 1,675 mm. Wheelbase 3,350 mm. |
| Silhouette | Page 4, callouts 2–7 | Hood 2,695 mm, exhaust 3,408 mm, top of protective structure 3,456 mm, antenna 3,463 mm, beacon 3,736 mm. Ground clearance 354 mm. |
| Tyres | Page 4, callouts 25–26 and page 5, VJT column | Track centres 2,140 mm apart. Outside width 2,800 mm unloaded and 2,824 mm loaded. The loaded sidewalls add 12 mm per side. |
| Attachment | Page 4, callouts 11–12 and page 11, third column | Length without bucket 6,797 mm. With level bucket on ground 8,238 mm. Cutting assembly 2,927 mm wide, extending 51.5 mm beyond each loaded tyre line when centred. |
| Lift | Page 4, callouts 13–17 and page 11 | Hinge pin at carry 624 mm and at full lift 3,981 mm. At maximum lift with 45° discharge, clearance 2,844 mm and reach 1,325 mm. Overall height at maximum lift 5,313 mm. |
| Bucket rotation | Page 4, callouts 18–21 | Rack-back at ground 41°, carry 49° and maximum lift 60°. Full-height dump 53°. Each has its own reference pose. |
| Motion timing | Page 3, hydraulic cycle | Raise from carry 5.3 s, dump 1.5 s, lower empty 3.0 s. At 24 fps the approximate frame markers are 1, 128, 164 and 236. The total is 9.8 s. |
| Axle motion | Page 3, axles | Fixed front axle and ±13° rear oscillation. Keep this separate from centre steering. |

## What the figures establish

The published dimensions are approximate. The drawing supplies reference points for checking the silhouette. Exact linkage pin centres, cylinder strokes, routing, small fasteners, interior fittings and materials require more evidence. Describe details inferred from photos as visual approximations. A model that matches the main dimensions still needs separate checks of the joint paths, bucket orientation, contact and clearances. Keep this study out of operational instruction until technical review.


## First build and verification

Open the [studio render](model/Cat-950-hero.jpg), [editable Blender scene](model/Cat-950.blend), [browser model](model/Cat-950.glb) or [interactive page](https://douglassutherland.com/whs/cat-950.html). The [offline copy](../Meeting-demo/cat-950.html) embeds the model and viewer. For a disconnected meeting open the saved PDF separately.

The [operator’s notes](model/notes.md) and [native measurements](model/qa.json) cover the build, revisions and Blender reimport. The [independent export check](export-check.json) measures transformed vertices and joint centres in the 5,707,340-byte GLB. Reproduce it from the project root with python tests/cat950_dimensions.py Cat-950/model/Cat-950.glb. The final model contains 366 mesh nodes, 24 materials and 169,834 triangles. It omits logo decals.

The measured envelope is 8,238 × 2,927 × 3,736 mm (length × width × height). The wheelbase is 3,350 mm. This agreement verifies the modelling targets at rest. Before animation, check the actual hinge locations, the hydraulic lengths throughout travel and the lower stop. The published 624 mm pin height describes carry. Its use as an initial pivot in the ground pose is provisional.
