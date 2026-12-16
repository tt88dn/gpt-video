"""Encore: a cut-paper dancer presents a travelling star, then takes a bow."""
from functools import lru_cache
from math import cos, sin, pi, radians, tau

from PIL import Image

from lab.paint import Paint, SS, arc, ease

INK = '#291b43'
WINE = '#552147'
ROSE = '#c83856'
GOLD = '#ed9852'
CREAM = '#fff3ce'
SKIN = '#b95c42'
LIT = '#e59160'


def star(p, x, y, r, col, a=0):
    p.poly([(x+cos(a+k*pi/4)*r*v, y+sin(a+k*pi/4)*r*v)
            for k,v in enumerate([.82,.24,1,.24]*2)], col)


@lru_cache(maxsize=1)
def house():
    p = Paint(Image.new('RGB', (1920*SS,1080*SS), INK))
    # A gilded disc, a carved apron and two tied-back curtains.
    for r,col in [(767,WINE),(745,GOLD),(735,INK),(728,GOLD),(711,'#ffd698')]:
        p.dot(960,640,r,col)
    for k in range(-12,13):
        a = k*.1
        p.dot(960+720*sin(a),640-720*cos(a),4,CREAM)
    for s in (-1,1):
        def panel(points, col):
            p.poly([(960+s*x,y) for x,y in points],col)
        for i in range(5):
            u = i*82
            edge = [(360+u,0), (405+u,72), (508+u,195), (621+u,301),
                    (736+u*.6,390), (824+u*.24,456), (789+u*.35,548),
                    (715+u*.53,740), (650+u*.7,936)]
            panel(edge+[(1020,936),(1020,0)], ['#6c2243','#802041','#9f2344','#982145',WINE][i])
            panel(edge+[(695+u*.7,936),(750+u*.53,740),(808+u*.35,548),
                        (838+u*.24,456),(800+u*.6,390),(677+u,301),
                        (584+u,195),(495+u,72),(456+u,0)], '#b52c49')
            p.line([(960+s*x,y) for x,y in edge], GOLD if not i else WINE, 6 if not i else 9)
        panel([(793,419),(965,455),(965,510),(798,461)],INK)
        panel([(793,423),(965,459),(965,502),(798,456)],GOLD)
        p.line([(960+s*790,441),(960+s*744,532),(960+s*744,632)],GOLD,8)
        p.dot(960+s*744,611,19,GOLD)
        panel([(731,627),(757,627),(770,690),(718,690)],GOLD)
        for x in [736,744,752]:
            p.line([(960+s*x,642),(960+s*(744+2*(x-744)),683)],WINE,3)
        for k in range(5):
            x,y = 960+s*(531+45*k), (239,412,581,313,763)[k]
            star(p,x,y,15+4*(k%3),CREAM)
    for x in range(0,1920,240):
        for w,h,col in [(169,109,WINE),(163,101,GOLD),(160,96,ROSE),(156,74,'#9e2449')]:
            p.oval(x+120,-60,w,h,col)
        p.dot(x+120,60,9,GOLD)
        p.dot(x+120,85,5,GOLD)
    for y,c in [(910,INK),(920,'#8e3c4c'),(957,ROSE),(972,INK),(987,WINE)]:
        p.box(0,y,1920,1080-y,0,c)
    p.oval(960,941,602,21,'#f3bb75')
    p.oval(960,943,340,15,'#b14a4b')
    for x in range(0,1920,120):
        p.oval(x+60,1049,34,32,INK)
        p.dot(x+60,1040,23,GOLD)
        p.dot(x+60,1036,17,CREAM)
        p.line([(x+104,1028),(x+136,1028)],GOLD,3)
        p.line([(x+104,1042),(x+136,1042)],GOLD,3)
    return p.im


def legs(p):
    # Crossed shoes stay fixed under the sweeping skirt.
    for s in (1,-1):
        def xy(x,y):
            return (960+s*x,y)
        p.poly([xy(x,y) for x,y in [(12,696),(88,712),(35,815),(-6,920),
                                    (-19,922),(-16,879),(-4,812)]], SKIN if s==1 else LIT)
        p.poly([xy(x,y) for x,y in [(-20,899),(-6,913),(50,925),(53,935),(-20,935)]], INK)
        p.poly([xy(x,y) for x,y in [(-10,920),(45,924),(50,930),(-5,930)]],ROSE)
        for y in (867,883):
            a = (900-y)*.29
            p.line([xy(a-19,y),xy(a+3,y+16)],WINE,6)
            p.line([xy(a+8,y),xy(a-23,y+16)],WINE,6)


def costume(p, f):
    wave = 8*sin(f*tau/76)
    for radius,base,depth,c in [(266,637,113,WINE),(256,633,100,ROSE),(236,635,76,'#ff665c')]:
        pts = [(960-58,base),(960+58,base)]
        for k in range(61):
            u = k/60
            a = u*pi
            pts.append((960+radius*cos(a), base+72+(depth-72)*sin(a)
                        +wave*cos(a)+9*sin(10*a)))
        p.poly(pts,c)
    for i in range(-4,5):
        x = i*44
        y = 708+wave*(i/5)
        p.poly([(960+i*9,641),(960+x-16,y-6),(960+x+10,y+11)],ROSE)
        star(p,960+x,y+6,10,CREAM)


def dancer(p,f,b):
    t = b['hold']
    shape = min(1,max(0,min((f-t['first']+30)/30,(t['last']+30-f)/30)))
    bow = 1-ease(f,0,68)+ease(f,180,239)
    a = radians(-14*bow + t['angle_deg']*shape)
    c,s = cos(a),sin(a)

    def pt(x,y):
        return (960+x*c-y*s,640+y*c+x*s)
    def shape2(points,col):
        p.poly([pt(x,y) for x,y in points],col)
    def oval(x,y,w,h,col,r=0):
        p.poly(arc(*pt(x,y),w,h,a+r),col)
    def line(points,col,width):
        p.line([pt(x,y) for x,y in points],col,width)

    lift = ease(f,5,89)-ease(f,180,235)
    legs(p)
    # Segment lengths stay fixed as the two arms curl upwards.
    for side in [-1,1]:
        alpha = radians(20-45*lift)
        beta = radians(34-157*lift)
        root = (side*78,-218)
        elbow = (root[0]+side*151*cos(alpha),root[1]+151*sin(alpha))
        wrist = (elbow[0]+side*141*cos(beta),elbow[1]+141*sin(beta))
        for j,(u,v,width,endw) in enumerate([(root,elbow,25,18),(elbow,wrist,18,11)]):
            direction = alpha if not j else beta
            ux,uy = -side*sin(direction),cos(direction)
            shape2([(x+ux*q,y+uy*q) for (x,y),q in [(u,width),(v,endw),(v,-endw),(u,-width)]],LIT)
            oval(*u,width,width,LIT)
            oval(*v,endw,endw,LIT)
        # Gold cuffs and a fan of three tapered fingers.
        x,y = wrist
        oval(x,y,17,17,WINE)
        oval(x,y,13,13,GOLD)
        for j in range(3):
            r = beta + .36 - j*.21
            n = [40,54,46][j]
            tx,ty = side*cos(r),sin(r)
            line([(x+10*tx,y+10*ty),(x+n*tx,y+n*ty)],LIT,7)
            oval(x+n*tx,y+n*ty,3.5,3.5,LIT)
        oval(x+side*22*cos(beta),y+22*sin(beta),13,14,LIT)
        oval(*root,38,36,WINE)
        oval(root[0],root[1]-6,34,26,ROSE)
        oval(root[0],root[1]-9,28,19,'#ff665c')

    shape2([(-24,-299),(26,-299),(28,-249),(86,-232),(80,-180),(-80,-180),(-86,-232),(-27,-249)],LIT)
    shape2([(-24,-299),(26,-299),(25,-266),(-23,-246)],SKIN)
    shape2([(-87,-229),(-53,-233),(0,-210),(53,-233),(87,-229),(55,-58),
            (64,4),(-64,4),(-55,-58)],INK)
    for z in (-1,1):
        shape2([(z*78,-213),(z*18,-169),(z*46,-48)],WINE)
        line([(z*58,-210),(z*29,-176),(z*50,-104)],GOLD,4)
    for d in [49,84,119,154]:
        oval(0,-d,6,6,GOLD)

    # Link the centre brooch to a string of small pearls.
    for j in [-1,1]:
        for k in range(3):
            oval(j*(31+k*9),-222-k*k*3,3.8,3.8,CREAM)

    # The bun and a gold crescent with a central ruby.
    oval(0,-411,50,43,INK)
    oval(-13,-423,25,13,WINE,-.36)
    oval(0,-386,56,18,GOLD)
    oval(0,-333,84,79,INK)
    for z in (-1,1):
        oval(z*70,-315,15,18,SKIN)
        star(p,*pt(z*75,-291),15,CREAM,a)
    oval(0,-324,68,67,LIT)
    for side in [-1,1]:
        oval(side*37,-364,48,26,INK,side*.52)
        oval(side*43,-306,13,8,'#df6854')
        line([(side*x,y) for x,y in [(14,-323),(23,-318),(34,-318),(43,-324)]],INK,6)
        line([(side*39,-321),(side*49,-320)],INK,4)
    line([(-14,-293),(-5,-288),(5,-288),(14,-293)],WINE,4)
    line([(-52,-379),(0,-358),(52,-379)],GOLD,6)
    star(p,*pt(0,-365),23,CREAM,a)
    oval(0,-365,8,10,ROSE)
    for i in range(-2,3):
        oval(i*9,-385,3,3,CREAM)
    # The sea-glass brooch sits on the costume centreline, not the chin.
    oval(0,-218,26,26,GOLD)
    oval(0,-218,22,22,INK)
    oval(0,-218,17,17,'#42efb0')
    costume(p,f)
    p.dot(960,640,64,INK)
    p.dot(960,640,47,WINE)
    for i in range(5):
        p.dot(960+37*cos(pi*i/4),640+37*sin(pi*i/4),3,GOLD)
    p.oval(960,638,68,19,INK)
    p.dot(960,640,26,GOLD)
    p.dot(960,640,22,INK)
    p.dot(960,640,17,'#4966ff')


def draw(f,b):
    p = Paint(house().copy())
    dancer(p,f,b)
    # A shooting star crosses the arc of the arms as the pose resolves.
    # Its trail stays outside the figure and keeps moving through the hold.
    for j in range(12,-1,-1):
        u = (f-j*3+36)/(b['frames']+72)
        a = (u-.5)*pi
        x,y = 960+580*sin(a),650-562*cos(a)
        if j:
            p.dot(x,y,9-.53*j,ROSE if j%3==0 else GOLD)
        else:
            star(p,x,y,47+5*sin(f*.11),ROSE,f*.017)
            star(p,x,y,31,CREAM,f*.017)
            p.dot(x,y,7,ROSE)
    return p.finish()
