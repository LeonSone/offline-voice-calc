# 纯离线语音计算器 · 实施计划

> 版本 v4（2026-12-02）。本文件是唯一计划源，`AGENTS.md` 是协作入口，词表细节见 `docs/VOICE-PACK.md`，验收细节见 `docs/ACCEPTANCE.md`。

## 0. 状态

| 项 | 状态 |
|---|---|
| 仓库迁移到 `D:\OneDrive\DouBao\offline-voice-calc` | 已完成 |
| 文档（AGENTS / PLAN / VOICE-PACK / ACCEPTANCE / MIGRATION） | 已完成 |
| 工具链（JDK 17 / SDK / ffmpeg / Python） | 未开始 |
| 首次构建 | 未开始 |
| `speech/` 代码与语音包 | 未开始 |

## 1. 目标

在 OpenCalc（Kotlin / GPL-3.0）上新增一层**完全离线**的语音播报：按键与结果都走"预录音节 + AudioTrack 拼接"，不依赖任何 TTS 引擎、不申请网络权限，APK 体积增量控制在 0.5MB 以内。

具体指标与判定方法见 `docs/ACCEPTANCE.md`，摘要：

- 按键冷启动 ≤150ms、热态 ≤60ms 出声
- 结果 1–15 位逐位完整读出，负数/小数/科学计数法均正确
- 飞行模式全功能可用，manifest 无 `INTERNET`
- TalkBack 开启时不双重播报

## 2. 已锁定的决策

| 项 | 选择 | 理由 |
|---|---|---|
| 基线 | OpenCalc `main @ 0584d61`（3.2.1） | Kotlin、minSdk 21、targetSdk 35、体积约 2MB；解析内核完整 |
| 语音实现 | 音节拼接（PCM + AudioTrack） | 体积 <0.5MB、延迟 30–50ms、天然离线 |
| 读法 | 结果逐位读 | 规避中文变调与长数字失控 |
| 语言 | 中文优先 | 词表按 `zh/` 组织，预留 `en/` |
| 占位音 | 离线引擎批量生成，后续可换真人 | 代码不变，整包替换 |
| 许可证 | 继承 GPL-3.0 | 衍生项目必须开源 |
| 项目根 | `D:\OneDrive\DouBao\offline-voice-calc` | 全部内容收在子目录 |
| 工具链 | `D:\Dev\tools` 便携版 | 不写 C 盘，不污染系统 |
| 验收 | 本机 USB adb 优先 | 无线 adb 备选 |

## 3. 现状核查（已读源码确认）

- OpenCalc 为传统 View + viewBinding（非 Compose），`compileSdk 35 / minSdk 21 / targetSdk 35`，Kotlin 100%，GPL-3.0。
- 关键接入点：
  - `MainActivity.updateDisplay(view, value)` —— 数字与符号按键的统一入口。
  - `MainActivity.keyVibration(view)` —— 每个有效按键都会调用，是**最适合挂按键语音的钩子**。
  - `MainActivity.equalsButton(view)` —— 结果在此定稿并写回输入框。
  - `MainActivity.clearButton / backspaceButton` —— 清空与退格。
  - `MainActivity.updateResultDisplay()` —— 实时预览，**不能挂播报**。
  - `MyPreferences` / `SettingsActivity` —— 设置存储与设置页。
- 构建环境：本机 Windows（i7-13700H / RTX 4060），当前只有 git，JDK 与 Android SDK 未安装。

## 4. 架构

```
offline-voice-calc/
├── AGENTS.md
├── docs/ (PLAN / VOICE-PACK / ACCEPTANCE / MIGRATION)
├── app/src/main/java/com/darkempire78/opencalculator/speech/
│   ├── VoicePack.kt        // 词表清单、raw 资源索引、预加载
│   ├── ClipSpeaker.kt      // AudioTrack 流式播放 + generation 打断
│   ├── NumberSpeech.kt     // 数字/表达式 → token 序列
│   └── VoiceController.kt  // onKey / onResult / onError，TalkBack 让位
├── app/src/main/res/raw/v_*.pcm
├── tools/voice/            // tokens.tsv、render.ps1、demo_full.wav
├── tools/adb/              // tap_buttons.py、collect_latency.py、analyze_audio.ps1
└── dist/                   // 本地 APK，不进 git
```

数据流：

```
按键 → VoiceController.onKey(view) → token → ClipSpeaker.speak(listOf(token))
等号 → Calculator 求值 → NumberSpeech.tokens(result) → speak("等于" + tokens)
```

## 5. 词表

22 段必备 + 5 段可选，合计约 390KB。完整 token 表、音频参数、命名规则、录制与替换流程见 `docs/VOICE-PACK.md`。

## 6. 接线点

| 文件 | 位置 | 改法 |
|---|---|---|
| `MainActivity.kt` | `keyVibration(view)` | 拆为 `keyFeedback(view)`：振动受原设置控制，语音受新设置控制；token 由 `view.id` + 按钮文本推导 |
| `MainActivity.kt` | 各 `keyVibration(view)` 调用点（约 20 处） | 机械替换为 `keyFeedback(view)` |
| `MainActivity.kt` | `equalsButton()` 成功分支 | `voice.onResult(formattedResult)` |
| `MainActivity.kt` | `equalsButton()` 错误分支 | `voice.onError()` |
| `MainActivity.kt` | `clearButton()` / `backspaceButton()` | `voice.onKey()` |
| `MyPreferences.kt` | 新增字段 | `voiceEnabled`、`keyVoiceEnabled`、`speechRate` |
| `SettingsActivity` + `prefs.xml` | 新增"语音播报"分组 | 两个开关 + 语速滑杆 |
| `AndroidManifest.xml` | 不加 `INTERNET` | 反向核对 |

注意：输入框会插入千分位分隔符，`NumberSpeech` 必须先按 `groupingSeparatorSymbol` 剔除再解析。

## 7. 里程碑

| 阶段 | 内容 | 产出 | 预估 |
|---|---|---|---|
| M0 工具链与构建 | 便携版 JDK/SDK/Python 装到 `D:\Dev\tools`，目录联接到 `D:\Dev\build`，首次 `assembleDebug` 通过 | 可编译工程 | 1 天 |
| M1 语音包 | `tokens.tsv` + `render.ps1`，生成 22 段与试听样片 | 语音包 | 1 天 |
| M2 播放内核 | `VoicePack` / `ClipSpeaker` / `NumberSpeech` + JVM 单测 | 单测全绿 | 1 天 |
| M3 接线 | `keyFeedback`、等号/错误播报、设置项 | 可安装 debug APK | 1 天 |
| M4 打磨 | 长数字、E 记数、连按合并、耳机/静音、语速、延迟埋点 | release APK | 1.5 天 |
| M5 真机验收 | USB adb、四项自动验证、TalkBack 让位 | 验收记录 | 1.5 天 |
| M6 开源交付 | README、GPL 署名、F-Droid 元数据 | 可发布仓库 | 0.5 天 |

合计约 **8.5–9.5 人日**（M0 已因环境重装上调）。

## 8. M0 具体命令（本机 Windows）

```powershell
$tools = "D:\Dev\tools"; New-Item -ItemType Directory -Force $tools | Out-Null

# JDK 17（Adoptium zip，解压即用）
Invoke-WebRequest "https://api.adoptium.net/v3/binary/latest/17/ga/windows/x64/jdk/hotspot/normal/eclipse?project=jdk" -OutFile "$env:TEMP\jdk17.zip"
Expand-Archive "$env:TEMP\jdk17.zip" -DestinationPath $tools -Force
$jdk = (Get-ChildItem $tools -Directory -Filter "jdk-17*" | Select-Object -First 1).FullName

# Android 命令行工具
New-Item -ItemType Directory -Force "$tools\android-sdk\cmdline-tools" | Out-Null
Invoke-WebRequest "https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip" -OutFile "$env:TEMP\cmdline-tools.zip"
Expand-Archive "$env:TEMP\cmdline-tools.zip" -DestinationPath "$tools\android-sdk\cmdline-tools" -Force
Rename-Item "$tools\android-sdk\cmdline-tools\cmdline-tools" "$tools\android-sdk\cmdline-tools\latest"

# ffmpeg（gyan 便携包）
Invoke-WebRequest "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" -OutFile "$env:TEMP\ffmpeg.zip"
Expand-Archive "$env:TEMP\ffmpeg.zip" -DestinationPath $tools -Force
$ff = (Get-ChildItem $tools -Directory -Filter "ffmpeg-*" | Select-Object -First 1).FullName
Rename-Item $ff "$tools\ffmpeg" -ErrorAction SilentlyContinue

# Python（跑 tools\adb 脚本）
winget install --id Python.Python.3.12 --location "$tools\python" --silent --accept-package-agreements --accept-source-agreements

$paths = "$jdk\bin;$tools\android-sdk\platform-tools;$tools\ffmpeg\bin;$tools\python;$tools\python\Scripts"
[Environment]::SetEnvironmentVariable("JAVA_HOME", $jdk, "User")
[Environment]::SetEnvironmentVariable("ANDROID_HOME", "$tools\android-sdk", "User")
[Environment]::SetEnvironmentVariable("GRADLE_USER_HOME", "D:\Dev\gradle-home", "User")
[Environment]::SetEnvironmentVariable("Path", "$paths;" + [Environment]::GetEnvironmentVariable("Path","User"), "User")
$env:JAVA_HOME = $jdk; $env:ANDROID_HOME = "$tools\android-sdk"; $env:GRADLE_USER_HOME = "D:\Dev\gradle-home"
$env:Path = "$paths;$env:Path"

& "$tools\android-sdk\cmdline-tools\latest\bin\sdkmanager.bat" --licenses
& "$tools\android-sdk\cmdline-tools\latest\bin\sdkmanager.bat" "platform-tools" "platforms;android-35" "build-tools;35.0.0"

New-Item -ItemType Directory -Force D:\Dev\build\.gradle, D:\Dev\build\root, D:\Dev\build\app | Out-Null
cmd /c mklink /J ".gradle" "D:\Dev\build\.gradle"
cmd /c mklink /J "build"    "D:\Dev\build\root"
cmd /c mklink /J "app\build" "D:\Dev\build\app"

.\gradlew.bat :app:assembleDebug
```

首次构建约 5–15 分钟；缓存全部落在 `D:\Dev`，不进 OneDrive。

## 9. 验收

按 `docs/ACCEPTANCE.md` 执行：四项自动化（按键延迟、点击完整性、音频完整性、TalkBack 让位）+ 人工听感 + 飞行模式回归。

## 10. 风险

| 风险 | 对策 |
|---|---|
| OneDrive 同步构建产物 | junction 到 `D:\Dev`，`GRADLE_USER_HOME` 同理 |
| 安装器写回 C 盘 | 一律便携 zip；winget 必带 `--location`，装后用 `Get-Command` 复核 |
| 中文/非 ASCII 路径 | 项目目录名保持 `offline-voice-calc` |
| USB 授权与厂商限制 | 手机确认 RSA 指纹；小米/华为开"USB 安装" |
| GPL-3.0 传染 | 按 GPL-3.0 发布并署名上游 |
| 拼接机械感 | 整句短语优先、15ms 交叉淡化、构建期统一响度 |
| 占位音版权 | 自录最干净；模型生成需核对许可 |

## 11. 交付物

1. 本仓库（含 `AGENTS.md`、`docs/`、`speech/`、语音资源），分支 `feat/offline-voice`。
2. `dist\` 下的 debug / release APK（本地产物，不进 git）。
3. `tools/voice/` 语音包工程。
4. `tools/adb/` 自动化脚本与验收记录。
5. README 增补：离线语音特性、构建方式、录音替换说明。
