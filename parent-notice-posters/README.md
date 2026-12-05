# Class 8-I Assembly — parent notice posters

Twenty-two A4 posters that **inform** parents of the Class 8-I class assembly, one for each design direction on the list.
They are notices, not invitations: no "join us", "you're invited", RSVP or "welcome".

**Use these:**

| File | What it is |
|---|---|
| `final/Class-8I-Assembly-Parent-Notice-Posters.pdf` | All 22 posters, one per A4 page, ready to print or send |
| `final/NN-name.jpg` | Each poster on its own: 2480 × 3508 px, A4 at 300 dpi |
| `final/00-overview.jpg` | All 22 side by side |
| `Class-8I-Assembly-Posters-PDF-full-quality-part1-separate.zip` | Lossless PDFs, one A4 PDF per poster, pixel-identical to the 300 dpi renders (~210 MB) |
| `Class-8I-Assembly-Posters-PDF-full-quality-part2-all-in-one.zip` | The same 22 posters, lossless, in one PDF (~210 MB). Both zips are rebuilt by `python3 tools/full_quality_pdfs.py`, not committed |

Every poster carries the same facts:
Class 8-I · Class Assembly · **Changing Stereotypes: Old and New** · Friday, 11 Dec 2026 (11/12/26) · 9:05 – 9:25 AM · MP Hall, HXLS ·
Presented by Class 8-I · the central theme and all five key messages.

| # | Direction | # | Direction |
|---|---|---|---|
| 01 | Felt texture | 12 | Paper texture |
| 02 | Fluted glass | 13 | Contour lines |
| 03 | Thermal gradients | 14 | Cloud sky |
| 04 | Water ripples | 15 | Pixel mosaics |
| 05 | Speckled graphite | 16 | Lens distortion |
| 06 | Single-hue landscapes | 17 | Stippled gradients |
| 07 | Blueprint grids | 18 | Square-dot grids |
| 08 | Halftone | 19 | Blurred photos |
| 09 | Grainy gradients | 20 | Iridescent shapes |
| 10 | Grass texture | 21 | Impressionist paintings |
| 11 | Dithered images | 22 | ASCII and pixels |

## How they are made
- `gen/pNN_*.py` paints each poster's artwork procedurally (numpy / OpenCV / Pillow) at 2480 × 3508 into `tex/`. No stock images.
- `src/NN-*.html` lays the type over it (Google Fonts), 1240 × 1754 CSS px.
- `node tools/render.mjs [NN …] [--full]` screenshots `#poster` with Playwright: `review/` (0.6×) and, with `--full`, `renders/` (2×, not committed).
- `python3 tools/finalize.py` turns the renders into `final/` (JPEGs, the PDF, the overview).
- `python3 tools/full_quality_pdfs.py` (needs `pip install img2pdf`) builds the lossless PDFs and the zip.

See `PLAN.md` for the brief and the fact list.
