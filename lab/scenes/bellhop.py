"""Two small musicians on the lid of a revolving music box."""
from functools import lru_cache
from math import sin, cos, pi, sqrt
from random import Random

import numpy as np
from PIL import Image
from lab.paint import Paint, ease, arc

INK='#211b35'
WOOD='#523049'
GOLD='#da7845'
LIGHT='#ffce78'
MILK='#ffebbb'
INDIGO='#313058'
BONE='#fff8e4'
RAIL='#2b2543'


def star(p,x,y,w,h,colour,a=0):
    p.poly([(x+w*cos(a+i*pi/4)*(.30 if i%2 else 1),
             y+h*sin(a+i*pi/4)*(.30 if i%2 else 1)) for i in range(8)],colour)


def jewel(p,x,y,c,r):
    for n,col in ((1.61,INK),(1.43,GOLD),(1.32,MILK),(1.18,WOOD),(1,c)):
        p.dot(x,y,r*n,col)


@lru_cache(maxsize=1)
def theatre():
    # Folds and scallops on a midnight velvet proscenium.
    y,x=np.ogrid[:2160,:3840]
    dist=((x-1920)/1550)**2+((y-740)/1234)**2
    z=np.exp(-dist)
    image=Image.fromarray(np.uint8(np.stack((24+57*z,23+48*z,50+93*z),axis=-1)))
    p=Paint(image)
    rng=Random(6235)
    for i in range(120):
        x,y=rng.randrange(180,1740),rng.randrange(10,481)
        r=rng.choice([1.3,2.6,3.3])
        star(p,x,y,r,1.42*r,rng.choice(('#8887bb','#e9a16a','#ebcd9d')))
    for i in (-1,1):
        a=960+i*698
        cable=[(a-i*j*15,76-j*1.32+89*sin(j*pi/42)) for j in range(43)]
        p.line(cable,INK,5)
        p.line(cable,LIGHT,2)
        for j,(x,y) in enumerate(cable):
            if not j%3:
                p.line([(x,y),(x,y+25)],GOLD,3)
                p.dot(x,y+24,7,WOOD)
                p.dot(x,y+24,4,MILK)
        for j in range(5):
            x=960+i*(970-61*j)
            p.oval(x,0,173-17*j,620-100*j,INK)
            p.oval(x,0,166-17*j,605-100*j,('#782f55','#a4415b')[j%2])
            p.oval(x+12*i,0,134-17*j,579-103*j,'#9f395c')
            p.oval(x+20*i,0,80-13*j,507-92*j,'#bc4661')
        for j in range(3):
            x=960+i*(931-67*j)
            p.oval(x,1090,106,571-110*j,INK)
            p.oval(x,1090,99,563-110*j,'#722642')
            p.oval(x+13*i,1090,72,520-110*j,'#a23e59')
        for j in range(2):
            x=960+i*(601-145*j)
            h=254-85*j
            p.line([(x,0),(x,h)],'#9e6e65',2)
            p.dot(x,h-40,6,GOLD)
            star(p,x,h,20,37,INK)
            star(p,x,h,16,31,LIGHT)
        # The centre and the bottom stud stay with the theatre, not the rotor.
        x=960+774*i
        p.line([(x,469),(x,692)],INK,28)
        p.line([(x,470),(x,670)],GOLD,18)
        p.line([(x-3,470),(x-3,670)],LIGHT,6)
        jewel(p,x,537,'#f331dc',18)
        star(p,x,466,21,30,LIGHT)
    for a,b,c,d in [(689,101,780,280),(688,83,789,292),(688,64,796,297),
                    (688,23,794,297),(688,9,788,290),(688,0,780,283)]:
        p.oval(960,a+b,c,d,{101:INK,83:GOLD,64:WOOD,23:LIGHT,9:GOLD,0:INK}[b])
    for i in range(-19,20):
        a=i*pi/40
        X=960+794*sin(a)
        Y=738+297*cos(a)
        p.dot(X,Y,7,LIGHT)
        p.dot(X,Y-2,4,MILK)
    for w,h,c in [(770,277,'#6f425b'),(762,273,'#f2a157'),(755,268,'#5a3758'),
                  (731,256,'#472f50'),(664,233,'#553956'),(644,227,'#422644'),
                  (538,199,'#623c50'),(473,167,INDIGO),(456,161,'#251f42')]:
        p.oval(960,688,w,h,c)
    for j in range(4):
        p.line(arc(960,688,445-20*j,155-7*j,0,90),('#725075','#453f6e')[j%2],2)
    jewel(p,960,1032,'#f331dc',16)
    return image


def angle(f,b):
    return pi*sum(ease(f,*q) for q in b['turns'])+.075*sin(pi*f/32)


def gap(f,hits):
    close=max(ease(f,k-7,k)*(1-ease(f,k,k+6)) for k in hits)
    return 39*sqrt(1-close)


def tower(p,tone,age,g,variant=0):
    if tone=='coral':
        edge,face,lit,inlay,pin='#a83146','#e84b43','#ff8060','#ffb38b','#f42b76'
    else:
        edge,face,lit,inlay,pin='#146075','#148692','#45b69b','#a6e9be','#0ce4f5'
    # Projected contact plane and plinth.
    p.oval(0,163,173,28,INK)
    p.oval(0,156,166,27,GOLD)
    p.oval(0,151,166,27,LIGHT)
    p.oval(0,148,160,25,WOOD)
    p.oval(0,148,141,21,INK)
    for side in (-1,1):
        x=side*144
        p.box(x-14,-186,28,334,12,INK)
        p.box(x-9,-180,18,319,8,GOLD)
        p.box(x-6,-180,6,319,3,LIGHT)
        p.box(x-18,110,36,30,5,INK)
        p.box(x-15,115,30,15,3,LIGHT)
        p.dot(x,-171,21,INK)
        p.dot(x,-171,15,GOLD)
        star(p,x,-171,11,12,MILK)
    p.box(-144,-185,288,26,10,INK)
    p.box(-142,-180,284,15,6,GOLD)
    p.box(-129,-179,258,4,2,MILK)
    p.box(-73,-200,146,102,20,INK)
    p.box(-67,-195,134,100,15,WOOD)
    p.box(-57,-195,114,102,12,RAIL)
    p.box(-11,-208,22,68-g,6,GOLD)
    p.box(-6,-208,6,65-g,3,LIGHT)
    # The spindles carry the pad, not an event light.
    p.box(-22,-137-g,44,20,4,INK)
    p.box(-36,-150-g,72,30,7,GOLD)
    p.box(-36,-148-g,72,10,5,LIGHT)
    p.box(-33,-135-g,66,17,2,BONE)
    p.box(-35,-118,70,24,4,'#b9eb4c')
    p.box(-42,-104,84,14,4,INK)
    p.box(-36,-103,72,8,4,LIGHT)
    # Flared enamel. The finial, fluting and medallion move with the bell.
    def body(radius,top,base,colour):
        path=[(radius*cos(a*pi/72),top+radius+radius*sin(a*pi/72))
              for a in range(72,145)]
        path.extend([(radius+z*z*37,top+radius+z*(base-top-radius))
                     for z in [j/18 for j in range(1,19)]])
        p.poly(path+[(-x,y) for x,y in reversed(path[73:])],colour)
    p.dot(0,94,40,INK)
    p.dot(0,94,34,GOLD)
    p.dot(-4,92,26,LIGHT)
    p.dot(-14,104,6,MILK)
    body(103,-98,83,INK); body(96,-92,78,edge); body(90,-88,74,face)
    p.line([(-71,-18),(-67,-37),(-53,-53),(-37,-64)],lit,13)
    p.line([(-67,-31),(-60,-43),(-54,-48)],inlay,5)
    for i in (-1,1):
        p.line([(i*86,19),(i*93,46),(i*103,65)],edge,6)
        p.line([(i*80,39),(i*84,52),(i*92,66)],lit,4)
        for j in (-1,1):
            star(p,i*(49+j*15),47+j*2,7,9,inlay)
        p.oval(59*i,19,14,6,edge)
        if 0<=age<4:
            p.line([(49*i,0),(56*i,-5),(64*i,0)],INK,6)
        else:
            p.oval(56*i,-3,7,12,INK)
            p.dot(56*i-2,-7,2.6,MILK)
    jewel(p,0,0,pin if variant!=1 else '#32243f',16)
    for j in range(7):
        a=2*pi*j/7
        star(p,30*cos(a),30*sin(a),3,4,LIGHT)
    for i in range(-3,4):
        p.dot(13*i,-55+abs(i)*2,3.5,LIGHT)
    p.box(-145,68,290,34,15,INK)
    p.box(-139,74,278,22,10,GOLD)
    p.box(-135,74,270,9,4,LIGHT)
    p.box(-114,74,42,6,3,MILK)
    if 0<=age<20:
        for i in (-1,1):
            for j in range(3):
                a=age-j*1.6
                if 0<=a<16:
                    v=a/16
                    r=11*sin(pi*v)
                    star(p,i*(175+90*v),22-j*58-42*v,r,1.32*r,(LIGHT,MILK,inlay)[j])


def draw(f,b,*,offset=None,clearance=None,hide=None):
    im=theatre().copy()
    p=Paint(im)
    a=angle(f,b)
    for j in range(48):
        t=a+j*pi/24
        x,y=960+691*cos(t),688+245*sin(t)
        p.poly([(960+(691+dw)*cos(t+dt),688+(245+dw*.36)*sin(t+dt))
                for dt,dw in ((-.032,0),(0,-18),(.032,0),(0,18))],
               LIGHT if j%3==0 else '#ab6a76')
    for j in range(24):
        t=a+j*pi/12
        p.line([(960+156*cos(t),688+56*sin(t)),(960+432*cos(t),688+153*sin(t))],
               '#403659',7)
        p.oval(960+383*cos(t),688+133*sin(t),8,4,LIGHT)
    for i in (-1,1):
        p.oval(960,688+i*5,167,59,GOLD if i<0 else WOOD)
    p.oval(960,677,165,57,INK)
    for i in range(12):
        t=a+i*pi/6
        p.oval(960+125*cos(t),677+42*sin(t),12,5,LIGHT)
    p.oval(960,677,96,33,GOLD)
    p.oval(960,672,88,28,'#bc4650')
    star(p,960,671,76,21,LIGHT)
    for i in sorted((-1,1),key=lambda i:i*sin(a)):
        tone='coral' if i<0 else 'aqua'
        x,y=960+i*510*cos(a),537+i*222*sin(a)
        if offset and tone in offset:
            dx,dy=offset[tone]; x+=dx; y+=dy
        notes=b[tone]
        age=f-max([k for k in notes if k<=f] or [-500])
        g=(clearance or {}).get(tone,gap(f,notes))
        tower(Paint(im,(x,y)),tone,age,g,int(hide==tone))
    return p.finish()
