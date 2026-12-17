"""Lanternwheel. A lacquer pond, two brocade lanterns and a sliding brass arm."""
from functools import lru_cache
from math import cos, sin, pi, tau, radians
from random import Random

import numpy as np
from PIL import Image

from lab.paint import Paint, arc, paper

DARK='#062034'
BRASS='#b47444'
GILT='#ffce7e'


def rosette(p,x,y,n,r,w,base,edge,offset=0):
    for i in range(n):
        a=tau*i/n+offset
        xx,yy=x+r*.55*cos(a),y+r*.55*sin(a)
        p.poly(arc(xx,yy,r*.45,w,a,32),edge)
        p.poly(arc(xx,yy,r*.40,w*.73,a,32),base)


def disks(p,x,y,layers):
    for radius,colour in layers:
        p.dot(x,y,radius,colour)


def fish(p,x,y,q):
    """An S curve with two fans and patches of orange glaze."""
    def at(t,u=0):
        a=.48*pi*t
        return x+q*(85*sin(a)+u*cos(a*.53)),y+q*(170*t-u*sin(a*.43))

    def fan(t,side,dy,flair):
        xx,yy=at(t,side*(5 if t>0 else 24))
        for i in range(47):
            u=i/46
            dx=(side*((39 if t>0 else 68)+u*flair))*q
            end=(xx+dx,yy+q*(dy-85*u*u))
            p.line([(xx+v*(end[0]-xx)-q*side*9*sin(pi*v),
                     yy+v*(end[1]-yy)+q*8*sin(2*pi*v)) for v in (k/12 for k in range(13))],
                   '#dd754a' if i%5 else '#febc74',5 if i%5 else 3)
    for side in (-1,1):
        fan(.89,side,113,53)
        fan(-.54,side,96,33)
    for i in range(99,-83,-1):
        t=i/100
        r=61*(1-.47*t-.39*t*t)
        disks(p,*at(t),[(r,'#ce6742'),(r-3,'#f49751'),(.83*r,'#ffc184')])
    for i in range(8):
        t=-.65+i*.19
        p.poly(arc(*at(t,(-1)**i*(17-i*1.45)),34-i*2.55,42-i*3,-.44,
                   34),'#ffcc8f' if i%3 else '#ca453a')
    for i in range(7):
        t=-.45+i*.17
        for j in (-1,0,1):
            xx,yy=at(t,18*j)
            p.line([(xx-6,yy),(xx,yy+4*q),(xx+7,yy)],'#e68b56',2)
    disks(p,*at(-.86),[(47,'#ffd59c'),(37,'#e46141'),(28,'#dd5638')])
    for side in (-1,1):
        disks(p,*at(-.93,side*46),[(10,'#ffdd92'),(7,DARK),(2,GILT)])
        p.line([at(-1.14,side*12),at(-1.24,side*42),at(-1.17,side*79)],GILT,3)


@lru_cache(maxsize=1)
def pond():
    p=Paint(paper((4,24,45),(15,62,69),3649).copy())
    rnd=Random(871)
    for _ in range(140):
        x,y=rnd.randrange(1920),rnd.randrange(1080)
        r=rnd.randint(22,142)
        for i in range(3):
            p.line(arc(x,y,r+i*10,(r+i*10)*.52,.05,96),'#144456',1.4)
    for i in range(420):
        x,y=rnd.randrange(1920),rnd.randrange(1080)
        p.dot(x,y,rnd.choice([1.5,2,2.5,4]),rnd.choice(['#287778','#1a5e6d','#ad945e']))
    for x,y,r in [(31,55,153),(148,175,80),(340,198,127),(487,36,171),(412,775,88),
                  (262,914,117),(92,1046,164),(522,1104,184)]:
        for xx,yy in [(x,y),(1920-x,1080-y)]:
            disks(p,xx,yy,[(r,'#2f8982'),(r-4,'#0d6064'),(r*.93,'#105258')])
            for j in range(13):
                a=tau*j/13
                p.line([(xx,yy),(xx+.88*r*cos(a),yy+.88*r*sin(a))],'#236c6b',2)
            p.poly([(xx,yy),(xx-r,yy+r*.2),(xx-r,yy+r*.58)],'#0c3046')
            p.dot(xx,yy,7,'#4f9580')
    for x,y in [(102,105),(361,895),(1561,186),(1815,983)]:
        rosette(p,x,y,9,77,21,'#ae4657','#ef9767')
        rosette(p,x,y,8,52,15,'#f98e65','#ffd295',.4)
        disks(p,x,y,[(21,'#bf543f'),(16,'#f4914c'),(10,GILT)])
    fish(p,227,529,1)
    fish(p,1693,551,-1)
    disks(p,960,540,[(531,'#03192e'),(517,BRASS),(513,DARK),(506,'#1d515b'),(499,DARK),
                      (485,BRASS),(482,'#45353b'),(479,GILT),(477,'#092840'),
                      (424,'#123d4d'),(421,'#0b2a40'),(395,'#052038')])
    for i in range(120):
        a=tau*i/120
        u,v=cos(a),sin(a)
        p.line([(960+477*u,540+477*v),(960+(454 if i%5==0 else 466)*u,
                540+(454 if i%5==0 else 466)*v)],GILT if i%5==0 else BRASS,3)
        if i%5==0:
            x,y=960+494*u,540+494*v
            p.poly(arc(x,y,5,13,a,20),GILT)
            p.dot(960+444*u,540+444*v,4,'#cd8752')
    rosette(p,960,540,24,385,25,'#0d3647','#19505b')
    rosette(p,960,540,12,288,31,'#104654','#246069',pi/24)
    for r,col,width in [(316,'#715341',2),(295,'#246471',1.8),(210,'#246471',2),
                        (184,'#8b674c',2),(106,'#164c56',4)]:
        p.line(arc(960,540,r,r,0,420),col,width)
    for i in range(24):
        a=tau*i/24
        for r,s in [(184,3),(316,3),(402,5)]:
            p.dot(960+r*cos(a),540+r*sin(a),s,'#cf965b')
    # Two non-antipodal pearls of different sizes key the view of the bezel.
    for x,y,r in ((566,225,12),(1292,159,8)):
        disks(p,x,y,[(r+9,DARK),(r+6,GILT),(r+4,'#6a3e32'),(r,'#fff7f0')])
    return p.finish()


@lru_cache(maxsize=1)
def arm():
    p=Paint(Image.new('RGBA',(1920,400)),(480,100))
    for side in (1,-1):
        for r,col in [(27,DARK),(23,'#8c513e'),(20,GILT),(17,'#865143'),(13,'#203547')]:
            p.line([(0,0),(side*432,0)],col,2*r)
        for y in (-7,7):
            p.line([(0,y),(side*432,y)],'#ffbd69',3.5)
        x=side*432
        if side==1:
            p.poly([(395,6),(449,9),(432,54),(413,54)],BRASS)
            disks(p,421,42,[(18,BRASS),(16,'#4e3641'),(10,'#ffb508')])
        disks(p,x,0,[(33,DARK),(30,GILT),(27,'#83533f'),(23,DARK),
                     (16,'#cc69f8' if side==1 else '#b2fc40')])
    disks(p,0,0,[(93,DARK),(88,GILT),(85,'#814439'),(82,'#2a2840')])
    rosette(p,0,0,12,78,13,'#833649','#f89366',.13)
    disks(p,0,0,[(45,GILT),(42,'#944945'),(37,'#ea8b58'),(33,DARK),(20,'#fff7f0')])
    return p.im


@lru_cache(maxsize=2)
def lantern(side):
    p=Paint(Image.new('RGBA',(360,360)),(90,90))
    dark,body,rib,core=(('#a62b43','#f77153','#ffb16f','#ff3060') if side==1 else
                        ('#067e8f','#33c1b1','#94e3bf','#26f7fa'))
    disks(p,0,0,[(78,DARK),(75,GILT),(71,dark),(68,body)])
    for k in range(16):
        a=tau*k/16
        p.poly(arc(48*cos(a),48*sin(a),21,8,a),rib)
        p.poly(arc(47*cos(a),47*sin(a),17,5,a),body)
        p.dot(55*cos(a),55*sin(a),3,'#ffdf9f' if side==1 else '#abeabd')
        p.line([(31*cos(a),31*sin(a)),(65*cos(a),65*sin(a))],rib,2)
    disks(p,0,0,[(37,dark),(32,GILT),(29,'#37263a'),(19,core)])
    return p.im


@lru_cache(maxsize=4)
def timeline(drive,turns,hub):
    distance=[316-132*(.5-.5*cos(pi*max(0,min(1,(min(f,239-f)-24)/70))))
              for f in range(240)]
    steps=[1/(hub+a*a+b*b) if drive=='free' else 1.
           for a,b in zip(distance,distance[1:])]
    angles=np.r_[0.,np.cumsum(steps)]
    return distance,radians(-30)+angles*(tau*turns/angles[-1])


def draw(frame,b,*,rotate_deg=0,red_shift=0,blue_shift=0):
    """Paint in arm coordinates, then filter and turn the complete mechanism once."""
    import cv2 as cv
    distance,angles=timeline(b['drive'],b['turns_clockwise'],b['hub_inertia_per_mass_px2'])
    plate=arm().copy()
    for side,shift in [(1,red_shift),(-1,blue_shift)]:
        x=round(2*(480+side*(distance[frame]+shift)-90))
        plate.alpha_composite(lantern(side),(x,20))
    # Inverse map to the 2x painting; rotate about the same subpixel hub at every seek.
    a=angles[frame]+radians(rotate_deg)
    c,s=2*cos(a),2*sin(a)
    m=np.array([[c,s,960-479.5*(c+s)],[-s,c,200-479.5*(c-s)]])
    tex=cv.GaussianBlur(np.asarray(plate),(5,5),.94)
    rgba=cv.warpAffine(tex,m,(960,960),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP)
    image=pond().copy()
    rotor=Image.fromarray(rgba)
    image.paste(rotor,(480,60),rotor)
    return image
