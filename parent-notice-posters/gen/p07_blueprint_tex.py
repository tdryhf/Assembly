from lib import *
S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# cyanotype paper: uneven Prussian blue with mottling, fibres, folds
m = fbm(S, 600, 5, 71)
c = ramp(np.clip(m * 1.2 - 0.1, 0, 1), [(0, '#0B2F66'), (0.5, '#123F80'), (1, '#1A4C92')])
c *= (1 + 0.035 * (fbm(S, 40, 3, 72)[..., None] - 0.5))
c += grain(S, 73, 0.7)[..., None] * 0.010
# fold creases (sheet was folded in four)
for (axis, pos) in [(0, H / 2), (1, W / 2)]:
    d = (yy - pos) if axis == 0 else (xx - pos)
    crease = np.exp(-(d / 3.0) ** 2) * 0.10 - np.exp(-((d - 6) / 10.0) ** 2) * 0.05
    c += crease[..., None] * np.array([0.6, 0.75, 1.0])
vig = 1 - 0.22 * smoothstep(0.5, 1.3, np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)))
c *= vig[..., None]
save(c, '07-blueprint.jpg', 92)
