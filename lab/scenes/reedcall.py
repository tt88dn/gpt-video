"""Reedcall: a jewel pond skater, two reed bells and a pair of expanding silver rings."""
from functools import lru_cache
from math import asin, atan2, cos, hypot, pi, sin, tau
from random import Random

from lab.paint import Paint, arc, paper, ease

NIGHT='#111936'
GILT='#f9b762'
RIM='#34777e'
PINS=('#95f52c','#c442ff','#3872ff')
BELLS=((684,540),(1236,540))


def beads(p,x,y,layers):
    for radius,ink in layers:
        p.dot(x,y,radius,ink)


def frond(p,x,y,dx,dy,lean,bright):
    def at(t):
        return x+dx*t+lean*4*t*(1-t),y+dy*t
    p.line([at(i/50) for i in range(51)],'#367975',5)
    for j in range(1,17):
        t=j/17
        q,r=at(t)
        tangent=atan2(dy,dx+4*lean*(1-2*t))
        for d in (-1,1):
            a=tangent+d*(.45+.55*sin(t*pi))
            n=69*(1-.8*t)
            p.poly(arc(q+n*cos(a),r+n*sin(a),n,n*.22,a,28),bright if (j+d)%3 else '#225461')
            p.line([(q,r),(q+n*1.9*cos(a),r+n*1.9*sin(a))],'#468979',1.4)


def iris(p,x,y,z):
    for j in range(3):
        for i in range(6):
            a=i*pi/3+j*.49
            u=z*(1-.22*j)
            q,r=x+u*.52*cos(a),y+u*.52*sin(a)
            p.poly(arc(q,r,.53*u,.24*u,a),['#97375c','#d35068','#f98872'][j])
            p.poly(arc(q,r,.47*u,.17*u,a),['#c4496b','#ed726e','#f7a477'][j])
            p.line([(x,y),(x+.91*u*cos(a),y+.91*u*sin(a))],'#ffbd77',2)
    beads(p,x,y,[(z*.30,'#822447'),(z*.22,GILT),(z*.1,'#df6745')])
    for i in range(9):
        a=tau*i/9
        p.dot(x+z*.26*cos(a),y+z*.26*sin(a),z*.042,GILT)


@lru_cache(maxsize=1)
def pool():
    p=Paint(paper((16,22,59),(22,79,92),1967).copy())
    rnd=Random(701)
    for i in range(164):
        x,y=rnd.randint(0,1920),rnd.randint(0,1080)
        size=rnd.uniform(35,243)
        for k in range(3):
            p.line([(x+size*j/30,y+11*sin(pi*j/15)+k*5) for j in range(31)],
                   '#204965' if y<650 else '#206073',1)
    for _ in range(330):
        x,y=rnd.uniform(0,1920),rnd.uniform(0,1080)
        p.dot(x,y,rnd.uniform(.6,3.5),rnd.choice(['#337d86','#2a6d78','#b78462']))
    for sign in (1,-1):
        def X(x):
            return x if sign==1 else 1920-x
        for i in range(5):
            frond(p,X(405-103*i),1110,sign*(110-39*i),-485-54*i,sign*(60-29*i),
                  ['#277c72','#186165','#297c76'][i%3])
        for i in range(3):
            frond(p,X(155+151*i),-40,sign*44,405-58*i,sign*(95-29*i),'#225967')
        for offset in (0,38,84):
            p.line([(X(529+offset+105*sin(pi*t/150)),1100-t*4) for t in range(140)],
                   '#44917b',6)
        for j,(x,y,r) in enumerate([(0,60,230),(238,28,152),(115,296,127),
                                    (330,215,105),(25,954,218),(261,1000,132),
                                    (481,1110,145),(138,716,101),(460,44,69)]):
            x=X(x)
            a=sign*(j*.75+.27)
            p.dot(x,y+12,r+1,'#0b253a')
            for rad,ink in [(r,'#50a688'),(r-3,'#217169'),(r*.84,'#206868')]:
                p.poly([(x,y)]+[(x+rad*cos(a+i*.04),y+rad*sin(a+i*.04))
                                for i in range(145)],ink)
            for i in range(16):
                u=a+i*.38
                p.line([(x,y),(x+.95*r*cos(u),y+.95*r*sin(u))],'#41947c',2)
            p.dot(x,y,r*.045,'#73ad83')
            for k in range(5):
                p.dot(x+.68*r*cos(a+1.2*k),y+.68*r*sin(a+1.2*k),4,'#5dad89')
        for x,y,z in [(165,142,111),(367,235,48),(126,895,87),(236,962,46)]:
            iris(p,X(x),y,z)
        # Two graceful reed stems carry fixed, differently coloured receivers.
        for a in [0,1]:
            for w,col in [(23,NIGHT),(18,'#d88c4f'),(13,'#286359'),(3,'#e6a557')]:
                p.line([(X(684-436*t+55*sin(2*pi*t)),540+(-1)**a*(85*t+175*t*t))
                        for t in (i/110 for i in range(111))],col,w)
            for j in range(5):
                t=.17+j*.135
                x,y=X(684-436*t+55*sin(2*pi*t)),540+(-1)**a*(85*t+175*t*t)
                ang=pi+sign*(-1)**a*(1.1 if j%2 else -.25)
                v=70-8*j
                u,w=x+sign*v*cos(ang),y+sign*v*sin(ang)
                p.poly(arc(u,w,v,.31*v,ang),GILT)
                p.poly(arc(u,w,v-3,.27*v,ang),'#248682')
                p.line([(x,y),(u,w)],'#74b179',3)
        for i in range(3):
            x=X(90+32*i)
            y=413+45*i
            beads(p,x,y,[(14,'#3f8a7a'),(10,NIGHT),(5,'#ef935a')])
    return p.im


def position(f):
    t=(f-14)*pi/120
    return 960+102*sin(t-asin(35/102)),540-36*cos(t)


def centre(tap,t,current,chase):
    x,y=position(tap)
    return position(tap+t) if chase else (round(x)+t*current,round(y))


@lru_cache(maxsize=16)
def onsets(tap,current,chase):
    def arrival(tip):
        for age in range(89):
            x,y=centre(tap,age,current,chase)
            if hypot(tip[0]-x,tip[1]-y)<=30+age*5:
                return tap+age
        raise ValueError('unreachable bell')
    return tuple(map(arrival,BELLS))


def bell(p,x,y,side,t):
    lit=0<=t<24
    open_amount=ease(t,-1,5)*(1-ease(t,18,30))
    outer=84+22*open_amount
    for i in range(10):
        a=tau*i/10
        q,r=x+cos(a)*outer*.57,y+sin(a)*outer*.57
        p.poly(arc(q,r,.47*outer,.18*outer,a),NIGHT)
        p.poly(arc(q,r,.44*outer,.16*outer,a),GILT if lit else '#ad7153')
        p.poly(arc(q,r,.39*outer,.13*outer,a),('#fa7751' if side==0 else '#faa43a')
               if lit else ('#943458' if side==0 else '#ac5935'))
        p.dot(x+cos(a)*outer*.88,y+sin(a)*outer*.88,4,'#ffd582' if lit else '#de875a')
        if 0<=t<32:
            a+=pi/10
            r=85+1.9*t
            p.dot(x+cos(a)*r,y+sin(a)*r,(32-t)/6,GILT)
    beads(p,x,y,[(58,NIGHT),(55,'#f9b85a' if lit else '#ab6853'),
                 (52,'#ff9952' if lit else '#29233f'),(30,NIGHT),(26,'#ee9853'),
                 (23,NIGHT),(20,'#ff2055' if side==0 else '#ffda1e')])


def skater(p,f,x,y):
    t=(f-14)*pi/120
    theta=atan2(36*sin(t),102*cos(t-asin(35/102)))
    c,s=cos(theta),sin(theta)
    def xy(u,v):
        return x+u*c-v*s,y+u*s+v*c
    for side in (-1,1):
        for j,(u,v,a,b) in enumerate([(28,40,70,38),(-2,57,-41,86),(-39,36,-78,46)]):
            bob=6*sin(f*.16+j)
            knee=xy(u+bob,side*(v+bob*.32))
            foot=xy(a+.7*bob,side*(b-3*sin(f*.32+j)))
            pts=[xy(11-13*j,side*8),knee,foot]
            for width,col in [(11,NIGHT),(6,'#f4a750'),(2,'#ffd286')]:
                p.line(pts,col,width)
            beads(p,*knee,[(8,NIGHT),(5,GILT)])
            beads(p,*foot,[(9,NIGHT),(6,'#ffa861'),(3,'#ffdc9c')])
        p.line([xy(40,side*10),xy(62,side*23),xy(76,side*18)],GILT,3)
        p.dot(*xy(76,side*18),3,'#ffa473')
    for u,w,h,col in [(-9,61,29,NIGHT),(-9,58,26,GILT),(-9,55,23,'#267c85'),
                      (-20,40,17,'#16546e')]:
        p.poly(arc(*xy(u,0),w,h,theta),col)
    for i in range(3):
        p.line([xy(-31-i*10,-10),xy(-39-i*10,0),xy(-31-i*10,10)],GILT,3)
    beads(p,*xy(37,0),[(22,NIGHT),(19,'#f99049'),(15,'#cb4649')])
    for side in (-1,1):
        beads(p,*xy(44,side*10),[(9,NIGHT),(6,'#ffca74'),(3,NIGHT)])
    phase=1 if 14<=f<18 else 2 if 134<=f<138 else 0
    beads(p,x,y,[(29,NIGHT),(25,GILT),(21,'#135467'),(17,PINS[phase])])


def stroke(p,x,y,r,w,colour):
    p.d.ellipse([p.xy(x-r-w/2,y-r-w/2),p.xy(x+r+w/2,y+r+w/2)],
                outline=colour,width=round(w*2))


def draw(frame,b,*,chase=False,delay=(0,0),nudge=(0,0),grow=0):
    p=Paint(pool().copy())
    current=b['east_px_per_frame']
    tap=14 if frame<134 else 134
    t=frame-tap
    x,y=centre(tap,t,current,chase)
    x,y=x+nudge[0],y+nudge[1]
    r=30+5*t+grow
    if 0<=t<=105:
        for offset,w,col in [(10,2,'#508f9a'),(-11,4,'#3ba4aa'),(-27,2,'#56aba8')]:
            if r+offset>8:
                stroke(p,x,y,r+offset,w,col)
        for j in range(36):
            a=j*tau/36
            p.dot(x+r*cos(a),y+r*sin(a),3.5,'#85c6c9')
    # The white signal retires into a blue wake. The wake is not a second front.
    if 88<t<=108:
        u=(t-88)/20
        colour=tuple(round(a*(1-u)+z*u) for a,z in zip((170,233,222),(26,83,101)))
        stroke(p,x,y,r,max(1,8-7*u),colour)
    for j in range(1,13):
        a,bx=position(frame-3*j)
        p.dot(a,bx,6-.38*j,'#3c9690' if j%2 else '#c69859')
    for k,(bx,by) in enumerate(BELLS):
        a=onsets(tap,current,chase)[k]
        bell(p,bx,by,k,frame-a-delay[k])
    skater(p,frame,*position(frame))
    if 0<=t<=88:
        stroke(p,x,y,r,8,'#f5fffa')
    return p.finish()
