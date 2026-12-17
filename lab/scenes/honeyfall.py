"""Honeyfall. Two hanging nectar lamps in a night garden."""
from functools import lru_cache
from math import cos, pi, sin, sqrt, tau

import numpy as np
from PIL import Image, ImageDraw

from lab.paint import Paint, arc

GOLD, EDGE, INK = '#df9254', '#ffe6a3', '#211932'
TEAL, MINT = '#18adb2', '#70f1d7'


def star(p, x, y, r, fill):
    p.poly([(x+r*s*cos(i*pi/4)*.71, y+r*s*sin(i*pi/4))
            for i, s in enumerate([1, .28]*4)], fill)


def flower(p, x, y, r, colour):
    for j in range(6):
        a = j*tau/6
        p.poly(arc(x+.52*r*cos(a), y+.52*r*sin(a), r*.55, r*.26, a), colour)
        p.line([(x, y), (x+.73*r*cos(a), y+.73*r*sin(a))], '#ffb695', r*.044)
    p.dot(x, y, r*.28, '#9d435b')
    p.dot(x, y, r*.2, EDGE)


def foliage(p, rng, sign):
    # Twining leaves recede behind the lamps; asymmetry breaks the reflection.
    for pos, reach, angle, tone, shade in [
        (91, 930, -.38, '#155870', '#123952'), (7, 780, .53, '#207579', '#164456'),
        (1867, 1004, -.6, '#126066', '#0c414c'), (1962, 658, .5, '#158d84', '#104c58')]:
        def tip(t):
            return 540+sign*(533-261*t-92*sin(7*t+angle)), pos+(reach*t if pos < 900 else -reach*t)
        p.line([tip(t) for t in np.linspace(0, 1, 100)], tone, 4)
        for j in range(1, 18):
            t = j/18
            x, y = tip(t)
            a = (1.45+.98*(-1)**j+.43*sin(9*t))*(1 if pos < 900 else -1)
            r = rng.uniform(45, 98)*(1-.49*t)
            def petal(u, v):
                return (x+sign*r*(u*cos(a)-v*sin(a)), y+r*(u*sin(a)+v*cos(a)))
            end = petal(1.48, .16)
            p.poly([(x, y), petal(.3, -.31), petal(.8, -.33), end,
                    petal(.71, .29), petal(.45, .28)], tone)
            p.poly([(x, y), end, petal(.71, .29), petal(.45, .28)], shade)
            if j % 4 == 1:
                flower(p, x, y, r*.54, '#cc4963' if pos < 900 else '#e26571')


def canopy(p, y, sign):
    """A layered lotus finial. sign points away from its reservoir."""
    def roof(points, c):
        p.poly([(540+x, y+sign*v) for x, v in points], c)
    p.line([(540, y), (540, y+sign*249)], EDGE, 7)
    for i in range(-3, 4):
        x = 65*i
        w = 33+5*(3-abs(i))
        end = 145-17*abs(i)
        roof([(x-w, 15), (x-w, end*.49), (x, end), (x+w, end*.49), (x+w, 15)], GOLD)
        roof([(x-w+5, 18), (x-w+6, end*.49), (x, end-9), (x+w-6, end*.49),
              (x+w-5, 18)], '#692b4b' if i % 2 else '#343354')
        roof([(x-w+8, 22), (x, end-14), (x, 22)], '#a84850' if i % 2 else '#27556e')
        star(p, 540+x, y+sign*end*.48, end*.14, EDGE)
    for i, r in [(163, 17), (191, 7)]:
        p.dot(540, y+sign*i, r, GOLD)
        p.dot(540, y+sign*i, r*.73, INK)
        p.dot(540, y+sign*i, r*.53, MINT)


def lamp(p, top, side):
    outer, inner = (top, top+320) if side < 0 else (top+320, top)
    canopy(p, outer, side)
    for s in (-1, 1):
        for w, c in [(49, INK), (38, GOLD), (28, '#60324a'), (10, '#a3564d')]:
            p.line([(540+s*222, top-17), (540+s*222, top+337)], c, w)
        for i in range(10):
            x, y = 540+s*222, top+16+32*i
            p.poly([(x-11, y), (x, y-17), (x+11, y), (x, y+17)], '#f8b66d')
            p.dot(x, y, 5, '#8a3649')
        for w, c in [(22, INK), (13, GOLD), (7, '#6c3347')]:
            p.line([(540+s*(222+79*sin(a)), top+160+173*cos(a))
                    for a in np.linspace(0, pi, 80)], c, w)
        cx, cy = 540+s*285, top+160
        for r, col in [(51, INK), (46, GOLD), (40, '#3c2844'), (36, '#193052')]:
            p.dot(cx, cy, r, col)
        flower(p, cx, cy, 33, '#f46677')
        for h in [91, 229]:
            p.dot(cx-s*2, top+h, 12, GOLD)
            p.dot(cx-s*2, top+h, 8, MINT)
    # The wide collars and their little row of pearls.
    for y, sign in [(top, -1), (top+320, 1)]:
        t = y+sign*18
        for w, h, c in [(537, 47, INK), (528, 40, GOLD), (521, 32, '#532744'), (514, 22, '#9a4945')]:
            p.box(540-w/2, t-h/2, w, h, 10, c)
        for i in range(-10, 11):
            x = 540+24*i
            if i % 2:
                star(p, x, t, 11, EDGE)
            else:
                p.dot(x, t, 6, GOLD)
                p.dot(x, t, 3.6, EDGE)
        p.line([(340, y), (740, y)], INK, 9)
    for j, (margin, reach, colour) in enumerate([(220, 80, INK), (210, 76, GOLD), (192, 69, '#692d49')]):
        p.poly([(540+s*margin, inner-side*(38 if j < 2 else 41)) for s in (-1, 1)]
               +[(540+s*76, inner-side*reach) for s in (1, -1)], colour)
    for i in range(-3, 4):
        star(p, 540+32*i, inner-side*53, 10, EDGE)
    p.box(433, inner-side*78-15, 214, 30, 10, INK)
    p.box(439, inner-side*78-10, 202, 20, 8, GOLD)


@lru_cache(maxsize=1)
def garden():
    rng = np.random.default_rng(6635)
    y, x = np.ogrid[:1920, :1080]
    d = ((x-540)/460)**2+((y-960)/810)**2
    pool = np.exp(-d)
    glow = np.exp(-((x-540)/412)**2)*(np.exp(-((y-383)/328)**2)+np.exp(-((y-1540)/328)**2))
    sky = [13+18*pool+48*glow, 11+53*pool+16*glow, 40+59*pool+29*glow]
    rgb = np.stack(sky, axis=-1)+rng.normal(0, 1.8, (1920, 1080, 1))
    paper = Image.fromarray(rgb.astype('uint8')).resize((2160, 3840), Image.Resampling.BILINEAR)
    p = Paint(paper)
    for s in (-1, 1):
        # Gold dotted arcs, like the ribs of a night pavilion.
        for k in [392, 409, 444]:
            pts = [(540+s*k*cos(t), 960+900*sin(t)) for t in np.linspace(-pi/2, pi/2, 340)]
            p.line(pts, '#5a4059', 2.4)
        for t in np.linspace(-pi/2, pi/2, 149):
            p.dot(540+s*429*cos(t), 960+900*sin(t), 2.6, '#99624e')
        foliage(p, rng, s)
        for j in range(154):
            x, y = 540+s*rng.uniform(185, 510), rng.uniform(0, 1920)
            p.dot(x, y, rng.uniform(.7, 2.2), '#7c9bac')
    # Interlocking circles of a zodiac dial in the air gap.
    for a in (246, 256, 282):
        p.line(arc(540, 960, a, a, 0, 320)+[(540+a, 960)], '#46758c', 1.6)
    for i in range(84):
        t = tau*i/84
        p.line([(540+r*cos(t), 960+r*sin(t)) for r in (260, 278 if i % 7 == 0 else 268)],
               '#a48978', 3 if not i % 7 else 2)
    for t in np.linspace(0, tau, 12, endpoint=False):
        star(p, 540+298*cos(t), 960+298*sin(t), 11, '#9babbc')
    for j in (228, 1372):
        lamp(p, j, -1 if j == 228 else 1)
    bg = paper.resize((1080, 1920), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(bg)
    for y in (630, 1280):
        d.rectangle((446, y, 633, y+9), '#53ffe0')
    return bg


@lru_cache(maxsize=1)
def glass():
    x = np.arange(400)
    g = np.exp(-((x-199.5)/155)**2)
    stripes = np.column_stack([20+12*g, 39+32*g, 72+43*g])
    stripes[12:22] += [28, 40, 35]
    stripes[30:35] += [13, 27, 33]
    stripes[361:382] += [9, 21, 23]
    return np.broadcast_to(stripes.astype('uint8'), (320, 400, 3)).copy()


def nectar(f, rows, phase):
    # Opposite column pairs rise and fall together with zero net area change.
    t = tau*f/72+phase
    x = (np.arange(400)-199.5)/400
    wave = np.rint(6*sin(t)*np.sin(tau*x)+4*cos(1.5*t)*np.sin(2*tau*x)).astype(int)
    depth = np.arange(320)[:, None]-(320-rows+wave[None])
    liquid = glass().copy()
    b = np.clip(depth/rows, 0, 1)
    ridge = np.exp(-(depth/9)**2)
    wash = .5+.5*np.sin(9*x+2*t+depth*.028)
    for k, channel in enumerate([251-12*b+3*wash, 143+66*b+38*ridge+12*wash, 32+39*ridge+19*wash]):
        liquid[:, :, k] = np.where(depth >= 0, channel, liquid[:, :, k])
    im = Image.fromarray(liquid)
    pen = ImageDraw.Draw(im)
    for a in range(19):
        q = (a*.618+f/95+phase) % 1
        cx, cy = 24+(a*151 % 351)+6*sin(t+a), 308-(rows-34)*q
        r = (1.5+(a % 5))*sin(pi*q)
        if r > .65:
            pen.ellipse((cx-r, cy-r, cx+r, cy+r), '#ffe875' if a % 3 else '#ffab40')
    return im


@lru_cache(maxsize=3)
def pearl(rows):
    # A radial gradient, a little caustic and a bright reflection, all inside the contour.
    radius = sqrt(rows*400/pi)
    y, x = np.mgrid[-260:261, -260:261]/(2*radius)
    d = np.hypot(x, y)
    flare = np.exp(-((d-.9)/.077)**2)
    glow = np.clip((1.8-d)/.8, 0, 1)**3
    rgba = np.stack((251+0*d, 153+52*y+59*flare, 21+28*flare, 255*(d<1)), axis=2)
    rim = d >= 1
    rgba[rim] = np.column_stack([220+0*glow[rim], 108+0*glow[rim], 36+0*glow[rim], 82*glow[rim]])
    im = Image.fromarray(np.clip(rgba, 0, 255).astype('uint8'))
    p = Paint(im, (130, 130), radius)
    p.poly(arc(-.36, -.49, .34, .142, -.68), '#fffbda')
    p.dot(.05, -.69, .086, '#fff7c0')
    p.poly(arc(.32, .57, .33, .075, -.52), '#fff79f')
    return im.resize((261, 261), Image.Resampling.LANCZOS)


def moth(im, f, s):
    t = f*tau/288
    x, y = 540+s*(330+42*cos(4*t+s)), 960+237*sin(2*t+s*.81)
    flap = .69+.29*sin(f*.38+s)
    card = Image.new('RGBA', (440, 440))
    p = Paint(card, (110, 110))
    a = s*.56+.32*sin(t*4)
    def point(x, y):
        return (flap*x*cos(a)-y*sin(a), flap*x*sin(a)+y*cos(a))
    for k in (-1, 1):
        for index, (u, v, angle, width, height) in enumerate([(37, 31, .63, 47, 29), (49, -27, -.81, 68, 35)]):
            for ratio, colour in [(1, INK), (.93, EDGE), (.84, '#36c5b7' if index else '#4e66aa')]:
                p.poly([point(k*xx, yy) for xx, yy in arc(u, v, width*ratio, height*ratio, angle)], colour)
            for i, c in enumerate(['#2f345e', '#ff9367', EDGE]):
                p.poly([point(k*xx, yy) for xx, yy in arc(u+11, v, 14-i*4, 14-i*4, angle)], c)
        p.line([point(k*8, -29), point(k*13, -48), point(k*31, -55)], EDGE, 2)
        p.dot(*point(k*31, -55), 4, EDGE)
    p.poly(arc(0, 1, 11, 41, a), INK)
    p.poly(arc(0, 1, 7, 36, a), EDGE)
    p.dot(*point(0, -33), 9, '#532642')
    for i in range(4):
        p.dot(*point(0, i*10), 4, '#b05b49')
    tile = card.resize((220, 220), Image.Resampling.LANCZOS)
    im.paste(tile, (round(x)-110, round(y)-110), tile)


def draw(f, b):
    im = garden().copy()
    drops = list(zip(b['release_frames'], b['drop_rows']))
    span = b['flight_frames']
    supply = b['initial_rows'][0]-sum(h for a, h in drops if f >= a)
    received = b['initial_rows'][1]+sum(h for a, h in drops if f >= a+span)
    im.paste(nectar(f, supply, 0), (340, 228))
    im.paste(nectar(f, received, pi), (340, 1372))
    for s in (-1, 1):
        moth(im, f, s)
    for j, (a, h) in enumerate(drops):
        if a <= f < a+span:
            t = (f-a)/(span-1)
            r = sqrt(h*400/pi)
            x = 540+(-1)**j*48*sin(pi*t)
            y = 648+r+(624-2*r)*(.76*t+.24*t*t)
            orb = pearl(h)
            im.paste(orb, (round(x)-130, round(y)-130), orb)
    # Small detached ice-white stars are reflections on the case, never nectar.
    d = ImageDraw.Draw(im)
    for k in range(24):
        x = 540+(-1)**k*(136+k*37 % 39)
        y = 677+(k*173) % 571
        r = 2.5+6*(.5+.5*sin(f*.09+k*2.89))**3
        d.polygon([(x+r*s*cos(i*pi/4)*.69, y+r*s*sin(i*pi/4))
                   for i, s in enumerate([1, .26]*4)], '#fffdf2')
    return im
