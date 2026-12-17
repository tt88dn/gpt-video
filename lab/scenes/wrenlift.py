"""A cloisonne wren, a luminous eccentric shoulder and a sliding blue index."""
from functools import lru_cache
from math import cos, sin, sqrt, tau
from random import Random

import numpy as np
from PIL import Image

from lab.paint import Paint, arc

NIGHT='#0e2730'
DEEP='#09202a'
GOLD='#ea9d4a'
CREAM='#ffe194'
BARK='#875138'
JADE='#228b7d'
RUST='#b8403a'


def spark(p,x,y,w,h,c):
    p.poly([(x+w*cos(i*tau/8)*(.28 if i%2 else 1),
             y+h*sin(i*tau/8)*(.28 if i%2 else 1)) for i in range(8)],c)


def leaf(p,x,y,w,h,a,fill):
    c,s=cos(a),sin(a)
    def at(u,v):
        return x+h*u*c-w*v*s,y+h*u*s+w*v*c
    p.poly([at(i/20,d*sin(i*tau/40)**.86) for d in (-1,1)
            for i in (range(21) if d==-1 else range(20,-1,-1))],fill)
    p.line([at(0,0),at(.8,0)],'#134b4a',2)


@lru_cache(maxsize=1)
def stage():
    """Raised botanical inlay and a pair of inset rails around a dark lacquer well."""
    y,x=np.ogrid[:2160,:3840]
    light=np.exp(-((x-1920)/1820)**2-((y-970)/1280)**2)
    im=Image.fromarray(np.uint8(np.stack((6+19*light,22+49*light,34+41*light),axis=2)))
    p=Paint(im)
    for w,h,r,c in ((935,517,62,'#15434a'),(931,513,59,DEEP),(917,499,54,'#bb7138'),
                    (914,496,52,DEEP),(905,487,48,'#174448'),(900,482,46,DEEP)):
        p.box(960-w,540-h,2*w,2*h,r,c)
    for s in (-1,1):
        for k in range(3):
            x=960+s*(621+61*k)
            p.line([(x,63),(x,162+56*k)],'#9b764a',2)
            p.dot(x,164+56*k,6,GOLD)
            spark(p,x,204+56*k,17-k*3,31-k*4,CREAM)
        # A border of leaves on carved, sweeping stems.
        rng=Random(751)
        for j in range(53):
            x=960+s*rng.randrange(395,866)
            y=rng.randrange(110,973)
            p.dot(x,y,rng.choice((1.5,2.5,3.5)),rng.choice(('#50786b','#806443',GOLD)))
        for k in (0,1):
            stem=[(960+s*(442+365*i/100+35*k*sin(i*tau/100)),
                   956-626*(i/100)**(2.6-k*.82)+k*64*sin(i*tau/190)) for i in range(101)]
            p.line(stem,('#216b61','#bc874b')[k],6-k*3)
            for i in range(12,94,11):
                x,y=stem[i]
                ang=-1.05+i*.012
                if k==1:
                    ang=.17-i*.011
                if s<0:
                    ang=tau/2-ang
                leaf(p,x,y,25-k*7,119-12*k,ang,('#1a645c','#338772')[k])
                if i%3==1:
                    p.dot(x-s*8,y,9,RUST)
                    p.dot(x-s*9,y-2,5,'#fc7150')
        for j in range(2):
            x,y=960+s*(553+j*132),575-j*151
            tie=min(stem,key=lambda z: abs(z[1]-y-183))
            p.line([(x,y),(x+s*20,y+121),tie],'#26645a',6)
            leaf(p,x+s*14,y+107,21,75,3.78 if s>0 else -.64,'#33756b')
            for i in range(8):
                a=i*tau/8
                p.poly(arc(x+46*cos(a),y+46*sin(a),32,13,a),
                       ('#a84236','#e25d43')[i%2])
            p.dot(x,y,28,BARK)
            p.dot(x,y,20,GOLD)
            spark(p,x,y,13,13,CREAM)
        for j in range(3):
            x=960+s*(543+44*j)
            spark(p,x,276-18*j,6,11,GOLD)
        # The central well hides no part of the working face.
        for offset,c in ((369,'#2e6e65'),(363,'#0d2931'),(345,'#b97c40'),(341,DEEP)):
            x=960+s*offset
            p.line([(x,103),(x,976)],c,3)
        x=960+s*355
        for y in (114,359,720,963):
            p.dot(x,y,24,BARK)
            p.dot(x,y,20,CREAM)
            p.dot(x,y,16,DEEP)
            if y==720:
                p.dot(x,y,12,'#ef55ff')
            else:
                spark(p,x,y,9,12,GOLD)
        for y in (205,287,441,855):
            p.dot(x,y,4,GOLD)
        for j in range(13):
            x=960+s*(74+19*j)
            p.dot(x,996,4 if j%3==0 else 2,GOLD)
    p.box(648,67,624,914,62,NIGHT)
    for r,c in ((26,BARK),(22,CREAM),(17,DEEP),(12,'#ef55ff')):
        p.dot(960,996,r,c)
    for s in (-1,1):
        for x,y,r in ((684,277,9),(1237,389,10),(699,153,13),(1175,101,11)):
            if s>0:
                x,y=1920-x,y+26
            spark(p,x,y,r,r*1.6,'#347068')
    return im


def wren(p,theta):
    """Bird and grille in follower coordinates. Only the hinged wing rocks."""
    for x in (-54,41):
        p.line([(x,-185),(x-10,-130),(x+14,-117)],BARK,15)
        p.line([(x,-185),(x-10,-130),(x+14,-117)],GOLD,8)
        p.line([(x-18,-116),(x+27,-116)],CREAM,8)
    for x,y,a,c in ((-200,-287,.6,RUST),(-219,-263,.4,'#f27748'),(-222,-236,.24,'#ffb84c')):
        p.poly(arc(x+62,y+31,106,18,a),DEEP)
        p.poly(arc(x+62,y+31,101,14,a),c)
        p.dot(x+62-76*cos(a),y+31-76*sin(a),6,CREAM)
    p.oval(-3,-233,161,99,DEEP)
    p.oval(-3,-233,155,93,'#cc4839')
    p.oval(17,-226,133,85,'#ff7a42')
    p.oval(49,-210,94,63,'#ffc15e')
    p.oval(65,-212,76,52,'#ffdf8b')
    for i in range(5):
        p.oval(53+14*i,-180-3*i,4,7,'#e5a34b')
    for i in range(3):
        a=-1.9-.37*i
        p.poly(arc(92+84*cos(a),-283+84*sin(a),31,10,a),('#ffc965','#f36b43',RUST)[i])
    p.poly([(140,-316),(223,-281),(141,-277)],GOLD)
    p.poly([(139,-274),(213,-278),(140,-252)],'#d46139')
    for x,y,r,c in ((87,-287,88,DEEP),(87,-287,83,'#d94339'),(97,-284,73,'#fb6840'),
                    (113,-293,51,CREAM),(122,-296,27,BARK),(122,-296,23,DEEP),
                    (129,-304,8,'#fffbe1'),(104,-227,12,'#eb5835')):
        p.dot(x,y,r,c)
    p.line([(75,-325),(54,-314),(37,-311)],'#ffd980',5)
    a=.24*sin(2*theta)
    def wing(x,y):
        return -33+x*cos(a)-y*sin(a),-235+x*sin(a)+y*cos(a)
    p.poly([wing(x,y) for x,y in ((31,29),(-33,39),(-140,-34),(-31,-60),(7,-45))],DEEP)
    for i,c in enumerate(('#1d635c','#2a9782','#48b49b')):
        x,y=wing(-52,17-i*22)
        p.poly(arc(x,y,79-i*7,19,.32+a),c)
        u,v=wing(-103+i*9,-i*22)
        p.dot(u,v,4,CREAM)
    for r,c in ((49,DEEP),(44,GOLD),(39,JADE),(26,'#17534d'),(19,CREAM),(12,BARK)):
        p.dot(-33,-235,r,c)
    spark(p,-33,-235,8,8,GOLD)
    # Two turned ends and a dark slide carry a bright blue cursor.
    for x in (-184,184):
        p.dot(x,-103,18,BARK)
        p.dot(x,-103,13,GOLD)
        p.dot(x,-103,7,CREAM)
    p.box(-180,-114,360,20,9,BARK)
    p.box(-178,-114,356,9,4,GOLD)
    p.box(-158,-98,316,54,16,'#915533')
    p.box(-155,-96,310,46,14,'#ef9b44')
    p.box(-150,-91,300,37,12,DEEP)
    for i in range(-6,7):
        p.line([(i*22,-89),(i*22,-84 if i%3 else -80)],'#e2a45e',2)
    p.box(-13,-49,26,34,3,'#815335')
    p.box(-6,-49,12,34,2,'#93653d')


def rotor(p,a):
    """Engraved double-ended rotor. A rose stone marks only one end."""
    c,s=cos(a),sin(a)
    def turn(x,y):
        return x*c-y*s,x*s+y*c
    for w,h,fill in ((237,129,'#084149'),(222,114,'#408d74'),(219,111,'#10333f'),
                     (206,98,'#337566'),(202,94,'#122b37')):
        p.poly(arc(0,0,w,h,a,260),fill)
    for i in range(44):
        t=tau*i/44
        p.dot(*turn(213*cos(t),104*sin(t)),3,'#65ac85')
    for side in (-1,1):
        for i in range(-2,3):
            t=.66*i
            start=turn(side*(131+18*cos(t)),56*sin(t))
            p.poly(arc(*start,39-5*abs(i),7,a+.39*i*side),'#258777')
        for i in (-1,1):
            p.line([turn(side*40,30*i),turn(side*75,60*i),turn(side*118,60*i)],
                   '#916740',4)
            p.dot(*turn(side*119,i*60),7,'#915f39')
        x,y=turn(side*96,0)
        for r,k in ((29,'#7c5039'),(26,'#bb873c'),(21,DEEP),(15,'#f02a99' if side==1 else '#3b8c73')):
            p.dot(x,y,r,k)
    for i in range(16):
        t=tau*i/16+a
        p.line([(48*cos(t),48*sin(t)),(58*cos(t),58*sin(t))],'#996435',6)
    for r,col in ((46,'#986238'),(41,'#c8934c'),(33,'#553f32'),(27,DEEP),(17,'#ffba1d')):
        p.dot(0,0,r,col)


def placement(f,b,control=False):
    """Parametric top of the rotated oval, clamped to the physical tip."""
    t=tau*f/b['frames']
    a,d=b['semiaxes']
    s,c=sin(t),cos(t)
    k=sqrt((a*s)**2+(d*c)**2)
    x=(d*d-a*a)*s*c/k
    half=136 if b['follower']=='flat' else 12
    x=max(-half,min(half,x))
    # For a finite probe the shoulder can lie outside the face. Use the upper root.
    q=0 if control else x
    w=(a*c)**2+(d*s)**2
    h=(a*d*sqrt(w-q*q)-(a*a-d*d)*s*c*q)/w
    return t,half,x,h


_GRID=np.mgrid[-278:246,-246:246].astype('f')+.5


def draw(f,b,*,centre_only=False):
    a,half,x,h=placement(f,b,centre_only)
    im=stage().crop((1300,134,2540,1962))
    rotor(Paint(im,(310,653)),a)
    p=Paint(im,(310,653-h))
    wren(p,a)
    p.dot(x,-70,14,'#193645')
    p.dot(x,-70,11,'#4172ff')
    out=backdrop().copy()
    out.paste(im.resize((620,914),Image.Resampling.LANCZOS),(650,67))
    # Orthogonal inks: the mint edge survives even a red shoe cutting into it.
    y0=720-h
    dy,dx=_GRID
    u=dx*cos(a)+dy*sin(a)
    v=dy*cos(a)-dx*sin(a)
    scale=np.sqrt((u/240)**2+(v/132)**2)
    dist=(1-scale)*np.hypot(u,v)/np.maximum(.001,scale)
    edge=np.clip(dist+.5,0,1)*np.clip(11.5-dist,0,1)
    tile=np.asarray(out.crop((714,442,1206,966))).astype('f')
    tile+=edge[:,:,None]*(np.array([25,244,192],'f')-tile)
    strip=np.clip(y0-np.arange(442,966),0,1)*np.clip(np.arange(442,966)+19-y0,0,1)
    band=tile[:,246-half:246+half]
    band+=strip[:,None,None]*(np.array([251,77,54],'f')-band)
    band[:,:,1:]+=((strip[:,None]*edge[:,246-half:246+half])[:,:,None]*
                   np.array([167,138],'f'))
    out.paste(Image.fromarray(np.uint8(np.rint(tile))),(714,442))
    return out


@lru_cache(maxsize=1)
def backdrop():
    return stage().resize((1920,1080),Image.Resampling.LANCZOS)
