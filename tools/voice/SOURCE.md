# 语音包来源

- 声音来源：Edge 神经语音，三音色：
  - `zh-CN-XiaoxiaoNeural`（晓晓，温柔女声，默认）
  - `zh-CN-XiaoyiNeural`（晓伊，清亮女声）
  - `zh-CN-YunxiNeural`（云希，青年男声）
- 生成方式：构建期运行 `tools/voice/synth_edge.py`，逐条合成 `tools/voice/build/edge*/v_*.mp3`；`render.ps1` 调 ffmpeg 只裁首尾静音（保留句中停顿）、响度归一、补 20ms 头尾，输出 16kHz / 16-bit / mono PCM，分别落到 `res/raw/v_*`、`vy_*`、`vz_*`。
- 生成参数：`rate=-10%`、`pitch=-2Hz`；2026-12-02 三套各 32/32 段：
  - 晓晓 `v_`：15.10s / 483,030 bytes
  - 晓伊 `vy_`：12.79s / 409,326 bytes
  - 云希 `vz_`：15.52s / 496,536 bytes
  - 合计 1,388,892 bytes
- 原始文本：`tokens.tsv`；base 时长以该文件为准，另两套只换资源前缀。
- 中间文件：`tools/voice/build/edge/`、`build/edge_yi/`、`build/edge_yun/`，已 gitignore，不随仓库分发。
- 再生成：

```powershell
python tools\voice\synth_edge.py --voice zh-CN-XiaoxiaoNeural --rate '-10%' --out-dir tools\voice\build\edge --force
python tools\voice\synth_edge.py --voice zh-CN-XiaoyiNeural --rate '-10%' --out-dir tools\voice\build\edge_yi --force
python tools\voice\synth_edge.py --voice zh-CN-YunxiNeural --rate '-10%' --out-dir tools\voice\build\edge_yun --force
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1 -InDir tools\voice\build\edge_yi -Variant vy_
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1 -InDir tools\voice\build\edge_yun -Variant vz_
python tools\voice\check_tokens.py
```

## 运行时边界

App 运行时不调用任何 TTS 引擎、不发起网络请求；APK 只打包 `res/raw/{v_,vy_,vz_}*.pcm`，并保持无 `INTERNET` 权限。Edge/SAPI 只用于构建期生产语音资源。

语速三档在播放侧完成，不改变这批资源：慢 0.85× / 标准 1.0× / 快 1.15×，API 23+ 用 `AudioTrack.setPlaybackParams` 保持音高，API 21–22 用 `setPlaybackRate` 兜底。

## 再分发提示

这批 PCM 是 Edge 神经语音的合成输出，不是从任何商业语音库提取的发音人模型。若后续公开上架或再分发，建议先复核 Microsoft 语音输出内容的使用条款；仓库内只保留合成结果与生成脚本，不包含声库文件、模型权重或提取工具。

旧版 SAPI Huihui 的中间 WAV 仍在 `tools/voice/build/sapi/`，仅作离线兜底与历史对照，已 gitignore。
