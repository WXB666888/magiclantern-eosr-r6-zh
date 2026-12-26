# -*- coding: utf-8 -*-
"""Third-pass fixes: Recent title, remaining ON/OFF switches, Canon -> 佳能."""
import os

ROOT = "E:/mlbuild/src"
MENU = ROOT + "/src/menu.c"
s = open(MENU, encoding="utf-8").read()

# 1. forward declaration + display-safe pickbox_string wrapper
assert "static void zh_localize_value(char *s, int cap);" not in s
s = s.replace("static char* pickbox_string(struct menu_entry * entry, int i)\n",
              "static void zh_localize_value(char *s, int cap);\n"
              "static char* pickbox_string(struct menu_entry * entry, int i);\n\n"
              "static char* pickbox_string_display(struct menu_entry * entry, int i)\n"
              "{\n"
              "    static char buf[64];\n"
              "    snprintf(buf, sizeof(buf), \"%s\", pickbox_string(entry, i));\n"
              "    zh_localize_value(buf, sizeof(buf));\n"
              "    return buf;\n"
              "}\n\n"
              "static char* pickbox_string(struct menu_entry * entry, int i)\n", 1)

# draw pickbox / help listing uses display version; script matching at 7046 keeps raw
assert s.count("strlen(pickbox_string(entry, i))") == 1
s = s.replace("strlen(pickbox_string(entry, i))", "strlen(pickbox_string_display(entry, i))", 1)
assert s.count('bmp_printf(fnt, x0, y, pickbox_string(entry, i));') == 1
s = s.replace('bmp_printf(fnt, x0, y, pickbox_string(entry, i));',
              'bmp_printf(fnt, x0, y, pickbox_string_display(entry, i));', 1)
assert s.count('STR_APPEND(help2_buf, "%s%s", pickbox_string(entry, i),') == 1
s = s.replace('STR_APPEND(help2_buf, "%s%s", pickbox_string(entry, i),',
              'STR_APPEND(help2_buf, "%s%s", pickbox_string_display(entry, i),', 1)

# 2. extend zh_localize_value with Canon/CANON -> 佳能 (display only)
old = """            if (wlen && (i + wlen >= len || !zh_word_char(s[i+wlen])))
            {
                /* UTF-8: 开 = E5 BC 80, 关 = E5 85 B3 (both 3 bytes) */
                const char *rep = is_on ? "\\xE5\\xBC\\x80" : "\\xE5\\x85\\xB3";
                if (out + 3 + (len - i - wlen) < cap)
                {
                    memcpy(tmp + out, rep, 3);
                    out += 3;
                    i += wlen;
                    continue;
                }
            }
        }
        tmp[out++] = s[i++];"""
new = """            if (wlen && (i + wlen >= len || !zh_word_char(s[i+wlen])))
            {
                /* UTF-8: 开 = E5 BC 80, 关 = E5 85 B3 (both 3 bytes) */
                const char *rep = is_on ? "\\xE5\\xBC\\x80" : "\\xE5\\x85\\xB3";
                if (out + 3 + (len - i - wlen) < cap)
                {
                    memcpy(tmp + out, rep, 3);
                    out += 3;
                    i += wlen;
                    continue;
                }
            }
        }
        /* Canon / CANON -> 佳能 (display only; DNG maker string stays English) */
        if ((i == 0 || !zh_word_char(s[i-1])) && s[i] == 'C')
        {
            int clen = 0;
            if (s[i+1] == 'a' && s[i+2] == 'n' && s[i+3] == 'o' && s[i+4] == 'n') clen = 5;
            else if (s[i+1] == 'A' && s[i+2] == 'N' && s[i+3] == 'O' && s[i+4] == 'N') clen = 5;
            if (clen && (i + clen >= len || !zh_word_char(s[i+clen])))
            {
                /* 佳能 = E4 BD B3 E8 83 BD (6 bytes) */
                if (out + 6 + (len - i - clen) < cap)
                {
                    memcpy(tmp + out, "\\xE4\\xBD\\xB3\\xE8\\x83\\xBD", 6);
                    out += 6;
                    i += clen;
                    continue;
                }
            }
        }
        tmp[out++] = s[i++];"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

# 3. Recent page title
assert '    if (streq(name, "My Menu"))' in s
s = s.replace('    if (streq(name, "My Menu"))',
              '    if (streq(name, "Recent"))  return "\\xE6\\x9C\\x80\\xE8\\xBF\\x91\\xE4\\xBD\\xBF\\xE7\\x94\\xA8"; /* 最近使用 */\n'
              '    if (streq(name, "My Menu"))', 1)

# 4. localize junkie-mode drawing as well
old_j = "entry_print_junkie(\n"
assert s.count(old_j) == 1
i0 = s.find(old_j)
i1 = s.find("int w0 = w;", i0)
assert i1 - i0 < 400
s = s[:i1] + ("    zh_localize_value(info->value, MENU_MAX_VALUE_LEN);\n"
              "    zh_localize_value(info->short_value, MENU_MAX_SHORT_VALUE_LEN);\n"
              "    zh_localize_value(info->rinfo, MENU_MAX_RINFO_LEN);\n\n") + s[i1:]

# 5. Auto default value in entry_default_display_info
assert s.count('STR_APPEND(value, "Auto");') == 1
s = s.replace('STR_APPEND(value, "Auto");', 'STR_APPEND(value, "\\xE8\\x87\\xAA\\xE5\\x8A\\xA8");', 1)  # 自动

open(MENU, "w", encoding="utf-8", newline="\n").write(s)
print("[ok] patched src/menu.c")

FIXES = {
    "src/heat_timer.c": [('MENU_SET_VALUE("Canon");', 'MENU_SET_VALUE("佳能");')],
    "src/movtweaks.c": [
        ('MENU_SET_VALUE("OFF (no limit)");', 'MENU_SET_VALUE("关（无限制）");'),
        ('MENU_SET_VALUE("29:59 (Canon)");', 'MENU_SET_VALUE("29:59（佳能）");'),
    ],
    "src/vectorscope.c": [('MENU_SET_VALUE("ON, 2x");', 'MENU_SET_VALUE("开，2倍");')],
    "src/module.c": [
        ('MENU_SET_VALUE("OFF, will not load");', 'MENU_SET_VALUE("关，不加载");'),
        ('MENU_SET_VALUE("ON, will load");', 'MENU_SET_VALUE("开，将加载");'),
    ],
    "src/menu.h": [
        ('"GlobalDraw is OFF."', '"全局绘制已关闭。"'),
        ('"ExpSim is OFF."', '"曝光模拟已关闭。"'),
        ('"Display Gain is active."', '"显示增益已启用。"'),
        ('"GlobalDraw is disabled, check your settings."', '"全局绘制已禁用，请检查设置。"'),
    ],
    "src/lens.c": [('SHOOTMODE_AUTO ?       "Auto" :', 'SHOOTMODE_AUTO ?       "自动" :')],
    "src/shoot.c": [
        ('lens_info.iso ? "" : "Auto"', 'lens_info.iso ? "" : "自动"'),
        ('lens_info.wb_mode == 0 ? "Auto"', 'lens_info.wb_mode == 0 ? "自动"'),
    ],
    "src/picstyle.c": [('case AUTO_ID:       return "Auto";', 'case AUTO_ID:       return "自动";')],
}
for rel, pairs in FIXES.items():
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    t = open(p, encoding="utf-8").read()
    n = 0
    for a, b in pairs:
        assert a in t, (rel, a)
        n += t.count(a)
        t = t.replace(a, b)
    open(p, "w", encoding="utf-8", newline="\n").write(t)
    print("[ok]", rel, n)
