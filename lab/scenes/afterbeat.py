"""Afterbeat: four spring-borne tin birds play a miniature fairground organ."""
from functools import lru_cache
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from PIL import Image, ImageChops

from lab.paint import Paint, SS, ease

POSTS = (336, 752, 1168, 1584)
INK = '#17152b'
OXIDE = '#75424a'
BRASS = '#d58c4c'
GOLD = '#ffca6d'
CREAM = '#fff3cd'
# Three enamel passes per bird: shaded metal, lacquer and a lit shoulder.
ENAMEL = (('#9e3440', '#ef593a', '#ff9560'), ('#175068', '#1aaea6', '#84ebcc'),
          ('#843863', '#dc4777', '#ff91ae'), ('#b05130', '#f29b23', '#ffda56'))


def star(p, x, y, r, color):
    p.poly([(x+cos(i*pi/4)*r*s*.68, y+sin(i*pi/4)*r*s)
            for i, s in enumerate([.82, .25, 1, .25]*2)], color)


def screw(p, x, y, r):
    for size, c in ((1, INK), (.79, BRASS), (.56, GOLD)):
        p.dot(x, y, r*size, c)
    p.line([(x-.38*r, y+.38*r), (x+.38*r, y-.38*r)], OXIDE, .27*r)


def drum(p, x, lane):
    """Front-on grained barrel, gilded hoops, tension rods and lamp bezel."""
    dark, main, bright = ENAMEL[lane]
    p.oval(x, 924, 193, 24, '#120e25')
    for s in (-1, 1):
        p.box(x+111*s-24, 879, 48, 45, 8, INK)
        p.box(x+111*s-21, 905, 42, 11, 3, BRASS)
    for r, top, down, c in ((182, 710, 876, INK), (176, 710, 871, OXIDE),
                            (174, 713, 866, GOLD), (173, 715, 858, BRASS),
                            (166, 720, 849, INK), (161, 712, 844, dark),
                            (148, 709, 839, main)):
        p.box(x-r, top, 2*r, down-top, 0, c)
        p.oval(x, down, r, 34, c)
    for i in range(-6, 7):
        dx = i*21
        p.line([(x+dx, 735), (x+dx, 867-13*(i/6)**2)], dark, 2)
    p.box(x-123, 759, 246, 102, 49, dark)
    p.box(x-121, 757, 242, 103, 50, bright)
    for s in (-1, 1):
        u = x+s*144
        p.box(u-12, 718, 24, 155, 6, INK)
        p.box(u-8, 719, 16, 153, 5, BRASS)
        p.box(u-5, 734, 5, 122, 1, CREAM)
        for y in (756, 851):
            p.box(u-14, y-9, 28, 18, 4, OXIDE)
            p.box(u-13, y-8, 26, 10, 3, GOLD)
        screw(p, u, 804, 16)
    for r, h, y, c in ((184, 49, 719, INK), (180, 45, 719, BRASS),
                       (179, 45, 712, GOLD), (177, 43, 709, CREAM),
                       (169, 40, 709, OXIDE), (164, 37, 710, '#bc7047'),
                       (157, 34, 710, '#ffcd87'), (138, 29, 710, '#f8b06b'),
                       (136, 28, 710, '#ffcd87')):
        p.oval(x, y, r, h, c)
    for r, h, dy, c in ((119, 47, -1, INK), (114, 42, 0, BRASS),
                        (111, 40, -1, GOLD), (108, 36, 0, OXIDE),
                        (105, 35, 0, INK)):
        p.box(x-r, 810+dy-h, 2*r, 2*h, h, c)


@lru_cache(maxsize=1)
def stage():
    # A fixed midnight backdrop and engraved cabinet. No animated film grain.
    y, x = np.mgrid[0:270, 0:480]
    window = np.exp(-((x-240)/224)**4 - ((y-123)/102)**2)
    wash = np.array([25, 15, 41]) + window[..., None]*np.array([34, 31, 45])
    im = Image.fromarray(wash.astype('uint8')).resize((1920*SS, 1080*SS), Image.Resampling.BICUBIC)
    p = Paint(im)
    rng = Random(405)
    for i in range(115):
        x, y = rng.uniform(85, 1835), rng.uniform(150, 668)
        star(p, x, y, rng.uniform(2, 7), '#786080' if i%3 else '#ac7d7b')
    for x in POSTS:
        for r, c in ((193, '#624365'), (186, '#744862')):
            arc = [(x+r*cos(tau*j/120), 415+1.22*r*sin(tau*j/120)) for j in range(121)]
            p.line(arc, c, 1.3)
        for j in range(44):
            a = tau*j/44
            p.dot(x+189.5*cos(a), 415+231*sin(a), 2, '#c48a75' if j%4==0 else '#986975')
    # Arched ends of the transmission belt, fluted columns and front apron.
    for x in (77, 1843):
        for w, c in ((40, INK), (34, OXIDE), (27, BRASS), (22, '#a24f40'),
                     (16, '#d77549'), (10, '#a24f40')):
            p.box(x-w, 104, 2*w, 836, 14, c)
        for y in (208, 221, 787, 800):
            p.box(x-44, y, 88, 9, 4, GOLD)
        for y in range(278, 770, 88):
            p.dot(x, y, 22, OXIDE)
            star(p, x, y, 19, GOLD)
    for y, h, c in ((873, 207, INK), (881, 170, BRASS), (886, 157, '#7b3c4c'),
                    (898, 118, '#462844'), (956, 8, GOLD), (967, 9, BRASS),
                    (1014, 5, '#a45f52'), (1023, 7, GOLD)):
        p.box(25, y, 1870, h, min(19, h/2), c)
    for x in range(64, 1870, 32):
        p.box(x-6, 982, 12, 25, 6, INK)
    for i, x in enumerate(POSTS):
        drum(p, x, i)
        for j in (-1, 0, 1):
            star(p, x+28*j, 994, 24-10*abs(j), CREAM if not j else GOLD)
    for w, y, h, c in ((1836, 39, 143, INK), (1826, 46, 126, BRASS),
                        (1816, 51, 116, GOLD), (1806, 55, 108, '#8c4147'),
                        (1790, 66, 86, '#44253b')):
        p.box(960-w/2, y, w, h, h/2, c)
    for x in range(232, 1800, 208):
        p.dot(x, 109, 6, OXIDE)
    for x in (544, 960, 1376):
        star(p, x, 109, 21, GOLD)
    return im


@lru_cache(maxsize=1)
def patina():
    """Subtle, stationary paper tooth and raking light on the cabinet."""
    y, x = np.ogrid[:1080, :1920]
    value = 127 + np.random.default_rng(726).normal(0, 1.9, (1080, 1920))
    value -= 11*((x-960)/960)**6 + 9*((y-540)/540)**6
    # A broad reflection on stage left of each enamel barrel.
    for post in POSTS:
        u = (x-post)/150
        sheen = 9*np.exp(-((u+.56)/.21)**2)-10*np.exp(-((u-.83)/.29)**2)
        value += sheen*np.exp(-((y-811)/126)**4)
    return Image.fromarray(value.astype('uint8')).convert('RGB')


def belt(p, frame):
    # The repeating holes wrap under the end pulleys, not in the visible runs.
    for side in (-1, 1):
        for x in range(100, 1810, 24):
            u = x+(side*frame*1.5)%24
            if 107 <= u <= 1804:
                p.box(u, 106-29*side, 13, 6, 3, '#d28d54')
    for x in (111, 1809):
        p.dot(x, 109, 42, INK)
        p.dot(x, 109, 37, BRASS)
        for j in range(4):
            angle = frame*tau/120+j*pi/2
            p.dot(x+30*cos(angle), 109+30*sin(angle), 4, GOLD)
        screw(p, x, 109, 24)


def drive(p, frame, lane, x, bx, by):
    """Wind the spring around, not over, the two guide rails."""
    bottom = by-108
    for part, c in ((0, '#935150'), (1, GOLD)):
        if part:
            for side in (-1, 1):
                rail = [(x+side*8, 154), (bx+side*8, bottom)]
                p.line(rail, INK, 12)
                p.line(rail, OXIDE, 6)
        for j in range(5):
            points = []
            for i in range(15):
                u = part*.5+i/28
                t = (j+u)/5
                points.append((x+(bx-x)*t-28*cos(tau*u), 156+(bottom-156)*t-4*sin(tau*u)))
            p.line(points, INK, 10)
            p.line(points, c, 6)
            if part:
                for point in (points[0], points[-1]):
                    p.dot(*point, 4.7, INK)
                    p.dot(*point, 3, c)
                p.line(points[4:10], CREAM, 2)
    for r, c in ((77, INK), (71, BRASS), (66, GOLD), (60, OXIDE), (56, INK)):
        p.dot(x, 109, r, c)
    a = frame*tau/120 + lane*pi/3
    for j in range(5):
        b = a+j*tau/5
        u, v = x+44*cos(b), 109+44*sin(b)
        p.line([(x, 109), (u, v)], BRASS, 13)
        p.dot(u, v, 8, GOLD)
        p.dot(u, v, 3, INK)
    p.dot(x, 109, 29, ENAMEL[lane][1])
    screw(p, x, 109, 20)


def lamp(p, x, age, power):
    """Two-frame white attack; eight frames of amber before the glass goes dark."""
    if age < 2:
        edge, core, highlight = '#f8a63b', '#fff6d5', '#ffffff'
    elif age < 10:
        edge, core, highlight = '#bd4a22', (247, round(85+66*power-3*(age-2)), 34), '#ffe598'
    else:
        edge, core, highlight = '#101227', '#283053', '#6d7590'
    for w, h, c in ((100, 31, edge), (95, 26, core)):
        p.box(x-w, 810-h, 2*w, 2*h, h, c)
    p.box(x-66, 788, 91, 4, 2, highlight)
    p.box(x+30, 788, 17, 4, 2, highlight)
    for side in (-1, 1):
        p.dot(x+side*76, 810, 5, highlight)


def wing(p, x, y, side, palette, lift):
    """Three linked enamel blades, fanning about a visible pivot."""
    dark, main, bright = palette
    x += side*95
    y += 4
    for j in (2, 1, 0):
        angle = .49+.31*j-lift*(.98+.07*j)
        a, b = side*cos(angle), sin(angle)
        size = 87-j*9
        def xy(u, v):
            return x+size*u*a-v*b*side, y+size*u*b+v*a*side
        for w, end, c in ((22, 1, INK), (17, .94, dark), (14, .85, main)):
            pts = [xy(.49*end+.52*end*cos(tau*k/32), w*sin(tau*k/32)) for k in range(32)]
            p.poly(pts, c)
        p.line([xy(.4, -6), xy(.72, -4)], bright, 4)


def bird(p, x, y, lane, action, gaze, blink):
    dark, main, bright = ENAMEL[lane]
    # Lamp-black felt sole terminates precisely at y+180, in the drum plane on impact.
    p.box(x-12, y+84, 24, 74, 5, INK)
    p.box(x-7, y+91, 14, 54, 2, BRASS)
    p.box(x-4, y+91, 4, 54, 2, CREAM)
    for w, h, dy, c in ((44, 26, 154, INK), (39, 21, 153, '#a75a49'),
                        (38, 18, 150, '#efac70'), (34, 12, 147, CREAM)):
        p.oval(x, y+dy, w, h, c)
    p.box(x-20, y+123, 40, 13, 5, OXIDE)
    p.box(x-17, y+121, 34, 9, 4, GOLD)
    # Ear profiles and the length of the feathers distinguish the voices in silhouette.
    for s in (-1, 1):
        wing(p, x, y, s, ENAMEL[lane], action)
        a, b = ((93, 106), (66, 125), (100, 121), (78, 111))[lane]
        for k, c in ((0, INK), (8, dark), (16, bright)):
            p.poly([(x+s*(23+k), y-71), (x+s*(a-k*.65), y-b+k),
                    (x+s*(100-k), y-23)], c)
    p.box(x-33, y-118, 66, 28, 8, INK)
    p.box(x-29, y-113, 58, 16, 5, GOLD)
    # Progressively offset enamel coats give the shell a rolled edge.
    for w, h, dy, r, c in ((113, 105, 0, 84, INK), (107, 99, 0, 80, dark),
                           (105, 92, -6, 78, main), (99, 77, -17, 73, bright),
                           (98, 76, -9, 70, main)):
        p.box(x-w, y+dy-h, 2*w, 2*h, r, c)
    for s in (-1, 1):
        screw(p, x+107*s, y+5, 14)
        p.oval(x+75*s, y+39, 16, 7, bright)
        for i in range(2):
            p.line([(x+s*(61+i*13), y+56), (x+s*(55+i*13), y+63)], dark, 4)
        # Hinged shutters squeeze to a smiling arc on the downbeat.
        u, v = x+s*44, y-9
        for r, c in ((46, INK), (42, GOLD), (38, OXIDE), (35, dark)):
            p.dot(u, v, r, c)
        open_y = 34*(1-blink)
        if open_y > 4:
            p.oval(u, v, 34, open_y, CREAM)
            pup = u+gaze*10-s*3
            p.oval(pup, v+open_y*.1, 19, open_y*.68, INK)
            p.oval(pup-5, v-open_y*.16, 6, open_y*.16, '#ffffff')
            p.oval(pup+8, v+open_y*.32, 3, open_y*.08, '#74c7c7')
        else:
            p.line([(u+i*2, v-6+.12*i*i) for i in range(-10, 11)], CREAM, 6)
    p.poly([(x-26, y+28), (x, y+9), (x+26, y+28), (x, y+59)], INK)
    p.poly([(x-19, y+28), (x+19, y+28), (x, y+49)], '#ff8e31')
    p.poly([(x-19, y+28), (x, y+16), (x+19, y+28)], GOLD)
    p.line([(x-9, y+26), (x, y+20)], CREAM, 3)
    star(p, x, y-63, 15, CREAM)
    for i in (-1, 0, 1):
        u = x+20*i
        v = y+77-5*abs(i)
        p.poly([(u-8, v-5), (u, v+2), (u+8, v-5), (u, v+9)], bright)


def stroke(frame, lane, notes):
    """Isolated strikes have a wind-up and free rebound; rolls share a short arc."""
    before = max((n for n in notes if n['frame'] <= frame), key=lambda n: n['frame'], default=None)
    after = min((n for n in notes if n['frame'] > frame), key=lambda n: n['frame'], default=None)
    age = frame-before['frame'] if before else 1000
    wait = after['frame']-frame if after else 1000
    power = before['velocity']/127 if before else 0
    phase = frame*tau/74+lane*1.73
    gap = 126+lane*4+8*sin(phase)
    if age+wait <= 16:
        gap = min(gap, (age+wait)*(7+2*power))*sin(pi*age/(age+wait))
    else:
        gap += 21*ease(wait, 6, 13)*(1-ease(wait, 6, 13))*4
        gap += 17*power*ease(age, 0, 7)*(1-ease(age, 7, 18))
        gap *= (1-max(0, 1-age/8)**2)*(1-max(0, 1-wait/7)**2)
    x = POSTS[lane]+7*sin(phase*.83)*min(1, gap/124)
    y = 530-gap
    lift = .19+.10*sin(phase)+.96*(1-ease(age, 1, 12)*ease(wait, 0, 7))
    # A six-frame roll is one expression, not two blinks in a tenth of a second.
    blink = 1 if age+wait <= 8 else 1-ease(min(age, wait), 1, 3.6)
    return x, y, lift, blink, age, power


def play(p, f, lane, notes, gaze):
    x, y, lift, blink, age, power = stroke(f, lane, notes)
    post = POSTS[lane]
    drive(p, f, lane, post, x, y)
    lamp(p, post, age, power)
    shadow = max(0, (y-366)/164)
    ink = (round(223-53*shadow), round(144-58*shadow), round(92-23*shadow))
    p.oval(x, 710, 28+26*shadow, 6+6*shadow, ink)
    if age < 13:
        # Radiating accents are mechanical echoes; the glass has its own release.
        q = age/13
        radius = 48+104*(1-(1-q)**2)
        for s in (-1, 1):
            for i in range(4):
                a = .36+.29*i
                base = 64+87*q+12*i
                tip = base+(29+20*power)*(1-q)**1.25
                p.line([(post+s*r*cos(a), 704-r*sin(a)) for r in (base, tip)],
                       CREAM if i%2 else GOLD, 6*(1-q))
            star(p, post+s*(128+51*q), 635-78*q, (18+8*power)*(1-q), CREAM)
        p.line([(post+radius*cos(k*tau/80), 710+radius*.21*sin(k*tau/80))
                for k in range(81)], CREAM, 6*(1-q))
    bird(p, x, y, lane, lift, gaze, blink)


def draw(frame: int, brief: dict) -> Image.Image:
    """Evaluate a fresh frame by absolute note positions, including during a double."""
    p = Paint(stage().copy())
    belt(p, frame)
    # Eyes lead toward the next player. Crossfade the gaze at handovers.
    gaze = [0.0]*4
    for note in brief['notes']:
        t = note['frame']-frame
        if -3 <= t <= 9:
            envelope = ease(t, -3, 3)*(1-ease(t, 3, 9))
            for lane in range(4):
                gaze[lane] += max(-1, min(1, note['lane']-lane))*envelope
    for lane in range(4):
        track = [n for n in brief['notes'] if n['lane']==lane]
        play(p, frame, lane, track, max(-1, min(1, gaze[lane])))
    return ImageChops.add(p.im.reduce(SS), patina(), offset=-127)
