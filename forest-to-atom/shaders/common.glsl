#version 300 es
precision highp float; precision highp int;
uniform vec2 uR,uJ; uniform float uT,uP,uW; out vec4 o;
#define PI 3.14159265
#define F 1.8
uint uh(uint x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
float uf(uint x){return float(x>>8)/16777216.;}
uint i2(ivec2 p){return uh(uint(p.x)*73856093u^uint(p.y)*19349663u);}
uint i3(ivec3 p){return uh(uint(p.x)*73856093u^uint(p.y)*19349663u^uint(p.z)*83492791u);}
float h2(vec2 p){return uf(i2(ivec2(floor(p))));}
float h3(vec3 p){return uf(i3(ivec3(floor(p))));}
vec2 h22(vec2 p){uint a=i2(ivec2(floor(p)));return vec2(uf(a),uf(uh(a+17u)));}
vec3 h23(vec2 p){uint a=i2(ivec2(floor(p)));return vec3(uf(a),uf(uh(a+17u)),uf(uh(a+91u)));}
vec3 h33(vec3 p){uint a=i3(ivec3(floor(p)));return vec3(uf(a),uf(uh(a+17u)),uf(uh(a+91u)));}
float n2(vec2 x){vec2 i=floor(x),f=x-i;f=f*f*(3.-2.*f);
 return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float n3(vec3 x){vec3 i=floor(x),f=x-i;f=f*f*(3.-2.*f);
 return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
 mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm2(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n2(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s;}
float fbm3(vec3 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*n3(p);p=p*2.03+5.1;a*=.5;}return s;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float sat(float x){return clamp(x,0.,1.);}
// falling ramp for P: 0 at a, 1 at b (b<a: zooming in)
float ramp(float a,float b){return smoothstep(0.,1.,(uP-a)/(b-a));}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
vec2 scr(){return ((gl_FragCoord.xy+uJ)*2.-uR)/uR.y;}
// voronoi: x border distance, y cell hash, zw centre offset
vec4 voro(vec2 x){vec2 n=floor(x),f=x-n,mg,mr;float md=9.;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=vec2(i,j),r=g+.12+.76*h22(n+g)-f;float d=dot(r,r);if(d<md){md=d;mr=r;mg=g;}}
 md=9.;for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){vec2 g=mg+vec2(i,j),r=g+.12+.76*h22(n+g)-f;vec2 e=r-mr;if(dot(e,e)>1e-5)md=min(md,dot(.5*(mr+r),normalize(e)));}
 return vec4(md,h2(n+mg+37.),mr);}
void cam(vec2 p,float az,float el,float d,vec3 ta,out vec3 ro,out vec3 rd){
 vec3 w=-vec3(sin(az)*cos(el),sin(el),cos(az)*cos(el));ro=ta-w*d;
 vec3 u=normalize(cross(w,vec3(0,1,0))),v=cross(u,w);rd=normalize(p.x*u+p.y*v+F*w);}
vec2 sph(vec3 ro,vec3 rd,vec3 c,float r){vec3 q=ro-c;float b=dot(q,rd),h=b*b-dot(q,q)+r*r;if(h<0.)return vec2(-1);h=sqrt(h);return vec2(-b-h,-b+h);}
// soft floating motes (screen-space, infinite zoom)
vec3 motes(vec2 p,float dens,float sz,vec3 col){vec3 s=vec3(0);for(int i=0;i<5;i++){float z=fract(float(i)/5.-uP*1.1+uT*.01);
 float sc=mix(7.,.7,z);vec2 q=p*sc+float(i)*17.3+vec2(uT*.05,uT*.03);vec2 c=floor(q);vec3 h=h23(c+float(i)*31.);
 if(h.z<dens){float r=length(q-c-.25-.5*h.xy);s+=col*smoothstep(sz,sz*.2,r)*sin(z*PI)*sin(z*PI)*(.5+.5*sin(uT*2.+h.x*40.));}}return s;}
