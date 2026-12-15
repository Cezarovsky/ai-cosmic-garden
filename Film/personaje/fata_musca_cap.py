# Fata-Musca: curatenie + sprancene groase de copil + scalp blond.
# Rulare: blender -b FataMusca001.blend -P fata_musca_cap.py   (salveaza fisierul)
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# 1. copiile .002/.003 venite tarziu din BlenderKit (identice cu originalul)
for suf in ('.002', '.003'):
    arm = bpy.data.objects.get('Stylized Cartoon Girl Character' + suf)
    if arm:
        for ch in list(arm.children):
            bpy.data.objects.remove(ch, do_unlink=True)
        bpy.data.objects.remove(arm, do_unlink=True)
for b in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.actions):
    for d in list(b):
        if d.users == 0:
            b.remove(d)

f = bpy.data.objects['Face.001']
me = f.data

# 2. sprancenele: insulele de 13 vertecsi
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen = set(); parts = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; comp = []; seen.add(v.index)
    while st:
        a = st.pop(); comp.append(a.index)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    parts.append(comp)
brows = [c for c in parts if len(c) == 13]
main = max(parts, key=len)
assert len(brows) == 2

if '_co_sprancene' not in f:
    f['_co_sprancene'] = [c for v in me.vertices for c in v.co]
orig = np.array(f['_co_sprancene']).reshape(-1, 3)

# BVH pe pielea fetei (doar insula principala)
mainset = set(main)
fv = [list(p.vertices) for p in me.polygons if p.vertices[0] in mainset]
bvh = BVHTree.FromPolygons([Vector(c) for c in orig], fv)

for isl in brows:
    P = orig[isl]
    ax = np.abs(P[:, 0])
    u = (ax - ax.min()) / (ax.max() - ax.min())          # 0 interior, 1 coada
    cz = np.polyval(np.polyfit(ax, P[:, 2], 2), ax)
    cy = np.polyval(np.polyfit(ax, P[:, 1], 2), ax)
    k = 3.8 - 1.6 * u                                    # mai groasa la interior
    lift = 0.07 * (1 - u) ** 1.5                         # interiorul ridicat: mai putin incruntata
    flat = 0.25                                          # arc mai domol
    zline = np.interp(ax, [ax.min(), ax.max()], [cz[np.argmin(ax)], cz[np.argmax(ax)]])
    czn = cz * (1 - flat) + zline * flat
    for j, vi in enumerate(isl):
        p0 = Vector(orig[vi])
        q0, n0, _, d0 = bvh.find_nearest(p0)
        newp = Vector((P[j, 0],
                       cy[j] + (P[j, 1] - cy[j]) * k[j],
                       czn[j] + lift[j] + (P[j, 2] - cz[j]) * k[j]))
        q, n, _, _ = bvh.find_nearest(newp)
        if n.dot(p0 - q0) < 0: n = -n
        me.vertices[vi].co = q + n * max(d0, 0.02)
me.update()

# material separat pentru sprancene (fara recolorarea blonda)
mat = me.materials[0]
brow_mat = bpy.data.materials.get('Fata_sprancene') or mat.copy()
brow_mat.name = 'Fata_sprancene'
if len(me.materials) < 2: me.materials.append(brow_mat)
else: me.materials[1] = brow_mat
bset = set(i for c in brows for i in c)
for p in me.polygons:
    p.material_index = 1 if p.vertices[0] in bset else 0

def scalp_blond(m, color, mask_img):
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    if 'Scalp_blond' in N:
        src = N['Scalp_blond'].inputs['A'].links[0].from_socket
    else:
        src = bsdf.inputs['Base Color'].links[0].from_socket
    for nm in ('Scalp_BpeR', 'Scalp_masca', 'Scalp_blond'):
        if nm in N: N.remove(N[nm])
    mix = N.new('ShaderNodeMix'); mix.name = 'Scalp_blond'; mix.data_type = 'RGBA'
    mix.inputs['B'].default_value = (*color, 1)
    if mask_img:
        tm = N.new('ShaderNodeTexImage'); tm.name = 'Scalp_masca'; tm.image = mask_img
        L.new(tm.outputs['Color'], mix.inputs['Factor'])
    else:
        mix.inputs['Factor'].default_value = 1.0
    L.new(src, mix.inputs['A'])
    L.new(mix.outputs['Result'], bsdf.inputs['Base Color'])

import os
mp = os.path.join(os.path.dirname(bpy.data.filepath), '../../Film/personaje/texturi/fata_scalp_masca.png')
mimg = bpy.data.images.get('fata_scalp_masca.png') or bpy.data.images.load(os.path.normpath(mp))
mimg.colorspace_settings.name = 'Non-Color'
scalp_blond(mat, (0.78, 0.60, 0.33), mimg)        # calota blonda sub par
scalp_blond(brow_mat, (0.30, 0.19, 0.08), None)   # sprancene castaniu-inchis, pline

# 3. parul vechi (ghemul de lana) ascuns, nu sters
old = bpy.data.objects['Curves.002']
old.hide_render = True; old.hide_set(True)

bpy.ops.wm.save_mainfile()
print('OK cap')
