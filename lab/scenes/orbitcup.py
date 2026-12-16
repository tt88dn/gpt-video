"""A fictional space league, drawn as a moving dot plot with a fixed point scale."""
from functools import lru_cache
from math import cos, sin, tau, floor
from random import Random

from PIL import Image

from lab.paint import Paint, SS, ease, arc

PAPER, INK, DIM = '#f4f5ef', '#0b1528', '#94b6cd'
PALETTE = {'sun': '#ff6145', 'moon': '#4561ff', 'ring': '#66eaac'}
TEAMS = tuple(PALETTE)

# Original single-line lettering. Each path is a string of xy pairs.
FONT = {
    'A':['0602204246','0343'], 'B':['06003041423303','3344453606'],
    'C':['4130100105163645'], 'D':['06002041452606'], 'E':['40000646','0333'],
    'F':['400006','0333'], 'G':['4140301001051636454323'], 'H':['0006','4046','0343'],
    'I':['0040','2026','0646'], 'K':['0006','400446'], 'L':['000646'],
    'M':['0600234046'], 'N':['06004640'], 'O':['103041453616050110'],
    'P':['06003041423303'], 'R':['06003041423303','2346'], 'S':['413010010213334445361605'],
    'T':['0040','2026'], 'U':['000516364540'], 'V':['002640'],
    'W':['0005234540'], 'Y':['002340','2326'], ' ':[],
}


def lettering(p, text, x, y, u, colour=PAPER, pen=1):
    for letter in text:
        for stroke in FONT[letter]:
            points = [(x + int(a)*u, y + int(b)*u) for a,b in zip(stroke[::2],stroke[1::2])]
            p.line(points, colour, u*pen)
            for anchor in (points[0], points[-1]):
                p.dot(*anchor, u*pen/2, colour)
        x += u * 6.5


def counter(p, value, x, y, size=1, colour=PAPER, length=2):
    # Centre coordinates; four beveled tips protect the gaps between segments.
    glyphs = ('abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc',
              'abcdefg','abcdfg')
    glyph = str(value).zfill(length)
    for i, n in enumerate(glyph):
        cx = x + 50*size*(i-(len(glyph)-1)/2)
        for seg, (ox, oy, vertical) in zip('abcdefg', (
                (0,-27,0), (16,-13.5,1), (16,13.5,1), (0,27,0),
                (-16,13.5,1), (-16,-13.5,1), (0,0,0))):
            if seg not in glyphs[int(n)]:
                continue
            half = 12 if vertical else 14
            pts = [(-half,0),(4-half,-4),(half-4,-4),(half,0),(half-4,4),(4-half,4)]
            if vertical:
                pts = [(b,a) for a,b in pts]
            p.poly([(cx+(a+ox)*size, y+(b+oy)*size) for a,b in pts], colour)


def emblem(p, x, y, team, r):
    p.dot(x, y, r, PALETTE[team])
    p.dot(x, y, r*.78, INK)
    k = r/54
    if team == 'sun':
        p.dot(x, y, 14*k, PAPER)
        for i in range(8):
            a = tau*i/8
            p.line([(x+d*k*cos(a), y+d*k*sin(a)) for d in (20,31)], PAPER, 4.5*k)
    elif team == 'moon':
        p.dot(x, y, 27*k, PAPER)
        p.dot(x+13*k, y-9*k, 24*k, INK)
    else:
        p.dot(x,y,19*k,PAPER)
        for colour,w in ((INK,9),(PAPER,4)):
            p.line(arc(x,y,33*k,8*k,-.41,72)[0:37], colour, w*k)
        p.line(arc(x,y,33*k,8*k,-.41,72)[36:48],PAPER,4*k)
        p.line(arc(x,y,33*k,8*k,-.41,72)[61:],PAPER,4*k)


def glint(p, x, y, r, c):
    p.poly([(x,y-r),(x+r*.22,y-r*.22),(x+r,y),(x+r*.22,y+r*.22),
            (x,y+r),(x-r*.22,y+r*.22),(x-r,y),(x-r*.22,y-r*.22)], c)


@lru_cache(maxsize=1)
def field():
    p = Paint(Image.new('RGB', (1920*SS,1080*SS), INK))
    rnd = Random(31)
    for _ in range(380):
        x,y = rnd.randrange(1920),rnd.randrange(1080)
        p.dot(x,y,rnd.uniform(.4,1.5),rnd.choice(['#24425f','#34557a','#516884']))
    # A small orbital crest precedes the title. Keep data ink out of the masthead.
    for r in [60,79,96]:
        p.line(arc(163,125,r,r*.47,-.57,100), '#456688', 2)
    p.dot(163,125,48,'#ffbd4e')
    p.dot(147,109,20,'#ffd286')
    p.line(arc(163,125,95,43,-.57,100)[:51],PAPER,4)
    glint(p,238,64,13,PAPER)
    glint(p,90,89,7,'#ffbc4b')
    lettering(p, 'ORBIT CUP', 295, 81, 13, PAPER, 1.06)
    p.line([(1120,59),(1120,177)],'#344965',2)
    lettering(p,'SYNTHETIC DATA',1195,73,5.2,'#ffc055',.89)
    p.line([(74,211),(1845,211)],'#344965',2)
    p.box(74,238,1772,642,32,'#122036')
    lettering(p,'PTS',110,262,3.5,DIM,.88)
    for i in range(21):
        x = 216+i*70
        if i%4==0:
            counter(p,5*i,x,274,.45,DIM,1)
            p.line([(x,314),(x,838)],'#374b62',1.6)
        else:
            p.line([(x,305),(x,313)],'#485869',2)
    for row in range(3):
        y=390+194*row
        p.line([(216,y),(1616,y)],'#384d64',1.5)
        for i in range(21):
            p.dot(216+70*i, y, 2.8, '#6d8197')
    for j,team in enumerate(TEAMS):
        x = 124+397*j
        emblem(p,x,972,team,38)
        lettering(p, team.upper(), x+72,953,6.3, PAPER, .94)
    p.line([(1242,926),(1242,1018)],'#344965',2)
    return p.im


def draw(frame, brief):
    p = Paint(field().copy())
    u, v = (ease(frame, *brief[key]) for key in ('update','reorder'))
    name = ('OPENING' if frame < brief['update'][0] else
            'UPDATING' if frame < brief['reorder'][0] else
            'SORTING' if frame < brief['reorder'][1] else 'RESULT')
    lettering(p,name,1195,135,4.5,PAPER,.87)
    # One full turn tracks elapsed time even during the opening and closing reads.
    a = tau*frame/brief['frames']-tau/4
    p.line(arc(1766,119,52,52,0,96), '#496281', 2)
    p.line([(1766+52*cos(q),119+52*sin(q)) for q in
            [-tau/4 + (a+tau/4)*i/90 for i in range(91)]], '#ffc055', 4)
    p.dot(1766+52*cos(a),119+52*sin(a),7,'#ffc055')
    glint(p,1766,119,23,PAPER)
    for i,team in enumerate(TEAMS):
        begin,end = brief['points'][team]
        score = begin + u*(end-begin)
        x = 216+14*score
        y = 390+194*(i+(1,-1,0)[i]*v)
        area = PALETTE[team]
        # Only the emblem centre encodes the score. Its readout travels with it.
        p.box(x-5,y-43,182,96,18, '#071223')
        p.box(x-6,y-48,182,96,18, area)
        p.box(x-6,y-44,178,88,15, INK)
        p.dot(x,y,59,INK)
        emblem(p,x,y,team,54)
        counter(p,floor(score+.5),x+115,y)
    # A short label makes the dot centre the ruler, not the right edge of the plate.
    p.dot(1335,972,14,PAPER)
    p.dot(1335,972,8,INK)
    lettering(p, 'SCORE AT DOT',1382,956,5.3,DIM,.9)
    return p.finish()
