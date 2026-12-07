"""Publicul pictat din tribunele șapitoului: geometria benzilor și șablonul de pictat.

Fiecare rând de tribună are o bandă verticală de 1.8 m, pe locul unde stau oamenii.
Benzile sunt desfăcute în imagine ca rândurile unei cărți: se citesc de la stânga la dreapta,
de sus în jos, exact cum le vezi stând în arenă și rotindu-te spre dreapta, de la marginea
dreaptă a cortinei, pe după tribune, până la marginea ei stângă.

Rulare (fără Blender): python public_pictat.py  →  public_sablon.png
Pictura terminată se salvează ca public_pictat.png (PNG cu transparență); sapitou.py o ia
pe ea dacă există, altfel pune șablonul.
"""
import math
import os

AICI = os.path.dirname(os.path.abspath(__file__))

# tribunele (metri) — sapitou.py le ia de aici
TRIBUNE_R0, RANDURI, ADANC_RAND, H_RAND = 8.0, 11, 0.75, 0.42
CORTINA_LATIME = math.radians(13)   # jumătate din golul tribunelor, la +Y
UNGHI_CORTINA = math.pi / 2

# benzile
H_BANDA = 1.8         # de la bancă în sus: încape și un om ridicat în picioare
LOC_PE_TREAPTA = 0.38  # cât de în spate pe treaptă stau oamenii
LATIME_LOC = 0.62     # un om pe bancă, de umăr la umăr

# imaginea
PX_M = 200            # pixeli pe metru: un cap ≈ 45 px
LATURA = 8192
MARGINE = 16
ANTET = 28            # loc pentru etichetă deasupra fiecărei benzi
LUNG_LINIE = (LATURA - 2 * MARGINE) / PX_M   # metri de tribună pe un rând de imagine
H_LINIE = round(H_BANDA * PX_M) + ANTET
PAUZA = 1.0           # metri goi în imagine între sfârșitul unui rând și începutul următorului

UNGHI_START = UNGHI_CORTINA + 2 * math.pi - CORTINA_LATIME   # marginea dreaptă a cortinei
UNGHI_ARC = 2 * math.pi - 2 * CORTINA_LATIME


def benzi():
    """Bucățile de bandă, în ordinea din imagine. Rândurile curg unul după altul, ca textul:
    când se termină un rând de tribună, următorul începe pe aceeași linie, după o pauză.

    Fiecare: dict cu rand, raza, z (banca), s0/s1 (metri de-a lungul rândului),
    linie și x0 (unde începe în imagine, în metri de la margine).
    """
    rez, linie, x = [], 0, 0.0
    for i in range(RANDURI):
        raza = TRIBUNE_R0 + i * ADANC_RAND + LOC_PE_TREAPTA
        lung = raza * UNGHI_ARC
        s = 0.0
        while s < lung - 1e-6:
            s1 = min(s + LUNG_LINIE - x, lung)
            rez.append(dict(rand=i, raza=raza, z=(i + 1) * H_RAND, s0=s, s1=s1, lung=lung,
                            linie=linie, x0=x))
            x += s1 - s
            s = s1
            if x >= LUNG_LINIE - 1e-6:
                linie, x = linie + 1, 0.0
        x += PAUZA
        if x >= LUNG_LINIE - 2.0:   # nu începem un rând cu un ciot
            linie, x = linie + 1, 0.0
    return rez


def unghi(b, s):
    return UNGHI_START - s / b["raza"]


def pixel(b, s, h):
    """(x, y) în imagine pentru punctul de pe banda b, la s metri de-a lungul rândului și h metri peste bancă."""
    x = MARGINE + (b["x0"] + s - b["s0"]) * PX_M
    y = MARGINE + b["linie"] * H_LINIE + ANTET + (H_BANDA - h) * PX_M
    return x, y


def punct_3d(b, s, h):
    a = unghi(b, s)
    return (b["raza"] * math.cos(a), b["raza"] * math.sin(a), b["z"] + h)


# ---------------------------------------------------------------- șablonul
def _vizibil_din(cam, tinta, lens, p, aspect=16 / 9, senzor=36.0):
    """Dacă punctul p intră în cadrul unei camere (fără ocluzie)."""
    def sc(a, b): return [x - y for x, y in zip(a, b)]
    def dot(a, b): return sum(x * y for x, y in zip(a, b))
    def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    def norm(a):
        n = math.sqrt(dot(a, a))
        return [x / n for x in a]
    fata = norm(sc(tinta, cam))
    dreapta = norm(cross(fata, [0, 0, 1]))
    sus = cross(dreapta, fata)
    d = sc(p, cam)
    z = dot(d, fata)
    if z <= 0:
        return False
    tx, ty = senzor / 2 / lens, senzor / aspect / 2 / lens
    return abs(dot(d, dreapta) / z) < tx and abs(dot(d, sus) / z) < ty


def deseneaza_sablon(cale):
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    font_mic = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    img = Image.new("RGB", (LATURA, LATURA), (60, 58, 56))
    d = ImageDraw.Draw(img)

    cam_tribuna = ((0.0, -13.8, 5.4), (0.0, 3.0, 1.6), 22)   # aceleași ca în sapitou.py
    catarge = [math.radians(45 + 90 * k) for k in range(4)]

    for b in benzi():
        x0, y0 = pixel(b, b["s0"], H_BANDA)
        x1, y1 = pixel(b, b["s1"], 0)
        # fundalul: cald unde se vede în planul general, palid în rest
        pas = 0.25
        s = b["s0"]
        while s < b["s1"]:
            vede = _vizibil_din(*cam_tribuna, punct_3d(b, s + pas / 2, 0.9))
            xa, _ = pixel(b, s, 0)
            xb, _ = pixel(b, min(s + pas, b["s1"]), 0)
            d.rectangle([xa, y0, xb, y1], fill=(250, 232, 196) if vede else (236, 233, 226))
            s += pas

        # liniile de înălțime
        for h, culoare, text in ((1.05, (150, 150, 200), "cap, așezat"), (1.7, (200, 140, 140), "cap, în picioare")):
            y = pixel(b, 0, h)[1]
            for xa in range(int(x0), int(x1), 24):
                d.line([xa, y, min(xa + 12, x1), y], fill=culoare, width=1)
            d.text((x0 + 4, y - 15), text, fill=culoare, font=font_mic)

        # locurile: siluete-ghid de om așezat, la fiecare 0.62 m
        k = math.ceil(b["s0"] / LATIME_LOC - 0.5)
        while (k + 0.5) * LATIME_LOC < b["s1"]:
            s = (k + 0.5) * LATIME_LOC
            if s >= b["s0"]:
                cx, _ = pixel(b, s, 0)
                _, yb = pixel(b, s, 0)
                _, yu = pixel(b, s, 0.75)
                _, yc = pixel(b, s, 0.92)
                r = 0.11 * PX_M
                d.ellipse([cx - 0.19 * PX_M, yu, cx + 0.19 * PX_M, yb], outline=(205, 200, 192), width=2)
                d.ellipse([cx - r, yc - r, cx + r, yc + r], outline=(205, 200, 192), width=2)
            k += 1

        # metrii
        for m in range(math.ceil(b["s0"]), int(b["s1"]) + 1):
            x, yb = pixel(b, m, 0)
            lung = 14 if m % 5 else 28
            d.line([x, yb - lung, x, yb], fill=(120, 110, 100), width=2 if m % 5 == 0 else 1)
            if m % 5 == 0:
                d.text((x + 3, yb - 26), f"{m} m", fill=(120, 110, 100), font=font_mic)

        # catargele din fața tribunelor (acoperă oamenii din spatele lor)
        for ac in catarge:
            s = (UNGHI_START - ac) % (2 * math.pi) * b["raza"]
            if b["s0"] <= s <= b["s1"]:
                x, _ = pixel(b, s, 0)
                d.line([x, y0, x, y1], fill=(200, 60, 50), width=3)
                d.text((x + 4, (y0 + y1) / 2 - 30), "catarg", fill=(200, 60, 50), font=font_mic)

        # capetele de lângă cortină
        if b["s0"] == 0:
            d.text((x0 + 6, (y0 + y1) / 2 - 60), "◀ cortina", fill=(90, 40, 120), font=font)
        if b["s1"] >= b["lung"] - 1e-6:
            d.text((x1 - 100, (y0 + y1) / 2 - 60), "cortina ▶", fill=(90, 40, 120), font=font)

        # antetul benzii
        d.text((x0, y0 - ANTET + 4),
               f"Rândul {b['rand'] + 1} (de jos)  ·  {b['s0']:.0f}–{b['s1']:.0f} m din {b['lung']:.0f} m",
               fill=(235, 225, 210), font=font)
        if b["s0"] == 0 and b["x0"] > 0:   # granița dintre două rânduri pe aceeași linie
            d.rectangle([x0 - PAUZA * PX_M, y0 - ANTET, x0 - 1, y1], fill=(60, 58, 56))

    d.text((MARGINE, LATURA - 30),
           f"Șapitou · publicul pictat · {PX_M} px/m · fundal cald = se vede din Cam_tribuna · "
           "pictează pe un strat separat, cu transparență, și salvează ca public_pictat.png",
           fill=(235, 225, 210), font=font)
    img.save(cale, optimize=True)


if __name__ == "__main__":
    deseneaza_sablon(os.path.join(AICI, "public_sablon.png"))
    print(len(benzi()), "benzi,", max(b["linie"] for b in benzi()) + 1, "rânduri în imagine")
