"""제주 해안 서킷: 지형·트랙·소품 모델링과 배치. 실행: python build_world.py [미리보기 폴더]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from common import *

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets')
rng = np.random.default_rng(11)
random.seed(11)
reset()

# ================= 트랙 중심선 =================
P = np.array([(-300, -262, 7), (-120, -268, 7), (60, -262, 7), (230, -250, 8), (345, -205, 10), (400, -110, 14), (365, -10, 17),
              (270, 30, 18), (225, 105, 20), (285, 190, 24), (285, 300, 30), (190, 375, 35), (60, 372, 36), (-50, 315, 34),
              (-110, 225, 30), (-195, 200, 27), (-275, 262, 26), (-385, 270, 23), (-465, 190, 18), (-450, 80, 14), (-385, 0, 12),
              (-400, -85, 10), (-468, -150, 8), (-430, -240, 7)], float)
Q = np.vstack([P, P[:1]])
t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(Q[:, :2], axis=0), axis=1)))]
C = CubicSpline(t, Q, bc_type='periodic')(np.linspace(0, t[-1], 12001))
s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
N = int(round(s[-1] / 4))
L = s[-1]
C = np.stack([np.interp(np.linspace(0, L, N, endpoint=False), s, C[:, k]) for k in range(3)], 1)
C[:, 2] = gaussian_filter1d(C[:, 2], 8, mode='wrap')
T = np.roll(C, -1, 0) - np.roll(C, 1, 0)
T2 = T[:, :2] / np.linalg.norm(T[:, :2], axis=1, keepdims=True)
NR = np.stack([T2[:, 1], -T2[:, 0]], 1)          # 오른쪽 방향
ang = np.unwrap(np.arctan2(T2[:, 1], T2[:, 0]))
kap = gaussian_filter1d((np.roll(ang, -1) - np.roll(ang, 1) + 2 * np.pi * np.eye(N)[0] * 0), 1, mode='nearest')
kap = np.angle(np.exp(1j * (np.roll(ang, -1) - np.roll(ang, 1)))) / (2 * L / N)
kap = gaussian_filter1d(kap, 3, mode='wrap')     # + = 왼쪽 커브
bank = np.clip(gaussian_filter1d(kap, 6, mode='wrap') * 5, -.09, .09)   # 뱅크각(안쪽이 낮음)
HW, WALL = 7.5, 12.0
print('TRACK %.0fm, N=%d, min R=%.0fm' % (L, N, 1 / np.abs(kap).max()))
near = lambda x, y: int(np.argmin((C[:, 0] - x) ** 2 + (C[:, 1] - y) ** 2))
I_START = near(-60, -268)
C, T2, NR, kap, bank = (np.roll(a, -I_START, 0) for a in (C, T2, NR, kap, bank))
TUN = (near(215, 362), near(20, 358))            # 용암동굴 구간 (index)
print('tunnel', TUN)
tree2 = cKDTree(C[:, :2])


def at(i, d, h=0.):
    """트랙 좌표 -> 월드 (d: 오른쪽 +)"""
    i = i % N
    a = int(i); b = (a + 1) % N; f = i - a
    c = C[a] * (1 - f) + C[b] * f
    n = NR[a] * (1 - f) + NR[b] * f
    k = bank[a] * (1 - f) + bank[b] * f
    return (c[0] + n[0] * d, c[1] + n[1] * d, c[2] + k * np.clip(d, -WALL, WALL) + h)


# ================= 지형 =================
def fbm(x, y, sc, o=4, seed=0):
    v = np.zeros(x.shape); a = 1.; tot = 0
    X, Y = x.ravel(), y.ravel()
    out = np.zeros(X.size)
    for k in range(o):
        f = 2 ** k / sc
        out += a * np.fromiter((noise.noise((p * f + seed, q * f - seed, seed * 1.3)) for p, q in zip(X, Y)), float, X.size)
        tot += a; a *= .5
    return (out / tot).reshape(x.shape)


def axis(lo, hi, st, ext):
    a = list(np.arange(lo, hi + .1, st))
    d = st
    while a[-1] < ext:
        d *= 1.12; a.append(a[-1] + d)
    d = st
    while a[0] > -ext:
        d *= 1.12; a.insert(0, a[0] - d)
    return np.array(a)


ax, ay = axis(-520, 460, 6, 1500), axis(-320, 430, 6, 1500)
GX, GY = np.meshgrid(ax, ay)
SS = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
n1 = fbm(GX, GY, 260, 4, 1)
n2 = fbm(GX, GY, 60, 3, 5)
r = np.hypot((GX + 20) / 1.12, (GY - 190) / 1.0)
coast = 610 + n1 * 170                                    # 섬 외곽
edge = np.minimum(coast - r, GY + 318 + n1 * 60)          # 남쪽은 직선 해안
base = -14 + 22 * SS(-40, 28, edge) + 12 * SS(40, 330, edge) + n2 * 3.0 * SS(10, 80, edge)
hill = 230 * np.exp(-(np.hypot(GX + 60, GY - 690) / 190) ** 1.6) * (1 + .25 * n2)   # 한라산
crater = np.hypot(GX + 60, GY - 690); hill -= 45 * np.exp(-(crater / 45) ** 2)
oreum = sum(h * np.exp(-(np.hypot(GX - x, GY - y) / w) ** 2) for x, y, h, w in
            ((60, 120, 34, 75), (-260, 60, 30, 70), (430, 250, 45, 80), (-560, 330, 40, 90), (115, 375, 30, 70), (130, -90, 16, 60)))
H = base + (hill + oreum) * SS(-10, 60, edge)
# 성산일출봉: 바다 위 응회구 (절벽 + 분화구)
R = np.hypot(GX - 640, GY + 250); rr = R + n2 * 22
tuff = 95 * SS(128, 98, rr) - 38 * SS(88, 40, rr) + 9 * n2 * SS(150, 90, rr)
H = np.maximum(H, -14 + np.where(rr < 175, 18 * SS(175, 130, rr), 0) + tuff)
H = np.maximum(H, -14 + 21 * SS(50, 0, np.abs(GY + 170 + n1 * 60)) * SS(400, 440, GX) * SS(660, 600, GX))  # 연결 목
# 트랙 성토/절토
dist, idx = tree2.query(np.c_[GX.ravel(), GY.ravel()])
dist, idx = dist.reshape(GX.shape), idx.reshape(GX.shape)
zt = C[idx, 2]
w = SS(17, 62, dist)
H = (zt - .75) * (1 - w) + H * w
H = np.where(dist < 17, zt - .75 - 1.0 * SS(14, 8, dist), H)
TREE_H = H


def ground(x, y):
    i = np.clip(np.searchsorted(ax, x) - 1, 0, len(ax) - 2); j = np.clip(np.searchsorted(ay, y) - 1, 0, len(ay) - 2)
    u = (x - ax[i]) / (ax[i + 1] - ax[i]); v = (y - ay[j]) / (ay[j + 1] - ay[j])
    return H[j, i] * (1 - u) * (1 - v) + H[j, i + 1] * u * (1 - v) + H[j + 1, i] * (1 - u) * v + H[j + 1, i + 1] * u * v


gy_, gx_ = np.gradient(H, ay, ax)
slope = np.hypot(gx_, gy_)
canola_n = fbm(GX, GY, 95, 2, 9)
CAN = SS(.02, .10, canola_n) * SS(.42, .28, slope) * SS(4.5, 6.5, H) * SS(75, 45, H) * SS(230, 120, dist)
col = np.zeros((*H.shape, 3))
mixc = lambda c, hexa, k: c * (1 - k[..., None]) + np.array(lin(hexa)) * k[..., None]
col[:] = lin('#6fa03c')
col = mixc(col, '#4d8433', SS(-.15, .3, n2))
col = mixc(col, '#92ad48', SS(.05, .4, n1))
col = mixc(col, '#f2c81e', CAN)
col = mixc(col, '#2f6a34', SS(60, 110, H))
col = mixc(col, '#77806a', SS(165, 215, H))
col = mixc(col, '#e9dcb4', SS(4.4, 2.4, H))
col = mixc(col, '#57504a', SS(.62, 1.0, slope))
col = mixc(col, '#3b8f98', SS(.3, -5, H))
nz = np.dstack([-gx_, -gy_, np.ones_like(H)]); nz /= np.linalg.norm(nz, axis=2, keepdims=True)
# 지형 AO: 주변 평균보다 낮으면 어둡게
from scipy.ndimage import uniform_filter
ao = np.clip(1 + (H - uniform_filter(H, 9)) * .035, .62, 1.12)
col = np.clip(col * ao[..., None] * (1 + .10 * n2[..., None]), 0, 1)
ny, nx = H.shape
me = bpy.data.meshes.new('Terrain')
V = np.dstack([GX, GY, H]).reshape(-1, 3)
q = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)).ravel()
F = np.stack([q, q + 1, q + nx + 1, q + nx], 1)
F = F[~np.all(H.ravel()[F] < -12.5, axis=1)]              # 깊은 바다 바닥 제거
F = F[~np.all(dist.ravel()[F] < 7, axis=1)]
me.from_pydata(V.tolist(), [], F.tolist())
terrain = link('Terrain', me, [mat('Terrain', '#ffffff', 0, 1)])
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
a.data.foreach_set('color', np.c_[col.reshape(-1, 3), np.ones(ny * nx)].ravel())
me.color_attributes.active_color = a
print('terrain tris', len(F) * 2)

# ================= 트랙 스윕 메시 =================
def sweep(name, sec, m, cols, uv=None, rngi=None, smooth=True, step=1):
    """sec(i) -> [(d,h)...] 단면을 트랙을 따라 스윕. cols: 구간별 색 또는 함수(i,k)"""
    ids = list(range(0, N, step)) if rngi is None else list(range(rngi[0], rngi[1] + 1, step))
    closed = rngi is None
    vs, fs, cc, uvs = [], [], [], []
    n = len(sec(0))
    for i in ids:
        vs += [at(i, d, h) for d, h in sec(i)]
    M = len(ids)
    for a in range(M if closed else M - 1):
        b = (a + 1) % M
        for k in range(n - 1):
            fs.append((a * n + k, a * n + k + 1, b * n + k + 1, b * n + k))
            c = cols(ids[a], k) if callable(cols) else cols[k]
            cc += [(*lin(c), 1)] * 4
            if uv:
                v0, v1 = a * step * L / N, (a + 1) * step * L / N
                uvs += [(uv[k], v0 / 24), (uv[k + 1], v0 / 24), (uv[k + 1], v1 / 24), (uv[k], v1 / 24)]
    o = mesh(name, vs, fs, [m], smooth=smooth)
    a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    a.data.foreach_set('color', np.array(cc).ravel())
    o.data.color_attributes.active_color = a
    if uvs:
        u = o.data.uv_layers.new(name='UV')
        u.data.foreach_set('uv', np.array(uvs).ravel())
    return o


PROP = mat('Prop', '#ffffff', 0, .85)
ROADM = mat('Road', '#ffffff', 0, .9)
intun = lambda i: TUN[0] - 2 <= i <= TUN[1] + 2
road = sweep('Road', lambda i: [(-HW, 0), (-HW / 2, .03), (0, .045), (HW / 2, .03), (HW, 0)], ROADM, lambda i, k: '#8a8480' if intun(i) else '#ffffff', [0, .25, .5, .75, 1])
kerbon = gaussian_filter1d((np.abs(kap) > .0075).astype(float), 4, mode='wrap') > .12
objs = [terrain, road]
for sx in (-1, 1):
    vsec = lambda i: [(sx * d, h) for d, h in ((HW - .02, -.02), (HW + 1.3, -.03), (WALL - .6, -.06), (WALL + .8, -.10), (WALL + 3.5, -.55), (WALL + 7, -2.2))]
    vcol = lambda i, k: ('#55504b', '#4a4643', '#3d3a38', '#3d3a38', '#3d3a38')[k] if intun(i) else ('#8b8a52', '#6f9a3e', '#668f3a', '#5f8a38', '#5f8a38')[k]
    v = sweep('Verge%d' % sx, vsec, mat('Terrain', '#fff'), vcol)
    if sx > 0:
        v.data.flip_normals() if v.data.polygons[0].normal.z < 0 else None
    objs.append(v)
    # 연석: 켜진 구간만 (2샘플=8m 이므로 4m 줄무늬)
    vs, fs, cc = [], [], []
    for i in range(N):
        if kerbon[i] and not intun(i):
            for h in range(2):
                b = len(vs)
                for f in (i + h * .5, i + (h + 1) * .5):
                    vs += [at(f, sx * (HW - .15), .02), at(f, sx * (HW + .45), .10), at(f, sx * (HW + 1.15), .02)]
                c = (*lin('#d8261c' if (i * 2 + h) // 1 % 2 else '#f4f1ea'), 1)
                for k in range(2):
                    fs.append((b + k, b + k + 1, b + k + 4, b + k + 3)); cc += [c] * 4
    k = mesh('Kerb%d' % sx, vs, fs, [PROP])
    a = k.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.array(cc).ravel()); k.data.color_attributes.active_color = a
    objs.append(k)
for o in objs[1:]:                              # 모든 노면 법선을 위로
    if sum(p.normal.z for p in o.data.polygons) < 0:
        o.data.flip_normals()

# 가드레일 / 돌담 구간 구분
stone = lambda i: ((i // 45) % 3 == 1) and not intun(i) and not (i > N - 60 or i < 45)
rail_parts = []
for sx in (-1, 1):
    i = 0
    while i < N:
        if stone(i) or intun(i):
            i += 1; continue
        j = i
        while j + 1 < N and not stone(j + 1) and not intun(j + 1):
            j += 1
        e = min(j + 1, N)
        prof = [(0, .42), (.07, .50), (0, .58), (.07, .68), (0, .76), (-.03, .76), (-.03, .42), (0, .42)]
        o = sweep('rail', lambda k: [(sx * (WALL + .05 - d), h) for d, h in prof], PROP, ['#d9dde0', '#aeb4b8', '#d9dde0', '#aeb4b8', '#c8ccd0', '#8b9094', '#8b9094'], rngi=(i, e), smooth=False)
        rail_parts.append(o)
        vs, fs, cc = [], [], []
        for p in range(i, e, 1):
            b = len(vs)
            for hh in (-.3, .74):
                for dx, dd in ((-.06, .08), (.06, .08), (.06, .2), (-.06, .2)):
                    vs.append(at(p + dx / 4, sx * (WALL + dd), hh))
            for k in range(4):
                l = (k + 1) % 4
                fs.append((b + k, b + l, b + 4 + l, b + 4 + k)); cc += [(*lin('#6d7276'), 1)] * 4
        o = mesh('post', vs, fs, [PROP])
        a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.array(cc).ravel()); o.data.color_attributes.active_color = a
        rail_parts.append(o)
        i = j + 1
objs.append(join(rail_parts, 'Rails'))

# 용암동굴: 안쪽 아치 + 바깥 현무암 언덕
def rock(i, k, amp, seed):
    return amp * noise.noise((i * .35 + seed, k * .8, seed))


arch = [math.pi * a / 14 for a in range(15)]
inner = sweep('TunIn', lambda i: [(-(WALL + 1.2 + rock(i, k, .9, 2)) * math.cos(a) * 1.0, -1.2 + (9.6 + rock(i, k, 1.1, 4)) * math.sin(a) ** .8 if 0 < k < 14 else -1.2) for k, a in enumerate(arch)],
              PROP, lambda i, k: ('#4b423c', '#5a4d44', '#463d38', '#524740')[(i * 7 + k * 3) % 4], rngi=TUN, smooth=False)
def outsec(i):
    e = min(i - TUN[0], TUN[1] - i); g = SS(-1, 7, np.float64(e))
    return [(-(WALL + 2.0 + (13 * g + 2) * (1 - math.sin(a) * .55) * 1.1 + rock(i, k, 4, 7) * g) * math.cos(a), -3 + (13.4 + 7 * g + rock(i, k, 4, 9) * (.25 + g)) * math.sin(a) ** .7 if 0 < k < 14 else -6) for k, a in enumerate(arch)]
outer = sweep('TunOut', outsec, PROP, lambda i, k: ('#4e8335', '#5d9139', '#477a31')[(i * 5 + k) % 3] if 3 < k < 10 else ('#4a443f', '#57504a', '#3f3a36')[(i * 3 + k) % 3], rngi=TUN, smooth=False)
faces_ = []
for i in TUN:                                    # 동굴 입구 테두리
    A = [at(i, d, h) for d, h in [(-(WALL + 1.2 + rock(i, k, .9, 2)) * math.cos(a), -1.2 + (9.6 + rock(i, k, 1.1, 4)) * math.sin(a) ** .8 if 0 < k < 14 else -1.2) for k, a in enumerate(arch)]]
    B = [at(i, d, h) for d, h in outsec(i)]
    o = mesh('lip', A + B, [(k, k + 1, 15 + k + 1, 15 + k) for k in range(14)], [PROP])
    a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.array([(*lin('#3d3733'), 1)] * 56).ravel()); o.data.color_attributes.active_color = a
    faces_.append(o)
tunnel = join([inner, outer] + faces_, 'Tunnel')
objs.append(tunnel)
# 동굴 조명
LAMP = mat('Lamp', '#ffb257', 0, .5, 4)
lamps = [box((.25, 1.4, .18), (0, 0, 0), LAMP) for _ in range((TUN[1] - TUN[0] - 1) // 4 * 2)]
for q_, o in enumerate(lamps):
    i = TUN[0] + 2 + (q_ // 2) * 4; sx = -1 if q_ % 2 else 1
    place(o, at(i, sx * 9.6, 5.4), (0, 0, math.atan2(-T2[i % N, 0], T2[i % N, 1])))
objs.append(join(lamps, 'Lamps'))

# ================= 소품 프로토타입 =================
exec(open(os.path.join(HERE, 'props.py'), encoding='utf8').read())

# ================= 배치 =================
inst = {}
put = lambda k, x, y, z, rot=0., sc=1.: inst.setdefault(k, []).append([round(float(x), 2), round(float(z), 2), round(float(-y), 2), round(float(rot), 3), round(float(sc), 3)])
hd = lambda i: math.atan2(-T2[i % N, 0], T2[i % N, 1])     # +Y 가 진행방향이 되는 z회전


def putT(k, i, d, h=0., rot=0., sc=1., snap=False):
    x, y, z = at(i, d, h)
    if snap: z = ground(x, y) + h
    put(k, x, y, z, hd(int(i)) + rot, sc)


taken = []
def free(x, y, r_):
    for a, b, c in taken:
        if (a - x) ** 2 + (b - y) ** 2 < (c + r_) ** 2: return False
    return True


# 출발 구역
putT('Gantry', 3, 0, -.05)
for i in range(-22, 10, 8):
    putT('Stand', i, 21, -.5, math.pi / 2); x, y, _ = at(i, 25); taken.append((x, y, 21))
for i in (-6, 12):
    for sx in (-1, 1): putT('Hareubang', i, sx * 14.6, -.2, sx * math.pi / 2, 1.25)
for i in range(-34, 60, 6): putT('Flag', i, -13.6, -.3)
# 돌담
for i in range(N):
    if stone(i):
        for sx in (-1, 1):
            for f in (.25, .75): putT('Wall', i + f, sx * (WALL + .45), -.12, math.pi if random.random() < .5 else 0)
# 커브 표지판·타이어 벽
i = 0
while i < N:
    if abs(kap[i]) > .012 and not intun(i):
        sx = 1 if kap[i] > 0 else -1
        putT('ChevL' if kap[i] > 0 else 'ChevR', i, sx * (WALL + 1.6), -.1, 0)
        if not stone(i): putT('Tyres', i + 2, sx * (WALL - .5), -.05)
        i += 5
    else: i += 1
for i, k in ((40, 'BoardA'), (92, 'BoardB'), (150, 'BoardC'), (N - 62, 'BoardB'), (N - 150, 'BoardA'), (N // 2 + 40, 'BoardC'), (N // 2 - 95, 'BoardA')):
    if not intun(i):
        putT(k, i, WALL + 5.5, -.3); x, y, _ = at(i, WALL + 5); taken.append((x, y, 7))
# 바다/랜드마크
def nearland(x0, y0):
    return ground(np.float64(x0), np.float64(y0))
for x, y, k, ro, sc in ((330, -292, 'Lighthouse', 0, 1.), (-520, -230, 'Lighthouse', 0, .8)):
    put(k, x, y, max(nearland(x, y), 1.2), ro, sc); taken.append((x, y, 14))
for q_ in range(7):
    put('Turbine', -430 + q_ * 118, -470 - 40 * math.sin(q_ * 1.7), -1, math.radians(-160), 1)
for x, y in ((-60, 95), (420, 255), (-560, 330)):
    put('Turbine', x, y, nearland(x, y) - .5, math.radians(200), .9); taken.append((x, y, 9))
for x, y, z, k in ((-150, 60, 75, 1), (260, -60, 95, .9), (-330, 420, 110, 1.1), (520, 60, 85, 1), (120, 520, 120, 1.2)):
    put('Balloon', x, y, z, x, k)
for q_ in range(9):
    a = rng.uniform(-2.6, -.2); put('Boat', math.cos(a) * rng.uniform(520, 800), -330 + math.sin(a) * rng.uniform(30, 260), .1, rng.uniform(0, 6.3), rng.uniform(.9, 1.4))
# 마을: 트랙에서 24~75m 떨어진 평지
def scatter(k, n, dmin, dmax, r_, cond, sc=(.8, 1.2), face=False, sink=0., tries=30):
    done = 0
    for _ in range(n * tries):
        if done >= n: break
        i = int(rng.integers(N)); d = rng.uniform(dmin, dmax) * rng.choice((-1, 1))
        x, y = C[i, :2] + NR[i] * d
        dd, ii = tree2.query((x, y))
        if dd < dmin - .5 or (TUN[0] - 6 <= ii <= TUN[1] + 6 and dd < 34): continue
        z = ground(x, y)
        gi, gj = min(np.searchsorted(ax, x), nx - 1), min(np.searchsorted(ay, y), ny - 1)
        if not cond(z, slope[gj, gi], CAN[gj, gi], x, y): continue
        if not free(x, y, r_): continue
        if r_ > 1: taken.append((x, y, r_))
        s_ = rng.uniform(*sc)
        put(k, x, y, z - sink, hd(ii) + (math.pi / 2 if d > 0 else -math.pi / 2) if face else rng.uniform(0, 6.28), s_); done += 1
    return done


village = lambda z, sl, c, x, y: z > 4 and sl < .28 and (x > 180 and y < 120 or x < -330 or abs(x + 170) < 90 and y > 130)
for k in ('HouseA', 'HouseB', 'HouseC'): scatter(k, 16, 27, 95, 8, village, (.95, 1.15), True, .3)
scatter('Tangerine', 170, 19, 80, 2.4, lambda z, sl, c, x, y: z > 5 and sl < .3 and (x < -200 or y > 120) and c < .3, (.85, 1.2))
for i in list(range(16, 125, 7)) + list(range(N - 130, N - 34, 7)):
    for sx in (-1, 1):
        if sx > 0 or i % 2 == 0:
            x, y, _ = at(i, sx * 16.5)
            if free(x, y, 1): putT('Palm', i, sx * 16.5, -.5, rng.uniform(0, 6), rng.uniform(.85, 1.15)); taken.append((x, y, 1.5))
scatter('Pine', 480, 19, 230, 2.6, lambda z, sl, c, x, y: z > 6 and sl < .75 and c < .2, (.75, 1.45), sink=.2)
scatter('Tree', 330, 19, 200, 2.8, lambda z, sl, c, x, y: z > 6 and sl < .6 and c < .2, (.75, 1.35), sink=.2)
for _ in range(700):                             # 산 중턱 숲
    x, y = rng.uniform(-330, 230), rng.uniform(440, 820); z = ground(x, y)
    if 25 < z < 150: put('Pine', x, y, z - .3, rng.uniform(0, 6), rng.uniform(1, 1.7))
scatter('RockA', 170, 15.5, 90, .9, lambda z, sl, c, x, y: z > .5, (.5, 1.7), sink=.1)
scatter('RockB', 110, 15.5, 150, .9, lambda z, sl, c, x, y: z > -1 and (z < 6 or sl > .4), (.8, 3.2), sink=.2)
scatter('Canola', 4200, 14.2, 58, 0, lambda z, sl, c, x, y: c > .45, (.8, 1.35), sink=.1, tries=14)
scatter('Grass', 1500, 13.6, 30, 0, lambda z, sl, c, x, y: c < .4 and z > 4, (.7, 1.4), sink=.05)
print({k: len(v) for k, v in inst.items()})

exp = objs + list(protos.values())
for o in exp:
    if o.name != 'Road':                         # 텍스처가 없는 소품의 UV 제거
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
export(os.path.join(OUT, 'world.glb'), exp)
R3 = lambda v: round(float(v), 3)
json.dump(dict(length=R3(L), hw=HW, wall=WALL, tunnel=TUN,
               p=[[R3(c[0]), R3(c[2]), R3(-c[1])] for c in C],
               t=[[R3(a[0]), R3(-a[1])] for a in T2], k=[round(float(v), 5) for v in kap], b=[round(float(v), 4) for v in bank], inst=inst),
          open(os.path.join(OUT, 'track.json'), 'w'), separators=(',', ':'))

# ================= .blend 저장: 실제 배치까지 인스턴스로 =================
for k, L_ in inst.items():
    for x, z, my, ro, sc in L_:
        for nme in ([k, 'Rotor'] if k == 'Turbine' else [k]):
            o = bpy.data.objects.new(nme + '_i', protos[nme].data)
            o.location = (x, -my, z); o.rotation_euler = (0, 0, ro); o.scale = (sc,) * 3
            if nme == 'Rotor':
                o.location = o.location + Matrix.Rotation(ro, 3, 'Z') @ Vector((0, 4.2 * sc, 62 * sc))
            bpy.context.scene.collection.objects.link(o)
for o in protos.values(): o.hide_render = True; o.hide_viewport = True
sea = box((6000, 6000, .1), (0, 0, -.05), mat('Sea', '#1c8fb0', .1, .15))
for m in (PROP, mat('Terrain', '#fff'), ROADM):  # 버텍스 컬러를 뷰포트/렌더에 연결
    nt = m.node_tree; vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.links.new(vc.outputs[0], b.inputs['Base Color'])
if len(sys.argv) > 1:
    D = sys.argv[1]
    which = sys.argv[2] if len(sys.argv) > 2 else 'all'
    if which in ('all', 'over'): preview(D + '/w_over.png', (300, -900, 620), (0, 60, 0), samples=10, lens=32)
    if which in ('all', 'start'):
        a = at(-14, 0, 4); b = at(6, 0, 3); preview(D + '/w_start.png', a, b, samples=12, lens=28)
else:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, 'world.blend')), compress=True)
