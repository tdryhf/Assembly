from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(6)

# one hue (terracotta / rust), many values
SKY_TOP, SKY_LOW = hex2rgb('#F6DCCB'), hex2rgb('#F0C2A6')
img = lerp(SKY_TOP[None, None], SKY_LOW[None, None], smoothstep(0, 1500, yy)[..., None])
# sun + glow
d = np.hypot(xx - 1760, yy - 1060)
img = lerp(img, hex2rgb('#FBEBDD')[None, None], (np.exp(-d / 520) * 0.55)[..., None])
img = lerp(img, hex2rgb('#FFF4EA')[None, None], smoothstep(232, 226, d)[..., None])

def ridge(n, seed, rough):
    r = np.random.default_rng(seed)
    x = np.arange(W, dtype=np.float32)
    y = np.zeros(W, np.float32)
    amp, freq = 1.0, 1.0 / 1400
    for o in range(7):
        ph = r.uniform(0, 1000)
        pts = r.standard_normal(int(W * freq) + 4)
        y += amp * np.interp(x * freq + 1, np.arange(len(pts)), pts)
        amp *= rough; freq *= 2.1
    return y

layers = [  # baseline (tex y), amplitude, colour, roughness
    (1300, 170, '#E7A98A', 0.5),
    (1470, 200, '#DC9070', 0.5),
    (1640, 230, '#CB7553', 0.52),
    (1820, 250, '#B45C3C', 0.55),
    (2010, 260, '#97452A', 0.55),
    (2210, 240, '#76321C', 0.55),
    (2420, 180, '#541F10', 0.5),
]
for i, (base, amp, col, rough) in enumerate(layers):
    prof = base - amp * (ridge(W, 60 + i, rough) * 0.5 + 0.6)
    top = prof[None, :]
    m = smoothstep(top - 1.2, top + 1.2, yy)
    c = hex2rgb(col)[None, None]
    # valley mist: each layer fades lighter towards its foot
    depth = np.clip((yy - (base - amp * 0.35)) / 360, 0, 1)
    mist = lerp(hex2rgb(col), SKY_LOW * 0.55 + hex2rgb(col) * 0.45, 1.0)
    layer = lerp(c, mist[None, None], (smoothstep(0.15, 1.0, depth) * (0.75 if i < 6 else 0.0))[..., None])
    img = lerp(img, layer, m[..., None])

# a few birds, high and small
for (bx, by, s) in [(1880, 640, 1.0), (1990, 600, 0.8), (2070, 668, 0.7)]:
    pts = np.array([[-34, -8], [-14, 0], [0, 8], [14, 0], [34, -8]], np.float32) * s + [bx, by]
    bm = np.zeros(S, np.float32)
    cv2.polylines(bm, [np.round(pts * 4).astype(np.int32)], False, 1.0, 5, cv2.LINE_AA, shift=2)
    img = lerp(img, hex2rgb('#8A3F25')[None, None], (bm * 0.8)[..., None])

img += grain(S, 8, 0.6)[..., None] * 0.012
save(img, '06-landscape.jpg', 93)
