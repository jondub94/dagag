# Poseditorn på D.A.G.A.G. – API mellan Pin (backend) och editorn (frontend)

Enkel version (2026-11-30). Editorn öppnas från en dator som sitter i direktkabel mot Pin, exakt som datorläget:
`http://dagag.local:8080/poser`. Ändrade poser sparas på Pin och används direkt av terminalen (`dagag …`) och av datorlägets webbsida.

## Villkor

Samma som `/pc` (CONTRACT 12b.2): `pc_mode_enabled`=1, eth0 bara 169.254-adress, klienten i 169.254.0.0/16. Annars 404.
Alla POST kräver header `X-Dagag: 1` (annars 403). Ingen inloggning i den här enkla versionen (känd begränsning, står i README/INSTALL).

## Lagring

- Originalen (pixeldata, palettindex 0–5, 200×150) följer med paketet: `dagag/mascot/pose_pixels.json`
  (`{"palette": [[r,g,b]×6], "w": 200, "h": 150, "poses": [{"name": "...", "rle": [v, n, v, n, ...]}]}` i `POSE_NAMES`-ordning).
- Ändringar: `<DATA_DIR>/poses/<namn>.json` = `{"name", "rle", "updated"}` och den förrenderade terminalbilden
  `<DATA_DIR>/poses/<namn>.frame` (samma format som en post i `frames_data`). `DATA_DIR` = `/var/lib/dagag`.
- Koden i `/opt/dagag` ändras aldrig. En uppdatering av D.A.G.A.G. skriver inte över ändringarna.
- `dagag/mascot/ansi.py` använder `<DATA_DIR>/poses/<namn>.frame` om den finns och är giltig, annars `frames_data`.
- Datorlägets bilder `GET /pc/static/img/dagag-<namn>.png` serveras från ändringen om den finns (PNG skapad med stdlib: zlib + struct, transparent bakgrund för index 0), annars från paketets fil.

## Routes

### `GET /poser` → editorns `index.html` (`dagag/web/static/poser/index.html`, statiska filer under `/poser/static/`)

### `GET /poser/data` → 200 JSON
```json
{
  "palette": [[2,12,4], [10,47,18], [21,94,34], [43,209,70], [65,255,90], [184,255,192]],
  "w": 200, "h": 150,
  "poses": [{"name": "happy", "rle": [...], "original": [...], "edited": true}, ...]
}
```
`rle` = posen som används nu (ändringen om den finns), `original` = paketets version.

### `POST /poser/save` → 200 `{"ok": true, "name": "happy", "edited": true}`
Kropp: `{"name": "happy", "rle": [...]}` för att spara, eller `{"name": "happy", "reset": true}` för att ta bort ändringen.
Kontroll: namnet finns i `POSE_NAMES`; rle är en lista med jämnt antal heltal, värden 0–5, längder ≥ 1, summa exakt 30000; max 512 KB kropp (413). Fel → 400 `{"error": "..."}`.
Om rle är identisk med originalet (och det inte finns flera lager): samma som reset. Skrivs atomiskt (`core/atomic.py`).

#### Lager (valfritt)
`{"name": "happy", "rle": [...], "layers": [{"name": "Bakgrund", "visible": true, "rle": [...]}, ...]}`
- 1–8 lager, nederst först. `name`: text, högst 24 tecken, bara skrivbara tecken (styrtecken tas bort, tomt namn eller för långt = 400).
  `visible`: true/false. `rle`: samma regler som ovan (jämnt antal tal, längder ≥ 1, summa exakt 30000), men värdena får vara 0–5 **eller 255 (genomskinligt)**.
- `rle` på toppnivå är fortfarande den **sammanplattade** bilden och måste stämma: servern plattar ihop de synliga lagren uppifrån och ner
  (genomskinligt visar det som ligger under, helt genomskinligt blir index 0, dolda lager räknas inte) och svarar 400 om resultatet inte är exakt `rle`.
- Lagren sparas i `<DATA_DIR>/poses/<namn>.layers.json` (`{"name", "layers", "updated"}`, atomiskt). Sparas posen utan `layers`, eller återställs den (`reset`), tas filen bort.
  Terminalen och datorläget använder alltid den sammanplattade bilden (`.json`/`.frame`), aldrig lagerfilen.
- En lagerfil som är trasig eller inte längre stämmer med den sparade bilden ignoreras.
- `GET /poser/data` har `"layers": [...]` (samma form som ovan) på de poser som har lager, annars saknas nyckeln.

## Terminalbilden

`dagag/mascot/build.py`: ren Python (ingen Pillow) som gör samma sak som `tools/make_mascot_frames.py` + `tools/_quad.py`/`_safe.py`/`_render.py`
(beskär, vhalf, 2×2-celler med säkra tecken `' ▀▄▌▐█'`, fg/bg). Krav: för alla 48 poser i `pose_pixels.json` ger den **byte för byte** samma data som `frames_data` har i dag.

## Editorn (frontend)

Samma editor fungerar på två sätt:
- **På Pin** (`/poser/data` svarar): knappen **Spara på D.A.G.A.G.** skickar ändrade poser med `POST /poser/save`, **Återställ** skickar `reset`.
- **Fristående fil** (inbäddad `POSEDATA`, ingen server): som i dag, utkast i webbläsaren + Ladda ner PNG/ZIP.

Lager och markering (lasso, flytta, kopiera/klistra in, vänd) finns i editorn. Det som visas, sparas, exporteras (PNG/ZIP) och syns i terminalen är alltid den sammanplattade bilden.
Fristående fil: lagren följer med i utkastet i webbläsaren, och ZIP-filen får en `<pose>.layers.json` för varje ändrad pose med lager.

Kortkommandon ska synas: en bokstav på varje verktygsknapp och en hjälpruta (`?` eller knappen KORTKOMMANDON).
