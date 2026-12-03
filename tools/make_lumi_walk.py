"""Lumis gångcykel som pixelsprites: kroppen från originalritningen (tools/lumi-walk-original.png, ruta 0),
tjocka ben och kängor med häl. Rörelsen följer hans referens-gif: hälen i först (tårna upp), kroppen sjunker
när foten tar i och lyfts när benen passerar, bakre foten trycker ifrån på tårna och svingar fram.
Kör: python3 tools/make_lumi_walk.py tools/lumi-walk-original.png dagag/web/static/spel/lumi-walk.png"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

FW, FH, N = 96, 108, 8
DARK, MID, BRIGHT = (14, 52, 22, 255), (43, 209, 70, 255), (65, 255, 90, 255)
src = np.array(Image.open(sys.argv[1]).convert("RGBA"))[:, :FW]   # originalet: 96 x 102 per ruta
CUT = 85
body = src[:CUT].copy()
row = np.where(body[CUT - 1, :, 3] > 0)[0]
body[CUT - 1, row.min():row.max() + 1] = BRIGHT
HIP_Y, HIPS = CUT - 4, (44, 54)
THIGH, SHIN = 9.0, 8.5
# ett ben, 8 rutor (två steg per varv): lår (+ = framåt), knäböj, fot (+ = tårna upp)
THI = [28, 14, -2, -18, -28, -12, 8, 22]
KNE = [2, 10, 4, 6, 26, 55, 40, 12]
FOO = [24, 0, 0, -10, -30, -8, 6, 18]

SS = 4                                   # ritas i 4x och skalas ner: rena pixelformer

def boot(ax, ay, fa):
    ux, uy = math.cos(fa), math.sin(fa); nx, ny = -uy, ux            # u = framåt, n = nedåt
    P = lambda a, b: (ax + a * ux + b * nx, ay + a * uy + b * ny)
    return [P(-4.5, -2), P(-5, 3.5), P(9, 4), P(11.5, 2.5), P(11, 0), P(6, -1.5), P(2, -3)]   # häl bak, tå fram

def leg_mask(hx, hy, i):
    """Ett ben som fylld form (lår, smalben, känga med häl), rastrerad i SSx och nerskalad."""
    th = math.radians(THI[i]); kn = math.radians(KNE[i])
    kx, ky = hx + THIGH * math.sin(th), hy + THIGH * math.cos(th)
    sa = th - kn
    ax, ay = kx + SHIN * math.sin(sa), ky + SHIN * math.cos(sa)
    # i stödfasen ligger foten mot marken (FOO); när benet svingar följer foten smalbenet,
    # annars pekar tårna in i benet och försvinner
    fa = (-sa + math.radians(15)) if KNE[i] >= 20 else math.radians(-FOO[i])
    shoe = boot(ax, ay, fa)
    im = Image.new("L", (FW * SS, (FH + 40) * SS), 0); d = ImageDraw.Draw(im)
    w = 10 * SS
    for (x0, y0), (x1, y1) in (((hx, hy - 3), (kx, ky)), ((kx, ky), (ax, ay))):
        d.line([(x0 * SS, y0 * SS), (x1 * SS, y1 * SS)], fill=255, width=w)
        for x, y in ((x0, y0), (x1, y1)):
            d.ellipse(((x * SS) - w / 2, (y * SS) - w / 2, (x * SS) + w / 2, (y * SS) + w / 2), fill=255)
    d.polygon([(x * SS, y * SS) for x, y in shoe], fill=255)
    a = np.array(im, dtype=float).reshape(FH + 40, SS, FW, SS).mean((1, 3)) > 127
    return a, max(p[1] for p in shoe)

def erode(m, n):
    for _ in range(n):
        m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1) \
              & np.roll(np.roll(m, 1, 0), 1, 1) & np.roll(np.roll(m, 1, 0), -1, 1) & np.roll(np.roll(m, -1, 0), 1, 1) & np.roll(np.roll(m, -1, 0), -1, 1)
    return m

def paint(fr, m, out, dy):
    """Lägg benet på bilden: 2 px kant i `out`, mörk fyllning inuti. Ovanför stammens nederkant syns inget ben."""
    inner = erode(m, 2)
    m = m.copy(); m[:CUT - 2] = False; inner = inner.copy(); inner[:CUT - 2] = False
    a = np.array(fr)
    for (mask, col) in ((m, out), (inner, DARK)):
        ys, xs = np.where(mask)
        ys = ys + dy; ok = (ys >= 0) & (ys < FH)
        a[ys[ok], xs[ok]] = col
    return Image.fromarray(a)

sheet = Image.new("RGBA", (FW * N, FH), (0, 0, 0, 0))
for i in range(N):
    j = (i + 4) % N
    back_first = THI[i] >= THI[j]
    bi, fi = (j, i) if back_first else (i, j)
    mb, lb = leg_mask(HIPS[0] if back_first else HIPS[1], HIP_Y, bi)
    mf, lf = leg_mask(HIPS[1] if back_first else HIPS[0], HIP_Y, fi)
    dy = int(round((FH - 1) - max(lb, lf)))             # foten i marken ger studsen
    fr = paint(Image.new("RGBA", (FW, FH), (0, 0, 0, 0)), mb, MID, dy)   # bakre benet
    b = body.copy()
    sway = [0, 1, 1, 0, 0, -1, -1, 0][i]                 # hatten släpar efter som halsduken
    if sway: b[:38] = np.roll(b[:38], sway, axis=1)
    fr.alpha_composite(Image.fromarray(b), (0, dy))
    fr = paint(fr, mf, BRIGHT, dy)                       # främre benet
    sheet.paste(fr, (i * FW, 0))
sheet.save(sys.argv[2], optimize=True)
big = []
for i in range(N):
    f = sheet.crop((i * FW, 0, (i + 1) * FW, FH)).resize((FW * 3, FH * 3), Image.NEAREST)
    bg = Image.new("RGBA", f.size, (2, 12, 4, 255)); bg.alpha_composite(f); big.append(bg)
big[0].save("/tmp/lumi-walk.gif", save_all=True, append_images=big[1:], duration=110, loop=0)
