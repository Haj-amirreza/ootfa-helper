// پچ‌کنندهٔ BPS مستقل (بدون وابستگی). همه چیز داخل مرورگر کاربر اجرا می‌شود.
// MIT License
(function (root) {
  "use strict";
  const CRC_TABLE = (() => {
    const t = new Uint32Array(256);
    for (let n = 0; n < 256; n++) {
      let c = n;
      for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
      t[n] = c >>> 0;
    }
    return t;
  })();

  function crc32(bytes, start = 0, end = bytes.length) {
    let c = 0xffffffff;
    for (let i = start; i < end; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }

  // تشخیص ترتیب بایت ROM نینتندو ۶۴ و تبدیل به .z64 (big-endian)
  function detectN64Order(b) {
    if (b.length < 4) return null;
    const h = (b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3]) >>> 0;
    if (h === 0x80371240) return "z64";
    if (h === 0x37804012) return "v64";
    if (h === 0x40123780) return "n64";
    return null;
  }

  function toZ64(bytes) {
    const order = detectN64Order(bytes);
    if (order === null) throw new Error("not-n64");
    if (order === "z64") return { order, data: bytes };
    const out = new Uint8Array(bytes.length);
    if (order === "v64") {
      for (let i = 0; i + 1 < bytes.length; i += 2) { out[i] = bytes[i + 1]; out[i + 1] = bytes[i]; }
    } else {
      for (let i = 0; i + 3 < bytes.length; i += 4) {
        out[i] = bytes[i + 3]; out[i + 1] = bytes[i + 2]; out[i + 2] = bytes[i + 1]; out[i + 3] = bytes[i];
      }
    }
    return { order, data: out };
  }

  function readBpsHeader(patch) {
    if (patch.length < 16 || String.fromCharCode(patch[0], patch[1], patch[2], patch[3]) !== "BPS1")
      throw new Error("not-bps");
    const dv = new DataView(patch.buffer, patch.byteOffset, patch.byteLength);
    const f = patch.length - 12;
    return {
      sourceCrc: dv.getUint32(f, true),
      targetCrc: dv.getUint32(f + 4, true),
      patchCrc: dv.getUint32(f + 8, true),
    };
  }

  function applyBps(source, patch) {
    const hdr = readBpsHeader(patch);
    if (crc32(patch, 0, patch.length - 4) !== hdr.patchCrc) throw new Error("patch-corrupt");
    if (crc32(source) !== hdr.sourceCrc) throw new Error("wrong-source");
    let p = 4;
    const end = patch.length - 12;
    const num = () => {
      let data = 0, shift = 1;
      for (;;) {
        if (p >= end) throw new Error("patch-corrupt");
        const x = patch[p++];
        data += (x & 0x7f) * shift;
        if (x & 0x80) break;
        shift *= 128;
        data += shift;
      }
      return data;
    };
    const sourceSize = num(), targetSize = num(), metaSize = num();
    if (sourceSize !== source.length) throw new Error("wrong-source");
    p += metaSize;
    const target = new Uint8Array(targetSize);
    let out = 0, srcRel = 0, tgtRel = 0;
    while (p < end) {
      const d = num();
      const action = d & 3, len = Math.floor(d / 4) + 1;
      if (out + len > targetSize) throw new Error("patch-corrupt");
      if (action === 0) { // SourceRead
        if (out + len > source.length) throw new Error("patch-corrupt");
        target.set(source.subarray(out, out + len), out); out += len;
      } else if (action === 1) { // TargetRead
        if (p + len > end) throw new Error("patch-corrupt");
        target.set(patch.subarray(p, p + len), out); p += len; out += len;
      } else {
        const o = num();
        const off = (o & 1 ? -1 : 1) * Math.floor(o / 2);
        if (action === 2) { // SourceCopy
          srcRel += off;
          if (srcRel < 0 || srcRel + len > source.length) throw new Error("patch-corrupt");
          target.set(source.subarray(srcRel, srcRel + len), out); srcRel += len; out += len;
        } else { // TargetCopy (ممکن است هم‌پوشانی داشته باشد؛ بایت‌به‌بایت)
          tgtRel += off;
          if (tgtRel < 0 || tgtRel >= out) throw new Error("patch-corrupt");
          for (let i = 0; i < len; i++) target[out++] = target[tgtRel++];
        }
      }
    }
    if (out !== targetSize) throw new Error("patch-corrupt");
    if (crc32(target) !== hdr.targetCrc) throw new Error("bad-output");
    return target;
  }

  const api = { crc32, detectN64Order, toZ64, readBpsHeader, applyBps };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.OOTFA_BPS = api;
})(typeof self !== "undefined" ? self : this);
