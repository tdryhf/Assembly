from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def drop(cx, cy, amp, front, width, lam0, centre=0.35):
    r = np.hypot(xx - cx, yy - cy)
    lam = lam0 + 0.045 * r
    phase = 2 * np.pi * r / lam
    d = r - front
    env = np.where(d > 0, np.exp(-(d / (0.45 * width)) ** 2), np.exp(-(d / width) ** 2)) + centre * np.exp(-r / 140)
    w = np.sin(phase)
    w = np.sign(w) * np.abs(w) ** 0.7 - 0.15 * np.cos(2 * phase)
    return amp * w * env / np.sqrt(1 + r / 400)

h = drop(1240, 660, 8.0, 820, 520, 58)
h += drop(1900, 1480, 3.2, 300, 260, 46, 0.2)
# gentle wind texture everywhere
h += 0.45 * (fbm(S, 180, 4, 7) - 0.5) + 0.22 * (fbm(S, 22, 2, 9) - 0.5)

gy, gx = np.gradient(blur(h, 1.2))
k = 2.2
nx, ny, nz = -gx * k, -gy * k, np.ones_like(h)
nl = np.sqrt(nx * nx + ny * ny + nz * nz); nx /= nl; ny /= nl; nz /= nl

# deep water colour (darker towards the bottom)
base = ramp(yy / H, [(0, '#0B4C5C'), (0.45, '#06323F'), (1, '#021820')])
# sky reflection: tilting towards the top reflects bright sky
sky = ramp(np.clip(0.40 - 2.0 * ny + 0.5 * nx, 0, 1), [(0, '#010E15'), (0.45, '#0A4351'), (0.75, '#3A97A0'), (1, '#BFE6DF')])
fres = np.clip(0.18 + 2.6 * np.hypot(nx, ny), 0, 1)
img = lerp(base, sky, (0.42 * fres)[..., None])
# specular glints from a low light, top-left
L = np.array([-0.35, -0.75, 0.56]); L /= np.linalg.norm(L)
V = np.array([0, 0, 1.0]); Hh = L + V; Hh /= np.linalg.norm(Hh)
nh = np.clip(nx * Hh[0] + ny * Hh[1] + nz * Hh[2], 0, 1)
spec = nh ** 140
img += (spec * 1.25)[..., None] * hex2rgb('#FFE2AE')[None, None]
# soft caustic-ish brightening along ring crests
crest = np.clip(blur(-(np.gradient(gx, axis=1) + np.gradient(gy, axis=0)), 2.0) * 25, 0, 1)
img += (crest * 0.10)[..., None] * hex2rgb('#9FE3E0')[None, None]
vig = 1 - 0.35 * smoothstep(0.6, 1.3, np.hypot((xx - W / 2) / (W / 2), (yy - H * 0.4) / (H * 0.7)))
img *= vig[..., None]
img += grain(S, 4)[..., None] * 0.008
save(img, '04-ripples.jpg', 93)
