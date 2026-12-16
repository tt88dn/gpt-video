"""Shelfmark: one lesson inside Inkwhisk, a fictional animated print catalogue."""
from functools import lru_cache
from math import cos, sin, pi, tau

from PIL import Image, ImageDraw, ImageFont

from lab.paint import Paint, SS, ease

INK = '#201535'
PAPER = '#fffaf0'
SKY = '#4531ad'
CREAM = '#fff2b9'
ORANGE = '#ff733d'
SEA = '#087768'
GRAPE = '#573bc9'


@lru_cache(maxsize=24)
def _font(size):
    return ImageFont.load_default(size=size*SS)


def _label(p, x, y, text, size, colour=INK, weight=0, anchor='lm'):
    p.d.text(p.xy(x,y),text,fill=colour,font=_font(size),anchor=anchor,
             stroke_width=round(weight*SS),stroke_fill=colour)


def _spark(p,x,y,r,colour):
    p.poly([(x+cos(k*pi/4)*r*(.25 if k%2 else 1),
             y+sin(k*pi/4)*r*(.25 if k%2 else 1)*1.32) for k in range(8)],colour)


@lru_cache(maxsize=1)
def _window():
    bg = Image.new('RGB',(1920*SS,1080*SS),'#b29bf3')
    p = Paint(bg)
    for k in range(5):
        p.d.ellipse([p.xy(-796-k*32,-416-k*32),p.xy(366+k*32,746+k*32)],
                    outline='#d7c5ff',width=5)
        p.d.ellipse([p.xy(1528-k*32,479-k*32),p.xy(2800+k*32,1751+k*32)],
                    outline='#8c74d1',width=5)
    p.box(90,67,1760,972,57,'#7760b7')
    p.box(78,52,1764,976,59,INK)
    p.box(82,56,1756,968,55,PAPER)
    p.line([(82,217),(1838,217)],INK,3)
    # The brand mark repeats the ears and eyes in the print.
    p.dot(192,137,48,ORANGE)
    p.poly([(163,112),(180,125),(203,125),(220,112),(219,143),(165,143)],INK)
    p.oval(192,144,28,21,INK)
    for x in (181,203):
        p.oval(x,142,4,6,CREAM)
    _label(p,261,132,'Inkwhisk',60,weight=1.7)
    p.box(551,110,209,54,27,'#e9e0fc')
    _label(p,655,137,'MOCK APP',26,'#482c91',.6,'mm')
    for x in (1396,1414):
        p.box(x,116,12,42,3,INK)
    p.poly([(1431,119),(1443,115),(1456,155),(1444,159)],INK)
    p.line([(1387,165),(1463,165)],INK,5)
    _label(p,1492,134,'My shelf',41,weight=.8)
    p.box(987,323,39,33,8,'#fbc1a1')
    p.poly([(1001,331),(1001,348),(1015,339)],INK)
    _label(p,1046,339,'MOTION PRINT     /     01',30,weight=.7)
    _label(p,980,450,'Night Shift',121,weight=3)
    _label(p,987,559,'A little company after dark.',46,'#574d69')
    return bg


@lru_cache(maxsize=1)
def _sky():
    sky = Image.new('RGB',(708*SS,708*SS),SKY)
    p = Paint(sky)
    for y in range(0,510):
        u = min(1,max(0,(y-80)/400))
        colour = tuple(round(a+(z-a)*u) for a,z in zip((49,30,122),(226,118,159)))
        p.d.rectangle((0,y*SS,708*SS,y*SS+SS),fill=colour)
    for k in range(50):
        p.dot((9+461*k)%707,(59+119*k)%354,1.2+(k%3)*.5,CREAM)
    for r,c in [(168,'#5940bd'),(151,'#8160cf'),(140,'#ffa86a'),(128,CREAM)]:
        p.dot(511,190,r,c)
    for x,y,r in [(468,117,17),(488,151,8),(545,272,19),(571,237,11),(427,209,10)]:
        p.dot(x,y,r,'#ffde89')
    mask = Image.new('L',sky.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,sky.width-1,sky.height-1),radius=SS*31,fill=255)
    return sky,mask


def _city(p,t):
    for j,(x,y) in enumerate(((84,87),(204,151),(302,52),(630,69),(653,320),(365,217))):
        _spark(p,x,y,9+5*sin(t*3+1.7*j),CREAM)
    for x,y,length,velocity in [(278,105,161,17),(443,251,254,26),(28,217,230,-19)]:
        x += velocity*t
        p.box(x,y,length,10,5,'#ffb6ac')
        p.box(x+51,y-13,length*.42,14,7,'#ffb6ac')
        p.box(x+length*.57,y+21,length*.53,5,2,'#ffd097')
    for j,(offset,colour) in enumerate(((0,'#8051a5'),(75,'#472577'))):
        for k in range(11):
            x = k*74-28*j
            y = 392+offset-(79*k+27*j)%99
            p.box(x,y,71,242,2,colour)
            if k%3==0:
                p.box(x+16,y-19,11,24,2,colour)
                p.line([(x+21,y-18),(x+21,y-59)],colour,4)
            for row in range(5):
                for col in range(3):
                    if (row+col+k)%4:
                        p.box(x+11+col*19,y+15+row*28,9,14,1,
                              '#ffb569' if (k*3+row+col)%5<2 else '#c583b8')


def _cat(p,t):
    # Curl and release the striped tail behind the torso.
    points = []
    for k in range(73):
        u = k/72
        x = 445+183*sin(u*2.52)+32*u*sin(2*t-3*u)
        y = 546-280*u*u+19*u*cos(t*2-4*u)
        points.append((x,y))
        p.dot(x,y,31,INK)
    for k,(x,y) in enumerate(points):
        p.dot(x,y,24,'#ffbe67' if k>65 else ('#ad322b' if k//7%2 else ORANGE))
    p.box(0,544,708,164,0,INK)
    p.box(0,558,708,36,0,'#764aad')
    p.box(0,594,708,10,0,'#f77563')
    for x in range(-40,760,123):
        p.line([(x,558),(x-20,594)],INK,6)
        p.box(x+6,628,62,9,4,'#613589')
    p.oval(343,552,258,30,'#321855')
    lift = 5*sin(t*3)
    p.oval(363,448,196,113+lift,INK)
    p.oval(363,448,189,106+lift,ORANGE)
    for x in (372,425,475):
        y = 354+(x-370)*.23-lift
        p.poly([(x-15,y-6),(x+17,y),(x+2,y+57)],'#aa302d')
    for x in (173,298):
        p.oval(x,492,46,55,INK)
        p.oval(x,490,39,49,ORANGE)
    # A broad, upright face with a delayed blink.
    y = 353+lift
    p.poly([(91,y-16),(86,y-164),(185,y-96),(265,y-96),(373,y-164),(363,y-16)],INK)
    p.oval(227,y,149,128,INK)
    p.poly([(99,y-20),(94,y-150),(185,y-85),(265,y-85),(364,y-150),(354,y-20)],ORANGE)
    p.oval(227,y,141,120,ORANGE)
    p.poly([(114,y-115),(159,y-81),(112,y-55)],'#b03235')
    p.poly([(346,y-115),(298,y-81),(341,y-55)],'#b03235')
    for x in (196,226,256):
        p.poly([(x-10,y-111),(x+10,y-111),(x,y-72)],'#ad322b')
    blink = min(1,min(abs(t-c) for c in (1.07,3.65,5.42))/.11)
    for x in (163,282):
        p.oval(x,y-12,39,39*blink+3,INK)
        if blink>.18:
            p.oval(x,y-12,32,34*blink,CREAM)
            dx = 9*sin(1.45*t)+5
            p.oval(x+dx,y-14,13,28*blink,INK)
            p.oval(x+dx+4,y-22*blink,4,4*blink,PAPER)
    for side in (-1,1):
        p.oval(225+side*23,y+38,33,27,CREAM)
        for d in (-1,1):
            p.line([(225+side*91,y+34+d*8),(225+side*187,y+43+d*24)],INK,5)
    p.poly([(209,y+22),(241,y+22),(225,y+38)],INK)
    for x in (173,298):
        p.oval(x,535,56,38,INK)
        p.oval(x,535,49,31,CREAM)
        for a in (-10,10):
            p.line([(x+a,548),(x+a,567)],INK,5)


def _controls(p,f,b):
    down, up = b['press'],b['press']+b['hold']
    end = up+b['pending']
    target = b['landing_x']
    arrival = ease(f,0,down-8)
    glance = ease(f,end+12,end+105)
    x = 1723+(target-1723)*arrival-98*sin(pi*arrival)+(1701-target)*glance+72*sin(pi*glance)
    y = 901-179*arrival-519*glance
    pressed = down<=f<up
    ready = f>=end
    progress = up<=f<end
    p.dot(1718,136,43,SEA if ready else '#e9e0fc')
    _label(p,1718,134,'1' if ready else '0',54,PAPER if ready else INK,1.5,'mm')
    top = 642+(8 if pressed else 0)
    hue = SEA if ready else '#ffab4b' if progress else GRAPE
    if f<up and y<=788:
        p.box(977,632,778,166,35,'#d4c6ff')
    p.box(987,top,758,796-top,25,INK)
    p.box(987,top,758,146,25,hue)
    cy = top+73
    fg = INK if progress else PAPER
    if ready:
        p.line([(1046,713),(1066,734),(1102,695)],PAPER,12)
        label,step = 'On your shelf','Check the count above.'
    elif progress:
        p.line([(1049,693),(1095,693),(1049,737),(1095,737),(1049,693)],INK,7)
        p.box(1035,763,500,8,4,'#d97832')
        p.box(1035,763,8+492*(f-up+1)/b['pending'],8,4,INK)
        label,step = 'Adding...','Wait for confirmation.'
    else:
        p.box(1043,cy-5,58,10,5,PAPER)
        p.box(1067,cy-29,10,58,5,PAPER)
        label,step = 'Add to shelf','Select Add to shelf.'
    _label(p,1140,cy-3,label,57,fg,1.3)
    p.dot(1016,895,28,INK)
    _label(p,1016,894,'3' if ready else '2' if progress else '1',31,PAPER,.7,'mm')
    _label(p,1067,892,step,38,weight=.45)
    # The arrow tip, not the centre of its tail, is the hotspot.
    q = Paint(p.im,(x,y),.83 if pressed else 1)
    shape = [(0,0),(7,76),(25,57),(42,91),(61,82),(44,48),(71,45)]
    q.line(shape+[shape[0]],PAPER,16)
    q.line(shape+[shape[0]],INK,10)
    q.poly(shape,'#ff4094' if pressed else '#ffe12a')


def draw(f,b):
    image = _window().copy()
    sky,mask = _sky()
    art = sky.copy()
    t = f/60
    _city(Paint(art),t)
    _cat(Paint(art),t)
    image.paste(art,(148*SS,267*SS),mask)
    p = Paint(image)
    _controls(p,f,b)
    return p.finish()
