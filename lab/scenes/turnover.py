"""Turnover: an enamel stadium counter in the last light of the day."""
from functools import lru_cache
from math import cos, pi, sin, tau

import numpy as np
from PIL import Image, ImageDraw

from lab.paint import Paint

NAVY = '#152943'
BLACK = '#101c32'
GOLD = '#f2ac58'
MILK = '#ffedbd'
CORAL = '#f25844'
STEEL = '#346679'


def star(p, x, y, r, colour):
    p.poly([(x + sin(k*pi/5)*r*(.47 if k%2 else 1),
             y - cos(k*pi/5)*r*(.47 if k%2 else 1)) for k in range(10)], colour)


def marquee(p):
    # Original, bevel-cut S C O R E sign. The paths use a 6 x 8 grid.
    strokes = [
        [[(6,1),(1,1),(1,4),(5,4),(5,7),(0,7)]],
        [[(6,1),(1,1),(1,7),(6,7)]],
        [[(1,1),(5,1),(5,7),(1,7),(1,1)]],
        [[(1,8),(1,1),(5,1),(5,4),(1,4)],[(3,4),(5.7,7.8)]],
        [[(6,1),(1,1),(1,7),(6,7)],[(1,4),(5,4)]],
    ]
    for i, glyph in enumerate(strokes):
        for off, color in ((5, '#92373a'), (0, MILK)):
            for path in glyph:
                p.line([(744+(i-2)*92+(x-3)*10, 238+off+y*10)
                        for x, y in path], color, 17)


@lru_cache(maxsize=1)
def stadium():
    sky = np.array([[18,35,73], [79,74,128], [235,112,89], [255,195,112]])
    grad = np.stack([np.interp(np.arange(2160), [0, 490, 1020, 1510], c)
                     for c in sky.T], axis=1).astype('uint8')
    board = Image.fromarray(grad[:,None,:]).resize((3840,2160))
    p = Paint(board)
    for x, y, r in [(50,90,7),(380,59,8),(556,130,5),(798,78,12),
                    (1230,66,5),(1420,93,11),(1638,106,6),(1850,74,6)]:
        p.poly([(x,y-r*1.7),(x+2,y-2),(x+r,y),(x+2,y+2),(x,y+r*1.7),
                (x-2,y+2),(x-r,y),(x-2,y-2)], MILK)
    for k in range(2):
        for i in range(32):
            height = (73*i+31*k)%119
            x = i*67-34*k
            p.box(x, 690+74*k-height, 65, 300, 2, ('#774362', '#48395b')[k])
            for j in range(4):
                if (i+2*j)%3:
                    p.box(x+12+12*j, 706+74*k-height, 6, 10, 1, GOLD)
    for side in (-1, 1):
        x = 960+side*817
        p.line([(x,270), (x,758)], NAVY, 32)
        for k in range(3):
            p.line([(x-30,332+108*k), (x+30,332+108*k)], BLACK, 8)
        p.box(x-119,158,238,139,14,NAVY)
        p.box(x-111,166,222,123,10,'#704240')
        for j in range(3):
            for i in range(6):
                u, v = x-90+36*i, 193+36*j
                p.dot(u,v,16,GOLD)
                p.dot(u,v,12,'#fff7cd')
        # Three pennants on either side of the central baseball.
        for k in range(3):
            u = 960+side*(136+114*k)
            p.line([(u,111+k*10),(u,202)], BLACK, 7)
            p.poly([(u,110+k*10),(u+side*88,133+k*10),(u,160+k*10)],
                   [CORAL, MILK, '#62d8bc'][k])
        p.box(960+side*535-47,815,94,227,4,BLACK)
        p.box(960+side*535-32,815,64,227,4,STEEL)
    for y, c in [(763,BLACK),(791,'#38556d'),(886,BLACK),(903,'#22505b')]:
        p.box(0,y,1920,200,0,c)
    for i in range(71):
        x = 12+i*27
        p.dot(x,777,6,GOLD if i%3 else CORAL)
        for k in range(3):
            p.box(x,808+24*k,17,9,4,[NAVY, '#65859b','#d87261'][(i*17+i*k)%3])
    p.oval(960,1307,1342,368,'#81b485')
    p.oval(960,1314,1320,365,'#347865')
    p.oval(960,1337,1270,351,'#398a70')
    p.oval(960,1355,1182,323,'#449c75')
    p.poly([(960,964),(1352,1080),(568,1080)],'#c5684b')
    p.poly([(960,1003),(1202,1080),(718,1080)],'#528361')
    p.line([(633,1080),(960,983),(1287,1080)], MILK,4)
    p.poly([(960,967),(1002,983),(960,1000),(918,983)], MILK)
    for x in [430,1490]:
        p.box(x-88,898,176,60,10,BLACK)
        p.box(x-60,896,120,43,7,'#536373')
    # Deep lacquer, brushed fittings and a bevel around the crank panel.
    for d, colour in [(0,BLACK),(12,'#fff3aa'),(19,'#be7146'),(28,NAVY),
                      (41,CORAL),(51,'#872f3c'),(58,'#b84241')]:
        p.box(180+d,180+d,1560-2*d,692-2*d,72-d,colour)
    p.box(269,344,950,421,50,'#80293b')
    p.box(269,334,950,421,50,GOLD)
    p.box(275,340,938,409,44,BLACK)
    p.box(287,352,914,385,36,STEEL)
    for cx in [464,744,1024]:
        p.box(cx-135,367,270,354,26,MILK)
        p.box(cx-132,370,264,348,23,BLACK)
        for s in (-1,1):
            p.poly([(cx+s*134,533),(cx+s*134,555),(cx+s*121,544)],GOLD)
    marquee(p)
    for side in (-1,1):
        for j in range(3):
            p.box(744+side*338-64+j*7,267+j*16,128-j*14,7,2,GOLD)
        star(p,744+side*430,286,22,MILK)
    for i in range(23):
        x = 326+38*i
        p.dot(x,788,12,BLACK)
        p.dot(x,788,8,'#dd7749')
    for x in (221,1699):
        for y in (221,831):
            p.dot(x,y,16,BLACK)
            p.dot(x,y,11,GOLD)
            p.line([(x-5,y+5),(x+5,y-5)],'#93503e',4)
    for r,c in [(109,BLACK),(100,GOLD),(92,CORAL),(83,MILK)]:
        p.dot(960,114,r,c)
    for s in (-1,1):
        pts = [(960+s*(40+28*((n-8)/8)**2), 114+(n-8)*7) for n in range(17)]
        p.line(pts,'#d55346',4)
        for n,(x,y) in enumerate(pts[1:-1:2]):
            p.line([(x-5,y-4*s),(x+5,y+4*s)], '#cd463d',4)
    return p.finish()


@lru_cache(maxsize=1)
def dial():
    # Render the dial in its own supersampled square to preserve short steps.
    im = Image.new('RGB',(2712,2712),'#b84241')
    p = Paint(im,(678,678),3)
    for r,c in ((225,'#7e2d3d'), (219,GOLD),(212,MILK),(206,BLACK),(198,NAVY)):
        p.dot(0,0,r,c)
    for n in range(60):
        a = tau*n/60
        i = 174 if n%5==0 else 183
        p.line([(sin(a)*r,-cos(a)*r) for r in [i,191]],
               GOLD if n%5==0 else '#76939b', 6 if n%5==0 else 3)
    for r,c in ((158,STEEL),(155,BLACK),(149,'#28445c'),(111,'#365a6a'),
                (106,'#28445c'),(97,NAVY)):
        p.dot(0,0,r,c)
    for n in range(10):
        a = tau*(n+.5)/10
        star(p,74*sin(a),74*cos(a),10,'#dc9758')
    return im


@lru_cache(maxsize=1)
def dial_mask():
    mask = Image.new('L',(2712,2712))
    ImageDraw.Draw(mask).ellipse((6,6,2706,2706),fill=255)
    return mask.resize((452,452),Image.Resampling.LANCZOS)


def crank(angle):
    im = dial().copy()
    p = Paint(im,(678,678),3)
    dx,dy = sin(angle),-cos(angle)
    x,y = 143*dx,143*dy
    for width, shade, off in ((63,BLACK,6),(57,'#c37945',0),(46,GOLD,-1),(33,MILK,-2),
                              (22,'#be6842',-1)):
        p.line([(0,off),(x,y+off)], shade, width)
    for r, shade in ((47,BLACK), (40,GOLD), (34,'#754442'), (28,'#45ecce')):
        p.dot(0,0,r,shade)
    for r, shade in ((44,BLACK),(38,'#ffb365'),(33,'#8d2344'),(27,'#fa2b76')):
        p.dot(x,y,r,shade)
    p.dot(x-7,y-9,6,'#ffa5cd')
    return im.resize((452,452),Image.Resampling.LANCZOS)


@lru_cache(maxsize=2)
def strip(high):
    """Two successive number faces, one printed index mark on each side."""
    src = Image.new('RGB',(480,1200),'#fff0c5')
    d = ImageDraw.Draw(src)
    for slot, num in enumerate((0,1) if high else (9,0)):
        center = 160+280*slot
        def polygon(vertices, fill):
            d.polygon([((120+x)*2,(center+y)*2) for x,y in vertices],fill)
        def chamfer(x,y,w,h,k,colour):
            polygon([(x+k,y),(x+w-k,y),(x+w,y+k),(x+w,y+h-k),
                     (x+w-k,y+h),(x+k,y+h),(x,y+h-k),(x,y+k)],colour)
        if num == 1:
            polygon([(-50,-65),(-5,-102),(26,-102),(26,66),(60,66),(60,102),
                     (-52,102),(-52,66),(-18,66),(-18,-51),(-50,-27)],NAVY)
        else:
            chamfer(-68,-102,136,204,25,NAVY)
            if num == 0:
                chamfer(-26,-66,52,132,8,'#fff0c5')
            else:
                chamfer(-26,-66,52,53,8,'#fff0c5')
                polygon([(-72,23),(26,23),(26,66),(-72,66)],'#fff0c5')
        for x in (-98,98):
            tint = '#e44731' if not slot else '#0b927a'
            d.rounded_rectangle(((120+x-10)*2,(center-7)*2,
                                 (120+x+10)*2-1,(center+7)*2-1),3,tint)
        if slot == 0:
            d.rectangle((0,592,479,597),'#d7a766')
            d.rectangle((0,602,479,605),'#ffe6a7')
    return src.resize((240,600), Image.Resampling.LANCZOS)


@lru_cache(maxsize=130)
def tile(high,shift):
    a = np.array(strip(high).crop((0,shift,240,320+shift)))
    y = np.arange(320)
    shade = 1-.22*((y-159.5)/160)**6
    return Image.fromarray(np.uint8(a*shade[:,None,None]))


def draw(frame,brief):
    result = stadium().copy()
    rotation = pi*(1-cos(tau*frame/300))
    spread = 20 if brief['coupling']=='cascade' else 0
    for n,cx in enumerate((464,744,1024)):
        u = min(1,max(0, (rotation*180/pi-144-(1-n)*spread)/72))
        offset = round(280*u*u*(3-2*u))
        result.paste(tile(n==0, offset),(cx-120,384))
    result.paste(crank(rotation),(1214,318), dial_mask())
    pen = ImageDraw.Draw(result)
    # A pennant-side firework celebrates reaching triple digits.
    for f0, x, y, colour in [(89,398,90,'#ffde78'),(96,1462,99,'#93fae5'),
                             (109,1572,125,'#ffe69f'),(128,500,85,'#ff9780')]:
        t = (frame-f0)/54
        if 0<t<1:
            for k in range(16):
                a = tau*k/16
                r = (123 if k%2==0 else 87)*(1-(1-t)**2)
                start = r*(.5+.5*t)
                path = [(x+sin(a)*m, y+cos(a)*m+32*t*t) for m in (start,r)]
                pen.line(path, fill=colour, width=round(5*(1-t)+1))
    for sign in (-1,1):
        x=1440+sign*77
        y=266
        active = (sign==1) == (frame<150)
        c = MILK if active else '#855455'
        pen.ellipse((x-28,y-28,x+28,y+28),fill=NAVY,outline=GOLD,width=3)
        pen.rectangle((x-12,y-3,x+12,y+3),fill=c)
        if sign==1:
            pen.rectangle((x-3,y-12,x+3,y+12),fill=c)
    for n in range(23):
        lamp = max(0,cos(tau*(n/23-frame/100)))**4
        color = tuple(round(u+(v-u)*lamp) for u,v in zip((219,108,62),(255,246,138)))
        x=326+38*n
        pen.ellipse((x-8,780,x+8,796),color)
    return result
