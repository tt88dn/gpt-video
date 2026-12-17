"""Oakstep. A clockwork porter on the last platform of the mountain railway."""
from functools import lru_cache
from math import cos, hypot, pi, sin, sqrt, tau

import numpy as np
from PIL import Image

from lab.paint import Paint, arc, ease

INK = '#191931'
INDIGO = '#302943'
OAK = '#bc603a'
GRAIN = '#ed9e55'
CREAM = '#fff2bc'
BRASS = '#f8b361'
TEAL = '#167076'
RED = '#cc4937'
PIN = '#12f7a1'
RIM = '#ffda1a'


def spoke(p, x, y, r, theta, c, n=4, narrow=.27):
    p.poly([(x+r*(narrow if i % 2 else 1)*cos(theta+i*pi/n),
             y+r*(narrow if i % 2 else 1)*sin(theta+i*pi/n)) for i in range(n*2)], c)


def layers(p, x, y, palette):
    for r, c in palette:
        p.dot(x, y, r, c)


def lamp(p, x, end):
    p.line([(x, 0), (x, end)], INK, 7)
    for j in range(5):
        p.oval(x, end-12*j, 6, 9, INK)
        p.oval(x, end-12*j, 3, 6, '#825059')
    p.oval(x, end+61, 42, 61, INK)
    p.oval(x, end+61, 35, 52, BRASS)
    p.oval(x, end+61, 26, 48, CREAM)
    for i in (-1, 1):
        p.line([(x+i*10, end+13), (x+i*16, end+56), (x+i*11, end+109)], OAK, 3)
    for y in [end+8, end+113]:
        p.box(x-33, y-6, 66, 13, 5, INK)
        p.line([(x-22, y-1), (x+22, y-1)], BRASS, 3)
    p.dot(x, end+128, 6, INK)


@lru_cache(maxsize=1)
def valley():
    h, w = 2160, 3840
    stops = [0, 355, 550, 1080]
    colour = [(34, 40, 78), (168, 88, 117), (248, 149, 100), (247, 182, 117)]
    sky = np.stack([np.interp(np.arange(h)/2, stops, lane) for lane in zip(*colour)], axis=1)
    source = Image.fromarray(np.broadcast_to(sky[:, None], (h, w, 3)).astype('uint8'))
    p = Paint(source)
    for i in range(104):
        x, y = 45+(i*823)%1820, 68+(i*113)%355
        if i % 5:
            p.dot(x, y, 1+(i % 3)*.35, '#f0ccac')
        else:
            spoke(p, x, y, 4+i%7, 0, CREAM)
    layers(p, 1445, 277, [(108, '#bc7a81'), (96, '#eea075'), (88, '#ffd699'), (78, CREAM)])
    for i in range(32):
        a = i*tau/32
        p.line([(1445+r*cos(a), 277+r*sin(a)) for r in (112, 119+9*(i%2))], '#edaa8b', 2)
    for x, y in ((364, 302), (1309, 341), (1577, 265), (730, 118), (194, 377)):
        for i in range(4):
            p.box(x+27*sin(i*7)-87, y+i*8, 165-23*i, 3, 2, '#efa688')
    for x, y, r in [(6, 407, 278), (432, 373, 331), (611, 436, 341),
                    (1183, 431, 343), (1693, 388, 320), (1925, 422, 304)]:
        p.poly([(x-r, 647), (x-65, y+56), (x, y), (x+r, 647)], '#79607d')
        p.poly([(x, y), (x+28, y+106), (x+272, 647), (x+r, 647)], '#b57081')
        p.poly([(x-94, y+82), (x, y), (x+83, y+70), (x+32, y+49),
                (x+11, y+61), (x-9, y+39), (x-47, y+57)], '#fcbd99')
    for t, colour in [(0, '#474361'), (1, '#302e4c')]:
        for i in range(96):
            x = i*22-25
            y = 566+54*t+31*sin(i*.45)+40*sin(i*.12)-39*cos(i*1.15)
            p.poly([(x-45, 711), (x, y), (x+45, 711)], colour)
            for k in range(4):
                p.poly([(x-12-7*k, y+45+20*k), (x, y+12*k), (x+12+7*k, y+45+20*k)], colour)
    p.box(0, 650, 1920, 430, 0, '#302e48')
    return source


def train(p, f):
    # The carriages pass behind the porter throughout the stop.
    for i in range(-1, 5):
        x = i*516+18-(f*5 % 516)
        p.box(x, 639, 507, 175, 16, '#211d36')
        p.box(x+4, 637, 499, 170, 10, '#773844')
        p.box(x-3, 632, 513, 14, 6, '#dc8656')
        p.box(x-9, 623, 525, 18, 8, INDIGO)
        for y in [649, 748, 756, 792]:
            p.line([(x+9, y), (x+497, y)], '#d98654', 3)
        for j in range(6):
            a = x+17+j*80
            p.box(a, 659, 70, 80, 12, INDIGO)
            p.box(a+5, 664, 60, 70, 8, '#f09557')
            p.box(a+10, 668, 50, 64, 6, '#ffc87e')
            p.line([(a+6, 683), (a+65, 683)], '#74394a', 3)
            for u in (13, 21):
                p.line([(a+u, 717), (a+u+14, 691)], '#ffdea2', 3)
            p.dot(a+51, 724, 9, '#8e4750')
            p.oval(a+51, 736, 17, 7, '#8e4750')
        for j in range(14):
            spoke(p, x+26+35*j, 774, 9, 0, '#dc845b')
        for offset in (65, 445):
            layers(p, x+offset, 825, [(31, INK), (24, '#644358'), (15, INDIGO)])
            p.dot(x+offset+14*cos(f/6.2), 825-14*sin(f/6.2), 4, '#cb8055')


def platform(p):
    p.box(0, 844, 1920, 236, 0, INK)
    for y, c, w in [(848, '#a96050', 7), (872, INDIGO, 24), (889, '#674055', 4)]:
        p.line([(0, y), (1920, y)], c, w)
    for x in [150, 1770]:
        for dx, width, c in [(0, 97, INK), (0, 74, '#624053'), (-9, 36, '#372d48')]:
            p.box(x+dx-width/2, 0, width, 912, 0, c)
        p.line([(x-33, 0), (x-33, 900)], '#d78b5c', 4)
        for y in (153, 777, 797, 863):
            p.box(x-64, y, 128, 20, 5, INK)
            p.line([(x-56, y+5), (x+56, y+5)], BRASS, 2)
        for y in range(210, 745, 94):
            spoke(p, x, y, 24, 0, '#a76450')
            p.dot(x, y, 5, BRASS)
        s = 1 if x < 960 else -1
        p.poly([(x, 315), (x+s*274, 0), (x+s*170, 0), (x, 180)], INK)
        p.line([(x, 284), (x+s*238, 10)], BRASS, 5)
    for i in range(24):
        x = i*80
        p.oval(x+40, 35, 41, 39, INK)
        p.oval(x+40, 34, 36, 34, '#9c5851')
        p.oval(x+40, 31, 32, 33, INDIGO)
        spoke(p, x+40, 50, 10, 0, BRASS)
    p.box(0, 0, 1920, 37, 0, INK)
    for y in [17, 23]:
        p.line([(0, y), (1920, y)], '#e9a567', 2)
    lamp(p, 405, 112)
    lamp(p, 1618, 119)
    p.box(0, 888, 1920, 62, 0, '#76404b')
    for x in range(-80, 1960, 147):
        p.poly([(x, 887), (x+137, 887), (x+184, 949), (x+41, 949)], '#b7664d')
        p.line([(x+32, 908), (x+114, 908)], '#d48a60', 4)
    p.box(0, 950, 1920, 12, 0, '#5163fa')
    p.line([(0, 976), (1920, 976)], '#d3905c', 4)
    for i in range(24):
        p.poly([(i*80, 1017), (i*80+40, 988), (i*80+80, 1017), (i*80+40, 1046)], '#7e4951')
        spoke(p, i*80+40, 1017, 22, 0, BRASS)
        p.dot(i*80+40, 1017, 5, CREAM)
    p.line([(0, 1059), (1920, 1059)], '#d3905c', 4)


def hinge(a, b, length, turn):
    dx, dy = b[0]-a[0], b[1]-a[1]
    d = hypot(dx, dy)
    s = turn*sqrt(length**2-.25*d*d)/d
    return a[0]+dx*.5-dy*s, a[1]+dy*.5+dx*s


def pose(f, b):
    sign = -1 if b['manifest'] == 'west' else 1
    u = ease(f, 23, 82)-ease(f, 149, 211)
    v = ease(f, 39, 82)-ease(f, 149, 191)
    x = 960+sign*46*u
    y = 428+10*sin(pi*u)**2
    pts = {'cap': (x+sign*21*u, y-242)}
    for key, s in [('l', -1), ('r', 1)]:
        sh = x+s*76, y
        hip = x+s*49, y+214
        hand = x+s*356, 472+s*sign*36*u-21*sin(pi*u)
        free = v if s != sign else 0
        ankle = 960+s*(112+34*free), 896-124*free
        pts[key] = (sh, hinge(sh, hand, 150, s), hand, hip, hinge(hip, ankle, 134, -s), ankle)
    return pts


def link(p, a, z, r):
    for w, c in [(r+5, INK), (r, '#7f3b36'), (r-6, OAK)]:
        p.line([a, z], c, 2*w)
        p.dot(*a, w, c)
        p.dot(*z, w, c)
    dx, dy = z[0]-a[0], z[1]-a[1]
    def uv(t, o):
        return a[0]+dx*t+dy*o, a[1]+dy*t-dx*o
    for shift in (-.08, .02, .09):
        p.line([uv(.19+i/22, shift+.022*sin(i*.5+shift*48)) for i in range(15)], GRAIN, 3)
    for t in [.25, .75]:
        p.line([uv(t, -.14), uv(t, .14)], '#884736', 5)
        p.line([uv(t+.03, -.14), uv(t+.03, .14)], BRASS, 5)


def pin(p, x, y):
    layers(p, x, y, [(26, INK), (22, BRASS), (19, '#995343'), (16, INK), (12, PIN)])


def shoe(p, x, y):
    p.box(x-60, y-30, 114, 67, 18, INK)
    p.box(x-53, y-25, 99, 58, 14, RED)
    p.box(x-73, y+3, 146, 50, 19, INK)
    p.box(x-67, y+8, 135, 35, 16, '#b13b38')
    p.line([(x+31, y+13), (x+50, y+13)], '#ffae75', 5)
    p.box(x-74, y+30, 148, 23, 7, INK)
    p.box(x-72, y+40, 144, 13.5, 0, '#20ddff')


def bag(p, x, y, heavy):
    # The square-shaped golden piping continues up the two sides of the handle.
    top = y+60
    for width, colour in [(21, INK), (10, RIM)]:
        p.line([(x-43, top+12), (x-43, y+14), (x+43, y+14), (x+43, top+12)], colour, width)
    cy = y+142
    p.box(x-109, cy-90, 218, 180, 17, INK)
    p.box(x-103, cy-84, 206, 168, 13, RIM)
    p.box(x-94, cy-75, 188, 150, 8, '#6d4040')
    p.box(x-84, cy-65, 168, 130, 5, '#a95741')
    for s in (-1, 1):
        p.box(x+s*71-12, cy-75, 24, 150, 3, INK)
        p.box(x+s*71-8, cy-75, 16, 150, 2, TEAL)
        p.box(x+s*71-14, cy-15, 28, 30, 4, BRASS)
        p.box(x+s*71-9, cy-9, 18, 18, 2, INK)
        p.line([(x+s*71, cy-1), (x+s*71, cy+9)], BRASS, 3)
        for k in (-1, 1):
            p.dot(x+s*86, cy+k*62, 4, BRASS)
    layers(p, x, cy, [(57, INK), (52, BRASS), (48, '#422a43')])
    for i in range(12):
        p.dot(x+41*cos(tau*i/12), cy+41*sin(tau*i/12), 2.5, CREAM)
    if heavy:
        p.dot(x, cy, 33, '#ff2273')
        for dx, dy in ((0, 0), (-13, -13), (13, -13), (13, 13), (-13, 13)):
            p.dot(x+dx, cy+dy, 5, CREAM)
    else:
        p.poly([(x-38, cy), (x, cy-38), (x+38, cy), (x, cy+38)], '#ae4eff')
        p.dot(x, cy, 7, CREAM)


def face(p, x, top):
    y = top+104
    for s in (-1, 1):
        layers(p, x+s*118, y-3, [(36, INK), (30, OAK), (23, BRASS), (14, '#904036')])
        for j in (-1, 0, 1):
            p.line([(x+s*114+j*6, y-10), (x+s*114+j*6, y+4)], INK, 3)
    p.box(x-126, y-116, 252, 216, 76, INK)
    p.box(x-119, y-116, 238, 208, 71, '#b35537')
    p.box(x-114, y-113, 228, 193, 70, '#ee9851')
    p.box(x-108, y-105, 212, 180, 67, '#ffc580')
    for s in (-1, 1):
        u = x+s*53
        p.oval(u, y-4, 20, 29, '#61333a')
        p.oval(u, y-7, 17, 26, INK)
        p.dot(u-5, y-15, 6, CREAM)
        p.dot(u+5, y, 3, '#8ba6ad')
        p.oval(x+s*75, y+34, 21, 11, '#ed7854')
        for j in range(3):
            p.dot(x+s*(64+9*j), y+30+4*(j%2), 2, '#8e4542')
    p.oval(x, y+4, 17, 11, '#aa4a36')
    p.oval(x, y+1, 16, 10, RED)
    p.oval(x-4, y-3, 6, 3, '#ffad73')
    p.line([(x+j, y+40-j*j/73) for j in range(-31, 32)], INK, 5)
    p.oval(x, top-26, 154, 76, INK)
    p.oval(x, top-26, 146, 69, TEAL)
    p.oval(x, top-43, 122, 48, '#3d9692')
    p.line([(x-96+i, top-49-24*sin(pi*i/192)) for i in range(192)], '#94c6a4', 5)
    p.box(x-131, top-26, 262, 57, 16, INK)
    p.box(x-124, top-22, 248, 38, 11, '#a13a37')
    p.box(x-124, top-18, 248, 25, 9, RED)
    p.oval(x+11, top+33, 156, 19, INK)
    p.oval(x+8, top+26, 154, 15, BRASS)
    p.oval(x+8, top+22, 154, 14, '#31757a')
    for j in (-1, 1):
        for i in range(3):
            p.line([(x+j*33, top+10+i*3), (x+j*(81-i*9), top-10+i*8)], BRASS, 4)
    pin(p, x, top)


def porter(p, points, sign):
    x, y = points['l'][0]
    x += 76
    for key, s in [('l', -1), ('r', 1)]:
        sh, elbow, wrist, hip, knee, ankle = points[key]
        link(p, hip, knee, 31)
        link(p, knee, ankle, 28)
        shoe(p, *ankle)
        link(p, sh, elbow, 31)
        link(p, elbow, wrist, 27)
        bag(p, *wrist, s == sign)
    p.box(x-98, y-45, 196, 284, 65, INK)
    p.box(x-90, y-38, 180, 269, 57, '#11505e')
    p.box(x-81, y-29, 162, 238, 51, TEAL)
    p.box(x-95, y+152, 190, 41, 9, INK)
    p.box(x-88, y+161, 176, 23, 7, '#864949')
    p.box(x-29, y+152, 58, 41, 6, BRASS)
    p.box(x-21, y+158, 42, 29, 4, INK)
    spoke(p, x, y+173, 15, 0, CREAM)
    for k in range(3):
        for s in (-1, 1):
            layers(p, x+31*s, y+42+k*41, [(9, INK), (7, BRASS), (3, CREAM)])
        p.line([(x-19, y+42+k*41), (x+19, y+42+k*41)], '#78a592', 2)
    p.box(x-111, y-58, 222, 68, 31, INK)
    p.box(x-104, y-51, 208, 54, 22, RED)
    p.line([(x-86, y-14), (x+82, y-14)], '#ff9c67', 5)
    for j in range(5):
        p.line([(x+30+j*11, y-6), (x+24+j*11, y+28)], '#722e35', 7)
    for key in 'lr':
        for i, pos in enumerate(points[key]):
            if i == 2:
                layers(p, *pos, [(35, INK), (30, GRAIN)])
            pin(p, *pos)
    face(p, *points['cap'])


def draw(frame, b):
    p = Paint(valley().copy())
    train(p, frame)
    platform(p)
    porter(p, pose(frame, b), -1 if b['manifest'] == 'west' else 1)
    return p.finish()
