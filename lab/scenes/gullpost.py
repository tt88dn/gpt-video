"""An imaginary maritime postal chart. Coordinates are chart pixels, never GPS."""
from bisect import bisect_right
from functools import lru_cache
from itertools import accumulate
from math import cos, dist, pi, sin, tau
from random import Random

from PIL import Image, ImageFont

from lab.paint import Paint, SS

DARK = '#0b2334'
INK = '#0e3444'
GOLD = '#ffc061'
LIGHT = '#ffedc0'
MINT = '#95dbbd'


@lru_cache(maxsize=4)
def sea_lane(buoys):
    # One sample per quarter pixel in x, finer than the output raster.
    points = []
    for i in range(6001):
        t = i/6000
        points.append((210+i/4, 740-385*t-200*sin(tau*t)+53*sin(2*tau*t)))
    steps = [dist(a, b) for a, b in zip(points, points[1:])]
    length = list(accumulate(steps, initial=0.0))
    stations = [length[(x-210)*4] for x in buoys]
    return points, length, stations


def locate(lane, distance):
    points, lengths, _ = lane
    i = max(0, min(len(points)-2, bisect_right(lengths, distance)-1))
    u = (distance-lengths[i])/(lengths[i+1]-lengths[i])
    return tuple(a+(b-a)*u for a, b in zip(points[i], points[i+1]))


def position(f, b, lane):
    u = f/(b['frames']-1)
    stops = lane[2]
    if b['timing'] == 'bells':
        beat = u*(len(stops)-1)
        slot = min(int(beat), len(stops)-2)
        return stops[slot]+(beat-slot)*(stops[slot+1]-stops[slot])
    return stops[-1]*u


def label(p, x, y, words, size, spacing, color):
    font = ImageFont.load_default(size=size*SS)
    advances = [font.getlength(ch)/SS+spacing for ch in words]
    x -= (sum(advances)-spacing)/2
    for ch, step in zip(words, advances):
        p.d.text(p.xy(x, y), ch, fill=color, font=font, anchor='lm')
        x += step


def diamond(p, x, y, r, color):
    p.poly([(x, y-r), (x+r*.66, y), (x, y+r), (x-r*.66, y)], color)


def shimmer(p, x, y, r, color):
    p.poly([(x, y-r), (x+r*.22, y-r*.21), (x+r*.85, y), (x+r*.22, y+r*.21),
            (x, y+r), (x-r*.22, y+r*.21), (x-r*.85, y), (x-r*.22, y-r*.21)], color)


def island(p, x, y, w, h, seed):
    """Cut nested shallow-water contours, sunward beach and dune."""
    phase = Random(seed).uniform(0, tau)
    def coast(scale, dy):
        path = []
        for i in range(224):
            t = tau*i/224
            r = 1+.11*sin(3*t+phase)+.074*cos(5*t+phase)+.04*sin(11*t)
            path.append((x+scale*w*r*cos(t), y+scale*h*r*sin(t)+dy))
        return path+[path[0]]
    for k, ink in [(1.43, '#317584'), (1.31, '#4e9d98')]:
        p.line(coast(k, 0), ink, 1.6)
    for k, drop, ink in [(1.21, 0, '#347e81'), (1.13, 0, '#60af9c'),
                         (1.02, 9, '#193f45'), (1, 6, '#ac7440'), (1, 0, '#ffdf8e'),
                         (.84, -2, '#c0c877'), (.68, -4, '#77ac75')]:
        p.poly(coast(k, drop), ink)
    for i in range(3):
        j = seed+i*9
        u, v = x+1.3*w*cos(j), y+1.32*h*sin(j)
        p.oval(u, v, 10, 5, '#45918d')
        p.oval(u, v-2, 6, 3, '#ffc970')


def peak(p, x, y, w, h):
    p.poly([(x-w, y), (x, y-h), (x+w, y), (x+w*.23, y+h*.07)], '#114451')
    p.poly([(x-w, y), (x, y-h), (x-w*.16, y-h*.32),
            (x+w*.04, y-h*.39), (x+w*.23, y+h*.07)], '#338674')
    p.poly([(x-w, y), (x, y-h), (x-w*.28, y-h*.33)], '#83ba80')
    p.poly([(x-w*.5, y-h*.50), (x, y-h), (x+w*.42, y-h*.58),
            (x+w*.13, y-h*.7), (x, y-h*.54), (x-w*.1, y-h*.62)], LIGHT)
    for i in range(5):
        p.line([(x+w*(.17+i*.092), y-h*.27), (x+w*(.30+i*.092), y-h*.08)],
               '#2e6862', 1.8)


def forest(p, x, y, count, seed):
    g = Random(seed)
    for i in range(count):
        xx, yy = x+g.uniform(-50, 50), y+g.uniform(-13, 13)
        h = g.uniform(21, 48)
        p.line([(xx, yy), (xx, yy-h)], DARK, 3)
        for dy in [0, -h*.23]:
            p.poly([(xx-h*.27, yy+dy-h*.1), (xx, yy+dy-h*.86),
                    (xx+h*.27, yy+dy-h*.1)], '#0d5051')
            p.poly([(xx-h*.27, yy+dy-h*.1), (xx, yy+dy-h*.86),
                    (xx-h*.07, yy+dy-h*.1)], '#3c9070')


def outpost(p):
    for y in [641, 655]:
        p.line([(176, y), (213, 736)], '#523b32', 9)
    for k in range(11):
        x, y = 179+3.2*k, 647+8*k
        p.line([(x-15, y+6), (x+15, y-6)], '#fbb86d', 7)
    p.box(114, 565, 115, 72, 2, LIGHT)
    p.box(181, 565, 48, 72, 2, '#d39854')
    p.poly([(94, 575), (128, 522), (211, 522), (247, 575)], '#873d35')
    p.poly([(94, 575), (128, 522), (211, 522), (180, 575)], '#ee7341')
    p.line([(125, 523), (212, 523), (247, 575)], '#ffd270', 5)
    for x in (127, 194, 212):
        p.box(x, 589, 10, 22, 3, INK)
    p.box(151, 588, 18, 49, 4, INK)
    p.box(130, 537, 41, 26, 1, LIGHT)
    p.line([(130, 537), (150, 553), (171, 537)], '#aa5433', 3)
    p.line([(150, 520), (150, 467)], DARK, 4)
    p.poly([(150, 465), (205, 476), (150, 492)], GOLD)


def lighthouse(p):
    x, y = 1724, 245
    p.oval(x, y, 51, 11, '#3c7058')
    p.poly([(x-38, y), (x-20, y-119), (x+20, y-119), (x+38, y)], LIGHT)
    for i in (1, 3):
        h = 24*i
        p.poly([(x-38+.15*h, y-h), (x-38+.15*(h+24), y-h-24),
                (x+38-.15*(h+24), y-h-24), (x+38-.15*h, y-h)], '#e67e3e')
    p.box(x-9, y-24, 18, 24, 3, DARK)
    p.box(x-36, y-124, 72, 9, 1, INK)
    p.box(x-20, y-154, 40, 30, 1, GOLD)
    for i in [-20, -7, 7, 20]:
        p.line([(x+i, y-154), (x+i, y-124)], INK, 3)
    p.poly([(x-32, y-155), (x, y-181), (x+32, y-155)], '#f28a42')
    p.dot(x, y-181, 5, LIGHT)


def compass(p, x, y):
    for r, color in [(133, '#408387'), (129, DARK), (126, '#427c7a'),
                     (124, '#113b4c'), (110, '#e7b96a'), (108, '#15384b')]:
        p.dot(x, y, r, color)
    for n in range(64):
        a = n*pi/32
        start = 86 if n % 4 == 0 else 95
        p.line([(x+u*cos(a), y+u*sin(a)) for u in [start, 106]], '#d5a462', 2)
    for n in [1, 3, 5, 7, 0, 2, 4, 6]:
        a = n*pi/4
        length = 77 if n%2 else 104
        top = x+length*cos(a), y+length*sin(a)
        for d, color in [(-1, LIGHT), (1, '#bf7f44')]:
            base = (x+cos(a+d*pi/4)*26, y+sin(a+d*pi/4)*26)
            p.poly([(x, y), top, base], color)
    p.dot(x, y, 16, DARK)
    p.dot(x, y, 10, GOLD)
    label(p, x, y-151, 'N', 25, 0, LIGHT)


def banner(p):
    p.box(70, 67, 532, 164, 9, GOLD)
    p.box(73, 70, 526, 158, 7, DARK)
    p.box(80, 77, 512, 144, 4, '#905b31')
    p.box(81, 78, 510, 142, 4, '#112d3d')
    label(p, 336, 105, 'THE  KITE  ISLES', 19, 7, GOLD)
    label(p, 336, 151, 'GULLPOST', 61, 10, LIGHT)
    label(p, 336, 199, 'AN  IMAGINARY  CHART', 18, 5, MINT)
    for x in (119, 553):
        diamond(p, x, 149, 19, GOLD)
        diamond(p, x, 149, 10, INK)


def birds(p, x, y, scale):
    for u, v, s in [(0, 0, 1), (55, -34, .73), (-58, -15, .54)]:
        p.poly([(x+(u+i*s)*scale, y+(v+j*s)*scale)
                for i, j in [(-35, -9), (-12, -11), (1, -4), (15, -15),
                             (31, -14), (13, -9), (1, 5), (-14, -5)]], LIGHT)


def leviathan(p, x, y):
    """A gentle spouting whale, like a margin illustration on an atlas."""
    p.oval(x, y+42, 175, 16, '#3d8183')
    p.oval(x, y+43, 149, 8, '#88c7aa')
    p.poly([(x-113, y-22), (x-50, y-42), (x+23, y-14), (x+84, y+7),
            (x+126, y-10), (x+155, y-59), (x+157, y+1), (x+123, y+34),
            (x-40, y+49), (x-106, y+34)], DARK)
    p.oval(x-71, y, 91, 52, DARK)
    p.oval(x-88, y+20, 71, 28, '#73bea9')
    p.oval(x-75, y+2, 84, 33, DARK)
    p.poly([(x+149, y-28), (x+95, y-45), (x+75, y-81), (x+119, y-75),
            (x+148, y-52), (x+171, y-83), (x+213, y-91), (x+191, y-51)], DARK)
    p.line([(x-148, y-22), (x-110, y-42), (x-65, y-46), (x+20, y-16)], '#6fb4aa', 4)
    p.dot(x-106, y-4, 7, LIGHT)
    p.dot(x-105, y-4, 4, INK)
    for d in range(4):
        p.line([(x-112+d*42, y+52+d%2*9), (x-30+d*42, y+52+d%2*9)], MINT, 3)


def spout(p, x, y, f):
    for s in (-1, 1):
        for j in range(2):
            p.line([(x-42+s*(40+17*j)*i/22,
                     y-59-(52+19*j+10*sin(f*.09+j))*sin(i*pi/32)) for i in range(23)], MINT, 3)
            u = ((f+12*j+5*s) % 32)/32
            p.dot(x-42+s*(40+17*j+21*u), y-95-j*12+31*u*u, 4-2*u, MINT)


@lru_cache(maxsize=2)
def chart(buoys):
    page = Image.new('RGB', (1920*SS, 1080*SS), INK)
    p = Paint(page)
    rng = Random(71)
    for y in range(1080):
        t = .5-.5*cos((y+110)*tau/1240)
        p.line([(0, y), (1920, y)], (15, int(47+38*t), int(69+25*t)), 2)
    for x in range(60, 1870, 120):
        p.line([(x, 36), (x, 1044)], '#316073', 1)
    for y in range(60, 1030, 120):
        p.line([(36, y), (1884, y)], '#316073', 1)
    for _ in range(520):
        x, y = rng.randint(65, 1855), rng.randint(54, 1026)
        w = rng.randint(6, 20)
        p.line([(x+i*w/10, y+2.7*sin(i*pi/10)) for i in range(-10, 11)],
               rng.choice(('#336f79', '#31737e', '#47888a')), 1.5)
    for x, y, w, h, seed in [(178, 607, 115, 65, 47), (583, 847, 234, 119, 16),
                             (1020, 264, 205, 104, 25), (1710, 224, 127, 70, 20),
                             (1374, 185, 49, 27, 50), (885, 747, 37, 19, 5)]:
        island(p, x, y, w, h, seed)
    for x, y, w, h in [(468, 840, 104, 125), (586, 847, 136, 223), (680, 866, 90, 159),
                        (933, 261, 90, 148), (1033, 257, 112, 191), (1130, 286, 91, 119)]:
        peak(p, x, y, w, h)
    for x, y in [(441, 857), (566, 901), (681, 886), (946, 293),
                 (1071, 306), (1374, 195), (1660, 233)]:
        forest(p, x, y, 9, x)
    outpost(p)
    lighthouse(p)
    compass(p, 1691, 851)
    banner(p)
    leviathan(p, 1175, 907)
    birds(p, 286, 363, 1)
    birds(p, 1460, 312, .84)
    birds(p, 869, 112, .6)
    for x, y, text in [(178, 848, 'LETTER BAY'), (1050, 440, 'TWIN REEF'),
                       (1746, 493, 'WICK POINT'), (583, 998, 'PAPER PEAKS')]:
        p.box(x-110, y-16, 220, 32, 15, INK)
        label(p, x, y, text, 20, 4, LIGHT)
    # Two nested rules, with notched marginal scales, like the edges of a print.
    for d, color, w in [(8, DARK, 21), (19, GOLD, 3), (34, '#e2b46a', 2)]:
        p.line([(d, d), (1920-d, d), (1920-d, 1080-d), (d, 1080-d), (d, d)], color, w)
    for i in range(53, 1890, 32):
        for y in (27, 1053):
            p.line([(i, y), (i+16, y)], '#c79859', 5)
    for i in range(53, 1040, 32):
        for x in (27, 1893):
            p.line([(x, i), (x, i+16)], '#c79859', 5)
    for x in (28, 1892):
        for y in (28, 1052):
            p.dot(x, y, 19, DARK)
            diamond(p, x, y, 16, GOLD)
    lane = sea_lane(buoys)
    for s in range(0, int(lane[1][-1]), 28):
        a, b = locate(lane, s), locate(lane, min(s+14, lane[1][-1]))
        p.line([a, b], INK, 11)
        p.line([a, b], MINT, 5)
    for s in lane[2]:
        x, y = locate(lane, s)
        for r, ink in [(15, DARK), (12, LIGHT), (8, INK)]:
            p.dot(x, y, r, ink)
    return page


def draw(frame, brief):
    marks = tuple(brief['buoys_x'])
    lane = sea_lane(marks)
    p = Paint(chart(marks).copy())
    spout(p, 1175, 907, frame)
    # Wick Point answers the courier on the final approach.
    glow = max(0, (frame-309)/50)
    for i in [-1, 1]:
        for j in [-1, 0, 1]:
            p.line([(1724+i*d, 106+j*.35*d) for d in (28, 31+54*glow)], GOLD, 1+4*glow)
    p.dot(1724, 106, 3+10*glow, '#fff3c9')
    s = position(frame, brief, lane)
    x, y = locate(lane, s)
    trail = lane[0][:bisect_right(lane[1], s):20]+[(x, y)]
    p.line(trail, DARK, 13)
    p.line(trail, GOLD, 7)
    for stop in lane[2]:
        if s >= stop:
            u, v = locate(lane, stop)
            for r, color in [(15, DARK), (12, GOLD), (7, LIGHT)]:
                p.dot(u, v, r, color)
            age = (s-stop)/170
            if age < 1:
                for n in range(6):
                    dx = (18+47*age)*cos(n*pi/3)
                    dy = (18+47*age)*sin(n*pi/3)
                    shimmer(p, u+dx, v+dy, 9*(1-age), GOLD)
    for i, (u, v) in enumerate([(298, 481), (687, 220), (1318, 397), (1580, 616),
                                 (846, 667), (984, 856), (305, 943), (1482, 772)]):
        shimmer(p, u, v, 7+5*sin(frame*.081+i*3.5), LIGHT)
    # The chosen colour is also the physical wax rim the decoder can locate.
    p.oval(x+3, y+8, 46, 45, '#173043')
    for r, color in [(47, DARK), (43, LIGHT), (39, '#ff2747')]:
        p.dot(x, y, r, color)
    p.box(x-24, y-16, 48, 32, 4, LIGHT)
    p.line([(x-23, y-13), (x, y+4), (x+23, y-13)], '#ac283f', 4)
    return p.finish()
