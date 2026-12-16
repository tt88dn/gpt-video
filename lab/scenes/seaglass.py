"""A seabird ferries a pocket of ocean across the evening tide."""
from math import cos, sin, radians, pi, tau

from lab.paint import Paint, arc, paper

INK, NAVY, CREAM, GOLD, CORAL = '#151938','#293155','#fff1ce','#ffc052','#ef4b49'


def axes(x,y,a):
    c,s=cos(a),sin(a)
    return lambda u,v:(x+u*c-v*s,y+v*c+u*s)


def star(p,x,y,r,colour):
    p.poly([(x+r*a*cos(i*pi/4),y+r*a*sin(i*pi/4))
            for i in range(8) for a in [.26 if i%2 else 1]],colour)


def sea(p,t,world):
    def shape(pts,col):
        p.poly([world(*pt) for pt in pts],col)
    for i in range(24):
        u=(i*371%2020)-1010
        v=-130-(i*137%470)
        star(p,*world(u,v),5+4*sin(t+i)**2,CREAM)
    for x,y,s in [(-665,-131,1),(627,-260,.7),(395,-183,.44)]:
        x+=34*cos(t+y)
        for dx,dy,r in [(0,-3,57),(64,1,41),(-58,6,34),(105,9,24),(-90,10,18)]:
            p.dot(*world(x+dx*s,y+dy*s),s*r,'#ffc6a8')
        shape([(x-150*s,y),(x+152*s,y),(x+142*s,y+17*s),(x-140*s,y+17*s)],'#ffc6a8')
    for r,col in [(141,'#ff9674'),(134,'#ffb77a'),(117,'#ffe2a0'),(107,'#ffefbc')]:
        p.dot(*world(-504,-95),r,col)
    for dx,dy,phase in [(-255,-221,0),(-190,-268,1),(506,-126,.6),(604,-91,2)]:
        u,v=dx+60*sin(t+phase),dy+14*cos(2*t+phase)
        wing=14+13*sin(6*t+phase*2)
        for sign in (-1,1):
            shape([(u,v),(u+sign*13,v-wing*.82),(u+sign*34,v-wing),
                   (u+sign*12,v-wing*.53),(u,v+6)],NAVY)
    for start,col in [(0,'#277996'),(45,'#206582'),(169,'#155674'),(326,'#13375c')]:
        shape([(-1300,start),(1300,start),(1300,850),(-1300,850)],col)
    shape([(-1300,-8),(1300,-8),(1300,4),(-1300,4)],'#ffc526')
    for i in range(46):
        y=i*6+12
        x=-504+67*sin(i*37+2*t)
        length=(193-y*.43)*(.38+.25*sin(i*23+2*t))
        shape([(x-length,y),(x+length,y),(x+length-5,y+3),(x-length+3,y+4)],
              '#ffdda2' if i%3 else '#ff9875')
    for i in range(98):
        x=i*731%2300-1150+39*sin(i+t)
        y=22+(137*i)%490
        w=17+13*cos(t*2+i)
        p.line([world(x-w,y),world(x+w,y)],'#5dacb6' if i%3 else '#a0e1d6',3)


def bird(p,o,t):
    # A scarf trails on the side opposite the bill.
    for i in (1,0):
        pts=[o(-10-u,-333+16*i+u*.16+12*sin(4*t-u*.039+i)*u/140) for u in range(0,143-33*i,3)]
        p.line(pts,INK,21)
        p.line(pts,CORAL if i==0 else '#c92c48',14)
        p.line(pts[-6:-4],CREAM,15)
    for x in (-15,12):
        p.line([o(x,-313),o(x,-295),o(x+10,-295)],INK,6)
    p.poly([o(-24,-313),o(-84,-350),o(-42,-348),o(-18,-327)],INK)
    p.poly([o(-34,-322),o(-71,-346),o(-46,-344),o(-19,-331)],CREAM)
    for s,c in ((4,INK),(0,CREAM)):
        p.oval(*o(-6,-331),46+s,27+s,c)
        p.dot(*o(22,-361),28+s,c)
    p.line([o(-2,-348),o(38,-338)],CORAL,11)
    p.poly([o(44,-366),o(88,-354),o(42,-349)],INK)
    p.poly([o(48,-361),o(75,-355),o(46,-353)],GOLD)
    if cos(2*t+.5)>.992:
        p.line([o(24,-366),o(33,-366)],INK,3)
    else:
        p.dot(*o(29,-365),5,INK)
        p.dot(*o(30,-367),1.4,CREAM)
    p.dot(*o(17,-355),5,'#ffb390')
    p.poly([o(-55,-333),o(-22,-343),o(2,-338),o(-4,-322),o(-22,-319)],'#658ab1')
    p.line([o(-40,-332),o(-24,-329),o(-15,-330)],NAVY,4)


def cargo(p,x,y,o,level,t):
    def shape(pts,c):
        p.poly([o(*pt) for pt in pts],c)
    for w,top,bottom,c in [(55,-299,-162,INK),(48,-293,-190,'#c26a44'),
                          (39,-292,-197,'#f39a53'),(69,-269,-238,INK),
                          (63,-263,-244,CREAM),(57,-244,-183,INK),(50,-242,-185,'#55cfc8')]:
        shape([(-w,top),(w,top),(w,bottom),(-w,bottom)],c)
    p.line([o(-35,-241),o(-35,-194)],CREAM,10)
    for r,c in [(26,INK),(22,GOLD),(18,'#d925b2')]:
        p.dot(*o(0,-252),r,c)
    for r,c in [(226,INK),(219,'#72e1cf'),(212,CREAM),(206,'#3564cb'),(197,INK),
                (192,'#9cedde'),(184,'#ddfcde')]:
        p.dot(x,y,r,c)
    for side in (-1,1):
        p.line([o(side*215*cos(a/100),215*sin(a/100)) for a in range(-87,-22)],'#ffffff',6)
        p.dot(*o(209*side,-47),6,'#ffffff')
    # An ideal circular window: a diameter gives exactly half the drawn disc.
    p.poly([level(184*cos(i*pi/224),184*sin(i*pi/224)) for i in range(225)],'#105a9b')
    for i in range(5):
        a=i*1.2
        star(p,*level(-125+53*i,-80-56*sin(i*pi/4)),6+3*cos(t*3+a),'#72bfbd')
    # A miniature whale swims below the clear band at the surface.
    fish=axes(*level(6*sin(t*2),99+6*cos(2*t)),.04*cos(t*3))
    flap=10*sin(t*4)
    p.poly([fish(-39,-10),fish(-92,-13+flap),fish(-114,-32+flap),fish(-112,-14+flap),
            fish(-96,flap),fish(-110,10+flap),fish(-94,14+flap),fish(-75,3),
            fish(-28,24)],INK)
    p.oval(*fish(13,0),69,39,INK)
    p.poly([fish(-42,20),fish(9,29),fish(67,15),fish(54,30),fish(17,36),fish(-19,32)],'#3277a0')
    p.dot(*fish(54,-6),5,'#9d7900')
    p.line([fish(61,8),fish(70,11),fish(78,8)],'#7984ad',3)
    p.line([fish(-24,2),fish(-45,19),fish(-20,13),fish(-11,7)],'#37628a',5)
    for i in range(4):
        p.dot(*level(100+13*i,101-12*i+6*sin(t*3+i)),5-i*.6,'#3c86b4')
    bird(p,o,t)


def folds(p,o):
    def panel(pts,c):
        p.poly([o(*v) for v in pts],c)
    panel([(-533,97),(0,266),(533,97),(308,412),(-308,412)],INK)
    for d,col in ((-1,'#f47751'),(1,'#ffbf73')):
        def side(pts,c):
            panel([(d*x,y) for x,y in pts],c)
        side([(0,275),(514,111),(302,404),(0,404)],col)
        side([(0,275),(514,111),(195,369),(0,404)],'#ffefcd')
        side([(0,275),(190,403),(503,119)],'#ffd599' if d==1 else '#f9b67b')
        side([(0,275),(0,404),(201,404)],'#f15748' if d==1 else '#b53448')
        side([(0,275),(299,404),(208,404)],'#f99459')
        p.line([o(d*499,126),o(d*216,403)],INK,4)
        for i in range(4):
            star(p,*o(d*(252+45*i),246-24*i),13-i*1.6,'#b1333d')
    for r,c in [(51,INK),(45,GOLD),(40,CORAL),(32,INK)]:
        p.dot(*o(0,291),r,c)
    star(p,*o(0,291),28,CREAM)
    p.dot(*o(0,291),7,GOLD)


def draw(frame,brief):
    t=tau*frame/300
    bank=radians(8*cos(2*t)+brief['bank_deg']*sin(t)**4)
    angle=bank-radians(16*cos(2*t))
    x,y=960+72*sin(t)**3,475+15*cos(t)
    p=Paint(paper((119,75,138),(255,165,109),322).copy())
    world=axes(960,508,bank)
    sea(p,t,world)
    o=axes(x,y,angle)
    p.poly([o(-424,164),o(0,65),o(424,164),o(0,410)],INK)
    for d in (-1,1):
        p.poly([o(0,74),o(d*412,167),o(0,400)],'#cd4548' if d==-1 else '#e65841')
    cargo(p,x,y,o,axes(x,y,bank),t)
    folds(p,o)
    for j,c in enumerate(('#8cdacd','#287e97','#174975','#10375d')):
        a=tau/(430+30*j)
        pts=[(k,883+j*49+21*sin(a*k+3*t+j)+13*cos(k*.009-t)) for k in range(0,1925,5)]
        p.poly([*pts,(1920,1080),(0,1080)],c)
        for i in range(0,360,29):
            p.line(pts[i:i+12],'#d7f4e2' if j==0 else '#5cb1bb',3)
    return p.finish()
