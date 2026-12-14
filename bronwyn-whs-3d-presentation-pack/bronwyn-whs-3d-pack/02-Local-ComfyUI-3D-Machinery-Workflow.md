# Local ComfyUI 3D machinery workflow (Windows)

*Prepared for Douglas Sutherland's discussion with Bronwyn Fletcher, Queensland Government OIC: "Media options for L&D Instructional design". Companion to the [3D WHS pilot and workflow brief](https://cursor.com/canvas/store-8671e20f-8960-4349-acc2-00488308aeae/ccce85d2-2524-487a-9df9-eda628916713).*

**Goal:** turn the specifications and photos of a real heavy machine (for example a specific forklift make and model) into a textured 3D `GLB` model on a local Windows machine, ready for a web or VR viewer with workplace health and safety (WHS) hotspots.

## Options at a glance

| Option | Role | Graphics memory (VRAM) | Licence | Output |
| --- | --- | --- | --- | --- |
| **TRELLIS.2** via `ComfyUI-Trellis2` | **Top pick** | 24 GB (official TRELLIS.2 requirement) | MIT (TRELLIS.2) | Textured PBR `GLB`, textures up to 4K |
| **Hunyuan3D 2.1** via `ComfyUI-Hunyuan3d-2-1` | Fallback | 10 GB shape / 21 GB texture, plus a low-VRAM mode | Tencent Hunyuan Community License, not MIT | Textured PBR `GLB` |
| **Hunyuan3D-2 / 2mv** via `ComfyUI-Hunyuan3DWrapper` (kijai) | Lower-VRAM, multi-view shape | About 5–12 GB | Tencent Hunyuan licence terms | Shape plus textured output |
| Native ComfyUI Hunyuan3D nodes | Built-in option | Varies | Tencent Hunyuan licence terms | **Untextured** `GLB` only |

## Top pick: TRELLIS.2 + ComfyUI-Trellis2

- **[TRELLIS.2](https://github.com/microsoft/TRELLIS.2)** (Microsoft). Released under the **MIT licence**; some rendering dependencies (nvdiffrast, nvdiffrec) carry their own licence terms. It produces textured assets with PBR materials (base colour, roughness, metallic, opacity) and exports `GLB` with texture sizes up to **4096** (4K). Its O-Voxel representation handles open surfaces and non-manifold geometry, which matters for thin or open parts of machinery such as forklift masts, forks and overhead guards. The official README states an NVIDIA GPU with at least **24 GB** of memory is necessary, and notes the code itself is tested only on Linux.
- **[ComfyUI-Trellis2](https://github.com/visualbruno/ComfyUI-Trellis2)** is the Windows route into TRELLIS.2. It is tested on **Windows 11**, and ships **prebuilt Windows wheels** (for Torch 2.7.0 / 2.8.0 and other versions, including Python 3.13 / Torch 2.10 / CUDA 13.1). It adds **FP8 models** (from 26 Feb 2026), multi-view generation and **multi-view texturing** nodes, and built-in mesh cleanup and decimation nodes (fill holes with MeshLib or CuMesh, simplify, remesh, smooth). It was last updated 10 Dec 2026.
- **One-time approval:** you need access to the gated Hugging Face model [`facebook/dinov3-vitl16-pretrain-lvd1689m`](https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m). Once approved, place it in `ComfyUI/models/facebook/dinov3-vitl16-pretrain-lvd1689m`.

## Fallback: Hunyuan3D 2.1

- **[Hunyuan3D 2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1)** (Tencent) produces PBR textures and supports Windows. Its README lists **10 GB VRAM** for shape generation, **21 GB** for texture generation and 29 GB for both, and a `--low_vram_mode` option.
- **[ComfyUI-Hunyuan3d-2-1](https://github.com/visualbruno/ComfyUI-Hunyuan3d-2-1)** runs it inside ComfyUI, tested on Windows 11 with precompiled wheels for the texture modules.
- **Licence:** Hunyuan3D is released under Tencent's **Community License, not MIT**. Check its terms, including any territory restrictions, before using it in a government project.

## Lower-VRAM and multi-view shape: Hunyuan3D-2mv

- **[ComfyUI-Hunyuan3DWrapper](https://github.com/kijai/ComfyUI-Hunyuan3DWrapper)** (kijai) is the best lower-VRAM option, at roughly **5–12 GB VRAM**. It supports **multi-view shape input** through Hunyuan3D-2mv (front, left, back, right views) and includes texturing. Windows wheels are provided for the texture rasterizer.
- **[Native ComfyUI Hunyuan3D tutorial](https://docs.comfy.org/tutorials/3d/hunyuan3D-2)** uses ComfyUI's built-in nodes. These export **untextured `GLB`** only, so textures would need to be added separately.

## Recommended 5-step local pipeline for a forklift

1. **Specs to WHS JSON.** Feed the forklift's spec sheet and safety manual to an AI agent to produce the component list, hazard callouts (part, make and model, risk, safe control) and a reference-image prompt.
2. **Reference views.** Use real manufacturer photos where available. Otherwise generate clean white-background three-quarter and orthogonal views, so the geometry stays faithful to the real machine.
3. **Generate and clean in ComfyUI.** Run `ComfyUI-Trellis2` (or Hunyuan3D-2mv with PBR texturing), then fill holes, decimate and export a web-sized textured `GLB`.
4. **About 5-minute Blender pass.** AI meshes arrive as one fused object. Separate and name the key parts (`mast`, `forks`, `overhead_guard`, `counterweight`, `wheels`) so Pano2VR 8.1 or a web viewer can target them with hotspots. Verify safety-critical clearances and blind spots, then compress for the web.
5. **Load in the viewer.** Drop the `GLB` into Pano2VR 8.1 or a browser viewer and bind the WHS hotspot JSON.

## Accuracy note for WHS use

Image-to-3D models can get exact mechanical geometry wrong. For safety-critical features such as mast clearances, load guards and blind spots, pair the generated model with a check against the manufacturer's specifications during the Blender pass. Check hotspot text drawn from manuals against the manufacturer's documents and current WHS guidance before using it in training.

## Sources

- https://github.com/microsoft/TRELLIS.2
- https://github.com/visualbruno/ComfyUI-Trellis2
- https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1
- https://github.com/visualbruno/ComfyUI-Hunyuan3d-2-1
- https://github.com/kijai/ComfyUI-Hunyuan3DWrapper
- https://docs.comfy.org/tutorials/3d/hunyuan3D-2
