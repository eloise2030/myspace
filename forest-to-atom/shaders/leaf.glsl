// metres. Layered canopy parting around one hero leaf, then the leaf surface itself.
const float HL=.17;
float hw(float x){x=sat(x);return .29*pow(sin(PI*pow(x,.78)),.85)*(1.-.25*x);}
float leafSd(vec2 q){float w=hw(q.x)+.004*abs(fract(q.x*26.)-.5);float e=max(-q.x,q.x-1.);return max((abs(q.y)-w)*.8,e);}
vec2 veins(vec2 q){float a=abs(q.y);float mid=smoothstep(.013*(1.15-q.x),.002,a);
 float s=(q.x-a*.62+a*a*.5)/.088+(q.y>0.?.5:0.);float dv=abs(fract(s)-.5)*.088;
 float wv=.0042*(1.-.75*a/max(hw(q.x),.02));float sec=smoothstep(wv,wv*.2,dv);return vec2(max(mid,sec*.8),dv);}
vec3 bg(vec2 w){float a=n2(w*3.);return vec3(.012,.03,.008)+vec3(.05,.09,.012)*a*a;}
float bigLight(vec2 w){return .35+1.1*smoothstep(.25,.75,fbm2(w*.55+3.))*(.55+.9*n2(w*3.1+uT*.05));}
vec4 layer(vec2 w,float cs,float hz,float seed,float b,float dens,float hole,float lit){
 vec4 r=vec4(0);vec2 g=w/cs,ic=floor(g);float best=-1.;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 c=ic+vec2(i,j);vec3 h=h23(c+seed*57.);if(h.z>dens)continue;
  vec2 ce=(c+.5+.7*(h.xy-.5))*cs;if(length(ce)<hole)continue;vec3 h4=h23(c+seed*57.+500.);
  vec2 q=rot(h4.x*6.283+.12*sin(uT*1.1+h.x*9.))*(w-ce);float L=cs*(1.05+.5*h4.y);q/=L;q.y/=.55+.45*h4.z;q.x+=.5;
  float sd=leafSd(q);float bb=b/L+.004;float al=smoothstep(bb,-bb,sd);if(al<.01)continue;al*=min(1.,.5/(bb+.01)*.5+.3);
  if(h4.y<best&&r.a>.5)continue;best=h4.y;
  float v=b/L>.05?0.:veins(q).x;float side=q.y>0.?1.:-1.;
  vec3 a=mix(vec3(.05,.15,.015),vec3(.17,.32,.03),h.x*h.x);
  float df=.35+.95*sat(.45+.55*sin(h4.x*6.28+1.)+side*.28*(h.y-.3));
  vec3 cc=a*df*2.3+v*vec3(.10,.14,.03)*df;cc+=vec3(.5,.55,.35)*pow(sat(1.-abs(q.y-.06*side)*9.),3.)*.12*h.y;
  cc*=lit;r=vec4(mix(r.rgb,cc,al),max(r.a,al));}
 return r;}
float bump(vec2 q,float px){vec2 v=veins(q);float h=-v.x*.010;h+=.010*sqrt(sat(v.y/.044));
 vec2 wq=q+.004*vec2(n2(q*60.),n2(q*60.+9.));vec4 a=voro(wq*52.);h+=.0022*smoothstep(0.,.16,a.x)*smoothstep(.006,.002,px);
 vec4 b=voro(wq*250.);h+=.00042*smoothstep(0.,.2,b.x)*smoothstep(.0016,.0005,px);return h;}
void main(){vec2 p=scr();float d=F*uW/3.556;vec2 w0=p*uW/3.556;float px=uW/uR.x/HL;
 vec3 c=vec3(0);float A=0.;float az=.2*sin(uT*.1);
 // leaves in front of the hero
 if(uP>-1.15)for(int i=0;i<9;i++){float hz=4.4*pow(.62,float(i));float z=d-hz;if(z<.05*d+.02)continue;
  float coc=.035*hz/z;vec2 w=p*z/F+hz*vec2(.05,.03);float b=min(coc*z/F,.055);
  float ap=.105+hz*.16;vec4 l=layer(w,.15,hz,float(i)+1.,b,.42,ap,bigLight(w)*1.15);
  float nf=smoothstep(.05*d+.02,.25*d+.05,z);l.a*=nf;c+=(1.-A)*l.a*l.rgb;A+=(1.-A)*l.a;if(A>.98)break;}
 // hero leaf
 if(A<.98){vec2 w=w0;float dw=0.;vec3 dn=vec3(0,0,1);float dr=0.;
  for(int i=0;i<5;i++){vec3 s=i==0?vec3(.021,.0105,.0042):i==1?vec3(-.026,-.008,.003):i==2?vec3(-.012,.017,.0019):i==3?vec3(.0105,-.0125,.0015):vec3(.035,-.016,.0034);
   vec2 e=(w0-s.xy)/s.z;float r=dot(e,e);if(r<1.){dn=vec3(e,sqrt(1.-r));w=s.xy+(w0-s.xy)*(.45+.4*r);dr=smoothstep(1.,.93,r);}
   else dw=max(dw,smoothstep(1.5,1.,length(e-vec2(.25,-.3)))); }
  vec2 q=rot(.45)*w/HL+vec2(.49,.127);float sd=leafSd(q);float al=smoothstep(px*1.5,-px*1.5,sd);
  if(al>0.){float ee=max(px*1.2,.00025);float h0=bump(q,px);vec2 gr=vec2(bump(q+vec2(ee,0),px)-h0,bump(q+vec2(0,ee),px)-h0)/ee;
   vec3 n=normalize(vec3(-gr*1.5*vec2(1),1.));n.xy=n.xy*rot(.45);
   vec2 v=veins(q);vec2 wq=q+.004*vec2(n2(q*60.),n2(q*60.+9.));vec4 a=voro(wq*52.),b=voro(wq*250.);
   float t1=smoothstep(.055,.012,a.x)*smoothstep(.006,.002,px),t2=smoothstep(.06,.015,b.x)*smoothstep(.0016,.0004,px);
   float net=max(max(v.x,t1*.6),t2*.42);
   vec3 g=mix(vec3(.05,.17,.014),vec3(.10,.27,.022),fbm2(q*9.));g*=.86+.28*a.y*smoothstep(.006,.002,px);g*=.86+.3*b.y*smoothstep(.0016,.0005,px);
   if(px<.0003){vec4 e=voro(q*3000.);g*=1.+(.55*smoothstep(0.,.25,e.x)-.35+.25*e.y)*smoothstep(.0002,.00004,px);}
   g=mix(g,vec3(.30,.47,.11),net);
   float dap=mix(.45+.95*smoothstep(.35,.62,fbm2(w*14.+uT*.03)),1.1,ramp(-1.,-2.));vec3 L=normalize(vec3(-.55,.6,.75));
   float df=sat(dot(n,L));vec3 H=normalize(L+vec3(0,0,1));
   vec3 cc=g*(df*2.9*dap*vec3(1.1,1.02,.8)+vec3(.32,.42,.4))+g*net*.8*dap+vec3(.9,1,.85)*pow(sat(dot(n,H)),38.)*.16*dap;
   cc*=1.-.45*dw*(1.-dr);
   if(dr>0.){float sp=pow(sat(dot(dn,normalize(vec3(-.42,.5,.72)))),160.);float ca=pow(sat(dot(dn.xy,normalize(vec2(.55,-.6)))),2.)*(1.-dn.z);
    cc=mix(cc,cc*(.55+1.9*ca+.35*dn.z)+vec3(5)*sp+vec3(.5,.62,.7)*pow(1.-dn.z,3.)*.35,dr);}
   c+=(1.-A)*al*cc;A+=(1.-A)*al;}}
 // leaves behind
 if(A<.98)for(int i=0;i<8;i++){float hz=-.05-.10*float(i)*(1.+.25*float(i));float z=d-hz;float b=min(.05*-hz/z*z/F,.05);
  vec2 w=p*z/F-hz*vec2(.1,.2);vec4 l=layer(w,.155,hz,float(i)+20.,b,.8,0.,bigLight(w)*exp(hz*1.1)*.75);
  c+=(1.-A)*l.a*l.rgb;A+=(1.-A)*l.a;if(A>.98)break;}
 c+=(1.-A)*bg(w0);o=vec4(c,1);}
