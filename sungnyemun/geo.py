"""메시 빌더와 모델 생성기 (숭례문, 성곽, 건물, 사람, 탈것, 나무)."""
import bpy, math, numpy as np, random
from nodes import M
R = random.Random(1398)
class MB:
    def __init__(s): s.v=[]; s.f=[]; s.m=[]; s.uv=[]; s.mats=[]; s.n=0; s.sm=[]
    def mi(s,k):
        if k not in s.mats: s.mats.append(k)
        return s.mats.index(k)
    def add(s,v,f,mat,uv=None,smooth=False):
        s.v.append(np.asarray(v,float)); i=s.mi(mat)
        for q in f: s.f.append(tuple(a+s.n for a in q)); s.m.append(i); s.sm.append(smooth); s.uv.extend([(uv[a] if uv is not None else (0,0)) for a in q])
        s.n+=len(v)
    BF=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    def box(s,c,d,mat,rz=0,taper=1.):
        x,y,z=[a/2 for a in d]; t=taper
        v=np.array([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x*t,-y*t,z),(x*t,-y*t,z),(x*t,y*t,z),(-x*t,y*t,z)])
        if rz: cs,sn=math.cos(rz),math.sin(rz); v=np.c_[v[:,0]*cs-v[:,1]*sn,v[:,0]*sn+v[:,1]*cs,v[:,2]]
        s.add(v+np.array(c),s.BF,mat)
    def b2(s,a,b,mat): a,b=np.array(a,float),np.array(b,float); s.box((a+b)/2,np.abs(b-a),mat)
    def beam(s,p0,p1,w,h,mat):
        p0,p1=np.array(p0,float),np.array(p1,float); d=p1-p0; d/=np.linalg.norm(d)+1e-9
        up=np.array((0,0,1.)) if abs(d[2])<.95 else np.array((0,1.,0)); r=np.cross(d,up); r/=np.linalg.norm(r); u=np.cross(r,d)
        v=[p+a*r*w/2+b*u*h/2 for p in (p0,p1) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        s.add(v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],mat)
    def cyl(s,p0,p1,r0,r1,mat,n=10,smooth=True):
        p0,p1=np.array(p0,float),np.array(p1,float); d=p1-p0; d/=np.linalg.norm(d)+1e-9
        up=np.array((0,0,1.)) if abs(d[2])<.95 else np.array((0,1.,0)); a=np.cross(d,up); a/=np.linalg.norm(a); b=np.cross(d,a)
        th=np.arange(n)*2*math.pi/n; ring=np.cos(th)[:,None]*a+np.sin(th)[:,None]*b
        s.add(np.r_[p0+ring*r0,p1+ring*r1],[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],mat,smooth=smooth)
        s.add(np.r_[p0+ring*r0],[tuple(range(n))],mat); s.add(np.r_[p1+ring*r1],[tuple(range(n))[::-1]],mat)
    def lathe(s,prof,c,mat,n=12,sx=1,sy=1,fold=0.,smooth=True):
        th=np.arange(n)*2*math.pi/n; V=[]
        for j,(r,z) in enumerate(prof):
            rr=r*(1+fold*np.cos(th*(n//2))*(1-j/len(prof))); V.append(np.c_[c[0]+rr*np.cos(th)*sx,c[1]+rr*np.sin(th)*sy,np.full(n,c[2]+z)])
        F=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(n)]
        s.add(np.concatenate(V),F,mat,smooth=smooth); 
    def ball(s,c,r,mat,n=10,sz=1.): s.lathe([(r*math.sin(a)+1e-4,-r*sz*math.cos(a)) for a in np.linspace(0,math.pi,n//2+2)],c,mat,n)
    def grid(s,P,mat,UV=None,smooth=True,flip=False):
        a,b=P.shape[:2]; F=[(i*b+j,i*b+j+1,(i+1)*b+j+1,(i+1)*b+j) for i in range(a-1) for j in range(b-1)]
        if flip: F=[q[::-1] for q in F]
        s.add(P.reshape(-1,3),F,mat,None if UV is None else UV.reshape(-1,2),smooth)
    def mesh(s,name='m'):
        me=bpy.data.meshes.new(name); me.from_pydata(np.concatenate(s.v).tolist(),[],s.f)
        for k in s.mats: me.materials.append(M[k])
        me.polygons.foreach_set('material_index',s.m); me.polygons.foreach_set('use_smooth',s.sm)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(s.uv,'f').ravel()); me.update(); return me
def obj(me,loc=(0,0,0),rz=0,scale=1,color=(0,0,0,1),coll=[None]):
    if isinstance(me,MB): me=me.mesh()
    o=bpy.data.objects.new(me.name,me); o.location=loc; o.rotation_euler=(0,0,rz); o.scale=(scale,)*3 if not hasattr(scale,'__len__') else scale; o.color=color
    bpy.context.scene.collection.objects.link(o); return o

# ───────────────────────── 숭례문
BW,BD,BH=33.4,17.0,8.0; AR,AS=2.75,3.2     # 육축 너비/깊이/높이, 홍예 반지름/기둥높이
def arch_half(z): return AR if z<=AS else (math.sqrt(max(0,AR**2-(z-AS)**2)) if z<AS+AR else 0)
class Roof:
    """우진각지붕: 처마(A,B,z0) → 안쪽(A2,B2,z1). 처마 앙곡/안허리곡 포함"""
    def __init__(s,A,B,z0,A2,B2,z1,lift=1.25,out=.55): s.A,s.B,s.z0,s.A2,s.B2,s.z1,s.lift,s.out=A,B,z0,A2,B2,z1,lift,out
    def pt(s,side,u,t,dz=0.):
        """side 0앞 1오른 2뒤 3왼 ; u: 처마 방향 실좌표 ; t:0..1 (그 열의 최대치까지)"""
        L,L2=(s.A,s.A2) if side%2==0 else (s.B,s.B2)
        smax=np.where(np.abs(u)<=L2,1.,(L-np.abs(u))/(L-L2+1e-9)); q=smax*t
        w=L-(L-L2)*q; n=np.abs(u)/np.maximum(w,1e-6); n=np.minimum(n,1)
        D,D2=(s.B,s.B2) if side%2==0 else (s.A,s.A2)
        o=s.out*n**3*(1-q); along=u+np.sign(u)*o; dep=D-(D-D2)*q+o
        z=s.z0+(s.z1-s.z0)*(.68*q+.32*q*q)+s.lift*n**3.2*(1-q)**2+dz
        X={0:(along,-dep),1:(dep,along),2:(-along,dep),3:(-dep,-along)}[side]
        return np.stack([X[0],X[1],z],-1)
    def tiles(s,side,u0,u1,t0,t1,pitch=.37):
        mb=MB(); k=max(1,round((u1-u0)/pitch)); nu=k*6+1; nt=max(3,int((t1-t0)*12)); u=np.linspace(u0,u1,nu); t=np.linspace(t0,t1,nt)
        U,T=np.meshgrid(u,t,indexing='ij'); ph=((np.arange(nu)%6)/6.)[:,None]; bump=np.where(np.abs(ph-.5)<.3,.15*np.sqrt(np.clip(1-((ph-.5)/.3)**2,0,1)),0)
        P=s.pt(side,U,T,dz=.16+bump); L=s.A if side%2==0 else s.B
        UV=np.stack([U/pitch,T*22*np.minimum(1,(L-np.abs(U))/3)],-1); mb.grid(P,'tile',UV)
        if t0==0: # 막새: 처마 끝 와당
            for i in range(k):
                p=s.pt(side,np.array(u0+(i+.5)*pitch),np.array(0.),dz=.17); d=[(0,-1),(1,0),(0,1),(-1,0)][side]
                mb.cyl(p,p+np.array((d[0]*.06,d[1]*.06,0)),.10,.10,'tile',8)
        return mb
    def under(s,side,u0,u1):
        mb=MB(); u=np.linspace(u0,u1,max(3,int((u1-u0)*2))); t=np.linspace(0,1,10); U,T=np.meshgrid(u,t,indexing='ij'); mb.grid(s.pt(side,U,T),'board',flip=True); return mb
    def rafters(s,side,u0,u1,over):
        mb=MB(); p=.42; n=int((u1-u0)/p); D=(s.B if side%2==0 else s.A); L=(s.A if side%2==0 else s.B); L2=(s.A2 if side%2==0 else s.B2); span=(s.B-s.B2) if side%2==0 else (s.A-s.A2)
        for i in range(n):
            u=u0+(i+.5)*(u1-u0)/n
            sm=min(1,(L-abs(u))/(L-L2+1e-9)) if abs(u)>L2 else 1
            def at(d,dz): return s.pt(side,np.array(u),np.array(min(1,d/span/max(sm,1e-3))),dz)
            a,b=at(0.05,-.10),at(1.5,-.14); mb.beam(a,b,.13,.13,'green'); 
            e=(a-b)/np.linalg.norm(a-b); mb.beam(a,a+e*.03,.13,.13,'cream')
            a,b=at(1.05,-.30),at(over+.8,-.34); mb.cyl(a,b,.095,.095,'green',7); e=(a-b)/np.linalg.norm(a-b); mb.cyl(a,a+e*.03,.095,.095,'orange',7)
        u=np.linspace(u0,u1,8)
        for i in range(7): mb.beam(s.pt(side,np.array(u[i]),np.array(0.),-.0),s.pt(side,np.array(u[i+1]),np.array(0.),-.0),.12,.16,'red')
        return mb
def ridge(pts,w,h,mat='plaster',cap=True):
    mb=MB()
    for a,b in zip(pts[:-1],pts[1:]):
        a,b=np.array(a),np.array(b); d=(b-a)*.02; mb.beam(a-d,b+d,w,h,mat)
        if cap: z=np.array((0,0,h/2+.05)); mb.beam(a-d+z,b+d+z,w*1.25,.12,'tile')
    return mb
def gate():
    """returns [(obj, level, kind, b, center)]  b=건립 순서 0..1"""
    out=[]
    def put(mb,lv,kind,b,c): out.append(dict(o=obj(mb),lv=lv,kind=kind,b=b,c=c,r=R.random()))
    # 육축: 무사석 한 켜씩
    nc=11; ch=BH/nc
    for i in range(nc):
        z0,z1=i*ch,(i+1)*ch; inset=.055*(i); hx,hy=BW/2+.6-inset,BD/2+.5-inset
        segs={}
        for face in range(4):
            H=hx if face%2==0 else hy; x=-H+(0 if i%2 else -.0); first=True
            while x<H-.05:
                w=min(R.uniform(.95,1.75)*(.5 if (first and i%2) else 1),H-x); first=False
                if H-x-w<.5: w=H-x
                a,b=x,x+w; x+=w; ah=arch_half((z0+z1)/2) if z0<AS+AR else 0
                parts=[(a,b)]
                if face%2==0 and ah>0: parts=[(a,min(b,-ah-.1)),(max(a,ah+.1),b)]
                for a_,b_ in parts:
                    if b_-a_<.12: continue
                    j=R.uniform(-.03,.03); g=.018
                    if face==0: lo,hi=(a_+g,-hy+j,z0+g),(b_-g,-hy+1.2,z1-g)
                    if face==2: lo,hi=(a_+g,hy-1.2,z0+g),(b_-g,hy+j,z1-g)
                    if face==1: lo,hi=(hx-1.2,a_+g,z0+g),(hx+j,b_-g,z1-g)
                    if face==3: lo,hi=(-hx-j,a_+g,z0+g),(-hx+1.2,b_-g,z1-g)
                    k=(face,int((a_+H)//7)); segs.setdefault(k,MB()).b2(lo,hi,'stone')
        for (f,k),mb in segs.items(): put(mb,'base','stone',.02+.30*(i+R.random()*.9)/nc,(0,0,z0))
        mb=MB(); q=arch_half(z0)+.25 if z0<AS+AR else 0
        for s in (-1,1): mb.b2((s*max(q,0),-hy+.35,z0),(s*(hx-.35),hy-.35,z1+.004),'iron')
        put(mb,'base','core',.02+.30*(i+.95)/nc,(0,0,z0))
    # 홍예석 + 홍예 안쪽
    for y0,y1 in ((-BD/2-.56,-BD/2+1.4),(BD/2-1.4,BD/2+.56)):
        for s in (-1,1):
            for k in range(3): 
                mb=MB(); mb.b2((s*AR,y0,k*AS/3+.02),(s*(AR+.95),y1,(k+1)*AS/3-.02),'newstone' if 0 else 'stone'); put(mb,'base','stone',.06+.04*k,(0,0,0))
        nv=13
        for k in range(nv):
            a0,a1=math.pi*k/nv+.008,math.pi*(k+1)/nv-.008; mb=MB(); r0,r1=AR,AR+.98
            v=[(r*math.cos(a),y,AS+r*math.sin(a)) for y in (y0,y1) for r,a in ((r0,a0),(r1,a0),(r1,a1),(r0,a1))]
            mb.add(v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],'stone'); put(mb,'base','stone',.17+.10*(1-abs(k-6)/6.),(0,0,0))
    mb=MB(); th=np.linspace(0,math.pi,17); pr=[(AR+.06,0)]+[((AR+.06)*math.cos(a),AS+(AR+.06)*math.sin(a)) for a in th]+[(-AR-.06,0)]
    P=np.array([[(x,y,z) for y in np.linspace(-BD/2+1.2,BD/2-1.2,8)] for x,z in pr]); mb.grid(P,'stone',smooth=False); put(mb,'base','core',.28,(0,0,0))
    for s in (-1,1): # 철엽 문짝 (열린 상태)
        mb=MB(); mb.b2((s*2.60,1.2,.1),(s*2.42,3.9,5.0),'iron')
        for zz in np.arange(.5,4.9,.4): mb.b2((s*2.40,1.25,zz),(s*2.43,3.85,zz+.05),'lead')
        put(mb,'base','door',.36,(0,0,0))
    # 여장(총안 있는 낮은 담)
    for f in range(4):
        H=(BW if f%2==0 else BD)/2; n=9 if f%2==0 else 5
        for i in range(n):
            a,b=-H+2*H*i/n+.03,-H+2*H*(i+1)/n-.03; mb=MB(); D=(BD if f%2==0 else BW)/2-.35; s=-1 if f in(0,3) else 1
            for (p,q,z0,z1,m) in ((a,b,BH,BH+.45,'granite'),(a,(a+b)/2-.15,BH+.45,BH+.85,'granite'),((a+b)/2+.15,b,BH+.45,BH+.85,'granite'),(a,b,BH+.85,BH+1.15,'granite')):
                lo,hi=((p,s*D-.3,z0),(q,s*D+.3,z1)) if f%2==0 else ((s*D-.3,p,z0),(s*D+.3,q,z1)); mb.b2(lo,hi,m)
            c=((a+b)/2,s*D,BH+1.22) if f%2==0 else (s*D,(a+b)/2,BH+1.22); L=b-a+.05; mb.box(c,(L,.8,.16) if f%2==0 else (.8,L,.16),'tile',taper=.85); put(mb,'base','parapet',.34+.03*R.random(),c)
    # 문루
    bx=np.cumsum([-12.4,4.7,4.7,6.0,4.7,4.7]); by=np.array([-4.8,0,4.8]); ux=bx*.945; uy=by*.88
    def storey(lv,X,Y,z0,zc,zb,b0,wall):
        for x in X:
            for y in Y:
                if lv=='up' and y==0 and abs(x)<11: continue
                mb=MB(); mb.cyl((x,y,z0),(x,y,zc),.31,.27,'red',14); mb.cyl((x,y,z0-.15),(x,y,z0+.12),.45,.42,'granite',10); mb.cyl((x,y,zc-.75),(x,y,zc-.55),.29,.29,'cream',14); mb.cyl((x,y,zc-.55),(x,y,zc),.285,.285,'green',14)
                put(mb,lv,'col',b0+.05*R.random(),(x,y,(z0+zc)/2))
        def span(p,q,side,c):
            p,q=np.array(p,float),np.array(q,float); L=np.linalg.norm(q-p); d=(q-p)/L; nrm=np.array([(0,-1),(1,0),(0,1),(-1,0)][side]+(0,)) if 0 else np.array({0:(0,-1,0),1:(1,0,0),2:(0,1,0),3:(-1,0,0)}[side],float)
            mb=MB(); zt=np.array((0,0,1.))
            for h,z,w in ((.46,zc-.28,.30),(.22,zc+.08,.52)):
                segs=[(0,.03,'orange'),(.03,.055,'cream'),(.055,.09,'blue'),(.09,.13,'orange'),(.13,.15,'cream'),(.15,.19,'dgreen')]; e=[(1-b,1-a,m) for a,b,m in segs]
                for a,b,m in segs+[(.19,.81,'green')]+e: mb.beam(p+d*L*a+zt*z,p+d*L*b+zt*z,w,h,m)
                mb.beam(p+d*L*.19+zt*(z+h*.32)+nrm*(w/2+.004),p+d*L*.81+zt*(z+h*.32)+nrm*(w/2+.004),.01,.035,'cream')
                mb.beam(p+d*L*.19+zt*(z-h*.32)+nrm*(w/2+.004),p+d*L*.81+zt*(z-h*.32)+nrm*(w/2+.004),.01,.035,'orange')
            put(mb,lv,'beam',b0+.07+.02*R.random(),c)
            if wall: # 상층 판문
                mb=MB(); n=max(2,round(L/1.25))
                mb.beam(p+zt*(z0+.35),q+zt*(z0+.35),.2,.7,'redboard')
                for i in range(n):
                    a,b=p+d*(L*i/n+.05),p+d*(L*(i+1)/n-.05); zm=(z0+.75+zc-.55)/2; mb.beam(a+zt*zm,b+zt*zm,.08,zc-.55-z0-.75,'redboard')
                    for zz in (z0+.8,zc-.6): mb.beam(a+zt*zz+nrm*.06,b+zt*zz+nrm*.06,.06,.1,'red')
                    cc=(a+b)/2+nrm*.06; mb.beam(cc+zt*(zm-.22),cc+zt*(zm+.22),.42,.04,'dark') if 0 else mb.cyl(cc+zt*zm-nrm*.02,cc+zt*zm+nrm*.02,.2,.2,'dark',12)
                    mb.beam(a+zt*zm+nrm*.03,a+zt*zm+nrm*.031+zt*.01,.08,.1,'red')
                put(mb,lv,'wall',b0+.10+.02*R.random(),c)
            # 다포 공포
            mb=MB(); n=max(1,round(L/1.45)); H=(zb-zc-.2)/3
            mb.beam(p+zt*(zc+.2+H*1.5),q+zt*(zc+.2+H*1.5),.08,H*3,'ochre')
            for i in range(n+1):
                o=p+d*L*i/n
                for k in range(3):
                    z=zc+.2+H*(k+.5); ln=.55+.42*k; c1=('dgreen','green','dgreen')[k]
                    mb.beam(o+zt*z-nrm*.2,o+zt*(z-.03)+nrm*ln,.13,H*.62,c1); mb.beam(o+zt*(z-.03)+nrm*ln,o+zt*(z+.07)+nrm*(ln+.22),.12,H*.42,'cream'); mb.beam(o+zt*(z+.07)+nrm*(ln+.22),o+zt*(z+.10)+nrm*(ln+.26),.12,H*.42,'orange')
                    for r in range(k+1):
                        off=nrm*(.0+.42*r); w=.52-.06*r; mb.beam(o+off-d*w+zt*z,o+off+d*w+zt*z,.12,H*.42,('green','blue','green')[(k+r)%3])
                        for s in (-1,0,1): mb.box(o+off+d*w*.86*s+zt*(z+H*.36),(.2,.2,H*.26),'orange' if (k+r)%2 else 'cream')
            mb.beam(p+nrm*1.25+zt*(zb-.05),q+nrm*1.25+zt*(zb-.05),.2,.24,'green'); put(mb,lv,'brk',b0+.13+.04*R.random(),c)
        for i in range(len(X)-1):
            cx=(X[i]+X[i+1])/2; span((X[i],Y[0],0),(X[i+1],Y[0],0),0,(cx,Y[0],zc)); span((X[i+1],Y[-1],0),(X[i],Y[-1],0),2,(cx,Y[-1],zc))
        for i in range(2): cy=(Y[i]+Y[i+1])/2; span((X[-1],Y[i],0),(X[-1],Y[i+1],0),1,(X[-1],cy,zc)); span((X[0],Y[i+1],0),(X[0],Y[i],0),3,(X[0],cy,zc))
    storey('low',bx,by,BH+.15,BH+3.65,BH+4.75,.38,False)
    mb=MB(); mb.b2((-15.5,-7,BH),(15.5,7,BH+.12),'pave'); mb.b2((-11.6,-4.1,BH+3.7),(11.6,4.1,BH+3.8),'board'); put(mb,'low','floor',.36,(0,0,0))
    zu=BH+7.45; r1=Roof(16.1,8.7,BH+4.85,ux[-1]+.35,uy[-1]+.35,zu,1.3); storey('up',ux,uy,zu-.4,zu+1.75,zu+2.85,.68,True)
    r2=Roof(15.3,8.0,zu+2.95,8.3,.02,zu+7.5,1.35)
    for lv,rf,b0,over in (('low',r1,.58,3.4),('up',r2,.84,3.4)):
        for side in range(4):
            L=rf.A if side%2==0 else rf.B; L2=rf.A2 if side%2==0 else rf.B2; n=10 if side%2==0 else 5; D=rf.B if side%2==0 else rf.A
            for i in range(n):
                a,b=-L*.995+2*L*.995*i/n,-L*.995+2*L*.995*(i+1)/n; mid=(a+b)/2
                for j in range(2 if lv=='low' else 3):
                    J=2 if lv=='low' else 3; c=rf.pt(side,np.array(mid),np.array((j+.5)/J)); put(rf.tiles(side,a,b,j/J,(j+1)/J),lv,'tile',b0+.045+.07*(j+R.random())/J,tuple(c))
                c=tuple(rf.pt(side,np.array(mid),np.array(.3))); put(rf.under(side,a,b),lv,'under',b0+.03+.02*R.random(),c); put(rf.rafters(side,a,b,over),lv,'raft',b0+.02*R.random(),c)
        for sx in (-1,1):
            for sy in (-1,1): # 추녀마루 + 잡상
                side=0 if sy<0 else 2; q=np.linspace(0.02,1,9); u=np.array([(rf.A-(rf.A-rf.A2)*k)*.998 for k in q]); us=u*sx*(1 if side==0 else -1)
                pts=[rf.pt(side,np.array(us[i]),np.array(1.),.42) for i in range(9)]; mb=ridge(pts,.42,.55)
                for k in range(7): p=pts[0]+(pts[1]-pts[0])*(.15+k*.2)if k<5 else pts[1]+(pts[2]-pts[1])*((k-5)*.2+.12); mb.cyl(p+np.array((0,0,.3)),p+np.array((0,0,.72)),.13,.05,'tile',6)
                p=pts[3]; mb.box(p+np.array((0,0,.5)),(.5,.5,.7),'tile',rz=.7,taper=.6); put(mb,lv,'ridge',b0+.13,tuple(pts[4]))
        if lv=='up':
            xs=np.linspace(-8.4,8.4,11); mb=ridge([(x,0,rf.z1+.45+.45*(abs(x)/8.4)**2.4) for x in xs],.55,1.0)
            for s in (-1,1): # 취두
                mb.box((s*8.5,0,rf.z1+1.45),(.95,.6,1.5),'tile',taper=.75); mb.box((s*8.15,0,rf.z1+2.25),(.7,.45,.5),'tile',taper=.5)
            put(mb,lv,'ridge',.985,(0,0,rf.z1))
        else:
            z=rf.z1+.2; X,Y=rf.A2,rf.B2
            for p,q in (((-X,-Y,z),(X,-Y,z)),((X,Y,z),(-X,Y,z)),((X,-Y,z),(X,Y,z)),((-X,Y,z),(-X,-Y,z))): put(ridge([p,q],.3,.4),lv,'ridge',.72,tuple((np.array(p)+q)/2))
    # 현판 (세로 '崇禮門')
    mb=MB(); mb.box((0,0,0),(1.75,.16,3.3),'dark'); mb.box((0,.02,0),(2.05,.12,3.6),'blue'); pl=obj(mb,(0,uy[0]-2.35,zu+1.0)); pl.rotation_euler=(.16,0,0); pl.scale=(.92,)*3; out.append(dict(o=pl,lv='up',kind='plaque',b=.995,c=(0,-6,zu+1.5),r=.5))
    import os
    f=bpy.data.fonts.load(os.environ['HANJA_FONT'])
    for i,ch_ in enumerate('崇禮門'):
        cu=bpy.data.curves.new('t','FONT'); cu.body=ch_; cu.font=f; cu.size=2.5; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.012; cu.offset=.014; cu.materials.append(M['white'])
        o=bpy.data.objects.new('hanja',cu); bpy.context.scene.collection.objects.link(o); o.parent=pl; o.location=(0,-.10,1.03-i*1.03); o.rotation_euler=(math.pi/2,0,0)
    return out
def wall_chunk(x0,x1,h,fresh=False,part=0):
    """성벽 한 조각 (part 0하 1중 2상+여장)"""
    mb=MB(); z0,z1=[(0,h*.36),(h*.36,h*.7),(h*.7,h)][part]; z=z0; m='newstone' if fresh else 'stone'
    while z<z1-.05:
        q=min(.62 if part<1 else .5,z1-z); x=x0
        while x<x1-.02:
            w=min(R.uniform(.6,1.2),x1-x); w=x1-x if x1-x-w<.3 else w; j=R.uniform(-.05,.05); mb.b2((x+.015,-1.9+z*.05+j,z+.015),(x+w-.015,1.9,z+q-.012),m); x+=w
        z+=q
    if part==2:
        mb.b2((x0+.05,-1.55,h),(x1-.2,-.95,h+1.15),m); mb.box(((x0+x1)/2,-1.25,h+1.22),(x1-x0-.1,.85,.16),'granite',taper=.8)
    return mb

# ───────────────────────── 건물·자연
def hanok(w,d,h=2.5):
    mb=MB(); mb.b2((-w/2-.3,-d/2-.3,0),(w/2+.3,d/2+.3,.4),'granite'); mb.b2((-w/2,-d/2,.4),(w/2,d/2,h+.4),'plaster'); n=max(2,round(w/2.4))
    for i in range(n+1):
        for y in (-d/2,d/2): mb.box((-w/2+w*i/n,y,h/2+.4),(.2,.2,h),'wood')
    for i in range(n):
        if i%3!=1: mb.box((-w/2+w*(i+.5)/n,-d/2-.02,1.55),(w/n*.6,.05,1.6),'hanji'); 
        else: mb.box((-w/2+w*(i+.5)/n,-d/2-.02,1.5),(w/n*.7,.05,2.0),'wood')
    rf=Roof(w/2+1,d/2+1,h+.45,w/2-.6,.02,h+.45+d*.42,.35,.15)
    for s in range(4): L=rf.A if s%2==0 else rf.B; [mb.v.append(v) for v in []]; t=rf.tiles(s,-L*.99,L*.99,0,1,.5); mb.add(np.concatenate(t.v),t.f,'tile',smooth=True); u=rf.under(s,-L*.99,L*.99); mb.add(np.concatenate(u.v),u.f,'board')
    mb.beam((-w/2+.4,0,rf.z1+.25),(w/2-.4,0,rf.z1+.25),.35,.45,'plaster'); return mb
def choga(w,d,h=2.1):
    mb=MB(); mb.b2((-w/2,-d/2,0),(w/2,d/2,h),'mud'); mb.box((-w*.2,-d/2-.03,1.),(1.,.06,1.7),'wood'); mb.box((w*.22,-d/2-.03,1.25),(1.1,.06,.9),'hanji')
    th=np.linspace(0,2*math.pi,29); P=[]
    for r,z in ((1.0,-.15),(1.02,.15),(.9,.65),(.65,1.25),(.35,1.6),(.001,1.72)):
        c,s=np.cos(th),np.sin(th); e=.45; P.append(np.stack([np.sign(c)*np.abs(c)**e*(w/2+.7)*r,np.sign(s)*np.abs(s)**e*(d/2+.7)*r,h+z+0*th],-1))
    mb.grid(np.array(P),'thatch2'); return mb
def tower(w,d,h,m,rng):
    mb=MB(); o=500.; mb.b2((-w/2,-d/2,0),(w/2,d/2,h),m); mb.b2((-w/2-.12,-d/2-.12,h),(w/2+.12,d/2+.12,h+.9),'conc'); mb.b2((-w*.2,-d*.2,h),(w*.2,d*.25,h+3.4),'conc')
    if h>50: mb.b2((-w*.3,-d*.3,h),(w*.3,d*.3,h+5),m); mb.cyl((0,0,h+5),(0,0,h+15),.2,.08,'steel',6)
    if m=='b_60' and rng.random()<.7: mb.box((rng.uniform(-w*.2,w*.2),-d/2-.25,4.),(w*.6,.4,1.1),rng.choice(['cred','cnavy','cyel','cgrn','white']))
    return mb
def ruin(w,d,rng):
    mb=MB()
    for s in range(26):
        a=rng.random()*2*(w+d); h=rng.uniform(.6,5.5)*(rng.random()**.7)
        x,y=(a-w/2,-d/2) if a<w else ((w/2,a-w-d/2) if a<w+d else ((a-w-d-w/2,d/2) if a<2*w+d else (-w/2,a-2*w-d-d/2)))
        mb.box((x,y,h/2),(1.3,.5,h) if a<w or w+d<a<2*w+d else (.5,1.3,h),'brickred' if rng.random()<.6 else 'conc')
    for s in range(60): r=rng.uniform(.2,.9); mb.box((rng.gauss(0,w*.4),rng.gauss(0,d*.45),r*.3),(r*1.5,r,r*.8),rng.choice(['rubble','brickred','rubble','board']),rz=rng.random()*3)
    return mb
def tree(h,rng,pine=False):
    a,b=MB(),MB(); a.cyl((0,0,0),(0,0,h*.5),h*.03,h*.02,'trunk',7); tips=[]
    for i in range(9):
        t=rng.random()*6.28; z=h*rng.uniform(.3,.55); L=h*rng.uniform(.25,.42); e=np.array((math.cos(t)*L*.8,math.sin(t)*L*.8,z+L*(.35 if pine else .8))); a.cyl((0,0,z),e,h*.012,h*.004,'trunk',5); tips.append(e)
        for k in range(3): q=e+np.array([rng.gauss(0,h*.08) for _ in range(3)])+(0,0,h*.05); a.cyl((np.array((0,0,z))+e)/2,q,h*.005,h*.002,'trunk',4); tips.append(q)
    N=1500 if not pine else 1100; C=np.array(tips)[np.random.RandomState(rng.randrange(9999)).randint(0,len(tips),N)]; g=np.random.RandomState(rng.randrange(9999)); C=C+g.normal(0,1,(N,3))*h*np.array((.085,.085,.03 if pine else .075)); 
    u=g.normal(0,1,(N,3)); u/=np.linalg.norm(u,axis=1)[:,None]; v=np.cross(u,g.normal(0,1,(N,3))); v/=np.linalg.norm(v,axis=1)[:,None]; s=h*.026
    V=np.stack([C-u*s-v*s,C+u*s-v*s,C+u*s+v*s,C-u*s+v*s],1).reshape(-1,3); b.add(V,[(4*i,4*i+1,4*i+2,4*i+3) for i in range(N)],'pine' if pine else 'leaf'); return a.mesh(),b.mesh()

# ───────────────────────── 사람: 4단계 보행 메시
def person(kind,rng):
    """갓·도포, 치마저고리, 지게꾼, 양복, 군인, 현대복 …"""
    P=[]; pick=rng.choice; C={}
    if kind=='yangban': C=dict(top=pick(['cw','cw','cwb','csky']),leg='cw',robe=pick([.28,.3]),hat='gat',sl=.10)
    elif kind=='commoner': C=dict(top='cw',leg=pick(['cw','cwb','cgray']),robe=0,hat=pick(['band','band','satgat']),sl=.085)
    elif kind=='woman': C=dict(top=pick(['cw','cyel','cpink','cgrn','cw']),skirt=pick(['cind','cred','cwb','cgray','cbrn']),hat='bun',sl=.085)
    elif kind=='guard': C=dict(top=pick(['cred','cind']),leg='cw',robe=.27,hat='jeonrip',sl=.09,spear=1)
    elif kind=='porter': C=dict(top='cw',leg='cbrn',robe=0,hat='band',sl=.08,jige=1)
    elif kind=='refugee': C=dict(top=pick(['cwb','cgray','cbrn']),hat=pick(['bun','band']),sl=.09,bundle=1); C.update(dict(skirt='cgray') if C['hat']=='bun' else dict(leg='cgray',robe=0))
    elif kind=='soldier': C=dict(top='olive',leg='olive',robe=0,hat='helmet',sl=.075,rifle=1)
    elif kind=='suit': k=pick(['cblk','cgray','cnavy','cbrn']); C=dict(top=k,leg=k,robe=.0,hat=pick(['hair','hair','fedora']),sl=.075)
    elif kind=='mwoman': C=dict(top=pick(['cred','cpink','cyel','csky','cw']),skirt2=pick(['cgray','cnavy','cbrn','cred']),leg='cskin',hat='hair',sl=.07)
    else: C=dict(top=pick(['cred','csky','cgrn','cyel','cw','corg','cnavy','cpink','cblk']),leg=pick(['cnavy','cnavy','cblk','cbrn','cgray']),robe=0,hat='hair',sl=.075)
    f=1. if 'skirt' not in C else .94
    for ph in range(4):
        mb=MB(); sw=[.55,.0,-.55,.0][ph]; bob=[0,.03,0,.03][ph]; L=.82*f; hip=L+bob
        legc=C.get('leg')
        if legc:
            for s in (-1,1):
                a=sw*s; k=np.array((math.sin(a)*L*.5+(.05 if ph%2 else 0),s*.09,hip-L*.5)); ft=np.array((math.sin(a)*L*.95,s*.09,.05+(.1 if (ph%2 and s==(1 if ph==1 else -1)) else 0)))
                mb.cyl((0,s*.09,hip),k,.095,.085,legc,7); mb.cyl(k,ft,.085,.055,legc,7); mb.box(ft+(.05,0,0),(.24,.09,.08),'cblk' if kind not in('yangban','commoner','porter') else 'cbrn')
        if 'skirt' in C: mb.lathe([(.36,.04),(.33,.35),(.24,.8),(.15,1.18)],(0,0,bob),C['skirt'],16,1,.95,.07)
        if 'skirt2' in C: mb.lathe([(.21,.48),(.19,.7),(.14,.95)],(0,0,bob),C['skirt2'],10)
        t0=hip-.02; r=C.get('robe',0)
        prof=[(.18,t0),(.165,t0+.2),(.19,t0+.42),(.17,t0+.55),(.07,t0+.63)] if not r else [(r,t0-.55),(r*.9,t0-.2),(.19,t0+.12),(.2,t0+.42),(.17,t0+.55),(.07,t0+.63)]
        if 'skirt' in C: prof=[(.175,t0+.28),(.185,t0+.42),(.15,t0+.55),(.06,t0+.62)]
        mb.lathe(prof,(0,0,0),C['top'],12,.72,1.05,.05 if r else 0)
        if r: mb.lathe([(.2,t0+.27),(.205,t0+.31)],(0,0,0),'cblk' if kind=='guard' else 'cind',12,.76,1.08)
        sh=t0+.52
        for s in (-1,1):
            a=-sw*s*.8; S=np.array((0,s*.2,sh)); 
            if kind=='wave' and s==1: E=S+(.05,.14,.16+.04*ph); Hn=E+(.05,.05+.06*(ph%3-1),.27)
            elif C.get('bundle') and s==1: E=S+(.05,.12,.2); Hn=E+(0,-.12,.22)
            else: E=S+(math.sin(a)*.27,s*.05,-.27); Hn=E+(math.sin(a+.35)*.25,-.0,-.23)
            mb.cyl(S,E,C['sl'],C['sl']*.95,C['top'],7); mb.cyl(E,Hn,C['sl']*.95,C['sl']*(1.25 if r else .7),C['top'],7); mb.ball(Hn,.045,'cskin',6)
        hd=np.array((0.02,0,t0+.76)); mb.cyl((0,0,t0+.58),hd,.05,.05,'cskin',6); mb.ball(hd,.108,'cskin',10,1.15); h=C['hat']
        if h!='band' : mb.ball(hd+(-.02,0,.03),.112,'cblk',10,1.05)
        if h=='gat': z=hd[2]+.09; mb.lathe([(.27,z),(.27,z+.012),(.085,z+.02),(.075,z+.17),(.001,z+.175)],(.02,0,0),'cblk',16)
        if h=='satgat': z=hd[2]+.04; mb.lathe([(.36,z),(.001,z+.2)],(0,0,0),'sand',12)
        if h=='band': mb.lathe([(.112,hd[2]+.02),(.112,hd[2]+.07)],(.02,0,0),'cw',10); mb.ball(hd+(-.02,0,.05),.1,'cblk',8); mb.ball(hd+(0,0,.15),.035,'cblk',6)
        if h=='bun': mb.ball(hd+(-.12,0,-.03),.05,'cblk',6)
        if h=='jeonrip': z=hd[2]+.08; mb.lathe([(.23,z),(.23,z+.02),(.12,z+.03),(.1,z+.12),(.001,z+.16)],(0,0,0),'cblk',14); mb.cyl((0,0,z+.15),(-.1,0,z+.2),.03,.05,'cred',6)
        if h=='helmet': mb.lathe([(.15,hd[2]+.02),(.14,hd[2]+.1),(.08,hd[2]+.16),(.001,hd[2]+.175)],(0,0,0),'olive',10)
        if h=='fedora': z=hd[2]+.07; mb.lathe([(.2,z),(.2,z+.015),(.11,z+.02),(.1,z+.12),(.001,z+.12)],(0,0,0),pick(['cgray','cbrn']),12)
        if C.get('spear'): mb.cyl((.12,.32,.02),(.12,.32,2.5),.018,.018,'wood',5); mb.cyl((.12,.32,2.5),(.12,.32,2.85),.05,.002,'steel',5)
        if C.get('rifle'): mb.cyl((-.16,-.18,t0),(-.16,.16,t0+.75),.025,.015,'wood',5)
        if C.get('jige'): mb.box((-.33,0,t0+.45),(.35,.75,.75),'thatch'); mb.cyl((-.2,.2,t0-.3),(-.2,.15,t0+.9),.03,.03,'wood',5); mb.cyl((-.2,-.2,t0-.3),(-.2,-.15,t0+.9),.03,.03,'wood',5)
        if C.get('bundle'): mb.ball(hd+(0,0,.3),.27,pick(['cwb','cbrn','cw']),10,.75)
        P.append(mb.mesh(kind))
    return P

# ───────────────────────── 탈것 (진행방향 +x)
def wheels(mb,xs,y,r,w=.22,m='rubber'):
    for x in xs:
        for s in (-1,1): mb.cyl((x,s*y,r),(x,s*(y-w),r),r,r,m,14); mb.cyl((x,s*(y+.012),r),(x,s*y,r),r*.55,r*.55,'steel',10)
def body(mb,prof,w,mat,z=0):
    n=len(prof); v=[(x,-w/2,q) for x,q in prof]+[(x,w/2,q) for x,q in prof]
    mb.add(v,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],mat)
def lights(mb,xf,xb,y,z):
    for s in (-1,1): mb.box((xf,s*y,z),(.06,.26,.16),'head'); mb.box((xb,s*y,z),(.06,.26,.14),'tail')
def car(kind):
    mb=MB()
    if kind=='sedan60': body(mb,[(-2.1,.4),(2.1,.4),(2.1,.95),(1.0,1.05),(-1.3,1.05),(-2.1,.95)],1.65,'paint'); body(mb,[(-1.3,1.05),(1.0,1.05),(.6,1.6),(-.9,1.62)],1.45,'glass'); mb.box((-.15,0,1.64),(1.5,1.42,.07),'paint'); wheels(mb,(-1.3,1.35),.83,.34); lights(mb,2.12,-2.12,.6,.75)
    elif kind=='sedan': body(mb,[(-2.25,.35),(2.25,.35),(2.27,.75),(1.1,.95),(-1.6,1.0),(-2.25,.9)],1.8,'paint'); body(mb,[(-1.75,.98),(1.15,.93),(.35,1.43),(-1.0,1.45)],1.55,'glass'); body(mb,[(-1.0,1.44),(.35,1.42),(.3,1.48),(-.95,1.5)],1.5,'paint'); wheels(mb,(-1.4,1.4),.91,.33); lights(mb,2.28,-2.27,.66,.68)
    elif kind in('bus','bus60'):
        L=5.2 if kind=='bus' else 4.0; mb.b2((-L,-1.25,.4),(L,1.25,1.35),'paint'); mb.b2((-L+.05,-1.22,1.35),(L-.02,1.22,2.45),'glass'); mb.b2((-L,-1.25,2.45),(L,1.25,3.05),'paint'); mb.b2((-L,-1.26,.85),(L,1.26,1.0),'white')
        for i in range(8): mb.b2((-L+2*L*i/7-.06,-1.24,1.3),(-L+2*L*i/7+.06,1.24,2.5),'paint')
        mb.b2((-L+.3,-1.235,1.5),(L-.4,1.235,2.2),'tramwin'); wheels(mb,(-L*.6,L*.62),1.27,.48); lights(mb,L+.02,-L-.02,.9,.8)
    elif kind=='truck': mb.b2((.9,-1.05,.7),(3.,1.05,1.5),'olive'); mb.b2((.9,-1.0,1.5),(1.9,1.0,2.2),'olive'); mb.b2((1.88,-.85,1.55),(1.95,.85,2.1),'glass'); mb.b2((-3,-1.1,.9),(.8,1.1,1.5),'olive'); body(mb,[(-3,1.5),(.8,1.5),(.8,2.7),(.5,2.9),(-2.7,2.9),(-3,2.7)],2.1,'olive'); wheels(mb,(-2.2,-1.1,2.2),1.05,.5); lights(mb,3.03,-3.02,.75,1.05)
    elif kind=='tank':
        body(mb,[(-2.8,.9),(-2.4,.35),(2.3,.35),(3.,1.0),(2.4,1.55),(-2.7,1.5)],2.,'olive')
        for s in (-1,1): body_=[(-2.9,.75),(-2.3,.02),(2.2,.02),(3.,.75),(2.7,1.1),(-2.7,1.1)]; v=[(x,s*1.0,z) for x,z in body_]+[(x,s*1.5,z) for x,z in body_]; mb.add(v,[tuple(range(6)),tuple(range(11,5,-1))]+[(i,i+6,(i+1)%6+6,(i+1)%6) for i in range(6)],'rubber'); [mb.cyl((x,s*1.52,.42),(x,s*1.4,.42),.33,.33,'olive',10) for x in np.linspace(-2,2,5)]
        mb.lathe([(1.15,1.5),(1.05,2.1),(.8,2.35),(.001,2.4)],(-.1,0,0),'olive',12); mb.cyl((.8,0,1.95),(4.2,0,2.1),.09,.07,'olive',8)
    elif kind=='cart': # 소달구지
        mb.box((-1.,0,1.0),(2.4,1.3,.15),'wood'); mb.box((-1.1,0,1.45),(1.9,1.2,.8),'thatch'); wheels(mb,(-1.,),.85,.65,.1,'wood'); mb.beam((.1,.45,.95),(2.2,.4,1.1),.08,.08,'wood'); mb.beam((.1,-.45,.95),(2.2,-.4,1.1),.08,.08,'wood')
        mb.lathe([(.001,-1.),(.3,-.8),(.42,-.2),(.45,.4),(.3,.85),(.001,.95)],(0,0,0),'cbrn',10); v=mb.v[-1]; mb.v[-1]=np.c_[v[:,2]+1.9,v[:,1]*.85,v[:,0]*1.+1.15]; mb.ball((3.05,0,1.45),.24,'cbrn',8,1.1); mb.cyl((2.6,0,1.35),(3.05,0,1.45),.24,.18,'cbrn',8)
        [mb.cyl((x,y,0),(x,y,1.),.075,.11,'cbrn',6) for x in (1.25,2.5) for y in (-.25,.25)]; [mb.cyl((3.05,y*.12,1.62),(3.15,y*.33,1.85),.04,.01,'cream',5) for y in (-1,1)]
    elif kind=='palanquin':
        mb.box((0,0,.95),(1.1,.85,1.1),'cind'); mb.box((0,0,1.55),(1.35,1.1,.22),'cblk',taper=.4); mb.box((0,-.44,1.),(.5,.03,.6),'cred'); [mb.beam((-1.9,s*.45,.62),(1.9,s*.45,.62),.07,.07,'wood') for s in (-1,1)]
    elif kind in('tram1','tram2'):
        c='cred' if kind=='tram1' else 'cgrn'; mb.b2((-4.2,-1.05,.55),(4.2,1.05,.8),'cblk'); mb.b2((-2.6,-1.05,.8),(2.6,1.05,1.65),c); mb.b2((-2.6,-1.,1.65),(2.6,1.,2.55),'tramwin')
        for x in np.linspace(-2.6,2.6,8): mb.b2((x-.06,-1.06,1.6),(x+.06,1.06,2.6),'wood')
        mb.b2((-4.3,-1.12,2.6),(4.3,1.12,2.78),'cream'); mb.b2((-3.4,-.6,2.78),(3.4,.6,3.05),'cwb')
        for s in (-1,1):
            mb.b2((s*4.15,-1.05,.8),(s*4.25,1.05,1.7),c); [mb.cyl((s*4.1,y,.8),(s*4.1,y,2.6),.045,.045,'cyel' if kind=='tram1' else 'wood',6) for y in (-1,-.35,.35,1)]
            if kind=='tram2': mb.b2((s*2.6,-1.02,.8),(s*4.2,1.02,1.7),c); mb.b2((s*2.6,-.98,1.7),(s*4.18,.98,2.55),'glass')
        mb.cyl((-.2,0,3.),(-3.6,0,5.15),.035,.025,'cblk',5); mb.cyl((4.27,0,1.9),(4.33,0,1.9),.16,.16,'head',12); wheels(mb,(-1.5,1.5),.8,.42,.1,'cblk')
    elif kind=='fire':
        mb.b2((1.6,-1.2,.5),(3.9,1.2,2.7),'paint'); mb.b2((3.88,-1.1,1.5),(3.95,1.1,2.4),'glass'); mb.b2((-3.9,-1.2,.5),(1.5,1.2,2.2),'paint'); mb.b2((-3.9,-1.22,1.1),(3.9,1.22,1.25),'white'); mb.beam((-3.6,0,2.6),(3.4,0,3.),.7,.35,'steel'); wheels(mb,(-2.4,2.6),1.2,.5); lights(mb,3.97,-3.93,.85,.8); mb.b2((2.3,-1.,2.7),(2.8,-.1,2.95),'siren'); mb.b2((2.3,.1,2.7),(2.8,1.,2.95),'sirenb')
    return mb.mesh(kind)
