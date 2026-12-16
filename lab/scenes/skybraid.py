"""Skybraid: a day and night paper mobile threaded through two ribbons."""
from functools import lru_cache
from math import cos, pi, sin, tau

from lab.paint import Paint, arc, paper

INK, NIGHT, GILT, DAWN, CREAM = '#181332','#332252','#d48a45','#ffbf54','#ffe6aa'
JADE = ('#07526a','#168e91','#15c8bd','#42e5c6')
ROSE = ('#8a294f','#c83258','#f84a66','#ff7180')


def star(p,x,y,r,c):
    p.poly([(x+r*cos(i*pi/4)*k,y+r*sin(i*pi/4)*k)
            for i in range(8) for k in [.27 if i%2 else 1]],c)


def radial(p,x,y,n,r,d,w,theta,c):
    for i in range(n):
        a=theta+tau*i/n
        p.poly(arc(x+r*cos(a),y+r*sin(a),d,w,a,20),c)


@lru_cache(maxsize=1)
def backdrop():
    p=Paint(paper((21,32,70),(75,35,80),276).copy())
    for end in (1,-1):
        def at(x,d):
            return (x,d if end>0 else 1080-d)
        for x in range(-60,2100,120):
            p.dot(*at(x,18),68,'#693856')
            p.dot(*at(x,17),66,NIGHT)
            star(p,*at(x,55),12,GILT)
        for i in range(19):
            x=96+i*96
            y=103+43*(.5+.5*cos(pi*i/3))
            p.line([at(x,22),at(x,y)],'#915777',1.6)
            p.dot(*at(x,y-17),4,GILT)
            star(p,*at(x,y),15 if i%2 else 10,DAWN)
        for j in range(3):
            points=[at(x,185+18*j+26*cos(pi*x/240)) for x in range(0,1922,4)]
            p.line(points,'#874560' if j==1 else '#67375b',2)
            if j==1:
                for pos in points[6::12]:
                    p.dot(*pos,3,GILT)
        for x in range(460,1470,500):
            cx,cy=at(x,342)
            for i in range(11):
                a=pi*(.06+.088*i)
                p.poly(arc(cx+90*cos(a),cy-70*end*sin(a),26,7,-end*a,18),'#89506a')
                p.dot(cx+121*cos(a),cy-97*end*sin(a),3,GILT)
            star(p,cx,cy,31,DAWN)
            star(p,cx,cy,14,CREAM)
    for x in [710,1210]:
        for r in [109,118]:
            p.line(arc(x,540,r,r,0,128)+[(x+r,540)],'#8f5478',1.6)
    return p.im


def face(p,x,y,t,moon):
    p.line([(x,320),(x,y-76)],GILT,2.5)
    p.dot(x,y-83,7,DAWN)
    if not moon:
        for i in range(16):
            a=i*pi/8+t*.4
            p.poly([(x+k*cos(a+u),y+k*sin(a+u))
                    for k,u in [(52,-.15),(96 if i%2 else 81,0),(52,.15)]],
                   DAWN if i%2 else GILT)
        for r,c in [(64,INK),(61,CREAM),(56,'#f4903e'),(49,DAWN)]:
            p.dot(x,y,r,c)
    else:
        for r,c in [(76,INK),(73,CREAM),(68,'#796bb5'),(63,'#aaa0d2')]:
            p.dot(x,y,r,c)
        p.dot(x+21,y-19,49,'#454079')
        for k in range(3):
            star(p,x+9+16*k,y-38+19*k,8+4*cos(t*2+k),CREAM)
        x,y=x-20,y+23
    for d in (-1,1):
        xx=x+16*d
        if moon or cos(2*t)>.985:
            p.line([(xx-6,y-1),(xx,y+3),(xx+6,y-1)],INK,3)
        else:
            p.oval(xx,y-3,3,6,INK)
        p.oval(x+25*d,y+7,7,4,'#af5374' if moon else '#f17644')
    p.line([(x-7,y+11),(x-3,y+14),(x+3,y+14),(x+7,y+11)],INK,2.5)


def bloom(p,x,y,t,swatch):
    up=1 if y<540 else -1
    p.line([(x,y+15*up),(x,y+113*up)],GILT,3)
    for d in (-1,1):
        p.poly(arc(x+14*d,y+82*up,20,7,d*up*-.75),DAWN)
    p.dot(x,y+108*up,6,CREAM)
    star(p,x,y+128*up,15,GILT)
    radial(p,x,y,10,46,30,19,t,INK)
    radial(p,x,y,10,45,27,16,t,CREAM)
    radial(p,x,y,10,44,24,13,t,swatch[2])
    radial(p,x,y,10,42,17,6,t,swatch[1])
    for r,c in [(37,INK),(34,GILT),(29,CREAM),(23,INK),(17,'#913dec')]:
        p.dot(x,y,r,c)
    for i in range(12):
        a=pi*i/6+t
        p.dot(x+26*cos(a),y+26*sin(a),2.6,GILT)


def stem(u,t):
    # Keep the crossing stems straight while the crowns open and the ends sway.
    if u<0 or u>1000:
        v=-u if u<0 else u-1000
        k=min(1,max(0,(v-184)/126))
        offset=24+39*sin(2*t+(0 if u<0 else 1.3))
        return (-1 if u<0 else 1)*(min(v,184)+126*k*(1-k)**2+offset*k*k*(3-2*k))
    k=round(u/500)
    v=abs(u-500*k)
    if v<=184:
        return (-1)**k*(u-500*k)
    w=(250-v)/66
    return (1 if u<500 else -1)*(217-33*w*w+25*cos(2*t+(0 if u<500 else pi))*(1-w*w)**2)


def ribbon(p,x,t,sign,col,extent=(-310,1310)):
    lo,hi=extent
    path=[(x+u,540+sign*stem(u,t)) for u in range(lo,hi+1,2)]
    for r,c in [(57,INK),(51,GILT),(48,CREAM),(44,col[0]),(37,col[2]),(22,col[3]),
                (17,col[2]),(6,col[3])]:
        p.poly([(a,b-r) for a,b in path]+[(a,b+r) for a,b in reversed(path)],c)


def draw(frame,brief):
    t=tau*frame/300
    x=460+52*sin(t)
    p=Paint(backdrop().copy())
    for k in range(2):
        face(p,x+250+500*k,540+19*sin(t*2+k*pi),t,k)
    for xx in [x-230,x+1230]:
        for j in range(3):
            star(p,xx+31*j,540+18*sin(t*2+j),9+6*sin(t+j)**2,CREAM)
    top=(1,JADE) if brief['first_over']=='jade' else (-1,ROSE)
    lower=(-1,ROSE) if top[0]==1 else (1,JADE)
    ribbon(p,x,t,*lower)
    ribbon(p,x,t,*top)
    ribbon(p,x,t,*lower,(380,620))
    for sign,col in [top,lower]:
        for j in (0,1):
            u=250+500*j
            for d in (-1,0,1):
                v=u+46*d
                y=540+sign*stem(v,t)
                star(p,x+v,y,22 if not d else 13,col[0])
                star(p,x+v,y,16 if not d else 8,CREAM)
        for u in (-310,1310):
            bloom(p,x+u,540+sign*stem(u,t),sign*t,col)
    return p.finish()
