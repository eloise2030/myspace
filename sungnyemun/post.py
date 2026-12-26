"""후반: 업스케일·블룸·그레이딩·눈/불티·비네트·자막 → ffmpeg. python post.py FRAMES music.wav out.mp4 [f1,f2.. 미리보기]"""
import sys, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
from multiprocessing import Pool
import timeline as TL
from timeline import smooth, keys
FD,MUS,OUT=sys.argv[1:4]; FT=os.environ['FONT_DIR']; W,H=1920,1080; NF=TL.NF; BAR=54
fnt=lambda f,s:ImageFont.truetype(f'{FT}/{f}.ttf',s); XB,RG='NanumMyeongjo-ExtraBold','NanumMyeongjo-Regular'
Y,X=np.mgrid[0:H,0:W].astype(np.float32); vig=1-.42*np.clip((((X-W/2)/(W*.62))**2+((Y-H/2)/(H*.72))**2)-.25,0,1); low=np.clip((Y-H*.72)/(H*.28),0,1)
rs=np.random.RandomState(3); SN=rs.rand(520,5); EM=rs.rand(240,5)
sat=keys((0,.95),(5.3,1.05),(5.6,.82),(7.7,.70),(8,.42),(8.6,.55),(9.1,.80),(10,.98),(11.4,1.05),(12.9,1.0),(13.2,.85),(13.7,1.12),(15,1.15))
warm=keys((0,.04),(5,.03),(5.7,.07),(7.7,.08),(8,.03),(9,.05),(10,.0),(11.3,-.01),(11.6,.03),(13.1,-.03),(13.7,.05),(15,.07))
def text(im,xy,s,f,a,anchor='ls',track=0,shadow=True):
    if a<=.01: return
    d=ImageDraw.Draw(im,'RGBA'); x,y=xy
    if track:
        w=sum(f.getlength(c)+track for c in s)-track; x=x-w/2 if anchor[0]=='m' else x
        for c in s: d.text((x,y),c,font=f,fill=(255,250,240,int(255*a)),anchor='l'+anchor[1]); x+=f.getlength(c)+track
    else: d.text((x,y),s,font=f,fill=(255,250,240,int(255*a)),anchor=anchor)
def frame(i):
    t=TL.at(i); im=Image.open(f'{FD}/{i:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,55,2)); a=np.asarray(im,np.float32)/255
    # 블룸
    s=np.asarray(im.resize((W//4,H//4)),np.float32)/255; b=np.clip(s-.72,0,1)*1.6; k=.55+.35*(11.5<t<12.9); g=sum(gaussian_filter(b,(q,q,0))*w for q,w in((3,.5),(12,.6),(34,.7)))
    g=np.stack([np.asarray(Image.fromarray(g[...,c]).resize((W,H),Image.BILINEAR)) for c in range(3)],-1); a=1-(1-a)*(1-np.clip(g*k*(.5 if .2<TL.day(t)%1<.8 else 1.1),0,.9))
    # 그레이딩
    l=(a@np.array((.30,.59,.11),np.float32))[...,None]; a=l+(a-l)*sat(t); w=warm(t); a=a*np.array((1+w,1+w*.25,1-w),np.float32); c=np.clip(a,0,1); a=c+.55*(c*c*(3-2*c)-c); a=a+np.array((-.012,0,.016),np.float32)*(1-l)
    # 눈
    q=TL.snow(t); layer=Image.new('RGBA',(W,H),(245,248,255,0) if q>.3 else (255,150,40,0)); d=ImageDraw.Draw(layer)
    if q>.3:
        for x,y,z,p,r in SN[:int(520*q)]:
            px=((x+.05*np.sin(t*3+p*6)+t*.10*(z+.3))%1)*W; py=((y+t*(.45+.8*z))%1)*H; R=1.+3.2*z*z; d.ellipse((px-R,py-R*1.5,px+R,py+R*1.5),fill=(245,248,255,int(200*q*(.4+.6*r))))
    fk=float(np.interp(t,[11.6,11.95,12.6,12.95],[0,1,.8,0]))
    if fk>0:
        for x,y,z,p,r in EM[:int(240*fk)]:
            u=(y+t*(.5+.7*z))%1; px=W*(.28+.44*x+.10*u*(p-.3)+.02*np.sin(t*9+p*20)); py=H*(.52-.55*u); R=.8+2.0*z*(1-u); d.ellipse((px-R,py-R*1.6,px+R,py+R*1.6),fill=(255,int(120+90*r),40,int(255*(1-u)*fk)))
    if q>.3 or fk>0: L=np.asarray(layer.filter(ImageFilter.GaussianBlur(.8)),np.float32)/255; a=a*(1-L[...,3:])+L[...,:3]*L[...,3:]
    fl=.55*np.exp(-((t-13.74)/.09)**2); a=a+fl*np.array((1.,.93,.80),np.float32)*(1-a)
    a*=vig[...,None]; a*=(1-.50*low[...,None]**1.2); a+=np.random.RandomState(i).normal(0,.013,(H,W,1)); a*=smooth(-.02,.4,t)*(1-smooth(14.72,14.98,t))
    im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)); d=ImageDraw.Draw(im); d.rectangle((0,0,W,BAR),fill=0); d.rectangle((0,H-BAR,W,H),fill=0)
    # 자막: 흐르는 연도 + 사건
    bg=im; im=Image.new('RGBA',(W,H),(255,250,240,0))
    end=smooth(13.85,14.15,t); out=(1-smooth(14.72,14.95,t)); y0=H-BAR-44; ya=smooth(.25,.6,t)*(1-end)
    text(im,(96,y0),str(int(TL.year(t)+1e-6)),fnt(XB,104),ya)
    ImageDraw.Draw(im,'RGBA').rectangle((372,y0-78,374,y0),fill=(255,250,240,int(150*ya)))
    for t0,t1,y,s in TL.CAPTIONS:
        k=smooth(t0-.02,t0+.14,t)*(1-smooth(t1-.12,t1+.02,t))*(1-end)
        if k>0: text(im,(402+14*(1-smooth(t0,t0+.3,t)),y0-46),y,fnt(XB,29),k*.9); text(im,(402+14*(1-smooth(t0,t0+.3,t)),y0-3),s,fnt(XB,42),k)
    if end>0: text(im,(W/2,y0-48),'숭례문, 615년',fnt(XB,84),end*out,'ms',10); text(im,(W/2,y0+4),'1398 — 2013. 5. 4.' if TL.LEN>15 else '1398 — 2013',fnt(XB,32),end*out,'ms',8)
    A=im.getchannel('A'); sh=A.filter(ImageFilter.GaussianBlur(7)).point(lambda v:min(255,int(v*1.1))); bg=Image.composite(Image.new('RGB',(W,H),(0,0,0)),bg,sh.point(lambda v:int(v*.6))); return Image.composite(Image.new('RGB',(W,H),(255,250,240)),bg,A)
def raw(i): return frame(i).tobytes()
if __name__=='__main__':
    if len(sys.argv)>4:
        for i in map(int,sys.argv[4].split(',')): frame(i).save(f'{OUT}_{i:04d}.jpg',quality=88)
        sys.exit()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(TL.FPS),'-i','-','-i',MUS,'-c:v','libx264','-preset','slow','-crf','23','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','256k','-t',str(TL.LEN),'-movflags','+faststart',OUT],stdin=subprocess.PIPE)
    with Pool(4) as P:
        for b in P.imap(raw,range(NF),chunksize=2): p.stdin.write(b)
    p.stdin.close(); sys.exit(p.wait())
