// Deterministic Canvas image compression, 640x480 GGPKG preview generator, and binary helpers.

export const PRESETS = {
  "lms-compact": { id: "lms-compact", label: "LMS Compact (1920 px · JPEG 82%)", maxEdgePx: 1920, jpegQuality: 0.82 },
  "high-detail": { id: "high-detail", label: "High-Detail Inspection (2560 px · JPEG 88%)", maxEdgePx: 2560, jpegQuality: 0.88 },
  "original": { id: "original", label: "Original (Uncompressed)", maxEdgePx: 0, jpegQuality: 1.0 }
};

export function uint8ToBase64(bytes) {
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

export function base64ToUint8(b64) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

export function formatBytes(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MB`;
}

export function loadImageFromBlob(blob) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(blob);
    const img = new Image();
    img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
    img.onerror = err => { URL.revokeObjectURL(url); reject(err); };
    img.src = url;
  });
}

export async function getImageDimensions(bytes, mime) {
  const img = await loadImageFromBlob(new Blob([bytes], { type: mime }));
  return { width: img.naturalWidth, height: img.naturalHeight };
}

/**
 * Deterministic Canvas resize & JPEG re-encode for delivery exports.
 * Non-image assets (.glb) or "original" preset pass through untouched.
 */
export async function compressAssetForDelivery(bytes, mime, presetId) {
  const preset = PRESETS[presetId] || PRESETS["high-detail"];
  if (!mime.startsWith("image/") || preset.maxEdgePx === 0) {
    return { bytes, mime, ext: extFromMime(mime) };
  }
  const img = await loadImageFromBlob(new Blob([bytes], { type: mime }));
  let w = img.naturalWidth;
  let h = img.naturalHeight;
  const longest = Math.max(w, h);
  if (longest > preset.maxEdgePx) {
    const scale = preset.maxEdgePx / longest;
    w = Math.max(1, Math.round(w * scale));
    h = Math.max(1, Math.round(h * scale));
  }
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, w, h);
  ctx.drawImage(img, 0, 0, w, h);

  const outBlob = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", preset.jpegQuality));
  const outBytes = new Uint8Array(await outBlob.arrayBuffer());
  return { bytes: outBytes, mime: "image/jpeg", ext: "jpg", width: w, height: h };
}

/**
 * Generate a 640x480 JPEG preview poster for Garden Gnome .ggpkg archives.
 */
export async function generatePreviewJpeg(bytes, mime, fallbackTitle = "Baloo Build") {
  const canvas = document.createElement("canvas");
  canvas.width = 640;
  canvas.height = 480;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#0f1722";
  ctx.fillRect(0, 0, 640, 480);

  if (bytes && mime && mime.startsWith("image/")) {
    try {
      const img = await loadImageFromBlob(new Blob([bytes], { type: mime }));
      const scale = Math.min(640 / img.naturalWidth, 480 / img.naturalHeight);
      const dw = img.naturalWidth * scale;
      const dh = img.naturalHeight * scale;
      ctx.drawImage(img, (640 - dw) / 2, (480 - dh) / 2, dw, dh);
    } catch {
      drawFallbackTitle(ctx, fallbackTitle);
    }
  } else {
    drawFallbackTitle(ctx, fallbackTitle);
  }
  const blob = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", 0.85));
  return new Uint8Array(await blob.arrayBuffer());
}

function drawFallbackTitle(ctx, title) {
  ctx.fillStyle = "#38bdf8";
  ctx.font = "bold 26px Segoe UI, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(title.slice(0, 40), 320, 235);
  ctx.fillStyle = "#93a7be";
  ctx.font = "16px Segoe UI, sans-serif";
  ctx.fillText("Baloo Build Interactive Inspection", 320, 268);
}

export function extFromMime(mime) {
  if (mime === "image/jpeg") return "jpg";
  if (mime === "image/png") return "png";
  if (mime === "image/webp") return "webp";
  if (mime === "model/gltf-binary") return "glb";
  return "bin";
}

export function mimeFromName(name) {
  const lower = (name || "").toLowerCase();
  if (lower.endsWith(".jpg") || lower.endsWith(".jpeg")) return "image/jpeg";
  if (lower.endsWith(".png")) return "image/png";
  if (lower.endsWith(".webp")) return "image/webp";
  if (lower.endsWith(".glb")) return "model/gltf-binary";
  return "application/octet-stream";
}

export function estimateDeliveryBytes(assetMap, presetId) {
  const ratio = presetId === "lms-compact" ? 0.24 : (presetId === "high-detail" ? 0.42 : 1.0);
  let total = 35 * 1024; // base viewer html/css/js overhead
  for (const [, item] of assetMap) {
    if (item.mime.startsWith("image/")) {
      total += Math.round(item.bytes.length * ratio);
    } else {
      total += item.bytes.length;
    }
  }
  return total;
}
