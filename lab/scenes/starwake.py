"""Starwake: a pair of pocket skies, lit by opposing comets."""
from functools import lru_cache
from math import cos, sin, tau
from random import Random

from PIL import Image, ImageDraw

INK, BRASS, BURNISH = '#091328', '#e3a156', '#754547'
GLOWS = [('#fb6c42','#b13460','#5c2153'),('#35dfd8','#0a959f','#184672')]


def orbit(k,f):
    """Use even anchors so lossless laboratory edits respect 4:2:0 cells."""
    angle = -tau/4 + (1 if k==0 else -1)*tau*(f-120)/(240,276)[k]
    return 500+920*k+2*round(158*cos(angle)),540+2*round(158*sin(angle))


def burst(d,x,y,r,c,tips=4,inner=.28,phase=0):
    pts = []
    for i in range(tips*2):
        a = phase+tau*i/(2*tips)
        w = r*(1 if not i%2 else inner)
        pts.append((x+w*cos(a),y+w*sin(a)))
    d.polygon(pts,c)


def disc(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r-1,y+r-1),c)


@lru_cache(maxsize=1)
def almanac():
    s = 2
    page = Image.new('RGB',(1920*s,1080*s),INK)
    d = ImageDraw.Draw(page)
    rng = Random(2703)
    for j,c in enumerate([BRASS,BURNISH,BURNISH]):
        m = (35,44,59)[j]*s
        d.rounded_rectangle((m,m,1920*s-m,1080*s-m),48*s,outline=c,width=3)
    for i in range(1600):
        x,y = rng.randint(62,1858)*s,rng.randint(62,1018)*s
        disc(d,x,y,rng.choice([2,2,3,4]),rng.choice(['#194369',BURNISH,'#a4624a']))
    # Brass corner ornaments and the folding spine.
    for x in (123,960,1797):
        for y in (124,956):
            for r,c in [(66,BURNISH),(63,INK),(53,BRASS),(50,INK)]:
                disc(d,x*s,y*s,r*s,c)
            burst(d,x*s,y*s,74*s,BRASS,4,.14)
            burst(d,x*s,y*s,45*s,BRASS,4,.22,tau/8)
            disc(d,x*s,y*s,13*s,INK)
            disc(d,x*s,y*s,8*s,'#ffe090')
    for y in range(260,850,70):
        burst(d,960*s,y*s,22*s,BRASS,4,.36)
    for k in (0,1):
        x,y = (500+920*k)*s,540*s
        light,mid,low = GLOWS[k]
        def point(r,a):
            return x+s*r*cos(a),y+s*r*sin(a)
        def ring(r,c,w):
            d.ellipse((x-r*s,y-r*s,x+r*s,y+r*s),outline=c,width=w*s)
        for r,c in [(444,BURNISH),(441,INK),(435,BRASS),(430,INK),(411,low),(406,INK),
                    (394,'#111e38'),(362,'#09132a'),(195,low),(191,INK)]:
            disc(d,x,y,r*s,c)
        for r,c in [(372,BURNISH),(355,'#374364'),(316,'#253b60'),(277,'#374364'),
                    (255,BURNISH),(206,BRASS),(179,BURNISH),(144,mid)]:
            ring(r,c,1)
        for j in range(144):
            a = tau*j/144
            d.line([point(414,a),point(403 if j%6 else 384,a)],BRASS,3*s if not j%6 else s)
            if not j%6:
                burst(d,*point(422,a),11*s,BRASS,4,.38,a)
            d.line([point(210,a),point(237 if j%3==0 else 221,a)],mid,s)
            if not j%12:
                burst(d,*point(255,a),18*s,BRASS,4,.25,a)
                d.line([point(241,a),point(352,a)],'#313451',s)
        for j in range(260):
            a = rng.uniform(0,tau)
            r = rng.choice([rng.randint(226,275),rng.randint(350,383)])
            burst(d,*point(r,a),rng.randint(3,10)*s,rng.choice([mid,BRASS,light]),4,.25)
        if k==0:
            # Alternating curved rays, eclipsed by the sun face.
            for j in range(32):
                a = tau*j/32
                d.polygon([point(r,a+u) for r,u in [(92,-.06),(124,.035),
                          (176 if j%2 else 142,.11),(124,.13),(92,.112)]],light if j%2 else BRASS)
            for r,c in [(113,low),(105,BRASS),(99,mid),(94,'#ffbc56')]:
                disc(d,x,y,r*s,c)
            for u in (-36,36):
                d.arc((x+(u-19)*s,y-27*s,x+(u+19)*s,y-1*s),0,180,INK,5*s)
                disc(d,x+u*s,y+12*s,9*s,light)
            d.line([(x,y-14*s),(x-7*s,y+11*s),(x+2*s,y+11*s)],BURNISH,3*s)
            d.arc((x-26*s,y+11*s,x+26*s,y+47*s),10,170,INK,4*s)
        else:
            disc(d,x,y,126*s,light)
            disc(d,x+46*s,y-29*s,112*s,INK)
            for u,v,r in [(54,1,58),(4,-51,17),(101,-76,24)]:
                burst(d,x+u*s,y+v*s,r*s,BRASS,4,.28)
            for u,v,r in [(-84,-20,14),(-69,50,19),(-42,84,9),(-96,11,6),(7,99,11)]:
                disc(d,x+u*s,y+v*s,r*s,mid)
        for a in (0,tau/4,tau/2,3*tau/4):
            for r,c in [(19,BRASS),(16,INK),(10,mid),(5,light)]:
                disc(d,*point(437,a),r*s,c)
    return page.resize((1920,1080),Image.Resampling.LANCZOS)


def draw(frame,b):
    out = almanac().copy()
    d = ImageDraw.Draw(out)
    step = 12 if b['afterglow']=='short' else 16
    for k,(light,mid,low) in enumerate(GLOWS):
        # Narrow the double filament towards its oldest visible trace.
        depth = min(frame,3*step+9)
        if depth:
            for width,paint in [(23,low),(12,mid),(3,light)]:
                edge = []
                for sign in (-1,1):
                    for j in (range(depth+1) if sign==1 else range(depth,-1,-1)):
                        a = -tau/4+(1 if k==0 else -1)*tau*(frame-j-120)/(240,276)[k]
                        r = 316+sign*(1+width*(1-j/(3*step+9)))
                        edge.append((500+k*920+r*cos(a),540+r*sin(a)))
                d.polygon(edge,paint)
        for age,tone in enumerate([208,154,100],start=1):
            if frame>=age*step:
                x,y = orbit(k,frame-age*step)
                burst(d,x,y,35,mid,8,.46)
                for r,c in [(29,light),(26,low),(23,INK)]:
                    disc(d,x,y,r,c)
                for j in range(28):
                    w = max(4,14-min(j,27-j))
                    d.line((x-w,y+j-14,x+w-1,y+j-14),(tone,)*3)
        x,y = orbit(k,frame)
        burst(d,x,y,62,mid,8,.53,frame*tau/120)
        burst(d,x,y,61,light,4,.45,-frame*tau/160)
        for r,c in [(36,light),(31,'#ffd570' if k==0 else '#6bb9fe'),(25,INK),(18,'white')]:
            disc(d,x,y,r,c)
    return out
