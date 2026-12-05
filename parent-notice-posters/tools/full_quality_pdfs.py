"""Full-quality PDFs, losslessly built from the 2x renders (no JPEG step):
  full-quality/NN-Direction.pdf            one A4 page per poster, 2480 x 3508 PNG embedded as-is (300 dpi)
  full-quality/00-All-22-posters.pdf       all 22 in one file
  Class-8I-Assembly-Posters-PDF-full-quality-part1-separate.zip / -part2-all-in-one.zip   the folder above, zipped in two
Run after:  node tools/render.mjs --full
"""
import glob, os, zipfile
import img2pdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'full-quality')
os.makedirs(OUT, exist_ok=True)
NAMES = ['Felt texture', 'Fluted glass', 'Thermal gradients', 'Water ripples', 'Speckled graphite', 'Single-hue landscapes',
         'Blueprint grids', 'Halftone', 'Grainy gradients', 'Grass texture', 'Dithered images', 'Paper texture', 'Contour lines',
         'Cloud sky', 'Pixel mosaics', 'Lens distortion', 'Stippled gradients', 'Square-dot grids', 'Blurred photos',
         'Iridescent shapes', 'Impressionist paintings', 'ASCII and pixels']
pngs = sorted(glob.glob(os.path.join(ROOT, 'renders', '[0-9][0-9]-*.png')))
assert len(pngs) == 22, len(pngs)
a4 = img2pdf.get_layout_fun((img2pdf.mm_to_pt(210), img2pdf.mm_to_pt(297)))
meta = dict(author='Class 8-I', subject='Class 8-I Assembly · Changing Stereotypes: Old and New · Friday 11 Dec 2026, 9:05-9:25 AM, MP Hall, HXLS')
files = []
for k, p in enumerate(pngs):
    name = f'{k + 1:02d}-' + NAMES[k].replace(' ', '-') + '.pdf'
    with open(os.path.join(OUT, name), 'wb') as f:
        f.write(img2pdf.convert(p, layout_fun=a4, title=f'Class 8-I Assembly poster {k + 1:02d} - {NAMES[k]}', **meta))
    files.append(name)
    print(name, os.path.getsize(os.path.join(OUT, name)) >> 20, 'MB')
with open(os.path.join(OUT, '00-All-22-posters.pdf'), 'wb') as f:
    f.write(img2pdf.convert(pngs, layout_fun=a4, title='Class 8-I Assembly - parent notice posters (all 22)', **meta))
files.insert(0, '00-All-22-posters.pdf')
# Two zips, each under 400 MB (the chat upload limit): the 22 single PDFs, and the all-in-one PDF.
parts = {'Class-8I-Assembly-Posters-PDF-full-quality-part1-separate.zip': files[1:],
         'Class-8I-Assembly-Posters-PDF-full-quality-part2-all-in-one.zip': files[:1]}
for zname, members in parts.items():
    z = os.path.join(ROOT, zname)
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as zf:   # PDF streams are already compressed
        for n in members:
            zf.write(os.path.join(OUT, n), 'Class-8I-Assembly-Posters-PDF/' + n)
    print(zname, os.path.getsize(z) >> 20, 'MB,', len(members), 'PDFs')
