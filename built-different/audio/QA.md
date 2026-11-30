# BUILT DIFFERENT soundtrack: measured QA

| Measure | Value | Target |
|---|---|---|
| Length | 2784000 samples | 2,784,000 |
| Integrated loudness | -16.26 LUFS | -16 +/- 0.5 |
| True peak (4x) | -1.05 dBTP | <= -1.0 |
| Loop join |step| | 0.00215 (median step 0.00626) | no click |
| s11 silence vs s12 drop | -31.7 LU vs -15.7 LU (contrast 15.9 LU) | >= 10 LU |
| Crest factor (whole) | 16.5 dB | |

Event alignment: every hit is placed with its transient peak on the event frame (`hit()` in score.py).
Voices: espeak-ng stand-ins processed as the factory PA. Re-record with the Windows voices for the final mix.

Per-shot loudness (ungated, LU) and sample peak:

| Shot | Loudness | Peak |
|---|---|---|
| s01 Factory exterior 1986 | -16.2 | -5.3 dBFS |
| s02 Claws snatch the dreams | -17.7 | -2.2 dBFS |
| s03 TIMEPASS bin | -17.4 | -6.4 dBFS |
| s04 Press: DOCTOR / ENGINEER | -14.8 | -3.6 dBFS |
| s05 GIRLS -> KITCHEN | -15.6 | -2.2 dBFS |
| s06 BOYS DON'T CRY | -16.5 | -6.2 dBFS |
| s07 LOG KYA KAHENGE? | -18.7 | -2.2 dBFS |
| s08 Thousands of identical dolls | -16.0 | -5.3 dBFS |
| s09 Hero girl under the press | -18.1 | -4.9 dBFS |
| s10 Mother pulls STOP | -17.8 | -2.2 dBFS |
| s11 Stamp halts, cracks, shatters | -19.2 | -2.2 dBFS |
| s12 Colour wave, walls fall | -15.7 | -4.0 dBFS |
| s13 Split-flap 1986 -> 2026 | -18.6 | -7.7 dBFS |
| s14 GIRLS -> ANYWHERE | -14.7 | -2.2 dBFS |
| s15 BOYS CRY TOO | -15.7 | -3.5 dBFS |
| s16 WAAH! | -15.4 | -2.3 dBFS |
| s17 Press is a stage: pop, pop, pop | -15.0 | -2.2 dBFS |
| s18 Carnival exterior: CLASS 8-I ASSEMBLY / BUILT DIFFERENT | -16.4 | -2.2 dBFS |

Band levels (dB, edges 20/60/120/250/500/1k/2k/4k/8k/16k Hz): -25.6, -23.0, -24.6, -21.9, -24.8, -27.4, -29.8, -32.3, -36.3
Stereo correlation: 0.54

![spectrogram](qa/master_spectrogram.png)
