# TinyZynq RetroConsole

总仓库固定 17 个平台（含原生 FPS）和 3 个共用组件的 Git 提交。每个平台在 `platforms/` 下有独立仓库与历史。源码快照保留原工程的相对路径，便于对照现有构建目录和构建日志。

| 平台 | 子模块 |
|---|---|
| PlayStation | [psx](platforms/psx) |
| Mega Drive | [megadrive](platforms/megadrive) |
| FC / NES | [nes](platforms/nes) |
| SFC / SNES | [snes](platforms/snes) |
| Game Boy Advance | [gba](platforms/gba) |
| Game Boy / Game Boy Color | [gbc](platforms/gbc) |
| CPS1 | [cps1](platforms/cps1) |
| CPS1.5 | [cps15](platforms/cps15) |
| CPS2 | [cps2](platforms/cps2) |
| CPS3 | [cps3](platforms/cps3) |
| Neo Geo | [neogeo](platforms/neogeo) |
| PC-88 | [pc88](platforms/pc88) |
| PC-98 | [pc98](platforms/pc98) |
| Sega Saturn | [saturn](platforms/saturn) |
| Nintendo 64 | [n64](platforms/n64) |
| Sega Master System | [sms](platforms/sms) |
| 原生 FPS（Doom、Quake、Heretic、Hexen） | [native](platforms/native) |

共用部分位于 [统一启动器与板级接口](shared/multicore)、[街机共用装配与运行代码](shared/arcade) 和 [Zed 自制游戏开发环境](shared/homebrew)。

## 原生 FPS

四款游戏共用一份 FPGA 位流，集中在主菜单的「原生 FPS」组。详见[架构图、SD 路径和操作说明](https://github.com/mobius/tinyzynq-native/blob/38a203137a84cd8f58ff0b50e04e7bd8c3c417fb/nativefps/README.md)。在 Windows 上从主仓运行 `pythonw platforms/native/nativefps/controller.pyw`。默认使用 PrBoom 布局，按 F2 切换 Quake。

Heretic 默认在 ARM 绘制地板和天花板，避免实机纹理单元超时。兼容版从板上菜单启动两次，自动演示 105.012 秒提交 6,300 帧，第二轮进入第一关后累计 50 秒提交 3,000 帧，两次均无跳帧。游戏数据和存档保留在 SD 卡上。

## 本机开发和回归

用 Zed 打开 [shared/homebrew](shared/homebrew) 即可编辑 PSX、N64 和 Saturn 的自制程序。该子模块也可[独立克隆](https://github.com/mobius/tinyzynq-shared-homebrew)，包含三个平台的 C 示例、SDK 安装脚本、PC 验证和 SD 部署任务。按 `Ctrl+Shift+P` 执行 `task: spawn` 选择任务。

本机旧工程和历史验证记录已移到同级的 `TinyZynq-RetroConsole-Legacy` 归档。旧目录中的 SDK 缓存可在离线构建时复用。

Git 子模块是源码发布快照。完整构建还需要对应工程文档记录的开源上游依赖、SDK 和板卡运行包。构建目录、测试镜像、个人配置、商业 ROM、存档及 BIOS 均留在本机或板上 SD 卡。

## 从 GitHub 获取源码

主仓库和 20 个子模块都是私有仓库。请用拥有这些仓库读取权限的 GitHub 账号登录 Git Credential Manager。Windows 建议选用较短的本地路径。

~~~powershell
git clone --recurse-submodules https://github.com/mobius/TinyZynq-RetroConsole.git
cd TinyZynq-RetroConsole
py -3.11 tools/verify-production.py all
~~~

如果已经克隆主仓库，运行 `git submodule sync --recursive` 和 `git submodule update --init --recursive` 即可同步锁定版本。请勿用 `--remote` 替代版本固定操作。

子模块通过同一 GitHub 账号下的相对 URL 引用。PSX 和 N64 分别使用 `tinyzynq-retro-psx` 和 `tinyzynq-retro-n64`，其余平台使用 `tinyzynq-<平台>`，共享组件使用 `tinyzynq-shared-<组件>`。

[FPGA 生产位流构建与实机矩阵](FPGA-PRODUCTION.md) · [统一构建、依赖配置和验证范围](BUILD.md)
