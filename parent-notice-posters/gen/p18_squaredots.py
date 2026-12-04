"""18 · Square-dot grids — a strict grid of small grey squares (the norm). Around one point the
grid lets go: squares turn, grow, drift and take on colour."""
from lib import *

S = (H, W)
rng = np.random.default_rng(18)
BG = hex2rgb('#111214')
SS = 2
cv_img = np.zeros((H * SS, W * SS, 3), np.float32); cv_img[:] = BG
PITCH, BASE = 30, 9.0
F = (858, 742)                           # focal point (CSS)
pal = ['#FF5A36', '#FFB000', '#FFE14D', '#3DDC97', '#2EC4F1', '#4D6CFA', '#B967FF', '#FF5FA2']
palc = np.stack([hex2rgb(c) for c in pal])
NZ = fbm((1754, 1240), 160, 3, 7)

def cyc(a):
    a = (a / (2 * np.pi)) % 1.0 * len(pal)
    i = int(a); f = a - i
    return palc[i] * (1 - f) + palc[(i + 1) % len(pal)] * f

items = []
xs = np.arange(PITCH / 2 + 5, 1240, PITCH); ys = np.arange(PITCH / 2 + 2, 1754, PITCH)
for y in ys:
    for x in xs:
        dx, dy = x - F[0], y - F[1]
        d = np.hypot(dx, dy)
        s = 1 - d / 470 + 0.30 * (NZ[int(y), int(x)] - 0.5)
        t = float(smoothstep(0.02, 0.92, s)) * float(smoothstep(4, 60, d) * 0.6 + 0.4)
        ang = np.arctan2(dy, dx)
        tx, ty = -np.sin(ang), np.cos(ang)              # tangential (swirl) direction
        px, py = x + t * 24 * tx + t * 16 * dx / (d + 1), y + t * 24 * ty + t * 16 * dy / (d + 1)
        size = BASE + 19 * t ** 1.2
        rot = t ** 1.3 * (1.35 + 0.6 * np.sin(ang * 2))
        grey = np.array([0.24, 0.245, 0.26])
        grey = grey * (1 - 0.4 * (smoothstep(400, 300, y) + smoothstep(1050, 1150, y)))
        col = grey * (1 - t) + cyc(ang + t * 1.2) * t
        items.append((t, px, py, size, rot, col))
items.sort(key=lambda it: it[0])
for t, px, py, size, rot, col in items:
    c, s_ = np.cos(rot), np.sin(rot)
    h = size / 2
    corners = np.array([[-h, -h], [h, -h], [h, h], [-h, h]]) @ np.array([[c, s_], [-s_, c]])
    pts = ((corners + [px, py]) * 2 * SS * 16).astype(np.int32)
    cv2.fillConvexPoly(cv_img, pts, tuple(float(v) for v in col), cv2.LINE_AA, 4)
    if t > 0.35:     # soft glow under the bright ones
        pass
img = cv2.resize(cv_img, (W, H), interpolation=cv2.INTER_AREA)
# gentle glow around the colourful cluster
glow = blur(np.clip(img - BG[None, None], 0, 1).max(-1), 40)
img = img + (glow * 0.18)[..., None] * hex2rgb('#6F7BFF')[None, None]
img += grain(S, 18, 0.6)[..., None] * 0.012
save(img, '18-squaredots.jpg', 94)
print(len(items))
