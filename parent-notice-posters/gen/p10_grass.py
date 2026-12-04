from lib import *
import time
t0 = time.time()
S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(10)

sky = ramp(yy / H, [(0, '#F4F2E4'), (0.45, '#EDF1DF'), (0.75, '#D9EBD3'), (1, '#CFE6CC')])
sun = np.exp(-np.hypot(xx - 2100, yy - 260) / 900)
img = lerp(sky, hex2rgb('#FFF9E8')[None, None], (sun * 0.7)[..., None])

def blade_layer(n, ybase, yspread, hmin, hmax, wmin, wmax, base_c, tip_c, lean=0.35, seed=0, jit=0.10):
    r = np.random.default_rng(seed)
    col = np.zeros(S + (3,), np.float32); a = np.zeros(S, np.float32)
    bc, tc = hex2rgb(base_c), hex2rgb(tip_c)
    for i in range(n):
        x0 = r.uniform(-60, W + 60); y0 = ybase + r.uniform(0, yspread)
        h = r.uniform(hmin, hmax); w0 = r.uniform(wmin, wmax)
        ln = r.normal(0, lean) * h; sway = r.normal(0, 0.06) * h
        cvar = 1 + r.normal(0, jit, 3)
        t = np.linspace(0, 1, 17)
        px = x0 + ln * t ** 2 + sway * np.sin(t * np.pi); py = y0 - h * t
        dx = np.gradient(px); dy = np.gradient(py); L = np.hypot(dx, dy) + 1e-6
        nx, ny = -dy / L, dx / L
        wv = w0 * (1 - t) ** 0.85 + 0.4
        left = np.stack([px + nx * wv / 2, py + ny * wv / 2], 1)
        right = np.stack([px - nx * wv / 2, py - ny * wv / 2], 1)
        for k in range(len(t) - 1):
            quad = np.array([left[k], left[k + 1], right[k + 1], right[k]])
            q = np.round(quad * 16).astype(np.int32)
            tt = (t[k] + t[k + 1]) / 2
            c = np.clip((bc + (tc - bc) * tt ** 0.8) * cvar, 0, 1)
            cv2.fillPoly(col, [q], c.tolist(), cv2.LINE_AA, shift=4)
            cv2.fillPoly(a, [q], 1.0, cv2.LINE_AA, shift=4)
    return col, a

def comp(img, layer, sigma=0):
    col, a = layer
    if sigma:
        col = cv2.GaussianBlur(col, (0, 0), sigma); a = cv2.GaussianBlur(a, (0, 0), sigma)
    # col is premultiplied-ish (drawn on black), so un-premultiply
    c = col / np.maximum(a[..., None], 1e-3)
    return img * (1 - a[..., None]) + c * a[..., None]

# far meadow: hazy and soft
img = comp(img, blade_layer(4200, 2330, 240, 110, 280, 5, 10, '#6E9C78', '#B9D3A6', 0.25, 1, 0.06), 2.4)
fill = smoothstep(2520, 2620, yy)  # solid ground behind the nearer layers
img = lerp(img, hex2rgb('#5E8C58')[None, None], fill[..., None] * 0.9)
img = comp(img, blade_layer(4200, 2520, 420, 240, 520, 8, 15, '#3C6E36', '#9CC86A', 0.3, 2, 0.13), 1.0)
img = lerp(img, hex2rgb('#2F5A2B')[None, None], smoothstep(2900, 3070, yy)[..., None])
img = comp(img, blade_layer(3000, 2940, 620, 380, 820, 12, 24, '#1E4A22', '#7EB84E', 0.32, 3, 0.14))
# new growth: a handful of bright, taller shoots
img = comp(img, blade_layer(60, 2760, 700, 780, 1080, 16, 26, '#3E8A2E', '#CDEB74', 0.2, 4, 0.04))
img = lerp(img, hex2rgb('#163A1A')[None, None], smoothstep(3250, 3508, yy)[..., None] * 0.85)
# out-of-focus foreground blades
img = comp(img, blade_layer(22, 3350, 250, 700, 1100, 40, 70, '#10301A', '#3E7A34', 0.3, 5), 9)
# morning light from the top right
img *= (1 + 0.10 * sun)[..., None]
img += grain(S, 11, 0.6)[..., None] * 0.010
save(img, '10-grass.jpg', 92)
print('t', time.time() - t0)
