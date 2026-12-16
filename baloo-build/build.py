"""Compile standalone single-file Baloo Build v1 Studio (baloo-build/dist/baloo-build.html) via esbuild."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"


def find_esbuild() -> str:
    temp_bin = Path(tempfile.gettempdir()) / "whs-viewer-deps/node_modules/@esbuild/win32-x64/esbuild.exe"
    exe = os.environ.get("ESBUILD") or (str(temp_bin) if temp_bin.is_file() else shutil.which("esbuild"))
    if not exe:
        raise RuntimeError("esbuild not found. Install esbuild or set ESBUILD.")
    return exe


def bundle_iife(esbuild: str, entry: Path) -> str:
    res = subprocess.run(
        [esbuild, str(entry), "--bundle", "--format=iife", "--minify", "--target=es2020"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return res.stdout.replace("</script", "<\\/script")


def build() -> Path:
    esbuild = find_esbuild()
    DIST.mkdir(parents=True, exist_ok=True)

    css = (SRC / "styles.css").read_text(encoding="utf-8").replace("</style", "<\\/style")
    viewer_turntable_js = bundle_iife(esbuild, SRC / "viewer-turntable-entry.js")
    viewer_3d_js = bundle_iife(esbuild, SRC / "viewer-3d-entry.js")
    studio_js = bundle_iife(esbuild, SRC / "studio.js")

    html = f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Baloo Build v1 · Zero-Install Inspection Authoring Studio</title>
<style id="baloo-viewer-css">{css}</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <span class="brand-badge">Baloo Build v1</span>
    <div>
      <h1>Inspection Authoring Studio</h1>
      <small>Zero install · Zero runtime AI · Works offline from file://</small>
    </div>
  </div>
  <div class="mode-switch" role="tablist">
    <button id="btnModeAuthor" class="active" type="button">Studio (Author)</button>
    <button id="btnModeViewer" type="button">Inspector Preview</button>
  </div>
  <div class="top-actions">
    <button id="btnPlacePin" class="btn warn" type="button" disabled>+ Place Callout Pin</button>
    <button id="btnReopenTop" class="btn" type="button">Open / Re-edit Export</button>
    <button id="btnGuidedTour" class="btn" type="button" title="Start interactive 7-step walkthrough">? Guided Tour</button>
  </div>
</header>

<div id="deliveryNotice" class="notice-bar">
  <span>Reopened from a compressed delivery export — images are at exported resolution. Open the original <strong>.baloo.zip</strong> project file if you need full-resolution originals.</span>
  <button id="btnDismissNotice" class="btn" type="button" style="padding:3px 8px;">Dismiss</button>
</div>

<div id="nestedEditBar" class="nested-bar">
  <div class="nested-bar-left">
    <button id="btnBackToParent" class="btn primary" type="button">← Save &amp; Back to 360° Room</button>
    <span class="nested-pill">Editing Attached Object</span>
    <span id="nestedBreadcrumb">Place 3D Callout Pins on this object, then click <strong>Save &amp; Back to 360° Room</strong>.</span>
  </div>
  <div class="nested-bar-right">
    <button id="btnSaveReusableObj" class="btn good" type="button" title="Download this annotated 3D object as a standalone .baloo.zip to reuse in other rooms">Save as Reusable .baloo.zip</button>
  </div>
</div>

<main class="workspace">
  <section class="stage-col" id="stageHost"></section>

  <aside class="sidebar">
    <div id="sourceSection" class="side-section">
      <h2>Inspection Object / Room Source</h2>
      <div class="export-grid">
        <button id="btnPickRing" class="btn primary" type="button">+ Ring Photos</button>
        <button id="btnPickGlb" class="btn" type="button">+ 3D .glb Model</button>
        <button id="btnPickTop" class="btn" type="button">+ Top Photo</button>
        <button id="btnPickBottom" class="btn" type="button">+ Bottom Photo</button>
      </div>
      <button id="btnPickRoom" class="btn" type="button" style="width:100%;justify-content:center;margin-top:6px;">+ 360° Room Panorama Photo(s)</button>
    </div>

    <div class="side-section">
      <h2><span>Callout Pins (<span id="pinCount">0</span>)</span><span style="font-size:10.5px;font-weight:400;">Click to jump</span></h2>
      <div id="pinList" class="pin-list"></div>
    </div>

    <div id="pinEditorSection" class="side-section" style="display:none;">
      <h2>
        <span>Edit Selected Pin</span>
        <button id="btnAlsoHere" class="btn" type="button" style="padding:3px 7px;font-size:11px;">+ Also pin here</button>
      </h2>
      <div id="roomActionWrap" style="display:none;margin-bottom:9px;padding:8px;background:#0f1722;border:1px solid var(--border);border-radius:8px;">
        <div class="field" style="margin-bottom:6px;">
          <label>360° Room Hotspot Action</label>
          <select id="edRoomAction">
            <option value="callout">Open Inspection Callout &amp; Evidence</option>
            <option value="object">Pop-Out Reusable Object (.baloo.zip or .glb)</option>
            <option value="navigate">Walk to Another 360° Room Node</option>
          </select>
        </div>
        <div id="roomNavWrap" class="field" style="display:none;margin-bottom:0;">
          <label>Destination Room Node</label>
          <select id="edTargetNode"></select>
        </div>
        <div id="roomObjWrap" style="display:none;">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;font-size:11.5px;margin-bottom:6px;">
            <span id="roomObjLabel" style="color:var(--muted);">None attached</span>
            <button id="btnAttachRoomGlb" class="btn primary" type="button" style="padding:3px 8px;font-size:11px;">Attach .baloo.zip / .glb</button>
          </div>
          <div id="roomObjActions" style="display:none;gap:6px;flex-wrap:wrap;">
            <button id="btnEditRoomObj" class="btn warn" type="button" style="flex:1;justify-content:center;padding:5px 8px;font-size:11.5px;">✎ Edit Object Hotspots</button>
            <button id="btnExportRoomObj" class="btn good" type="button" style="padding:5px 8px;font-size:11px;" title="Download this attached object as a reusable .baloo.zip">Save .baloo.zip</button>
          </div>
        </div>
      </div>
      <div class="field"><label>Pin Title</label><input id="edTitle" type="text"></div>
      <div class="field"><label>Inspector Check Notes</label><textarea id="edNotes"></textarea></div>
      <div class="field">
        <label style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
          <span>Evidence Gallery (Compliant / Defect / Info)</span>
          <span style="display:inline-flex;gap:5px;">
            <button id="btnSampleWelds" class="btn" type="button" style="padding:2px 7px;font-size:11px;">+ Sample Welds</button>
            <button id="btnAddEvidence" class="btn" type="button" style="padding:2px 7px;font-size:11px;">+ Add Photos</button>
          </span>
        </label>
        <div id="evMiniList" class="ev-mini-list"></div>
      </div>
      <div class="field" style="display:flex;align-items:center;justify-content:space-between;">
        <label style="margin:0;">Enable Spot-Check Grid (2–9 photos)</label>
        <input id="edSpotToggle" type="checkbox">
      </div>
      <div id="spotFields" style="display:none;">
        <div class="field"><label>Spot-Check Prompt</label><input id="edSpotPrompt" type="text"></div>
        <div style="display:grid;grid-template-columns:1fr auto;gap:8px;align-items:center;margin-bottom:9px;">
          <select id="edSpotMode"><option value="single">Single select</option><option value="multi">Multi select</option></select>
          <label style="margin:0;font-size:11.5px;display:inline-flex;align-items:center;gap:4px;"><input id="edSpotShuffle" type="checkbox">Shuffle</label>
        </div>
      </div>
      <div style="display:flex;gap:7px;flex-wrap:wrap;">
        <button id="btnPreviewModal" class="btn primary" type="button">Preview Modal</button>
        <button id="btnDeletePin" class="btn danger" type="button">Delete Pin</button>
      </div>
    </div>

    <div class="side-section">
      <h2>Simulated Totara SCORM 1.2 Runtime</h2>
      <div class="scorm-box">
        <div class="scorm-row"><span>Pins viewed</span><strong id="scormPins">0 / 0</strong></div>
        <div class="scorm-row"><span>Spot-Checks attempted</span><strong id="scormChecks">0 / 0</strong></div>
        <div class="scorm-row"><span>cmi.core.score.raw</span><strong id="scormScore">—</strong></div>
        <div class="scorm-row"><span>cmi.core.lesson_status</span><span id="scormStatus" class="status-pill inc">incomplete</span></div>
      </div>
      <details style="margin-top:8px;">
        <summary style="cursor:pointer;font-size:11.5px;color:var(--accent);font-weight:600;">Live SCORM 1.2 API Call Log</summary>
        <div style="margin-top:6px;">
          <pre id="scormLogPre" style="margin:0;padding:8px;background:#090f18;border:1px solid var(--border);border-radius:7px;font-size:10.5px;color:#a5f3fc;max-height:130px;overflow:auto;white-space:pre-wrap;">Switch to Inspector Preview to log live SCORM 1.2 calls…</pre>
          <button id="btnSimFinish" class="btn" type="button" style="margin-top:6px;font-size:11px;padding:4px 8px;">Simulate LMSFinish()</button>
        </div>
      </details>
    </div>

    <div id="metaSection" class="side-section">
      <h2>Course Metadata (WHS Defaults)</h2>
      <div class="field"><label>Course / Object Title</label><input id="metaTitle" type="text"></div>
      <div class="field"><label>Subtitle / Site Reference</label><input id="metaSubtitle" type="text"></div>
      <div class="field"><label>Organisation</label><input id="metaOrg" type="text"></div>
      <div class="field"><label>Disclaimer</label><textarea id="metaDisclaimer"></textarea></div>
    </div>

    <div id="exportSection" class="side-section">
      <h2><span>Export Package</span><span style="font-size:11px;color:var(--accent);">Est: <b id="estSize">35 KB</b></span></h2>
      <div class="field">
        <label>Delivery Image Compression Preset</label>
        <select id="presetSelect">
          <option value="lms-compact">LMS Compact (1920 px · JPEG 82%)</option>
          <option value="high-detail" selected>High-Detail Inspection (2560 px · JPEG 88%)</option>
          <option value="original">Original (Uncompressed)</option>
        </select>
      </div>
      <div class="export-grid">
        <button class="btn primary" type="button" data-export="scorm-1.2">SCORM 1.2 .zip</button>
        <button class="btn" type="button" data-export="xapi">xAPI .zip</button>
        <button class="btn" type="button" data-export="static-html">Static HTML</button>
        <button class="btn" type="button" data-export="ggpkg">Garden Gnome .ggpkg</button>
      </div>
      <button class="btn good" type="button" data-export="baloo-project" style="width:100%;justify-content:center;margin-top:7px;">Save Project (.baloo.zip · Originals)</button>
    </div>
  </aside>
</main>

<div id="libModalBackdrop" class="modal-backdrop">
  <div class="modal" role="dialog" aria-modal="true" style="width:min(820px,96vw);">
    <div class="modal-head">
      <div>
        <h3 id="libModalTitle">Import Assets</h3>
        <small id="libModalSub" style="color:var(--muted);">Choose from built-in open-licence samples or upload from your computer</small>
      </div>
      <button id="btnCloseLibModal" class="btn" type="button">Close ✕</button>
    </div>
    <div id="libModalBody" class="modal-body"></div>
  </div>
</div>

<div id="toast" class="toast"></div>
<input id="pickRing" type="file" accept="image/*" multiple hidden>
<input id="pickTop" type="file" accept="image/*" hidden>
<input id="pickBottom" type="file" accept="image/*" hidden>
<input id="pickGlb" type="file" accept=".glb,model/gltf-binary" hidden>
<input id="pickRoom" type="file" accept="image/*" multiple hidden>
<input id="pickRoomGlb" type="file" accept=".glb,.zip,.ggpkg,.html,.htm,model/gltf-binary" hidden>
<input id="pickEvidence" type="file" accept="image/*" multiple hidden>
<input id="pickReopen" type="file" accept=".zip,.ggpkg,.html,.htm" hidden>

<script id="baloo-viewer-turntable-js" type="text/plain">{viewer_turntable_js}</script>
<script id="baloo-viewer-3d-js" type="text/plain">{viewer_3d_js}</script>
<script>{studio_js}</script>
</body>
</html>
"""

    out = DIST / "baloo-build.html"
    out.write_text(html, encoding="utf-8")
    print(f"Built {out} ({out.stat().st_size:,} bytes)")
    print(f"  viewer-turntable IIFE: {len(viewer_turntable_js):,} bytes")
    print(f"  viewer-3d IIFE:        {len(viewer_3d_js):,} bytes")
    print(f"  studio IIFE:           {len(studio_js):,} bytes")
    return out


if __name__ == "__main__":
    build()
