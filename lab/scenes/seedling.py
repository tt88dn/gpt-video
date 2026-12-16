"""A two-try story in cut paper; the first drop lands on the wrong patch."""
from functools import lru_cache
from math import cos, pi, sin, tau

from lab.paint import Paint, arc, ease, paper

INK, CREAM, CYAN = '#203445', '#fff5d7', '#007dcc'
GREEN, PEAR, FIR = '#397966', '#a8c653', '#24574c'


@lru_cache(maxsize=1)
def landscape():
    p = Paint(paper((160, 203, 190), (254, 238, 179), 51).copy())
    for y, x, w in [(120, 1640, 120), (162, 80, 240), (379, 135, 200),
                    (297, 1490, 80), (456, 1820, 220), (479, 693, 180)]:
        p.box(x-w, y-4, 2*w, 8, 4, '#d8e7cc')
        p.box(x-0.6*w, y+8, w, 6, 3, '#d8e7cc')
    for x, y, w, h, c in [(-80, 1000, 840, 340, '#adc982'),
                            (2020, 1000, 880, 450, '#81b08b'),
                            (870, 1080, 890, 348, '#bad576'),
                            (1990, 1050, 760, 355, '#678f62'),
                            (-100, 1090, 810, 344, '#6d9f69')]:
        p.oval(x, y, w, h, c)
    p.box(-5, 875, 1940, 215, 0, '#edc479')
    for i in range(66):
        x, y = (237*i) % 1920, 891+(41*i)%170
        p.oval(x, y, 4+2*(i%6), 2+i%3, ['#d4a964', '#f5d58e'][i%2])
    for x, y, k in [(126, 833, 1), (1806, 830, -1), (75, 918, 1),
                    (1630, 918, -1), (1878, 945, -1), (195, 923, 1)]:
        p.line([(x, y), (x-14*k, y-162)], FIR, 6)
        for j in range(6):
            side = (1 if j%2 else -1)*k
            p.poly(arc(x - 2*j*k+side*26, y-j*25-24, 36, 12,
                       -0.61*side), [FIR, GREEN][j%2])
        for j in range(6):
            p.dot(x-14*k+13*cos(j*tau/6), y-168+13*sin(j*tau/6), 10, CREAM)
        p.dot(x-14*k, y-168, 9, '#e39638')
    return p.im


def smile(p, x, y, spread, amount):
    p.line([(x+spread*u/12, y+amount*(1-(u/12)**2)) for u in range(-12, 13)], INK, 6)


def sky(p, f, x, y, hit, miss):
    # A sun not a second flower: small, high and well clear of the growth zone.
    for i in range(24):
        a = i*tau/24 + 0.0017*f
        p.poly(arc(1616+122*cos(a), 190+122*sin(a), 19+4*sin(a*3), 3.7, a), '#fef4ba')
    p.dot(1616, 190, 94, '#f9bc45')
    p.dot(1614, 184, 90, '#ffdd6c')
    for i in range(6):
        z = (i*193+f*0.8) % 1940
        h = 214+116*sin(i*3.601)
        p.line([(z, h), (z+26, h+1), (z+37, h-4)], CREAM, 3)
    # Offset colour keyline, then three lobes. Gaze transfers before the translation.
    for dx, dy, c in [(5, 12, '#668686'), (0, 0, CREAM)]:
        u, v = x+dx, y+dy
        p.box(u-229, v-35, 458, 123, 60, c)
        for rx, ry, r in [(-120, -24, 78), (-18, -61, 106), (104, -26, 81)]:
            p.dot(u+rx, v+ry, r, c)
    blink = abs((f-89) % 147 - 73.5)
    eye = 1-0.94*cos(pi*blink/8) if blink < 4 else 1
    for side in (-1, 1):
        p.oval(x+side*57, y+6, 9, 14*eye, INK)
        if eye > 0.5:
            p.dot(x+side*57+3-5*ease(f, hit, hit+49), y+3, 3, CREAM)
        p.oval(x+side*88, y+30, 17, 9, '#efb78d')
    smile(p, x, y+27, 16, 7-15*ease(f, miss, miss+12)+18*ease(f, hit, hit+18))


def drop(p, f, x, floor, start, end):
    if start <= f <= end:
        u = (f-start)/(end-start)
        y = 298+(floor-298-23)*u*u
        r = min(1, (f-start+1)/10)*23
        p.poly([(x, y-2.25*r), (x-r, y-0.2*r), (x+r, y-0.2*r)], CYAN)
        p.dot(x, y, r, CYAN)
        p.oval(x-7, y-4, 4, 8, '#8edcef')
    if 0 <= f-end < 39:
        u = (f-end)/39
        for j in range(10):
            a = pi*(j+0.5)/10
            v = 1+0.24*cos(5*j)
            p.dot(x+v*(23+137*u)*cos(a), floor-v*412*u*(1-u)*sin(a),
                  (1-u)*10+1, CYAN)


def shrub(p, f, b):
    x = b['hit_x']+72
    age = f-b['bloom']
    t = ease(age, -14, 60)
    lean = 65*(1-t)+22*t*sin(f/35)
    end_y = 631-197*t-6*sin(0.05*f)
    spine = [(x+lean*u*u-17*sin(u*pi), 779+(end_y-779)*u)
             for u in [j/50 for j in range(51)]]
    p.line(spine, FIR, 14)
    for i, side in [(14, -1), (27, 1), (36, -1)]:
        u, v = spine[i]
        w = (51+i/3)*(0.74+0.4*t)
        a = (-0.35*t+0.53*(1-t)+0.093*sin(f*0.06+i))*side
        end = (u+side*w*cos(a), v+side*w*sin(a))
        p.poly(arc(*end, w, w*0.44, a), [GREEN, FIR][side==1])
        p.line([(u, v), (end[0]+0.63*side*w*cos(a), end[1]+0.63*side*w*sin(a))], PEAR, 4)
    u, v = spine[-1]
    p.dot(u, v, 18, GREEN)
    k = ease(age, 0, 51)
    if k:
        k *= 1+0.05*sin(age*0.16)*ease(age, 35, 44)*(1-ease(age, 55, 119))
        for i in range(b['petals']):
            a = tau*i/b['petals']+0.15*sin(f/40)
            p.poly(arc(u+73*k*cos(a), v+73*k*sin(a), 59*k, 31*k, a),
                   '#e44236' if i%2 else '#f36034')
            p.line([(u+37*k*cos(a), v+37*k*sin(a)), (u+100*k*cos(a), v+100*k*sin(a))],
                   '#ff9871', 4*k)
        p.dot(u, v, 57*k, '#ffbc36')
        for i in range(13):
            a = tau*i/13
            p.dot(u+43*k*cos(a), v+43*k*sin(a), 3*k, '#d28137')
        if k>0.42:
            for side in (-1, 1):
                p.oval(u+side*16*k, v-3*k, 4*k, 6*k, INK)
            smile(p, u, v+9*k, 10*k, 6*k)
    # Lip of the planter is deliberately in front of the stalk.
    p.oval(x+22, 956, 212, 24, '#bf914e')
    p.poly([(x-168, 771), (x+168, 771), (x+128, 950), (x-128, 950)], '#b45e38')
    p.poly([(x-162, 781), (x+120, 781), (x+93, 950), (x-124, 950)], '#e1834d')
    p.box(x-193, 755, 386, 55, 18, '#984c35')
    p.box(x-193, 755, 380, 43, 15, '#ffab67')
    for i in range(11):
        p.oval(x-159+i*31, 778, 7, 7, CREAM)
    for side in (-1, 1):
        p.oval(x+side*54, 863, 10, 14, INK)
        p.dot(x+side*54-4*(1-ease(f, b['miss'], b['hit'])), 857, 3, CREAM)
        p.oval(x+side*82, 882, 14, 8, '#fca873')
    smile(p, x, 885, 20, -9+25*ease(f, b['hit'], b['hit']+28))


def draw(frame, brief):
    p = Paint(landscape().copy())
    a, b = brief['miss'], brief['hit']
    miss, hit = brief['miss_x'], brief['hit_x']
    x = miss+(hit-miss)*ease(frame, a+22, b-55)-596*ease(frame, b+4, b+100)
    sky(p, frame, x, 200+7*sin(frame/20), b, a)
    if frame >= a:
        puddle = ease(frame, a-1, a+26)
        p.oval(miss, 927, 118*puddle, 14*puddle, '#629db7')
        p.oval(miss-31, 924, 38*puddle, 3*puddle, '#bde4cf')
    shrub(p, frame, brief)
    drop(p, frame, miss, 925, a-64, a)
    drop(p, frame, hit, 754, b-53, b)
    return p.finish()
