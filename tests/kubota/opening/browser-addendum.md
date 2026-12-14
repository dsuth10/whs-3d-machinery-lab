# Browser preset opening check

13 December 2026 AEST. The corrected native rig passed every 1° sample
from **−69° to +36° about local glTF +Z** at all four browser presets.
The earlier sweep and source files were preserved.

| Preset | Upper, boom, arm (glTF degrees) | Estimated bucket offset for vertical-down cutting flank |
| --- | --- | ---: |
| Reach | 0°, −30°, −103° | −68.8866° |
| Curl start | 0°, −45°, −105° | −51.8866° |
| Raised | 0°, −65°, −110° | −26.8866° |
| Turned | +28°, −30°, −103° | −68.8866° |

At −69° in Reach and Turned, the measured centre-tooth flank was
0.1134° from vertical down. Its tip was 210.5623 mm below and 0.4168 mm
farther from the cab than the tail of the measured flank. Changing slew
alone produced the same measurement with slew removed. Raised was
checked at −65° boom, so its vertical-down bucket angle shifts by 10°
from the earlier −55° boom check.

The 424 samples had no detected major-mesh or bucket-to-stick contact.
Minimum moving-part clearance was 681.00 mm; maximum cylinder pin gap
was 0.0007 mm. The bucket cylinder spanned 1,513.53–1,652.59 mm. Across
all cylinders, minimum shaft insertion was 182.12 mm and minimum
exposed shaft was 385.07 mm. The sampled poses passed the existing
25 mm ground, 35 mm shaft and 0.10 mm pin-gap criteria.

Use −69° to +36° at these four fixed presets. Preserve the earlier
folded-pose clamp. Independent or blended boom and arm positions
need their own clearance checks.

The isolated Blender check finished at 21:25:43.601 AEST and took
9.002 s excluding startup. [Browser results](browser-results.json) · [Verification script](check_browser_opening.py)
