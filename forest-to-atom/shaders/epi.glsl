// micrometres. Epidermis with stomata; alpha = 0 where the hero pore opens.
vec4 stoma(vec2 q,float op){ // height, mask, pore, guard param
 float a=21.,b=14.5;float e=length(q/vec2(a,b));float pr=length(q/vec2(11.5,1.2+5.4*op));
 float mask=smoothstep(1.04,.98,e);float t=sat((pr-1.)/(max(pr-1.,0.)+max(1.-e,0.)*1.6+1e-4));
 float h=sqrt(sat(4.*t*(1.-t)));float seam=smoothstep(.0,1.5,abs(q.y))+step(abs(q.x),10.);h*=mix(.55,1.,sat(seam));
 return vec4(h*7.,mask,smoothstep(1.06,.97,pr),t);}
float OP;float gM,gPore,gId,gB,gT;
float H(vec2 x){vec2 w=x+vec2(fbm2(x*.055)-.5,fbm2(x*.055+31.)-.5)*34.;
 vec4 v=voro(w/47.);gB=v.x;gId=v.y;float h=7.*sqrt(1.-pow(1.-sat(v.x*2.8),2.));gM=0.;gPore=0.;gT=0.;
 vec4 s=stoma(rot(.22)*x,OP);float near=length(x);
 vec2 ic=floor(x/125.);for(int j=0;j<2;j++)for(int i=0;i<2;i++){vec2 c=floor(x/125.-.5)+vec2(i,j);vec3 r=h23(c+3.);vec2 ce=(c+.5+.45*(r.xy-.5))*125.;if(length(ce)<75.)continue;
  vec2 q=x-ce;if(dot(q,q)<600.)s=stoma(rot(r.z*3.1)*q,.35+.4*r.x);}
 float ed=s.y;h=mix(h,s.x-1.,ed);gM=ed;gPore=s.z*ed;gT=s.w;return h;}
void main(){vec2 p=scr();vec2 x=p*uW*1e6/3.556;float px=uW*1e6/uR.x;OP=mix(.12,1.,ramp(-3.35,-4.1));OP+=.03*sin(uT*1.5);
 float e=max(px,.25);float hx=H(x+vec2(e,0)),hy=H(x+vec2(0,e)),h=H(x);
 float m=gM,po=gPore,id=gId,b=gB,t=gT;vec3 n=normalize(vec3(-(hx-h)/e,-(hy-h)/e,1.15));
 vec3 L=normalize(vec3(-.55,.55,.62)),Hh=normalize(L+vec3(0,0,1));
 vec3 g=mix(vec3(.06,.19,.025),vec3(.12,.28,.045),id);g*=.8+.4*fbm2(x*.12);
 g+=vec3(.03,.06,.012)*smoothstep(.4,.7,fbm2(x*.3+id*20.));
 vec4 k=voro(x/4.6+3.);float cp=smoothstep(.08,.25,k.x);
 vec3 gg=mix(vec3(.16,.36,.05),vec3(.05,.25,.02),cp*.9);gg=mix(gg,vec3(.2,.38,.07),smoothstep(.2,.02,t));g=mix(g,gg,m);
 float wall=smoothstep(.055,.0,b)*(1.-m);g=mix(g,vec3(.20,.36,.09),wall*.7);
 float df=sat(dot(n,L));vec3 c=g*(df*1.9*vec3(1.08,1,.82)+vec3(.35,.45,.42)*(.4+.6*n.z));
 c+=vec3(1,1,.9)*(pow(sat(dot(n,Hh)),60.)*.28+pow(sat(dot(n,Hh)),9.)*.025)*(.6+.6*n2(x*.6));
 c+=g*g*2.*pow(1.-n.z,2.);
 c+=vec3(.02,.03,.03)*(fbm2(x*1.7)-.5)*smoothstep(.3,.05,px)*3.;
 float shade=smoothstep(0.,.12,t);c*=mix(1.,mix(.35,1.,shade),m);
 float hero=step(length(x),30.);c=mix(c,vec3(.004,.012,.004),po*(1.-hero));
 o=vec4(c*(1.-po*hero),1.-po*hero);}
