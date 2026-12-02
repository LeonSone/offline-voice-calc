# 用 Windows PowerShell 5.1 的 System.Speech 合成占位音。
# 用法：powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\voice\synth_sapi.ps1
# 注意：pwsh 7 默认没有 System.Speech，必须用 Windows PowerShell 5.1。
param(
    [string]$Root = (Split-Path -Parent $PSScriptRoot),
    [string]$VoiceName = "Microsoft Huihui Desktop",
    [int]$Rate = -1
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech

$tokensPath = Join-Path $PSScriptRoot "tokens.tsv"
$outDir = Join-Path $PSScriptRoot "build\sapi"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$synthesizer = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = $synthesizer.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }
if ($VoiceName -and ($voices -contains $VoiceName)) {
    $synthesizer.SelectVoice($VoiceName)
} else {
    $zh = $synthesizer.GetInstalledVoices() |
        Where-Object { $_.VoiceInfo.Culture.Name -like "zh-*" } |
        Select-Object -First 1
    if (-not $zh) {
        throw "没有找到中文 SAPI 声库；请安装 zh-CN 语音，或按 docs/VOICE-PACK.md 改用真人录音。"
    }
    $synthesizer.SelectVoice($zh.VoiceInfo.Name)
}

$synthesizer.Rate = $Rate
$synthesizer.Volume = 100
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
    16000,
    [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
    [System.Speech.AudioFormat.AudioChannel]::Mono
)

$rows = Import-Csv -LiteralPath $tokensPath -Delimiter "`t"
foreach ($row in $rows) {
    $wav = Join-Path $outDir ("{0}.wav" -f $row.file)
    $synthesizer.SetOutputToWaveFile($wav, $format)
    $synthesizer.Speak($row.text)
    Write-Host ("sapi {0} -> {1}" -f $row.token, $wav)
}
$synthesizer.Dispose()

Write-Host "完成：$outDir"
