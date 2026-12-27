const vec3 SUN=normalize(vec3(-.42,.27,-.85));
float terr(vec2 x){float r=length(x);float h=34.*n2(x/170.+3.7)+9.*n2(x/61.+1.3);
 h+=smoothstep(250.,1500.,r)*330.*pow(n2(x/520.+8.1),1.6);return h-22.;}
float gid,gh;
float crowns(vec3 p,float g,int lod){
 float C=8.2,d=p.y-g-1.;vec2 b=floor(p.xz/C-.5);gid=0.;gh=0.;
 for(int j=0;j<2;j++)for(int i=0;i<2;i++){vec2 c=b+vec2(i,j);vec3 h=h23(c);
  vec2 ce=(c+.5+.4*(h.xy-.5))*C;float ry=4.6+3.*h.z,rx=4.+1.3*h.x;
  vec3 q=vec3(p.x-ce.x,p.y-g-9.-5.*h.y,p.z-ce.y),r=vec3(rx,ry,rx);
  if(h.z>.8){r=vec3(3.1,8.5,3.1);r.xz*=1.-.45*sat(q.y/8.);}
  float k0=length(q/r),k1=length(q/(r*r));float e=k0*(k0-1.)/max(k1,1e-3);
  if(e<d){d=e;gid=h.x*7.+h.y*3.+floor(h.z*5.)*.0;gh=q.y/r.y;}}
 if(d<4.){d-=2.2*(n3(p*.62)-.4);if(lod>0)d-=1.1*(n3(p*1.7)-.4);if(lod>1){d-=.55*(n3(p*4.6)-.4);}if(lod>2)d-=.28*(n3(p*11.)-.4);}
 return d;}
float map(vec3 p,int lod){float g=terr(p.xz);float a=p.y-g-25.;if(a>5.)return a*.75;return crowns(p,g,lod);}
vec3 sky(vec3 rd){float s=max(dot(rd,SUN),0.);vec3 c=mix(vec3(.82,.47,.25),vec3(.10,.23,.46),pow(sat(rd.y*2.+.06),.55));
 float cl=fbm2(rd.xz/(rd.y+.12)*1.1+uT*.006);c=mix(c,vec3(.85,.55,.38),smoothstep(.48,.85,cl)*.6*smoothstep(0.,.12,rd.y));
 return c+vec3(1.4,.75,.3)*pow(s,14.)*.32+vec3(2.5,1.6,.8)*pow(s,260.)*.8+vec3(9,7,4)*smoothstep(.9995,.9998,s);}
void main(){vec2 p=scr();float k=ramp(2.55,1.2);float d=F*uW/3.556;
 float el=mix(.17,1.15,k),az=.25+uT*.012-.5*k;vec3 ta=vec3(0,terr(vec2(0))+17.,0);
 vec3 ro,rd;cam(p,az,el,d,ta,ro,rd);
 // open on the horizon, then settle on the hero crown
 {vec3 look=ta+vec3(0,d*.19*(1.-ramp(2.6,1.8)),0);vec3 w=normalize(look-ro),u=normalize(cross(w,vec3(0,1,0))),v=cross(u,w);rd=normalize(p.x*u+p.y*v+F*w);}
 ro.y=max(ro.y,terr(ro.xz)+28.*(1.-k));
 float t=1.,e=0.;bool hit=false;for(int i=0;i<170;i++){vec3 q=ro+rd*t;e=map(q,t<90.?2:t<350.?1:0);
  if(e<.0009*t){hit=true;break;}t+=e*.62;if(t>3200.||(rd.y>0.&&q.y>420.))break;}
 vec3 c=sky(rd);
 if(hit){vec3 q=ro+rd*t;int L=t<130.?3:2;map(q,L);float id=gid,hh=gh;vec2 h=vec2(max(.0011*t,.03),0);
  vec3 n=normalize(vec3(map(q+h.xyy,L)-map(q-h.xyy,L),map(q+h.yxy,L)-map(q-h.yxy,L),map(q+h.yyx,L)-map(q-h.yyx,L)));
  float sh=1.,s=.8;for(int i=0;i<16;i++){float m=map(q+n*.3+SUN*s,1);sh=min(sh,5.*m/s);s+=clamp(m,.6,7.);if(sh<.02||s>60.)break;}sh=sat(sh);
  float oc=sat(.25+.75*smoothstep(-1.1,.9,hh))*sat(.35+.8*sat(map(q+n*1.6,1)/1.6));
  float tx=n3(q*2.3)*.5+n3(q*6.5)*.5;
  vec3 al=mix(vec3(.045,.115,.018),vec3(.15,.24,.035),fract(id*3.7));al=mix(al,vec3(.27,.23,.04),step(.86,fract(id*5.1))*.75);al*=.55+.9*tx;
  float df=sat(dot(n,SUN)),bk=pow(sat(dot(rd,SUN)),3.)*sat(.5+.5*hh);
  c=al*(df*sh*vec3(7.5,5.2,3.)+oc*(.5+.5*n.y)*vec3(.9,1.25,1.6)+bk*sh*vec3(5,4.6,1.2)+oc*vec3(.18,.2,.1));
  c+=.05*pow(1.-sat(dot(n,-rd)),4.)*oc*vec3(1,.9,.7);}
 // height mist lit by the sun
 float tt=min(t,3200.);float g0=terr(vec2(0));float fy=.055;
 float hm=.0042*exp(-(ro.y-g0-8.)*fy)*(1.-exp(-tt*rd.y*fy))/(abs(rd.y)<1e-4?1e-4*fy:rd.y*fy);
 vec3 mp=ro+rd*min(tt,260.);hm*=.1+1.7*fbm2(mp.xz*.012+uT*.02);
 float fg=1.-exp(-(max(hm,0.)+tt*.00042)*(1.-.75*k));float s=max(dot(rd,SUN),0.);
 c=mix(c,mix(vec3(.26,.34,.44),vec3(.95,.55,.28),pow(s,3.)),fg*(hit?1.:.45));
 o=vec4(c,1);}
