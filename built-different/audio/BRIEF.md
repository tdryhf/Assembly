# BUILT DIFFERENT: score + sound design brief

58.000 s seamless loop for a school assembly walk-in film. It plays on a big screen in a hall, through a basic school PA.
Read `F:\ASSEMBLIE\built-different\TREATMENT.md` (story) and `F:\ASSEMBLIE\built-different\timeline.json` (exact frames; the timeline wins if the two differ).
Goal: people walk in and go "WOW". Cinematic, catchy, witty, emotional. It must sound like a produced film trailer / animated-short score, NOT like a beepy code demo.

## Hard rules
- Everything is synthesised by our own Python code (numpy + scipy + soundfile, system Python 3.13) plus samples we record from the Windows offline text-to-speech voices. **No downloads, no internet, no copyrighted melody, no imitation of any existing song or film theme.** Original tune only.
- 48 kHz, stereo, float processing. 120 BPM: 1 beat = 24000 samples = 12 film frames. 29 bars of 4/4 = 2,784,000 samples exactly.
- Film frame -> sample = frame * 2000. Hits must land within 5 ms of their event frame (the transient PEAK, not just the start of a soft attack).
- **Seamless loop:** render with wrap-around, so every reverb / delay / release tail that passes the end is added back at the start (render 2 loops and keep the second, or wrap-add). The join must have no click, no level jump and no dead gap.
- Use `PYTHONUTF8=1`. Keep each full render under about 5 minutes (vectorise; use scipy.signal.lfilter / sosfilt / fftconvolve; cache voice samples and one-shots in `audio/cache/`).
- Nobody in this pipeline can hear, so **prove things with numbers**: onset timing against the timeline, loudness (implement BS.1770 K-weighting), true peak (4x oversampled), band-energy balance per section, crest factor, stereo correlation, loop-join continuity, pitch/tuning checks by FFT on held notes, spectrogram PNGs that you open and look at (write PNGs with PIL; matplotlib is not installed).

## Musical DNA
- **Key: D minor (THEN) -> D major (NOW).** The same tune in both, so listeners feel the same kids being freed.
- **Theme contour** (scale degrees; keep it recognisable, refine the rhythm so it is catchy and singable):
  - minor: `D E F A | Bb A F E | F A D' ...`   major: `D E F# A | B A F# E | F# A D' ...`
  - The major version should feel festive Indian folk-pop (close to a Bhoopali-type pentatonic D E F# A B), made for dhol and claps. Give it a real hook: a rhythmic cell people will hum, a call and an answer, and a lift at the end of the phrase.
- **Harmony:** THEN: Dm pedal, Dm | Bb | Gm | A (with grinding semitone neighbours, harmonium/low brass). NOW: D | G | Bm | A type progression with lifts (D/F#, Gmaj9, Asus4 -> A). Voice-lead it properly, with a real bass line.
- **The machine IS the rhythm section.** Press stomps = kick/stomp. Clanks and anvils = snare. Ratchets, sewing-machine ticks and steam = hats. In NOW the same clank samples return as playful percussion layered with dhol.
- **Instruments to build well** (physical modelling / modal / good subtractive, each with velocity variation, round-robin randomness and humanised timing of a few ms, except on sync hits):
  music box / toy piano (modal tines plus mechanism noise); santoor and sitar-like plucks (Karplus-Strong, inharmonicity, jawari-style buzz); dhol (bass side with pitch sweep plus a sharp stick side), dholak/tabla-style modal drums with bols-like articulation; hand claps (multi-tap plus room); ghungroo / tambourine shakers; anvil / pipe / sheet-metal modal hits; low brass "braam" stabs (detuned saws + formant + saturation + pitch fall); string ensemble (many detuned voices, slow vibrato, bow noise, section panning); bansuri-like lead (breath noise, scoops, vibrato that grows); harmonium drone; sub bass plus a mid bass with harmonics that survive small speakers; big toms/taiko; cymbal swells and reverse swells; crowd/choir "aah".
- **Sampling (the client asked for it explicitly):** record phrases with the offline Windows voices. Microsoft Ravi and Microsoft Heera (en-IN) are OneCore voices: use the WinRT class `Windows.Media.SpeechSynthesis.SpeechSynthesizer` from Windows PowerShell 5.1. David / Zira / Mark are the fallback. Process them into (a) a tinny factory PA horn voice (band-pass ~400-3400 Hz, saturation, horn resonance, slap echo), (b) chopped, pitched, stuttered rhythmic hooks in time with the beat, (c) layered whispers, (d) a layered "WAAH!" crowd and "BUILT DIFFERENT!" chant (many detuned, time-offset, formant-shifted copies, plus crowd noise and claps). Trim the silence, align the stressed syllable to the beat, and tune vocal chops to D where it is musical.
- **Space:** build your own impulse responses: a big metal factory hall (dark, long), an endless warehouse (4-6 s), a dead-quiet close room, a warm outdoor/festival plate. Give THEN, BREAK and NOW clearly different acoustic spaces.

## Bar-by-bar (local event frames come from timeline.json)
| Shot | What the sound does |
|---|---|
| **s01** | Factory steam horn (two detuned low reeds in a minor 2nd) at `horn`. Machine groove fades up out of the smoke. Fragile music box plays the theme's first phrase (the children). Dread underneath. |
| **s02** | Groove plus four toy layers of the theme: toy guitar pluck, toy flute, toy drum, toy bells. **Each claw (`claw_1`..`claw_4`) is a servo whirr plus a metal SNAP that audibly steals one layer**, until only the machine is left. Little descending "aww" figure at the end. |
| **s03** | Dreams tumble: clatter of wood, strings, tin and a toy squeak; lonely tune fragments. `lid_slam` = huge iron slam with a hall tail. |
| **s04** | Call and response. The PA voice says **"DOCTOR."** on the beat before each doctor slam and **"ENGINEER."** on the beat before each engineer slam, and the press answers with a giant KA-CHUNK on the exact slam frame (hydraulic hiss, sub drop, metal ring, paint squirt, rubber-stamp thock). Brutal, funny, hooky. A braam under the last one. |
| **s05** | PA: "Girls... kitchen." (chopped). `snatch` metal snap; `rolling_pin` hollow wooden smack; `shutter_slam` rolling steel shutter plus boom. |
| **s06** | PA: "Boys don't cry." Near-silent room, one glass-bead tear falling then shattering (tiny, gorgeous, sad). `mask_clamp` heavy steel clamp; `bolt_1` / `bolt_2` impact-wrench bursts. |
| **s07** | Neon tube flicker and 50 Hz buzz. Layered whispers "log kya kahenge" all round the stereo field, building in density. `heads_snap` = one massive synchronised wooden crack/whip, then a harmonium/string cluster. `glasses_flash` = cold glint (icy metallic ping). `spotlight_shrinks` = iris whirr, and the pitch falls. |
| **s08** | Five gigantic lamp hits (`lamps_1`..`lamps_5`): relay clunk + tungsten hum + sub THOOM + low brass, each one wider, deeper and more distant. Theme in slow minor low strings. Endless hall. The despair peak. |
| **s09** | Strip it back: press hydraulics creeping down (rising mechanical tension), clock ticks, heartbeat, music-box theme alone and slightly detuned. `eyes_shut` = the low end sucks away. `lifts_rocket` = one brave high note. |
| **s10** | Riser (strings + Shepard-style tone + ratchets accelerating). `grabs_lever` = hand slap on iron. `lever_slams` = enormous breaker THUNK + electric arc sparks + the whole factory powering down. |
| **s11** | Brake screech -> `halt` (heavy stop). From `silence_from`: near silence, just a breath and a faint ringing. `crack_1..3` = crisp escalating cracks (wood/ice), with a single pure bell partial growing. Reverse swell into `shatter` = enormous glass/iron explosion, immediately followed by a one-bar **dhol roll fill** that throws us into the drop. |
| **s12** | **THE DROP, D major, full festival.** Dhol groove, claps, brass, strings, bass, the theme in full on a bright lead. On top, a travelling cascade of hundreds of pitched wooden pops (pentatonic, panning outwards, denser then thinning) as the dolls pop back to life. `wall_1_falls` / `wall_2_falls` = slow deep whoomph slams. `sun_full` = shimmering choir/strings swell. |
| **s13** | Drum break: music cuts to claps plus the split-flap chatter (accelerating ticks) -> `flaps_land` bright bell + clack. |
| **s14** | Groove back. `sign_change` flip-clank; `ignition` whoosh + crackle; `liftoff` big air rocket whoosh panning up + a flute run rising; `dosa_flip` comic swish + sizzle. |
| **s15** | `mask_hits_floor` clang; `dont_falls` comic metal clatter; `too_pops` pop + ding. At `hug` the band opens into a warm half-time string/flute moment (this is the heart of the film, so make it melt). |
| **s16** | Callback: two beats of the creepy s07 whispers/cluster... `heads_snap` crack... one beat of held breath... `waah_jump` = gigantic crowd **"WAAH!"** + confetti cannons + dhol slams back in. |
| **s17** | Eight pops on eight beats (`pop_1`..`pop_8`). Each one = the old KA-CHUNK turned into a happy spring-loaded POP + the PA voice, now joyful, calling a career + a matching half-beat lick. Order: **1 Rockstar** (overdriven guitar stab), **2 Cricketer** (bat crack + crowd), **3 Painter** (swish + chimes), **4 Filmmaker** (clapperboard), **5 Coder** (chiptune arp), **6 Doctor** (heartbeat blip, happy), **7 Dancer** (ghungroo + tabla bol), **8 Anything!** (everyone shouts it, with a drum fill into s18). |
| **s18** | Full tutti: the theme harmonised, brass fanfare, dhol, claps, bells. `line_falls` = metal letters crash + cymbal. `class81_on` = bulb relays popping on in a quick rhythmic run + an electric ding chord; PA voice: "Class eight I!" (Class 8-I). `built_different_flips` = split-flap flurry -> big unison hit with the crowd chant **"BUILT DIFFERENT!"** (clearly understandable). Keep the hook singing. `powder_burst` = soft cannon whoomph + cymbal swell. From there to the end, everything goes through a closing low-pass and a tape-style droop, the colour drains out and the factory drone of s01 fades up underneath, so the loop joins invisibly into the horn. |

## Mix targets
- Integrated -16 LUFS (+/-0.5), true peak <= -1.0 dBTP, short-term contrast of at least 10 LU between the s11 silence and the s12 drop. It should feel loud without squashing: crest factor >= 9 dB on the drop.
- Small-speaker proof: all story cues must survive a 180 Hz high-pass and a mono sum. Avoid harsh build-up at 2.5-5 kHz. Nothing essential below 60 Hz.
- Voices intelligible: duck the music about 3-5 dB under key words. Sidechain the bass/pads lightly to kicks and slams.
- SFX sit on top of the music at their event frames. Music leaves holes for them on purpose.

## Files
- Music code: `audio/music.py` (with `audio/dsp.py` for shared DSP). SFX + voices: `audio/sfx.py`. Mix/master: `audio/mix.py`.
- Stems: `audio/stems/*.wav` (48 kHz, 24-bit or float, each exactly 2,784,000 frames, all wrap-safe).
- Master: `audio/built_different_master.wav` (48 kHz / 24-bit / exactly 2,784,000 frames).
- QA: `audio/QA.md` with measured numbers (not claims) and `audio/qa/*.png`.
- Touch nothing outside `F:\ASSEMBLIE\built-different\audio\`. Do not use the GPU and do not start Blender (the picture is rendering on it).
