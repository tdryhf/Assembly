# -*- coding: utf-8 -*-
"""
sfxlib.py  -  DSP toolbox for the BUILT DIFFERENT sound design (sfx.py).

Everything here is plain numpy / scipy.  Nothing is sampled from the outside world: materials are
modal / physical models, air is shaped turbulence, rooms are synthesised impulse responses and
voices are transformed recordings of the offline Windows voices.

Conventions
-----------
* 48 kHz.  Mono signals are (n,), stereo signals are (n, 2), float64 while processing.
* A `Shot` is a stereo one-shot with an *anchor*: the sample index that must sit on the event frame.
  Pre-roll (whooshes, latches, pickups) lives before the anchor, tails live after it.
* Everything is deterministic: every random generator is seeded from a string key.
"""
import functools
import hashlib
import inspect
import os
import zlib

import numpy as np
import soundfile as sf
from scipy import ndimage, signal
from scipy.signal import butter, lfilter, oaconvolve, resample_poly, sosfilt, sosfiltfilt

SR = 48000
FR = 2000                # samples per film frame (24 fps)
BEAT = 24000             # 120 BPM
BAR = 96000
TOTAL = 2784000          # 58.000 s
NFRAMES = 1392
LIB_VERSION = "1.0"

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
SHOTDIR = os.path.join(CACHE, "oneshots")
VOXDIR = os.path.join(CACHE, "vox")


# ----------------------------------------------------------------------------------------------
#  small helpers
# ----------------------------------------------------------------------------------------------
def R(*key):
    """Deterministic random generator from any key."""
    return np.random.default_rng(zlib.crc32(repr(key).encode("utf-8")))


def S(sec):
    """seconds -> samples"""
    return int(round(sec * SR))


def lin(db):
    return 10.0 ** (np.asarray(db, float) / 20.0)


def dB(x):
    return 20.0 * np.log10(np.maximum(np.abs(x), 1e-12))


def mtof(m):
    return 440.0 * 2.0 ** ((np.asarray(m, float) - 69.0) / 12.0)


_NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6,
         "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def note(name):
    """'D4' -> Hz"""
    i = 2 if len(name) > 2 and name[1] in "#b" else 1
    return float(mtof(_NOTE[name[:i]] + 12 * (int(name[i:]) + 1)))


def tt(n):
    return np.arange(n) / SR


def st(x):
    """make stereo"""
    x = np.asarray(x, float)
    return x if x.ndim == 2 else np.stack([x, x], 1)


def mono(x):
    return x if x.ndim == 1 else x.mean(1)


def fit(x, n):
    """pad / truncate to n samples"""
    if len(x) >= n:
        return x[:n]
    pad = [(0, n - len(x))] + [(0, 0)] * (x.ndim - 1)
    return np.pad(x, pad)


def nrm(x, peak=1.0):
    m = np.max(np.abs(x)) if len(x) else 0
    return x * (peak / m) if m > 0 else x


def nrms(x, target=0.1):
    m = np.sqrt(np.mean(np.square(x)))
    return x * (target / m) if m > 0 else x


def pan(x, p):
    """constant-power pan, p in -1..1 (scalar or per-sample array).  Mono in, stereo out."""
    x = mono(np.asarray(x, float))
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1) * np.sqrt(2)


def width(x, w):
    """mid/side width, 0 = mono, 1 = unchanged"""
    x = st(x)
    m = x.mean(1)
    s = (x[:, 0] - x[:, 1]) * 0.5 * w
    return np.stack([m + s, m - s], 1)


def fade(x, fin=0.0, fout=0.0):
    x = np.array(x, float)
    ni, no = min(S(fin), len(x)), min(S(fout), len(x))
    if ni > 0:
        r = 0.5 - 0.5 * np.cos(np.pi * np.arange(ni) / ni)
        x[:ni] *= r if x.ndim == 1 else r[:, None]
    if no > 0:
        r = 0.5 + 0.5 * np.cos(np.pi * np.arange(1, no + 1) / no)
        x[-no:] *= r if x.ndim == 1 else r[:, None]
    return x


def env(n, pts, shape="lin"):
    """Breakpoint envelope.  pts = [(sec, value), ...].
    shape: 'lin' linear, 'db' values given in dB, 'cos' smooth, 'exp' linear-in-log (values > 0)"""
    t = tt(n)
    xs = np.array([p[0] for p in pts], float)
    ys = np.array([p[1] for p in pts], float)
    if shape == "db":
        return 10 ** (np.interp(t, xs, ys) / 20)
    if shape == "exp":
        return np.exp(np.interp(t, xs, np.log(np.maximum(ys, 1e-9))))
    if shape == "cos":
        out = np.full(n, ys[-1])
        out[t <= xs[0]] = ys[0]
        for i in range(len(xs) - 1):
            m = (t >= xs[i]) & (t < xs[i + 1])
            u = (t[m] - xs[i]) / max(xs[i + 1] - xs[i], 1e-9)
            out[m] = ys[i] + (ys[i + 1] - ys[i]) * (0.5 - 0.5 * np.cos(np.pi * u))
        return out
    return np.interp(t, xs, ys)


def decay(n, t60, attack=0.0):
    """exponential decay (time to -60 dB) with optional raised-cosine attack"""
    e = np.exp(-6.9078 * tt(n) / t60)
    na = S(attack)
    if na > 1:
        na = min(na, n)
        e[:na] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(na) / na)
    return e


# ----------------------------------------------------------------------------------------------
#  filters
# ----------------------------------------------------------------------------------------------
def _sos(kind, f, order):
    ny = SR / 2
    if kind == "bandpass":
        f = [max(f[0], 5) / ny, min(f[1], ny * 0.985) / ny]
    else:
        f = float(np.clip(f, 5, ny * 0.985)) / ny
    return butter(order, f, kind, output="sos")


def lp(x, f, order=4):
    return sosfilt(_sos("lowpass", f, order), x, axis=0)


def hp(x, f, order=4):
    return sosfilt(_sos("highpass", f, order), x, axis=0)


def bp(x, f1, f2, order=2):
    return sosfilt(_sos("bandpass", (f1, f2), order), x, axis=0)


def zlp(x, f, order=2):
    return sosfiltfilt(_sos("lowpass", f, order), x, axis=0)


def zhp(x, f, order=2):
    return sosfiltfilt(_sos("highpass", f, order), x, axis=0)


def zbp(x, f1, f2, order=2):
    return sosfiltfilt(_sos("bandpass", (f1, f2), order), x, axis=0)


def _rbj(kind, f, q=0.7071, g=0.0, sr=SR):
    A = 10 ** (g / 40)
    w = 2 * np.pi * min(f, sr * 0.49) / sr
    c, s = np.cos(w), np.sin(w)
    al = s / (2 * q)
    if kind == "peak":
        b = [1 + al * A, -2 * c, 1 - al * A]
        a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == "res":            # constant-peak band-pass
        b = [al, 0, -al]
        a = [1 + al, -2 * c, 1 - al]
    elif kind == "notch":
        b = [1, -2 * c, 1]
        a = [1 + al, -2 * c, 1 - al]
    elif kind in ("ls", "hs"):
        sg = 1 if kind == "ls" else -1
        r = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - sg * (A - 1) * c + r), sg * 2 * A * ((A - 1) - sg * (A + 1) * c),
             A * ((A + 1) - sg * (A - 1) * c - r)]
        a = [(A + 1) + sg * (A - 1) * c + r, -sg * 2 * ((A - 1) + sg * (A + 1) * c),
             (A + 1) + sg * (A - 1) * c - r]
    elif kind == "lp":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
        a = [1 + al, -2 * c, 1 - al]
    elif kind == "hp":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
        a = [1 + al, -2 * c, 1 - al]
    else:
        raise ValueError(kind)
    b, a = np.array(b) / a[0], np.array(a) / a[0]
    return np.concatenate([b, a])[None, :]


def peq(x, f, gain, q=1.0):
    return sosfilt(_rbj("peak", f, q, gain), x, axis=0)


def shelf_lo(x, f, gain, q=0.7071):
    return sosfilt(_rbj("ls", f, q, gain), x, axis=0)


def shelf_hi(x, f, gain, q=0.7071):
    return sosfilt(_rbj("hs", f, q, gain), x, axis=0)


def reson(x, f, q):
    return sosfilt(_rbj("res", f, q), x, axis=0)


def sweep_filter(x, kind, fc, q=0.8, block=48, order2=1):
    """Time-varying biquad.  fc = array (len n) of cutoffs in Hz, q scalar or array.
    Coefficients update every `block` samples with the filter state carried over."""
    x = np.asarray(x, float)
    n = len(x)
    out = np.empty_like(x)
    q_arr = np.broadcast_to(np.asarray(q, float), (n,))
    shp = (order2, 2) if x.ndim == 1 else (order2, 2, x.shape[1])
    zi = np.zeros(shp)
    for i in range(0, n, block):
        j = min(i + block, n)
        k = (i + j) // 2
        so = np.repeat(_rbj(kind, float(np.clip(fc[k], 20, SR * 0.47)), float(q_arr[k])), order2, 0)
        out[i:j], zi = sosfilt(so, x[i:j], axis=0, zi=zi)
    return out


def stft_gain(x, gain, nfft=1024, hop=256):
    """Filter x with a time-varying magnitude.  gain(f_hz[1,K], t_sec[T,1]) -> [T,K]"""
    x = np.asarray(x, float)
    if x.ndim == 2:
        return np.stack([stft_gain(x[:, c], gain, nfft, hop) for c in range(x.shape[1])], 1)
    w = np.sin(np.pi * (np.arange(nfft) + 0.5) / nfft)
    pad = np.concatenate([np.zeros(nfft), x, np.zeros(nfft * 2)])
    nf = 1 + (len(pad) - nfft) // hop
    idx = np.arange(nfft)[None, :] + hop * np.arange(nf)[:, None]
    F = np.fft.rfft(pad[idx] * w, axis=1)
    f = np.fft.rfftfreq(nfft, 1 / SR)[None, :]
    t = ((np.arange(nf) * hop + nfft / 2 - nfft) / SR)[:, None]
    F *= gain(f, t)
    y = np.fft.irfft(F, nfft, axis=1) * w
    out = np.zeros(len(pad))
    norm = nfft / hop / 2
    for k in range(nfft // hop):              # vectorised overlap-add, one phase at a time
        sel = y[k::nfft // hop]
        st0 = k * hop
        flat = sel.reshape(-1)
        out[st0:st0 + len(flat)] += flat[: len(out) - st0]
    return out[nfft:nfft + len(x)] / norm


# ----------------------------------------------------------------------------------------------
#  noise and modulators
# ----------------------------------------------------------------------------------------------
def white(n, r):
    return r.standard_normal(n)


def colored(n, r, slope=-3.0, lo=20.0, hi=20000.0):
    """noise with a spectral slope in dB/octave (-3 = pink, -6 = brown, +3 = blue)"""
    m = int(2 ** np.ceil(np.log2(max(n, 16))))
    f = np.fft.rfftfreq(m, 1 / SR)
    g = (np.maximum(f, lo) / 1000.0) ** (slope / 6.0206)
    g[(f < lo * 0.5) | (f > hi * 1.1)] = 0
    X = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * g
    x = np.fft.irfft(X, m)[:n]
    return x / (np.std(x) + 1e-12)


def wander(n, r, rate, depth=1.0):
    """smooth band-limited random modulator, unit std * depth"""
    k = max(int(np.ceil(n / SR * rate * 2)) + 6, 8)
    pts = r.standard_normal(k)
    x = np.linspace(2, k - 4, n)
    i = x.astype(int)
    u = x - i
    p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
    y = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2
               + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return y * depth


def turbulence(n, r, lo, hi, gust=6.0, depth=0.35, slope=-3.0):
    """band of air with natural gusting (multi-rate amplitude modulation)"""
    x = colored(n, r, slope)
    x = bp(x, lo, hi, 2)
    m = 1 + depth * (0.6 * wander(n, r, gust) + 0.4 * wander(n, r, gust * 5))
    return x * np.maximum(m, 0.05) / (np.std(x) + 1e-12)


def poisson_times(r, dur, rate):
    """event times (s) with rate(t) events per second (callable or number)"""
    if not callable(rate):
        c = float(rate)
        rate = lambda t: np.full_like(t, c)
    g = np.linspace(0, dur, 2000)
    rg = np.maximum(rate(g), 0)
    cum = np.concatenate([[0], np.cumsum((rg[1:] + rg[:-1]) / 2 * np.diff(g))])
    n = r.poisson(cum[-1])
    return np.sort(np.interp(r.random(n) * cum[-1], cum, g))


def crackle(n, r, rate, lo=1500, hi=9000, amp_sigma=0.8, tau=0.0006):
    """sparse random clicks (fire, sizzle, dust, sparks) with log-normal amplitudes"""
    t = poisson_times(r, n / SR, rate)
    x = np.zeros(n)
    i = np.minimum((t * SR).astype(int), n - 1)
    np.add.at(x, i, np.exp(amp_sigma * r.standard_normal(len(i))) * r.choice([-1, 1], len(i)))
    k = S(tau * 6)
    ker = np.exp(-np.arange(k) / (tau * SR)) * r.standard_normal(k)
    x = oaconvolve(x, ker)[:n]
    return bp(x, lo, hi, 2)


# ----------------------------------------------------------------------------------------------
#  modal synthesis
# ----------------------------------------------------------------------------------------------
# t60 laws: anchor points (Hz, seconds), log-log interpolated
MATERIAL = {
    "cast_iron": [(40, 1.1), (150, 0.85), (500, 0.55), (1500, 0.32), (4000, 0.16), (10000, 0.07)],
    "steel":     [(40, 3.2), (150, 2.8), (500, 2.0), (1500, 1.25), (4000, 0.65), (10000, 0.28)],
    "steel_damped": [(40, 0.7), (150, 0.5), (500, 0.34), (1500, 0.2), (4000, 0.11), (10000, 0.05)],
    "sheet":     [(40, 1.5), (150, 1.2), (500, 0.9), (1500, 0.62), (4000, 0.4), (10000, 0.2)],
    "tin":       [(150, 0.28), (500, 0.24), (1500, 0.17), (4000, 0.1), (10000, 0.05)],
    "brass":     [(150, 4.5), (500, 3.6), (1500, 2.4), (4000, 1.3), (10000, 0.5)],
    "wood":      [(80, 0.20), (250, 0.13), (700, 0.085), (1500, 0.055), (4000, 0.028), (10000, 0.012)],
    "wood_bright": [(150, 0.22), (500, 0.15), (1200, 0.10), (3000, 0.055), (8000, 0.022)],
    "wood_dead": [(60, 0.11), (250, 0.07), (700, 0.045), (1500, 0.03), (4000, 0.015), (10000, 0.008)],
    "glass":     [(500, 0.9), (2000, 0.62), (5000, 0.36), (9000, 0.2), (15000, 0.1)],
    "glass_shard": [(500, 0.16), (2000, 0.12), (5000, 0.075), (9000, 0.045), (15000, 0.025)],
    "concrete":  [(40, 0.16), (200, 0.09), (800, 0.05), (3000, 0.02), (10000, 0.008)],
    "rubber":    [(60, 0.12), (250, 0.07), (800, 0.035), (3000, 0.015), (10000, 0.006)],
    "string":    [(80, 3.0), (300, 2.0), (1000, 1.1), (4000, 0.4), (10000, 0.12)],
}


def t60_of(freqs, material, scale=1.0):
    pts = MATERIAL[material] if isinstance(material, str) else material
    xs = np.log([p[0] for p in pts])
    ys = np.log([p[1] for p in pts])
    return np.exp(np.interp(np.log(np.maximum(freqs, 1.0)), xs, ys)) * scale


def bar_modes(f1, n):
    """free-free bar / rod / pipe bending modes"""
    k = np.array([4.73004, 7.8532, 10.9956, 14.1372, 17.2788, 20.4204, 23.5619, 26.7035, 29.845,
                  32.987, 36.128, 39.27, 42.41, 45.55, 48.69, 51.84])[:n]
    return f1 * (k / k[0]) ** 2


def clamped_modes(f1, n):
    """clamped-free tine (music-box comb, ruler, spring steel)"""
    k = np.array([1.87510, 4.69409, 7.85476, 10.9955, 14.1372, 17.2788, 20.42, 23.56])[:n]
    return f1 * (k / k[0]) ** 2


def plate_modes(f1, n, aspect=1.37, r=None, jitter=0.02):
    """rectangular plate bending modes, lowest mode = f1"""
    m = np.arange(1, 60)
    M, N = np.meshgrid(m, m)
    f = (M ** 2 + (N * aspect) ** 2).ravel().astype(float)
    f = np.sort(f)[:n]
    f = f / f[0] * f1
    if r is not None:
        f = f * (1 + jitter * r.standard_normal(len(f)))
        f[0] = f1
    return f


def hum_modes(f1, n, lo_hi, r):
    """random modes with constant density per Hz between lo..hi (big shells / structures)"""
    lo, hi = lo_hi
    f = lo + (hi - lo) * (np.arange(n) + r.random(n)) / n
    f = np.sort(f)
    if f1:
        f[0] = f1
    return f


def modal(freqs, t60s, amps, dur, r=None, phases=None, glide=0.0, glide_tau=0.03,
          beat=0.0, floor_db=-85.0):
    """Sum of exponentially decaying sines.
    glide : fractional pitch rise at t=0 that relaxes with glide_tau (hard-hit tension modulation)
    beat  : fractional detune of a second copy of every mode (imperfect symmetry -> slow beating)"""
    n = S(dur)
    out = np.zeros(n)
    freqs = np.atleast_1d(np.asarray(freqs, float))
    t60s = np.broadcast_to(t60s, freqs.shape)
    amps = np.broadcast_to(amps, freqs.shape)
    if phases is None:
        phases = np.zeros(len(freqs)) if r is None else r.uniform(-0.6, 0.6, len(freqs))
    t = tt(n)
    amax = np.max(np.abs(amps)) + 1e-12
    if glide:
        warp = t + glide * glide_tau * (1 - np.exp(-t / glide_tau))
    for f, d, a, p in zip(freqs, t60s, amps, phases):
        if f >= SR * 0.46 or f <= 5:
            continue
        lv = 20 * np.log10(abs(a) / amax + 1e-12)
        if lv < floor_db:
            continue
        m = min(n, int(d * SR * (lv - floor_db) / 60.0) + 64)
        tm = warp[:m] if glide else t[:m]
        e = a * np.exp(-6.9078 / d * t[:m])
        y = np.sin(2 * np.pi * f * tm + p)
        if beat:
            df = f * beat * (1 if r is None else (0.5 + r.random()))
            y = 0.6 * y + 0.4 * np.sin(2 * np.pi * (f + df) * tm + p)
        out[:m] += e * y
    k = min(64, n)
    out[-k:] *= np.linspace(1, 0, k)
    return out


def pulse(ms, kind="hann"):
    """contact-force pulse (how hard / soft the hit is).  Returned with unit sum."""
    k = max(int(ms * 1e-3 * SR), 1)
    if k < 3:
        return np.ones(1)
    if kind == "hann":
        p = 0.5 - 0.5 * np.cos(2 * np.pi * (np.arange(k) + 0.5) / k)
    else:                                                    # fast rise, slower release
        u = (np.arange(k) + 0.5) / k
        p = u ** 0.35 * (1 - u) ** 1.6
    return p / p.sum()


def hit_body(freqs, material, dur, r, contact=0.4, tilt=-3.0, t60_scale=1.0, amp_jit=0.5,
             ref=500.0, **kw):
    """strike a body: modes + material damping law + contact-time low-pass.
    tilt = spectral slope of the mode amplitudes in dB/oct relative to `ref`"""
    f = np.asarray(freqs, float)
    a = (f / ref) ** (tilt / 6.0206) * np.exp(amp_jit * r.standard_normal(len(f)))
    a = a * r.choice([-1, 1], len(f))
    x = modal(f, t60_of(f, material, t60_scale), a, dur, r, **kw)
    if contact > 0.05:
        x = oaconvolve(x, pulse(contact))[: len(x)]
    return nrm(x)


def ring_with(exc, ir, n=None):
    """excite a modal impulse response with an arbitrary force signal"""
    y = oaconvolve(exc, ir) if ir.ndim == 1 else np.stack(
        [oaconvolve(exc, ir[:, c]) for c in range(ir.shape[1])], 1)
    return y if n is None else fit(y, n)


def bounce_times(first_gap, restitution, n, jitter, r):
    """impact times of something bouncing to rest"""
    t, g, out = 0.0, first_gap, [0.0]
    for _ in range(n - 1):
        t += g * (1 + jitter * r.standard_normal())
        out.append(t)
        g *= restitution
    return np.array(out)


def ks_pluck(f, dur, r, bright=0.5, t60=2.0, pick=0.13, stiff=0.0):
    """Karplus-Strong string with fractional tuning, damping filter and pick position"""
    n = S(dur)
    period = SR / f
    N = int(period - 0.5)
    frac = period - 0.5 - N
    g = 10 ** (-3 * period / SR / t60)
    ex = r.uniform(-1, 1, N + 2)
    ex = lfilter([1 - 0.6 * (1 - bright), ], [1, -0.6 * (1 - bright)], ex)
    k = max(int(pick * N), 1)
    ex = ex - np.roll(ex, k) * 0.9
    x = np.zeros(n)
    x[: min(len(ex), n)] = ex[:n]
    # y[t] = x[t] + g * (avg of y[t-N], y[t-N-1]) with linear-interp fractional delay
    s = 0.5
    a = np.zeros(N + 3)
    a[0] = 1
    a[N] -= g * (1 - s) * (1 - frac)
    a[N + 1] -= g * ((1 - s) * frac + s * (1 - frac))
    a[N + 2] -= g * s * frac
    y = lfilter([1.0], a, x)
    return nrm(y)


# ----------------------------------------------------------------------------------------------
#  oscillators
# ----------------------------------------------------------------------------------------------
def phase_of(f, n=None):
    """running phase (cycles) of an instantaneous-frequency array"""
    f = np.asarray(f, float)
    if f.ndim == 0:
        return f * np.arange(n) / SR
    return np.cumsum(f) / SR


def sine(f, n=None, ph=0.0):
    return np.sin(2 * np.pi * (phase_of(f, n) + ph))


def saw(f, n=None, ph=0.0, nh=None):
    """band-limited saw by additive synthesis (f scalar or array)"""
    p = phase_of(f, n) + ph
    fmax = float(np.max(f))
    nh = nh or int(min(SR * 0.45 / fmax, 160))
    out = np.zeros(len(p))
    for k in range(1, nh + 1):
        out += np.sin(2 * np.pi * k * p) / k
    return out * (2 / np.pi)


def harmonics(f, n, amps, ph=None):
    """additive tone: amps[k] is a scalar or per-sample array for harmonic k+1"""
    p = phase_of(f, n)
    out = np.zeros(len(p))
    fmax = float(np.max(f))
    for k, a in enumerate(amps, 1):
        if k * fmax > SR * 0.46:
            break
        out += a * np.sin(2 * np.pi * (k * p + (0 if ph is None else ph[k - 1])))
    return out


def sub_drop(f0, f1, tau, dur, t60, attack=0.0015, harm=(1.0, 0.35, 0.12), drive=1.5):
    """sub boom: pitch falls f0 -> f1, with harmonics so it survives small speakers.
    Starts at a sine peak (cosine phase) so the energy arrives immediately."""
    n = S(dur)
    t = tt(n)
    f = f1 + (f0 - f1) * np.exp(-t / tau)
    p = np.cumsum(f) / SR
    x = sum(a * np.cos(2 * np.pi * (k + 1) * p) for k, a in enumerate(harm))
    x = np.tanh(x * drive) / np.tanh(drive)
    return x * decay(n, t60, attack)


# ----------------------------------------------------------------------------------------------
#  dynamics and colour
# ----------------------------------------------------------------------------------------------
def sat(x, drive_db=6.0, bias=0.0, os=4, kind="tanh"):
    """oversampled saturation, unity gain for small signals, DC removed"""
    g = lin(drive_db)
    up = resample_poly(x, os, 1, axis=0) * g
    if kind == "tanh":
        y = np.tanh(up + bias) - np.tanh(bias)
    elif kind == "tube":
        y = np.where(up > 0, 1 - np.exp(-np.abs(up)), -(1 - np.exp(-np.abs(up) * 0.8)) / 0.8 * 0.9)
    else:
        y = np.clip(up, -1, 1)
    y = resample_poly(y, 1, os, axis=0)[: len(x)]
    if bias:
        y = y - np.mean(y, axis=0)
    return y / g


def punch(x, drive_db=6.0):
    """normalise then saturate: dense, loud, peak = 1"""
    return nrm(sat(nrm(x), drive_db) * lin(drive_db))


def envelope(x, ms=5.0):
    """smooth rms envelope (zero latency, symmetric)"""
    e = np.square(x) if x.ndim == 1 else np.max(np.square(x), 1)
    k = max(int(ms * 1e-3 * SR), 1)
    return np.sqrt(np.maximum(ndimage.uniform_filter1d(e, k, mode="constant"), 0))


def compress(x, thr_db=-18, ratio=4.0, att_ms=3.0, rel_ms=80.0, makeup=0.0, key=None):
    """look-ahead compressor (peak-hold + smoothing, no python loop)"""
    k = x if key is None else key
    e = np.abs(k) if k.ndim == 1 else np.max(np.abs(k), 1)
    w = max(S(att_ms / 1e3) * 2 + 1, 3)
    e = ndimage.maximum_filter1d(e, w)
    a = np.exp(-1 / (rel_ms * 1e-3 * SR))
    slow = lfilter([1 - a], [1, -a], e)
    e = np.maximum(e, slow)
    e = ndimage.uniform_filter1d(e, w)
    over = np.maximum(dB(e) - thr_db, 0)
    g = lin(-over * (1 - 1 / ratio) + makeup)
    return x * (g if x.ndim == 1 else g[:, None])


def limit(x, ceil_db=-1.0, look_ms=1.0, rel_ms=40.0):
    """transparent look-ahead peak limiter (gain never overshoots)"""
    c = lin(ceil_db)
    e = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), 1)
    if e.max() <= c:
        return x
    w = 2 * S(look_ms / 1e3) + 1
    need = np.minimum(1.0, c / np.maximum(e, 1e-9))
    g = ndimage.minimum_filter1d(need, w * 2)
    red = 1 - g                                                    # release smoothing
    a = np.exp(-1 / (rel_ms * 1e-3 * SR))
    tail = lfilter([1 - a], [1, -a], red) * 1.0
    g = np.minimum(g, 1 - tail * 0.6)
    g = ndimage.uniform_filter1d(g, w)
    g = np.minimum(g, need) if np.any(g > need + 1e-6) else g
    y = x * (g if x.ndim == 1 else g[:, None])
    m = np.max(np.abs(y))
    return y * min(1.0, c / m)


def transient(x, at, gain_db=3.0, tau_ms=6.0, pre_ms=1.0):
    """emphasise the attack at sample `at`"""
    n = len(x)
    g = np.zeros(n)
    k = np.arange(n - at)
    g[at:] = np.exp(-k / (tau_ms * 1e-3 * SR))
    p = S(pre_ms / 1e3)
    if p and at > p:
        g[at - p:at] = np.linspace(0, 1, p)
    g = lin(g * gain_db)
    return x * (g if x.ndim == 1 else g[:, None])


def decorrelate(x, r, ms=14.0, amount=1.0, lo=250.0):
    """mono -> wide stereo with random all-pass-ish FIRs above `lo` Hz (mono-compatible)"""
    x = mono(np.asarray(x, float))
    low = zlp(x, lo)
    high = x - low
    k = S(ms / 1e3)
    out = []
    for _ in range(2):
        h = r.standard_normal(k) * np.exp(-np.arange(k) / (k / 4))
        H = np.fft.rfft(h, k * 2)
        h = np.fft.irfft(H / (np.abs(H) + 1e-9), k * 2)[:k]
        h /= np.sqrt(np.sum(h ** 2))
        out.append(oaconvolve(high, h)[: len(x)])
    w = np.stack(out, 1)
    return np.stack([low, low], 1) + high[:, None] * (1 - amount) + w * amount


def flutter_am(n, r, rate, depth=0.5, jitter=0.15):
    """periodic-ish amplitude modulation, 0..1"""
    f = rate * (1 + jitter * wander(n, r, max(rate / 2, 1)))
    return 1 - depth * (0.5 + 0.5 * np.cos(2 * np.pi * np.cumsum(np.maximum(f, 0.1)) / SR))


# ----------------------------------------------------------------------------------------------
#  rooms
# ----------------------------------------------------------------------------------------------
def make_ir(key, dur, rt, pre=0.0, er=(), er_gain=1.0, build=0.01, tilt=0.0, hp_hz=40.0, lp_hz=18000.0,
            metal=(), late=(), xfeed=0.0):
    """Synthetic stereo room.
    rt    : [(Hz, rt60 s), ...]   frequency-dependent decay
    er    : [(ms, gain, pan), ...] discrete early reflections
    late  : [(ms, gain, pan), ...] distinct late echoes (far walls)
    metal : [(Hz, t60, gain), ...] ringing structure (girders, ducts)"""
    r = R("ir", key)
    n = S(dur)
    x = np.stack([r.standard_normal(n), r.standard_normal(n)], 1)
    xs = np.log([p[0] for p in rt])
    ys = np.log([p[1] for p in rt])

    def g(f, t):
        fr = np.maximum(f, 30.0)
        rr = np.exp(np.interp(np.log(fr), xs, ys))
        tl = (fr / 1000.0) ** (tilt / 6.0206)
        return tl * 10 ** (-3 * np.maximum(t, 0) / rr)

    x = stft_gain(x, g, 1024, 256)
    if build > 0:
        x *= (1 - np.exp(-tt(n) / build))[:, None]
    x = hp(lp(x, lp_hz, 2), hp_hz, 2)
    x /= np.sqrt(np.sum(x ** 2) / 2)
    for f, d, a in metal:
        for c in range(2):
            m = min(n, S(d * 1.5))
            x[:m, c] += a * np.sin(2 * np.pi * f * (1 + 0.002 * r.standard_normal()) * tt(m) + r.uniform(0, 6.28)) \
                * decay(m, d, 0.01) * 0.02
    if xfeed:
        x = np.stack([x[:, 0] + xfeed * x[:, 1], x[:, 1] + xfeed * x[:, 0]], 1) / (1 + xfeed)
    p = S(pre)
    out = np.zeros((n + p, 2))
    out[p:] = x

    def taps(lst, k_ms, gmul):
        for ms, ga, pa in lst:
            i = S(ms / 1e3)
            k = S(k_ms / 1e3)
            h = r.standard_normal(k) * np.exp(-np.arange(k) / (k / 5))
            h = lp(h, 9000 / (1 + ms / 60.0) + 900, 1)
            h /= np.sqrt(np.sum(h ** 2))
            if i + k < len(out):
                out[i:i + k] += pan(h, pa) * ga * gmul * 0.7071

    taps(er, 2.5, er_gain)
    taps(late, 60.0, 1.0)
    return out / np.sqrt(np.sum(out ** 2) / 2)          # unit energy: wet_db is relative to the dry signal


_IR = {}


def room(name):
    """named rooms, built once per process"""
    if name in _IR:
        return _IR[name]
    if name == "factory":           # big dark metal hall
        ir = make_ir(name, 3.4, [(60, 2.6), (250, 2.9), (800, 2.3), (2500, 1.4), (6000, 0.75), (14000, 0.35)],
                     pre=0.018, build=0.018, tilt=-2.2,
                     er=[(11, .5, -.5), (17, .46, .6), (29, .4, .1), (37, .36, -.8), (53, .3, .8), (71, .26, -.3),
                         (97, .2, .4), (131, .16, -.6)],
                     metal=[(183, 1.9, 1.0), (311, 1.6, .8), (467, 1.3, .7), (742, 1.0, .5), (1190, .8, .4)])
    elif name == "yard":            # outside the 1986 factory: slap echoes from brick, dark air
        ir = make_ir(name, 2.4, [(60, 1.2), (300, 1.4), (1000, 1.0), (4000, 0.5), (12000, 0.2)],
                     pre=0.05, build=0.06, tilt=-3.0, lp_hz=7000,
                     er=[(46, .30, -.7), (83, .26, .7)],
                     late=[(290, .42, -.5), (515, .26, .6), (860, .14, -.2)])
    elif name == "warehouse":       # s08 endless hall
        ir = make_ir(name, 5.8, [(50, 5.6), (200, 5.8), (700, 4.6), (2000, 2.8), (5000, 1.3), (12000, 0.5)],
                     pre=0.06, build=0.09, tilt=-2.6,
                     er=[(58, .22, -.9), (79, .2, .9), (121, .17, -.4), (163, .15, .5)],
                     late=[(390, .24, .8), (620, .2, -.8), (940, .15, .4), (1380, .1, -.4)],
                     metal=[(146.8, 4.2, .9), (220, 3.4, .5), (293.7, 2.6, .35)])
    elif name == "dead":            # s06 padded cell
        ir = make_ir(name, 0.28, [(60, 0.2), (300, 0.17), (1000, 0.13), (4000, 0.09), (12000, 0.05)],
                     pre=0.0, build=0.0, tilt=-1.5, er=[(2.3, .5, -.4), (3.7, .42, .5), (6.1, .3, -.2), (8.9, .2, .3)])
    elif name == "hall":            # s07 / s16 wooden auditorium
        ir = make_ir(name, 2.0, [(60, 1.5), (300, 1.5), (1000, 1.3), (3000, 0.95), (8000, 0.5), (14000, 0.3)],
                     pre=0.014, build=0.012, tilt=-1.2,
                     er=[(13, .5, .6), (19, .46, -.7), (27, .4, -.2), (41, .34, .5), (59, .24, -.5)])
    elif name == "crystal":         # tiny shimmer for the tear
        ir = make_ir(name, 2.2, [(500, 0.9), (2000, 1.5), (6000, 1.8), (12000, 1.3), (18000, 0.8)],
                     pre=0.012, build=0.02, tilt=1.0, hp_hz=900)
    elif name == "festival":        # warm outdoor + plate
        ir = make_ir(name, 1.7, [(80, 0.8), (300, 1.0), (1000, 1.15), (4000, 1.0), (10000, 0.65), (16000, 0.4)],
                     pre=0.022, build=0.012, tilt=-0.6, hp_hz=140,
                     er=[(23, .34, -.6), (34, .3, .7), (61, .2, -.3)], late=[(165, .16, .5), (240, .11, -.6)])
    elif name == "open":            # real outdoors: almost no tail, a couple of slaps
        ir = make_ir(name, 1.1, [(80, 0.5), (500, 0.6), (2000, 0.5), (8000, 0.28)],
                     pre=0.03, build=0.02, tilt=-1.5, hp_hz=100, er=[(38, .3, -.8), (57, .26, .8)],
                     late=[(155, .22, .4), (230, .14, -.5)])
    elif name == "room":            # small natural room for foley
        ir = make_ir(name, 0.6, [(80, 0.45), (500, 0.4), (2000, 0.33), (8000, 0.2)],
                     pre=0.004, build=0.004, tilt=-1.2, er=[(5, .5, -.5), (8.3, .45, .6), (14, .3, 0)])
    else:
        raise KeyError(name)
    _IR[name] = ir
    return ir


def convolve_st(x, ir):
    x = st(x)
    return np.stack([oaconvolve(x[:, c], ir[:, c]) for c in range(2)], 1)


def verb(x, name, wet_db=-12.0, dry_db=0.0, hp_hz=None, lp_hz=None, pre=0.0):
    """dry + room (output is longer than the input by the tail)"""
    x = st(x)
    ir = room(name)
    w = convolve_st(x, ir)
    if hp_hz:
        w = hp(w, hp_hz, 2)
    if lp_hz:
        w = lp(w, lp_hz, 2)
    p = S(pre)
    out = np.zeros((len(w) + p, 2))
    out[: len(x)] += x * lin(dry_db)
    out[p:p + len(w)] += w * lin(wet_db)
    return out


# ----------------------------------------------------------------------------------------------
#  Shot: stereo one-shot with an anchor
# ----------------------------------------------------------------------------------------------
class Shot:
    def __init__(self, x, anchor=0):
        self.x = st(x)
        self.a = int(anchor)

    @staticmethod
    def blank(pre, post):
        return Shot(np.zeros((S(pre) + S(post), 2)), S(pre))

    def add(self, sig, t=0.0, db=0.0, p=None, anchor=0):
        """lay a signal so that its own `anchor` sample sits t seconds after the shot's anchor"""
        if isinstance(sig, Shot):
            anchor = sig.a
            sig = sig.x
        y = pan(sig, p) if p is not None and np.ndim(sig) == 1 else st(sig)
        if p is not None and np.ndim(sig) == 2:
            y = y * np.array([min(1, 1 - p), min(1, 1 + p)])
        i = self.a + S(t) - anchor
        if i < 0:
            y, i = y[-i:], 0
        need = i + len(y)
        if need > len(self.x):
            self.x = fit(self.x, need)
        self.x[i:i + len(y)] += y * lin(db)
        return self

    def fx(self, fn):
        """apply a length-preserving or length-extending causal process"""
        self.x = st(fn(self.x))
        return self

    def verb(self, name, wet_db=-12.0, **kw):
        self.x = verb(self.x, name, wet_db, **kw)
        return self

    def gain(self, db):
        self.x = self.x * lin(db)
        return self

    def norm(self, db=0.0):
        m = np.max(np.abs(self.x))
        if m > 0:
            self.x = self.x * (lin(db) / m)
        return self

    def trim(self, floor_db=-78.0, tail=0.02):
        e = np.max(np.abs(self.x), 1)
        idx = np.nonzero(e > lin(floor_db))[0]
        if len(idx):
            end = min(len(self.x), idx[-1] + S(tail))
            self.x = fade(self.x[:end], 0.0, min(0.02, tail))
            start = max(0, min(idx[0] - 16, self.a))
            if start > 0:
                self.x = self.x[start:]
                self.a -= start
        return self

    def copy(self):
        return Shot(self.x.copy(), self.a)

    def realign(self, pre_ms=12.0, post_ms=12.0):
        """shift the anchor onto the true transient peak near the current anchor"""
        self.a = peak_at(self.x, self.a, pre_ms, post_ms)
        return self


def place(stem, shot, sample, db=0.0):
    """wrap-add a Shot into a TOTAL-length stem so that its anchor lands on `sample`"""
    x = shot.x * lin(db)
    i = int(sample) - shot.a
    n = len(stem)
    k = 0
    while k < len(x):
        j = (i + k) % n
        m = min(len(x) - k, n - j)
        stem[j:j + m] += x[k:k + m]
        k += m
    return stem


def cached(deps=(), salt=""):
    """cache a Shot-returning (or ndarray-returning) builder on disk, keyed on its own source code,
    its dependencies' source, its arguments, `salt` (hash of the shared kit) and LIB_VERSION"""
    def deco(fn):
        @functools.wraps(fn)
        def wrap(*a, **k):
            src = inspect.getsource(fn) + "".join(
                inspect.getsource(getattr(d, "__wrapped__", d)) for d in deps)
            h = hashlib.sha1((src + repr(a) + repr(sorted(k.items())) + LIB_VERSION
                              + (salt() if callable(salt) else salt)).encode()).hexdigest()[:16]
            os.makedirs(SHOTDIR, exist_ok=True)
            path = os.path.join(SHOTDIR, f"{fn.__name__}_{h}.npz")
            if os.path.exists(path) and not os.environ.get("SFX_FRESH"):
                try:
                    z = np.load(path)
                    x = z["x"].astype(float)
                    return Shot(x, int(z["a"])) if int(z["a"]) >= 0 else x
                except Exception:
                    pass
            out = fn(*a, **k)
            tmp = path + f".{os.getpid()}.tmp.npz"
            if isinstance(out, Shot):
                np.savez(tmp, x=out.x.astype(np.float32), a=out.a)
            else:
                np.savez(tmp, x=np.asarray(out).astype(np.float32), a=-1)
            os.replace(tmp, path)
            return out
        wrap.__wrapped__ = fn
        return wrap
    return deco


# ----------------------------------------------------------------------------------------------
#  measurement
# ----------------------------------------------------------------------------------------------
def peak_at(x, around, pre_ms=12.0, post_ms=12.0):
    """sample index of the largest |x| near `around`"""
    e = np.abs(x) if x.ndim == 1 else np.max(np.abs(x), 1)
    a = max(0, around - S(pre_ms / 1e3))
    b = min(len(e), around + S(post_ms / 1e3) + 1)
    return a + int(np.argmax(e[a:b])) if b > a else around


def rise_at(x, around, pre_ms=40.0, post_ms=40.0, smooth_ms=4.0, lo=None, hi=None):
    """sample index of the steepest energy rise (log-energy slope weighted by level)"""
    y = mono(x)
    a = max(0, around - S(pre_ms / 1e3) - S(0.05))
    b = min(len(y), around + S(post_ms / 1e3) + S(0.05))
    seg = y[a:b]
    if lo and hi:
        seg = zbp(seg, lo, hi)
    e = np.sqrt(np.maximum(ndimage.gaussian_filter1d(seg ** 2, smooth_ms * 1e-3 * SR / 2), 1e-14))
    d = np.gradient(e)
    i0 = around - S(pre_ms / 1e3) - a
    i1 = around + S(post_ms / 1e3) - a
    i0 = max(i0, 0)
    return a + i0 + int(np.argmax(d[i0:i1]))


def true_peak_db(x, os=4):
    x = st(x)
    m = 0.0
    for c in range(2):
        for i in range(0, len(x), SR * 10):
            seg = x[max(0, i - 64): i + SR * 10 + 64, c]
            if len(seg) > 16:
                m = max(m, np.max(np.abs(resample_poly(seg, os, 1))))
    return float(dB(m))


_KSOS = None


def k_weight(x):
    """ITU-R BS.1770 K-weighting at 48 kHz"""
    global _KSOS
    if _KSOS is None:
        _KSOS = np.array([
            [1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585],
            [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621]])
    return sosfilt(_KSOS, x, axis=0)


def loudness(x):
    """(integrated LUFS with gating, momentary array 400 ms / 100 ms hop, short-term array 3 s / 100 ms)"""
    y = k_weight(st(x))
    p = np.sum(y ** 2, 1)
    c = np.concatenate([[0], np.cumsum(p)])

    def blocks(win, hop):
        s = np.arange(0, len(p) - win + 1, hop)
        return (c[s + win] - c[s]) / win

    m = blocks(S(0.4), S(0.1))
    lk = -0.691 + 10 * np.log10(np.maximum(m, 1e-12))
    g = m[lk > -70]
    if len(g) == 0:
        return -99.0, lk, lk
    thr = -0.691 + 10 * np.log10(np.mean(g)) - 10
    g2 = m[lk > max(thr, -70)]
    integ = -0.691 + 10 * np.log10(np.mean(g2)) if len(g2) else -99.0
    s3 = blocks(S(3.0), S(0.1)) if len(p) >= S(3.0) else m
    return float(integ), lk, -0.691 + 10 * np.log10(np.maximum(s3, 1e-12))


def band_db(x, bands):
    """rms level (dBFS) of x in each (lo, hi) band, by FFT"""
    y = mono(x)
    X = np.abs(np.fft.rfft(y)) ** 2
    f = np.fft.rfftfreq(len(y), 1 / SR)
    out = []
    for lo, hi in bands:
        m = (f >= lo) & (f < hi)
        out.append(10 * np.log10(2 * np.sum(X[m]) / len(y) ** 2 + 1e-14))
    return out


def partials(x, t0, dur, lo=40, hi=8000, n=6, zero=4):
    """strongest spectral peaks of a windowed slice: [(Hz, dB), ...] with parabolic interpolation"""
    y = mono(x)[S(t0):S(t0) + S(dur)]
    y = y * np.hanning(len(y))
    N = len(y) * zero
    X = 20 * np.log10(np.abs(np.fft.rfft(y, N)) + 1e-12)
    f = np.fft.rfftfreq(N, 1 / SR)
    pk, _ = signal.find_peaks(X, distance=max(int(20 / (SR / N)), 1))
    pk = [p for p in pk if lo < f[p] < hi]
    pk = sorted(pk, key=lambda p: -X[p])[:n]
    out = []
    for p in pk:
        a, b, c = X[p - 1], X[p], X[p + 1]
        d = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
        out.append((float(f[p] + d * SR / N), float(b)))
    return out


def cents(f, ref):
    return 1200 * np.log2(f / ref)


# ----------------------------------------------------------------------------------------------
#  pictures
# ----------------------------------------------------------------------------------------------
def _lut():
    pts = [(0.0, (3, 4, 14)), (0.2, (28, 16, 78)), (0.4, (110, 28, 109)), (0.6, (201, 63, 75)),
           (0.8, (249, 142, 45)), (0.93, (250, 210, 90)), (1.0, (255, 255, 235))]
    xs = [p[0] for p in pts]
    return np.stack([np.interp(np.linspace(0, 1, 256), xs, [p[1][c] for p in pts]) for c in range(3)], 1).astype(np.uint8)


def spectrogram_png(x, path, title="", t0=0.0, w=1500, h=420, fmin=40, fmax=20000, rng=84, marks=(), nfft=2048,
                    ref=None, wave=True):
    """log-frequency spectrogram + waveform strip.  marks = [(sec, label), ...] (absolute seconds)"""
    from PIL import Image, ImageDraw
    x = st(x)
    y = mono(x)
    dur = len(y) / SR
    nfr = w
    cen = np.linspace(0, len(y) - 1, nfr).astype(int)
    pad = np.concatenate([np.zeros(nfft // 2), y, np.zeros(nfft)])
    win = np.hanning(nfft)
    spec = np.empty((nfr, nfft // 2 + 1))
    for a in range(0, nfr, 256):
        idx = cen[a:a + 256, None] + np.arange(nfft)[None, :]
        spec[a:a + 256] = np.abs(np.fft.rfft(pad[idx] * win, axis=1)) / (win.sum() / 2)
    f = np.fft.rfftfreq(nfft, 1 / SR)
    ff = np.geomspace(fmax, fmin, h)
    lo = np.clip(np.searchsorted(f, ff * 0.992), 0, len(f) - 2)
    hi = np.clip(np.searchsorted(f, ff * 1.008), 1, len(f) - 1)
    fi = ff / (SR / nfft)
    i0 = np.clip(fi.astype(int), 0, len(f) - 2)
    u = fi - i0
    img = spec[:, i0] * (1 - u) + spec[:, i0 + 1] * u
    for row in range(h):                                   # keep narrow peaks visible at the top
        if hi[row] - lo[row] > 1:
            img[:, row] = spec[:, lo[row]:hi[row] + 1].max(1)
    D = 20 * np.log10(img.T + 1e-9)
    top = ref if ref is not None else D.max()
    v = np.clip((D - (top - rng)) / rng, 0, 1)
    rgb = _lut()[(v * 255).astype(int)]
    wh = 110 if wave else 0
    W, H = w + 60, h + wh + 44
    im = Image.new("RGB", (W, H), (16, 17, 22))
    im.paste(Image.fromarray(rgb), (52, 22))
    d = ImageDraw.Draw(im)
    for fr in (50, 100, 200, 500, 1000, 2000, 5000, 10000):
        if fmin < fr < fmax:
            yy = 22 + int(h * np.log(fmax / fr) / np.log(fmax / fmin))
            d.line([(48, yy), (52, yy)], fill=(200, 200, 200))
            d.text((6, yy - 6), f"{fr}" if fr < 1000 else f"{fr // 1000}k", fill=(190, 190, 190))
    d.text((56, 4), f"{title}   {t0:.2f}-{t0 + dur:.2f}s  top {top:.0f} dB, range {rng} dB", fill=(235, 235, 235))
    if wave:
        mid = 22 + h + wh // 2
        ed = np.linspace(0, len(y), w + 1).astype(int)
        pk = np.max(np.abs(x)) + 1e-9
        for c, col, off in ((0, (120, 200, 255), -wh // 4), (1, (255, 170, 110), wh // 4)):
            for i in range(w):
                s = x[ed[i]:max(ed[i + 1], ed[i] + 1), c]
                a, b = s.max() / pk, s.min() / pk
                d.line([(52 + i, mid + off - a * wh / 4), (52 + i, mid + off - b * wh / 4)], fill=col)
        d.text((W - 150, 22 + h + 2), f"peak {dB(pk):.1f} dBFS", fill=(220, 220, 220))
    step = 0.05 if dur < 0.8 else 0.1 if dur < 1.6 else 0.25 if dur < 5 else 1.0 if dur < 16 else 5.0
    k = np.ceil(t0 / step) * step
    while k <= t0 + dur:
        xx = 52 + int((k - t0) / dur * w)
        d.line([(xx, 22 + h + wh), (xx, 26 + h + wh)], fill=(200, 200, 200))
        d.text((xx - 8, 28 + h + wh), f"{k:.2f}" if step < 1 else f"{k:.0f}", fill=(190, 190, 190))
        k += step
    for j, (tm, lab) in enumerate(marks):
        if t0 <= tm <= t0 + dur:
            xx = 52 + int((tm - t0) / dur * w)
            d.line([(xx, 22), (xx, 22 + h + wh)], fill=(90, 255, 160))
            d.text((xx + 3, 26 + 12 * (j % 6)), lab, fill=(150, 255, 190))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    return path


# ----------------------------------------------------------------------------------------------
#  speech tools
# ----------------------------------------------------------------------------------------------
VSR = 16000


def load_vox(path):
    """load a voice file -> mono 48 kHz float, DC removed"""
    x, sr = sf.read(path, dtype="float64")
    x = mono(x)
    x = x - np.mean(x)
    if sr != SR:
        g = np.gcd(sr, SR)
        x = resample_poly(x, SR // g, sr // g, window=("kaiser", 8.0))
    return x


def trim_silence(x, thr_db=-42, pre=0.008, post=0.015):
    e = envelope(x, 6)
    m = e.max() * lin(thr_db)
    i = np.nonzero(e > m)[0]
    if len(i) == 0:
        return x, 0
    a = max(0, i[0] - S(pre))
    b = min(len(x), i[-1] + S(post))
    return x[a:b], a


def f0_track(x, fmin=70, fmax=420, hop=240, win=0.04):
    """autocorrelation F0 with dynamic programming.  Returns (f0 per hop, 0 = unvoiced), voicing strength"""
    y = resample_poly(x, 1, 4)                      # 12 kHz is plenty
    y = lp_sr(y, 1200, 12000)
    sr = 12000
    W = int(win * sr)
    h = hop // 4
    n = 1 + len(x) // hop
    lag0, lag1 = int(sr / fmax), int(sr / fmin) + 1
    pad = np.concatenate([np.zeros(W), y, np.zeros(W + lag1 + h * 2)])
    cen = np.arange(n) * h + W
    idx = cen[:, None] - W // 2 + np.arange(W + lag1)[None, :]
    seg = pad[np.minimum(idx, len(pad) - 1)]
    a = seg[:, :W]
    e0 = np.sum(a ** 2, 1)
    lags = np.arange(lag0, lag1)
    c = np.empty((n, len(lags)))
    cs = np.concatenate([np.zeros((n, 1)), np.cumsum(seg ** 2, 1)], 1)
    for j, L in enumerate(lags):
        c[:, j] = np.sum(a * seg[:, L:L + W], 1) / np.sqrt(e0 * (cs[:, L + W] - cs[:, L]) + 1e-12)
    en = 10 * np.log10(e0 / (e0.max() + 1e-12) + 1e-12)
    score = c - 0.05 * np.log2(lags / lags[0])[None, :]          # mild preference for short lags
    # Viterbi over lags with a log-frequency jump penalty
    logl = np.log2(lags)
    pen = 2.2 * np.abs(logl[:, None] - logl[None, :])
    D = score[0].copy()
    bt = np.zeros((n, len(lags)), int)
    for i in range(1, n):
        tot = D[None, :] - pen
        bt[i] = np.argmax(tot, 1)
        D = score[i] + tot[np.arange(len(lags)), bt[i]]
        D -= D.max()
    path = np.empty(n, int)
    path[-1] = int(np.argmax(D))
    for i in range(n - 1, 0, -1):
        path[i - 1] = bt[i, path[i]]
    v = c[np.arange(n), path]
    f = sr / lags[path].astype(float)
    # parabolic refinement
    for i in range(n):
        j = path[i]
        if 0 < j < len(lags) - 1:
            A, B, C = c[i, j - 1], c[i, j], c[i, j + 1]
            den = A - 2 * B + C
            if abs(den) > 1e-9:
                f[i] = sr / (lags[j] + 0.5 * (A - C) / den)
    voiced = (v > 0.5) & (en > -38)
    voiced = ndimage.binary_opening(ndimage.binary_closing(voiced, np.ones(3)), np.ones(3))
    return np.where(voiced, f, 0.0), v


def lp_sr(x, f, sr, order=4):
    return sosfiltfilt(butter(order, f / (sr / 2), output="sos"), x)


def pitch_marks(x, f0, hop=240):
    """one epoch per glottal period in voiced parts, 5 ms marks elsewhere.
    Returns (positions, periods, voiced flags)"""
    n = len(x)
    t_h = np.arange(len(f0)) * hop
    y = lp_sr(x, 1400, SR, 2)
    pos_peak = np.mean(np.maximum(y, 0) ** 4) >= np.mean(np.maximum(-y, 0) ** 4)
    z = y if pos_peak else -y
    v = f0 > 0
    marks, per, flg = [], [], []
    edges = np.flatnonzero(np.diff(np.concatenate([[0], v.astype(int), [0]])))
    regions = [(a * hop, min(b * hop, n)) for a, b in zip(edges[::2], edges[1::2])]
    last = 0
    uv = S(0.005)

    def unvoiced(a, b):
        k = a + uv // 2
        while k < b - uv // 3:
            marks.append(k), per.append(uv), flg.append(False)
            k += uv

    fi = np.where(v, f0, np.nan)
    good = np.flatnonzero(v)
    for a, b in regions:
        unvoiced(last, a)
        fl = np.interp(np.arange(a, b), t_h[good], fi[good]) if len(good) else np.full(b - a, 120.0)
        T = SR / fl
        c = a + int(np.argmax(z[a:b]))
        seq = [c]
        k = c                                             # forward
        while True:
            Tk = T[min(max(k - a, 0), len(T) - 1)]
            g = k + Tk
            lo_, hi_ = int(g - 0.2 * Tk), int(g + 0.2 * Tk)
            if hi_ >= b:
                break
            k = lo_ + int(np.argmax(z[lo_:hi_]))
            seq.append(k)
        k = c                                             # backward
        back = []
        while True:
            Tk = T[min(max(k - a, 0), len(T) - 1)]
            g = k - Tk
            lo_, hi_ = int(g - 0.2 * Tk), int(g + 0.2 * Tk)
            if lo_ <= a:
                break
            k = lo_ + int(np.argmax(z[lo_:hi_]))
            back.append(k)
        for m in back[::-1] + seq:
            marks.append(m)
            per.append(T[min(max(m - a, 0), len(T) - 1)])
            flg.append(True)
        last = b
    unvoiced(last, n)
    o = np.argsort(marks)
    return np.array(marks)[o], np.array(per)[o], np.array(flg)[o]


def psola(x, f0, tmap, pitch, formant=1.0, hop=240, key="psola", jitter=0.0, shimmer=0.0):
    """Pitch-synchronous overlap-add.
    tmap    : [(t_out, t_in), ...] piecewise-linear time map (seconds)
    pitch   : function(t_out_array, f0_source_array) -> target Hz
    formant : >1 smaller vocal tract (child), <1 bigger (giant)"""
    r = R("psola", key)
    marks, per, vo = pitch_marks(x, f0, hop)
    to = np.array([p[0] for p in tmap], float)
    ti = np.array([p[1] for p in tmap], float)
    nout = S(to[-1])
    pad = int(SR * 0.03)
    out = np.zeros(nout + 4 * pad)
    nrmw = np.zeros(nout + 4 * pad)
    xs = np.pad(x, (pad, pad))
    t = 0.0
    good = np.flatnonzero(f0 > 0)
    last_i = -1
    while t < to[-1]:
        src = np.interp(t, to, ti) * SR
        i = int(np.argmin(np.abs(marks - src)))
        if vo[i]:
            if i == last_i and 0 < i < len(marks) - 1:          # avoid machine-gun repeats of one grain
                j = i + int(r.integers(-1, 2))
                if vo[j]:
                    i = j
            fs = SR / per[i]
            ft = float(pitch(t, fs))
            ft *= 1 + jitter * r.standard_normal()
            step = 1.0 / max(ft, 40.0)
            half = int(min(per[i], SR * 0.016))
        else:
            if i == last_i:
                i = int(np.clip(i + r.integers(-2, 3), 0, len(marks) - 1))
            step = 0.005
            half = int(per[i])
        last_i = i
        c = marks[i] + pad
        g = xs[c - half:c + half + 1]
        if not vo[i] and r.random() < 0.5:
            g = g[::-1]
        if formant != 1.0:
            m = int(round(half / formant))
            g = np.interp(np.linspace(0, 2 * half, 2 * m + 1), np.arange(2 * half + 1), g)
            hlf = m
        else:
            hlf = half
        w = np.hanning(2 * hlf + 3)[1:-1]
        amp = 1 + shimmer * r.standard_normal()
        o = int(round(t * SR)) + pad
        out[o - hlf:o + hlf + 1] += g * w * amp
        nrmw[o - hlf:o + hlf + 1] += w
        t += step
    # partial normalisation: keep natural pulses, fix unvoiced overlap gain
    return out[pad:pad + nout] / np.maximum(nrmw[pad:pad + nout], 0.6)


def spectral_envelope(x, hop=240, win=0.026, order=None, f0=None):
    """smooth magnitude envelope per hop (cepstral 'true envelope'), at 48 kHz, K = 1025 bins.
    Voice files stop at 8 kHz; the envelope above 7.4 kHz is extrapolated so crowds/whispers have air."""
    nfft = 2048
    W = int(win * SR)
    w = np.hanning(W)
    n = 1 + len(x) // hop
    pad = np.concatenate([np.zeros(W), x, np.zeros(2 * W)])
    idx = (np.arange(n) * hop + W - W // 2)[:, None] + np.arange(W)[None, :]
    X = np.abs(np.fft.rfft(pad[idx] * w, nfft, axis=1)) / (w.sum() / 2)
    f = np.fft.rfftfreq(nfft, 1 / SR)
    L = np.log(X + 1e-6)
    kmax = np.searchsorted(f, 7400)
    L[:, kmax:] = L[:, kmax - 12:kmax].mean(1, keepdims=True)
    med = 150.0
    if f0 is not None and np.any(f0 > 0):
        med = float(np.median(f0[f0 > 0]))
    q = order or int(min(SR / med * 0.55, 190))
    lift = np.zeros(nfft)
    lift[:q] = 0.54 + 0.46 * np.cos(np.pi * np.arange(q) / q)
    lift[-q + 1:] = lift[1:q][::-1]
    V = L.copy()
    for _ in range(12):                                     # true-envelope iteration
        c = np.fft.irfft(V, nfft, axis=1) * lift
        sm = np.fft.rfft(c, nfft, axis=1).real
        V = np.maximum(L, sm)
    E = np.exp(sm)
    roll = np.ones(len(f))
    hi = f > 7400
    roll[hi] = (f[hi] / 7400) ** (-9 / 6.02)
    return E * roll[None, :], f


def warp_env(E, f, formant):
    """scale the frequency axis of an envelope (formant shift)"""
    if abs(formant - 1) < 1e-4:
        return E
    k = np.arange(len(f)) / formant
    i = np.minimum(k.astype(int), len(f) - 2)
    u = np.minimum(k - i, 1.0)
    return E[:, i] * (1 - u) + E[:, i + 1] * u


def retime(E, tmap, hop=240):
    """resample envelope frames (or any per-hop array) through a [(t_out, t_in)] map"""
    to = np.array([p[0] for p in tmap], float)
    ti = np.array([p[1] for p in tmap], float)
    n = 1 + S(to[-1]) // hop
    tin = np.interp(np.arange(n) * hop / SR, to, ti) * SR / hop
    i = np.clip(tin.astype(int), 0, len(E) - 2)
    u = np.clip(tin - i, 0, 1)
    if E.ndim == 2:
        u = u[:, None]
    return E[i] * (1 - u) + E[i + 1] * u


def render_env(src, E, hop=240, nfft=2048, minphase=False):
    """shape a flat excitation signal with per-hop spectral envelopes (overlap-add)"""
    n = len(E)
    W = 4 * hop
    w = 0.5 - 0.5 * np.cos(2 * np.pi * (np.arange(W) + 0.5) / W)
    pad = np.concatenate([np.zeros(W), src, np.zeros(2 * W + nfft)])
    out = np.zeros(len(pad) + nfft)
    for a in range(0, n, 128):
        b = min(a + 128, n)
        idx = (np.arange(a, b) * hop + W - W // 2)[:, None] + np.arange(W)[None, :]
        F = np.fft.rfft(pad[idx] * w, nfft, axis=1)
        G = E[a:b]
        if minphase:
            c = np.fft.irfft(np.log(G + 1e-9), nfft, axis=1)
            c[:, 1:nfft // 2] *= 2
            c[:, nfft // 2 + 1:] = 0
            G = np.exp(np.fft.rfft(c, nfft, axis=1))
        y = np.fft.irfft(F * G, nfft, axis=1)
        for k in range(a, b):
            s = k * hop + W - W // 2
            out[s:s + nfft] += y[k - a]
    return out[W:W + (n - 1) * hop] / 2.0


def whisperise(x, key, formant=1.08, tmap=None, tilt=2.0, breath=0.15, flatten=0.55, f0=None):
    """turn speech into a whisper: discard the voice, keep the mouth.
    flatten : 0..1 how much the loud vowels are pulled down towards the consonants"""
    hop = 240
    if f0 is None:
        f0, _ = f0_track(x)
    E, f = spectral_envelope(x, hop, f0=f0)
    lv = np.sqrt(np.mean(E[:, 4:340] ** 2, 1)) + 1e-9            # frame level (100 Hz .. 8 kHz)
    ref = np.percentile(lv, 92)
    g = (lv / ref) ** (-flatten)
    g = np.where(lv < ref * 0.02, (0.02) ** (-flatten) * (lv / (ref * 0.02)), g)
    E = E * g[:, None]
    # whispers have no chest: weak below 500 Hz, flatter top
    shape = (1 / (1 + (420 / np.maximum(f, 20)) ** 3)) * (np.maximum(f, 300) / 1500.0) ** (tilt / 6.02)
    shape[f > 11000] *= (11000 / f[f > 11000]) ** 2
    E = warp_env(E, f, formant) * shape[None, :]
    if tmap is not None:
        E = retime(E, tmap, hop)
    r = R("whisper", key)
    n = (len(E) - 1) * hop
    src = r.standard_normal(n + hop)
    y = render_env(src, E, hop)
    if breath:
        e = envelope(y, 30)
        y = y + bp(r.standard_normal(len(y)), 1800, 9000) * e * breath
    return nrm(y)


def vocode(x, key, tmap=None, pitch=None, formant=1.0, tilt=0.0, breath=0.12, jitter=0.006, f0=None,
           effort=0.0, vib=(0, 0)):
    """Source/filter resynthesis: new pitch, length, vocal-tract size and vocal effort.
    effort 0..1 adds the flat, bright spectrum of a shout.  pitch(t, f_source) -> Hz"""
    hop = 240
    r = R("vocode", key)
    if f0 is None:
        f0, _ = f0_track(x)
    E, f = spectral_envelope(x, hop, f0=f0)
    v = (f0 > 0).astype(float)
    good = np.flatnonzero(f0 > 0)
    fs = np.interp(np.arange(len(f0)), good, f0[good]) if len(good) else np.full(len(f0), 130.0)
    m = min(len(E), len(fs))
    E, v, fs = E[:m], v[:m], fs[:m]
    E = warp_env(E, f, formant)
    if tmap is not None:
        E, v, fs = retime(E, tmap, hop), retime(v, tmap, hop), retime(fs, tmap, hop)
    n = (len(E) - 1) * hop
    t = np.arange(len(E)) * hop / SR
    ft = fs if pitch is None else np.array([pitch(a, b) for a, b in zip(t, fs)])
    k = np.arange(n) / hop
    ft = np.interp(k, np.arange(len(ft)), ft)
    vs = np.interp(k, np.arange(len(v)), ndimage.uniform_filter1d(v, 3))
    ft = ft * (1 + jitter * wander(n, r, 28) + (vib[1] * np.sin(2 * np.pi * vib[0] * tt(n)) if vib[1] else 0))
    p = np.cumsum(ft) / SR
    # band-limited pulse train: impulses at phase wraps with sub-sample placement
    wraps = np.flatnonzero(np.diff(np.floor(p)) > 0)
    src = np.zeros(n + 8)
    frac = (np.ceil(p[wraps]) - p[wraps]) / np.maximum(p[wraps + 1] - p[wraps], 1e-9)
    amp = np.sqrt(SR / ft[wraps]) * (1 + 0.05 * r.standard_normal(len(wraps)))
    np.add.at(src, wraps, amp * (1 - frac))
    np.add.at(src, wraps + 1, amp * frac)
    src = src[:n]
    nz = r.standard_normal(n)
    nz_hp = hp(nz, 2500, 1)
    exc = src * vs + nz * (1 - vs) * 0.9 + nz_hp * vs * breath * (0.6 + 0.4 * np.sin(2 * np.pi * p))
    g = np.ones(len(f))
    if tilt or effort:
        g = (np.maximum(f, 250) / 1000.0) ** ((tilt + 5.0 * effort) / 6.02)
        if effort:
            g *= 1 + 0.9 * effort * np.exp(-((f - 2900 * formant ** 0.5) / 900) ** 2)
            g /= 1 + 1.2 * effort * np.exp(-((f - 180) / 160) ** 2)
        g[f > 9000] *= (9000 / f[f > 9000]) ** 1.5
    y = render_env(exc, E * g[None, :], hop, minphase=True)
    return nrm(hp(y, 70, 2))


def vowel_onset(x, lo=250, hi=3200, frac=0.5, search=None):
    """time (samples) where the first strong vowel's energy passes `frac` of its plateau"""
    y = zbp(x, lo, hi)
    e = np.sqrt(ndimage.gaussian_filter1d(y ** 2, S(0.006)))
    if search:
        a, b = S(search[0]), S(search[1])
    else:
        a, b = 0, len(e)
    pk = a + int(np.argmax(e[a:b]))
    i = pk
    th = e[pk] * frac
    while i > a and e[i] > th:
        i -= 1
    return i


def air_band(x, amount_db=-8.0):
    """rebuild the missing > 7.5 kHz band of 16 kHz recordings from their own sibilance"""
    h = bp(x, 3800, 7400, 2)
    y = hp(np.abs(h) * np.sign(h) ** 2 - np.mean(np.abs(h)), 7200, 4)
    e1, e2 = envelope(h, 4), envelope(y, 4)
    y = y * e1 / (e2 + 0.05 * e1.max() + 1e-9)
    return x + lp(y, 14500, 2) * lin(amount_db)


# ----------------------------------------------------------------------------------------------
#  synthetic singers / shouters (formant additive)
# ----------------------------------------------------------------------------------------------
VOWELS = {  # F1..F5 (adult male); scaled by `tract`
    "a":  (780, 1200, 2550, 3400, 4300), "aa": (820, 1150, 2500, 3400, 4300),
    "o":  (480, 850, 2450, 3300, 4200), "u": (320, 760, 2300, 3200, 4200),
    "w":  (300, 620, 2200, 3200, 4200), "e": (470, 1900, 2550, 3500, 4400),
    "i":  (310, 2200, 2950, 3600, 4500), "y": (290, 2150, 2950, 3600, 4500),
    "ae": (700, 1700, 2500, 3450, 4300), "uh": (620, 1180, 2450, 3400, 4300),
    "oy1": (520, 900, 2450, 3350, 4250), "h": (600, 1300, 2500, 3400, 4300),
}
_BW = np.array([90, 110, 160, 240, 320.0])


def shout(dur, f0, vowels, key, tract=1.0, effort=0.7, jitter=0.01, breath=0.1, vib=(5.5, 0.0), amp=None,
          rough=0.0):
    """One synthetic shouting voice.
    f0     : [(t, Hz), ...]
    vowels : [(t, 'w'), (t, 'a'), ...] formant targets, glided
    """
    r = R("shout", key)
    n = S(dur)
    hop = 96
    m = n // hop + 2
    th = np.arange(m) * hop / SR
    f = np.exp(np.interp(th, [p[0] for p in f0], np.log([p[1] for p in f0])))
    f = f * (1 + jitter * wander(m * hop, r, 14)[::hop][:m] + jitter * 0.6 * r.standard_normal(m) * 0.5
             + vib[1] * np.sin(2 * np.pi * vib[0] * th + r.uniform(0, 6)))
    Fm = np.stack([np.interp(th, [p[0] for p in vowels], [VOWELS[p[1]][k] for p in vowels]) for k in range(5)], 1)
    Fm = Fm * tract * (1 + 0.02 * r.standard_normal(5))[None, :]
    Fm[:, 0] = np.maximum(Fm[:, 0] * (1 + 0.15 * effort), f * 0.95)         # shouted F1 tracks upward
    nh = int(min(9500 / np.min(f), 70))
    k = np.arange(1, nh + 1)[None, :]
    fk = k * f[:, None]
    H = np.zeros_like(fk)
    tot = np.ones_like(fk, dtype=complex)
    for q in range(5):
        F = Fm[:, q:q + 1]
        B = _BW[q] * (1.0 + 0.4 * effort) * tract ** 0.5
        tot = tot * (F ** 2) / (F ** 2 - fk ** 2 + 1j * fk * B)
    H = np.abs(tot)
    ph = np.angle(tot)
    slope = -12 + 6.5 * effort                                             # dB/oct of the source
    H = H * (fk / f[:, None]) ** (slope / 6.02) * np.minimum(fk / 400.0, 1.0) ** 0.5
    H[fk > 9000] = 0
    phase = 2 * np.pi * np.cumsum(np.interp(np.arange(n), np.arange(m) * hop, f)) / SR
    out = np.zeros(n)
    ti = np.arange(n) / hop
    i0 = ti.astype(int)
    u = ti - i0
    ph = np.unwrap(ph, axis=0)
    for j in range(nh):
        a = H[i0, j] * (1 - u) + H[i0 + 1, j] * u
        pj = ph[i0, j] * (1 - u) + ph[i0 + 1, j] * u
        out += a * np.cos((j + 1) * phase + pj)
    if rough:                                                              # vocal fry / scream roughness
        out *= 1 + rough * np.sin(phase / 2 + 0.5 * wander(n, r, 20))
    out = out / (np.std(out) + 1e-9)
    if breath:
        bz = bp(white(n, r), 900, 8500, 1)
        out = out + bz / np.std(bz) * breath * (0.7 + 0.3 * np.sin(phase))
    if amp is None:
        amp = [(0, 0), (0.05, 1), (dur * 0.6, 0.85), (dur, 0)]
    return nrm(out * env(n, amp, "cos"))


# ----------------------------------------------------------------------------------------------
#  intelligibility (STOI, Taal et al. 2011) : clean voice vs voice + everything else
# ----------------------------------------------------------------------------------------------
def stoi(clean, degraded):
    fs = 10000
    x = resample_poly(mono(clean), 5, 24)
    y = resample_poly(mono(degraded), 5, 24)
    n = min(len(x), len(y))
    x, y = x[:n], y[:n]
    N, hop, K = 256, 128, 512
    w = np.hanning(N + 2)[1:-1]
    nf = 1 + (n - N) // hop
    if nf < 31:
        pad = (31 * hop + N) - n
        x, y = np.pad(x, (0, pad)), np.pad(y, (0, pad))
        nf = 1 + (len(x) - N) // hop
    idx = np.arange(N)[None, :] + hop * np.arange(nf)[:, None]
    xf, yf = x[idx] * w, y[idx] * w
    e = 20 * np.log10(np.linalg.norm(xf, axis=1) / np.sqrt(N) + 1e-12)
    keep = e > e.max() - 40
    xf, yf = xf[keep], yf[keep]
    X = np.abs(np.fft.rfft(xf, K, axis=1)) ** 2
    Y = np.abs(np.fft.rfft(yf, K, axis=1)) ** 2
    f = np.fft.rfftfreq(K, 1 / fs)
    cf = 150 * 2 ** (np.arange(15) / 3)
    OB = np.stack([((f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))).astype(float) for c in cf])
    Xb = np.sqrt(X @ OB.T)
    Yb = np.sqrt(Y @ OB.T)
    J = min(30, len(Xb))
    d = []
    c = 10 ** (15 / 20)
    for m in range(J, len(Xb) + 1):
        a, b = Xb[m - J:m], Yb[m - J:m]
        al = np.sqrt(np.sum(a ** 2, 0) / (np.sum(b ** 2, 0) + 1e-12))
        b2 = np.minimum(b * al, a * (1 + c))
        a0, b0 = a - a.mean(0), b2 - b2.mean(0)
        d.append(np.sum(a0 * b0, 0) / (np.linalg.norm(a0, axis=0) * np.linalg.norm(b0, axis=0) + 1e-12))
    return float(np.mean(d)) if d else 0.0
