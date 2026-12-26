"""Port CJK font renderer from ChaseChanCN/magiclantern onto R6.190 v0.5.11."""
import os, shutil, sys

ROOT = r"E:/mlbuild/src"
CN = r"E:/mlbuild/cn-assets"

# 1. Copy CJK font engine sources
for fn in ("cjk_font.c", "cjk_font.h"):
    shutil.copyfile(os.path.join(CN, fn), os.path.join(ROOT, "src", fn))
# 2. Copy 12/23 CJK bitmap fonts (keeps R6 memory budget tight)
for fn in ("cjk12.rbf", "cjk23.rbf"):
    shutil.copyfile(os.path.join(CN, fn), os.path.join(ROOT, "data", "fonts", fn))
print("[ok] copied cjk_font.c/h and cjk12/23.rbf")

# 3. Add cjk_font.o to core objects
mk = os.path.join(ROOT, "platform", "Makefile")
s = open(mk, encoding="utf-8").read()
if "cjk_font.o" not in s:
    assert s.count("    rbf_font.o \\\n") == 1
    s = s.replace("    rbf_font.o \\\n", "    rbf_font.o \\\n    cjk_font.o \\\n", 1)
    open(mk, "w", encoding="utf-8").write(s)
    print("[ok] platform/Makefile: added cjk_font.o")
else:
    print("[skip] cjk_font.o already listed")

# 4. Patch rbf_font.c with UTF-8/CJK hooks (preserving R6-specific code)
p = os.path.join(ROOT, "src", "rbf_font.c")
s = open(p, encoding="utf-8").read()
assert "\r\n" not in s, "unexpected CRLF"

def rep(old, new, tag):
    global s
    n = s.count(old)
    assert n == 1, f"{tag}: expected 1 match, got {n}"
    s = s.replace(old, new, 1)
    print("[ok]", tag)

rep('#include "rbf_font.h"\n',
    '#include "rbf_font.h"\n#include "cjk_font.h"\n',
    "include cjk_font.h")

rep('static inline int rbf_char_width(font *rbf_font, int ch);\n',
    'static inline int rbf_char_width(font *rbf_font, int ch);\n'
    'static int FAST rbf_char_width_utf8(font *rbf_font, const char *str, int *adv);\n'
    'static int FAST rbf_draw_char_utf8(font *rbf_font, int x, int y, const char *str, int *adv, int fontspec);\n',
    "forward decls")

rep('''        if (*str == '\\n')
        {
            maxl = MAX(l, maxl);
            l = 0;
        }
        else
        {
            l += rbf_char_width(rbf_font, *str);
        }
        str++;''',
    '''        if (*str == '\\n')
        {
            maxl = MAX(l, maxl);
            l = 0;
            str++;
        }
        else
        {
            int adv;
            l += rbf_char_width_utf8(rbf_font, str, &adv);
            str += adv;
        }''',
    "rbf_str_width")

rep('''    while (*str && l+rbf_char_width(rbf_font, *str)<=maxlen)
        l+=rbf_char_width(rbf_font, *str++);

    return l;
}''',
    '''    while (*str)
    {
        int adv;
        int w = rbf_char_width_utf8(rbf_font, str, &adv);
        if (l + w > maxlen) break;
        l += w;
        str += adv;
    }

    return l;
}''',
    "rbf_str_clipped_width")

rep('''    char* str0 = (char*) str;
    while (*str && l+rbf_char_width(rbf_font, *str)<=maxlen)
        l+=rbf_char_width(rbf_font, *str++);

    return str - str0;''',
    '''    const char* str0 = str;
    while (*str)
    {
        int adv;
        int w = rbf_char_width_utf8(rbf_font, str, &adv);
        if (l + w > maxlen) break;
        l += w;
        str += adv;
    }

    return str - str0;''',
    "rbf_strlen_clipped")

# Insert UTF-8 helper functions before rbf_draw_string_c
helper = '''//-------------------------------------------------------------------
// UTF-8 aware helpers: decode one codepoint, dispatch CJK (>= 0x80) to the
// CRBF overlay and Latin to the normal RBF font.  *adv gets bytes consumed.
static int FAST rbf_char_width_utf8(font *rbf_font, const char *str, int *adv)
{
    int advb;
    uint32_t cp = utf8_decode(str, &advb);
    *adv = advb;
    if (cp >= 0x80)
    {
        const char *cdata; int cellw, pixw, gh;
        int advw = cjk_glyph(cp, rbf_font->hdr.height, &cdata, &cellw, &pixw, &gh);
        if (advw) return advw;
        return rbf_font->wTable[' '];   /* fallback: treat as space-width */
    }
    return rbf_font->wTable[cp];
}

static int FAST rbf_draw_char_utf8(font *rbf_font, int x, int y, const char *str, int *adv, int fontspec)
{
    int advb;
    uint32_t cp = utf8_decode(str, &advb);
    *adv = advb;

    if (cp >= 0x80)
    {
        const char *cdata; int cellw, pixw, gh;
        int advw = cjk_glyph(cp, rbf_font->hdr.height, &cdata, &cellw, &pixw, &gh);
        if (advw)
        {
            if (fontspec & SHADOW_MASK)
                font_draw_char_shadow(rbf_font, x, y, (char*)cdata, cellw, gh, pixw, fontspec);
            else
                font_draw_char(rbf_font, x, y, (char*)cdata, cellw, gh, pixw, fontspec);
            ml_refresh_display_needed = 1;
            return advw;
        }
        /* not in CJK font: draw nothing, advance by a space width */
        return rbf_font->wTable[' '];
    }

    return rbf_draw_char(rbf_font, x, y, (int)cp, fontspec);
}

'''
rep('// Draw a string colored \'c1\' with the character at string-position \'c\' colored \'c2\'.\n',
    helper + '// Draw a string colored \'c1\' with the character at string-position \'c\' colored \'c2\'.\n',
    "insert UTF-8 helpers")

rep('''          l+=rbf_draw_char(rbf_font, x+l, y, *str++, (i==c)?fontspec1:fontspec2);
          ++i;''',
    '''          int adv;
          l += rbf_draw_char_utf8(rbf_font, x+l, y, str, &adv, (i==c)?fontspec1:fontspec2);
          str += adv;
          ++i;''',
    "rbf_draw_string_c")

rep('''        char* c = (char*) str;
        int indent = 1;
        while (*c && *(c+1))    /* note: last char should not be stretched */
        {
            if (*c != ' ' && *c != '*') indent = 0;
            bins += is_mono ? 3 : indent ? 0 : space < 0 ? 1 : *c == ' ' ? 10 : 2;
            c++;
        }''',
    '''        const char* c = str;
        int indent = 1;
        /* pre-pass: count stretch bins (UTF-8 aware; multi-byte chars are letters) */
        while (*c)
        {
            int advc;
            uint32_t cp = utf8_decode(c, &advc);
            if (!*(c + advc)) break;   /* last char should not be stretched */
            if (cp != ' ' && cp != '*') indent = 0;
            bins += is_mono ? 3 : indent ? 0 : space < 0 ? 1 : cp == ' ' ? 10 : 2;
            c += advc;
        }''',
    "justified prepass")

rep('''        while (*str && l+rbf_char_width(rbf_font, *str)<=maxlen)
        {
            l += rbf_draw_char(rbf_font, x+l, y, *str, fontspec | (condensed ? FONT_CONDENSED : 0) );
            int l0 = l;

            if (*(str+1))
            {
                /* Bresenham step */
                if (*str != ' ' && *str != '*') indent = 0;
                int repeat = is_mono ? 3 : indent ? 0 : space < 0 ? 1 : *c == ' ' ? 10 : 2;
                condensed = 0;
                for (int i = 0; i < repeat; i++)''',
    '''        while (*str)
        {
            int adv;
            int w = rbf_char_width_utf8(rbf_font, str, &adv);
            if (l + w > maxlen) break;
            uint32_t cp = utf8_decode(str, &adv);
            l += rbf_draw_char_utf8(rbf_font, x+l, y, str, &adv, fontspec | (condensed ? FONT_CONDENSED : 0) );
            int l0 = l;

            if (*(str + adv))
            {
                /* Bresenham step */
                if (cp != ' ' && cp != '*') indent = 0;
                int repeat = is_mono ? 3 : indent ? 0 : space < 0 ? 1 : cp == ' ' ? 10 : 2;
                condensed = 0;
                for (int j = 0; j < repeat; j++)''',
    "justified draw loop")

rep('''            i++; str++;
        }
    }
    else
    {
        // Draw chars from string up to max pixel length
        while (*str && l+rbf_char_width(rbf_font, *str)<=maxlen)
        {
            l+=rbf_draw_char(rbf_font, x+l, y, *str++, fontspec);
            i++;
        }
    }''',
    '''            i++; str += adv;
        }
    }
    else
    {
        // Draw chars from string up to max pixel length
        while (*str)
        {
            int adv;
            int w = rbf_char_width_utf8(rbf_font, str, &adv);
            if (l + w > maxlen) break;
            l += rbf_draw_char_utf8(rbf_font, x+l, y, str, &adv, fontspec);
            str += adv;
            i++;
        }
    }''',
    "clipped draw loop")

rep('''    font_med = *fontspec_font(FONT_MED);
    font_med_large = *fontspec_font(FONT_MED_LARGE);
    font_large = *fontspec_font(FONT_LARGE);
}''',
    '''    font_med = *fontspec_font(FONT_MED);
    font_med_large = *fontspec_font(FONT_MED_LARGE);
    font_large = *fontspec_font(FONT_LARGE);

    /* load CJK (Chinese) overlay fonts from ML/FONTS/cjk*.rbf */
    cjk_fonts_init();
}''',
    "init cjk fonts")

open(p, "w", encoding="utf-8", newline="\n").write(s)
print("[ok] patched rbf_font.c")
