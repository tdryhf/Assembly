"""
grade.py : linear multilayer EXR -> finished picture. Runs in BLENDER'S python (OpenImageIO + OCIO):
  "C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" tools/grade.py in.exr out.png [look] [--frame N] [--fast]
Importable: grade_array(rgb, mist, look, frame) -> uint8 HxWx3 (or uint16 with bits=16)

Order: exposure/WB -> depth haze (mist pass) -> lens bloom + warm halation (linear, energy based) -> filmic tone curve
       -> split-tone / contrast / saturation -> vignette -> grain.
"""
import sys, os, json
import numpy as np
import OpenImageIO as oiio

LOOKS = {
    # exposure EV, wb (r,g,b gains), haze colour + amount, bloom, halation, lift/gamma/gain split tone, sat, contrast, vignette, grain
    'then':  dict(ev=0.0, wb=(0.97, 1.0, 1.0), haze=(.085, .105, .098), haze_amt=.85, bloom=.10, hal=.05, thr=1.0,
                  shadow=(-.004, .002, .004), high=(1.03, 1.01, .93), sat=.92, con=1.10, vig=.34, grain=.030),
    'break': dict(ev=0.0, wb=(1.0, 1.0, 1.0), haze=(.10, .09, .07), haze_amt=.8, bloom=.16, hal=.09, thr=1.0,
                  shadow=(-.003, .000, .006), high=(1.05, 1.0, .92), sat=1.02, con=1.10, vig=.30, grain=.026),
    'now':   dict(ev=0.05, wb=(1.03, 1.0, .96), haze=(.95, .72, .46), haze_amt=.55, bloom=.14, hal=.07, thr=1.1,
                  shadow=(.004, .000, .007), high=(1.03, 1.0, .95), sat=1.10, con=1.05, vig=.20, grain=.018),
    'neutral': dict(ev=0.0, wb=(1, 1, 1), haze=(0, 0, 0), haze_amt=0, bloom=.06, hal=.02, thr=1.2,
                  shadow=(0, 0, 0), high=(1, 1, 1), sat=1.0, con=1.0, vig=0, grain=0),
}

def read_exr(path):
    """returns (rgb float32 HxWx3, mist HxW or None)"""
    inp = oiio.ImageInput.open(path)
    if inp is None: raise RuntimeError(oiio.geterror() or path)
    rgb = mist = None; sub = 0
    while inp.seek_subimage(sub, 0):
        spec = inp.spec(); names = list(spec.channelnames)
        px = np.asarray(inp.read_image(sub, 0, 0, spec.nchannels, 'float'), np.float32).reshape(spec.height, spec.width, spec.nchannels)
        part = spec.getattribute('name') or spec.getattribute('oiio:subimagename') or ''
        def find(sfx):
            for i, n in enumerate(names):
                if (part + '.' + n).endswith(sfx) or n.endswith(sfx): return i
            return None
        full = [(part + '.' + n) if part and not n.startswith(part) else n for n in names]
        if rgb is None:
            idx = [next((i for i, n in enumerate(full) if 'Combined' in n and n.rsplit('.', 1)[-1] == ch), None) for ch in 'RGB']
            if all(i is not None for i in idx): rgb = px[:, :, idx].copy()
            elif not any('Combined' in n for n in full) and {'R', 'G', 'B'} <= set(names):
                rgb = px[:, :, [names.index(c) for c in 'RGB']].copy()
        if mist is None:
            i = next((i for i, n in enumerate(full) if 'Mist' in n), None)
            if i is not None: mist = px[:, :, i].copy()
        sub += 1
    inp.close()
    return rgb, mist

def _down(a):
    h, w = a.shape[:2]; a = a[:h // 2 * 2, :w // 2 * 2]
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) * .25

_K = np.array([1, 4, 6, 4, 1], np.float32) / 16
def _blur5(a):
    p = np.pad(a, ((2, 2), (0, 0), (0, 0)), 'edge')
    a = sum(_K[i] * p[i:i + a.shape[0]] for i in range(5))
    p = np.pad(a, ((0, 0), (2, 2), (0, 0)), 'edge')
    return sum(_K[i] * p[:, i:i + a.shape[1]] for i in range(5))

def _up(a, shape):
    h, w = shape[:2]
    y = (np.arange(h) + .5) * a.shape[0] / h - .5; x = (np.arange(w) + .5) * a.shape[1] / w - .5
    y0 = np.clip(np.floor(y).astype(int), 0, a.shape[0] - 1); y1 = np.minimum(y0 + 1, a.shape[0] - 1); fy = np.clip(y - y0, 0, 1)[:, None, None].astype(np.float32)
    x0 = np.clip(np.floor(x).astype(int), 0, a.shape[1] - 1); x1 = np.minimum(x0 + 1, a.shape[1] - 1); fx = np.clip(x - x0, 0, 1)[None, :, None].astype(np.float32)
    r = a[y0] * (1 - fy) + a[y1] * fy
    return r[:, x0] * (1 - fx) + r[:, x1] * fx

def bloom_pyramid(rgb, thr, levels=6):
    lum = rgb.max(2, keepdims=True)
    k = np.clip((lum - thr * .6) / (thr * .8 + 1e-6), 0, 1); k = k * k * (3 - 2 * k)
    src = np.minimum(rgb, 40.0) * k
    pyr = []; a = src
    for i in range(levels):
        if min(a.shape[:2]) < 12: break
        a = _blur5(_down(a)); pyr.append(a)
    return pyr

def tone(x):
    """filmic curve in log space: rich mids, soft toe and shoulder. Keeps saturated paint saturated (per-channel blended with a luminance-preserving version)."""
    def curve(v):
        v = np.maximum(v, 0) * 1.02
        a, b, c, d, e = 2.35, .045, 2.20, .62, .16
        return np.clip((v * (a * v + b)) / (v * (c * v + d) + e), 0, 1)
    pc = curve(x)
    L = np.maximum(x @ np.array([.2627, .6780, .0593], np.float32), 1e-6)[..., None]
    lp = np.clip(x * (curve(L) / L), 0, None)
    over = np.maximum(lp.max(2, keepdims=True), 1.0)
    lp = lp / over + (1 - 1 / over) * .6
    return np.clip(pc * .72 + np.clip(lp, 0, 1) * .28, 0, 1)

def oetf(x):
    x = np.clip(x, 0, 1); return np.where(x <= .0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - .055)

def grade_array(rgb, mist=None, look='neutral', frame=0, bits=8, **over):
    L = dict(LOOKS[look] if isinstance(look, str) else look); L.update(over)
    x = np.nan_to_num(rgb, nan=0, posinf=50, neginf=0).astype(np.float32)
    x = np.maximum(x, 0) * (2.0 ** L['ev']) * np.array(L['wb'], np.float32)
    H, W = x.shape[:2]
    if mist is not None and L['haze_amt'] > 0:
        m = np.clip(mist, 0, 1)[..., None] * L['haze_amt']
        x = x * (1 - m) + np.array(L['haze'], np.float32) * m
    if L['bloom'] > 0:
        pyr = bloom_pyramid(x, L['thr'])
        if pyr:
            wts = [.30, .26, .20, .12, .08, .04][:len(pyr)]
            acc = None
            for p, w in list(zip(pyr, wts))[::-1]:
                acc = p * w if acc is None else _up(acc, p.shape) + p * w
            x = x + _up(acc, x.shape) * L['bloom'] * 2.2
            if L['hal'] > 0:
                h = _up(pyr[min(1, len(pyr) - 1)], x.shape)
                x = x + h * np.array([1.0, .28, .06], np.float32) * L['hal']
    y = oetf(tone(x)).astype(np.float32)
    lum = (y @ np.array([.2126, .7152, .0722], np.float32))[..., None]
    sh = np.clip(1 - lum * 2.2, 0, 1) ** 1.5; hi = np.clip(lum * 1.6 - .6, 0, 1)
    y = y + np.array(L['shadow'], np.float32) * sh
    y = y * (1 + (np.array(L['high'], np.float32) - 1) * hi)
    y = lum + (y - lum) * L['sat']
    if L['con'] != 1:
        piv = .42; y = np.where(y < piv, piv * np.power(np.maximum(y, 0) / piv, L['con']), 1 - (1 - piv) * np.power(np.clip((1 - y) / (1 - piv), 0, None), L['con']))
    if L['vig'] > 0:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r2 = ((xx / W - .5) * 1.0) ** 2 * 3.2 + ((yy / H - .5)) ** 2 * 2.6
        y = y * (1 - L['vig'] * np.clip(r2, 0, 1.4) ** 1.25)[..., None]
    if L['grain'] > 0:
        rng = np.random.default_rng(1000 + frame)
        s = max(1.0, H / 1080 * 1.35); gh, gw = int(H / s) + 2, int(W / s) + 2
        g = rng.standard_normal((gh, gw, 1)).astype(np.float32) * .85 + rng.standard_normal((gh, gw, 3)).astype(np.float32) * .25
        g = _up(g, (H, W)) * 1.35
        l2 = np.clip(lum, 0, 1)
        y = y + g * L['grain'] * (.35 + 1.3 * (1 - l2) * np.sqrt(l2 + .02))
    y = np.clip(y, 0, 1)
    if bits == 16: return (y * 65535 + .5).astype(np.uint16)
    d = np.random.default_rng(frame).random((H, W, 1), np.float32) - .5
    return np.clip(y * 255 + .5 + d * .9, 0, 255).astype(np.uint8)

def write(path, arr):
    spec = oiio.ImageSpec(arr.shape[1], arr.shape[0], 3, 'uint16' if arr.dtype == np.uint16 else 'uint8')
    if path.lower().endswith('.jpg'): spec.attribute('Compression', 'jpeg:93')
    out = oiio.ImageOutput.create(path); out.open(path, spec); out.write_image(arr); out.close()

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    src, dst = a[0], a[1]; look = a[2] if len(a) > 2 else 'neutral'
    rgb, mist = read_exr(src)
    write(dst, grade_array(rgb, mist, look))
    print('graded', dst, rgb.shape, 'mist' if mist is not None else 'no mist', 'mean', rgb.mean().round(4), 'max', rgb.max().round(2))
