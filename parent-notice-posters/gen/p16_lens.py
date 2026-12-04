"""16 · Lens distortion — a wall of faded old stereotypes; a glass sphere bends the view and
shows the new reality inside it (fisheye magnification + chromatic fringing at the rim)."""
from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
X, Y = xx / 2, yy / 2
CX, CY, R = 620, 700, 372                   # sphere, CSS px

PAPER, OLDINK = hex2rgb('#EDE6D9'), hex2rgb('#B5AA98')
old = ["BOYS DON'T CRY", "GIRLS CAN'T DO MATHS", "PINK IS FOR GIRLS", "MEN DON'T COOK", "WOMEN CAN'T LEAD",
       "ART ISN'T A REAL CAREER", "GRANDPARENTS CAN'T USE TECH", "SPORT IS FOR BOYS", "THAT'S JUST HOW IT IS"]
new = ["ANYONE CAN LEAD", "BOYS CAN CRY", "GIRLS CAN CODE", "EVERYONE CAN COOK", "ART IS A CAREER",
       "ALL COLOURS ARE FOR ALL", "GRANDPARENTS GO ONLINE", "SPORT IS FOR EVERYONE", "ASK WHY"]

def text_wall(phrases, fam, wt, size, pitch, seed, shift=0):
    f = font(fam, wt, size)
    rng = np.random.default_rng(seed)
    im = Image.new('L', (W + 1200, H), 0); d = ImageDraw.Draw(im)
    for k, y in enumerate(range(-10, H, pitch)):
        order = list(rng.permutation(len(phrases)))
        line = '   ·   '.join(phrases[i] for i in order * 3)
        d.text((-int(rng.uniform(0, 900)) + shift, y), line, font=f, fill=255)
    return np.asarray(im, np.float32)[:, :W] / 255

wall_old = text_wall(old, 'Oswald', 500, 40, 62, 1)
wall_new = text_wall(new, 'Oswald', 700, 40, 62, 2)

# ---- background: faded wall of the old, fading out behind the notice
fade = (1 - 0.9 * smoothstep(1060, 1150, Y)) * (1 - 0.9 * smoothstep(340, 262, Y))
bg = PAPER[None, None] * (1 + 0.02 * (fbm(S, 300, 3, 3) - 0.5))[..., None]
img = lerp(bg, OLDINK[None, None], (wall_old * 0.62 * fade)[..., None])

# ---- the sphere's shadow on the wall, with a bright caustic inside it
sd = np.hypot((X - CX - 46) / (R * 1.0), (Y - CY - 64) / (R * 0.97))
shadow = blur(smoothstep(1.02, 0.8, sd), 30) * 0.34
img *= (1 - shadow)[..., None]
caus = np.exp(-(((X - CX - 190) / 110) ** 2 + ((Y - CY - 250) / 62) ** 2) ** 1.4) * smoothstep(1.0, 0.97, np.hypot(X - CX, Y - CY) / R)
caus = np.where(np.hypot(X - CX, Y - CY) > R, caus, 0)

# ---- refraction inside the sphere: fisheye that samples the 'new' wall
dx, dy = X - CX, Y - CY
r = np.hypot(dx, dy) / R
ins = r < 1
rr = np.clip(r, 0, 0.9999)
NEWPAPER, NEWINK = hex2rgb('#F6F1E6'), hex2rgb('#2337C6')
inner_bg = ramp(np.clip((Y - (CY - R)) / (2 * R), 0, 1), [(0, '#FBF8F1'), (1, '#EDE6D9')])
lens = np.zeros(S + (3,), np.float32)
for c, k in enumerate((1.018, 1.0, 0.982)):         # chromatic aberration: per-channel scale
    sr = 0.40 * R * (2 / np.pi) * np.arcsin(rr) * k
    scale = np.where(r > 1e-4, sr / (r * R + 1e-6), 0.40 * (2 / np.pi) * k)
    mx = (CX + dx * scale) * 2; my = (CY + dy * scale) * 2
    samp = cv2.remap(wall_new, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ink_c = [0.137, 0.216, 0.776][c]; paper_c = inner_bg[..., c]
    lens[..., c] = paper_c + (ink_c - paper_c) * samp
# glass shading
fres = smoothstep(0.55, 1.0, r) ** 1.6
lens = lerp(lens, hex2rgb('#6E7698')[None, None], (fres * 0.55)[..., None])
rim = smoothstep(0.93, 0.995, r) * smoothstep(1.0, 0.985, r)
lens = lerp(lens, hex2rgb('#3A3F5C')[None, None], (rim * 0.5)[..., None])
# highlights: big soft window reflection upper-left, small sharp spec, bottom-right internal glow
hl = np.exp(-(((dx + 0.40 * R) / (0.27 * R)) ** 2 + ((dy + 0.55 * R) / (0.15 * R)) ** 2) ** 2.4)
hl = hl * smoothstep(0.98, 0.9, r)
spec = np.exp(-(((dx + 0.30 * R) ** 2 + (dy + 0.44 * R) ** 2) / (0.035 * R) ** 2))
glow = np.exp(-(((dx - 0.50 * R) / (0.36 * R)) ** 2 + ((dy - 0.62 * R) / (0.20 * R)) ** 2)) * smoothstep(1.0, 0.9, r)
crescent = smoothstep(0.86, 0.95, r) * smoothstep(0.995, 0.96, r) * np.clip((dx * 0.6 + dy * 0.8) / (R * 0.9), 0, 1)
lens = lerp(lens, hex2rgb('#FFFFFF')[None, None], np.clip(hl * 0.78 + spec * 0.95 + crescent * 0.7, 0, 1)[..., None])
lens = lerp(lens, hex2rgb('#FFF3DA')[None, None], (glow * 0.35)[..., None])
a = smoothstep(1.0 + 1.2 / R, 1.0 - 1.2 / R, r)
img = lerp(img, lens, a[..., None])
# thin outer edge line for crispness
edge = smoothstep(2.4, 0.4, np.abs(r * R - R) * 2)
img = lerp(img, hex2rgb('#2B2F45')[None, None], (edge * 0.35)[..., None])
img = lerp(img, hex2rgb('#FFF4DC')[None, None], (caus * 0.55)[..., None])
img += grain(S, 16, 0.6)[..., None] * 0.010
save(img, '16-lens.jpg', 93)
