# AGENTS.md

> 任何 agent、协作者或未来的自己，先读这份，再读 `docs/PLAN.md`。

## 1. 项目是什么

OpenCalc 的 fork。上游 `https://github.com/Darkempire78/OpenCalc`，GPL-3.0，基线 `main @ 0584d61`（versionName 3.2.1 / versionCode 54）。

唯一的增量是一件事：**纯离线的按键与结果语音播报**。实现方式是预录音节 + AudioTrack 流式拼接，不接任何 TTS 引擎、不发任何网络请求。计算、界面、主题、历史记录全部沿用上游。

## 2. 目录职责

| 路径 | 职责 | 可否修改 |
|---|---|---|
| `app/src/main/java/com/darkempire78/opencalculator/speech/` | 语音层唯一入口：`VoicePack` / `ClipSpeaker` / `NumberSpeech` / `VoiceKeyMap` / `VoiceController` / `VoiceCapture` | 新增，自由改 |
| `app/src/main/java/com/darkempire78/opencalculator/calculator/` | 表达式解析与求值内核 | **不改** |
| `app/src/main/java/com/darkempire78/opencalculator/activities/MainActivity.kt` | 只允许把既有 `keyVibration` 调用点替换为 `keyFeedback`；等号在成功/错误分支各加一行播报，长按清空补一行；其余不动 | 最小改动 |
| `app/src/main/res/raw/v_*.pcm` | 三套语音资源：`v_` 晓晓、`vy_` 晓伊、`vz_` 云希，各 32 段 | 由脚本生成，不手改 |
| `tools/voice/` | `tokens.tsv`、`synth_edge.py`、`synth_sapi.ps1`、`render.ps1`、`check_tokens.py`、`SOURCE.md`、试听样片 | 自由改 |
| `tools/adb/` | 真机自动化与音频分析 | 自由改 |
| `docs/` | 计划、词表、验收、迁移记录 | 自由改 |
| `dist/` | 本地构建的 APK，**不进 git**（`.gitignore` 已忽略 `*.apk`） | 产物目录 |

## 3. 环境

- 项目根：`D:\OneDrive\DouBao\offline-voice-calc`
- 工具链（D 盘根目录，目录名即工具名）：
  - `D:\jdk17` — Microsoft OpenJDK 17.0.21.1（便携解压）
  - `D:\android-sdk` — cmdline-tools / platform-tools 37.0.3 / platforms;android-35 / build-tools;35.0.0
  - `D:\ffmpeg` — 9.0.2 full build（`bin\ffmpeg.exe`）
  - `D:\Python313` — 3.13.17
- 构建缓存：`GRADLE_USER_HOME=D:\gradle-home`（Gradle 8.10.2 wrapper、依赖、`init.d\mirrors.gradle` 镜像配置）；常规 `build`、`.gradle`、`app\build` 生成在项目内。**当前环境注意**：OneDrive 给 `app` 目录设了 `Everyone Deny DeleteSubdirectoriesAndFiles`，Gradle 清 `app\build` 会 `AccessDenied`；本轮验证用临时 `buildDir` 绕开（见下），没有擅自改 ACL。
- 环境变量（用户级）：`JAVA_HOME`、`ANDROID_HOME`、`ANDROID_SDK_ROOT`、`GRADLE_USER_HOME`；用户 Path 前置 `D:\jdk17\bin`、`D:\android-sdk\platform-tools`、`D:\android-sdk\cmdline-tools\latest\bin`、`D:\ffmpeg\bin`、`D:\Python313`、`D:\Python313\Scripts`
- 常用命令：

```powershell
.\gradlew.bat :app:assembleDebug
.\gradlew.bat :app:testDebugUnitTest
.\gradlew.bat :app:assembleRelease
adb install -r dist\offline-voice-calc-debug.apk
python tools\voice\synth_edge.py --force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1
python tools\voice\check_tokens.py
python tools\adb\verify_voice.py
python tools\adb\collect_latency.py
powershell tools\adb\analyze_audio.ps1 -Pcm dist\cap\last.pcm
```

当前 ACL 环境下的构建验证命令（不写回购）：

```powershell
.\gradlew.bat -I D:\gradle-build\builddir.init.gradle `
  --project-cache-dir D:\gradle-build\offline-voice-calc\project-cache `
  :app:testDebugUnitTest :app:assembleDebug --no-daemon
```

## 4. 硬约束

1. **运行时零网络**：不新增 `INTERNET` 权限，运行时不调用任何 TTS 引擎、不请求云合成。语音允许在**构建期**用 Edge 神经语音/大模型 TTS 生成，生成结果只以 `res/raw/{v_,vy_,vz_}*.pcm` 进包。
2. **token 多处同步 + 自动检查**：新增一个读音，必须同时改 `tools/voice/tokens.tsv`、`tools/voice/render.ps1`、`speech/VoicePack.kt`，并用 `synth_edge.py` + `render.ps1` 生成三套 `res/raw`；改完跑 `python tools\voice\check_tokens.py`，漏任何一套都直接失败。
3. **不在 `updateResultDisplay()` 挂播报**。那是边输入边算的实时预览，挂上去会每按一键读一遍半截结果。
4. **TalkBack 开启时让位**：检测 `AccessibilityManager.isTouchExplorationEnabled`，自建语音关闭，交给系统 `announceForAccessibility`，否则双重播报。
5. **录音旁路只在 debug 生效**：`VoiceCapture` 必须由 `BuildConfig.DEBUG` 控制，release 不落盘。
6. **不改计算内核**。语音层只消费 `formattedResult` 字符串，不参与求值。
7. **单点发声**：普通按键只在 `keyFeedback` 里发声；等号只在 `VoiceController.onResult` 里合句；长按清空是唯一直接调 `VoiceController.onKey("clr")` 的例外。其余调用点不得散落发声，否则双读。
8. **静音/振动默认让位**：`MyPreferences.voiceInSilentMode` 默认 `false`；`VoiceController` 在 TalkBack 分支之后、发声之前检查 `AudioManager.ringerMode`，静音/振动直接跳过。用户显式开启后才在静音模式下播报。

## 5. 工作流

1. 读 `docs/PLAN.md` 确认当前里程碑，不跳阶段。
2. 改代码前先读上游对应文件，确认调用点没变（上游可能更新）。
3. 新增或修改语音逻辑，先跑 JVM 单测（token 化、负数、小数、科学计数法）。
4. 装机后用 `docs/ACCEPTANCE.md` 的四项自动验证 + 人工听感确认。
5. 结果记进 `docs/ACCEPTANCE.md` 的记录表，不口头通过。

## 6. 当前状态（2026-12-02）

- 当前状态以 `docs/PLAN.md` §0 为准（2026-12-02 核查）：M0–M6 已完成，当前分支 `main`；语音层 `speech/` 七个类（含 `PcmMixer`）、`MainActivity` 接线、设置开关、三音色 96 段 PCM、语速三档、音色三选一已落地；JVM 74 项单测与 `assembleDebug` / `assembleRelease` 通过；Android 16 真机自动化验收 87/87，quick 71/71；延迟 P50 5ms / P95 7ms。
- 语音包：96 段 `res/raw/{v_,vy_,vz_}*.pcm` 合计 1,388,892 bytes；晓晓 483,030 / 晓伊 409,326 / 云希 496,536；三套均为 Edge `rate=-10%`，段首尾 20ms；`check_tokens.py` 三套一致。
- 已修缺陷：音色/语速/按键/结果/总开关热切换不生效；`MyPreferences` 五个语音属性已改为实时 getter，设置改完立即生效，无需重建 Activity（2026-12-02 复测）。
- 已修缺陷：`render.ps1` 的 `silenceremove stop_periods=1` 会在句中第一个停顿处截断整句，`v_long` 1.85s→0.258s、`v_err` 1.75s→0.463s；改为首尾各裁一次并保留句中停顿，三套重渲染后 `err`/`long` 0.7–1.0s。
- 已补：`PcmMixer` 15ms 线性交叉淡化；`ACTION_AUDIO_BECOMING_NOISY` 停声；播报结束后释放音频焦点；`collect_latency.py` 已接入 `VoiceLatency` 埋点。
- 新增：设置页“静音时播报”开关（默认关闭，铃声静音/振动时不发声）；`VoiceController` 在 TalkBack 分支后判断，TalkBack 不受影响；已合并进 v1.0 Release。
- v1.0 release：`dist\OpenCalc-Voice-1.0-release.apk`，3,642,353 bytes，`versionName 1.0` / `versionCode 55`，独立 release keystore 签名；含“静音时播报”开关；keystore 与 `keystore.properties` 均在本地、被 `.gitignore` 排除，**不要入库或外传**。
- 构建注意：OneDrive ACL 阻止项目内 `app\build` 清空，需用 `D:\gradle-build\builddir.init.gradle` 临时 buildDir，或由用户修复 ACL。
- 联网说明：工具链安装经用户授权；构建依赖走 `D:\gradle-home\init.d\mirrors.gradle`（Google Maven 直连 + 阿里云 public），Gradle 发行版走腾讯镜像，均为 M0 实测后选定；语音构建期走 Edge TTS，不进运行时。
