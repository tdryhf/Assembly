from lib import *

INK, PAPER = hex2rgb('#2433E8'), hex2rgb('#F3F1E8')
PX = 4  # texture px per 1-bit pixel (= 2 CSS px)

def atkinson(g):
    g = g.astype(np.float32).copy()
    h, w = g.shape
    out = np.zeros_like(g)
    for y in range(h):
        for x in range(w):
            old = g[y, x]; new = 1.0 if old > 0.5 else 0.0
            out[y, x] = new; err = (old - new) / 8
            for dx, dy in ((1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h:
                    g[yy, xx] += err
    return out

# ---- the scene (grayscale, 1 = paper, 0 = ink), 557 x 425 pixels
w, h = 557, 425
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
hor = 250
sky = 0.35 + 0.6 * (yy / hor) ** 1.3                     # darker at the top
sun_c = (w * 0.5, hor - 34)
d = np.hypot(xx - sun_c[0], yy - sun_c[1])
ang = np.arctan2(yy - sun_c[1], xx - sun_c[0])
rays = 0.5 + 0.5 * np.sign(np.sin(ang * 18))
sky = np.where(yy < hor, sky + 0.10 * rays * smoothstep(400, 90, d), sky)
sky = np.maximum(sky, smoothstep(96, 92, d) * 1.0)       # the sun disc
sky += 0.35 * np.exp(-d / 70)
# soft clouds
cl = value_noise((h, w), 40, 3) * 0.6 + value_noise((h, w), 14, 4) * 0.4
sky = np.where(yy < hor - 40, sky + 0.16 * smoothstep(0.64, 0.8, cl) * (yy < 170), sky)
# hills
rng = np.random.default_rng(3)
xs = np.arange(w)
hill1 = hor - 18 - 30 * np.exp(-((xs - 80) / 120) ** 2) - 22 * np.exp(-((xs - 470) / 90) ** 2)
hill2 = hor + 6 - 12 * np.sin(xs / 37.0)
img = sky.copy()
img = np.where(yy > hill1[None, :], 0.30 + 0.25 * (yy - hill1[None, :]) / 60, img)
# sea with sun glitter
sea = yy > hor + 8
glit = (np.abs(xx - sun_c[0]) < (60 + (yy - hor) * 0.9)) * (np.sin(yy * 1.7 + np.sin(xx * 0.3) * 2) > 0.2)
seav = 0.22 + 0.35 * ((yy - hor) / (h - hor)) + 0.55 * glit * np.exp(-np.abs(xx - sun_c[0]) / np.maximum(50 + (yy - hor), 1))
img = np.where(sea, seav, img)
# birds
for (bx, by) in [(150, 90), (172, 78), (190, 98)]:
    for k in range(-6, 7):
        yb = by + abs(k) * -0.6 + 3
        img[int(yb), bx + k] = 0.0
bits = atkinson(np.clip(img, 0, 1))

# ---- whole poster: paper + sparse desktop pattern + the dithered window content
W2, H2 = W // PX, H // PX          # 620 x 877 in 1-bit pixels
canvas = np.ones((H2, W2), np.float32)
pat = ((np.arange(H2)[:, None] % 4 == 0) & (np.arange(W2)[None, :] % 4 == 0))
pat |= ((np.arange(H2)[:, None] % 4 == 2) & (np.arange(W2)[None, :] % 4 == 2))
canvas[pat] = 0
# content rect of window A in CSS px: x 63..1177, y 151..1001 -> 1-bit px /2
x0, y0 = 63 // 2 + 0, 151 // 2 + 0
canvas[y0:y0 + h, x0:x0 + w] = bits
big = np.kron(canvas, np.ones((PX, PX), np.float32))[:H, :W]
rgb = PAPER[None, None] * big[..., None] + INK[None, None] * (1 - big[..., None])
save(rgb, '11-dither.png')
