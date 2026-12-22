#!/usr/bin/env python3
"""Cut the game sounds from public-domain (CC0) recordings:  python sounds.py [OUTDIR]     needs ffmpeg, numpy, scipy

The engine is a Mercedes 190E 2.3-16 on a dynamometer, one microphone in the engine bay and one behind the exhaust.
Its four cylinders fire twice per turn, the six of the E 320 three times, so a recording at n rpm is used for 2/3 n.
Every loop is cut to whole firing cycles and cross-faded, so that it runs on without a click.
"""
import os, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, resample_poly, sosfiltfilt

SR, OUT = 48000, 32000
CACHE = os.path.join(tempfile.gettempdir(), 'w124-sounds')
USER = {'156': 1277206, '162': 1277206, '874': 10594370}      # Freesound: Chippy569, Mihacappy


def get(i):
    os.makedirs(CACHE, exist_ok=True); f = f'{CACHE}/{i}.mp3'
    if not os.path.exists(f):
        subprocess.run(['curl', '-fsS', '-A', 'Mozilla/5.0', '-o', f, f'https://cdn.freesound.org/previews/{i[:3]}/{i}_{USER[i[:3]]}-hq.mp3'], check=True)
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(b, 'f4').astype(float)


def high(x, f=28): return sosfiltfilt(butter(2, f, 'highpass', fs=SR, output='sos'), x)
def rms(x): return np.sqrt((x ** 2).mean())
def cut(x, a, b, fin=.002, fout=.02):
    y = x[int(a * SR):int(b * SR)].copy(); i, o = int(fin * SR), int(fout * SR)
    y[:i] *= np.linspace(0, 1, i); y[-o:] *= np.linspace(1, 0, o) ** 2
    return y


def mix(bay, exhaust, k=1.):
    """Both microphones ran together, so they add up sample by sample; k weighs the exhaust."""
    a, b = high(get(bay)), high(get(exhaust)); n = min(len(a), len(b)); a, b = a[:n], b[:n]
    return a / rms(a) + k * b / rms(b)


def loop(x, lo, hi, fade=.08):
    """Longest piece between lo and hi seconds whose end runs into its own beginning."""
    n, best = int(fade * SR), (-2, 0, 0)
    for s in range(0, len(x) - int(lo * SR) - n, max(1, (len(x) - int(lo * SR) - n) // 6)):
        head = x[s:s + n]; tail = x[s + int(lo * SR):min(len(x), s + int(hi * SR) + n)]
        if len(tail) <= n: break
        c = np.correlate(tail, head, 'valid'); e = np.convolve(tail ** 2, np.ones(n), 'valid')
        c = c / np.sqrt(e * (head ** 2).sum()); i = int(np.argmax(c + 1e-7 * np.arange(len(c))))
        if c[i] > best[0]: best = (c[i], s, int(lo * SR) + i)
    q, s, L = best; w = np.linspace(0, 1, n); y = x[s:s + L].copy()
    y[:n] = (x[s:s + n] * w + x[s + L:s + L + n] * (1 - w)) / np.sqrt(w ** 2 + (1 - w) ** 2 + 2 * w * (1 - w) * max(q, 0))      # even level for any likeness
    return y, q


def save(d, name, x, peak, ring=False):
    """ring: resample a loop as a circle, so that its seam stays closed."""
    if ring:
        n = int(round(len(x) * OUT / SR)); X = np.fft.rfft(x); y = np.fft.irfft(X[:n // 2 + 1] * n / len(x), n)
    else: y = resample_poly(x, 2, 3)
    y = np.tanh(y / np.abs(y).max() * 1.0) / np.tanh(1.) * peak
    wavfile.write(f'{d}/{name}.wav', OUT, np.round(y * 32767).astype('i2')); return y


def main(d):
    os.makedirs(d, exist_ok=True)
    log = []
    for nm, bay, ex, k, lo, hi, pk in (('engine_idle', '162516', '162515', 1.1, 3.4, 4.6, .55), ('engine_mid', '162519', '162518', .9, 2., 2.8, .6), ('engine_mid_load', '162510', '162509', 1., 2., 2.8, .7),
                                       ('engine_high', '162522', '162521', .8, 1.1, 1.7, .7), ('engine_high_load', '162513', '162512', .8, 1., 1.45, .8)):
        x, q = loop(mix(bay, ex, k), lo, hi); y = save(d, nm, x, pk, True); log.append((nm, len(y) / OUT, f'seam match {q:.2f}'))
    s = mix('162523', '162528', 1.)                                # one take: pump, starter, catch, idle, switched off
    save(d, 'engine_start', cut(s, 1.225, 5.2, .003, 1.0), .85); save(d, 'engine_stop', cut(s, 6.86, 8.1, .06, .25), .4)
    knob, lever, win = (high(get(i), 90) for i in ('156167', '156142', '156144'))
    def hit(x, near, a=.01, b=.16):                                # a click: from just before its peak
        c = int(near * SR); w = x[max(0, c - SR // 4):c + SR // 4]; p = (max(0, c - SR // 4) + np.argmax(np.abs(w))) / SR
        return cut(x, max(0, p - a), p + b, .004, .06)
    save(d, 'switch_light', hit(knob, 27.6), .6); save(d, 'switch_key', hit(knob, 21.0, .01, .14), .55)
    save(d, 'switch_lever', hit(lever, 10.1, .03, .15), .6); save(d, 'switch_lever_back', hit(lever, 21.94, .03, .15), .5)
    save(d, 'switch_button', hit(win, 8, .01, .12), .5)
    for nm, i in (('relay_on', '874249'), ('relay_off', '874248')):
        x = high(get(i), 150); save(d, nm, cut(np.r_[np.zeros(48), x, np.zeros(480)], 0, (len(x) + 528) / SR, .001, .006), .6)
    h = high(get('162541'), 120); x, q = loop(cut(h, 10.24, 10.46, .001, .001), .09, .16, .02); save(d, 'horn', x, .6, True); log.append(('horn', len(x) / SR, f'seam match {q:.2f}'))
    for l in log: print('%-18s %.2f s  %s' % l)
    print(f'{sum(os.path.getsize(f"{d}/{f}") for f in os.listdir(d) if f.endswith(".wav")) / 1e6:.2f} MB')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sounds'))
