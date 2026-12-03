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
  "version": "0.1.0"            // Dagag
}
```

### `POST /pc/start` (godkännandet)
Header `X-Dagag: 1` krävs (annars 403). Kropp JSON:
```json
{"os": "windows", "symptoms": ["all"], "start": "today", "lang": "sv"}
```
- `os` ∈ windows/mac/linux, `symptoms` ⊂ {audio, display, keys, network, printer, office, slow, signin, bluetooth, camera, all} (1–11 st), `start` = "" | today | yesterday | week | YYYY-MM-DD, `lang` ∈ sv/en. Fel → 400 `{"error": "..."}`.
- Skapar token (CONTRACT 12b.5, ttl `pc_token_ttl_s`). Svar 200:
```json
{
  "token": "…",
  "os": "windows",
  "download_url": "/pc/start/<token>/dagag-start.cmd",          // bara windows
  "command": "curl -fsS http://169.254.100.27:8080/pc/start/<token>/dagag-start.sh | bash",  // bara mac/linux
  "expires_in": 1800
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
5. `POST /pc/upload` med token, skriver "Klart – titta i webbläsaren" och väntar på en tangent.
Om något steg misslyckas: skriv en tydlig rad om vad och be användaren visa skärmen för IT. Inget ändras på datorn utöver mappen i %TEMP% och DUBAR:s egen rapport.

**Mac/Linux `.sh`:** samma sak med `curl`, `unzip` (eller `python3 -m zipfile` som reserv), `bash mac-linux/dubar.sh --no-open --lang <l> <symptom> [datum]`, mapp i `${TMPDIR:-/tmp}`.

### `GET /pc/bundle/<token>.zip`
DUBAR-filer för tokenens OS från `/opt/dagag/dubar/` (sökväg via `paths`), `Dubar.ps1` byte för byte, plus `LICENSE`. Får hämtas flera gånger tills token använts för upload eller gått ut. Markerar token som `running`.

### `GET /pc/status?token=<token>` → 200 JSON
```json
{"state": "waiting" | "running" | "done" | "expired", "run_id": 12 | null}
```
`waiting` = godkänt men zip ej hämtad, `running` = zip hämtad, `done` = uppladdat.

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
  "cable": {"speed_mbps": 100, "duplex": "full", "client_ip": "169.254.200.4", "box_ip": "169.254.100.27"}
}
```

### `GET /pc/runs/<id>/sammanfattning.txt` och `/pc/runs/<id>/results.json`
Nedladdning (attachment), samma åtkomstregel.

## Frontendens skärmar (i ordning)

1. **FRÅGA** – maskot `happy`, rubrik DAGAG, texten: *Dagag vill kolla den här datorn.* Vad som läses (ljud, bild, tangenter, nätverk, skrivare, Teams/Outlook/OneDrive, prestanda och minne, inloggning, Bluetooth, kamera, säkerhet, uppdateringar), *Ingenting ändras. Resultatet sparas bara på Dagag.* Knappar **GODKÄNN** och **AVBRYT**. Länk "Välj vad som strular (valfritt)" öppnar DUBAR-menyn (symptom + "När började det?"), annars `all` + "" .
2. **LADDA NER** – efter `POST /pc/start`. Windows: laddar ner `download_url` direkt och visar per webbläsare var filen syns och hur man öppnar den (Edge: nedladdningar uppe till höger; Chrome: nedladdningsikonen uppe till höger; Firefox: pilen uppe till höger). Om webbläsaren säger att filen "inte laddas ner ofta": välj Behåll. Mac/Linux: visa `command` med KOPIERA-knapp och "Öppna Terminal och klistra in".
3. **ÖPPNA FILEN** – "Ett svart fönster öppnas. Stäng det inte." Säkerhetsvarning från Windows: förklara vad den är; på en jobbdator: *fråga IT innan du kör den*. Skriv aldrig att man ska klicka förbi en varning på en hanterad dator.
4. **VÄNTAR** – maskot `thoughtful`, "DUBAR kollar datorn…", poll `GET /pc/status` var 3:e s. Efter 120 s utan `running`: "Har du öppnat filen?" och knapp för att visa steg 2–3 igen. `expired` → tillbaka till FRÅGA.
5. **RAPPORT** – hämtar `/pc/runs/<id>.json`, visar DUBAR-demons resultatvy (`docs/design/dubar-demo-template.html`): flikar STATUS, FINDINGS, LADDERS, SYSTEM, HAND-OFF + **KABELN**. Maskot efter overall: OK → `happy`, Warning → `uncomfortable`, Error → `distressed`. Fasta pratbubbletexter. Knappar för `sammanfattning.txt` och `results.json`. Språk enligt `results.language`.

Avbryt på skärm 1: "Okej, inget har hänt." och inget anrop görs.
Stil: DUBAR-demons (CRT, VT323, glöd, statusrad). Respektera `prefers-reduced-motion`. Inga externa resurser. All data från servern sätts in med `textContent`, aldrig `innerHTML`.
