"""A mechanical product study in two spaces: camera motion and iris motion."""
from math import cos, sin, pi, tau
from functools import lru_cache

from lab.paint import Paint, ease, paper

STEEL, DARK, VOID = '#425164', '#162434', '#0f182a'
PEACH, GEL, SAND = '#ee7349', '#55e2d1', '#faf0db'


def ray(x, y, r, a):
    return x + r*cos(a), y + r*sin(a)


def screw(p, x, y, a):
    p.dot(x, y, 10, VOID)
    p.dot(x, y-1, 8, '#b9bdba')
    p.line([ray(x,y,7,a), ray(x,y,7,a+pi)], STEEL, 3)


@lru_cache(maxsize=1)
def poster():
    p = Paint(paper((245, 177, 129), (233, 110, 82), 12).copy())
    p.poly([(-30, 0), (754, 0), (221, 1080), (-30, 1080)], '#ffe1aa')
    p.poly([(1638, 1080), (1920, 542), (1920, 1080)], '#db5542')
    for i in range(21):
        p.line([(1562+i*24, 1080), (2120+i*24, 0)], '#ec9f72', 2)
    return p.im


def body(p, f):
    # Rubber tread, a sprung shutter button and a split rangefinder.
    p.box(-568, -337, 220, 110, 19, DARK)
    p.box(-563, -341, 207, 52, 8, '#6d7c84')
    for i in range(16):
        p.box(-555+i*12, -340, 5, 50, 2, '#293b48')
    p.box(-555, -341, 190, 4, 2, SAND)
    p.box(245, -345+12*ease(f,130,144)-12*ease(f,157,177), 86, 66, 9, '#c05234')
    p.box(242, -347+12*ease(f,130,144)-12*ease(f,157,177), 91, 18, 8, PEACH)
    for dx, dy, c in [(8, 35, '#783935'), (5, 23, VOID), (0, 0, '#d9d0bc')]:
        p.box(-626+dx, -303+dy, 1034, 641, 62, c)
    p.box(-626,-302,1033,134,53,SAND)
    p.box(-626,-208,1033,66,0,SAND)
    p.box(-626,-147,1034,414,6,DARK)
    p.box(-619,-134,1019,393,4,'#2a3c49')
    for i in range(8):
        p.box(-596+i*13, -119, 5, 355, 2, '#162431')
    p.box(-485,-264,176,88,21,'#b8ad97')
    p.box(-480,-261,172,80,19,DARK)
    p.box(-464,-246,141,47,11,'#315363')
    p.poly([(-453,-246),(-389,-246),(-435,-199),(-462,-199)],'#719397')
    p.box(-450,-239,69,4,2,'#8eb7b4')
    p.box(241,-269,119,86,13,'#847e76')
    p.box(245,-265,110,78,10,'#f7e5b7')
    for i in range(6):
        p.box(251+i*17,-261,7,71,3,'#dfc7a4')
    p.box(-469, 46, 110, 123, 32, VOID)
    p.box(-469, 39, 110, 123, 32, PEACH)
    # Custom emboss: overlapping three-frame aperture emblem.
    for j in range(3):
        a = tau*j / 3 - pi/2
        p.line([ray(-414,102,32,a), ray(-414,102,32,a+tau/3), ray(-414,102,11,a)], SAND, 7)
    for xx, yy in [(-575,-220),(-573,299),(356,299)]:
        screw(p,xx,yy,xx/31)
    p.box(325,-123,61,368,28,DARK)
    for j in range(14):
        p.box(337, -102+j*24, 37, 8, 3, STEEL)


def iris(p, f, b):
    # A positive aperture stop, not a texture painted on the bezel.
    u = ease(f,b['open_at'],b['open_at']+94)-ease(f,b['close_at'],b['close_at']+98)
    for x, y, r, fill in [(6,31,301,VOID), (2,18,301,STEEL), (0,0,301,VOID),
                           (0,-4,298,'#d3c8a9'), (0,-2,291,DARK), (0,0,264,VOID),
                           (0,0,261,'#405261'), (0,0,229,VOID), (0,0,223,PEACH),
                           (0,0,217,DARK), (0,0,203,'#0c1525')]:
        p.dot(x,y,r,fill)
    for i in range(144):
        a = i*tau/144
        p.line([ray(0,0,266,a), ray(0,0,288,a)], '#4a5861', 4)
    for i in range(72):
        a = i*tau/72 - 1.22*u
        major = not i%6
        p.line([ray(0,0,236 if major else 246,a), ray(0,0,258,a)],
               SAND if major else '#c0c1b2', 4 if major else 2)
    for i in range(3):
        a = tau*i/3 + 2.3 + cos(f/130)*0.25
        p.line([ray(0,0,295,a+j/110) for j in range(49)], SAND, 4)
    p.poly([(-10,-290), (10,-290), (0,-274)], PEACH)
    # Each blade joins two nested n-gons. Their radial edges are shared exactly.
    n = b['blades']
    radius = 47+105*u
    phase = -0.49 + u*0.42
    inside = [ray(0,0,radius,phase+i*tau/n) for i in range(n)]
    outside = [ray(0,0,201,phase+i*tau/n+0.48*(1-u)) for i in range(n)]
    p.poly(inside, GEL)
    p.dot(-radius*0.23,-radius*0.23,0.50*radius,'#82efe3')
    p.dot(-radius*0.41,-radius*0.41,0.12*radius,'#b9f7ed')
    for j in range(n):
        a = phase + tau*(j-1)/n + 0.48*(1-u)
        curve = [ray(0,0,201,a+k*tau/(14*n)) for k in range(15)]
        p.poly([inside[j-1], *curve, inside[j]],
               ['#3c5162','#4a6270','#364958','#536c79'][j%4])
        p.line([inside[j-1],outside[j-1]],VOID,4)
        p.line([inside[j-1],inside[j]],VOID,3)


def draw(frame, brief):
    travel = ease(frame, 0, 375)
    zoom = 0.94 + 0.294*ease(frame, 0, 176) - 0.175*ease(frame, 184, 375)
    x = 1170-brief['sweep']*travel
    y = 530+26*sin(frame/76)
    p = Paint(poster().copy(), (x,y), zoom)
    body(p,frame)
    iris(p,frame,brief)
    return p.finish()
