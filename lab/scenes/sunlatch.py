"""Sunlatch. A tulip conservatory with a warm brass dial and a lifting glass cap."""
from functools import lru_cache
from math import cos, pi, radians, sin, tau
from random import Random

from PIL import Image

from lab.paint import Paint, arc, paper


INK = '#132e42'
BRASS = '#d68138'
GOLD = '#ffcd69'
PEACH = '#ffe699'
BLUE = '#216879'
X = 466
Y = 612


def ring(p, x, y, layers):
    for r, c in layers:
        p.dot(x, y, r, c)


def leaf(p, x, y, w, a, light=False):
    c, s = cos(a), sin(a)
    def pt(u, v):
        return x+w*(u*c-v*s), y+w*(u*s+v*c)
    left, right = ('#359579', '#90c270') if light else ('#104e56', '#258275')
    for side, colour in [(-1, left), (1, right)]:
        p.poly([pt(t, side*.20*sin(pi*t)) for t in (i/24 for i in range(25))], colour)
    p.line([pt(.02, 0), pt(.92, 0)], '#d1d878' if light else '#61ad83', 1.4)


def tulip(p, x, y, h, n, phase):
    size = h/5.5
    dx = 8*sin(phase+n)
    def stem(t):
        return x + dx*t + 24*cos(n)*sin(pi*t), y-h*t
    p.line([stem(k/25) for k in range(26)], '#0f5857', 9)
    p.line([stem(k/25) for k in range(26)], '#69b578', 3)
    for j in range(4):
        leaf(p, *stem(.05+.15*j), h*(.58-j*.065), -pi/2+(-1)**j*(.76+j*.11), j%2)
    a, b = stem(1)
    warm = n % 2
    rim, middle, light = (('#b23249', '#ff5b5d', '#ffb263') if warm else
                          ('#c04b39', '#ff9b2e', '#ffe085'))
    for i in (-1, 0, 1):
        p.poly(arc(a+i*size*.47, b, size*.56, size, i*.39), light)
        p.poly(arc(a+i*size*.47, b+size*.08, size*.52, size*.94, i*.39), middle)
    for sign in (-1, 1):
        p.poly(arc(a+sign*size*.36, b+size*.27, size*.47, size*.82, sign*.77), rim)
        p.poly(arc(a+sign*size*.31, b+size*.18, size*.405, size*.69, sign*.77), middle)
    p.oval(a, b+size*.33, size*.46, size*.64, light)
    p.oval(a, b+size*.21, size*.34, size*.53, middle)


def sky(p):
    rnd = Random(626)
    for x, y, r in [(210, 145, 70), (687, 113, 31), (1775, 210, 42), (962, 278, 58)]:
        for k in range(6):
            p.dot(x+(k-2)*r, y, r*(.65+.68*rnd.random()), '#fff0c3')
        p.box(x-r*4, y, 9*r, .65*r, r*.32, '#ffeabc')
    for x, y, s in [(433, 76, 1), (496, 54, .67), (547, 84, .48)]:
        p.line([(x-29*s, y-7*s), (x-11*s, y-4*s), (x, y+5*s),
                (x+11*s, y-7*s), (x+27*s, y-11*s)], '#923f45', 4*s)
    for i, shade in enumerate(['#f3b875', '#d58f62', '#67877b', '#367375']):
        ridge = [(x, 470+80*i+65*sin(x/165+i)+38*sin(x/78-i)) for x in range(0,1941,5)]
        p.poly([(0, 1080)]+ridge+[(1920, 1080)], shade)
    for x in range(0, 1921, 32):
        y = rnd.randrange(575, 837)
        p.poly([(x-34, 990), (x, y), (x+30, 990)], rnd.choice(['#1e6170', '#276872']))
    p.box(0, 869, 1920, 211, 0, '#174355')
    for _ in range(375):
        p.dot(rnd.randrange(1920), rnd.randrange(875, 1078), rnd.uniform(1, 5), '#247076')
    for x in (100, 825, 1861):
        for i in range(19):
            leaf(p, x, 980, rnd.uniform(90, 340), rnd.uniform(-2.65, -.48), i%3==0)


def gauge(p):
    p.box(151, 882, 633, 95, 25, INK)
    p.box(164, 901, 607, 50, 12, BRASS)
    p.box(178, 911, 579, 17, 7, GOLD)
    ring(p, X, 574, [(381, INK), (372, BRASS), (358, PEACH), (350, '#b75b36'),
                     (340, INK), (334, '#1c4759'), (322, '#123648')])
    for i in range(32):
        a = tau*i/32
        x, y = X+362*cos(a), 574+362*sin(a)
        ring(p, x, y, [(7, '#9a5234'), (4, GOLD)])
    for i in range(-75, 76, 3):
        a = radians(i)
        u, v = sin(a), -cos(a)
        t = 264 if i % 15 == 0 else 278
        p.line([(X+u*t, Y+v*t), (X+u*288, Y+v*288)],
               '#a5e2cb' if i < 0 else GOLD, 4 if t == 264 else 2)
    for side in (-1, 1):
        x, y = X+side*231, 622
        if side < 0:
            p.dot(x, y, 37, '#bee7d3')
            p.dot(x+15, y-11, 34, '#123648')
            for u, v in [(38, 7), (4, -18), (-4, 6)]:
                p.dot(x+u, y+v, 3, GOLD)
        else:
            ring(p, x, y, [(28, BRASS), (24, GOLD)])
            for i in range(12):
                a = tau*i/12
                p.line([(x+33*cos(a), y+33*sin(a)), (x+45*cos(a), y+45*sin(a))], PEACH, 4)
    for i in range(3):
        p.line([(X-138+i*9, 650+i*10), (X-106+i*9, 655+i*10)], BRASS, 5)
        p.line([(X+138-i*9, 650+i*10), (X+106-i*9, 655+i*10)], BRASS, 5)
    for h, colour in [(63, GOLD), (56, BRASS), (49, '#142434'), (43, '#294857')]:
        p.box(X-123-h, 770-h, 246+2*h, 2*h, h, colour)
    for s in (-1, 1):
        for j in range(3):
            x = X+s*(37+j*19)
            p.line([(x-s*9, 758), (x+s*2, 770), (x-s*9, 782)], '#729589', 4)
        x = X+s*99
        y = 858
        p.line([(x-31, y+9), (x, y-7), (x+31, y+9)], GOLD, 6)
        p.line([(x-30, y+10+(s+1)*7), (x+30, y+10+(s+1)*7)], GOLD, 5)


def house(p):
    p.box(897, 506, 866, 424, 13, INK)
    p.box(918, 530, 824, 348, 8, '#3b9484')
    for j in range(6):
        x = 922+j*136
        p.box(x, 546, 136, 306, 3, '#6ec1a1')
        p.poly([(x, 546), (x+116, 546), (x, 719)], '#98d2a8')
        p.poly([(x+136, 601), (x+136, 677), (x, 879), (x, 806)], '#89c9a3')
    rnd = Random(2009)
    for j in range(84):
        leaf(p, 956+rnd.randrange(751), 869, rnd.uniform(85, 253), rnd.uniform(-1.93, -1.15))
    for j in range(7):
        x = 922+j*136
        p.box(x-8, 538, 16, 350, 0, INK)
        p.box(x-4, 539, 4, 349, 0, GOLD)
    for y, w, h, c in [(506, 880, 11, '#932664'), (517, 879, 8, INK), (525, 862, 13, BRASS),
                       (525, 862, 4, GOLD), (538, 860, 10, INK), (862, 880, 60, INK),
                       (875, 872, 14, GOLD), (890, 872, 17, BRASS), (908, 822, 36, INK)]:
        p.box(1330-w/2, y, w, h, 0, c)
    for i in range(15):
        x = 936+i*56
        p.poly([(x-13, 924), (x, 914), (x+13, 924), (x, 934)], '#528e83')


@lru_cache(maxsize=1)
def base():
    p = Paint(paper((246, 142, 93), (255, 237, 151), 12902).copy())
    sky(p)
    gauge(p)
    house(p)
    for x in range(32, 1920, 55):
        for i in (1, -1):
            leaf(p, x, 1086, 66+47*cos(x)**2, -pi*.5+i*.67, x % 4 == 0)
    return p.im, p.finish()


def dial(p, angle, stops, phase):
    for pin, ink in zip(stops, ('#16ecfc', '#ffde12')):
        a = radians(pin)
        x, y = X+306*sin(a), Y-306*cos(a)
        ring(p, x, y, [(28, INK), (25, BRASS), (22, INK), (18, ink)])
    a = radians(angle)
    x, y = X+238*sin(a), Y-238*cos(a)
    for w, col in [(33, INK), (26, GOLD), (14, '#ba43f4')]:
        p.line([(X, Y), (x, y)], col, w)
    ring(p, x, y, [(30, INK), (27, GOLD), (23, INK), (19, '#4358ff')])
    for j in range(16):
        a = phase+j*tau/16
        p.poly(arc(X+54*cos(a), Y+54*sin(a), 18 if j%2 else 28, 8, a, 22), GOLD)
    ring(p, X, Y, [(57, INK), (52, BRASS), (47, GOLD), (36, INK), (25, '#ff3653')])


def bolt(p, opened):
    x = X+(99 if opened else -99)
    for w, col in [(42, INK), (38, BRASS), (33, PEACH), (26, INK), (21, '#b4f725')]:
        p.box(x-w, 770-w, 2*w, 2*w, w*.4, col)
    for side in (-1, 1):
        p.box(x+side*30-2, 754, 4, 32, 2, BRASS)


def cap(p, lift):
    y = 506-lift
    # The sky and two telescoping columns are revealed only by the raised cap.
    if lift:
        p.box(921, y-2, 818, lift+1, 0, '#89ddc7')
        for x in (940, 1720):
            for w, c in [(23, INK), (17, BRASS), (11, GOLD), (5, PEACH)]:
                p.box(x-w, y-5, 2*w, lift+4, 1, c)
    for j in range(10):
        x = 895+j*87
        a, z = (x, y-27), (x+87, y-27)
        peak = (1330, y-245)
        p.poly([a, z, peak], ['#278ba0', '#47b3b6', '#3298a6', '#6ac8be', '#a0d7b6',
                              '#67c3b5', '#429cac', '#2b8398', '#24718b', '#266e81'][j])
        p.line([a, peak], INK, 9)
        p.line([a, peak], '#91d5ba', 4)
    for i in range(1, 5):
        u = i*.2
        p.line([(895+435*u, y-27-218*u), (1765-435*u, y-27-218*u)], INK, 6)
    for w, c in [(40, INK), (29, BRASS), (16, GOLD), (5, PEACH)]:
        p.line([(875, y-17), (1330, y-246), (1785, y-17)], c, w)
    for i in (-1, 1):
        p.line([(1330+i*19, y-251), (1330+i*75, y-286), (1330+i*91, y-262)], INK, 8)
        p.dot(1330+i*91, y-262, 9, GOLD)
    for i in range(9):
        x = 1330+(i-4)*92
        ring(p, x, y-28, [(20, INK), (15, BRASS), (10, PEACH)])
    for h, col in [(27, INK), (20, BRASS), (16, INK), (11, '#fffdf0')]:
        p.box(861, y-h, 938, h-.5, 0, col)
    # A little stained-glass sun is fixed to the cap, not the lintel.
    t = y-225
    for i in range(12):
        a = tau*i/12
        p.poly(arc(1330+47*cos(a), t+47*sin(a), 20, 7, a), INK)
        p.poly(arc(1330+47*cos(a), t+47*sin(a), 17, 4, a), GOLD)
    ring(p, 1330, t, [(43, INK), (38, GOLD), (29, INK), (22, '#fc244f')])


@lru_cache(maxsize=16)
def top(lift):
    p = Paint(base()[0].crop((2*848, 2*70, 2*1812, 2*522)), origin=(-848, -70))
    cap(p, lift)
    return p.im.resize((964, 452), Image.Resampling.LANCZOS)


@lru_cache(maxsize=4)
def slider(opened):
    p = Paint(base()[0].crop((2*298, 2*709, 2*634, 2*831)), origin=(-298, -709))
    bolt(p, opened)
    return p.im.resize((336, 122), Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def greenhouse():
    p = Paint(base()[0].crop((2*885, 2*549, 2*1775, 2*862)), origin=(-885, -549))
    for j in range(6):
        tulip(p, 990+j*136, 856, [181, 237, 199, 238, 215, 182][j], j, 0)
    return p.im.resize((890, 313), Image.Resampling.LANCZOS)


def control(f, b):
    # The painter has an explicit cam schedule, the verifier has only observed angles.
    first = 20 if b['controller'] == 'two-stop' else 8
    t = (f-first) % 144
    rise = (0, 3, 9, 18, 30, 45, 63, 81, 96, 108, 117, 123, 126)
    if t < 72:
        return True, rise[min(12, t+1)]
    return False, 126-rise[min(12, t-71)]


def draw(frame, b, *, angle=None, stops=None, latch=None, height=None):
    phase = tau*(frame-7.5)/144
    opened, lift = control(frame, b)
    img = base()[1].copy()
    img.paste(top(lift if height is None else height), (848, 70))
    img.paste(slider(opened if latch is None else latch), (298, 709))
    img.paste(greenhouse(), (885, 549))
    p = Paint(base()[0].crop((2*185, 2*263, 2*747, 2*704)), origin=(-185, -263))
    dial(p, 60*sin(phase) if angle is None else angle,
         b['stops_deg'] if stops is None else stops, phase)
    img.paste(p.im.resize((562, 441), Image.Resampling.LANCZOS), (185, 263))
    return img
