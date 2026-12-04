"""19 · Blurred photos — an out-of-focus, backlit portrait: a person-shaped silhouette against a
warm window glow, shot wide open. ('A stereotype is a blurry picture of a person.')"""
from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
X, Y = xx / 2, yy / 2
rng = np.random.default_rng(19)

# ---- light: warm window glow behind the subject, cool falloff
d = np.hypot((X - 700) / 640, (Y - 600) / 560)
glow = ramp(np.clip(d, 0, 1.6) / 1.6, [(0, '#FFE3C2'), (0.18, '#FFC39A'), (0.36, '#F2876E'), (0.55, '#B4547E'),
                                        (0.75, '#5A3478'), (1, '#1B1A45')])
img = glow.copy()
# cool light leak from the left, warm leak from the right edge
img += (np.exp(-(((X + 60) / 260) ** 2 + ((Y - 420) / 420) ** 2)) * 0.35)[..., None] * hex2rgb('#4F8DFF')[None, None]
img += (np.exp(-(((X - 1300) / 220) ** 2 + ((Y - 900) / 380) ** 2)) * 0.30)[..., None] * hex2rgb('#FF9A3C')[None, None]

# faint out-of-focus lights in the window (behind the subject)
bok = np.zeros(S, np.float32)
for i in range(26):
    cx, cy, r = rng.uniform(80, 1180), rng.uniform(260, 900), rng.uniform(18, 48)
    cv2.circle(bok, (int(cx * 32), int(cy * 32)), int(r * 32), float(rng.uniform(0.25, 0.7)), -1, cv2.LINE_AA, 4)
bok = blur(bok, 3)
img = img + (bok * 0.22)[..., None] * hex2rgb('#FFF1DC')[None, None]

# ---- the subject: head, neck, shoulders (sharp mask, then heavy lens blur)
sil = np.zeros(S, np.float32)
cv2.ellipse(sil, (int(632 * 2), int(560 * 2)), (int(118 * 2), int(150 * 2)), -4, 0, 360, 1.0, -1, cv2.LINE_AA)
cv2.ellipse(sil, (int(628 * 2), int(705 * 2)), (int(62 * 2), int(90 * 2)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)  # neck
ctrl = np.array([[200, 1260], [228, 1060], [270, 950], [350, 880], [470, 835], [575, 800], [632, 790],
                 [690, 800], [795, 835], [915, 880], [995, 950], [1037, 1060], [1065, 1260]], np.float32)
def catmull(p, n=24):
    p = np.vstack([p[0], p, p[-1]]); out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(p[-2]); return np.array(out)
pts = catmull(ctrl) * 2
cv2.fillPoly(sil, [pts.astype(np.int32)], 1.0, cv2.LINE_AA)
sil = cv2.GaussianBlur(sil, (0, 0), 4)
sil_b = blur(sil, 34)                    # out of focus
rim = np.clip(sil_b - blur(np.roll(sil, -14, 1), 34), 0, 1)   # light wrapping the right edge
subject = ramp(np.clip((Y - 380) / 900, 0, 1), [(0, '#2B2048'), (1, '#120F28')])
img = lerp(img, subject, (sil_b * 0.94)[..., None])
img = img + (rim * 1.4)[..., None] * hex2rgb('#FFB27A')[None, None] * 0.6

# ---- calm, dark lower area for the notice
calm = smoothstep(1060, 1200, Y)
img = lerp(img, ramp(np.clip((Y - 1060) / 694, 0, 1), [(0, '#17122D'), (1, '#0D0B1E')]), (calm * 0.9)[..., None])
# filmic curve, halation, vignette, grain
img = 1 - np.exp(-np.clip(img, 0, None) * 1.25); img /= (1 - np.exp(-1.25))
hal = blur(np.clip(img.max(-1) - 0.75, 0, 1), 40)
img += hal[..., None] * hex2rgb('#FF7A4A')[None, None] * 0.25
vig = np.hypot((X - 640) / 860, (Y - 700) / 1050)
img *= (1 - 0.4 * smoothstep(0.5, 1.2, vig))[..., None]
img += grain(S, 19, 0.8)[..., None] * 0.026
save(img, '19-blur.jpg', 93)
