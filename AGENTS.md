# AGENTS.md

> 任何 agent、协作者或未来的自己，先读这份，再读 `docs/PLAN.md`。

## 1. 项目是什么

OpenCalc 的 fork。上游 `https://github.com/Darkempire78/OpenCalc`，GPL-3.0，基线 `main @ 0584d61`（versionName 3.2.1 / versionCode 54）。

唯一的增量是一件事：**纯离线的按键与结果语音播报**。实现方式是预录音节 + AudioTrack 流式拼接，不接任何 TTS 引擎、不发任何网络请求。计算、界面、主题、历史记录全部沿用上游。

## 2. 目录职责

| 路径 | 职责 | 可否修改 |
|---|---|---|
| `app/src/main/java/com/darkempire78/opencalculator/speech/` | 语音层唯一入口：`VoicePack` / `ClipSpeaker` / `NumberSpeech` / `VoiceController` | 新增，自由改 |
| `app/src/main/java/com/darkempire78/opencalculator/calculator/` | 表达式解析与求值内核 | **不改** |
| `app/src/main/java/com/darkempire78/opencalculator/activities/MainActivity.kt` | 只允许把既有 `keyVibration` 调用点替换为 `keyFeedback`，并在等号/清空/退格处加一行播报 | 最小改动 |
| `app/src/main/res/raw/v_*.pcm` | 22 段语音资源 | 由脚本生成，不手改 |
| `tools/voice/` | `tokens.tsv`、`render.ps1`、试听样片 | 自由改 |
| `tools/adb/` | 真机自动化与音频分析 | 自由改 |
| `docs/` | 计划、词表、验收、迁移记录 | 自由改 |
| `dist/` | 本地构建的 APK，**不进 git**（`.gitignore` 已忽略 `*.apk`） | 产物目录 |

## 3. 环境

- 项目根：`D:\OneDrive\DouBao\offline-voice-calc`
- 工具链：`D:\Dev\tools`（JDK 17 / Android SDK / ffmpeg / Python），一律便携版
- 构建缓存：`GRADLE_USER_HOME=D:\Dev\gradle-home`；`build`、`.gradle`、`app\build` 用目录联接指向 `D:\Dev\build`
- 常用命令：

```powershell
.\gradlew.bat :app:assembleDebug
adb install -r dist\offline-voice-calc-debug.apk
python tools\adb\tap_buttons.py
python tools\adb\collect_latency.py
powershell tools\adb\analyze_audio.ps1
```

## 4. 硬约束

1. **不新增 `INTERNET` 权限**，不引入任何在线 TTS 或云合成。
2. **token 三处同步**：新增一个读音，必须同时改 `tools/voice/tokens.tsv`、`tools/voice/render.ps1`、`speech/VoicePack.kt`，缺一处就会静音。
3. **不在 `updateResultDisplay()` 挂播报**。那是边输入边算的实时预览，挂上去会每按一键读一遍半截结果。
4. **TalkBack 开启时让位**：检测 `AccessibilityManager.isTouchExplorationEnabled`，自建语音关闭，交给系统 `announceForAccessibility`，否则双重播报。
5. **录音旁路只在 debug 生效**：`VoiceCapture` 必须由 `BuildConfig.DEBUG` 控制，release 不落盘。
6. **不改计算内核**。语音层只消费 `formattedResult` 字符串，不参与求值。

## 5. 工作流

1. 读 `docs/PLAN.md` 确认当前里程碑，不跳阶段。
2. 改代码前先读上游对应文件，确认调用点没变（上游可能更新）。
3. 新增或修改语音逻辑，先跑 JVM 单测（token 化、负数、小数、科学计数法）。
4. 装机后用 `docs/ACCEPTANCE.md` 的四项自动验证 + 人工听感确认。
5. 结果记进 `docs/ACCEPTANCE.md` 的记录表，不口头通过。

## 6. 当前状态（2026-12-02）

- 已完成：仓库迁移、目录骨架、文档四件套。
- 未开始：工具链安装、首次构建、`speech/` 代码、语音包录制。
- 未授权：任何联网行为、任何 C 盘安装。
