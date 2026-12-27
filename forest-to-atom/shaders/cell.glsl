// micrometres. Mesophyll cells with chloroplasts lining the walls.
const vec4 CE[8]=vec4[8](vec4(5,-4,-21.3,24),vec4(-39,14,-30,22),vec4(36,30,-44,24),vec4(-14,-46,-38,21),vec4(52,-18,-30,20),vec4(-24,46,-64,25),vec4(28,-52,-72,26),vec4(-62,-24,-76,27));
float cid;float ell(vec3 q,vec3 n,float a,float b){float y=dot(q,n);float x=length(q-n*y);vec2 r=vec2(x/a,y/b);float k=length(r);return (k-1.)*b*.8;}
float map(vec3 p){float D=1e3;cid=0.;float dh=ell(p,normalize(-CE[0].xyz),3.1,1.7);if(dh<D){D=dh;cid=.5;}
 for(int m=0;m<8;m++){vec3 q=p-CE[m].xyz;float r=length(q),R=CE[m].w-2.8;float sh=abs(r-R)-2.9;if(sh>1.2){D=min(D,sh);continue;}
  q.xz=rot(.05*sin(uT*.25+float(m)))*q.xz; // cytoplasmic drift
  float S=6.6;vec3 b=floor(q/S-.5);for(int i=0;i<8;i++){vec3 c=b+vec3(i&1,(i>>1)&1,i>>2);vec3 h=h33(c+float(m)*50.);
   vec3 ce=(c+.5+.35*(h-.5))*S;float l=length(ce);if(abs(l-R)>3.1)continue;vec3 n=ce/l;ce=n*(R+.5*(h.x-.5));
   if(m==0&&length(ce+CE[0].xyz)<6.4)continue;float e=ell(q-ce,n,2.5+.7*h.y,1.35+.3*h.z);if(e<D){D=e;cid=h.x*.9+.05;}}}
 return D;}
void main(){vec2 p=scr();float d=F*uW*1e6/3.556;vec3 ro,rd;cam(p,.22*(1.-ramp(-4.4,-5.3))+.04*sin(uT*.3),.14,d,vec3(0),ro,rd);
 vec3 gl=mix(vec3(.05,.12,.05),vec3(.35,.55,.18),sat(.5+.45*rd.y+.25*rd.x));vec3 c=gl*.55;
 float t=.4,e;bool hit=false;for(int i=0;i<80;i++){e=map(ro+rd*t);if(e<.004+.0007*t){hit=true;break;}t+=e*.85;if(t>170.)break;}
 vec3 L=normalize(vec3(-.4,.7,.6));
 if(hit){vec3 q=ro+rd*t;map(q);float id=cid;vec2 h=vec2(.03,0);vec3 n=normalize(vec3(map(q+h.xyy)-map(q-h.xyy),map(q+h.yxy)-map(q-h.yxy),map(q+h.yyx)-map(q-h.yyx)));
  float df=sat(dot(n,L)),rim=pow(1.-sat(dot(n,-rd)),2.5);float gr=smoothstep(.42,.6,fbm3(q*2.3+id*9.));
  float ao=.45+.55*sat(map(q+n*1.4)/1.4);
  vec3 al=mix(vec3(.035,.15,.018),vec3(.09,.24,.03),id);al=mix(al,al*.45,gr*.7);
  c=al*(df*2.1*vec3(1.1,1.05,.8)+ao*vec3(.4,.6,.4)+rim*1.1)+vec3(1,1,.8)*pow(sat(dot(reflect(rd,n),L)),34.)*.16;c=mix(gl*.55,c,exp(-t*.011));}
 // walls and cytoplasm as glass shells (far to near)
 for(int m=7;m>=0;m--){vec2 s=sph(ro,rd,CE[m].xyz,CE[m].w);if(s.y<0.)continue;
  for(int k=1;k>=0;k--){float tt=k==1?s.y:s.x;if(tt<0.||(hit&&tt>t))continue;vec3 q=ro+rd*tt,n=(q-CE[m].xyz)/CE[m].w;float fr=pow(1.-abs(dot(n,rd)),2.2);
   float fd=smoothstep(.5,5.,tt)*exp(-tt*.012);float fi=.5+.5*n3(q*.9);c=mix(c,vec3(.50,.74,.30)*(.55+.6*sat(n.y*.5+.5)),sat(.04+.62*fr*fi)*fd);
   c+=vec3(1,1,.85)*pow(sat(dot(reflect(rd,n*(k==1?-1.:1.)),L)),70.)*.18*fd;}
  float ch=(hit?min(s.y,t):s.y)-max(s.x,0.);if(ch>0.)c=mix(c,vec3(.17,.33,.09),1.-exp(-ch*.0065));}
 c+=motes(p,.35,.05,vec3(.25,.35,.12));o=vec4(c,1);}
