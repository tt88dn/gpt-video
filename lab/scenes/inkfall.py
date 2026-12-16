"""Inkfall: an illustrated sea, two swallows and a single drop of midnight."""
from functools import lru_cache
from math import sin, cos, pi, tau

from PIL import Image
from lab.paint import Paint, ease, arc, paper

INK, BLUE, RIVER, TEAL = '#132646', '#16476b', '#267c8a', '#49b8b2'
ICE, MILK, BLUSH, GOLD = '#b3f1df', '#fff8d9', '#ffd599', '#db8840'
RED, BRICK, BRONZE = '#f04d3c', '#9a433d', '#a46840'


def star(p,x,y,r,c):
    p.poly([(x+q*r*cos(i*pi/4),y+q*r*sin(i*pi/4))
            for i in range(8) for q in (.26 if i%2 else 1,)],c)


def wave(p,x,y,r,colour):
    p.oval(x,y,r,.72*r,colour)
    for j in range(3):
        a=r*(.78-.145*j)
        p.line([(x+a*cos(i*pi/32),y-.72*a*sin(i*pi/32)) for i in range(33)],
               TEAL if colour==BLUE else ICE,2.5)


@lru_cache(maxsize=1)
def book():
    p=Paint(paper((238,105,62),(253,220,148),625).copy())
    for r,c in [(813,BRICK),(808,BLUSH),(796,BRICK),(789,GOLD),(762,MILK),
                (756,BLUSH),(734,MILK)]:
        p.dot(960,576,r,c)
    for i in range(90):
        a=(i+.5)*tau/90
        for t in [0,.5]:
            n=a+t*tau/90
            p.dot(960+775*cos(n),576+775*sin(n),4 if t else 7,MILK)
    for s in [-1,1]:
        def at(x,y):
            return 960+s*x,y
        for i in range(14):
            x=809+45*cos(i*.5)
            y=24+61*i
            star(p,*at(x,y),19 if i%3==0 else 10,MILK)
        # Sun rays and curls stop short of the clear central sky.
        for i in range(49):
            a=(i-24)*.029
            p.line([at(r*cos(a),536+r*sin(a)) for r in
                    (490-38*(i%4),726)],BLUSH,4 if i%4 else 8)
        for i in range(15):
            x=250+((i*253)%450)
            y=68+((i*139)%718)
            star(p,*at(x,y),8+5*(i%3),GOLD)
        for x,y in [(382,319),(572,689),(465,777)]:
            for r,c in [(30,BLUSH),(26,MILK),(21,BLUSH),(17,MILK)]:
                p.dot(*at(x,y),r,c)
            star(p,*at(x,y),14,RED)
        for j in range(3):
            x,y=at(469+j*73,210-33*j)
            p.line([(x+s*i,y+14*sin(i*.061)) for i in range(-118,120)],GOLD,3)
        # Receding sprays frame, rather than cover, the falling bead.
        for i in range(32):
            x=260+(i*397)%742
            y=930-.33*(x-260)-40*cos(i*1.45)
            p.dot(*at(x,y),6+5*(i%4),RIVER)
            p.dot(*at(x-3,y-3),3+3*(i%4),ICE)
    for j,c in enumerate([TEAL,RIVER,BLUE,RIVER,BLUE]):
        for x in range(-100+j%2*83,2060,167):
            y=1017+54*j-249*(abs(960-x)/960)**2
            wave(p,x,y,106,c)
    # A small paper boat waits below the suspended ink. No contact in this shot.
    p.poly([(774,948),(1146,948),(1082,1034),(845,1034)],INK)
    p.poly([(790,955),(1130,955),(1075,1026),(852,1026)],RED)
    p.poly([(960,921),(1040,1007),(882,1007)],INK)
    p.poly([(960,930),(1024,1003),(893,1003)],MILK)
    p.poly([(960,930),(960,1003),(1024,1003)],BLUSH)
    p.poly([(787,955),(1044,1025),(854,1025)],BRICK)
    p.poly([(1134,953),(897,1026),(1076,1026)],BLUSH)
    for x in range(10,2040,172):
        wave(p,x,1105-47*cos(x*.013),109,BLUE)
    return p.finish()


def swallow(p,x,y,s,t):
    theta=.12*sin(t+.34)
    def at(u,v):
        return x+s*(u*cos(theta)-v*sin(theta)),y+v*cos(theta)+u*sin(theta)
    def shape(pts,c):
        p.poly([at(i,j) for i,j in pts],c)
    def oval(u,v,w,h,a,c):
        shape(arc(u,v,w,h,a),c)
    def wing(back):
        a=.68*sin(2*t-.6*back)+.22*back-.28
        ux,uy=(-10,0) if not back else (26,-6)
        def fan(u,v):
            return ux+.81*u*cos(a)-v*sin(a),uy+v*cos(a)+.81*u*sin(a)
        for i in reversed(range(7)):
            reach=(208-14*i)*(.86 if back else 1)
            pts=[(-24,0),(-139+27*i,-reach*.64),(-213+i*45,-reach),
                 (-109+i*28,-reach*.47),(45,4)]
            for k,c in [(1,INK),(.92,BLUE if back else RIVER),(.77,TEAL if not back else RIVER)]:
                shape([fan(u*k,v*k) for u,v in pts],c)
            p.line([at(*fan(u,v)) for u,v in [(-90+i*24,-reach*.44),(-16,1)]],INK,3)
        for i in range(3):
            for j in range(5):
                u,v=fan(-83+j*28+i*4,-68+21*i)
                oval(u,v,12,8,.4+a,[BLUE,TEAL,ICE][i])
    wing(True)
    shape([(-16,2),(-116,-14),(-258,-69),(-156,15),(-263,99),(-99,47),(-12,48)],INK)
    shape([(-85,20),(-137,1),(-222,-46),(-120,14),(-183,63),(-84,29)],TEAL)
    oval(-11,18,125,58,-.12,INK)
    oval(2,23,103,47,-.1,BLUSH)
    oval(10,18,94,39,-.1,MILK)
    oval(61,6,53,38,-.19,RED)
    wing(False)
    shape([(114,-30),(174,-9),(109,1)],INK)
    shape([(119,-24),(158,-11),(115,-6)],GOLD)
    oval(78,-21,54,46,-.12,INK)
    oval(73,-25,46,35,-.12,BLUE)
    oval(73,-25,42,24,-.15,TEAL)
    oval(81,-21,34,21,-.13,MILK)
    oval(91,-20,15,15,0,INK)
    oval(94,-24,5,5,0,MILK)
    shape([(33,-37),(-21,-72),(14,-34),(-22,-47),(37,-15)],INK)
    for i in range(3):
        oval(34-15*i,33+7*i,5,5,0,RED)


def pen(p,x,y):
    for w,c in [(130,INK),(124,GOLD),(118,MILK),(109,ICE),(94,TEAL),(76,RIVER),(64,BLUE),(46,INK)]:
        p.poly([(x-w,-10),(x+w,-10),(x+w,y-170),(x+.38*w,y-74),
                (x+.38*w,y),(x-.38*w,y),(x-.38*w,y-74),(x-w,y-170)],c)
    for s in [-1,1]:
        p.line([(x+101*s,-8),(x+101*s,y-173),(x+35*s,y-72),(x+35*s,y-24)],MILK,8)
        p.line([(x+83*s,-8),(x+83*s,y-169),(x+27*s,y-83)],ICE,5)
    for w,h,c in [(145,29,INK),(139,23,GOLD),(134,18,BLUSH),(128,12,BRONZE)]:
        p.box(x-w,y-182-h,2*w,2*h,h,c)
    for i in range(-5,6):
        star(p,x+23*i,y-182,10,MILK)
    for off in [-113,-58]:
        w=74 if off==-113 else 56
        for h,c in [(10,INK),(5,BLUSH)]:
            p.box(x-w,y+off-h,2*w,2*h,h,c)
    p.box(x-72,y-20,144,36,15,INK)
    p.box(x-67,y-16,134,27,12,BLUSH)
    p.box(x-55,y-7,110,13.5,5,RED)


def draw(frame,b):
    k=frame-b['release']
    t=frame*tau/300
    art=book().copy()
    # At 2x, rasterize only the three moving tiles.
    for s in [-1,1]:
        phi=t+.5*s
        x=960+s*(534+69*cos(phi))
        y=491+77*sin(2*phi)
        box=round(x)-336,round(y)-302,round(x)+336,round(y)+244
        tile=art.crop(box).resize((1344,1092),Image.Resampling.BILINEAR)
        swallow(Paint(tile),x-box[0],y-box[1],-s,phi)
        art.paste(tile.resize((672,546),Image.Resampling.LANCZOS),box)
    # A short pause lets the tip separate before lifting away.
    stage=art.crop((742,0,1178,918)).resize((872,1836),Image.Resampling.BILINEAR)
    p=Paint(stage,(-742,0))
    grow=ease(k,-168,0)
    lift=ease(k,4,163)
    dx,dy=960-72*(1-grow)+59*lift,318-112*(1-grow)-118*lift
    x,y=min(960,dx),dy+121+49*grow if k<0 else 488+328*(max(0,k-4)/145)**2
    flex=.044*sin(max(0,k-4)*pi/30)*(1-lift)
    w,h=(37+49*grow)*(1-flex),(41+49*grow)*(1+flex)
    pen(p,dx,dy)
    # Two straight, optically separated edges protect the instant of release.
    p.poly([(dx+i,dy+j) for i,j in [(-36,15),(36,15),(32,34),(19,55),
                                     (10,63.5),(-10,63.5),(-19,55),(-32,34)]],INK)
    p.poly([(dx-30,dy+16),(dx+17,dy+16),(dx+11,dy+36),(dx-11,dy+52)],BLUE)
    p.oval(dx-16,dy+29,5,4,TEAL)
    if k<0:
        r=4+12*(1-ease(k,-56,0))
        p.box(x-r,dy+38,2*r-.5,68,1,INK)
    p.oval(x,y,w,h,INK)
    p.oval(x,y+.04*h,.93*w,.91*h,BLUE)
    p.oval(x-.07*w,y+.14*h,.81*w,.78*h,RIVER)
    p.oval(x+.065*w,y-.021*h,.78*w,.78*h,INK)
    p.oval(x+.16*w,y-.12*h,.6*w,.6*h,BLUE)
    p.oval(x+.205*w,y-.215*h,.48*w,.48*h,INK)
    for i in range(4):
        a=.52+.32*i
        p.dot(x+.72*w*cos(a),y+.73*h*sin(a),(.054-.006*i)*w,TEAL)
    p.oval(x-.38*w,y-.46*h,.12*w,.155*h,TEAL)
    p.dot(x-.58*w,y-.15*h,.053*w,TEAL)
    star(p,x,y,.39*w,RIVER)
    p.dot(x,y,10,'#41eaff')
    art.paste(stage.resize((436,918),Image.Resampling.LANCZOS),(742,0))
    return art
