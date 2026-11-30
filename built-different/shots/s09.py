"""
S09 . INT 1986 . The last child.  72 frames, BREAK.  Events: press_starts 0, eyes_shut 30, lifts_rocket 48.
Everyone else is grey now. The hero stands alone under the die, hugging her paper rocket. The press starts to creep down.
A red beacon sweeps. She squeezes her eyes shut (30). Then, eyes still shut, she lifts the rocket up at it (48).
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *

T = timing('s09'); F0, F1 = T.F0, T.F1
SHUT, LIFT = T['eyes_shut'], T['lifts_rocket']

def ram_z(f):
    """slow creep: -0.0 at 0 -> -1.25 at the end of the shot (continues in S11)"""
    return -1.25 * ease_in(seg(f, 0, F1 + 30), 1.4) / ease_in(seg(F1, 0, F1 + 30), 1.4) * seg(f, 0, F1) if f > 0 else 0.0

def build():
    sc = reset(); rng = random.Random(909)
    H = hall('then', -14, 14, 6.0, seed=9, pillars_front=False, lamps_x=[-8, 8])
    world('#1d2422', '#2c3631', '#0c0e0d', .25, mist=(8, 45))
    P = press('then', (0, 0, 0))
    bake(P['ram'], F0, F1, loc=lambda f: (0, 0, -1.25 * ease_in(seg(f, 0, F1), 1.3)))
    bake(P['flywheel'], F0, F1, rot=lambda f: (90, 0, f * 2.0))
    for j, x in enumerate((-4.2, -2.8, -1.4, 1.4, 2.8, 4.2)):
        doll(['DOCTOR', 'ENGINEER'][j % 2], j % 2 == 0, 'grey', loc=(x, 0, BELT_Z))
    K = kid(KIDS['hero'], 'hero', loc=(0, 0, BELT_Z), mood='flat')
    # hug -> lift
    def armR(f):
        t = back_out(seg(f, LIFT - 2, LIFT + 6), 1.3)
        return (lerp(-64, -172, t), lerp(30, -4, t), 0)
    bake(K['armR'], F0, F1, rot=armR)
    bake(K['armL'], F0, F1, rot=lambda f: (lerp(-58, -14, ease_io(seg(f, LIFT - 2, LIFT + 6))), lerp(-26, 10, ease_io(seg(f, LIFT - 2, LIFT + 6))), 0))
    bake(K['dream'], F0, F1, rot=lambda f: (lerp(110, 180, ease_io(seg(f, LIFT - 2, LIFT + 6))), 0, 0))
    bake(K['head'], F0, F1, rot=lambda f: (lerp(-22, 8, ease_io(seg(f, SHUT - 4, SHUT + 4))) - 30 * ease_io(seg(f, LIFT, LIFT + 8)), 0, 0))
    bake(K['root'], F0, F1, loc=lambda f: (0, 0, BELT_Z), rot=lambda f: (1.2 * math.sin(f * 1.3) * (1 - seg(f, LIFT, LIFT + 4)), 0, 0))
    blink(K, F0, F1, lambda f: ease_io(seg(f, SHUT - 1, SHUT + 2)))
    for k, m in K['mouth'].items():
        bake(m, F0, F1, hide=lambda f, k=k: (k != 'flat') if f < SHUT else ((k != 'sad') if f < LIFT else (k != 'flat')))
    # the beacon
    bc = empty('beacon', P['root'], (2.3, -.75, 7.3))
    ball(.18, glow('#ff2a12', 12, 'beaconglass'), 20, 12, parent=bc, name='beaconglass')
    for k in range(2):
        s = spot((2.3, -.95, 7.3), (0, -1, 0), 2500, '#ff3a1a', 22, .4, .05, 'beam')
        s.parent = bc; s.location = (0, -.2, 0); s.rotation_mode = 'XYZ'
        bake(s, F0, F1, rot=lambda f, k=k: (70, 0, k * 180 + f * 14))
    area((0, -6, 8), (0, 0, 2), 3, 500, 4200, name='key')
    area((0, -9, 2), (0, 0, 2), 10, 320, 6200, name='fill')
    spot((-.6, -2.4, 2.0), (0, 0, 1.2), 380, 3600, 40, .7, .15, 'herolight')
    area((1.6, -1.2, 1.4), (0, 0, 1.2), .8, 70, 6800, name='herofill')
    cam = camera((.0, -2.6, .9), (0, 0, 1.6), 18, 5)
    bake_camera(cam, F0, F1, lambda f: tuple(Vector((.12 * math.sin(f / 30), -2.6 + .45 * ease_io(seg(f, 0, F1)), .9)) + wander(f, .006, .3, 9)),
                lambda f: (0, 0, lerp(1.6, 1.75, ease_io(seg(f, LIFT, F1)))), focus=lambda f: (0, -.1, 1.2))
    return sc

if __name__ == '__main__':
    run('s09', build, 'break', default_frames='0,20,30,40,48,56,71')
