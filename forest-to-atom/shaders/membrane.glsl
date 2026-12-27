// nanometres. Thylakoid membranes: lipid bilayer + pigment-protein complexes.
float mat_,mk;vec3 mc;const float LY=11.;
float cap(vec3 p,vec3 a,vec3 b,float r){vec3 q=p-a,s=b-a;return length(q-s*sat(dot(q,s)/dot(s,s)))-r;}
float protein(vec2 x,float y,vec2 id,float k){float r=length(x);float bd=max(r-5.6,abs(y)-4.2);if(bd>1.)return bd;
 float a=atan(x.y,x.x)+PI/6.;float sec=round(a/(PI/3.));float b=sec*PI/3.-PI/6.;vec2 c=vec2(cos(b),sin(b));
 vec2 q=x-c*3.1;float th=atan(q.y,q.x);float tilt=.12*y;q-=vec2(-c.y,c.x)*tilt;
 float d=max(length(q)-.95-.13*sin(th+y*4.2),abs(y)-2.9);
 vec3 o1=vec3(c*(3.4),3.3);float bl=length(vec3(x,y*1.3)-vec3(c*3.2,4.0+.5*sin(sec*2.)))-1.5;
 float b2=length(vec3(x,y*1.3)-vec3(c*3.0,-4.1))-1.4;d=smin(d,min(bl,b2),.9);
 if(d<1.)d-=.28*(n3(vec3(x,y)*1.5+id.xyx*7.)-.5);return d;}
float map(vec3 p){float k=round(p.y/LY);float y=p.y-k*LY-.55*sin(p.x*.13+k*2.+uT*.35)*cos(p.z*.11+uT*.27)*smoothstep(2.,14.,length(p.xz));
 float ay=abs(y);mat_=0.;mk=k;float D=LY*.5-ay+.6;if(ay>5.6)return max(ay-5.2,.25);
 vec2 g=p.xz+vec2(k*6.1,k*3.7);vec2 pi=round(g/14.5);vec3 ph=h23(pi+k*19.);bool he=k==0.&&pi==vec2(0);
 bool ex=he||ph.z<.62;if(k>.5){vec2 w=pi*14.5-vec2(k*6.1,k*3.7);if(w.y>-4.&&w.y<100.&&w.x>-10.&&w.x<.62*w.y+11.)ex=false;}vec2 px=g-pi*14.5-(he?vec2(0):(ph.xy-.5)*3.2);
 float dp=ex?protein(rot(he?0.:ph.x*6.)*px,y,pi,k):1e3;
 if(dp<D){D=dp;mat_=2.;mc=vec3(pi,k);}
 if(ay>3.3)return min(D,ay-2.75);
 float ls=.92;vec2 g0=g;g+=2.6*vec2(n2(g*.10+k*9.),n2(g*.10+40.+k*9.));vec2 li=round(g/ls);vec2 lc=li*ls-g+g0-pi*14.5-(he?vec2(0):(ph.xy-.5)*3.2);
 if(!(ex&&length(lc)<4.9)){vec3 h=h23(li+k*77.+(y>0.?0.:900.));float wb=.10*sin(uT*3.+h.x*30.);vec2 q=g-li*ls-(h.xy-.5)*.12;
  float hy=2.05+.16*(h.z-.5)+wb*.5;float e=length(vec3(q.x,ay-hy,q.y))-.40;if(e<D){D=e;mat_=1.;mc=vec3(h);}
  float ty=sat((ay-.15)/1.7);vec2 wv=vec2(sin(ay*5.+h.x*6.+uT*2.),cos(ay*4.4+h.y*6.+uT*1.7))*.07*(1.3-ty);
  vec2 tq=q-wv;tq.x=abs(tq.x)-.19;float tl=max(length(tq)-.10,max(.12-ay,ay-1.9));if(tl<D){D=tl;mat_=1.5;mc=vec3(h);}}
 else D=min(D,max(4.6-length(px),.12)+0.);
 return D;}
void main(){vec2 p=scr();float d=F*uW*1e9/3.556;float a=ramp(-6.9,-8.2);vec3 ro,rd;cam(p,.12+.42*a+.03*sin(uT*.4),.13+.34*sin(a*PI*.75),d,vec3(0),ro,rd);
 vec3 fog=mix(vec3(.012,.05,.045),vec3(.07,.20,.10),sat(.5+.7*rd.y));vec3 c=fog;vec3 L=normalize(vec3(-.4,.75,.55));
 float t=d*.04,e=0.;bool hit=false;float gl=0.;for(int i=0;i<140;i++){vec3 q=ro+rd*t;e=map(q);if(e<.0009*t+.0005){hit=true;break;}t+=e*.72;if(t>230.)break;}
 if(hit){vec3 q=ro+rd*t;map(q);float m=mat_;vec3 id=mc;float ep=max(.0008*t,.01);vec2 z=vec2(ep,0);
  vec3 n=normalize(vec3(map(q+z.xyy)-map(q-z.xyy),map(q+z.yxy)-map(q-z.yxy),map(q+z.yyx)-map(q-z.yyx)));
  float ao=.25+.35*sat(map(q+n*.35)/.35)+.4*sat(map(q+n*1.6)/1.6);
  float sh=1.,s=.3;for(int i=0;i<14;i++){float mm=map(q+n*.08+L*s);sh=min(sh,6.*mm/s);s+=clamp(mm,.25,1.5);if(sh<.02||s>9.)break;}sh=.25+.75*sat(sh);
  vec3 al=m>1.8?mix(vec3(.05,.30,.30),vec3(.08,.42,.17),fract(id.x*.37+id.y*.61+.2)):m>1.2?vec3(.55,.42,.12):mix(vec3(.75,.33,.12),vec3(.85,.55,.2),id.x);
  if(m>1.8)al*=.75+.5*n3(q*3.);
  float rim=pow(1.-sat(dot(n,-rd)),3.);
  c=al*(sat(dot(n,L))*sh*2.3*vec3(1.1,1.02,.88)+ao*vec3(.38,.55,.55)+rim*ao*vec3(.6,1.,.8))+vec3(1)*pow(sat(dot(reflect(rd,n),L)),36.)*.32*sh;
  c=mix(fog,c,exp(-max(t-d*.5,0.)*.014));}
 // chlorophyll glow at the heart of the hero complex
 float tc=max(dot(-ro,rd),0.);float b=length(ro+rd*tc);float pu=.8+.2*sin(uT*3.);float vis=hit&&t<tc-1.?.75:1.;
 c+=vec3(.25,1.,.22)*pu*vis*(.7*exp(-b*b*.45)+.3*exp(-b*.55))*ramp(-7.1,-7.9);
 c+=motes(p,.4,.035,vec3(.3,.5,.3));o=vec4(c,1);}
