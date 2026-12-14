# Scroll-film prototype handover

The two scenes are separate, editable Blender projects. Both use a dark
charcoal cyclorama, cool key lighting, amber edge lighting and a grounded
floor. The Toyota asset is the existing
[8FG25 study GLB](../toyota/model/toyota.glb). All output is local.

## Shots

| Shot | Editable scene | Frame range | Timing at 24 fps |
| --- | --- | --- | ---: |
| Forklift orbit and dolly | [scroll-film.blend](scroll-film.blend) | [frames/frame_0001.jpg](frames/frame_0001.jpg) to [frames/frame_0084.jpg](frames/frame_0084.jpg) | 3.50 s |
| Safety asset tracking | [detail.blend](detail.blend) | [detail/frame_0001.jpg](detail/frame_0001.jpg) to [detail/frame_0064.jpg](detail/frame_0064.jpg) | 2.67 s |

Both sequences use 1,280 × 720 JPEG at quality 90. The forklift opens
large on the right, with clear space on the left. The final approach
crops the lower body to feature the overhead guard. The second shot
tracks past the cones into the yellow bollard and steel rail. Some
near cones traverse the lower-left as the camera passes them. The amber
highlight changes position, aim and intensity across the shot.

Start, midpoint and end images were inspected for framing. Both Blender
files were reopened with auto-execution disabled. Camera, aim and lens
keyframes were verified in the saved files. The tracking shot light
also has verified transform and intensity keyframes.

## Final render measurements

13 December 2026, AEST (UTC+10). Durations include Eevee initialisation
within each render process and JPEG writes. They exclude Blender
startup and the earlier framing previews.

| Shot | Final batch start | Final batch end | Elapsed | First frame | Total JPEG bytes |
| --- | --- | --- | ---: | ---: | ---: |
| Forklift | 20:43:29.575 | 20:43:58.075 | 28.499 s | 11.141 s | 7,799,424 |
| Safety assets | 20:43:59.906 | 20:44:22.359 | 22.452 s | 10.890 s | 4,615,540 |

All 148 final frames decoded as 1,280 × 720 JPEGs, with continuous
numbering and unique frame hashes within each shot.

## Reusable safety assets

[safety-assets.blend](safety-assets.blend) contains the original editable
meshes in three named collections. Each GLB reimported at its local
origin with the base at ground height and all parts under one named root.
Measurements are modelled prototype dimensions.

| GLB | Length × width × height (mm) | Mesh parts | Triangles | Bytes |
| --- | --- | ---: | ---: | ---: |
| [cone.glb](cone.glb) | 390 × 390 × 720 | 10 | 3,032 | 113,420 |
| [bollard.glb](bollard.glb) | 300 × 300 × 1,090 | 14 | 3,444 | 112,932 |
| [rail.glb](rail.glb) | 2,400 × 420 × 1,120 | 38 | 6,760 | 309,604 |

The cone includes a weighted base, stacking recess and two reflective
bands. The bollard has diagonal black bands, a baseplate, washers and
hex bolts. The rail includes two steel beams, posts, brackets, baseplates
and anchor fasteners. [Machine-readable asset checks](asset-checks.json)

## Reproduce

[build_scroll_film.py](build_scroll_film.py) builds the asset pack and
both self-contained shot files. Run from the workspace root with Blender
5.2.1 LTS. Eevee uses 32 temporal samples. The commands replace the
corresponding prototype files.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$script = 'tests/scroll-film/build_scroll_film.py'
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- assets
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- build hero eevee
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- build detail eevee
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- render hero 1 84
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- render detail 1 64
```
