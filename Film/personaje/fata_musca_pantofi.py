# Fata-Musca: pantofi Mary Jane (tipul pantofilor lui Dorothy): inchisi in fata, decupati pe rist,
# barenta peste rist cu nasture, talpa joasa. Construiti din forma piciorului, legati de rig.
# Rulare: blender -b FataMusca001.blend -P fata_musca_pantofi.py -- [varianta]
import bpy, bmesh, math, os, sys, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

VARIANTE = {   # fata, talpa, sclipici (0..1)
    'rosu_sclipici': ((0.55, 0.04, 0.06), (0.85, 0.78, 0.66), 0.8),
    'rosu_lac':      ((0.50, 0.05, 0.07), (0.85, 0.78, 0.66), 0.0),
    'turcoaz':       ((0.15, 0.48, 0.52), (0.90, 0.86, 0.78), 0.0),
    'argintiu':      ((0.75, 0.76, 0.80), (0.85, 0.78, 0.66), 0.6),
}
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
var = os.environ.get('PANTOF') or (argv[0] if argv and argv[0] in VARIANTE else 'rosu_sclipici')
CUL, TALPA, SCLIPICI = VARIANTE[var]
VOX = 0.0012

arm = bpy.data.objects['Stylized Cartoon Girl Character']
arm.data.pose_position = 'REST'          # construim pe poza de repaus, nu pe cadrul animat
bpy.context.view_layer.update()
body = bpy.data.objects['Face.001']; me = body.data
M = np.array(body.matrix_world)
W = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
NR = np.array([(body.matrix_world.to_3x3() @ v.normal).normalized() for v in me.vertices])
gi = {vg.name: vg.index for vg in body.vertex_groups}; inv = {i: n for n, i in gi.items()}
WG = np.zeros((len(W), len(gi)), np.float32)
for v in me.vertices:
    for g in v.groups: WG[v.index, g.group] = g.weight
polys = [list(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons([Vector(c) for c in W], polys)

def shell(mask, off, name):
    bm = bmesh.new(); vm = {}
    for i in np.nonzero(mask)[0]:
        vm[i] = bm.verts.new(W[i] + NR[i] * off)
    for p in polys:
        if all(i in vm for i in p):
            try: bm.faces.new([vm[i] for i in p])
            except ValueError: pass
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); return m

# piciorul netezit (subsurf), pentru o fata de pantof fara fatete
_dg = bpy.context.evaluated_depsgraph_get()
_be = body.evaluated_get(_dg); _bm_ = _be.to_mesh()
WS = np.array([body.matrix_world @ v.co for v in _bm_.vertices])
NS = np.array([(body.matrix_world.to_3x3() @ v.normal).normalized() for v in _bm_.vertices])
PS = [list(p.vertices) for p in _bm_.polygons]
_be.to_mesh_clear()

def mesh_obj(m, solid=0.0):
    o = bpy.data.objects.new(m.name, m); bpy.context.scene.collection.objects.link(o)
    if solid:
        sd = o.modifiers.new('g', 'SOLIDIFY'); sd.thickness = solid; sd.offset = 1
    return o

def bake(o):
    dg = bpy.context.evaluated_depsgraph_get()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    om = o.data; bpy.data.objects.remove(o)
    if om.users == 0: bpy.data.meshes.remove(om)
    return m

def boolean(m, cutter_mesh, op):
    o = mesh_obj(m); c = mesh_obj(cutter_mesh)
    bo = o.modifiers.new('b', 'BOOLEAN'); bo.operation = op; bo.object = c; bo.solver = 'EXACT'
    r = bake(o); cm = c.data; bpy.data.objects.remove(c); bpy.data.meshes.remove(cm)
    return r

def heightfield_cutter(x0, x1, y0, y1, H, ztop=0.3, n=90):
    # solid: de la suprafata z=H(x,y) in sus pana la ztop
    bm = bmesh.new()
    xs = np.linspace(x0, x1, n); ys = np.linspace(y0, y1, n)
    bot = [[bm.verts.new((x, y, H(x, y))) for x in xs] for y in ys]
    top = [[bm.verts.new((x, y, ztop)) for x in xs] for y in ys]
    for i in range(n - 1):
        for j in range(n - 1):
            bm.faces.new([bot[i][j], bot[i + 1][j], bot[i + 1][j + 1], bot[i][j + 1]])
            bm.faces.new([top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j]])
    for k in range(n - 1):
        for a, b in (((0, k), (0, k + 1)), ((n - 1, k + 1), (n - 1, k)), ((k + 1, 0), (k, 0)), ((k, n - 1), (k + 1, n - 1))):
            bm.faces.new([bot[a[0]][a[1]], bot[b[0]][b[1]], top[b[0]][b[1]], top[a[0]][a[1]]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new('hc'); bm.to_mesh(m); bm.free(); return m

def box(center, size, rot=Matrix.Identity(3)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(Vector(center)) @ rot.to_4x4() @ Matrix.Diagonal((*size, 1)))
    m = bpy.data.meshes.new('bx'); bm.to_mesh(m); bm.free(); return m

def build(side):
    sg = 1 if side == 'L' else -1
    wf = WG[:, [gi['DEF-foot.' + side], gi['DEF-toe.' + side]]].sum(1)
    F = W[(wf > 0.3) & (W[:, 2] < 0.09) & (W[:, 0] * sg > 0)]
    xc = (F[:, 0].min() + F[:, 0].max()) / 2; hw = (F[:, 0].max() - F[:, 0].min()) / 2
    y0, y1 = F[:, 1].min(), F[:, 1].max()
    # 1. fata intreaga (tot piciorul pana la 6 cm), din piciorul netezit
    sel = (WS[:, 2] < 0.09) & (WS[:, 0] * sg > 0.02)
    bm = bmesh.new(); vm = {}
    for i in np.nonzero(sel)[0]: vm[i] = bm.verts.new(WS[i] + NS[i] * 0.0022)
    for p in PS:
        if all(i in vm for i in p):
            try: bm.faces.new([vm[i] for i in p])
            except ValueError: pass
    m_shell = bpy.data.meshes.new('ps'); bm.to_mesh(m_shell); bm.free()
    m_shell = bake(mesh_obj(m_shell, 0.0025))
    # 2. bareta = felie inclinata din fata intreaga, peste rist
    y_b = y0 + 0.080
    rot = Matrix.Rotation(math.radians(-14), 3, 'X')
    m_bar = boolean(m_shell.copy(), box((xc, y_b, 0.05), (0.12, 0.012, 0.05), rot), 'INTERSECT')
    # 3. decupajul: U spre varf, laturi 2.8 cm, calcai 4.5 cm
    def H(x, y):
        u = max(-1.0, min(1.0, (x - xc) / hw))
        yg = y0 + 0.052 + 0.020 * u * u
        t = max(0.0, min(1.0, (y - yg) / (y1 - yg)))
        base = 0.027 + 0.018 * t ** 1.5
        k = max(0.0, min(1.0, (yg - y) / 0.008)); k = k * k * (3 - 2 * k)   # perete lin, nu treapta
        return base + 0.25 * k
    m_up = boolean(m_shell, heightfield_cutter(xc - 0.07, xc + 0.07, y0 - 0.03, y1 + 0.03, H, n=200), 'DIFFERENCE')
    # 4. talpa: conturul urmei, netezit, marit 3 mm
    S = WS[(WS[:, 0] * sg > 0.02) & (WS[:, 2] < 0.010)]
    ys = np.linspace(y0 + 0.004, y1 - 0.004, 40)
    Lx, Rx = [], []
    for yy in ys:
        s_ = S[np.abs(S[:, 1] - yy) < 0.006]
        Lx.append(s_[:, 0].min() - 0.003 if len(s_) else np.nan); Rx.append(s_[:, 0].max() + 0.003 if len(s_) else np.nan)
    Lx = np.array(Lx); Rx = np.array(Rx); ok = ~np.isnan(Lx)
    ys, Lx, Rx = ys[ok], np.convolve(np.r_[Lx[ok][:2], Lx[ok], Lx[ok][-2:]], np.ones(5) / 5, 'valid'), np.convolve(np.r_[Rx[ok][:2], Rx[ok], Rx[ok][-2:]], np.ones(5) / 5, 'valid')
    outline = []
    cx0, r0 = (Lx[0] + Rx[0]) / 2, (Rx[0] - Lx[0]) / 2
    for a in np.linspace(np.pi, 2 * np.pi, 9)[1:-1]:
        outline.append((cx0 + r0 * math.cos(a), ys[0] + r0 * 0.8 * math.sin(a)))
    outline += list(zip(Rx, ys))
    cx1, r1 = (Lx[-1] + Rx[-1]) / 2, (Rx[-1] - Lx[-1]) / 2
    for a in np.linspace(0, np.pi, 9)[1:-1]:
        outline.append((cx1 + r1 * math.cos(a), ys[-1] + r1 * 0.8 * math.sin(a)))
    outline += list(zip(Lx[::-1], ys[::-1]))
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, -0.008)) for x, y in outline]
    top = [bm.verts.new((x, y, 0.005)) for x, y in outline]
    n = len(outline)
    for j in range(n):
        k = (j + 1) % n; bm.faces.new([bot[j], bot[k], top[k], top[j]])
    bm.faces.new(bot[::-1]); bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_talpa = bpy.data.meshes.new('pt'); bm.to_mesh(m_talpa); bm.free()
    # 5. nasture pe capatul exterior al baretei
    bv = np.array([v.co for v in m_bar.vertices])
    pos = bv[np.argmax(bv[:, 0] * sg - bv[:, 2] * 0.3)] + Vector((sg * 0.003, 0, 0.004))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0042,
                                               matrix=Matrix.Translation(Vector(pos)))
    m_nas = bpy.data.meshes.new('pn'); bm.to_mesh(m_nas); bm.free()
    # 6. un singur volum, netezit
    bm = bmesh.new()
    for m in (m_up, m_bar, m_talpa, m_nas): bm.from_mesh(m)
    mj = bpy.data.meshes.new('pj'); bm.to_mesh(mj); bm.free()
    for m in (m_up, m_bar, m_talpa, m_nas): bpy.data.meshes.remove(m)
    oj = mesh_obj(mj)
    r = oj.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = VOX
    sm = oj.modifiers.new('s', 'SMOOTH'); sm.factor = 0.5; sm.iterations = 5
    return bake(oj), Vector(pos)

# --- materiale
def mat_fata():
    m = bpy.data.materials.get('Fata_pantof') or bpy.data.materials.new('Fata_pantof')
    m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (*CUL, 1)
    bs.inputs['Roughness'].default_value = 0.18
    bs.inputs['Coat Weight'].default_value = 0.6
    if SCLIPICI > 0:
        vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1400
        wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
        L.new(vo.outputs['Position'], wn.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.6
        L.new(wn.outputs['Value'], mr.inputs['Value'])
        k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = SCLIPICI
        L.new(mr.outputs['Result'], k.inputs[0]); L.new(k.outputs[0], bs.inputs['Metallic'])
        bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
        L.new(wn.outputs['Value'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bs.inputs['Normal'])
        bs.inputs['Roughness'].default_value = 0.3
    L.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m
def mat_simplu(name, col, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough
    return m
mf, mt, mn = mat_fata(), mat_simplu('Fata_pantof_talpa', TALPA, 0.7), mat_simplu('Fata_pantof_nasture', (0.95, 0.93, 0.88), 0.25)

for side in ('L', 'R'):
    name = 'Fata_pantof.' + side
    old = bpy.data.objects.get(name)
    if old:
        om = old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(om)
    mesh, nas = build(side)
    mesh.name = name
    for mm in (mf, mt, mn): mesh.materials.append(mm)
    for p in mesh.polygons:
        p.use_smooth = True
        c = p.center
        p.material_index = 2 if (c - Vector(nas)).length < 0.0062 else (1 if c.z < 0.0045 else 0)
    ob = bpy.data.objects.new(name, mesh)
    body.users_collection[0].objects.link(ob)
    # ponderi din picior
    P = np.array([v.co for v in mesh.vertices])
    WD = np.zeros((len(P), len(gi)), np.float32)
    for k, p in enumerate(P):
        loc, n, fi, d = bvh.find_nearest(Vector(p))
        vs = polys[fi]; dd = 1 / (np.linalg.norm(W[vs] - p, axis=1) + 1e-4)
        WD[k] = (WG[vs] * dd[:, None]).sum(0) / dd.sum()
    WD /= np.maximum(WD.sum(1, keepdims=True), 1e-6)
    for g in np.nonzero(WD.max(0) > 0.001)[0]:
        vg = ob.vertex_groups.new(name=inv[g])
        for k in np.nonzero(WD[:, g] > 0.001)[0]: vg.add([int(k)], float(WD[k, g]), 'REPLACE')
    ob.parent = arm
    am = ob.modifiers.new('Armature', 'ARMATURE'); am.object = arm
    print(name, len(mesh.vertices), 'vertecsi')

arm.data.pose_position = 'POSE'
bpy.ops.wm.save_mainfile()
print('OK pantofi', var)
