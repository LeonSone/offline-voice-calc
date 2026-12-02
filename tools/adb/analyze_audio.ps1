param(
    [Parameter(Mandatory = $true)][string]$Pcm,
    [int]$SampleRate = 16000,
    [string]$Ffmpeg = "D:\ffmpeg\bin\ffmpeg.exe"
)

# 分析 VoiceCapture 抓回的 16kHz / 单声道 / s16le PCM：
#   段间空洞（silencedetect，-45dB / 30ms）
#   峰值电平（astats）
#   总时长（按文件字节数推算）
# 判定阈值来自 docs/ACCEPTANCE.md §4.2：空洞 ≤100ms，峰值 ≤ -1dBFS。

if (-not (Test-Path -LiteralPath $Pcm)) { throw "PCM 不存在：$Pcm" }
if (-not (Test-Path -LiteralPath $Ffmpeg)) { throw "ffmpeg 不存在：$Ffmpeg" }

$file = Get-Item -LiteralPath $Pcm
$durationMs = $file.Length / 2 / $SampleRate * 1000

$silence = & $Ffmpeg -hide_banner -f s16le -ar $SampleRate -ac 1 -i $Pcm `
    -af "silencedetect=n=-45dB:d=0.03" -f null - 2>&1
$gaps = @()
foreach ($line in $silence) {
    if ($line -match "silence_duration: ([0-9.]+)") {
        $gaps += [double]$Matches[1] * 1000
    }
}

$stats = & $Ffmpeg -hide_banner -f s16le -ar $SampleRate -ac 1 -i $Pcm `
    -af "astats=metadata=1" -f null - 2>&1
$peak = $null
foreach ($line in $stats) {
    if ($line -match "Peak level dB: (-?[0-9.]+)") {
        $peak = [double]$Matches[1]
        break
    }
}

$maxGap = if ($gaps.Count -gt 0) { ($gaps | Measure-Object -Maximum).Maximum } else { 0 }

Write-Output ("PCM        : {0}" -f $file.FullName)
Write-Output ("Duration   : {0:N1} ms" -f $durationMs)
Write-Output ("Silences   : {0} 段，最大 {1:N1} ms" -f $gaps.Count, $maxGap)
Write-Output ("Peak       : {0} dBFS" -f $peak)
Write-Output ("Gap <=100ms: {0}" -f $(if ($maxGap -le 100) { "PASS" } else { "FAIL" }))
Write-Output ("Peak <=-1dB: {0}" -f $(if ($null -ne $peak -and $peak -le -1) { "PASS" } else { "FAIL" }))
