# Construction yard staging handover

**Work window:** 12 December 2026, 10:07:43–10:11:35 pm AEST (Brisbane). **Scope:** only the two staged copies, new `tests/yard-stage/yard.js`, `tests/yard_qa.py` and this note. No neighbouring site files were written.

## Integration status

The coordinator integrated the stage into the [live lesson](https://douglassutherland.com/whs/digger.html) and verified it online and offline. The live orange ring tracks bucket radius. The original staging files below retain the fixed ring for comparison. Use [motion QA](motion_qa.py) for the current implementation.

## What changed

- Added a stylised, toggleable construction-yard set with pallet loads, crate, barrier and an illustrative pedestrian figure.
- Added a separate toggle for the diagrammatic sweep ring and a narrow trace that follows the upper-structure pivot as its pose changes.
- Added Cab view and Overhead view buttons plus a separate observation prompt with explanatory feedback. Existing seven part definitions and three questions in the staged `digger.js` remain intact.
- Used only `BoxGeometry`, `CylinderGeometry`, `SphereGeometry` and `RingGeometry` for the yard meshes, alongside Three.js scene/material primitives already used by the viewer.

## Controls

- Yard: on/off; Sweep layer: on/off.
- Cab view and Overhead view set the observation camera. Overview uses the original view reset.
- Construction yard observation asks which camera framing gives a broader layout overview. Existing Explore parts and Test yourself controls remain separate.

## Verification and limitations

- `python tests/yard_qa.py`: passed (`yard staging static checks passed; JavaScript syntax passed`).
- The QA script checks staged HTML hooks, preservation of seven parts and the existing question set, allowed geometry names and JavaScript syntax with Node. This is static QA only; the coordinator subsequently ran browser checks on the integrated build.
- No `offline_lesson.py digger` build was run: that command resolves and writes output under the neighbouring site checkout, which is outside the requested local-only staging scope. The coordinator built the integrated version separately.
- Yard dimensions, prop placement, pedestrian placement, camera position and sweep radius are invented diagrammatic values. The sweep ring is not a measured turning envelope; views do not establish actual operator visibility, clearances, safe distances, machine behaviour or operating limits. No collision or hazard simulation is present.
- Cab camera is an illustrative camera pose, not a validated operator eye point. Check model alignment, touch layout, camera framing and browser performance in the site build.
