"""Highwire: a cat, a rolling star and a change of supporting paw."""
from functools import lru_cache
from math import cos, sin, pi, tau

import numpy as np
from PIL import Image

from lab.paint import Paint, ease

INK = '#182840'
GOLD = '#ffbb4f'
CREAM = '#fff1c1'
RUBY = '#e63f37'
FUR = '#f78932'
FLOOR = 918


def star(p,x,y,r,c,n=5,angle=-pi/2):
    pts=[]
    for i in range(2*n):
        a=angle+i*pi/n
        d=r if not i%2 else r*.42
        pts.append((x+d*cos(a),y+d*sin(a)))
    p.poly(pts,c)


def strand(p,pts,colour,width):
    p.line(pts,colour,width)
    for a in pts:
        p.dot(*a,width/2,colour)


@lru_cache(maxsize=1)
def theatre():
    # Keep the open upper lane clear to show the entire rolling star.
    y=np.arange(1080*2,dtype='f')[:,None,None]/2160
    a=np.array([15,55,80]); b=np.array([37,114,121])
    im=np.broadcast_to((1-y)*a+y*b,(2160,3840,3)).astype(np.uint8).copy()
    p=Paint(Image.fromarray(im))
    for j in range(2):
        def xy(x,y):
            return (x if not j else 1920-x,y)
        def shape(pts,col):
            p.poly([xy(*v) for v in pts],col)
        def chain(pts,col,w):
            p.line([xy(*v) for v in pts],col,w)
        for i in range(4):
            x=170+84*i
            shape([(x,-1),(x+44,-1),(x+312,926),(x+152,926)],'#215e69')
        # Hanging starbursts and strands of brass beads.
        for k,(x,y,r) in enumerate(((375,151,53),(291,305,33),(456,401,39),
                                    (329,671,50),(536,753,30))):
            chain([(x,0),(x,y-r)],'#e6a94b',2)
            for t in range(32,y-r,58):
                p.dot(*xy(x,t),5,'#ecb05a')
            star(p,*xy(x,y),r,'#e9a251',4)
            star(p,*xy(x,y),r*.61,CREAM,4)
        for x,y,r in ((502,223,7),(402,306,5),(352,364,11),(427,596,5),
                      (558,623,6),(547,837,12),(380,782,6),(290,521,5),
                      (506,579,6),(673,801,9),(564,452,7)):
            star(p,*xy(x,y),r,CREAM,4)
        # Three hanging velvet folds and a tasselled tie.
        shape([(0,0),(326,0),(288,214),(236,394),(164,574),(252,940),(0,940)],INK)
        for i,c in enumerate(('#96264b','#cb3744','#96264b','#b02e43','#712649','#af334b')):
            u=310-45*i
            shape([(0,0),(u,0),(u*.8,201),(u*.67,365),(u*.47,536),
                   (u*.78,928),(0,928)],c)
        for dy in (0,10):
            pts=[xy(319*cos(k*pi/172),dy+145*sin(k*pi/172)-45) for k in range(86)]
            p.line(pts,GOLD if not dy else '#f28e50',5)
        chain([(6,554),(146,529),(187,495)],GOLD,26)
        chain([(6,544),(146,519),(187,485)],CREAM,4)
        for x,y in ((165,509),(197,542)):
            chain([(147,527),(x,y+60)],GOLD,5)
            shape([(x,y+58),(x-18,y+114),(x,y+117),(x+18,y+114)],GOLD)
            p.dot(*xy(x,y+55),10,CREAM)
        for i in range(3):
            p.dot(*xy(400+33*i,870),5,'#a1b98e')
    # Rounded boards and dark floor below the contact line.
    p.box(0,916,1920,192,0,INK)
    for x in range(0,1980,82):
        p.poly([(x,949),(x+40,949),(x+91,1080),(x-51,1080)],'#243552')
    p.box(420,918,1080,220,93,'#142238')
    for i in range(22):
        x=487+i*45
        p.poly([(x,938),(x+45,938),(x+45+16*sin(i),1080),(x+16*sin(i-1),1080)],
               '#9b2b46' if i%2 else '#ec5141')
    p.box(414,918,1092,52,19,'#70304a')
    p.box(413,918,1094,43,15,'#e6933d')
    p.box(413,918,1094,9,4,'#ffeb53')
    for x in range(449,1495,32):
        p.dot(x,943,6,'#ffe8a9')
    for x in range(490,1440,94):
        star(p,x,1022,27,GOLD)
        star(p,x,1019,17,CREAM)
    return p.im


def boot(p,x,bottom,s):
    # Flat mint running sole, with a separate, visible toecap.
    p.box(x-58,bottom-44,116,37,16,INK)
    p.box(x-54,bottom-44,108,32,16,'#c23644')
    p.oval(x+s*29,bottom-37,31,23,INK)
    p.oval(x+s*29,bottom-37,26,19,RUBY)
    p.oval(x+s*40,bottom-44,8,4,'#ffa165')
    p.box(x-35,bottom-77,70,53,11,INK)
    p.box(x-30,bottom-72,60,47,8,RUBY)
    p.box(x-39,bottom-85,78,21,9,INK)
    p.box(x-34,bottom-82,68,14,6,GOLD)
    for y in (-58,-48,-38):
        p.line([(x-12,bottom+y),(x+12,bottom+y)],CREAM,4)
    p.box(x-63,bottom-18,126,17,4,INK)
    p.box(x-61,bottom-14,122,13.5,2,'#34efa1')


def sun(p,x,y):
    # A painted circus ball: its blue rosette turns as it rolls along the rail.
    a=(x-644)/70
    p.dot(x,y,70,INK)
    p.dot(x,y,65,CREAM)
    for i in range(6):
        t=a+i*tau/6
        edge=[(x+64*cos(t+k*pi/120),y+64*sin(t+k*pi/120)) for k in range(21)]
        p.poly([(x,y),*edge],RUBY)
    for r,c in ((47,INK),(43,GOLD),(39,'#863742')):
        p.dot(x,y,r,c)
    star(p,x,y,37,CREAM,5,a)
    p.dot(x,y,18,INK)
    p.dot(x,y,13,'#04d5fe')


def acrobat(p,f,x,y,boots,u):
    # A hand-cut cat: the sweeping tail and toes anticipate the leap.
    sway=sin(f*tau/75)
    tail=[(x+98,y+315)]
    for i in range(1,49):
        t=i/48
        tail.append((x+97+236*sin(t*pi*.8)+41*t*sway,
                     y+321+56*sin(t*6.1)-148*t*t+55*t*cos(f*.055)))
    strand(p,tail,INK,49)
    strand(p,tail,FUR,39)
    for i in (15,26,36,46):
        strand(p,tail[i-3:i],'#b04c36' if i!=46 else CREAM,39)
    for j,(bx,by) in enumerate(boots):
        s=2*j-1
        knee=(.46*x+.54*bx+s*(30+(.1*(FLOOR-by))),.48*(y+353)+.52*(by-55))
        leg=[(x+50*s,y+326),knee,(bx,by-51)]
        strand(p,leg,INK,61)
        strand(p,leg,'#543762',49)
        strand(p,leg[:2],'#704276',49)
        p.dot(*knee,13,GOLD)
        p.dot(*knee,7,'#c74e3d')
        boot(p,bx,by,s)
    # Upturned gloves hold the plank, clear of the ears.
    for s in (-1,1):
        hand=(x+s*248,y+34)
        arm=[(x+s*79,y+241),(x+s*192,y+198+7*sway*s),hand]
        strand(p,arm,INK,61)
        strand(p,arm,'#b1344b',51)
        strand(p,arm[1:],RUBY,49)
        p.oval(hand[0],y+42,38,34,INK)
        p.oval(hand[0],y+42,33,29,CREAM)
        p.oval(hand[0]-s*31,y+47,17,13,INK)
        p.oval(hand[0]-s*29,y+47,15,10,CREAM)
        p.box(hand[0]-28,y+63,68,21,9,INK)
        p.box(hand[0]-25,y+66,62,14,6,GOLD)
    p.box(x-102,y+211,204,150,50,INK)
    p.box(x-96,y+215,192,140,47,'#ce3641')
    p.poly([(x-63,y+219),(x,y+307),(x+63,y+219)],CREAM)
    for s in (-1,1):
        p.line([(x+s*66,y+225),(x+s*65,y+273),(x+s*20,y+304)],GOLD,6)
        for j in range(2):
            p.dot(x+75*s,y+277+19*j,6,GOLD)
    p.box(x-99,y+302,198,31,8,INK)
    p.box(x-94,y+310,188,4,2,GOLD)
    for r,c in ((30,INK),(26,GOLD),(20,INK),(15,'#ab61ff')):
        p.dot(x,y+317,r,c)
    for s in (-1,1):
        def ear(a,c):
            p.poly([(x+s*132,y+124),(x+s*(128-a),y+38+a),
                    (x+s*(34+a),y+72+a),(x+s*40,y+128)],c)
        ear(0,INK)
        ear(8,FUR)
        p.poly([(x+s*108,y+106),(x+s*113,y+62),(x+s*69,y+87)],'#a54741')
    p.oval(x,y+147,141,105,INK)
    p.oval(x,y+147,135,99,FUR)
    for s in (-1,1):
        p.oval(x+58*s,y+178,69,56,CREAM)
    p.poly([(x-31,y+52),(x,y+91),(x+31,y+52)],'#c05831')
    for s in (-1,1):
        p.poly([(x+s*48,y+57),(x+s*51,y+87),(x+s*75,y+64)],'#c05831')
        ax=x+57*s
        blink=min(1,min(abs(f-t) for t in (33,115,189,263))/4)
        p.oval(ax,y+136,25,2+29*blink,INK)
        if blink>.45:
            p.dot(ax-7+10*u,y+129,8,CREAM)
            p.dot(ax+6+8*u,y+145,4,GOLD)
        p.oval(x+98*s,y+171,19,10,'#ee7550')
        for i in range(3):
            p.line([(x+113*s,y+170+10*i),(x+s*(172+4*sway),y+158+22*i)],INK,3)
            p.dot(x+63*s+14*sin(2*i),y+188+8*cos(i*2),3,'#bd6a47')
        p.line([(x,y+173),(x+s*8,y+186),(x+s*22,y+188),(x+s*34,y+181)],INK,5)
        p.poly([(x,y+248),(x+46*s,y+224),(x+44*s,y+274)],INK)
        p.poly([(x,y+248),(x+41*s,y+232),(x+39*s,y+266)],'#269a9d')
    p.dot(x,y+248,12,INK)
    p.dot(x,y+248,8,GOLD)
    p.oval(x,y+162,23,19,INK)
    p.oval(x,y+162,16,12,'#ff1996')
    p.box(x-362,y,724,23,10,INK)
    p.box(x-357,y+4,714,14,6,GOLD)
    p.box(x-351,y+5,702,3,1,CREAM)
    for s in (-1,1):
        p.dot(x+s*352,y+10,15,INK)
        p.dot(x+s*352,y+10,10,RUBY)


def pose(f,b):
    t=min(1,max(0,(f-120)/60))
    u=ease(f,120,180)
    jump=4*t*(1-t)*b['jump_px']
    x=884+152*u
    coil=sin(pi*ease(f,84,120))**2+sin(pi*ease(f,180,216))**2
    y=306-jump+51*coil+4*sin(f*tau/75)
    left=36*u+(49+10*sin(f*.09))*ease(f,180,220)
    right=36*(1-u)+(49+10*sin(f*.09))*(1-ease(f,80,120))
    boots=[(788+132*u,FLOOR-left-jump),(1000+132*u,FLOOR-right-jump)]
    # The ball crosses the beam on the leap, rocking gently on either side.
    bx=x+b['ball_offset_px']*(2*u-1)+21*sin(f*tau/97)
    return x,y,bx,boots,u


def draw(f,b):
    x,y,bx,boots,u=pose(f,b)
    p=Paint(theatre().copy())
    acrobat(p,f,x,y,boots,u)
    sun(p,bx,y-70)
    return p.finish()
