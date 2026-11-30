"""
cast.py : the toy children of BUILT DIFFERENT and the dreams they carry.

Peg-doll children in the lac-turned toy tradition: one turned body painted in bands, a varnished-wood head
with PAINTED hair (a material mask, like real lacquer toys), bead eyes, a painted mouth, capsule arms.
1 unit = one child. Root sits between the feet. Faces -Y.

    k = kid(KIDS['hero'], parent=..., loc=..., rot=(0, 0, 180))
    k['armR'], k['head'], k['mouth']['sad'] ...   -> animate with kit.bake()

Arm rotation (degrees, local): X<0 swings the hand forward (toward -Y), X=-180 is straight up.
Y swings it out to the side (armR: Y<0 is outwards, armL: Y>0 is outwards).
"""
from kit import *
from kit import _fibre

SKINS = ['beech', 'teak', 'sheesham', 'walnut']
BRIGHT = ['marigold', 'vermilion', 'rani', 'parrot', 'peacock', 'indigo', 'sky', 'coral', 'mint', 'lemon', 'plum']

# ------------------------------------------------------------------ materials
@cached
def head_mat(skin_c='teak', hair_c='hair', style='girl', blush=.55, fringe=.42):
    """varnished wood head with painted lacquer hair (object space of the UNIT sphere head)."""
    nt = NT('head'); p = nt.coord('Object'); x, y, z = nt.sep(p)
    b = col(skin_c)
    fib = nt.smooth(_fibre(nt, p, 'Z', 26, .05), .45, .85)
    sk = nt.mix(nt.mul(fib, .12), b, scalec(b, .5))
    sk = nt.mix(nt.smooth(nt.noise(p, 2.2, 2), .4, .8, 0, .16), sk, mixc(scalec(b, 1.15), '#ff9a60', .06))
    if blush:
        pn = nt.vm('NORMALIZE', p); masks = []
        for s in (-1, 1):
            az, el = .62, -.30
            d = (s * math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
            masks.append(nt.smooth(nt.vm('DISTANCE', pn, d), .30, .07))
        sk = nt.mix(nt.mul(nt.m('MAXIMUM', *masks), blush), sk, nt.mix(.55, sk, '#E4574B'))
    # hair mask: a wavy fringe in front, down the back to `low`
    low = {'girl': -.62, 'boy': -.18, 'bob': -.40}[style]
    wav = nt.mul(nt.m('SINE', nt.mul(x, 11.0)), .035)
    front = nt.smooth(nt.sub(z, wav), fringe - .02, fringe + .02)
    back = nt.mul(nt.smooth(y, -.22, -.08), nt.smooth(z, low, low + .05))
    side = nt.mul(nt.smooth(nt.plus(nt.mul(y, .7), z), .02, .10), nt.smooth(z, .05, .12))
    m = nt.m('MAXIMUM', nt.m('MAXIMUM', front, back), side)
    hb = col(hair_c)
    strands = nt.noise(nt.map(p, scale=(26, 26, 2.5)), 1.0, 3, .6)
    hc = nt.mix(nt.smooth(strands, .35, .75, 0, .5), hb, scalec(hb, 2.2))
    c = nt.mix(m, sk, hc)
    nrm = nt.bump(nt.plus(nt.mul(fib, .02), nt.mul(nt.mul(strands, m), .5)), .25, .004)
    ro = nt.mixf(m, .42, .30)
    return nt.done(nt.bsdf(base=c, rough=ro, coat=nt.mixf(m, .55, 1.0), coat_r=nt.mixf(m, .18, .06), normal=nrm,
                           sss=nt.mixf(m, .10, 0.0), sss_r=(1, .35, .18), sss_s=.03, spec=.45))

# ------------------------------------------------------------------ the children
KIDS = {
    # the hero: the girl with the paper rocket (s02 hides it, s09 hugs it, s14 launches it)
    'hero': dict(girl=True, skin='sheesham', top='rani', bottom='rani', trim='marigold', hair='girl', bun=False, plaits=True,
                 ribbon='marigold', dream='rocket'),
}

def kid_spec(seed):
    """a random but tasteful child"""
    r = random.Random(seed * 7919 + 13)
    girl = r.random() < .5
    top = r.choice(BRIGHT); bottom = r.choice([c for c in BRIGHT if c != top]); trim = r.choice([c for c in BRIGHT if c not in (top, bottom)] + ['ivory', 'white'])
    return dict(girl=girl, skin=r.choice(SKINS), top=top, bottom=top if girl and r.random() < .5 else bottom, trim=trim,
                hair='girl' if girl and r.random() < .7 else ('bob' if girl else 'boy'), bun=girl and r.random() < .35,
                plaits=girl and r.random() < .45, ribbon=r.choice(BRIGHT), dream=r.choice([d for d in DREAMS if d != 'rocket']), seed=seed,
                hair_c=r.choice(['hair', 'hair', 'hairbrown']))

def _sphere_pt(az, el, r=1.0):
    return Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * r

def _mouth_path(kind, n=9):
    """painted mouth on the unit sphere"""
    out = []
    for i in range(n):
        t = i / (n - 1) * 2 - 1                       # -1..1
        if kind == 'happy': az, el = t * .26, -.30 - .09 * (1 - t * t)
        elif kind == 'sad': az, el = t * .20, -.40 + .07 * (1 - t * t)
        elif kind == 'flat': az, el = t * .17, -.36
        else:                                          # 'o' : small open ring
            a = (i / (n - 1)) * TAU; az, el = .07 * math.cos(a), -.36 + .075 * math.sin(a)
        out.append(_sphere_pt(az, el, 1.004))
    return out

_ME = {}
def _m(key, fn):
    if key not in _ME: _ME[key] = fn()
    return _ME[key]

def kid(spec=None, name='kid', parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, mood='happy', dream=True):
    """build one child. Returns dict of handles: root, body, head, armL, armR, handL, handR, mouth{happy,sad,flat,o}, dream, spec"""
    S = dict(girl=True, skin='teak', top='vermilion', bottom='peacock', trim='marigold', hair='girl', bun=False, plaits=False,
             ribbon='marigold', dream='rocket', seed=0, hair_c='hair')
    S.update(spec or {})
    root = empty(name, parent, loc, rot, scale)
    shoe = lacquer('#1a1414', grain=.05)
    sk = lacquer(S['skin'], grain=.10, rough=.4, coat=.6, coat_rough=.15)
    top, bot, trim = lacquer(S['top']), lacquer(S['bottom']), lacquer(S['trim'])
    if S['girl']:     # frock
        prof = [(.12, 0), (.14, .02), (.14, .07), (.205, .11), (.195, .20), (.165, .30), (.125, .40), (.13, .47), (.148, .53), (.118, .59), (.06, .63), (.05, .67)]
        cuts, mats = [.075, .135, .40, .44, .60], [shoe, trim, bot, trim, top, sk]
    else:             # shorts + shirt
        prof = [(.115, 0), (.13, .02), (.13, .07), (.115, .12), (.12, .22), (.152, .30), (.15, .38), (.142, .46), (.152, .53), (.12, .59), (.06, .63), (.05, .67)]
        cuts, mats = [.075, .22, .36, .39, .60], [shoe, sk, bot, trim, top, sk]
    key = ('body', S['girl'])
    body_me = _m(key, lambda: lathe_me(spline(prof, 10), 56, 'body', 50, mat_z=cuts))
    body = obj(body_me.copy(), 'body', mats, root)
    head = ball(1.0, head_mat(S['skin'], S['hair_c'], S['hair'], .55), 40, 28, parent=root, loc=(0, 0, .80), scale=.19, name='head')
    eye = lacquer('#0b0908', grain=0, coat_rough=.03)
    eyes = []
    for s in (-1, 1):
        p = _sphere_pt(s * .34, .04, .985)
        e = ball(1.0, eye, 16, 10, parent=head, loc=p, scale=(.135, .135, .17), name='eye')
        e.rotation_euler = (0, 0, s * .34)
        w = ball(1.0, lacquer('#F3EBDD', grain=0), 20, 12, parent=head, loc=_sphere_pt(s * .34, .04, .965), scale=(.20, .07, .245), name='eyewhite')
        w.rotation_euler = (0, 0, s * .34)
        eyes.append((e, w))
    mouths = {}
    for kind in ('happy', 'sad', 'flat', 'o'):
        m = tube(_mouth_path(kind), plain('#2a0c08', .35), .045, 8, closed=(kind == 'o'), parent=head, name='mouth_' + kind)
        m.hide_render = (kind != mood); mouths[kind] = m
    hair = lacquer(S['hair_c'], grain=.05)
    if S.get('bun'):
        ball(1.0, hair, 24, 16, parent=head, loc=(0, .45, .80), scale=.36, name='bun')
    if S.get('plaits'):
        for s in (-1, 1):
            g = empty('plait', head, (s * .78, .38, -.35))
            for i in range(4):
                ball(1.0, hair, 16, 10, parent=g, loc=(s * .04 * i, .05 * i, -.32 * i), scale=.20 - .02 * i, name='plaitbead')
            ball(1.0, lacquer(S['ribbon']), 16, 10, parent=g, loc=(s * .16, .2, -1.26), scale=(.20, .12, .12), name='ribbon')
    elif S['girl'] and not S.get('bun'):
        bw = lacquer(S['ribbon'])
        for s in (-1, 1):
            ball(1.0, bw, 16, 10, parent=head, loc=_sphere_pt(s * 1.15, .55, 1.0), rot=(0, 0, math.degrees(s * 1.15)), scale=(.22, .12, .16), name='bow')
    # arms: pivot at the shoulder, hanging down -Z
    arm_me = _m('arm', lambda: capsule_me(.048, .042, .24, 20, 6))
    arms, hands = {}, {}
    for side, s in (('L', -1), ('R', 1)):
        a = obj(arm_me.copy(), 'arm' + side, top, root, (s * .155, 0, .545))
        a.rotation_euler = (0, rad(-s * 8), 0)
        h = ball(.052, sk, 20, 12, parent=a, loc=(0, 0, -.29), name='hand' + side)
        arms[side], hands[side] = a, h
    K = dict(root=root, body=body, head=head, armL=arms['L'], armR=arms['R'], handL=hands['L'], handR=hands['R'], mouth=mouths, spec=S, dream=None,
             eyes=eyes)
    if dream and S.get('dream'):
        hold = empty('hold', hands['R'], (0, 0, 0), (180, 0, 0), 1.45)      # dream +Z points out of the fist, along the arm
        DREAM_FN[S['dream']](parent=hold); K['dream'] = hold
    return K

def set_mood(K, mood, f0=None, f1=None, at=None):
    """switch painted mouth. With at=frame -> keyed switch at that frame (hide_render)."""
    for k, m in K['mouth'].items():
        if at is None: m.hide_render = (k != mood)
        else:
            was = not m.hide_render
            bake(m, f0, f1, hide=lambda f, k=k, was=was: (k != mood) if f >= at else (not was))

# ------------------------------------------------------------------ dreams (held in the right hand, origin at the grip)
def _grp(name, parent):
    return empty('dream_' + name, parent, (0, 0, 0))

def rocket(parent=None):
    """kid-made paper rocket: rolled paper tube, paper cone, card fins, crayon porthole"""
    g = _grp('rocket', parent)
    bodyp = paper('#F2E6CC', .35)
    cyl(.062, .30, bodyp, .004, 32, parent=g, loc=(0, 0, -.12), name='rk_body')
    lathe([(.066, 0), (.05, .08), (.02, .15), (0, .175)], paper('vermilion', .45), 32, parent=g, loc=(0, 0, .18), name='rk_nose', r=.005)
    for i in range(3):
        a = i * 120
        f = plate([(0, 0), (.11, -.07), (.10, .03), (0, .11)], paper('sky', .5), .008, .002, 1, parent=g, name='rk_fin')
        f.location = (math.cos(rad(a)) * .058, math.sin(rad(a)) * .058, -.11); f.rotation_euler = (0, 0, rad(a))
    cyl(.031, .012, paper('marigold', .2), .002, 24, parent=g, loc=(0, -.06, .06), rot=(90, 0, 0), name='rk_window')
    torus(.031, .006, paper('peacock', .2), 24, 8, parent=g, loc=(0, -.066, .066), rot=(90, 0, 0), name='rk_rim')
    for z in (-.07, .13):
        torus(.0625, .004, paper('vermilion', .2), 32, 6, parent=g, loc=(0, 0, z), name='rk_band')
    return g

def guitar(parent=None):
    g = _grp('guitar', parent)
    shape = [(math.cos(t) * (.115 if math.sin(t) < 0 else .09), (math.sin(t) * .12 - .04) if math.sin(t) < 0 else (math.sin(t) * .1 + .02)) for t in np.linspace(0, TAU, 48, endpoint=False)]
    pl = plate(shape, lacquer('marigold'), .07, .012, 2, parent=g, loc=(0, 0, -.05), name='gt_body')
    cyl(.035, .005, lacquer('#140c08'), .001, 24, parent=g, loc=(0, -.036, 0), rot=(90, 0, 0), name='gt_hole')
    box((.034, .03, .30), lacquer('#5a2f18', grain=.3), .006, parent=g, loc=(0, -.01, .2), name='gt_neck')
    box((.05, .035, .07), lacquer('vermilion'), .01, parent=g, loc=(0, -.01, .38), name='gt_head')
    for i in range(4):
        tube([(-.012 + i * .008, -.04, -.1), (-.008 + i * .0055, -.03, .34)], metal('steel', .2), .0015, 5, parent=g, name='gt_str')
    g.rotation_euler = (0, rad(-25), 0)
    return g

def kite(parent=None):
    g = _grp('kite', parent)
    dia = [(0, -.26), (.17, 0), (0, .14), (-.17, 0)]
    plate(dia, paper('rani', .3), .006, .002, 1, parent=g, loc=(0, -.01, .3), name='kt_sail')
    plate([(0, -.26), (.17, 0), (0, 0)], paper('lemon', .3), .007, .002, 1, parent=g, loc=(0, -.013, .3), name='kt_patch')
    tube([(0, -.02, .04), (0, -.02, .44)], wood('#C9A46A', '#9A7444', 3), .006, 6, parent=g, name='kt_spar')
    tube([(-.17, -.02, .3), (.17, -.02, .3)], wood('#C9A46A', '#9A7444', 3), .005, 6, parent=g, name='kt_spar2')
    tail = [(0, -.02, .04), (.05, -.03, -.06), (-.02, -.02, -.16), (.06, -.03, -.26)]
    tube(tail, plain('#efe8d8', .7), .002, 5, smooth=6, parent=g, name='kt_tail')
    for i, p in enumerate(tail[1:]):
        ball(1.0, paper(['marigold', 'parrot', 'sky'][i], .3), 12, 8, parent=g, loc=p, scale=(.03, .008, .018), name='kt_bow')
    return g

def bat(parent=None):
    g = _grp('bat', parent)
    box((.11, .04, .36), wood('#E8CFA0', '#C9A672', 2.5, coat=.4), .015, parent=g, loc=(0, 0, .27), name='bt_blade')
    cyl(.02, .2, lacquer('parrot', grain=.05), .006, 16, parent=g, loc=(0, 0, -.07), name='bt_grip')
    return g

def brush(parent=None):
    g = _grp('brush', parent)
    lathe([(.014, -.12), (.02, .05), (.017, .2)], lacquer('peacock'), 20, parent=g, name='br_handle')
    cyl(.022, .06, metal('tin', .25), .004, 20, parent=g, loc=(0, 0, .19), name='br_ferrule')
    lathe([(.024, 0), (.028, .04), (.018, .09), (0, .115)], lacquer('vermilion', grain=0, rough=.6, coat=.8), 20, parent=g, loc=(0, 0, .245), name='br_paint')
    return g

def flute(parent=None):
    g = _grp('flute', parent)
    cyl(.02, .5, wood('#D9B877', '#A98A4F', 2, coat=.3), .004, 20, parent=g, loc=(0, 0, -.1), name='fl_tube')
    for z in (.02, .3):
        cyl(.0215, .03, lacquer('vermilion', grain=0), .002, 20, parent=g, loc=(0, 0, z), name='fl_thread')
    for i in range(5):
        cyl(.007, .006, lacquer('#120a06', grain=0), .001, 12, parent=g, loc=(0, -.018, .09 + i * .035), rot=(90, 0, 0), name='fl_hole')
    return g

def drum(parent=None):
    g = _grp('drum', parent)
    banded([(.07, -.11), (.095, -.04), (.098, 0), (.095, .04), (.07, .11)], [-.04, .04], [lacquer('marigold'), lacquer('rani'), lacquer('marigold')],
           48, parent=g, loc=(0, 0, 0), name='dr_shell')
    for z in (-.112, .108):
        cyl(.072, .006, paper('#E9DCC0', .1), .002, 40, parent=g, loc=(0, 0, z), name='dr_head')
    zz = [(math.cos(TAU * i / 24) * .099, math.sin(TAU * i / 24) * .099, -.1 if i % 2 else .1) for i in range(24)]
    tube(zz, plain('#EDE3CF', .8), .004, 5, closed=True, parent=g, name='dr_rope')
    g.rotation_euler = (rad(90), 0, 0)
    return g

def football(parent=None):
    g = _grp('ball', parent)
    ball(.1, lacquer('ivory'), 32, 20, parent=g, loc=(0, 0, .1), name='fb')
    for r_ in (0, 90):
        torus(.1, .006, lacquer('indigo', grain=0), 48, 6, parent=g, loc=(0, 0, .1), rot=(r_, 0, 0), name='fb_line')
    return g

DREAM_FN = dict(rocket=rocket, guitar=guitar, kite=kite, bat=bat, brush=brush, flute=flute, drum=drum, ball=football)
DREAMS = list(DREAM_FN)

def toyrocket(parent=None):
    """lacquered toy rocket (the girl's in S05/S14), bigger than the hero's paper one"""
    g = _grp('toyrocket', parent)
    banded([(.05, -.16), (.075, -.12), (.08, .05), (.072, .16), (.05, .24), (.022, .30), (0, .32)], [-.08, .12, .2],
           [lacquer('ivory'), lacquer('vermilion'), lacquer('ivory'), lacquer('vermilion')], 40, parent=g, name='tr_body')
    for i in range(4):
        a = i * 90
        f = plate([(0, 0), (.09, -.08), (.085, .02), (0, .1)], lacquer('peacock'), .012, .003, 1, parent=g, name='tr_fin')
        f.location = (math.cos(rad(a)) * .07, math.sin(rad(a)) * .07, -.12); f.rotation_euler = (0, 0, rad(a))
    cyl(.028, .012, lacquer('lemon', grain=0), .002, 24, parent=g, loc=(0, -.074, .07), rot=(90, 0, 0), name='tr_window')
    lathe([(.045, 0), (.03, -.05), (0, -.06)], metal('brass', .3), 24, parent=g, loc=(0, 0, -.16), name='tr_nozzle')
    return g

def rollingpin(parent=None):
    g = _grp('rollingpin', parent)
    lathe([(0, -.32), (.018, -.32), (.022, -.2), (.045, -.18), (.05, 0), (.045, .18), (.022, .2), (.018, .32), (0, .32)],
          wood('#C9A46A', '#9A7444', 2.5, .5, .2), 32, parent=g, name='rp')
    return g

DREAM_FN.update(toyrocket=toyrocket, rollingpin=rollingpin)


def blink(K, f0, f1, shut_fn):
    """shut_fn(f) -> 0 open .. 1 shut (squeezed into a painted line)"""
    for e, w in K['eyes']:
        s0, w0 = tuple(e.scale), tuple(w.scale)
        bake(e, f0, f1, scale=lambda f, s0=s0: (s0[0] * (1 + .25 * shut_fn(f)), s0[1], s0[2] * (1 - .9 * shut_fn(f))))
        bake(w, f0, f1, scale=lambda f, w0=w0: (w0[0], w0[1], w0[2] * max(.02, 1 - shut_fn(f))))

def clapper(parent=None):
    g = _grp('clapper', parent)
    box((.26, .03, .18), lacquer('#141414', grain=0), .008, parent=g, loc=(0, 0, .1), name='cl_board')
    for i in range(4):
        box((.04, .032, .03), lacquer('ivory', grain=0), .002, parent=g, loc=(-.09 + i * .065, -.002, .17), rot=(0, 30, 0), name='cl_stripe')
    arm = empty('cl_arm', g, (-.13, 0, .2), (0, -20, 0))
    box((.27, .03, .04), lacquer('#141414', grain=0), .006, parent=arm, loc=(.135, 0, .02), name='cl_top')
    for i in range(4):
        box((.04, .032, .03), lacquer('ivory', grain=0), .002, parent=arm, loc=(.04 + i * .065, -.002, .02), rot=(0, -30, 0), name='cl_stripe2')
    return g

def laptop(parent=None):
    g = _grp('laptop', parent)
    box((.32, .22, .02), metal('steel', .3), .008, parent=g, loc=(0, -.11, 0), name='lp_base')
    sc_ = empty('lp_hinge', g, (0, 0, .01), (-100, 0, 0))
    box((.32, .02, .21), metal('steel', .3), .008, parent=sc_, loc=(0, 0, .105), name='lp_lid')
    box((.29, .005, .18), glow('#4FB3E0', 2.5, 'screen'), 0, parent=sc_, loc=(0, -.012, .105), name='lp_screen')
    return g

def stethoscope(parent=None):
    g = _grp('stetho', parent)
    pts = [(-.12, -.05, 0), (-.16, -.1, -.12), (-.08, -.17, -.24), (0, -.18, -.3), (.08, -.17, -.24), (.16, -.1, -.12), (.12, -.05, 0)]
    tube(pts, lacquer('#1a1a1a', grain=0), .012, 8, smooth=4, parent=g, name='st_tube')
    tube([(0, -.18, -.3), (.02, -.2, -.42)], lacquer('#1a1a1a', grain=0), .012, 8, parent=g, name='st_tube2')
    cyl(.035, .02, metal('chrome', .1), .004, 20, parent=g, loc=(.02, -.21, -.44), rot=(90, 0, 0), name='st_disc')
    return g

DREAM_FN.update(clapper=clapper, laptop=laptop)
