# WHS 3D training assets

The project aims to show how our AI system creates a custom 3D machine from specifications and images and turns it into interactive training. The generic forklift was the first milestone. The current build includes a second forklift and an articulated excavator.

## 13 December 2026

The [scroll presentation](https://douglassutherland.com/whs/) includes the corrected Kubota, equipment film and production history. Use the refreshed meeting ZIP. The [Cat 950 source guide](Cat-950/README.md) records the exact configuration and evidence for the static Blender build. Animation and technical review remain open.

## Working demonstration · 12 December 2026

The [library](https://douglassutherland.com/whs/) and [offline kit](Meeting-demo/START.html) contain the generic forklift, 8FG25 trial, KX080-4 study and production evidence. The [evidence sheet](bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/05-Evidence-and-limits.pdf) explains what was measured. The [guide](bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/04-Meeting-walkthrough.pdf) gives a short route through the demonstration. See [the review record](REVIEW.md) for remaining checks. The forklift and excavator lessons use original Blender assets. Single-image TRELLIS.2 results are comparison material.

## Language

**Production workflow**  
Identify the machine and configuration. Use AI to build the 3D asset from specifications, drawings and photographs. Check the geometry, identify components and use the manual to draft hotspots and activities for human review. Load the approved package into a reusable environment, test it and publish. Record hands-on and processing time separately.

**Asset reuse**  
Reuse suitable scenery, the viewer and the lesson structure. Create the demonstration machinery from the shared reference pack so the workflow can be repeated when a new machine has no available 3D file.

**Forklift demonstration**  
The first worked example of the production workflow. Learners can switch between three modes using the same 3D forklift asset.

**Generic prototype**  
The first stage compares three ways to create a representative forklift from the same reference images and target dimensions.

- **Blender** — The Blender worker builds the model procedurally using Python.
- **ComfyUI** — The ComfyUI worker generates geometry and textures from the reference images and retains the original GLB export.
- **Hybrid** — The Blender worker refines a copy of that same ComfyUI export, corrects geometry and separates and names components for hotspots.

Compare visual realism, mechanical accuracy, texture quality, component accessibility, production time, browser performance, file size, repeatability and potential for automation. Record refinement time separately so the extra work and its effect on the result are visible.

**Shared reference pack**

The generic calibration began with an original Blender forklift and a single 768 × 768 pixel render. The three [local TRELLIS.2 runs](tests/trellis/README.md) used that image. The hybrid refines the reseeded export. For a new machine, collect multiple views, dimensions, close-ups and a matching manual. Identify missing evidence separately.

**Manufacturer-specific model**  
The second stage applies the findings from the generic prototype to a particular forklift make and model. Manufacturer photographs, specifications and manuals provide the references for building and checking the asset.

**Meeting demonstration**  
The meeting with Bronwyn starts at **10 am Brisbane time (AEST) on Tuesday 15 December 2026**.

Both forklift studies have Explore, Inspect and Decide. The [comparison viewer](https://douglassutherland.com/whs/#compare) shows the original, generated and hybrid models. The [Kubota lesson](https://douglassutherland.com/whs/digger.html) has seven part prompts, three questions and a yard observation. Open the [presenter guide](bronwyn-whs-3d-presentation-pack/bronwyn-whs-3d-pack/04-Meeting-walkthrough.pdf) for the meeting sequence.

The site is public and shareable without an account. The meeting archive, course files and review records stay local. Desktop Edge, narrow layouts and simulated touch were checked. Physical touch, assistive technology and headset acceptance remain open. [Course delivery](Course-delivery/README.md) explains the separate simulated host checks.

**Custom viewer**

Three.js renders the named models. Each forklift and the excavator have a software rendering fallback in their learning activities. The comparison pages use preview images when the interactive viewer cannot start.

**Machinery package**

The forklift build combines a named GLB with JSON for eight components, camera views, an inspection order, three scenarios and optional media. The excavator has a separate hierarchy and lesson script. A new machine type needs an integration review before reuse.

**Visual editor**  
The [forklift editor](https://douglassutherland.com/whs/delivery.html) previews edits to the existing eight locations and three decisions. Save JSON to revise the draft, or export portable HTML. Use build_machine.py with a compatible named GLB. The excavator uses a separate articulated viewer.

**Pano2VR evaluation**  
Compare Pano2VR with the custom viewer for importing machinery, attaching hotspots and extending learning activities. Begin with documentation because Pano2VR is currently unavailable. Record hands-on findings separately if access becomes available. The meeting demonstration can proceed independently.

**Context-sensitive hotspot**  
An independently editable learning resource linked to a component or hazard zone by a stable ID. Each hotspot has its own camera position, highlighting, text, source references, questions and feedback. Supporting media can include comparison photographs, optional narration, video and animation. Douglas can review the WHS content for each hotspot independently of viewer development.

For example, select Front tyre to inspect the model, reveal the guided prompt and consider simulated damage in Decide. The research identifiers are proposals. The viewer uses mesh names for its working anchors.

**Training environment**  
A reusable setting that can host different machines. The meeting priorities are a studio for component inspection and a warehouse for spatial scenarios. The loading dock and construction yard extend these settings. Client-specific workplaces require their own references.

**Spatial hazard layer**  
An independently selectable visualisation of a hazard around the machine. Learners can switch between an external view and the operator's seat to compare what is visible from each position.

The forklift viewer offers a sightline indicator, fixed-pivot rear swing, turning path, stopping illustration and overhead beam. The path lab updates traces and sample sightlines. The [excavator](tests/kubota/motion/notes.md) moves through selected poses and tracks the bucket radius. These activities illustrate geometry only.

**Exploration**  
Learners rotate, zoom in on and inspect the forklift at their own pace. Selecting a hotspot reveals information about that part.

**Guided learning**  
Learners follow a structured pre-start inspection, with prompts directing them to the relevant parts of the forklift.

**Scenario-based assessment**  
Learners identify deliberately introduced defects and hazards, decide what to do and receive immediate feedback on their decisions.
