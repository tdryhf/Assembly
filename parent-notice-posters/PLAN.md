# 8-I class assembly — parent information posters (one per design direction)

Purpose: INFORM parents the assembly is happening. Never invite (no "join us", "you're invited", "do come", RSVP).

## Facts (every poster carries all of these)
- Class 8-I · Class Assembly · Presented by Class 8-I
- Topic: Changing Stereotypes: Old and New
- Date: 11/12/26 = Friday, 11 December 2026 (checked: Friday)
- Time: 9:05 AM – 9:25 AM
- Venue: MP Hall, HXLS
- Central theme: A reflection on how perceptions evolve, norms dissolve, and people redefine what is considered normal.
- Key messages: Old societal norms are fading. / Stereotypes are changing over time. / People are challenging inherited beliefs. / Society is moving towards more inclusive realities. / Perceptions of what is considered normal are evolving.

Shared lede: "Dear Parents, this is to inform you that Class 8-I will present its class assembly on Friday, 11 December 2026." (wording may vary slightly per poster but stays informational)
Footer: "For parents' information."

## Format
1240 × 1754 CSS px (A4 portrait). Final PNG 2480 × 3508 = A4 @ 300 dpi. Body text ≥ 22 px, labels ≥ 16 px.
Pipeline: gen/pNN_*.py → tex/ ; src/NN-*.html (root #poster) → node tools/render.mjs NN [--full] → review/ + renders/.
Delivery: renders/*.png, a combined PDF, and a Design canvas (one artboard per direction).

## Directions (22 in the list; 1 each)
01 felt · 02 fluted glass · 03 thermal · 04 water ripples · 05 speckled graphite · 06 single-hue landscape ·
07 blueprint grid · 08 halftone · 09 grainy gradient · 10 grass · 11 dithered · 12 paper · 13 contour lines ·
14 cloud sky · 15 pixel mosaic · 16 lens distortion · 17 stippled gradient · 18 square-dot grid ·
19 blurred photo · 20 iridescent shapes · 21 impressionist painting · 22 ASCII & pixels

## Status
All 22 done ✓ (01–22). Every poster passes the automated check: all required facts present, no inviting words
(join us / invite / welcome / RSVP / attend …), no text clipped or outside the page.

## Export
1. `node tools/render.mjs --full` → renders/NN-*.png (2480 × 3508, not committed: rebuildable, 211 MB)
2. `python3 tools/finalize.py` → final/NN-*.jpg (A4 @ 300 dpi, q95), final/Class-8I-Assembly-Parent-Notice-Posters.pdf (22 A4 pages), final/00-overview.jpg
