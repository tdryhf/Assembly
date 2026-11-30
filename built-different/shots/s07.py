"""
S07 . INT 1986 . LOG KYA KAHENGE?  72 frames, THEN.
Events: sign_flicker_on 4, heads_snap 24, glasses_flash 30, spotlight_shrinks 48.
A little girl dances in a pool of light. Beyond her, tiers of grey grown-ups sit with their backs to her. A red neon
buzzes on: LOG KYA KAHENGE? (4). Every head snaps round at once (24). Their glasses flash (30). She falters, stops, and the
spotlight closes in on her (48) until she is a small hunched thing in a small circle.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s07'); F0, F1 = T.F0, T.F1
NEON, SNAP, FLASH, SHRINK = T['sign_flicker_on'], T['heads_snap'], T['glasses_flash'], T['spotlight_shrinks']
DANCER = dict(girl=True, skin='walnut', top='marigold', bottom='rani', trim='lemon', hair='girl', bun=False, plaits=True,
              ribbon='parrot', dream=None, hair_c='hair')

def build():
    sc = reset(); rng = random.Random(707)
    box((60, 60, .2), concrete('#3b3d38', .3, .8, .5, '#1d1e1b'), 0, loc=(0, 10, -.1), name='floor')
    world('#141917', '#1d2421', '#090a09', .25, mist=(6, 30))
    stone = concrete('#45473f', .6, .9)
    for r in range(5):
        box((22, 1.3, .5 * (r + 1)), stone, .02, loc=(0, 3.4 + 1.25 * r, .25 * (r + 1)), name='tier')
    box((24, .3, 6), brickmat('#3c2c25', '#1b1411', .8), 0, loc=(0, 10.2, 3), name='backwall')
    glint = glow('#e6f1f4', 0.0, 'glint')
    glow_anim(glint, F0 - 1, F1 + 1, lambda f: 0.0 if f < FLASH else 60 * math.exp(-(f - FLASH) / 2.2) + .3 * (f >= FLASH))
    heads = []
    for r in range(4):
        for c in range(11):
            x = -6.0 + c * 1.2 + (.6 if r % 2 else 0) + rng.uniform(-.1, .1)
            if abs(x) > 6.4: continue
            y = 3.25 + 1.25 * r; z = .5 * (r + 1)
            spec = dict(girl=rng.random() < .45)
            K = adult(spec, 'adult', loc=(x, y, z), rot=(0, 0, 180 + rng.uniform(-6, 6)), glasses=rng.random() < .55, glass_mat=glint,
                      moustache=(not spec['girl']) and rng.random() < .5, bindi='dolldark' if spec['girl'] else None, mood='flat',
                      scale=1.5)
            jit = rng.choice([0, 0, 0, 1, -1])
            bake(K['head'], F0, F1, rot=lambda f, jit=jit: (8 * seg(f, SNAP + jit, SNAP + jit + 2) - 3 * spring(f, SNAP + jit + 2, 1, 5, 9), 0,
                                                       180 * back_out(seg(f, SNAP + jit - 2, SNAP + jit + 1), 1.2)))
            heads.append(K)
    # the neon
    g, L, nm = neon('LOG KYA KAHENGE?', (0, 9.9, 5.2), 9.0, '#ff3524', 'arialbd.ttf')
    def neon_s(f):
        if f < NEON: return 0.0
        k = [1, 0, 1, .2, 0, 1, 1, .4, 1][min(int(f - NEON), 8)]
        return 14 * k * (1 + .03 * math.sin(f * 2.7))
    glow_anim(nm, F0 - 1, F1 + 1, neon_s)
    red = area((0, 8.8, 5.0), (0, 4, 1.5), 9, 0, '#ff3524', 1.2, name='neonspill')
    light_anim(red, F0, F1, lambda f: 450 * neon_s(f) / 14)
    # the dancer: twirls, falters at the snap, stops at the flash, curls up as the light closes in
    K = kid(DANCER, 'dancer', loc=(0, -.9, 0))
    def spin_a(f):
        # angle integrates a speed that falls to zero between SNAP and FLASH; she ends facing the crowd (180)
        w0 = 24.0
        if f <= SNAP: return w0 * f
        a1 = w0 * SNAP; d = FLASH + 2 - SNAP
        u = seg(f, SNAP, FLASH + 2)
        a = a1 + w0 * d * (u - u * u / 2)
        end = a1 + w0 * d / 2
        tgt = math.ceil((end - 180) / 360) * 360 + 180
        return a + (tgt - end) * smoothstep(u)
    bake(K['root'], F0, F1, loc=lambda f: (0, -.9 + .25 * ease_io(seg(f, SHRINK, SHRINK + 14)), .05 * abs(math.sin(math.pi * f / 6)) * (1 - seg(f, SNAP, SNAP + 6))),
         rot=lambda f: (0, 0, spin_a(f)))
    bake(K['armL'], F0, F1, rot=lambda f: (lerp(-30, -55, seg(f, SHRINK, SHRINK + 10)), lerp(70 + 15 * math.sin(f / 3), -25, ease_io(seg(f, SNAP + 2, FLASH + 6))), 0))
    bake(K['armR'], F0, F1, rot=lambda f: (lerp(-30, -55, seg(f, SHRINK, SHRINK + 10)), lerp(-70 - 15 * math.sin(f / 3), 25, ease_io(seg(f, SNAP + 2, FLASH + 6))), 0))
    bake(K['head'], F0, F1, rot=lambda f: (-14 * (1 - seg(f, SNAP, SNAP + 6)) + 26 * ease_io(seg(f, SHRINK, SHRINK + 14)), 0, 0))
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'happy') if f < SNAP + 3 else ((k != 'o') if f < SHRINK else (k != 'sad')))
    # ghungroo: little brass bells round her hem
    for i in range(12):
        a = TAU * i / 12
        ball(.018, metal('brass', .25), 10, 6, parent=K['root'], loc=(math.cos(a) * .15, math.sin(a) * .15, .06), name='ghungroo')
    # the spotlight
    sp = spot((0, -.9, 7.0), (0, -.9, 0), 2600, 3600, 26, .25, .05, 'spot')
    fr = list(range(F0 - 1, F1 + 2))
    set_curve(sp.data, 'spot_size', 0, fr, [rad(lerp(26, 6.5, ease_io(seg(f, SHRINK, SHRINK + 16)))) for f in fr])
    cone = lightcone(.12, 3.2, 7.0, shaft('#ffe2b0', .55, 2.2), loc=(0, -.9, 7.0))
    bake(cone, F0, F1, scale=lambda f: (lerp(1, .26, ease_io(seg(f, SHRINK, SHRINK + 16))), lerp(1, .26, ease_io(seg(f, SHRINK, SHRINK + 16))), 1))
    area((0, -6, 3), (0, 4, 1.5), 10, 60, 7000, name='coldfill')
    area((0, 12, 6), (0, 4, 1.5), 12, 140, 7600, name='rim')
    cam = camera((.55, -4.7, 1.05), (0, 4, 2.1), 26, 5)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.55 - .2 * seg(f, 0, F1), -4.7 + .9 * ease_io(seg(f, SNAP, F1 + 10)), 1.05)) + shake(f, [(SNAP, .02)], 10, 8)),
                lambda f: (0, lerp(4, 1.5, ease_io(seg(f, SHRINK, F1 + 6))), lerp(2.1, 1.2, ease_io(seg(f, SHRINK, F1 + 6)))),
                focus=lambda f: (0, lerp(5.5, -.9, ease_io(seg(f, SHRINK - 4, SHRINK + 8))), 1.6))
    return sc

if __name__ == '__main__':
    run('s07', build, 'then', default_frames='0,4,12,22,26,31,48,60,71')
