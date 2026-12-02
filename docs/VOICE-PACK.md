# 语音包规范（Voice Pack）

> 这份文档定义"计算器要读哪些字、每个字长什么样、怎么生成"。改词表前先读它。

## 1. 设计原则

1. **词表封闭**。计算器要读的话只有数字、点、负、运算符和几个固定短语，全部枚举得出来，不需要通用 TTS。
2. **整句优先**。凡是固定短语（"等于""乘以十的""无法计算"）整段录，不拆成单字拼，听感自然得多。
3. **逐位读结果**。`1234` 读"一二三四"而不是"一千二百三十四"，规避变调，也避免长数字读法失控。
4. **一段一文件**。每段独立 PCM，运行时按 token 取用，便于替换和增量更新。

## 2. Token 表（22 段必备）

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
| pow10 | 乘以十的 | `v_pow10.pcm` | 0.75s | 整句，科学计数法用 |
| pow | 次方 | `v_pow.pcm` | 0.45s | |
| add | 加 | `v_add.pcm` | 0.30s | |
| sub | 减 | `v_sub.pcm` | 0.30s | |
| mul | 乘 | `v_mul.pcm` | 0.30s | |
| div | 除以 | `v_div.pcm` | 0.42s | |
| eq | 等于 | `v_eq.pcm` | 0.45s | 结果前缀 |
| clr | 清空 | `v_clr.pcm` | 0.45s | |
| del | 退格 | `v_del.pcm` | 0.45s | |
| err | 无法计算 | `v_err.pcm` | 0.80s | 兜底 |

## 3. 可选 Token（数词读法才需要）

| token | 文本 | 文件名 |
|---|---|---|
| ten | 十 | `v_ten.pcm` |
| hundred | 百 | `v_hundred.pcm` |
| thousand | 千 | `v_thousand.pcm` |
| wan | 万 | `v_wan.pcm` |
| yi | 亿 | `v_yi.pcm` |

第一版不启用，保留位。

## 4. 音频参数（硬性）

| 项 | 值 |
|---|---|
| 采样率 | 16000 Hz |
| 声道 | 单声道 |
| 位深 | 16-bit signed little-endian |
| 响度 | -16 LUFS（各段一致） |
| 峰值 | ≤ -1.5 dBFS，禁止削波 |
| 段首段尾 | 各留 30ms 静音 |
| 单段长度 | ≤0.6s（`v_err` 可到 0.9s） |
| 总大小 | 约 390KB |

十六进制之外不要做任何降噪或变调处理，避免各段音色漂移。

## 5. 命名规则

Android `res/raw` 的资源名只允许小写字母、数字、下划线，且不能以数字开头。所以：

- 统一 `v_` 前缀
- token 与文件名一一对应，映射表写在 `tools/voice/tokens.tsv`
- 不允许直接放 `0.pcm`、`加.pcm` 这类名字

`tokens.tsv` 格式（Tab 分隔）：

```tsv
token	text	file	duration_ms
d0	零	v_d0	350
d1	一	v_d1	300
dot	点	v_dot	280
pow10	乘以十的	v_pow10	750
err	无法计算	v_err	800
```

## 6. 生成流程

### 6.1 录制（真人）

1. 同一人、同一房间、同一麦距（建议 20cm）、同一语速。
2. 数字用"报数"的语调，短促、不拖尾。
3. 每条录 2–3 遍，挑最干净的一条。
4. 原始文件放 `tools/voice/raw/`，48kHz 或 44.1kHz 均可，脚本会重采样。

### 6.2 渲染（`render.ps1`）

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
- 渲染完生成长度表，回写 `tokens.tsv` 的 `duration_ms`。

### 6.3 试听

把 `d0…d9 + eq + dot` 按典型结果拼一条 `demo_full.wav`：

```
等于 一 二 三 四 点 五
```

用 `ffmpeg -f s16le -ar 16000 -ac 1 -i ...` 反向封装成 wav，人耳过一遍。**拼接缝有明显"咯噔"就不许进包**，回到 6.1 重录那一段。

### 6.4 进包与预加载

- 文件落到 `app/src/main/res/raw/`。
- `VoicePack` 在 `Application.onCreate` 里预加载成 `Map<String, ShortArray>`，约 390KB，常驻内存可接受。
- 预加载失败（资源缺失）时降级为静默，并在 logcat 打 `VoicePack missing token: xxx`。

## 7. 新增一个读音（三处同步）

1. `tools/voice/tokens.tsv` 加一行。
2. `tools/voice/render.ps1` 的清单里加文件名。
3. `speech/VoicePack.kt` 的 token 列表里加同名 key。

漏任何一处，运行时该 token 会被 `?: continue` 静默跳过，表现为"少读一个字"，很难查。

## 8. 替换为真人录音

1. 把新录音放进 `tools/voice/raw/`，文件名与 token 对应。
2. 跑 `render.ps1`，覆盖 `res/raw/` 下同名文件。
3. 跑第 6.3 的试听，再跑 `docs/ACCEPTANCE.md` 的音频完整性项。
4. 只改音频、不改代码，因此不需要动 git 里的 Kotlin 文件。

## 9. 版权

- 自己录：版权清晰，可商用。
- 用开源模型生成：逐模型核对许可证，不少中文 VITS 权重是 CC-BY-NC，不能商用。
- 任何来源都必须保留生成脚本与来源说明，放在 `tools/voice/SOURCE.md`。
