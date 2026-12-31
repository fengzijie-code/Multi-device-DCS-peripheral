# AH-64D CPG · TEDAC 左右手柄（3D 打印功能复刻版 v0.1）

按你选的 4 项做的第一版：**功能版**（能装真实开关、插电脑当 DCS 控制器）+ **图 46 / 47 全控件复刻**（LHG 14 个控件、RHG 14 个控件一个不少）+ **我出 BOM 和固件** + **通用 FDM（0.4 喷嘴 / PLA·PETG / ≥220×220）**。

> ⚠️ 先看边界：这是 **v0.1 纸面设计**，已在本机用 CadQuery 生成 STL/STEP 并检查几何有效、固件通过语法检查，但**还没有实打、没有上机**。握持外形是按图 46/47 的控件位置做的简化直立壳体（不是 1:1 工业抄数）；扳机机构、帽孔深度是最可能要在试打后调一轮的地方。

预览图（深色线框，由 CadQuery SVG 转出）见 `preview/`：`LHG_front.png`、`RHG_front.png`、`LHG_back.png`、`RHG_back.png`。

---

## 目录结构

```
hardware/tEDAC_grips/
├── README.md            ← 本文件
├── BOM.md               ← 采购清单（电子 + 结构 + 打印件数量）
├── wiring_map.csv       ← 逐信号接线表（MCP 地址 / DIP 引脚 / HID 按钮号 / DCS 建议绑定命令）
├── parts_manifest.json  ← 导出件清单与包围盒
├── cad/
│   ├── tEDAC_grips.py   ← 参数化生成脚本（CadQuery 2.8）——改尺寸只改顶部 CONFIG
│   ├── gen_wiring.py    ← 生成 wiring_map.csv
│   └── render_previews.py
├── stl/  (13 个 STL)    ← 直接进切片软件
├── step/ (11 个 STEP)   ← 给 SolidWorks/Fusion/FreeCAD 改图用
├── preview/             ← 预览 PNG + SVG
└── firmware/
    └── code.py          ← CircuitPython 固件（Pico：4×MCP23017 + ADS1115 → USB HID）
```

## 控制件清单（对照手册图 46 / 47）

**LHG（左手柄）**：IAT/OFS、TADS FOV（W/M/N/Z）、TADS 传感器选择（FLIR/TV/DVO）、WAS（GUN/RKT/MSL/ATA）、STORE/UPDT、FCR 模式（GTM/RMAP/ATM/TPM）、光标 5 向+按下、光标显示器选择、**武器扳机（两段）**、FCR 扫描（S/C）、CUED、LMC、视频录制、CAGE。

**RHG（右手柄）**：FCR 扫描角度（W/M/N/Z）、C-SCOPE、FLIR 极性、LT（A/O/M）、瞄准具选择（HMD/FCR/TADS/LINK）、IAT 极性（W/A/B）、SLAVE、**MAN TRK 拇指摇杆（2 轴模拟）**、DISPLAY ZOOM、LRFD 扳机（两段）、MTT 调升（±）、光标输入、HDD/HOD、导弹步进。

其中 DCS **未实装/无独立命令**的 4 个按钮（视频录制、CAGE、HDD/HOD、RHG 导弹步进）也做了实体和电路，只是 bind 表里标了「—」，留着以后用或空绑。

## 硬件架构（为什么这样接）

```
LHG:  Pico (USB) ── I2C ── MCP23017 0x20 (LHG-A) / 0x21 (LHG-B)   ← LHG 的 32 路开关
RHG:                      MCP23017 0x22 (RHG-A) / 0x23 (RHG-B) + ADS1115 0x48 (MAN TRK X/Y)
                                      │
                        两手之间：4 芯线（3V3 / GND / SDA / SCL，约 25–30 cm）
```

- 所有开关一端接 GND，另一端接 MCP23017 输入（芯片内部 100 k 上拉，固件已开）。
- 3 个 MTS-103 三档拨动开关各用 2 个输入：`A 脚通 = 第 1 档`、`B 脚通 = 第 3 档`、`都不通 = 中间档`（固件虚拟出 3 个按钮：FLIR/TV/DVO、LT 的 A/O/M、IAT 极性的 W/A/B）。
- 两把手柄一共 56 个实体数字信号 + 3 个虚拟中间档 = **59 个 HID 按钮**（描述符里开 64 个，剩 5 个备用），外加 MAN TRK 的 **X/Y 两个 16-bit 轴**（0..4095，居中 2048）。DCS 里会多出一个 64 键 + X/Y 轴的 HID 手柄设备，不用 vJoy 也能用。
- USB 只接 LHG 的 Pico（micro-USB 从背盖底部缺口引出）；RHG 通过 4 芯线取电和 I2C。

## 快速开始（按顺序做）

### 1) 先打测试件 + 买件

- **先打印 `stl/test_coupon.stl`**（约 72×40×7 mm），把你买到的实物开关插进去试：5 向开关、6×6 长柄轻触、M6 拨动开关。松/紧都在 0.2–0.3 mm 内可接受，太紧就改 `cad/tEDAC_grips.py` 顶部 `NAV_BODY / TACT_BODY / TOGGLE_HOLE` 重跑。
- 采购清单见 `BOM.md`。关键选型：**长柄**开关（6×6×9.5 轻触、5 向 6×6×10），否则开关顶到不了面板外面。

### 2) 重新生成（可选）

装了 CadQuery 后：`python cad/tEDAC_grips.py`（约 30–60 s）→ 重写 `stl/`、`step/`、`parts_manifest.json`；改接线表跑 `python cad/gen_wiring.py`。**所有关键尺寸/控件坐标都在脚本顶部 CONFIG 区**。

### 3) 打印

- 材料：外壳/背盖/帽 PLA 或 PETG 都行；**`trigger_module`、`trigger_lever` 建议 PETG**（弹性、耐弯）。层高 0.2，壁 3 圈，填充 25%，不需要支撑。
- 朝向：`body`（控制面贴床、腔体朝上）/ `cover`（平放）/ `RHG_thumb_bezel`（正面贴床）/ 帽类（顶面贴床、开口朝上）已按打印方向导出，直接放进去就行；**`trigger_module` 要在切片里上下翻面**（平板贴床，耳片/弹簧柱朝上）；`trigger_lever` 侧放（转轴孔轴线水平）或在切片里自动摆放，建议开 3–5 mm 裙边（brim）防翘。
- 打印量见 `BOM.md` 的表（外壳 1 对、背盖 1 对、触发器模块 2、扳机 2、拇指座 1、帽共 25 个、测试件 1）。

### 4) 焊电路

1. 每手一块洞洞板（裁 ~36×46 mm），焊 2 个 28P IC 座 + MCP23017。I2C 地址由 A0/A1 决定：
   - LHG 板：`0x20`（A0=0, A1=0）、`0x21`（A0=1, A1=0）
   - RHG 板：`0x22`（A0=0, A1=1）、`0x23`（A0=1, A1=1）
   - 芯片：1 GPB0、8 GPB7、9 VDD(3V3)、10 GND、12 SCL、13 SDA、15 A0、16 A1、17 A2、18 RESET(接 3V3)、21 GPA0…28 GPA7；**RESET 脚接 3V3**（不接会复位导致读不到）。
   - RHG 板再加 ADS1115（ADDR→GND，0x48），SCL/SDA 并联；PSP 摇杆电位器中脚 → AIN0（X）/ AIN1（Y），两端分别接 3V3/GND（按模块引脚来）。
2. 按 `wiring_map.csv` 逐行把信号线焊到对应 `GPAx/GPBx`（表里有 DIP-28 引脚号），每个开关的公共端（5 向开关的 COMMON、6×6 轻触的两只同侧脚、MTS-103 的中间脚）接 GND。
3. Pico 的 GP4=SDA、GP5=SCL；I2C 总线上并 2 个 4.7 kΩ 上拉电阻到 3V3。4 芯线：LHG 的 3V3/GND/GP4/GP5 ↔ RHG 板同网络。Pico 的 3V3 输出供所有芯片/摇杆（负载很小，够用）。

### 5) 装配

1. 5 向开关/长柄轻触开关从**腔体内侧**推进对应套座（壳体前壁背后的方槽），按钮杆从前面板孔伸出，背后少量热熔胶固定。
2. MTS-103 从背面穿出 M6 轴套，正面拧螺母；套上打印的 `cap_toggle_knob`。
3. **触发器**：先把 2 个长柄轻触（扳机开关）压入壳体 (0,38) 与 (0,27) 的套座；把 `trigger_module` 对准前面板，用 2 颗 M3×14 拧进壳内预埋柱（先别拧死）；把 `trigger_lever` 塞进两个耳片之间，穿 M3×25 + 螺母做转轴；把压缩弹簧放到模块小柱与扳机背面弹簧杯之间（试压缩 2–3 mm，长了剪短）；拧紧模块螺丝。**测试：半程应「咔」一下（SW1），到底再「咔」一下（SW2）**——不对就弯一下开关脚/修一下凸台。
4. RHG 拇指杆：PSP 模块从背面塞进 `RHG_thumb_bezel` 的 φ20 孔，杆帽朝前，背面热熔胶固定；整体用 2 颗 M3×14 固定在壳体前面板（对准两个内柱）。
5. **帽**：按 `LHG/RHG` 位置压到对应开关杆上（套到底，必要时一滴胶/一小片双面胶）。帽底有 φ4.5 导向裙边正好进面板孔，防歪。
6. 电路板用双面胶/热熔胶固定在开关座后方的腔体内；Pico 放 LHG 手柄内腔（USB 口朝下），RHG 的 4 芯线从底部走。理好线，盖背盖（每手 6 颗 M3×12），USB 线/4 芯线从背盖底部缺口引出并打胶防拉。

### 6) 烧固件 + DCS 绑定

1. 给 Pico 刷 CircuitPython（官网下载 Pico 的 `.uf2`，按住 BOOTSEL 插 USB 拖进去）；出现 `CIRCUITPY` 盘后，把 `firmware/code.py` 拷到盘根目录并命名为 `code.py`。无需装任何库。
2. **开电源时别碰拇指杆**（固件开机自动取中位 `AUTO_ZERO_ON_BOOT`）。
3. 电脑会出现一个 HID 游戏控制器。DCS → 设置 → 控制 → 航空器选 **AH-64D CPG**：
   - 按钮按 `wiring_map.csv` 最后一列依次绑定（搜索中文命令名即可）。
   - 轴：把设备 **X 轴 → `RHG 手动跟踪控制器 - X轴`，Y 轴 → `RHG 手动跟踪控制器 - Y轴`**；若方向相反在轴调整里勾反转（或改固件 `INVERT_X/INVERT_Y`）。
4. 若在 DCS 里发现按钮全按不动/设备没出现：先看设备管理器有没有该 HID、再查 I2C 是否扫描到 0x20–0x23（CircuitPython 串口 REPL 里 `import busio, board; i2c=busio.I2C(board.GP5, board.GP4); i2c.scan()`）。

## 需要你验证/可能会改一轮的点

1. **开关实测高度**：装好后量一下开关顶比面板高多少 `p`。若和 3.45 mm 差 >0.5 mm，改 `STEM_PROTRUDE = p` 重跑，帽孔深度和扳机凸台会跟着变。
2. **5 向开关方向脚位**：不同厂 K2-6639DP 同类件的 UP/DOWN/LEFT/RIGHT 引脚顺序可能不同；第一次接线前用万用表通断档确认，或在 `firmware/code.py` 的 `BUTTON_MAP` 里换按钮号。
3. **扳机手感**：两段凸台位置（0.70 / 1.90 mm 间隙）和回弹弹簧是按纸面算的，实打后可能要微调（把调整需求告诉我，我改参数重出）。
4. **PSP 摇杆固定**：是按“热熔胶 + φ20 孔 + 压圈”通用的做法，不同批次模块外形会有 1–2 mm 差异；若装不进/晃动，量一下外框尺寸我改 `RHG_thumb_bezel`。
5. 外形目前是**扁平直立壳体**（无掌托弧面/指槽）；v0.2 可以根据你打印后的握感加背部隆起和指槽，不影响内部结构。

## 已做的校验

- 13 个 STL 零件全部 CadQuery 几何有效（单实体、isValid=True），STL 合计约 1.7 MB；另有 11 个 STEP。
- `firmware/code.py` 通过 `py_compile` 语法检查（无硬件在环测试）。
- 预览图已逐张检查（正视 + 背视，LHG/RHG）。
