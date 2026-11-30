# -*- coding: utf-8 -*-
"""
score.py : the whole soundtrack of BUILT DIFFERENT in one deterministic render.
    PYTHONUTF8=1 python3 audio/score.py            -> audio/stems/*.wav, audio/built_different_master.wav, audio/QA.md

58.000 s loop = 2,784,000 samples at 48 kHz, 120 BPM (1 beat = 12 film frames = 24,000 samples).
Every hit is placed from timeline.json, so picture and sound cannot drift apart. Everything is added with wrap-around and
reverbs are circular, so the loop join is seamless.

Voices: the brief asks for the Windows OneCore voices (Ravi, Heera). Off Windows, espeak-ng stands in; the voice cache
is keyed by text+voice, so recording the Windows voices into audio/cache/vox/ with the same names replaces them.
"""
import os, sys, json, hashlib, subprocess, shutil
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dsp as D
import sfxlib as X

SR, N, SPF, BEAT, BAR = D.SR, D.N_LOOP, D.SPF, D.BEAT, D.BAR
TL = json.load(open(os.path.join(HERE, '..', 'timeline.json')))
SH = {s['id']: s for s in TL['shots']}
def g(sid, ev=None):
    """global sample of a shot start or of one of its events"""
    s = SH[sid]; return (s['start'] + (s['events'][ev] if ev else 0)) * SPF
def fr(f): return int(round(f * SPF))
R = lambda *k: D.rng('score', *k)
M = D.Mixer()

# ============================================================================ building blocks
def T(n): return np.arange(n) / SR
def S(sec): return int(sec * SR)
def nz(n, r): return r.standard_normal(n)

def A(dur, a, d, s, r, n):
    """ADSR fitted to exactly n samples"""
    e = D.adsr(dur, a, d, s, r)
    return e[:n] if len(e) >= n else np.pad(e, (0, n - len(e)))

def env(n, a=.005, t60=.5):
    return D.perc(n, a, t60)

def kick(f0=150, f1=46, dur=.5, click=.5, r=None):
    r = r or R('kick'); n = S(dur); t = T(n)
    f = f1 + (f0 - f1) * np.exp(-t / .032)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .2)
    c = D.hp(nz(n, r) * np.exp(-t / .004), 1800) * click * .4
    return np.tanh((x + c) * 1.6)

def clank(f1=420, r=None, dur=.6, material='sheet'):
    r = r or R('clank', f1)
    m = X.hit_body(X.plate_modes(f1, 22, r=r), material, dur, r, contact=.25)
    n = len(m); t = T(n)
    return .7 * m + .5 * D.bp(nz(n, r), 1200, 5500) * np.exp(-t / .05)

def tick(r=None, f=7000, dur=.05):
    r = r or R('tick'); n = S(dur); t = T(n)
    return D.hp(nz(n, r), f) * np.exp(-t / .012)

def clap(r=None):
    r = r or R('clap'); n = S(.35); t = T(n); x = np.zeros(n)
    for k, off in enumerate((0, .008, .015, .024)):
        i = S(off); m = n - i
        x[i:] += nz(m, r) * np.exp(-np.arange(m) / SR / (.006 if k < 3 else .09))
    return D.bp(x, 900, 4500) * .8

def dhol(kind='dha', r=None):
    r = r or R('dhol', kind)
    n = S(.6); t = T(n)
    if kind in ('dha', 'ge'):
        x = D.membrane(72 if kind == 'dha' else 82, [1, 1.59, 2.14, 2.65], [1, .45, .25, .12], [.45, .3, .2, .12], n, glide=.45, tau=.025)
        x = x / (np.max(np.abs(x)) + 1e-9)
        if kind == 'dha':
            st_ = stick(r); m = min(n, len(st_)); x = x.copy(); x[:m] += .35 * st_[:m]
        return x
    return stick(r)

def stick(r=None):
    r = r or R('stick'); n = S(.25); t = T(n)
    x = D.bp(nz(n, r), 1500, 6500) * np.exp(-t / .018)
    w = X.hit_body(X.bar_modes(950, 6), 'wood_bright', .25, r, contact=.1)
    return .7 * x + .5 * w[:n]

def music_box(note, dur=1.8, r=None, detune=0.0):
    r = r or R('mb', note); f = D.hz(note) * 2 ** (detune / 1200)
    n = S(dur)
    x = D.modal([f, f * 5.42, f * 13.9, f * 2.01], [1, .28, .07, .05], [1.7, .45, .12, .9], n)
    x = x / (np.max(np.abs(x)) + 1e-9)
    c = D.hp(nz(S(.004), r), 3000) * .3
    x[:len(c)] += c
    return x

def pluck(note, dur=1.6, r=None, bright=.5):
    r = r or R('pl', note); f = D.hz(note)
    n = S(dur)
    x = D.ks(f, n, D.pluck_exc(f, r, .18, bright), t60=1.4, damp=.18, stiff=.06)
    return x / (np.max(np.abs(x)) + 1e-9)

def bell(note, dur=2.5, r=None):
    f = D.hz(note); n = S(dur)
    x = D.modal([f, 2.0 * f, 2.76 * f, 5.40 * f, 8.93 * f], [1, .55, .4, .22, .1], [2.6, 1.9, 1.3, .7, .35], n)
    return x / (np.max(np.abs(x)) + 1e-9)

def lead(note, dur, r=None, scoop=True, breath=.12, bright=.25):
    """bansuri-like: sine + a little 2nd/3rd harmonic, breath, a scoop into the note and growing vibrato"""
    r = r or R('ld', note, dur); f = D.hz(note); n = S(dur + .15)
    p = D.vib_curve(n, r, 5.2, 14, .18, .5, 3)
    if scoop: p = p * 2 ** (-.35 / 12 * np.exp(-T(n) / .05))
    fa = f * p
    x = D.sine(fa) + bright * .4 * D.sine(2 * fa) + bright * .15 * D.sine(3 * fa)
    br = D.bp(nz(n, r), f * .9, f * 4) * breath
    e = A(dur, .05, .12, .8, .15, n=n)
    if len(e) < n: e = np.pad(e, (0, n - len(e)))
    return (x + br) * e

def saws(f, n, voices=5, cents=9, r=None):
    r = r or R('saws', f)
    out = np.zeros(n)
    for k in range(voices):
        d = (k - (voices - 1) / 2) / max(1, (voices - 1) / 2) * cents
        out += D.saw(f * 2 ** (d / 1200) * (1 + .001 * D.smooth_noise(n, .5, r)), None, r.random())
    return out / voices

def strings(notes, dur, r=None, att=.35, rel=.7, cut=2600):
    r = r or R('str', tuple(notes), dur); n = S(dur + rel)
    x = np.zeros(n)
    for nt in notes:
        f = D.hz(nt) * D.vib_curve(n, r, 5.0, 6, .3, .3, 2)
        x += saws(f, n, 6, 12, r)
    x = D.lp(x, cut, 2) * A(dur, att, .3, .85, rel, n=n)
    return x / max(1, len(notes)) * 1.4

def pad(notes, dur, r=None, cut=1600, att=.15):
    """harmonium: reedy pulses with bellows wobble"""
    r = r or R('pad', tuple(notes), dur); n = S(dur + .4)
    x = np.zeros(n)
    for nt in notes:
        f = D.hz(nt)
        x += D.pulse(f * (1 + .0015 * D.smooth_noise(n, 1, r)), None, .32) + .5 * D.saw(f * 1.002, n)
    x = D.lp(x, cut, 2) * (1 + .08 * np.sin(2 * np.pi * 3.7 * T(n))) * A(dur, att, .2, .9, .4, n=n)
    return x / max(1, len(notes))

def bass(note, dur, r=None, cut=420):
    f = D.hz(note); n = S(dur + .1)
    x = D.lp(D.saw(f, n), cut, 2) * .8 + D.sine(f, n) * .7 + .25 * D.sine(2 * f, n)
    x = D.sat(x, 4) * A(dur, .004, .12, .75, .08, n=n)
    return x

def brass(notes, dur, r=None, peak=1800, fall=0.0):
    r = r or R('br', tuple(notes), dur); n = S(dur + .3); t = T(n)
    x = np.zeros(n)
    for nt in notes:
        f = D.hz(nt) * 2 ** (-fall * np.clip(t / dur, 0, 1) ** 2 / 12)
        x += saws(f, n, 4, 7, r)
    fc = 300 + (peak - 300) * np.exp(-((t - .08) / .25) ** 2) + 500 * np.exp(-t / .8)
    x = D.tv_filt(x, 'lp', np.clip(fc, 200, 8000), .9)
    x = D.sat(x, 8) * A(dur, .02, .2, .7, .25, n=n)
    return x / max(1, len(notes)) * 1.5

def choir(notes, dur, r=None, vowel='aa'):
    r = r or R('ch', tuple(notes), dur); n = S(dur + .6)
    pk = {'aa': [(730, 90, 0), (1090, 110, -4), (2440, 160, -12)], 'oo': [(300, 60, 0), (870, 90, -8), (2240, 160, -16)]}[vowel]
    x = np.zeros(n)
    for nt in notes:
        f = D.hz(nt) * D.vib_curve(n, r, 5.4, 10, .2, .4, 4)
        x += saws(f, n, 5, 14, r)
    x = D.formants(x, pk) * A(dur, .3, .2, .9, .6, n=n)
    return x / max(1, len(notes))

def noise_swell(dur, f0, f1, r=None, peak_at=1.0, q=1.2):
    r = r or R('swell', dur, f0, f1); n = S(dur); t = T(n) / dur
    fc = f0 * (f1 / f0) ** t
    x = D.tv_filt(nz(n, r), 'bp', fc, q)
    e = np.where(t < peak_at, (t / peak_at) ** 2, np.exp(-(t - peak_at) * 12))
    return x * e

def whoosh(dur, r=None, lo=300, hi=4000):
    r = r or R('whoosh', dur); n = S(dur); t = np.linspace(0, 1, n)
    fc = lo * (hi / lo) ** np.sin(np.pi * t)
    return D.tv_filt(nz(n, r), 'bp', fc, 1.0) * np.sin(np.pi * t) ** 1.5

def shepard(dur, up=True, r=None):
    n = S(dur); t = T(n) / dur; x = np.zeros(n)
    for k in range(8):
        oc = (k + (t if up else -t) * 2) % 8
        f = 40 * 2 ** oc
        w = np.exp(-((oc - 4) / 1.6) ** 2)
        x += w * np.sin(2 * np.pi * np.cumsum(f) / SR)
    return x / 3 * t ** 1.5

def sub(f0=90, f1=32, dur=1.2, t60=1.0):
    return X.sub_drop(f0, f1, .08, dur, t60)

def slam(r=None, size=1.0, f1=110):
    """huge iron slam: sub boom + cast-iron body + steel ring + click"""
    r = r or R('slam', size, f1)
    a = sub(95, 34, 1.6, 1.2) * 1.0
    b = X.hit_body(X.plate_modes(f1, 30, r=r), 'cast_iron', 1.6, r, contact=.6)
    c = X.hit_body(X.plate_modes(f1 * 3.1, 20, r=r), 'steel', 1.6, r, contact=.2) * .35
    n = min(len(a), len(b), len(c))
    k = tick(r, 2500, .03) * .8
    out = a[:n] * .9 + b[:n] * .8 + c[:n]
    out[:len(k)] += k
    return np.tanh(out * 1.3 * size)

def snap(r=None):
    r = r or R('snap')
    x = X.hit_body(X.plate_modes(1400, 18, r=r), 'steel_damped', .35, r, contact=.08)
    x = np.array(x, float); t_ = tick(r, 3000, .02); m = min(len(x), len(t_)); x[:m] += t_[:m] * .8
    return x

def servo(dur=.3, r=None):
    r = r or R('servo'); n = S(dur); t = T(n)
    f = 260 + 340 * t / dur
    return (D.saw(f, n) * .3 + D.bp(nz(n, r), 800, 3000) * .3) * D.lp(np.abs(np.sin(2 * np.pi * 28 * t)), 60) * np.sin(np.pi * t / dur)

def glass_burst(dur=.5, n_hits=40, r=None, spread=.35):
    r = r or R('glass', dur, n_hits); n = S(dur); x = np.zeros(n)
    for k in range(n_hits):
        at = int(S(spread) * (r.random() ** 2))
        h = X.hit_body(X.plate_modes(r.uniform(2500, 7000), 8, r=r), 'glass_shard', .3, r, contact=.05)
        m = min(len(h), n - at); x[at:at + m] += h[:m] * r.uniform(.2, 1) * (1 - at / n)
    return x / (np.max(np.abs(x)) + 1e-9)

def crowd_noise(dur, r=None):
    r = r or R('crowdbed', dur); n = S(dur)
    x = D.noise_band(n, 300, 3500, r) * (1 + .5 * D.smooth_noise(n, 6, r))
    return x * .3

def place(group, stem, sig, at, db=0.0, pan=0.0, sends=None, width=1.0):
    M.add(group, stem, np.asarray(sig, float), int(at), db, pan, sends, width)

def anchor(sig, peak_from=0, look=.05):
    """index of the transient peak (for exact hit placement)"""
    a = np.abs(sig if sig.ndim == 1 else sig.mean(1))
    m = min(len(a), peak_from + S(look))
    return peak_from + int(np.argmax(a[peak_from:m]))

def hit(group, stem, sig, at, db=0.0, pan=0.0, sends=None):
    """place so that the transient peak lands exactly at `at`"""
    place(group, stem, sig, at - anchor(sig), db, pan, sends)

# ============================================================================ voices
VOX = os.path.join(HERE, 'cache', 'vox'); os.makedirs(VOX, exist_ok=True)
def speak(text, voice='en-us+m3', speed=130, pitch=40, amp=150):
    key = hashlib.md5(('%s|%s|%d|%d' % (text, voice, speed, pitch)).encode()).hexdigest()[:12]
    path = os.path.join(VOX, key + '.wav')
    if not os.path.exists(path):
        tmp = path + '.tmp.wav'
        subprocess.run(['espeak-ng', '-v', voice, '-s', str(speed), '-p', str(pitch), '-a', str(amp), '-w', tmp, text], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        x, sr = sf.read(tmp); os.remove(tmp)
        if x.ndim > 1: x = x.mean(1)
        x = resample_poly(x, SR, sr) if sr != SR else x
        a = np.abs(x); th = .02 * a.max(); idx = np.where(a > th)[0]
        x = x[max(0, idx[0] - S(.01)): idx[-1] + S(.04)]
        sf.write(path, x.astype(np.float32), SR)
    x, _ = sf.read(path)
    return x

def pa_horn(x, r=None, slap=True):
    """the factory tannoy: narrow band, honk resonance, saturation, slap-back"""
    y = D.bp(x, 420, 3200, 2)
    y = D.formants(y, [(1150, 260, 6), (2300, 400, 0)], dry=.6)
    y = D.sat(y * 3, 14)
    if slap:
        d = S(.085); y2 = np.zeros(len(y) + d); y2[:len(y)] += y; y2[d:] += y * .35; y = y2
    return y / (np.max(np.abs(y)) + 1e-9)

def pa_happy(x):
    y = D.hp(x, 150); y = D.formants(y, [(2500, 1500, 3)], dry=1.0)
    return D.sat(y / (np.max(np.abs(y)) + 1e-9) * 1.5, 4)

def crowd_say(text, n_voices=14, spread=.06, r=None, lang='en'):
    r = r or R('crowd', text)
    vs = ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'f1', 'f2', 'f3', 'f4', 'f5', 'croak', 'klatt']
    parts = []
    for k in range(n_voices):
        v = ('en-us+' if lang == 'en' else 'hi+') + vs[k % len(vs)]
        x = speak(text, v, int(r.uniform(130, 175)), int(r.uniform(25, 85)))
        parts.append((x, int(r.uniform(0, spread) * SR), r.uniform(-.8, .8)))
    n = max(len(x) + o for x, o, _ in parts)
    out = np.zeros((n, 2))
    for x, o, p in parts:
        out[o:o + len(x)] += D.pan(x / (np.max(np.abs(x)) + 1e-9), p)
    return out / np.sqrt(n_voices)

def say(text, at_peak, group='vox', stem='pa', db=-4, chain='horn', voice='en-us+m3', speed=120, pitch=35, pan=0.0, sends=None, align='start'):
    x = speak(text, voice, speed, pitch)
    y = pa_horn(x) if chain == 'horn' else pa_happy(x) if chain == 'happy' else x
    at = at_peak if align == 'start' else at_peak - len(y)
    place(group, stem, y, at, db, pan, sends)
    return len(y)

# ============================================================================ the theme
MINOR = [(0, 'D4', 1), (1, 'E4', .5), (1.5, 'F4', .5), (2, 'A4', 1), (3, 'A4', .5), (3.5, 'Bb4', .5),
         (4, 'A4', .5), (4.5, 'F4', .5), (5, 'E4', 1), (6, 'F4', .5), (6.5, 'A4', .5), (7, 'D5', 1)]
def major(ph):
    return [(b, n.replace('F4', 'F#4').replace('F5', 'F#5').replace('Bb4', 'B4').replace('Bb3', 'B3'), d) for b, n, d in ph]
CALL = major(MINOR)
ANSWER = [(0, 'A4', .5), (.5, 'B4', .5), (1, 'A4', .5), (1.5, 'F#4', .5), (2, 'E4', 1), (3, 'D4', .5), (3.5, 'E4', .5),
          (4, 'F#4', 1.5), (5.5, 'E4', .5), (6, 'D4', 1.5), (7.5, 'A3', .5)]
def tr(ph, semis):
    out = []
    for b, n, d in ph:
        m = D.midi(n) + semis; out.append((b, m, d))
    return out
def nm(m):
    return D.note_name(m) if not isinstance(m, str) else m

CH_MIN = [['D3', 'F3', 'A3'], ['Bb2', 'D3', 'F3'], ['G2', 'Bb2', 'D3'], ['A2', 'C#3', 'E3']]
BASS_MIN = ['D2', 'Bb1', 'G1', 'A1']
CH_MAJ = [['D3', 'F#3', 'A3', 'E4'], ['G2', 'B2', 'D3', 'F#3'], ['B2', 'D3', 'F#3'], ['A2', 'D3', 'E3']]
CH_MAJ2 = [['D3', 'F#3', 'A3'], ['G2', 'B2', 'D3'], ['B2', 'D3', 'F#3'], ['A2', 'C#3', 'E3']]
BASS_MAJ = ['D2', 'G1', 'B1', 'A1']

def phrase(group, stem, ph, at, inst, db=0, pan=0.0, sends=None, semis=0, beat_len=1.0, stop=None, detune=0.0, r=None):
    for b, n, d in ph:
        s = at + int(b * beat_len * BEAT)
        if stop is not None and s >= stop: continue
        m = (D.midi(n) if isinstance(n, str) else n) + semis
        name = D.note_name(m)
        if inst == 'mb': x = music_box(name, 1.8, detune=detune * (R('dt', b, at).random() - .5))
        elif inst == 'pluck': x = pluck(name, 1.4)
        elif inst == 'bell': x = bell(name, 2.0)
        elif inst == 'lead': x = lead(name, d * beat_len * BEAT / SR * .95)
        elif inst == 'flute': x = lead(name, d * beat_len * BEAT / SR * .9, breath=.25, bright=.1)
        elif inst == 'strings': x = strings([name], d * beat_len * BEAT / SR, att=.2)
        else: raise ValueError(inst)
        if stop is not None and s + len(x) > stop:
            x = x[:max(1, stop - s)] * np.linspace(1, 0, max(1, stop - s)) ** .5
        place(group, stem, x, s, db, pan, sends)

# ============================================================================ music
def groove_then(b0, b1, level=0.0, hats=True, kick_every=1):
    """the machine as rhythm section: press stomps (kick), clanks on 2 and 4, ratchet hats"""
    for bt in range(int(b0 * 4), int(b1 * 4)):
        at = bt * BEAT
        if bt % kick_every == 0:
            hit('music', 'drums', kick(r=R('k', bt % 3)), at, level - 3, 0, {'hall': -16})
        if bt % 4 in (1, 3):
            hit('music', 'drums', clank(380 + 40 * (bt % 3), R('cl', bt % 4)), at, level - 8, .15 * (1 if bt % 8 < 4 else -1), {'hall': -10})
        if hats:
            for k in range(2):
                hit('music', 'drums', tick(R('h', bt % 5, k)), at + k * BEAT // 2 + (BEAT // 4 if k else 0), level - 20 + 4 * (k == 1), .35)

def harmony_then(b0, b1, level=0.0, strings_on=False):
    for b in range(int(b0), int(np.ceil(b1))):
        at = b * BAR; c = CH_MIN[b % 4]
        place('music', 'keys', pad(c, BAR / SR), at, level - 12, 0, {'hall': -10}, .7)
        place('music', 'bass', bass(BASS_MIN[b % 4], BAR / SR * .95), at, level - 8)
        if strings_on:
            place('music', 'strings', strings([n.replace('3', '4') for n in c], BAR / SR, att=.6), at, level - 13, 0, {'warehouse': -6})

def groove_now(b0, b1, level=0.0, full=True):
    """dhol groove: dha on 1, ge ghosts, stick on 2 and 4, claps on 2 and 4, shaker 16ths"""
    for bt in range(int(b0 * 4), int(b1 * 4)):
        at = bt * BEAT; q = BEAT // 4
        if bt % 4 == 0: hit('music', 'drums', dhol('dha', R('d', bt % 3)), at, level - 3, 0, {'stage': -14})
        if bt % 4 == 2: hit('music', 'drums', dhol('ge', R('g', bt % 3)), at, level - 6, -.1, {'stage': -14})
        hit('music', 'drums', dhol('ge', R('g2', bt % 5)), at + 3 * q, level - 12, .1)
        if bt % 2 == 1:
            hit('music', 'drums', stick(R('s', bt % 4)), at, level - 6, .2, {'stage': -12})
            hit('music', 'drums', clap(R('c', bt % 3)), at, level - 5, -.15, {'plate': -12})
        if full:
            hit('music', 'drums', kick(120, 50, .4, .3, R('kn')), at, level - 6)
            for k in range(4):
                hit('music', 'drums', tick(R('sh', bt % 7, k), 6000, .05), at + k * q, level - 22 + 5 * (k % 2), -.4)

def harmony_now(b0, b1, level=0.0, strings_on=True, plucks=True, chords=CH_MAJ):
    for b in range(int(b0), int(np.ceil(b1))):
        at = b * BAR; c = chords[b % 4]
        place('music', 'bass', bass(BASS_MAJ[b % 4], BEAT / SR * .9), at, level - 7)
        place('music', 'bass', bass(BASS_MAJ[b % 4], BEAT / SR * .45), at + int(1.5 * BEAT), level - 9)
        place('music', 'bass', bass(BASS_MAJ[b % 4].replace('1', '2'), BEAT / SR * .45), at + int(2.5 * BEAT), level - 9)
        place('music', 'bass', bass(BASS_MAJ[b % 4], BEAT / SR * .9), at + 3 * BEAT, level - 8)
        if strings_on:
            place('music', 'strings', strings([n.replace('2', '3').replace('3', '4') for n in c[:3]], BAR / SR, att=.25), at, level - 14, 0, {'plate': -8})
        if plucks:
            for k in range(8):
                nt = [c[0], c[1], c[2], c[1]][k % 4]; nt = nt.replace('2', '4').replace('3', '4')
                place('music', 'plucks', pluck(nt, .9), at + k * BEAT // 2, level - 17 + 3 * (k % 2 == 0), .4 * (1 if k % 2 else -1), {'plate': -10})

def theme_now(b0, n_bars, level=0.0, inst='lead'):
    at = int(b0 * BAR)
    for i in range(0, n_bars, 4):
        phrase('music', 'lead', CALL, at + i * BAR, inst, level - 6, -.05, {'plate': -9})
        if i + 2 < n_bars:
            phrase('music', 'lead', ANSWER, at + (i + 2) * BAR, inst, level - 6, -.05, {'plate': -9})

def build_music():
    # ---- THEN: bars 0..12 (frames 0..576)
    # s01: drone from the smoke, the machine fades up, the children's music box
    place('music', 'drone', pad(['D2', 'A2', 'D3'], 4.2, cut=500, att=1.0), 0, -10, 0, {'hall': -6})
    groove_then(.5, 2, -10, hats=False, kick_every=2)
    phrase('music', 'toys', MINOR, BAR // 2, 'mb', -6, .2, {'hall': -14})
    harmony_then(0, 2, -6)
    # s02: four toy layers playing the theme; each claw steals one
    s02 = g('s02'); claws = [g('s02', 'claw_%d' % i) for i in range(1, 5)]
    groove_then(2, 4, -3)
    harmony_then(2, 4, -4)
    for k, (inst, semis, pan_) in enumerate((('pluck', 0, -.4), ('flute', 12, .3), ('bell', 12, .5), ('mb', 0, -.2))):
        phrase('music', 'toys', MINOR, s02, inst, -9, pan_, {'hall': -14}, semis=semis, stop=claws[k])
    phrase('music', 'toys', [(0, 'A4', .5), (.5, 'F4', .5), (1, 'E4', .5), (1.5, 'D4', 1.5)], g('s02', 'hero_hides_rocket'), 'flute', -8, .1, {'hall': -10})
    # s03: tune fragments, then silence for the slam
    phrase('music', 'toys', [(0, 'F4', .5), (.75, 'E4', .5), (1.5, 'D4', 1)], g('s03'), 'mb', -10, 0, {'hall': -8}, detune=30)
    # s04 call and response: the machine groove at full tilt
    groove_then(5, 7, 0)
    harmony_then(5, 7, -2)
    for b in range(5, 7):
        place('music', 'brass', brass(['D2', 'A2'], 1.4, fall=2), b * BAR, -9, 0, {'hall': -10})
    place('music', 'brass', brass(['D2', 'A2', 'D3'], 2.4, peak=1200, fall=5), g('s04', 'slam_engineer_2'), -4, 0, {'hall': -8})
    # s05, s06: sparse, the drone and a tolling clank
    for sid in ('s05', 's06'):
        place('music', 'drone', pad(['D2', 'A2'], 2.0, cut=450), g(sid), -12, 0, {'hall': -6})
    harmony_then(7, 9, -10)
    groove_then(7, 9, -12, hats=False, kick_every=4)
    # s07: neon hum, then the cluster on the head-snap
    place('music', 'strings', strings(['C#4', 'D4', 'Eb4', 'A4'], 2.6, att=.05, cut=3500), g('s07', 'heads_snap'), -10, 0, {'hall': -6})
    place('music', 'keys', pad(['D3', 'Eb3', 'A3'], 2.4, cut=1800, att=.02), g('s07', 'heads_snap'), -12, 0, {'hall': -8})
    # s08: the despair peak: slow minor theme in low strings, endless warehouse
    s08 = g('s08')
    phrase('music', 'strings', MINOR, s08, 'strings', -4, 0, {'warehouse': -3}, semis=-12, beat_len=.75)
    harmony_then(10.5, 12, -4, strings_on=True)
    # ---- BREAK: bars 12..18
    s09 = g('s09')
    phrase('music', 'toys', MINOR, s09, 'mb', -7, 0, {'room': -8}, detune=35, stop=g('s09', 'eyes_shut'))
    for k in range(0, 72, 6):
        place('music', 'drums', tick(R('clock', k % 2), 3000, .03), s09 + fr(k), -20, .5 if k % 12 else -.5)
    for k in range(6):          # heartbeat, faster
        at = s09 + fr(k * 12 - 2 * k)
        hb = sub(60, 45, .25, .2)
        place('music', 'drums', hb, at, -8); place('music', 'drums', hb * .7, at + S(.18), -10)
    place('music', 'toys', music_box('D6', 3.0), g('s09', 'lifts_rocket'), -3, 0, {'room': -6, 'lush': -12})
    place('music', 'drone', pad(['D2', 'A2'], 3.0, cut=300), s09, -14)
    # s10: the riser
    s10 = g('s10')
    place('music', 'fx', shepard(48 * SPF / SR, True), s10, -10, 0, {'hall': -10})
    place('music', 'strings', strings(['D4', 'A4', 'D5'], 48 * SPF / SR, att=1.5, cut=4000), s10, -12, 0, {'hall': -10})
    for k in range(0, 24):
        t = 1 - (k / 24) ** .7
        place('music', 'drums', tick(R('rat', k % 3), 4000, .02), s10 + int(fr(24) * (1 - t)), -14)
    # s11: dhol roll fill into the drop (shatter -> 768)
    sh = g('s11', 'shatter'); end = g('s12')
    k = 0; at = sh
    while at < end - S(.03):
        hit('music', 'drums', dhol('dha' if k % 4 == 0 else 'ge', R('roll', k % 3)), at, -8 + 6 * (at - sh) / (end - sh), (k % 2) * .3 - .15)
        at += int(BEAT / 2 * (1 - .65 * (at - sh) / (end - sh))); k += 1
    # ---- NOW: s12 the drop, bars 16..18
    groove_now(16, 18, 0); harmony_now(16, 18, 0); theme_now(16, 2, 0)
    for b in (16, 17):
        place('music', 'brass', brass(['D3', 'F#3', 'A3'], .45), b * BAR, -7, 0, {'stage': -12})
        place('music', 'brass', brass(['D3', 'F#3', 'A3'], .45), b * BAR + int(1.5 * BEAT), -9, 0, {'stage': -12})
    place('music', 'choir', choir(['D4', 'F#4', 'A4', 'D5'], 1.8), g('s12', 'sun_full'), -8, 0, {'plate': -6})
    r = R('pops')
    for k in range(260):                # the travelling cascade of wooden pops as dolls come alive
        u = (k / 260) ** .8
        at = g('s12') + int(u * 84 * SPF) + int(r.uniform(-1, 1) * SPF)
        nt = ['D5', 'E5', 'F#5', 'A5', 'B5', 'D6'][r.integers(6)]
        w = X.hit_body(X.bar_modes(D.hz(nt), 4), 'wood_bright', .18, r, contact=.05)
        place('music', 'pops', w, at, -20 + 6 * (1 - u), (r.random() * 2 - 1) * (.2 + .8 * u))
    # s13 drum break: claps and the split-flap chatter
    s13 = g('s13')
    for k in range(4): hit('music', 'drums', clap(R('c13', k)), s13 + k * BEAT // 2 * (1 if k < 2 else 1), -4)
    # s14 groove back
    groove_now(18.5, 20, 0); harmony_now(18.5, 20, -1); theme_now(18.5, 1, -2, 'lead')
    phrase('music', 'lead', [(0, 'D5', .25), (.25, 'E5', .25), (.5, 'F#5', .25), (.75, 'A5', .25), (1, 'B5', .25), (1.25, 'D6', 1)], g('s14', 'liftoff'), 'flute', -6, .3, {'plate': -8})
    # s15 hug: half-time, warm strings and flute, lush
    s15 = g('s15'); hug = g('s15', 'hug')
    groove_now(20, 20.75, -4, full=False)
    place('music', 'strings', strings(['D4', 'F#4', 'A4', 'E5'], 3.2, att=.6, cut=3200), hug, -4, 0, {'lush': -3})
    place('music', 'bass', bass('D2', 3.0), hug, -8, 0, {'lush': -10})
    phrase('music', 'lead', [(0, 'A5', 1), (1, 'F#5', .5), (1.5, 'E5', .5), (2, 'D5', 2)], hug, 'flute', -4, 0, {'lush': -4})
    # s16 callback then WAAH
    s16 = g('s16'); waah = g('s16', 'waah_jump')
    place('music', 'strings', strings(['C#4', 'D4', 'Eb4'], 1.2, att=.05), s16 + fr(12), -12, 0, {'hall': -8})
    groove_now(waah / BAR, 23, 0); harmony_now(waah / BAR, 23, 0, chords=CH_MAJ2); theme_now(22, 1, -2)
    # s17 pops: groove
    groove_now(23, 25, -1); harmony_now(23, 25, -2)
    # s18 tutti
    groove_now(25, 29, 0); harmony_now(25, 29, 0); theme_now(25, 4, 0)
    for b in range(25, 29):
        place('music', 'brass', brass(['D3', 'F#3', 'A3', 'D4'], .9, peak=2400), b * BAR, -8, 0, {'stage': -10})
        phrase('music', 'bells', [(0, 'D6', .5), (.5, 'A5', .5), (1, 'F#5', 1)], b * BAR + 2 * BEAT, 'bell', -18, .4, {'plate': -8})
    # the s01 drone fades up under the end so the loop joins
    place('music', 'drone', pad(['D2', 'A2', 'D3'], 2.0, cut=500, att=1.2), g('s18', 'powder_burst') + S(.6), -10, 0, {'hall': -6})

# ============================================================================ sound effects
def build_sfx():
    hs = {'hall': -8}
    # s01
    horn = (saws(D.hz('D2'), S(1.9), 3, 4) + saws(D.hz('Eb2'), S(1.9), 3, 4)) * A(1.5, .12, .2, .85, .4, n=S(1.9))
    horn = D.sat(D.formants(horn, [(310, 90, 3), (620, 140, 0), (1250, 220, -6)], .3), 6)
    place('sfx', 'machines', horn, g('s01', 'horn') - S(.1), -4, .3, {'hall': -4})
    place('sfx', 'air', noise_swell(1.4, 300, 1200, peak_at=.6), g('s01', 'smoke_clears') - S(.8), -18, 0, {'hall': -10})
    for k in range(8):
        hit('sfx', 'machines', tick(R('wind', k), 2500, .03), g('s01', 'gate_thud') - fr(14) + fr(k * 1.7), -16 + k, 0)
    hit('sfx', 'impacts', slam(R('gate')), g('s01', 'gate_thud'), 0, 0, {'hall': -4})
    # s02 claws
    for i in range(1, 5):
        e = g('s02', 'claw_%d' % i)
        place('sfx', 'machines', servo(.28, R('servo', i)), e - S(.28), -10, (i - 2.5) * .25)
        hit('sfx', 'impacts', snap(R('snap', i)), e, -3, (i - 2.5) * .25, hs)
    place('sfx', 'air', whoosh(.25), g('s02', 'hero_hides_rocket') - S(.12), -14, .4)
    # s03 tumble and slam
    r = R('tumble')
    for k in range(9):
        at = g('s03') + fr(4 + k * 3.4) + S(.25)
        kind = ['wood', 'tin', 'string', 'wood_bright'][k % 4]
        x = X.hit_body(X.plate_modes(r.uniform(300, 900), 12, r=r), kind if kind != 'string' else 'wood', .4, r) if kind != 'string' else pluck(['D3', 'A3', 'F3'][k % 3], .8)
        hit('sfx', 'impacts', x, at, -10, r.uniform(-.5, .5), hs)
    sq = D.sine(np.linspace(1800, 2600, S(.12)) * (1 + .05 * np.sin(np.arange(S(.12)) / 80))) * np.hanning(S(.12))
    place('sfx', 'impacts', sq, g('s03') + fr(14), -18, .3)
    hit('sfx', 'impacts', slam(R('lid'), 1.0, 150), g('s03', 'lid_slam'), -1, 0, {'hall': -3})
    hit('sfx', 'impacts', X.hit_body(X.bar_modes(520, 5), 'rubber', .3, R('bonk'), contact=.3), g('s03', 'lid_slam') + S(.02), -8, .3)
    # s04 KA-CHUNK and the PA
    for ev, word in (('slam_doctor_1', 'Doctor.'), ('slam_engineer_1', 'Engineer.'), ('slam_doctor_2', 'Doctor.'), ('slam_engineer_2', 'Engineer.')):
        e = g('s04', ev)
        say(word, e - BEAT - S(.02), db=-1, sends={'hall': -10})
        place('sfx', 'machines', D.hp(noise_swell(.35, 600, 3000, peak_at=.95), 400), e - S(.33), -12, 0)
        ka = slam(R('ka', ev), 1.1, 120) * .9
        hit('sfx', 'impacts', ka, e, 0, 0, {'hall': -5})
        hit('sfx', 'impacts', X.hit_body(X.bar_modes(180, 6), 'wood_dead', .3, R('thock', ev), contact=.4), e + S(.01), -6)
        place('sfx', 'air', D.hp(noise_swell(.7, 3000, 1200, peak_at=.05), 800), e + S(.03), -14, -.3)
    # s05
    say('Girls...', g('s05') + S(.02), db=-3, sends={'hall': -10})
    say('kitchen.', g('s05') + fr(6), db=-3, sends={'hall': -10})
    hit('sfx', 'impacts', snap(R('snap5')), g('s05', 'snatch'), -3, 0, hs)
    hit('sfx', 'impacts', X.hit_body(X.bar_modes(330, 6), 'wood', .4, R('pin'), contact=.4), g('s05', 'rolling_pin'), -4, 0, hs)
    sl = g('s05', 'shutter_slam'); rr = R('shut')
    place('sfx', 'machines', D.bp(X.crackle(S(.32), rr, 140, 800, 4000), 600, 5000) * 3, sl - S(.3), -6, 0)
    hit('sfx', 'impacts', slam(R('shutter'), .9, 200), sl, -2, 0, {'hall': -5})
    # s06
    say("Boys don't cry.", g('s06') - S(.15), db=-4, sends={'hall': -12})
    place('sfx', 'glass', bell('A7', .8) * .5, g('s06', 'tear_falls') - S(.01), -20, -.2, {'room': -6})
    hit('sfx', 'glass', glass_burst(.35, 20, R('tear'), .08), g('s06', 'tear_shatters'), -10, -.1, {'room': -8})
    hit('sfx', 'impacts', slam(R('clamp'), .8, 260), g('s06', 'mask_clamp'), -3, 0, {'room': -8})
    for b in ('bolt_1', 'bolt_2'):
        e = g('s06', b); rb = R(b)
        for k in range(14):
            hit('sfx', 'machines', clank(1800 + 50 * k, R('wr', k % 3), .08, 'steel_damped'), e - S(.25) + int(k * S(.25) / 14), -18 + k * .6, .2 if b == 'bolt_1' else -.2)
        hit('sfx', 'impacts', snap(rb), e, -6, .2 if b == 'bolt_1' else -.2)
    # s07 neon, whispers, crack, glint, iris
    s07 = g('s07'); on = g('s07', 'sign_flicker_on')
    n7 = 72 * SPF
    buzz = (D.saw(100, n7) * .2 + D.sine(50, n7) * .4) * D.lp(np.ones(n7), 10)
    gate_ = np.zeros(n7); gate_[on - s07:] = 1
    for k, v in enumerate([1, 0, 1, .2, 0, 1, 1, .4, 1]):
        a = on - s07 + fr(k); gate_[a:a + SPF] = v
    place('sfx', 'machines', D.bp(buzz * gate_, 60, 3000), s07, -20, .4)
    place('sfx', 'machines', X.crackle(fr(10), R('nc'), 80, 2000, 8000) * 2, on, -16, .4)
    wh = []
    for k in range(10):
        x = speak('लोग क्या कहेंगे', 'hi+' + ['m1', 'm3', 'f2', 'f4', 'm6', 'f1', 'm4', 'f3', 'm7', 'f5'][k], 120 + 8 * k, 30 + 6 * k)
        x = D.hp(x, 900) * (np.abs(D.bp(nz(len(x), R('w', k)), 300, 4000)) * .6 + .4)
        place('vox', 'whispers', x, s07 + fr(4) + fr(k * 2.0), -16 + k * .8, (k % 5 - 2) * .4, {'hall': -6})
    snapk = g('s07', 'heads_snap')
    crack = X.hit_body(X.bar_modes(700, 10), 'wood_bright', .5, R('crack'), contact=.05)
    crack = crack + D.hp(nz(len(crack), R('whip')), 2000) * np.exp(-T(len(crack)) / .01)
    hit('sfx', 'impacts', crack, snapk, 0, 0, {'hall': -4})
    place('sfx', 'glass', bell('E7', 1.2) * .6 + bell('B7', 1.2) * .4, g('s07', 'glasses_flash'), -14, 0, {'hall': -6})
    ir_ = g('s07', 'spotlight_shrinks')
    place('sfx', 'machines', D.saw(np.linspace(900, 250, S(.9)), S(.9)) * D.lp(np.abs(np.sin(np.arange(S(.9)) / 300)), 40) * np.hanning(S(.9)) * .3, ir_, -16, -.3)
    # s08 lamp hits
    for i in range(1, 6):
        e = g('s08', 'lamps_%d' % i)
        hit('sfx', 'impacts', clank(260 - 20 * i, R('relay', i), .4, 'cast_iron'), e, -6, 0, {'warehouse': -4 + i})
        place('sfx', 'impacts', sub(80 - 6 * i, 30, 1.6, 1.4), e, -2 - i * .3, 0, {'warehouse': -6})
        place('sfx', 'machines', D.sine(100, S(1.2)) * A(1.0, .05, .1, .6, .2, n=S(1.2)) * .3, e, -18, (i % 2 - .5))
        place('music', 'brass', brass(['D2', 'A2'], .9, peak=900, fall=1), e, -10 - i * .5, 0, {'warehouse': -2})
    # s09: hydraulics creep
    place('sfx', 'machines', D.lp(D.noise_band(72 * SPF, 40, 400, R('hyd')), 300) * np.linspace(.2, 1, 72 * SPF), g('s09'), -18, 0, {'hall': -10})
    # s10 slap, breaker, sparks, power-down
    hit('sfx', 'impacts', X.hit_body(X.plate_modes(220, 12, r=R('hand')), 'cast_iron', .3, R('hand'), contact=.5), g('s10', 'grabs_lever'), -6, .2)
    e = g('s10', 'lever_slams')
    hit('sfx', 'impacts', slam(R('breaker'), 1.2, 90), e, 0, 0, {'hall': -4})
    place('sfx', 'impacts', X.crackle(S(.6), R('arc'), 600, 2500, 12000) * 3, e, -8, .3, {'hall': -10})
    pd = S(1.6); place('sfx', 'machines', D.saw(np.linspace(110, 30, pd) , pd) * np.linspace(1, 0, pd) ** 2 * .4, e + S(.05), -10, 0, {'hall': -8})
    # s11 screech, halt, silence, cracks, reverse swell, shatter
    s11 = g('s11'); halt = g('s11', 'halt')
    sc_n = halt - s11 + S(.05)
    screech = D.sine(2900 + 300 * np.sin(np.arange(sc_n) / 700) - 600 * np.linspace(0, 1, sc_n), sc_n) * .4 + D.bp(nz(sc_n, R('scr')), 2000, 6000) * .5
    place('sfx', 'machines', screech * np.linspace(1, .6, sc_n), s11, -8, 0, {'hall': -6})
    hit('sfx', 'impacts', slam(R('halt'), .9, 140), halt, -2, 0, {'hall': -6})
    place('sfx', 'air', D.bp(D.pink(fr(36), R('breath')), 300, 2000) * .25, g('s11', 'silence_from'), -26)
    for i, ev in enumerate(('crack_1', 'crack_2', 'crack_3')):
        cr = X.hit_body(X.plate_modes(1100 + 400 * i, 16, r=R(ev)), 'glass', .6, R(ev), contact=.03) + D.hp(nz(S(.6), R(ev, 'n')), 3000) * np.exp(-T(S(.6)) / .006)
        hit('sfx', 'impacts', cr, g('s11', ev), -2 + 3 * i, (i - 1) * .4, {'hall': -14})
    bellp = D.sine(D.hz('D7'), g('s11', 'shatter') - g('s11', 'crack_1')) * np.linspace(0, 1, g('s11', 'shatter') - g('s11', 'crack_1')) ** 2 * .3
    place('sfx', 'glass', bellp, g('s11', 'crack_1'), -12, 0, {'lush': -8})
    shat = g('s11', 'shatter')
    rev = noise_swell(1.1, 200, 6000, peak_at=1.0)
    place('sfx', 'air', rev, shat - len(rev), -8, 0, {'hall': -8})
    hit('sfx', 'impacts', slam(R('shat'), 1.3, 170), shat, 0, 0, {'plate': -4})
    hit('sfx', 'glass', glass_burst(1.2, 120, R('shatter'), .5), shat, -2, 0, {'plate': -4})
    # s12 walls
    for ev in ('wall_1_falls', 'wall_2_falls'):
        e = g('s12', ev)
        place('sfx', 'air', whoosh(.7, R(ev), 120, 900), e - S(.6), -10)
        place('sfx', 'impacts', sub(70, 28, 1.8, 1.5), e, -1, 0, {'plate': -8})
        hit('sfx', 'impacts', X.hit_body(X.plate_modes(90, 20, r=R(ev)), 'sheet', 1.4, R(ev), contact=.8), e, -6, 0, {'plate': -6})
    # s13 split-flap chatter -> bell + clack
    s13 = g('s13'); land = g('s13', 'flaps_land')
    k = 0; at = s13
    while at < land:
        hit('sfx', 'machines', clank(2200 + 300 * (k % 3), R('flap', k % 4), .06, 'tin'), at, -12, (k % 4 - 1.5) * .3)
        at += int(SPF * max(.7, 2.2 - k * .12)); k += 1
    place('sfx', 'glass', bell('D6', 1.6), land, -8, 0, {'plate': -8})
    hit('sfx', 'impacts', clank(900, R('flapland'), .2, 'tin'), land, -6)
    # s14
    hit('sfx', 'impacts', clank(600, R('signflip'), .3, 'sheet'), g('s14', 'sign_change'), -8, .3)
    ig = g('s14', 'ignition')
    place('sfx', 'air', whoosh(.5, R('ig'), 200, 3000), ig - S(.1), -8, -.3)
    place('sfx', 'air', X.crackle(S(1.0), R('fire'), 200, 1500, 8000) * 2, ig, -12, -.3)
    lo = g('s14', 'liftoff')
    place('sfx', 'air', D.lp(D.noise_band(S(1.6), 60, 6000, R('lift')), 4000) * A(1.2, .05, .3, .7, .4, n=S(1.6)), lo - S(.05), -2, 0, {'plate': -8})
    place('sfx', 'impacts', sub(60, 35, 1.2, 1.0), lo, -6)
    df = g('s14', 'dosa_flip')
    place('sfx', 'air', whoosh(.3, R('dosa'), 800, 5000), df - S(.1), -12, .3)
    place('sfx', 'air', X.crackle(S(.8), R('sizzle'), 900, 3000, 10000) * 1.5, df + fr(9), -16, .3)
    # s15
    hit('sfx', 'impacts', clank(700, R('maskfloor'), .9, 'steel'), g('s15', 'mask_hits_floor'), -4, .2, {'room': -6})
    for k in range(5):
        hit('sfx', 'impacts', clank(900 + 120 * k, R('dont', k), .3, 'sheet'), g('s15', 'dont_falls') + fr(k * 1.6), -9, -.3 + .1 * k)
    tp = g('s15', 'too_pops')
    pop = D.sine(np.linspace(300, 900, S(.06)), S(.06)) * np.hanning(S(.06))
    place('sfx', 'impacts', pop, tp - S(.03), -6, .3)
    place('sfx', 'glass', bell('A6', 1.2), tp + S(.02), -12, .3, {'plate': -8})
    # s16 heads snap callback, WAAH
    whs = g('s16')
    for k in range(5):
        x = speak('लोग क्या कहेंगे', 'hi+' + ['m1', 'f2', 'm6', 'f4', 'm3'][k], 130 + 8 * k, 30 + 8 * k)
        place('vox', 'whispers', D.hp(x, 900), whs + fr(2) + fr(k * 2), -18, (k % 5 - 2) * .4, {'hall': -6})
    hit('sfx', 'impacts', crack, g('s16', 'heads_snap'), -2, 0, {'hall': -4})
    wj = g('s16', 'waah_jump')
    w = crowd_say('Waah!', 18, .05)
    place('vox', 'crowd', w, wj - S(.04), 0, 0, {'stage': -6})
    place('vox', 'crowd', crowd_noise(2.8), wj, -4, 0, {'stage': -8})
    for s in (-1, 1):
        place('sfx', 'impacts', sub(90, 40, .6, .4) + D.hp(nz(S(.6), R('cannon', s)), 500) * np.exp(-T(S(.6)) / .05), wj, -4, s * .6)
        place('sfx', 'air', D.hp(X.crackle(S(2.0), R('paper', s), 300, 3000, 12000), 2000), wj + S(.1), -18, s * .5)
    # s17 pops and careers
    careers = ['Rockstar!', 'Cricketer!', 'Painter!', 'Film maker!', 'Coder!', 'Doctor!', 'Dancer!']
    for i in range(1, 9):
        e = g('s17', 'pop_%d' % i)
        pp = D.sine(np.linspace(180, 700, S(.08)), S(.08)) * np.hanning(S(.08)) + X.hit_body(X.bar_modes(600, 4), 'wood_bright', .15, R('pp', i))[:S(.08)] * .5
        place('sfx', 'impacts', pp, e - S(.02), -4, 0)
        if i <= 7:
            say(careers[i - 1], e + S(.03), db=-2, chain='happy', voice=['en-us+m3', 'en-us+f3'][i % 2], speed=150, pitch=55, sends={'stage': -8})
        lick_at = e + BEAT // 2
        if i == 1: place('music', 'brass', D.sat(saws(D.hz('D3'), S(.35), 3, 20) + saws(D.hz('A3'), S(.35), 3, 20), 20) * A(.25, .005, .05, .8, .1, n=S(.35)), lick_at, -10, -.3)
        if i == 2:
            hit('sfx', 'impacts', X.hit_body(X.bar_modes(900, 6), 'wood_bright', .3, R('batcrack')), e + S(.1), -4)
            place('vox', 'crowd', crowd_noise(.8) * np.hanning(S(.8))[:, None] if False else crowd_noise(.8) * np.hanning(S(.8)), lick_at, -8)
        if i == 3:
            place('sfx', 'air', whoosh(.25, R('brush'), 1000, 6000), lick_at, -12, .3)
            phrase('music', 'bells', [(0, 'A6', .25), (.25, 'D7', .25), (.5, 'F#7', .5)], lick_at, 'bell', -18, .4)
        if i == 4: hit('sfx', 'impacts', X.hit_body(X.bar_modes(1300, 5), 'wood_bright', .2, R('clap')), lick_at, -5)
        if i == 5:
            for k, nt in enumerate(['D5', 'F#5', 'A5', 'D6']):
                place('music', 'plucks', D.pulse(D.hz(nt), S(.06), .25) * np.hanning(S(.06)) * .4, lick_at + k * S(.06), -12, .2)
        if i == 6:
            for k in range(2): place('music', 'drums', sub(70, 55, .15, .1), lick_at + k * S(.15), -8)
            place('music', 'bells', D.sine(D.hz('A5'), S(.12)) * np.hanning(S(.12)), lick_at + S(.32), -14)
        if i == 7:
            place('sfx', 'impacts', D.hp(X.crackle(S(.35), R('ghun'), 300, 4000, 12000), 3000) * 2, lick_at, -10, .3)
            hit('music', 'drums', dhol('ge', R('tabla')), lick_at + S(.12), -8)
        if i == 8:
            place('vox', 'crowd', crowd_say('Anything!', 16, .05), e + S(.02), -1, 0, {'stage': -6})
            for k in range(6):
                hit('music', 'drums', dhol('dha' if k % 2 == 0 else 'ge', R('fill', k)), e + BEAT + k * BEAT // 6, -4 + k)
    # s18
    s18 = g('s18')
    place('music', 'brass', brass(['D3', 'F#3', 'A3', 'D4'], 1.2, peak=2600), s18, -2, 0, {'stage': -8})
    lf = g('s18', 'line_falls')
    for k in range(4):
        hit('sfx', 'impacts', clank(500 - 40 * k, R('L', k), 1.2, 'steel'), lf + fr(k * 2.5 + 22), -6, .4 + .1 * k, {'plate': -6})
    place('sfx', 'air', noise_swell(1.5, 3000, 9000, peak_at=.1), lf + fr(22), -18, 0, {'plate': -6})
    c81 = g('s18', 'class81_on')
    for k in range(8):
        hit('sfx', 'machines', tick(R('relay', k), 1500, .04), c81 + fr(k * 1.2), -10, -.6 + .15 * k)
    place('sfx', 'glass', (bell('D6', 1.4) + bell('F#6', 1.4) + bell('A6', 1.4)) / 3, c81 + fr(10), -8, 0, {'plate': -8})
    say('Class eighty-one!', c81 + fr(12), db=-1, chain='happy', voice='en-us+m3', speed=140, pitch=50, sends={'stage': -8})
    bd = g('s18', 'built_different_flips')
    k = 0; at = bd - fr(10)
    while at < bd:
        hit('sfx', 'machines', clank(2400, R('bdf', k % 4), .05, 'tin'), at, -12, 0); at += int(SPF * .9); k += 1
    hit('sfx', 'impacts', slam(R('bdhit'), .7, 200), bd, -4, 0, {'stage': -8})
    place('vox', 'crowd', crowd_say('Built different!', 18, .04), bd + S(.02), 0, 0, {'stage': -6})
    pb = g('s18', 'powder_burst')
    for s in (-1, 1):
        place('sfx', 'impacts', sub(80, 35, 1.0, .7) + D.hp(nz(S(1.0), R('holi', s)), 300) * np.exp(-T(S(1.0)) / .08), pb, -3, s * .5, {'plate': -6})
    place('sfx', 'air', noise_swell(1.4, 400, 6000, peak_at=.6), pb, -10, 0, {'plate': -6})

# ============================================================================ mix + master
def cracks_mask():
    """let the three cracks, the bell and the reverse swell through the s11 silence"""
    m = np.zeros(N)
    for ev in ('crack_1', 'crack_2', 'crack_3'):
        a = g('s11', ev); m[a - S(.01): a + S(.5)] = 1
    return D.lp(m, 30)

def ramp_curve(points):
    return D.curve([(int(a), b) for a, b in points], N, 'cos')

def master():
    build_music(); build_sfx()
    os.makedirs(os.path.join(HERE, 'stems'), exist_ok=True)
    stems = {}
    for gname in M.groups():
        for st in M.stems(gname):
            stems[(gname, st)] = M.render(gname, st)
    music = sum(v for (gg, s), v in stems.items() if gg == 'music')
    sfx = sum(v for (gg, s), v in stems.items() if gg == 'sfx')
    vox = sum(v for (gg, s), v in stems.items() if gg == 'vox')
    # duck the music under words; the s11 silence is silent (music AND effects), the drop is pushed
    pa_on = [(g('s04', e) - BEAT, -4) for e in ('slam_doctor_1', 'slam_engineer_1', 'slam_doctor_2', 'slam_engineer_2')]
    pa_on += [(g('s05'), -4), (g('s06'), -4), (g('s16', 'waah_jump'), -3), (g('s18', 'class81_on') + fr(12), -4), (g('s18', 'built_different_flips'), -4)]
    pa_on += [(g('s17', 'pop_%d' % i), -3) for i in range(1, 9)]
    duck = D.duck_curve(pa_on, N, .01, .35, .25)
    sil0, sil1 = g('s11', 'silence_from'), g('s11', 'shatter')
    quiet = ramp_curve([(0, 1), (sil0 - S(.12), 1), (sil0 + S(.12), .05), (sil1 - S(1.2), .08), (sil1 - S(.05), 1), (N - 1, 1)])
    drop = ramp_curve([(0, 1), (g('s12') - S(.05), 1), (g('s12'), 1.5), (g('s12') + 2 * BAR, 1.3), (g('s13'), 1), (N - 1, 1)])
    music = music * (duck * quiet * drop)[:, None]
    sfx = sfx * np.maximum(quiet, cracks_mask())[:, None]
    # closing low-pass over the powder burst; it reopens over the first bar of the loop (out of the smoke), filtered
    # with a warm-up taken from the end of the loop so the join is continuous
    pb = g('s18', 'powder_burst')
    close = np.ones(N)
    close[pb + S(.8):] = np.linspace(1, 0, N - pb - S(.8)) ** 1.5
    close[:S(1.6)] = np.minimum(close[:S(1.6)], np.linspace(0, 1, S(1.6)) ** 1.2)
    fc = 350 + 15000 * close
    W = S(1.0)
    ext = np.concatenate([music[-W:], music]); fce = np.concatenate([fc[-W:], fc])
    music = D.tv_filt(ext, 'lp', fce, .7)[W:]
    mix = music * D.db(-1) + sfx * D.db(-2) + vox * D.db(0)
    import scipy.signal as ss
    mix = D.loop_filt(mix, ss.butter(2, 30, 'high', fs=SR, output='sos'))
    mix = D.compress(mix, -22, 2.5, .01, .2, 6, 3, loop=True)
    def lim(x, c):
        ext = np.concatenate([x[-W:], x]); return X.limit(ext, c, 1.5, 60)[W:]
    for it in range(8):
        L = D.lufs(mix, loop=True)
        mix = lim(mix * D.db(-16.0 - L), -1.9)
    tp = D.true_peak_db(mix)
    if tp > -1.0: mix = mix * D.db(-1.05 - tp)
    sf.write(os.path.join(HERE, 'built_different_master.wav'), mix.astype(np.float32), SR, subtype='PCM_24')
    for name, v in (('music', music), ('sfx', sfx), ('vox', vox)):
        sf.write(os.path.join(HERE, 'stems', name + '.wav'), v.astype(np.float32), SR, subtype='FLOAT')
    qa(mix)

def qa(mix):
    L = D.lufs(mix, loop=True); tp = D.true_peak_db(mix)
    a = np.abs(mix).mean(1)
    seam = float(np.abs(mix[0] - mix[-1]).mean()); typical = float(np.median(np.abs(np.diff(mix, axis=0)).mean(1)))
    def st_lufs(a0, a1):
        return D.lufs_ungated(mix[a0:a1])
    sil = st_lufs(g('s11', 'silence_from'), g('s11', 'crack_1')); drop = st_lufs(g('s12'), g('s12') + 2 * BAR)
    lines = ['# BUILT DIFFERENT soundtrack: measured QA', '',
             '| Measure | Value | Target |', '|---|---|---|',
             '| Length | %d samples | 2,784,000 |' % len(mix),
             '| Integrated loudness | %.2f LUFS | -16 +/- 0.5 |' % L,
             '| True peak (4x) | %.2f dBTP | <= -1.0 |' % tp,
             '| Loop join |step| | %.5f (median step %.5f) | no click |' % (seam, typical),
             '| s11 silence vs s12 drop | %.1f LU vs %.1f LU (contrast %.1f LU) | >= 10 LU |' % (sil, drop, drop - sil),
             '| Crest factor (whole) | %.1f dB | |' % D.crest_db(mix),
             '', 'Event alignment: every hit is placed with its transient peak on the event frame (`hit()` in score.py).',
             'Voices: espeak-ng stand-ins processed as the factory PA. Re-record with the Windows voices for the final mix.',
             '', 'Per-shot loudness (ungated, LU) and sample peak:', '', '| Shot | Loudness | Peak |', '|---|---|---|']
    for s in TL['shots']:
        a0 = s['start'] * SPF; a1 = a0 + s['len'] * SPF
        lines.append('| %s %s | %.1f | %.1f dBFS |' % (s['id'], s['name'], D.lufs_ungated(mix[a0:a1]), 20 * np.log10(np.abs(mix[a0:a1]).max() + 1e-9)))
    bands = D.band_levels(mix)
    lines += ['', 'Band levels (dB, edges 20/60/120/250/500/1k/2k/4k/8k/16k Hz): ' + ', '.join('%.1f' % b for b in bands),
              'Stereo correlation: %.2f' % D.correlation(mix), '', '![spectrogram](qa/master_spectrogram.png)']
    os.makedirs(os.path.join(HERE, 'qa'), exist_ok=True)
    D.spectrogram_png(os.path.join(HERE, 'qa', 'master_spectrogram.png'), mix.mean(1), 0.0, 58.0)
    open(os.path.join(HERE, 'QA.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))

if __name__ == '__main__':
    master()
