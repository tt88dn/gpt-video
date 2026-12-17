"""A painted owl, two lantern beetles and a pendant that changes its mind."""
from functools import lru_cache
from math import sin, cos, pi
from random import Random

import numpy as np
from PIL import Image, ImageDraw

SKY, INK, CLOTH, PEACH, GILT = '#223456','#291e3a','#ce4559','#ff9971','#ffc078'
HONEY, MINT = '#ffea08','#0df5c4'
SCALE = 2


def oval(d,x,y,rx,ry,c):
    d.ellipse((round(x-rx),round(y-ry),round(x+rx),round(y+ry)),c)


def dot(d,x,y,r,c):
    oval(d,x,y,r,r,c)


def spark(d,x,y,r,c,bank=0):
    d.polygon([(x+r*cos(bank+i*pi/4)*(.26 if i%2 else .82),
                y+r*sin(bank+i*pi/4)*(.26 if i%2 else 1.24)) for i in range(8)],c)


def leaf(d,x,y,a,l,w,c):
    p=[(x+cos(a)*l*cos(t)-sin(a)*w*sin(t),y+sin(a)*l*cos(t)+cos(a)*w*sin(t))
       for t in np.linspace(0,2*pi,27)]
    d.polygon(p,c)


@lru_cache(maxsize=1)
def forest():
    rng=Random(52)
    y,x=np.ogrid[:1080,:1920]
    haze=np.exp(-((x-980)/910)**2-((y-720)/550)**2)
    wash=np.stack([22+45*haze,24+103*haze,58+101*haze],axis=2)
    wash+=np.random.default_rng(31).normal(0,1.3,(1080,1920,1))
    im=Image.fromarray(np.uint8(wash.clip(0,255)))
    d=ImageDraw.Draw(im)
    for i in range(270):
        u,v=rng.randrange(1920),rng.randrange(820)
        c=rng.choice(['#7ca1ac','#91a7ba','#e6b893','#525c83'])
        if i%6==0:
            spark(d,u,v,rng.uniform(4,11),c)
        else:
            dot(d,u,v,rng.randrange(1,3),c)
    for side in (-1,1):
        # Boughs in three depths frame a dark paper stage.
        for j in range(3):
            col=['#314972','#263757','#1d2949'][j]
            trunk=960+side*(570+168*j)
            y0=700-j*42
            d.polygon([(trunk+side*80,1080),(trunk-side*33,1080),
                       (trunk+side*92,y0),(trunk+side*183,0),(trunk+side*221,0)],col)
            for h in range(4):
                x=trunk+side*(182-32*h)
                v=60+210*h
                d.line((x+side*28,v+100,x-side*130,v-108),col,18)
                for m in range(6):
                    xx=x-side*(m*28-12)
                    yy=v+65-m*34
                    for k in (-1,1):
                        leaf(d,xx+side*k*23,yy-k*11,side*(.2+k*.59),49,14,col)
        for j in range(18):
            x=960+side*(315+j*35)
            h=rng.randrange(80,270)
            c=rng.choice(['#202a46','#17233c','#213652'])
            d.line((x,1080,x+side*31,1080-h),c,5)
            for k in range(6):
                leaf(d,x+side*30*k/5+32*(-1)**k,1060-(h-24)*k/5,(-1)**(k+1)*.7,
                     52,17,'#235364' if k%3 and j%2 else c)
            if j%3==0:
                for k in range(5):
                    a=k*2*pi/5
                    leaf(d,x+side*32+11*cos(a),1080-h+11*sin(a),a,13,8,'#b75566')
                dot(d,x+side*32,1080-h,6,'#ffbf85')
    # Crescent and a sprinkling of cut tin stars.
    for r,c in [(100,'#383459'),(87,'#5e4866'),(74,'#f8be80'),(68,'#ffe6bd')]:
        dot(d,940,113,r,c)
    dot(d,964,93,59,'#303353')
    spark(d,976,106,18,'#ffd797')
    for x,y,r in [(792,108,10),(840,158,6),(1082,62,13),(1007,158,5),(888,230,9)]:
        spark(d,x,y,r,GILT)
    return im


@lru_cache(maxsize=1)
def mask():
    """Build the face on a flat card. All coordinates are in its own paint space."""
    scale=SCALE
    im=Image.new('RGBA',(900*scale,760*scale))
    pen=ImageDraw.Draw(im)
    def p(x,y):
        return ((450+x)*scale,(380+y)*scale)
    def ellipse(x,y,r,s,c):
        oval(pen,*p(x,y),r*scale,s*scale,c)
    def circ(x,y,r,c):
        ellipse(x,y,r,r,c)
    def petal(x,y,a,l,w,c):
        leaf(pen,*p(x,y),a,l*scale,w*scale,c)
    def trace(pts,col,w):
        pen.line([p(x,y) for x,y in pts],fill=col,width=w*scale,joint='curve')
    for side in (-1,1):
        for inset,col in [(0,INK),(9,'#784050'),(16,GILT),(22,CLOTH)]:
            pen.polygon([p(side*x,y) for x,y in [(66,-157),(235,-243+inset),
                         (344-inset,-333+2*inset),(357-inset,-97),(254,-55)]],col)
        for i in range(3):
            petal(side*(277+17*i),-222,side*(-1.08-.18*i),37+i*5,10,'#e88065')
    for rx,ry,c in [(385,294,INK),(378,286,'#7a3849'),(376,273,GILT),(369,266,CLOTH),
                    (358,256,'#ac3852'),(348,245,'#df5760')]:
        ellipse(0,4,rx,ry,c)
    for i in range(104):
        t=i*2*pi/104
        circ(363*cos(t),4+261*sin(t),2 if i%4 else 4,'#ffafa0')
    for side in (-1,1):
        for j in range(4):
            petal(side*(53+53*j),-179+5*j,side*-.94,44,18,'#9e3551')
            petal(side*(54+53*j),-182+5*j,side*-.94,38,12,PEACH)
        for j in range(6):
            petal(side*(44+44*j),209-4*j*j,side*-.71,33,15,'#aa3454')
            petal(side*(45+44*j),204-4*j*j,side*-.71,26,11,PEACH)
        for j in range(3):
            petal(side*(327+7*j),-43+33*j,side*.35,16,7,GILT)
        # Eye whites are flat to make a floating painted pupil readable at small size.
        u=155*side
        for r,c in [(158,'#893753'),(154,'#ffac76'),(147,'#ffdb98'),(141,'#623444'),
                    (136,'#d69b8f'),(132,'#fff1d4')]:
            circ(u,0,r,c)
        for i in range(56):
            a=i*pi/28
            circ(u+151*cos(a),151*sin(a),1.8,'#ac5355')
        trace([(side*(151+85*cos(a)),-113+33*sin(a)) for a in np.linspace(3.62,5.76,36)],INK,10)
        for k in range(6):
            circ(side*(110+32*k),171-6*abs(k-2),4 if k%2 else 2.5,'#fff1c9')
    for y,col in [(-196,'#713051'),(192,'#843554')]:
        spark(pen,*p(0,y),50*scale,col)
        spark(pen,*p(0,y),44*scale,GILT)
    # The six enamel rivets are visible ornament; the two at the crown and chin
    # are independent holdouts, not used to locate the plane.
    for x,y in [(-306,-134),(306,-134),(306,134),(-306,134),(0,-196),(0,192)]:
        for r,c in [(22,INK),(19,GILT),(15,'#621f5b'),(12,'#d74bf2')]:
            circ(x,y,r,c)
    for dy,w,c in [(7,38,INK),(0,33,'#e87248'),(-5,28,GILT)]:
        pen.polygon([p(x,y+dy) for x,y in [(-w,65),(0,43),(w,65),(0,132)]],c)
    pen.polygon([p(0,38),p(28,60),p(0,127)],'#f49344')
    trace([(-19,60),(-5,50)],'#fff1c9',4)
    return im.resize((900,760),Image.Resampling.LANCZOS)


def flight(t):
    return [(308+137*sin(t),490-300*sin(t+.22)),(1610+128*cos(t+1.1),465+271*cos(2*t-.35))]


def plate(t):
    bank,pitch=.21*sin(t),.24*cos(t)
    c,s=cos(bank),sin(bank)
    x,y=960+20*sin(2*t),584+18*cos(t)
    return (np.array([[1,0,x],[0,1,y],[0,0,1.]])@
            np.array([[c,-s*cos(pitch),0],[s,c*cos(pitch),0],[0,sin(pitch)/1500,1.]]))


def xy(H,x,y):
    a,b,c=H@[x,y,1]
    return a/c,b/c


def jewel(card,u,v):
    import cv2 as cv
    from PIL import ImageColor
    def paint(x,y,r,c):
        pt=(round(256*x),round(256*y))
        cv.circle(card,pt,256*r,ImageColor.getrgb(c)+(255,),-1,cv.LINE_AA,shift=8)
    for r,col in [(39,INK),(34,'#423362'),(28,'#1d2040')]:
        paint(u,v,r,col)
    paint(u-12,v-14,8,'#fff9dc')
    paint(u+12,v-3,4,'#8cb7cf')


def face(targets,H,mix,offset):
    import cv2 as cv
    im=np.array(mask())
    T=[np.array(xy(np.linalg.inv(H),*a)) for a in targets]
    for j,x in enumerate((-155,155)):
        vectors=[pt-[x,0] for pt in T]
        a,b=[42*pt/np.linalg.norm(pt) for pt in vectors]
        u,v=(1-mix)*a+mix*b+np.array(offset[j])
        jewel(im,450+x+u,380+v)
    frame=np.array([[1,0,-440],[0,1,-110],[0,0,1]])@H@np.array([[1,0,-450],[0,1,-380],[0,0,1]])
    return Image.fromarray(cv.warpPerspective(np.asarray(im),frame,(1040,920),flags=cv.INTER_LINEAR))


def costume(d,t):
    # Fan-shaped winglets move independently of the painted face.
    for side in (-1,1):
        v=.12*sin(2*t-.5)
        for k in range(5):
            a=side*(.5+.12*k+v)
            x=960+side*(343-26*k+13*cos(t))
            y=931+25*k
            for u,w,col in [(177,60,INK),(169,52,'#195568'),(158,42,'#238486')]:
                leaf(d,x,y,a,u,w,col)
            leaf(d,x+side*87,y+86,a,59,18,'#2ca19b')
    for w,col in [(317,INK),(309,GILT),(303,'#ad3851'),(289,'#e75359')]:
        oval(d,960,1034,w,290,col)
    for row in range(5):
        for i in range(9):
            x=960+(i-4)*59+(-1)**row*12
            y=901+53*row-abs(i-4)**2*2
            leaf(d,x,y,pi/2,33,26,'#97334e')
            leaf(d,x,y-4,pi/2,30,24,'#f28261')
            leaf(d,x,y-7,pi/2,24,17,'#d14856')
            spark(d,x,y+7,11,GILT)
    for j in range(3):
        d.arc((705+j*11,712+j*18,1215-j*11,971-j*10),0,180,'#5d354a' if j%2==0 else GILT,8)


@lru_cache(maxsize=2)
def lamp(i):
    y,x=np.ogrid[-155:156,-155:156]
    g=np.exp(-(x*x+y*y)/4650)
    rgb=np.array([254,178,80] if i==0 else [58,218,175])
    layer=np.zeros((311,311,4),np.uint8)
    layer[:,:,:3]=rgb
    layer[:,:,3]=np.uint8(145*g.clip(0,1))
    return Image.fromarray(layer)


def firefly(im,d,t,index,point):
    x,y=map(round,point)
    for k in range(1,15):
        a,b=flight(t-k*.033)[index]
        dot(d,a,b,5-k*.29,'#e89964' if index==0 else '#5cadab')
    glow=lamp(index)
    im.paste(glow,(x-155,y-155),glow.getchannel('A'))
    for side in (-1,1):
        ang=side*(-.68+.32*sin(t*21+index*1.4))
        u,v=x+side*(34+10*cos(ang)),y-42+17*sin(ang*side)
        leaf(d,u,v,ang,47,18,'#c6dee0')
        leaf(d,u,v,ang,40,12,'#fff3da')
        d.arc((x-25+side*18,y-89,x+25+side*18,y-29),180,340,INK,3)
    for r,col in [(28,INK),(21,'#562e4d')]:
        dot(d,x,y-34,r,col)
    for side in (-1,1):
        dot(d,x+side*9,y-40,4,'#ffdda8')
    for r,col in [(39,INK),(34,'#fff7ce'),(30,INK),(26,(HONEY,MINT)[index])]:
        dot(d,x,y,r,col)
    for j in range(5):
        a=t+j*2*pi/5
        spark(d,x+73*cos(a),y+73*sin(a),5+3*cos(t*4+j),('#ffda97','#96ebd3')[index])


def draw(f,b,*,offset=((0,0),(0,0)),cue=None):
    import cv2 as cv
    cv.setNumThreads(1)
    t=f*pi/120
    im=forest().copy()
    d=ImageDraw.Draw(im)
    H=plate(t)
    mix=max(0,min(1,(f-b['turn'])/b['blend_frames']))
    mix=mix*mix*(3-2*mix)
    targets=flight(t)
    for side in (-1,1):
        x,y=xy(H,side*318,-284)
        d.line((960+side*332,0,x,y),'#c48e79',3)
        d.line((960+side*332+5,0,x+4,y),'#65465b',2)
    costume(d,t)
    head=face(targets,H,mix,offset)
    im.paste(head,(440,110),head.getchannel('A'))
    for j,point in enumerate(targets):
        firefly(im,d,t,j,point)
    # Rotating attention is announced by a two-tone enamel selector.
    for r,col in [(86,INK),(80,'#bd6757'),(76,GILT),(69,'#80425a'),(64,INK)]:
        dot(d,960,974,r,col)
    for i in range(18):
        a=i*pi/9
        dot(d,960+73*cos(a),974+73*sin(a),2,'#fff5ce')
    dot(d,960,974,56,HONEY)
    width=round((mix if cue is None else cue)*112)
    if width:
        chip=Image.new('L',(113,113))
        ImageDraw.Draw(chip).ellipse((0,0,112,112),255)
        im.paste(MINT,(904,918,904+width+1,1031),chip.crop((0,0,width+1,113)))
    return im
