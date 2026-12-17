"""Pearlwake: two lacquer koi counters on a wave-cut table."""
from functools import lru_cache
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def disk(d,x,y,r,colour):
    d.ellipse((x-r,y-r,x+r-1,y+r-1),colour)


def burst(d,x,y,r,c):
    d.polygon([(x+r*(1 if i%2==0 else .23)*cos(i*pi/4),
                y+r*(1 if i%2==0 else .23)*sin(i*pi/4)) for i in range(8)],c)


@lru_cache(maxsize=1)
def table():
    rng = Random(42)
    y,x = np.ogrid[:1080,:1920]
    u,v = (x-960)/900,(y-540)/510
    t = .55*u+v
    pool = 52*np.exp(-1.55*(u*u+v*v))+12*np.exp(-6*(t+.26)**2)
    ray = 4*np.cos(22*t+1.4*np.sin(6*u)) + 2*np.cos(143*t)
    grain = np.random.default_rng(82).normal(0,1.2,pool.shape)
    z = pool+ray+grain
    base = Image.fromarray(np.uint8(np.stack([9+.106*z,36+z,54+z*.76],axis=2)))
    im = base.resize((3840,2160),Image.Resampling.BICUBIC)
    d = ImageDraw.Draw(im)
    # Inlaid edge waves and stippled foam; keep the middle quiet behind the fish.
    for side in (1,-1):
        def rim(x,y):
            return (x*2,y*2) if side==1 else (3840-x*2,2160-y*2)
        for j in range(25):
            points = []
            for i in range(-16,700,4):
                q = i/700
                wave = 76*sin(i/78+j*.05)*(1-q)+24*sin(i/29-j*.07)*(1-q)
                points.append(rim(i,730+wave+395*q+j*12))
            d.line(points,fill=('#458588' if j%7==0 else '#215561'),width=3 if j%7==0 else 2)
        for i in range(40):
            fx = rng.randrange(55,476)
            fy = 659+fx*.61+rng.randint(-50,125)
            a,b = rim(fx,fy)
            r = rng.choice((2,3,5,10))
            disk(d,a,b,r,rng.choice(('#548b94','#be9d62','#e8ce90')))
        for j in range(6):
            a,b = rim(139,849)
            r = 112+j*16
            d.arc((a-r,b-r,a+r,b+r),178 if side==1 else 358,
                  450 if side==1 else 630,'#679b99' if j==5 else '#41818a',4)
    for rad,c,w in ((275,'#2e6872',3),(301,'#326970',3),(305,'#847656',3),
                    (311,'#285d69',3),(441,'#285563',2)):
        r = rad*2
        d.ellipse((1920-r,1080-r,1920+r,1080+r),outline=c,width=w)
    for j in range(120):
        a = j*tau/120
        def cog(r):
            return (1920+r*2*cos(a),1080+r*2*sin(a))
        if j%15==0:
            burst(d,*cog(288),21,'#f6cf80')
        elif j%5==0:
            d.line((cog(281),cog(295)),'#aa986f',4)
        else:
            disk(d,*cog(288),3,'#628680')
    for j in range(12):
        pts = []
        for k in range(91):
            a = tau*(j+.5)/12+.18*cos(k*tau/90)
            r = 145+116*sin(k*tau/90)
            pts.append((1920+2*r*cos(a),1080+2*r*sin(a)))
        d.line(pts,'#2e7179',3)
    for j in range(125):
        a,b = rng.randrange(95,3745),rng.randrange(90,2070)
        disk(d,a,b,rng.choice((1,2,3,4)),rng.choice(('#619392','#bba171','#6f948c')))
    for inset,w,c in ((0,20,'#081927'),(10,6,'#765040'),(16,3,'#e4b675'),
                      (19,4,'#5d413a'),(23,10,'#101d29'),(33,2,'#b09366'),
                      (39,1,'#866849')):
        k = 2*inset
        d.rounded_rectangle((k,k,3839-k,2159-k),radius=112-k,outline=c,width=2*w)
    for x,y in ((112,112),(1808,112),(112,968),(1808,968)):
        a,b = 2*x,2*y
        for i in range(8):
            t = i*tau/8
            u,v = 55*cos(t),55*sin(t)
            d.polygon([(a+u*1.6,b+v*1.6),(a+u*.8-v*.23,b+v*.8+u*.23),
                       (a+u*.3,b+v*.3),(a+u*.8+v*.23,b+v*.8-u*.23)],'#b78a53')
        for r,c in ((49,'#14192a'),(44,'#ffd897'),(40,'#423155'),(28,'#d455ff')):
            disk(d,a,b,r,c)
    return im.resize((1920,1080),Image.Resampling.LANCZOS)


@lru_cache(maxsize=2)
def token(jade):
    """A hand-painted koi pair bends around each central cabochon."""
    size = 760
    im = Image.new('RGBA',(size,size))
    d = ImageDraw.Draw(im)
    mint = ('#37f6ce','#064647','#106662','#a1eacc','#8674ff')
    red = ('#ff4751','#651a3a','#a8313c','#ffa662','#ffdc39')
    edge,base,inside,scale,stone = mint if jade else red
    for r,c in ((358,edge),(322,base),(311,'#ffe79e'),(305,base),(290,inside)):
        disk(d,380,380,r,c)
    for k in range(48):
        a = k*tau/48
        disk(d,380+279*cos(a),380+279*sin(a),4 if k%4 else 7,'#ebc07b')
    for k in range(2):
        # The head leads. The two tail lobes fan out to meet the next fish.
        a = -.27+pi*k+(.67 if jade else 0)
        def xy(t,r):
            return 380+r*cos(a+t),380+r*sin(a+t)
        def flank(t,sign):
            return xy(.35+1.98*t,180+17*sin(t*tau)+sign*(1-t**1.65)*60)
        ivory = '#fff3cd' if k else '#fbd37c'
        d.polygon([xy(2.18,152),xy(2.22,201),xy(2.5,238),xy(2.83,236),
                   xy(2.58,179),xy(2.82,119),xy(2.5,122)],scale)
        for s in (1,-1):
            d.polygon([xy(.62,180),xy(1.01,180+s*83),xy(1.35,180+s*87),
                       xy(1.14,180)],scale)
        d.polygon([flank(i/80,1) for i in range(81)]+
                  [flank(i/80,-1) for i in range(80,-1,-1)],ivory)
        disk(d,*xy(.35,180),60,ivory)
        for t,r,z in ((.59,175,28),(.89,211,23),(1.35,178,26),(1.72,153,14)):
            disk(d,*xy(t,r),z,inside)
        for r in (146,214):
            disk(d,*xy(.25,r),11,base)
            disk(d,*xy(.24,r),4,'#fff8db')
        d.arc((113,113,647,647),round(a*180/pi+12),round(a*180/pi+39),'#fff7dc',4)
    for r,c in ((103,base),(92,'#ffe8a0'),(85,'#102137'),(65,stone)):
        disk(d,380,380,r,c)
    return im.resize((190,190),Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def shadow():
    im = Image.new('RGBA',(220,220))
    disk(ImageDraw.Draw(im),110,115,91,(0,8,25,168))
    return im.filter(ImageFilter.GaussianBlur(5))


def positions(f,b,swap=False):
    ticks = f-120
    incoming = ((5,1),(-4,-1))
    if ticks<=0:
        speeds = incoming
    elif swap:
        speeds = incoming[::-1]
    elif b['restitution']==1:
        speeds = ((-3,-3),(4,3))
    else:
        speeds = ((-1,-2),(2,2))
    return tuple((x+ticks*dx,y+ticks*dy)
                 for (x,y),(dx,dy) in zip(((880,500),(1040,580)),speeds))


def paint(f,b,swap=False,centres=None):
    im = table().copy()
    if centres is None:
        centres = positions(f,b,swap)
    if 120<=f<=149:
        t = (f-120)/30
        ripples = Image.new('RGBA',(720,720))
        d = ImageDraw.Draw(ripples)
        fade = round(232*(1-t)**1.5)
        for r in (80+236*t,58+220*t):
            d.ellipse((360-r,360-r,360+r,360+r),outline=(248,225,162,fade),width=3)
        for j in range(20):
            a = j*tau/20+.18
            r = 116+139*t+44*sin(7*a)
            burst(d,360+r*cos(a),360+r*sin(a),14-9*t,(255,244,189,fade))
        im.paste(ripples,(600,180),ripples)
    for x,y in centres:
        im.paste(shadow(),(x-110,y-110),shadow())
    for i,(x,y) in enumerate(centres):
        im.paste(token(i),(x-95,y-95),token(i))
    return im


def draw(frame,brief):
    return paint(frame,brief)
