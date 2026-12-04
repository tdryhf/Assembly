# THOUGHT OF THE DAY

> **"You were born an original. Don't die a copy."** (John Mason)

The Class 8-I morning-assembly Thought of the Day, in four clicks. It continues the walk-in film BUILT DIFFERENT (same theme
tune, same instruments, same idea: the machine that stamps everyone into the same shape).

1. **The title:** THOUGHT · OF THE · DAY slam in as graffiti stickers, one word per hit. Then a sheet of school paper drops
   and lands on the bass drop, and *Thought of the Day* writes itself in pencil.
2. **The original:** "You were born an **ORIGINAL**" writes itself. Every letter of ORIGINAL is in a different kid's
   handwriting and colour. Each one lands on a note of the film's theme (bells over a 120 BPM trap beat) with a burst in its
   own colour, and a thumbprint for a full stop.
3. **The copier:** a photocopier copies the page, then copies the copy, then the copy of the copy, faster and faster. Each
   generation is really made from the one before it, so the colours die and the words decay into black smudges.
   Then every copy snaps into line and the lights reveal an endless warehouse of identical grey copies. The theme gets copied too,
   and degrades into noise.
4. **Don't die a copy:** the lights die. One copy shakes and bursts open: the original tears out through it, a wave runs
   across the grid flipping every grey copy into a colourful original (confetti), and **DON'T · DIE · A · COPY** slams onto
   the page, one word per 808 hit, with a thumbprint as the final full stop (confetti cannons). *John Mason.*

## Use it

**Live (best):** open `thought-of-the-day.html` in Chrome or Edge, press **F** for full screen, then click.
It works offline: keep `fonts/` and `audio.js` next to it. Each click plays the next part with its sound. When a part
ends, the picture holds and a quiet, muffled version of the beat keeps going under your voice (the screen still bumps
to it) until the next click.

| Key | Does |
|---|---|
| **→**, Space, Enter, PageDown, clicker, left click | next part |
| **←**, PageUp, Backspace, right click | back one part (shows it finished, no replay) |
| **F** | full screen |
| **M** | sound on/off |
| **B** or **.** | black screen (sound fades too); press again to come back |
| **R** | back to the start (black) |
| **1–4** | jump to a part |

A held clicker button never skips parts. Sound and picture stay in sync on any speaker, including Bluetooth (the
slide waits for the speaker's delay).

**PowerPoint:** slides 2–5 of `../built-different/Class-8-I-Assembly.pptx` (slide 1 is the film). Each slide starts by
itself, plays once and stays on its last frame. The next slide opens on exactly that frame, so a click shows no seam.
What to say is in the speaker notes.

**No clicker at all:** `video/totd-full.mp4` plays all four parts in one go (50 s) with the pauses built in, then fades out.

## The script (for the student presenting)

| Click | On screen | Say |
|---|---|---|
| *(slide is black)* | | "And now, the Thought of the Day." **Click.** |
| 1 | The title slams in, the page lands on the drop, the heading writes itself (3 s). | Wait for the two bells, then **click.** |
| 2 | "You were born an ORIGINAL" writes itself, thumbprint (6 s). | Once the thumbprint lands, slowly: **"You were born an original."** **Click.** |
| 3 | The copier: copies of copies, then the endless grey grid (11 s). | Let it run, don't talk over it. When it goes quiet (optional): "Copy a copy of a copy… and this is what you get." **Click.** |
| 4 | Lights out, the original bursts free, the colour wave, DON'T DIE A COPY (8 s). | After the thumbprint, loud and clear: **"Don't die a copy."** Pause. **"John Mason."** |

The page stays on screen until the next click.

## What is in here

| Path | What it is |
|---|---|
| `thought-of-the-day.html` | **The slide.** One deterministic canvas renderer (frame = f(part, time)), so the live show and the videos are the same pictures. |
| `audio.js` | The four sounds (FLAC in base64) with their hold-loop points. Made by `audio/score.py`. |
| `audio/score.py` | The whole sound in one deterministic render (~10 s), built from the film's own DSP and instruments (`../built-different/audio`). |
| `audio/beat0..3.wav` | Each part's sound, 48 kHz / 24-bit: the one-shot, then a seamless hold loop. |
| `audio/QA.md` | Measured: loudness per part, true peak, loop joins, sync of every big hit to its frame. |
| `video/totd-beat1..4.mp4` | One video per part for PowerPoint, 1920×1080 30 fps, ~9 Mbit/s H.264 + AAC. Real motion blur: up to 40 sub-frames per frame, summed in linear light. |
| `video/totd-full.mp4` | All four parts with the pauses and a fade-out: the no-clicker backup. |
| `video/sheet-full.jpg` | Contact sheet of the whole piece (two frames a second). |
| `timeline.json` | Every event time, exported from the slide; the sound is placed from it. |
| `tools/render.cjs` | Renders the videos from the slide (headless Chromium → ffmpeg). |
| `tools/seams.cjs` | Proves each part opens on exactly the frame the previous one ends on (the PowerPoint joins). |
| `tools/joins.py` | The same joins checked on the encoded videos, as PowerPoint will play them. |
| `tools/blurscan.cjs` | Proves the motion blur is smooth: every quarter-second is rendered at the video's sub-frame count and at 3×, and they must agree. |
| `tools/frames.cjs`, `tools/export_timeline.cjs` | Review stills; timeline export. |
| `review/` | Evidence from the review rounds (see `CHANGELOG.md`). |
| `fonts/` | Open-licence handwriting fonts (OFL / Apache 2.0) with their licences. |

## Rebuild

Needs Node with Playwright (Chromium), ffmpeg, and Python 3 with numpy, scipy, soundfile, python-pptx and lxml.

```sh
cd thought-of-the-day
node tools/export_timeline.cjs              # only if the slide's timings changed
PYTHONUTF8=1 python3 audio/score.py         # sound -> audio/*.wav, audio.js, audio/QA.md
node tools/seams.cjs                        # every join must say OK
node tools/blurscan.cjs                     # motion blur smooth everywhere (2 min)
node tools/render.cjs                       # videos (~7 min; --draft: quick look; --keep, then --reuse: re-encode only)
python3 tools/joins.py                      # the joins survive the encode
cd ../built-different && python3 tools/make_pptx.py   # the deck: film + these four slides
```
