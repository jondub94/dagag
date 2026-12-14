# Datorläget – API mellan Pin (backend) och webbsidan (frontend)

Det här dokumentet är det gemensamma kontraktet för backend (`dagag/pc/`, `dagag/web/`) och frontend (`dagag/web/static/pc/`).
Det ersätter flödet i CONTRACT.md 12b.3–12b.4 där de skiljer sig. Allt annat i 12b gäller.

## Beslut (avviker från CONTRACT.md 12b)

1. **DUBAR ändras inte.** Ingen `-UploadUrl` i DUBAR. I stället laddar ett startprogram som Pin skapar upp `results.json` efter att DUBAR kört klart.
2. **En enda fil på Windows.** Användaren laddar ner `dagag-start.cmd` (ingen zip att packa upp). Filen hämtar själv DUBAR från Pin, packar upp i `%TEMP%\Dagag-<token-prefix>`, kör DUBAR och laddar upp resultatet.
3. **Mac/Linux:** användaren klistrar in en rad i Terminal: `curl -fsS http://<ip>:8080/pc/start/<token>/dagag-start.sh | bash`.
4. **Godkännande först.** Inget skapas (ingen token, ingen fil) förrän användaren tryckt GODKÄNN på sidan (`POST /pc/start`).
5. LED finns inte än (steg 3). Där kontraktet säger "LED sätts" anropar backend en no-op-funktion `dagag.pc.hooks.on_state(state)`.

## Villkor (oförändrat från 12b.2)

Alla `/pc*`-routes svarar 404 om inte: `pc_mode_enabled`=1, eth0 bara har en 169.254-adress, och klienten är i 169.254.0.0/16.
För tester ska villkorskontrollen gå att byta ut (injicera funktion i app-fabriken).

## Statiska filer

`dagag/web/static/pc/`:
- `index.html`, `pc.css`, `pc.js` (frontend)
- `vt323.woff2` (finns redan), `img/dagag-<pose>.png` (finns redan, 48 poser, 200×150, transparent bakgrund)

Backend serverar `GET /pc` → `index.html`, och `GET /pc/static/<fil>` → filer i katalogen (inga katalogträd utanför).

## Routes

### `GET /pc/info` → 200 JSON
```json
{
  "lang": "sv",                 // från Accept-Language: "sv" om sv först, annars "en"
  "os": "windows",              // från User-Agent: windows | mac | linux
  "browser": "edge",            // edge | chrome | firefox | safari | other
  "box_ip": "169.254.100.27",
  "client_ip": "169.254.200.4",
  "link": {"speed_mbps": 100, "duplex": "full"},   // null-värden om okänt
  "dubar_version": "1.5",
  "fixar": true,                // finns F.I.X.A.R.-filerna (fixar/FIXAR.ps1 och fixar/fixar-library.json) på lådan?
  "version": "0.1.0"            // Dagag
}
```

### `POST /pc/start` (godkännandet)
Header `X-Dagag: 1` krävs (annars 403). Kropp JSON:
```json
{"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv", "fixar": true}
```
- `fixar` (valfri, bool, standard false): erbjud F.I.X.A.R. efter D.U.B.A.R. Bara `windows` (annars 400). Saknar lådan F.I.X.A.R.-filerna blir det `false` i svaret (D.U.B.A.R. fungerar som vanligt).
- `os` ∈ windows/mac/linux, `symptoms` ⊂ {audio, display, keys, network, printer, office, slow, signin, bluetooth, camera, all} (1–11 st), `start` = "" | today | yesterday | week | YYYY-MM-DD, `lang` ∈ sv/en. Fel → 400 `{"error": "..."}`.
- Skapar token (CONTRACT 12b.5, ttl `pc_token_ttl_s`). Svar 200:
```json
{
  "token": "…",
  "os": "windows",
  "download_url": "/pc/start/<token>/dagag-start.cmd",          // bara windows
  "command": "curl -fsS http://169.254.100.27:8080/pc/start/<token>/dagag-start.sh | bash",  // bara mac/linux
  "expires_in": 1800,
  "fixar": true                                                  // om F.I.X.A.R. erbjuds efter uppladdningen
}
```

### `GET /pc/start/<token>/dagag-start.cmd` och `/dagag-start.sh`
Startprogrammet som text (`Content-Disposition: attachment` för .cmd). Ogiltig/använd token → 404.
Alla värden i filen kommer från vitlistor eller är validerade. IP-adress, inte dagag.local.

**Windows `.cmd`:** `@echo off`, `chcp 65001`, titel "Dagag", skriver vad som händer på svenska/engelska, kör inbäddad PowerShell (`powershell -NoProfile -ExecutionPolicy Bypass -Command`/`-EncodedCommand`) som:
1. hämtar `http://<ip>:8080/pc/bundle/<token>.zip` med `Invoke-WebRequest -UseBasicParsing`,
2. packar upp till `%TEMP%\Dagag-<första 8 tecken av token>`,
3. kör `windows\Dubar.ps1 -NoOpen -Symptom <lista> -Lang <sv|en> [-StartDate yyyy-MM-dd]`,
4. letar upp nyaste `results.json` skriven efter starttiden under uppackningsmappen och under `Desktop\Dubar-reports` / `Desktop\Dubar-rapporter`, plus `sammanfattning.txt`/`summary.txt` i samma mapp,
5. `POST /pc/upload` med token.
6. **Bara om F.I.X.A.R. valts:** startar `fixar\FIXAR.ps1` upphöjt via UAC (`Start-Process powershell -Verb RunAs -Wait`) med `-Report <results.json som just gjordes> -Library fixar\fixar-library.json -Lang <sv|en> -PinUrl http://<ip>:<port> -Token <token>` och väntar. Först körs `FIXAR.ps1 ... -Check` utan admin i samma fönster (utgångskod 10 = inget att fixa: ingen UAC-fråga; 11 = något kan fixas; annat = fel som visas och skickas som `error`). Vid 11 och `needs_admin` skickar startprogrammet `waiting_admin` och startar upphöjt (`-PassThru`, utgångskoden skrivs ut); avvisas UAC skickas `admin_declined` och den körs utan admin i samma fönster. Saknas filerna skrivs en rad om det och inget fixerbjudande ges.
7. Skriver "Klart – titta i webbläsaren" och väntar på en tangent.
Om något steg misslyckas: skriv en tydlig rad om vad och be användaren visa skärmen för IT. Inget ändras på datorn utöver mappen i %TEMP% och DUBAR:s egen rapport.

**Mac/Linux `.sh`:** samma sak med `curl`, `unzip` (eller `python3 -m zipfile` som reserv), `bash mac-linux/dubar.sh --no-open --lang <l> <symptom> [datum]`, mapp i `${TMPDIR:-/tmp}`.

### `GET /pc/bundle/<token>.zip`
DUBAR-filer för tokenens OS från `/opt/dagag/dubar/` (sökväg via `paths`), `Dubar.ps1` byte för byte, plus `LICENSE`. Windows-zipen har även `fixar/FIXAR.ps1` och `fixar/fixar-library.json` (byte för byte; båda eller ingen). Får hämtas flera gånger tills token använts för upload eller gått ut. Markerar token som `running`.

### `GET /pc/status?token=<token>` → 200 JSON
```json
{"state": "waiting" | "running" | "fixing" | "done" | "expired", "run_id": 12 | null}
```
`waiting` = godkänt men zip ej hämtad, `running` = zip hämtad, `fixing` = uppladdat och F.I.X.A.R. pågår (bara om det valts; `run_id` finns), `done` = klart (uppladdat, eller F.I.X.A.R.:s slutlogg har kommit). Sidan går till rapporten vid både `fixing` och `done`.

### `POST /pc/upload`
Som CONTRACT 12b.7 (header `X-Dagag-Token`, max `pc_max_upload_kb`, validering mot DUBAR-schemat, sanering, sparas som körning `type='pc'`). Svar 200 `{"run_id": n}`. Token blir förbrukad (state `done`).

### `GET /pc/runs/<id>.json` → 200 JSON
Bara körningar uppladdade från samma klient-IP under samma `boot_id` (annars 404).
```json
{
  "run_id": 12,
  "overall": "FAILED",                  // Dagag-värde: OK | DEGRADED | FAILED
  "created": "2026-11-27T14:21:00+01:00",
  "results": { … DUBAR results.json, sanerad … },
  "cable": {"speed_mbps": 100, "duplex": "full", "client_ip": "169.254.200.4", "box_ip": "169.254.100.27"},
  "fixar": null                         // null om F.I.X.A.R. inte valdes, annars se "F.I.X.A.R." nedan
}
```

### `GET /pc/runs/<id>/sammanfattning.txt` och `/pc/runs/<id>/results.json`
Nedladdning (attachment), samma åtkomstregel.

## F.I.X.A.R. (CONTRACT.md 12b.9)

F.I.X.A.R. (`fixar/FIXAR.ps1`, levereras i D.U.B.A.R.-mappen) körs på datorn och pratar med Pin. **Pin skapar aldrig förslag eller kommandon**: Pin lagrar och visar det F.I.X.A.R. skickar, och vidarebefordrar ett ja/nej som personen klickar i webbsidan. Reglerna: inget körs utan ett ja i webbsidan (förvalt nej, 10 minuter utan svar = nej), bara `risk: "low"` kan få ja, och kommandotexten finns bara i Pins minne och på sidan.

**Token och tillstånd.** Med `fixar: true` går token efter uppladdningen till `fixing` (kopplad till `run_id`) i högst 30 minuter, tills slutloggen kommit (då `done`). Under `fixing` gäller token för `/pc/fixar/*`, bara från samma klientadress som laddade upp körningen. Fel token, fel state, fel adress och utgången token ger alla `403 {"error": "ogiltig eller avslutad token"}`. Webbsidans `/pc/fixar/status` ger 404 i de fallen. Alla anrop har `Cache-Control: no-store`.

Tillstånd: `waiting` -> `running` -> (`uploading`, syns som `running`) -> `fixing` -> `done`; `expired` när tiden gått ut (30 min efter uppladdningen under `fixing`).

### `POST /pc/fixar/propose` (F.I.X.A.R.)
Header `X-Dagag-Token`. JSON, max 8 KB:
```json
{"nonce": "<32 små hex>", "fix_id": "FIX_RESTART_SPOOLER", "title": "...", "explain": "...", "warn": "",
 "risk": "low", "admin": true, "command": "Restart-Service -Name Spooler -Force"}
```
`nonce` `^[0-9a-f]{32}$`; `fix_id` `^FIX_[A-Z0-9_]{1,60}$`; `risk` low|medium|high; `admin` bool; `title` 1–120, `explain` 1–600, `warn` 0–300, `command` 1–500 tecken (för långt avvisas, inte klipps; styrtecken tas bort ur texter, `command` med styrtecken avvisas). Ett ångra-förslag har samma form med ny nonce. Svar 200 `{"ok": true, "nonce": "..."}`. Fel: 400 (ogiltigt fält), 403 (token), 409 (nonce används redan, eller F.I.X.A.R. redan klar), 413, 429 (fler än 30 förslag per token).

### `GET /pc/fixar/answer?nonce=<hex>` (F.I.X.A.R., poll var 2:a s)
Header `X-Dagag-Token` (en `token=` i frågesträngen ignoreras). Svar 200 `{"answer": "pending" | "yes" | "no", "nonce": "<hex>"}`. Förblir `pending` tills personen klickar. Efter 10 minuter utan klick blir svaret `no`. 404 om nonce är okänd för token, 400 om den är ogiltig.

### `POST /pc/fixar/decide` (webbsidan)
Headers `X-Dagag: 1` och `X-Dagag-Token: <token>` (sidan har token från `POST /pc/start`). JSON, max 512 byte: `{"nonce": "<hex>", "answer": "yes" | "no"}`. Flyttar `pending` till `yes`/`no` **en enda gång** och är den enda vägen till ett ja. Svar 200 `{"nonce": "...", "answer": "yes"}`. 409 om förslaget redan är besvarat, tiden gått ut, avslutat, eller om `risk` inte är `low` och svaret är `yes`. 404 okänd nonce. 403 header/token/klientadress. 400 ogiltig kropp.

### `POST /pc/fixar/log` (F.I.X.A.R.)
Header `X-Dagag-Token`. JSON, max 64 KB. `type` avgör:

- `{"type": "result", "nonce", "fix_id", "result", "error"}` efter varje förslag. `result` ∈ `fixed`, `still_there`, `failed`, `skipped`, `declined`, `not_allowed`; `error` ≤ 300 tecken. `fixed`/`still_there`/`failed` kräver att svaret var `yes` (409 annars). Ett förslag som F.I.X.A.R. gått vidare från blir `no`. En gång per förslag (409). `fix_id` måste höra till nonce (400).
- `{"type": "final", "log": {tool: "F.I.X.A.R.", version, computer, started, finished, mode, language, admin, report_path, report_version, anonymized, library: {version, sha256}, invalid_entries: [{id, reason}], items: [{fix_id, matches, answer, result, error, started, seconds, verified, nonce, undo: {answer, result, error, nonce} | null}], exit_code}}`. Max 60 poster; `tool` måste vara `F.I.X.A.R.`; strängar saneras och klipps; okända nycklar kastas; `report_path` sparas inte. Stänger sessionen: token blir `done` och inga fler förslag, svar eller loggar tas emot (403).

- `{"type": "status", "stage", "text"}`: en lägeshändelse som visas i sidans förlopp. `stage` ∈ `starting`, `checking`, `nothing_to_fix`, `proposals`, `waiting_answer`, `waiting_admin`, `admin_declined`, `running`, `verifying`, `done`, `error` (annars 400); `text` ≤ 200 tecken (längre avvisas, styrtecken tas bort). Högst 200 händelser per token (de äldsta slängs). Tas emot under `fixing` och efter `done` (F.I.X.A.R. skickar `done` efter slutloggen). Startprogrammet skickar själv `waiting_admin`, `admin_declined` och `error`. **`nothing_to_fix` utan några förslag stänger sessionen**: token blir `done` med en minimal slutlogg (`items: []`, `nothing_to_fix: true`, `exit_code: 0`), och en senare riktig `final` får ersätta den en gång.

Svar 200 `{"ok": true}`. Både `result` och `final` sparas direkt i körningen och i rapportfilerna.

### `GET /pc/fixar/status?token=<token>` (webbsidan, poll var 2:a s)
Samma klientadress som uppladdningen. Svar 200:
```json
{"state": "fixing" | "done", "run_id": 12,
 "proposals": [{"nonce": "...", "fix_id": "FIX_...", "title": "...", "explain": "...", "warn": "...", "risk": "low",
                "admin": true, "command": "...", "answer": "pending" | "yes" | "no", "timed_out": false,
                "result": null | "fixed" | "...", "error": ""}],
 "final": null | { ...slutloggen enligt ovan... },
 "events": [{"stage": "checking", "text": "...", "at": 3}]}      // at = sekunder sedan uppladdningen
```
Det här är den enda route som visar `command`. 404 om token är okänd, utgången, inte hör till den här klienten eller inte valde F.I.X.A.R. Då hämtar sidan i stället `GET /pc/runs/<id>.json` och visar `fixar` därifrån.

### `fixar` i körningen (`result_json["fixar"]`, `GET /pc/runs/<id>.json`)
```json
{"offered": true, "state": "fixing" | "done",
 "items": [{"nonce", "fix_id", "title", "risk", "admin", "answer", "timed_out", "result", "error"}],
 "final": null | { ... }}
```
Inget kommando, ingen förklaring och ingen varning sparas. `null` (hela fältet) om F.I.X.A.R. inte valdes. TXT-rapporten får ett kort avsnitt `F.I.X.A.R.` (en rad per post, bibliotekets version, ogiltiga poster); är F.I.X.A.R. inte klar står "Ingen slutlogg mottogs".

### `GET /pc/datorer` och `GET /pc/datorer.json` (historik per dator)
`/pc/datorer` ger samma sida som `/pc` (visar historiken). `/pc/datorer.json`:
```json
{"computers": [{"name": "DEMO-PC01", "runs": [
  {"run_id": 12, "overall": "FAILED", "created": "2026-12-03T10:01:00+01:00",
   "fixar": {"offered": true, "state": "done", "fixed": ["Starta om utskriftskön"], "counts": {"fixed": 1}}}]}]}
```
Körningar grupperade på datornamn (nyaste först), **bara de som klienten får läsa enligt samma regel som `/pc/runs/<id>.json`** (samma `boot_id` och klientadress, CONTRACT 12b.8). Historiken är alltså aldrig längre än den här kabelanslutningen. Ingen `results.json`, inga kommandon.

## Telefonläget (CONTRACT.md 12c)

Samma villkor som övriga `/pc*`-routes (404 utom direkt på kabeln). POST-routerna kräver `X-Dagag: 1` (annars 403). Serienummer, udid och telefonens namn finns aldrig i svaren.

### `GET /pc/phone/status` -> 200 JSON (poll var 2:a s)
```json
{
  "tools": {"adb": true, "ios": false},          // finns adb? finns idevice_id + ideviceinfo + idevicepair?
  "missing_packages": ["libimobiledevice-utils usbmuxd"],   // apt-paket som saknas ("adb", "libimobiledevice-utils usbmuxd")
  "script": true,                                  // finns <DUBAR_DIR>/phone/dubar-phone.sh?
  "devices": [{"index": 1, "name": "phone 1", "kind": "android", "state": "ready"}],
  "running": false,                                // pågår en kollning? Då är "devices" tom (adb rörs inte)
  "run_id": 17,                                    // bara efter en färdig kollning, bara för klienten som startade den
  "error": "no_phone"                              // bara efter en kollning utan resultat: no_phone | timeout | bad_results | failed
}
```
- `kind`: `android` | `ios`. Ordning: Android först, sedan iPhone. `index` är platsen i listan (börjar på 1) och gäller bara för just den här listan.
- `state`: `ready` (Android `device`, iPhone ihopparad), `unauthorized` (Android: tryck Tillåt), `offline`, `not_paired` (iPhone: `idevicepair validate` misslyckades), `no_permission` (Android syns men `dagag` saknar rättighet: udev-regeln). Tillägget `no_permission` finns utöver de fyra första.
- Anrop som görs: `adb devices -l`, `idevice_id -l`, `idevicepair -u <udid> validate`. Listan cachas 1 s.

### `POST /pc/phone/check` -> 202 `{"started": true}`
Kropp (max 1 KB): `{"lang": "sv"|"en", "anonymize": false}` (inga andra nycklar; fel -> 400). Startar `dubar-phone.sh` i en tråd (högst 120 s). 409 om en kollning eller ihopparning pågår, 503 `{"error": ...}` om skriptet eller schemat saknas. Resultatet hämtas via `status` (`run_id` eller `error`) och `GET /pc/runs/<id>.json` (`results.platform` = `android`|`ios`).

### `POST /pc/phone/pair` -> 200 `{"paired": true|false, "state": "ready"|"not_paired"}`
Kropp: `{"index": <heltal >= 1>}` (inga andra nycklar). Kör `idevicepair -u <udid> pair` för iPhone nummer `index` i en färsk lista. Det skriver en förtroendebevis på både iPhonen och Pin, och personen måste trycka Lita på på iPhonen: gick det inte än är svaret `paired: false` och personen kan klicka igen. 400 om `index` inte är ett positivt heltal, inte finns, inte är en iPhone eller redan är ihopparad (då körs inget). 409 under en kollning.

## Frontendens skärmar (i ordning)

1. **FRÅGA** – maskot `happy`, rubrik DAGAG, texten: *Dagag vill kolla den här datorn.* Vad som läses (ljud, bild, tangenter, nätverk, skrivare, Teams/Outlook/OneDrive, prestanda och minne, inloggning, Bluetooth, kamera, säkerhet, uppdateringar), *Ingenting ändras. Resultatet sparas bara på Dagag.* Knappar **GODKÄNN** och **AVBRYT**. Länk "Välj vad som strular (valfritt)" öppnar DUBAR-menyn (symptom + "När började det?"), annars `all` + "" .
2. **LADDA NER** – efter `POST /pc/start`. Windows: laddar ner `download_url` direkt och visar per webbläsare var filen syns och hur man öppnar den (Edge: nedladdningar uppe till höger; Chrome: nedladdningsikonen uppe till höger; Firefox: pilen uppe till höger). Om webbläsaren säger att filen "inte laddas ner ofta": välj Behåll. Mac/Linux: visa `command` med KOPIERA-knapp och "Öppna Terminal och klistra in".
3. **ÖPPNA FILEN** – "Ett svart fönster öppnas. Stäng det inte." Säkerhetsvarning från Windows: förklara vad den är; på en jobbdator: *fråga IT innan du kör den*. Skriv aldrig att man ska klicka förbi en varning på en hanterad dator.
4. **VÄNTAR** – maskot `thoughtful`, "DUBAR kollar datorn…", poll `GET /pc/status` var 3:e s. Efter 120 s utan `running`: "Har du öppnat filen?" och knapp för att visa steg 2–3 igen. `expired` → tillbaka till FRÅGA.
5. **RAPPORT** – hämtar `/pc/runs/<id>.json`, visar DUBAR-demons resultatvy (`docs/design/dubar-demo-template.html`): flikar STATUS, FINDINGS, LADDERS, SYSTEM, HAND-OFF + **KABELN**. Maskot efter overall: OK → `happy`, Warning → `uncomfortable`, Error → `distressed`. Fasta pratbubbletexter. Knappar för `sammanfattning.txt` och `results.json`. Språk enligt `results.language`.

6. **F.I.X.A.R.** (bara om valt, fliken `F.I.X.A.R.` i rapporten) – poll `GET /pc/fixar/status` var 2:a s. Ett väntande förslag visar titel, förklaring, varning, risk, admin och det exakta kommandot i en monospace-ruta med **NEJ** (fokus, Enter = nej) och **JA, KÖR** (bara ett riktigt klick). Därefter status per post och en slutsammanfattning. Maskot: `thoughtful` (väntar), `serious` (fråga), `happy` (fixat), `sad` (finns kvar/misslyckades), `content` (inget ändrades).
7. **Tidigare körningar** – länk på skärm 1 till `/pc/datorer` (historik per dator, samma åtkomstregel som körningarna).

Avbryt på skärm 1: "Okej, inget har hänt." och inget anrop görs.
Stil: DUBAR-demons (CRT, VT323, glöd, statusrad). Respektera `prefers-reduced-motion`. Inga externa resurser. All data från servern sätts in med `textContent`, aldrig `innerHTML`.
