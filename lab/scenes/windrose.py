"""Windrose: a paper kite rising and banking above terraced tea gardens."""
from functools import lru_cache
from math import cos, sin, tau, pi, radians

import numpy as np
from lab.paint import Paint, paper, arc

IVORY, SUN, PEACH = '#fff2cd', '#ffce72', '#f39464'
PINE, GREEN, MINT = '#17484a', '#30816b', '#91bf88'
INK, RED, DARK, GOLD = '#312741', '#ec5042', '#ad3040', '#ffbc52'
GEMS = ['#2959fc', '#fd55b7', '#79f332', '#a857f0']


def field(p, surface, colours, depth):
    xx = np.arange(-20,1942,5)
    def trace(d):
        return list(zip(xx, surface(xx)+d*(1+.1*np.sin(xx*.005))))
    p.poly(trace(0)+[(1940,1100),(-20,1100)],colours[0])
    for i in range(depth):
        a = (i+1.1)**1.32*11
        p.poly(trace(a)+trace(a+7+.6*i)[::-1],colours[1])
        p.line(trace(a+2),colours[2],3)


def tree(p,x,y,h):
    p.line([(x,y),(x-3,y-.68*h)],PINE,4)
    p.oval(x,y-h*.68,h*.15,h*.54,PINE)
    p.oval(x-h*.035,y-h*.79,h*.087,h*.39,GREEN)


@lru_cache(maxsize=1)
def valley():
    p=Paint(paper((248,153,112),(255,242,189),113).copy())
    for radius,colour in [(179,'#f9b17f'),(155,'#ffbd86'),(133,'#ffcb88'),(109,IVORY)]:
        p.dot(355,268,radius,colour)
    # Slender bands of high cloud and distant cranes.
    for x,y,w in [(130,190,265),(488,359,240),(1495,231,233),(1780,148,221),(88,386,142),
                  (1407,357,115),(1670,405,222)]:
        for j in range(3):
            p.oval(x-16*j,y+14*j,w/(j+1),3-j*.5,'#ffdb9d')
        p.box(x-w*.62,y-19,w*.91,19,10,'#ffdb9d')
        p.box(x-w*.25,y-34,w*.67,21,9,'#ffdb9d')
    for j,(x,y,s) in enumerate([(178,322,1.4),(119,355,.87),(235,302,.64),
                                (1643,263,1.36),(1696,236,.92),(1785,221,.68)]):
        p.poly([(x+u*s,y+v*s) for u,v in [(-24,-11),(-9,-10),(0,-3),(12,-14),
                  (26,-17),(10,-9),(0,3),(-13,-6)]],'#774957')
    rng=np.random.default_rng(942)
    xx=np.arange(-20,1942,10)
    for j,c in enumerate(['#eb9476','#cb7870','#a8686a','#7d6169','#586369']):
        y=(498+55*j+58*np.sin(.005*xx+j*2)+35*np.sin(.016*xx+j*3)
           +13*np.sin(xx*.031)+rng.normal(0,3.3,len(xx)))
        p.poly(list(zip(xx,y))+[(1940,1100),(-20,1100)],c)
        for h in (0,1):
            p.oval(250+1300*(j%2)-90*h,545+j*56+h*13,510-123*h,4-h*2,'#edaa82')
    field(p,lambda x: 746+69*np.sin(.0045*x-.6),('#7a9980','#a7bb82','#c6d28b'),9)
    for x,y,h in [(1450,797,63),(1484,814,92),(1809,798,72),(1830,805,50),
                  (213,818,116),(241,822,77),(340,833,92),(374,820,120)]:
        tree(p,x,y,h)
    for x,y,w in [(1689,813,110),(1581,827,133),(205,854,99)]:
        p.box(x,y-51,w,65,0,IVORY)
        p.box(x+w*.63,y-51,w*.37,65,0,'#de9e71')
        p.poly([(x-14,y-45),(x+19,y-81),(x+w*.83,y-81),(x+w+13,y-45)],PINE)
        p.poly([(x-14,y-45),(x+19,y-81),(x+w*.83,y-81),(x+w*.54,y-45)],DARK)
        for j in range(2):
            p.box(x+11+25*j,y-33,14,30 if j else 17,0,'#504853')
    field(p,lambda x: 854+57*np.sin(.005*x+2.1),('#4f8e70','#76af74','#c2ce79'),9)
    field(p,lambda x: 924+93*np.sin(.0034*x-.4),(PINE,GREEN,MINT),9)
    for x in [95,325,509,1549,1818]:
        for i in range(5):
            a=-pi*.5+(i-2)*.53
            length=92+14*cos(x+i)
            p.poly(arc(x+cos(a)*length/2,1089+sin(a)*length/2,length*.6,16,a),
                   '#11383c' if i%2 else '#17504e')
            p.line([(x,1088),(x+cos(a)*length,1089+sin(a)*length)],GREEN,2)
    return p.im


def tail(p,start,a):
    t=np.linspace(0,1,155)
    x=start[0]-530*t+50*t*np.sin(6*t-2*a)
    y=start[1]+130*t+53*t*np.cos(7*t-2*a)
    strip=list(zip(x,y))
    p.line(strip,INK,8)
    p.line(strip,IVORY,4)
    for i in (22,47,72,97,122,147):
        ang=.38*sin(i/14-2*a)
        for s in (-1,1):
            def knot(u,v):
                return (x[i]+u*sin(ang)+v*cos(ang),y[i]+u*cos(ang)-v*sin(ang))
            p.poly([knot(0,0),knot(s*34,-18),knot(s*27,0),knot(s*34,18)],
                   RED if i%2 else GOLD)
        p.dot(x[i],y[i],6,INK)


def compose(frame,b,yaw=None):
    a=tau*frame/300
    x=960+290*sin(a)
    y=436-42*sin(2*a)
    angle=radians(48*sin(a) if yaw is None else yaw)
    bank=radians(11*cos(a))
    p=Paint(valley().copy())

    def xy(u,v):
        d=1+u*sin(angle)/930
        return (x+(cos(bank)*u*cos(angle)-sin(bank)*v)/d,
                y+(sin(bank)*u*cos(angle)+cos(bank)*v)/d)

    def fill(points,c):
        p.poly([xy(*uv) for uv in points],c)

    def disc(u,v,r,c):
        fill(arc(u,v,r,r,0),c)

    def local(q,u,v):
        return (u,v) if q==0 else (-v,u) if q==1 else (-u,-v) if q==2 else (v,-u)

    def sector(q,pts,c):
        fill([local(q,u,v) for u,v in pts],c)

    tail(p,xy(0,365),a)
    for rad,c in [(375,INK),(365,GOLD),(352,INK),(342,RED)]:
        fill([(0,-rad),(rad,0),(0,rad),(-rad,0)],c)
    # Inlaid bamboo ribs, scallops and pairs of curling gold leaves.
    for q in range(4):
        sector(q,[(0,-342),(342,0),(0,0)],RED if q%2 else DARK)
        sector(q,[(0,-292),(292,0),(0,0)],INK)
        sector(q,[(0,-278),(278,0),(0,0)],GOLD)
        sector(q,[(0,-270),(270,0),(0,0)],DARK if q%2 else RED)
        for k in range(1,9):
            t=k/9
            u,v=local(q,317*t,-317*(1-t))
            disc(u,v,8 if k%2 else 5,IVORY)
        for s in (1,-1):
            def sym(u,v):
                return local(q,u,v) if s==1 else local(q,-v,-u)
            for j in range(3):
                pts=arc(40+26*j,-183+24*j,34-4*j,9,.64,26)
                fill([sym(*pt) for pt in pts],GOLD if j%2 else IVORY)
        sector(q,[(-7,-344),(7,-344),(3,0),(-3,0)],INK)
        sector(q,[(-3,-344),(3,-344),(2,0),(-2,0)],IVORY)
    for r,c in [(152,INK),(144,GOLD),(139,IVORY),(133,DARK)]:
        disc(0,0,r,c)
    # A flat open seal inside the rim leaves room for either print layout.
    offset=26 if b['flower']=='low' else 0
    for j in range(12):
        w=j*tau/12
        fill(arc(30*cos(w),offset+30*sin(w),22,10,w,30),GOLD if j%2 else IVORY)
    disc(0,offset,25,INK)
    # Small spherical enamel fasteners are depicted as circular screen caps.
    # Their centre positions follow the projected paper, not the image midpoint.
    for i,c in enumerate(GEMS):
        u,v=local(i,0,-310)
        for r,col in [(29,INK),(24,IVORY),(20,INK),(15,c)]:
            p.dot(*xy(u,v),r,col)
    for s in (-1,1):
        for r,c in [(19,INK),(15,IVORY),(11,'#ffe51e')]:
            p.dot(*xy(s*177,0),r,c)
    p.dot(*xy(0,offset),18,INK)
    p.dot(*xy(0,offset),13,'#09e4da')
    return p.finish()


def draw(frame,b):
    return compose(frame,b)
