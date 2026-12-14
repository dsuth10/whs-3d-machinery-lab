# TRELLIS.2 forklift calibration review

[Textured dashboard preview](texture.png) · [Shape dashboard preview](shape.png) · [Calibration input](../input/forklift.png)

Both dashboard images are 512 × 512 RGBA PNGs with verified clear background
pixels and opaque subject pixels. The shared orthographic front three-quarter
angle shows both fork tips, the mast, overhead guard and near-side tyres.
Blender 5.2.1 LTS ran in separate factory-startup background processes. Cycles
used the CPU with 12 threads and 24 samples. Review changes were limited to
lighting and camera placement in memory. The live Blender scene was untouched.

## Import and file checks

| Check | Shape | Textured |
| --- | ---: | ---: |
| Original GLB size (bytes) | 24,832,412 | 2,966,280 |
| Imported mesh objects | 1 | 1 |
| Imported vertices | 684,822 | 59,612 |
| Imported edges | 2,070,015 | 124,447 |
| Imported triangles | 1,383,784 | 67,398 |
| Materials | 1 | 1 |
| UV layers | 0 | 1 |
| Embedded images loaded | 0 | 2 at 1,024 × 1,024 |
| Dashboard PNG size (bytes) | 178,306 | 189,917 |

Both scenes imported successfully as one `Mesh_0` object with finite vertex
coordinates and triangle faces. Counts are from Blender after import. Component
names and separate hotspot targets would need to be authored. The original
[shape GLB](../trellis/forklift-shape-512-20261212052209/forklift-shape-512-20261212052209_00001_.glb)
and [textured GLB](../trellis/forklift-texture-512-20261212052326/forklift-texture-512-20261212052326_00001_.glb)
were read in place. Their SHA-256 hashes match the generation records, and
the input PNG hash matches both records.

## Visual comparison

- **Textured GLB.** The main view recovers the orange counterweight and engine
  cover, black tyres, dark guard and mast, and both forks. The forks are darker
  than the reference steel and have softened tips and uneven edges. The engine
  cover and counterweight show irregular seams and openings where the
  reference has clean panels and small vents. Thin orange or light flecks
  appear along some guard rails.
- **Textured opposite and rear three-quarter views.** Both show small holes or
  missing patches in the visible wheel faces. The rim and hub outlines are
  irregular, and the body openings and rough seams remain visible. The rear
  view exposes a dark inset patch on the counterweight in place of the
  reference's small individual lamps. These views were inspected separately
  from the dashboard view.
- **Shape GLB.** The silhouette retains the two fork blades, upright mast,
  open roof guard, seat and larger front tyres. The fork tips and panel edges
  are softened, the mast and carriage details are simplified, and the side
  body has irregular gaps. The opposite-front inspection also showed small
  wheel-face holes. The grey finish comes from the single untextured material.

## Scale

The imported bounds in length × width × height order are about
`1.00015 × 0.36779 × 0.58375` Blender units for shape and
`0.99991 × 0.36775 × 0.58346` for texture. Both exports have a longest
dimension of about one unit. Their physical scale was unverified.

As a proportional check only, fitting each to the source object's 3,830 mm
length gives about 1,408–1,409 mm width and 2,235 mm height. The calibration
source is 1,330 mm wide and 2,290 mm high. Fork clearances, wheel geometry
and other safety-critical measurements need separate validation for training.
These assets support the calibration demonstration.

## Timings

12 December 2026, AEST (UTC+10). Review measurements exclude Blender startup.
The end of each render includes writing the PNG.

| Stage | Start AEST | End AEST | Elapsed |
| --- | --- | --- | ---: |
| Shape generation, recorded in run log | 15:22:10.425 | 15:22:29.462 | 19.037 s |
| Texture generation, recorded in run log | 15:23:27.521 | 15:23:49.087 | 21.566 s |
| Initial shape review, import and two angle checks | 15:23:53.271 | 15:23:56.301 | 3.030 s |
| Shape dashboard review, import through PNG | 15:24:27.065 | 15:24:28.825 | 1.760 s |
| Shape dashboard review, import | 15:24:27.065 | 15:24:27.581 | 0.516 s |
| Shape dashboard render | 15:24:27.630 | 15:24:28.825 | 1.196 s |
| Textured review, import through last PNG | 15:24:30.886 | 15:24:34.804 | 3.918 s |
| Textured import | 15:24:30.886 | 15:24:31.005 | 0.119 s |
| Textured dashboard render | 15:24:31.077 | 15:24:31.983 | 0.907 s |
| Textured opposite-side render | 15:24:31.984 | 15:24:33.408 | 1.424 s |
| Textured rear render | 15:24:33.410 | 15:24:34.804 | 1.395 s |

## Reseeded texture check

[Matched front view](reseed.png) · [Opposite rear view](reseed-back.png) · [Original reseeded GLB](../trellis/forklift-texture-512-reseed-20261212052408/forklift-texture-512-reseed-20261212052408_00001_.glb)

The reseed imported cleanly as one mesh with 62,007 vertices, 66,934
triangles, one UV layer and two embedded 1,024 × 1,024 images. The original
3,008,652-byte GLB matched its recorded SHA-256 after rendering. Its long
axis changed from Blender Y to X, so the previews align the cameras to
the forklift's orientation. Both PNGs are 512 × 512 with transparency.

Fitting the bounds to the calibration object's 3,830 mm length gives about
1,329 mm width and 2,298 mm height, closer to the calibration
1,330 × 2,290 mm than the first textured result at 1,409 × 2,235 mm.
This comparison measures proportions only. The reseed has a clear
fork, mast and guard silhouette, and the visible wheel faces show less
obvious off-centre damage. It introduces two broad dark rear slots absent
from the input. The opposite rear view also exposes faceted paint edges
and irregular vent openings.

On 12 December 2026 AEST, the aligned CPU check ran from 15:27:15.152 to
15:27:17.360 (2.208 s excluding Blender startup). Import took 0.114 s.
The front render ran from 15:27:15.339 to 15:27:16.180 (0.841 s) and
the opposite rear render from 15:27:16.181 to 15:27:17.360 (1.179 s).
