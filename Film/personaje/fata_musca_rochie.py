# Fata-Musca: rochita larga, fara forma, pana la genunchi, maneci pana la cot, model simplu la tiv.
# Rulare: blender -b FataMusca001.blend -P fata_musca_rochie.py   (salveaza; puloverul doar ascuns)
import bpy, bmesh, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

CULOARE = (0.52, 0.66, 0.80)      # albastru-pal, ca ochii; usor de schimbat
CULOARE_MODEL = (0.96, 0.92, 0.82)
LARG = 0.010                      # cat sta rochia departe de corp, sus
EVAZAT = 0.24                     # cat se largeste poala spre tiv (m pe m de inaltime)
VOXEL = 0.0045

arm = bpy.data.objects['Stylized Cartoon Girl Character']
arm.data.pose_position = 'REST'          # construim pe poza de repaus, nu pe cadrul animat
bpy.context.view_layer.update()
body = bpy.data.objects['Face.001']
dg = bpy.context.evaluated_depsgraph_get()
AM = arm.matrix_world
def bone_w(n, tail=False):
    b = arm.pose.bones[n]; return AM @ (b.tail if tail else b.head)

z_umar = bone_w('DEF-upper_arm.L').z
z_subrat = z_umar - 0.065
z_genunchi = bone_w('DEF-shin.L').z
z_tiv = z_genunchi - 0.01
cot_L, cot_R = bone_w('DEF-forearm.L'), bone_w('DEF-forearm.R')
print('umar', z_umar, 'genunchi', z_genunchi)

# --- corpul in pozitia de repaus (fara subsurf), lume
me = body.data
M = body.matrix_world
W = np.array([M @ v.co for v in me.vertices])
NRM = np.array([(M.to_3x3() @ v.normal).normalized() for v in me.vertices])
gi = {vg.name: vg.index for vg in body.vertex_groups}
inv = {i: n for n, i in gi.items()}
WG = np.zeros((len(W), len(gi)), np.float32)
for v in me.vertices:
    for ge in v.groups: WG[v.index, ge.group] = ge.weight
def gsum(names):
    idx = [gi[n] for n in names if n in gi]
    return WG[:, idx].sum(1) if idx else np.zeros(len(W))
polys = [list(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons([Vector(c) for c in W], polys)

# --- 1. camasa: umeri + piept + brate pana la cot, umflata pe normale
trunchi_sus = [n for n in gi if n.startswith(('DEF-spine.002', 'DEF-spine.003', 'DEF-breast', 'DEF-shoulder', 'DEF-upper_arm'))]
gat = [n for n in gi if n.startswith(('DEF-spine.004', 'DEF-spine.005', 'DEF-spine.006'))]
antebrat = [n for n in gi if n.startswith(('DEF-forearm', 'DEF-hand'))]
sel = (gsum(trunchi_sus + antebrat) > 0.3) & (gsum(gat) < 0.25) & (gsum([n for n in antebrat if 'hand' in n]) < 0.3) & (W[:, 2] > z_subrat - 0.06)
# decolteu rotund, putin mai jos in fata
gat_baza = bone_w('DEF-spine.004')
dx = W[:, 0]; dy = W[:, 1] - gat_baza.y
dec = (np.sqrt(dx ** 2 + (dy * 0.9) ** 2) < 0.045) & (W[:, 2] > gat_baza.z - 0.035 + np.clip(-dy, 0, 1) * -0.25)
sel &= ~dec
# maneca: evazata spre cot
off = np.full(len(W), LARG)
for side, cot in (('L', cot_L), ('R', cot_R)):
    a = np.array(bone_w('DEF-upper_arm.' + side)); b = np.array(cot)
    ax = b - a; Lb = np.linalg.norm(ax); ax /= Lb
    t = np.clip(((W - a) @ ax) / Lb, 0, 1)
    wa = gsum([n for n in gi if n.startswith(('DEF-upper_arm.' + side, 'DEF-forearm.' + side))])
    off += wa * (0.004 + 0.028 * t ** 1.5)
    sel &= ~((wa > 0.3) & (((W - a) @ ax) > Lb * 1.2))     # taiat la cot
S = W + NRM * off[:, None]

bm = bmesh.new()
vmap = {}
for i in np.nonzero(sel)[0]:
    vmap[i] = bm.verts.new(S[i])
for p in polys:
    if all(i in vmap for i in p):
        try: bm.faces.new([vmap[i] for i in p])
        except ValueError: pass
for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
m1 = bpy.data.meshes.new('rochie_camasa'); bm.to_mesh(m1); bm.free()
print('camasa fete', len(m1.polygons))

# --- 2. poala: trunchi de con de la subrat la tiv, raze din axa corpului
NA = 72
zs = np.arange(z_subrat + 0.02, z_tiv - 0.0001, -0.01)
th = np.linspace(0, 2 * np.pi, NA, endpoint=False)
R = np.zeros((len(zs), NA))
z_sold = bone_w('DEF-thigh.L').z
YC = []
for z in zs:
    zz = max(z, z_sold + 0.01)
    c = W[(np.abs(W[:, 2] - zz) < 0.012) & (np.abs(W[:, 0]) < 0.04), 1]
    YC.append((c.min() + c.max()) / 2)
YC = np.convolve(np.r_[[YC[0]] * 4, YC, [YC[-1]] * 4], np.ones(9) / 9, 'valid')
YC[:] = YC[0]                                      # axa fixa: altfel fata poalei se muta inainte la talie
for i, z in enumerate(zs):
    if z < z_sold - 0.05:
        continue
    yc = YC[i]
    for j, a in enumerate(th):
        d = Vector((math.sin(a), -math.cos(a), 0))
        o = Vector((0, yc, z))
        hit = bvh.ray_cast(o, d, 0.4)
        R[i, j] = (hit[3] if hit[0] is not None else 0.1) + LARG + 0.004
    R[i] = np.maximum(R[i], np.convolve(np.r_[R[i][-2:], R[i], R[i][:2]], np.ones(5) / 5, 'valid'))
# fara forma: pe fiecare directie o linie DREAPTA de la subrat la tiv, tangenta la corp
# (nu urmareste burta -> nu face burtica), cu evazare minima EVAZAT * 0.6
dz = zs[0] - zs                                   # cat de jos, fata de subrat
SUS = dz < 0.03                                   # primii 3 cm: urmeaza corpul, fara panta (altfel dz mic -> panta uriasa)
Rt = R[0].copy()
_win = np.stack([np.roll(Rt, k) for k in range(-5, 6)])
Rt = np.minimum(Rt, np.median(_win, 0) + 0.004)    # o raza care a nimerit bratul la subrat nu mai umfla poala
R[SUS] = np.minimum(R[SUS], Rt[None, :] + 0.01)
Rt = np.maximum(Rt, (np.roll(Rt, 1) + np.roll(Rt, -1)) / 2)
# evazare minima pe directii (th=0 e in fata): fata aproape verticala, laturile in A, spatele putin
panta = EVAZAT * (0.12 + 0.55 * np.sin(th) ** 2 + 0.15 * np.clip(-np.cos(th), 0, 1))
for i in range(1, len(zs)):
    if SUS[i]: continue
    panta = np.maximum(panta, (R[i] - Rt) / dz[i])
for _ in range(4):                                 # pante line intre directii vecine
    panta = np.maximum(panta, (np.roll(panta, 1) + np.roll(panta, -1)) / 2)
R = np.maximum(Rt[None, :] + panta[None, :] * dz[:, None], np.where(SUS[:, None], R, 0))
bm = bmesh.new()
rings = []
for i, z in enumerate(zs):
    rings.append([bm.verts.new((R[i, j] * math.sin(a), YC[i] - R[i, j] * math.cos(a), z)) for j, a in enumerate(th)])
for i in range(len(zs) - 1):
    for j in range(NA):
        k = (j + 1) % NA
        bm.faces.new([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]])
m2 = bpy.data.meshes.new('rochie_poala'); bm.to_mesh(m2); bm.free()

# --- 3. volum unic: grosime + remesh voxel + netezire
def obj(m):
    o = bpy.data.objects.new(m.name, m); bpy.context.scene.collection.objects.link(o)
    s = o.modifiers.new('g', 'SOLIDIFY'); s.thickness = 0.005; s.offset = 1; s.use_even_offset = True
    return o
o1, o2 = obj(m1), obj(m2)
dg = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new()
for o in (o1, o2):
    tmp = o.evaluated_get(dg).to_mesh(); bm.from_mesh(tmp); o.evaluated_get(dg).to_mesh_clear()
mj = bpy.data.meshes.new('rochie_tmp'); bm.to_mesh(mj); bm.free()
for o in (o1, o2): bpy.data.objects.remove(o)
oj = bpy.data.objects.new('rochie_tmp', mj); bpy.context.scene.collection.objects.link(oj)
r = oj.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = VOXEL; r.adaptivity = 0
sm = oj.modifiers.new('s', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 6
dg = bpy.context.evaluated_depsgraph_get()
mesh_full = bpy.data.meshes.new_from_object(oj.evaluated_get(dg))

# --- 3b. taieturi curate: decolteu si maneci la cot (boolean exact)
def cutter(name, verts_rings):
    bm = bmesh.new()
    rings = [[bm.verts.new(v) for v in r] for r in verts_rings]
    n = len(rings[0])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new([a[j], a[k], b[k], b[j]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    return o
TH = np.linspace(0, 2 * np.pi, 96, endpoint=False)
gb = gat_baza
def neck_ring(dz):
    out = []
    for a in TH:
        x = 0.066 * math.sin(a); y = -0.072 * math.cos(a)
        fr = max(0.0, math.cos(a))                     # 1 in fata
        z = gb.z - 0.03 - 0.035 * fr ** 2 + dz
        out.append((x, gb.y + y, z))
    return out
cuts = [cutter('taie_gat', [neck_ring(0), neck_ring(0.4)])]
for side, cot in (('L', cot_L), ('R', cot_R)):
    a = Vector(bone_w('DEF-upper_arm.' + side)); b = Vector(cot)
    ax = (b - a).normalized()
    u = ax.cross(Vector((0, 1, 0))).normalized(); v = ax.cross(u).normalized()
    c0 = b - ax * 0.005
    def ring(c):
        return [tuple(c + (u * math.cos(t) + v * math.sin(t)) * 0.085) for t in TH[::4]]
    cuts.append(cutter('taie_cot_' + side, [ring(c0), ring(c0 + ax * 0.5)]))
of = bpy.data.objects.new('rochie_tmp2', mesh_full); bpy.context.scene.collection.objects.link(of)
for c in cuts:
    bo = of.modifiers.new('b', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = c; bo.solver = 'EXACT'
dg = bpy.context.evaluated_depsgraph_get()
mesh = bpy.data.meshes.new_from_object(of.evaluated_get(dg))
bpy.data.objects.remove(of); bpy.data.meshes.remove(mesh_full)
for c in cuts:
    cm = c.data; bpy.data.objects.remove(c); bpy.data.meshes.remove(cm)
bpy.data.objects.remove(oj); bpy.data.meshes.remove(mj); bpy.data.meshes.remove(m1); bpy.data.meshes.remove(m2)

old = bpy.data.objects.get('Fata_rochie')
if old:
    om = old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(om)
mesh.name = 'Fata_rochie'
rob = bpy.data.objects.new('Fata_rochie', mesh)
body.users_collection[0].objects.link(rob)
for p in mesh.polygons: p.use_smooth = True
print('rochie vertecsi', len(mesh.vertices))

# --- 4. UV cilindric din repaus (pentru modelul de la tiv)
P = np.array([v.co for v in mesh.vertices])
uvl = mesh.uv_layers.new(name='UV')
loops_v = np.array([l.vertex_index for l in mesh.loops])
u = (np.arctan2(P[loops_v, 0], -P[loops_v, 1]) / (2 * np.pi)) % 1.0
v = P[loops_v, 2] - z_tiv
uvl.data.foreach_set('uv', np.stack([u, v], 1).reshape(-1).astype(np.float32))

# --- 5. ponderi din corp; poala legata mai mult de bazin
idx_near = np.zeros((len(P), 3), int); wn = np.zeros((len(P), 3), np.float32)
for k, p in enumerate(P):
    loc, n, fi, d = bvh.find_nearest(Vector(p))
    vs = polys[fi]
    dd = np.linalg.norm(W[vs] - p, axis=1)
    o3 = np.argsort(dd)[:3]
    sel3 = [vs[i] for i in o3] + [vs[o3[0]]] * (3 - len(o3))
    idx_near[k] = sel3; wn[k] = 1 / (np.linalg.norm(W[sel3] - p, axis=1) + 1e-4)
wn /= wn.sum(1, keepdims=True)
WD = (WG[idx_near] * wn[..., None]).sum(1)
legs = [gi[n] for n in gi if n.startswith(('DEF-thigh', 'DEF-shin', 'DEF-foot', 'DEF-toe'))]
pelvis = gi['DEF-spine']
low = P[:, 2] < z_sold + 0.04                               # poala: legata lin de coapse
# nu din cel mai apropiat vertex (sare brusc de pe un picior pe altul -> cuta in V la mijloc),
# ci o trecere lina stanga-dreapta, care creste de la sold spre tiv
WD[np.ix_(low, legs)] = 0.0
xL = bone_w('DEF-thigh.L').x
_ss = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
jos = _ss((z_sold + 0.04 - P[low, 2]) / 0.30)
lat = _ss(0.5 + P[low, 0] / (4 * abs(xL)) * np.sign(xL))
WD[low, gi['DEF-thigh.L']] = 0.35 * jos * lat
WD[low, gi['DEF-thigh.R']] = 0.35 * jos * (1 - lat)
WD[:, pelvis] += np.clip(1 - WD.sum(1), 0, 1)
WD /= np.maximum(WD.sum(1, keepdims=True), 1e-6)
for gidx in np.nonzero(WD.max(0) > 0.001)[0]:
    vg = rob.vertex_groups.new(name=inv[gidx])
    nz = np.nonzero(WD[:, gidx] > 0.001)[0]
    for k in nz: vg.add([int(k)], float(WD[k, gidx]), 'REPLACE')
rob.parent = arm
am = rob.modifiers.new('Armature', 'ARMATURE'); am.object = arm

# --- 6. material: bumbac, cu doua dungi si un zigzag la tiv
m = bpy.data.materials.get('Fata_rochie') or bpy.data.materials.new('Fata_rochie')
m.use_nodes = True
nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
out = N.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
bs = N.new('ShaderNodeBsdfPrincipled'); bs.location = (600, 0)
bs.inputs['Roughness'].default_value = 0.85
bs.inputs['Sheen Weight'].default_value = 0.5
bs.inputs['Sheen Roughness'].default_value = 0.4
uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = 'UV'; uvn.location = (-1200, 0)
sep = N.new('ShaderNodeSeparateXYZ'); sep.location = (-1000, 0)
L.new(uvn.outputs['UV'], sep.inputs[0])
def math_(op, a, b=None, loc=(0, 0)):
    n = N.new('ShaderNodeMath'); n.operation = op; n.location = loc
    for k, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[k].default_value = x
        else: L.new(x, n.inputs[k])
    return n.outputs[0]
U, V = sep.outputs['X'], sep.outputs['Y']
def dunga(c, w):   # 1 cand |V-c|<w, margine moale
    d = math_('ABSOLUTE', math_('SUBTRACT', V, c))
    return math_('SUBTRACT', 1.0, math_('MINIMUM', math_('DIVIDE', math_('MAXIMUM', math_('SUBTRACT', d, w), 0.0), 0.0012), 1.0))
# zigzag: centru 0.042 + 0.012 * triunghi(U*48)
tri = math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', math_('MULTIPLY', U, 48.0)), 0.5))
zc = math_('ADD', 0.030, math_('MULTIPLY', tri, 0.026))
dz = math_('ABSOLUTE', math_('SUBTRACT', V, zc))
zig = math_('SUBTRACT', 1.0, math_('MINIMUM', math_('DIVIDE', math_('MAXIMUM', math_('SUBTRACT', dz, 0.0022), 0.0), 0.0012), 1.0))
d1 = dunga(0.012, 0.0035)
d2 = dunga(0.068, 0.0035)
mask = math_('MAXIMUM', math_('MAXIMUM', d1, d2), zig)
mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.location = (300, 0)
mix.inputs['A'].default_value = (*CULOARE, 1); mix.inputs['B'].default_value = (*CULOARE_MODEL, 1)
L.new(mask, mix.inputs['Factor'])
L.new(mix.outputs['Result'], bs.inputs['Base Color'])
# tesatura fina
nz = N.new('ShaderNodeTexNoise'); nz.location = (0, -300); nz.inputs['Scale'].default_value = 900
bp = N.new('ShaderNodeBump'); bp.location = (300, -300); bp.inputs['Strength'].default_value = 0.08
L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
L.new(bs.outputs['BSDF'], out.inputs['Surface'])
mesh.materials.clear(); mesh.materials.append(m)

# puloverul: ascuns, nu sters
pul = bpy.data.objects['Object_0.001']
pul.hide_render = True; pul.hide_set(True)

arm.data.pose_position = 'POSE'
bpy.ops.wm.save_mainfile()
print('OK rochie')
