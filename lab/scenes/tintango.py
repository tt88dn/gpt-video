"""A two-gel variety show. All artwork is drawn here, without external assets."""
from functools import lru_cache
from math import cos, sin, tau

from PIL import Image, ImageDraw

INK, BRASS, MILK = '#25172e', '#e8a150', '#ffedbd'
GELS = {'coral': (248,73,63), 'lagoon': (31,180,207)}
TRIM = {'coral': '#ffd57d', 'lagoon': '#83faec'}
BOARD = ((50,54,81),(243,229,188))


def star(d,x,y,r,colour):
    d.polygon([(x+cos(i*tau/8)*(r if i%2==0 else r*.25),
                y+sin(i*tau/8)*(r if i%2==0 else r*.25)) for i in range(8)],colour)


def roundel(d,x,y,r,colour):
    d.ellipse((x-r,y-r,x+r,y+r),colour)


@lru_cache(maxsize=1)
def stage():
    art = Image.new('RGB',(1920,1080),INK)
    d = ImageDraw.Draw(art)
    # Velvet fan folds flank the backlit conveyor.
    for side in (1,-1):
        def at(x):
            return x if side==1 else 1919-x
        for i in range(9):
            x = i*38-40
            for k,shade in enumerate(('#421d41','#72234a','#982d4f','#5b1e46')):
                x0,x1 = x+k*10,x+(k+1)*10
                d.polygon([(at(x0),0),(at(x1),0),(at(x1*.64-24),541),
                           (at(x1),1079),(at(x0),1079),(at(x0*.64-24),541)],shade)
        for j in range(3):
            d.line([(at(35+j*43),0),(at(92+j*16),540),(at(35+j*43),1080)],BRASS,3)
        for i in range(13):
            d.line((at(149+i*9),161,at(149+i*9),919),BRASS if i%3==0 else '#78324f',2)
        for y,colour in [(390,GELS['coral' if side==1 else 'lagoon']),(690,BOARD[int(side==-1)])]:
            x = at(178)
            for r,c in [(114,INK),(110,BRASS),(105,INK),(93,'#78324f'),(88,INK),
                        (67,BRASS),(61,INK),(55,colour)]:
                roundel(d,x,y,r,c)
            for i in range(24):
                a = tau*i/24
                roundel(d,x+78*cos(a),y+78*sin(a),4 if i%3==0 else 2,MILK)
            for sign in (1,-1):
                star(d,x,y+sign*112,19,MILK)
        for h in (126,540,954):
            star(d,at(178),h,36,BRASS)
            star(d,at(178),h,18,MILK)
    for i in range(12):
        x = 300+i*120
        for r,c in [(129,BRASS),(125,'#651c40'),(110,'#a72d47'),(84,'#d04942')]:
            roundel(d,x,-26,r,c)
        for r,c in [(129,BRASS),(125,'#651c40'),(110,'#842548'),(84,'#a72d47')]:
            roundel(d,x,1105,r,c)
    for n,col in [(40,INK),(32,BRASS),(27,'#643047'),(17,INK),(11,BRASS),(7,INK)]:
        d.rounded_rectangle((320-n,180-n,1599+n,899+n),n,col)
    return art


def draw(frame,b):
    t = tau*frame/300
    im = stage().copy()
    d = ImageDraw.Draw(im)
    for row in range(1,9):
        y = max(180,row*100)
        for col in range(-1,17):
            left = 2*frame%200+col*100
            if left+99<320 or left>=1600:
                continue
            d.rectangle((max(320,left),y,min(1599,left+99),row*100+99),BOARD[(row+col)%2])
    # One actuator from the fly tower and one from below the floor.
    sway = 28*sin(2*t)
    xs = {'coral': round(960+sway-222*cos(t)), 'lagoon': round(960+sway+222*cos(t))}
    levels = {'coral':272,'lagoon':438}
    for name,x in xs.items():
        top = name=='coral'
        a,z = (150,272) if top else (806,929)
        for w,c in ((25,INK),(17,BRASS),(7,MILK)):
            d.line((x,a,x,z),c,w)
        y = 242 if top else 836
        for w,h,c in ((50,19,INK),(43,14,BRASS),(35,9,INK),(23,5,TRIM[name])):
            d.rounded_rectangle((x-w,y-h,x+w,y+h),h,c)
    # Sequential, code-value blends. Raised rims are a separate opaque pass.
    for name in sorted(xs,key=lambda n:n==b['front']):
        x,y = xs[name],levels[name]
        box = x-312,y,x+312,y+368
        im.paste(Image.blend(im.crop(box),Image.new('RGB',(624,368),GELS[name]),.6),box)
    for name,x in xs.items():
        y = levels[name]
        for pad,c in ((6,INK),(3,TRIM[name])):
            d.rectangle((x-312-pad,y-pad,x+311+pad,y+367+pad),outline=c,width=2*pad)
        for dx in (-312,312):
            for dy in (0,368):
                for r,c in ((11,INK),(7,TRIM[name]),(3,INK)):
                    roundel(d,x+dx,y+dy,r,c)
    for i in range(31):
        x = 330+42*i
        for y,s in ((125,1),(955,-1)):
            glow = .5+.5*cos(4*t-s*i*tau/10)
            roundel(d,x,y,10,'#693047')
            roundel(d,x,y,4+4*glow,MILK if glow>.56 else BRASS)
    for x in (720,960,1200):
        for y in (43,1037):
            star(d,x,y,29+6*cos(3*t+x),MILK)
    return im
