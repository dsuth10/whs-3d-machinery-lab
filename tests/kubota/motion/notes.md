# KX080-4 motion handoff

## Browser controls

In the [current lesson](https://douglassutherland.com/whs/digger.html), choose Side and Play movement for the sampled paths. The upper slider reads −180° to +180° and covers one turn. The arm displays positive opening from 0° to 125° while the code applies the opposite local rotation. Boom and bucket use the signed offsets below. Adjusting another joint can raise the boom to keep the attachment above the display floor. The viewer does not resolve collisions with other components or scenery.

[Browser rig tests](../../rig_qa.py) compare rod ends with pins at 16 combinations of slider endpoints. [Motion tests](../../motion_qa.py) cover playback, presets and yard controls. These browser checks complement the 221 sampled Blender poses.

## Integration handoff

Use offsets from the folded rest pose. The exported GLB uses +Y for
upper slew and +Z for the boom, arm and bucket. Blender uses +Z for
upper slew and +Y for the three linkage joints, so negate the linkage
angles when transferring a Blender pose to Three.js. To open the stick
outwards from the folded pose, lift the boom first, then rotate the
arm in the negative glTF direction. Positive glTF boom rotation lowers
the boom.

Use the named poses, ordered paths and cylinder metadata in
[motion.json](motion.json). Offsets are coupled by ground clearance,
the machine envelope and the illustrative cylinders. The sampled extrema
describe these paths. A viewer that offers arbitrary independent sliders
needs its own collision and clearance checks.

The initial sweep found that a 125° opening of the arm needs roughly
2.68 m between its pins. The original native arm cylinder reaches about
2.40 m with the study's 35 mm retained-overlap criterion. The motion copy
lengthens the hidden portion of that shaft for the demonstration. The
change carries no OEM stroke claim.

## Validated motion copy

[Browser GLB](excavator-motion.glb) · [Editable Blender project](Kubota-KX080-4-motion.blend) · [Reproduction and checks](check_motion.py)

The motion copy changes the arm shaft from 935.44 mm to 1,320 mm, extending
it inward from its original rod pin while retaining its diameter. The
folded rest pose, pivot locations, barrel and gland geometry, and the
other two cylinders are retained. Both original deliverables and both
original builder scripts were hash-checked. The new GLB was reimported
and checked for hierarchy, pin placement and the updated shaft length.

| Joint | Local glTF axis | Observed offsets from folded pose |
| --- | --- | ---: |
| Upper slew | +Y | 0° to 360° |
| Boom | +Z | −65° to +7° |
| Arm | +Z | −125° to 0° |
| Bucket | +Z | −105° to +8° |

The checks covered 221 distinct poses. Articulation paths were sampled
at no more than 3° change on any joint between samples. Full clockwise
or anticlockwise travel can use the same orientation ring. The run
sampled 0° through 360° every 10° at the folded, low-reach and high
key poses. Animate the scalar slew angle for a full turn. A quaternion
interpolation between 0° and 360° alone produces no turn.

## Cylinder and clearance results

| Cylinder | Rest pin span (mm) | Observed span (mm) | Geometry-derived usable span (mm) | Minimum shaft overlap (mm) |
| --- | ---: | ---: | ---: | ---: |
| Boom | 1,567.93 | 1,544.85–1,679.43 | 1,187.43–1,838.68 | 194.25 |
| Arm | 2,033.56 | 2,033.56–2,681.41 | 1,529.67–2,779.67 | 133.26 |
| Bucket | 1,535.32 | 1,513.54–1,769.73 | 1,163.46–1,799.71 | 64.98 |

The usable spans reserve 35 mm of exposed shaft and 35 mm of shaft
insertion. The highest measured pin-centre gap was 0.0007 mm. The lowest
moving surface stayed 43.68 mm above the ground across the recommended
paths. Full slew minima were 276.40 mm folded, 93.87 mm low-reach and
681.00 mm high. A trial with +8° glTF boom at folded rest left only
10.86 mm beneath a clevis, so the recommendation stops at +7° there.
A trial with +20° glTF bucket hit the arm with three teeth, so the
release gesture stops at +8° along the checked path.

The collision pass checks surface intersections among selected track,
blade, cab, counterweight, boom, arm and bucket meshes. Overlaps within
the intended hinge regions are excluded. The ground check includes all
meshes under `upper`, including hoses and cylinders. Sampling can miss
between-sample contact, internal overlaps, and contact involving other
accessories. The rig has no stability, load, ground-engagement, hard-stop
or OEM envelope validation. Its side-swing joint is fixed.

## Three.js cylinder update

The exported GLB records the folded-state shapes and named nodes. Apply
the four joint offsets first and refresh world transforms. For each
actuator, use its JSON node names. Convert the base and rod pin centres
into the shared carrier's local space, place the barrel frame at the base
and the rod frame at the rod pin, and aim both frames' local +Y from base
to rod. Preserve roll by composing the shortest-arc rotation from the
frame's rest direction to the current direction in carrier-local space
with its rest quaternion. Both cylinders can be posed without scaling
the shaft or barrel at runtime. A check of the raw GLB transforms
confirmed the six frame origins and their local +Y alignment with the
three pin lines. Native Blender constraints perform this update in the
editable file. The browser implements this update in `joints.js`.

## Dates and reproduction

12 December 2026, AEST (UTC+10). The final sample pass ran from
22:15:41.008 to 22:15:45.153. Export and clean GLB reimport verification
completed at 22:15:45.930. Blender 5.2.1 LTS ran in the background with
auto-execution disabled. The live scene and website were outside the run.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/kubota/motion/check_motion.py' -- run
```
