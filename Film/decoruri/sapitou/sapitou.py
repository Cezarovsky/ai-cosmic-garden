"""Șapitoul circului: interiorul cortului mare, cu arena, tribunele, cortina artiștilor
și publicul. Decor pentru scenele 3–6 (foaier, CHURRI_BURRI, apariția, acrobații).

Rulare: blender -b --factory-startup --python sapitou.py -- [test]
  salvează sapitou.blend; cu `test` randează și cele trei planuri de control

Orientare: arena în origine; cortina artiștilor (spre foaier) e la +Y.
Publicul e pictat pe benzi, câte una pe fiecare rând de tribună (vezi public_pictat.py);
ia public_pictat.png dacă există, altfel șablonul public_sablon.png.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(AICI)))  # Film/
from stil.wain import PALETA, pregateste_randarea, toon  # noqa: E402
from unelte.forme import cilindru, cutie, obiect, ovoid, strung, tinteste, triunghi  # noqa: E402

sys.path.insert(0, AICI)
import public_pictat as pp  # noqa: E402
from public_pictat import ADANC_RAND, CORTINA_LATIME, H_RAND, RANDURI, TRIBUNE_R0, UNGHI_CORTINA  # noqa: E402

ARGUMENTE = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TEST = "test" in ARGUMENTE

bpy.ops.wm.read_factory_settings(use_empty=True)
scena = bpy.context.scene

# ---------------------------------------------------------------- dimensiuni (metri)
R_ARENA = 6.5            # arena clasică de circ: 13 m diametru
R_CORT = 17.0
H_PERETE = 5.0           # peretele lateral al cortului
H_VARF = 18.0

P = PALETA
M = {
    "panza": toon("Panza", P["rosu"], dungi=(P["crem"], 32), pete=0.06),
    "rumegus": toon("Rumegus", (0.86, 0.70, 0.45), pete=0.18),
    "podea": toon("Podea", (0.38, 0.25, 0.16), pete=0.12),
    "bordura": toon("Bordura", P["rosu"], pete=0.05),
    "aur": toon("Aur", P["aur"], pete=0.04, luciu=0.4),
    "lemn": toon("LemnTribune", (0.55, 0.36, 0.22), pete=0.12),
    "lemn_deschis": toon("LemnFata", (0.66, 0.46, 0.28), pete=0.10),
    "catifea": toon("Catifea", (0.55, 0.06, 0.10), pete=0.08),
    "stalp": toon("Stalp", P["crem"], dungi=(P["albastru"], 2), pete=0.04),
    "frange": toon("Frange", P["aur"], pete=0.0),
    "fundal": toon("Intuneric", (0.05, 0.04, 0.04), pete=0.0),
    "piele": toon("PieleFiguranti", (0.90, 0.72, 0.58), pete=0.05),
    "negru": toon("Negru", (0.08, 0.07, 0.07), pete=0.0),
    "alb": toon("Alb", (0.96, 0.94, 0.88), pete=0.0),
    "fular_mustata": toon("Mustata", (0.62, 0.58, 0.55), pete=0.0),
    "bec": toon("Bec", (1.0, 0.85, 0.55), emisie=4.0),
}
HAINE = [toon("Haina_" + k, P[k]) for k in
         ("rosu", "smarald", "mustar", "albastru", "violet", "portocaliu", "roz", "crem")]


def colectie(nume):
    c = bpy.data.collections.new(nume)
    scena.collection.children.link(c)
    return c


def in_golul_cortinei(a, rezerva=0.0):
    d = (a - UNGHI_CORTINA + math.pi) % (2 * math.pi) - math.pi
    return abs(d) < CORTINA_LATIME + rezerva


def h_panza(r):
    """Înălțimea pânzei la raza r: curbă lăsată, ca pânza întinsă între stâlpi."""
    t = min(1.0, r / R_CORT)
    return H_PERETE + (H_VARF - H_PERETE) * (1 - t) ** 1.5


C_CORT, C_ARENA, C_TRIB, C_CORTINA, C_PUBLIC, C_LUMINI = (
    colectie(n) for n in ("Cort", "Arena", "Tribune", "Cortina", "Public", "Lumini"))

# ---------------------------------------------------------------- cortul
bm = bmesh.new()
profil = [(0.9, H_VARF)] + [(r, h_panza(r)) for r in (1.5, 3, 5, 7, 9, 11, 13, 15, R_CORT)] + [(R_CORT, 0)]
strung(bm, profil, seg=128)
obiect("Panza", bm, M["panza"], C_CORT)

bm = bmesh.new()  # lanterna din vârf, de unde vine lumina zilei
strung(bm, [(0.9, H_VARF), (0.9, H_VARF + 1.2), (0.0, H_VARF + 1.6)], seg=32)
obiect("Lanterna", bm, M["bec"], C_CORT)

bm = bmesh.new()
for i in range(4):  # patru catarge mari, între arenă și tribune
    a = math.radians(45 + 90 * i)
    baza = Vector((7.4 * math.cos(a), 7.4 * math.sin(a), 0))
    varf = baza + Vector((0, 0, h_panza(7.4) + 0.2))
    cilindru(bm, baza, varf, 0.16, 0.12, seg=16, mat=0)
    for z in (2.5, 6, 9.5):
        cilindru(bm, baza + Vector((0, 0, z)), baza + Vector((0, 0, z + 0.25)), 0.18, seg=16, mat=1)
for i in range(24):  # stâlpii peretelui
    a = 2 * math.pi * i / 24
    p = Vector((R_CORT * 0.995 * math.cos(a), R_CORT * 0.995 * math.sin(a), 0))
    cilindru(bm, p, p + Vector((0, 0, H_PERETE)), 0.07, seg=8, mat=0)
obiect("Catarge", bm, [M["stalp"], M["bordura"]], C_CORT)

# ghirlande de stegulețe, de la vârf spre perete
bm = bmesh.new()
for i in range(16):
    a = 2 * math.pi * (i + 0.5) / 16
    u = Vector((math.cos(a), math.sin(a), 0))
    n_steaguri = 28
    for k in range(n_steaguri):
        t0, t1 = k / n_steaguri, (k + 0.6) / n_steaguri

        def pe_sfoara(t):
            r = 1.4 + (R_CORT - 2.0) * t
            return u * r + Vector((0, 0, h_panza(r) - 0.6 - 2.2 * math.sin(math.pi * t)))
        a0, a1 = pe_sfoara(t0), pe_sfoara(t1)
        triunghi(bm, a0, a1, (a0 + a1) / 2 - Vector((0, 0, 0.45)), mat=(i + k) % len(HAINE))
obiect("Stegulete", bm, HAINE, C_CORT, neted=False)

# trapezul: două platforme pe catarge și bara între ele
bm = bmesh.new()
for a in (math.radians(45), math.radians(135)):
    c = Vector((7.0 * math.cos(a), 7.0 * math.sin(a), 11.0))
    cutie(bm, c, (1.0, 1.0, 0.08), rot_z=a, mat=0)
bara = Vector((0, 5.0, 8.6))
for dx in (-0.6, 0.6):
    cilindru(bm, bara + Vector((dx, 0, 0)), Vector((dx, 5.0, 14.5)), 0.012, seg=6, mat=0)
cilindru(bm, bara - Vector((0.62, 0, 0)), bara + Vector((0.62, 0, 0)), 0.025, seg=8, mat=1)
obiect("Trapez", bm, [M["lemn_deschis"], M["aur"]], C_CORT)

# ---------------------------------------------------------------- arena
bm = bmesh.new()
strung(bm, [(0.0, 0.02), (R_ARENA, 0.02)], seg=96)
obiect("Rumegus", bm, M["rumegus"], C_ARENA)
bm = bmesh.new()
strung(bm, [(R_ARENA, 0.0), (R_ARENA, 0.45), (R_ARENA + 0.45, 0.45), (R_ARENA + 0.45, 0.0)], seg=96)
obiect("Bordura", bm, M["bordura"], C_ARENA, neted=False)
bm = bmesh.new()
strung(bm, [(R_ARENA - 0.02, 0.46), (R_ARENA + 0.47, 0.46)], seg=96)
for i in range(16):  # stele aurii pe bordură
    a = 2 * math.pi * i / 16
    c = Vector(((R_ARENA - 0.01) * math.cos(a), (R_ARENA - 0.01) * math.sin(a), 0.22))
    ovoid(bm, c, (0.11, 0.11, 0.11), seg=8)
obiect("BorduraAur", bm, M["aur"], C_ARENA)
bm = bmesh.new()
strung(bm, [(R_ARENA + 0.45, 0.0), (R_CORT, 0.0)], seg=96)
obiect("Podea", bm, M["podea"], C_ARENA)

# ---------------------------------------------------------------- tribunele, cu golul cortinei la +Y
bm = bmesh.new()
a0 = UNGHI_CORTINA + CORTINA_LATIME
a1 = UNGHI_CORTINA + 2 * math.pi - CORTINA_LATIME
for i in range(RANDURI):
    r = TRIBUNE_R0 + i * ADANC_RAND
    z0, z1 = i * H_RAND, (i + 1) * H_RAND
    # treapta: fața verticală (mat 1, mai deschisă) + blatul (mat 0)
    strung(bm, [(r, z0), (r, z1)], seg=96, mat=1, a0=a0, a1=a1)
    strung(bm, [(r, z1), (r + ADANC_RAND, z1)], seg=96, mat=0, a0=a0, a1=a1)
r_spate = TRIBUNE_R0 + RANDURI * ADANC_RAND
strung(bm, [(r_spate, RANDURI * H_RAND), (r_spate, 0)], seg=96, mat=0, a0=a0, a1=a1)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
obiect("Tribune", bm, [M["lemn"], M["lemn_deschis"]], C_TRIB, neted=False)

# balustrada din fața primului rând
bm = bmesh.new()
strung(bm, [(TRIBUNE_R0 - 0.05, 0.95), (TRIBUNE_R0 + 0.02, 0.95)], seg=96, a0=a0, a1=a1)
obiect("Balustrada", bm, M["aur"], C_TRIB)

# ---------------------------------------------------------------- cortina artiștilor și orchestra deasupra
y_c = TRIBUNE_R0 + 0.6
bm = bmesh.new()
cutie(bm, (-1.9, y_c, 2.1), (0.4, 0.4, 4.2), mat=0)
cutie(bm, (1.9, y_c, 2.1), (0.4, 0.4, 4.2), mat=0)
cutie(bm, (0, y_c, 4.4), (4.4, 0.5, 0.5), mat=0)
cutie(bm, (0, y_c + 2.0, 2.5), (6.0, 0.1, 5.0), mat=2)  # întunericul din culise
# balconul orchestrei
cutie(bm, (0, y_c + 0.9, 4.75), (5.4, 2.4, 0.2), mat=1)
for x in [i * 0.45 - 2.5 for i in range(12)]:
    cilindru(bm, (x, y_c - 0.25, 4.85), (x, y_c - 0.25, 5.6), 0.03, seg=6, mat=0)
cilindru(bm, (-2.6, y_c - 0.25, 5.6), (2.6, y_c - 0.25, 5.6), 0.05, seg=8, mat=0)
obiect("PortalCortina", bm, [M["aur"], M["lemn_deschis"], M["fundal"]], C_CORTINA, neted=False)

bm = bmesh.new()  # draperiile: pânză cu falduri, ușor întredeschise la mijloc
for semn in (-1, 1):
    coloane, randuri = 24, 12
    grila = []
    for j in range(randuri + 1):
        z = 4.15 * j / randuri
        rand_v = []
        for i in range(coloane + 1):
            t = i / coloane
            deschidere = 0.25 + 0.35 * (1 - z / 4.15)   # se deschid jos, ca strânse cu șnur
            x = semn * (deschidere + (1.7 - deschidere) * t)
            y = y_c + 0.05 * math.sin(t * coloane * math.pi / 2)
            rand_v.append(bm.verts.new((x, y, z)))
        grila.append(rand_v)
    for j in range(randuri):
        for i in range(coloane):
            bm.faces.new((grila[j][i], grila[j][i + 1], grila[j + 1][i + 1], grila[j + 1][i]))
obiect("Draperii", bm, M["catifea"], C_CORTINA)

bm = bmesh.new()  # valanul cu franjuri aurii
for i in range(20):
    x = -1.7 + 3.4 * (i + 0.5) / 20
    ovoid(bm, (x, y_c - 0.12, 4.05), (0.09, 0.05, 0.13), seg=8)
obiect("Franjuri", bm, M["frange"], C_CORTINA)


# ---------------------------------------------------------------- figuranți
def figurant(bm, baza, spre, inaltime=1.0, sezand=True, haina=0, palarie=None):
    """Siluetă simplă de om: trunchi, cap, eventual pălărie. `spre` = punctul la care se uită."""
    s = inaltime
    fata = (Vector(spre) - Vector(baza))
    fata.z = 0
    fata.normalize()
    z_trunchi = 0.32 * s if sezand else 0.95 * s
    if not sezand:
        for lat in (-1, 1):
            lateral = Vector((-fata.y, fata.x, 0)) * 0.1 * s * lat
            cilindru(bm, baza + lateral, baza + lateral + Vector((0, 0, 0.55 * s)), 0.07 * s, seg=8, mat=haina)
    else:  # genunchii ies în față
        ovoid(bm, baza + fata * 0.2 * s + Vector((0, 0, 0.08 * s)), (0.22 * s, 0.22 * s, 0.09 * s), seg=10, mat=haina)
    ovoid(bm, baza + Vector((0, 0, z_trunchi)), (0.21 * s, 0.17 * s, 0.30 * s), seg=12, mat=haina)
    cap = baza + Vector((0, 0, z_trunchi + 0.42 * s))
    ovoid(bm, cap, (0.12 * s, 0.12 * s, 0.13 * s), seg=12, mat=len(HAINE))
    if palarie is not None:
        cilindru(bm, cap + Vector((0, 0, 0.08 * s)), cap + Vector((0, 0, 0.10 * s)), 0.17 * s, seg=12, mat=palarie)
        cilindru(bm, cap + Vector((0, 0, 0.09 * s)), cap + Vector((0, 0, 0.22 * s)), 0.10 * s, seg=12, mat=palarie)


# publicul: benzi pictate, câte o bandă verticală pe fiecare rând, cu fața spre arenă
def material_public():
    cale = os.path.join(AICI, "public_pictat.png")
    if not os.path.exists(cale):
        cale = os.path.join(AICI, "public_sablon.png")
    m = bpy.data.materials.new("PublicPictat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    tex = N("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(cale)
    em = N("ShaderNodeEmission")       # pictura are deja lumina ei; o lăsăm plată, ca pe afiș
    em.inputs["Strength"].default_value = 0.85
    gol = N("ShaderNodeBsdfTransparent")
    amestec = N("ShaderNodeMixShader")
    L(tex.outputs["Color"], em.inputs["Color"])
    L(tex.outputs["Alpha"], amestec.inputs["Fac"])
    L(gol.outputs[0], amestec.inputs[1])
    L(em.outputs[0], amestec.inputs[2])
    L(amestec.outputs[0], N("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")
for banda in pp.benzi():
    n = max(1, math.ceil((banda["s1"] - banda["s0"]) / 0.5))   # o coloană la jumătate de metru
    coloane = []
    for k in range(n + 1):
        s = banda["s0"] + (banda["s1"] - banda["s0"]) * k / n
        coloane.append([(bm.verts.new(pp.punct_3d(banda, s, h)), pp.pixel(banda, s, h)) for h in (0, pp.H_BANDA)])
    for k in range(n):
        colt = (coloane[k][0], coloane[k + 1][0], coloane[k + 1][1], coloane[k][1])
        f = bm.faces.new([v for v, _ in colt])
        for bucla, (_, (x, y)) in zip(f.loops, colt):
            bucla[uv].uv = (x / pp.LATURA, 1 - y / pp.LATURA)
C_PICTAT = colectie("PublicPictat")
public = obiect("PublicPictat", bm, material_public(), C_PICTAT, neted=False)
public.visible_shadow = False

bm = bmesh.new()  # orchestra în balcon
for x in (-1.8, -0.6, 0.6, 1.8):
    figurant(bm, Vector((x, y_c + 1.0, 4.85)), (0, 0, 0), 1.0, sezand=True,
             haina=3, palarie=None)
cilindru(bm, (0.6, y_c + 0.75, 5.5), (0.6, y_c + 0.75, 6.0), 0.08, 0.25, seg=12, mat=len(HAINE) + 2)  # tuba
obiect("Orchestra", bm, HAINE + [M["piele"], M["negru"], M["aur"]], C_PUBLIC)

# Ringmaster provizoriu (specia nu e decisă): frac roșu, joben, mustăți de morsă, fluier de argint
bm = bmesh.new()
rm = Vector((0, 1.0, 0.02))
for lat in (-0.11, 0.11):
    cilindru(bm, rm + Vector((lat, 0, 0)), rm + Vector((lat, 0, 0.85)), 0.08, seg=10, mat=1)
ovoid(bm, rm + Vector((0, 0, 1.25)), (0.27, 0.22, 0.42), seg=16, mat=0)
ovoid(bm, rm + Vector((0, -0.17, 1.30)), (0.12, 0.06, 0.25), seg=12, mat=2)
ovoid(bm, rm + Vector((0, 0.1, 0.72)), (0.22, 0.12, 0.22), seg=12, mat=0)   # poalele fracului
cap = rm + Vector((0, 0, 1.82))
ovoid(bm, cap, (0.15, 0.15, 0.17), seg=16, mat=3)
for lat in (-1, 1):
    ovoid(bm, cap + Vector((lat * 0.09, -0.14, -0.05)), (0.11, 0.05, 0.04), seg=10, mat=4)
cilindru(bm, cap + Vector((0, 0, 0.12)), cap + Vector((0, 0, 0.14)), 0.24, seg=20, mat=1)
cilindru(bm, cap + Vector((0, 0, 0.13)), cap + Vector((0, 0, 0.48)), 0.14, seg=20, mat=1)
ovoid(bm, rm + Vector((0.08, -0.2, 1.48)), (0.03, 0.06, 0.03), seg=8, mat=5)
ringmaster = obiect("Ringmaster_provizoriu", bm,
                    [toon("Frac", P["rosu"]), M["negru"], M["alb"], M["piele"], M["fular_mustata"],
                     toon("Argint", (0.8, 0.82, 0.85), luciu=0.6)], C_PUBLIC)

# ---------------------------------------------------------------- lumini
lume = bpy.data.worlds.new("Interior")
lume.use_nodes = True
lume.node_tree.nodes["Background"].inputs["Color"].default_value = (0.30, 0.24, 0.20, 1)
lume.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
scena.world = lume


def lumina(nume, tip, loc, putere, culoare, tinta=(0, 0, 0), marime=1.0, con=None):
    d = bpy.data.lights.new(nume, tip)
    d.energy, d.color = putere, culoare
    if tip == "SPOT":
        d.spot_size = math.radians(con or 30)
        d.spot_blend = 0.3
    if tip == "AREA":
        d.size = marime
    ob = bpy.data.objects.new(nume, d)
    ob.location = loc
    tinteste(ob, tinta)
    C_LUMINI.objects.link(ob)
    return ob


lumina("ReflectorArena", "SPOT", (0, -2, 15.5), 9000, (1.0, 0.92, 0.75), con=34)
lumina("ReflectorCortina", "SPOT", (0, -6, 9), 2500, (1.0, 0.80, 0.55), tinta=(0, y_c, 1.8), con=22)
lumina("LuminaSus", "AREA", (0, 0, H_VARF - 0.5), 1500, (1.0, 0.95, 0.85), marime=6)
for i in range(6):  # becurile calde care luminează publicul
    a = 2 * math.pi * i / 6 + 0.3
    lumina(f"Tribuna{i}", "POINT", (11 * math.cos(a), 11 * math.sin(a), 8), 1200, (1.0, 0.78, 0.50))

# ---------------------------------------------------------------- camere: trei planuri de lucru
CAMERE = {
    # (poziție, țintă, obiectiv mm)
    "tribuna": ((0.0, -13.8, 5.4), (0.0, 3.0, 1.6), 22),    # ce vede publicul: arena + cortina
    "sus": ((1.5, -7.6, 8.8), (0.0, 2.5, 0.0), 16),       # de sus, sub pânză: ansamblul
    "arena": ((-3.5, -3.2, 1.5), (0.6, y_c, 2.2), 20),      # din arenă spre cortină: intrarea artiștilor
}
for nume, (loc, tinta, lens) in CAMERE.items():
    d = bpy.data.cameras.new("Cam_" + nume)
    d.lens = lens
    cam = bpy.data.objects.new("Cam_" + nume, d)
    cam.location = loc
    tinteste(cam, tinta)
    scena.collection.objects.link(cam)
scena.camera = bpy.data.objects["Cam_tribuna"]

contur = pregateste_randarea(scena)
contur.select_by_collection = True      # fără contur pe dreptunghiurile benzilor pictate
contur.collection = C_PICTAT
contur.collection_negation = "EXCLUSIVE"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AICI, "sapitou.blend"))
if TEST:
    scena.render.resolution_percentage = 50
    for nume in CAMERE:
        scena.camera = bpy.data.objects["Cam_" + nume]
        scena.render.filepath = os.path.join(AICI, f"sapitou_{nume}.png")
        bpy.ops.render.render(write_still=True)
    scena.camera = bpy.data.objects["Cam_tribuna"]
