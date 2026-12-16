// Baloo Build v1 — Browser-Only Authoring Studio (zero install, zero runtime AI, file:// safe).
import * as THREE from "./vendor/three.module.js";
import { mountViewer } from "./viewer.js";
import {
  PRESETS,
  estimateDeliveryBytes,
  formatBytes,
  getImageDimensions,
  mimeFromName
} from "./media.js";
import { exportPackage, importReopenableFile, triggerDownload } from "./exporters.js";
import { createTutorial } from "./tutorial.js";

function createEmptyProject() {
  return {
    schemaVersion: 1,
    app: "baloo-build",
    exportedFrom: "project",
    meta: {
      title: "New WHS Inspection Object",
      subtitle: "Visual inspection reference",
      organisation: "Workplace Health and Safety Queensland",
      instructions: "Drag to rotate, scroll to zoom up to 5×, click numbered pins to inspect.",
      disclaimer: "Training reference only — verify against current manufacturer documentation and WHS legislation."
    },
    compression: { preset: "high-detail", maxEdgePx: 2560, jpegQuality: 0.88 },
    object: {
      mode: "turntable",
      ringFrames: [],
      roomNodes: [],
      topFrame: null,
      bottomFrame: null,
      glbAssetId: null
    },
    pins: [],
    assets: {}
  };
}

let project = createEmptyProject();
let assetStore = new Map(); // assetId -> { bytes, mime, originalName, width, height, url }
let editStack = []; // nested editor frames: { parentProject, parentPinId, parentSelectedPinId, parentRoomNodeId }
let mode = "author"; // "author" | "viewer"
let placingMode = null; // null | "new" | "also"
let selectedPinId = null;
let viewer = null;
let tutorial = null;
let idSeq = 1;
const scormLogLines = [];

function pushScormLog(call, result = '"true"') {
  const ts = new Date().toLocaleTimeString("en-AU", { hour12: false });
  scormLogLines.push(`[${ts}] API.${call} -> ${result}`);
  if (scormLogLines.length > 60) scormLogLines.shift();
  const pre = document.getElementById("scormLogPre");
  if (pre) pre.textContent = scormLogLines.join("\n");
}

const nextId = prefix => `${prefix}_${Date.now().toString(36)}_${idSeq++}`;
const $ = id => document.getElementById(id);

function showToast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(showToast._tid);
  showToast._tid = setTimeout(() => t.classList.remove("show"), 3200);
}

function showDeliveryBanner(show) {
  $("deliveryNotice").classList.toggle("show", Boolean(show));
}

function resolveAssetUrl(assetId) {
  const entry = assetStore.get(assetId);
  if (!entry) return "";
  if (!entry.url) entry.url = URL.createObjectURL(new Blob([entry.bytes], { type: entry.mime }));
  return entry.url;
}

async function resolveAssetBytes(assetId) {
  const entry = assetStore.get(assetId);
  if (!entry) throw new Error(`Missing asset ${assetId}`);
  return entry.bytes;
}

async function addFileAsset(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  const mime = file.type || mimeFromName(file.name);
  let dims = {};
  if (mime.startsWith("image/")) {
    try { dims = await getImageDimensions(bytes, mime); } catch { dims = {}; }
  }
  const id = nextId("a");
  assetStore.set(id, { bytes, mime, originalName: file.name, ...dims, url: null });
  return id;
}

function hasObjectLoaded() {
  if (project.object.mode === "glb") return Boolean(project.object.glbAssetId);
  if (project.object.mode === "room360") return (project.object.roomNodes || []).length > 0;
  return project.object.ringFrames.length > 0 || Boolean(project.object.topFrame) || Boolean(project.object.bottomFrame);
}

function remountStage() {
  const host = $("stageHost");
  if (viewer) { viewer.dispose(); viewer = null; }

  if (!hasObjectLoaded()) {
    host.innerHTML = `
      <div class="empty-stage">
        <div class="empty-drop">
          <h2>Drop photos, a 3D .glb, or a saved Baloo Build package</h2>
          <p>Import <strong>8–36 photos</strong> for a 5× deep-zoom turntable (plus optional Top &amp; Bottom views), drop a <strong>.glb</strong> 3D model, or drag any previous <strong>.baloo.zip / SCORM / xAPI / .ggpkg / Static HTML</strong> export here to re-edit.</p>
          <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap;">
            <button class="btn primary" type="button" id="emptyPickRing">+ Import Ring Photos</button>
            <button class="btn" type="button" id="emptyPickGlb">+ Import 3D .glb</button>
            <button class="btn" type="button" id="emptyPickRoom">+ 360° Room Photo(s)</button>
            <button class="btn good" type="button" id="emptyReopen">Open Existing Export</button>
          </div>
        </div>
      </div>`;
    $("emptyPickRing").addEventListener("click", () => $("pickRing").click());
    $("emptyPickGlb").addEventListener("click", () => openLibraryModal("glb"));
    $("emptyPickRoom").addEventListener("click", () => openLibraryModal("room"));
    $("emptyReopen").addEventListener("click", () => $("pickReopen").click());
    return;
  }

  viewer = mountViewer(host, {
    project,
    resolveAssetUrl,
    resolveAssetBytes,
    courseMode: "standalone",
    threeLib: THREE,
    authorHooks: {
      isAuthorMode: () => mode === "author",
      isPlacingPin: () => mode === "author" && Boolean(placingMode),
      onSelectPin: id => { selectedPinId = id; renderSidebar(); },
      onRemoveFrame: id => {
        project.object.ringFrames = project.object.ringFrames.filter(f => f.id !== id);
        remountStage();
        renderSidebar();
      },
      onReorderFrame: (fromIdx, toIdx) => {
        const arr = project.object.ringFrames;
        const [moved] = arr.splice(fromIdx, 1);
        if (moved) arr.splice(toIdx, 0, moved);
        viewer?.render();
        showToast("Reordered angle frame.");
      },
      onRenameFrame: (frameId, label) => {
        const f = project.object.ringFrames.find(x => x.id === frameId);
        if (f) { f.label = label; viewer?.render(); }
      },
      onReorderRoomNode: (fromIdx, toIdx) => {
        const arr = project.object.roomNodes || [];
        const [moved] = arr.splice(fromIdx, 1);
        if (moved) arr.splice(toIdx, 0, moved);
        viewer?.render();
        renderSidebar();
        showToast("Reordered 360° room node.");
      },
      onRenameRoomNode: (nodeId, label) => {
        const n = (project.object.roomNodes || []).find(x => x.id === nodeId);
        if (n) { n.label = label; viewer?.render(); renderSidebar(); }
      },
      onPlacePin2d: (frameId, x, y) => {
        if (placingMode === "also" && selectedPinId) {
          const pin = project.pins.find(p => p.id === selectedPinId);
          if (pin) {
            pin.anchor.frameCoords[frameId] = { x, y };
            showToast(`Also pinned "${pin.title}" on this angle.`);
          }
        } else {
          const num = project.pins.length + 1;
          const id = nextId("p");
          project.pins.push({
            id,
            number: num,
            title: `Inspection Point ${num}`,
            notes: "Describe what the inspector should check at this location.",
            anchor: { primaryFrameId: frameId, frameCoords: { [frameId]: { x, y } }, point3d: null, normal3d: null, camera3d: null },
            evidence: [],
            spotCheck: { enabled: false, selectionMode: "single", prompt: "Select the compliant example.", shuffle: false, correctEvidenceIds: [] }
          });
          selectedPinId = id;
          showToast(`Placed Pin ${num}.`);
        }
        setPlacingMode(null);
        viewer.setSelectedPin(selectedPinId);
        renderSidebar();
      },
      onPlacePin3d: ({ point3d, normal3d, camera3d }) => {
        const num = project.pins.length + 1;
        const id = nextId("p");
        project.pins.push({
          id,
          number: num,
          title: `3D Inspection Point ${num}`,
          notes: "Describe what the inspector should verify at this 3D location.",
          anchor: { primaryFrameId: null, frameCoords: {}, point3d, normal3d, camera3d },
          evidence: [],
          spotCheck: { enabled: false, selectionMode: "single", prompt: "Select the compliant example.", shuffle: false, correctEvidenceIds: [] }
        });
        selectedPinId = id;
        setPlacingMode(null);
        viewer.setSelectedPin(selectedPinId);
        renderSidebar();
        showToast(`Placed 3D Pin ${num} on mesh surface.`);
      },
      onPlacePinRoom: ({ nodeId, dir }) => {
        const num = project.pins.length + 1;
        const id = nextId("p");
        project.pins.push({
          id,
          number: num,
          title: `Room Hotspot ${num}`,
          notes: "Inspect this location or attach a reusable 3D object / walkaround link.",
          roomAction: "callout",
          targetNodeId: null,
          embeddedGlbAssetId: null,
          anchor: { primaryFrameId: null, frameCoords: {}, point3d: null, normal3d: null, camera3d: null, room360: { nodeId, dir } },
          evidence: [],
          spotCheck: { enabled: false, selectionMode: "single", prompt: "Select the compliant example.", shuffle: false, correctEvidenceIds: [] }
        });
        selectedPinId = id;
        setPlacingMode(null);
        viewer.setSelectedPin(selectedPinId);
        renderSidebar();
        showToast(`Placed 360° Room Hotspot ${num}.`);
      },
      onProgressChange: stats => {
        updateScormPreview(stats);
        if (stats.hasScore) {
          pushScormLog(`LMSSetValue("cmi.core.score.min", "0")`);
          pushScormLog(`LMSSetValue("cmi.core.score.max", "100")`);
          pushScormLog(`LMSSetValue("cmi.core.score.raw", "${stats.scorePercent}")`);
        }
        pushScormLog(`LMSSetValue("cmi.core.lesson_status", "${stats.completed ? "completed" : "incomplete"}")`);
        pushScormLog(`LMSCommit("")`);
      }
    }
  });
}

function setPlacingMode(next) {
  placingMode = next;
  $("btnPlacePin").classList.toggle("active-tool", next === "new");
  const alsoBtn = $("btnAlsoHere");
  if (alsoBtn) alsoBtn.classList.toggle("active-tool", next === "also");
  viewer?.setPlacingCursor(Boolean(next));
  if (next === "new") showToast("Click on the object to place a new Callout Pin.");
  if (next === "also") showToast("Click on this angle to also anchor the selected pin here.");
}

function updateScormPreview(stats) {
  const s = stats || viewer?.getCompletionStats() || { viewed: 0, totalPins: project.pins.length, attempted: 0, spotCount: 0, completed: false, hasScore: false, scorePercent: 0 };
  $("scormPins").textContent = `${s.viewed} / ${s.totalPins}`;
  $("scormChecks").textContent = `${s.attempted} / ${s.spotCount}`;
  $("scormScore").textContent = s.hasScore ? `${s.scorePercent} / 100` : "—";
  const pill = $("scormStatus");
  pill.textContent = s.completed ? "completed" : "incomplete";
  pill.className = "status-pill " + (s.completed ? "done" : "inc");
}

function updateSizeEstimate() {
  const presetId = $("presetSelect").value;
  const est = estimateDeliveryBytes(assetStore, presetId);
  $("estSize").textContent = formatBytes(est);
}

function renderSidebar() {
  const isAuthor = mode === "author";
  const isNested = editStack.length > 0;
  const nestedBar = $("nestedEditBar");
  if (nestedBar) {
    nestedBar.classList.toggle("show", isNested);
    if (isNested) {
      const topFrame = editStack[editStack.length - 1];
      const parentPin = topFrame.parentProject.pins.find(p => p.id === topFrame.parentPinId);
      const parentTitle = topFrame.parentProject.meta?.title || "360° Room";
      const objTitle = project.meta?.title || "3D Object";
      const pinCnt = project.pins.length;
      $("nestedBreadcrumb").innerHTML =
        `Hotspot #${parentPin?.number ?? "?"} · <strong>${escapeHtml(objTitle)}</strong> (${pinCnt} inner hotspot${pinCnt === 1 ? "" : "s"}) inside <strong>${escapeHtml(parentTitle)}</strong>`;
    }
  }
  $("btnPlacePin").style.display = isAuthor ? "inline-flex" : "none";
  $("btnPlacePin").disabled = !hasObjectLoaded();
  $("sourceSection").style.display = (isAuthor && !isNested) ? "block" : "none";
  $("metaSection").style.display = isAuthor ? "block" : "none";
  $("exportSection").style.display = (isAuthor && !isNested) ? "block" : "none";

  // Sync metadata inputs
  $("metaTitle").value = project.meta.title || "";
  $("metaSubtitle").value = project.meta.subtitle || "";
  $("metaOrg").value = project.meta.organisation || "";
  $("metaDisclaimer").value = project.meta.disclaimer || "";
  $("presetSelect").value = project.compression?.preset || "high-detail";
  updateSizeEstimate();

  // Pin list
  $("pinCount").textContent = project.pins.length;
  const list = $("pinList");
  list.innerHTML = "";
  if (!project.pins.length) {
    list.innerHTML = `<div style="font-size:12px;color:var(--muted);">No Callout Pins yet. Load an object and click <strong>+ Place Callout Pin</strong>.</div>`;
  }
  project.pins.forEach(pin => {
    const card = document.createElement("div");
    card.className = "pin-card" + (pin.id === selectedPinId ? " selected" : "");
    let subline = `${pin.evidence.length} evidence${pin.spotCheck?.enabled ? " · Spot-Check" : ""}`;
    if (project.object.mode === "room360" && pin.roomAction === "object") {
      const innerCount = pin.embeddedProject ? (pin.embeddedProject.pins?.length || 0) : 0;
      subline = (pin.embeddedProject || pin.embeddedGlbAssetId)
        ? `⬢ 3D Object · ${innerCount} inner hotspot${innerCount === 1 ? "" : "s"}`
        : "⬢ Pop-Out Object (none attached)";
    } else if (project.object.mode === "room360" && pin.roomAction === "navigate") {
      subline = "➜ Walk to room node";
    }
    card.innerHTML = `
      <div class="pin-num">${pin.number}</div>
      <div class="pin-card-body">
        <strong>${escapeHtml(pin.title)}</strong>
        <small>${subline}</small>
      </div>`;
    card.addEventListener("click", () => {
      selectedPinId = pin.id;
      viewer?.jumpToPin(pin.id, mode === "viewer");
      renderSidebar();
    });
    list.appendChild(card);
  });

  // Selected Pin Editor
  const sel = project.pins.find(p => p.id === selectedPinId);
  $("pinEditorSection").style.display = (isAuthor && sel) ? "block" : "none";
  if (isAuthor && sel) {
    $("btnAlsoHere").style.display = project.object.mode === "turntable" ? "inline-flex" : "none";
    const isRoom = project.object.mode === "room360";
    $("roomActionWrap").style.display = isRoom ? "block" : "none";
    if (isRoom) {
      $("edRoomAction").value = sel.roomAction || "callout";
      $("roomNavWrap").style.display = sel.roomAction === "navigate" ? "block" : "none";
      $("roomObjWrap").style.display = sel.roomAction === "object" ? "block" : "none";
      const navSel = $("edTargetNode");
      navSel.innerHTML = (project.object.roomNodes || []).map(n => `<option value="${n.id}" ${sel.targetNodeId === n.id ? "selected" : ""}>${escapeHtml(n.label)}</option>`).join("");
      const hasAttachedObj = Boolean(sel.embeddedProject || sel.embeddedGlbAssetId);
      const innerPinCount = sel.embeddedProject ? (sel.embeddedProject.pins?.length || 0) : 0;
      $("roomObjLabel").textContent = sel.embeddedProject
        ? `${sel.embeddedProject.meta?.title || "Reusable Object"} (${innerPinCount} inner hotspot${innerPinCount === 1 ? "" : "s"})`
        : (sel.embeddedGlbAssetId ? `${assetStore.get(sel.embeddedGlbAssetId)?.originalName || "Attached .glb"} (0 inner hotspots)` : "None attached");
      $("roomObjActions").style.display = hasAttachedObj ? "flex" : "none";
      $("btnEditRoomObj").textContent = `✎ Edit Object Hotspots (${innerPinCount})`;
    }
    $("edTitle").value = sel.title || "";
    $("edNotes").value = sel.notes || "";
    $("edSpotToggle").checked = Boolean(sel.spotCheck?.enabled);
    $("edSpotMode").value = sel.spotCheck?.selectionMode || "single";
    $("edSpotShuffle").checked = Boolean(sel.spotCheck?.shuffle);
    $("edSpotPrompt").value = sel.spotCheck?.prompt || "";
    $("spotFields").style.display = sel.spotCheck?.enabled ? "block" : "none";

    // Render evidence list
    const evHost = $("evMiniList");
    evHost.innerHTML = "";
    sel.evidence.forEach(ev => {
      const isCorrect = (sel.spotCheck?.correctEvidenceIds || []).includes(ev.id);
      const row = document.createElement("div");
      row.className = "ev-mini";
      row.innerHTML = `
        <img src="${resolveAssetUrl(ev.assetId)}" alt="">
        <div style="display:flex;flex-direction:column;gap:4px;">
          <input type="text" data-ev-cap="${ev.id}" value="${escapeAttr(ev.caption)}" placeholder="Caption">
          <div style="display:flex;gap:5px;align-items:center;">
            <select data-ev-tag="${ev.id}" style="width:auto;padding:3px 5px;font-size:11px;">
              <option value="compliant" ${ev.tag === "compliant" ? "selected" : ""}>Compliant</option>
              <option value="defect" ${ev.tag === "defect" ? "selected" : ""}>Defect</option>
              <option value="info" ${ev.tag === "info" ? "selected" : ""}>Info</option>
            </select>
            ${sel.spotCheck?.enabled ? `<label style="display:inline-flex;align-items:center;gap:3px;margin:0;font-size:11px;color:var(--green);"><input type="checkbox" data-ev-ok="${ev.id}" ${isCorrect ? "checked" : ""}>Correct</label>` : ""}
          </div>
        </div>
        <button class="btn danger" type="button" data-ev-rm="${ev.id}" style="padding:3px 7px;">×</button>
      `;
      evHost.appendChild(row);
    });

    evHost.querySelectorAll("[data-ev-cap]").forEach(inp => {
      inp.addEventListener("input", () => {
        const ev = sel.evidence.find(x => x.id === inp.getAttribute("data-ev-cap"));
        if (ev) ev.caption = inp.value;
      });
    });
    evHost.querySelectorAll("[data-ev-tag]").forEach(selEl => {
      selEl.addEventListener("change", () => {
        const ev = sel.evidence.find(x => x.id === selEl.getAttribute("data-ev-tag"));
        if (ev) ev.tag = selEl.value;
      });
    });
    evHost.querySelectorAll("[data-ev-ok]").forEach(chk => {
      chk.addEventListener("change", () => {
        const id = chk.getAttribute("data-ev-ok");
        const set = new Set(sel.spotCheck.correctEvidenceIds || []);
        if (sel.spotCheck.selectionMode === "single" && chk.checked) {
          sel.spotCheck.correctEvidenceIds = [id];
          renderSidebar();
        } else {
          chk.checked ? set.add(id) : set.delete(id);
          sel.spotCheck.correctEvidenceIds = [...set];
        }
      });
    });
    evHost.querySelectorAll("[data-ev-rm]").forEach(btn => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-ev-rm");
        sel.evidence = sel.evidence.filter(x => x.id !== id);
        sel.spotCheck.correctEvidenceIds = (sel.spotCheck.correctEvidenceIds || []).filter(x => x !== id);
        renderSidebar();
      });
    });
  }

  updateScormPreview();
  tutorial?.checkAutoAdvance();
}

// --- Import Handlers ---
async function handleRingPhotos(fileList) {
  const files = [...fileList].filter(f => (f.type || mimeFromName(f.name)).startsWith("image/"))
    .sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  if (!files.length) return;
  project.object.mode = "turntable";
  project.object.glbAssetId = null;
  for (const f of files) {
    const assetId = await addFileAsset(f);
    project.object.ringFrames.push({
      id: nextId("f"),
      label: f.name.replace(/\.[^.]+$/, ""),
      assetId
    });
  }
  remountStage();
  renderSidebar();
  showToast(`Imported ${files.length} ring photo(s).`);
}

async function handleSlotPhoto(slot, file) {
  if (!file) return;
  project.object.mode = "turntable";
  project.object.glbAssetId = null;
  const assetId = await addFileAsset(file);
  const frameObj = { id: slot, label: slot === "top" ? "Top" : "Bottom", assetId };
  if (slot === "top") project.object.topFrame = frameObj;
  else project.object.bottomFrame = frameObj;
  remountStage();
  renderSidebar();
  showToast(`Set ${frameObj.label} view photo.`);
}

async function handleGlbFile(file) {
  if (!file) return;
  if (project.object.mode === "room360" && editStack.length === 0) {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) {
      await handleRoomObjectGlb(file);
      return;
    }
    const ok = window.confirm(
      "You currently have a 360° Room open.\n\nReplace the entire room with a standalone 3D model?\n\nTip: Click Cancel, place a Room Hotspot, and set its Action to 'Pop-Out Reusable Object' to keep your 360° Room."
    );
    if (!ok) return;
  }
  const assetId = await addFileAsset(file);
  project.object.mode = "glb";
  project.object.glbAssetId = assetId;
  project.object.ringFrames = [];
  project.object.roomNodes = [];
  project.object.topFrame = null;
  project.object.bottomFrame = null;
  remountStage();
  renderSidebar();
  showToast(`Loaded 3D model: ${file.name}`);
}

async function handleRoomPhotos(fileList) {
  const files = [...fileList].filter(f => (f.type || mimeFromName(f.name)).startsWith("image/"))
    .sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  if (!files.length) return;
  project.object.mode = "room360";
  project.object.glbAssetId = null;
  project.object.ringFrames = [];
  project.object.topFrame = null;
  project.object.bottomFrame = null;
  if (!project.object.roomNodes) project.object.roomNodes = [];
  for (const f of files) {
    const assetId = await addFileAsset(f);
    project.object.roomNodes.push({
      id: nextId("n"),
      label: f.name.replace(/\.[^.]+$/, "").replace(/[-_]+/g, " "),
      assetId
    });
  }
  remountStage();
  renderSidebar();
  showToast(`Loaded ${files.length} 360° room photo(s).`);
}

function remapProjectAssetIds(subProj, subAssets, prefix) {
  const idMap = new Map();
  for (const [oldId, entry] of subAssets) {
    const newId = `${prefix}_${oldId}`;
    idMap.set(oldId, newId);
    assetStore.set(newId, { ...entry, url: null });
  }
  const cloned = JSON.parse(JSON.stringify(subProj));
  const mapId = id => (id && idMap.has(id) ? idMap.get(id) : id);
  if (cloned.object.glbAssetId) cloned.object.glbAssetId = mapId(cloned.object.glbAssetId);
  (cloned.object.ringFrames || []).forEach(f => { f.assetId = mapId(f.assetId); });
  (cloned.object.roomNodes || []).forEach(n => { n.assetId = mapId(n.assetId); });
  if (cloned.object.topFrame?.assetId) cloned.object.topFrame.assetId = mapId(cloned.object.topFrame.assetId);
  if (cloned.object.bottomFrame?.assetId) cloned.object.bottomFrame.assetId = mapId(cloned.object.bottomFrame.assetId);
  (cloned.pins || []).forEach(p => {
    if (p.embeddedGlbAssetId) p.embeddedGlbAssetId = mapId(p.embeddedGlbAssetId);
    (p.evidence || []).forEach(e => { e.assetId = mapId(e.assetId); });
  });
  cloned.assets = {};
  return cloned;
}

function buildEmbeddedGlbProject(assetId, title) {
  return {
    schemaVersion: 1,
    app: "baloo-build",
    exportedFrom: "project",
    meta: {
      title: title || "3D Inspection Object",
      subtitle: `Attached to ${project.meta?.title || "360° Room"}`,
      organisation: project.meta?.organisation || "Workplace Health and Safety Queensland",
      instructions: "Drag to orbit 360°, scroll to zoom, click numbered pins to inspect.",
      disclaimer: project.meta?.disclaimer || "Training reference only — verify against current manufacturer documentation and WHS legislation."
    },
    compression: { ...(project.compression || { preset: "high-detail", maxEdgePx: 2560, jpegQuality: 0.88 }) },
    object: {
      mode: "glb",
      ringFrames: [],
      roomNodes: [],
      topFrame: null,
      bottomFrame: null,
      glbAssetId: assetId
    },
    pins: [],
    assets: {}
  };
}

function ensurePinEmbeddedProject(pin) {
  if (!pin) return null;
  if (pin.embeddedProject) return pin.embeddedProject;
  if (pin.embeddedGlbAssetId) {
    const rawName = assetStore.get(pin.embeddedGlbAssetId)?.originalName || pin.title || "3D Object";
    const cleanTitle = rawName.replace(/\.glb$/i, "").replace(/[-_]+/g, " ");
    pin.embeddedProject = buildEmbeddedGlbProject(pin.embeddedGlbAssetId, cleanTitle);
    pin.embeddedGlbAssetId = null;
    return pin.embeddedProject;
  }
  return null;
}

function enterNestedObjectEditor(pin) {
  const sub = ensurePinEmbeddedProject(pin);
  if (!sub) {
    showToast("Attach a .glb or .baloo.zip object first.");
    return;
  }
  editStack.push({
    parentProject: project,
    parentPinId: pin.id,
    parentSelectedPinId: selectedPinId,
    parentRoomNodeId: viewer?.getRoomNodeId?.() || null
  });
  project = sub;
  selectedPinId = project.pins[0]?.id || null;
  mode = "author";
  $("btnModeAuthor").classList.add("active");
  $("btnModeViewer").classList.remove("active");
  setPlacingMode(null);
  remountStage();
  renderSidebar();
  showToast(`Editing "${project.meta.title}" — click "+ Place Callout Pin" to add 3D hotspots, then "← Save & Back to 360° Room".`);
}

function exitNestedObjectEditor() {
  if (!editStack.length) return;
  const savedObj = project;
  const frame = editStack.pop();
  const parentPin = frame.parentProject.pins.find(p => p.id === frame.parentPinId);
  if (parentPin) {
    parentPin.embeddedProject = savedObj;
    parentPin.embeddedGlbAssetId = null;
    parentPin.roomAction = "object";
  }
  project = frame.parentProject;
  selectedPinId = frame.parentSelectedPinId;
  mode = "author";
  $("btnModeAuthor").classList.add("active");
  $("btnModeViewer").classList.remove("active");
  setPlacingMode(null);
  remountStage();
  if (frame.parentRoomNodeId) viewer?.setRoomNodeId?.(frame.parentRoomNodeId);
  if (selectedPinId) viewer?.setSelectedPin?.(selectedPinId);
  renderSidebar();
  showToast(`Saved ${savedObj.pins.length} hotspot(s) on "${savedObj.meta.title}" and returned to 360° Room.`);
}

async function handleRoomObjectGlb(file) {
  const sel = project.pins.find(p => p.id === selectedPinId);
  if (!sel || !file) return;
  if (/\.(zip|ggpkg|html?)$/i.test(file.name)) {
    try {
      const { project: subProj, assets: subAssets } = await importReopenableFile(file);
      sel.embeddedProject = remapProjectAssetIds(subProj, subAssets, nextId("sub"));
      sel.embeddedGlbAssetId = null;
      sel.roomAction = "object";
      renderSidebar();
      viewer?.render();
      const cnt = sel.embeddedProject.pins?.length || 0;
      showToast(`Attached "${sel.embeddedProject.meta?.title || file.name}" (${cnt} inner hotspot${cnt === 1 ? "" : "s"}) — click "✎ Edit Object Hotspots" to edit.`);
    } catch (err) {
      showToast(`Could not attach reusable object: ${err.message}`);
    }
    return;
  }
  const assetId = await addFileAsset(file);
  const cleanTitle = file.name.replace(/\.glb$/i, "").replace(/[-_]+/g, " ");
  sel.embeddedProject = buildEmbeddedGlbProject(assetId, cleanTitle);
  sel.embeddedGlbAssetId = null;
  sel.roomAction = "object";
  renderSidebar();
  viewer?.render();
  if (!tutorial?.isActive?.()) {
    enterNestedObjectEditor(sel);
  } else {
    showToast(`Attached 3D object "${cleanTitle}" — click "✎ Edit Object Hotspots" to add hotspots on it.`);
  }
}

async function handleEvidencePhotos(fileList) {
  const sel = project.pins.find(p => p.id === selectedPinId);
  if (!sel) return;
  const files = [...fileList].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  for (const f of files) {
    const assetId = await addFileAsset(f);
    sel.evidence.push({
      id: nextId("ev"),
      assetId,
      tag: "defect",
      caption: f.name.replace(/\.[^.]+$/, "").replace(/[-_]+/g, " "),
      explanation: ""
    });
  }
  renderSidebar();
  showToast(`Added ${files.length} evidence photo(s) to Pin ${sel.number}.`);
}

let reopenSeq = 0;

async function handleReopenFile(file) {
  const mySeq = ++reopenSeq;
  try {
    const { project: loaded, assets } = await importReopenableFile(file);
    if (mySeq !== reopenSeq) return;
    editStack = [];
    project = loaded;
    assetStore = new Map();
    for (const [id, entry] of assets) {
      assetStore.set(id, { ...entry, url: null });
    }
    selectedPinId = project.pins[0]?.id || null;
    showDeliveryBanner(project.exportedFrom === "delivery");
    remountStage();
    renderSidebar();
    showToast(`Reopened "${project.meta.title}" from ${file.name}`);
  } catch (err) {
    showToast(`Could not open ${file.name}: ${err.message}`);
  }
}

async function runExport(format) {
  if (!hasObjectLoaded()) { showToast("Load photos or a .glb model before exporting."); return; }
  const presetId = $("presetSelect").value;
  showToast(`Building ${format} package…`);
  try {
    const pkg = await exportPackage(format, project, assetStore, presetId);
    triggerDownload(pkg);
    showToast(`Exported ${pkg.filename} (${formatBytes(pkg.bytes.length)})`);
    return pkg;
  } catch (err) {
    showToast(`Export failed: ${err.message}`);
    throw err;
  }
}

const BUILTIN_GLB_LIBRARY = [
  { id: "burner", title: "Workshop Drum Burner & Flue Wall (Blender)", url: "baloo-assets/workshop_burner.glb", thumb: "baloo-assets/workshop_burner_front.png", badge: "WHS 3D Lab · Blender (11 Parts)", desc: "Textured drum heater, blower housing, flue pipe through brick wall hole & red conduit." },
  { id: "compressor", title: "Workshop Air Compressor (55 L · Blender)", url: "baloo-assets/compressor_blender.glb", thumb: "baloo-assets/compressor_blender_front.png", badge: "WHS 3D Lab · Blender (11 Parts)", desc: "Measured 55 L Peerless P14-class air compressor with compliance plate, safety valve & belt guard." },
  { id: "kubota", title: "Kubota KX080-4 Excavator", url: "excavator.glb", thumb: "kubota.jpg", badge: "WHS 3D Lab · Blender", desc: "Measured articulated mini-excavator model." },
  { id: "cat950", title: "Cat 950 Wheel Loader", url: "cat-950.glb", thumb: "cat-950.jpg", badge: "WHS 3D Lab · Blender", desc: "Measured wheel loader with hydraulic Z-bar linkage." },
  { id: "toyota", title: "Toyota 8FG25 Forklift", url: "toyota.glb", thumb: "production/toyota.png", badge: "WHS 3D Lab · Blender", desc: "Measured 2.5 t counterbalance forklift." },
  { id: "forklift", title: "Generic Calibration Forklift", url: "reference.glb", thumb: "production/forklift.png", badge: "WHS 3D Lab · Blender", desc: "64-part reference calibration forklift." }
];

const BUILTIN_ROOM_LIBRARY = [
  { id: "aircraft_workshop_01", title: "Aircraft Workshop (Scaffolding & Plant)", url: "baloo-assets/rooms/aircraft_workshop_01.jpg", thumb: "baloo-assets/rooms/aircraft_workshop_01.jpg", badge: "CC0 Public Domain · Poly Haven", desc: "4K equirectangular industrial hangar with scaffold & plant." },
  { id: "auto_service", title: "Auto Service Workshop", url: "baloo-assets/rooms/auto_service.jpg", thumb: "baloo-assets/rooms/auto_service.jpg", badge: "CC0 Public Domain · Poly Haven", desc: "4K equirectangular vehicle service bay." },
  { id: "boiler_room", title: "Industrial Boiler Room", url: "baloo-assets/rooms/boiler_room.jpg", thumb: "baloo-assets/rooms/boiler_room.jpg", badge: "CC0 Public Domain · Poly Haven", desc: "4K equirectangular plant room with pipework & machinery." },
  { id: "carpentry_shop_01", title: "Carpentry Workshop (Panel Saw)", url: "baloo-assets/rooms/carpentry_shop_01.jpg", thumb: "baloo-assets/rooms/carpentry_shop_01.jpg", badge: "CC0 Public Domain · Poly Haven", desc: "4K equirectangular woodworking shop with Wadkin panel saw." }
];

const BUILTIN_ROOM_OBJECT_LIBRARY = [
  { id: "kubota_pinned_3d", title: "Kubota KX080-4 (Pre-Pinned 3D .glb)", url: "baloo-assets/kubota_pinned_3d.baloo.zip", thumb: "kubota.jpg", badge: "Pre-Pinned 3D · 2 Inner Hotspots", desc: "3D excavator with inner boom-weld & undercarriage 3D callouts + 4 weld defect photos." },
  { id: "kubota_turntable", title: "Kubota KX080-4 (10-Angle Photo Turntable)", url: "baloo-assets/kubota_turntable_sample.baloo.zip", thumb: "baloo-assets/02-front-right.png", badge: "Pre-Pinned Turntable · 5× Zoom", desc: "10 studio angles + Top/Bottom views + boom-weld Spot-Check." },
  { id: "burner_raw", title: "Workshop Drum Burner & Flue Wall (3D .glb)", url: "baloo-assets/workshop_burner.glb", thumb: "baloo-assets/workshop_burner_front.png", badge: "WHS 3D Lab · Blender (11 Parts)", desc: "Drum heater, blower housing & flue pipe through brick wall hole — attach & pin hotspots." },
  { id: "compressor_raw", title: "Workshop Air Compressor (55 L · 3D .glb)", url: "baloo-assets/compressor_blender.glb", thumb: "baloo-assets/compressor_blender_front.png", badge: "WHS 3D Lab · Blender (11 Parts)", desc: "Measured 55 L air compressor — attach & click Edit Object Hotspots to pin valves, guards & compliance plate." },
  { id: "cat950_raw", title: "Cat 950 Wheel Loader (Raw 3D .glb)", url: "cat-950.glb", thumb: "cat-950.jpg", badge: "WHS 3D Lab · Blender", desc: "Measured wheel loader 3D model." },
  { id: "toyota_raw", title: "Toyota 8FG25 Forklift (Raw 3D .glb)", url: "toyota.glb", thumb: "production/toyota.png", badge: "WHS 3D Lab · Blender", desc: "Measured counterbalance forklift 3D model." }
];

const SAMPLE_WELD_EVIDENCE = [
  { url: "baloo-assets/weld-01-porosity.jpg", name: "weld-01-porosity.jpg", tag: "defect", caption: "Surface porosity clusters", explanation: "Trapped gas pockets reduce effective weld throat thickness." },
  { url: "baloo-assets/weld-02-crack.jpg", name: "weld-02-crack.jpg", tag: "defect", caption: "Longitudinal toe crack", explanation: "Immediate tag-out defect — fatigue failure risk under load." },
  { url: "baloo-assets/weld-03-undercut.jpg", name: "weld-03-undercut.jpg", tag: "defect", caption: "Severe weld undercut", explanation: "Groove melted into parent plate creates a sharp stress riser." },
  { url: "baloo-assets/weld-04-spatter.jpg", name: "weld-04-spatter.jpg", tag: "defect", caption: "Excessive weld spatter", explanation: "Indicates poor heat/shielding control and incomplete fusion." }
];

async function handleSampleWelds() {
  const sel = project.pins.find(p => p.id === selectedPinId);
  if (!sel) return;
  showToast("Loading 4 sample macro weld photos…");
  try {
    for (const item of SAMPLE_WELD_EVIDENCE) {
      const res = await fetch(item.url);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const bytes = await res.arrayBuffer();
      const f = new File([bytes], item.name, { type: "image/jpeg" });
      const assetId = await addFileAsset(f);
      sel.evidence.push({
        id: nextId("ev"),
        assetId,
        tag: item.tag,
        caption: item.caption,
        explanation: item.explanation
      });
    }
    renderSidebar();
    showToast(`Added 4 sample weld defect photos to Pin ${sel.number}.`);
  } catch {
    showToast("Built-in sample photos require the hosted site — use '+ Add Photos' when offline.");
  }
}

let libSelectedRooms = new Set();

function openLibraryModal(kind) {
  const isGlb = kind === "glb";
  const isRoomObj = kind === "room-object";
  $("libModalTitle").textContent = isGlb
    ? "Import 3D .glb Model"
    : (isRoomObj ? "Attach Reusable Object to 360° Room Hotspot" : "Import 360° Room Panorama Photo(s)");
  $("libModalSub").textContent = isGlb
    ? "Pick one of our WHS 3D Lab Blender models to test immediately, or upload your own .glb"
    : (isRoomObj
        ? "Pick a pre-pinned WHS 3D model / Photo Turntable (with its own inner hotspots!), or upload your own .baloo.zip / .glb"
        : "Select one or more Creative Commons (CC0) industrial rooms to import at once, or upload your own 360° photos");

  const body = $("libModalBody");
  if (isRoomObj) {
    body.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
        <span style="font-size:12.5px;color:var(--muted);">Pre-pinned reusable WHS objects (1-click attach)</span>
        <button id="libUploadOwnRoomObj" class="btn primary" type="button">Upload .baloo.zip / .glb from Computer…</button>
      </div>
      <div class="gallery-grid">
        ${BUILTIN_ROOM_OBJECT_LIBRARY.map(item => `
          <div class="ev-card selectable" data-lib-room-obj="${item.id}">
            <img src="${item.thumb}" alt="${escapeAttr(item.title)}" onerror="this.style.display='none'">
            <div class="ev-card-body">
              <span class="tag compliant">${escapeHtml(item.badge)}</span>
              <strong style="display:block;margin-bottom:2px;">${escapeHtml(item.title)}</strong>
              <span style="color:var(--muted);">${escapeHtml(item.desc)}</span>
            </div>
          </div>
        `).join("")}
      </div>`;
    $("libUploadOwnRoomObj").addEventListener("click", () => {
      $("libModalBackdrop").classList.remove("open");
      $("pickRoomGlb").click();
    });
    body.querySelectorAll("[data-lib-room-obj]").forEach(card => {
      card.addEventListener("click", async () => {
        const item = BUILTIN_ROOM_OBJECT_LIBRARY.find(x => x.id === card.getAttribute("data-lib-room-obj"));
        if (!item) return;
        $("libModalBackdrop").classList.remove("open");
        showToast(`Attaching ${item.title}…`);
        try {
          const res = await fetch(item.url);
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const bytes = await res.arrayBuffer();
          const fname = item.url.split("/").pop();
          const mime = fname.endsWith(".glb") ? "model/gltf-binary" : "application/zip";
          await handleRoomObjectGlb(new File([bytes], fname, { type: mime }));
        } catch {
          showToast("Built-in online objects require the hosted site — use 'Upload from Computer' when offline.");
        }
      });
    });
  } else if (isGlb) {
    body.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
        <span style="font-size:12.5px;color:var(--muted);">Built-in WHS 3D Lab Blender models (1-click load)</span>
        <button id="libUploadOwn" class="btn primary" type="button">Upload .glb from Computer…</button>
      </div>
      <div class="gallery-grid">
        ${BUILTIN_GLB_LIBRARY.map(item => `
          <div class="ev-card selectable" data-lib-glb="${item.id}">
            <img src="${item.thumb}" alt="${escapeAttr(item.title)}" onerror="this.style.display='none'">
            <div class="ev-card-body">
              <span class="tag info">${escapeHtml(item.badge)}</span>
              <strong style="display:block;margin-bottom:2px;">${escapeHtml(item.title)}</strong>
              <span style="color:var(--muted);">${escapeHtml(item.desc)}</span>
            </div>
          </div>
        `).join("")}
      </div>`;
    $("libUploadOwn").addEventListener("click", () => {
      $("libModalBackdrop").classList.remove("open");
      $("pickGlb").click();
    });
    body.querySelectorAll("[data-lib-glb]").forEach(card => {
      card.addEventListener("click", async () => {
        const item = BUILTIN_GLB_LIBRARY.find(x => x.id === card.getAttribute("data-lib-glb"));
        if (!item) return;
        $("libModalBackdrop").classList.remove("open");
        showToast(`Loading ${item.title}…`);
        try {
          const res = await fetch(item.url);
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const bytes = await res.arrayBuffer();
          const file = new File([bytes], item.url.split("/").pop(), { type: "model/gltf-binary" });
          await handleGlbFile(file);
        } catch {
          showToast("Built-in online models require the hosted site — use 'Upload .glb from Computer' when offline.");
        }
      });
    });
  } else {
    libSelectedRooms = new Set([BUILTIN_ROOM_LIBRARY[0].id]);
    renderRoomLibraryBody();
  }
  $("libModalBackdrop").classList.add("open");
}

function renderRoomLibraryBody() {
  const body = $("libModalBody");
  body.innerHTML = `
    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
      <span style="font-size:12.5px;color:var(--muted);">Click cards to select one or multiple CC0 rooms:</span>
      <div style="display:flex;gap:7px;flex-wrap:wrap;">
        <button id="libSelectAllRooms" class="btn" type="button">Select All 4</button>
        <button id="libUploadOwnRoom" class="btn" type="button">Upload 360° Photo(s) from Computer…</button>
      </div>
    </div>
    <div class="gallery-grid">
      ${BUILTIN_ROOM_LIBRARY.map(item => {
        const picked = libSelectedRooms.has(item.id);
        return `
          <div class="ev-card selectable ${picked ? "picked" : ""}" data-lib-room="${item.id}">
            <img src="${item.thumb}" alt="${escapeAttr(item.title)}" onerror="this.style.display='none'">
            <div class="ev-card-body">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;">
                <span class="tag compliant">${escapeHtml(item.badge)}</span>
                <strong style="font-size:12px;color:${picked ? "var(--accent)" : "var(--muted)"};">${picked ? "✓ Selected" : "Select"}</strong>
              </div>
              <strong style="display:block;margin-bottom:2px;">${escapeHtml(item.title)}</strong>
              <span style="color:var(--muted);">${escapeHtml(item.desc)}</span>
            </div>
          </div>`;
      }).join("")}
    </div>
    <div style="margin-top:14px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">
      <small style="color:var(--muted);">All 360° sample rooms are CC0 Public Domain from Poly Haven.</small>
      <button id="libImportRooms" class="btn primary" type="button" ${libSelectedRooms.size === 0 ? "disabled" : ""}>Import Selected Room(s) (${libSelectedRooms.size})</button>
    </div>`;

  body.querySelectorAll("[data-lib-room]").forEach(card => {
    card.addEventListener("click", () => {
      const id = card.getAttribute("data-lib-room");
      libSelectedRooms.has(id) ? libSelectedRooms.delete(id) : libSelectedRooms.add(id);
      renderRoomLibraryBody();
    });
  });
  $("libSelectAllRooms").addEventListener("click", () => {
    BUILTIN_ROOM_LIBRARY.forEach(x => libSelectedRooms.add(x.id));
    renderRoomLibraryBody();
  });
  $("libUploadOwnRoom").addEventListener("click", () => {
    $("libModalBackdrop").classList.remove("open");
    $("pickRoom").click();
  });
  $("libImportRooms").addEventListener("click", async () => {
    const items = BUILTIN_ROOM_LIBRARY.filter(x => libSelectedRooms.has(x.id));
    if (!items.length) return;
    $("libModalBackdrop").classList.remove("open");
    showToast(`Downloading ${items.length} CC0 360° room(s)…`);
    try {
      const files = [];
      for (const item of items) {
        const res = await fetch(item.url);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const bytes = await res.arrayBuffer();
        files.push(new File([bytes], `${item.id}.jpg`, { type: "image/jpeg" }));
      }
      await handleRoomPhotos(files);
    } catch {
      showToast("Built-in online rooms require the hosted site — use 'Upload 360° Photo(s) from Computer' when offline.");
    }
  });
}

function escapeHtml(s) {
  return String(s || "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[ch]));
}
function escapeAttr(s) { return escapeHtml(s); }

// --- Boot Studio UI ---
function bootStudio() {
  $("btnModeAuthor").addEventListener("click", () => {
    mode = "author";
    $("btnModeAuthor").classList.add("active");
    $("btnModeViewer").classList.remove("active");
    renderSidebar();
    viewer?.render();
  });

  $("btnModeViewer").addEventListener("click", () => {
    mode = "viewer";
    setPlacingMode(null);
    $("btnModeViewer").classList.add("active");
    $("btnModeAuthor").classList.remove("active");
    pushScormLog(`LMSInitialize("")`);
    pushScormLog(`LMSSetValue("cmi.core.lesson_status", "incomplete")`);
    pushScormLog(`LMSCommit("")`);
    renderSidebar();
    viewer?.render();
  });

  $("btnSimFinish")?.addEventListener("click", () => {
    pushScormLog(`LMSSetValue("cmi.core.exit", "")`);
    pushScormLog(`LMSCommit("")`);
    pushScormLog(`LMSFinish("")`);
    showToast("Simulated LMSFinish() logged.");
  });

  $("btnPlacePin").addEventListener("click", () => setPlacingMode(placingMode === "new" ? null : "new"));
  $("btnAlsoHere").addEventListener("click", () => setPlacingMode(placingMode === "also" ? null : "also"));
  $("btnReopenTop").addEventListener("click", () => $("pickReopen").click());
  $("btnDismissNotice").addEventListener("click", () => showDeliveryBanner(false));

  // Source pickers
  $("btnPickRing").addEventListener("click", () => $("pickRing").click());
  $("btnPickTop").addEventListener("click", () => $("pickTop").click());
  $("btnPickBottom").addEventListener("click", () => $("pickBottom").click());
  $("btnPickGlb").addEventListener("click", () => openLibraryModal("glb"));
  $("btnPickRoom").addEventListener("click", () => openLibraryModal("room"));
  $("btnCloseLibModal").addEventListener("click", () => $("libModalBackdrop").classList.remove("open"));
  $("libModalBackdrop").addEventListener("click", ev => { if (ev.target === $("libModalBackdrop")) $("libModalBackdrop").classList.remove("open"); });
  $("btnAttachRoomGlb").addEventListener("click", () => openLibraryModal("room-object"));
  $("btnEditRoomObj").addEventListener("click", () => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) enterNestedObjectEditor(sel);
  });
  $("btnExportRoomObj").addEventListener("click", async () => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    const sub = ensurePinEmbeddedProject(sel);
    if (!sub) { showToast("No attached object to save."); return; }
    showToast(`Saving reusable "${sub.meta?.title || "object"}" .baloo.zip…`);
    const pkg = await exportPackage("baloo-project", sub, assetStore, "original");
    triggerDownload(pkg);
    showToast(`Saved reusable ${pkg.filename} (${formatBytes(pkg.bytes.length)})`);
  });
  $("btnBackToParent").addEventListener("click", () => exitNestedObjectEditor());
  $("btnSaveReusableObj").addEventListener("click", () => runExport("baloo-project"));
  $("btnSampleWelds").addEventListener("click", () => handleSampleWelds());
  $("btnGuidedTour").addEventListener("click", () => tutorial?.start(true));
  $("btnAddEvidence").addEventListener("click", () => $("pickEvidence").click());

  $("pickRing").addEventListener("change", ev => { handleRingPhotos(ev.target.files); ev.target.value = ""; });
  $("pickTop").addEventListener("change", ev => { handleSlotPhoto("top", ev.target.files[0]); ev.target.value = ""; });
  $("pickBottom").addEventListener("change", ev => { handleSlotPhoto("bottom", ev.target.files[0]); ev.target.value = ""; });
  $("pickGlb").addEventListener("change", ev => { handleGlbFile(ev.target.files[0]); ev.target.value = ""; });
  $("pickRoom").addEventListener("change", ev => { handleRoomPhotos(ev.target.files); ev.target.value = ""; });
  $("pickRoomGlb").addEventListener("change", ev => { handleRoomObjectGlb(ev.target.files[0]); ev.target.value = ""; });
  $("pickEvidence").addEventListener("change", ev => { handleEvidencePhotos(ev.target.files); ev.target.value = ""; });
  $("pickReopen").addEventListener("change", ev => { if (ev.target.files[0]) handleReopenFile(ev.target.files[0]); ev.target.value = ""; });

  $("edRoomAction").addEventListener("change", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (!sel) return;
    sel.roomAction = ev.target.value;
    if (sel.roomAction === "navigate" && !sel.targetNodeId) {
      sel.targetNodeId = project.object.roomNodes?.[0]?.id || null;
    }
    viewer?.render();
    renderSidebar();
  });
  $("edTargetNode").addEventListener("change", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) sel.targetNodeId = ev.target.value;
  });

  // Pin editor bindings
  $("edTitle").addEventListener("input", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) { sel.title = ev.target.value; viewer?.render(); renderSidebar(); }
  });
  $("edNotes").addEventListener("input", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) sel.notes = ev.target.value;
  });
  $("edSpotToggle").addEventListener("change", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) { sel.spotCheck.enabled = ev.target.checked; renderSidebar(); }
  });
  $("edSpotMode").addEventListener("change", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) { sel.spotCheck.selectionMode = ev.target.value; renderSidebar(); }
  });
  $("edSpotShuffle").addEventListener("change", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) sel.spotCheck.shuffle = ev.target.checked;
  });
  $("edSpotPrompt").addEventListener("input", ev => {
    const sel = project.pins.find(p => p.id === selectedPinId);
    if (sel) sel.spotCheck.prompt = ev.target.value;
  });
  $("btnPreviewModal").addEventListener("click", () => { if (selectedPinId) viewer?.openPinModal(selectedPinId); });
  $("btnDeletePin").addEventListener("click", () => {
    if (!selectedPinId) return;
    project.pins = project.pins.filter(p => p.id !== selectedPinId);
    project.pins.forEach((p, i) => { p.number = i + 1; });
    selectedPinId = project.pins[0]?.id || null;
    viewer?.render();
    renderSidebar();
    showToast("Pin deleted.");
  });

  // Metadata bindings
  $("metaTitle").addEventListener("input", ev => { project.meta.title = ev.target.value; viewer?.render(); });
  $("metaSubtitle").addEventListener("input", ev => { project.meta.subtitle = ev.target.value; });
  $("metaOrg").addEventListener("input", ev => { project.meta.organisation = ev.target.value; viewer?.render(); });
  $("metaDisclaimer").addEventListener("input", ev => { project.meta.disclaimer = ev.target.value; });
  $("presetSelect").addEventListener("change", ev => {
    const p = PRESETS[ev.target.value] || PRESETS["high-detail"];
    project.compression = { preset: p.id, maxEdgePx: p.maxEdgePx, jpegQuality: p.jpegQuality };
    updateSizeEstimate();
  });

  // Export buttons
  document.querySelectorAll("[data-export]").forEach(btn => {
    btn.addEventListener("click", () => runExport(btn.getAttribute("data-export")));
  });

  // Global drag-and-drop (photos, .glb, or any reopenable export)
  window.addEventListener("dragover", ev => ev.preventDefault());
  window.addEventListener("drop", async ev => {
    ev.preventDefault();
    const files = [...(ev.dataTransfer?.files || [])];
    if (!files.length) return;
    if (files.length === 1 && /\.(zip|ggpkg|html?)$/i.test(files[0].name)) {
      await handleReopenFile(files[0]);
    } else if (files.length === 1 && /\.glb$/i.test(files[0].name)) {
      await handleGlbFile(files[0]);
    } else {
      await handleRingPhotos(files);
    }
  });

  // Expose lightweight QA hook for automated verification
  window.__BALOO_QA__ = {
    getProject: () => project,
    getEditDepth: () => editStack.length,
    exportBytes: async (fmt, preset) => {
      const pkg = await exportPackage(fmt, project, assetStore, preset || $("presetSelect").value);
      return { filename: pkg.filename, mime: pkg.mime, bytes: Array.from(pkg.bytes) };
    },
    reopenBytes: async (filename, byteArr) => {
      const f = new File([new Uint8Array(byteArr)], filename);
      await handleReopenFile(f);
      return { title: project.meta.title, mode: project.object.mode, pins: project.pins.length, exportedFrom: project.exportedFrom };
    }
  };

  remountStage();
  renderSidebar();
  tutorial = createTutorial({
    get project() { return project; },
    getMode: () => mode,
    getSelectedPin: () => project.pins.find(p => p.id === selectedPinId) || null
  });
  tutorial.maybeAutoStart();
}

bootStudio();
