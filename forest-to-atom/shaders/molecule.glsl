// angstroms. Chlorophyll a, ball and stick, analytic spheres/cylinders.
uniform vec4 uA[96];uniform vec4 uB[110];uniform int uNA,uNB; // uB: i, j, order, -
vec3 col(float k){return k<.5?vec3(.10,.115,.13):k<1.5?vec3(.10,.22,.85):k<2.5?vec3(.85,.07,.05):k<3.5?vec3(.75,.77,.78):vec3(.16,.62,.12);}
float rad(float k){return k<.5?.36:k<1.5?.39:k<2.5?.37:k<3.5?.22:.66;}
float cyl(vec3 ro,vec3 rd,vec3 a,vec3 b,float r,out vec3 n){vec3 ba=b-a,oa=ro-a;float bb=dot(ba,ba),bd=dot(ba,rd),bo=dot(ba,oa),A=bb-bd*bd,B=bb*dot(oa,rd)-bo*bd,C=bb*dot(oa,oa)-bo*bo-r*r*bb,h=B*B-A*C;
 if(h<0.)return -1.;float t=(-B-sqrt(h))/A,y=bo+t*bd;if(y<0.||y>bb)return -1.;n=(oa+rd*t-ba*y/bb)/r;return t;}
float trace(vec3 ro,vec3 rd,out vec3 n,out float k,out float ring,bool bonds){float T=1e4;k=-1.;ring=0.;
 for(int i=0;i<uNA;i++){float r=rad(uA[i].w);vec2 s=sph(ro,rd,uA[i].xyz,r);if(s.x>.02&&s.x<T){T=s.x;k=uA[i].w;n=(ro+rd*T-uA[i].xyz)/r;}}
 if(bonds)for(int i=0;i<uNB;i++){vec3 a=uA[int(uB[i].x)].xyz,b=uA[int(uB[i].y)].xyz,m;float tt=cyl(ro,rd,a,b,uB[i].z,m);if(tt>.02&&tt<T){T=tt;vec3 q=ro+rd*tt;k=length(q-a)<length(q-b)?uA[int(uB[i].x)].w:uA[int(uB[i].y)].w;n=m;if(k>3.5)k=1.;}}
 return T;}
void main(){vec2 p=scr();float d=F*uW*1e10/3.556;float a=ramp(-8.3,-9.4);vec3 ro,rd;cam(p,.95-.65*a+.05*sin(uT*.35),.25+.32*a,d,vec3(0),ro,rd);
 vec3 bg=mix(vec3(.004,.022,.024),vec3(.022,.10,.06),sat(.45+.5*rd.y+.3*rd.x));
 bg+=vec3(.05,.13,.07)*pow(fbm3(rd*3.2+vec3(0,uT*.03,0)),2.)*1.4;
 vec3 c=bg,L=normalize(vec3(-.5,.75,.6)),n;float k,rg;float T=1e4;
 T=trace(ro,rd,n,k,rg,true);
 if(T<9e3){vec3 q=ro+rd*T;float ao=1.;for(int i=0;i<uNA;i++){vec3 v=uA[i].xyz-q;float r=rad(uA[i].w),l2=dot(v,v);if(l2>r*r*1.02&&l2<9.)ao*=1.-sat(dot(n,v)/sqrt(l2))*min(r*r/l2,1.)*.85;}
  vec3 m;float kk,r2;float sh=trace(q+n*.02,L,m,kk,r2,true)<9e3?.2:1.;vec3 al=col(k);
  float rr=length(q);float cj=smoothstep(5.2,4.6,rr)*smoothstep(.9,.0,abs(q.z)); // conjugated ring energy ripple
  float wv=pow(.5+.5*sin(rr*2.2-uT*5.),6.)*cj;
  float fr=pow(1.-sat(dot(n,-rd)),3.);vec3 R=reflect(rd,n);
  c=al*(sat(dot(n,L))*sh*2.8+ao*vec3(.55,.8,.75)*(.6+.4*n.y))+vec3(1)*(pow(sat(dot(R,L)),70.)*1.1*sh+.05*smoothstep(.2,.6,R.y)*ao)+fr*ao*vec3(.18,.5,.32);
  c+=vec3(.12,.9,.25)*wv*.55;
  if(k>3.5)c+=vec3(.04,.22,.03)*(.6+.4*sin(uT*3.));
  c=mix(bg,c,exp(-max(T-d,0.)*.03));}
 float tc=max(dot(-ro,rd),0.),b=length(ro+rd*tc);c+=vec3(.12,.6,.16)*(.16*exp(-b*.45)+.22*exp(-b*b*1.1))*(T<tc-1.5?.4:1.);
 c+=motes(p,.45,.03,vec3(.25,.6,.4));o=vec4(c,1);}
