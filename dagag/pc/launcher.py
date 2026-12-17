"""Startprogrammet som datorn laddar ner (docs/PC-MODE-API.md): `dagag-start.cmd` (Windows) och `dagag-start.sh`.

Programmet hämtar DUBAR från lådan, kör den och laddar upp resultatet. Texten byggs av en konstant mall där
bara namngivna platshållare (@@NAMN@@) byts ut, och bara mot värden som kontrollerats här: vitlistade symptom,
språk och OS, ett riktigt datum, en IPv4-adress, ett portnummer och en token med känd teckenuppsättning.
Inget från förfrågan skrivs in på något annat sätt, och ingen f-sträng bygger shellkod.

Startdatum "today", "yesterday" och "week" räknas ut på datorn när startprogrammet körs, inte av lådan,
eftersom lådans klocka kan vara fel (ingen RTC, ingen NTP på en direktkabel).

Windows-filen är en .cmd som läser sig själv: PowerShell-koden ligger efter raden `#PS-BODY#` och går att läsa
i Anteckningar innan man kör den. (Ingen -EncodedCommand: kodad kod ser ut som skadlig kod för virusskydd och
för IT, och cmd.exe tål högst 8191 tecken på en rad.)
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from datetime import datetime

OSES = ("windows", "mac", "linux")
LANGS = ("sv", "en")
SYMPTOMS = ("audio", "display", "keys", "network", "printer", "office", "slow", "signin", "bluetooth", "camera", "all")
RELATIVE_STARTS = ("today", "yesterday", "week")

_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class Params:
    """Validerade val från GODKÄNN-knappen."""

    os: str
    symptoms: tuple[str, ...]
    start: str  # "" | today | yesterday | week | YYYY-MM-DD
    lang: str
    fixar: bool = False  # erbjud F.I.X.A.R. efter D.U.B.A.R. (bara Windows)


def _valid_date(text: str) -> bool:
    if not _DATE_RE.match(text):
        return False
    try:
        d = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return False
    return 2000 <= d.year <= 2100


def check_params(p: Params) -> Params:
    """Kontrollerar ett Params-objekt (samma regler som `parse_request`). Kastar ValueError."""
    if p.os not in OSES:
        raise ValueError("os måste vara windows, mac eller linux")
    if p.lang not in LANGS:
        raise ValueError("lang måste vara sv eller en")
    if not p.symptoms or len(p.symptoms) > len(SYMPTOMS) or any(s not in SYMPTOMS for s in p.symptoms):
        raise ValueError("symptoms måste vara 1–11 kända symptom")
    if p.start and p.start not in RELATIVE_STARTS and not _valid_date(p.start):
        raise ValueError("start måste vara tom, today, yesterday, week eller ett datum YYYY-MM-DD")
    if not isinstance(p.fixar, bool):
        raise ValueError("fixar måste vara true eller false")
    if p.fixar and p.os != "windows":
        raise ValueError("F.I.X.A.R. finns bara för Windows")
    return p


def parse_request(data: object) -> Params:
    """Kroppen i POST /pc/start -> Params. Kastar ValueError med en rad som säger vad som är fel."""
    if not isinstance(data, dict):
        raise ValueError("kroppen måste vara ett JSON-objekt")
    os_name, lang, start = data.get("os"), data.get("lang", "sv"), data.get("start", "")
    symptoms = data.get("symptoms")
    if not isinstance(os_name, str) or os_name not in OSES:
        raise ValueError("os måste vara windows, mac eller linux")
    if not isinstance(lang, str) or lang not in LANGS:
        raise ValueError("lang måste vara sv eller en")
    if not isinstance(symptoms, list) or not 1 <= len(symptoms) <= len(SYMPTOMS) \
            or not all(isinstance(s, str) and s in SYMPTOMS for s in symptoms):
        raise ValueError("symptoms måste vara en lista med 1–11 kända symptom")
    if not isinstance(start, str):
        raise ValueError("start måste vara en sträng")
    fixar = data.get("fixar", False)
    if not isinstance(fixar, bool):
        raise ValueError("fixar måste vara true eller false")
    unique = tuple(dict.fromkeys(symptoms))
    if "all" in unique:
        unique = ("all",)
    return check_params(Params(os_name, unique, start, lang, fixar))


# --- mallar ---------------------------------------------------------------------------------

_MESSAGES = {
    "sv": {
        "HELLO": "D.A.G.A.G.: hämtar D.U.B.A.R. (Diagnostic Utility Before Admin Resolution) från lådan och kollar den här datorn. Ingenting ändras. Stäng inte det här fönstret.",
        "GET": "Hämtar D.U.B.A.R. från D.A.G.A.G. (vänta lite)",
        "RUN": "D.U.B.A.R. kollar datorn. Det kan ta några minuter...",
        "SEND": "Skickar resultatet till D.A.G.A.G. (vänta lite)",
        "DONE": "Klart - titta i webbläsaren.",
        "PRESS": "Tryck på valfri tangent för att stänga det här fönstret.",
        "FAIL_GET": "Det gick inte att hämta D.U.B.A.R. från D.A.G.A.G.",
        "FAIL_RUN": "D.U.B.A.R. kunde inte köras.",
        "FAIL_FIND": "Hittade ingen rapport från D.U.B.A.R.",
        "FAIL_SEND": "Det gick inte att skicka resultatet till D.A.G.A.G.",
        "SHOW": "Visa den här skärmen för IT.",
        "FIX_HELLO": "F.I.X.A.R. kan nu föreslå fixar. Du svarar Ja eller Nej i webbläsaren, inte här. Inget körs utan ditt Ja.",
        "FIX_UAC": "Windows frågar nu om F.I.X.A.R. får starta som administratör (en del fixar kräver det). Svarar du Nej körs F.I.X.A.R. utan admin och hoppar över de fixarna.",
        "FIX_NOUAC": "F.I.X.A.R. startar utan administratörsrättigheter. Fixar som kräver admin hoppas över.",
        "FIX_MISSING": "F.I.X.A.R. finns inte i paketet från D.A.G.A.G., så inga fixar erbjuds. Rapporten är ändå skickad.",
        "FIX_DONE": "F.I.X.A.R. är klar.",
        "FIX_CHECK": "F.I.X.A.R. kollar om något kan fixas (ändrar ingenting)...",
        "FIX_NOTHING": "Inget att fixa: F.I.X.A.R. hittade inget som den kan fixa automatiskt.",
        "FIX_ERR": "F.I.X.A.R. kunde inte köras:",
        "FIX_WAITADMIN": "Väntar på att du svarar på Windows-frågan om administratör.",
        "FIX_DECLINED": "Du sa nej till administratör. F.I.X.A.R. körs utan admin.",
        "FIX_EXIT": "F.I.X.A.R. avslutades med kod",
    },
    "en": {
        "HELLO": "D.A.G.A.G.: fetching D.U.B.A.R. (Diagnostic Utility Before Admin Resolution) from the box and checking this computer. Nothing is changed. Do not close this window.",
        "GET": "Fetching D.U.B.A.R. from D.A.G.A.G. (please wait)",
        "RUN": "D.U.B.A.R. is checking the computer. This can take a few minutes...",
        "SEND": "Sending the result to D.A.G.A.G. (please wait)",
        "DONE": "Done - look in the web browser.",
        "PRESS": "Press any key to close this window.",
        "FAIL_GET": "Could not fetch D.U.B.A.R. from D.A.G.A.G.",
        "FAIL_RUN": "D.U.B.A.R. could not be run.",
        "FAIL_FIND": "Found no report from D.U.B.A.R.",
        "FAIL_SEND": "Could not send the result to D.A.G.A.G.",
        "SHOW": "Show this screen to IT.",
        "FIX_HELLO": "F.I.X.A.R. can now suggest fixes. You answer Yes or No in the web browser, not here. Nothing runs without your Yes.",
        "FIX_UAC": "Windows now asks whether F.I.X.A.R. may start as administrator (some fixes need it). If you say No, F.I.X.A.R. runs without admin and skips those fixes.",
        "FIX_NOUAC": "F.I.X.A.R. starts without administrator rights. Fixes that need admin are skipped.",
        "FIX_MISSING": "F.I.X.A.R. is not in the package from D.A.G.A.G., so no fixes are offered. The report was still sent.",
        "FIX_DONE": "F.I.X.A.R. is done.",
        "FIX_CHECK": "F.I.X.A.R. is checking whether anything can be fixed (changes nothing)...",
        "FIX_NOTHING": "Nothing to fix: F.I.X.A.R. found nothing it can fix automatically.",
        "FIX_ERR": "F.I.X.A.R. could not run:",
        "FIX_WAITADMIN": "Waiting for you to answer the Windows administrator question.",
        "FIX_DECLINED": "You said no to administrator. F.I.X.A.R. runs without admin.",
        "FIX_EXIT": "F.I.X.A.R. ended with code",
    },
}

_CMD_HEAD = """\
@echo off
chcp 65001 >nul
title D.A.G.A.G.
REM D.A.G.A.G.: hämtar D.U.B.A.R. från D.A.G.A.G.-lådan (@@IP@@), kör den på den här datorn och skickar resultatet tillbaka.
REM Inget ändras på datorn utöver mappen %TEMP%\\Dagag-@@PREFIX@@ och D.U.B.A.R.:s egen rapport.
REM PowerShell-koden ligger längst ner i den här filen, efter raden med PS-BODY, och går att läsa i Anteckningar.
set "DAGAG_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "& ([scriptblock]::Create(([IO.File]::ReadAllText($env:DAGAG_SELF, [Text.Encoding]::UTF8) -split '(?m)^#PS-BODY#\\r?$')[1]))"
exit /b %ERRORLEVEL%
#PS-BODY#
"""

_PS_BODY = """\
# D.A.G.A.G. startprogram för Windows. Skapat av D.A.G.A.G.-lådan; alla värden nedan är kontrollerade av lådan.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$base  = 'http://@@IP@@:@@PORT@@/pc'
$token = '@@TOKEN@@'
$work  = Join-Path $env:TEMP 'Dagag-@@PREFIX@@'
$start = Get-Date

function Wait-Key {
    Write-Host '@@PRESS@@'
    try { [void][Console]::ReadKey($true) } catch { Start-Sleep -Seconds 30 }
}
function Err($e) {
    if ($e.ErrorDetails -and $e.ErrorDetails.Message) { $e.ErrorDetails.Message } else { $e.Exception.Message }
}
function Stop-Here([string]$what, [string]$why) {
    Write-Host ''
    Write-Host ($what + ' ' + $why) -ForegroundColor Red
    Write-Host '@@SHOW@@'
    Wait-Key
    exit 1
}

Write-Host '@@HELLO@@'

# 1. Hämta D.U.B.A.R. från lådan och packa upp i %TEMP%
Write-Host '@@GET@@'
try {
    if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
    New-Item -ItemType Directory -Path $work | Out-Null
    $zip = Join-Path $work 'dubar.zip'
    Invoke-WebRequest -UseBasicParsing -Uri ($base + '/bundle/' + $token + '.zip') -OutFile $zip
    Expand-Archive -LiteralPath $zip -DestinationPath $work -Force
} catch { Stop-Here '@@FAIL_GET@@' (Err $_) }

# 2. Kör D.U.B.A.R. (läser bara av datorn)
$params = @{ NoOpen = $true; Symptom = '@@SYMPTOM@@'; Lang = '@@LANG@@'; DirectCable = @@DIRECTPS@@ }
@@STARTLINE@@
Write-Host '@@RUN@@'
# 2>$null: vissa Windows-kommandon (t.ex. diskstatistik utan admin) skriver röda fel trots att D.U.B.A.R.
# hoppar över kollen. Felen hamnar ändå i rapporten som 'Kräver admin', så de visas inte i fönstret.
try { & (Join-Path $work 'windows\\Dubar.ps1') @params 2>$null } catch { Stop-Here '@@FAIL_RUN@@' (Err $_) }

# 3. Leta upp nyaste results.json som skrevs efter starten
$desk = [Environment]::GetFolderPath('Desktop')
$found = @($work, (Join-Path $desk 'Dubar-reports'), (Join-Path $desk 'Dubar-rapporter')) |
    Where-Object { Test-Path -LiteralPath $_ } |
    ForEach-Object { Get-ChildItem -LiteralPath $_ -Filter 'results.json' -Recurse -File -ErrorAction SilentlyContinue } |
    Where-Object { $_.LastWriteTime -ge $start } |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $found) { Stop-Here '@@FAIL_FIND@@' '' }
$dir = $found.DirectoryName
$sumFile = @('sammanfattning.txt', 'summary.txt') | ForEach-Object { Join-Path $dir $_ } |
    Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
$summary = ''
if ($sumFile) { $summary = [IO.File]::ReadAllText($sumFile, [Text.Encoding]::UTF8) }

# 4. Skicka resultatet till lådan
Write-Host '@@SEND@@'
try {
    $raw  = [IO.File]::ReadAllText($found.FullName, [Text.Encoding]::UTF8).TrimStart([char]0xFEFF)
    $json = '{"results":' + $raw + ',"summary":' + (ConvertTo-Json -InputObject $summary) + '}'
    Invoke-WebRequest -UseBasicParsing -Uri ($base + '/upload') -Method Post -ContentType 'application/json; charset=utf-8' `
        -Headers @{ 'X-Dagag-Token' = $token } -Body ([Text.Encoding]::UTF8.GetBytes($json)) | Out-Null
} catch { Stop-Here '@@FAIL_SEND@@' (Err $_) }

@@FIXARBLOCK@@
Write-Host ''
Write-Host '@@DONE@@' -ForegroundColor Green
Wait-Key
"""

# Bara med om personen valt F.I.X.A.R. på sidan (Params.fixar). Konstant text: ingen del kommer från förfrågan
# utöver de redan kontrollerade platshållarna (IP, port, token, språk). Fixarna körs av F.I.X.A.R. först när
# personen svarar Ja i webbläsaren; startprogrammet skickar inga kommandon.
_PS_FIXAR = """\
# 5. F.I.X.A.R. (valdes på sidan): föreslår fixar som du svarar Ja eller Nej på i webbläsaren
$fixar = Join-Path $work 'fixar\\FIXAR.ps1'
$fixlib = Join-Path $work 'fixar\\fixar-library.json'
# Lägeshändelse till lådan (visas på sidan). Får aldrig stoppa något.
function Send-FixStatus([string]$Stage, [string]$Text) {
    try {
        if ($Text.Length -gt 200) { $Text = $Text.Substring(0, 197) + '...' }
        $b = ConvertTo-Json -Compress -InputObject @{ type = 'status'; stage = $Stage; text = $Text }
        Invoke-WebRequest -UseBasicParsing -Uri ($base + '/fixar/log') -Method Post -ContentType 'application/json; charset=utf-8' `
            -Headers @{ 'X-Dagag-Token' = $token } -Body ([Text.Encoding]::UTF8.GetBytes($b)) | Out-Null
    } catch { }
}
if (-not ((Test-Path -LiteralPath $fixar) -and (Test-Path -LiteralPath $fixlib))) {
    Write-Host ''
    Write-Host '@@FIX_MISSING@@' -ForegroundColor Yellow
} else {
    Write-Host ''
    Write-Host '@@FIX_HELLO@@' -ForegroundColor Cyan
    $fixList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $fixar, '-Report', $found.FullName,
        '-Library', $fixlib, '-Lang', '@@LANG@@', '-PinUrl', 'http://@@IP@@:@@PORT@@', '-Token', $token)
    # Start-Process skarvar bara ihop argumenten med mellanslag: citera de som har mellanslag (t.ex. sökvägar).
    $fixQuoted = @($fixList | ForEach-Object { if ($_ -match '\\s') { '"' + $_ + '"' } else { $_ } })
    # Först en koll utan admin som inte kör något: finns det något att fixa alls? (10 = inget, 11 = något, 3 = fel)
    Write-Host '@@FIX_CHECK@@'
    $keep = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $chkOut = @(& powershell.exe @fixList '-Check' 2>&1)
    $chkCode = $LASTEXITCODE
    $ErrorActionPreference = $keep
    $chkJson = $chkOut | Where-Object { $_ -is [string] -and $_.TrimStart().StartsWith('{') } | Select-Object -Last 1
    $chkErr = (@($chkOut | Where-Object { $_ -isnot [string] } | ForEach-Object { $_.ToString() }) -join ' ').Trim()
    if ($chkCode -eq 10) {
        Write-Host '@@FIX_NOTHING@@' -ForegroundColor Green
    } elseif ($chkCode -ne 11) {
        Write-Host ('@@FIX_ERR@@ (' + $chkCode + ') ' + $chkErr) -ForegroundColor Red
        Send-FixStatus 'error' ('@@FIX_ERR@@ (' + $chkCode + ') ' + $chkErr)
    } else {
        $needAdmin = $true
        try { $needAdmin = [bool](ConvertFrom-Json -InputObject $chkJson).needs_admin } catch { }
        $fixRan = $false
        if ($needAdmin) {
            Send-FixStatus 'waiting_admin' '@@FIX_WAITADMIN@@'
            Write-Host '@@FIX_UAC@@'
            try {
                $proc = Start-Process -FilePath 'powershell.exe' -ArgumentList $fixQuoted -Verb RunAs -Wait -PassThru
                $fixRan = $true
                Write-Host ('@@FIX_EXIT@@ ' + $proc.ExitCode)
            } catch {
                # UAC avvisades (eller gick inte att visa): kör F.I.X.A.R. utan admin i det här fönstret.
                Write-Host '@@FIX_NOUAC@@' -ForegroundColor Yellow
                Send-FixStatus 'admin_declined' '@@FIX_DECLINED@@'
            }
        }
        if (-not $fixRan) {
            & powershell.exe @fixList
            Write-Host ('@@FIX_EXIT@@ ' + $LASTEXITCODE)
        }
    }
    Write-Host '@@FIX_DONE@@' -ForegroundColor Green
}
"""

_SH = """\
#!/bin/bash
# D.A.G.A.G. startprogram för Mac/Linux. Skapat av D.A.G.A.G.-lådan; alla värden nedan är kontrollerade av lådan.
# Hämtar D.U.B.A.R. från lådan, kör den (läser bara av datorn) och skickar resultatet tillbaka.
# Inget ändras på datorn utöver mappen Dagag-@@PREFIX@@ i den tillfälliga katalogen och D.U.B.A.R.:s egen rapport.
BASE='http://@@IP@@:@@PORT@@/pc'
TOKEN='@@TOKEN@@'
WORK="${TMPDIR:-/tmp}/Dagag-@@PREFIX@@"

fail() { echo; echo "$1 $2"; echo '@@SHOW@@'; exit 1; }

echo '@@HELLO@@'

# 1. Hämta D.U.B.A.R. från lådan och packa upp
echo '@@GET@@'
rm -rf "$WORK" && mkdir -p "$WORK" || fail '@@FAIL_GET@@' ''
curl -fsS "$BASE/bundle/$TOKEN.zip" -o "$WORK/dubar.zip" || fail '@@FAIL_GET@@' ''
if command -v unzip >/dev/null 2>&1; then
  unzip -oq "$WORK/dubar.zip" -d "$WORK" || fail '@@FAIL_GET@@' ''
elif command -v python3 >/dev/null 2>&1; then
  python3 -m zipfile -e "$WORK/dubar.zip" "$WORK" || fail '@@FAIL_GET@@' ''
else
  fail '@@FAIL_GET@@' 'unzip saknas'
fi

# 2. Kör D.U.B.A.R.
SD=''
@@STARTLINE@@
touch "$WORK/.start"
echo '@@RUN@@'
# D.U.B.A.R. avslutar med 0 = OK, 1 = varningar, 2 = fel. Allt annat betyder att den inte kunde köras klart.
RC=0
if [ -n "$SD" ]; then
  bash "$WORK/mac-linux/dubar.sh" --no-open @@DIRECTSH@@--lang '@@LANG@@' '@@SYMPTOM@@' "$SD" </dev/null || RC=$?
else
  bash "$WORK/mac-linux/dubar.sh" --no-open @@DIRECTSH@@--lang '@@LANG@@' '@@SYMPTOM@@' </dev/null || RC=$?
fi
[ "$RC" -le 2 ] || fail '@@FAIL_RUN@@' "(kod $RC)"

# 3. Leta upp nyaste results.json som skrevs efter starten
FOUND=''
while IFS= read -r f; do
  if [ -z "$FOUND" ] || [ "$f" -nt "$FOUND" ]; then FOUND="$f"; fi
done < <(find "$WORK" -name results.json -newer "$WORK/.start" 2>/dev/null)
# Bara om rapporten inte hamnade bredvid D.U.B.A.R.: leta på skrivbordet. (På Mac kan det ge en
# fråga om åtkomst till Skrivbordet, därför först här.)
if [ -z "$FOUND" ]; then
  while IFS= read -r f; do
    if [ -z "$FOUND" ] || [ "$f" -nt "$FOUND" ]; then FOUND="$f"; fi
  done < <(find "$HOME/Desktop/Dubar-reports" "$HOME/Desktop/Dubar-rapporter" "$HOME/Dubar-reports" "$HOME/Dubar-rapporter" \\
             -name results.json -newer "$WORK/.start" 2>/dev/null)
fi
[ -n "$FOUND" ] || fail '@@FAIL_FIND@@' ''
DIR=$(dirname "$FOUND")
SUM=''
for n in sammanfattning.txt summary.txt; do
  if [ -f "$DIR/$n" ]; then SUM="$DIR/$n"; break; fi
done

# 4. Skicka resultatet till lådan
echo '@@SEND@@'
BODY="$WORK/upload.json"
{
  printf '{"results":'
  cat "$FOUND"
  printf ',"summary":"'
  if [ -n "$SUM" ]; then
    tr '\\t\\r' '  ' < "$SUM" | tr -d '\\000-\\010\\013\\014\\016-\\037' | sed -e 's/\\\\/\\\\\\\\/g' -e 's/"/\\\\"/g' \\
      | awk 'NR>1 { printf "\\\\n" } { printf "%s", $0 }'
  fi
  printf '"}'
} > "$BODY"
CODE=$(curl -sS -o "$WORK/response.txt" -w '%{http_code}' -X POST -H 'Content-Type: application/json' \\
         -H "X-Dagag-Token: $TOKEN" --data-binary @"$BODY" "$BASE/upload") || fail '@@FAIL_SEND@@' ''
[ "$CODE" = 200 ] || fail '@@FAIL_SEND@@' "($CODE) $(cat "$WORK/response.txt")"

echo
echo '@@DONE@@'
"""

_PS_START = {
    "": "",
    "today": "$params.StartDate = (Get-Date).ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture)",
    "yesterday": "$params.StartDate = (Get-Date).AddDays(-1).ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture)",
    "week": "$params.StartDate = (Get-Date).AddDays(-7).ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture)",
}
_SH_START = {
    "": "",
    "today": "SD=$(date +%Y-%m-%d)",
    "yesterday": "SD=$(date -d '1 day ago' +%Y-%m-%d 2>/dev/null || date -v-1d +%Y-%m-%d)",
    "week": "SD=$(date -d '7 days ago' +%Y-%m-%d 2>/dev/null || date -v-7d +%Y-%m-%d)",
}

_PLACEHOLDER_RE = re.compile(r"@@[A-Z_]+@@")


def _fill(template: str, values: dict[str, str]) -> str:
    text = template
    for key, value in values.items():
        text = text.replace(f"@@{key}@@", value)
    left = _PLACEHOLDER_RE.findall(text)
    if left:
        raise ValueError(f"platshållare utan värde: {sorted(set(left))}")
    return text


def _common_values(token: str, box_ip: str, port: int, p: Params, direct: bool = True) -> dict[str, str]:
    check_params(p)
    if not isinstance(token, str) or not _TOKEN_RE.match(token):
        raise ValueError("ogiltig token")
    try:
        ip = ipaddress.IPv4Address(box_ip)
    except ValueError as exc:
        raise ValueError("ogiltig IPv4-adress") from exc
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("ogiltigt portnummer")
    values = {"IP": str(ip), "PORT": str(port), "TOKEN": token, "PREFIX": token[:8],
              "SYMPTOM": ",".join(p.symptoms), "LANG": p.lang,
              # direktkabel: 169.254 och ingen DHCP är väntat. Via nätverket ska D.U.B.A.R. se DHCP-fel som fel.
              "DIRECTPS": "$true" if direct else "$false", "DIRECTSH": "--direct-cable " if direct else ""}
    values.update(_MESSAGES[p.lang])
    return values


def windows_cmd(token: str, box_ip: str, port: int, p: Params, direct: bool = True) -> str:
    """Texten i dagag-start.cmd, med CRLF-radslut. direct=False när datorn kommer via nätverket."""
    values = _common_values(token, box_ip, port, p, direct)
    values["STARTLINE"] = _PS_START.get(p.start) or (
        f"$params.StartDate = '{p.start}'" if p.start else "")
    # Mallen är en konstant; check_params har redan godkänt p.start (datum eller ett av tre ord).
    body = _PS_BODY.replace("@@FIXARBLOCK@@\n", _PS_FIXAR if p.fixar else "")
    text = _fill(_CMD_HEAD + body, values)
    return text.replace("\r\n", "\n").replace("\n", "\r\n")


def unix_sh(token: str, box_ip: str, port: int, p: Params, direct: bool = True) -> str:
    """Texten i dagag-start.sh (LF). direct=False när datorn kommer via nätverket."""
    values = _common_values(token, box_ip, port, p, direct)
    values["STARTLINE"] = _SH_START.get(p.start) or (f"SD='{p.start}'" if p.start else "")
    return _fill(_SH, values)
