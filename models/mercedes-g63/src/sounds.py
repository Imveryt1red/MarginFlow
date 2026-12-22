# Cuts the sounds of the page out of real recordings. Nothing is synthesised here: the script only selects, aligns, joins and equalises.
#   python sounds.py folder-for-originals     (needs numpy, scipy, duckdb, ffmpeg; the originals are fetched once)
# Result: ../viewer/snd/*.mp3 and ../viewer/takes.js (what is where, at which engine speed, who recorded it)
import json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'viewer', 'snd'); SR = 48000
SET = 'https://huggingface.co/datasets/benjamin-paine/freesound-laion-640k/resolve/main/data/'
# name: (id on freesound.org, file of the open data set, row, author, licence, title, what it is for)
SRC = {
    'amg': (505321, 'train-00311-of-01352', 180, 'marcelweiss', 'CC0', 'S63 AMG V8 Engine Revs', 'газ в студии'),
    'aston': (547057, 'train-00630-of-01352', 283, 'lmartins', 'CC BY 4.0', 'Aston Martin V8 Vantage start-up', 'запуск'),
    'astonoff': (113180, 'train-00847-of-01352', 30, 'victormalloy', 'CC0', 'Aston Exhaust 2', 'остановка'),
    'jagidle': (113201, 'train-00140-of-01352', 33, 'victormalloy', 'CC0', 'Jaguar XK idle 2', 'холостой ход'),
    'jaghold': (113203, 'train-01236-of-01352', 240, 'victormalloy', 'CC0', 'Jaguar XK revs and idle', 'мотор в поездке'),
    'jagrevs': (113204, 'train-00154-of-01352', 72, 'victormalloy', 'CC0', 'Jaguar XK revs', 'мотор в поездке'),
    'pops': (457733, 'train-01000-of-01352', 168, 'Jonas_Jocys', 'CC BY 4.0', 'Audi R8 Idling Reving Backfire', 'хлопки выхлопа'),
    'door': (162531, 'train-00341-of-01352', 295, 'Chippy569', 'CC0', '58FrontDoorNTG2 (Mercedes-Benz 190E 16V)', 'двери'),
    'hatch': (619247, 'train-00273-of-01352', 198, 'nuncaconoci', 'CC0', 'SUV Hatch Open-Close', 'багажник'),
    'lock': (609175, 'train-00496-of-01352', 8, 'klankbeeld', 'CC BY 4.0', 'car lock close', 'замок'),
    'relay': (484420, 'train-00345-of-01352', 34, 'Dr. Macak', 'CC0', 'Blinkr', 'реле поворотников'),
    'cone': (556263, 'train-01080-of-01352', 313, 'Nox_Sound', 'CC0', 'Foley Object Container Drop', 'конусы'),
    'bump': (489431, 'test-00009-of-00123', 65, 'acarney2019', 'CC0', 'Driving', 'удар'),
    'skid': (481668, 'train-00062-of-01352', 234, 'craigsmith', 'CC0', 'R03-19-Old Auto Tire Skid', 'визг шин'),
    'road': (612011, 'train-01058-of-01352', 63, 'klankbeeld', 'CC BY 4.0', 'inside car 90 km asphalt', 'шум дороги'),
    'wind': (404978, 'train-01123-of-01352', 51, 'kyles', 'CC0', 'auto truck van int driving high speed highway window open', 'ветер'),
}

def fetch(folder):
    os.makedirs(folder, exist_ok=True)
    def one(kv):
        n, (i, f, row, *_) = kv; wav = os.path.join(folder, f'{i}.wav')
        if not os.path.exists(wav):
            import duckdb
            c = duckdb.connect(); c.execute('install httpfs; load httpfs'); b = c.execute(f"select audio.bytes from read_parquet('{SET}{f}.parquet', file_row_number=true) where file_row_number={row}").fetchone()[0]
            raw = os.path.join(folder, f'{i}.src'); open(raw, 'wb').write(b); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', wav], check=True)
        return n, wavfile.read(wav)[1] / 32768.
    with ThreadPoolExecutor(4) as ex: return dict(ex.map(one, SRC.items()))

# ---------- engine speed: the firing line of a V8 is rpm / 15 Hz and is the strongest line of these recordings ----------
def ridge(x, s, anchors, width, hop=.01):
    D = 24; y = signal.resample_poly(x, 1, D); fs = SR / D; T = np.arange(0, len(x) / SR, hop); G = np.exp(np.arange(np.log(30), np.log(470), .006)); C = np.zeros((len(T), len(G))); N = 8192; f = np.fft.rfftfreq(N, 1 / fs)
    for win in (.07, .13, .24):
        n = int(win * fs); w = np.hanning(n); Y = np.pad(y, n)
        for i, t in enumerate(T):
            X = 20 * np.log10(np.abs(np.fft.rfft(Y[int(t * fs) + n - n // 2:][:n] * w, N)) + 1e-6); X -= np.percentile(X[(f > 25) & (f < 500)], 60); g = lambda q: np.interp(q, f, X)
            C[i] += np.clip(g(G), -10, 35) + .35 * np.clip(g(G * 2), -10, 25) + .25 * np.clip(g(G * 1.25), -10, 25) + .25 * np.clip(g(G * .75), -10, 25)
    pen = np.abs(np.log(G)[None] - np.interp(T, [a[0] - s for a in anchors], [np.log(a[1] / 15) for a in anchors])[:, None]); C -= 250 * np.maximum(0, pen - width) + 20 * pen
    J = 7; P = C[0].copy(); B = []; idx0 = np.arange(len(G))
    for i in range(1, len(T)):
        best = np.full(len(G), -1e9); arg = np.zeros(len(G), int)
        for z in range(-J, J + 1):
            idx = idx0 - z; ok = (idx >= 0) & (idx < len(G)); v = np.full(len(G), -1e9); v[ok] = P[idx[ok]] - 1.6 * abs(z); q = v > best; best[q] = v[q]; arg[q] = idx[q]
        P = best + C[i]; B.append(arg)
    p = [int(P.argmax())]
    for a in B[::-1]: p.append(int(a[p[-1]]))
    return T + s, np.exp(ndimage.gaussian_filter1d(np.log(G[np.array(p[::-1])]), 1.5)) * 15

class Take:                                                                     # a stretch of a recording with known engine speed
    def __init__(self, x, s, d, anchors, width):
        self.x, self.t, self.rpm = x, *ridge(x[int(s * SR):int((s + d) * SR)], s, anchors, width); self.slope = np.gradient(ndimage.gaussian_filter1d(np.log(self.rpm), 4), self.t)
    def phase(self, a, b):                                                      # number of firings since the start, for every sample of a..b
        pad = .06; i0 = max(0, int((a - pad) * SR)); x = self.x[i0:int((b + pad) * SR)]; tt = i0 / SR + np.arange(len(x)) / SR; f = np.interp(tt, self.t, self.rpm) / 15
        ph = np.cumsum(f) / SR; z = x * np.exp(-2j * np.pi * ph); fc = np.clip(f.mean() / 8 * .4, 2.2, 12); z = signal.sosfiltfilt(signal.butter(2, fc, fs=SR, output='sos'), z)
        ph = ph + np.unwrap(np.angle(z)) / (2 * np.pi); return x, tt, np.maximum.accumulate(ph)
    def grain(self, a, b, rpm):                                                 # a..b seconds, replayed at a constant speed; starts at a firing
        x, tt, ph = self.phase(a, b); q0 = np.ceil(np.interp(a, tt, ph)); q1 = np.floor(np.interp(b, tt, ph)); n = int(q1 - q0)
        if n < 6: return None
        P = SR * 15 / rpm; want = q0 + np.arange(int(n * P)) / P; at = np.interp(want, ph + np.arange(len(ph)) * 1e-12, np.arange(len(x)) * 8.); up = signal.resample_poly(x, 8, 1); y = np.interp(at, np.arange(len(up)), up)
        w = int(5 * 8 * P) | 1; e = np.sqrt(ndimage.uniform_filter1d(y ** 2, w, mode='nearest') + 1e-12); return y / e                       # even level inside the grain
    def pick(self, lo, hi, kind, a=-1, b=1e9, least=.09):                       # all stretches with the speed inside lo..hi
        ok = (self.rpm > lo) & (self.rpm < hi) & (self.t >= a) & (self.t <= b) & {'fall': self.slope < -.22, 'held': np.abs(self.slope) < .75, 'rise': self.slope > .3, 'any': self.slope > -99}[kind]
        lab, n = ndimage.label(ok); return [(self.t[s[0]][0], self.t[s[0]][-1]) for s in ndimage.find_objects(lab) if np.ptp(self.t[s[0]]) > least]

def join(grains, rpm, dur, seed):                                               # grains follow one another firing to firing, the best fitting piece is chosen every time
    P = SR * 15 / rpm; cyc = 8 * P; M = max(4, round(dur * SR / cyc)); L = int(round(M * cyc)); ov = int(np.clip(cyc, .03 * SR, .07 * SR)); best = None
    for tr in range(40):
        r = np.random.default_rng(seed * 100 + tr); out = np.zeros(L + 3 * SR); used = np.zeros(len(grains)); pos = 0; q = []; g = grains[r.integers(len(grains))]; k = 0; first = True; last = -1
        while pos < L + ov:
            if not first:
                cand = []; ref = out[pos:pos + ov]
                for gi, h in enumerate(grains):
                    room = int((len(h) - ov * 2.2) / P)
                    if room < 1: continue
                    for s in r.permutation(room)[:14]:
                        o = int(round(s * P)); seg = h[o:o + ov]; c = float(ref @ seg / np.sqrt((ref @ ref) * (seg @ seg) + 1e-12)); e = h[o + L - pos:o + L - pos + ov] if .1 * SR < L - pos < .5 * SR else None; end = float(out[:ov] @ e / np.sqrt((out[:ov] @ out[:ov]) * (e @ e) + 1e-12)) if e is not None and len(e) == ov else None; cand.append((c + (0 if end is None else end) - .16 * used[gi] - (.25 if gi == last and len(grains) > 2 else 0) + .05 * r.random(), c, gi, o, end is not None))
                _, c, gi, k, closing = max(cand); q.append(c); g = grains[gi]; used[gi] += 1; last = gi
            n = int(round(r.uniform(.22, .5) * SR / P) * P) if first or not closing else L - pos + ov; piece = g[k:k + n + ov]
            if len(piece) < ov * 2: piece = g[k:]
            w = np.ones(len(piece)); f = .5 - .5 * np.cos(np.pi * np.arange(ov) / ov)
            if not first: w[:ov] = f
            w[-ov:] *= f[::-1]; out[pos:pos + len(piece)] += piece * w; m = int(round((len(piece) - ov) / P) * P)                             # next piece starts at a firing again
            pos += m; first = False
        a, b = out[:ov], out[L:L + ov]; wrap = float(a @ b / np.sqrt((a @ a) * (b @ b) + 1e-12)); score = 1.5 * wrap + np.mean(q or [1]) + min(q or [1])
        if best is None or score > best[0]: f = .5 - .5 * np.cos(np.pi * np.arange(ov) / ov); y = out[:L].copy(); y[:ov] = a * f + b * f[::-1] if wrap > 0 else a; best = (score, y, wrap, np.mean(q or [1]))
    return best[1], best[2], best[3]

def hum(take, a, b, dur):                                                       # steady idle: one long untouched piece from firing to firing, cut where end and start agree
    x, tt, ph = take.phase(a, b); ov = int(.09 * SR); q = np.arange(np.ceil(ph[0]) + 4, np.floor(ph[-1]) - 8); at = np.interp(q, ph + np.arange(len(ph)) * 1e-12, np.arange(len(ph))).astype(int); step = 15 / np.mean(take.rpm); best = (-9,)
    for i in range(len(q)):
        for k in range(int((dur - 1.2) / step), int((dur + 1.2) / step)):
            if i + k >= len(q) or at[i + k] + ov > len(x): break
            u, v = x[at[i]:at[i] + ov:5], x[at[i + k]:at[i + k] + ov:5]; c = float(u @ v / np.sqrt((u @ u) * (v @ v) + 1e-12))
            if c > best[0]: best = (c, at[i], at[i + k], k)
    c, s, e, k = best; f = .5 - .5 * np.cos(np.pi * np.arange(ov) / ov); y = x[s:e].copy(); y[:ov] = y[:ov] * f + x[e:e + ov] * f[::-1]; return y, k * 15 * SR / (e - s), c

# ---------- tone ---------- (third-octave picture of the S63 AMG is the model for the other V8)
BANDS = np.array([40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500])
def tone(x):
    f, P = signal.welch(x, SR, nperseg=8192); E = np.array([10 * np.log10(P[(f > c / 1.35) & (f < c * 1.35)].mean() + 1e-14) for c in BANDS]); return E - np.mean(E[(BANDS > 90) & (BANDS < 1300)])
def towards(y, goal, up=10, down=9, amount=1.):                                 # zero-phase, circular: the loop stays a loop
    d = np.clip(ndimage.gaussian_filter1d(goal - tone(np.tile(y, max(1, int(np.ceil(2 * SR / len(y)))))), 1.1), -down, up) * amount; f = np.fft.rfftfreq(len(y), 1 / SR); g = np.interp(np.log(np.maximum(f, 20)), np.log(BANDS), d); g[f < 32] = -60 + (f[f < 32] / 32) * 40; return np.fft.irfft(np.fft.rfft(y) * 10 ** (g / 20), len(y))
def even(y, rms=.2, top=.97):
    h = signal.sosfilt(signal.butter(1, 70, 'hp', fs=SR, output='sos'), np.tile(y, 2))[len(y):]; y = y * rms / h.std(); m = np.abs(y).max(); return y if m < top else y * top / m

def cut(x, a, b, fin=.002, fout=.06, hp=0, peak=None, lp=0):
    pad = .3; i, j = int(a * SR), int(b * SR); k = max(0, i - int(pad * SR)); y = x[k:j + int(pad * SR)].copy()
    if hp: y = signal.sosfiltfilt(signal.butter(2, hp, 'hp', fs=SR, output='sos'), y)
    if lp: y = signal.sosfiltfilt(signal.butter(2, lp, fs=SR, output='sos'), y)
    y = y[i - k:i - k + j - i]; n, m = int(fin * SR), int(fout * SR); y[:n] *= .5 - .5 * np.cos(np.pi * np.arange(n) / n); y[-m:] *= .5 + .5 * np.cos(np.pi * np.arange(m) / m); return y if peak is None else y * peak / np.abs(y).max()
def bed(x, a, dur, ov, hp=30, flat=0):                                          # noise loop with an equal-power seam
    i, L, n = int(a * SR), int(dur * SR), int(ov * SR); y = signal.sosfiltfilt(signal.butter(2, hp, 'hp', fs=SR, output='sos'), x[i - SR // 4 if i > SR // 4 else 0:i + L + n + SR // 8]); y = y[min(i, SR // 4):][:L + n]
    if flat: e = np.sqrt(ndimage.gaussian_filter1d(y ** 2, flat * SR)); y = y / (e + 1e-9)
    t = np.arange(n) / n * np.pi / 2; z = y[:L].copy(); z[:n] = y[:n] * np.sin(t) + y[L:L + n] * np.cos(t); return z

def save(name, y, rate='96k'):
    p = os.path.join(OUT, name + '.mp3'); raw = np.clip(y * 32767, -32767, 32767).astype('<i2').tobytes(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', rate, '-map_metadata', '-1', '-write_xing', '1', p], input=raw, check=True); return os.path.getsize(p)
ROLL = .12                                                                      # mp3 adds a little silence, so a loop is stored with a run-in and a run-out
def loop(name, y): n = int(ROLL * SR); return save(name, np.concatenate([np.tile(y, 1 + n // len(y))[-n:], y, np.tile(y, 1 + n // len(y))[:n]]), '112k'), round(len(y) / SR, 6)

def make(j):
    rpm, load, cuts, goal, low = j; G = [g for tk, a, b in cuts if (g := tk.grain(a, b, rpm)) is not None and len(g) > .11 * SR]
    mid = np.median([tone(np.tile(g, int(np.ceil(SR / len(g))))) for g in G], axis=0); G = [(q := towards(g, mid, 12, 12)) / q.std() for g in G]          # pieces of one loop get one tone
    y, wrap, fit = join(G, rpm, 3.2, rpm + load); k = np.clip((rpm - 700) / 1100, 0, 1); goal = (1 - k) * .5 * (low + tone(y)) + k * goal
    return rpm, load, len(G), sum(map(len, G)) / SR, wrap, fit, even(towards(y, goal, 11, 9))

def main(folder):
    S = fetch(folder); os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.mp3'): os.remove(os.path.join(OUT, f))
    with ThreadPoolExecutor(3) as ex:
        a = ex.submit(Take, S['jagidle'], 0, 19, [(0, 700), (19, 700)], .1); b = ex.submit(Take, S['jaghold'], 63.6, 9.6, [(63.6, 600), (64.3, 750), (65.2, 2850), (66.3, 2350), (67, 2200), (69, 1900), (73, 1720)], .2)
        c = ex.submit(Take, S['jagrevs'], 5, 47.5, [(5, 600), (6.2, 1100), (7.5, 650), (8.6, 650), (9.3, 2500), (9.8, 1700), (11.3, 2600), (12.2, 3500), (13, 3700), (14.8, 1500), (15.5, 1800), (16.1, 3400), (18, 1400), (20, 2100), (21.7, 900), (22.4, 1550), (22.7, 3800), (23.3, 3350), (23.6, 3800), (24.6, 4000), (26.9, 1700), (28, 850), (28.9, 3300), (30.2, 2600), (30.7, 3800), (31.6, 3100), (32.8, 3950), (35.8, 1000), (37, 2300), (38.5, 2000), (40.2, 750), (41.7, 3500), (43, 1200), (44.3, 3900), (47, 900), (48.3, 3900), (51, 900), (52.5, 600)], .7); idle, hold, revs = a.result(), b.result(), c.result()
    amg = S['amg']; sec = lambda a, b: amg[int(a * SR):int(b * SR)]; hot, off, low = tone(sec(.55, 3.9)), tone(sec(4., 5.5)), tone(np.concatenate([sec(0, .38), sec(5.75, 6.1)]))
    CLEAN = [(12.9, 18), (22.9, 34.2), (34.9, 38.1), (39.1, 42.5), (42.8, 52)]                                                                # where the firing line was followed without doubt
    inside = lambda p: [q for q in p if any(q[0] >= a and q[1] <= b for a, b in CLEAN)]
    # speed on the page, load, take, speeds it is taken from, kind of stretch
    PLAN = [(900, 0, [(idle, 600, 800, 'any')]), (1300, 0, [(revs, 1150, 1480, 'fall'), (hold, 1740, 1930, 'held')]), (1300, 1, [(hold, 1740, 1930, 'held')]), (1850, 0, [(revs, 1620, 2080, 'fall'), (hold, 1780, 2130, 'held')]), (1850, 1, [(hold, 1780, 2130, 'held')]), (2600, 0, [(revs, 2300, 2900, 'fall')]), (2600, 1, [(revs, 2300, 2950, 'held'), (hold, 2300, 2850, 'held')]),
            (3500, 0, [(revs, 3050, 3850, 'fall')]), (3500, 1, [(revs, 3150, 4050, 'held')]), (4700, 0, [(revs, 3200, 4050, 'fall'), (revs, 3500, 4050, 'held')]), (4700, 1, [(revs, 3500, 4050, 'held')]), (6200, 0, [(revs, 3200, 4050, 'fall'), (revs, 3600, 4050, 'held')]), (6200, 1, [(revs, 3600, 4050, 'held')])]
    y, rpm, c = hum(idle, 1, 18, 6.); y = even(towards(y, .5 * (low + tone(y)), 7, 7)); size, L = loop('v8-idle', y); rows = [('v8-idle', round(rpm, 1), None, L)]; total = size; print(f'idle {rpm:.0f} rpm, seam {c:.2f}')
    jobs = []
    for rpm, load, parts in PLAN:
        G = []
        for tk, lo, hi, kind in parts:
            for a, b in (inside(tk.pick(lo, hi, kind)) if tk is revs else tk.pick(lo, hi, kind)): G += [(tk, u, min(b, u + 1.4)) for u in np.arange(a, b, 1.4)]
        jobs.append((rpm, load, G, hot if load else off, low))
    with ProcessPoolExecutor(4) as ex:
        for rpm, load, n, s, wrap, fit, y in ex.map(make, jobs): name = f"v8-{rpm}-{'gas' if load else 'off'}"; size, L = loop(name, y); rows.append((name, rpm, load, L)); total += size; print(f'{name}: {n} pieces, {s:.1f} s of source, joints {fit:.2f}, seam {wrap:.2f}, peak {np.abs(y).max():.2f}')
    beds = {}
    for name, y, rms in (('road', bed(S['road'], 30, 6, .8, 45), .2), ('wind', bed(S['wind'], 40, 5, .8, 90), .2), ('skid', bed(S['skid'], 3.25, 1.55, .3, 250, .12), .2)): size, L = loop(name, even(y, rms)); beds[name] = L; total += size
    D, A = S['door'], S['aston']; shot = lambda name, y: (save(name, y), round(len(y) / SR, 3)); shots = {}
    def put(key, *ys):
        nonlocal total; shots[key] = []
        for i, y in enumerate(ys): n = key if len(ys) == 1 else f'{key}-{i + 1}'; size, d = shot(n, y); total += size; shots[key].append(n)
    put('start', cut(A, 2.435, 5.6, .003, .55, 25, .9)); put('stop', cut(S['astonoff'], 8.44, 9.10, .03, .16, 25, .7)); put('rev', cut(amg, .30, 6.12, .02, .06, 25, .99))
    put('doorOpen', cut(D, 26.545, 27.05, .002, .12, 45, .5), cut(D, 42.305, 42.95, .002, .12, 45, .5), cut(D, 78.13, 78.62, .002, .1, 45, .5)); put('doorClose', cut(D, 29.485, 30.25, .003, .2, 35, .95), cut(D, 45.12, 45.85, .003, .2, 35, .95), cut(D, 81.85, 82.55, .003, .2, 35, .95), cut(D, 4.735, 5.3, .003, .2, 35, .95))
    put('gateOpen', cut(S['hatch'], .83, 1.52, .01, .12, 45, .6)); put('gateClose', cut(S['hatch'], 3.60, 4.32, .004, .12, 35, .95)); put('lock', cut(S['lock'], .045, .345, .004, .06, 60, .7))
    R = S['relay']; put('tickOn', *[cut(R, t, t + .085, .001, .04, 170, .6) for t in (.3745, 1.0715)]); put('tickOff', *[cut(R, t, t + .075, .001, .035, 170, .4) for t in (.0375, .7325, 1.4325)])
    K = S['cone']; put('cone', cut(K, 22.205, 23.3, .002, .15, 60, .9), cut(K, 7.10, 8.2, .002, .15, 60, .9), cut(K, 25.945, 27.0, .002, .15, 60, .9)); put('bump', cut(S['bump'], .595, .96, .006, .13, 35, .95))
    R8 = S['pops']; h = np.abs(signal.sosfiltfilt(signal.butter(4, 1500, 'hp', fs=SR, output='sos'), R8)); at = []
    for t in (61.83, 75.835, 66.17, 66.71, 68.37, 68.505, 77.62): i = int((t - .02) * SR); e = ndimage.uniform_filter1d(h[i:i + int(.05 * SR)], 96); at.append(t - .02 + np.argmax(e > .25 * e.max()) / SR - .0025)
    put('pop', *[cut(R8, t, t + .085, .0015, .045, 70, .85) for t in at])
    # engine speed of the two takes that lead the tachometer (time from the start of the file)
    lit = Take(A, 3.3, 3., [(3.3, 700), (3.45, 1300), (3.7, 2200), (4.2, 1700), (5, 1300), (5.5, 1280), (6, 1450), (6.4, 1400)], .18); start = [[round(t - 2.435, 2), int(np.interp(t, lit.t, lit.rpm))] for t in np.arange(3.36, 5.6, .08)]
    turn = [(0, 881), (.38, 881), (.45, 1080), (.55, 1550), (.65, 2050), (.75, 2260), (.92, 2230), (1.03, 1950), (1.2, 1700), (1.36, 1500), (1.5, 1650), (1.65, 2080), (1.85, 2450), (2., 3000), (2.1, 3400), (2.3, 3050), (2.5, 2450), (2.7, 2050), (2.85, 1850), (2.95, 1950), (3.1, 2650), (3.25, 3400), (3.5, 3500), (3.7, 3050), (3.9, 2700), (4.1, 2400), (4.4, 2100), (4.65, 1780), (4.96, 1480), (5.27, 1180), (5.55, 990), (5.8, 923), (6.12, 900)]
    rev = [[round(max(0, t - .3), 2), r] for t, r in turn]
    js = ['// Made by ../src/sounds.py. Real recordings only; who made them is listed at the end.', 'export const ROLL = %s;' % ROLL, 'export const V8 = [   // file, engine speed of the recording, 1 on the gas / 0 off it / null both, length of the loop in seconds', *[f'  {json.dumps(list(r))},' for r in rows], '];', f'export const BEDS = {json.dumps(beds)};', f'export const SHOTS = {json.dumps(shots)};', f'export const START = {json.dumps(start)};   // seconds, rpm: the engine catches at the first point', f'export const REV = {json.dumps(rev)};', 'export const CREDITS = [', *[f'  {json.dumps([v[6], v[5], v[3], v[4], v[0]], ensure_ascii=False)},' for n, v in SRC.items()], '];', '']
    open(os.path.join(OUT, '..', 'takes.js'), 'w').write('\n'.join(js)); print(f'{len(os.listdir(OUT))} files, {total / 1024:.0f} KB')

if __name__ == '__main__': main(sys.argv[1])
