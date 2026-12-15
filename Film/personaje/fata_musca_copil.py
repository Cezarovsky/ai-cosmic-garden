# Fata-Musca: proportii de copil (10-12 ani).
# Deformeaza spatiul de repaus cu O SINGURA functie F aplicata tuturor oaselor si vertecsilor:
#   picioare: z comprimat la S_PICIOR sub sold (talpa ramane pe sol, restul coboara)
#   cap: scalat S_CAP in jurul bazei gatului
# + trunchi mai drept (talie/solduri/piept) + conturul ochilor mai discret.
# Rulare o singura data: blender -b FataMusca001.blend -P fata_musca_copil.py
import bpy, numpy as np, os
from mathutils import Vector, Matrix

S_PICIOR, S_CAP = 0.92, 1.10
Z_SOLD, TRANZ = 0.745, 0.04
CAP_PIVOT = Vector((0, 0.02, 1.15))      # baza gatului, in coordonatele originale
CAP_ZONA = (1.13, 1.17)

arm = bpy.data.objects['Stylized Cartoon Girl Character']
if arm.get('_copil_aplicat'):
    raise SystemExit('deja aplicat')

# g(z): panta S_PICIOR sub sold, 1 deasupra, rampa lina intre
zs = np.linspace(-0.2, 3.0, 6401)
slope = np.interp(zs, [Z_SOLD - TRANZ, Z_SOLD + TRANZ], [S_PICIOR, 1.0])
gz = np.concatenate([[0], np.cumsum((slope[1:] + slope[:-1]) / 2 * np.diff(zs))])
gz -= np.interp(0.0, zs, gz)
def g(z): return np.interp(z, zs, gz)
piv = np.array([CAP_PIVOT.x, CAP_PIVOT.y, g(CAP_PIVOT.z)])

def F(P):
    P = np.array(P, dtype=float).reshape(-1, 3)
    z0 = P[:, 2].copy()
    P[:, 2] = g(z0)
    t = np.clip((z0 - CAP_ZONA[0]) / (CAP_ZONA[1] - CAP_ZONA[0]), 0, 1)
    w = t * t * (3 - 2 * t)
    s = 1 + (S_CAP - 1) * w
    P = piv + (P - piv) * s[:, None]
    return P

def world_verts(o, me):
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]

def set_from_world(o, me, Pw):
    Mi = np.array(o.matrix_world.inverted())
    loc = Pw @ Mi[:3, :3].T + Mi[:3, 3]
    me.vertices.foreach_set('co', loc.reshape(-1).astype(np.float32)); me.update()

# par vechi generat: se regenereaza dupa
p = bpy.data.objects.get('Fata_par')
if p: bpy.data.objects.remove(p, do_unlink=True)

kids = [o for o in arm.children if o.type == 'MESH']
bone_par = [o for o in kids if o.parent_type == 'BONE']
deformed = [o for o in kids if o.parent_type != 'BONE']
print('deformate', [o.name for o in deformed], 'pe oase', [o.name for o in bone_par])

# 1. obiectele pe oase: pozitiile lumii INAINTE
bp_target = {o.name: F(world_verts(o, o.data)) for o in bone_par}

# 2. mesh-urile deformate (coordonate de repaus)
for o in deformed:
    set_from_world(o, o.data, F(world_verts(o, o.data)))

# 3. oasele
bpy.context.view_layer.objects.active = arm
for o in bpy.context.view_layer.objects: o.select_set(False)
arm.hide_set(False); arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
M = np.array(arm.matrix_world); Mi = np.array(arm.matrix_world.inverted())
ebs = arm.data.edit_bones
H = np.array([M[:3, :3] @ np.array(b.head) + M[:3, 3] for b in ebs])
T = np.array([M[:3, :3] @ np.array(b.tail) + M[:3, 3] for b in ebs])
H2, T2 = F(H), F(T)
rolls = [b.roll for b in ebs]
for b, h, t, r in zip(ebs, H2, T2, rolls):
    b.head = Vector(Mi[:3, :3] @ h + Mi[:3, 3]); b.tail = Vector(Mi[:3, :3] @ t + Mi[:3, 3]); b.roll = r
bpy.ops.object.mode_set(mode='OBJECT')
for pb in arm.pose.bones:
    for c in pb.constraints:
        if c.type == 'STRETCH_TO': c.rest_length = 0
        if c.type == 'LIMIT_DISTANCE': c.distance = 0
bpy.context.view_layer.update()

# 4. obiectele pe oase: rescrise in noul spatiu al osului
for o in bone_par:
    set_from_world(o, o.data, bp_target[o.name])

# 5. trunchi mai drept: talie mai putin stransa, solduri mai inguste, piept plat
f = bpy.data.objects['Face.001']; me = f.data
W = world_verts(f, me)
gi = {vg.name: vg.index for vg in f.vertex_groups}
wb = np.zeros(len(W))
for v in me.vertices:
    for ge in v.groups:
        if ge.group in (gi.get('DEF-breast.L'), gi.get('DEF-breast.R')): wb[v.index] += ge.weight
wb = np.clip(wb, 0, 1)
# piept: trage spre planul sternului
st = W[(np.abs(W[:, 0]) < 0.012) & (wb < 0.05)]
for i in np.nonzero(wb > 0)[0]:
    near = st[np.abs(st[:, 2] - W[i, 2]) < 0.015]
    if len(near) == 0: continue
    y0 = near[:, 1].min()
    if W[i, 1] < y0: W[i, 1] += (y0 - W[i, 1]) * 0.75 * wb[i]
# latimea trunchiului pe inaltimi (fara brate: |x| mic)
zlo, zhi = g(0.66), g(1.02)
bins = np.linspace(zlo, zhi, 25)
half = []
for a, b in zip(bins[:-1], bins[1:]):
    sl = W[(W[:, 2] >= a) & (W[:, 2] < b) & (np.abs(W[:, 0]) < 0.17)]
    half.append(np.percentile(np.abs(sl[:, 0]), 98) if len(sl) else np.nan)
half = np.array(half); zc = (bins[:-1] + bins[1:]) / 2
target = 0.5 * half + 0.5 * np.nanmean(half)
fac = np.interp(W[:, 2], zc, target / half)
ramp = np.clip(np.minimum((W[:, 2] - zlo) / 0.05, (zhi - W[:, 2]) / 0.05), 0, 1)
inside = np.abs(W[:, 0]) < np.interp(W[:, 2], zc, half) * 1.08
fac = 1 + (fac - 1) * ramp * inside
W[:, 0] *= fac
print('latimi trunchi', np.round(half * 2, 3), '-> factori', np.round(target / half, 2))
set_from_world(f, me, W)

# 6. conturul ochilor: masca pe textura (maro, langa ochi, nu calota)
img = bpy.data.images['Untitled.001']
Wd, Hd = img.size
px = np.array(img.pixels[:]).reshape(Hd, Wd, 4)
eyes = [bpy.data.objects['Sphere'], bpy.data.objects['Sphere.001']]
ec = [np.array(e.matrix_world.translation) for e in eyes]
W = world_verts(f, me)
uvl = me.uv_layers.active.data
near_v = set(i for i in range(len(W)) if min(np.linalg.norm(W[i] - c) for c in ec) < 0.045 * S_CAP)
uvs = np.array([uvl[l].uv for p in me.polygons for l in p.loop_indices if me.loops[l].vertex_index in near_v])
u0, v0 = uvs.min(0); u1, v1 = uvs.max(0)
yy, xx = np.mgrid[0:Hd, 0:Wd]
reg = (xx >= u0 * Wd) & (xx <= u1 * Wd) & (yy >= v0 * Hd) & (yy <= v1 * Hd)
r, gg, b = px[..., 0], px[..., 1], px[..., 2]
brown = (b / np.maximum(r, 1e-3) < 0.45) & reg
scalp = np.array(bpy.data.images['fata_scalp_masca.png'].pixels[:]).reshape(Hd, Wd, -1)[..., 0]
mask = (brown & (scalp < 0.3)).astype(np.float32)
mi = bpy.data.images.get('fata_ochi_contur') or bpy.data.images.new('fata_ochi_contur', Wd, Hd, alpha=False, float_buffer=False)
mi.pixels.foreach_set(np.repeat(mask[..., None], 4, axis=2).reshape(-1))
mi.filepath_raw = os.path.normpath(os.path.join(os.path.dirname(bpy.data.filepath), '../../Film/personaje/texturi/fata_ochi_contur.png'))
mi.file_format = 'PNG'; mi.save()
mi.colorspace_settings.name = 'Non-Color'
print('pixeli contur', int(mask.sum()), 'uv', u0, v0, u1, v1)

mat = me.materials[0]; N = mat.node_tree.nodes; L = mat.node_tree.links
bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
src = bsdf.inputs['Base Color'].links[0].from_socket
for nm in ('Ochi_contur_masca', 'Ochi_contur'):
    if nm in N: N.remove(N[nm])
tm = N.new('ShaderNodeTexImage'); tm.name = 'Ochi_contur_masca'; tm.image = mi
mx = N.new('ShaderNodeMix'); mx.name = 'Ochi_contur'; mx.data_type = 'RGBA'
mx.inputs['B'].default_value = (0.66, 0.50, 0.42, 1)      # bej-roz cald, nu tus
mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 0.7
L.new(tm.outputs['Color'], mm.inputs[0]); L.new(mm.outputs[0], mx.inputs['Factor'])
L.new(src, mx.inputs['A']); L.new(mx.outputs['Result'], bsdf.inputs['Base Color'])

# camera de portret coborata dupa ochi
cam = bpy.data.objects.get('Fata_cam')
if cam: cam.location.z += float(F([[0, 0, 1.2788]])[0, 2] - 1.2788)

arm['_copil_aplicat'] = True
bpy.ops.wm.save_mainfile()
print('OK copil; inaltime', round(float(F([[0, 0, 1.4246]])[0, 2]), 3))
