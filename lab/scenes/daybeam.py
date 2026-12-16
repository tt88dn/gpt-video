"""Daybeam: the night shift at a tiny windowsill nursery."""
from functools import lru_cache
from math import cos, sin, tau, pi, sqrt

import numpy as np
from PIL import Image

from lab.paint import Paint, arc, ease

NIGHT, INK, LAKE = '#142341', '#0c1531', '#205172'
CREAM, LEMON, GOLD, BRASS = '#fff5c8', '#ffe792', '#ffc25e', '#ae573a'
PEACH, ROSE, PLUM = '#ff9b86', '#ec5158', '#913751'
TEAL, JADE, AQUA = '#14505b', '#258e86', '#75d5c5'
SKY, BERRY, LIME = '#4d79fb', '#fe3caf', '#bcf529'


def star(p, x, y, radius, c):
    p.poly([(x+sin(i*pi/4)*r, y-cos(i*pi/4)*r*1.3)
            for i in range(8) for r in [radius if i%2==0 else radius*.31]], c)


def leaf(p, x, y, length, width, angle, c):
    def at(u, v):
        return x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle)
    end = at(length, 0)
    p.poly([at(length*i/34, width*side*sin(pi*i/34)**.78)
            for side in (-1, 1) for i in (range(35) if side==1 else range(34,-1,-1))], c)
    p.line([(x,y),end], TEAL, 3)
    for i in (.33,.50,.67):
        p.line([at(length*i,0),at(length*(i+.14),-width*.56)], TEAL, 2.5)


@lru_cache(maxsize=1)
def room():
    p = Paint(Image.new('RGB',(3840,2160),NIGHT))
    # The blank expanse at the heart of the window is the arm's stage.
    for k in range(11):
        y = 904 - 45*k
        p.line([(52,y),(160,y-58),(263,y)], '#1b3451', 7)
    for u in [0, 1896]:
        p.box(u,0,24,930,0,LAKE)
    p.box(60,0,5,930,0,LAKE)
    p.box(1855,0,5,930,0,LAKE)
    rng = np.random.default_rng(31)
    for x,y,z in rng.uniform([83,27,.4],[1840,882,3.7],(260,3)):
        if 425<x<1365 and 228<y<735:
            continue
        if z>3.4:
            star(p,x,y,2*z,'#548199')
        else:
            p.dot(x,y,z,'#548199')
    for x,y,r in [(154,294,17),(345,108,13),(973,98,16),(1194,227,12),
                  (1503,211,19),(1792,380,12),(1130,764,16)]:
        star(p,x,y,r,LEMON)
    for x,y in [(144,188),(265,274),(1770,230),(1623,114)]:
        p.line([(x,0),(x,y-24)],'#6a5562',3)
        p.dot(x,y-35,6,GOLD)
        star(p,x,y,22,GOLD)
        star(p,x,y,12,CREAM)
    p.dot(1324,117,73,GOLD)
    p.dot(1329,109,70,LEMON)
    p.dot(1354,85,66,NIGHT)
    star(p,1359,103,20,CREAM)
    # Layered ceramic tiles and three well-read books.
    p.box(0,925,1920,155,0,'#803c4a')
    p.box(0,925,1920,76,0,'#ad5551')
    p.box(0,925,1920,5,0,GOLD)
    p.box(0,1003,1920,7,0,INK)
    for j in range(25):
        x=80*j
        p.poly([(x,1048),(x+40,1018),(x+80,1048),(x+40,1078)],'#b65b4b')
        p.dot(x+40,1048,10,GOLD)
    for j,(x,y,w,c) in enumerate([(12,877,169,68),(3,834,190,45),(25,780,162,57)]):
        p.box(x,y,w,c,10,[TEAL,PLUM,LAKE][j])
        p.box(x+8,y+7,w-24,c-14,5,'#e4a77d')
        for h in range(y+14,y+c-8,7):
            p.line([(x+9,h),(x+w-20,h)],'#cd8267',2)
    # A porcelain watering can on the far left.
    p.oval(37,688,45,57,GOLD)
    p.oval(35,688,34,43,NIGHT)
    p.poly([(143,684),(186,689),(233,626),(250,632),(198,742),(145,752)],GOLD)
    p.box(210,606,52,28,12,LEMON)
    p.box(48,631,125,147,28,ROSE)
    p.oval(111,633,64,16,PEACH)
    p.oval(111,633,55,10,PLUM)
    p.oval(110,702,35,34,PLUM)
    star(p,110,701,21,GOLD)
    return p.im


def pedestal(p,x):
    p.oval(x-58,963,202,17,PLUM)
    p.box(x-99,474,76,428,30,INK)
    p.box(x-92,481,62,426,27,JADE)
    p.box(x-82,493,13,397,6,AQUA)
    for y in (578,818):
        p.box(x-111,y,100,41,13,INK)
        p.box(x-104,y+7,86,27,9,GOLD)
        p.box(x-94,y+8,21,24,7,LEMON)
    p.box(x-184,896,289,63,20,INK)
    p.box(x-178,902,277,43,16,JADE)
    p.box(x-153,869,217,55,21,INK)
    p.box(x-148,875,207,40,19,AQUA)
    p.box(x-110,849,100,34,9,GOLD)
    for i in range(5):
        p.dot(x-90+15*i,896,4,TEAL)
    p.box(x-88,454,107,56,21,INK)
    p.box(x-83,460,113,44,16,GOLD)


def lamp(p,x):
    q=x+164
    for a,b,c in [(112,208,'#574250'),(94,158,'#a45d4b'),(62,98,'#cb7545')]:
        p.poly([(q-a,552),(q+a,552),(q+b,925),(q-b,925)],c)
        p.oval(q,925,b,27,c)
    p.dot(q,545,68,GOLD)
    p.dot(q,545,53,CREAM)
    p.box(x,448,175,64,25,INK)
    p.box(x,455,173,50,24,LEMON)
    p.box(q-35,358,70,75,29,INK)
    p.box(q-27,367,54,70,20,GOLD)
    p.dot(q-5,387,8,CREAM)
    for i,c in [(0,INK),(8,PLUM),(16,ROSE)]:
        p.poly([(q-123+i,537),(q-71+i,411+i/2),(q+71-i,411+i/2),
                (q+123-i,537)],c)
    p.poly([(q-89,530),(q-49,424),(q-21,424),(q-41,530)],PEACH)
    star(p,q+34,478,27,LEMON)
    star(p,q+68,490,10,LEMON)
    p.box(q-136,523,272,49,22,INK)
    p.box(q-129,529,258,33,16,GOLD)
    p.box(q-122,531,240,15,9,LEMON)


def sunflower(p,x,y,phase,opening):
    u=1582
    stem=[(u+sin(t*pi)*27+(x-u)*t,884+(y-884)*t) for t in np.linspace(0,1,30)]
    p.line(stem,TEAL,23)
    p.line(stem,JADE,13)
    leaf(p,u+18,855,161,34,-2.88+.31*opening,JADE)
    leaf(p,u+14,850,161,38,-.19-.41*opening,AQUA)
    p.oval(u,963,141,18,PLUM)
    p.poly([(u-101,857),(u+101,857),(u+80,957),(u-80,957)],INK)
    p.poly([(u-94,861),(u+94,861),(u+72,950),(u-72,950)],JADE)
    p.box(u-115,842,230,47,14,INK)
    p.box(u-108,848,216,32,10,AQUA)
    p.box(u-89,854,66,8,4,CREAM)
    for i in range(-2,3):
        star(p,u+29*i,916,11 if i==0 else 7,LEMON)
    # The petals unfurl in alternating layers. Eyelids follow the warm light.
    for j in range(2):
        for i in range(10):
            a=(i+j*.5)*tau/10 + .10*sin(phase)
            radius=35+opening*(24-10*j)
            length=24+opening*(17-6*j)
            px,py=x+radius*cos(a),y+radius*sin(a)
            p.poly(arc(px,py,length,16+15*opening,a),ROSE if j==0 else PEACH)
            p.line([(px,py),(x,y)],PLUM if not j else ROSE,3)
    p.dot(x,y,54,PLUM)
    p.dot(x,y,48,GOLD)
    p.dot(x,y-4,44,LEMON)
    for i in (-1,1):
        p.oval(x+i*30,y+9,8,5,PEACH)
        p.oval(x+i*18,y-5,5,2+8*opening,INK)
        if opening>.47:
            p.dot(x+i*18+1,y-9,2,CREAM)
    p.line([(x+12*sin(t),y+10+10*cos(t)) for t in np.linspace(-1.23,1.23,21)],INK,4)
    if opening>.12:
        for j in range(3):
            star(p,x+(-1 if j%2 else 1)*(124+j*8),y-21-31*j-10*sin(phase+j),
                 (opening-.12)*(10+3*sin(phase+j)),LEMON)


def arm(p,a,b,colour):
    for width,c in [(65,INK),(52,BRASS),(45,GOLD),(31,INK),(16,colour)]:
        p.line([a,b],c,width)


def joint(p,x,y,colour):
    for r,c in [(65,INK),(58,BRASS),(53,GOLD),(42,INK),(32,LAKE),(22,colour)]:
        p.d.ellipse([p.xy(x-r,y-r),p.xy(x+r,y+r-.5)], c)
    for i in range(8):
        p.dot(x+47*cos(i*pi/4),y+47*sin(i*pi/4),3,LEMON)


def compose(frame,b,span):
    angle = tau*frame/300
    x = 435+52*sin(angle)
    y = 480
    lift = sqrt(480**2-(span/2)**2)
    base = x,y
    elbow = x+span/2,y+(-lift if b['elbow']=='above' else lift)
    shade = x+span,y
    p = Paint(room().copy())
    pedestal(p,x)
    lamp(p,x+span)
    opening = ease(frame,54,123)*(1-ease(frame,173,244))
    sunflower(p,1579+18*sin(angle+.5)-25*opening,762-32*opening+5*sin(2*angle),angle,opening)
    arm(p,base,elbow,'#0ce8b5')
    arm(p,elbow,shade,'#fe711c')
    for centre,c in [(base,SKY),(elbow,BERRY),(shade,LIME)]:
        joint(p,*centre,c)
    return p.finish()


def draw(frame,b):
    travel = .5-.5*cos(tau*frame/300)
    return compose(frame,b,642+276*travel)
