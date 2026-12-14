# Pano2VR, Object2VR and Adobe Substance notes

*Prepared for Douglas Sutherland's discussion with Bronwyn Fletcher, Queensland Government OIC: "Media options for L&D Instructional design". Companion to the [3D WHS pilot and workflow brief](https://cursor.com/canvas/store-8671e20f-8960-4349-acc2-00488308aeae/ccce85d2-2524-487a-9df9-eda628916713).*

## The Garden Gnome tools

| Tool | What it does | Link |
| --- | --- | --- |
| **Pano2VR** | Virtual tour authoring software that exports HTML5 and WebXR from 360° panoramas, 360° video and Gaussian splats. Since **version 8** (May 2026) it also loads native `GLB`/`glTF` 3D models. | [ggnome.com/pano2vr](https://ggnome.com/pano2vr/) |
| **Object2VR** | 360° object turntable tool. It plays back pre-rendered or photographed image sequences (`JPEG`, `PNG`, `TIFF`, `PSD`) rather than real-time 3D meshes. | [ggnome.com/object2vr](https://ggnome.com/object2vr/) |
| **Garden Gnome Package Viewer** | Free offline viewer app for `.ggpkg` packages on Windows, Mac, mobile and Meta Quest. It is for viewing only, not authoring. | [ggnome.com/ggpkgviewer](https://ggnome.com/ggpkgviewer/) |

## Is Pano2VR compatible with Adobe Substance?

**No, not directly.** Pano2VR does not open Adobe Substance files (`.sbsar`, `.sbs`, `.spp` or `.ssg`).

Adobe Substance 3D Stager can still be used earlier in the workflow:

- **Models:** Stager exports `GLB`/`glTF` models, which **Pano2VR 8** can load.
- **Spins:** Stager's Orbit/Spin presets export image sequences, which **Object2VR** can turn into a 360° object spin.
- **360° rooms:** Stager's camera tops out at **179°**, and there is no documented 360° equirectangular render. For ray-traced 360° rooms, render out of something like **Blender** instead, then bring the panorama into Pano2VR.

## 3D models with callouts

- **Object2VR** gives ray-traced realism in a browser without a game engine, because it plays back pre-rendered frames. Point or polygon hotspots can be placed on top for pop-up callouts.
- **Pano2VR 8** loads real-time `GLB`/`glTF` models in the browser alongside 360° scenes.
- The **Pano2VR 8.1 beta** lets you wire clickable animations and hover labels directly to named parts of a 3D model in the Skin Editor. Hover labels need a mouse, not touch, so on touch devices the callouts should open on click or tap instead.

## Embedding in Articulate and scoring

Neither Pano2VR nor Object2VR has built-in quizzes or SCORM tracking. To add them to training and scoring without hiring a Unity developer:

1. Export the tour or model as **HTML5**.
2. Embed it in **Articulate Storyline** as a Web Object, or in **Rise** as an iframe.
3. Handle scoring in Storyline or Rise around the embed, or use Pano2VR's skin variables and JavaScript API to pass results.

This keeps the interactive 3D on the web and avoids the cost and lower quality of trying to render heavy 3D inside the authoring tool itself.

## Sources

- https://ggnome.com/pano2vr/
- https://ggnome.com/object2vr/
- https://ggnome.com/ggpkgviewer/
