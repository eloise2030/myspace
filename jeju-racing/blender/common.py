"""모델링 공용 도구: 메시 생성, 재질, 버텍스 AO 베이크, GLB 내보내기."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def lin(h):
    """#rrggbb -> linear RGB"""
    h = h.lstrip('#')
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def mat(name, color, metal=0., rough=.6, emit=0.):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    c = (*lin(color), 1)
    m.diffuse_color = c
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = c
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = emit
    return m


def link(name, me, mats=()):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    return o


def mesh(name, verts, faces, mats=(), fmats=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    o = link(name, me, mats)
    if fmats:
        me.polygons.foreach_set('material_index', fmats)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    me.update()
    return o


def _bm(name, build, m, smooth):
    bm = bmesh.new()
    build(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    return link(name, me, [m])


def place(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    from mathutils import Euler
    M = Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    o.data.transform(M)
    if M.determinant() < 0:
        o.data.flip_normals()
    return o


def box(size, loc, m, rot=(0, 0, 0), bevel=0, name='box'):
    o = _bm(name, lambda b: bmesh.ops.create_cube(b, size=1), m, False)
    place(o, scale=size)
    if bevel:
        mod(o, 'BEVEL', width=bevel, segments=2)
    return place(o, loc, rot)


def cyl(r1, r2, h, loc, m, seg=16, rot=(0, 0, 0), smooth=True, name='cyl'):
    """바닥이 loc에 놓이는 원기둥/원뿔 (rot 적용 전 +Z 방향)"""
    o = _bm(name, lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h), m, smooth)
    for p in o.data.polygons:
        if abs(p.normal.z) > .99:
            p.use_smooth = False
    place(o, (0, 0, h / 2))
    return place(o, loc, rot)


def ico(r, loc, m, sub=2, scale=(1, 1, 1), jitter=0, seed=0, smooth=False, freq=1.):
    o = _bm('ico', lambda b: bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1), m, smooth)
    if jitter:
        off = Vector((seed * 7.3, seed * 3.1, seed * 1.7))
        for v in o.data.vertices:
            v.co *= 1 + jitter * noise.noise(v.co * freq * 1.7 + off)
    return place(o, loc, scale=tuple(r * s for s in scale))


def lathe(prof, m, seg=32, axis='Z', smooth=True, name='lathe', closed=False):
    """prof: (r, h) 목록을 회전"""
    vs, fs = [], []
    n = len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, h in prof:
            p = (r * math.cos(a), r * math.sin(a), h)
            vs.append(p if axis == 'Z' else (p[2], p[0], p[1]))
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n if closed else n - 1):
            l = (k + 1) % n
            fs.append((i * n + k, j * n + k, j * n + l, i * n + l))
    o = mesh(name, vs, fs, [m], smooth=smooth)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def mod(o, kind, **kw):
    """모디파이어를 추가하고 바로 적용"""
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(m, k, v)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    old = o.data
    o.modifiers.clear()
    o.data = me
    bpy.data.meshes.remove(old)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


_dirs = []
random.seed(3)
while len(_dirs) < 40:
    v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1)))
    if v.length > .1:
        _dirs.append(v.normalized())


def occlusion(tree, p, n, dist, rays=24):
    hit = tot = 0.
    q = p + n * dist * .004
    for d in _dirs[:rays]:
        c = d.dot(n)
        if c < 0:
            d, c = -d, -c
        r = tree.ray_cast(q, d, dist)
        tot += c
        if r[0] is not None:
            hit += c * (1 - .6 * r[3] / dist)
    return hit / tot


def bake(o, dist=1., strength=.8, colors=True, ground=None, tint=None, rays=24, extra=()):
    """면 재질색 x AO 를 코너 컬러로 굽는다. colors=False 면 AO만."""
    me = o.data
    me.update()
    vs = [v.co.copy() for v in me.vertices]
    fs = [tuple(p.vertices) for p in me.polygons]
    for e in extra:
        b = len(vs)
        vs += [v.co.copy() for v in e.data.vertices]
        fs += [tuple(i + b for i in p.vertices) for p in e.data.polygons]
    if ground is not None:
        b = len(vs)
        s = 50
        vs += [Vector((-s, -s, ground)), Vector((s, -s, ground)), Vector((s, s, ground)), Vector((-s, s, ground))]
        fs.append((b, b + 1, b + 2, b + 3))
    tree = BVHTree.FromPolygons(vs, fs)
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    att = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    cache = {}
    data = []
    for p in me.polygons:
        c = me.materials[p.material_index].diffuse_color if colors else (1, 1, 1, 1)
        for vi in p.vertices:
            n = me.vertices[vi].normal if p.use_smooth else p.normal
            k = (vi, 0 if p.use_smooth else p.index)
            if k not in cache:
                cache[k] = 1 - strength * occlusion(tree, me.vertices[vi].co, n, dist, rays)
            s = cache[k]
            t = tint(me.vertices[vi].co, p) if tint else 1
            data += [min(1, c[0] * s * t), min(1, c[1] * s * t), min(1, c[2] * s * t), 1]
    att.data.foreach_set('color', data)
    me.color_attributes.active_color = att
    if colors:                       # 단일 재질로 통합 -> 드로콜 1회
        me.materials.clear()
        m = mat('Prop', '#ffffff', 0, .85)
        me.materials.append(m)
        me.polygons.foreach_set('material_index', [0] * len(me.polygons))
    return o


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_vertex_color='ACTIVE', export_animations=False, export_apply=False)


def preview(path, cam, target, res=(1200, 700), samples=24, lens=45, sun=(math.radians(50), 0, math.radians(35))):
    """확인용 Cycles 렌더"""
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (.55, .75, 1, 1)
    l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    l.data.energy = 4
    l.rotation_euler = sun
    sc.collection.objects.link(l)
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    c.data.lens = lens
    c.data.clip_end = 5000
    c.location = cam
    c.rotation_euler = (Vector(target) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(c)
    sc.camera = c
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for x in (l, c):
        bpy.data.objects.remove(x)
