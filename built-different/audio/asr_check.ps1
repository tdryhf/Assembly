# Objective intelligibility check with the offline Windows desktop recogniser (reads WAV files only, no microphone).
# usage: asr_check.ps1 -List files.txt -Phrases phrases.txt   (one entry per line)   -> TSV: file, text, confidence, top alternates
param([string]$List, [string]$Phrases)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$words = Get-Content -LiteralPath $Phrases -Encoding UTF8 | Where-Object { $_.Trim() }
$files = Get-Content -LiteralPath $List -Encoding UTF8 | Where-Object { $_.Trim() }
$eng = New-Object System.Speech.Recognition.SpeechRecognitionEngine ([System.Globalization.CultureInfo]::GetCultureInfo('en-US'))
$ch = New-Object System.Speech.Recognition.Choices
$ch.Add([string[]]$words)
$gb = New-Object System.Speech.Recognition.GrammarBuilder
$gb.Culture = $eng.RecognizerInfo.Culture
$gb.Append($ch)
$eng.LoadGrammar((New-Object System.Speech.Recognition.Grammar $gb))
$eng.UpdateRecognizerSetting('CFGConfidenceRejectionThreshold', 0)
$eng.InitialSilenceTimeout = [TimeSpan]::FromSeconds(6)
$eng.BabbleTimeout = [TimeSpan]::FromSeconds(0)
$eng.EndSilenceTimeout = [TimeSpan]::FromSeconds(0.25)
$eng.MaxAlternates = 4
foreach ($f in $files) {
    try {
        $eng.SetInputToWaveFile($f)
        $r = $eng.Recognize()
        if ($r) {
            $alts = ($r.Alternates | ForEach-Object { '{0}={1:N2}' -f $_.Text, $_.Confidence }) -join ', '
            Write-Output ("{0}`t{1}`t{2:N3}`t{3}" -f [IO.Path]::GetFileName($f), $r.Text, $r.Confidence, $alts)
        } else { Write-Output ("{0}`t(none)`t0.000`t" -f [IO.Path]::GetFileName($f)) }
    } catch { Write-Output ("{0}`tERROR`t0`t{1}" -f [IO.Path]::GetFileName($f), $_.Exception.Message) }
}
$eng.Dispose()
