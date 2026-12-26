# -*- coding: utf-8 -*-
"""Static verification + packaging for the R6.190 Chinese test build."""
import os, re, sys, json, struct, zipfile, hashlib, subprocess

ROOT = "E:/mlbuild/src"
ZIPDIR = ROOT + "/platform/R6.190/build/zip"
OFFICIAL = "E:/workbuddy工作数据/2026-12-07-14-30-41/ml-v0.5.11.zip"
OUT = "E:/mlbuild/magiclantern-eosr-R6-1.9.0-v0.5.11-ZH-TEST.zip"

def rbf_codepoints(path):
    b = open(path, "rb").read()
    assert b[:4] == b"CRBF"
    height = struct.unpack_from("<H", b, 8)[0]
    count = struct.unpack_from("<I", b, 10)[0]
    off = 14
    cps = set()
    for _ in range(count):
        cp, width, adv = struct.unpack_from("<IHH", b, off)
        cps.add(cp)
        off += 8 + ((width + 7) // 8) * height
    return cps, count, height, len(b)

print("=== 1. File list vs official v0.5.11 ===")
built = {}
for dp, _, fs in os.walk(ZIPDIR):
    for f in fs:
        p = os.path.join(dp, f)
        built[os.path.relpath(p, ZIPDIR).replace("\\", "/")] = p
with zipfile.ZipFile(OFFICIAL) as z:
    official = {n for n in z.namelist() if not n.endswith("/")}
print("official:", len(official), "built:", len(built))
print("missing:", sorted(official - set(built)))
print("extra  :", sorted(set(built) - official))

print("\n=== 2. CJK fonts ===")
cps_all = set()
for fn in ("cjk12.rbf", "cjk23.rbf"):
    p = ZIPDIR + "/ML/fonts/" + fn
    cps, n, h, sz = rbf_codepoints(p)
    cps_all |= cps
    print(" ", fn, "height=%d glyphs=%d bytes=%d" % (h, n, sz))

# collect all UTF-8 CJK codepoints embedded in null-terminated strings
used = set()
for rel, p in built.items():
    if not rel.endswith((".bin", ".mo")):
        continue
    for chunk in open(p, "rb").read().split(b"\x00"):
        if not any(0xE4 <= x <= 0xE9 for x in chunk):
            continue
        try:
            text = chunk.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for ch in text:
            if ord(ch) >= 0x4E00:
                used.add(ord(ch))
missing = sorted(used - cps_all)
print("  CJK codepoints embedded in binaries:", len(used), "missing in fonts:", len(missing))
if missing:
    print("  missing chars:", "".join(chr(c) for c in missing))

print("\n=== 3. Module symbols & dependencies ===")
sym = ROOT + "/platform/R6.190/build/R6_190.sym"
core = set()
for line in open(sym, encoding="utf-8", errors="replace"):
    parts = line.split()
    if len(parts) >= 2:
        core.add(parts[1])
print("  R6_190.sym symbols:", len(core))
nm = "E:/mlbuild/arm-gcc/bin/arm-none-eabi-nm.exe"
mods = sorted(f for f in built if f.endswith(".mo"))
for rel in mods:
    p = built[rel]
    out = subprocess.check_output([nm, "-u", p], text=True, errors="replace")
    undef = {ln.split()[-1] for ln in out.splitlines() if ln.strip().endswith(")") or (ln.strip() and " U " in ln)}
    undef = {ln.split()[-1] for ln in out.splitlines() if " U " in ln}
    miss = sorted(undef - core)
    print(" ", os.path.basename(rel), "undef=%d missing_in_core=%d" % (len(undef), len(miss)), miss[:5])

print("\n=== 4. autoexec.bin XOR checksum ===")
ae = open(built["autoexec.bin"], "rb").read()
xor = 0
for i in range(0, len(ae) - 3, 4):
    xor ^= struct.unpack_from("<I", ae, i)[0]
print("  len=%d xor_all=0x%08x footer=%s" % (len(ae), xor, ae[-8:].hex()))
assert xor == 0 and ae[-8:-4] == b"\x13\xff\x2f\xe1"

print("\n=== 5. Package size ===")
total = sum(os.path.getsize(p) for p in built.values())
print("  unpacked total: %d bytes (%.2f MB)" % (total, total / 1048576))

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for rel in sorted(built):
        z.write(built[rel], rel)
print("\n[ok] wrote", OUT, os.path.getsize(OUT), "bytes")
