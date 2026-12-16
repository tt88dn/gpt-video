"""Wayfinder: an illustrated chart of three small islands, seen through a brass loupe."""
from functools import lru_cache
from math import sin, cos, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lab.paint import Paint, arc

INK, SEA, FOAM = '#103948','#126573','#8fd9c2'
GOLD, PAPER, SUN = '#db8b3b','#fff2bf','#ffd062'
PINE, CORAL = '#227264','#e65f38'


def rose(p,x,y,r):
    for i in range(16):
        a=i*tau/16
        for s,c in [(-1,PAPER),(1,GOLD)]:
            p.poly([(x,y),(x+r*(1 if i%4==0 else .58 if i%2==0 else .39)*cos(a),
                           y+r*(1 if i%4==0 else .58 if i%2==0 else .39)*sin(a)),
                    (x+.19*r*cos(a+s*.34),y+.19*r*sin(a+s*.34))],c)


def island(p,x,y,w,h,seed):
    land=[]
    for j in range(144):
        a=j*tau/144
        r=1+.13*sin(3*a+seed)+.11*cos(5*a-seed)+.043*sin(13*a+seed)
        land.append((r*w*cos(a),r*h*sin(a)))
    for scale,dy,col in [(1.28,0,'#35968a'),(1.2,0,FOAM),(1.17,0,'#50b7a2'),
                         (1.04,8,INK),(1.04,0,PAPER),(1,0,'#ef9850'),
                         (.9,0,'#ffd275'),(.72,0,'#8bba62')]:
        p.poly([(x+u*scale,y+v*scale+dy) for u,v in land],col)


def tree(p,x,y,s):
    p.line([(x,y),(x,y-s)],INK,s*.1)
    for k,col in enumerate((PINE,INK)):
        p.poly([(x,y-.19*s),(x+(1-2*k)*s*.33,y-.19*s),(x,y-s)],col)
    p.poly([(x,y-.77*s),(x+.13*s,y-.63*s),(x,y-s)],PAPER)


def boat(p,x,y,s):
    p.oval(x,y+9*s,49*s,7*s,INK)
    p.line([(x,y),(x,y-66*s)],INK,4*s)
    p.poly([(x-5*s,y-61*s),(x-33*s,y-10*s),(x-5*s,y-10*s)],PAPER)
    p.poly([(x+6*s,y-49*s),(x+31*s,y-10*s),(x+6*s,y-10*s)],SUN)
    p.poly([(x,y-65*s),(x,y-78*s),(x+24*s,y-71*s)],CORAL)
    p.poly([(x-45*s,y-6*s),(x-30*s,y+8*s),(x+27*s,y+8*s),(x+43*s,y-6*s)],CORAL)
    p.line([(x-45*s,y-6*s),(x+43*s,y-6*s)],PAPER,3*s)


def beacon(p,x,y,s):
    p.oval(x,y,19*s,5*s,INK)
    for i,col in enumerate([PAPER,CORAL,PAPER,CORAL]):
        p.poly([(x+d*(15-j)*s,y-13*j*s) for d,j in
                [(-1,i),(1,i),(1,i+1),(-1,i+1)]],col)
    p.box(x-13*s,y-69*s,26*s,19*s,s,INK)
    p.box(x-7*s,y-65*s,14*s,11*s,s,SUN)
    p.poly([(x-18*s,y-69*s),(x,y-85*s),(x+18*s,y-69*s)],CORAL)
    p.dot(x,y-82*s,2*s,INK)


@lru_cache(maxsize=1)
def chart():
    import cv2 as cv
    p=Paint(Image.new('RGB',(4704,2592),SEA),(1176,648))
    rng=np.random.default_rng(6405)
    for x in range(-1100,1176,100):
        p.line([(x,-648),(x,648)],'#227581',1.25)
    for y in range(-600,648,100):
        p.line([(-1176,y),(1176,y)],'#227581',1.25)
    for i in range(660):
        x,y=rng.integers([-1176,-648],[1176,648]).tolist()
        if i%5:
            p.line([(x+j,y+2.2*cos(j/2.9)) for j in range(29)],'#309090',1.5)
        else:
            p.oval(x,y,3,1.6,FOAM)
    for theta in range(16):
        a=theta*tau/16
        p.line([(-811,-141),(-811+2300*cos(a),-141+2300*sin(a))],'#388b88',1.5)
    # The wind rose and a chain of foothills frame a clear passage to the bay.
    for r,c in [(143,INK),(137,GOLD),(132,INK),(112,PAPER),(108,SEA),(84,INK)]:
        p.dot(-811,-141,r,c)
    for k in range(72):
        a=k*tau/72
        p.dot(-811+122*cos(a),-141+122*sin(a),4 if k%3==0 else 1.7,PAPER)
    rose(p,-811,-141,157)
    p.dot(-811,-141,20,INK)
    p.dot(-811,-141,13,CORAL)
    for i,(x,y,w,h) in enumerate([(-1040,510,215,267),(-718,467,207,100),
             (848,-345,338,158),(1145,-54,154,218),(847,502,149,125),
             (-529,-541,280,112),(237,-582,250,115),(-280,480,97,68)]):
        island(p,x,y,w,h,i+7)
        for j in range(8):
            a=j*tau/8
            tree(p,x+.5*w*cos(a),y+.49*h*sin(a),30+30*(j%3))
        beacon(p,x,y+8,.85 if h<125 else 1.5)
    # Four blue compass jewels are part of the print, not the optical assembly.
    for x in (-540,540):
        for y in (-296,296):
            rose(p,x,y,53)
            p.dot(x,y,23,INK)
            p.dot(x,y,18,PAPER)
            p.dot(x,y,15,'#3343cd')
    for x,y,s in [(-702,169,1.1),(-370,-356,.8),(803,114,1.6),
                  (442,417,.75),(10,-357,.82),(-870,-430,.6)]:
        boat(p,x,y,s)
    # A folded route through the islands.
    route=[(-1176,146),(-907,131),(-805,211),(-670,263),(-438,183),
           (-378,90),(-225,88),(-138,-8),(-56,-27),(45,-40),(13,54),
           (161,68),(232,-89),(438,-129),(491,-42),(660,-78),
           (788,-168),(914,-182),(1175,-395)]
    for (x,y),(u,v) in zip(route,route[1:]):
        if (x,y) in [(-56,-27),(45,-40)]:
            continue
        n=round(np.hypot(u-x,v-y)/14)
        for k in range(n):
            p.dot(x+(u-x)*k/n,y+(v-y)*k/n,3.1,PAPER)
    for x,y,w,h,j in [(-89,-42,64,42,7),(72,-69,52,41,1),(25,78,52,33,5)]:
        island(p,x,y,w,h,j)
    beacon(p,-93,-36,.63)
    for x,y,s in [(58,-65,25),(70,-74,34),(85,-62,31),(95,-71,20),
                  (-114,-31,19),(47,88,21),(35,84,29)]:
        tree(p,x,y,s)
    boat(p,-59,48,.53)
    for x,y in [(-56,-27),(45,-40)]:
        u,v=(45,-40) if x<0 else (13,54)
        for k in range(2,7):
            p.dot(x+(u-x)*k/8,y+(v-y)*k/8,3.4,INK)
            p.dot(x+(u-x)*k/8,y+(v-y)*k/8,2.1,PAPER)
    for x,y,c in [(-56,-27,'#f22a86'),(45,-40,'#ac50f2'),(13,54,'#b3f124')]:
        p.dot(x,y,16,INK)
        p.dot(x,y,13.5,PAPER)
        p.dot(x,y,11,c)
        if x<0:
            p.poly([(x+6*cos(a*tau/8)*(1 if not a%2 else .4),
                     y+6*sin(a*tau/8)*(1 if not a%2 else .4)) for a in range(8)],PAPER)
        elif y<0:
            p.poly([(x,y-6),(x-5,y),(x,y+6),(x+5,y)],PAPER)
        else:
            for sign in (-1,1):
                p.line([(x-4,y-4*sign),(x+4,y+4*sign)],PAPER,2)
    arr=np.asarray(p.im)
    return cv.GaussianBlur(arr,(5,5),.96),cv.GaussianBlur(arr,(5,5),.58)


@lru_cache(maxsize=1)
def mount():
    # A polished cherry handle, ridged collars and a continuous turquoise bezel.
    p=Paint(Image.new('RGBA',(1780,2060)),(390,390))
    def at(r,d=0):
        return .48*r-.877268*d,.877268*r+.48*d

    for w,col,start,end in [(108,INK,327,793),(94,'#712e2b',326,791),(77,'#af492f',340,790),
                            (54,'#cd6337',350,783),(22,'#e48c54',364,790)]:
        p.line([at(start),at(end)],col,w)
    for r,w,c in [(372,120,INK),(382,115,GOLD),(402,115,SUN),(417,119,INK),
                  (424,126,GOLD),(435,124,SUN),(443,127,INK),(459,106,GOLD)]:
        p.line([at(r,-w/2),at(r,w/2)],c,14)
    for r,c in [(362,INK),(354,'#ae5530'),(350,GOLD),(344,PAPER),
                (341,INK),(337,'#30e3f4'),(327,INK),(321,(0,0,0,0))]:
        p.dot(0,0,r,c)
    for k in range(144):
        a=k*tau/144
        p.dot(348*cos(a),348*sin(a),3.4 if not k%6 else 1.7,INK)
    for a,b,r,w,c in [(3.28,4.04,303,6,PAPER),(4.08,4.22,303,6,PAPER),
                      (.8,1.11,310,3,FOAM),(3.5,3.86,289,3,FOAM)]:
        p.line([(r*cos(t),r*sin(t)) for t in np.linspace(a,b,101)],c,w)
    bezel=p.im.resize((890,1030),Image.Resampling.LANCZOS)
    shadow=Paint(Image.new('L',(1780,2060)),(402,410))
    shadow.line([at(320),at(800)],158,122)
    shadow.dot(0,0,367,158)
    shade=shadow.im.resize(bezel.size).filter(ImageFilter.GaussianBlur(12))
    return np.asarray(bezel),np.asarray(shade)


def draw(frame,b):
    import cv2 as cv
    t=tau*frame/300
    mx,my=960+145*sin(t),540+48*cos(2*t)
    u,v=58*sin(2*t),-37*sin(3*t)
    cx,cy=mx+u,my+v
    x,y=round(cx)-390,round(cy)-390
    outside,detail=chart()
    a=np.array([[.5,0,mx-1176],[0,.5,my-648]])
    canvas=Image.fromarray(cv.warpAffine(outside,a,(1920,1080)))
    bezel,shade=mount()
    move=np.array([[1.,0,cx-x-390+.25],[0,1.,cy-y-390+.25]])
    tile=Image.fromarray(cv.warpAffine(bezel,move,(890,1030)))
    canvas.paste('#062738',(x,y,x+890,y+1030),Image.fromarray(cv.warpAffine(shade,move,(890,1030))))
    m=b['power']
    optical=np.array([[m/2,0,cx-x-(1176+u)*m],[0,m/2,cy-y-(648+v)*m]])
    glass=Image.fromarray(cv.warpAffine(detail,optical,(720,720)))
    mask=Image.new('L',(720,720))
    ImageDraw.Draw(mask).ellipse((66,66,714,714),255)
    canvas.paste(glass,(x,y),mask)
    canvas.paste(tile,(x,y),tile)
    return canvas
