# 纯离线语音计算器 · 实施计划

> 版本 v5.6（2026-12-02）。本文件是唯一计划源：状态以 §0 为准，协作规则见 `AGENTS.md`，词表见 `docs/VOICE-PACK.md`，验收见 `docs/ACCEPTANCE.md`，迁移历史见 `docs/MIGRATION.md`。

## 0. 状态快照（2026-12-02 核查）

| 项 | 状态 | 证据 |
|---|---|---|
| 仓库位置 | `D:\OneDrive\DouBao\offline-voice-calc` | 目录扫描 |
| 上游基线 | OpenCalc `main @ 0584d61`，versionName 3.2.1 / versionCode 54，GPL-3.0 | `.git/logs/HEAD`、`app/build.gradle.kts` |
| 当前分支 | `main`（`feat/offline-voice` 保留同提交） | `.git/HEAD` |
| 当前提交 | `main` 最新提交（M4/M5/M6 收尾与 v1.0 发布之后；以 `git rev-parse HEAD` 为准）；前序 `df46ffe` 记录 `err`/`long` 修复，`ff17872` 为离线语音功能与 README/Release 整理 | `.git/logs/HEAD` |
| 文档 | 五件套已完成：`AGENTS.md` + `PLAN` / `VOICE-PACK` / `ACCEPTANCE` / `MIGRATION` | `docs/`、仓库根 |
| 构建 | `:app:testDebugUnitTest` + `:app:assembleDebug` + `:app:assembleRelease` 通过；debug 8,644,753 bytes（旧包）；release `dist\OpenCalc-Voice-1.0-release.apk` 3,642,353 bytes，release 签名 | Gradle 输出、APK 文件 |
| 语音代码 | M1–M4 已落地：`speech/` 七个类（含 `PcmMixer`）、`MainActivity` 接线、设置开关、三音色 96 段资源、语速三档、音色三选一、15ms 交叉淡化、耳机拔出停声、音频焦点释放 | 源码、`git status` |
| 语音资源 | 96 个 PCM（`v_`/`vy_`/`vz_` 各 32 段），合计 **1,388,892 bytes**；晓晓 483,030 / 晓伊 409,326 / 云希 496,536；`err` 0.898s、`long` 1.015s（修复渲染截断后） | `tokens.tsv`、`res/raw`、APK 内资源核对 |
| 工具脚本 | `tokens.tsv`、`synth_edge.py`、`synth_sapi.ps1`、`render.ps1`、`check_tokens.py` 已建，`check_tokens.py` 已扩到三音色；`tools/adb/` 已有 `verify_voice.py`、`collect_latency.py`、`analyze_audio.ps1` | `tools/voice`、`tools/adb` |
| 真机 | Android 16 真机：87/87 自动化验收；延迟 20 对样本 P50 5ms / P95 7ms / max 8ms，200 连击 106 对 P95 9ms / max 11ms；静音/振动默认关闭时无抓包，开启后按键 5,698B；耳机拔出广播命中 `noisy,stop`；音频焦点请求/释放成对 | `ACCEPTANCE.md` §8 |
| 结论 | **M1–M6 已完成；v1.0 release 已签名构建并发布** | GitHub Release、`ACCEPTANCE.md` |
| v1.0 增补 | 2026-12-02：`main` 新增“静音时播报”开关，默认关闭；已合并进 v1.0 Release，版本号保持 1.0 / 55，APK 与 tag 已重建 | 源码、`ACCEPTANCE.md` |
| 已修缺陷 | 2026-12-02：音色/语速/按键/结果/总开关热切换不生效；`MyPreferences` 五个语音属性已由构造时缓存改为 `get() = ...` 实时读取 | `MyPreferences.kt`、复测记录 |

## 1. 目标与非目标

### 1.1 目标

在 OpenCalc（Kotlin / GPL-3.0）上新增一层**运行时完全离线**的语音播报：按键与结果都走“预录音节 + AudioTrack 拼接”，运行时不接任何 TTS 引擎、不申请网络权限；语音包允许在构建期用大模型/神经语音合成后随 APK 打包。release APK 体积增量控制在 1.2MB 以内。

验收指标摘要（细节见 `docs/ACCEPTANCE.md`）：

- 按键冷启动 ≤150ms、热态 ≤60ms 出声；
- 结果 1–15 位按中文自然数读出（小数位逐位），负数 / 小数 / 科学计数法均正确；
- 飞行模式全功能可用，manifest 无 `INTERNET`；
- TalkBack 开启时不双重播报；
- 默认键盘（数字、`.`、四则、`%`、括号、`=`、`AC`、`⌫`）全部可播报。

### 1.2 非目标（v1 明确不做）

- **运行时**不接系统 TTS / 在线合成 / 云服务；构建期语音合成允许联网；
- 不做英文或其他语言的语音包（词表按 `zh/` 组织，预留 `en/`）；
- 不播报科学键（`sin/cos/tan/ln/log/log₂/√/x²/!/π/e/INV/角度` 等），只保留振动；需要时走 M4.5；
- 不播报历史记录回放，也不读长按菜单项文案（“双零”/“三零”）；插入的 `00`/`000` 仍按 `d0 d0` / `d0 d0 d0` 读；
- 不做语速无级滑杆；提供慢/标准/快三档，播放侧用 `PlaybackParams.setSpeed(0.85/1.0/1.15)` 实现。
- 音色固定三选一：晓晓 / 晓伊 / 云希；不做音色混合或用户自定义。

## 2. 已锁定的决策

| 项 | 选择 | 理由 |
|---|---|---|
| 基线 | OpenCalc `main @ 0584d61`（3.2.1） | Kotlin、minSdk 21、targetSdk 35；解析内核完整；不追上游更新 |
| 语音实现 | 音节拼接（PCM + AudioTrack） | 三套共约 1.35MB、延迟 30–50ms、运行时天然离线 |
| 读法 | 整数按中文自然数读，小数逐位 | 15→“十五”，1234→“一千二百三十四”；避免“一五”式机械念数字 |
| 语言 | 中文优先 | 词表按 `zh/` 组织，预留 `en/` |
| 语音源 | Edge 神经语音三音色：`zh-CN-XiaoxiaoNeural` / `XiaoyiNeural` / `YunxiNeural`（构建期合成，rate -10% / pitch -2Hz）；SAPI 保留为离线兜底 | 构建期可用在线模型提升自然度；运行时仍只读 PCM，零网络 |
| 资源引用 | `VoicePack` 内用三组 `R.raw.v_*` / `vy_*` / `vz_*` 常量表，**禁止** `getIdentifier` | 防 `shrinkResources` 裁掉 raw；启动查找也更快 |
| 播放模型 | 单 `AudioTrack`（MODE_STREAM）复用 + 单播放线程 + `generation` 打断 | 避免每次 new AudioTrack 的 20–50ms 初始化；连按只留最后一条 |
| 音频路由 | `USAGE_ASSISTANCE_ACCESSIBILITY` + `CONTENT_TYPE_SPEECH` | 静音模式仍可播；与 TalkBack 同类路由 |
| 默认开关 | 总开关、按键播报、结果播报默认全开；TalkBack 开启时自动让位 | 这是本 fork 的唯一增量，默认开才像“语音计算器” |
| 语速 | 三档：慢 0.85×、标准 1.0×、快 1.15×；API 23+ `setPlaybackParams`，21–22 `setPlaybackRate` 兜底 | 复用同一套 PCM，不改资源；默认标准 |
| 音色 | 三选一：`xiaoxiao` 晓晓（默认）、`xiaoyi` 晓伊、`yunxi` 云希 | 同一 token 表生成三套 `res/raw`，不改播放逻辑 |
| 长数字 | 先按 `formattedResult` 的整数位数判：>15 位只读“结果过长”，命中后不再解析 E；≤15 位按中文自然数读 | 避免 20 位结果读 7 秒；`1.2345E+19` 指数 19≥15，直接 long |
| 科学计数法 | 未命中 long 才读：尾数按自然数读；指数统一按自然数读；末尾读“次方” | `1.2e10` → “一点二乘以十的十次方”；`1.2E+12` → “十二次方” |
| token 映射 | `view.id` 主表；`value` 覆盖 `00/000` 与括号；未知 id 只振动 | 覆盖 history/decorView、长按、动态文案 |
| 验收 | 本机 USB adb 优先 | 无线 adb 备选 |
| 许可证 | 继承 GPL-3.0 | 衍生项目必须开源 |
| release 签名 | 暂沿用 debug 签名，M6 再决定是否建正式 keystore | 不阻塞开发；发布前必须明确 |

## 3. 基线核查（源码级）

- OpenCalc 为传统 View + viewBinding（非 Compose），`compileSdk 35 / minSdk 21 / targetSdk 35`，Kotlin 100%，GPL-3.0。
- 构建参数见 `app/build.gradle.kts`：`applicationId com.darkempire78.opencalculator`，debug 后缀 `.debug`；release 已开 `isMinifyEnabled` + `isShrinkResources`，且 `signingConfig = debug`。
- manifest 当前只有 `VIBRATE`、`SYSTEM_ALERT_WINDOW`、`USE_FULL_SCREEN_INTENT`，无 `INTERNET`。

### 3.1 接入点（行号基于基线 `MainActivity.kt`）

> 下表行号来自基线 `0584d61`，接线后新增字段/`keyFeedback` 会让后续行号整体下移；改代码时以符号名和上下文为准，不要按行号硬定位。实际接线结果：8 处普通键（`updateDisplay` 1 处、`addSymbol` 5 处、`clearButton`/`backspaceButton` 各 1 处）改为 `keyFeedback`；`degreeButton`、`invButton`、`equalsButton` 保留 `keyVibration`。

| 位置 | 行号 | 语义 / 注意 |
|---|---|---|
| `keyVibration(view)` 定义 | 436 | 只做振动，受 `MyPreferences.vibrationMode` 控制 |
| `keyVibration` 调用点 | 500 / 784 / 810 / 823 / 824 / 827 / 963 / 969 / 1002 / 1011 / 1193 | 共 **11 处** |
| `updateDisplay(view, value)` | 478 | 数字/符号统一入口；内部 500 调 `keyVibration`；同时被历史点击调用 |
| 历史记录点击 | 159–160 | `updateDisplay(window.decorView, value)`，`view.id` 不是键盘 id，必须静音 |
| `updateResultDisplay()` | 596 | 实时预览，**禁止**挂任何播报 |
| `equalsButton(view)` | 1009 | 成功分支 1028–1115、错误分支 1116–1144；`formattedResult` 是局部变量 |
| `clearButton(view)` | 1001 | 清空输入与结果 |
| `backspaceButton(view)` | 1192 | 退格；长按退格清空在 128，当前不经过 `keyVibration` |
| `addSymbol(view, symbol)` | 757 | 部分分支直接调 `keyVibration` 而不走 `updateDisplay`（784/810/823/824/827） |
| `percent(view)` | 957 | 走 `addSymbol("%")` |
| `parenthesesButton(view)` | 1160 | 根据括号配对插入 `(` 或 `)` |
| `leftParenthesisButton` / `rightParenthesisButton` | 1152 / 1156 | 拆分括号按钮时使用 |
| `scientistModeSwitchButton(view)` | 1284 | 只切换科学模式显隐，无振动/播报 |
| 零键长按菜单 | 136–139、353–363 | `updateDisplay(view, "00"/"000")`，一次插入两位/三位零 |

### 3.2 格式与边界

- 小数/分组符号来自 `DecimalFormatSymbols`（73–76）：可能是 `.` + `,`，也可能是 `,` + `.`；`NumberSpeech` 必须按实际符号剔除分组、识别小数。
- `NumberFormatter` 的印度分组固定用 `,`（99–132）；极端 locale 下需以实际显示字符串为准。
- 科学计数法由 `roundResult`（533–555）产生，结果字符串可能带 `E+` / `E-`，尾数可能带小数点。
- 错误分支 5 类错误、6 条文案（语法/域/实数/除零/∞/数值过大），v1 统一读 `err`（“无法计算”），M4 再考虑细分。
- `equalsButton` 在 `Dispatchers.Default` 协程里调用 `keyVibration`（1010–1011），`keyFeedback` 必须线程安全。
- 输入框会插入分组分隔符，`NumberSpeech` 必须先剔除分组再解析。

## 4. 架构

```
offline-voice-calc/
├── AGENTS.md
├── docs/ (PLAN / VOICE-PACK / ACCEPTANCE / MIGRATION)
├── app/src/main/java/com/darkempire78/opencalculator/speech/
│   ├── VoicePack.kt        // token → R.raw 常量表、加载缓存、缺失降级
│   ├── ClipSpeaker.kt      // 单 AudioTrack 流式播放 + 单线程 + generation 打断
│   ├── NumberSpeech.kt     // 结果字符串 / 插入值 → token 序列
│   ├── VoiceKeyMap.kt      // view.id + value → token（主表与覆盖规则）
│   ├── VoiceController.kt  // onKey / onResult / onError、设置、TalkBack 让位
│   └── VoiceCapture.kt     // debug 旁路 PCM，BuildConfig.DEBUG 控制
├── app/src/main/res/raw/v_*.pcm
├── tools/voice/            // tokens.tsv、synth_edge.py、synth_sapi.ps1、render.ps1、check_tokens.py、demo_full.wav
├── tools/adb/              // tap_buttons.py、collect_latency.py、analyze_audio.ps1
└── dist/                   // 本地 APK，不进 git
```

### 4.1 数据流

```
按键 → keyFeedback(view, value)
     → VoiceKeyMap.tokenFor(view.id, value)  // 未知 id 返回 null，只振动
     → VoiceController.onKey(token)
     → ClipSpeaker.speak(listOf(token))

等号 → equalsButton()
     → NumberSpeech.tokens(formattedResult)
     → VoiceController.onResult(tokens)      // 内部拼 ["eq"] + tokens，一次播放
```

### 4.2 线程与音频

- `ClipSpeaker` 持有唯一 `AudioTrack`，`MODE_STREAM`，16kHz / 单声道 / 16-bit；`minBufferSize` 作为缓冲基数，首次 `speak` 时懒初始化。
- 播放走单线程队列；`speak()` 只做 `generation++`、清空容量 1 的队列并投递，不阻塞主线程。
- 每次播放前检查 `generation`；新请求到来时旧片段在下一个 20ms 块边界作废，最多残留一块，不在 UI 线程 `pause()/flush()`。
- API 21–22 用 `AudioTrack` 旧构造器；API 23+ 用 `AudioTrack.Builder`。`AudioFocusRequest` 仅 API 26+，21–25 用旧 `requestAudioFocus`。
- AudioAttributes：`USAGE_ASSISTANCE_ACCESSIBILITY`、`CONTENT_TYPE_SPEECH`；请求 transient focus，失焦即停。
- `onPause/onDestroy` 调 `stop()` 并释放 `AudioTrack`；TalkBack 在每次发声前查 `AccessibilityManager.isTouchExplorationEnabled`，没有单独的 `onResume` 钩子。
- 当前按片段直接拼接；15ms 交叉淡化和 `ACTION_AUDIO_BECOMING_NOISY` 耳机拔出停止留给 M4，验收前必须补。

### 4.3 资源与降级

- `VoicePack` 用三组 `mapOf("d0" to R.raw.v_d0, ...)` 的常量表（`v_` 晓晓、`vy_` 晓伊、`vz_` 云希），保证 `shrinkResources` 不会裁掉 raw。
- `Application.onCreate` 按当前音色预加载为 `Map<String, ShortArray>`；单套约 **483KB**（晓晓 32 段 483,030 bytes），切换音色时懒加载并缓存，常驻可接受。
- 设置页切换音色时由 `SettingsFragment` 立即 `VoicePack.preload`，避免第一次按键时才读 raw。
- 缺失 token 时 `Log.w("VoicePack", "missing token: xxx")` 并静默跳过，不崩溃。
- `VoiceCapture` 只在 `BuildConfig.DEBUG` 下把本次送入 `AudioTrack` 的 PCM 覆盖写到 `filesDir/voice_capture/last.pcm`，上限 5 秒；release 不落盘。

## 5. 语音包

### 5.1 规模

v1 共 **32 个 token × 3 音色 = 96 段**，完整表、参数、录制/替换流程见 `docs/VOICE-PACK.md`：

| 组 | token | 数量 |
|---|---|---|
| 数字 | `d0`–`d9` | 10 |
| 数值符号 | `dot`、`neg`、`pow10`、`pow`、`ten` | 5 |
| 数词单位 | `bai`、`qian`、`wan`、`yi`、`wanyi` | 5 |
| 四则 | `add`、`sub`、`mul`、`div` | 4 |
| 控制 | `eq`、`clr`、`del`、`err` | 4 |
| 默认键盘补充 | `percent`、`lparen`、`rparen` | 3 |
| 长结果 | `long` | 1 |
| 合计 | | **32** |

### 5.2 体积算式

按实际渲染结果（`tokens.tsv` 已回写晓晓 base 时长）：

- 晓晓 32 段 PCM（含每段 20ms 首尾静音）合计 **15.10s / 483,030 bytes**；
- 晓伊 32 段合计 **409,326 bytes / 12.79s**；云希 32 段合计 **496,536 bytes / 15.52s**；
- 三套合计 **1,388,892 bytes**（约 1.32MiB），APK 内压缩后约 1.16MiB；
- 16kHz / 16-bit / 单声道 = 32KB/s；
- `demo_full.wav`（晓晓 -10%）以重新生成结果为准；
- `res/raw` 预算上限 **1.5MB**，APK 增量目标 **≤1.4MB**（M6 debug APK 8,644,753 bytes 旧包；release v1.0 最终 3,642,353 bytes）。

### 5.3 生成链路（M1 已落地）

```
tokens.tsv（32 行）
  → synth_edge.py    // Edge 神经语音，三音色：Xiaoxiao / Xiaoyi / Yunxi，rate -10% / pitch -2Hz，输出 MP3
  → render.ps1       // ffmpeg：裁首尾静音 → loudnorm -16 LUFS → 16k s16le → 20ms pad
  → demo_full.wav    // 试听：等于 十五（仅晓晓 base）
  → app/src/main/res/raw/v_*.pcm / vy_*.pcm / vz_*.pcm
```

要点：

- `synth_edge.py` 是构建期工具，逐条重试 3 次；三套分别用 `--voice` + `--out-dir` 生成；运行时不依赖它。若 Edge 不可用，回退 `synth_sapi.ps1`（Windows SAPI）或真人录音。
- `render.ps1` 对每段先裁静音再统一响度，顺序不能反；峰值 ≤ -1.5dBFS；`tokens.tsv` 与 `render.ps1` 用 UTF-8 BOM。
- base（`v_`）渲染完按 `字节数 / 32` 把 `duration_ms` 回写 `tokens.tsv`；`-Variant vy_` / `-Variant vz_` 只渲染不写 tokens。
- 多路同步（`tokens.tsv`、`render.ps1`、`VoicePack.kt` 三组、`res/raw` 三套）由 `tools/voice/check_tokens.py` 自动比对，缺任何一套直接报错。
- 声源来源与许可证写进 `tools/voice/SOURCE.md`。

### 5.4 M4.5 可选：科学键扩展

v1 不纳入。若后续要做，另加约 19 段（`sin/cos/tan/asin/acos/atan/ln/log/log2/sqrt/square/factorial/pi/e/exp/inv/deg/rad/sci`），单独预算：`res/raw` ≤650KB、APK 增量 ≤0.8MB、单独验收。M4.5 不阻塞 M1–M6。

## 6. 接线设计

### 6.1 原则：单点发声

- 普通按键只在 `keyFeedback(view, value)` 里发声；除“长按清空”和“等号合句”两类显式例外，其他调用点不得再单独调 `voice.onKey`，避免双读。
- `keyFeedback` = 原振动逻辑 + 语音；振动仍受 `vibrationMode` 控制，语音受三个新开关控制。
- 等号是唯一合句例外：`keyVibration` 只负责振动，`VoiceController.onResult` 一次播 `["eq"] + result tokens`，避免“等于”和结果之间出现缝。
- `updateResultDisplay()` 绝不挂播报。

### 6.2 文件级改动

| 文件 | 位置 | 改法 |
|---|---|---|
| `MainActivity.kt` | `keyVibration` 436 | 拆成 `keyFeedback(view, value: String? = null)`：振动 + `VoiceKeyMap` + `VoiceController.onKey` |
| `MainActivity.kt` | 8 处普通键 `keyVibration`（`updateDisplay` 1、`addSymbol` 5、`clearButton`/`backspaceButton` 各 1） | 替换为 `keyFeedback`；`updateDisplay` 内传 `value`，`addSymbol` 内传 `currentSymbol`。`degreeButton`、`invButton`、`equalsButton` 保留 `keyVibration`，等号不先单独读“等于” |
| `MainActivity.kt` | `equalsButton()` 成功分支 1028–1115 | 保持 `keyVibration`（只振动），在 `formattedResult` 定稿后调 `voice.onResult(formattedResult)` |
| `MainActivity.kt` | `equalsButton()` 错误分支 1116–1144 | `voice.onError()` |
| `MainActivity.kt` | `clearButton()` 1001 / `backspaceButton()` 1192 | 走 `keyFeedback`，token 分别为 `clr` / `del` |
| `MainActivity.kt` | 长按退格清空 128 | 补 `voice.onKey("clr")`（长按清空也要有声） |
| `MainActivity.kt` | 零键菜单 353–363 | `updateDisplay(view,"00"/"000")` 由 `value` 覆盖成两个/三个 `d0` |
| `MainActivity.kt` | 历史点击 159–160 | `view.id` 未知，`keyFeedback` 只振动、不发声 |
| `MyPreferences.kt` | 新增字段 | `voiceEnabled`、`keyVoiceEnabled`、`resultVoiceEnabled`、`voiceRate`、`voiceTimbre` |
| `SettingsActivity` + `root_preferences.xml` | 新增“语音播报”分组 | 总开关 + 按键开关 + 结果开关 + 语速 `ListPreference`（慢/标准/快）+ 音色 `ListPreference`（晓晓/晓伊/云希） |
| `OpenCalcApp.kt` | `onCreate` | `VoicePack.preload(this, MyPreferences(this).voiceTimbre)` |
| `AndroidManifest.xml` | 不加 `INTERNET` | 反向核对 |

### 6.3 token 映射

| 按键 | token | 备注 |
|---|---|---|
| `zeroButton`、`oneButton`…`nineButton` | `d0`–`d9` | 主表按 `view.id`；`00/000` 按 `value` 展开 |
| `pointButton` | `dot` | |
| `addButton` / `subtractButton` / `multiplyButton` / `divideButton` | `add` / `sub` / `mul` / `div` | |
| `divideBy100Button`（`percent`） | `percent` | `%` 键 |
| `leftParenthesisButton` / `rightParenthesisButton` / `parenthesesButton` | `lparen` / `rparen` | 组合键按实际插入的 `value` 选 |
| `equalsButton` | 不单独映射（`onResult` 内部拼 `eq`） | `keyFeedback` 不接 1011 |
| `clearButton` / `backspaceButton` | `clr` / `del` | |
| 科学键、`invButton`、`degreeButton`、`scientistModeSwitchButton` | `null` | v1 只振动 |

### 6.4 设置与字符串

- 新 key 统一前缀 `darkempire78.opencalculator.KEY_VOICE_*`；总/按键/结果开关默认 `true`，`voiceRate` 默认 `1`，`voiceTimbre` 默认 `"xiaoxiao"`。
- `root_preferences.xml` 加 `PreferenceCategory`“语音播报”：三个 `SwitchPreferenceCompat` + 两个 `ListPreference`（语速、音色），后四个用 `app:dependency` 依赖总开关。
- `ListPreference` 存的是字符串，`MyPreferences.voiceRate` 用 `preferences.all[key]` 兼容旧 `Int` 与新 `String`，避免升级后 `ClassCastException`。
- 字符串至少补默认英文 + `values-zh-rCN`；其余语言回退默认，不阻塞。
- TalkBack：每次发声前查 `AccessibilityManager.isTouchExplorationEnabled`；为 true 时自建语音与 `VoiceCapture` 全部关闭，等号成功后在 `resultDisplay.setText` 后调 `resultDisplay.announceForAccessibility(formattedResult)`，普通按键依赖按钮 `contentDescription`；当前没有单独的 `onResume` 重查钩子。

## 7. 里程碑

| 阶段 | 内容 | 退出条件 | 预估 |
|---|---|---|---|
| M0 工具链与构建 | 便携 JDK/SDK/Python 到 D 盘工具名目录；`GRADLE_USER_HOME=D:\gradle-home`；首次 `assembleDebug` 通过；建分支与首次提交 | APK 存在、分支/提交就位 | **已完成** |
| M1 语音包 | `tokens.tsv` + `synth_edge.py` + `render.ps1` + `check_tokens.py`；生成三套各 32 段与 `demo_full.wav` | 96 段齐全、试听无“咯噔”、时长表回写、三套 token 同步检查通过 | **已完成**（晓晓 483,030 / 晓伊 409,326 / 云希 496,536 bytes；`check_tokens.py` OK） |
| M2 播放内核 | `VoicePack` / `ClipSpeaker` / `NumberSpeech` + JVM 单测 + 变速播放 | 单测全绿；真机冒烟能出声；缺失 token 不崩；三档变速生效 | **代码与 JVM 单测完成**；旧版真机单键/结果/错误冒烟通过；变速待真机试听 |
| M3 接线 | `keyFeedback`、等号/错误、设置项、字符串、TalkBack 让位、语速/音色 | 默认键盘全可读；等号合句；设置即时生效；TalkBack 不双读 | **代码完成**；旧版真机冒烟覆盖单键、等号合句、长按清空、按键开关；三音色/语速待真机 |
| M4 打磨 | 长数字、E 记数、连按打断、耳机/静音、音频焦点；语速/音色提前完成 | 验收边界项全过；无 ANR/崩溃；P95 ≤80ms | **已完成**：15ms 交叉淡化、耳机拔出广播停声、焦点释放、延迟埋点；P95 7ms |
| M5 真机验收 | USB adb、四项自动验证、人工听感 | `ACCEPTANCE.md` 全勾 + 记录表落行 | **自动验证完成**：87/87、静音抓包、耳机广播、延迟；人工听感建议维护者复听 |
| M6 开源交付 | README、GPL 署名、release APK、tag | 可复现构建；源码提供方式明确；release 资源未被裁 | **已完成**：v1.0 release 签名 APK、tag、96 段 PCM 进包、无 INTERNET |
| M4.5 科学键（可选） | 约 19 段科学键语音 | 单独预算与验收通过 | +1.5 人日 |

合计：M1–M6 = **8.0 人日**（M0 已完成，不含）；含 15% 缓冲约 **9–10 人日**。M4.5 另计。

## 8. 测试

### 8.1 JVM 单测（`app/src/test/.../speech/NumberSpeechTest.kt`）

| # | 输入 | 期望 |
|---|---|---|
| 1 | `1234` | `d1 qian d2 bai d3 ten d4` |
| 2 | `3.14` | `d3 dot d1 d4` |
| 3 | `-7` | `neg d7` |
| 4 | `0` | `d0` |
| 5 | `15` | `ten d5` |
| 6 | `101` | `d1 bai d0 d1` |
| 7 | `1010` | `d1 qian d0 d1 ten` |
| 8 | `10000` | `d1 wan` |
| 9 | `10001` | `d1 wan d0 d1` |
| 10 | `10010` | `d1 wan d0 d1 ten` |
| 11 | `100000` | `ten wan` |
| 12 | `100000001` | `d1 yi d0 d1` |
| 13 | `100001000` | `d1 yi d0 d1 qian` |
| 14 | `1000000000000` | `d1 wanyi` |
| 15 | `100000000000000`（15 位） | `d1 bai wanyi` |
| 16 | `1,234.5` / `1.234,5` | `d1 qian d2 bai d3 ten d4 dot d5` |
| 17 | `1.2E+10` | `d1 dot d2 pow10 ten pow` |
| 18 | `1.2E-10` | `d1 dot d2 pow10 neg ten pow` |
| 19 | `1.2E+12` | `d1 dot d2 pow10 ten d2 pow` |
| 20 | `1.2E+15` / `1.2E+25` / `1E+100` | `long` |
| 21 | `1.2E-25` | `d1 dot d2 pow10 neg d2 ten d5 pow` |
| 22 | 16 位整数 `1234567890123456` | `long` |
| 23 | 印度分组 `1,23,456` | `ten d2 wan d3 qian d4 bai d5 ten d6` |
| 24 | 空串 | 空列表 |

另测：`NumberSpeech` 不依赖 Android 类，可直接 JVM 跑；本轮 `:app:testDebugUnitTest` 全绿（74 项，其中 `NumberSpeechTest` 33 项、`PcmMixerTest` 5 项）。`VoicePack` 的三套 `R.raw` 已通过 APK 内资源核对（96 个、合计 1,388,892 bytes），未单独写仪器测试。

### 8.2 延迟埋点

- `keyFeedback` 入口：`Log.d("VoiceLatency", "key,$ts")`。
- `ClipSpeaker` 首次 `write()` 前：`Log.d("VoiceLatency", "out,$ts")`。
- `tools/adb/collect_latency.py` 抓 logcat 算差值；阈值不含系统音频设备缓冲（约 20–40ms）。

### 8.3 ADB 自动化（M5 新建）

- `tap_buttons.py`：`uiautomator dump` 取 bounds，按 `1 2 + 3 =` 点击，断言按键数与 token 数一致。
- `analyze_audio.ps1`：拉 `last.pcm`，`silencedetect` 查段间空洞 ≤100ms、峰值 ≤-1dBFS、时长偏差 ≤±15%。自然语速下实测两个段间空洞约 93ms / 73ms。
- `collect_latency.py`：冷启动/热态/P95。
- TalkBack 让位：开启后点三键，`voice_capture` 目录应为空。

## 9. 验收

按 `docs/ACCEPTANCE.md` 执行：四项自动化 + 人工听感 + 飞行模式 + 权限核对。额外补两项 release 检查：

```powershell
& "$env:ANDROID_HOME\build-tools\35.0.0\aapt.exe" dump permissions dist\offline-voice-calc-release.apk   # 无 INTERNET
tar -tf dist\offline-voice-calc-release.apk | Select-String "res/raw/v_"   # 32 个 PCM 都在
```

## 10. 风险与对策

| 风险 | 对策 |
|---|---|
| `shrinkResources` 裁掉 raw | 只用 `R.raw.v_*` 常量表；release 后 `unzip -l` 核对 32 个 PCM |
| AudioTrack 初始化/欠载 | 单实例复用；首次进页面预创建；缓冲用 `minBufferSize` 倍数；埋点测冷/热延迟 |
| API 21–22 与 23+ 差异 | 构造器与音频焦点分支；minSdk 21 真机/模拟器各测一次 |
| 静音/耳机/焦点 | `USAGE_ASSISTANCE_ACCESSIBILITY`；transient focus；`AUDIO_BECOMING_NOISY` 停止在 M4 补，当前仅覆盖音频焦点丢失 |
| Edge 合成失败 | `synth_edge.py` 每条重试 3 次；仍失败回退 SAPI/真人录音，不把在线依赖带进 APK |
| token 同步漏项 | `check_tokens.py` 进构建前检查；缺一处直接失败 |
| 长数字/科学计数法解析错 | 单测覆盖 1–15 位、16+ 位、`E+`/`E-`、小数逗号、印度分组 |
| TalkBack 双读 | 每次发声前查 `isTouchExplorationEnabled`；开启时自建语音完全关闭 |
| OneDrive 同步拖慢/锁 `.git` | 客户端排除 `build`、`app\build`、`.gradle`；本轮实测 `app` 目录带 `Everyone Deny DeleteSubdirectoriesAndFiles`，Gradle 清 `app\build` 会 AccessDenied，临时用 `-I D:\gradle-build\builddir.init.gradle` 把 buildDir 移到 D 盘验证；长期可改 ACL 或把构建目录移出 OneDrive |
| release 签名 | 暂用 debug 签名；发布前建 keystore 或明确“仅本地/自用” |
| GPL-3.0 传染 | 按 GPL-3.0 发布并署名上游；README 提供源码地址 |
| 拼接机械感 | 整句短语优先、15ms 交叉淡化、构建期统一响度 |

## 11. 交付物与完成定义

1. 本仓库（`AGENTS.md`、`docs/`、`speech/`、语音资源），分支 `feat/offline-voice`。
2. `dist\` 下的 debug / release APK（本地产物，不进 git）。
3. `tools/voice/` 语音包工程（`tokens.tsv`、`synth_edge.py`、`synth_sapi.ps1`、`render.ps1`、`check_tokens.py`、`SOURCE.md`）。
4. `tools/adb/` 自动化脚本与验收记录。
5. README 增补：离线语音特性、构建方式、录音替换说明、GPL 源码地址。

**DoD**：ACCEPTANCE 全勾并有记录表行；release APK 无 `INTERNET`、96 个 PCM（三音色）齐全；`check_tokens.py` 通过；TalkBack 不双读；`git status` 干净且 tag 已打。

## 12. 修订记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v4 | 2026-12-02 | 初版计划、M0 执行记录 |
| v5 | 2026-12-02 | 修正环境/接线点/工时不一致；补 27 段语音包与体积算式；补 SAPI 生成链路、单点发声、线程/音频路由、VoiceKeyMap/VoiceCapture、测试矩阵、风险与 DoD；M4.5 科学键列为可选 |
| v5.1 | 2026-12-02 | 按只读审查修正：等号 1011 保留振动、long 判定优先于 E 记数、语速项移出 v1 验收、补 TalkBack 触发点、单段上限与 450KB 预算口径、指数 11–19 读法 |
| v5.3 | 2026-12-02 | 语音改为构建期 Edge 神经语音（Xiaoxiao，rate -20%），32 段 / 15.50s / 495,964 bytes；结果改中文自然数读；单测 69 项；APK 8,650,186 bytes |
| v5.4 | 2026-12-02 | 三音色（晓晓/晓伊/云希）各 32 段，合计 1,345,572 bytes；rate -10%、20ms 头尾；新增语速三档（0.85/1.0/1.15）与音色设置；`check_tokens.py` 校验三套；APK 8,705,368 bytes |
| v5.5 | 2026-12-02 | 修复 `silenceremove stop_periods=1` 把句中停顿当结尾、截断 `err`/`long` 等整句的问题；改为首尾各裁一次并保留句中停顿；三套重新渲染后合计 1,388,892 bytes；真机 quick 71/71 通过；APK 8,743,565 bytes |
| v5.2 | 2026-12-02 | M1–M3 落地后回写：实际 9.58s / 306,692 bytes、8 处普通键替换、JVM 55 项全绿、OneDrive ACL 构建绕行、耳机拔出/交叉淡化留 M4 |
| v5.6 | 2026-12-02 | M4 收尾：`PcmMixer` 15ms 交叉淡化、`ACTION_AUDIO_BECOMING_NOISY` 停声、音频焦点请求/释放成对、延迟埋点与 `collect_latency.py`；M5 自动验收 87/87；M6 独立 release keystore、versionName 1.0 / versionCode 55、release APK 3,641,556 bytes；发布 v1.0 |
| v5.7 | 2026-12-02 | 新增“静音时播报”开关（默认关闭）；关闭时 `AudioManager.ringerMode` 为静音/振动则跳过按键、结果与错误播报；TalkBack 分支不变；真机验证关闭/开启/正常模式与 quick 71/71；合并进 v1.0，版本号保持 1.0 / 55，release 3,642,353 bytes |
