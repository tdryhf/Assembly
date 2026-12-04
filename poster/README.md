# BUILT DIFFERENT: poster for parents

A poster from Class 8-I to their parents. It carries the film's message, not event details (no date, time or venue).

The design is aimed at 13–14 year olds rather than small children. It is dark and grainy, uses neon accents and a glitch title,
and speaks the class's own language (*built different*, *aura*, *NPC*, *patch notes*), while staying easy for parents to read.

## How it reads, top to bottom

1. **BUILT DIFFERENT.** A giant title with a red/blue glitch split. Behind it is a crowd of grey stick figures,
   every one labelled DOCTOR or ENGINEER: the 1986 factory setting.
2. **The aura.** In the middle of the crowd, a neon glow turns the figures into kids doing their own thing: DANCER, FILMMAKER,
   PAINTER, CRICKETER, CODER, FOOTBALL, SINGER, ROCKSTAR, ATHLETE, and DOCTOR* (by choice). The main character in the
   centre throws both arms up, wearing a **+1000 AURA** sticker. Next to it a strip reads ~~BUILT TO ORDER~~
   *factory default since 1986*, with **status: discontinued**.
3. **Patch notes, v1986 → v2026.** A software changelog of the old rules:

   | Tag | Old (struck out) | New |
   |---|---|---|
   | REMOVED | Choose one: Doctor / Engineer | Anything. (Doctor = by choice) |
   | RENAMED | Timepass: art, music, sport | Passion |
   | FIXED | Girls → Kitchen | Girls → Anywhere |
   | FIXED | Boys don't cry | Boys cry too |
   | DEPRECATED | "Log kya kahenge?" | "WAAH!" |
   | UPDATED | Assembly line | Class 8-I assembly |

4. **The note to parents.** *mom, dad — you grew up on the assembly line. then you hit [STOP] so we wouldn't.
   thank you. — class 8-I.* It sits beside a barcode tag reading **1/1, every unit: one of one.**

## Files

| File | Use it for |
|---|---|
| `Built-Different-Poster-WhatsApp.jpg` | Sending on WhatsApp or email (1600 × 2263, about 0.8 MB). |
| `Built-Different-Poster.png` | The full-quality picture: A4 at 300 dpi (2480 × 3508). Send it as a *document* to avoid compression. |
| `Built-Different-Poster-A4.pdf` | Printing. One A4 page at 300 dpi with no margins. It also scales up cleanly to A3. |
| `poster.html` | The source. Everything is drawn in SVG from code: open it in Chrome to see it, or edit any text in it. |
| `render.mjs` | Rebuilds the three files above: `node poster/render.mjs` (needs Playwright with Chromium). |

To change a line, edit it in `poster.html`. The patch-note rows are in the `notes` list, and the parent note is in the footer
section. Then run `node poster/render.mjs`.

## Fonts

Both fonts are bundled in `fonts/`, so the poster looks the same on every machine:

- **Archivo** (variable weight and width): the title and headings.
- **JetBrains Mono**: the code-style text.

Both are under the SIL Open Font License 1.1, which allows free use, including in print.
