package com.fengzijie.dcsperipheral.input

import android.content.Context
import android.os.SystemClock
import android.util.Log
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.util.Locale
import kotlin.math.abs

/** 手感参数。全部可以在手机上实时调，不需要重编译。 */
data class YokeSettings(
    /** 中位附近多大角度内算「没动」。手持必然有微抖，不给死区杆会一直轻颤。 */
    val deadbandDeg: Float = 2.5f,
    /** 打到满杆需要倾斜多少度。越小越灵敏，也越累。 */
    val rangeDeg: Float = 22f,
    /** 曲线指数混合：0 = 线性，1 = 纯三次方（中间极细、末端仍满）。 */
    val expo: Float = 0.35f,
    val invertX: Boolean = false,
    /** 俯仰：实测这架飞机方向相反，默认翻过来。 */
    val invertY: Boolean = true,
    /** 横握（配合横屏 UI）：左右倾斜绕的是设备 X 轴，对应横滚。 */
    val swapAxes: Boolean = true,
    /**
     * 背靠低重心鞍座（rgh_phone_dock v0.2）横屏姿态：
     * 手机屏幕背对用户（屏幕法线 +Z 朝后）、横屏宽边沿杆身 X、电源/音量键端朝上（+Y）。
     * 此时物理动作与设备轴严格正交：
     *   后拉/前推杆（绕世界 X）→ rv[1] 反号 = 俯仰（后拉 pitchRaw<0，与横握「拉杆点向下」一致）；
     *   左右压杆（绕世界 Z）→ rv[2] = 横滚（往右压 rv[2]>0）；
     *   拧手腕（绕竖直杆轴世界 Y）→ rv[0] = 脚舵，永不串进横滚。
     */
    val backSaddle: Boolean = false,
    /** 只留俯仰杆：横滚通道（含横滚配平与摇杆盘横滚点）硬归零，避免重负载横滚晃动误触。 */
    val pitchOnly: Boolean = false,
    /**
     * 陀螺仪总开关：关掉后倾角整条输入链（横滚/俯仰/拧手机脚舵）全部归零，
     * 只有触摸控件（脚舵滑块、油门、按钮）还起作用。杆位盘会显示杆位回中。
     *
     * 场景：地面滑行/整备时手一歪杆就乱动；或者传感器抽风时先一切断保命。
     * 关闭时解锁不再要求先校零（没有杆输入，校零无从谈起）。
     */
    val tiltOn: Boolean = true,
    // ---- 脚舵：靠「拧手机」（绕屏幕法线旋转）----
    val rudderOn: Boolean = true,
    val rudderDeadbandDeg: Float = 4f,
    val rudderRangeDeg: Float = 28f,
    val invertRudder: Boolean = false,
    // ---- 油门 ----
    /** 油门方向：DCS 里这根轴是反的，默认翻过来。 */
    val throttleInvert: Boolean = true,

    // ---- 配平（直升机） ----
    /**
     * 关掉时摇杆页**完全不出现**配平按钮，配平量同时强制清零。
     *
     * 默认关：飞固定翼是主场景，杆中位本来就是平飞点，配平按钮纯属占地方，
     * 还容易被误按成一个莫名其妙的杆量。只有在飞直升机时才需要在配置页打开。
     *
     * 注意「关掉」不只是藏按钮，还要把 trim 清零 —— 否则切回固定翼时那个
     * 偏移还留着，一起飞就带着一个杆量，而屏幕上已经看不到任何提示了。
     */
    val trimOn: Boolean = false,
    /**
     * 当前机型（校准页的机型选择）。预设只改「机型相关」的手感项；
     * 握法（swapAxes）、体感开关、脚舵来源这些是设备/握持属性，切机型不动它们。
     */
    val aircraft: String = Aircraft.JF17,
)

/**
 * 机型预设（2026-12-05 AH-64D 后加；2026-12-31 补 F-16C / F/A-18C）。
 *
 * 重要：**这里不改 DCS 绑键**。vJoy 的轴/按钮编号和机型无关，DCS 里每个机型的
 * 绑定本来就是分开存的；机型选择只把这台设备调成「能飞这架飞机的起点」：
 *  - JF-17 / F-16C / F/A-18C（固定翼）：配平关、油门轴反转（DCS 里 Z 轴推力方向相反）；
 *  - AH-64D（直升机）：配平开（力配平 = 保持当前杆位，松手不回中）、
 *    总距不反转（触条顶端 = 满总距）。
 * 两端方向默认值各自沿用实飞调出来的那一组（Android 俯仰反、iPad 俯仰不反），
 * 不做统一 —— 统一会翻掉一端已经飞顺手的轴。方向不对就在校准页用现有开关翻。
 *
 * 固定翼三机手感起点相同，但**存储键按机型分开**（yk_F16C_* / yk_FA18C_*），
 * 手调的参数不会互相污染（2026-12-06 事故教训）。
 */
object Aircraft {
    const val JF17 = "JF17"
    const val F16C = "F16C"
    const val FA18C = "FA18C"
    const val AH64D = "AH64D"

    val ALL = listOf(JF17, F16C, FA18C, AH64D)

    fun label(id: String): String = when (id) {
        AH64D -> "AH-64D 阿帕奇"
        F16C -> "F-16C 蝰蛇"
        FA18C -> "F/A-18C 大黄蜂"
        else -> "JF-17 枭龙"
    }

    fun hint(id: String): String = when (id) {
        AH64D -> "直升机：配平已开（松手保持杆位）。DCS 里把 Z 轴绑到 Collective、X/Y 绑周期变距；总距方向不对翻下面的「油门」开关。"
        F16C -> "固定翼：配平关、油门轴反转。DCS 里把 Z 轴绑 Thrust、X/Y 绑俯仰/横滚；F-16 无手动襟翼，起降页不显示襟翼键。"
        FA18C -> "固定翼：配平关、油门轴反转。DCS 里把 Z 轴绑 Thrust、X/Y 绑俯仰/横滚；箔条与热诱是两条独立命令。"
        else -> "固定翼：配平关闭、油门轴反转。DCS 里把 Z 轴绑 Throttle、X/Y 绑杆量。"
    }

    /** 生成该机型的手感预设；只覆盖机型相关字段。 */
    fun apply(id: String, base: YokeSettings): YokeSettings = when (id) {
        AH64D -> base.copy(
            aircraft = AH64D,
            deadbandDeg = 2.5f,
            rangeDeg = 22f,
            expo = 0.35f,
            invertX = false,
            invertY = true,
            throttleInvert = false,
            trimOn = true,
        )
        F16C -> base.copy(
            aircraft = F16C,
            deadbandDeg = 2.5f,
            rangeDeg = 22f,
            expo = 0.35f,
            invertX = false,
            invertY = true,
            throttleInvert = true,
            trimOn = false,
        )
        FA18C -> base.copy(
            aircraft = FA18C,
            deadbandDeg = 2.5f,
            rangeDeg = 22f,
            expo = 0.35f,
            invertX = false,
            invertY = true,
            throttleInvert = true,
            trimOn = false,
        )
        else -> base.copy(
            aircraft = JF17,
            deadbandDeg = 2.5f,
            rangeDeg = 22f,
            expo = 0.35f,
            invertX = false,
            invertY = true,
            throttleInvert = true,
            trimOn = false,
        )
    }
}

/**
 * 配平偏移的上限。
 *
 * 不给到 1.0 是有意的：满杆配平等于「一解锁就压到底」，对固定翼是灾难，
 * 对直升机也几乎没有用处（真要满杆说明该检查重心/载重了）。0.7 足够压平
 * 大多数直升机的悬停与巡航偏差，又留了一点反应余量。
 */
private const val TRIM_MAX = 0.7f

data class YokeState(
    val armed: Boolean = false,
    val sensorOk: Boolean = false,
    val hasNeutral: Boolean = false,
    val ready: Boolean = false,
    /**
     * 杆位：手的**控制位置**，不是发给飞机的值。
     *
     * 后仰 → 这里为负 → 盘上点向下 → 机头抬起。和真机拉杆一致：手柄朝自己
     * （屏幕下方），机头向上。反转只改变发送值的符号，不改变这里。
     */
    val pitchDeg: Float = 0f,
    val rollDeg: Float = 0f,
    val yawDeg: Float = 0f,
    /** 实际发出去的量 */
    val x: Float = 0f,
    val y: Float = 0f,
    val r: Float = 0f,
    /** 最终的偏航量（-1..1），已含滑块优先、拧动、反转。杆位盘底部显示这个。 */
    val rudder: Float = 0f,
    /**
     * 配平偏移（force trim）。0 = 没配平。
     *
     * 语义是「松手后保持住这个杆位」，不是「把当前姿态当成新零点」：
     * 后者松手会回到中立，而直升机要的恰恰是**别**回中立。
     */
    val trimX: Float = 0f,
    val trimY: Float = 0f,
    /** 0..1；`throttleTaken` 为 false 时这个值不发给飞机 */
    val throttle: Float = 0f,
    val throttleTaken: Boolean = false,
    val buttons: Long = 0L,
    val sent: Long = 0L,
    val hz: Float = 0f,
    val rttMs: Long = 0L,
    /** 0 = vjoy_out 没在跑  1 = 就绪  2 = 在跑但缺轴/缺按钮 */
    val vjoy: Int = 0,
    val notice: String? = null,
)

/**
 * 把手机变成一台五通道控制器。
 *
 * 通道：左右 / 前后 / 脚舵（拧手机）/ 油门（触摸）/ 按钮。
 * （视角以前也走这里，用户买了头瞄后已整体移除，详见 docs/HANDOFF.md。）
 *
 * 三件事必须分开想，否则会写出「一卡全卡」的东西：
 *   1. 采传感器  —— 200Hz，在系统回调线程里，只做存四元数，绝不联网
 *   2. 算操纵量  —— 50Hz，在协程里，纯数学
 *   3. 发出去    —— 跟第 2 步同频，但可以失败、可以慢，失败了不能影响第 1 步
 *
 * ═══ 安全策略（这一段比功能重要）═══
 * 为什么要区分「回中类」和「保持类」通道：
 *   杆、脚舵松手就该回零，断线归零是安全的。
 *   油门**不是** —— 它天生要停在原地。断线时把它拽回慢车，飞机在进近中
 *   会直接掉下去。所以油门有三重保护：
 *     · 未解锁不发（飞机保持自己的油门）
 *     · 用户没碰过滑块也不发（不会一解锁就把油门拽到 0）
 *     · PC 端看门狗只回中，不动油门
 *
 * 其余：
 *   - 默认**未解锁**，上电不会自己开始操纵飞机。
 *   - 网络一断立刻自动上锁，避免「链路恢复瞬间满杆回弹」。
 *   - 姿态异常兜底：仅当手机朝向相对校零点翻过 ±180°（物理上不可能的姿态，
 *     基本是传感器抽风或手机被甩飞）持续 1.2s 才自动上锁。正常拉过载时手机
 *     tilt 到 90°+ 是合法满杆输入，不会触发、不会断线。
 */
class YokeController(
    context: Context,
    private val baseUrl: String,
) {
    private val app = context.applicationContext
    private val tilt = TiltSource(app)
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val prefs = app.getSharedPreferences("dcs_peripheral", Context.MODE_PRIVATE)

    private val _state = MutableStateFlow(YokeState(sensorOk = tilt.available))
    val state: StateFlow<YokeState> = _state.asStateFlow()

    @Volatile var settings: YokeSettings = YokeSettings()
        private set

    @Volatile private var armed = false
    @Volatile private var vjoyFlag = 0
    @Volatile private var notice: String? = null
    private var job: Job? = null

    // ---- 配平（force trim）----
    //
    // 为什么需要它：手机是「绝对位置」映射，松手 = 轴回 0 = 杆回中立。
    // 固定翼没问题（杆中位就是平飞配平点），但直升机的中立周期变距**不是**
    // 平飞位：悬停/平飞往往要一直顶着杆。真实直升机靠 force trim 把杆位锁住，
    // 松手不停在那儿；我们没有力反馈杆，只能在软件里补这一层。
    //
    // 上限 0.7 而不是 1.0：满杆配平等于一起飞就压到底，太危险。
    // 0.7 足够压平大多数直升机的悬停/巡航偏差，又留了反应余量。
    @Volatile private var trimX = 0f
    @Volatile private var trimY = 0f
    // 「如果现在解锁，杆会在哪」。配平按钮拿它当新偏移，所以必须先减去旧偏移
    // 再加上去，否则连按两次会翻倍。
    @Volatile private var lastOutX = 0f
    @Volatile private var lastOutY = 0f

    private val url = "${baseUrl.trimEnd('/')}/input"

    // ---- 触摸类通道：UI 线程写，IO 线程读 ----
    //
    // 油门值要在进程重启后活下来。否则「空中 App 被杀 → 重启 → 第一次碰
    // 滑块」会把油门从上次的位置（比如 70%）瞬间拽到 0，等于空中收油门。
    // 只持久化**值**，不持久化「已接管」：新会话默认仍是不接管的状态，
    // 飞机保持自己的油门，直到用户真的去碰它。
    @Volatile private var throttle = prefs.getFloat("yk_throttle", 0f).coerceIn(0f, 1f)

    /** 用户碰过油门滑块没有。没碰过就绝不发油门 —— 见类注释。 */
    @Volatile private var throttleTaken = false
    @Volatile private var lastThrottleSave = 0L

    /**
     * 脚舵滑块当前值（-1..1）。null 表示手指没按在滑块上。
     *
     * 和拧手机并存：按着滑块时以滑块为准，松开回到拧动。两者同时生效会
     * 互相打架 —— 用户没法理解「为什么我明明没拧，脚舵还在偏」。
     */
    @Volatile private var rudderTouch: Float? = null

    // ---- 按钮 ----
    // 位掩码用 Long（v1.5.5，2026-12-21）：vJoy 设备扩到 40 键后，BTN32 = bit31
    // 正好撞上 Int 的符号位 —— 置位后整个掩码变负数，发给 Python 会带出一串
    // 假的高位按钮。改 Long 后加键不再受 31 号限制（Python 侧本来就是任意精度）。
    private val btnLock = Any()
    private var btnHeld = 0L
    private var btnPulse = 0L
    private val btnDeadline = LongArray(BUTTON_COUNT)

    fun start() {
        if (job?.isActive == true) return
        tilt.start()
        job = scope.launch { loop() }
    }

    fun stop() {
        // 停之前一定把「已上锁 + 全零」发出去，否则 PC 那边要等 500ms
        // 看门狗才回中，白白多一段时间的满杆
        armed = false
        rudderTouch = null
        synchronized(btnLock) { btnHeld = 0L; btnPulse = 0L }
        runCatching { post(0f, 0f, 0f, null, 0L) }
        saveThrottle(force = true)
        job?.cancel()
        job = null
        tilt.stop()
        ch.close()
    }

    fun shutdown() {
        stop()
        scope.cancel()
    }

    fun updateSettings(s: YokeSettings) {
        // 关掉配平 = 藏按钮 + 清零。只藏不清是最坏的一种：切回固定翼时偏移
        // 还在，而屏幕上已经没有任何东西显示它了。
        if (!s.trimOn && (trimX != 0f || trimY != 0f)) {
            trimX = 0f
            trimY = 0f
            notice = "配平已关闭并清零"
        }
        // 关陀螺仪必须立刻在屏幕上留一句话：杆位盘归中是真的「没输入」，
        // 不是链路断了。不提示的话用户会以为自己摔了遥控链路。
        if (!s.tiltOn && settings.tiltOn) notice = "陀螺仪已关闭，杆舵回中"
        if (s.tiltOn && !settings.tiltOn) notice = null
        settings = s
    }

    fun captureNeutral(): Boolean {
        val ok = tilt.captureNeutral()
        if (ok) {
            notice = null
        } else {
            notice = "传感器还没出数据，等一秒再校零"
        }
        _state.value = _state.value.copy(notice = notice, hasNeutral = tilt.hasNeutral || !settings.tiltOn)
        return ok
    }

    /** 清空所有按住/脉冲按钮位（上锁 / 断链自动上锁时调用）。
     *  不清的话，重新解锁的瞬间会把上锁前的切换式保持（如 AH-64D 照射
     *  BTN32）重放出去，和断线恢复不能重放杆量同一个道理。 */
    private fun clearButtons() {
        synchronized(btnLock) {
            btnHeld = 0L
            btnPulse = 0L
        }
    }

    fun setArmed(on: Boolean) {
        // 陀螺仪关着时没有杆输入可言，校零这道门直接放行；
        // 不然开关一关，连「解锁」都点不动，等于整个页面废了。
        if (on && settings.tiltOn && !tilt.hasNeutral) {
            notice = "先校零：把手机摆到舒服的位置，点「校零」"
            _state.value = _state.value.copy(notice = notice)
            return
        }
        armed = on
        if (!on) clearButtons()
        if (on) notice = null
        _state.value = _state.value.copy(armed = on, notice = notice)
    }

    fun toggleArmed() = setArmed(!armed)

    // ------------------------------------------------------------ 配平

    /**
     * 把当前杆位记成配平偏移：杆台此刻在哪，松手后就停在哪。
     *
     * 直接取 lastOut（已含旧偏移），所以连按两次不会翻倍，效果是「再微调一点」。
     */
    fun captureTrim() {
        // 配平关掉时按钮根本不存在，这里再守一道：某些机型的分支可能绕过 UI
        if (!settings.trimOn) return
        trimX = lastOutX.coerceIn(-TRIM_MAX, TRIM_MAX)
        trimY = lastOutY.coerceIn(-TRIM_MAX, TRIM_MAX)
        notice = if (trimX == 0f && trimY == 0f) "配平已清零" else "已配平，松手保持"
    }

    fun clearTrim() {
        trimX = 0f
        trimY = 0f
        notice = "配平已清零"
    }

    // ------------------------------------------------------------ 触摸输入

    /** 相对拖动。绝对定位会让一根误触的手指直接把油门甩到满。 */
    fun nudgeThrottle(delta: Float) {
        throttleTaken = true
        throttle = (throttle + delta).coerceIn(0f, 1f)
        saveThrottle(force = false)
    }

    /** 界面上的 ±1% 微调按钮 */
    fun throttleStep(d: Float) = nudgeThrottle(d)

    private fun saveThrottle(force: Boolean) {
        val now = SystemClock.elapsedRealtime()
        if (!force && now - lastThrottleSave < 500) return
        lastThrottleSave = now
        prefs.edit().putFloat("yk_throttle", throttle).apply()
    }

    /** 手指按在脚舵滑块上：以滑块为准。 */
    fun setRudder(v: Float) {
        rudderTouch = v.coerceIn(-1f, 1f)
    }

    /** 松开脚舵滑块：回中，交还给「拧手机」。 */
    fun releaseRudder() {
        rudderTouch = null
    }

    /**
     * 按下按钮。会保证至少 [MIN_PULSE_MS] 的按下时间 —— DCS 在每个模拟帧
     * 采样按钮状态，如果按下和抬起发生在同一次轮询之间，这一下就丢了。
     * 触摸屏上一次快速点按可能只有 20ms，所以必须由我们兜住。
     */
    fun pressButton(index: Int) {
        if (index !in 0 until BUTTON_COUNT) return
        synchronized(btnLock) {
            btnHeld = btnHeld or (1L shl index)
            btnPulse = btnPulse or (1L shl index)
            btnDeadline[index] = SystemClock.elapsedRealtime() + MIN_PULSE_MS
        }
    }

    fun releaseButton(index: Int) {
        if (index !in 0 until BUTTON_COUNT) return
        synchronized(btnLock) { btnHeld = btnHeld and (1L shl index).inv() }
    }

    private fun effectiveButtons(now: Long): Long {
        synchronized(btnLock) {
            var v = btnHeld
            var i = 0
            while (i < BUTTON_COUNT) {
                val bit = 1L shl i
                if (btnPulse and bit != 0L) {
                    if (now < btnDeadline[i]) v = v or bit
                    else btnPulse = btnPulse and bit.inv()
                }
                i++
            }
            return v
        }
    }

    // ------------------------------------------------------------ 曲线

    /**
     * 死区 → 归一 → 曲线。
     *
     * 死区之后要**重新归一**（除以 range-deadband 而不是 range），
     * 否则死区边界上会有一个跳变：刚出死区就到 12% 杆量。
     * 这种小跳变在接近中位修正时特别难受。
     */
    private fun curve(raw: Float, deadband: Float, range: Float, expo: Float): Float {
        val a = abs(raw)
        if (a <= deadband) return 0f
        val span = (range - deadband).coerceAtLeast(1f)
        val v = ((a - deadband) / span).coerceAtMost(1f)
        // 经典 RC 指数曲线：(1-e)·v + e·v³。端点仍是 0 和 1，中间被压细
        val out = v * (1f - expo) + v * v * v * expo
        return if (raw < 0f) -out else out
    }

    // ------------------------------------------------------------ 主循环

    private suspend fun loop() {
        val periodMs = 20L                 // 50Hz
        var next = SystemClock.elapsedRealtime()
        var sent = 0L
        var rttMs = 0L
        var hzT0 = SystemClock.elapsedRealtime()
        var hzN = 0
        var overSince = 0L
        var failStreak = 0
        var lastEmit = 0L
        var diagT0 = SystemClock.elapsedRealtime()
        var loopN = 0
        var postSum = 0L
        var maxPost = 0L

        while (currentCoroutineContext().isActive) {
            val now = SystemClock.elapsedRealtime()
            val s = settings

            // --- 读传感器 + 解算 ---
            // 陀螺仪开关关掉时整条倾角链直接归零：横滚/俯仰/拧手机脚舵都
            // 来自这一个传感器，没有「只关杆留舵」的中间态 —— 那种半关状态
            // 用户根本没法建立正确的心智模型。触摸控件不受影响。
            val rv = if (s.tiltOn) tilt.relativeRotVecDeg() else null
            val hasNeutral = rv != null
            var rollRaw = 0f
            var pitchRaw = 0f
            var yawRaw = 0f
            if (rv != null) {
                // 握法决定哪根分量对应哪个动作。三根轴必须一起换，
                // 只换两根（早期版本就是这样）会让脚舵在竖握时对不上。
                if (s.backSaddle) {                     // 背鞍横屏：屏幕朝后(+Z)，音量键侧朝上(+Y)
                    rollRaw = rv[2]; pitchRaw = -rv[1]; yawRaw = rv[0]
                } else if (s.swapAxes) {                // 横握：屏幕朝上
                    rollRaw = rv[0]; pitchRaw = rv[1]; yawRaw = rv[2]
                } else {                                // 竖握：屏幕朝自己
                    pitchRaw = rv[0]; rollRaw = rv[2]; yawRaw = rv[1]
                }
            }
            if (s.pitchOnly) {
                rollRaw = 0f
            }

            // --- 姿态异常兜底（不是「掉手机保护」）---
            //
            // 阈值设在 180°：**只有物理上不可能的姿态（手机朝向相对校零点翻过 180°）
            // 才算异常。正常拉过载时手机 tilt 到 90° 甚至更多都是合法的满杆输入，
            // 不该被当成异常——原版 55° 阈值会在大过载机动时把人直接踢掉，已改正。
            // 超过阈值时仍**输出零**而不是钳到满杆，但那只是传感器抽风时的最后兜底，
            // 正常飞行（含极大过载）永远不会走到这里。
            val limit = 180f
            val overLimit = abs(rollRaw) > limit || abs(pitchRaw) > limit
            if (overLimit) {
                if (overSince == 0L) overSince = now
                else if (now - overSince > OVER_LIMIT_MS && armed) {
                    armed = false
                    notice = "倾角过大，已自动上锁（手机是不是掉了？）"
                }
            } else {
                overSince = 0L
            }

            // 这里有两套值，必须分清：
            //
            //   **控制位置**（xPos/yPos/rPos）—— 手把杆推到了哪。杆位盘显示它。
            //   **指令值**（x/y/r）—— 实际发给飞机的东西。开了反转就和位置相反。
            //
            // 为什么盘子显示位置而不是指令：人对「拉杆」的直觉是位置，不是舵量。
            // 往后拉杆 = 手柄朝自己 = 屏幕上向下，同时机头抬起 —— 真机的驾驶杆
            // 也是这个关系。显示指令值的话，后仰会让点朝上、飞机抬头，看着像
            // 两件事各走各的。
            var xPos = curve(rollRaw, s.deadbandDeg, s.rangeDeg, s.expo)
            var yPos = curve(pitchRaw, s.deadbandDeg, s.rangeDeg, s.expo)
            val rt = rudderTouch
            // 脚舵有两个来源，优先级明确：手指按着滑块就以滑块为准，
            // 松开才回到「拧手机」。叠加会让用户搞不清到底谁在起作用。
            var rPos = when {
                rt != null -> rt
                s.rudderOn -> curve(yawRaw, s.rudderDeadbandDeg, s.rudderRangeDeg, s.expo)
                else -> 0f
            }
            if (overLimit) {
                // 超限时输出零，但位置照常显示 —— 让人看得见自己把手机举到哪了
                xPos = 0f; yPos = 0f
                if (rt == null) rPos = 0f
            }

            var x = if (s.invertX) -xPos else xPos
            var y = if (s.invertY) -yPos else yPos
            var r = if (s.invertRudder) -rPos else rPos

            // 叠加配平偏移，再整体夹到 ±1。
            //
            // 放在反转之后：配平量是「用户想要的输出」，不是「手的位置」，
            // 所以它得跟发送值同一边。
            //
            // 超限时 xPos/yPos 已经是 0，加完只剩配平量 —— 这正是想要的：
            // 用户转头看别处把手机举超了，姿态输入该被忽略，但已经配好的
            // 平飞状态不能跟着消失，否则飞机当场失去配平。
            x = if (s.pitchOnly) 0f else (x + trimX).coerceIn(-1f, 1f)
            y = (y + trimY).coerceIn(-1f, 1f)
            lastOutX = x
            lastOutY = y

            val btnNow = effectiveButtons(now)
            val thrNow = if (s.throttleInvert) 1f - throttle else throttle

            // 未解锁一律发零。油门例外：它压根不发（字段缺失），
            // 让 DCS 保持自己那边的油门位置。

            val sendX = if (armed) x else 0f
            val sendY = if (armed) y else 0f
            val sendR = if (armed) r else 0f
            val sendB = if (armed) btnNow else 0L
            val sendT = if (armed && throttleTaken) thrNow else null

            // --- 发 ---
            val tt = SystemClock.elapsedRealtime()
            val res = post(sendX, sendY, sendR, sendT, sendB)
            val postMs = SystemClock.elapsedRealtime() - tt
            if (res >= 0) {
                rttMs = postMs
                vjoyFlag = res
                sent++
                hzN++
                failStreak = 0
                if (notice?.startsWith("发送失败") == true) notice = null
            } else {
                failStreak++
                // 连续 3 次才报错并上锁：单次抖动不该打断正在做的机动，
                // 但真断了必须立刻停手 —— 恢复瞬间满杆回弹会直接摔机
                if (failStreak >= 3) {
                    armed = false
                    clearButtons()
                    notice = "发送失败，已自动上锁。检查 USB / adb reverse"
                }
            }

            // --- 发状态 ---
            // 50Hz 全量发给 Compose 会让整屏每 20ms 重组一次，白烧电。
            // 20Hz 对指针/数值来说已经完全跟手。
            val now2 = SystemClock.elapsedRealtime()
            if (now2 - lastEmit >= 50) {
                lastEmit = now2
                val hz = if (now2 - hzT0 >= 1000) hzN * 1000f / (now2 - hzT0) else -1f
                if (hz >= 0f) { hzT0 = now2; hzN = 0 }
                val prev = _state.value
                _state.value = prev.copy(
                    armed = armed,
                    sensorOk = tilt.available,
                    hasNeutral = hasNeutral,
                    // 陀螺仪关着时不需要校零也能解锁（没有杆输入，校零无意义）
                    ready = tilt.available && (hasNeutral || !s.tiltOn),
                    // 杆位盘显示**控制位置**（原始倾角），不是发给飞机的指令值。
                    // 后仰 → 点向下 → 机头抬起，和真机「拉杆」一致。
                    // 反转只影响 y 的符号，不影响这里的幅度，所以调死区/行程时
                    // 看它照样直观。
                    pitchDeg = pitchRaw,
                    rollDeg = rollRaw,
                    yawDeg = yawRaw,
                    x = sendX,
                    y = sendY,
                    r = sendR,
                    // 同样用控制位置，不是发送值
                    rudder = rPos,
                    trimX = trimX,
                    trimY = trimY,
                    throttle = throttle,
                    throttleTaken = throttleTaken,
                    buttons = sendB,
                    sent = sent,
                    hz = if (hz >= 0f) hz else prev.hz,
                    rttMs = rttMs,
                    vjoy = vjoyFlag,
                    notice = notice,
                )
            }

            // 定周期而不是「干完再 delay 20ms」：后者会把发送耗时算进周期，
            // 链路一慢频率就往下掉，越掉越慢
            next += periodMs
            val wait = next - SystemClock.elapsedRealtime()
            if (wait > 0) delay(wait) else next = SystemClock.elapsedRealtime()

            // 诊断：把「post 耗时」和「整圈耗时」分开打出来。频率不达标时
            // 这两条数一对比就知道该修网络还是修循环，不用猜。
            if (postMs > maxPost) maxPost = postMs
            postSum += postMs
            loopN++
            if (now2 - diagT0 >= 4000 && loopN > 0) {
                Log.i(
                    TAG,
                    "post 平均 ${postSum / loopN} ms / 峰值 $maxPost ms / 整圈 " +
                        "${(now2 - diagT0) / loopN} ms（${loopN} 次）│ " +
                        "传感器 ${tilt.ageMs} ms 前更新  rotvec=" +
                        (rv?.joinToString(",") { "%.1f".format(it) } ?: "未校零") +
                        "  x=${"%.2f".format(sendX)} y=${"%.2f".format(sendY)}" +
                        " r=${"%.2f".format(sendR)} t=${sendT ?: "-"}" +
                        " b=${sendB.toString(2)}  解锁=$armed  vJoy=$vjoyFlag" +
                        "  失败连击=$failStreak  提示=${notice ?: "-"}",
                )
                diagT0 = now2; loopN = 0; postSum = 0; maxPost = 0
            }
        }
    }

    // ------------------------------------------------------------ HTTP

    private val ch = HttpChannel(baseUrl)

    /** 见 HttpChannel 的注释：走裸 socket 是为了能设 TCP_NODELAY。 */
    private fun post(
        x: Float, y: Float, r: Float,
        t: Float?, b: Long,
    ): Int {
        val sb = StringBuilder(96)
        sb.append("{\"x\":").append(f(x))
        sb.append(",\"y\":").append(f(y))
        sb.append(",\"r\":").append(f(r))
        // 油门缺省 = 这次别管油门。见类注释里的「保持类通道」。
        if (t != null) sb.append(",\"t\":").append(f(t))
        sb.append(",\"b\":").append(b)
        sb.append('}')
        return ch.post(sb.toString().toByteArray(Charsets.US_ASCII))
    }

    /** 固定 3 位小数：够精确，且不会出现科学计数法。 */
    private fun f(v: Float): String = String.format(Locale.US, "%.3f", v)

    private companion object {
        const val TAG = "DcsPeripheral"
        // 40（2026-12-31）：与 vJoy 设备 40 键、beacon.MAX_BUTTONS=40、vjoy_out.MAX_BTN=40 对齐。
        // BTN35-40（bit34-39）分配给 F-16C / F/A-18C 的机型专属 HOTAS（DCS 按机型分开存绑定，
        // 同一编号在两架飞机上绑不同命令，不重排已有 1-34 号）。
        const val BUTTON_COUNT = 40
        const val MIN_PULSE_MS = 120L

        /**
         * 超过倾角上限多久才真正上锁。
         *
         * 400ms 太短：把手上的手机从横握换到竖握、或者低头看一眼，都会
         * 短暂超过 55°，结果莫名其妙被锁。但也不能太长 —— 手机真掉了的
         * 时候，这段时间飞机是在无人操纵状态。1.2 秒是「够活人换姿势、
         * 不够让飞机飞走」的折中。超限期间输出为零，所以这段时间飞机
         * 只是杆回中，不会满舵乱滚。
         */
        const val OVER_LIMIT_MS = 1200L
    }
}
