"""Upstage: a silent paper concert, with a little stage visible in cutaway."""
from functools import lru_cache
from math import cos, sin, sqrt, pi, tau

import numpy as np
from PIL import Image

from lab.paint import Paint, arc

INK, NIGHT, PURPLE = '#20162e', '#1b1835', '#382441'
CREAM, GOLD, BRASS = '#fff5c9', '#f6b753', '#bc6339'
RED, WINE, VELVET = '#e14142', '#9f2037', '#581835'


def star(p,x,y,r,col=GOLD,n=4,angle=0):
    p.poly([(x+k*r*sin(angle+i*pi/n),y-k*r*cos(angle+i*pi/n))
            for i in range(2*n) for k in [1 if i%2==0 else .38]],col)


def drape(p,side):
    """Two gathered wings, each with an embroidered wrap and hanging cord."""
    def path(u,y):
        return (u if side==1 else 1920-u,y)
    for j in range(31):
        col=[VELVET,'#66142e','#7d192e',WINE,'#ca2a38','#ad2134'][j%6]
        p.poly([path(0,0),path(605-j*19,0),path(351-j*11,490),
                path(310-j*10,548),path(430-j*13,985),path(0,985)],col)
    contour=[path(604,0),path(351,490),path(310,548),path(430,985)]
    p.line(contour,BRASS,15)
    p.line(contour,GOLD,6)
    for j in range(3):
        p.line([path(0,500+18*j),path(180,545+15*j),path(315,504+14*j)],BRASS,13)
        p.line([path(0,497+18*j),path(180,542+15*j),path(315,501+14*j)],GOLD,5)
    p.line([path(315,504),path(384,577),path(384,630)],GOLD,6)
    for x,y,r in [(388,636,21),(388,662,12)]:
        p.dot(*path(x,y),r,BRASS)
        p.dot(*path(x-3,y-4),r-4,GOLD)
    for j in range(-4,5):
        p.line([path(388+j*2,670),path(388+j*7,741-j*j*.6)],(GOLD,BRASS)[j%2],6)


@lru_cache(maxsize=1)
def theatre():
    # A dim oval pool of violet light and a fan of stage-floor planks.
    y,x=np.ogrid[:1080,:1920]
    glow=np.exp(-((x-960)/515)**2-((y-391)/395)**2)
    bg=Image.fromarray((glow[...,None]*[62,28,38]+[22,16,42]).astype('uint8'))
    p=Paint(bg.resize((3840,2160),Image.Resampling.BILINEAR))
    for j in range(27):
        a=(j-13)*.105
        if j%2:
            p.poly([(960,1060),(960+1550*sin(a),1060-1550*cos(a)),
                    (960+1550*sin(a+.047),1060-1550*cos(a+.047))],'#462345')
    rng=np.random.default_rng(254)
    for x,y,r in rng.uniform([338,28,1],[1582,841,5],(155,3)):
        star(p,x,y,r*1.8,'#bd7272') if r>4 else p.dot(x,y,r/2,'#a87678')
    for x,y,r in [(613,267,38),(1225,151,24),(1419,373,34),(509,420,18)]:
        p.line([(x,0),(x,y)],'#98675f',2)
        p.dot(x,y-r*1.2,6,GOLD)
        star(p,x,y,r,GOLD,5)
        star(p,x,y,r*.62,CREAM,5)
    p.dot(1305,267,74,'#dc9046')
    p.dot(1305,261,71,'#ffda83')
    p.dot(1332,240,66,'#532b49')
    star(p,1352,232,19,CREAM)
    for x in (670,1210):
        for r,c in [(166,BRASS),(162,GOLD),(155,VELVET),(147,WINE),(136,'#a32a34')]:
            p.oval(x,-70,318,r,c)
        for j in range(-7,8):
            p.dot(x+301*sin(j*.157),-70+148*cos(j*.157),5,GOLD)
    for r,c in [(161,BRASS),(156,GOLD),(150,VELVET),(140,WINE)]:
        p.oval(960,-104,306,r,c)
    for side in [1,-1]:
        drape(p,side)
    p.box(0,965,1920,120,0,'#3b1732')
    for j in range(-10,11):
        p.poly([(960+j*81,965),(960+j*119,1080),(960+j*119+105,1080),
                (960+j*81+78,965)],'#732640' if j%2 else '#652138')
    for y,w,c in [(985,6,BRASS),(1031,9,INK),(1048,3,BRASS),(1076,4,INK)]:
        p.line([(0,y),(1920,y)],c,w)
    for i in range(18):
        x=42+i*108
        p.oval(x,1026,30,26,INK)
        p.dot(x,1026,20,BRASS)
        p.dot(x,1023,16,GOLD)
        p.dot(x,1019,12,CREAM)
    for s in [0,1720]:
        p.box(s,0,200,980,0,INK)
        for v,c in [(22,BRASS),(36,GOLD),(49,BRASS),(58,WINE)]:
            p.box(s+v,0,200-2*v,955,0,c)
        for y in range(43,965,103):
            p.dot(s+100,y,28,VELVET)
            star(p,s+100,y,23,GOLD,5)
        for y in [0,908]:
            p.box(s-12,y,225,59,6,BRASS)
            p.box(s-8,y+7,216,28,6,GOLD)
    return p.im


def soloist(p,y,a):
    # The paper rabbit squeezes a concertina and bows left and right.
    x=960+21*sin(a*2)
    h=y-179+6*sin(4*a)
    p.oval(960,y-6,233,21,INK)
    for sign in [-1,1]:
        p.oval(960+sign*75,y-15,51,18,'#edba87')
        p.oval(960+sign*76,y-21,45,15,CREAM)
        for size,off,c in [(28,0,INK),(24,0,CREAM),(12,-3,'#ee8871')]:
            p.poly(arc(x+sign*43,h-69,size,55+size+off,
                       sign*.28+.155*sin(2*a),50),c)
    p.oval(x,h+66,87,80,INK)
    p.oval(x,h+64,82,75,'#278679')
    p.oval(x,h+6,104,76,INK)
    p.oval(x,h+3,98,71,'#ebbd87')
    p.oval(x,h-4,96,67,CREAM)
    for s in [-1,1]:
        p.oval(x+s*65,h+18,15,9,'#fb9c79')
        if sin(2*a)>.90:
            p.line([(x+s*53,h+2),(x+s*42,h-3),(x+s*31,h+2)],INK,5)
        else:
            p.oval(x+s*41,h-1,8,12,INK)
            p.dot(x+s*41-2,h-6,3,CREAM)
        p.line([(x,h+15),(x+9*s,h+23),(x+17*s,h+19)],INK,3)
        p.poly([(x,h+67),(x+s*34,h+54),(x+s*31,h+81)],WINE)
    p.poly([(x-10,h+8),(x+10,h+8),(x,h+17)],WINE)
    p.dot(x,h+67,10,RED)
    p.poly([(x-32,h-69),(x-44,h-108),(x-15,h-93),(x,h-120),
            (x+12,h-93),(x+43,h-108),(x+31,h-69)],GOLD)
    p.dot(x,h-84,8,RED)
    w=106+42*sin(3*a)
    cy=y-67
    p.box(960-w-8,cy-43,2*w+16,86,5,INK)
    for j in range(12):
        u=960-w+2*w*j/12
        p.poly([(u,cy-35),(u+w/12,cy-42),(u+w/12,cy+42),(u,cy+35)],WINE)
        p.line([(u+w/12,cy-41),(u+w/12,cy+41)],'#f68a57',3.5)
    for sign in [-1,1]:
        u=960+sign*(w+17)
        p.box(u-28,cy-48,56,96,9,INK)
        p.box(u-24,cy-44,48,88,6,RED)
        p.box(u-18,cy-37,36,74,4,WINE)
        for j in range(5):
            if sign==-1:
                p.box(u-16,cy-34+j*14,30,12,2,CREAM)
                if j in [0,1,3]:
                    p.box(u-15,cy-25+j*14,18,7,0,INK)
            else:
                for k in [-1,1]:
                    p.dot(u+k*7,cy-29+14*j,4,CREAM)
        p.oval(u+sign*32,cy+4,16,27,INK)
        p.oval(u+sign*33,cy+4,13,23,CREAM)
        for j in range(3):
            star(p,960+sign*(239+j*47),y-113-j*39+17*sin(a*3+j),
                 13+5*sin(a*3+j),GOLD,4,a*sign)


def deck(p,y,sign):
    # Dark sliding channel with lilac lining; mint strip on the outside edge.
    p.box(462,y-30,996,60,22,INK)
    p.box(469,y-25,982,50,17,BRASS)
    p.box(476,y-20,968,40,12,GOLD)
    p.box(489,y-14,942,28,10,INK)
    p.box(498,y-6,924,12,4,'#af6cff')
    p.box(455,y+sign*43-16,1010,32,10,INK)
    p.box(462,y+sign*43-11,996,22,6,'#278679')
    p.box(477,y+sign*43-5,966,10,3,'#65f5b1')
    for x in (478,1442):
        p.dot(x,y,15,INK)
        star(p,x,y,11,CREAM)


def draw(frame,b):
    a=tau*frame/300
    peak=b['turn']
    phase=frame/peak if frame<=peak else (300-frame)/(300-peak)
    rise=357-139*cos(pi*phase)
    top,base=902-rise,902
    start,end=654,654+sqrt(720**2-rise**2)
    p=Paint(theatre().copy())
    soloist(p,top-58,a)
    deck(p,top,-1)
    deck(p,base,1)
    for l,r,col in [(top,base,'#ff7421'),(base,top,'#219bec')]:
        for width,c in [(42,INK),(34,BRASS),(29,'#ffcc73'),(23,INK),(15,col)]:
            p.line([(start,l),(end,r)],c,width)
    for y in (top,base):
        for r,col in [(33,INK),(27,GOLD),(22,INK),(16,'#caff36')]:
            p.dot(start,y,r,col)
        for r,col in [(35,INK),(30,GOLD),(25,INK),(18,'#17f5fa')]:
            p.box(end-r,y-r+3,2*r,2*r-6,7,col)
        p.dot(start,y,6,INK)
        p.box(end-9,y-3,18,6,2,INK)
    cx,cy=(start+end)/2,(top+base)/2
    for r,c in [(76,INK),(71,BRASS),(67,GOLD),(60,INK),(56,NIGHT)]:
        p.dot(cx,cy,r,c)
    for j in range(12):
        t=j*tau/12+a
        p.dot(cx+64*cos(t),cy+64*sin(t),2.7,CREAM)
    p.dot(cx,cy,16,'#ff389f')
    star(p,cx,cy,8,CREAM,5,-a)
    return p.finish()
