# Fata-Musca: par blond, bogat, ondulat (hair curves, fir cu fir).
# Rulare: blender -b FataMusca001.blend -P fata_musca_par.py   (salveaza fisierul)
# Ghiduri simulate cu coliziune pe cap/umeri -> valuri pe ghiduri -> copii adunati in suvite.
import bpy, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

RNG = np.random.default_rng(7)
N_GHID = 500          # suvite
N_COPII = 28000       # fire
NP = 36               # puncte pe fir
CARARE_X = 0.012      # cararea, putin spre stanga ei
LUNG_FATA, LUNG_SPATE = 0.25, 0.34
VAL_LAMBDA, VAL_AMPL = 0.13, 0.020
RAZA = 0.00045

arm = bpy.data.objects['Stylized Cartoon Girl Character']
arm.data.pose_position = 'REST'          # construim pe poza de repaus, nu pe cadrul animat
bpy.context.view_layer.update()
face = bpy.data.objects['Face.001']
pulover = bpy.data.objects.get('Fata_rochie') or bpy.data.objects['Object_0.001']   # haina pe care cade parul
dg = bpy.context.evaluated_depsgraph_get()
_E = bpy.data.objects['Sphere.001'].matrix_world.translation.copy()
_S = abs(_E.x) / 0.0431          # cat de mare e capul fata de modelul original

def eval_world(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    M = o.matrix_world
    co = [M @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    return oe, me, co, polys

# --- coliziune: fata/corp + pulover
fe, fme, fco, fpol = eval_world(face)
pe, pme, pco, ppol = eval_world(pulover)
bvh = BVHTree.FromPolygons(fco + pco, fpol + [[i + len(fco) for i in p] for p in ppol])

# --- radacini: fetele calotei, dupa masca pictata (aceeasi masca ca scalpul blond)
mimg = bpy.data.images['fata_scalp_masca.png']
W, H = mimg.size
mpx = np.array(mimg.pixels[:]).reshape(H, W, -1)[..., 0]
uv = fme.uv_layers.active.data
tri_pts, tri_area, tri_n = [], [], []
fme.calc_loop_triangles()
for t in fme.loop_triangles:
    if fme.polygons[t.polygon_index].material_index != 0: continue
    u = sum((uv[l].uv for l in t.loops), Vector((0, 0))) / 3
    if mpx[min(int(u.y * H), H - 1), min(int(u.x * W), W - 1)] < 0.5: continue
    a, b, c = (fco[i] for i in t.vertices)
    n = (b - a).cross(c - a)
    if n.length < 1e-12: continue
    tri_pts.append((a, b, c)); tri_area.append(n.length / 2); tri_n.append(n.normalized())
tri_area = np.array(tri_area)
print('triunghiuri calota', len(tri_pts))

def sample_roots(k):
    idx = RNG.choice(len(tri_pts), size=k, p=tri_area / tri_area.sum())
    r1, r2 = RNG.random(k), RNG.random(k)
    s = np.sqrt(r1)
    out = []
    for i, (j, a_, b_) in enumerate(zip(idx, s, r2)):
        a, b, c = tri_pts[j]
        p = a * (1 - a_) + b * (a_ * (1 - b_)) + c * (a_ * b_)
        out.append((p, tri_n[j]))
    return out

allp = np.array([[p.x, p.y, p.z] for t in tri_pts for p in t])
ztop = allp[:, 2].max()
cap_c = Vector((0, allp[:, 1].mean(), ztop - 0.11 * _S))
front = allp[np.abs(allp[:, 0]) < 0.02][:, 1].min()       # linia parului in frunte
crest = 0.015                                             # crestetul, putin in spate
print('ztop', ztop, 'front', front)

def comb_dir(p, n):
    # departe de carare; in fata, maturat spre lateral-spate; peste tot, in jos
    side = 1.0 if p.x >= CARARE_X else -1.0
    fw = max(0.0, min(1.0, (crest - p.y) / (crest - front + 1e-6)))
    d = Vector((side * 0.8, 0.25 + 1.1 * fw, -0.25))   # fata: maturat lateral si spre spate
    if p.y > crest:                       # spatele capului: radial spre spate si in jos
        d = Vector((p.x * 3, (p.y - crest) * 6 + 0.3, -0.6))
    d = d - n * d.dot(n)
    return d.normalized() if d.length > 1e-6 else Vector((0, 0, -1))

# zona fetei, relativ la ochi (supravietuieste schimbarilor de proportii)
def _z(z0): return _E.z + (z0 - 1.2788) * _S
FATA_Y = _E.y + (-0.035 + 0.0478) * _S     # tot ce e in fata acestui plan e zona fetei
def fereastra(q, marg=0.0):
    # parul nu cade peste fata: il impinge lateral, in afara ovalului fetei
    if q.y < FATA_Y and _z(1.08) < q.z < _z(1.37):
        zc = (q.z - _z(1.25)) / (0.17 * _S)
        w = 0.092 * _S * math.sqrt(max(0.0, 1 - zc * zc * 0.55)) + marg
        if abs(q.x) < w:
            q = Vector((math.copysign(w, q.x if abs(q.x) > 1e-4 else 1), q.y, q.z))
    return q

def grow(root, n, L, lift):
    ds = L / (NP - 1)
    p = root + n * 0.0015
    d = comb_dir(root, n)
    pts = [p.copy()]
    for i in range(1, NP):
        t = i / (NP - 1)
        g = Vector((0, 0, -1))
        d = (d + g * (0.10 + 1.1 * t ** 1.3) + (p - cap_c).normalized() * lift * (1 - t)).normalized()
        q = fereastra(p + d * ds)
        off = 0.002 + lift * 0.04 + 0.005 * t
        hit = bvh.find_nearest(q)
        if hit[0] is not None:
            loc, nn = hit[0], hit[1]
            if (q - loc).dot(nn) < off:
                q = loc + nn * off
                q = p + (q - p).normalized() * ds
        d = (q - p).normalized()
        p = q; pts.append(p.copy())
    return pts

def length_for(p):
    back = max(0.0, min(1.0, (p.y - front) / 0.16))
    return (LUNG_FATA + (LUNG_SPATE - LUNG_FATA) * back) * (1 + RNG.normal(0, 0.05))

# --- ghiduri
ghid_r = sample_roots(N_GHID)
G = []
lifts = RNG.random(N_GHID) * 0.025 + 0.008   # volum mic: parul sta pe langa cap
for (p, n), lf in zip(ghid_r, lifts):
    G.append(np.array(grow(p, n, length_for(p), lf)))
G = np.array(G)                                   # (N_GHID, NP, 3)

# --- copii
kid_r = sample_roots(N_COPII)
KR = np.array([[p.x, p.y, p.z] for p, n in kid_r])
GR = G[:, 0, :]
d2 = ((KR[:, None, :] - GR[None, :, :]) ** 2).sum(-1)
nn3 = np.argsort(d2, axis=1)[:, :3]
w3 = 1.0 / (np.take_along_axis(d2, nn3, 1) + 1e-7); w3 /= w3.sum(1, keepdims=True)
tt = np.linspace(0, 1, NP)
P = np.zeros((N_COPII, NP, 3))
blend = (G[nn3] * w3[:, :, None, None]).sum(1)            # forma medie a vecinilor
own = G[nn3[:, 0]]                                        # suvita proprie
off0 = KR - blend[:, 0, :]
clump = (0.9 * tt ** 0.6)[None, :, None] * (0.6 + 0.4 * RNG.random((N_COPII, 1, 1)))
base = blend * (1 - clump) + own * clump
spread = (1 - clump) * (1 + 0.3 * tt[None, :, None])
P = base + off0[:, None, :] * spread
P += RNG.normal(0, 1, (N_COPII, 1, 3)) * 0.0008 * tt[None, :, None] ** 2   # fire rebele
# valuri pe fire, cu faza suvitei proprii -> valuri coerente pe suvita
def frames(path):
    T = np.gradient(path, axis=-2); T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9
    R = path - np.array(cap_c); R /= np.linalg.norm(R, axis=-1, keepdims=True) + 1e-9
    S = np.cross(T, R); S /= np.linalg.norm(S, axis=-1, keepdims=True) + 1e-9
    return S, np.cross(S, T)
own_i = nn3[:, 0]
phase = RNG.random(N_GHID) * 2 * np.pi
lam = VAL_LAMBDA * (1 + RNG.normal(0, 0.10, N_GHID))
S_, N_ = frames(P)
arcK = np.concatenate([np.zeros((N_COPII, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1)
env = np.clip((arcK - 0.05) / 0.10, 0, 1) ** 1.5 * VAL_AMPL * (0.8 + 0.4 * arcK / arcK[:, -1:])
w = 2 * np.pi * arcK / lam[own_i][:, None] + phase[own_i][:, None] + RNG.normal(0, 0.25, (N_COPII, 1))
P = P + S_ * (env * np.sin(w))[..., None] + N_ * (0.2 * env * np.cos(w))[..., None]
# scurtare individuala usoara
cut = np.clip(1 - np.abs(RNG.normal(0, 0.06, N_COPII)), 0.82, 1)

# coliziune finala, punct cu punct
for k in range(N_COPII):
    for i in range(1, NP):
        q = fereastra(Vector(P[k, i]), 0.004)
        P[k, i] = q
        hit = bvh.find_nearest(q)
        if hit[0] is not None:
            loc, nn = hit[0], hit[1]
            off = 0.0012 + 0.003 * tt[i]
            if (q - loc).dot(nn) < off:
                P[k, i] = loc + nn * off
    # aplica scurtarea: reesantioneaza pe primele cut[k] din lungime
    if cut[k] < 0.999:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[k], axis=0), axis=1))])
        tgt = np.linspace(0, s[-1] * cut[k], NP)
        P[k] = np.stack([np.interp(tgt, s, P[k, :, j]) for j in range(3)], 1)

# --- obiectul hair curves
old = bpy.data.objects.get('Fata_par')
if old: bpy.data.objects.remove(old, do_unlink=True)
cv = bpy.data.hair_curves.new('Fata_par')
cv.add_curves([NP] * N_COPII)
cv.position_data.foreach_set('vector', P.reshape(-1).astype(np.float32))
rad = cv.attributes.get('radius') or cv.attributes.new('radius', 'FLOAT', 'POINT')
r = RAZA * (1 - 0.65 * tt ** 2)
rad.data.foreach_set('value', np.tile(r, N_COPII).astype(np.float32))
at = cv.attributes.new('lungime', 'FLOAT', 'POINT')
at.data.foreach_set('value', np.tile(tt, N_COPII).astype(np.float32))
ar = cv.attributes.new('nuanta', 'FLOAT', 'CURVE')
ar.data.foreach_set('value', RNG.random(N_COPII).astype(np.float32))

ob = bpy.data.objects.new('Fata_par', cv)
coll = face.users_collection[0]
coll.objects.link(ob)
ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = 'head'
ob.matrix_world = Matrix.Identity(4)

# --- material
m = bpy.data.materials.get('Fata_par') or bpy.data.materials.new('Fata_par')
m.use_nodes = True
nt = m.node_tree; N = nt.nodes; Lk = nt.links
N.clear()
out = N.new('ShaderNodeOutputMaterial'); out.location = (600, 0)
bs = N.new('ShaderNodeBsdfPrincipled'); bs.location = (300, 0)
bs.inputs['Roughness'].default_value = 0.38
bs.inputs['Specular IOR Level'].default_value = 0.7
at_l = N.new('ShaderNodeAttribute'); at_l.attribute_name = 'lungime'; at_l.location = (-700, 100)
at_n = N.new('ShaderNodeAttribute'); at_n.attribute_name = 'nuanta'; at_n.location = (-700, -150)
cr = N.new('ShaderNodeValToRGB'); cr.location = (-450, 100)
e = cr.color_ramp.elements
e[0].position, e[0].color = 0.0, (0.42, 0.27, 0.10, 1)       # radacina miere-inchis
e[1].position, e[1].color = 1.0, (0.96, 0.82, 0.52, 1)       # varfuri deschise
mid = e.new(0.3); mid.color = (0.80, 0.60, 0.30, 1)
cr2 = N.new('ShaderNodeValToRGB'); cr2.location = (-450, -150)  # variatie intre fire
e2 = cr2.color_ramp.elements
e2[0].color = (0.82, 0.78, 0.72, 1); e2[1].color = (1.12, 1.06, 0.95, 1)
mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.location = (0, 0)
mix.inputs['Factor'].default_value = 1.0
Lk.new(at_l.outputs['Fac'], cr.inputs['Fac']); Lk.new(at_n.outputs['Fac'], cr2.inputs['Fac'])
Lk.new(cr.outputs['Color'], mix.inputs['A']); Lk.new(cr2.outputs['Color'], mix.inputs['B'])
Lk.new(mix.outputs['Result'], bs.inputs['Base Color'])
Lk.new(bs.outputs['BSDF'], out.inputs['Surface'])
cv.materials.append(m)

fe.to_mesh_clear(); pe.to_mesh_clear()
arm.data.pose_position = 'POSE'
bpy.ops.wm.save_mainfile()
print('OK par', N_COPII, 'fire')
