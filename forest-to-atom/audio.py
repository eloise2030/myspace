"""Synthesised soundtrack. usage: audio.py out.wav  (zoom 0-63 s, rewind 63-68, end card 68-73)"""
import sys,numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000;T=73.;n=int(SR*T);t=np.arange(n)/SR;rng=np.random.default_rng(3);out=np.zeros((2,n))
bp=lambda x,a,b,o=2:sosfilt(butter(o,[a,b],'bandpass',fs=SR,output='sos'),x)
lp=lambda x,f,o=2:sosfilt(butter(o,f,fs=SR,output='sos'),x)
env=lambda *p:np.interp(t,[a for a,_ in p],[b for _,b in p])
def add(x,t0,g=1,pan=0):
    i=int(t0*SR)
    if i<0:x=x[-i:];i=0
    x=x[:max(0,n-i)];a=(pan+1)*np.pi/4;out[0,i:i+len(x)]+=x*g*np.cos(a)*1.4;out[1,i:i+len(x)]+=x*g*np.sin(a)*1.4
# forest: wind and birds
fe=env((0,0),(2,1),(8,.9),(14,.35),(19,0),(66,0),(69,.9),(71.5,.8),(73,0))
for c in range(2):
    w=bp(rng.normal(size=n),250,1400);sw=np.interp(t,np.arange(0,T+2,1.3),rng.uniform(.35,1,int((T+2)/1.3)+1)[:len(np.arange(0,T+2,1.3))])
    out[c]+=w*sw*fe*.11
def bird():
    k=rng.integers(3);x=[]
    f=rng.uniform(2600,4600)
    for _ in range(rng.integers(2,7)):
        d=rng.uniform(.05,.14);u=np.arange(int(d*SR))/SR;s=u/d
        fr=f*(1+[.22*np.sin(s*np.pi),-.25*s,.12*np.sin(s*np.pi*6)][k]);x+=[np.sin(2*np.pi*np.cumsum(fr)/SR)*np.sin(np.pi*s)**1.5,np.zeros(int(rng.uniform(.03,.1)*SR))]
    return np.concatenate(x)
for s in list(rng.uniform(.6,13,17))+list(rng.uniform(68,71.3,6)):add(bird(),s,.05*np.interp(s,[0,8,13,68],[1,1,.25,.9]),rng.uniform(-.9,.9))
# evolving pads: chord changes as the scale drops
def note(m):return 440*2**((m-69)/12)
CH=[(0,[50,57,62,66,69]),(10,[47,54,62,66,71]),(20,[43,55,59,62,66]),(29,[45,52,57,61,64]),(38.5,[42,54,57,61,66]),(46.5,[43,50,59,62,69]),(52.5,[38,45,52]),(57.5,[38,50,57,62,65]),(63,None),(68,[38,50,57,62,66,69,74]),(73.5,None)]
for (a,c),(b,_) in zip(CH,CH[1:]):
    if not c:continue
    L=b-a+3;u=np.arange(int(L*SR))/SR;e=np.clip(u/2.2,0,1)**1.5*np.clip((L-u)/3,0,1)
    for i,m in enumerate(c):
        for ch in(-.7,.7):
            f=note(m)*(1+ch*.0022);x=sum(np.sin(2*np.pi*f*h*u+rng.uniform(0,6))/h**1.9 for h in range(1,7))
            x*=e*(1+.25*np.sin(2*np.pi*(.11+.05*i)*u+i));add(x,a-.8,.030 if m>45 else .055,ch)
# arpeggio of glassy plucks, denser at the small scales
def pluck(f,d=1.6):
    u=np.arange(int(d*SR))/SR;return (np.sin(2*np.pi*f*u+1.2*np.sin(2*np.pi*f*3.01*u)*np.exp(-u*9)))*np.exp(-u*4.2)*np.clip(u/.004,0,1)
s=14.;k=0
while s<56:
    c=[c for a,c in CH if a<=s and c][-1];m=c[(k*2+k//5)%len(c)]+(24 if k%3 else 12);add(pluck(note(m)),s,.032*np.interp(s,[14,24,50,56],[.3,1,1,0]),np.sin(k*1.7)*.8);k+=1;s+=.75 if s<29 else .375
# water-like bubbles inside the cell
for s in rng.uniform(23,33,45):
    d=rng.uniform(.04,.1);u=np.arange(int(d*SR))/SR;f=rng.uniform(300,900);add(np.sin(2*np.pi*(f*u+f*5*u*u))*np.sin(np.pi*u/d)**2,s,.05,rng.uniform(-.8,.8))
# whooshes at scale crossings
def whoosh(d,lo,hi,rev=False):
    m=int(d*SR);x=rng.normal(size=m);u=np.linspace(0,1,m);o=np.zeros(m);K=14
    for i in range(K):
        c=lo*(hi/lo)**(i/(K-1));o+=bp(x,c*.8,c*1.25)*np.exp(-((u*(K-1)-i)/1.6)**2)
    o*=u**1.6*np.clip((1-u)/.18,0,1);o/=np.abs(o).max();return o[::-1] if rev else o
for s in[8.4,20.6,25.8,30.2,37,43.6,48.8]:add(whoosh(2.2,180,2600),s-1.7,.17,rng.uniform(-.4,.4));u=np.arange(int(1.4*SR))/SR;add(np.sin(2*np.pi*(46*u+9*(1-np.exp(-u*9))))*np.exp(-u*3.2)*np.clip(u/.01,0,1),s,.24)
add(whoosh(5.2,120,5200),52.3,.24)
# sub drop and nucleus pulse
s=57.4
while s<62.8:
    for o,g in((0,.42),(.24,.26)):
        u=np.arange(int(.5*SR))/SR;add(np.sin(2*np.pi*(44*u+3.5*(1-np.exp(-u*22))))*np.exp(-u*7)*np.clip(u/.006,0,1),s+o,g)
    s+=1.25
# rewind: rising sweep, then release
d=5.;u=np.arange(int(d*SR))/SR;f=60*(2**(5.2*(u/d)**1.3));ph=2*np.pi*np.cumsum(f)/SR
add((np.sin(ph)+.5*np.sin(2.01*ph)+.3*np.sin(3.02*ph))*(u/d)**1.4*np.clip((d-u)/.12,0,1),63.2,.085);add(whoosh(5.,150,7000),63.2,.30)
u=np.arange(int(3*SR))/SR;add(np.sin(2*np.pi*(41*u+8*(1-np.exp(-u*8))))*np.exp(-u*1.6),68.15,.36)
# reverb
m=int(3.2*SR);u=np.arange(m)/SR
for c in range(2):
    ir=lp(rng.normal(size=m),5200)*np.exp(-u*2.1);ir/=np.sqrt((ir**2).sum());out[c]=out[c]*.8+fftconvolve(out[c],ir)[:n]*.33
out*=env((0,0),(.6,1),(70.5,1),(73,0));out=np.tanh(out/np.percentile(np.abs(out),99.95)*.85)*.86
wavfile.write(sys.argv[1],SR,(out.T*32767).astype(np.int16));print('peak',np.abs(out).max(),[round(float(np.sqrt((out[:,int(a*SR):int((a+4)*SR)]**2).mean())),3) for a in range(0,72,6)])
