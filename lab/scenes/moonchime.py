"""A gilt lunar clock over a sleeping alpine village. All distances in screen pixels."""
from functools import lru_cache
from math import sin, cos, pi, tau
from random import Random

from PIL import Image

from lab.paint import Paint, SS

NIGHT = '#101532'
INK = '#161e47'
GOLD = '#e8ab55'
LIGHT = '#ffedaf'
BRONZE = '#88513c'
JADE = '#359ea4'


def spark(p, x, y, size, c, n=4, phase=0, depth=.26):
    p.poly([(x+sin(i*pi/n+phase)*size*(depth if i%2 else 1),
             y-cos(i*pi/n+phase)*size*(depth if i%2 else 1)) for i in range(n*2)],c)


def sky(p,rng):
    # A dusk gradient, a few long ribbons of cloud and a dusting of pinpricks.
    for start,stop,c,d in [(0,435,(11,20,61),(59,78,142)),
                           (435,835,(59,78,142),(249,163,134))]:
        for y in range(start,stop):
            t = (y-start)/(stop-start)
            p.line([(0,y),(1920,y)],tuple(round(a+(b-a)*t) for a,b in zip(c,d)),1)
    for i in range(420):
        x,y = rng.uniform(20,1900),rng.uniform(18,591)
        p.dot(x,y,rng.uniform(.5,2.2),rng.choice(['#7b91bb','#ffa978','#91cad4',LIGHT]))
        if i%21==0:
            spark(p,x,y,8,LIGHT)
    for x,y,r in [(200,477,162),(544,397,97),(1334,496,135),(1717,399,120),(964,575,240)]:
        for i in range(4):
            p.oval(x+i*53,y+i*21,r*(1-i*.18),4+i,'#7c79aa')


def mountains(p,rng):
    for level,c in enumerate(['#8176ab','#56538d','#333964','#222849']):
        y = 688+level*56
        for i in range(-1,9):
            x = i*252+rng.uniform(-30,30)
            peak = y-rng.uniform(82,204)-abs(x-960)*.07
            p.poly([(x-320,y+45),(x-118,peak+88),(x-78,peak+86),(x,peak),
                    (x+55,peak+36),(x+228,y+15),(x+370,y+90),(x-355,y+90)],c)
            p.poly([(x,peak),(x+55,peak+36),(x+228,y+15),(x+48,y-31),
                    (x+56,peak+93)],['#6b669c','#44447e','#2b3158','#191f40'][level])
            if level<2:
                p.poly([(x-42,peak+46),(x,peak),(x+55,peak+36),(x+17,peak+30),
                        (x+12,peak+41),(x-2,peak+21)],'#d8a2ab' if not level else '#9f84a9')
    p.box(0,858,1920,222,0,'#203869')
    for i in range(420):
        x = rng.uniform(75,1845)
        y = rng.uniform(861,1070)
        c = rng.choice(['#2f5283','#335987','#182c56','#476399'])
        if (abs(x-351)<95 or abs(x-1511)<100) and rng.random()<.66:
            c = rng.choice([GOLD,'#d5876a','#ae717a'])
        p.oval(x,y,rng.uniform(5,68),rng.uniform(.6,2.5),c)


def fir(p,x,y,h,c):
    p.box(x-h*.03,y-h*.77,h*.06,h*.77,0,c)
    for j in range(4):
        base = y-h*(.53-j*.155)
        w = h*(.112+j*.037)
        p.poly([(x-w,base),(x,base-h*.47),(x+w,base),(x,base-h*.035)],c)


def village(p,rng):
    for x in [320,1590]:
        p.oval(x,841,390,34,'#151c43')
        for i in range(30):
            fir(p,x+rng.randrange(-312,312),852,rng.randrange(43,163),'#182045')
        for i in range(9):
            a = x-195+i*48
            h = rng.randint(24,57)
            if i==4:
                h = 116
            y = 851-h
            p.box(a,y,40,h,0,'#855478')
            p.box(a+25,y,15,h,0,'#452f5b')
            p.poly([(a-6,y+4),(a+18,y-(75 if i==4 else 28)),(a+46,y+4)],INK)
            if i==4:
                p.line([(a+18,y-94),(a+18,y-65)],GOLD,2)
                p.dot(a+18,y-94,3,LIGHT)
                p.dot(a+18,y+19,9,LIGHT)
            for j in [6,17,31]:
                p.box(a+j,851-h*.5,5,11,1,rng.choice([GOLD,LIGHT,'#37254e']))
        p.oval(x,862,309,12,NIGHT)
        p.oval(x,865,254,2,'#bb8086')
    for s in [-1,1]:
        for i in range(19):
            x = rng.randrange(0,570)
            fir(p,960+s*(960-x),1105,630*(1-x/620)**2+rng.uniform(35,188),NIGHT)
    p.oval(960,1117,1530,78,NIGHT)


def filigree(p):
    for x in [154,364,614,1306,1556,1766]:
        y = {154:319,364:184,614:275}[min(x,1920-x)]
        p.line([(x,32),(x,y)],GOLD,2)
        for i,r in [(113,5),(65,9),(38,3)]:
            p.dot(x,y-i,r,GOLD)
            p.dot(x,y-i,r*.58,LIGHT)
        spark(p,x,y,37,GOLD,8,0,.37)
        spark(p,x,y,33,LIGHT)
        p.dot(x,y,7,JADE)
    for x,w,h in [(32,464,73),(496,464,115),(960,464,115),(1424,464,73)]:
        for k in range(2):
            path = [(x+w*j/100,32+(h+k*31)*sin(j*pi/100)) for j in range(101)]
            p.line(path,GOLD,2)
            if k:
                for j in range(0,101,5):
                    p.dot(*path[j],3,LIGHT)
    for gap in (24,32):
        p.line([(gap,gap),(1920-gap,gap),(1920-gap,1080-gap),
                (gap,1080-gap),(gap,gap)],GOLD,2)
    for x in [32,1888]:
        for y in [32,1048]:
            p.dot(x,y,19,NIGHT)
            spark(p,x,y,19,GOLD)


@lru_cache(maxsize=1)
def background():
    p = Paint(Image.new('RGB',(1920*SS,1080*SS),NIGHT))
    rng = Random(91412)
    sky(p,rng)
    mountains(p,rng)
    village(p,rng)
    filigree(p)
    return p.im


@lru_cache(maxsize=1)
def face():
    p = Paint(Image.new('RGBA',(440*SS,440*SS)),(220,220))
    for i in range(32):
        a = i*tau/32
        tip = 217 if not i%2 else 201
        p.poly([(178*sin(a-.07),178*cos(a-.07)),(tip*sin(a),tip*cos(a)),
                (178*sin(a+.07),178*cos(a+.07))],GOLD)
        p.dot(193*sin(a),193*cos(a),3,LIGHT)
    for r,c in [(188,BRONZE),(184,LIGHT),(180,GOLD),(174,'#1d3852'),(169,JADE),(165,NIGHT),
                (136,GOLD),(134,INK),(128,BRONZE),(126,'#222c5b')]:
        p.dot(0,0,r,c)
    for i in range(60):
        a = i*tau/60
        if i%5:
            p.line([(r*sin(a),r*cos(a)) for r in [151,161]],GOLD,3)
        else:
            spark(p,151*sin(a),151*cos(a),12,LIGHT)
    # An ivory crescent with a sleepy expression, cut from the same circle.
    p.dot(-8,3,104,'#f8b769')
    p.dot(-5,-2,102,LIGHT)
    p.dot(46,-25,92,'#222c5b')
    p.oval(-70,20,13,7,'#f2a66f')
    p.line([(-86+i,-8+6*sin(i*pi/29)) for i in range(30)],INK,4)
    for i in [0,6,12]:
        p.line([(-86+i,-8+6*sin(i*pi/29)),(-90+i,-2+6*sin(i*pi/29))],INK,3)
    p.line([(-50+i,37+4*sin(i*pi/17)) for i in range(18)],INK,3)
    for x,y,r in [(37,-21,32),(73,26,14),(11,37,9),(67,-65,9),(0,-63,5),(96,-18,6)]:
        spark(p,x,y,r,GOLD,8,0,.37)
        spark(p,x,y,.91*r,LIGHT)
    return p.im


def pendulum(p,a):
    def point(r,w=0):
        return 960+r*sin(a)+w*cos(a),222+r*cos(a)-w*sin(a)
    for w,c in [(20,NIGHT),(14,BRONZE),(9,GOLD),(3,LIGHT)]:
        p.line([point(160),point(674)],c,w)
    for r in [238,511]:
        p.poly([point(r-54),point(r,22),point(r+54),point(r,-22)],GOLD)
        p.poly([point(r-41),point(r,16),point(r+41),point(r,-16)],INK)
        spark(p,*point(r),19,LIGHT,4,-a)
    for r in [299,311,443,453]:
        p.dot(*point(r),6,GOLD)
        p.dot(*point(r),3,LIGHT)
    x,y = point(674)
    spark(p,x,y,124,NIGHT,12,-a,.62)
    spark(p,x,y,118,GOLD,12,-a,.62)
    spark(p,x,y,112,LIGHT,12,-a,.64)
    for radius,c in [(89,BRONZE),(85,LIGHT),(83,JADE),(75,INK),(68,GOLD),
                     (64,BRONZE),(59,NIGHT),(54,'#fa4959')]:
        p.dot(x,y,radius,c)
    for i in range(24):
        t = i*pi/12-a
        p.dot(x+79*sin(t),y+79*cos(t),3,LIGHT)
    for j in range(12):
        u,v = j*pi/6,(j+1)*pi/6
        p.poly([(x,y),(x+51*sin(u),y+51*cos(u)),(x+51*sin(v),y+51*cos(v))],
               ['#ec314e','#dc234a','#f44e56','#f34356'][j%4])
    p.poly([(x+32*sin(j*pi/3),y+32*cos(j*pi/3)) for j in range(6)],'#ff6365')
    spark(p,x-17,y-17,18,LIGHT)
    p.dot(x+16,y+15,4,'#ff9591')


def draw(frame,b):
    p = Paint(background().copy())
    t = tau*frame/b['frames']
    pendulum(p,.85*sin(2*t+(pi/2 if b['join']=='turn' else 0)))
    p.im.paste(face(),(740*SS,2*SS),face())
    # The small planet completes one lap while the ruby swings twice.
    x,y = 960+151*sin(t),222-151*cos(t)
    for r,c in [(16,NIGHT),(13,LIGHT),(10,JADE),(7,'#65dec8')]:
        p.dot(x,y,r,c)
    p.dot(x-3,y-4,3,LIGHT)
    return p.finish()
