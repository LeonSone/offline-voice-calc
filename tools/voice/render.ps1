# 把 SAPI / Edge 的 WAV 或 MP3 裁静音、统一响度、补 20ms 首尾静音，输出 16k/16-bit/mono PCM。
# 用法：powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\render.ps1
param(
    [string]$Ffmpeg = "D:\ffmpeg\bin\ffmpeg.exe",
    [string]$RawDir = "",
    [string]$InDir = "",
    [string]$Variant = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $RawDir) { $RawDir = Join-Path $root "app\src\main\res\raw" }
$edgeDir = Join-Path $PSScriptRoot "build\edge"
$sapiDir = Join-Path $PSScriptRoot "build\sapi"
$tokensPath = Join-Path $PSScriptRoot "tokens.tsv"

if (-not $InDir) {
    if (Test-Path -LiteralPath $edgeDir) { $InDir = $edgeDir }
    elseif (Test-Path -LiteralPath $sapiDir) { $InDir = $sapiDir }
    else { throw "先跑 synth_edge.py 或 synth_sapi.ps1 生成语音源" }
}
if (-not (Test-Path -LiteralPath $Ffmpeg)) { throw "ffmpeg 不存在：$Ffmpeg" }
if (-not (Test-Path -LiteralPath $InDir)) { throw "语音源目录不存在：$InDir" }
New-Item -ItemType Directory -Force -Path $RawDir | Out-Null

# 32 段固定清单；check_tokens.py 会把这里当 render 侧的依据。
$expectedFiles = @(
    "v_d0", "v_d1", "v_d2", "v_d3", "v_d4", "v_d5", "v_d6", "v_d7", "v_d8", "v_d9",
    "v_dot", "v_neg", "v_ten", "v_bai", "v_qian", "v_wan", "v_yi", "v_wanyi",
    "v_pow10", "v_pow",
    "v_add", "v_sub", "v_mul", "v_div",
    "v_percent", "v_lparen", "v_rparen",
    "v_eq", "v_clr", "v_del", "v_err", "v_long"
)

$rows = Import-Csv -LiteralPath $tokensPath -Delimiter "`t"
$rowFiles = @($rows | ForEach-Object { $_.file })
if (-not $Variant -and (Compare-Object -ReferenceObject $expectedFiles -DifferenceObject $rowFiles)) {
    throw "tokens.tsv 与 render.ps1 的 32 段清单不一致"
}
if ($Variant -and $Variant -notmatch '^[a-z]{2}_$') {
    throw "Variant 只接受形如 vy_ / vz_ 的两字母前缀"
}
$updated = foreach ($row in $rows) {
    $inFile = $null
    foreach ($ext in @(".mp3", ".wav")) {
        $candidate = Join-Path $InDir ("{0}{1}" -f $row.file, $ext)
        if (Test-Path -LiteralPath $candidate) { $inFile = $candidate; break }
    }
    if (-not $inFile) { throw "缺少语音源：$($row.file)（$InDir）" }
    $outName = if ($Variant) { "$Variant$($row.token)" } else { $row.file }
    $outPcm = Join-Path $RawDir ("{0}.pcm" -f $outName)

    # 只裁首尾静音，保留句中停顿；补 20ms 头 + 20ms 尾；响度 -16 LUFS，峰值 -1.5 dBFS。
    # 不能用 stop_periods=1：它会把第一个句中停顿当成流结尾，整段后半句被丢掉。
    $trim = "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5:LRA=11,adelay=20|20,apad=pad_dur=0.02"
    & $Ffmpeg -hide_banner -loglevel error -y -i $inFile `
        -af $trim `
        -ar 16000 -ac 1 -sample_fmt s16 -f s16le $outPcm | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "ffmpeg 渲染失败：$($row.file)" }

    $bytes = (Get-Item -LiteralPath $outPcm).Length
    $ms = [int][Math]::Round($bytes / 32.0)
    [PSCustomObject]@{
        token = $row.token
        text = $row.text
        file = $row.file
        duration_ms = $ms
    }
}

$tsv = "token`ttext`tfile`tduration_ms`r`n"
$tsv += ($updated | ForEach-Object { "{0}`t{1}`t{2}`t{3}" -f $_.token, $_.text, $_.file, $_.duration_ms }) -join "`r`n"
if (-not $Variant) {
    [IO.File]::WriteAllText($tokensPath, $tsv + "`r`n", (New-Object Text.UTF8Encoding($true)))
}

$totalMs = ($updated | Measure-Object -Property duration_ms -Sum).Sum
Write-Host ("完成：{0} 段，合计 {1:N2}s，约 {2:N0}KB" -f $updated.Count, ($totalMs / 1000.0), (($totalMs * 32) / 1000.0))

# 生成试听样片：等于 + 十五（仅默认音色）
if (-not $Variant) {
$demo = Join-Path $PSScriptRoot "demo_full.wav"
$demoTokens = @("eq", "ten", "d5")
$pcmBytes = New-Object System.Collections.Generic.List[byte]
foreach ($t in $demoTokens) {
    $f = Join-Path $RawDir ("v_{0}.pcm" -f $t)
    if (Test-Path -LiteralPath $f) {
        $pcmBytes.AddRange([IO.File]::ReadAllBytes($f))
    }
}
$sampleRate = 16000
$channels = 1
$bits = 16
$byteRate = $sampleRate * $channels * ($bits / 8)
$dataSize = $pcmBytes.Count
$header = New-Object byte[] 44
[Array]::Copy([Text.Encoding]::ASCII.GetBytes("RIFF"), 0, $header, 0, 4)
[BitConverter]::GetBytes([int](36 + $dataSize)).CopyTo($header, 4)
[Array]::Copy([Text.Encoding]::ASCII.GetBytes("WAVE"), 0, $header, 8, 4)
[Array]::Copy([Text.Encoding]::ASCII.GetBytes("fmt "), 0, $header, 12, 4)
[BitConverter]::GetBytes([int]16).CopyTo($header, 16)
[BitConverter]::GetBytes([int16]1).CopyTo($header, 20)
[BitConverter]::GetBytes([int16]$channels).CopyTo($header, 22)
[BitConverter]::GetBytes([int]$sampleRate).CopyTo($header, 24)
[BitConverter]::GetBytes([int]$byteRate).CopyTo($header, 28)
[BitConverter]::GetBytes([int16]($channels * ($bits / 8))).CopyTo($header, 32)
[BitConverter]::GetBytes([int16]$bits).CopyTo($header, 34)
[Array]::Copy([Text.Encoding]::ASCII.GetBytes("data"), 0, $header, 36, 4)
[BitConverter]::GetBytes([int]$dataSize).CopyTo($header, 40)
$outBytes = New-Object byte[] ($header.Length + $dataSize)
[Array]::Copy($header, 0, $outBytes, 0, $header.Length)
[Array]::Copy($pcmBytes.ToArray(), 0, $outBytes, $header.Length, $dataSize)
[IO.File]::WriteAllBytes($demo, $outBytes)
Write-Host "试听：$demo"
}
