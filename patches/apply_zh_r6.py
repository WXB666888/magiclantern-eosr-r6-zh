# -*- coding: utf-8 -*-
"""Apply Chinese translations to R6.190 v0.5.11 source (safe field-scoped)."""
import os, re, json, shutil, sys, struct

ROOT = r"E:/mlbuild/src"
BACKUP = r"E:/mlbuild/src_pre_zh"
sys.path.insert(0, "E:/mlbuild")
from zh_dict_r6 import R6_DICT
from zh_choices_r6 import R6_CHOICES

zh = json.load(open("E:/mlbuild/cn-assets/merged_zh.json", encoding="utf-8"))
zh.update(R6_DICT)
zh.update(R6_CHOICES)
json.dump(zh, open("E:/mlbuild/merged_zh_all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# Build list of compiled source files
mk = open(os.path.join(ROOT, "platform", "Makefile"), encoding="utf-8").read()
objs = re.findall(r"^\s+([a-zA-Z0-9_.-]+\.o)\s*\\\n", mk, re.M) + ["function_overrides.o", "faceyuv.o"]
srcs = set()
for o in objs:
    base = o[:-2]
    for cand in [ROOT + "/src/" + base + ".c", ROOT + "/platform/R6.190/" + base + ".c"]:
        if os.path.exists(cand):
            srcs.add(cand)
for f in ["audio-ak.c", "bitrate.c", "af_patterns.c", "bootflags.c", "zebra.c", "vectorscope.c"]:
    c = ROOT + "/src/" + f
    if os.path.exists(c):
        srcs.add(c)
for m in ["alli", "bleusb", "crmraw", "file_man", "fps24", "gyrolog", "lua", "opengate"]:
    for dp, _, fs in os.walk(ROOT + "/modules/" + m):
        if "/build" in dp.replace("\\", "/"):
            continue
        for f in fs:
            if f.endswith((".c", ".h")):
                srcs.add(os.path.join(dp, f))

# Backup once
if not os.path.exists(BACKUP):
    for p in sorted(srcs):
        rel = os.path.relpath(p, ROOT)
        dst = os.path.join(BACKUP, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(p, dst)
    print("[ok] backed up", len(srcs), "files to", BACKUP)

def decode_c(s):
    """Decode a C string literal body to Python str (only simple escapes)."""
    out = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            c = s[i + 1]
            out.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}.get(c, "\\" + c))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)

def encode_c(s):
    out = []
    for ch in s:
        if ch == "\\": out.append("\\\\")
        elif ch == '"': out.append('\\"')
        elif ch == "\n": out.append("\\n")
        elif ch == "\t": out.append("\\t")
        else: out.append(ch)
    return "".join(out)

FIELD_RE = re.compile(r'(\.(?:name|help|help2|description)\s*=\s*)("((?:[^"\\]|\\.)*)")')
LIT_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')

total_hits = 0
untranslated = set()
changed_files = 0

for p in sorted(srcs):
    s = open(p, encoding="utf-8", errors="replace").read()
    orig = s
    def sub_field(m):
        global total_hits
        prefix, lit, body = m.group(1), m.group(2), m.group(3)
        en = decode_c(body)
        tr = zh.get(en)
        if tr is None or tr == en:
            untranslated.add(en)
            return m.group(0)
        total_hits += 1
        return prefix + '"' + encode_c(tr) + '"'
    s = FIELD_RE.sub(sub_field, s)

    # Safe CHOICES translation: only for R6 module/menu choice labels that code uses by index
    def sub_choices(m):
        global total_hits
        whole = m.group(0)
        def sub_lit(mm):
            global total_hits
            en = decode_c(mm.group(1))
            tr = zh.get(en)
            if tr is None or tr == en or len(tr) > 28:
                return mm.group(0)
            total_hits += 1
            return '"' + encode_c(tr) + '"'
        return LIT_RE.sub(sub_lit, whole)
    s = re.sub(r'CHOICES\s*\(([^;)]*)\)', sub_choices, s)

    # Translate .choices = (const char *[]) { ... } arrays (code uses index, not string)
    def sub_choice_array(m):
        global total_hits
        def sub_lit(mm):
            global total_hits
            en = decode_c(mm.group(1))
            tr = zh.get(en)
            if tr is None or tr == en or len(tr) > 28:
                return mm.group(0)
            total_hits += 1
            return '"' + encode_c(tr) + '"'
        return LIT_RE.sub(sub_lit, m.group(0))
    s = re.sub(r'\.choices\s*=\s*\(const char \*\[\]\)\s*\{([^}]*)\}', sub_choice_array, s)

    # Specific safe choice translations in heat timer / opengate
    if p.endswith("src/heat_timer.c"):
        s = s.replace('CHOICES("Canon", "2x", "3x", "4x")', 'CHOICES("佳能", "2x", "3x", "4x")')
    if s != orig:
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        changed_files += 1

print("[ok] translated", total_hits, "string literals in", changed_files, "files")
print("[info] untranslated field strings:", len(untranslated))
for u in sorted(untranslated)[:20]:
    print("   ", repr(u[:100]))

# Check CJK glyph coverage of strings we inserted (cjk12 + cjk23)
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
    return cps

cps = rbf_codepoints(ROOT + "/data/fonts/cjk12.rbf") | rbf_codepoints(ROOT + "/data/fonts/cjk23.rbf")
used = set()
for tr in zh.values():
    for ch in tr:
        if ord(ch) >= 0x80:
            used.add(ord(ch))
missing = sorted(used - cps)
print("[cjk] glyphs in font:", len(cps), "used in translations:", len(used), "missing:", len(missing))
print("[cjk] missing chars:", "".join(chr(c) for c in missing))
