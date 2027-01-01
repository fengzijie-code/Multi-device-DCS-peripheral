# AGENTS.md — 新 AI 会话入门口

> 给任何接手此项目的 AI：**先读完本页，再按链接下钻**。本页只做导航 + 关键路径速查，不重复展开。

## 先读这三份（按顺序）

1. **`docs/HANDOFF.md`** — 项目主交接文档：是什么、什么东西能用（别弄坏）、三条数据流架构、关键文件表、**踩过的坑**、调试顺序、用户习惯。**产品开发必读**。
2. **`tacview/tacview-renew/README.md`** — Tacview 21 天试用锚点破案手册（锚点在 `HKCU\Software\Microsoft\MSDP`，伪装成微软组件）+ 4 个工具。
3. **`tacview/tacview-renew/RECORDING.md`** — DCS 遥测/录像两条链路的修复记录（Export.lua 编码级联、Tacview 挂载行）。

遇到「为什么以前这样现在那样」→ 查 `tacview/tacview-renew/DEAD-ENDS.md`（40+ 条碰壁全记录，含方法论）和本机 `.workbuddy/memory/` 下按日期存的日报（2026-12-19.md 是 Tacview 完整破案过程）。

## 一句话架构

**遥测**：DCS → `Export.lua`（Lua 导出，每帧 JSON 行）→ UDP :5010 → `tools/beacon.py` → HTTP `/state` → iPad/手机。
**操纵**：手机/ iPad → HTTP POST `/input` 或 `/cmd` → `beacon.py` → `tools/vjoy_out.py` → vJoy → DCS。
**Tacview 录像**（独立管线）：DCS 内 tacview.dll → `Documents\Tacview\*.zip.acmi`。

## 关键绝对路径（本机，Windows `C:\Users\lenovo`）

| 东西 | 路径 | 注意 |
|---|---|---|
| 已安装的 DCS 导出脚本 | `C:\Users\lenovo\Saved Games\DCS\Scripts\Export.lua` | **不是**仓库里的 `dcs/Export.lua`（仓库那份是 P0 模板）；本机版 **~51.8KB** 是用户长期定制版。**超 60KB 就是又被编码搞坏了**（12/20 Latin-1 型炸到 15MB、12/25 GBK 型吃换行炸到 201KB；dcs.log 症状 `Can't execute Lua file ... unexpected symbol`；用同目录 `Export.lua.bak-golden-20261220` 金版恢复+补一下 dofile 行，详见 RECORDING.md）。末尾**必须**有 `dofile(lfs.writedir()..[[Scripts\TacviewGameExport.lua]])`，删了 Tacview 录像就 0 帧被自动丢弃 |
| Tacview 安装 | `C:\Program Files (x86)\Tacview\Tacview64.exe` v1.9.6.200 | 试用锚点 `HKCU\Software\Microsoft\MSDP`（REG_QWORD 编码值）——重置用 `fix_tacview_demo.bat` |
| Tacview 录像 | `C:\Users\lenovo\Documents\Tacview\Tacview-YYYYMMDD-HHMMSS-DCS-任务名.zip.acmi` | 文件名是飞行**开始**时间；<10 秒会被 Tacview 自动丢弃（`dcs.log` 有 `Discarding` 字样=数据流断） |
| 项目遥测录制 | `tools\record.bat` | 输出 **`tools/tests/fixtures/recording/dcs-*.jsonl`**（v1.1.0 起 tests 挪进 tools/，根目录 `tests/` 已不存在） |
| DCS 日志 | `C:\Users\lenovo\Saved Games\DCS\Logs\dcs.log` | 排查 Tacview/Export 问题第一现场 |
| 取证大文件 | `tacview/tacview-renew/t2.csv`（809MB，**已 gitignore**，仅本机） | ProcMon 抓到的反监控铁证；`.workbuddy/` 下有本轮排查全部脚本（取证用，不提交） |

## 近期大事（别当它们不存在）

- **12/19**：Tacview 试用锚点破案 → `HKCU\Software\Microsoft\MSDP`（伪装微软组件）。此前所有常规/取证扫描全灭，靠静态反汇编 `sub_7f260`（时间 API × 注册表 API 交叉）定位。工具与手册在 `tacview/tacview-renew/`。
- **12/20**：修好两条断掉的遥测链路（Export.lua 15MB 编码级联 → 逐字节还原；补挂 TacviewGameExport.lua → 录像 0 秒问题）。**与试用重置无关**（时间戳可证）。
- **12/31**：C:\PM 清理（t2.csv 入仓库）；补齐 12/20–12/31 积压的 19 个提交（gh api 重放）。

## 协作约定（用户明确要求过，违反会被骂）

- **每次修改必须 commit**；push 前确认用户未提交文件（他常留 PDF/HTML 在工作区），必要时 stash 保护。
- **push 被代理挡 502 时**：`git push` 失败 → 用 **`.workbuddy/push_replay.py`**（逐提交建树/建提交并校验树 SHA，按 `cat-file commit` 原始 author/committer 时区与原始 message 构造以保留原提交 SHA；单次 PATCH ref 后自动把本地 `origin/main`（必要时连同当前分支）对齐到重放结果，无需再 fetch/rebase）。注意：重放只对「线性、本地 origin/main 之后的新提交」有效；远端 ref 有变动时先 fetch。
- 两机型（JF-17 / AH-64D）**视觉参数与数据参数都必须分开**（见 `.workbuddy/memory/MEMORY.md` 详条）。
- 用户风格：凌晨干活、直接、讨厌铺垫。**先证据后动手，别猜**。
- 发版：commit → push → tag → `gh release create` 挂 APK（APK 进 gitignore）。

## 新会话自查清单

1. 读 `docs/HANDOFF.md`（产品）+ 本页（路径）。
2. `git status --short --branch` 看工作区有没有用户未提交的东西 / 本地是否领先远端。
3. 需要历史细节：`.workbuddy/memory/YYYY-MM-DD.md` 日报 + `tacview/tacview-renew/*.md`。
