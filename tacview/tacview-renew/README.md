# Tacview 试用重置与残留清理手册

> 取证与修复工具集 —— 记录了 2026-12 Tacview 试用计时谜案的全过程、结论与可复用工具。
>
> **适用版本**：Tacview **1.9.6.200**（ProductVersion/FileVersion 均为 1.9.6.200，对应安装包 `Tacview196Setup(1).exe`）。本手册的全部结论（MSDP 键、反汇编偏移、反监控行为）均针对此版本实测；其他版本不保证一致。

---

## 一、这套工具是干什么的

2026-12 月，Tacview 重装后试用计时**没有**归零（21 天试用显示只剩 7 天），且官方卸载程序留下了大量取证残留（注册表、Amcache、Steam 日志、防火墙规则等）。为解决这两个问题，先后产出 4 个工具：

| 工具 | 用途 | 需要管理员？ |
|------|------|:---:|
| `fix_tacview_demo.bat` | **重置 21 天试用计时**（已实证有效） | ❌ 不需要 |
| `clean_tacview_remnants.bat` | 卸载后全盘清理 Tacview 残留 | ✅ 需要 |
| `clean_steam_traces.py` | 清理 Steam 日志/配置中的游玩痕迹 | ❌ 不需要（但 Steam 必须完全退出） |
| `trace_tacview.bat` | 取证调试工具：ProcMon 全程抓取 Tacview 内核调用 | ✅ 需要 |

**日常只需要第一个。** 后三个是清理取证残留和排查问题用的。

---

## 二、快速上手

### 场景 1：试用倒计时异常 / 想重置 21 天试用

双击运行 `fix_tacview_demo.bat`（普通权限即可）：

1. 自动关闭 Tacview 进程；
2. 删除试用锚点所在的注册表键 `HKCU\Software\Microsoft\MSDP`；
3. 重新启动 Tacview，标题栏应显示 **「演示版（21天剩余）」**。

### 场景 2：卸载 Tacview 后想清干净痕迹

以管理员身份运行 `clean_tacview_remnants.bat`，它会依次清理：

- 防火墙规则 ×4（Tacview 的入站/出站规则）
- 「最近使用」的 .lnk 快捷方式记录
- Windows 跳表（Jump List）
- MuiCache 注册表缓存条目
- Amcache 应用清单存根（通过开机删除重建整个数据库，见下方原理说明）
- `%TEMP%\Tacview\` 调试日志

**重启一次电脑生效。**

### 场景 3：清理 Steam 里的游玩痕迹

先**完全退出 Steam**（运行中的 Steam 会锁定文件），然后：

```
python clean_steam_traces.py [Steam安装目录]
```

默认针对 `D:\Steam`。脚本幂等可重跑，清理内容：

- `logs\*.txt`：逐行剥离 AppID 1174860 / Tacview 相关行
- `config.vdf`：删除空的 `"1174860"{}` 块
- `localconfig.vdf`：删除游玩时长块、语言设置行、appticket 行，并中和 UI 状态 JSON 里的 AppID

### 场景 4（排查用）：抓 Tacview 的内核调用

管理员运行 `trace_tacview.bat`。结果输出到 `C:\PM\run3.log` 与 `C:\PM\t2.csv`。

> ⚠️ **已知限制**：Tacview 有反监控能力——检测到 ProcMon 的内核驱动（PROCMON24）后会**冻结自身**，全程不产生任何内核调用。改名为 `PM64.exe` 只能绕过进程名检测，绕不过驱动名检测。此工具用于取证记录，**不要指望能抓到它的注册表/文件读取行为**。

---

## 三、核心破案记录：试用锚点藏在哪里

### 结论

Tacview 的 21 天试用起点（锚点）存储在：

```
HKCU\Software\Microsoft\MSDP
  C6888AE9DE9CEFA9 : REG_QWORD (编码后的试用起点时间)
```

**关键点：这是伪装。** `MSDP` 是一个看似微软组件的键名，值名是 16 位十六进制伪随机串（由机器信息派生，每台机器固定；本机为 `C6888AE9DE9CEFA9`），实际由 XtraLib（Tacview 的引擎库）读写。反汇编可见的证据：

- `sub_7f260` 打开 `Software/Microsoft/MSDP`（`/` 会被转成 `\`）
- 值名通过格式串 `"{0,016:X}"` 生成
- 数据编码使用 Windows 产品密钥的 base-24 字母表 `BCDFGHJKMPQRTVWXY2346789`

删除键值后重启，Tacview 会用「当前时间」重建锚点 → 试用重新开始。

### 排查过程（为什么之前一直找不到）

1. **静态扫描全灭**：全注册表内容扫描（needle：`tacview|raia|xtralib`）、全注册表键时间戳扫描、全注册表 FILETIME 值扫描、全盘文件创建时间窗口扫描（精确到锚点区间 12/4 16:00–12/5 16:10）——全部只命中系统噪音。逐一实证排除的候选：`HKCU\Software\Raia Software Inc.`（厂商公司名键）、DirectInput 键（时间戳=首装秒）、WER RADAR 键、FileExts/OpenSavePidlMRU、DCS mod 目录、安装目录 ctime、Amcache、ShimCache、Prefetch 等。
2. **动态抓取被反监控堵死**：ProcMon v1/v2/v3 三轮尝试——改名绕进程名检测后进程存活、捕获全程 134 秒 4.4M 行，但 **Tacview 进程零内核事件**（连 Process Start 都没有）。实锤按驱动名级反监控。
3. **静态反汇编破案**：`.pdata` 解析 13838 个函数边界 → rip 相对寻址定位 `Demo ({0} days left)` 字符串唯一引用 → 反汇编所在函数（0x318a0-0x333db）→ **修正 IAT 地址解析 bug（RVA vs 绝对 VA）后 API 名字全部亮出** → 全二进制「函数 × API」交叉扫描，全程序只有 `sub_7f260` 同时调用时间 API 与注册表 API → 它打开的就是 MSDP 键。

### 经验教训（可迁移）

> 每一次碰壁的完整记录（含 ProcMon 三连败、10 项注册表候选排除、5 类扫描盲区、IAT 解析 bug 等 40+ 条弯路）见 [DEAD-ENDS.md](DEAD-ENDS.md)。

- **厂商软件会把数据伪装成系统组件**。扫注册表时 needle 除了产品名/公司名，还要考虑微软式键名（如 `Microsoft\MSDP`、`Microsoft\RADAR` 这类"借壳"位置）。
- **注册表键的 last-write 时间戳不反映值数据的修改**，时间戳扫描会漏掉"往旧键里写新值"的存储方式。
- **反监控软件的策略是「检测到驱动/进程名后冻结」**，ProcMon 对这类目标不可用；静态反汇编（字符串 xref → 函数边界 → IAT 名修正 → 时间/存储 API 交叉定位）是有效替代路线。
- 字节级修改内核校验的活 hive（Amcache.hve）不可行，校验和算法与公开资料不符；**「开机删除整个库让系统重建」才是可靠路线**（`clean_tacview_remnants.bat` 采用的就是这个方案）。

---

## 四、文件明细

```
tacview/tacview-renew/
├── README.md                     ← 本手册
├── RECORDING.md                  ← DCS 遥测/录像记录链路排查与修复记录（Export.lua 级联损坏 + Tacview 挂载缺失）
├── DEAD-ENDS.md                  ← 碰壁全记录（40+ 条弯路）
├── fix_tacview_demo.bat          v3 重置试用计时（普通权限，双击即用）
├── clean_tacview_remnants.bat    卸载残留全盘清理（管理员 + 重启）
├── clean_steam_traces.py         Steam 日志/配置痕迹清理（latin-1 字节安全）
└── trace_tacview.bat             v3 ProcMon 取证抓取（管理员；受反监控限制）
```

`trace_tacview.bat` 需要 Procmon64.exe，默认从仓库 `tools/Procmon64.exe`（或工作目录 `.workbuddy/Procmon64.exe`）复制到 `C:\PM\` 后改名运行——改名是为了绕过对 "Procmon" 进程名的检测。

---

## 五、注意事项

- `fix_tacview_demo.bat` 运行前**必须完全退出 Tacview**（脚本会自动 taskkill，并等 2 秒）；进程未退干净时删注册表值会报「拒绝访问」。
- 试用重置会同时清除 Tacview 的其他 MSDP 存储项（本机上只有试用锚点一项，无副作用）。
- Amcache 重建方案会让系统应用清单短暂空白，Windows 会在后台几天内自动重新收集，无功能影响。
- 本仓库交付物是 Windows 桌面工具；`.workbuddy/` 下的取证脚本（reg_sweep.py、keytime_sweep.py、disas*.py 等）是排查过程中的临时产物，未纳入版本管理。
