"""Footlights: a paper theatre opens a harbour at dusk."""
from functools import lru_cache
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw

INK, EDGE, GOLD, FIRED = '#0c1428','#633844','#ecac58','#a55639'
SILK, SEA = '#ffe09a','#58dbcf'
DYES = [('#a84a2d','#ec8e3f','#eb9031'),('#11506b','#15828e','#30aaa6')]


def disc(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r-1,y+r-1),c)


def star(d,x,y,r,c,n=4,a=0,ratio=.26):
    d.polygon([(x+w*cos(a+j*pi/n),y+w*sin(a+j*pi/n))
               for j in range(2*n) for w in [r if j%2==0 else ratio*r]],c)


@lru_cache(maxsize=1)
def theatre():
    out = Image.new('RGB',(1920,1080),INK)
    d = ImageDraw.Draw(out)
    for m,c,w in [(14,FIRED,2),(25,GOLD,3),(34,EDGE,3)]:
        d.rounded_rectangle((m,m,1919-m,1079-m),34,outline=c,width=w)
    for y in (61,1019):
        for x in range(72,1860,48):
            star(d,x,y,14 if (x-72)%96==0 else 8,FIRED,4,0,.34)
    # A painted sky over three receding paper headlands.
    for y in range(200,921):
        t = (y-200)/720
        d.line((416,y,1503,y),(round(40+206*t),round(30+109*t),round(91-19*t)))
    rng = Random(24)
    for _ in range(100):
        star(d,rng.randrange(458,1462),rng.randrange(350,682),rng.randrange(2,10),SILK)
    for j in range(44):
        a = tau*j/44
        d.polygon([(960+r*cos(a+p),786+r*sin(a+p))
                   for r,p in [(121,-.045),(204 if j%2 else 174,0),(121,.045)]],'#ec7856')
    for r,c in [(130,'#fba052'),(121,'#ffcf62'),(103,SILK)]:
        disc(d,960,786,r,c)
    for s in (1,-1):
        for j,c in enumerate(['#72395a','#45284e','#1b2745']):
            pts = [(960+s*x,y) for x,y in [(520,565+55*j),(467,600+44*j),(398,573+84*j),
                    (312,688+41*j),(243,663+55*j),(111+64*j,782),(89+73*j,821),(550,840)]]
            d.polygon(pts,c)
    # A small beacon on the western promontory.
    d.polygon([(622,738),(636,610),(662,610),(678,738)],SILK)
    for y in (643,691):
        d.polygon([(631,y),(667,y),(669,y+19),(628,y+19)],'#cb4141')
    d.rectangle((630,592,668,619),INK)
    d.rectangle((638,598,660,608),'#fff695')
    d.polygon([(622,593),(649,569),(676,593)],'#d33343')
    d.polygon([(532,772),(596,733),(623,717),(681,718),(701,736),(735,742),(786,793)],'#192942')
    d.rectangle((412,942,1504,1000),INK)
    d.rectangle((415,787,1504,944),'#194468')
    for i in range(205):
        x,y = rng.randint(445,1474),rng.randint(789,921)
        d.line((x,y,x+rng.randint(5,67),y),
               rng.choice(['#e8873d',SILK]) if abs(x-953)<138 else rng.choice(['#318793','#0c3353']),2)
    for x in (425,1495):
        for w,c in [(39,EDGE),(28,FIRED),(22,GOLD),(16,EDGE),(9,'#45263e')]:
            d.rectangle((x-w//2,100,x+w//2,954),c)
    for y,c,w in [(927,GOLD,6),(935,FIRED,14),(949,EDGE,15),(967,GOLD,2)]:
        d.line((405,y,1515,y),c,w)
    for x in range(472,1470,61):
        for r,c in [(18,EDGE),(15,GOLD),(12,FIRED),(9,SILK),(5,'#fffddd')]:
            disc(d,x,940,r,c)
    return out


@lru_cache(maxsize=1)
def velvet():
    # Two independently trimmed drops: alternating light on the folds.
    art = Image.new('RGB',(1024,866),'#6d1035')
    d = ImageDraw.Draw(art)
    for u in (0,512):
        for x in range(512):
            v = .5+.5*sin(x*tau/64-.48)
            h = v**2
            d.line((u+x,0,u+x,865),(round(96+139*v),round(9+50*h),round(49+22*v)),1)
        for x in range(u+32,u+512,64):
            for y in range(80,760,130):
                star(d,x,y+(x//64%2)*62,12,'#b72444',4,0,.42)
            for y,c in [(807,'#8c203d'),(825,GOLD),(834,FIRED)]:
                d.arc((x-32,y-27,x+32,y+18),0,180,c,4)
            star(d,x,821,12,SILK)
        for x in (u+4,u+507):
            d.line((x,0,x,865),GOLD,6)
        for y,c,w in [(855,FIRED,5),(860,GOLD,5),(864,'#8b342e',3)]:
            d.line((u,y,u+511,y),c,w)
        # White satin edging is the observed curtain hem.
        d.rectangle((u+24,850,u+487,855),'white')
    return art


@lru_cache(maxsize=1)
def canopy():
    art = Image.new('RGBA',(1080,268))
    d = ImageDraw.Draw(art)
    for j in range(6):
        x = 90+180*j
        for r,c in [(96,EDGE),(91,GOLD),(86,'#661932'),(76,'#b0223b'),
                    (65,'#871331'),(53,'#c82a3e'),(41,'#6a142e')]:
            disc(d,x,120,r,c)
        star(d,x,167,14,SILK)
        if j:
            d.line((x-90,130,x-90,201),GOLD,4)
            star(d,x-90,205,18,GOLD)
    for h,c in [(139,FIRED),(134,GOLD),(126,'#542138'),(119,'#87183b'),(49,GOLD)]:
        d.rectangle((0,0,1079,h),c)
    d.rectangle((0,0,1079,41),INK)
    for y,c,w in [(14,FIRED,2),(25,GOLD,3),(34,EDGE,3)]:
        d.line((0,y,1079,y),c,w)
    for x in range(32,1080,46):
        star(d,x,85,14,GOLD,5,-pi/2,.5)
    return art


@lru_cache(maxsize=8)
def wrap(radius,top):
    # A row-aligned, eight-pixel satin band, cut exactly in half.
    size = radius+4
    yy,xx = np.mgrid[-size:size,-size:size]+.5
    band = (abs(np.hypot(xx,yy)-radius)<4).astype('uint8')*255
    return Image.fromarray(band[:size] if top else band[size:])


def wing(k,trav,rig):
    low,mid,light = DYES[k]
    # Local y=0 is the top of the theatre, before cropping to the wing.
    out = Image.new('RGB',(384,1000),INK)
    d = ImageDraw.Draw(out)
    for inset,c in [(8,EDGE),(13,FIRED),(20,EDGE)]:
        d.rounded_rectangle((inset,70+inset,383-inset,1003-inset),36,outline=c,width=3)
    for y in range(276,946,28):
        d.line((338,y,348 if y%56==52 else 343,y),low,2)
    for y in (232,942):
        star(d,330,y,17,low)
    # The moving crossbar extends to the adjacent velvet drop.
    d.rectangle((240,trav-10,383,trav+9),low)
    d.rectangle((266,trav-3,383,trav+2),mid)
    d.polygon([(328,trav),(344,trav-12),(344,trav+12)],light)
    toe,base = ((80,(252,276)[k]) if rig=='house' else ((64,96)[k],(300,228)[k]))
    mass = base+2*(780-trav)
    radius = (180-toe)//2
    guide = toe+radius
    for x,y,r,core,phase in [(guide,168,radius,10,(base-mass)/radius),
                              (240,trav,60,12,(780-trav)/60)]:
        for off,c in [(4,INK),(8,mid),(12,low),(15,INK),(18,low)]:
            disc(d,x,y,r-off,c)
        for j in range(8):
            a = tau*j/8+phase
            d.line((x,y,x+(r-16)*cos(a),y+(r-16)*sin(a)),mid,6)
            disc(d,x+(r-12)*cos(a),y+(r-12)*sin(a),3,light)
        for extent,c in [(core+9,light),(core+6,INK),(core,'white')]:
            disc(d,x,y,extent,c)
    # The fixed clasp and moving pendants have different enamel settings.
    d.line((300,101,300,150),mid,8)
    for r,c in [(27,low),(22,light),(16,INK),(8,'white')]:
        disc(d,300,166,r,c)
    d.rectangle((toe-8,mass,toe+7,mass+20),mid)
    for wid,h,c in [(41,39,low),(35,33,light),(30,28,mid),(20,21,INK)]:
        d.polygon([(toe,mass+38-h),(toe+wid,mass+38),(toe,mass+38+h),(toe-wid,mass+38)],c)
    disc(d,toe,mass+38,14,'white')
    for x,a,z in [(toe,168,mass),(180,168,trav),(300,184,trav)]:
        d.rectangle((x-4,a,x+3,z-1),'white')
    for x,y,r,upper in [(guide,168,radius,True),(240,trav,60,False)]:
        mask = wrap(r,upper)
        out.paste('white',(x-r-4,y-r-4 if upper else y,x+r+4,y if upper else y+r+4),mask)
    panel = out.crop((0,72,384,1000))
    return panel if not k else panel.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def draw(frame,b):
    im = theatre().copy()
    d = ImageDraw.Draw(im)
    # The sail moves across the reveal even while both curtains pause.
    x,y = 777+round(frame*1.78),819+round(5*sin(frame*tau/96))
    d.polygon([(x-83,y),(x+79,y),(x+59,y+24),(x-52,y+24)],INK)
    d.line((x-78,y+3,x+72,y+3),GOLD,4)
    d.line((x,y,x,y-153),INK,5)
    d.polygon([(x-6,y-146),(x-93,y-15),(x-6,y-15)],'#fffae0')
    d.polygon([(x+6,y-108),(x+62,y-17),(x+6,y-17)],'#ef5a39')
    d.polygon([(x,y-151),(x-49,y-141),(x,y-132)],'#eb3f46')
    d.line((x-104,y+28,x+62,y+28),SEA,3)
    trav = 628+round(152*cos(pi*min(frame,239-frame,95)/95))
    bottom = trav+76
    im.paste(velvet().crop((0,866-bottom,1024,866)),(448,0))
    for k in (0,1):
        im.paste(wing(k,trav,b['rig']),(32+1472*k,72))
    cap = canopy()
    im.paste(cap,(420,0),cap)
    for r,c in [(90,INK),(85,GOLD),(79,FIRED),(74,INK)]:
        disc(d,960,114,r,c)
    star(d,960,114,71,GOLD,12,frame*tau/240,.62)
    star(d,960,114,48,'#f5673d',8,-frame*tau/196,.5)
    disc(d,960,114,22,SILK)
    return im
