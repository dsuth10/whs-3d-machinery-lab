# Bronwyn WHS 3D presentation pack

**Tuesday 15 December 2026 · 10 am Brisbane time · One hour**

Douglas Sutherland and Bronwyn Fletcher · Media options for L&D instructional design

## Start here

**From drawing to model.** Open the [Cat 950 study](https://douglassutherland.com/whs/cat-950.html) and the [saved Caterpillar specifications](../../Cat-950/references/Cat-950-Technical-Specifications.pdf) side by side. On page 4, follow the Standard Lift column from the centre joint to the axles. In the 3D front view, compare the cutting edge with the third bucket column on page 11. The [source guide](../../Cat-950/README.md) explains which measurements came from the drawing and which details were estimated from the photographs. The published 9.8 s hydraulic timings now drive the live 3D animation (5.3 s raise, 1.5 s dump, 3.0 s lower) alongside six pose presets and four joint sliders; see [motion verification](../../Cat-950/motion/notes.md). For the meeting, [open the local 3D copy](../../Meeting-demo/cat-950.html) or the [studio render](../../Cat-950/model/Cat-950-hero.jpg).

**Kubota correction, 13 December 2026.** Use the [corrected local chapter](../../Scroll-preview/index.html#kubota) and [interactive bucket close-up](../../Scroll-preview/digger.html#bucket) to demonstrate bucket movement. The [scroll presentation](https://douglassutherland.com/whs/), interactive lesson and refreshed meeting kit share the corrected bucket. Retire the earlier meeting ZIP.

1. Follow the [presenter guide](04-Meeting-walkthrough.pdf) to open the [public demonstration](https://douglassutherland.com/whs/). Ask for a prediction before revealing each change of viewpoint.
2. Use the [evidence sheet](05-Evidence-and-limits.pdf) to explain what the team measured and which decisions still require a reviewer.
3. For a second computer, copy [Meeting-demo.zip](../../Meeting-demo.zip), extract it and open [Meeting-demo/START.html](../../Meeting-demo/START.html) in Edge. The 13 files include three learning activities, three comparisons, the animated Cat 950 study, the Genie GS-1932 workshop, the dashboard, both PDFs, the menu and the Three.js licence. QR codes and external links need internet access. Keep the archive local.

## Demonstrate the workflow

| Stop | What to show |
| --- | --- |
| 01 · [Generic forklift](https://douglassutherland.com/whs/lesson.html) | Compare Warehouse and Loading dock. Try Explore, Inspect and Decide. Edit a prompt and preview the change. |
| 02–03 · [8FG25 activity](https://douglassutherland.com/whs/lesson.html?machine=toyota) and [comparison](https://douglassutherland.com/whs/toyota.html) | Show the same lesson structure with different anchors. Compare the reconstruction width at the same length. |
| 04 · [KX080-4 study](https://douglassutherland.com/whs/excavator.html) | Compare the single-photo mesh with the articulated Blender asset. |
| 04b · [Excavator lesson](https://douglassutherland.com/whs/digger.html) | Choose Side and Play movement. Try Above, Upper structure, Yard and Sweep layer. The orange circle follows the bucket edge radius. |
| 05 · [Generic comparison](https://douglassutherland.com/whs/#compare) | Compare the original, generated and hybrid assets. The lessons use named Blender models. |
| 06 · [Production dashboard](https://douglassutherland.com/whs/production/) | Explain the 17 Wayfinder decisions, five generation trials and 89 logged events. Separate recorded processing from unmeasured labour. |
| 07 · [Cat 950 loader](https://douglassutherland.com/whs/cat-950.html) | Select Explore in 3D, play the 9.8 s hydraulic cycle (raise, dump, lower) and test steering and rear-axle oscillation. |
| 08 · [GS-1932 scissor lift](https://douglassutherland.com/whs/workshop.html) | Step through the three-stage live build and level-platform rehearsal. |

## Current material and source records

- Edit [04 · Meeting walkthrough](04-Meeting-walkthrough.md) and [05 · Evidence and limits](05-Evidence-and-limits.md) first. Run `python meeting_guide.py` then `python meeting_bundle.py` from the workspace. See [build and verification](../../CONTRIBUTING.md).
- Use the [delivery guide](https://douglassutherland.com/whs/delivery.html), [private course imports](../../Course-delivery/README.md), [pilot checklist](../../PILOT.md) and [technical review](../../REVIEW.md). The [42-item register](../../Review-records/review-20261213-214711.csv) is private. Physical devices, assistive technology, published courses, real LMS acceptance, technical sign-off and a participant pilot remain open.
- Check [calibration inputs](../../tests/input/notes.md), [TRELLIS.2 runs](../../tests/trellis/README.md), [hybrid refinement](../../tests/hybrid/notes.md), [8FG25 references](../../tests/toyota/references.md), [model](../../tests/toyota/model/notes.md) and [reconstruction](../../tests/toyota/trellis/notes.md).
- For the excavator, see the [AI trial](../../tests/kubota/trial/notes.md), [motion checks](../../tests/kubota/motion/notes.md), [current Blender file](../../tests/kubota/motion/Kubota-KX080-4-motion.blend) and [GLB](../../tests/kubota/motion/excavator-motion.glb). The seven-pose check belongs to the earlier rig. The current study sampled 221 poses.
- The [machinery research](../../au-heavy-machinery-3d-whs-research-pack.md) lists 41 proposals across six machines. Keep the [excavator dossier](../../best-documented-digger-3d-whs-dossier.md) and its 18 proposals separate. Neither list constitutes approved learning content.
- See [environments](../../3d-environment-research.md), [viewer research](../../pano2vr-evaluation.md), [GPU options](../../gpu-options.md), [decisions](../../decisions.json) and the [production record](../../PRODUCTION.md).

## Original proposals

Documents 01–03 preserve the initial material. Their estimates and suggested tools describe the proposal stage. Use 04 and 05 for the current demonstration.

| Original source | Original PDF |
| --- | --- |
| [01-WHS-3D-Pilot-and-Workflow-Brief](01-WHS-3D-Pilot-and-Workflow-Brief.md) | [PDF](01-WHS-3D-Pilot-and-Workflow-Brief.pdf) |
| [02-Local-ComfyUI-3D-Machinery-Workflow](02-Local-ComfyUI-3D-Machinery-Workflow.md) | [PDF](02-Local-ComfyUI-3D-Machinery-Workflow.pdf) |
| [03-Pano2VR-Object2VR-and-Substance-Notes](03-Pano2VR-Object2VR-and-Substance-Notes.md) | [PDF](03-Pano2VR-Object2VR-and-Substance-Notes.pdf) |

## Animated opening · local preview, 13 December 2026

Open [Workplace safety in 3D](../../Scroll-preview/index.html). Scroll slowly around the forklift, reverse the shot, then move along the cones towards the rail. Use the playback buttons or drag the timeline for a repeatable demonstration. Choose **3D assets** to rotate the three objects and open their build notes. **Making of** links all three shots to the production history. The artwork is illustrative. The measurements describe the exported models and some instances are scaled for the composition.

The [editable equipment](../../tests/scroll-film/safety-assets.blend), [forklift scene](../../tests/scroll-film/scroll-film.blend) and [equipment scene](../../tests/scroll-film/detail.blend) are local source files. See the [build guide](../../CONTRIBUTING.md). The online library and meeting kit remain separate.

For the portable version, extract the [preview ZIP](../../Scroll-preview.zip) and open index.html. The film, gallery and production history work locally. Links to the existing lessons and published dashboard need internet access. [Render measurements](../../tests/scroll-film/notes.md) cover the first two batches.

### Show the excavator

Open [03 Kubota](../../Scroll-preview/index.html#kubota). Scroll forward until the arm extends, then reverse to see the upper structure turn while the tracks stay in place. In **Making of**, compare the side views before and after the curl. **Control the digger** opens the corrected local lesson. The [revised shot](../../tests/kubota/corrected/kubota.blend) uses the existing [motion study](../../tests/kubota/motion/notes.md). Its movements illustrate the model and do not establish operating limits.

### Bucket opening and machinery research · 13 December 2026

Try [Teeth down](../../Scroll-preview/digger.html#teeth-down). In Reach, drag the bucket from −69° to +36°. The left end points the teeth down in this pose. The film still shows the shorter curl. See the [seven machinery candidates](../../machinery-animation-research.md) for follow-up demonstrations.
