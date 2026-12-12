# 从子模块构建 TinyZynq RetroConsole

## 生产版 FPGA 位流

见 [完整复建命令与实机矩阵](FPGA-PRODUCTION.md)。生产目标统一使用 tools/run-production.py。下方早期检查记录保留作历史对照。

## 入口

在总仓库检出所需子模块。第一次使用时运行 `git submodule update --init --recursive`。本地尚未发布的仓库需要将子模块 URL 配置到本地 Git 镜像。不要复制旧工程的 build 目录。

Linux 需要 Python 3.10+、Git、tar、patch、make、CMake 3.21+、GCC/G++、arm-linux-gnueabihf-gcc/g++、Icarus Verilog、Verilator。使用 Windows 时由 PowerShell 调用 WSL Ubuntu。建议在 Linux 本地文件系统保留临时空间。

```powershell
# 指定平台。可在同一个命令中列出多个
./tools/retro-build.ps1 -Targets megadrive,nes,snes
# 本机已有上游 Git 仓库时可离线跑全部默认目标
./tools/retro-build.ps1 -Cache (Get-Location).Path -Offline
# 额外构建 N64 的 75 MHz Libretro 核心
./tools/retro-build.ps1 -Targets n64 -N64Upstream 'G:/tz-clean-1212/out/parallel-cache'
```

```bash
python3 tools/retrobuild.py --help
python3 tools/retrobuild.py pc88 pc98 saturn
python3 tools/retrobuild.py --offline --cache /path/to/upstream-mirror
```

默认通过 Git 获取 [deps.json](tools/deps.json) 指定的提交。缓存根下使用清单中每项的第一个字段作为相对路径。只读取 Git 对象，忽略工作树修改。N64 完整核心另需 parallel-n64 仓库含提交 `19a2d58ad4b5c806c5374673cb111eeeccaf21fb`。可用 `git init parallel-cache` 及 `git -C parallel-cache fetch --depth=1 https://github.com/libretro/parallel-n64.git 19a2d58ad4b5c806c5374673cb111eeeccaf21fb` 准备。

## 每个目标实际验证什么

|目标|交付物或自动检查|
|---|---|
|menu|CMake 编译 720p 左转菜单，启用街机、PC-88/98、Saturn、N64 等选项。应用根路径为开发配置，安装前需核对 SD 版本|
|megadrive|ARM 会话和 ROM 加载器，DDR 显示与停机仿真|
|nes|ARM 会话和 ROM 加载器，HDMI PCM 全输入范围测试|
|snes|ARM 会话和 ROM 加载器，OAM、CGRAM 地址测试|
|gba|ARM 会话和 ROM 加载器，AXI 内存测试|
|gbc|ARM 会话和 ROM 加载器，MBC 与 RTC 测试|
|cps1 / cps15 / cps2|共享 ARM 会话和 MRA 组装器，分别验证 AXI、QSound 时钟、对象 RAM|
|cps3|ARM 会话与场景调色板 RTL 仿真|
|neogeo|ARM 会话和数据库查询，三路 AXI 仲裁仿真|
|pc88 / pc98|QUASI88 与 NP2kai 静态 ARM 会话，PC-98 带 SoundTouch|
|psx|PCSX-ReARMed ARM 库和 build-live.sh 基础 PL 前端，256×224。不能直接替换 DDR320 版本|
|saturn|Yabause、原生 VDP1、SH-2 动态重编译、保音高前端和自制测试盘。游戏专用优化配置需另行重建|
|n64|两个 ARM 会话辅助程序及自检。传入上游仓库时额外构建动态库并校验原配方摘要|
|sms|按固定上游版本生成自制测试卡带与源文件清单。硬件综合见下节|

脚本从主仓库 HEAD 读取 gitlink，使用 git archive 展开选定子模块的 source 目录。同一路径内容不同会中止。修改平台源码后需要先提交子模块，再更新并提交总仓库指针。每轮使用独立临时目录。用 `-KeepWork` 或 `--keep-work` 保留中间文件。输出在 `out/<时间>/`，包括构建元数据、逐目标日志、results.json 和各目标的 sha256.json。单项失败后会继续其余目标，最后返回非零状态。构建命令不会自动下载位流到板子，也不会写入 SD。

## Windows 物理实现

使用 Windows Python 3 和 Vivado 2025.2，在可写的短路径下运行。目标为 XC7Z010CLG400-1。

```powershell
$vivado = 'D:/AMDDesignTools/2025.2/Vivado/bin/vivado.bat'
py -3 tools/vivado-build.py menu720 --vivado $vivado
py -3 tools/vivado-build.py sms --vivado $vivado --cache (Get-Location).Path
```

每次产生独立 tz- 前缀工作区。检查退出码、日志错误、完成标记、非负 setup/hold 和非空 bit 文件。以程序打印的实际目录为准。保留 timing.rpt、utilization.rpt 和原始日志。其余平台的生产位流仍需要各自的生成步骤和第三方 RTL，默认目标通过仅表示表中列出的组件通过。

## 板上使用边界

构建和发布分开。只有当 ARM 前端、寄存器版本、DDR 地址布局、位流和启动脚本完全匹配时，才适合替换板上版本。先在独立测试目录保存新候选包，记录每个文件摘要，确认菜单安全交接和 AXI 排空后测试启动、画面、声音、操作及 KEY1 回菜单。过去用旧卡跑过的回归不能当作本次新产物的实机验收。

## 2026-12-12 独立构建记录

本轮在新的本地克隆中检出 19 个子模块，以总仓库 dda41ef 固定的源码运行 16 个平台及菜单，共 17 项默认目标全部通过。28e4b80 收录了整理后的脚本，增加了 ELF 检查和独立像素自检。在总仓库另跑了 NES、N64 辅助程序和 PSX。完整矩阵按前一轮的脚本执行，未重新执行 17 项的最终包装步骤。依赖来自本机上游 Git 缓存，未验证所有仓库的公网克隆。

- 本地归档位于 `validation/clean-20261212/`。查看 `matrix/results.json`、各目标日志及 `SHA256.json`。原始日志、位流、库和可执行文件不提交到 Git。
- N64 的额外构建使用 Windows 取得的固定 parallel-n64 提交，在 Ubuntu 交叉编译。动态库 SHA-256 为 `c9ebec7e741d558e129d501093662c22d96cdba44f93f14502d0db8958608074`，与 75 MHz 配方完全一致。链接器提示上游汇编缺少 GNU-stack 标记。
- MD 的 DDR 显示基线验证 573,440 个像素，报告 3 帧、0 丢帧并正常停机。另测旧 md_line_doubler 时每帧 417,600 拍，低于测试要求的 420,000 拍。直接把未加接收保护的 console_ddr_video 基线送入旧数据排空测试也会失败。生产流程会额外生成带保护的 RTL。本轮没有复现完整生成链，不能据此判定已发布版本通过或失败。
- PSX 从重新编译的 hw-backend.c 提取独立 NEON 自检，在 ARM 上检查 RGB555 全部输入、RGB888 尾部和非对齐访问。首轮串口八进制编码校验失败，未执行。改用 Base64 后，板端文件与本地 SHA-256 相同，返回 PIXEL_OK，菜单 PID 仍为 58。测试仅用 /tmp，没有替换 SD 游戏程序。

### Vivado 2025.2 实现

|对象|建立余量|保持余量|结果|
|---|---:|---:|---|
|720p 菜单|+5.572 ns|+0.013 ns|已生成 menu720.bit|
|SMS 自测|+2.984 ns|+0.016 ns|已生成 sms-selftest.bit，有外层日志异常|

上述两项直接运行了对应 Tcl。SMS 外层重定向日志曾报 Common 17-354，无法写入 C。Vivado 主日志没有该错误，时序报告通过，写位流命令成功。按新增 Python 包装器的严格规则，含 ERROR 的运行仍应复查。未将这两个新位流写到板上。

### 早期检查时的待办（最新状态见文首生产版矩阵）

1. MD、NES、SNES、GBA、GBC 需要补齐各自的板级源码生成顺序、旋转与写实外壳配置。NES 音频更新脚本还直接引用上一版 XPR。
2. CPS、Neo Geo 需要锁定完整第三方 RTL 链和顶层生成物。CPS3 部分综合脚本依赖 Verilator 先生成源文件表。
3. PSX 的 DDR320、Saturn 的分游戏配置、N64 的 Mirlo64 RSP 检查点以及 PC-88/98 的显示适配需分别验证。当前 ARM 构建不证明每个生产位流可复现。
4. 用匹配的候选版本重复实机回归，和此前迁移后基于 SD 现有版本的验收记录分开。

### 可选的 PSX 板端自检

在主菜单、串口空闲时运行 `py -3 tools/board-pixel.py out/<时间>/psx/pixel-check --port COM7`。脚本仅接受已验证的二进制摘要，校验板端临时文件后执行。不同编译器版本导致摘要变化时需要先复核。
