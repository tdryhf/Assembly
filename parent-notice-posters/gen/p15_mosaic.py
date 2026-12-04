"""15 · Pixel mosaic — a generic 'person' pictogram (the stereotype) built from hundreds of
glazed tiles, no two alike. Dark tiled wall everywhere else; quieter tiles behind the notice."""
from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
P = 44            # tile pitch in texture px (22 CSS px)
G = 6             # grout width
rng = np.random.default_rng(15)
nx, ny = W // P + 1, H // P + 1
ci = np.arange(nx)[None, :].repeat(ny, 0); cj = np.arange(ny)[:, None].repeat(nx, 1)
cxs, cys = (ci + 0.5) * P / 2, (cj + 0.5) * P / 2      # tile centres in CSS px

# ---- the pictogram (CSS px)
HX, HY, HR = 930, 455, 120
head = np.hypot(cxs - HX, cys - HY) < HR
# body: a tall half-ellipse 'bust', cut by the wall's lower edge
body = (((cxs - HX) / 290) ** 2 + ((cys - 1110) / 470) ** 2 < 1) & (cys < 1085)
fig = head | body

pal = ['#FF6B57', '#FFB23F', '#FFD84D', '#3CC8B4', '#4C8DF6', '#8E6CF0', '#F276B4', '#7BD66B', '#F49A62',
       '#53B8F0', '#E8505B', '#2FB28A', '#C774E8', '#FF8F3F']
palc = np.stack([hex2rgb(c) for c in pal])
pick = rng.integers(0, len(pal), (ny, nx))
col = palc[pick] * rng.uniform(0.82, 1.12, (ny, nx, 1))
col = np.clip(col + rng.normal(0, 0.025, (ny, nx, 3)), 0, 1)

wall = hex2rgb('#1B1F30')
bgc = wall[None, None] * rng.uniform(0.82, 1.22, (ny, nx, 1)) + rng.normal(0, 0.01, (ny, nx, 3))
# a few scattered coloured tiles drifting away from the figure (individuals in the crowd)
d_fig = np.hypot(cxs - HX, (cys - 700) * 0.8)
stray = (rng.random((ny, nx)) < 0.0 * np.exp(-np.maximum(d_fig - 330, 0) / 190)) & ~fig & (cys < 1060) & ~((cxs < 900) & (cys < 600))
tilec = np.where(fig[..., None] | stray[..., None], col, bgc)
quiet = cys > 1100
tilec = np.where(quiet[..., None], wall[None, None] * rng.uniform(0.9, 1.08, (ny, nx, 1)) * 0.86, tilec)

# ---- render tiles with bevel + glaze (as a function of texture coords, so the lens can reuse it)
WAV = fbm(S, 60, 3, 4); GRT = fbm(S, 12, 2, 5)
def render(xs, ys, sx=None, sy=None):
    ti = np.clip((xs // P).astype(int), 0, nx - 1); tj = np.clip((ys // P).astype(int), 0, ny - 1)
    u, v = xs - ti * P - G / 2, ys - tj * P - G / 2
    T = P - G
    qx, qy = np.abs(u - T / 2) - (T / 2 - 5), np.abs(v - T / 2) - (T / 2 - 5)
    sdf = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - 5
    k = 1.0 if sx is None else 0.35
    inside = smoothstep(0.8 * k, -0.8 * k, sdf)
    edge = np.clip(-sdf, 0, 8) / 8
    gxn, gyn = (u - T / 2) / (T / 2), (v - T / 2) / (T / 2)
    rim = (1 - edge) * (-0.55 * gxn - 0.65 * gyn)
    shade = 1 + 0.32 * rim + 0.06 * (-(gxn + gyn) / 2)
    glaze = np.exp(-((u - T * 0.3) ** 2 + (v - T * 0.28) ** 2) / (2 * (T * 0.22) ** 2)) * 0.10
    surf = tilec[tj, ti] * shade[..., None] + glaze[..., None]
    wx = WAV if sx is None else WAV[sy, sx]
    surf *= (1 + 0.03 * (wx - 0.5))[..., None]
    gr = GRT if sx is None else GRT[sy, sx]
    grout = hex2rgb('#0D0F18')[None, None] * (1 + 0.15 * (gr - 0.5))[..., None]
    return lerp(grout, surf, inside[..., None])

img = render(xx, yy)
# ambient wall light: a soft pool of light on the figure, darker corners
Xc, Yc = xx / 2, yy / 2
pool = np.exp(-((Xc - 900) ** 2 / (2 * 520 ** 2) + (Yc - 640) ** 2 / (2 * 560 ** 2)))
img *= (0.80 + 0.32 * pool)[..., None]

# ---- magnifier: a lens on the left showing a patch of the figure at 3.2x
LC, LR, LT, M = (330, 770), 205, (835, 845), 3.2
d = np.hypot(xx / 2 - LC[0], yy / 2 - LC[1])
m = d < LR + 2
ys_, xs_ = np.nonzero(m)
sx = (LT[0] + (xs_ / 2 - LC[0]) / M) * 2; sy = (LT[1] + (ys_ / 2 - LC[1]) / M) * 2
lens = render(sx.astype(np.float32), sy.astype(np.float32), np.clip(sx.astype(int), 0, W - 1), np.clip(sy.astype(int), 0, H - 1))
lens = lens.reshape(-1, 3)
lens_img = img.copy(); lens_img[ys_, xs_] = lens * 1.12
la = smoothstep(LR * 2 + 1, LR * 2 - 1, d * 2)
# drop shadow under the lens
sh = blur((d < LR + 6).astype(np.float32), 22)
img *= (1 - 0.55 * np.roll(np.roll(sh, 14, 0), 8, 1))[..., None]
img = lerp(img, lens_img, la[..., None])
ring = smoothstep(4.5, 2.5, np.abs(d * 2 - LR * 2))
tring = smoothstep(3.5, 1.5, np.abs(np.hypot(xx / 2 - LT[0], yy / 2 - LT[1]) * 2 - LR / M * 2))
# tangent-ish connector lines from the lens to the target ring
lines = np.zeros(S, np.float32)
vx, vy = LT[0] - LC[0], LT[1] - LC[1]; L_ = np.hypot(vx, vy); nx_, ny_ = -vy / L_, vx / L_
for sgn in (1, -1):
    p0 = (int((LC[0] + sgn * nx_ * LR) * 32), int((LC[1] + sgn * ny_ * LR) * 32))
    p1 = (int((LT[0] + sgn * nx_ * LR / M) * 32), int((LT[1] + sgn * ny_ * LR / M) * 32))
    cv2.line(lines, p0, p1, 1.0, 3, cv2.LINE_AA, 4)
white = hex2rgb('#F5F1E8')[None, None]
img = lerp(img, white, np.maximum(ring, np.maximum(tring * 0.9, lines * 0.55))[..., None])
img += grain(S, 15, 0.6)[..., None] * 0.01
save(img, '15-mosaic.jpg', 94)
print('figure tiles', int(fig.sum()), 'stray', int(stray.sum()))
