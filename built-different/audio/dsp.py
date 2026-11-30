"""
dsp.py - shared DSP toolkit for BUILT DIFFERENT
================================================
48 kHz / 120 BPM / 29 bars of 4-4 = 2,784,000 samples.  1 beat = 24,000 samples,
1 film frame = 2,000 samples.  Everything in this project LOOPS, so all the
placement / filtering / reverb helpers here exist in a wrap-around flavour.

Pure numpy + scipy.  Nothing in here reads or plays audio devices.

Sections
  1  time, random numbers, pitch
  2  curves and envelopes
  3  filters (static, time-varying, loop-safe)
  4  noise and oscillators (polyBLEP + morphing wavetables)
  5  physical-ish models (modal bank, gliding membrane, extended Karplus-Strong)
  6  non-linear and dynamics (oversampled saturation, compressor, ducking curves)
  7  time-domain tools (varispeed, pan, wrap_add)
  8  spaces: impulse-response synthesis + circular convolution
  9  Mixer: (group, stem, space) buses that render to wrap-safe stems
 10  meters: BS.1770 loudness, true peak, crest, band balance, pitch check
 11  PNG plots (PIL only)
"""
from __future__ import annotations

import functools
import os
import zlib

import numpy as np
import scipy.fft as sfft
import scipy.signal as ss

# ----------------------------------------------------------------------------
# 1  time, random numbers, pitch
# ----------------------------------------------------------------------------
SR = 48000
BPM = 120.0
BEAT = 24000            # samples per beat
BAR = 4 * BEAT
FPS = 24
SPF = 2000              # samples per film frame
FPB = 12                # film frames per beat
N_BEATS = 116
N_LOOP = N_BEATS * BEAT  # 2,784,000
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
STEMS = os.path.join(HERE, "stems")
TAU = 2 * np.pi


def b2s(beat):
    """beat -> sample index"""
    return int(round(beat * BEAT))


def f2s(frame):
    """global film frame -> sample index"""
    return int(round(frame * SPF))


def f2b(frame):
    """global film frame -> beat"""
    return frame / FPB


def sec(s):
    """seconds -> samples"""
    return int(round(s * SR))


def db(x):
    """decibels -> linear gain"""
    return 10.0 ** (np.asarray(x, dtype=float) / 20.0)


def todb(x, floor=-160.0):
    return np.maximum(20 * np.log10(np.maximum(np.abs(x), 1e-12)), floor)


def rng(*key):
    """Deterministic random generator from any hashable description."""
    return np.random.default_rng(zlib.crc32(repr(key).encode("utf8")))


_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def midi(n):
    """'F#4' / 'Bb3' / number -> MIDI note number (C4 = 60, A4 = 69 = 440 Hz)"""
    if not isinstance(n, str):
        return float(n)
    pc, i = _PC[n[0]], 1
    while n[i] in "#b":
        pc += 1 if n[i] == "#" else -1
        i += 1
    return float(12 * (int(n[i:]) + 1) + pc)


def hz(n):
    """note name or MIDI number -> Hz"""
    return 440.0 * 2.0 ** ((midi(n) - 69.0) / 12.0)


def note_name(m):
    m = int(round(m))
    return f"{_NAMES[m % 12]}{m // 12 - 1}"


# ----------------------------------------------------------------------------
# 2  curves and envelopes
# ----------------------------------------------------------------------------
def curve(points, n, ease="lin"):
    """Piecewise curve through [(sample, value), ...].
    ease: 'lin', 'cos', or a float exponent applied to the 0..1 phase of each segment."""
    xs = np.array([p[0] for p in points], float)
    ys = np.array([p[1] for p in points], float)
    x = np.arange(n, dtype=float)
    if ease == "lin":
        return np.interp(x, xs, ys)
    i = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2)
    u = np.clip((x - xs[i]) / np.maximum(xs[i + 1] - xs[i], 1e-9), 0, 1)
    u = 0.5 - 0.5 * np.cos(np.pi * u) if ease == "cos" else u ** float(ease)
    return ys[i] + (ys[i + 1] - ys[i]) * u


def curve_log(points, n, ease="lin"):
    """Like curve() but interpolates in the log domain (good for Hz and gains > 0)."""
    return np.exp(curve([(p[0], np.log(max(p[1], 1e-9))) for p in points], n, ease))


def smoothstep(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def decay(n, t60):
    """Exponential decay reaching -60 dB after t60 seconds."""
    return np.exp(-6.907755 * np.arange(n) / (max(t60, 1e-4) * SR))


def attack(n, a):
    """Half-cosine attack of `a` seconds, then 1."""
    k = max(1, sec(a))
    e = np.ones(n)
    k = min(k, n)
    e[:k] = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
    return e


def perc(n, a, t60):
    return attack(n, a) * decay(n, t60)


def adsr(dur, a, d, s, r, shape=3.0):
    """Musical ADSR. dur = key-down time (s); returns dur + r seconds.
    Exponential-style decay and release (shape = curvature)."""
    n_on, n_r = max(2, sec(dur)), max(2, sec(r))
    t = np.arange(n_on) / SR
    e = np.where(
        t < a,
        np.sin(0.5 * np.pi * np.clip(t / max(a, 1e-5), 0, 1)) ** 1.2,
        s + (1 - s) * np.exp(-shape * (t - a) / max(d, 1e-4)),
    )
    u = np.arange(n_r) / n_r
    rel = e[-1] * (np.exp(-shape * 1.6 * u) - np.exp(-shape * 1.6)) / (1 - np.exp(-shape * 1.6))
    return np.concatenate([e, rel])


def fade(x, fin=0.0, fout=0.0):
    """Cosine fade in/out (seconds), returns a copy."""
    x = np.array(x, dtype=float)
    n = len(x)
    if fin > 0:
        k = min(n, max(1, sec(fin)))
        w = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k)
        x[:k] *= w if x.ndim == 1 else w[:, None]
    if fout > 0:
        k = min(n, max(1, sec(fout)))
        w = 0.5 + 0.5 * np.cos(np.pi * (np.arange(k) + 1) / k)
        x[n - k:] *= w if x.ndim == 1 else w[:, None]
    return x


def smooth_noise(n, rate, r):
    """Smooth random drift (Catmull-Rom through normal random points at `rate` Hz), ~N(0,1)."""
    m = int(np.ceil(n / SR * rate)) + 5
    p = r.standard_normal(m)
    x = np.arange(n) * (rate / SR) + 1.0
    i = x.astype(np.int64)
    u = x - i
    p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[np.minimum(i + 2, m - 1)]
    return 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2
                  + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) if len(x) else 0
    return x * (peak / m) if m > 1e-12 else x


def norm_rms(x, target_db=-18.0, pct=0.5):
    """Scale so that the RMS of the loudest `pct` part equals target_db."""
    m = x if x.ndim == 1 else np.sqrt(np.mean(x ** 2, axis=1))
    blk = 1200
    k = len(m) // blk
    if k < 1:
        v = np.sqrt(np.mean(m ** 2))
    else:
        e = np.sort(np.mean(m[:k * blk].reshape(k, blk) ** 2, axis=1))[::-1]
        v = np.sqrt(np.mean(e[:max(1, int(k * pct))]))
    return x * (db(target_db) / max(v, 1e-9))


# ----------------------------------------------------------------------------
# 3  filters
# ----------------------------------------------------------------------------
def _rbj(kind, f, q, g):
    """Vectorised RBJ biquad coefficients -> array (..., 6) normalised sos rows."""
    f = np.clip(np.asarray(f, float), 5.0, SR * 0.485)
    w = TAU * f / SR
    c, s = np.cos(w), np.sin(w)
    al = s / (2 * np.asarray(q, float))
    A = 10 ** (np.asarray(g, float) / 40.0)
    if kind == "lp":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "hp":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "bp":      # 0 dB peak gain
        b = [al, 0 * al, -al]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "notch":
        b = [1 + 0 * al, -2 * c, 1 + 0 * al]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "peak":
        b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == "ls":
        k = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * c + k), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - k)]
        a = [(A + 1) + (A - 1) * c + k, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - k]
    elif kind == "hs":
        k = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + k), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - k)]
        a = [(A + 1) - (A - 1) * c + k, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - k]
    else:
        raise ValueError(kind)
    b = np.stack(np.broadcast_arrays(*b), -1)
    a = np.stack(np.broadcast_arrays(*a), -1)
    return np.concatenate([b / a[..., :1], a / a[..., :1]], -1)


def biquad(kind, f, q=0.7071, g=0.0):
    """One RBJ biquad as an sos matrix (1, 6). kinds: lp hp bp notch peak ls hs"""
    return _rbj(kind, f, q, g)[None, :]


def eq(*bands):
    """eq(('peak',1000,1.0,3), ('hp',80), ...) -> stacked sos. Band = (kind, f, q, gain)."""
    return np.vstack([biquad(*b) for b in bands])


def filt(x, sos):
    return ss.sosfilt(sos, x, axis=0)


def lp(x, f, order=2):
    return ss.sosfilt(ss.butter(order, min(f, SR * 0.48), "low", fs=SR, output="sos"), x, axis=0)


def hp(x, f, order=2):
    return ss.sosfilt(ss.butter(order, max(f, 5.0), "high", fs=SR, output="sos"), x, axis=0)


def bp(x, f1, f2, order=2):
    return ss.sosfilt(ss.butter(order, [max(f1, 5.0), min(f2, SR * 0.48)], "band", fs=SR, output="sos"), x, axis=0)


def loop_filt(x, sos, warm=SR):
    """Filter a loop: warm the filter up on the end of the loop so the join is seamless."""
    warm = min(warm, len(x))
    return ss.sosfilt(sos, np.concatenate([x[-warm:], x]), axis=0)[warm:]


def tv_filt(x, kind, fc, q=0.7071, gain=0.0, block=64, stages=1):
    """Time-varying biquad (block-updated). fc may be a per-sample array. Mono or stereo."""
    x = np.asarray(x, float)
    n = len(x)
    nb = int(np.ceil(n / block))
    mid = np.minimum(np.arange(nb) * block + block // 2, n - 1)
    f = np.asarray(fc, float)
    f = f[mid] if f.ndim else np.full(nb, float(f))
    qq = np.asarray(q, float)
    qq = qq[mid] if qq.ndim else np.full(nb, float(qq))
    co = _rbj(kind, f, qq, np.full(nb, gain))
    zi = np.zeros((stages, 2) + x.shape[1:])
    y = np.empty_like(x)
    for k in range(nb):
        s = slice(k * block, min(n, (k + 1) * block))
        sos = np.repeat(co[k][None, :], stages, 0)
        y[s], zi = ss.sosfilt(sos, x[s], axis=0, zi=zi)
    return y


def formants(x, peaks, dry=0.0):
    """Parallel band-pass formant bank. peaks = [(freq, bandwidth_hz, gain_db), ...]"""
    out = dry * x
    for f, bw, g in peaks:
        out = out + db(g) * filt(x, biquad("bp", f, f / bw))
    return out


# ----------------------------------------------------------------------------
# 4  noise and oscillators
# ----------------------------------------------------------------------------
def white(n, r):
    return r.standard_normal(n)


def pink(n, r):
    """-3 dB/oct noise (FFT shaped), unit RMS."""
    m = sfft.next_fast_len(n, real=True)
    X = sfft.rfft(r.standard_normal(m))
    f = np.maximum(sfft.rfftfreq(m, 1 / SR), 20.0)
    y = sfft.irfft(X / np.sqrt(f), m)[:n]
    return y / np.std(y)


def brown(n, r, fmin=25.0):
    m = sfft.next_fast_len(n, real=True)
    X = sfft.rfft(r.standard_normal(m))
    f = np.maximum(sfft.rfftfreq(m, 1 / SR), fmin)
    X[sfft.rfftfreq(m, 1 / SR) < fmin * 0.6] = 0
    y = sfft.irfft(X / f, m)[:n]
    return y / np.std(y)


def noise_band(n, f1, f2, r, slope=0.0):
    """Band-limited noise with optional dB/oct slope, unit RMS."""
    m = sfft.next_fast_len(n + 256, real=True)
    X = sfft.rfft(r.standard_normal(m))
    f = sfft.rfftfreq(m, 1 / SR)
    lo = 1 / (1 + (f1 / np.maximum(f, 1e-3)) ** 6)
    hi = 1 / (1 + (f / f2) ** 6)
    sl = (np.maximum(f, 20) / np.sqrt(f1 * f2)) ** (slope / 6.02)
    y = sfft.irfft(X * np.sqrt(lo * hi) * sl, m)[:n]
    return y / max(np.std(y), 1e-9)


def phase_of(f, n=None, p0=0.0):
    """Phase (in cycles) from a frequency scalar or per-sample array."""
    if np.ndim(f) == 0:
        return p0 + float(f) / SR * np.arange(n)
    return p0 + np.concatenate([[0.0], np.cumsum(f[:-1])]) / SR


def sine(f, n=None, p0=0.0):
    return np.sin(TAU * phase_of(f, n, p0))


def _blep(t, dt):
    out = np.zeros_like(t)
    a = t < dt
    u = t[a] / dt[a]
    out[a] = u + u - u * u - 1
    b = t > 1 - dt
    u = (t[b] - 1) / dt[b]
    out[b] = u * u + u + u + 1
    return out


def saw(f, n=None, p0=0.0):
    """Band-limited (polyBLEP) sawtooth."""
    ph = phase_of(f, n, p0)
    t = ph % 1.0
    dt = np.broadcast_to(np.asarray(f, float) / SR, t.shape)
    return 2 * t - 1 - _blep(t, dt)


def pulse(f, n=None, width=0.5, p0=0.0):
    """Band-limited pulse wave."""
    ph = phase_of(f, n, p0)
    t = ph % 1.0
    t2 = (ph + 1 - width) % 1.0
    dt = np.broadcast_to(np.asarray(f, float) / SR, t.shape)
    y = np.where(t < width, 1.0, -1.0) + _blep(t, dt) - _blep(t2, dt)
    return y - (2 * width - 1)


TABLE_N = 4096


def make_tables(levels, phases=None):
    """levels: (L, K) harmonic amplitudes (harmonics 1..K) for L brightness steps.
    Returns float32 tables (L, TABLE_N + 1) that morph smoothly because all levels share phases."""
    levels = np.atleast_2d(np.asarray(levels, float))
    L, K = levels.shape
    K = min(K, TABLE_N // 2 - 1)
    if phases is None:
        phases = np.full(K, -np.pi / 2)
    spec = np.zeros((L, TABLE_N // 2 + 1), complex)
    spec[:, 1:K + 1] = levels[:, :K] * np.exp(1j * np.asarray(phases)[:K]) * (TABLE_N / 2)
    t = np.fft.irfft(spec, TABLE_N, axis=1)
    return np.concatenate([t, t[:, :1]], axis=1).astype(np.float32)


def morph_osc(phase, level, tables):
    """Wavetable oscillator with bilinear interpolation (phase x brightness).
    phase: cycles; level: 0..1 brightness (scalar or array)."""
    L = tables.shape[0]
    x = (phase - np.floor(phase)) * TABLE_N
    i = x.astype(np.int64)
    np.minimum(i, TABLE_N - 1, out=i)
    u = x - i
    flat = tables.reshape(-1)
    W = TABLE_N + 1
    if L == 1:
        return flat[i] * (1 - u) + flat[i + 1] * u
    z = np.clip(np.broadcast_to(np.asarray(level, float), x.shape), 0, 1) * (L - 1)
    k = np.minimum(z.astype(np.int64), L - 2)
    v = z - k
    j = k * W + i
    a = flat[j] * (1 - u) + flat[j + 1] * u
    j += W
    b = flat[j] * (1 - u) + flat[j + 1] * u
    return a * (1 - v) + b * v


def vib_curve(n, r, rate=5.5, depth=15.0, onset=0.25, grow=0.4, drift_cents=4.0):
    """Pitch multiplier with delayed, growing vibrato and slow human drift. depth in cents (peak)."""
    t = np.arange(n) / SR
    rt = rate * (1 + 0.05 * smooth_noise(n, 1.3, r))
    d = depth * smoothstep((t - onset) / max(grow, 1e-3)) * (1 + 0.15 * smooth_noise(n, 2.0, r))
    c = d * np.sin(TAU * phase_of(rt) + r.uniform(0, TAU)) + drift_cents * smooth_noise(n, 1.7, r)
    return 2.0 ** (c / 1200.0)


# ----------------------------------------------------------------------------
# 5  physical-ish models
# ----------------------------------------------------------------------------
def contact(ms):
    """Hammer / stick contact force: unit-area raised-cosine pulse (short = hard = bright)."""
    k = max(2, int(round(ms * SR / 1000)))
    w = 0.5 - 0.5 * np.cos(TAU * (np.arange(k) + 0.5) / k)
    return w / np.sum(w)


def modal(freqs, amps, t60s, n, exc=None):
    """Bank of decaying sinusoids (two-pole resonators). `exc` = excitation signal (default impulse)."""
    out = np.zeros(n)
    if exc is None:
        exc = np.array([1.0])
    for f, a, T in zip(np.ravel(freqs), np.ravel(amps), np.ravel(t60s)):
        if f <= 8 or f >= SR * 0.46 or abs(a) < 1e-7:
            continue
        m = min(n, len(exc) + int(T * SR * 1.25) + 8)
        x = np.zeros(m)
        k = min(len(exc), m)
        x[:k] = exc[:k]
        rr = 10.0 ** (-3.0 / (T * SR))
        w = TAU * f / SR
        out[:m] += a * ss.lfilter([0.0, rr * np.sin(w)], [1.0, -2 * rr * np.cos(w), rr * rr], x)
    return out


def membrane(f0, ratios, amps, t60s, n, glide=0.3, tau=0.03, glide2=0.0, tau2=0.15, phases=None):
    """Drum head whose pitch falls after the hit (tension modulation). f0 = resting pitch."""
    t = np.arange(n) / SR
    g = 1 + glide * np.exp(-t / tau) + glide2 * np.exp(-t / tau2)
    ph = TAU * f0 * np.concatenate([[0.0], np.cumsum(g[:-1])]) / SR
    out = np.zeros(n)
    for i, (q, a, T) in enumerate(zip(ratios, amps, t60s)):
        if f0 * q > SR * 0.45:
            continue
        p = 0.0 if phases is None else phases[i]
        m = min(n, int(T * SR * 1.3) + 8)
        out[:m] += a * np.sin(q * ph[:m] + p) * np.exp(-6.907755 * t[:m] / T)
    return out


def ks(f0, n, exc, t60=2.0, damp=0.25, stiff=0.0, stages=1):
    """Extended Karplus-Strong string solved as ONE rational filter (fast, exactly tuned).
    damp 0..0.5 = high-frequency loss per round trip, stiff 0..0.6 = allpass dispersion."""
    P = SR / float(f0)
    g = 10.0 ** (-3.0 / (f0 * t60))
    loss = g * np.array([damp / 2, 1 - damp, damp / 2])      # zero-phase-ish, delay 1
    ap = -abs(stiff)
    A = np.array([1.0])
    Ar = np.array([1.0])
    ap_delay = 0.0
    if stiff:
        w0 = TAU * f0 / SR
        for _ in range(stages):
            A = np.convolve(A, [1.0, ap])
            Ar = np.convolve(Ar, [ap, 1.0])
        # exact phase delay of the allpass chain at f0
        zz = np.exp(-1j * w0)
        H = ((ap + zz) / (1 + ap * zz)) ** stages
        ap_delay = (-np.angle(H) % TAU) / w0
    D = P - 1.0 - ap_delay
    N = int(np.floor(D)) - 1
    if N < 1:
        raise ValueError("pitch too high for this dispersion")
    d = D - N                                                # 1 <= d < 2
    h = np.array([
        -(d - 1) * (d - 2) * (d - 3) / 6,
        d * (d - 2) * (d - 3) / 2,
        -d * (d - 1) * (d - 3) / 2,
        d * (d - 1) * (d - 2) / 6,
    ])
    loop = np.convolve(np.convolve(loss, h), Ar)
    den = np.zeros(N + len(loop))
    den[:len(A)] += A
    den[N:N + len(loop)] -= loop
    x = np.zeros(n)
    k = min(n, len(exc))
    x[:k] = exc[:k]
    return ss.lfilter(A, den, x)


def pluck_exc(f0, r, beta=0.2, bright=0.5, width=1.0):
    """Noise-burst pluck excitation, one period long, with pick-position comb and tone control."""
    P = SR / f0
    k = max(8, int(P * width))
    e = r.standard_normal(k) * 0.6
    # a displacement-like triangular component gives the note a solid fundamental
    tri = np.interp(np.arange(k), [0, beta * k, k], [0, 1, -0.0])
    e = e + 2.2 * np.diff(np.concatenate([[0.0], tri])) * k * 0.12
    e -= e.mean()
    cut = 400.0 * (2 ** (bright * 5.2))
    e = lp(np.concatenate([e, np.zeros(64)]), cut, 1)
    d = int(round(beta * P))
    if d >= 1:
        y = np.concatenate([e, np.zeros(d)])
        y[d:] -= 0.9 * e
        e = y
    return e


# ----------------------------------------------------------------------------
# 6  non-linear and dynamics
# ----------------------------------------------------------------------------
def oversampled(x, fn, k=4):
    """Run a memoryless non-linearity at k x the sample rate."""
    y = ss.resample_poly(x, k, 1, axis=0)
    y = fn(y)
    return ss.resample_poly(y, 1, k, axis=0)[:len(x)]


def sat(x, drive_db=6.0, bias=0.0, k=2, mix=1.0):
    """tanh saturation, unity small-signal gain restored to keep peaks comparable."""
    g = float(db(drive_db))

    def fn(v):
        y = np.tanh(g * v + bias) - np.tanh(bias)
        return y / np.tanh(g)

    y = oversampled(x, fn, k) if k > 1 else fn(x)
    if bias:
        y = y - np.mean(y, axis=0)
    return y if mix >= 1 else mix * y + (1 - mix) * x


def soft_limit(x, ceil=0.97, knee=0.7):
    """Transparent below `knee`, tanh-shaped between knee and ceil."""
    a = np.abs(x)
    over = a > knee
    y = np.array(x, dtype=float)
    span = ceil - knee
    y[over] = np.sign(x[over]) * (knee + span * np.tanh((a[over] - knee) / span))
    return y


def compress(x, thr=-18.0, ratio=3.0, att=0.010, rel=0.12, knee=6.0, makeup=0.0, loop=False, key=None, block=48):
    """Feed-forward compressor (1 ms detector blocks, stereo-linked).  loop=True settles on a pre-pass."""
    n = len(x)
    k = x if key is None else key
    p = k ** 2 if k.ndim == 1 else np.mean(k ** 2, axis=1)
    nb = int(np.ceil(n / block))
    pad = np.zeros(nb * block)
    pad[:n] = p
    lev = 10 * np.log10(pad.reshape(nb, block).mean(1) + 1e-12)
    ov = lev - thr
    tgt = np.where(ov <= -knee / 2, 0.0,
                   np.where(ov >= knee / 2, ov * (1 / ratio - 1),
                            (1 / ratio - 1) * (ov + knee / 2) ** 2 / (2 * knee)))
    ca, cr = np.exp(-block / (att * SR)), np.exp(-block / (rel * SR))
    g = 0.0
    out = np.empty(nb)
    for pas in range(2 if loop else 1):
        for i, t in enumerate(tgt):
            c = ca if t < g else cr
            g = c * g + (1 - c) * t
            out[i] = g
    gain = db(np.interp(np.arange(n), np.arange(nb) * block + block / 2, out) + makeup)
    return x * (gain if x.ndim == 1 else gain[:, None])


def duck_curve(events, n=N_LOOP, att=0.004, hold=0.03, rel=0.16):
    """Loop-safe gain curve from [(sample, depth_db), ...]; deepest duck wins. Returns linear gain."""
    red = np.zeros(n)
    ka, kh, kr = sec(att), sec(hold), sec(rel)
    u = np.arange(kr) / kr
    shape = np.concatenate([
        0.5 - 0.5 * np.cos(np.pi * np.arange(ka) / max(ka, 1)),
        np.ones(kh),
        0.5 + 0.5 * np.cos(np.pi * u),
    ])
    for at, depth in events:
        idx = (int(at) - ka + np.arange(len(shape))) % n
        red[idx] = np.maximum(red[idx], abs(depth) * shape)
    return db(-red)


# ----------------------------------------------------------------------------
# 7  time-domain tools
# ----------------------------------------------------------------------------
def interp_cubic(x, pos):
    """4-point Hermite read of mono/stereo x at fractional positions (zeros outside)."""
    n = len(x)
    i = np.floor(pos).astype(np.int64)
    u = pos - i
    if x.ndim == 2:
        u = u[:, None]

    def g(k):
        ok = (k >= 0) & (k < n)
        v = x[np.clip(k, 0, n - 1)]
        return v * (ok if x.ndim == 1 else ok[:, None])

    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    c1 = 0.5 * (c - a)
    c2 = a - 2.5 * b + 2 * c - 0.5 * d
    c3 = 0.5 * (d - a) + 1.5 * (b - c)
    return ((c3 * u + c2) * u + c1) * u + b


def varispeed(x, rate):
    """Tape-style speed change. rate = per-output-sample playback speed (1 = normal)."""
    pos = np.concatenate([[0.0], np.cumsum(rate[:-1])])
    return interp_cubic(x, pos)


def resample_pitch(x, semis):
    """Simple one-shot repitch (changes length too)."""
    q = 2.0 ** (semis / 12.0)
    m = int(len(x) / q)
    y = lp(x, 0.45 * SR / q, 6) if q > 1.02 else x
    return interp_cubic(y, np.arange(m) * q)


def pan(x, p=0.0, width=1.0):
    """Equal-power pan for mono (p = -1..1); balance + width for stereo."""
    if x.ndim == 1:
        a = (np.clip(p, -1, 1) + 1) * np.pi / 4
        return np.stack([x * np.cos(a), x * np.sin(a)], 1) * np.sqrt(2) * 0.7071 * np.sqrt(2)
    y = x
    if width != 1.0:
        m, s = 0.5 * (x[:, 0] + x[:, 1]), 0.5 * (x[:, 0] - x[:, 1]) * width
        y = np.stack([m + s, m - s], 1)
    if p:
        y = y * np.array([np.sqrt(min(1, 1 - p)), np.sqrt(min(1, 1 + p))])
    return y


def stereo(x):
    return x if x.ndim == 2 else np.stack([x, x], 1)


def mix_to(out, x, at=0, gain=1.0):
    """Add x into out at sample `at`, clipping at the edges (non-wrapping)."""
    a, b = max(0, at), min(len(out), at + len(x))
    if b > a:
        out[a:b] += gain * x[a - at:b - at]
    return out


def wrap_add(buf, sig, at):
    """Add sig into the LOOP buffer at sample `at`; whatever passes the end comes back at the start."""
    n = len(buf)
    at = int(at) % n
    i, L = 0, len(sig)
    while i < L:
        m = min(L - i, n - at)
        buf[at:at + m] += sig[i:i + m]
        i += m
        at = 0
    return buf


# ----------------------------------------------------------------------------
# 8  spaces
# ----------------------------------------------------------------------------
def _tail(n, t60_pts, gain_pts, r, build=0.0, ch=2):
    """Diffuse stereo tail: noise split into log-frequency bands, each with its own T60 and level."""
    t = np.arange(n) / SR
    m = sfft.next_fast_len(n, real=True)
    f = np.maximum(sfft.rfftfreq(m, 1 / SR), 1.0)
    cen = np.geomspace(45.0, 17000.0, 13)
    lf, lc = np.log2(f), np.log2(cen)
    step = lc[1] - lc[0]
    out = np.zeros((n, ch))
    tf, tv = zip(*t60_pts)
    gf, gv = zip(*gain_pts)
    X = [sfft.rfft(r.standard_normal(m)) for _ in range(ch)]
    for i, c in enumerate(lc):
        w = np.clip(1 - np.abs(lf - c) / step, 0, 1)
        if i == 0:
            w = np.where(lf < c, 1.0, w)
        if i == len(lc) - 1:
            w = np.where(lf > c, 1.0, w)
        w = np.sin(0.5 * np.pi * w)
        T = np.interp(c, np.log2(tf), tv)
        G = db(np.interp(c, np.log2(gf), gv))
        env = np.exp(-6.907755 * t / T) * G
        for k in range(ch):
            out[:, k] += sfft.irfft(X[k] * w, m)[:n] * env
    if build > 0:
        out *= (1 - np.exp(-t / build))[:, None]
    return out


def _early(dims, src, lis, beta, order, n, hf=0.75, spacing=0.5):
    """Image-source early reflections for a shoebox, picked up by a spaced cardioid pair."""
    c = 343.0
    groups = {}
    L, W, H = dims
    rgx = range(-order, order + 1)
    d0 = np.linalg.norm(np.subtract(src, lis))
    for nx in rgx:
        for ny in rgx:
            for nz in rgx:
                cnt = abs(nx) + abs(ny) + abs(nz)
                if cnt == 0 or cnt > order:
                    continue
                px = nx * L + (src[0] if nx % 2 == 0 else L - src[0])
                py = ny * W + (src[1] if ny % 2 == 0 else W - src[1])
                pz = nz * H + (src[2] if nz % 2 == 0 else H - src[2])
                v = np.array([px - lis[0], py - lis[1], pz - lis[2]])
                dist = max(np.linalg.norm(v), 0.3)
                g = beta ** cnt * d0 / dist
                az = np.arctan2(v[1], v[0] if abs(v[0]) > 1e-6 else 1e-6)
                for chn, sgn in ((0, 1), (1, -1)):
                    card = 0.5 + 0.5 * np.cos(az - sgn * np.radians(55))
                    dd = dist - sgn * spacing / 2 * np.sin(az)
                    at = (dd - d0) / c * SR
                    if 1 <= at < n - 2:
                        b = groups.setdefault(cnt, np.zeros((n, 2)))
                        i = int(at)
                        fr = at - i
                        b[i, chn] += g * card * (1 - fr)
                        b[i + 1, chn] += g * card * fr
    out = np.zeros((n, 2))
    for cnt, b in groups.items():
        out += lp(b, max(900.0, 16000.0 * hf ** cnt), 1)
    return out


SPACES = ("hall", "warehouse", "room", "stage", "plate", "lush", "taraf")


@functools.lru_cache(maxsize=None)
def make_ir(name):
    """Stereo impulse responses, unit energy per channel (so send levels are comparable)."""
    r = rng("ir", name, 3)
    if name == "hall":           # huge, dark metal factory hall
        n = sec(3.8)
        ir = _tail(n, [(60, 3.5), (125, 3.3), (250, 3.0), (500, 2.6), (1000, 2.1), (2000, 1.6), (4000, 1.05),
                       (8000, 0.6), (16000, 0.35)],
                   [(60, 2), (250, 1.5), (1000, 0), (3000, -3), (8000, -9), (16000, -16)], r, build=0.030)
        ir = np.concatenate([np.zeros((sec(0.022), 2)), ir])[:n]
        er = _early((44, 23, 11), (18, 9, 2), (27, 12.5, 2.4), 0.86, 4, n, hf=0.72)
        ring = np.zeros((n, 2))  # long tin roof / girders ringing along
        fr = np.sort(r.uniform(170, 2300, 22))
        for k in range(2):
            ring[:, k] = modal(fr * (1 + r.normal(0, 0.002, 22)), r.normal(0, 1, 22) * (300 / fr) ** 0.4,
                               r.uniform(0.7, 1.9, 22), n)
        ir = ir / np.sqrt(np.sum(ir ** 2) / 2) + 0.62 * er / np.sqrt(np.sum(er ** 2) / 2) \
            + 0.22 * ring / np.sqrt(np.sum(ring ** 2) / 2)
    elif name == "warehouse":    # endless: slow bloom and far-away slaps
        n = sec(6.2)
        ir = _tail(n, [(60, 5.6), (250, 5.4), (500, 4.9), (1000, 4.1), (2000, 2.9), (4000, 1.7), (8000, 0.8),
                       (16000, 0.4)],
                   [(60, 2), (300, 1), (1000, -1), (3000, -5), (8000, -14), (16000, -24)], r, build=0.11)
        ir = np.concatenate([np.zeros((sec(0.055), 2)), ir])[:n]
        ir /= np.sqrt(np.sum(ir ** 2) / 2)
        for t0, g, w in ((0.29, 0.40, 0.030), (0.52, 0.33, 0.045), (0.86, 0.26, 0.07), (1.31, 0.18, 0.10)):
            k = sec(w * 4)
            b = np.stack([white(k, r), white(k, r)], 1) * np.hanning(k)[:, None]
            b = lp(b, 1500, 2)
            b *= g / np.sqrt(np.sum(b ** 2) / 2)
            mix_to(ir, b * np.array([1, 0.75] if t0 in (0.29, 0.86) else [0.75, 1]), sec(t0))
    elif name == "room":         # dead, close, intimate
        n = sec(0.42)
        ir = _tail(n, [(60, 0.30), (250, 0.26), (1000, 0.22), (4000, 0.17), (12000, 0.10)],
                   [(60, 0), (1000, 0), (4000, -2), (12000, -8)], r, build=0.004)
        er = _early((4.1, 3.3, 2.5), (1.4, 1.2, 1.2), (2.6, 2.0, 1.3), 0.5, 3, n, hf=0.8, spacing=0.25)
        ir = 0.7 * ir / np.sqrt(np.sum(ir ** 2) / 2) + er / np.sqrt(np.sum(er ** 2) / 2)
    elif name == "stage":        # punchy live drum ambience for NOW
        n = sec(1.0)
        ir = _tail(n, [(60, 0.55), (250, 0.60), (1000, 0.62), (4000, 0.52), (12000, 0.30)],
                   [(60, -5), (250, -1), (1000, 0), (4000, 0), (12000, -6)], r, build=0.008)
        er = _early((15, 11, 5.5), (6, 4, 1.4), (10, 6.2, 1.9), 0.74, 4, n, hf=0.86)
        ir = 0.75 * ir / np.sqrt(np.sum(ir ** 2) / 2) + 0.8 * er / np.sqrt(np.sum(er ** 2) / 2)
    elif name == "plate":        # warm festival plate with an open-air slap
        n = sec(2.4)
        ir = _tail(n, [(60, 1.2), (250, 1.8), (1000, 1.8), (2500, 1.55), (6000, 1.1), (14000, 0.6)],
                   [(60, -10), (200, -2), (1000, 0), (3500, -1.5), (8000, -5), (16000, -12)], r, build=0.003)
        ir = np.concatenate([np.zeros((sec(0.018), 2)), ir])[:n]
        ir /= np.sqrt(np.sum(ir ** 2) / 2)
        for t0, g, side in ((0.117, 0.16, 0), (0.171, 0.13, 1), (0.263, 0.08, 0)):
            k = sec(0.022)
            b = np.stack([white(k, r), white(k, r)], 1) * np.hanning(k)[:, None]
            b = lp(b, 4500, 2)
            b *= g / np.sqrt(np.sum(b ** 2) / 2)
            mix_to(ir, b * np.array([1, 0.45] if side == 0 else [0.45, 1]), sec(t0))
    elif name == "lush":         # the hug: long, warm, glowing
        n = sec(4.0)
        ir = _tail(n, [(60, 2.0), (250, 3.0), (1000, 3.0), (2500, 2.5), (6000, 1.6), (14000, 0.8)],
                   [(60, -8), (200, 0), (1000, 0), (3000, -3), (8000, -8), (16000, -16)], r, build=0.035)
        ir = np.concatenate([np.zeros((sec(0.030), 2)), ir])[:n]
        er = _early((26, 19, 12), (10, 8, 1.6), (17, 10.5, 3.0), 0.75, 3, n, hf=0.8)
        ir = ir / np.sqrt(np.sum(ir ** 2) / 2) + 0.4 * er / np.sqrt(np.sum(er ** 2) / 2)
    elif name == "taraf":        # sympathetic strings tuned to D major pentatonic + G
        n = sec(2.6)
        ir = np.zeros((n, 2))
        tones = ["D3", "A3", "D4", "E4", "F#4", "G4", "A4", "B4", "D5", "E5", "F#5", "A5"]
        for nm in tones:
            for h, a in ((1, 1.0), (2, 0.55), (3, 0.30), (4, 0.16)):
                f = hz(nm) * h * (1 + 0.00006 * h * h)
                for k in range(2):
                    ir[:, k] += modal([f * 2 ** (r.normal(0, 2.0) / 1200)], [a * r.uniform(0.5, 1.1)],
                                      [r.uniform(1.4, 2.4) / (1 + 0.25 * h)], n)
        ir = np.concatenate([np.zeros((sec(0.012), 2)), ir])[:n]
    else:
        raise KeyError(name)
    n = len(ir)
    ir = fade(ir, 0, 0.25 * n / SR)
    ir = ir - ir.mean(0)
    ir = hp(ir, 35, 2)
    return ir / np.sqrt(np.sum(ir ** 2, axis=0, keepdims=True))


def conv(x, ir):
    """Linear stereo convolution (output keeps the tail)."""
    x = stereo(x)
    return np.stack([ss.fftconvolve(x[:, k], ir[:, k]) for k in range(2)], 1)


def circ_conv(x, ir, cross=0.25):
    """Circular (loop-perfect) stereo convolution; `cross` bleeds each side into the other first."""
    n = len(x)
    out = np.empty((n, 2))
    a = 1 - cross
    for k in range(2):
        s = a * x[:, k] + cross * x[:, 1 - k]
        h = np.zeros(n)
        m = min(n, len(ir))
        h[:m] = ir[:m, k]
        out[:, k] = sfft.irfft(sfft.rfft(s) * sfft.rfft(h), n)
    return out


def add_room(x, space, wet_db=-12.0):
    """Print a space onto a one-shot (dry + wet, keeps tail)."""
    x = stereo(x)
    w = conv(x, make_ir(space)) * float(db(wet_db))
    w[:len(x)] += x
    return w


# ----------------------------------------------------------------------------
# 9  Mixer
# ----------------------------------------------------------------------------
class Mixer:
    """Loop-safe bus mixer.

    add(group, stem, signal, at_sample, gain_db, pan, sends={'hall': -12, ...})
      group  = musical region ('then', 'now', ...) so it can be post-processed on its own
      stem   = output stem name
      sends  = reverb send levels in dB relative to the (already gained) dry signal
    """

    def __init__(self, n=N_LOOP):
        self.n = n
        self.b = {}

    def buf(self, group, stem, space="dry"):
        k = (group, stem, space)
        if k not in self.b:
            self.b[k] = np.zeros((self.n, 2), np.float32)
        return self.b[k]

    def add(self, group, stem, sig, at, gain_db=0.0, pan_=0.0, sends=None, width=1.0, dry=True):
        s = pan(np.asarray(sig), pan_, width) * float(db(gain_db))
        if dry:
            wrap_add(self.buf(group, stem), s, at)
        for sp, lv in (sends or {}).items():
            wrap_add(self.buf(group, stem, sp), s * float(db(lv)), at)

    def groups(self):
        return sorted({k[0] for k in self.b})

    def stems(self, group=None):
        return sorted({k[1] for k in self.b if group is None or k[0] == group})

    def render(self, group, stem, pre=None, wet_auto=None):
        """dry + all reverb returns for one (group, stem).
        pre(buf, space) may process the bus before the reverb; wet_auto = {space: gain curve}."""
        out = np.zeros((self.n, 2))
        for (g, s, sp), bf in list(self.b.items()):
            if g != group or s != stem:
                continue
            x = bf.astype(np.float64)
            if pre is not None:
                x = pre(x, sp)
            if sp == "dry":
                out += x
            else:
                w = circ_conv(x, make_ir(sp))
                if wet_auto and sp in wet_auto:
                    w *= wet_auto[sp][:, None]
                out += w
        return out


# ----------------------------------------------------------------------------
# 10  meters
# ----------------------------------------------------------------------------
_K1 = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585]])
_K2 = np.array([[1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621]])


def k_weight(x, loop=False):
    s = np.vstack([_K1, _K2])
    return loop_filt(x, s) if loop else filt(x, s)


def loudness_blocks(x, win=0.4, hop=0.1, loop=False):
    """Block loudness (LUFS per window) and window centre times (s)."""
    y = k_weight(stereo(x), loop)
    p = np.sum(y ** 2, axis=1)
    if loop:
        p = np.concatenate([p, p[:sec(win)]])
    c = np.concatenate([[0.0], np.cumsum(p)])
    w, h = sec(win), sec(hop)
    st = np.arange(0, len(p) - w + 1, h)
    if loop:
        st = st[st < len(x)]
    e = (c[st + w] - c[st]) / w
    return -0.691 + 10 * np.log10(e + 1e-12), (st + w / 2) / SR


def lufs(x, loop=False):
    """BS.1770-4 gated integrated loudness."""
    L, _ = loudness_blocks(x, 0.4, 0.1, loop)
    E = 10 ** ((L + 0.691) / 10)
    a = L > -70
    if not a.any():
        return -120.0
    rel = -0.691 + 10 * np.log10(E[a].mean()) - 10
    b = a & (L > rel)
    return float(-0.691 + 10 * np.log10(E[b].mean()))


def lufs_ungated(x):
    y = k_weight(stereo(x))
    return float(-0.691 + 10 * np.log10(np.mean(np.sum(y ** 2, 1)) + 1e-12))


def true_peak_db(x, k=4):
    x = stereo(x)
    m = 0.0
    step = SR * 4
    for s in range(0, len(x), step):
        seg = x[max(0, s - 256):s + step + 256]
        m = max(m, float(np.max(np.abs(ss.resample_poly(seg, k, 1, axis=0)))))
    return float(todb(m))


def crest_db(x):
    x = stereo(x)
    return float(todb(np.max(np.abs(x))) - 10 * np.log10(np.mean(x ** 2) + 1e-15))


def band_levels(x, edges=(20, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000)):
    """RMS dB in bands (mono sum of powers)."""
    x = stereo(x)
    n = len(x)
    w = np.hanning(n)[:, None]
    P = np.sum(np.abs(sfft.rfft(x * w, axis=0)) ** 2, axis=1)
    f = sfft.rfftfreq(n, 1 / SR)
    tot = np.sum(w ** 2)
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (f >= a) & (f < b)
        out.append(10 * np.log10(2 * P[m].sum() / (n * tot) + 1e-15))
    return np.array(out)


def correlation(x):
    a, b = x[:, 0], x[:, 1]
    d = np.sqrt(np.sum(a * a) * np.sum(b * b))
    return float(np.sum(a * b) / d) if d > 1e-12 else 1.0


def pitch_peak(x, f_guess, cents=70, harmonic=1):
    """Measured frequency near f_guess*harmonic (parabolic FFT peak). Returns (Hz, cents error)."""
    x = x if x.ndim == 1 else x.mean(1)
    n = len(x)
    m = sfft.next_fast_len(max(n * 4, 1 << 18), real=True)
    X = np.abs(sfft.rfft(x * np.hanning(n), m))
    f = f_guess * harmonic
    lo, hi = f * 2 ** (-cents / 1200), f * 2 ** (cents / 1200)
    a, b = int(lo * m / SR), int(np.ceil(hi * m / SR)) + 1
    k = a + int(np.argmax(X[a:b]))
    y0, y1, y2 = np.log(X[k - 1:k + 2] + 1e-20)
    d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-20)
    fm = (k + float(np.clip(d, -1, 1))) * SR / m
    return fm / harmonic, 1200 * np.log2(fm / f)


def onset_env(x, f1=None, hop=48):
    """Rectified log-energy flux at 1 ms resolution (optionally high-passed) for onset checks."""
    m = x if x.ndim == 1 else x.mean(1)
    if f1:
        m = hp(m, f1, 2)
    nb = len(m) // hop
    e = np.sqrt(np.mean(m[:nb * hop].reshape(nb, hop) ** 2, axis=1) + 1e-12)
    return e


# ----------------------------------------------------------------------------
# 11  PNG plots
# ----------------------------------------------------------------------------
def _cmap(v):
    """Perceptual-ish dark -> purple -> orange -> cream map. v in 0..1 -> uint8 rgb."""
    xp = [0, .18, .38, .58, .78, 1.0]
    cr = [4, 38, 122, 214, 252, 255]
    cg = [4, 18, 32, 74, 168, 252]
    cb = [12, 84, 122, 62, 60, 214]
    return np.stack([np.interp(v, xp, c) for c in (cr, cg, cb)], -1).astype(np.uint8)


def spectrogram_png(path, x, t0=0.0, t1=None, width=1800, height=620, fmin=40.0, fmax=16000.0,
                    top_db=None, range_db=78.0, win=4096, marks=(), title="", beats=True):
    """Log-frequency spectrogram (mono sum) with optional [(time_s, label), ...] marks."""
    from PIL import Image, ImageDraw
    m = x if x.ndim == 1 else x.mean(1)
    t1 = len(m) / SR if t1 is None else t1
    a, b = sec(t0), sec(t1)
    seg = m[max(0, a):b]
    hop = max(1, len(seg) // width)
    pad = np.concatenate([np.zeros(win // 2), seg, np.zeros(win)])
    cols = min(width, len(seg) // hop)
    idx = (np.arange(cols) * hop)[:, None] + np.arange(win)[None, :]
    w = np.hanning(win)
    S = np.empty((cols, win // 2 + 1), np.float32)
    for k in range(0, cols, 256):
        S[k:k + 256] = np.abs(np.fft.rfft(pad[idx[k:k + 256]] * w, axis=1)) / (win / 4)
    D = 20 * np.log10(S + 1e-9)
    fr = np.geomspace(fmin, fmax, height)[::-1]
    pos = np.clip(fr * win / SR, 0, win // 2 - 1.001)
    i0 = pos.astype(int)
    u = (pos - i0)[None, :]
    img = D[:, i0] * (1 - u) + D[:, i0 + 1] * u
    top = float(np.percentile(img, 99.9)) if top_db is None else top_db
    v = np.clip((img - (top - range_db)) / range_db, 0, 1).T
    im = Image.fromarray(_cmap(v))
    dr = ImageDraw.Draw(im)
    W = im.size[0]
    for f in (50, 100, 200, 500, 1000, 2000, 5000, 10000):
        if fmin < f < fmax:
            y = int(height * (1 - np.log(f / fmin) / np.log(fmax / fmin)))
            dr.line([(0, y), (6, y)], fill=(200, 200, 200))
            dr.text((8, y - 6), f"{f}", fill=(200, 200, 200))
    if beats:
        bt = np.arange(np.ceil(t0 * 2), t1 * 2 + 0.01)
        for q in bt:
            xx = int((q / 2 - t0) / (t1 - t0) * W)
            dr.line([(xx, 0), (xx, 14 if int(q) % 4 == 0 else 6)], fill=(255, 255, 255))
            if int(q) % 4 == 0 and (t1 - t0) < 70:
                dr.text((xx + 2, 12), str(int(q)), fill=(255, 255, 160))
    for tm, lab in marks:
        if t0 <= tm <= t1:
            xx = int((tm - t0) / (t1 - t0) * W)
            for yy in range(0, height, 6):
                dr.point((xx, yy), fill=(120, 255, 200))
            dr.text((xx + 2, height - 24), lab, fill=(120, 255, 200))
    if title:
        dr.text((40, height - 12), title + f"   top={top:.0f} dB", fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im.save(path)
    return path


def lines_png(path, series, t0, t1, ymin, ymax, width=1800, height=420, marks=(), title=""):
    """Simple line chart: series = [(times, values, (r,g,b), label), ...]"""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (width, height), (14, 14, 20))
    dr = ImageDraw.Draw(im)
    X = lambda t: (np.asarray(t) - t0) / (t1 - t0) * width
    Y = lambda v: height - (np.clip(v, ymin, ymax) - ymin) / (ymax - ymin) * height
    step = 5 if ymax - ymin <= 60 else 10
    for g in np.arange(np.ceil(ymin / step) * step, ymax + 0.1, step):
        dr.line([(0, float(Y(g))), (width, float(Y(g)))], fill=(44, 44, 58))
        dr.text((4, float(Y(g)) - 11), f"{g:.0f}", fill=(150, 150, 170))
    for tm, lab in marks:
        if t0 <= tm <= t1:
            xx = float(X(tm))
            dr.line([(xx, 0), (xx, height)], fill=(60, 90, 90))
            dr.text((xx + 2, 2), lab, fill=(120, 255, 200))
    for k, (t, v, col, lab) in enumerate(series):
        pts = list(zip(X(t).tolist(), Y(v).tolist()))
        if len(pts) > 1:
            dr.line(pts, fill=col, width=2)
        dr.text((width - 190, 6 + 14 * k), lab, fill=col)
    if title:
        dr.text((40, height - 14), title, fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im.save(path)
    return path


def wave_png(path, x, t0, t1, width=1800, height=300, marks=(), title=""):
    """Peak-envelope waveform view (mono sum)."""
    from PIL import Image, ImageDraw
    m = x if x.ndim == 1 else x.mean(1)
    seg = m[sec(t0):sec(t1)]
    im = Image.new("RGB", (width, height), (14, 14, 20))
    dr = ImageDraw.Draw(im)
    k = max(1, len(seg) // width)
    cols = min(width, len(seg) // k)
    q = seg[:cols * k].reshape(cols, k)
    hi, lo = q.max(1), q.min(1)
    pk = max(1e-9, float(np.max(np.abs(seg))))
    for i in range(cols):
        dr.line([(i, height / 2 * (1 - hi[i] / pk)), (i, height / 2 * (1 - lo[i] / pk))], fill=(250, 170, 70))
    for tm, lab in marks:
        if t0 <= tm <= t1:
            xx = (tm - t0) / (t1 - t0) * width
            dr.line([(xx, 0), (xx, height)], fill=(80, 200, 160))
            dr.text((xx + 2, 2), lab, fill=(120, 255, 200))
    dr.text((8, height - 14), f"{title}  peak={pk:.3f}", fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im.save(path)
    return path


if __name__ == "__main__":
    # quick self-test
    for m_, want in (("A4", 440.0), ("D4", 293.665), ("Bb3", 233.082)):
        assert abs(hz(m_) - want) < 0.01
    for nm in ("D3", "A3", "D4", "A4", "D5", "A5"):
        f0 = hz(nm)
        y = ks(f0, SR * 2, pluck_exc(f0, rng(nm)), t60=3.0, damp=0.2, stiff=0.0)
        y2 = ks(f0, SR * 2, pluck_exc(f0, rng(nm)), t60=3.0, damp=0.2, stiff=0.25, stages=2)
        print(nm, "KS cents", round(pitch_peak(y[2000:], f0)[1], 2), " stiff", round(pitch_peak(y2[2000:], f0)[1], 2))
    for s in SPACES:
        ir_ = make_ir(s)
        e = np.cumsum((ir_ ** 2).sum(1)[::-1])[::-1]
        e = 10 * np.log10(e / e[0] + 1e-12)
        t5, t35 = np.argmax(e < -5) / SR, np.argmax(e < -35) / SR
        print(f"{s:10s} len {len(ir_)/SR:.2f}s  T60(broadband, from -5..-35) {2*(t35-t5):.2f}s  corr {correlation(ir_):+.2f}")
