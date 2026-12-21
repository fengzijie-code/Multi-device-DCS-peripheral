# AH-64D 控制配置总览

读取时间：2026-12-21。来源：本目录下的 DCS 调整控制界面截图（24 张）与 2 个 diff.lua。

## 目录结构

| 目录 | 内容 | 截图数 |
|---|---|---|
| `AH64D控制-驾驶员/轴命令/` | 驾驶员轴命令（周期变距、总距、方向舵、TrackIR 等） | 1 |
| `AH64D控制-驾驶员/除轴命令外的所有命令/` | 驾驶员全部非轴命令及键位 | 11 |
| `AH64D控制-副驾驶炮手/轴命令/` | 副驾驶炮手轴命令（含 TEDAC 左右手柄轴） | 1 |
| `AH64D控制-副驾驶炮手/除轴命令外所有命令/` | 副驾驶炮手全部非轴命令及键位 | 11 |
| `AH64D控制-乔治AI助手/` | George AI 页面（Down/Hide/Left/Right/Up） | 1 |
| `AH64D控制原lua/` | 原始 diff.lua 两个 | — |

每个目录内有一份同名 `.md`，按截图逐条转录了「动作 / 类别 / Keyboard / vJoy / TrackIR / Mouse」绑定。

## 关键绑定速查（自定义部分）

| 命令 | 绑定 |
|---|---|
| 周期变距杆 俯仰 / 横滚（驾驶、炮手通用） | JOY_Y / JOY_X |
| 总距 | JOY_Z |
| 方向舵 | JOY_RZ |
| 摄像机垂直/水平视角、视场缩放 | MOUSE_Y / MOUSE_X / MOUSE_Z |
| 红外干扰布撒按钮 - 按下 | JOY_BTN11（见原lua diff） |
| 头部追踪 6 轴 | TRACKIR_Y/PITCH/Z/X/YAW/ROLL |
| 夜视镜 开/关 | H（LCtrl） |
| 夜视镜增益 提高 / 减小 | H（LAlt+LCtrl）/ H（LCtrl+LShift） |
| 总距 抬高 / 放下 | Num+ / Num- |
| 双发油门 平滑增大 / 减小 | Num+ / Num-（removed 默认键） |
| 视角慢速 8 向 | Num1~Num9 + JOY_BTN_POV1_* |
| George AI 方向 | W / A / S / D，Hide：LCtrl+V |

## 原 lua（`AH64D控制原lua/`）

### AH64D轴命令.diff.lua（1 条）

| 命令标识符 | 名称 | 操作 | 绑定 |
|---|---|---|---|
| `d3021pnilu3021cd25vd1vpnilvu0` | 箔条布撒按钮 - 按下 | added | JOY_BTN11 |

### AH64D除轴命令外所有命令.diff.lua（7 条）

| 命令标识符 | 名称 | added | removed |
|---|---|---|---|
| `d1032pnilu1034cdnilvdnilvpnilvunil` | 双发油门 平滑增大 | | Num+ |
| `d1033pnilu1034cdnilvdnilvpnilvunil` | 双发油门 平滑减小 | | Num- |
| `d438pnilunilcdnilvdnilvpnilvunil` | 夜视镜 开/关 | H (LCtrl) | |
| `d631pnilu839cdnilvdnilvpnilvunil` | 总距 抬高 | Num+ | = |
| `d632pnilu839cdnilvdnilvpnilvunil` | 总距 放下 | Num- | - |
| `dnilp840unilcdnilvdnilvpnilvunil` | 夜视镜增益 提高 | H (LAlt+LCtrl) | |
| `dnilp841unilcdnilvdnilvpnilvunil` | 夜视镜增益 减小 | H (LCtrl+LShift) | |

## 转录说明

- md 内的动作名按截图转录，个别小字分辨率不足可能有误差，标了 `(? )` 的行建议对照原图；键位绑定列为准确数据。
- 原lua 中「双发油门 平滑增大/减小」removed 掉的默认键 Num+/Num-，被重分配给了「总距 抬高/放下」。
