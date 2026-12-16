"""Nightleaf. Cut-paper owl and sliding, pierced forest in an open storybook."""
from functools import lru_cache
from math import cos, sin, pi, tau

from PIL import Image, ImageDraw
from lab.paint import Paint, paper, arc, ease

INK, BLUE, FADE = '#171932', '#323263', '#8067a2'
CREAM, GOLD = '#ffefc1', '#ffc350'
ROSE, RUST, PLUM = '#ff7050', '#d63d2e', '#a31f36'
TEAL, DARK, LEAF, EDGE = '#127075', '#103b53', '#33b69c', '#22f3ec'


def sparkle(p,x,y,r,c):
    p.poly([(x+u*r*cos(i*pi/4),y+1.3*u*r*sin(i*pi/4))
            for i in range(8) for u in (.3 if i%2 else 1,)],c)


def leaf(p,x,y,a,l,w,c,vein):
    def at(u,v):
        return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
    p.poly([at(l*sin(i*pi/32)**2,w*sin(i*pi/16)) for i in range(32)],c)
    p.line([at(0,0),at(.8*l,0)],vein,2.5)


def tree(p,x,y,s,c,d):
    p.line([(x,y),(x,y-s)],d,s*.067)
    for j in range(4):
        span=s*(.25-.035*j)
        top=y-s*(.62+.16*j)
        foot=y-s*(.14+.17*j)
        p.poly([(x,top),(x-span,foot),(x,foot-.07*s)],c)
        p.poly([(x,top),(x+span,foot),(x,foot-.07*s)],d)


def bird(p):
    # A single warm silhouette. The hollows around the eyes are also printed.
    for side in [-1,1]:
        p.oval(960+side*76,685,49,25,PLUM)
        p.oval(960+side*76,682,45,23,GOLD)
        for j in [-1,1]:
            p.line([(960+side*76+j*14,681),(960+side*76+j*15,704)],RUST,4)
    p.oval(960,527,174,160,PLUM)
    p.oval(960,527,169,156,ROSE)
    p.oval(960,539,136,141,'#ffae53')
    for j in range(3):
        for i in range(-2+j,3-j):
            x=960+i*45
            y=550+38*j
            p.poly([(x-17,y),(x,y+23),(x+17,y),(x,y+10)],CREAM)
    for s in [-1,1]:
        x=960+s*145
        p.oval(x,543,58,112,PLUM)
        p.oval(x,543,53,106,RUST)
        p.poly(arc(x,534,41,98,0,48),ROSE)
        for j in range(4):
            p.line([(x-25,516+29*j),(x,537+29*j),(x+25,516+29*j)],RUST,6)
        p.poly([(960+s*u,v) for u,v in ((81,324),(178,246),(173,394))],PLUM)
        p.poly([(960+s*u,v) for u,v in ((91,330),(170,261),(164,385))],ROSE)
        p.poly([(960+s*u,v) for u,v in ((121,328),(164,285),(147,359))],GOLD)
    p.oval(960,397,191,132,PLUM)
    p.oval(960,397,185,126,ROSE)
    p.oval(960,397,169,118,RUST)
    for i in range(-2,3):
        sparkle(p,960+i*28,305-7*cos(i*1.6),11,GOLD)
    for s in [-1,1]:
        x,y=960+88*s,410
        for r,c in [(96,PLUM),(91,GOLD),(84,CREAM),(57,'#ffac31'),(48,RUST),(41,PLUM)]:
            p.dot(x,y,r,c)
        p.dot(x+13,y-15,13,CREAM)
        p.dot(x-12,y+9,5,CREAM)
        for j in range(4):
            p.oval(x+(j-1.5)*11,478-3*cos(j*1.9),4,7,ROSE)
        for i in range(8):
            a=(i+.5)*pi/8
            p.oval(x+70*cos(a),410-70*sin(a),4.5,4.5,'#ffb24d')
    p.poly([(960,411),(988,437),(960,477),(932,437)],PLUM)
    p.poly([(960,420),(981,436),(960,469),(940,436)],'#ee6326')
    p.poly([(960,420),(981,436),(940,436)],GOLD)


@lru_cache(maxsize=1)
def spread():
    p=Paint(paper((31,25,73),(191,103,140),809).copy())
    # Suspension threads, moon and distant violet wood.
    for j in range(60):
        x=35+((j*769)%1850)
        y=28+((j*83)%315)
        if 700<x<1220 and y>220:
            continue
        sparkle(p,x,y,3+3*(j%4),GOLD if j%3 else CREAM)
    for k,r in enumerate([146,138,116,103,98]):
        p.dot(430,231,r,[BLUE,FADE,BLUE,GOLD,CREAM][k])
    p.dot(462,206,87,BLUE)
    for j in range(24):
        a=j*tau/24
        p.dot(430+127*cos(a),231+127*sin(a),4,CREAM)
    sparkle(p,461,235,30,GOLD)
    for j in range(6):
        x=80+352*j
        p.line([(x,0),(x,149-j%3*45)],'#db9560',2)
        sparkle(p,x,149-j%3*45,18 if j!=1 else 13,CREAM)
    for j,c in enumerate(['#573e75',BLUE,'#28385b']):
        p.poly([(0,890)]+[(i,433+j*110+100*sin(i*.005+2*j)+24*sin(i*.017+.8))
                          for i in range(0,1921,5)]+[(1920,890)],c)
    for j in range(14):
        x=68+j*141
        tree(p,x,844,320+(j*157)%260,BLUE,'#242343')
    # The tab rises out of the page. A lavender scallop rim frames the bird.
    for r,c in [(433,INK),(426,FADE),(418,'#5e4e8d'),(391,INK),(383,'#303064')]:
        p.dot(960,532,r,c)
        p.box(960-r,532,2*r,346,0,c)
    for j in range(31):
        a=pi*j/30
        p.dot(960+405*cos(a),532-405*sin(a),6 if j%2 else 4,CREAM)
    for j in range(5):
        p.line([(960,500),(960+277*cos(j*tau/5),500+263*sin(j*tau/5))],BLUE,5)
    for s in [-1,1]:
        x=960+304*s
        for y in (333,439,551,657):
            sparkle(p,x,y,11 if y!=551 else 18,GOLD)
        for j in range(7):
            leaf(p,960+s*(236+13*j),730-j*64,-1.6+s*.73,74,19,'#63548d',BLUE)
    p.box(683,704,554,21,11,INK)
    p.box(683,700,554,12,6,'#3b3762')
    bird(p)
    # A deep spine and unequal leaf arcs make the open book read as a volume.
    p.box(37,846,1846,175,32,INK)
    p.box(42,842,1836,168,31,'#ab374b')
    p.box(57,851,1806,147,29,'#e66345')
    for side in [-1,1]:
        def at(x,y):
            return (960+side*x,y)
        for i in range(10):
            surf=[at(885*j/92,824+10*i-48*sin(pi*j/92)**.8) for j in range(93)]
            foot=[at(885*j/92,874+10*i-20*sin(pi*j/92)**.8) for j in reversed(range(93))]
            p.poly(surf+foot,'#c68964' if i%3==0 else '#ffcc82')
            p.line(foot,'#ffe4a3',5)
        page=[at(885*j/92,794-50*sin(pi*j/92)**.8) for j in range(93)]
        edge=[at(885*j/92,927-34*sin(pi*j/92)**.8) for j in reversed(range(93))]
        p.poly(page+edge,CREAM)
        p.line(edge,'#fdb862',6)
        p.line([at(800*j/64,895-32*sin(pi*j/64)) for j in range(65)],'#eaae6e',4)
        for i in range(21):
            p.dot(*at(i*37+85,909-30*sin(pi*(i+1)/22)),3,'#df9760')
        # Additional static leaves are behind the runner on the page.
        for j in range(8):
            x,y=at(788-(j%3)*107,804)
            a=-pi/2+side*(.65*sin(j*6.2)+.48*cos(j*3.5))
            leaf(p,x,y,a,129+35*j,36+4*j,[DARK,TEAL,INK][j%3],LEAF)
    for y,w,c in [(826,43,'#70384c'),(827,28,INK),(833,7,'#eab37a')]:
        p.box(140,y,1640,w,w/2,c)
    p.poly([(921,856),(993,856),(989,1059),(954,1039),(916,1059)],RUST)
    p.poly([(923,856),(979,856),(973,1038),(951,1024),(926,1037)],ROSE)
    sparkle(p,950,973,20,CREAM)
    return p.finish()


@lru_cache(maxsize=2)
def forest(radius):
    # One leaf, two punched portholes. Origins are screen pixels at the slide's left edge.
    tile=Image.new('RGBA',(2220,1720))
    p=Paint(tile)
    def crest(x):
        return 173-36*sin(.0041*x)-20*sin(.01*x)
    for j in range(10):
        x=89+j*98
        tree(p,x,340,165+106*(j%3)/2,TEAL,DARK)
    for k,col in [(0,DARK),(8,'#4cbea7'),(14,TEAL),(37,'#246361')]:
        p.poly([(k,829)]+[(x,crest(x)+k*.56) for x in range(k,1098-k,2)]
               +[(1098-k,829)],col)
    # Dense evergreen shapes stacked from back to front.
    for j in range(20):
        x=47+(j*77)%1019
        tree(p,x,827,320+(j*167)%270,'#195260',DARK)
    for j in range(3):
        p.poly([(3,833)]+[(x,674+j*46+39*sin(x*.0094-j))
                          for x in range(3,1095,3)]+[(1095,833)],
               ['#186060','#10494d','#0c3449'][j])
    for j in range(65):
        x=52+(j*163)%1000
        y=308+(j*73)%471
        sparkle(p,x,y,3+2*(j%4),LEAF)
    for x,y in [(677,670),(73,717),(445,780),(957,730)]:
        p.line([(x,y),(x+34,y-154)],LEAF,4)
        for j in range(5):
            for s in [-1,1]:
                leaf(p,x+6*j,y-28*j,-1.38+s*1.14,41-4*j,12,LEAF,DARK)
    # A tiny cottage, inlaid in the right half of the paper.
    p.box(719,512,215,164,3,DARK)
    p.box(734,514,185,151,4,'#2c9190')
    for j in range(6):
        p.line([(734,539+20*j),(917,539+20*j)],TEAL,5)
    p.box(864,415,28,76,1,DARK)
    p.poly([(681,530),(821,378),(975,530)],DARK)
    p.poly([(706,519),(821,399),(942,519)],LEAF)
    p.poly([(728,519),(821,426),(922,519)],'#165361')
    p.dot(822,483,21,LEAF)
    p.box(795,561,54,106,17,DARK)
    for x in (763,881):
        p.box(x-17,560,34,45,3,DARK)
        p.box(x-11,566,22,32,2,LEAF)
        p.line([(x,564),(x,600)],DARK,3)
        p.line([(x-13,582),(x+13,582)],DARK,3)
    for j in range(3):
        p.oval(871-18*j,377-38*j,13+j*5,9+j*5,LEAF)
    # The pale front edge is continuous across the whole registered stage.
    p.box(0,229,12,524,4,EDGE)
    for x,y in ((216,410),(392,598)):
        for extra,c in [(25,DARK),(19,LEAF),(14,DARK),(10,EDGE)]:
            p.dot(x,y,radius+extra,c)
        for i in range(28):
            a=tau*i/28
            p.dot(x+(radius+17)*cos(a),y+(radius+17)*sin(a),2,DARK)
        p.dot(x,y,radius,(0,0,0,0))
    p.box(0,807,1094,31,8,DARK)
    p.box(5,811,1084,14,5,LEAF)
    p.box(7,815,1080,5,2,TEAL)
    return tile


def travel(f):
    # Stop with the eye in view. Leave the return pass uninterrupted.
    if f<96:
        return 1216-560*ease(f,0,96)
    if f<167:
        return 656-504*ease(f,110,167)
    return 152+1064*ease(f,167,300)


@lru_cache(maxsize=4)
def slide(radius,half):
    layer=forest(radius)
    if half:
        shifted=Image.new('RGBA',layer.size)
        shifted.paste(layer,(1,0))
        layer=shifted
    tile=layer.resize((1110,860),Image.Resampling.LANCZOS)
    return tile,tile.getchannel('A')


def draw(frame,b):
    art=spread().copy()
    pos=round(2*travel(frame))
    tile,alpha=slide(b['radius'],pos%2)
    art.paste(tile,(pos//2,0),alpha)
    # Tiny moths move above the reading light, including during the peek.
    t=frame*tau/300
    for s in (-1,1):
        a=2*t+s*.7
        x=960+s*(542+162*cos(a))
        y=146+65*sin(a+t)
        im=art.crop((round(x)-52,round(y)-49,round(x)+52,round(y)+49))
        p=Paint(im.resize((208,196),Image.Resampling.BICUBIC),(52+x-round(x),49+y-round(y)))
        for d in [-1,1]:
            p.poly(arc(14*d,-5,9,17,d*(.48+.35*sin(9*t))),CREAM)
            p.poly(arc(11*d,9,7,11,d*(.8-.25*sin(9*t))),GOLD)
        p.dot(0,0,5,ROSE)
        p.line([(0,-4),(0,7)],RUST,3)
        art.paste(p.im.resize((104,98),Image.Resampling.LANCZOS),(round(x)-52,round(y)-49))
    return art
