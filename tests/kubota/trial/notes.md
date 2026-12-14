# Kubota KX080-4 local TRELLIS.2 feasibility trial

**Result.** One local textured inference produced a recognisable single tracked excavator. The four orbit renders show the main boom and stick, bucket, blade, cab and tracks. I found no separate rear excavator or extra boom in the renders. The output is suitable as a feasibility sample. It needs geometry and scale review before it can be used as a model-specific training asset.

## Input and foreground mask

The [960 × 628 source photograph](../profile.jpg) is credited to W.carter (CC0, as supplied). The right-facing tracked Kubota is in the foreground. The wheeled machine and its boom overlap the left side and top of the Kubota cab. The 223,292-byte original and its local ComfyUI input copy matched SHA-256 `9cb7a7f40de12cb22daa39bc68e30113f6611ab4f8871a6f4d645224fb039548`.

1. The installed BiRefNet node removed much of the surroundings but retained the rear boom above and beside the cab. I rejected that [automatic mask](01-automatic-mask/mask-preview.png) after inspecting its [512-pixel crop](01-automatic-mask/model-input-preview.png).
2. I hand-traced the exclusion boundary at the cab overlap in source-image coordinates and saved the [guide PNG](foreground-guide.png) and [polygon coordinates](foreground-guide-polygon.json). The native `LoadImageMask` and `MaskComposite` nodes multiplied the guide by the BiRefNet mask. `ImageCropToMask` used a 512 × 512 black-background crop with padding factor 1.05 and mask growth 0.
3. I inspected the [final mask](03-trellis-textured/mask-preview.png) and [exact conditioning image](03-trellis-textured/model-input-preview.png). The independent rear boom was removed and the foreground boom, cylinder gaps, bucket, blade and tracks remained visible. Thin overlap edges remain approximate, particularly around the cab roof. Reflections and cast shadows within the foreground silhouette remain in the image.

## Run and settings

Times are AEST (UTC+10) on 12 December 2026. This was ComfyUI 0.47.3 on the local RTX 3080 with 10,240 MiB VRAM. Both local queue endpoints were checked before each submission. They were idle at completion.

| Stage | Execution start | Execution end | Elapsed |
| --- | --- | --- | ---: |
| [BiRefNet mask preview](01-automatic-mask/run.json) | 16:03:00.061 | 16:03:01.427 | 1.366 s |
| [Guided mask preview](02-guided-mask/run.json) | 16:03:47.107 | 16:03:47.264 | 0.157 s |
| [Textured GLB and four orbit renders](03-trellis-textured/run.json) | 16:04:33.723 | 16:05:44.777 | 71.054 s |

- Prompt ID `2090b2a0-c514-4114-8833-73965b22a4cc`. The 71.054 s bracket includes export and the four renders and excludes mask authoring, input registration and output retrieval. Sampled GPU peak was **9,727 MiB** device-wide at roughly two-second intervals.
- Native TRELLIS.2 INT8, DINOv3-L, 32-voxel structure grid, batch size one, 512 shape stage, and no high-resolution cascade. Structure, shape and texture seeds were **80, 804 and 408**, with **12, 20 and 12** Euler steps. Target decimation was 70,000 faces and the texture atlas was 1,024 × 1,024.
- The mask and crop upstream nodes were cached from the preview pass. The structure, shape and texture samplers ran. Both preview jobs and the single 3D job succeeded. I used no corrective inference retry because the mask removed the distinct rear boom and the one-view geometry limitations did not point to a specific correction.
- The [API workflow](03-trellis-textured/workflow-api.json), [server history](03-trellis-textured/history.json), [GPU samples](03-trellis-textured/gpu.csv) and [system stats](03-trellis-textured/system-stats.json) preserve the exact graph and measurements. No downloads, cloud inference or rentals were used. Blender and the website were untouched.

## Export and visual review

- [Original GLB](03-trellis-textured/kubota-kx080-4.glb) · [structural validation](03-trellis-textured/glb-validation.json)
- [Orbit 1](03-trellis-textured/glb-preview-01.png) · [Orbit 2](03-trellis-textured/glb-preview-02.png) · [Orbit 3](03-trellis-textured/glb-preview-03.png) · [Orbit 4](03-trellis-textured/glb-preview-04.png)

The GLB is **5,007,076 bytes** with **86,353 exported vertices**, **65,666 triangles**, one unnamed mesh node and one UV-mapped primitive. It contains two embedded 1,024 × 1,024 PNGs for base colour and packed metallic–roughness. The validator checked the GLB container, buffer bounds, indices, finite vertex and UV coordinates, and embedded maps. Its SHA-256 matched the saved run record. The unscaled X × Y × Z extents are approximately 0.987 × 0.595 × 0.453 model units. Physical dimensions were unverified.

The orbit views confirm the broad tracked silhouette and the open space between boom and stick. The bucket and blade edges are rough and locally blend together. Track and roller detail is smeared, cab glazing is largely opaque, and hoses, markings and panel edges are uneven. The far side and underside are inferred from a single photograph. Component names, articulation and hotspot-ready geometry would require separate work. No clearances or other safety-critical geometry were assessed.
