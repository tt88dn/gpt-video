"""Night market curtain: two flat woven leaves, one common vertical crease."""
from functools import lru_cache
from math import sin, cos, pi, radians

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lab.paint import Paint, arc

W,H=640,760
NAVY='#142442'
OAT='#fff0cc'
GOLD='#f5ac55'


def curve(*points):
    t=np.linspace(0,1,50)[:,None]
    a,b,c,d=np.asarray(points)
    return list((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d)


def star(p,x,y,r,color):
    p.poly([(x+(r if i%2==0 else r*.265)*cos(i*pi/4),
             y+1.25*(r if i%2==0 else r*.265)*sin(i*pi/4)) for i in range(8)],color)


def fish(p,cool):
    """An inked carp, including crest, fin rays and negative-space scales."""
    body,shade,shine=(('#41afc1','#266792','#b3e2d5') if cool
                     else ('#f86742','#bc3545','#ffbe72'))
    disk='#d66046' if cool else '#e89c49'
    p.dot(320,384,183,disk)
    p.dot(320,384,175,OAT)
    p.dot(320,384,171,disk)
    for i in range(16):
        y=391+10*i
        x=(169**2-(y-384)**2)**.5
        p.line([(320-x,y),(320+x,y)],shade,1+i/6)
    for x,y,r in ((182,203,16),(158,240,7),(492,493,12),(462,545,8),(209,532,9)):
        star(p,x,y,r,OAT)
    for x,y,r in ((473,264,12),(496,235,7),(464,216,5),(144,455,8)):
        p.dot(x,y,r,OAT)
        p.dot(x,y,r-3,NAVY)
    p.dot(365,278,46,OAT)
    p.dot(370,272,40,'#ffe0aa')

    def piece(edges,ink,outline=5):
        pts=[xy for c in edges for xy in curve(*c)]
        p.poly(pts,ink)
        p.line(pts+[pts[0]],NAVY,outline)

    piece([[(258,329),(170,358),(170,241),(113,268)],
           [(113,268),(163,230),(237,256),(233,289)],
           [(233,289),(237,231),(303,222),(285,165)],
           [(285,165),(343,254),(244,273),(258,329)]],OAT)
    for a in range(3):
        p.line(curve((239,315),(198,299-a*7),(181,255-a*2),(152,264)),body,3)
        p.line(curve((244,307),(257,256-a*7),(304-a*4,251),(293,205)),body,3)
    piece([[(234,352),(289,356),(306,287),(393,318)],
           [(393,318),(326,329),(346,386),(267,408)],
           [(267,408),(243,395),(231,373),(234,352)]],body)
    piece([[(334,465),(283,537),(230,480),(194,505)],
           [(194,505),(217,463),(246,425),(334,465)]],shine)
    piece([[(377,423),(438,490),(394,499),(402,532)],
           [(402,532),(345,524),(315,477),(377,423)]],shade)
    piece([[(233,293),(207,383),(368,378),(407,337)],
           [(407,337),(459,293),(520,305),(515,345)],
           [(515,345),(548,341),(524,389),(482,434)],
           [(482,434),(366,539),(143,444),(220,299)],
           [(220,299),(220,291),(228,287),(233,293)]],OAT,7)
    p.poly(curve((225,300),(198,409),(365,382),(410,341))+
           curve((410,341),(462,302),(509,314),(510,343))+
           curve((510,343),(434,358),(498,409),(402,434))+
           curve((402,434),(293,479),(160,391),(225,300)),body)
    for i in range(2):
        for j in range(5):
            x,y=249+j*24+i*10,380+19*i+10*sin(j*.83)
            p.line(curve((x,y),(x+1,y+11),(x+11,y+15),(x+18,y+2)),shine,3.5)
    p.line(curve((412,338),(380,367),(441,387),(417,440)),NAVY,5)
    p.line(curve((402,352),(380,377),(417,388),(407,411)),OAT,3)
    piece([[(370,408),(309,407),(331,468),(275,480)],
           [(275,480),(316,504),(378,451),(370,408)]],shine)
    for i in range(3):
        p.line(curve((362-4*i,418),(347-5*i,447),(341-5*i,456),(308-6*i,476)),shade,3)
    p.line(curve((516,344),(499,342),(498,380),(489,377)),NAVY,4)
    p.line(curve((498,353),(563,335),(571,401),(543,410)),OAT,4)
    p.line(curve((496,365),(560,352),(571,460),(498,466)),OAT,3)
    p.dot(455,356,28,NAVY)
    p.dot(455,356,23,OAT)
    p.dot(455,356,20,NAVY)
    p.dot(455,356,14,'#00ffd6')
    p.dot(225,361,20,NAVY)
    p.dot(225,361,14,'#fa4daa')
    for i in range(2):
        p.line(curve((164,548+i*14),(237,522+i*14),(282,588+i*14),(443,551+i*14)),OAT,4)
    star(p,307,590,8,GOLD)


@lru_cache(maxsize=2)
def cloth(right):
    im=Image.new('RGB',(W*2,H*2),'#142442')
    p=Paint(im)
    p.box(8,8,W-16,H-16,9,'#294263')
    p.box(18,18,W-36,H-36,8,GOLD)
    p.box(21,21,W-42,H-42,6,NAVY)
    for x in (34,606):
        for y in range(77,687,14):
            p.line([(x,y),(x,y+6)],'#ccad7e',2)
        for y in range(95,687,38):
            p.poly([(x+(-20 if x>320 else 20)+7*cos(t*pi/2),
                     y+11*sin(t*pi/2)) for t in range(4)],'#3a607b')
    for y,sgn in ((32,1),(728,-1)):
        for x in range(70,573,14):
            p.line([(x,y),(x+6,y)],OAT,2)
        for x in range(103,552,54):
            for r in (11,18,25):
                p.line([(x+r*cos(a),y+sgn*(50+r*sin(a)))
                        for a in np.linspace(pi,2*pi,25)],'#ba8051',2)
        p.line([(80,y+sgn*60),(560,y+sgn*60)],'#ba8051',2)
        for x in (48,592):
            p.dot(x,y+16*sgn,24,NAVY)
            p.dot(x,y+16*sgn,20,'#a76131')
            p.dot(x,y+16*sgn,16,'#ffeb1f')
        p.dot(320,y+54*sgn,22,NAVY)
        p.dot(320,y+54*sgn,17,'#5a567c')
        p.dot(320,y+54*sgn,13,'#9b5cff')
    fish(p,right)
    data=np.asarray(im,dtype='float32')
    # Fixed weave in material coordinates, never regenerated per frame.
    grain=np.random.default_rng(193).normal(0,2.6,data.shape[:2])
    iy,ix=np.indices(grain.shape)
    grain+=2.4*np.sin(ix*pi*.43)+2.6*np.cos(iy*pi*.36)
    grain+=4*np.sin((ix+iy)*.017)
    arr=np.clip(data+grain[...,None],0,255).astype('uint8')
    if right:
        arr=arr[:,::-1].copy()
    return arr


@lru_cache(maxsize=1)
def studio():
    y,x=np.ogrid[:1080,:1920]
    s=np.exp(-((x-962.)/965)**2-((y-465.)/752)**2)
    mat=np.array((63,35,52))+np.array((200,160,90))*s[...,None]
    bg=Image.fromarray(mat.astype('uint8'))
    d=ImageDraw.Draw(bg,'RGBA')
    for x0 in range(25,1950,115):
        d.line((x0,0,x0,1080),(42,19,40,96),13)
    for y0 in range(50,1080,207):
        d.line((0,y0,1920,y0),(42,19,40,96),11)
    for x0,y0,r in ((88,318,122),(1735,495,76),(1854,188,103),(245,759,68)):
        d.line((x0,0,x0,y0),(57,31,58,214),6)
        d.rounded_rectangle((x0-.44*r,y0-r*1.47,x0+.44*r,y0+r*1.47),8,(64,27,46,233))
        d.ellipse((x0-r,y0-1.35*r,x0+r,y0+1.35*r),(244,85,39,227))
        for i in range(-10,11):
            dx=r*(1-(i/11)**2)**.5
            d.line((x0-dx,y0+i*r*.12,x0+dx,y0+i*r*.12),(167,43,41,152),3)
        d.ellipse((x0-.74*r,y0-.9*r,x0+.54*r,y0+.9*r),(255,205,105,143))
        d.line((x0,y0+r*1.5,x0,y0+r*2),(248,152,57,225),10)
    return np.asarray(bg.filter(ImageFilter.GaussianBlur(12)))


def corners(f,b,side):
    u=f/299
    half=sin(pi*u)**2
    x=960+b['travel_px']*(u-.5)
    y=540+21*sin(2*pi*u)
    # Both faces share a hinge. The right leaf catches up half a beat later.
    angle=6+(b['fold_degrees']-6)*half if side==0 else 8+(b['fold_degrees']-15)*sin(pi*u-.36)**2
    a=radians(angle)
    z=1+640*sin(a)/2900
    xo=x+(-1 if side==0 else 1)*640*cos(a)/z
    xi,xj,zi,zj=(xo,x,z,1) if side==0 else (x,xo,1,z)
    return np.float32([(xi,y-380/zi),(xj,y-380/zj),(xj,y+380/zj),(xi,y+380/zi)]),angle


def draw(f,b):
    try:
        import cv2 as cv
    except (ImportError,OSError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Inkfold') from exc
    pan=b['travel_px']*(f/299-.5)
    rgb=cv.warpAffine(studio(),np.float32([[1,0,pan*.44],[0,1,9*sin(2*pi*f/299)]]),
                      (1920,1080),borderMode=cv.BORDER_REPLICATE)
    # Brass rail, top loops and the independent knotted ends of the warp.
    for w,col in ((30,(48,28,52)),(24,(140,76,48)),(15,(203,130,63)),(7,(239,181,102))):
        cv.line(rgb,(0,84-w//5),(1919,84-w//5),col,w,cv.LINE_AA)
    for i in range(2):
        pt,angle=corners(f,b,i)
        for j in range(6):
            a=(j+.27)/6
            c=(j+.73)/6
            u,v=[pt[0]+k*(pt[1]-pt[0]) for k in (a,c)]
            strip=np.int32([(u[0],80),(v[0],80),(v[0],v[1]+1),(u[0],u[1]+1)])
            cv.fillConvexPoly(rgb,strip,(33,47,71),lineType=cv.LINE_AA)
            for side in (u,v):
                x=round(side[0]+(5 if side is u else -5))
                cv.line(rgb,(x,81),(x,round(side[1])),(186,112,77),2,cv.LINE_AA)
            cv.line(rgb,(int(u[0]),84),(int(v[0]),84),(66,78,97),3,cv.LINE_AA)
        for j in range(1,33):
            t=j/33
            foot=pt[3]+t*(pt[2]-pt[3])
            x,y=foot
            l=43+9*(j%2)+7*cos(t*pi*4)
            sw=6*sin(j*.15+f*.078+i*.9)*sin(pi*f/299)
            tip=(round(x+sw),round(y+l))
            for dx in (-3,0,3):
                cv.line(rgb,(round(x+dx),round(y-1)),(tip[0]+dx,tip[1]),
                        (37,56,73) if dx else (56,77,96),3,cv.LINE_AA)
            cv.circle(rgb,(round(x+sw*.25),round(y+l*.25)),6,(219,143,77),-1,cv.LINE_AA)
        x0,y0=np.floor(pt.min(axis=0)).astype(int)
        x1,y1=np.ceil(pt.max(axis=0)).astype(int)
        patch=rgb[y0:y1+1,x0:x1+1]
        h,w=patch.shape[:2]
        uv=np.float32([[0,0],[1280,0],[1280,1520],[0,1520]])
        m=cv.getPerspectiveTransform(uv,pt-np.float32([x0,y0])+np.float32([.25,.25]))
        m[:2]*=2
        plane=cv.warpPerspective(cloth(i),m,(2*w,2*h),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        plane=cv.resize(plane,(w,h),interpolation=cv.INTER_AREA)
        plane=cv.convertScaleAbs(plane,alpha=1.-.0029*(angle-6))
        yy=np.arange(h)[:,None]+y0
        t=(np.arange(w)+x0-pt[0,0])/(pt[1,0]-pt[0,0])
        top=pt[0,1]+(pt[1,1]-pt[0,1])*t
        bottom=pt[3,1]+(pt[2,1]-pt[3,1])*t
        mask=(yy>=top)&(yy<=bottom)&(t>=0)&(t<=1)
        cv.copyTo(plane,mask.astype('uint8'),patch)
    return Image.fromarray(rgb)
