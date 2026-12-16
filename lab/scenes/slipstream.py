"""Slipstream: a seaside limited express printed in two bands of colour."""
from functools import lru_cache
from math import sin, cos, pi
from random import Random
from PIL import Image, ImageDraw

INK, NAVY, SUN, GOLD = '#102539', '#16425c', '#ffd174', '#ee9447'


def disc(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),c)


@lru_cache(maxsize=1)
def station():
    art = Image.new('RGB',(1920,1080),INK)
    d = ImageDraw.Draw(art)
    rng = Random(368)
    for y in range(876):
        t = min(1,y/400)
        c = tuple(round((1-t)*l+t*r) for l,r in zip((231,96,74),(255,204,119)))
        d.line((0,y,1920,y),c)
    for r,c in [(162,'#f69555'),(149,'#fcad58'),(141,'#ffdd82')]:
        disc(d,1304,193,r,c)
    for x,y,w in [(0,74,337),(216,139,311),(1396,107,316),(861,112,134),(1617,182,315)]:
        for j in range(3):
            u = x+rng.randrange(75)
            d.rounded_rectangle((u,y+14*j,u+w*(3-j)//3,y+14*j+5),3,SUN)
    for x,y,r in [(1053,106,19),(1106,94,11),(1157,125,15),(517,96,13),(474,83,9)]:
        d.line((x-r,y-5,x-r//2,y-5,x,y+3,x+r//2,y-7,x+r,y-9),INK,3)
    # Split the mountain at each ridge, then lay a scalloped snow cap over the facets.
    for x,y,w,c,a in [(52,222,542,'#bc6263','#834d67'),(1656,166,732,'#b25662','#83516b'),
                      (682,68,804,'#7a4662','#573c5c'),(1885,202,460,'#883c57','#513d5c')]:
        d.polygon([(x-w,454),(x-w*.23,y+(454-y)*.32),(x,y),(x+w*.29,y+(454-y)*.41),(x+w,454)],c)
        d.polygon([(x,y),(x+w*.29,y+(454-y)*.41),(x+w,454),(x-29,454),(x-56,y+207),
                   (x+6,y+175),(x-17,y+120),(x+16,y+77)],a)
        d.polygon([(x-w*.23,y+(454-y)*.32),(x,y),(x+w*.29,y+(454-y)*.41),
                   (x+78,y+88),(x+90,y+127),(x,y+59),(x-40,y+102),(x-41,y+81)],SUN)
    for side in (-1,1):
        x0 = 960+side*98
        for i in range(79):
            x = x0+side*(14*i)
            y = 444-rng.randrange(17,98)-i
            d.rectangle((x,y,x+23,471),NAVY)
            d.rectangle((x,y,x+6,471),'#385376')
            for v in range(y+5,428,13):
                if rng.random()<.6:
                    d.rectangle((x+11,v,x+16,v+4),GOLD)
    for v in range(440,1080):
        t = (v-440)/640
        d.line((0,v,1920,v),tuple(round((1-t)*a+t*b) for a,b in zip((43,152,157),(14,52,77))))
    for i in range(980):
        x,y = rng.randrange(1920),rng.randrange(451,1080)
        c = rng.choice([SUN,GOLD]) if abs(x-1304)<rng.randrange(224) else rng.choice(['#41999d','#226783'])
        d.line((x,y,x+rng.randrange(8,90),y),c,rng.randrange(1,4))
    for i in range(8):
        x,y = rng.randint(0,1900),rng.randint(615,707)
        d.polygon([(x-24,y),(x+22,y),(x+14,y+7),(x-16,y+7)],INK)
        d.polygon([(x,y-31),(x+18,y-3),(x,y-3)],SUN)
    # Station track girders. Four white lightboxes are the fixed-frame witnesses.
    for v in (556,924):
        for x in range(-80,1960,332):
            d.polygon([(x-61,v),(x+61,v),(x+26,v+43),(x+19,v+142),
                       (x-19,v+142),(x-26,v+43)],INK)
            d.polygon([(x+4,v+14),(x+54,v+2),(x+22,v+43),(x+16,v+141),(x+4,v+141)],NAVY)
            d.rounded_rectangle((x-33,v+131,x+33,v+143),4,INK)
            for dx,l,h in [(-54,55,0),(9,52,3),(-29,62,8)]:
                d.line((x+dx,v+143+h,x+dx+l,v+143+h),'#54a6a9',2)
        d.rectangle((0,v-27,1920,v+16),INK)
        for y,c,w in [(-59,INK,7),(-61,GOLD,3),(-47,INK,5),(-30,INK,12),(-30,NAVY,4),(-19,GOLD,3),(13,NAVY,6)]:
            d.line((0,v+y,1920,v+y),c,w)
        for x in range(-48,1920,48):
            d.line((x,v-57,x+22,v-29,x+46,v-57),INK,5)
            d.line((x,v-11,x+9,v+6,x+22,v-11),NAVY,4)
            disc(d,x+35,v-2,3,GOLD)
        for x in (64,1856):
            for r,c in [(29,INK),(25,GOLD),(21,INK)]:
                disc(d,x,v,r,c)
            d.rectangle((x-8,v-8,x+7,v+7),'white')
    return art


@lru_cache(maxsize=4)
def express(east,sign):
    s = 3
    im = Image.new('RGBA',(680*s,240*s))
    d = ImageDraw.Draw(im)
    base,shade,light = ('#e74834','#a92b38','#ff9952') if east else ('#15b1ac','#156689','#8ddabf')
    def xy(x,y):
        return ((340+x)*s,(120+y)*s)
    def poly(points,c):
        d.polygon([xy(x,y) for x,y in points],c)
    def line(points,c,w):
        d.line([xy(x,y) for x,y in points],fill=c,width=w*s,joint='curve')
    def rect(x,y,u,v,c,r=0):
        d.rounded_rectangle((*xy(x,y),*xy(u,v)),radius=r*s,fill=c)
    # Silhouette, bogies and streamlining. The witness strip is a separate light panel.
    rect(-306,69,240,98,INK,14)
    for x in (-259,-205,135,189):
        for r,c in [(24,INK),(18,'#557185'),(13,INK),(7,GOLD)]:
            disc(d,*xy(x,83),r*s,c)
    rect(-290,-106,95,-83,INK,11)
    rect(-281,-103,86,-98,light,2)
    rect(-313,-90,137,85,INK,35)
    nose = [(111,-90),(157,-88),(177,-80),(244,-29),(296,-6),(318,6),(329,24),
            (329,45),(303,67),(282,75),(220,83),(97,85)]
    poly(nose,INK)
    rect(-306,-83,138,77,base,27)
    poly([(105,-83),(156,-81),(175,-74),(242,-22),(292,0),(312,10),(323,26),
          (323,40),(301,61),(278,69),(212,77),(105,77)],base)
    poly([(-301,49),(320,39),(299,60),(275,68),(205,77),(-283,77)],shade)
    line([(-300,32),(175,32),(321,22)],SUN,7)
    line([(-301,46),(156,46),(319,34)],light,4)
    line([(-293,-72),(148,-72)],light,6)
    poly([(150,-68),(172,-68),(229,-23),(203,-21),(169,-29)],INK)
    poly([(163,-64),(171,-64),(218,-27),(193,-30)],'#608e98')
    rect(-300,-59,155,18,INK,12)
    for x in (-289,-223,-157,72):
        rect(x,-52,x+54,10,NAVY,8)
        rect(x+4,-47,x+50,-42,'#72989d',2)
        poly([(x+14,-38),(x+35,-38),(x+23,5),(x+3,5)],'#27536a')
    for j in range(3):
        x = 197+18*j
        line([(x,10),(x+13,1),(x-1,-8)],SUN,4)
    rect(286,7,310,14,SUN,3)
    for x in range(-271,-179,11):
        rect(x,56,x+5,65,INK)
    for x in (-292,-172,147,208):
        rect(x,67,x+8,69,light)
    for x in (-106,106):
        for r,c in [(17,INK),(14,GOLD),(12,INK)]:
            disc(d,*xy(x,0),r*s,c)
    rect(-67,-91,67,83,INK,13)
    for x in (-60,60):
        line([(x,-80),(x,69)],light,3)
        for y in (-76,69):
            disc(d,*xy(x,y),3*s,SUN)
    im = im.resize((680,240),Image.Resampling.LANCZOS)
    if not east:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    d = ImageDraw.Draw(im)
    for x in (234,446):
        d.rectangle((x-6,114,x+5,125),'white')
    for row in range(128):
        u = 340+sign*round((row-63.5)/4)
        d.line((u-16,56+row,u+15,56+row),'white')
    return im


def draw(frame,b):
    out = station().copy()
    readout = 1 if b['readout']=='top-first' else -1
    for k,y in ((1,388),(-1,756)):
        x = 960+k*(frame-150)*4
        body = express(k==1,k*readout)
        out.paste(body,(x-340,y-120),body)
    return out
