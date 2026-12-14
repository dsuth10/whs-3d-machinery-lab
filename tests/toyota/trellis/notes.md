# Toyota 8FG25-based study · local TRELLIS.2 reconstruction

One textured reconstruction ran locally from the [current Toyota PNG](../model/toyota.png). The GLB passed structural validation, and both orbit previews were reviewed. Both ComfyUI queue endpoints were empty before submission and after completion.

## Input and hash checks

The source is a 960 × 960 RGBA front-left view of the [original Toyota-based study](../model/notes.md). I confirmed transparent background and opaque subject pixels. The current file was **683,786 bytes**. Its SHA-256 differed from the supplied expectation, so I used the latest file as requested. The source hash before and after inference and the local ComfyUI input hash all matched.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Expected source | | `53b1c680ca3ac4bce1e2b7c49025a383002b9f296ee3e86394c1cfc798496d20` |
| Source used | 683,786 | `851aafda6def9b42ac761fe3c1cc946c4a3f3b847062b871969ac333453a976d` |
| [generated.glb](generated.glb) | 3,795,504 | `999426a4f39bbfc6c15b68a4696283a61406581f62a25d6f31ad535669e3c1eb` |
| [generated.png](generated.png) | 54,511 | `8eb3976d117dbe07d9f343924642bd5c5313f15ad90778fcccfe508c3a8cdbb6` |
| [generated-reverse.png](generated-reverse.png) | 54,092 | `83669420cb8d3002ca28495cdc62f5b92ffd15187e2eccfe0f6d07ce61a06c0e` |

## Workflow, timing and cache

The [submitted API workflow](workflow-api.json) uses the [forklift reseed graph](../../trellis/forklift-texture-512-reseed-20261212052408/workflow-api.json). I compared the serialised nodes. In the original graph, only node 1's input filename and node 20's output prefix changed. Added nodes 35–38 render two 512 × 512 views at azimuths 45° and 225°, at 12° elevation.

- Native TRELLIS.2 INT8, BiRefNet mask, DINOv3-L, 512 × 512 crop, 32-voxel structure grid, batch one and no higher-resolution cascade.
- Structure, shape and texture seeds **156 / 142 / 143**, with **12 / 20 / 12** Euler steps. Midpoint decimation targeted 70,000 faces. PEC unwrap and 1,024 × 1,024 texture bake.
- ComfyUI 0.47.3 on the local RTX 3080 with 10,240 MiB VRAM. [GPU samples](gpu.csv) reached **9,792 MiB** device-wide, sampled about every two seconds.

All timestamps are AEST (UTC+10) on 12 December 2026.

| Checkpoint | Time |
| --- | --- |
| Input registration and recording began | 16:11:18.6888181 |
| Prompt submitted | 16:11:18.8623698 |
| Server execution started | 16:11:18.871 |
| Server execution succeeded | 16:12:23.990 |
| Download to workspace and run recording completed | 16:12:25.1238236 |

Server execution took **65.119 s**, including GLB export and both previews. The recorded start-to-finish interval was **66.435 s**, including local input registration, polling and retrieval. Prompt `9eabd9b8-6471-4330-b198-5710f8b4a0cb` succeeded with no node validation warnings. Only one reconstruction was submitted.

[Server history](history.json) marks nodes **2, 5, 7–12, 16–17 and 21** cached. These are model loaders, the empty structure latent and model configuration. Input load, masking, crop, image conditioning, all three samplers and downstream stages ran for this image. See [run record](run.json) and [system stats](system-stats.json).

## Export and limitations

[GLB validation](glb-validation.json) confirmed **82,764 exported vertices**, **64,276 triangles**, one UV-mapped primitive and two embedded 1,024 × 1,024 PNGs for base colour and packed metallic–roughness. The GLB has one unnamed mesh node. The validators checked buffer bounds, index bounds, finite position and UV data, and embedded images. The structural file hash matched the retrieved original.

The front and reverse views retain the orange body, mast, pair of forks, overhead guard, wheels and rear LPG cylinder. The forks taper and thin more than the reference. Mast details, guard rails and tyres are softened, and panel edges show holes, warping and patchy colour. Thin parts read very dark in these preview renders. The opposite side and underside are inferred from one input view. There are no authored component names, articulation or validated hotspot targets.

The unscaled X × Y × Z extents are approximately **0.368 × 0.615 × 0.991 model units**, with the length on Z. Physical scale and component clearances were unverified. The run used only the loopback API, with no model downloads or external services.
