package com.fengzijie.dcsperipheral.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.fengzijie.dcsperipheral.input.Aircraft
import com.fengzijie.dcsperipheral.input.YokeSettings
import com.fengzijie.dcsperipheral.input.YokeState
import java.util.Locale

/** 按钮编号 = vJoy 按钮号 - 1。改这里就等于改 DCS 里绑哪个键。 */
object YokeBtn {
    const val FLAPS_UP = 0
    const val FLAPS_DOWN = 1
    const val GEAR = 2

    // 战斗页。编号必须和 vJoy 里配的按钮号对齐（1 起算），DCS 里绑的也是这个。
    // 3,5,6 是当前用到的。4 号空着留给 TDC 右（见下）；7..9 原本占给「目标选择 /
    // 雷达模式」，现在直接拿来当 TDC 四向，不新增编号、不动已绑好的键。
    const val WEAPON_SWITCH = 3        // 武器切换 → DCS：S8: Change Weapons（单向循环）
    const val LOCK = 5                 // 雷达锁定目标（T5_Press: Lock Target）
    const val FIRE = 6                 // 武器投放（S3: Weapon Launch）

    // TDC 雷达光标四向（v1.3.4 新增）。JF-17 的 TDC 是节流阀上的 T5 四向帽，
    // DCS 里把四个方向各绑到「TDC Slew Up / Down / Left / Right」。手机没有实体
    // 四向帽，用四个瞬时按钮按住即持续移动光标（guardMs=0，按住就动）。
    // 4 号是之前特意留空的武器槽，7..9 是原本占的雷达/目标位，正好拿来当 TDC
    // 四向，全部落在已确认可用的 1..15 号范围内，无需改 vJoy 配置。
    const val TDC_RIGHT = 4            // TDC 右 → DCS：TDC Slew Right
    const val TDC_UP = 7              // TDC 上 → DCS：TDC Slew Up
    const val TDC_DOWN = 8            // TDC 下 → DCS：TDC Slew Down
    const val TDC_LEFT = 9            // TDC 左 → DCS：TDC Slew Left

    // 10 而不是 7：7..9 现在给 TDC 四向占了，对抗措施虽然后加，
    // 但编号顺序一旦重排，DCS 里已经绑好的键就全废了。
    // 2026-12-05：箔条和热诱拆开（用户要求）。语义从「干扰弹」收窄为「箔条」，
    // 现有 BTN11 → T2_Backward 绑定原样保留，不用迁移。
    const val COUNTERMEASURE = 10      // 箔条投放（T2 程序投放）

    // 11 而不是「把 6 拆成两个」：BTN7 早就在 DCS 里绑过了，改它的含义等于
    // 让所有机型配置悄悄失效。机炮另起一个新号，老绑定原样保留（只改语义，
    // 见 BINDING.md 的迁移说明），7..9 的预留位继续不动。
    const val GUN_FIRE = 11            // 机炮（扳机），与 FIRE 的「武器投放」分开

    // 12..14：起降页的减速板 / 机轮刹车（v1.3.0 新增）。继续往后排、不插队，
    // 以免和战斗页已用的 7..11 打架，DCS 里绑好的键不废。
    const val SPEED_BRAKE_OPEN = 12    // 减速板开  → DCS：Speed Brake Extend
    const val SPEED_BRAKE_CLOSE = 13   // 减速板收  → DCS：Speed Brake Retract
    const val WHEEL_BRAKE = 14         // 机轮刹车（按住=刹车，松手=释放）→ DCS：Wheel Brake

    // 15：热诱（v1.4.3 新增）。JF-17 只有一条对抗措施投放命令（T2 向后），
    // 投箔条还是热诱取决于左 MFCD「CMBT」页选的程序（CH / FL / CH+FL），
    // DCS 键位层面分不开。所以两个键在 DCS 里都绑 T2_Backward，投放前先在
    // CMBT 页把程序切到想要的类型。bit 分开是为了：①两端 UI 各自独立显示；
    // ②以后 DCS 出独立命令（或换机型）时可以各自改绑，不用再动 UI。
    const val FLARE = 15               // 热诱投放 → DCS：T2_Backward（与箔条同一条命令）

    // ---- AH-64D HOTAS（v1.4.5 新增，2026-12-05）----
    // 继续顺排、不插队：DCS 里各机型的绑定本来就是分开存的，JF-17 那 16 个位
    // 一个都不动。命令名按 DCS AH-64D Pilot 分类（手册 p.360/370/374/416、
    // DCS 官方 mini-update 与社区实测核对），绑定时搜括号里的实际名。
    // v1.5.2（2026-12-21）：原 FTR（力配平释放 R/上）改为「取消保持」——
    // 杆位配平由起降页的软配平（按住捕获/清除）负责，战斗页不重复放；
    // 保持开关只留 AT/AL 两档和取消。DCS 里 BTN17 改绑力配平开关的 D/后。
    const val HOLD_CANCEL = 16         // 保持开关 D/后：取消姿态/高度保持（脉冲）
    const val WAS_GUN = 17             // 武器选择 上：Weapon Action Switch - G/Up
    const val WAS_RKT = 18             // 武器选择 左：Weapon Action Switch - RKT/Left
    const val WAS_MSL = 19             // 武器选择 右：Weapon Action Switch - MSL/Right
    const val TRIGGER_GUARD = 20       // 扳机保险盖：Trigger Guard Open/Close（脉冲切换）
    const val APACHE_TRIGGER_1 = 21    // 扳机一档：Gun Trigger 1st Detent（按住=开火/发射）
    const val APACHE_TRIGGER_2 = 22    // 扳机二档：Gun Trigger 2nd Detent（Override）

    // v1.4.6：力配平开关的左/右两档（手册 p.89「Trimmen/Halten-Schalter」）
    // AT 左 = 姿态保持开关，AL 右 = 高度保持开关，二者都是脉冲切换。
    // 和已有的 FTR（R/前 释放并置新中位）合起来，力配平开关四个方向就齐了
    // （D/后 取消保持暂时不做：一次键位预算换一个用得少的动作，不划算）。
    const val ATTITUDE_HOLD = 23       // 姿态保持 AT/左：Force Trim/Hold - Attitude Hold（脉冲切换）
    const val ALTITUDE_HOLD = 24       // 高度保持 AL/右：Force Trim/Hold - Altitude Hold（脉冲切换）

    // ---- AH-64D 炮手（CPG/TEDAC，v1.5.1 新增，2026-12-21）----
    // 依据 2026-12-21 用户提供的 DCS 控制配置导出（飞行控制HTML/AH-64D_BLK_II_CPG/，已逐条核对命令存在），
    // 命令在 DCS「AH-64D 副驾驶炮手」分类里搜括号里的名。
    // 一个 vJoy 按钮只能绑一条命令（用户确认），所以每个键独占一个编号；
    // 光标四向复用 TDC_*（DCS 里按炮手配置绑到 RHG 手动跟踪开关），
    // LRF 复用 LOCK（BTN6），WAS/扳机复用 17..22 —— 编号不新增、只加 25..29。
    const val SENSOR_FCR = 25          // 炮手：RHG 频道选择开关 - FCR（脉冲）
    const val SENSOR_HMD = 26          // 炮手：RHG 频道选择开关 - HMD（脉冲）
    const val SENSOR_TADS = 27         // 炮手：RHG 频道选择开关 - TADS（脉冲）
    const val FOV_WIDE = 28            // 炮手：LHG TADS FOV 开关 - W(宽)（脉冲）
    const val FOV_NARROW = 29          // 炮手：LHG TADS FOV 开关 - N(窄)（脉冲）

    // ---- 通用（v1.5.4 新增，2026-12-21）----
    // 30 号起超出原 30 键预算。vJoy 设备已由用户在 Configure vJoy 里扩到
    // 40 键；tools/beacon.py 与 tools/vjoy_out.py 的位掩码上限同步放宽到 40。
    // v1.5.5：App 侧按钮位掩码已从 Int 改 Long（YokeController），BTN32 起不再受限。
    const val TRIM_RESET = 30          // BTN31：DCS「配平 - 复位」（脉冲）——
                                       // 关陀螺仪用箭头（键盘飞行命令）飞时，
                                       // 被 ramp 出去的杆量靠它一键回中

    // ---- AH-64D 炮手（v1.5.5 新增，2026-12-21）----
    // 依据 DCS 官方手册：LRFD 触发器第一段 = 测距（3 个脉冲），第二段 =
    // 持续照射（地狱火末段导引 + 启动 TSE 提前量）。两条命令各占一键。
    const val LASE = 31                // BTN32：RHG LRF 按钮 - 第二段（切换保持：
                                       // 点一下开始照射，再点一下停止）
    const val FOV_M = 32               // BTN33：LHG TADS FOV 开关 - M (中)（脉冲）
    const val FOV_ZOOM = 33            // BTN34：LHG TADS FOV 开关 - Z (变焦)（脉冲）

    // ---- BTN35-40（bit34-39）：F-16C / F/A-18C 专属 HOTAS（2026-12-31）----
    // DCS 的输入绑定按机型分开存，同一个 vJoy 编号在 F-16C 与 F/A-18C 里绑各自
    // 的命令，互不覆盖；已有 BTN1-34 一个都不动（不重排、不废掉已绑好的键）。
    // 以下两组常量是**同一批编号的语义别名**，不要同时在一架飞机上使用。
    //
    // F-16C（命令名核对自 飞行控制HTML/F-16C_50/ 与 Chuck's Guide Part 9 HOTAS）：
    const val F16_CMS_FWD = 34         // BTN35：对抗管理开关 - 前（CMS 前，程序/箔条）
    const val F16_CMS_AFT = 35         // BTN36：对抗管理开关 - 后（CMS 后，程序/热诱）
    const val F16_CMS_LEFT = 36        // BTN37：对抗管理开关 - 左
    const val F16_CMS_RIGHT = 37       // BTN38：对抗管理开关 - 右
    const val F16_DOGFIGHT = 38        // BTN39：格斗/导弹超控开关 - 格斗
    const val F16_PADDLE = 39          // BTN40：闸式开关 - 按下（桨形开关，自动驾驶解除）

    // F/A-18C（命令名核对自 飞行控制HTML/FA-18C_hornet/ 与 Chuck's Guide Part 2 / 9）：
    const val F18_SEL_AIM120 = 34      // BTN35：选择AIM-120
    const val F18_SEL_AIM7 = 35        // BTN36：选择AIM-7
    const val F18_SEL_AIM9 = 36        // BTN37：选择响尾蛇
    const val F18_SEL_GUN = 37         // BTN38：选择机炮
    const val F18_UNCAGE = 38          // BTN39：上锁/解锁按钮（Cage/Uncage，AIM-9 导引头）
    const val F18_UNDESIGNATE = 39     // BTN40：解除锁定/前轮转向 开关（Undesignate/NWS）

    // ---- BTN35-40（bit34-39）：AH-64D 辅助 HOTAS 语义别名（2026-12-31）----
    // 依据 飞行控制HTML/AH-64D_BLK_II_{PLT,CPG}/ 准确导出。DCS 输入绑定按机型
    // + 座位分开存，同一编号在 AH-64D / F-16C / F/A-18C 里各绑各的，互不覆盖；
    // 已有 BTN1-34 一个都不动，iPad「阿帕奇」辅助面板用同一批位号。
    const val AH_SIGHT_LINK = 34       // BTN35：炮手 RHG 瞄准具选择 - LINK / 驾驶员 瞄准具选择 - LINK/下
    const val AH_WAS_A = 35            // BTN36：炮手 LHG WAS - A(空对空) / 驾驶员 武器动作开关 - A/下
    const val AH_CURSOR_ENTER = 36     // BTN37：炮手 RHG 光标输入按钮 / 驾驶员 光标输入 - 按下
    const val AH_REACT_SEARCH = 37     // BTN38：炮手 LHG 反应搜索按钮 / 驾驶员 反应搜索开关 - 按下
    const val AH_FCR_GMT = 38          // BTN39：炮手 LHG 火控雷达模式 - GMT / 驾驶员 火控雷达模式 - GTM/上
    const val AH_FCR_AMT = 39          // BTN40：炮手 LHG 火控雷达模式 - AMT / 驾驶员 火控雷达模式 - ATM/下

    // 已用编号在 AH-64D 下的语义别名（AH-64D 导出里未绑定，不碰其他机型）
    const val AH_HOLD_RELEASE = 3      // BTN4：杆力配平/保持模式开关 - R/上（释放并置新中位）
    const val AH_CMDS_FWD = 11         // BTN12：CMDS 开关 - 向前/中立
    const val AH_CMDS_AFT = 12         // BTN13：CMDS 开关 - 向后/中立
}

/**
 * 飞行页 —— 手握着手机不放就能完成全部操作。
 *
 * 版面从左到右按「离手多远」排：油门贴在左边缘（左拇指），杆位盘居中
 * （只是显示，不用碰），解锁/状态/校零/调参在右侧，按钮在左右两端。
 * （视角摇杆已移除：用户买了头瞄，看视角交给头瞄。）
 *
 * 杆位盘在这一页只显示不响应触摸 —— 飞行中误触一个可交互区域比少一个
 * 功能危险得多。
 */
@Composable
fun YokeScreen(
    st: YokeState,
    set: YokeSettings,
    onThrottle: (Float) -> Unit,
    onRudder: (Float) -> Unit,
    onRudderRelease: () -> Unit,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
    onToggleArm: () -> Unit,
    onCalibrate: () -> Unit,
    onSettings: () -> Unit,
    onTrimCapture: () -> Unit,
    onTrimClear: () -> Unit,
    onToggleTilt: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(modifier = modifier.fillMaxSize(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        // ---------------- 左：油门 ----------------
        ThrottleStrip(
            value = st.throttle,
            taken = st.throttleTaken,
            armed = st.armed,
            onNudge = onThrottle,
            modifier = Modifier.width(62.dp).fillMaxHeight(),
        )

        // ---------------- 中：杆位 + 动作按钮（脚舵已移至右列底部） ----------------
        Column(Modifier.weight(1f).fillMaxHeight()) {
            StickPad(
                rollDeg = st.rollDeg,
                pitchDeg = st.pitchDeg,
                rudder = st.rudder,
                rangeDeg = set.rangeDeg,
                armed = st.armed,
                modifier = Modifier.weight(1f).fillMaxWidth(),
            )
            Spacer(Modifier.height(5.dp))
            // 配平 + 起落架在上，襟翼在下：都是两键一行，按钮变宽更好按。
            // 脚舵挪到右下角后这条占的还是中列，加高只会吃杆位盘，所以
            // 拆两行纯粹是操作分组：上面「构型选择」，下面「襟翼收放」。
            // 配置页关掉配平时不占位，起落架独占一行。
            Row(
                Modifier.fillMaxWidth().height(46.dp),
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                if (set.trimOn) {
                    TrimButton(
                        trim = st.trimY,
                        enabled = st.armed,
                        onCapture = onTrimCapture,
                        onClear = onTrimClear,
                        modifier = Modifier.weight(1f),
                    )
                }
                HoldButton(
                    text = "起落架",
                    sub = "收放",
                    enabled = st.armed,
                    onDown = { onButtonDown(YokeBtn.GEAR) },
                    onUp = { onButtonUp(YokeBtn.GEAR) },
                    modifier = Modifier.weight(1f),
                )
            }

            Spacer(Modifier.height(5.dp))
            // F-16C 没有手动襟翼（前缘襟翼由 FCS 自动控制），DCS 里也没有
            // 襟翼收/放命令 —— 起降页不显示襟翼键，换成 F-16 侧杆上真正
            // 用于地面/起飞的「NWS/导弹步进」与「桨形开关（自动驾驶解除）」。
            // 其余机型原有两键一行不动（JF-17 / F/A-18C 襟翼↑↓，AH-64D 沿用）。
            Row(
                Modifier.fillMaxWidth().height(46.dp),
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                if (set.aircraft == Aircraft.F16C) {
                    HoldButton(
                        text = "NWS/步进",
                        sub = "前轮转向·MSL STEP",
                        enabled = st.armed,
                        onDown = { onButtonDown(YokeBtn.WEAPON_SWITCH) },
                        onUp = { onButtonUp(YokeBtn.WEAPON_SWITCH) },
                        modifier = Modifier.weight(1f),
                    )
                    HoldButton(
                        text = "桨形开关",
                        sub = "自动驾驶解除",
                        enabled = st.armed,
                        onDown = { onButtonDown(YokeBtn.F16_PADDLE) },
                        onUp = { onButtonUp(YokeBtn.F16_PADDLE) },
                        modifier = Modifier.weight(1f),
                    )
                } else {
                    HoldButton(
                        text = "襟翼↑",
                        sub = "收起",
                        enabled = st.armed,
                        onDown = { onButtonDown(YokeBtn.FLAPS_UP) },
                        onUp = { onButtonUp(YokeBtn.FLAPS_UP) },
                        modifier = Modifier.weight(1f),
                    )
                    HoldButton(
                        text = "襟翼↓",
                        sub = "放下",
                        enabled = st.armed,
                        onDown = { onButtonDown(YokeBtn.FLAPS_DOWN) },
                        onUp = { onButtonUp(YokeBtn.FLAPS_DOWN) },
                        modifier = Modifier.weight(1f),
                    )
                }
            }

        }

        // ---------------- 右：解锁 / 状态 / 视角 ----------------
        // 272 → 340dp：为了给右下角脚舵拉宽（横向行程越大越精），整列跟着加宽，
        // 列里其它控件都是 fillMaxWidth，自动一起变宽。
        Column(Modifier.width(340.dp).fillMaxHeight()) {
            ArmButton(armed = st.armed, ready = st.ready, onClick = onToggleArm)

            Spacer(Modifier.height(4.dp))
            // 陀螺仪总开关：一键切断体感杆舵（横滚/俯仰/拧手机都来自同一个
            // 传感器），只留触摸控件。贴着解锁键放 —— 它和解锁是一对开关：
            // 先定「传感器要不要用」，再定「用的时候发不发数据」，
            // 都在最顺手的第一眼位置，不用往列底找。
            Chip(
                text = if (set.tiltOn) "陀螺仪 开 · 体感杆舵" else "陀螺仪 关 · 杆舵回中",
                on = set.tiltOn,
                onClick = onToggleTilt,
                modifier = Modifier.fillMaxWidth(),
            )

            Spacer(Modifier.height(3.dp))
            VjoyLine(st.vjoy)

            Spacer(Modifier.height(2.dp))
            // 有提示时优先显示提示：自动上锁的原因比链路数字重要得多
            if (st.notice != null) {
                Text(
                    text = st.notice,
                    color = Ink.Amber,
                    fontSize = 10.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            } else {
                Text(
                    text = "链路 ${st.rttMs} ms · ${fmt1(st.hz)} Hz",
                    color = Ink.Dim,
                    fontSize = 10.sp,
                    fontFamily = FontFamily.Monospace,
                    maxLines = 1,
                )
            }

            Spacer(Modifier.height(4.dp))
            // 间距从 4dp 拉到 10dp：光靠长按还不够，手指从状态区滑出来时先
            // 撞到空白区域，比直接压在按钮上更容易「反应过来就松手」。
            Spacer(Modifier.height(10.dp))
            // 减速板 + 机轮刹车：移到「校零」与「解锁」之间 —— 都是起降/地面整备类操作，
            // 和右侧的解锁、校零放一组，比塞在中间杆位区更顺手。
            // 减速板是「按下型」两键（开/收），机轮刹车是「保持型」按住=刹车。
            Row(
                Modifier.fillMaxWidth().height(46.dp),
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                HoldButton(
                    text = "减速板开",
                    sub = "展开",
                    enabled = st.armed,
                    onDown = { onButtonDown(YokeBtn.SPEED_BRAKE_OPEN) },
                    onUp = { onButtonUp(YokeBtn.SPEED_BRAKE_OPEN) },
                    modifier = Modifier.weight(1f),
                )
                HoldButton(
                    text = "减速板收",
                    sub = "收起",
                    enabled = st.armed,
                    onDown = { onButtonDown(YokeBtn.SPEED_BRAKE_CLOSE) },
                    onUp = { onButtonUp(YokeBtn.SPEED_BRAKE_CLOSE) },
                    modifier = Modifier.weight(1f),
                )
                HoldButton(
                    text = "轮刹",
                    sub = "按住刹车",
                    enabled = st.armed,
                    onDown = { onButtonDown(YokeBtn.WHEEL_BRAKE) },
                    onUp = { onButtonUp(YokeBtn.WHEEL_BRAKE) },
                    modifier = Modifier.weight(1f),
                )
            }
            Spacer(Modifier.height(4.dp))
            Row(Modifier.fillMaxWidth().height(36.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                LockChip(
                    text = if (st.hasNeutral) "长按·重新校零" else "长按·校零",
                    on = !st.hasNeutral,
                    onRun = onCalibrate,
                    modifier = Modifier.weight(1f),
                )
                if (set.aircraft == Aircraft.AH64D) {
                    // 配平复位（v1.5.4，用户指定替代「调参」——从没用过）：
                    // 长按发 BTN31 脉冲 → DCS「配平 - 复位」（控制列表里
                    // LCtrl+T，类别"配平，飞行操纵"），把 DCS 内部杆量与
                    // 物理摇杆重新同步。关陀螺仪用箭头（键盘飞行命令）飞时，
                    // 被 ramp 出去的杆量在 DCS 侧，App 的校零管不到，
                    // 只有这条命令能让它一键回中。
                    // 调参入口不丢：顶栏「校准」页仍在。
                    LockChip(
                        text = "长按·配平复位",
                        on = false,
                        onRun = {
                            onButtonDown(YokeBtn.TRIM_RESET)
                            onButtonUp(YokeBtn.TRIM_RESET)
                        },
                        modifier = Modifier.weight(1f),
                    )
                } else {
                    LockChip(
                        text = "长按·调参",
                        on = false,
                        onRun = onSettings,
                        modifier = Modifier.weight(1f),
                    )
                }
            }

            Spacer(Modifier.weight(1f))
            Row(
                Modifier.fillMaxWidth().height(44.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    "脚舵",
                    color = if (st.armed) Ink.Amber else Ink.Dim,
                    fontSize = 10.sp,
                    maxLines = 1,
                    softWrap = false,
                    modifier = Modifier.width(30.dp),
                )
                RudderBar(
                    value = st.rudder,
                    enabled = st.armed,
                    onSet = onRudder,
                    onRelease = onRudderRelease,
                    modifier = Modifier.weight(1f).fillMaxHeight(),
                )
            }
        }
    }
}

/**
 * vJoy 状态行。
 *
 * 操纵链有五跳（手机→桥接→vjoy_out→驱动→DCS），任一跳断了现象都是
 * 「杆不动」。这一行专门用来指出断在第几跳之后，省掉一轮瞎猜。
 */
@Composable
private fun VjoyLine(state: Int) {
    when (state) {
        1 -> StatusDot(Ink.Teal, "虚拟摇杆就绪", Ink.Dim)
        2 -> StatusDot(Ink.Amber, "摇杆缺轴 · 查 Configure vJoy", Ink.Amber)
        else -> StatusDot(Ink.Amber, "虚拟摇杆未运行 · 杆不会动", Ink.Amber)
    }
}

/**
 * 解锁开关。默认撑满父宽度、46dp 高（起降页用）；战斗页嫌它太占地方，
 * 通过 [modifier] / [height] 收窄，不影响起降页的原有尺寸。
 */
@Composable
fun ArmButton(
    armed: Boolean,
    ready: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    height: Dp = 46.dp,
) {
    val bg = when {
        armed -> Ink.Red.copy(alpha = 0.18f)
        ready -> Ink.Teal.copy(alpha = 0.14f)
        else -> Ink.Surface
    }
    val line = when {
        armed -> Ink.Red
        ready -> Ink.Teal
        else -> Ink.Line
    }
    val fg = when {
        armed -> Ink.Red
        ready -> Ink.Teal
        else -> Ink.Dim
    }
    Box(
        modifier = modifier
            .fillMaxWidth()
            .height(height)
            .clip(RoundedCornerShape(10.dp))
            .background(bg)
            .border(1.5.dp, line, RoundedCornerShape(10.dp))
            .clickable(enabled = ready) { onClick() },
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = when {
                armed -> "已解锁 · 点此上锁"
                ready -> "点击解锁（开始操纵）"
                else -> "先校零才能解锁"
            },
            color = fg,
            fontSize = 14.sp,
            fontWeight = FontWeight.Medium,
            textAlign = TextAlign.Center,
        )
    }
}

/**
 * 校准页 —— 上电后调一次，之后偶尔重新校零。
 *
 * 和飞行页分开，是因为飞行页要留给真正会动的控件。两页共用同一个杆位盘，
 * 所以「这一页看着居中，那一页也一定居中」。
 *
 * 2026-12-05 起顶部多一行机型选择（JF-17 / AH-64D）：只套用机型相关的
 * 手感预设，DCS 键位仍按机型在 DCS 里各自绑，见 BINDING.md。
 */
@Composable
fun CalibScreen(
    st: YokeState,
    set: YokeSettings,
    onSettings: (YokeSettings) -> Unit,
    onCalibrate: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(modifier = modifier.fillMaxSize(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        // 正方形：杆位盘的横纵增益必须一致，否则「推一半」在两轴上看着不一样
        Box(Modifier.weight(1f).fillMaxHeight(), contentAlignment = Alignment.Center) {
            StickPad(
                rollDeg = st.rollDeg,
                pitchDeg = st.pitchDeg,
                rudder = st.rudder,
                rangeDeg = set.rangeDeg,
                armed = st.armed,
                modifier = Modifier.fillMaxHeight().aspectRatio(1f),
            )
        }
        Column(
            Modifier
                .width(392.dp)
                .fillMaxHeight()
                // 参数行加了一行就会顶到折叠线以下。滚动是廉价的保险，
                // 免得以后再加参数时又要在小屏上排查「看不见的那一项」。
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(5.dp),
        ) {
            // 机型选择（2026-12-05 起，2026-12-31 扩到四机）：直接选机型套用
            // 手感预设；每机型参数独立存，切换时先存旧再读新，互不污染。
            // 两行两列，避免四颗挤成一行字被裁。
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Chip(
                    text = "JF-17 枭龙",
                    on = set.aircraft == Aircraft.JF17,
                    onClick = { onSettings(Aircraft.apply(Aircraft.JF17, set)) },
                    modifier = Modifier.weight(1f),
                )
                Chip(
                    text = "F-16C 蝰蛇",
                    on = set.aircraft == Aircraft.F16C,
                    onClick = { onSettings(Aircraft.apply(Aircraft.F16C, set)) },
                    modifier = Modifier.weight(1f),
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Chip(
                    text = "F/A-18C 大黄蜂",
                    on = set.aircraft == Aircraft.FA18C,
                    onClick = { onSettings(Aircraft.apply(Aircraft.FA18C, set)) },
                    modifier = Modifier.weight(1f),
                )
                Chip(
                    text = "AH-64D 阿帕奇",
                    on = set.aircraft == Aircraft.AH64D,
                    onClick = { onSettings(Aircraft.apply(Aircraft.AH64D, set)) },
                    modifier = Modifier.weight(1f),
                )
            }
            Text(
                text = Aircraft.hint(set.aircraft),
                color = Ink.Dim,
                fontSize = 10.sp,
                modifier = Modifier.padding(horizontal = 2.dp),
            )
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Chip(
                    text = if (st.hasNeutral) "重新校零" else "校零",
                    on = !st.hasNeutral,
                    onClick = onCalibrate,
                    modifier = Modifier.weight(1.1f),
                )
                Chip(
                    text = if (set.pitchOnly) "仅俯仰 开" else "仅俯仰 关",
                    on = set.pitchOnly,
                    onClick = { onSettings(set.copy(pitchOnly = !set.pitchOnly)) },
                    modifier = Modifier.weight(1f),
                )
                Chip(
                    // 只控制「拧手机/拧手腕」这个来源。滑块在飞行页上始终可用 ——
                    // 关掉拧动的人不应该连脚舵一起失去。
                    text = if (set.backSaddle) {
                        if (set.rudderOn) "拧手腕脚舵 开" else "拧手腕脚舵 关"
                    } else {
                        if (set.rudderOn) "拧手机 开" else "拧手机 关"
                    },
                    on = set.rudderOn,
                    onClick = { onSettings(set.copy(rudderOn = !set.rudderOn)) },
                    modifier = Modifier.weight(1.3f),
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Chip(
                    text = "横握",
                    on = !set.backSaddle && set.swapAxes,
                    onClick = { onSettings(set.copy(backSaddle = false, swapAxes = true)) },
                    modifier = Modifier.weight(1f),
                )
                Chip(
                    text = "竖握",
                    on = !set.backSaddle && !set.swapAxes,
                    onClick = { onSettings(set.copy(backSaddle = false, swapAxes = false)) },
                    modifier = Modifier.weight(1f),
                )
                Chip(
                    text = "背鞍横屏",
                    on = set.backSaddle,
                    onClick = { onSettings(set.copy(backSaddle = true)) },
                    modifier = Modifier.weight(1.4f),
                )
            }
            if (set.backSaddle) {
                Text(
                    text = "背鞍：音量下=校零 · 音量上=解锁/上锁（1短震=校零好，2短震=解锁好，1长震=上锁，3短震=失败）。后拉=俯仰，左压=横滚（仅俯仰开启时归零），拧手腕=脚舵。此页内音量键不再调媒体音量。",
                    color = Ink.Dim,
                    fontSize = 10.sp,
                    modifier = Modifier.padding(horizontal = 2.dp),
                )
            }
            // 配平开关单独占一行：这是「飞直升机还是固定翼」的机型级选择，
            // 和左右/前后那些手感微调不是一回事，混在一行里容易被看漏。
            // 关掉时飞行页上连按钮都不出现，同时把配平量清零。
            Chip(
                text = if (set.trimOn) "配平 开（直升机）" else "配平 关（固定翼）",
                on = set.trimOn,
                onClick = { onSettings(set.copy(trimOn = !set.trimOn)) },
                modifier = Modifier.fillMaxWidth(),
            )
            // 四个方向开关分两行两列，比挤成一行四个窄条好点
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Chip(
                    text = if (set.invertX) "左右 反转" else "左右 正常",
                    on = set.invertX,
                    onClick = { onSettings(set.copy(invertX = !set.invertX)) },
                    modifier = Modifier.weight(1f),
                )
                Chip(
                    text = if (set.invertY) "前后 反转" else "前后 正常",
                    on = set.invertY,
                    onClick = { onSettings(set.copy(invertY = !set.invertY)) },
                    modifier = Modifier.weight(1f),
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Chip(
                    text = if (set.invertRudder) "脚舵 反转" else "脚舵 正常",
                    on = set.invertRudder,
                    onClick = { onSettings(set.copy(invertRudder = !set.invertRudder)) },
                    modifier = Modifier.weight(1f),
                )
                Chip(
                    // 这个开关以前只存在于设置结构里，界面上没有入口 —— 等于不存在。
                    // 油门方向反了的人会卡在这里，因为他根本找不到地方翻。
                    text = if (set.throttleInvert) "油门 反转" else "油门 正常",
                    on = set.throttleInvert,
                    onClick = { onSettings(set.copy(throttleInvert = !set.throttleInvert)) },
                    modifier = Modifier.weight(1f),
                )
            }
            // 视角开关已移除：视角交给头瞄，手机端不再发视角轴（见 docs/HANDOFF.md）。
            Stepper(
                label = "拧舵行程",
                value = "${set.rudderRangeDeg.toInt()}°",
                hint = "拧手机多少度算满舵（滑块不受影响）",
                onMinus = {
                    onSettings(set.copy(rudderRangeDeg = (set.rudderRangeDeg - 2f).coerceAtLeast(8f)))
                },
                onPlus = {
                    onSettings(set.copy(rudderRangeDeg = (set.rudderRangeDeg + 2f).coerceAtMost(60f)))
                },
            )

            Stepper(
                label = "行程",
                value = "${set.rangeDeg.toInt()}°",
                hint = "推满要倾斜多少度",
                onMinus = { onSettings(set.copy(rangeDeg = (set.rangeDeg - 1f).coerceAtLeast(8f))) },
                onPlus = { onSettings(set.copy(rangeDeg = (set.rangeDeg + 1f).coerceAtMost(45f))) },
            )
            Stepper(
                label = "死区",
                value = fmt1(set.deadbandDeg) + "°",
                hint = "中位附近多大范围算没动",
                onMinus = { onSettings(set.copy(deadbandDeg = (set.deadbandDeg - 0.5f).coerceAtLeast(0f))) },
                onPlus = { onSettings(set.copy(deadbandDeg = (set.deadbandDeg + 0.5f).coerceAtMost(10f))) },
            )
            Stepper(
                label = "曲线",
                value = String.format(Locale.US, "%.2f", set.expo),
                hint = "大 = 中间更细，末端仍满",
                onMinus = { onSettings(set.copy(expo = (set.expo - 0.05f).coerceAtLeast(0f))) },
                onPlus = { onSettings(set.copy(expo = (set.expo + 0.05f).coerceAtMost(1f))) },
            )
            Stepper(
                label = "脚舵死区",
                value = fmt1(set.rudderDeadbandDeg) + "°",
                hint = "拧手机时中位附近算没动",
                onMinus = {
                    onSettings(set.copy(rudderDeadbandDeg = (set.rudderDeadbandDeg - 0.5f).coerceAtLeast(0f)))
                },
                onPlus = {
                    onSettings(set.copy(rudderDeadbandDeg = (set.rudderDeadbandDeg + 0.5f).coerceAtMost(15f)))
                },
            )
            if (st.notice != null) {
                Text(
                    text = st.notice,
                    color = Ink.Amber,
                    fontSize = 10.sp,
                    modifier = Modifier.padding(horizontal = 2.dp),
                )
            }
        }
    }
}
