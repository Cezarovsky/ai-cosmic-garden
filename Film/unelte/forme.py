"""Forme de bază pentru decoruri și figuranți, construite direct în bmesh."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def ovoid(bm, centru, raze, rot=None, seg=16, mat=0):
    rot = rot if rot is not None else Matrix.Identity(3)
    m = Matrix.Translation(centru) @ rot.to_4x4() @ Matrix.Diagonal((*raze, 1))
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=seg, v_segments=max(6, seg // 2), radius=1, matrix=m)
    _adauga(bm, tmp, mat)


def cilindru(bm, p0, p1, r0, r1=None, seg=16, mat=0):
    r1 = r0 if r1 is None else r1
    d = Vector(p1) - Vector(p0)
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = Matrix.Translation((Vector(p0) + Vector(p1)) / 2) @ rot
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=seg, radius1=r0, radius2=r1,
                          depth=d.length, matrix=m)
    _adauga(bm, tmp, mat)


def cutie(bm, centru, marime, rot_z=0.0, mat=0):
    m = (Matrix.Translation(centru) @ Matrix.Rotation(rot_z, 4, "Z")
         @ Matrix.Diagonal((*marime, 1)))
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1, matrix=m)
    _adauga(bm, tmp, mat)


def strung(bm, profil, seg=64, mat=0, a0=0.0, a1=2 * math.pi):
    """Suprafață de revoluție în jurul lui Z; profil = [(raza, z), ...]."""
    inchis = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = seg if inchis else seg + 1
    inele = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        c, s = math.cos(a), math.sin(a)
        inele.append([bm.verts.new((r * c, r * s, z)) for r, z in profil])
    for i in range(seg):
        A, B = inele[i], inele[(i + 1) % n]
        for j in range(len(profil) - 1):
            f = bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
            f.material_index = mat


def triunghi(bm, a, b, c, mat=0):
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c)])
    f.material_index = mat


def _adauga(bm, tmp, mat):
    """Copiază o formă mică în plasa mare. Operatorii bmesh parcurg toată plasa la fiecare
    apel, așa că pe plase mari (sute de figuranți) construim separat și lipim."""
    nou = [bm.verts.new(v.co) for v in tmp.verts]
    for f in tmp.faces:
        bm.faces.new([nou[v.index] for v in f.verts]).material_index = mat
    tmp.free()


def obiect(nume, bm, materiale, colectie=None, neted=True):
    me = bpy.data.meshes.new(nume)
    bm.to_mesh(me)
    bm.free()
    for m in materiale if isinstance(materiale, (list, tuple)) else [materiale]:
        me.materials.append(m)
    if neted:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(nume, me)
    (colectie or bpy.context.scene.collection).objects.link(ob)
    return ob


def tinteste(ob, tinta):
    ob.rotation_euler = (Vector(tinta) - ob.location).to_track_quat("-Z", "Y").to_euler()
