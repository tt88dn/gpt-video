"""Cadenza: a paper cellist playing for the midnight garden."""
from functools import lru_cache
from math import cos, sin, tau, pi, sqrt, hypot, radians
import numpy as np
from PIL import Image
from lab.paint import Paint, arc

INK, BLACK, VIOLET = '#181834', '#100f27', '#392d58'
BRASS, GOLD, LIGHT = '#c77d4f', '#f5b960', '#ffde92'
MAROON, RED, CLAY, ORANGE = '#4a1d36', '#78233b', '#bd422d', '#ee7133'
BROWN, SKIN, LIP, BLOOM = '#90404b', '#dc8059', '#ad2943', '#f1a56b'
LEAF, TEAL, GREEN, MINT = '#093442', '#0a5458', '#167c76', '#67b5a5'
BERRY, LIME, BLUE = '#fe2d9b', '#9ae330', '#256dfa'
STRING, HAIR = '#59c0e3', '#fff4d2'


def curve(a,b,c,d,n=30):
    out = []
    for i in range(n+1):
        u = i/n
        v = 1-u
        out.append(tuple(v**3*w + 3*u*v*(v*x+u*y) + u**3*z
                         for w,x,y,z in zip(a,b,c,d)))
    return out


def star(p,x,y,r,c,h=1):
    p.poly([(x+cos(i*pi/4)*w,y+sin(i*pi/4)*w*h)
            for i in range(8) for w in (r if i%2==0 else .28*r,)],c)


def flower(p,x,y,r):
    for j in range(7):
        t = j*tau/7
        p.poly(arc(x+r*cos(t)*.55,y+r*sin(t)*.55,r*.52,r*.28,t),CLAY if j%2 else RED)
        p.line([(x,y),(x+r*cos(t)*.8,y+r*sin(t)*.8)],ORANGE,2)
    p.dot(x,y,r*.31,GOLD)
    p.dot(x,y,r*.14,RED)


@lru_cache(maxsize=1)
def garden():
    # Three deep planes, a proscenium and the parquet ellipse.
    p = Paint(Image.new('RGB',(3840,2160),INK))
    for i,(r,c) in enumerate([(870,'#282350'),(782,'#38386a'),(665,'#614476'),
                               (561,'#ad576d'),(478,'#ee905b')]):
        p.dot(960,742,r,c)
    for r in (814,800,706,696,601,513):
        p.line(arc(960,742,r,r,0,420),BRASS,2)
    rng = np.random.default_rng(22)
    for x,y,r in rng.uniform([180,8,1],[1740,710,4],(171,3)):
        if hypot(x-960,y-742)<804:
            if r>3.6:
                star(p,x,y,2.7*r,GOLD,1.45)
            else:
                p.dot(x,y,r,LIGHT)
    for k in range(70):
        t = tau*k/70
        p.dot(960+757*cos(t),742+757*sin(t),4,BRASS)
    for s in (-1,1):
        # The cut hills echo the cello waist.
        for j,col in enumerate(('#473261','#213057','#1c2142')):
            x = 960+s*(790-105*j)
            p.oval(x,870,635-47*j,388-j*74,col)
        for j in range(6):
            x=960+s*(397+j*50)
            y=819+j*14
            p.oval(x,y,75,110+27*j,'#1d1b3a')
        for i in range(3):
            x=960+s*(772-44*i)
            p.box(x-13,0,26,851,0,BLACK)
            p.line([(x,0),(x,830)],BRASS,2)
        for i in range(3):
            x = 960+s*(478+i*88)
            y = (238,332,193)[i]
            p.line([(x,0),(x,y)], GOLD,2)
            for k in (38,53,115):
                p.dot(x,y-k,6,GOLD)
            for r,c in ((35,BRASS),(32,INK),(27,VIOLET)):
                p.dot(x,y,r,c)
            star(p,x,y,18,LIGHT,1.28)
        # Velvet borders with gold vines.
        for j,c in enumerate((MAROON,RED,MAROON,'#321830')):
            x = 960+s*(634+61*j)
            p.poly([(x-33*s,0),(x+s*239,0),(x+s*272,1050),(x+s*55,1050)] +
                   curve((x+s*55,1050),(x-43*s,849),(x+335*s,625),(x-33*s,0)),c)
            p.line(curve((x+s*55,1050),(x-43*s,849),(x+335*s,625),(x-33*s,0)),BRASS,3)
        for i in range(3):
            x=960+s*(864+i*40)
            p.line([(x,0),(x,670)],'#6b2c40',4)
    p.box(0,851,1920,229,0,'#301e3d')
    for i in range(-14,15):
        p.line([(960+i*72,851),(960+i*120,1080)],'#6c3446',3)
    p.oval(960,950,701,109,BLACK)
    p.oval(960,951,668,92,'#864247')
    p.oval(960,951,651,86,GOLD)
    p.oval(960,951,644,83,'#642c40')
    p.oval(960,956,565,65,'#4a2339')
    p.oval(940,965,342,31,MAROON)
    for s in (-1,1):
        for i in range(13):
            x=960+s*(746-i*16)
            y=1098
            a=(-.76+i*.11)*s
            r=220+66*cos(i*4)
            cx,cy=x+r*sin(a),y-r*cos(a)
            p.poly(arc(cx,cy,55,r,a),[LEAF,TEAL,'#13415a'][i%3])
            p.line([(x,y),(cx+(r-6)*sin(a),cy-(r-6)*cos(a))],GREEN,3)
        for j in range(4):
            x=960+s*(536+j*75)
            y=763-j*98
            stem = curve((960+s*810,1100),(x+65*s,y+125),(x-71*s,y+132),(x,y))
            p.line(stem,GREEN,8)
            p.line(stem,MINT,2)
            for k in range(6):
                u,v=stem[7+k*3]
                a=s*(.42 if k%2 else -.68)
                p.poly(arc(u+46*sin(a),v-46*cos(a),17,50,a),GREEN if k%2 else TEAL)
                p.line([(u,v),(u+78*sin(a),v-78*cos(a))],MINT,2)
            flower(p,x,y,42+7*j)
        for j in range(5):
            x=960+s*(650+j*83)
            flower(p,x,917+89*sin(j*2.9+1.2),37+16*cos(j))
        for j in range(3):
            x=960+s*(693+97*j)
            p.poly(arc(x,1050,42,150,.9*s),LEAF)
            p.line([(x-110*s,1145),(x+106*s,965)],GREEN,4)
    return p.im


def portrait(p,phase,sx,sy):
    # Stool, skirt and shoes. The hips stay seated as the shoulders sway.
    p.box(636,668,481,60,26,BLACK)
    p.box(645,677,462,10,4,BRASS)
    for i in (666,1102):
        p.box(i,714,26,248,10,BLACK)
        p.box(i,899,26,27,4,BRASS)
    for s in (-1,1):
        x = 895+s*234
        p.box(x-32,841,64,111,26,BROWN)
        p.oval(x+34*s,944,82,24,INK)
        p.oval(x+35*s,938,81,20,BLACK)
        p.dot(x+63*s,925,10,GOLD)
        p.box(x-32,893,65,9,4,GOLD)
    p.poly(curve((788,506),(532,541),(708,704),(523,883))+
           curve((523,883),(624,968),(920,875),(966,858))+
           curve((966,858),(1114,898),(1282,947),(1321,875))+
           curve((1321,875),(1159,764),(1273,479),(948,516)),LEAF)
    for i in range(8):
        x = 545+105*i
        p.poly(curve((854+i*12,506),(x,565),(x+109,712),(x,879))+
               curve((x,879),(x+171,811),(x+37,665),(870+i*12,509)),
               TEAL if i%2 else GREEN)
        p.line(curve((854+i*12,506),(x,565),(x+109,712),(x,879)),MINT,3)
        star(p,x+38,859,10,GOLD,1.6)
    p.line(curve((531,875),(691,958),(880,857),(983,853)),GOLD,6)
    # Hair, neckline and a column of golden clasps.
    cx,cy = sx+90,sy-151+4*sin(phase*2)
    p.oval(cx-22,cy+31,106,139,BLACK)
    p.oval(cx-86,cy-88,68,70,BLACK)
    p.oval(cx-88,cy-91,54,54,VIOLET)
    p.oval(cx-87,cy-82,51,53,BLACK)
    p.line([(cx-138,cy-16),(cx-53,cy-129)],GOLD,9)
    for dx,dy,r in [(-143,-54,25),(-124,-85,24),(-93,-110,21),(-59,-127,14)]:
        flower(p,cx+dx,cy+dy,r)
    p.poly([(cx-30,cy+38),(cx+37,cy+38),(cx+37,sy-41),(cx+97,sy-23),
            (cx,sy+138),(cx-139,sy-12),(cx-30,sy-44)],SKIN)
    p.poly([(cx-30,cy+38),(cx+37,cy+38),(cx+37,cy+98),(cx-30,cy+121)],BROWN)
    p.poly([(sx-33,sy-16),(cx-58,sy-35),(cx+20,sy+35),(cx+61,sy-35),
            (cx+133,sy-14),(995,591),(761,564)],TEAL)
    p.poly([(sx-33,sy-16),(cx-58,sy-35),(cx+20,sy+35),(909,535),(768,541)],GREEN)
    p.line([(cx-58,sy-35),(cx+20,sy+35),(cx+61,sy-35)],GOLD,11)
    for y in range(56,163,25):
        p.dot(cx+20,sy+y,7,GOLD)
    p.line([(772,521),(957,529)],INK,37)
    p.line([(772,521),(957,529)],GOLD,9)
    # Closed eyes are drawn curves, not photographs or inferred anatomy.
    p.oval(cx+9,cy,83,96,SKIN)
    p.oval(cx-69,cy+22,20,23,SKIN)
    p.dot(cx-77,cy+24,9,BROWN)
    p.oval(cx+27,cy+32,65,64,SKIN)
    p.poly(curve((cx-78,cy+14),(cx+2,cy-14),(cx-15,cy-44),(cx+63,cy-57))+
           curve((cx+63,cy-57),(cx+20,cy-172),(cx-153,cy-86),(cx-78,cy+14)),BLACK)
    p.line(curve((cx-93,cy-26),(cx-44,cy-79),(cx+25,cy-109),(cx+74,cy-53)),VIOLET,11)
    p.line(curve((cx-97,cy-32),(cx-33,cy-105),(cx+29,cy-126),(cx+77,cy-54)),BRASS,4)
    for x in (cx+3,cx+64):
        p.line(curve((x-19,cy-2),(x-8,cy-13),(x+5,cy-9),(x+12,cy-7)),BROWN,5)
        p.line(curve((x-18,cy+14),(x-12,cy+22),(x+6,cy+24),(x+13,cy+14)),INK,6)
        p.line([(x-12,cy+19),(x-24,cy+12)],INK,4)
    p.oval(cx-10,cy+41,18,9,'#cb5452')
    p.poly([(cx+41,cy+13),(cx+52,cy+41),(cx+37,cy+41)],BROWN)
    p.line(curve((cx+12,cy+54),(cx+23,cy+63),(cx+33,cy+63),(cx+46,cy+55)),LIP,6)
    p.dot(cx-74,cy+39,9,GOLD)
    pendant = cx-74+10*cos(phase),cy+83-1.2*cos(phase)**2
    p.line([(cx-74,cy+39),pendant],LIGHT,3)
    star(p,*pendant,13,LIGHT,1.56)


def band(p,a,b,width,c):
    p.line([a,b],c,width)
    for u in (a,b):
        p.dot(*u,width/2,c)


def jewel(p,o,r,c):
    for z,fill in ((r+6,INK),(r+4,LIGHT),(r+2,INK),(r,c)):
        p.dot(*o,z,fill)


def cello(p,xy):
    def line(points,col,w):
        p.line([xy(*pt) for pt in points],col,w)
    def poly(points,col):
        p.poly([xy(*pt) for pt in points],col)
    def box(x,y,w,h,col):
        poly([(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)],col)
    line([(0,261),(0,410)],BLACK,14)
    line([(0,261),(0,410)],GOLD,5)
    p.oval(*xy(0,410),21,6,INK)
    # Outline of one half; reflect the bent bouts, waist and corners.
    edge = (curve((0,-201),(66,-201),(168,-190),(137,-104))+
            curve((137,-104),(133,-85),(120,-76),(149,-70))+
            curve((149,-70),(85,-68),(82,44),(159,53))+
            curve((159,53),(142,66),(153,71),(166,84))+
            curve((166,84),(253,214),(150,303),(0,303)))
    for i,col in [(1.06,INK),(1.035,MAROON),(1.01,GOLD),(.99,RED),(.96,ORANGE),(.936,CLAY)]:
        poly([(s*i*x,(y-50)*i+50) for s in (-1,1) for x,y in
              (edge if s<0 else reversed(edge))],col)
    for s in (-1,1):
        line([(s*x*.91,(y-50)*.91+50) for x,y in edge],GOLD,3)
        line([(s*x*.89,(y-50)*.89+50) for x,y in edge],RED,2)
        for j in range(4):
            off=21+j*11
            line(curve((s*off,-159),(s*(off+61),-76),(s*(off-17),55),(s*(off+33),254)),ORANGE,2)
        # Sound holes.
        line(curve((s*91,-51),(s*47,-59),(s*98,93),(s*61,83)),MAROON,13)
        line([(s*55,21),(s*97,12)],MAROON,6)
        p.dot(*xy(s*91,-51),12,MAROON)
        p.dot(*xy(s*61,83),12,MAROON)
        for x,y in ((76,214),(116,177),(81,-149)):
            star(p,*xy(s*x,y),11,GOLD,1.25)
        for r in (44,38,32):
            line([(s*(100+r*cos(a)),130+r*sin(a)) for a in np.linspace(-1.8,2.5,65)],ORANGE,3)
    # Peghead and fingerboard.
    poly([(-27,-420),(27,-420),(48,-65),(-48,-65)],MAROON)
    poly([(-22,-426),(22,-426),(45,-65),(-45,-65)],INK)
    for i in range(4):
        s=1 if i%2 else -1
        line([(0,-416+i*20),(49*s,-416+i*20)],BRASS,10)
        p.dot(*xy(49*s,-416+i*20),14,MAROON)
        p.dot(*xy(49*s,-416+i*20),10,GOLD)
    for r,col in [(37,MAROON),(33,GOLD),(30,CLAY),(23,RED),(19,ORANGE),(14,RED),(8,GOLD)]:
        p.dot(*xy(0,-446),r,col)
    poly([(-45,-73),(45,-73),(58,100),(-58,100)],INK)
    poly([(-58,77),(58,77),(34,241),(0,292),(-34,241)],MAROON)
    poly([(-48,89),(48,89),(27,239),(0,280),(-27,239)],INK)
    line([(0,143),(0,243)],BRASS,4)
    star(p,*xy(0,188),22,GOLD,1.4)
    box(0,69,69,9,GOLD)
    for i in (-47,47):
        box(i,90,10,18,GOLD)
    for x in (-39,-16,16,39):
        line([(x*.45,-366),(x,-100),(x,71),(x*.81,116)],STRING if abs(x)==16 else BRASS,
             9 if abs(x)==16 else 4)
        p.dot(*xy(x*.81,116),7,GOLD)
    for pt in ((-100,-115),(-100,130),(100,130)):
        jewel(p,xy(*pt),12,BLUE)


def draw(f,b):
    phase = tau*f/240
    lean = radians(-5.6)*sin(phase)
    c,s=cos(lean),sin(lean)
    def xy(x,y):
        return 1060+c*x-s*(y-410),980+s*x+c*(y-410)
    p=Paint(garden().copy())
    sx,sy=757-18*sin(phase),351+5*sin(2*phase)
    portrait(p,phase,sx,sy)
    pos=-370-106*cos(phase*2)
    shoulder=(sx,sy)
    wrist=xy(pos-12,-72)
    grip=xy(pos+58,-36)
    dx,dy=wrist[0]-sx,wrist[1]-sy
    reach=hypot(dx,dy)
    u=(181**2-152**2+reach**2)/(2*reach)
    v=sqrt(181**2-u**2)
    elbow=(sx+(dx*u-dy*v)/reach,sy+(dy*u+dx*v)/reach)
    # Far arm holds the neck; its fingers wrap the near edge after the cello.
    far=xy(26,-240+14*cos(2*phase))
    arm=xy(131,-131)
    band(p,(sx+186,sy+14),arm,78,LEAF)
    band(p,arm,far,60,TEAL)
    band(p,arm,far,43,MINT)
    cello(p,xy)
    p.oval(*far,32,41,SKIN)
    for j in range(4):
        a,b1=xy(37,-265+17*j+14*cos(2*phase)),xy(-7+4*j,-277+18*j+14*cos(2*phase))
        band(p,a,b1,17,BROWN)
        band(p,a,b1,13,SKIN)
        p.dot(*b1,5,BLOOM)
    # Ferrules at the ends, two inner strings, one foreground crossing.
    def bow(points,col,w):
        p.line([xy(*a) for a in points],col,w)
    right=pos+684
    for dy1,col,w in [(0,INK,18),(0,HAIR,11)]:
        bow([(pos,dy1),(right,dy1)],col,w)
    back=-16 if f>=b['change'] else 16
    bow([(back,-15),(back,15)],STRING,9)
    for i,col in [(17,INK),(11,BRASS),(5,GOLD)]:
        bow(curve((pos,-36),(pos+168,-20),(right-173,-22),(right,-36)),col,i)
    for x in (pos,right):
        bow([(x,-36),(x,-2)],INK,20)
        bow([(x,-36),(x,-2)],GOLD,11)
        jewel(p,xy(x,-9),10,LIME)
    bow([(pos+23,-28),(pos+96,-28)],INK,39)
    bow([(pos+27,-25),(pos+95,-25)],GOLD,26)
    # Jacket, cuff, hands and four rose stones on the bowing arm.
    for a,b1,r in ((shoulder,elbow,83),(elbow,wrist,63)):
        band(p,a,b1,r+10,INK)
        band(p,a,b1,r,TEAL)
        band(p,a,b1,r-15,GREEN)
        band(p,a,b1,r-32,TEAL)
    for t in (.24,.38,.52):
        x,y = (a+t*(b1-a) for a,b1 in zip(shoulder,elbow))
        star(p,x,y,9,MINT,1.2)
    band(p,wrist,grip,44,BROWN)
    band(p,wrist,grip,38,SKIN)
    p.oval(*grip,32,24,SKIN)
    for j in range(4):
        x=pos+41+j*13
        a,b1=xy(x,-42),xy(x-6,-15-(j-1)**2*1.9)
        band(p,a,b1,14,BROWN)
        band(p,a,b1,10,SKIN)
        p.dot(*b1,4,BLOOM)
    for x,y in (shoulder,elbow,wrist):
        p.dot(x,y,27,LEAF)
        p.dot(x,y,24,GOLD)
        p.dot(x,y,21,TEAL)
        jewel(p,(x,y),11,BERRY)
    jewel(p,grip,10,BERRY)
    return p.finish()
