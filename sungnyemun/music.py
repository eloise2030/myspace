"""15초 오케스트라 + 국악 음색을 numpy만으로 합성 (샘플/외부 음원 없음). python music.py out.wav"""
import sys, numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.io import wavfile
SR=48000; N=int(SR*17); L=np.zeros((N,2)); WET=np.zeros((N,2)); rs=np.random.RandomState(1398)
def hz(n): # 'D3','Bb2'
    s={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[n[0]]+(n[1]=='#')-(n[1]=='b'); return 440*2**((s+12*(int(n[-1])+1)-69)/12)
def env(n,a,r,p=1.): e=np.ones(n); A=min(n,int(a*SR)); Rn=min(n,int(r*SR)); e[:A]*=np.linspace(0,1,A)**p; e[-Rn:]*=np.linspace(1,0,Rn)**1.5; return e
def put(x,t,g=1.,pan=0.,wet=.5):
    i=int(t*SR); x=x[:N-i]; th=(pan+1)*np.pi/4; s=np.c_[x*np.cos(th),x*np.sin(th)]*g*1.3; L[i:i+len(x)]+=s*(1-wet*.5); WET[i:i+len(x)]+=s*wet
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def additive(f,d,amps,vib=.004,vr=5.3,det=(0,),glide=None,vd=.3):
    n=int(d*SR); t=np.arange(n)/SR; o=np.zeros(n)
    for c in det:
        ff=f*2**(c/1200)*(1+vib*np.sin(2*np.pi*(vr+c*.02)*t+rs.rand()*6)*np.minimum(1,t/vd))
        if glide: ff=ff*2**(glide[0]/12*np.exp(-t/glide[1]))
        ph=2*np.pi*np.cumsum(ff)/SR+rs.rand()*6
        for k,a in enumerate(amps,1):
            if f*k<11000 and a>1e-4: o+=a*np.sin(k*ph)
    return o/len(det)
def formant(f,K,F,tilt=1.): return [sum(g*np.exp(-((f*k-c)/w)**2) for c,w,g in F)*k**-tilt*(k**.3) for k in range(1,K)]
def strings(n,t,d,g=.1,a=.18,r=.35,pan=0,br=1.15): f=hz(n); put(additive(f,d+r,[k**-br*np.exp(-f*k/5200) for k in range(1,28)],.0035,5.2,(-11,-4,3,9))*env(int((d+r)*SR),a,r),t,g,pan,.6)
def spicc(n,t,g=.1,pan=0): f=hz(n); d=.22; x=additive(f,d,[k**-1.0*np.exp(-f*k/4500) for k in range(1,24)],0,5,(-7,6)); m=len(x); put(x*np.exp(-np.arange(m)/SR*13)*env(m,.006,.05),t,g,pan,.45)
def brass(n,t,d,g=.1,pan=0,a=.09):
    f=hz(n); nn=int((d+.3)*SR); e=env(nn,a,.3); lo=additive(f,d+.3,[k**-1.6 for k in range(1,10)],.002,5,(-5,4)); hi=additive(f,d+.3,[0,0]+[k**-.85*np.exp(-f*k/3500) for k in range(3,24)],.002,5,(-5,4)); put((lo*e+hi*e**3)*.8,t,g,pan,.55)
def choir(n,t,d,g=.1,pan=0,a=.3): f=hz(n); F=[(730,160,1.),(1090,170,.6),(2600,350,.22),(f,120,.5)]; x=additive(f,d+.6,formant(f,30,F,.2),.006,5.0,(-14,-5,4,12)); put(x*env(len(x),a,.6),t,g,pan,.85)
def haegeum(n,t,d,g=.1,gl=-1.2): f=hz(n); F=[(900,450,1.),(1900,600,.7),(3100,700,.35),(f,200,.5)]; x=additive(f,d+.15,formant(f,34,F,.35),.013,5.8,(0,),(gl,.06),.18); m=len(x); x+=.05*bp(rs.randn(m),1500,5000); put(x*env(m,.05,.15),t,g,.15,.6)
def piano(n,t,g=.1,pan=0): f=hz(n); m=int(2.5*SR); s=np.arange(m)/SR; x=sum(k**-1.5*np.sin(2*np.pi*f*k*np.sqrt(1+.0004*k*k)*s)*np.exp(-s*(1.1+.7*k)) for k in range(1,11)); put(x*env(m,.003,.3),t,g,pan,.7)
def drum(t,g=1.,f=58,dec=5.,pan=0,nz=.25): m=int(1.4*SR); s=np.arange(m)/SR; x=np.sin(2*np.pi*(f*s+f*1.1*(1-np.exp(-s*28))/28))*np.exp(-s*dec); x+=nz*bp(rs.randn(m),120,1800)*np.exp(-s*38)*2; put(np.tanh(x*1.6),t,g,pan,.45)
def buk(t,g=.4,pan=0): drum(t,g,96,9,pan,.45)
def rim(t,g=.2,pan=0): m=int(.12*SR); s=np.arange(m)/SR; put(bp(rs.randn(m),900,4200)*np.exp(-s*60)+.6*np.sin(2*np.pi*820*s)*np.exp(-s*70),t,g,pan,.4)
def bell(t,g=.3,f=110): # 범종: 맥놀이
    m=int(4.5*SR); s=np.arange(m)/SR; x=sum(a*(np.sin(2*np.pi*f*r*s)+np.sin(2*np.pi*(f*r+b)*s))*np.exp(-s*q) for r,a,b,q in((.5,.45,.7,.45),(1,1.,1.1,.5),(1.52,.6,1.6,.9),(2.03,.5,2.1,1.3),(2.74,.4,2.,1.9),(3.76,.25,3,2.8),(5.1,.15,4,4.2))); put(x*.5*env(m,.004,.6),t,g,0,.7)
def cym(t,g=.2,swell=0.): # 심벌 / 스웰
    m=int((swell+2.4)*SR); s=np.arange(m)/SR; x=sosfilt(butter(2,2800,'high',fs=SR,output='sos'),rs.randn(m)); e=np.where(s<swell,(s/max(swell,1e-3))**3,np.exp(-(s-swell)*2.0)); put(x*e*.35,t-swell,g,0,.5)
def tram(t): 
    m=int(.7*SR); s=np.arange(m)/SR; put(sum(a*np.sin(2*np.pi*f*s) for f,a in((1870,1),(2790,.5),(4120,.35)))*np.exp(-s*7),t,.055,-.4,.5)
def bed(t0,d,lo,hi,g,a=.3,r=.4,mod=0): m=int(d*SR); x=bp(rs.randn(m),lo,hi); x/=x.std(); x*=(1+mod*np.sin(np.arange(m)/SR*2*np.pi*.8)); put(x*env(m,min(a,d/2),min(r,d/2)),t0,g,0,.35)
def chord(ns,t,d,g,fn=strings,**k): [fn(n,t,d,g,pan=(i/(max(1,len(ns)-1))-.5)*1.1,**k) for i,n in enumerate(ns)]
B=.45
# I. 건립 (0–1.35)
chord(['D1','D2','A2'],0,1.5,.13,a=.7); chord(['D4','A4'],.35,1.1,.035,a=.7); bed(0,2.,150,900,.012)
for i,t in enumerate(np.cumsum(np.linspace(.19,.075,10))+.02): rim(t,.10+.012*i,(-1)**i*.5); (i%2==0) and buk(t,.12+.03*i,(-1)**(i//2)*.3)
cym(1.35,.10,.8); bell(1.35,.34); drum(1.35,.75,50)
# II. 조선 (1.35–5.4)
prog=[(1.35,['D2','A2','D3','F3','A3']),(2.35,['Bb1','F2','D3','F3','Bb3']),(3.35,['F2','C3','F3','A3','C4']),(4.35,['C2','G2','E3','G3','C4'])]
for t,c in prog: chord(c,t,1.,.062,a=.12)
for n,t,d in(('A4',1.5,.42),('D5',1.92,.6),('C5',2.52,.22),('A4',2.74,.55),('G4',3.35,.24),('A4',3.6,.26),('C5',3.86,.5),('D5',4.37,.3),('F5',4.67,.34),('E5',5.0,.36)): haegeum(n,t,d,.085)
for k in range(4): # 굿거리풍 장단
    t=1.35+k; buk(t,.42); [rim(t+q,.12,.4) for q in(.33,.5,.83)]; buk(t+.66,.25,-.2)
# III. 전차와 성벽 철거 (5.4–7.8)
for t in(5.45,5.63,6.98,7.14): tram(t)
for t,c,o in((5.4,['D2','A2','D3','F3','A3'],['D4','A4','F4','A4']),(6.2,['G1','D2','G2','Bb3','D4'],['D4','Bb4','G4','Bb4']),(7.0,['A1','E2','A2','C#4','E4'],['E4','A4','C#4','A4'])):
    chord(c,t,.8,.06,a=.08); [spicc(o[i%4],t+i*.1,.075+.02*(i%4==0),.3-.6*(i%2)) for i in range(8)]; drum(t,.42,62); drum(t+.4,.26,70)
for t in(6.44,6.62,6.79,6.93): drum(t,.42,44,8,(-1)**int(t*10)*.4,.9)
bed(6.4,.9,80,700,.03); cym(7.85,.10,.7)
# IV. 전쟁 (7.85–8.6)
chord(['D1','A1','Eb2','D3'],7.85,.75,.13,brass,a=.04); chord(['Eb4','D4','A4'],7.85,.75,.05,a=.03)
for t in(7.85,8.0,8.17,8.29,8.46): drum(t,.8*rs.uniform(.6,1),38,4.5,rs.uniform(-.7,.7),1.3)
bed(7.8,1.1,40,260,.07); haegeum('D5',8.42,.55,.075,-2.5)
# V. 재건과 도시화 (8.7–11.42)
seq=[(8.7,['Bb1','F2','Bb2','D3','F3'],['F4','Bb4','D4','Bb4'],['F3','Bb3']),(9.6,['C2','G2','C3','E3','G3'],['G4','C5','E4','C5'],['G3','C4']),(10.3,['D2','A2','D3','F3','A3'],['A4','D5','F4','D5'],['A3','D4']),(10.95,['A1','E2','A2','C#4','E4'],['A4','E5','C#5','E5'],['A3','C#4','E4'])]
ends=[9.6,10.3,10.95,11.44]
for i,((t,c,o,b),e) in enumerate(zip(seq,ends)):
    d=e-t; chord(c,t,d,.06+.008*i,a=.08); chord(b,t,d,.04+.018*i,brass); q=np.arange(t,e-.02,.0975); [spicc(o[j%4],x,.07+.012*i+.02*(j%4==0),.35-.7*(j%2)) for j,x in enumerate(q)]
    drum(t,.45+.08*i,56); [drum(x,.22+.06*i,72) for x in q[2::3]]
chord(['A4','E5'],10.95,.5,.04+.02); cym(11.44,.20,1.0); bed(9.9,1.6,200,1400,.014)
# VI. 화재 (11.46–12.95)
drum(11.46,.85,34,2.2); chord(['D5','Eb5','A5'],11.5,1.4,.022,a=.25); chord(['D1','D2'],11.5,1.45,.13,a=.2)
bed(11.5,1.5,60,420,.045,.5,.5,.4); m=int(1.5*SR); cr=np.zeros(m); k=rs.randint(0,m-400,150); 
for i in k: cr[i:i+300]+=rs.randn(300)*np.exp(-np.arange(300)/55.)*rs.uniform(.2,1)
put(bp(cr,900,7000)*np.minimum(1,np.arange(m)/SR/.5),11.5,.17,.1,.3)
choir('D4',11.7,.5,.05,-.2,a=.15); choir('F4',12.15,.75,.055,.2,a=.15); haegeum('A4',11.75,.42,.07,-2); haegeum('F4',12.2,.7,.08,-3)
for t,g,p in((12.1,.8,-.3),(12.24,.6,.4),(12.36,.9,0),(12.5,.5,-.4)): drum(t,g,40,4,p,1.2)
bed(12.05,.75,50,900,.06,.05,.6)
# VII. 복원과 재개방 (12.95–15)
piano('D4',12.93,.16); piano('F#4',13.12,.14,.2); piano('A4',13.30,.15,-.2); piano('D5',13.47,.16,.1); chord(['G2','D3','G3','B3'],13.0,.74,.05,a=.5); [rim(t,.07,.3) for t in(13.05,13.2,13.33,13.44,13.53)]; cym(13.72,.24,.75)
bell(13.72,.42,146.83); drum(13.72,1.,46,3.)
chord(['D2','A2','D3','F#3','A3','D4'],13.72,1.6,.062,a=.05,r=.6); chord(['D3','A3','D4','F#4'],13.72,1.5,.07,brass); chord(['D4','F#4','A4','D5'],13.72,1.5,.06,choir,a=.1)
for n,t,d in(('A4',13.74,.28),('D5',14.02,.3),('E5',14.32,.18),('F#5',14.5,.9)): haegeum(n,t,d,.06); strings(n,t,d,.07,a=.05)
drum(14.02,.4,60); drum(14.5,.7,50,3.5)
# 잔향·마스터
ir=rs.randn(int(2.8*SR),2)*np.exp(-np.arange(int(2.8*SR))/SR*2.3)[:,None]; ir=sosfilt(butter(1,[180,5200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(WET[:,i],ir[:,i])[:N] for i in(0,1)],1); X=L+wet*.62; X=sosfilt(butter(2,28,'high',fs=SR,output='sos'),X,axis=0)
X=X-.38*sosfilt(butter(1,120,'low',fs=SR,output='sos'),X,axis=0); X=X[:15*SR]; X*=np.interp(np.arange(len(X))/SR,[0,1.3,1.4,5.4,8.5,11.4,11.5,12.9,13.7,15],[1.2,1.2,1.,1.15,.95,1.15,.8,.75,1.45,1.6])[:,None]
X/=np.percentile(np.abs(X),99.7); X=np.tanh(X*.95); X[-int(.55*SR):]*=np.cos(np.linspace(0,np.pi/2,int(.55*SR)))[:,None]; X[:400]*=np.linspace(0,1,400)[:,None]
wavfile.write(sys.argv[1],SR,(X/np.abs(X).max()*.90*32767).astype(np.int16))
for i in range(15): print(i,round(float(np.sqrt((X[i*SR:(i+1)*SR]**2).mean())),3),end=' | ')
