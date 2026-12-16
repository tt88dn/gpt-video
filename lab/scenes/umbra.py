"""The Moon Hare. Original paper theatre, drawn in parallel picture planes."""
from functools import lru_cache
from math import cos, sin, tau, radians

from PIL import Image, ImageChops

from lab.paint import Paint, SS, arc, paper

INK = '#22203b'
GOLD = '#f8be66'
ROSE, JADE = (238, 85, 111), (6, 155, 111)
STAR = '#fff0b7'


def star(p, x, y, r, fill):
    p.poly([(x+r*cos(i*tau/8)*(.3 if i%2 else 1),
             y+1.3*r*sin(i*tau/8)*(.3 if i%2 else 1)) for i in range(8)], fill)


def curve(start, *segments):
    """Cubic contours; put the knots at the tips of the ears and toes."""
    points = [start]
    for a,b,end in segments:
        x,y = points[-1]
        for i in range(1,21):
            t = i/20
            u = 1-t
            points.append((u**3*x+3*u*u*t*a[0]+3*u*t*t*b[0]+t**3*end[0],
                           u**3*y+3*u*u*t*a[1]+3*u*t*t*b[1]+t**3*end[1]))
    return points


@lru_cache(maxsize=1)
def stage():
    p = Paint(paper((255,216,163),(255,244,210),301))
    # High lacquer canopy, paper lantern rails and stitched valance.
    p.box(0,0,1920,234,0,INK)
    for j,col in enumerate(('#7f3a57',GOLD,'#e89464')):
        p.line([(x,232+24*sin(tau*x/480)**2-8*j) for x in range(1921)],col,5 if not j else 2)
    for x in range(120,1900,240):
        p.line([(x,251),(x,285)],'#bd674f',2)
        star(p,x,294,10,'#bd674f')
        p.dot(x,279,4,'#bd674f')
    for x in range(0,1920,40):
        p.dot(x,194+5*cos(x/32),2,'#cc855a')
    for x in range(300,1650,60):
        if 530 < x < 1390:
            continue
        star(p,x,40+96*(1+sin(x*.19))*.5,3+3*(1+cos(x*.3)), '#a06c63')
    for x in (341,1579):
        p.dot(x,100,56,'#59405a')
        p.dot(x,100,43,GOLD)
        p.dot(x+14,88,40,'#59405a')
        star(p,x+17,87,18,STAR)
        for j in range(18):
            a=j*tau/18
            p.dot(x+66*cos(a),100+66*sin(a),3,GOLD)

    # Turned side curtains, gilt tiebacks and hand-cut leaves.
    for side in (1,-1):
        def at(x):
            return x if side==1 else 1920-x
        for j,col in enumerate(('#502542','#af3652','#e76156','#822846','#b3374e',
                                '#df5653','#852646','#a93653','#662344')):
            edge=[(at(205-24*j+27*cos(y/174)+16*cos(y/330)),y)
                  for y in range(0,1081,4)]
            p.poly([(at(0),0)]+edge+[(at(0),1080)],col)
            if j==0:
                p.line(edge,GOLD,7)
        p.line([(at(0),473),(at(161),505)],'#b06a43',28)
        p.line([(at(0),462),(at(161),494)],GOLD,6)
        p.line([(at(0),482),(at(161),514)],GOLD,6)
        p.line([(at(156),508),(at(198),588),(at(198),640)],GOLD,4)
        p.poly([(at(198),635),(at(174),714),(at(222),714)],'#f9a451')
        for k in range(-2,3):
            p.line([(at(198),644),(at(198+8*k),710)],GOLD,3)
        p.dot(at(198),640,13,GOLD)
        p.dot(at(155),504,31,'#b46b42')
        p.dot(at(155),504,25,GOLD)
        star(p,at(155),504,19,INK)
        for k in range(7):
            p.poly(arc(at(49+17*k),970-30*sin(k/2),22,104+14*cos(2*k),
                       (k-3)*.31*side),('#285360','#3d7981','#23344c')[k%3])
        for k in range(4):
            p.dot(at(56+42*k),944-18*sin(k),12,GOLD)
    p.box(0,968,1920,113,0,INK)
    for y in (974,1059):
        p.line([(0,y),(1920,y)],GOLD,3)
    for x in range(0,1921,80):
        star(p,x,1017,13,GOLD)
        p.poly([(x+14,1017),(x+40,1006),(x+66,1017),(x+40,1028)],'#a84a59')
        p.dot(x+40,1017,4,STAR)
    return p.finish()


def lantern(im, x, y, colour):
    # A concentric jewel, not the decorative outer metal, locates the source.
    a,b = round(x)-86,0
    tile=im.crop((a,b,a+172,b+196)).resize((172*SS,196*SS))
    p=Paint(tile,(x-a,y-b))
    p.line([(0,-130),(0,-61)],GOLD,3)
    for r,c in [(71,'#58394c'),(62,GOLD),(58,INK),(48,'#98504b'),(42,STAR),(39,colour)]:
        p.dot(0,0,r,c)
    for j in range(16):
        p.dot(53*cos(j*tau/16),53*sin(j*tau/16),2.5,GOLD)
    star(p,0,0,17,STAR)
    im.paste(tile.resize((172,196),Image.Resampling.LANCZOS),(a,b))


def hare(p, ink, trim=False):
    p.dot(-92,-7,18,ink)
    p.poly(curve((-83,-7),
        ((-60,-57),(-6,-16),(26,-32)), ((28,-68),(75,-70),(91,-46)),
        ((103,-34),(125,-31),(105,-19)), ((95,-10),(72,-12),(62,-8)),
        ((52,8),(30,26),(1,24)), ((-26,20),(-26,33),(-51,35)),
        ((-75,38),(-99,19),(-83,-7))),ink)
    # Swept ears, a tucked hind foot and two reaching forepaws.
    for start,c1,c2 in [
        ((63,-46),((20,-57),(-6,-107),(-44,-81)),((-28,-52),(8,-44),(63,-46))),
        ((48,-44),((11,-37),(-37,-76),(-69,-49)),((-45,-27),(8,-21),(48,-30))),
        ((-64,14),((-77,32),(-118,13),(-124,34)),((-120,51),(-61,42),(-35,31))),
        ((-43,17),((-38,42),(-81,34),(-79,50)),((-66,60),(-22,56),(-9,23))),
        ((35,3),((59,13),(78,1),(102,4)),((145,23),(66,33),(25,21))),
        ((30,6),((43,33),(83,26),(89,40)),((93,62),(33,43),(9,19)))]:
        p.poly(curve(start,c1,c2),ink)
    if trim:
        p.dot(79,-36,7,GOLD)
        p.dot(81,-37,3,INK)
        p.line(curve((38,-40),((40,-19),(53,-11),(65,-10))),GOLD,3)
        p.poly(arc(-53,6,19,19,0),'#e69356')
        p.dot(-46,1,17,INK)
        star(p,-44,0,9,STAR)
        for x,y in ((-17,-4),(-4,9),(9,-10),(21,2)):
            star(p,x,y,4,GOLD)
        p.line(curve((-35,-79),((-10,-78),(4,-62),(23,-57))),GOLD,2)
        p.line(curve((-57,-48),((-29,-54),(-8,-38),(15,-37))),GOLD,2)


def puppet(cx,cy,angle,scale=1,trim=False):
    # Rasterise each impression at its own scale. No reuse of a decoded matte.
    a,b=round(cx)-240,round(cy)-175
    class Turn(Paint):
        def xy(self, x, y):
            return super().xy(x*cos(angle)-y*sin(angle),y*cos(angle)+x*sin(angle))
        def dot(self, x, y, r, fill):
            self.poly(arc(x,y,r,r,0),fill)
    p=Turn(Image.new('RGBA' if trim else 'L',(960*SS,700*SS)),(2*(cx-a),2*(cy-b)),2*scale)
    hare(p,INK if trim else 255,trim)
    return (a,b),p.im.resize((480,350),Image.Resampling.LANCZOS)


def draw(frame,b):
    t=tau*frame/300
    x=960-b['travel']*cos(t/2)
    y=493+14*cos(3*t)
    tilt=radians(-3.5*sin(3*t))
    d=b['nearest']+(340-b['nearest'])*cos(t/2)**2
    im=stage().copy()
    colours=(ROSE,JADE) if b['left']=='rose' else (JADE,ROSE)
    shades=[]
    for sign,colour in zip((-1,1),colours):
        u,v=960+sign*d,112+sign*9*sin(t)
        lantern(im,u,v,colour)
        origin,mask=puppet(x+.75*(x-u),y+.75*(y-v),tilt,1.75)
        layer=Image.new('L',(1920,1080))
        layer.paste(mask,origin)
        shades.append(layer)
        # Blocking the rose bulb leaves only jade light, and vice versa.
        im.paste(JADE if colour==ROSE else ROSE,(0,0,1920,1080),layer)
    im.paste('#393052',(0,0,1920,1080),ImageChops.multiply(*shades))
    origin,ink=puppet(x,y,tilt,trim=True)
    im.paste(ink,origin,ink)
    return im
