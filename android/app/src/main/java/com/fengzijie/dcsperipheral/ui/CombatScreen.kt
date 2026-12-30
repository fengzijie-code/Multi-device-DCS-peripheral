package com.fengzijie.dcsperipheral.ui

import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.fengzijie.dcsperipheral.input.Aircraft
import com.fengzijie.dcsperipheral.input.YokeState

/**
 * 战斗页 —— 交战那几秒钟要用的东西。
 *
 * 2026-11-14 改版：**视角已从手机端移除**（用户买了头瞄，看视角交给头瞄）。
 * 战斗页只剩交战必需项，版面：
 *
 *   油门 | 绿点盘(贴油门右侧) | 中间按钮区 | 右上操作组(发射+雷达TDC)
 *        | 脚舵 ————————————————————— 跨整宽，压在最底下
 *
 * 右上操作组（右手拇指区）从上到下：
 *   ① 发射四键分两行 —— 上行 箔条 | 热诱（对抗措施），下行 机炮 | 武器投放
 *      （2026-12-05 按用户要求把箔条和热诱区分开：原来的单个「干扰弹」拆成
 *      两颗琥珀键，机炮/武器保持红色警示。每个键 122dp 宽，比三键版更宽更好按）；
 *   ② 雷达簇 —— 雷达锁定(左) + TDC 四向菱形(右，方框内)。用户要求
 *      雷达锁定放在四个移动键左侧，四向做成菱形方便拇指推。
 *
 * 中间按钮区只剩：解锁 + 武器切换（单向循环，一个键足够），下方状态条。
 * 雷达锁定 / 箔条 / 热诱 / TDC 四向都挪到了右上操作组，中间留白更干净。
 *
 * 发射拆成**机炮 / 武器投放**两个键：DCS 里 `Trigger`(机炮扳机) 和
 * `Weapon Release`(投放) 本来就是两条独立命令，旧版一个 BTN7 把两者混绑。
 * 编号不重排：BTN7 (`FIRE = 6`) 留给武器投放，机炮新增 BTN12 (`GUN_FIRE = 11`)。
 * TDC 四向占 4/7/8/9 号（原预留位，详见 YokeScreen.kt 的 YokeBtn）。
 *
 * 脚舵在右下角（右列最底部）：和起降页脚舵同一位置，拇指不用跨屏去找。
 * 2026-12-05 从「最底下跨全宽」改过来；右列同步加宽到 340dp 与起降页一致。
 *
 * 右列下半的空位放**只读状态条**：这一页此前完全不显示链路 / vJoy 状态，
 * 交战中断链却看不出来比留白更糟；只读文字不抢触摸区。
 */
@Composable
fun CombatScreen(
    st: YokeState,
    rangeDeg: Float,
    aircraft: String = Aircraft.JF17,
    onThrottle: (Float) -> Unit,
    onRudder: (Float) -> Unit,
    onRudderRelease: () -> Unit,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
    onToggleArm: () -> Unit,
    // 回中（v1.5.3，两机型都有，用户指定）：长按 = captureNeutral，把手机当前
    // 姿态定义为新中立点，杆量瞬间归零——陀螺仪开着飞（倾斜=周期变距）时用。
    // 注意：陀螺仪关掉、用箭头（DCS 键盘飞行命令）飞时杆量在 DCS 内部，
    // 这个键管不到；那个场景要回中得在 DCS 里按「配平-复位」（LCtrl+T）。
    onRecenter: () -> Unit = {},
    modifier: Modifier = Modifier,
) {
    val apache = aircraft == Aircraft.AH64D
    val f16 = aircraft == Aircraft.F16C
    val f18 = aircraft == Aircraft.FA18C

    // ---- 每机型尺寸必须独立！(2026-12-05 事故教训) ----
    // 之前用同一个硬编码值，调阿帕奇把 JF-17 一起改了，用户明确骂过。
    // 四机各自取值，改一边绝不影响另一边。
    //   JF-17  : 发射行 44dp / 脚舵 90dp（用户 v1.4.7 认可，原样不动）
    //   AH-64D : 发射行 56dp / 脚舵 60dp（用户 v1.4.8 认可，原样不动）
    //   F-16C  : 发射行 42dp / 脚舵 60dp（多一行 CMS 四向，行高独立）
    //   F/A-18C: 发射行 42dp / 脚舵 60dp（多一行武器四选，行高独立）
    val fireRowH = when (aircraft) {
        Aircraft.AH64D -> 56.dp
        Aircraft.F16C -> 42.dp
        Aircraft.FA18C -> 42.dp
        else -> 44.dp
    }
    val rudderH = when (aircraft) {
        Aircraft.AH64D -> 60.dp
        Aircraft.F16C -> 60.dp
        Aircraft.FA18C -> 60.dp
        else -> 90.dp
    }
    val selectRowH = 36.dp
    // AH-64D 驾驶员左列多一行 WAS + 一行辅助，行高独立取值（不动炮手 fireRowH / cpgRowH，
    // 更不动 JF-17 / F-16C / F/A-18C）—— 2026-12-05 机型参数隔离规矩。
    val ahPltRowH = 46.dp

    // ---- 座位切换（v1.5.1）：只在 AH-64D 出现 ----
    // DCS 里 AH-64D 驾驶员和副驾驶炮手是两套独立键位配置，同一编号在两个
    // 座位里绑的命令不同。炮手页行高 48dp 独立取值，不与驾驶员 fireRowH
    // 共用（机型/座位参数隔离，2026-12-05 教训）。
    var cpg by rememberSaveable { mutableStateOf(false) }
    val cpgRowH = 48.dp
    // 激光照射状态（v1.5.5）：切换式「照射」键把 vJoy BTN32 保持按下。
    // 切座位时重置 —— 两个座位的激光是同一条链路，换座位还挂着照射多半
    // 不是本意；解锁被断链自动上锁打断时 vJoy 侧本来就不发按钮（b=0），安全。
    var lasing by rememberSaveable(cpg) { mutableStateOf(false) }
    // 切座位或上锁/解锁时强制清掉切换式照射，并通知控制器松开 BTN32：
    // 只重置 UI 状态不够，btnHeld 里还留着 bit31，重新解锁会直接开激光。
    // 与 iPad「阿帕奇」页 setAhSeat / setArmed(false) 语义一致。
    LaunchedEffect(cpg, st.armed) {
        lasing = false
        onButtonUp(YokeBtn.LASE)
    }
    Column(
        modifier = modifier.fillMaxSize(),
        verticalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        // ---------------- 主体：油门 / 绿点盘 / 中间按钮 / 右上操作组 ----------------
        Row(
            modifier = Modifier.weight(1f).fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            ThrottleStrip(
                value = st.throttle,
                taken = st.throttleTaken,
                armed = st.armed,
                onNudge = onThrottle,
                modifier = Modifier.width(62.dp).fillMaxHeight(),
            )

            if (apache) {
                // ---- 左列（v1.5.2 布局改版，用户标注）：解锁放左上角，
                // 下面是「选择类」按钮：武器选择(WAS) + 瞄准方式(传感器/FOV)；
                // 驾驶员额外把保持开关三键放这里（退出/AT/AL）。最左仍是油门，不挤占。
                // 座位切换也挪到本列顶部（紧挨解锁，切座位是同一类准备动作）。
                Column(
                    modifier = Modifier.width(240.dp).fillMaxHeight(),
                    verticalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth().height(30.dp),
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        Chip(text = "驾驶员", on = !cpg, onClick = { cpg = false }, modifier = Modifier.weight(1f))
                        Chip(text = "炮手 CPG", on = cpg, onClick = { cpg = true }, modifier = Modifier.weight(1f))
                    }
                    ArmButton(
                        armed = st.armed,
                        ready = st.ready,
                        onClick = onToggleArm,
                        modifier = Modifier.fillMaxWidth(),
                        height = 42.dp,
                    )
                    if (cpg) {
                        // 炮手：武器选择 + 瞄准方式
                        ApacheWasRow(rowH = cpgRowH, armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        ApacheSensorRow(rowH = cpgRowH, label = "传感器", armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        ApacheFovRow(
                            modifier = Modifier.weight(1f),
                            armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp,
                        )
                    } else {
                        // 驾驶员（2026-12-31 按准确 DCS 导出更正）：
                        // 驾驶员位没有 TEDAC 左手柄，所以没有 FOV 四档；
                        // 但周期变距杆上有「武器动作开关 G/R/M/A」和
                        // 「CMDS 前/后」「保持模式 R/释放」「配平复位」。
                        ApacheTrimRow(rowH = ahPltRowH, armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        ApacheWasRow(rowH = ahPltRowH, armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        ApacheSensorRow(rowH = ahPltRowH, label = "瞄准", armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        ApachePltAuxRow(
                            modifier = Modifier.weight(1f),
                            armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp,
                        )
                    }
                    // 底部 Spacer 已移除（v1.5.6）：FOV 2x2 用 weight 吃掉剩余高度，
                    // 再留 Spacer 会把 FOV 块砍半。
                }
            } else {
                // ---- JF-17 绿点指示（原样保留，贴油门右侧）----
                Column(
                    modifier = Modifier.width(150.dp).fillMaxHeight(),
                    verticalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    BoxWithConstraints(
                        modifier = Modifier.weight(1f).fillMaxWidth(),
                        contentAlignment = Alignment.Center,
                    ) {
                        val side = minOf(maxWidth, maxHeight).coerceAtMost(140.dp)
                        StickPad(
                            rollDeg = st.rollDeg,
                            pitchDeg = st.pitchDeg,
                            rudder = st.rudder,
                            rangeDeg = rangeDeg,
                            armed = st.armed,
                            modifier = Modifier.size(side),
                        )
                    }
                }
            }

            if (apache) {
                // ---- 中间（v1.5.2，用户标注）：杆量指示符放到正中并放大，
                // 只显示不响应触摸；底部保留链路状态条。
                Column(
                    modifier = Modifier.weight(1f).fillMaxHeight(),
                    verticalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    BoxWithConstraints(
                        modifier = Modifier.weight(1f).fillMaxWidth(),
                        contentAlignment = Alignment.Center,
                    ) {
                        val side = minOf(maxWidth, maxHeight).coerceAtMost(230.dp)
                        StickPad(
                            rollDeg = st.rollDeg,
                            pitchDeg = st.pitchDeg,
                            rudder = st.rudder,
                            rangeDeg = rangeDeg,
                            armed = st.armed,
                            modifier = Modifier.size(side),
                        )
                    }
                    // 回中：长按防误触（同校零的 LockChip 门槛 —— 中途误触会把
                    // 当前姿态写成中立点，杆位盘看着居中了，杆量却全错）。
                    // 驾驶员/炮手两个座位都在中间列，所以两座位都可见；
                    // 回中作用于手机倾斜（周期变距），与座位无关。
                    LockChip(
                        text = "长按·回中",
                        on = false,
                        onRun = onRecenter,
                        modifier = Modifier.width(180.dp).align(Alignment.CenterHorizontally),
                    )
                    StatusLine(st = st, modifier = Modifier.align(Alignment.CenterHorizontally))
                }
            } else if (f16) {
                // ---- F-16C 中间：解锁 + 侧杆上真正管用的三个 HOTAS 开关 ----
                // 依据 Chuck's Guide Part 9 HOTAS（p.158/160）与 DCS 控制导出：
                //   NWS A/R DISC MSL STEP：地面前轮转向 / 空中武器站步进（BTN4）；
                //   格斗/导弹超控开关 - 格斗：HUD 同时给出机炮与空空导弹符号（BTN39）；
                //   闸式开关（桨形开关）：按下解除自动驾驶（BTN40）。
                // 注意 F-16 的「解锁开关」是 AIM-9 导引头解锁，不是本 App 的解锁，
                // 不放在这里以免混淆（见 BINDING.md）。
                Box(
                    modifier = Modifier.weight(1f).fillMaxHeight(),
                    contentAlignment = Alignment.Center,
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        ArmButton(
                            armed = st.armed,
                            ready = st.ready,
                            onClick = onToggleArm,
                            modifier = Modifier.width(220.dp),
                            height = 42.dp,
                        )
                        GuardButton(
                            text = "MSL 步进", sub = "NWS·A/R DISC", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.WEAPON_SWITCH) },
                            onUp = { onButtonUp(YokeBtn.WEAPON_SWITCH) },
                            modifier = Modifier.width(270.dp).height(46.dp),
                        )
                        GuardButton(
                            text = "格斗", sub = "DOGFIGHT", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.F16_DOGFIGHT) },
                            onUp = { onButtonUp(YokeBtn.F16_DOGFIGHT) },
                            modifier = Modifier.width(270.dp).height(46.dp),
                        )
                        GuardButton(
                            text = "桨形开关", sub = "自动驾驶解除", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.F16_PADDLE) },
                            onUp = { onButtonUp(YokeBtn.F16_PADDLE) },
                            modifier = Modifier.width(270.dp).height(40.dp),
                        )
                        LockChip(
                            text = "长按·回中", on = false, onRun = onRecenter,
                            modifier = Modifier.width(270.dp),
                        )
                    }
                    StatusLine(st = st, modifier = Modifier.align(Alignment.BottomCenter))
                }
            } else if (f18) {
                // ---- F/A-18C 中间：解锁 + 三个原有侧杆开关 + 回中 ----
                //  上锁/解锁（Cage/Uncage）：AIM-9 导引头解锁/锁定（BTN39）；
                //  解除锁定/NWS：取消目标指定、地面前轮转向（BTN40）；
                //  自动驾驶/前轮转向断开（桨形开关，BTN4）。
                Box(
                    modifier = Modifier.weight(1f).fillMaxHeight(),
                    contentAlignment = Alignment.Center,
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        ArmButton(
                            armed = st.armed,
                            ready = st.ready,
                            onClick = onToggleArm,
                            modifier = Modifier.width(220.dp),
                            height = 42.dp,
                        )
                        GuardButton(
                            text = "上锁/解锁", sub = "CAGE/UNCAGE", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.F18_UNCAGE) },
                            onUp = { onButtonUp(YokeBtn.F18_UNCAGE) },
                            modifier = Modifier.width(270.dp).height(46.dp),
                        )
                        GuardButton(
                            text = "解除锁定", sub = "UNDESIGNATE·NWS", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.F18_UNDESIGNATE) },
                            onUp = { onButtonUp(YokeBtn.F18_UNDESIGNATE) },
                            modifier = Modifier.width(270.dp).height(46.dp),
                        )
                        GuardButton(
                            text = "桨形开关", sub = "自动驾驶断开", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.WEAPON_SWITCH) },
                            onUp = { onButtonUp(YokeBtn.WEAPON_SWITCH) },
                            modifier = Modifier.width(270.dp).height(40.dp),
                        )
                        LockChip(
                            text = "长按·回中", on = false, onRun = onRecenter,
                            modifier = Modifier.width(270.dp),
                        )
                    }
                    StatusLine(st = st, modifier = Modifier.align(Alignment.BottomCenter))
                }
            } else {
                // ---- JF-17 中间：解锁 + 武器切换 + 状态条（原样保留）----
                Box(
                    modifier = Modifier.weight(1f).fillMaxHeight(),
                    contentAlignment = Alignment.Center,
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        ArmButton(
                            armed = st.armed,
                            ready = st.ready,
                            onClick = onToggleArm,
                            modifier = Modifier.width(220.dp),
                            height = 42.dp,
                        )
                        Spacer(Modifier.height(4.dp))
                        // 武器切换：JF-17 只有 S8: Change Weapons 单向循环（占 BTN4）。
                        // guardMs=0 → 瞬时触发，无防误触延时（用户要求）。
                        // v1.5.1：S8 是 JF-17 专属命令，AH-64D 下不再显示（本分支只有 JF-17）。
                        GuardButton(
                            text = "武器切换",
                            sub = "S8",
                            enabled = st.armed,
                            guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.WEAPON_SWITCH) },
                            onUp = { onButtonUp(YokeBtn.WEAPON_SWITCH) },
                            modifier = Modifier.width(270.dp).height(60.dp),
                        )
                        // 回中（v1.5.3 用户指定两机型都加）：长按防误触，
                        // 语义同 AH-64D 页——把当前手机姿态定为新中立点。
                        LockChip(
                            text = "长按·回中",
                            on = false,
                            onRun = onRecenter,
                            modifier = Modifier.width(270.dp),
                        )
                    }
                    StatusLine(st = st, modifier = Modifier.align(Alignment.BottomCenter))
                }
            }

            // ---- 右上操作组：发射三键 + 雷达簇，全部在右手拇指下 ----
            // 视角已移除：用户买了头瞄，看视角交给头瞄（见 docs/HANDOFF.md）。
            // 340dp：和起降页右列同宽。2026-12-05 用户要求战斗页脚舵也放
            // 右下角（与起降一致），脚舵占满这一列宽度，所以列宽跟着对齐。
            Column(
                modifier = Modifier.width(340.dp).fillMaxHeight(),
                verticalArrangement = Arrangement.spacedBy(5.dp),
            ) {
                if (apache) {
                    // ---- 右列（v1.5.2 布局改版，用户标注）：武器发射 +
                    // 武器跟踪瞄准锁定。座位切换挪到了左列顶部（见上）。
                    if (cpg) {
                        // 炮手发射（2026-12-31）：对抗措施 + 保险盖 + 两级扳机（LHG 武器操作开关）
                        // CPG 导出里有独立的「箔条布撒按钮 - 按下」「红外干扰布撒按钮 - 按下」，
                        // 与驾驶员编号相同但 DCS 两座位各绑各的。
                        ApacheCmRow(rowH = cpgRowH, armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        ApacheTriggerRow(rowH = cpgRowH, armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        // 跟踪瞄准锁定：LRF（第一段）= 激光测距，点一下等于"锁定"
                        // 目标；照射（第二段）= 切换式持续激光，地狱火末段导引；
                        // 四向菱形 = RHG 手动跟踪 (MAN TRK) 光标，按住持续移动。
                        // 驾驶员页不放：驾驶员靠头瞄看、不手动推光标
                        //（v1.5.2 用户指定删除）。
                        // v1.5.5 改名：「锁定」→ 原名 LRF（DCS 命令里没有"锁定"
                        // 字样，避免绑键时对不上）。
                        TdcCluster(
                            st = st,
                            lockText = "LRF",
                            lockSub = "测距",
                            laseText = "照射",
                            laseSub = "第二段",
                            laseOn = lasing,
                            onLaseToggle = {
                                lasing = !lasing
                                if (lasing) onButtonDown(YokeBtn.LASE) else onButtonUp(YokeBtn.LASE)
                            },
                            onButtonDown = onButtonDown,
                            onButtonUp = onButtonUp,
                            modifier = Modifier.fillMaxWidth().height(130.dp),
                        )
                    } else {
                        // 驾驶员发射：箔条/热诱（用户指定留右侧）+ 扳机组。
                        // 无光标/锁定组 —— 驾驶员不手动推光标（用户指定删除）。
                        ApacheCmRow(rowH = fireRowH, armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                        ApacheTriggerRow(rowH = fireRowH, armed = st.armed, onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                    }
                } else if (f16) {
                    // ---- F-16C 右列：发射四键 + CMS 对抗管理四向 + TMS/雷达光标簇 ----
                    // F-16 与 JF-17 的关键区别：
                    //  ① 箔条/热诱只有一条「箔条/红外干扰释放按钮」(Slap Switch，BTN11/BTN16
                    //     同绑)，投什么由 CMS 管理开关的程序档位决定 —— 所以多放一排 CMS 四向；
                    //  ② 机炮是「照相枪/机炮扳机 - 第二级」(BTN12)，投放是「武器投放按钮」(BTN7)，
                    //     两条独立命令；
                    //  ③ 锁定用 TMS 上(目标管理开关 - 上，BTN6)，光标四向用「雷达光标开关」
                    //     (BTN8/9/10/5) —— 与 JF-17 的 T5/TDC 不同名，位号一致。
                    F16CmsFireRows(st = st, rowH = fireRowH, selectRowH = selectRowH,
                        onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                    TdcCluster(
                        st = st,
                        lockText = "锁定",
                        lockSub = "TMS↑",
                        tdcSize = 34.dp,
                        onButtonDown = onButtonDown,
                        onButtonUp = onButtonUp,
                        modifier = Modifier.fillMaxWidth().height(122.dp),
                    )
                } else if (f18) {
                    // ---- F/A-18C 右列：发射四键 + 武器四选 + TDC 簇 ----
                    // F/A-18C 与 JF-17 的关键区别：
                    //  ① 箔条/热诱是**两条独立命令**（布撒按钮 - 前箔条 / - 后红外干扰弹），
                    //     BTN11 与 BTN16 各绑各的，不像 JF-17/F-16 共用一条投放命令；
                    //  ② 没有 S8 单向循环，武器靠四颗直选键（AIM-120 / AIM-7 / 响尾蛇 / 机炮，
                    //     BTN35-38）直接选；
                    //  ③ 机炮是「机炮扳机 - 第二级」(BTN12)，投放是「武器释放按钮」(BTN7)；
                    //  ④ 锁定用 TDC 按下(BTN6)，光标用「油门杆目标指定控制器」四向(BTN8/9/10/5)。
                    F18FireRows(st = st, rowH = fireRowH, selectRowH = selectRowH,
                        onButtonDown = onButtonDown, onButtonUp = onButtonUp)
                    TdcCluster(
                        st = st,
                        lockText = "锁定",
                        lockSub = "TDC按下",
                        tdcSize = 34.dp,
                        onButtonDown = onButtonDown,
                        onButtonUp = onButtonUp,
                        modifier = Modifier.fillMaxWidth().height(122.dp),
                    )
                } else {
                // 发射四键分两行：上行 箔条 | 热诱（琥珀，对抗措施），下行 机炮 | 武器（红）。
                // 2026-12-05 按用户要求把箔条和热诱区分开 —— 原来单个「干扰弹」键
                //（COUNTERMEASURE）只保留给箔条，热诱新增 FLARE = 15 / BTN16。
                // JF-17 只有一条 T2 投放命令，投什么由 CMBT 页程序决定，详见 BINDING.md。
                // 全部瞬时触发（guardMs=0）；机炮/武器是不可逆动作用红色警示，对抗措施用琥珀。
                Row(
                    modifier = Modifier.fillMaxWidth().height(fireRowH),
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    GuardButton(
                        text = "箔条",
                        sub = "投放",
                        enabled = st.armed,
                        guardMs = 0,
                        textSp = 17f,
                        subSp = 12f,
                        onDown = { onButtonDown(YokeBtn.COUNTERMEASURE) },
                        onUp = { onButtonUp(YokeBtn.COUNTERMEASURE) },
                        modifier = Modifier.weight(1f).fillMaxHeight(),
                    )
                    GuardButton(
                        text = "热诱",
                        sub = "投放",
                        enabled = st.armed,
                        guardMs = 0,
                        textSp = 17f,
                        subSp = 12f,
                        onDown = { onButtonDown(YokeBtn.FLARE) },
                        onUp = { onButtonUp(YokeBtn.FLARE) },
                        modifier = Modifier.weight(1f).fillMaxHeight(),
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth().height(fireRowH),
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    GuardButton(
                        text = "机炮",
                        sub = "扳机",
                        enabled = st.armed,
                        guardMs = 0,
                        danger = true,
                        textSp = 17f,
                        subSp = 12f,
                        onDown = { onButtonDown(YokeBtn.GUN_FIRE) },
                        onUp = { onButtonUp(YokeBtn.GUN_FIRE) },
                        modifier = Modifier.weight(1f).fillMaxHeight(),
                    )
                    GuardButton(
                        text = "武器",
                        sub = "投放",
                        enabled = st.armed,
                        guardMs = 0,
                        danger = true,
                        textSp = 17f,
                        subSp = 12f,
                        onDown = { onButtonDown(YokeBtn.FIRE) },
                        onUp = { onButtonUp(YokeBtn.FIRE) },
                        modifier = Modifier.weight(1f).fillMaxHeight(),
                    )
                }

                // 雷达簇：雷达锁定(左) + TDC 四向菱形(右，方框内)。
                // 用户要求：雷达锁定放在四个移动键左侧；四向做成菱形方便拇指推。
                // TDC 四向 = JF-17 的 T5/TDC 帽，四个按钮按住即持续移动雷达光标。
                // v1.5.1 抽成 TdcCluster 公共组件（见文件尾部），JF-17/炮手页共用。
                TdcCluster(
                    st = st,
                    lockText = "锁定",
                    lockSub = "雷达",
                    onButtonDown = onButtonDown,
                    onButtonUp = onButtonUp,
                    modifier = Modifier.fillMaxWidth().height(130.dp),
                )
                } // if/else（AH-64D HOTAS / JF-17 发射键 + 雷达簇）到此为止

                // 底部留白：把脚舵推到右列最底，和起降页脚舵同一位置。
                Spacer(Modifier.weight(1f).fillMaxWidth())

                // ---- 脚舵（2026-12-05 移到右下角，与起降页右列底部一致）----
                // 之前在最底下跨全宽、滑块固定 540dp 靠左；现在整条进右列、
                // 滑块占满列宽（340dp），拇指不用横跨屏幕去找脚舵。
                // 按住时以它为准，松开交还给「拧手机」，两者不叠加。
                Row(
                    modifier = Modifier.fillMaxWidth().height(rudderH),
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
}

/**
 * 雷达/目标簇：锁定键（左）+ 四向菱形（右，方框内）。
 *
 * v1.51 从 JF-17 分支抽出来的公共组件：
 *   - JF-17：锁定 = T5_Press（雷达锁定），四向 = TDC Slew，高 130dp；
 *   - AH-64D（v1.5.2）：右列的「武器跟踪瞄准锁定」组 —— 左侧两个键（v1.5.5）：
 *     · LRF（第一段）= 激光测距，点一下 = "锁定"目标（得到距离、TADS 转跟踪）；
 *     · 照射（第二段）= 切换式持续照射，地狱火末段导引靠它（发射前和飞行
 *       全程都要开着）——按住几十秒不现实，所以做成点一下开/再点一下关；
 *     四向 = RHG 手动跟踪 (MAN TRK) 光标，按住持续移动。
 * 四向按钮按住即持续移动光标（guardMs=0）。laseText == null 时不显示照射键
 *（JF-17 没有激光照射，只有单键锁定）。
 */
@Composable
private fun TdcCluster(
    st: YokeState,
    lockText: String,
    lockSub: String,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
    modifier: Modifier = Modifier,
    laseText: String? = null,
    laseSub: String? = null,
    laseOn: Boolean = false,
    onLaseToggle: () -> Unit = {},
    /** 四向箭头边长：JF-17 / AH-64D 沿用原 40dp；F-16C / F/A-18C 多一排按钮，独立取 34dp。 */
    tdcSize: Dp = 40.dp,
) {
    Row(
        modifier = modifier,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        // 左列：锁定键；炮手页加一颗切换式「照射」键（LRF 第二段）叠在下面。
        if (laseText == null) {
            GuardButton(
                text = lockText,
                sub = lockSub,
                enabled = st.armed,
                guardMs = 0,
                onDown = { onButtonDown(YokeBtn.LOCK) },
                onUp = { onButtonUp(YokeBtn.LOCK) },
                modifier = Modifier.width(60.dp).fillMaxHeight(),
            )
        } else {
            Column(
                modifier = Modifier.width(60.dp).fillMaxHeight(),
                verticalArrangement = Arrangement.spacedBy(5.dp),
            ) {
                GuardButton(
                    text = lockText,
                    sub = lockSub,
                    enabled = st.armed,
                    guardMs = 0,
                    onDown = { onButtonDown(YokeBtn.LOCK) },
                    onUp = { onButtonUp(YokeBtn.LOCK) },
                    modifier = Modifier.weight(1f).fillMaxWidth(),
                )
                ToggleButton(
                    text = laseText,
                    sub = laseSub,
                    on = laseOn,
                    enabled = st.armed,
                    onToggle = onLaseToggle,
                    modifier = Modifier.weight(1f).fillMaxWidth(),
                )
            }
        }
        // 方框 + 菱形四向：上 / 左 右 / 下。
        Box(
            modifier = Modifier
                .weight(1f)
                .fillMaxHeight()
                .border(1.dp, Ink.Line, RoundedCornerShape(8.dp))
                .padding(10.dp),
        ) {
            Column(
                modifier = Modifier.fillMaxSize(),
                verticalArrangement = Arrangement.SpaceBetween,
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.Center,
                ) {
                    GuardButton(
                        text = "↑", sub = null, enabled = st.armed, guardMs = 0,
                        onDown = { onButtonDown(YokeBtn.TDC_UP) },
                        onUp = { onButtonUp(YokeBtn.TDC_UP) },
                        textSp = 18f,
                        modifier = Modifier.size(tdcSize),
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    GuardButton(
                        text = "←", sub = null, enabled = st.armed, guardMs = 0,
                        onDown = { onButtonDown(YokeBtn.TDC_LEFT) },
                        onUp = { onButtonUp(YokeBtn.TDC_LEFT) },
                        textSp = 18f,
                        modifier = Modifier.size(tdcSize),
                    )
                    GuardButton(
                        text = "→", sub = null, enabled = st.armed, guardMs = 0,
                        onDown = { onButtonDown(YokeBtn.TDC_RIGHT) },
                        onUp = { onButtonUp(YokeBtn.TDC_RIGHT) },
                        textSp = 18f,
                        modifier = Modifier.size(tdcSize),
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.Center,
                ) {
                    GuardButton(
                        text = "↓", sub = null, enabled = st.armed, guardMs = 0,
                        onDown = { onButtonDown(YokeBtn.TDC_DOWN) },
                        onUp = { onButtonUp(YokeBtn.TDC_DOWN) },
                        textSp = 18f,
                        modifier = Modifier.size(tdcSize),
                    )
                }
            }
        }
    }
}

// ============================ AH-64D 按钮行组件（v1.5.2） ============================
// 布局改版后左列（选择类）和右列（发射类）按逻辑分组，抽成行组件避免两处重复。
// 编号全部沿用 v1.5.1，一个 vJoy 按钮只绑一条命令（用户确认）。

/** 武器选择：WAS 机炮/火箭/导弹（脉冲，驾驶员/炮手共用编号，DCS 两边各绑各的）。 */
@Composable
private fun ApacheWasRow(rowH: Dp, armed: Boolean, onButtonDown: (Int) -> Unit, onButtonUp: (Int) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().height(rowH),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        GuardButton(
            text = "机炮", sub = "WAS↑", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.WAS_GUN) },
            onUp = { onButtonUp(YokeBtn.WAS_GUN) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "火箭", sub = "WAS←", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.WAS_RKT) },
            onUp = { onButtonUp(YokeBtn.WAS_RKT) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "导弹", sub = "WAS→", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.WAS_MSL) },
            onUp = { onButtonUp(YokeBtn.WAS_MSL) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
}

/**
 * 瞄准方式：FCR / HMD / TADS（脉冲）。
 * 炮手 = RHG 频道选择开关；驾驶员 = 瞄准具选择开关（雷泉直选开关），
 * 同一组编号（BTN26/27/28），DCS 两个座位里各绑各的。
 */
@Composable
private fun ApacheSensorRow(rowH: Dp, label: String, armed: Boolean, onButtonDown: (Int) -> Unit, onButtonUp: (Int) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().height(rowH),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        GuardButton(
            text = label, sub = "FCR", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.SENSOR_FCR) },
            onUp = { onButtonUp(YokeBtn.SENSOR_FCR) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = label, sub = "HMD", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.SENSOR_HMD) },
            onUp = { onButtonUp(YokeBtn.SENSOR_HMD) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = label, sub = "TADS", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.SENSOR_TADS) },
            onUp = { onButtonUp(YokeBtn.SENSOR_TADS) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
}

/** TADS 视场：宽 W/中 M/窄 N/变焦 Z（脉冲），2x2 布局（v1.5.6 用户指定）。
 *  M/Z 为 v1.5.5 新增（BTN33/34）。两行均分调用方剩余高度（Modifier.weight 传入），
 *  不再绑固定 rowH —— 2x2 后左列竖向放不下两倍 rowH，会溢出屏幕（真机已踩过）。 */
@Composable
private fun ApacheFovRow(
    modifier: Modifier = Modifier,
    armed: Boolean,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
) {
    val items = listOf(
        "宽 W" to YokeBtn.FOV_WIDE,
        "中 M" to YokeBtn.FOV_M,
        "窄 N" to YokeBtn.FOV_NARROW,
        "变焦 Z" to YokeBtn.FOV_ZOOM,
    )
    Column(
        modifier = modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        items.chunked(2).forEach { rowItems ->
            Row(
                modifier = Modifier.weight(1f).fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(5.dp),
            ) {
                rowItems.forEach { (sub, btn) ->
                    GuardButton(
                        text = "FOV", sub = sub, enabled = armed, guardMs = 0,
                        onDown = { onButtonDown(btn) },
                        onUp = { onButtonUp(btn) },
                        modifier = Modifier.weight(1f).fillMaxHeight(),
                    )
                }
            }
        }
    }
}

/** 驾驶员专属辅助一行四键（2026-12-31）：保持释放 R / 配平复位 / CMDS 前 / CMDS 后。
 *  命令名核对自 飞行控制HTML/AH-64D_BLK_II_PLT/。用 weight 吃掉左列剩余高度，
 *  一行而不是 2×2 —— Pixel 6a 左列已经堆了 4 行，2×2 会把最下面一行挤出屏幕。 */
@Composable
private fun ApachePltAuxRow(
    modifier: Modifier = Modifier,
    armed: Boolean,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
) {
    val items = listOf(
        "释放 R" to YokeBtn.AH_HOLD_RELEASE,
        "配平复位" to YokeBtn.TRIM_RESET,
        "CMDS 前" to YokeBtn.AH_CMDS_FWD,
        "CMDS 后" to YokeBtn.AH_CMDS_AFT,
    )
    Row(
        modifier = modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        items.forEach { (text, btn) ->
            GuardButton(
                text = text, sub = null, enabled = armed, guardMs = 0,
                textSp = 11f,
                onDown = { onButtonDown(btn) },
                onUp = { onButtonUp(btn) },
                modifier = Modifier.weight(1f).fillMaxHeight(),
            )
        }
    }
}

/** 保持开关三键（驾驶员专用，v1.5.2 起放左列）：D 取消保持 / AT 姿态保持 / AL 高度保持。
 *  杆位配平在起降页的软配平（按住捕获/清除），战斗页不再放力配平释放
 *（v1.5.2 用户指定：原 FTR 改成「退出」= 力配平开关 D/后 取消保持）。 */
@Composable
private fun ApacheTrimRow(rowH: Dp, armed: Boolean, onButtonDown: (Int) -> Unit, onButtonUp: (Int) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().height(rowH),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        GuardButton(
            text = "退出", sub = "D·取消保持", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.HOLD_CANCEL) },
            onUp = { onButtonUp(YokeBtn.HOLD_CANCEL) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "姿态保持", sub = "AT←", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.ATTITUDE_HOLD) },
            onUp = { onButtonUp(YokeBtn.ATTITUDE_HOLD) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "高度保持", sub = "AL→", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.ALTITUDE_HOLD) },
            onUp = { onButtonUp(YokeBtn.ALTITUDE_HOLD) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
}

/** 武器发射：保险盖 + 两级扳机（扳机按住持续开火，红色警示）。 */
@Composable
private fun ApacheTriggerRow(rowH: Dp, armed: Boolean, onButtonDown: (Int) -> Unit, onButtonUp: (Int) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().height(rowH),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        GuardButton(
            text = "保险盖", sub = "扳机", enabled = armed, guardMs = 0,
            onDown = { onButtonDown(YokeBtn.TRIGGER_GUARD) },
            onUp = { onButtonUp(YokeBtn.TRIGGER_GUARD) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "扳机", sub = "一档", enabled = armed, guardMs = 0,
            danger = true,
            onDown = { onButtonDown(YokeBtn.APACHE_TRIGGER_1) },
            onUp = { onButtonUp(YokeBtn.APACHE_TRIGGER_1) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "扳机", sub = "二档", enabled = armed, guardMs = 0,
            danger = true,
            onDown = { onButtonDown(YokeBtn.APACHE_TRIGGER_2) },
            onUp = { onButtonUp(YokeBtn.APACHE_TRIGGER_2) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
}

/** 对抗措施：箔条/热诱布撒（脉冲，琥珀）。驾驶员页右列专用（v1.5.2 用户指定留在右侧）。 */
@Composable
private fun ApacheCmRow(rowH: Dp, armed: Boolean, onButtonDown: (Int) -> Unit, onButtonUp: (Int) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().height(rowH),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        GuardButton(
            text = "箔条", sub = "布撒", enabled = armed, guardMs = 0,
            textSp = 17f, subSp = 12f,
            onDown = { onButtonDown(YokeBtn.COUNTERMEASURE) },
            onUp = { onButtonUp(YokeBtn.COUNTERMEASURE) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "热诱", sub = "布撒", enabled = armed, guardMs = 0,
            textSp = 17f, subSp = 12f,
            onDown = { onButtonDown(YokeBtn.FLARE) },
            onUp = { onButtonUp(YokeBtn.FLARE) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
}

// ============================ F-16C / F/A-18C 按钮行组件 ============================

/** 发射四键（两机共用版式，位号一致，DCS 命令名不同）：箔条/热诱 + 机炮/武器投放。 */
@Composable
private fun FixedWingFireRows(
    st: YokeState,
    rowH: Dp,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth().height(rowH),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        GuardButton(
            text = "箔条", sub = "投放", enabled = st.armed, guardMs = 0,
            textSp = 17f, subSp = 12f,
            onDown = { onButtonDown(YokeBtn.COUNTERMEASURE) },
            onUp = { onButtonUp(YokeBtn.COUNTERMEASURE) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "热诱", sub = "投放", enabled = st.armed, guardMs = 0,
            textSp = 17f, subSp = 12f,
            onDown = { onButtonDown(YokeBtn.FLARE) },
            onUp = { onButtonUp(YokeBtn.FLARE) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
    Row(
        modifier = Modifier.fillMaxWidth().height(rowH),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        GuardButton(
            text = "机炮", sub = "扳机", enabled = st.armed, guardMs = 0,
            danger = true, textSp = 17f, subSp = 12f,
            onDown = { onButtonDown(YokeBtn.GUN_FIRE) },
            onUp = { onButtonUp(YokeBtn.GUN_FIRE) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        GuardButton(
            text = "武器", sub = "投放", enabled = st.armed, guardMs = 0,
            danger = true, textSp = 17f, subSp = 12f,
            onDown = { onButtonDown(YokeBtn.FIRE) },
            onUp = { onButtonUp(YokeBtn.FIRE) },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
}

/** F-16C 右列：发射四键 + CMS 对抗管理四向（决定 Slap Switch 投箔条还是热诱）。 */
@Composable
private fun F16CmsFireRows(
    st: YokeState,
    rowH: Dp,
    selectRowH: Dp,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
) {
    FixedWingFireRows(st, rowH, onButtonDown, onButtonUp)
    val cms = listOf(
        "CMS 前" to YokeBtn.F16_CMS_FWD,
        "CMS 后" to YokeBtn.F16_CMS_AFT,
        "CMS 左" to YokeBtn.F16_CMS_LEFT,
        "CMS 右" to YokeBtn.F16_CMS_RIGHT,
    )
    Row(
        modifier = Modifier.fillMaxWidth().height(selectRowH),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        cms.forEach { (text, btn) ->
            GuardButton(
                text = text, sub = null, enabled = st.armed, guardMs = 0,
                textSp = 11f,
                onDown = { onButtonDown(btn) },
                onUp = { onButtonUp(btn) },
                modifier = Modifier.weight(1f).fillMaxHeight(),
            )
        }
    }
}

/** F/A-18C 右列：发射四键 + 武器四选（AIM-120 / AIM-7 / 响尾蛇 / 机炮）。 */
@Composable
private fun F18FireRows(
    st: YokeState,
    rowH: Dp,
    selectRowH: Dp,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
) {
    FixedWingFireRows(st, rowH, onButtonDown, onButtonUp)
    val weapons = listOf(
        "AIM-120" to YokeBtn.F18_SEL_AIM120,
        "AIM-7" to YokeBtn.F18_SEL_AIM7,
        "响尾蛇" to YokeBtn.F18_SEL_AIM9,
        "机炮" to YokeBtn.F18_SEL_GUN,
    )
    Row(
        modifier = Modifier.fillMaxWidth().height(selectRowH),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        weapons.forEach { (text, btn) ->
            GuardButton(
                text = text, sub = null, enabled = st.armed, guardMs = 0,
                textSp = 11f,
                onDown = { onButtonDown(btn) },
                onUp = { onButtonUp(btn) },
                modifier = Modifier.weight(1f).fillMaxHeight(),
            )
        }
    }
}

/** 底部状态条：链路 / 频率 / vJoy 状态，有提示时优先显示提示。 */
@Composable
private fun StatusLine(st: YokeState, modifier: Modifier = Modifier) {
    Text(
        text = st.notice ?: ("链路 ${st.rttMs} ms · ${fmt1(st.hz)} Hz · " + when (st.vjoy) {
            1 -> "摇杆就绪"
            2 -> "摇杆缺轴"
            else -> "摇杆未运行"
        }),
        color = if (st.notice != null || st.vjoy != 1) Ink.Amber else Ink.Dim,
        fontSize = 10.sp,
        maxLines = 1,
        softWrap = false,
        modifier = modifier,
    )
}
