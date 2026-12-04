# The assembly poster

**Class 8-I Assembly · BUILT DIFFERENT · Friday 11 December 2026 · 09:05 AM**

One still in the world of the film, built from the film's own code: the factory, children, materials, lights and colour
grade are the ones in `../src` and `../tools/grade.py`. Nothing is painted over it afterwards: every word on the poster is a
sign or a flap in the scene.

It is the film's ending (S18, EXT 2026, the carnival): CLASS 8-I ASSEMBLY lit up on the roof, BUILT DIFFERENT over the gate,
bunting, balloons, kites and confetti, the children dancing in the yard. The hero (the girl with the paper rocket) stands on a
split-flap board, the prop from S13 that flips 1986 to 2026, and the board gives the day, date and time.

| File | Use it for |
|---|---|
| `BUILT-DIFFERENT-poster-A4.pdf` | Printing on the school printer: A4, 300 dpi, fit to page. |
| `BUILT-DIFFERENT-poster-A3.pdf` | A print shop: the same picture on an A3 page (212 dpi, fine for a poster on a wall). |
| `BUILT-DIFFERENT-poster-A4.png` | The master picture, 2480 × 3508. |
| `BUILT-DIFFERENT-poster-A4.jpg` | The same picture as a smaller file, to email. |
| `BUILT-DIFFERENT-poster-phone.jpg` | WhatsApp, the class group, a screen (1080 × 1528). |

## Changing the words or re-rendering

The words are at the top of `poster.py`: `DAY = 'FRIDAY'` and `ROWS = ['11 DEC 2026', '09:05 AM']` (one flap per
character; keep the first row the longest). Then:

```
python3 poster/poster.py -- --q test      # 620 x 877 in about 30 s: check the layout
python3 poster/poster.py -- --q final     # 2480 x 3508, path traced
python3 poster/finish.py                  # the PDF / JPG / PNG files above
```

`pip install bpy OpenImageIO pillow` is all it needs (Python 3.13), or run it in Blender 5.2 with
`blender -b -P poster/poster.py -- --q final`. On a PC with an NVIDIA card it uses the GPU (OptiX); `BD_DEVICE=CPU` forces
the CPU. `renders/test/` and `renders/proof/` hold the last check renders.
