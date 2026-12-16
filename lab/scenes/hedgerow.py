"""Two little birds and a gift on a gold paper ribbon."""
from functools import lru_cache
from math import cos, sin, pi, tau, sqrt

import numpy as np
from PIL import Image
from lab.paint import Paint, arc, ease

INK, SEA, JADE = '#10263a', '#144655', '#216774'
GOLD, OCHRE, MILK = '#ffc85a', '#cd6935', '#fff2cc'
RED, BRICK, PEACH = '#f55547', '#982f3d', '#ff9990'
LEAF, LIME = '#46866d', '#b8d588'


def spark(p,x,y,r,c):
    p.poly([(x+r*u,y+r*v) for u,v in
            [(0,-1),(.22,-.23),(.9,0),(.22,.21),(0,1),(-.22,.21),(-.9,0),(-.22,-.23)]],c)


def blossom(p,x,y,r,c):
    for i in range(5):
        a=tau*i/5
        p.dot(x+sin(a)*r*.59,y-cos(a)*r*.59,r*.42,c)
    p.dot(x,y,r*.38,BRICK)
    p.dot(x,y,r*.24,GOLD)


def spray(p,x,y,sgn,flip):
    def xy(u,v):
        return x+sgn*u,y+flip*v
    branch=[xy(j*5,115*sin(j/22)) for j in range(91)]
    p.line(branch,'#8db689',5)
    for j in range(6,90,9):
        u,v=j*5,115*sin(j/22)
        for k in [-1,1]:
            dx,dy=43-33*k*cos(j/22),k*41+28*cos(j/22)
            tip=xy(u+dx,v+dy)
            p.poly([xy(u,v),xy(u+.42*dx-.32*dy,v+.42*dy+.32*dx),tip,
                    xy(u+.46*dx+.26*dy,v+.46*dy-.26*dx)],LEAF if k==1 else '#81ae81')
            p.line([xy(u,v),tip],SEA,2)
        if j%2==0:
            blossom(p,*xy(u,v),26 if j>10 else 37,RED if j%4 else PEACH)


@lru_cache(maxsize=1)
def grove():
    y,x=np.ogrid[:1080,:1920]
    glow=np.exp(-((x-960)/830)**2-((y-503)/571)**2)
    img=Image.fromarray((glow[...,None]*[18,63,57]+[11,30,49]).astype('uint8'))
    p=Paint(img.resize((3840,2160),Image.Resampling.BILINEAR))
    for k in range(29):
        x=k*72-16
        for r,c in [(56,LEAF),(51,SEA),(43,INK)]:
            p.dot(x,-13,r,c)
        p.dot(x,12,5,GOLD)
    for k in range(22):
        x=k*96-48
        for c,r in [(JADE,115),(LEAF,102),(SEA,96),(INK,85)]:
            p.dot(x,1130,r,c)
        p.dot(x,1064,7,PEACH)
    rng=np.random.default_rng(317)
    for x,y,r in rng.uniform([10,78,1],[1910,1008,5],(146,3)):
        if r>4:
            spark(p,x,y,r*2.3,'#82ad91')
        else:
            p.dot(x,y,r,'#5a8e80')
    for sign in [1,-1]:
        side=0 if sign==1 else 1920
        spray(p,side,106,sign,1)
        spray(p,side,960,sign,-1)
        for x,y,r in [(539,180,27),(602,116,11),(711,795,21),(831,873,13),(473,103,10)]:
            spark(p,side+sign*x,y,r,GOLD)
        for x,y in [(66,970),(545,898),(983,861)]:
            p.dot(side+sign*x,y,7,PEACH)
    # A brass perch with a little porcelain finial at each end.
    for y,h,c in [(363,47,INK),(361,36,OCHRE),(361,24,GOLD),(363,6,MILK)]:
        p.box(616,y,688,h,h*.4,c)
    for x in (635,1285):
        for r,c in [(36,INK),(30,GOLD),(22,BRICK),(16,RED)]:
            p.dot(x,375,r,c)
        spark(p,x,375,11,MILK)
        for sign in (-1,1):
            p.line([(x+sign*6,409),(x+sign*19,491)],INK,13)
            p.line([(x+sign*6,409),(x+sign*19,491)],OCHRE,5)
    for side in [-1,1]:
        for j in range(1,7):
            u=960+side*54*j
            v=936-72*(j/6)**2
            p.poly(arc(u,v,31,12,-side*(j*.09+.28)),LIME if j%2 else LEAF)
            p.poly(arc(u,v+31,26,11,side*.34),LEAF)
    blossom(p,960,943,53,RED)
    for x in (350,1570):
        for r,c in [(308,INK),(298,OCHRE),(291,GOLD),(285,BRICK),(279,RED),
                    (268,BRICK),(262,INK),(255,SEA)]:
            p.dot(x,590,r,c)
        for j in range(36):
            a=j*tau/36
            u,v=x+275*cos(a),590+275*sin(a)
            if j%3:
                p.dot(u,v,4,PEACH)
            else:
                spark(p,u,v,11,MILK)
    return p.im


def lovebirds(p,frame):
    # They lean in during the stop. The little heart rises on the held beat.
    t=frame*tau/300
    kiss=ease(frame,92,137)-ease(frame,155,201)
    for side in (1,-1):
        origin=960-165*side
        def v(u,y):
            return origin+side*u,y
        def oval(u,y,w,h,a,c):
            p.poly(arc(*v(u,y),w,h,a*side),c)
        def poly(seq,c):
            p.poly([v(*pt) for pt in seq],c)
        col,light,shade=(RED,'#ffb26c',BRICK) if side==1 else ('#7fc49b','#d1e799','#20737b')
        sway=sin(4*t+side*.73*(1-kiss))
        y=276+6*sway+10*kiss
        h=y-57+17*kiss
        x=36+30*kiss
        for u in [-22,20]:
            p.line([v(u,324),v(u-4,359),v(u+9,361)],OCHRE,9)
            p.line([v(u,348),v(u,359),v(u+13,363)],GOLD,4)
        for j,c in enumerate([shade,col,light]):
            oval(-104,y-11*j,82,16+j*.6,.12+j*.18+.15*sway,c)
        oval(-4,y,105,70,-.2,shade)
        oval(0,y-6,102,69,-.2,col)
        oval(32,y+7,66,55,-.47,light)
        for j in range(3):
            oval(x-16-j*12,h-53-4*j,7,22,.25-j*.59,light if j==0 else col)
        oval(x,h,64,66,0,col)
        oval(x+16,h+7,48,47,.1,MILK)
        oval(x-8,h+25,14,9,0,PEACH)
        poly([(x+55,h-3),(x+99,h+8),(x+54,h+21)],OCHRE)
        poly([(x+55,h-3),(x+99,h+8),(x+53,h+10)],GOLD)
        if 133<=frame<=157 or 40<=frame-side*8<=43:
            p.line([v(x+6,h+7),v(x+17,h+12),v(x+28,h+7)],INK,4)
        else:
            oval(x+19,h+4,8,11,0,INK)
            oval(x+21,h,3,3,0,MILK)
        for j,c in enumerate([shade,col,shade]):
            oval(-53-j*6,y-5-j*13,66-5*j,23-2*j,.12+j*.12+.24*sway,c)
        for u in [-74,-52,-30]:
            oval(u,y-28+(u+53)*(.36+.24*sway),5,11,.52,light)
    beat=ease(frame,121,141)-ease(frame,163,180)
    if beat>.02:
        y=196-78*ease(frame,119,180)
        s=32*beat
        for side in [-1,1]:
            p.dot(960+side*.448*s,y,.54*s,RED)
            spark(p,960+side*1.54*s,y+.4*s,.32*s,GOLD)
        p.poly([(960-.91*s,y+.28*s),(960+.91*s,y+.28*s),(960,y+1.24*s)],RED)
        p.dot(960-s*.53,y-s*.17,s*.12,MILK)


def reel(p,x,r,a):
    # Keep a continuous sea-glass outer piping. No stripe crosses this edge.
    for radius,col in [(r+4,INK),(r,'#36efde'),(r-12,INK),(r-16,'#228989')]:
        p.dot(x,590,radius,col)
    for j in reversed(range(155,240,8)):
        if j<r-16:
            # Let each winding emerge from under the piping without popping.
            k=ease(r-j,16,23)
            p.dot(x,590,j,(round(34+57*k),round(137+34*k),round(137+5*k)))
            p.dot(x,590,j-2,'#228989')
    for radius,col in [(151,INK),(146,OCHRE),(140,GOLD),(133,MILK),(127,RED),(104,BRICK)]:
        p.dot(x,590,radius,col)
    for j in range(12):
        t=a+j*tau/12
        u,v=x+74*cos(t),590+74*sin(t)
        p.poly(arc(u,v,25,12,t,36),PEACH if j%2 else MILK)
        p.dot(x+117*cos(t),590+117*sin(t),5,GOLD)
    for radius,col in [(55,INK),(48,GOLD),(39,RED),(31,BRICK),(21,INK)]:
        p.dot(x,590,radius,col)
    spark(p,x,590,16,MILK)
    for radius,col in [(25,INK),(22,MILK),(17,'#d629eb')]:
        p.dot(x+117*cos(a),590+117*sin(a),radius,col)


def ribbon(p,s):
    # A swallow carries a rose. The woven borders stay straight in the slots.
    for h,col in [(116,INK),(108,BRICK),(100,RED),(95,MILK),(88,BRICK),(82,GOLD)]:
        p.box(614,590-h,692,h*2,5,col)
    art=Paint(p.im.crop((1252,1000,2588,1360)),origin=(-626,-500))
    for j in range(-4,8):
        x=650+j*98+s
        if 582<x<1338:
            for y in (524,656):
                art.poly([(x-22,y),(x,y-8),(x+22,y),(x,y+8)],OCHRE)
                art.dot(x,y,4,MILK)
    for j in range(-2,5):
        x=632+j*196+s
        if 592<x<1328:
            for y in (569,611):
                spark(art,x,y,14,MILK)
            art.dot(x,590,6,BRICK)
    bird,rose=734+s,930+s
    for x in (bird,rose):
        art.dot(x,590,76,OCHRE)
        art.dot(x,590,72,MILK)
        art.dot(x,590,65,'#ffe6a3')
    art.poly([(bird+u,590+v) for u,v in
            [(-57,-19),(-16,-9),(-35,-49),(9,-29),(22,-11),(39,-17),
             (58,-4),(39,0),(22,22),(-18,19),(-48,35),(-33,5)]],'#283acc')
    art.line([(bird-12,571),(bird-2,583),(bird+8,586)],'#4355e2',5)
    art.dot(bird+32,584,4,MILK)
    for j in range(7):
        a=tau*j/7-.13
        art.dot(rose+32*cos(a),590+32*sin(a),20,'#e21c68')
    art.dot(rose,590,26,'#e21c68')
    art.dot(rose,590,15,GOLD)
    art.dot(rose,590,8,BRICK)
    p.im.paste(art.im,(1252,1000))
    for x in (626,1294):
        for w,h,c in [(54,255,INK),(42,243,OCHRE),(32,234,GOLD),(19,199,BRICK),(10,184,INK)]:
            p.box(x-w/2,590-h/2,w,h,8,c)
        for y in (481,699):
            p.dot(x,y,6,MILK)


def draw(frame,b):
    p=Paint(grove().copy())
    lovebirds(p,frame)
    fraction=min(1.,frame/120,(299-frame)/146)
    s=b['travel']*(1-cos(pi*fraction))/2
    for x,r0,d,a in [(350,240,-1,-2.26),(1570,176,1,-1.92)]:
        r=sqrt(r0*r0+d*s*104)
        reel(p,x,r,a+2*d*(r-r0)/104)
    ribbon(p,s)
    return p.finish()
