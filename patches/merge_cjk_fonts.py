# -*- coding: utf-8 -*-
"""Merge missing CJK glyphs into the existing CRBF fonts (sorted by codepoint)."""
import json, os, struct, sys
sys.path.insert(0, "E:/mlbuild/cn-assets")
import cjk_font_gen as gen

FONT = r"C:\Windows\Fonts\Microsoft-YaHei-Regular.ttc"
ASSETS = "E:/mlbuild/cn-assets"
SRC = "E:/mlbuild/src"

zh = json.load(open("E:/mlbuild/merged_zh_all.json", encoding="utf-8"))
sys.path.insert(0, "E:/mlbuild")
from zh_dict_r6 import R6_DICT
zh.update(R6_DICT)

used = set()
for k, v in zh.items():
    for ch in v:
        if ord(ch) >= 0x80:
            used.add(ord(ch))
# also cover Chinese characters inside string literals of compiled R6 sources
import re
mk = open(SRC + "/platform/Makefile", encoding="utf-8").read()
objs = re.findall(r"^\s+([a-zA-Z0-9_.-]+\.o)\s*\\\n", mk, re.M) + ["function_overrides.o", "faceyuv.o"]
srcs = set()
for o in objs:
    b = o[:-2]
    for c in [SRC + "/src/" + b + ".c", SRC + "/platform/R6.190/" + b + ".c"]:
        if os.path.exists(c):
            srcs.add(c)
for m in ["alli", "bleusb", "crmraw", "file_man", "fps24", "gyrolog", "lua", "opengate"]:
    readme = SRC + "/modules/" + m + "/README.rst"
    if os.path.exists(readme):
        for ch in open(readme, encoding="utf-8", errors="replace").read():
            if ord(ch) >= 0x3000:
                used.add(ord(ch))
    for dp, _, fs in os.walk(SRC + "/modules/" + m):
        if "/build" in dp.replace("\\", "/"):
            continue
        for f in fs:
            if f.endswith((".c", ".h")):
                srcs.add(os.path.join(dp, f))
for p in srcs:
    t = open(p, encoding="utf-8", errors="replace").read()
    for lit in re.findall(r'"((?:[^"\\]|\\.)*)"', t):
        for ch in lit:
            if ord(ch) >= 0x3000:
                used.add(ord(ch))
print("[info] CJK codepoints used in translations + compiled sources:", len(used))


def parse_crbf(path):
    b = open(path, "rb").read()
    assert b[:4] == b"CRBF"
    height = struct.unpack_from("<H", b, 8)[0]
    count = struct.unpack_from("<I", b, 10)[0]
    off = 14
    recs = []
    for _ in range(count):
        cp, width, adv = struct.unpack_from("<IHH", b, off)
        rb = (width + 7) // 8
        bmp = b[off + 8: off + 8 + rb * height]
        recs.append((cp, width, adv, bmp))
        off += 8 + rb * height
    assert off == len(b), (path, off, len(b))
    return height, recs


def write_crbf(path, height, recs):
    recs.sort(key=lambda r: r[0])
    out = bytearray(b"CRBF")
    out += struct.pack("<I", 1)
    out += struct.pack("<H", height)
    out += struct.pack("<I", len(recs))
    for cp, width, adv, bmp in recs:
        out += struct.pack("<IHH", cp, width, adv)
        out += bmp
    open(path, "wb").write(out)
    return len(recs), len(out)


for size in (12, 23, 28, 32):
    fn = "cjk%d.rbf" % size
    path = ASSETS + "/" + fn
    height, recs = parse_crbf(path)
    have = {r[0] for r in recs}
    missing = sorted(used - have)
    added = []
    for cp in missing:
        ch = chr(cp)
        try:
            width, rows = gen.render_glyph(FONT, ch, height)
        except Exception as e:
            print("  [warn] render failed", hex(cp), repr(ch), e)
            continue
        bmp = b"".join(rows)
        added.append((cp, width, width + 1, bmp))
    recs.extend(added)
    n, total = write_crbf(path, height, recs)
    print("[%s] height=%d added=%d total=%d bytes=%d" % (fn, height, len(added), n, total))
    if size in (12, 23):
        dst = SRC + "/data/fonts/" + fn
        open(dst, "wb").write(open(path, "rb").read())
        print("  -> copied to", dst)
