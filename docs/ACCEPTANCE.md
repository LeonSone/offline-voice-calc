# 验收清单与记录

> 验收不靠"感觉能响"，按下面的表和命令逐项打勾，结果写进第 8 节记录表。
>
> 2026-12-02 晚（Android 16 真机）v1.0 自动验收：`tools/adb/verify_voice.py` **87/87 全过**（18 主键 + 括号 + 长按清空 + 5 条结果流 + 长结果 + 音色/语速/6 项开关/持久化/打断/恢复）。片段拼接已改为 **15ms 线性交叉淡化**；延迟 20 对有效样本 **P50 5ms / P95 7ms / max 8ms**；静音模式按键抓包 5,698B；耳机拔出广播命中 `VoiceClip: noisy,stop`；音频焦点请求/释放成对。**主观听感见 §6，建议维护者复听。**

## 1. 功能验收

| # | 项 | 判定 | 结果 |
|---|---|---|---|
| 1 | 数字键播报 | 0–9 各自读对应数字，无遗漏无重复 | ✓ 18 主键 + 括号左右逐字节比对 |
| 2 | 运算符播报 | 加/减/乘/除以/点/负/次方/百分比/左括号/右括号 均正确（`点/负/次方` 仅结果读法，无对应按键） | ✓ 加/减/乘/除/百分比/左右括号全过 |
| 3 | 等号播报 | 先"等于"，再按中文自然数读结果（`15`→"十五"），小数位逐位 | ✓ `15`=eq+十+五；`1234`=一千二百三十四 |
| 4 | 小数 | `3.14` 读"三点一四"，不读成"三百一十四" | ✓ 3.14 逐字节命中 |
| 5 | 负数 | `-7` 读"负七" | ✓ 0−7 结果命中 neg+d7 |
| 6 | 科学计数法 | `1.2e10` 读"一点二乘以十的十次方"；`1.2e-10` 读"一点二乘以十的负十次方"（不读 e） | ☐ 未装机（JVM 单测覆盖） |
| 7 | 错误态 | 除以 0 / 域错误 读"无法计算" | ✓ 1÷0 命中 v_err |
| 8 | 清空/退格 | 分别读"清空""退格" | ✓ AC/退格/长按退格=清空 |
| 9 | 连按 | 快速连按 5 个键，只听到最近 1–2 个，不排队重播 | ✓ 连按 20 次只留最后 1 段（11,122B） |
| 10 | 静音模式 | “静音时播报”默认关闭：铃声静音/振动下不朗读；开启后照常朗读；正常模式不受影响 | ✓ 关闭：静音与振动均命中 `silent,skip`、无抓包；开启：静音下按键 5,698B、`1+1` 结果 18,578B；正常模式 5,698B |
| 11 | 耳机切换 | 插拔耳机不崩溃、不丢声道 | ✓ 广播路径：`ACTION_AUDIO_BECOMING_NOISY` 命中 `VoiceClip: noisy,stop`，播放停止；物理插拔建议复测 |
| 12 | TalkBack 让位 | 开启 TalkBack 后自建语音关闭，只剩系统朗读 | ✓ 开启后点键能输入，`voice_capture` 不落盘 |
| 13 | 飞行模式 | 开飞行模式全功能可用 | ✓ 按键与 1+1=2 结果均正常 |
| 14 | 权限核对 | `aapt dump permissions` 输出无 `INTERNET` | ✓ 无 INTERNET，96 个 PCM 进包 |
| 15 | 长结果 | 16 位以上（含 `1.2345E+19`）只读"结果过长"，不逐位读 | ✓ 99999999×99999999 命中 eq+long |
| 16 | 设置持久化 | 总开关/按键/结果三个开关关闭后立即生效，重启后保持 | ✓ 关闭后均无抓包、开启后恢复；6/6，重启后保持 |
| 17 | 语速三档 | 慢/标准/快分别改变播放速度且不明显变调；重启后保持 | ✓ 慢 3,354ms / 标准 2,900ms / 快 2,566ms；单调、重启后保持 |
| 18 | 音色三选一 | 晓晓/晓伊/云希切换后按键与结果均换声；重启后保持 | ✓ 热切换三套均逐字节命中；重启后保持 |

> v1 科学键（sin/cos/tan/ln/log/√/x²/π/e/INV 等）只振动、不播报，不属于失败项；M4.5 再扩展。

## 2. 延迟指标

| 场景 | 阈值 | 实测 |
|---|---|---|
| 冷启动首个按键出声 | ≤150ms | 63ms（force-stop 后首键） |
| 热态按键出声 | ≤60ms | P50 5ms / P95 7ms / max 8ms（20 对有效样本） |
| P95（连续 200 次按键） | ≤80ms | 9ms（200 次连击采集 106 对有效样本；常规 20 对样本 P95 7ms） |

测量方式：`MainActivity.keyFeedback` 入口打 `Log.d("VoiceLatency", "key,$ts")`，`ClipSpeaker` 首次 `write()` 前打 `Log.d("VoiceLatency", "out,$ts")`，用 `tools/adb/collect_latency.py` 抓 logcat 算差值。阈值不含系统音频设备缓冲（约 20–40ms）。

## 3. ADB 接入

USB 直连优先：

```powershell
adb devices            # 手机需已开"USB 调试"，并在弹窗里勾选"始终允许"
adb install -r dist\offline-voice-calc-debug.apk
adb shell am start -n com.darkempire78.opencalculator.debug/com.darkempire78.opencalculator.activities.MainActivity
```

无线备选（Android 11+）：

```powershell
adb pair 192.168.x.x:配对端口      # 开发者选项 → 无线调试 → 使用配对码
adb connect 192.168.x.x:调试端口
```

## 4. 四项自动化验证

### 4.1 按键与结果音频完整性（`tools/adb/verify_voice.py`）

```powershell
python tools\adb\verify_voice.py            # 全量：按键 + 结果 + 音色 + 语速 + 开关 + 打断 + 持久化
python tools\adb\verify_voice.py --quick    # 只跑按键矩阵与结果
```

流程：`uiautomator dump` 取每个按钮 `bounds` 中心 → `input tap` → 取回 `files/voice_capture/last.pcm` → 与 `res/raw` 对应 PCM **逐字节比对**；结果断言 `eq + token` 拼接的期望字节流。全量模式还包含音色三套、语速三档计时、三个播报开关、重启持久化与连按打断。

### 4.2 音频完整性（`tools/adb/analyze_audio.ps1`）

debug 包会把送入 `AudioTrack` 的 PCM 旁路写到 `filesDir/voice_capture/last.pcm`（`BuildConfig.DEBUG` 控制）。每条 utterance 覆盖写入、不追加，单条上限 5 秒（约 160KB）。取回：

```powershell
cmd /c "adb exec-out run-as com.darkempire78.opencalculator.debug cat files/voice_capture/last.pcm > dist\cap\last.pcm"
```

注意：PowerShell 的 `>` 会按文本编码重写，**必须套 `cmd /c`**，否则二进制被破坏。

分析（推荐用脚本，阈值自动判定）：

```powershell
powershell tools\adb\analyze_audio.ps1 -Pcm dist\cap\last.pcm
```

等价的手工命令：

```powershell
ffmpeg -f s16le -ar 16000 -ac 1 -i dist\cap\last.pcm -af "silencedetect=n=-45dB:d=0.03" -f null -
ffmpeg -f s16le -ar 16000 -ac 1 -i dist\cap\last.pcm -af astats=metadata=1 -f null -
```

判定：

- 段间空洞 ≤100ms（-10% 晓晓试听样片实测约 65ms / 68ms；超过 100ms 说明拼接有缝）
- 峰值 ≤ -1dBFS（超过说明削波）
- 总时长与 `tokens.tsv` 累计值偏差 ≤±15%

### 4.3 打断验证

连按 20 次，抓 `last.pcm`，断言只包含最后 1–2 个 token 的音频，长度不超过 1.5s；证明 `generation` 计数器生效。

### 4.4 TalkBack 让位

```powershell
adb shell settings put secure enabled_accessibility_services com.google.android.marvin.talkback/com.google.android.marvin.talkback.TalkBackService
adb shell settings put secure accessibility_enabled 1
```

先清空上一轮抓包：

```powershell
adb shell run-as com.darkempire78.opencalculator.debug rm -rf files/voice_capture
```

再点三个键，`voice_capture` 目录应为空（自建语音与 `VoiceCapture` 均未启动）。另手动开 TalkBack 点一次等号，应能听到系统朗读结果。测完恢复：

```powershell
adb shell settings put secure accessibility_enabled 0
```

## 5. 稳定性

```powershell
adb shell monkey -p com.darkempire78.opencalculator.debug --throttle 80 -v 300
```

300 次随机事件无 `FATAL EXCEPTION`、无 ANR。2026-12-02 实测 Android 16 真机：300 events 注入完成，logcat 无崩溃、无 ANR。

## 6. 人工听感

> 2026-12-02：自动验证已覆盖片段时长、接缝交叉淡化、语速单调与音色切换；以下五项主观听感建议维护者装机复听，不阻断 v1.0 自动验收。

- [ ] 数字之间不"抢拍"，也不拖沓
- [ ] "等于"与首位数字之间无突兀断裂
- [ ] 连续两位相同数字（如 11）能听出是两个"一"
- [ ] 语速三档可感知：慢档明显更慢、快档明显更快，且不变调（API 23+）
- [ ] 音色三选一切换后，按键与结果都换成对应声线，不混音

## 7. 体积与合规

| 项 | 目标 | 实测 |
|---|---|---|
| APK 体积 | debug 可安装，release 增量 ≤1.4MB | **8,644,753 bytes**（debug）/ **3,641,556 bytes**（release v1.0，96 段三音色） |
| `res/raw` 合计 | ≤1.5MB | **1,388,892 bytes**（晓晓 483,030 / 晓伊 409,326 / 云希 496,536） |
| `INTERNET` 权限 | 不存在 | **不存在**（`aapt dump badging/permissions` 均无） |
| GPL-3.0 声明 | README + LICENSE 保留 | **README.md / LICENSE 均在** |

## 8. 记录表

| 日期 | 机型 / Android 版本 | 构建号 | 通过项 | 未通过项 | 备注 |
|---|---|---|---|---|---|
| 2026-12-02 | Android 16 真机 | debug 7,638,317（旧 SAPI 27 段） | `1` 单键音频 = `v_d1`；`12+3=15` 结果音频 = `v_eq+v_d1+v_d5`（39,480 bytes）；`1÷0` 结果音频 = `v_err`；长按退格 = `v_clr`；按键开关热关生效、重启后状态保持；APK 27 个 PCM / 无 `INTERNET` | 全键盘、延迟、TalkBack、耳机、飞行模式、release 未测 | 历史记录，音频用 `VoiceCapture.last.pcm` 字节比对，未做人工听感 |
| 2026-12-02 | Android 16 真机 | debug 8,650,186（晓晓 -20% 32 段） | `12+3=15` 读“十五”；`1234` 读自然数；`1÷0` 读无法计算；长按清空读“清空”；按键开关持久化；32 PCM / 无 `INTERNET` | 三音色、语速、全键盘、延迟、TalkBack、耳机、飞行模式、release 未测 | 历史记录 |
| 2026-12-02 | 构建产物静态核对（未装机） | debug 8,705,368（三音色 96 段） | 96 个 PCM（`v_`/`vy_`/`vz_` 各 32）；`check_tokens.py` 三套一致；APK 无 `INTERNET`；JVM 69 项通过 | 三音色/语速真机试听、全键盘、延迟、TalkBack、耳机、飞行模式、release 未测 | 本轮设备未连接，仅做构建与静态核对 |
| 2026-12-02 | Android 16 真机 | debug 8,705,368（三音色 96 段） | 语音层 69 项字节比对全过（18 主键 + 括号左右 + 长按清空 + 15/1234/3.14/−7/1÷0/长结果）；`1234` 结果 3,417.5ms 与 token 累计一致、段间空洞最大 67.6ms、峰值 −1.59dBFS；连按 20 次只留 1 段；音色三套重启后分别命中 `vy_`/`vz_`/`v_`；重启后慢 3,354ms / 快 2,550ms（基准 2,839ms）；TalkBack 开启后点键能输入但无 `voice_capture`；飞行模式可用；monkey 300 无崩溃/ANR | 音色、语速、按键/结果开关**热切换不生效**（prefs 已变，运行中的 `VoiceController` 仍用旧值；`MyPreferences` 的 `var = get...` 是构造时快照），需重建 Activity；延迟埋点未加、耳机、release、静音模式未测 | 自动化 `python tools\adb\verify_voice.py`；样片 `dist\cap\verify_1234_std.pcm` |
| 2026-12-02 | Android 16 真机 | debug 8,705,368（三音色 96 段） | `--quick` 71/71 通过（18 主键 + 括号 + 长按清空 + 5 条结果流 + 长结果 + 恢复校验） | — | 修正脚本：基线配置后强制重启，规避设置构造时缓存；结束恢复晓伊+慢 |
| 2026-12-02 | Android 16 真机 | debug 8,657,153（修复设置热切换） | 87/87 全过；语速热切换 慢 4,069 / 标准 3,519 / 快 3,115ms；音色热切换三套逐字节命中；6 项开关（按键/结果/总开关关闭后均无抓包、开启恢复）；持久化、连按打断、恢复原设置均过 | — | `MyPreferences` 五个语音属性改为实时 getter；重建安装；脚本新增 6 项开关测试 |
| 2026-12-02 | Android 16 真机 | debug 8,743,565（修复 `err`/`long` 渲染截断） | `--quick` 71/71 全过；`1÷0` 命中 `v_err` 28,750 B（0.898s）；长结果命中 `eq+long` 48,536 B（`long` 1.015s）；其余按键/结果/恢复设置全过 | — | 根因：`silenceremove stop_periods=1` 在句中第一个停顿处截断；改为首尾各裁一次并保留句中停顿，三套重渲染 |
| 2026-12-02 | Android 16 真机 | debug 8,644,753（15ms 交叉淡化，最终包） | 87/87 全过（18 主键 + 括号 + 长按清空 + 5 条结果流 + 长结果 + 音色/语速/6 项开关/持久化/打断/恢复）；语速慢 3,354 / 标准 2,900 / 快 2,566ms；延迟 20 对 P50 5ms / P95 7ms / max 8ms，200 连击 106 对 P95 9ms / max 11ms；冷启动首键 63ms；静音模式抓包 5,698B；耳机广播命中 `VoiceClip: noisy,stop`；音频焦点请求/释放成对 | 人工听感五项待维护者复听；物理耳机插拔未做 | `PcmMixer` 15ms 线性淡化；`ACTION_AUDIO_BECOMING_NOISY`；焦点播报后释放 |
| 2026-12-02 | Android 16 真机 | release 3,641,556（versionName 1.0 / versionCode 55） | `assembleRelease` 通过；release 签名证书 SHA-256 `9939f83d...409f9732`；96 个 PCM 进包；无 `INTERNET`；装机后可输入并计算，音频焦点 `USAGE_ASSISTANCE_ACCESSIBILITY` 生效 | 人工听感建议复听 | 独立 release keystore，`keystore.properties` 本地不入库；APK `dist\OpenCalc-Voice-1.0-release.apk` |
| 2026-12-02 | Android 16 真机 | debug 9,663,410（新增静音时播报开关） | 默认关闭：正常模式按键 5,698B；`SILENT` / `VIBRATE` 下按键、`1+1` 结果、`1÷0` 错误均无抓包并命中 `VoiceClip: silent,skip`；开启后 `SILENT` 下按键 5,698B、`1+1` 结果 18,578B；quick 回归 71/71 | v1.0 Release APK 尚未包含；未发新 Release | 设置项 `KEY_VOICE_SILENT_MODE_ENABLED`，`VoiceController` 在 TalkBack 分支之后判断 `AudioManager.ringerMode` |
