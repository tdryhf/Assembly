"""
S18 . EXT 2026 . The carnival.  192 frames, NOW -> (loop) THEN.
Events: fanfare 0, line_falls 48, class81_on 60, built_different_flips 96, powder_burst 156, frame_filled 184.
The S01 yard from the same lens, now a carnival: the factory painted, bunting, garlands, balloons, children dancing, coloured
smoke from the chimneys. The hero looks back over her shoulder and this time she grins. LINE topples off the sign (48);
ASSEMBLY slides over and CLASS 8-I pops on in bulbs beside it (60). BUILT TO ORDER flips to BUILT DIFFERENT (96).
Holi powder cannons fire (156), the cloud rolls over the lens (184), and its colour drains to the grey smoke of S01 frame 0:
the loop joins.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s18'); F0, F1 = T.F0, T.F1
LF, C81, BDF, PB, FILL = T['line_falls'], T['class81_on'], T['built_different_flips'], T['powder_burst'], T['frame_filled']
HOLI = ['rani', 'marigold', 'sky', 'parrot', 'lemon', 'vermilion', 'peacock']

@cached
def holi(color):
    """coloured powder cotton that drains to the S01 smoke grey: animate nodes['DRAIN'] 0 -> 1"""
    nt = NT('holi'); p = nt.coord('Object')
    n = nt.noise(p, 7, 10, .75); f = nt.noise(p, 60, 6, .8)
    d = nt.value(0.0, 'DRAIN')
    bright = nt.mix(nt.smooth(n, .25, .75), scalec(color, .55), color)
    grey = nt.mix(nt.smooth(n, .25, .75), '#6C706A', '#B7B9B1')
    c = nt.mix(d, bright, grey)
    h = nt.plus(nt.mul(n, .7), nt.mul(f, .5))
    return nt.done(nt.bsdf(base=c, rough=1.0, sheen=.8, sheen_r=.4, sheen_t=c, spec=.05, sss=.45, sss_r=(.9, .9, .9), sss_s=.12,
                           normal=nt.bump(h, .9, .05)))

def catenary(a, b, sag, n=40):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / (n - 1)) - Vector((0, 0, sag * 4 * (i / (n - 1)) * (1 - i / (n - 1)))) for i in range(n)]

def build():
    sc = reset(); rng = random.Random(1818)
    F = factory_ext('now')
    world('#7fc3e8', '#ffe2b0', '#c79a68', .9, sharp=.8, mist=(10, 90))
    sn = sun((.70, .52, -.40), 4.2, 3500, 2.0)
    area((0, -16, 6), (0, 4, 2), 10, 700, 6000, name='fill')
    bake(F['shutter'], F0, F1, loc=lambda f: (0, F['shutter'].location.y, 2.93))
    glow_anim(F['eye_glass'], F0 - 1, F1 + 1, lambda f: .8 + .2 * math.sin(f / 4))
    # --- LINE topples off; ASSEMBLY slides over; CLASS 8-I pops on in bulbs
    for i, o in enumerate(F['line_letters']):
        p0 = o.location.copy(); t0 = LF - 6 + i * 2.5
        wz = rng.uniform(-60, 60)
        def L(f, p0=p0, t0=t0):
            t = max(0, f - t0) / FPS
            return tuple(p0 + Vector((0, -1.8 * t, -4.9 * t * t * 1.4)))
        bake(o, F0, F1, loc=L, rot=lambda f, t0=t0, wz=wz: (-260 * ease_in(seg(f, t0, t0 + 30), 1.3), 0, wz * seg(f, t0, t0 + 30)))
        hide_tree(o, F0, F1, lambda f, t0=t0: f > t0 + 34)
    asm = F['sign_letters'][:-4]
    xmax = max(o.location.x for o in asm); shift = 9.6 - xmax
    for o in asm:
        p0 = o.location.copy()
        bake(o, F0, F1, loc=lambda f, p0=p0: (p0.x + shift * back_out(seg(f, LF + 4, LF + 12), 1.2), p0.y, p0.z))
    cl = empty('class81', None, (-6.4, FY + .05, 14.2))
    box((6.6, .2, 2.6), lacquer('indigo', rough=.3), .06, parent=cl, loc=(0, .1, 0), name='c81board')
    g81, L81 = letters('CLASS 8-I', lacquer('ivory', rough=.25), 'impact.ttf', 1, .25, .03, 3, 1.05, 8, parent=cl, loc=(-.32, -.12, 0), width=5.1)
    groups = [glow('#ffe08a', 0.0, 'c81bulb%d' % k) for k in range(8)]
    pts = [(x, -.05, z) for x in np.arange(-3.1, 3.11, .31) for z in (-1.15, 1.15)] + [(x, -.05, z) for x in (-3.2, 3.2) for z in np.arange(-.9, .95, .31)]
    pts.sort(key=lambda p: (p[0], p[2]))
    for k in range(8):
        tile(ball_me(.075, 10, 6), [TRS(p) for j, p in enumerate(pts) if j % 8 == k], 'c81bulbs', None, groups[k], parent=cl)
        glow_anim(groups[k], F0 - 1, F1 + 1, lambda f, k=k: 0.0 if f < C81 + k * 1.2 else 16 + 6 * ((int(f / 3) + k) % 2))
    bake(cl, F0, F1, loc=lambda f: (-6.4, FY + .05, 14.2 + 4 * (1 - back_out(seg(f, C81 - 8, C81), 1.3))))
    hide_tree(cl, F0, F1, lambda f: f < C81 - 8)
    # --- BUILT TO ORDER flips to BUILT DIFFERENT
    old = [o for o in bpy.data.objects if o.name.split('.')[0] in ('bto_plate', 'bto_frame', 'bto_bolts')] + [F['bto']]
    for o in old:
        o.rotation_mode = 'XYZ'
        bake(o, F0, F1, rot=lambda f: (90 * ease_in(seg(f, BDF - 6, BDF - 1)), 0, 0))
        hide_tree(o, F0, F1, lambda f: f >= BDF - 1)
    nb, Lb, gb = sign('BUILT DIFFERENT', 6.9, 1.25, (0, FY - .32, 5.55), '#F6E9CF', 'rani', era='now', name='bdiff', fill=.9)
    bake(nb, F0, F1, rot=lambda f: (-90 * (1 - back_out(seg(f, BDF - 1, BDF + 5), 1.7)), 0, 0))
    hide_tree(nb, F0, F1, lambda f: f < BDF - 1)
    # --- carnival dressing
    flag_me = plate_me([(-.18, 0), (.18, 0), (0, -.36)], .01, .002, 1)
    paper_m = [paper(c, .15, .5, .3) for c in ['vermilion', 'marigold', 'rani', 'parrot', 'sky', 'lemon']]
    for a, b, sag in (((-12, FY - .5, 11.6), (12, FY - .5, 11.6), 1.0), ((-11.5, FY - .55, 4.6), (-3.2, FY - .55, 4.6), .5), ((3.2, FY - .55, 4.6), (11.5, FY - .55, 4.6), .5)):
        path = catenary(a, b, sag)
        tube(path, plain('#EDE3CF', .7), .02, 6, name='buntingstring')
        L = [path[0].lerp(path[-1], 0)]
        n = int((Vector(b) - Vector(a)).length / .55)
        for k in range(n):
            u = (k + .5) / n; p = Vector(a).lerp(Vector(b), u) - Vector((0, 0, sag * 4 * u * (1 - u)))
            obj(flag_me, 'flag', paper_m[k % 6], None, tuple(p), (0, 0, 0))
    marig = lacquer('marigold', grain=0, rough=.55, coat=.2)
    gpath = catenary((-2.25, FY - .5, GATE_H + .1), (2.25, FY - .5, GATE_H + .1), .9, 30)
    tile(ball_me(.11, 10, 6), [TRS(p, (0, 0, 0), 1 + .15 * math.sin(i)) for i, p in enumerate(gpath)], 'garland', None, marig)
    for s in (-1, 1):
        tile(ball_me(.1, 10, 6), [TRS((s * 2.1, FY - .5, z)) for z in np.arange(.3, 4.2, .2)], 'garlandpost', None, marig)
    balloons = []
    for k in range(10):
        s = -1 if k % 2 else 1
        base = Vector((s * (2.6 + .2 * (k // 2)), FY - .9, 1.0)); top = base + Vector((s * rng.uniform(.1, .8), -rng.uniform(.1, .5), rng.uniform(2.5, 4.0)))
        b = ball(1.0, lacquer(BRIGHT[k % len(BRIGHT)], grain=0, rough=.15), 24, 16, loc=tuple(top), scale=(.32, .32, .4), name='balloon')
        ph = rng.uniform(0, 6)
        bake(b, F0, F1, loc=lambda f, top=top, ph=ph: tuple(top + Vector((.08 * math.sin(f / 12 + ph), 0, .06 * math.sin(f / 9 + ph)))), step=2)
        tube([tuple(base), tuple(top - Vector((0, 0, .4)))], plain('#EDE3CF', .7), .006, 4, name='balloonstring')
    # coloured chimney smoke
    P = puffs(6, 11)
    for ci, top in enumerate(F['chimney_tops'][:2]):
        for j in range(16):
            born = -150 + j * 10 + ci * 3
            ob = obj(P[(j + ci) % 6], 'plume', holi(HOLI[(j + ci) % len(HOLI)]), None, tuple(top), (j * 33, j * 17, j * 51), .2)
            bake(ob, F0, F1, loc=lambda f, top=top, born=born: tuple(top + Vector((.55 * ((f - born) / FPS) ** 2 + 1.0 * (f - born) / FPS, .4 * (f - born) / FPS, 2.1 * (f - born) / FPS))),
                 scale=lambda f, born=born: .9 + 1.1 * (f - born) / FPS, step=3)
    # --- children dancing in the yard; the hero, nearest, looks back at us and grins
    belt = F['slats']; s0 = belt.location.copy()
    bake(belt, F0, F1, loc=lambda f: (s0.x, s0.y + f / FPS * .5, s0.z))
    kids = []
    for k in range(16):
        side = -1 if k % 2 else 1
        x = side * rng.uniform(1.6, 6.5); y = rng.uniform(-1.0, 7.5)
        sp = kid_spec(1800 + k * 3)
        K = kid(sp, 'dancer', loc=(x, y, 0), rot=(0, 0, rng.uniform(-40, 40)))
        kids.append((K, x, y, rng.uniform(0, 12), rng.choice(['hop', 'spin', 'wave'])))
    for j, (x, y) in enumerate(((-.5, -1.2), (.5, .3), (-.5, 1.8), (.5, 3.3), (-.5, 4.8))):
        K = kid(kid_spec(1900 + j), 'beltdancer', loc=(x, y, BELT_Z), rot=(0, 0, 180 if j else 180))
        kids.append((K, x, y, rng.uniform(0, 12), 'hop'))
    for K, x, y, ph, style in kids:
        z0 = K['root'].location.z; r0 = math.degrees(K['root'].rotation_euler.z)
        bake(K['root'], F0, F1, loc=lambda f, x=x, y=y, ph=ph, z0=z0: (x, y, z0 + .12 * abs(math.sin(math.pi * (f + ph) / BEAT))),
             rot=lambda f, ph=ph, r0=r0, style=style: (0, 0, r0 + (f * 9 if style == 'spin' else 12 * math.sin(math.pi * (f + ph) / (2 * BEAT)))), step=1)
        bake(K['armR'], F0, F1, rot=lambda f, ph=ph: (-160 + 12 * math.sin(math.pi * (f + ph) / BEAT), -10, 0), step=1)
        bake(K['armL'], F0, F1, rot=lambda f, ph=ph, style=style: (-165 if style == 'wave' else -40, 20 + 25 * math.sin(TAU * (f + ph) / 14), 0), step=1)
    H = kid(KIDS['hero'], 'hero', loc=(-.5, -1.35, BELT_Z), rot=(0, 0, 180 - 34))
    bake(H['head'], F0, F1, rot=lambda f: (4, 0, -78 * (1 - ease_io(seg(f, 30, 42)))))
    bake(H['root'], F0, F1, loc=lambda f: (-.5, -1.35, BELT_Z + .1 * abs(math.sin(math.pi * f / BEAT)) * seg(f, 36, 44)),
         rot=lambda f: (0, 0, 180 - 34 * (1 - ease_io(seg(f, 30, 42)))))
    bake(H['armR'], F0, F1, rot=lambda f: (lerp(-62, -168, ease_io(seg(f, 36, 44))) + 8 * math.sin(math.pi * f / BEAT) * seg(f, 44, 50), lerp(30, -6, ease_io(seg(f, 36, 44))), 0))
    bake(H['dream'], F0, F1, rot=lambda f: (lerp(110, 180, ease_io(seg(f, 36, 44))), 0, 0))
    # --- holi cannons: the cloud fills the frame, then drains to S01 grey
    cams = []
    for s in (-1, 1):
        cyl(.3, 1.2, lacquer('rani' if s < 0 else 'peacock'), .04, 24, loc=(s * 3.2, -2.4, 0), rot=(-35, s * 20, 0), name='holicannon')
    cam_end = Vector((.0, -3.5, 1.4))
    mats = [holi(c) for c in HOLI]
    for m in mats:
        set_curve(m.node_tree, 'nodes["DRAIN"].outputs[0].default_value', 0, list(range(F0 - 1, F1 + 2)), [smoothstep(seg(f, FILL - 2, F1)) for f in range(F0 - 1, F1 + 2)])
    for k in range(60):
        s = -1 if k % 2 else 1
        p0 = Vector((s * 3.2, -2.2, .9))
        tgt = cam_end + Vector((rng.uniform(-2.6, 2.9), rng.uniform(2.3, 5.2), rng.uniform(-1.4, 2.8)))
        dl = rng.uniform(0, 14); sz = rng.uniform(.9, 1.8)
        ob = obj(P[k % 6], 'holi', mats[k % len(mats)], None, tuple(p0), (k * 23, k * 41, k * 7), .01)
        def L(f, p0=p0, tgt=tgt, dl=dl):
            u = ease_out(seg(f, PB + dl, FILL + 4), 2.0)
            return tuple(p0.lerp(tgt, u) + Vector((0, 0, 1.2 * math.sin(math.pi * u))))
        bake(ob, F0, F1, loc=L, scale=lambda f, dl=dl, sz=sz: .01 if f < PB + dl else .2 + sz * ease_out(seg(f, PB + dl, FILL), 1.5),
             rot=lambda f, k=k: (k * 23 + f * 1.2, k * 41 + f * .8, k * 7))
    # light sags toward the S01 smog at the very end, so the cut into S01 frame 0 matches
    light_anim(sn, F0, F1, lambda f: lerp(4.2, 2.8, smoothstep(seg(f, FILL - 4, F1))))
    cam = camera((.016, -2.81, 1.31), (0, 7, 4.45), 16, 8)
    def cl(f):
        t = ease_io(seg(f, 0, PB), 1.5)
        p = Vector((.016, lerp(-2.81, -4.6, t), lerp(1.31, 1.5, t)))
        u = ease_in(seg(f, PB, FILL + 6), 1.6)
        return tuple(p.lerp(cam_end, u) + shake(f, [(LF + 6, .02), (PB, .03)], 9, 6) + wander(f, .01, .3, 18))
    bake_camera(cam, F0, F1, cl, lambda f: lerp((0, 7, 4.45), (0, 7, 5.6), ease_io(seg(f, 0, 70))) if f < PB else lerp((0, 7, 5.6), (0, 4, 2.0), ease_io(seg(f, PB, FILL))),
                focus=lambda f: (0, 10, 5) if f < PB else (0, 1.5, 1.6))
    return sc

if __name__ == '__main__':
    run('s18', build, blend_look('now', 'then', FILL - 2, F1), default_frames='0,30,48,62,96,110,150,170,184,191')
