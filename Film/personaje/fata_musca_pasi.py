# Fata-Musca: trei pasi (proba de mers), 60 de cadre la 24 fps, spre -Y (in fata ei).
# Picioare pe IK (foot_ik), bratele trecute pe FK, bazinul din 'torso'. Chei pe fiecare cadru.
# Rulare: blender -b FataMusca001.blend -P fata_musca_pasi.py
import bpy, math
from mathutils import Matrix, Vector

PAS = 0.30            # lungimea unui pas (m)
LIFT = 0.045          # cat ridica laba
DUR = 12              # cadre pe pas (0.5 s)
BRAT_JOS = 48         # cat coboara bratele din poza A (grade)
BALANS = 16           # balansul bratelor (grade)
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

# planul pasilor: (picior, cadru start, y de la, y la)
plan = [('R', 5, 0.0, -PAS), ('L', 5 + DUR, 0.0, -2 * PAS), ('R', 5 + 2 * DUR, -PAS, -3 * PAS),
        ('L', 5 + 3 * DUR, -2 * PAS, -3 * PAS)]
F_END = 5 + 4 * DUR + 8
sc.frame_start, sc.frame_end = 1, F_END
sc.render.fps = 24

def foot_state(side, f):
    y, z, pitch = 0.0, 0.0, 0.0
    for s, f0, ya, yb in plan:
        if s != side: continue
        if f >= f0 + DUR: y = yb
        elif f >= f0:
            p = (f - f0) / DUR
            y = ya + (yb - ya) * ss(p)
            z = LIFT * math.sin(math.pi * p) * (0.6 if f0 == plan[-1][1] else 1.0)
            pitch = 0.0
        else:
            break                     # pasul asta n-a inceput: laba ramane unde e
    return y, z, pitch

def roll(side, f):
    # >0: calcaiul sus, pivot pe minge (desprindere); <0: varful sus, pivot pe calcai (contact)
    r = 0.0
    for s, f0, ya, yb in plan:
        if s != side: continue
        k = 0.5 if f0 == plan[-1][1] else 1.0          # pasul de inchidere e mai mic
        if f0 - 5 <= f < f0:   r = ROLL_VARF * k * ss((f - (f0 - 5)) / 5)
        elif f0 <= f < f0 + DUR:
            p = (f - f0) / DUR
            if p < 0.35:  r = ROLL_VARF * k * (1 - ss(p / 0.35))
            elif p > 0.6: r = -ROLL_CALCAI * k * ss((p - 0.6) / 0.4)
        elif f0 + DUR <= f < f0 + DUR + 4:
            r = -ROLL_CALCAI * k * (1 - ss((f - f0 - DUR) / 4))
    return r

def set_matrix(b, M):
    b.matrix = M
    bpy.context.view_layer.update()

def key(b):
    b.keyframe_insert('location')
    b.keyframe_insert('rotation_quaternion' if b.rotation_mode == 'QUATERNION' else 'rotation_euler')

def rot_about(head, R):
    return Matrix.Translation(head) @ R.to_4x4() @ Matrix.Translation(-head)

for f in range(1, F_END + 1):
    sc.frame_set(f)
    yL, zL, pL = foot_state('L', f)
    yR, zR, pR = foot_state('R', f)
    # picioarele
    for side, y, z, pitch in (('L', yL, zL, pL), ('R', yR, zR, pR)):
        b = pb['foot_ik.' + side]; M0 = b.bone.matrix_local
        h = M0.translation.copy()
        set_matrix(b, Matrix.Translation((0, y, z)) @ rot_about(h, Matrix.Rotation(math.radians(pitch), 3, 'X')) @ M0)
        key(b)
        hr = pb['foot_heel_ik.' + side]
        hr.rotation_euler = (math.radians(roll(side, f)), 0, 0)
        hr.keyframe_insert('rotation_euler')
    # cat de inainte e dreptul fata de stangul (-1..1)
    d = max(-1.0, min(1.0, (yL - yR) / PAS))
    swing = any(f0 <= f < f0 + DUR for _, f0, _, _ in plan)
    ph = 0.0
    for _, f0, _, _ in plan:
        if f0 <= f < f0 + DUR: ph = (f - f0) / DUR
    # bazinul: urmeaza mijlocul labelor, urca la trecere, se leagana spre piciorul de sprijin
    t = pb['torso']; M0 = t.bone.matrix_local; h = M0.translation.copy()
    bob = (-0.012 + 0.011 * math.sin(math.pi * ph)) if swing else (-0.006 if 1 < f < F_END - 6 else 0.0)
    sway = 0.0
    for s, f0, _, _ in plan:
        if f0 <= f < f0 + DUR: sway = (0.012 if s == 'R' else -0.012) * math.sin(math.pi * (f - f0) / DUR)
    yaw = math.radians(4) * d
    set_matrix(t, Matrix.Translation((sway, (yL + yR) / 2, bob)) @ rot_about(h, Matrix.Rotation(yaw, 3, 'Z')) @ M0)
    key(t)
    # bratele: coborate, balans opus picioarelor
    for side, sg in (('L', 1), ('R', -1)):
        b = pb['upper_arm_fk.' + side]
        bpy.context.view_layer.update()
        par = b.parent.matrix @ b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local   # pozitia de repaus sub parintele curent
        hh = par.translation.copy()
        R = Matrix.Rotation(math.radians(-BALANS * d * sg), 3, 'X') @ Matrix.Rotation(math.radians(BRAT_JOS * sg), 3, 'Y')
        set_matrix(b, rot_about(hh, R) @ par)
        key(b)
        fa = pb['forearm_fk.' + side]
        fa.rotation_mode = 'XYZ'
        fa.rotation_euler = (math.radians(12 + 6 * max(0, -d * sg)), 0, 0)   # cot usor indoit
        fa.keyframe_insert('rotation_euler')

sc.frame_set(1)
bpy.ops.wm.save_mainfile()
print('OK pasi', F_END, 'cadre')
