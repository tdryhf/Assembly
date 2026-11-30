# Shots

One script per shot. Each script builds the whole scene from code (`src/kit.py` toolkit, `src/cast.py` children and
dreams, `src/sets.py` sets), animates it to `timeline.json`, renders multilayer EXRs and grades them to PNG with
`tools/grade.py`. Nothing is hand-placed, so any frame can be re-rendered on its own.

All 18 shots are built and rendered at animatic quality (`renders/<shot>/anim/`). See `../README.md` for what
happens in each one, and `../renders/film/built_different_animatic.mp4` for the cut with sound.
S01 has its own runner (it was written first); S02–S18 use `src/shot.py`. To re-cut the film after re-rendering:
`python3 tools/edit_film.py` (it picks the best complete render of each shot: final > still > preview > anim > draft).

## Running

On your PC (Blender 5.2, OptiX GPU), from the `built-different` folder:

```
blender -b -P shots/s01.py -- --q preview --frames 0,22,48,95      # check stills
blender -b -P shots/s01.py -- --q final --frames all                # the real thing
```

Anywhere with Python 3.13 and `pip install bpy OpenImageIO` (CPU, as in the cloud session):

```
python3 shots/s01.py -- --q draft --frames all
bash tools/encode.sh renders/s01/draft/png renders/s01/draft/s01_draft.mp4
python3 tools/sheet.py renders/s01/draft/sheet.png renders/s01/draft/png 0 12 24 36 48 60 72 84 95 --cols=3
```

Options: `--q draft|preview|still|final` (resolution and samples, see `QUALITY` in `kit.py`), `--frames all | 0-95 | 0,22,48`,
`--out DIR` (default `renders/<shot>/<q>`), `--blend FILE.blend` (also save the built scene), `--spp N`, `--pct N`, `--nograde`.

Rendering picks the OptiX GPU when there is one and falls back to CPU otherwise. Set `BD_DEVICE=CPU` to force the CPU.

## Fonts

`kit.font()` maps the font names the scripts use to open-licence (SIL OFL) fonts bundled in `fonts/`, with their
licences next to them: Impact → Anton, Stencil → Stardos Stencil, Cooper Black → Alfa Slab One, Arial Bold → Bowlby One.
The bundled font wins on every machine, so ASSEMBLY LINE looks the same in S01 and S18 whether a shot is rendered
on your PC or in the cloud.
