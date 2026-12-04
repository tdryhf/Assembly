"""
finish.py : print and share files from the final poster render.

    python3 poster/finish.py            # reads poster/renders/final/poster.png

Writes, next to this script:
    BUILT-DIFFERENT-poster-A4.png    2480 x 3508, A4 at 300 dpi (the master)
    BUILT-DIFFERENT-poster-A4.jpg    the same, JPEG quality 95 (small enough to send)
    BUILT-DIFFERENT-poster-A4.pdf    A4 page, 300 dpi, for the school printer
    BUILT-DIFFERENT-poster-A3.pdf    A3 page, the same picture at 212 dpi, for a print shop
    BUILT-DIFFERENT-poster-phone.jpg 1080 x 1528, for WhatsApp / the class group
"""
import os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'renders', 'final', 'poster.png')
im = Image.open(src).convert('RGB')
assert im.size == (2480, 3508), 'expected the final 2480 x 3508 render, got %s' % (im.size,)
base = os.path.join(HERE, 'BUILT-DIFFERENT-poster')
im.save(base + '-A4.png', dpi=(300, 300), optimize=True)
im.save(base + '-A4.jpg', quality=95, subsampling=0, dpi=(300, 300))
im.save(base + '-A4.pdf', resolution=300.0, quality=95, subsampling=0, title='BUILT DIFFERENT - Class 8-I Assembly')
im.save(base + '-A3.pdf', resolution=2480 / (297 / 25.4), quality=95, subsampling=0, title='BUILT DIFFERENT - Class 8-I Assembly')
im.resize((1080, 1528), Image.LANCZOS).save(base + '-phone.jpg', quality=92, subsampling=0)
for f in sorted(os.listdir(HERE)):
    if f.startswith('BUILT-DIFFERENT-poster'):
        print('%-36s %6.1f MB' % (f, os.path.getsize(os.path.join(HERE, f)) / 1e6))
