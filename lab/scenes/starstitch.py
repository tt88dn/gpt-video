"""Starstitch. A felt fox sews a constellation in three passes."""
from functools import lru_cache
from math import sin, cos, tau, pi, radians, dist
from random import Random

import numpy as np
from PIL import Image, ImageDraw

# Margin around the visible 1080 x 1920 table for the travelling lens.
PAD = 170
SIZE = 1080+2*PAD,1920+2*PAD
INK, FUR, WOOL, GOLD = '#281d36', '#e96534', '#fff0cc', '#fbb933'
PINS = ((243,1190), (553,1190))


def polar(x,y,rad,ang):
    a = radians(ang)
    return x+rad*cos(a),y-rad*sin(a)


def loop(x,y,rx,ry,tilt=0,n=84):
    a = radians(tilt)
    return [(x + rx*cos(t)*cos(a)-ry*sin(t)*sin(a),
             y + rx*cos(t)*sin(a)+ry*sin(t)*cos(a)) for t in np.arange(n)*tau/n]


def star(x,y,r,a=90):
    return [polar(x,y,r if not j%2 else .54*r,a+36*j) for j in range(10)]


def smooth(pts, steps=3):
    for _ in range(steps):
        pts = [((1-t)*x+t*u, (1-t)*y+t*v)
               for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]) for t in (.25,.75)]
    return pts


def weave(pts, inset, x=None,y=None):
    u,v = np.mean(pts,axis=0)
    if x is None:
        x,y = u,v
    return [(x+inset*(i-x),y+inset*(j-y)) for i,j in pts]


class Table:
    def __init__(self, im):
        self.d = ImageDraw.Draw(im)

    def line(self,p,c,w=2):
        self.d.line([(round(x)+PAD,round(y)+PAD) for x,y in p],c,w,joint='curve')

    def dot(self,x,y,r,c):
        self.d.ellipse((round(x-r)+PAD,round(y-r)+PAD,round(x+r)+PAD,round(y+r)+PAD),c)

    def cut(self,p,c):
        self.d.polygon([(round(x)+PAD,round(y)+PAD) for x,y in p],c)

    def dash(self,p,c,w=3,step=15):
        carry = 0.
        for (x,y),(u,v) in zip(p,p[1:]):
            length = dist((x,y),(u,v))
            if not length:
                continue
            t = 0.
            while t < length-1e-7:
                draw = carry < step*.52
                run = min(length-t,(step*.52 if draw else step)-carry)
                if draw:
                    self.line([(x+(u-x)*s/length,y+(v-y)*s/length) for s in [t,t+run]],c,w)
                t += run
                carry += run
                if carry > step-1e-7:
                    carry = 0.

    def piece(self,p,c,seam=None,rim=.90,depth=7):
        self.cut([(x+4,y+depth+3) for x,y in p],'#201c39')
        self.cut([(x+1,y+depth) for x,y in p],'#493147')
        self.cut(p,c)
        if seam:
            q = weave(p,rim)
            self.dash(q+q[:1],seam)


def fabric(im,seed):
    # Dyed fibres belong to each sheet. Never resample noise at camera time.
    rng = np.random.default_rng(seed)
    w,h = im.size
    noise = rng.normal(0,8,(h,w)).astype(np.int16)
    noise += (np.arange(w)[None,:]%3==0)*3
    noise += (np.arange(h)[:,None]%4==0)*3
    xyz = np.asarray(im,dtype=np.int16)
    result = Image.fromarray(np.clip(xyz+noise[:,:,None],0,255).astype('uint8'))
    f = ImageDraw.Draw(result,'RGBA')
    rr = Random(seed)
    for _ in range(w*h//97):
        x,y = rr.randrange(w),rr.randrange(h)
        ink = (255,237,208,31) if rr.random()<.65 else (28,11,29,30)
        f.line((x,y,x+rr.randrange(-6,7),y+rr.randrange(1,6)),ink,1)
    return result


def pine(p,x,y,h,col):
    p.line([(x,y),(x,y-h*.72)],col,max(4,int(h*.04)))
    for i in range(5):
        w = h*(.113+i*.039)
        a = y-h+h*i*.145
        p.cut([(x,a),(x-w,a+h*.35),(x-w*.27,a+h*.301),
               (x-w*.1,a+h*.33),(x+w,a+h*.35)],col)


def night(p):
    rr = Random(1324)
    for _ in range(185):
        x,y = rr.randrange(-110,1200),rr.randrange(-100,1060)
        if y<640 and rr.random()<.21:
            p.cut(star(x,y,rr.randrange(5,12)),rr.choice(['#c47978','#f8c077','#ffe3bc']))
        else:
            p.dot(x,y,rr.choice([1,1,2,3]),rr.choice(['#d48994','#b4afcc','#ffe0b8']))
    # Hanging crescent and loops of floss.
    p.line([(216,-180),(216,217)],'#ba8d70',3)
    p.line([(224,-180),(224,216)],'#8f7882',2)
    for i in range(75,230,28):
        p.dot(219,i,7,'#ffcc78')
    moon = [(246+132*cos(i*pi/180),341+132*sin(i*pi/180)) for i in range(287,72,-2)]
    moon += [(285+86*cos(i*pi/180),341+126*sin(i*pi/180)) for i in range(90,271,2)]
    p.piece(moon,'#ffd46b','#c67843',.89)
    p.line([(184,367),(190,375),(200,377),(207,371)],'#833e36',5)
    p.cut(loop(177,391,15,8),'#f39258')
    for x,y,s in [(45,511,.86),(1025,287,.74),(907,686,1.1),(-38,850,.8)]:
        cloud = [(-211,25),(-189,-20),(-110,-10),(-96,-70),(-31,-82),
                 (5,-8),(70,-49),(126,-15),(124,3),(185,8),(198,36),(-197,36)]
        p.piece(smooth([(x+a*s,y+b*s) for a,b in cloud]),'#a97391','#e9a8af',.87,4)
    for k,col in enumerate(('#745876','#484368','#303757')):
        h = 1060+150*k
        hills = [(-200,h),(110,h-200),(264,h-36),(443,h-156),(589,h-65),(967,h-245),
                 (1320,h-35),(1330,1700),(-210,1700)]
        p.piece(hills,col,None,depth=14)
        p.dash([(x,y+20) for x,y in hills[:7]],'#af8090' if k<1 else '#685776',4,21)
    for x,y,h in [(-70,1350,704),(108,1368,477),(916,1440,460),(1164,1350,712),
                  (1034,1400,420),(-17,1451,500)]:
        pine(p,x,y,h,'#21374c')
    for i in range(20):
        pine(p,i*83-175,1590,rr.randrange(130,430),'#152c3a')


def floor(p):
    p.piece([(-180,1600),(540,1400),(1260,1570),(1260,2140),(-180,2140)],
            '#284c52','#65a189',.956)
    p.piece(loop(451,1691,603,201,-2),'#315d5b','#74a984',.96)
    p.cut(loop(483,1608,355,54),'#18344a')
    for x,y,a in [(70,1720,-1),(954,1759,1),(165,1975,-1),(1087,1993,1),(713,2055,1)]:
        for i in range(7):
            ang = 35+18*i
            u,v = polar(x,y,153,ang)
            p.piece(loop(u,v,45,113,90-ang),'#376461' if i%2 else '#427767',None,depth=5)
            p.line([polar(x,y,t,ang) for t in (74,229)],'#88aa78',4)
        for j in range(4):
            u,v = x+a*(j*27-43),y-j*22-97
            p.dot(u,v+5,21,INK)
            p.dot(u,v,20,'#ef7050')
            p.dot(u-5,v-5,6,'#ffa668')
    for i in range(22):
        x,y = 30+(i*67)%1070,1690+(i*37)%220
        p.cut(star(x,y,5+i%8),'#e5b063')


def fox(p):
    # White-tipped tail curls behind the coat.
    tail = [(152,1539),(5,1471),(-33,1305),(-2,1163),(8,1040),(92,1098),
            (168,1191),(166,1353),(291,1370),(370,1524)]
    p.piece(smooth(tail,2),'#ce4e31','#f5915b',.92)
    p.cut(smooth([(8,1059),(97,1116),(145,1205),(96,1177),
                  (93,1227),(48,1182),(23,1225),(-8,1192)],1),WOOL)
    for i in range(2):
        x = 294+i*208
        p.piece(loop(x,1511,77,108),'#da6638','#ffd59a',.84)
        p.piece(loop(x+(i-.5)*34,1569,104,62),'#583141','#c78468',.84)
        for dx in (-12,12):
            p.line([(x+dx,1522),(x+dx,1549)],'#fbc575',5)
    # Little quilted lumberjack coat and sleeves.
    p.piece(loop(191,1287,59,174,23),'#1c6866','#8bb89c',.88)
    p.piece(loop(133,1410,56,77,25),'#b8424d','#ffe0ba',.84)
    jacket = smooth([(216,1120),(351,1054),(556,1107),(605,1261),
                     (629,1441),(551,1505),(231,1505),(163,1429)],2)
    p.piece(jacket,'#14595f','#c5c282')
    for y in range(1268,1442,50):
        p.dash([(209,y),(572,y)],'#3d8476',3,13)
    p.line([(399,1213),(399,1472)],'#103348',5)
    for y in (1267,1340,1413):
        p.dot(399,y+5,18,INK)
        p.dot(399,y,16,'#daa344')
        p.dot(394,y-5,5,'#ffe09d')
    for x in (271,521):
        p.piece(smooth([(x-47,1334),(x+47,1334),(x+48,1428),(x-48,1428)],1),
                '#357871','#e0c889',.82,4)
    p.piece([(220,1093),(301,1140),(165,1310),(155,1264),(110,1270)],
            '#b83e4e','#fa9b6b',.88,5)
    p.piece(loop(394,1105,208,73),'#ca384a','#ffd797',.84)
    for x in range(248,580,46):
        p.line([(x,1130),(x+17,1157),(x+27,1138)],'#f58960',5)
    # Turned ears, orange mask, double cream cheeks.
    for k in (-1,1):
        x = 394+k*160
        ear = [(x-k*130,759),(x+k*63,517),(x+k*110,818)]
        p.piece(smooth(ear,2),FUR,'#ffb763',.88)
        p.cut(smooth(weave(ear,.63),2),'#a23d3e')
        p.cut(smooth(weave(ear,.39),2),'#fc936b')
    head = smooth([(110,956),(165,742),(238,657),(376,622),(537,640),
                   (626,751),(683,940),(573,1044),(388,1092),(235,1048)],2)
    p.piece(head,FUR,'#ffb56d',.944,12)
    for i in range(3):
        p.cut(smooth([(356+i*30,701),(373+i*30,672),(385+i*30,702),
                      (372+i*30,733)],1),'#d14e2f')
    for k in (-1,1):
        points = [(394,984),(394+k*166,876),(394+k*242,870),(394+k*269,922),
                  (394+k*145,1020),(394,1067),(394-k*28,1011)]
        p.cut(smooth(points,2),WOOL)
        p.cut(loop(394+k*190,933,36,21),'#f79e75')
        for j in range(3):
            p.line([(394+k*(170+j*14),925),(394+k*(174+j*14),939)],'#f57d5d',4)
    p.cut(loop(394,1007,78,42),WOOL)
    p.line([(358,985),(373,996),(386,995),(394,988),(406,997),(419,996),(430,985)],INK,6)
    p.piece(smooth([(349,940),(440,940),(394,994)],2),INK,None,3)
    p.cut(loop(382,950,13,5),'#b07a6a')


def button(p,x,y,colour,r=22):
    p.dot(x+3,y+6,r+4,INK)
    p.dot(x,y,r+4,'#63454d')
    p.dot(x,y,r,colour)
    for a in (-5,5):
        p.dot(x+a,y,3,INK)
    p.line([(x-5,y),(x+5,y)],'#fff7cc',2)


@lru_cache(maxsize=1)
def set_table():
    ramp = np.array([[25,28,62],[47,48,92],[132,72,106],[221,112,83],
                     [61,55,95],[35,53,66]],dtype=float)
    gradient = np.column_stack([np.interp(np.linspace(0,5,SIZE[1]),np.arange(6),col)
                                for col in ramp.T])
    im = Image.fromarray(np.repeat(gradient[:,None,:],SIZE[0],axis=1).astype('uint8'))
    p = Table(im)
    night(p)
    floor(p)
    fox(p)
    button(p,*PINS[0],'#38e4bf')
    return fabric(im,712)


def mitten(p,a):
    # All measurements in the X-sheet refer to the sleeve pin, not the star.
    point = lambda t,k=0: polar(*polar(*PINS[1],t,a),k,a+90)
    tip = point(310)
    p.line([point(195),tip],INK,19)
    p.line([point(195),tip],'#ffb44d',10)
    p.piece(loop(*point(105),149,55,-a),'#216c6d','#a8c29b',.88,6)
    p.piece(loop(*point(232),58,50,-a),'#bf3548','#ffbd87',.84)
    p.cut(loop(*point(221,38),31,23,-a-33),'#da4751')
    p.piece([point(171,-58),point(215,-55),point(215,55),point(171,58)],
            '#993449','#ffc098',.83,5)
    button(p,*point(196),'#4fc5ff',19)
    button(p,*PINS[1],'#38e4bf')
    p.piece(star(*tip,66,90+a),'#ffc13b','#fff6c5',.74,6)
    p.cut(star(*tip,29,90+a),'#fff8c6')


@lru_cache(maxsize=32)
def arm_patch(a):
    im = set_table().copy()
    mitten(Table(im),a)
    return im.crop((490+PAD,800+PAD,970+PAD,1370+PAD))


def pupil(p,pose):
    for k in (-1,1):
        x,y = 394+k*123,831
        if pose%29 in (3,4):
            p.line([(x-29,y),(x-9,y+13),(x+9,y+14),(x+29,y)],INK,10)
        else:
            p.cut(loop(x,y,32,45),INK)
            p.dot(x+11,y-16,11,WOOL)
            p.dot(x-10,y+16,4,'#bc7253')
        p.line([(x-27,y-68),(x+3,y-79),(x+23,y-75)],'#7f3434',7)


def sparks(p,pose,b):
    constellation = [(453,284),(698,431),(838,153),(969,531)]
    for j,(x,y) in enumerate(constellation):
        age = pose-(j*30+15)
        if age < 1:
            continue
        u = min(1,age/9)
        u = 1-(1-u)**2
        tx,ty = polar(*PINS[1],310,b['angles_deg'][15])
        x,y = tx+(x-tx)*u,ty+(y-ty)*u
        if j and age>5:
            p.dash([constellation[j-1],(x,y)],'#ffda8d',4,19)
        p.piece(star(x,y,21+28*u,90+45*(1-u)),'#fcc251','#fff3cd',.70,4)
        p.cut(star(x,y,14),'#fff3cd')


def draw(frame,brief):
    pose = frame//brief['hold']
    angle = brief['angles_deg'][pose%30]
    im = set_table().copy()
    im.paste(arm_patch(angle),(490+PAD,800+PAD))
    pupil(Table(im),pose)
    sparks(Table(im),pose,brief)
    u = frame/(brief['frames']-1)
    z = 1+(u-.5)*brief['push_percent']/100
    tx = 540+brief['sweep_px']*(.5-u)
    ty = 1170+26*sin(tau*u)
    return im.transform((1080,1920), Image.Transform.AFFINE,
                        (1/z,0,PAD+540-tx/z,0,1/z,PAD+1170-ty/z),
                        Image.Resampling.BILINEAR)
