"""
poster.py : the assembly poster. One still, A4 portrait, built from the film's own sets, cast, materials and grade.

The end state of S18 (EXT 2026, the carnival), seen from the yard: CLASS 8-I ASSEMBLY on the roof, BUILT DIFFERENT over
the gate, the four letters of LINE lying where they fell, holi smoke from the chimneys, confetti. The hero stands on a
split-flap board (the S13 prop) that gives the day, date and time.

    python3 poster/poster.py -- --q test       # 620 x 877, quick look at composition
    python3 poster/poster.py -- --q proof      # 1240 x 1754
    python3 poster/poster.py -- --q final      # 2480 x 3508 = A4 at 300 dpi (A3 at 212 dpi)

Writes poster/renders/<q>/poster.exr and poster.png. tools: poster/finish.py makes the print files from the final PNG.
"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from shot import *
from kit import _bounds

# ------------------------------------------------------------------ what the poster says
DAY = 'FRIDAY'
ROWS = ['11 DEC 2026', '09:05 AM']

W, H = 2480, 3508                         # A4 portrait at 300 dpi
POSTER_Q = {'test': (25, 32, .05), 'proof': (50, 128, .02), 'final': (100, 256, .012)}
HOLI = ['rani', 'marigold', 'sky', 'parrot', 'lemon', 'vermilion', 'peacock']


@cached
def holi(color):
    """coloured powder cotton (S18's holi, without the drain to grey)"""
    nt = NT('holi'); p = nt.coord('Object')
    n = nt.noise(p, 7, 10, .75); f = nt.noise(p, 60, 6, .8)
    c = nt.mix(nt.smooth(n, .25, .75), scalec(color, .55), color)
    h = nt.plus(nt.mul(n, .7), nt.mul(f, .5))
    return nt.done(nt.bsdf(base=c, rough=1.0, sheen=.8, sheen_r=.4, sheen_t=c, spec=.05, sss=.45, sss_r=(.9, .9, .9), sss_s=.12,
                           normal=nt.bump(h, .9, .05)))


def catenary(a, b, sag, n=40):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / (n - 1)) - Vector((0, 0, sag * 4 * (i / (n - 1)) * (1 - i / (n - 1)))) for i in range(n)]


def unparent(o):
    m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m


def kill(o):
    for c in list(o.children_recursive) + [o]:
        c.hide_render = True; c.hide_viewport = True


def pose(K, armR=None, armL=None, head=None, dream=None):
    if armR: K['armR'].rotation_euler = [rad(a) for a in armR]
    if armL: K['armL'].rotation_euler = [rad(a) for a in armL]
    if head: K['head'].rotation_euler = [rad(a) for a in head]
    if dream and K['dream']: K['dream'].rotation_euler = [rad(a) for a in dream]


# ------------------------------------------------------------------ the split-flap board
def flap_cell(ch, w, h, parent, loc, k, ink, card_m):
    """one split-flap cell: two half cards (split across the middle), the glyph at a FIXED scale k (so ':' stays small)"""
    root = empty('cell', parent, loc)
    gap = .006
    for s in (1, -1):
        box((w, .02, h / 2 - gap), card_m, .012, parent=root, loc=(0, 0, s * (h / 4 + gap / 2)), name='halfcard')
    box((w * .98, .03, gap * 2), plain('#030303', .9), 0, parent=root, loc=(0, .004, 0), name='split')
    for s in (-1, 1):                                   # the little hinge pins at each side of the split
        cyl(.012, .02, metal('brass', .3), .002, 12, parent=root, loc=(s * (w / 2 + .006), 0, 0), rot=(0, 90, 0), name='pin')
    if ch.strip():
        me = text_me(ch, 'impact.ttf', 1, .012, .003, 1, 1.0, 8)
        g = obj(me, 'glyph', ink, root, (0, -.016, 0))
        g.scale = (k, 1, k)
    return root


def flapboard(loc, rows, title, cw=.27, ch=.40, gx=.03, gz=.08):
    """S13's board grown into a plinth: navy lacquer housing, marigold bezel, an ivory title plate, rows of flaps"""
    root = empty('flapboard', None, loc)
    ncol = max(len(r) for r in rows)
    inner_w = ncol * cw + (ncol - 1) * gx
    bw = inner_w + .30
    title_h = .34
    bh = .14 + title_h + .08 + len(rows) * ch + (len(rows) - 1) * gz + .14
    housing = lacquer('#1b2a3a', rough=.35)
    box((bw, .7, bh), housing, .05, parent=root, loc=(0, .35, bh / 2), name='housing')
    box((bw + .16, .62, .10), lacquer('marigold'), .035, parent=root, loc=(0, .35, bh + .05), name='capstone')
    box((bw + .16, .62, .10), lacquer('marigold'), .035, parent=root, loc=(0, .35, .05), name='plinthfoot')
    for s in (-1, 1):
        box((.08, .64, bh - .1), lacquer('marigold'), .03, parent=root, loc=(s * (bw / 2 + .04), .35, bh / 2), name='bezelside')
    # title plate
    zt = bh - .14 - title_h / 2
    box((inner_w * .62, .06, title_h), lacquer('ivory', grain=.05), .025, parent=root, loc=(0, -.03, zt), name='titleplate')
    tl = text(title, lacquer('vermilion', grain=0), 'impact.ttf', 1, .03, .006, 2, 1.12, 8, parent=root, loc=(0, -.075, zt),
              width=inner_w * .48, name='title')
    k = title_h * .62 / max(1e-4, tl.dimensions.z)
    if tl.dimensions.x * k > inner_w * .56: k = inner_w * .56 / tl.dimensions.x
    tl.scale = (k, 1, k)
    rivets([(s * inner_w * .29, -.07, zt) for s in (-1, 1)], .025, metal('brass', .3), parent=root, name='platebolts')
    # flap rows
    card_m = lacquer('#141414', grain=0, rough=.35, coat=.6)
    ink = lacquer('#F4F1EA', grain=0, rough=.4, coat=.3)
    ref = text_me('H', 'impact.ttf', 1, .012, .003, 1, 1.0, 8)
    kh = (ch * .70) / (_bounds(ref)[1][2] - _bounds(ref)[0][2]); bpy.data.meshes.remove(ref)
    z = zt - title_h / 2 - .08 - ch / 2
    for r in rows:
        n = len(r); x0 = -(n * cw + (n - 1) * gx) / 2 + cw / 2
        box((inner_w + .08, .1, ch + .05), plain('#050505', .85), 0, parent=root, loc=(0, -.005, z), name='slot')
        for i, c in enumerate(r):
            flap_cell(c, cw, ch, root, (x0 + i * (cw + gx), -.07, z), kh, ink, card_m)
        z -= ch + gz
    root['top'] = loc[2] + bh + .10
    root['front'] = loc[1] - .03
    return root, bw, bh


def build(cam_cfg):
    sc = reset(); rng = random.Random(2026)
    F = factory_ext('now')
    world('#6fb8e6', '#ffe2b0', '#c79a68', .9, sharp=.8, mist=(10, 90))
    sun((.70, .52, -.40), 4.2, 3500, 2.0)
    area((0, -16, 6), (0, 4, 2), 10, 700, 6000, name='fill')
    F['shutter'].location = (0, F['shutter'].location.y, 2.93)
    # --- the roof sign in its end state: LINE gone, ASSEMBLY slid over, CLASS 8-I lit
    asm = F['sign_letters'][:-4]
    xmax = max(o.location.x for o in asm); shift = 9.6 - xmax
    for o in asm: o.location.x += shift
    # Anton's M is sharp in the notches: the sign's big bevel mitres them into spikes above the cap height. Trim them
    # to the top of the E (ASSEMBLY -> A S S E M B L Y: E is 3, M is 4).
    bpy.context.view_layer.update()
    E_, M_ = asm[3], asm[4]
    cap = max((E_.matrix_world @ v.co).z for v in E_.data.vertices)
    mw = M_.matrix_world; mi = mw.inverted()
    for v in M_.data.vertices:
        w = mw @ v.co
        if w.z > cap: w.z = cap; v.co = mi @ w
    M_.data.update()
    cl = empty('class81', None, (-6.4, FY + .05, 14.2))
    box((6.6, .2, 2.6), lacquer('indigo', rough=.3), .06, parent=cl, loc=(0, .1, 0), name='c81board')
    letters('CLASS 8-I', lacquer('ivory', rough=.25), 'impact.ttf', 1, .25, .03, 3, 1.05, 8, parent=cl, loc=(-.32, -.12, 0), width=5.1)
    bulbs = [glow('#ffe08a', 16 + 6 * (k % 2), 'c81bulb%d' % k) for k in range(2)]
    pts = [(x, -.05, z) for x in np.arange(-3.1, 3.11, .31) for z in (-1.15, 1.15)] + [(x, -.05, z) for x in (-3.2, 3.2) for z in np.arange(-.9, .95, .31)]
    pts.sort(key=lambda p: (p[0], p[2]))
    for k in range(2):
        tile(ball_me(.075, 10, 6), [TRS(p) for j, p in enumerate(pts) if j % 2 == k], 'c81bulbs', None, bulbs[k], parent=cl)
    # --- LINE has fallen off (it only reads with the film's context, so it is not on the poster)
    for o in F['line_letters']: kill(o)
    # --- BUILT TO ORDER is gone; BUILT DIFFERENT
    for o in [o for o in bpy.data.objects if o.name.split('.')[0] in ('bto_plate', 'bto_frame', 'bto_bolts')] + [F['bto']]:
        kill(o)
    sign('BUILT DIFFERENT', 6.9, 1.25, (0, FY - .32, 5.55), '#F6E9CF', 'rani', era='now', name='bdiff', fill=.9)
    # --- carnival dressing (S18)
    flag_me = plate_me([(-.18, 0), (.18, 0), (0, -.36)], .01, .002, 1)
    paper_m = [paper(c, .15, .5, .3) for c in ['vermilion', 'marigold', 'rani', 'parrot', 'sky', 'lemon']]
    for a, b, sag in (((-12, FY - .5, 11.6), (12, FY - .5, 11.6), 1.0), ((-11.5, FY - .55, 4.6), (-3.2, FY - .55, 4.6), .5), ((3.2, FY - .55, 4.6), (11.5, FY - .55, 4.6), .5)):
        tube(catenary(a, b, sag), plain('#EDE3CF', .7), .02, 6, name='buntingstring')
        n = int((Vector(b) - Vector(a)).length / .55)
        for k in range(n):
            u = (k + .5) / n; p = Vector(a).lerp(Vector(b), u) - Vector((0, 0, sag * 4 * u * (1 - u)))
            obj(flag_me, 'flag', paper_m[k % 6], None, tuple(p), (0, 0, 0))
    marig = lacquer('marigold', grain=0, rough=.55, coat=.2)
    gpath = catenary((-2.25, FY - .5, GATE_H + .1), (2.25, FY - .5, GATE_H + .1), .9, 30)
    tile(ball_me(.11, 10, 6), [TRS(p, (0, 0, 0), 1 + .15 * math.sin(i)) for i, p in enumerate(gpath)], 'garland', None, marig)
    for s in (-1, 1):
        tile(ball_me(.1, 10, 6), [TRS((s * 2.1, FY - .5, z)) for z in np.arange(.3, 4.2, .2)], 'garlandpost', None, marig)
    brng = random.Random(1818)
    for k in range(12):
        s = -1 if k % 2 else 1
        base = Vector((s * (2.6 + .2 * (k // 2)), FY - .9, 1.0)); top = base + Vector((s * brng.uniform(.1, .8), -brng.uniform(.1, .5), brng.uniform(2.5, 4.0)))
        ball(1.0, lacquer(BRIGHT[k % len(BRIGHT)], grain=0, rough=.15), 24, 16, loc=tuple(top), scale=(.32, .32, .4), name='balloon')
        tube([tuple(base), tuple(top - Vector((0, 0, .4)))], plain('#EDE3CF', .7), .006, 4, name='balloonstring')
    # --- confetti: cut paper in the air
    global BOARD
    BOARD = flapboard((0, BOARD_Y, BELT_Z), ROWS, DAY); B, bw, bh = BOARD
    cy_, cz_ = cam_cfg['loc'][1], cam_cfg['loc'][2]
    def proj(p): d = p[1] - cy_; return p[0] / d, (p[2] - cz_) / d
    # words to keep clear: (x0, x1, z0, z1, y of the plane)
    words = [(-bw / 2 - .1, bw / 2 + .1, BELT_Z - .05, B['top'] + .1, BOARD_Y - .1), (-.75, .75, B['top'], B['top'] + 1.3, BOARD_Y + .2), (-3.6, 3.6, 4.85, 6.25, 9.6), (-9.9, 9.9, 12.8, 15.7, 10.0)]
    # the same boxes with each plane set just BEHIND the face it guards, so nothing between the face and its plane slips
    # through (a second pass after generation: the random sequence, and so the layout, stays the same)
    strict = [w[:4] + (y,) for w, y in zip(words, (BOARD_Y + .02, BOARD_Y + .5, 9.68, 10.4))]
    def clear(p, words=words):
        tx, tz = proj(p)
        for x0, x1, z0, z1, y in words:
            if p[1] > y: continue
            d = y - cy_
            if x0 / d - .02 < tx < x1 / d + .02 and (z0 - cz_) / d - .02 < tz < (z1 - cz_) / d + .02: return False
        return True
    conf_me = box_me((.07, .004, .1), .001, 1)
    for ci, c in enumerate(['vermilion', 'marigold', 'rani', 'parrot', 'sky', 'lemon', 'ivory']):
        M = []
        while len(M) < 70:
            y = rng.uniform(-3.5, 9.0); x = rng.uniform(-1, 1) * (4.4 + y * .7); z = rng.uniform(.8, 2.8 + y * 1.0)
            if not clear((x, y, z)): continue
            M.append(((x, y, z), TRS((x, y, z), (rng.uniform(0, 360), rng.uniform(0, 360), rng.uniform(0, 360)), rng.uniform(.8, 1.3))))
        tile(conf_me, [m for q, m in M if clear(q, strict)], 'confetti', None, paper(c, .1, .5, .35))
        G_ = []
        for k in range(160):
            y = rng.uniform(-4.5, 9.0); x = rng.uniform(-1, 1) * (3.5 + y * .7 + 2.5)
            z = BELT_Z + .003 if abs(x) < 1.0 else .003
            if not clear((x, y, z + .02)): continue
            G_.append(((x, y, z + .02), TRS((x, y, z), (90, 0, rng.uniform(0, 360)), rng.uniform(.8, 1.3))))
        tile(conf_me, [m for q, m in G_ if clear(q, strict)], 'confetti_floor', None, paper(c, .1, .5, .35))
    for k, p in enumerate(((-2.9, 12, 18.6), (2.3, 13, 20.6), (7.0, 12, 18.9), (-7.9, 13, 20.2))):
        ball(1.0, lacquer(['rani', 'sky', 'lemon', 'parrot'][k], grain=0, rough=.15), 24, 16, loc=p, scale=(.55, .55, .68), name='skyballoon')
        tube([p, (p[0] + .3, p[1], p[2] - 2.4)], plain('#EDE3CF', .7), .01, 4, name='skyballoonstring')
    # --- the board, standing on the belt, and the hero on top of it
    B, bw, bh = BOARD
    Hk = kid(KIDS['hero'], 'hero', loc=(0, BOARD_Y + .3, B['top']), rot=(0, 0, -10))
    pose(Hk, armR=(-172, 30, 0), armL=(-148, -44, 0), head=(6, 0, 0), dream=(180, 0, 0))
    # --- the children, dancing in the yard. Arm Y swings a hanging arm out for armR at Y<0; an arm raised past
    #     horizontal swings out the other way (armR Y>0, armL Y<0).
    POSES = {'up': dict(armR=(-165, 16, 0), armL=(-160, -16, 0)),
             'wave': dict(armR=(-150, 24, 0), armL=(-30, 18, 0), head=(0, -8, 0)),
             'cheer': dict(armR=(-172, 30, 0), armL=(-40, 25, 0), head=(6, 0, 0)),
             'hop': dict(armR=(-120, 35, 0), armL=(-120, -35, 0)),
             'kite': dict(armR=(-150, 10, 0), armL=(-20, 20, 0), head=(-14, 0, 0))}
    spots = [  # x, y, facing, style
        (-2.3, -3.4, -15, 'cheer'), (2.35, -3.1, 20, 'up'), (-3.15, -2.0, 10, 'hop'), (3.25, -1.7, -10, 'wave'),
        (-2.45, -.5, -20, 'up'), (2.55, -.2, 25, 'cheer'), (-4.5, -.4, 15, 'wave'), (4.6, .1, -15, 'hop'),
        (-3.6, 1.3, 10, 'kite'), (3.7, 1.6, -15, 'up'), (-2.4, 2.4, -30, 'cheer'), (2.5, 2.8, 30, 'kite'),
        (-5.2, 2.4, 5, 'up'), (5.3, 2.8, -5, 'cheer'), (-4.0, 4.6, 15, 'hop'), (4.1, 5.0, -10, 'wave'),
        (-6.1, 6.0, 0, 'up'), (6.3, 6.3, 0, 'cheer'), (-2.7, 6.2, 0, 'kite'), (2.9, 6.8, 0, 'up'),
        (-6.6, 3.9, 20, 'cheer'), (6.8, 4.2, -20, 'hop'), (-5.2, 8.0, 0, 'wave'), (5.4, 8.2, 0, 'up'),
        (-1.4, 4.4, 0, 'cheer'), (1.5, 4.9, 0, 'wave'), (-8.2, 6.6, 0, 'up'), (8.3, 6.9, 0, 'cheer')]
    flyers = []
    for k, (x, y, rz, st) in enumerate(spots):
        sp = kid_spec(2600 + k * 7)
        K = kid(sp, 'dancer', loc=(x, y, rng.choice([0, 0, .06, .14]) if st != 'kite' else 0), rot=(0, 0, rz + rng.uniform(-8, 8)),
                dream=st != 'kite')
        pose(K, **POSES[st])
        if st == 'kite': flyers.append(K)
    for j, y in enumerate((2.6, 4.4, 6.2)):
        K = kid(kid_spec(2700 + j), 'beltdancer', loc=(.35 * (-1) ** j, y, BELT_Z + .05), rot=(0, 0, 10 * (-1) ** j))
        pose(K, **POSES['up'])
    bpy.context.view_layer.update()
    # the roof sign spans the frame, so a whole string would cross its words: only the top of each string shows, running
    # from the kite toward the child holding it and thinning away above the sign
    cy_, cz_ = cam_cfg['loc'][1], cam_cfg['loc'][2]
    for K, (p, sc_, tilt) in zip(flyers, (((-5.2, 12, 20.0), 5.0, 18), ((4.6, 13, 21.6), 4.6, -14), ((.8, 15, 22.8), 3.8, 8))):
        g = empty('skykite', None, p, (0, tilt, 0), sc_)
        kite(parent=g)
        hand = K['handR'].matrix_world.translation.copy()
        path = catenary(hand, Vector(p) + Vector((0, 0, .04 * sc_)), 1.6, 120)
        path = [q for q in path if (q.z - cz_) / (q.y - cy_) > .77]
        if len(path) > 3:
            tube(path, plain('#F4EEDF', .7), lambda t: .0045 * smoothstep(t / .7), 4, name='kitestring')
    # --- camera: level, with lens shift (verticals stay straight, like a poster should)
    c = cam_cfg
    cam = camera(c['loc'], (c['loc'][0], c['loc'][1] + 10, c['loc'][2]), 50, None)
    cd = cam.data; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    half = (c['top'] - c['bot']) / 2; ctr = (c['top'] + c['bot']) / 2
    cd.lens = 18 / half; cd.shift_y = ctr / (2 * half); cd.shift_x = 0
    cd.dof.use_dof = True; cd.dof.aperture_fstop = c['fstop']; cd.dof.aperture_blades = 7
    cd.dof.focus_distance = c['focus'] - c['loc'][1]
    print('camera lens %.1f mm, shift %.3f, h-fov half-tan %.3f' % (cd.lens, cd.shift_y, half * W / H))
    return sc


BOARD_Y = -2.3
# the film's NOW grade, a touch firmer for paper (print loses contrast and saturation)
import grade as _G
LOOK = dict(_G.LOOKS['now'], con=1.08, sat=1.14, vig=.18)
CAM = dict(loc=(0, -7.8, 2.9), bot=-.72, top=1.09, fstop=1.4, focus=-.1)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    q = a[a.index('--q') + 1] if '--q' in a else 'test'
    pct, spp, noise = POSTER_Q[q]
    import time; t0 = time.time()
    sc = build(CAM)
    print('built in %.1fs, %d objects' % (time.time() - t0, len(bpy.data.objects)), flush=True)
    setup_render('final', 0, 0, mblur=False, spp=spp)
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, pct
    sc.cycles.adaptive_threshold = noise
    out = os.path.join(ROOT, 'poster', 'renders', q); os.makedirs(out, exist_ok=True)
    sc.frame_set(0); sc.render.filepath = os.path.join(out, 'poster.exr')
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print('rendered in %.1fs' % (time.time() - t0), flush=True)
    import grade as G
    rgb, mist = G.read_exr(sc.render.filepath)
    G.write(os.path.join(out, 'poster.png'), G.grade_array(rgb, None if mist is None else np.minimum(mist, .35), LOOK, 1300))
    print('wrote', out)
