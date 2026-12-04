"""Shared helpers for the 8-I parent-notice posters.

Poster = 1240 x 1754 CSS px (A4 ratio). Textures are generated at 2x
(2480 x 3508 px) so the final 2x render is A4 @ 300 dpi.
"""
import os, re, urllib.request, urllib.parse
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, 'tex')
FONTS = os.path.join(ROOT, 'fonts')
W, H = 2480, 3508  # texture size (2x of 1240 x 1754)


# ---------------------------------------------------------------- fonts
def font_path(family, weight=400, italic=False):
    os.makedirs(FONTS, exist_ok=True)
    tag = f"{family.replace(' ', '')}-{weight}{'i' if italic else ''}.ttf"
    p = os.path.join(FONTS, tag)
    if not os.path.exists(p):
        axis = f"ital,wght@{1 if italic else 0},{weight}"
        url = ("https://fonts.googleapis.com/css2?family="
               + urllib.parse.quote(family) + ":" + axis)
        css = urllib.request.urlopen(url).read().decode()
        m = re.search(r"url\((https://[^)]+\.ttf)\)", css)
        if not m:
            raise RuntimeError('no ttf for ' + family)
        with open(p, 'wb') as f:
            f.write(urllib.request.urlopen(m.group(1)).read())
    return p


def font(family, weight=400, size=100, italic=False):
    return ImageFont.truetype(font_path(family, weight, italic), size)


def text_mask(shape, items):
    """items: list of (text, (x, y), PIL font, anchor). Returns float mask 0..1."""
    h, w = shape
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    for it in items:
        txt, xy, f = it[0], it[1], it[2]
        anchor = it[3] if len(it) > 3 else 'la'
        d.text(xy, txt, font=f, fill=255, anchor=anchor)
    return np.asarray(im, np.float32) / 255.0


# ---------------------------------------------------------------- noise
def value_noise(shape, cell, seed=0):
    """Smooth value noise with ~cell px feature size (bicubic upsampled)."""
    h, w = shape
    rng = np.random.default_rng(seed)
    gh, gw = int(np.ceil(h / cell)) + 3, int(np.ceil(w / cell)) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    big = cv2.resize(g, (gw * cell, gh * cell), interpolation=cv2.INTER_CUBIC)
    oy, ox = cell, cell
    return big[oy:oy + h, ox:ox + w]


def fbm(shape, cell, octaves=5, seed=0, gain=0.5, lac=2.0):
    out = np.zeros(shape, np.float32)
    amp, tot, c = 1.0, 0.0, float(cell)
    for o in range(octaves):
        ci = max(2, int(round(c)))
        out += amp * value_noise(shape, ci, seed + o * 101)
        tot += amp
        amp *= gain
        c /= lac
    return out / tot


def grain(shape, seed=0, sigma=0.0):
    rng = np.random.default_rng(seed)
    n = rng.standard_normal(shape).astype(np.float32)
    if sigma > 0:
        n = cv2.GaussianBlur(n, (0, 0), sigma)
        n /= n.std() + 1e-6
    return n


def blur(a, sigma):
    return cv2.GaussianBlur(a, (0, 0), sigma)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hex2rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def lerp(a, b, t):
    return a + (b - a) * t


def ramp(t, stops):
    """t: HxW in 0..1; stops: list of (pos, '#hex'). Returns HxWx3."""
    t = np.clip(t, 0, 1)
    pos = np.array([s[0] for s in stops], np.float32)
    cols = np.stack([hex2rgb(s[1]) for s in stops])
    out = np.empty(t.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, pos, cols[:, c])
    return out


def to8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def save(img, name, quality=93):
    """img float HxWx3 / HxWx4 / HxW in 0..1. .jpg or .png by name."""
    os.makedirs(TEX, exist_ok=True)
    p = os.path.join(TEX, name)
    a = to8(img)
    mode = {2: 'L'}.get(a.ndim, 'RGBA' if a.ndim == 3 and a.shape[2] == 4 else 'RGB')
    im = Image.fromarray(a, mode)
    if name.endswith('.jpg'):
        im.convert('RGB').save(p, quality=quality, subsampling=0, optimize=True)
    else:
        im.save(p, optimize=True)
    print('saved', p, im.size, os.path.getsize(p) // 1024, 'KB')
    return p
