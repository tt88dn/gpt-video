"""Glowplay: a travelling toy theatre with a cut-paper rabbit glove."""
from functools import lru_cache
from math import sin, cos, pi, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw

INK = '#211630'
BRASS = '#eaac58'
IVORY = '#ffdf92'
A = (370,465)
B = (1296,664)


def disk(d,x,y,r,c,ry=None):
    h = r if ry is None else ry
    d.ellipse((x-r,y-h,x+r,y+h),c)


def rosette(d,x,y,outer,inner,n,c):
    a = -pi/2
    d.polygon([(x+cos(a+i*pi/n)*(inner if i%2 else outer),
                y+sin(a+i*pi/n)*(inner if i%2 else outer)) for i in range(2*n)],c)


@lru_cache(maxsize=1)
def theatre():
    rng = Random(217)
    page = Image.new('RGB',(1920,1080),'#19172e')
    d = ImageDraw.Draw(page)
    for x in range(-64,1984,74):
        d.polygon([(x,0),(x+72,0),(x+41,1020),(x-3,1012)],'#4e1b3d')
        d.line((x+3,0,x-3,998),'#ab3747',7)
        d.line((x+24,0,x+12,998),'#722047',20)
    # Painted silk, ruled with brass divisions; the two boards share one xy scale.
    for left,top,w,h in ((64,179,612,692),(764,87,1064,818)):
        for pad,c in ((29,INK),(25,BRASS),(20,'#803f3b'),(15,'#442042'),(10,'#fbce72'),(5,INK)):
            d.rounded_rectangle((left-pad,top-pad,left+w+pad,top+h+pad),24,c)
        v,u = np.ogrid[-1:1:complex(h),-1:1:complex(w)]
        m = np.minimum(1,(u*.86)**2+(v*.92)**2)
        silk = (np.sin(4.1*u+2.2*v)+np.cos(7*v-5*u))*1.8
        noise = np.random.default_rng(w).normal(0,1.8,(h,w))
        base = np.stack((253-21*m,233-79*m,163-79*m),axis=2)
        if left==64:
            base = np.stack((250-23*m,205-80*m,124-54*m),axis=2)
        paper = np.clip(base+(silk+noise)[:,:,None],0,255).astype('uint8')
        page.paste(Image.fromarray(paper),(left,top))
        for _ in range(w//6):
            x=rng.randrange(left+10,left+w-10)
            y=rng.randrange(top+10,top+h-10)
            rosette(d,x,y,rng.randrange(3,10),2,4,rng.choice(('#f6b476','#ffdf9b','#fff1c0')))
        for x in range(left+24,left+w-12,16):
            j=18 if (x-left-24)%80==0 else 8
            for y,k in ((top,1),(top+h,-1)):
                d.line((x,y,x,y+j*k),'#975239',2)
        for y in range(top+24,top+h-12,16):
            j=18 if (y-top-24)%80==0 else 8
            for x,k in ((left,1),(left+w,-1)):
                d.line((x,y,x+j*k,y),'#975239',2)
        for x in (left+24,left+w-24):
            for y in (top+24,top+h-24):
                for r,c in ((21,INK),(17,IVORY),(14,INK),(11,'#8c42ff')):
                    disk(d,x,y,r,c)
    # The valance, scalloped stage floor and side cords remain outside the papers.
    for side in (-1,1):
        for x in (719,1872,19):
            x+=side*5
            d.line((x,0,x,866),BRASS,3)
            for y in range(112,856,106):
                rosette(d,x,y,14,5,4,IVORY)
    for x in range(32,1930,120):
        y=82 if x<700 else -8
        for r,c in ((73,BRASS),(69,INK),(64,'#ab354c'),(53,'#6f2849')):
            disk(d,x,y-33,r,c)
        rosette(d,x,y-2,16,6,6,IVORY)
    for j in range(7):
        d.rectangle((0,934+j*25,1920,957+j*25),('#65213e','#ac4650','#8e3846',
                                                   '#67213c','#452140','#231a34','#120f29')[j])
    for x in range(-20,1960,105):
        for c,z in (('#133449',0),('#256165',10),('#1c3b50',20)):
            d.polygon([(x-70,1080),(x,968+z),(x+74,1080)],c)
        rosette(d,x,1026,25,9,8,BRASS)
        disk(d,x,1026,8,INK)
    for x in range(10,1930,24):
        disk(d,x,946,5,'#f5b362')
    for x in (370,1296):
        for rx,c in ((75,INK),(70,'#b75948'),(63,INK)):
            disk(d,x,946,rx,c,36)
        rosette(d,x,946,27,10,8,IVORY)
        disk(d,x,946,9,'#529f91')
    return page


def motion(f):
    a = tau*(f-120)/240
    x = 26*sin(a*2)
    y = 128+9*sin(a*3)
    # Ease the two ears back to the same height for a short double wave.
    u = max(0., abs(f-120)-6)
    q = min(1.,u/24)
    k = q*q*(3-2*q)
    tips = [(x+s*(76+15*k*sin(3*a))+21*k*sin(2*a+s*.43),
             -92+k*(14*sin(4*a+s*1.3)+8*sin(2*a))) for s in (-1,1)]
    return (113*sin(a),230),(x,y),tips


def glove(page,origin,mag,offset,wrist,tips,side,front):
    # Antialias only the moving cutout. Its holes expose the same paper behind it.
    scale = 3 if front else 2
    x0 = round(origin[0]+offset[0]-208*mag)
    y0 = round(origin[1]+offset[1]-176*mag)
    w,h = round(416*mag),round(360*mag)
    tile = Image.new('RGBA',(w*scale,h*scale))
    d = ImageDraw.Draw(tile)
    def pt(x,y):
        return (round((origin[0]+offset[0]+x*mag-x0)*scale),
                round((origin[1]+offset[1]+y*mag-y0)*scale))
    def circle(x,y,r,c,h=None):
        if h is None: h=r
        d.ellipse((*pt(x-r,y-h),*pt(x+r,y+h)),c)
    def path(coords,c):
        d.polygon([pt(*p) for p in coords],c)
    def line(coords,c,weight):
        d.line([pt(*p) for p in coords],fill=c,width=round(weight*scale*mag),joint='curve')
    x,y = wrist
    hole = (0,0,0,0)
    dark = '#1b243e' if front else '#372047'
    pink = '#aa3750'
    spruce = '#106062'
    gold = '#e49551'
    # Two articulated fingers make a pair of rabbit ears.
    for s,(i,j) in zip((-1,1),tips):
        root = (x+s*42,y-93)
        line([root,(i,j)],dark,60)
        circle(i,j,45,dark)
        if front:
            line([root,(i,j)],spruce,50)
            line([root,(i,j)],pink,31)
            circle(i,j,40,spruce)
            circle(i,j,37,gold)
            circle(i,j,34,dark)
        if (s==-1)==(side=='left'):
            # A crescent cut with two circular arcs.
            angle = np.arccos(10/42)
            arc = [(i+21*cos(t),j+21*sin(t)) for t in np.linspace(angle,tau-angle,65)]
            arc += [(i+10+21*cos(t),j+21*sin(t)) for t in np.linspace(pi+angle,pi-angle,65)]
            path(arc,hole)
        else:
            rosette(d,*pt(i,j),scale*mag*23,scale*mag*10,5,hole)
    # Thumb and little finger are folded in beside the palm.
    v = y-94
    for s in (-1,1):
        circle(x+s*74,v+8,30,dark,35)
    circle(x,v,90,dark,74)
    path([(x-62,v+34),(x+62,v+34),(x+72,y+27),(x-72,y+27)],dark)
    if front:
        circle(x,v,84,spruce,68)
        circle(x,v+13,71,pink,49)
        for s in (-1,1):
            circle(x+s*40,v+22,12,gold,6)
        path([(x-65,y-25),(x+65,y-25),(x+67,y+22),(x-67,y+22)],spruce)
        line([(x-62,y-21),(x+62,y-21)],gold,2)
        line([(x-63,y+18),(x+63,y+18)],gold,2)
        for s in (-1,1):
            for u in (26,49):
                rosette(d,*pt(x+u*s,y),11*mag*scale,5*mag*scale,6,gold)
        circle(x,y,20,gold)
        circle(x,y,17,dark)
    for s in (-1,1):
        circle(x+s*31,v,6,hole,10)
        for n in range(3):
            line([(x+s*48,v+16+n*6),(x+s*80,v+10+n*12)],hole,2.5)
    path([(x-10,v+10),(x+10,v+10),(x,v+19)],hole)
    line([(x,v+19),(x,v+25),(x+8,v+30),(x+16,v+25)],hole,3)
    line([(x,v+25),(x-8,v+30),(x-16,v+25)],hole,3)
    circle(x,y,12,hole)
    im = tile.resize((w,h),Image.Resampling.LANCZOS)
    page.paste(im,(x0,y0),im)


def draw(f,b):
    page=theatre().copy()
    lamp,wrist,tips=motion(f)
    x,y=round(lamp[0])+A[0],A[1]+lamp[1]
    d=ImageDraw.Draw(page)
    cone = Image.new('RGBA',(640,600))
    rays = ImageDraw.Draw(cone)
    for i in range(7):
        lo = 98+68*i
        rays.polygon([(x-50,550),(lo-50,81),(lo+10,81)],(255,248,181,63))
    page.paste(cone,(50,145),cone)
    for i in range(4):
        d.line((154,728+5*i,586,728+5*i),('#48203b',BRASS,'#b34e46',INK)[i],5)
    for i in (150,590):
        disk(d,i,736,14,INK)
        disk(d,i,736,9,BRASS)
    for n,c in ((31,INK),(26,BRASS),(20,INK),(14,'#22ffca')):
        disk(d,x,y,n,c)
    for i in range(3):
        d.rounded_rectangle((x-42+i*4,724+i*4,x+42-i*4,761-i*4),6,(INK,BRASS,'#883748')[i])
    for dx in (-22,22):
        disk(d,x+dx,744,6,IVORY)
    for i in range(13):
        rosette(d,196+i*29,798,7 if i%3 else 11,3,4,'#984048')
    glove(page,A,1,(0,0),wrist,tips,b['moon_ear'],True)
    zoom = 1+b['mask_to_paper']/b['lamp_to_mask']
    offset = tuple((1-zoom)*z for z in lamp)
    glove(page,B,zoom,offset,wrist,tips,b['moon_ear'],False)
    return page
