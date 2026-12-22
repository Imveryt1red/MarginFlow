"""The engine's own voices for the game: loops for a few engine speeds, made from the same public-domain recordings as sounds.py.

The recorded engine is a Mercedes 190E 2.3-16 on a dynamometer: four cylinders, two firings per turn.  Pitched so that its firings come as
often as those of the engine wanted it serves for the six (three per turn); the V8 has two such banks, half a beat apart.  A loop pitched
that far would sound like a toy, so its spectrum is bent back to what the recordings show at that firing rate.
"""
import sys
import numpy as np
from scipy.signal import butter, sosfiltfilt

import sounds as raw
from . import bank

SR = raw.SR
#           firing Hz, engine bay, exhaust
IDLE, OVERRUN, PULL = (33.85, '162516', '162515'), [(33.85, '162516', '162515'), (81.05, '162519', '162518'), (209.7, '162522', '162521')], [(42.85, '162507', '162506'), (85.2, '162510', '162509'), (206.9, '162513', '162512')]
VOICES = {                                                       # firings per turn, banks, idle, speeds of the loops, strength of the uneven orders between the firings
    'r4': (2, 1, 690, (720, 1150, 1750, 2600, 3700, 5000, 6200), 1.), 'r6': (3, 1, 690, (720, 1150, 1700, 2500, 3500, 4700, 6200), .45), 'v8': (2, 2, 650, (680, 1100, 1700, 2500, 3600, 4900, 6100), .8)}
BANDS = np.geomspace(25, 20000, 90)


def envelope(x, f):
    """Level over frequency (dB at BANDS), too coarse to show the single firing harmonics."""
    n = 1 << 14; w = np.hanning(n); P = np.mean([np.abs(np.fft.rfft(x[i:i + n] * w)) ** 2 for i in range(0, len(x) - n, n // 4)], 0); F = np.fft.rfftfreq(n, 1 / SR); C = np.r_[0, np.cumsum(P)]
    half = np.maximum(BANDS * .13, f * .75); lo, hi = (np.interp(np.clip(BANDS + s * half, 0, SR / 2), F, np.arange(len(F))) for s in (-1, 1)); at = lambda q: np.interp(q, np.arange(len(C)), C)
    return 10 * np.log10((at(hi + 1) - at(lo)) / (hi + 1 - lo) + 1e-12)


def stretch(x, r):
    """The same sound r times as fast."""
    if r > 1: x = sosfiltfilt(butter(8, min(.99, .97 / r), output='sos'), x)
    t = np.arange(0, len(x) - 4, r); i = t.astype(int); u = t - i; a, b, c, d = (x[i + k] for k in range(4)); i0 = b; m0, m1 = (c - a) / 2, (d - b) / 2          # cubic: enough at this oversampling
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * i0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (-2 * u ** 3 + 3 * u ** 2) * c + (u ** 3 - u ** 2) * m1)


def bend(x, have, want, limit=16.):
    """Filter from one envelope to the other; levels above, below and as a whole stay out of it."""
    g = want - have; k = (BANDS > 60) & (BANDS < 9000); g = np.clip(g - g[k].mean(), -limit, limit); X = np.fft.rfft(x); F = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * 10 ** (np.interp(F, BANDS, g) / 20), len(x))


def grow(x, f, seconds, rng):
    """A longer loop from a short steady recording: pieces from random places, each set on where the engine is in the same part of its cycle."""
    n, piece, cyc = int(.05 * SR), int(.55 * SR), int(4 * SR / f); w = np.sin(np.linspace(0, np.pi / 2, n)) ** 2; total = int(round(seconds * f / 4) * 4 * SR / f)
    y = x[:piece].copy() if len(x) < 2 * piece else x[(s := rng.integers(0, len(x) - piece)):s + piece].copy()

    def join(tail, room):                                       # best place in x to go on from this tail
        s = rng.integers(0, max(1, room - cyc)); c = np.correlate(x[s:s + cyc + n], tail, 'valid'); e = np.sqrt(np.convolve(x[s:s + cyc + n] ** 2, np.ones(n), 'valid')); q = c / e; j = int(np.argmax(q)); return s + j, q[j] / np.sqrt((tail ** 2).sum())
    Q = []
    while len(y) < total + n:
        s, q = max((join(y[-n:], len(x) - piece - n) for _ in range(4)), key=lambda a: a[1]); Q.append(q); y = np.r_[y[:-n], y[-n:] * (1 - w) + x[s:s + n] * w, x[s + n:s + piece]]
    best = max(range(max(piece, total - cyc), min(len(y) - n, total + cyc)), key=lambda e: np.dot(y[e:e + n], y[:n]) / np.sqrt((y[e:e + n] ** 2).sum()))
    z = y[:best].copy(); z[:n] = y[best:best + n] * (1 - w) + z[:n] * w; return z, float(np.mean(Q))


def orders(x, f, keep):
    """Weaken what lies between the firing harmonics (the four cylinders' own unevenness)."""
    if keep == 1: return x
    X = np.fft.rfft(x); F = np.fft.rfftfreq(len(x), 1 / SR); d = np.abs(F / f - np.round(F / f)); g = np.where((d > .16) & (F > f / 5) & (F < 12 * f), keep, 1.); m = max(3, len(x) // 48000 * 2 + 1); return np.fft.irfft(X * np.convolve(g, np.ones(m) / m, 'same'), len(x))


def loud(x):
    """Level as heard: the ear's weighting curve over the spectrum."""
    F = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1.) ** 2; A = 1.2589 * 12194 ** 2 * F ** 2 / ((F + 20.6 ** 2) * np.sqrt((F + 107.7 ** 2) * (F + 737.9 ** 2)) * (F + 12194 ** 2)); return np.sqrt((np.fft.irfft(np.fft.rfft(x) * A, len(x)) ** 2).mean())


def rate(x, near):
    """Exact firing rate of a steady recording."""
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)), 4 * len(x))); f = np.arange(near * .97, near * 1.03, .01); return f[np.argmax(sum(np.log(np.interp(f * h * 4 * len(x) / SR, np.arange(len(X)), X) + 1e-9) for h in range(1, 9)))]


def loops(voice, seconds=3.2):
    """{(place, load, speed): (loop, speed it was made for, how well the pieces fit)}"""
    fires, banks, _, speeds, uneven = VOICES[voice]; out = {}; rng = np.random.default_rng(124)
    for load, takes in (('off', OVERRUN), ('on', PULL)):
        for place, col in (('engine', 1), ('exhaust', 2)):
            T = []
            for t in takes:
                x = raw.high(raw.get(t[col]), 24); x = x[SR // 10:-SR // 10]; f = rate(x, t[0]); T.append((f, x, envelope(x, f)))
            lf = np.log([t[0] for t in T])
            for v in speeds:
                f = v / 60 * fires; k = int(np.argmin(np.abs(lf - np.log(f)))); f0, x, e = T[k]; r = f / f0; y = stretch(x, r); want = np.array([np.interp(np.log(f), lf, [t[2][b] - t[2].mean() for t in T]) for b in range(len(BANDS))])
                z, q = grow(bend(y, envelope(y, f), want), f, seconds, rng); z = orders(z, f, uneven)
                if banks == 2:                                  # the other bank, half a firing later: every second harmonic grows, the others stay as the V8's rumble
                    X = np.fft.rfft(z); F = np.fft.rfftfreq(len(z), 1 / SR); z = np.fft.irfft(X * (1 + .74 / (1 + (F / 1500) ** 4) * np.exp(-1j * np.pi * F / f)), len(z))
                out[place, load, v] = (z / loud(z) ** .7 / raw.rms(z) ** .3 * .05, v, q)
    return out


def clips():
    """Start (starter, catch, first idle), switching off, and a start that fails."""
    s = raw.mix('162523', '162528', 1.); start = raw.cut(s, 1.225, 4.1, .003, 1.1); stop = raw.cut(s, 6.80, 8.1, .06, .3); a, b, n = int(1.36 * SR), int(1.86 * SR), int(.04 * SR); w = np.linspace(0, 1, n); bad = s[int(1.225 * SR):b + n].copy()
    for _ in range(3): bad = np.r_[bad[:-n], bad[-n:] * (1 - w) + s[a:a + n] * w, s[a + n:b + n]]
    k = len(bad) - int(.35 * SR); slow = stretch(np.r_[bad[k:], np.zeros(8)], .8); bad = np.r_[bad[:k], slow * np.linspace(1, 0, len(slow)) ** 1.5]; k = loud(start[int(1.8 * SR):]); return {n: x / k * .05 * v for n, x, v in (('start', start, .56), ('stop', stop, 1.), ('bad', bad, .56))}


# ---- what the events do with them (the banks are written from the same tables; curves: value, dB)
# The levels are those of the games' own engines (measured, weighted for the ear): idle -36 dB, coasting -30, full load -20 at low and -15 at high revs.
TOP, RATE = 7000., 32000
RUN = 1.9, 2.                                                    # s: the event's timeline rests here while the engine runs
FADE = [(.62, -80.), (1.5, 0.), (RUN[1], 0.), (RUN[1] + .3, -80.)]          # the loops come in under the start and go when the engine is switched off
TRACKS = {'engine': {'on': dict(load=[(0., -80.), (.12, -80.), (.45, -3.), (1., 0.)], rpm=[(0., 2.), (800., 6.), (2000., 9.), (4000., 11.), (6500., 12.)]),
                     'off': dict(load=[(0., -2.), (.05, 0.), (.28, -2.), (.58, -80.)], rpm=[(0., -11.), (700., -8.), (1500., -4.), (3000., -3.), (6500., 1.)])},
          'exhaust': {'on': dict(load=[(0., -80.), (.12, -80.), (.45, -4.), (1., 0.)], rpm=[(0., 2.), (800., 5.), (2000., 8.), (4000., 10.5), (6500., 12.)]),
                      'off': dict(load=[(0., -2.), (.05, 0.), (.28, -2.), (.58, -80.)], rpm=[(0., -16.), (700., -13.), (1500., -9.), (3000., -7.), (6500., -3.)])}}


def spans(speeds):
    """For each loop: where it fades in and where it fades out."""
    m = [np.sqrt(a * b) for a, b in zip(speeds, speeds[1:])]; z = [(round(c * .9), round(c * 1.1)) for c in m]; return [(z[i - 1] if i else None, z[i] if i < len(m) else None) for i in range(len(speeds))]


def drive(voice, L, C, rpm, load, on):
    """What one would hear on such a drive: a plain model of the events, to listen to without the game.  rpm, load per sample; on: (start, stop) in seconds."""
    n = len(rpm); out = np.zeros(n); t = np.arange(n) / SR; speeds = VOICES[voice][3]; X, Y = zip(*bank.FADER); amp = lambda c, x: 10 ** (np.interp(np.interp(x, [q for q, _ in c], [bank.fader(d) for _, d in c]), X, Y) / 20)
    gate = amp([(on[0] + a, d) for a, d in FADE[:2]] + [(on[1] + a - RUN[1], d) for a, d in FADE[2:]], t)
    for place, k in (('engine', .8), ('exhaust', 1.)):
        for l, c in TRACKS[place].items():
            for v, (i, o) in zip(speeds, spans(speeds)):
                z = L[place, l, v][0]; ph = np.cumsum(rpm / v) % len(z); a = np.arange(len(z) + 1); g = np.ones(n)
                if i: g *= np.sin(np.clip((rpm - i[0]) / (i[1] - i[0]), 0, 1) * np.pi / 2)
                if o: g *= np.cos(np.clip((rpm - o[0]) / (o[1] - o[0]), 0, 1) * np.pi / 2)
                m = g > 0; out[m] += (k * g * amp(c['load'], load) * amp(c['rpm'], rpm) * gate)[m] * np.interp(ph[m], a, np.r_[z, z[0]])
    for x, at in ((C['start'], on[0]), (C['stop'], on[1])): i = int(at * SR); e = min(n, i + len(x)); out[i:e] += x[:e - i]
    return out


# ---- the banks
def fit(x):
    """At the banks' rate, as loud as 16 bits hold: (sound, dB to turn it down again)."""
    n = int(round(len(x) * RATE / SR)); y = np.fft.irfft(np.fft.rfft(x)[:n // 2 + 1], n) * n / len(x); k = np.abs(y).max() / .97; return y / k, 20 * np.log10(k)


def engine(voice, L, C):
    """The bank of one engine: events engine, exhaust and start_bad, as the games ask for them."""
    B = bank.Bank(f'w124_{voice}', RATE); speeds = VOICES[voice][3]; clip = {}
    for n, x in C.items(): y, db = fit(np.r_[x, np.zeros(-len(x) % (SR // 1000))]); B.sound(n, y); clip[n] = db, len(y) / RATE
    for place, more in (('engine', [('play', 0., 1., 1.), ('brake', 0., 1., 0.)]), ('exhaust', [('play', 0., 1., 1.)])):
        T = []
        for l, c in TRACKS[place].items():
            loops = []
            for v, (i, o) in zip(speeds, spans(speeds)):
                z = L[place, l, v][0]; y, db = fit(z); n = f'{place}_{l}_{v}'; B.sound(n, y); loops.append((n, v * (len(z) / SR) / (len(y) / RATE), (i[0] if i else 0., o[1] if o else TOP), i, o, db))
            T.append(dict(name=l, auto={'load': c['load'], 'rpm': c['rpm'], 'time': FADE}, loops=loops, by='rpm'))
        ends = RUN[1] + clip['stop'][1]
        B.event(f'engine/{place}', place, near=5., far=300. if place == 'engine' else 400., params=more + [('rpm', 0., TOP, 0.), ('load', 0., 1., 0.)], run=RUN, end=ends + .3,
                tracks=T + ([dict(name='start and stop')] if place == 'engine' else []),
                clips=[dict(track='start and stop', sound='start', at=0., until=RUN[0], fade_out=.6, db=clip['start'][0]), dict(track='start and stop', sound='stop', at=RUN[1], until=ends, db=clip['stop'][0])] if place == 'engine' else [])
    B.event('engine/start_bad', 'engine', tracks=[dict(name='start')], clips=[dict(track='start', sound='bad', at=0., until=clip['bad'][1], db=clip['bad'][0])]); return B


def banks(folder, voices=VOICES):
    """Write folder/w124_*.bank and the lists of ids beside them."""
    import os
    os.makedirs(folder, exist_ok=True); C = clips()
    for v in voices:
        B = engine(v, loops(v, 2.4), C)
        for end, data in (('bank', B.bytes()), ('bank.guids', B.guids().encode())):
            with open(f'{folder}/{B.name}.{end}', 'wb') as f: f.write(data)


def write(path, x):
    """For listening."""
    from scipy.io import wavfile
    wavfile.write(path, SR, np.round(np.clip(x, -1, 1) * 32767).astype('i2'))


def trip(voice):
    """Start, idle, a blip, away through three gears, overrun, stop: (rpm, load, (on, off))."""
    idle = VOICES[voice][2]; P = [(0, 200, 0), (.7, 300, 0), (1.3, 1300, .1), (2.6, idle, 0), (5, idle, 0), (5.4, 3200, .7), (5.8, 3000, 0), (7.2, idle, 0), (8, idle, 0), (8.5, 1500, .8), (11.5, 5600, 1), (11.9, 3900, .3), (12.1, 3900, 1), (15.5, 5900, 1), (15.9, 4000, .3), (16.1, 4000, .9), (19, 5000, .9), (19.3, 5000, 0), (24, 1500, 0), (25, idle, 0), (28, idle, 0), (28.6, 0, 0), (30, 0, 0)]
    t = np.arange(30 * SR) / SR; q = np.array(P, float).T; s = lambda x, w: np.convolve(np.pad(x, w, 'edge'), np.ones(2 * w + 1) / (2 * w + 1), 'valid'); return s(np.interp(t, q[0], q[1]), 3000), s(np.interp(t, q[0], q[2]), 1200), (0., 28.)


if __name__ == '__main__':
    C = clips()
    for v in sys.argv[2:] or VOICES:
        L = loops(v); y = drive(v, L, C, *trip(v)); print(v, 'level', round(float(np.sqrt((y ** 2).mean())), 3), 'peak', round(float(np.abs(y).max()), 2)); write(f'{sys.argv[1]}/{v}.wav', y / np.abs(y).max() * .9)
