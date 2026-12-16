"""A sunlit harbour beyond a tiled loggia. All artwork is built here."""
from functools import lru_cache
from math import cos, sin, pi
from random import Random

from PIL import Image

from lab.paint import Paint, SS

W = 2520
INK, INDIGO, TILE, BRASS = '#102438', '#193752', '#246068', '#de9d50'


def block(p, x, y, w, h, c):
    p.box(x, y, w, h, 0, c)


def fade(p, y0, y1, a, b):
    for y in range(y0, y1):
        t = (y-y0)/(y1-y0)
        block(p, 0, y, W, 1, tuple(round(i+t*(j-i)) for i, j in zip(a, b)))


def star(p, x, y, r, c, points=8):
    p.poly([(x+cos(a*pi/points)*r*(.52 if a%2 else 1),
             y+sin(a*pi/points)*r*(.52 if a%2 else 1))
            for a in range(2*points)], c)


def sky(p, rng):
    fade(p, 0, 320, (128, 112, 159), (255, 151, 111))
    fade(p, 320, 710, (255, 151, 111), (255, 226, 160))
    for r, c in [(138, '#ffae72'), (124, '#ffc478'), (108, '#ffe592'), (99, '#fff5bf')]:
        p.dot(589, 314, r, c)
    for x, y, s in [(274, 244, 1), (790, 350, .72), (1530, 307, 1.1),
                    (1687, 357, .6), (177, 402, .7), (2150, 393, 1.2)]:
        for j in range(9):
            p.oval(x+(j-4)*25*s, y, rng.uniform(28, 75)*s, rng.uniform(4, 29)*s, '#ffca8a')
        p.oval(x, y+10*s, 192*s, 8*s, '#ffe2a5')
        p.oval(x+50*s, y+32*s, 120*s, 2*s, '#ffdb93')
    for x, y, s in [(445, 322, .86), (530, 334, 1.15), (399, 298, .45),
                    (625, 278, .58), (1659, 298, 1.1), (1610, 264, .68)]:
        p.poly([(x+u*s, y+v*s) for u, v in [(-32, -5), (-19, -6), (0, 2), (14, -10),
                (29, -12), (12, -6), (1, 9), (-16, -2)]], '#77465e')
    for z, c in enumerate(('#e88e76', '#be706e', '#92637c')):
        path = [(x, 505+z*52+62*sin(x*.008+z*7)+rng.randrange(-25, 25))
                for x in range(-20, W+100, 49)]
        p.poly(path+[(W, 750), (0, 750)], c)


def dome(p, x, y, s):
    """Ribbed copper roof, lantern and a narrow arcade of windows."""
    p.line([(x, y-174*s), (x, y-98*s)], '#5d465f', 3)
    p.dot(x, y-174*s, 6*s, '#ffdf83')
    p.oval(x, y-124*s, 21*s, 25*s, '#33707a')
    block(p, x-23*s, y-125*s, 46*s, 39*s, '#fbb16a')
    for i in (-1, 0, 1):
        block(p, x+(i*13-4)*s, y-122*s, 8*s, 25*s, '#694361')
    p.oval(x, y, 115*s, 101*s, '#265465')
    for i, c in zip((1, .87, .56, .13, -.34, -.76, -.96),
                    ('#eaab6a', '#489490', '#367b81', '#306170', '#244360', '#203753')):
        path = [(x+115*s*i*sin(t*pi/60), y-101*s*cos(t*pi/60)) for t in range(31)]
        p.poly(path+[(x-115*s, y)]+[(x-115*s*sin(t*pi/60), y-101*s*cos(t*pi/60))
                                    for t in range(30, -1, -1)], c)
        p.line(path, '#e9a462', 2.5*s)
    block(p, x-115*s, y, 230*s, 190*s, '#f8ac6b')
    block(p, x-115*s, y, 79*s, 190*s, '#b35858')
    for i in range(-5, 6):
        xx = x+20*i*s
        p.oval(xx, y+26*s, 6*s, 10*s, '#443858')
        block(p, xx-6*s, y+26*s, 12*s, 37*s, '#443858')
    for dy in [0, 65]:
        block(p, x-122*s, y+dy*s, 244*s, 10*s, '#603a53')
        block(p, x-122*s, y+dy*s, 244*s, 4*s, '#ffd68d')


def tower(p, x, y, clock):
    # Two distinct landmarks: a blue dial and an open, vermilion lantern.
    block(p, x-49, y-58, 98, 781-y, '#ffc171')
    block(p, x-49, y-58, 30, 781-y, '#a44c53')
    for k in [-47, -17, 43]:
        block(p, x+k, y-44, 3, 765-y, '#e78150')
    p.poly([(x-58,y-52), (x, y-176), (x+58, y-52)], '#24506a')
    p.poly([(x-8, y-52), (x, y-176), (x+58, y-52)], '#398287')
    p.poly([(x+39, y-52), (x, y-176), (x+58, y-52)], '#e6ae6f')
    p.line([(x, y-198), (x, y-170)], '#754155', 3)
    p.dot(x, y-196, 5, '#ffda80')
    for dy in (-53, 42, 108):
        block(p, x-58, y+dy, 116, 11, '#51344e')
        block(p, x-58, y+dy, 116, 4, '#ffda80')
    for dx in [-28, 0, 28]:
        p.oval(x+dx, y+74, 7, 13, '#6d3f59')
        block(p, x+dx-7, y+74, 14, 26, '#6d3f59')
    if clock:
        for r, c in [(39, '#583b56'), (35, '#ffedaf'), (31, '#265065'), (28, '#67e4ff')]:
            p.dot(x, y, r, c)
        p.line([(x-15,y-7), (x,y), (x+3,y-21)], INK, 4)
        p.dot(x, y, 4, '#fff1b8')
    else:
        p.oval(x, y-16, 33, 23, '#4d344c')
        block(p, x-33, y-16, 66, 50, '#4d344c')
        for r, c in [(27,'#e99848'), (24,'#fff198'), (22,'#ab3234'), (20,'#ff3924')]:
            p.dot(x, y, r, c)
        p.oval(x-6, y-11, 8, 3, '#ffb661')
        p.dot(x+10, y-8, 2, '#fff8b8')
        for dx in (-29, 29):
            block(p, x+dx, y-12, 2, 27, BRASS)


def harbour(p, rng):
    for i in range(0, W+90, 36):
        h = rng.randint(56, 149)
        p.oval(i, 697-h, rng.randint(8, 19), h, '#415268')
    dome(p, 496, 539, 1.2)
    dome(p, 1609, 546, .77)
    dome(p, 1862, 476, 1.04)
    tower(p, 875, 456, False)
    tower(p, 1380, 560, True)
    x = -40
    while x < W:
        w, y = rng.randrange(48, 118), rng.randrange(611, 702)
        wall, side = rng.choice([('#ffc37d', '#c66550'), ('#ec8b5c', '#87415b'),
                                 ('#ffdd99', '#c86b58'), ('#c86352', '#7b3b55')])
        block(p, x, y, w, 750-y, wall)
        block(p, x, y, w*.29, 750-y, side)
        p.poly([(x-4, y), (x+16, y-23), (x+w-13, y-23), (x+w+5, y)], '#723852')
        p.line([(x, y), (x+w, y)], '#ffd387', 3)
        for j in range(y+12, 722, 29):
            for i in range(x+9, x+w-6, 18):
                block(p, i, j, 8, 16, rng.choice(['#443855', '#443855', '#ffeaaf']))
        x += w
    block(p, 0, 729, W, 22, '#533750')
    fade(p, 751, 945, (242, 131, 87), (38, 83, 109))
    for _ in range(890):
        x, y = rng.randrange(W), rng.randrange(752, 940)
        col = rng.choice(['#ce796c', '#ec9768', '#704966', '#46536e'])
        if abs(x-589) < rng.randrange(32, 164):
            col = rng.choice(['#ffe295', '#fff4b1', '#ffb65c'])
        p.oval(x, y, rng.randint(5, 45), rng.uniform(.6, 2.6), col)
    for x, y, s in [(356, 862, .95), (960, 805, .55), (1515, 875, 1.25), (2080, 833, .87)]:
        p.line([(x,y), (x,y-140*s)], INK, 3)
        p.poly([(x-5,y-133*s), (x-73*s,y-20*s), (x-5,y-13*s)], '#ffdf9c')
        p.poly([(x+4,y-120*s), (x+4,y-14*s), (x+53*s,y-20*s)], '#c94a40')
        p.poly([(x-98*s,y-8*s), (x+78*s,y-8*s), (x+56*s,y+9*s), (x-63*s,y+9*s)], INK)
        p.oval(x, y+16*s, 66*s, 2*s, '#e5a073')


def arch(p, left, right):
    x, r = (left+right)/2, (right-left)/2
    def edge(inset):
        return [(x-(r-inset)*cos(a*pi/160), 391-(319-inset)*sin(a*pi/160))
                for a in range(161)]
    p.poly([(left-1, 0), (left-1, 391)]+edge(0)+[(right+1, 391), (right+1, 0)], INK)
    for depth, color, width in [(-43, BRASS, 3), (-34, TILE, 9), (-22, INDIGO, 7),
                                (-12, BRASS, 2), (-3, '#e9b56a', 5)]:
        p.line(edge(depth), color, width)
    for a in range(3, 158, 5):
        xx, yy = edge(-22)[a]
        star(p, xx, yy, 5, '#f7c072', 4)


def pier(p, x, main):
    block(p, x-94, 0, 188, 963, INK)
    for u, w, c in [(-88, 12, INDIGO), (-65, 3, BRASS), (-55, 110, INDIGO),
                    (-47, 94, INK), (62, 3, BRASS), (74, 15, TILE), (89, 5, '#e8a852')]:
        block(p, x+u, 0, w, 920, c)
    for y in [73, 209, 498, 634, 770]:
        for w, col in [(44, TILE), (36, INK)]:
            p.poly([(x-w,y), (x,y-67), (x+w,y), (x,y+67)], col)
        star(p, x, y, 33, BRASS)
        star(p, x, y, 25, INDIGO)
        p.dot(x, y, 12, '#c07848')
    if main:
        for r,c in [(46, INK), (42, BRASS), (39, INK), (32, '#73f5b6')]:
            p.dot(x, 634, r, c)
        star(p, x, 634, 22, TILE)
        p.dot(x, 634, 5, '#ffebab')
    for y, w, h, c in [(313, 122, 12, BRASS), (325, 118, 63, INDIGO),
                        (334, 118, 4, TILE), (388, 110, 9, BRASS), (397, 100, 15, INK),
                        (414, 95, 5, BRASS), (854, 95, 6, BRASS), (860, 106, 22, TILE),
                        (882, 124, 50, INDIGO), (890, 124, 4, BRASS)]:
        block(p, x-w, y, 2*w, h, c)
    for k in range(-3, 4):
        star(p, x+32*k, 361, 15, '#f3ba66', 4)
        p.dot(x+32*k, 361, 5, INK)


def citrus(p, x, rng):
    def leaf(xx, yy, a, scale):
        def at(u,v):
            return xx+scale*(u*sin(a)+v*cos(a)), yy+scale*(v*sin(a)-u*cos(a))
        left = [at(t, 15*sin(pi*t/76)) for t in range(0,77,4)]
        right = [at(t,-15*sin(pi*t/76)) for t in range(76,-1,-4)]
        p.poly(left+right, INK)
        p.poly(left, rng.choice([TILE, '#2a776c', '#347d71']))
        p.line([at(0,0),at(65,0)], '#92a368', 1.4)

    # Keep the highest leaf below the moving clock, including its outer bezel.
    p.line([(x,865), (x+6,755), (x-10,694)], '#543446', 11)
    for i, (u, v) in enumerate([(-107,722), (90,700), (-26,685), (26,773), (-70,793)]):
        dx, dy = x+u, v
        p.line([(x,812-i*6), (x+.55*u,v+50), (dx,dy)], '#573848', 7)
        for j in range(5):
            leaf(dx, dy, (j-2)*.92+u*.009, rng.uniform(.68,.90))
        if i != 3:
            p.dot(dx, dy+16, 22, '#ca5429')
            p.dot(dx-4, dy+12, 18, '#f49429')
            p.dot(dx-9, dy+6, 6, '#ffca50')
            p.line([(dx,dy-10), (dx+2,dy-3)], '#a46d32', 5)
    p.poly([(x-72,845), (x+72,845), (x+48,935), (x-48,935)], '#a24845')
    p.poly([(x-21,845), (x+72,845), (x+48,935), (x-14,935)], '#dc6a46')
    block(p, x-79, 840, 158, 20, '#f6a75b')
    block(p, x-72, 860, 144, 5, '#65374b')
    for k in range(-2,3):
        star(p, x+k*22, 888, 10, '#ffdd88', 4)


@lru_cache(maxsize=1)
def plates():
    far = Image.new('RGB', (W*SS, 1080*SS))
    p = Paint(far)
    rng = Random(311)
    sky(p, rng)
    harbour(p, rng)
    close = Image.new('RGBA', far.size)
    q = Paint(close)
    for a, b in [(83, 1110), (1110, 2003), (2003, 3030)]:
        arch(q, a+94, b-94)
    for x in [83, 1110, 2003]:
        pier(q, x, x == 1110)
    for y, h, c in [(927, 12, '#ffcc80'), (939, 141, INK), (947, 5, BRASS),
                    (964, 107, INDIGO), (1065, 6, BRASS)]:
        block(q, 0, y, W, h, c)
    for x in range(0, W+65, 80):
        star(q, x, 1014, 47, TILE)
        star(q, x, 1014, 36, INK)
        star(q, x, 1014, 19, BRASS)
        star(q, x, 1014, 12, INDIGO)
    for x in (1675, 2391):
        citrus(q, x, Random(x))
    # Filter each plate just once, before the fractional camera translation.
    return tuple(im.resize((W, 1080), Image.Resampling.LANCZOS) for im in (far, close))


def draw(frame, brief):
    far, close = plates()
    d = 2*frame
    lo, rem = divmod(d, brief['depth_ratio'])
    view = far.crop((lo, 0, lo+1920, 1080))
    if rem:
        other = far.crop((lo+1, 0, lo+1921, 1080))
        view = Image.blend(view, other, rem/brief['depth_ratio'])
    wall = close.crop((d, 0, d+1920, 1080))
    view.paste(wall, mask=wall.getchannel('A'))
    return view
