<div align="center">

<img width="180" src="app/src/main/res/mipmap-xxxhdpi/ic_launcher_foreground.png" alt="OpenCalc Voice">

# OpenCalc Voice

### 纯离线的按键与结果语音计算器

![License](https://img.shields.io/badge/license-GPL--3.0-blue?style=flat-square)
![Android](https://img.shields.io/badge/Android-5.0%2B-3ddc84?style=flat-square)
![Runtime](https://img.shields.io/badge/runtime-100%25%20offline-orange?style=flat-square)
![No INTERNET](https://img.shields.io/badge/permission-no%20INTERNET-lightgrey?style=flat-square)

</div>

**OpenCalc Voice** 是 [OpenCalc](https://github.com/Darkempire78/OpenCalc) 的 Android fork。计算内核、主题、历史记录、科学模式全部沿用上游；唯一增量是**运行时完全离线的中文语音播报**：按按键读键名，按等号读结果。

不接系统 TTS，不调用云合成，不发任何网络请求，APK 不申请 `INTERNET` 权限。

> 本项目不是 OpenCalc 官方版本。上游版权与 GPL-3.0 许可见 [LICENSE](LICENSE)。

## 下载

正式版：[v1.0](https://github.com/LeonSone/offline-voice-calc/releases/tag/v1.0)，release 签名，3,641,556 bytes。历史测试版（已被 v1.0 取代）：[v3.2.1-voice.2](https://github.com/LeonSone/offline-voice-calc/releases/tag/v3.2.1-voice.2)。

## 截图

| 计算器 | 结果播报 | 语音设置 |
|---|---|---|
| <img src="docs/images/main.jpg" width="220" alt="计算器主界面"> | <img src="docs/images/result.jpg" width="220" alt="结果 15"> | <img src="docs/images/voice-settings.jpg" width="220" alt="语音设置"> |

## 功能

- **默认键盘播报**：数字、`.`、`+` `−` `×` `÷`、`%`、左右括号、`AC`、退格、等号。
- **结果播报**：整数按中文自然数读（`15` → “十五”，`1234` → “一千二百三十四”），小数逐位读（`3.14` → “三点一四”）。
- **三音色**：晓晓（默认）、晓伊、云希；三套预录 PCM，切换即时生效。
- **三档语速**：慢 `0.85×`、标准 `1.0×`、快 `1.15×`；播放侧变速，不改音高、不重录资源。
- **三个开关**：语音总开关、按键播报、结果播报；改完立即生效，重启后保持。
- **错误与长结果**：`1÷0` 读“无法计算”；超过 15 位的整数或大指数读“结果过长”，不逐位念几十秒。
- **TalkBack 让位**：检测到触摸探索开启时关闭自建语音，交给系统朗读，避免双重播报。
- **耳机拔出保护**：收到 `ACTION_AUDIO_BECOMING_NOISY` 立即停声，避免外放突袭。
- **接缝交叉淡化**：相邻片段重叠 15ms 线性混合，消除拼接“咔哒”声。
- **静音时播报开关**：默认关闭；关闭时铃声静音/振动下不朗读，开启后照常朗读。
- **飞行模式可用**：所有音频来自 APK 内置资源，断网不影响功能。

科学模式里的 `sin/cos/tan/ln/log/√/x²/π/e/INV` 等扩展键目前只振动、不播报，属于 v1 的明确边界。

## 语音如何工作

| 阶段 | 做法 |
|---|---|
| 构建期 | `tools/voice/synth_edge.py` 调 Edge 神经语音逐条合成，`render.ps1` 裁静音、归一响度、补 20 ms 首尾，输出 16 kHz / 16-bit / mono PCM |
| 运行期 | `VoicePack` 从 `res/raw` 读 PCM；`ClipSpeaker` 用单个 `AudioTrack`（`MODE_STREAM`）+ 单播放线程 + `generation` 计数器拼接与打断 |
| 网络 | APK 不含 `INTERNET` 权限；运行时不调用任何 TTS 引擎或云服务 |

内置三套语音共 **96 段 PCM（1,388,892 bytes）**：晓晓 483,030 B / 晓伊 409,326 B / 云希 496,536 B，各 32 段。

## 读数规则

| 输入/结果 | 播报 |
|---|---|
| `15` | 十五 |
| `1234` | 一千二百三十四 |
| `3.14` | 三点一四 |
| `-7` | 负七 |
| `1.2E+10` | 一点二乘以十的十次方 |
| `1.2E-10` | 一点二乘以十的负十次方 |
| 超过 15 位的整数 | 结果过长 |
| `1÷0` | 无法计算 |

语音层只消费界面已经格式化好的 `formattedResult` 字符串，不参与表达式求值。

## 构建

要求：

- JDK 17
- Android SDK Platform 35、Build Tools 35.0.0
- Gradle Wrapper 8.10.2（仓库自带，首次构建自动下载）
- Android Studio 或命令行 SDK 均可

```bash
git clone https://github.com/LeonSone/offline-voice-calc.git
cd offline-voice-calc
./gradlew :app:testDebugUnitTest :app:assembleDebug
```

Windows：

```powershell
.\gradlew.bat :app:testDebugUnitTest :app:assembleDebug
```

产物在 `app/build/outputs/apk/debug/app-debug.apk`。debug 包名比 release 多一个 `.debug` 后缀，可与官方 OpenCalc 共存。

release 签名读取仓库根目录的 `keystore.properties`（本机文件，不入库）；没有该文件时回退到 debug 签名，仅用于开发验证。公开版 v1.0 使用独立 release keystore，证书 SHA-256 见 Release 说明。

## 安装与使用

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

打开应用 → 右上角菜单 → 设置 → 语音，可调总开关、按键/结果播报、语速和音色。默认三音色为晓晓、语速标准。

## 重新生成语音包

```bash
pip install edge-tts
python tools/voice/synth_edge.py --voice zh-CN-XiaoxiaoNeural --rate "-10%" --out-dir tools/voice/build/edge --force
python tools/voice/check_tokens.py
```

Windows 上用仓库脚本渲染 PCM（需要 ffmpeg）：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1 -InDir tools\voice\build\edge_yi -Variant vy_
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1 -InDir tools\voice\build\edge_yun -Variant vz_
python tools\voice\check_tokens.py
```

`render.ps1` 默认使用 `D:\ffmpeg\bin\ffmpeg.exe`，其他环境用 `-Ffmpeg` 指定路径。完整的三音色命令、token 表和来源说明见 [docs/VOICE-PACK.md](docs/VOICE-PACK.md) 与 [tools/voice/SOURCE.md](tools/voice/SOURCE.md)。

Edge TTS 只在构建期使用；仓库不包含声库、模型权重或提取工具。公开再分发前请自行复核语音输出内容的使用条款。

## 测试与验收

```bash
# JVM 单测：token 化、负数、小数、科学计数法
./gradlew :app:testDebugUnitTest

# 三套 token / 脚本 / 资源一致性
python tools/voice/check_tokens.py

# 真机自动化：按键与结果逐字节比对、音色、语速、开关、打断、持久化
python tools/adb/verify_voice.py
```

真机脚本依赖 debug 包的录音旁路 `files/voice_capture/last.pcm`，需要先安装 debug APK 并连接设备。脚本目前按 1264×2780 / density 560 的菜单与滑动坐标调过，其他分辨率需要改 `open_settings()` 和 `scroll_to_voice()` 里的坐标。

音频拼接质量可用 ffmpeg 判定段间空洞与峰值：

```powershell
powershell tools\adb\analyze_audio.ps1 -Pcm dist\cap\last.pcm
```

完整验收项、阈值和记录见 [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)。

## 目录

| 路径 | 内容 |
|---|---|
| `app/src/main/java/.../speech/` | 语音层：`VoicePack`、`ClipSpeaker`、`NumberSpeech`、`VoiceKeyMap`、`VoiceController`、`VoiceCapture` |
| `app/src/main/java/.../calculator/` | 上游计算内核，未改动 |
| `app/src/main/res/raw/` | 三套预录 PCM（`v_` 晓晓 / `vy_` 晓伊 / `vz_` 云希） |
| `tools/voice/` | token 表、Edge/SAPI 合成、PCM 渲染、一致性检查 |
| `tools/adb/` | 真机验收与音频分析脚本 |
| `docs/` | 计划、语音包说明、验收清单、迁移记录 |
| `dist/` | 本地构建产物，已 gitignore |

## 当前状态

- 计算、主题、历史记录、科学模式沿用 OpenCalc `main @ 0584d61`（上游 3.2.1 / 54）。
- 语音层 M1–M6 已完成：Android 16 真机自动化验收 **87/87 通过**，quick 回归 **71/71 通过**；五项主观听感建议维护者装机复听。
- 片段拼接改为 **15ms 线性交叉淡化**；耳机拔出广播停止播放；音频焦点在每次播报结束后释放。
- 延迟：按键到首次 `AudioTrack.write`，P50 **5ms**、P95 **7ms**、最大 **8ms**（20 对有效样本）；200 次连击 P95 **9ms**、最大 **11ms**（106 对有效样本）。
- v1.0 release APK：3,641,556 bytes，release 签名，`versionName 1.0` / `versionCode 55`，96 段 PCM，无 `INTERNET`。
- 当前 `main` 已加入“静音时播报”开关（默认关闭）；v1.0 Release APK 尚未包含该开关，发版时再升版本号。
- 详细里程碑与已知边界见 [docs/PLAN.md](docs/PLAN.md)，验收记录见 [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)。

## 许可与致谢

- 本项目继承上游 [OpenCalc](https://github.com/Darkempire78/OpenCalc) 的 **GPL-3.0** 许可，修改部分同样以 GPL-3.0 发布。
- 计算内核、界面、主题、历史记录来自 OpenCalc，版权归 Darkempire78 及上游贡献者。
- 语音 PCM 由 Edge 神经语音在构建期合成；来源与再分发提示见 [tools/voice/SOURCE.md](tools/voice/SOURCE.md)。

---

<div align="center">

如果这个 fork 对你有帮助，欢迎给上游 OpenCalc 点一个 Star。

</div>
