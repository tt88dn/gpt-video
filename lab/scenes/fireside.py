"""A cup of cocoa changes hands under the lights of a winter market."""
from functools import lru_cache
from math import cos, sin, pi, tau, hypot, sqrt
import random

import numpy as np
from PIL import Image

from lab.paint import Paint, SS, ease

NIGHT, INK, SNOW = '#172d53', '#231d3c', '#fff2ce'
# Hair, skin, cheek, hat, hat shade, coat, sleeve, seam, mitten.
WOOL = (
    ('#36223b','#bc684c','#d45143','#fc8053','#b94939','#702741','#a63749','#4a233e','#f8d541'),
    ('#4b2736','#f2b179','#f58464','#2fb8aa','#227e84','#184763','#22677f','#172d52','#d99bfb')
)


def diamond(p,x,y,r,c):
    p.poly([(x+r*cos(i*pi/4)*k,y+r*sin(i*pi/4)*k)
            for i,k in enumerate([1,.29]*4)],c)


def stroke(p,x,y,w,h,a,z,col,d=4):
    p.line([(x+w*cos(a+(z-a)*i/30),y+h*sin(a+(z-a)*i/30)) for i in range(31)],col,d)


@lru_cache(maxsize=1)
def village():
    # Stock grain and buildings stay fixed. The middle of the sky remains dark
    # so the bright steam has a clean silhouette even at phone size.
    rng = random.Random(131)
    sky = np.zeros((1080*SS,1920*SS,3),np.uint8)
    for i,c in enumerate((23,45,83)):
        sky[:,:,i] = np.interp(np.arange(1080*SS)/SS,[0,250,680,940],[c-14,c,c,c+40])[:,None]
    p = Paint(Image.fromarray(sky))
    for _ in range(106):
        x,y = rng.randrange(1920),rng.randrange(680)
        if abs(x-960)>202 or y<142:
            diamond(p,x,y,rng.uniform(2,6),'#6e8eb1')
    for s in (-1,1):
        for x,y in [(130,668),(366,669),(654,731),(781,815),(892,833)]:
            x = x if s<0 else 1920-x
            p.box(x-86,y,172,366,0,'#29466a')
            p.poly([(x-97,y),(x+94,y),(x,y-78)],'#2e5276')
            p.line([(x-97,y),(x,y-78),(x+94,y)],'#7499b3',14)
            p.box(x-26,y-13,52,84,23,'#eca65f')
            p.line([(x,y-13),(x,y+81)],'#29466a',6)
            p.line([(x-26,y+28),(x+26,y+28)],'#29466a',6)
    for x in [50,180,695,867,1093,1284,1720,1880]:
        y = 862 if 800<x<1150 else 794
        for j in range(4):
            w = 29+j*13
            p.poly([(x,y+35*j),(x-w,y+35*j+72),(x+w,y+35*j+72)],'#162f50')
            p.line([(x-w,y+35*j+72),(x,y+35*j),(x+w,y+35*j+72)],'#547da3',6)
    p.oval(886,1140,1150,192,'#9ebfce')
    p.oval(1328,1180,780,201,'#dfe4d5')
    for x in range(40,1920,162):
        p.box(x-9,967,18,200,4,'#365075')
        p.oval(x,969,13,7,'#dae2db')
    p.box(0,985,1920,19,3,'#44678b')
    p.line([(0,984),(1920,984)],SNOW,5)
    def cable(x):
        return 101-174*((x-960)/940)**2
    p.line([(x,cable(x)) for x in range(0,1921,8)],'#506487',5)
    for i,x in enumerate(range(152,1830,101)):
        y = cable(x)
        p.line([(x,y),(x,y+20)],'#dda066',4)
        p.dot(x,y+25,14,'#654459')
        p.dot(x,y+25,9,('#ffc369','#fe9472','#ffe3a2')[i%3])
        p.dot(x-2,y+22,4,SNOW)
    return p.im


def travel(f,b):
    """Settle the tray at centre during the shared glance."""
    t,r = b['take'],b['let_go']
    a,c = ease(f,14,t),ease(f,r,286)
    i,o = ease(f,t,t+15),ease(f,r-15,r)
    x = 724+182*(a+c)+54*(i+o)
    y = 708-14*a+14*c-22*i+22*o-35*(sin(pi*a)+sin(pi*c))
    return x,y


def mitten(f,b,s,x,y):
    # s=1 on the giver's side. The free mitten reaches from below, follows
    # the tray through a double support, then folds back to the coat.
    d = f-b['let_go'] if s==1 else b['take']-f
    if d<=0:
        return x-s*70,y
    u = ease(d,0,79)
    lift = 126*(1-(1-min(1,d/72))**2)
    return (960-s*(16+316*u),694+lift+u*8*sin(f/16+s))


def arm(p,s,hx,hy,col):
    _,_,_,hat,shade,coat,wool,seam,glove = col
    sx,sy = 960-s*496,642
    wx,wy = hx-s*50,hy+42
    dx,dy = wx-sx,wy-sy
    dist = hypot(dx,dy)
    # Mirrored, fixed-length links. Keep the elbow on the lower IK branch.
    k = s*sqrt(237**2-dist**2/4)/dist
    ex,ey = sx+dx/2-k*dy,sy+dy/2+k*dx
    for colour,w,offset in ((seam,132,0),(coat,121,0),(wool,108,-6)):
        for x,y in [(sx,sy),(ex,ey)]:
            p.dot(x,y+offset,w/2,colour)
        p.line([(sx,sy+offset),(ex,ey+offset)],colour,w)
    for colour,w,offset in ((seam,108,0),(wool,97,-4)):
        p.line([(ex,ey+offset),(wx,wy+offset+9)],colour,w)
        p.dot(ex,ey+offset,w/2,colour)
    # Quilting is attached to each sleeve segment, not to the background.
    for ax,ay,bx,by in ((sx,sy,ex,ey),(ex,ey,wx,wy)):
        vx,vy = (bx-ax)/237,(by-ay)/237
        for j in (94,155):
            px,py = ax+vx*j,ay+vy*j
            p.line([(px-vy*45,py+vx*45),(px+vx*10,py+vy*10),
                    (px+vy*45,py-vx*45)],coat,5)
    for x,y,r in [(sx,sy,16),(ex,ey,21)]:
        p.dot(x,y,r+9,seam)
        p.dot(x,y,r+5,shade)
        p.dot(x,y,r,'#51ead5')
        diamond(p,x,y,r*.58,seam)
    # The upper palm is a continuous horizontal support surface. Keep the
    # cuff below it; no hand, mitten or finger is painted over the tray.
    p.box(wx-38,hy+19,76,68,19,seam)
    p.box(wx-33,hy+24,66,57,15,shade)
    for i in (-19,-6,7,20):
        p.line([(wx+i,hy+65),(wx+i,hy+78)],hat,4)
    p.box(hx-59,hy+1,118,63,21,seam)
    p.box(hx-55,hy,110,56,17,glove)
    for i in (17,30):
        p.line([(hx+30*s,hy+i),(hx+52*s,hy+i)],'#ae583f' if s==1 else '#884696',3)
    p.oval(hx-s*12,hy+44,29,17,seam)
    p.oval(hx-s*14,hy+41,28,16,glove)
    diamond(p,hx-s*25,hy+14,7,SNOW)


def person(im,f,s,b):
    hair,skin,cheek,hat,shade,coat,wool,seam,_ = WOOL[int(s==-1)]
    base = 328 if s==1 else 1592
    p = Paint(im,(base,0))
    # Wide overcoat, collar, knitted scarf and a loose tail.
    p.box(-266,490,532,817,240,seam)
    p.box(-255,501,510,821,230,coat)
    p.box(-212,538,424,793,210,wool)
    p.line([(s*70,613),(s*70,1080)],seam,14)
    for y in range(709,1060,103):
        p.dot(s*31,y,13,seam)
        p.dot(s*28,y-3,6,hat)
    for j in range(3):
        p.line([(-s*214,750+117*j),(-s*129,802+117*j),(-s*15,778+117*j)],coat,9)
    flick = 10*sin(f/22)
    p.poly([(-s*183,507),(-s*50,539),(-s*158+flick,860),(-s*278+flick,802)],shade)
    for j in range(8):
        x,y = -s*(167+14*j)+flick,850-6*j
        p.line([(x,y),(x-s*11,y+36)],hat,10)
    for j in (0,1):
        p.line([(-s*143+flick,789-32*j),(-s*257+flick,738-32*j)],hat,15)
    # The receiver warms up and nods after the cup has changed hands.
    warmth = ease(f,b['take']-12,b['let_go']+36)
    nod = (ease(f,212,235)-ease(f,235,265))*18 if s==-1 else 10*sin(f/23)
    lean = 30*ease(f,38,119)-27*ease(f,181,274)
    p = Paint(im,(base+s*lean,4*sin(f/16+s)+nod))
    p.oval(0,333,201,202,hair)
    if s==-1:
        for j in range(4):
            p.dot(144+j*15,385+j*57,66-j*5,hair)
        p.box(153,552,94,19,8,hat)
    p.oval(14*s,347,175,159,skin)
    p.dot(-149*s,357,43,skin)
    p.dot(-151*s,355,22,cheek)
    p.oval(-113*s,300,57,85,hair)
    p.poly([(80*s,232),(194*s,260),(188*s,322),(149*s,277)],hair)
    p.oval(59*s,385,39,20,cheek)
    for u,v in [(38,380),(54,376),(69,385)]:
        p.dot(u*s,v,3,'#ffd39a')
    p.oval(173*s,365,31,19,cheek)
    p.oval(182*s,359,13,6,'#ffe19d')
    # Hat and pompom; mirrored Fair Isle band.
    for u,v,w,h,col in [(-12*s,209,203,149,shade),(8*s,214,178,145,hat)]:
        p.poly([(u+w*cos(a),v-h*sin(a)) for a in np.linspace(0,pi,70)],col)
    for j in range(-3,4):
        p.line([(j*29-23*s,83+4*abs(j)),(j*48,196)],shade,6)
    p.dot(-113*s,80,49,shade)
    p.dot(-118*s,72,41,SNOW)
    p.dot(-140*s,52,18,SNOW)
    p.box(-220,169,441,105,45,hair)
    p.box(-216,166,433,98,39,shade)
    p.box(-203,172,405,78,31,hat)
    for j in range(-4,5):
        x = j*41
        p.poly([(x-18,211),(x,188),(x+18,211),(x,234)],shade)
        if j%2==0:
            diamond(p,x,211,14,SNOW)
        else:
            p.dot(x,211,5,SNOW)
    blink = min(abs(f-i) for i in ([91,196,280] if s==1 else [42,137,233]))
    happy = ease(f,92,128) if s==1 else ease(f,205,230)
    for x in (21,120):
        u,v = s*x,338
        closed = max(1-ease(blink,1,5),ease(happy,.49,.92))
        if closed>.85:
            stroke(p,u,v+9,16,15,pi,2*pi,INK,8)
        else:
            p.oval(u,v+closed*3,13,19-15*closed,INK)
            p.dot(u+5*s,v-6+6*closed,4-3*closed,SNOW)
        tilt = 7*(1-warmth) if s==-1 else -2
        p.line([(u-17*s,v-35-tilt),(u+11*s,v-39+tilt)],hair,7)
    smile = .52+.48*warmth if s==1 else -.32+1.32*warmth
    p.line([(s*(102+29*j/10),421+smile*(17-17*(j/10)**2)) for j in range(-10,11)],INK,7)
    if smile>.77:
        open_mouth = ease(smile,.77,1)
        p.oval(s*102,435-8*open_mouth,21*open_mouth,10*open_mouth,INK)
        p.oval(s*102,435-4*open_mouth,11*open_mouth,4*open_mouth,'#fe7e7a')
    p.oval(-s*10,519,231,79,seam)
    p.oval(-s*10,513,225,74,shade)
    p.oval(-s*10,502,221,64,hat)
    stroke(p,-s*10,471,202,74,.21,pi-.21,SNOW,8)
    for j in range(-4,5):
        p.line([(j*36,516-2*j*j),(j*37-6,530-2*j*j)],shade,6)


def cocoa(p,f,b):
    # Handle, curved highlights, a glazed snowflake and floating marshmallows.
    p.box(45,-207,117,122,49,'#ffc572')
    p.box(66,-184,73,78,26,NIGHT)
    p.oval(0,-39,129,18,'#71313b')
    p.oval(0,-48,145,16,'#ffe29a')
    p.box(-129,-54,258,43,12,'#85343c')
    p.box(-138,-24,276,24,6,'#ea3d27')
    p.box(-86,-73,172,38,14,'#9a372a')
    for w,h,c in [(119,191,'#a43927'),(111,182,'#e87b27'),(98,175,'#ffa936')]:
        p.box(-w,-231,2*w,h,70,c)
    p.box(-116,-226,232,77,12,'#fa9b33')
    p.oval(0,-217,124,32,'#ffe9ae')
    p.oval(0,-216,111,22,'#803139')
    p.oval(0,-213,104,15,'#a64935')
    for x in (-59,-34):
        p.line([(x,-209),(x-22,-277)],'#803139',14)
        p.line([(x+3,-211),(x-19,-277)],'#ffb365',5)
    for x,y in [(-11,-221),(24,-225),(58,-216)]:
        p.box(x-15,y-12,30,23,8,SNOW)
        p.box(x-15,y,30,10,5,'#ffc895')
    p.box(-93,-178,13,58,6,'#ffda79')
    for j in range(6):
        a = tau*j/6
        def pt(k,q=0):
            return (k*cos(a)-q*sin(a),-127+k*sin(a)+q*cos(a))
        p.line([pt(2),pt(49)],SNOW,7)
        p.line([pt(40,-13),pt(24),pt(40,13)],SNOW,5)
    p.dot(0,-127,9,SNOW)
    for x in (-66,66):
        diamond(p,x,-127,9,SNOW)
    for i in (0,1):
        pts = []
        for j in range(36):
            z = j/35
            dx = 17*sin(z*6-f/23+i*pi)+i*30
            pts.append((dx,-256-92*z-6*sin(f/24+i)))
        p.line(pts,'#a9bacc' if i else '#d9dfd3',5 if i else 8)
    warmth = ease(f,b['let_go'],b['let_go']+39)
    if warmth>0:
        r = 2.9*warmth
        p.poly([(19+r*16*sin(a)**3,
                 -359-60*warmth-6*sin(f/14)-r*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a)))
                for a in np.linspace(0,tau,61)],'#ff9173')


def draw(f,b):
    im = village().copy()
    p = Paint(im)
    # Falling flakes remain behind the actors.
    for j in range(94):
        x = (j*659+17*sin(j+f/35)+f*.42)%1972-26
        y = (j*239+f*(.55+j%5*.28))%1116-18
        size = (2+j%4)*ease(abs(x-960),202,240)
        if size>.25:
            p.dot(x,y,size,'#a3c0d4')
    x,y = travel(f,b)
    for s in (1,-1):
        person(im,f,s,b)
        arm(p,s,*mitten(f,b,s,x,y),WOOL[int(s==-1)])
    cocoa(Paint(im,(x,y)),f,b)
    return p.finish()
