"""GT 레이스카 모델링. 실행: python build_car.py [미리보기 폴더]
앞쪽 = +Y (glTF에서는 -Z), 단위 m."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
reset()
PAINT = mat('Paint', '#e8401c', .35, .32)
ACC = mat('Accent', '#ffffff', .1, .4)
GLASS = mat('Glass', '#0a1016', .2, .06)
CARB = mat('Carbon', '#17181b', .2, .5)
BLACK = mat('Black', '#060607', 0, .8)
METAL = mat('Metal', '#b9bec6', .95, .25)
RIM = mat('Rim', '#2b2d32', .85, .3)
RUB = mat('Rubber', '#121214', 0, .9)
TAIL = mat('TailLight', '#ff1a12', 0, .3, 3)
HEAD = mat('HeadLight', '#eaf4ff', 0, .2, 3)
CAL = mat('Caliper', '#ffc400', .2, .4)
FY, RY, WR, TX = 1.42, -1.32, .36, .885      # 앞/뒤 차축, 바퀴 반지름, 윤거/2


def loft(name, secs, mats, fm, caps=True, level=2, crease=None):
    """secs: [(y,[(x,z)...])]  첫/마지막 점은 x=0. 좌우 대칭 케이지 -> 서브디비전"""
    n = len(secs[0][1])
    vs, fs, ms = [], [], []
    ring = 2 * n - 2
    for y, pts in secs:
        for x, z in pts:
            vs.append((x, y, z))
        for x, z in reversed(pts[1:-1]):
            vs.append((-x, y, z))
    for s in range(len(secs) - 1):
        for k in range(ring):
            l = (k + 1) % ring
            col = k if k < n - 1 else ring - 1 - k
            fs.append((s * ring + k, (s + 1) * ring + k, (s + 1) * ring + l, s * ring + l))
            ms.append(fm(s, col))
    if caps:
        for s, flip in ((0, 0), (len(secs) - 1, 1)):
            b = s * ring
            R = lambda i: b + i
            L = lambda i: b + (ring - i) % ring
            for i in range(n - 1):
                f = [R(i), R(i + 1), L(i + 1), L(i)]
                f = list(dict.fromkeys(f))
                fs.append(tuple(f if not flip else f[::-1]))
                ms.append(fm(-1 - flip, i))
    o = mesh(name, vs, fs, mats, ms, True)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if crease:
        cl = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
        for e in bm.edges:
            a, b = e.verts
            e[cl] = crease(a.co, b.co)
    bm.to_mesh(o.data)
    bm.free()
    return mod(o, 'SUBSURF', levels=level, render_levels=level)


# ---------- 차체 ----------
#    y     z중앙  어깨x 어깨z  옆x   옆z  아래x 아래z 바닥z
T = [(-2.30, .84, .74, .82, .86, .62, .86, .40, .30),
     (-2.22, .93, .82, .91, .95, .66, .94, .36, .22),
     (-1.90, .92, .84, .95, 1.00, .68, .97, .30, .15),
     (-1.32, .88, .84, .985, 1.03, .70, 1.00, .28, .13),
     (-.72, .85, .83, .93, .97, .66, .95, .27, .12),
     (-.10, .82, .82, .84, .90, .62, .93, .26, .12),
     (.60, .80, .82, .83, .92, .60, .95, .26, .12),
     (1.05, .78, .80, .87, .97, .62, .97, .27, .12),
     (1.42, .74, .78, .885, 1.00, .63, .98, .28, .12),
     (1.85, .66, .74, .77, .96, .55, .95, .27, .12),
     (2.20, .55, .64, .60, .84, .44, .86, .25, .13),
     (2.36, .45, .54, .47, .70, .37, .72, .25, .16)]
secs = []
for y, zt, xs, zs, xm, zm, xl, zl, zb in T:
    secs.append((y, [(0, zt), (.17, zt), (xs * .74, zt + (zs - zt) * .35), (xs, zs), (xm, zm), (xl, zl), (xl - .05, zb), (0, zb)]))


def bm_mat(s, c):
    if s == -1:
        return 2 if c >= 4 else 0       # 뒷면 아래 = 카본
    if c == 0:
        return 1                        # 가운데 스트라이프
    return 2 if c >= 5 else 0           # 사이드 스커트/바닥


body = loft('body', secs, [PAINT, ACC, CARB, BLACK], bm_mat, level=3,
            crease=lambda a, b: .55 if abs(a.z - b.z) < .2 and a.z < .42 and abs(a.x) > .6 and abs(a.y - b.y) > .05 else 0)
# 휠 아치 불리언
for y in (FY, RY):
    for sx in (-1, 1):
        c = cyl(.42, .42, .5, (sx * 1.12, y, WR), BLACK, 40, (0, -sx * math.pi / 2, 0))
        m = body.modifiers.new('b', 'BOOLEAN')
        m.operation, m.object, m.solver = 'DIFFERENCE', c, 'EXACT'
        m.material_mode = 'TRANSFER'
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), depsgraph=dg)
        body.modifiers.clear()
        body.data = me
        bpy.data.objects.remove(c)
parts = [body]
# 아치 플레어 (두께감 있는 휠 립)
for y in (FY, RY):
    for sx in (-1, 1):
        prof = []
        vs, fs = [], []
        N = 22
        for i in range(N + 1):
            a = math.radians(-8 + 196 * i / N)
            for r, x in ((.412, .88), (.412, 1.035 if y < 0 else 1.015), (.43, 1.03 if y < 0 else 1.01), (.475, .93 if y < 0 else .90)):
                vs.append((sx * x, y + r * math.cos(a), WR + r * math.sin(a)))
        for i in range(N):
            for k in range(3):
                f = (i * 4 + k, i * 4 + k + 1, i * 4 + k + 5, i * 4 + k + 4)
                fs.append(f if sx < 0 else f[::-1])
        parts.append(mesh('flare', vs, fs, [CARB], smooth=True))

# ---------- 캐빈 ----------
#     y     중앙z  지붕x 지붕z 벨트x 벨트z
G = [(-1.78, .925, .50, .915, .66, .88),
     (-1.10, 1.10, .52, 1.06, .76, .88),
     (-.78, 1.18, .54, 1.14, .79, .86),
     (-.70, 1.19, .54, 1.15, .79, .86),
     (-.12, 1.235, .56, 1.19, .80, .82),
     (-.04, 1.235, .56, 1.19, .80, .82),
     (.30, 1.20, .55, 1.155, .80, .80),
     (.42, 1.165, .55, 1.12, .80, .80),
     (1.10, .84, .60, .82, .77, .78),
     (1.22, .77, .60, .75, .74, .73)]
gs = [(y, [(0, zt), (.17, zt), (xr, zr), (xb, zb), (0, zb - .05)]) for y, zt, xr, zr, xb, zb in G]


def gmat(s, c):
    if s < 0 or c == 3:
        return 0
    if c == 2:
        return 0 if s in (0, 4, 8) else 2
    if s in (0, 1):
        return 2
    if s in (7, 8):
        return 2
    return 1 if c == 0 else 0


cab = loft('cabin', gs, [PAINT, ACC, GLASS], gmat, level=3,
           crease=lambda a, b: .5 if abs(a.x) > .45 and abs(b.x) > .45 and abs(a.y - b.y) > .05 else 0)
parts.append(cab)

# ---------- 뒤: 윙, 디퓨저, 램프, 배기구 ----------
def wing_plane(w, y, z, chord, m, tilt=.16):
    vs, fs = [], []
    prof = [(-.5, 0), (-.25, .035), (.15, .05), (.5, .018), (.5, .0), (.1, -.012), (-.25, -.01)]
    xs = [-w, -w * .4, 0, w * .4, w]
    for x in xs:
        dip = .03 * (1 - (x / w) ** 2)
        for a, b in prof:
            yy, zz = a * chord, b
            vs.append((x, y + yy * math.cos(tilt) + zz * math.sin(tilt), z - dip - yy * math.sin(tilt) + zz * math.cos(tilt)))
    n = len(prof)
    for i in range(len(xs) - 1):
        for k in range(n):
            l = (k + 1) % n
            fs.append((i * n + k, i * n + l, (i + 1) * n + l, (i + 1) * n + k))
    fs += [tuple(range(n))[::-1], tuple(range((len(xs) - 1) * n, len(xs) * n))]
    o = mesh('wing', vs, fs, [m])
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o


parts += [wing_plane(.93, -2.16, 1.33, .36, CARB), wing_plane(.93, -2.36, 1.41, .13, PAINT, .5)]
for sx in (-1, 1):
    parts.append(box((.022, .50, .27), (sx * .94, -2.20, 1.33), PAINT, bevel=.008))
    parts.append(box((.026, .16, .50), (sx * .42, -2.06, 1.10), CARB, (.22, 0, 0), .006))
    # 테일램프: 가로로 긴 바 + 안쪽 블록
    parts.append(box((.50, .07, .055), (sx * .55, -2.275, .775), TAIL, (0, 0, sx * .10), .012))
    parts.append(box((.055, .07, .16), (sx * .80, -2.225, .705), TAIL, (0, 0, sx * .22), .012))
    parts.append(box((.58, .06, .13), (sx * .53, -2.255, .765), BLACK, (0, 0, sx * .10), .02))
    # 배기구
    parts.append(lathe([(.035, .0), (.062, .0), (.062, .16), (.052, .16), (.052, .02)], METAL, 20, name='ex'))
    place(parts[-1], (sx * .27, -2.24, .43), (math.pi / 2, 0, 0))
    parts.append(cyl(.05, .05, .02, (sx * .27, -2.30, .43), BLACK, 16, (math.pi / 2, 0, 0)))
    # 뒤 범퍼 통풍구
    for i in range(3):
        parts.append(box((.17, .05, .018), (sx * .74, -2.285, .56 - i * .04), BLACK, (0, 0, sx * .12)))
parts.append(box((1.05, .05, .19), (0, -2.285, .50), CARB, bevel=.02))
parts.append(box((.10, .05, .05), (0, -2.33, .32), TAIL, bevel=.01))        # 레인라이트
parts.append(box((1.62, .55, .03), (0, -2.14, .20), CARB, (-.22, 0, 0)))
for i in range(7):
    parts.append(box((.016, .55, .15), ((i - 3) * .23, -2.17, .21), CARB, (-.16, 0, 0)))
# ---------- 앞/옆 ----------
parts.append(box((1.56, .44, .025), (0, 2.18, .125), CARB, bevel=.008))      # 스플리터
parts.append(box((1.04, .10, .15), (0, 2.335, .30), BLACK, bevel=.03))
for i in range(4):
    parts.append(box((1.0, .02, .010), (0, 2.387, .25 + i * .033), CARB))
for sx in (-1, 1):
    parts.append(box((.30, .16, .055), (sx * .62, 2.10, .585), HEAD, (.50, sx * .16, -sx * .42), .02))
    parts.append(box((.36, .17, .085), (sx * .62, 2.085, .572), BLACK, (.50, sx * .16, -sx * .42), .02))
    parts.append(box((.24, .10, .15), (sx * .70, 2.22, .30), BLACK, (0, 0, -sx * .5), .03))
    parts.append(box((.06, 1.95, .05), (sx * .985, .05, .155), CARB, bevel=.012))   # 사이드 스커트
    parts.append(box((.20, .13, .11), (sx * .93, .60, .955), PAINT, (0, 0, sx * .12), .035))   # 미러
    parts.append(box((.20, .05, .03), (sx * .82, .61, .90), CARB))
    parts.append(box((.03, .40, .16), (sx * .955, -.62, .62), BLACK, (0, 0, -sx * .10), .03))  # 옆 흡기구
    parts.append(box((.26, .30, .012), (sx * .42, 1.50, .752), BLACK, (-.16, sx * .05, 0), .004))  # 보닛 배출구
    # 원형 번호판
    d = cyl(.2, .2, .05, (sx * .885, .10, .56), ACC, 28, (0, sx * (math.pi / 2 + .05), 0)); parts.append(d)
car = join(parts, 'Body')

# ---------- 바퀴 (원점 중심, 축 = X, 바깥 = +X) ----------
w = .27
tyre = lathe([(.235, -w / 2 + .02), (.30, -w / 2), (.33, -w / 2 + .02), (WR, -w / 2 + .055), (WR, w / 2 - .055), (.33, w / 2 - .02), (.30, w / 2), (.235, w / 2 - .02)], RUB, 40, 'X')
rim = lathe([(.24, -w / 2 + .02), (.24, w / 2 - .02), (.228, w / 2 - .015), (.215, w / 2 - .035), (.205, -w / 2 + .03)], METAL, 40, 'X')
disc = lathe([(.0, -.02), (.165, -.02), (.165, .0), (.0, .0)], METAL, 28, 'X')
back = lathe([(.0, -.05), (.21, -.05)], BLACK, 24, 'X')
wp = [tyre, rim, disc, back, cyl(.035, .028, .03, (.09, 0, 0), CAL, 12, (0, math.pi / 2, 0)),
      cyl(.062, .062, .09, (.0, 0, 0), RIM, 16, (0, math.pi / 2, 0))]
for i in range(5):
    for d in (-.13, .13):
        a = 2 * math.pi * i / 5 + d
        s = box((.028, .030, .185), (0, 0, 0), RIM, bevel=.006)
        place(s, (.088, 0, .135))
        wp.append(place(s, rot=(a, 0, 0)))
wheel = join(wp, 'Wheel')

bake(car, .45, .85, colors=False, ground=0, rays=32)
bake(wheel, .15, .8, colors=False, rays=24)
print('tris', *(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (car, wheel)))
export(os.path.join(OUT, 'car.glb'), [car, wheel])
# .blend 원본에는 바퀴 4개를 조립한 상태로 저장
for n, sx, y in (('FL', -1, FY), ('FR', 1, FY), ('RL', -1, RY), ('RR', 1, RY)):
    o = bpy.data.objects.new('Wheel_' + n, wheel.data)
    o.location = (sx * TX, y, WR)
    o.rotation_euler = (0, 0, 0 if sx > 0 else math.pi)
    bpy.context.scene.collection.objects.link(o)
wheel.hide_render = True
wheel.location = (3, 0, WR)
if len(sys.argv) > 1:
    P = sys.argv[1]
    g = box((60, 60, .02), (0, 0, -.01), mat('gnd', '#6a6c70'))
    preview(P + '/car_rear.png', (-3.2, -6.2, 2.3), (0, 0, .6))
    preview(P + '/car_front.png', (3.6, 5.6, 1.7), (0, 0, .5))
    bpy.data.objects.remove(g)
else:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, 'car.blend')), compress=True)
