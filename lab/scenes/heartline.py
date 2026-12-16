"""Heartline: a paper sewing box, two shy patches and a lifted silver needle."""
from functools import lru_cache
from math import cos, sin, tau, pi, hypot

import numpy as np
from PIL import Image
from lab.paint import Paint, arc, ease

INK, SEA, MOSS = '#162139', '#235068', '#459780'
LEMON, HONEY, TOAST = '#fff1ba', '#ffbf55', '#bd633c'
ROSE, PLUM, BLUSH = '#ed4a65', '#952d52', '#ff9284'
STEM, BUD = '#91b481', '#cde09e'
LEAF = [(142,-42),(94,-126),(46,-126),(0,-79),(-48,-126),(-96,-126),
        (-144,-42),(-94,48),(0,132),(94,48),(142,-42)]


def star(p,x,y,r,c):
    p.poly([(x+u*r,y+v*r) for u,v in
            ((0,-1),(.23,-.22),(.79,0),(.23,.19),(0,1),(-.23,.19),(-.79,0),(-.23,-.22))],c)


def flower(p,x,y,r,col):
    for k in range(8):
        a=k*pi/4
        p.poly(arc(x+r*.59*cos(a),y+r*.59*sin(a),r*.48,r*.21,a),col)
    for k,c in [(.38,PLUM),(.28,HONEY),(.135,LEMON)]:
        p.dot(x,y,r*k,c)


def sprig(p,x,y,side,up):
    def point(j):
        return x+side*(j*2.35),y+up*(j+19*sin(j*.032))
    p.line([point(i) for i in range(108)],STEM,3)
    for i in range(10,103,14):
        u,v=point(i)
        for n in (-1,1):
            a=(.36+n*.88)*side*up
            dx,dy=side*23*cos(a),side*23*sin(a)
            p.poly(arc(u+dx,v+dy,24,9,a),STEM if n<0 else MOSS)
            p.line([(u,v),(u+dx*1.78,v+dy*1.78)],SEA,1.6)
    flower(p,*point(107),27,BLUSH if up<0 else LEMON)


@lru_cache(maxsize=1)
def desk():
    p=Paint(Image.new('RGB',(3840,2160),'#2f2446'))
    for y in range(2,1090,30):
        p.line([(0,y),(1920,y)],'#3b2a4e',1.5)
    for side,x in [(1,0),(-1,1920)]:
        for up,y in [(1,0),(-1,1080)]:
            for i in range(0,680,53):
                p.dot(x+side*i,y,36,'#542e4d')
                p.dot(x+side*i,y,28,PLUM)
                p.dot(x+side*i,y+up*16,5,BLUSH)
            sprig(p,x+side*27,y+up*69,side,up)
            sprig(p,x+side*175,y+up*113,side,up)
            flower(p,x+side*77,y+up*201,46,ROSE)
        for y in (302,763):
            for j in range(4):
                star(p,x+side*(53+92*j),y+sin(j*1.7)*35,7+3*j,HONEY)
        # A bobbin wound with floss and a mother-of-pearl button.
        u=x+side*205
        for h,w,c in [(163,98,'#231d36'),(154,96,TOAST),(141,89,HONEY),(120,64,'#934049')]:
            p.box(u-w,536-h,2*w,h*2,24,c)
        for j in range(28):
            y=425+j*8
            p.line([(u-66,y+9),(u+66,y-3)],[ROSE,BLUSH,ROSE,PLUM][j%4] if side==1
                   else [MOSS,STEM,MOSS,SEA][j%4],7)
        for v in (412,661):
            p.box(u-96,v-17,192,34,10,TOAST)
            p.box(u-96,v-19,192,25,10,HONEY)
            p.line([(u-80,v-12),(u+58,v-12)],LEMON,4)
        for j,(dx,y,r) in enumerate([(309,633,69),(71,468,37)]):
            xx=x+side*dx
            for k,c in [(1.06,INK),(1,TOAST),(.94,LEMON),(.81,'#daa378'),(.75,'#ffdb9d')]:
                p.dot(xx,y,k*r,c)
            for a in [-1,1]:
                for z in [-1,1]:
                    p.dot(xx+a*r*.24,y+z*r*.24,r*.131,INK)
                p.line([(xx+a*r*.24,y-r*.24),(xx-a*r*.24,y+r*.24)],PLUM,4)
    return p.finish()


@lru_cache(maxsize=1)
def circle():
    p=Paint(Image.new('RGBA',(2016,2016)),(504,504))
    for r,c in [(473,'#221c33'),(466,'#a95339'),(459,'#df864c'),(451,'#ffc46f'),
                (440,'#c86a40'),(435,'#8c4037'),(431,LEMON),(425,INK),(412,SEA)]:
        p.dot(0,0,r,c)
    for j in range(112):
        a=tau*j/112
        x,y=446*cos(a),446*sin(a)
        p.poly(arc(x,y,8,2.5,a+pi/2),LEMON)
        if j%3:
            p.dot(397*cos(a),397*sin(a),2.7,STEM)
    for i in range(-400,401,7):
        a=(404**2-i*i)**.5
        p.line([(-a,i),(a,i)],'#28536a',2)
        p.line([(i,-a),(i,a)],'#28556c',1)
    for s in (-1,1):
        for t in (-1,1):
            sprig(p,18*s,316*t,s,-t)
            star(p,151*s,165*t,11,HONEY)
        flower(p,0,313*s,37,ROSE)
        for x in [-62,62]:
            star(p,x,240*s,12,LEMON)
        for x,y in [(419*s,0),(0,419*s)]:
            for r,c in [(22,TOAST),(19,HONEY),(16,INK),(12,'#21f1df')]:
                p.dot(x,y,r,c)
    for sign in (1,-1):
        pts=[(sign*(x-208),y) for x,y in LEAF]
        p.poly([(x,y+10) for x,y in pts],INK)
        p.poly(pts,PLUM if sign==1 else '#834242')
        p.poly([(x-sign*5,y*.92) for x,y in pts],ROSE if sign==1 else '#f5765e')
        for j in (1,4):
            p.poly([pts[j-1],pts[j],pts[j+1],(sign*-208,-39)],
                   '#ff7782' if sign==1 else '#ff936d')
        for j in [6,8]:
            p.poly([pts[j],pts[j+1],pts[j+2],(sign*-208,34)],
                   '#d33e5e' if sign==1 else '#dc574c')
        for u in (-68,68):
            p.oval(sign*-208+u,12,17,9,'#ffa29a')
        for (x,y),(u,v) in zip(pts,pts[1:]):
            for j in range(1,8):
                p.dot(x+(u-x)*j/8,y+(v-y)*j/8,2.4,'#b9a2a1')
    return p.im


def stitch(p,a,b):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    d=hypot(dx,dy)
    for shift,w,c in [(3,14,'#662d45'),(0,12,TOAST),(0,9,HONEY),(0,5,LEMON)]:
        p.line([(x,y+shift),(b[0],b[1]+shift)],c,w)
    for j in range(6,int(d)-4,8):
        u,v=x+dx*j/d,y+dy*j/d
        p.line([(u-3*dy/d,v+3*dx/d),(u+(3*dy+2*dx)/d,v+(-3*dx+2*dy)/d)],'#ffcf74',2)
    for u,v in (a,b):
        p.dot(u,v,7.5,HONEY)
        p.dot(u,v,4,LEMON)


def needle(p,x,y,down):
    # Two colours of an exposed glass foot denote raised and pressed.
    for u,w,c in [(2,7,INK),(0,6,'#a1b5c9'),(-1,2,'#f4fdff')]:
        p.line([(x+u,y-5),(x+u,y-106)],c,w)
    p.oval(x,y-105,7,19,'#c3d9ed')
    p.oval(x,y-107,3,12,INK)
    for r,c in [(14,INK),(12,'#f9eeec'),(9,'#5026ee' if down else '#ed20d4')]:
        p.dot(x,y,r,c)


def draw(f,b):
    top=Paint(circle().copy(),(504,504))
    other=b['return_at']
    stop=other+120
    for start,side in [(13,1),(other,-1)]:
        pts=[(side*(u-208),v) for u,v in LEAF]
        for j in range(10):
            if f>=start+(j+1)*12:
                stitch(top,pts[j],pts[j+1])
        face=-208*side
        for e in (-36,36):
            a=face+e
            if f<start+120 or 327<=f<=331:
                top.line([(a-11,-12),(a,-7),(a+11,-12)],INK,5)
            else:
                top.oval(a,-13,7,11,INK)
                top.dot(a+2,-17,2.5,LEMON)
        top.line([(face-12,10),(face-6,16),(face+6,16),(face+12,10)],INK,4)
        if start<=f<=start+123:
            j=min(10,(f-start)//12)
            t=ease(f,start+j*12+3,start+j*12+12)
            a,c=pts[j],pts[min(j+1,10)]
            x,y=(1-t)*a[0]+t*c[0],(1-t)*a[1]+t*c[1]-24*4*t*(1-t)
            down=(f-start)%12<4
    if f<13:
        x,y,down=-66,-42-116*(1-ease(f,0,13)),False
    elif 136<f<other:
        # Release after the cut. A raised needle crosses untouched fabric.
        t=ease(f,136,other)
        x,y,down=132*t-66,-42-112*4*t*(1-t),False
        snip=sin(pi*min(1,(f-136)/17))
        for j in range(3):
            star(top,-48+16*j,3+17*snip,13*snip,LEMON)
    elif f>stop+3:
        t=ease(f,stop+3,359)
        x,y,down=66*(1-t),-42-131*t,False
        for s in (-1,1):
            for j in range(3):
                star(top,s*(42+48*j),92+31*j-50*t,15*t,LEMON)
    needle(top,x,y,down)
    image=desk().copy()
    a=f*tau/360
    u,v=round(2*(960+96*cos(a))),round(2*(546+27*sin(2*a)))
    tile=top.im.crop((2-u%2,2-v%2,2014-u%2,2014-v%2))
    tile=tile.resize((1006,1006),Image.Resampling.LANCZOS)
    image.paste(tile,(u//2-503,v//2-503),tile)
    return image
