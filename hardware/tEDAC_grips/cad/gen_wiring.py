"""Generate wiring_map.csv from the same signal table as the firmware."""
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# hand, control, component, chip_addr, port, bit, hid_btn, dcs_command, note
SIGS = [
    # ---------------- LHG / MCP 0x20 (chip 0) ----------------
    ("LHG", "IAT/OFS 开关 → IAT", "5向开关 UP", "0x20", "GPA0", 0, "1", "LHG 图像自动跟踪/偏置开关 - IAT/中立", ""),
    ("LHG", "IAT/OFS 开关 → OFS", "5向开关 DOWN", "0x20", "GPA1", 1, "2", "LHG 图像自动跟踪/偏置开关 - OFS/中立", ""),
    ("LHG", "TADS FOV → W 宽", "5向开关 RIGHT", "0x20", "GPA2", 2, "3", "LHG TADS FOV 开关 - W (宽)", ""),
    ("LHG", "TADS FOV → M 中", "5向开关 DOWN", "0x20", "GPA3", 3, "4", "LHG TADS FOV 开关 - M (中)", ""),
    ("LHG", "TADS FOV → N 窄", "5向开关 LEFT", "0x20", "GPA4", 4, "5", "LHG TADS FOV 开关 - N (窄)", ""),
    ("LHG", "TADS FOV → Z 放大", "5向开关 UP", "0x20", "GPA5", 5, "6", "LHG TADS FOV 开关 - Z (放大)", ""),
    ("LHG", "视频录制按钮", "6x6 轻触", "0x20", "GPA6", 6, "7", "—（DCS 未实装）", "留空可装装饰盖"),
    ("LHG", "TADS 传感器选择 → FLIR", "MTS-103 拨 A 脚", "0x20", "GPA7", 7, "8", "LHG TADS 传感器选择开关 - FLIR", "三档：A=FLIR / 中=TV / B=DVO（固件虚拟 8/9/10）"),
    ("LHG", "WAS → GUN 机炮", "5向开关 UP", "0x20", "GPB0", 8, "11", "LHG 武器动作 (WAS) 开关 - G (机炮)", ""),
    ("LHG", "WAS → RKT 火箭弹", "5向开关 LEFT", "0x20", "GPB1", 9, "12", "LHG 武器动作 (WAS) 开关 - R (火箭弹)", ""),
    ("LHG", "WAS → MSL 导弹", "5向开关 RIGHT", "0x20", "GPB2", 10, "13", "LHG 武器动作 (WAS) 开关 - M (导弹)", ""),
    ("LHG", "WAS → ATA 空对空", "5向开关 DOWN", "0x20", "GPB3", 11, "14", "LHG 武器动作 (WAS) 开关 - A (空对空)", ""),
    ("LHG", "STORE/UPDT → STORE", "5向开关 UP", "0x20", "GPB4", 12, "15", "LHG 存储/更新开关 - STORE/中立", ""),
    ("LHG", "STORE/UPDT → UPDT", "5向开关 DOWN", "0x20", "GPB5", 13, "16", "LHG 存储/更新开关 - UPDT/中立", "DCS 未实装"),
    ("LHG", "FCR 模式 → GTM", "5向开关 UP", "0x20", "GPB6", 14, "17", "LHG 火控雷达模式开关 - GMT (地面目标瞄准模式)", ""),
    ("LHG", "FCR 模式 → RMAP", "5向开关 RIGHT", "0x20", "GPB7", 15, "18", "LHG 火控雷达模式开关 - RMAP (雷达地图)", ""),
    # ---------------- LHG / MCP 0x21 (chip 1) ----------------
    ("LHG", "FCR 模式 → ATM", "5向开关 DOWN", "0x21", "GPA0", 0, "19", "LHG 火控雷达模式开关 - AMT (空中目标瞄准模式)", "DCS 中文导出写作 AMT"),
    ("LHG", "FCR 模式 → TPM", "5向开关 LEFT", "0x21", "GPA1", 1, "20", "LHG 火控雷达模式开关 - TPM (地形剖面模式)", ""),
    ("LHG", "光标控制器 → 上", "5向开关 UP", "0x21", "GPA2", 2, "21", "LHG 光标 - 上", ""),
    ("LHG", "光标控制器 → 下", "5向开关 DOWN", "0x21", "GPA3", 3, "22", "LHG 光标 - 下", ""),
    ("LHG", "光标控制器 → 左", "5向开关 LEFT", "0x21", "GPA4", 4, "23", "LHG 光标 - 左", ""),
    ("LHG", "光标控制器 → 右", "5向开关 RIGHT", "0x21", "GPA5", 5, "24", "LHG 光标 - 右", ""),
    ("LHG", "光标控制器 → 按下", "5向开关 CENTER", "0x21", "GPA6", 6, "25", "LHG 光标输入扳机", ""),
    ("LHG", "光标显示器选择 (L/R)", "6x6 轻触", "0x21", "GPA7", 7, "26", "LHG 光标显示器选择 (L/R) 按钮", ""),
    ("LHG", "武器扳机 → 第一段", "长柄轻触 6x6x9.5", "0x21", "GPB0", 8, "27", "LHG 武器扳机开关 - 第一段", "触发模块内 SW1 (y=38)"),
    ("LHG", "武器扳机 → 第二段", "长柄轻触 6x6x9.5", "0x21", "GPB1", 9, "28", "LHG 武器扳机开关 - 第二段", "触发模块内 SW2 (y=27)"),
    ("LHG", "FCR 扫描 → S 单次", "5向开关 UP", "0x21", "GPB2", 10, "29", "LHG 火控雷达扫描开关 - S (单次)/中立", ""),
    ("LHG", "FCR 扫描 → C 连续", "5向开关 DOWN", "0x21", "GPB3", 11, "30", "LHG 火控雷达扫描开关 - C (连续)/中立", ""),
    ("LHG", "CUED 搜索按钮", "6x6 轻触", "0x21", "GPB4", 12, "31", "LHG 反应搜索按钮", ""),
    ("LHG", "LMC 按钮", "6x6 轻触", "0x21", "GPB5", 13, "32", "LHG 线性运动补偿 (LMC) 按钮", ""),
    ("LHG", "CAGE 按钮", "6x6 轻触", "0x21", "GPB6", 14, "33", "—（DCS no function）", "留空可装装饰盖"),
    ("LHG", "TADS 传感器选择 → DVO", "MTS-103 拨 B 脚", "0x21", "GPB7", 15, "10", "LHG TADS 传感器选择开关 - DVO", "与 0x20 GPA7 组成三档；中间=TV(9)"),
    # ---------------- RHG / MCP 0x22 (chip 2) ----------------
    ("RHG", "FCR 扫描角度 → W", "5向开关 RIGHT", "0x22", "GPA0", 0, "34", "RHG 火控雷达扫描角度开关 - W (宽)", ""),
    ("RHG", "FCR 扫描角度 → M", "5向开关 DOWN", "0x22", "GPA1", 1, "35", "RHG 火控雷达扫描角度开关 - M (中等)", ""),
    ("RHG", "FCR 扫描角度 → N", "5向开关 LEFT", "0x22", "GPA2", 2, "36", "RHG 火控雷达扫描角度开关 - N (窄)", ""),
    ("RHG", "FCR 扫描角度 → Z", "5向开关 UP", "0x22", "GPA3", 3, "37", "RHG 火控雷达扫描角度开关 - Z (放大)", ""),
    ("RHG", "C-Scope 按钮", "6x6 轻触", "0x22", "GPA4", 4, "38", "RHG C显按钮", ""),
    ("RHG", "FLIR 极性按钮", "6x6 轻触", "0x22", "GPA5", 5, "39", "RHG FLIR 极性按钮", ""),
    ("RHG", "LT 开关 → A 自动", "MTS-103 拨 A 脚", "0x22", "GPA6", 6, "40", "RHG 激光跟踪器模式 (LT) 开关 - A (自动)", "三档：A=A / 中=O(41) / B=M(42)"),
    ("RHG", "LT 开关 → M 手动", "MTS-103 拨 B 脚", "0x22", "GPA7", 7, "42", "RHG 激光跟踪器模式 (LT) 开关 - M (手动)", ""),
    ("RHG", "瞄准具选择 → HMD", "5向开关 UP", "0x22", "GPB0", 8, "43", "RHG 瞄准具选择开关 - HMD", ""),
    ("RHG", "瞄准具选择 → FCR", "5向开关 LEFT", "0x22", "GPB1", 9, "44", "RHG 瞄准具选择开关 - FCR", ""),
    ("RHG", "瞄准具选择 → TADS", "5向开关 RIGHT", "0x22", "GPB2", 10, "45", "RHG 瞄准具选择开关 - TADS", ""),
    ("RHG", "瞄准具选择 → LINK", "5向开关 DOWN", "0x22", "GPB3", 11, "46", "RHG 瞄准具选择开关 - LINK", ""),
    ("RHG", "IAT 极性 → W 白", "MTS-103 拨 A 脚", "0x22", "GPB4", 12, "47", "RHG 图像自动跟踪 (IAT) 极性开关 - W (白)", "三档：A=W / 中=A(48) / B=B"),
    ("RHG", "IAT 极性 → B 黑", "MTS-103 拨 B 脚", "0x22", "GPB5", 13, "49", "RHG 图像自动跟踪 (IAT) 极性开关 - B (黑)", ""),
    ("RHG", "瞄准具隶属 (SLAVE) 按钮", "6x6 轻触", "0x22", "GPB6", 14, "50", "RHG 瞄准具隶属按钮", ""),
    ("RHG", "MAN TRK 摇杆按压", "PSP 摇杆自带按压", "0x22", "GPB7", 15, "51", "—（DCS 无独立命令）", "可空置"),
    # ---------------- RHG / MCP 0x23 (chip 3) ----------------
    ("RHG", "FCR 放大 (DISPLAY ZOOM) 按钮", "6x6 轻触", "0x23", "GPA0", 0, "52", "RHG 火控雷达放大按钮", ""),
    ("RHG", "LRFD 扳机 → 第一段", "长柄轻触 6x6x9.5", "0x23", "GPA1", 1, "53", "RHG LRFD 扳机 - 第一段", "触发模块内 SW1 (y=38)"),
    ("RHG", "LRFD 扳机 → 第二段", "长柄轻触 6x6x9.5", "0x23", "GPA2", 2, "54", "RHG LRFD 扳机 - 第二段", "触发模块内 SW2 (y=27)"),
    ("RHG", "MTT 调升 → 向前", "5向开关 UP", "0x23", "GPA3", 3, "55", "RHG 多目标跟踪调升开关 - 向前/中立", ""),
    ("RHG", "MTT 调升 → 向后", "5向开关 DOWN", "0x23", "GPA4", 4, "56", "RHG 多目标跟踪调升开关 - 向后/中立", ""),
    ("RHG", "光标输入按钮", "6x6 轻触", "0x23", "GPA5", 5, "57", "RHG 光标输入按钮", ""),
    ("RHG", "HDD/HOD 按钮", "6x6 轻触", "0x23", "GPA6", 6, "58", "RHG HDD/HOD 选择按钮", "DCS 有可绑命令，但模组 clickabledata 标注 currently not used"),
    ("RHG", "导弹步进按钮", "6x6 轻触", "0x23", "GPA7", 7, "59", "—（DCS 未实装 RHG 侧；总距杆上有同名命令）", "可空置或自行映射到总距的导弹步进"),
]

# MCP23017 pin numbers for GPA0..7 / GPB0..7 (DIP-28)
GPA_PINS = [21, 22, 23, 24, 25, 26, 27, 28]
GPB_PINS = [1, 2, 3, 4, 5, 6, 7, 8]


def pin_of(port):
    base = GPA_PINS if port.startswith("GPA") else GPB_PINS
    return base[int(port[-1])]


def main():
    rows = []
    for hand, ctrl, comp, addr, port, bit, btn, dcs, note in SIGS:
        rows.append({
            "手柄": hand, "控件": ctrl, "物理元件": comp, "MCP地址": addr,
            "端口": port, "芯片引脚(DIP28)": pin_of(port), "HID按钮号": btn,
            "DCS建议绑定命令(AH-64D CPG)": dcs, "备注": note,
        })
    # analog rows
    rows.append({"手柄": "RHG", "控件": "MAN TRK 拇指杆 X轴", "物理元件": "PSP 摇杆 X 电位器",
                 "MCP地址": "ADS1115 0x48", "端口": "AIN0", "芯片引脚(DIP28)": "模块脚 AIN0", "HID按钮号": "X轴(0..4095 居中2048)",
                 "DCS建议绑定命令(AH-64D CPG)": "RHG 手动跟踪控制器 - X轴", "备注": "ADS1115 VDD=3V3, GND; I2C SDA/SCL 共用"})
    rows.append({"手柄": "RHG", "控件": "MAN TRK 拇指杆 Y轴", "物理元件": "PSP 摇杆 Y 电位器",
                 "MCP地址": "ADS1115 0x48", "端口": "AIN1", "芯片引脚(DIP28)": "模块脚 AIN1", "HID按钮号": "Y轴(0..4095 居中2048)",
                 "DCS建议绑定命令(AH-64D CPG)": "RHG 手动跟踪控制器 - Y轴", "备注": "ADS1115 VDD=3V3, GND; I2C SDA/SCL 共用"})

    # virtual centre positions of the three 3-position switches
    rows.append({"手柄": "LHG", "控件": "TADS 传感器选择 → TV（中间档）", "物理元件": "MTS-103 两侧都不通", "MCP地址": "—(固件虚拟)", "端口": "0x20.GPA7 + 0x21.GPB7", "芯片引脚(DIP28)": "—", "HID按钮号": "9", "DCS建议绑定命令(AH-64D CPG)": "LHG TADS 传感器选择开关 - TV", "备注": "两脚都断 = 中间档"})
    rows.append({"手柄": "RHG", "控件": "LT 开关 → O 关闭（中间档）", "物理元件": "MTS-103 两侧都不通", "MCP地址": "—(固件虚拟)", "端口": "0x22.GPA6 + 0x22.GPA7", "芯片引脚(DIP28)": "—", "HID按钮号": "41", "DCS建议绑定命令(AH-64D CPG)": "RHG 激光跟踪器模式 (LT) 开关 - O (关闭)", "备注": "两脚都断 = 中间档"})
    rows.append({"手柄": "RHG", "控件": "IAT 极性 → A 自动（中间档）", "物理元件": "MTS-103 两侧都不通", "MCP地址": "—(固件虚拟)", "端口": "0x22.GPB4 + 0x22.GPB5", "芯片引脚(DIP28)": "—", "HID按钮号": "48", "DCS建议绑定命令(AH-64D CPG)": "RHG 图像自动跟踪 (IAT) 极性开关 - A (自动)", "备注": "两脚都断 = 中间档"})

    csv_path = os.path.join(ROOT, "wiring_map.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print("wrote", csv_path, len(rows), "rows")
    # quick sanity: duplicates
    btns = [r["HID按钮号"] for r in rows if r["HID按钮号"].isdigit()]
    assert len(btns) == len(set(btns)), "duplicate HID button numbers"
    print("unique HID buttons:", len(btns), "max:", max(int(b) for b in btns))


if __name__ == "__main__":
    main()
