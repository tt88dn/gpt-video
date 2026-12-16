"""Overtone: one strand of moonlight on a double-ended bird zither."""
from functools import lru_cache
from math import cos, pi, sin, tau

import numpy as np
from PIL import Image
from lab.paint import Paint, arc

NIGHT, INK, LAPIS = '#0a142b', '#141b37', '#274786'
GOLD, CREAM, COPPER = '#efb354', '#ffedbe', '#b46135'
JADE, SEA, SCARLET = '#1c9a99', '#145478', '#ce4945'


def star(p,x,y,r,c):
    p.poly([(x+r*k*cos(i*pi/4),y+r*k*sin(i*pi/4))
            for i in range(8) for k in [.31 if i%2 else 1]],c)


def eye(p,x,y,r,c=JADE):
    for k,colour in [(1,INK),(.89,GOLD),(.77,SEA),(.62,c),(.39,NIGHT),(.22,CREAM)]:
        p.dot(x,y,r*k,colour)


def feather(p,x,y,a,w,h):
    u,v=cos(a),sin(a)
    def at(i,j):
        return x+u*i-v*j,y+v*i+u*j
    for k,c in [(1,NIGHT),(.95,GOLD),(.86,SEA),(.71,JADE)]:
        p.poly([at(i*w*k,j*h*k) for i,j in
                [(0,1),(-.83,.53),(-1,-.06),(-.64,-.65),(0,-1),
                 (.64,-.65),(1,-.06),(.83,.53)]],c)
    p.line([at(0,.94*h),at(0,-.52*h)],GOLD,3)
    for side in (-1,1):
        for j in (.21,.4,.59):
            p.line([at(0,h*j),at(w*side*(1-j*.9),h*(j-.26))],SEA,2.5)
    eye(p,*at(0,-.17*h),w*.66,LAPIS)


def peacock(p,s):
    def pt(u,v):
        return s*u,v
    # The body, S-shaped neck and copper beak face the other bird.
    for j in range(6):
        a=.18+j*.208
        feather(p,*pt(798-154*sin(a),191+125*cos(a)),s*(pi+a*.86),43,100)
    for i,c in [(80,NIGHT),(74,GOLD),(65,SEA)]:
        p.dot(*pt(722,140),i,c)
    neck=[pt(730+67*sin(i*pi/180),125-1.05*i) for i in range(301)]
    for w,c in [(80,NIGHT),(69,GOLD),(60,LAPIS),(42,SEA)]:
        p.line(neck,c,w)
    for i in range(18,280,19):
        p.dot(*neck[i],5,JADE)
    for i in range(3):
        p.poly(arc(*pt(695+22*i,144+21*i),62,18,-s*.8,32),[GOLD,JADE,LAPIS][i])
    for i in range(3):
        x,y=pt(672+28*i,-274-17*(i==1))
        p.line([pt(679,-204),(x,y)],GOLD,5)
        eye(p,x,y,14)
    p.poly([pt(643,-211),pt(578,-183),pt(644,-175)],NIGHT)
    p.poly([pt(643,-207),pt(584,-184),pt(644,-181)],GOLD)
    for r,c in [(55,NIGHT),(50,GOLD),(44,JADE),(35,SEA)]:
        p.dot(*pt(669,-193),r,c)
    p.poly(arc(*pt(657,-197),32,19,-s*.27),CREAM)
    p.dot(*pt(650,-197),13,INK)
    p.dot(*pt(646,-201),4,CREAM)
    for j in range(3):
        p.dot(*pt(685+7*j,-181+6*j),3,GOLD)


@lru_cache(maxsize=1)
def panel():
    im=Image.new('RGB',(4224,2496),NIGHT)
    p=Paint(im,(1056,624))
    for j in range(360):
        x=(j*607)%2100-1050
        y=(j*283)%1231-615
        star(p,x,y,3+(j*19)%7,['#66425a','#40517e','#a76d4c'][j%3])
    # The carved case surrounds a deep blue, uncluttered sounding bed.
    for side in [-1,1]:
        for i in range(4):
            p.line([(x,side*(391+19*i+60*cos(x*.008))) for x in range(-1070,1071,4)],
                   '#5a3850' if i else '#9b5144',2)
    for r,c in [(0,NIGHT),(9,COPPER),(29,NIGHT),(39,GOLD),(44,SCARLET),
                (54,'#762842'),(69,GOLD),(74,INK),(80,SEA),(88,INK)]:
        p.box(-857+r,-356+r,1714-2*r,712-2*r,258-r,c)
    for s in (-1,1):
        for i in range(37):
            x=32*(i-18)
            if abs(x)>115:
                p.poly([(x-10,s*296),(x,s*306),(x+10,s*296),(x,s*286)],GOLD)
                p.dot(x,s*296,4,SCARLET)
        for i in range(15):
            x=65*(i-7)
            if x and abs(x)>120:
                p.poly(arc(x,s*221,34,11,.4*s if i%2 else -.4*s),JADE)
                p.dot(x,s*222,6,GOLD)
        for i in range(19):
            a=(i-9)*.038
            p.line([(r*sin(a),s*(r*cos(a)+120)) for r in (254,302-16*(i%2))],GOLD,3)
        for r,c in [(103,NIGHT),(98,COPPER),(92,GOLD),(86,INK),(78,SEA),(73,LAPIS),(65,NIGHT)]:
            p.dot(0,297*s,r,c)
        for i in range(20):
            a=tau*i/20
            p.dot(80*cos(a),297*s+80*sin(a),3,CREAM)
        if s<0:
            p.dot(0,-297,47,CREAM)
            p.dot(17,-309,42,NIGHT)
            star(p,23,-293,19,GOLD)
        else:
            for i in range(16):
                a=i*tau/16
                p.line([(r*cos(a),297+r*sin(a)) for r in (40,53+5*(i%2))],CREAM,4)
            p.dot(0,297,34,GOLD)
            p.dot(0,297,26,'#ff9052')
        peacock(p,s)
        for r,c in [(0,NIGHT),(7,COPPER),(12,GOLD),(20,INK)]:
            p.box(640*s-39+r,-100+r,78-2*r,200-2*r,34-r,c)
        for j in [-1,1]:
            for r,c in [(21,GOLD),(17,NIGHT),(14,'#ed299f')]:
                p.dot(640*s,54*j,r,c)
        p.line([(640*s,-29),(640*s,29)],GOLD,4)
        p.line([(640*s,0),(600*s,0)],GOLD,6)
        for r,c in [(16,COPPER),(12,GOLD),(9,NIGHT)]:
            p.dot(640*s,0,r,c)
    # A source pixel at index zero spans half an output pixel.
    return im.resize((2112,1248),Image.Resampling.LANCZOS)


def draw(frame,b):
    t=tau*frame/300
    dx,dy=70*sin(t)**3,44*sin(2*t)**3
    left,top=96-dx,84-dy
    photo=panel().transform((1920,1080),Image.Transform.AFFINE,
                            (1,0,left,0,1,top),Image.Resampling.BILINEAR)
    mid=540+dy
    # A soft halo and a metal core. Integrate the narrow luminous edge across each pixel.
    x0,y0=round(360+dx),round(mid)-173
    tile=(x0,y0,x0+1200,y0+346)
    bed=np.array(photo.crop(tile),np.float32)
    u=(np.arange(1200,dtype=np.float32)+x0+.5-360-dx)/1200
    mode=b['mode']
    path=mid+136*sin(tau*frame*mode/80)*np.sin(mode*pi*u)
    d=np.abs(np.arange(346,dtype=np.float32)[:,None]+.5+y0-path)
    glow=np.exp(-.011*d*d)
    for a,c in [(glow*.78,(4,184,224)),(np.clip(5.35-d,0,1),(53,241,235)),
                (np.clip(2.9-d,0,1),(192,255,252))]:
        for channel,level in enumerate(c):
            bed[:,:,channel]+=a*(level-bed[:,:,channel])
    photo.paste(Image.fromarray(bed.astype('uint8')),tile)
    return photo
