# 语音包规范（Voice Pack）

> 这份文档定义"计算器要读哪些字、每个字长什么样、怎么生成"。改词表前先读它。

## 1. 设计原则

1. **词表封闭**。计算器要读的话只有数字、点、负、运算符、数词单位和几个固定短语，全部枚举得出来，不需要通用 TTS。
2. **整句优先**。凡是固定短语（"等于""乘以十的""无法计算"）整段合成，不拆成单字拼。
3. **结果按中文自然数读**。整数 `15` 读"十五"，`1234` 读"一千二百三十四"；小数位仍逐位读，`3.14` 读"三点一四"。不再把 `15` 读成"一五"。
4. **一段一文件，三音色各一套**。晓晓 `v_`、晓伊 `vy_`、云希 `vz_`，共 96 段；运行时按“音色 + token”取用。
5. **构建期合成，运行时离线**。语音允许用大模型/神经 TTS 在构建期生成；APK 只带 PCM，运行时不联网、不调 TTS 引擎。
6. **三档语速不改资源**。慢/标准/快在播放侧用 `PlaybackParams` 0.85/1.0/1.15 变速，保持音高不变（API 21–22 用 `setPlaybackRate` 兜底）。

## 2. Token 表（32 个 token × 3 音色）

| token | 文本 | 文件名 | 实测时长 | 说明 |
|---|---|---|---|---|
| d0 | 零 | `v_d0.pcm` | 0.322s | 数字 |
| d1 | 一 | `v_d1.pcm` | 0.282s | |
| d2 | 二 | `v_d2.pcm` | 0.328s | |
| d3 | 三 | `v_d3.pcm` | 0.367s | |
| d4 | 四 | `v_d4.pcm` | 0.381s | |
| d5 | 五 | `v_d5.pcm` | 0.315s | |
| d6 | 六 | `v_d6.pcm` | 0.314s | |
| d7 | 七 | `v_d7.pcm` | 0.361s | |
| d8 | 八 | `v_d8.pcm` | 0.320s | |
| d9 | 九 | `v_d9.pcm` | 0.311s | |
| dot | 点 | `v_dot.pcm` | 0.330s | 小数点 |
| neg | 负 | `v_neg.pcm` | 0.348s | 负号 |
| ten | 十 | `v_ten.pcm` | 0.406s | 十位 / 指数 |
| bai | 百 | `v_bai.pcm` | 0.328s | 数词单位 |
| qian | 千 | `v_qian.pcm` | 0.344s | 数词单位 |
| wan | 万 | `v_wan.pcm` | 0.326s | 数词单位 |
| yi | 亿 | `v_yi.pcm` | 0.307s | 数词单位 |
| wanyi | 万亿 | `v_wanyi.pcm` | 0.505s | 15 位整数的最高单位 |
| pow10 | 乘以十的 | `v_pow10.pcm` | 0.919s | 整句，科学计数法用 |
| pow | 次方 | `v_pow.pcm` | 0.559s | |
| add | 加 | `v_add.pcm` | 0.314s | |
| sub | 减 | `v_sub.pcm` | 0.359s | |
| mul | 乘 | `v_mul.pcm` | 0.336s | |
| div | 除以 | `v_div.pcm` | 0.565s | |
| percent | 百分比 | `v_percent.pcm` | 0.766s | `%` 键 |
| lparen | 左括号 | `v_lparen.pcm` | 0.755s | |
| rparen | 右括号 | `v_rparen.pcm` | 0.734s | |
| eq | 等于 | `v_eq.pcm` | 0.502s | 结果前缀 |
| clr | 清空 | `v_clr.pcm` | 0.588s | |
| del | 退格 | `v_del.pcm` | 0.590s | |
| err | 无法计算 | `v_err.pcm` | 0.898s | 兜底 |
| long | 结果过长 | `v_long.pcm` | 1.015s | 超过 15 位时只读这一句 |

> 表内文件名与时长是晓晓 base（`v_`，2026-12-02 `rate=-10%` 实测）。晓伊把前缀换成 `vy_`，云希换成 `vz_`，token 名不变；`tokens.tsv` 只记录 base 时长。

## 3. 数词组合规则

`NumberSpeech` 负责把 `formattedResult` 转成 token 序列。整数最多 15 位，按四位一组从右往左读；每组内部用 `d0–d9 + qian/bai/ten`，组间补 `wan/yi/wanyi`。

| 输入 | 读法 | token |
|---|---|---|
| `15` | 十五 | `ten d5` |
| `20` | 二十 | `d2 ten` |
| `101` | 一百零一 | `d1 bai d0 d1` |
| `1010` | 一千零一十 | `d1 qian d0 d1 ten` |
| `10000` | 一万 | `d1 wan` |
| `10001` | 一万零一 | `d1 wan d0 d1` |
| `10010` | 一万零一十 | `d1 wan d0 d1 ten` |
| `100000` | 十万 | `ten wan` |
| `100000001` | 一亿零一 | `d1 yi d0 d1` |
| `100001000` | 一亿零一千 | `d1 yi d0 d1 qian` |
| `1000000000000` | 一万亿 | `d1 wanyi` |
| `1234` | 一千二百三十四 | `d1 qian d2 bai d3 ten d4` |

规则细节：

- 最高组 `10` 读"十"；低位组 `10` 读"一十"（如 `10010` → 一万零一十）。
- 中间整组为 0 时补一个"零"；低位组小于 1000 时也补"零"（如 `10001`、`100001000`）。
- 小数位逐位读，`3.14` → 三点一四。
- 整数位 >15 位直接读 `long`。
- 科学计数法：尾数按自然数读；指数也按自然数读；正指数 ≥15 直接 `long`，负指数仍读。

## 4. 音频参数（硬性）

| 项 | 值 |
|---|---|
| 采样率 | 16000 Hz |
| 声道 | 单声道 |
| 位深 | 16-bit signed little-endian |
| 响度 | -16 LUFS（各段一致） |
| 峰值 | ≤ -1.5 dBFS，禁止削波；实测 `demo_full` 峰值 -1.6 dBFS |
| 段首段尾 | 各留 20ms 静音 |
| 单段长度 | 多数 0.30–0.60s；`pow10` 0.919s、`err` 0.898s、`long` 1.015s，上限 1.1s |
| 晓晓 `v_` | 32 段，**483,030 bytes / 15.10s** |
| 晓伊 `vy_` | 32 段，**409,326 bytes / 12.79s** |
| 云希 `vz_` | 32 段，**496,536 bytes / 15.52s** |
| 三套合计 | **1,388,892 bytes**（APK 内压缩后约 1.16MiB） |
| `res/raw` 预算 | ≤1.5MB |

体积算式：晓晓 15.10s × 32KB/s ≈ 483KB，实际落盘 483,030 bytes；三套按各自时长相加 1,388,892 bytes。

除裁静音、统一响度、重采样外，不做降噪或变调，避免各段音色漂移。当前晓晓比旧 SAPI 版慢约 40%，比上一版 -20% 快约 15%，段间自然空洞约 50–80ms。

运行期由 `PcmMixer` 在相邻片段间做 **15ms 线性交叉淡化**；每段头尾各 20ms 静音，重叠后接缝处约剩 5ms 静音，避免“咔哒”而不拖沓。

## 5. 命名规则

Android `res/raw` 的资源名只允许小写字母、数字、下划线，且不能以数字开头。所以：

- 统一前缀按音色分：晓晓 `v_`、晓伊 `vy_`、云希 `vz_`
- token 与文件名一一对应，映射表写在 `tools/voice/tokens.tsv`
- `tokens.tsv` 的 `file` 列只写晓晓 `v_*`；另两套由 `render.ps1 -Variant` 自动加前缀
- 不允许直接放 `0.pcm`、`加.pcm` 这类名字

`tokens.tsv` 格式（Tab 分隔，32 行；下表为示例节选，实际值以文件为准）：

```tsv
token	text	file	duration_ms
d0	零	v_d0	441
d1	一	v_d1	397
dot	点	v_dot	449
ten	十	v_ten	534
bai	百	v_bai	453
qian	千	v_qian	469
wan	万	v_wan	447
yi	亿	v_yi	415
wanyi	万亿	v_wanyi	652
pow10	乘以十的	v_pow10	864
percent	百分比	v_percent	584
lparen	左括号	v_lparen	315
rparen	右括号	v_rparen	293
eq	等于	v_eq	646
long	结果过长	v_long	310
```

## 6. 生成流程

### 6.1 真人录制（可选源）

1. 同一人、同一房间、同一麦距（建议 20cm）、同一语速。
2. 数字用"报数"的语调，短促、不拖尾。
3. 每条录 2–3 遍，挑最干净的一条。
4. 原始文件放 `tools/voice/raw/`，48kHz 或 44.1kHz 均可，脚本会重采样。

### 6.2 Edge 神经语音（2026-12-02 实际采用）

构建期用 Edge 神经语音合成，不进入 App 运行时：

```powershell
python tools\voice\synth_edge.py --voice zh-CN-XiaoxiaoNeural --rate '-10%' --out-dir tools\voice\build\edge --force
python tools\voice\synth_edge.py --voice zh-CN-XiaoyiNeural --rate '-10%' --out-dir tools\voice\build\edge_yi --force
python tools\voice\synth_edge.py --voice zh-CN-YunxiNeural --rate '-10%' --out-dir tools\voice\build\edge_yun --force
```

- 默认声线：`zh-CN-XiaoxiaoNeural`（晓晓，温柔女声）；备选 `zh-CN-XiaoyiNeural`（晓伊，清亮女声）、`zh-CN-YunxiNeural`（云希，青年男声）。
- 默认参数：`rate=-10%`、`pitch=-2Hz`；比旧 SAPI 慢约 40%，比上一版 -20% 快约 15%。
- 三套分别输出 `build/edge/v_*.mp3`、`build/edge_yi/v_*.mp3`、`build/edge_yun/v_*.mp3`；脚本自动重试 3 次，当前 3×32/32 成功。
- 运行时仍然只读 `res/raw` 里的 PCM；APK 不新增 `INTERNET` 权限，不调系统 TTS。

旧 SAPI 路径保留为离线兜底：

```powershell
# 必须用 Windows PowerShell 5.1，pwsh 7 默认没有 System.Speech
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\synth_sapi.ps1
```

SAPI 脚本要求：`Add-Type -AssemblyName System.Speech`；筛 `Culture -like 'zh-*'`；找不到中文声库就停，不联网下载；输出到 `tools/voice/build/sapi/`。

> 历史：第一版用 `Microsoft Huihui Desktop`，听感机械、语速偏快；2026-12-02 已全部替换为 Xiaoxiao 神经语音，旧 WAV 仍在 `build/sapi/`，已 gitignore。

### 6.3 渲染（`render.ps1`）

默认读 `tools/voice/build/edge/`，也支持 `-InDir` 指定 SAPI、真人目录或其他音色目录；输入可以是 `.mp3` 或 `.wav`。对每段执行：

```powershell
ffmpeg -y -i "$src" `
  -af "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB:stop_periods=1:stop_duration=0.02:stop_threshold=-45dB,loudnorm=I=-16:TP=-1.5:LRA=11,adelay=20|20,apad=pad_dur=0.02" `
  -ar 16000 -ac 1 -sample_fmt s16 -f s16le "$dst.pcm"
```

三套渲染命令：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1 -InDir tools\voice\build\edge_yi -Variant vy_
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1 -InDir tools\voice\build\edge_yun -Variant vz_
```

要点：

- 先裁首尾静音，再统一响度，顺序不能反（否则响度归一化会被长静音带偏）。
- 输出裸 PCM（`.pcm`），不带 WAV 头，App 端直接按 `ShortArray` 读。
- 每段补 20ms 头尾静音。
- 只有 base 渲染完按 `字节数 / 32` 回写 `tokens.tsv` 的 `duration_ms`；`-Variant vy_` / `vz_` 只渲染不写 tokens。
- `tokens.tsv` 与 `render.ps1` 均用 UTF-8 BOM 保存，避免 Windows PowerShell 5.1 按 ANSI 读中文。

### 6.4 试听

`demo_full.wav` 拼的是：

```
等于 十五
```

当前实测 **1.403s / 44,940 bytes**；`silencedetect` 两个段间空洞约 50–80ms，峰值 -1.6 dBFS。人耳过一遍；拼接缝有明显"咯噔"就回到 6.1/6.2 重做那一段。

### 6.5 进包与预加载

- 文件落到 `app/src/main/res/raw/`：`v_*`、`vy_*`、`vz_*` 各 32 段。
- `VoicePack` 在 `Application.onCreate` 按当前音色预加载成 `Map<String, ShortArray>`，单套约 **430KB**；切换音色时设置页立即预加载并缓存，常驻内存可接受。
- `VoicePack` 必须用三组 `R.raw.v_*` / `vy_*` / `vz_*` 常量表引用，禁止 `getIdentifier`；否则 release 的 `shrinkResources` 会裁掉 PCM。
- 预加载失败（资源缺失）时降级为静默，并在 logcat 打 `VoicePack missing token: xxx`。

## 7. 新增一个读音（四处同步 + 自动检查）

1. `tools/voice/tokens.tsv` 加一行。
2. `tools/voice/render.ps1` 的 `$expectedFiles` 里加文件名。
3. `speech/VoicePack.kt` 三组 token 列表里各加同名 `R.raw` key。
4. 跑 `synth_edge.py` 生成三套 MP3，再跑 `render.ps1`（base / `-Variant vy_` / `-Variant vz_`）生成三套 `res/raw`。

改完跑：

```powershell
python tools\voice\check_tokens.py
```

它比对五路：`tokens.tsv`、`render.ps1` 清单、`VoicePack.kt` 的 `v_`/`vy_`/`vz_` 三组 key、`res/raw` 三套实际文件。漏任何一套直接非零退出，避免运行时静默少读一个字。

## 8. 替换为真人录音

1. 把新录音放进 `tools/voice/raw/`，文件名与 token 对应。
2. 跑 `render.ps1 -InDir tools\voice\raw` 覆盖晓晓 base；另两套用同一目录配合 `-Variant vy_` / `-Variant vz_` 分别覆盖（或按音色准备不同录音目录）。
3. 跑第 6.4 的试听，再跑 `docs/ACCEPTANCE.md` 的音频完整性项。
4. 只改音频、不改代码，因此不需要动 git 里的 Kotlin 文件。

## 9. 版权

- 自己录：版权清晰，可商用。
- Edge 神经语音：构建期在线生成；对外分发前核对 Microsoft 语音输出条款，商用建议换真人或逐案确认。
- Windows SAPI 声库：仅作本地兜底；对外分发前核对声库许可。
- 开源模型：逐模型核对许可证，不少中文 VITS 权重是 CC-BY-NC，不能商用。
- 任何来源都必须保留生成脚本与来源说明，放在 `tools/voice/SOURCE.md`；仓库只存合成结果，不存声库或模型权重。

## 10. 附录：M4.5 科学键扩展（v1 不启用）

如果后续要把科学键也读出来，另加 19 段，单独预算与验收（`res/raw` ≤750KB）：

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
