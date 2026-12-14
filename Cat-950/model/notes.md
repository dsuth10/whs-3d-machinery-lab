# Cat 950 standard-lift first model

[Editable Blender project](Cat-950.blend) · [Browser GLB](Cat-950.glb) · [1,600 × 900 studio hero](Cat-950-hero.jpg) · [Rebuild script](build_cat950.py) · [Measured QA](qa.json)

The model depicts the standard-lift Z-bar 950 with Bridgestone 23.5R25
VJT L3 radial tyres and the 3.1 m³ general-purpose pin-on bucket with a
smooth, segmented bolt-on cutting edge. The geometry was anchored to
the local [technical specifications](../references/Cat-950-Technical-Specifications.pdf)
pp. 2–5, the [side and top drawing](../references/page-004.png), and the
third value column on PDF p. 11. That column identifies the 3.10 m³
bolt-on-edge option, 2,927 mm bucket width and 8,238 mm overall length.
The six [gallery references](../references/gallery.tsv) informed the
bodywork, wheel profile, access steps, cab glazing, lamps and linkage.
Their hashes matched the supplied manifest. The model has original
materials and geometry and omits logo decals.

## Measured geometry

Native Blender and clean GLB reimport agreed for the dimensions below,
to the precision shown. The loader is straight, with the bucket floor
level and the leading edge at nominal ground level.

| Dimension | Reference (mm) | Model (mm) |
| --- | ---: | ---: |
| Wheelbase | 3,350 | 3,350 |
| Width over loaded tyre bulges | 2,824 | 2,824 |
| Tyre centre spacing | 2,140 | 2,140 |
| Axle centre above ground | 734 | 734 |
| Height to top of ROPS | 3,456 | 3,456 |
| Height to top of hood | 2,695 | 2,695 |
| Height to top of exhaust | 3,408 | 3,408 |
| Height to top of beacon | 3,736 | 3,736 |
| Rear axle to hitch | 1,675 | 1,675 |
| Rear axle to counterweight edge | 1,942 | 1,942 |
| Belly guard clearance | 354 | 354 |
| Length without bucket | 6,797 | 6,797 |
| Width of smooth-edge GP bucket | 2,927 | 2,927 |
| Overall length with bucket level | 8,238 | 8,238 |

The wheel centres are 734 mm above ground. The 25-inch designation is
represented by a 635 mm nominal rim bead-seat diameter. The rounded
tyre meshes have flattened contact patches and match the 2,824 mm
loaded width. The catalogue's 2,800 mm unloaded width describes a
different condition. The modelled static vertical tyre height is
1,541.6 mm. Its free diameter, sidewall and tread dimensions are
illustrative. The loader specifications give a 787 mm rolling radius
for standard L3 tyres as part of the transmission test conditions.
The bucket pin in the study sits at 624 mm. The catalogue uses that
number for carry height, so the pin and edge heights in this scene
are presentation geometry anchored to the published envelope.

## Editable groups

Blender uses metres, front towards −X and +Z up. In glTF, +Y is up
and Blender +Y maps to glTF −Z. The named empties are retained in
the exported hierarchy and their world-space origins were checked.

| Blender control | Parent | Blender axis | glTF axis |
| --- | --- | --- | --- |
| `rear_frame` | Scene root | Base | Base |
| `front_frame` | `rear_frame` | +Z articulation | +Y |
| `rear_axle_oscillation` | `rear_frame` | +X oscillation | +X |
| `lift_arms` | `front_frame` | +Y lift pin | −Z |
| `tilt_bellcrank` | `lift_arms` | +Y bellcrank pin | −Z |
| `tilt_link` | `tilt_bellcrank` | +Y link pin | −Z |
| `bucket` | `lift_arms` | +Y bucket pin | −Z |
| Four `wheel_*` nodes | Front axle or rear oscillating axle | +Y axle | −Z |

The reopened Blender file passed independent transform checks for the
front frame, rear axle, lift arms, bellcrank and bucket. The geometry
moved with its named parent while the chosen stationary reference
stayed fixed. Steering, lift and tilt cylinder ends have named pin
markers for future rigging. Cylinders, hoses and the Z-bar link shapes
remain static in this first model. There is no motion solver or
collision envelope.

## Scope and files

The GLB has 389 nodes, including 366 mesh objects, 169,834 triangles and
24 materials. It is self-contained and was reimported into an empty
Blender scene with matching dimensions, hierarchy and glazing mode.
The native scene has additional studio lighting and material surface
detail. The hero's projected model bounds have at least 7.9% vertical
and 10.3% horizontal clearance at the nearest image edges.

The supplied drawings establish the major dimensions and layout.
Exact panel sections, pin coordinates beyond the specified datum
points, fastener sizes, tread pattern, bucket internal volume and
running clearances remain approximations. The 3.1 m³ rating identifies
the reference bucket variant. The model has no measured payload,
strength or protective-structure certification.

## Reproduce

Run from the workspace root in separate Blender 5.2.1 LTS background
processes. The hero uses CPU Cycles with up to 64 samples and denoising.
The commands regenerate this folder's build outputs. The existing
Blender session and reference files were preserved.

~~~powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$script = 'Cat-950/model/build_cat950.py'
& $blender --background --factory-startup --disable-autoexec --threads 16 --python-exit-code 2 --python $script -- build
& $blender --background --factory-startup --disable-autoexec --threads 16 --python-exit-code 2 --python $script -- hero
& $blender --background --factory-startup --disable-autoexec --threads 6 --python-exit-code 2 --python $script -- inspect
~~~

## Final timings

13 December 2026, AEST (UTC+10). Timings exclude Blender startup.

| Stage | Start AEST | End AEST |
| --- | --- | --- |
| Geometry build and measurement | 21:54:34.334 | 21:54:38.637 |
| GLB export | 21:54:38.637 | 21:54:39.486 |
| Native scene saved | | 21:54:39.625 |
| Native reopen and clean GLB reimport complete | | 21:54:40.716 |
| Final hero render and write | 21:54:42.601 | 21:55:04.637 |
| Final framing and pivot checks complete | | 21:55:32.682 |

The build and reopen checks took 6.383 s. The final hero render took
22.035 s. The GLB is 5,707,340 bytes and the hero is 205,763 bytes.
