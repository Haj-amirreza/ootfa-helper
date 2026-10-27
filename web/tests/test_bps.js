// node web/tests/test_bps.js — آزمون پچ‌کنندهٔ BPS با پچ‌های ساخته‌شده توسط make_bps.py
const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
const B = require("../bps.js");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "bps-"));
let rnd = 12345;
const rand = () => (rnd = (rnd * 1103515245 + 12345) & 0x7fffffff) & 0xff;

function makeRom(n) {
  const b = new Uint8Array(n);
  for (let i = 0; i < n; i++) b[i] = rand();
  b.set([0x80, 0x37, 0x12, 0x40]);
  return b;
}
function bps(src, tgt) {
  fs.writeFileSync(path.join(tmp, "s"), src); fs.writeFileSync(path.join(tmp, "t"), tgt);
  execFileSync("python3", [path.join(__dirname, "make_bps.py"), path.join(tmp, "s"), path.join(tmp, "t"), path.join(tmp, "p")]);
  return new Uint8Array(fs.readFileSync(path.join(tmp, "p")));
}
let passed = 0;
const test = (name, fn) => { fn(); passed++; console.log("ok -", name); };

const src = makeRom(64 * 1024);
const tgt = new Uint8Array(src.length + 5000);
tgt.set(src);
tgt.set(src.subarray(1000, 3000), 20000);           // SourceCopy
tgt.fill(0xaa, 30000, 31000);                        // TargetCopy (RLE)
for (let i = 40000; i < 40100; i++) tgt[i] = rand(); // TargetRead
tgt.fill(7, src.length);                             // افزایش اندازه
const patch = bps(src, tgt);

test("crc32 known value", () => assert.strictEqual(B.crc32(new TextEncoder().encode("123456789")), 0xcbf43926));
test("apply produces exact target", () => assert.deepStrictEqual(Buffer.from(B.applyBps(src, patch)), Buffer.from(tgt)));
test("patch uses all four actions", () => {
  // دستورها را بشمار
  let p = 4; const end = patch.length - 12; const seen = new Set();
  const num = () => { let d = 0, s = 1; for (;;) { const x = patch[p++]; d += (x & 0x7f) * s; if (x & 0x80) break; s *= 128; d += s; } return d; };
  num(); num(); p += num();
  while (p < end) { const d = num(); const a = d & 3, l = Math.floor(d / 4) + 1; seen.add(a); if (a === 1) p += l; else if (a > 1) num(); }
  assert.deepStrictEqual([...seen].sort(), [0, 1, 2, 3]);
});
test("wrong source rejected", () => {
  const bad = src.slice(); bad[100] ^= 1;
  assert.throws(() => B.applyBps(bad, patch), /wrong-source/);
});
test("corrupt patch rejected", () => {
  const bad = patch.slice(); bad[10] ^= 1;
  assert.throws(() => B.applyBps(src, bad), /patch-corrupt/);
});
test("non-bps rejected", () => assert.throws(() => B.readBpsHeader(new Uint8Array(20)), /not-bps/));
test("byte order v64/n64 normalized", () => {
  const v64 = new Uint8Array(src.length), n64 = new Uint8Array(src.length);
  for (let i = 0; i < src.length; i += 2) { v64[i] = src[i + 1]; v64[i + 1] = src[i]; }
  for (let i = 0; i < src.length; i += 4) for (let k = 0; k < 4; k++) n64[i + k] = src[i + 3 - k];
  assert.strictEqual(B.detectN64Order(v64), "v64");
  assert.strictEqual(B.detectN64Order(n64), "n64");
  assert.deepStrictEqual(Buffer.from(B.toZ64(v64).data), Buffer.from(src));
  assert.deepStrictEqual(Buffer.from(B.toZ64(n64).data), Buffer.from(src));
});
test("non-n64 rejected", () => assert.throws(() => B.toZ64(new Uint8Array(16)), /not-n64/));
console.log(`\n${passed} tests passed`);
