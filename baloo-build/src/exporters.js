// All 5 real export formats (SCORM 1.2 .zip, xAPI .zip, Standalone Static .html, Garden Gnome .ggpkg, Portable .baloo.zip)
// + Universal Drag-to-Reopen parser for all 5 formats.
import { createZip, readZip } from "./zip.js";
import {
  PRESETS,
  compressAssetForDelivery,
  extFromMime,
  generatePreviewJpeg,
  uint8ToBase64,
  base64ToUint8
} from "./media.js";

function xmlEscape(s) {
  return String(s || "").replace(/[&<>"']/g, ch => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&apos;"
  }[ch]));
}

function safeStem(title) {
  return (String(title || "baloo_inspection").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "baloo_inspection").slice(0, 48);
}

function getEmbeddedViewerAssets(needs3d) {
  const css = document.getElementById("baloo-viewer-css")?.textContent || "";
  const jsId = needs3d ? "baloo-viewer-3d-js" : "baloo-viewer-turntable-js";
  const js = document.getElementById(jsId)?.textContent || "";
  return { css, js };
}

function escapeScriptJson(obj) {
  return JSON.stringify(obj).replace(/</g, "\\u003c");
}

function buildViewerHtml({ project, courseMode, inlineAssetsObj = null, needs3d = false }) {
  const { css, js } = getEmbeddedViewerAssets(needs3d);
  const title = xmlEscape(project.meta.title || "Baloo Build Inspection");
  const projectBlock = `<script type="application/json" id="baloo-project">${escapeScriptJson(project)}</script>`;
  const assetsBlock = inlineAssetsObj
    ? `\n<script type="application/json" id="baloo-assets">${escapeScriptJson(inlineAssetsObj)}</script>`
    : "";

  return `<!doctype html>
<html lang="en-AU" data-course="${courseMode}" data-portable="true">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title}</title>
<style>${css}</style>
</head>
<body>
<div class="workspace">
  <section class="stage-col" id="viewer-stage"></section>
  <aside class="sidebar">
    <div class="side-section">
      <h2>Inspection Callouts</h2>
      <div class="pin-list" id="viewer-pins"></div>
    </div>
    <div class="side-section">
      <h2>Progress</h2>
      <div class="scorm-box">
        <div class="scorm-row"><span>Pins viewed</span><strong id="scorm-pins">0 / 0</strong></div>
        <div class="scorm-row"><span>Spot-Checks</span><strong id="scorm-checks">0 / 0</strong></div>
        <div class="scorm-row"><span>Status</span><span id="scorm-status" class="status-pill inc">incomplete</span></div>
      </div>
    </div>
  </aside>
</div>
<footer class="disclaimer-foot" id="viewer-disclaimer"></footer>
${projectBlock}${assetsBlock}
<script>${js}</script>
</body>
</html>`;
}

function buildScormManifest(project, fileList) {
  const id = "BALOO-" + safeStem(project.meta.title).toUpperCase();
  const title = xmlEscape(project.meta.title || "Baloo Build Inspection");
  const filesXml = fileList.map(f => `      <file href="${xmlEscape(f)}"/>`).join("\n");
  return `<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="${id}" version="1.0"
          xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
          xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
          xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
          xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd
                              http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">
  <metadata>
    <schema>ADL SCORM</schema>
    <schemaversion>1.2</schemaversion>
  </metadata>
  <organizations default="ORG">
    <organization identifier="ORG">
      <title>${title}</title>
      <item identifier="ITEM_1" identifierref="RES_1">
        <title>${title}</title>
      </item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="RES_1" type="webcontent" adlcp:scormtype="sco" href="index.html">
${filesXml}
    </resource>
  </resources>
</manifest>
`;
}

function buildTinCanXml(project) {
  const stem = safeStem(project.meta.title);
  const title = xmlEscape(project.meta.title || "Baloo Build Inspection");
  const desc = xmlEscape(project.meta.subtitle || project.meta.instructions || "Interactive inspection activity.");
  return `<?xml version="1.0" encoding="utf-8"?>
<tincan xmlns="http://projecttincan.com/tincan.xsd">
  <activities>
    <activity id="https://douglassutherland.com/whs/baloo-build/${stem}"
              type="http://adlnet.gov/expapi/activities/course">
      <name>${title}</name>
      <description lang="en-AU">${desc}</description>
      <launch lang="en-AU">index.html</launch>
    </activity>
  </activities>
</tincan>
`;
}

function buildGgInfoJson(project) {
  return JSON.stringify({
    version: 1,
    type: project?.object?.mode === "room360" ? "panorama" : "object",
    external: { js: [], css: [] },
    creationdate: new Date().toISOString(),
    preview: { img: "preview.jpg", width: 640, height: 480 }
  }, null, 2);
}

/**
 * Prepare exportable project JSON + asset binary map (applying Canvas compression for delivery exports).
 */
async function prepareExportPayload(project, assetStore, { isDelivery, presetId }) {
  const cloned = JSON.parse(JSON.stringify(project));
  cloned.exportedFrom = isDelivery ? "delivery" : "project";
  const preset = PRESETS[presetId] || PRESETS["high-detail"];
  cloned.compression = { preset: preset.id, maxEdgePx: preset.maxEdgePx, jpegQuality: preset.jpegQuality };

  const outAssets = new Map();
  const usedIds = collectUsedAssetIds(cloned);
  cloned.assets = {};

  for (const id of usedIds) {
    const src = assetStore.get(id);
    if (!src) continue;
    let finalBytes = src.bytes;
    let finalMime = src.mime;
    let ext = extFromMime(src.mime);
    let width = src.width || null;
    let height = src.height || null;

    if (isDelivery) {
      const comp = await compressAssetForDelivery(src.bytes, src.mime, preset.id);
      finalBytes = comp.bytes;
      finalMime = comp.mime;
      ext = comp.ext;
      if (comp.width) width = comp.width;
      if (comp.height) height = comp.height;
    }

    const path = `assets/${id}.${ext}`;
    cloned.assets[id] = {
      path,
      mime: finalMime,
      originalName: src.originalName || `${id}.${ext}`,
      ...(width ? { width, height } : {})
    };
    outAssets.set(id, { path, mime: finalMime, bytes: finalBytes });
  }

  return { exportProject: cloned, outAssets };
}

function collectUsedAssetIds(project, ids = new Set()) {
  if (!project || !project.object) return [...ids];
  if (project.object.glbAssetId) ids.add(project.object.glbAssetId);
  (project.object.ringFrames || []).forEach(f => ids.add(f.assetId));
  (project.object.roomNodes || []).forEach(n => ids.add(n.assetId));
  if (project.object.topFrame?.assetId) ids.add(project.object.topFrame.assetId);
  if (project.object.bottomFrame?.assetId) ids.add(project.object.bottomFrame.assetId);
  (project.pins || []).forEach(p => {
    if (p.embeddedGlbAssetId) ids.add(p.embeddedGlbAssetId);
    if (p.embeddedProject) collectUsedAssetIds(p.embeddedProject, ids);
    (p.evidence || []).forEach(e => ids.add(e.assetId));
  });
  return [...ids];
}

export async function exportPackage(format, project, assetStore, presetId) {
  const stem = safeStem(project.meta.title);
  const needs3d = project.object.mode === "glb" || project.object.mode === "room360";

  if (format === "baloo-project") {
    const { exportProject, outAssets } = await prepareExportPayload(project, assetStore, { isDelivery: false, presetId: "original" });
    const entries = [{ name: "baloo/project.json", data: JSON.stringify(exportProject, null, 2) }];
    for (const [, a] of outAssets) entries.push({ name: a.path, data: a.bytes });
    const zipBytes = await createZip(entries);
    return { filename: `${stem}.baloo.zip`, bytes: zipBytes, mime: "application/zip" };
  }

  const { exportProject, outAssets } = await prepareExportPayload(project, assetStore, { isDelivery: true, presetId });

  if (format === "static-html") {
    const inlineAssetsObj = {};
    for (const [id, a] of outAssets) {
      inlineAssetsObj[id] = { mime: a.mime, base64: uint8ToBase64(a.bytes) };
    }
    const html = buildViewerHtml({ project: exportProject, courseMode: "standalone", inlineAssetsObj, needs3d });
    return { filename: `${stem}.html`, bytes: new TextEncoder().encode(html), mime: "text/html;charset=utf-8" };
  }

  if (format === "scorm-1.2") {
    const html = buildViewerHtml({ project: exportProject, courseMode: "scorm", inlineAssetsObj: null, needs3d });
    const entries = [
      { name: "index.html", data: html },
      { name: "baloo/project.json", data: JSON.stringify(exportProject, null, 2) }
    ];
    for (const [, a] of outAssets) entries.push({ name: a.path, data: a.bytes });
    const manifest = buildScormManifest(exportProject, entries.map(e => e.name));
    entries.unshift({ name: "imsmanifest.xml", data: manifest });
    const zipBytes = await createZip(entries);
    return { filename: `${stem}_scorm12.zip`, bytes: zipBytes, mime: "application/zip" };
  }

  if (format === "xapi") {
    const html = buildViewerHtml({ project: exportProject, courseMode: "xapi", inlineAssetsObj: null, needs3d });
    const entries = [
      { name: "tincan.xml", data: buildTinCanXml(exportProject) },
      { name: "index.html", data: html },
      { name: "baloo/project.json", data: JSON.stringify(exportProject, null, 2) }
    ];
    for (const [, a] of outAssets) entries.push({ name: a.path, data: a.bytes });
    const zipBytes = await createZip(entries);
    return { filename: `${stem}_xapi.zip`, bytes: zipBytes, mime: "application/zip" };
  }

  if (format === "ggpkg") {
    const html = buildViewerHtml({ project: exportProject, courseMode: "ggpkg", inlineAssetsObj: null, needs3d });
    const firstFrameId = exportProject.object.ringFrames?.[0]?.assetId || exportProject.object.roomNodes?.[0]?.assetId || null;
    const firstAsset = firstFrameId ? outAssets.get(firstFrameId) : null;
    const previewBytes = await generatePreviewJpeg(firstAsset?.bytes, firstAsset?.mime, exportProject.meta.title);
    const entries = [
      { name: "index.html", data: html },
      { name: "gginfo.json", data: buildGgInfoJson(exportProject) },
      { name: "preview.jpg", data: previewBytes, store: true },
      { name: "baloo/project.json", data: JSON.stringify(exportProject, null, 2) }
    ];
    for (const [, a] of outAssets) entries.push({ name: a.path, data: a.bytes });
    const zipBytes = await createZip(entries);
    return { filename: `${stem}.ggpkg`, bytes: zipBytes, mime: "application/octet-stream" };
  }

  throw new Error(`Unknown export format: ${format}`);
}

/**
 * Universal Drag-to-Reopen: parses any of the 5 formats (.baloo.zip, SCORM .zip, xAPI .zip, .ggpkg, Static .html)
 * and returns { project, assets: Map<assetId, { bytes, mime, originalName }> }.
 */
export async function importReopenableFile(file) {
  const lower = file.name.toLowerCase();
  if (lower.endsWith(".html") || lower.endsWith(".htm")) {
    const text = await file.text();
    const doc = new DOMParser().parseFromString(text, "text/html");
    const pEl = doc.getElementById("baloo-project");
    const aEl = doc.getElementById("baloo-assets");
    if (!pEl) throw new Error("This HTML file does not contain an embedded Baloo Build project.");
    const project = JSON.parse(pEl.textContent);
    const inlineAssets = aEl ? JSON.parse(aEl.textContent) : {};
    const assets = new Map();
    for (const [id, meta] of Object.entries(project.assets || {})) {
      const blobEntry = inlineAssets[id];
      if (!blobEntry) continue;
      assets.set(id, {
        bytes: base64ToUint8(blobEntry.base64),
        mime: blobEntry.mime || meta.mime,
        originalName: meta.originalName || `${id}.bin`,
        width: meta.width,
        height: meta.height
      });
    }
    return { project, assets };
  }

  // ZIP-based formats (.baloo.zip, SCORM .zip, xAPI .zip, .ggpkg)
  const buf = await file.arrayBuffer();
  const entries = await readZip(buf);
  const projectBytes = entries.get("baloo/project.json") || entries.get("project.json");
  if (!projectBytes) throw new Error("ZIP archive does not contain baloo/project.json.");
  const project = JSON.parse(new TextDecoder("utf-8").decode(projectBytes));
  const assets = new Map();
  for (const [id, meta] of Object.entries(project.assets || {})) {
    const raw = entries.get(meta.path);
    if (!raw) continue;
    assets.set(id, {
      bytes: raw,
      mime: meta.mime,
      originalName: meta.originalName || meta.path.split("/").pop(),
      width: meta.width,
      height: meta.height
    });
  }
  return { project, assets };
}

export function triggerDownload({ filename, bytes, mime }) {
  const blob = new Blob([bytes], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}
