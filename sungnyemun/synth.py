"""numpy만으로 만든 악기 (현악·금관·합창·해금·피아노·북·범종) + 마스터링. 샘플/외부 음원 없음."""
import sys, numpy as np
import timeline as TL
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.io import wavfile
SR=48000; DUR=TL.LEN; N=int(SR*(DUR+2)); L=np.zeros((N,2)); WET=np.zeros((N,2)); rs=np.random.RandomState(1398)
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
# 잔향·마스터
def master(curve,out):
    ir=rs.randn(int(2.8*SR),2)*np.exp(-np.arange(int(2.8*SR))/SR*2.3)[:,None]; ir=sosfilt(butter(1,[180,5200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))
    wet=np.stack([fftconvolve(WET[:,i],ir[:,i])[:N] for i in(0,1)],1); X=L+wet*.62; X=sosfilt(butter(2,28,'high',fs=SR,output='sos'),X,axis=0)
    X=X-.38*sosfilt(butter(1,120,'low',fs=SR,output='sos'),X,axis=0); X=X[:int(DUR*SR)]; X*=np.interp(np.arange(len(X))/SR,*curve)[:,None]
    X/=np.percentile(np.abs(X),99.7); X=np.tanh(X*.95); X[-int(.55*SR):]*=np.cos(np.linspace(0,np.pi/2,int(.55*SR)))[:,None]; X[:400]*=np.linspace(0,1,400)[:,None]
    wavfile.write(sys.argv[1],SR,(X/np.abs(X).max()*.90*32767).astype(np.int16))
    for i in range(int(DUR)): print(i,round(float(np.sqrt((X[i*SR:(i+1)*SR]**2).mean())),3),end=' | ')
