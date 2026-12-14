# Machinery for the next Blender animations

13 December 2026 · Brisbane · Research for Bronwyn’s demonstration

**Build the Cat 950 first for a timed animation, or the Genie GS-1932 for a simpler demonstration.** The Cat gives us a reference cycle as well as dimensions. The scissor lift makes it easy to compare the model with measured vertical movement.

Luna researched the Cat 950, Genie DC, Manitou and JCB in the WHS - Software Production tab. The coordinator checked the Cat and Genie documents, added the GS-1932, RT and Kubota references, and consolidated this report. Luna nominated the Genie DC and Cat 950. The DC reach discrepancy below affects the build order.

## Priority studies

### 1. Cat 950 Standard Lift wheel loader

Use the [Australian product page](https://www.cat.com/en_AU/products/new/equipment/wheel-loaders/medium-wheel-loaders/130307.html) and [108-page technical specification, PDF pages 2–4](https://s7d2.scene7.com/is/content/Caterpillar/CM20251120-e0de0-28a64#page=4). Choose the standard Z-bar linkage, 3.1 m³ pin-on general-purpose bucket with bolt-on cutting edges and Bridgestone 23.5R25 VJT L3 tyres. Keep the high-lift column out of this build.

- Page 4 shows 3,350 mm wheelbase, 6,797 mm length without the bucket, 3,456 mm to the top of the protective structure and 2,824 mm across loaded tyres. Check rack-back at ground, carry and maximum lift against 41°, 49° and 60° respectively. Full-height dump is 53°.
- Page 3 gives a 9.8 s reference cycle. At 24 fps, start from carry at frame 1, complete the 5.3 s raise around frame 128, finish the 1.5 s dump around frame 164 and lower empty over 3.0 s to about frame 236. These are approximate editing markers. Manual scrubbing changes playback speed.
- Start with a locked side camera and mark the bucket pin. Verify each reference pose before adding a moving camera. Obtain pivot coordinates and cylinder travel for the actual linkage before claiming mechanical precision.

### 2. Genie GS-1932 scissor lift

Use the [2026 Australian specification sheet, page 1](https://www.genielift.com/docs/default-source/product-specifications/slab-scissor-lifts-%28ansi%29-or-electric-and-bi-energy-lifts-%28ce%29/en-au/2026/gs-1932-product-specifications-2026-en-au.pdf#page=1) for the standard variant. Keep the [Australian product gallery](https://www.genielift.com/en-au/EWP-products/slab-scissor-lifts/gs-1932-enau) alongside it and distinguish the separate E-Lift version.

- Model the stowed machine at 1.88 m long and 2.00 m tall with fixed rails. The platform floor rises from 0.89 m to 5.64 m. The deck extension travels 0.91 m, bringing the overall length to 2.79 m.
- Start with a side view of the folded arms. Scrub through the lift, then switch to an overhead view for the deck extension. Check 4.75 m of vertical travel and keep the platform level. The quoted 7.64 m working height includes a person allowance.
- Confirm the scissor pin spacing, end rollers and actuator mounts from the corresponding parts drawings before representing the internal mechanism. Use rigid bars and sliding endpoints.

### 3. Genie Z-45/25J RT articulated boom lift

Use the [2019 Australian specification sheet, page 1](https://www.genielift.com/docs/default-source/product-specifications/articulated-boom-lift/en-au/z-4525j-rt-product-specifications-2019.pdf#page=1). Keep this historical RT configuration separate from electric and later variants. The sheet includes plan and side views and a reach diagram.

- Stowed length, width and height are 6.65 × 2.29 × 2.13 m. Wheelbase is 2.03 m. Platform height reaches 13.86 m, horizontal reach 7.52 m and up-and-over clearance 7.14 m. These maxima occur at different poses.
- Isolate the turntable, articulated boom, telescopic section, jib and platform. The sheet gives 355° of non-continuous turntable rotation, 135° of vertical jib movement and 160° of platform rotation. Those totals do not identify either end stop relative to neutral.
- Track the platform against the reach diagram in a fixed side view, then orbit the base. Verify link lengths, offsets and levelling against the relevant service drawings before claiming an exact path.

### 4. Kubota SVL75-3 compact track loader

Use [Kubota Australia’s model page](https://kubota.com.au/product/track-loader-svl75-3) and [the Australian brochure, PDF page 12, drawings A–N](https://media.kubota.io/uploads/SVL75_3_KAU_low-2.pdf#page=12). The closed-cab model has two track options. Choose the standard tracks for this study.

- Body length is 2,844 mm without the bucket and 3,609 mm with the bucket on the ground. Standard-track width is 1,675 mm, bucket width 1,717 mm and cab height 2,078 mm.
- Animate the lift arms and bucket separately. Check maximum hinge pin height of 3,117 mm, reach at full lift and dump of 1,007 mm, carry rollback of 27° and maximum dump angle of 38.5°. Preserve the reference line shown for each angle.
- Show the hinge pin trajectory in side view. Check intermediate positions against linkage references. The endpoint figures alone cannot reconstruct the lift linkage. The bucket opens forwards on this loader, so build its attachment independently of the excavator.

## Further candidates from the software team

### 5. Genie Z-45/25J DC

The [2025 Australian DC sheet, page 1](https://www.genielift.com/docs/default-source/product-specifications/articulated-boom-lift/en-au/2025/z-4525j-dc-product-specifications-2025.pdf#page=1) gives a platform height of 13.94 m and up-and-over clearance of 7.24 m. Its reach diagram would support a side-view trajectory overlay. The [Australian product page](https://www.genielift.com/en-au/EWP-products/articulated-boom-lifts/z-45-25j-dc) says 6.75 m maximum horizontal reach while the PDF gives 7.65 m. Confirm the applicable edition and serial range with Genie before locking that dimension. Do not substitute RT geometry.

### 6. Manitou MT 625 H fixed telehandler

Luna’s [Australian technical page](https://www.manitou.com/en-AU/our-machines/fixed-telehandlers/mt-625-h) findings give a 2.30 m wheelbase, 1.81 m width, 1.92 m height, 5.85 m lift height and 3.40 m outreach. Her notes record 5.6 s for extension and 4.3 s for retraction. Animate extension separately from lifting. Obtain the matching chart and dimensioned drawing before modelling the end positions. The coordinator could not independently confirm these figures.

### 7. JCB 3CX backhoe loader

The [Australian product range](https://www.jcb.com/en-AU/products/machines/backhoe-loaders/3cx/) and [quick reference guide, page 1](https://www.jcb.com/globalassets/digizuite/56043-3cx_-4cx-qsg/#page=1) use different variant labels. Luna found a three-view drawing but could not match 3CX-14 to the Australian 3CX, PLUS or PRO trims. Hold dimensions until that match is established. A camera move from front loader to rear backhoe would let viewers compare the two bucket orientations, with a separate shot for the stabilisers.

## Evidence and use

Keep the exact document edition, attachment and track or tyre option with each scene. Label measured dimensions separately from inferred pivot positions. Record the source image and pose used to check each moving part. Sample the animation in both directions and inspect the full sweep for contact and ground clearance.

Use original geometry and lighting. Link to manufacturer references. Do not assume permission to redistribute their photographs, drawings, logos or CAD files. These are discussion concepts pending technical and site review. The [Cat 950](Cat-950/README.md) now has a static Blender build. The [Genie GS-1932 walkthrough](Genie-GS-1932/demonstration.html) is the next presentation exercise. The other five remain research candidates.
