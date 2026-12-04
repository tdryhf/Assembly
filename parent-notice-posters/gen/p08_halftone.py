from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
PINK, BLUE = hex2rgb('#FF48B0'), hex2rgb('#0078BF')
PAPER = hex2rgb('#F5F0E6')

# ---- image block: Rubin's vase (two faces / one vase)
Y0, Y1 = 220, 2020                     # tex rows of the image block
t = np.clip((yy - Y0) / (Y1 - Y0), 0, 1)
ctrl = [(0.00, 0.31), (0.10, 0.27), (0.21, 0.205), (0.255, 0.222), (0.30, 0.205), (0.375, 0.095),
        (0.405, 0.115), (0.43, 0.170), (0.465, 0.135), (0.495, 0.158), (0.525, 0.140), (0.575, 0.190),
        (0.635, 0.158), (0.70, 0.225), (0.80, 0.250), (1.00, 0.262)]
ty = np.linspace(0, 1, 2000)
wv = np.interp(ty, [c[0] for c in ctrl], [c[1] for c in ctrl])
wv = cv2.GaussianBlur(wv.reshape(1, -1).astype(np.float32), (0, 0), 22).ravel()
half = np.interp(t, ty, wv) * W
inblock = ((yy >= Y0) & (yy <= Y1)).astype(np.float32)
vase = (np.abs(xx - W / 2) < half).astype(np.float32)
vase = blur(vase, 1.2) * inblock
faces = (1 - vase) * inblock

# tone maps (ink coverage 0..1)
q = np.clip((np.abs(xx - W / 2) - half) / (W / 2 - half + 1), 0, 1)
blue_t = faces * np.clip(0.30 + 0.62 * q ** 0.55, 0, 0.92)
sun = np.exp(-((np.hypot(xx - W / 2, yy - 980) / 760) ** 2))
pink_t = np.clip(vase * (0.25 + 0.65 * sun) + faces * 0.20 * sun, 0, 0.9)

def halftone(T, angle, cell, shift=(0, 0)):
    a = np.deg2rad(angle)
    X = xx + shift[0]; Y = yy + shift[1]
    u = X * np.cos(a) + Y * np.sin(a)
    v = -X * np.sin(a) + Y * np.cos(a)
    fu = (u / cell) - np.floor(u / cell) - 0.5
    fv = (v / cell) - np.floor(v / cell) - 0.5
    d = np.hypot(fu, fv) * cell
    r = cell * np.sqrt(np.clip(T, 0, 1) / np.pi) * 1.02
    return smoothstep(r + 0.9, r - 0.9, d)

ink_b = halftone(blue_t, 15, 24)
ink_p = halftone(cv2.warpAffine(pink_t, np.float32([[1, 0, 7], [0, 1, -5]]), (W, H)), 75, 24)
# riso grain: ink lays unevenly
gb = 0.86 + 0.14 * fbm(S, 9, 2, 81)
gp = 0.86 + 0.14 * fbm(S, 9, 2, 82)
img = PAPER[None, None] * np.ones(S + (3,), np.float32)
img = img * (1 - (ink_p * gp)[..., None] * (1 - PINK))
img = img * (1 - (ink_b * gb)[..., None] * (1 - BLUE))
img *= (1 + 0.02 * (fbm(S, 300, 3, 83)[..., None] - 0.5))
img += grain(S, 84, 0.6)[..., None] * 0.012
save(img, '08-halftone.jpg', 93)
