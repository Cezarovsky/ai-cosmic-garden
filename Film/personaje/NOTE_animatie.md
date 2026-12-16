# Note tehnice — animație și haine (Fata-Muscă)

Lecții învățate pe mersul Fetei-Muscă (dec 2026). Se aplică la toate personajele.

## Mers și brațe

1. **Nu lega balansul brațelor direct de tălpi.** Talpa stă pe loc cât e pe sol, așa că brațul primește platouri (stă 6 cadre) urmate de smucituri (se întoarce în 5 cadre). Balansul trebuie să fie o **sinusoidă lină**: semnalul tălpilor netezit (Gaussian, σ ≈ 3,5 cadre).
2. **Verifică semnul „în față” prin măsurare, nu din presupunere.** Am înjumătățit din greșeală mișcarea în spate în loc de cea în față, iar cotul se îndoia când brațul era în spate. Scriptul de control: poziția pe Y a vârfului osului `hand_fk` față de `torso`, cadru cu cadru (personajul merge spre −Y).
3. **Copiii balansează mai mult în spate decât în față.** Acum: 14° în spate, 7° în față (`BALANS`, `BALANS_FATA`).
4. **Overlapping action (palma vine după cot):** palma nu primește propriul balans, ci **diferența** dintre unde era brațul acum câteva cadre și unde e acum (`MANA_URMA`). Așa rămâne mereu în urmă și nu poate sări invers.
5. **Întârzieri:** brațul vine cu 2 cadre după bazin, antebrațul cu 4, palma cu 6, capul cu 3.
6. **Brațele atârnă pe lângă corp** (`BRAT_JOS` 54°). Cotul e îndoit doar 6° în repaus. Palmele sunt rotite cu 15° în afară (`MANA_DESF`), ca să nu intre în rochie.
7. **Pieptul și capul:** pune-le la zero (`zero(b)`) înainte de a le citi matricea, altfel rotația se adună de la un cadru la altul și se învârt.

## Rochie (fără simulare de țesătură)

8. **Legătura fustei de picioare** nu se copiază de pe cel mai apropiat vertex al corpului: la mijloc sare brusc de pe un picior pe altul și face o **cută în V**. Corect: trecere lină stânga–dreapta (smoothstep pe X), care crește treptat de la șold spre tiv, cel mult 35% coapsă.
9. **Fusta evazată și mâinile** se lovesc: dacă poala e mai lată decât umerii, degetele intră în rochie. Soluții: fustă mai strânsă (`EVAZAT` 0,24), palme desfăcute, iar soluția completă e simularea de țesătură.
10. **Scripturile de construcție lucrează în poza REST.** Altfel construiesc pe cadrul animat (tăieturile de la coate au tăiat fusta).
11. **După orice schimbare de corp sau rochie se regenerează părul** (se ciocnește de rochie).

## Verificare

12. **Uită-te din mai multe unghiuri.** Din lateral nu se vedeau mâinile intrate în rochie și nici cuta. Randarea: `fata_musca_randare_mers.py <prefix> toate fata|lateral`.
13. **Motion Paths** pe `hand_fk.L/R` și `foot_ik.L/R`, calculate de `fata_musca_pasi.py`. O curbă cu colțuri înseamnă un șoc în mișcare.

## Ordinea de rulare (headless)

```
blender -b FataMusca001.blend -P fata_musca_rochie.py   # dacă s-a schimbat rochia/corpul
blender -b FataMusca001.blend -P fata_musca_par.py      # după rochie
blender -b FataMusca001.blend -P fata_musca_pasi.py     # mersul + Motion Paths
blender -b FataMusca001.blend -P fata_musca_randare_mers.py -- <prefix> toate fata
```
