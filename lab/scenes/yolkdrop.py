"""Yolkdrop: a pair of candy-coloured scientific instruments and one jelly chick."""
from functools import lru_cache
from math import cos, sin, pi, tau, sqrt
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

NAVY = '#0b142f'
BRASS = '#f3a453'
MILK = '#ffe6b9'
PINS = '#f027d4'
MINT = '#64ffcb'


def oval(d,x,y,w,h,c):
    d.ellipse((x-w,y-h,x+w,y+h),c)


def twinkle(d,x,y,r,c):
    d.polygon([(x+cos(i*pi/4)*(r if i%2==0 else r*.24),
                y+sin(i*pi/4)*(r if i%2==0 else r*.24)) for i in range(8)],c)


@lru_cache(maxsize=1)
def cabinet():
    page = Image.new('RGB',(1920,1080),NAVY)
    d = ImageDraw.Draw(page)
    for i in range(-1080,1950,44):
        d.line((i,0,i+1080,1080),'#192447',14)
    # Turquoise and indigo enamel, with calibration rails around the glass.
    for j,x in enumerate((496,1424)):
        rng=Random(980+j)
        wash=np.array((14,73,88) if not j else (44,45,117),float)
        trim=['#35767c','#5c5596'][j]
        for dx,col in ((440,'#080d25'),(434,BRASS),(429,'#7f4438'),(424,MILK),
                       (421,'#291c33'),(414,trim),(399,NAVY)):
            y=464-dx
            d.rounded_rectangle((x-dx,y,x+dx,1080-y),90,col)
        v,u=np.ogrid[-1:1:860j,-1:1:780j]
        dist=u*u+v*v
        tick=(np.arctan2(u,v)*17+5*dist)
        tint=.7+.82*np.exp(-2.4*dist)+.05*np.cos(tick)+.02*np.cos(2*tick)
        glass=np.clip(tint[:,:,None]*wash,0,255).astype('uint8')
        page.paste(Image.fromarray(glass),(x-390,110))
        d.rounded_rectangle((x-394,104,x+394,978),75,outline=NAVY,width=15)
        for i in range(110):
            a,b=rng.randint(-341,341),rng.randint(166,860)
            if abs(a)>275 or b<490:
                twinkle(d,x+a,b,rng.randint(2,9),rng.choice(('#537a99',trim,'#51738b')))
        for s in (-1,1):
            a=x+s*336
            d.line((a,210,a,886),trim,7)
            for y in range(226,872,16):
                n=26 if (886-y)%80==4 else 10
                d.line((a-5*s,y,a-(5+n)*s,y),'#95b9b4',3)
            for y in (210,886):
                for r,col in ((25,NAVY),(20,BRASS),(17,NAVY),(12,PINS)):
                    oval(d,a,y,r,r,col)
            for k in range(4):
                twinkle(d,x+s*(105+k*54),117,16-2*k,BRASS)
        # A 4-second clock hand at the crown; no information encoded in the body contour.
        for r,col in ((82,NAVY),(77,BRASS),(72,'#c76d44'),(68,'#172442')):
            oval(d,x,112,r,r,col)
        for k in range(24):
            a=k*tau/24
            r=3 if k%6==0 else 1
            oval(d,x+60*cos(a),112+60*sin(a),r,r,MILK)
        for y,h,w,col in ((886,8,298,'#ffc865'),(894,10,298,'#a44d41'),
                          (904,6,279,BRASS),(910,8,279,NAVY)):
            d.rectangle((x-w,y,x+w,y+h-1),col)
        for m in range(-6,7):
            twinkle(d,x+44*m,945,7 if m%3 else 10,'#6fa5ab')
        d.rounded_rectangle((x-144,925,x+144,988),29,NAVY,outline=BRASS,width=3)
        d.text((x,954),('F R O N T','P R O F I L E')[j],font=ImageFont.load_default(26),
               anchor='mm',fill=MILK)
        for xoff in (-315,315):
            for i in range(-2,3):
                k=x+xoff+i*23
                d.line((k,1020,k+13,1006),BRASS,4)
    return page


def motion(f,h):
    # The toy spends twenty samples in each compression and release.
    beat,step=divmod(f,80)
    u=abs(step-40)
    depth=(136-h)*[.68,1.,.82][beat]
    flex=cos(min(u,10)*pi/20)**2
    arch=sin(max(0,min(1,(u-10)/30))*pi)**2
    ry=136-depth*flex+21*arch
    # Different rates across the two horizontal axes, same product.
    rx=154*(136/ry)**.61
    rz=(154*136*126)/(rx*ry)
    travel=max(0,u-10)/30
    height=[344,273,339,308][beat+(step>=40)]
    lift=height*travel*travel*(3-2*travel)
    return (rx,ry,rz),lift


@lru_cache(maxsize=2)
def chick(profile):
    # Design in normalized surface coordinates, then scale each elevation.
    # A scarlet ring at the edge reads independently of the reflections.
    yy,xx=np.ogrid[-1:1:800j,-1:1:800j]
    radius=xx**2+yy**2
    glint=np.exp(-((xx+.22)**2+(yy+.63)**2)*6)
    edge=np.maximum(0,(radius-.76)*4)
    red=250-9*yy+0*xx
    green=151-77*yy+45*glint-64*edge
    blue=55-19*yy+73*glint+18*edge
    tile=Image.fromarray(np.stack((red,green,blue),axis=2).clip(0,255).astype('uint8'))
    d=ImageDraw.Draw(tile)
    # Reflected rib of the glass and a translucent pool under the cheeks.
    d.arc((51,37,749,723),204,305,'#ffe497',28)
    d.arc((83,62,709,713),227,276,'#fff3c3',12)
    d.arc((48,69,757,762),36,132,'#f98e68',29)
    d.arc((67,66,737,749),70,123,'#ffa86d',12)
    oval(d,168,209,31,28,'#fffce4')
    oval(d,209,168,12,12,'#fff1c8')
    for x,y,r in ((679,244,21),(712,312,12),(293,648,16),(267,617,8),(568,122,13)):
        oval(d,x,y,r,r,'#ffdf7e')
        oval(d,x-3,y-3,r-6,r-6,'#ffb937')
    if profile:
        # The near wing sweeps behind the cheek.
        oval(d,289,481,129,80,'#ec623c')
        oval(d,286,465,125,77,'#ffca4c')
        for t in (0,1,2):
            d.arc((160+26*t,413,299+28*t,502),116,196,'#f99842',10)
        eyes=[567]
        cheeks=[474]
        beak=670
    else:
        eyes=[246,554]
        cheeks=[168,632]
        beak=400
    for x in cheeks:
        oval(d,x,462,56,28,'#f76e60')
        oval(d,x-10,450,24,6,'#ffb683')
    for x in eyes:
        oval(d,x,376,39,52,'#422081')
        oval(d,x-8,360,13,15,'#fffce5')
        oval(d,x+13,392,6,7,'#ffb29d')
    for y,r,c in ((442,52,'#dd4031'),(430,49,'#fd6a39'),(421,39,'#ff9850')):
        oval(d,beak,y,r,25,c)
    d.arc((beak-41,417,beak+41,453),0,180,'#b63839',9)
    # Cool the rim to a constant red threshold without flattening the interior.
    d.ellipse((0,0,799,799),outline='#ff9261',width=13)
    d.ellipse((8,8,791,791),outline='#ffc268',width=5)
    return tile


def draw(f,b):
    page=cabinet().copy()
    d=ImageDraw.Draw(page)
    (rx,ry,rz),lift=motion(f,b['squash_height'])
    y=886-lift-ry
    a=tau*f/240-pi/2
    for j,(cx,r) in enumerate(((496,rx),(1424,rz))):
        tip=(cx+round(46*cos(a)),112+round(46*sin(a)))
        d.line((cx,112,*tip),MILK,5)
        oval(d,cx,112,10,10,BRASS)
        oval(d,*tip,8,8,MINT)
        oval(d,cx,893,round(r*(1-.0016*lift)),7,'#ad5253')
        if abs(f%80-40)<=16:
            for s in (-1,1):
                for k in range(3):
                    q=(f%80-24)/32
                    h=max(1,round((1+2*k)*(1-cos(q*tau))))
                    twinkle(d,cx+s*(275+12*k),817-50*k-34*q,h,MILK)
        # Sample a continuous ellipse at pixel centres and antialias its edge.
        w,h=round(r)+3,round(ry)+3
        top=round(y)-h
        v,u=np.ogrid[top:top+2*h,-w:w]
        rho=((v+.5-y)/ry)**2+((u+.5)/r)**2
        mask=np.clip((1-rho)*min(ry,r)*.5+.5,0,1)
        im=chick(j).resize((2*w,2*h),Image.Resampling.BILINEAR)
        page.paste(im,(cx-w,top),Image.fromarray((mask*255).astype('uint8')))
    return page
