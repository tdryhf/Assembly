"""sheet.py : contact sheet of graded frames.  python3 tools/sheet.py OUT.png DIR/png [frames...] [--cols N] [--w W]"""
import sys, os
from PIL import Image, ImageDraw
a = [x for x in sys.argv[1:] if not x.startswith('--')]
opt = dict(x[2:].split('=') for x in sys.argv[1:] if x.startswith('--') and '=' in x)
out, d = a[0], a[1]
fr = [int(x) for x in a[2:]] or sorted(int(f[:4]) for f in os.listdir(d) if f.endswith('.png'))
cols = int(opt.get('cols', 2)); W = int(opt.get('w', 640))
ims = [Image.open(os.path.join(d, '%04d.png' % f)).convert('RGB') for f in fr]
H = int(W * ims[0].height / ims[0].width)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * W + (cols - 1) * 4, rows * H + (rows - 1) * 4), (20, 20, 20))
for i, (f, im) in enumerate(zip(fr, ims)):
    x, y = (i % cols) * (W + 4), (i // cols) * (H + 4)
    sheet.paste(im.resize((W, H), Image.LANCZOS), (x, y))
    dr = ImageDraw.Draw(sheet); dr.rectangle((x, y, x + 46, y + 18), fill=(0, 0, 0)); dr.text((x + 4, y + 3), 'f%d' % f, fill=(255, 255, 255))
sheet.save(out); print(out, sheet.size)
