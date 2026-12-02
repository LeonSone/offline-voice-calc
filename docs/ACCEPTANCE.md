# 验收清单与记录

> 验收不靠"感觉能响"，按下面的表和命令逐项打勾，结果写进第 8 节记录表。

## 1. 功能验收

| # | 项 | 判定 | 结果 |
|---|---|---|---|
| 1 | 数字键播报 | 0–9 各自读对应数字，无遗漏无重复 | ☐ |
| 2 | 运算符播报 | 加/减/乘/除以/点/负/次方/百分比/左括号/右括号 均正确（`点/负/次方` 仅结果读法，无对应按键） | ☐ |
| 3 | 等号播报 | 先"等于"再逐位读结果 | ☐ |
| 4 | 小数 | `3.14` 读"三点一四"，不读成"三百一十四" | ☐ |
| 5 | 负数 | `-7` 读"负七" | ☐ |
| 6 | 科学计数法 | `1.2e10` 读"一点二乘以十的十次方"；`1.2e-10` 读"一点二乘以十的负十次方"（不读 e） | ☐ |
| 7 | 错误态 | 除以 0 / 域错误 读"无法计算" | ☐ |
| 8 | 清空/退格 | 分别读"清空""退格" | ☐ |
| 9 | 连按 | 快速连按 5 个键，只听到最近 1–2 个，不排队重播 | ☐ |
| 10 | 静音模式 | 手机静音/振动模式下仍按设置播报（音频走 `USAGE_ASSISTANCE_ACCESSIBILITY`） | ☐ |
| 11 | 耳机切换 | 插拔耳机不崩溃、不丢声道 | ☐ |
| 12 | TalkBack 让位 | 开启 TalkBack 后自建语音关闭，只剩系统朗读 | ☐ |
| 13 | 飞行模式 | 开飞行模式全功能可用 | ☐ |
| 14 | 权限核对 | `aapt dump permissions` 输出无 `INTERNET` | ☐ |
| 15 | 长结果 | 16 位以上（含 `1.2345E+19`）只读"结果过长"，不逐位读 | ☐ |
| 16 | 设置持久化 | 总开关/按键/结果三个开关关闭后立即生效，重启后保持 | ☐ |

> v1 科学键（sin/cos/tan/ln/log/√/x²/π/e/INV 等）只振动、不播报，不属于失败项；M4.5 再扩展。

## 2. 延迟指标

| 场景 | 阈值 | 实测 |
|---|---|---|
| 冷启动首个按键出声 | ≤150ms | ___ |
| 热态按键出声 | ≤60ms | ___ |
| P95（连续 200 次按键） | ≤80ms | ___ |

测量方式：`VoiceController` 在 `keyFeedback` 入口打 `Log.d("VoiceLatency", "key,$ts")`，在 `ClipSpeaker` 首次 `write()` 前打 `Log.d("VoiceLatency", "out,$ts")`，用 `tools/adb/collect_latency.py` 抓 logcat 算差值。阈值不含系统音频设备缓冲（约 20–40ms）。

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

### 4.1 按键点击完整性（`tools/adb/tap_buttons.py`）

```powershell
python tools\adb\tap_buttons.py --package com.darkempire78.opencalculator.debug
```

流程：`uiautomator dump` 拿每个按钮的 `bounds`，取中心坐标，按"1 2 + 3 = "顺序 `input tap`，同时抓 logcat 的 `VoiceLatency`，断言按键数与 token 数一致。

### 4.2 音频完整性（`tools/adb/analyze_audio.ps1`）

debug 包会把送入 `AudioTrack` 的 PCM 旁路写到 `filesDir/voice_capture/last.pcm`（`BuildConfig.DEBUG` 控制）。每条 utterance 覆盖写入、不追加，单条上限 5 秒（约 160KB）。取回：

```powershell
cmd /c "adb exec-out run-as com.darkempire78.opencalculator.debug cat files/voice_capture/last.pcm > dist\cap\last.pcm"
```

注意：PowerShell 的 `>` 会按文本编码重写，**必须套 `cmd /c`**，否则二进制被破坏。

分析：

```powershell
ffmpeg -f s16le -ar 16000 -ac 1 -i dist\cap\last.pcm -af "silencedetect=n=-45dB:d=0.06" -f null -
ffmpeg -f s16le -ar 16000 -ac 1 -i dist\cap\last.pcm -af astats=metadata=1 -f null -
```

判定：

- 段间空洞 ≤60ms（超过说明拼接有缝）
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

300 次随机事件无 `FATAL EXCEPTION`、无 ANR。

## 6. 人工听感

- [ ] 数字之间不"抢拍"，也不拖沓
- [ ] "等于"与首位数字之间无突兀断裂
- [ ] 连续两位相同数字（如 11）能听出是两个"一"
- [ ] 语速固定，连读不抢拍（三档语速属 M4，v1 不验）

## 7. 体积与合规

| 项 | 目标 | 实测 |
|---|---|---|
| APK 增量（相对上游） | ≤0.5MB | ___ |
| `res/raw` 合计 | ≤450KB | ___ |
| `INTERNET` 权限 | 不存在 | ___ |
| GPL-3.0 声明 | README + LICENSE 保留 | ___ |

## 8. 记录表

| 日期 | 机型 / Android 版本 | 构建号 | 通过项 | 未通过项 | 备注 |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |
