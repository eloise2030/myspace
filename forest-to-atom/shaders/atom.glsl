// picometres. Electron probability cloud of magnesium, then the emptiness inside.
void main(){vec2 p=scr();float W=uW*1e12,d=F*W/3.556;vec3 ro,rd;cam(p,.3+uT*.10,.35,d,vec3(0),ro,rd);
 float tc=dot(-ro,rd);float b=length(ro+rd*tc);float dz=h2(gl_FragCoord.xy+floor(uT*24.)*7.);
 vec3 c=vec3(.003,.006,.016)+vec3(.01,.02,.05)*exp(-dot(p,p)*.6);
 vec3 s=vec3(0);float lo=W*.004,hi=W*1.6;const int N=36;float g=pow(hi/lo,1./float(N));
 for(int i=0;i<N;i++){float x=lo*pow(g,float(i)+dz),dx=x*(g-1.);for(int j=0;j<2;j++){float t=tc+(j==0?x:-x);if(t<0.)continue;
  vec3 q=ro+rd*t;float r=length(q);vec3 u=q/r;u.xy=rot(.5)*u.xy;
  float p2=r*r*exp(-r*.150)*.021; // 2p, peaks near 13 pm
  float s1=exp(-r*.40)*.26; // 1s
  float s3=exp(-pow((r-105.)/38.,2.))*.045*(.3+1.4*n3(q*.045+uT*.25)); // outer shell
  vec3 l=pow(abs(u),vec3(7.));
  vec3 e=vec3(1.,.38,.16)*l.x*p2+vec3(.16,.9,.55)*l.y*p2+vec3(.28,.42,1.)*l.z*p2+vec3(.75,.85,1.)*s1+vec3(.22,.50,1.)*s3;
  e*=.55+.9*n3(q*28./W+uT*.6);
  s+=e*dx/W*exp(-pow(max(log(W*.10/r),0.),2.)*.22);}}
 float fade=mix(1.,.42,ramp(-9.9,-10.5))*mix(1.,.02,ramp(-10.6,-11.5));c+=s*3.4*fade;
 // probability sparks: electrons are never "somewhere", only likely
 float cl=dot(s,vec3(.33));vec3 mt=vec3(0);for(int i=0;i<9;i++){float z=fract(float(i)/9.-uP*.9);float sc=mix(16.,1.1,z);vec2 q=p*sc+float(i)*13.7;vec2 cc=floor(q);
  float fr=floor(uT*7.+h2(cc+5.)*7.);vec3 h=h23(cc+fr*3.+float(i)*71.);vec2 e=q-cc-.2-.6*h.xy;float ph=fract(uT*7.+h2(cc+5.)*7.);
  float r=length(e);if(h.z<.5)mt+=mix(vec3(.4,.7,1.),vec3(1.,.75,.5),h.x)*exp(-r*r*900.)*sin(ph*PI)*sin(z*PI);}
 vec3 tn=s/(cl+1e-3);for(int i=0;i<4;i++){float sc=26.+float(i)*9.;vec2 q=rot(float(i)*.7)*p*sc;vec2 cc=floor(q);float ps=uT*3.+h2(cc+float(i)*9.)*9.;vec3 h=h23(cc+floor(ps)*13.+float(i)*50.);
  float r=length(q-cc-.25-.5*h.xy);mt+=.0;c+=tn*tn*step(h.z,sat(cl*3.2)*.85)*exp(-r*r*70.)*sin(fract(ps)*PI)*.75*fade;}
 c+=mt*(1.1*sat(cl*2.2)+.16*ramp(-10.6,-11.6));
 // nucleus: far too small to see, so shown as a beacon
 float rp=length(p),bs=mix(.0,1.,ramp(-9.9,-10.8));float sz=.006+3.5e-3/W*3.556*.5;
 c+=bs*(vec3(1.,.72,.42)*(exp(-rp*rp/(sz*sz))*5.+.018/(rp+.02)*.22+.10*exp(-rp*5.)));
 o=vec4(c,1);}
