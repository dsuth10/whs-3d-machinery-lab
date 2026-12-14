# Corrected KX080-4 bucket

[Editable motion rig](motion.blend) · [Interactive GLB](excavator.glb) · [Editable scroll shot](kubota.blend) · [Source script](correct_bucket.py) · [Measured checks](checks.json)

[Extended side proof](side-extended.jpg) · [Curl start side proof](side-curl-start.jpg) · [Curled side proof](side-curled.jpg)

The bucket was remodelled using the [CC0 profile](../profile.jpg) and the
project copy of the [manual working-range drawing](../../../output/kx080-check.png)
as visual references. It now has two upper rear mounting ears with
bores around the existing stick pin, an open curved shell and a cutting
edge opposite the pin. Paired steel links connect the retained hydraulic
rod pin to a secondary pin at the bucket ears. The existing pivot
locations and three native cylinder constraints were retained.

## Tooth direction and travel

The side proofs were rendered looking squarely across the upper
structure, with its 28° slew removed from the viewing angle. At extension,
the mouth faces towards the cab. The tooth cutting direction in upper
coordinates is approximately (+0.934, −0.357) in the horizontal/vertical
plane, so the teeth point inwards and down.

The horizontal axis increases towards the cab. The positions below use
the upper structure's origin and remove slew. All five actual bevelled
tooth-tip vertices were found on the saved meshes and tracked through
the curl.

| Tooth position | Frame 110, curl start (mm) | Frame 144, curled (mm) | Inward movement (mm) |
| --- | ---: | ---: | ---: |
| Upper-structure X, each of the five teeth | −5,528.87 | −5,141.49 | 387.38 |
| Centre tooth X relative to bucket pivot | +313.243 | +700.622 | 387.379 |
| Centre tooth X relative to cab-roof centre | −5,224.272 | −4,836.892 | 387.38 |

Every tip moved monotonically towards the cab within the measurement
tolerance. The centre tooth remained below the stick pin at both
ends of the curl. A wider trial produced a shell-to-stick contact, so
the scene uses the checked 36° inward curl.

## Interactive lesson handoff

Angles below are additive offsets from folded rest in degrees. Use
local glTF +Y for upper slew and local glTF +Z for boom, arm and bucket.
The corrected curl is positive about glTF +Z, equivalent to negative
Blender local Y. The earlier negative glTF curl would move this
reoriented bucket the other way.

| Pose | Upper | Boom | Arm | Bucket |
| --- | ---: | ---: | ---: | ---: |
| Extended digging, frame 89 | +28° | −30° | −103° | 0° |
| Curl start, frame 110 | +28° | −45° | −105° | 0° |
| Curled, frame 144 | +28° | −45° | −105° | +36° |

The reimported GLB keeps the `upper → boom → arm → bucket` hierarchy
and the names `bucket_cutting_edge`, `bucket_curved_shell` and
`bucket_tooth_3`. The cylinder pin and frame names are unchanged.
The GLB is the folded-state asset. The existing browser cylinder
update can use the same named pin and frame nodes. Native Blender
constraints move the cylinders in the two Blender files.

## Scroll cues and QA

The 144-frame, 24 fps shot keeps the original cues. Establish 1–8,
upper slew 9–30, boom lift 31–53, arm extension 54–89, raised reposition
90–110, and corrected curl 111–144.

Each saved frame was checked for ground clearance, pivot and cylinder
alignment, stationary undercarriage, and selected major-surface
collisions. Additional bucket-to-stick checks covered the casing,
cutting edge and teeth outside the pin area. Minimum moving-part
clearance was **175.447 mm**. Maximum stick-pin-to-bore radial offset
was **0.000142 mm**, maximum cylinder pin gap **0.0006 mm**, and minimum
cylinder shaft overlap **182.12 mm**. The machine's projected left
boundary was at 39.98% or farther right, leaving the title region
clear of machine geometry.

Folded dimensions stayed at 6,450 mm overall length, 2,200 mm width,
2,540 mm cab height and 2,100 mm arm pin spacing. The corrected bucket
and linkage are illustrative geometry. The links follow the model's
existing rod-pin motion and do not model a measured OEM four-bar
mechanism. Optional hoses and alternate poses remain subject to visual
and collision checks.

The reopened native motion file matched 151 unaffected asset nodes
against the source for parenting, local transforms, constraint targets
and mesh data. The only edit to a retained mesh was the shorter
stick-end boss between the new mounting ears. Source hashes matched
after build, verification and rendering.

## Render timings

13 December 2026, AEST (UTC+10). Durations exclude Blender startup.

| Stage | Start AEST | End AEST | Duration |
| --- | --- | --- | ---: |
| Corrected build, export and motion checks | 21:15:10.468 | 21:15:15.519 | 5.051 s |
| Three 1,920 × 1,080 side proofs | 21:15:17.308 | 21:15:32.039 | 14.731 s |
| Final 144-frame Eevee shot | 21:16:15.891 | 21:17:07.917 | 52.024 s |

The corrected GLB and scene passed a fresh reopen, with the additional
native preservation comparison completed at 21:16:57.235 AEST. All
[144 numbered frames](kubota/frame_0001.jpg) through
[frame 0144](kubota/frame_0144.jpg) decoded as 1,280 × 720 JPEGs and
had distinct hashes. The final frame set is 9,548,619 bytes.

## Reproduce

Run from the workspace root. Blender 5.2.1 LTS uses an isolated
background process with automatic execution disabled. The proof stage
renders the saved animation from orthographic side views. The final
shot is 1,280 × 720 in Eevee.

~~~powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$script = 'tests/kubota/corrected/correct_bucket.py'
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- build
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- proof
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- verify
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python $script -- render
~~~
