from lib import *
import json

S = (H, W)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

# background: cool wall, slightly warmer floor glow, sensor mottling
heat = 0.10 + 0.07 * fbm(S, 420, 4, 5) + 0.10 * smoothstep(1700, 3500, yy)

def ell(cx, cy, rx, ry, soft=6):
    d = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    return smoothstep(1 + soft / max(rx, ry), 1 - soft / max(rx, ry), d)

def rrect(x0, y0, x1, y1, r):
    cx = np.clip(xx, x0 + r, x1 - r); cy = np.clip(yy, y0 + r, y1 - r)
    d = np.hypot(xx - cx, yy - cy)
    return smoothstep(r + 3, r - 3, d)

def put(mask, val):
    global heat
    heat = heat * (1 - mask) + val * mask

faces = []
def figure(cx, hy, s, style, temp, cloth=0.58, seed=0):
    global heat
    sh_y = hy + 215 * s
    dx = np.abs(xx - cx)
    q = dx / (340 * s)
    ytop = sh_y + 80 * s * np.clip(q, 0, 1.5) ** 1.5 + 260 * s * smoothstep(0.80, 1.12, q)
    half = 345 * s + 0.06 * np.clip(yy - sh_y, 0, None)
    body = (yy > ytop) & (dx < half)
    body = blur(body.astype(np.float32), 3)
    # cooler outline first, so overlapping people separate
    rim = np.clip(blur(body, 9) * 1.6, 0, 1)
    put(rim, 0.30)
    folds = 0.05 * (fbm(S, 160, 3, seed) - 0.5)
    put(body, cloth + folds + 0.07 * smoothstep(sh_y + 500 * s, sh_y, yy))
    if style == 'long':
        put(rrect(cx - 150 * s, hy - 140 * s, cx + 150 * s, sh_y + 150 * s, 110 * s), 0.45)
    put(rrect(cx - 60 * s, hy + 40 * s, cx + 60 * s, sh_y + 60 * s, 30 * s), 0.86)       # neck
    vneck = ((yy > sh_y - 10 * s) & (yy < sh_y + 130 * s) & (dx < (sh_y + 130 * s - yy) * 0.55)).astype(np.float32)
    put(blur(vneck, 3), 0.84)
    for ex in (-1, 1):
        put(ell(cx + ex * 104 * s, hy + 6 * s, 22 * s, 38 * s), 0.88)                    # ears
    put(ell(cx, hy, 106 * s, 136 * s), 0.93)
    core = np.exp(-(((xx - cx) / (72 * s)) ** 2 + ((yy - hy + 6 * s) / (58 * s)) ** 2))
    heat += 0.065 * core
    nose = np.exp(-(((xx - cx) / (15 * s)) ** 2 + ((yy - hy - 42 * s) / (22 * s)) ** 2))
    heat -= 0.08 * nose
    if style == 'bun':
        put(ell(cx, hy - 62 * s, 114 * s, 90 * s) * smoothstep(hy - 22 * s, hy - 62 * s, yy), 0.5)
        put(ell(cx + 10 * s, hy - 176 * s, 60 * s, 56 * s), 0.5)
    elif style == 'long':
        put(ell(cx, hy - 58 * s, 118 * s, 96 * s) * smoothstep(hy - 18 * s, hy - 72 * s, yy), 0.47)
    elif style == 'cap':
        put(ell(cx, hy - 72 * s, 114 * s, 88 * s) * smoothstep(hy - 42 * s, hy - 82 * s, yy), 0.33)
        put(rrect(cx - 40 * s, hy - 74 * s, cx + 196 * s, hy - 44 * s, 14 * s), 0.29)
    elif style == 'glasses':
        put(ell(cx, hy - 72 * s, 112 * s, 80 * s) * smoothstep(hy - 52 * s, hy - 86 * s, yy), 0.5)
        for gx in (-46, 46):
            put(ell(cx + gx * s, hy - 6 * s, 38 * s, 29 * s), 0.26)
        put(rrect(cx - 12 * s, hy - 12 * s, cx + 12 * s, hy - 2 * s, 4), 0.3)
    elif style == 'wrap':
        put(ell(cx, hy - 74 * s, 132 * s, 104 * s) * smoothstep(hy - 26 * s, hy - 76 * s, yy), 0.55)
        put(ell(cx, hy - 152 * s, 58 * s, 42 * s), 0.55)
    elif style == 'short':
        put(ell(cx, hy - 76 * s, 110 * s, 74 * s) * smoothstep(hy - 60 * s, hy - 90 * s, yy), 0.5)
    faces.append({'x': cx / 2, 'y': hy / 2, 's': s, 't': temp})

# back row, then front row
figure(420, 1410, 0.98, 'bun', '36.8', 0.55, 1)
figure(1240, 1370, 1.02, 'wrap', '36.9', 0.6, 2)
figure(2060, 1420, 0.98, 'cap', '36.7', 0.54, 3)
figure(830, 1820, 1.14, 'glasses', '36.8', 0.6, 4)
figure(1650, 1880, 0.92, 'short', '36.9', 0.57, 5)

heat = blur(heat, 9)
heat += 0.012 * grain(S, 2, 1.2)
heat += 0.006 * np.sin(yy * 0.9)[..., None][..., 0]     # faint scan lines
iron = [(0.0, '#04020D'), (0.16, '#1E0A57'), (0.33, '#6D0F8C'), (0.48, '#B81B67'), (0.62, '#EB4A2C'), (0.76, '#FA9821'), (0.88, '#FDDA5C'), (1.0, '#FFFCEB')]
img = ramp(np.clip((heat - 0.05) / 1.0, 0, 1), iron)
save(img, '03-thermal.jpg', 93)
json.dump(faces, open('/tmp/claude-0/s/257310772208/scratchpad/faces03.json', 'w'))
print(faces)
