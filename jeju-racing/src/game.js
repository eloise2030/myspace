'use strict';
{
const T3 = THREE, $ = id => document.getElementById(id);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t;
const damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt)), sstep = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const angDiff = a => Math.atan2(Math.sin(a), Math.cos(a));
const LAPS = 3, CARS = 8, CALM = matchMedia('(prefers-reduced-motion:reduce)').matches;
const TOUCH = matchMedia('(pointer:coarse)').matches;
document.body.classList.toggle('touch', TOUCH);
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem('tamna-' + k)) ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem('tamna-' + k, JSON.stringify(v)); } catch { } } };
const COLORS = ['#d11f08', '#ffb400', '#0d6fc4', '#f4f1ea', '#1a1c20', '#12906b'];
const NAMES = ['한라', '성산', '우도', '애월', '서귀포', '함덕', '중문'];
const RIVAL = ['#7a2fb5', '#17a398', '#f06a9b', '#8fc31f', '#2b3a8f', '#ff8a1f', '#b9c4cc'];

/* ===== 렌더러 ===== */
const renderer = new T3.WebGLRenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance' });
renderer.toneMapping = T3.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.02;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T3.PCFSoftShadowMap;
const scene = new T3.Scene(), cam = new T3.PerspectiveCamera(62, 1, .3, 4500);
scene.add(cam);
const FOG = new T3.Color('#c3e0ea');
scene.fog = new T3.Fog(FOG, 160, 2300);
let quality = Math.min(devicePixelRatio || 1, TOUCH ? 1.3 : 1.75);
function resize() {
  renderer.setPixelRatio(quality); renderer.setSize(innerWidth, innerHeight, false);
  cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

const SUN = new T3.Vector3(.62, .58, .42).normalize();
const sun = new T3.DirectionalLight('#fff0d2', 3.3), hemi = new T3.HemisphereLight('#bfe0f5', '#7d8a55', 1.5);
sun.castShadow = true; sun.shadow.mapSize.set(TOUCH ? 1024 : 2048, TOUCH ? 1024 : 2048); sun.shadow.bias = -.0004; sun.shadow.normalBias = .06;
Object.assign(sun.shadow.camera, { left: -62, right: 62, top: 62, bottom: -62, near: 10, far: 320 });
scene.add(sun, sun.target, hemi);
const cave = new T3.PointLight('#ffb668', 0, 46, 1.4); scene.add(cave);

const time = { value: 0 };
const NOISE = `float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+17.;a*=.5;}return s;}`;

/* 하늘: 한 번만 큐브맵으로 굽고 배경 + 차체 반사에 사용 */
function makeSky() {
  const m = new T3.ShaderMaterial({
    side: T3.BackSide, depthWrite: false, toneMapped: false, uniforms: { sun: { value: SUN }, fog: { value: FOG } },
    vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 d;uniform vec3 sun,fog;${NOISE}
    void main(){vec3 v=normalize(d);float y=max(v.y,0.);
      vec3 c=mix(fog,vec3(.23,.56,.86),smoothstep(0.,.22,y));c=mix(c,vec3(.045,.21,.56),smoothstep(.15,.95,y));
      float s=max(dot(v,sun),0.);c+=vec3(1.,.75,.42)*pow(s,7.)*.28;
      vec2 p=v.xz/(v.y+.16);float n=fbm(p*1.25+3.),k=smoothstep(.50,.76,n+.06*sin(p.x*.8))*smoothstep(.02,.16,v.y);
      float l=fbm(p*1.25+3.+sun.xz*.16);vec3 cl=mix(vec3(1.25,1.2,1.12),vec3(.62,.72,.84),smoothstep(.45,.95,l));
      c=mix(c,cl,k*.92);c+=vec3(12.,9.5,6.)*smoothstep(.9993,.9997,s)+vec3(1.4,1.,.55)*pow(s,260.);
      if(v.y<0.)c=mix(fog,vec3(.22,.27,.20),smoothstep(0.,-.18,v.y));
      gl_FragColor=vec4(c,1.);}`
  });
  const s2 = new T3.Scene(); s2.add(new T3.Mesh(new T3.SphereGeometry(50, 48, 32), m));
  const rt = new T3.WebGLCubeRenderTarget(1024, { type: T3.HalfFloatType, generateMipmaps: true, minFilter: T3.LinearMipmapLinearFilter });
  const tm = renderer.toneMapping; renderer.toneMapping = T3.NoToneMapping;
  new T3.CubeCamera(.1, 100, rt).update(renderer, s2);
  renderer.toneMapping = tm;
  scene.background = rt.texture;
  const pm = new T3.PMREMGenerator(renderer);
  scene.environment = pm.fromCubemap(rt.texture).texture; scene.environmentIntensity = .75; pm.dispose();
}
function makeSea() {
  const g = new T3.CircleGeometry(4200, 64); g.rotateX(-Math.PI / 2);
  const m = new T3.ShaderMaterial({
    transparent: true, uniforms: { t: time, sun: { value: SUN }, fog: { value: FOG } },
    vertexShader: 'varying vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
    fragmentShader: `varying vec3 w;uniform float t;uniform vec3 sun,fog;${NOISE}
    float hh(vec2 p){return fbm(p*.07+t*.10)*1.6+vn(p*.55-t*.5)*.22+vn(p*1.3+t*.8)*.08;}
    void main(){vec3 V=cameraPosition-w;float D=length(V);V/=D;float e=.35+D*.004,q=1./(1.+D*.006);
      float a=hh(w.xz);vec3 n=normalize(vec3((a-hh(w.xz+vec2(e,0.)))*q/e,1.,(a-hh(w.xz+vec2(0.,e)))*q/e));
      float f=pow(1.-max(dot(n,V),0.),4.);
      vec3 c=mix(vec3(.012,.23,.33),vec3(.03,.42,.47),smoothstep(.5,1.2,a));c=mix(c,vec3(.42,.69,.86),f*.75);
      vec3 H=normalize(V+sun);c+=vec3(1.,.88,.62)*(pow(max(dot(n,H),0.),320.)*3.5+pow(max(dot(n,H),0.),40.)*.16);
      c+=smoothstep(1.24,1.42,a)*.35*q;
      c=mix(c,fog,smoothstep(500.,2600.,D));gl_FragColor=vec4(c,mix(.80,1.,f+smoothstep(60.,400.,D)*.2));
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
  });
  const o = new T3.Mesh(g, m); o.position.y = .3; o.renderOrder = 1; scene.add(o);
}

/* ===== 캔버스 텍스처 ===== */
function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new T3.CanvasTexture(c); if (srgb) t.colorSpace = T3.SRGBColorSpace;
  t.wrapS = t.wrapT = T3.RepeatWrapping; t.anisotropy = renderer.capabilities.getMaxAnisotropy(); return t;
}
const speckle = (g, w, h, n, f) => { for (let i = 0; i < n; i++) { g.fillStyle = f(); const r = Math.random() * 1.8 + .6; g.fillRect(Math.random() * w, Math.random() * h, r, r); } };
const roadTex = () => canvasTex(1024, 1024, (g, w, h) => {
  g.fillStyle = '#4c4d50'; g.fillRect(0, 0, w, h);
  speckle(g, w, h, 52000, () => { const v = 45 + Math.random() * 75 | 0; return `rgba(${v},${v},${v + 3},.55)`; });
  for (const x of [.30, .42, .58, .70]) { const q = g.createLinearGradient((x - .06) * w, 0, (x + .06) * w, 0); q.addColorStop(0, '#0000'); q.addColorStop(.5, 'rgba(12,12,14,.34)'); q.addColorStop(1, '#0000'); g.fillStyle = q; g.fillRect((x - .06) * w, 0, .12 * w, h); }
  g.strokeStyle = 'rgba(20,20,22,.3)'; g.lineWidth = 2;
  for (let i = 0; i < 4; i++) { let x = Math.random() * w, y = Math.random() * h; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 9; k++) g.lineTo(x += (Math.random() - .5) * 60, y += Math.random() * 40); g.stroke(); }
  g.fillStyle = '#eeeae0'; g.fillRect(.026 * w, 0, 13, h); g.fillRect(.962 * w, 0, 13, h);
  g.fillStyle = '#e9b81c'; for (const y of [0, .5]) g.fillRect(.4935 * w, (y + .1) * h, 13, .2 * h);
  g.globalCompositeOperation = 'source-atop'; speckle(g, w, h, 16000, () => 'rgba(70,70,74,.35)');
});
const grainTex = () => canvasTex(512, 512, (g, w, h) => {
  g.fillStyle = '#d6d6d6'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 260; i++) { const x = Math.random() * w, y = Math.random() * h, r = 20 + Math.random() * 60, d = Math.random() < .5; for (const ox of [-w, 0, w]) for (const oy of [-h, 0, h]) { const q = g.createRadialGradient(x + ox, y + oy, 0, x + ox, y + oy, r); q.addColorStop(0, d ? 'rgba(90,90,90,.16)' : 'rgba(255,255,255,.2)'); q.addColorStop(1, 'rgba(128,128,128,0)'); g.fillStyle = q; g.fillRect(x + ox - r, y + oy - r, r * 2, r * 2); } }
  g.lineWidth = 1.4; for (let i = 0; i < 9000; i++) { const x = Math.random() * w, y = Math.random() * h, v = Math.random() < .5 ? 120 : 255; g.strokeStyle = `rgba(${v},${v},${v},.35)`; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.random() * 4 - 2, y - 3 - Math.random() * 6); g.stroke(); }
});
const signTex = (txt, bg, fg, w = 1536, h = 512) => canvasTex(w, h, g => {
  g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
  let s = h * (w / h > 8 ? .86 : .62); do { g.font = `${s}px "Black Han Sans",sans-serif`; s -= 6; } while (g.measureText(txt).width > w * .9);
  g.fillText(txt, w / 2, h * .54);
});
const softTex = canvasTex(128, 128, g => { const q = g.createRadialGradient(64, 64, 0, 64, 64, 64); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.45, 'rgba(255,255,255,.55)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); });

/* ===== 자산 불러오기 ===== */
async function unpack(id) {
  const s = atob($('asset-' + id).textContent), b = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i);
  $('asset-' + id).remove();
  return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}
const parse = buf => new Promise((ok, no) => new T3.GLTFLoader().parse(buf, '', ok, no));

/* ===== 트랙 ===== */
let TR, N, L, STEP, HW, WALL, LINE, VPROF, S0;
const wrapS = s => ((s % L) + L) % L, wrapD = d => { d = wrapS(d); return d > L / 2 ? d - L : d; };
function setupTrack(tr) {
  TR = tr; N = tr.p.length; L = tr.length; STEP = L / N; HW = tr.hw; WALL = tr.wall; S0 = 3 * STEP;
  const smooth = (a, r) => a.map((_, i) => { let s = 0, w = 0; for (let k = -r; k <= r; k++) { const q = 1 - Math.abs(k) / (r + 1); s += q * a[(i + k + N) % N]; w += q; } return s / w; });
  const a = smooth(tr.k, 5), b = smooth(tr.k, 26);
  LINE = smooth(a.map((v, i) => clamp(-v * 620 + b[i] * 420, -5.3, 5.3)), 5);
  VPROF = a.map(v => Math.min(71, Math.sqrt(27.5 / Math.max(Math.abs(v), 1e-4))));
  for (let r = 0; r < 2; r++) for (let i = N - 1; i >= 0; i--) VPROF[i] = Math.min(VPROF[i], Math.sqrt(VPROF[(i + 1) % N] ** 2 + 2 * 15 * STEP));
}
const samp = (a, s) => { const u = wrapS(s) / STEP, i = Math.floor(u) % N, f = u - Math.floor(u); return lerp(a[i], a[(i + 1) % N], f); };
const F = { x: 0, y: 0, z: 0, tx: 0, tz: 0, rx: 0, rz: 0, k: 0, b: 0, sl: 0 };
function frame(s, o = F) {
  const u = wrapS(s) / STEP, i = Math.floor(u) % N, j = (i + 1) % N, f = u - Math.floor(u), p = TR.p[i], q = TR.p[j], t = TR.t[i], v = TR.t[j];
  o.x = lerp(p[0], q[0], f); o.y = lerp(p[1], q[1], f); o.z = lerp(p[2], q[2], f);
  let tx = lerp(t[0], v[0], f), tz = lerp(t[1], v[1], f); const l = Math.hypot(tx, tz); tx /= l; tz /= l;
  o.tx = tx; o.tz = tz; o.rx = -tz; o.rz = tx; o.k = lerp(TR.k[i], TR.k[j], f); o.b = lerp(TR.b[i], TR.b[j], f); o.sl = (q[1] - p[1]) / STEP; return o;
}
function project(x, z, hint) {
  let bi = 0, bd = 1e9; const h = Math.round(hint / STEP);
  for (let k = -10; k <= 10; k++) { const i = ((h + k) % N + N) % N, p = TR.p[i], d = (p[0] - x) ** 2 + (p[2] - z) ** 2; if (d < bd) { bd = d; bi = i; } }
  let s = bi * STEP; for (let r = 0; r < 2; r++) { const f = frame(s); s += (x - f.x) * f.tx + (z - f.z) * f.tz; }
  const f = frame(s); return [wrapS(s), (x - f.x) * f.rx + (z - f.z) * f.rz];
}
const roadY = (f, d) => f.y + f.b * d + .045 * (1 - Math.min(1, Math.abs(d) / HW)) - Math.max(0, Math.abs(d) - HW) * .012;
const inCave = s => { const i = wrapS(s) / STEP; return i > TR.tunnel[0] - 2 && i < TR.tunnel[1] + 2; };

/* ===== 월드 ===== */
const cells = [], movers = { rotor: [], balloon: [], boat: [], gull: [] };
const SWAY = { Palm: .0022, Pine: .0010, Tree: .0016, Canola: .11, Grass: .3, Tangerine: .004 };
const FAR = { Canola: 190, Grass: 85, Wall: 420, RockA: 380, Tyres: 380, ChevL: 380, ChevR: 380, Tangerine: 480, Flag: 500, Palm: 900 };
const NOCAST = new Set(['Canola', 'Grass', 'Turbine', 'Rotor']);
function lambert(name) {
  const m = new T3.MeshLambertMaterial({ vertexColors: true, side: name === 'Palm' || name === 'Grass' || name === 'Tunnel' ? T3.DoubleSide : T3.FrontSide });
  const k = SWAY[name];
  if (k && !CALM) m.onBeforeCompile = s => {
    s.uniforms.uT = time;
    s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      #ifdef USE_INSTANCING
      {vec2 q=instanceMatrix[3].xz;float w=sin(uT*2.1+q.x*.11+q.y*.07)+.45*sin(uT*4.7+q.x*.5+position.x);
      transformed.xz+=vec2(.9,.45)*w*${k.toFixed(5)}*position.y*position.y;}
      #endif`);
  };
  m.customProgramCacheKey = () => 'sway' + (k || 0) + CALM; return m;
}
function buildWorld(root) {
  const P = {}; root.updateMatrixWorld(true);
  root.traverse(o => { if (o.isMesh) P[o.name] = o; });
  const grain = grainTex();
  const uvWorld = g => { const p = g.attributes.position, u = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { u[i * 2] = p.getX(i) / 8; u[i * 2 + 1] = p.getZ(i) / 8; } g.setAttribute('uv', new T3.BufferAttribute(u, 2)); };
  const add = (n, m, cast, recv = true) => { const o = P[n]; if (!o) throw Error('모델 없음: ' + n); o.material = m; o.castShadow = cast; o.receiveShadow = recv; scene.add(o); return o; };
  const land = new T3.MeshLambertMaterial({ vertexColors: true, map: grain });
  for (const n of ['Terrain', 'Verge1', 'Verge-1']) { uvWorld(P[n].geometry); add(n, land, false); }
  add('Road', new T3.MeshStandardMaterial({ vertexColors: true, map: roadTex(), roughness: .78, envMapIntensity: .7 }), false);
  for (const n of ['Kerb1', 'Kerb-1']) add(n, lambert('k'), false);
  add('Rails', new T3.MeshStandardMaterial({ vertexColors: true, roughness: .45, metalness: .45, side: T3.DoubleSide }), true);
  add('Tunnel', lambert('Tunnel'), true, false);
  add('Lamps', new T3.MeshBasicMaterial({ color: new T3.Color(3, 1.7, .7) }), false, false);

  const M = new T3.Matrix4(), Q = new T3.Quaternion(), UP = new T3.Vector3(0, 1, 0), c = new T3.Color();
  for (const [k, list] of Object.entries(TR.inst)) {
    if (k === 'Turbine') for (const [x, y, z, r, s] of list) {
      const g = new T3.Group(), ro = new T3.Mesh(P.Rotor.geometry, lambert('t')); ro.position.set(0, 62, -4.2);
      g.position.set(x, y, z); g.rotation.y = r; g.scale.setScalar(s); g.add(new T3.Mesh(P.Turbine.geometry, ro.material), ro); scene.add(g); ro.rotation.z = x; movers.rotor.push(ro); }
    else if (k === 'Balloon' || k === 'Boat') for (const [x, y, z, r, s] of list) {
      const o = new T3.Mesh(P[k].geometry, lambert('t')); o.position.set(x, y, z); o.rotation.y = r; o.scale.setScalar(s); o.userData = { x, y, z }; scene.add(o); movers[k.toLowerCase()].push(o); }
    else {
      const m = lambert(k), by = new Map(), size = FAR[k] ? 110 : 260;
      for (const it of list) { const key = Math.floor(it[0] / size) + ',' + Math.floor(it[2] / size); (by.get(key) || by.set(key, []).get(key)).push(it); }
      for (const a of by.values()) {
        const im = new T3.InstancedMesh(P[k].geometry, m, a.length); im.name = k;
        a.forEach(([x, y, z, r, s], i) => {
          im.setMatrixAt(i, M.compose(new T3.Vector3(x, y, z), Q.setFromAxisAngle(UP, r), new T3.Vector3(s, s, s)));
          if (k === 'Pine' || k === 'Tree' || k === 'Canola' || k === 'Grass') { const v = .82 + .36 * ((x * 12.9 + z * 7.7) % 1 + 1) % 1; im.setColorAt(i, c.setRGB(v * 1.04, v, v * .9)); }
        });
        im.computeBoundingSphere(); im.castShadow = !NOCAST.has(k); im.receiveShadow = true; scene.add(im);
        cells.push({ im, c: im.boundingSphere.center, r: im.boundingSphere.radius, far: (FAR[k] || 1700) * (TOUCH ? .6 : 1) });
      }
    }
  }
  // 간판 글씨
  const sign = (list, w, h, y, z, tex) => { const m = new T3.MeshLambertMaterial({ map: tex }), g = new T3.PlaneGeometry(w, h); for (const [x, yy, zz, r, s] of list) { const o = new T3.Mesh(g, m), q = new T3.Group(); o.position.set(0, y, z); q.add(o); q.position.set(x, yy, zz); q.rotation.y = r; q.scale.setScalar(s); scene.add(q); } };
  sign(TR.inst.BoardA, 9, 3, 3.4, .14, signTex('한라산 감귤 100%', '#f58a1c', '#fffaf0'));
  sign(TR.inst.BoardB, 9, 3, 3.4, .14, signTex('바람의 섬 제주', '#0f5f9e', '#ffe04a'));
  sign(TR.inst.BoardC, 9, 3, 3.4, .14, signTex('유채꽃 축제', '#ffcf1f', '#1d1b1a'));
  sign(TR.inst.Gantry, 28, 1.75, 7.53, .53, signTex('탐라 그랑프리    출발 · 결승', '#123a5a', '#ffcf1f', 2048, 128));
  // 깃발
  const fg = new T3.PlaneGeometry(2, 1.2, 10, 2); fg.translate(1, 0, 0);
  const fm = new T3.MeshLambertMaterial({ side: T3.DoubleSide });
  fm.onBeforeCompile = s => { s.uniforms.uT = time; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nfloat fw=sin(position.x*3.4-uT*8.+instanceMatrix[3].x*.7)*.22*position.x;transformed.z+=fw;transformed.y-=position.x*.08;'); };
  const fl = TR.inst.Flag, fi = new T3.InstancedMesh(fg, fm, fl.length);
  fl.forEach(([x, y, z, r], i) => { fi.setMatrixAt(i, M.compose(new T3.Vector3(x, y + 5.3, z), Q.setFromAxisAngle(UP, r + .7), new T3.Vector3(1, 1, 1))); fi.setColorAt(i, c.set(['#ffcf1f', '#ff7a1a', '#0f7f95', '#fffaf0'][i % 4])); });
  fi.computeBoundingSphere(); scene.add(fi);
  // 출발선 + 그리드
  const ck = canvasTex(512, 64, g => { for (let i = 0; i < 32; i++) for (let j = 0; j < 4; j++) { g.fillStyle = (i + j) % 2 ? '#f4f1ea' : '#17181b'; g.fillRect(i * 16, j * 16, 16, 16); } });
  const strip = (s, d0, d1, len, mat) => { const v = [], a = frame(s, {}), b = frame(s + len, {}); for (const [f, d] of [[a, d0], [a, d1], [b, d0], [b, d1]]) v.push(f.x + f.rx * d, roadY(f, d) + .035, f.z + f.rz * d); const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.Float32BufferAttribute(v, 3)); g.setAttribute('uv', new T3.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 1, 1], 2)); g.setIndex([0, 1, 2, 1, 3, 2]); g.computeVertexNormals(); const o = new T3.Mesh(g, mat); o.receiveShadow = true; scene.add(o); };
  const po = { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 };
  const cm = new T3.MeshLambertMaterial({ map: ck, ...po }), wm = new T3.MeshLambertMaterial({ color: '#eeeae0', ...po });
  strip(S0 - 1, -HW, 0, 2, cm); strip(S0 - 1, 0, HW, 2, cm);
  for (let j = 0; j < CARS; j++) { const [s, d] = gridPos(j); strip(s + 2.7, d - 1.3, d + 1.3, .14, wm); strip(s + 1.2, d - 1.3, d - 1.17, 1.5, wm); strip(s + 1.2, d + 1.17, d + 1.3, 1.5, wm); }
  // 갈매기
  const wg = new T3.BufferGeometry(); wg.setAttribute('position', new T3.Float32BufferAttribute([0, 0, -.25, 0, 0, .3, .9, .12, 0, .9, .12, 0, 0, 0, .3, 1.7, 0, .3], 3)); wg.computeVertexNormals();
  const wm2 = new T3.MeshLambertMaterial({ color: '#fff', side: T3.DoubleSide, emissive: '#667' });
  for (let i = 0; i < 16; i++) { const g = new T3.Group(), a = new T3.Mesh(wg, wm2), b = new T3.Mesh(wg, wm2); b.scale.x = -1; g.add(a, b); g.userData = { r: 25 + i * 6, h: 20 + i % 5 * 5, a: i * 2.1, x: -200 + i % 4 * 170, z: 300 + i % 3 * 22 }; scene.add(g); movers.gull.push(g); }
}
const gridPos = j => [S0 - 5 - j * 7.5, j % 2 ? 3.1 : -3.1];

/* ===== 차량 ===== */
let carGeo;
function prepCar(root) {
  const body = {}, wheel = []; root.updateMatrixWorld(true);
  const tint = (o, keep) => { const g = o.geometry.clone(); g.deleteAttribute('uv'); const s = g.attributes.color, n = s.count, a = new Float32Array(n * 3), c = keep ? new T3.Color(1, 1, 1) : o.material.color; for (let i = 0; i < n; i++) { a[i * 3] = s.getX(i) * c.r; a[i * 3 + 1] = s.getY(i) * c.g; a[i * 3 + 2] = s.getZ(i) * c.b; } g.setAttribute('color', new T3.BufferAttribute(a, 3)); return g; };
  root.traverse(o => {
    if (!o.isMesh) return; let q = o; while (q && q.name !== 'Body' && q.name !== 'Wheel') q = q.parent;
    if (q.name === 'Wheel') wheel.push(tint(o)); else (body[o.material.name] ??= []).push(o);
  });
  const one = n => tint(body[n][0], true);
  const trim = []; for (const n in body) if (!['Paint', 'Accent', 'Glass', 'TailLight', 'HeadLight'].includes(n)) for (const o of body[n]) trim.push(tint(o));
  carGeo = { Paint: one('Paint'), Accent: one('Accent'), Glass: one('Glass'), Tail: one('TailLight'), Head: one('HeadLight'), Trim: T3.mergeGeometries(trim), Wheel: T3.mergeGeometries(wheel) };
}
const MATS = {
  Glass: new T3.MeshStandardMaterial({ color: '#0b1118', roughness: .05, metalness: .6, envMapIntensity: 1.3 }),
  Head: new T3.MeshBasicMaterial({ color: new T3.Color(2.2, 2.4, 2.6) }),
  Trim: new T3.MeshStandardMaterial({ vertexColors: true, roughness: .5, metalness: .35 }),
  Wheel: new T3.MeshStandardMaterial({ vertexColors: true, roughness: .5, metalness: .4 }),
};
const flameMat = new T3.ShaderMaterial({ transparent: true, depthWrite: false, blending: T3.AdditiveBlending, side: T3.DoubleSide, uniforms: { t: time }, vertexShader: 'varying float h;void main(){h=uv.y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float h;uniform float t;void main(){float a=pow(h,1.6);vec3 c=mix(vec3(1.,.35,.08),vec3(.35,.6,1.6),smoothstep(.45,1.,h));gl_FragColor=vec4(c*1.8,a*(.75+.25*sin(t*70.)));}' });
const flameGeo = new T3.ConeGeometry(.1, 1.3, 14, 4, true); flameGeo.rotateX(Math.PI / 2); flameGeo.translate(0, 0, .65);
function makeCar(color, accent) {
  const g = new T3.Group(), tilt = new T3.Group(); g.rotation.order = 'YXZ';
  const paint = new T3.MeshPhysicalMaterial({ color, vertexColors: true, roughness: .38, metalness: .25, clearcoat: 1, clearcoatRoughness: .05, envMapIntensity: .75 });
  const acc = new T3.MeshPhysicalMaterial({ color: accent, vertexColors: true, roughness: .45, clearcoat: .8, clearcoatRoughness: .08 });
  const tail = new T3.MeshBasicMaterial({ color: '#a00d08' });
  for (const [n, m] of [['Paint', paint], ['Accent', acc], ['Glass', MATS.Glass], ['Tail', tail], ['Head', MATS.Head], ['Trim', MATS.Trim]]) { const o = new T3.Mesh(carGeo[n], m); o.castShadow = n === 'Paint' || n === 'Trim'; o.receiveShadow = n !== 'Tail'; tilt.add(o); }
  g.add(tilt);
  const wheels = [];
  for (const [sx, z] of [[-1, -1.42], [1, -1.42], [-1, 1.32], [1, 1.32]]) { const st = new T3.Group(), sp = new T3.Group(), w = new T3.Mesh(carGeo.Wheel, MATS.Wheel); w.castShadow = true; w.rotation.y = sx < 0 ? Math.PI : 0; st.position.set(sx * .885, .36, z); sp.add(w); st.add(sp); g.add(st); wheels.push([st, sp]); }
  const fl = [-.27, .27].map(x => { const f = new T3.Mesh(flameGeo, flameMat); f.position.set(x, .43, 2.4); f.visible = false; tilt.add(f); return f; });
  const sh = new T3.Mesh(new T3.PlaneGeometry(3.1, 6.2), new T3.MeshBasicMaterial({ map: softTex, color: '#000', transparent: true, opacity: .62, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }));
  sh.rotation.x = -Math.PI / 2; sh.position.y = .05; g.add(sh); scene.add(g);
  return { g, tilt, paint, acc, tail, wheels, fl };
}
const accentFor = c => { const k = new T3.Color(c); return k.r + k.g + k.b > 1.6 ? '#1b2430' : '#ffffff'; };
let cars = [], me;
function makeCars() {
  for (let i = 0; i < CARS; i++) {
    const mine = i === CARS - 1, col = mine ? COLORS[opt.color] : RIVAL[i];
    const c = { id: i, mine, name: mine ? '나' : NAMES[i], col, m: makeCar(col, accentFor(col)), skill: mine ? 1 : 1.0 - i * .016, lane: ((i * 37) % 5 - 2) * .7 };
    cars.push(c); if (mine) me = c;
  }
}
function paintMe() { const c = COLORS[opt.color]; me.col = c; me.m.paint.color.set(c); me.m.acc.color.set(accentFor(c)); }
function resetCars() {
  cars.forEach((c, j) => {
    const [s, d] = gridPos(j), f = frame(s);
    Object.assign(c, { s: wrapS(s), d, dist: s - S0, x: f.x + f.rx * d, z: f.z + f.rz * d, yaw: Math.atan2(-f.tx, -f.tz), v: 0, sp: 0, acc: 0, driftT: 0, wheel: 0, vx: 0, vz: 0, dv: 0, yr: 0, steer: 0, spin: 0, roll: 0, pitch: 0, brake: false, drift: false, slip: 0, nitro: c.mine ? 35 : 0, boost: false, fin: 0, laps: [], lapT: 0, rank: j + 1, off: d, auto: !c.mine, wall: 0, rpm: .2, gear: 1, thr: 0, bump: 0, stuck: 0 });
  });
}

/* ===== 입력 ===== */
const keys = {}, MAP = { ArrowUp: 'up', KeyW: 'up', ArrowDown: 'brake', KeyS: 'brake', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', Space: 'drift', ShiftLeft: 'nitro', ShiftRight: 'nitro' };
let view = 0;
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const k = MAP[e.code]; if (k && state !== 'menu' && !(e.target.closest && e.target.closest('.sheet'))) { keys[k] = 1; e.preventDefault(); }
  if (e.repeat) return;
  if (e.code === 'Enter' && state === 'menu' && !(e.target.closest && e.target.closest('button')) && !$('go').disabled) start();
  if (state !== 'race' && state !== 'count') return;
  if (e.code === 'KeyC') view = (view + 1) % 3;
  if (e.code === 'KeyR') recover();
  if (e.code === 'KeyM') { snd.mute = !snd.mute; say(snd.mute ? '소리 끔' : '소리 켬', .9); }
  if (e.code === 'KeyP' || e.code === 'Escape') setPause(!paused);
});
addEventListener('keyup', e => { const k = MAP[e.code]; if (k) keys[k] = 0; });
const letGo = () => { for (const k in keys) keys[k] = 0; };
addEventListener('blur', letGo);
document.addEventListener('visibilitychange', () => { if (document.hidden) { letGo(); if (state === 'race' || state === 'count') setPause(true); } });
for (const b of document.querySelectorAll('#touch button')) {
  const set = v => e => { e.preventDefault(); keys[b.dataset.k] = v; b.classList.toggle('on', !!v); };
  b.addEventListener('pointerdown', set(1)); for (const n of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(n, set(0));
}
addEventListener('contextmenu', e => { if (TOUCH) e.preventDefault(); });

/* ===== 물리 ===== */
function recover() { const f = frame(me.s); me.d = clamp(me.d, -4, 4); me.x = f.x + f.rx * me.d; me.z = f.z + f.rz * me.d; me.yaw = Math.atan2(-f.tx, -f.tz); me.vx = me.vz = me.yr = 0; }
const GEAR = [0, 58, 102, 146, 190, 236, 330];
function stepPlayer(c, dt) {
  const fx = -Math.sin(c.yaw), fz = -Math.cos(c.yaw), rx = -fz, rz = fx;
  let vf = c.vx * fx + c.vz * fz, vr = c.vx * rx + c.vz * rz;
  const sp = Math.hypot(c.vx, c.vz), st = (keys.left ? 1 : 0) - (keys.right ? 1 : 0);
  c.steer = damp(c.steer, st, st ? 5.5 : 9, dt);
  c.thr = keys.up || (TOUCH && !keys.brake) ? 1 : 0;
  // 커브 도움: 도로 방향은 자동으로 따라가고 화살표는 좌우 이동만 맡는다. 커브 앞에서는 알아서 감속
  const rf = frame(c.s), off = angDiff(Math.atan2(-rf.tx, -rf.tz) - c.yaw), help = opt.assist && vf > 4 && Math.abs(off) < 1.6;
  const safe = samp(VPROF, c.s + vf * .35), slow = help && !c.drift ? vf - safe * .80 - Math.max(0, safe - 60) * 2.7 : 0;   // 직선에서는 제한 없음
  if (slow > 0) c.thr = 0;
  c.brake = (!!keys.brake || slow > 1.5) && vf > .5;
  if (keys.drift && Math.abs(c.steer) > .25 && vf > 17) c.drift = true;
  else if (c.drift && (!keys.drift && Math.abs(vr) < 3.2 || vf < 11)) c.drift = false;
  c.boost = !!keys.nitro && slow <= 0 && c.nitro > 0 && vf > 5 && (c.boost || c.nitro > 4);
  if (c.boost) c.nitro = Math.max(0, c.nitro - 27 * dt);
  const road = Math.abs(c.d) < HW + 1.2, vmax = c.boost ? 88 : 72;
  let a = 0;
  if (c.thr) a += vf < vmax ? 17.5 * (1 - (Math.max(vf, 0) / vmax) ** 2.4) + 1.2 : -3;
  if (c.boost && vf < vmax) a += 13;
  if (c.brake) a -= 31; else if (keys.brake && vf > -11) a -= 9;
  if (!c.thr && !keys.brake) a -= Math.sign(vf) * Math.min(4.2, Math.abs(vf) * 2);
  if (keys.drift && vf > 0) a -= 4;
  if (vf > vmax) a -= 6;
  if (!road && Math.abs(vf) > 17) a -= Math.sign(vf) * (9 + Math.abs(vf) * .22);
  for (const o of cars) if (o !== c) { const g = wrapD(o.s - c.s); if (g > 4 && g < 22 && Math.abs(o.d - c.d) < 1.8 && vf > 35) { a += 3.2; break; } }   // 슬립스트림
  vf += a * dt;
  const grip = road || help ? 1 : .72, ay = (c.drift ? 40 : 29) * grip, av = Math.abs(vf);
  let yw = c.steer * Math.sign(vf) * Math.min(av / 8, ay / Math.max(av, 6));
  c.wheel = c.steer;
  if (help && !c.drift) {
    let side = c.steer * clamp(5.5 / Math.max(vf, 8), .08, .4);                  // 옆으로 옮기는 각도 (왼쪽 +)
    const edge = Math.abs(c.d) - (HW - 1.4), out = -Math.sign(c.d);              // out: 바깥으로 나가는 조향 부호
    if (edge > 0) { if (side * out > 0) side *= Math.max(0, 1 - edge); side -= out * Math.min(.16, edge * .05); }   // 길 밖으로 나가지 않게
    side += rf.k * vf / 8.5;                                                     // 원심력으로 밀리는 만큼 안쪽을 향함
    const cap = ay / Math.max(av, 6); yw = clamp(rf.k * vf + (off + side) * 4.5, -cap, cap); c.wheel = clamp(yw * 9 / Math.max(vf, 9), -1, 1);
  }
  c.yr = damp(c.yr, yw, c.drift ? 5.5 : 9, dt); c.yaw += c.yr * dt;
  const k = Math.exp(-(c.drift ? 1.75 : 8.5) * grip * dt), lost = Math.abs(vr) * (1 - k); vr *= k;
  if (vf > 0) vf += lost * (c.drift ? .55 : .25);
  c.slip = Math.abs(vr);
  if (c.drift && c.slip > 3) { c.nitro = Math.min(100, c.nitro + (6 + c.slip * 1.5) * dt); c.driftT = (c.driftT || 0) + dt; } else { if (c.driftT > 1.3 && !c.wall) say('멋진 드리프트', 1, 'hot'); c.driftT = 0; }
  // 옛 방향 기준 속도를 월드로 복원하면 회전한 만큼 자연스럽게 미끄러진다
  c.vx = fx * vf + rx * vr; c.vz = fz * vf + rz * vr;
  c.x += c.vx * dt; c.z += c.vz * dt;
  const [s, d] = project(c.x, c.z, c.s), f = frame(s), lim = WALL - 1.05;
  c.dist += wrapD(s - c.s); c.s = s; c.d = d; c.wall = Math.max(0, c.wall - dt);
  if (Math.abs(d) > lim) {
    const sg = Math.sign(d), over = Math.abs(d) - lim; c.x -= f.rx * sg * over; c.z -= f.rz * sg * over; c.d = sg * lim;
    const vn = (c.vx * f.rx + c.vz * f.rz) * sg;
    if (vn > 0) {
      c.vx -= f.rx * sg * vn * 1.35; c.vz -= f.rz * sg * vn * 1.35;
      const kf = 1 - Math.min(.35, vn * .018) - dt * .5; c.vx *= kf; c.vz *= kf;
      if (vn > 2.5) { shake = Math.min(1.2, shake + vn * .05); snd.hit(vn); }
      const along = Math.atan2(-f.tx, -f.tz), df = angDiff(along - c.yaw); if (Math.abs(df) < 1.5) c.yaw += df * Math.min(1, dt * 5 + vn * .012);
      sparks(c.x + f.rx * sg, c.z + f.rz * sg, roadY(f, c.d) + .5, c, 5); c.wall = .3;
    }
  }
  c.v = c.vx * -Math.sin(c.yaw) + c.vz * -Math.cos(c.yaw); c.sp = sp;
  c.acc = a;
}
function stepAI(c, dt) {
  const look = c.s + c.v * .35, base = samp(VPROF, look), rb = c.mine ? .95 : [.80, .90, 1.0][opt.diff] * c.skill * (1 + clamp((me.dist - c.dist) / 1100, -.07, .085));
  let vt = base * rb, tgt = samp(LINE, c.s + c.v * .5) + c.lane;
  if (c.fin && !c.mine) vt *= .7;
  for (const o of cars) if (o !== c) {
    const g = wrapD(o.s - c.s); if (g < -1 || g > 7 + c.v * .5) continue;
    const dd = o.d - c.d; if (Math.abs(dd) > 2.7) continue;
    tgt = o.d > 0 ? o.d - 3.2 : o.d + 3.2; if (Math.abs(o.d) < 1.5) tgt = o.d + (c.lane >= 0 ? 3.2 : -3.2);
    if (g < 7 && Math.abs(dd) < 1.7) vt = Math.min(vt, Math.max(8, o.v - 1.5));
  }
  tgt = clamp(tgt, -6.1, 6.1);
  c.brake = c.v > vt + 1.5; const a = c.v < vt ? 17 * (1 - (c.v / 84) ** 2) : -22;
  c.v = c.v < vt ? Math.min(vt, c.v + a * dt) : Math.max(vt, c.v + a * dt); c.thr = c.v < vt ? 1 : .35;
  const want = clamp((tgt - c.d) * 1.1, -4.2, 4.2) * Math.min(1, c.v / 16); c.dv = damp(c.dv, want, 3, dt); c.d = clamp(c.d + c.dv * dt, -(WALL - 1.05), WALL - 1.05);
  const f = frame(c.s), ds = c.v * dt / (1 + f.k * c.d); c.s = wrapS(c.s + ds); c.dist += ds;
  const h = frame(c.s); c.x = h.x + h.rx * c.d; c.z = h.z + h.rz * c.d;
  const yaw = Math.atan2(-h.tx, -h.tz) - Math.atan2(c.dv, Math.max(c.v, 6)); c.yr = damp(c.yr, h.k * c.v, 6, dt); c.steer = clamp(h.k * 45 - c.dv * .08, -1, 1);
  c.yaw += angDiff(yaw - c.yaw) * Math.min(1, dt * 9); c.vx = h.tx * c.v + h.rx * c.dv; c.vz = h.tz * c.v + h.rz * c.dv; c.slip = 0; c.drift = c.boost = false; c.acc = c.v < vt ? a : -12; c.sp = c.v;
}
function collide(a, b) {
  const ds = wrapD(a.s - b.s), dd = a.d - b.d, px = 4.45 - Math.abs(ds), pd = 1.98 - Math.abs(dd); if (px <= 0 || pd <= 0) return;
  const nudge = (c, s, d) => { c.d += d; c.s = wrapS(c.s + s); c.dist += s; const f = frame(c.s); if (c.auto) { c.x = f.x + f.rx * c.d; c.z = f.z + f.rz * c.d; } else { c.x += f.rx * d + f.tx * s; c.z += f.rz * d + f.tz * s; } };
  const kick = (c, s, d) => { if (c.auto) { c.v = Math.max(0, c.v + s); c.dv += d; } else { const f = frame(c.s); c.vx += f.tx * s + f.rx * d; c.vz += f.tz * s + f.rz * d; } };
  const f = frame(a.s), va = a.vx * f.tx + a.vz * f.tz, vb = b.vx * f.tx + b.vz * f.tz; let imp;
  if (pd < px * .7) { const g = Math.sign(dd) || 1; nudge(a, 0, g * pd * .5); nudge(b, 0, -g * pd * .5); imp = Math.abs((a.vx - b.vx) * f.rx + (a.vz - b.vz) * f.rz); kick(a, 0, g * (1 + imp * .4)); kick(b, 0, -g * (1 + imp * .4)); }
  else { const g = Math.sign(ds) || 1; nudge(a, g * px * .5, 0); nudge(b, -g * px * .5, 0); const rel = (vb - va) * g; imp = Math.max(0, rel); if (rel > 0) { kick(a, g * rel * .58, 0); kick(b, -g * rel * .58, 0); } }
  if ((a.mine || b.mine) && imp > 1.5) { const m = frame((me.s)); shake = Math.min(1, shake + imp * .05); snd.hit(imp); const o = a.mine ? b : a; sparks((a.x + b.x) / 2, (a.z + b.z) / 2, roadY(m, me.d) + .5, o, Math.min(16, 4 + imp * 2)); }
}

/* ===== 효과: 입자, 스키드, 속도선 ===== */
let shake = 0;
const PN = 700, pt = { p: new Float32Array(PN * 3), v: new Float32Array(PN * 3), c: new Float32Array(PN * 4), z: new Float32Array(PN), d: [], i: 0 };
for (let i = 0; i < PN; i++) pt.d.push({ life: 0 });
const pg = new T3.BufferGeometry();
pg.setAttribute('position', new T3.BufferAttribute(pt.p, 3)); pg.setAttribute('col', new T3.BufferAttribute(pt.c, 4)); pg.setAttribute('size', new T3.BufferAttribute(pt.z, 1));
const pm = new T3.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { map: { value: softTex }, h: { value: 800 } }, vertexShader: 'attribute vec4 col;attribute float size;varying vec4 c;uniform float h;void main(){c=col;vec4 p=modelViewMatrix*vec4(position,1.);gl_PointSize=min(size*h/max(.5,-p.z),420.);gl_Position=projectionMatrix*p;}', fragmentShader: 'varying vec4 c;uniform sampler2D map;void main(){float a=texture2D(map,gl_PointCoord).a*c.a;if(a<.004)discard;gl_FragColor=vec4(c.rgb,a);\n#include <colorspace_fragment>\n}' });
const pts = new T3.Points(pg, pm); pts.frustumCulled = false; pts.renderOrder = 5; scene.add(pts);
function emit(x, y, z, vx, vy, vz, life, s0, s1, r, g, b, a, grav = 0) {
  const i = pt.i = (pt.i + 1) % PN; pt.p.set([x, y, z], i * 3); pt.v.set([vx, vy, vz], i * 3); pt.c.set([r, g, b, a], i * 4); pt.d[i] = { life, max: life, s0, s1, a, grav };
}
const rnd = (a = 1) => (Math.random() - .5) * 2 * a;
function sparks(x, z, y, c, n) { for (let i = 0; i < n; i++) emit(x + rnd(.3), y + rnd(.3), z + rnd(.3), c.vx * .55 + rnd(5), 2 + Math.random() * 5, c.vz * .55 + rnd(5), .35 + Math.random() * .35, .11, .04, 1, .72, .25, 1, 14); }
function stepParticles(dt) {
  for (let i = 0; i < PN; i++) {
    const d = pt.d[i]; if (d.life <= 0) { pt.c[i * 4 + 3] = 0; continue; } d.life -= dt; const u = 1 - d.life / d.max;
    pt.v[i * 3 + 1] -= d.grav * dt; for (let k = 0; k < 3; k++) { pt.p[i * 3 + k] += pt.v[i * 3 + k] * dt; if (!d.grav) pt.v[i * 3 + k] *= Math.exp(-1.8 * dt); }
    pt.z[i] = lerp(d.s0, d.s1, Math.sqrt(u)); pt.c[i * 4 + 3] = d.life <= 0 ? 0 : d.a * (1 - u) ** 1.3;
  }
  for (const n of ['position', 'col', 'size']) pg.attributes[n].needsUpdate = true;
  pm.uniforms.h.value = renderer.domElement.height / (2 * Math.tan(cam.fov * Math.PI / 360));
}
const SK = 1400, sk = { p: new Float32Array(SK * 12), a: new Float32Array(SK * 4), i: 0, last: [null, null] };
const sg = new T3.BufferGeometry();
sg.setAttribute('position', new T3.BufferAttribute(sk.p, 3)); sg.setAttribute('al', new T3.BufferAttribute(sk.a, 1));
sg.setIndex(Array.from({ length: SK }, (_, i) => [0, 1, 2, 1, 3, 2].map(k => k + i * 4)).flat());
const skm = new T3.Mesh(sg, new T3.ShaderMaterial({ transparent: true, depthWrite: false, side: T3.DoubleSide, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3, vertexShader: 'attribute float al;varying float a;void main(){a=al;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float a;void main(){gl_FragColor=vec4(.02,.02,.022,a);}' }));
skm.frustumCulled = false; scene.add(skm);
function skid(w, x, y, z, rx, rz, a) {
  const l = sk.last[w]; if (a <= 0) { sk.last[w] = null; return; }
  const n = [x - rx * .12, y, z - rz * .12, x + rx * .12, y, z + rz * .12]; if (!l) { sk.last[w] = { n, a: 0, x, z }; return; }
  if (Math.hypot(x - l.x, z - l.z) < .45) return;
  const i = sk.i; sk.i = (i + 1) % SK; sk.p.set([...l.n, ...n], i * 12); sk.a.set([l.a, l.a, a, a], i * 4); sk.last[w] = { n, a, x, z };
  sg.attributes.position.needsUpdate = sg.attributes.al.needsUpdate = true;
}
const SL = 70, sl = { p: new Float32Array(SL * 6), s: Array.from({ length: SL }, () => ({ a: Math.random() * 6.28, r: 2.2 + Math.random() * 4.5, z: -Math.random() * 60 })) };
const slg = new T3.BufferGeometry(); slg.setAttribute('position', new T3.BufferAttribute(sl.p, 3));
const slm = new T3.LineBasicMaterial({ color: '#fff', transparent: true, opacity: 0, depthWrite: false, fog: false }), sll = new T3.LineSegments(slg, slm); sll.frustumCulled = false; sll.renderOrder = 6; cam.add(sll);

function effects(dt) {
  const lit = 1 - dark * .75, c = me, f = frame(c.s), y = roadY(f, c.d), bx = Math.sin(c.yaw), bz = Math.cos(c.yaw), rx = bz, rz = -bx;
  const off = Math.abs(c.d) > HW + 1.2, sliding = (c.drift && c.slip > 3) || c.slip > 6 || (c.brake && c.v > 12 && !c.auto);
  [-1, 1].forEach((sx, w) => {
    const x = c.x + bx * 1.32 + rx * sx * .885, z = c.z + bz * 1.32 + rz * sx * .885;
    skid(w, x, roadY(f, c.d + sx * .885) + .03, z, rx, rz, sliding && !off ? clamp(.25 + c.slip * .04, 0, .62) : 0);
    if (sliding && !off && c.v > 8 && Math.random() < dt * 60) emit(x, y + .75, z, c.vx * .86 + rnd(1.6), .8 + Math.random(), c.vz * .86 + rnd(1.6), .8 + Math.random() * .6, .5, 3.2, .93 * lit, .94 * lit, .96 * lit, .38);
    if (off && Math.abs(c.v) > 6 && Math.random() < dt * 50) emit(x, y + .15, z, c.vx * .8 + rnd(1.5), 1.2 + Math.random() * 1.6, c.vz * .8 + rnd(1.5), .8 + Math.random() * .4, .4, 2.6, .62, .50, .32, .42);
    if (off && Math.abs(c.v) > 12 && Math.random() < dt * 25) emit(x, y + .2, z, c.vx * .8 + rnd(3), 3 + Math.random() * 3, c.vz * .8 + rnd(3), .7, .1, .09, .42, .62, .2, 1, 12);
  });
  if (c.boost && Math.random() < dt * 40) emit(c.x + bx * 3, y + .45, c.z + bz * 3, c.vx * .7 + rnd(1), rnd(.5), c.vz * .7 + rnd(1), .3, .35, .9, 1, .55, .2, .35);
  if (!inCave(c.s) && Math.random() < dt * 9) emit(c.x + c.vx * .9 + rnd(22), y + 1 + Math.random() * 6, c.z + c.vz * .9 + rnd(22), 2 + rnd(1), rnd(.6), 1 + rnd(1), 3, .14, .12, 1, .83, .14, .95);  // 유채 꽃잎
  stepParticles(dt);
  const k = CALM ? 0 : clamp((c.sp - 50) / 38, 0, 1) * .3 + (c.boost ? .25 : 0); slm.opacity = damp(slm.opacity, k, 5, dt); sll.visible = slm.opacity > .01;
  if (sll.visible) { sl.s.forEach((s, i) => { s.z += c.sp * dt * 1.4; if (s.z > -1) { s.z = -60 - Math.random() * 10; s.a = Math.random() * 6.28; } const x = Math.cos(s.a) * s.r * 1.5, yy = Math.sin(s.a) * s.r, l = 1 + c.sp * .035; sl.p.set([x, yy, s.z, x, yy, s.z - l], i * 6); }); slg.attributes.position.needsUpdate = true; }
}

/* ===== 소리 (WebAudio 합성) ===== */
const snd = {
  mute: false,
  init() {
    if (this.ctx) { this.ctx.resume(); return; }
    try {
      const A = this.ctx = new (window.AudioContext || window.webkitAudioContext)(), g = (v, to) => { const n = A.createGain(); n.gain.value = v; n.connect(to); return n; };
      this.out = g(.5, A.destination);
      const dl = A.createDelay(.5), fb = g(.5, dl); dl.delayTime.value = .083; dl.connect(fb); dl.connect(this.out); this.echo = g(0, dl);
      this.bus = g(1, this.out); this.bus.connect(this.echo);
      const ws = A.createWaveShaper(); ws.curve = Float32Array.from({ length: 257 }, (_, i) => Math.tanh((i / 128 - 1) * 2.6)); this.eng = g(0, this.bus);
      this.lp = A.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.Q.value = 1.2; ws.connect(this.lp); this.lp.connect(this.eng);
      this.osc = [['sawtooth', 1, .34], ['sawtooth', 1.007, .26], ['square', .5, .28], ['triangle', 2, .18]].map(([t, r, v]) => { const o = A.createOscillator(); o.type = t; o.connect(g(v, ws)); o.start(); return [o, r]; });
      const buf = A.createBuffer(1, A.sampleRate * 2, A.sampleRate), d = buf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; this.buf = buf;
      const nz = (type, f, q) => { const s = A.createBufferSource(), b = A.createBiquadFilter(), v = g(0, this.bus); s.buffer = buf; s.loop = true; b.type = type; b.frequency.value = f; b.Q.value = q; s.connect(b); b.connect(v); s.start(); return v; };
      this.wind = nz('lowpass', 520, .5); this.tyre = nz('bandpass', 1150, 5); this.jet = nz('highpass', 1500, .6); this.dirt = nz('lowpass', 210, 1);
    } catch { this.ctx = null; }
  },
  set(p, v, t = .05) { p.setTargetAtTime(v, this.ctx.currentTime, t); },
  update(on) {
    if (!this.ctx) return; const c = me; this.set(this.out.gain, on && !this.mute ? .5 : 0, .08); if (!on) return;
    const f = 42 + c.rpm * 150 + (c.boost ? 14 : 0); for (const [o, r] of this.osc) this.set(o.frequency, f * r, .03);
    this.set(this.lp.frequency, 380 + c.rpm * 2100 + c.thr * 900); this.set(this.eng.gain, .11 + c.thr * .13);
    this.set(this.wind.gain, clamp(c.sp / 80, 0, 1) ** 2 * .34); this.set(this.jet.gain, c.boost ? .16 : 0);
    const off = Math.abs(c.d) > HW + 1.2; this.set(this.tyre.gain, off ? 0 : clamp((c.slip - 2.5) / 9, 0, 1) * .5 + (c.brake && c.v > 14 && !c.auto ? .14 : 0)); this.set(this.dirt.gain, off ? clamp(c.sp / 30, 0, 1) * .8 : 0); this.set(this.echo.gain, inCave(c.s) ? .55 : 0, .2);
  },
  tone(f, d, v = .25, type = 'square') { if (!this.ctx) return; const A = this.ctx, o = A.createOscillator(), g = A.createGain(), t = A.currentTime; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.001, t + d); o.connect(g); g.connect(this.bus); o.start(); o.stop(t + d); },
  hit(p) { if (!this.ctx || this.last > this.ctx.currentTime - .09) return; const A = this.ctx, t = this.last = A.currentTime, s = A.createBufferSource(), b = A.createBiquadFilter(), g = A.createGain(); s.buffer = this.buf; b.type = 'lowpass'; b.frequency.value = 500 + p * 60; g.gain.setValueAtTime(clamp(p * .07, .12, .8), t); g.gain.exponentialRampToValueAtTime(.001, t + .28); s.connect(b); b.connect(g); g.connect(this.bus); s.start(t, Math.random()); s.stop(t + .3); this.tone(70, .2, .2, 'sine'); },
  fanfare() { [523, 659, 784, 1047].forEach((f, i) => setTimeout(() => this.tone(f, .45, .2, 'triangle'), i * 140)); }
};

/* ===== HUD ===== */
const fmt = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(2).padStart(5, '0')}`;
let best = store.get('best', 0);
function say(t, sec = 1, cls = '') { const m = $('msg'); m.className = cls; m.textContent = t; m.style.setProperty('--t', sec + 's'); void m.offsetWidth; m.classList.add('on'); }
const fit = c => { const r = Math.min(devicePixelRatio || 1, 2), w = c.clientWidth, h = c.clientHeight; if (c.width !== Math.round(w * r) || c.height !== Math.round(h * r)) { c.width = Math.round(w * r); c.height = Math.round(h * r); return true; } return false; };
let mapBg;
function drawMap() {
  const c = $('map'), g = c.getContext('2d'); if (fit(c) || !mapBg) {
    const xs = TR.p.map(p => p[0]), zs = TR.p.map(p => p[2]), x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs), pad = c.width * .07, k = Math.min((c.width - pad * 2) / (x1 - x0), (c.height - pad * 2) / (z1 - z0));
    mapBg = { k, X: x => (c.width - (x1 - x0) * k) / 2 + (x - x0) * k, Y: z => (c.height - (z1 - z0) * k) / 2 + (z - z0) * k, path: new Path2D() };
    TR.p.forEach((p, i) => mapBg.path[i ? 'lineTo' : 'moveTo'](mapBg.X(p[0]), mapBg.Y(p[2]))); mapBg.path.closePath();
    mapBg.cave = new Path2D(); for (let i = TR.tunnel[0]; i <= TR.tunnel[1]; i++) mapBg.cave.lineTo(mapBg.X(TR.p[i][0]), mapBg.Y(TR.p[i][2]));
  }
  const u = c.width / 226, { X, Y } = mapBg; g.clearRect(0, 0, c.width, c.height); g.lineJoin = 'round'; g.lineCap = 'butt';
  g.strokeStyle = 'rgba(29,27,26,.85)'; g.lineWidth = 13 * u; g.stroke(mapBg.path); g.strokeStyle = '#fffaf0'; g.lineWidth = 6 * u; g.stroke(mapBg.path);
  g.strokeStyle = '#8a7a6c'; g.stroke(mapBg.cave);
  const f = frame(S0); g.strokeStyle = '#ff3b22'; g.lineWidth = 3 * u; g.beginPath(); g.moveTo(X(f.x) - f.rx * 8 * u, Y(f.z) - f.rz * 8 * u); g.lineTo(X(f.x) + f.rx * 8 * u, Y(f.z) + f.rz * 8 * u); g.stroke();
  for (const q of cars) if (!q.mine) { g.beginPath(); g.arc(X(q.x), Y(q.z), 4.6 * u, 0, 7); g.fillStyle = q.col; g.fill(); g.strokeStyle = '#1d1b1a'; g.lineWidth = 1.6 * u; g.stroke(); }
  g.save(); g.translate(X(me.x), Y(me.z)); g.rotate(-me.yaw); g.beginPath(); g.moveTo(0, -11 * u); g.lineTo(7.5 * u, 8 * u); g.lineTo(0, 4 * u); g.lineTo(-7.5 * u, 8 * u); g.closePath(); g.fillStyle = '#ffcf1f'; g.strokeStyle = '#1d1b1a'; g.lineWidth = 2.6 * u; g.stroke(); g.fill(); g.restore();
}
let needle = 0, shownV = 0;
function drawDash(dt) {
  const c = $('dash'), g = c.getContext('2d'); fit(c); const u = c.width / 290; g.setTransform(u, 0, 0, u, 0, 0); g.clearRect(0, 0, 290, 250);
  const X = 156, Y = 128, A0 = Math.PI * .75, A1 = Math.PI * 2.08, at = k => lerp(A0, A1, k); needle = damp(needle, me.rpm, 16, dt); shownV = damp(shownV, Math.abs(me.v) * 3.6, 18, dt);
  const q = g.createRadialGradient(X, Y, 30, X, Y, 118); q.addColorStop(0, 'rgba(29,27,26,.9)'); q.addColorStop(.93, 'rgba(29,27,26,.78)'); q.addColorStop(1, 'rgba(29,27,26,0)'); g.fillStyle = q; g.beginPath(); g.arc(X, Y, 118, 0, 7); g.fill();
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineWidth = 7; g.strokeStyle = '#fffaf033'; g.beginPath(); g.arc(X, Y, 100, A0, A1); g.stroke(); g.strokeStyle = '#ff3b22'; g.beginPath(); g.arc(X, Y, 100, at(.84), A1); g.stroke();
  g.strokeStyle = needle > .84 ? '#ff3b22' : '#fffaf0'; g.beginPath(); g.arc(X, Y, 100, A0, at(needle)); g.stroke();
  for (let i = 0; i <= 9; i++) { const a = at(i / 9), cs = Math.cos(a), sn = Math.sin(a); g.strokeStyle = i > 7 ? '#ff5a40' : '#fffaf0'; g.lineWidth = 2.5; g.beginPath(); g.moveTo(X + cs * 94, Y + sn * 94); g.lineTo(X + cs * 84, Y + sn * 84); g.stroke(); g.fillStyle = g.strokeStyle; g.font = 'italic 600 15px "Saira Semi Condensed",sans-serif'; g.fillText(i, X + cs * 72, Y + sn * 72); }
  const a = at(needle); g.strokeStyle = '#ff7a1a'; g.lineWidth = 4.5; g.lineCap = 'round'; g.beginPath(); g.moveTo(X + Math.cos(a) * 52, Y + Math.sin(a) * 52); g.lineTo(X + Math.cos(a) * 97, Y + Math.sin(a) * 97); g.stroke(); g.lineCap = 'butt';
  g.fillStyle = '#fffaf0'; g.font = 'italic 800 60px "Saira Semi Condensed",sans-serif'; g.fillText(Math.round(shownV), X - 3, Y + 4); g.font = 'italic 600 15px "Saira Semi Condensed",sans-serif'; g.fillText('km/h', X, Y + 38);
  g.fillStyle = '#ffcf1f'; g.font = 'italic 800 30px "Saira Semi Condensed",sans-serif'; g.fillText(me.v < -.5 ? 'R' : me.sp < .5 ? 'N' : me.gear, X, Y - 42);
  // 니트로 게이지
  const n = me.nitro / 100, hot = me.boost; for (let i = 0; i < 10; i++) { const on = n * 10 > i + .02, x = 62 + i * 19; g.fillStyle = on ? (hot ? '#fffaf0' : '#ff7a1a') : 'rgba(29,27,26,.75)'; g.beginPath(); g.moveTo(x + 5, 205); g.lineTo(x + 21, 205); g.lineTo(x + 16, 221); g.lineTo(x, 221); g.fill(); }
  g.fillStyle = '#fffaf0'; g.font = '600 14px "IBM Plex Sans KR",sans-serif'; g.shadowColor = '#000'; g.shadowBlur = 5; g.fillText(hot ? '니트로 분사 중' : n > .04 ? '니트로' : '드리프트로 니트로 충전', X, 236); g.shadowBlur = 0;
  g.setTransform(1, 0, 0, 1, 0, 0);
}
const rows = new Map();
function buildBoard() { $('board').textContent = ''; for (const c of cars) { const li = document.createElement('li'); li.innerHTML = '<b></b><i></i><span></span><em></em>'; li.children[2].textContent = c.name; li.classList.toggle('me', c.mine); $('board').append(li); rows.set(c, li); } }
function ranking() { return [...cars].sort((a, b) => (a.fin && b.fin) ? a.fin - b.fin : a.fin ? -1 : b.fin ? 1 : b.dist - a.dist); }
function hudText() {
  const r = ranking(); r.forEach((c, i) => { c.rank = i + 1; const li = rows.get(c); li.style.setProperty('--i', i); li.children[0].textContent = i + 1; li.children[1].style.background = c.col; const lead = r[0]; li.children[3].textContent = i === 0 ? '선두' : c.fin && lead.fin ? '+' + (c.fin - lead.fin).toFixed(1) : '+' + Math.max(0, (lead.dist - c.dist) / Math.max(c.sp || 0, 28)).toFixed(1); });
  $('posN').textContent = me.rank; $('lapN').textContent = clamp(Math.floor(me.dist / L) + 1, 1, LAPS); $('tTotal').textContent = fmt(me.fin || raceT); $('tLap').textContent = fmt(Math.max(0, (me.fin || raceT) - me.lapT)); $('tBest').textContent = best ? fmt(best) : '-';
}

/* ===== 진행 ===== */
const opt = { color: clamp(store.get('color', 0) | 0, 0, COLORS.length - 1), diff: clamp(store.get('diff', 1) | 0, 0, 2), assist: !!store.get('assist', TOUCH) };
let state = 'load', paused = false, raceT = 0, cdT = 0, cdN = 0, doneT = 0, wrong = 0, lastRank = 8;
function start() { snd.init(); resetCars(); letGo(); lastRank = CARS; state = 'count'; cdT = 0; cdN = 0; raceT = 0; doneT = 0; wrong = 0; paused = false; sk.a.fill(0); sg.attributes.al.needsUpdate = true; sk.last = [null, null]; camInit = false; document.body.className = document.body.className.replace(/\b(menu|done)\b/g, '').trim(); for (const i of ['pause', 'result']) $(i).hidden = true; $('lights').className = 'on'; for (const e of $('lights').children) e.className = ''; hudText(); if (document.activeElement) document.activeElement.blur(); }
function toMenu() { state = 'menu'; paused = false; resetCars(); document.body.classList.remove('done'); document.body.classList.add('menu'); for (const i of ['pause', 'result']) $(i).hidden = true; $('lights').className = ''; camInit = false; $('go').focus(); }
function setPause(p) { if (state !== 'race' && state !== 'count') return; paused = p; $('pause').hidden = !p; letGo(); if (p) $('resume').focus(); else document.activeElement.blur(); }
function finish() {
  state = 'done'; doneT = 0; me.auto = true; me.v = Math.max(me.v, 5); me.dv = 0; const r = me.rank; snd.fanfare(); say(r === 1 ? '우승' : `${r}위 완주`, 2.4, 'hot');
}
function showResult() {
  document.body.classList.add('done'); const r = ranking(), est = c => c.fin || raceT + (LAPS * L - c.dist) / 48; $('rTitle').textContent = me.rank === 1 ? '우승했어요' : `${me.rank}위로 완주했어요`;
  $('rSub').textContent = `가장 빠른 랩 ${fmt(Math.min(...me.laps))}, 역대 최고 ${fmt(best)}`; $('rList').textContent = '';
  let prev = 0; r.forEach((c, i) => { const t = prev = Math.max(prev, est(c)), li = document.createElement('li'); li.innerHTML = '<b></b><i></i><span></span><span></span>'; li.children[0].textContent = i + 1; li.children[1].style.background = c.col; li.children[2].textContent = c.name; li.children[3].textContent = fmt(t); li.classList.toggle('me', c.mine); $('rList').append(li); }); $('result').hidden = false; $('again2').focus();
}
function sim(dt) {
  if (state === 'count') {
    cdT += dt; const n = Math.floor(cdT / .9); if (n !== cdN && n <= 4) { cdN = n; const e = $('lights').children; if (n <= 3) { e[n - 1].className = 'r'; snd.tone(440, .25); say(4 - n, .85); } else { $('lights').className = 'on g'; snd.tone(880, .7); say('출발', 1.1, 'hot'); state = 'race'; setTimeout(() => { $('lights').className = ''; }, 1100); } }
    me.thr = keys.up ? 1 : 0; me.rpm = damp(me.rpm, keys.up ? .7 + Math.random() * .1 : .17, 6, dt); return;
  }
  if (state !== 'race' && state !== 'done') return;
  raceT += dt;
  for (const c of cars) {
    const b = Math.floor(c.dist / L), d0 = c.dist; c.auto ? stepAI(c, dt) : stepPlayer(c, dt);
    if (!c.fin && c.dist >= 0 && Math.floor(c.dist / L) > b && b >= 0 && c.dist >= (c.laps.length + 1) * L) {
      const t = raceT - dt * (c.dist % L) / Math.max(c.dist - d0, 1e-3), lap = t - c.lapT; c.laps.push(lap); c.lapT = t;
      if (c.mine) { const rec = !best || lap < best; if (rec) { best = lap; store.set('best', best); } if (c.laps.length < LAPS) { say(rec && c.laps.length > 1 ? `최고 랩 ${fmt(lap)}` : c.laps.length === LAPS - 1 ? '마지막 랩' : `${c.laps.length + 1}랩`, 1.6, 'hot'); snd.tone(1046, .3, .2, 'triangle'); } }
      if (c.laps.length >= LAPS) { c.fin = t; if (c.mine) { ranking().forEach((q, i) => q.rank = i + 1); finish(); } }
    }
  }
  for (let i = 0; i < CARS; i++) for (let j = i + 1; j < CARS; j++) collide(cars[i], cars[j]);
  const k = Math.abs(me.v) * 3.6; let g = 1; while (g < 6 && k > GEAR[g] * (me.boost ? 1.05 : 1)) g++;
  if (g !== me.gear) { if (g > me.gear) me.bump = .5; me.gear = g; } const r = clamp((k - GEAR[g - 1]) / (GEAR[g] - GEAR[g - 1]), 0, 1); me.rpm = damp(me.rpm, (g === 1 ? .16 + r * .8 : .5 + r * .46) - (me.thr ? 0 : .08), 14, dt);
  if (state === 'race') {
    const f = frame(me.s), al = me.vx * f.tx + me.vz * f.tz; wrong = al < -4 ? wrong + dt : 0; if (wrong > 1) { say('역주행', 1, 'warn'); wrong = -.3; }
  } else if (state === 'done') { const was = doneT; doneT += dt; if (was < 3 && doneT >= 3) showResult(); }
}
function poseCar(c, dt) {
  const f = frame(c.s), m = c.m, rel = Math.cos(angDiff(c.yaw - Math.atan2(-f.tx, -f.tz))); m.g.position.set(c.x, roadY(f, c.d), c.z); m.g.rotation.set(Math.atan(f.sl) * rel, c.yaw, Math.atan(f.b) * rel);
  c.roll = damp(c.roll, clamp(-c.yr * c.v * .0022, -.07, .07), 7, dt); c.pitch = damp(c.pitch, clamp((c.acc || 0) * .0014, -.035, .025), 6, dt); const rough = Math.abs(c.d) > HW + 1 ? clamp(c.sp / 30, 0, 1) * .02 : 0;
  m.tilt.rotation.set(c.pitch + rnd(rough), 0, -c.roll + rnd(rough)); m.tilt.position.y = rnd(rough) * .8;
  c.spin -= c.v * dt / .36; m.wheels.forEach(([st, sp], i) => { if (i < 2) st.rotation.y = (c.mine && !c.auto ? c.wheel : c.steer) * .42 * (c.drift ? -.5 : 1); sp.rotation.x = c.spin; });
  m.tail.color.setRGB(...(c.brake ? [3, .22, .12] : [.42, .02, .015])); for (const q of m.fl) { q.visible = !!c.boost; q.scale.set(1, 1, .7 + Math.random() * .7); }
}

/* ===== 카메라 ===== */
let camInit = false, camYaw = 0, orbit = 0; const cp = new T3.Vector3(), ct = new T3.Vector3(), tmp = new T3.Vector3();
function camera(dt) {
  orbit += dt; const f = frame(me.s), y = roadY(f, me.d);
  if (state === 'menu' || state === 'done' && doneT > 2.2) {
    const a = me.yaw + (state === 'menu' ? .62 + Math.sin(orbit * .22) * .42 : orbit * .35), R = innerWidth < innerHeight ? 8.6 : 6.6, wide = innerWidth > innerHeight, sh = wide ? (state === 'menu' ? -2.3 : 1.4) : 0;
    ct.set(me.x + Math.cos(a) * sh, y + (wide ? .75 : -.9), me.z - Math.sin(a) * sh); cp.set(ct.x + Math.sin(a) * R, y + 1.55, ct.z + Math.cos(a) * R); cam.position.copy(cp); cam.fov = 50; cam.up.set(0, 1, 0); cam.lookAt(ct); cam.updateProjectionMatrix(); camInit = false; return;
  }
  const sp = clamp(me.sp / 80, 0, 1.2); let vy = me.yaw; if (me.sp > 6 && me.v > 0) vy = me.yaw + angDiff(Math.atan2(-me.vx, -me.vz) - me.yaw) * .55;
  if (!camInit) { camYaw = vy; camInit = true; cam.fov = 62; } camYaw += angDiff(vy - camYaw) * (1 - Math.exp(-(view === 2 ? 30 : 6.5) * dt));
  const [back, up, ahead, ty] = [[5.9 + sp * .9, 2.25, 7, 1.05], [8.6 + sp * 1.2, 3.5, 8, .9], [-.35, 1.22, 14, .95]][view], sx = Math.sin(camYaw), cz = Math.cos(camYaw);
  me.m.g.visible = view !== 2;
  cp.set(me.x + sx * back, y + up + f.sl * -back * .6, me.z + cz * back); ct.set(me.x - sx * ahead, y + ty + f.sl * ahead, me.z - cz * ahead);
  const d = (cp.x - f.x) * f.rx + (cp.z - f.z) * f.rz, lim = WALL - .5; if (Math.abs(d) > lim) { const o = d - Math.sign(d) * lim; cp.x -= f.rx * o; cp.z -= f.rz * o; }
  shake = damp(shake, 0, 5, dt); const j = CALM ? 0 : shake * .22 + (me.boost ? .02 : 0) + clamp(sp - .75, 0, 1) * .02; cp.x += rnd(j); cp.y += rnd(j); cp.z += rnd(j);
  cam.position.copy(cp); cam.up.set(0, 1, 0); cam.lookAt(ct); cam.rotateZ(me.yr * -.028 * sp); cam.fov = damp(cam.fov, 61 + sp * 15 + (me.boost ? 9 : 0) + (innerWidth < innerHeight ? 14 : 0), 4, dt); cam.updateProjectionMatrix();
}
let frameN = 0, dark = 0;
function ambience(dt) {
  time.value += dt; const t = time.value; frameN++;
  for (const r of movers.rotor) r.rotation.z += dt * 1.15;
  movers.balloon.forEach((b, i) => { const u = b.userData; b.position.set(u.x + Math.sin(t * .05 + i) * 18, u.y + Math.sin(t * .22 + i * 2) * 4, u.z + Math.cos(t * .04 + i) * 14); });
  movers.boat.forEach((b, i) => { b.position.y = b.userData.y + Math.sin(t * 1.1 + i) * .3; b.rotation.z = Math.sin(t * .9 + i * 2) * .07; });
  for (const g of movers.gull) { const u = g.userData, a = u.a + t * .28; g.position.set(u.x + Math.cos(a) * u.r, u.h + Math.sin(t * .7 + u.a) * 3, u.z + Math.sin(a) * u.r); g.rotation.y = -a + Math.PI; const w = Math.sin(t * 7 + u.a) * .5; g.children[0].rotation.z = w; g.children[1].rotation.z = -w; }
  if (frameN % 8 === 1) for (const c of cells) c.im.visible = Math.hypot(c.c.x - cam.position.x, c.c.z - cam.position.z) - c.r < c.far;
  const k = state === 'menu' ? 6 : 34, fx = -Math.sin(me.yaw) * k, fz = -Math.cos(me.yaw) * k, q = 124 / 2048 * 8;
  sun.target.position.set(Math.round((me.x + fx) / q) * q, Math.round(me.m.g.position.y / q) * q, Math.round((me.z + fz) / q) * q); sun.position.copy(sun.target.position).addScaledVector(SUN, 150);
  dark = damp(dark, inCave(me.s) ? 1 : 0, 3.5, dt); hemi.intensity = lerp(1.5, .34, dark); scene.environmentIntensity = lerp(.75, .16, dark); cave.intensity = dark * 60; cave.position.set(me.x + fx * .2, me.m.g.position.y + 5.5, me.z + fz * .2);
}

/* ===== 루프 ===== */
let last = 0, slow = 0, fast = 0, hudT = 0;
function tick(now) {
  requestAnimationFrame(tick); const raw = (now - last) / 1000 || 0; last = now; const dt = Math.min(raw, .05);
  if (!paused) advance(dt); snd.update(!paused && (state === 'race' || state === 'done' || state === 'count')); renderer.render(scene, cam);
  // 느린 기기는 해상도를 자동으로 낮춘다
  if (raw < .2 && state !== 'load') { slow = raw > 1 / 42 ? slow + 1 : Math.max(0, slow - .5); if (slow > 45 && quality > .6) { quality = Math.max(.6, quality * .84); slow = 0; if (quality < 1 && sun.shadow.mapSize.x > 1024) { sun.shadow.mapSize.set(1024, 1024); sun.shadow.map?.dispose(); sun.shadow.map = null; } resize(); } }
}
function advance(dt) {
  const n = Math.max(1, Math.ceil(dt * 90)); for (let i = 0; i < n; i++) sim(dt / n);
  for (const c of cars) poseCar(c, dt); if (state === 'race' || state === 'done') effects(dt); else stepParticles(dt);
  camera(dt); ambience(dt);
  if (state !== 'menu') { drawDash(dt); if ((hudT += dt) > .1) { hudT = 0; hudText(); } if (frameN % 2) drawMap(); }
}
async function boot() {
  const go = $('go');
  COLORS.forEach((c, i) => { const b = document.createElement('button'); b.style.backgroundColor = c; b.setAttribute('aria-label', ['빨강', '노랑', '파랑', '하양', '검정', '초록'][i]); b.onclick = () => { opt.color = i; store.set('color', i); marks(); if (me) paintMe(); }; $('colors').append(b); });
  const marks = () => { [...$('colors').querySelectorAll('button')].forEach((b, i) => b.setAttribute('aria-pressed', i === opt.color)); for (const b of $('diff').querySelectorAll('button')) b.setAttribute('aria-pressed', +b.dataset.d === opt.diff); for (const b of $('assist').querySelectorAll('button')) b.setAttribute('aria-pressed', !!+b.dataset.a === opt.assist); };
  for (const b of $('assist').querySelectorAll('button')) b.onclick = () => { opt.assist = !!+b.dataset.a; store.set('assist', opt.assist); marks(); };
  for (const b of $('diff').querySelectorAll('button')) b.onclick = () => { opt.diff = +b.dataset.d; store.set('diff', opt.diff); marks(); }; marks();
  const fonts = document.fonts?.load ? Promise.race([document.fonts.load('40px "Black Han Sans"', '한라산감귤바람의섬제주유채꽃축제탐라그랑프리출발결승'), new Promise(r => setTimeout(r, 2500))]).catch(() => 0) : 0;
  const [tb, wb, cb] = await Promise.all([unpack('track'), unpack('world'), unpack('car')]); setupTrack(JSON.parse(new TextDecoder().decode(tb)));
  const [w, c] = await Promise.all([parse(wb), parse(cb)]); await fonts;
  makeSky(); makeSea(); buildWorld(w.scene); prepCar(c.scene); makeCars(); buildBoard(); resetCars(); state = 'menu';
  go.disabled = false; go.textContent = '레이스 시작'; go.onclick = start; $('bPause').onclick = () => setPause(true); $('resume').onclick = () => setPause(false);
  $('again1').onclick = $('again2').onclick = start; $('quit1').onclick = $('quit2').onclick = toMenu; requestAnimationFrame(tick);
}
boot().catch(e => { console.error(e); $('go').textContent = '이 브라우저에서 3D를 열 수 없어요'; });
window.__game = { get me() { return me; }, get cars() { return cars; }, get state() { return state; }, get raceT() { return raceT; }, get VPROF() { return VPROF; }, LINEAT: s => samp(LINE, s), VAT: s => samp(VPROF, s), frame, keys, advance, sim, start, renderer, scene, cam, set view(v) { view = v; }, set paused(p) { paused = p; } };
}
