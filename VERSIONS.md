# 版本历史

每个版本改了什么、**为什么改**，都在这里。README 只放「怎么用」，不放流水账。

| 版本 | 日期 | 一句话 |
|---|---|---|
| **v1.6.0** | 2026-12-31 | **F-16C / F/A-18C 双端操作界面**：四机型独立视觉/手感、40 键位、逐条核对 DCS 命令 |
| **v1.5.0** | 2026-12-06 | **修复机型切换丢参数**：两端按机型各存一套手感设置 |
| **v1.4.9** | 2026-12-05 | **修复两机型尺寸耦合**：JF-17 / AH-64D 各用独立发射行/脚舵高度 |
| **v1.4.8** | 2026-12-05 | 阿帕奇按钮增高 + 脚舵高度回调（真机手感定稿） |
| **v1.4.7** | 2026-12-05 | 战斗页脚舵移到右下角（与起降一致）+ README 补 Pixel 真机截图 |
| **v1.4.6** | 2026-12-05 | 力配平左右两档：姿态保持 / 高度保持（**双端**，含新 APK） |
| **v1.4.5** | 2026-12-05 | AH-64D HOTAS 七键（**双端**，含新 APK） |
| **v1.4.4** | 2026-12-05 | 校准页机型选择：JF-17 / AH-64D 手感预设（**双端**，含新 APK） |
| **v1.4.3** | 2026-12-05 | 箔条 / 热诱拆成两键（**双端**，含新 APK） |
| **v1.4.2** | 2026-11-20 | 无线为主：captive 改显式开启 + 网络恢复工具（**无新 APK**） |
| **v1.4.1** | 2026-11-20 | 油门反转修正 · 杆盘纯体感 · 网线直连（**无新 APK**） |
| **v1.4.0** | 2026-11-19 | iPad 当杆：玻璃 HUD 四页 + 一键启动（**无新 APK**） |
| v1.3.0 ~ v1.3.7 | 2026-11-14 | 起降页加减速板/轮刹；战斗页连续 7 次微调（同次会话） |
| v1.2.0 | 2026-11-14 | 移除手机端视角轴，交给头瞄 |
| v1.1.0 | 2026-11-14 | 补上 iPad 端部署包，双端齐全 |
| v1.00 | 2026-11-13 | 第一个正式 release：三条链路全通（含视角） |

> 时间正序，最新在最下面。APK 按版本放在 `release/<tag>/`；
> `.gitignore` 忽略 `*.apk`，只有 v1.00 的包是 `git add -f` 强推进库的。

---

## v1.00 —— 第一个正式 release（2026-11-13）

> **这是保留「视角」功能的最后一版**：用户已购头瞄，下一版会移除视角轴、
> 战斗页视角区与相关文档。要留档或回滚就用 `v1.00` 这个 tag。

| 项 | 值 |
|---|---|
| Git tag | `v1.00` |
| `versionName` / `versionCode` | `1.00` / `1` |
| APK | [`release/v1.00/DCS-Peripheral-v1.00.apk`](release/v1.00/DCS-Peripheral-v1.00.apk)（8.4 MB） |
| SHA-256 | `6396b97881ed8f459b2f61097ec051aa456890496baa999a3dc9be84093c6b0f` |
| 签名 | APK Signature Scheme v2，AGP 自带 debug keystore（`CN=Android Debug`）。自用可直接覆盖安装；对外分发需换正式签名 |
| 构建 | `gradlew :app:assembleRelease --offline`（JDK `D:\Android Studio\jbr`） |
| 验收 | 离线闭环 **85/85**、Lua 单测 **42/42**、真机链路 **11/11**、功能层 VERIFY **5/5**；release 包真机安装/启动/战斗页全部通过 |

**这一版包含**：三条链路全通（遥测 / 操纵 / 座舱反向控制）；手机战斗页最终版面
（右上角 160dp 视角 + 机炮 / 武器双发射键、绿点盘贴油门、中间紧凑按钮组、脚舵最底）；
机炮 `JOY_BTN12` 与武器投放 `JOY_BTN7` 拆成两个独立按钮；iPad UFCP 四窗实时回传。

**安装**：`adb install -r release/v1.00/DCS-Peripheral-v1.00.apk`（或把文件发到手机上点装）。
装完按 [`docs/BINDING.md`](docs/BINDING.md) §2 在 DCS 里重绑 `BTN7` / `BTN12`，
并清掉 `S3` / `S4` 的默认绑定冲突 —— 不然点襟翼可能顺带开火。

**发布时已知的限制**（不阻塞 v1.00）：7–9 号仍是预留位（缺 ACM 格斗模式 / 目标解锁）
（缺 ACM 格斗模式 / 目标解锁）→ 单次开火可行，不足以持续空战对抗；
机炮需先在 iPad 的 SMS 页选 GUN + FEED 充弹；视角松手回中且与发射键同手。
详见 [`docs/BINDING.md`](docs/BINDING.md) §9 与 `docs/TEST-REPORT.md` 第 8 节。

> `.gitignore` 默认忽略 `*.apk`；v1.00 这一个发布包已用 `git add -f` 随 tag
> 一起入库，方便回滚时直接取包。后续版本若仓库体积变大可改走外部附件。

---

## v1.1.0 —— 补上 iPad 端，双端齐全（2026-11-14）

> **回答「iPad 端上传了没」**：v1.00 的 git tag 里其实**已经包含** iPad 端源码
> （`tools/panel.html`、`dcs/Export.lua`、`tools/beacon.py` 等都在仓库里），
> 但 `release/v1.00/` 只打了 Android APK，没有把 iPad 端作为发布产物打包。
> 本版把 iPad 端做成可直接部署的包，补齐双端。

| 项 | 值 |
|---|---|
| Git tag | `v1.1.0` |
| `versionName` / `versionCode` | `1.1.0` / `2`（仅版本号变更，Android 功能与 v1.00 一致） |
| Android APK | [`release/v1.1.0/DCS-Peripheral-Android-v1.1.0.apk`](release/v1.1.0/DCS-Peripheral-Android-v1.1.0.apk)（8.1 MB） |
| APK SHA-256 | `ffa4d4309298865ffb9b62d7691cd2e2c904d422c85aa4b77ded489cea45fd1f` |
| **iPad 端部署包** | [`release/v1.1.0/DCS-Peripheral-iPad-v1.1.0.zip`](release/v1.1.0/DCS-Peripheral-iPad-v1.1.0.zip)（95 KB） |
| iPad 包 SHA-256 | `e5f243d8b2583181f4d328ee536572e187fc553557e9ee571d7056a3b1cddb0f` |
| 签名 | 同 v1.00：APK Signature Scheme v2，AGP 自带 debug keystore |
| 构建 | `gradlew :app:assembleRelease --offline`（JDK `D:\Android Studio\jbr`） |
| 验收 | **iPad 端本地冒烟通过**：`run-all --no-usb --no-vjoy --mock` 起 3 个服务，`/state` 返回合法 JSON、`/panel` 返回 65 KB HTML 页面；Android 与 v1.00 功能一致（仅版本串变更） |

**这一版包含**：
- **Android 端**：同 v1.00 全部功能，仅 `versionName` 升到 `1.1.0`、`versionCode` 升到 `2`、App 标题改「DCS 外设 · v1.1.0」。
- **iPad 端部署包**（解压即用）：`tools/panel.html`（单文件页面）+ PC 桥接三件套
  （`beacon.py` HTTP:8080、`vjoy_out.py` 虚拟摇杆、`usb-watchdog.py` USB 隧道看守）+
  `start-usb.bat` 一键启动 + `mock_export.py` 假遥测 + `dcs/Export.lua`（DCS 侧导出脚本）+
  部署说明 `DEPLOY.txt`。

**iPad 端安装**（详见包内 `DEPLOY.txt`）：① 把 `dcs/Export.lua` 复制到
`C:\Users\<你>\Saved Games\DCS\Scripts\Export.lua` 并重进任务；② 双击 `tools\start-usb.bat`；
③ iPad 连同一局域网，Safari 打开 `http://<PC局域网IP>:8080/panel`。
没有 DCS 时跑 `start-usb.bat mock` 看假数据。

**Android 端安装**：`adb install -r release/v1.1.0/DCS-Peripheral-Android-v1.1.0.apk`
（旧 v1.00 可直接覆盖）。装完同样按 [`docs/BINDING.md`](docs/BINDING.md) §2 重绑。

> **本版验收说明**：发布时 Pixel 未连接（`adb devices` 起服务卡死），故未对 v1.1.0 的 APK
> 重跑真机安装验收；但 Android 代码相对 v1.00 仅改版本串、功能零变动，v1.00 的真机验收结论
> 仍然有效。iPad 端则在本机完成了端到端冒烟（beacon 服务 + mock 遥测 + 页面可达）。

---

## v1.2.0 —— 移除手机端视角轴（2026-11-14）

> **触发**：用户买了头瞄（head tracking），手机端的「视角」拖拽区不再需要。
> 这一个版本把视角轴**整条链路**拿掉：手机 UI 的视角区、`YokeController` 的视角
> 发送段、校准页三个视角开关、PC 端 `vjoy_out.py` 的 `Rx/Ry` 视角轴映射、
> `beacon.py` 的回中类列表，以及守住这些的静态测试（T-STAT-010/011/012、T-IN-003）。
> 详见 `docs/HANDOFF.md`「下一版移除视角」一节。

| 项 | 值 |
|---|---|
| Git tag | `v1.2.0` |
| `versionName` / `versionCode` | `1.2.0` / `3` |
| Android APK | `release/v1.2.0/DCS-Peripheral-Android-v1.2.0.apk`（构建后生成） |

**这一版包含**：
- **Android 端**：移除战斗页右上角视角区、起降/校准页的视角相关控件；战斗页右列
  现在只剩「机炮 / 武器投放」两个发射键。**视角交给头瞄**。
- **PC 桥接端**：`vjoy_out.py` 不再占用 vJoy 的 `Rx/Ry` 轴，空出来给头瞄直接用
  （头瞄和手机不再抢同一对轴，也不会被桥接的「回中」每帧拉回正中）。

**保留**：`v1.00` 的 git tag 仍可作「含视角」的回滚点。`vJoy` 的 `Rx/Ry` 若头瞄
不用，也可在 Configure vJoy 里关掉，不影响手机其余轴。构建命令同前：
`gradlew :app:assembleRelease --offline`（JDK `D:\Android Studio\jbr`）。

---

## v1.3.0 —— 起降页新增减速板与机轮刹车（2026-11-14）

> **触发**：用户要在手机起降页直接控制减速板和机轮刹车，不必再伸手动座舱开关。
> 这两个都是起降构型操作，延续「襟翼↑↓ / 起落架」的两键 + 保持型按钮模式，
> 按钮位直接透传到 vJoy，控制器 / 桥接端无需改动。

| 项 | 值 |
|---|---|
| Git tag | `v1.3.0` |
| `versionName` / `versionCode` | `1.3.0` / `4` |
| Android APK | `release/v1.3.0/DCS-Peripheral-Android-v1.3.0.apk`（构建后生成） |

**这一版包含**：
- **Android 端**：起降页在「襟翼 / 起落架」那一行下方新增一行三个按钮 ——
  **减速板开 / 减速板收**（按下型两键，对应 DCS `Speed Brake Extend` / `Retract`）、
  **轮刹**（保持型，按住=刹车、松手=释放，对应 DCS `Wheel Brake`）。
- **按钮编号**：沿用不重排原则，新增 `BTN13 / BTN14 / BTN15`（代码 `YokeBtn` 常量
  `SPEED_BRAKE_OPEN=12` / `SPEED_BRAKE_CLOSE=13` / `WHEEL_BRAKE=14`）。
- **DCS 绑键**：按 [`docs/BINDING.md`](docs/BINDING.md) §2 新增三行，vJoy 按钮数需 ≥ **15**（Configure vJoy 里改，重启 DCS 生效）。

**安装**：`adb install -r release/v1.3.0/DCS-Peripheral-Android-v1.3.0.apk`（旧版直接覆盖）。
装完按 `BINDING.md` §2 把 `JOY_BTN13/14/15` 绑到减速板开 / 收、机轮刹车；
头瞄视角仍按 v1.2.0 的方式绑 `Absolute Camera View`，不受本次改动影响。

> **v1.3.1（2026-11-14，同次会话）**：把「减速板开/收 + 轮刹」这一行从中间杆位区移到右侧
> 「校零」与「解锁」之间（同属起降/整备类操作，放在一起更顺手）。`versionName 1.3.0→1.3.1`、
> `versionCode 4→5`；APK：`release/v1.3.1/DCS-Peripheral-Android-v1.3.1.apk`。功能与 DCS 绑键不变。

> **v1.3.2（2026-11-14，同次会话）**：武器控制从「武器↑/↓」两个按钮改成单个「武器切换」
> （`WEAPON_SWITCH = 3` → `JOY_BTN4` → `S8: Change Weapons`，脉冲）。JF-17 只有单向循环、没有上/下两条命令，
> 所以一个键就够，`JOY_BTN5` 释放。`versionName 1.3.1→1.3.2`、`versionCode 5→6`；
> APK：`release/v1.3.2/DCS-Peripheral-Android-v1.3.2.apk`。

> **v1.3.3（2026-11-14，同次会话）**：战斗页所有按钮改为瞬时触发，去掉 150/250ms 防误触延时
> （`GuardButton` 的 `guardMs` 全部置 0）。武器切换 / 锁定 / 干扰弹 / 机炮 / 武器投放按下即生效，
> 红框等视觉警示保留。`versionName 1.3.2→1.3.3`、`versionCode 6→7`；
> APK：`release/v1.3.3/DCS-Peripheral-Android-v1.3.3.apk`。

> **v1.3.4（2026-11-14，同次会话）**：战斗页重排 —— ① 干扰弹从中间挪到右上发射组最左（机炮左侧）；
> ② 新增 **TDC 雷达光标四向**（上 / 下 / 左 / 右，菱形排布在方框内，按钮按住即持续移动雷达光标），
> 占 `BTN5 / BTN8 / BTN9 / BTN10`（原预留位，不新增编号、不改 vJoy 按钮数）；③ 雷达锁定移到四向键左侧（组成「雷达簇」）。
> 四个方向绑到 JF-17 的 `TDC Slew Up/Down/Left/Right`（见 `BINDING.md` §2）。
> `versionName 1.3.3→1.3.4`、`versionCode 7→8`；APK：`release/v1.3.4/DCS-Peripheral-Android-v1.3.4.apk`。

> **v1.3.5（2026-11-14，同次会话）**：把右侧操作组整体放大以便盲操 —— 右列 220→250dp、发射行 78→94dp、
> 锁定 54→60dp、雷达簇 158→200dp、TDC 箭头 46→56dp（字号也相应加大）。布局不变，仅尺寸放大。
> `versionName 1.3.4→1.3.5`、`versionCode 8→9`；APK：`release/v1.3.5/DCS-Peripheral-Android-v1.3.5.apk`。

> **v1.3.6（2026-11-14，同次会话）**：修正「倾角过大」误判导致的断线 —— 原阈值约 55° 会在大过载机动
> （手机 tilt 到 90°+）时把人直接踢掉并自动上锁，用户反馈「拉过载时给我断线」。现把异常阈值提到 ±180°
> （只有物理上不可能的姿态才判异常），90°+ 满载输入正常处理、不再断线；阈值触发后的兜底行为（输出零、
> 持续 1.2s 才上锁、提示「倾角过大」）保持不变，但正常飞行（含极大过载）永远不会走到这一步。
> 改动只在 `YokeController.kt`（阈值 55°→180°，同步更新类注释）。`versionName 1.3.5→1.3.6`、
> `versionCode 9→10`；APK：`release/v1.3.6/DCS-Peripheral-Android-v1.3.6.apk`。

> **v1.3.7（2026-11-14，同次会话）**：修复战斗页右下角 TDC 「下箭头」被截断/遮挡。
> 根因：右侧整列（发射三键行 + 雷达 TDC 簇）纵向过高、被挤出屏底，把最底部的「↓」裁掉；
> 同时脚舵 `fillMaxWidth` 横跨整屏、右端压在「↓」底下。修法：① 脚舵缩短**水平长度**
> （`RudderBar` 由 `fillMaxWidth` 改为固定 `540.dp`、靠左放，约 6 成屏宽、仍是条像样的滑块而非残根）；
> ② 发射三键行 `94.dp→58.dp`、TDC 四向箭头 `56.dp→58.dp`（字号 `22→24sp`）、雷达簇内边距 `12→10dp`，
> 给「↓」腾出纵向空间；③ 脚舵高度保持 `34.dp` 不变。改动只在 `CombatScreen.kt`。
> `versionName 1.3.6→1.3.7`、`versionCode 10→11`；APK：`release/v1.3.7/DCS-Peripheral-Android-v1.3.7.apk`。

---

## v1.4.0 —— iPad 当杆、玻璃 HUD、一键启动（2026-11-19）

> **触发**：iPad 那条路要能真的飞。用户给了 4 张 F-18 的 iPad 画面，要求照"边缘那一圈
> 叠加 UI"的观感重做，并明确只说横屏（不做竖排）。随后依次修了脚舵位置、顶部安全区、
> 解锁键够不着、启动时一堆 Wi-Fi 噪音这些实飞才会暴露的问题。
>
> **这一版没有新 APK**：`android/` 自 `v1.3.7` 一个字节没动，Android 端继续用
> `release/v1.3.7/DCS-Peripheral-Android-v1.3.7.apk`（`versionName 1.3.7` / `versionCode 11`）。
> 变的是 PC 服务和 iPad 页面。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.0` |
| Android | 未改动，仍 `1.3.7` / `11` |
| 说明 | [`release/v1.4.0/RELEASE.md`](release/v1.4.0/RELEASE.md) |
| 升级 | `git pull` 后双击 `tools\start-ipad.bat`；iPad 上刷新页面即可（不必重装、不必重装描述文件） |

**这一版包含**：

- **iPad 输入端 `/yoke` 重做**（`tools/yoke.html`，1400 行）——
  照 Pixel 端分四页：**仪表 / 起降 / 战斗 / 校准**；换页时杆盘**不挪位**（`#colL` 定宽、
  两套右列面板互相顶替），因为推着杆切页时杆心跳一下，杆量会甩。
- **美术换成"玻璃 HUD"**：不画面板 —— 没有卡片底色、没有边框盒子、没有实心顶栏，
  只有 1px 细描边、圆、小字距的浅色字。克制是有原因的：底图是 DCS 座舱，
  任何实心色块都会变成"网页控件"贴在上面。
- **手感内核**从 Pixel 端搬齐：默认上锁、按钮最短脉冲 120ms、死区/行程/expo 三参数、
  配平（force trim）、体感（陀螺仪）与校零、姿态异常兜底。
- **一键启动** `tools/start.py` + 两个 `.bat` 薄壳 —— 起服务前先查四件事
  （证书有效 / SAN 含当前 IP / 三个端口空闲 / 防火墙放行），因为它们失败时在 iPad 上
  表现完全一样；服务起来后印**真实在听**的那个 IP，并自检 `http 200 · https 200`。
- **修复**（都是实飞才暴露的）：
  - 证书有效期 3650 天 → **365 天**：iOS 上限 398 天，超了在握手层直接断开，
    Safari 只报"已丢失网络连接"，是最容易误判成网络问题的一个坑。
  - TLS 握手从事主线程的 `accept()` 里挪走：以前一条"连上但不发 ClientHello"的
    连接就能把整个 8443 堵死。
  - 8443 兼收明文 HTTP（地址栏只写 `ip:8443` 的那种请求），并补 `close_notify`。
  - 端口预检改按 `netstat` 的 LISTENING 判 —— Windows 的 `SO_REUSEADDR` 语义和 Unix
    相反，端口被占时加了它 `bind` 照样成功，试探性 `bind` 会给出假的"空闲"。
  - `mock` 的 `--target`、`beacon` 的 `--input-out` 都跟着端口参数走（以前改了端口
    就"两边日志都正常、杆却不动"）；USB 模式不再打印一整屏 Wi-Fi 地址。
- **JF-17 训练页**（`jf17-trainer/`）：座舱虚拟按键训练 + 冷启动流程。

---

## v1.4.2 —— 无线为主：captive 显式开启 + 网络恢复工具（2026-11-20）

| 项 | 值 |
|---|---|
| Git tag | `v1.4.2` |
| Android | 未改动，仍 `1.3.7` / `11` |
| 说明 | [`release/v1.4.2/RELEASE.md`](release/v1.4.2/RELEASE.md) |
| 升级 | `git pull` 后重启 `tools\start-ipad.bat`（无线用法零变化） |

v1.4.1 把网线直连全套做了出来，但它的默认行为（每次启动自动带 captive、
常驻占用 80/TCP + 53/UDP）是「有线优先」的。实飞结论是有线延迟满足不了需求，
**无线才是主路径**，所以这一版把姿态摆正：

1. **captive 改显式开启**：`run-all.py` / `start.py` 的 `--no-captive` 反转为
   `--captive` —— 默认不启动，`start-ipad.bat --captive` 才会带。纯无线用户
   的服务栈不再碰 80/TCP 和 53/UDP。
2. **新增 `tools/restore-network.bat`**：一键撤销有线直连对电脑的改动 ——
   防火墙规则收回 80/53、撤掉 v1.4.1 固定的 `192.168.77.1/24` 回 DHCP。
   试过有线想回无线的机器，跑它一次就干净了。
3. 有线直连能力**原样保留**（`captive.py` / `set-static-ip.bat` 都在，
   文档改写为可选路径）—— 想走有线的，显式开启即可。

## v1.4.1 —— 油门反转修正 · 杆盘纯体感 · 网线直连（2026-11-20）

| 项 | 值 |
|---|---|
| Git tag | `v1.4.1` |
| Android | 未改动，仍 `1.3.7` / `11` |
| 说明 | [`release/v1.4.1/RELEASE.md`](release/v1.4.1/RELEASE.md) |
| 升级 | `git pull` 后重启 `tools\start-ipad.bat`；iPad 上刷新页面即可 |

这一天实飞撞出来的一串改动，全部集中在 PC 侧与 iPad 页面，**无新 APK**：

1. **油门默认反转 + 显示层修正** —— `invT` 默认改 `true`（DCS 油门轴方向相反，
   iPad 发 `1 − 手指位置` 去补）；反转只作用在发送值，屏上油门条永远跟着手走。
   以前把反转完的值直接拿去画，反转一开手往上推、屏上油门反而往下走。
2. **杆盘纯体感，无触摸** —— 盘面不再吃触摸，杆量只来自陀螺仪；杆量读数与触摸环
   撤掉，绿点改作体感杆位指示器（贴 `.lim` 内圈 = 满杆）。油门 / 脚舵 / 按钮仍是
   触摸 —— 只有杆这条轴是体感专属。配平改走体感链路（倾 15° 记配平 → 回正保持）。
3. **网线直连全套** —— 新增 `tools/set-static-ip.bat` 一键固定直连 IP
   （PC `192.168.77.1/24`，直连无 DHCP 时 iOS 对自分配地址不可靠）；新增
   `tools/captive.py` 喂饱 iOS 的联网探测（DNS :53 + HTTP :80），否则 iOS 把
   「无互联网」的网卡当离线、Safari 一个包都不发 —— ping 全通也是白搭；
   `open-firewall.bat` 增放行 80/TCP + 53/UDP。iPad 侧需手动 DNS 指到电脑。

`tools/check-yoke.py` 同步全部新语义：油门 1/4 处发送值 ≈ 0.25、盘面触摸必须无输出、
绿点跟随杆位、配平走体感链路（倾 15° 记配平 → 回正保持 → 清零回中）。

---

## v1.4.3 —— 箔条 / 热诱拆成两键，双端同步（2026-12-05）

> **触发**：用户要求「Android 和 iPad 都要把箔条和热诱区分开」。
> 先查清了 JF-17 的硬限制（Deka 官方论坛 + Chuck's Guide 第 13 章）：
> **JF-17 只有一条对抗措施投放命令**（`T2_Backward: Countermeasures Dispense`），
> 投箔条还是热诱由左 MFCD「CMBT」页选的程序决定（CH / FL / CH+FL），
> DCS 键位层面分不开 —— 这不是桥接端能绕过的。用户选定方案：
> **双键双绑定**（两个键都绑 T2_Backward，类型靠 CMBT 页程序）。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.3` |
| Android | **有新 APK**：`1.3.7→1.4.3` / `versionCode 11→12` |
| APK | [`release/v1.4.3/DCS-Peripheral-v1.4.3.apk`](release/v1.4.3/DCS-Peripheral-v1.4.3.apk)（8.4 MB） |
| SHA-256 | `04f31fb3b85bae022531309343f423f58dfd2f3a25fff032be9984a4abbb7b4d` |
| iPad | `tools/yoke.html` 战斗页同步拆分，刷新页面即可 |
| 说明 | [`docs/BINDING.md`](docs/BINDING.md)「箔条和热诱是两个键，但 DCS 里绑的是同一条命令」 |

**这一版包含**：

1. **Android 战斗页发射组改两行四键**（`CombatScreen.kt`）——
   上行 **箔条 | 热诱**（琥珀，对抗措施），下行 **机炮 | 武器**（红）。
   原单个「干扰弹」键（`COUNTERMEASURE = 10` / `JOY_BTN11`）语义收窄为箔条，
   **现有 BTN11 → T2_Backward 绑定不用迁移**；热诱新增
   `FLARE = 15` / `JOY_BTN16`。每键 122dp 宽，比三键版更宽更好按。
2. **iPad 战斗页拆分**（`tools/yoke.html`）——
   「干扰弹」圆拆成 **箔条 · 热诱** 一行两颗琥珀圆（bit10 / bit15）。
   **不能拆两行**：colCombat 6 行封顶，再加一行圆底部会压到右下角脚舵
   （列底 ≈640px，脚舵顶 ≈702px）。
3. **DCS 绑定说明**（`docs/BINDING.md`）——
   `JOY_BTN16` 需在 DCS 里绑到 `T2_Backward: Countermeasures Dispense`
   （BTN11 多半已绑好）；vJoy 按钮数要 ≥ 16（默认 30，不用改）。
   实战流程：地面在 CMBT 页把程序配好（如 PRG01=CH-only、PRG02=FL-only），
   空中切程序档位后按对应键；嫌麻烦就把程序设成 `CH+FL` 混合包随便按。
4. 文档同步：`BINDING.md` / `YOKE.md` / `YOKE-IPAD.md` / `LAYOUT.md`。

**桥接端（beacon / vjoy_out）零改动**：`b` 本来就是透传位图，bit15 自动落到
vJoy 按钮 16；`check-yoke.py` 未断言干扰弹位，不受影响。

---

## v1.4.4 —— 校准页机型选择：JF-17 / AH-64D（2026-12-05）

> **触发**：用户要飞 AH-64D 阿帕奇，要求在校准页加机型选择。
> 证据：DCS AH-64D Quick Start Manual 确认直升机需要 force trim（配平）和
> DCS 侧 Trimmer Mode；总距轴方向取决于绑定。查完确认「机型选择」能安全切的是
> **手感预设**，不是 DCS 键位（vJoy 位图与机型无关，DCS 绑定按机型分开存）。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.4` |
| Android | **有新 APK**：`1.4.3→1.4.4` / `versionCode 12→13` |
| APK | [`release/v1.4.4/DCS-Peripheral-v1.4.4.apk`](release/v1.4.4/DCS-Peripheral-v1.4.4.apk)（8.4 MB） |
| SHA-256 | `57fdbc938fdf6755e381c0c7b95ff8238f9dd18e55696523e31f6db763ae9a22` |
| iPad | `tools/yoke.html` 校准页加机型选择，刷新页面即可 |
| 说明 | [`docs/BINDING.md`](docs/BINDING.md)「机型选择只切手感，不切 DCS 绑键」 |

**这一版包含**：

1. **双端校准页机型选择**：JF-17 枭龙 / AH-64D 阿帕奇两颗按钮。
   套用手感预设：配平开关、油门/总距方向、死区/行程/曲线；
   **不动**握法（横握/竖握）、体感开关、脚舵来源（设备/握持属性，不是机型属性）。
   首屏只记住机型不套预设 —— 老用户调好的手感不会被加载覆盖。
   「恢复默认」改为按当前机型恢复。
2. **AH-64D 预设**：配平开（松手保持杆位，悬停必需）、总距不反转（触条顶端 = 满总距）；
   JF-17 预设：配平关、油门反转（DCS 油门轴相反）。两端方向默认值各自沿用
   实飞调出来的那一组（Android 俯仰反、iPad 不反），不强行统一。
3. **文档**：`BINDING.md` 加 AH-64D 轴绑定 / Trimmer Mode 说明（Pilot / CP/G 分开绑）；
   `README` / `YOKE` / `YOKE-IPAD` / `HANDOFF` 同步；修正 iPad 文档里「没有配平」的旧说法。
4. 顺手修掉 Android 顶栏写死的 `v1.3.7` 版本号。
5. `check-yoke.py` 新增 6 项机型选择断言；验收 **https 83 项 / http 71 项全过**。

**AH-64D 上手要点**：DCS 里给该机型单独绑 `X/Y → Cyclic`、`Rz → Pedals`、
`Z → Collective`，Special 设置里配平模式建议
`Instant Trim (FFB Friendly)`（周期变距）+ `Central Position Trimmer Mode`（脚舵）。
总距方向反了在校准页翻「油门」开关。按钮位图（含箔条/热诱）原样，JF-17 绑定不受影响。

---

## v1.4.5 —— AH-64D HOTAS 七键，双端战斗页按机型切换（2026-12-05）

> **触发**：用户把 `DCS_AH-64D_Quick_Start_Manual_DE.pdf` 放进仓库，要求「把 HOTAS 加上」。
> 手册 p.360/370/374/416 + DCS 官方 mini-update + 社区实测确认了 AH-64D Pilot 的
> 核心 HOTAS 命令：力配平（FTR）、WAS 武器三选（机炮上 / 火箭左 / 导弹右）、
> 扳机保险盖、两级扳机。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.5` |
| Android | **有新 APK**：`1.4.4→1.4.5` / `versionCode 13→14` |
| APK | [`release/v1.4.5/DCS-Peripheral-v1.4.5.apk`](release/v1.4.5/DCS-Peripheral-v1.4.5.apk)（8.4 MB） |
| SHA-256 | `7d031a711aafbffaa80465784d85e92247a73e061d0f088b2bb02966c09e5444` |
| iPad | `tools/yoke.html` 战斗页按机型切换按钮组，刷新页面即可 |
| 说明 | [`docs/BINDING.md`](docs/BINDING.md)「AH-64D HOTAS 键」 |

**这一版包含**：

1. **新增 7 个按钮位：BTN17–BTN23**（`FTR/WAS_GUN/WAS_RKT/WAS_MSL/TRIGGER_GUARD/
   APACHE_TRIGGER_1/APACHE_TRIGGER_2`）。编号顺排不插队，JF-17 那 16 个位一个不动；
   vJoy 按钮数要 **≥ 23**（默认 30，不用改配置）。
2. **Android 战斗页**（`CombatScreen.kt`）：校准页选 AH-64D 后，右上操作组从
   「发射四键 + 雷达簇」换成 AH-64D HOTAS：力配平 / 保险盖一行、WAS 机炮·火箭·导弹一行、
   两级扳机一行（红键）。JF-17 布局原样。底部脚舵不动。
3. **iPad 战斗页**（`tools/yoke.html`）：JF-17 六行 ↔ AH-64D 五行按 `#app[data-aircraft]`
   显隐切换，CSS 控制、JS 不碰杆盘位置（推杆时切机型杆心不跳）。
4. **`check-yoke.py`** 新增 3 项 HOTAS 切换断言；校准页测试收尾改为切回 JF-17 后
   手动补开配平，保证后续机炮/配平用例的前置状态不变。
5. `check-yoke.py` HOTAS 断言（含真触摸 bit16）；验收 **https 86 项 / http 74 项全过**。
6. 文档：`BINDING.md` 加 AH-64D HOTAS 表（DCS 命令名 + 绑键顺序）、`README`、
   `YOKE`、`YOKE-IPAD`、`HANDOFF` 同步。

**AH-64D 地面准备**：DCS 里选 AH-64D Pilot → 把 7 个键各绑一条（搜 `Trim` /
`Weapon Action Switch` / `Trigger Guard` / `Gun Trigger`）→ 进任务先开保险盖 →
WAS 选武器 → 杆到位 → 扣一档扳机。JF-17 的绑定完全不受影响。


---

## v1.4.6 —— 力配平左右两档：姿态保持 / 高度保持（2026-12-05）

> **触发**：用户从上一轮的候选里选了「Force Trim 左/右（姿态/高度保持）」。
> 手册 p.89「Trimmen/Halten-Schalter」四向确认：R/前 = 释放并置新中位（已有 FTR）、
> AT/左 = 姿态保持开关、AL/右 = 高度保持开关、D/后 = 取消保持。补齐 AT/AL 两档。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.6` |
| Android | **有新 APK**：`1.4.5→1.4.6` / `versionCode 14→15` |
| APK | [`release/v1.4.6/DCS-Peripheral-v1.4.6.apk`](release/v1.4.6/DCS-Peripheral-v1.4.6.apk)（8.4 MB） |
| SHA-256 | `65a1ec0f9e3cdb19e3568871f84b966c99b881d8c014915b9bec3b4da94e824b` |
| iPad | `tools/yoke.html` AH-64D 组力配平三键并排，刷新页面即可 |

**这一版包含**：

1. **新增 2 个按钮位：BTN24 / BTN25**（`ATTITUDE_HOLD = 23` / `ALTITUDE_HOLD = 24`），
   脉冲切换姿态保持 AT / 高度保持 AL。vJoy 按钮数要 **≥ 25**（默认 30，不用改）。
   D/取消保持没做：低频动作 + 动杆自动退出保持，不值得再占一个键位。
2. **Android 战斗页**：AH-64D 组第一行改为力配平三键（FTR / AT← / AL→），
   保险盖挪到扳机行（保险盖 / 一档 / 二档），仍是三行、脚舵位置不变。
3. **iPad 战斗页**：力配平/保险盖两行合并成一行三颗圆，再把保险盖放回扳机区，
   AH-64D 组仍是 5 行（JF-17 是 6 行封顶），不会压到右下角脚舵。
4. `check-yoke.py` 新增 2 项真触摸断言（bit23 / bit24）；
   验收 **https 88 项 / http 76 项全过**。
5. 文档：`BINDING.md` 补两行命令表 + 力配平四向说明，`README` / `YOKE` /
   `YOKE-IPAD` / `HANDOFF` 同步。

**用法**：地面在 DCS 的 AH-64D Pilot 里把 BTN24 / BTN25 分别绑到
`Attitude Hold` / `Altitude Hold`（搜 `Hold`）；空中按一下开、再按一下关，
或动杆自动退出保持。配合 `Instant Trim (FFB Friendly)` 的配平模式最顺手。


---

## v1.4.7 —— 战斗页脚舵移到右下角 + README 补 Pixel 截图（2026-12-05）

> **触发**：用户要求「Android 战斗页把脚舵移到右下角，和起降一样的位置」，
> 并已连上 adb，要求装 APK、截屏、补 README 里缺失的 Pixel 截图。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.7` |
| Android | **有新 APK**：`1.4.6→1.4.7` / `versionCode 15→16` |
| SHA-256 | `4581af291fe1fe9c99f6ccd4d3c309df63e2b313ee12c7fd56e189aa88231d57` |
| iPad | 未改动 |
| 截图 | `docs/images/pixel-{pfd,takeoff,combat,calib}.webp`（Pixel 6a 真机 2400×1080） |

**这一版包含**：

1. **战斗页脚舵从最底下跨全宽移到右下角**（`CombatScreen.kt`）——
   和起降页脚舵同一位置：进右列最底部、滑块占满列宽。
2. **右列 250→340dp**，和起降页右列同宽（脚舵跟着对齐）。
3. **给脚舵腾纵向空间**：发射行 58→44dp、雷达簇 200→130dp、TDC 箭头 58→40dp
   （字号 24→21sp）。**真机验证踩坑**：第一次只挪脚舵没压缩这些，右列超高
   把脚舵挤出屏幕（UI dump 里连「脚舵」节点都没有）；压缩后才出现。
4. **README 补 Pixel 真机截图**四张（仪表 / 起降 / 战斗 / 校准），
   此前只有 iPad 的三张。照片经 adb `screencap` 真机抓取，转 webp 存储。
5. 文档同步：`YOKE.md` / `HANDOFF.md` 里「脚舵最底 / 跨整宽」改为右下角。


---

## v1.4.8 —— 阿帕奇按钮增高 + 脚舵高度回调（2026-12-05）

> **触发**：用户看了 v1.4.7 真机截图后反馈「阿帕奇战斗页按钮高度有点小、脚舵有点太高」。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.8` |
| Android | **有新 APK**：`1.4.7→1.4.8` / `versionCode 16→17` |
| iPad | 未改动 |
| SHA-256 | `fcb436c920446d1143b991db99e3d64521deb19f0fe10c24b1edbd1f81114f6d` |

**这一版包含**：

1. 所有发射行 44→**56dp**（阿帕奇三行按钮明显变高，JF-17 两行同步）。
2. 脚舵 90→**60dp**（v1.4.7 的 90dp 按用户要求从 34dp 放大 2.6 倍后，真机觉得过高）。
3. 雷达簇 130dp 与 TDC 箭头 40dp 不变；真机截图确认三行按钮 + 雷达 + 脚舵全部完整可见。
4. README 的 Pixel 战斗截图重抓（最终版面，JF-17 与 AH-64D 两套都已真机验证）。


---

## v1.4.9 —— 修复两机型尺寸耦合（2026-12-05）

> **事故**：v1.4.7→v1.4.8 把发射行、脚舵高度写成**共用硬编码**，调阿帕奇
> 就把 JF-17 一起改了。用户明确指出「一个参数调整两个内容绝对不行」。

| 项 | 值 |
|---|---|
| Git tag | `v1.4.9` |
| Android | **有新 APK**：`1.4.8→1.4.9` / `versionCode 17→18` |
| iPad | 未改动 |
| SHA-256 | `befeb7f0a69b4a7f07ee1996d5bfc629bd1471221d655a4431ca0a05d266517e` |

**这一版包含**：

1. `CombatScreen.kt` 顶部按机型取独立尺寸：
   - `fireRowH`：JF-17 **44dp** / AH-64D **56dp**
   - `rudderH`：JF-17 **90dp** / AH-64D **60dp**
2. 所有发射行与脚舵行改用这两个变量，**不再有跨机型共用的尺寸参数**。
3. 真机逐页截图验证：JF-17 脚舵大、按钮小；AH-64D 脚舵小、按钮大，
   两页都完整显示不裁切。README 的 Pixel 战斗截图同步更新。


---

| SHA-256 | `4ae420f36db01c2eccc66ef7a777062bbb65e529439b2a18e6cd4ec674e662c5` |

## v1.5.0 —— 修复机型切换丢参数（2026-12-06）

> **用户报告**：JF-17 切到 AH-64D 再切回 JF-17，手调的配平没了；反过来油门反转也没了。
> 根因：两端所有手感参数只有一套存储键，切机型时 `Aircraft.apply` 直接把预设
> 覆盖到当前值上，旧机型的手调值被冲掉。

| 项 | 值 |
|---|---|
| Git tag | `v1.5.0` |
| Android | **有新 APK**：`1.4.9→1.5.0` / `versionCode 18→19` |
| iPad | `tools/yoke.html` 改为按机型分键存 `localStorage`，刷新页面生效 |
| 验收 | https **91 项全过**（新增 3 项机型参数隔离断言） |

**这一版包含**：

1. **Android**（`MainActivity.kt`）：SharedPreferences 从单套 `yk_*` 改成
   `yk_<机型>_*`（`yk_JF17_*` / `yk_AH64D_*`）。切机型时先保存旧机型当前值，
   再加载新机型自己的值；只有首次进入新机型才套预设。
   老用户的单套 `yk_*` 数据一次性迁到 JF-17 分键，手调值不丢。
2. **iPad**（`tools/yoke.html`）：`yoke.<机型>.tune/invX/invY/invT/trimOn`
   分键存储；`applyAircraft` 先存旧机型、再读新机型，首次才套预设；
   「恢复默认」改为只重置当前机型。老的无前缀键一次性迁到 JF-17。
3. **`check-yoke.py`** 新增 3 项回归断言：JF-17 手调「油门反转关 + 配平开」
   经 AH-64D 往返后原样保持，且 AH-64D 预设不被污染。
4. 文档计数更新（91 / 79），`YOKE-IPAD.md` 加隔离回归说明。

**补丁（同日）**：真机验证发现两个首屏边缘问题并修复 ——
① App 首次停在一个还没存过参数的机型时，必须用该机型预设（否则显示 JF-17 风格的默认值）；
② 老单套数据迁移到「升级前最后停留的机型」而非固定 JF-17。
两端都已修。**真机验证完成**：Pixel 6a 上 JF-17 手调「配平开 + 油门正常」→ 切 AH-64D → 切回，
两值原样保持；全新数据下 JF-17 预设正确（配平关 + 油门反转）、AH-64D 预设正确（配平开 + 油门正常）。

---

## v1.6.0 —— F-16C / F/A-18C 双端操作界面（2026-12-31）

| 项 | 值 |
|---|---|
| `versionName` / `versionCode` | `1.6.0` / `20`（Android） |
| 真机验证 | Pixel 6a：F-16C 16 键 + F/A-18C 16 键逐一按住读 `/input`，全部命中预期位掩码（含 bit34–39），松手清零；JF-17 / AH-64D 战斗页截图回归无变化 |
| iPad 验证 | `check-yoke.py https://127.0.0.1:8443/yoke` **91/91 通过**；F-16C/F-18C 各 6 行不压脚舵、bit34/bit38 高位按钮正确 |

**这一版包含**：

1. **四机型独立**：校准页 JF-17 / F-16C / F/A-18C / AH-64D 四选；手感参数按机型分键存（`yk_F16C_*` / `yk_FA18C_*`、`yoke.F16C.*` / `yoke.FA18C.*`），战斗页视觉尺寸按 `aircraft` 四路独立取值，绝不共用。
2. **F-16C**：无手动襟翼 → 起降页隐藏襟翼↑↓，改为 `NWS/步进` + `桨形开关`；战斗页发射四键 + `CMS 前/后/左/右` + `TMS↑ 锁定` + 雷达光标四向 + `MSL 步进 / 格斗 / 桨形开关`。Slap Switch 只有一条投放命令，箔条/热诱类型由 CMS 档位决定。
3. **F/A-18C**：起降页保留襟翼↑↓；战斗页箔条/热诱是**两条独立命令**（布撒前/后），武器用 `AIM-120 / AIM-7 / 响尾蛇 / 机炮` 四颗直选键，另有 `上锁/解锁(Cage/Uncage)`、`解除锁定/NWS`、`桨形开关`、`TDC 按下` + TDC 四向。
4. **按钮预算**：新增 BTN35–40（bit34–39），与 vJoy 40 键、`beacon.MAX_BUTTONS=40`、`vjoy_out.MAX_BTN=40` 对齐；`YokeController.BUTTON_COUNT` 34→40；iPad 端位掩码从 `(1 << bit)` 改 `Math.pow(2, bit)`，修复 bit31+ 高位按钮。
5. 文档：`docs/BINDING.md` §10（含 JF-17 四条设计规矩与完整绑键表）、`docs/KEY-MEANINGS.md` §8、`docs/HANDOFF.md` 踩坑 22–23、`docs/YOKE-IPAD.md` 机型表。
