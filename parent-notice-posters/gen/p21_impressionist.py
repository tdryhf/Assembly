"""21 · Impressionist painting — an original dawn meadow painted with thousands of bristle
strokes (colour sampled from a reference scene, oriented along a flow field), lit as impasto.
The painting stops in ragged strokes; the notice sits on raw primed linen below."""
from lib import *

S = (H, W)
rng = np.random.default_rng(21)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
X, Y = xx / 2, yy / 2
HOR = 760          # horizon (CSS)
SUN = (790, 560)

# ---------------------------------------------------------------- reference scene (CSS res)
h, w = 1754, 1240
ry, rx = np.mgrid[0:h, 0:w].astype(np.float32)
sky = ramp(np.clip(ry / HOR, 0, 1), [(0, '#2F3F86'), (0.3, '#5D63A8'), (0.55, '#B08FC0'), (0.75, '#F2A98C'),
                                     (0.9, '#FFC98E'), (1, '#FFE0A0')])
sd = np.hypot(rx - SUN[0], ry - SUN[1])
sky = lerp(sky, hex2rgb('#FFE9B0')[None, None], (np.exp(-sd / 230) * 0.65)[..., None])
sky = lerp(sky, hex2rgb('#FFF6D8')[None, None], smoothstep(78, 70, sd)[..., None])
# clouds: soft pink/violet bands
cl = value_noise((h, w), 120, 4) * 0.6 + value_noise((h, w), 50, 5) * 0.4
band = np.exp(-((ry - 300) / 90) ** 2) + 0.7 * np.exp(-((ry - 470) / 60) ** 2)
sky = lerp(sky, hex2rgb('#E9A5B8')[None, None], (smoothstep(0.5, 0.75, cl) * band * 0.55)[..., None])
ref = sky.copy()
# distant tree line
xs = np.arange(w)
tl = HOR - 30 - 26 * value_noise((1, w), 70, 8)[0] - 40 * np.exp(-((xs - 250) / 140) ** 2) - 28 * np.exp(-((xs - 1050) / 110) ** 2)
trees = ry > tl[None, :]
ref = np.where(trees[..., None], ramp(np.clip((ry - 640) / 160, 0, 1), [(0, '#5E6F93'), (1, '#46606A')]), ref)
# meadow
mead = ry > HOR
mcol = ramp(np.clip((ry - HOR) / 420, 0, 1), [(0, '#8FA36B'), (0.3, '#6F9550'), (0.7, '#4F7E3E'), (1, '#3F6B35')])
mcol = lerp(mcol, hex2rgb('#E8C27A')[None, None], (np.exp(-np.hypot((rx - SUN[0]) / 260, (ry - HOR - 20) / 60)) * 0.5)[..., None])
ref = np.where(mead[..., None], mcol, ref)
ref = cv2.GaussianBlur(ref, (0, 0), 2)

# flow angle (radians)
ang = np.where(ry < HOR - 60, 0.12 * np.sin(rx / 140 + ry / 90) + 0.2 * np.sin(np.arctan2(ry - SUN[1], rx - SUN[0]) * 2) * np.exp(-sd / 260),
               np.where(ry < HOR, 1.2 * np.sin(rx / 7.0 + ry / 5.0), np.pi / 2 - 0.35 + 0.25 * np.sin(rx / 90)))

# painted region mask: up to a ragged lower edge
edge_y = 1085 + 24 * (value_noise((1, w), 40, 9)[0] - 0.5) * 2
painted = ry < edge_y[None, :]

# ---------------------------------------------------------------- painting
canvas = np.zeros(S + (3,), np.float32)
cover = np.zeros(S, np.float32)
height = np.zeros(S, np.float32)
canvas[:] = cv2.resize(cv2.GaussianBlur(ref, (0, 0), 6), (W, H), interpolation=cv2.INTER_CUBIC) * 0.93   # toned underpainting

def jitter(c, amt):
    c = c * rng.uniform(1 - amt, 1 + amt) + rng.normal(0, amt * 0.35, 3)
    return np.clip(c, 0, 1)

def stroke(cx, cy, length, width, a, col, bend=0.0):
    # curved centre-line, in texture px
    n = 6
    t = np.linspace(-0.5, 0.5, n)
    px = cx + np.cos(a) * t * length - np.sin(a) * bend * (t * t - 0.25) * length
    py = cy + np.sin(a) * t * length + np.cos(a) * bend * (t * t - 0.25) * length
    pts = np.stack([px, py], 1)
    nb = max(3, int(width / 3))
    nx_, ny_ = -np.sin(a), np.cos(a)
    for b in range(nb):
        off = (b / (nb - 1) - 0.5) * width * 0.9
        bc = jitter(col, 0.05)
        q = pts + [nx_ * off, ny_ * off]
        # bristles fade in/out at the ends at random
        s0, s1 = int(rng.integers(0, 2)), n - int(rng.integers(0, 2))
        qq = (q[s0:s1] * 16).astype(np.int32)
        cv2.polylines(canvas, [qq], False, tuple(float(v) for v in bc), max(2, int(width / nb * 1.6)), cv2.LINE_AA, 4)
        cv2.polylines(height, [qq], False, float(rng.uniform(0.6, 1.0)), max(2, int(width / nb * 1.2)), cv2.LINE_AA, 4)
    cv2.polylines(cover, [(pts * 16).astype(np.int32)], False, 1.0, int(width), cv2.LINE_AA, 4)

def layer(n, lmin, lmax, wmin, wmax, amt, region=None):
    ys = rng.uniform(0, h, n); xs_ = rng.uniform(-20, w + 20, n)
    order = rng.permutation(n)
    for i in order:
        x, y = xs_[i], ys[i]
        yi, xi = int(np.clip(y, 0, h - 1)), int(np.clip(x, 0, w - 1))
        if not painted[yi, xi]: continue
        if region is not None and not region(x, y): continue
        a = ang[yi, xi] + rng.normal(0, 0.18)
        col = jitter(ref[yi, xi], amt)
        L = rng.uniform(lmin, lmax); Wd = rng.uniform(wmin, wmax)
        stroke(x * 2, y * 2, L * 2, Wd * 2, a, col, rng.normal(0, 0.25))

layer(4200, 50, 110, 14, 22, 0.06)          # block-in
layer(9000, 26, 60, 8, 13, 0.08)            # main strokes
layer(9000, 12, 30, 5, 8, 0.10)             # detail
# sun: dense short warm dabs
for i in range(700):
    r_ = abs(rng.normal(0, 60)); th = rng.uniform(0, 2 * np.pi)
    x, y = SUN[0] + r_ * np.cos(th), SUN[1] + r_ * np.sin(th)
    c = hex2rgb('#FFF3C8') if r_ < 66 else jitter(ref[int(y), int(x)], 0.06)
    stroke(x * 2, y * 2, rng.uniform(10, 22) * 2, rng.uniform(5, 9) * 2, th + np.pi / 2 + rng.normal(0, 0.3), jitter(c, 0.03))
# flowers in the meadow: poppies, yellow, white dabs, denser and bigger toward the front
fl_cols = [hex2rgb('#E2452F'), hex2rgb('#F06A3A'), hex2rgb('#F5C84B'), hex2rgb('#FBF3E2'), hex2rgb('#C76BB0')]
for i in range(1700):
    y = HOR + 10 + (rng.random() ** 0.7) * (1075 - HOR - 10)
    x = rng.uniform(0, w)
    if not painted[int(min(y, h - 1)), int(x)]: continue
    k = (y - HOR) / (1080 - HOR)
    c = fl_cols[rng.choice(5, p=[0.38, 0.14, 0.26, 0.14, 0.08])]
    sz = 2.5 + 6 * k
    stroke(x * 2, y * 2, sz * 2.2, sz * 2, rng.uniform(0, np.pi), jitter(c, 0.08), 0.4)

# ---------------------------------------------------------------- impasto light + raw linen
hb = blur(height, 1.2)
gy, gx = np.gradient(hb)
lit = 1 + 1.1 * (-gx * 0.6 - gy * 0.8)
paint = canvas * np.clip(lit, 0.84, 1.10)[..., None]
# linen
wx = np.sin(xx * 1.9) * 0.5 + 0.5; wy = np.sin(yy * 1.9) * 0.5 + 0.5
weave = 0.5 * wx * (1 - wy) + 0.5 * wy * (1 - wx)
lin = hex2rgb('#EFE8DA')[None, None] * (1 - 0.035 * weave[..., None] - 0.03 * (fbm(S, 8, 2, 3) - 0.5)[..., None]
                                        - 0.02 * (fbm(S, 300, 3, 4) - 0.5)[..., None])
cov = np.clip(blur(cover, 0.6), 0, 1)
edge_tex = np.interp(X[0], np.arange(w), edge_y)
interior = (Y < edge_tex[None, :] - 30).astype(np.float32)
cov = np.maximum(cov, interior)
img = lerp(lin, paint, cov[..., None])
# canvas texture shows through the paint a little
img *= (1 - 0.025 * weave)[..., None]
save(img, '21-impressionist.jpg', 94)
