# Kubota articulated scroll shot

[Editable scene](kubota.blend) · [First frame](kubota/frame_0001.jpg) · [Last frame](kubota/frame_0144.jpg) · [Build and verification script](build_kubota_shot.py)

The shot is 144 numbered 1,280 × 720 JPEGs at 24 fps, giving a six-second
timeline. The background, lighting and floor material use the existing
scroll-film studio. A gentle camera orbit and dolly keep the whole
excavator in view on the right. The source is the existing
[motion rig](../kubota/motion/Kubota-KX080-4-motion.blend), with poses read
from [motion.json](../kubota/motion/motion.json).

## Website cues

Frame ranges are inclusive. Time ranges use a zero-based start and an
exclusive end.

| Frames | Time (s) | Movement |
| --- | ---: | --- |
| 0001–0008 | 0.000–0.333 | Establish the folded machine |
| 0009–0030 | 0.333–1.250 | Upper slews +28° while the tracks and blade stay fixed |
| 0031–0053 | 1.250–2.208 | Boom lifts to +28° about Blender local Y |
| 0054–0089 | 2.208–3.708 | Arm opens through half-open to +103° about Blender local Y |
| 0090–0110 | 3.708–4.583 | Boom and arm pass through the raised pose into the bucket demonstration pose |
| 0111–0144 | 4.583–6.000 | Bucket curls +105° about Blender local Y |

The same ranges are saved as timeline markers. Control rotations are
authored keys in the scene, with coupled easing along the source paths.
Upper slew matches the positive glTF Y direction. The boom, arm and
bucket use Blender local +Y, so these angles have the opposite sign
when expressed as rotations about glTF local +Z.

## Framing, clearance and cylinders

The machine's projected mesh bounds across all 144 frames span
38.93%–98.22% of the image width from the left. They span
17.93%–90.61% of the height measured from the bottom. The first 38% of
the canvas is clear of machine geometry throughout. The studio floor and
lighting continue into that title area.

Every authored frame preserved all 43 undercarriage transforms. The
minimum moving-part ground clearance was 276.40 mm. The selected major
surfaces passed the motion study's collision checks at every frame.
The native cylinders followed both pin markers throughout.

| Cylinder | Span range (mm) | Maximum pin-centre gap (mm) | Minimum shaft overlap (mm) |
| --- | ---: | ---: | ---: |
| Boom | 1,567.93–1,676.80 | 0.0004 | 196.88 |
| Arm | 2,033.56–2,608.30 | 0.0006 | 206.37 |
| Bucket | 1,513.53–1,769.73 | 0.0005 | 64.98 |

The geometry, clearances and motions are model-derived. The checks
cover authored frame positions, with the existing hinge contact
allowances and selected mesh pairs from the motion study. Hoses and
auxiliary links remain illustrative.

## Render timings

13 December 2026, AEST (UTC+10). The measured render includes Eevee
initialisation and all JPEG writes. It excludes Blender process startup.

| Milestone | AEST |
| --- | --- |
| Scene build and per-frame checks started | 21:05:09.160 |
| Scene saved | 21:05:13.221 |
| Final render started | 21:05:22.587 |
| Frame 0001 written | 21:05:36.198 |
| Frame 0144 written | 21:06:14.470 |
| Render and source hash checks completed | 21:06:14.474 |
| Fresh reopen and repeated per-frame verification completed | 21:06:40.032 |

The final batch took **51.885 s**. The first frame took 13.610 s and the
other 143 averaged about 0.268 s each. All 144 numbered JPEGs decoded at
1,280 × 720 and had distinct hashes. The sequence occupies 9,446,846 bytes.
Frames 0001, 0053, 0089, 0110 and 0144 were visually inspected. The source
rig, motion data, motion checker and shared studio script matched their
original hashes.

## Reproduce

Run from the workspace root with Blender 5.2.1 LTS. Eevee uses 32 temporal
samples. The commands write the scene and JPEGs into the scroll-film folder.

~~~powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$script = 'tests/scroll-film/build_kubota_shot.py'
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- build
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- verify
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- render 1 144
~~~
