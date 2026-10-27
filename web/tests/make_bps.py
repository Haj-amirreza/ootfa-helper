"""سازندهٔ سادهٔ BPS فقط برای آزمون: هر چهار نوع دستور را تولید می‌کند."""
import struct, sys, zlib

def num(n):
    out = bytearray()
    while True:
        x = n & 0x7f; n >>= 7
        if n == 0: out.append(0x80 | x); break
        out.append(x); n -= 1
    return bytes(out)

def signed(o):
    return num((abs(o) << 1) | (1 if o < 0 else 0))

def make(source: bytes, target: bytes) -> bytes:
    p = bytearray(b"BPS1") + num(len(source)) + num(len(target)) + num(0)
    out, src_rel, tgt_rel = 0, 0, 0
    while out < len(target):
        # SourceRead اگر بایت‌های هم‌جا برابرند
        n = 0
        while out + n < len(target) and out + n < len(source) and source[out + n] == target[out + n]: n += 1
        if n >= 4:
            p += num((n - 1) << 2 | 0); out += n; continue
        # TargetCopy برای تکرار یک بایت (RLE)
        if out > 0 and target[out] == target[out - 1]:
            n = 0
            while out + n < len(target) and target[out + n] == target[out - 1]: n += 1
            if n >= 4:
                p += num((n - 1) << 2 | 3) + signed((out - 1) - tgt_rel); tgt_rel = out - 1 + n; out += n; continue
        # SourceCopy از جای دیگر منبع
        chunk = target[out:out + 8]
        pos = source.find(chunk) if len(chunk) == 8 else -1
        if pos >= 0:
            n = 8
            while out + n < len(target) and pos + n < len(source) and source[pos + n] == target[out + n]: n += 1
            p += num((n - 1) << 2 | 2) + signed(pos - src_rel); src_rel = pos + n; out += n; continue
        p += num(0 << 2 | 1) + target[out:out + 1]; out += 1
    p += struct.pack("<II", zlib.crc32(source), zlib.crc32(target))
    p += struct.pack("<I", zlib.crc32(bytes(p)))
    return bytes(p)

if __name__ == "__main__":
    s, t, o = sys.argv[1:4]
    open(o, "wb").write(make(open(s, "rb").read(), open(t, "rb").read()))
