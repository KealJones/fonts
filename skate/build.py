"""Skate, an all-caps alphabet built like a skate park, as a variable font.
EDGE 0 = quarter pipes (curves), EDGE 100 = launch ramps (straight cuts).
Run it in this folder: python3 build.py  ->  Skate.ttf and index.html (the try-it page).

Units: 162 to the height of a capital, y up, baseline 0. In G, a letter is its width and its outlines. A point is (x, y), and C() is a
curve together with the straight cut that replaces it.

The rules:
- A straight left stem has a slanted slab on top, 23 past the stem, and a little ramp at its foot. Later stems are cut square.
- Every top bar climbs at the slab's angle. After a stem it starts a step lower.
- Ends that reach the top of the line are cut on that slant. Ends that stop partway are flat, like the top of a half pipe.
- O and Q have no slab, or they read as D. The Q's tail is the slab, mirrored.
- Spacing goes by the stems, not by the bars.
"""
import base64
from fontTools.cu2qu import curves_to_quadratic
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation
K=700/162; SB=8.5
LSB={'O':25,'Q':25,'Z':-2}   # no flag, so their stem needs its own room to land on the same beat as the others

def C(p0,h1,h2,p3,s0,s3): return ('c',(p0,h1,h2,p3),(s0,s3))   # a curve, and the straight cut that replaces it
def rev(c): return ('c',c[1][::-1],c[2][::-1])
def mir(c,w): f=lambda p:(w-p[0],p[1]); return ('c',tuple(map(f,c[1])),tuple(map(f,c[2])))
def move(c,d): f=lambda p:(p[0]+d,p[1]); return ('c',tuple(map(f,c[1])),tuple(map(f,c[2])))
# Coping: wherever a quarter pipe ends in the open (C E G J S Z), its top is dead flat, never pointed.
def ramp(x): return C((x-11,0),(x-5,5),(x-.4,13),(x,23),(x-11,0),(x,23))          # foot of the post whose left side is x
def bowl(R): return C((R,64),(R,30),(R-17,0),(R-41,0),(R,46),(R-29,0))            # bottom right, outside
def bowli(R): return C((R-42.5,13.4),(R-30,16),(R-24,34),(R-24,60),(R-41.8,13.4),(R-24,41.6))
def lip(R): return C((R,40),(R-1.5,15),(R-12,0),(R-33,0),(R,30),(R-19,0))         # the curl on C, E and Z
def lipi(R): return C((R-33,13.4),(R-27,14),(R-24.4,24),(R-23.5,40),(R-31.8,13.4),(R-23.5,28))
FLAG=[(23,140.4),(0,133.1),(0,146.5),(47,161.4)]
FOOT=[(47,0),ramp(23)]
arm=C((126,138),(125,112),(115,88),(97.3,78.4),(126,92),(97.3,78.4))
armi=C((85,86.8),(96,91),(101.5,110),(102,134),(85,87.6),(102,94))
leg=C((97.3,78.4),(114,68),(126,50),(126,18),(97.3,78.4),(126,64))
legi=C((102,14),(102,45),(94,71),(83,73),(102,59.5),(82,72.5))
P=lambda k:FLAG+[(47,137),(126,161.5)]+k
eye=[(47,122.5),(47,73),armi,(102,141)]
w=117.6
xo=C((w,122),(w,99),(107,85),(87,77.4),(w,91.5),(87,77.4)); xi=C((70.3,84.2),(85.6,90.5),(93.6,104),(93.6,124),(70.3,84.2),(93.6,96.5))
lo=C((87,77.4),(107,70),(w,52),(w,27),(87,77.4),(w,62.8)); li=C((93.6,27),(93.6,49),(85.6,64.3),(70.3,70.6),(93.6,58.2),(70.3,70.6))
m=lambda c:rev(mir(c,140.6))
XT=[(23,142),(0,135),(0,148.4),(47,162.8),m(xi),xi,(93.6,156.4),(w,164.2)]
O=[[(0,140.4),C((62,160),(86,147),(100,122),(100,92),(62,160),(100,130)),bowl(100),rev(mir(bowl(100),100))],
   [(24,133.8),C((58.5,144.7),(67,143),(76,122),(76,100),(55.3,143.7),(76,127.4)),rev(bowli(100)),mir(bowli(100),100)]]
O[0][2]=C((100,66),(100,27),(81,0),(54,0),(100,46),(71,0)); O[0][3]=C((46,0),(19,0),(0,27),(0,66),(29,0),(0,46))
O[1][2]=C((76,60),(76,33),(69,16),(57.5,13.4),(76,41.6),(58.2,13.4)); O[1][3]=C((42.5,13.4),(31,16),(24,33),(24,60),(41.8,13.4),(24,41.6))
zx=lambda x,y:x-.461*(161.4-y)
cx=80
for _ in range(30): cx=zx(94.5,146.8-.316*(121-cx))
f=zx(94.5,23)
bar=lambda x,s:(x,75+6.7*s+.37*(x-67.9))                      # the Z's crossbar, at the angle of the middle bars in A and E
def zb(e,s): y=(75+6.7*s+.37*(e-.461*161.4-67.9))/(1-.37*.461); return zx(e,y),y   # where it meets the diagonal
# The Q's tail is the flag mirrored left to right: same angle, same thickness, about half as far past the side.
# It runs on inside until its corner stands on the floor of the bowl.
SLOPE=(FLAG[3][1]-FLAG[2][1])/47
tail=lambda x,y0: (x,y0-(x-52)*SLOPE)
TAIL=[(52,13.4),(52,26.8),tail(111,26.8),tail(111,13.4)]
G={
'A':(121,[FLAG+[(47,137),(121,160.4),(121,0),(97,0),(97,75.5),(47,56.5)]+FOOT,[(97,139.6),(97,88.6),(47,69.8),(47,123.4)]]),
'B':(121.5,[FLAG+[(47,137.5),(121.5,161.5),bowl(121.5),ramp(23)],[(47,123.4),(47,70.5),(97.5,89),(97.5,140)],[(47,57),(47,13.4),bowli(121.5),(97.5,76)]]),
'C':(124,[FLAG+[(47,138),C((104,157),(115,153),(122,141),(123.5,124),(106,157.6),(124,141)),(123.5,124),(100,124),C((100,124),(99.7,131),(98,138),(95,140.5),(100,133),(93,139.8)),(47,125),(47,13.4),move(lipi(124),0),(100.5,41),(124,41),lip(124),ramp(23)]]),
'D':(121,[FLAG+[(47,137.5),(121,161.2),bowl(121),ramp(23)],[(47,123.6),(47,13.4),bowli(121),(97,140)]]),
'E':(121.5,[FLAG+[(47,137.5),(121.5,161.4),(121.5,148.5),(47,123.4),(47,70),(98.5,89),(98.5,77),(47,57),(47,13.4),lipi(121.5),(98,40),(121.5,40),lip(121.5),ramp(23)]]),
'F':(121.5,[FLAG+[(47,137.5),(121.5,161.4),(121.5,148.5),(47,123.4),(47,70),(98.5,89),(98.5,77),(47,57)]+FOOT]),
'G':(122,[FLAG+[(47,137.5),(122,161.4),(122,148.5),(47,123.4),(47,13.4),bowli(122),(98,60),(75,52),(75,64.5),(98,72.5),(122,72.5),bowl(122),ramp(23)]]),
'H':(122,[FLAG+[(47,70),(98,89),(98,154.6),(122,162.4),(122,0),(98,0),(98,75.5),(47,56.5)]+FOOT]),
'I':(47,[FLAG+FOOT]),
'J':(109,[[(74,141),(51,134),(51,147.2),(98,161.6),mir(rev(move(ramp(23),0)),121),(47,0),C((41,0),(20,0),(2,30),(0,71),(29,0),(0,46)),(0,71),(24,71),C((24,60),(24,34),(30,16),(42.5,13.4),(24,41.6),(41.8,13.4)),(74,13.4)]]),
'K':(126,[FLAG+[(47,73),armi,(102,154.8),(126,162),arm,leg,(126,0),(102,0),legi,(47,59)]+FOOT]),
'L':(98,[FLAG+[(47,13.8),(98,13.8),(98,0),ramp(23)]]),
'M':(192,[FLAG+[(47,137.5),(120,161.2),(120,137.5),(192,161.2),(192,0),(168,0),(168,140),(120,124),(120,0),(96,0),(96,140),(47,124)]+FOOT]),
'N':(119.5,[FLAG+[(47,137.5),(119.5,160.9),(119.5,0),(95.5,0),(95.5,139.8),(47,124)]+FOOT]),
'O':(100,O),
'P':(126,[P([arm,(47,59)]+FOOT),eye]),
'Q':(111,O+[TAIL]),
'R':(126,[P([arm,leg,(126,0),(102,0),legi,(47,59)]+FOOT),eye]),
'S':(122,[FLAG+[(47,137.5),(122,161.4),(122,148),(47,122.6),(47,70),(98,88),(122,88),bowl(122),C((13,0),(18,2.5),(22,6),(24,13.4),(13,0),(24,13.4)),bowli(122),(98,75),(47,56),(23,56)]]),
'T':(68,[[(0,126.4),(0,139.8),(68,161.4),(68,148.0),(47,141.3),(47,0),ramp(23),(23,133.7)]]),   # the standard 23 slab carried straight through the stem. The right arm is 21, because 23 looks longer than the left. A notch on the right makes it an r (long arm) or an I (short arm)
'U':(122.5,[FLAG+[(47,13.4),bowli(122.5),(98.5,153.8),(122.5,162),bowl(122.5),ramp(23)]]),
'V':(122,[FLAG+[(47,46),(98,153.6),(122,162),(48,0),ramp(23)]]),
'W':(166.4,[FLAG+[(47,13.4),(82.5,27),(82.5,155),(106.5,162.8),(106.5,13.4),(142.4,27),(142.4,155),(166.4,162.8),(166.4,0),(142.4,0),(142.4,13.4),(106.5,0),(82.5,0),(82.5,13.4)]+FOOT]),
'X':(w,[XT+[xo,lo,(w,0),(93.6,0),li,m(li),(47,0),ramp(23),C((23,27),(23,52),(33.6,70),(53.6,77.4),(23,64.5),(53.6,77.4)),m(xo)]]),
'Y':(w,[XT+[C((w,122),(w,99),(107,85),(82.3,73),(w,91.5),(82.3,75)),(82.3,0),ramp(58.3),C((58.3,73),(33.6,85),(23,99),(23,122),(58.3,75),(23,91.5))]]),
'Z':(121,[[(26,131.4),(121,161.4),zb(121,1),bar(94,1),bar(94,-1),zb(121,-1),(zx(121,13.4),13.4),lipi(120),(96.5,40),(120,40),lip(120),C((f-16,0),(f-9,4.5),(f-4.5,11),(f,23),(f-16,0),(f,23)),zb(94.5,-1),bar(42,-1),bar(42,1),zb(94.5,1),(cx,146.8-.316*(121-cx)),(26,116.8)]]),
}
def masters(con):
    """[(round points, sharp points)] per segment; a line has 1 point, a curve 4."""
    out=[]
    for q in con:
        if q[0]!='c': out.append(((q,),(q,))); continue
        a,b=q[2]; t=lambda k:(a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k)
        out.append((q[1],(a,t(1/3),t(2/3),b)))
    area=lambda i:sum(p[0]*r[1]-r[0]*p[1] for s in [[p for q in out for p in q[i]]] for p,r in zip(s,s[1:]+s[:1]))
    return out,area(0),area(1)
def glyphs(cons,sb):
    pens=[TTGlyphPen(None) for _ in range(2)]
    for n,con in enumerate(cons):
        segs,a0,a1=masters(con); assert a0*a1>0,'a contour turns inside out'
        hole=n and con is not TAIL
        if (a0>0)!=bool(hole): segs=[(r[::-1],s[::-1]) for r,s in segs[::-1]]
        quads=[]
        for r,s in segs:
            z=[[((x+sb)*K,y*K) for x,y in q] for q in (r,s)]
            quads.append(curves_to_quadratic(z,[1,1]) if len(r)==4 else z)
        for i,pen in enumerate(pens):
            pen.moveTo(quads[0][i][0])
            for j,q in enumerate(quads):
                if j: pen.lineTo(q[i][0])
                if len(q[i])>1: pen.qCurveTo(*q[i][1:])
            pen.closePath()
    return [p.glyph() for p in pens]
ROWS=range(2,162,4)
def sides(c):
    """How far the ink sits in from each edge of the letter's box, row by row. None where a row is empty."""
    wd,cons=G[c]; sb=LSB.get(c,SB); hit={y:[] for y in ROWS}
    for con in cons:
        p=[]
        for q,_ in masters(con)[0]:
            p+=q if len(q)==1 else [tuple(sum(m*v[i] for m,v in zip(((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3),q)) for i in (0,1)) for t in [k/12 for k in range(13)]]
        for (x0,y0),(x1,y1) in zip(p,p[1:]+p[:1]):
            for y in ROWS:
                if (y0<=y)!=(y1<=y): hit[y].append(x0+(x1-x0)*(y-y0)/(y1-y0))
    return [min(h)+sb if h else None for h in hit.values()],[wd+SB-max(h) if h else None for h in hit.values()]
def ink(c):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    return unary_union([Polygon([p for r,_ in masters(con)[0] for p in r]).buffer(0) for con in G[c][1]])
def kerning():
    """Stems set the beat: every pair aims for the white between the stems of N E. The top bars and flags don't count, they only have to stay out of each other's way."""
    from shapely.affinity import translate
    S={c:sides(c) for c in G}; I={c:ink(c) for c in G}; DEEP=60
    low=[i for i,y in enumerate(ROWS) if 16<y<112]
    d=lambda v:DEEP if v is None else v
    white=lambda a,b,k:sum(min(DEEP,d(S[a][1][i])+d(S[b][0][i])+k) for i in low)/len(low)
    goal=white('N','E',0); out={}
    for a in G:
        for b in G:
            # F, T and L are so open that the next letter may come close to their thin bar
            near=9 if a in 'FTL' else 18; adv=G[a][0]+SB+LSB.get(b,SB); k=0
            while k>-45 and white(a,b,k)>goal and I[a].distance(translate(I[b],adv+k-1))>=near: k-=1
            k=round(k*(.85 if a=='L' else .6))
            if k<=-3: out[a,b]=k
    return out
def build(out='Skate.ttf'):
    order=['.notdef','space']+sorted(G); fb=FontBuilder(1000,isTTF=True); fb.setupGlyphOrder(order)
    fb.setupCharacterMap({32:'space',**{ord(k):c for c in G for k in (c,c.lower())}})
    gl={'.notdef':TTGlyphPen(None).glyph(),'space':TTGlyphPen(None).glyph()}; var={}; adv={'.notdef':500,'space':round(70*K)}
    for c,(wd,cons) in G.items():
        sb=LSB.get(c,SB); a,b=glyphs(cons,sb); assert len(a.coordinates)==len(b.coordinates),c
        if c=='Q': a.flags[0]|=0x40                                     # its tail overlaps the bowl
        d=[(q[0]-p[0],q[1]-p[1]) for p,q in zip(a.coordinates,b.coordinates)]+[(0,0)]*4
        gl[c]=a; adv[c]=round((wd+sb+SB)*K); var[c]=[TupleVariation({'EDGE':(0,1,1)},d)]
    fb.setupGlyf(gl); fb.setupHorizontalMetrics({g:(adv[g],getattr(gl[g],'xMin',0) or 0) for g in order})
    fb.setupHorizontalHeader(ascent=800,descent=-200)
    fb.setupNameTable({'familyName':'Skate','styleName':'Regular','uniqueFontIdentifier':'Skate-1','fullName':'Skate','psName':'Skate-Regular','version':'Version 0.100','copyright':'Copyright 2026 Keal Jones (https://github.com/KealJones/fonts)','licenseDescription':'This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org','licenseInfoURL':'https://openfontlicense.org'})
    fb.setupFvar([('EDGE',0,0,100,'Edge')],[{'location':{'EDGE':v},'stylename':n} for v,n in ((0,'Smooth'),(100,'Sharp'))])
    fb.setupGvar(var); fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200,sCapHeight=700,fsSelection=0x40); fb.setupPost(); fb.addOpenTypeFeatures('feature kern {\n'+''.join(f'pos {a} {b} {round(k*K)};\n' for (a,b),k in kerning().items())+'} kern;'); fb.save(out)
PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Skate</title>
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="icon.png">
<style>@font-face{font-family:S;src:url(data:font/ttf;base64,%s)}
*{box-sizing:border-box}body{margin:0;background:#fff;color:#111;font:17px/1.4 Helvetica,Arial,sans-serif;padding:20px}
.f{font-family:S;font-variation-settings:"EDGE" var(--e,0);overflow-wrap:anywhere}
#bar{position:sticky;top:0;background:#fff;padding:12px 0;display:grid;grid-template-columns:auto 1fr auto auto;gap:6px 14px;align-items:center}input{min-width:0;width:100%%;height:32px;accent-color:#d9482b}
#t{font-size:clamp(54px,13vw,170px);line-height:1.08;outline-offset:8px;margin:10px 0 40px}#a{font-size:clamp(40px,8vw,110px);line-height:1.15}</style>
<div id="bar"><label for="e">Smooth</label><input id="e" type="range" min="0" max="100" value="0" aria-label="Edge, from smooth to sharp"><span>Sharp</span><button id="p">Play</button></div>
<div id="t" class="f" contenteditable spellcheck="false" role="textbox" aria-label="Type here">STONER SKATE PARK</div><div id="a" class="f">ABCDEFGHIJKLM NOPQRSTUVWXYZ</div>
<script>const e=document.getElementById('e'),p=document.getElementById('p'),set=v=>{e.value=v;document.body.style.setProperty('--e',v)};let on=0
e.oninput=()=>{on=0;p.textContent='Play';set(e.value)};p.onclick=()=>{on=!on;p.textContent=on?'Stop':'Play';const s=performance.now();const f=t=>{if(!on)return;set(50-50*Math.cos((t-s)/700));requestAnimationFrame(f)};requestAnimationFrame(f)}</script></html>'''
if __name__=='__main__':
    build(); open('index.html','w').write(PAGE%base64.b64encode(open('Skate.ttf','rb').read()).decode())
