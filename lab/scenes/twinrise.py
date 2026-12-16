"""A pair of paper aerostats in a brass pocket stereoscope."""
from functools import lru_cache
from math import sin, cos, pi, tau
from random import Random

from PIL import Image, ImageDraw

NIGHT, INK, GOLD, PEACH = '#193051', '#0c2039', '#e6ac60', '#ffd6a0'


def disc(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),c)


def spark(d,x,y,r,c):
    d.polygon([(x+r*cos(a*pi/4)*(1 if a%2==0 else .30),
                y+r*sin(a*pi/4)*(1 if a%2==0 else .30)) for a in range(8)],c)


@lru_cache(maxsize=1)
def valley():
    im = Image.new('RGB',(960,1080),'#101b32')
    d = ImageDraw.Draw(im)
    # A sunrise assembled from narrow, tinted sheets and cut mountain folds.
    d.rounded_rectangle((46,45,914,1035),76,INK,GOLD,2)
    for y in range(64,1001):
        u = max(0,min(1,(y-210)/610))
        c = tuple(round(a+(b-a)*u) for a,b in zip((28,48,85),(251,154,112)))
        d.line((65,y,895,y),c)
    rng = Random(1959)
    for j in range(160):
        x,y = rng.randrange(82,876),rng.randrange(83,659)
        if j%9==0:
            spark(d,x,y,rng.randrange(5,11),PEACH)
        else:
            disc(d,x,y,rng.choice([1,1,2]),rng.choice([GOLD,'#b4948f','#d99882']))
    for r,c in [(145,'#ce7971'),(132,'#eb8770'),(119,'#ff9d72'),(106,'#ffb779'),(96,PEACH)]:
        disc(d,479,842,r,c)
    for j,c in enumerate(['#bb6764','#86475e','#413960','#212c4a']):
        base = 813+57*j
        for x in range(-20,1100,135):
            a = rng.randrange(114,226)
            h = round(30+abs(x-480)*rng.uniform(.15,.39))
            top = base-h
            d.polygon([(x-a,base),(x,top),(x+a,base)],c)
            d.polygon([(x,top),(x+a,base),(x+42,base),(x+10,top+h*.39),
                       (x+18,top+h*.46)],['#eba074','#c66d62','#805163','#463954'][j])
        d.rectangle((0,base,960,1080),c)
    for x in range(32,954,18):
        ground = 1036-abs(x-460)//5
        h = rng.randrange(42,120)
        for i in range(3):
            y = ground-h+int(h*.23*i)
            w = 10+6*i
            d.polygon([(x,y),(x-w,y+h*.54),(x-3,y+h*.48),(x+w,y+h*.54)],INK)
        d.rectangle((x-10,ground-8,x+10,1080),INK)
    # The curved brass rails and four white inlaid screws define the picture plane.
    for pad,c in [(0,INK),(27,'#bb6e46'),(31,GOLD),(36,INK),(59,'#9f623d'),
                  (63,GOLD),(66,INK)]:
        d.rounded_rectangle((pad,pad,960-pad,1080-pad),radius=116-pad,
                            outline=c,width=27 if pad==0 else (24 if pad==36 else 4))
    for x in (0,960):
        for y in (0,1080):
            disc(d,x,y,46,INK)
    for x in (49,911):
        for y in (50,1030):
            for r,c in [(30,INK),(26,'#9e6039'),(22,GOLD),(18,NIGHT)]:
                disc(d,x,y,r,c)
            d.rectangle((x-7,y-7,x+7,y+7),'white')
    for y in (48,1032):
        for x in range(118,863,18):
            disc(d,x,y,2,GOLD)
        for x in (401,559):
            spark(d,x,y,14,PEACH)
        d.polygon([(480,y-30),(544,y),(480,y+30),(416,y)],GOLD)
        d.polygon([(480,y-25),(533,y),(480,y+25),(427,y)],INK)
        spark(d,480,y,19,PEACH)
    for x in (49,911):
        for y in range(120,963,12):
            d.line((x-4,y,x+4,y),GOLD if y%60==0 else '#945f45',2)
        for y in (214,540,866):
            d.polygon([(x,y-48),(x-18,y),(x,y+48),(x+18,y)],GOLD)
            d.polygon([(x,y-40),(x-15,y),(x,y+40),(x+15,y)],INK)
            spark(d,x,y,12,PEACH)
    return im


@lru_cache(maxsize=2)
def balloon(star):
    # Anti-aliased cut paper at 3x, then opaque white inlays at delivery size.
    s = 3
    im = Image.new('RGBA',(300*s,360*s))
    d = ImageDraw.Draw(im)
    def xy(x,y):
        return (round((150+x)*s),round((154+y)*s))
    def line(points,c,w):
        d.line([xy(x,y) for x,y in points],c,w*s,joint='curve')
    def poly(points,c):
        d.polygon([xy(x,y) for x,y in points],c)
    def oval(x,y,w,h,c):
        d.ellipse((*xy(x-w,y-h),*xy(x+w,y+h)),c)
    def bar(x,y,w,h,c):
        d.rectangle((*xy(x-w,y-h),*xy(x+w,y+h)),c)
    if star:
        tones = ['#b23149','#ed4c43','#ff7752','#ffc266','#ffc266','#fa8150','#dc433f','#8b324a']
        fold = '#8f2941'
    else:
        tones = ['#115379','#118b99','#17b9b3','#94dbc1','#94dbc1','#36c4b8','#188996','#244b73']
        fold = '#1d5068'
    for side in (-1,1):
        for w in (32,51):
            line([(side*w,73),(side*18,155)],INK,5)
            line([(side*w,73),(side*18,155)],GOLD,2)
        line([(side*30,103),(side*39,158)],INK,3)
        poly([(side*38,145),(side*30,159),(side*45,159)],tones[2])
        oval(side*38,145,3,3,GOLD)
    for w,h,y,c in [(25,15,164,INK),(22,12,164,'#ba623f'),(28,4,151,INK),(25,2,151,PEACH),
                    (18,2,175,GOLD),(20,1,168,GOLD)]:
        bar(0,y,w,h,c)
    for x in (-17,-12,12,17):
        line([(x,156),(x,172)],GOLD,1)
    # The gores share the same cut pattern but each has its own fold colour.
    oval(0,-131,20,7,GOLD)
    oval(0,-132,12,9,INK)
    def seam(k):
        return [(k*(120*sin(a*pi/118)**.72+22*(a/110)**3),-134+a*2.20)
                for a in range(111)]
    edges = [seam(k) for k in (-1,-.84,-.58,-.30,0,.30,.58,.84,1)]
    for i,tone in enumerate(tones):
        poly(edges[i]+edges[i+1][::-1],tone)
    for i,edge in enumerate(edges):
        line(edge,INK if i in (0,8) else fold,4 if i in (0,8) else 2)
    for y,c,w in [(-87,INK,9),(-87,GOLD,4),(54,INK,9),(54,PEACH,3)]:
        line([(x,y+14*(1-(x/95)**2)) for x in range(-92,93)],c,w)
    for level in (-87,54):
        for x in (-72,-36,0,36,72):
            y = level+14*(1-(x/95)**2)
            line([(x-18+i,y+12*sin(i*pi/36)) for i in range(37)],fold,3)
            oval(x,y+12,3,4,PEACH)
    for x in (-77,-56,56,77):
        poly([(x,-40),(x+6,-25),(x,-10),(x-6,-25)],PEACH)
        poly([(x,11),(x+5,23),(x,35),(x-5,23)],fold)
    line([(-61,103),(61,103)],INK,5)
    for y,w,c in [(103,53,INK),(103,49,GOLD),(111,43,INK),(113,36,fold)]:
        bar(0,y,w,5,c)
    for r,c in [(47,fold),(44,INK),(40,GOLD),(36,INK)]:
        oval(0,0,r,r,c)
    for i in range(16):
        a = tau*i/16
        oval(40*cos(a),40*sin(a),2,2,PEACH)
    for x,y in [(-100,0),(100,0),(0,-109),(0,164)]:
        for r,c in [(12,INK),(10,GOLD),(8,INK)]:
            oval(x,y,r,r,c)
    out = im.resize((300,360),Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(out)
    for x,y in [(-100,0),(100,0),(0,-109),(0,164)]:
        d.rectangle((146+x,150+y,154+x,158+y),'white')
    if star:
        spark(d,150,154,26,'white')
    else:
        disc(d,150,154,22,'white')
        disc(d,150,154,12,INK)
    return out


@lru_cache(maxsize=16)
def wisp(w,phase):
    dims = (2*w+8,w+16)
    im = Image.new('RGBA',tuple(4*i for i in dims))
    d = ImageDraw.Draw(im)
    x,y = (w+3)*4+phase,4*w
    for a,h in [(-.44,.24),(-.19,.43),(.21,.32),(.6,.17)]:
        disc(d,x+int(a*y),y-y*h,y*h,'#d78071')
    d.rounded_rectangle((x-y,y*.72,x+y,y+8),36,'#f1a379')
    d.line((x-y*.61,y+36,x+y*.28,y+36),PEACH,12)
    return im.resize(dims,Image.Resampling.LANCZOS)


def draw(frame,b):
    out = Image.new('RGB',(1920,1080),INK)
    t = frame*tau/300
    step = round(1.6*frame)
    for eye in (1,-1):
        view = valley().copy()
        for x,y,w,speed in [(153,460,48,1),(655,555,67,-1),(740,142,32,1),(226,761,59,-1)]:
            # Four subpixel phases keep a slow drift from stepping once every four frames.
            u,sub = divmod(speed*frame,4)
            cloud = wisp(w,sub)
            view.paste(cloud,(x+u-eye*4-w-3,y-w),cloud)
        for key,x,y,diff in [(True,240+step,330-round(frame/3+30*sin(t)),12 if b['star']=='near' else -12),
                             (False,720-step,634+round(frame/4-22*cos(t)),-8)]:
            sprite = balloon(key)
            view.paste(sprite,(x+eye*diff-150,y-154),sprite)
        out.paste(view,(-16,4) if eye==1 else (976,-4))
    return out
