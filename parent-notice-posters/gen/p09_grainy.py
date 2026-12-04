from lib import *
S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# organic warp so blobs are not perfect circles
wx = (fbm(S, 900, 3, 91) - 0.5) * 520
wy = (fbm(S, 900, 3, 92) - 0.5) * 520
X, Y = xx + wx, yy + wy
blobs = [  # x, y, radius, colour, weight
    (560, 520, 900, '#FF5A36', 1.2),
    (1900, 380, 820, '#FF4FA3', 1.1),
    (1500, 1250, 950, '#7A5CFF', 1.2),
    (300, 1500, 800, '#FFB547', 0.9),
    (2200, 1700, 700, '#3EC6FF', 0.8),
    (1240, 3300, 1500, '#0A0824', 2.0),
    (900, 2350, 900, '#25166B', 1.0),
]
acc = np.zeros(S + (3,), np.float32); wsum = np.zeros(S, np.float32)
for (bx, by, r, col, w) in blobs:
    g = (w * np.exp(-((X - bx) ** 2 + (Y - by) ** 2) / (2 * r * r))) ** 2.4
    acc += g[..., None] * hex2rgb(col)[None, None]
    wsum += g
img = acc / (wsum[..., None] + 1e-6)
# keep it saturated: push away from grey
lum = img.mean(-1, keepdims=True)
img = np.clip(lum + (img - lum) * 1.18, 0, 1)
# brighten the glow a little where colour blobs overlap
# heavy film grain (luma) + a touch of chroma grain
g1 = grain(S, 93)
img += g1[..., None] * 0.055
img += grain(S, 94)[..., None] * np.array([0.012, 0.0, 0.016])
save(img, '09-grainy.jpg', 94)
