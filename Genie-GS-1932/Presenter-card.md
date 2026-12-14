# From a drawing to a moving lift

**Genie GS-1932 · Five-minute build demonstration**

Open the [Australian sheet, page 1](https://www.genielift.com/docs/default-source/product-specifications/slab-scissor-lifts-%28ansi%29-or-electric-and-bi-energy-lifts-%28ce%29/en-au/2026/gs-1932-product-specifications-2026-en-au.pdf#page=1) and the [workshop](https://douglassutherland.com/whs/workshop.html) side by side. Keep the saved PDF and demonstration.html handy for offline use.

## 1 · Ask which height to model

“Which number tells us where the platform stops?” Find A and B. The floor rises from **0.89 m to 5.64 m**. That makes 4.75 m of movement. The 7.64 m working height adds a 2 m allowance for a person.

## 2 · Build the base in Blender

For a fresh build, use a separate Blender instance with an empty scene. In the Text Editor open **build_genie_rehearsal.py**, select **Run Script**, then return to Layout. For the prepared version open **GS-1932-rehearsal.blend** at frame 1.

Show the initial base. Compare the 1.88 m length, 0.81 m width and 1.55 m wheelbase with F, G and H. Explain that the script builds editable objects from dimensions.

## 3 · Reveal the moving parts

Use the eye icons in the Outliner. Reveal **02 Crossed links and pins**. Count the three crossed pairs on one side. Follow one sliding end. Reveal **03 Platform**, **04 Fixed rails** and **05 Sliding deck and rails** in order.

## 4 · Play, pause and reverse

Switch to camera view with **Numpad 0**. Press **Space** to play or pause. Drag backwards on the timeline to retrace the motion. The sequence compresses the timing into 15 seconds.

**132** · Floor reaches 5.64 m. **168** · Amber deck extends 0.91 m, giving 2.79 m overall. **228** · Deck returns. **348** · Floor returns to 0.89 m.

## 5 · Show how we checked the model

All four corners stayed level across 719 samples. The 1.82 m link length and pivot locations are estimates. Ask what further evidence would be needed before using the animation for instruction.

**If Blender is unavailable**, open demonstration.html, choose **Start from the base**, reveal the arms and deck, then move both sliders. Use the seven studies below to discuss the next machine.
