"""Fangcun / 方寸之间. Motion graphics stage. Times are in seconds."""
from pathlib import Path
from math import *
import re,os,json,ctypes as ct,functools,random
import numpy as np,skia as sk,qrcode
from cues import landings,chapters
from check import read,cycles
from narrate import base
os.chdir(base)
OUT,DATA=read()
CYCLES=cycles(DATA['FFRR'][4])
W,H,FPS=1920,1080,24
rgb=np.empty((H,W,4),np.uint8)
surf=sk.Surface.MakeRasterDirect(sk.ImageInfo.MakeN32Premul(W,H),rgb)
c=surf.getCanvas()
engine=ct.CDLL('build/optic.so')
engine.cube.restype=None
engine.cube.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]
subs=json.loads(Path('build/sub.json').read_text())
qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=4)
qr.add_data('https://cangjie-lang.cn/download/1.0.6');qr.make()
qrmat=qr.get_matrix()
FACES={}
for name,file in [('m','mono.ttf'),('g','grotesk.ttf'),('b','NotoSansCJK-Bold.ttc'),('r','NotoSansCJK-Regular.ttc'),('s','NotoSerifCJK-Bold.ttc')]:
    file=Path('assets/font')/file
    if not file.exists(): file=Path('/usr/share/fonts/opentype/noto')/file.name
    FACES[name]=sk.Typeface.MakeFromFile(str(file),2 if file.suffix=='.ttc' else 0)
    assert FACES[name]
cache=functools.lru_cache
@cache(400)
def font(name,size):
    f=sk.Font(FACES[name],size);f.setSubpixel(True);f.setHinting(sk.FontHinting.kNone);f.setEdging(sk.Font.Edging.kAntiAlias)
    return f
def clamp(t):return max(0,min(1,t))
def sm(t):
    t=clamp(t);return t*t*(3-2*t)
def e(t,d=0,w=.78):return sm((t-d)/w)
def ease(t,d=0,w=.8):return 1-(1-clamp((t-d)/w))**4
def fade(t,d,f,w=.48):return e(t,d,w)*(1-e(t,f-w,w))
def mix(a,b,z):return a+(b-a)*z
def col(C,a=1):return int(clamp(a)*255+.5)*16777216+C
def brush(C,a=1,sw=0):
    p=sk.Paint(Color=col(C,a),AntiAlias=True)
    if sw:p.setStyle(sk.Paint.kStroke_Style);p.setStrokeWidth(sw);p.setStrokeCap(sk.Paint.kRound_Cap)
    return p
def box(x,y,w,h,r,C,a=1,sw=0):
    if a>0:c.drawRoundRect(sk.Rect.MakeXYWH(x,y,w,h),r,r,brush(C,a,sw))
def line(x,y,a,b,C,op=1,sw=1.5):
    if op>0:c.drawLine(x,y,a,b,brush(C,op,sw))
def disc(x,y,r,C,op=1,sw=0):
    if op>0 and r>0:c.drawCircle(x,y,r,brush(C,op,sw))
def arc(x,y,r,begin,len_,C,a=1,sw=2):
    if a>0 and len_!=0:c.drawArc(sk.Rect.MakeXYWH(x-r,y-r,2*r,2*r),begin,len_,False,brush(C,a,sw))
def poly(xy,C,a=1):
    p=sk.Path();p.moveTo(*xy[0])
    for pt in xy[1:]:p.lineTo(*pt)
    p.close();c.drawPath(p,brush(C,a))
def txt(s,x,y,size,C=None,face='b',align=0,a=1,limit=0,sw=0):
    if a<=.003:return
    if C==None:C=ink
    s=str(s);f=font(face,round(size,2));wd=f.measureText(s)
    if limit and wd>limit:f=font(face,round(size*limit/wd,2));wd=f.measureText(s)
    c.drawString(s,x-wd*align,y,f,brush(C,a,sw))
def glow(x,y,r,C,a=1):
    if a<=0:return
    p=sk.Paint();p.setShader(sk.GradientShader.MakeRadial((x,y),r,[col(C,a),col(C,.36*a),col(C,0)],[0,.46,1]))
    c.drawCircle(x,y,r,p)
def oval(x,y,w,h,C,op):
    c.save();c.translate(x,y);c.scale(1,h/w);glow(0,0,w,C,op);c.restore()
def dot(x,y,R,C,a=1):
    glow(x,y,R*5,C,.38*a);disc(x,y,R,C,a)
def arrow(x1,y1,x2,y2,C,op=1,sw=4,r=14):
    dx=x2-x1;dy=y2-y1;d=hypot(dx,dy)
    if d<5 or op<=0:return
    co,si=dx/d,dy/d
    line(x1,y1,x2-r*.4*co,y2-r*.4*si,C,op,sw)
    for s in (1,-1):
        line(x2,y2,x2-r*co+s*r*.66*si,y2-r*si-s*r*.66*co,C,op,sw)
def mid(s,x,y,size,C=None,a=1,face='b'):txt(s,x,y+size*.355,size,C,face,.5,a)
def rise(s,x,y,size,C,face,t,d=0,align=0,limit=0):
    u=ease(t,d,.95);txt(s,x,y+48*(1-u),size,C,face,align,u,limit)
def theme(day):
    global light,ink,sub,accent,fire,vio,paper,green
    light=day
    ink,sub,accent,fire,vio,paper,green=(0x112336,0x486173,0x007f97,0xcb451e,0x6754bd,0xf1f6f8,0x008675) if day else (0xf0f6ff,0x9eb5cc,0x58e5fa,0xff875e,0xb5a1ff,0x07101c,0x77edc6)
theme(False)
@cache(3)
def still(day,x):
    bg=sk.Surface(W,H);cc=bg.getCanvas()
    cc.clear(col(0xeff4f7 if day else 0x060b15))
    def wash(px,py,r,C,a):
        p=sk.Paint();p.setShader(sk.GradientShader.MakeRadial((px,py),r,[col(C,a),col(C,.36*a),col(C,0)],[0,.54,1]))
        cc.drawCircle(px,py,r,p)
    if day:
        wash(x,395,900,0xb1e5eb,.6);wash(0,1100,930,0xffe1ca,.34);wash(135,0,650,0xffffff,1)
    else:
        wash(x,378,890,0x0c637a,.44);wash(1780,100,770,0x23418d,.22);wash(116,860,740,0x272246,.28)
        wash(x-20,520,535,0x17346a,.4)
    return bg.makeImageSnapshot()
rng=random.Random(11)
stars=[(rng.random()*W,rng.random()*H,rng.uniform(.5,2.4),rng.random()*7) for _ in range(104)]
def background(sc,t):
    day=sc in (5,6,7,8,9,15,16,21,26,27)
    theme(day)
    x=960 if sc in (0,1,6,12,14,19,21,25,26,27,30) else 1440
    c.drawImage(still(day,x),0,0)
    v=t+sc*15
    for a,b,r,z in stars:
        xx=(a+v*(r*4+3))%W;yy=(b+28*sin(v*.13+z))%H
        disc(xx,yy,r*(.77+.2*sin(v*.9+z)),accent if r>1.8 else sub,(.13 if day else .22)*(.63+.37*sin(v*1.7+z)))
def orbit(x,y,r,t,op=1):
    disc(x,y,r,sub,.14*op,1.5)
    arc(x,y,r+22,-70+t*6,60,accent,.34*op,1.6)
    arc(x,y,r-18,90-t*5,150,sub,.22*op,1)
    a=t*.3
    for i in range(60):
        v=i*pi/30+a*.26;co,si=cos(v),sin(v)
        d=r+(11 if i%5==0 else 4)
        line(x+r*co,y+r*si,x+d*co,y+d*si,sub,.32*op,1.7)
    for j,C in [(0,accent),(2.2,fire)]:
        dot(x+r*cos(a+j),y+r*sin(a+j),4,C,op)
def ribbon(t,x=960,y=530,alpha=.44):
    # Perspective trajectories and travelling points of light.
    for i in range(22):
        w=i/21;u=sin(.28*t+w*1.2);v=cos(.33*t+w*1.2)
        p=sk.Path();p.moveTo(-10,y-200+420*w+143*u)
        p.cubicTo(x*.56,1000+250*u,x+176,-200+500*w+347*v,1930,y+290-260*w+200*u)
        c.drawPath(p,brush(accent if i<16 else fire,alpha*(.1+.5*sin(pi*w)),1.4))
        if i%4==1:
            m=sk.PathMeasure(p,False);q,_=m.getPosTan(((t*.076+i*.3)%1)*m.getLength())
            dot(q.x(),q.y(),3,accent,alpha*1.5)
def brandmark(x,y,q=1):
    for pts,C in [([(0,-22),(20,-11),(0,0),(-20,-11)],ink),([(-20,-7),(-2,3),(-2,24),(-20,13)],accent),([(20,-7),(2,3),(2,24),(20,13)],fire)]:
        poly([(x+a*q,y+b*q) for a,b in pts],C)
def brand(sc,t):
    if sc in (1,31):return
    brandmark(110,83,.88)
    txt('CANGJIE',148,94,33,ink,'g')
    line(323,70,323,95,sub,.42,2)
    txt('1.0.6',351,91,24,sub,'m')
    lab=max((i,a,b) for i,(a,b) in enumerate(chapters) if 15*sc>=a)
    if sc>0:
        txt(lab[2],1810,92,27,sub,'r',1)
        w=font('r',27).measureText(lab[2])
        txt('%02d'%lab[0],1810-w-33,92,26,accent,'m',1)
def over(sc,t):
    time=sc*15+t
    for a,b,s in (subs if os.environ.get("CAPTIONS","1")!="0" else []):
        if a<=time<b:
            if s.endswith(('，','。')):s=s[:-1]
            alpha=min(1,(time-a)*16,(b-time)*22)
            wd=font('r',43).measureText(s)
            box(960-wd/2-26,958,wd+52,77,14,0xffffff if light else 0x040a13,(.5 if light else .47)*alpha)
            txt(s,960,1012,43,ink,'r',.5,alpha)
            break
    if sc==0:box(0,0,W,H,0,0x02060d,1-e(t,0,.68))
    if sc==31:box(0,0,W,H,0,0x02060d,e(t,14,1))
    transitions=(1,5,10,11,15,17,20,21,22,25,26,28,31)
    d=t if sc in transitions and t<.46 else t-15 if sc+1 in transitions and t>14.54 else 1
    if -1<d<1:
        for lag,C in [(-.072,0x50d6e9),(-.04,0x172944),(0,0x081320)]:
            x=960+3550*sin((d-lag)*3.5)
            poly([(x-1350,0),(x+1730,0),(x+1350,H),(x-1730,H)],C)
def cue(sc,t,w=.63):
    return sum(e(t,a-min(w,.91*(a-last)),min(w,.91*(a-last))) for a,last in zip(landings[sc],[0]+landings[sc][:-1]))
def cube(x,y,size,t,key='FFRR',step=0,yaw=None,pitch=None,roll=None,gap=0,shine=10,scatter=0,dist=11,shadow=True):
    if yaw==None:yaw=-.625+.12*sin(.49*t)
    if pitch==None:pitch=.445+.058*sin(.72*t)
    if roll==None:roll=.045*sin(t*.68+.23)
    if shadow:oval(x,y+size*(2.35+gap),size*2.45,size*.23,0x304459 if light else 0x000513,.20 if light else .77)
    n=int(step);u=step-n;state=np.array(DATA[key][n],np.uint8)
    ch=key[n%len(key)]
    side=0 if ch.upper()=='F' else 1
    theta=(-1 if ch.isupper() else 1)*u*pi/2
    p=np.array([x,y,size,yaw,pitch,roll,gap,side,theta,shine,dist,scatter],np.float32)
    engine.cube(rgb.ctypes.data,W,H,2,p.ctypes.data,state.ctypes.data)
def strip(key,u,x,y,delta=108,op=1):
    x-=delta*(len(key)-1)/2
    for i,ch in enumerate(key):
        a=x+i*delta
        C=accent if ch.upper()=='F' else fire
        k=clamp(u-i);r=delta*.36+sin(k*pi)*6
        box(a-r,y-r,r*2,r*2,16,C,op*(.06+.92*k))
        box(a-r,y-r,r*2,r*2,16,C,.72*op,2.1)
        txt(ch.upper()+('′' if ch.islower() else ''),a,y+delta*.144,delta*.38,paper if k>.5 else C,'b',.5,op)
        if i<len(key)-1:line(a+delta*.397,y,a+delta*.603,y,sub,.69*op,2)
def chapter(en,cn,t,x=115,y=231,size=74):
    rise(en,x,y-66,26,accent,'m',t,.02)
    rise(cn,x,y+23,size,ink,'b',t,.13)
def heading(en,cn,t,size=73):
    rise(en,960,185,27,accent,'m',t,0,.5);rise(cn,960,280,size,ink,'b',t,.1,.5)
def grid(x,y,u,T,t,hi=(),numbers=True,axes=False,dim=1):
    # Numbered tiles follow exactly the (j,2-i) map of grid.cj.
    if axes and (T<.095 or T>.905):
        for i in range(3):
            mid(i,x+u*(i-1),y-u*1.86,31,sub,dim,'m');mid(i,x-u*1.89,y+u*(i-1),31,sub,dim,'m')
        txt('j',x+u*1.69,y-u*1.78,30,accent,'m',.5,dim)
        txt('i',x-u*1.9,y+u*1.84,30,fire,'m',.5,dim)
    for i in range(9):
        dx,dy=i%3-1,i//3-1
        th=pi*.5*T
        a=x+u*(dx*cos(th)-dy*sin(th));b=y+u*(dx*sin(th)+dy*cos(th))
        act=i+1 in hi
        C=fire if act else accent
        c.save();c.translate(a,b);c.rotate(T*90)
        box(-u*.46,-u*.46,u*.92,u*.92,u*.14,C,dim*(1 if act else .125))
        box(-u*.46,-u*.46,u*.92,u*.92,u*.14,C,dim*(1 if act else .53),2.2)
        c.restore()
        if numbers:mid(str(i+1),a,b,u*(.49 if act else .36),paper if act else ink,dim,'g')
files={k:Path('examples/'+k+'.cj').read_text().splitlines() for k in ['hello','grid','counter','index','list','twice','cell','cube/parse','cube/cube','cube/move','cube/main']}
def highlight(s):
    for m in re.finditer(r'"[^"]*"|=>|[A-Za-z_]+\d*|\d+|\s+|.',s):
        u=m[0];C=ink
        if u in 'let var if else enum case match func extend public operator return do while spawn main type struct class for in'.split():C=vio
        elif u[0].isdigit() or u.startswith('"'):C=green
        elif u in ['F','R','*','=>','Then','Undo','!','+','-']:C=fire
        elif u in ('Int64','Move','Bool','String','Cube','Cell','Point','None','Some','Rune','?') or s[m.end():m.end()+1]=='(':C=accent
        yield u,C
def codeblock(file,rows,x,y,size,t,marks=(),space=None,offset=0,width=None,op=1,nums=True,stagger=.083):
    sp=space or size*1.52
    for j,k in enumerate(rows):
        s=files[file][k-1][offset:]
        m=1 if k in marks else 0
        b=ease(t,j*stagger,.6);opacity=op*b
        if opacity<.002:continue
        a=x+(1-b)*32;z=y+j*sp
        if m:
            box(a-16,z-size*1.03,width if width else font('m',size).measureText(s)+39,size*1.42,9,accent,.094*opacity)
            box(a-18,z-size*1.03,5,size*1.42,2,accent,.92*opacity)
        if nums:txt('%02d'%k,a-38,z,size*.59,sub,'m',1,.68*opacity)
        for token,C in highlight(s):
            txt(token,a,z,size,C,'m',0,opacity*(.79 if marks and not m else 1))
            a+=font('m',size).measureText(token)
def result(x,y,s,t,label='OUTPUT',C=None):
    u=ease(t);w=font('m',41).measureText(s)
    if u<=0:return
    C=C or green
    line(x,y-61,x+u*(w+200),y-61,sub,.28*u,1.6)
    txt(label,x,y,23,sub,'m',0,u)
    txt(s,x+138,y+3,41,C,'m',0,u)
def lint(s):
    assert any(s in l for ls in files.values() for l in ls),s
def literal(s,x,y,size,t,d=0,align=0,op=1):
    lint(s)
    z=ease(t,d,.72)*op
    a=x-font('m',size).measureText(s)*align
    for token,C in highlight(s):
        txt(token,a,y+17*(1-z),size,C,'m',0,z)
        a+=font('m',size).measureText(token)
def ring(n,x,y,r,now,T,d=1):
    # One mark per step of the measured cycle.
    disc(x,y,r,sub,.35*d,2.2)
    arc(x,y,r,-90,360*(now/n%1),T,d,5)
    for j in range(n):
        u=-pi/2+j*tau/n
        disc(x+r*cos(u),y+r*sin(u),8,T,d)
    a=-pi/2+now*tau/n
    dot(x+r*cos(a),y+r*sin(a),14,T,d)
    mid(n,x,y,105,T,d,'g')
"""Scene functions are executed in visual's module namespace for palette and stage."""
def act1(sc,t):
    if sc==0:
        u=ease(t,.5,2.7);q=e(t,6.66,1.75)
        x=960+423*q;y=471+21*q+10*sin(.9*t)
        orbit(x,y,397-35*q,t,.75*e(t,.65,1.65))
        ribbon(t,x,480,.39)
        a=cue(0,t,.51)
        cube(x,y,141+72*(1-u)-5*q,t,'FFRR',a,-.68+1.13*(u-1)+.13*sin(.67*t),.44+.19*(1-u)+.038*sin(t),.07*sin(.63*t)-.48*(1-u),.61*(1-u),-4+3.1*(t-.5))
        if t<7.8:strip('FFRR',a,960,893,96,fade(t,3.1,7.75))
        if t>=6.95:
            rise('F  F  R  R',138,341,50,accent,'m',t,7.05)
            rise('转几轮，',126,513,120,ink,'b',t,7.37)
            rise('回到原点？',126,675,120,ink,'b',t,7.64)
            line(132,763,132+600*e(t,8,1.1),763,accent,.7,3)
            txt('每一步，顺时针转 90°',137,835,39,sub,'r',0,e(t,9))
    elif sc==1:
        z=e(t,3.1,2.55);j=e(t,7.55,2.2)
        ribbon(t,940,450,.45)
        x=963+432*j
        orbit(x,505,398-34*j,t,.64)
        cube(x,490,122-40*z+63*j,t,'FFRR',4*(1-e(t,.1,3.44)),-.64-t*.22-2.8*j,.42+.20*sin(.62*t),.16*sin(.55*t),.13+.88*z-1.01*j,4*(t-10),.19*z*(1-j))
        u=fade(t,.25,7.57,.73)
        for i,ch in enumerate('方寸之间'):
            xx=245+i*205+(808 if i>=2 else 0)
            txt(ch,xx,547+(1-ease(t,.16*i+.06,1))*74,156,ink,'s',.5,u)
        txt('用 仓 颉 解 开 魔 方 的 循 环 之 谜',960,893,35,ink,'r',.5,u)
        rise('仓颉',125,536,216,ink,'s',t,8.63)
        rise('CANGJIE',139,654,86,accent,'g',t,8.95)
        rise('编程语言    /    1.0.6  LTS',144,760,42,sub,'r',t,9.2)
    elif sc==2:
        chapter('hello.cj','第一行仓颉',t)
        codeblock('hello',range(1,6),175,409,43,t-.4,([1] if t<4.28 else [2,3] if t<11.0 else [4]),width=1020)
        result(168,848,Path('tests/hello.out').read_text().strip(),t-12.1)
        if t<9.85:
            x=1496;orbit(x,515,314,t,.7)
            cube(x,510,111,t,yaw=-.48-.29*t,gap=.19*e(t,3.6,2.1),shine=3*(t-4.5))
            txt('默认整数类型  Int64',x,897,36,sub,'r',.5,fade(t,5.9,10.05))
        else:
            orbit(1482,506,308,t,.8)
            mid('6 × 9',1482,393,74,sub,e(t,9.77),'b')
            mid('54',1482,579,184,accent,e(t,10.57),'g')
    elif sc==6:
        x=960-389*e(t,0,1.45)
        n=1 if t<7.16 else 4
        p=e(t,2.4,1.95) if t<7.16 else e(t,8.08,1.84)
        if 6.38<t<7.16:p=1-e(t,6.38,.78)
        grid(x,531,201-29*e(t,0,1.45),p,t,[n])
        if t>1:
            rise('顺时针',1072,355,68,ink,'b',t,1)
            rise('90°',1058,584,226,accent,'g',t,1.22)
            line(1080,660,1698,660,sub,.33,2)
            txt('1 号' if n==1 else '4 号',1078,753,48,fire,'b')
            txt('左上' if n==1 else '左中',1292,753,48,ink,'r')
            arrow(1431,735,1516,735,sub,1,4,16)
            txt('右上' if n==1 else '上中',1560,753,48,ink,'b',0,p)
            txt('转一次，坐标怎么变？',1080,858,38,sub,'r',0,e(t,11.5))
        arc(x,531,355,-140,90*p,fire,.8,5)
        dot(x+355*cos(radians(-140+90*p)),531+355*sin(radians(-140+90*p)),8,fire)
    elif sc==7:
        chapter('COORDINATES','行与列，换个位置',t)
        p=e(t,1.93,1.67)*(1-e(t,4.5,.67))+e(t,6.95,1.65)
        grid(1514,524,144,p,t,[4],True,True)
        rise('原坐标',125,400,39,sub,'r',t,.34)
        rise('新坐标',676,400,39,sub,'r',t,.48)
        txt('( i , j )',113,530,74,ink,'m')
        arrow(532,502,633,502,sub,.88,4)
        txt('(',656,530,74,ink,'m')
        txt('j',709,530,74,accent,'m',0,e(t,1.55))
        txt(',',766,530,74,ink,'m')
        txt('2 - i',845,530,70,fire,'m',0,e(t,5.58))
        txt(')',1068,530,74,ink,'m')
        line(122,601,1075,601,sub,.32)
        txt('4 号',129,705,43,fire)
        txt('(1, 0)',336,705,47,ink,'m')
        arrow(555,687,623,687,sub,1,3)
        txt('(0, 1)',693,705,47,ink,'m',0,e(t,8.05))
        literal('(j, 2 - i)',135,848,60,t,10.9)
    elif sc==8:
        chapter('grid.cj','匿名函数与元组',t)
        codeblock('grid',range(2,7),175,413,44,t,[2,3,4] if t<4.15 else [2,3] if t<7.85 else [3] if t<11.1 else [5,6],space=75,offset=4,width=1020)
        grid(1490,505,146,e(t,11.64,1.41),t,[4],True,True)
        result(161,872,Path('tests/grid.out').read_text().splitlines()[0],t-12.4)
        txt('输入  (1, 0)' if t<12.4 else '输出  (0, 1)',1490,878,42,accent,'b',.5,e(t,8.5))
    elif sc==11:
        chapter('move.cj','用枚举为动作命名',t)
        codeblock('cube/move',range(3,8),185,416,52,t-.74,[4] if t<10.8 else [3],width=740)
        u=cue(11,t,.69);orbit(1412,483,320,t,.8)
        cube(1412,475,121,t,'FR',u,yaw=-.31-.44*e(t,4.4,1.28)+.12*sin(.69*t))
        strip('FR',u,1410,873,118,e(t,1.5))
        txt('F  正面',178,857,43,accent,'b',0,e(t,2.4))
        txt('R  右面',471,857,43,fire,'b',0,e(t,3.55))
def tree(x,y,w,h,t,p=0,op=1):
    # Then(Then(F,F), Then(R,R)) is evaluated by the compiled test.
    pts=[(x,y),(x-w*.255,y+h*.5),(x+w*.255,y+h*.5)]+[(x+w*(i-1.5)*.25,y+h) for i in range(4)]
    for i in range(1,7):
        a,b=pts[(i-1)//2];cx,cy=pts[i]
        u=e(t,.25+.25*(i>=3)+i*.08,.63)
        line(a,b,mix(a,cx,u),mix(b,cy,u),accent,op*.46,3)
        k=(t*.52-i*.14)%1
        dot(mix(cx,a,k),mix(cy,b,k),4,accent,op*u)
    for i,(a,b) in enumerate(pts):
        z=ease(t,0 if i==0 else (.5 if i<=2 else .82)+i*.07,.52)
        C=accent if i<5 else fire
        if p>(2 if i==0 else 1 if i<=2 else 0):lab='4' if i==0 else '2' if i<=2 else '1';C=green
        else:lab='Then' if i<3 else 'F' if i<5 else 'R'
        r=53 if i>=3 else 47
        wd=2*r if len(lab)==1 else 172
        box(a-wd/2,b-r,wd,2*r,r if len(lab)==1 else 23,paper,z*op)
        box(a-wd/2,b-r,wd,2*r,r if len(lab)==1 else 23,C,z*op*.17)
        box(a-wd/2,b-r,wd,2*r,r if len(lab)==1 else 23,C,z*op*.94,2.5)
        mid(lab,a,b,40 if len(lab)>1 else 54,C,z*op,'g')
def act2(sc,t):
    if sc==12:
        z=e(t,9,1.23)
        chapter('enum  /  Move','让动作容纳动作',t)
        codeblock('cube/move',range(3,8),180,419,50,t,[5],width=726)
        tree(1378,323,889,418,t-.48)
        txt('两个动作，合成一个动作',1381,884,37,sub,'r',.5,e(t,4)*(1-z))
        literal('Then(Then(F, F), Then(R, R))',1360,875,43,t,9.6,.5)
    elif sc==13:
        chapter('match','这串动作有几步？',t)
        codeblock('cube/move',range(9,17),158,379,38,t,[10] if t<6 else [11,12] if t<9.12 else [13],space=61,width=1094)
        b=1 if t>=7.6 else 0
        tree(1553,376,577,357,t+.01,b)
        txt('逐层拆开',1549,868,39,sub,'r',.5,e(t,11.4))
    elif sc==14:
        q=e(t,5.55,1.18)
        tree(960-385*q,303+31*q,1230-245*q,363,t+2,1+int(t>=1.98)+int(t>=4.57))
        if q<1:
            txt('2   +   2   =   4',960,855,67,green,'m',.5,(1-q)*e(t,4.06))
        if q>0:
            txt('撤销不改变步数',1113,390,63,ink,'b',0,q)
            literal('case Undo(x) => steps(x)',1116,506,42,t,4.64,0,q)
            line(1116,594,1773,594,sub,.38*q)
            literal('println(steps(tree))',1116,701,40,t,6.8)
            result(1116,848,OUT[0],t-8.31)
            txt('递归',591,860,47,accent,'b',.5,e(t,10.62))
    elif sc==17:
        if t<4.86:
            ribbon(t,960,525,.3)
            heading('SYNTAX','能再短一点吗？',t)
            literal('Then(Then(F, F), Then(R, R))',960,562,86,t,.35,.5)
            for i in (0,1):
                line(386+i*568,647,800+i*568,647,fire,.74*e(t,1.72+i*.24),4)
            strip('FFRR',4,960,803,117,e(t,2.42))
        else:
            v=t-4.86;chapter('extend','扩展已有类型',v)
            codeblock('cube/move',range(18,23),178,431,40,v,[18] if v<5 else [19],width=1150)
            R=253;orbit(1526,528,R,v,.97)
            mid('*',1526,588,331,fire,e(v,1.3),'m')
            txt('操作符重载',1526,871,46,ink,'b',.5,e(v,5))
    elif sc==18:
        chapter('operator func','乘号有了新含义',t)
        codeblock('cube/move',range(18,23),173,422,40,t,[19] if t<4.95 else [20],width=1150)
        x=1596
        for i,(label,value,C) in enumerate([('this','F',accent),('next','R',fire)]):
            px=x-133+266*i
            txt(label,px,380,42,sub,'m',.5,e(t,i*1.8))
            mid(value,px,506,106,C,e(t,.6+i*1.8),'g')
            arrow(px,594,mix(px,x,.77),724,C,e(t,4.3),4,15)
        mid('×',x,509,69,ink,e(t,3.85))
        txt('Then',x,810,58,ink,'m',.5,e(t,5.1))
        txt('先做左边，再做右边',173,859,44,accent,'r',0,e(t,5.36))
    elif sc==19:
        chapter('main.cj','先组合，再执行',t)
        v=cue(19,t,.58)
        orbit(1389,493,364,t,.66)
        cube(1389,493,139,t,'FFRR',v,shine=(t-11.2)*3)
        codeblock('cube/main',[16,18],171,403,49,t-.4,[16] if t<4.7 else [18] if t<10 else [],space=77,offset=4,width=815)
        result(167,609,OUT[1],t-5.3)
        codeblock('cube/main',[39,40],171,751,48,t-9.65,[39] if t<10.75 else [40],space=74,offset=4,width=815)
        strip('FFRR',v,1380,894,102,e(t,6.65))
    elif sc==20:
        chapter('UNDO   /   01','原样倒转，行吗？',t)
        v=cue(20,t,.86)
        orbit(1404,525,365,t,.83);cube(1404,516,139,t,'FRfr',v)
        strip('FRfr',v,512,470,154,e(t,.34))
        literal('let b = F * R',125,665,46,t,.91)
        literal('let wrong = b * Undo(F) * Undo(R)',125,751,43,t,5.6)
        txt('撇号表示逆时针转动',127,344,34,sub,'r',0,e(t,5.15))
        result(125,895,OUT[3],t-10.44,'OUTPUT',fire)
    elif sc==22:
        chapter('move.cj  /  tape','先换顺序，再换方向',t)
        v=cue(22,t,.78)
        codeblock('cube/move',range(29,33),143,426,34,t,[31,32] if t<3.8 else [29],space=68,offset=8,width=1136)
        line(142,704,1198,704,sub,.34)
        literal('let right = b * Undo(b)',144,784,45,t,4.55)
        result(143,898,OUT[4],t-12.3)
        cube(1587,488,99,t,'FRrf',v)
        strip('FRrf',v,1587,839,109,1)
    elif sc==24:
        chapter('do  /  while','第一次复原',t)
        codeblock('cube/main',range(3,12),182,372,40,t,[5] if t<4.7 else [7,8] if t<8.84 else [9],space=59,width=807)
        v=cue(24,t,.44);cube(1417,452,127,t,'FFRR',v)
        mid('n = '+str(int(v//4)),1388,831,66,accent,1,'m')
        if t>9.2:txt('检查 54 张贴纸的位置',1390,920,35,sub,'r',.5,e(t,9.23))
def act3(sc,t):
    if sc==25:
        a=cue(25,t,.30)
        k=int(a//4)
        n=sum(i==v for i,v in enumerate(DATA['FFRR'][k*4]))
        v=e(t,12.05,.66)
        ribbon(t,930,497,.40)
        orbit(1326,508,371,t,.91)
        cube(1326,495,143,t,'FFRR',a,yaw=-.625+.10*sin(.9*t),pitch=.50+.044*sin(t),roll=-.04*sin(.54*t),shine=4.5*(t-12.5))
        rise('F  F  R  R',125,274,47,accent,'m',t,.23)
        txt('%02d'%k,106,643,386,green if k==6 else ink,'g')
        txt('轮',660,625,72,sub,'b')
        for i in range(6):
            box(128+107*i,713,89,9,4,sub,.22)
            box(128+107*i,713,89*clamp(a/4-i),9,4,green if k==6 else accent)
        txt('初始状态' if t<4.12 else ('全部复原' if k==6 else '轮末归位'),128,833,37,sub,'r')
        txt(f'{n} / 54',747,834,48,green if k==6 else ink,'m',1,e(t,1.1))
        if v>0:disc(1326,508,380+230*v,green,.8*(1-v),5)
    elif sc==26:
        z=e(t,4.72,1.25)
        if z<1:
            orbit(960,508,381,t,.88*(1-z))
            txt(OUT[5],929,711,528,accent,'g',.5,1-z)
            txt('轮',1158,697,73,ink,'b',0,1-z)
            txt('为什么恰好是六？',960,860,52,ink,'b',.5,1-z)
        if z>0:
            rise('每张贴纸，都有自己的周期',960,253,71,ink,'b',t,4.98,.5)
            for i,(n,x,cc) in enumerate([(2,422,accent),(3,960,fire),(1,1498,vio)]):
                r=170;p=(t-5.6)/1.21
                a=e(t,[5.22,6.77,10.66][i])
                count=sum(len(L) for L in CYCLES if len(L)==n)
                if n!=1:ring(n,x,550,r,p,cc,a)
                else:
                    disc(x,550,r,sub,.32*a,2.3);dot(x,550-r,14,cc,a);mid('1',x,550,105,cc,a,'g')
                txt(('每 %d 轮归位'%n if n>1 else '每轮都归位'),x,808,42,ink,'b',.5,a)
                txt(f'{count} 张',x,873,35,sub,'r',.5,a)
    elif sc==27:
        if t<6.48:
            heading('2  /  3','第一次同时归位',t)
            for j in range(2):
                y=474+204*j; C=accent if not j else fire
                txt(f'{j+2} 轮一圈',165,y+16,46,C,'b')
                line(513,y,1704,y,C,.25,3)
                for k in range(1,7):
                    x=324+226*k; a=e(t,.45+k*.46,.36)
                    if k%(j+2)==0:disc(x,y,57,C,a)
                    else:disc(x,y,52,C,a*.25,2.8)
                    mid(k,x,y,48,paper if k%(j+2)==0 else sub,a,'g')
                box(1594,375,172,406,79,ink,.52*e(t,3.52),3)
            txt('最小公倍数  =  6',960,892,52,ink,'b',.5,e(t,3.63))
        else:
            t-=6.48
            heading('FFRR   /   FR','动作少了，复原会更快吗？',t,67)
            line(960,367,960,876,sub,.36,2)
            for i,(x,key) in enumerate(((553,'FFRR'),(1367,'FR'))):
                num=2 if i else 4
                cube(x,561,98,t,key,num*e(t,1.7,3.2),-.61+.15*sin(t*.86),.43,-.065*sin(t))
                strip(key,num,x,878,96,e(t,.22))
    elif sc==28:
        chapter('spawn','两组实验，同时出发',t)
        codeblock('cube/main',[16,17],177,380,42,t,[],space=61,offset=4)
        codeblock('cube/main',[29,30],177,554,42,t-2.14,[29,30] if t<7.5 else [],space=61,width=916,offset=4)
        codeblock('cube/main',[3,4],177,763,42,t-7.3,[4],space=61,width=915)
        for i,(key,y) in enumerate([('FFRR',344),('FR',716)]):
            u=e(t,.42+i*.94,.7)
            k=cue(28,t,.5) if not i else 2*e(t,7.95,2.7)
            if u>.05:cube(1325,y,68*u,t,key,k)
            txt(key,1558,y-16,52,accent if not i else fire,'m',0,u)
            txt('线程 '+str(i+1),1558,y+54,34,ink,'r',0,u*e(t,4+i*.85))
    elif sc==30:
        z=e(t,8.6,1.1)
        if z<1:
            a=e(t,2.21,.92)
            ribbon(t,1030,585,.38*(1-z))
            for j,(x,v,key,C) in enumerate([(511,OUT[5],'FFRR',accent),(1409,OUT[6],'FR',fire)]):
                orbit(x,515,322,t,.85*(1-z))
                txt(key,x,391,51,C,'m',.5,1-z)
                txt(v if not j or t>2.34 else '?',x,659+40*(1-a),270,C,'g',.5,1-z)
                txt('轮',x,762,55,ink,'b',.5,1-z)
                if j:disc(x,515,322+190*a,C,(1-a)*.91,5)
            txt('每轮少两步，复原多了 99 轮',960,912,40,ink,'r',.5,e(t,5.64)*(1-z))
        if z>0:
            chapter('YOUR TURN','少一步，会怎样？',t-8.8,121,342,82)
            literal('let challenge = F * F * R',125,536,54,t,9.22)
            v=cue(30,t,.43)
            strip('FFR',v,398,736,116,z)
            cube(1410,497,142*z,t,'FFR',v,shine=(t-14.2)*4)
    elif sc==31:
        v=e(t,8.72,1.35)
        ribbon(t,974,550,.41)
        orbit(1396,503,371,t,.73)
        cube(1396,494,126+21*v,t,'FFRR',0,-1.31-t*.44+.16*sin(t),.41+.13*sin(.62*t),.11*sin(t),.17*(1+sin(t*.83))*(1-v),4*(t-11.4))
        if v<1:
            txt('把猜想，写成程序。',114,308,83,ink,'b',0,1-v)
            txt('仓颉编程语言    /    1.0.6  LTS',121,403,38,accent,'r',0,1-v)
            # Official download page. White quiet zone included.
            q=len(qrmat);u=8
            box(127,508,q*u,q*u,18,0xffffff,1-v)
            for j,row in enumerate(qrmat):
                for i,b in enumerate(row):
                    if b:box(127+u*i,508+u*j,u,u,0,0x060f1c,1-v)
            txt('下载工具链',507,591,50,ink,'b',0,1-v)
            txt('cangjie-lang.cn',505,666,42,sub,'m',0,1-v)
            txt('/download/1.0.6',505,728,42,sub,'m',0,1-v)
            txt('随片源码   examples/cube/main.cj',130,892,34,sub,'r',0,1-v)
        if v>0:
            rise('仓颉',117,475,191,ink,'s',t,8.84)
            rise('CANGJIE',128,587,78,accent,'g',t,9.04)
            rise('用仓颉，验证你的猜想。',129,728,55,ink,'b',t,9.36)
            txt('魔方案例改编自刘俊杰《神奇的魔方》',133,880,30,sub,'r',0,e(t,10.13))

def frame(sc,t):
    background(sc,t)
    brand(sc,t)
    if sc in (3,4,5,9,10,15,16,21,23,29):lessons(sc,t)
    elif sc<=11:act1(sc,t)
    elif sc<=24:act2(sc,t)
    else:act3(sc,t)
    over(sc,t)
    return rgb

def output_of(name,k=0):
    return (base/f'tests/{name}.out').read_text().splitlines()[k]

def lessons(sc,t):
    if sc==3:
        chapter('counter.cj','固定目标，更新进度',t)
        phase=0 if t<3.98 else 1 if t<8.2 else 2 if t<11.8 else 3
        codeblock('counter',range(1,7),174,383,43,t,[2+phase],space=68,width=941)
        result(168,877,output_of('counter'),t-11.72)
        x=1446; u=e(t,9.3,1.12)
        orbit(x,528,294,t,.68)
        for j in range(4):
            arc(x,528,248,-87+90*j,84,sub,.23*e(t,j*.27),18)
        arc(x,528,248,-87,84*u,accent,1,18)
        mid('target',x,377,33,sub,e(t,.4),'m')
        mid('4',x,447,76,ink,e(t,.55),'g')
        line(x-116,520,x+116,520,sub,.46*e(t,3.93),2)
        mid('done',x,578,33,sub,e(t,4),'m')
        mid('0',x,663+28*u,76,fire,e(t,4.3)*(1-u),'g')
        mid('1',x,663-28*(1-u),76,accent,u,'g')
        mid(['let   绑定后不能重新赋值','var   可以重新赋值','++   让整数加一','已完成  1 / 4'][phase],x,907,36,accent,e(t,1.52))
    elif sc==4:
        chapter('list.cj','遍历数组，数一数正面',t)
        codeblock('list',range(1,10),174,362,38,t,[2] if t<4.08 else [3] if t<7.8 else [4,5] if t<10.04 else [6] if t<13.1 else [8],space=58,width=898)
        px=1457
        mid('moves',px,311,42,sub,e(t,.34),'m')
        k=max(0,min(3,int((t-9.32)/.99)))
        for j,label in enumerate('FFRR'):
            x=px+(j-1.5)*160;y=485
            a=e(t,.62+j*.32,.46)
            C=accent if j<2 else fire
            box(x-65,y-65,130,130,19,C,.09*a)
            box(x-65,y-65,130,130,19,C,a,2.1)
            mid(label,x,y,66,C,a,'g')
            mid(j,x,603,37,ink if j==k else sub,e(t,4.0+j*.11),'m')
        x=px+(sum(e(t,9.32+i*.99-.36,.36) for i in (1,2,3))-1.5)*160
        arrow(x,356,x,393,ink,e(t,4.17),4,11)
        result(1241,808,output_of('list'),t-5.45)
        mid('count',1372,690,40,sub,e(t,8.24),'m')
        mid(str(int(t>=9.46)+int(t>=10.46)),1543,688,62,green,e(t,8.24),'g')
        txt('第一个元素',1547,811,32,sub,'r',0,e(t,5.67))
        result(1241,913,output_of('list',1),t-13.02)
        txt('正面次数',1547,915,32,sub,'r',0,e(t,13.12))
    elif sc==5:
        chapter('index.cj','函数的参数和返回值',t)
        codeblock('index',[1,2,3],175,384,39,t,[1] if t<5.95 else [1,2] if t<9.66 else [],space=60,width=984)
        codeblock('index',range(6,11),175,612,39,t-7.86,[6,7] if t<11.5 else [8],space=60,width=984,offset=4)
        k=min(8,max(0,int((t-9.75)/.46)))
        grid(1497,509,135,0,t,[k+1] if t>9.75 else [],True,True)
        if t<9.7:
            mid('行  i      列  j',1497,826,41,sub,fade(t,2.91,5.98))
            mid('返回类型   Int64',1497,826,41,accent,fade(t,5.98,9.7))
        else:
            mid('0..3    →    0, 1, 2',1497,823,42,accent,e(t,9.7))
            mid(f'第 {k//3} 行   第 {k%3} 列     编号 {output_of("index",k)}',1497,898,32,sub,e(t,10))
    elif sc==9:
        chapter('twice.cj','把函数作为参数传递',t)
        codeblock('twice',[1,2,3,4,5,6],173,361,34,t,[1,3] if t<7.5 else [4] if t<9.6 else [5],space=57,width=1056)
        codeblock('twice',[12,13],173,737,37,t-1.6,[12] if t>10 else [],space=57,offset=4,width=1012)
        result(171,907,output_of('twice'),t-11.96)
        u=cue(9,t,1.19);k=int(u+.42)
        grid(1530,499,132,u,t,[4],True,False)
        mid(['初始坐标','第一次调用','第二次调用'][k],1530,794,35,sub,e(t,1.05))
        mid(['(1, 0)','(0, 1)','(1, 2)'][k],1530,872,54,accent,e(t,1.13),'m')
    elif sc==10:
        chapter('cell.cj','把坐标和方法放在一起',t)
        codeblock('cell',range(1,8),166,358,36,t,[1,2] if t<5.57 else [4,5] if t<8.54 else [],space=53,width=1028)
        codeblock('cell',[10,11],166,784,42,t-6.26,[11] if 8.5<t<11.7 else [10],space=63,offset=4,width=858)
        grid(1500,428,119,0,t,[4],True,False,1-e(t,9,1.24)*.48)
        if t>9:
            u=cue(10,t,1.24)
            x=1500-119*cos(u*pi*.5);y=428-119*sin(u*pi*.5)
            box(x-52,y-52,104,104,14,accent,e(t,9,.23))
            mid(4,x,y,53,paper,e(t,9,.23),'g')
        for j,var in enumerate(['a','b']):
            y=711+113*j
            cc=fire if not j else accent
            a=e(t,3.26+6.69*j)
            disc(1320,y,40,cc,a*.17);mid(var,1320,y,40,cc,a,'m')
            arrow(1390,y,1440,y,sub,a,3)
            mid(output_of('cell',j),1575,y,48,cc,a,'m')
        if t>11.7:arc(1320,711,48,-90,360*e(t,11.76),fire,.91,3.5)
    elif sc==15:
        chapter('parse.cj','输入不符合预期，怎么办？',t, size=68)
        k=0 if t<4.82 else 1 if t<7.3 else 2 if t<11.18 else 3
        codeblock('cube/parse',range(3,10),178,377,42,t,[[4],[3],[5,6],[7]][k],space=71,width=908)
        mid('?Move',1454,356,70,accent,e(t,3.8),'m')
        mid('可选类型',1454,446,35,sub,e(t,4.85))
        for j,(inp,ans,C) in enumerate([('F','Some(F)',accent),('?','None',fire)]):
            a=e(t,.4+j*.65)
            v=e(t,7.37+3.84*j,.8)
            y=599+j*164
            disc(1234,y,55,C,.12*a);disc(1234,y,55,C,a,2.2)
            mid(inp,1234,y,54,C,a,'g')
            arrow(1328,y,1452,y,sub,v,3.1,13)
            box(1492,y-53,268,106,20,C,v*.09)
            mid(ans,1626,y,47,C,v,'m')
        txt('Rune   单个字符',180,888,36,sub,'r',0,e(t,.95))
    elif sc==16:
        chapter('match  /  Option','两种结果，逐一处理',t)
        codeblock('cube/parse',range(11,19),169,373,36,t,[13] if t<3.86 else [14] if t<8.37 else [15],space=63,width=1067)
        mid('输入',1378,340,35,sub,e(t,.5))
        mid('输出',1665,340,35,sub,e(t,.5))
        for j,(inp,out,C) in enumerate([('F',OUT[8],accent),('?',OUT[9],fire)]):
            a=e(t,[3.41,8.21][j]);b=e(t,[6.61,11.4][j]);y=474+233*j
            disc(1378,y,60,C,a*.1);disc(1378,y,60,C,a,2.5)
            mid(inp,1378,y,58,C,a,'m')
            arrow(1470,y,1528,y,sub,b,3.2)
            mid(out,1665,y,48,C,b,'m')
            mid(['Some(m)','None'][j],1378,y+99,29,C,e(t,[4.74,9.32][j]),'m')
        txt('匹配 Some 时，可以直接取出其中的动作',173,907,36,accent,'r',0,e(t,5.22))
    elif sc==21:
        chapter('if  /  else','用条件表达式选择顺序',t)
        codeblock('cube/move',range(30,33),166,411,38,t,[31],space=67,offset=8,width=1222)
        mid('back',1584,349,40,sub,e(t,2.2),'m')
        u=e(t,2.54,1.36)*(1-e(t,12.1,1.14))
        mid('true' if u>.5 else 'false',1584,454,75,fire if u>.5 else accent,e(t,2.29),'m')
        mid('先后次序',289,734,47,ink,e(t,.55))
        for j,ch in enumerate('FR'):
            x=632+243*j;y=735
            C=[accent,fire][j]
            a=e(t,.4+.31*j)
            box(x-75,y-75,150,150,27,C,.13*a)
            mid(ch,x,y,74,C,a,'g')
            v=1-u if j else u
            x2=1324+250*v;y2=735+(1-2*j)*89*sin(u*pi)
            b=e(t,1.54)
            box(x2-75,y2-75,150,150,27,C,b)
            mid(ch,x2,y2,74,paper,b,'g')
        arrow(1055,735,1155,735,sub,e(t,1.31),4.2,16)
        mid('原来的次序',757,879,35,sub,e(t,1))
        mid('先撤销右面' if u>.5 else '先转正面',1449,909,35,sub,e(t,1.63)*(1-abs(sin(u*pi))))
    elif sc==23:
        chapter('class  /  Cube','两个名字，一个对象',t)
        literal('class Cube',167,361,42,t,.73)
        txt('cube.cj',568,361,29,sub,'m',0,e(t,1.02))
        line(166,398,901,398,sub,.36*e(t,1.3))
        codeblock('cube/parse',range(21,27),167,480,41,t-2.41,[21] if t<4.4 else [22] if t<8.72 else [23,24] if t<11.5 else [25,26],offset=4,space=64,width=792)
        u=cue(23,t,.89)
        y=397
        for i,l in enumerate(['first','alias']):
            v=e(t,[2.32,4.6][i])
            mid(l,1120,y-79+i*148,44,accent if not i else fire,v,'m')
            arrow(1232,y-79+i*148,1345,y-23+i*46,accent if not i else fire,v,3.6,15)
        cube(1530,y,76,t,'FR',u)
        mid(OUT[10],1118,556,41,fire,e(t,9.86),'m')
        k=e(t,11.4,1.06)
        line(1012,616,1745,616,sub,k*.45)
        mid('other',1120,741,44,green,k,'m')
        arrow(1232,741,1345,741,green,k,3.6,15)
        if k>.09:cube(1530,752,65*k,t,'FR',0)
        mid(OUT[11],1118,832,41,green,e(t,12.68),'m')
    elif sc==29:
        chapter('Future  /  get','需要答案时，再取结果',t)
        codeblock('cube/main',[29,30,31,32],179,436,42,t,[29,30] if t<5.38 else [31] if t<12.35 else [32],space=81,offset=4,width=928)
        for j,label in enumerate(['first','second']):
            y=402+301*j
            C=accent if not j else fire
            k=e(t,1.12+j*.71)
            mid(label,1369,y-26,47,C,k,'m')
            mid('Future<Int64>',1369,y+46,34,sub,k,'m')
            u=e(t,[10.58,12.47][j])
            disc(1690,y,93,C,.19*k,3)
            arc(1690,y,93,-90,360*e(t,[5.34,6.3][j],[5.14,5.99][j]),C,k,5)
            mid('等待',1690,y,34,sub,e(t,7.7)*clamp(1-2*u))
            mid(OUT[5+j],1690,y,66,C,clamp(2*u-1),'g')
            arrow(1529,y,1570,y,C,k,3.4,11)
        txt('先取 first，再取 second',179,845,42,accent,'r',0,e(t,10.32))
        txt('等待过程示意',1485,900,31,sub,'r',.5,e(t,6.62))
