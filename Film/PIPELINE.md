# Pipeline — filmul Fata-Muscă

Regula de bază: **cât mai aproape de carte.** Cartea e scenariul; filmul nu inventează, doar arată.
Împărțirea muncii: **Cezar = arta** (poveste, storyboard, personaje, sculptură, paletă, joc actoricesc),
**Lumen = tehnica** (scheleți, scripturi, shadere, randare, unelte).

## I. Pre-producție — ce spunem

| # | Pas | Rezultat | Cine |
|---|---|---|---|
| 1 | Lista de scene, din carte | `SCENE.md` | Lumen propune, Cezar decide |
| 2 | Storyboard | schițe cadru cu cadru, în `scene/NN_nume/storyboard/` | Cezar (iPad) |
| 3 | Animatic | storyboard-ul pus în timp (VSE din Blender), cu muzică provizorie | împreună |
| 4 | Design / bible vizual | personaje, costume, paletă, stilul Wain | Cezar, cu note de la Lumen |

**Nimic din producție nu începe pentru o scenă fără animatic aprobat.**

## II. Producție — construcția

| # | Pas | Ce înseamnă | Cine |
|---|---|---|---|
| 5 | Modele | personaje, decoruri, recuzită | Cezar sculptează; Lumen face baze și geometrie din cod |
| 6 | Rigging | biped (Mixamo), patruped (Roberta, Rikko), aripi, broască | Lumen |
| 7 | Layout | camere + poziții, plan cu plan, după animatic | împreună |
| 8 | Animație | Mixamo, cod (jonglerii, zbor), de mână | Lumen tehnic, Cezar jocul |
| 9 | Materiale | acuarelă + linie de cerneală (Wain), parametri pe scenă | Lumen shadere, Cezar paleta |
| 10 | Lumini și efecte | foc stilizat, apă din cufăr, rumeguș, portalul | Lumen |

## III. Post-producție — finisaje

| # | Pas |
|---|---|
| 11 | Randare (Eevee pentru stil, Cycles unde e nevoie) |
| 12 | Compoziție și montaj (Blender VSE) |
| 13 | Sunet, muzică, voci |

## Structura de foldere

```
Film/
  PIPELINE.md          ← acest fișier
  SCENE.md             ← lista de scene
  personaje/           ← un .blend per personaj, cu schelet (sursa unică!)
  decoruri/            ← circul, vagonul lui Andy, câmpia cu doi sori, Rinoceria...
  recuzita/            ← cufere, ceasuri, ceainic, halebarde, nacela...
  stil/                ← shaderele Wain, paleta, setări de randare
  scene/NN_nume/       ← storyboard/, animatic, layout.blend, anim.blend
  randari/             ← ieșiri finale (nu intră în git, sunt mari)
  unelte/              ← scripturi comune (deschide.py etc.)
```

**Regula de aur a consecvenței:** fiecare personaj există într-un singur fișier în `personaje/`.
Scenele îl *leagă* (Link), nu îl copiază. Repari urechea rinocerului o dată — se repară peste tot.
Așa nu ajungem la „două mâini într-o scenă, patru în următoarea”.

## Prototipuri existente (exerciții, nu producție)

- `rinoceria/` — rinoceri bipezi pe Mixamo, toon + contur
- `pumn/`, `mixamo/` — teste de animație din cod
- `klaus_sah/` — Olga, nu Fata-Muscă
- `FataMusca/Grafica/andy_scena_vagon2.blend` — Andy cu animații Mixamo + vagonul
