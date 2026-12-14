# Corrected bucket opening verification

[Detailed samples](opening-results.json) · [Blender verification script](check_opening.py)

The saved [corrected rig](../corrected/motion.blend) was opened in isolated
Blender with script execution disabled. The verification sampled every
integer bucket angle from −69° to +36° about local glTF +Z, with boom,
arm and upper held fixed in each pose. The 424 samples were checked in
memory. The source rig and referenced scripts and data matched their
starting hashes. This was a geometry and rig check with no render or
asset export.

| Pose | glTF slew, boom, arm | Passing bucket offsets | Lowest moving part above ground across the full sweep | Estimated vertical-down flank |
| --- | --- | --- | ---: | ---: |
| Reach | +28°, −30°, −103° | −69° to +36° | 681.00 mm | −68.8866° |
| Curl start | +28°, −45°, −105° | −69° to +36° | 681.00 mm | −51.8865° |
| Folded | 0°, 0°, 0° | −62° to +36° | −14.742 mm at −69° | Outside sampled interval |
| Raised | +28°, −55°, −110° | −69° to +36° | 681.00 mm | −36.8866° |

## Reach vertical opening

At **−69°**, the measured centre-tooth cutting flank lies **0.1134°
from vertical down**, leaning away from the cab. Its tip is **210.5623 mm
below** and **0.4168 mm farther from the cab** than the tail of that
flank. This uses an actual long edge on the bevelled tooth mesh after
removing upper slew. The exact alignment estimate is approximately
**−68.89°**, inferred from the measured residual at the sampled angle.

## Ground, contact and cylinder limits

The check uses the existing major-mesh collision tests, the stricter
bucket-to-stick screen outside the primary hinge and a 25 mm ground
margin for moving parts. No major-mesh or bucket-to-stick contacts were
detected at the sampled angles. In the folded pose, the lowest bucket
wear rib penetrated the ground at −69° to −67°. Samples from −66° to
−63° cleared the ground by less than 25 mm. At −62° the clearance
was 29.866 mm and at −60° it was 43.485 mm.

Across all four sweeps, the bucket cylinder spanned **1,513.53–1,652.59 mm**
between pins. The minimum shaft insertion and exposed shaft across the
three cylinders were **182.12 mm** and **385.07 mm** respectively.
The largest cylinder endpoint gap was **0.0006 mm**, and the largest
stick pin to bore radial offset was **0.000045 mm**. No sample breached
the cylinder thresholds.

## Interactive lesson recommendation

Keep **+36° glTF** as the curl endpoint in all four poses. Use **−69°**
as the Reach opening stop to show the vertical teeth. Curl start and
Raised also cleared that stop at their tested boom and arm settings.
Use **−60°** for the folded opening stop to leave margin above the first
passing sample. For one shared slider across these four fixed
configurations, use **−60° to +36°**. If boom and arm can also move,
use pose-dependent clearance checks before allowing the wider opening.

These limits come from sampled model geometry and illustrative margins.
They apply to the recorded poses and use surface checks at 1° increments.

## Run record

13 December 2026, AEST (UTC+10). The isolated Blender run took **9.084 s**
from **21:23:34.080** to **21:23:43.164**, excluding process startup.

~~~powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/kubota/opening/check_opening.py'
~~~
