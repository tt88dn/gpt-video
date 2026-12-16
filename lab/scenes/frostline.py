"""Frostline: two mittened skaters stitching a double loop in a frozen lake."""
from functools import lru_cache
from math import atan, atan2, cos, pi, sin, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def ribbon(f, lane, stagger):
    t = f - 119.5
    a = .016*t + .54*atan(t/9)
    h = round(138*sin(2*a))
    offset = stagger//2 + round(88*(1-cos(a)))
    return 960 + lane*round(640*sin(a)), 540 + h - lane*offset


def star(d,x,y,r,colour,n=4):
    d.polygon([(x+r*cos(i*pi/n)*(.29 if i%2 else 1),
                y+r*sin(i*pi/n)*(.29 if i%2 else 1)) for i in range(2*n)],colour)


def spruce(d,x,y,r,a,seed):
    # Overlapping, offset rosettes of branches seen from above.
    def ray(t,s):
        return x + r*s*cos(t+a), y + r*s*sin(t+a)
    d.ellipse((x-r,y-.86*r,x+r,y+1.14*r),'#08283a')
    for tier,(l,b,c) in enumerate(((1,'#0f4655','#1a6873'),(.74,'#1d5c70','#4199a0'),
                                    (.49,'#378798','#a5d6d3'),(.26,'#bddfdb','#eff6dc'))):
        for i in range(10):
            t = tau*i/10 + tier*.26
            q = l*seed.uniform(.8,1.05)
            d.polygon([ray(t-.35,.35*l),ray(t,q),ray(t+.35,.35*l), (x,y)],b)
            d.polygon([ray(t-.27,.38*l),ray(t,q),ray(t,.32*l)],c)
    d.ellipse((x-2,y-2,x+2,y+2),'#ffffdb')


@lru_cache(maxsize=1)
def lake():
    rng = Random(192)
    y,x = np.ogrid[:1080,:1920]
    u,v = (x-960)/900, (y-540)/485
    r = u**2+v**2
    surf = 24*np.exp(-1.8*r) + 12*np.cos(2*u-2*v)
    lights = 25*np.exp(-((v + .21*np.sin(4*u)+.30)/.31)**2)
    haze = 12*np.exp(-((v-.69+.24*np.cos(5*u))/.21)**2)
    grain = np.random.default_rng(8).normal(0,1.9,r.shape)
    im = Image.fromarray(np.uint8(np.stack([14+.32*surf+haze,43+surf+lights,73+surf+haze+.65*lights],
                                           axis=2)+grain[:,:,None]))
    d = ImageDraw.Draw(im)
    for _ in range(1500):
        a,b = rng.randrange(1920),rng.randrange(1080)
        z = rng.choice([1,1,1,2,3])
        colour = rng.choice(['#266083','#407b91','#3c7585','#6ca2af'])
        d.ellipse((a-z,b-z,a+z,b+z),colour)
    for _ in range(82):
        a,b=rng.randrange(1920),rng.randrange(1080)
        z=rng.randrange(110,440)
        d.arc((a-z,b-z,a+z,b+z),rng.randrange(140,185),rng.randrange(186,290),'#29607d')
    for i in range(18):
        t = i*tau/18
        for offset in (-1,1):
            pts = []
            for j in range(60):
                q = j/59
                a = t + offset*.115*sin(pi*q)
                pts.append((960+(45+183*q)*cos(a),540+(45+183*q)*sin(a)))
            d.line(pts,'#357a8d',2)
        star(d,960+241*cos(t),540+241*sin(t),5,'#6497a7')
    for radius in (22,106,249,257):
        d.ellipse((960-radius,540-radius,960+radius,540+radius),outline='#427e92',width=2)
    for _ in range(156):
        star(d,rng.randrange(1920),rng.randrange(1080),rng.randrange(3,9),'#a2d9da')
    # A lake with two curling foreshore lines; all branches stay out of the lane.
    for side in (-1,1):
        def shoreline(x):
            return 63+24*cos(x/130)+13*sin(x/72)+132*(abs(x-960)/960)**8
        def pos(z):
            return z if side == 1 else 1080-z
        for dy,col in ((34,'#36798e'),(29,'#1c4862'),(13,'#629ead'),
                       (10,'#93d5d3'),(0,'#daefe2'),(-9,'#538d99'),(-16,'#163d50')):
            line=[(x,pos(shoreline(x)+dy)) for x in range(0,1921,6)]
            d.polygon([(0,pos(0)),*line,(1920,pos(0))],col)
        for i in range(56):
            x = rng.randint(0,1919)
            y = pos(rng.uniform(-27,shoreline(x)-32))
            spruce(d,x,y,rng.randrange(24,65),rng.random(),rng)
    for x in (0,1920):
        for y in range(80,1050,43):
            a=rng.uniform(18,78)
            spruce(d,x+a*(1 if not x else -1),y, rng.randint(40,95),rng.random(),rng)
    glow = Image.new('RGB',im.size)
    g = ImageDraw.Draw(glow)
    lights=[]
    for x in range(100,1821,160):
        for y in (78,1002):
            y += round(14*sin(x/89))
            g.ellipse((x-18,y-18,x+18,y+18),(150,82,15))
            lights.append((x,y))
    im = Image.fromarray(np.uint8(np.minimum(255, np.array(im,dtype='i2')+
                         np.asarray(glow.filter(ImageFilter.GaussianBlur(13))))))
    d=ImageDraw.Draw(im)
    for x,y in lights:
        star(d,x,y,24,'#f8bd64',6)
        d.ellipse((x-7,y-7,x+7,y+7),'#fff7c9')
    # Four amethyst ice inlays are the reference for the overhead plane.
    for x in (244,1676):
        for y in (166,914):
            for s,c in ((27,'#123254'),(24,'#8fb8d2'),(20,'#202850'),(15,'#c654ff')):
                d.polygon([(x-s,y),(x,y-s),(x+s,y),(x,y+s)],c)
            for j in range(4):
                a = tau*j/4
                star(d,x+37*cos(a),y+37*sin(a),6,'#ffdc97')
    return im


@lru_cache(maxsize=360)
def coat(lane, angle):
    s = 4
    im = Image.new('RGBA',(80*s,80*s))
    d = ImageDraw.Draw(im)
    def disk(x,y,rx,ry,c):
        d.ellipse(((x-rx+40)*s,(y-ry+40)*s,(x+rx+40)*s-1,(y+ry+40)*s-1),c)
    ring,body,hat = (('#ff3944','#b63044','#ffbc13') if lane==1
                     else ('#3dffbd','#0e7e91','#5651fe'))
    ink,cream = '#121c3c','#fff0c6'
    disk(0,0,35,35,ring)
    disk(0,0,28,28,ink)
    skater = Image.new('RGBA',im.size)
    d = ImageDraw.Draw(skater)
    for k in (-1,1):
        disk(-14,8*k,8,4,cream)
        disk(-12,8*k,7,3,'#596790')
        disk(0,14*k,6,9,body)
        disk(0,21*k,4,4,cream)
    disk(-3,0,15,16,body)
    disk(9,0,8,11,cream)
    for k in (-1,1):
        disk(13,k*5,2,2,ink)
    disk(0,0,12,12,ink)
    disk(0,0,10,10,hat)
    im.alpha_composite(skater.rotate(angle,Image.Resampling.BICUBIC))
    return im.resize((80,80),Image.Resampling.LANCZOS)


def paint(f,b,nudge=0):
    stagger = b['stagger_px']
    im = lake().copy()
    d = ImageDraw.Draw(im)
    actors=[]
    for lane in (1,-1):
        points = [ribbon(j,lane,stagger) for j in range(f-64,f+1)]
        outer,inner = (('#bf695e','#ffbb87') if lane==1 else ('#3a99a7','#b6f5ec'))
        for i,((x,y),(u,v)) in enumerate(zip(points,points[1:])):
            if i<12 and (f-i)%3: continue
            d.line((x,y,u,v),outer,1+i//10)
            if i>=16:
                d.line((x,y,u,v),inner,1+i//27)
            if (f-i)%7==0:
                star(d,x,y,3+i//10,inner)
        # Orient by the smooth design tangent, not the quantised raster velocity.
        t = f-119.5
        q = .016*t+.54*atan(t/9)
        a = round(-atan2(276*cos(2*q)-lane*88*sin(q),lane*640*cos(q))*180/pi)
        actors.append((u,v+lane*nudge,coat(lane,a)))
    for x,y,icon in actors:
        im.paste(icon,(x-40,y-40),icon)
    return im


def draw(f,b):
    return paint(f,b)
