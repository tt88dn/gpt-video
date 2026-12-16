"""Sidekick: pull apart two sun-and-moon friction discs for a solo turn."""
from functools import lru_cache
from math import cos, sin, pi, tau

import numpy as np
from PIL import Image, ImageDraw

from lab.paint import Paint, arc, ease

INK = '#1a1846'
NAVY = '#322661'
WARM = '#fff0bb'
RED = '#fe562f'
BLUE = '#53a3ff'


def star(p,x,y,r,col,angle=0):
    pts=[]
    for k in range(8):
        a=angle+k*pi/4
        rad=r if not k%2 else r*.31
        pts.append((x+rad*cos(a),y+rad*sin(a)))
    p.poly(pts,col)


def ring(p,c,r,fill,width=2):
    a=arc(c,c,r,r,0,360)
    p.line(a+[a[0]],fill,width)


def rot(a,d,h=0):
    return (328+d*cos(a)-h*sin(a),328+d*sin(a)+h*cos(a))


def finish(p):
    w,h=p.im.size
    return p.im.resize((w//2,h//2),Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def housing():
    p=Paint(Image.new('RGB',(3840,2160),'#f8c441'))
    for x in range(-1200,1920,48):
        p.line([(x,0),(x+1080,1080)],'#ef9f31',7)
    for x,y,w,h,r,c in [(43,68,1834,964,103,INK),(43,47,1834,965,103,INK),
                        (49,53,1822,940,98,'#d95947'),(49,53,1822,920,98,'#ffa478'),
                        (55,62,1810,908,92,'#fb8060'),(106,144,1708,760,370,'#ed6249'),
                        (106,140,1708,760,370,INK),(113,147,1694,746,363,NAVY)]:
        p.box(x,y,w,h,r,c)
    for x in (101,1819):
        for y in (105,929):
            for r,c in ((21,INK),(16,'#db5846'),(13,'#f9b665')):
                p.dot(x,y,r,c)
            p.line([(x-8,y+6),(x+8,y-6)],INK,5)
    # The deck's top carries a little rising sun and a flat band of music.
    for j in range(142):
        h=round(4+abs(19*sin(.11*j)*cos(.41*j)))
        p.box(251+10*j,102-h,5,2*h,2,INK)
    for x in (187,1733):
        for d,c in [(29,INK),(23,WARM),(17,'#f5b632')]:
            p.dot(x,103,d,c)
        star(p,x,103,14,INK,.32)
    # Common bed, circular recess, and the right-hand slider rails.
    p.box(190,175,1570,697,348,'#291f50')
    for y in (323,725):
        p.box(774,y-19,883,38,18,INK)
        p.box(778,y-14,875,28,14,'#504581')
        p.box(778,y-10,875,4,2,'#9988c2')
        for x in range(800,1620,26):
            p.line([(x,y+4),(x+6,y-3)],'#261d4d',4)
    for j in range(2):
        for y in (219,829):
            for k in range(13):
                x=(908+14*k) if j==0 else (714+14*k)
                p.dot(x,y,3,'#685988')
    # A triple star only visible while the carriage is open.
    for x,y,r in [(1010,524,58),(1077,471,22),(944,579,20)]:
        star(p,x,y,r,'#ffbc38',.17)
        star(p,x,y,r*.58,WARM,.17)
    for i in range(2):
        x=150 if i==0 else 1770
        for k in range(9):
            y=524+32*(k-4)
            p.box(x-19,y-7,38,14,7,INK)
            p.box(x-16,y-5,32,6,3,'#8a6496')
    for j in range(24):
        x=263+60*j
        p.box(x,921,34,24,7,INK)
        p.box(x+3,924,28,16,4,'#fec066' if j%8<6 else '#f05a48')
    im=np.asarray(finish(p)).astype('int16')
    grain=np.random.default_rng(81).normal(0,1.45,(*im.shape[:2],1)).astype('int16')
    return Image.fromarray(np.clip(im+grain,0,255).astype('uint8'))


@lru_cache(maxsize=2)
def disc(moon):
    """An index lens on the label and a comet on the independently tested tread."""
    p=Paint(Image.new('RGBA',(1312,1312)))
    rim,bright,paint,dark=(BLUE,'#accdff','#5247a6','#30306b') if moon else (
        RED,'#ffa14a','#972559','#4b1d43')
    for r,c in ((320,rim),(301,INK),(296,bright),(292,INK),(286,dark)):
        p.dot(328,328,r,c)
    for j in range(72):
        a=tau*j/72
        p.line([rot(a,288),rot(a,293)],bright if j%3==0 else paint,3)
    for r in range(188,284,7):
        ring(p,328,r,paint if (r//7)%4 else bright,1.1)
    # Cut paper glints run around both LPs, leaving the tread index exposed.
    for j in range(16):
        a=2*pi*j/16
        if j==0:
            continue
        star(p,*rot(a,244),16 if j%2==0 else 8,bright,a)
    for r,c in ((181,INK),(176,bright),(170,WARM),(165,paint)):
        p.dot(328,328,r,c)
    if moon:
        p.dot(328,328,155,'#3c3492')
        p.dot(291,328,111,'#fcefb5')
        p.dot(333,285,106,'#3c3492')
        for x,y,r in ((208,349,15),(231,386,8),(263,412,10)):
            p.dot(x,y,r,'#e9bb8e')
        for x,y,r in ((279,223,11),(374,250,21),(402,326,12),(315,278,14),
                      (264,319,21),(350,210,5),(247,265,6),(387,371,7)):
            star(p,x,y,r,WARM,.33)
    else:
        for j in range(19):
            a=j*tau/19
            p.poly([rot(a,35,-12),rot(a-.25,162,-16),rot(a-.22,162,9),
                    rot(a,35,6)],'#ff9440')
        p.dot(328,328,98,'#f9b034')
        for dy in (-40,-18,5,28,51):
            half=(96**2-dy**2)**.5
            p.line([(328-half,328+dy),(328+half,328+dy)],'#fbe17a',7)
        for x,y,r in ((222,356,25),(291,213,17),(385,436,16)):
            star(p,x,y,r,WARM,.34)
    # Brass cue with a circular emerald lens. The same colour is never used on the art.
    p.line([(404,328),(453,328)],INK,16)
    p.line([(402,328),(453,328)],WARM,7)
    for x,y,r,c in [(451,328,31,INK),(451,328,26,WARM),(451,328,21,INK),(451,328,16,'#0cffaa')]:
        p.dot(x,y,r,c)
    # A comet stretches back along the outer band.
    for k in range(3):
        r=235+k*10
        p.line([rot(-.085-i*.014,r) for i in range(23+k*8)],INK,9)
        p.line([rot(-.085-i*.014,r) for i in range(23+k*8)],WARM,4)
    for r,c in ((32,INK),(27,WARM),(23,INK),(18,'#0cffaa')):
        p.dot(572,328,r,c)
    for r,c in ((66,INK),(60,WARM),(54,rim),(47,INK),(39,bright),(32,INK),(23,'#ff10b1')):
        p.dot(328,328,r,c)
    return finish(p).convert('RGBa')


def pose(f,b):
    u=max(0,min(1,(min(f,300-f)-72)/36))
    travel=round(b['travel_px']*sin(pi*u/2))
    solo=b['solo_deg']*ease(f,108,192)
    return travel, -40+2*f, 220-2*f+solo


def draw(f,b):
    im=housing().copy()
    dist,a,c=pose(f,b)
    for i,angle,x in [(False,a,572),(True,c,1212+dist)]:
        layer=disc(i).rotate(-angle,resample=Image.Resampling.BICUBIC).convert('RGBA')
        im.paste(layer,(x-328,196),layer)
    return im
