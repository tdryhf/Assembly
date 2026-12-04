# Thought of the Day · changelog

Every round: render, look at every beat frame by frame (and measure the sound), list what is weak, fix it, repeat.
Evidence for each round is in `review/`.

## r0: first full build (`review/r0-contact-sheet.jpg`)
The four beats, end to end, from one deterministic renderer: the page falls and lands; the line writes itself in eight
kids' hands; the copier runs 80 real copies-of-copies (`review/copy-generations.jpg`: generation 1 to 13, each made from
the one before, not faked with a filter); the lights die, the original bursts out, the colour wave, the slam.
**Weak:**
1. The page was too dim under the lamp.
2. Dust motes read as dirt on the paper.
3. Round "puff" circles looked like bubbles.
4. The pencil heading was too faint.
5. "born" read as **bom** in that font.
6. The G looked like a 6, and one I looked like a lowercase i.
7. The thumbprint was too small to read as one.
8. The copies were dark and mottled, not photocopy-grey.
9. The screen went fully black after the snap.

## r1 (`review/r1-contact-sheet.jpg`)
All of r0 fixed:
- **Page:** brighter, motes kept off it, puffs removed.
- **Heading:** a darker pencil.
- **Letters:** "born" set in a font whose r-n can't merge. Only letter shapes that can't be misread (G is a G; I has serifs).
- **Thumbprint:** a procedural whorl at real size.
- **Copies:** threshold-and-speckle photocopy decay instead of darkening.
- **After the snap:** the grid revealed bank by bank, like warehouse lights.

**Weak:**
1. The L in one font read as a C.
2. The key hint showed up in rendered frames.
3. The star doodle collided with the line.
4. The page framing was too tight in beat 2.

## r2
r1 fixed: a new L, the hint hidden in render mode, the star moved, the framing widened.

## r3: sound, the live show, the videos, and a pixel pass

**Sound (new, `audio/score.py`, `audio/QA.md`, `review/sound-*.jpg`).** Built from the film's own DSP and instruments.
Every note of the theme lands on a written word or letter. The copier *copies the tune*: each pass loses top end, bits
and steadiness until it is noise. First measurements found:
1. **Beat 2 went to +1.09 dBTP.** The limiter caught sample peaks, not inter-sample ones. Replaced with a 4×-oversampled
   look-ahead true-peak limiter; every beat is now ≤ −1.3 dBTP.
2. **Beat 0 was loudest in its first second.** The falling paper was a flat hiss. It's now driven by the page's own motion
   equations (air speed, a flap at each sway reversal, pan locked to the sway) and whispers in at −31 to −38 LUFS.
3. **The copier didn't build.** It sat flat at −17 LUFS, and the snap was barely louder. Fixes:
   - a build curve on the bus;
   - a gentler master compressor;
   - at 7.55 s, where the copies start flying into line, everything cuts to an *inhale*: a reversed crash plus 46
     paper riffles accelerating into the SLAM.

   It now climbs from −17 to −13, dips, and the SLAM peaks at −9.5.
4. **Pens competed with the tune.** Brought down 3 dB.
5. **The paper storm would comb-filter on a mono school PA.** Its right channel was a delayed copy of the left; it now
   gets its own noise.
6. **Hold loops.** Each beat's hold loop was proven seamless: the join step equals the median sample step.
7. **Sync.** Every big hit lands within 15 ms of its frame.

**Live slide:**
- **Sync:** the picture waits for the speaker's output latency, which matters on Bluetooth.
- **Instant first click:** the sound is decoded while the page loads, so the first click doesn't stall.
- **Last beat:** a left click on it no longer replays it.
- **Held clicker button:** it no longer skips beats.
- **R:** fades out instead of clicking.
- **B:** fades the sound with the picture.
- **Escape:** never resets the slide (it's how presenters leave full screen).
- **Resolution cap:** the canvas tops out at 2560 px wide, smooth on school laptops.

**Videos (`tools/render.cjs`):**
- **Real motion blur:** a 180° shutter, at least 4 sub-frames per frame. The grain clock is held per frame so the film
  grain doesn't smear.
- **Parallel rendering:** one browser per worker.
- **Fixed file sizes:** a near-lossless intermediate, then a two-pass encode to a fixed size, so the deck stays under
  GitHub's 100 MB file limit.
- **Colour:** tagged BT.709.

**Seams (`tools/seams.cjs`).** In PowerPoint each beat is its own slide, so the last frame of one must equal the first
of the next. Two joins jumped (`review/r3-seam-beat2-3-before.jpg`):
- **Beat 2 → 3:** beat 1's camera drift (+18 units, +0.8 % zoom) wasn't carried into beat 2. Beat 2 also dropped the dust
  motes and changed vignette and grain.
- **Beat 3 → 4:** the base colour, the cold glow, the ambient drift amount, the per-bank light dimming and the vignette all
  changed at once.

Every beat now opens on the previous beat's exact values and eases to its own look. All three joins are pixel-identical
(max difference 4/255).

**Kerning (`review/r3-kerning-before-after.jpg`).** The word read as **OR IGINAL**: letters were spaced by font
bounding boxes, and RockSalt's R sweeps its leg out at the foot. ORIGINAL is now optically spaced. Each letter's real ink
is measured row by row from its rendered sprite. Neighbours are placed so the capped average clear space across the cap
band hits a target, with a minimum gap nowhere broken. The thumbprint full stop got more air.

**The burst (`review/r3-burst-shreds-before.jpg` → `-after.jpg`).** The four torn quarters of the last copy were drawn
*behind* the rushing page, so they only peeked out as dark wedges for 0.7 s. They now form the shell the original tears
through:
- they ride the growing page's corners outward and peel toward the camera;
- they're lit warm on their torn edges;
- they're gone about 0.35 s after the burst.

**Caught before shipping:** the resolution cap first went in with a `//` comment mid-line. That commented out the canvas
sizing, so every frame of the first final render was a 300×150 canvas blown up. Fixed. `render`, `seams` and `frames` now
refuse to run unless the canvas is 1920×1080.

## r4: the motion blur, measured (`review/r4-motion-blur-before-after.jpg`)
At full size, the fastest frames of the first good render showed **stepped ghosts** instead of streaks:
- the copy spray into line;
- the torn shell at the burst.

`tools/blurscan.cjs` now measures this. It renders every quarter-second of every beat with the video's sub-frame count n and
again with 3n, and compares them. The scan found two problems:
1. **The averaging itself was wrong.** Sub-frames were blended on the 8-bit canvas as a running mean (alpha 1/(i+1)). At
   n = 40 any change under 20 levels rounds to nothing, so late sub-frames barely counted. Frames came out up to 6.6
   levels off, biased toward the start of the shutter. Sub-frames are now summed in floating point **in linear light**
   (the way a camera's sensor collects light) and converted back to sRGB once. Bright paper streaking over dark now glows
   the way it does on film. A still frame comes back bit-exact; the sRGB round trip is lossless for all 256 levels.
2. **Too few sub-frames where it's fastest.** With exact averaging the scan pointed at three places:
   - the copier's first flying copy (24 sub-frames now);
   - the spray into line (40);
   - the burst (40).

   The copier run went to 12 and the warehouse reveal to 10. Every sampled moment now matches its 3n render to within
   5/255 at the 99th percentile.

**The joins, as decoded.** Each PowerPoint join was also checked on the encoded videos (last decoded frame of a beat
against the next beat's first). The step across a join matched the step at each video's own keyframes, but both were 10×
the ordinary frame-to-frame step. At 9 Mbit/s the encoder can't carry the full 12-fps film grain, so P-frames thin it and
every keyframe restores it: a once-a-second **grain pulse** on still shots.

Test encodes of the same intermediate:

| Keyframe every | Largest step / typical step | Tracks the real grain motion | File size |
|---|---|---|---|
| 1 s | 7.8× | correlation 0.18 | baseline |
| 10 s (scene cuts still get their own) | 4.6× (the source itself: 3.6×) | correlation 0.64 | 2 % smaller, same fidelity |

The final encodes use 10 s.

## r5: "still boring": the swag pass (`video/totd-full.mp4` is a draft preview of it)
Feedback: polish wasn't the problem; it played like a calm art film. Rebuilt for energy:
- **The beat:** the music box is gone. A 120 BPM trap beat (808 that follows the chords, claps and snares, hats on the
  eighths with 1/32 rolls and triplets) runs under every part, with the dhol and the film's theme on bells and bansuri.
  The kick and clap positions live in the slide (`GROOVE`, `GR`) and are exported to `timeline.json`. The score places
  every kick from them, and the picture bumps on the same kicks, so the room sees the beat (kick onsets within 6–18 ms of
  their bumps).
- **The title:** THOUGHT / OF THE / DAY slam in as graffiti stickers on the first three beats (impact, 808, brass stab,
  RGB split, colour flash), a snare roll and riser build, the title whooshes past the camera, and the page drops and slams
  down on the downbeat. That's where the beat drops.
- **Hits:** punch zoom, RGB channel split and flash on every big moment (`HITS`):
  - the title words;
  - the page landing;
  - every letter of ORIGINAL;
  - the copies;
  - the SNAP and the light banks;
  - the burst, every slammed word, the thumbprint and the final chord.
- **ORIGINAL:** every letter lands with a comic burst in its own ink colour; the thumbprint is the part's drop
  (impact, choir, bell).
- **The copier:** the tune it copies is now the theme on bells. A pulsing 808 and a snare roll that speeds up build into the
  inhale; the SNAP gets an 808 that dives an octave.
- **The drop:** the burst fires 190 pieces of confetti in the kids' ink colours. The four words hit on 808s climbing the
  chord, and the thumbprint fires confetti cannons from both bottom corners. The theme then plays over trap and dhol.
- **Under the speaker:** each hold is a muffled loop of the same beat, 16 dB under the hits (−25 to −27 LUFS), and the
  screen keeps bumping to it in step with the audio loop.

The seam check now samples each beat at its video's real last frame (at the loop point itself the live hold's beat has
already started). All three joins are exact.
