from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(5)

# paper tooth: fine bumpy surface; graphite catches on the peaks
tooth = 0.55 * fbm(S, 7, 3, 1) + 0.45 * (grain(S, 2, 0.9) * 0.18 + 0.5)
tooth = (tooth - tooth.mean()) / tooth.std()
paper = ramp(yy / H, [(0, '#F1EDE4'), (1, '#E9E4D8')])
paper *= (1 + 0.012 * tooth[..., None] + 0.03 * (fbm(S, 400, 3, 3)[..., None] - 0.5))

P = np.zeros(S, np.float32)          # graphite pressure map 0..1

def rot_mask(m, ang, cx, cy):
    M = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
    return cv2.warpAffine(m, M, (W, H))

# ---- old phrases, handwritten, then partly erased
cav = font('Caveat', 600, 140)
phrases = [('Boys don\'t cry.', 200, 380, 4), ('Girls aren\'t good at maths.', 1000, 590, -3),
           ('Only mothers cook.', 170, 790, -2), ('Doctor or engineer. Nothing else.', 520, 1000, 2),
           ('Pink is for girls.', 1480, 300, -5)]
E = np.zeros(S, np.float32)
for i, (t, x, y, a) in enumerate(phrases):
    m = text_mask(S, [(t, (x, y), cav, 'lm')])
    m = rot_mask(m, a, x, y)
    m = cv2.dilate(m, np.ones((2, 2), np.uint8))
    P = np.maximum(P, m * 0.78)
    # eraser pass: an elongated scrubbed patch over most of the phrase
    bb = cv2.boundingRect((m > 0.3).astype(np.uint8))
    bx, by, bw, bh = bb
    cxp, cyp = bx + bw * rng.uniform(0.45, 0.6), by + bh / 2
    e = np.exp(-(((xx - cxp) / (bw * 0.42)) ** 6 + ((yy - cyp) / (bh * 0.9)) ** 4))
    e *= 0.75 + 0.25 * fbm(S, 40, 3, 20 + i)
    E = np.maximum(E, np.clip(e * 1.1, 0, 0.9))

# residue: erased graphite smears into a soft grey haze
smear = cv2.GaussianBlur(P * E, (0, 0), sigmaX=22, sigmaY=6) * 0.5
P = P * (1 - E) + smear

# ---- the title, drawn and hatched in graphite
ant = font('Anton', 400, 600)
tm = text_mask(S, [('CHANGING', (W / 2, 1440), ant, 'mm')])
ant2 = font('Anton', 400, 430)
tm2 = text_mask(S, [('STEREOTYPES', (W / 2, 1925), ant2, 'mm')])
# fit check
title = np.maximum(tm, tm2)

def hatch(angle_deg, spacing, width, jitter, seed):
    a = np.deg2rad(angle_deg)
    u = xx * np.cos(a) + yy * np.sin(a)
    u += jitter * (fbm(S, 300, 2, seed) - 0.5)
    ph = (u % spacing) / spacing
    line = np.exp(-((ph - 0.5) / (width / spacing)) ** 2)
    press = 0.65 + 0.35 * fbm(S, 90, 3, seed + 1)
    return line * press

def streaks(angle, length, seed):
    n = grain(S, seed, 0.7)
    k = np.zeros((length, length), np.float32)
    c = length // 2
    a = np.deg2rad(angle)
    cv2.line(k, (int(c - np.cos(a) * c), int(c - np.sin(a) * c)), (int(c + np.cos(a) * c), int(c + np.sin(a) * c)), 1.0, 1)
    k /= k.sum()
    st = cv2.filter2D(n, -1, k)
    return st / (st.std() + 1e-6)

st = streaks(-58, 41, 61)
fill = np.clip(0.84 + 0.16 * st + 0.10 * (fbm(S, 120, 3, 62) - 0.5), 0, 1)
# sketchy outlines: a few offset, wobbly passes around the letter edges
edge = np.zeros(S, np.float32)
for k, (ox, oy) in enumerate([(0, 0), (2, -2)]):
    tt = np.roll(title, (oy, ox), (0, 1))
    g = cv2.morphologyEx((tt > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
    edge = np.maximum(edge, blur(g, 0.8) * (0.75 + 0.25 * fbm(S, 60, 2, 50 + k)))
P = np.maximum(P, np.clip(title * fill + edge * 0.6, 0, 1))
# a quick pencil underline beneath the title
ul = np.zeros(S, np.float32)
pts = np.stack([np.linspace(330, 1500, 200), 2210 + 10 * np.sin(np.linspace(0, 3.2, 200)) + np.linspace(0, -18, 200)], 1)
cv2.polylines(ul, [np.round(pts * 4).astype(np.int32)], False, 1.0, 7, cv2.LINE_AA, shift=2)
P = np.maximum(P, blur(ul, 0.8) * 0.85)

cv7 = font('Caveat', 700, 210)
om = text_mask(S, [('Old and New', (2150, 2215), cv7, 'rm')])
om = rot_mask(om, 3, 1800, 2215)
P = np.maximum(P, cv2.dilate(om, np.ones((2, 2), np.uint8)) * 0.9)

# ---- graphite on tooth: deposit sits on the peaks -> speckle
dep = np.clip(P * (0.72 + 0.30 * np.tanh(tooth * 0.9)) + P * 0.25 * (tooth > 1.4), 0, 1)
dark = hex2rgb('#2E2F33')
img = paper * (1 - dep[..., None] * 0.92) + dark * dep[..., None] * 0.92
# graphite sheen: a few bright glints on heavy deposits
sheen = (P > 0.6) * (tooth > 1.9) * 0.10
img += sheen[..., None]
# eraser crumbs
for i in range(40):
    cx, cy = rng.uniform(150, 2350), rng.uniform(300, 1200)
    if E[int(cy), int(cx)] < 0.2:
        continue
    r = rng.uniform(4, 9)
    c = np.zeros(S, np.float32)
    cv2.ellipse(c, (int(cx), int(cy)), (int(r * 1.6), int(r)), rng.uniform(0, 180), 0, 360, 1.0, -1, cv2.LINE_AA)
    sh = blur(np.roll(c, (4, 3), (0, 1)), 3)
    img *= (1 - 0.18 * sh)[..., None]
    img = img * (1 - c[..., None]) + c[..., None] * hex2rgb('#DCC8C0') * (0.92 + 0.08 * tooth[..., None] * 0.2)

save(img, '05-graphite.jpg', 93)
