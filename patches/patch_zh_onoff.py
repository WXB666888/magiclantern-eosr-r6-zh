# -*- coding: utf-8 -*-
"""Display-layer Chinese localization for ON/OFF and menu titles in R6.190."""
import os, re

ROOT = "E:/mlbuild/src"
MENU = ROOT + "/src/menu.c"
s = open(MENU, encoding="utf-8").read()

HELPERS = r'''
/* ---- Chinese display localization (display-only; config/logic stay English) ---- */
static int zh_word_char(char c)
{
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
           (c >= '0' && c <= '9') || c == '_';
}

/* Replace standalone ON/OFF tokens with 开/关 in display buffers only. */
static void zh_localize_value(char *s, int cap)
{
    if (!s || cap < 6 || !s[0]) return;
    char tmp[64];
    int len = strlen(s);
    if (len >= (int)sizeof(tmp)) return;
    int out = 0;
    for (int i = 0; i < len; )
    {
        if ((i == 0 || !zh_word_char(s[i-1])) && s[i] == 'O')
        {
            int is_on = (s[i+1] == 'N');
            int wlen = is_on ? 2 : ((s[i+1] == 'F' && s[i+2] == 'F') ? 3 : 0);
            if (wlen && (i + wlen >= len || !zh_word_char(s[i+wlen])))
            {
                /* UTF-8: 开 = E5 BC 80, 关 = E5 85 B3 (both 3 bytes) */
                const char *rep = is_on ? "\xE5\xBC\x80" : "\xE5\x85\xB3";
                if (out + 3 + (len - i - wlen) < cap)
                {
                    memcpy(tmp + out, rep, 3);
                    out += 3;
                    i += wlen;
                    continue;
                }
            }
        }
        tmp[out++] = s[i++];
    }
    if (out != len) { tmp[out] = 0; memcpy(s, tmp, out + 1); }
}

static const char* zh_menu_name(const char *name)
{
    if (!name) return name;
    if (streq(name, "Audio"))    return "\xE9\x9F\xB3\xE9\xA2\x91";      /* 音频 */
    if (streq(name, "Debug"))    return "\xE8\xB0\x83\xE8\xAF\x95";      /* 调试 */
    if (streq(name, "Display"))  return "\xE6\x98\xBE\xE7\xA4\xBA";      /* 显示 */
    if (streq(name, "Expo"))     return "\xE6\x9B\x9D\xE5\x85\x89";      /* 曝光 */
    if (streq(name, "Focus"))    return "\xE5\xAF\xB9\xE7\x84\xA6";      /* 对焦 */
    if (streq(name, "Help"))     return "\xE5\xB8\xAE\xE5\x8A\xA9";      /* 帮助 */
    if (streq(name, "Modules"))  return "\xE6\xA8\xA1\xE5\x9D\x97";      /* 模块 */
    if (streq(name, "Movie"))    return "\xE8\xA7\x86\xE9\xA2\x91";      /* 视频 */
    if (streq(name, "Overlay"))  return "\xE5\x8F\xA0\xE5\x8A\xA0";      /* 叠加 */
    if (streq(name, "Prefs"))    return "\xE5\x81\x8F\xE5\xA5\xBD";      /* 偏好 */
    if (streq(name, "Scripts"))  return "\xE8\x84\x9A\xE6\x9C\xAC";      /* 脚本 */
    if (streq(name, "Shoot"))    return "\xE6\x8B\x8D\xE6\x91\x84";      /* 拍摄 */
    if (streq(name, "Games"))    return "\xE6\xB8\xB8\xE6\x88\x8F";      /* 游戏 */
    if (streq(name, "My Menu"))  return "\xE6\x88\x91\xE7\x9A\x84\xE8\x8F\x9C\xE5\x8D\x95"; /* 我的菜单 */
    return name;
}

'''

assert "zh_localize_value" not in s
s = s.replace("static void\nentry_print(\n", HELPERS + "static void\nentry_print(\n", 1)

old = "    int w0 = w;\n    \n    int fnt = MENU_FONT;"
new = ("    zh_localize_value(info->value, MENU_MAX_VALUE_LEN);\n"
       "    zh_localize_value(info->short_value, MENU_MAX_SHORT_VALUE_LEN);\n"
       "    zh_localize_value(info->rinfo, MENU_MAX_RINFO_LEN);\n\n"
       "    int w0 = w;\n    \n    int fnt = MENU_FONT;")
assert s.count(old) == 1
s = s.replace(old, new, 1)

# Submenu / tab / help source menu titles
assert s.count('bmp_printf(FONT(FONT_CANON, fg, NO_BG_ERASE), 5, y, "%s", menu->name);') == 1
s = s.replace('bmp_printf(FONT(FONT_CANON, fg, NO_BG_ERASE), 5, y, "%s", menu->name);',
              'bmp_printf(FONT(FONT_CANON, fg, NO_BG_ERASE), 5, y, "%s", zh_menu_name(menu->name));', 1)

assert s.count('bmp_printf(FONT(FONT_CANON, COLOR_WHITE, NO_BG_ERASE),  bx + 15,  by + 2, "%s", submenu->name);') == 1
s = s.replace('bmp_printf(FONT(FONT_CANON, COLOR_WHITE, NO_BG_ERASE),  bx + 15,  by + 2, "%s", submenu->name);',
              'bmp_printf(FONT(FONT_CANON, COLOR_WHITE, NO_BG_ERASE),  bx + 15,  by + 2, "%s", zh_menu_name(submenu->name));', 1)

assert s.count('snprintf(new_name, MIN(extra_len + 1, sizeof(new_name)), "%s", entry->parent_menu->name);') == 1
s = s.replace('snprintf(new_name, MIN(extra_len + 1, sizeof(new_name)), "%s", entry->parent_menu->name);',
              'snprintf(new_name, MIN(extra_len + 1, sizeof(new_name)), "%s", zh_menu_name(entry->parent_menu->name));', 1)

open(MENU, "w", encoding="utf-8", newline="\n").write(s)
print("[ok] patched src/menu.c (ON/OFF display map + menu titles)")

# Dynamic ON/OFF strings used only for on-screen display
DISPLAY_FIXES = {
    "modules/opengate/opengate.c": [('MENU_SET_VALUE("ON");', 'MENU_SET_VALUE("开");')],
    "src/fio-ml.c": [('MENU_SET_VALUE(card_test_enabled ? "ON" : "OFF");',
                      'MENU_SET_VALUE(card_test_enabled ? "开" : "关");')],
    "src/focus.c": [('NotifyBox(2000, "Trap Focus: %s", trap_focus ? "ON" : "OFF");',
                     'NotifyBox(2000, "陷阱对焦：%s", trap_focus ? "开" : "关");')],
    "src/histogram.c": [('hist_warn == 0 ? "OFF" :', 'hist_warn == 0 ? "关" :')],
    "src/lv-img-engio.c": [('MENU_SET_VALUE("OFF");', 'MENU_SET_VALUE("关");')],
    "src/movtweaks.c": [('shutter_lock ? "ON" : "OFF"', 'shutter_lock ? "开" : "关"')],
    "src/powersave.c": [('snprintf(msg, sizeof(msg), "OFF");', 'snprintf(msg, sizeof(msg), "关");')],
    "src/shoot.c": [('MENU_SET_VALUE("OFF");', 'MENU_SET_VALUE("关");'),
                    ('get_mlu() ? "ON" : "OFF"', 'get_mlu() ? "开" : "关"')],
    "src/tweaks.c": [('MENU_SET_VALUE("OFF");', 'MENU_SET_VALUE("关");'),
                     ('arrow_keys_use_set ? "ON" : "OFF"', 'arrow_keys_use_set ? "开" : "关"'),
                     ('snprintf(s, sizeof(s), "OFF");', 'snprintf(s, sizeof(s), "关");')],
}
for rel, pairs in DISPLAY_FIXES.items():
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    t = open(p, encoding="utf-8").read()
    n = 0
    for a, b in pairs:
        n += t.count(a)
        t = t.replace(a, b)
    open(p, "w", encoding="utf-8", newline="\n").write(t)
    print("[ok]", rel, "dynamic ON/OFF fixed:", n)
