"""A night garden in a brass orrery. A moth follows the far end of a ribbon of light."""
from functools import lru_cache
from math import asin, atan2, cos, pi, radians, sin, tau, tan
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lab.paint import Paint, arc

INK='#100e26'
PLUM='#382457'
GOLD='#d28652'
PEACH='#ffb865'
SUN='#fff1b5'


def star(p,x,y,w,h,fill):
    p.poly([(x+w*cos(t*pi/4)*(.25 if t%2 else 1),
             y+h*sin(t*pi/4)*(.25 if t%2 else 1)) for t in range(8)],fill)


def blade(p,x,y,a,length,width,body,rib):
    """A tapered gouache stroke with a vein."""
    c,s=cos(a),sin(a)
    def point(u,v):
        return x+length*u*c-width*v*s,y+length*u*s+width*v*c
    p.poly([point(i/24,side*sin(i*pi/24)**.82) for side in (-1,1)
            for i in (range(25) if side<0 else reversed(range(25)))],body)
    p.line([point(.08,0),point(.79,0)],rib,2)


def bloom(p):
    """A night-blooming projector. Do not cover the mouth at x=408."""
    for x,y,r,c in ((246,540,154,'#40214a'),(246,540,141,'#68314e'),
                    (246,540,137,INK),(246,540,122,'#ac5154')):
        p.dot(x,y,r,c)
    for k in range(16):
        a=tau*k/16
        blade(p,230+22*cos(a),540+22*sin(a),a,135 if k%2 else 148,25,
              '#872f56' if k%2 else '#d95050','#ff9f53')
    for k in range(12):
        a=tau*(k+.2)/12
        blade(p,240,540,a,116,25,'#f67349' if k%2 else '#fb9951','#ffe679')
    for r,c in ((72,'#9e3950'),(66,'#461d42'),(57,PEACH),(52,'#a54545')):
        p.dot(240,540,r,c)
    p.poly([(240,485),(360,517),(360,563),(240,595)],'#541b36')
    p.poly([(240,492),(360,521),(360,558),(240,588)],GOLD)
    p.poly([(240,500),(360,522),(360,538),(240,525)],PEACH)
    for k in range(3):
        p.oval(328+12*k,540,9,33-2*k,'#8b3f43')
        p.oval(328+12*k,540,6,30-2*k,PEACH)
    for x,w,h,c in ((240,44,51,'#712538'),(240,36,41,'#ffbc45'),(240,27,32,'#f77747'),
                    (368,15,49,'#a94d44'),(371,13,44,PEACH),(378,10,37,INK),
                    (382,7,27,'#ff9748')):
        p.oval(x,540,w,h,c)
    star(p,240,540,19,24,SUN)
    p.box(382,525,25,30,6,'#a4493b')
    p.box(384,529,23,22,4,'#e08243')


@lru_cache(maxsize=1)
def garden():
    """Gilded dial over a deep violet garden. The sky continues through the tile."""
    y,x=np.ogrid[:2160,:3840]
    radiance=np.exp(-((x-1920)/1290)**2-((y-1080)/936)**2).astype('f')
    haze=np.exp(-((y-1340)/530)**2).astype('f')
    sky=np.stack((21+21*radiance+45*haze,15+14*radiance+13*haze,44+47*radiance+44*haze),2)
    rng=Random(90401)
    p=Paint(Image.fromarray(sky.astype('uint8')))
    for i in range(710):
        x,y=rng.randrange(86,1834),rng.randrange(61,1019)
        if i%17:
            p.dot(x,y,rng.choice((.6,.9,1.5,2.2)),rng.choice(('#997286','#754f83','#7272b3')))
        else:
            w=rng.randint(3,7)
            star(p,x,y,w,1.63*w,'#c28c9b')
    for k,c in enumerate(('#522c60','#361e4f','#241739',INK)):
        pts=[(i*12,718+51*k+56*sin(i*.09+2*k)+36*cos(i*.18-k)+7*rng.random())
             for i in range(161)]
        p.poly([*pts,(1920,1080),(0,1080)],c)
        p.line(pts,'#6a3d61' if k<2 else '#503055',2)
    for r,c,w in ((445,'#81475b',2),(429,GOLD,3),(420,'#9e525f',1),
                  (378,'#aa6364',2),(370,'#623d6a',2)):
        pts=arc(960,540,r,r,0,350)
        p.line([*pts,pts[0]],c,w)
    for k in range(180):
        a=k*tau/180
        h=32 if k%15==0 else (21 if k%5==0 else 9)
        p.line([(960+(414-v)*cos(a),540+(414-v)*sin(a)) for v in (0,h)],
               GOLD if k%5==0 else '#9b5b67',3 if k%5==0 else 1)
        if k%15==0:
            p.dot(960+435*cos(a),540+435*sin(a),4,GOLD)
    for y in (98,982):
        for r,c in ((35,INK),(31,GOLD),(27,PLUM),(19,INK),(13,'#cb68fe')):
            p.dot(960,y,r,c)
    for side in (-1,1):
        def reflect(x):
            return x if side<0 else 1920-x
        # Suspended little stars and arched rails.
        for i in range(4):
            x=reflect(136+93*i)
            y=136+54*(i%3)
            p.line([(x,32),(x,y)],'#bb725a',2)
            p.dot(x,y-17,4,PEACH)
            star(p,x,y+17,15,28,PEACH)
            p.dot(x,y+58,4,GOLD)
        for k in range(3):
            coords=[(reflect(55+k*14+(618-k*36)*(1-cos(pi*t/280))),
                     431-(370-k*15)*sin(pi*t/280)) for t in range(141)]
            p.line(coords,('#81455e','#a26561','#75445b')[k],2)
        for i in range(2):
            stalk=[(reflect(94+527*t/150+83*i),994-335*(t/150)**2+21*i*sin(t*.032))
                   for t in range(151)]
            p.line(stalk,'#216263' if i==0 else '#744c67',4)
            for j in range(10,142,11):
                x,y=stalk[j]
                a=-pi*(.35+j*.0027)
                if side>0:
                    a=-pi-a
                blade(p,x,y,a,75+30*(j%3),18,('#216265','#174156')[j%2],'#418c80')
                blade(p,x,y,(-.1 if side<0 else pi+.1),71+14*(j%4),17,
                      ('#367278','#264966')[j%2],'#519189')
        for j in range(9):
            x=reflect(rng.randrange(75,603))
            y=rng.randrange(787,994)
            for k in range(5):
                a=tau*k/5
                p.poly(arc(x+14*cos(a),y+14*sin(a),14,9,a),'#a5496b')
            p.dot(x,y,7,GOLD)
        for y in (91,989):
            x=reflect(87)
            p.dot(x,y,18,PLUM)
            star(p,x,y,14,19,PEACH)
    for inset,col in ((27,'#835061'),(34,'#d08d67'),(44,'#834c65')):
        p.d.rounded_rectangle([p.xy(inset,inset),p.xy(1920-inset,1080-inset)],
                              radius=120,outline=col,width=4)
    bloom(p)
    return p.im


def panel(p,theta):
    c,s=cos(theta),sin(theta)
    def at(u,v):
        return 960+c*u-s*v,540+s*u+c*v
    mask=Image.new('L',p.im.size)
    q=Paint(mask)
    q.poly([at(-176,-320),at(176,-320),at(176,320),at(-176,320)],159)
    p.im.paste('#085483',(0,0,*p.im.size),mask)
    # Faceted sides, inset bands and cut ends, in slab coordinates.
    for side in (-1,1):
        d=side
        p.poly([at(d*176,-320),at(d*157,-301),at(d*157,301),at(d*176,320)],
               '#2f9cad' if side<0 else '#33799d')
        p.poly([at(-176,d*320),at(176,d*320),at(156,d*299),at(-156,d*299)],
               ('#52a0b2' if side<0 else '#1d657e'))
        p.line([at(-185,d*320),at(185,d*320)],'#0b254a',12)
        p.line([at(-185,d*320),at(185,d*320)],'#da8756',7)
        p.line([at(-144,d*297),at(144,d*297)],'#7ba8c8',2)
        p.line([at(d*154,-293),at(d*154,293)],'#51a1b8',2)
        for i in range(11):
            p.dot(*at((i-5)*11,d*275),2 if i!=5 else 5,'#7ea6c9')
        for x in (-139,139):
            p.dot(*at(x,d*320),10,GOLD)
            p.dot(*at(x,d*320),5,INK)
    for x,y,w,h in [(-109,-176,14,27),(99,168,10,19),(63,201,4,10),(-66,-199,6,11)]:
        star(p,*at(x,y),w,h,'#88aacf')
    for side in (-1,1):
        for k in (0,1):
            v=side*(245-36*k)
            p.poly([at(-145,v),at(145,v-157*side),at(145,v-(133+17*k)*side),
                    at(-145,v+(24-17*k)*side)],'#385e91')
    return at


def moth(p,t,cy):
    """Two mirrored wing pairs fold about the flight axis, reaching for the rose spark."""
    h=.82+.16*cos(6*t)+.025*sin(12*t)
    x0=1666+7*sin(2*t)
    y0=cy+5*sin(3*t)
    for sign in (-1,1):
        def at(x,y):
            return x0+x, y0+sign*(y*h+.11*x)
        for j in range(2):
            bend=[(45,-3),(134,9),(171,77),(155,137),(86,110)] if j==0 else [
                (-11,4),(-84,180),(-43,244),(35,187),(92,132),(142,47),(65,10)]
            for k in range(4):
                bend=[z for i,pt in enumerate(bend) for z in
                      ((.76*pt[0]+.24*bend[(i+1)%len(bend)][0],
                        .76*pt[1]+.24*bend[(i+1)%len(bend)][1]),
                       (.24*pt[0]+.76*bend[(i+1)%len(bend)][0],
                        .24*pt[1]+.76*bend[(i+1)%len(bend)][1]))]
            for scale,c in ((1.1,INK),(1.04,'#ffe8a1'),(1,'#299993' if j==0 else '#51d4b5'),
                            (.85,'#368e98' if j==0 else '#218987')):
                p.poly([at(45+scale*(x-45),scale*y) for x,y in bend],c)
            for dx,dy in ((-34,192),(38,147),(96,88)) if j==1 else ((134,89),(144,45)):
                p.line([at(29,8),at(dx,dy)],'#8ae3bf',3)
            u,v,r=((-8,126,32) if j==1 else (119,57,21))
            for n,c in ((1.15,'#e9df9e'),(1,PLUM),(.7,'#fc8964'),(.48,INK)):
                p.dot(*at(u,v),r*n,c)
            p.dot(*at(u-4,v+4),r*.19,SUN)
            if j==1:
                for i in range(4):
                    p.dot(*at(32+i*14,138-i*15),5,'#ffd977')
        p.line([at(-9-71*i/30,14+68*sin(i*pi/44)) for i in range(31)],PEACH,3)
        p.dot(*at(-80,71),6,SUN)
    p.oval(x0+55,y0,84,21,INK)
    p.oval(x0+54,y0,78,15,'#b15850')
    for k in range(6):
        p.oval(x0+30+17*k,y0,5,16-k,PEACH)
    p.dot(x0-12,y0,25,INK)
    p.dot(x0-12,y0,19,PEACH)
    p.dot(x0-18,y0-3,11,INK)
    p.dot(x0-22,y0-6,4,SUN)
    p.line([(x0-32,y0+8),(1587,cy+16),(1562,cy)],GOLD,3)
    for r,c in [(37,'#84234e'),(31,'#de5245'),(22,'#ff9559')]:
        p.dot(1542,cy,r,c)
    star(p,1542,cy,21,34,'#fffca1')


def path(f,b,opposite=False):
    """A positive normal points down the screen. Draw one continuous piecewise path."""
    theta=radians(b['swing_deg'])*sin(f*tau/240)
    beta=asin(sin(theta)/b['index_ratio'])
    half=b['thickness_px']/2
    delta=2*half*(sin(theta)-cos(theta)*tan(beta))
    if opposite:
        delta=-delta
    return theta,(408,540),(960-half/cos(theta),540),(
        960+(half-delta*sin(theta))/cos(theta),540+delta),(1512,540+delta)


def ribbon(p,a,b,ink):
    dx,dy=b[0]-a[0],b[1]-a[1]
    phi=atan2(dy,dx)
    u,v=-sin(phi)*7,cos(phi)*7
    p.poly([(x+k*u,y+k*v) for x,y,k in [(*a,1),(*b,1),(*b,-1),(*a,-1)]],ink)


def draw(f,b,opposite=False):
    t=tau*f/b['frames']
    theta,start,first,last,finish=path(f,b,opposite)
    p=Paint(garden().copy())
    at=panel(p,theta)
    moth(p,t,finish[1])
    for side in (-1,1):
        for i in range(6):
            x=960+side*(473+i*27)+11*cos(2*t+i)
            y=272+39*sin(2*t+i*.9)+72*cos(i)
            r=4+3*sin(i+3*t)
            star(p,x,y,r,1.6*r,PEACH)
    # Bloom the light before adding the sharp silkscreen inks.
    glow=Image.new('L',(480,270))
    ImageDraw.Draw(glow).line([(round(x/4),round(y/4)) for x,y in
                               (start,first,last,finish)],fill=145,width=10)
    glow=glow.filter(ImageFilter.GaussianBlur(6)).resize(p.im.size,Image.Resampling.BILINEAR)
    p.im.paste('#ff7668',(0,0,*p.im.size),glow)
    for a,z,ink in ((start,first,'#ffcf23'),(first,last,'#fffbe0'),(last,finish,'#ff447c')):
        ribbon(p,a,z,ink)
    for side in (-1,1):
        ribbon(p,at(side*176,-320),at(side*176,320),'#39ffe9')
    return p.finish()
