# Virtual Reality & WebXR Roadmap — WHS Queensland 3D Machinery Training

**Prepared:** 14 December 2026 (AEST) · **Status:** Research & phased proposal for discussion

## 1. Where we already stand

The current WHS Queensland prototype already has a working, browser-based WebXR foundation—meaning we do **not** need to start from scratch or commit to an app-store native engine on day one:

- **Existing WebXR implementation (`site/whs/spatial.js`):** Launches an `immersive-vr` tabletop session from any HTTPS forklift lesson (`lesson.html`), renders a 0.32× scale machine on a reference grid with a live 3D instruction card, cycles through all eight named inspection anchors on `select`, rotates 45° on `squeeze`, and restores the desktop view on `end`.
- **Automated harness (`tests/headset_qa.py`):** Already verifies mock WebXR `select`, `squeeze`, and `end` events across all eight anchors.
- **Reusable Blender → glTF pipeline:** Every machine we have built (generic forklift, Toyota 8FG25, Kubota KX080-4 with 4 articulated joints, and the Cat 950 with 5 pin-tracked hydraulic cylinders) exports as self-contained, metric-scaled glTF/GLB. Because glTF uses real metres (`1 unit = 1 m`), the exact same assets work at **1:1 full scale** in VR/MR without remodelling.

**What has NOT been tested yet:** physical headset hardware, real controller/hand-tracking ergonomics, frame rate under Quest/Vision Pro mobile GPUs, motion comfort, and live LMS/xAPI reporting from a headset browser.

---

## 2. Recommended strategic path: Browser-first WebXR before native apps

For a government/enterprise WHS L&D team, **WebXR via Three.js** is the strongest near-term vehicle because it eliminates app-store review, sideloading, and MDM friction: a learner scans a QR code or opens a URL in Meta Quest Browser (Quest 3 / 3S), Pico Browser, or Safari on Apple Vision Pro.

| Dimension | WebXR (Three.js — our current stack) | Native Engine (Unity / Unreal / OpenXR) |
| --- | --- | --- |
| **Deployment** | Instant URL / QR code over HTTPS; same codebase as desktop, tablet and phone | Per-headset builds, MDM (e.g., ArborXR / ManageXR), store or enterprise signing |
| **Hardware reach** | Meta Quest 3 / 3S (`immersive-vr` + colour passthrough `immersive-ar`), Pico 4 Ultra, Apple Vision Pro (`immersive-vr` + gaze-and-pinch) | Full device SDK access, including passthrough on visionOS and peripheral hardware |
| **Best training use** | Pre-start walkarounds, blind-spot & exclusion-zone judgement, hydraulic/articulation mechanics, hazard spotting | High-fidelity real-time physics, tactile joystick/pedal simulator rigs, multi-hour operator hours |
| **Authoring & maintenance** | Single JSON + GLB lesson pipeline already built (`build_machine.py`, `lesson.html`) | Separate engineering team and build pipeline |

**Key platform nuance (2026):**
- **Meta Quest 3 / 3S** supports both `immersive-vr` and colour passthrough **`immersive-ar`** (plus 25-joint WebXR Hand Tracking) directly in the built-in browser. Placing a **1:1 scale forklift or Cat 950** inside a real training room or depot bay via passthrough dramatically reduces motion sickness because the learner sees the real floor and walls.
- **Apple Vision Pro (visionOS Safari)** supports `immersive-vr` and natural gaze-and-pinch / WebXR Hand Input, but does **not** currently expose `immersive-ar` passthrough camera access to WebXR (Safari uses USDZ / Quick Look for AR). Designing our WebXR scenes around `immersive-vr` as the baseline with progressive `immersive-ar` passthrough on Quest 3 gives maximum cross-headset reach from one codebase.

---

## 3. Four-phase VR/MR progression for WHS Queensland

### Phase 1 — Physical headset validation & 1:1 walkaround (2–3 weeks)
*Goal: Prove comfort, readability, and real-world value on one physical headset (Meta Quest 3 or 3S) using our existing GLBs.*
1. **Upgrade `spatial.js` from tabletop-only to dual-mode:**
   - **Tabletop mode (0.32×):** Great for seated briefing and quick part overview (already built).
   - **1:1 Life-size walkaround (`local-floor`):** Place the forklift, Kubota KX080-4, or Cat 950 at true metric scale on the floor so the learner physically walks around the tyres, counterweight, blind-spot zones, and exclusion-zone rings—and can step into the **driver's seat viewpoint** at real eye height.
2. **Add Quest 3 passthrough (`immersive-ar` fallback to `immersive-vr`):**
   - Check `navigator.xr.isSessionSupported('immersive-ar')`; if supported, set `scene.background = null` so the machine sits in the actual room, with an optional toggle to enter the virtual warehouse or construction yard.
3. **Add raycast pointer + hand-tracking pinch:**
   - Replace sequential `select` cycling with direct pointing/pinching on the 3D parts (using Three.js `XRControllerModelFactory` + `XRHandModelFactory`) so learners actively inspect and find faults rather than clicking "next".
4. **Performance budget check:**
   - Target a locked **72–90 Hz** on Quest 3 mobile GPU. Our forklift GLBs (~1.8–3.5 MB) are already light; the Cat 950 (169,834 triangles) will benefit from a decimated/LOD WebXR export (target ~35k–60k triangles, merged materials, Draco/Meshopt compression) prepared by Blender.

### Phase 2 — Decision-based VR scenarios & xAPI telemetry (4–6 weeks)
*Goal: Turn passive 3D inspection into measurable WHS competency evidence.*
1. **Three high-value VR scenarios (where 3D perspective genuinely beats 2D slides):**
   - **Pre-start fault walkaround (Forklift / Cat 950):** Learner walks 360° around a 1:1 machine, points/pinches to tag 3–5 planted defects (tyre damage, missing pin retainer, leaking hydraulic hose, obstructed sightline) and records pass/tag-out decisions.
   - **Blind-spot & exclusion-zone judgement (Kubota KX080-4 / Forklift):** Toggle between **ground-worker view** (standing near the counterweight/rear swing or excavator slew arc) and **operator-seat view** so both pedestrians and operators experience what is invisible from the cab.
   - **Live hydraulic & articulation awareness (Cat 950 / GS-1932):** Trigger the 9.8 s lift/dump cycle or centre-hitch crush-zone articulation at 1:1 scale while standing safely outside the marked exclusion zone.
2. **Granular xAPI (Experience API) reporting:**
   - Extend `tracking.js` beyond SCORM completion to emit structured **xAPI statements** (`Actor -> Verb -> Object -> Result`), e.g.:
     - *inspected* `front-tyre` (time spent, angle viewed)
     - *identified* / *missed* `hydraulic-hose-fault`
     - *positioned* `pedestrian-marker` inside/outside `slew-exclusion-zone`
   - Works from Quest Browser over HTTPS directly into a Learning Record Store (LRS) or enterprise LMS without custom headset apps.

### Phase 3 — Real Queensland site capture (3D Gaussian Splatting / Photogrammetry)
*Goal: Replace generic warehouse/yard primitives with real, recognisable Queensland workplaces.*
- Instead of hand-modelling every depot, loading dock, or quarry, capture real training yards using **3D Gaussian Splatting (3DGS)** or LiDAR/photogrammetry, renderable in Three.js alongside our animated Blender machinery.
- Keep site captures anonymised/cleared for privacy and test frame-rate budgets carefully on standalone headsets (baked low-poly yard meshes + 360° equirectangular photo domes remain a reliable 90 Hz fallback).

### Phase 4 — When (and only when) to move to native Unity/Unreal + physical controls
Move off WebXR only if WHS Queensland later requires:
- Continuous physics-based **operator skill training** (bucket digging soil, pallet load-centre tipping physics, physical dual-joystick / pedal simulator chairs), or
- Multi-user co-located classroom sessions with fleet MDM control (ArborXR / ManageXR) across dozens of headsets.
Even in Phase 4, **our Blender source rigs (`.blend` / `.glb`) and SME-verified hotspot/scenario JSON transfer directly** into Unity or Unreal—zero wasted asset investment.

---

## 4. Practical hardware & budget starter kit for a pilot

- **Recommended pilot headset:** 1–2 × **Meta Quest 3S** (entry budget) or **Meta Quest 3** (sharper pancake lenses for reading small gauges, decals, and inspection cards—strongly recommended for WHS inspection tasks).
- **Desktop testing without a headset:** **Meta Immersive Web Emulator** browser extension in Chrome/Edge lets us test 6DoF head pose, controllers, and hand-tracking locally during development before hardware sign-off.
- **Comfort & accessibility rules (mandatory for WHS pilot):**
  - Default to **stationary/teleport** movement or physical room-scale walkaround—never smooth artificial joystick locomotion (main trigger for cybersickness).
  - Always maintain an **equivalent desktop/tablet/keyboard path** (already built into `lesson.html` and `digger.html`) so no learner is excluded by headset availability, glasses, motion sensitivity, or assistive technology needs.

---

## 5. Questions to raise with Bronwyn tomorrow

1. **Target audience & setting:** Would VR be used in a supervised classroom/depot induction (shared Quest 3 headsets) or self-paced online (where desktop/tablet stays primary and VR is an optional upgrade)?
2. **Highest-value first VR scenario:** Pre-start 1:1 walkaround inspection, pedestrian blind-spot / crush-zone awareness, or live machine articulation/slew exclusion zones?
3. **LMS & data:** Does the target LMS support **xAPI / LRS** (for granular fault/hazard tracking) or **SCORM 1.2/2004** only?
4. **Hardware access:** Does the team already have Quest 3 / Pico / Vision Pro headsets available for a Phase 1 physical test?
