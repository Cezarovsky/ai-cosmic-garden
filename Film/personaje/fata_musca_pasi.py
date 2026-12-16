# Fata-Musca: trei pasi, 60 de cadre la 24 fps, spre -Y (in fata ei).
# Picioare pe IK (foot_ik + foot_heel_ik pentru rulare), bratele pe FK, bazinul din 'torso',
# contra-rotatie in 'chest', capul stabilizat. Mers "elastic": viteza continua a bazinului, arcuri,
# intarzieri (bratele, antebratele, capul vin dupa), amplitudini care cresc la pornire si scad la oprire.
# Rulare: blender -b FataMusca001.blend -P fata_musca_pasi.py
import bpy, math
from mathutils import Matrix, Vector

PAS = 0.30            # lungimea unui pas (m)
LIFT = 0.045          # cat ridica laba
DUR = 12              # cadre pe pas (0.5 s)
BRAT_JOS = 54         # cat coboara bratele din poza A (grade); 58 = atarna pe langa corp
BALANS = 14           # balansul bratelor inapoi (grade)
BALANS_FATA = 0.5     # inainte merge doar jumatate cat inapoi
SW = 10               # cadre in aer din cele DUR ale unui pas (restul: ambele labe pe sol)
BOB = 0.016           # cat urca/coboara bazinul
LEGANARE = 0.016      # cat se muta bazinul spre piciorul de sprijin
YAW, RULIU = 6, 4     # rotatia bazinului (grade) si caderea soldului piciorului din aer
INTARZIERE_BRAT, INTARZIERE_ANTEBRAT, INTARZIERE_CAP = 2, 4, 3
INTARZIERE_MANA = 6   # palma vine cu 2 cadre dupa cot (overlapping action)
MANA_URMA = 0.6       # cat din intarzierea bratului preia palma
MANA_DESF = 15        # palmele putin desfacute in afara (grade, la cererea lui Cezar)
ROLL_CALCAI = 18      # varful sus la contact (pivot pe calcai)
ROLL_VARF = 28        # calcaiul sus la desprindere (pivot pe minge)

sc = bpy.context.scene
arm = bpy.data.objects['Stylized Cartoon Girl Character']
bpy.context.view_layer.objects.active = arm
pb = arm.pose.bones
if not arm.animation_data: arm.animation_data_create()
act = bpy.data.actions.get('Fata_3pasi')
if act: bpy.data.actions.remove(act)
act = bpy.data.actions.new('Fata_3pasi'); arm.animation_data.action = act
for b in pb:
    b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.rotation_euler = (0, 0, 0); b.scale = (1, 1, 1)
for s in ('L', 'R'):
    pb['upper_arm_parent.' + s]['IK_FK'] = 1.0      # brate FK
    pb['thigh_parent.' + s]['IK_FK'] = 0.0          # picioare IK

def ss(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def sss(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (6 * t - 15) + 10)

# planul pasilor: (picior, cadru start, y de la, y la)
plan = [('R', 5, 0.0, -PAS), ('L', 5 + DUR, 0.0, -2 * PAS), ('R', 5 + 2 * DUR, -PAS, -3 * PAS),
        ('L', 5 + 3 * DUR, -2 * PAS, -3 * PAS)]
F_INCH = plan[-1][1]
F_END = F_INCH + SW + 12
sc.frame_start, sc.frame_end = 1, F_END
sc.render.fps = 24

def foot_state(side, f):
    y, z = 0.0, 0.0
    for s, f0, ya, yb in plan:
        if s != side: continue
        if f >= f0 + SW: y = yb
        elif f >= f0:
            p = (f - f0) / SW
            y = ya + (yb - ya) * sss(p)                                   # porneste moale, trece repede, aterizeaza moale
            z = LIFT * math.sin(math.pi * p ** 0.75) * (0.6 if f0 == F_INCH else 1.0)   # se ridica repede, coboara lin
        else:
            break
    return y, z

def roll(side, f):
    # >0: calcaiul sus, pivot pe minge (desprindere); <0: varful sus, pivot pe calcai (contact)
    r = 0.0
    for s, f0, ya, yb in plan:
        if s != side: continue
        k = 0.5 if f0 == F_INCH else 1.0
        if f0 - 4 <= f < f0:   r = ROLL_VARF * k * ss((f - (f0 - 4)) / 4)
        elif f0 <= f < f0 + SW:
            p = (f - f0) / SW
            if p < 0.3:   r = ROLL_VARF * k * (1 - ss(p / 0.3))
            elif p > 0.6: r = -ROLL_CALCAI * k * ss((p - 0.6) / 0.4)
        elif f0 + SW <= f < f0 + SW + 4:
            r = -ROLL_CALCAI * k * (1 - ss((f - f0 - SW) / 4))
    return r

# --- tot ce depinde de timp, calculat dinainte (ca sa putem intarzia lucrurile)
FR = list(range(1, F_END + 1))
yL = {f: foot_state('L', f) for f in FR}; yR = {f: foot_state('R', f) for f in FR}
mid = [(yL[f][0] + yR[f][0]) / 2 for f in FR]
# bazinul inainteaza continuu: media labelor netezita pe un pas intreg
k = DUR
pad = [mid[0]] * k + mid + [mid[-1]] * k
y_bazin = {f: sum(pad[i:i + 2 * k + 1]) / (2 * k + 1) for i, f in enumerate(FR)}
def env(f):     # amplitudinea miscarilor secundare: creste la pornire, scade la oprire
    return ss((f - 2) / 8) * (1 - ss((f - F_INCH) / (SW + 6)))
def faza(f):    # o jumatate de sinus pe pas: >0 cand dreptul e in aer
    return math.sin(math.pi * (f - 5) / DUR) if f >= 5 else 0.0
def faza_pas(f):
    return ((f - 5) % DUR) / DUR if f >= 5 else 0.0
def d_of(f):    # cat de inainte e dreptul fata de stangul (-1..1)
    f = max(1, min(F_END, f))
    return max(-1.0, min(1.0, (yL[f][0] - yR[f][0]) / PAS))

# balansul bratelor: sinusoida lina, nu direct din talpi (talpile stau pe loc -> platouri si smucituri)
_raw = {f: d_of(f) * env(f) for f in range(-20, F_END + 21)}
_G = [math.exp(-0.5 * (k / 3.5) ** 2) for k in range(-9, 10)]
_SM = {f: sum(g * _raw[max(-20, min(F_END + 20, f + k))] for g, k in zip(_G, range(-9, 10))) / sum(_G)
       for f in range(-10, F_END + 11)}
def brat_fata(f, sg):   # >0 = bratul e in fata (lin, -1..1)
    return _SM[max(-10, min(F_END + 10, round(f)))] * sg
def unghi_brat(fw):     # rotatia pe X: in fata doar BALANS_FATA din cat merge in spate
    return -BALANS * fw * (BALANS_FATA if fw > 0 else 1.0)

def zero(b):
    b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()

def set_matrix(b, M):
    b.matrix = M
    bpy.context.view_layer.update()

def key(b):
    b.keyframe_insert('location')
    b.keyframe_insert('rotation_quaternion' if b.rotation_mode == 'QUATERNION' else 'rotation_euler')

def rot_about(head, R):
    return Matrix.Translation(head) @ R.to_4x4() @ Matrix.Translation(-head)

for f in FR:
    sc.frame_set(f)
    e = env(f)
    # picioarele
    for side in ('L', 'R'):
        y, z = (yL if side == 'L' else yR)[f]
        b = pb['foot_ik.' + side]; M0 = b.bone.matrix_local
        set_matrix(b, Matrix.Translation((0, y, z)) @ M0)
        key(b)
        hr = pb['foot_heel_ik.' + side]
        hr.rotation_euler = (math.radians(roll(side, f)), 0, 0)
        hr.keyframe_insert('rotation_euler')
    # bazinul
    t = pb['torso']; M0 = t.bone.matrix_local; h = M0.translation.copy()
    p = faza_pas(f)
    bob = -BOB * e * (0.5 + 0.5 * math.cos(2 * math.pi * (p - 0.08))) - 0.006 * e   # jos dupa contact, sus la trecere
    sway = LEGANARE * e * faza(f - 2)                                                  # spre piciorul de sprijin, cu intarziere
    yaw = math.radians(YAW) * e * d_of(f)
    ruliu = -math.radians(RULIU) * e * faza(f - 1)                                     # soldul piciorului din aer coboara
    R = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(ruliu, 3, 'Y')
    set_matrix(t, Matrix.Translation((sway, y_bazin[f], bob)) @ rot_about(h, R) @ M0)
    key(t)
    # pieptul: contra-rotatie (cu intarziere mica), umerii compenseaza ruliul
    c = pb['chest']; zero(c); Mc = c.matrix.copy()        # de la zero, nu peste cadrul trecut
    yaw_c = -1.6 * math.radians(YAW) * env(f - 1) * d_of(f - 1)
    rul_c = 0.7 * math.radians(RULIU) * env(f - 2) * faza(f - 3)
    set_matrix(c, rot_about(Mc.translation.copy(), Matrix.Rotation(yaw_c, 3, 'Z') @ Matrix.Rotation(rul_c, 3, 'Y')) @ Mc)
    key(c)
    # capul: priveste inainte (anuleaza rotatia ramasa), da usor din cap dupa bazin
    hd = pb['head']; zero(hd); Mh = hd.matrix.copy()
    fc = f - INTARZIERE_CAP
    nod = math.radians(2.0) * env(fc) * math.cos(2 * math.pi * (faza_pas(fc) - 0.08))
    yaw_h = 0.6 * math.radians(YAW) * env(f) * d_of(f)
    set_matrix(hd, rot_about(Mh.translation.copy(), Matrix.Rotation(yaw_h, 3, 'Z') @ Matrix.Rotation(nod, 3, 'X')) @ Mh)
    key(hd)
    # bratele: balans opus picioarelor, intarziat; antebratul ramane in urma
    for side, sg in (('L', 1), ('R', -1)):
        b = pb['upper_arm_fk.' + side]
        par = b.parent.matrix @ b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local
        hh = par.translation.copy()
        fw = brat_fata(f - INTARZIERE_BRAT, sg)
        R = Matrix.Rotation(math.radians(unghi_brat(fw)), 3, 'X') @ Matrix.Rotation(math.radians(BRAT_JOS * sg), 3, 'Y')
        set_matrix(b, rot_about(hh, R) @ par)
        key(b)
        fa = pb['forearm_fk.' + side]
        fa.rotation_mode = 'XYZ'
        fwa = brat_fata(f - INTARZIERE_ANTEBRAT, sg)
        fa.rotation_euler = (math.radians(6 + 6 * max(0.0, fwa)), 0, 0)   # cotul se indoaie putin cand bratul e in fata
        fa.keyframe_insert('rotation_euler')
        h = pb['hand_fk.' + side]
        h.rotation_mode = 'XYZ'
        # palma ramane in urma: arata unde era bratul acum cateva cadre (overlapping action)
        urma = unghi_brat(brat_fata(f - INTARZIERE_MANA, sg)) - unghi_brat(fw)
        h.rotation_euler = (math.radians(3 + MANA_URMA * urma), 0, math.radians(MANA_DESF * sg))
        h.keyframe_insert('rotation_euler')

# Motion Paths pentru Cezar: incheieturile si gleznele, vizibile direct in viewport
viz = arm.pose.animation_visualization.motion_path
viz.type = 'RANGE'; viz.frame_start = 1; viz.frame_end = F_END
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
for bb in arm.pose.bones: bb.select = False
for n in ('hand_fk.L', 'hand_fk.R', 'foot_ik.L', 'foot_ik.R'):
    arm.pose.bones[n].select = True
bpy.ops.pose.paths_calculate(display_type='RANGE', range='SCENE', bake_location='HEADS')
bpy.ops.object.mode_set(mode='OBJECT')
print('motion paths:', [b.name for b in arm.pose.bones if b.motion_path])

sc.frame_set(1)
bpy.ops.wm.save_mainfile()
print('OK pasi', F_END, 'cadre')
