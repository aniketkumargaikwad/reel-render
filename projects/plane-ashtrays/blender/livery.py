"""Paints the airliner's skin: tex/livery.png (colour), tex/livery_glow.png (lit windows), tex/livery_rough.png, tex/fin.png.
    python livery.py
Horizontal = nose-to-tail position, vertical = angle around the body (middle row = top of the fuselage)."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); rnd = random.Random(4)
W, H, Y0, Y1 = 8192, 3072, -23.0, 19.0
X = lambda y: (y - Y0) / (Y1 - Y0) * W
T = lambda th: (1 - (th + 180) / 360) * H          # th: degrees from the top, + on the right-hand side
MX, MY = W / (Y1 - Y0), H / 360 / 0.0340           # pixels per metre along / around
im = Image.new('RGB', (W, H), '#f4f2ee'); d = ImageDraw.Draw(im)
glow = Image.new('L', (W, H), 0); g = ImageDraw.Draw(glow); ro = Image.new('L', (W, H), 82); rg = ImageDraw.Draw(ro)
FONT = os.path.join(HERE, '..', '..', '..', 'coded-short', 'assets', 'fonts', 'Poppins-ExtraBold.ttf')

def edge(y, lift):                                 # colour line sweeps up toward the tail
    k = max(0.0, min(1.0, (-4.0 - y) / 13.0)); return 104 + lift - 96 * k * k * (3 - 2 * k)
for s in (-1, 1):
    ys = [Y0 + i * 0.1 for i in range(int((Y1 - Y0) * 10) + 1)]
    for col, lift in (('#f0893a', 0), ('#ffffff', 7), ('#1d3f7c', 9.5)):
        d.polygon([(X(y), T(s * max(0, edge(y, lift)))) for y in ys] + [(W, T(s * 180)), (0, T(s * 180))], fill=col)
# grey belly, soft grime
for s in (-1, 1):
    d.rectangle([X(-9), min(T(s * 158), T(s * 180)), X(13), max(T(s * 158), T(s * 180))], fill='#8d97ab')
seam = lambda a, b, w=3, c='#a9adb8': d.line([a, b], fill=c, width=w)
for k in range(24):                                # frames and stringers: panel lines with rivets
    y = 16.2 - k * 1.65; seam((X(y), 0), (X(y), H), 3)
    for r in range(0, H, 22): d.ellipse([X(y) + 9, r, X(y) + 12, r + 3], fill='#b4b7c1')
for th in (0, 38, 60, 88, 122, 150):
    for s in (-1, 1):
        seam((X(-20), T(s * th)), (X(15.5), T(s * th)), 2)
        for q in range(int(X(-20)), int(X(15.5)), 24): d.ellipse([q, T(s * th) + 7, q + 3, T(s * th) + 10], fill='#b9bcc6')
def rr(dr, y, th, w, h, r, **kw):                  # rounded rect in metres, centred
    x, t = X(y), T(th); dr.rounded_rectangle([x - w * MX / 2, t - h * MY / 2, x + w * MX / 2, t + h * MY / 2], r * MX, **kw)
DOORS = (14.0, 13.2 - 27.6)
for s in (-1, 1):
    y = 12.6
    while y > -12.6:                               # passenger windows: frame, glass, sky reflection, blind
        if not any(abs(y - q) < 0.75 for q in DOORS):
            rr(d, y, s * 72, 0.34, 0.46, 0.13, fill='#c9ccd4', outline='#8d92a0', width=3); rr(d, y, s * 72, 0.25, 0.36, 0.10, fill='#141c30')
            x, t = X(y), T(s * 72); d.polygon([(x - 18, t - 26), (x + 4, t - 34), (x - 8, t + 28), (x - 20, t + 20)], fill='#3f5f92'); rr(rg, y, s * 72, 0.25, 0.36, 0.10, fill=18)
            q = rnd.random()
            if q < 0.30:                           # blind partly down (upper edge is toward th=0)
                hh = rnd.choice([0.12, 0.2, 0.3]); t0 = T(s * 72) - s * 0 ; up = -1 if s < 0 else 1
                a, b = t + up * -0.18 * MY * -1, t; top = T(s * (72 - 0.18 / 0.034)); bot = T(s * (72 - (0.18 - hh) / 0.034)); d.rectangle([x - 0.125 * MX + 3, min(top, bot), x + 0.125 * MX - 3, max(top, bot)], fill='#e9e2d4')
            if q > 0.12: rr(g, y, s * 72, 0.25, 0.36, 0.10, fill=int(150 + 105 * rnd.random()))
        y -= 0.53
    for q in DOORS:                                # doors with handle, small window, red-tinted outline and steps text bar
        rr(d, q, s * 80, 0.98, 1.95, 0.16, outline='#5d6373', width=9); rr(d, q, s * 80, 0.90, 1.87, 0.13, outline='#d8dae0', width=3); rr(d, q, s * 68, 0.20, 0.26, 0.08, fill='#141c30', outline='#8d92a0', width=4); rr(d, q - 0.25, s * 84, 0.26, 0.09, 0.03, fill='#6c7282'); rr(g, q, s * 68, 0.18, 0.24, 0.07, fill=220)
    for q in (0.9, -0.2): rr(d, q, s * 72, 0.56, 0.98, 0.10, outline='#6c7282', width=5)
    for q in (8.5, -8.6): rr(d, q, s * 128, 1.7, 1.25, 0.10, outline='#0f2350', width=7); 
    # cockpit: three framed panes per side
    for pts in ([(17.55, 3), (16.85, 3), (16.70, 31), (17.35, 36)], [(17.28, 40), (16.62, 35), (16.42, 60), (16.98, 68)], [(16.90, 71), (16.34, 63), (15.98, 76), (16.42, 84)]):
        p = [(X(y), T(s * th)) for y, th in pts]; d.line(p + [p[0], p[1]], fill='#4b5162', width=26, joint='curve'); d.polygon(p, fill='#121a2e'); rg.polygon(p, fill=14); g.polygon(p, fill=70)
        c = [sum(q[k] for q in p) / 4 for k in (0, 1)]; d.polygon([(c[0] + (q[0] - c[0]) * 0.8, c[1] + (q[1] - c[1]) * 0.8) for q in (p[0], p[1])] + [(c[0], c[1])], fill='#4c74ab')
    for k in range(3): d.ellipse([X(16.2) + k * 40, T(s * (104 + k * 3)) - 9, X(16.2) + k * 40 + 18, T(s * (104 + k * 3)) + 9], fill='#6c7282')
def label(txt, size, y, th, s, col, italic=0.0):   # text that reads correctly on either side
    f = ImageFont.truetype(FONT, int(size * MY)); w = int(f.getlength(txt)) + 60; m = Image.new('L', (w, int(size * MY * 1.5)), 0); ImageDraw.Draw(m).text((30, 0), txt, font=f, fill=255)
    m = m.resize((int(m.width * MX / MY), m.height)); m = m.transpose(Image.FLIP_LEFT_RIGHT if s < 0 else Image.FLIP_TOP_BOTTOM); im.paste(col, (int(X(y) - m.width / 2), int(T(th * s) - m.height / 2)), m)
for s in (-1, 1):
    label('NIMBUS AIR', 1.12, 7.9, 43, s, '#1d3f7c'); label('N2000H', 0.52, -11.0, 47, s, '#1d3f7c')
# weathering: streaks running back from doors, hatches and the belly
gr = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(gr)
for _ in range(620):
    x, t, l = rnd.uniform(600, W), rnd.uniform(0, H), rnd.uniform(80, 520); gd.line([x, t, x - l, t + rnd.uniform(-3, 3)], fill=rnd.randint(10, 44), width=rnd.randint(1, 5))
im = Image.composite(Image.new('RGB', (W, H), '#6f6a80'), im, gr.filter(ImageFilter.GaussianBlur(3)))
im.save(os.path.join(HERE, 'tex', 'livery.png'), optimize=True); glow.save(os.path.join(HERE, 'tex', 'livery_glow.png'), optimize=True); ro.save(os.path.join(HERE, 'tex', 'livery_rough.png'), optimize=True)
# tail fin art: rising sun over a cloud line
F = 1024; fi = Image.new('RGB', (F, F), '#1d3f7c'); f = ImageDraw.Draw(fi)
for k, c in enumerate(('#2c5aa6', '#f0893a', '#ffb347', '#ffe0a0')): f.ellipse([300 + k * 48, 240 + k * 48, 860 - k * 48, 800 - k * 48], fill=c)
for k in range(9): f.ellipse([120 + k * 100, 610 + (k % 3) * 30, 330 + k * 100, 820 + (k % 3) * 30], fill='#f4f2ee')
f.rectangle([0, 740, F, F], fill='#f4f2ee')
for k in (330, 660): f.line([(0, k), (F, k)], fill='#16305f', width=4)
f.line([(300, 0), (300, F)], fill='#16305f', width=7)
fi.save(os.path.join(HERE, 'tex', 'fin.png')); im.resize((2048, 768)).save(os.path.join(HERE, '..', 'check', 'livery-small.png'))
