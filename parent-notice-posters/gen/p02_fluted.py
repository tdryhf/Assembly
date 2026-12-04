from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

# ---- the scene behind the glass
t = np.clip((yy / H) * 0.85 + (xx / W) * 0.15, 0, 1)
scene = ramp(t, [(0.0, '#FF7A2F'), (0.28, '#FF3D6E'), (0.55, '#7A2BD6'), (0.78, '#1D2DB8'), (1.0, '#0A0F3D')])

def disc(cx, cy, r, soft=2.0):
    d = np.hypot(xx - cx, yy - cy)
    return smoothstep(r + soft, r - soft, d)

sun = disc(1720, 520, 500)
scene = lerp(scene, ramp(np.clip((yy - 120) / 1040, 0, 1), [(0, '#FFF1D6'), (1, '#FFB35C')]), sun[..., None])
moon = disc(560, 1760, 760)
scene = lerp(scene, ramp(np.clip((yy - 1140) / 1520, 0, 1), [(0, '#2741FF'), (1, '#0C1466')]), moon[..., None] * 0.92)
ring = smoothstep(14, 6, np.abs(np.hypot(xx - 1900, yy - 2350) - 620))
scene = lerp(scene, hex2rgb('#FFD0E4')[None, None], ring[..., None] * 0.9)

f = font('Archivo Black', 400, 560)
tm = text_mask(S, [('NORMAL', (W / 2, 800), f, 'mm')])
scene = lerp(scene, hex2rgb('#0B0B14')[None, None], tm[..., None])
f2 = font('Archivo Black', 400, 300)
tm2 = text_mask(S, [('?', (2150, 1130), f2, 'mm')])
scene = lerp(scene, hex2rgb('#FFF1D6')[None, None], tm2[..., None])

# ---- reeded glass: vertical cylindrical flutes
FW = 84.0
k = np.floor(xx / FW)
u = (xx - k * FW) / FW - 0.5            # -0.5..0.5 across a flute
bend = np.sin(u * np.pi)                # lens profile
scale = 0.42
out = np.empty_like(scene)
for c, ca in enumerate((-0.04, 0.0, 0.04)):   # slight chromatic split
    xs = (k + 0.5) * FW + FW * ((-1.35 + ca) * u + 3.3 * u ** 3) + 12 * np.sin(k * 0.45)
    ys = yy + 0.0
    out[..., c] = cv2.remap(scene[..., c], xs.astype(np.float32), ys.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

out = cv2.GaussianBlur(out, (0, 0), sigmaX=2.2, sigmaY=2.6)
# flute shading: soft highlight on the left shoulder, shadow on the right, dark seam
hl = np.exp(-((u + 0.26) / 0.09) ** 2) * 0.22
spec = np.exp(-((u + 0.33) / 0.025) ** 2) * 0.35
sh = smoothstep(0.05, 0.5, u) * 0.22
seam = np.exp(-((np.abs(u) - 0.5) / 0.03) ** 2) * 0.35
glass = out * (1 - sh - seam)[..., None] + (hl + spec)[..., None] * np.array([1, 0.97, 0.95])[None, None]
# big soft reflection sweeping across the pane
sweep = np.exp(-(((xx * 0.55 + yy * 0.45) - 2300) / 380) ** 2) * 0.10
glass = glass + sweep[..., None]
glass = glass + grain(S, 3)[..., None] * 0.012
save(glass, '02-fluted.jpg', 93)
