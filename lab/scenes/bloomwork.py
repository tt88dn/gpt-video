"""Two enamel flowers wind and unwind inside a garden cabinet."""
from functools import lru_cache
from math import pi, sin, cos, tau

import numpy as np
from PIL import Image, ImageDraw

INK = '#061929'
BRASS = '#e9ae5a'
MILK = '#ffe5a2'


def at(o, a, along, across=0):
    return (o[0]+along*cos(a)-across*sin(a), o[1]+along*sin(a)+across*cos(a))


class Brush:
    def __init__(self, w, h, scale, base=(0, 0, 0, 0)):
        self.s = scale
        self.im = Image.new('RGBA', (w*scale, h*scale), base)
        self.d = ImageDraw.Draw(self.im)

    def pt(self, p):
        return tuple(round(self.s*(x+.5)-.5) for x in p)

    def disk(self, p, r, fill):
        x, y = p
        self.d.ellipse([self.pt((x-r,y-r)), self.pt((x+r,y+r))], fill)

    def poly(self, pts, colour):
        self.d.polygon([self.pt(p) for p in pts], colour)

    def line(self, pts, colour, width=1):
        self.d.line([self.pt(p) for p in pts], colour, max(1,round(self.s*width)), joint='curve')

    def ring(self, p, r, colour, width=1):
        x, y = p
        self.d.ellipse([self.pt((x-r,y-r)),self.pt((x+r,y+r))], outline=colour,
                       width=max(1,round(width*self.s)))

    def finish(self):
        return self.im.resize((self.im.width//self.s,self.im.height//self.s),Image.Resampling.LANCZOS)


def petal(p, origin, a, start, end, radius, col, light, dark, bend=0):
    """A pleated leaf with a curved midrib and a fold on one side."""
    t = [i/28 for i in range(29)]
    def side(h):
        return [at(origin, a, start+(end-start)*u,
                   bend*sin(pi*u)+h*radius*sin(pi*u)**.85*(.68+.65*u)) for u in t]
    top, mid, bottom = side(-1), side(0), side(1)
    p.poly(top+bottom[::-1], col)
    p.poly(mid+bottom[::-1], dark)
    p.line(top,light,1.6)
    p.line(mid[:-2],light,1.15)


def sparkle(p, o, r, color):
    p.poly([at(o,i*pi/4,(r if i%2==0 else r*.26)) for i in range(8)],color)


@lru_cache(maxsize=1)
def casework():
    p = Brush(1920,1080,2,INK)
    # A speckled lacquered panel with a thin brass return.
    for step in range(140):
        k = step/139
        c = tuple(round(v+k*d) for v,d in zip((4,17,32),(11,46,43)))
        rx,ry = 1340-1060*k, 832-660*k
        p.d.ellipse([p.pt((960-rx,540-ry)),p.pt((960+rx,540+ry))], c)
    for border,radius,colour,width in [(20,54,'#3e603e',3),(29,48,BRASS,1.7),(45,35,'#756443',1)]:
        p.d.rounded_rectangle([p.pt((border,border)),p.pt((1919-border,1079-border))],
                              radius*p.s,outline=colour,width=round(width*p.s))
    rand = np.random.default_rng(132)
    for _ in range(440):
        pos = tuple(rand.uniform((66,66),(1854,1014)))
        if rand.uniform()<.085:
            sparkle(p,pos,rand.uniform(4,10),'#ac955f')
        else:
            p.disk(pos,rand.uniform(.4,1.65),'#7a9279')
    # Elliptic engraving, with each corner treated as a different stem.
    for x,y,rad in [(671.5,539.5,433),(1343.5,539.5,338)]:
        for r,col,w in [(rad+15,'#254b4a',1.2),(rad,'#87734a',2),
                        (rad-5,'#88744e',1)]:
            p.ring((x,y),r,col,w)
        for j in range(132):
            a=tau*j/132
            o=at((x,y),a,rad+4)
            p.line([o,at(o,a,8 if j%3 else 15)],'#967c50',1)
        p.disk((x,y),rad-18,'#071926')
        p.ring((x,y),rad-18,'#594732',2)
        p.ring((x,y),rad-24,'#2f514c',2)
    for flip in (0,1):
        for bottom in (0,1):
            def local(x,y):
                return (1919-x if flip else x,1079-y if bottom else y)
            root = local(65,64)
            p.disk(root,12,'#492e21')
            p.disk(root,9,BRASS)
            p.disk(root,5,'#825531')
            # Curled stems wrap around the cabinet, never over the gears.
            def stem(s):
                return local(86+(126 if flip else 83)*s+30*sin(5*s),487-387*s)
            pts=[stem(i/80) for i in range(81)]
            p.line(pts,'#946a36',5)
            p.line(pts,BRASS,1.4)
            for j in range(10):
                s = .09+j*.087
                o=stem(s)
                a = (-.82 if j%2 else -2.09)+.23*sin(s*7)
                if flip:
                    a=pi-a
                if bottom:
                    a=-a
                l = (113 if j%2 else 68)*(1-.25*s)
                petal(p, o, a, 0,l,.18*l,'#255d60','#64b296','#0c373f',l*.11)
            o=stem(.94)
            for j in range(7):
                petal(p,o,tau*j/7+bottom,1,51,11,'#c05e4e','#ffce84','#7c2942',-6)
            p.disk(o,11,BRASS)
            p.disk(o,6,MILK)
            # A horizontal spray to carry the eye around the empty corners.
            n = 8 if not flip else 14
            points = [local(251+j*36,92+15*cos(j*.56)+(.205*j*36 if flip else 0))
                      for j in range(n)]
            p.line(points,'#936c43',1.4)
            for j,o in enumerate(points):
                a = (.65 if j%2 else -.63)
                if flip:
                    a=pi-a
                if bottom:
                    a=-a
                petal(p,o,a,0,54,8,'#266263','#6ba890','#15424b',7)
                p.disk(o,3.5,BRASS)
    base = np.asarray(p.finish().convert('RGB')).astype(np.int16)
    grain = rand.normal(0,1.8,base.shape[:2]).astype(np.int16)
    return Image.fromarray(np.clip(base+grain[:,:,None],0,255).astype('uint8'))


def teeth(count, radius):
    # Decorative trapezoidal teeth. The two alternating silhouettes leave
    # a visible sliver of dark lacquer between them, including at reversal.
    rim = [(-.5,-21),(-.318,-21),(-.282,-18),(-.165,13),(-.125,17),
           (.125,17),(.165,13),(.282,-18),(.318,-21)]
    for i in range(count):
        for offset,delta in rim:
            yield tau*(i+offset)/count, radius+delta


@lru_cache(maxsize=2)
def wheel(count):
    r = 16*count
    extent = r+28
    p = Brush(2*extent,2*extent,3)
    o=(extent-.5,extent-.5)
    cool=count==24
    if cool:
        edge,body,rim,glaze = '#186a73','#42ccc2','#a3f1d2','#159788'
        leaf,light,shade = '#1f9b9e','#a1ffdf','#126378'
    else:
        edge,body,rim,glaze = '#995129','#ffbb53','#ffeb9c','#db7837'
        leaf,light,shade = '#dc7044','#ffda8c','#9d373b'
    for inset,color in [(0,edge),(2.5,body)]:
        pts=[at(o,a,d-inset) for a,d in teeth(count,r)]
        p.poly(pts,color)
    for k in range(count):
        a=tau*k/count
        def point(x,y):
            return at(o,a,x,y)
        p.line([point(r-19,-26),point(r+12,-14),point(r+14,-12),
                point(r+14,12)],rim,2)
        p.line([point(r+10,14),point(r-17,25)],glaze,2.4)
        p.line([point(r-22,-25),point(r-33,-11),point(r-33,11),
                point(r-22,25)],glaze,2)
        p.disk(point(r-18,0),5.7,glaze)
        p.disk(point(r-18,0),3.7,rim)
    for d,col in [(39,edge),(42,INK),(46,BRASS),(50,'#5f4229'),(53,'#0b2b3a')]:
        p.disk(o,r-d,col)
    p.ring(o,r-58,'#8c8055',1.5)
    # Long arched leaves form the outside of the rosette.
    w = (r-61)/320
    for k in range(count):
        a=tau*(k+.5)/count
        petal(p,o,a,109*w,315*w,26*w,leaf,light,shade,21*w)
        p.line([at(o,a,265*w,-4),at(o,a,301*w,-3)],MILK,1)
        p.disk(at(o,a,282*w,-5),4*w,MILK)
    for k in range(count//2):
        a=tau*2*k/count
        petal(p,o,a,40*w,287*w,46*w,'#e0a24f',MILK,'#97572b',-9*w)
        petal(p,o,a,58*w,277*w,40*w,'#123644','#ffdc86','#0c2534',-8*w)
        p.disk(at(o,a,246*w,-3*w),5.2*w,BRASS)
        p.line([at(o,a,221*w,-5*w), at(o,a,232*w,-4*w)],BRASS,1.6)
    # Alternating pleats, a gold lip, and one ruby cabochon per wheel.
    for k in range(count//2):
        a=tau*2*k/count
        petal(p,o,a,47*w,237*w,39*w,leaf,light,shade,-6*w)
        petal(p,o,a,67*w,199*w,24*w,shade,light,leaf,-4*w)
        tip=at(o,a,204*w)
        if k:
            p.disk(tip,10*w,INK)
            p.disk(tip,7*w,MILK)
        else:
            for d,c in [(25,INK),(22,MILK),(19,'#931e39'),(16,'#fb2254')]:
                p.disk(tip,d,c)
            p.disk(at(tip,a,-5,-6),3,'#fff6ca')
            p.line([at(o,a,144*w),at(o,a,167*w)],MILK,3)
    p.disk(o,105*w,BRASS)
    p.disk(o,100*w,'#582a2a')
    for k in range(count//2):
        a=tau*(k*2+1)/count
        petal(p,o,a,21*w,97*w,19*w,'#e48a45','#ffe38f','#a33c35',13*w)
    for d,col in [(46,INK),(41,MILK),(36,'#c08136'),(32,'#724323'),(26,BRASS),
                  (20,'#ffe18c'),(14,INK),(9,body)]:
        p.disk(o,d*w,col)
    # A shallow enamel dome, deeper towards its outer edge.
    layer = np.asarray(p.finish()).astype(np.float32)
    y,x=np.indices(layer.shape[:2],dtype=np.float32)
    radius = np.hypot(x-o[0],y-o[1])/r
    sheen = np.exp(-((radius-.76)/.105)**2)
    layer[:,:,:3] *= (1.012+.081*sheen-.062*radius**2)[:,:,None]
    return Image.fromarray(np.clip(layer,0,255).astype('uint8')).convert('RGBa')


def pose(frame, brief):
    spin = 450*sin(pi*frame/(2*brief['turn_frame']))
    if brief['first_direction']=='counterclockwise':
        spin = -spin
    return -90+spin,90-4*spin/3


def draw(frame, brief):
    field = casework().copy()
    left,right = pose(frame,brief)
    for n,x,a in [(24,672,left),(18,1344,right)]:
        layer = wheel(n).rotate(-a,resample=Image.Resampling.BICUBIC).convert('RGBA')
        field.paste(layer,(x-layer.width//2,540-layer.height//2),layer)
    return field
