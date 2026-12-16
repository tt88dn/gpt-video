"""Fanlight: a folding mountain panorama, twelve jewels and a swaying silk knot."""
from functools import lru_cache
from math import pi, tau, sin, cos, radians

from lab.paint import Paint, paper, arc

INK, NIGHT, VIOLET, PLUM = '#1a1734', '#30214a', '#55335f', '#75345e'
GOLD, HONEY, SILK, SNOW = '#d28a4a', '#ffca73', '#fff3be', '#fff8ec'
RED, CHERRY, PINK, PEACH = '#ac303b', '#f24b44', '#ff896c', '#ffd3a1'
WAVE, REEF, WATER, BLUE = '#164061', '#276080', '#5487a1', '#7c9bab'


def petal(p, x, y, size, a, c):
    pts = [(0, 0), (-.26, -.23), (-.4, -.57), (-.31, -.9), (-.11, -1),
           (0, -.83), (.17, -1), (.39, -.76), (.33, -.34), (.19, -.09)]
    p.poly([(x+size*(i*cos(a)-j*sin(a)), y+size*(i*sin(a)+j*cos(a))) for i, j in pts], c)


def plum(p, x, y, size, a):
    for k in range(5):
        theta = a + k*tau/5
        for z, c in [(1, RED), (.9, PINK), (.66, PEACH), (.45, CHERRY)]:
            petal(p, x, y, size*z, theta, c)
    for k in range(9):
        theta = a + k*tau/9
        r = (.31+.1*(k % 2))*size
        v = (x+r*cos(theta), y+r*sin(theta))
        p.line([(x, y), v], SILK, size*.035)
        p.dot(*v, .047*size, SILK)
    p.dot(x, y, .12*size, GOLD)


@lru_cache(maxsize=1)
def garden():
    p = Paint(paper((25, 19, 56), (130, 49, 70), 513).copy())
    for r, c in [(738, VIOLET), (734, NIGHT), (709, VIOLET), (705, NIGHT), (687, VIOLET)]:
        p.dot(960, 501, r, c)
    for k in range(144):
        a = tau*k/144
        p.dot(960+721*cos(a), 501+721*sin(a), 6 if k % 3 else 10, GOLD)
    for k in range(113):
        x, y = (k*367) % 1912, (k*233) % 995
        s = 3+4*(k%4)
        p.poly([(x+r*s*sin(t*pi/4), y+r*s*cos(t*pi/4)) for t in range(8)
                for r in [1 if not t%2 else .2]], GOLD if k%3 else PEACH)
    for side in (-1, 1):
        def pt(x, y):
            return (x if side == 1 else 1920-x, y)
        for i in range(5):
            x, y = pt((i*307) % 800 - 96, 111+i*218+43*side)
            for j, w in enumerate((130, 215, 80)):
                p.box(x-w*.5-48*j, y+j*22, w, 15, 7, PLUM)
                p.box(x-w*.5-48*j+20, y+j*22, w-20, 2, 1, GOLD)
        for j in range(3):
            pts = [pt(x, 819+84*j+48*cos(x*.011+j)+25*sin(x*.027-j)+.15*x)
                   for x in range(-1, 1150, 8)]
            p.poly([pt(-5, 1100), *pts, pt(1150, 1100)], [NIGHT, VIOLET, INK][j])
            p.line(pts, GOLD, 3)
        # Two asymmetrical sprays continue beyond the edge of the frame.
        for s in (-1, 1):
            def branch(x, y):
                return pt(x, (y if s == 1 else 984-y)+31*side)
            nodes = [(-39, 434), (79, 315), (168, 132), (333, 91),
                     (407, -50)] if side*s == 1 else [(-56, 104), (136, 210), (238, 160), (423, 222)]
            for w, c in [(29, GOLD), (24, INK), (10, PLUM)]:
                p.line([branch(*v) for v in nodes], c, w)
            for i, (u, v) in enumerate(nodes[1:]):
                ex, ey = u+135, v+97-180*(i%2)
                p.line([branch(u, v), branch(u+55, v+8), branch(ex, ey)], INK, 10)
                for k in range(3):
                    x, y = branch(ex-20*k, ey-24*(-1)**k)
                    p.poly(arc(x, y, 47-6*k, 14-2*k, (-.5+k)*side*s), RED if k%2 else GOLD)
                plum(p, *branch(ex, ey), 37+8*i, .37*i)
                plum(p, *branch(u, v), 73-i*6, .83*i)
    return p.im


def crane(p, x, y, s, wing):
    def shape(pts, colour):
        p.poly([(x+s*u, y+s*v) for u, v in pts], colour)
    shape([(-6, -3), (-40, 10), (-82, 4), (-45, -2)], INK)
    shape([(3, 0), (24, -26*wing), (81, -39*wing), (37, -5*wing)], GOLD)
    shape([(-54, 0), (-5, -9), (41, -10), (83, -24), (91, -20),
           (44, -3), (15, 15), (-17, 13)], SNOW)
    shape([(-34, 5), (-78, -62*wing), (-34, -42*wing), (18, 3)], INK)
    shape([(-21, 6), (-60, -53*wing), (-18, -34*wing), (20, 1)], SILK)
    shape([(85, -25), (124, -21), (84, -18)], INK)
    p.dot(x+83*s, y-23*s, s*8, RED)
    p.dot(x+85*s, y-25*s, s*3, INK)


def draw(frame, b):
    t = tau*frame/300
    u = .5-.5*cos(t)
    x, y = 960+106*sin(t), 836+30*cos(t)
    roll = radians(9.5*sin(t))
    span = radians(44+121*u)
    p = Paint(garden().copy())
    for j in range(27):
        z = t+(j*1.73)
        petal(p, 960+891*sin(z), 511+491*cos(2*z+j*.02), 11+j%5*3, z*3,
              [PINK, PEACH, GOLD][j%3])
    pitch = [1]*11 if b['spacing'] == 'even' else [1, .8, 1.2, .8, 1.2, 1, 1.2, .8, 1.2, .8, 1]
    slots = [-.5+sum(pitch[:i])/11 for i in range(12)]

    def point(a, r):
        angle = roll+a*span
        return x+r*sin(angle), y-r*cos(angle)

    def strip(bottom, top, c, a=-.5, z=.5, n=180):
        values = [a+(z-a)*i/n for i in range(n+1)]
        p.poly([point(i, bottom) for i in values]+[point(i, top) for i in reversed(values)], c)

    # The silk tassel lags the hand. The mounting pin turns with the fan.
    swing = .21*sin(t-.67)+.08*sin(2*t)
    def silk(d, width):
        return x+d*sin(swing)+width*cos(swing), y+d*cos(swing)-width*sin(swing)
    for w, c in [(11, INK), (7, HONEY)]:
        p.line([(x, y), silk(86, 0)], c, w)
    for d, r, c in [(58, 16, INK), (58, 13, CHERRY), (77, 10, HONEY)]:
        p.dot(*silk(d, 0), r, c)
    for w, c in [(38, INK), (34, RED), (23, CHERRY), (9, PINK)]:
        p.poly([silk(83, 0), silk(180, -w), silk(184, 0), silk(180, w)], c)
    for d in (97, 104):
        p.line([silk(d, -12), silk(d, 12)], HONEY, 4)
    # Lacquered handles, fine scalloped cord and paper lip.
    for i, a in enumerate(slots):
        w = 22 if i in (0, 11) else 11
        for scale, c in [(1, INK), (.72, GOLD), (.31, SILK)]:
            p.line([(x, y), point(a, 639)], c, scale*w)
    for r, h, c in [(211, 217, GOLD), (216, 220, RED), (275, 673, INK),
                    (280, 669, GOLD), (287, 663, NIGHT), (297, 607, SILK), (303, 601, RED)]:
        strip(r, h, c)
    # A sunset print on the pleats: sunset, mountain peak, pine ridges and gold surf.
    for j, c in enumerate([CHERRY, PINK, PEACH, HONEY, SILK]):
        strip(310, 595-j*38, c)
    sx, sy = point(0, 503)
    for r, c in [(81, GOLD), (77, SILK), (69, SNOW)]:
        p.oval(sx, sy, r*(.39+.61*u), r, c)
    for j, c in enumerate([WATER, REEF, WAVE, INK]):
        hill = []
        for i in range(241):
            a = i/240-.5
            altitude = 415-27*j+25*cos(a*37+j)+14*cos(a*63-j)+8*sin(a*93+j)
            if j == 0:
                altitude = max(altitude, 500-549*abs(a+.12))
            hill.append(point(a, altitude))
        p.poly(hill+[point(i/60-.5, 308) for i in reversed(range(61))], c)
        p.line(hill, GOLD, 2)
    for j in range(45):
        a = -.49+j*.022
        r = 317+16*(j%3)
        p.line([point(a, r), point(a+.014, r)], HONEY, 2)
    for i, (a, z) in enumerate(zip(slots, slots[1:])):
        m = (a+z)*.5
        p.line([point(m, 300), point(m, 608)], GOLD, 3)
        for j in range(4):
            p.dot(*point(m, 571+7*j), 2.6, SILK)
        # Small linked diamonds at the bottom of the folds.
        p.poly([point(m, 272), point(m-.26*(z-a), 291),
                point(m, 305), point(m+.26*(z-a), 291)], GOLD)
        p.dot(*point(m, 290), 5, RED)
    for i, a in enumerate(slots):
        p.line([point(a, 279), point(a, 607)], RED, 7 if i in (0, 11) else 4)
        p.line([point(a, 279), point(a, 607)], SILK, 2)
        # Each set stone caps its own spoke inside the dark outer band.
        for r, c in [(16, GOLD), (14, SILK), (12, INK), (10, '#20f5ff')]:
            p.dot(*point(a, 640), r, c)
    for i, a in enumerate([-.328, .21]):
        crane(p, *point(a, 493+i*15), (.43+.56*u)*(1-i*.21), .99+.31*cos(2*t+.9*i))
    # Small spine independent of the ribs: a green leaf gives the fan's roll.
    for w, c in [(19, INK), (13, GOLD), (6, CHERRY)]:
        p.line([(x, y), point(0, 163)], c, w)
    for w, c in [(.067, INK), (.058, GOLD), (.046, NIGHT)]:
        p.poly([point(0, 112), point(-w, 164), point(0, 207), point(w, 164)], c)
    for r, c in [(21, INK), (18, SILK), (15, INK), (13, '#88ff35')]:
        p.dot(*point(0, 164), r, c)
    for r, c in [(52, INK), (47, HONEY), (43, RED), (36, NIGHT)]:
        p.dot(x, y, r, c)
    for i in range(10):
        a = tau*i/10+roll
        p.poly(arc(x+28*cos(a), y+28*sin(a), 12, 6, a), SILK)
    p.dot(x, y, 21, INK)
    p.dot(x, y, 17, '#ff2edd')
    return p.finish()
