"""An engraved water garden for six voices. All time is integer-frame addressable."""
from functools import lru_cache
from math import cos, exp, hypot, pi, sin, sqrt, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw

CENTERS = ((290, 1510), (777, 1300), (301, 1010), (767, 810), (296, 568), (742, 328))
SIZE = (1080, 1920)
GOLD = (232, 179, 95)
IVORY = (255, 239, 189)


def _mix(a, b, ratio):
    return tuple(round(x + (y - x) * ratio) for x, y in zip(a, b))


def _radial(x, y, r, a):
    return x + r * cos(a), y + r * sin(a)


def _disk(d, x, y, r, fill, outline=None, width=1):
    d.ellipse((x - r, y - r, x + r, y + r), fill, outline, width)


def _pad(d, x, y, r, theta, rng):
    """Lacquered lily pad with a slightly scalloped perimeter and radial veins."""
    bright = rng.random()
    ink = _mix((19, 67, 75), (22, 109, 101), bright)
    hi = _mix((60, 117, 113), (87, 169, 137), bright)
    def edge(t):
        return r * (1 + 0.028 * sin(7*t) + 0.012 * sin(15*t) + 0.06 * cos(3*t))
    angles = [theta + 0.11 + (tau - .34)*i/144 for i in range(145)]
    pts = [(x, y)] + [_radial(x, y, edge(a), a) for a in angles]
    d.polygon([(sx + 12, sy + 20) for sx, sy in pts], (7, 31, 52))
    d.polygon(pts, ink)
    d.line(pts + pts[:1], hi, width=4)
    d.line(pts[19:57], (187, 177, 105), width=3)
    for j in range(17):
        a = angles[round(3 + 8.4*j)]
        end = edge(a)
        p = [_radial(x, y, end*i/17, a + .2*(1-i/17)**2) for i in range(17)]
        d.line(p, _mix(ink, hi, 0.60), width=2)
        for i in (7, 11, 13):
            d.line([p[i], _radial(x, y, end*(i+2.3)/17, a - .1)],
                   _mix(ink, hi, .42), width=2)
    for size in (0.074, 0.028, 0.019):
        a = rng.uniform(0, tau)
        cx, cy = _radial(x, y, .67*r, a)
        z = r*size
        _disk(d, cx+1, cy+2, z, (11, 46, 65))
        _disk(d, cx, cy, z*.88, hi)
        _disk(d, cx-.29*z, cy-.33*z, z*.37, (177, 226, 202))


@lru_cache(maxsize=1)
def _pond():
    rng = Random(1601)
    # A stationary ink wash with a broad diagonal shaft of aquamarine light.
    y, x = np.mgrid[0:384, 0:216]
    v = np.exp(-((x - 93 - 40*np.sin(.024*y)) / 91)**2 - ((y-124)/260)**2)
    rgb = np.array([6, 21, 42]) + v[:, :, None] * np.array([8, 48, 48])
    pond = Image.fromarray(rgb.astype('uint8')).resize((2160, 3840), Image.Resampling.BICUBIC)
    d = ImageDraw.Draw(pond, 'RGBA')
    for i in range(155):
        base = 26 * i
        pts = [(x, base + 72*sin(.004*x + .004*base) + 96*cos(.002*x - .006*base))
               for x in range(-10, 2180, 14)]
        d.line(pts, (111, 196, 199, rng.randrange(12, 40)), width=rng.choice((1, 2, 3)))
        p = rng.randrange(100)
        d.line(pts[p:p+rng.randrange(2, 27)], (244, 193, 117, rng.randrange(20, 92)), width=2)
    for x, y, r, theta in (
        (1020, 64, 225, 2.8), (852, 33, 137, 2.6), (120, 0, 153, 1),
        (14, 186, 132, 1.3), (84, 370, 73, 2.8), (-12, 849, 153, 5.3),
        (1060, 520, 126, 3.12), (990, 697, 79, 3.9), (1045, 1050, 131, 3.6),
        (190, 1282, 62, 3.33), (40, 1316, 128, 5.6), (36, 1853, 206, 4.9),
        (294, 1918, 133, 4.4), (1036, 1529, 127, 4.0), (934, 1763, 175, 3.93),
        (757, 1908, 90, 2.94), (1063, 1904, 110, 5.61)):
        _pad(d, x*2, y*2, 2*r, theta, rng)
    for _ in range(1200):
        x, y = rng.randrange(2160), rng.randrange(3840)
        _disk(d, x, y, rng.uniform(.7, 3.6), (196, 214, 173, rng.randrange(25, 140)))
    # A fixed grain avoids turning a static layer into a false motion signal.
    data = np.asarray(pond.resize(SIZE, Image.Resampling.LANCZOS)).astype(np.int16)
    grain = np.random.default_rng(2718).normal(0, 2.3, (*SIZE[::-1], 1)).astype(np.int16)
    return Image.fromarray((data+grain).clip(0, 255).astype('uint8'))


def _fish(im, t, pair):
    """Two carp orbit the same long oval. Bend in body coordinates, not screen space."""
    angle = tau*(.024 + t/11.8) + pair*pi
    x = 535 + 346*cos(angle)
    y = 937 + 720*sin(angle)
    vx, vy = -346*sin(angle), 720*cos(angle)
    a, b = vx/hypot(vx, vy), vy/hypot(vx, vy)
    phase = t*6.48 + pair*2.68
    size = 1.08 if not pair else .92
    tile = Image.new('RGBA', (1280, 1280))
    center_x, center_y = 640 + 2*(x-round(x)), 640 + 2*(y-round(y))
    d = ImageDraw.Draw(tile)
    def point(u, v):
        # Tail moves through a larger arc than the gill plates.
        side = v + 37*(.31+u)**2*sin(phase-4.4*u)
        along = 48 - 247*u
        return center_x+2*size*(a*along-b*side), center_y+2*size*(b*along+a*side)
    def section(u):
        return 54*sqrt(max(0, 1-((u-.04)/.49)**2))*(.93-.74*u)+5
    def stroke(pts, color, width=2):
        d.line([point(u,v) for u,v in pts], color, width=width, joint='curve')
    def spot(uv, r, fill):
        cx, cy = point(*uv)
        _disk(d, cx, cy, 2*r*size, fill)
    warm = (241, 87, 48)
    cream = (255, 225, 169)
    body, marks = (cream, warm) if not pair else (warm, cream)
    # Translucent fan fins first. Outer rays follow the flex of the spine.
    for side in (-1, 1):
        for fin in (0, 1):
            def rib(q, z):
                if fin:
                    return (.405 + z*(.32+.23*q), side*(5 + z**1.3*(8+49*q+6*sin(phase)) + 10*sin(z*pi)))
                return (-.125+z*(.425-.22*q+.04*sin(pi*q)), side*(31+z*(21+40*q+6*sin(phase+1)) + 11*q*sin(pi*z)))
            p = ([point(*rib(0,z/18)) for z in range(18)] +
                 [point(*rib(q/26,1)) for q in range(27)] +
                 [point(*rib(1,z/18)) for z in range(17,-1,-1)])
            d.polygon(p, (*_mix(body, (35, 102, 124), .30), 221))
            d.line(p, GOLD, width=3, joint='curve')
            for k in range(1, 8):
                stroke([rib(k/8, z/18) for z in range(19)], (*IVORY, 205), width=2)
    def arc(u, v):
        return point(u, v*section(u))
    def band(l, r, narrow):
        us = [l + i*(r-l)/53 for i in range(54)]
        return ([arc(u, -narrow) for u in us] + [arc(u, narrow) for u in us[::-1]])
    outline = band(-.45, .53, 1)
    d.polygon(outline, _mix(body, (89, 54, 53), .37))
    d.polygon(band(-.445, .51, .91), body)
    d.line(outline + outline[:1], GOLD, width=3)
    for u, v, length, width in ((-.295, -.15, .09, .49), (-.03, .38, .112, .56),
                                 (.15, -.42, .155, .49), (.388, .01, .067, .83)):
        pts = [arc(u + length*cos(j*tau/42), v + width*sin(j*tau/42)*(.87+.12*cos(j*tau/7)))
               for j in range(42)]
        d.polygon(pts, marks)
    for j in range(-3,4):
        for k in range(7):
            u0 = -.104 + k*.078 + (j % 2)*.04
            v0 = j*.217
            d.line([arc(u0+.026*cos(th*pi/14), v0+.112*sin(th*pi/14))
                    for th in range(-7, 8)], (255, 237, 199, 136), width=2)
    # Gill curves, pupils and a pair of fine whiskers.
    for side in (-1,1):
        stroke([(-.215+.068*(i/14)**2, side*46*i/14) for i in range(15)], (180, 87, 61), 3)
        uv = (-.305, side*31)
        spot(uv, 7.2, GOLD)
        spot(uv, 5.2, (17, 37, 57))
        spot((-.311, side*29.8), 1.9, IVORY)
        stroke([(-.429+.057*(i/14)**2, side*(10+i*2.8)) for i in range(15)], GOLD, 2)
    stroke([(-.05+i*.019, 3*sin(i/5)) for i in range(28)], IVORY, 5)
    stroke([(-.05+i*.019, 6+3*sin(i/5)) for i in range(28)], GOLD, 2)
    # Anti-alias outlines at the end, keeping both axes subpixel aligned.
    crop = tile.getbbox()
    if crop:
        left, top, right, bottom = crop
        left -= left%2
        top -= top%2
        sprite = tile.crop((left, top, right+right%2, bottom+bottom%2))
        sprite = sprite.resize((sprite.width//2, sprite.height//2), Image.Resampling.LANCZOS)
        im.paste(sprite, (round(x)-320+left//2, round(y)-320+top//2), sprite)


def _flower_sprite(hot, odd):
    """Concentric whorls, modeled as folded rather than flat radial petals."""
    layer = Image.new('RGBA', (900, 900))
    d = ImageDraw.Draw(layer)
    for tier, count, radius, width in ((0, 12, 398, 97), (1, 10, 290, 81), (2, 8, 192, 70)):
        for j in range(count):
            a = tau*(j+.5*tier)/count + (0.175 if odd else .01)
            length = radius*(1+.048*cos(j*3.7+tier))
            def pt(s, k):
                r = 20 + s*length
                w = width*(sin(pi*s)**.82)*(1+.16*sin(a))*(k + .16*sin(a*.58))
                return 450 + r*cos(a) - w*sin(a), 450 + r*sin(a) + w*cos(a)
            def vein(k):
                return [pt(i/29, k) for i in range(30)]
            edge = vein(-1) + vein(1)[::-1]
            tone = (.18+.12*tier+.13*cos(a+1.8))
            deep = ((96, 54, 102), (143, 55, 98))[odd]
            base = _mix(deep, (255, 167, 154), tone)
            if hot:
                base = _mix((237, 75, 89), (255, 229, 155), tone+.24)
            d.polygon(edge, base)
            d.polygon(vein(.08) + vein(1)[::-1], _mix(base, (255, 242, 201), .38))
            d.polygon(vein(-.78) + vein(-.32)[::-1],
                      _mix(base, (117, 51, 84), .23))
            d.line(vein(.03), _mix(base, GOLD, .65), width=4)
            d.line(vein(.67), _mix(base, IVORY, .64), width=3)
            d.line(edge, (64, 38, 73), width=6, joint='curve')
            d.line(edge[8:38], IVORY if hot else GOLD, width=3, joint='curve')
    _disk(d, 450, 450, 107, (83, 40, 71), GOLD, 6)
    for j in range(23):
        theta = tau*j/23
        x, y = _radial(450,450, 108+19*sin(3*theta), theta)
        d.line([(450,450), (x,y)], GOLD, 4)
        _disk(d,x,y, 9, IVORY if hot else GOLD)
    _disk(d,450,450, 71, (97, 44, 64), GOLD, 5)
    return layer


@lru_cache(maxsize=4)
def _sprite(hot, odd):
    return _flower_sprite(hot, odd)


@lru_cache(maxsize=4)
def _glow(color):
    z, x = np.mgrid[-1:1:504j, -1:1:504j]
    layer = Image.new('RGBA', (504,504), color)
    layer.putalpha(Image.fromarray((np.exp(-6.5*(x*x+z*z))*206).astype('uint8')))
    return layer


@lru_cache(maxsize=112)
def _scaled(hot, odd, radius):
    return _sprite(hot, odd).resize((2*radius, 2*radius), Image.Resampling.LANCZOS,
                                    reducing_gap=2.)


def _resize(hot, odd, radius):
    # Blend neighbouring subpixel sizes; rounding a slow breath produces visible
    # one-pixel jerks even when the fish are still moving smoothly.
    r = int(radius)
    large = _scaled(hot, odd, r+1)
    pad = Image.new('RGBA', large.size)
    pad.paste(_scaled(hot, odd, r),(1,1))
    return Image.blend(pad, large, radius-r)


def _bloom(im, lane, f, recent):
    x, y = CENTERS[lane]
    if recent:
        age, velocity = f-recent['frame'], recent['velocity']
    else:
        age, velocity = 999, 0
    power = velocity / 127
    strength = (.55 + .45*power)*exp(-age/20)
    # Attack is immediate; the outer petal tips take longer to reach the crest.
    open_amount = (.39+.61*power)*(1-exp(-age/4.2))*exp(-age/24)
    radius = 121 + 5*sin(lane+f/51) + 104*open_amount
    if strength > .01:
        glow = _glow((241, 151, 70))
        im.paste(glow, (x-252,y-252), glow.getchannel('A').point(lambda v:v*strength))
    odd = lane%2
    # Keep the original sprite buffers immutable; every call is seekable.
    disk = _resize(False, odd, radius)
    if strength > .01:
        disk = Image.blend(disk, _resize(True, odd, radius), strength)
    im.paste(disk,(x-disk.width//2,y-disk.height//2),disk)
    d = ImageDraw.Draw(im)
    color = (round(202+.40*velocity),round(104+.92*velocity),80) if age < 8 else (103,47,60)
    _disk(d, x,y, round(radius*.142), color, GOLD, 2)
    _disk(d, x,y, round(radius*.118), None, IVORY if age < 8 else (160, 78, 81), 1)


def draw(frame: int, brief: dict) -> Image.Image:
    """Render one full-resolution RGB frame. The brief's notes are the only clock."""
    t = frame/60
    im = _pond().copy()
    _fish(im,t,0)
    _fish(im,t,1)
    d = ImageDraw.Draw(im,'RGBA')
    rng = Random(7201)
    # Drifting pinpoints are beneath the waterline, well away from the stamen test.
    for _ in range(109):
        x, y, a = rng.uniform(-18,1098), rng.uniform(0,1920), rng.uniform(0,tau)
        x += 28*cos(a+t*.83)
        y = (y-t*(6+2*cos(a)))%1920
        r = (1.58+1.3*sin(a+t*1.71))*rng.uniform(.6,2.2)
        _disk(d,x,y,r,(191,237,204,125))
    recent = [None] * 6
    for note in brief['notes']:
        age = frame - note['frame']
        if not 0 <= age < 98:
            continue
        lane = note['lane']
        recent[lane] = note
        x, y = CENTERS[lane]
        gain = note['velocity']/127
        p = age/98
        for j in range(3):
            rad = 117 + (380 + 104*gain)*(1-(1-p)**1.65) - j*24
            intensity = round((183-34*j)*(1-p)**1.6)
            _disk(d,x,y,rad,None,(*(GOLD if not j else (93,197,188)),intensity),3-j//2)
        for j in range(16):
            a = j*tau/16 + lane + .34*p
            start = _radial(x,y,98+266*sqrt(p)*(1+sin(j*25.4)*.22),a)
            end = _radial(*start,22*(1-p),a)
            d.line([start,end], (*IVORY,round(202*(1-p)**2)), width=3)
            _disk(d,*end,3,(*IVORY,round(210*(1-p)**1.8)))
    for lane, note in enumerate(recent):
        _bloom(im,lane,frame,note)
    return im
