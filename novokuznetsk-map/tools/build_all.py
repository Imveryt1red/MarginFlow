"""Builds the packs of all chunks: python build_all.py <outdir> <part> <parts> [only cx,cy ...]"""
import sys, time, traceback
from chunk import *

if __name__ == '__main__':
    out, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); c = prepare(City()); L = chunks(c); t0 = time.time(); bad = 0; tot = 0
    # heavy chunks are spread evenly between the processes
    L.sort(key=lambda q: -len(c.lB.near(cbox(*q)))); L = L[part::parts]
    for i, (cx, cy) in enumerate(L):
        try: p = build(c, cx, cy); write(p, out); tot += sum(len(v['v']) for m in p['meshes'] for v in m['surfaces'].values())
        except Exception as e: bad += 1; print('FAILED', cx, cy, repr(e)[:160], traceback.format_exc().strip().splitlines()[-3][:160], flush=True)
        if i % 25 == 24: print(part, i + 1, '/', len(L), round(time.time() - t0), 's', flush=True)
    print('part', part, 'done', len(L), 'failed', bad, 'vertices', tot, round(time.time() - t0), 's', flush=True)
