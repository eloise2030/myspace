// unit = 100 nm. Chloroplast interior: grana stacks joined by lamellae.
const float SP=.22;float mid;
float stack(vec3 q,float n,float R){float k=clamp(round(q.y/SP),-n,n);float y=q.y-k*SP;float r=length(q.xz);vec2 w=vec2(r-R-.05*sin(k*2.3),abs(y)-.028);
 return length(max(w,0.))+min(max(w.x,w.y),0.)-.052;}
const vec3 HC=vec3(0,-.02,-2.28);
vec3 RO;const vec3 CP[4]=vec3[4](vec3(.592,.497,.635),vec3(.44,.40,.80),vec3(.27,.27,.924),vec3(.119,.13,.984));
bool corridor(vec3 c){for(int i=0;i<4;i++){float s=dot(c,CP[i]);if(s>1.&&length(c-CP[i]*s)<3.5)return true;}return false;}
float map(vec3 p){float D=1e3;mid=0.;
 {float e=stack(p-HC,9.,2.2);D=e;mid=1.3;}
 vec3 S=vec3(6.,5.4,6.),g=(p-HC)/S,b=floor(g);
 for(int i=0;i<8;i++){vec3 c=b+vec3(i&1,(i>>1)&1,i>>2);if(c==vec3(0))continue;vec3 h=h33(c+9.);if(h.x>.86)continue;
  vec3 q=p-HC-(c+.28*(h-.5)*vec3(1,1,1))*S;q.xy=rot((h.y-.5)*.3)*q.xy;q.yz=rot((h.z-.5)*.3)*q.yz;
  float R=1.7+.8*h.y,n=4.+floor(7.*h.z);float bd=max(length(q.xz)-R-.2,abs(q.y)-n*SP-.2);
  if(bd>=D)continue;if(corridor(HC+(c+.28*(h-.5))*S))continue;float e=bd>.5?bd:stack(q,n,R);if(e<D){D=e;mid=1.+h.x;}}
 // stroma lamellae
 float y=p.y-HC.y+.25*(n2(p.xz*.28)-.5)*3.*smoothstep(2.,5.,length(p.xz-HC.xz));float k=round(y/1.76);float yy=abs(y-k*1.76)-.03;
 if(yy>.35)D=min(D,yy);else if(yy<D){float m=n2(p.xz*.36+k*13.7);float e=max(yy,(.56-m)*3.);e=max(e,.42*length(RO)-length(p-RO));e=max(e,.0);if(e-.02<D){D=e-.02;mid=.2;}}
 return D;}
void main(){vec2 p=scr();float d=F*uW*1e7/3.556;float a=ramp(-5.5,-6.7);float el=mix(.52,.13,a),az=mix(.75,.12,a)+.03*sin(uT*.3);
 vec3 ro,rd;cam(p,az,el,d,vec3(0),ro,rd);RO=ro;
 vec3 ER=vec3(31,24,29),EC=vec3(0,0,-1);vec3 a1=(ro-EC)/ER,b1=rd/ER;float A=dot(b1,b1),B=dot(a1,b1),C=dot(a1,a1)-1.,h=B*B-A*C;
 float t0=0.,t1=-1.;if(h>0.){h=sqrt(h);t0=(-B-h)/A;t1=(-B+h)/A;}
 vec3 bg=mix(vec3(.05,.12,.05),vec3(.35,.55,.18),sat(.5+.45*rd.y+.25*rd.x))*.4;vec3 c=bg;
 vec3 L=normalize(vec3(-.35,.8,.5));
 if(t1>0.){float t=max(t0,.0)+.02,e=0.;bool hit=false;for(int i=0;i<120;i++){e=map(ro+rd*t);if(e<.0008*t+.0004){hit=true;break;}t+=e*.8;if(t>t1)break;}
  vec3 fog=mix(vec3(.018,.075,.04),vec3(.13,.30,.10),sat(.5+.6*rd.y+.3*rd.x));c=fog;
  if(hit&&t<t1){vec3 q=ro+rd*t;map(q);float m=mid;float ep=max(.0012*t,.003);vec2 z=vec2(ep,0);
   vec3 n=normalize(vec3(map(q+z.xyy)-map(q-z.xyy),map(q+z.yxy)-map(q-z.yxy),map(q+z.yyx)-map(q-z.yyx)));
   float sh=1.,s=.12;for(int i=0;i<18;i++){float mm=map(q+n*.03+L*s);sh=min(sh,7.*mm/s);s+=clamp(mm,.08,.9);if(sh<.02||s>8.)break;}sh=sat(sh);
   float ao=.3+.4*sat(map(q+n*.12)/.12)+.3*sat(map(q+n*.7)/.7);
   vec3 al=m<.5?vec3(.14,.34,.10):mix(vec3(.045,.20,.05),vec3(.15,.33,.06),fract(m*1.7));
   float gr=n3(q*vec3(16.,16.,16.));al*=.72+.56*gr;
   float rim=pow(1.-sat(dot(n,-rd)),3.);
   c=al*(sat(dot(n,L))*sh*3.4*vec3(1.15,1.05,.75)+ao*vec3(.42,.72,.5)+rim*ao*vec3(1.2,1.6,.7))+vec3(1,1,.8)*pow(sat(dot(reflect(rd,n),L)),28.)*.3*sh;
   c=mix(fog,c,exp(-max(t-d*.6,0.)*.05));}
  // envelope
  if(t0>0.){vec3 q=ro+rd*t0,n=normalize((q-EC)/(ER*ER));float fr=pow(1.-abs(dot(n,rd)),2.);float op=mix(.97,.1,ramp(-5.14,-5.42));
   float gr=smoothstep(.42,.6,fbm3(q*.23));vec3 ec=mix(vec3(.06,.20,.025),vec3(.03,.10,.012),gr*.7)*(sat(dot(n,L))*2.1+.5+fr*1.1);
   ec+=vec3(1,1,.8)*pow(sat(dot(reflect(rd,n),L)),34.)*.16;c=mix(c,ec,sat(op+fr*.5)*smoothstep(0.,3.,t0));}}
 c+=motes(p,.4,.04,vec3(.35,.5,.18));o=vec4(c,1);}
