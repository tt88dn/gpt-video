"""Crosslight: a pair of alpine cars in the last light of the day."""
from functools import lru_cache
from math import cos, sin, pi

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lab.paint import Paint, ease

NIGHT='#16263c'
GOLD='#ffbc65'
OAT='#ffeac1'


@lru_cache(maxsize=1)
def valley():
    # The ridge and all its firs are anchored in the landscape, not in time.
    y,x=np.ogrid[:1080,:1920]
    colors=np.array([[38,41,93],[168,80,113],[248,139,88],[255,197,118],[171,78,94]])
    rgb=np.stack([np.interp(y[:,0],[0,213,442,580,1080],c) for c in colors.T],axis=-1)
    glow=np.exp(-((x-1040)/485)**2-((y-380)/370)**2)
    bg=Image.fromarray(np.minimum(rgb[:,None]+glow[...,None]*[56,60,38],255).astype('uint8'))
    d=ImageDraw.Draw(bg,'RGBA')
    rng=np.random.default_rng(406)
    for r,alpha in ((284,13),(227,18),(172,25),(137,240)):
        d.ellipse((1040-r,393-r,1040+r,393+r),(255,241,180,alpha))
    for _ in range(38):
        x0,y0=rng.integers([-350,70],[1900,510])
        length=rng.integers(73,540)
        d.ellipse((x0,y0,x0+length,y0+rng.integers(3,17)),(255,225,170,35))
    for _ in range(72):
        x0,y0=rng.integers([0,0],[1919,250])
        r=rng.choice([1.6,2.1,2.7])
        d.ellipse((x0-r,y0-r,x0+r,y0+r),(252,240,194,135))
    for layer,(y0,col,shade,snow) in enumerate([
            (555,'#af5e75','#cd7676','#ffc690'),(657,'#764868','#996078','#ffab80'),
            (800,'#3d375a','#5e4164','#d88077'),(950,'#222945','#32304f','#784761')]):
        for x0 in range(-90,2150,275):
            x0+=rng.integers(-95,95)
            y1=y0+rng.integers(-105,87)-abs(x0-1040)*.18
            r=rng.integers(235,550)
            x1=x0+r*.35
            d.polygon([(x0-r,y1+r*.75),(x0-r*.29,y1+r*.21),(x0,y1),
                       (x1,y1+r*.30),(x0+r,y1+r*.69),(x0+r,1080),(x0-r,1080)],col)
            d.polygon([(x0,y1),(x0-r*.19,y1+r*.30),(x0-r*.28,y1+r*.28),
                       (x0-r*.69,y1+r*.67),(x0-r,y1+r*.75),(x0-r*.29,y1+r*.21)],shade)
            if layer<3:
                d.polygon([(x0,y1),(x0-r*.29,y1+r*.21),(x0-r*.08,y1+r*.13),
                           (x0-r*.07,y1+r*.18),(x0+r*.04,y1+r*.09),
                           (x0+r*.24,y1+r*.21)],snow)
    for layer,(x0,x1,y0,col) in enumerate([(0,1920,904,'#23253f'),(0,1920,1020,'#0f1e35')]):
        for xx in range(x0,x1+10,12):
            yy=y0+68*cos(xx/273)-abs(xx-990)*.15
            tall=rng.integers(22,91)
            d.polygon([(xx-30,1080),(xx,yy-tall),(xx+38,1080)],col)
            for z in (0,.18,.42):
                d.polygon([(xx,yy-tall*(1-z)),(xx-18*(z+.4),yy-tall*(.55-z)),
                           (xx+18*(z+.4),yy-tall*(.55-z))],col)
            if layer==0 and 580<xx<1290 and rng.uniform()<.3:
                d.rectangle((xx,yy-28,xx+23,yy+23),'#2e263d')
                d.polygon([(xx-4,yy-28),(xx+10,yy-42),(xx+28,yy-28)],'#211e38')
                for j in (4,13):
                    d.rectangle((xx+j,yy-23,xx+j+5,yy-17),GOLD)
    return bg.filter(ImageFilter.GaussianBlur(3.2))


def star(p,x,y,r,col):
    p.poly([(x+(r if j%2==0 else .30*r)*cos(j*pi/4),
             y+(r if j%2==0 else .30*r)*sin(j*pi/4)) for j in range(8)],col)


@lru_cache(maxsize=2)
def car(i):
    # Work at 2x. Centre of the cabin is (270,340); the lamps are below the glass.
    im=Image.new('RGBA',(1080,1080))
    p=Paint(im,(270,340))
    main,deep,lit,lens=(('#f04d35','#942541','#ff9560','#00ffcd') if not i else
                        ('#278794','#194766','#76cbca','#fc26df'))
    for x in (-138,138):
        p.line([(x,-150),(0,-273),(0,-289)],NIGHT,18)
        p.line([(x,-150),(0,-273),(0,-289)],'#758698',6)
    for x in (-34,34):
        y=-286+.31*x
        p.dot(x,y,24,NIGHT)
        p.dot(x,y,15,'#92a6a5')
        p.dot(x,y,10,NIGHT)
        p.dot(x,y,5,GOLD)
    p.line([(-60,-304),(60,-267)],NIGHT,13)
    p.dot(0,-285,10,GOLD)
    p.box(-230,-158,460,329,55,NIGHT)
    p.box(-220,-151,440,309,48,deep)
    p.box(-217,-148,434,293,43,main)
    p.box(-209,-135,418,205,24,NIGHT)
    for h,col in ((12,NIGHT),(7,deep),(1,lit)):
        p.box(-238+h*.4,-182+h,476-h*.8,35,16,col)
    p.line([(-213,-173),(213,-173)],OAT,3)
    for j in (-1,1):
        for xx in (52,87,122,157):
            p.line([(xx*j,-173),(xx*j,-159)],main,6)
        p.box(-170 if j<0 else 38,-113,132,157,14,'#ffe7ac')
        x=j*136
        for dx,dy in ((-15,7),(6,-17),(16,18)):
            star(p,x+dx,-65+dy,6,'#e79c57')
        # A ridge silhouettes the lower outer corner of each transparent pane.
        p.poly([(j*161,31),(j*161,-5),(j*133,17),(j*118,8),(j*86,31)],'#e3a166')
        p.line([(j*110,-102),(j*159,-102)],'#fff9d3',5)
        p.line([(j*74,105),(j*177,105)],OAT,3)
        p.line([(j*86,116),(j*166,116)],lit,3)
        for xx in (57,192):
            p.dot(j*xx,105,6,NIGHT)
            p.dot(j*xx,105,3.7,GOLD)
        for yy in (-99,-64,-29,6,41):
            p.dot(j*192,yy,3.5,'#af855c')
        p.box(j*144-25,156,50,24,7,NIGHT)
    p.line([(-207,79),(-50,79)],lit,4)
    p.line([(50,79),(207,79)],lit,4)
    for r,col in ((47,deep),(42,NIGHT),(37,GOLD),(33,NIGHT),(27,lens)):
        p.dot(0,113,r,col)
    return np.asarray(im.resize((540,540),Image.Resampling.LANCZOS).convert('RGBa'))


def draw(f,b):
    try:
        import cv2 as cv
    except (ImportError,OSError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Crosslight') from exc
    im=valley().copy()
    p=ImageDraw.Draw(im)
    for x,y,slope in ((296,381,.34/1.1),(1624,727,.4/1.3)):
        start=y-286-slope*x
        p.line((0,start,1920,start+1920*slope),NIGHT,6)
        p.line((0,start-6,1920,start+1920*slope-6),'#d4876c',2)
    phase=ease(f,b['cross_at']-b['half_pull'],b['cross_at']+b['half_pull'])
    if b['first']=='jade':
        phase=1-phase
    # One shared pull; two independent translucent layers. Blur premultiplied
    # colour and alpha together so no dark matte bleeds into the luminous sky.
    for j,(x,y,t) in enumerate(((296+1.1*f,381+.34*f,phase),
                                (1624-1.3*f,727-.4*f,1-phase))):
        sigma=.95+7.05*t
        dx,dy=x-int(x),y-int(y)
        stamp=cv.warpAffine(car(j),np.float32([[1,0,dx],[0,1,dy]]),(540,540),
                            flags=cv.INTER_CUBIC)
        k=2*int(np.ceil(3.5*sigma))+1
        kernel=cv.getGaussianKernel(k,sigma,cv.CV_32F)
        softened=cv.sepFilter2D(stamp,-1,kernel,kernel)
        layer=Image.fromarray(softened,'RGBa').convert('RGBA')
        im.paste(layer,(int(x)-270,int(y)-340),layer)
    return im
