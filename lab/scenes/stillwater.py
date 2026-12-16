"""A sunbird pauses above the lake as the camera glides past two lamps."""
from functools import lru_cache
from math import cos, sin, pi, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lab.paint import ease

GOLD = '#ffca52'
SAND = '#ffed9b'
FIRE = '#ff6838'
RED = '#df3930'
WINE = '#ad2834'


def curve(a, b, c, d):
    return [tuple((1-t)**3*i + 3*t*(1-t)**2*j + 3*t*t*(1-t)*k + t**3*l
                  for i,j,k,l in zip(a,b,c,d)) for t in (n/24 for n in range(25))]


class Pen:
    def __init__(self, im, x=0, y=0, scale=2):
        self.d = ImageDraw.Draw(im)
        self.x, self.y, self.s = x, y, scale

    def pt(self, p):
        return (round((p[0]+self.x)*self.s), round((p[1]+self.y)*self.s))

    def poly(self, pts, col):
        self.d.polygon([self.pt(pt) for pt in pts], col)

    def line(self, pts, col, width=1):
        self.d.line([self.pt(pt) for pt in pts], col, round(width*self.s), joint='curve')

    def oval(self, x, y, w, h, col):
        self.d.ellipse([self.pt((x-w,y-h)),self.pt((x+w,y+h))], col)

    def star(self, x, y, size, col):
        self.poly([(x+cos(i*pi/4)*size*r,y+sin(i*pi/4)*size*r*1.5)
                   for i,r in enumerate([1,.26]*4)], col)


def hills(p, y, height, colour, seed):
    rng = np.random.default_rng(seed)
    x = np.arange(0,2321,2)
    heights = np.interp(x, np.arange(0,2401,100), rng.uniform(.04,1,25))
    h = heights + .056*np.sin(x/11)+.03*np.cos(x/6)+.012*np.sin(x/1.5)
    ridge = list(zip(x, y-height*h))
    p.poly(ridge+[(2320,600),(0,600)], colour)
    return ridge


def landscape():
    """The top half of the world, with room to pan left and tilt up."""
    colours = np.array([[9,22,64],[20,43,97],[57,68,142],[116,98,156],[123,136,180]])
    rows = np.arange(1200)
    sky = np.column_stack([np.interp(rows,[0,420,790,1000,1200],c) for c in colours.T])
    im = Image.fromarray(np.repeat(sky.astype('uint8')[:,None],4640,axis=1))
    p = Pen(im)
    rng = np.random.default_rng(733)
    for _ in range(335):
        x,y = rng.uniform((0,0),(2320,475))
        r = rng.uniform(.5,1.9)
        if r > 1.8:
            p.star(x,y,2*r,'#899cdc')
        else:
            p.oval(x,y,r,r,'#7191c5')
    # A pale crescent and layered cirrus over the distant pass.
    mx,my = 1370,196
    for r,c in [(82,'#283d7b'),(70,'#2f4886'),(61,'#405a96')]:
        p.oval(mx,my,r,r,c)
    p.oval(mx,my,51,51,'#99c1e5')
    p.oval(mx+16,my-14,46,46,'#405a96')
    p.star(mx+12,my-9,11,'#8aace0')
    for x,y in [(102,250),(624,212),(1215,234),(1715,265),(1614,130),(890,104)]:
        for i in range(4):
            w = rng.uniform(44,135)
            p.oval(x+42*i,y+10*i,w,1.7,'#566699')
    hills(p,565,192,'#565b9c',3)
    hills(p,584,142,'#343e80',24)
    ridge = hills(p,602,83,'#132652',10)
    for x,y in ridge[::3]:
        h = rng.uniform(4,32)
        p.poly([(x-5,y+12),(x,y-h),(x+5,y+12)],'#132652')
    for _ in range(50):
        x = rng.integers(0,2320)
        y = rng.integers(569,597)
        p.oval(x,y,1.4,1.4,'#979bd1')
    return im.resize((2320,600),Image.Resampling.LANCZOS)


def lamp(p, x):
    for y,w,h,col in [(0,69,6,'#091c3e'),(-8,37,8,'#112551'),(-17,29,4,'#557395')]:
        p.oval(x,y,w,h,col)
    p.poly([(x-16,-18),(x-9,-140),(x+9,-140),(x+16,-18)],'#0a1a37')
    p.line([(x-9,-22),(x-4,-136)],'#436c91',2.5)
    for s in (-1,1):
        p.poly([(x+s*38,-146),(x+s*19,-173),(x+s*20,-117)],'#162653')
    p.oval(x,-142,29,31,'#112449')
    p.oval(x,-142,21,24,'#5f70c2')
    p.oval(x,-142,12,19,'#92c3f5')
    p.line([(x,-167),(x,-116)],'#31477c',3)
    p.poly([(x-58,-162),(x-27,-172),(x,-196),(x+27,-172),(x+58,-162),
            (x+36,-158),(x-36,-158)],'#081937')
    p.line([(x-53,-164),(x-21,-178),(x,-196),(x+21,-178),(x+53,-164)],'#446e9f',3)
    p.oval(x,-199,4,8,'#8aacea')
    for y in (-114,-93,-38):
        p.line([(x-18,y),(x+18,y)],'#5380a5',4)


@lru_cache(maxsize=1)
def world():
    sky = landscape()
    im = Image.new('RGB',(2320,1200))
    im.paste(sky)
    water = sky.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    water = Image.blend(water,Image.new('RGB',sky.size,'#021d37'),.46)
    im.paste(water,(0,600))
    rng = np.random.default_rng(9)
    p = Pen(im,0,600,1)
    for _ in range(525):
        x,y = rng.uniform((0,1),(2320,570))
        hue = rng.choice(['#283973','#314576','#3c5684','#1b375f'])
        p.oval(x,y,rng.uniform(4,61),rng.uniform(.2,1.5),hue)
    # Small islands of moonlight and reflected lanterns.
    for x in (410,1370,1910):
        for k in range(73):
            y = rng.uniform(53,510)
            p.oval(x+rng.normal(0,35),y,rng.uniform(3,27),1,'#5b7ca0')
    p.line([(0,-1),(2319,-1)],'#32bde3',4)
    layer = Image.new('RGBA',(400,904))
    lamp(Pen(layer,100,226),0)
    lamp_im = layer.resize((200,452),Image.Resampling.LANCZOS)
    ghost = lamp_im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    ghost.putalpha(ghost.getchannel('A').point(lambda n: n*.55))
    for x in (410,1910):
        im.paste(ghost,(x-100,374),ghost)
        im.paste(lamp_im,(x-100,374),lamp_im)
        p.oval(x,0,25,25,'#090e2b')
        p.oval(x,0,21,21,'#62499f')
        p.oval(x,0,16,16,'#cb4df8')
    data = np.asarray(im,dtype=np.int16)
    grain = rng.normal(0,1.65,data.shape[:2]).astype(np.int16)
    return Image.fromarray(np.clip(data+grain[:,:,None],0,255).astype('uint8'))


def feather(p, base, end, width, col, shine):
    # Two bowed edges and a bright central shaft.
    bx,by = base
    ex,ey = end
    dx,dy = ex-bx,ey-by
    ux,uy = -dy/(dx*dx+dy*dy)**.5,dx/(dx*dx+dy*dy)**.5
    def point(t,h):
        return bx+dx*t+ux*h*width, by+dy*t+uy*h*width
    p.poly(curve(base,point(.25,.87),point(.69,.46),end)
           +curve(end,point(.8,-.19),point(.1,-1.07),base),col)
    p.line(curve(point(.05,0),point(.23,.08),point(.74,.24),point(.94,.015)),shine,2)


def sunbird(frame, ox, oy):
    layer = Image.new('RGBA',(460*3,360*3))
    p = Pen(layer,326+ox,180+oy,3)
    t = frame*tau/54
    lift = .5+.5*sin(t)
    # Forked tail and trailing edge of the farther wing.
    for i,(col,c) in enumerate([(WINE,FIRE),(RED,GOLD),(FIRE,SAND)]):
        feather(p,(-107,23),(-301+i*24,54-i*31+16*cos(t-.7)),34,col,c)
    for i in range(6):
        feather(p,(-48,12),(-60-15*i,-30-118*lift+i*6),35,RED,FIRE)
    # Belly, collar and hooked throat.
    p.poly(curve((-212,26),(-161,12),(-73,-76),(8,-34))
           +curve((8,-34),(61,7),(0,77),(-90,65))
           +curve((-90,65),(-126,54),(-173,33),(-212,26)),FIRE)
    p.poly(curve((-185,28),(-94,25),(-36,60),(29,0))
           +curve((29,0),(20,86),(-98,91),(-185,28)),GOLD)
    p.poly(curve((-90,65),(-3,58),(-5,20),(31,-3))
           +curve((31,-3),(16,53),(-40,75),(-90,65)),SAND)
    # A single sweeping fan. The tips continue to move during the hover.
    for i in range(10):
        x = -237+i*14+14*cos(t+.28*i)
        y = 86-235*lift+7*i+15*sin(t-.18*i)
        feather(p,(-54,17),(x,y),38,
                [WINE,RED,'#f5442b',FIRE,'#ff8636'][i//2],GOLD)
    for i in range(5):
        feather(p,(-41,18),(-159+i*16,38-74*lift+8*i),28,RED,GOLD)
    p.oval(-8,0,43,42,FIRE)
    p.poly(curve((-75,-32),(-28,-25),(-14,-72),(29,-18))
           +curve((29,-18),(-20,-34),(-32,21),(-75,-32)),GOLD)
    p.poly([(22,-9),(111,-4),(26,12)],'#ffac37')
    p.poly([(22,-9),(111,-4),(23,-1)],SAND)
    p.line(curve((-42,10),(-31,22),(-20,32),(-1,33)),SAND,4)
    for i in range(3):
        p.oval(-66+11*i,-5+7*i,3,3,SAND)
    for r,c in [(22,SAND),(18,'#65213d'),(13,'#1ff9b4')]:
        p.oval(0,0,r,r,c)
    p.oval(0,0,7,7,'#101d43')
    p.oval(2,-3,2.7,2.7,'#ffffff')
    return layer.resize((460,360),Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def halo():
    im = Image.new('RGBA',(620,420))
    p = Pen(im,310,210,1)
    p.oval(0,0,188,106,(248,95,29,65))
    return im.filter(ImageFilter.GaussianBlur(51))


def draw(frame,b):
    dx = 150-frame
    dy = round(-36 + 72*ease(frame,115,210))
    first = min(1,max(0,(frame-24)/100))
    second = min(1,max(0,(frame-b['second_launch'])/102))
    ex = 620+dx+430*ease(first,0,1)+400*ease(second,0,1)
    ey = 210+b['rise_px']*sin(pi*first)+65*sin(pi*second)
    x,height = round(ex),round(ey)
    line = 540+dy
    source = world()
    im = source.crop((200-dx,60-dy,2120-dx,1140-dy))
    bird = sunbird(frame,ex-x,height-ey)
    reflected = bird.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    reflected = reflected.point([round(.83*i) for i in range(256)]*2+
                                [round(.87*i+29) for i in range(256)]+list(range(256)))
    for sign,sprite in ((-1,bird),(1,reflected)):
        y = line+sign*height
        im.paste(halo(),(x-390,y-210),halo())
        im.paste(sprite,(x-326,y-180),sprite)
    return im
