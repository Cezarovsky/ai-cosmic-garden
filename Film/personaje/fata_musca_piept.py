# Fata-Musca: piept de copil (sanii aproape plati). Idempotent: porneste mereu din copia '_co_piept'.
# Rulare: blender -b FataMusca001.blend -P fata_musca_piept.py   (apoi: rochie, par, aripi)
import bpy, numpy as np

PASTREAZA = 0.12      # cat ramane din proeminenta sanilor (0 = plat)
Z_SUS, Z_JOS = 1.02, 0.865   # pieptul deasupra si dedesubtul sanilor (repaus, m)

arm = bpy.data.objects['Stylized Cartoon Girl Character']
arm.data.pose_position = 'REST'
f = bpy.data.objects['Face.001']; me = f.data
if '_co_piept' not in f:
    f['_co_piept'] = [c for v in me.vertices for c in v.co]
co = np.array(f['_co_piept']).reshape(-1, 3)
M = np.array(f.matrix_world); Mi = np.linalg.inv(M)
W = co @ M[:3, :3].T + M[:3, 3]

front = (W[:, 1] < -0.02) & (np.abs(W[:, 0]) < 0.13)
def linie_fata(z):
    # y-ul fetei pe benzi de x la inaltimea z
    xs = np.linspace(-0.13, 0.13, 53); ys = []
    for x in xs:
        s = W[front & (np.abs(W[:, 2] - z) < 0.012) & (np.abs(W[:, 0] - x) < 0.012)]
        ys.append(s[:, 1].min() if len(s) else np.nan)
    ys = np.array(ys); ok = ~np.isnan(ys)
    return lambda x: np.interp(x, xs[ok], ys[ok])
sus, jos = linie_fata(Z_SUS), linie_fata(Z_JOS)

reg = front & (W[:, 2] > Z_JOS - 0.02) & (W[:, 2] < Z_SUS + 0.02)
t = np.clip((W[:, 2] - Z_JOS) / (Z_SUS - Z_JOS), 0, 1)
y_t = jos(W[:, 0]) * (1 - t) + sus(W[:, 0]) * t           # pieptul drept, fara sani
iese = y_t - W[:, 1]                                      # >0: in fata liniei
# atenuare la margini (sus/jos si spre brate)
wz = np.clip(np.minimum(W[:, 2] - (Z_JOS - 0.02), (Z_SUS + 0.02) - W[:, 2]) / 0.025, 0, 1)
wx = np.clip((0.13 - np.abs(W[:, 0])) / 0.03, 0, 1)
w = reg * (iese > 0) * wz * wx
W2 = W.copy()
W2[:, 1] = W[:, 1] + iese * (1 - PASTREAZA) * w
print('vertecsi mutati', int((w > 0).sum()), 'proeminenta maxima', round(float((iese * (w > 0)).max()), 4))
loc = W2 @ Mi[:3, :3].T + Mi[:3, 3]
me.vertices.foreach_set('co', loc.reshape(-1).astype(np.float32)); me.update()
arm.data.pose_position = 'POSE'
bpy.ops.wm.save_mainfile()
print('OK piept')
