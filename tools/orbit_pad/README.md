# Orbit Control · Tiny Zynq JTAG 输入台

双击 [Orbit-Control.cmd](../Orbit-Control.cmd) 启动。默认使用 XC7Z010 和主菜单配置。Windows 已验证 Python 3.11 与 3.13，需安装 Python、Tk、Vivado XSDB 与本地 hw_server。主仓需拉齐 shared/homebrew、platforms/pc88、platforms/native 三个子模块。将 RETRO_XSDB 指向自己的 xsdb.bat 可覆盖开发机路径。

## 给一款游戏配置手柄

1. 在左侧选「Orbit 主菜单」，点击「实时控制」。W/S/A/D 或方向键移动，Enter 确认，Esc 返回。窗口保持前台。
2. HDMI 进入游戏后，选平台或原生游戏。以 Saturn 为例，J / K / L 对应 A / B / C，U / I / O 对应 X / Y / Z，Q / E 为 L / R，1 或 Enter 为 Start。
3. 点「另存为游戏配置」，输入自定义名称。副本独立保存按键、摇杆参数、连发和宏。切回主菜单前后，Ctrl+F2 在菜单和最近使用的游戏方案间切换。此键只改 PC 端方案，板上退出游戏仍用 KEY1。
4. 「按键映射」中单击键鼠列或 Xbox 列，按目标键替换该列。Shift 加单击追加备用键，右键清空。鼠标按钮在右上监听提示处点击。橙色行表示共用按键。单击连发列依次为 4、6、8、10、12 Hz 和关闭。
5. 回到「实时控制」。右侧列表高亮的是映射后动作，中间手柄显示物理 Xbox 输入。视图下方显示当前动作和传输字，右上角显示芯片、累计回执和 XSDB 平滑往返延时。

## Nintendo DS 双屏

在板上选择 **15 · Nintendo DS**，打开 SD 游戏库。选定 .nds 文件后再确认「启动所选游戏」。在 Orbit Control 的左侧选择 Nintendo DS，实时页中央的 4∶3 网格与 HDMI 下屏坐标一一对应，游戏画面在 HDMI 上。

| 动作 | 键鼠 | Xbox |
|---|---|---|
| 移动 | WASD 或方向键 | 十字键或左摇杆 |
| A / B / X / Y | J / K / L / I | A / B / X / Y |
| L / R | Q / E | LB / RB |
| Start / Select | Enter 或 1 / 退格或 Tab | Menu / View |
| 触控 | 在网格内按下并拖动鼠标左键，空格可在上次位置落笔 | 右摇杆移动光标，按住 RT 落笔 |

切走实时页或窗口失焦会抬笔并松键。Ctrl+F2 在菜单与上次游戏配置之间切换。板上 KEY1 保存现有卡带存档并返回菜单，游戏内仍须按游戏规则存盘。触控落笔动作可以改键，宏不记录笔迹。在菜单启动时可用 `python -B tools/orbit_pad/studio.py --profile menu --last-game nds` 预置切换目标。

## 录制组合

以游戏内双击向右为例，先选 Saturn 并建立副本。在「宏序列」点录制，按两次 D，每次都松开，再点结束。也可以手工添加三步。

| 时间 | 动作 |
|---:|---|
| 70 ms | 右 |
| 60 ms | 不选动作，作为松键间隔 |
| 70 ms | 右 |

设置触发键（如 F6），重复一次，保存后切回实时页再按 F6。触发键只在按下沿启动，优先于同键普通动作。新宏会接替旧宏，手动按键仍可叠加，相反方向同时按下时互相抵消。Ctrl+F8 立即停止。每个方案至多 32 个宏，每个最多 96 步，每步 30–5000 ms，重复 1–20 次，总计不超过 60 秒。按键录制只记录数字动作，摇杆轨迹与鼠标位移不录制。步长使用 PC 计时，短步骤会受系统调度、链路延迟和游戏采样周期影响。

## 设备与协议

| 配置 | 通路 | 使用方法 |
|---|---|---|
| 主菜单、PSX、PSP、Saturn、N64、MD、SFC、FC、GBA、GBC、CPS-1/1.5、CPS-2、CPS-3、Neo Geo | P，16 位数字手柄 | 左摇杆转方向，右摇杆方向可绑定数字键。街机 Tab / View 投币 |
| Nintendo DS | D，单个 32 位字 | 数字键 0–11 位。落笔标记 0xD000，X 为 16–23 位，Y 为 24–31 位。抬笔清空标记和坐标 |
| PC-88、PC-98 | K，16 个 32 位按键字和更新序号 | PC-88 可按住 F11 或 F12 再按左右方向选盘 |
| Doom、Heretic、Hexen、Quake、Descent I / II | F，序号、数字键、双摇杆、相对鼠标、会话和校验 | F1 或点手柄图捕获鼠标，F1 释放。Esc 释放并向游戏发送菜单键 |

选择方案为手动操作。Xbox 使用 XInput，支持自动发现或指定第 1 到 4 号手柄中的一只。摇杆死区、左右交换、垂直反转及鼠标速度按方案保存。编辑、切页、失焦或手柄断开时停止转发并请求松键。如果 PC 和板卡之间的物理连接已中断，松键信号可能无法送达。连接回执只表示 XSDB 完成命令，不能代替游戏端响应验证。

在「摇杆与鼠标」中切换板型前先断开连接。只允许单一匹配的芯片。窗口只发送输入邮箱数据，不烧写位流。与旧版控制器互斥，若提示 JTAG occupied 请关闭另一个控制器再重连。

## 配置文件与离线调试

默认位置为 `%LOCALAPPDATA%\TinyZynq\Orbit\profiles.json`。Microsoft Store Python 可能重定向此路径，建议用界面的导出与导入按钮交换单份 JSON 方案。导入会校验动作和时长，不支持脚本。导入时请用新名称。恢复默认会保留该方案的宏。

在主仓根目录运行以下命令。第一条仅开离线窗口，第二条模拟测试输入协议且不会访问板卡，第三条连接现有 7010 游戏。

```powershell
python -B tools/orbit_pad/studio.py --offline --profile quake
python -B tools/orbit_pad/tests.py --gui --xsdb
python -B tools/orbit_pad/studio.py --board 7010 --profile saturn
```

参见 [板卡配置与离线验证](../boards/README.md)。
