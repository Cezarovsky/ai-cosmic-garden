# Manual de buzunar — Sculpt Mode în Blender 5.x

Tastele merg cu mouse-ul **peste fereastra 3D**. Unde scrie *Numpad*, e tastatura din dreapta.
Scurtăturile pensulelor s-au tot schimbat între versiuni; dacă una nu merge, ține pixul/mouse-ul
peste pensulă în bara din stânga sau în raftul de jos (Asset Shelf) — îți arată tasta.

---

## 1. Intrat și ieșit

| Ce | Cum |
|---|---|
| Intri în Sculpt Mode | selectezi obiectul → meniul *Object Mode* stânga-sus → **Sculpt Mode** (sau **Ctrl+Tab** = meniu rotund cu moduri) |
| Lucrezi doar pe obiectul ăsta, restul dispare | **Numpad /** (View → Local View). Încă o dată = revii |
| Înapoi la Object Mode | același meniu sau **Ctrl+Tab** |

## 2. Navigare (cel mai des folosite)

| Ce | Mouse | Pix (Astropad) |
|---|---|---|
| Rotești vederea | rotița apăsată + trage | **Alt + trage** (vezi secțiunea 9) sau trage de gizmo-ul cu axe din dreapta-sus |
| Muți vederea | **Shift** + rotița apăsată | mânuța din dreapta-sus |
| Zoom | rotița | lupa din dreapta-sus, sau **Ctrl** + rotița apăsată |
| Centrezi pe ultima trăsătură | **Numpad .** | |
| Vezi tot obiectul | **Home** | |
| Față / lateral / sus | **Numpad 1 / 3 / 7** (cu **Ctrl** = din spate / celălalt lateral / de jos) | |
| Perspectivă ↔ ortografic | **Numpad 5** | |

Ortografic + vedere din față/lateral = cel mai bun mod să verifici silueta.

## 3. Pensula — cele trei taste de aur

| Ce | Tasta |
|---|---|
| **Mărimea** pensulei | **F**, miști, click |
| **Puterea** pensulei | **Shift+F**, miști, click |
| **Inversează** (adaugă ↔ sapă) | ții **Ctrl** cât tragi |
| **Netezește** | ții **Shift** cât tragi (Smooth, oricare ar fi pensula activă) |
| Anulezi / refaci | **Ctrl+Z** / **Ctrl+Shift+Z** |

**Presiunea pixului:** lângă *Radius* și *Strength*, în bara de sus, e o iconiță cu pix.
Dacă e albastră, apăsarea pixului contează. Pornește-o la *Strength* (și opțional la *Radius*).

## 4. Pensulele de care ai nevoie la început

| Pensula | Ce face | Pentru ce |
|---|---|---|
| **Draw** | adaugă un șnur moale | linii, sprâncene, buze |
| **Clay Strips** | adaugă material plat, ca fâșii de lut | construiești volume: mușchi, obraji |
| **Inflate** | umflă (Ctrl = dezumflă) | obraji, burți, degete |
| **Grab** | apuci și tragi o zonă întreagă | schimbi forma mare: lungești cornul, muți urechea |
| **Smooth** | netezește | curăță după fiecare pas |
| **Flatten** | aplatizează | fețe plane, armură |
| **Crease** | taie o cută ascuțită (Ctrl = muchie ascuțită) | cutele de piele ale rinocerului |
| **Pinch** | strânge marginile spre centru | muchii fine, buza urechii |
| **Snake Hook** | trage material afară ca pe un fir | coarne, țepi, antene |
| **Mask** | „vopsești” zone protejate (nu se mai modifică) | lucrezi pe o zonă fără să strici restul |

**Urechea-lingură:** Clay Strips cu **Ctrl** prin mijloc (sapi) → Pinch pe margine (buza) → Smooth ușor.

## 5. Masca (protecție)

| Ce | Tasta |
|---|---|
| Meniul rotund al măștii | **A** |
| Inversează masca | **Ctrl+I** |
| Șterge masca | **Alt+M** |
| Mască dreptunghiulară | **B** + tragi |
| Ștergi masca cu pensula | pensula Mask cu **Ctrl** |

Zonele mascate apar întunecate și nu se mai mișcă.

## 6. Simetria

Fluturele din bara de sus (dreapta): **X** e pornit implicit = ce faci pe o parte se face și pe cealaltă.
**Atenție:** simetria e față de **centrul obiectului**, nu al personajului. Dacă obiectul are
centrul în altă parte (cum au urechile rinocerilor mei), oprește simetria și lucrează fiecare parte.

## 7. Câte poligoane ai (rezoluția)

Colțul stânga-sus arată *Vertices / Faces*. Sub câteva mii pe o piesă mică, pensulele „rup”
suprafața în fațete. Trei moduri să adaugi detaliu:

| Metodă | Cum | Când |
|---|---|---|
| **Voxel Remesh** | **R** = alegi mărimea „cărămizii” (ex. 0.003 pentru o ureche), **Ctrl+R** = aplici | reface toată plasa uniform; bun la început, pe forme mari |
| **Dyntopo** | **Ctrl+D** pornește/oprește | adaugă poligoane doar unde pensulezi; bun pentru detalii libere |
| **Multiresolution** | panoul Modifiers (cheia albastră) → Add → Multiresolution → **Subdivide** de 2-4 ori | **pentru personaje cu schelet** — detaliile urmează animația |

Pentru rinoceri (au schelet): **Multiresolution**. Dyntopo și Remesh strică ponderile oaselor.

## 8. Ascuns / izolat

| Ce | Cum |
|---|---|
| Doar obiectul curent | **Numpad /** |
| Arată tot ce ai ascuns | **Alt+H** |
| Ascunzi o zonă (să ajungi în interior, ex. gura) | meniul *Face Sets* / *Mask* → Hide |

## 9. Pentru pix și Astropad

- *Edit → Preferences → Input → **Emulate 3 Button Mouse***: atunci **Alt + trage cu pixul** rotește
  vederea, **Alt+Shift** o mută. Fără asta, pixul nu are „rotiță”.
- Gizmo-urile din dreapta-sus (axele colorate, mânuța, lupa) se pot trage cu pixul.
- Dacă linia tremură: în setările pensulei, *Stroke → **Stabilize Stroke***.
- Taste puse pe butoanele Astropad: **Ctrl**, **Shift**, **F**, **Ctrl+Z** — acoperă 80% din lucru.

## 10. Ordinea de lucru (ca la lut)

1. **Forma mare** — Grab și Clay Strips, rezoluție mică. Te uiți des din lateral, ortografic.
2. **Volumele** — mușchi, obraji, burtă. Smooth după fiecare trecere.
3. **Rezoluție mai mare** — Subdivide (Multires) sau Remesh.
4. **Detaliile** — Crease, Pinch, Draw: cute, pleoape, unghii.
5. **Salvezi des** — **Ctrl+S**, și sub alt nume decât fișierele generate de scripturile Lumen.
