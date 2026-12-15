# Baloo Build — Local Photo-to-`.glb` Pipeline Tools

These desktop CLI scripts run on your Windows workstation to convert **30–60+ overlapping real photographs** into a **single rotatable, textured `.glb` mesh** ready to drop straight into **Baloo Build** for 3D Callout Pinning and Totara SCORM 1.2 export — with **zero runtime AI** and **zero WASM Draco dependency**.

## 1. Non-AI Photogrammetry (Real Welds & Legible Compliance Plates)

### Primary: RealityScan Desktop CLI (Free for non-commercial govt / `< $1M USD`)
```powershell
python baloo-build/tools/photo_to_glb.py `
  --engine realityscan `
  --photos "C:\path\to\30_to_60_photos" `
  --out "C:\path\to\output\inspection_object.glb" `
  --max-tris 60000
```

### Pure Open-Source Fallback: Meshroom (`MPL-2.0`, runs on local NVIDIA CUDA)
```powershell
python baloo-build/tools/photo_to_glb.py `
  --engine meshroom `
  --photos "C:\path\to\30_to_60_photos" `
  --out "C:\path\to\output\inspection_object.glb" `
  --max-tris 60000
```

## 2. Normalise Any Existing `.glb` / `.obj` / `.fbx` for 3D Callout Pinning
Applies `Y-up`, metric transforms, centres `X=0, Z=0`, rests `minY=0`, strips disconnected photogrammetry debris, recalculates outward normals, enforces `doubleSided: false` (for clean back-face pin occlusion in Three.js), decimates to `< 60k` tris, and exports an uncompressed `.glb`:

```powershell
python baloo-build/tools/photo_to_glb.py `
  --engine normalize-only `
  --in "C:\path\to\raw_model.glb" `
  --out "C:\path\to\output\clean_model.glb" `
  --max-tris 60000
```

Then drag `clean_model.glb` straight into **Baloo Build** (`baloo-build/dist/baloo-build.html` or https://douglassutherland.com/whs/baloo-build.html), click **+ Place Callout Pin**, click the 3D surface, attach Good/Bad Evidence photos, and export **SCORM 1.2 `.zip`**!
