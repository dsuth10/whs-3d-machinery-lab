# Baloo Build — Open-Source Prior Art & AI 360°-to-3D Scene Reconstruction Research

> **Date:** 15 December 2026  
> **Scope:** Two broad research investigations for **Baloo Build**:
> 1. Open-source projects on GitHub attempting multi-node 360° tours + hotspots + reusable 3D `.glb` objects + offline/SCORM LMS export (plus zero-install SCORM testing tools).
> 2. State of the art (2024–2026) in lifting a **single 360° equirectangular panorama** into a walkable 3D room/object mesh with AI-inpainted occluded backsides.

---

## Part 1 — Open-Source Prior Art (360° Tours, 3D `.glb` Hotspots & LMS Export)

### Core Finding
**No single open-source project currently combines all four pillars of Baloo Build in one authoring studio:**
1. Multi-node 360° panorama walkarounds
2. Clickable inspection hotspots & evidence galleries
3. Embedded / reusable 3D `.glb` objects with surface pinning
4. Zero-install offline HTML & SCORM 1.2 / xAPI / `.ggpkg` export

Existing open-source tools split cleanly into three separate camps — meaning **Baloo Build sits in a genuinely unserved gap**.

### 1.1 E-Learning & 360° LMS Authoring
| Project | Repo / URL | Licence | What It Does Well | Gaps vs Baloo Build |
| :--- | :--- | :--- | :--- | :--- |
| **H5P Virtual Tour (360)** | [h5p/h5p-three-image](https://github.com/h5p/h5p-three-image) | MIT | Multi-scene 360° tours with text/image/audio/quiz hotspots and native xAPI statements. | **No native `.glb` 3D object placement/inspection** (CMS H5P plugins also commonly block `.glb` uploads). |
| **Lumi Education** | [Lumieducation/Lumi](https://github.com/Lumieducation/Lumi) | AGPL-3.0 | Desktop/web H5P editor that exports **standalone offline HTML** and **SCORM 1.2 / 2004 `.zip`** packages. | Tied to H5P schemas; AGPL-3.0; no unified 3D `.glb` inspection workflow. |

### 1.2 Open-Source 360° Panorama Libraries & Builders
| Project | Repo / URL | Licence | Strengths | Status / Gaps |
| :--- | :--- | :--- | :--- | :--- |
| **Photo Sphere Viewer** | [mistic100/Photo-Sphere-Viewer](https://github.com/mistic100/Photo-Sphere-Viewer) | MIT | Active Three.js gold standard with official `VirtualTourPlugin`, `MarkersPlugin`, `PlanPlugin`, `GalleryPlugin`. | Runtime library only — no visual authoring studio, no `.glb` integration, no SCORM export. |
| **Marzipano & Marzipano Tool** | [google/marzipano](https://github.com/google/marzipano) | Apache-2.0 | Browser GUI that turns equirectangular photos into a static `.zip` multi-node tour. | Effectively unmaintained; exported boilerplate expects external CDNs; no `.glb` or SCORM. |
| **Pannellum** | [mpetroff/pannellum](https://github.com/mpetroff/pannellum) | MIT | Tiny (~21 KB) zero-dependency JSON-driven WebGL panorama viewer. | Viewer only — no GUI editor, no `.glb`, no SCORM. |
| **Panolens.js** | [pchen66/panolens.js](https://github.com/pchen66/panolens.js) | MIT | Legacy Three.js 360° library. | **Deprecated / archived** — avoid for new builds. |

### 1.3 Open-Source 3D `.glb` Inspection & WebXR Studios
| Project | Repo / URL | Licence | Strengths | Gaps vs Baloo Build |
| :--- | :--- | :--- | :--- | :--- |
| **Smithsonian DPO Voyager** | [Smithsonian/dpo-voyager](https://github.com/Smithsonian/dpo-voyager) | Apache-2.0 | **Best open-source `.glb` inspection studio** (`Voyager Story` editor + `Voyager Explorer` player): surface annotations, camera tours, measurement & slicing. | Built for single museum `.glb` hero objects; no 360° multi-node rooms or SCORM/xAPI export. |
| **Google `<model-viewer>` + Space Opera** | [google/model-viewer](https://github.com/google/model-viewer) | Apache-2.0 | Standard `.glb` web component with `data-position`/`data-normal` surface hotspots + open-source visual editor. | Single-object only; no 360° tour graph or SCORM export. |
| **A-Frame + Inspector** | [aframevr/aframe](https://github.com/aframevr/aframe) | MIT | Declarative HTML mixing `<a-sky>` 360° spheres with `<a-gltf-model>` `.glb` objects. | Developer-centric; no non-technical studio or one-click SCORM/offline bundle. |
| **Cloudimage 360 View** | [scaleflex/cloudimage-360-view](https://github.com/scaleflex/cloudimage-360-view) | MIT | Best open-source **Object2VR-style** multi-row photo turntable with zoom & frame-tracked hotspots. | 2D photo sequence only; no `.glb`, no 360° rooms, no SCORM. |

### 1.4 Zero-Install Ways to Test SCORM 1.2 / xAPI Packages Today
You do **not** need to install any LMS software to test Baloo Build's SCORM 1.2 or xAPI `.zip` exports:
1. **SCORM Cloud (Rustici Software) — Free Tier (Gold Standard):** No time limit, up to 3 active courses, 5 GB storage, full SCORM 1.2 / xAPI runtime debug logs (`https://cloud.scorm.com`).
2. **Moodle Sandbox (Closest Match to Totara LMS):** Official public demo at [sandbox.moodledemo.net](https://sandbox.moodledemo.net) — log in as Teacher, upload a SCORM 1.2 `.zip`, and test real Moodle/Totara gradebook & completion behaviour.
3. **Browser-Only SCORM Validators (No Account):** **Skillsail SCORM Validator** and **ScormCraft Free SCORM Tester** validate `imsmanifest.xml` and emulate `window.API` directly in the browser.
4. **Optional Future Addition for Baloo Build:** [jcputney/scorm-again](https://github.com/jcputney/scorm-again) (MIT) provides an embeddable JS SCORM runtime mock/logger.

---

## Part 2 — AI Lifting a Single 360° Equirectangular Image into a 3D Model (with Inpainted Back-Sides)

### Short Answer: Yes — This Is One of the Hottest Research Areas of 2024–2026
Researchers and labs have actively built pipelines that take a **single 360° equirectangular photo**, estimate spherical depth, project textures from the photo onto geometry, and **use diffusion/inpainting AI to hallucinate the occluded backsides** so you can move off the nodal point and walk around objects.

### 2.1 Direct Single-360°-Panorama → Walkable 3D Room
| Project | Paper / Link | Open-Source Code | Input → Output | GPU / VRAM |
| :--- | :--- | :--- | :--- | :--- |
| **Pano2Room** *(SIGGRAPH Asia 2024)* | [arXiv:2408.11413](https://arxiv.org/abs/2408.11413) | [TrickyGo/Pano2Room](https://github.com/TrickyGo/Pano2Room) | **Real single 360° indoor photo** → iterative RGB-D backside inpainting → refined 3D mesh + 3DGS (`.ply`) | 16–24 GB VRAM (cloud / 3090–4090) |
| **LayerPano3D** *(SIGGRAPH)* | [arXiv:2408.13252](https://arxiv.org/abs/2408.13252) | [3DTopia/LayerPano3D](https://github.com/3DTopia/LayerPano3D) | 360° panorama → multi-layer depth decomposition (SAM + Depth-Anything-V2 + LaMa/diffusion backside inpainting) → layered 3DGS (`.ply`) | 16–24 GB+ VRAM |
| **HunyuanWorld 1.0 / HY-World 2.0** *(Tencent, 2025–2026)* | [arXiv:2507.21809](https://arxiv.org/abs/2507.21809) | [HunyuanWorld-1.0](https://github.com/Tencent-Hunyuan/HunyuanWorld-1.0) · [HY-World-2.0](https://github.com/Tencent-Hunyuan/HY-World-2.0) | Single image / 360° proxy → semantically layered **textured `.glb`/`.obj` mesh** + 3DGS | 24 GB (`lite`) – 48 GB cloud |
| **WorldGen** *(Meta et al., late 2025)* | [arXiv:2511.16825](https://arxiv.org/abs/2511.16825) | [ZiYang-xie/WorldGen](https://github.com/ZiYang-xie/WorldGen) | Reference image / text → 360° layout + **decomposed `.glb` mesh + 3DGS + navmesh** | ~10–12 GB (low-VRAM) / 24 GB+ full |
| **World Labs — Marble** *(Commercial SaaS)* | [worldlabs.ai](https://www.worldlabs.ai) | Closed cloud SaaS | **Real 360° equirectangular photo** → walkable 3DGS (`.spz`/`.ply`) + **`.glb` textured/collider mesh** | Cloud SaaS (fastest zero-setup test; transitioning to Atlas by early 2027) |

### 2.2 Object-Level Decomposition (Lifting Individual Items Out of a Room Photo into Separate `.glb`s)
Rather than turning a room into one monolithic blob, newer models separate individual equipment/furniture into **clickable `.glb` objects** while inpainting the wall/floor behind them:
- **PartCrafter** ([wgsxm/PartCrafter](https://github.com/wgsxm/PartCrafter), [arXiv:2506.05573](https://arxiv.org/abs/2506.05573)) — decomposes a single RGB image into 2–16 distinct 3D sub-meshes (`.glb`), runs on **≥ 8 GB VRAM** (feasible on your local **10 GB RTX 3080**!).
- **MIDI-3D** ([VAST-AI-Research/MIDI-3D](https://github.com/VAST-AI-Research/MIDI-3D), [arXiv:2412.03558](https://arxiv.org/abs/2412.03558)) — multi-instance room image → multiple positioned `.glb` meshes (`16–24 GB` VRAM).
- **Meta SAM 3D Objects** ([facebookresearch/sam-3d-objects](https://github.com/facebookresearch/sam-3d-objects)) — cluttered real-world photo + SAM mask → 3D `.glb` + pose/layout (`32 GB` recommended).
- **Modular Local Pipeline (Runs on Your 10 GB RTX 3080 Today!):**
  1. **360° Spherical Depth → Room Shell:** Run **DA² (Depth Anything in Any Direction)** ([EnVision-Research/DA-2](https://github.com/EnVision-Research/DA-2)) on the equirectangular photo to build a rough 3D room shell.
  2. **Perspective Crop + SAM 2 + 2D Inpaint:** Extract a rectilinear crop of a machine/hazard, segment it with SAM 2, and inpaint the clean room background behind it.
  3. **Per-Object 3D Lifting → `.glb`:** Feed the segmented object into your existing **local TRELLIS.2 INT8 (`512³`, 33 s)** or **PartCrafter** to get an individual `.glb` with PBR textures, then drop it into Blender / Baloo Build.

### 2.3 Honest WHS Queensland Safety & Fidelity Guardrails
1. **Hallucinated backsides are NOT inspection evidence:** AI-inpainted backsides (Pano2Room, Marble, TRELLIS.2, SAM 3D) are statistical guesses — awesome for **walkable room context**, but **never** valid for compliance plates, hidden welds, rear machine guarding, or emergency stops on unseen sides.
2. **Metric scale drift:** Monocular 360° depth can bow floors and drift 10–30% in scale unless anchored against 1–2 known site measurements (e.g. doorway height or machine wheelbase) in Blender.
3. **Thin safety geometry melts:** Single-view lifting often loses overhead guard bars, hydraulic hoses, chains, and fine warning decals.
4. **Best hybrid for WHS:** Use AI 360°-to-3D (or a 360° panorama shell) for **illustrative surrounding room context**, and use **real multi-angle photogrammetry (RealityScan / Meshroom) or measured Blender `.glb` models + real close-up Evidence Gallery photos** for every safety-critical inspection target.
