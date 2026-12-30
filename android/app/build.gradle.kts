plugins {
    id("com.android.application")
    // 不要加 org.jetbrains.kotlin.android —— AGP 9 内置 Kotlin，加了会直接失败。
    // 但 Compose 编译器插件仍然是必需的（Kotlin 2.0 起强制要求）。
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "com.fengzijie.dcsperipheral"

    // 本机装的是带 minor 版本的 SDK（android-37.0，对应 Android 17）。
    compileSdk = 37

    defaultConfig {
        applicationId = "com.fengzijie.dcsperipheral"
        minSdk = 26
        targetSdk = 37
        // v1.2.0：移除手机端视角轴（用户买了头瞄，视角交给头瞄）。
        // v1.3.0：起降页新增减速板开/收、机轮刹车（按住=刹车）三个按钮。
        // v1.3.1：把减速板/机轮刹车从杆位区移到右侧「校零」与「解锁」之间。
        // v1.3.2：武器控制从「武器↑/↓」两个按钮改成单个「武器切换」（S8 单向循环）。
        // v1.3.3：战斗页所有按钮改为瞬时触发（guardMs=0），去掉 150/250ms 防误触延时。
        // v1.3.4：战斗页重排 —— 干扰弹移到机炮左侧；新增 TDC 雷达光标四向（上下左右
        //          菱形方框），雷达锁定移到四向键左侧。详见 docs/BINDING.md。
        // v1.3.5：把右侧操作组（发射三键 / 雷达锁定 / TDC 四向）整体放大——右列 220→250dp、
        //          发射行 78→94dp、锁定 54→60dp、雷达簇 158→200dp、TDC 箭头 46→56dp，更易盲操。
        // v1.3.6：修正「倾角过大」误判导致的断线——阈值 55°→±180°，大过载机动不再被踢掉。
        // v1.3.7：修复战斗页下箭头（TDC 下）被脚舵挡住——缩短脚舵的**水平长度**
        //          （RudderBar 由 fillMaxWidth 改为固定 300dp、靠左），右端不再压在右下角
        //          TDC 下箭头底下。高度保持 34dp 不变。详见 CombatScreen.kt。
        // v1.4.3：箔条和热诱区分开（用户要求）——战斗页右上发射组由「三键一行」改成
        //          「两行四键」：上行 箔条 | 热诱（琥珀），下行 机炮 | 武器（红）。
        //          热诱新增 FLARE = 15 / JOY_BTN16；箔条沿用 COUNTERMEASURE = 10，
        //          现有 BTN11 绑定不用迁移。JF-17 只有一条 T2 投放命令，两键在 DCS
        //          里都绑 T2_Backward，类型由 CMBT 页程序决定。iPad 端（yoke.html）
        //          同步拆成箔条/热诱两颗圆并排。详见 docs/BINDING.md。
        // v1.4.4：校准页加机型选择（JF-17 / AH-64D）——选机型只套用手感预设
        //          （配平、总距/油门反转、曲线/行程），DCS 键位仍按机型在 DCS 里绑。
        // v1.5.0：修复机型切换丢参数 —— 两端改为按机型各存一套手感参数，
        //          切换时先存旧机型再读新机型，首次进入才套预设。
        // v1.4.5：AH-64D HOTAS 按键（用户要求）——战斗页按机型切换：阿帕奇显示
        //          力配平(FTR) + WAS 机炮/火箭/导弹 + 扳机保险盖 + 两级扳机，
        //          占 bit16..22 / BTN17..23；JF-17 布局原样。vJoy 按钮数要 ≥ 23。
        // v1.4.6：力配平开关左/右两档 —— 姿态保持 AT（bit23 / BTN24）+ 高度保持
        //          AL（bit24 / BTN25），手册 p.89 确认；两端战斗页 AH-64D 组
        //          重排为「力配平三键 / WAS 三选 / 保险盖 / 两级扳机」，vJoy ≥ 25。
        // v1.4.7：战斗页脚舵从「底部跨全宽」移到右下角（与起降页同位置），
        //          右列 250→340dp 与起降页对齐；发射行 58→50dp、雷达簇 200→165dp、
        //          TDC 箭头 58→48dp，给脚舵腾出纵向空间（否则会被挤出屏幕）。
        //          同时补 Pixel 6a 四张真机截图到 README。
        // v1.00 是最后一个保留视角的版本，详见 docs/HANDOFF.md。
        // v1.6.0：新增 F-16C / F/A-18C 手机端起降页与战斗页（机型专属 HOTAS），
        //         按钮位扩到 40（BTN35-40），四机型手感参数独立存。
        versionCode = 20
        versionName = "1.6.0"
    }

    buildTypes {
        debug {
            isMinifyEnabled = false
        }
        release {
            isMinifyEnabled = false
            // v1.00 自用发布：沿用 AGP 自带的 debug 签名（~/.android/debug.keystore）。
            // 好处是 release 包能直接覆盖安装到已有 debug 版，不用先卸载。
            // 将来要对外分发时换成正式 keystore，密码走环境变量，别写进这个文件。
            signingConfig = signingConfigs.getByName("debug")
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
    }

    lint {
        // P0 阶段先不因为缺无障碍描述之类的问题中断构建
        abortOnError = false
        // assembleRelease 默认挂 lintVital，它会去联网拉
        // com.android.tools.lint:lint-gradle，本机 --offline 没有这个缓存 → 构建失败。
        // v1.00 是自用离线发布，行为由 85 项回归覆盖，lint 需要时单独跑即可。
        checkReleaseBuilds = false
    }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.09.00"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.11.0")

    debugImplementation("androidx.compose.ui:ui-tooling")
}
