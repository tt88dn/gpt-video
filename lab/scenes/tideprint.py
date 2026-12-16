"""Tideprint: a two-line display face cut by hand, framed by a moving seascape."""
from functools import lru_cache
from math import cos, pi, sin
from PIL import Image, ImageDraw

from lab.paint import Paint, ease, paper

W, H = 1080, 1920
NAVY = '#111a3c'
FACE = ('#fff2d8', '#ffb63f')
# Own outlines in a 150-unit cap height. Each contour after the first is a counter.
CUTS = {
    'S': [[(15,0),(100,0),(100,32),(33,32),(33,55),(83,55),(100,72),
           (100,133),(83,150),(0,150),(0,118),(67,118),(67,94),(16,94),(0,78),(0,15)]],
    'T': [[(0,0),(100,0),(100,33),(67,33),(67,150),(33,150),(33,33),(0,33)]],
    'A': [[(0,150),(0,35),(25,0),(75,0),(100,35),(100,150),(68,150),
           (68,113),(32,113),(32,150)], [(39,33),(61,33),(68,45),(68,81),(32,81),(32,45)]],
    'Y': [[(0,0),(34,0),(50,52),(66,0),(100,0),(67,94),(67,150),(33,150),(33,94)]],
    'W': [[(0,0),(31,0),(34,98),(50,67),(50,33),(80,33),(80,67),(96,98),
           (99,0),(130,0),(123,150),(84,150),(65,114),(46,150),(7,150)]],
    'I': [[(0,0),(62,0),(62,29),(47,29),(47,121),(62,121),(62,150),
           (0,150),(0,121),(15,121),(15,29),(0,29)]],
    'L': [[(0,0),(34,0),(34,117),(102,117),(102,150),(0,150)]],
    'D': [[(0,0),(69,0),(106,30),(106,120),(69,150),(0,150)],
          [(34,32),(57,32),(72,46),(72,104),(57,118),(34,118)]],
}
ORIGINS = ((92, 312, 532, 752), (92, 372, 516, 740))


@lru_cache(maxsize=8)
def block(letter, hue):
    """Layer the ink and offset shadow once. No system or downloaded fonts."""
    paths = CUTS[letter]
    mask = Image.new('L', (660, 644))
    pen = ImageDraw.Draw(mask)
    for i, path in enumerate(paths):
        pen.polygon([(round(4*x+.48*(150-y)+24), 4*y+8) for x, y in path],
                    fill=255 if not i else 0)
    image = Image.new('RGBA', mask.size)
    for dx, dy, ink in [(-19,27,'#503e79'),(-9,14,'#e7533c'),(0,0,hue)]:
        image.paste(ink, (dx,dy,dx+mask.width,dy+mask.height), mask)
    return image.resize((330,322), Image.Resampling.LANCZOS)


def lettering(image, f, b):
    # A separate clipping window for each press; one line must not erase the other.
    for row, target in enumerate((b['upper_arrival'], b['lower_arrival'])):
        y = (615, 1005)[row]
        strip = Image.new('RGBA', (W, 370))
        for n, letter in enumerate(b['title'][row]):
            order = n if row == 0 else 3-n
            enter = target - b['stagger']*(3-order)
            leave = target + b['dwell'] + b['stagger']*order
            offset = 360 * (1-ease(f, enter-29, enter) - ease(f, leave, leave+29))
            if row:
                offset *= -1
            if abs(offset) < 350:
                stamp = block(letter, FACE[row])
                strip.alpha_composite(stamp, (ORIGINS[row][n]-12, round(31+offset)))
        image.paste(strip,(0,y-35),strip)


@lru_cache(maxsize=1)
def stock():
    # Build static skies and water from textured stock. The paper is not time noise.
    def band(a,b,seed):
        tile = paper(a,b,seed)
        return tile.crop((0,0,2*W,2160)).resize((W,1080), Image.Resampling.LANCZOS)
    return (band((80,37,91),(255,135,69),93), band((21,145,170),(10,26,64),94))


@lru_cache(maxsize=1)
def ridges():
    im = Image.new('RGBA',(2*W,2*500))
    p = Paint(im)
    # Interlocking, receding coastal ranges leave a low saddle beneath the sun.
    for points, color in [
        ([(0,172),(140,249),(209,187),(281,236),(343,208),(417,266),(518,313),
          (629,259),(730,277),(790,223),(866,281),(981,161),(1080,198)], '#bf4156'),
        ([(0,113),(93,168),(189,268),(267,280),(348,335),(470,362),(571,329),
          (662,343),(732,313),(790,308),(926,225),(1080,148)], '#71356a'),
        ([(0,178),(135,292),(240,338),(325,401),(440,429),(505,423),(564,442),
          (676,391),(740,362),(821,353),(927,295),(1080,202)], '#343062'),
        ([(0,274),(109,321),(202,403),(308,426),(453,464),(559,475),
          (645,466),(785,427),(841,412),(967,330),(1080,292)], NAVY)]:
        p.poly([*points, (1080,510), (0,510)], color)
    for side in (0,1):
        for i in range(36):
            x = 5+i*9
            h = (58+37*cos(i*11.2)+31*sin(i*4.5))*(1-x/445)
            y = 316+x*.49 + 11*sin(i*1.5)
            if side:
                x = W-x
                y += 12
            p.box(x-1,y-h,3,h+37,0,NAVY)
            for j in range(4):
                dy = j*.185*h
                dx = h*(.10+.035*j)
                p.poly([(x,y-h+dy),(x+dx,y-h*.57+dy),(x-dx,y-h*.57+dy)],NAVY)
    return im.resize((W,500),Image.Resampling.LANCZOS)


def sky(image, f, horizon):
    # Isolate the sky from the title. Long sunset rays must not leak under the hills.
    skyplate = stock()[0].crop((0,1080-horizon,W,1080))
    draw = ImageDraw.Draw(skyplate)
    x, y = round(454 + 165*ease(f,0,365)), round(horizon-331 + 174*ease(f,34,365))
    # The rising title reveals the sun; it sets into the far peaks during the exit.
    for j in range(48):
        a = pi*j/24
        inner, outer = 192, 245+25*cos(3*a + f/43)
        draw.line([(x+r*cos(a),y+r*sin(a)) for r in (inner,outer)], '#ff9861', 2)
    for size, ink, width in [(186,'#ff9460',3),(170,'#ffc451',0),(146,'#ffdc7f',0)]:
        box = (x-size,y-size,x+size,y+size)
        if width:
            draw.ellipse(box, outline=ink, width=width)
        else:
            draw.ellipse(box, fill=ink)
    for i in range(10):
        cy = int(horizon-880+i*78+13*sin(i*6))
        cx = round((i*457+f*.69)%1540)-230
        draw.rounded_rectangle((cx-85,cy,cx+115,cy+5), 3, '#ff9966')
        draw.rounded_rectangle((cx-109,cy+9,cx+13,cy+11), 1, '#ffc170')
    shore = ridges()
    skyplate.paste(shore,(0,horizon-500),shore)
    for i, lift in enumerate((0,-50,-19)):
        bx, by = 128+f*2.34+i*75, horizon-302+lift+14*cos(f/28+i)
        beat = 12+9*sin(.145*f+.4*i)
        for s in (-1,1):
            draw.line([(bx,by),(bx+s*10,by-7),(bx+s*24,by-beat),
                       (bx+s*33,by-beat+2)], NAVY, 6, joint='curve')
    image.paste(skyplate,(0,0))


def sea(image, f, horizon):
    image.paste(stock()[1], (0,horizon))
    d = ImageDraw.Draw(image)
    d.line([(0,horizon),(W,horizon)], '#fa7b46', 5)
    # The bright reflection narrows to the point directly below the setting sun.
    axis = 454 + 165*ease(f,0,365)
    for j in range(49):
        y = horizon+12+5*j
        x = axis+29*sin(j*3.9+f/34)+14*sin(j*.71+f/16)
        length = int((125+54*cos(1.8*j+f/29))*(1-j/51))
        d.rounded_rectangle((x-length,y,x+length,y+3),2, '#ffd080' if j%3 else '#ff9272')
    for j, ink in enumerate(('#126f93','#125184','#233968','#172852',NAVY)):
        cy = horizon+70+j*(H-horizon-110)/4
        amplitude = 10+6*j+(1401-horizon)*j/130
        edge = []
        for x in range(-8,W+9,5):
            theta = x/(55+12*j) + f/(27-3*j) + 1.93*j
            edge.append((x, cy + amplitude*(sin(theta)+.55*cos(2*theta+1.5))))
        d.polygon([*edge,(W,H),(0,H)], ink)
        d.line(edge, ('#79c7ca','#54aebb','#307da9','#215989','#2f4272')[j],4)
        for i in range(6):
            x = round((i*161+50*j-f*(.53+j*.15))%1300)-106
            y = cy+40+15*cos(i*3+j-f/25)
            d.line([(x,y),(x+20+15*sin(i+j),y)], '#79c7ca' if j < 2 else '#345a8b',3)
    # In the open poster the skiff drifts on the first wave below the lockup.
    x, y = 164+f*2.05, horizon+92+7*sin(f/19)
    d.line([(x,y-99),(x,y+5)],NAVY, 4)
    d.polygon([(x+6,y-93),(x+6,y-12),(x+64,y-12)], '#ffdbac')
    d.polygon([(x-5,y-66),(x-5,y-12),(x-55,y-12)], '#ff7448')
    d.polygon([(x-73,y-4),(x+80,y-4),(x+53,y+14),(x-54,y+14)], NAVY)
    d.line([(x-75,y-4),(x+81,y-4)], '#fbae68', 4)


def draw(frame, brief):
    gap = ease(frame,0,48)-ease(frame,227,335)
    image = Image.new('RGB', (W,H), NAVY)
    lettering(image,frame,brief)
    sky(image,frame,round(967 - 428*gap))
    sea(image,frame,round(965 + 436*gap))
    return image
