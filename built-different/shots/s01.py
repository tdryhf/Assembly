"""
S01 . EXT 1986 . The factory.  96 frames (4.0 s), THEN look.
Timeline events (local frames): horn 6, smoke_clears 22, gate_thud 48.

  0      The frame is full of grey cotton smoke (S18's powder cloud ends here, so the loop joins).
  6      HORN: the steam horn on the roof blasts a puff; the factory's round 'eyes' and gate lamps buzz on.
  4-40   The smoke parts like curtains; at 22 the gate and the BUILT TO ORDER plate are clear.
  20-70  The camera tilts up the colossal building to ASSEMBLY LINE. A conveyor of bright toy children rides
         toward the closed, toothed shutter, each one holding a dream up high.
  34-48  The shutter winds up faster and faster and GATE THUD at 48: it slams into its stop, dust drops,
         the camera shakes. The front children roll into the dark mouth, where claws hang (S02).
  60-95  Focus racks to the hero girl, nearest to us. She looks back over her shoulder, and pulls her paper
         rocket in close.

Run (Linux/any, bpy module):   python3 shots/s01.py -- --q draft --frames 0,22,48,95
Run (Windows, Blender 5.2):    blender -b -P shots/s01.py -- --q final --frames all
    --q draft|preview|still|final   --frames all | 0-95 | 0,22,48   --out DIR   --blend FILE.blend   --nograde
"""
import sys, os, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src')); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from kit import *
from cast import *
from sets import *

SHOT = 's01'
TL = json.load(open(os.path.join(ROOT, 'timeline.json')))
SH = next(s for s in TL['shots'] if s['id'] == SHOT)
N, E = SH['len'], SH['events']
HORN, CLEAR, THUD = E['horn'], E['smoke_clears'], E['gate_thud']
F0, F1 = 0, N - 1
BEAT = TL['frames_per_beat']
V = 1.0 / FPS            # belt speed: 1 unit per second toward the gate
CAM_Y0 = -7.1            # the camera rides the belt with the children, at their eye level
HERO_Y0 = -5.1

def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument('--q', default='draft'); p.add_argument('--frames', default='0,22,48,95')
    p.add_argument('--out', default=None); p.add_argument('--blend', default=None)
    p.add_argument('--nograde', action='store_true'); p.add_argument('--spp', type=int, default=None)
    p.add_argument('--pct', type=int, default=None)
    return p.parse_args(a)

def frames(spec):
    if spec == 'all': return list(range(F0, F1 + 1))
    out = []
    for part in spec.split(','):
        if '-' in part:
            a, b = part.split('-'); out += list(range(int(a), int(b) + 1))
        else: out.append(int(part))
    return out

# ------------------------------------------------------------------ build
def build():
    sc = reset()
    F = factory_ext('then')
    rng = random.Random(81)

    # ---- light: smog-filtered backlight, a dirty sky, a weak fill from behind us
    world('#8d968c', '#c4c3ab', '#3a3b35', .9, sharp=.8, mist=(7, 75))
    sun((.70, .52, -.40), 2.8, 4100, 2.0)          # a low smog sun raking across the facade from the left
    area((0, -16, 6), (0, 4, 2), 10, 700, 6200, name='fill')

    # ---- factory wakes on the horn
    eyes = F['eye_glass']
    def eye_str(f):
        if f < HORN: return .12
        t = f - HORN
        flick = [1, .2, 1, .5, 1, .1, 1, 1][min(int(t / 1.5), 7)]
        return (.12 + .62 * smoothstep(t / 10)) * flick + .35 * math.exp(-max(0, f - THUD) / 6) * (f >= THUD)
    glow_anim(eyes, F0 - 1, F1 + 1, eye_str)
    def lamp_k(f):
        if f < HORN + 2: return .08
        t = f - HORN - 2
        return [1, .05, .8, .1, 1, .3, 1][min(int(t / 1.3), 6)]
    for l in F['gate_lamps']:
        e0 = l.data.energy; light_anim(l, F0, F1, lambda f, e0=e0: e0 * lamp_k(f))
    glow_anim(F['bulb_mat'], F0 - 1, F1 + 1, lambda f: 30 * lamp_k(f) + .2)
    F['horn'].rotation_mode = 'XYZ'; r0 = [math.degrees(a) for a in F['horn'].rotation_euler]
    bake(F['horn'], F0, F1, rot=lambda f: (r0[0] + .6 * spring(f, HORN, 1, 13, 6), r0[1] + .5 * spring(f, HORN, 1, 17, 6), r0[2]))

    # ---- the belt
    s0 = F['slats'].location.copy()
    bake(F['slats'], F0, F1, loc=lambda f: (s0.x, s0.y + V * f, s0.z))

    # ---- shutter: winds up 34..48, THUD into its stop, rebounds
    OPEN = 2.93
    sh = F['shutter']; y0 = sh.location.y
    def sh_z(f):
        if f <= THUD: return OPEN * ease_in(seg(f, THUD - 14, THUD), 2.3)
        t = (f - THUD) / FPS
        return OPEN - .12 * math.exp(-9 * t) * abs(math.sin(TAU * 3.2 * t))
    bake(sh, F0, F1, loc=lambda f: (0, y0, sh_z(f)))
    for i, c in enumerate(F['claws']):
        c0 = c.location.copy()
        bake(c, F0, F1, rot=lambda f, i=i: (2.5 * math.sin(f / 9 + i), 0, 4 * math.sin(f / 13 + i * 2)))

    # ---- children
    kids = []
    hero = None
    with into('kids'):
        for col_, x, yb in (('L', -.5, 6.9), ('R', .5, 6.3)):
            for i in range(16):
                y0k = yb - 1.2 * i
                if y0k < CAM_Y0 + 1.9: continue          # nobody behind or right against the lens
                is_hero = (col_ == 'L' and abs(y0k - HERO_Y0) < .01)
                spec = KIDS['hero'] if is_hero else kid_spec(i * 2 + (col_ == 'R') + 5)
                K = kid(spec, 'hero' if is_hero else 'kid', loc=(x, y0k, BELT_Z), rot=(0, 0, 180))
                K['y0'], K['x'], K['seed'] = y0k, x + rng.uniform(-.06, .06), rng.random() * 100
                kids.append(K)
                if is_hero: hero = K
    for K in kids:
        animate_kid(K, V, K is hero)

    # ---- smoke: the curtain at the start, the horn blast, chimney plumes, dust off the lintel
    with into('smoke'):
        P = puffs(6, 11)
        curtain = cotton('#B7B9B1', '#6C706A', .45)
        sm = []
        # tile the view with clumps between the lens and the first children
        for k in range(26):
            row = k // 7; colm = k % 7
            x = -3.6 + colm * 1.2 + rng.uniform(-.3, .3) + (.6 if row % 2 else 0)
            z = .2 + row * 1.35 + rng.uniform(-.25, .25)
            y = -5.3 + rng.uniform(-.6, .9) + row * .35
            s = rng.uniform(.95, 1.35) * (1 + row * .12)
            sm.append((x, y, z, s))
        for k in range(6):          # a few right against the lens
            sm.append((rng.uniform(-1.2, 1.4), -6.3 + rng.uniform(-.1, .2), rng.uniform(.4, 1.9), rng.uniform(.5, .75)))
        cx, cz = .2, 1.9
        for k, (x, y, z, s) in enumerate(sm):
            ob = obj(P[k % len(P)], 'curtain', curtain, None, (x, y, z), (rng.uniform(0, 360), rng.uniform(0, 360), rng.uniform(0, 360)), s)
            d = Vector((x - cx, 0, (z - cz) * .8)); d = d.normalized() if d.length > .05 else Vector((1, 0, .2))
            dist = rng.uniform(5.5, 8.0); start = rng.uniform(1, 7); dur = rng.uniform(26, 38)
            p0 = Vector((x, y, z)); spin_ = Vector((rng.uniform(-40, 40), rng.uniform(-40, 40), rng.uniform(-40, 40)))
            r0_ = Vector([math.degrees(a) for a in ob.rotation_euler])
            def L(f, p0=p0, d=d, dist=dist, start=start, dur=dur):
                t = ease_io(seg(f, start, start + dur), 1.7)
                return tuple(p0 + d * dist * t + Vector((.35, .25, .5)) * t + Vector((0, V * f, 0)))   # drifts along with us
            bake(ob, F0, F1, loc=L, rot=lambda f, r0_=r0_, spin_=spin_: tuple(r0_ + spin_ * f / FPS),
                 scale=lambda f, s=s, start=start: s * (1 + .25 * seg(f, start, start + 40)))
        # horn blast: a fat puff thrown out of the bell, then climbing
        hm = F['horn_mouth']; hd = Matrix.Rotation(rad(-28), 3, 'X') @ Vector((0, 0, 1))
        steam = cotton('#D4D5CD', '#8E928B', .5)
        for k in range(4):
            ob = obj(P[(k + 2) % len(P)], 'hornsteam', steam, None, tuple(hm), (k * 70, k * 40, k * 20), .01)
            dl = k * 1.5
            def L(f, k=k, dl=dl):
                t = max(0.0, f - HORN - dl) / FPS
                return tuple(hm + hd * (2.4 * (1 - math.exp(-3.2 * t)) + .2 * k) + Vector((.9 * t, .5 * t, 1.3 * t * t + .5 * t)))
            bake(ob, F0, F1, loc=L, scale=lambda f, k=k, dl=dl: .01 if f < HORN + dl else .25 + 1.6 * (1 - math.exp(-(f - HORN - dl) / 7)) * (1 - .15 * k) + .02 * (f - HORN),
                 rot=lambda f, k=k: (k * 70 + f * 1.5, k * 40 + f, k * 20))
        # chimney plumes: puffs born every 10 frames, rising and leaning with the wind
        plume = cotton('#9C9E97', '#55594f', .4)
        for ci, top in enumerate(F['chimney_tops']):
            far = ci >= 2
            life, every = 150, (10 if not far else 14)
            for j in range(life // every + 1):
                born = -life + j * every + (ci * 3)
                ob = obj(P[(j + ci) % len(P)], 'plume', plume, None, tuple(top), (j * 33, j * 17, j * 51), .2)
                def L(f, top=top, born=born, far=far):
                    a = (f - born) / FPS
                    return tuple(top + Vector((.55 * a * a + 1.0 * a, .4 * a, 2.1 * a - .06 * a * a)) * (1.6 if far else 1.0))
                def Sc(f, born=born, far=far):
                    a = (f - born) / FPS
                    return (.9 + 1.1 * a) * (1.6 if far else 1.0)
                bake(ob, F0, F1, loc=L, scale=Sc, rot=lambda f, j=j: (j * 33 + f * .8, j * 17, j * 51 + f * .5), step=2)
        # the thud blows a puff of soot out of the shutter slot: bursts outwards, rolls, thins away
        dust = cotton('#4f4d46', '#2c2b27', .25)
        for k in range(6):
            a = (k / 5 - .5) * 2.6
            p0 = Vector((math.sin(a) * 1.2, FY - .45, GATE_H - .1 + rng.uniform(-.2, .3)))
            vel = Vector((math.sin(a) * rng.uniform(3.5, 5.0), -rng.uniform(3.0, 5.0), rng.uniform(-1.2, 1.6)))
            ob = obj(P[k % len(P)], 'soot', dust, None, tuple(p0), (k * 40, k * 20, k * 7), .01)
            def L(f, p0=p0, vel=vel):
                t = max(0, f - THUD) / FPS
                return tuple(p0 + vel * (1 - math.exp(-4.5 * t)) / 4.5 + Vector((0, 0, -.25 * t)))
            def Sc(f, k=k):
                if f < THUD: return .01
                g = (f - THUD)
                return (.2 + 1.0 * (1 - math.exp(-g / 3.0))) * (1 + .12 * (k % 3)) * (1 - .97 * smoothstep(seg(f, THUD + 5, THUD + 18)))
            bake(ob, F0, F1, loc=L, scale=Sc, rot=lambda f, k=k: (k * 40 + 6 * f, k * 20 + 4 * f, k * 7))

    # ---- camera: low behind the children, push in, tilt up the colossus, rack to the hero
    cam = camera((0, CAM_Y0, 1.2), (0, 4, 2.0), 16, 8)
    def cam_loc(f):
        t = ease_io(seg(f, F0, F1 + 12), 1.4)
        p = Vector((-.04 + .06 * t, CAM_Y0 + V * f + .35 * t, 1.16 + .16 * t))
        hop = .006 * abs(math.sin(math.pi * f / BEAT))
        return tuple(p + Vector((0, 0, hop)) + shake(f, [(HORN, .006), (THUD, .055)], 10, 5.5) + wander(f, .010, .35, 3.0))
    def cam_look(f):
        t = ease_io(seg(f, 14, 74), 1.8)
        return lerp((0, 4.0, 2.0), (0, 7.0, 4.45), t)
    def focus(f):
        gate = Vector((0, FY, 3.2))
        hp = hero_world(hero, f)
        return tuple(gate.lerp(hp, ease_io(seg(f, 60, 71), 2.0)))
    bake_camera(cam, F0, F1, cam_loc, cam_look, focus=focus)
    return sc, F, kids, hero

def hero_world(K, f):
    """world position of the hero's head at frame f (analytic, from the same functions that animate her)"""
    return Vector((K['x'], K['y0'] + f / FPS, BELT_Z + .80))

def animate_kid(K, V, is_hero=False):
    r = random.Random(K['seed'])
    ph = r.uniform(0, TAU); sw = r.uniform(1.0, 2.6); x = K['x']; y0 = K['y0']
    look_up = r.uniform(8, 20); yaw = r.uniform(-14, 14)
    pose = r.choice(['high', 'high', 'high', 'chest', 'wave'])
    bounce_amp = r.uniform(.008, .016)
    def bounce(f):          # tiny hop on the beat (the machine groove)
        return bounce_amp * abs(math.sin(math.pi * (f + ph) / BEAT)) + .002 * math.sin(f * 2.7 + ph)
    if is_hero:
        sg = 1 if x > 0 else -1               # turn toward the lens
        def root_rot(f):
            turn = sg * 34 * ease_io(seg(f, 63, 75), 2)
            return (math.sin(f / 11 + ph) * 1.2, 0, 180 + turn)
        bake(K['root'], F0, F1, loc=lambda f: (x, y0 + V * f, BELT_Z + bounce(f)), rot=root_rot)
        bake(K['head'], F0, F1, rot=lambda f: (-14 * (1 - seg(f, 62, 72)) + 4 * seg(f, 62, 72), 0, sg * 78 * back_out(seg(f, 64, 76), 1.3)))
        # rocket raised high ... then pulled in to her chest as she looks back
        def armR(f):
            t = ease_io(seg(f, 62, 76), 2)
            return (lerp(-160 + 6 * math.sin(f / 6), -62, t), lerp(-8, 30, t), 0)
        bake(K['armR'], F0, F1, rot=armR)
        bake(K['armL'], F0, F1, rot=lambda f: (lerp(-20, -58, ease_io(seg(f, 64, 78))), lerp(8, -26, ease_io(seg(f, 64, 78))), 0))
        bake(K['dream'], F0, F1, rot=lambda f: (180 - 70 * ease_io(seg(f, 64, 78)), 0, 0))
        set_mood(K, 'flat', F0, F1, at=67)
        return
    bake(K['root'], F0, F1, loc=lambda f: (x, y0 + V * f, BELT_Z + bounce(f)),
         rot=lambda f: (math.sin(f / 13 + ph) * 1.5, math.sin(f / 9 + ph) * sw, 180 + yaw * .3))
    bake(K['head'], F0, F1, rot=lambda f: (-look_up + 3 * math.sin(f / 17 + ph), math.sin(f / 21 + ph) * 4, yaw + 6 * math.sin(f / 25 + ph)))
    if pose == 'high':
        bake(K['armR'], F0, F1, rot=lambda f: (-158 + 7 * math.sin(math.pi * (f + ph) / BEAT), -6, 0))
        bake(K['armL'], F0, F1, rot=lambda f: (-10 + 4 * math.sin(f / 10 + ph), 10, 0))
    elif pose == 'chest':
        bake(K['armR'], F0, F1, rot=lambda f: (-75 + 4 * math.sin(f / 8 + ph), 28, 0))
        bake(K['armL'], F0, F1, rot=lambda f: (-70, -30, 0))
        bake(K['dream'], F0, F1, rot=lambda f: (110, 0, 0))
    else:   # dream up in the right hand, waving the left
        bake(K['armR'], F0, F1, rot=lambda f: (-150, -10, 0))
        bake(K['armL'], F0, F1, rot=lambda f: (-165, 22 + 26 * math.sin(TAU * (f + ph) / 14), 0))

# ------------------------------------------------------------------ render
def main():
    A = args()
    t0 = time.time()
    sc, F, kids, hero = build()
    print('built in %.1fs, %d objects' % (time.time() - t0, len(bpy.data.objects)))
    out = A.out or os.path.join(ROOT, 'renders', SHOT, A.q)
    os.makedirs(out, exist_ok=True)
    setup_render(A.q, F0, F1, spp=A.spp, pct=A.pct)
    if A.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend), compress=True)
    grade = None
    if not A.nograde:
        try:
            import grade as G; grade = G; os.makedirs(os.path.join(out, 'png'), exist_ok=True)
        except Exception as e: print('no grading:', e)
    for f in frames(A.frames):
        sc.frame_set(f)
        path = exr_path(out, SHOT, f); sc.render.filepath = path
        t = time.time(); bpy.ops.render.render(write_still=True)
        msg = 'frame %d  %.1fs' % (f, time.time() - t)
        if grade:
            rgb, mist = grade.read_exr(path)
            grade.write(os.path.join(out, 'png', '%04d.png' % f), grade.grade_array(rgb, mist, 'then', f))
            if os.environ.get('BD_EXR_DIR'): os.remove(path)
        print(msg, flush=True)

if __name__ == '__main__':
    main()
