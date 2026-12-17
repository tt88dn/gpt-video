"""Pipcart: a toy post tram in a painted twilight workshop."""
from functools import lru_cache
from math import cos, sin, pi
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lab.paint import Paint, arc

INK, WINE, ROSE, SUN, MILK = '#30243e','#862d47','#ee5548','#f9ae4b','#ffe9b5'
PETROL, MINT, RIM, BRASS = '#163c50','#65e6c9','#148384','#d87835'
ENAMEL, ORCHID, LEAD = '#fc6770','#ed38cd','#30243e'


@lru_cache(maxsize=1)
def backdrop():
    u,v=np.ogrid[:1080,:1920]
    glow=np.exp(-((v-590)/520)**2-((u-1130)/1090)**2)
    im=Image.fromarray(np.uint8(np.stack([29+204*glow,31+117*glow,68+48*glow],axis=2)))
    d=ImageDraw.Draw(im)
    rng=Random(6)
    for _ in range(136):
        x,y=rng.randrange(1920),rng.randrange(500)
        r=rng.randrange(1,4)
        d.ellipse((x-r,y-r,x+r,y+r),fill=MILK)
    for j,c in enumerate(('#723958','#413551','#302741')):
        for x in range(-60,1980,85-j*8):
            ry=rng.randrange(235+j*75,510+j*110)
            w=rng.randrange(86,154)
            d.polygon([(x-4,ry),(x+w/2,ry-44),(x+w+4,ry),(x+w,920),(x,920)],c)
            for a in range(x+12,x+w-10,26):
                for b in range(ry+14,810,45):
                    d.rounded_rectangle((a,b,a+13,b+21),5,rng.choice([c,c,SUN,'#de7452']))
    for a in range(0,1960,42):
        y=80+int(60*sin(a/220))
        d.ellipse((a-6,y-6,a+6,y+6),fill=MILK)
    return im.filter(ImageFilter.GaussianBlur(6.5))


def jewel(p,x,y,r,c):
    for scale,shade in [(1.2,INK),(1.08,BRASS),(.98,MILK),(.86,INK),(.71,c)]:
        p.dot(x,y,r*scale,shade)


def star(p,x,y,r,c,a=0):
    p.poly([(x+r*cos(a+j*pi/4)*(.33 if j%2 else .92),
             y+r*sin(a+j*pi/4)*(.33 if j%2 else 1.12)) for j in range(8)],c)


def slide(f):
    if f<48 or 96<=f<144:
        return 1010-2*(f%48),614,2.
    if f<96:
        return 1110+2*(f-48),638,1.72
    if f<192:
        return 710-2*(f-144),626,1.42
    if f<224:
        return 1430-3*(f-192),788,1.34
    t=(f-224)/63
    return 1040+480*(t*t*(3-2*t)),740,1.


def car(p,f):
    # Two layers of lacquer, glazed cabin and a sleeping postmaster.
    for x,y,w,h,r,c in [(-814,-544,971,453,62,INK),(-804,-532,952,445,56,BRASS),
                       (-800,-528,943,427,53,MILK),(-785,-513,913,282,38,ROSE)]:
        p.box(x,y,w,h,r,c)
    for x in (-758,-538,-318,-98):
        for k,c in [(0,WINE),(5,SUN),(10,INK),(19,PETROL)]:
            p.box(x+k,-498+k,194-2*k,237-2*k,43-k,c)
        for i in (0,1):
            v=x+57+i*29
            p.poly([(v-17,-320),(v-5,-320),(v+92,-461),(v+80,-461)],'#266373')
        p.box(x+17,-284,160,9,4,MILK)
    p.poly([(-64,-346),(-67,-458),(-18,-427),(26,-427),(66,-458),(63,-346)],'#151e32')
    p.oval(0,-355,79,74,INK)
    p.poly([(-57,-399),(-59,-442),(-21,-410)],SUN)
    p.poly([(57,-399),(59,-442),(21,-410)],SUN)
    p.oval(0,-354,70,67,SUN)
    for s in (-1,1):
        eye=max(1.6,13-3*max(0,4-min(abs(f-172),abs(f-239))))
        p.oval(s*26,-361,8,eye,INK)
        if eye>5:
            p.dot(s*24,-365,2,MILK)
        p.oval(s*24,-335,25,15,MILK)
        for j in range(2):
            p.line([(s*41,-339+j*6),(s*69,-346+j*13)],WINE,2)
    p.oval(0,-341,8,6,WINE)
    p.box(-90,-300,176,25,6,BRASS)
    p.dot(-24,-298,14,SUN); p.dot(24,-298,14,SUN)
    p.box(-849,-580,1044,63,24,INK)
    p.box(-840,-572,1027,42,15,ROSE)
    p.box(-831,-567,1007,9,4,ENAMEL)
    p.box(-800,-600,946,31,13,INK)
    p.box(-790,-594,925,20,9,BRASS)
    for i in range(12):
        p.dot(-776+i*82,-547,7,SUN)
    p.box(-850,-263,1078,341,42,INK)
    p.box(-842,-256,1062,319,34,WINE)
    p.box(-831,-248,1041,300,27,ROSE)
    p.box(-820,-242,1019,277,23,'#d44648')
    p.box(-816,-233,1011,42,18,SUN)
    p.box(-807,-227,993,28,14,WINE)
    for i in range(29):
        star(p,-787+34*i,-212,7,MILK)
    p.box(-872,39,1111,27,12,INK)
    p.box(-864,44,1095,13,6,BRASS)
    p.box(-860,42,1084,5,3,MILK)
    # Only the upper fender is painted. A full circle cuts through the rail.
    for r,c in ((179,INK),(173,SUN),(169,WINE),(165,INK)):
        p.poly(arc(-640,0,r,r,pi,144)[:73],c)
    for i in range(13):
        a=pi*(1+i/12)
        p.dot(-640+171*cos(a),171*sin(a),2,MILK)
    # A wax-sealed letter and a four-stone works mark are chassis evidence.
    p.box(-440,-161,230,141,16,WINE)
    p.box(-435,-154,220,131,14,INK)
    p.box(-425,-149,200,63,10,SUN)
    for j in range(4):
        jewel(p,-397+j*48,-118,21,MINT if j in (1,2) else ROSE)
    p.box(-400,-78,150,48,6,BRASS)
    p.box(-399,-77,148,44,5,MILK)
    p.line([(-396,-73),(-325,-43),(-254,-73)],WINE,3)
    p.dot(-325,-54,11,ROSE)
    star(p,-325,-54,6,MILK)
    for x,y in [(-191,-176),(191,-176),(-191,24),(191,24),(0,-215),(-277,10)]:
        jewel(p,x,y,17,ORCHID)
    p.box(181,-120,69,76,22,INK)
    p.box(196,-116,48,67,15,BRASS)
    p.oval(234,-82,18,32,MILK)
    p.box(-897,-136,53,132,18,INK)
    p.box(-890,-128,41,110,13,BRASS)


def button(p,x,y,latched):
    for radius,col in [(49,INK),(46,BRASS),(42,MILK),(39,INK),(35,SUN if latched else INK)]:
        p.dot(x,y,radius,col)
    if latched:
        star(p,x,y,23,WINE)
        star(p,x,y,15,ROSE)
        p.dot(x,y,5,MILK)
    else:
        p.box(x-21,y-6,42,12,5,'#876372')
        p.box(x-20,y-4,40,7,3,'#432940')


def wheel(p,x,y,installed,latched,a=0):
    if not installed:
        # Recessed mounting block. Keep the lower opening clear of the rail.
        p.box(x-163,y-150,326,170,32,WINE)
        p.box(x-157,y-145,314,158,29,INK)
        p.box(x-148,y-139,296,135,24,BRASS)
        p.box(x-144,y-134,288,124,19,'#f1c688')
        for z in (-112,112):
            p.box(x+z-16,y-107,32,63,14,BRASS)
            for t in (-88,-64):
                p.dot(x+z,y+t,7,WINE)
        p.box(x-94,y-115,188,190,41,INK)
        p.box(x-84,y-107,168,173,36,'#57334a')
        for j in range(5):
            p.box(x-59+26*j,y-94,12,27,6,WINE)
        for r,c in [(66,INK),(60,SUN),(55,BRASS)]:
            p.dot(x,y,r,c)
        button(p,x,y,latched)
        return
    for r,col in [(158,INK),(153,'#5a4051'),(146,INK),(141,MILK),(136,INK),
                  (133,RIM),(111,INK),(107,SUN),
                  (104,PETROL)]:
        p.dot(x,y,r,col)
    for i in range(12):
        phi=a+i*pi/6
        c,s=cos(phi),sin(phi)
        p.poly(arc(x+82*c,y+82*s,19,9,phi,26),MINT)
        p.dot(x+94*c,y+94*s,3,MILK)
        p.dot(x+149*c,y+149*s,3,'#99767c')
    for r,col in [(64,INK),(61,MILK),(57,RIM)]:
        p.dot(x,y,r,col)
    button(p,x,y,latched)


def rack(p,mode):
    # Empty cradle, separated parts diagram or a real removal with the cap at left.
    p.box(273,-305,510,502,35,INK)
    p.box(281,-297,494,485,29,BRASS)
    p.box(289,-289,478,468,25,'#0e4a5e')
    p.box(300,-277,456,445,21,'#206779')
    for j in range(9):
        p.line([(313+j*53,-270),(313+j*53,156)],'#327689',2)
    for j in range(9):
        p.line([(306,150-j*50),(746,150-j*50)],'#327689',2)
    for i,key in enumerate(('inspect','insert','remove')):
        jewel(p,466+62*i,-226,23,MINT if key==mode else ROSE)
    a,b=(562,353) if mode=='remove' else (454,666)
    for x,r in ((a,156),(b,56)):
        p.dot(x,0,r+10,'#0e415a')
        p.dot(x,0,r+6,SUN)
        p.dot(x,0,r+2,'#183a50')
        for j in range(4):
            star(p,x+.6*r*cos(j*pi/2),.6*r*sin(j*pi/2),r*.073,'#236679')
    if mode!='inspect':
        wheel(p,a,0,True,False)
        button(p,b,0,True)


def draw(f,b,*,state=None,rack_mode=None):
    u,v,scale=slide(f)
    mode=b['fourth_shot']
    if state is None:
        mounted=f>=48 and not (144<=f<192 and mode!='inspect')
        locked=mounted and f>=96 and not (192<=f<224 and mode=='remove')
    else:
        mounted,locked=state
    angle=(u-1040)/158 if f>=224 else 0
    bg=backdrop().resize((3840,2160),Image.Resampling.NEAREST)
    p=Paint(bg,(u,v),scale)
    for i,(y,h,c) in enumerate(((148,630,'#20364d'),(155,260,'#194955'),(161,10,'#c27042'),
                                 (172,6,MILK),(178,21,'#933847'),(202,13,INK))):
        p.box(-2000,y,4000,h,0,c)
    travel=u-1040 if f>=224 else 0
    for i in range(-9,12):
        x=160*i-travel
        p.poly([(x,220),(x+76,220),(x+97,330),(x-21,330)],'#12394b')
        p.line([(x+7,222),(x+70,222)],'#29707b',4)
        p.oval(x+37,240,7,4,BRASS)
    car(p,f)
    wheel(p,-640,0,True,True,angle)
    wheel(p,0,0,mounted,locked,angle)
    for start in (48,96,192,224):
        if start<=f<start+16:
            age=f-start
            for j in range(5):
                a=pi*(1.07+j*.17)
                r=175+age*4
                x,y=r*cos(a),r*sin(a)
                if abs(x)<155 and abs(x)>31:
                    star(p,x,y,11*sin(pi*age/16),MILK,a+.06*age)
    if 144<=f<192:
        rack(p,rack_mode or mode)
    return bg.resize((1920,1080),Image.Resampling.BOX)
