"""
S11 . INT 1986 . The die breaks.  72 frames, BREAK.
Events: brake_screech 0, halt 8, silence_from 12, crack_1 24, crack_2 33, crack_3 40, shatter 48.
Looking up past the hero's shut eyes: the die screeches down and stops a hair above the tip of her paper rocket (8).
Silence. A crack of gold light splits the iron (24), another (33), a web (40), and the die bursts into sunlight (48).
She opens her eyes.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s11'); F0, F1 = T.F0, T.F1
HALT, C1, C2, C3, SH = T['halt'], T['crack_1'], T['crack_2'], T['crack_3'], T['shatter']

def build():
    sc = reset(); rng = random.Random(1111)
    hall('then', -14, 14, 6.0, seed=9, pillars_front=False, lamps_x=[-8, 8])
    world('#1d2422', '#2c3631', '#0c0e0d', .25, mist=(8, 45))
    P = press('then', (0, 0, 0))
    for o in meshes_under(P['ram']):
        if o.name.startswith('die'): o.hide_render = True; o.hide_viewport = True
    K = kid(KIDS['hero'], 'hero', loc=(0, 0, BELT_Z), mood='flat')
    bake(K['armR'], F0, F1, rot=lambda f: (-172, -4, 0)); bake(K['armL'], F0, F1, rot=lambda f: (-14, 10, 0))
    bake(K['dream'], F0, F1, rot=lambda f: (180, 0, 0))
    bake(K['head'], F0, F1, rot=lambda f: (-30 - 6 * ease_io(seg(f, SH, SH + 10)), 0, 0))
    blink(K, F0, F1, lambda f: 1 - ease_io(seg(f, SH + 4, SH + 8)))
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'flat') if f < SH + 6 else ((k != 'o') if f < SH + 14 else (k != 'happy')))
    for j, x in enumerate((-2.8, -1.4, 1.4, 2.8)):
        doll(['DOCTOR', 'ENGINEER'][j % 2], j % 2 == 0, 'grey', loc=(x, 0, BELT_Z))
    # where is the rocket's tip?
    sc.frame_set(0); bpy.context.view_layer.update()
    nose = [o for o in bpy.data.objects if o.name.startswith('rk_nose')][0]
    tip = max((nose.matrix_world @ Vector(c)).z for c in nose.bound_box)
    tipxy = nose.matrix_world.translation
    halt_z = tip + .025 - 3.9
    def ram(f):
        if f < HALT: return halt_z + .5 * (1 - ease_out(seg(f, -2, HALT), 2.2))
        return halt_z + .012 * math.exp(-(f - HALT) / 1.5) * math.sin((f - HALT) * 3)
    bake(P['ram'], F0, F1, loc=lambda f: (0, 0, ram(f)))
    # the shattering bell, riding the ram
    holder = empty('bellholder', P['ram'], (0, 0, 3.9))
    steel = metal('steel', .35, .6, .45)
    shards, cracks = bell_shards(steel, holder)
    cap = lathe([(.66, 1.6), (.5, 1.75), (.18, 1.8), (.18, 2.3)], steel, 48, parent=holder, name='bellcap', cap=True)
    gold = glow('#ffcf7a', 0.0, 'crackgold')
    glow_anim(gold, F0 - 1, F1 + 1, lambda f: 0 if f < C1 else 40 + 60 * seg(f, C1, SH) + 20 * math.sin(f * 1.7))
    # which cracks open at which event
    order = list(range(len(cracks))); rng.shuffle(order)
    vs = [k for k in order if cracks[k][0] == 'v' and cracks[k][1] == 0]
    sets = {C1: vs[:2], C2: vs[2:5] + [k for k in order if cracks[k][0] == 'v' and cracks[k][1] == 1][:3],
            C3: [k for k in order if k not in vs[:5]]}
    for ev, ks in sets.items():
        for k in ks:
            _, b, i, pts = cracks[k]
            jag = [(p[0], p[1], p[2]) for p in pts]
            ob = tube(jag, gold, .006, 6, parent=holder, name='crack')
            hide_tree(ob, F0, F1, lambda f, ev=ev: f < ev or f >= SH)
    # shards burst outwards and down
    for ob, c, b, i in shards:
        d = Vector((c.x, c.y, 0)).normalized()
        d = Vector((d.x, max(d.y, .25), 0)).normalized()
        v = d * rng.uniform(2.5, 5.0) + Vector((0, 0, rng.uniform(.2, 2.4)))
        w = Vector((rng.uniform(-900, 900), rng.uniform(-900, 900), rng.uniform(-600, 600)))
        bake(ob, F0, F1, loc=lambda f, c=c, v=v: tuple(c + v * (max(0, f - SH) / FPS) + Vector((0, 0, -4.9 * (max(0, f - SH) / FPS) ** 2))),
             rot=lambda f, w=w: tuple(w * max(0, f - SH) / FPS))
    w = Vector((0, 0, 900))
    bake(cap, F0, F1, loc=lambda f: (0, .4 * max(0, f - SH) / FPS, 2.5 * max(0, f - SH) / FPS))
    # sunlight inside the bell: leaks through the cracks, then floods everything
    sunball = ball(1.0, glow('#ffe1a0', 0.0, 'sunball'), 32, 20, parent=holder, loc=(0, 0, .8), scale=.3, name='sunball')
    glow_anim(sunball.data.materials[0], F0 - 1, F1 + 1, lambda f: 0 if f < SH - 1 else 8 + 10 * ease_out(seg(f, SH - 1, SH + 3)) + 120 * ease_in(seg(f, SH + 8, F1), 2.5))
    bake(sunball, F0, F1, scale=lambda f: .3 if f < SH else .3 + .3 * ease_out(seg(f, SH, SH + 8)))
    inner = point((0, 0, 3.9 + halt_z + .8), 0, '#ffd18a', .2, 'inner')
    light_anim(inner, F0, F1, lambda f: 0 if f < C1 else (60 + 140 * seg(f, C1, SH)) if f < SH else 600 + 12000 * ease_in(seg(f, SH, F1), 2.5))
    pm = Vector((0, 0, 0))
    key = spot((.9, -2.4, 1.3), (0, 0, 1.6), 260, 3600, 45, .7, .15, 'key')
    light_anim(key, F0, F1, lambda f: 260 * (1 - .6 * seg(f, HALT + 4, C1)))
    area((0, -6, 2), (0, 0, 2), 6, 140, 6200, name='fill')
    beacon = area((2.5, -1, 4), (0, 0, 2), 1, 0, '#ff3a1a', name='redbeacon')
    light_anim(beacon, F0, F1, lambda f: 0 if f > HALT + 2 else 300 * (.5 + .5 * math.sin(f * 1.2)))
    cam = camera((.62, -1.15, 1.0), (tipxy.x, 0, tip - .05), 24, 4)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.62 - .12 * ease_io(seg(f, HALT, SH)), -1.15 + .2 * ease_io(seg(f, HALT, SH)), 1.0))
                                             + shake(f, [(HALT, .02), (C1, .004), (C2, .006), (C3, .008), (SH, .06)], 10, 6)),
                lambda f: (tipxy.x * .6, 0, tip - .05 + .1 * ease_io(seg(f, SH, F1))), focus=lambda f: (tipxy.x, tipxy.y, tip))
    return sc

if __name__ == '__main__':
    run('s11', build, 'break', default_frames='0,8,20,26,35,42,48,52,60,71')
