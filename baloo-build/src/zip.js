// Zero-dependency pure-JS ZIP writer (hybrid STORE + DEFLATE via CompressionStream)
// and Central-Directory ZIP reader for Edge/Chrome (v103+).

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    t[i] = c >>> 0;
  }
  return t;
})();

export function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

const enc = new TextEncoder();
const dec = new TextDecoder("utf-8");

async function streamTransform(bytes, stream) {
  const w = stream.writable.getWriter();
  w.write(bytes);
  w.close();
  const chunks = [];
  const r = stream.readable.getReader();
  let total = 0;
  while (true) {
    const { done, value } = await r.read();
    if (done) break;
    chunks.push(value);
    total += value.length;
  }
  const out = new Uint8Array(total);
  let off = 0;
  for (const ch of chunks) {
    out.set(ch, off);
    off += ch.length;
  }
  return out;
}

const ALREADY_COMPRESSED_RE = /\.(jpe?g|png|webp|gif|mp4|webm|mp3|ogg|zip|ggpkg)$/i;

function dosTimeDate(date = new Date()) {
  const time = ((date.getHours() & 0x1f) << 11) | ((date.getMinutes() & 0x3f) << 5) | ((date.getSeconds() >> 1) & 0x1f);
  const dosDate = (((Math.max(1980, date.getFullYear()) - 1980) & 0x7f) << 9) | (((date.getMonth() + 1) & 0x0f) << 5) | (date.getDate() & 0x1f);
  return { time, dosDate };
}

/**
 * Create a ZIP archive Uint8Array from entries: [{ name: string, data: Uint8Array | string, store?: boolean }]
 */
export async function createZip(entries) {
  const { time, dosDate } = dosTimeDate();
  const localParts = [];
  const centralParts = [];
  let offset = 0;
  const canDeflate = typeof CompressionStream === "function";

  for (const entry of entries) {
    const nameBytes = enc.encode(entry.name.replace(/^\/+/, ""));
    const raw = typeof entry.data === "string" ? enc.encode(entry.data) : (entry.data instanceof Uint8Array ? entry.data : new Uint8Array(entry.data));
    const crc = crc32(raw);

    let method = 0;
    let payload = raw;
    const shouldCompress = canDeflate && !entry.store && raw.length > 64 && !ALREADY_COMPRESSED_RE.test(entry.name);
    if (shouldCompress) {
      try {
        const deflated = await streamTransform(raw, new CompressionStream("deflate-raw"));
        if (deflated.length < raw.length) {
          method = 8;
          payload = deflated;
        }
      } catch {
        method = 0;
        payload = raw;
      }
    }

    // Local File Header (30 bytes + name)
    const lfh = new Uint8Array(30 + nameBytes.length);
    const lv = new DataView(lfh.buffer);
    lv.setUint32(0, 0x04034b50, true);
    lv.setUint16(4, 20, true);          // version needed: 2.0
    lv.setUint16(6, 0x0800, true);      // UTF-8 filename flag
    lv.setUint16(8, method, true);
    lv.setUint16(10, time, true);
    lv.setUint16(12, dosDate, true);
    lv.setUint32(14, crc, true);
    lv.setUint32(18, payload.length, true);
    lv.setUint32(22, raw.length, true);
    lv.setUint16(26, nameBytes.length, true);
    lv.setUint16(28, 0, true);
    lfh.set(nameBytes, 30);

    // Central Directory Header (46 bytes + name)
    const cdh = new Uint8Array(46 + nameBytes.length);
    const cv = new DataView(cdh.buffer);
    cv.setUint32(0, 0x02014b50, true);
    cv.setUint16(4, 20, true);          // version made by
    cv.setUint16(6, 20, true);          // version needed
    cv.setUint16(8, 0x0800, true);      // UTF-8 flag
    cv.setUint16(10, method, true);
    cv.setUint16(12, time, true);
    cv.setUint16(14, dosDate, true);
    cv.setUint32(16, crc, true);
    cv.setUint32(20, payload.length, true);
    cv.setUint32(24, raw.length, true);
    cv.setUint16(28, nameBytes.length, true);
    cv.setUint16(30, 0, true);
    cv.setUint16(32, 0, true);
    cv.setUint16(34, 0, true);
    cv.setUint16(36, 0, true);
    cv.setUint32(38, 0, true);
    cv.setUint32(42, offset, true);
    cdh.set(nameBytes, 46);

    localParts.push(lfh, payload);
    centralParts.push(cdh);
    offset += lfh.length + payload.length;
  }

  let centralSize = 0;
  for (const p of centralParts) centralSize += p.length;

  // End of Central Directory (22 bytes)
  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true);
  ev.setUint16(4, 0, true);
  ev.setUint16(6, 0, true);
  ev.setUint16(8, entries.length, true);
  ev.setUint16(10, entries.length, true);
  ev.setUint32(12, centralSize, true);
  ev.setUint32(16, offset, true);
  ev.setUint16(20, 0, true);

  const total = offset + centralSize + 22;
  const out = new Uint8Array(total);
  let pos = 0;
  for (const p of localParts) { out.set(p, pos); pos += p.length; }
  for (const p of centralParts) { out.set(p, pos); pos += p.length; }
  out.set(eocd, pos);
  return out;
}

/**
 * Read a ZIP archive (ArrayBuffer or Uint8Array) via Central Directory.
 * Returns Map<string, Uint8Array>.
 */
export async function readZip(buffer) {
  const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

  // Locate EOCD backwards (up to 65,557 bytes)
  const minPos = Math.max(0, bytes.length - 65557);
  let eocdPos = -1;
  for (let i = bytes.length - 22; i >= minPos; i--) {
    if (dv.getUint32(i, true) === 0x06054b50) {
      eocdPos = i;
      break;
    }
  }
  if (eocdPos < 0) throw new Error("Invalid ZIP archive: EOCD signature not found.");

  const entryCount = dv.getUint16(eocdPos + 10, true);
  const cdOffset = dv.getUint32(eocdPos + 16, true);
  const files = new Map();

  let ptr = cdOffset;
  for (let i = 0; i < entryCount; i++) {
    if (dv.getUint32(ptr, true) !== 0x02014b50) {
      throw new Error("Invalid ZIP Central Directory header.");
    }
    const method = dv.getUint16(ptr + 10, true);
    const expectedCrc = dv.getUint32(ptr + 16, true);
    const compSize = dv.getUint32(ptr + 20, true);
    const nameLen = dv.getUint16(ptr + 28, true);
    const extraLen = dv.getUint16(ptr + 30, true);
    const commentLen = dv.getUint16(ptr + 32, true);
    const lfhOffset = dv.getUint32(ptr + 42, true);
    const name = dec.decode(bytes.subarray(ptr + 46, ptr + 46 + nameLen));
    ptr += 46 + nameLen + extraLen + commentLen;

    if (name.endsWith("/")) continue;

    const lfhNameLen = dv.getUint16(lfhOffset + 26, true);
    const lfhExtraLen = dv.getUint16(lfhOffset + 28, true);
    const dataStart = lfhOffset + 30 + lfhNameLen + lfhExtraLen;
    const compSlice = bytes.subarray(dataStart, dataStart + compSize);

    let outBytes;
    if (method === 0) {
      outBytes = compSlice.slice();
    } else if (method === 8) {
      outBytes = await streamTransform(compSlice, new DecompressionStream("deflate-raw"));
    } else {
      throw new Error(`Unsupported ZIP compression method ${method} for ${name}`);
    }

    if (crc32(outBytes) !== expectedCrc) {
      throw new Error(`ZIP CRC-32 mismatch for ${name}`);
    }
    files.set(name, outBytes);
  }
  return files;
}
