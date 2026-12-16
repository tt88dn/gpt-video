"""Sunstride: a side-on coastal poster built from articulated ink shapes."""
from functools import lru_cache
from math import cos, sin, tau, radians, sqrt

import numpy as np
from PIL import Image

from lab.paint import Paint, SS
from lab.posture.guide import guide, audit_rig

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


def _pose(t,b):
    # Match lane velocity at lift off and arrival. Unfold the heel early
    # enough to meet the ground without a snap at the wrap.
    v = b['step_px']/24
    x = _curve(t,[(0,180,-v),(16,180-16*v,-v),(24,-226,0),(31,-95,26),
                  (38,104,27),(43,200,8),(45,207,0),(48,180,-v)])
    h = _curve(t,[(0,0,0),(16,0,0),(22,132,13),(27,161,0),
                  (33,114,-9),(39,84,-5),(44,44,-11),(48,0,0)])
    a = _curve(t,[(0,0,0),(10,0,0),(16,b['roll_deg'],7),(24,79,0),(30,69,-4),
                  (39,12,-5),(45,-3,0),(48,0,0)])
    return complex(x,FLOOR-h),_direction(a)


def _direction(angle):
    return complex(cos(radians(angle)),sin(radians(angle)))


def pose(f,b,x):
    lift,turn,swing,drive = guide(f)
    hip = complex(x+42,507-16*lift)
    centre = hip+complex(b['lean_px']-3*lift,-188)
    q = {'hip':hip, 'chest':centre, 'head':centre+complex(21+2*drive,-82+1.8*lift)}
    for side,s in [('near',1), ('far',-1)]:
        sh = centre+s*complex(11*turn-4,2.4*turn)
        el = sh + 111*_direction(103-46*s*swing)
        wr = el + 103*_direction(-3-48*s*swing+5*lift)
        toe,rot = _pose((f+(0 if s==1 else 24))%48,b)
        toe += x
        ankle = toe+rot*complex(-71,-38)
        start = hip+s*complex(5*drive,2*turn)
        d = ankle-start
        span = abs(d)
        if not 20 < span < 348:
            raise ValueError(f'leg out of reach at F{f}: {span:.1f} px')
        length = (171**2-177**2+span**2)/(2*span)
        knee = start+d/span*complex(length,-sqrt(171**2-length**2))
        q[side] = dict(shoulder=sh,elbow=el,wrist=wr,hip=start,
                       knee=knee,ankle=ankle,toe=toe,rot=rot)
    return q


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


def _shape(p, origin, points, colour, vector=1):
    z = [origin+vector*complex(x,y) for x,y in points]
    p.poly([(pt.real,pt.imag) for pt in z],colour)


def _spot(p, c, r, colour):
    p.dot(c.real,c.imag,r,colour)


def _leg(p,q,near):
    hip,knee,ankle = (q[k] for k in ('hip','knee','ankle'))
    thigh = (knee-hip)/171
    calf = (ankle-knee)/177
    cloth = '#31245f' if near else '#59295f'
    skin = '#bd5542' if near else '#822e51'
    _limb(p,hip,knee,38,19,cloth)
    _limb(p,knee,ankle,18,12,skin)
    _limb(p,knee+calf*14,knee+calf*66,17,20,skin)
    _limb(p,knee+calf*41,knee+calf*135,20,12,skin)
    if near:
        _shape(p,knee,[(12,-16),(70,-21),(109,-13),(65,-11),(30,-10)],'#f88252',calf)
    _limb(p,knee+calf*117,ankle,16,13,SALT if near else '#eab598')
    for v in (113,124):
        _shape(p,knee,[(v,-17),(v+6,-17),(v+6,17),(v,17)],'#f74f48',calf)
    _limb(p,hip,hip+thigh*99,42,29,INK if near else DUSK)
    if near:
        _shape(p,hip,[(23,34),(101,26),(130,16),(90,15)],'#7250a1',thigh)
        _shape(p,hip,[(8,33),(105,14),(85,13)],SALT,thigh)
    _limb(p,knee-6*thigh,knee+8*calf,19,18,cloth)
    # Two-colour athletic tape. The lozenge is the observed knee, not
    # an invisible ground-truth channel.
    _shape(p,knee,[(-4,-14),(8,-14),(4,14),(-8,14)],
           '#c2a2ff' if near else '#9563ec',thigh)
    _shoe(p,q['toe'],q['rot'],near)


def _arm(p,q,near):
    shoulder,elbow,wrist = (q[k] for k in ('shoulder','elbow','wrist'))
    upper = (elbow-shoulder)/111
    fore = (wrist-elbow)/103
    skin = '#be5642' if near else '#822e51'
    textile = '#f94440' if near else '#ae3156'
    sleeve = '#322661' if near else '#4b2257'
    _limb(p,shoulder,elbow,21,15,skin)
    _limb(p,shoulder,shoulder+upper*36,24,20,textile)
    _shape(p,shoulder,[(32,21),(32,-21),(38,-21),(38,21)],SALT if near else '#e5a17b',upper)
    _limb(p,elbow,wrist,16,10,sleeve)
    _limb(p,elbow-upper*13,elbow,17,16,sleeve)
    _shape(p,elbow,[(9,-15),(65,-13),(80,-7),(31,-7)],'#66407d',fore)
    if near:
        _shape(p,shoulder,[(-12,-7),(5,-7),(12,7),(-5,7)],'#fff68a',upper)
        _shape(p,elbow,[(-11,-9),(4,-9),(11,9),(-4,9)],'#47d8ff',fore)
    else:
        _spot(p,elbow,8,'#6688fa')
    # Relaxed, bent fingers; the thumb follows the palm instead of
    # standing straight out like a baton.
    hand = fore*_direction(-8)
    _limb(p,wrist,wrist+hand*29,10,13,skin)
    _shape(p,wrist,[(17,-9),(34,-12),(43,-7),(42,-1),(35,11),(19,12)],skin,hand)
    _limb(p,wrist+hand*(11-6j),wrist+hand*(24-13j),6,6,skin)
    if near:
        for a in (27,33):
            _shape(p,wrist,[(a,4),(a+5,-2),(a+3,7)],'#8d3240',hand)
        _shape(p,wrist,[(11,-9),(21,-16),(31,-12),(27,-8)],'#ef9460',hand)
        _limb(p,wrist-8*fore,wrist+4*fore,13,12,INK)
        _spot(p,wrist,10,INK)
        _spot(p,wrist,7,'#ffb313')
    else:
        _limb(p,wrist-6*fore,wrist+4*fore,11,11,'#63345b')


def _head(p,q,f):
    head = q['head']
    def shape(pts,c):
        _shape(p,head,pts,c)
    _spot(p,head-19-30j,27,INK)
    _spot(p,head-5j,41,'#c65a43')
    shape([(26,-28),(38,-16),(42,-6),(51,3),(42,6),(40,19),
           (36,28),(27,30),(3,21)],'#c65a43')
    shape([(21,14),(41,11),(39,16),(32,17)],'#812d40')
    shape([(25,16),(37,13),(33,16)],SALT)
    p.oval(head.real-5,head.imag-21,44,37,INK)
    shape([(-42,-25),(14,-11),(2,2),(-16,15),(-29,19),(-42,8)],INK)
    shape([(-43,-31),(-12,-43),(29,-36),(60,-22),(25,-25),(-16,-30)],'#ffb73e')
    shape([(-43,-32),(-13,-37),(1,-36),(-42,-25)],'#fb5c3c')
    shape([(-5,-12),(42,-11),(43,-6),(37,0),(26,2),(19,-6),(-6,-7)],INK)
    shape([(22,-10),(39,-10),(37,-5),(28,-4)],'#73ecfc')
    p.oval(head.real,head.imag,8,11,'#f89362')
    _spot(p,head,5,'#95ffbb')
    shape([(-7,-13),(17,-13),(21,-10),(-3,-9)],'#78437a')
    _spot(p,head-42-34j,8,'#ff6236')
    shape([(-43,-38),(-73,-51),(-117,-49-6*sin(tau*f/24)),(-79,-44),(-41,-33)],'#ffb940')


def _runner(p, f, b, x):
    q = pose(f,b,x)
    audit_rig(f,b,x,q)
    head, sh, hip = q['head'],q['chest'],q['hip']
    _leg(p,q['far'],False)
    _arm(p,q['far'],False)
    # The hair trails the head through a delayed arc, not a rigid translation.
    for i in range(22):
        t = i/21
        r = 5+24*sin(t**.8*3.12)
        c = head+complex(-39-142*t,-36+29*t+18*t*sin(tau*(f-10*t)/24))
        _spot(p,c,r,INK)
        if i in (4,9,14):
            _spot(p,c+complex(-5, r*.53),r*.63,INK)
    trail = [head+complex(-52-114*u,-49+28*u+15*u*sin(tau*(f-10*u)/24))
             for u in (0, .22, .46, .6, .84, 1)]
    p.line([(a.real,a.imag) for a in trail],'#6b3767',2)
    _limb(p,sh+(8+3j),head+(-9+9j),18,16,'#a64540')
    v = sh-hip
    def body(points,c):
        _shape(p,hip,[(a+v.real*r,v.imag*r) for a,r in points],c)
    _limb(p,hip-18j,sh,35,40,'#d8453a')
    body([(-38,.03),(-35,.36),(-48,.78),(-25,1.14),(-3,1.19),
          (27,1.11),(52,.84),(50,.72),(32,.51),(42,.06)],'#ff7037')
    body([(-37,.2),(-39,.36),(46,.76),(36,.58)],'#ffb146')
    body([(-34,.31),(-44,.71),(-30,.99),(-22,.53)],'#f33638')
    body([(-35,1.02),(-8,1.2),(27,1.11),(36,1.01),(0,1.06)],SALT)
    body([(13,.72),(46,.81),(23,.7)],SALT)
    _leg(p,q['near'],True)
    # The running belt and its clasp move with the pelvic centre.
    _shape(p,hip,[(-32,-51),(34,-43),(39,-13),(-39,-17)],'#f85b39')
    _shape(p,hip,[(-42,-25),(39,-22),(41,6),(-42,9)],INK)
    _shape(p,hip,[(-41,-10),(37,-10),(39,2),(-42,3)],'#75468a')
    _shape(p,hip,[(-12,-6),(12,-6),(12,6),(-12,6)],'#ff3976')
    _shape(p,hip,[(-7,-2),(7,-2),(7,2),(-7,2)],INK)
    _arm(p,q['near'],True)
    _head(p,q,f)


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
