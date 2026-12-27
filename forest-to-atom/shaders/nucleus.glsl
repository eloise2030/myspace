// femtometres. Mg-24: 12 protons, 12 neutrons.
uniform vec4 uN[24];
float map(vec3 p,out float w){float d=1e3;float a=0.,b=0.;for(int i=0;i<24;i++){float e=length(p-uN[i].xyz)-.86;d=smin(d,e,.22);float k=exp(-e*9.);a+=k*uN[i].w;b+=k;}w=a/max(b,1e-9);return d;}
void main(){vec2 p=scr();float W=uW*1e15,d=F*W/3.556;vec3 ro,rd;cam(p,uT*.22,.3+.1*sin(uT*.3),d,vec3(0),ro,rd);
 float rp=length(p);vec3 c=vec3(.004,.005,.014)+vec3(.05,.02,.03)*exp(-rp*1.4);
 float tc=dot(-ro,rd),b=length(ro+rd*tc);float pu=.9+.1*sin(uT*4.);
 c+=pu*(vec3(1.,.42,.16)*.35*exp(-max(b-3.,0.)*.75)+vec3(.45,.3,1.)*.18*exp(-max(b-3.,0.)*.22));
 c+=vec3(1.,.6,.3)*.12*pow(n3(vec3(normalize(p+1e-5)*5.,uT*.8-b*.35)),3.)*exp(-b*.12)*3.;
 vec2 s=sph(ro,rd,vec3(0),5.2);if(s.x>0.){float t=s.x,w;bool hit=false;for(int i=0;i<60;i++){float e=map(ro+rd*t,w);if(e<.004){hit=true;break;}t+=e*.9;if(t>s.y)break;}
  if(hit){vec3 q=ro+rd*t;float x;vec2 h=vec2(.01,0);vec3 n=normalize(vec3(map(q+h.xyy,x)-map(q-h.xyy,x),map(q+h.yxy,x)-map(q-h.yxy,x),map(q+h.yyx,x)-map(q-h.yyx,x)));
   vec3 L=normalize(ro/d+vec3(-.6,.9,.2));w=smoothstep(.35,.65,w);vec3 al=mix(vec3(.10,.24,.62),vec3(.80,.10,.035),w);
   float ao=sat(map(q+n*.5,x)/.5)*.7+.3;ao*=.35+.65*smoothstep(1.6,3.9,length(q));float fr=pow(1.-sat(dot(n,-rd)),2.2);
   float sw=pow(n3(q*2.1+vec3(0,uT*.9,uT*.6)),2.);
   c=al*(sat(dot(n,L))*1.5+.3)*ao+al*sw*1.5+fr*mix(vec3(.3,.6,1.6),vec3(1.8,.7,.2),w)*.75*ao+vec3(1)*pow(sat(dot(reflect(rd,n),L)),45.)*.55;
   c+=vec3(1.,.35,.1)*.5*(1.-ao);}}
 c+=motes(p,.5,.025,vec3(.9,.55,.35));o=vec4(c,1);}
