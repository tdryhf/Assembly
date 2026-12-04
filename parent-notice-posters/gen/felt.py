"""Felt appliqué toolkit: fibrous felt, cut pieces with fuzzy edges, stitches."""
import numpy as np, cv2
from skimage import measure
from lib import *


def fibers(shape, density=1 / 38, seed=0, lmin=6, lmax=20):
    h, w = shape
    rng = np.random.default_rng(seed)
    n = int(h * w * density)
    light = np.zeros(shape, np.float32)
    dark = np.zeros(shape, np.float32)
    x = rng.integers(0, w, n); y = rng.integers(0, h, n)
    L = rng.uniform(lmin, lmax, n); a = rng.uniform(0, np.pi, n)
    curl = rng.uniform(-0.25, 0.25, n)
    dx = (np.cos(a) * L).astype(int); dy = (np.sin(a) * L).astype(int)
    mx = (np.cos(a + curl) * L * 0.5).astype(int); my = (np.sin(a + curl) * L * 0.5).astype(int)
    side = rng.random(n) < 0.5
    for i in range(n):
        tgt = light if side[i] else dark
        p0 = (int(x[i]), int(y[i])); p1 = (int(x[i] + mx[i]), int(y[i] + my[i])); p2 = (int(x[i] + dx[i]), int(y[i] + dy[i]))
        cv2.line(tgt, p0, p1, 1.0, 1, cv2.LINE_AA)
        cv2.line(tgt, p1, p2, 1.0, 1, cv2.LINE_AA)
    return light, dark


class Felt:
    def __init__(self, shape, seed=0):
        self.shape = shape
        h, w = shape
        self.lf, self.df = fibers(shape, seed=seed, lmin=5, lmax=14)
        fib = blur(self.lf - self.df, 0.6)
        n1 = grain(shape, seed + 1, 0.8)
        n2 = grain(shape, seed + 2, 2.6)
        mott = fbm(shape, 180, 4, seed + 3) - 0.5
        self.tex = 0.55 * fib + 0.12 * n1 + 0.10 * n2 + 0.9 * mott
        self.fuzz = blur(self.lf, 0.5)

    def colour(self, hexcol, amount=1.0):
        c = hex2rgb(hexcol)
        t = self.tex[..., None]
        out = c * (1 + 0.16 * amount * t)
        # light fuzz catches light a bit
        out = out + 0.06 * amount * self.fuzz[..., None] * (1 - c * 0.5)
        return np.clip(out, 0, 1)


def sdf_of(mask):
    m = (mask > 0.5).astype(np.uint8)
    din = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    dout = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    return (din - dout).astype(np.float32)


def place(local, cx, cy, ang, shape):
    """Rotate local mask (h,w) about its centre by ang degrees, centre at (cx,cy) in global."""
    h, w = local.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    M[0, 2] += cx - w / 2
    M[1, 2] += cy - h / 2
    return cv2.warpAffine(local, M, (shape[1], shape[0]), flags=cv2.INTER_LINEAR)


def jitter_text(txt, f, seed=0, rot=3.0, dy=8, track=0):
    """Per-letter hand-cut text mask. Returns local mask."""
    rng = np.random.default_rng(seed)
    asc, desc = f.getmetrics()
    total = int(sum(f.getlength(c) for c in txt) + track * (len(txt) - 1)) + 200
    hh = asc + desc + 200
    out = np.zeros((hh, total), np.float32)
    x = 100
    for c in txt:
        adv = f.getlength(c)
        if c.strip():
            m = text_mask((hh, int(adv) + 200), [(c, (100, 100), f)])
            M = cv2.getRotationMatrix2D((100 + adv / 2, 100 + asc * 0.6), rng.uniform(-rot, rot), 1.0)
            M[1, 2] += rng.uniform(-dy, dy)
            m = cv2.warpAffine(m, M, (m.shape[1], m.shape[0]))
            xi = int(x) - 100
            sl = out[:, max(0, xi):xi + m.shape[1]]
            sl[:] = np.maximum(sl, m[:, :sl.shape[1]] if xi >= 0 else m[:, -xi:-xi + sl.shape[1]])
        x += adv + track
    return out


def lay(canvas, felt, mask, hexcol, seed=0, shadow=1.0, edge=1.0, lift=1.0, amount=1.0):
    """Composite a felt piece (mask 0..1, global) onto canvas (HxWx3), in place."""
    sd = sdf_of(mask)
    en = (fbm(mask.shape, 9, 3, seed + 7) - 0.5) * 5.0 * edge
    s2 = sd + en
    alpha = smoothstep(-1.2, 1.2, s2)
    # stray fibres poking out of the cut edge
    stray = felt.fuzz * smoothstep(-9, -1, s2) * (1 - alpha) * 0.85 * edge
    alpha = np.clip(alpha + stray, 0, 1)
    # shadows on what is below
    a0 = smoothstep(-1, 1, s2)
    sh1 = blur(np.roll(a0, (int(16 * lift), int(10 * lift)), (0, 1)), 14 * lift)
    sh2 = blur(np.roll(a0, (4, 2), (0, 1)), 3)
    dark = 1 - shadow * (0.38 * sh1 + 0.30 * sh2)
    canvas *= dark[..., None]
    # thickness / rounded edge shading, light from top-left
    hgt = smoothstep(-2, 16, sd)
    hb = blur(hgt, 3)
    gy, gx = np.gradient(hb)
    lam = 1 + 9.0 * (0.55 * gx + 0.83 * gy)
    shade = np.clip(lam, 0.72, 1.25) * (0.86 + 0.14 * hgt)
    col = felt.colour(hexcol, amount) * shade[..., None]
    canvas[:] = canvas * (1 - alpha[..., None]) + col * alpha[..., None]
    return sd


def stitch(canvas, sd, inset, thread='#F4EADB', dash=26, gap=16, width=7, frac=(0.0, 1.0), seed=0, holes_after=True):
    """Running stitch along the contour sd == inset. frac: portion of each contour stitched."""
    h, w = sd.shape
    tm = np.zeros((h, w), np.float32)
    holes = np.zeros((h, w), np.float32)
    cs = measure.find_contours(sd, inset)
    for c in cs:
        if len(c) < 30:
            continue
        seg = np.diff(c, axis=0)
        sl = np.concatenate([[0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
        Ltot = sl[-1]
        per = dash + gap
        k = 0
        while (k * per + dash) < Ltot:
            s0, s1 = k * per, k * per + dash
            f0 = s0 / Ltot
            i0, i1 = np.searchsorted(sl, s0), np.searchsorted(sl, s1)
            pts = c[i0:i1 + 1][:, ::-1]
            p_start = c[min(i0, len(c) - 1)][::-1]; p_end = c[min(i1, len(c) - 1)][::-1]
            if frac[0] <= f0 <= frac[1] and len(pts) > 1:
                cv2.polylines(tm, [np.round(pts * 4).astype(np.int32)], False, 1.0, width, cv2.LINE_AA, shift=2)
            elif holes_after:
                for p in (p_start, p_end):
                    cv2.circle(holes, (int(p[0]), int(p[1])), 3, 1.0, -1, cv2.LINE_AA)
            k += 1
    # holes (needle punctures) where stitches are missing
    canvas *= (1 - 0.45 * blur(holes, 1.0))[..., None]
    # thread shadow + body + highlight
    sh = blur(np.roll(tm, (4, 3), (0, 1)), 2.5)
    canvas *= (1 - 0.5 * sh)[..., None]
    body = blur(tm, 0.6)
    core = blur(cv2.erode(tm, np.ones((3, 3), np.uint8)), 1.2)
    twist = 0.9 + 0.1 * np.sin(np.arange(w)[None, :] * 0.9 + np.arange(h)[:, None] * 0.9)
    col = hex2rgb(thread)[None, None, :] * (0.78 + 0.22 * core[..., None]) * twist[..., None]
    canvas[:] = canvas * (1 - body[..., None]) + col * body[..., None]
    return tm


def thread_curve(canvas, pts, thread='#F4EADB', width=7):
    h, w = canvas.shape[:2]
    tm = np.zeros((h, w), np.float32)
    cv2.polylines(tm, [np.round(np.array(pts) * 4).astype(np.int32)], False, 1.0, width, cv2.LINE_AA, shift=2)
    sh = blur(np.roll(tm, (10, 6), (0, 1)), 5)
    canvas *= (1 - 0.45 * sh)[..., None]
    body = blur(tm, 0.6)
    core = blur(cv2.erode(tm, np.ones((3, 3), np.uint8)), 1.2)
    col = hex2rgb(thread)[None, None, :] * (0.78 + 0.22 * core[..., None])
    canvas[:] = canvas * (1 - body[..., None]) + col * body[..., None]


def bezier(p0, p1, p2, p3, n=200):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
