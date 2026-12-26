"""python scene.py OUT START END STEP W H SPP  — 숭례문 615년 타임랩스 렌더러 (Blender Cycles, 100% 절차적)"""
import sys, os, math, random, time, colorsys, numpy as np
import bpy
from mathutils import Vector
import timeline as TL
from timeline import smooth, window, keys
import nodes; from nodes import M, setenv, setworld, build_materials, build_world
import geo; from geo import *
out,F0,F1,STEP,WW,HH,SPP=sys.argv[1],*map(int,sys.argv[2:8]); os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; build_materials(); build_world(); rng=random.Random(615); T0=time.time()
UPD=[]                                   # f(t) 목록
def vis(o,v): o.hide_render=not v
def ease(x): x=min(1,max(0,x)); return 1-(1-x)**3
# ── 숭례문 상태 ──
G=gate()
for p in G:
    r=p['r']; c=p['c']; roofish=p['kind'] in('tile','ridge')
    p['hit50']=roofish and r<.16                                  # 전쟁 때 부서진 기와
    mid=abs(c[0])/16+abs(c[1])/20
    p['burn']=p['lv']=='up' and not(p['kind']=='col' and r<.55) and not (p['kind']=='beam' and r<.12)
    if p['lv']=='low' and p['kind'] in('tile','under','raft','ridge') and (r*.6+mid*.55)<.44: p['burn']=True
    p['tc']=12.02+.42*(.5*min(1,mid)+.5*r)+(.22 if p['lv']=='low' else 0)
    p['rot']=(rng.uniform(-1.4,1.4),rng.uniform(-1.4,1.4),rng.uniform(-.6,.6)); p['base']=p['o'].location.copy(); p['rb']=p['o'].rotation_euler.copy(); p['o'].data=p['o'].data
    p['up_k']=(c[2]-BH)/16
def gate_up(t):
    for p in G:
        o=p['o']; b=p['b']; dz=0; show=True; ch=0.; rot=None; k=1
        if t<1.45:
            a=.02+b*1.22; k=(t-a)/.16; show=k>0; dz=(1-ease(k))*(2.2 if p['lv']!='base' else .8)
        elif p['kind'] in('tile','ridge','under') :                 # 중수: 기와를 걷고 다시 잇는 물결
            for t0,t1,amp in ((2.72,3.32,1.6),(3.62,3.98,1.1),(9.0,9.8,2.0)):
                if t0<=t<=t1 and p['kind']!='under' :
                    q=(t-t0)/(t1-t0); ph=(p['c'][0]/34+.5)*.5; k=1-min(1,abs(q-.25-ph)/.22); 
                    if k>0: dz=amp*k*k*(3-2*k); show=k<.93
        if p['hit50'] and 8.02+.4*p['r']*3<t<9.0+.7*p['r']: show=False
        if t>11.45 and p['lv']!='base':
            ch=smooth(11.55,12.35,t)*(1. if p['lv']=='up' else .55 if p['kind'] not in('tile','ridge') else .25)
            if p['burn'] and t>p['tc']:
                d=t-p['tc']; dz=-34*d*d; fl=(BH+.6 if p['lv']=='up' and p['r']<.75 else .5)-p['c'][2]; rot=[a*min(1,d*2.2) for a in p['rot']]
                if dz<fl: show=False
            t1=13.02+(b-.36)*.95
            if p['burn'] and t>13.0: k=(t-t1)/.12; show=k>0; dz=(1-ease(k))*2.; ch=0; rot=None
            elif t>13.0: ch*=1-smooth(13.0,13.3,t)
        vis(o,show); [vis(k,show) for k in o.children]   # 현판 글자
        if show:
            if rot: # 자기 중심 회전 낙하
                c=Vector(p['c']); from mathutils import Euler
                e=Euler(rot).to_matrix(); L=c-e@c if p['kind']!='plaque' else p['base']; o.rotation_euler=rot; o.location=L+Vector((0,0,dz)) if p['kind']!='plaque' else p['base']+Vector((0,0,dz))
            else: o.rotation_euler=p['rb']; o.location=p['base']+Vector((0,0,dz))
            o.color=(ch,0,0,1)
UPD.append(gate_up)
# ── 성벽 ──
W=[]
def wcurve(ax): return .0045*(ax-17)**2
for s in (-1,1):
    for i in range(24):
        ax=17.6+i*3.; h=6.4+(.05*(ax-17) if s>0 else 0)
        for part in range(3):
            o=obj(wall_chunk(-1.5,1.5,h,part=part),(s*(ax+1.5),wcurve(ax+1.5),0),rz=s*math.atan(.009*(ax-15.5)))
            b=.55+.42*(i/24)+.06*part/3; W.append((o,b,6.42+(2-part)*.22+.028*i+.12*rng.random()))
        if (s>0 and i<17) or (s<0 and i<5):
            for part in range(3):
                o=obj(wall_chunk(-1.5,1.5,h,True,part),o.location,rz=o.rotation_euler[2]); W.append((o,None,13.15+.13*part+.012*i))
def wall_up(t):
    for o,b,x in W:
        if b is None: k=(t-x)/.12; vis(o,k>0); o.location.z=(1-ease(k))*1.5
        else:
            k=(t-b*1.4)/.12; d=t-x; vis(o,k>0 and d<.16); o.location.z=(1-ease(k))*1. - (20*d*d if d>0 else 0)
UPD.append(wall_up)
# ── 지면/산/도로 ──
mb=MB(); mb.b2((-3500,-160,-.3),(3500,4500,0),'ground'); obj(mb)
def fbm(x,y,s,o=6):
    from scipy.ndimage import map_coordinates
    g=np.random.RandomState(7).rand(256,256); v=0;a=1;n=0
    for i in range(o): v=v+a*(1-2*np.abs(map_coordinates(g,[(x/s*2**i+i*17)%255,(y/s*2**i+i*31)%255],order=1,mode='wrap')-.5)); n+=a; a*=.5
    return v/n
def mountains(x0,x1,y0,y1,peaks,rough,nx=420,ny=110):
    X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny),indexing='ij'); Z=np.zeros_like(X)
    for px,py,h,wx,wy,p in peaks: d=np.sqrt(((X-px)/wx)**2+((Y-py)/wy)**2); Z=np.maximum(Z,h*np.exp(-d**p))
    k=np.clip((Y-y0)/(500 if y0<1000 else 200),0,1); Z*=((1-rough)+rough*1.5*fbm(X,Y,330.))*k*k*(3-2*k); Z-=1; mb=MB(); mb.grid(np.stack([X,Y,Z],-1),'mount'); obj(mb)
mountains(-1700,1700,420,1900,[(230,1300,330,300,330,1.25),(-60,1500,190,420,300,1.5),(-720,1250,300,360,330,1.5),(-1000,1350,250,300,300,1.6),(820,1450,190,420,300,1.6),(1300,1500,160,400,300,1.7),(-380,1350,170,300,300,1.7)],.5)   # 북악·인왕·낙산
mountains(-3200,3200,2900,4300,[(350,3500,720,520,500,1.2),(-150,3600,640,420,500,1.3),(-800,3600,560,600,500,1.4),(1200,3700,600,560,500,1.3),(2200,3700,430,600,500,1.4),(-1900,3700,380,700,500,1.5)],.55,480,60)  # 북한산
def pathmesh(pts,w,m,z,off=0):
    mb=MB(); pts=np.array(pts,float); d=np.gradient(pts,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; n=np.c_[-d[:,1],d[:,0]]
    mb.grid(np.stack([np.c_[pts+n*(off-w/2),np.full(len(pts),z)],np.c_[pts+n*(off+w/2),np.full(len(pts),z)]],1),m,smooth=False); return obj(mb)
def curve(*P,n=70): # Catmull-Rom
    P=[np.array(p,float) for p in P]; P=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[]
    for i in range(1,len(P)-2):
        for s in np.linspace(0,1,n//(len(P)-3),endpoint=False): a,b,c,d=P[i-1:i+3]; o.append(.5*(2*b+(c-a)*s+(2*a-5*b+4*c-d)*s*s+(3*b-a-3*c+d)*s**3))
    return np.array(o+[P[-2]])
class Path:
    def __init__(s,p): s.p=p; s.c=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; s.L=s.c[-1]
    def at(s,d): 
        x=np.interp(d,s.c,s.p[:,0]); y=np.interp(d,s.c,s.p[:,1]); q=np.interp(d+.6,s.c,s.p[:,0]),np.interp(d+.6,s.c,s.p[:,1]); q0=np.interp(d-.6,s.c,s.p[:,0]),np.interp(d-.6,s.c,s.p[:,1]); return x,y,math.atan2(q[1]-q0[1],q[0]-q0[0])
TR1=curve((-75,-62),(-40,-47),(-12,-34),(0,-14),(0,20),(0,120)); TR2=curve((-90,-60),(-48,-46),(-28,-22),(-26,4),(-16,30),(-4,60),(0,130))
RF=np.array([(x,-33.) for x in np.linspace(-170,170,40)]); RL=curve((-64,-36),(-38,-20),(-29,2),(-20,26),(-9,60),(-8,260)); RR=curve((64,-36),(38,-20),(29,2),(20,26),(9,60),(8,260))
def track(p):
    r=[pathmesh(p,.09,'steel',.07,o) for o in(-.72,.72)]+[pathmesh(p,2.4,'rubble',.035)]; return r
def show_in(objs,a,b):
    objs=objs if isinstance(objs,list) else [objs]; UPD.append(lambda t:[vis(o,a<=t<b) for o in objs])
show_in(track(TR1),5.36,6.95); show_in(track(TR2),6.95,10.05)
roads=[pathmesh(RF,17,'asphalt',.03),pathmesh(RL,11,'asphalt',.028),pathmesh(RR,11,'asphalt',.026)]
for o_ in (-8.2,-.12,.12,8.2): roads.append(pathmesh(RF,.13,'cyel' if abs(o_)<1 else 'white',.04,o_))
mb=MB(); [mb.b2((x,-33+s*4.1-.07,.035),(x+2.4,-33+s*4.1+.07,.042),'white') for x in np.arange(-150,150,6.) for s in(-1,1)]; roads.append(obj(mb)); show_in(roads,9.35,99)
def ell(a,b,m,z,h): mb=MB(); mb.lathe([(1,0),(1,h),(.0001,h)],(0,0,z),m,72,a,b,smooth=False); return obj(mb)
show_in([ell(24.5,15.5,'granite',0,.28),ell(24,15,'lawn',.02,.3)],7.15,13.55)
mb=MB(); mb.b2((-30,-23.5,0),(30,14,.10),'pave'); show_in(obj(mb),13.55,99)
mb=MB(); [mb.b2((s*13.5+s*0,-21.8,.1),(s*29,-13.5,.17),'lawn') for s in(-1,1)]; show_in(obj(mb),13.55,99)
mb=MB(); mb.b2((-90,-52,0),(90,-42.5,.14),'pave'); show_in(obj(mb),9.9,99)
# 남지(南池): 숭례문 밖 연못, 1907년 이후 매립
pond=[]; mb=MB(); mb.lathe([(1,0),(.0001,0)],(-33,-43,.03),'water',40,14,7.5); pond.append(obj(mb)); mb=MB()
for i in range(64): a=2*math.pi*i/64; mb.box((-33+14.2*math.cos(a),-43+7.7*math.sin(a),.12),(1.1,.7,.5),'stone',rz=a+1.5)
pond.append(obj(mb)); mb=MB(); fl=MB()
for i in range(230):
    a=rng.random()*6.28; r=rng.random()**.6; x,y=-33+13*r*math.cos(a),-43+6.7*r*math.sin(a)
    if math.sin(x*.7)+math.cos(y*.9)<.2: continue
    q=rng.uniform(.3,.62); mb.lathe([(q,.1),(.001,.05)],(x,y,rng.random()*.35),'leaf',9)
    if rng.random()<.22: fl.ball((x,y,.75),.16,'cpink',6,1.2)
lot=obj(mb); fl=obj(fl); show_in(pond,0,6.55)
UPD.append(lambda t:(vis(lot,t<6.55 and .5<TL.season(t)%4<2.4),vis(fl,t<6.55 and .8<TL.season(t)%4<1.9)))
# ── 건물군 ──
H50=[]
def grow(o,a,b,h,dur=.3,ruin_o=None):
    o.location.z=-h-3
    def f(t):
        k=(t-a)/dur; e=(b-t)/.16 if b<90 else 1; v=k>0 and e>0; vis(o,v)
        if v: o.location.z=-(h+3)*(1-ease(k))-(h+3)*(1-ease(e))
        if ruin_o: vis(ruin_o,b-.05<t<8.95+.35*(o.location.x%1))
    UPD.append(f)
HK=[hanok(9,5),hanok(12,5.5),hanok(7,4.5)]; HK=[m.mesh('hanok') for m in HK]; CG=[choga(7,4).mesh('choga'),choga(9,4.4).mesh('choga'),choga(5.5,3.8).mesh('choga')]
occ=[]
def free(x,y,r):
    if any((x-a)**2+(y-b)**2<(r+c)**2 for a,b,c in occ): return False
    occ.append((x,y,r)); return True
n=0
for i in range(4000):
    s=rng.choice((-1,1)); front=rng.random()<.45
    x=s*(rng.uniform(24,80) if front else rng.uniform(12,130)); y=(rng.uniform(-10,-7) if abs(x)<42 else rng.uniform(-24,-7)) if front else rng.uniform(26,210)
    if front and -wcurve(abs(x))*0+y>-6.5: continue
    if y>0 and wcurve(abs(x))+9>y: continue
    if not free(x,y,4.7 if front else 5.6): continue
    o=obj(rng.choice(HK) if (not front and rng.random()<.6) or (front and rng.random()<.25) else rng.choice(CG),(x,y,0),rz=rng.uniform(-.25,.25)+rng.choice((0,0,math.pi/2 if not front else 0)))
    grow(o,rng.uniform(.75,3.6)**1. if n%3 else rng.uniform(.6,1.3),rng.uniform(6.8,7.9),6,.2); n+=1
    if n>105: break
occ.clear(); mk=lambda m,w,h:tower(*w,h,m,rng).mesh(m)
n=0
for i in range(5000): # 근대: 벽돌·콘크리트 2~4층
    s=rng.choice((-1,1)); y=rng.choice((rng.uniform(-14,40),rng.uniform(30,230))); x=s*rng.uniform(max(42,.33*(y+75)),max(110,.8*(y+75)))
    if not free(x,y,8.5): continue
    w,d,h=rng.uniform(9,15),rng.uniform(8,12),rng.choice((7.2,10.8,10.8,14.4)); o=obj(mk('b_col',(w,d),h),(x,y,0)); ru=None
    hit=rng.random()<.72 and y<90
    if hit: ru=obj(ruin(w,d,rng),(x,y,0)); H50.append((x,y))
    grow(o,rng.uniform(6.6,7.7),(8.02+.4*rng.random()) if hit else rng.uniform(9.4,10.4),h,.25,ru); n+=1
    if n>52: break
occ.clear(); occ.extend([(x,y,5) for x,y in ()]); n=0
for i in range(5000): # 1960s
    s=rng.choice((-1,1)); y=rng.choice((rng.uniform(-14,40),rng.uniform(30,260))); x=s*rng.uniform(max(44,.32*(y+75)),max(110,.8*(y+75)))
    if not free(x,y,9.5): continue
    w,d,h=rng.uniform(10,17),rng.uniform(9,13),3.3*rng.choice((3,4,5,6,8)); o=obj(mk('b_60',(w,d),h),(x,y,0)); far=y>45 or abs(x)>75
    grow(o,rng.uniform(9.0,10.2),rng.uniform(10.3,10.95) if rng.random()<.72 else 99,h,.3); n+=1
    if n>58: break
occ.clear(); n=0
for i in range(9000): # 1970~2000s 고층
    s=rng.choice((-1,1)); y=rng.uniform(2,430); x=s*rng.uniform(max(47,.30*(y+75)),max(90,.85*(y+75)))
    if not free(x,y,16 if y<120 else 19): continue
    g=rng.random()<.55; m='b_00' if g else 'b_80'; h=rng.uniform(46,88)*(1.12 if g else .8)*(1+.0012*y); w,d=rng.uniform(17,28),rng.uniform(16,24)
    grow(obj(mk(m,(w,d),h),(x,y,0)),rng.uniform(10.75,11.25) if g else rng.uniform(10.05,10.75),99,h+16,.45); n+=1
    if n>62: break
cranes=[]
for i in range(5):
    mb=MB(); h=rng.uniform(75,105)
    for a in(-.9,.9):
        for b in(-.9,.9): mb.beam((a,b,0),(a,b,h),.18,.18,'cyel')
    for z in np.arange(0,h,2.5): mb.beam((-.9,-.9,z),(.9,-.9,z+2.5),.12,.12,'cyel'); mb.beam((.9,.9,z),(-.9,.9,z+2.5),.12,.12,'cyel')
    mb.beam((-12,0,h),(36,0,h),1.1,1.3,'cyel'); mb.beam((0,0,h+7),(34,0,h+.6),.12,.12,'cyel'); mb.beam((0,0,h),(0,0,h+7),.5,.5,'cyel'); mb.beam((24,0,h),(24,0,h-25),.08,.08,'cblk'); mb.box((-10,0,h-1),(3,1.6,2),'conc')
    y=rng.uniform(40,190); o=obj(mb,((-1)**i*(.36+.07*i)*(y+75),y,0)); a0=rng.uniform(10.0,10.4)
    def f(t,o=o,a0=a0,i=i): vis(o,a0<t<a0+.95); o.rotation_euler[2]=i+t*2.2
    UPD.append(f)
# ── 전봇대·전차선·가로등 ──
def poles(pts,off,a,b,h=8.,gap=17):
    mb=MB(); P=Path(pts); prev=None
    for d in np.arange(4,min(P.L,220),gap):
        x,y,r=P.at(d); nx,ny=-math.sin(r),math.cos(r); q=np.array((x+nx*off,y+ny*off,0.)); 
        if abs(q[0])<20 and abs(q[1])<11: prev=None; continue
        mb.cyl(q,q+(0,0,h),.13,.09,'trunk',7); c=q+(0,0,h-.6); mb.beam(c-np.array((nx,ny,0))*1.1,c+np.array((nx,ny,0))*1.1,.12,.12,'trunk'); mb.beam(q+(0,0,5.7),np.array((x,y,5.5)),.06,.06,'iron')
        if prev is not None:
            for k in(-1,0,1):
                A,B=prev+np.array((nx,ny,0))*k,c+np.array((nx,ny,0))*k; ms=(A+B)/2-(0,0,.5); mb.cyl(A,ms,.018,.018,'cblk',4); mb.cyl(ms,B,.018,.018,'cblk',4)
        prev=c
    for i in range(len(pts)-1): mb.cyl((*pts[i],5.3),(*pts[i+1],5.3),.02,.02,'cblk',4)
    show_in(obj(mb),a,b)
poles(TR1,3.2,5.38,6.95); poles(TR2,3.4,6.95,10.05)
mb=MB(); LP=[]
for s in(-1,1):
    for x in(-62,-40,-18,18,40,62): y=-33+s*9.3; mb.cyl((x,y,0),(x,y,8.6),.11,.07,'steel',8); mb.beam((x,y,8.6),(x,y-s*2.2,9.),.1,.1,'steel'); mb.box((x,y-s*2.2,8.95),(.35,.8,.14),'lamp')
show_in(obj(mb),10.2,99)
# ── 나무 ──
TD=[tree(9,rng) for _ in range(3)]; TP=[tree(9,rng,True) for _ in range(2)]
def plant(x,y,sc,pine,a,b):
    tr,lf=rng.choice(TP if pine else TD); r=rng.random()*6; o=obj(tr,(x,y,0),r,sc); l=obj(lf,(x,y,0),r,sc)
    def f(t):
        v=a<t<b; vis(o,v); s=TL.season(t)%4; k=1. if pine else float(np.interp(s,[0,.35,2.3,2.85,3.9,4],[.15,1,1,0,0,.15])); vis(l,v and k>.03); l.scale=(sc*(.6+.4*k),)*3; g=ease((t-a)/.4) if a>.1 else 1; o.scale=(sc*g,)*3
    UPD.append(f)
plant(-47,-37,1.15,False,0,6.6); plant(-21,-44.5,.75,False,0,6.5); plant(44,-41,1.2,True,0,7.0); plant(52,-37,.95,True,0,7.0)
for i in range(46):
    s=rng.choice((-1,1)); y=rng.uniform(30,330); x=s*rng.uniform(18+.2*y,60+.75*y); plant(x,y,rng.uniform(.7,1.35),rng.random()<.55,0,rng.uniform(6.7,8.2) if y<200 else 10.4)
for x in(-68,-50,-30,30,50,68): plant(x,-43.8,.62,False,10.45,99)
for x,y in((-22,8),(22,8),(-24,-17),(24,-17.5),(27.5,-15)): plant(x,y,.62,True,13.6,99)
# ── 군중 ──
KINDS={k:[person(k,rng) for _ in range(v)] for k,v in dict(yangban=5,commoner=5,woman=6,guard=2,porter=2,refugee=5,soldier=2,suit=6,mwoman=5,modern=9,wave=8).items()}
def walker(kind,a,b,x0,y0,v,axis='x',rngx=(-60,60),z=0.,face=None):
    P=rng.choice(KINDS[kind]); o=obj(P[0],scale=rng.uniform(.94,1.05)); ph=rng.random()*4; wig=rng.random()*6
    def f(t):
        s=a<=t<b; vis(o,s)
        if not s: return
        if v==0: o.location=(x0,y0,z); o.rotation_euler[2]=face; o.data=P[int(ph+t*7)%4 if kind=='wave' else 1]; return
        q=rngx[0]+(x0-rngx[0]+v*(t-a))%(rngx[1]-rngx[0])
        if axis=='x': o.location=(q,y0+.5*math.sin(q*.12+wig),z); o.rotation_euler[2]=0 if v>0 else math.pi
        else: o.location=(x0*0+y0+.25*math.sin(q*.2+wig),q,z); o.rotation_euler[2]=math.pi/2 if v>0 else -math.pi/2
        o.data=P[int(ph+abs(v)*(t-a)*1.7)%4]
    UPD.append(f)
def sp(): return rng.choice((-1,1))*rng.uniform(2.6,4.6)
def crowd(n,mix,a,b,ys,aj=.3,bj=.3,thru=0,xr=(-58,58)):
    for i in range(n):
        k=rng.choice(mix); a_,b_=a+rng.random()*aj,b-rng.random()*bj
        if i<thru: walker(k,a_,b_,rng.uniform(-45,30),rng.uniform(-2,2),sp(),'y',(-46,30))
        else: walker(k,a_,b_,rng.uniform(*xr),rng.uniform(*ys),sp(),'x',xr)
J=['yangban','yangban','commoner','commoner','woman','woman','porter']
crowd(30,['commoner','commoner','porter'],.05,1.35,(-30,-11),.4,.1,0,(-28,28))      # 축성 인부
crowd(54,J,1.15,5.6,(-34,-13),.7,.3,16)
for x in(-4.6,4.6): walker('guard',1.35,7.0,x,-10.3,0,face=-math.pi/2)
for x in(-6.2,6.2): walker('guard',1.35,5.4,x,-10.6,0,face=-math.pi/2)
crowd(34,J+['suit'],5.4,7.85,(-33,-13),.2,.2,6); crowd(24,['suit','suit','woman','commoner','mwoman'],6.9,7.95,(-32,-17),.3,.1)
crowd(34,['refugee','refugee','refugee','porter'],8.1,8.75,(-31,-19),.15,.2); crowd(12,['soldier'],7.95,8.95,(-24,-17),.1,.2)
crowd(30,['suit','woman','mwoman','commoner','mwoman'],8.75,10.1,(-29,-17),.3,.2); crowd(40,['suit','mwoman','modern','modern'],10.0,11.5,(-49,-43.6),.3,.1)
crowd(14,['modern','suit'],11.5,12.95,(-47,-43.5),.05,.1); crowd(16,['modern','suit'],13.0,13.9,(-48,-43.6),.1,.1)
for i in range(120): # 2013.5.4: 개방된 문을 향한 시민들
    s=rng.choice((-1,1)); x=s*(3.0+rng.random()**.8*20); y=rng.uniform(-22.8,-12.5); walker(rng.choice(('wave','wave','modern','mwoman','suit')),13.72+rng.random()*.45,99,x,y,0,z=.12,face=rng.choice((math.pi/2+rng.uniform(-.5,.5),)*3+(-math.pi/2+rng.uniform(-.6,.6),)))
for i in range(14): walker(rng.choice(('modern','woman','mwoman','modern')),13.95+rng.random()*.3,99,rng.uniform(-30,-8),rng.uniform(-1.8,1.8),rng.uniform(2.,3.),'y',(-22,14),.1)
for s in(-1,1):
    for k in range(5): walker('guard',13.72,99,s*2.75,-22+k*2.6,0,z=.1,face=-s*0+(0 if s<0 else math.pi))
# ── 탈것 ──
def veh(kind,a,b,path,d0,v,off=0,col=(0,0,0,1),cache={}):
    if kind not in cache: cache[kind]=car(kind)
    o=obj(cache[kind],color=(*col[:3],1))
    def f(t):
        s=a<=t<b; d=(d0+abs(v)*(t-a))%path.L; vis(o,s)
        if s: d=d if v>0 else path.L-d; x,y,r=path.at(d); o.location=(x-math.sin(r)*off,y+math.cos(r)*off,.03); o.rotation_euler[2]=r if v>0 else r+math.pi
    UPD.append(f)
XP=lambda y,a=-85,b=85:Path(np.array([(x,y) for x in np.linspace(a,b,30)],float))
for i,(y,v) in enumerate(((-17,4),(-29,-3.6),(-23,3.4))): veh('cart',1.3+.3*i,5.8+.3*i,XP(y,-60,60),20+35*i,v)
veh('palanquin',2.1,5.5,XP(-20,-50,50),10,4.); 
for dy in(-.3,.3): 
    for dx in(1.7,-1.7): walker('commoner',2.1,5.5,-40+dx,-20+dy,4.,'x',(-50,50))
P1,P2=Path(TR1),Path(TR2); veh('tram1',5.48,6.93,P1,22,34); veh('tram1',5.9,6.93,P1,128,-26)
veh('tram1',6.97,7.95,P2,18,36); veh('tram2',7.2,7.98,P2,150,-30); veh('tram2',8.8,10.02,P2,30,40); veh('tram2',9.1,10.02,P2,170,-38)
for i in range(4): veh('truck',7.92,8.95,XP(-35),12+26*i,15)
for i in range(3): veh('tank',7.92,8.7,XP(-28.5),20+30*i,-10)
PF,PL,PR=Path(RF),Path(RL),Path(RR); pal60=[(.02,.02,.025),(.35,.33,.28),(.08,.14,.2),(.3,.05,.04),(.12,.2,.13)]; pal=[(.6,.6,.6),(.02,.02,.022),(.75,.75,.74),(.2,.21,.22),(.35,.03,.03),(.05,.09,.25),(.55,.33,.05)]
def traffic(n,kinds,pals,a,b,sp,aj,near=1.):
    for i in range(n):
        lane=rng.randrange(4); k=rng.choice(kinds); c=rng.choice(pals); 
        if k=='bus': c=rng.choice(((.03,.14,.5),(.06,.35,.10),(.03,.14,.5)))
        if k=='bus60': c=rng.choice(((.5,.42,.25),(.1,.25,.35),(.45,.1,.06)))
        if i%5<3: veh(k,a+rng.random()*aj,b,PF,rng.uniform(0,340),(1 if lane<2 else -1)*sp*rng.uniform(.9,1.15),(-6.1,-2.1,2.1,6.1)[lane] if lane<2 else (-6.1,-2.1,2.1,6.1)[lane],c)
        else: veh(k,a+rng.random()*aj,b,rng.choice((PL,PR)),rng.uniform(0,300),sp*rng.uniform(.8,1.)*(1 if i%2 else -1),2.4 if i%2==0 else -2.4,c)
traffic(16,['sedan60','sedan60','bus60'],pal60,9.4,10.7,26,.5); traffic(38,['sedan','sedan','sedan','bus'],pal,10.35,11.5,30,.6); traffic(20,['sedan'],pal,13.0,99,24,.4)
for i in range(46): walker(rng.choice(('modern','suit','mwoman')),11.6+rng.random()*.5,12.97,rng.choice((-1,1))*rng.uniform(4,30),rng.uniform(-47.5,-43.2),0,z=.14,face=math.pi/2+rng.uniform(-.3,.3))
FT=[(-19,-22.5,.95),(-9.,-25.5,1.3),(10.5,-25.,1.8),(21,-21.5,2.2)]
for x,y,r in FT: o=obj(car('fire') if 0 else (geo.car('fire')),(x,y,.04),r,color=(.5,.015,.01,1)); show_in(o,11.68,12.98)
# ── 비계 ──
def scaffold(m,x,y,z0,z1,th=.1):
    ob=[]; hs=np.arange(z0,z1,2.0)
    for i,z in enumerate(hs):
        mb=MB(); z2=min(z+2,z1)
        for s in(-1,1):
            X=np.linspace(-x,x,14); Y=np.linspace(-y,y,8)
            for q in X: mb.beam((q,s*y,z),(q,s*y,z2),th,th,m)
            for q in Y: mb.beam((s*x,q,z),(s*x,q,z2),th,th,m)
            mb.beam((-x,s*y,z2),(x,s*y,z2),th,th,m); mb.beam((s*x,-y,z2),(s*x,y,z2),th,th,m); mb.b2((-x,s*y-.4,z2-.04),(x,s*y+.4,z2+.03),'newwood')
            for j in range(0,13,3): mb.beam((X[j],s*y,z),(X[j+1],s*y,z2),th*.8,th*.8,m)
        ob.append((obj(mb),i/len(hs)))
    return ob
SC=scaffold('wood',17.7,10.,0,22),scaffold('steel',18.2,11.,0,26,.09)
def sc_up(t):
    a=max(window(.55,1.12,t,.18),window(2.78,3.22,t,.1),window(3.62,3.9,t,.08),window(9.08,9.72,t,.12)); b=window(13.02,13.52,t,.09)
    for S_,k in((SC[0],a),(SC[1],b)): [vis(o,k>q+.02) for o,q in S_]
UPD.append(sc_up)
# ── 연기·불·물 카드 ──
me=MB(); me.add([(-.5,0,0),(.5,0,0),(.5,0,1),(-.5,0,1)],[(0,1,2,3)],'flame',[(0,0),(1,0),(1,1),(0,1)]); FM=me.mesh('fl'); me=MB(); me.add([(-.5,0,0),(.5,0,0),(.5,0,1),(-.5,0,1)],[(0,1,2,3)],'smoke',[(0,0),(1,0),(1,1),(0,1)]); SM=me.mesh('sm')
fire_k=keys((11.45,0),(11.6,.25),(11.85,.75),(12.05,1),(12.4,1),(12.6,.55),(12.8,.15),(12.95,0)); ztop=keys((11.5,16.5),(11.9,19.),(12.1,20.),(12.5,11.),(13,9.))
FL=[]
for i in range(64): FL.append((obj(FM),rng.uniform(-13,13),rng.choice((-7.8,-6.2,-3.2,0,2)),rng.random(),rng.uniform(.7,1.3)))
def flames(t):
    k=fire_k(t)
    for o,x,y,r,s in FL:
        on=k>r*.85+.02 and abs(x)<4+12*k; vis(o,on)
        if on:
            q=min(1,(k-r*.85)*4); zb=ztop(t)-(.42*abs(x)*.5 if t<12.1 else 0)-(4. if y<-5 and t<12.2 else 1.); h=(3.+6.5*k*s)*(.55+.45*q); o.location=(x,y,zb); o.scale=(h*.72,1,h); o.color=(1,1,1,q)
UPD.append(flames)
SK=[]
for i in range(34): SK.append((obj(SM),rng.uniform(-11,11),rng.uniform(-3,6),rng.random(),rng.uniform(.8,1.3)))
def smoke(t):
    k=max(fire_k(t),.45*window(12.6,12.95,t,.08)); T=t*1.35
    for o,x,y,r,s in SK:
        a=(T+r)%1; on=k>.03 and t>11.5; vis(o,on)
        if on: sz=(7+20*a)*s; o.location=(x*(.5+.8*a)+a*9,y+a*5,ztop(t)-3+a*27); o.scale=(sz,1,sz); c=np.array((.30,.13,.05))*(1-a)*k*1.3+np.array((.05,.045,.045)); o.color=(*c,min(1,a*6)*(1-a)**.7*min(1,k*1.5)*.95)
UPD.append(smoke)
WS=[]
src=[(x,y) for x,y in H50 if abs(x)<110][:9]+[(-26,14),(30,18)]
for i in range(66): x,y=src[i%len(src)]; WS.append((obj(SM),x+rng.uniform(-3,3),y,rng.random(),rng.uniform(.8,1.3)))
def warsmoke(t):
    k=window(8.0,8.62,t,.12); T=t*1.1
    for o,x,y,r,s in WS:
        a=(T+r)%1; vis(o,k>.02)
        if k>.02: sz=(6+24*a)*s; d=.10+.35*max(0,math.sin(2*math.pi*(TL.day(t)-.25))); o.location=(x+a*14,y+a*4,-2+a*46); o.scale=(sz,1,sz); c=np.array((.45,.17,.05))*(1-a)**3*1.2+np.array((.5,.46,.42))*d; o.color=(*c,min(1,a*8)*(1-a)*k*.9)
UPD.append(warsmoke)
WF=[(obj(FM),x+rng.uniform(-4,4),y-3,rng.random()) for x,y in src for _ in range(2)]
def warfire(t):
    k=window(8.0,8.55,t,.1)
    for o,x,y,r in WF: vis(o,k>.05+.3*r); o.location=(x,y,0); h=(3+4*r)*k+.1; o.scale=(h*.8,1,h); o.color=(1,1,1,k)
UPD.append(warfire)
JET=[]
for x,y,r in FT:
    for q in range(34): JET.append((obj(SM),x,y,q/34.,rng.random()))
def jets(t):
    k=window(11.8,12.75,t,.06)
    for i,(o,x,y,q,r) in enumerate(JET):
        a=(q+t*1.7)%1; vis(o,k>.1); tx=x*.45; p=(x+(tx-x)*a,y+(-4-y)*a,3.2+a*(15+4*r*0)+26*a*(1-a)*.55); sz=1.5+3.8*a; o.location=(p[0],p[1],p[2]-sz/2); o.scale=(sz,1,sz); o.color=(.55,.45,.40,.30*k*(1-.45*a))
UPD.append(jets)
# ── 조명 ──
def light(typ,loc,col,size=1.,**kw):
    l=bpy.data.lights.new('l',typ); l.color=col; o=bpy.data.objects.new('l',l); S.collection.objects.link(o); o.location=loc
    if typ in('POINT','SPOT'): l.shadow_soft_size=size
    for k,v in kw.items(): setattr(l,k,v)
    return o
sun=light('SUN',(0,0,50),(1,1,1)); sun.data.angle=.012
FLt=[light('POINT',(x,y,18),(1.,.36,.09),1.6) for x,y in((-8,-11),(0,-12),(8,-11),(0,2))]
LAN=[light('POINT',(x,-10.4,3.3),(1.,.55,.22),.25) for x in(-3.8,3.8)]+[light('POINT',(0,0,4.6),(1.,.5,.2),.3)]
UPL=[]
for x,y,tx,tz in((-20,-22,-10,12),(-7,-23,-3,14),(7,-23,3,14),(20,-22,10,12),(-12,-24,-6,19),(12,-24,6,19)):
    o=light('SPOT',(x,y,.6),(1.,.70,.40),.3,spot_size=1.35,spot_blend=.8); o.rotation_euler=(Vector((tx,-4,tz))-o.location).to_track_quat('-Z','Y').to_euler(); UPL.append(o)
INN=[light('POINT',(x,0,z),(1.,.6,.3),.5) for x in(-7,0,7) for z in(10.9,)]
SLt=[light('POINT',(x,-33+s*7,8.5),(1.,.66,.34),.4) for s in(-1,1) for x in(-40,-14,14,40)]
FLASH=light('POINT',(40,40,30),(1.,.7,.4),3.)
cam=bpy.data.cameras.new('c'); camo=bpy.data.objects.new('c',cam); S.collection.objects.link(camo); S.camera=camo; cam.clip_end=9000
GR=[(0,(.115,.17,.045)),(1,(.055,.125,.022)),(2,(.23,.17,.055)),(3,(.17,.13,.075)),(4,(.115,.17,.045))]; LF=[(0,(.19,.22,.07)),(.35,(.10,.18,.035)),(1,(.045,.11,.018)),(1.7,(.09,.12,.02)),(2.05,(.48,.17,.03)),(2.6,(.40,.10,.025)),(3,(.13,.10,.07)),(4,(.19,.22,.07))]
def lerpc(tab,x): a=np.array([[k,*c] for k,c in tab]); return np.array([np.interp(x,a[:,0],a[:,i]) for i in(1,2,3)])
WARM=keys((0,0),(7.5,0),(8,1),(8.6,.7),(8.9,0),(15,0)); STORM=keys((0,.1),(1.5,.12),(3.8,.1),(4.2,.30),(4.6,.14),(7.4,.16),(8.,.34),(8.6,.22),(9.2,.1),(11.4,.2),(13,.2),(13.6,.10),(15,.10))
def sky(t):
    d=TL.day(t)%1; el=math.sin(2*math.pi*(d-.25)); az=2*math.pi*(d-.25); warm=WARM(t)
    E=[(-1,((.006,.010,.028),(.022,.032,.062),(.03,.04,.07))),(-.28,((.010,.018,.055),(.05,.06,.12),(.12,.08,.10))),(-.05,((.05,.09,.22),(.38,.27,.27),(1.1,.42,.16))),(.12,((.13,.24,.48),(.72,.55,.42),(1.5,.80,.36))),(.4,((.14,.30,.62),(.44,.58,.76),(.80,.76,.68))),(1,((.13,.31,.68),(.42,.60,.82),(.55,.68,.82)))]
    f=lambda j:np.array([np.interp(el,[e[0] for e in E],[e[1][j][i] for e in E]) for i in range(3)])
    zen,hor,glow=f(0),f(1),f(2); 
    urban=smooth(9.8,11.2,t)*max(0,min(1,-el*4)); hor=hor+np.array((.10,.065,.04))*urban; zen=zen+np.array((.012,.010,.012))*urban
    if warm: g=np.array((.5,.42,.33))*(.12+.55*max(0,el)); hor=hor*(1-.7*warm)+g*.7*warm; zen=zen*(1-.6*warm)+g*.45*warm
    fk=fire_k(t); hor=hor+np.array((.10,.03,.008))*fk; light_=max(0,min(1,(el+.12)/.4))
    cl=hor*.55+glow*.55+np.array((.25,.25,.25))*light_; cd=zen*.4+hor*.45
    setworld(zen=zen,hor=hor,glow=glow,cl=cl,cd=cd,cov=STORM(t)+.08,off=t*.55,star=2.2*max(0,min(1,-el*3-.15))*(1-smooth(9.8,10.8,t)*.8)*(1-warm),side=1. if math.cos(az)>0 else -1.)
    dayl=max(0,min(1,(el+.03)/.25)); nightl=max(0,min(1,(-el-.05)/.2))
    if dayl>0: v=Vector((math.cos(az)*.95,-.42-.55*max(0,el),max(.05,el*.85+.03))); sun.data.energy=4.6*dayl*(1-.62*warm)*(1-.6*TL.snow(t))*.92; c=np.array((1.,.47,.18))*(1-min(1,max(0,el)/.45))+np.array((1.,.93,.83))*min(1,max(0,el)/.45)
    else: v=Vector((-.45,-.75,.8)); sun.data.energy=.62*nightl; c=np.array((.55,.70,1.))
    sun.data.color=tuple(c); sun.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    ys=TL.season(t)%4; haze=keys((0,3200),(1.5,6500),(4.2,2800),(5,6500),(7.4,4500),(8.,600),(8.5,800),(9.,4000),(10.5,2600),(12,2000),(13.7,4500),(15,6500))(t)
    setenv(snow=TL.snow(t),haze=haze,hazecol=(*(hor*.85+glow*.08),1),night=nightl,grass=(*lerpc(GR,ys),1),leaf=(*lerpc(LF,ys),1),pave=smooth(8.9,10.3,t),time=t,heat=min(1,fk*1.4) if t<12.9 else 0)
    fl=lambda s:1+.3*math.sin(t*61+s*3)+.2*math.sin(t*97+s)
    for i,o in enumerate(FLt): o.data.energy=6500*fk*fl(i); o.location.z=ztop(t)+1.5-(3 if t<12 else 0)
    for i,o in enumerate(LAN): o.data.energy=(170 if i<2 else 230)*nightl*(1.<t<7.7)*fl(i)
    up=nightl*max(window(9.9,11.55,t,.1),0)+0*t; [setattr(o.data,'energy',2600*up) for o in UPL]; [setattr(o.data,'energy',420*max(up,.8*nightl*(1.4<t<7.6)*.5)) for o in INN]
    gold=smooth(13.7,14.3,t)*0; [setattr(o.data,'energy',1500*nightl*(t>10.2)) for o in SLt]
    q=window(7.98,8.5,t,.02); s=int(t*24); h=(s*7919)%13; FLASH.data.energy=9e4*q*(1 if h<3 else 0); FLASH.location=((-1)**(s//3)*45,20+(s*37)%60,14)
    S.view_settings.exposure=keys((0,.5),(1,.1),(2.35,1.),(2.8,0),(4,.7),(4.4,.0),(4.9,0),(6.15,1.),(6.5,-.05),(7.9,.5),(8.4,.1),(8.8,0),(10.05,.65),(10.4,0),(11.,.6),(11.25,.05),(11.5,.35),(12,-.05),(12.9,.4),(13.3,.1),(15,.2))(t)
UPD.append(sky)
CX=keys((0,-15),(3,-9),(6,-2),(9,5),(11.4,9),(12.6,6),(13.6,2),(15,0)); CD=keys((0,70),(1.5,74),(5.4,76),(8,72),(10,76),(11.3,79),(12.2,66),(13,68),(15,74)); CZ=keys((0,3.4),(2,6),(5.5,8),(8,5),(10.5,9),(12,5),(13.6,5.5),(15,9.5))
def sm(f,t,w=.7): return sum(f(min(15,max(0,t+(i-6)*w/6)))*(7-abs(i-6)) for i in range(13))/49.
def camera(t):
    x,d,z=sm(CX,t),sm(CD,t),sm(CZ,t); camo.location=(x,-math.sqrt(d*d-x*x),z); k=smooth(7.95,8.05,t)*(1-smooth(8.4,8.6,t))+.5*window(12.05,12.5,t,.05)
    j=(math.sin(t*83)*.10*k,0,math.sin(t*71+1)*.12*k); tgt=Vector((0,-3,10.6)); camo.rotation_euler=(tgt+Vector(j)-camo.location).to_track_quat('-Z','Y').to_euler(); cam.lens=35.
UPD.append(camera)
# ── 렌더 ──
S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.06; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_prefilter='FAST'
c.max_bounces=3; c.diffuse_bounces=2; c.glossy_bounces=1; c.transparent_max_bounces=72; c.transmission_bounces=1; c.sample_clamp_indirect=4; c.caustics_reflective=c.caustics_refractive=False; c.use_light_tree=True; c.seed=1
S.render.use_persistent_data=True; S.render.resolution_x=WW; S.render.resolution_y=HH; S.render.film_transparent=False; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - High Contrast'
S.render.image_settings.file_format='PNG'; S.render.image_settings.compression=30
exec(os.environ.get('TWEAK',''))
print('built',len(S.objects),'objects',round(time.time()-T0,1),'s',flush=True)
for f in range(F0,F1,STEP):
    if os.environ.get("ONLY") and str(f) not in os.environ["ONLY"].split(","): continue
    p=f'{out}/{f:04d}.png'
    if os.path.exists(p): continue
    t=TL.at(f); t1=time.time(); [u(t) for u in UPD]; UT=round(time.time()-t1,2); S.render.filepath=p; bpy.ops.render.render(write_still=True); print('FRAME',f,round(time.time()-t1,1),'upd',UT,'s',flush=True)
