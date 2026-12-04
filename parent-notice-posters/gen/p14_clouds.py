"""14 · Cloud sky — a cumulus tower rising out of a sea of clouds, lit from the upper right.
Each cloud is a fractal heap of puffs merged into one height field (metaball style), then lit
from that field's normals, so it reads as one billowing body rather than separate balls."""
from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
X, Y = xx / 2, yy / 2                      # CSS coordinates

# ---- sky
sky = ramp(np.clip(Y / 1100, 0, 1), [(0, '#1B4787'), (0.35, '#3170B5'), (0.72, '#73A8DB'), (1, '#B2D1EC')])
sun = np.exp(-np.hypot(X - 1230, Y - 160) / 360)
sky = lerp(sky, hex2rgb('#FFF1DC')[None, None], (0.5 * sun)[..., None])
img = sky.copy()

EDGE = fbm(S, 22, 4, 3)
EDGE2 = fbm(S, 80, 3, 4)
DETAIL = fbm(S, 30, 3, 5)
L = np.array([0.58, -0.66, 0.48]); L /= np.linalg.norm(L)

def children(p, k, scale, rng, spread=np.pi * 0.62):
    out = []
    x, y, r = p
    for i in range(k):
        a = -np.pi / 2 + rng.uniform(-spread, spread)          # mostly upward / outward
        d = r * rng.uniform(0.62, 0.88)
        out.append((x + np.cos(a) * d, y + np.sin(a) * d, r * scale * rng.uniform(0.8, 1.2)))
    return out

def heap(lobes, seed, k1=7, k2=5, k3=0):
    rng = np.random.default_rng(seed)
    l1 = [c for p in lobes for c in children(p, k1, 0.42, rng)]
    l2 = [c for p in l1 for c in children(p, k2, 0.45, rng)]
    l3 = [c for p in l2 for c in children(p, k3, 0.45, rng)] if k3 else []
    return lobes + l1 + l2 + l3

def field(items, base_cut=None):
    A = np.zeros(S, np.float32); Hf = np.zeros(S, np.float32)
    for cx, cy, r in items:
        cx, cy, r = cx * 2, cy * 2, r * 2
        x0, x1 = int(max(cx - 1.25 * r, 0)), int(min(cx + 1.25 * r, W))
        y0, y1 = int(max(cy - 1.25 * r, 0)), int(min(cy + 1.25 * r, H))
        if x1 <= x0 or y1 <= y0:
            continue
        dx = (xx[y0:y1, x0:x1] - cx) / r; dy = (yy[y0:y1, x0:x1] - cy) / r
        e = (EDGE[y0:y1, x0:x1] - 0.5) * 0.34 + (EDGE2[y0:y1, x0:x1] - 0.5) * 0.2
        d0 = np.sqrt(dx * dx + dy * dy)
        d = d0 * (1 + e)
        h = r * np.sqrt(np.clip(1 - d0 * d0, 0, 1))
        a = smoothstep(1.0, 0.88, d)
        A[y0:y1, x0:x1] = np.maximum(A[y0:y1, x0:x1], a)
        Hf[y0:y1, x0:x1] += (h / 100) ** 10
    Hf = Hf ** 0.1 * 100                       # smooth union of the puffs
    if base_cut is not None:
        cut = smoothstep(base_cut * 2 + 10, base_cut * 2 - 50, yy)
        A *= cut
    return A, Hf

def shade(A, Hf, top, base, pal, soft=7, hfk=0.34):
    hb = blur(Hf, soft) + 0.8 * (DETAIL - 0.5)
    gy, gx = np.gradient(hb)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lam = np.clip(n @ L, 0, 1)
    hf = np.clip((Y - top) / (base - top), 0, 1)
    ao = smoothstep(0, 60, blur(Hf, 30))              # thick interior a touch darker
    b = 0.28 + 0.84 * lam - hfk * hf ** 1.3 - 0.05 * ao
    b = blur(np.clip(b, 0, 1), 1.0)
    # stylised: three soft-edged tones, each with a gentle internal gradient
    t1 = smoothstep(0.40, 0.47, b); t2 = smoothstep(0.66, 0.73, b); t3 = smoothstep(0.88, 0.97, b)
    sh = lerp(hex2rgb(pal[0])[None, None], hex2rgb(pal[1])[None, None], (b / 0.45)[..., None].clip(0, 1))
    md = lerp(hex2rgb(pal[1])[None, None], hex2rgb(pal[2])[None, None], ((b - 0.45) / 0.25)[..., None].clip(0, 1))
    col = lerp(sh, md, t1[..., None])
    col = lerp(col, hex2rgb('#FFFFFF')[None, None], t2[..., None])
    return lerp(col, hex2rgb(pal[3])[None, None], (t3 * 0.55)[..., None])

PAL_NEAR = ('#7E93C2', '#A9BCE2', '#DCE6F5', '#FFF1DF')
PAL_FAR = ('#93A8D0', '#B5C6E6', '#E1E9F6', '#FFF3E6')

# distant cumulus, left
far_lobes = [(110, 900, 150), (260, 930, 120), (170, 770, 115), (60, 760, 100), (230, 690, 80), (360, 960, 80)]
A1, H1 = field(heap(far_lobes, 1), base_cut=1010)
c1 = lerp(shade(A1, H1, 640, 1010, PAL_FAR), sky, 0.16)
img = lerp(img, c1, A1[..., None])

# the tower, right
tow = [(1010, 980, 200), (840, 1000, 150), (1190, 970, 170), (980, 845, 170), (1120, 825, 150), (900, 875, 110), (1040, 685, 140), (1150, 655, 110), (960, 715, 100), (1070, 555, 100), (1130, 525, 70), (1000, 575, 70)]
A2, H2 = field(heap(tow, 2), base_cut=1080)
c2 = shade(A2, H2, 480, 1080, PAL_NEAR)
img = lerp(img, c2, A2[..., None])

# the sea of clouds
sea_top = 1015
rng = np.random.default_rng(9)
lobes = []
for i in range(34):
    t = rng.random()
    lobes.append((rng.uniform(-80, 1320), sea_top + 40 + t * 170 + rng.normal(0, 8), 50 + t * 110 + rng.uniform(-10, 20)))
lobes.sort(key=lambda p: p[1])
A3, H3 = field(heap(lobes, 3, k1=6, k2=4))
base_fill = ramp(np.clip((Y - sea_top) / 739, 0, 1), [(0, '#EAF0F7'), (0.45, '#F3F2F1'), (1, '#F8ECE1')])
c3 = shade(A3, H3, sea_top - 40, sea_top + 300, ('#93A8D2', '#B9CAE8', '#E3EBF7', '#FFF2E3'), soft=7, hfk=0.12)
fill_m = smoothstep(sea_top + 60, sea_top + 200, Y)
A3 = np.maximum(A3, fill_m)
c3 = lerp(c3, base_fill, (smoothstep(sea_top + 40, sea_top + 260, Y) * 0.88)[..., None])
img = lerp(img, c3, A3[..., None])
img = lerp(img, base_fill, (smoothstep(1110, 1210, Y) * 0.6)[..., None])

# soft high cirrus: noise stretched sideways, then tilted
cir = fbm((H // 2, W // 12), 9, 4, 51)
cir = cv2.resize(cir, (W, H), interpolation=cv2.INTER_CUBIC)
cir = cv2.warpAffine(cir, cv2.getRotationMatrix2D((W / 2, H / 2), -10, 1.0), (W, H), borderMode=cv2.BORDER_REFLECT)
cm = smoothstep(0.62, 0.80, cir) * smoothstep(560, 900, X) * smoothstep(300, 120, np.abs(Y - 300))
img = lerp(img, hex2rgb('#EEF3FA')[None, None], (cm * 0.32 * (1 - A2))[..., None])

img += grain(S, 61, 0.6)[..., None] * 0.008
save(img, '14-clouds.jpg', 93)
