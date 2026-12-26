# -*- coding: utf-8 -*-
"""v6: fix OFF localization bug + translate remaining English seen in camera photos."""
import os, re, json

ROOT = "E:/mlbuild/src"
PRE = "E:/mlbuild/src_pre_zh"
zh = json.load(open("E:/mlbuild/merged_zh_all.json", encoding="utf-8"))

EXTRA = {
    "Frame guide": "构图参考线",
    "no limit now": "当前无限制",
    "or Zoom In": "或放大",
    "Bitmap": "位图",
    "Bitmap (%d/%d)": "位图 (%d/%d)",
    "Show in photo mode": "在照片模式显示",
    "Show in PLAY mode": "在回放模式显示",
    "You can draw your own cropmarks in Paint.": "可在画图程序中自制裁切标记位图。",
    "Cropmarks are mostly used in movie mode.": "裁切标记主要用于影片模式。",
    "You may also have cropmarks in Playback mode.": "回放模式下也可显示裁切标记。",
    "Frame of this aspect ratio; outside it is darkened.": "按此宽高比显示构图框，框外变暗。",
    "Fits the image shown: 16:9, open gate 3:2 / 4:3, anamorphic.": "适配当前画面：16:9、全开门 3:2 / 4:3、变形宽银幕。",
    "Cropmarks are configured only for movie mode": "裁切标记仅在影片模式下可配置",
    "Frame guides are not drawn on HDMI.": "构图参考线不会在HDMI上显示。",
    "This feature works best in photo mode.": "此功能在照片模式下效果最佳。",
    "This module will be loaded at next reboot.": "此模块将在下次重启后加载。",
    "Keep console shown after modules were loaded": "模块加载后保持控制台显示",
    "Percent": "百分比",
    "N/A": "无",
    "Infty": " ∞",
    "Lens: %s, %dmm f/%d.%d": "镜头: %s, %dmm f/%d.%d",
    "Lens: manual (without chip).": "镜头: 手动（无芯片）。",
    "Your lens does not report focus distance.": "镜头未报告对焦距离。",
    "Focus dist:": "对焦距离:",
    "DOF Near:": "景深近界:",
    "DOF Far:": "景深远界:",
    "Hyperfocal:": "超焦距:",
    "Diffraction\n": "衍射\n",
    "blur: %d": "模糊: %d",
    "This is a development snapshot for testing purposes.": "这是用于测试的开发快照版本。",
    "Please report all bugs at www.magiclantern.fm.": "请到 www.magiclantern.fm 反馈问题。",
    "Be careful using it for production work.": "用于正式拍摄时请谨慎。",
    "Enjoy!": "尽情体验！",
    "(Press any camera button to enter ML settings)": "（按相机任意按键进入魔灯设置）",
}
zh.update(EXTRA)

def decode_c(s):
    out = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            c = s[i + 1]
            out.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}.get(c, "\\" + c))
            i += 2
        else:
            out.append(s[i]); i += 1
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
hits = 0

# 1) full safe-field pass over ALL compiled source files (no dependency on partial backup)
scan_files = []
for base in ("src", "modules"):
    for dp, _, files in os.walk(os.path.join(ROOT, base)):
        if "/build" in dp.replace("\\", "/") or "\\build" in dp: continue
        for fn in files:
            if fn.endswith((".c", ".h")):
                scan_files.append(os.path.join(dp, fn))
for p in scan_files:
    s = open(p, encoding="utf-8", errors="replace").read()
    orig = s
    def sub_field(m):
        global hits
        en = decode_c(m.group(3))
        tr = zh.get(en)
        if tr is None or tr == en: return m.group(0)
        hits += 1
        return m.group(1) + '"' + encode_c(tr) + '"'
    s = FIELD_RE.sub(sub_field, s)
    def sub_lit_wrapper(m):
        global hits
        def sub_lit(mm):
            global hits
            en = decode_c(mm.group(1))
            tr = zh.get(en)
            if tr is None or tr == en or len(tr) > 28: return mm.group(0)
            hits += 1
            return '"' + encode_c(tr) + '"'
        return LIT_RE.sub(sub_lit, m.group(0))
    s = re.sub(r'CHOICES\s*\(([^;)]*)\)', sub_lit_wrapper, s)
    s = re.sub(r'\.choices\s*=\s*\(const char \*\[\]\)\s*\{([^}]*)\}', sub_lit_wrapper, s)
    if s != orig:
        open(p, "w", encoding="utf-8", newline="\n").write(s)

# 2) exact replacements for dynamic / macro / custom-drawn strings
EXACT = {
    "src/menu.c": [
        ('if (out != len) { tmp[out] = 0; memcpy(s, tmp, out + 1); }',
         'if (out != len || memcmp(s, tmp, out) != 0) { tmp[out] = 0; memcpy(s, tmp, out + 1); }'),
        ('if (streq(name, "My Menu"))  return "\\xE6\\x88\\x91\\xE7\\x9A\\x84\\xE8\\x8F\\x9C\\xE5\\x8D\\x95";',
         'if (streq(name, "My Menu"))  return "\\xE6\\x88\\x91\\xE7\\x9A\\x84\\xE8\\x8F\\x9C\\xE5\\x8D\\x95";\n    if (streq(name, "Modified")) return "已修改";'),
        ('snprintf(warning, MENU_MAX_WARNING_LEN, "This feature works best in photo mode.");',
         'snprintf(warning, MENU_MAX_WARNING_LEN, "此功能在照片模式下效果最佳。");'),
    ],
    "src/cropmarks.c": [
        ('MENU_SET_NAME(\n        "Bitmap (%d/%d)",', 'MENU_SET_NAME(\n        "位图 (%d/%d)",'),
    ],
    "src/heat_timer.c": [
        ('MENU_SET_VALUE("no limit now");', 'MENU_SET_VALUE("当前无限制");'),
    ],
    "src/menuindex.c": [
        ('.name = SYM_LV" or Zoom In",', '.name = SYM_LV" 或放大",'),
    ],
    "src/module.c": [
        ('MENU_SET_WARNING(MENU_WARN_ADVICE, "This module will be loaded at next reboot.");',
         'MENU_SET_WARNING(MENU_WARN_ADVICE, "此模块将在下次重启后加载。");'),
    ],
    "src/focus.c": [
        ('"Lens: %s, %dmm f/%d.%d"', '"镜头: %s, %dmm f/%d.%d"'),
        ('"Lens: manual (without chip)."', '"镜头: 手动（无芯片）。"'),
        ('"Your lens does not report focus distance."', '"镜头未报告对焦距离。"'),
        ('"Focus dist: %s"', '"对焦距离: %s"'),
        ('"DOF Near:   %s"', '"景深近界:   %s"'),
        ('"DOF Far:    %s"', '"景深远界:    %s"'),
        ('"Hyperfocal: %s"', '"超焦距: %s"'),
        ('"Diffraction\\n"\n        "blur: %d"', '"衍射\\n"\n        "模糊: %d"'),
    ],
    "src/menuhelp.c": [
        ('bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 150, "This is a development snapshot for testing purposes.");',
         'bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 150, "这是用于测试的开发快照版本。");'),
        ('bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 200, "Please report all bugs at www.magiclantern.fm.");',
         'bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 200, "请到 www.magiclantern.fm 反馈问题。");'),
        ('bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 250, "Be careful using it for production work.      ");',
         'bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 250, "用于正式拍摄时请谨慎。");'),
        ('bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 300, "Enjoy!");',
         'bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 300, "尽情体验！");'),
        ('bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 350, "(Press any camera button to enter ML settings)");',
         'bmp_printf(FONT_MED | FONT_ALIGN_CENTER, 360, 350, "（按相机任意按键进入魔灯设置）");'),
        ('bmp_printf(FONT_CANON, 10, 20, "404 Undocumented Feature");',
         'bmp_printf(FONT(FONT_LARGE, COLOR_WHITE, NO_BG_ERASE), 10, 20, "404 未收录的功能");'),
    ],
    "src/zebra.c": [
        ('", AFbox" : ""', '", AF框" : ""'),
        ('"AFbox, " :', '"AF框, " :'),
    ],
}

for rel, reps in EXACT.items():
    p = os.path.join(ROOT, rel)
    s = open(p, encoding="utf-8", errors="replace").read()
    for a, b in reps:
        if a not in s:
            print("[warn] not found:", rel, repr(a[:60]))
        else:
            s = s.replace(a, b)
            hits += 1
    open(p, "w", encoding="utf-8", newline="\n").write(s)

# 3) regenerate zh_help_keys.h from any Chinese .name in current sources (reverse dict lookup)
NAME = re.compile(r'\.name\s*=\s*"((?:[^"\\]|\\.)*)"')
zh_rev = {}
for en, z in zh.items():
    if en != z and any(ord(c) > 127 for c in z) and len(z.encode("utf-8")) <= 30:
        zh_rev.setdefault(z, en)
pairs = []
for p in scan_files:
    for z in NAME.findall(open(p, encoding="utf-8", errors="replace").read()):
        if any(ord(c) > 127 for c in z) and z in zh_rev:
            pairs.append((zh_rev[z], z))
seen = set(); uniq = []
for en, z in pairs:
    if z in seen: continue
    seen.add(z); uniq.append((en, z))
def esc(s): return s.replace("\\", "\\\\").replace('"', '\\"')
out = ["/* auto-generated: Chinese display name -> English help index key */",
       "#ifndef ZH_HELP_KEYS_H", "#define ZH_HELP_KEYS_H", "",
       "static const char* const zh_help_keys[][2] = {"]
for en, z in uniq:
    out.append('    {"%s", "%s"},' % (esc(en), esc(z)))
out += ["};", "#define ZH_HELP_KEYS_COUNT %d" % len(uniq), "", "#endif", ""]
open(os.path.join(ROOT, "src/zh_help_keys.h"), "w", encoding="utf-8").write("\n".join(out))
print("[ok] v6 replacements:", hits, "help keys:", len(uniq))
