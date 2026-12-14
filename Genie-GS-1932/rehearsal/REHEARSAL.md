# GS-1932 Blender rehearsal

[Prepared Blender file](GS-1932-rehearsal.blend) · [Repeatable builder](build_genie_rehearsal.py) · [Endpoint and motion checks](checks.json) · [Genie AU specification, p. 1](../GS-1932-2026-en-AU.pdf#page=1)

## Presentation sequence

Allow about 90 seconds for the reveal and 15 seconds for playback.

1. Open the prepared file in a separate Blender instance. It starts at
   frame 1 with only the blue chassis and wheels visible.
2. In the Outliner, toggle the **eye** for **02 Crossed links and pins**.
   Show the two diagonals per side of each stage, the centre pins and
   the end carriages. The lower and upper links share a fixed end and
   a sliding end at each level.
3. Reveal **03 Platform**, then **04 Fixed rails**, then **05 Sliding
   deck and rails**. The amber parts are the separate extension module.
4. Press **Numpad 0** for the full-height camera, then **Space** to play.
   Pause at frame **132** to show full lift with the deck retracted.
   At frame **168**, the deck is fully extended and the platform stays
   level at the same height. At frame **228** the deck is in again.
   Frame **348** is the stowed return. Timeline markers name the cues.

The 24 fps sequence raises over 5 seconds, extends over 1.5 seconds,
holds for 1 second, retracts over 1.5 seconds and lowers over 5 seconds.
It includes short holds at the beginning and end. The source sheet
lists 33 seconds to raise and 30 seconds to lower. Playback is
time-compressed for the rehearsal.

## Build it afresh in the room

In a **separate Blender instance**, start with an empty scene. In a
fresh General template, select and delete the default cube, camera and
light before continuing. In Blender's **Text Editor**, open
`build_genie_rehearsal.py` and choose **Run Script**. Go to **Layout**
and follow the reveal above. The script checks that the current scene
is empty before adding anything. Use **Save As** to keep the live build
as a separate rehearsal copy.

The script generates editable geometry, groups, controls, keyframes
and a camera. Playback uses native Blender constraints and simple
driver expressions. The saved file reopens and plays with automatic
script execution disabled.

To reproduce the saved package in a background process from the
workspace root, run:

~~~powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$script = 'Genie-GS-1932/rehearsal/build_genie_rehearsal.py'
& $blender --background --factory-startup --disable-autoexec --threads 8 --python-exit-code 2 --python $script -- build
& $blender --background --factory-startup --disable-autoexec --threads 8 --python-exit-code 2 --python $script -- verify
~~~

## Checks and assumptions

| Measurement | Verified |
| --- | ---: |
| Stowed floor height | 0.890 m |
| Raised floor height | 5.640 m |
| Deck travel | 0.910 m |
| Main platform outside length × width | 1.880 × 0.780 m |
| Extended overall length | 2.790 m |
| Stowed overall width × height | 0.810 × 2.000 m |
| Wheelbase | 1.550 m |

The two side packs use three crossed stages each with 12 rigid links
in total. The 1,820 mm pin-to-pin length is a schematic design input.
The platform controller derives the sliding pin position from that
length and the stage rise. The largest measured link-length and pin
alignment deviations across 719 frame and half-frame samples were
0.000168 mm and 0.000267 mm. The four platform corners stayed level
throughout. The camera and five-stage visibility sequence were also
checked after reopening.

Page 1 supplies the machine envelope, deck travel and 310 × 110 mm
rounded tyre sizes. It gives 5.64 m platform height and separately
7.64 m working height. The frame, pins, guide carriages and nesting
rails in this file are schematic. Guardrail posts include small caps
to meet the rounded 2.00 m stowed envelope. The model represents a
level-floor geometry demonstration. Hydraulic actuation, steering,
interlocks, capacity and real operating limits are outside its scope.

The saved build took **0.434 s** and fresh reopen and verification
took **0.343 s**, excluding Blender startup, on **13 December 2026 AEST**.
The final file was saved at **22:11:21.517 AEST**.
