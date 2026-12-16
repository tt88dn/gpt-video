"""One signature in a spring almanac. All drawing coordinates are paper pixels."""
from functools import lru_cache
from math import cos, sin, pi, tau

import numpy as np
from PIL import Image,ImageDraw

from lab.paint import Paint,arc,paper


def hand(f,bar):
    # Deliberate air travel before, between and after the two flourishes.
    start,y = (226,560) if bar=='high' else (222,604)
    if start<=f<=start+54:
        return 1336-14*(f-start),y,True
    path = [(0, (352,702),None,None),
            (16,(456,650),(382,700),(380,666)),
            (62,(1120,318),(682,601),(1038,446)),
            (102,(936,520),(1229,166),(936,222)),
            (138,(628,784),(936,779),(773,838)),
            (162,(748,677),(523,745),(557,658)),
            (206,(1390,656),(1041,703),(1328,863)),
            (start,(1336,y),(1404,566),(1413,y)),
            (start+54,(580,y),None,None),
            (299,(396,452),(497,y),(472,476))]
    for (a,p,_,_),(b,q,r,s) in zip(path,path[1:]):
        if a<=f<=b:
            u=(f-a)/(b-a)
            v=1-u
            xy=[round(v**3*i+3*v*v*u*j+3*v*u*u*k+u**3*m)
                for i,j,k,m in zip(p,r,s,q)]
            return (*xy,16<=f<=206)


def star(p,x,y,r,colour):
    p.poly([(x+r*cos(a*pi/4)*(1 if a%2==0 else .28),y+r*sin(a*pi/4)*(1 if a%2==0 else .28))
            for a in range(8)],colour)


@lru_cache(maxsize=1)
def album():
    # Printed, symmetrical floral borders over a bright page with a blind stamp.
    p=Paint(paper((19,49,64),(13,42,49),920).copy())
    butter,gold,sage,teal,rose='#ffe3aa','#e8ab58','#80ba9d','#1f6365','#ed8360'
    for inset,stroke in [(18,3),(30,1),(44,2)]:
        p.box(inset,inset,1920-2*inset,1080-2*inset,28,gold)
        p.box(inset+stroke,inset+stroke,1920-2*inset-2*stroke,1080-2*inset-2*stroke,26,'#12384a')
    p.box(273,57,1374,966,210,gold)
    p.box(278,62,1364,956,205,'#18485a')
    p.box(287,71,1346,938,198,butter)
    p.box(300,84,1320,912,189,'#faf0d5')
    p.box(310,94,1300,892,179,'#e9d8af')
    p.box(313,97,1294,886,176,'#fdf4de')
    # Keep the working field free of overlapping dark ornament.
    for x in (594,1326):
        for i in range(6):
            p.poly(arc(x,476,345,113,i*pi/6,200),'#f8edcf')
    p.dot(960,500,354,'#f6eacb')
    p.dot(960,500,351,'#fcf1d7')
    for i in range(96):
        a=tau*i/96
        p.line([(960+cos(a)*k,500+sin(a)*k) for k in (326,288 if i%4==0 else 314)],
               '#f3e4c4',3)
    for k in (277,275,258):
        p.line(arc(960,500,k,k,0,200)+[(960+k,500)],'#f4e5c5',2)
    for x,y,r in [(550,406,14),(644,283,23),(671,251,6),(795,346,16),
                  (1254,418,17),(1324,310,36),(1378,359,10),(1480,516,15),
                  (1070,825,10),(1192,228,14),(753,866,18),(500,743,21)]:
        star(p,x,y,r,'#f5dfb4')
    def flower(x,y,r,n,petals):
        for i in range(n):
            a=tau*i/n
            p.poly(arc(x+cos(a)*r*.55,y+sin(a)*r*.55,r*.46,r*.25,a),petals[i%2])
            p.line([(x+cos(a)*r*.2,y+sin(a)*r*.2),(x+cos(a)*r*.8,y+sin(a)*r*.8)],butter,2)
        p.dot(x,y,r*.27,'#133748')
        p.dot(x,y,r*.17,gold)
        p.dot(x-r*.04,y-r*.04,r*.06,butter)
    for side in (-1,1):
        x=lambda v: 960+side*(960-v)
        for top in (-1,1):
            y=lambda v: 540+top*(540-v)
            for u in (84,125,168,208,249,288,329,370):
                star(p,x(u),y(67),6,gold)
            p.line([(x(158+62*sin(4*t)),y(128+468*t)) for t in np.linspace(0,1,100)],gold,5)
            for i in range(9):
                v=i/10
                xx,yy=x(158+62*sin(4*v)),y(128+468*v)
                for direction in (-1,1):
                    a=(.23 if direction>0 else 2.5)+.24*sin(4*v)
                    ax,ay=direction*side*47,-top*(23+8*cos(4*v))
                    p.poly(arc(xx+ax,yy+ay,47,13,-direction*side*top*.48),
                           sage if (i+direction)%3 else teal)
                    p.line([(xx,yy),(xx+ax*1.83,yy+ay*1.83)],gold,1)
            for u,v,r,c in [(140,150,52,('#de684e',rose)),(219,267,56,('#467fb3','#81c7cb')),
                            (114,392,46,(rose,'#edb862'))]:
                flower(x(u),y(v),r,8,c)
        flower(x(146),540,80,12,('#297488','#54a69d'))
        star(p,x(146),540,28,butter)
        for u,r in [(268,14),(65,8)]:
            star(p,x(u),540,r,gold)
        p.line([(x(390),917),(x(803),917)],gold,2)
        for u in range(404,800,20):
            p.dot(x(u),927,1.7,gold)
        for j in range(6):
            p.poly(arc(x(795+j*22),898,18,7,.72*side),sage)
            p.poly(arc(x(795+j*22),935,18,7,-.72*side),teal)
    flower(960,917,46,10,(rose,gold))
    im=p.finish()
    return im


@lru_cache(maxsize=2)
def pen(touch):
    # Local 3:2 axis; the lacquered barrel, ribbed grip and keyed air piston
    # remain a single moving silhouette, even over an old mark.
    y,x=np.mgrid[-148:16,-16:208]
    u=(3*x-2*y)/13
    v=(2*x+3*y)/13
    radius=np.interp(u,[0,10,16,19,23,27,30,55,60,63],[2.4,6.8,6,4,4,6.6,6.6,5.6,4.5,0])
    mask=((u>=0)&(u<=63)&(abs(v)<=radius+1e-9))|(x*x+y*y<=121)
    rgb=np.zeros((*x.shape,3),'uint8')
    rgb[:]=(231,149,85)
    rgb[v>0]=(246,159,64)
    rgb[abs(v)<.8]=(233,139,56)
    rgb[(abs(v)<.28)&(u<13)]=(71,184,169)
    rgb[(u>18)&(u<29)]=(78,178,154)
    rgb[(u>29)&(u<59)]=(34,183,186)
    rgb[(u>29)&(u<59)&(v<0)]=(40,190,163)
    rgb[(u>30)&(u<58)&(v>3)]=(82,181,194)
    for i in range(33,57,4):
        rgb[(u>=i)&(u<i+1.2)&(abs(v)<3)]=(227,151,60)
    for i in (18,21,24,27,30,57,59):
        rgb[abs(u-i)<.42]=(235,162,62)
    rgb[x*x+y*y<=121]=(230,158,86)
    rgb[x*x+y*y<=49]=(35,14,66)
    d=14 if touch else 20
    dist=(x-3*d)**2+(y+2*d)**2
    rgb[dist<=144]=(224,163,96)
    rgb[dist<=100]=(90,8,15) if touch else (3,36,40)
    return Image.fromarray(rgb),Image.fromarray(mask.astype('uint8')*255)


@lru_cache(maxsize=2)
def strokes(bar):
    # Each visit marks one slanted dab. Store the first visit, not the last.
    first=np.full((700,1200),301,'int16')
    j,i=np.mgrid[-12:13,-26:27]
    inside=(i+j)**2+3*j*j<=22**2
    j,i=j[inside]-160,i[inside]-320
    for f in range(300):
        x,y,down=hand(f,bar)
        if down:
            x0,y0,old=hand(f-1,bar)
            n=max(abs(x-x0),abs(y-y0)) if old else 1
            for k in range(1,n+1):
                a=x0+int(np.floor((x-x0)*k/n+.5))
                b=y0+int(np.floor((y-y0)*k/n+.5))
                first[b+j,a+i]=np.minimum(first[b+j,a+i],f)
    return first


def draw(f,b):
    canvas=album().copy()
    x,y,down=hand(f,b['bar'])
    ink=strokes(b['bar'])<=f
    canvas.paste('#0a101d',(320,160,1520,860),Image.fromarray(ink))
    sprite,mask=pen(down)
    canvas.paste(sprite,(x-16,y-148),mask)
    return canvas
