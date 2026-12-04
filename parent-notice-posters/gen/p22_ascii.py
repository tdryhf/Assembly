"""22 · ASCII and pixels — a terminal screen. A large eye drawn in ASCII characters (lids, sclera)
with an iris made of coloured pixels. CRT bloom, scanlines, vignette."""
import json
from lib import *

S = (H, W)
rng = np.random.default_rng(22)
BG = hex2rgb('#0A0E0C')
CW, CH = 11, 20                       # cell size (CSS)
COLS, ROWS = 99, 28
X0, Y0 = 620 - COLS * CW / 2, 446
CX, CY = 620, Y0 + ROWS * CH / 2      # eye centre
A, B = 450, 230                       # half width / half height of the eye opening
RI, RP = 158, 60                      # iris / pupil radius

ramp_ch = " .:-=+*#%@"
img = Image.new('RGB', (W, H), tuple(int(v * 255) for v in BG))
d = ImageDraw.Draw(img)
fnt = font('VT323', 400, 44)
pal = ['#FF5FD2', '#B967FF', '#5B8CFF', '#2EC4F1', '#3DDC97', '#C8F560', '#FFD84D', '#FF9F43', '#FF5A5A']
palc = np.stack([hex2rgb(c) for c in pal])
def cyc(a):
    a = (a / (2 * np.pi)) % 1.0 * len(pal); i = int(a); f = a - i
    return palc[i] * (1 - f) + palc[(i + 1) % len(pal)] * f
NZ = fbm((ROWS * 4, COLS * 4), 6, 3, 3)
GREEN, PALE, DIM = hex2rgb('#4CFF8F'), hex2rgb('#D9F7E6'), hex2rgb('#1F5A3A')
for j in range(ROWS):
    for i in range(COLS):
        x, y = X0 + (i + 0.5) * CW, Y0 + (j + 0.5) * CH
        u, v = (x - CX) / A, (y - CY) / B
        top = -(1 - u * u) * 1.0 if abs(u) < 1 else 0
        bot = (1 - u * u) * 0.82 if abs(u) < 1 else 0
        inside = abs(u) < 1 and top < v < bot
        r = np.hypot(x - CX, y - CY)
        tx, ty = int(i / COLS * COLS * 4), int(j / ROWS * ROWS * 4)
        if inside and r < RI:
            if r < RP:
                continue
            ang = np.arctan2(y - CY, x - CX)
            streak = 0.75 + 0.25 * np.sin(ang * 23 + NZ[ty, tx] * 6)
            radial = 0.55 + 0.45 * smoothstep(RP, RI * 0.85, r) * (1 - 0.4 * smoothstep(RI * 0.85, RI, r))
            c = cyc(ang + 0.4) * streak * radial
            # highlight
            if np.hypot(x - (CX - 52), y - (CY - 48)) < 26:
                c = np.array([1.0, 1.0, 1.0])
            x0, y0 = int((X0 + i * CW) * 2) + 1, int((Y0 + j * CH) * 2) + 1
            d.rectangle([x0, y0, x0 + CW * 2 - 3, y0 + CH * 2 - 3], fill=tuple(int(v * 255) for v in np.clip(c, 0, 1)))
            continue
        if inside:
            # sclera: brighter in the middle, darker toward lids and corners, with a soft shadow under the upper lid
            dl = min(v - top, bot - v) / (bot - top + 1e-6)
            b = 0.35 + 0.55 * smoothstep(0.0, 0.45, dl) - 0.25 * abs(u) ** 2
            b -= 0.25 * smoothstep(0.25, 0.0, v - top)
            b = float(np.clip(b + 0.08 * (NZ[ty, tx] - 0.5), 0, 0.95))
            ch = ramp_ch[int(b * (len(ramp_ch) - 1))]
            col = PALE * (0.45 + 0.55 * b)
        else:
            # lids / lash line: the band just outside the opening
            dist_top = (top - v) if abs(u) < 1.02 else 9
            dist_bot = (v - bot) if abs(u) < 1.02 else 9
            if 0 <= dist_top < 0.16 or 0 <= dist_bot < 0.10:
                ch = '#' if (dist_top < 0.08 or dist_bot < 0.05) else '='
                col = GREEN
            elif 0.16 <= dist_top < 0.40 and abs(u) < 0.92 and i % 3 == 0:
                # eyelashes, fanning outward
                ch = '\\' if u < -0.28 else ('/' if u > 0.28 else '|')
                col = GREEN * 0.85
            elif 0 <= dist_top < 0.62 and abs(u) < 0.95:
                ch = '.' if rng.random() < 0.12 else ' '
                col = GREEN * 0.4
            else:
                ch = '.' if rng.random() < 0.06 else ' '
                col = DIM
        if ch != ' ':
            d.text(((X0 + (i + 0.5) * CW) * 2, (Y0 + (j + 0.5) * CH) * 2), ch, font=fnt, fill=tuple(int(v * 255) for v in col), anchor='mm')

arr = np.asarray(img, np.float32) / 255
# CRT: bloom, scanlines, vignette, slight green tint in blacks
lum = arr.max(-1)
bloom = blur(arr * smoothstep(0.35, 1.0, lum)[..., None], 9) * 0.55 + blur(arr, 30) * 0.25
arr = arr + bloom
yy = np.arange(H)[:, None].astype(np.float32)
scan = 0.90 + 0.10 * (0.5 + 0.5 * np.cos(yy * np.pi / 3.0))
arr *= scan[..., None]
X, Y = np.meshgrid(np.arange(W) / 2, np.arange(H) / 2)
vig = np.hypot((X - 620) / 820, (Y - 877) / 1150)
arr *= (1 - 0.45 * smoothstep(0.55, 1.2, vig))[..., None]
arr += grain(S, 22, 0.6)[..., None] * 0.012
save(arr, '22-ascii.jpg', 94)
print('grid', X0, Y0, 'bottom', Y0 + ROWS * CH)
