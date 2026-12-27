// Timeline: [seconds, log10(view width in metres)]
const KEY=[[-6,2.74],[0,2.70],[3,2.55],[8,1.15],[11,.05],[14,-.85],[17.5,-1.75],[20.5,-2.75],[24,-3.85],[26.5,-4.55],[29.5,-5.08],[32.5,-5.7],[36,-6.55],[39.5,-7.4],[43,-8.25],[46.5,-9.0],[49.5,-9.7],[52.5,-10.5],[55,-12.0],[57,-13.1],[59,-13.62],[63,-13.74]];
const END=63;
function pAt(t){ // monotone cubic
 const K=KEY,n=K.length;t=Math.max(K[0][0],Math.min(K[n-1][0],t));let i=0;while(i<n-2&&t>K[i+1][0])i++;
 const s=j=>(K[j+1][1]-K[j][1])/(K[j+1][0]-K[j][0]);
 const m=j=>{if(j==0)return s(0);if(j==n-1)return 0;const a=s(j-1),b=s(j),h0=K[j][0]-K[j-1][0],h1=K[j+1][0]-K[j][0];if(a*b<=0)return 0;const w1=2*h1+h0,w2=h1+2*h0;return (w1+w2)/(w1/a+w2/b);};
 const h=K[i+1][0]-K[i][0],u=(t-K[i][0])/h,u2=u*u,u3=u2*u;
 return (2*u3-3*u2+1)*K[i][1]+(u3-2*u2+u)*h*m(i)+(-2*u3+3*u2)*K[i+1][1]+(u3-u2)*h*m(i+1);}
// name, from P, fade-in range [a,b]
const SC=[['forest',null],['leaf',[1.35,.75]],['epi',[-2.65,-3.05]],['cell',null],['chloro',[-5.0,-5.2]],['membrane',[-6.75,-7.1]],['molecule',[-8.15,-8.5]],['atom',[-9.35,-9.75]],['nucleus',[-12.75,-13.15]]];
const CAP=[
 [3.2,1.25,'숲','햇빛을 받은 나무들이 숨을 쉽니다'],
 [1.05,-.55,'잎','한 그루에 수만 장, 그중 단 하나'],
 [-.8,-2.6,'잎맥','물과 당분이 오가는 길'],
 [-2.95,-4.2,'기공','이산화탄소가 드나드는 잎의 문'],
 [-4.4,-5.0,'엽육세포','초록 알갱이 하나하나가 엽록체'],
 [-5.3,-6.7,'엽록체','빛을 양분으로 바꾸는 공장'],
 [-7.0,-8.1,'틸라코이드 막','두께 약 4 nm, 빛을 붙잡는 막'],
 [-8.45,-9.4,'엽록소','숲이 초록인 이유, 이 분자 하나'],
 [-9.7,-10.75,'마그네슘 원자','엽록소 한가운데의 원자, 구름은 전자가 있을 확률'],
 [-11.1,-12.6,'텅 빈 공간','원자핵의 지름은 원자의 수만 분의 1'],
 [-13.2,-15,'원자핵','양성자 12개, 중성자 12개']];
const ss=(a,b,x)=>{x=Math.max(0,Math.min(1,(x-a)/(b-a)));return x*x*(3-2*x);};
let gl,cv,out,cx,PR={},FB={},W,H,mol,nuc,OW,OH;
function prog(fs){const v='#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}';
 const mk=(ty,s)=>{const q=gl.createShader(ty);gl.shaderSource(q,s);gl.compileShader(q);if(!gl.getShaderParameter(q,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(q));return q;};
 const p=gl.createProgram();gl.attachShader(p,mk(gl.VERTEX_SHADER,v));gl.attachShader(p,mk(gl.FRAGMENT_SHADER,fs));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
 const c={};return{p,u:n=>c[n]??(c[n]=gl.getUniformLocation(p,n))};}
function fbo(w,h,mip){const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA16F,w,h,0,gl.RGBA,gl.HALF_FLOAT,null);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,mip?gl.LINEAR_MIPMAP_LINEAR:gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return{t,f};}
const BLIT=`#version 300 es
precision highp float;uniform sampler2D T;uniform vec2 uR;uniform float uX,uK;uniform int uPre;out vec4 o;
void main(){vec2 v=gl_FragCoord.xy/uR;vec4 c=texture(T,v);vec2 p=(v*2.-1.)*vec2(uR.x/uR.y,1.);
float m=smoothstep(0.,1.,uX*1.7-.7*min(length(p)/2.,1.));if(uPre==1)o=vec4(c.rgb*m,(c.a)*m)*uK;else o=vec4(c.rgb*m,m)*uK;}`;
const BLOOM=`#version 300 es
precision highp float;uniform sampler2D T;uniform vec2 uR,uQ;out vec4 o;
vec3 bl(vec2 v,float l){vec2 s=exp2(l)/uR;vec3 c=vec3(0);float w=0.;for(int i=-3;i<=3;i++)for(int j=-3;j<=3;j++){float k=exp(-float(i*i+j*j)*.22);c+=k*min(textureLod(T,v+vec2(i,j)*s*.75,l).rgb,vec3(6));w+=k;}return c/w;}
void main(){vec2 v=gl_FragCoord.xy/uQ;o=vec4(bl(v,2.)*.3+bl(v,3.5)*.35+bl(v,5.)*.35,1);}`;
const POST=`#version 300 es
precision highp float;uniform sampler2D T,B;uniform vec2 uR;uniform float uZ,uT,uFade,uCA;out vec4 o;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+uT*7.13)*43758.5453);}
vec3 aces(vec3 x){return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 v=gl_FragCoord.xy/uR,q=v-.5;float j=h(gl_FragCoord.xy);vec3 c=vec3(0);const int N=12;
 for(int i=0;i<N;i++){float s=1.+uZ*((float(i)+j)/float(N)-.5);float ca=uCA*dot(q,q);c+=vec3(textureLod(T,.5+q*s*(1.+ca),0.).r,textureLod(T,.5+q*s,0.).g,textureLod(T,.5+q*s*(1.-ca),0.).b);}c/=float(N);
 vec3 b=textureLod(B,v,0.).rgb;c=mix(c,b,.13)+max(b-.75,0.)*.22;
 vec2 e=q*vec2(1.25,1.05);c*=1.-.5*smoothstep(.12,.8,dot(e,e)*1.5);c=aces(c*.92);c=pow(c,vec3(1./2.2));
 float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,.97);c.r+=.10*max(c.g-max(c.r,c.b),0.)*c.g;c.b+=.10*max(c.g-c.b,0.)*l;c+=(j-.5)*.022;o=vec4(c*uFade,1);}`;
function buildMol(){const A=[],B=[],D=Math.PI/180;const C=0,N=1,O=2,Hh=3,Mg=4;const add=(x,y,z,k)=>(A.push([x,y,z,k]),A.length-1);const bond=(a,b,r=.13)=>B.push([a,b,r,0]);
 const mg=add(0,0,0,Mg);const R=(k,x,y)=>{const a=-k*90*D;return[x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a)];};const at=(k,x,y,z,e)=>{const[r,s]=R(k,x,y);return add(r,s,z,e);};
 const ring=[];for(let k=0;k<4;k++){const n=at(k,0,2.05,0,N),a1=at(k,-1.1,2.85,0,C),a2=at(k,1.1,2.85,0,C),b1=at(k,-.68,4.18,0,C),b2=at(k,.68,4.18,0,C),m=at(k,2.43,2.43,0,C);bond(mg,n,.07);bond(n,a1);bond(n,a2);bond(a1,b1);bond(a2,b2);bond(b1,b2,.17);bond(a2,m,.15);ring.push({n,a1,a2,b1,b2,m});}
 for(let k=0;k<4;k++)bond(ring[k].m,ring[(k+1)%4].a1);
 const methyl=(p,k,x,y,z=0)=>{const c=at(k,x,y,z,C);bond(p,c);const s=Math.sign(x);for(const[dx,dy,dz]of[[s*.95,.15,z*.2+.45],[s*.1,.95,.5],[s*.45,.5,-.95]]){const h=at(k,x+dx,y+dy,z+dz,Hh);bond(c,h,.09);}return c;};
 const H1=(p,k,x,y,z)=>bond(p,at(k,x,y,z,Hh),.09);
 // k=0 ring A (vinyl, methyl), 1 ring B (methyl, ethyl), 2 ring C (methyl + ring E), 3 ring D (methyl, propionate-phytyl)
 methyl(ring[0].b1,0,-1.5,5.4);{const v=at(0,1.55,5.35,0,C),w=at(0,1.3,6.6,.35,C);bond(ring[0].b2,v);bond(v,w,.17);H1(v,0,2.55,5.05,-.2);H1(w,0,.35,6.95,.6);H1(w,0,2.1,7.3,.35);}
 methyl(ring[1].b1,1,-1.5,5.4);{const v=at(1,1.5,5.4,.2,C);bond(ring[1].b2,v);H1(v,1,2.3,5.1,.9);H1(v,1,1.9,5.7,-.75);methyl(v,1,.7,6.6,.75);}
 methyl(ring[2].b1,2,-1.5,5.4);{const k1=at(2,2.05,4.65,.05,C),ch=at(2,3.0,3.55,.1,C),ox=at(2,2.4,5.8,.05,O);bond(ring[2].b2,k1);bond(k1,ox,.16);bond(k1,ch);bond(ch,ring[2].m);H1(ch,2,3.5,3.7,1.05);
  const e=at(2,4.1,3.6,-.95,C),o1=at(2,4.0,4.2,-2.0,O),o2=at(2,5.25,3.0,-.6,O),me=at(2,6.3,3.05,-1.55,C);bond(ch,e);bond(e,o1,.16);bond(e,o2);bond(o2,me);H1(me,2,7.2,2.6,-1.1);H1(me,2,6.5,4.05,-1.85);H1(me,2,6.05,2.4,-2.4);}
 for(const k of[0,1,3])H1(ring[k].m,k,3.2,3.2,0);
 methyl(ring[3].b1,3,-1.4,5.3,.5);{let p=ring[3].b2;const pts=[[1.5,5.35,-.5],[1.0,6.65,-1.0],[1.95,7.75,-1.3]];for(const q of pts){const c=at(3,...q,C);bond(p,c);p=c;}bond(p,at(3,3.1,7.6,-1.7,O),.16);let c=at(3,1.35,8.95,-1.2,O);bond(p,c);p=c;
  let x=2.1,y=10.1,z=-1.5;for(let i=0;i<16;i++){c=at(3,x,y,z,C);bond(p,c,i==1?.17:.13);if([2,6,10,14].includes(i)){const m=at(3,x+(i%4?-.4:.4),y+.2,z+(i%8==2?1.45:-1.45),C);bond(c,m);}p=c;x+=(i%2?1.0:-.45)*.9+.12*i*.12;y+=1.12;z+=(i%2?.55:-.75)-.05*i;}}
 return{A,B};}
function buildNuc(){let s=7;const r=()=>(s=(s*16807)%2147483647)/2147483647;const P=[];for(let i=0;i<24;i++)P.push([r()*6-3,r()*6-3,r()*6-3,i%2]);
 for(let it=0;it<900;it++){for(let i=0;i<24;i++){for(let k=0;k<3;k++)P[i][k]*=.985;for(let j=0;j<i;j++){const d=[0,1,2].map(k=>P[i][k]-P[j][k]),l=Math.hypot(...d)||1;const m=1.72;if(l<m)for(let k=0;k<3;k++){const q=d[k]/l*(m-l)*.5;P[i][k]+=q;P[j][k]-=q;}}}}
 const c=[0,1,2].map(k=>P.reduce((a,p)=>a+p[k],0)/24);P.forEach(p=>{for(let k=0;k<3;k++)p[k]-=c[k];});return P;}
async function init(w,h){W=w;H=h;cv=document.createElement('canvas');cv.width=w;cv.height=h;gl=cv.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true});gl.getExtension('EXT_color_buffer_float');gl.getExtension('EXT_float_blend');
 out=document.getElementById('out');out.width=w;out.height=h;cx=out.getContext('2d');
 const get=async n=>(await fetch('shaders/'+n+'.glsl')).text();const co=await get('common');for(const[n]of SC){try{PR[n]=prog(co+await get(n));}catch(e){throw Error(n+': '+e.message);}}
 PR.blit=prog(BLIT);PR.post=prog(POST);PR.bloom=prog(BLOOM);OW=w;OH=h;const sc=globalThis.SCALE||.8;W=Math.round(w*sc);H=Math.round(h*sc);FB.s=fbo(W,H);FB.a=fbo(W,H,true);FB.q=fbo(W>>2,H>>2);gl.bindVertexArray(gl.createVertexArray());mol=buildMol();nuc=buildNuc();
 await Promise.all([['200','ExtraLight'],['400','Regular'],['600','SemiBold'],['700','Bold']].map(async([k,n])=>{const f=new FontFace('Pre',`url(fonts/Pretendard-${n}.woff2)`,{weight:k});await f.load();document.fonts.add(f);}));return mol.A.length+' atoms '+mol.B.length+' bonds';}
function scene(n,t,P,j){const p=PR[n];gl.useProgram(p.p);gl.bindFramebuffer(gl.FRAMEBUFFER,FB.s.f);gl.viewport(0,0,W,H);gl.disable(gl.BLEND);gl.uniform2f(p.u('uR'),W,H);gl.uniform2f(p.u('uJ'),j[0],j[1]);gl.uniform1f(p.u('uT'),t+10);gl.uniform1f(p.u('uP'),P);gl.uniform1f(p.u('uW'),10**P);
 if(n=='molecule'){const a=new Float32Array(96*4);mol.A.forEach((q,i)=>{const k=i?.045:0;const tail=Math.max(0,Math.hypot(q[0],q[1])-9)*.05;a.set([q[0]+k*Math.sin(t*7+i*1.7),q[1]+k*Math.sin(t*8+i*2.9),q[2]+k*Math.sin(t*6+i*4.1)+tail*Math.sin(t*.9+q[1]*.25),q[3]],i*4);});gl.uniform4fv(p.u('uA'),a);const b=new Float32Array(110*4);mol.B.forEach((q,i)=>b.set(q,i*4));gl.uniform4fv(p.u('uB'),b);gl.uniform1i(p.u('uNA'),mol.A.length);gl.uniform1i(p.u('uNB'),mol.B.length);}
 if(n=='nucleus'){const a=new Float32Array(96);const br=1+.018*Math.sin(t*4);nuc.forEach((q,i)=>a.set([q[0]*br+.11*Math.sin(t*5+i*2.1),q[1]*br+.11*Math.sin(t*5.7+i*3.3),q[2]*br+.11*Math.sin(t*4.6+i*1.3),q[3]],i*4));gl.uniform4fv(p.u('uN'),a);}
 gl.drawArrays(gl.TRIANGLES,0,3);}
function layers(P){const L=[];const x=(a,b)=>Math.max(0,Math.min(1,(P-a)/(b-a)));
 for(let i=0;i<SC.length;i++){const[n,f]=SC[i];if(n=='cell'||n=='epi')continue;const nx=SC[i+1]&&SC[i+1][1];if(f&&P>f[0])continue;if(nx&&P<nx[1])continue;if(n=='forest'&&P<.75)continue;
  if(n=='chloro'&&P>-5)continue;L.push([n,f?x(...f):1]);}
 if(P<-2.65&&P>-5.2){const a=x(-2.65,-3.05);const E=[];if(P<-3.35)E.push(['cell',1]);if(P>-4.75)E.push(['epi',a,1,1-ss(-4.45,-4.75,P)]);
  const lf=L.filter(l=>l[0]=='leaf'&&a<1),ch=L.filter(l=>l[0]=='chloro');return[...lf,...E,...ch];}
 return L;}
const F2=v=>{const u=[['km',1e3],['m',1],['cm',1e-2],['mm',1e-3],['µm',1e-6],['nm',1e-9],['pm',1e-12],['fm',1e-15]];for(const[n,k]of u)if(v>=k*.9995){let x=v/k;return[x>=100?String(Math.round(x/10)*10):x>=10?String(Math.round(x)):x.toFixed(1),n];}return[(v/1e-15).toFixed(1),'fm'];};
const SUP=n=>String(n).replace(/-/g,'⁻').replace(/\d/g,d=>'⁰¹²³⁴⁵⁶⁷⁸⁹'[d]);
function hud(P,alpha,t){const W=OW,H=OH,k=H/1080;if(alpha<=0)return;cx.save();cx.scale(k,k);const w=W/k,h=1080;
 let g=cx.createLinearGradient(0,h-420,0,h);g.addColorStop(0,'rgba(0,8,6,0)');g.addColorStop(1,`rgba(0,8,6,${.62*alpha})`);cx.fillStyle=g;cx.fillRect(0,h-420,w,420);
 g=cx.createLinearGradient(w-300,0,w,0);g.addColorStop(0,'rgba(0,8,6,0)');g.addColorStop(1,`rgba(0,8,6,${.36*alpha})`);cx.fillStyle=g;cx.fillRect(w-300,0,300,h);
 cx.textBaseline='alphabetic';const T=(s,x,y,sz,wt,a,al='left',c='255,255,255')=>{cx.font=`${wt} ${sz}px Pre`;cx.textAlign=al;cx.fillStyle=`rgba(${c},${a*alpha})`;cx.fillText(s,x,y);};
 for(const[a,b,n,d]of CAP){const v=Math.min(1-ss(a-.16,a+.0,P),ss(b-.0,b+.16,P));if(v>.003){const y=(1-v)*14*(P>(a+b)/2?1:-1);T(n,96,h-142+y,64,700,v);T(d,98,h-92+y,30,400,v*.88);}}
 // ruler
 const x=w-92,y0=150,y1=h-150,Y=p=>y0+(2.75-p)/(2.75+13.75)*(y1-y0);cx.strokeStyle=`rgba(255,255,255,${.3*alpha})`;cx.lineWidth=1.5;cx.beginPath();cx.moveTo(x,y0);cx.lineTo(x,y1);cx.stroke();
 for(let e=2;e>=-13;e--){const mj=[0,-3,-6,-9,-12].includes(e);cx.beginPath();cx.moveTo(x-(mj?16:7),Y(e));cx.lineTo(x,Y(e));cx.stroke();if(mj){const near=ss(26,54,Math.abs(Y(e)-Y(P)));T({0:'1 m','-3':'1 mm','-6':'1 µm','-9':'1 nm','-12':'1 pm'}[e],x-28,Y(e)+7,20,400,.62*near,'right');}}
 cx.fillStyle=`rgba(255,255,255,${alpha})`;cx.beginPath();cx.arc(x,Y(P),6.5,0,7);cx.fill();
 const[v,u]=F2(10**P);cx.font='600 34px Pre';const uw=cx.measureText(' '+u).width;T(' '+u,x-24,Y(P)+12,34,600,1,'right');T(v,x-24-uw,Y(P)+12,34,600,1,'right');
 T('화면 폭',x+10,y0-34,20,400,.62,'right');cx.restore();}
function render(t,o={}){const P=o.P??pAt(t),n=o.ss||1,J=n==1?[[0,0]]:[[-.25,-.12],[.25,.12]];gl.bindFramebuffer(gl.FRAMEBUFFER,FB.a.f);gl.viewport(0,0,W,H);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
 for(let s=0;s<n;s++){const ts=t+(s-(n-1)/2)*.010,Ps=P; // jittered pairs, averaged in linear light
  // each sample is composited on its own then accumulated
  gl.bindFramebuffer(gl.FRAMEBUFFER,FB.a.f);
  for(const[nm,x,pre,fd]of layers(Ps)){scene(nm,ts,Ps,J[s]);const b=PR.blit;gl.useProgram(b.p);gl.bindFramebuffer(gl.FRAMEBUFFER,FB[n>1?'b':'a'].f);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,FB.s.t);gl.uniform2f(b.u('uR'),W,H);gl.uniform1f(b.u('uX'),x);gl.uniform1f(b.u('uK'),fd??1);gl.uniform1i(b.u('uPre'),pre||0);gl.drawArrays(gl.TRIANGLES,0,3);}
  if(n>1){const b=PR.blit;gl.useProgram(b.p);gl.bindFramebuffer(gl.FRAMEBUFFER,FB.a.f);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.bindTexture(gl.TEXTURE_2D,FB.b.t);gl.uniform1f(b.u('uX'),1);gl.uniform1f(b.u('uK'),1/n);gl.uniform1i(b.u('uPre'),0);gl.drawArrays(gl.TRIANGLES,0,3);gl.bindFramebuffer(gl.FRAMEBUFFER,FB.b.f);gl.clear(gl.COLOR_BUFFER_BIT);}}
 gl.disable(gl.BLEND);gl.bindTexture(gl.TEXTURE_2D,FB.a.t);gl.generateMipmap(gl.TEXTURE_2D);
 {const b=PR.bloom;gl.useProgram(b.p);gl.bindFramebuffer(gl.FRAMEBUFFER,FB.q.f);gl.viewport(0,0,W>>2,H>>2);gl.uniform2f(b.u('uR'),W,H);gl.uniform2f(b.u('uQ'),W>>2,H>>2);gl.drawArrays(gl.TRIANGLES,0,3);}
 const q=PR.post;gl.useProgram(q.p);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,OW,OH);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,FB.q.t);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,FB.a.t);gl.uniform1i(q.u('B'),1);const dP=(pAt(t+.02)-pAt(t-.02))/.04;gl.uniform2f(q.u('uR'),OW,OH);gl.uniform1f(q.u('uZ'),Math.min(.12,Math.abs(dP)*2.303/24*.42));gl.uniform1f(q.u('uT'),(t*24)%97);gl.uniform1f(q.u('uCA'),.006);gl.uniform1f(q.u('uFade'),1);gl.drawArrays(gl.TRIANGLES,0,3);
 cx.globalAlpha=1;cx.drawImage(cv,0,0);if(o.hud!==0)hud(P,ss(.8,2.2,t),t);}
async function frame(t,o){if((o?.ss||1)>1&&!FB.b){FB.b=fbo(W,H);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);}render(t,o);const b=await new Promise(r=>out.toBlob(r,'image/jpeg',.95));const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=32768)s+=String.fromCharCode(...a.subarray(i,i+32768));return btoa(s);}
