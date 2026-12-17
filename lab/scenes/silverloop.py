"""Silverloop: two enamel buttons, a silver shuttle and a length of spun light."""
from functools import lru_cache
from math import cos, pi, sin, tau

import numpy as np
from PIL import Image

from lab.paint import Paint, arc

INK, GOLD, CREAM = '#111b34', '#d49d58', '#ffe7b0'


def star(p, x, y, r, colour, rotation=0, size=.31):
    p.poly([(x+cos(i*pi/4+rotation)*r*(size if i%2 else 1),
             y+sin(i*pi/4+rotation)*r*(size if i%2 else 1)) for i in range(8)], colour)


def leaf(p, x, y, a, length, width, colour, thread):
    def at(u, v):
        return x+length*u*cos(a)-width*v*sin(a), y+length*u*sin(a)+width*v*cos(a)
    p.poly([at(i/24, sin(i*pi/24)) for i in range(25)] +
           [at(i/24, -sin(i*pi/24)) for i in range(23, 0, -1)], colour)
    p.line([at(.06, 0), at(.9, 0)], thread, 1.7)
    for u in (.22, .38, .54):
        for sign in (-1, 1):
            p.line([at(u, 0), at(u+.15, sign*.68)], thread, 1.2)


def button(p, x, side):
    y = 540
    warm = side == -1
    dark, mid, light, glaze, stone = (
        ('#622b51', '#ae4762', '#ee796f', '#ffc497', '#ff227e') if warm else
        ('#184b61', '#247e83', '#52b6a1', '#b5e5be', '#2af982'))
    p.dot(x+5, y+14, 150, '#0d192c')
    p.dot(x, y+5, 149, '#885736')
    for r, colour in [(149, INK), (145, GOLD), (141, CREAM), (137, '#8d5439'),
                      (134, dark), (123, mid), (120, dark)]:
        p.dot(x, y, r, colour)
    p.line([(x+141*cos(t/100), y+141*sin(t/100)) for t in range(328, 516)], '#ffffdf', 4)
    for i in range(32):
        a = i*tau/32
        p.dot(x+128*cos(a), y+128*sin(a), 2.6, GOLD)
    for i in range(12):
        a = i*tau/12+pi/12
        def pos(r, off=0):
            return x+r*cos(a)-off*sin(a), y+r*sin(a)+off*cos(a)
        p.poly(arc(*pos(76), 41, 17, a), mid)
        p.poly(arc(*pos(82, -3), 32, 13, a), light)
        p.poly(arc(*pos(92, -7), 14, 3, a), glaze)
        p.line([pos(48), pos(86, 1)], dark, 2)
        p.dot(*pos(107, 0), 3, glaze)
    p.dot(x, y, 58, GOLD)
    p.dot(x, y, 54, dark)
    for dx in (-28, 28):
        for dy in (-28, 28):
            p.dot(x+dx, y+dy+1, 10, light)
            p.dot(x+dx, y+dy, 8, INK)
            p.line([(x+dx*1.11, y+dy), (x+dx*1.25, y+dy*1.25)], GOLD, 3)
    for r, colour in [(32, GOLD), (30, CREAM), (27, INK), (22, stone)]:
        p.dot(x, y, r, colour)


@lru_cache(maxsize=1)
def cloth():
    v, u = np.mgrid[:1080, :1920].astype('f')
    light = np.exp(-((u-850)/990)**2-((v-348)/705)**2)
    fibre = .97*np.cos((u+v)*1.8)+1.6*np.sin((u-v)*1.4)
    linen = np.stack([base+light*level+fibre for base, level in [(13, 20), (21, 39), (43, 39)]], 2)
    p = Paint(Image.fromarray(linen.astype('uint8')).resize((3840, 2160)))
    for inset, radius, colour in [(17, 88, '#405269'), (23, 82, GOLD), (27, 78, '#17223d'),
                                  (38, 67, '#997558'), (41, 64, '#243951')]:
        p.d.rounded_rectangle((2*inset, 2*inset, 3840-2*inset, 2160-2*inset),
                              radius*2, outline=colour, width=3)
    # Two lengths of piping are sewn into the cloth, rather than painted by the shuttle.
    for x in (620, 1300):
        for rad, colour, w in [(340, '#132842', 22), (340, '#42546a', 13),
                               (340, '#253b54', 10)]:
            p.line(arc(x, 540, rad, rad, 0, 360)+[(x+rad, 540)], colour, w)
        for i in range(104):
            a = tau*i/104
            p.line([(x+340*cos(t), 540+340*sin(t)) for t in (a, a+.026)], '#978266', 2.1)
        for i in range(24):
            a = tau*(i+.5)/24
            px, py = x+249*cos(a), 540+249*sin(a)
            leaf(p, px, py, a+.74, 45, 7, '#315065', '#4c6976')
            p.dot(x+298*cos(a), 540+298*sin(a), 3, '#8d7c67')
            if i%2:
                star(p, x+196*cos(a), 540+196*sin(a), 11, '#b1946c')
        button(p, x, -1 if x == 620 else 1)
    for sx in (1, -1):
        for sy in (1, -1):
            def corner(u, v):
                return (u if sx == 1 else 1920-u, v if sy == 1 else 1080-v)
            # A silk stem and two rows of herringbone leaves.
            stem = [corner(85+405*t*t, 460-369*(2*t-t*t)) for t in np.linspace(0, 1, 120)]
            p.line(stem, '#b68453', 3)
            for i in range(10, 115, 13):
                a = np.arctan2(stem[i+1][1]-stem[i][1], stem[i+1][0]-stem[i][0])
                for h in (-1, 1):
                    leaf(p, *stem[i], a+h*.8, 59, 12, '#296568', '#80a990')
                p.dot(*stem[i], 4, CREAM)
            for u0, v0, r in [(127, 124, 37), (255, 260, 28), (161, 398, 15), (406, 143, 17)]:
                x0, y0 = corner(u0, v0)
                for j in range(7):
                    a = j*tau/7
                    p.poly(arc(x0+.57*r*cos(a), y0+.57*r*sin(a), .46*r, .22*r, a),
                           '#d06a65' if j%2 else '#e39775')
                p.dot(x0, y0, .3*r, GOLD)
                p.dot(x0-2, y0-2, .14*r, CREAM)
            for j in range(23):
                p.dot(*corner(535+j*18, 90+9*sin(j*.39)), 2.6, '#8d815f')
            for x, y, r in [(89, 506, 10), (183, 483, 18), (759, 129, 12),
                            (469, 115, 6), (934, 308, 7), (886, 228, 12)]:
                star(p, *corner(x, y), r, '#c7a06c', .1)
            for j in range(5):
                leaf(p, *corner(940, 127), np.arctan2(sy*(j-2)*.52, -sx),
                     90-9*abs(j-2), 9, '#497a75', '#acc298')
    for y in (127, 953):
        p.dot(960, y, 36, INK)
        p.dot(960, y, 34, GOLD)
        p.dot(960, y, 31, '#28395a')
        star(p, 960, y, 42, CREAM)
        star(p, 960, y, 20, '#df845d')
        p.dot(960, y, 5, '#fff7dc')
    return p.finish()


def draw(frame, b):
    n = b['steps_per_visit']
    k = min(frame//n, 3)
    t = (frame-k*n)/n
    key = ('ABab' if b['route'] == 'interleave' else 'AaBb')[k]
    s = 1 if key in 'Aa' else -1
    d = 1 if key.isupper() else -1
    theta = 0 if t == 1 else d*tau*t*t*(3-2*t)
    def at(a):
        return (960+s*340*(cos(a)-1), 540+s*340*sin(a))
    x, y = at(theta)
    out = cloth().copy()
    # Reduce oversampling work to the arc that is actually being stitched.
    pulse = 0 if t == 1 else sin(pi*t)
    tail = [at(theta-d*1.72*pulse**2*j/96) for j in range(97)]
    x0, y0 = int(min(pt[0] for pt in tail))-108, int(min(pt[1] for pt in tail))-108
    x1, y1 = int(max(pt[0] for pt in tail))+108, int(max(pt[1] for pt in tail))+108
    p = Paint(Image.new('RGBA', (2*(x1-x0), 2*(y1-y0))), (-x0, -y0))
    if pulse > .01:
        for i in range(96, 0, -1):
            a, z = tail[i-1:i+1]
            r = pulse*(.8+10*(1-i/96))
            p.line([a, z], '#d58749', 2*r)
            p.dot(*z, r, '#d58749')
        for i in range(96, 0, -1):
            a, z = tail[i-1:i+1]
            p.line([a, z], CREAM, pulse*(1+10*(1-i/96)))
            if i%12 == 0:
                p.dot(*z, pulse*4, '#fff7d9')
        for j in range(8):
            a = theta-d*(.34+.16*j)*pulse**2
            tx, ty = at(a)
            shift = (26+7*sin(j*13+t*tau))*pulse*(-1)**j
            star(p, tx+shift*cos(a), ty+shift*sin(a),
                 pulse*(5+4*cos(t*tau*2+j)), CREAM, a)
    # Symmetric prongs fold at the home notch before the next launch.
    for sign in (-1, 1):
        a = theta+sign*.6*pulse
        def at_wing(u, v):
            return x+sign*(u*cos(a)-v*sin(a)), y+sign*(u*sin(a)+v*cos(a))
        points = [at_wing(u, v) for u, v in [(9, -27), (40, -21), (66, -8), (84, 0),
                                             (56, 2), (35, 15), (14, 31)]]
        p.poly(points, INK)
        p.poly([at_wing(u, v) for u, v in [(12, -22), (42, -16), (74, -2),
                                           (53, 0), (32, 12), (14, 24)]], '#b6d4e2')
        p.poly([at_wing(u, v) for u, v in [(22, -11), (40, -14), (74, -2), (39, -4)]], '#fffbea')
        p.line([at_wing(31, 4), at_wing(55, -3)], '#55678c', 3)
        p.dot(*at_wing(40, -4), 4, '#fffbea')
    for r, col in [(36, INK), (32, '#f9f8e0'), (29, '#859ab5'), (25, INK), (19, '#ffed18')]:
        p.dot(x, y, r, col)
    resized = p.im.resize((x1-x0, y1-y0), Image.Resampling.LANCZOS)
    out.paste(resized, (x0, y0), resized)
    return out
