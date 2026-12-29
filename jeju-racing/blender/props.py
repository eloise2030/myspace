# build_world.py 안에서 실행됨: 소품 원형(prototype) 모델링. 앞/진행방향 = +Y, 바닥 z=0
protos = {}
def proto(name, parts, ao=1.5, st=.75, ground_=0., tint=None):
    o = join(parts, name)
    bake(o, ao, st, ground=ground_, tint=tint, rays=16)
    protos[name] = o
    return o


BAS, BAS2, BAS3 = mat('bas', '#4b4642'), mat('bas2', '#5d5650'), mat('bas3', '#3b3734')
TRUNK, WHITE, RED = mat('trunk', '#6b4a30'), mat('white', '#f3f1ea'), mat('red', '#d8321f')
STEEL, DARK, YEL = mat('steel', '#8e969c'), mat('dark', '#26282b'), mat('yel', '#ffc91a')
ORG, BLU = mat('org', '#f58a1c'), mat('blu', '#1f6fb5')
G1, G2, G3 = mat('g1', '#3f7a34'), mat('g2', '#5a9a3c'), mat('g3', '#2c5f33')

# --- 해송 ---
def bend(o, k):
    for v in o.data.vertices: v.co.x += k * v.co.z ** 2
    return o
ps = [bend(cyl(.24, .10, 7, (0, 0, -.3), TRUNK, 7), .02)]
for x, y, z, r_ in ((1.1, .2, 6.6, 1.7), (-.6, .7, 5.7, 1.4), (.3, -1.1, 5.3, 1.35), (1.9, -.6, 5.7, 1.1), (.7, .2, 7.7, 1.2)):
    ps.append(ico(r_, (x, y, z), G3 if z < 6 else G1, 2, (1.15, 1.15, .52), .45, z, freq=1.4))
proto('Pine', ps, 3, .85)
# --- 활엽수 ---
ps = [cyl(.26, .14, 3.4, (0, 0, -.3), TRUNK, 7)]
for x, y, z, r_ in ((0, 0, 4.6, 1.9), (1.1, .4, 3.8, 1.35), (-1.0, .6, 3.9, 1.4), (.1, -1.1, 3.9, 1.35), (.2, .2, 5.9, 1.2)):
    ps.append(ico(r_, (x, y, z), G2 if z > 4 else G1, 2, (1, 1, .85), .5, x + z, freq=1.3))
proto('Tree', ps, 3, .85)
# --- 감귤나무 ---
ps = [cyl(.12, .08, 1.0, (0, 0, -.2), TRUNK, 6), ico(1.15, (0, 0, 1.65), G1, 2, (1, 1, .85), .35, 5, freq=1.4), ico(.75, (.6, .3, 1.35), G3, 2, (1, 1, .85), .35, 8)]
rr_ = random.Random(4)
for _ in range(26):
    a, b = rr_.uniform(0, 6.28), rr_.uniform(-.5, 1.1)
    ps.append(ico(.13, (1.12 * math.cos(a) * math.cos(b), 1.12 * math.sin(a) * math.cos(b), 1.65 + .95 * math.sin(b)), ORG, 1))
proto('Tangerine', ps, 1.2, .8)
# --- 워싱턴야자 ---
def frond(a, up, ln, m):
    vs, fs = [], []
    for k in range(6):
        t_ = k / 5; r_ = ln * t_; z = up * r_ - .30 * r_ * r_
        w_ = .42 * math.sin(math.pi * min(1, t_ * .85 + .12)) + .02
        for s_, dz in ((-w_, -.12), (0, .04), (w_, -.12)):
            vs.append((r_ * math.cos(a) - s_ * math.sin(a), r_ * math.sin(a) + s_ * math.cos(a), z + dz * (w_ / .4)))
    for k in range(5):
        for l in range(2):
            fs.append((k * 3 + l, k * 3 + l + 1, k * 3 + l + 4, k * 3 + l + 3))
    return place(mesh('fr', vs, fs, [m]), (0.36, 0, 8.9))
ps = [bend(cyl(.24, .15, 9.0, (0, 0, 0), mat('ptr', '#8a7358'), 8), .0045)]
for z in range(1, 9): ps.append(cyl(.245 - z * .009, .225 - z * .009, .08, (.0045 * z * z, 0, z), TRUNK, 8))
for k in range(22):
    ps.append(frond(k * 2.4, (1.1, .55, .05)[k % 3], (2.3, 2.7, 2.5)[k % 3], (G2, G1, G3)[k % 3]))
ps.append(ico(.34, (.36, 0, 8.7), TRUNK, 1))
proto('Palm', ps, 2, .6)
# --- 유채꽃 포기 ---
ps = []
rr_ = random.Random(9)
YL2 = mat('yl2', '#ffe04a')
for _ in range(9):
    a, r_, h_ = rr_.uniform(0, 6.28), rr_.uniform(.05, .55), rr_.uniform(.65, 1.05)
    x, y = r_ * math.cos(a), r_ * math.sin(a)
    ps.append(cyl(.035, .02, h_, (x * .6, y * .6, 0), G2, 3, (-y * .4, x * .4, 0), False))
    ps.append(ico(rr_.uniform(.13, .2), (x, y, h_), YEL if _ % 2 else YL2, 1, (1, 1, .75), .4, _))
proto('Canola', ps, .6, .6)
# --- 풀 ---
vs, fs = [], []
for k in range(14):
    a, r_, h_ = rr_.uniform(0, 6.28), rr_.uniform(0, .3), rr_.uniform(.3, .65)
    x, y = r_ * math.cos(a), r_ * math.sin(a); c, s_ = math.cos(a) * .05, math.sin(a) * .05
    b = len(vs); vs += [(x - s_, y + c, 0), (x + s_, y - c, 0), (x * 1.9, y * 1.9, h_)]; fs.append((b, b + 1, b + 2))
proto('Grass', [mesh('gr', vs, fs, [mat('gg', '#86a83f')])], .4, .5)
# --- 현무암 ---
proto('RockA', [ico(.9, (0, 0, .35), BAS, 3, (1.2, .95, .75), .55, 3, freq=1.2)], 1, .7)
proto('RockB', [ico(1, (0, 0, .5), BAS3, 3, (1, 1.25, 1.05), .8, 12, freq=1.1), ico(.6, (1.0, .5, .2), BAS2, 2, (1.2, 1, .8), .6, 6)], 1.4, .75)
# --- 돌담 (길이 2m) ---
ps = []
rr_ = random.Random(2)
for row in range(4):
    y = -1.0
    while y < .98:
        w_ = min(rr_.uniform(.26, .48), 1.02 - y)
        ps.append(ico(1, (rr_.uniform(-.04, .04), y + w_ / 2, .13 + row * .235), rr_.choice((BAS, BAS2, BAS3)), 1, (.25 - row * .015, w_ / 2 * 1.16, .155), .35, rr_.random() * 50))
        y += w_
proto('Wall', ps, .5, .85)
# --- 돌하르방 ---
def H_(r_, loc, sc, m=BAS): return ico(r_, loc, m, 3, sc, .06, loc[2], True, 3)
ps = [H_(1, (0, 0, .75), (.50, .42, .85)), H_(1, (0, 0, 1.85), (.40, .37, .50)), cyl(.52, .50, .10, (0, 0, 2.16), BAS, 24), H_(1, (0, 0, 2.36), (.36, .34, .30)),
      ico(.12, (-.15, .33, 1.95), BAS2, 2, smooth=True), ico(.12, (.15, .33, 1.95), BAS2, 2, smooth=True), H_(1, (0, .37, 1.76), (.10, .12, .17), BAS2), box((.22, .06, .04), (0, .36, 1.55), BAS3, bevel=.015),
      box((.62, .15, .13), (-.02, .36, 1.08), BAS2, (0, .25, 0), .06), box((.62, .15, .13), (.02, .38, .78), BAS2, (0, -.2, 0), .06),
      H_(1, (-.47, .05, 1.05), (.13, .2, .42)), H_(1, (.47, .05, 1.05), (.13, .2, .42)), cyl(.72, .66, .28, (0, 0, -.2), BAS3, 20)]
proto('Hareubang', ps, .6, .85)
# --- 제주 집 ---
def house(name, wall, roof, w_, d_, two):
    h_ = 2.7
    ps = [box((w_, d_, h_), (0, 0, h_ / 2), wall)]
    def hip(cx, cy, z, a, b, rise, m):
        vs = [(cx - a, cy - b, z), (cx + a, cy - b, z), (cx + a, cy + b, z), (cx - a, cy + b, z), (cx - a + b * .9, cy, z + rise), (cx + a - b * .9, cy, z + rise)]
        vs += [(x, y, z - .18) for x, y, z in vs[:4]]
        return mesh('roof', vs, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2), (9, 6, 0, 3), (9, 8, 7, 6)], [m])
    ps.append(hip(0, 0, h_ + .1, w_ / 2 + .55, d_ / 2 + .55, 1.35, roof))
    if two:
        ps += [box((w_ * .45, d_ * .8, 2.2), (w_ * .18, 0, h_ + 1.4), wall), hip(w_ * .18, 0, h_ + 2.6, w_ * .225 + .4, d_ * .4 + .4, .9, roof)]
        ps.append(box((1.5, .08, .9), (w_ * .18, d_ * .4 + .02, h_ + 1.7), mat('win', '#3b5a70')))
    ps.append(box((1.0, .1, 2.0), (-.3, d_ / 2 + .02, 1.0), mat('door', '#7a4a2a')))
    for x in (-w_ * .34, w_ * .27):
        ps += [box((1.5, .08, 1.1), (x, d_ / 2 + .02, 1.5), mat('win', '#3b5a70')), box((1.7, .14, .1), (x, d_ / 2 + .04, .9), WHITE), box((.06, .12, 1.1), (x, d_ / 2 + .03, 1.5), WHITE)]
    for sx in (-1, 1): ps.append(box((.08, 1.3, 1.0), (sx * (w_ / 2 + .02), 0, 1.5), mat('win', '#3b5a70')))
    # 마당 돌담
    for x0, y0, x1, y1 in ((-w_ / 2 - 2, -d_ / 2 - 1.5, -w_ / 2 - 2, d_ / 2 + 3.5), (w_ / 2 + 2, -d_ / 2 - 1.5, w_ / 2 + 2, d_ / 2 + 3.5), (-w_ / 2 - 2, d_ / 2 + 3.5, -1.6, d_ / 2 + 3.5), (1.4, d_ / 2 + 3.5, w_ / 2 + 2, d_ / 2 + 3.5)):
        n_ = int(math.hypot(x1 - x0, y1 - y0) / .8)
        for k in range(n_ + 1):
            t_ = k / n_
            ps.append(ico(.52, (x0 + (x1 - x0) * t_, y0 + (y1 - y0) * t_, .35), (BAS, BAS2, BAS3)[k % 3], 1, (1, 1, 1.05), .4, k + x0))
    proto(name, ps, 2.2, .7)
house('HouseA', WHITE, mat('rf1', '#e2662b'), 9, 6, False)
house('HouseB', mat('stw', '#7b736b'), mat('rf2', '#2f79a8'), 8, 5.6, False)
house('HouseC', mat('crm', '#f6dfb2'), mat('rf3', '#c8402c'), 9.5, 6.4, True)
# --- 등대 ---
ps = [cyl(6, 5.2, 2.4, (0, 0, -1.6), BAS2, 20, smooth=False)]
for k in range(5):
    r0, r1 = 2.1 - k * .2, 2.1 - (k + 1) * .2
    ps.append(cyl(r0, r1, 3.2, (0, 0, .7 + k * 3.2), RED if k % 2 else WHITE, 24))
ps += [cyl(1.75, 1.75, .25, (0, 0, 16.7), WHITE, 24), cyl(.8, .8, 1.7, (0, 0, 16.95), mat('lampg', '#fff2b0'), 12), cyl(1.15, .1, 1.1, (0, 0, 18.6), RED, 24)]
for k in range(12): ps.append(cyl(.04, .04, .9, (1.6 * math.cos(k * .5236), 1.6 * math.sin(k * .5236), 16.9), STEEL, 4))
ps += [lathe([(1.55, 17.75), (1.65, 17.75), (1.65, 17.85), (1.55, 17.85)], STEEL, 24, closed=True), box((1.1, .15, 2), (0, 2.02, 1.7), BLU)]
proto('Lighthouse', ps, 2, .6)
# --- 풍력발전기 (로터 분리) ---
proto('Turbine', [cyl(2.0, 1.1, 61, (0, 0, 0), WHITE, 18), cyl(3.6, 3.6, 3.5, (0, 0, -1), YEL, 18), box((3, 7.5, 3), (0, .8, 62), WHITE, bevel=.5)], 4, .4, None)
ps = [ico(1.5, (0, .4, 0), WHITE, 2, (1, 1.3, 1), smooth=True)]
for k in range(3):
    vs, fs = [], []
    for m_ in range(8):
        t_ = m_ / 7; r_ = 1 + 29 * t_; c_ = (1.0 + 1.9 * math.sin(min(1, t_ * 4) * math.pi / 2)) * (1 - .82 * t_); th = .5 * (1 - .8 * t_); tw = .5 * (1 - t_)
        for a, b in ((-.3 * c_, 0), (0, th), (.7 * c_, 0), (0, -th)):
            vs.append((a * math.cos(tw) - b * math.sin(tw), a * math.sin(tw) + b * math.cos(tw), r_))
    for m_ in range(7):
        for l in range(4): fs.append((m_ * 4 + l, m_ * 4 + (l + 1) % 4, m_ * 4 + 4 + (l + 1) % 4, m_ * 4 + 4 + l))
    o = mesh('blade', vs, fs, [WHITE]); 
    if sum(p.normal.dot(p.center - Vector((0, 0, p.center.z))) for p in o.data.polygons) < 0: o.data.flip_normals()
    ps.append(place(o, rot=(0, k * 2 * math.pi / 3, 0)))
proto('Rotor', ps, 3, .2, None)
# --- 관중석 + 관중 ---
ps = []
CR = [mat('c%d' % i, c) for i, c in enumerate(('#e8401c', '#ffc91a', '#1f6fb5', '#f3f1ea', '#2aa198', '#f58a1c', '#d94f8a', '#3a3f58'))]
SK = [mat('sk0', '#e8b48c'), mat('sk1', '#c98f68')]
rr_ = random.Random(6)
for r_ in range(7):
    ps.append(box((29, 1.0, .5 + r_ * .55), (0, -r_ * 1.0, (.5 + r_ * .55) / 2 + .6), mat('conc', '#c9c6bd')))
    for k in range(34):
        if rr_.random() < .82:
            x, y, z = -13.9 + k * .84 + rr_.uniform(-.1, .1), -r_ + .05, 1.1 + r_ * .55
            up = rr_.random() < .3
            ps.append(box((.42, .28, .62), (x, y, z + .55), rr_.choice(CR))); ps.append(ico(.16, (x, y, z + 1.02), rr_.choice(SK), 1))
            if up:
                for sx in (-1, 1): ps.append(box((.09, .09, .5), (x + sx * .24, y, z + 1.0), ps[-2].data.materials[0] if False else SK[0], (0, sx * .25, 0)))
ps += [box((29, 7.4, 7), (0, -3.1, -2.9), mat('conc', '#c9c6bd')), box((29, .15, 1.0), (0, .75, 1.1), BLU), box((30, 9.5, .22), (0, -3.6, 8.4), WHITE, (-.10, 0, 0)), box((30, .2, .7), (0, 1.15, 8.75), RED)]
for x in (-14, -5, 5, 14): ps.append(cyl(.14, .14, 7.8, (x, -7.2, 0), STEEL, 8))
for x in (-14, 14): ps.append(cyl(.12, .12, 8.4, (x, 1.0, 0), STEEL, 8))
proto('Stand', ps, 1.6, .75)
# --- 출발 게이트 ---
ps = []
for sx in (-1, 1):
    for a, b in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)): ps.append(cyl(.10, .10, 8.8, (sx * 13.6 + a, b, 0), STEEL, 8))
    for z in range(8):
        for y in (-.5, .5): ps.append(box((1.35, .07, .07), (sx * 13.6, y, z + .8), STEEL, (0, (.72 if z % 2 else -.72), 0)))
    ps.append(box((1.6, 1.6, .7), (sx * 13.6, 0, .25), DARK, bevel=.08))
ps.append(box((28.4, 1.0, 1.9), (0, 0, 7.5), mat('navy', '#123a5a')))
for r_ in range(2):
    for k in range(48): ps.append(box((.59, .06, .3), (-14 + .3 + k * .59, -.53, 6.72 + r_ * .3), WHITE if (k + r_) % 2 else DARK))
proto('Gantry', ps, 1.2, .55)
# --- 깃발대 / 타이어벽 / 표지판 / 광고판 ---
proto('Flag', [cyl(.05, .035, 6, (0, 0, 0), WHITE, 8), ico(.08, (0, 0, 6), YEL, 1)], .5, .3)
ps = []
for k in range(4):
    for z in range(3): ps.append(place(lathe([(.17, .0), (.3, .02), (.33, .1), (.33, .2), (.3, .28), (.17, .3)], (WHITE if (k % 4 == 0) else RED if k % 4 == 2 else DARK), 12), (0, -1.0 + k * .68, z * .3)))
proto('Tyres', ps, .5, .8)
def chev(name, s_):
    ps = [box((1.5, .06, 1.1), (0, 0, 1.55), YEL), cyl(.05, .05, 1.5, (-.55, .06, 0), STEEL, 6), cyl(.05, .05, 1.5, (.55, .06, 0), STEEL, 6)]
    for k in (-.35, .3):
        for q in (-1, 1): ps.append(box((.55, .03, .2), (k * 1., -.04, 1.55 + q * .19), DARK, (0, q * s_ * .8, 0)))
    proto(name, ps, .5, .3)
chev('ChevL', 1); chev('ChevR', -1)
for nme, c in (('BoardA', '#f58a1c'), ('BoardB', '#1f6fb5'), ('BoardC', '#0f7f72')):
    ps = [box((9, .25, 3), (0, 0, 3.4), mat(nme, c)), box((9.3, .2, 3.3), (0, .08, 3.4), WHITE)]
    for x in (-3.5, 3.5): ps.append(cyl(.12, .12, 3, (x, .1, -.6), STEEL, 8))
    proto(nme, ps, 1, .3)
# --- 열기구 ---
STR = [mat('b%d' % i, c) for i, c in enumerate(('#e8401c', '#ffd23c', '#f3f1ea', '#1f8fc0'))]
prof = [(.9, 0), (2.2, 2.0), (4.2, 5), (5.6, 8), (6.1, 10.5), (5.6, 13), (4.0, 15.2), (2, 16.4), (.01, 16.8)]
b = lathe(prof, STR[0], 24, smooth=True)
for m_ in STR[1:]: b.data.materials.append(m_)
for p in b.data.polygons: p.material_index = int((math.atan2(p.center.y, p.center.x) % (2 * math.pi)) / (math.pi / 12)) // 2 % 4
ps = [place(b, (0, 0, 4)), box((1.4, 1.4, 1.1), (0, 0, .55), mat('bask', '#8a5a2c'), bevel=.08)]
for sx in (-1, 1):
    for sy in (-1, 1): ps.append(cyl(.03, .03, 3.2, (sx * .62, sy * .62, 1), DARK, 4))
proto('Balloon', ps, 4, .3, None)
# --- 어선 ---
vs = []
for y, w_, z0 in ((-3, 1.1, 0), (-1, 1.4, -.2), (1.4, 1.2, -.1), (3.6, .06, .5)):
    vs += [(-w_, y, 1.1 + max(0, y) * .14), (w_, y, 1.1 + max(0, y) * .14), (w_ * .6, y, z0 - .4), (-w_ * .6, y, z0 - .4)]
fs = [f for k in range(3) for f in ((k * 4, k * 4 + 1, k * 4 + 5, k * 4 + 4), (k * 4 + 1, k * 4 + 2, k * 4 + 6, k * 4 + 5), (k * 4 + 2, k * 4 + 3, k * 4 + 7, k * 4 + 6), (k * 4 + 3, k * 4, k * 4 + 4, k * 4 + 7))] + [(3, 2, 1, 0)]
h = mesh('hull', vs, fs, [BLU]); bm = bmesh.new(); bm.from_mesh(h.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(h.data); bm.free()
proto('Boat', [h, box((1.6, 1.8, 1.5), (0, -1.2, 1.8), WHITE, bevel=.08), box((1.62, .9, .5), (0, -.72, 2.1), DARK), cyl(.05, .04, 4, (0, .2, 1), WHITE, 6), box((1.9, 2.1, .12), (0, -1.2, 2.6), RED)], 1.5, .5, None)
print('proto tris', {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in protos.items()})
