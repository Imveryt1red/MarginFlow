"""Atlas of name boards, address plates and road signs (all drawn here, plain lettering, no trade marks)."""
import os, sys, pickle, json, subprocess
from PIL import ImageDraw, ImageFont
from texkit import *

W = 4096
def fontfile(style): return subprocess.run(['fc-match', '-f', '%{file}|%{index}', f'Inter:style={style}'], capture_output=True, text=True).stdout.split('|')
F = {}
def font(size, style='Bold'):
    k = (size, style)
    if k not in F: f, i = fontfile(style); F[k] = ImageFont.truetype(f, size, index=int(i or 0) & 0xffff)
    return F[k]


def board(text, back, h=96, size=60, pad=34, fg=(250, 250, 246), border=None, style='Bold'):
    f = font(size, style); w = int(f.getlength(text)) + 2 * pad; im = Image.new('RGBA', (w, h), (*back, 255)); d = ImageDraw.Draw(im); d.text((w / 2, h / 2), text, font=f, fill=fg, anchor='mm')
    if border: d.rectangle([2, 2, w - 3, h - 3], outline=border, width=3)
    return im


def signs():
    """road signs, 160 px, drawn four times larger"""
    n = 640; out = {}; RED, BLUE, WH, BK, YE = (200, 24, 30), (0, 82, 165), (248, 248, 246), (20, 20, 20), (250, 196, 0)
    def new(): im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
    def done(k, im): out[k] = im.resize((160, 160), Image.LANCZOS)
    def tri(d, up=True, bg=WH): p = [(320, 40), (620, 570), (20, 570)] if up else [(20, 70), (620, 70), (320, 600)]; c = (320, 393) if up else (320, 247); d.polygon(p, fill=WH); d.polygon([tuple(c[i] + (q[i] - c[i]) * .95 for i in (0, 1)) for q in p], fill=RED); d.polygon([tuple(c[i] + (q[i] - c[i]) * .68 for i in (0, 1)) for q in p], fill=bg)
    def man(d, x, y, s, c=BK, f=1):
        P = lambda *q: [(x + a * s * f, y + b * s) for a, b in q]; d.ellipse([x - 9 * s, y - 62 * s, x + 9 * s, y - 44 * s], fill=c); w = int(11 * s)
        d.line(P((0, -40), (2, -4)), fill=c, width=int(16 * s)); d.line(P((2, -4), (20, 18), (24, 46)), fill=c, width=w, joint='curve'); d.line(P((0, -4), (-12, 20), (-30, 42)), fill=c, width=w, joint='curve'); d.line(P((0, -36), (20, -20), (32, -8)), fill=c, width=int(8 * s)); d.line(P((0, -36), (-18, -18), (-26, 0)), fill=c, width=int(8 * s))
    def circ(d, bg=WH, rim=RED): d.ellipse([20, 20, 620, 620], fill=WH); d.ellipse([32, 32, 608, 608], fill=rim); d.ellipse([100, 100, 540, 540], fill=bg)
    im, d = new(); d.polygon([(320, 10), (630, 320), (320, 630), (10, 320)], fill=WH); d.polygon([(320, 120), (520, 320), (320, 520), (120, 320)], fill=YE); d.polygon([(320, 10), (630, 320), (320, 630), (10, 320)], outline=BK, width=8); done('main', im)
    im, d = new(); tri(d, False); done('yield', im)
    im, d = new(); a = np.pi / 8 + np.arange(8) * np.pi / 4; d.polygon([(320 + 310 * np.cos(t), 320 + 310 * np.sin(t)) for t in a], fill=WH); d.polygon([(320 + 290 * np.cos(t), 320 + 290 * np.sin(t)) for t in a], fill=RED); d.text((320, 322), 'STOP', font=font(190), fill=WH, anchor='mm'); done('stop', im)
    for k, f in (('cross_r', 1), ('cross_l', -1)):
        im, d = new(); d.rectangle([10, 10, 630, 630], fill=WH); d.rectangle([28, 28, 612, 612], fill=BLUE); d.polygon([(320, 90), (560, 540), (80, 540)], fill=WH); man(d, 318, 415, 3.0, BK, f); [d.rectangle([150 + i * 72, 500, 190 + i * 72, 530], fill=BK) for i in range(5)]; done(k, im)
    im, d = new(); tri(d); man(d, 250, 420, 2.3); man(d, 385, 430, 2.0); done('children', im)
    im, d = new(); tri(d); [d.rectangle([215 + i * 60, 330, 245 + i * 60, 500], fill=BK) for i in range(4)]; d.rectangle([190, 370, 450, 395], fill=BK); d.rectangle([190, 440, 450, 465], fill=BK); done('rail', im)
    for v in (20, 40, 60): im, d = new(); circ(d); d.text((320, 326), str(v), font=font(300), fill=BK, anchor='mm'); done(f'lim{v}', im)
    im, d = new(); circ(d, BLUE); d.line([(165, 165), (475, 475)], fill=RED, width=62); d.line([(475, 165), (165, 475)], fill=RED, width=62); done('nostop', im)
    im, d = new(); d.ellipse([20, 20, 620, 620], fill=WH); d.ellipse([34, 34, 606, 606], fill=RED); d.rectangle([110, 265, 530, 375], fill=WH); done('noentry', im)
    im, d = new(); d.rectangle([10, 10, 630, 630], fill=WH); d.rectangle([28, 28, 612, 612], fill=BLUE); d.text((320, 325), 'P', font=font(460), fill=WH, anchor='mm'); done('parking', im)
    im, d = new(); d.rectangle([10, 10, 630, 630], fill=WH); d.rectangle([28, 28, 612, 612], fill=BLUE); d.polygon([(320, 80), (490, 290), (385, 290), (385, 560), (255, 560), (255, 290), (150, 290)], fill=WH); done('oneway', im)
    for k, tram in (('bus', 0), ('tram', 1)):
        im, d = new(); d.rectangle([90, 10, 550, 630], fill=WH); d.rectangle([106, 26, 534, 614], fill=BLUE); d.rectangle([160, 120, 480, 520], fill=WH)
        d.rounded_rectangle([205, 190, 435, 430], 26, fill=BK); d.rectangle([225, 225, 415, 330], fill=WH); [d.ellipse([x - 24, 408, x + 24, 456], fill=BK) for x in (250, 390)]; [d.ellipse([x - 13, 365, x + 13, 391], fill=WH) for x in (240, 400)]
        if tram: d.line([(320, 190), (280, 160), (320, 135), (360, 160), (320, 190)], fill=BK, width=9); d.rectangle([190, 462, 450, 474], fill=BK)
        done(k, im)
    im, d = new()
    for a, b in (((60, 120), (580, 520)), ((580, 120), (60, 520))): d.line([a, b], fill=RED, width=112)
    for a, b in (((78, 134), (562, 506)), ((562, 134), (78, 506))): d.line([a, b], fill=WH, width=62)
    done('andreas', im)
    for ch in 'АТ': im, d = new(); d.rounded_rectangle([20, 20, 620, 620], 60, fill=(250, 204, 40)); d.rounded_rectangle([40, 40, 600, 600], 50, outline=BK, width=14); d.text((320, 325), ch, font=font(430), fill=BK, anchor='mm'); done('plate_' + ch, im)
    return out


def build(work):
    by, addr, stops = pickle.load(open(work + '/build/poi.pkl', 'rb')); I = {('s', k): v for k, v in signs().items()}
    for L in by.values():
        for p in L: I[('n', p['name'])] = board(p['name'], p['back'])
    for a in sorted(set(addr.values())): I[('a', a)] = board(a, (28, 74, 150), 38, 25, 11, border=(240, 240, 240), style='SemiBold')
    for n in sorted({s[3] for s in stops}): I[('t', n)] = board(n, (244, 244, 240), 64, 38, 20, (24, 24, 28), (30, 80, 150), 'SemiBold')
    I[('w', 'white')] = Image.new('RGBA', (32, 40), (255, 255, 255, 255)); G = 3; x = y = G; hmax = 0; place = {}
    for k, im in sorted(I.items(), key=lambda q: (-q[1].size[1], q[0])):
        w, h = im.size
        if x + w + G > W: x, y, hmax = G, y + hmax + G, 0
        place[k] = (x, y); x += w + G; hmax = max(hmax, h)
    H = 4096 if y + hmax + G <= 4096 else 8192; at = Image.new('RGBA', (W, H), (128, 128, 128, 0)); uv = {}
    for k, (x, y) in place.items(): im = I[k]; at.paste(im, (x, y)); uv[k] = ((x + .5) / W, (y + .5) / H, (x + im.size[0] - .5) / W, (y + im.size[1] - .5) / H, im.size[0] / im.size[1])
    print('atlas', W, H, 'used', y + hmax, 'items', len(I)); return at, uv


if __name__ == '__main__':
    out = sys.argv[1]; work = os.environ['NK_WORK']; at, uv = build(work); a = np.asarray(at).copy(); k = a[..., 3] < 8; a[k, :3] = 90; save(a, out + '/signs.webp', hq=False); pickle.dump(uv, open(work + '/build/signs.pkl', 'wb')); bg = Image.new('RGBA', at.size, (120, 130, 120, 255)); bg.alpha_composite(at); bg.convert('RGB').crop((0, 0, 4096, 1500)).resize((1640, 600), Image.LANCZOS).save(work + '/tex/prev_signs.jpg')
