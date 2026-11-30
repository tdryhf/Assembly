# Offline OneCore (WinRT) speech -> WAV files.  Windows PowerShell 5.1 only.
# Reads a JSON manifest [{ "id": "...", "voice": "Microsoft Ravi", "ssml": "<speak ...>" , "rate":1.0, "pitch":1.0 }, ...]
# and writes <OutDir>\<id>.wav.   It only writes streams to files: nothing is ever played on the speakers.
param(
    [Parameter(Mandatory = $true)][string]$Manifest,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [switch]$Force
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType = WindowsRuntime]
[void][Windows.Media.SpeechSynthesis.SpeechSynthesisStream, Windows.Media.SpeechSynthesis, ContentType = WindowsRuntime]

$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]

function Wait-WinRt($op, [type]$resultType) {
    $t = $asTask.MakeGenericMethod($resultType).Invoke($null, @($op))
    [void]$t.Wait(-1)
    $t.Result
}

$voices = @{}
foreach ($v in [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices) { $voices[$v.DisplayName] = $v }

$jobs = Get-Content -LiteralPath $Manifest -Encoding UTF8 -Raw | ConvertFrom-Json
if (-not (Test-Path -LiteralPath $OutDir)) { [void](New-Item -ItemType Directory -Path $OutDir) }

$made = 0; $skipped = 0; $failed = 0
foreach ($j in $jobs) {
    $out = Join-Path $OutDir ($j.id + '.wav')
    if ((Test-Path -LiteralPath $out) -and -not $Force) { $skipped++; continue }
    $synth = $null
    try {
        $synth = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
        $synth.Voice = $voices[$j.voice]
        try { $synth.Options.AppendedSilence = 'Min' } catch {}
        if ($null -ne $j.rate) { $synth.Options.SpeakingRate = [double]$j.rate }
        if ($null -ne $j.pitch) { $synth.Options.AudioPitch = [double]$j.pitch }
        $stream = Wait-WinRt ($synth.SynthesizeSsmlToStreamAsync($j.ssml)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
        $net = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
        $fs = [System.IO.File]::Create($out)
        $net.CopyTo($fs)
        $fs.Close(); $net.Close(); $stream.Dispose()
        $made++
    }
    catch {
        $failed++
        Write-Output ("FAILED " + $j.id + " : " + $_.Exception.Message)
        if ($_.Exception.InnerException) { Write-Output ("   inner: " + $_.Exception.InnerException.Message) }
    }
    finally { if ($synth) { $synth.Dispose() } }
}
Write-Output ("made=$made skipped=$skipped failed=$failed total=" + @($jobs).Count)
