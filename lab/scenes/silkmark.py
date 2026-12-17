"""Silkmark: an enamel clasp and a monogram woven into the lining of a watch strap."""
from functools import lru_cache
from math import pi, sin, cos, radians
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from lab.paint import ease

INK, ROSE, PAPER, WINE = '#402436','#a6444c','#fff2d5','#731f39'
GOLD, LIGHT, BROWN = '#df9f4f','#ffe3a0','#7d472b'
MINT, TEAL = '#04edd7','#07454a'
LACE = {'A':'01110 10001 10001 11111 10001 10001 11011',
        'B':'11110 10001 10001 11110 10001 10001 11110'}
TRIM = {'A':'10110010','B':'01100101'}


@lru_cache(maxsize=20)
def font(n):
    return ImageFont.load_default(size=n)


def text(d,x,y,value,n,colour=INK,weight=0,anchor='mm'):
    d.text((x,y),value,fill=colour,font=font(n),stroke_width=weight,anchor=anchor)


def circle(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r-1,y+r-1),c)


def star(d,x,y,r,c):
    d.polygon([(x+cos(i*pi/4)*r*(.26 if i%2 else 1),
                y+sin(i*pi/4)*r*(.26 if i%2 else 1.2)) for i in range(8)],c)


def glyph(d,x,y,k,letter,c):
    for j,row in enumerate(LACE[letter].split()):
        for i,v in enumerate(row):
            if v=='1':
                a,b = x+(i-2)*k-k//2,y+(j-3)*k-k//2
                d.rectangle((a,b,a+k-1,b+k-1),c)


@lru_cache(maxsize=1)
def stock():
    y,x = np.ogrid[:1920,:1080]
    light = np.exp(-((x-338)/710)**2-((y-460)/1105)**2)
    fibre = np.random.default_rng(571).normal(0,1.15,light.shape)
    base = np.stack([224+32*light,179+59*light,163+53*light],axis=2)+fibre[:,:,None]
    im = Image.fromarray(np.uint8(base.clip(0,255)))
    d = ImageDraw.Draw(im)
    # A single orbit behind the buckle; two stations at the sides.
    for r,w,c in [(482,1,'#fff2d8'),(428,3,'#fff1dc'),(419,1,'#fff1dc')]:
        d.ellipse((540-r,820-r,540+r,820+r),outline=c,width=w)
    for j in range(80):
        t = j*pi/40
        x,y = 540+428*cos(t),820+428*sin(t)
        if j%10==0:
            circle(d,x,y,19,'#f9d5b8')
            star(d,x,y,15,WINE)
        else:
            q = 21 if j%5==0 else 9
            d.line((x,y,x-q*cos(t),y-q*sin(t)),fill='#fff5e2',width=3)
    for side in [1,-1]:
        for j in range(5):
            star(d,540+side*(370+j*17),356+j*27,5+j*2,'#ab5e55')
            star(d,540-side*(370+j*17),1268-j*27,5+j*2,'#fcf0d5')
    for x in (246,834):
        d.line((x-94,83,x+94,83),fill='#975551',width=2)
    text(d,540,83,'W A T C H    S T R A P',32,WINE,1)
    text(d,540,175,'Your monogram',103,INK,2)
    d.rounded_rectangle((44,1410,1036,1870),radius=72,fill='#faf3e5')
    text(d,108,1509,'Choose a letter',53,INK,1,'lm')
    d.line((565,1475,565,1811),fill='#d1bda4',width=2)
    return im


@lru_cache(maxsize=8)
def panel(selected,applied,ready):
    im = stock().copy()
    d = ImageDraw.Draw(im)
    for letter,x in [('A',202),('B',429)]:
        circle(d,x,1694,94,WINE if letter==selected else '#dccebc')
        if letter!=selected:
            circle(d,x,1694,90,'#faf3e5')
        glyph(d,x,1694,16,letter,'#fff1c8' if letter==selected else WINE)
    text(d,796,1509,'On the strap',50,INK,1)
    d.rounded_rectangle((626,1598,959,1789),radius=38,fill='#f0e1cd')
    glyph(d,702,1694,16,applied,WINE)
    c = TEAL if ready else ROSE
    circle(d,859,1662,41,c)
    if ready:
        d.line(((837,1660),(852,1675),(881,1646)),fill=PAPER,width=10,joint='curve')
    else:
        for x in (839,859,879):
            circle(d,x,1662,6,PAPER)
    text(d,859,1742,'Applied' if ready else 'Setting',30,c,1)
    return im


def wing(d,x,y,r,angle,c):
    def plot(u,v):
        return (x+r*(cos(angle)*u-sin(angle)*v),y+r*(sin(angle)*u+cos(angle)*v))
    points = [plot(i/36,.31*sin(i*pi/36)) for i in range(37)]
    points.extend(plot(i/36,-.31*sin(i*pi/36)) for i in range(36,-1,-1))
    d.polygon(points,c)
    d.line([plot(.02,0),plot(.84,.016)],LIGHT,4)


def floral(d,x,y,r):
    for j in range(8):
        wing(d,x,y,r,(j+.5)*pi/4,('#fdb65c','#fa7051')[j%2])
    for k,c in [(35,INK),(30,LIGHT),(20,ROSE),(11,GOLD)]:
        circle(d,x,y,k,c)


@lru_cache(maxsize=8)
def texture(back,letter,thread):
    # 2x the local artwork. The centre of the inlay is (0,0) in strap units.
    im = Image.new('RGBA',(1080,2240))
    d = ImageDraw.Draw(im)
    x,y = 540,1120
    rng = Random(841)
    # A stepped, open brass buckle with a floating tongue.
    for a,c in [(0,BROWN),(7,GOLD),(13,LIGHT),(23,'#cc8040'),(40,'#fade95'),(51,BROWN)]:
        d.rounded_rectangle((82+a,42+a,998-a,525-a),radius=99-a,fill=c)
    d.rounded_rectangle((151,111,929,466),radius=36,fill=(0,0,0,0))
    d.rounded_rectangle((510,59,570,369),radius=26,fill=BROWN)
    d.rounded_rectangle((517,64,563,369),radius=23,fill=GOLD)
    d.rounded_rectangle((525,78,538,339),radius=6,fill=LIGHT)
    for a,c in [(0,'#4e2a38'),(10,'#9c623c'),(16,'#ffc783'),
                (21,'#523043'),(29,'#be5250' if back else '#174d54')]:
        d.rounded_rectangle((93+a,338+a,987-a,2191-a),radius=200-a,fill=c)
    for j in range(2500):
        u,v = rng.randrange(170,908),rng.randrange(439,2064)
        d.line((u,v,u+5,v-2),fill=('#c85c52' if back else '#2c5a5b'),width=3)
    for a,c,w in [(151,'#411c36',11),(165,LIGHT,5)]:
        d.rounded_rectangle((a,396+2*(a-151),1080-a,2133-(a-151)),
                            radius=134,outline=c,width=w)
    for j in range(46):
        for u in [138,942]:
            d.rounded_rectangle((u-4,547+j*32,u+4,565+j*32),radius=4,fill='#ffda9b')
    for j in range(7):
        c = ('#4b2a3e',GOLD,TEAL,'#277370',TEAL,GOLD,'#4b2a3e')[j]
        d.rounded_rectangle((65+j*4,437+j*8,1015-j*4,631-j*8),radius=38-j*3,fill=c)
    for j in range(18):
        star(d,166+j*44,534,13 if j%2 else 20,LIGHT)
    # A second piece of the same embroidery continues below the inset.
    for side in (-1,1):
        for i in range(6):
            t = pi/2-i*.34
            u,v = 540+side*288*cos(t),1812+220*sin(t)
            wing(d,u,v,92,-pi/2+side*.63,LIGHT if i%2 else '#db8a47')
        for j in range(4):
            star(d,x+side*(110+j*54),1588+j*26,20-3*j,LIGHT)
    floral(d,540,1811,140)
    for a,c in [(0,'#522c39'),(9,GOLD),(18,LIGHT),(24,'#9c623c'),(32,PAPER if back else '#083642')]:
        d.rounded_rectangle((172+a,686+a,908-a,1554-a),radius=91-a,fill=c)
    if back:
        for side in (-1,1):
            star(d,x+side*222,y-104,28,GOLD)
            star(d,x+side*230,y+40,15,GOLD)
        d.line((331,1338,749,1338),GOLD,5)
        glyph(d,x,y-46,60,letter,WINE)
        for i,v in enumerate(TRIM[thread]):
            u=x+(2*i-7)*30
            d.rectangle((u-20,y+258,u+19,y+297),WINE if v=='1' else '#f3bf75')
    else:
        for j in range(3):
            r = 270+15*j
            d.ellipse((x-r,y-r,x+r,y+r),outline=GOLD,width=3)
        for j in range(24):
            t=j*pi/12
            star(d,x+280*cos(t),y+280*sin(t),9 if j%3 else 19,LIGHT)
        floral(d,x,y,246)
        for sign in (-1,1):
            for j in range(-3,4):
                star(d,x+58*j,y+sign*349,18-3*abs(j),GOLD)
    for u,v in [(-149,-180),(149,-180),(149,180),(-149,180),(-149,0),(149,0)]:
        for k,c in [(33,INK),(29,GOLD),(25,INK),(19,MINT if back else '#ff75e6')]:
            circle(d,x+2*u,y+2*v,k,c)
    return np.asarray(im)


def pose(f):
    angle = radians(180*ease(f,40,88)+18*sin((f-64)*pi/60))
    phase = (f%120)*pi/60
    roll = radians(9*sin(phase)+3*cos(phase))
    # Local artwork is always written as seen from the face being revealed.
    front = cos(angle)>0
    wide = abs(cos(angle))
    skew = sin(angle)*(1 if front else -1)/1800
    return 540+39*sin(phase),822+10*cos(phase),roll,wide,skew,not front


def paint(f,b,*,stamp=None,thread=None,selection=None,applied=None,ready=None):
    import cv2 as cv
    selected = selection or ('B' if b['select_b']<=f<b['undo'] else 'A')
    saved = applied or ('B' if b['apply_b']<=f<b['apply_a'] else 'A')
    card = panel(selected,saved,selected==saved if ready is None else ready).copy()
    d = ImageDraw.Draw(card)
    for frame,u in ((b['select_b'],429),(b['undo'],202)):
        if 0<=f-frame<=15:
            r = 98+14*sin(pi*(f-frame)/15)
            d.ellipse((u-r,1694-r,u+r,1694+r),outline=ROSE,width=4)
    cx,cy,roll,w,k,back = pose(f)
    a,h = cos(roll),sin(roll)
    depth = 1-.18*(1-w*w)
    # The edge is a narrow welt, not a rectangle across the open buckle.
    if w<.15:
        for offset,width,c in [(7,22,'#995a37'),(0,20,'#6c3542'),(-6,4,LIGHT)]:
            d.line([(cx-h*v+offset,cy+a*v) for v in (-494,490)],fill=c,width=width)
    if w>.01:
        image = texture(back,stamp or saved,thread or saved)
        # Homogeneous projection from native source pixel centres.
        H = np.array([[a*w*depth+cx*k,-h*depth,cx],[h*w*depth+cy*k,a*depth,cy],[k,0,1.]])
        H = H@np.array([[.5,0,-269.75],[0,.5,-559.75],[0,0,1.]])
        layer = cv.warpPerspective(image,H,(1080,1410),flags=cv.INTER_LINEAR)
        im = Image.fromarray(layer)
        mask = im.getchannel('A')
        shadow = mask.resize((270,353)).filter(ImageFilter.GaussianBlur(4))
        shadow = shadow.point(lambda p:p*.33).resize((1080,1410))
        card.paste('#613444',(18,17,1098,1427),shadow)
        for i in (2,1):
            offset = round((3+5*(1-w))*i)
            card.paste('#642b39' if i==2 else '#ba723c',
                       (offset,i,1080+offset,1410+i),mask)
        card.paste(im,(0,0),mask)
    return card


def draw(f,b):
    return paint(f,b)
