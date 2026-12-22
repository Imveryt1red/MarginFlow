"""Write an FMOD Studio sound bank without FMOD Studio: events that follow the game's rpm, load and play values.

A bank is a RIFF file: buses, events, their timelines and parameters, curves, instruments, and one container with the samples.  The
version written here (132, FMOD Studio 2.01) is the one the games' own banks of the 1.39-1.42 time have; later versions of FMOD go on reading it.
"""
import hashlib, struct, uuid
import numpy as np

VERSION = 132
TICK = 48000                                                     # timeline positions per second
RATES = {8000: 1, 11025: 3, 16000: 4, 22050: 5, 24000: 6, 32000: 7, 44100: 8, 48000: 9}
SPACE = uuid.UUID('c2a7b0c4-1240-5124-8a93-1f5d0c124e30')        # the names of our objects become ids in here, the same ones in every build
NONE = uuid.UUID(int=0)
BUS = {k: uuid.UUID(v) for k, v in {'engine': '227ad6ae-7787-4c93-9cf8-207435ebe965', 'exhaust': 'a6fea95d-53c2-4734-b208-9d68bbd9a825', 'noise': '40329ee1-2dd0-4a5b-aef0-8924ffb03b95',      # the games' mixer, as published in SCS' project template
                                    'effects': 'd8d9330a-e2b2-4b37-816d-f0109b428471', 'interior': '7fe623a8-a2f0-4ba8-ad2a-9cad68432851'}.items()}
BUS_NAME = {'engine': 'outside/exterior/truck_engine', 'exhaust': 'outside/exterior/truck_exhaust', 'noise': 'outside/exterior/truck_noise', 'effects': 'outside/exterior/truck_effects', 'interior': 'cabin/interior'}
MASTER = uuid.UUID('1315eda7-1829-4dd8-9d1a-176f65637ab2')
FADER = [(-42, -80), (-39, -60), (-36, -50), (-32, -40), (-27, -30), (-20, -20), (-10, -10), (0, 0), (10, 10)]      # where the fader stands: dB


# ---- numbers, ids, lists
def p(f, *a): return struct.pack('<' + f, *a)
def g(x): return x.bytes_le
def number(n): return p('H', n) if n < 0x8000 else p('HH', n & 0x7fff | 0x8000, n >> 15)
def text(s): b = s.encode(); return number(len(b)) + b
def same(items): items = list(items); return number(len(items) << 1 | 1) + (p('H', len(items[0])) + b''.join(items) if items else b'')       # items of one size
def each(items): items = list(items); return number(len(items) << 1) + b''.join(p('H', len(i)) + i for i in items)                               # items with a size each
def ids(l): return same(g(i) for i in l)
def chunk(tag, body=b''): return tag.encode() + p('I', len(body)) + body + bytes(len(body) & 1)
def group(tag, *parts): return chunk('LIST', tag.encode() + b''.join(parts))
def many(tag, items): items = list(items); return group(tag, chunk('LCNT', p('I', len(items))), *items) if items else group(tag)


def fsb5(sounds, rate):
    """Sample container: {name: 16 bit samples}, one channel each, every sound on a 32 byte border, its peak beside it."""
    head, data, at, names = b'', b'', [], b''
    for n, x in sounds.items():
        x = np.asarray(x, '<i2'); at.append(p('I', 4 * len(sounds) + len(names))); names += n.encode() + b'\0'; head += p('QIf', 1 | RATES[rate] << 1 | len(data) // 32 << 7 | len(x) << 34, 4 << 1 | 13 << 25, np.abs(x.astype(float)).max() / 32768); data += x.tobytes(); data += bytes(-len(data) % 32)
    names = b''.join(at) + names; names += bytes(-(60 + len(head) + len(names)) % 32); return b'FSB5' + p('7I', 1, len(sounds), len(head), len(names), len(data), 2, 1) + bytes(12) + hashlib.md5(data).digest() + head + names + data


# ---- the bodies of the chunks
def route(bus, layout, mask=0xffffffff): return p('H', 24) + g(bus) + p('II', layout, mask)
def bus(flags, layout, after=(), after_layouts=()): return chunk('BUS ', p('BI', flags, layout) + ids([]) + ids(after) + p('Hff', 8, 0, 0) + ids([]) + p('ii', 0x7fffffff, 0 if flags else 2) + same([]) + same(p('I', l) for l in after_layouts) + p('i', -1))
def prop(index, method, kind, mapping, ctrl): return chunk('PROP', p('IHH', index, method, kind) + g(mapping) + ids(ctrl) + ids([]))
def within(param, lo, hi, last): return sized(p('I', 0x11) + g(param) + p('Iff', 0x5020 if last else 0x5220, lo, hi))           # "the parameter is from lo to hi"; last: hi itself still counts
def sized(b): return p('i', len(b)) + b
def curve(i, points): return chunk('CURV', g(i) + g(i) + same(p('fffI', *q) if isinstance(q[0], float) else p('IffI', *q) for q in points))
def inst(timeline, out, volume=0., pitch=0., loop=0, flags=0, param=NONE, ref=1., trim=0, low=0., cond=None):
    return chunk('INST', g(timeline) + p('ffiiffII', volume, pitch, loop, flags, 0., 100., 0, 0) + p('Ii', 0, 0) + g(param) + p('ffi', ref, 0., 0x7fffffff) + route(out, 2) + p('iIff', 2, trim, 0., low) + (cond or sized(b'')))
def pan(near, far, size=5., extent=200.):
    """The spatialiser at the end of an event: linear-squared fall from near to far (m)."""
    v = [(1, 2), (0, 0.), (0, 0.), (0, 360.), (0, 0.), (0, 0.), (1, 1), (0, 60.), (0, 0.), (1, 4095), (3, b''), (1, 3), (0, near), (0, far), (1, 0), (0, size), (0, extent), (0, 1.), (1, 0), (3, b''), (1, 6), (0, 0.)]
    return chunk('PMEF', p('i', len(v)) + b''.join(p('i', t) + (number(len(x)) + x if t == 3 else p('f' if t == 0 else 'i', x)) for t, x in v) + p('B', 0))


def fader(db): return float(np.interp(db, *zip(*[(b, a) for a, b in FADER])))


class Bank:
    """Collects events and writes them.  Times in seconds, volumes in dB."""

    def __init__(self, name, rate=32000):
        self.name, self.rate, self.L = name, rate, {k: [] for k in ('in', 'group', 'master', 'effect', 'event', 'line', 'layer', 'param', 'ctrl', 'curve', 'inst', 'stop')}; self.sounds, self.S, self.events = {}, {}, {}; self.fade, self.level = self.id('fade map'), self.id('fader map')

    def id(self, *what): return uuid.uuid5(SPACE, '/'.join(map(str, (self.name,) + what)))

    def sound(self, name, x):
        """x: -1..1 at the bank's rate"""
        if name not in self.S: self.S[name] = self.id('sound', name), len(self.sounds); self.sounds[name] = np.round(np.clip(x, -1, 1) * 32767)
        return self.S[name][0]

    def control(self, *what, owner, points, prop):
        i = self.id('curve', *what); self.L['ctrl'].append(chunk('CTRL', g(i) + g(owner) + g(i) + p('i', prop))); self.L['curve'].append(curve(i, points)); return i

    def event(self, name, out, near=5., far=300., params=(), tracks=(), clips=(), run=None, end=None, priority=0):
        """params: (name, low, high, value at the start) - "play" steers the timeline if there is a run.
        tracks: dict(name, auto={parameter or 'time': [(value, dB)]}, loops=[(sound, reference value, region, fade in, fade out, dB)])
        clips: dict(track, sound, at, until, fade_in, fade_out, trim, db); run: the piece of the timeline to stay in while play is on; end: the event stops there."""
        E = self.id('event', name); T, I, M, F = (self.id(k, name) for k in ('timeline', 'input', 'master', 'spatial')); P = {q[0]: self.id('parameter', name, q[0]) for q in params}; layer = {q: uuid.UUID(int=E.int ^ i.int) for q, i in P.items()}
        on = {q: [] for q in P}; on['time'] = []; region = {q: [] for q in P}; locked, boxes = [], []; tick = lambda s: int(round(s * TICK)); L = self.L; G = {}; self.events[name] = E
        L['in'].append(group('IBUS', chunk('IBSB', g(I) + route(BUS[out], 6)), bus(1, 6), group('PRPS')))
        L['master'].append(group('MBUS', chunk('MBSB', g(M) + route(NONE, 6)), bus(0, 2, [F], [2]), group('PRPS')))
        L['effect'].append(group('BEFF', chunk('BEFB', g(F) + p('IB', 27, 0)), pan(near, far), group('PRPS')))
        for t in tracks:
            B = G[t['name']] = self.id('track', name, t['name']); C = []
            for q, points in t.get('auto', {}).items():
                C.append(self.control('volume', name, t['name'], q, owner=B, prop=0, points=[(tick(x) if q == 'time' else float(x), fader(y), 0., 0) for x, y in points])); on[q].append(C[-1])
            L['group'].append(group('GBUS', chunk('GBSB', g(B) + route(M, 2)), bus(0, 2), many('PRPS', [prop(0, 2, 1, self.level, C)] if C else [])))
            for s, ref, (lo, hi), fin, fout, db in t.get('loops', ()):
                J = self.id('loop', name, t['name'], s); q = t['by']; top = next(x[2] for x in params if x[0] == q); C = []; region[q].append(J)
                if fin: C.append(self.control('fade in', name, t['name'], s, owner=J, prop=4, points=[(float(fin[0]), 0., -.2547, 0), (float(fin[1]), 1., 0., 0)]))
                if fout: C.append(self.control('fade out', name, t['name'], s, owner=J, prop=4, points=[(float(fout[0]), 1., .2547, 0), (float(fout[1]), 0., 0., 0)]))
                on[q] += C; L['inst'].append(group('WAIT', chunk('WAIB', g(J) + g(self.S[s][0])), inst(NONE, B, db, loop=-1, flags=1, param=P[q], ref=ref, cond=within(P[q], lo, hi, hi >= top)), many('PRPS', [prop(4, 4, 0, self.fade, C)] if C else [])))
        for c in clips:
            s = c['sound']; J = self.id('clip', name, s); a, b = tick(c['at']), tick(c['until']); C = []; locked.append(g(J) + p('II', a, b - a))
            if c.get('fade_in'): C.append(self.control('clip in', name, s, owner=J, prop=4, points=[(a, 0., .5, 1), (a + tick(c['fade_in']), 1., 0., 0)]))
            if c.get('fade_out'): C.append(self.control('clip out', name, s, owner=J, prop=4, points=[(b - tick(c['fade_out']), 1., .5, 1), (b, 0., 0., 0)]))
            on['time'] += C; L['inst'].append(group('WAIT', chunk('WAIB', g(J) + g(self.S[s][0])), inst(T, G[c['track']], c.get('db', 0.), trim=tick(c.get('trim', 0))), many('PRPS', [prop(4, 4, 0, self.fade, C)] if C else [])))
        named, moves = [], []
        if run:
            R = self.id('run', name); a, b = map(tick, run); named = [g(R) + p('I', a) + text('') + p('I', b - a)]; move = lambda k, at, lo, hi, flag: group('TRAN', chunk('TRNB', g(self.id('move', name, k)) + g(R) + p('II', at, at) + within(P['play'], lo, hi, True) + p('IifI', 0, 0, 100., flag)), chunk('TRTL'))
            moves = [move('running already', 0, 0., .595, 1), move('stay', b, .1, 1., 2)]
        if end:
            J = self.id('stop', name); boxes.append(g(J) + p('II', tick(end), TICK // 5)); L['stop'].append(group('CMDI', chunk('CMDB', g(J) + p('I', 0) + g(E) + p('f', 0.)), inst(T, next(iter(G.values()))), group('PRPS')))
        L['line'].append(group('TMLN', chunk('TLNB', g(T) + same(boxes) + same(locked) + each([]) + each(named) + same([])), many('TRNS', moves), chunk('CTRO', ids(on['time']))))
        L['layer'] += [group('PMLO', chunk('PMLB', g(layer[q]) + g(P[q]) + ids(region[q]) + p('I', 0)), chunk('CTRO', ids(on[q]))) for q in P]
        L['param'] += [group('PARM', chunk('PRMB', g(P[q]) + p('iI', 0, 0) + text(q) + p('6f', lo, hi, at, 0., 0., 0.)), group('PRPS')) for q, lo, hi, at in params]
        L['event'].append(group('EVNT', chunk('EVTB', g(E) + g(NONE) + g(T) + g(I) + g(M) + p('iiBi', 0x7fffffff, priority, 0, 1 if run else 0) + ids(layer.values()) + each([]) + each([]) + p('fif', 100., 2, 0.) + p('I', 1) + ids(G.values()) + same(P[q].bytes[:8] for q in P) + ids([])), group('PRPS')))

    def bytes(self):
        L = self.L; samples = fsb5(self.sounds, self.rate); mapped = lambda i, l: chunk('MAP ', g(i) + same(p('ff', *map(float, q)) for q in l)); w = lambda f, n, k: chunk('WAV ', g(k) + p('HiiI', 12, 0, n, 0))

        def project(where):
            return group('PROJ', chunk('BNKI', g(self.id('bank')) + p('Qii', 0, len(self.events), 7)), many('IBSS', L['in']), many('GBSS', L['group']), many('RBSS', []), many('MBSS', L['master']), many('BEFX', L['effect']), *(many(t, []) for t in ('PEFX', 'SEFX', 'SCFX', 'VCAS')),
                         many('EVTS', L['event']), many('TLNS', L['line']), many('PMLS', L['layer']), many('PRMS', L['param']), many('CTRS', L['ctrl']), many('CRVS', L['curve']), many('MPGS', [mapped(self.level, FADER), mapped(self.fade, [(0, 0), (1, 1)])]), *(many(t, []) for t in ('MUIS', 'SPIS', 'PRIS', 'EVIS')),
                         many('WAIS', L['inst']), many('EFIS', []), many('CMDS', L['stop']), many('SLNS', []), many('LWVS', []), many('WAVS', [w(0, n, k) for k, n in self.S.values()]), many('SNAS', []), many('MODS', []), chunk('SNDH', same([p('II', where, len(samples))])), chunk('STDT'), chunk('STBL'),
                         chunk('HASH', same(g(i) + i.bytes[:4] for i in [k for k, _ in self.S.values()] + list(self.events.values()))), *(chunk(t) for t in ('DEL ', 'MUTE', 'REFI', 'PLAT')))
        fmt = chunk('FMT ', p('ii', VERSION, VERSION)); at = 12 + len(fmt) + len(project(0)) + 8; gap = -at % 32; body = b'FEV ' + fmt + project(at + gap) + chunk('SND ', bytes(gap) + samples); return b'RIFF' + p('I', len(body)) + body

    def guids(self):
        """The list the game reads beside the bank: ids and the names the .soundref files use."""
        used = [k for k in BUS if any(g(BUS[k]) in x for x in self.L['in'])]
        return ''.join(s + '\r\n' for s in [f'{{{MASTER}}} bank:/master', f"{{{self.id('bank')}}} bank:/{self.name}"] + [f'{{{BUS[k]}}} bus:/{BUS_NAME[k]}' for k in used] + [f'{{{i}}} event:/{n}' for n, i in self.events.items()])
