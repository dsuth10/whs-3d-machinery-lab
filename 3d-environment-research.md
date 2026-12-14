# Learning environments and spatial exercises

Prepared 12 December 2026 for the forklift demonstration on Tuesday 15 December.

## Implemented settings

The [forklift lessons](https://douglassutherland.com/whs/lesson.html) share a studio, warehouse and loading dock. Three.js creates the scenery. At the loading dock, switch between the seat and overhead cameras and choose Move truck to reveal the pedestrian. Path lab also illustrates a turning path, stopping distance and overhead beam using invented values.

The [KX080-4 lesson](https://douglassutherland.com/whs/digger.html) adds a construction yard. Compare Cab view and Overhead view. Sweep layer draws a circle at the current bucket edge radius and a fixed reference near the tail. See [motion evidence](tests/kubota/motion/notes.md).

## What to build and what to reuse

| Approach | Best use in the demonstration | Trade-off |
|---|---|---|
| Procedural Three.js | Create the floor, walls, markings and studio lighting. Store positions and dimensions in metres so an aisle can be widened without editing a model. | Simple geometry is quick to change. Detailed props take more work. [RoomEnvironment](https://threejs.org/docs/pages/RoomEnvironment.html) |
| Modular Blender assets | Export the forklift and bespoke props as separate GLBs. Preserve part names and pivots for selection and animation. | Check scale, materials and pivots after export. [Blender glTF export](https://docs.blender.org/manual/en/3.3/addons/import_export/scene_gltf2.html) and [Three.js GLTFLoader](https://threejs.org/docs/pages/GLTFLoader.html) |
| Existing warehouse kit | Select a rack bay, pallet and cartons. The publisher lists individual GLBs in metres under CC0. | The publisher describes AI-generated assets. Inspect shapes, labels, dimensions and origins before use. [Hardware Store and DIY Warehouse](https://3dassets.dev/packs/hardware-store-and-diy-warehouse) |
| Panorama | Introduce a real workplace from a fixed viewpoint or provide a distant backdrop. | A photograph alone lacks the depth needed to see around a rack from another position. Model nearby obstructions in 3D. [Pano2VR tours and hotspots](https://ggnome.com/doc/pano2vr/toc/) |

## Worked example — a turn at a warehouse corner

1. Choose **Path lab → Warehouse corner**. Predict where the rear and fork tips will travel.
2. Choose **Run illustration**, pause or drag Position along path. **Reveal sweep** shows sampled strips for the rear and fork tips.
3. Select **View from seat** and **Shift stack**. At the start, the cartons intercepted all three sample lines before the move and none afterwards in the browser checks.
4. The lines only test the cartons. Other objects can still obscure the figure. The stack overlap check compares bounding boxes. The exercise gives no score. See [Three.js Raycaster](https://threejs.org/docs/pages/Raycaster.html).

The route, eye position and overlays are illustrative. A measured clearance or visibility claim requires a verified machine configuration, load, steering path and site layout. Keep the original research identifiers FL-02, FL-06, FL-07 and FL-08 when linking the exercise to the [forklift hotspot map](au-heavy-machinery-3d-whs-research-pack.md).

## Reuse and testing

For the presentation, show the source photographs and dimensions, the generated forklift and its hybrid refinement in the comparison viewer. Then open the separate Blender-based lesson in the warehouse. Follow one component from the photograph through to an interactive inspection step. Report processing time, hands-on corrections and review time separately.

Keep environment layout, machinery and lesson data separate. The environment supplies floor level, object placements, obstructions and scene landmarks. The machinery supplies dimensions, parts and camera anchors. The lesson supplies the route, prompts, visible layers and feedback.

Load only selected props. Reuse identical meshes and materials for repeated racks to reduce draw calls. Check touch selection, label visibility, loading and smooth playback on a phone and computer. Keep targets independent of the input device so future headset controllers can select them. [InstancedMesh](https://threejs.org/docs/pages/InstancedMesh.html), [OrbitControls](https://threejs.org/docs/pages/OrbitControls.html) and [WebXRManager](https://threejs.org/docs/pages/WebXRManager.html)

The table records research options. The [browser checks](tests/author_qa.py) exercise the implemented settings. See the [pilot checklist](PILOT.md) for physical device, performance and human review.
