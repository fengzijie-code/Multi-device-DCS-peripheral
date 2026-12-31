# DCS 遥测/录像记录链路排查与修复记录

> 2026-12-20 凌晨排查：用户飞行后"任何遥测数据都没有、无法记录"。两条记录管线各有断点，均已修复并实测验证。
> 排查结论：**与试用重置（MSDP）完全无关**——坏文件时间戳（12/19 09:59）早于注册表实验（12/19 12:18 起），且 MSDP 键只存 2 个试用锚点 QWORD，与导出/录制链路零交集。

---

## 一、这个项目有两条记录管线

| 管线 | 数据流 | 落盘位置 |
|------|--------|----------|
| **Tacview ACMI 录像** | DCS → tacview.dll 录制器 → ACMI 文件 | `C:\Users\lenovo\Documents\Tacview\Tacview-开始时间-DCS-任务名.zip.acmi` |
| **项目 JSON 遥测** | `Export.lua` → 127.0.0.1:5010 JSON 行 → `record.bat` | 仓库 `tools\tests\fixtures\recording\dcs-*.jsonl` |

⚠️ **位置变迁坑**：v1.1.0 时测试目录从根 `tests/` 挪到了 `tools/tests/`。去老位置找 jsonl 会以为"数据全没了"。

---

## 二、断点一：Export.lua 被编码级联炸成 15 MB

### 现象

DCS 导出环境失效 → 5010 端口无数据 → record.bat 录不出任何东西。

### 真相

`C:\Users\lenovo\Saved Games\DCS\Scripts\Export.lua` 被反复「读成 Latin-1、存成 UTF-8」错误重编码 **10 轮**——每个中文字符每轮字节翻倍，文件从 51 KB 膨胀到 **15,376,961 字节**（300 倍），全文注释变成 `ÃÂÃÂ` 级联乱码。DCS 的 Lua 加载器面对这种文件导出直接失效。

### 修复（已实测有效）

这种级联**数学上完全可逆**——迭代反转直到不再缩小：

```python
data = open('Export.lua', 'rb').read()
for _ in range(30):
    try:
        s = data.decode('utf-8')
        new = s.encode('latin-1')
    except Exception:
        break
    if len(new) >= len(data):
        break
    data = new
# 结束时 data 即原始 UTF-8 内容（本次 10 轮反转：15,376,961 → 51,398 字节，逐字节还原）
```

本次恢复出的内容就是用户的最新版本（含 12 月的 deepget3/surface 改进）。坏文件备份为同目录 `Export.lua.broken-15MB-20261220`。

**速查口诀**：Export.lua 再出怪事，先 `ls -la` 看文件大小——超过几百 KB 就是被编码级联炸了。

---

## 三、断点二：Tacview 录制器捕获 0 秒，每飞必被自动丢弃

### 现象

飞行结束瞬间录像文件消失。dcs.log 里的实锤：

```
TACVIEW.DLL: Recording flight data in [...\Tacview-20261220-001100-...acmi]
TACVIEW.DLL: Discarding [...acmi]
  (because its duration of 0.00s is shorter than the minimum of 10.00s configured in the options.)
```

### 真相

Tacview 官方安装有**两步**：①Mods 目录（自动）；②在 Export.lua 末尾挂载 `TacviewGameExport.lua`。本机所有历史版本的 Export.lua（11/10、11/13 备份、恢复版）都**没有第②步**——录制器 DLL 加载成功、也"开始录制"，但收不到任何游戏数据流 → 0.00 秒 → 低于 10 秒阈值被自动删除。

**证据**：dcs.log 无 `TACVIEW.EXPORT.LUA Starting` 行；12/4 跳表里那条"首段录像"LNK 就是短暂存在后被丢弃的文件痕迹。**自首装起每一飞的 ACMI 都没落过盘**。

### 修复（已实测有效）

在 Export.lua 末尾补挂官方挂载行：

```lua
dofile(lfs.writedir()..[[Scripts\TacviewGameExport.lua]])
```

生效标志：dcs.log 出现 `TACVIEW.EXPORT.LUA ... successfully loaded`（修复前从未出现）。

---

## 四、实测验证（2026-12-20 00:28）

用户复飞 JF-17（Caucasus Free Flight，约 80 秒）：

- ACMI 成功落盘：`Documents\Tacview\Tacview-20261220-002841-DCS-Caucasus JF-17 Free Flight.zip.acmi`，47 KB / 1496 帧，JF-17 坐标/航向/高度数据完整；
- 日志链闭合：`TACVIEW.EXPORT.LUA successfully loaded` → `Recording flight data` → `Successfully saved`（不再是 Discard）；
- Export.lua 无任何 Lua 报错。

jsonl 管线：重启 DCS 进任务 → 跑 `tools\record.bat` → 飞 30-90 秒 → 关闭 recorder 窗口，文件出现在 `tools\tests\fixtures\recording\`。

---

## 五、以后再遇"无法记录"的排查清单

1. **看文件大小**：`ls -la Saved Games\DCS\Scripts\Export.lua`——超过几百 KB = 编码级联，按第二节反转恢复。
2. **看挂载行**：Export.lua 末尾有没有 `dofile(...TacviewGameExport.lua)`；dcs.log 里搜 `TACVIEW.EXPORT.LUA`。
3. **看 Discard**：dcs.log 搜 `Discarding`——0.00s = 数据流没进录制器（回到第 2 步）；正常时长却被丢 = 检查选项里 Auto discard 最低时长。
4. **找对位置**：ACMI 在 `Documents\Tacview\`（文件名是飞行**开始**时间，双后缀 `.zip.acmi`，资源管理器搜索容易漏，直接进目录看）；jsonl 在 `tools\tests\fixtures\recording\`（不是根 `tests\`）。
5. **与试用状态无关**：试用重置只动 `HKCU\Software\Microsoft\MSDP`，不影响任何录制链路。

---

## 六、2026-12-31 复发记录（第二种乱码，可直接照抄处置）

**现象**：Tacview 不记录；`Documents\Tacview\` 出现 **0 字节** `.acmi`；dcs.log 里没有 `TACVIEW.EXPORT.LUA` 行、没有 `Recording flight data`/`Discarding` 行；但有这条：

```
ALERT EDCORE: Can't execute Lua file ...\Saved Games\DCS\Scripts\Export.lua
  - [string "...Export.lua"]:15: unexpected symbol near 'local'
```

**原因**：Export.lua 又被外部工具保存坏了（12/25 晚）。这次是 **UTF-8 被当 GBK 解码再存 UTF-8** 的乱码（`闂傚倷绀侀幖` 型，尺寸 51KB→111KB(01:22)→201KB(22:35)），比上次的 Latin-1 级联更凶——**它吃掉了换行符**，注释把后面的代码吞了（`local CFG = {` 表没闭合→语法错）。GBK 型乱码**不能**用反转法完美还原（PUA 字符卡住）。

**恢复**：用上次留的 `Export.lua.broken-15MB-20261220` 再做 10 轮 Latin-1 反转 → 得到 12/20 已验证过的 51,398 字节金版 → 末尾补回 Tacview dofile 行 → 写回（本次 = 51,863 字节）。对比过：12/25 的"编辑"没有留下任何新函数或新代码（44 函数两边一致），无需抢救。

**防再犯**：
- 目录里现在有 `Export.lua.bak-golden-20261220`（51,398 字节干净金版）——出事直接拿它 + 重挂 dofile 行恢复。
- `ls -la Export.lua` 一看尺寸：正常 ~51.8KB。**超过 60KB = 又被编码搞坏了**。
- 任何改 Export.lua 的工具必须 UTF-8 保存；改完必查 dcs.log 有没有 `Can't execute Lua file`。
