"""Construieste scena din Andy001.jpg: Andy robotul de alama langa vagonul de circ.

Rulare (headless), din folderul Grafica:
  /Applications/Blender.app/Contents/MacOS/Blender -b andy_open_trunk.blend \
      -P build_andy_scena_vagon2.py -- preview.png [pct]

Pastreaza scheletul Mixamo si toate animatiile (mx_idle, mx_walking, ...) din fisierul sursa,
sterge restul si construieste:
  - Andy robot din piese rigide legate de oase (merge cu orice animatie)
  - vagonul de circ cu panouri pictate generate procedural
  - pajiste, copaci, corturi, dealuri, cer
Stil: toon (Shader to RGB) + contur Freestyle. Salveaza andy_scena_vagon2.blend.
Fisierul sursa NU e modificat.
"""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
OUT = os.path.join(HERE, "andy_scena_vagon2.blend")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = argv[0] if argv else None
PCT = int(argv[1]) if len(argv) > 1 else 50

rad = math.radians
I4 = Matrix.Identity(4)
RX90 = Matrix.Rotation(math.pi / 2, 4, 'X')  # local Z -> world -Y (face forward)
sc = bpy.context.scene

# ---------------------------------------------------------------- cleanup
arm = bpy.data.objects["Armature"]
for o in list(bpy.data.objects):
    if o is not arm:
        bpy.data.objects.remove(o, do_unlink=True)
for a in bpy.data.actions:
    a.use_fake_user = a.name.startswith(("mx_", "andy_"))
world = bpy.data.worlds.new("Cer")
sc.world = world
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
arm.location = (0, 0, 0)
arm.rotation_euler = (math.pi / 2, 0, 0)
if arm.animation_data:
    arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.matrix_basis = I4.copy()
bpy.context.view_layer.update()


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in (parent or sc.collection).children:
        (parent or sc.collection).children.link(c)
    return c


C_ANDY, C_VAGON, C_DECOR = coll("Andy"), coll("Vagon"), coll("Decor")
C_NOLINES = coll("FaraContur")
for c in list(arm.users_collection):
    c.objects.unlink(arm)
C_ANDY.objects.link(arm)

# ---------------------------------------------------------------- materials
HAZE = (0.95, 0.91, 0.80)
RAMP = [(0.0, 0.56), (0.22, 0.60), (0.40, 0.84), (0.65, 1.0), (1.0, 1.06)]


def _mix_rgb(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = 'RGBA'
    cols = [s for s in m.inputs if s.type == 'RGBA']
    nt.links.new(fac, m.inputs[0]) if not isinstance(fac, float) else None
    if isinstance(fac, float):
        m.inputs[0].default_value = fac
    for sock, v in ((cols[0], a), (cols[1], b)):
        if isinstance(v, tuple):
            sock.default_value = (*v, 1)
        else:
            nt.links.new(v, sock)
    return [s for s in m.outputs if s.type == 'RGBA'][0]


def toon(name, color=None, img=None, pair=None, pair_scale=1.0, spec=0.0, emit=None,
         haze=True, wnoise=0.08, ramp=RAMP):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    if emit:
        em.inputs["Color"].default_value = (*emit[0], 1)
        em.inputs["Strength"].default_value = emit[1]
        return m
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    while len(els) < len(ramp):
        els.new(0.5)
    for e, (p, v) in zip(els, ramp):
        e.position, e.color = p, (v, v, v, 1)
    nt.links.new(diff.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs["Color"], cr.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if img is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.interpolation = 'Cubic'
        base = t.outputs["Color"]
    elif pair is not None:
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = pair_scale
        nz.inputs["Detail"].default_value = 3
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        pr = nt.nodes.new("ShaderNodeValToRGB")
        pr.color_ramp.elements[0].position, pr.color_ramp.elements[0].color = 0.35, (*pair[0], 1)
        pr.color_ramp.elements[1].position, pr.color_ramp.elements[1].color = 0.65, (*pair[1], 1)
        nt.links.new(nz.outputs["Fac"], pr.inputs[0])
        base = pr.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*color, 1)
        base = rgb.outputs[0]
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = 'MULTIPLY'
    nt.links.new(cr.outputs["Color"], mul.inputs[0])
    nt.links.new(base, mul.inputs[1])
    col = mul.outputs[0]
    if wnoise:
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 2.5
        nz.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs[1].default_value, mr.inputs[2].default_value = 0.3, 0.7
        mr.inputs[3].default_value, mr.inputs[4].default_value = 1 - wnoise, 1 + wnoise
        nt.links.new(nz.outputs["Fac"], mr.inputs[0])
        scl = nt.nodes.new("ShaderNodeVectorMath")
        scl.operation = 'SCALE'
        nt.links.new(col, scl.inputs[0])
        nt.links.new(mr.outputs[0], scl.inputs["Scale"])
        col = scl.outputs[0]
    if spec:
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.3
        s2 = nt.nodes.new("ShaderNodeShaderToRGB")
        r2 = nt.nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.elements[0].position = 0.35
        r2.color_ramp.elements[1].position = 0.55
        r2.color_ramp.elements[1].color = (spec, spec * 0.95, spec * 0.8, 1)
        nt.links.new(gl.outputs[0], s2.inputs[0])
        nt.links.new(s2.outputs["Color"], r2.inputs[0])
        add = nt.nodes.new("ShaderNodeVectorMath")
        add.operation = 'ADD'
        nt.links.new(col, add.inputs[0])
        nt.links.new(r2.outputs["Color"], add.inputs[1])
        col = add.outputs[0]
    if haze:
        cam = nt.nodes.new("ShaderNodeCameraData")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs[1].default_value, mr.inputs[2].default_value = 14, 140
        mr.inputs[3].default_value, mr.inputs[4].default_value = 0, 0.55
        nt.links.new(cam.outputs["View Distance"], mr.inputs[0])
        col = _mix_rgb(nt, mr.outputs[0], col, HAZE)
    nt.links.new(col, em.inputs["Color"])
    return m


M = {
    "brass": toon("Alama", (0.80, 0.60, 0.30), spec=0.35),
    "brass_dark": toon("AlamaInchisa", (0.58, 0.40, 0.20), spec=0.25),
    "gold": toon("Aur", (0.93, 0.74, 0.32), spec=0.4),
    "vest": toon("Vesta", (0.33, 0.47, 0.60)),
    "coat": toon("Frac", (0.74, 0.60, 0.36), spec=0.12),
    "glow": toon("OchiLumina", emit=((1.0, 0.86, 0.45), 3.0)),
    "ink": toon("Cerneala", (0.16, 0.11, 0.08), wnoise=0),
    "clockface": toon("CadranCeas", (0.97, 0.93, 0.82), wnoise=0.03),
    "hat": toon("Palarie", (0.50, 0.58, 0.68)),
    "feather": toon("Pana", (0.94, 0.92, 0.86)),
}

# ---------------------------------------------------------------- mesh builder


class MB:
    def __init__(s):
        s.bm = bmesh.new()

    @staticmethod
    def _smooth(verts, smooth):
        fs = set()
        for v in verts:
            fs.update(v.link_faces)
        for f in fs:
            f.smooth = smooth

    def cyl(s, p0, p1, r0, r1=None, seg=20, sy=1.0, smooth=True):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        R = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        Mx = Matrix.Translation((p0 + p1) / 2) @ R @ Matrix.Diagonal((1, sy, 1, 1))
        r = bmesh.ops.create_cone(s.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0,
                                  radius2=r0 if r1 is None else r1, depth=d.length, matrix=Mx)
        s._smooth(r["verts"], smooth)

    def ball(s, c, r, scale=(1, 1, 1), rot=None, seg=20):
        Mx = Matrix.Translation(Vector(c)) @ (rot or I4) @ Matrix.Diagonal((*scale, 1))
        res = bmesh.ops.create_uvsphere(s.bm, u_segments=seg, v_segments=max(8, seg // 2 + 2), radius=r, matrix=Mx)
        s._smooth(res["verts"], True)

    def blob(s, c, r, rough=0.25, seed=0.0, subdiv=3):
        c = Vector(c)
        res = bmesh.ops.create_icosphere(s.bm, subdivisions=subdiv + 1, radius=r, matrix=Matrix.Translation(c))
        for v in res["verts"]:
            n = (v.co - c).normalized()
            v.co += n * r * rough * noise.noise(v.co * (0.9 / max(r, 0.3)) + Vector((seed, seed * 2, 0)))
        s._smooth(res["verts"], True)

    def box(s, c, size, rot=None):
        Mx = Matrix.Translation(Vector(c)) @ (rot or I4) @ Matrix.Diagonal((*size, 1))
        res = bmesh.ops.create_cube(s.bm, size=1.0, matrix=Mx)
        s._smooth(res["verts"], False)

    def torus(s, c, R, r, rot=None, seg=32, rseg=8, a0=0.0, a1=2 * math.pi, scale=(1, 1, 1)):
        full = abs((a1 - a0) - 2 * math.pi) < 1e-6
        n = seg if full else seg + 1
        Mx = Matrix.Translation(Vector(c)) @ (rot or I4) @ Matrix.Diagonal((*scale, 1))
        rows = []
        for i in range(n):
            a = a0 + (a1 - a0) * i / seg
            rows.append([s.bm.verts.new(Mx @ Vector(((R + r * math.cos(b)) * math.cos(a),
                                                       (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
                         for b in (2 * math.pi * j / rseg for j in range(rseg))])
        vs = []
        for i in range(seg):
            i2 = (i + 1) % n
            for j in range(rseg):
                j2 = (j + 1) % rseg
                f = s.bm.faces.new((rows[i][j], rows[i2][j], rows[i2][j2], rows[i][j2]))
                f.smooth = True

    def star(s, c, R, rin, depth, rot):
        Mx = Matrix.Translation(Vector(c)) @ rot
        pts = []
        for k in range(10):
            a = k * math.pi / 5
            rr = R if k % 2 == 0 else rin
            pts.append((rr * math.sin(a), rr * math.cos(a)))
        top = [s.bm.verts.new(Mx @ Vector((x, y, depth / 2))) for x, y in pts]
        bot = [s.bm.verts.new(Mx @ Vector((x, y, -depth / 2))) for x, y in pts]
        s.bm.faces.new(list(reversed(top)))
        s.bm.faces.new(bot)
        for k in range(10):
            k2 = (k + 1) % 10
            s.bm.faces.new((top[k], top[k2], bot[k2], bot[k]))

    def shell(s, z0, z1, r0, r1, sy, a0, a1, cxy, seg=24, rings=3):
        rows = []
        for i in range(rings + 1):
            t = i / rings
            z, r = z0 + (z1 - z0) * t, r0 + (r1 - r0) * t
            row = []
            for j in range(seg + 1):
                a = rad(a0 + (a1 - a0) * j / seg)
                row.append(s.bm.verts.new((cxy[0] + r * math.sin(a), cxy[1] - r * math.cos(a) * sy, z)))
            rows.append(row)
        for i in range(rings):
            for j in range(seg):
                f = s.bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
                f.smooth = True

    def strip(s, pts, widths, side):
        L = [s.bm.verts.new(p - side * w) for p, w in zip(pts, widths)]
        R_ = [s.bm.verts.new(p + side * w) for p, w in zip(pts, widths)]
        for i in range(len(pts) - 1):
            f = s.bm.faces.new((L[i], R_[i], R_[i + 1], L[i + 1]))
            f.smooth = True

    def poly(s, pts, uvs=None):
        vs = [s.bm.verts.new(Vector(p)) for p in pts]
        f = s.bm.faces.new(vs)
        if uvs:
            uvl = s.bm.loops.layers.uv.verify()
            for lp, uv in zip(f.loops, uvs):
                lp[uvl].uv = uv

    def obj(s, name, mat, collection):
        me = bpy.data.meshes.new(name)
        s.bm.to_mesh(me)
        s.bm.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        collection.objects.link(o)
        return o


# ================================================================ ANDY
MW = arm.matrix_world.copy()
BN = lambda n: "mixamorig:" + n


def bh(n):
    return MW @ arm.data.bones[BN(n)].head_local


def has(n):
    return BN(n) in arm.data.bones


def battach(o, n):
    b = arm.data.bones[BN(n)]
    pw = MW @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    o.parent, o.parent_type, o.parent_bone = arm, 'BONE', b.name
    o.matrix_parent_inverse = pw.inverted()


parts = {}


def P(bone, mat):
    return parts.setdefault((bone, mat), MB())


def axis_rot(p0, p1):
    return (Vector(p1) - Vector(p0)).to_track_quat('Z', 'Y').to_matrix().to_4x4()


hy = bh("Head").y
HC = Vector((0, hy - 0.005, 1.525))           # centrul capului
cyb = -0.012                                    # axa trunchiului (y)

# --- cap
P("Head", "brass").ball(HC, 0.105, scale=(1, 0.98, 1.12), seg=32)
P("Head", "brass_dark").torus((0, HC.y, 1.455), 0.083, 0.006)
for sx in (1, -1):
    e = Vector((sx * 0.043, HC.y - 0.088, 1.548))
    P("Head", "glow").ball(e, 0.021, seg=16)
    P("Head", "gold").torus(e + Vector((0, -0.011, 0)), 0.024, 0.0055, rot=RX90, seg=24)
    P("Head", "brass_dark").cyl((sx * 0.098, HC.y, 1.525), (sx * 0.125, HC.y, 1.525), 0.034, 0.03)
    P("Head", "gold").ball((sx * 0.127, HC.y, 1.525), 0.012, seg=12)
P("Head", "ink").torus((0, HC.y - 0.093, 1.505), 0.042, 0.0045, rot=RX90, seg=20, rseg=6,
                       a0=rad(205), a1=rad(335))
# --- palarie
HB = Vector((0.0, HC.y + 0.012, 1.615))
RH = Matrix.Rotation(rad(-9), 4, 'Y') @ Matrix.Rotation(rad(-12), 4, 'X')
HH = 0.24
apex = HB + RH @ Vector((0, 0, HH))
P("Head", "hat").cyl(HB, apex, 0.080, 0.004, seg=32)
P("Head", "gold").torus(HB + RH @ Vector((0, 0, 0.012)), 0.080, 0.010, rot=RH)
P("Head", "gold").ball(apex, 0.012, seg=12)
for ang, hf, sz in ((0, .25, 1), (70, .5, .8), (-60, .45, .9), (25, .68, .7), (140, .3, .9), (-130, .35, .8), (-15, .82, .55)):
    a = rad(ang)
    rr = 0.080 * (1 - hf) + 0.004 * hf
    p = Vector((rr * math.sin(a), -rr * math.cos(a), hf * HH))
    n = Vector((math.sin(a) * HH, -math.cos(a) * HH, 0.076)).normalized()
    rot = (RH @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    P("Head", "gold").star(HB + RH @ (p + n * 0.002), 0.017 * sz, 0.007 * sz, 0.003,
                           rot.to_3x3().to_4x4())
fp, fw = [], []
for i in range(14):
    t = i / 13
    fp.append(HB + RH @ Vector((0.06 + 0.07 * t + 0.04 * t * t, 0.045 + 0.03 * t, 0.02 + 0.17 * t - 0.03 * t * t)))
    fw.append(0.004 + 0.022 * math.sin(math.pi * min(1.0, t * 1.08)))
side = (fp[-1] - fp[0]).cross(Vector((0, 1, 0))).normalized()
P("Head", "feather").strip(fp, fw, side)
P("Head", "ink").strip(fp, [0.0018] * len(fp), side)
# --- gat
nk = bh("Neck")
P("Neck", "brass_dark").cyl((0, nk.y, 1.33), (0, nk.y, 1.43), 0.032)
for z in (1.365, 1.40):
    P("Neck", "brass").torus((0, nk.y, z), 0.033, 0.006)
# --- trunchi (vesta albastra, talie, bazin)
P("Spine2", "vest").cyl((0, cyb, 1.149), (0, cyb, 1.315), 0.122, 0.138, sy=0.78, seg=32)
P("Spine1", "vest").cyl((0, cyb, 0.975), (0, cyb, 1.149), 0.110, 0.122, sy=0.78, seg=32)
P("Spine2", "brass").ball((0, cyb, 1.315), 0.138, scale=(1, 0.78, 0.3), seg=32)
P("Spine2", "gold").torus((0, cyb, 1.338), 0.045, 0.009)
for z in (1.00, 1.04, 1.08):
    P("Spine1", "gold").ball((0, cyb - 0.093, z), 0.009, seg=10)
P("Spine", "brass_dark").cyl((0, cyb, 0.80), (0, cyb, 0.985), 0.075, 0.085, sy=0.85)
for z in (0.86, 0.93):
    P("Spine", "brass").torus((0, cyb, z), 0.082, 0.008, scale=(1, 0.88, 1))
P("Hips", "brass").ball((0, cyb, 0.745), 0.12, scale=(1, 0.75, 0.6), seg=28)
# --- frac (deschis in fata, cu poale lungi)
P("Spine2", "coat").shell(1.149, 1.325, 0.146, 0.153, 0.8, 62, 298, (0, cyb))
P("Spine2", "coat").shell(1.32, 1.385, 0.153, 0.085, 0.8, 75, 285, (0, cyb), rings=1)
P("Spine1", "coat").shell(0.985, 1.149, 0.136, 0.146, 0.8, 58, 302, (0, cyb))
P("Spine", "coat").shell(0.80, 0.985, 0.132, 0.136, 0.8, 52, 308, (0, cyb))
P("Hips", "coat").shell(0.70, 0.80, 0.142, 0.132, 0.8, 50, 310, (0, cyb), rings=1)
P("Hips", "coat").shell(0.34, 0.70, 0.18, 0.142, 0.8, 55, 177, (0, cyb), rings=4)
P("Hips", "coat").shell(0.34, 0.70, 0.18, 0.142, 0.8, 183, 305, (0, cyb), rings=4)
# --- ceasul de pe piept
CC = Vector((0, cyb - 0.124, 1.215))
fwd = Vector((0, -1, 0))
P("Spine2", "gold").cyl(CC - fwd * 0.012, CC + fwd * 0.008, 0.088, seg=40)
P("Spine2", "gold").torus(CC + fwd * 0.008, 0.085, 0.008, rot=RX90, seg=40)
P("Spine2", "clockface").cyl(CC + fwd * 0.006, CC + fwd * 0.0095, 0.078, seg=40, smooth=False)
for k in range(12):
    a = rad(k * 30)
    L = 0.016 if k % 3 == 0 else 0.009
    rr = 0.068 - L / 2
    P("Spine2", "ink").box(CC + Vector((rr * math.sin(a), -0.0102, rr * math.cos(a))), (0.005, 0.002, L),
                           rot=Matrix.Rotation(a, 4, 'Y'))
for a_deg, L, w, dy in ((300, 0.040, 0.007, 0.011), (60, 0.058, 0.005, 0.0125)):
    a = rad(a_deg)
    P("Spine2", "ink").box(CC + Vector((L / 2 * math.sin(a), -dy, L / 2 * math.cos(a))), (w, 0.0015, L),
                           rot=Matrix.Rotation(a, 4, 'Y'))
P("Spine2", "gold").ball(CC + fwd * 0.013, 0.006, seg=10)
P("Spine2", "ink").torus(CC + Vector((0, -0.0105, -0.036)), 0.014, 0.0015, rot=RX90, seg=24, rseg=4)
P("Spine2", "gold").cyl(CC + Vector((0, 0, 0.086)), CC + Vector((0, 0, 0.104)), 0.012)
P("Spine2", "gold").torus(CC + Vector((0, 0, 0.118)), 0.016, 0.004, rot=RX90, seg=20)
# --- brate si maini
for sd in ("Left", "Right"):
    sh, el, wr = bh(sd + "Arm"), bh(sd + "ForeArm"), bh(sd + "Hand")
    P(sd + "Arm", "brass").ball(sh, 0.052)
    P(sd + "Arm", "brass").cyl(sh, el, 0.036, 0.031)
    for t in (0.3, 0.85):
        P(sd + "Arm", "brass_dark").torus(sh.lerp(el, t), 0.036, 0.006, rot=axis_rot(sh, el))
    P(sd + "ForeArm", "brass_dark").ball(el, 0.036)
    P(sd + "ForeArm", "brass").cyl(el, wr, 0.031, 0.024)
    P(sd + "ForeArm", "gold").torus(el.lerp(wr, 0.86), 0.028, 0.007, rot=axis_rot(el, wr))
    P(sd + "Hand", "brass_dark").ball(wr, 0.024)
    hb = arm.data.bones[BN(sd + "Hand")]
    R3 = MW.to_3x3() @ hb.matrix_local.to_3x3()
    ax = [R3.col[i].normalized() for i in range(3)]
    thin, wide = (ax[2], ax[0]) if abs(ax[2].z) > abs(ax[0].z) else (ax[0], ax[2])
    f1 = [bh(f"{sd}Hand{f}1") for f in ("Index", "Middle", "Ring", "Pinky") if has(f"{sd}Hand{f}1")]
    fm = sum(f1, Vector()) / len(f1)
    Rm = Matrix((wide, ax[1], thin)).transposed().to_4x4()
    P(sd + "Hand", "brass").box((wr + fm) / 2, ((f1[0] - f1[-1]).length + 0.022, (fm - wr).length * 1.05, 0.026), rot=Rm)
    for f in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        for i in (1, 2, 3):
            n, n2 = f"{sd}Hand{f}{i}", f"{sd}Hand{f}{i + 1}"
            if not (has(n) and has(n2)):
                continue
            p0, p1 = bh(n), bh(n2)
            P(n, "brass").cyl(p0, p1, 0.0085, 0.0075, seg=10)
            P(n, "brass_dark").ball(p0, 0.0095, seg=10)
            if i == 3:
                P(n, "brass").ball(p1, 0.0075, seg=10)
# --- picioare
for sd in ("Left", "Right"):
    hp, kn, an, te = bh(sd + "UpLeg"), bh(sd + "Leg"), bh(sd + "Foot"), bh(sd + "Toe_End")
    P(sd + "UpLeg", "brass_dark").ball(hp, 0.05)
    P(sd + "UpLeg", "brass").cyl(hp, kn, 0.045, 0.036)
    P(sd + "UpLeg", "brass_dark").torus(hp.lerp(kn, 0.8), 0.039, 0.007, rot=axis_rot(hp, kn))
    P(sd + "Leg", "brass_dark").ball(kn, 0.042)
    P(sd + "Leg", "brass").cyl(kn, an, 0.036, 0.028)
    P(sd + "Leg", "gold").torus(kn.lerp(an, 0.85), 0.032, 0.007, rot=axis_rot(kn, an))
    P(sd + "Foot", "brass_dark").ball(an, 0.03)
    heel = Vector((an.x, an.y + 0.05, 0.04))
    tip = Vector((te.x, te.y + 0.04, 0.035))
    d = tip - heel
    P(sd + "Foot", "brass").ball((heel + tip) / 2, 0.5, scale=(0.095, d.length + 0.02, 0.075),
                                 rot=d.to_track_quat('Y', 'Z').to_matrix().to_4x4())

for (bone, mat), mb in parts.items():
    o = mb.obj(f"Andy_{bone}_{mat}", M[mat], C_ANDY)
    battach(o, bone)
    if mat in ("coat", "feather"):
        sm = o.modifiers.new("grosime", 'SOLIDIFY')
        sm.thickness = 0.007
        sm.offset = 0

# --- poza "prezinta vagonul": idle + bratul stang deschis spre vagon


def rot_arm_space(name, axis_arm, deg):
    pb = arm.pose.bones[BN(name)]
    Mx = pb.matrix.copy()
    h = Mx.translation.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(rad(deg), 4, axis_arm.normalized()) @ Matrix.Translation(-h) @ Mx
    bpy.context.view_layer.update()


def rotw(name, axis, deg):
    rot_arm_space(name, MW.to_3x3().inverted() @ Vector(axis), deg)


def rotb(name, deg):
    rot_arm_space(name, arm.pose.bones[BN(name)].vector.copy(), deg)


GESTURE = [("w", "LeftArm", (0, 1, 0), -42), ("w", "LeftArm", (0, 0, 1), -8),
           ("w", "LeftForeArm", (0, 1, 0), -50), ("w", "LeftForeArm", (0, 0, 1), -10),
           ("b", "LeftHand", None, -70),
           ("w", "RightArm", (0, 1, 0), 6),
           ("w", "Head", (0, 0, 1), 8), ("w", "Head", (0, 1, 0), 5)]

idle = bpy.data.actions.get("mx_idle")
if idle:
    arm.animation_data_create()
    arm.animation_data.action = idle
    sc.frame_set(40)
    arm.animation_data.action = None
    bpy.context.view_layer.update()
for kind, n, axv, deg in GESTURE:
    if not has(n):
        continue
    if kind == "w":
        rotw(n, axv, deg)
    else:
        rotb(n, deg)
for pb in arm.pose.bones:
    pb.keyframe_insert("location", frame=1)
    pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == 'QUATERNION' else "rotation_euler", frame=1)
    pb.keyframe_insert("scale", frame=1)
act = arm.animation_data.action
act.name = "andy_prezinta"
act.use_fake_user = True

arm.location = (0.35, -2.2, 0.0)
arm.rotation_euler = (math.pi / 2, 0, rad(14))

# ================================================================ PICTURA PANOURI


def wc_noise(h, w, seed):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = np.zeros((h, w), np.float32)
    for _ in range(6):
        fx, fy, ph = rng.uniform(0.004, 0.03), rng.uniform(0.004, 0.03), rng.uniform(0, 6.28)
        n += np.sin(xx * fx + np.sin(yy * fy * 1.3 + ph) * 2.0 + ph) * rng.uniform(0.3, 1.0)
    return n / np.abs(n).max()


def stamp(img, x, y, r, col):
    h, w, _ = img.shape
    x0, x1, y0, y1 = max(0, int(x - r - 1)), min(w, int(x + r + 2)), max(0, int(y - r - 1)), min(h, int(y + r + 2))
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    m = (xx - x) ** 2 + (yy - y) ** 2 <= r * r
    img[y0:y1, x0:x1][m] = col


def scroll(img, cx, cy, size, th0, w, col, dirn=1, turns=1.6):
    col = np.array(col, np.float32)
    dark = col * 0.55
    c1 = np.array([cx, cy], float)
    u = np.array([math.cos(th0), math.sin(th0)])
    c2 = c1 + 2 * size * u
    n = int(6 * size * turns / max(1.0, w * 0.45)) + 12
    for pas, (cc, colr, extra) in enumerate(((None, dark, 1.6), (None, col, 0.0))):
        for center, t0 in ((c1, th0), (c2, th0 + math.pi)):
            for i in range(n):
                t = i / (n - 1)
                a = t0 + dirn * t * turns * 2 * math.pi
                rr = size * (1 - 0.85 * t)
                stamp(img, center[0] + rr * math.cos(a), center[1] + rr * math.sin(a),
                      w * (1 - 0.65 * t) + extra, colr)
        stamp(img, *(c1 + size * u), w + extra, colr)


def star_fill(img, cx, cy, R, rin, cols, rot=0.0, ow=4, outline=(0.28, 0.17, 0.10), facet=0.78):
    h, w, _ = img.shape
    sec = math.pi / 5
    for RR, rr, kind in ((R + ow, rin + ow * 0.6, "o"), (R, rin, "f")):
        pad = RR + 2
        x0, x1, y0, y1 = max(0, int(cx - pad)), min(w, int(cx + pad)), max(0, int(cy - pad)), min(h, int(cy + pad))
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = xx - cx, yy - cy
        rho = np.hypot(dx, dy)
        th = (np.arctan2(dx, dy) - rot) % (2 * math.pi)
        k = np.floor(th / sec).astype(int)
        phi = th - k * sec
        phi = np.where(k % 2 == 1, sec - phi, phi)
        edge = RR * rr * math.sin(sec) / (rr * math.sin(sec) * np.cos(phi) - (rr * math.cos(sec) - RR) * np.sin(phi))
        inside = rho <= edge
        sub = img[y0:y1, x0:x1]
        if kind == "o":
            sub[inside] = outline
        else:
            pal = np.array(cols, np.float32)
            colr = pal[((k + 1) // 2) % len(pal)]
            shade = np.where(k % 2 == 0, 1.0, facet)[..., None]
            sub[inside] = (colr * shade)[inside]


def frame_band(img, m, bw, col, outline=(0.32, 0.19, 0.10)):
    h, w, _ = img.shape
    for inset, width, c in ((m - 3, bw + 6, outline), (m, bw, col)):
        img[inset:inset + width, inset:w - inset] = c
        img[h - inset - width:h - inset, inset:w - inset] = c
        img[inset:h - inset, inset:inset + width] = c
        img[inset:h - inset, w - inset - width:w - inset] = c


PAL = [(0.80, 0.24, 0.20), (0.92, 0.74, 0.26), (0.30, 0.58, 0.62), (0.30, 0.45, 0.74), (0.40, 0.62, 0.38), (0.88, 0.50, 0.28)]
GOLD = (0.90, 0.72, 0.30)


def to_image(name, arr):
    h, w, _ = arr.shape
    im = bpy.data.images.new(name, w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(arr, 0, 1)
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im


def paint_side(seed=7):
    rng = random.Random(seed)
    h, w = 1024, 2048
    img = np.empty((h, w, 3), np.float32)
    img[:] = (0.80, 0.87, 0.80)
    img *= (1 + 0.06 * wc_noise(h, w, seed))[..., None]
    img[:48, :] *= 0.9; img[-48:, :] *= 0.9; img[:, :48] *= 0.9; img[:, -48:] *= 0.9
    frame_band(img, 40, 16, GOLD)
    # volute
    placed = []
    for _ in range(400):
        if len(placed) >= 22:
            break
        x, y = rng.uniform(140, w - 140), rng.uniform(120, h - 120)
        if math.hypot(x - w / 2, (y - h / 2) * 1.2) < 330 or any(math.hypot(x - a, y - b) < 170 for a, b in placed):
            continue
        placed.append((x, y))
        scroll(img, x, y, rng.uniform(22, 38), rng.uniform(0, 6.28), rng.uniform(4, 6),
               rng.choice([PAL[2], PAL[2], PAL[3], PAL[0], GOLD]), dirn=rng.choice((1, -1)))
    for cx, cy, d in ((90, 90, 1), (w - 90, 90, -1), (90, h - 90, -1), (w - 90, h - 90, 1)):
        scroll(img, cx, cy, 26, math.atan2(h / 2 - cy, w / 2 - cx), 5, GOLD, dirn=d, turns=1.3)
    # stele
    star_fill(img, w / 2, h / 2, 250, 105, [PAL[0], PAL[4], PAL[3], PAL[1], PAL[2]], ow=6)
    stars = []
    for _ in range(600):
        if len(stars) >= 15:
            break
        R = rng.uniform(42, 92)
        x, y = rng.uniform(110 + R, w - 110 - R), rng.uniform(100 + R, h - 100 - R)
        if math.hypot(x - w / 2, y - h / 2) < 300 + R or any(math.hypot(x - a, y - b) < R + r2 + 40 for a, b, r2 in stars):
            continue
        stars.append((x, y, R))
        c = rng.choice(PAL)
        star_fill(img, x, y, R, R * 0.42, [c], rot=rng.uniform(-0.3, 0.3))
    return img


def paint_front(seed=11):
    rng = random.Random(seed)
    h, w = 1088, 1024
    img = np.empty((h, w, 3), np.float32)
    img[:] = (0.78, 0.86, 0.82)
    img *= (1 + 0.06 * wc_noise(h, w, seed))[..., None]
    frame_band(img, 28, 12, GOLD)
    for side in (0, 1):
        x = 150 if side == 0 else w - 150
        for i, y in enumerate(range(130, 800, 120)):
            scroll(img, x + (20 if i % 2 else -20), y, 30, math.pi / 2 if i % 2 else -math.pi / 2, 5,
                   PAL[2] if i % 2 else PAL[0], dirn=1 if side else -1)
    for x, y, R, c in ((w / 2, 960, 70, PAL[1]), (w / 2 - 230, 900, 40, PAL[0]), (w / 2 + 230, 900, 40, PAL[3]),
                       (130, 900, 45, PAL[4]), (w - 130, 900, 45, PAL[1])):
        star_fill(img, x, y, R, R * 0.42, [c])
    return img


IMG_SIDE = to_image("vagon_lateral", paint_side())
IMG_FRONT = to_image("vagon_fata", paint_front())

M.update({
    "w_red": toon("VagonRosu", (0.68, 0.29, 0.18)),
    "w_trim": toon("VagonAuriu", (0.88, 0.68, 0.30), spec=0.2),
    "w_side": toon("VagonPictura", img=IMG_SIDE, wnoise=0.04),
    "w_front": toon("VagonFata", img=IMG_FRONT, wnoise=0.04),
    "roof": toon("Acoperis", (0.47, 0.50, 0.53)),
    "roof_trim": toon("AcoperisBorder", (0.38, 0.55, 0.55)),
    "wood": toon("LemnRoti", (0.76, 0.50, 0.25)),
    "iron": toon("Fier", (0.27, 0.23, 0.20)),
    "dark": toon("Interior", (0.13, 0.09, 0.07), wnoise=0),
    "door": toon("Usa", (0.80, 0.47, 0.27)),
    "door_frame": toon("TocUsa", (0.48, 0.63, 0.50)),
})

# ================================================================ VAGON (local: lungime pe X, fata/usa la -X)
L, W, Z0, Z1 = 3.0, 1.7, 0.95, 2.30
OVH, SAG = 0.13, 0.45
CH = W + 2 * OVH
RR = (CH * CH / 4 + SAG * SAG) / (2 * SAG)
ZC = Z1 + SAG - RR
zarc = lambda y: ZC + math.sqrt(RR * RR - y * y)
ZW = zarc(W / 2)

vp = {}


def V(mat):
    return vp.setdefault(mat, MB())


V("w_red").box((0, 0, (Z0 + ZW) / 2), (L, W, ZW - Z0))
x0, x1, zt = -L / 2 + 0.10, L / 2 - 0.10, Z1 - 0.06
for sgn in (-1, 1):
    y = sgn * (W / 2 + 0.006)
    if sgn < 0:
        V("w_side").poly([(x0, y, Z0 + 0.08), (x1, y, Z0 + 0.08), (x1, y, zt), (x0, y, zt)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    else:
        V("w_side").poly([(x1, y, Z0 + 0.08), (x0, y, Z0 + 0.08), (x0, y, zt), (x1, y, zt)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for xx in (-L / 2, L / 2):
        V("w_trim").box((xx, sgn * W / 2, (Z0 + ZW) / 2), (0.09, 0.09, ZW - Z0 + 0.02))
    V("w_trim").box((0, sgn * (W / 2 + 0.01), Z1 - 0.03), (L, 0.04, 0.05))
    V("w_red").box((0, sgn * (W / 2 + 0.01), Z0 + 0.04), (L + 0.04, 0.05, 0.09))
# pereti de capat (fata cu usa, spate)
NA = 16
for end in (-1, 1):
    x = end * (L / 2 + 0.006)
    ys = [-W / 2 + W * i / NA for i in range(NA + 1)]
    top = ZW + SAG
    if end < 0:     # fata: u creste spre -Y
        pts = [(x, W / 2, Z0), (x, -W / 2, Z0)] + [(x, y, zarc(y)) for y in ys]
        uv = lambda y, z: ((W / 2 - y) / W, (z - Z0) / (top - Z0))
    else:
        pts = [(x, -W / 2, Z0), (x, W / 2, Z0)] + [(x, y, zarc(y)) for y in reversed(ys)]
        uv = lambda y, z: ((y + W / 2) / W, (z - Z0) / (top - Z0))
    V("w_front").poly(pts, [uv(p[1], p[2]) for p in pts])
# acoperis arcuit
rb = V("roof").bm
alpha = math.asin((CH / 2) / RR)
NR = 24
rows = []
for xx in (-L / 2 - 0.16, L / 2 + 0.16):
    rows.append([rb.verts.new((xx, RR * math.sin(-alpha + 2 * alpha * i / NR), ZC + RR * math.cos(-alpha + 2 * alpha * i / NR) + 0.025))
                 for i in range(NR + 1)])
for i in range(NR):
    f = rb.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
    f.smooth = True
for xx in (-L / 2 - 0.16, L / 2 + 0.16):
    for sgn in (-1, 1):
        pass
V("roof_trim").box((-L / 2 - 0.16, 0, Z1 + 0.06), (0.04, CH, 0.06))
V("roof_trim").box((L / 2 + 0.16, 0, Z1 + 0.06), (0.04, CH, 0.06))
# lucarna + ferestre
ztop = Z1 + SAG + 0.03
V("w_red").box((0, 0, ztop + 0.08), (L - 0.7, 0.7, 0.24))
V("roof").box((0, 0, ztop + 0.22), (L - 0.55, 0.84, 0.05))
for sgn in (-1, 1):
    for i in range(5):
        V("dark").box((-L / 2 + 0.6 + i * 0.45, sgn * 0.352, ztop + 0.09), (0.26, 0.01, 0.11))
        V("w_trim").box((-L / 2 + 0.6 + i * 0.45, sgn * 0.356, ztop + 0.09), (0.30, 0.006, 0.15))
# cos de fum
cxr, cyr = L / 2 - 0.55, 0.42
zr = zarc(cyr)
V("iron").cyl((cxr, cyr, zr - 0.05), (cxr, cyr, zr + 0.55), 0.055)
V("iron").cyl((cxr, cyr, zr + 0.55), (cxr, cyr, zr + 0.64), 0.10, 0.03)
V("iron").torus((cxr, cyr, zr + 0.2), 0.058, 0.01)
# usa (deschisa)
DW, DZ0, DZ1 = 0.72, Z0 + 0.06, Z1 + 0.02
xf = -L / 2 - 0.012
V("dark").box((xf, 0, (DZ0 + DZ1) / 2), (0.01, DW, DZ1 - DZ0))
for yy in (-DW / 2 - 0.035, DW / 2 + 0.035):
    V("door_frame").box((xf - 0.01, yy, (DZ0 + DZ1) / 2), (0.05, 0.07, DZ1 - DZ0 + 0.07))
V("door_frame").box((xf - 0.01, 0, DZ1 + 0.035), (0.05, DW + 0.14, 0.07))
V("door_frame").ball((xf - 0.03, 0, DZ1 + 0.16), 0.07, scale=(0.4, 1.6, 1))
hinge = Vector((xf - 0.02, DW / 2, 0))
dang = rad(100)
ddir = Vector((-math.sin(dang), -math.cos(dang), 0))
dc = hinge + ddir * DW / 2
drot = Matrix.Rotation(math.atan2(ddir.y, ddir.x), 4, 'Z')
V("door").box((dc.x, dc.y, (DZ0 + DZ1) / 2), (DW, 0.04, DZ1 - DZ0), rot=drot)
for zz in (DZ0 + 0.35, DZ0 + 0.95):
    V("door_frame").box(Vector((dc.x, dc.y, zz)) + drot.to_3x3() @ Vector((0, -0.025, 0)), (DW - 0.18, 0.012, 0.42), rot=drot)
V("w_trim").ball(hinge + ddir * (DW - 0.08) + drot.to_3x3() @ Vector((0, -0.035, 0)) + Vector((0, 0, Z0 + 0.6)), 0.022, seg=12)
# treapta / platforma fata
V("wood").box((-L / 2 - 0.22, 0, Z0 - 0.03), (0.42, W - 0.1, 0.05))
for sgn in (-1, 1):
    V("iron").cyl((-L / 2 - 0.40, sgn * 0.7, Z0 - 0.05), (-L / 2, sgn * 0.7, Z0 - 0.35), 0.015)
# sasiu, osii, roti
for sgn in (-1, 1):
    V("iron").box((0, sgn * 0.5, Z0 - 0.09), (L - 0.2, 0.12, 0.14))
WHEELS = ((-0.92, 0.50), (0.92, 0.62))
for wx, wr in WHEELS:
    yw = W / 2 + 0.13
    V("iron").cyl((wx, -yw - 0.1, wr), (wx, yw + 0.1, wr), 0.04)
    V("iron").box((wx, 0, (wr + Z0 - 0.16) / 2), (0.14, 0.9, Z0 - 0.16 - wr + 0.08))
    for sgn in (-1, 1):
        y = sgn * yw
        RY = Matrix.Rotation(math.pi / 2, 4, 'X')
        c = Vector((wx, y, wr))
        V("wood").torus(c, wr - 0.035, 0.035, rot=RY, seg=48, rseg=8, scale=(1, 1, 1.3))
        V("iron").torus(c, wr - 0.004, 0.018, rot=RY, seg=48, rseg=6, scale=(1, 1, 1.6))
        V("wood").cyl(c + Vector((0, -0.09, 0)), c + Vector((0, 0.09, 0)), 0.085, seg=20)
        V("iron").cyl(c + Vector((0, sgn * 0.09, 0)), c + Vector((0, sgn * 0.12, 0)), 0.05, 0.035, seg=16)
        for k in range(12):
            a = 2 * math.pi * k / 12
            dvec = Vector((math.cos(a), 0, math.sin(a)))
            V("wood").cyl(c + dvec * 0.07, c + dvec * (wr - 0.05), 0.022, 0.015, seg=8)
# cutia de sub vagon
V("w_red").box((0.15, -W / 2 + 0.25, Z0 - 0.24), (0.75, 0.42, 0.30))
V("w_trim").box((0.15, -W / 2 + 0.035, Z0 - 0.24), (0.62, 0.01, 0.2))
V("w_red").star((0.15, -W / 2 + 0.025, Z0 - 0.24), 0.07, 0.03, 0.012, RX90)
# protapuri (oistile) pe iarba
for sgn in (-1, 1):
    a0 = Vector((-L / 2 + 0.2, sgn * 0.42, Z0 - 0.12))
    a1 = Vector((-L / 2 - 2.5, sgn * 0.55, 0.05))
    V("wood").cyl(a0, a1, 0.038, 0.03, seg=12)
V("wood").cyl((-L / 2 - 1.6, -0.52, 0.36), (-L / 2 - 1.6, 0.52, 0.36), 0.025, seg=10)

E_VAGON = bpy.data.objects.new("Vagon", None)
C_VAGON.objects.link(E_VAGON)
for mat, mb in vp.items():
    o = mb.obj(f"Vagon_{mat}", M[mat], C_VAGON)
    o.parent = E_VAGON
    if mat == "roof":
        s = o.modifiers.new("grosime", 'SOLIDIFY')
        s.thickness, s.offset = 0.05, 0
E_VAGON.location = (2.25, 1.55, 0)
E_VAGON.rotation_euler = (0, 0, rad(22))

# ================================================================ DECOR
M.update({
    "ground": toon("Pajiste", pair=((0.60, 0.68, 0.34), (0.82, 0.78, 0.46)), pair_scale=0.35),
    "grass": toon("Iarba", pair=((0.48, 0.62, 0.28), (0.74, 0.76, 0.36)), pair_scale=0.9, wnoise=0),
    "leaf": toon("Frunzis", pair=((0.52, 0.64, 0.30), (0.74, 0.76, 0.38)), pair_scale=0.6),
    "trunk": toon("Trunchi", (0.56, 0.46, 0.36)),
    "tent": toon("Cort", (0.94, 0.88, 0.74)),
    "flag": toon("Steag", (0.82, 0.30, 0.22)),
    "hill": toon("Deal", pair=((0.80, 0.80, 0.55), (0.86, 0.82, 0.60)), pair_scale=0.05),
    "hill_far": toon("DealDeparte", (0.82, 0.83, 0.68)),
})

g = MB()
g.box((0, 40, -0.05), (200, 200, 0.1))
g.obj("Pamant", M["ground"], C_DECOR)

# iarba: smocuri de fire (fara contur)
rng = np.random.default_rng(3)
verts, faces = [], []
NT = 4500
cx = rng.uniform(-4.5, 8.0, NT)
cy = rng.uniform(-4.5, 9.0, NT)
for tx, ty in zip(cx, cy):
    nb = rng.integers(5, 12)
    hscale = rng.uniform(0.6, 1.4)
    for _ in range(nb):
        x, y = tx + rng.normal(0, 0.05), ty + rng.normal(0, 0.05)
        ph = rng.uniform(0, math.pi)
        hw = 0.007
        ht = rng.uniform(0.05, 0.15) * hscale
        lx, ly = rng.normal(0, 0.03), rng.normal(0, 0.03)
        b = len(verts)
        verts += [(x - hw * math.cos(ph), y - hw * math.sin(ph), 0), (x + hw * math.cos(ph), y + hw * math.sin(ph), 0),
                  (x + lx, y + ly, ht)]
        faces.append((b, b + 1, b + 2))
me = bpy.data.meshes.new("Iarba")
me.from_pydata(verts, [], faces)
me.materials.append(M["grass"])
o = bpy.data.objects.new("Iarba", me)
C_NOLINES.objects.link(o)


def tree(name, base, height, trunk_r, canopy, seed):
    rnd = random.Random(seed)
    t, lf = MB(), MB()
    p = Vector(base)
    pts = [p.copy()]
    for i in range(4):
        p = p + Vector((rnd.uniform(-0.25, 0.25) * trunk_r * 2, rnd.uniform(-0.2, 0.2) * trunk_r * 2, height / 4))
        pts.append(p.copy())
    for i in range(4):
        r0 = trunk_r * (1 - 0.18 * i) * (1.35 if i == 0 else 1)
        t.cyl(pts[i], pts[i + 1], r0, trunk_r * (1 - 0.18 * (i + 1)), seg=28)
    t.ball(pts[0] + Vector((0, 0, 0.1)), trunk_r * 1.5, scale=(1, 1, 0.4), seg=14)
    top = pts[-1]
    for i in range(5):
        a = rnd.uniform(0, 6.28)
        q0 = pts[2 + i % 2]
        q1 = q0 + Vector((math.cos(a) * canopy * 0.7, math.sin(a) * canopy * 0.5, rnd.uniform(0.5, 1.2) * canopy * 0.5))
        t.cyl(q0, q1, trunk_r * 0.35, trunk_r * 0.12, seg=8)
    for i in range(11):
        a = rnd.uniform(0, 6.28)
        rr = rnd.uniform(0.2, 0.9) * canopy
        c = top + Vector((math.cos(a) * rr, math.sin(a) * rr * 0.7, rnd.uniform(-0.3, 0.5) * canopy))
        lf.blob(c, canopy * rnd.uniform(0.45, 0.7), rough=0.22, seed=seed + i)
    t.obj(name + "_trunchi", M["trunk"], C_DECOR)
    lf.obj(name + "_frunze", M["leaf"], C_DECOR)


tree("CopacMare", (5.6, 3.4, 0), 3.6, 0.42, 2.3, 1)
tree("CopacStanga", (-4.6, 10.5, 0), 2.6, 0.22, 1.5, 2)
tree("CopacDeparte1", (-13, 26, 0), 3.0, 0.25, 1.9, 3)
tree("CopacDeparte2", (9, 22, 0), 2.6, 0.22, 1.6, 4)
bush = MB()
for i, (x, y, r) in enumerate(((3.6, 7.5, 0.7), (4.4, 8.0, 0.9), (-2.8, 12, 0.6), (7.5, 9, 0.8), (-6.8, 13.5, 0.7))):
    bush.blob((x, y, r * 0.5), r, rough=0.3, seed=20 + i)
bush.obj("Tufisuri", M["leaf"], C_DECOR)

tent, flag = MB(), MB()
for x, y, r in ((-8.8, 17.0, 1.6), (-5.9, 19.5, 1.9), (-11.6, 21.0, 1.4)):
    hw = r * 0.75
    tent.cyl((x, y, 0), (x, y, hw), r, seg=28)
    apex_z = hw + r * 1.15
    tent.cyl((x, y, hw), (x, y, apex_z), r * 1.05, 0.03, seg=28)
    flag.cyl((x, y, apex_z - 0.05), (x, y, apex_z + 0.6), 0.02, seg=6)
    flag.poly([(x, y, apex_z + 0.6), (x + 0.45, y, apex_z + 0.5), (x, y, apex_z + 0.4)])
tent.obj("Corturi", M["tent"], C_DECOR)
flag.obj("Steaguri", M["flag"], C_DECOR)

hills = MB()
for c, sc_ in (((-30, 55, -5), (38, 14, 9)), ((22, 62, -7), (40, 16, 11)), ((-5, 70, -9), (30, 12, 12))):
    hills.ball(c, 1, scale=sc_, seg=40)
hills.obj("Dealuri", M["hill"], C_DECOR)
far = MB()
for c, sc_ in (((-50, 110, -12), (70, 20, 19)), ((40, 120, -12), (80, 22, 20))):
    far.ball(c, 1, scale=sc_, seg=40)
far.obj("DealuriDeparte", M["hill_far"], C_NOLINES)

# ================================================================ LUMINI, CER, CAMERA, RANDARE
sun_d = bpy.data.lights.new("Soare", 'SUN')
sun_d.energy = 1.0
sun_d.color = (1.0, 0.93, 0.78)
sun_d.angle = rad(4)
sun = bpy.data.objects.new("Soare", sun_d)
sc.collection.objects.link(sun)
sun.rotation_euler = Vector((0.55, 0.65, -0.62)).to_track_quat('-Z', 'Y').to_euler()

world.use_nodes = True
wt = world.node_tree
wt.nodes.clear()
wo = wt.nodes.new("ShaderNodeOutputWorld")
tc = wt.nodes.new("ShaderNodeTexCoord")
sep = wt.nodes.new("ShaderNodeSeparateXYZ")
wt.links.new(tc.outputs["Generated"], sep.inputs[0])
ramp = wt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (1.0, 0.90, 0.64, 1)
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.5, (0.90, 0.90, 0.80, 1)
wt.links.new(sep.outputs["Z"], ramp.inputs[0])
dot = wt.nodes.new("ShaderNodeVectorMath")
dot.operation = 'DOT_PRODUCT'
dot.inputs[1].default_value = Vector((-0.55, 0.75, 0.38)).normalized()
wt.links.new(tc.outputs["Generated"], dot.inputs[0])
pw = wt.nodes.new("ShaderNodeMath")
pw.operation = 'POWER'
pw.use_clamp = True
pw.inputs[1].default_value = 4
wt.links.new(dot.outputs["Value"], pw.inputs[0])
glow = _mix_rgb(wt, pw.outputs[0], (0, 0, 0), (1.0, 0.97, 0.80))
add = wt.nodes.new("ShaderNodeVectorMath")
add.operation = 'ADD'
wt.links.new(ramp.outputs["Color"], add.inputs[0])
wt.links.new(glow, add.inputs[1])
bg_cam = wt.nodes.new("ShaderNodeBackground")
wt.links.new(add.outputs[0], bg_cam.inputs["Color"])
bg_amb = wt.nodes.new("ShaderNodeBackground")
bg_amb.inputs["Color"].default_value = (0.95, 0.92, 0.85, 1)
bg_amb.inputs["Strength"].default_value = 0.35
lp = wt.nodes.new("ShaderNodeLightPath")
mx = wt.nodes.new("ShaderNodeMixShader")
wt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
wt.links.new(bg_amb.outputs[0], mx.inputs[1])
wt.links.new(bg_cam.outputs[0], mx.inputs[2])
wt.links.new(mx.outputs[0], wo.inputs["Surface"])

cam_d = bpy.data.cameras.new("CameraScena")
cam_d.lens = 35
cam = bpy.data.objects.new("CameraScena", cam_d)
sc.collection.objects.link(cam)
cam.location = (1.45, -7.1, 1.0)
cam.rotation_euler = (Vector((1.95, 1.0, 1.18)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam

ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in ids)
sc.eevee.taa_render_samples = 32
sc.render.resolution_x, sc.render.resolution_y = 1920, 1048
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.frame_start, sc.frame_end = 1, 1
sc.frame_set(1)

r = sc.render
r.use_freestyle = True
r.line_thickness_mode = 'ABSOLUTE'
r.line_thickness = 1.25
fs = sc.view_layers[0].freestyle_settings
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Contur")
ls.select_by_collection = True
ls.collection = C_NOLINES
ls.collection_negation = 'EXCLUSIVE'
ls.select_silhouette = ls.select_border = ls.select_crease = True
ls.linestyle.color = (0.24, 0.15, 0.09)
ls.linestyle.alpha = 0.85

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("SAVED", OUT)
if PREVIEW:
    sc.render.resolution_percentage = PCT
    sc.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)
    sc.render.resolution_percentage = 100
    print("PREVIEW", PREVIEW)
