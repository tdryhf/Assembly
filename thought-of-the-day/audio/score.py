# -*- coding: utf-8 -*-
"""
score.py : the sound of THOUGHT OF THE DAY, one deterministic render, built from the BUILT DIFFERENT film's own
instruments (../../built-different/audio: dsp.py, sfxlib.py, score.py) and its theme, so the assembly sounds like one show.

    PYTHONUTF8=1 python3 audio/score.py      (from thought-of-the-day/)
      -> audio/beat0..3.wav  (48 kHz / 24-bit)   one file per clicker beat
      -> audio.js            (FLAC, base64)       for the live slide
      -> audio/QA.md         measured loudness, peaks, loop joins, sync

Every beat file = the one-shot that plays from the click + a seamless HOLD loop [loopStart, loopEnd) that keeps
playing quietly while the student speaks. Event times come from ../timeline.json, which is exported from the
slide itself (node tools/export_timeline.cjs), so picture and sound cannot drift apart.
"""
import os, sys, json, base64, io
import numpy as np
import soundfile as sf
import scipy.signal as ss
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, '..', 'built-different', 'audio'))
import dsp as D      # noqa: E402
import sfxlib as X   # noqa: E402
import score as SC   # noqa: E402  (the film's instruments: music_box, kick, clank, dhol, brass, lead, ...)

SR = D.SR
TL = json.load(open(os.path.join(ROOT, 'timeline.json')))
T = TL['T']
BT = 0.5                                   # 120 BPM, same grid as the film
R = lambda *k: D.rng('totd', *k)
def S(sec): return int(round(sec * SR))
def up(note, octs=1): return D.note_name(D.midi(note) + 12 * octs)


def seamless(x, H, xf=.5):
    """x is H+xf seconds of a steady texture: fold its tail over its head with an equal-power crossfade -> H s that loop invisibly"""
    n, m = S(H), S(xf); x = np.asarray(x, float)[:n + m]
    w = np.sin(np.linspace(0, np.pi / 2, m)); w2 = np.cos(np.linspace(0, np.pi / 2, m))
    sh = (-1,) + (1,) * (x.ndim - 1)
    y = x[:n].copy(); y[:m] = x[:m] * w.reshape(sh) + x[n:n + m] * w2.reshape(sh)
    return y
def tt(n): return np.arange(n) / SR
def nz(n, r): return r.standard_normal(n)


# ============================================================================ buses
class Bus:
    """one-shot bus: dry + reverb sends, linear (tails are kept up to the bus length)"""
    def __init__(self, dur):
        self.n = S(dur); self.dry = np.zeros((self.n, 2)); self.sends = {}

    def add(self, sig, at, db=0.0, pan=0.0, sends=None, width=1.0, peak=False):
        sig = np.asarray(sig, float)
        i = S(at) - (SC.anchor(sig if sig.ndim == 1 else sig.mean(1)) if peak else 0)
        s = D.pan(sig, pan, width) * float(D.db(db))
        self._mix(self.dry, s, i)
        for sp, lv in (sends or {}).items():
            self._mix(self.sends.setdefault(sp, np.zeros((self.n, 2))), s * float(D.db(lv)), i)

    def _mix(self, buf, s, i):
        if i < 0: s, i = s[-i:], 0
        m = min(len(s), self.n - i)
        if m > 0: buf[i:i + m] += s[:m]

    def render(self):
        out = self.dry.copy()
        for sp, b in self.sends.items():
            out += D.conv(b, D.make_ir(sp))[:self.n]
        return out


class Loop(Bus):
    """hold bed: everything wraps, reverbs are circular, so it loops with no seam"""
    def _mix(self, buf, s, i):
        D.wrap_add(buf, s, i % self.n)

    def render(self):
        out = self.dry.copy()
        for sp, b in self.sends.items():
            out += D.circ_conv(b, D.make_ir(sp))
        return out


# ============================================================================ sounds of paper, pens and a photocopier
def stroke_env(dur, r, lo=.035, hi=.11, gap=.03):
    n = S(dur + .06); env = np.zeros(n); t = 0.0
    while t < dur:
        L = r.uniform(lo, hi); a = r.uniform(.55, 1.0)
        i0, i1 = S(t), min(n, S(t + L))
        if i1 > i0: env[i0:i1] = np.maximum(env[i0:i1], np.sin(np.pi * np.linspace(0, 1, i1 - i0)) ** .6 * a)
        t += L + r.uniform(0, gap)
    return D.lp(env, 70)


def pen(dur, kind, seed, continuous=False):
    """writing on paper. kind: marker | pencil | ballpoint | gel | crayon | brush"""
    r = R('pen', kind, seed)
    env = np.sin(np.pi * np.linspace(0, 1, S(dur + .06))) ** .35 if continuous else stroke_env(dur, r)
    n = len(env)
    if kind == 'marker':
        x = D.noise_band(n, 1500, 5200, r) * .8
        f = 2500 + 500 * D.smooth_noise(n, 9, r)                      # felt tip squeak
        sq = np.sin(2 * np.pi * np.cumsum(f) / SR) * .18 * env ** 2
        x = x + sq
    elif kind == 'pencil':
        x = D.noise_band(n, 2600, 9000, r) * .55 + X.crackle(n, r, 1400, 2200, 8000, .6) * .6
    elif kind == 'crayon':
        x = D.noise_band(n, 700, 3200, r) * .5 + X.crackle(n, r, 2200, 600, 4200, .9) * .9
    elif kind == 'brush':
        x = D.noise_band(n, 450, 2600, r) * .9
    else:  # ballpoint, gel
        x = D.noise_band(n, 1200, 4400, r) * (.55 if kind == 'ballpoint' else .45)
    return D.hp(x * env, 300) * .5


def paper_flutter(dur, r):
    n = S(dur); t = tt(n)
    rate = 10 + 3 * D.smooth_noise(n, 2, r)
    am = .45 + .55 * np.abs(np.sin(np.pi * np.cumsum(rate) / SR)) ** 1.5
    x = D.noise_band(n, 350, 3800, r) * am
    return x * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** .8


def paper_fall(dur, r):
    """the page floating down, driven by the slide's own motion: fy ~ 1-(1-u)^2.2, sway = sin(7.2u)(1-u).
    air noise follows the sheet's speed, a crisp flap at every sway reversal, pan follows the sway. returns stereo."""
    n = S(dur); u = np.linspace(0, 1, n); ph = u * 7.2
    side = np.abs(np.cos(ph) * (1 - u) - np.sin(ph) / 7.2)          # d(sway)/du, normalised
    drop = 2.2 * (1 - u) ** 1.2 / 7.2
    v = np.hypot(side, drop); v = D.lp(v / v.max(), 30)
    fc = 450 + 2400 * v
    x = D.tv_filt(nz(n, r), 'bp', fc, .75) * v ** 1.4 + D.noise_band(n, 2600, 7500, r) * v ** 2.2 * .22
    for k in range(4):
        uk = (np.arctan(7.2) + k * np.pi) / 7.2                      # sway turning points
        if uk >= .97: break
        i = int(uk * n); c = X.crackle(S(.07), R('flap', k), 900, 1500, 6000, .7) * np.hanning(S(.07)) * (1 - uk) * 1.6
        x[i:i + len(c)] += c[:n - i]
    x *= np.minimum(1, u * dur / .3) ** 2
    pn = np.clip(np.sin(ph) * (1 - u) * 1.1, -.8, .8)
    return np.stack([x * np.cos((pn + 1) * np.pi / 4), x * np.sin((pn + 1) * np.pi / 4)], 1) * 1.41


def paper_land(r, size=1.0):
    n = S(.35); t = tt(n)
    body = D.lp(nz(n, r), 650, 2) * np.exp(-t / .018) * 1.2
    slap = D.bp(nz(n, r), 1400, 6500, 2) * np.exp(-t / .006) * .55
    low = np.sin(2 * np.pi * 95 * t) * np.exp(-t / .045) * .5
    air = D.lp(nz(n, r), 1800, 2) * np.exp(-t / .07) * .25
    return (body + slap + low + air) * size


def fwip(r, dur=.09, lo=900, hi=5500):
    n = S(dur); u = np.linspace(0, 1, n)
    x = D.tv_filt(nz(n, r), 'bp', lo * (hi / lo) ** u, 1.1)
    return x * np.sin(np.pi * u) ** 1.2


def rip(r, dur=.5):
    """paper tearing: dense fibre crackle, slowing down"""
    n = S(dur); t = tt(n); x = np.zeros(n)
    for k, (lo, hi, rate) in enumerate([(900, 5000, 3000), (2500, 9000, 2400), (400, 1800, 900)]):
        c = X.crackle(n, r, rate, lo, hi, 1.0, .0005)
        x += c * (1.0, .6, .8)[k]
    body = D.noise_band(n, 700, 4500, r) * .35
    env = (1 - np.exp(-t / .01)) * np.exp(-t / (dur * .45))
    return (x + body) * env


def relay(r, f=900):
    x = X.hit_body(X.plate_modes(f, 10, r=r), 'steel_damped', .25, r, contact=.08)
    x = np.array(x, float); k = SC.tick(r, 2500, .02); x[:len(k)] += k * .7
    return x


def motor(dur, r, f0=170, f1=250):
    """the copier's scanning carriage: a whining belt motor"""
    n = S(dur); u = np.linspace(0, 1, n)
    f = f0 + (f1 - f0) * np.sin(np.pi * u * .5) + 4 * D.smooth_noise(n, 12, r)
    x = D.saw(f, n) * .35 + D.sine(2 * f, n) * .25 + D.sine(3.01 * f, n) * .12
    x = D.bp(x, 150, 2400) + D.noise_band(n, 1800, 6000, r) * .12
    env = np.minimum(1, u / .08) * np.minimum(1, (1 - u) / .06)
    return x * env


def hum(n, r, f=50.0, level=1.0):
    """fan + mains hum"""
    t = tt(n)
    x = D.lp(D.saw(f, n), 380, 2) * .5 + D.sine(2 * f, n) * .3 + D.lp(nz(n, r), 520, 2) * .5
    return x * level


def fluoro(n, r):
    """fluorescent tube: 100 Hz buzz with odd harmonics, quiet"""
    t = tt(n); x = np.zeros(n)
    for k, a in [(1, 1), (2, .35), (3, .5), (5, .3), (7, .16), (9, .1)]:
        x += a * np.sin(2 * np.pi * 100 * k * t + k)
    return D.lp(x, 2400, 2) * .25


def strike(r):
    """tube striking: starter tinks, two stuttering buzzes, then on"""
    n = S(.5); x = np.zeros(n); b = fluoro(n, r) * 3
    for a, d in [(0, .045), (.09, .04), (.13, .03), (.16, .34)]:
        i0, i1 = S(a), min(n, S(a + d)); x[i0:i1] += b[i0:i1] * np.hanning(i1 - i0) ** .2
    tk = X.hit_body(X.plate_modes(4200, 6, r=r), 'glass_shard', .08, r, contact=.03); x[:len(tk)] += tk * .4
    return x


def kachunk(r, size=1.0):
    k = SC.kick(135, 44, .45, .55, r) * size
    c = SC.clank(360 + 50 * r.random(), r, .5, 'sheet') * .45 * size
    m = min(len(k), len(c)); x = k[:m] + c[:m]
    f = fwip(r, .1); x[S(.012):S(.012) + len(f)] += f * .6
    return x


def thoom(r, f0=68, f1=33, dur=1.6):
    return SC.sub(f0, f1, dur, 1.2)


def crash(r, dur=2.4):
    n = S(dur); t = tt(n)
    x = D.hp(nz(n, r), 3800, 2) * np.exp(-t / .6) + D.bp(nz(n, r), 6000, 14000) * np.exp(-t / 1.1) * .5
    return x * (1 - np.exp(-t / .002))


def pop(note, r):
    """wooden pop: the copies flipping to colour (the film's colour-wave cascade)"""
    f = D.hz(note)
    x = X.hit_body(X.bar_modes(f, 5), 'wood_bright', .3, r, contact=.06)
    return np.array(x, float)


# ============================================================================ the beat: 120 BPM trap (808, claps, rolling hats) + dhol
GROOVE = TL['groove']; GR = TL['gr']
ROOTS = ['D2', 'B1', 'G1', 'A1']                      # one 808 note per bar: I - vi - IV - V
CHORDS = [['D3', 'F#3', 'A3'], ['B2', 'D3', 'F#3'], ['G2', 'B2', 'D3'], ['A2', 'C#3', 'E3']]


def k808(note, dur, r=None, drive=2.4, punch=1.3, glide=None):
    """the 808: a sine with a pitch punch, long tail, saturated so laptop and hall speakers still hear its harmonics"""
    f = D.hz(note); n = S(dur + .03); t = tt(n)
    ft = f * (1 + punch * np.exp(-t / .016))
    if glide: ft = ft * (D.hz(glide) / f) ** np.clip((t - dur * .45) / (dur * .5), 0, 1)
    x = np.sin(2 * np.pi * np.cumsum(ft) / SR) * (1 - np.exp(-t / .0015)) * np.exp(-t / max(.18, dur * .6))
    x[-S(.03):] *= np.linspace(1, 0, S(.03))
    x = np.tanh(drive * x) / np.tanh(drive)
    return X.nrm(D.lp(x, 3200), .9)


def snare(r, tone=190):
    n = S(.32); t = tt(n)
    x = np.sin(2 * np.pi * tone * t * (1 + .4 * np.exp(-t / .01))) * np.exp(-t / .045) * .8 + D.bp(nz(n, r), 1400, 9000) * np.exp(-t / .1)
    return X.nrm(x * (1 - np.exp(-t / .0007)), .9)


def ohat(r):
    n = S(.3); t = tt(n)
    return X.nrm(D.hp(nz(n, r), 7200, 2) * np.exp(-t / .085), .6)


def hat(r, dur=.04):
    return X.nrm(SC.tick(r, 8800, dur), .55)


def circ_lp(x, f):
    """low-pass a loop without a seam: filter three laps, keep the middle one"""
    n = len(x); y = D.lp(np.concatenate([x, x, x], 0), f); return y[n:2 * n]


def trap(bus, a, b, lvl=0.0, seed=0, hats=True, rolls=True, d808=-5.0, kit=True, roots=ROOTS, bars0=0):
    """the beat from a to b, bars starting at a: kick + 808 on GROOVE kicks, clap + snare on GROOVE claps,
    hats on the eighths with a 1/32 roll every second bar and a triplet every fourth"""
    bar = 4 * BT; k = bars0; t0 = a
    while t0 < b - 1e-6:
        root = None if callable(roots) else roots[k % len(roots)]
        ks = [t0 + x * BT for x in GROOVE['kick']] + [t0 + bar]
        for j in range(len(GROOVE['kick'])):
            at = ks[j]
            if at >= b - 1e-6: continue
            if kit: bus.add(SC.kick(150, 48, .3, .55, R('tk', seed, k, j)), at, lvl - 6, 0, peak=True)
            bus.add(k808(roots(at) if callable(roots) else root, (ks[j + 1] - at) * .97, R('808', seed, k, j)), at, lvl + d808, 0)
        for j, cb in enumerate(GROOVE['clap']):
            at = t0 + cb * BT
            if at >= b - 1e-6 or not kit: continue
            bus.add(SC.clap(R('tc', seed, k, j)), at, lvl - 7, -.08, {'plate': -14}, peak=True)
            bus.add(snare(R('ts', seed, k, j)), at, lvl - 10, .06, {'plate': -16}, peak=True)
        if hats:
            for q in range(8):
                at = t0 + q * BT / 2
                if at >= b - 1e-6: continue
                if rolls and k % 2 == 1 and q == 7:
                    for s_ in range(4): bus.add(hat(R('hr', seed, k, s_), .03), at + s_ * BT / 8, lvl - 21 + s_ * 1.2, .3)
                elif rolls and k % 4 == 2 and q == 5:
                    for s_ in range(3): bus.add(hat(R('ht', seed, k, s_), .03), at + s_ * BT / 6, lvl - 20, .3)
                else:
                    bus.add(hat(R('hh', seed, k, q)), at, lvl - 20 + (2.5 if q % 2 == 0 else 0), .3)
            if k % 2 == 0 and t0 + 3.5 * BT < b - 1e-6: bus.add(ohat(R('oh', seed, k)), t0 + 3.5 * BT, lvl - 21, -.25)
        t0 += bar; k += 1


def theme_bells(bus, t0, lvl=0.0, octs=1, seed=0, notes=None):
    """the film's theme on bells + plucks, an octave up: every note on a written word / letter"""
    for k, (bb, nt, d) in enumerate(notes or CALL):
        n_ = up(nt, octs)
        bus.add(SC.bell(n_, 1.6), t0 + bb * BT, lvl - 4 + (1.5 if k in (0, 4, 11) else 0), -.2 + .4 * (k / 11), {'plate': -10}, peak=True)
        bus.add(SC.pluck(n_, .9, R('tp', seed, k), .7), t0 + bb * BT, lvl - 7, .2 - .4 * (k / 11), {'plate': -12})


def hold_beat(H, at0, lvl=-14.0, seed=0, lpf=1500, roots=ROOTS, extra=None):
    """the quiet beat under the speaker: the same groove, muffled as if through a wall, a seamless H-second loop"""
    lp_ = Loop(H); trap(lp_, 0, H, 0, seed, hats=True, rolls=False, d808=-4, roots=roots)
    if extra: extra(lp_)
    return circ_lp(lp_.render(), lpf) * float(D.db(lvl))


def impact(bus, at, root, lvl=0.0, seed=0, chord=None, crash_=True, big=1.0):
    bus.add(SC.slam(R('im', seed), .7 * big, 90), at, lvl - 7, 0, {'hall': -12}, peak=True)
    bus.add(SC.kick(165, 44, .45, .7, R('imk', seed)), at, lvl - 3, 0, peak=True)
    bus.add(k808(root, .9 * big, R('im8', seed)), at, lvl - 3, 0)
    bus.add(snare(R('ims', seed)), at, lvl - 9, 0, {'plate': -12}, peak=True)
    bus.add(SC.clap(R('imc', seed)), at, lvl - 9, 0, {'plate': -12}, peak=True)
    if chord: bus.add(SC.brass(chord, .4, peak=2600), at, lvl - 9, 0, {'hall': -12})
    if crash_: bus.add(crash(R('imcr', seed), 1.8), at, lvl - 12, 0, {'plate': -10})


def snare_roll(bus, a, b, lvl0, lvl1, seed=0, n=16):
    """a snare roll that speeds up: eighths -> sixteenths -> thirty-seconds"""
    for k in range(n):
        u = k / (n - 1); at = a + (b - a) * (1 - (1 - u) ** 1.6) - .004
        bus.add(snare(R('roll', seed, k)), at, lvl0 + (lvl1 - lvl0) * u, (k % 2 - .5) * .2, {'plate': -14}, peak=True)


# ============================================================================ the music box tune, and copying it
CALL = SC.CALL        # D E F# A | A B A F# E | F# A D'  (the film's theme, major)
ANSWER = SC.ANSWER


def music_box_phrase(semis=12, detune=0.0, seed=0):
    """the theme on bells + plucks (the copier copies this tune)"""
    n = S(4.0 + 2.0); x = np.zeros(n)
    for b, nt, d in CALL:
        m = D.midi(nt) + semis
        v = SC.bell(D.note_name(m), 1.5) * .8; pl = SC.pluck(D.note_name(m), .9, R('mbp', b, seed), .7); v[:len(pl)] += pl[:len(v)] * .5
        i = S(b * BT); x[i:i + len(v)] += v[:n - i] * (.85 if b % 1 else 1.0)
    return x


def copy_degrade(x, amt, r):
    """a photocopy of a sound: each pass loses top end, bits and steadiness, and gains hiss"""
    n = len(x); a = np.clip(amt, 0, 1)
    # wobble (wow/flutter) grows
    pos = np.arange(n) + (a ** 1.3) * (90 * np.sin(2 * np.pi * .9 * tt(n)) + 40 * D.smooth_noise(n, 6, r))
    y = D.interp_cubic(x, np.clip(pos, 0, n - 1))
    # sample-and-hold decimation
    fac = 1 + (a ** 1.6) * 34
    idx = np.floor(np.cumsum(1.0 / fac)).astype(int)
    first = np.r_[0, np.flatnonzero(np.diff(idx)) + 1]
    held = np.repeat(y[first], np.diff(np.r_[first, n]))
    # bit crush
    bits = 15 - 12 * a ** 1.2
    q = 2 ** (bits - 1)
    y = np.round(held * q) / q
    y = D.tv_filt(y, 'lp', np.clip(9000 * (1 - a) ** 2 + 500, 400, 12000), .8)
    y = y + D.noise_band(n, 300, 6000, r) * a ** 1.5 * .22
    return y * (1 - .35 * a)


# ============================================================================ beats
OUT = {}


def tp_limit(x, ceil_db=-1.3, look=.0015, rel=.09, block=32):
    """true-peak look-ahead limiter: 4x oversampled detection; the gain is min-filtered over a radius >= its smoothing
    radius, so the smoothed gain at any peak is never above what that peak needs (no overshoot, no clipping)"""
    c = float(D.db(ceil_db))
    e = np.max(np.abs(ss.resample_poly(x, 4, 1, axis=0)), 1)
    e = np.pad(e, (0, max(0, 4 * len(x) - len(e))))[:4 * len(x)].reshape(-1, 4).max(1)
    need = np.minimum(1.0, c / np.maximum(e, 1e-9))
    r = S(look)
    g = ndimage.minimum_filter1d(need, 2 * r + 1, mode='nearest')
    nb = int(np.ceil(len(g) / block)); gb = np.ones(nb * block); gb[:len(g)] = g; gb = gb.reshape(nb, block).min(1)
    a = np.exp(-block / (rel * SR)); out = np.empty(nb); prev = 1.0
    for i, t in enumerate(gb):
        prev = t if t < prev else prev + (1 - prev) * (1 - a); prev = min(prev, 1.0); out[i] = prev
    g = np.minimum(g, np.repeat(out, block)[:len(g)])
    g = ndimage.uniform_filter1d(g, 2 * r + 1, mode='nearest')
    return x * g[:, None]


def master(x, gain_db, ceil=-1.3):
    """glue + true-peak ceiling (the beds are added after this, untouched, so the loops stay exact)"""
    y = x * float(D.db(gain_db))
    y = D.compress(y, thr=-15, ratio=2.0, att=.012, rel=.18, knee=8)
    return tp_limit(y, ceil)


def finish(name, oneshot, bed, loop_start, hold, fade_from, gain_db, bed_at=0.0, bed_in=(0.0, 0.0)):
    """one-shot (mastered, faded out before the loop) + periodic bed, written as one file.
    bed phase 0 sits at bed_at; the bed fades in over bed_in=(t0, t1) and is untouched from t1 on (t1 <= loop_start),
    so [loop_start, loop_start + hold) is exactly one period of it: a perfect loop."""
    n = S(loop_start + hold); assert len(bed) == S(hold) and bed_in[1] <= loop_start
    a = np.zeros((n, 2)); m = min(n, len(oneshot)); a[:m] = oneshot[:m]
    fo = np.ones(n); i0, i1 = S(fade_from), S(loop_start - .02)
    fo[i0:i1] = np.cos(np.linspace(0, np.pi / 2, i1 - i0)) ** 2; fo[i1:] = 0
    a = master(a, gain_db) * fo[:, None]
    idx = (np.arange(n) - S(bed_at)) % len(bed)
    ramp = np.ones(n); j0, j1 = S(bed_in[0]), S(bed_in[1])
    ramp[:j0] = 0
    if j1 > j0: ramp[j0:j1] = np.sin(np.linspace(0, np.pi / 2, j1 - j0)) ** 2
    b = bed[idx] * ramp[:, None]
    out = a + b
    OUT[name] = dict(x=out, loopStart=loop_start, loopEnd=loop_start + hold)
    return out


def room_bed(dur, seed, level_db=-52):
    """the hush of a big room full of people: a seamless loop"""
    r = R('room', seed); n = S(dur + .6)
    x = D.lp(D.brown(n, r), 420, 2) * .8 + D.noise_band(n, 200, 1200, r) * .08
    st = np.stack([x, D.lp(D.brown(n, R('room', seed, 'R')), 420, 2) * .8 + D.noise_band(n, 200, 1200, R('room', seed, 'r2')) * .08], 1)
    return seamless(st, dur, .6) * float(D.db(level_db))


# ---------------------------------------------------------------- beat 0: THOUGHT / OF THE / DAY slam in, the page drops on the bar
def beat0():
    b = T['b0']; bus = Bus(8.0); r = R('b0'); g = GR[0]
    # the title: three hits on the first three beats, climbing D - F# - A
    for i, (at, root, ch) in enumerate(zip(b['title'], ['D2', 'F#2', 'A1'], [['D3', 'A3', 'D4'], ['F#3', 'A3', 'D4'], ['A3', 'D4', 'F#4']])):
        impact(bus, at, root, [-1, -3, 0][i], 10 + i, ch, crash_=i != 1, big=[1, .7, 1.1][i])
    # roll + riser into the drop, the title whooshes past the camera, a breath of air while the page falls
    snare_roll(bus, b['title'][2] + BT * .5, b['out'], -22, -11, 1, 10)
    sw = SC.noise_swell(b['out'] - b['title'][2], 500, 8000, R('rs0'), .99); bus.add(sw, b['title'][2], -16)
    bus.add(SC.whoosh(.42, R('wh0'), 300, 6000), b['out'] - .05, -10, 0, {'hall': -14})
    bus.add(SC.whoosh(.5, R('wh1'), 200, 2600), b['fall'][0], -14, -.2)
    bus.add(fwip(r, .16, 500, 2400), b['fall'][1] - .1, -16)
    # the page SLAMS onto the desk on the downbeat, and the beat drops
    land = b['fall'][1]
    bus.add(paper_land(r, 1.8), land, -3, 0, {'room': -10}, peak=True)
    impact(bus, land, 'D2', 0, 20, ['D3', 'A3', 'D4', 'F#4'], big=1.2)
    trap(bus, land, g['ls'], -2, 0)
    # pencil, then a two-bell sign-on on the grid
    h0, h1 = b['head']; bus.add(pen(h1 - h0 - .12, 'pencil', 1), h0, -17, -.15, {'room': -18})
    bus.add(pen(.14, 'pencil', 2, True), h1 - .14, -18, -.1)
    c0, c1 = b['cls']; bus.add(pen(c1 - c0, 'pencil', 3), c0, -19, .35, {'room': -18})
    bus.add(SC.bell('A5', 1.6), 3.0, -13, .1, {'plate': -10}, peak=True)
    bus.add(SC.bell('D6', 2.0), 3.25, -12, .15, {'plate': -10}, peak=True)
    h = g['hold']
    return finish('beat0', bus.render(), hold_beat(h['period'], h['at'], -19, 0), g['ls'], h['period'], g['fade'], 3,
                  bed_at=h['at'], bed_in=tuple(h['in']))


# ---------------------------------------------------------------- beat 1: the original is written, on the beat
INK1 = ['gel', 'marker', 'marker', 'ballpoint']
B1_ROOTS = ['D2', 'B1', 'D2', 'A1']
B1_CHORDS = [CHORDS[0], CHORDS[1], CHORDS[0], CHORDS[3]]
INK_BIG = ['marker', 'crayon', 'brush', 'marker', 'gel', 'gel', 'crayon', 'marker']


def beat1():
    b = T['b1']; bus = Bus(12.0); r = R('b1'); t0 = b['t0']; g = GR[1]
    # pick-up: a reversed cymbal sucks in to the downbeat
    rc = crash(R('rc1'), 1.2)[::-1][-S(t0):] * np.linspace(0, 1, S(t0)) ** 1.5; rc[-S(.004):] *= np.linspace(1, 0, S(.004))
    bus.add(np.stack([rc, crash(R('rc1', 'R'), 1.2)[::-1][-S(t0):] * np.linspace(0, 1, S(t0)) ** 1.5], 1), 0, -10)
    bus.add(crash(R('c1'), 1.6), t0, -14, 0, {'plate': -10})
    trap(bus, t0, g['ls'], -3, 1, roots=B1_ROOTS)
    # the theme: every word / letter lands on a note
    theme_bells(bus, t0, -3, 1, 1)
    for k, ch in enumerate(B1_CHORDS * 2):
        bus.add(SC.strings([up(x) for x in ch], 2.0, att=.3, rel=.8, cut=2200), t0 + k * 2.0, -24, 0, {'plate': -6})
    # pens, under the music
    for i, (a, d) in enumerate(b['words']):
        bus.add(pen(d, INK1[i], 10 + i), a, -24, -.35 + .2 * i, {'room': -16})
    for i, a in enumerate(b['letters']):
        bus.add(pen(.17, INK_BIG[i], 20 + i), a, -22, -.4 + .8 * i / 7, {'room': -16})
    # THE THUMBPRINT: the drop of this part
    th = b['thumb']
    impact(bus, th, 'D2', 0, 30, ['D3', 'F#3', 'A3', 'D4'], big=1.1)
    bus.add(SC.choir(['D4', 'F#4', 'A4'], 1.4), th, -18, 0, {'plate': -4})
    bus.add(SC.bell('D6', 2.4), th, -14, .2, {'plate': -8}, peak=True)
    # doodles
    bus.add(pen(b['ul1'][1], 'marker', 31, True), b['ul1'][0], -20, -.1)
    bus.add(pen(b['ul2'][1], 'marker', 32, True), b['ul2'][0], -21, .05)
    bus.add(pen(b['rocket'][1], 'ballpoint', 33), b['rocket'][0], -20, .35, {'room': -16})
    bus.add(SC.whoosh(.45, R('rk'), 700, 6000), b['rocket'][0] + .4, -16, .45)
    bus.add(SC.bell('A6', 1.4), b['star'][0] + .02, -15, .55, {'plate': -10}, peak=True)
    h = g['hold']
    return finish('beat1', bus.render(), hold_beat(h['period'], h['at'], -19, 1, roots=B1_ROOTS[:2]), g['ls'], h['period'], g['fade'], 1,
                  bed_at=h['at'], bed_in=tuple(h['in']))


# ---------------------------------------------------------------- beat 2: the photocopier
def beat2():
    b = T['b2']; snap = b['snap']; bus = Bus(18.0); r = R('b2')
    C = TL['copies']
    # wake: relay + fan spin-up, the machine bed until the snap
    bus.add(relay(R('wake'), 700), .02, -10, -.1, {'room': -10}, peak=True)
    SI = snap - .45                            # the copies start flying into line: everything stops, the room inhales
    n = S(SI); spin = np.minimum(1, tt(n) / .45) ** 2
    h = hum(n, R('hum'), 50) * spin
    h[-S(.03):] *= np.linspace(1, 0, S(.03))
    bus.add(h, 0, -24, 0, width=.6)
    # scan sweeps (pan follows the bar, left to right)
    for i, c in enumerate(C):
        ts = c['ts']; prev = C[i - 1]['ts'] if i else .35
        sd = ts - .38 if i == 0 else min(.42, (ts - prev) * .85)
        if sd < .1: continue
        mt = motor(sd, R('mt', i), 165 + 8 * min(i, 10), 240 + 10 * min(i, 10))
        pan_ = np.linspace(-.7, .7, len(mt))
        st = np.stack([mt * np.cos((pan_ + 1) * np.pi / 4), mt * np.sin((pan_ + 1) * np.pi / 4)], 1) * 1.41
        bus.add(st, ts - sd, -14 if i == 0 else -17, sends={'room': -14})
    # copies: KA-CHUNK and eject, then their landings
    for c in C:
        i, ts = c['i'], c['ts']; rr = R('cp', i)
        land = ts + c['fd']; px = float(np.clip(c['x'] / 6000, -.8, .8))
        if i < 4:
            bus.add(kachunk(rr, 1.0), ts, -5, 0, {'hall': -16}, peak=True)
        elif i < 12:
            bus.add(kachunk(rr, .75), ts, -8, 0, {'hall': -18}, peak=True)
        elif i < 28:
            bus.add(SC.kick(120, 50, .25, .4, rr), ts, -14, 0, peak=True)
            bus.add(fwip(rr, .07), ts, -16, px * .5)
        else:
            bus.add(fwip(rr, .06, 1200, 6500), ts, -21, px)
        bus.add(paper_land(rr, .6 if i < 12 else .35), land, -15 - min(10, i * .25), px, {'room': -16}, peak=True)
    # the paper storm under the spray
    ps = np.stack([paper_flutter(.65, R('storm')), paper_flutter(.65, R('storm', 'R'))], 1) * 1.6
    bus.add(ps, 6.9, -17, sends={'hall': -14})
    # music: the tune, copied and copied; under it the machine groove and a dark drone
    phr = np.zeros(S(snap - 1.5 + .2)); p1 = music_box_phrase(12, 0, 1); p2 = music_box_phrase(12, 30, 2)
    phr[:min(len(phr), len(p1))] += p1[:len(phr)]; m2 = len(phr) - S(4.0); phr[S(4.0):] += p2[:m2]
    t_ = tt(len(phr)) + 1.5
    amt = np.clip((t_ - 1.4) / (7.6 - 1.4), 0, 1) ** 1.15
    deg = copy_degrade(phr, amt, R('deg'))
    ce = S(SI - 1.5); deg[ce - S(.025):ce] *= np.linspace(1, 0, S(.025)); deg[ce:] = 0
    deg *= np.linspace(D.db(-3), D.db(1.5), len(deg))
    bus.add(deg, 1.5, -13, .1, {'hall': -10})
    for k in range(int((SI - 1.5) / BT) + 1):
        at = 1.5 + k * BT; g = np.clip((at - 3.5) / (7.5 - 3.5), 0, 1)        # the build: 0 -> 1
        if k >= 4:
            bus.add(SC.kick(r=R('gk', k % 3)), at, -14 + 5 * g, 0, {'hall': -18}, peak=True)
        if at >= 3.5 and k % 2 == 1:
            bus.add(SC.clank(400 + 30 * (k % 3), R('gc', k % 4)), at, -19 + 4 * g, .2 * (1 if k % 4 == 1 else -1), {'hall': -12}, peak=True)
        sub_ = 1 if at < 3.5 else 2 if at < 5.5 else 4
        for q in range(sub_):
            if at >= 3.5:
                bus.add(SC.tick(R('gh', k, q)), at + q * BT / sub_, -28 + 3 * (q % 2) + 4 * g, .35)
    for k in range(int((SI - 3.5) / (2 * BT)) + 1):                       # the 808 pedal, half notes, building
        at = 3.5 + k * 2 * BT; g = np.clip((at - 3.5) / (7.5 - 3.5), 0, 1)
        if at < SI - .05: bus.add(k808('D2', min(2 * BT, SI - at) * .95, R('p808', k)), at, -12 + 5 * g, 0)
    snare_roll(bus, 5.5, SI - .02, -24, -9, 2, 20)
    drone = SC.pad(['D2', 'A2', 'D3'], SI - 1.5, cut=600, att=2.5)[:S(SI - 1.5)]
    drone = drone * np.linspace(.25, 1, len(drone)); drone[-S(.025):] *= np.linspace(1, 0, S(.025))
    bus.add(drone, 1.5, -16, 0, {'hall': -8})
    sh = SC.shepard(2.6, True, R('shep'))[:S(2.6)]; sh[-S(.02):] *= np.linspace(1, 0, S(.02)); bus.add(sh, SI - 2.6, -16)
    sw = SC.noise_swell(1.6, 400, 7000, R('sw'), .99); sw[-S(.02):] *= np.linspace(1, 0, S(.02)); bus.add(sw, SI - 1.6, -17)
    # the inhale: a reversed crash sucks the air out while the copies riffle into line, faster and faster
    inh = crash(R('inh'), 1.2)[::-1][-S(snap - SI):]; inh = inh * np.linspace(0, 1, len(inh)) ** .6
    bus.add(np.stack([inh, crash(R('inh', 'R'), 1.2)[::-1][-len(inh):] * np.linspace(0, 1, len(inh)) ** .6], 1), SI, -11)
    bus.add(SC.noise_swell(snap - SI, 300, 9000, R('inh2'), .999), SI, -15)
    for k in range(46):
        u = k / 45; at = SI + (snap - SI - .012) * u ** .62; rr = R('riffle', k)
        n_ = S(.03); tk = D.hp(nz(n_, rr), 2200) * np.exp(-tt(n_) / .0035) + X.crackle(n_, rr, 400, 1500, 7000, .6) * np.exp(-tt(n_) / .008) * .5
        bus.add(tk, at, -25 + 11 * u, float(rr.uniform(-.85, .85)))
    # THE SNAP: every copy slams into line
    bus.add(SC.slam(R('snap'), 1.25, 100), snap, -1, 0, {'hall': -6}, peak=True)
    bus.add(k808('D2', 1.6, R('snap808'), glide='D1'), snap, -3, 0)
    whap = paper_land(R('whap'), 2.2) + D.lp(nz(S(.35), R('whap2')), 3000, 2) * np.exp(-tt(S(.35)) / .03) * 1.5
    bus.add(whap, snap, -4, 0, {'hall': -8}, width=1.0, peak=True)
    bus.add(crash(R('cr2'), 2.0), snap, -14, 0, {'hall': -10})
    # banks of lights strike on, each wider, deeper, further away
    for k, (a, b2_, on) in enumerate(TL['banks'][1:]):
        rr = R('bank', k)
        bus.add(relay(rr, 600 - 60 * k), on - .01, -9 - 2 * k, (-.5, .5, -.3, .3)[k], {'warehouse': -6 + k}, peak=True)
        bus.add(strike(rr), on, -16 - k, (.4, -.4, .2, -.2)[k], {'warehouse': -8 + k})
        bus.add(thoom(rr, 64 - 5 * k, 31), on, -6 - 1.5 * k, 0, {'warehouse': -10 + k})
        bus.add(SC.pad(['D2', 'A2'], 1.0, cut=500, att=.05), on, -20 - k, 0, {'warehouse': -4})
    # hold: the hall of copies hums
    lp_ = Loop(4.0); n4 = S(4.0)
    lp_.add(fluoro(n4, R('fl')), 0, -40, -.2, {'warehouse': -8})
    lp_.add(fluoro(n4, R('fl2')) * .7, 0, -43, .35, {'warehouse': -8})
    h4 = seamless(D.lp(nz(S(4.5), R('fh')), 520, 2) * .5, 4.0, .5) + D.lp(D.saw(50, n4), 380, 2) * .5 + D.sine(100, n4) * .3
    lp_.add(h4, 0, -46, 0, {'warehouse': -12})
    bed = lp_.render() + room_bed(4.0, 2, -54)
    on = TL['banks'][1][2]
    one = bus.render()
    auto = D.db(np.interp(tt(len(one)), [0, 1.4, 7.5, SI, SI + .01], [-2, -4, 1, 1, 0]))   # the build, then the slam at full
    return finish('beat2', one * auto[:, None], bed, 15.0, 4.0, 13.5, 0, bed_at=on, bed_in=(on, on + .5))


# ---------------------------------------------------------------- beat 3: the original breaks out
PROG = [('D2', ['D3', 'F#3', 'A3']), ('G1', ['G2', 'B2', 'D3']), ('B1', ['B2', 'D3', 'F#3']), ('A1', ['A2', 'C#3', 'E3'])]
PROG_HOLD = [('D2', ['D3', 'F#3', 'A3']), ('G2', ['G3', 'B3', 'D4']), ('B1', ['B2', 'D3', 'F#3']), ('A1', ['A2', 'D3', 'E3'])]
def beat3():
    b = T['b3']; TB = b['burst']; bus = Bus(16.0)
    # power down from the outside in
    for gi in range(4, -1, -1):
        t0 = .44 - gi * .1
        bus.add(relay(R('off', gi), 520 + 40 * gi), t0, -12 - gi, (-.4, .4, -.2, .2, 0)[gi], {'warehouse': -8}, peak=True)
    n = S(.6); f = 50 * np.exp(-tt(n) / .3)
    pdn = (np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + np.sin(4 * np.pi * np.cumsum(f) / SR) * .3) * np.exp(-tt(n) / .22)
    bus.add(D.lp(pdn, 600), 0, -12)
    # two pushes from behind the last copy
    for at, lv in [(.6, -9), (.95, -4)]:
        bus.add(SC.sub(80, 42, .8, .5), at, lv, 0, {'room': -10}, peak=True)
        bus.add(D.lp(nz(S(.2), R('push', at)), 500, 2) * np.exp(-tt(S(.2)) / .03), at, lv - 4, peak=True)
        bus.add(X.crackle(S(.25), R('creak', at), 500, 500, 3000, .8), at + .01, lv - 6)
    bus.add(SC.noise_swell(TB - .95, 250, 6000, R('rsw'), .999), .95, -11)
    shp = SC.shepard(TB - .95, True, R('shp3')); bus.add(shp, .95, -16)
    # THE BURST
    bus.add(rip(R('rip'), .55), TB - .01, -4, 0, {'hall': -14})
    bus.add(SC.slam(R('burst'), 1.0, 90), TB, -3, 0, {'hall': -8}, peak=True)
    bus.add(crash(R('cr3'), 3.0), TB, -9, 0, {'plate': -8})
    bus.add(SC.brass(['D3', 'A3', 'D4', 'F#4'], 1.3, fall=0.0), TB, -8, 0, {'hall': -8})
    bus.add(SC.choir(['D4', 'F#4', 'A4', 'D5'], 1.6), TB, -16, 0, {'plate': -4})
    bus.add(SC.dhol('dha', R('d0')), TB, -4, 0, {'stage': -12}, peak=True)
    bus.add(k808('D2', 1.0, R('b808')), TB, -2, 0)
    bus.add(SC.kick(170, 42, .5, .8, R('bk')), TB, -2, 0, peak=True)
    for q in range(8):                                                     # hats run under the colour wave
        bus.add(hat(R('bw', q)), TB + .25 + q * BT / 4, -22 + q * .8, .3)
    # the colour wave: a wooden pop for every copy that turns into somebody's original
    cx, cy = TL['cell']; w0, wk = TL['wave']
    penta = ['D', 'E', 'F#', 'A', 'B']; pops = []
    for j in range(-6, 7):
        for i in range(-9, 10):
            if i == 0 and j == 0: continue
            d = np.hypot(i, j * cy / cx)
            if d > 8.5: continue
            if D.rng('popkeep', i, j).random() > max(.25, 1 - d / 9): continue
            pops.append((TB + w0 + d * wk + .3 * .5, i, j, d))   # the flip shows its colour at half-turn
    for k, (at, i, j, d) in enumerate(sorted(pops)):
        oc = 5 + min(1, int(d / 4.5))
        nt = penta[(i * 3 + j * 2 + 20) % 5] + str(oc)
        bus.add(pop(nt, R('pop', i, j)), at, -16 - d * 1.0, float(np.clip(i / 8, -.9, .9)), {'plate': -12}, peak=True)
    # DON'T · DIE · A · COPY: stamped, on the beat, climbing the chord
    notes = ['D4', 'F#4', 'A4', 'D5']
    for k, at in enumerate(b['words']):
        rr = R('word', k)
        bus.add(SC.dhol('dha', rr), at, -4 + k, 0, {'stage': -12}, peak=True)
        bus.add(SC.clap(rr), at, -9 + k, -.1, {'plate': -12}, peak=True)
        bus.add(SC.kick(110, 46, .3, .6, rr), at, -7 + k, 0, peak=True)
        bus.add(paper_land(rr, 1.0), at, -10, .1, peak=True)
        bus.add(SC.brass([notes[k], D.note_name(D.midi(notes[k]) - 12)], .32, peak=2400), at, -9, 0, {'hall': -12})
        bus.add(k808(['D2', 'F#2', 'A2', 'D2'][k], .45 if k < 3 else .5, R('w808', k)), at, -4, 0)
    # dhol roll into the thumbprint
    for q in range(8):
        at = b['words'][3] + q * (b['thumb'] - b['words'][3]) / 8
        bus.add(SC.dhol('ge' if q % 2 else 'dha', R('roll', q)), at, -14 + q * 1.1, (q % 2 - .5) * .3, {'stage': -14}, peak=True)
    # THE THUMBPRINT: everything lands
    th = b['thumb']
    bus.add(SC.slam(R('thumb'), .7, 80), th, -6, 0, {'hall': -10}, peak=True)
    bus.add(SC.kick(140, 42, .6, .6, R('thk')), th, -3, 0, peak=True)
    bus.add(crash(R('cr4'), 3.0), th, -10, 0, {'plate': -8})
    bus.add(SC.brass(['D3', 'F#3', 'A3', 'D4'], .9, peak=2200), th, -7, 0, {'hall': -10})
    # the theme, full band, two bars (the film's NOW: dhol, claps, plucks, strings, bansuri lead)
    bar0 = th
    for bt in range(8):
        at = bar0 + bt * BT; q = BT / 4
        if bt % 4 == 0: bus.add(SC.dhol('dha', R('gd', bt)), at, -6, 0, {'stage': -14}, peak=True)
        if bt % 4 == 2: bus.add(SC.dhol('ge', R('gg', bt)), at, -9, -.1, {'stage': -14}, peak=True)
        bus.add(SC.dhol('ge', R('g2', bt)), at + 3 * q, -15, .1, peak=True)
        if bt % 2 == 1:
            bus.add(SC.stick(R('st', bt)), at, -9, .2, {'stage': -12}, peak=True)
            bus.add(SC.clap(R('cl', bt)), at, -8, -.15, {'plate': -12}, peak=True)
    trap(bus, bar0, bar0 + 8 * BT, -2, 3, roots=lambda at: ['D2', 'G1', 'B1', 'A1'][int((at - bar0 + 1e-6) / (2 * BT)) % 4])
    for k, (bs, ch) in enumerate(PROG):
        at = bar0 + k * 2 * BT
        bus.add(SC.strings([up(x) for x in ch], 2 * BT, att=.2), at, -18, 0, {'plate': -8})
        for p in range(4):
            nt = up([ch[0], ch[1], ch[2], ch[1]][p])
            bus.add(SC.pluck(nt, .9), at + p * BT / 2, -19 + 3 * (p % 2 == 0), .4 * (1 if p % 2 else -1), {'plate': -10})
    for bb, nt, d in CALL:
        bus.add(SC.lead(up(nt), d * BT * .95), bar0 + bb * BT, -9, -.05, {'plate': -8})
        bus.add(SC.bell(up(nt, 2), 1.2), bar0 + bb * BT, -17, .25, {'plate': -10}, peak=True)
    # the final chord
    end = bar0 + 8 * BT
    bus.add(SC.dhol('dha', R('fin')), end, -4, 0, {'stage': -10}, peak=True)
    bus.add(crash(R('cr5'), 3.5), end, -10, 0, {'plate': -6})
    bus.add(SC.brass(['D3', 'A3', 'D4', 'F#4'], 1.6, peak=1800), end, -9, 0, {'hall': -8})
    bus.add(SC.strings(['D4', 'F#4', 'A4', 'D5'], 2.6, att=.05, rel=1.8), end, -14, 0, {'plate': -6})
    bus.add(SC.bell('D6', 3.0), end, -16, .2, {'plate': -8}, peak=True)
    bus.add(k808('D2', 1.8, R('end808'), glide='D1'), end, -3, 0)
    bus.add(SC.kick(165, 44, .45, .7, R('endk')), end, -3, 0, peak=True)
    # hold: a soft 4-bar loop of the same harmony (quiet, under the speaker)
    H = 8.0; lp_ = Loop(H)
    for k, (bs, ch) in enumerate(PROG_HOLD):
        at = k * 2.0
        lp_.add(SC.strings(ch, 2.0, att=.6, rel=.8, cut=1500), at, -22, 0, {'plate': -4})
        for p in range(4):
            nt = up([ch[0], ch[1], ch[2], ch[1]][p])
            lp_.add(SC.pluck(nt, 1.2), at + p * .5, -27 + 2 * (p == 0), .35 * (1 if p % 2 else -1), {'plate': -6})
    g = GR[3]; h = g['hold']
    bed = lp_.render() * float(D.db(-9)) + hold_beat(H, h['at'], -17, 3, 1800, roots=['D2', 'G1', 'B1', 'A1'])
    end = b['D']; ph0 = h['at']            # the loop's first chord lands one bar after the final chord, on the grid
    assert abs(ph0 - (end + 2.0)) < 1e-9
    return finish('beat3', bus.render(), bed, 12.5, H, 11.0, 0, bed_at=ph0, bed_in=(ph0 - .4, ph0 + .1))


# ============================================================================ output + QA
def write_all():
    os.makedirs(HERE, exist_ok=True)
    js = {'sr': SR, 'beats': []}
    for k in range(4):
        o = OUT['beat%d' % k]; x = o['x']
        sf.write(os.path.join(HERE, 'beat%d.wav' % k), x, SR, subtype='PCM_24')
        buf = io.BytesIO(); sf.write(buf, x, SR, format='FLAC', subtype='PCM_16')
        js['beats'].append({'loopStart': o['loopStart'], 'loopEnd': o['loopEnd'], 'data': base64.b64encode(buf.getvalue()).decode()})
    with open(os.path.join(ROOT, 'audio.js'), 'w') as f:
        f.write('// generated by audio/score.py: FLAC per beat + seamless hold-loop points (seconds)\nwindow.TOTD_AUDIO = ')
        json.dump(js, f); f.write(';\n')


def qa():
    lines = ['# THOUGHT OF THE DAY: sound, measured', '',
             '| Beat | Length | Loop | Integrated | Loudest 3 s | Hold bed | True peak | Loop join step (median step) |',
             '|---|---|---|---|---|---|---|---|']
    for k in range(4):
        o = OUT['beat%d' % k]; x = o['x']; ls, le = S(o['loopStart']), S(o['loopEnd'])
        st = max(D.lufs_ungated(x[i:i + S(3)]) for i in range(0, max(1, ls - S(3)), S(.25)))
        bed = D.lufs_ungated(x[ls:le])
        join = float(np.abs(x[le - 1] - x[ls]).mean()); med = float(np.median(np.abs(np.diff(x[ls:le], axis=0)).mean(1)))
        lines.append('| %d | %.2f s | %.2f-%.2f s | %.1f LUFS | %.1f LUFS | %.1f LUFS | %.2f dBTP | %.5f (%.5f) |' % (
            k, len(x) / SR, o['loopStart'], o['loopEnd'], D.lufs(x[:ls]), st, bed, D.true_peak_db(x), join, med))
    # sync check: transient peaks near key events
    def peak_near(x, at, w=.03):
        a = np.abs(x.mean(1)); i0, i1 = S(at - w), S(at + w); return (i0 + int(np.argmax(a[i0:i1]))) / SR - at
    chk = [('beat0', T['b0']['fall'][1], 'page lands'), ('beat1', T['b1']['thumb'], 'thumbprint'),
           ('beat2', T['b2']['snap'], 'SNAP'), ('beat3', T['b3']['burst'], 'burst'), ('beat3', T['b3']['thumb'], 'thumbprint THUD')]
    lines += ['', '| Event | Beat | Picture | Sound peak offset |', '|---|---|---|---|']
    for name, at, what in chk:
        lines.append('| %s | %s | %.3f s | %+.1f ms |' % (what, name, at, 1000 * peak_near(OUT[name]['x'], at)))
    open(os.path.join(HERE, 'QA.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    beat0(); beat1(); beat2(); beat3()
    write_all(); qa()
