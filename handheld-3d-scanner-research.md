# Handheld 3D Scanners for WHS Queensland & Baloo Build — Research & Buying Guide

> **Date:** 15 December 2026  
> **Track:** WHS Queensland 3D Capture & Reconstruction Side-Project  
> **Target Pipeline:** Textured, dimensionally truthful `.glb` assets (`< 15 MB`, `< 70,000` triangles, uncompressed for strict Totara LMS CSP) processed via [`baloo-build/tools/normalize_glb.py`](baloo-build/tools/normalize_glb.py)  
> **Units & Currency:** Metric (mm / m) and approximate Australian street pricing (AUD, indicative Dec 2026)

---

## Executive Summary

Handheld 3D scanners solve the core flaw of single-photo AI 3D lifting (blobby geometry and hallucinated backsides): they measure real surface geometry to **0.02–0.1 mm** while simultaneously capturing RGB colour photographs to produce textured `.obj`/`.glb` meshes.

However, **no single handheld scanner covers every WHS Queensland subject**:
- **Metrology handheld scanners** (Creality Otter/Raptor, Revopoint, Shining 3D) excel at **components, guards, welds, and plant up to ~2–4 m** (e.g. a forklift or panel saw), **not** whole rooms, loading bays, or 20 m amusement rides.
- **Standalone all-in-one scanners** (Shining 3D Einstar Vega, Revopoint MIRACO Plus) dramatically outperform tethered Creality scanners for **Queensland Government / DJAG IT environments**, because they require no unapproved vendor USB drivers, CUDA runtimes, or admin installs on a locked-down field laptop.
- **Compliance plates and hairline weld cracks still require macro photographs:** Even with a 48 MP scanner camera, baking a full forklift into a `< 15 MB`, `< 70k` triangle web `.glb` spreads texture pixels too thinly to read 2–4 mm stamped text. Baloo Build's hybrid model — **3D `.glb` for spatial inspection + macro Evidence Gallery / 5× Deep-Zoom Turntable for plates and defects** — remains essential.

**Shortlist Recommendation:**
1. **Start at $0 AUD (Baseline):** Test existing **iPhone/iPad Pro LiDAR + Photogrammetry** (RealityScan / Polycam / Scaniverse) into `normalize_glb.py` first.
2. **Best Buy for Douglas's RTX 3080 Lab:** **Creality CR-Scan Otter** (~$1,350–$1,500 AUD) for marker-free textured equipment, or **Creality CR-Scan Raptor Pro** (~$2,150–$3,040 AUD) if shiny/dark industrial metalwork and sub-millimetre weld geometry are the main target.
3. **Best Buy for Bronwyn / DJAG Field Capture:** **Shining 3D Einstar Vega** (~$2,850–$3,150 AUD ex-GST) — fully standalone (built-in screen, CPU, battery, 48 MP RGB) with zero DJAG laptop driver friction.
4. **Rent (Do Not Buy) for Rooms, Loading Bays & Amusement Rides:** Hire a **Leica BLK360** (~$250–$400/day AUD), **Matterport Pro3** (~$150–$300/day AUD), or Brisbane **SLAM scanner** (~$275–$440/day AUD) for one-off large sites; otherwise stick with Baloo Build's 360° panoramas.
5. **Skip:** Creality Ferret Pro (weak on dark/shiny industrial metal), Creality RaptorX (~$10,270 AUD — industrial CAD overkill for `< 70k` tri web GLBs), and Shining 3D EinScan H2 (~$7,480 AUD ex-GST — tethered, human-body focus).

---

## 1. How Handheld 3D Scanners Work (Geometry + Colour)

Modern handheld 3D scanners combine **two optical subsystems** in one housing:

1. **Depth / Point-Cloud Sensor (Geometry):**
   - **Infrared (NIR) Structured Light** *(Ferret Pro, Otter, MIRACO Plus, Einstar Vega)*: Projects an invisible infrared pattern onto the surface; stereo cameras measure pattern distortion to calculate millions of 3D $(x, y, z)$ points at 0.02–0.1 mm accuracy. Tracks naturally off shape/texture without sticky dots on feature-rich objects.
   - **Blue Laser Lines** *(Raptor, Raptor Pro, RaptorX, MetroX, EinScan Rigil)*: Sweeps 7 to 38 high-intensity blue laser lines across the part. Blue light (450 nm) cuts through dark painted steel and glossy metal far better than infrared, achieving **0.02 mm** single-frame accuracy.
   - **Direct Time-of-Flight (dToF) LiDAR** *(iPhone Pro / iPad Pro)*: Fires an infrared dot array and times the return pulse up to ~5 m. Fast for rooms, but coarse (~10–30 mm global accuracy with drift).

2. **Simultaneous RGB Colour Camera (Textures):**
   - An integrated colour camera (2–2.3 MP on Creality units; 48 MP on Einstar Vega and MIRACO Plus) captures synchronised RGB frames illuminated by built-in white LEDs.
   - During post-processing, the scanner software fuses the point cloud into a watertight triangle mesh (typically 1–10 million triangles), unwraps UV coordinates, and projects the RGB photos onto a texture atlas (`.jpg`/`.png`) alongside `.obj`/`.mtl` or embedded inside `.glb`.

> **Critical Nuance for Creality Raptor / Raptor Pro & Revopoint MetroX:**  
> On hybrid Blue Laser + NIR scanners, **Blue Laser mode is primarily geometry-focused** and generally requires sticking **3 mm / 6 mm reflective circular marker dots** onto or around the machine to maintain tracking. Full 24-bit RGB colour texturing is natively optimised for **NIR structured-light mode** (marker-free). If you want crisp colour textures *and* shiny-metal laser geometry on the same machine, expect a two-step workflow or marker cleanup.

---

## 2. Head-to-Head Model Comparison

### 2.1 Specifications & WHS Suitability Matrix

| Model | Tech & RGB Camera | Real-World Accuracy | Practical Scan Volume | Shiny / Dark Painted Metal | Outdoor Sunlight (QLD) | PC / Standalone Requirements | Approx. AUD Street Price |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Creality CR-Scan Ferret Pro** | NIR Structured Light · 2 MP RGB | ~0.1–0.3 mm (spec 0.1 mm) | 150 mm – ~1.5 m (small–med objects) | **Poor** — usually requires mattifying spray | Shade/overcast only (`< 30,000 lux`); fails in direct sun | Wi-Fi 6 bridge to phone/laptop; light PC load | ~$520 – $700 AUD |
| **Creality CR-Scan Otter** | 4-lens NIR Structured Light · RGB + white LEDs | ~0.05–0.1 mm (spec 0.02–0.05 mm) | 10 mm – 2,000 mm (parts, panels, small plant) | **Good** for black/metal; mirror chrome still needs spray | Indoor / heavy shade only (IR washes out in sun) | Tethered USB to PC/Mac (16–32 GB RAM); optional Wi-Fi Scan Bridge | ~$1,350 – $1,500 AUD *(promos ~$999)* |
| **Creality CR-Scan Raptor (Base)** | 7 Blue Laser lines + NIR · 2.3 MP RGB | ~0.02–0.05 mm (laser) | 5 mm – 2,000 mm (slow on large plant) | **Very Good** (spray-free in laser mode; needs marker dots) | Better than IR in shade; still fails in direct QLD midday sun | Tethered USB; **NVIDIA RTX 4060+ / 32 GB RAM** recommended (CUDA) | ~$2,490 – $2,500 AUD |
| **Creality CR-Scan Raptor Pro** | 22 Cross + 7 Parallel Blue Laser + NIR · 2.3 MP RGB | **0.02 mm + 0.08 mm/m** (laser) | **5 mm – 4,000 mm** (welds up to a full forklift) | **Excellent** (spray-free in laser mode; needs marker dots) | Shade/overcast usable in laser mode; avoid direct sun | Tethered USB (or optional Scan Bridge); **NVIDIA GPU + 32 GB RAM** | ~$2,150 – $3,040 AUD |
| **Creality CR-Scan RaptorX** | 34 Cross + 7 Parallel Blue Laser + NIR · 2.3 MP RGB | **0.02 mm + 0.06 mm/m** | 5 mm – 4,000 mm | **Excellent** (spray-free; needs marker dots) | Shade/overcast usable; avoid direct sun | Built-in Wi-Fi 6 battery handle streaming to RTX PC (32–64 GB RAM) | ~$10,270 AUD |
| **Revopoint MetroX / MetroX Pro** | Blue Laser (up to 30 cross + 15 parallel) + Structured Light | **0.02 mm** (+ 0.04 mm/m Pro) | **10 mm – 1,000 mm** (small–med parts only) | **Excellent** (spray-free; needs marker dots) | Indoor / shaded only | Wired to high-spec PC/Mac (32 GB RAM, discrete GPU) | ~$1,800 – $2,150+ AUD |
| **Revopoint MIRACO Plus** | Quad-cam NIR + Photogrammetry Kit · **48 MP RGB** | 0.04 mm (0.02 mm + 0.05 mm/m w/ scale bars) | Small parts up to vehicles / forklifts (Near + Far) | **Good** on dark painted metal; mirror chrome needs spray | Indoor / shade only (IR) | **Fully Standalone** (8-core CPU, 32 GB RAM, 6" AMOLED, battery) | ~$3,720 – $4,200 AUD |
| **Shining 3D Einstar Vega** | Dual IR VCSEL + MEMS Structured Light · **48 MP RGB** | ~0.05–0.1 mm (0.05 mm HD) | Small components up to vehicles / forklifts | **Good** (VCSEL handles dark surfaces well; chrome needs spray) | Indoor / heavy shade (IR) | **Fully Standalone** (8-core CPU, 32 GB RAM, 512 GB SSD, 6.4" OLED) | ~$2,850 – $3,150 AUD *(ex-GST)* |
| **Shining 3D EinScan Rigil** | 38 Cross + 7 Parallel Blue Laser + IR VCSEL | 0.04 + 0.06 mm/m (laser) | Small parts up to large plant | **Excellent** (laser spray-free) | Shade usable; avoid direct sun | **Tri-Mode:** Standalone, Wi-Fi 6, or Wired PC | ~$5,000 – $8,000+ AUD |
| **iPhone / iPad Pro LiDAR** *(Polycam / Scaniverse)* | dToF LiDAR + 48 MP Photogrammetry | **10–30 mm** global (LiDAR); ~2–5 mm (photogrammetry) | **0.5 m – 15 m+** (forklifts, rooms, bays) | **Poor** on LiDAR (holes/noise on gloss/black); better via photos | **Good** (photogrammetry works outdoors; overcast best) | **Fully Standalone** on iOS/iPadOS; exports `.glb` directly | $0 if owned *(~$1,600 – $2,200 AUD new)* |

### 2.2 WHS Queensland Use-Case Fit (Scan Volume Reality Check)

| WHS Subject | Typical Dimensions | Best Capture Tool | Why |
| :--- | :--- | :--- | :--- |
| **Weld beads, cracked brackets, worn chains, guarding locks** | 20 mm – 400 mm | **Raptor Pro / Otter / Einstar Vega** + macro photo | Sub-millimetre geometry captures bead profile, undercut, and deformation accurately. |
| **Workshop machines (panel saw, lathe, press, bandsaw)** | 0.8 m – 2.5 m | **Einstar Vega / Otter / Raptor Pro** | Sweet spot for handheld scanning; 10–20 min capture indoors. |
| **Full forklift / EWP / scissor lift** | 2.0 m – 4.0 m | **Einstar Vega / MIRACO Plus / Raptor Pro** (or photogrammetry) | Upper limit of handheld scanners. Tight undercarriages, mast chains, and overhead cage bars still require slow passes and cleanup. |
| **Loading bays, workshop rooms, switchboard rooms** | 5 m – 30 m | **360° Panoramas (Baloo Build)**, **iPhone/iPad LiDAR**, or **Rented Leica BLK360 / Matterport Pro3** | Handheld metrology scanners choke on RAM and lose tracking across blank walls/floors at room scale. |
| **Amusement rides (outdoor, 10–25 m, glossy painted steel)** | 8 m – 30 m | **Drone / DSLR Photogrammetry** or **Rented Terrestrial/SLAM Scanner** (overcast/dawn) | Direct QLD sun blinds IR/laser handhelds; scan volume exceeds handheld limits by 5–10×. |

### 2.3 Scanning Spray & Reflective Markers in the Field
- **Scanning spray (e.g. AESUB Blue vanishing spray, ~$55–$75 AUD/can):** Sublimates cleanly in 1–4 hours with zero residue — essential if scanning bare chrome hydraulic rams, stainless food-grade plant, or glossy black rubber/metal with an IR scanner (Ferret Pro, Otter, Vega, MIRACO). *Check site chemical/food-safety rules before spraying on client plant.*
- **Reflective marker dots:** Required for Blue Laser modes (Raptor, Raptor Pro, MetroX) on smooth painted panels (e.g. forklift counterweights or amusement ride cars). Sticking and peeling 50–100 dots on a third-party employer's machine adds 15–20 minutes per asset and is often impractical during a brief WHS site visit — a strong practical argument for **marker-free IR/VCSEL scanners (Einstar Vega, Otter)** or **photogrammetry** during live inspections.

### 2.4 Compute & DJAG IT Constraints
- **Douglas's Desktop (NVIDIA RTX 3080 10 GB):** Comfortably exceeds CrealityScan, StarVision, Revo Scan, and RealityScan GPU requirements (CUDA-accelerated). Ensure **32 GB+ system RAM** if meshing large 2–4 m forklift scans. Note that a desktop tower limits scanning to items brought to the workshop unless paired with a long active USB-C cable or wireless Scan Bridge.
- **Bronwyn's Incoming High-Spec Laptop & DJAG IT SOE:**
  - Hardware-wise, a tethered Creality Raptor Pro needs a **discrete NVIDIA GPU (RTX 4060 8 GB or better)** and **32 GB RAM** — integrated Intel/AMD graphics will lag or crash in laser mode.
  - **The bigger blocker is Queensland Government / DJAG IT policy:** CrealityScan, Revo Scan, and Shining 3D's desktop suites are unsigned or foreign-vendor Windows executables that install custom USB camera drivers, require local admin privileges, and often phone home for firmware/cloud updates. Getting them whitelisted through DJAG cyber security can take months.
  - **Workaround:** A **standalone scanner** (**Shining 3D Einstar Vega** or **Revopoint MIRACO Plus**) runs entirely on-device with no laptop tethered on-site. It writes standard `.obj` + `.mtl` + `.jpg` files to internal storage, which can be copied off as plain media files and processed on Douglas's workstation.

---

## 3. Workflow into Baloo Build (`normalize_glb.py`)

### 3.1 Supported Export Formats & Recommended Path

| Software | Exports Textured `.obj`? | Exports `.glb` Directly? | Best Export Setting for Baloo Build |
| :--- | :--- | :--- | :--- |
| **CrealityScan** *(Ferret / Otter / Raptor)* | Yes (`.obj` + `.mtl` + `.jpg/.png`) | Yes (recent builds) | Simplify to **~150k–250k tris** in CrealityScan → **re-project texture** → export textured `.obj` or `.glb`. |
| **Einstar Vega OS / StarVision** | Yes (`.obj` + `.mtl` + `.jpg/.png`) | Via Blender / `normalize_glb.py` | Mesh + texture on-device (or in StarVision) → simplify to **~150k–250k tris** → export `.obj`. *(Use ASCII filenames only.)* |
| **Revo Scan** *(MIRACO / MetroX)* | Yes (`.obj` + `.mtl` + `.jpg/.png`) | Check version (`.obj` always safe) | Fuse + mesh + texture → simplify to **~150k–250k tris** → export `.obj`. |
| **Polycam / Scaniverse** *(iPhone/iPad)* | Yes | **Yes** | Export `.glb` directly → pass straight into `normalize_glb.py`. |

> **Avoid `.stl` and vertex-coloured `.ply`:** `.stl` drops all colour; `normalize_glb.py` only accepts `.glb`, `.gltf`, `.obj`, and `.fbx`. Furthermore, if you decimate a vertex-coloured mesh from 3M triangles down to 60k triangles, the colours become blocky — **UV-mapped image textures** survive decimation far better.

### 3.2 End-to-End Pipeline into Baloo Build

1. **Capture & Texture in Scanner Software:** Scan the object, crop out floor/background clutter, fill minor holes, generate the UV texture map, and do an initial light simplification to **150,000–250,000 triangles** (re-projecting texture if the software supports it so UV seams stay crisp).
2. **Normalise via Sol | Blender (`baloo-build/tools/normalize_glb.py`):**
   ```powershell
   blender -b --factory-startup -P baloo-build/tools/normalize_glb.py -- ^
       --in raw_scan.obj --out clean_asset.glb --max-tris 60000
   ```
   `normalize_glb.py` automatically:
   - Strips disconnected floating scan debris (`< 1%` of largest island),
   - Grounds the asset (`minY = 0` in glTF) and centres X/Z in metric units,
   - Recalculates outward normals and enforces `doubleSided: false` for reliable Three.js raycast hotspot pinning,
   - Decimates to `< 60,000` triangles while preserving UVs,
   - Exports an **uncompressed `.glb`** (zero Draco WASM dependency for strict Totara LMS CSP).
3. **File-Size Watchout (`< 15 MB` Budget):**  
   `normalize_glb.py` currently preserves whatever image texture resolution was embedded in the input `.obj`/`.glb`. Scanner suites frequently export **4K or 8K uncompressed `.png` textures** (20–80 MB on their own), which will push the final `.glb` well over 15 MB even at 50k triangles.
   - **Immediate fix:** Resize the `.obj`'s companion texture image to **2048 × 2048 JPEG (85% quality)** before running `normalize_glb.py` (~1–2 MB texture + ~3–5 MB mesh = **4–7 MB total `.glb`**).
   - **Recommended pipeline upgrade (for Luna / w4:p1):** Add an optional `--max-tex-size 2048` JPEG downscale step inside `normalize_glb.py` so every scan automatically lands under 15 MB.

### 3.3 Can Scanner Textures Read Compliance Plates or Inspect Weld Beads?

| Inspection Task | Full-Machine `.glb` (`< 15 MB`, `< 70k` tris) | Dedicated Close-Up Component Scan (150 mm patch) | Real Macro Phone / DSLR Photo (Baloo Evidence Gallery) |
| :--- | :--- | :--- | :--- |
| **Reading stamped compliance plates / load charts (2–4 mm text)** | **No.** A 2K–4K texture wrapped over a 2.5 m forklift gives ~1–2 mm per pixel — small text is unreadable blur. | **Marginal.** Readable on 48 MP scanners (Vega / MIRACO) if flat and well-lit, still softer than a phone photo. | **Yes (Gold Standard).** Pin a clickable hotspot on the `.glb` plate opening a crisp macro photo. |
| **Inspecting weld bead profile, undercut, heavy spatter** | **No** (decimation smooths out fine bead ripples). | **Yes** (Raptor Pro / MetroX at 0.02–0.05 mm captures true 3D bead geometry). | **Yes** (paired with 3D scan for complete visual + geometric record). |
| **Detecting hairline fatigue cracks (`< 0.1 mm`) & corrosion staining** | **No.** | **No** (below optical point pitch). | **Yes** (macro photo + Baloo 5× Deep-Zoom Turntable). |

**Bottom line:** A handheld 3D scanner produces **far better, dimensionally truthful 3D inspection models** than AI lifting, but **does not replace macro photography** for safety-critical compliance plates, serial numbers, or hairline defects.

---

## 4. Practical Buy / Rent / Skip Recommendation (AUD)

### Recommended Staged Path

1. **Stage 0 — Test Free Baseline First ($0 AUD)**
   - Before spending money, scan one real workshop machine (e.g. a forklift or panel saw) using an **iPhone/iPad Pro** (Polycam or Scaniverse LiDAR + Photogrammetry) or **free RealityScan** on Douglas's RTX 3080 desktop, and run it through `normalize_glb.py` into Baloo Build.
   - This immediately validates texture sizing, hotspot pinning, and whether photogrammetry alone meets 80% of your needs.

2. **Stage 1 — Buy One Purpose-Fit Handheld Scanner (Pick ONE based on primary operator):**
   - **If Bronwyn / WHS Officers will scan on-site under DJAG IT rules → BUY: Shining 3D Einstar Vega (~$2,850 – $3,150 AUD ex-GST)**  
     *Why:* Fully standalone (no DJAG laptop driver/admin installs), 48 MP RGB camera for crisp web textures, dual IR/MEMS handles small parts up to forklifts without sticking reflective marker dots onto employers' equipment, and exports textured `.obj` straight off the unit.
   - **If Douglas will scan workshop equipment / metalwork on his RTX 3080 → BUY:**
     - **Creality CR-Scan Otter (~$1,350 – $1,500 AUD)** — Best value all-rounder for marker-free textured workshop objects up to 2 m (Jaycar / 3D Printer Gear).
     - **OR Creality CR-Scan Raptor Pro (~$2,150 – $3,040 AUD)** — Step up to this *only* if you specifically need spray-free scanning of glossy/black industrial steel and sub-millimetre (0.02 mm) weld/guard metrology up to 4 m, and are happy placing reflective markers and working tethered (or buying the optional wireless Scan Bridge).

3. **Stage 2 — Rent for Whole Rooms, Loading Bays & Amusement Rides (Do NOT Buy)**
   - For rare hero sites where Baloo Build's 360° panoramas aren't enough, **hire locally in Brisbane** (e.g. GlobalPos, C.R. Kennedy, TechRentals, AECT Solutions):
     - **Matterport Pro3:** ~$150 – $300/day AUD (indoors & outdoors, fast digital twins).
     - **Leica BLK360:** ~$250 – $400/day AUD (millimetre-grade room/bay point clouds).
     - **Handheld SLAM (e.g. XGRIDS Lixel):** ~$275 – $440/day AUD (fast walk-through capture of large loading bays or ride footprints).
   - *Tip:* Confirm whether registration/export software licences are included in the hire rate before booking.

4. **Models to Skip**
   - **Skip Creality CR-Scan Ferret Pro (~$520–$700 AUD):** Too noisy on dark/shiny industrial metal and too coarse for WHS safety components; false economy compared to the Otter.
   - **Skip Creality CR-Scan RaptorX (~$10,270 AUD):** Built for automotive/aerospace CAD reverse engineering; its 34-line sub-0.02 mm point clouds are immediately decimated away when targeting `< 70k` triangle web GLBs.
   - **Skip Shining 3D EinScan H2 (~$7,480 AUD ex-GST):** Tethered, expensive, and optimised for human anatomy/medical orthotics rather than industrial plant.
