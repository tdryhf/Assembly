# Slide 1 walk-in loop — Remotion refinement

The other session ("Class 81 assembly presentation planning") stopped after its v7 round and
named v7 as **FINAL**. This folder refines that FINAL. Its own files in `F:\ASSEMBLIE` were never
modified.

| Folder | What it is |
|---|---|
| `original-output/` | Byte-for-byte backup of everything the other session produced (211 files, MD5-verified against the originals: see `orig.md5` / `copy.md5`). |
| `kya-banega/` | The refined slide, rebuilt as a Remotion project (React + TypeScript). |
| `renders/slide1-REFINED-60fps.mp4` | **The refined walk-in loop**, 1080p60, 10 s, loops seamlessly (93 MB, same bitrate as FINAL). |
| `renders/slide1-REFINED-compat-30fps.mp4` | Lighter 30 fps copy for weak laptops / TV players (17 Mbps, H.264 level 4.1, like the original compat file). |
| `renders/_review/` | Review sheets per round (`r1`–`r3`), plus the superseded r1/r2 encodes. |
| `tools/` | `review.sh` (contact sheet, side-by-side vs FINAL, seam check) and `allsteps.py` (frame-step stats over the whole loop). |

## Why Remotion
The FINAL HTML ran a live simulation: sparks, rings, ink droplets, the comet trail, film hair and
scratches were stepped forward frame by frame, and the film grain came from `Math.random()`. That
works in a browser, but you can't jump to frame 312, and the film layer never repeats exactly.

In the Remotion port **every pixel is a pure function of time**:
- Spark bursts and rings are solved analytically (closed-form drag + gravity), not integrated.
- The comet trail and the shed ink droplets are re-derived from 60 Hz samples of the flight path.
- Film grain, specks, hair and scratches are seeded by the 24 fps film-tick number, mod 240, so
  the old-film layer repeats exactly every 10 s too. The seam is now exact on both halves, not
  just "statistically invisible".
- So any frame renders on its own: Studio scrubbing, multi-tab parallel rendering, and a
  re-render of a single frame all give identical pixels.

## R1: port + back-of-hall legibility
The FINAL slide is used for walk-in: people read it while finding seats, from the back of a hall
on a school projector. At the original sizes the supporting text, which carries the joke
("Arts? Not an option." vs "Whatever you choose, we're with you."), was the first thing lost.
All changes are marked `/* REFINED */` in `kya-banega/src/KyaBanega/styles.ts`.

| Element | FINAL | Refined |
|---|---|---|
| NOW main line "tu kya banega?" | 102 px | **112 px** |
| THEN main line "doctor banega." | 88 px | **98 px** |
| "Beta," lines | 66 / 68 px | 72 / 74 px |
| Remarks (both sides): the punchlines | 19–20 px, 58–68 % opacity | **26–27 px, 86–90 %** |
| Stamp "BY PAPA & MUMMY" | 16 px (still read as "JY PAPA") | **21 px** |
| THEN / NOW labels, sub-lines | 27–30 px, 62–78 % | 30–32 px, 80–94 % |
| File-form texture, file no. block, titles | small bumps | +1–2 px, +8–10 % opacity |

The flight path of the full stop is not hard-coded. It is measured from the laid-out text, so the
comet still leaves the real full stop and lands on the real `?` dot after the size changes.

**Found in R1 review:** the bigger "Beta," block now sits close to the coffee ring, which cut
through "Remarks". The x264 seam check also showed a pulse at the loop point (cosmos 0.58 vs
0.08–0.17 on neighbouring frames).
Lossless PNG stills of frames 598/599/0/1 proved the *content* seam is perfect (0.755 vs
0.751/0.756). The pulse came from the encoder: x264's P-frames smoothed away the per-frame grain
and every keyframe (including frame 0) "refreshed" it.

## R2: fixes
1. Both remarks moved down to y = 936, clear of the coffee ring and still above the titles.
2. Encoder: `-tune grain`, `aq-mode=3`, deblock −1 in `remotion.config.ts`.

**Found in R2 review:** remarks fixed ✔. The seam pulse was unchanged. The embedded x264 header
showed why: the override never reached the encoder. Remotion encodes in a "pre-stitcher" ffmpeg
call, and the "stitcher" (which I had hooked) only copies the stream and adds audio.

## R3: encoder fix, done properly
The override now applies to whichever stage actually runs libx264. It also uses the same 1 s
GOP as the original FINAL encode (`keyint=60:scenecut=0`), so frame 0 is an ordinary keyframe
like frames 60, 120, … rather than a one-off. Verified in the file's own x264 header:
`deblock=1:-1:-1 psy_rd=1.00:0.25 keyint=60 scenecut=0 aq=3`, the same as the original.

**Verified (R3):** the loop point is now an ordinary 1 s keyframe step. Measured over all
600 steps of the loop (cosmos half, mean |Δluma|), the wrap 599→0 is 0.51, against 0.60 on average
at keyframe steps. It ranks 84th of 600, exactly as in the original FINAL (0.48, 84th). The
30 fps compat file: 0.87 vs 1.09, 44th of 300. The content itself is seamless (lossless stills, R1).
Audio: −16.0 LUFS integrated, −1.5 dBFS peak, unchanged from FINAL.

## Re-rendering / editing
```bash
cd kya-banega
npx remotion studio            # preview and scrub; text props are editable in the right panel
npx remotion render KyaBanega        ../renders/KyaBanega-60fps.mp4 --crf=14 --x264-preset=slow --audio-bitrate=320k --color-space=bt709
npx remotion render KyaBanega-30fps  ../renders/KyaBanega-30fps.mp4 --crf=20 --max-rate=16M --buffer-size=32M --x264-preset=slow --color-space=bt709   # older laptops / TVs
npx remotion render KyaBanega-1min   ../renders/KyaBanega-1min.mp4  --crf=16   # if the player can't loop
```
To change the wording, edit `defaultProps` in `src/Composition.tsx` (or use the Studio props
panel, which saves back there). The comet's flight path re-measures itself from the new text.
The soundtrack (`public/soundtrack.wav`) is the original FINAL's audio, used unchanged.
