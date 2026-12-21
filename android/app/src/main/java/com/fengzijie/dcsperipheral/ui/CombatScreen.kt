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
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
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
    apache: Boolean = false,
    onThrottle: (Float) -> Unit,
    onRudder: (Float) -> Unit,
    onRudderRelease: () -> Unit,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
    onToggleArm: () -> Unit,
    modifier: Modifier = Modifier,
) {
    // ---- 两机型尺寸必须独立！(2026-12-05 事故教训) ----
    // 之前用同一个硬编码值，调阿帕奇把 JF-17 一起改了，用户明确骂过。
    // 现在按机型各自取值，改一边绝不影响另一边。
    //   JF-17  : 发射行 44dp / 脚舵 90dp（用户 v1.4.7 认可）
    //   AH-64D : 发射行 56dp / 脚舵 60dp（用户 v1.4.8 认可）
    val fireRowH = if (apache) 56.dp else 44.dp
    val rudderH = if (apache) 60.dp else 90.dp

    // ---- 座位切换（v1.5.1）：只在 AH-64D 出现 ----
    // DCS 里 AH-64D 驾驶员和副驾驶炮手是两套独立键位配置，同一编号在两个
    // 座位里绑的命令不同。炮手页行高 48dp 独立取值，不与驾驶员 fireRowH
    // 共用（机型/座位参数隔离，2026-12-05 教训）。
    var cpg by rememberSaveable { mutableStateOf(false) }
    val cpgRowH = 48.dp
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

            // ---- 绿点指示：紧贴油门右侧，只占这一小块，不独占整行 ----
            // 尺寸跟着可用高度走，矮屏上也不会把脚舵挤出去。
            // 只显示、不响应触摸 —— 飞行中误触一个可交互区域太危险。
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

            // ---- 中间：紧凑按钮组（20:57 用户嫌「校准/解锁 + 4 个按钮」太大） ----
            // 旧版 4 个按钮用 weight(1f) 各撑半屏宽、约 130dp 高，解锁键还
            // fillMaxWidth 横跨整列。现在全部收成固定尺寸、2x2 居中：
            // 解锁 220x42dp，四个按钮各 132x60dp。省下来的空间留白，
            // 不再用「撑满」冒充「好用」—— 中间这块本来就该让人一眼扫完。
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

                    // 武器切换：JF-17 只有 S8: Change Weapons 单向循环，没有上/下两条，
                    // 所以一个键就够（占 BTN4）。宽 270dp，居中即可。
                    // guardMs=0 → 瞬时触发，无防误触延时（用户要求）。
                    // v1.5.1：S8: Change Weapons 是 JF-17 专属命令，AH-64D 没有
                    // 这条（用户确认删除），阿帕奇下不再显示。
                    if (!apache) {
                        GuardButton(
                            text = "武器切换",
                            sub = "S8",
                            enabled = st.armed,
                            guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.WEAPON_SWITCH) },
                            onUp = { onButtonUp(YokeBtn.WEAPON_SWITCH) },
                            modifier = Modifier.width(270.dp).height(60.dp),
                        )
                    }

                    // 中心区到此为止：解锁 + 武器切换（见上）。雷达锁定 / 箔条 /
                    // 热诱 / TDC 四向都已挪到右上操作组（见下），这里留白更干净。
                }
                // 状态条挪到这里：右列发射键占满后，中间留白处刚好够放一行小字。
                // 中间这块有留白，合并成一行小字足够，也不抢任何触摸区。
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
                    modifier = Modifier.align(Alignment.BottomCenter),
                )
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
                    // ---- AH-64D（v1.5.1 改版）----
                    // 顶部：座位切换（驾驶员 / 炮手 CPG）。DCS 里两个座位是两套
                    // 独立键位配置，同一编号在两边绑的命令不同，所以按钮组按座位分。
                    // 驾驶员：箔条/热诱（v1.5.1 新增）+ 力配平三键 + WAS + 扳机。
                    // 炮手：  传感器选择 + TADS FOV（v1.5.1 新增）+ RHG 光标四向 +
                    //         WAS + 扳机（LHG 侧的武器操作开关，同两条命令）。
                    // 全是脉冲/瞬时按钮（扳机除外，按住持续开火）。
                    // 行高：驾驶员用 fireRowH(56dp)，炮手用 cpgRowH(48dp)，
                    // 互相独立 —— 改一边不影响另一边。
                    Row(
                        modifier = Modifier.fillMaxWidth().height(30.dp),
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        Chip(
                            text = "驾驶员",
                            on = !cpg,
                            onClick = { cpg = false },
                            modifier = Modifier.weight(1f),
                        )
                        Chip(
                            text = "炮手 CPG",
                            on = cpg,
                            onClick = { cpg = true },
                            modifier = Modifier.weight(1f),
                        )
                    }
                    if (cpg) {
                        // 传感器选择：RHG 频道选择开关（FCR/HMD/TADS，脉冲）。
                        // 命令已对照用户截图核实存在（炮手 04.png）。
                        Row(
                            modifier = Modifier.fillMaxWidth().height(cpgRowH),
                            horizontalArrangement = Arrangement.spacedBy(5.dp),
                        ) {
                            GuardButton(
                                text = "传感器", sub = "FCR", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.SENSOR_FCR) },
                                onUp = { onButtonUp(YokeBtn.SENSOR_FCR) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "传感器", sub = "HMD", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.SENSOR_HMD) },
                                onUp = { onButtonUp(YokeBtn.SENSOR_HMD) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "传感器", sub = "TADS", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.SENSOR_TADS) },
                                onUp = { onButtonUp(YokeBtn.SENSOR_TADS) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                        }
                        // TADS 视场：LHG TADS FOV 开关 宽(W)/窄(N)，脉冲。
                        // 中(M)/变焦(Z) 先不占键位：预算只剩这 2 个（vJoy 上限 30），
                        // 用得少，先用宽/窄两档。
                        Row(
                            modifier = Modifier.fillMaxWidth().height(cpgRowH),
                            horizontalArrangement = Arrangement.spacedBy(5.dp),
                        ) {
                            GuardButton(
                                text = "FOV", sub = "宽 W", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.FOV_WIDE) },
                                onUp = { onButtonUp(YokeBtn.FOV_WIDE) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "FOV", sub = "窄 N", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.FOV_NARROW) },
                                onUp = { onButtonUp(YokeBtn.FOV_NARROW) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                        }
                        // RHG 光标四向：手动跟踪 (MAN TRK) 开关，按住持续移动光标。
                        // 复用 TDC 四向编号（DCS 炮手配置里各绑一条 MAN TRK 方向），
                        // 摆成一行不摆菱形：炮手页行数多，菱形框吃高度。
                        Row(
                            modifier = Modifier.fillMaxWidth().height(cpgRowH),
                            horizontalArrangement = Arrangement.spacedBy(5.dp),
                        ) {
                            GuardButton(
                                text = "光标", sub = "上", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.TDC_UP) },
                                onUp = { onButtonUp(YokeBtn.TDC_UP) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "光标", sub = "下", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.TDC_DOWN) },
                                onUp = { onButtonUp(YokeBtn.TDC_DOWN) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "光标", sub = "左", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.TDC_LEFT) },
                                onUp = { onButtonUp(YokeBtn.TDC_LEFT) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "光标", sub = "右", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.TDC_RIGHT) },
                                onUp = { onButtonUp(YokeBtn.TDC_RIGHT) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                        }
                    } else {
                        // 对抗措施：v1.5.1 前阿帕奇分支没有箔条/热诱（只有 JF-17 有），
                        // 但用户 DCS 里确实绑了布撒（AH64D控制/ 转录 + 原 lua），补上。
                        // 复用 JF-17 的 BTN11(BTN12)/BTN16 通道；一个 vJoy 按钮只能
                        // 绑一条命令（用户确认），所以箔条/热诱各占一个编号，
                        // DCS 里分别绑「箔条布撒按钮」「红外干扰布撒按钮」。
                        Row(
                            modifier = Modifier.fillMaxWidth().height(fireRowH),
                            horizontalArrangement = Arrangement.spacedBy(5.dp),
                        ) {
                            GuardButton(
                                text = "箔条", sub = "布撒", enabled = st.armed, guardMs = 0,
                                textSp = 17f, subSp = 12f,
                                onDown = { onButtonDown(YokeBtn.COUNTERMEASURE) },
                                onUp = { onButtonUp(YokeBtn.COUNTERMEASURE) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "热诱", sub = "布撒", enabled = st.armed, guardMs = 0,
                                textSp = 17f, subSp = 12f,
                                onDown = { onButtonDown(YokeBtn.FLARE) },
                                onUp = { onButtonUp(YokeBtn.FLARE) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                        }
                        // 力配平三键（v1.4.5/v1.4.6）：驾驶员专用，炮手页不显示
                        //（力配平/姿态/高度保持是驾驶员飞杆的东西）。
                        Row(
                            modifier = Modifier.fillMaxWidth().height(fireRowH),
                            horizontalArrangement = Arrangement.spacedBy(5.dp),
                        ) {
                            GuardButton(
                                text = "力配平", sub = "FTR", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.FTR) },
                                onUp = { onButtonUp(YokeBtn.FTR) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "姿态保持", sub = "AT←", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.ATTITUDE_HOLD) },
                                onUp = { onButtonUp(YokeBtn.ATTITUDE_HOLD) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                            GuardButton(
                                text = "高度保持", sub = "AL→", enabled = st.armed, guardMs = 0,
                                onDown = { onButtonDown(YokeBtn.ALTITUDE_HOLD) },
                                onUp = { onButtonUp(YokeBtn.ALTITUDE_HOLD) },
                                modifier = Modifier.weight(1f).fillMaxHeight(),
                            )
                        }
                    }
                    // WAS 三选 + 扳机两行：驾驶员/炮手共用同一编号（两边 DCS 里
                    // 各绑各的：驾驶员绑周期变距杆上的 WAS/扳机，炮手绑 LHG 的
                    // 武器动作/武器操作开关）。
                    Row(
                        modifier = Modifier.fillMaxWidth().height(if (cpg) cpgRowH else fireRowH),
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        GuardButton(
                            text = "机炮", sub = "WAS↑", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.WAS_GUN) },
                            onUp = { onButtonUp(YokeBtn.WAS_GUN) },
                            modifier = Modifier.weight(1f).fillMaxHeight(),
                        )
                        GuardButton(
                            text = "火箭", sub = "WAS←", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.WAS_RKT) },
                            onUp = { onButtonUp(YokeBtn.WAS_RKT) },
                            modifier = Modifier.weight(1f).fillMaxHeight(),
                        )
                        GuardButton(
                            text = "导弹", sub = "WAS→", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.WAS_MSL) },
                            onUp = { onButtonUp(YokeBtn.WAS_MSL) },
                            modifier = Modifier.weight(1f).fillMaxHeight(),
                        )
                    }
                    Row(
                        modifier = Modifier.fillMaxWidth().height(if (cpg) cpgRowH else fireRowH),
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        GuardButton(
                            text = "保险盖", sub = "扳机", enabled = st.armed, guardMs = 0,
                            onDown = { onButtonDown(YokeBtn.TRIGGER_GUARD) },
                            onUp = { onButtonUp(YokeBtn.TRIGGER_GUARD) },
                            modifier = Modifier.weight(1f).fillMaxHeight(),
                        )
                        GuardButton(
                            text = "扳机", sub = "一档", enabled = st.armed, guardMs = 0,
                            danger = true,
                            onDown = { onButtonDown(YokeBtn.APACHE_TRIGGER_1) },
                            onUp = { onButtonUp(YokeBtn.APACHE_TRIGGER_1) },
                            modifier = Modifier.weight(1f).fillMaxHeight(),
                        )
                        GuardButton(
                            text = "扳机", sub = "二档", enabled = st.armed, guardMs = 0,
                            danger = true,
                            onDown = { onButtonDown(YokeBtn.APACHE_TRIGGER_2) },
                            onUp = { onButtonUp(YokeBtn.APACHE_TRIGGER_2) },
                            modifier = Modifier.weight(1f).fillMaxHeight(),
                        )
                    }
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
 *   - AH-64D 炮手页不用菱形（行数多，用一行四键的光标行代替），这里只
 *     给 JF-17 用，但保持独立组件便于以后复用。
 * 四向按钮按住即持续移动光标（guardMs=0）。
 */
@Composable
private fun TdcCluster(
    st: YokeState,
    lockText: String,
    lockSub: String,
    onButtonDown: (Int) -> Unit,
    onButtonUp: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        // 锁定：贴着菱形左侧，瞬时触发。
        GuardButton(
            text = lockText,
            sub = lockSub,
            enabled = st.armed,
            guardMs = 0,
            onDown = { onButtonDown(YokeBtn.LOCK) },
            onUp = { onButtonUp(YokeBtn.LOCK) },
            modifier = Modifier.width(60.dp).fillMaxHeight(),
        )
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
                        modifier = Modifier.size(40.dp),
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
                        modifier = Modifier.size(40.dp),
                    )
                    GuardButton(
                        text = "→", sub = null, enabled = st.armed, guardMs = 0,
                        onDown = { onButtonDown(YokeBtn.TDC_RIGHT) },
                        onUp = { onButtonUp(YokeBtn.TDC_RIGHT) },
                        textSp = 18f,
                        modifier = Modifier.size(40.dp),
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
                        modifier = Modifier.size(40.dp),
                    )
                }
            }
        }
    }
}
