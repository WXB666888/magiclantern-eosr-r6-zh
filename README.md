# Magic Lantern for EOS R6 中文版

基于 [`simoneluconi/magiclantern-eosr`](https://github.com/simoneluconi/magiclantern-eosr) **v0.5.11** 的简体中文界面移植版。

> **重要**：本项目**不是佳能原厂固件**，也不会替换或修改相机内置固件。Magic Lantern 通过 SD 卡上的 `autoexec.bin` 与 `ML/` 目录与佳能原厂固件并存运行。

## 适配范围

| 项目 | 说明 |
|---|---|
| 机型 | Canon EOS R6 |
| 固件 | 1.9.0（签名 `SIG_R6_190`） |
| 上游版本 | v0.5.11（commit `0896ee9bdc7e1b34bfb18441466279433add9166`） |
| 内置字库 | 思源黑体 Source Han Sans CN（SIL OFL 1.1）点阵化 `cjk12.rbf` / `cjk23.rbf`，848 字形 |

## 中文化内容

- 移植 CJK 点阵字库加载与 UTF-8 渲染（`src/src/cjk_font.c`、`src/src/rbf_font.c`）
- 菜单项、子菜单、选项、帮助与警告文本汉化
- 显示层本地化：`ON` / `OFF` → `开` / `关`，`Canon` / `CANON` → `佳能`
- 底层内部字符串、配置键（`MENUS.CFG`、`magic.cfg`）、Lua `menu.set()`、DNG 元数据**保持英文**以维持兼容
- 帮助索引 `ML/doc/menuidx.dat` 仍按英文键索引，通过中文→英文反向映射保证按帮助键不出现 404

## 界面预览

![Magic Lantern EOS R6 中文版界面总览](docs/screenshots/00_cover.png)

单页高清图：[视频](docs/screenshots/01_video.png) · [叠加](docs/screenshots/02_overlay.png) · [模块](docs/screenshots/03_modules.png) · [对焦](docs/screenshots/04_focus.png) · [调试](docs/screenshots/05_debug.png) · [最近使用](docs/screenshots/06_recent.png)

> 效果图根据 R6 实机菜单内容重绘，用于展示中文界面布局与字库效果。

## 安装

1. 用 **≤32GB、FAT32、SDHC** 卡（卡槽 2）按上游 [`docs/r6/INSTALL.md`](https://github.com/simoneluconi/magiclantern-eosr/blob/main/docs/r6/INSTALL.md) 打开 boot flag。
2. 在本项目 Releases 下载 `magiclantern-eosr-R6-1.9.0-v0.5.11-ZH.zip`，解压到 **exFAT/SDXC 大卡**根目录，得到 `autoexec.bin` 与 `ML/`。
3. 给该卡写 `BOOTDISK` + `EOS_DEVELOP` 标志（exFAT：`BOOTDISK@0x7A`、`EOS_DEVELOP@0x82`，主/备份启动区均需写入并重算校验和）。
4. 插回相机开机，按 **Trash** 键进入 ML 菜单。

> 警告：带 `BOOTDISK` 标志但没有 `autoexec.bin` 的卡插进已开 boot flag 的 R6 会开机卡死。恢复方式：拔电池、拔卡。

## 回滚

删除卡根目录 `autoexec.bin` 与 `ML/`，换回官方 [v0.5.11](https://github.com/simoneluconi/magiclantern-eosr/releases) 文件即可；`ML/SETTINGS/` 可保留。机身 boot flag 无需关闭。

## 源码与构建

`src/` 为完整的修改后源码（不含编译产物）。`patches/` 保存翻译字典、补丁脚本、字库生成与校验脚本。

构建需 ARM GCC（`arm-none-eabi-gcc`）、GNU Make、Python 3 + `python-docutils` + Pillow：

```bash
export PATH="/path/to/arm-gcc/bin:/path/to/make/bin:$PATH"
make ARM_BINPATH=/path/to/arm-gcc/bin PYTHON=python MAKE=make \
  -C src/platform/R6.190 build/autoexec.bin
make ARM_BINPATH=/path/to/arm-gcc/bin PYTHON=python MAKE=make -C src/modules
make ARM_BINPATH=/path/to/arm-gcc/bin PYTHON=python MAKE=make \
  -C src/platform/R6.190 zip_contents
cp src/data/fonts/cjk12.rbf src/data/fonts/cjk23.rbf \
   src/platform/R6.190/build/zip/ML/fonts/
```

字库由 `patches/regen_fonts_ofl.py` 使用 **Source Han Sans CN Regular** 从零生成，不含任何专有字体衍生数据。

## 已知限制

- 帮助文档图片 `ML/doc/page-*.bmh` 来自上游，仍为英文；菜单、选项与提示已汉化。
- 少数运行时动态拼接字符串可能残留英文，欢迎提交 Issue / PR。
- 仅支持 R6 固件 1.9.0；其他机型或固件版本请勿使用。

## 许可与致谢

- 代码：GNU GPL v2，见 [`COPYING`](COPYING)。上游版权归 Magic Lantern 社区及 `simoneluconi` 所有。
- 点阵字库：基于 Adobe **Source Han Sans CN**（SIL Open Font License 1.1，见 [`LICENSE-OFL.txt`](LICENSE-OFL.txt)）点阵化生成；Reserved Font Name `Source` 归 Adobe 所有。
- CJK 字体引擎参考 `ChaseChanCN/magiclantern` 的实现思路。

## 免责声明

本项目为社区非官方实验性软件，按「现状」提供，不附带任何担保。使用本修改版可能使相机保修失效或造成数据丢失，使用者自行承担全部风险。与 Canon Inc. 无任何关联。
