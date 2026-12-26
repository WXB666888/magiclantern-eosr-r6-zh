# -*- coding: utf-8 -*-
"""Regenerate all CJK CRBF fonts from Source Han Sans CN (SIL OFL 1.1)."""
import json, os, re, struct, sys
sys.path.insert(0, "E:/mlbuild/cn-assets")
import cjk_font_gen as gen

FONT = r"C:\Windows\Fonts\SourceHanSansCN-Regular.otf"
ASSETS = "E:/mlbuild/cn-assets"
SRC = "E:/mlbuild/src"
MODULES = ["alli", "bleusb", "crmraw", "file_man", "fps24", "gyrolog", "lua", "opengate"]

zh = json.load(open("E:/mlbuild/merged_zh_all.json", encoding="utf-8"))
sys.path.insert(0, "E:/mlbuild")
from zh_dict_r6 import R6_DICT
zh.update(R6_DICT)

used = set()
for k, v in zh.items():
    for ch in v:
        if ord(ch) >= 0x3000:
            used.add(ord(ch))
for dp, _, files in os.walk(SRC + "/src"):
    for fn in files:
        if not fn.endswith((".c", ".h")): continue
        t = open(os.path.join(dp, fn), encoding="utf-8", errors="replace").read()
        for lit in re.findall(r'"((?:[^"\\]|\\.)*)"', t):
            for ch in lit:
                if ord(ch) >= 0x3000:
                    used.add(ord(ch))
for m in MODULES:
    for p in [SRC + "/modules/" + m + "/README.rst", SRC + "/modules/" + m + "/build/module_strings.h"]:
        if os.path.exists(p):
            for ch in open(p, encoding="utf-8", errors="replace").read():
                if ord(ch) >= 0x3000:
                    used.add(ord(ch))
print("[ofl] font:", FONT, "codepoints:", len(used))

def write_crbf(path, height, cps):
    recs = []
    for cp in sorted(cps):
        ch = chr(cp)
        try:
            width, rows = gen.render_glyph(FONT, ch, height)
        except Exception as e:
            print("  [warn] skip", hex(cp), repr(ch), e)
            continue
        bmp = b"".join(rows)
        recs.append((cp, width, width + 1, bmp))
    out = bytearray(b"CRBF")
    out += struct.pack("<I", 1)
    out += struct.pack("<H", height)
    out += struct.pack("<I", len(recs))
    for cp, width, adv, bmp in recs:
        out += struct.pack("<IHH", cp, width, adv)
        out += bmp
    open(path, "wb").write(out)
    return len(recs), len(out)

for size in (12, 23):
    fn = "cjk%d.rbf" % size
    n, total = write_crbf(ASSETS + "/" + fn, size, used)
    dst = SRC + "/data/fonts/" + fn
    open(dst, "wb").write(open(ASSETS + "/" + fn, "rb").read())
    print("[ofl] %s: %d glyphs, %d bytes -> %s" % (fn, n, total, dst))
