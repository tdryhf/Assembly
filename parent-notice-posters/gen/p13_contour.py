"""13 · Contour lines — a topographic map where elevation is time.
The trail climbs from the Old Norms basin (1950) to the summit (2026)."""
import json
from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
X, Y = xx / 2, yy / 2                     # CSS coordinates

START = (150, 990)
SUMMIT = (1050, 560)

def g(cx, cy, s):
    return np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * s * s))

h = (62 * g(1040, 560, 360) + 22 * g(1060, 555, 120) + 15 * g(420, 640, 190)
     + 9 * g(760, 330, 150) - 12 * g(150, 990, 240)
     + 18 * (fbm(S, 560, 3, 5) - 0.5) + 6 * (fbm(S, 200, 2, 6) - 0.5)
     - 0.018 * np.maximum(Y - 1000, 0))
h = blur(h, 3)
win = np.where(np.hypot(X - 1040, Y - 560) < 220, h, -1e9)
py_, px_ = np.unravel_index(np.argmax(win), win.shape)
SUMMIT = (int(px_ / 2), int(py_ / 2))
hs = h[int(START[1] * 2), int(START[0] * 2)]
hn = h[int(SUMMIT[1] * 2), int(SUMMIT[0] * 2)]
h = 1950 + (h - hs) / (hn - hs) * 76.0     # start = 1950, summit = 2026

gy, gx = np.gradient(h)
grad = np.hypot(gx, gy) + 1e-6

def contour(interval, width):
    f = h / interval
    dist = np.abs(f - np.round(f)) * interval / grad
    a = smoothstep(width / 2 + 0.9, width / 2 - 0.9, dist)
    return a * smoothstep(0.0006, 0.004, grad)

minor = contour(2, 2.2)
index = contour(10, 4.6)
minor = np.maximum(minor - index, 0)

# ---- background: deep navy with hypsometric tint + hillshade
t = np.clip((h - 1950) / 76, -0.4, 1)
bg = ramp((t + 0.4) / 1.4, [(0, '#08141E'), (0.35, '#0C1E2B'), (0.75, '#10293A'), (1, '#173447')])
nx, ny = -gx * 3, -gy * 3
shade = (nx * -0.6 + ny * -0.7 + 1) / np.sqrt(nx * nx + ny * ny + 1)
bg *= (0.9 + 0.14 * np.clip(shade, 0, 1.4))[..., None]
vig = np.hypot((X - 620) / 760, (Y - 820) / 1050)
bg *= (1 - 0.35 * smoothstep(0.6, 1.25, vig))[..., None]

col = ramp(np.clip(t, 0, 1), [(0, '#2F8391'), (0.35, '#7CB8A2'), (0.62, '#E9C46A'), (0.82, '#F4A261'), (1, '#EF6F55')])

# where lines should be quiet: behind the title and the info area
title_m = np.zeros(S, np.float32)
cv2.rectangle(title_m, (100, 160), (2000, 900), 1.0, -1)
title_m = blur(title_m, 60)
info_m = smoothstep(1990, 2140, yy)
quiet = np.clip(1 - 0.7 * title_m, 0, 1) * (1 - 0.86 * info_m)

img = bg.copy()
img = lerp(img, col, (minor * 0.5 * quiet)[..., None])
img = lerp(img, col, (index * 0.95 * quiet)[..., None])

# ---- index labels (years) along the contours
lab_f = font('Azeret Mono', 600, 30)
labels = []
diag = np.array(SUMMIT, float) - np.array(START, float)
perp = np.array([diag[1], -diag[0]]) / np.linalg.norm(diag)  # points up-right of the trail
for L, (ax, ay) in [(1960, (488, 987)), (1970, (327, 652)), (1980, (683, 872)), (1990, (520, 470)),
                    (2000, (852, 783)), (2010, (872, 529)), (2020, (1030, 659))]:
    cand = np.argwhere((np.abs(h - L) < 0.05) & (Y > 420) & (Y < 990) & (X > 90) & (X < 1150))
    if not len(cand):
        continue
    cy, cx = cand[np.argmin((cand[:, 1] / 2 - ax) ** 2 + (cand[:, 0] / 2 - ay) ** 2)]
    ang = np.degrees(np.arctan2(gx[cy, cx], -gy[cy, cx]))  # tangent direction
    ang = -ang
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    txt = str(L)
    tw = int(lab_f.getlength(txt)) + 24
    tile = Image.new('L', (tw, 48), 0)
    ImageDraw.Draw(tile).text((tw / 2, 24), txt, font=lab_f, fill=255, anchor='mm')
    gap = Image.new('L', (tw, 48), 0)
    ImageDraw.Draw(gap).rounded_rectangle((0, 8, tw - 1, 40), 14, fill=255)
    tile = tile.rotate(ang, resample=Image.BICUBIC, expand=True)
    gap = gap.rotate(ang, resample=Image.BICUBIC, expand=True)
    ox, oy = int(cx - tile.width / 2), int(cy - tile.height / 2)
    tm = np.zeros(S, np.float32); gm = np.zeros(S, np.float32)
    tm[oy:oy + tile.height, ox:ox + tile.width] = np.asarray(tile, np.float32) / 255
    gm[oy:oy + gap.height, ox:ox + gap.width] = np.asarray(gap, np.float32) / 255
    img = lerp(img, bg, gm[..., None])
    img = lerp(img, col, (tm * 0.95)[..., None])
    labels.append((L, int(cx / 2), int(cy / 2)))

# ---- the trail: smooth curve through switchbacks, dashed, with a dark halo
ctrl = np.array([START, (300, 965), (360, 870), (300, 790), (420, 735), (560, 760), (650, 690),
                 (600, 610), (700, 560), (830, 600), (930, 640), (SUMMIT[0] - 60, SUMMIT[1] + 20), SUMMIT], float)
def catmull(p, n=40):
    p = np.vstack([p[0], p, p[-1]]); out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for s in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3))
    out.append(p[-2]); return np.array(out)
pts = catmull(ctrl) * 2
seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
halo = np.zeros(S, np.float32); dash = np.zeros(S, np.float32)
for i in range(len(pts) - 1):
    a, b = tuple(np.round(pts[i] * 16).astype(int)), tuple(np.round(pts[i + 1] * 16).astype(int))
    cv2.line(halo, a, b, 1.0, 22, cv2.LINE_AA, 4)
    if (cum[i] % 34) < 21:
        cv2.line(dash, a, b, 1.0, 6, cv2.LINE_AA, 4)
img *= (1 - 0.55 * blur(halo, 6))[..., None]
img = lerp(img, hex2rgb('#FFF4E2')[None, None], dash[..., None])

# waypoint positions (CSS) at even arc-length fractions
wps = []
for fr in (0.16, 0.33, 0.50, 0.67, 0.84):
    k = np.searchsorted(cum, fr * cum[-1]); wps.append((int(pts[k][0] / 2), int(pts[k][1] / 2)))
img += grain(S, 77, 0.7)[..., None] * 0.012
save(img, '13-contour.jpg', 93)
json.dump({'waypoints': wps, 'labels': labels, 'start': START, 'summit': SUMMIT},
          open('/tmp/claude-0/s/257310772208/scratchpad/p13.json', 'w'))
print(wps, labels)
