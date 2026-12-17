"""Robinpress: a clockwork post office. The two circular faces show the flat artwork."""
from functools import lru_cache
from math import cos, sin, tau, pi

from PIL import Image, ImageDraw, ImageFont

INK='#122f42'
DEEP='#0b2336'
PAPER='#fff0c5'
GILT='#fbb85c'
RED='#ec5833'
TEAL='#187578'
MINT='#93cfaa'
BRICK='#bc432d'


def dot(d,x,y,r,col):
    d.ellipse((x-r,y-r,x+r-1,y+r-1),col)


def spark(d,x,y,r,col):
    d.polygon([(x+round(cos(i*pi/4)*(r if i%2==0 else r*.25)),
                y+round(sin(i*pi/4)*(r if i%2==0 else r*.25))) for i in range(8)],col)


def legend(d,x,y,text,sz,col):
    d.text((x,y),text,font=ImageFont.load_default(sz),anchor='mm',fill=col)


@lru_cache(maxsize=2)
def stamp(reverse):
    # Work at three times print size. The three jewels are part of the illustration.
    art=Image.new('RGB',(984,984),PAPER)
    pen=ImageDraw.Draw(art)
    def p(x,y):
        return 492+3*x,492+3*y
    def oval(x,y,w,h,col):
        pen.ellipse((*p(x-w,y-h),*p(x+w,y+h)),col)
    def path(coords,col):
        pen.polygon([p(x,y) for x,y in coords],col)
    def stroke(coords,col,width=3):
        pen.line([p(x,y) for x,y in coords],col,3*width,joint='curve')
    # Perch with two twigs, then the feet, long tail and flaring crown.
    stroke([(-118,113),(-16,118),(76,111),(121,95)],INK,4)
    for i in range(3):
        q=-117+16*i
        path([(q,114),(q-16,109),(q-22,96),(q-4,101)],TEAL)
        path([(q+3,114),(q-15,124),(q-17,135),(q-2,128)],MINT)
    for dx in (-10,24):
        stroke([(dx,86),(dx+4,115),(dx+14,115)],INK,5)
    path([(-32,28),(-120,0),(-148,-103),(-76,-76),(-29,-29)],INK)
    path([(-50,16),(-109,-15),(-134,-92),(-102,-76)],TEAL)
    path([(-77,-58),(-123,-103),(-106,-101),(-55,-63)],GILT)
    path([(-95,-35),(-129,-56),(-132,-50),(-105,-39)],MINT)
    oval(-70,-52,33,33,INK)
    oval(-70,-52,25,25,GILT)
    path([(59,-71),(44,-112),(70,-100),(78,-133),(98,-104),(119,-122),(105,-66)],RED)
    for x,y in ((44,-112),(78,-133),(119,-122)):
        oval(x,y,5,5,GILT)
    # Silhouette, breast, face and beak.
    oval(5,18,95,87,INK)
    oval(15,21,79,79,RED)
    oval(9,42,76,56,'#fb8840')
    oval(60,-28,61,62,INK)
    oval(61,-27,55,56,RED)
    oval(75,-22,43,41,GILT)
    path([(116,-39),(150,-26),(116,-16)],INK)
    path([(118,-35),(140,-27),(118,-24)],'#fd9c36')
    oval(88,-32,24,24,INK)
    oval(88,-32,20,20,PAPER)
    oval(65,0,12,6,BRICK)
    stroke([(68,40),(74,45),(81,39)],PAPER)
    stroke([(41,53),(47,58),(54,52)],PAPER)
    stroke([(49,26),(55,31),(62,25)],PAPER)
    # Curved flight feathers, hand cut scallops and a golden shoulder.
    path([(-123,7),(-23,-27),(17,19),(-43,71),(-83,58)],INK)
    oval(-37,13,70,52,INK)
    oval(-34,7,60,43,TEAL)
    for i in range(3):
        pen.arc((*p(-97+12*i,-28+5*i),*p(-21+12*i,30+8*i)),26,163,
                [MINT,PAPER,GILT][i],8)
    oval(-3,-6,20,15,GILT)
    oval(0,-10,12,8,PAPER)
    oval(-18,84,25,25,INK)
    oval(-18,84,20,20,PAPER)
    for x,y,col in ((88,-32,'#5832ef'),(-18,84,'#04dd80'),(-70,-52,'#f92e88')):
        oval(x,y,15,15,col)
    for x,y,r,col in ((-25,-100,16,GILT),(13,-82,8,TEAL),(-52,-122,6,BRICK),
                      (107,51,11,RED),(-119,63,13,GILT),(79,132,5,TEAL)):
        spark(pen,*p(x,y),r*3,col)
    oval(84,-36,4,4,'#c8b8ff')
    art=art.resize((328,328),Image.Resampling.LANCZOS)
    return art.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if reverse else art


@lru_cache(maxsize=1)
def casework():
    im=Image.new('RGB',(1920,1080),DEEP)
    d=ImageDraw.Draw(im)
    # Screen-printed starburst inside a scalloped brass case.
    for margin,colour in ((20,GILT),(28,BRICK),(33,PAPER),(36,INK)):
        d.rounded_rectangle((margin,margin,1919-margin,1079-margin),75,colour)
    for y in range(78,1034,57):
        for i in range(81,1850,75):
            x=i+29*(y%2)
            r=5 if (x+y)%3 else 10
            spark(d,x,y,r,'#265064')
    for x in (78,1842):
        for y in (78,1002):
            for r,c in ((20,DEEP),(16,GILT),(11,BRICK)):
                dot(d,x,y,r,c)
            d.line((x-6,y+6,x+6,y-6),DEEP,3)
    for y in (177,181,895,903):
        d.line((122,y,1798,y),GILT,2)
    for x in (336,960,1584):
        for s in (-1,1):
            for i in range(5):
                cx=x+s*(156+i*20)
                d.line((cx,241,cx+s*13,229),BRICK,5)
        legend(d,x,233,('01    TYPE','02    ROLLER','03    PAPER')[(x-336)//624],30,PAPER)
    for k in range(20):
        for s in (-1,1):
            x=960+s*(370+23*k)
            d.line((x,97,x-13*s,120),[GILT,RED,TEAL,PAPER][k%4],9)
    legend(d,960,106,'R O B I N   P R E S S',66,GILT)
    for x in (634,1286):
        spark(d,x,109,32,PAPER)
    for y in (484,600,818):
        for k,col in ((-7,DEEP),(-4,TEAL),(-1,MINT),(2,INK),(6,DEEP)):
            d.line((94,y+k,1826,y+k),col,4)
    # A perforated progress strip is advanced by the drive sprockets.
    d.rounded_rectangle((128,940,1792,1000),23,DEEP,outline=TEAL,width=4)
    for x in range(180,1775,26):
        d.rectangle((x-3,960,x+3,980),TEAL)
    return im


def shift(f,start,end):
    t=max(0,start-f,f-end)
    return round(96*max(0,1-t/48)**2)


def tile(im,f,x,j,back,filled):
    d=ImageDraw.Draw(im)
    y=540
    # The moving base rides on two brass drive wheels.
    d.rounded_rectangle((x-180,731,x+180,819),25,BRICK,outline=DEEP,width=8)
    for h,c in ((776,GILT),(784,RED),(791,DEEP)):
        d.line((x-149,h,x+149,h),c,5)
    for s in (-1,1):
        u=x+133*s
        for r,c in ((35,DEEP),(30,GILT),(23,BRICK),(10,PAPER)):
            dot(d,u,818,r,c)
        a=(x-336-624*j)/30
        d.line((u+21*cos(a),818+21*sin(a),u-21*cos(a),818-21*sin(a)),DEEP,5)
    if j<2:
        for r,col in ((248,DEEP),(240,BRICK),(234,GILT),(227,INK),(214,TEAL),(208,DEEP),
                      (202,'#e39947'),(196,PAPER)):
            dot(d,x,y,r,col)
        for i in range(60):
            a=tau*(i/60+(1 if not j else -1)*f/240)
            col=PAPER if i%5==0 else MINT
            d.line((x+217*cos(a),y+217*sin(a),x+225*cos(a),y+225*sin(a)),col,3)
            if not i%15:
                dot(d,x+220*cos(a),y+220*sin(a),7,RED)
    else:
        for r,col in ((244,DEEP),(236,GILT),(228,RED),(220,PAPER),(205,TEAL),(199,PAPER)):
            d.rounded_rectangle((x-r,y-r,x+r-1,y+r-1),23,col)
        for i in range(-7,8):
            for s in (-1,1):
                dot(d,x+27*i,y+s*220,8,RED)
                dot(d,x+s*220,y+27*i,8,RED)
    # Flat cutaway windows remain upright as the outer mechanism advances.
    if filled:
        mask=Image.new('L',(328,328),0)
        dot(ImageDraw.Draw(mask),164,164,183,255)
        im.paste(stamp(back if j==2 else j==1),(x-164,y-164),mask)
    for sx in (-1,1):
        for sy in (-1,1):
            for r,c in ((19,INK),(16,GILT),(13,DEEP),(10,'#19dff9')):
                dot(d,x+sx*170,y+sy*142,r,c)
    # A foil tab on the left edge of the header is seen on the right through the back.
    for s in (-1,1):
        u=x+54*s
        dot(d,u,360,16,INK)
        dot(d,u,360,12,'#ed24da' if (s>0)==back else GILT)
    for side in ((1,),(-1,1),(-1,))[j]:
        a=x+250*side
        d.rectangle((a-13,500,a+12,579),DEEP)
        d.rectangle((a-11,504,a+10,575),GILT)
        d.rectangle((a-14,516,a+13,563),'#a0fb1d' if side==1 else '#ff5cac')


def draw(f,b):
    im=casework().copy()
    d=ImageDraw.Draw(im)
    a,b2=b['transfers']
    for j,x in enumerate((336+shift(f,a[0],a[2]),960,1584-shift(f,b2[0],b2[2]))):
        tile(im,f,x,j,b['faces'][j]=='back',f>=(0,a[1],b2[1])[j])
    for i,cue in enumerate((a,b2)):
        x=(696,1224)[i]
        for side in (-1,1):
            for j in range(3):
                u=(f-cue[0]-j*2)/22
                if 0<u<1:
                    spark(d,x+44*(j-1)*u,540+side*(62+u*84),18*sin(pi*u),GILT)
        for k in range(3):
            x0=(630,1254)[i]+k*18
            d.line((x0-6,228,x0+2,236,x0-6,244),GILT if f>=cue[1] else TEAL,5)
    # Read head sweeps from source to proof. Stars mark actual impression beats.
    for i in (70,166):
        spark(d,180+round(1560*i/239),970,23,GILT)
    cx=180+round(1560*f/239)
    dot(d,cx,970,25,RED)
    spark(d,cx,970,18,PAPER)
    return im
