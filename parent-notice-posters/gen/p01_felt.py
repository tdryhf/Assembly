import time
from felt import *

t0 = time.time()
S = (H, W)
felt = Felt(S, seed=11)
NAVY, CREAM, CORAL, MUST, GREY, GREYD, TEAL, SKY = '#21304C', '#F2E7D3', '#EC6749', '#F0B43E', '#A3A19C', '#73716D', '#1F6E67', '#86C3E4'

canvas = np.empty(S + (3,), np.float32)
canvas[:] = felt.colour(NAVY, 1.0)
vig = 1 - 0.28 * smoothstep(0.55, 1.25, np.hypot((np.arange(W)[None] - W / 2) / (W / 2), (np.arange(H)[:, None] - H / 2) / (H / 2)))
canvas *= vig[..., None]

fd = font_path('Fredoka', 700)
from PIL import ImageFont

def fit(txt, width, track=0):
    s = 300
    f = ImageFont.truetype(fd, s)
    L = sum(f.getlength(c) for c in txt) + track * (len(txt) - 1)
    return ImageFont.truetype(fd, int(s * width / L))

# ---- title letters
f1 = fit('Changing', 1640, 6)
m = jitter_text('Changing', f1, seed=1, rot=3.5, dy=10, track=6)
g = place(m, 1240, 560, 1.2, S)
sd = lay(canvas, felt, g, CREAM, seed=1)
f2 = fit('Stereotypes', 2180, 4)
m = jitter_text('Stereotypes', f2, seed=2, rot=3.0, dy=10, track=4)
g = place(m, 1240, 1000, -1.0, S)
sd = lay(canvas, felt, g, CORAL, seed=2)

# ---- luggage tags
def tag_mask(w, h, notch=70, r=26):
    m = Image.new('L', (w + 200, h + 200), 0)
    d = ImageDraw.Draw(m)
    ox, oy = 100, 100
    pts = [(ox + notch, oy), (ox + w, oy), (ox + w, oy + h), (ox + notch, oy + h), (ox, oy + h - notch), (ox, oy + notch)]
    d.polygon(pts, fill=255)
    a = np.asarray(m, np.float32) / 255
    a = blur(a, r * 0.5); a = (a > 0.5).astype(np.float32)  # round the corners
    # punched hole
    cv2.circle(a, (ox + 70, oy + h // 2), 30, 0.0, -1, cv2.LINE_AA)
    return a

TW, TH = 900, 470
old = place(tag_mask(TW, TH), 640, 1600, 7, S)
sd_old = lay(canvas, felt, old, GREY, seed=3)
new = place(tag_mask(TW, TH), 1850, 1585, -6, S)
sd_new = lay(canvas, felt, new, MUST, seed=4)

ft = ImageFont.truetype(fd, 300)
m = jitter_text('OLD', ft, seed=5, rot=4, dy=6, track=10)
lo = place(m, 690, 1610, 7, S)
lay(canvas, felt, lo, GREYD, seed=5, shadow=0.6, lift=0.4)
m = jitter_text('NEW', ft, seed=6, rot=4, dy=6, track=10)
ln = place(m, 1905, 1595, -6, S)
lay(canvas, felt, ln, TEAL, seed=6, shadow=0.7, lift=0.4)
fa = ImageFont.truetype(fd, 330)
m = jitter_text('&', fa, seed=7, rot=0, dy=0)
la = place(m, 1250, 1590, 8, S)
lay(canvas, felt, la, CREAM, seed=7)

# stitches: new tag fully stitched; old tag coming undone
stitch(canvas, sd_new, 26, thread=CREAM, seed=1)
stitch(canvas, sd_old, 26, thread=CREAM, frac=(0.0, 0.52), seed=2)
# the loose thread trailing off the old tag
cs = measure.find_contours(sd_old, 26)
c = max(cs, key=len)
seg = np.diff(c, axis=0); sl = np.concatenate([[0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
k = int(0.52 * sl[-1] / 42) * 42 + 26
p0 = c[np.searchsorted(sl, k)][::-1]
loose = np.concatenate([bezier(p0, p0 + [90, -20], p0 + [150, 160], p0 + [110, 300], 160),
                        bezier(p0 + [110, 300], p0 + [70, 380], p0 + [200, 440], p0 + [150, 500], 160)])
thread_curve(canvas, loose, CREAM)
# string loops through the tag holes
for (cx, cy, ang, col) in [(640, 1600, 7, '#D9C9A8'), (1850, 1585, -6, '#D9C9A8')]:
    a_ = np.deg2rad(ang); dx = 170 - (TW + 200) / 2
    hx = cx + dx * np.cos(a_); hy = cy - dx * np.sin(a_)
    hole = np.array([hx, hy])
    thread_curve(canvas, bezier(hole + [0, -12], hole + [-90, -160], hole + [-260, -120], hole + [-330, -260], 140), col, 9)

# ---- info patch (cream) with coral running stitch
pm = np.zeros(S, np.float32)
x0, y0, x1, y1 = 140, 1950, 2340, 3384
cv2.rectangle(pm, (x0 + 40, y0), (x1 - 40, y1), 1.0, -1)
cv2.rectangle(pm, (x0, y0 + 40), (x1, y1 - 40), 1.0, -1)
for (cx, cy) in [(x0 + 40, y0 + 40), (x1 - 40, y0 + 40), (x0 + 40, y1 - 40), (x1 - 40, y1 - 40)]:
    cv2.circle(pm, (cx, cy), 40, 1.0, -1, cv2.LINE_AA)
sd_p = lay(canvas, felt, pm, '#F4EBDD', seed=8, edge=0.8, amount=0.45)
stitch(canvas, sd_p, 30, thread=CORAL, dash=30, gap=18, seed=3)

# a few felt dots for play
rng = np.random.default_rng(4)
for (cx, cy, r, col) in [(2230, 300, 70, MUST), (2330, 470, 38, SKY), (230, 330, 52, SKY), (160, 1220, 44, MUST), (2350, 1260, 56, CREAM)]:
    dm = np.zeros(S, np.float32); cv2.circle(dm, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
    lay(canvas, felt, dm, col, seed=int(cx))

save(canvas, '01-felt.jpg', 92)
print('time', time.time() - t0)
