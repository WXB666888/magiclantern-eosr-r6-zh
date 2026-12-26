# -*- coding: utf-8 -*-
import os, shutil

ROOT = "E:/mlbuild/src/modules"
SUM = {
    "alli": "佳能影片录制质量中的ALL-I（适合剪辑），最高30p。",
    "bleusb": "USB连接时保持蓝牙开启",
    "crmraw": "R6上的佳能RAW（.CRM）视频",
    "file_man": "文件管理器（浏览卡内文件）",
    "fps24": "4K UHD 真24.00p",
    "gyrolog": "供Gyroflow使用的陀螺仪数据",
    "lua": "Lua脚本引擎",
    "opengate": "全传感器4K（4096x2736或3840x2880）",
}
for m, zh in SUM.items():
    p = os.path.join(ROOT, m, "README.rst")
    lines = open(p, encoding="utf-8").read().splitlines()
    n = 0
    for i, line in enumerate(lines):
        if line.startswith(":Summary:"):
            lines[i] = ":Summary: " + zh
            n += 1
    if n != 1:
        print("[warn]", m, "matches:", n)
    open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    shutil.copy2(p, os.path.join(ROOT, m, "build/README.rst"))
    print("[ok]", m, "->", zh)
