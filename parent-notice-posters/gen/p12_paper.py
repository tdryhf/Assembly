from lib import *

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def paper_tex(seed, base, fib=0.05, mott=0.05):
    f = blur(grain(S, seed, 0.6), 0.6)
    k = np.zeros((25, 25), np.float32); cv2.line(k, (0, 12), (24, 12), 1.0, 1); k /= k.sum()
    streak = cv2.filter2D(grain(S, seed + 1, 0.5), -1, k)
    streak /= streak.std() + 1e-6
    m = fbm(S, 260, 4, seed + 2) - 0.5
    t = 0.5 * f * 0.4 + 0.5 * streak * 0.5
    return hex2rgb(base)[None, None] * (1 + fib * t[..., None] + mott * 2 * m[..., None])

def tear_profile(base, amp, seed):
    r = np.random.default_rng(seed)
    x = np.arange(W, dtype=np.float32)
    y = np.zeros(W, np.float32); a = amp; f = 1 / 500
    for o in range(7):
        pts = r.standard_normal(int(W * f) + 4)
        y += a * np.interp(x * f + 1, np.arange(len(pts)), pts)
        a *= 0.55; f *= 2.3
    return base + y

def layer_mask(profile, below=True):
    top = profile[None, :]
    return smoothstep(top - 1, top + 1, yy) if below else smoothstep(top + 1, top - 1, yy)

# ---- layers
coral = paper_tex(1, '#E5503A', 0.06, 0.05)
old = paper_tex(2, '#E9DEC6', 0.05, 0.06)
# age the old paper: warm edges, foxing spots
old *= (1 - 0.12 * smoothstep(0.55, 1.2, np.hypot((xx - W / 2) / (W / 2), (yy - 600) / 1100)))[..., None]
fox = smoothstep(0.78, 0.86, fbm(S, 30, 3, 9)) * smoothstep(0.4, 0.7, fbm(S, 400, 2, 10))
old = lerp(old, hex2rgb('#B98E5C')[None, None], (fox * 0.35)[..., None])
fresh = paper_tex(3, '#F7F4EE', 0.04, 0.025)

# faded typewritten 'old rules' on the old sheet
tw = font('Special Elite', 400, 64)
tw_big = font('Special Elite', 400, 96)
lines = [('RULES WE INHERITED', tw_big), ('', tw), ('1.  Boys don\'t cry.', tw), ('2.  Girls should be quiet.', tw),
         ('3.  Cooking is a woman\'s job.', tw), ('4.  Engineers are men.', tw), ('5.  Science is for boys, art is for girls.', tw),
         ('6.  Doctor or engineer. Nothing else.', tw), ('7.  Don\'t ask why. That\'s just how it is.', tw)]
items = []; y = 250
for t, f in lines:
    items.append((t, (240, y), f)); y += 128 if f is tw_big else 96
ink = text_mask(S, items)
inkv = ink * (0.55 + 0.45 * fbm(S, 6, 2, 12)) * (0.7 + 0.3 * fbm(S, 300, 2, 13))
old = lerp(old, hex2rgb('#3B3226')[None, None], (inkv * 0.62)[..., None])
# a rule line under the heading
rl = ((np.abs(yy - 318) < 2.5) & (xx > 240) & (xx < 1500)).astype(np.float32)
old = lerp(old, hex2rgb('#3B3226')[None, None], (blur(rl, 0.8) * 0.5)[..., None])

# ---- tears
p_old = tear_profile(1340, 60, 21) + np.linspace(30, -40, W)          # bottom edge of the old sheet
p_new = tear_profile(2190, 50, 22) + np.linspace(-20, 20, W)          # top edge of the fresh sheet
edge_noise = blur(grain(S, 30, 1.0), 1.0)

img = coral.copy()
# fresh sheet on top of coral (bottom part), with shadow cast upward-left onto coral
m_new = layer_mask(p_new + 3 * edge_noise[0], True)
sh = blur(np.roll(m_new, -10, 0), 14)
img *= (1 - 0.35 * sh * (1 - m_new))[..., None]
# torn fibre band on the fresh sheet's edge (white core of the paper)
d_new = yy - p_new[None, :]
band = smoothstep(26, 4, d_new) * smoothstep(-2, 2, d_new)
fresh_e = lerp(fresh, hex2rgb('#FFFFFF')[None, None], (band * (0.6 + 0.4 * fbm(S, 5, 2, 31)))[..., None])
img = lerp(img, fresh_e, m_new[..., None])
# old sheet on top (upper part): shadow cast downward onto coral
m_old = layer_mask(p_old, False)
sh2 = blur(np.roll(m_old, 16, 0), 18)
img *= (1 - 0.45 * sh2 * (1 - m_old))[..., None]
d_old = p_old[None, :] - yy
band2 = smoothstep(34, 6, d_old) * smoothstep(-2, 2, d_old)
fib2 = 0.55 + 0.45 * fbm(S, 5, 2, 32)
old_e = lerp(old, hex2rgb('#FBF6EA')[None, None], (band2 * fib2)[..., None])
img = lerp(img, old_e, m_old[..., None])
# stray fibres poking out of both torn edges
for prof, sgn, seed in [(p_old, 1, 41), (p_new, -1, 42)]:
    r = np.random.default_rng(seed)
    fm = np.zeros(S, np.float32)
    for i in range(650):
        x0 = r.uniform(0, W); y0 = np.interp(x0, np.arange(W), prof)
        L = r.uniform(4, 13); a = r.uniform(-0.9, 0.9) + (np.pi / 2 if sgn > 0 else -np.pi / 2)
        cv2.line(fm, (int(x0), int(y0)), (int(x0 + np.cos(a) * L), int(y0 + np.sin(a) * L)), 1.0, 1, cv2.LINE_AA)
    img = lerp(img, hex2rgb('#FBF7EE')[None, None], (blur(fm, 0.5) * 0.75)[..., None])
img += grain(S, 50, 0.6)[..., None] * 0.010
save(img, '12-paper.jpg', 93)
