"""A greenhouse in spring. One painted plate, independent transparent answer stamps."""
from functools import lru_cache
from math import cos, sin, pi, tau, hypot

from PIL import Image, ImageDraw, ImageFont

from lab.paint import Paint, SS, arc

INK, DARK, GREEN = '#173e40', '#15554c', '#247862'
MINT, LIME, TEAL = '#75c4a1', '#ccde70', '#389a82'
PAPER, CREAM, SUN = '#fffbed', '#ffecc7', '#ffca52'
CLAY, CORAL, RUST = '#bf5432', '#fb8052', '#8b4030'
BERRY = '#d81056'
# Art and solution use separate coordinates. Never move a prop to meet its ring.
OBJECTS = ((996, 186), (1238, 951), (295, 393), (518, 713), (647, 300), (795, 922))


def label(p, x, y, s, size, ink=INK, weight=0, anchor='lm'):
    p.d.text(p.xy(x,y), s, font=ImageFont.load_default(size=size*SS), anchor=anchor,
             fill=ink, stroke_width=round(weight*SS), stroke_fill=ink)


def leaf(p, x, y, dx, dy, width, colour, vein=None):
    length = hypot(dx, dy)
    a, b = -dy*width/length, dx*width/length
    pts = [(x+t*dx+a*k, y+t*dy+b*k) for t,k in
           [(0,0),(.12,.57),(.39,1),(.7,.76),(1,0),(.57,-.74),(.32,-.79),(.1,-.55)]]
    p.poly(pts, colour)
    if vein:
        p.line([(x,y),(x+dx*.37+a*.12,y+dy*.37+b*.12),(x+dx*.84,y+dy*.84)],vein,2.6)


def flower(p,x,y,r,c):
    for i in range(7):
        a = tau*i/7
        p.poly(arc(x+.55*r*cos(a),y+.55*r*sin(a),r*.55,r*.32,a,18), c)
    p.dot(x,y,r*.38,'#e18a2c')
    p.dot(x-1,y-2,r*.29,SUN)


def vine(p,x,y,s,side):
    p.line([(x+side*s*(i*6+10*sin(i)),y+i*s*23) for i in range(11)],DARK,4*s)
    for i in range(10):
        u,v = x+side*s*(i*6+10*sin(i)), y+i*s*23
        k = side*(-1 if i%2 else 1)
        leaf(p,u,v,s*k*(34+10*cos(i)),s*38,s*18,[MINT,TEAL,GREEN,LIME][i%4], DARK)


def bush(p,x,y,s,flowers):
    for i in range(13):
        a = (i*5%13-6)*.199
        r = s*(116+61*cos(i*.97)+21*sin(i))
        u,v = sin(a)*r,-cos(a)*r
        leaf(p,x,y,u,v,s*(30-i*.87),[DARK,GREEN,TEAL,MINT,LIME][i%5],
             '#9ed099' if i%5<3 else GREEN)
    if flowers:
        for i in range(5):
            u,v = x+s*(i-2)*49,y-s*(117+27*sin(2*i))
            p.line([(x,y),(u,v)],GREEN,4*s)
            flower(p,u,v,s*(15+i%3*3),flowers)


def pot(p,x,y,s,body,trim):
    q = Paint(p.im,(x,y),s)
    q.poly([(-87,-3),(87,-3),(63,106),(-63,106)],body)
    q.poly([(-87,-3),(-64,-3),(-44,106),(-63,106)],trim)
    q.box(-96,-12,192,29,8,trim)
    q.box(-77,-8,152,6,3,CREAM)
    q.line([(-73,37),(73,37)],trim,4)
    for k in range(-2,3):
        q.poly([(k*25,47),(k*25+10,63),(k*25,79),(k*25-10,63)],CREAM)
    q.box(-71,97,142,12,3,trim)


def backdrop(p):
    p.box(0,0,1480,1080,0,'#9adeda')
    p.dot(795,142,119,'#ffe69a')
    p.dot(795,142,102,'#fff1b8')
    for x,y in [(455,157),(716,233),(1155,305),(91,238)]:
        p.box(x-100,y,200,22,11,PAPER)
        for k in range(3):
            p.oval(x+(k-1)*44,y,33,28+13*(k==1),PAPER)
    for j,c in enumerate(['#7cc3af','#4ca08b','#38806b']):
        p.poly([(0,800)]+[(x,390+j*100+76*sin(x/174+j*2)+27*cos(x/61))
                          for x in range(0,1520,10)]+[(1500,800)],c)
    for x,y,s in [(390,440,.8),(469,393,.75),(555,416,1),(900,441,.95),(1028,425,.86)]:
        q = Paint(p.im,(x,y),s)
        q.box(-44,-8,88,133,0,CREAM)
        q.poly([(-56,0),(0,-50),(56,0)],CLAY)
        for dx in (-23,9):
            for dy in (15,60):
                q.box(dx,dy,16,27,3,'#466e73')
    for j in range(23):
        p.dot(67*j,600+64*sin(j),77,[GREEN,MINT,TEAL][j%3])
    for x in (60,344,900,1120):
        p.poly([(x,0),(x+34,0),(x-79,319),(x-113,319)],'#baebe1')
        p.poly([(x+45,0),(x+56,0),(x-57,319),(x-68,319)],'#baebe1')
    for x in [31,295,577,859,1141,1423]:
        p.box(x-22,0,44,780,0,DARK)
        p.box(x-14,0,27,764,0,'#3e8f78')
        p.box(x-12,0,7,760,0,'#8ac7a3')
    for y in [57,345,567]:
        p.box(0,y-11,1470,28,0,DARK)
        p.box(0,y-9,1470,13,0,'#529775')
        p.box(0,y-10,1470,4,0,'#a6cc87')
    for x in [150,1289]:
        for dx in (-100,100):
            p.line([(x,0),(x,106),(x+dx,223)],INK,5)
        p.dot(x,104,10,SUN)
        bush(p,x,222,.94,CORAL if x>800 else PAPER)
        pot(p,x,225,1,CORAL,CLAY)
        for i in (-1,1):
            vine(p,x+i*82,213,.9,i)
    for i in range(19):
        x = 30+i*78
        if 394<x<1070:
            continue
        leaf(p,x,4,72*sin(i),63+39*cos(i),37,[LIME,GREEN,DARK,MINT][i%4],GREEN)
    # Sparrows in the distance and a garland of little paper flags.
    for x,y,s in ((502,233,1),(422,264,.66),(1085,270,.8),(788,119,.72),(742,108,.46)):
        p.line([(x-19*s,y-7*s),(x-9*s,y-6*s),(x,y+3*s),(x+9*s,y-6*s),(x+19*s,y-7*s)], DARK,3)
    p.line([(295+i*15,56+58*sin(i*pi/38)) for i in range(39)],INK,3)
    for i in range(9):
        x = 328+i*60
        y = 56+58*sin((x-295)*pi/570)
        p.poly([(x-18,y),(x+18,y),(x-3,y+42)],[CORAL, CREAM, SUN, TEAL][i%4])
    # A hook already on the mullion. The key hangs from it, not from the overlay.
    p.dot(275,374,11,INK)
    p.dot(275,374,6,'#b49552')


def cat(p):
    # A warm, round silhouette and asymmetric ear patch, surrounded by cool foliage.
    p.oval(771,746,211,18,'#965337')
    p.line([(863,704),(965,697),(1025,659),(1026,605),(990,584)],RUST,53)
    p.line([(863,704),(965,697),(1025,659),(1026,605),(990,584)],'#e88a35',44)
    p.dot(988,583,24,CREAM)
    for a in (614,637):
        p.line([(1004,a),(1046,a+5)],RUST,11)
    p.oval(777,640,124,123,RUST)
    p.oval(777,637,119,120,'#ed933b')
    p.oval(748,668,71,89,CREAM)
    for x in (699,804):
        p.oval(x,737,44,24,RUST)
        p.oval(x,732,41,24,PAPER)
        for dx in (-8,8):
            p.line([(x+dx,743),(x+dx,755)],'#b08c68',3)
    p.line([(689,606),(808,604)],DARK,30)
    p.dot(741,620,20,INK)
    p.dot(741,619,16,SUN)
    p.line([(734,620),(748,620)],RUST,3)
    for x,d in ((653,-1),(831,1)):
        p.poly([(x+d*23,529),(x+d*26,389),(x-d*69,460)],RUST)
        p.poly([(x+d*18,507),(x+d*20,401),(x-d*62,463)],'#f4a448')
        p.poly([(x+d*7,486),(x+d*9,426),(x-d*39,467)],'#e6765b')
    p.oval(742,517,130,99,RUST)
    p.oval(742,515,125,96,'#f4a448')
    for dx in (-31,0,31):
        p.poly([(742+dx-10,425),(742+dx+10,425),(742+dx,455+12*(dx==0))],RUST)
    p.oval(742,560,77,50,CREAM)
    for d in (-1,1):
        x = 742+d*51
        p.oval(x,508,19,23,INK)
        p.dot(x-4,499,6,PAPER)
        p.oval(742+d*87,538,16,7,CORAL)
        for i in range(3):
            p.line([(742+d*82,558+i*5),(742+d*157,536+i*26)],INK,3)
        p.line([(742,555),(742+d*10,564),(742+d*21,562),(742+d*26,554)],RUST,4)
    p.poly([(728,540),(756,540),(742,554)],RUST)


def bench(p):
    p.box(0,756,1480,324,0,'#efc982')
    for i in range(10):
        p.line([(i*160,818),(740+1.51*(i*160-740),1100)],'#c58557',4)
    for y in (873,975):
        p.line([(0,y),(1480,y)],'#c58557',4)
    for x in (164,450,987,1288):
        p.box(x,799,70,276,3,RUST)
        p.box(x+12,799,50,274,2,'#b66539')
    for y in (754,987):
        p.box(0,y,1470,56,0,'#8a452f')
        p.box(0,y,1470,44,0,'#c37242')
        p.box(0,y,1470,13,0,'#eea45a')
        for x in range(72,1470,201):
            p.dot(x,y+27,6,RUST)
            p.dot(x-1,y+26,3,CREAM)
            p.line([(x+22,y+27),(x+74,y+24),(x+135,y+26)],'#aa5430',3)
    for x,y,s,colour in [(111,601,1.32,PAPER),(328,630,1.1,SUN),(1191,610,1.29,CORAL),
                         (1398,634,1.12,PAPER),(114,894,1,SUN),(1336,912,.68,PAPER)]:
        bush(p,x,y,s,colour)
        pot(p,x,y,s,*((CORAL,CLAY) if int(x)%3 else (TEAL,DARK)))
    for i,c in enumerate([DARK,CLAY,'#605873']):
        x,y = 347+i*9,936-44*i
        p.box(x,y,241,47,8,c)
        p.box(x+13,y+7,228,31,4,CREAM)
        for j in range(2):
            p.line([(x+33,y+18+j*8),(x+218,y+18+j*8)],'#ce986c',2)
    for x,y,s in [(270,900,.78),(1088,874,1.01)]:
        bush(p,x,y,s,None)
        pot(p,x,y,s,'#578c96','#245769')
    # Terracotta seed box below the cat.
    p.box(646,855,300,131,12,RUST)
    p.box(650,870,292,110,7,'#af643b')
    for x in (657,922):
        p.box(x,862,13,116,4,'#713d32')
        for y in (880,963):
            p.dot(x+6,y,4,CREAM)
    for x in (702,893):
        p.line([(x-17,955),(x+13,900)],CREAM,3)
        leaf(p,x,927,-16,-24,7,CREAM)
        leaf(p,x,927,24,-6,7,CREAM)
    p.oval(518,751,52,5,DARK)
    p.oval(1238,984,51,5,RUST)
    # The table is lived in: a brass mister, oranges and a loose sprig.
    p.box(410,725,63,24,4,'#c6873b')
    p.oval(441,719,31,23,'#ffb75c')
    p.box(427,688,29,27,6,'#fbb64b')
    p.box(428,677,26,13,2,INK)
    p.line([(440,678),(440,663),(453,663)],INK,4)
    p.line([(441,728),(441,711)],CREAM,5)
    p.line([(441,687),(396,666)],INK,5)
    p.dot(397,666,6,INK)
    for j in range(3):
        x,y = 942+j*47,744
        p.oval(x,y,21,5,RUST)
        p.dot(x,y-12,15,'#ed9a36')
        leaf(p,x,y-23,19,-11,6,DARK)
    for i in range(7):
        x,y = 368+30*i,842-5*sin(i*1.75)
        p.line([(383,839),(x,y)],DARK,3)
        leaf(p,x,y,17,-21,10,GREEN if i%2 else TEAL)
        if i%3==0:
            flower(p,x+7,y-17,11,PAPER)
    cat(p)


def item(p, i):
    """These six small silhouettes also form the picture key."""
    if i==0:
        p.line([(4,15),(21,27),(13,39),(26,45)],INK,3)
        p.poly([(-37,-19),(-5,-46),(31,-28),(6,23)],INK)
        p.poly([(-32,-18),(-5,-41),(26,-27),(5,17)],CORAL)
        p.poly([(-32,-18),(-5,-41),(0,-17)],PAPER)
        p.poly([(0,-17),(26,-27),(5,17)],SUN)
        p.line([(-32,-18),(0,-17),(26,-27)],INK,2)
        p.line([(-5,-41),(5,17)],INK,2)
        p.poly([(8,21),(30,30),(15,35),(23,19)],CLAY)
    elif i==1:
        for x in (22,39):
            p.line([(32,13),(x,-14)],INK,4)
            p.dot(x,-15,6,INK)
            p.dot(x-1,-17,2,PAPER)
        p.box(-45,11,88,21,10,INK)
        p.oval(31,10,15,17,INK)
        p.box(-39,14,78,14,7,MINT)
        p.dot(31,10,11,MINT)
        p.dot(-10,-3,30,INK)
        p.dot(-10,-3,26,'#fbae46')
        p.line([(-10+.34*t*cos(t*.2),-3+.34*t*sin(t*.2)) for t in range(66)],RUST,4)
    elif i==2:
        p.line([(-18,-17),(31,32),(43,20)],INK,18)
        p.line([(15,18),(28,5)],INK,13)
        p.line([(-18,-17),(31,32),(43,20)],SUN,11)
        p.line([(15,18),(28,5)],SUN,6)
        p.dot(-18,-17,23,INK)
        p.dot(-18,-17,19,SUN)
        p.dot(-18,-17,10,INK)
        p.dot(-23,-29,4,PAPER)
    elif i==3:
        p.oval(24,-1,23,20,INK)
        p.oval(24,-1,19,16,CREAM)
        p.oval(24,-1,12,10,GREEN)
        p.box(-39,-22,67,56,20,INK)
        p.box(-35,-18,59,48,16,'#8073af')
        p.oval(-6,-19,34,10,INK)
        p.oval(-6,-19,29,7,CREAM)
        p.oval(-6,-18,24,5,RUST)
        flower(p,-6,10,12,PAPER)
        p.oval(-5,34,43,6,INK)
        p.oval(-5,33,37,3,CREAM)
    elif i==4:
        for d in (-1,1):
            p.line([(0,-12),(12*d,-34)],INK,3)
            p.dot(12*d,-34,4,INK)
            for dx,dy,w,h,a in [(22,-10,17,28,.71),(17,18,14,18,-.71)]:
                p.poly(arc(dx*d,dy,w,h,d*a),INK)
                p.poly(arc(dx*d,dy,w-4,h-4,d*a),SUN if dy<0 else CORAL)
            p.dot(d*26,-17,7,CLAY)
            p.dot(d*17,21,5,CREAM)
        p.oval(0,2,5,24,INK)
    else:
        p.box(-44,-29,88,58,5,INK)
        p.box(-40,-25,80,50,4,CREAM)
        p.line([(-39,23),(0,-8),(39,23)],'#b1835b',3)
        p.poly([(-39,-24),(39,-24),(0,7)],PAPER)
        p.line([(-39,-24),(0,7),(39,-24)],RUST,3)
        p.dot(0,6,10,CLAY)
        p.dot(-2,4,4,CORAL)


@lru_cache(maxsize=1)
def garden():
    im = Image.new('RGB',(1920*SS,1080*SS),PAPER)
    p = Paint(im)
    backdrop(p)
    bench(p)
    for i,xy in enumerate(OBJECTS):
        item(Paint(im,xy),i)
    return p.finish().crop((20,20,1460,1060))


@lru_cache(maxsize=6)
def stamp(n):
    # Raised white rails let the raspberry outline cross light and dark foliage.
    layer = Image.new('RGBA',(192*SS,192*SS))
    p = Paint(layer,(96,96))
    p.dot(0,0,68,PAPER)
    p.dot(0,0,65,BERRY)
    p.dot(0,0,56,PAPER)
    p.dot(0,0,53,(0,0,0,0))
    p.dot(57,-57,29,PAPER)
    p.dot(57,-57,26,BERRY)
    label(p,57,-58,str(n),37,PAPER,1.2,'mm')
    return layer.resize((192,192),Image.Resampling.LANCZOS)


@lru_cache(maxsize=7)
def board(count, names):
    plate = Image.new('RGB',(1920,1080),INK)
    plate.paste(garden(),(20,20))
    im = Image.new('RGB',(440*SS,1080*SS),PAPER)
    p = Paint(im)
    p.box(39,41,302,45,23,DARK)
    label(p,190,63,'GLASSHOUSE   /   01',23,CREAM,.6,'mm')
    label(p,36,150,'Find six' if not count else 'Answers',81,INK,2)
    label(p,40,222,'Pause to play' if not count else f'{count} of 6 revealed',32,GREEN,.4)
    for i,name in enumerate(names):
        y = 318+109*i
        if i<count:
            p.box(20,y-50,399,100,22,'#ffe4dc')
        p.dot(60,y,24,BERRY if i<count else DARK)
        label(p,60,y-1,str(i+1),30,PAPER,1,'mm')
        item(Paint(im,(143,y),.87),i)
        label(p,209,y,name,39,INK,.8)
        p.line([(34,y+54),(400,y+54)],'#cadac3',1.5)
    label(p,40,966,'SEARCH' if not count else 'REVEAL',24,DARK,.8)
    label(p,397,966,'07 s',24,DARK,.5,'rm')
    plate.paste(im.resize((440,1080),Image.Resampling.LANCZOS),(1480,0))
    return plate


def draw(f,b):
    count = min(6,max(0,1+(f-b['first_ring'])//b['spacing']))
    canvas = board(count,tuple(t['name'] for t in b['targets'])).copy()
    for i,t in enumerate(b['targets'][:count]):
        layer = stamp(i+1)
        canvas.paste(layer,(t['x']-96,t['y']-96),layer)
    # The playhead moves continuously outside the photographically locked plate.
    track = Image.new('RGB',(394*4,34*4),PAPER)
    p = Paint(track,scale=2)
    p.box(18,12,358,10,5,'#d7e2cb')
    cut = 18+358*b['first_ring']/b['frames']
    x = 18+358*f/(b['frames']-1)
    p.box(18,12,max(1,x-18),10,4,GREEN if not count else BERRY)
    p.line([(cut,6),(cut,28)],INK,2)
    p.dot(x,17,12,INK)
    p.dot(x,17,7,SUN)
    canvas.paste(track.resize((394,34),Image.Resampling.LANCZOS),(1502,995))
    return canvas
