"""20 · Iridescent shapes — a tilted torus, a sphere and a pill, ray-marched (orthographic) and
shaded with a thin-film palette that shifts with viewing angle. Soft violet shadows on a pale wall."""
from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
X, Y = xx / 2, yy / 2

# ---- scene (CSS units)
TC = np.array([705., 668., 0.]); TR, Tr = 250., 96.
SC, SR = np.array([318., 948., 60.]), 124.
S2, S2R = np.array([190., 560., 0.]), 38.
S3, S3R = np.array([1110., 520., 0.]), 26.
CA, CB, CR = np.array([965., 1000., 40.]), np.array([1085., 805., -40.]), 62.

def rot(ax, ay, az):
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx
RT = rot(np.radians(62), np.radians(0), np.radians(-24))
RTi = RT.T

def sdf(p):
    q = (p - TC) @ RTi.T
    t = np.hypot(np.hypot(q[:, 0], q[:, 2]) - TR, q[:, 1]) - Tr
    s = np.linalg.norm(p - SC, axis=1) - SR
    pa, ba = p - CA, CB - CA
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    c = np.linalg.norm(pa - h[:, None] * ba, axis=1) - CR
    s2 = np.linalg.norm(p - S2, axis=1) - S2R
    s3 = np.linalg.norm(p - S3, axis=1) - S3R
    s = np.minimum(s, np.minimum(s2, s3))
    return np.minimum(np.minimum(t, s), c), np.argmin(np.stack([t, s, c]), 0)

# rays: orthographic, +z. Only inside a bounding region.
box = (X > 140) & (X < 1200) & (Y > 330) & (Y < 1150)
iy, ix = np.nonzero(box)
P = np.stack([X[iy, ix], Y[iy, ix], np.full(len(iy), -700.)], 1).astype(np.float64)
alive = np.arange(len(iy)); hit = np.zeros(len(iy), bool); mind = np.full(len(iy), 1e9)
for step in range(140):
    d, _ = sdf(P[alive])
    mind[alive] = np.minimum(mind[alive], d)
    h_ = d < 0.05
    hit[alive[h_]] = True
    P[alive, 2] += d * 0.9
    keep = (~h_) & (P[alive, 2] < 700)
    alive = alive[keep]
    if len(alive) == 0:
        break
print('hits', hit.sum(), 'steps', step)

# normals
e = 0.4
Ph = P[hit]
def grad(p):
    n = np.stack([sdf(p + [e, 0, 0])[0] - sdf(p - [e, 0, 0])[0], sdf(p + [0, e, 0])[0] - sdf(p - [0, e, 0])[0],
                  sdf(p + [0, 0, e])[0] - sdf(p - [0, 0, e])[0]], 1)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
N = grad(Ph)
_, obj = sdf(Ph)
V = np.array([0, 0, -1.0])                    # towards viewer
ndv = np.clip(-(N @ [0, 0, 1.0]), 0, 1)
L = np.array([-0.62, -0.74, -0.26]); L /= np.linalg.norm(L)
diff = np.clip(N @ L, 0, 1)
Hh = (L + V); Hh /= np.linalg.norm(Hh)
spec = np.clip(N @ Hh, 0, 1) ** 220
R_ = np.array([0, 0, 1.0])[None] - 2 * (N @ [0, 0, 1.0])[:, None] * N
env = np.clip(0.5 - 0.5 * R_[:, 1], 0, 1)    # up is bright

pal = ['#FFB3DE', '#D2A8FF', '#93C9FF', '#8FF0E0', '#C8FFB0', '#FFF2A8', '#FFC9A8']
palc = np.stack([hex2rgb(c) for c in pal])
def film(t):
    t = (t % 1.0) * len(pal)
    i = np.floor(t).astype(int); f = (t - i)[:, None]
    return palc[i % len(pal)] * (1 - f) + palc[(i + 1) % len(pal)] * f
fres = (1 - ndv) ** 2.2
NZ = fbm(S, 140, 3, 9)
tt = 1.25 * (1 - ndv) + 0.35 * N[:, 1] + 0.18 * N[:, 0] + np.array([0.0, 0.33, 0.62])[obj] + 0.35 * (NZ[iy[hit], ix[hit]] - 0.5)
col = film(tt)
col = col * (0.82 + 0.22 * diff[:, None])
col = lerp(col, film(tt + 0.5) * np.array([0.62, 0.55, 0.85]), (fres * 0.62)[:, None])          # deeper, shifted colour at rims
col = lerp(col, np.array([1, 1, 1.0]), (env ** 12 * 0.22)[:, None])
col = col + spec[:, None] * 0.85
col = np.clip(col, 0, 1)

# ---- compose
bg = ramp(np.clip(Y / 1754, 0, 1), [(0, '#F3F0F7'), (0.55, '#ECE8F3'), (1, '#E6E2EE')])
bg = bg * (1 + 0.015 * (fbm(S, 300, 3, 2) - 0.5))[..., None]
alpha = np.zeros(S, np.float32)
hy, hx = iy[hit], ix[hit]
alpha[hy, hx] = 1
alpha = cv2.GaussianBlur(alpha, (0, 0), 0.7)
colimg = np.zeros(S + (3,), np.float32); colimg[hy, hx] = col
# fill AA fringe colour by dilating
colimg = np.where(alpha[..., None] > 0, colimg, 0)
dil = cv2.dilate(colimg, np.ones((3, 3), np.uint8))
colimg = np.where((colimg.sum(-1, keepdims=True) == 0), dil, colimg)
sh = blur(np.roll(np.roll((alpha > 0.5).astype(np.float32), 70, 0), 34, 1), 34)
img = bg * (1 - 0.22 * sh)[..., None] + (sh * 0.06)[..., None] * hex2rgb('#8E6CF0')[None, None]
# coloured caustic glow next to each object (light passing through film)
glow = blur(np.roll(np.roll(colimg * (alpha[..., None] > 0.5), 80, 0), 50, 1), 50)
img = img + glow * 0.18
img = lerp(img, colimg, alpha[..., None])
img += grain(S, 20, 0.6)[..., None] * 0.008
save(img, '20-iridescent.jpg', 94)
