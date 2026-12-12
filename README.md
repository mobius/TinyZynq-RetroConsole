# TinyZynq RetroConsole

总仓库固定 16 个平台和 3 个共用组件的 Git 提交。每个平台在 `platforms/` 下有独立仓库与历史。源码快照保留原工程的相对路径，便于对照现有构建目录和构建日志。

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

共用部分位于 [统一启动器与板级接口](shared/multicore)、[街机共用装配与运行代码](shared/arcade) 和 [自制程序任务脚本](shared/homebrew)。

## 本机开发和回归

本机迁移的 `tiny-zynq-*` 与 `kiroween-n64` 目录保存原布局的源码、SDK 依赖和选定构建产物。运行工具时仍从对应工程目录进入，三平台自制程序从 `tiny-zynq-retro-homebrew` 打开 Zed。实机与本机回归日志在 `validation/`。历史位流和测试产物请按对应版本的验收记录核对。

Git 子模块是源码发布快照。完整构建还需要对应工程文档记录的开源上游依赖、SDK 和板卡运行包。构建目录、测试镜像、个人配置、商业 ROM、存档及 BIOS 均留在本机或板上 SD 卡。

## GitHub 仓库布局

`.gitmodules` 使用 `../tinyzynq-<平台>.git` 和 `../tinyzynq-shared-<组件>.git`。发布时，将总仓库和这些仓库放在同一 GitHub 所有者名下。先推送每个子模块当前提交，再推送总仓库记录的引用。随后可用 `git clone --recurse-submodules` 获取总仓库固定的版本。

提交前核对上游许可证、源码授权和各平台回归结果。源码保留原有版权和许可声明，构建依赖按各原工程记录获取。

## 从源码构建

[统一构建、依赖配置和验证范围](BUILD.md)
