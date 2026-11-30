"""
S12 . INT->EXT . The colour wave.  96 frames, BREAK -> NOW.  Events: drop 0, wall_1_falls 36, wall_2_falls 48, sun_full 60.
THE DROP. From the broken press a ring of colour races out through the sea of grey dolls; each one hops as it is hit and
comes up lacquered in its own bright colour. The side walls of the hall fall outwards (36), the end wall falls away (48),
and the low gold sun pours in over thousands of coloured children (60).
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s12'); F0, F1 = T.F0, T.F1
W1, W2, SUN = T['wall_1_falls'], T['wall_2_falls'], T['sun_full']
CX, CY = 0.0, 0.5

def W(f):
    return 2.0 + 72 * seg(f, 0, 74) ** 1.12

def build():
    sc = reset(); rng = random.Random(1212)
    box((400, 400, .2), concrete('#5a5c55', .3, .8, .3, '#2f302b'), 0, loc=(0, 60, -.1), name='floor')
    w = world('#f4c27e', '#ffdba6', '#6b5038', .02, mist=(30, 240))
    bg = [n for n in w.node_tree.nodes if n.type == 'BACKGROUND'][0]
    set_curve(w.node_tree, 'nodes["%s"].inputs[1].default_value' % bg.name, 0, list(range(F0 - 1, F1 + 2)),
              [.02 + .8 * smoothstep(seg(f, W1 - 4, SUN)) for f in range(F0 - 1, F1 + 2)])
    # the sea, in rings so each ring can hop as the wave passes
    pts = {}
    for y in np.arange(1.9, 70, 1.0):
        for x in np.arange(-36, 36.1, .9):
            p = (x + rng.uniform(-.04, .04), y + rng.uniform(-.04, .04), 0)
            r = math.hypot(p[0] - CX, p[1] - CY); k = int(r // 3)
            pts.setdefault(k, []).append(p)
    mats = None
    for k, P in sorted(pts.items()):
        ob = crowd(P, True, True, name='ring%d' % k, seed=k)
        rm = (k + .5) * 3
        bake(ob, F0, F1, loc=lambda f, rm=rm: (0, 0, .35 * max(0.0, math.sin(math.pi * min(1, max(0, (W(f) - rm) / 3.5))))), step=1)
        mats = ob.data.materials
    for m in mats[:2]:
        nd = m.node_tree.nodes
        nd['CX'].outputs[0].default_value = CX; nd['CY'].outputs[0].default_value = CY
        set_curve(m.node_tree, 'nodes["WAVE"].outputs[0].default_value', 0, list(range(F0 - 1, F1 + 2)), [W(f) for f in range(F0 - 1, F1 + 2)])
    # the hall walls: sides fall outwards (impact at 36), the end wall falls away (impact at 48)
    wallm = enamel('bottle', .45, .3, .45, .7, coat=.2, streaks=1.0)
    walls = []
    for s in (-1, 1):
        piv = empty('wallpiv', None, (s * 37.8, 35, 0))
        box((.4, 76, 16), wallm, .05, parent=piv, loc=(-s * .2, 0, 8), name='sidewall')
        M = [TRS((-s * .45, y, z)) for y in np.arange(-34, 36, 4.0) for z in (9.5, 13)]
        tile(box_me((.08, 2.2, 2.0), 0, 1), M, 'wallwin', None, grimy_glass('#B9B27A', .2, .45), parent=piv)
        bake(piv, F0, F1, rot=lambda f, s=s: (0, s * (90 * ease_in(seg(f, W1 - 14, W1), 2.4) - 3 * spring(f, W1, 1, 2.5, 5) * (f >= W1)), 0))
    piv = empty('endpiv', None, (0, 73, 0))
    box((76, .4, 16), wallm, .05, parent=piv, loc=(0, .2, 8), name='endwall')
    bake(piv, F0, F1, rot=lambda f: (-(90 * ease_in(seg(f, W2 - 14, W2), 2.4) - 3 * spring(f, W2, 1, 2.5, 5) * (f >= W2)), 0, 0))
    # lamp banks from S08 fade, the sun takes over
    for i in range(5):
        y = 2 + i * 8.5 + i * i * 1.2; z = 7.0 + i * .8
        L = area((0, y, z - .3), (0, y, 0), 60, 0, 2400, 2.5, name='bank')
        L.data.color = mixc(kelvin(4300) + (1,), '#bcd6a0', .5)[:3]
        light_anim(L, F0, F1, lambda f, i=i: 6500 * (1 + .35 * i) * (1 - smoothstep(seg(f, 20, SUN))))
    s = sun((0, -.85, -.32), 0, 3400, 1.5)
    light_anim(s, F0, F1, lambda f: 5.5 * smoothstep(seg(f, W2 - 6, SUN)) + .4 * smoothstep(seg(f, W1 - 6, W1 + 6)))
    for x in (-60, 60):
        sl = sun((-x / 100, .2, -.5), 0, 3800, 2.0)
        light_anim(sl, F0, F1, lambda f: 2.0 * smoothstep(seg(f, W1 - 6, W1 + 10)))
    sundisc = ball(6, glow('#fff1c8', 0.0, 'sundisc'), 32, 16, loc=(0, 220, 14), name='sundisc')
    glow_anim(sundisc.data.materials[0], F0 - 1, F1 + 1, lambda f: 60 * smoothstep(seg(f, W2 - 4, SUN)))
    area((0, -15, 8), (0, 15, 0), 30, 200, 7000, name='fill')
    cam = camera((0, -12, 9.5), (0, 16, 0), 24, 8)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((0, lerp(-12, -9, ease_io(seg(f, 0, F1))), lerp(9.5, 7.0, ease_io(seg(f, 0, F1)))))
                                             + shake(f, [(0, .05), (W1, .06), (W2, .05)], 7, 5)),
                lambda f: (0, lerp(16, 30, ease_io(seg(f, 0, F1))), lerp(0, 3.5, ease_io(seg(f, W2 - 10, F1)))),
                focus=lambda f: (0, 14, 0))
    return sc

if __name__ == '__main__':
    run('s12', build, blend_look('break', 'now', 24, 64), default_frames='0,12,24,36,48,60,72,95')
