# Tiny Zynq 7010 生产位流复建与实机回归

2026-12-12 · Vivado 2025.2 · xc7z010clg400-1 · 本地测试基线

## 复建方法

在主仓库检出对应版本的子模块后，使用 64 位 Windows、Python 3.11 和包含 Zynq-7000 支持的 Vivado 2025.2。选择本地 NTFS 短路径运行。新机器需要能取得主仓和子模块提交，私有或尚未发布的提交可用本地 Git 镜像。本轮只做本地提交。

~~~powershell
# 检查源码清单及基线指纹，不启动 Vivado
py -3.11 tools/run-production.py all --check
py -3.11 tools/verify-production.py all

# 指定全新输出位置。同一目标已存在时拒绝覆盖
$vivado = 'D:/AMDDesignTools/2025.2/Vivado/bin/vivado.bat'
py -3.11 tools/run-production.py all --vivado $vivado --parent D:/tz/r01 --jobs 2
py -3.11 tools/verify-production.py all --parent D:/tz/r01

# 单独重建一组。pc98 自动映射至共用的 pc88 硬件
py -3.11 tools/run-production.py pc98 saturnleynos n64animal --vivado $vivado --parent D:/tz/r02
~~~

默认串行，内存充足时可用两路。运行目录和 Vivado 用户数据按目标分开。输入包括 RTL、XDC、设计源 BD/XCI、Tcl、源文件表和硬件所需的初始化常量。拒收历史 XPR、DCP、位流、缓存及未列入允许类型的输入。N64 分四次启动 Vivado，先由 MIRLO 源码生成 RSP 检查点，随后生成 BD、综合、实现。Saturn 根据目标从同一份源码生成不同的 VDP 配置。实现中用到的检查点仅来自本次输出目录。第三方出处随子模块 production-notices 保存，分发前仍需逐项核对许可。

每个目标输出 inputs.json、run.log、timing.rpt、audit.json、result.json、原始 .bit 和加载用 .pcap.bin。工具只构建与校验，不修改 SD 卡。检查器根据 [完整基线](tools/fpga-reference.json) 复核输入、器件、配置字序、配置哈希和时序报告。若主动修改来源或更换 Vivado，差异应先分析并重新上板，再建立新基线。

本次使用分批空目录构建。菜单、SFC、SMS 从独立源码目录直接读取，其余由统一工具复制清单输入到独立目录。已核对 Git 归档与实际构建的输入字节。没有在另一台电脑全量复建。带时间日期的 .bit 不作跨构建比较，表中比对去头转换后的 PCAP 有效载荷。本机归档位于 out/production-20261212，含时序、构建日志、板上采样和 SHA256SUMS，不提交二进制和原始日志。

## 构建及验证矩阵

16 个平台，24 个构建目标，25 份配置。PC-88 和 PC-98 共用显示硬件，分别启动。菜单另计，SMS 独立下载。17 份配置与 SD 运行时对应文件一致，直接通过正式路径验证。7 份不同配置使用临时加载，并核对配置摘要、运行进程和返回菜单，未更新 SD 正式位流。临时实测仅证明本轮样例能运行，未证明与原配置完全等价。

| 目标 | WNS ns | WHS ns | PCAP SHA-256 前缀 | 与 SD 比对及方式 | 测试内容 |
|---|---:|---:|---|---|---|
| menu4 | 6.053 | 0.009 | 9c2f2520d190 | 一致，菜单回读 | 720p 四 HP 菜单 |
| megadrive | 0.554 | 0.012 | 0a67e4f83e07 | 临时实测 | contra-j.md |
| nes | 0.510 | 0.022 | 6c79be59b542 | 一致 | 忍者龙剑传2.nes |
| snes | 0.398 | 0.032 | 50ab6a1b33e5 | 临时实测 | 最终幻想4.sfc |
| gba | 0.036 | 0.011 | 8b384ba195fe | 一致 | 光明之魂2.gba |
| gbc | 0.627 | 0.018 | c09048196b8b | 一致 | 勇者斗恶龙1+2.gbc |
| psx | 0.012 | 0.024 | 89c651b3752b | 一致 | metal-gear-solid-integral |
| pc88 | 4.888 | 0.029 | 2210d0d4d827 | 一致 | PC88 换盘自测.m3u、Rusty (C-Lab).hdi |
| cps1 | 0.096 | 0.019 | 8cc8e7478b7a | 临时实测 | captcomm.zip |
| cps15 | 0.196 | 0.025 | f87eeb262e1e | 一致 | dino.zip |
| cps2 | 0.057 | 0.016 | 4a4b3c73377d | 一致 | avsp.zip |
| cps3 | 0.043 | 0.020 | 2048e646de1e | 一致 | sfiii3n |
| neogeo | 0.261 | 0.011 | 73413ebb03f5 | 临时实测 | kof97.zip |
| saturn | 0.524 | 0.009 | f947fc2fe4fe | 临时实测 | Dragon Force (Japan) (Rev A) (10M) |
| saturnguardian | 0.272 | 0.019 | 3371481e32b9 | 临时实测 | Guardian Heroes (USA) |
| saturngun | 0.020 | 0.009 | 6e611fa7f3bb | 一致 | Gungriffon - The Eurasian Conflict (Japan) |
| saturnpanzer | 0.327 | 0.008 | 0c37b5e22557 | 临时实测 | Panzer Dragoon (USA) (5S) |
| saturnleynos | 0.022 | 0.025 | 92c6f5239113 | 一致 | Assault Suit Leynos 2 (Japan) |
| saturnzwei | 0.009 | 0.027 | 0935513deac8 | 一致 | Panzer Dragoon II Zwei (USA) |
| saturndaytona | 0.007 | 0.013 | eeba619b1ecf | 一致 | Daytona USA (USA) |
| n64 | 0.004 | 0.024 | 7456239e61c6 | 一致 | Luigi's Mansion 64.z64 |
| n64fast | 0.002 | 0.027 | bc8a742ebef6 | 一致 | Super Mario 64 (USA).z64、Ocarina of Time |
| n64animal | 0.003 | 0.010 | d3bfccdbceac | 一致 | Animal Forest (Japan) [T-En by Zoinkity v021210] [i] [n].z64 |
| sms | 2.984 | 0.016 | 266e56a051a4 | 独立 JTAG | 自制条纹测试 |

n64fast 另有 77.311 MHz 中间频档，WNS 0.001 ns，WHS 0.027 ns，摘要 0697e842681c，已按《塞尔达》固定回放验证。该文件在构建目录内沿用 village.pcap.bin 的旧名，归档中明确标为 zelda77.pcap.bin。《动物之森》使用单独的 n64animal，约 76.976 MHz。不要混用。

## 实机记录与边界

- 720p 菜单四个 HP 口均核对到 pixel_raw 13.468 ns。实机返回时检查菜单进程、M720 标识和首帧欠载。除 SMS 外，本轮依据串口、进程和板上计数器，未逐项人工复核 HDMI 音画、手柄、存档或长时间稳定性。
- FC、MD、GBA 的末次显示采样各记录丢帧 1，SFC 为 24，四者欠载及故障计数均为 0。GBC 的显示欠载和故障为 0。部分平台帧计数器会回绕。
- CPS1、CPS1.5、CPS2、CPS3、Neo Geo 的末次显示计数分别为 8233、3231、3964、4209、4198，显示欠载均为 0。CPS1 串口采样一度中断，续接原进程和配置摘要后完成采样及正常返回。
- PSX《合金装备》提交 14100 帧，显示丢帧、欠载均为 0。音频欠载计数从 0 升至 1611 后保持，记录到两次恢复。计数不能换算成可听爆音次数。
- PC-98《Rusty》采样至 3900 帧，显示 3896 帧，音频欠载 0。PC-88 换盘自测退出前采样至 2401 帧，音频欠载 0，但没有非零音频样本。TERM 后音频停、画面继续，欠载增长。核实仅有三张未改动自测盘与三个空自测存档后强制结束自测子进程，父脚本排空显示并恢复菜单。正常软件退出仍待修复。
- Saturn 各自启动后的第 2401 至 3000 帧窗口，Dragon Force 58.45，Guardian Heroes 60.00，Gungriffon 59.92，Panzer Dragoon 57.47，Leynos 2 60.00，Zwei 60.00，Daytona USA 52.24 FPS。仅为开场窗口，未覆盖每款游戏的重负载关卡。
- N64 通用版 Luigi 日志提交 291 帧，Mario 高速版提交 2650 帧，动物之森专版提交 2688 帧，均返回菜单。《塞尔达》4200 帧回放开头 1200 帧有重复，后三段实际更新率为 51.03、50.88、50.39 Hz，未触发回退。
- SMS 自制条纹测试通过独立 JTAG 加载，用户确认红黑条纹、声音和 KEY2 变色，完整断电后回到主菜单。串口确认启动 ID 已更换，菜单进程、M720 硬件标识与 launcher.sha256 均通过。SMS 的范围为独立自测，未验证 SD 游戏加载。

## 时序和剩余风险

全部通过最终约束时序检查。部分目标在第一次布线后有负余量，已由同一构建内的物理优化或指定的生产时钟配置收敛。N64 最小建立余量只有 1 ps，不宜据此超频。日志仍含告警，完整编号随基线记录。

- MD、FC、SFC、GBA 的 clk_IBUF 约束在综合阶段没有解析到对象，实现阶段已核实非专用时钟路由例外生效。板级时钟布局风险仍存在。
- Saturn 报告只读复位属性和未接输入默认拉低，PSX 报告显示 DMA 的异步复位，N64 BD Tcl 有旧设计导出提示。建议后续优先审查复位跨域和时钟例外，再扩大实机覆盖。
- 下一步优先复现 PC-88 软件退出异常和 PSX 音频欠载，随后对 7 份不同配置做逐帧对照及持续运行测试，再决定是否替换 SD 版本。
