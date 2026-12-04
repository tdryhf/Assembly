"""17 · Stippled gradients — two stippled spheres (old in ink-navy, new in vermilion) lit from the
upper left, plus a stippled black-to-white gradient bar. Dots: jittered grid + density test."""
from lib import *

S = (H, W)
rng = np.random.default_rng(17)
PAPER = hex2rgb('#F2EBDD')
NAVY, VERM = hex2rgb('#1C2142'), hex2rgb('#E2492B')
SS = 3                                  # supersampling for crisp dots
canvas = {k: np.zeros((H * SS // 2, W * SS // 2), np.uint8) for k in ('navy', 'verm')}
# work at 1.5x texture res, then resize to texture size

def sphere_density(px, py, cx, cy, r, L=(-0.55, -0.62, 0.56)):
    dx, dy = (px - cx) / r, (py - cy) / r
    d2 = dx * dx + dy * dy
    inside = d2 < 1
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    L = np.array(L) / np.linalg.norm(L)
    lam = np.clip(dx * L[0] + dy * L[1] + nz * L[2], 0, 1)
    dens = (1 - lam) ** 1.25 * 0.95 + 0.02
    # reflected light on the shadow rim
    rim = smoothstep(0.75, 1.0, np.sqrt(d2)) * np.clip(dx * 0.6 + dy * 0.8, 0, 1)
    dens = dens - 0.22 * rim
    return np.where(inside, np.clip(dens, 0, 1), 0.0), inside

def stipple(dens_fn, key, cell=2.5, rad=1.2):
    """cell, rad in CSS px. dens_fn(px, py) -> density for CSS coords."""
    gx = np.arange(0, 1240, cell); gy = np.arange(0, 1754, cell)
    PX, PY = np.meshgrid(gx, gy)
    PX = PX + rng.uniform(0, cell, PX.shape); PY = PY + rng.uniform(0, cell, PY.shape)
    D = dens_fn(PX, PY)
    jj, ii = np.mgrid[0:PX.shape[0], 0:PX.shape[1]]
    ign = np.mod(52.9829189 * np.mod(0.06711056 * ii + 0.00583715 * jj, 1.0), 1.0)   # blue-ish thresholds
    thr = np.mod(ign + rng.uniform(0, 0.15, PX.shape), 1.0)
    keep = thr < D
    c = canvas[key]; k = SS * 8          # CSS -> canvas (1.5x tex = 3x CSS), 16 subpixel
    for x, y in zip(PX[keep].ravel(), PY[keep].ravel()):
        cv2.circle(c, (int(x * SS * 16), int(y * SS * 16)), int(rad * SS * 16 * rng.uniform(0.85, 1.15)), 255, -1, cv2.LINE_AA, 4)
    return int(keep.sum())

A = (470, 640, 300)
B = (780, 790, 290)

def dens_A(px, py):
    d, ins = sphere_density(px, py, *A)
    inB = (px - B[0]) ** 2 + (py - B[1]) ** 2 < (B[2] + 6) ** 2
    # contact shadow of B on A (B sits in front)
    near = np.exp(-np.maximum(np.hypot(px - B[0], py - B[1]) - B[2], 0) / 30) * 0.45
    return np.where(inB, 0, np.clip(d + near * ins, 0, 1))

def dens_B(px, py):
    d, ins = sphere_density(px, py, *B)
    return d

def dens_ground(px, py):
    # soft cast shadows on the 'table' below/right of each sphere
    s1 = np.exp(-(((px - A[0] - 150) / 330) ** 2 + ((py - A[1] - 285) / 46) ** 2) * 2.2)
    s2 = np.exp(-(((px - B[0] - 150) / 320) ** 2 + ((py - B[1] - 280) / 44) ** 2) * 2.2)
    inA = (px - A[0]) ** 2 + (py - A[1]) ** 2 < A[2] ** 2
    inB = (px - B[0]) ** 2 + (py - B[1]) ** 2 < B[2] ** 2
    return np.where(inA | inB, 0, 0.55 * np.maximum(s1 * 0.0, s2))

def dens_bar(px, py):
    inbar = (px > 76) & (px < 1164) & (py > 1098) & (py < 1124)
    t = np.clip((px - 76) / 1088, 0, 1)
    return np.where(inbar, (1 - t) ** 1.15 * 0.98, 0)

n = stipple(dens_A, 'navy')
n += stipple(dens_bar, 'navy', cell=2.3, rad=1.1)
n += stipple(dens_B, 'verm')
print('dots', n)

navy = cv2.resize(canvas['navy'], (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
verm = cv2.resize(canvas['verm'], (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
paper = PAPER[None, None] * (1 + 0.025 * (fbm(S, 200, 4, 3) - 0.5))[..., None]
paper = paper * (1 + 0.012 * grain(S, 5, 0.7))[..., None]
img = lerp(paper, VERM[None, None], (verm * 0.96)[..., None])
img = lerp(img, NAVY[None, None], (navy * 0.96)[..., None])
save(img, '17-stipple.jpg', 94)
