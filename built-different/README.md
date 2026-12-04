# BUILT DIFFERENT

The Class 8-I morning-assembly walk-in film: a 58-second seamless loop, 1,392 frames at 24 fps, 120 BPM.
A morning ASSEMBLY against an ASSEMBLY LINE. In 1986 a toy factory of expectations stamps every child into DOCTOR or
ENGINEER, until a mother pulls STOP. In 2026 the same machine is the children's carnival. Story and look: `TREATMENT.md`.
Exact frames: `timeline.json`. Sound: `audio/BRIEF.md`.

**PowerPoint:** `Class-8-I-Assembly.pptx`. Slide 1 is this film, full screen: it starts by itself and loops until you press
→ or the clicker. Add the rest of the assembly slides after it.

**Watch:** `renders/film/built_different_animatic.mp4`. The whole film with its soundtrack, at animatic quality
(rendered at 480×270 on CPU, upscaled to 960×540). It loops: the last frame's grey smoke is S01's first frame.

## What is in here

| Path | What it is |
|---|---|
| `shots/s01.py` … `shots/s18.py` | One script per shot. Each builds its scene in Blender from code, animates it to `timeline.json`, renders and grades. |
| `src/kit.py` | Toolkit: materials (lacquer, enamel, wood, cotton…), mesh builders, text, animation baking, camera, lights, render setup. |
| `src/cast.py` | The lacquer toy children (painted hair, bead eyes, four mouths, posable arms, blinking) and their dreams. |
| `src/sets.py` | The factory exterior in both eras (S01 / S18). |
| `src/props.py` | Interior hall, conveyor, signs, neon, claws, the press, grey dolls and crowds, the colour-wave paint, bin, hatch, split-flap, mask… |
| `src/shot.py` | The runner every shot uses (arguments, render loop, grading, look blending). |
| `tools/grade.py` | EXR → graded picture: haze, bloom/halation, filmic tone curve, THEN / BREAK / NOW looks, grain. |
| `tools/make_pptx.py` | Builds `Class-8-I-Assembly.pptx` around the film (auto-start, loop until stopped, no media controls). |
| `tools/render_queue.sh`, `encode.sh`, `sheet.py` | Render whole shots in a row, encode MP4s, make contact sheets. |
| `audio/score.py` | The whole soundtrack in one deterministic render (≈30 s): voices, effects on their frames, music, mix and master. |
| `audio/built_different_master.wav` | The master: 48 kHz / 24-bit, exactly 2,784,000 samples, loops seamlessly. Measurements in `audio/QA.md`. |
| `renders/<shot>/anim/<shot>_anim.mp4` | Each shot's animatic. `renders/s01/draft/` is S01 at the higher draft quality. |
| `fonts/` | Open-licence (OFL) fonts used for every sign, with their licences. |

## The shots

| | Shot | What happens |
|---|---|---|
| THEN | S01 Factory | Grey cotton smoke parts on the colossal toy factory with a face. The horn wakes it, the toothed shutter slams open, the children ride in; the hero glances back. |
| | S02 Claws | Riding along the belt with five happy children. Four claws drop on the beat and steal their dreams; faces fall. The hero hides her rocket. |
| | S03 TIMEPASS | The dreams tumble off a chute into the TIMEPASS bin; the slamming lid bats the last ball away. |
| | S04 The press | KA-CHUNK on every other beat: a colour child goes in, a grey doll stamped DOCTOR or ENGINEER comes out. |
| | S05 GIRLS → KITCHEN | Her toy rocket is snatched, a rolling pin forced into her hands, the shutter crashes down. |
| | S06 BOYS DON'T CRY | One glass-bead tear shatters on the belt; a steel mask is bolted onto his face. |
| | S07 LOG KYA KAHENGE? | A girl dances; a hall of grey grown-ups snaps round to stare, glasses flash, the spotlight closes in. |
| | S08 The sea | Thousands of identical dolls, revealed bank by bank of sick lamps. |
| BREAK | S09 The last child | The hero alone under the creeping die; eyes shut; she lifts her rocket at it. |
| | S10 STOP | A mother's hand, glass bangles, hauls the lever to STOP. Sparks; the factory dies. |
| | S11 The die breaks | It halts a hair above the rocket's tip. Silence. Gold cracks. It bursts into sunlight. |
| | S12 The colour wave | A ring of colour races through the sea of dolls; the walls fall; the sun pours in. |
| NOW | S13 1986 → 2026 | A split-flap board clatters into the present. |
| | S14 GIRLS → ANYWHERE | Same hatch: the sign flips, she rides her rocket out of frame; a boy flips a dosa. |
| | S15 BOYS CRY TOO | The mask falls off, DON'T falls off the sign, TOO pops up; his dad hugs him. |
| | S16 WAAH! | Same hall, in colour: the heads snap round… and everyone leaps up cheering. Confetti. |
| | S17 The stage | The press is a stage: a new career pops up on every beat, a DOCTOR by choice among them; then ANYTHING! |
| | S18 The carnival | The painted factory. LINE falls off, CLASS 8-I lights up, BUILT DIFFERENT flips over; holi powder fills the lens and drains to grey: the loop. |

Matched pairs share their set and camera: S01/S18, S05/S14, S06/S15, S07/S16, S04/S17.

## Rendering the real thing (your PC, Blender 5.2, OptiX)

**Windows PC with an NVIDIA card (e.g. RTX 3060 Ti):** install Blender 5.2 and double-click `RENDER_ON_PC.bat`. It
renders every shot at `hd` (resumable), then makes the film and the PowerPoint. Guide: `RENDER_ON_PC.md`. It runs
`tools/render_film.py` with Blender's own Python, so nothing else needs installing.

**No PC with an NVIDIA card?** Render it on a free Google Colab GPU from your phone: `colab/README.md`
(notebook `colab/Render_BUILT_DIFFERENT.ipynb`). Use the `hd` quality: 1080p, looks the same as `final`, about half the time.

```
cd built-different
bash tools/render_queue.sh final s01 s02 s03 s04 s05 s06 s07 s08 s09 s10 s11 s12 s13 s14 s15 s16 s17 s18
```
(or, per shot, `blender -b -P shots/s04.py -- --q final --frames all`). Every script also runs as `python3 shots/sNN.py`
with `pip install bpy OpenImageIO`. Frames go to `renders/<shot>/final/` as EXR plus graded PNG. The animatics here took
3–10 s a frame at 480×270 on 4 CPU cores; at 1080p with path tracing, use the GPU.

Then the soundtrack, the edit and the PowerPoint:
```
PYTHONUTF8=1 python3 audio/score.py
python3 tools/edit_film.py final --size=1920x1080 --crf=18 --out=renders/film/built_different.mp4
python3 tools/make_pptx.py --video=renders/film/built_different.mp4
```

## Open items

- **Voices.** The brief wants the Windows OneCore voices (Ravi, Heera). The cloud session had no Windows, so `audio/score.py`
  uses espeak-ng and processes it into the factory PA, whispers and crowds. Record the Windows voices with
  `audio/tts_vox.ps1` and swap them into `speak()` for the final mix.
- **Nobody has listened to the soundtrack yet.** It was built and checked by measurement only (loudness, true peak, loop join,
  per-shot balance, spectrogram in `audio/QA.md`). Listen on the school PA before the day.
- **Final quality.** Everything here is animatic quality (low resolution, low samples). Look and timing are locked in
  the scripts; the final pass is a render, not a rebuild.
