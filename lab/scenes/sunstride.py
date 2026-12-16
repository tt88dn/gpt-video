"""Sunstride: a side-on coastal poster built from articulated ink shapes."""
from functools import lru_cache
from math import cos, sin, tau, radians, sqrt

import numpy as np
from PIL import Image

from lab.paint import Paint, SS

INK = '#211744'
SALT = '#fff0d3'
DUSK = '#3c235c'
FLOOR = 862


def _curve(t, keys):
    """A cubic path with slopes in pixels (or degrees) per frame."""
    for (i, a, da), (j, b, db) in zip(keys, keys[1:]):
        if i <= t <= j:
            u = (t-i)/(j-i)
            return (a+(b-a)*u*u*(3-2*u)
                    + (j-i)*u*(1-u)*((1-u)*da-u*db))
    raise ValueError('outside the cycle')


def _limb(p, a, b, r1, r2, fill):
    n = (b-a)/abs(b-a)*1j
    p.poly([(k.real,k.imag) for k in (a+r1*n,b+r2*n,b-r2*n,a-r1*n)],fill)
    for c,r in ((a,r1),(b,r2)):
        p.dot(c.real,c.imag,r,fill)


def _pose(t, b):
    v = b['step_px']/24
    roll = b['roll_deg']
    # The toe is locked to the lane, not the image. The return arc matches
    # the horizontal lane velocity at lift-off and the next touchdown.
    x = _curve(t,[(0,180,-v),(16,180-16*v,-v),(24,-185,1),(32,-46,24),
                  (42,187,13),(45,211,0),(48,180,-v)])
    h = _curve(t,[(0,0,0),(16,0,0),(24,133,7),(29,146,0),(40,70,-7),(48,0,0)])
    a = _curve(t,[(0,0,0),(10,0,0),(16,roll,7),(24,82,0),(30,63,-6),
                  (39,10,-4),(45,-3,0),(48,0,0)])
    return complex(x,FLOOR-h),complex(cos(radians(a)),sin(radians(a)))


def _shoe(p, toe, rot, near):
    def pt(x,y):
        pos = toe+rot*complex(x,y)
        return pos.real,pos.imag
    def poly(shape,c):
        p.poly([pt(x,y) for x,y in shape],c)
    upper = '#ff5738' if near else '#d92d68'
    poly([(-98,-3),(-101,-42),(-87,-55),(-60,-49),(-53,-55),
          (-27,-36),(5,-29),(16,-18),(10,-11),(0,0)],INK)
    poly([(-96,-14),(-98,-41),(-88,-51),(-64,-46),(-54,-52),
          (-27,-33),(6,-26),(13,-16)],upper)
    poly([(-97,-19),(13,-21),(10,-12),(0,0),(-97,-4)],SALT)
    poly([(-92,-38),(-70,-33),(-46,-39),(-38,-33),(-68,-25)],SALT)
    for x,y in [(-44,-44),(-36,-38),(-28,-33)]:
        p.line([pt(x,y),pt(x-7,y+6)],INK,3)
    for x,c in ((0,'#aafa25'),(-81,'#22e6ed')):
        p.dot(*pt(x,-13),9,INK)
        p.dot(*pt(x,-13),8,c)


def _leg(p, t, b, hip, x, near):
    toe, rot = _pose(t,b)
    toe += x
    ankle = toe+rot*complex(-71,-38)
    d = ankle-hip
    span = abs(d)
    if not 10 < span < 354:
        raise ValueError(f'leg out of reach at phase {t}: {span:.1f} px')
    axis = d/span
    length = (174**2-180**2+span**2)/(2*span)
    knee = hip+axis*complex(length,-sqrt(174**2-length**2))
    cloth = '#31235a' if near else '#532b61'
    skin = '#a04444' if near else '#70294b'
    _limb(p,hip,knee,47,24,cloth)
    _limb(p,knee,ankle,23,13,skin)
    _limb(p,knee+.08*(ankle-knee),knee+.42*(ankle-knee),19,21,skin)
    _limb(p,knee+.69*(ankle-knee),ankle,19,15,SALT)
    for u in (.69,.75):
        w = (ankle-knee)/abs(ankle-knee)
        stripe = [knee+u*(ankle-knee)+w*d for d in (-19j,19j,6+19j,6-19j)]
        p.poly([(q.real,q.imag) for q in stripe],upper(near))
    _limb(p,hip,hip+.62*(knee-hip),45,35,INK if near else DUSK)
    if near:
        p.line([(hip.real-28,hip.imag-2),(knee.real*.63+hip.real*.37-18,
                 knee.imag*.63+hip.imag*.37)],'#7460a5',5)
    _shoe(p,toe,rot,near)


def upper(near):
    return '#ff7240' if near else '#f64160'


def _arm(p, shoulder, swing, near):
    shoulder += complex(0 if near else 18,0)
    angle = radians(11+47*swing)
    elbow = shoulder+112*complex(-sin(angle),cos(angle))
    fore = radians(-26+33*swing)
    wrist = elbow+111*complex(cos(fore),sin(fore))
    tip = elbow+145*complex(cos(fore),sin(fore))
    skin = '#b94e44' if near else '#792847'
    _limb(p,shoulder,elbow,26,18,skin)
    _limb(p,elbow,wrist,18,11,skin)
    _limb(p,wrist,tip,11,13,skin)
    thumb = (tip-wrist)*(-.32j)
    _limb(p,wrist+(tip-wrist)*.45+thumb,tip+thumb,7,7,skin)
    if near:
        _limb(p,elbow+(wrist-elbow)*.83,elbow+(wrist-elbow)*.97,15,14,INK)
        p.dot(wrist.real-7,wrist.imag+4,7,SALT)
        p.dot(wrist.real-7,wrist.imag+4,4,'#ff533a')


def _runner(p, f, b, x):
    hip = complex(x,528+21*cos(tau*(f-8)/24))
    arm = cos(tau*(f-1)/48)
    sh = hip+complex(52+9*sin(tau*f/48),-186)
    _leg(p,(f+24)%48,b,hip,x,False)
    _arm(p,sh,-arm,False)
    # Breezy woven singlet and a high ponytail lifting out of phase.
    a,Y=sh.real,sh.imag
    def shape(pts,c):
        p.poly([(a+u,Y+v) for u,v in pts],c)
    headx,heady=a+40,Y-88
    for i in range(17):
        u=i/16
        spread=38*sin(u*2.9)+12
        px=headx-29-143*u
        py=heady-53+49*u+24*sin(tau*(f-13*u)/24)*u
        p.oval(px,py,spread*.94,spread,INK)
        if i%3==0:
            p.dot(px-7,py+spread*.83,spread*.35,INK)
    _limb(p,sh+(21-12j),sh+(35-78j),26,23,'#9f3c3c')
    _limb(p,hip-16j,sh,40,50,'#ea563c')
    shape([(-99,149),(-80,69),(-50,14),(-32,-27),(-8,-41),(16,-34),
           (48,-13),(71,34),(65,58),(27,101),(-3,157)],'#ff7538')
    shape([(-98,150),(-72,108),(49,68),(19,109),(-68,152)],'#ffb238')
    shape([(-43,15),(-26,-30),(0,-38),(29,-25),(42,-10),(20,1)],SALT)
    shape([(-71,78),(-47,29),(-51,73),(-92,133)],'#e93939')
    shape([(7,61),(52,47),(35,67),(1,78)],SALT)
    p.line([(a-97,Y+145),(a-6,Y+153)],INK,9)
    _leg(p,f%48,b,hip,x,True)
    _arm(p,sh,arm,True)
    # Head, ear, open wraparound glasses, bun tie and flyaway hairs.
    p.oval(headx,heady,53,67,'#bc5745')
    shape([(56,-113),(92,-101),(95,-92),(109,-78),(95,-74),
           (88,-44),(75,-37),(40,-50)],'#bc5745')
    shape([(72,-59),(91,-61),(88,-57),(82,-56)],INK)
    p.oval(headx-11,heady-25,59,55,INK)
    shape([(-23,-106),(37,-111),(19,-75),(10,-54),(-8,-66)],INK)
    p.oval(a+32,Y-87,10,15,'#e67651')
    p.dot(a+32,Y-74,4,SALT)
    shape([(-9,-132),(16,-143),(85,-128),(104,-114),(59,-118),(7,-124)],'#ffb433')
    p.line([(a+31,Y-104),(a+74,Y-98),(a+90,Y-88)],INK,7)
    shape([(59,-102),(97,-97),(93,-81),(79,-79),(66,-87)],INK)
    p.line([(a+74,Y-97),(a+91,Y-94)],'#66d6f3',4)
    p.line([(a-1,Y-154),(a-16,Y-128)],'#ff603c',9)
    p.line([(a-2,Y-148),(a-64,Y-150-12*arm),(a-95,Y-130-14*arm)],'#ff603c',6)


@lru_cache(maxsize=1)
def _dawn():
    rows=np.array([[253,116,78],[255,191,126],[255,220,157]],float)
    y=np.linspace(0,2,SS*660)
    sky=np.array([np.interp(y,[0,1,2],rows[:,i]) for i in range(3)]).T
    image=Image.new('RGB',(SS*1920,SS*1080),INK)
    image.paste(Image.fromarray(np.repeat(sky[:,None,:].astype('uint8'),SS*1920,1)))
    return image


def draw(frame, brief):
    b,f=brief,frame
    x=902+b['framing_px']*(f/359-.5)
    travel=f*b['step_px']/24-(x-902)
    picture=_dawn().copy()
    p=Paint(picture)
    # A graphic headland and distant disc turn slowly behind the track.
    sun=1420-travel*.045
    p.dot(sun,332-36*f/359,228,'#ffe0a3')
    p.dot(sun,332-36*f/359,213,'#fff2bd')
    for i in range(18):
        y=79+(i*101)%294
        u=(i*439-.069*travel)%2290-220
        w=(i*37)%175+55
        p.box(u,y,w,4,2,'#ffd991')
        if not i%3:
            p.box(u+13,y-11,w*.6,4,2,'#ffd991')
    for layer,colour in enumerate(('#ef7762','#bf4660','#743263')):
        z=.085+.052*layer
        def wave(u):
            return (445+layer*43+71*sin(u/202+layer*4)+24*cos(u/114+layer*8)
                    +19*cos(u/53-layer)+6*sin(u/19))
        dx=(travel*z)%12
        pts=[(i-dx,wave(i-dx+travel*z)) for i in range(-12,1940,12)]
        p.poly(pts+[(1940,676),(-18,676)],colour)
    p.box(0,601,1920,190,0,'#7b72ad')
    p.box(0,604,1920,15,0,'#fcc493')
    for i in range(78):
        u=(499*i-travel*.26)%2222-221
        y=621+((i*83)%138)
        p.box(u,y,45+17*(i%9),3+(i%3),2,
              '#ffe2a1' if abs(u+40-sun)<175 else '#ae8bc7')
    for i in range(5):
        u=345+i*145-travel*.035
        v=126+58*sin(i*4)+11*cos(f*.09+i)
        flap=10+9*sin(f*.12+i*4)
        p.line([(u-20,v-flap),(u-6,v-4),(u,v),(u+7,v-7),(u+23,v-flap)],DUSK,4)
    # Near rail and solid-colour strip keep the foot silhouette uncluttered.
    p.box(0,742,1920,120,0,'#4b3062')
    for i in range(-1,10):
        u=i*278-(travel%278)
        p.poly([(u,744),(u+16,744),(u+43,803),(u+24,803)],INK)
        p.line([(u+15,784),(u+93,742)],INK,4)
    p.box(0,736,1920,8,0,'#f37562')
    p.box(0,744,1920,9,0,INK)
    p.box(0,801,1920,62,0,'#ce5360')
    p.box(0,804,1920,3,0,'#ffa164')
    p.box(0,862,1920,220,0,INK)
    p.line([(0,863),(1920,863)],SALT,4)
    p.line([(0,929),(1920,929)],'#705078',2)
    for i in range(-2,9):
        u=i*b['step_px']+((1082-travel)%b['step_px'])
        p.poly([(u,874),(u+20,895),(u,916),(u-20,895)],'#43f5d0')
        for j in range(1,8):
            p.box(u+j*b['step_px']/8-2,884,4,22 if j==4 else 12,2,'#866092')
        p.poly([(u-98,957),(u,957),(u-57,986),(u-155,986)],'#aa3d63')
        p.line([(u-60,969),(u+80,969)],'#ff8a58',4)
    p.box(0,1001,1920,79,0,'#361e4e')
    p.box(0,1001,1920,6,0,'#f4604c')
    for i in range(-1,13):
        p.box(i*191-(travel*1.25)%191,1030,116,7,3,'#612961')
    _runner(p,f,b,x)
    return picture.resize((1920,1080),Image.Resampling.BOX)
