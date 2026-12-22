"""Check a built mod without the game.

python -m scs.verify MOD_FOLDER REFERENCE_FOLDER [WIKI_FOLDER]

MOD_FOLDER: unpacked mod. REFERENCE_FOLDER: unpacked definitions of the game itself (own copy, not part of this project). Every class, attribute, kind of value, link and name of the mod is held against them.
"""
import collections, glob, os, re, sys

LINE = re.compile(r'^\s*([a-z_0-9]+)(\[\d*\])?\s*:\s*(.*?)\s*$', re.I)
clean = lambda t: re.sub(r'/\*.*?\*/', '', t, flags=re.S)


def lines(path):
    for l in clean(open(path, encoding='utf-8-sig', errors='replace').read()).split('\n'):
        q = re.sub(r'(?<!:)//.*$|#.*$', '', l) if '"' not in l else re.sub(r'("[^"]*"[^#/]*)(#|//).*$', r'\1', l)
        if q.strip(): yield q.strip()


def kind(v):
    v = v.strip()
    if v.startswith('"'): return 'text'
    if v.startswith('('): return f'{v.count(",") + v.count(";") + 1}-vector'
    if v in ('true', 'false'): return 'bool'
    return 'number' if re.fullmatch(r'-?[\d.]+(e-?\d+)?|&[0-9a-f]{8}|0x[0-9a-f]+', v, re.I) else 'word'


def units(path, inc=True, seen=()):
    """(class, name, [(attribute, array, value)]) of a file, with the included pieces put in."""
    def flat(p, seen):
        for l in lines(p):
            m = re.match(r'@include\s+"(.*?)"', l)
            if m and inc:
                q = os.path.join(os.path.dirname(p), m[1]) if not m[1].startswith('/') else None
                if q and os.path.exists(q) and q not in seen: yield from flat(q, seen + (q,))
            else: yield l
    out, cur, depth, head = [], None, 0, None
    for l in flat(path, (path,)):
        for part in re.split(r'([{}])', l) if '"' not in l else [l]:
            part = part.strip()
            if not part: continue
            if part == '{': cur = head and (head[0], head[1], []); out += [cur] if cur else []; head = None; continue
            if part == '}': cur = None; continue
            m = LINE.match(part)
            if cur is None: head = (m[1], m[3]) if m else None
            elif m: cur[2].append((m[1], bool(m[2]), m[3]))
    return out


def main(mod, ref, wiki=None):
    known, kinds, texts = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), []; files = [f for e in ('sii', 'sui', 'soundref', 'dat') for f in glob.glob(f'{ref}/**/*.{e}', recursive=True)]
    for f in files:
        t = open(f, encoding='utf-8-sig', errors='replace').read(); texts.append(t)
        if f.endswith('.sii'):
            for c, n, a in units(f):
                for k, arr, v in a: known[c][k] += 1; kinds[c, k][kind(v)] += 1
    whole = '\n'.join(texts); bad = [] if glob.glob(mod + '/def/**/*.sii', recursive=True) else ['no definitions here']; n = collections.Counter(); page = lambda c: ' '.join(re.sub(r'<[^>]*>', ' ', open(p, errors='replace').read()) for p in glob.glob(f'{wiki}/u_{c}.html') + (glob.glob(f'{wiki}/u_accessory_data.html') if c.startswith('accessory_') else []) + (glob.glob(f'{wiki}/anids.html') if c == 'accessory_interior_data' else [])) if wiki else ''
    ours = {f[len(mod):].replace(os.sep, '/') for f in glob.glob(mod + '/**/*', recursive=True) if os.path.isfile(f)}; stems = {o.rsplit('.', 1)[0] for o in ours}; names = {}
    for f in sorted(ours):
        if not f.startswith('/def') or not f.endswith('.sii'): continue
        U = units(mod + f); raw = open(mod + f, encoding='utf-8').read(); assert raw.startswith('SiiNunit\n{') and raw.count('{') == raw.count('}'), f; loc = {u[1] for u in U}
        for c, name, a in U:
            n['units'] += 1
            if name in names and not name.startswith('.'): bad.append(f'{f}: {name} is also in {names[name]}')
            names[name] = f
            for tok in name.lstrip('.').split('.'):
                if len(tok) > 12 or not re.fullmatch(r'[a-z0-9_]+', tok): bad.append(f'{f}: name part {tok!r} of {name}')
            if c not in known and not page(c): bad.append(f'{f}: class {c} unknown to the game'); continue
            for k, arr, v in a:
                n['attributes'] += 1
                if k not in known[c] and not re.search(rf'\b{k}\b', page(c)): bad.append(f'{f}: {c}.{k} unknown to the game'); continue
                q = kinds.get((c, k))
                if q and kind(v) not in q and {kind(v), *q} - {'number', 'word'} and {kind(v), *q} - {'text', 'word'}: bad.append(f'{f}: {c}.{k} = {v[:50]}: the game has {dict(q)}')
                v0 = v.strip('"').split('|')[-1].split('#')[0]
                if kind(v) == 'text' and v0.startswith('/'):
                    n['links'] += 1
                    if v0 not in ours and v0 not in whole: bad.append(f'{f}: {c}.{k}: nothing at {v0}')
                if k == 'icon' and f'/material/ui/accessory/{v0}.mat' not in ours: bad.append(f'{f}: no icon {v0}')
                if kind(v) == 'word' and v.startswith('.') and v not in loc: bad.append(f'{f}: {v} is not in the file')
                if kind(v) == 'word' and v.startswith('camera.') and v not in whole and not any(v == u[1] for g in glob.glob(mod + '/def/camera/*.sii') for u in units(g)): bad.append(f'{f}: no camera {v}')
                if k == 'fallback':
                    kindof, p = v.strip('"').split('|'); d = '/def/vehicle/' if re.match(r'[a-z]_(tire|disc|hub|nuts)', kindof) else re.match(r'(/def/vehicle/(?:truck|car)/[^/]+/)', f)[1]
                    if f'{d}{kindof}/{p}' not in ours: bad.append(f'{f}: fallback {v} has no file')
    for f in sorted(ours):                                       # sounds, materials, pictures
        t = open(mod + f, 'rb').read() if f.endswith(('.soundref', '.mat', '.tobj', '.pmd')) else b''
        if f.endswith('.soundref'):
            v = re.search(rb'source="(.*?)"', t)[1].decode(); n['sounds'] += 1
            if v not in whole and v.split('#')[0] not in ours: bad.append(f'{f}: no sound {v}')
        if f.endswith(('.mat', '.pmd')):
            for v in set(re.findall(rb'/[a-z0-9_@/]+\.(?:tobj|mat)', t)):
                n['pictures'] += 1; v = v.decode()
                if v not in ours: print('   from the game:', v) if not v.startswith(('/vehicle/truck/mercedes_w124', '/material/ui/accessory/w124', '/automat')) else bad.append(f'{f}: nothing at {v}')
    print(dict(n)); print('\n'.join(bad) or 'everything the definitions name exists'); return bad


if __name__ == '__main__': sys.exit(bool(main(*(a.rstrip('/') for a in sys.argv[1:]))))
