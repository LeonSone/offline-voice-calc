# 语音包规范（Voice Pack）

> 这份文档定义"计算器要读哪些字、每个字长什么样、怎么生成"。改词表前先读它。

## 1. 设计原则

1. **词表封闭**。计算器要读的话只有数字、点、负、运算符和几个固定短语，全部枚举得出来，不需要通用 TTS。
2. **整句优先**。凡是固定短语（"等于""乘以十的""无法计算"）整段录，不拆成单字拼，听感自然得多。
3. **逐位读结果**。`1234` 读"一二三四"而不是"一千二百三十四"，规避变调，也避免长数字读法失控。
4. **一段一文件**。每段独立 PCM，运行时按 token 取用，便于替换和增量更新。

## 2. Token 表（27 段必备）

| token | 文本 | 文件名 | 时长参考 | 说明 |
|---|---|---|---|---|
| d0 | 零 | `v_d0.pcm` | 0.35s | 报数语调，不拖长 |
| d1 | 一 | `v_d1.pcm` | 0.30s | |
| d2 | 二 | `v_d2.pcm` | 0.30s | |
| d3 | 三 | `v_d3.pcm` | 0.32s | |
| d4 | 四 | `v_d4.pcm` | 0.32s | |
| d5 | 五 | `v_d5.pcm` | 0.32s | |
| d6 | 六 | `v_d6.pcm` | 0.32s | |
| d7 | 七 | `v_d7.pcm` | 0.30s | |
| d8 | 八 | `v_d8.pcm` | 0.32s | |
| d9 | 九 | `v_d9.pcm` | 0.32s | |
| dot | 点 | `v_dot.pcm` | 0.28s | 小数点 |
| neg | 负 | `v_neg.pcm` | 0.30s | 负号 |
| ten | 十 | `v_ten.pcm` | 0.30s | 指数基数：10→十；11–19→十+个位；20–99→十位+十(+个位) |
| pow10 | 乘以十的 | `v_pow10.pcm` | 0.75s | 整句，科学计数法用 |
| pow | 次方 | `v_pow.pcm` | 0.45s | |
| add | 加 | `v_add.pcm` | 0.30s | |
| sub | 减 | `v_sub.pcm` | 0.30s | |
| mul | 乘 | `v_mul.pcm` | 0.30s | |
| div | 除以 | `v_div.pcm` | 0.42s | |
| percent | 百分比 | `v_percent.pcm` | 0.45s | `%` 键 |
| lparen | 左括号 | `v_lparen.pcm` | 0.50s | |
| rparen | 右括号 | `v_rparen.pcm` | 0.50s | |
| eq | 等于 | `v_eq.pcm` | 0.45s | 结果前缀 |
| clr | 清空 | `v_clr.pcm` | 0.45s | |
| del | 退格 | `v_del.pcm` | 0.45s | |
| err | 无法计算 | `v_err.pcm` | 0.80s | 兜底 |
| long | 结果过长 | `v_long.pcm` | 0.55s | 超过 15 位时只读这一句 |

## 3. 可选 Token（数词读法才需要）

| token | 文本 | 文件名 |
|---|---|---|
| hundred | 百 | `v_hundred.pcm` |
| thousand | 千 | `v_thousand.pcm` |
| wan | 万 | `v_wan.pcm` |
| yi | 亿 | `v_yi.pcm` |

`ten` 已从可选提升为 v1 必备（科学计数法指数要用）；其余四个第一版不启用，保留位。

## 4. 音频参数（硬性）

| 项 | 值 |
|---|---|
| 采样率 | 16000 Hz |
| 声道 | 单声道 |
| 位深 | 16-bit signed little-endian |
| 响度 | -16 LUFS（各段一致） |
| 峰值 | ≤ -1.5 dBFS，禁止削波 |
| 段首段尾 | 各留 30ms 静音 |
| 单段长度 | ≤0.6s；`pow10` 可到 0.8s、`v_err` 可到 0.9s |
| 总大小 | 约 390–395KB（27 段，含首尾静音） |
| `res/raw` 预算 | ≤450KB |

体积算式：语音总时长约 **10.72s**，加 27 × 60ms 首尾静音 = **1.62s**，合计 **12.34s**；16kHz / 16-bit / 单声道 = 32KB/s，12.34 × 32KB ≈ **395KB**（≈386KiB）。

除裁静音、统一响度、重采样外，不要做任何降噪或变调处理，避免各段音色漂移。

## 5. 命名规则

Android `res/raw` 的资源名只允许小写字母、数字、下划线，且不能以数字开头。所以：

- 统一 `v_` 前缀
- token 与文件名一一对应，映射表写在 `tools/voice/tokens.tsv`
- 不允许直接放 `0.pcm`、`加.pcm` 这类名字

`tokens.tsv` 格式（Tab 分隔，27 行）：

```tsv
token	text	file	duration_ms
d0	零	v_d0	350
d1	一	v_d1	300
dot	点	v_dot	280
ten	十	v_ten	300
pow10	乘以十的	v_pow10	750
percent	百分比	v_percent	450
lparen	左括号	v_lparen	500
rparen	右括号	v_rparen	500
long	结果过长	v_long	550
```

## 6. 生成流程

### 6.1 真人录制（可选源）

1. 同一人、同一房间、同一麦距（建议 20cm）、同一语速。
2. 数字用"报数"的语调，短促、不拖尾。
3. 每条录 2–3 遍，挑最干净的一条。
4. 原始文件放 `tools/voice/raw/`，48kHz 或 44.1kHz 均可，脚本会重采样。

### 6.2 SAPI 占位音（v1 默认，脚本待创建 `synth_sapi.ps1`）

用 Windows 自带 SAPI 离线合成，不接任何在线服务：

```powershell
# 必须用 Windows PowerShell 5.1，pwsh 7 默认没有 System.Speech
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\synth_sapi.ps1
```

脚本要求：

1. `Add-Type -AssemblyName System.Speech`；
2. `Get-InstalledVoices()` 里筛 `Culture -like 'zh-*'`，优先 `Microsoft Huihui Desktop`；
3. `SetOutputToWaveFile(path, SpeechAudioFormatInfo(16000, Sixteen, Mono))`，每 token 一个 `raw/v_*.wav`；
4. 找不到中文声库就立即停止，打印 `NO_ZH_VOICE`，回退 6.1 真人录制；**不许联网下载声库**；
5. 生成后把声库名写进 `tools/voice/SOURCE.md`。

### 6.3 渲染（`render.ps1`，待创建）

对 `raw/*.wav` 逐条执行，输出到 `app/src/main/res/raw/`：

```powershell
ffmpeg -y -i "$src" `
  -af "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03, `
      areverse, silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03, areverse, `
      loudnorm=I=-16:TP=-1.5:LRA=11" `
  -ar 16000 -ac 1 -f s16le "$dst.pcm"
```

要点：

- 先裁首尾静音，再统一响度，顺序不能反（否则响度归一化会被长静音带偏）。
- 输出裸 PCM（`.pcm`），不带 WAV 头，App 端直接按 `ShortArray` 读。
- 每段补 30ms 头尾静音（`apad`/`adelay` 或脚本里补零）。
- 渲染完生成长度表，回写 `tokens.tsv` 的 `duration_ms`。

### 6.4 试听

把 `d0…d9 + eq + dot` 按典型结果拼一条 `demo_full.wav`：

```
等于 一 二 三 四 点 五
```

用 `ffmpeg -f s16le -ar 16000 -ac 1 -i ...` 反向封装成 wav，人耳过一遍。**拼接缝有明显"咯噔"就不许进包**，回到 6.1 重录那一段。

### 6.5 进包与预加载

- 文件落到 `app/src/main/res/raw/`。
- `VoicePack` 在 `Application.onCreate` 里预加载成 `Map<String, ShortArray>`，约 390–395KB，常驻内存可接受。
- `VoicePack` 必须用 `R.raw.v_*` 常量表引用，禁止 `getIdentifier`；否则 release 的 `shrinkResources` 会裁掉 PCM。
- 预加载失败（资源缺失）时降级为静默，并在 logcat 打 `VoicePack missing token: xxx`。

## 7. 新增一个读音（三处同步 + 自动检查）

1. `tools/voice/tokens.tsv` 加一行。
2. `tools/voice/render.ps1` 的清单里加文件名。
3. `speech/VoicePack.kt` 的 token 列表里加同名 `R.raw` key。

改完跑：

```powershell
python tools\voice\check_tokens.py
```

它比对四处：`tokens.tsv`、`render.ps1` 清单、`VoicePack.kt` 的 key、`res/raw/` 实际文件。漏任何一处直接非零退出，避免运行时静默少读一个字。

## 8. 替换为真人录音

1. 把新录音放进 `tools/voice/raw/`，文件名与 token 对应。
2. 跑 `render.ps1`，覆盖 `res/raw/` 下同名文件。
3. 跑第 6.4 的试听，再跑 `docs/ACCEPTANCE.md` 的音频完整性项。
4. 只改音频、不改代码，因此不需要动 git 里的 Kotlin 文件。

## 9. 版权

- 自己录：版权清晰，可商用。
- Windows SAPI 声库：仅作本地占位；对外分发前核对声库许可，商用建议换真人。
- 用开源模型生成：逐模型核对许可证，不少中文 VITS 权重是 CC-BY-NC，不能商用。
- 任何来源都必须保留生成脚本与来源说明，放在 `tools/voice/SOURCE.md`。

## 10. 附录：M4.5 科学键扩展（v1 不启用）

如果后续要把科学键也读出来，另加 19 段，单独预算与验收（`res/raw` ≤650KB）：

| token | 文本 | token | 文本 |
|---|---|---|---|
| sin | 正弦 | cos | 余弦 |
| tan | 正切 | asin | 反正弦 |
| acos | 反余弦 | atan | 反正切 |
| ln | 自然对数 | log | 常用对数 |
| log2 | 以二为底的对数 | sqrt | 根号 |
| square | 平方 | factorial | 阶乘 |
| pi | 派 | e | 自然常数 |
| exp | 自然指数 | inv | 倒数 |
| deg | 角度 | rad | 弧度 |
| sci | 科学模式 | | |
