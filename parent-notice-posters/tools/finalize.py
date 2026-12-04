"""Turn the 2x PNG renders into the deliverables:
  renders/NN-name.png  ->  final/NN-name.jpg   (2480 x 3508 = A4 at 300 dpi, JPEG q95)
  all pages            ->  final/Class-8I-Assembly-Parent-Notice-Posters.pdf  (A4, one poster per page)
  contact sheet        ->  final/00-overview.jpg
Run after:  node tools/render.mjs --full
"""
import glob, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'final')
os.makedirs(OUT, exist_ok=True)
pngs = sorted(glob.glob(os.path.join(ROOT, 'renders', '[0-9][0-9]-*.png')))
pages = []
for p in pngs:
    im = Image.open(p).convert('RGB')
    assert im.size == (2480, 3508), (p, im.size)
    j = os.path.join(OUT, os.path.basename(p)[:-4] + '.jpg')
    im.save(j, 'JPEG', quality=95, subsampling=0, dpi=(300, 300), optimize=True)
    pages.append(j)
    print('jpg', os.path.basename(j), os.path.getsize(j) // 1024, 'KB')

# PDF: A4 pages (595.28 x 841.89 pt) at 300 dpi
imgs = [Image.open(j) for j in pages]
pdf = os.path.join(OUT, 'Class-8I-Assembly-Parent-Notice-Posters.pdf')
imgs[0].save(pdf, 'PDF', save_all=True, append_images=imgs[1:], resolution=300.0, quality=92,
             title='Class 8-I Assembly - Changing Stereotypes: Old and New - Parent notice posters',
             author='Class 8-I')
print('pdf', os.path.getsize(pdf) // (1024 * 1024), 'MB,', len(imgs), 'pages')

# overview contact sheet
cols, tw = 6, 400
th = round(tw * 3508 / 2480)
rows = -(-len(pages) // cols)
pad = 16
sheet = Image.new('RGB', (cols * (tw + pad) + pad, rows * (th + pad) + pad), (34, 34, 38))
for k, j in enumerate(pages):
    t = Image.open(j).resize((tw, th), Image.LANCZOS)
    sheet.paste(t, (pad + (k % cols) * (tw + pad), pad + (k // cols) * (th + pad)))
sheet.save(os.path.join(OUT, '00-overview.jpg'), quality=90)
print('overview', sheet.size)
