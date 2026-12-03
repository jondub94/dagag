# DUBAR: uppladdning till Dagag

Det här är den ändring som behövs i **DUBAR-repot** för att Dagag-lådans datorläge ska fungera (Dagag `CONTRACT.md`, sektion 12b). Ändringen görs i en egen session i DUBAR-repot. DUBAR:s egna regler gäller fullt ut: läs-only mot datorn, samma kontroller på Windows, macOS och Linux, CI grön.

## Vad som ska till

Nya flaggor:

| Windows (`windows/Dubar.ps1`) | macOS/Linux (`mac-linux/dubar.sh`) |
| --- | --- |
| `-UploadUrl <url>` | `--upload-url <url>` |
| `-UploadToken <token>` | `--upload-token <token>` |

Båda måste anges tillsammans. Bara en av dem → exitkod 3 (felaktiga argument), som för andra argumentfel.

## Beteende

1. Utan flaggorna ändras ingenting i DUBAR. Ingen uppladdning sker någonsin utan dem.
2. Med flaggorna kör DUBAR exakt som vanligt och skriver hela sin rapport lokalt först (`report.html`/`rapport.html`, `summary.txt`/`sammanfattning.txt`, `results.json`, loggar, ZIP).
3. Därefter skriver DUBAR ut en rad på valt språk, t.ex. `Skickar resultatet till Dagag (http://169.254.12.34:8080) ...`.
4. Skicka `POST <url>` med:
   - header `X-Dagag-Token: <token>`
   - header `Content-Type: application/json; charset=utf-8`
   - kropp `{"results": <innehållet i results.json>, "summary": "<innehållet i sammanfattningen>"}`
5. Windows: `Invoke-WebRequest -UseBasicParsing -Method Post -TimeoutSec 15`. macOS/Linux: `curl --silent --show-error --max-time 15 --data-binary @<tmpfil>` (ingen `-k`, ingen proxy: `--noproxy '*'`).
6. Lyckas (HTTP 200): skriv ut att rapporten visas i webbläsaren där Dagag öppnades. Öppna **inte** den lokala rapporten automatiskt (`-NoOpen`/`--no-open` sätts av Dagags startfil).
7. Misslyckas (timeout, fel kod, inget nät): skriv ut felet och var den lokala rapporten ligger. **Exitkoden ändras inte**, den följer fortfarande analysens resultat.
8. Loggar och ZIP laddas aldrig upp.

## Validering i DUBAR

- `UploadUrl` måste börja med `http://169.254.` eller `http://` följt av en adress i 169.254.0.0/16, port valfri, sökväg `/pc/upload`. Allt annat → exitkod 3. Det hindrar att flaggan används för att skicka rapporten till en godtycklig server.
- `UploadToken`: 20–64 tecken, bara `A–Z a–z 0–9 - _`.

## Tester

- Contract-testet: båda skripten har flaggorna, och den enda nätverksskrivningen i skripten är den här uppladdningen, och bara när flaggorna finns.
- `tests/windows-mock.ps1` och `tests/unix-test.sh`: en liten lokal HTTP-server (eller mockad `Invoke-WebRequest`/`curl` via `PATH`) som kontrollerar header, JSON-form och att inget skickas utan flaggorna; fall för 200, 403, timeout och ogiltig URL.
- Den uppladdade `results` validerar fortfarande mot `docs/results.schema.json`.

## README

Lägg till ett kort avsnitt "Med Dagag" som förklarar att Dagag-lådan kan dela ut DUBAR via nätverkskabel och visa rapporten, och att uppladdningen bara sker med flaggorna ovan.
