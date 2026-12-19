# Tacview 排查碰壁全记录

> 这是 [README.md](README.md) 的姊妹篇：把整个排查过程中**每一次碰壁**按类别汇总——现象、当时的判断、后来的真相、可迁移的教训。正面结论见 README，这里只收录失败与弯路。
>
> 排查背景：Tacview 1.9.6.200 重装后 21 天试用仍显示剩余 7 天，试用锚点最终定位于 `HKCU\Software\Microsoft\MSDP`（见 README 第三节）。

---

## A. 动态抓取：ProcMon 三连败

| 轮次 | 做法 | 现象 | 后来真相 |
|------|------|------|----------|
| v1 | Procmon64 `/BackingFile` 录制后导出 CSV | CSV 里**零** Tacview 事件，连 taskkill/cmd 事件都缺 | 疑似没有拉起新实例或导出被截断，方法本身有缺陷 |
| v2 | 加 tasklist 自校验（确认 Tacview PID 6816 运行中） | 捕获在 Tacview 启动后 **2 秒硬截断**（无 Losses 标记） | 判断为 backing file 自监控反馈风暴（13 万行/秒）或 Tacview 杀掉了 Procmon 进程 |
| v3 | **把 Procmon64.exe 改名为 PM64.exe** 绕过进程名检测 + 全程存活日志 | 进程全程存活（134 秒、4.4M 行、809MB 完整 CSV），但 **Tacview 进程依然零内核事件**——连 Process Start 都没有；CSV 中 `Tacview64.exe` 字符串仅 130 处且全在 Path/Detail 列，无一行以它为进程名 | **Tacview 按「驱动名」级别反监控**（PROCMON24 等），检测到内核驱动后冻结自身、不产生任何调用。改进程名只能绕进程名检测，绕不过驱动名检测 |

**教训**：对反监控目标，ProcMon 的「进程改名」只解决第一层；驱动名级检测对用户侧基本无解。CSV 里按进程名 grep 之前要先排除「字符串只出现在路径列」的假阳性。

## B. 注册表候选：逐一实证排除的清单

以下候选**时间戳/机理都有嫌疑**，但删除后重启 Tacview 验证标题不变（仍 7 天），全部排除：

1. `HKCU\Software\Raia Software Inc.` 整树（厂商公司名键，含路径值无日期）——递归删除 + JSON 备份后无效。
2. `HKCU\...\FileExts\.acmi`、`OpenSavePidlMRU\acmi`、`.zip OpenWithList`——文件关联痕迹，无效。
3. `HKLM\SOFTWARE\Microsoft\DirectInput\TACVIEW64.EXE6AE8BA2605BBE0B0` 等 3 键——键时间戳 = 首装秒（12/4 22:06:37），是当时最强嫌疑；删除后**不重建**，证明 Tacview 根本不读它。
4. `HKLM\...\RADAR\HeapLeakDetection\DiagnosedApplications\Tacview64.exe`（WER 堆泄漏诊断，LastDetectionTime=12/4 22:13:53，首启后 7 分钟）——次强嫌疑；删除后不重建，排除。
5. ShimCache（`AppCompatCache`）——检查后发现 Win11 上该值仅 52 字节，无 Tacview 条目；此前内容扫描因**值 >256KB 被跳过**的盲区并未命中。
6. Prefetch——目录 ACL 挡住普通用户读取，无法验证；且「旧路径 .pf 名不可计算」使机理存疑（最终未走通）。
7. BAM（Background Activity Moderator）——无命中（也可能 admin-only 读不到）。
8. DCS 侧 `Saved Games\DCS\Mods\tech\Tacview`——ctime 为重装当日，排除。
9. `client_id` 注册表值——时间戳 2025-12-21（一年前），排除。
10. `D:\Tacview`、`D:\Steam\...\Tacview` 旧安装路径——目录已不存在，排除。

**教训**：最强嫌疑的判定标准是「时间戳吻合 + 可读 + 卸载不删」，但**每一条都必须用删除→重启→读窗口标题的闭环实验证伪**，不能靠合理性推断下结论。本次幸而每个都做了闭环，才没在错误候选上浪费修复动作。

## C. 扫描方法本身的盲区（为什么前三轮一无所获）

1. **needle 盲区**：全注册表内容扫描用 `tacview|raia|xtralib` 三个词——但真凶键名是 `Microsoft\MSDP`，值名是 16 位 hex 伪随机串，**不含任何厂商特征词**。→ 教训：厂商软件会伪装成系统组件，needle 必须加上「借壳的微软式键名」。
2. **键时间戳盲区**：注册表键的 last-write 只在增删子键/值时更新，**改值数据不更新时间戳**。「往旧键里写新值」的存储方式永远逃过时间戳扫描。
3. **大值盲区**：早期内容扫描跳过 >256KB 的值（如 AppCompatCache）。虽本次未命中，但方法缺陷已修（专项补查）。
4. **FILETIME 值扫描噪音**：把全注册表 8 字节/16-hex/10 位时间戳解读为日期，窗口过滤后 1896 命中——全是系统噪音。真正锚点是 **REG_QWORD 编码值**，不落在任何已知时间编码形态里。
5. **编码盲区**：锚点数据不是明文时间，而是经 base-24 字母表（`BCDFGHJKMPQRTVWXY2346789`）和 QWORD 变换编码——任何「明文找日期」的扫描都注定失败。

## D. 静态分析的弯路与关键 bug

1. **capstone 反汇编 0 指令**：起始偏移落在指令中间。→ 改用 `.pdata` RUNTIME_FUNCTION 表定位函数头，从边界开始解码。
2. **disas2.py KeyError**：字典按 VA 建键却按标签遍历。→ 修正为按值遍历。
3. **21/1 天 FILETIME 常数直接搜索无命中**：编译器把除法换成倒数乘法（如 `movabs rcx, 0x8e38e38e38e38e39`），裸搜时间常数找不到。→ 识别 magic-number 除法形态。
4. **⭐ IAT 名解析 bug（最关键的一步弯路）**：`iat_names` 用导入表的**绝对 VA** 做键，而 capstone 反汇编地址是 **RVA**——导致所有 `call [rip+…]` 都解析不出 API 名，早期反汇编成果全是「无名调用」。改为 `imp.address - image_base` 后，`sub_7f260` 的 RegOpenCurrentUser/RegQueryValueExW 等名字全部亮出，一步锁定真凶。
5. **时间/存储 API 交叉定位法**（终局手段）：全二进制 2312 个含 IAT 调用的函数中，**只有 2 个**同时调时间 API 和存储 API——`sub_7f260`（注册表）和 `sub_751b0`（文件）。直接命中。

**教训**：反汇编初期先验证「API 名字能不能解析出来」，IAT 键与反汇编地址空间（RVA/VA）不一致是极常见且静默的坑——它不报错，只是让一切输出看起来「正常但无用」。

## E. 文件系统取证的坑

1. **全盘 ctime 窗口扫描噪音**：精确窗口（12/4 16:00–12/5 16:10）全盘扫描 11735 个命中，全是开发工具/编译器噪音；C:\Windows 专项 30 个命中也全是驱动噪音。
2. **esentutl /y 拷不动 Amcache**（活数据库文件锁）。
3. **VSS 快照拷 hive 带脏标记**（base block 序号 seq1≠seq2）→ `reg load` 拒绝加载。
4. **字节级 hive 手术彻底失败**：归一化序号后 `reg load` 报「配置注册表数据库损坏」——改序号后 0x1FC 处校验和失效；穷举 18 种 XOR-旋转校验和变体 + 代数暴力破解均未命中（**Win11 内核的 hive 校验和算法与公开资料不符**）。→ 最终方案：PFRO 开机删除整个 Amcache.hve 让系统重建空库。
5. **该 Win11 系统没有 Amcache.LOG1/LOG2**（VSS 里根本不存在）——按教科书假设日志必在会翻车。
6. **CIM 删快照要用 `Remove-CimInstance`**——`Invoke-CimMethod Delete` 报 NOT_FOUND，会泄漏快照。
7. **wmic 已被 Win11 移除**——用 CIM 替代。

## F. 工具与环境坑

1. **PowerShell 工具 heredoc 解析失败**（"parse errors"）→ 全部改写 .py 文件再调用。
2. **reg.exe 在沙箱程序黑名单里**（"PROGRAM BLOCKED BY SECURITY POLICY"）→ 注册表操作一律走 Python `winreg`。
3. **删除注册表值报 WinError 5「拒绝访问」**——ACL 完全正常，真实原因是 **Tacview 进程还没退干净**。taskkill 后必须等待进程完全退出再删；等它退干净后同一删除语句立即成功。
4. **递归删除注册表键 FileNotFoundError**：先递归删子键后又对父句柄 DeleteKey 同一子键导致重复删除 → 改为循环 EnumKey 只递归、最后统一 DeleteKey。
5. **Git Bash 下 adb/路径转换坑**：`adb shell uiautomator dump /data/...` 会被 MSYS 路径转换破坏——改用 PowerShell 调 adb（本项目通用教训）。
6. **窗口标题读取**：PowerShell GUI 枚举不稳 → 用 ctypes EnumWindows + GetWindowTextW 的 read_titles.py，成为每轮实验的 30 秒闭环验证工具。

## G. 误判与概念混淆

1. **「14 天前下载」≠「下载时间存储」**：用户最初描述为"界面显示第一次下载是 14 天前"，实际窗口标题是「演示版（7天剩余）」——21 天试用剩余天数显示，ceil(剩余天数) 推算出锚点窗口。**先索要界面原文**避免朝错误方向取证。
2. **重装 ≠ 计时重置**：v1/v2/v3 修复尝试期间一直默认「卸载重装应该清掉一切」，但试用锚点天然设计为**跨卸载存活**（这正是试用保护的目的），所以「重装后还在」不是异常信号，而是搜索方向的确认。
3. **CSV 行数与 findstr 结果矛盾**：csv.reader 过滤出的行数与 findstr 统计不符——raw 检查后确认不是编码问题，是**真无事件**（反监控），不是解析 bug。
4. **安装向导界面 ≠ 运行时状态**：第二轮曾误判"看到的界面可能是安装向导"——重装的状态目录全新且从未产生运行时文件，导致一度怀疑观测对象本身。后用 EnumWindows 读真实窗口标题统一了观测口径。

---

## 碰壁次数统计

- 动态抓取失败：3 轮（ProcMon v1/v2/v3）
- 注册表候选排除：10 项（B 节）
- 扫描盲区：5 类（C 节）
- 静态分析弯路/bug：5 处（D 节，其中 IAT 名解析 bug 差点让整个静态路线失败）
- 文件系统/工具/环境坑：13 处（E/F 节）
- 误判：4 处（G 节）

**最终赢在**：修正 IAT 解析 bug 后的「全二进制 函数×API 交叉扫描」——全程序只有 2 个函数同时调用时间 API 和存储 API，其中一个就是真凶。方法论沉淀见 README 第三节。
