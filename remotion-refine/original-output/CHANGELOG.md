# Slide 1 — Walk-in loop · changelog

**Use this:** `slide1-FINAL.html` (live, infinitely seamless, sound on click) — with `slide1-FINAL.mp4` next to it as the backup.
All versions are kept (`slide1-vN.html` / `.mp4` / `.wav`) so you can compare. Review frames for each round are in `_review/vN/`.

| File | What it is |
|---|---|
| `slide1-FINAL.html` | **The slide.** Open in Chrome/Edge, press **F** for fullscreen, **click once** for sound, **M** mutes. Needs the `fonts/` folder next to it (works offline). |
| `slide1-FINAL.mp4` | Backup: 10 s seamless loop, 1920×1080 **60 fps**, H.264 ~74 Mbps, AAC 320k. Set your player to *repeat*. |
| `slide1-FINAL-compat-30fps.mp4` | Same loop at 30 fps, 18 MB (~15 Mbps) — for PowerPoint ("Loop until stopped") or a weak school laptop. |
| `slide1-FINAL-5min-30fps.mp4` | 30 loops pre-joined (5 min, 548 MB) for players that can't repeat. Audio encoded once over the whole 5 min, so no gaps at the joins. |
| `slide1-FINAL.wav` | The soundtrack alone (24-bit 48 kHz, loops seamlessly). |

---

## v1 — first prototype (HTML only)
Interactive concept: split screen, sepia **THEN** "Beta, doctor banega." vs cosmic **NOW** "Beta, tu kya banega?", the full stop flies over the burning seam and becomes the question mark's dot. Google-Fonts, non-deterministic — not renderable.

## v2 — round 1 baseline (first full-quality render)
Rebuilt for studio rendering: offline fonts, seeded randomness, every ambient motion periodic on the 10 s loop, deterministic 240 Hz sub-stepped physics, offline-rendered seamless stereo soundtrack, headless-Chrome → x264 pipeline (`tools/render.mjs`), review tooling (`tools/review.sh`).
**Weaknesses found:** 1) seam burn looked like stacked stripes / a neon tube · 2) flying ink dot too small and dim on the paper, no anticipation · 3) the `?` undersized and thin next to 102 px type · 4) sepia muddy/olive, seam vignette too dark · 5) micro-texts (file form, remarks, subtitles) illegible; titles too close to the seam.

## v3 — round 1 fixes
1. Seam: one soft scorched shadow cast onto the paper + thin hot char line + gradient glow (no stacked strokes).
2. Dot: press-into-paper anticipation, then peels up 22 px and swells 1.7×; ink droplets, ink tail, earlier heat halo (320 px).
3. `?`: stroke 12.5 → 15.5, bigger box, dot r 7.6 → 9, brighter lilac→cyan gradient, double glow.
4. Warmer, brighter paper; seam darkening roughly halved.
5. Form/remarks/subtitles +30–40 % opacity; titles moved 24 px away from the seam.
Plus: land sound got mid-range body (220→147 Hz) so it survives a small PA.
**Found during review:** the loop seam had a real jump on the NOW side (glow state started from zero on frame 0). Fixed in the renderer: **pre-roll one full loop before capturing**, so frame 0 is the steady state. Seam is now numerically indistinguishable from any other keyframe boundary (checked every round from here on).

## v4 — round 2
**Weaknesses:** 1) comet trail looked like a string of beads (per-segment additive strokes) · 2) ink tail read as a black rod / push-pin · 3) `?` un-set left a grey ghost for ~0.6 s · 4) muddy dark blob in the left vignette · 5) scorch band too wide/brown · (and) the comet's arc cut straight through "Beta," and "banega".
**Fixes:** continuous tapered ribbon trails (glow / body / core / white-hot), ink tail as a fading ribbon, un-set tightened to 0.35 s, softer vignette and scorch, and a new flight path: high arc over the words, then a near-vertical drop through the spot where the `?` hook is drawn.

## v5 — round 3 (sound for a school PA + stamp)
**Weaknesses:** 1) soundtrack far too quiet (−25.5 LUFS) · 2) most energy was a 73 Hz sub drone a school PA can't reproduce · 3) mids (what a PA actually plays) too low · 4) no protection against clipping · 5) stamp's grunge ate the "B" — read "JY PAPA & MUMMY".
**Fixes:** sub halved, pad/harmonium up with a brighter filter, 45 Hz rumble cut, glue compressor → makeup → limiter → soft ceiling; typewriter clack trimmed. Result: **−16.0 LUFS, −1.2 dBTP, click-free seam** (seam sample delta 0.0007 vs median 0.0056). Stamp small text 14→16 px/900, gentler grunge.

## v6 — round 4 (pixel-level)
**Weaknesses (seen only at 1:1 with shadows lifted 5×):** 8-bit banding / macro-blocking in the dark nebula gradients — would show as stepping on a projector in a dim hall. The existing dither used `overlay`, which does nothing on near-black.
**Fixes:** additive static dither (0–5 levels) on the cosmos side; encoder `aq-mode=3`, crf 15, deblock −1. (A per-frame dither fixed it too but doubled the file to 139 MB — the static one costs almost nothing: 92 MB.)

## v7 — round 5 (micro details) → **FINAL**
**Weaknesses:** 1) the lifted full stop was a flat, perfect CG disc next to rough typewriter letters · 2) its shadow a hard grey ellipse · 3) the re-ink started as a big pale-grey smudge.
**Fixes:** wet-ink droplet (soft dark body, slightly irregular rim, tiny specular glint), soft multiply shadow, re-ink lands as a dark drop with a small overshoot.
**Round 6 review:** contact sheet, key moments, 1:1 crops, seam metrics, loudness — nothing meaningful left. v7 = FINAL.

---

## Decisions I made on my own (change any of these)
- **Title text:** "CLASS 81 · MORNING ASSEMBLY" (top of the `<script>`: `CFG = { titleLeft, titleRight }`).
- **Venue assumed:** an indoor hall on a projector → tuned for dark-room contrast, banding-free darks, 102 px main line (≈9.5 % of screen height — readable from the back in ~2 s).
- **PA assumed:** basic school PA → loudness −16 LUFS, energy in the mids, no reliance on bass.
- **Loop:** 10 s. Timeline: rest 0–1.4 s · lift 1.4 · launch 2.0 · crosses the seam ≈2.8 · lands 4.3 · `?` drawn by 5.1 · holds to 8.85 (≈4.5 s read time) · un-sets · full stop re-inks 9.3.
- **60 fps master** (smoother comet); 30 fps compat version provided because PowerPoint and old laptops prefer it.
- **Language:** Hinglish exactly as discussed ("Beta, doctor banega." / "Beta, tu kya banega?").

## Re-rendering after an edit
```
node tools/render.mjs slide1-FINAL.html slide1-FINAL 60 1 10
bash tools/review.sh slide1-FINAL
```
