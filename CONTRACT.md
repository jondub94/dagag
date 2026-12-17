# Dagag – Implementeringskontrakt för AI-agent (v3.0)

> Detta dokument är ett kontrakt, inte en önskelista. Läs hela innan du skriver kod. Följ besluten exakt. Om något är otydligt: fråga enligt sektion 22, gissa inte.

**Dagag = Diagnostic And General Administration Grid.** En bärbar diagnoslåda för IT-tekniker med två lägen: den testar nätverksuttag, och den analyserar datorer som kopplas direkt till den med nätverkskabel. Maskot: en pixel-kantarell som heter Dagag (sektion 13).

Version 2.1 granskades av tre oberoende granskare (säkerhet, plattform, spec/testbarhet) i två rundor; se `docs/REVIEW-2026-11-19.md`. Version 3.0 lägger till datorläget (sektion 12b) och telefonläget (sektion 12c) och är **inte** granskad på samma sätt ännu.

---

## 0. Din roll och dina gränser

**Namnregel:** "DUBAR" och "Dagag"/"DAGAG" får aldrig stå ensamma i text som användare ser (webbsidor, startfilernas utskrifter, CLI-utskrifter, rapporthuvuden, hjälptext). Skriv "D.U.B.A.R." eller "Diagnostic Utility Before Admin Resolution" respektive "D.A.G.A.G." eller "Diagnostic And General Administration Grid"; fullt namn första gången på en skärm och i titlar/rapporthuvuden, förkortningen med punkter i övrigt. Gäller inte identifierare, filnamn och sökvägar, HTTP-huvuden, JSON-nycklar/-värden (t.ex. `"tool": "DUBAR"`) eller kommandon användaren skriver.

**Manualregel:** varje ändring av programmet som påverkar hur Pin används (kommandon, adresser, flöden, kortkommandon, installation) ska också föras in i användarmanualen: källan är `docs/manual/build.py`. Bygg om manualen och publicera den på samma ställen som förut (manual-artefakten, en egen kopia och `dagag/web/static/manual/index.html`, som Pin visar på `/manual`). Ingen ändring behövs om inget synligt för användaren ändrats.

Du är implementationsagent för Dagag. Målplattform: Raspberry Pi 2 Model B v1.1 (4× Cortex-A7 900 MHz, ARMv7/armhf, 1 GB RAM, 100 Mbps Ethernet `eth0` via USB-chippet smsc95xx, inget wifi, ingen RTC), 32 GB A1 microSD, **Raspberry Pi OS Lite 32-bit (Trixie, Debian 13)**.

**Du får:**
- Skapa filer enligt strukturen i sektion 4
- Skriva Python-kod som fungerar på Python 3.11 och senare (Trixie har 3.13)
- Skriva pytest-tester
- Skriva systemd-units, udev-regler, nftables- och andra konfigurationsfiler under `deploy/`, som människan installerar

**Du får inte:**
- Lägga till Python-beroenden utöver `flask` och `waitress` (runtime) och `pytest` (dev). Allt annat: stdlib.
- Använda `shell=True`, `os.system`, `os.popen`, `eval`, `exec` eller `pickle` på extern data
- Importera `subprocess` utanför `dagag/core/safe_exec.py`, eller `socket` utanför `dagag/core/net.py`
- Installera systempaket, ändra systemfiler eller köra något som root. Det gör människan enligt `deploy/INSTALL.md`.
- Ändra databasschemat utan att uppdatera `schema.sql` och lägga till en migration
- Bygga något under "Utanför v1" (sektion 2)
- Lägga logik i Flask-vyer eller CLI-kod. Vyer och CLI anropar funktioner i `dagag/`.

**Du måste:**
- Köra alla externa kommandon via `safe_exec` (sektion 6) och all socket-trafik via `core/net.py`
- Sanera all data som kommer från nätet (sektion 7.2)
- Returnera testresultat enligt sektion 7
- Skriva tester för varje publik funktion (sektion 16)
- Hålla prestandabudgeten (sektion 15)

---

## 1. Vad Dagag är – och inte är

**Dagag är:** en låda teknikern tar med sig dit något strular. Den har två lägen, och samma nätverksport används för båda:

- **Uttagsläge:** kabeln sitter i ett vägguttag. Dagag kör automatiskt en diagnos av *just det uttaget* och visar resultatet på kortets ACT-lampa.
- **Datorläge:** kabeln går direkt till en dator (Windows, macOS eller Linux). Datorns webbläsare öppnar Dagag, Dagag delar ut DUBAR-analysen med rätt inställningar, DUBAR körs på datorn och skickar tillbaka sitt resultat, och Dagag visar rapporten med lösningsförslag i DUBAR-demons stil i datorns egen webbläsare (sektion 12b).

**Avläsning, i prioritetsordning:**
1. **ACT-lampan** – svaret på "funkar uttaget?" respektive "hittade analysen fel på datorn?"
2. **Datorns egen webbläsare** – i datorläget är datorn själv skärmen
3. **USB-sticka** – detaljerade rapporter, fungerar även när nätet är trasigt
4. **SSH + CLI** – för teknikern med laptop
5. **Admin-dashboard** – historik, avstängd som standard, kan slås på

**Dagag är inte:** en server, övervakningssystem, DNS-server, IDS eller containerplattform. Det övervakar ingenting över tid. Det åtgärdar ingenting – det diagnosticerar.

**Grundprinciper:**
1. Fungerar utan skärm, tangentbord och laptop.
2. Tål att strömmen dras utan nedstängning.
3. Gör så lite som möjligt på nätet det kopplas in i. Inga skanningar, inga LLDP-/CDP-utsändningar. Den trafik lådan skickar är listad i sektion 3.4.
4. Läcker inte data från en kunds nät till nästa kund (sektion 11, 12).

---

## 2. Omfång

### I v1

| Modul | Ansvar |
|---|---|
| **Diagnostik** | Länk, DHCP/IP, gateway, DNS, extern nåbarhet, switchport (LLDP/CDP) |
| **Fältläge** | Automatisk diagnos när kabeln kopplas in, LED-status |
| **Rapporter** | TXT + JSON per körning, USB-export, rensning (`purge`) |
| **Datorläge** | Dela ut DUBAR via kabel, ta emot `results.json`, visa rapport i DUBAR-demons stil (sektion 12b) |
| **Admin-dashboard** | Läs-only webbvy över historik, av som standard |
| **Knowledge Base** | Markdown-filer i `data/kb/`, sök och visning **endast i CLI** |

### Utanför v1 (bygg inte, föreslå som v2)

- Nätverksskanning (nmap), enhetsinventering, asset management, incidenthantering
- Aktiv upptäckt av falska DHCP-servrar (passiv visning av DHCP-server *finns* i v1)
- IPv6-diagnostik, captive portal-detektering, proxy-detektering
- Kontinuerlig övervakning
- GPIO, extern display, knappar, andra nätverksport, wifi-AP
- USB-gadget-läge (Pin som USB-enhet i datorn): går inte på Pi 2, kräver Pi Zero 2 W eller Pi 4/5
- Ändringar på datorn som analyseras: Dagag och DUBAR läser bara, de lagar inget
- Fjärrstyrning av datorer (WinRM, SSH in i datorn)
- Uppladdning av DUBAR:s rå-loggar och ZIP (bara `results.json` och sammanfattningen skickas i v1)
- Egen analyskod för datorn: all datoranalys görs av DUBAR
- Säkerhetsmodul (ufw/fail2ban-status)
- KB i dashboarden, markdown-rendering
- Kryptering av data i vila
- AI-integration (sektion 17 är en stub)
- Fleranvändarstöd, PDF-export

Om användaren ber om något av detta: svara "utanför v1 – föreslå som v2" och fortsätt.

---

## 3. Plattform och förutsättningar (människans ansvar)

Agenten skriver `deploy/INSTALL.md`. Människan följer den. Koden får anta att den är genomförd. **Ordningen i INSTALL.md är bindande: overlay aktiveras allra sist.** Allt som installeras efter att overlay är på försvinner vid omstart.

### 3.1 Grund (INSTALL.md del A – levereras i steg 1)

- Raspberry Pi OS Lite 32-bit (Trixie). Exakt version, kärna och Python-version noteras i `docs/PLATFORM.md`.
- Hostname `dagag`. Unika SSH-värdnycklar per låda (`rm /etc/ssh/ssh_host_*` + `ssh-keygen -A`). Fingeravtrycket noteras i `docs/PLATFORM.md`.
- Systempaket: `python3-venv`, `dnsutils`, `iputils-ping`, `iproute2`, `lldpd`, `avahi-daemon`, `nftables`, `linux-sysctl-defaults`, `fake-hwclock`. Under installationen även `tcpdump` (för verifiering).
- Systemanvändare `dagag` utan inloggningsskal, medlem i gruppen `_lldpd`.
- **Data-partition:** separat ext4-partition monterad på `/var/lib/dagag` med `nosuid,nodev,noexec,noatime`, fsck passno 2, ägd av `dagag:dagag` 0700.
- **Hemligheter:** `/etc/dagag/dagag.env`, ägd `root:dagag` 0640. Läses av systemd via `EnvironmentFile=`, aldrig via shell `source` eller Makefile-`include` (hashen innehåller `$`). Hemlig nyckel skapas per låda med `python3 -c 'import secrets;print(secrets.token_hex(32))'`. Lösenordshash behövs först i steg 5 och skapas då med `dagag-hash-password` (läser lösenord via `getpass`); admin-dashboarden förblir avstängd tills dess.
- **lldpd:** `/etc/default/lldpd` med `DAEMON_ARGS="-r -c"` (endast mottagning, CDP-mottagning på; aldrig `-cc`). Verifiera `sudo -u dagag lldpcli show neighbors`.
- **ping:** verifiera att `sysctl net.ipv4.ping_group_range` täcker gid för `dagag` och att `sudo -u dagag ping -c1 -i 0.2 <gateway>` fungerar.
- **NetworkManager** (via `nmcli`, som skriver tillbaka till `/etc/netplan/` på Trixie): `ipv4.dhcp-timeout infinity`, `connection.autoconnect-retries 0`, `ipv4.dhcp-send-hostname no`, `ipv6.method disabled`.
- **Link-local för datorläget:** när ingen DHCP svarar ska eth0 få en 169.254.x.x-adress inom 15 s efter `dhcp_wait_s`, utan att DHCP-försöken slutar. Mekanismen (NetworkManager `ipv4.link-local` eller `avahi-autoipd`) väljs och verifieras i steg 1 och skrivs in i `docs/PLATFORM.md`. Lådan får **aldrig** köra en DHCP-server.
- **DUBAR:** en kopia av DUBAR-repot på en låst tagg i `/opt/dagag/dubar/` (ägd av root, läsbar för `dagag`). Taggen noteras i `docs/PLATFORM.md`.
- **fake-hwclock:** `FILE=/var/lib/dagag/fake-hwclock.data`.
- **cloud-init:** `touch /etc/cloud/cloud-init.disabled`.
- **Nätaggregat:** officiellt eller minst 2 A. Svagt aggregat + USB-sticka kan ge omstart.

### 3.2 Härdning (INSTALL.md del B – levereras i steg 3)

- **nftables** (`deploy/nftables.conf`, statisk): inkommande `policy drop`; tillåt `ct state established,related`, `iif lo`, tcp 22, tcp 8080, udp 5353, udp 68. `systemctl enable nftables`.
- **sshd:** `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin no`, `AllowUsers <tekniker>`, `MaxAuthTries 3`, `LoginGraceTime 20`. Ta bort `/etc/sudoers.d/010_pi-nopasswd` (sudo kräver lösenord).
- **avahi:** `allow-interfaces=eth0`, `publish-hinfo=no`, `publish-workstation=no`, inga filer i `/etc/avahi/services/`.
- **Stäng av:** `apt-daily.timer`, `apt-daily-upgrade.timer`.
- **journald:** `Storage=volatile`, `RuntimeMaxUse=16M`.
- **udev:** `deploy/udev/90-dagag-led.rules` ger gruppen `dagag` skrivrätt till **endast** `trigger` och `brightness` för ACT-lampan (`ACTION=="add|change"`). `delay_on`/`delay_off` används inte (skapas dynamiskt av kärnan som root).
- **systemd-hårdning:** se sektion 3.3.
- **Overlay, allra sist:** `overlayroot=tmpfs:recurse=0` i `/etc/overlayroot.local.conf` (inte bara raspi-config, vars standard `recurse=1` gör även data-partitionen flyktig). Skrivskydda även boot-partitionen.
- **Verifiering efter omstart med overlay på** (resultat sparas i `docs/PLATFORM.md`):
  - `findmnt /var/lib/dagag` → ext4, rw, inte overlay
  - `nft list ruleset` och `ip -6 addr show eth0` (ingen IPv6) stämmer
  - `ss -tulpn` visar bara 22, 5353 och 8080
  - 5 min `tcpdump -i eth0` i vila visar bara DHCP, ARP, mDNS och NTP; ingen LLDP (`ether proto 0x88cc`) från lådans egen MAC
  - LED och ping fungerar med tjänsternas hårdning aktiv

**Lådan kopplas inte in på kundnät förrän del B är klar och verifierad.**

### 3.3 systemd-hårdning

Gemensamt för `dagag-field.service` och `dagag-web.service`:

```ini
User=dagag
Group=dagag
UMask=0077
EnvironmentFile=/etc/dagag/dagag.env
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/var/lib/dagag
RuntimeDirectory=dagag
RuntimeDirectoryPreserve=yes
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
RestrictSUIDSGID=yes
RestrictRealtime=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
SystemCallArchitectures=native
SystemCallFilter=@system-service
CapabilityBoundingSet=
AmbientCapabilities=
```

- `dagag-field`: `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX AF_NETLINK`. **Inte** `ProtectKernelTunables` (gör `/sys` skrivskyddat → LED slutar fungera). `After=lldpd.service NetworkManager.service`, **inte** `network-online.target` (blockerar uppstart utan kabel).
- `dagag-web`: `RestrictAddressFamilies=AF_INET AF_UNIX AF_NETLINK` (`AF_NETLINK` för `ip -j addr` i datorlägets kontroll), `ProtectKernelTunables=yes`, `MemoryMax=128M`.

Om ett direktiv bevisligen bryter LED, ping, netlink eller lldpcli på Pin: ta bort just det direktivet, notera varför i `docs/PLATFORM.md`, rapportera till användaren.

### 3.4 Trafik lådan skickar ut

DHCP (utan hostname), ARP, mDNS på eth0, NTP (krävs för klockan), samt diagnosens egna paket (ping, DNS, TCP-connect). I datorläget dessutom HTTP-svar till datorn på kabeln. Inget annat. LLDP/CDP tas bara emot.

---

## 4. Filstruktur (skapa exakt denna)

```text
dagag/                          # repo-rot
├── CONTRACT.md
├── README.md
├── Makefile                    # init, test, lint, measure, fixtures
├── pyproject.toml              # paket + entrypoints `dagag`, `dagag-hash-password`
├── requirements.txt            # flask, waitress + deras beroenden, låsta med ==
├── requirements-dev.txt        # pytest
├── .env.example
├── .gitignore                  # .env, var/, __pycache__
├── schema.sql
├── dagag/
│   ├── __init__.py             # __version__
│   ├── config.py               # läser env + settings, validerar
│   ├── paths.py                # alla sökvägar, överstyrbara (se 5.3)
│   ├── sanitize.py             # sanering av nätdata
│   ├── core/
│   │   ├── safe_exec.py        # ENDA vägen till subprocess
│   │   ├── net.py              # ENDA vägen till socket (tcp_connect)
│   │   ├── db.py               # anslutning, init, migrationer, räknar commits
│   │   ├── sysfs.py            # läser /sys/class/net, skriver LED
│   │   ├── atomic.py           # atomisk filskrivning
│   │   ├── lock.py             # flock för diagnoser
│   │   ├── auth.py             # admin-login, sessioner
│   │   └── ai.py               # stub
│   ├── parsers/                # rena funktioner: text/JSON in → dict ut
│   │   ├── ip.py               # `ip -j addr`, `ip -j route`
│   │   ├── ping.py
│   │   ├── dig.py
│   │   ├── lldp.py             # `lldpcli -f json0 ...`
│   │   ├── nmcli.py            # DHCP4-info
│   │   └── resolv.py           # /etc/resolv.conf
│   ├── diagnostics/
│   │   ├── tests.py            # ett test per funktion
│   │   ├── runner.py           # sekvens + SKIP-logik
│   │   └── summary.py          # overall, slutsats, åtgärder
│   ├── field/
│   │   ├── watcher.py          # bevakar carrier, startar diagnos
│   │   └── led.py              # LED-mönster, mjukvarublink
│   ├── reports/
│   │   ├── render.py           # TXT, CSV, JSON
│   │   ├── retention.py        # gallring + purge
│   │   └── usb_export.py
│   ├── pc/                     # datorläget (sektion 12b)
│   │   ├── mode.py             # är vi i datorläge? (link-local, klientadress)
│   │   ├── tokens.py           # engångstoken per nedladdning
│   │   ├── bundle.py           # bygger DUBAR-zip med startfil per OS
│   │   ├── validate.py         # kontrollerar results.json mot DUBAR-schemat
│   │   ├── fixar.py            # F.I.X.A.R.: kontroll av förslag/logg, förslag i minnet, ja/nej (12b.9)
│   │   └── receive.py          # tar emot, sparar, sätter LED
│   ├── kb/
│   │   └── kb.py
│   ├── mascot/
│   │   ├── ansi.py             # en terminalkantarell, utbytbar ansiktsrad
│   │   └── poses.py            # status → pose
│   ├── cli/
│   │   ├── main.py             # argparse, lata importer
│   │   └── hash_password.py
│   └── web/
│       ├── app.py              # Flask app factory
│       ├── templates/          # admin-dashboard + pc.html (datorläget)
│       └── static/
│           ├── css/dagag.css
│           ├── css/pc.css      # DUBAR-demons CRT-stil
│           ├── js/dagag.js
│           ├── js/pc.js        # datorlägets vyer
│           ├── fonts/vt323.woff2
│           └── mascot/         # dagag-<pose>.png
├── data/
│   └── kb/                     # *.md, levereras med repot
├── deploy/
│   ├── INSTALL.md              # del A (steg 1), del B (steg 3), uppdateringsrutin
│   ├── systemd/
│   │   ├── dagag-field.service
│   │   ├── dagag-web.service
│   │   └── dagag-usb-export@.service
│   ├── udev/
│   │   ├── 90-dagag-led.rules
│   │   └── 91-dagag-usb.rules
│   ├── default-lldpd           # → /etc/default/lldpd
│   ├── nftables.conf
│   ├── overlayroot.local.conf
│   └── avahi-daemon.conf.patch
├── docs/
│   ├── PLATFORM.md
│   ├── REVIEW-2026-11-19.md
│   ├── DUBAR-UPLOAD.md         # ändringen som behövs i DUBAR-repot (sektion 12b.7)
│   └── design/
│       └── dubar-demo-template.html   # förlagan för datorlägets utseende
└── tests/
    ├── fixtures/               # riktig output från Pin (+ synthetic_*)
    │   └── dubar/              # riktiga results.json från DUBAR (Windows, macOS, Linux)
    └── test_*.py
```

**Runtime-data**, under `DAGAG_DATA_DIR` (standard `/var/lib/dagag`, i utveckling `./var`):

```text
/var/lib/dagag/
├── dagag.db
├── fake-hwclock.data
├── reports/                    # run-<id 6 siffror>-YYYYMMDD-HHMMSS.{txt,json}
└── state/
    └── last_run.json
/run/dagag/                     # tmpfs (RuntimeDirectory)
├── diagnose.lock
└── led_override.json
```

---

## 5. Konfiguration

### 5.1 `/etc/dagag/dagag.env`

```text
DAGAG_DATA_DIR=/var/lib/dagag
DAGAG_ADMIN_USER=admin
DAGAG_ADMIN_PASSWORD_HASH=scrypt:...
DAGAG_SECRET_KEY=<64 hex-tecken>
DAGAG_BIND_HOST=0.0.0.0
DAGAG_BIND_PORT=8080
```

`config.py` vägrar aktivera admin-dashboarden om `DAGAG_SECRET_KEY` är kortare än 32 byte eller samma som i `.env.example`, eller om hashen inte börjar med `scrypt:` (fel loggas, datorläget körs ändå; se sektion 18). CLI och watcher behöver inte dessa värden.

### 5.2 `settings`-tabellen

Ändras via `dagag settings set`. Standardvärden sätts vid `make init`:

| Nyckel | Standard | Betydelse |
|---|---|---|
| `interface` | `eth0` | Interface som diagnosticeras |
| `dns_test_name` | `example.com` | Namn som slås upp |
| `external_ping_ip` | `1.1.1.1` | Extern IP för ICMP |
| `external_tcp_target` | `1.1.1.1:443` | Extern TCP-test |
| `extra_dns_servers` | `1.1.1.1,8.8.8.8` | Används endast av `diagnose dns` |
| `dhcp_wait_s` | `45` | Max väntan på IPv4 från länk-upp (täcker STP utan portfast) |
| `lldp_wait_s` | `65` | Max väntan på LLDP/CDP från länk-upp (CDP skickas var 60:e s) |
| `gateway_ping_count` | `10` | Paket mot gateway |
| `latency_warn_ms` | `20` | WARN-gräns gateway-latens |
| `loss_warn_pct` | `1` | WARN-gräns paketförlust |
| `loss_fail_pct` | `20` | FAIL-gräns paketförlust |
| `retention_runs` | `500` | Max antal sparade körningar (DB + filer + audit-rader per körning) |
| `web_enabled` | `0` | Admin-dashboarden på (1) eller av (0). Påverkar inte datorläget. |
| `pc_mode_enabled` | `1` | Datorläget på (1) eller av (0) |
| `pc_token_ttl_s` | `1800` | Hur länge en nedladdad DUBAR-startfil får ladda upp |
| `pc_max_upload_kb` | `2048` | Största tillåtna uppladdning |
| `last_exported_id` | `0` | Sätts av USB-exporten |

Värden valideras vid läsning och vid `set`. Ogiltigt värde → tydligt fel, exitkod 3.

### 5.3 Sökvägar

`paths.py` exponerar `DATA_DIR`, `RUN_DIR`, `SYSFS_NET_ROOT` (`/sys/class/net`), `LEDS_ROOT` (`/sys/class/leds`), `RESOLV_CONF`, `TIMESYNC_FLAG` (`/run/systemd/timesync/synchronized`), `BOOT_ID` (`/proc/sys/kernel/random/boot_id`). Var och en kan överstyras med `DAGAG_<NAMN>`. Det används av tester; i produktion sätts inga överstyrningar.

---

## 6. `safe_exec` och `net`

### 6.1 Princip

Anroparen skickar **aldrig** egna argument. Varje tillåten operation är en egen funktion som bygger argv själv från validerade parametrar.

```python
# dagag/core/safe_exec.py
def ip_addr(interface: str) -> ExecResult      # ip -j addr show dev <iface>
def ip_route() -> ExecResult                   # ip -j route show
def ping(target: str, count: int = 4,
         interval_s: float = 0.2, wait_s: int = 2) -> ExecResult
def dig(name: str, server: str | None = None,
        timeout_s: int = 3, tries: int = 1) -> ExecResult   # dig -r +time= +tries= ...
def lldp_neighbors(interface: str) -> ExecResult
        # lldpcli -f json0 show neighbors ports <iface> details
def nm_dhcp4(interface: str) -> ExecResult     # nmcli -t -f DHCP4 device show <iface>

# dagag/core/net.py
def tcp_connect(host: str, port: int, timeout_s: float = 3.0) -> ExecResult
```

### 6.2 Körning

- Binärer (`ip`, `ping`, `dig`, `lldpcli`, `nmcli`) slås upp en gång med `shutil.which`. Saknas en: `ok=False, error="unavailable: tool not installed: <namn>"`.
- `subprocess.run(argv, shell=False, capture_output=True, text=True, timeout=t, env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"})`.
- Timeout max 60 s.
- Känd behörighetsoutput ("Operation not permitted", "Permission denied", lldpcli socket-fel) ger `error="unavailable: <orsak>"`.
- `tcp_connect` validerar host och port enligt 6.3 och slår upp namn med `socket.getaddrinfo` (endast IPv4).

### 6.3 Validering

| Typ | Regel |
|---|---|
| IP | `ipaddress.ip_address()`, endast IPv4 i v1, ingen zon/scope. argv byggs av `str(ip_address(x))`, aldrig rå indata. |
| Hostname | Längd ≤ 253. Varje label `^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?$`. Sista labeln får inte vara bara siffror och får inte börja med `0x` (stoppar `999.999.999.999`, `127.1`, `0x7f000001`). |
| Target | IP eller hostname enligt ovan |
| Interface | `^[a-zA-Z0-9_.-]{1,15}$` och finns under `SYSFS_NET_ROOT` |
| Port | 1–65535 |
| Heltal | count 1–50, wait 1–10, timeout 1–60 |
| interval_s | 0.2–5.0 |

Inget värde från anroparen får börja med `-`. (Flaggor som safe_exec själv lägger till är inte anroparens värden.)

### 6.4 Returtyp

```python
@dataclass(frozen=True)
class ExecResult:
    ok: bool
    returncode: int      # -1 om ej kört
    stdout: str
    stderr: str
    error: str | None    # "validation: ...", "timeout", "unavailable: ..."
    duration_ms: int
    argv: tuple[str, ...]
```

Kastar **aldrig** exception till anroparen. Anrop samlas per diagnoskörning och skrivs till `audit_log` i samma transaktion som körningen (sektion 14).

---

## 7. Diagnostik-kontrakt

### 7.1 Testresultat

```python
{
    "name": str,          # "link", "dhcp", ...
    "label": str,         # "Länk"
    "status": str,        # "PASS" | "WARN" | "FAIL" | "SKIP"
    "reason": str | None, # fast kod, se 7.4
    "skip_reason": str | None,  # "dependency" | "unavailable" | "no_data"
    "detail": str,        # en rad
    "metrics": dict,
    "duration_ms": int,
}
```

Parsning sker i `dagag/parsers/`. Testfunktion = anropa `safe_exec`/`net`/`sysfs` → parser → bedöm.

### 7.2 Sanering av nätdata

Alla strängar som kommer från nätet (LLDP/CDP-fält, DNS-svar, DHCP-info, sökdomäner) saneras i `sanitize.py` innan de lämnar parsern: C0/C1-kontrolltecken och DEL tas bort, max 128 tecken. Vid CSV-export får fält som börjar med `= + - @ \t \r` en apostrof först. Jinja autoescape är på; `|safe` är förbjudet.

### 7.3 `dagag diagnose network` – sekvens

`runner.run(link_up_monotonic: float | None, clock, sleep)`. Fältläget skickar tidpunkten för länk-upp. CLI skickar `None`: då väntar inget test, och LLDP läses en gång.

| # | name | Test | Källa | Bedömning | SKIP (dependency) om |
|---|---|---|---|---|---|
| 1 | `link` | Carrier, hastighet, duplex | sysfs | FAIL: ingen carrier. WARN: 10 Mbps eller half duplex. Okänd hastighet med carrier = PASS "hastighet okänd". | – |
| 2 | `dhcp` | IPv4-adress | `ip -j addr`, `nmcli` | FAIL `no_lease`: ingen IPv4 efter `dhcp_wait_s`. FAIL `apipa`: bara 169.254.x.x. PASS: adress + DHCP-server och lease i metrics om tillgängligt. | 1 FAIL |
| 3 | `gateway` | Default route | `ip -j route` | FAIL `no_route`. Flera default routes: lägst metric på `interface` väljs, övriga i metrics. | 2 FAIL |
| 4 | `dns_config` | DNS-servrar | `/etc/resolv.conf` | FAIL `no_servers` | 2 FAIL |
| 5 | `dns_lookup` | Uppslag av `dns_test_name` | `dig` | FAIL med reason `timeout` / `nxdomain` / `servfail` / `refused` / `no_answer` | 4 FAIL |
| 6 | `external_tcp` | TCP-connect `external_tcp_target` | `net.tcp_connect` | FAIL `timeout` / `refused` | 3 FAIL |
| 7 | `external_icmp` | Ping `external_ping_ip` (4 paket) | `ping` | WARN `no_reply` (aldrig FAIL – ICMP blockeras ofta) | 3 FAIL |
| 8 | `gateway_ping` | Ping gateway (`gateway_ping_count`) | `ping` | 100 % förlust: WARN `no_icmp` om test 6 PASS, annars FAIL `unreachable`. Förlust ≥ `loss_fail_pct`: FAIL `loss`. Förlust ≥ `loss_warn_pct` eller medel ≥ `latency_warn_ms`: WARN. | 3 FAIL |
| 9 | `switch_port` | LLDP/CDP: switch, port, VLAN | `lldpcli` | PASS om granne finns. Annars SKIP `no_data` med detail "ingen LLDP/CDP på N s (vanligt på ostyrda switchar)". | 1 FAIL |

**SKIP-regler:**
- `dependency`: förutsättning FAIL. Detail `"kräver <label>"`.
- `unavailable`: verktyg saknas eller saknar behörighet (`error` börjar med `unavailable:`). Detail namnger orsaken.
- `no_data`: endast test 9.

**Test 9 och tid:** `lldpd` samlar i bakgrunden. Test 9 körs sist. I fältläge pollas `lldpcli` var 5:e sekund tills granne finns eller `lldp_wait_s` gått sedan länk-upp.

### 7.4 Sammanfattning

```python
{
    "overall": str,             # "OK" | "DEGRADED" | "FAILED"
    "failures": list[str],
    "warnings": list[str],
    "skipped": list[str],
    "root_cause": str | None,   # name på första FAIL
    "conclusion": str,
    "recommended_actions": list[str],
}
```

- `FAILED`: minst en FAIL.
- `DEGRADED`: ingen FAIL, och minst en WARN **eller** minst en SKIP med `unavailable`.
- `OK`: allt annat. SKIP med `no_data` påverkar inte overall. SKIP med `dependency` kan bara finnas efter FAIL.
- Rotorsaken är **första** FAIL i sekvensen.
- Slutsatser och åtgärder kommer från en tabell i `summary.py` med nyckel `(name, reason)`. Inga fritt genererade texter. Säg aldrig "löst" eller "fixat".
- Obligatoriska kombinationsregler i tabellen:
  - `dhcp` FAIL och test 9 har granne → åtgärd nämner 802.1X, port security eller fel VLAN.
  - `dhcp` FAIL `no_lease` → åtgärd nämner STP portfast/edge på switchporten.
  - `dns_lookup` FAIL och `external_tcp` PASS → slutsats pekar på DNS, åtgärd `dagag diagnose dns`.
  - `external_tcp` FAIL och `dns_lookup` PASS → åtgärd nämner brandvägg eller proxykrav.
  - `gateway_ping` WARN `no_icmp` → detail "gateway svarar inte på ping, men internet nås".

### 7.5 Övriga diagnoser

- `dagag diagnose dns`: test 4, 5, plus `dns_lookup` mot varje server i `extra_dns_servers`. Konfigurerad resolver FAIL men extern PASS → slutsats pekar på lokal resolver eller brandvägg.
- `dagag diagnose gateway`: test 1, 2, 3, 8 (utan villkoret mot test 6: 100 % förlust = FAIL).
- `dagag diagnose server <host>`: validera → ping (4 paket) + `tcp_connect` till 22, 80, 443, 3389. `--port N` (upprepbar, max 10) ersätter standardportarna.

### 7.6 CLI-output

```text
[PASS] Länk: eth0 uppe, 100 Mbps full duplex
[PASS] DHCP: 192.168.1.42/24 från 192.168.1.1
[PASS] Gateway: 192.168.1.1
[PASS] DNS-servrar: 192.168.1.1
[FAIL] DNS-uppslag example.com: timeout efter 3000 ms
[PASS] TCP 1.1.1.1:443: ansluten på 14 ms
[WARN] Ping 1.1.1.1: inget svar (ICMP kan vara blockerat)
[PASS] Ping gateway: 1.2 ms, 0 % förlust
[PASS] Switchport: sw-kontor-02 Gi0/14, VLAN 20

SLUTSATS: DNS-uppslag misslyckas trots att internet nås via TCP.
ÅTGÄRD:
  - Kör: dagag diagnose dns
  - Kontrollera DNS-servern som DHCP delar ut (192.168.1.1)
```

Exitkoder: `0` OK, `1` FAILED, `2` DEGRADED, `3` användningsfel / ogiltigt mål / konfigfel / diagnos pågår redan.

---

## 8. Klocka och tid

Pi 2 saknar RTC och kör med overlay. Klockan kan stå fel tills NTP synkat, och NTP synkar inte på ett trasigt nät.

- Alla varaktigheter, väntetider och debounce mäts med `time.monotonic()`.
- Varje körning sparar `boot_id` och `clock_synced` (= `TIMESYNC_FLAG` finns).
- Sortering, "senaste" och gallring görs på `runs.id`, **aldrig** på tid.
- Rapporter och dashboard visar `(klocka ej synkad)` efter tiden när `clock_synced` är falsk.

---

## 9. Fältläge

`dagag-field.service` kör `dagag field watch` som `dagag`. Watchern importerar inte Flask.

1. Vid start: sätt LED `running`, läs och spara ACT-lampans nuvarande trigger (värdet inom `[ ]`).
2. Läs `SYSFS_NET_ROOT/<interface>/carrier` en gång per sekund. Inga skrivningar i loopen.
3. Vid carrier 0 → 1, eller carrier = 1 vid start: notera `link_up = monotonic()`, sätt LED `running`, ta `diagnose.lock`, kör `diagnose network` med `link_up`.
4. **LED sätts efter test 1–8.** Test 9 fortsätter i bakgrunden. Körningen sparas när test 9 är klart.
5. Spara: en DB-transaktion (run + audit), rapportfiler, `last_run.json` – allt atomiskt (sektion 14).
6. Vid carrier 1 → 0: LED `no_link`. En pågående diagnos slutförs och sparas men LED förblir `no_link`.
7. **Debounce:** en länk-upp inom 10 s efter föregående länk-upp **skjuts upp** tills 10 s gått, om carrier fortfarande är 1.
8. Vid avslut: återställ den sparade triggern.

**Samtidighet:** alla diagnoser tar `flock` på `/run/dagag/diagnose.lock`. CLI som inte får låset avslutas med exitkod 3, "diagnos pågår". Bara fältkörningar ändrar LED. Alla körningar uppdaterar `last_run.json`.

---

## 10. LED

Watchern **äger** ACT-lampan ensam. Blink görs i mjukvara (växla `brightness` från en tick-tråd, 50 ms upplösning), utom `running` som använder kärntriggern `heartbeat`. Lampan hittas som första existerande av `LEDS_ROOT/ACT`, `LEDS_ROOT/led0`. Saknas den eller skrivrätt: logga en varning en gång och kör vidare utan LED.

| Läge | Mönster | Betydelse |
|---|---|---|
| `no_link` | 50 ms puls var 3:e s | Ingen kabel, lådan lever |
| `running` | trigger `heartbeat` | Diagnos pågår |
| `ok` | fast sken | OK |
| `degraded` | 1 s på / 1 s av | DEGRADED |
| `failed` | 100 ms på / 100 ms av | FAILED |
| `exporting` | 900 ms på / 100 ms av | USB-export pågår |
| `export_done` | fast sken 3 s, sedan föregående läge | Stickan kan dras ut |
| `export_failed` | `failed` i 5 s, sedan föregående läge | Export misslyckades |
| `link` | 50 ms puls varje sekund | Kabel i, inget test pågår (t.ex. direktkabel innan datorläget öppnats) |
| `pc_waiting` | två korta blink (100/100/100 ms), sedan 700 ms av | Datorläge: en dator har öppnat Dagag, väntar på DUBAR-resultat |
| `ok` / `degraded` / `failed` | som ovan | Datorläge: DUBAR:s `overall` = `OK` / `Warning` / `Error` |

I datorläget ändrar webbprocessen LED via samma override-fil, med `until_monotonic` satt till `null` (gäller tills kabeln dras). Watchern tar bort en sådan override vid carrier 1 → 0.

USB-exporten skriver önskat läge till `/run/dagag/led_override.json` (`{"mode": ..., "until_monotonic": ...}`). Watchern läser filen varje tick, visar läget till `until_monotonic` och tar sedan bort filen.

---

## 11. Rapporter, gallring och rensning

Varje körning skriver till `DATA_DIR/reports/`:
- `run-<id>-YYYYMMDD-HHMMSS.json` – hela resultatet
- `run-<id>-YYYYMMDD-HHMMSS.txt` – enligt 11.1

`<id>` är `runs.id`, nollutfyllt till 6 siffror.

**Gallring** (efter varje sparad körning): behåll de `retention_runs` senaste körningarna efter `id`. Äldre rader i `runs`, deras rapportfiler och `audit_log`-rader äldre än äldsta behållna körning raderas. Ingen tidsbaserad gallring.

**`dagag purge`** (manuell, teknikern kör mellan kunder):
- `--all`: radera alla körningar, rapporter, `audit_log`, `last_run.json`, nollställ `last_exported_id`.
- `--before <id>`: radera körningar med lägre id.
- Avslutas med `PRAGMA wal_checkpoint(TRUNCATE)` och `VACUUM`. `PRAGMA secure_delete = ON` är alltid på.
- `/etc/dagag/` påverkas inte.

README säger rakt ut: på SD-kort garanterar radering inte att data är borta (flashkontrollern kan behålla block). Förlorad låda = läckt historik sedan senaste `purge`. Kör `dagag purge --all` efter varje uppdrag.

### 11.1 TXT-mall

```text
DAGAG DIAGNOSRAPPORT
====================
Körning:        #000123
Tid:            2026-11-19 14:32:11 (klocka ej synkad)
Verktyg:        Dagag v0.1.0
Host:           dagag (192.168.1.42, MAC b8:27:eb:12:34:56)
Interface:      eth0
Diagnostyp:     network
Övergripande:   FAILED

TESTER
------
[PASS] Länk: eth0 uppe, 100 Mbps full duplex
...

NÄTVERK
-------
DHCP-server:  192.168.1.1
Gateway:      192.168.1.1
DNS:          192.168.1.1

SWITCHPORT
----------
Switch:  sw-kontor-02
Port:    Gi0/14
VLAN:    20

SLUTSATS
--------
DNS-uppslag misslyckas trots att internet nås via TCP.

REKOMMENDERADE ÅTGÄRDER
-----------------------
1. Kör: dagag diagnose dns
2. Kontrollera DNS-servern som DHCP delar ut (192.168.1.1)

TEKNIKERANTECKNINGAR
--------------------
(fylls i manuellt)
```

`(klocka ej synkad)` utelämnas när klockan är synkad. Saknade värden skrivs som `(okänt)`, saknad LLDP som `(ingen LLDP/CDP mottagen)`.

### 11.2 CSV

En rad per test: `run_id,timestamp,type,target,test,status,reason,detail,duration_ms`. Sanerad enligt 7.2.

---

## 12. USB-export

### 12.1 Vilken sticka

Endast en sticka som teknikern förberett: **volymetikett `DAGAG`** (skiftlägesokänsligt) och filen `DAGAG/.dagag-export`. Filtreringen sker redan i udev-regeln:

```text
SUBSYSTEM=="block", ENV{DEVTYPE}=="partition", ENV{ID_BUS}=="usb",
ENV{ID_FS_TYPE}=="vfat|exfat", ENV{ID_FS_LABEL}=="DAGAG|dagag|Dagag",
TAG+="systemd", ENV{SYSTEMD_WANTS}+="dagag-usb-export@%k.service"
```

Andra stickor monteras aldrig.

### 12.2 Tjänsten `dagag-usb-export@.service`

- `Type=oneshot`, `BindsTo=dev-%i.device`, `After=dev-%i.device`, `TimeoutStartSec=120`.
- `ExecStartPre=+/bin/mkdir -p /run/dagag-usb/%i`
- `ExecStartPre=+/bin/mount -t vfat,exfat -o nosuid,nodev,noexec,uid=dagag,gid=dagag,umask=077,flush /dev/%i /run/dagag-usb/%i`
- `ExecStart=` `dagag export usb /run/dagag-usb/%i` som `User=dagag`, med `ReadWritePaths=/var/lib/dagag /run/dagag-usb/%i` och hårdning enligt 3.3.
- `ExecStopPost=+/bin/umount /run/dagag-usb/%i` (körs även vid fel).
- Montering görs aldrig från udev `RUN`.

### 12.3 Exporten

- Kontrollera att `DAGAG/.dagag-export` finns och är en vanlig fil (`os.lstat`). Annars: avbryt, `audit_log` `usb: rejected`.
- **Omfång:** körningar med `id > last_exported_id`. `dagag export usb --all <mountpoint>` exporterar allt.
- Kopiera rapporter till `DAGAG/`. Varje fil skrivs som tmp-fil + byt namn. Följ inga symlänkar, skriv aldrig utanför `DAGAG/`. Fil som redan finns med samma namn och storlek hoppas över.
- Skriv `DAGAG/SENASTE.txt` = senaste TXT-rapporten + lådans aktuella IP, MAC och `http://<IP>:8080` (om webben är på).
- Vid framgång: sätt `last_exported_id`, LED `export_done`.
- Vid fel (inkl. full sticka): avbryt, `audit_log`, LED `export_failed`.
- LED `exporting` under exporten.

---

## 12b. Datorläge (DUBAR via nätverkskabel)

### 12b.1 Idén

Teknikern drar en kabel från Dagag direkt till datorn som strular. Dagag analyserar inte datorn själv: det kan bara ett program som körs på datorn. Därför delar Dagag ut **DUBAR** (Jonathans befintliga, läs-only analysverktyg för Windows, macOS och Linux), låter användaren välja symptom i en DUBAR-liknande vy, tar emot DUBAR:s `results.json` och visar rapporten med lösningsförslag i datorns webbläsare, i DUBAR-demons stil med Dagag som maskot.

### 12b.2 När datorläget gäller

Alla villkor måste vara uppfyllda, annars svarar alla `/pc`-routes 404:

1. `pc_mode_enabled` = 1.
2. eth0 har **bara** en link-local-adress (169.254.0.0/16), ingen DHCP-adress. Kontrolleras vid varje förfrågan via `safe_exec.ip_addr`, cachat högst 5 s.
3. Klientens adress (`REMOTE_ADDR`) ligger i 169.254.0.0/16.

Uttagsläget fortsätter som vanligt: utan DHCP visar LED `failed` med rotorsak `dhcp`, tills en dator öppnar Dagag. Då går LED till `pc_waiting`.

### 12b.3 Flödet

1. Kabel Dagag ↔ dator. Båda får 169.254-adresser (Windows kan behöva upp till en minut).
2. På datorn: öppna `http://dagag.local:8080/pc`. (Fungerar inte mDNS står lådans 169.254-adress i `SENASTE.txt` och i `dagag status`.)
3. **Startvy:** Dagag vinkar (`waving`), titeln DAGAG, en rad om att analysen bara läser datorn.
4. **Menyvy**, som DUBAR-demons: "Vad fungerar inte?" med DUBAR:s symptom (`audio`, `display`, `keys`, `network`, `printer`, `office`, `slow`, `signin`, `bluetooth`, `camera`, `all`), "När började det?" och vilket OS datorn har (förvalt från `User-Agent`, kan ändras). Dagag pekar (`pointing`).
5. **Ladda ner:** `GET /pc/bundle?os=<windows|mac|linux>&symptom=<lista>&start=<datum|today|yesterday>&lang=<sv|en>` ger en zip (12b.4) och en kort instruktion per OS. Vyn går till väntläge: Dagag tänker (`thinking`), sidan frågar `GET /pc/status` var 3:e sekund. LED → `pc_waiting`.
6. Användaren packar upp och kör startfilen. DUBAR körs som vanligt på datorn, skriver sin egen rapport lokalt och laddar sedan upp resultatet (12b.7).
7. Dagag tar emot, kontrollerar, sparar och sätter LED efter `overall`. Webbsidan visar resultatvyn (12b.6).

### 12b.4 Zip-paketet

`pc/bundle.py` bygger zipen i minnet med stdlib `zipfile`:

- DUBAR-filerna för valt OS från `/opt/dagag/dubar/` (Windows: `windows/Dubar.ps1`; macOS/Linux: `mac-linux/dubar.sh`), plus `LICENSE`.
- En startfil per OS: `Dagag-Windows.bat`, `Dagag-Mac.command` eller `dagag-linux.sh`. Den kör DUBAR icke-interaktivt med valda `symptom`, `start` och `lang`, plus `-UploadUrl` / `--upload-url` = `http://<lådans 169.254-adress>:8080/pc/upload` och `-UploadToken` / `--upload-token` = en ny token (12b.5). IP-adress, inte `dagag.local`, så att uppladdningen inte beror på mDNS.
- `Dagag-Mac.command` och `dagag-linux.sh` får körrättighet i zipen (`external_attr`).
- Alla värden som skrivs in i startfilen kommer från vitlistor (symptom, språk, OS) eller är validerade (datum `YYYY-MM-DD`, IP från `ip_addr`, token från `secrets`). Inget från förfrågan skrivs in ovaliderat.
- `Dubar.ps1` kopieras byte för byte (UTF-8 med BOM måste behållas).
- **Windows-zipen innehåller även `fixar/FIXAR.ps1` och `fixar/fixar-library.json`** (F.I.X.A.R., 12b.9), byte för byte från `<DUBAR_DIR>/fixar/`. Saknas någon av de två filerna utelämnas båda och D.U.B.A.R. fungerar som vanligt, bara utan fixerbjudande.

Instruktionen på sidan säger per OS vad som händer första gången: Windows SmartScreen (Mer info → Kör ändå), macOS (högerklicka → Öppna), Linux (`bash dagag-linux.sh`).

### 12b.5 Token

- `pc/tokens.py`: `secrets.token_urlsafe(32)`, sparad i webbprocessens minne med utgångstid `pc_token_ttl_s`.
- En token kan användas **en** gång. Max 20 giltiga token samtidigt (äldsta slängs).
- Omstart av webbprocessen gör alla token ogiltiga.
- Tillstånd: `waiting` -> `running` -> `done`. Har personen valt F.I.X.A.R. går token efter uppladdningen i stället till **`fixing`** (kopplad till körningen, `run_id`), och blir `done` när F.I.X.A.R.:s slutlogg kommit eller `expired` efter 30 minuter (`FIXAR_TTL_S`). Under `fixing` gäller token bara F.I.X.A.R.-anropen (12b.9), bara från samma klientadress som laddade upp.

### 12b.6 Resultatvyn

Byggd på DUBAR-demons upplägg och utseende (`docs/design/dubar-demo-template.html`), men med riktig data:

- Flikar STATUS, FINDINGS, LADDERS, SYSTEM, HAND-OFF, plus **KABELN** (vad Dagag själv såg: länkhastighet och duplex från `sysfs`, datorns 169.254-adress).
- Maskot: `OK` → `thumbsup`, `Warning` → `shrug`, `Error` → `worried`. Pratbubblan har fasta texter per läge, inga genererade.
- Språk enligt `results.json` `language`.
- Knapp för att ladda ner `sammanfattning.txt` och `results.json` (från Dagag, inte från datorn).
- **Undantag från sektion 18:** datorlägets sidor får ha DUBAR-demons CRT-effekter, ljud (av/på med M, av som standard) och typsnittet VT323 (inbäddat, OFL-licens), men respekterar `prefers-reduced-motion`. Ingen extern resurs laddas.
- All data från `results.json` sätts in med `textContent` eller escapad i Jinja. `innerHTML` med data från resultatet är förbjudet.

### 12b.7 Uppladdning: `POST /pc/upload`

- Header `X-Dagag-Token` måste vara en giltig, oanvänd token. Annars 403.
- `Content-Type: application/json`, max `pc_max_upload_kb`. Större → 413, utan att läsa resten.
- Kropp: `{"results": <DUBAR results.json>, "summary": "<sammanfattning.txt som text>"}`.
- `pc/validate.py` kontrollerar `results` mot DUBAR-schemat (`docs/results.schema.json` i DUBAR, version enligt taggen) med en egen stdlib-validerare: obligatoriska nycklar, typer, enum-värden, `tool` = `"DUBAR"`. Fel → 400 med en rad som säger vad som var fel.
- Alla strängar saneras (sektion 7.2), men fält med fritext (`text`, `fix`, `details`, `raw`, `summary`) får behålla radbrytningar och vara upp till 8 KB.
- Sparas som en körning med `type='pc'`, `trigger='pc'`, `target` = datornamnet, `overall` översatt (`OK`→`OK`, `Warning`→`DEGRADED`, `Error`→`FAILED`). TXT-rapporten = Dagag-huvud (11.1, utan TESTER-blocket) + DUBAR-sammanfattningen.
- Svar 200 `{"run_id": <id>}`. LED sätts efter `overall`.

**Ändringen i DUBAR** beskrivs i `docs/DUBAR-UPLOAD.md` och görs i DUBAR-repot, i en egen session: flaggorna `-UploadUrl`/`-UploadToken` (PowerShell) och `--upload-url`/`--upload-token` (bash). DUBAR laddar bara upp när flaggan finns, skriver ut att det sker och vart, använder `Invoke-WebRequest -UseBasicParsing` respektive `curl`, och fortsätter att vara läs-only mot datorn. Misslyckad uppladdning ändrar inte DUBAR:s exitkod och den lokala rapporten finns kvar.

### 12b.8 Integritet

DUBAR:s rapport innehåller datornamn, användarnamn, serienummer, IP-adresser och tenantnamn. Därför gäller samma gallring, `purge` och USB-regler som för övriga körningar. Datorlägets sidor visar bara körningar som laddats upp på den aktuella kabelanslutningen (samma `boot_id` och samma klientadress), aldrig historik.

**Historik per dator (`/pc/datorer`):** listar körningar per datornamn (`target`), men bara sådana som den här klienten får läsa enligt samma regel som en enskild körning (`store.can_read`: samma uppstart och samma klientadress). Historiken är därför aldrig längre än den här kabelanslutningen och försvinner vid omstart av Dagag; den ger ingen åtkomst som `/pc/runs/<id>` inte redan ger. Svaret innehåller aldrig `results.json`, kommandon eller adresser, bara datornamn, tid, `overall` och vad F.I.X.A.R. fixade.



### 12b.9 F.I.X.A.R. (fixar efter rapporten)

F.I.X.A.R. är ett eget verktyg (`fixar/FIXAR.ps1` + `fixar/fixar-library.json`) som levereras i D.U.B.A.R.-mappen och bara finns för Windows i v1. Det föreslår enkla fixar för det D.U.B.A.R. hittat, ett i taget. Dagag är dess ja/nej-knapp och logg, inget mer.

**Tre regler (testade):**

1. **Inget körs utan ett uttryckligt ja** som personen vid datorn klickar i webbsidan (`JA, KÖR`). Förvalt svar är nej (`NEJ` har fokus, Enter = nej). Ett förslag som inte besvarats inom 10 minuter (`ANSWER_TIMEOUT_S`) är nej och kan aldrig bli ja i efterhand.
2. **Bara risk `low` får köras.** Dagag tar inte emot ett ja för `medium`/`high` (409) och sidan visar ingen JA-knapp för dem.
3. **Dagag kör aldrig något på distans och skapar aldrig förslag eller kommandon.** Förslagen kommer från F.I.X.A.R. på datorn (en engångs-nonce per förslag, skapad av F.I.X.A.R.). Dagag lagrar dem i minnet per token, visar dem på sidan och kan bara vända `pending` till `yes`/`no` en enda gång. Kommandotexten visas bara på sidan: den skickas inte någon annanstans och sparas varken i databasen, audit-loggen eller rapporterna.

**Valet:** startsidan har ett val "Erbjud fixar efteråt (F.I.X.A.R.)" (bara Windows, av som standard, dolt om lådan saknar F.I.X.A.R.). `POST /pc/start` tar `"fixar": true|false` (vitlistat, bara `windows`). Startprogrammet (`dagag-start.cmd`) kör, efter uppladdningen, först `FIXAR.ps1 -Check` utan admin (inget att fixa = ingen UAC-fråga) och startar sedan `FIXAR.ps1` upphöjt via UAC (`Start-Process -Verb RunAs -Wait`) med `-Report <rapporten> -Library -Lang -PinUrl http://<ip>:<port> -Token`. Avvisas UAC körs F.I.X.A.R. utan admin (fixar som kräver admin hoppas då över). Startprogrammet skickar inga kommandon; alla värden i det är redan kontrollerade platshållare (12b.4).

**Routes** (alla bakom villkoren i 12b.2; exakta former i `docs/PC-MODE-API.md`):

| Route | Anropas av | Gör |
|---|---|---|
| `POST /pc/fixar/propose` | F.I.X.A.R. | tar emot ett förslag (`nonce`, `fix_id`, `title`, `explain`, `warn`, `risk`, `admin`, `command`) |
| `GET /pc/fixar/answer?nonce=` | F.I.X.A.R. (poll var 2:a s) | `{"answer": "pending"\|"yes"\|"no", "nonce"}` |
| `POST /pc/fixar/log` | F.I.X.A.R. | `{type:"result", ...}` efter varje förslag, `{type:"final", log:{...}}` sist, `{type:"status", stage, text}` lägeshändelser (visas som förlopp; `nothing_to_fix` utan förslag stänger sessionen) |
| `POST /pc/fixar/decide` | webbsidan | `{nonce, answer:"yes"\|"no"}`; flyttar `pending` -> `yes`/`no` en gång |
| `GET /pc/fixar/status?token=` | webbsidan | förslag (med kommando), svar, resultat och slutlogg |
| `GET /pc/datorer`, `GET /pc/datorer.json` | webbsidan | historik per dator (12b.8) |

**Kontroller:** token i `X-Dagag-Token` (fixar-anropen läser den bara ur headern), state `fixing` och samma klientadress som laddade upp (annars 403, utan att säga vilket). `decide` kräver dessutom `X-Dagag: 1`. `nonce` `^[0-9a-f]{32}$`, `fix_id` `^FIX_[A-Z0-9_]{1,60}$`, `risk` `low|medium|high`, `admin` bool, `title` ≤ 120, `explain` ≤ 600, `warn` ≤ 300, `command` ≤ 500 tecken. För långa fält avvisas (klipps inte), styrtecken tas bort ur texter (sektion 7.2) och ett `command` med styrtecken avvisas, eftersom det visas exakt som det är. Högst 30 förslag per token (429), samma nonce två gånger (409). Ett resultat `fixed`/`still_there`/`failed` kräver att svaret var `yes` (409). Slutloggen saneras fält för fält, okända nycklar kastas och sökvägen till rapporten (`report_path`) sparas inte.

**Resultat:** förslag och resultat sparas i körningen (`result_json["fixar"]` = `{offered, state: fixing|done, items: [{nonce, fix_id, title, risk, admin, answer, timed_out, result, error}], final}`) och rapportfilerna skrivs om (`.json` och `.txt`) efter varje resultat och efter slutloggen. TXT-rapporten får ett kort avsnitt `F.I.X.A.R.`. Varje svar och resultat ger en audit-rad (`pc.fixar.decide`, `pc.fixar.result`, `pc.fixar.final`) utan kommandotext. Körningssidan (`/pc/runs/<id>.json`) har fältet `fixar` (`null` om F.I.X.A.R. inte valdes).

**Webbsidan:** en flik `F.I.X.A.R.` i rapporten, i CRT-stilen med maskoten: `thoughtful` medan Dagag väntar, `serious` vid en fråga, `happy` när något fixats, `sad` när det finns kvar eller misslyckades, `content` när inget ändrades. Varje förslag visar titel, förklaring, varning, risk, om admin krävs och det exakta kommandot i en monospace-ruta, med knapparna `NEJ` (förvald) och `JA, KÖR`. Ett JA måste vara ett riktigt klick (`event.isTrusted`).

---

## 12c. Telefonläge (Pin kollar en telefon i sin USB-port)

**Idén.** En telefon sitter i Pins USB-port. Pin kör D.U.B.A.R.:s skrivskyddade telefonkoll (`<DUBAR_DIR>/phone/dubar-phone.sh`) själv, som användaren `dagag`, och visar rapporten i samma CRT-vy med maskoten som datorrapporter. Inget ändras på telefonen: bara läsning och råd i text.

**Villkor.** Samma som datorläget (12b.2): alla `/pc/phone/*`-routes svarar 404 utom direkt på kabeln (`pc_mode_enabled`=1, bara 169.254-adress på eth0, klient i 169.254.0.0/16). Båda POST-routerna kräver headern `X-Dagag: 1` (annars 403). Exakta former i `docs/PC-MODE-API.md`.

**Routes.**

| Route | Vem | Vad |
|---|---|---|
| `GET /pc/phone/status` | webbsidan (poll var 2:a s) | `{tools:{adb,ios}, missing_packages, script, devices:[{index,name,kind,state}], running, run_id?, error?}` |
| `POST /pc/phone/check` | webbsidan | `{lang:"sv"\|"en", anonymize:bool}`: startar kollen i en tråd, 202. 409 om en kollning pågår, 503 om skriptet eller schemat saknas |
| `POST /pc/phone/pair` | webbsidan | `{index}`: kör `idevicepair -u <udid> pair` för iPhone nummer `index`, bara efter ett klick (400 om index inte är en ihopparningsbar iPhone) |

**Det som körs** (alla via `core/safe_exec.py`, fast argv, inget skal, egen processgrupp, `HOME=/var/lib/dagag/adb`): `adb devices -l`, `idevice_id -l`, `idevicepair -u <udid> validate`, `idevicepair -u <udid> pair` (bara vid klick) och `bash <DUBAR_DIR>/phone/dubar-phone.sh --lang <sv|en> --no-open --json-only --out <tillfällig katalog under data> [--adb <sökväg>] [--anonymize] [--host-time-unknown]` (högst 120 s). `--host-time-unknown` skickas när `paths.TIMESYNC_FLAG` saknas (samma test som "klocka ej synkad" i körningslistan). Skriptet har en egen vitlista för adb och libimobiledevice (se dess huvud). `udid` måste vara `^[0-9A-Fa-f-]{24,40}$`, får inte börja med `-` och måste ha kommit från `idevice_id -l`.

**Resultatet.** Skriptet skriver `results.json` (D.U.B.A.R.-schemat, `platform` = `android`|`ios`, `symptoms` = `["phone"]`, fynd med id `PHONE_*`). Pin läser den ur den tillfälliga katalogen, kontrollerar den med `pc/validate.py` mot det levererade schemat och sparar en körning med `type='phone'`, `trigger='phone'`, `target` = `computer` (`phone-<modell>`, med anonymisering `phone-<6 hex>`), `overall` översatt som i datorläget (`OK`->`OK`, `Warning`->`DEGRADED`, `Error`->`FAILED`). Den tillfälliga katalogen tas bort direkt. Utgång 4 (ingen telefon) sparar ingen körning: sidan visar ett fel. En körning kan läsas via `/pc/runs/<id>...` av klienten som startade den (samma regel som 12b.8, `store.can_read`); telefonkörningar syns inte i `/pc/datorer`. F.I.X.A.R. finns inte för telefoner. TXT-rapporten har rubriken `TELEFONEN (D.U.B.A.R.)` och inget kabelavsnitt.

**Integritet.** Serienummer, udid och telefonens namn loggas aldrig och sparas aldrig (varken i databasen, audit_log, rapportfilerna eller loggen). udid finns bara i minnet, för `validate` och `pair`. API:t visar bara ett löpnummer (`phone 1`) och ett tillstånd. Telefonanropen läggs inte i `safe_exec.collect()` (där skulle argv hamna i audit_log). Auditraderna är `phone.check` (anonymiserad, overall) och `phone.pair` (löpnummer, lyckades), aldrig något id.

**Ett i taget.** Ett lås gäller både kollen och ihopparningen: en andra `check` eller en `pair` under en kollning ger 409, och `status` rör inte adb medan en kollning pågår.

**LED och micro:bit.** Kollen startar -> `running` (override-filen, som datorläget), resultatet -> `ok`/`degraded`/`failed` (`hooks.on_result`). Ger kollen inget resultat (ingen telefon, tidsgräns, fel) tas override-filen bort så att vanligt läge visas igen (`hooks.on_state("phone_idle")`).

**Sidan.** Startsidan har knappen "Kolla en telefon" (sv/en) -> välj Android/GrapheneOS eller iPhone -> instruktioner med maskoten (GrapheneOS: lås upp först, slå av USB-felsökning efteråt) -> live-läge (ingen telefon, `unauthorized` "tryck Tillåt", `not_paired` med PARA IHOP, `no_permission`, saknade verktyg med `apt`-paketen, `ready` med KOLLA TELEFONEN) -> körning -> rapporten i den vanliga rapportvyn. Flikarna STEGAR, TILL IT och KABELN döljs för telefoner; STATUS, FYND och SYSTEM visas.

**Installation.** `deploy/INSTALL.md`, avsnittet "Telefonläget": paketen `adb libimobiledevice-utils usbmuxd`, udev-regeln `deploy/51-dagag-android.rules`, nyckelkatalogen `/var/lib/dagag/adb` och tillägget i `dagag-web.service` (`BindPaths=-/dev/bus/usb`, `DeviceAllow=char-usb_device rw`).

## 13. Maskoten

48 poser finns (200×150, grön fosforpalett), i `POSES/pose_01.png` … `pose_48.png` plus `dagag-chanterelle-48-poses-200x150.aseprite` (en tagg per pose). Poserna har namn i ordning:

`01 happy, 02 excited, 03 content, 04 sad, 05 distressed, 06 uncomfortable, 07 embarrassed, 08 mischievous, 09 angry, 10 furious, 11 furious-2, 12 pained, 13 serious, 14 shy, 15 annoyed, 16 surprised, 17 surprised-2, 18 exhausted, 19 exhausted-2, 20 haughty, 21 cruel, 22 evil, 23 pout, 24 scared, 25 pout-2, 26 bored, 27 silly, 28 sneezing, 29 laughing, 30 relieved, 31 crying, 32 fake-smile, 33 puffed-up, 34 uptight, 35 shocked, 36 sick, 37 shocked-2, 38 crazed, 39 confused, 40 confident, 41 tough, 42 intimidating, 43 arrogant, 44 glee, 45 skeptical, 46 thoughtful, 47 wistful, 48 distrustful`

Människan kopierar dem till `dagag/web/static/mascot/dagag-<namn>.png` (t.ex. `pose_01.png` → `dagag-happy.png`). `mascot/poses.py` innehåller namnlistan ovan och mappningen nedan, och är den enda platsen som väljer pose.

| Situation | Pose |
|---|---|
| `OK` | `happy` |
| `DEGRADED` | `uncomfortable` |
| `FAILED` | `distressed` |
| Diagnos pågår / ingen körning än | `thoughtful` |
| Ingen länk (kabel ur) | `confused` |
| `dagag status`, login-sidan | `content` |
| `dagag help`, åtgärdsblock, datorlägets menyvy | `confident` |
| Datorläget väntar på DUBAR | `thoughtful` |
| DUBAR `OK` / `Warning` / `Error` | `happy` / `uncomfortable` / `distressed` |
| `purge` klar | `relieved` |

Ingen text under maskoten i bilderna.

CLI: `mascot/ansi.py` visar samma 48 poser som webben, förrenderade av `tools/make_mascot_frames.py` till `mascot/frames_data.py` (bara tecknen ` ▀▄▌▐█`, 24-bitars färg, ca 56–65 kolumner × 30–34 rader). Visas endast om stdout är en TTY som är minst så bred, aldrig med `--json` eller `NO_COLOR`, och stängs av med `--no-mascot` eller `DAGAG_NO_MASCOT=1`.

---

## 14. Databas

```sql
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,       -- ISO 8601 med offset (kan vara fel, se clock_synced)
    finished_at TEXT NOT NULL,
    boot_id TEXT NOT NULL,
    clock_synced INTEGER NOT NULL,  -- 0|1
    type TEXT NOT NULL,             -- 'network'|'dns'|'gateway'|'server'|'pc'
    target TEXT,                    -- för 'pc': datornamnet
    trigger TEXT NOT NULL,          -- 'field'|'cli'|'pc'
    overall TEXT NOT NULL,          -- 'OK'|'DEGRADED'|'FAILED'
    root_cause TEXT,
    ip TEXT,
    gateway TEXT,
    dhcp_server TEXT,
    switch_name TEXT,
    switch_port TEXT,
    vlan TEXT,
    result_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    run_id INTEGER,                 -- NULL för händelser utan körning
    source TEXT NOT NULL,           -- 'cli'|'field'|'web'|'usb'
    action TEXT NOT NULL,
    details TEXT
);
CREATE INDEX IF NOT EXISTS idx_audit_run ON audit_log(run_id);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
```

- Vid varje anslutning: `PRAGMA synchronous = FULL`, `PRAGMA secure_delete = ON`.
- **Max 3 transaktioner per diagnoskörning** (spara körning + audit, gallring, ev. settings). `db.py` räknar commits så det kan testas.
- `schema.sql` = migration 1 och hålls som aktuell totalbild. Nya migrationer läggs i `MIGRATIONS` i `db.py` och i `schema.sql` samtidigt.

**Filer:** alla filer som Dagag skriver (rapporter, `last_run.json`, exporterade filer) skrivs via `core/atomic.py`: tmp-fil i samma katalog → `fsync` → `os.replace` → `fsync` på katalogen. Ogiltig eller saknad `last_run.json` = "ingen körning än".

---

## 15. Prestandabudget (hård)

| Mätpunkt | Tak | Mätning |
|---|---|---|
| Watcher RSS i vila | 20 MB | PID via `systemctl show -p MainPID dagag-field`, `ps -o rss= -p`, 60 s efter avslutad diagnos |
| Webb RSS i vila | 60 MB | samma för `dagag-web` |
| Webb RSS topp vid login | 110 MB | under ett login (scrypt ≈ 32 MiB) |
| Login-tid | < 2 s | `time curl` mot `/login` |
| Total använd RAM, allt igång, overlay på | 300 MB | `free -m` |
| RAM efter 1 h inkopplad | +20 MB max mot start | `free -m` |
| `dagag status` | < 1,0 s | `time dagag status` (varm cache) |
| `dagag diagnose network` (CLI), allt PASS | < 15 s | `time` |
| Fältläge: kabel in → LED-resultat, allt PASS | < 25 s | stoppur |
| Fältläge: kabel in → LED-resultat, värsta fall | < `dhcp_wait_s` + 20 s (65 s) | stoppur |
| Fältläge: kabel in → körning sparad | < `lldp_wait_s` + 10 s (75 s) | stoppur |
| Ström på → LED `running` | mäts och noteras i `docs/PLATFORM.md` | stoppur |
| Datorläge: bygga zip | < 3 s | `time curl` mot `/pc/bundle` |
| Datorläge: ta emot och spara uppladdning | < 2 s | `time curl` mot `/pc/upload` med en riktig `results.json` |
| DB-storlek | < 50 MB | `du -h` |

`make measure` skriver `DATA_DIR/reports/perf-YYYY-MM-DD.txt` och inkluderar `python3 -X importtime -m dagag.cli.main status`. Överskrids ett tak: rapportera, föreslå åtgärd, bygg inget nytt förrän det är löst. Ändra inte scrypt-parametrar på egen hand.

CLI-regel: `dagag/cli/main.py` importerar modulerna för ett kommando först när kommandot körs. `flask` importeras bara av `dagag web serve`.

---

## 16. Testkrav

Alla tester ska gå på en vanlig laptop utan nätverk och utan root. `make test` kör `pytest -q`. `make lint` kör `python -m compileall -q dagag` och AST-testet nedan.

- **Fixtures:** parsers testas mot filer i `tests/fixtures/`. Agenten skapar `synthetic_*`-fixtures i steg 1, inklusive fientliga (`synthetic_hostile_*`: ESC-sekvenser, 300 tecken långt sysname, `=HYPERLINK(...)`). `make fixtures` skriver ut exakt vilka kommandon människan ska köra på Pin. Riktig output krävs för: `ip -j addr` (med adress, utan, APIPA), `ip -j route` (en och två default routes), `ping` (OK, 100 % förlust, "Operation not permitted"), `dig` (OK, timeout, NXDOMAIN), `lldpcli -f json0` (0, 1, 2 grannar), `nmcli` DHCP4, sysfs speed/duplex (uppe, nere).
- **safe_exec/net:** mocka `subprocess.run`/`socket`: `shell=False` alltid, exakt argv, validering avvisar `;`, backticks, `$()`, ledande `-`, `999.999.999.999`, `127.1`, `0x7f000001`, IPv6 med zon, för långa hostnames, okänt interface; timeout och saknad binär ger `ok=False` utan exception; behörighetsfel ger `unavailable:`.
- **AST-test:** `subprocess` importeras bara i `core/safe_exec.py`, `socket` bara i `core/net.py`, `flask` bara under `web/`.
- **Runner:** fejkad safe_exec/net/sysfs, `clock` och `sleep`. Ett testfall per SKIP-rad i 7.3, plus: gateway utan ICMP men TCP ut fungerar; saknad `dig` → DEGRADED; ingen LLDP → OK; flera default routes; CLI-läge väntar inte.
- **Summary:** ett fall per overall-värde, per rotorsak och per kombinationsregel i 7.4.
- **Sanering:** fientliga fixtures ger rena strängar, CSV-prefix, autoescape i mallar.
- **Rapport:** TXT matchar 11.1 exakt (golden file med fast klocka, version, IP och MAC).
- **Gallring och purge:** antal, ordning efter id, filer och audit följer med, `last_exported_id` nollställs.
- **USB-export:** avvisar sticka utan markörfil, markörfil som symlänk, följer inte symlänkar, skriver inte utanför `DAGAG/`, omfång `id > last_exported_id`, `--all`, full disk → fel utan halva filer.
- **Atomisk skrivning:** avbrott före `os.replace` lämnar originalfilen orörd.
- **Watcher:** carrier-övergångar, debounce som skjuter upp, LED sätts efter test 8, låset.
- **LED:** override-fil läses och tas bort, saknad LED ger en varning.
- **DB:** ≤ 3 commits per diagnoskörning, `secure_delete` och `synchronous=FULL` satta.
- **Config:** ogiltiga värden → exitkod 3; admin-dashboarden aktiveras inte med svag/default secret, men datorläget fungerar.
- **CLI:** varje kommando, rätt exitkod, `--json` ger giltig JSON, `--json` vinner över `--format`.
- **Datorläge:** `/pc`-routes ger 404 när lådan har en DHCP-adress, när klienten inte är 169.254.x.x och när `pc_mode_enabled` = 0; zipen innehåller rätt filer per OS, körrättighet på `.command`/`.sh`, `Dubar.ps1` byte för byte lika (BOM kvar), startfilen innehåller bara vitlistade/validerade värden även när förfrågan innehåller `"; rm -rf ~`, `&`, `%` och radbrytningar; token: saknas/fel/utgången/återanvänd → 403; för stor kropp → 413 utan att läsa resten; ogiltig `results.json` → 400; riktiga `results.json` från Windows, macOS och Linux (fixtures) godkänns; fientliga strängar i findings renderas som text; `overall` översätts rätt och sätter rätt LED-override; resultatvyn visar inte körningar från andra klientadresser.
- **Web:** login krävs, sessioner i minnet med 8 h livstid, ny token vid login, logout ogiltigförklarar, CSRF avvisar POST utan token, rate limit, en hashning i taget, inga POST-routes utöver login/logout och `/pc/upload`, endast körningar från aktuell `boot_id` visas.

---

## 17. AI – endast stub

```python
# dagag/core/ai.py
def analyze_report(report_text: str) -> dict:
    return {"summary": "AI ej aktiverad", "suggestions": []}
```

Ingen annan kod anropar den i v1. Inga nätverksanrop, inga nycklar.

---

## 18. Webben: admin-dashboard (läs-only, av som standard) och datorläget

`dagag-web.service` kör `dagag web serve` hela tiden, eftersom datorläget behöver den. waitress med `threads=2`, bind enligt `/etc/dagag/dagag.env`. Inga CLI-flaggor för host/port.

- **Datorlägets routes** (`/pc`, `/pc/bundle`, `/pc/status`, `/pc/upload`, `/pc/runs/<id>`, `/pc/fixar/*`, `/pc/datorer`) kräver ingen inloggning men svarar bara när villkoren i 12b.2 är uppfyllda. Annars 404.
- **Admin-dashboardens routes** (nedan) svarar 404 om `web_enabled` = 0. Att slå på: `dagag settings set web_enabled 1` + `sudo systemctl restart dagag-web`. Om `web_enabled` = 1 och lösenordshash eller nyckel saknas i `/etc/dagag/dagag.env`: logga ett fel och kör bara datorläget.

**Visar bara körningar från aktuell uppstart** (`boot_id`). Historik nås via CLI, SSH eller USB.

Routes:
- `GET /` – senaste körning (maskot, overall, tester, nätverk, switchport), lådans IP och MAC
- `GET /runs` – körningar från aktuell uppstart
- `GET /runs/<id>` – detalj (404 om annan `boot_id`)
- `GET /runs/<id>.txt`, `GET /runs/<id>.json`
- `GET /login`, `POST /login`, `POST /logout`

Alla admin-routes utom `/login` och `/static/*` kräver inloggning. **Inga routes startar diagnoser eller ändrar konfiguration.** De enda routes som tar emot data utifrån är `POST /pc/upload` (12b.7) och `POST /pc/fixar/propose|log|decide` (12b.9), alla bakom datorlägets villkor och token.

Säkerhet:
- Ett admin-konto. `check_password_hash` körs alltid, även vid fel användarnamn; användarnamn jämförs med `hmac.compare_digest`.
- **Sessioner på servern:** slumpad token (`secrets.token_urlsafe(32)`) i en dict i minnet, 8 h absolut livstid, ny token vid varje login, raderas vid logout. Cookien bär bara token: `HttpOnly`, `SameSite=Strict`. Omstart av webben loggar ut alla.
- CSRF-token på alla POST (manuell).
- Rate limit på `/login`: 5/min per IP och 10/min totalt, LRU med max 256 poster. Max en lösenordshashning åt gången (`threading.Semaphore(1)`). `X-Forwarded-For` ignoreras.
- **Känd begränsning (står i README):** HTTP utan TLS. Den som avlyssnar inloggningen på samma nät kan läsa körningarna från aktuell uppstart. Lösenordet ska vara unikt för Dagag.

Tema: bakgrund `#0d1117`, accent `#3fb950`, monospace (VT323 eller systemets) för data. Ingen Bootstrap, inget JS-ramverk, inga animationer. En kolumn under 600 px.

---

## 19. CLI (exakt detta gränssnitt)

```text
dagag status                          # se nedan
dagag diagnose network [--report] [--format txt|csv]
dagag diagnose dns     [--report] [--format txt|csv]
dagag diagnose gateway [--report] [--format txt|csv]
dagag diagnose server <host> [--port N ...] [--report] [--format txt|csv]
dagag runs list [--limit N]
dagag runs show <id>
dagag purge (--all | --before <id>) [--yes]
dagag kb search <query>
dagag kb list [--category C]
dagag kb show <slug>
dagag settings get <key>
dagag settings set <key> <value>
dagag field watch                     # används av systemd
dagag export usb [--all] <mountpoint> # används av systemd
dagag web serve                       # används av systemd
dagag help [command]
dagag-hash-password                   # skapar scrypt-hash
```

- Globala flaggor: `--json`, `--no-mascot`.
- Alla `diagnose` sparar alltid körning + rapportfiler (`trigger='cli'`). `--report` skriver dessutom rapporttexten till stdout. `--format` styr stdout. `--json` vinner över `--format`.
- `purge` utan `--yes` frågar om bekräftelse på TTY; utan TTY och utan `--yes` → exitkod 3.
- **`dagag status`** visar: version, DUBAR-version (taggen i `/opt/dagag/dubar/`), läge (uttag/dator), lådans 169.254-adress om den finns, interface, carrier/hastighet och IP/MAC (live via sysfs + `ip_addr`), senaste körning (från `last_run.json`), klocka synkad ja/nej, overlay aktivt ja/nej och om `DATA_DIR` ligger på overlay/tmpfs (varning), fritt utrymme i `DATA_DIR`, webben på/av, dagar sedan senaste systemuppdatering (från `/etc/dagag/last-update`, varning > 60 dagar).
- Alla kommandon loggar till `audit_log` och följer exitkoderna i 7.6.

---

## 20. Knowledge Base

- Källa: `data/kb/*.md` med frontmatter (`title`, `category`, `tags`). Ingen DB-tabell.
- Kategorier: `länk`, `ip`, `dns`, `switch`, `prestanda`.
- Sök: skiftlägesokänslig textsökning i titel, taggar och innehåll; titelträffar först.
- `kb show` skriver markdown-texten som den är. Ingen rendering i v1.
- Minst 5 artiklar levereras: ingen länk, APIPA/ingen DHCP, DNS fungerar inte, hög paketförlust, hitta switchport utan LLDP.

---

## 21. Leveransordning – stanna och rapportera efter varje steg

**Steg 1 – Grund**
`pyproject.toml`, `paths.py`, `config.py`, `sanitize.py`, `schema.sql`, alla `core/`-moduler utom `auth.py`, alla `parsers/` + syntetiska fixtures, CLI `status`/`settings`/`help`, Makefile, `deploy/INSTALL.md` del A, `deploy/default-lldpd`. Tester.
*Klart när:* `make init && make test && make lint` går grönt på laptop (`DAGAG_DATA_DIR=./var`), och människan har genomfört INSTALL del A på Pin (utan overlay).

**Steg 2 – Första användbara versionen**
`diagnostics/`, `reports/render.py`, `reports/retention.py`, `mascot/`, CLI `diagnose network` + `runs` + `purge`.
*Klart när:* (a) alla `synthetic_*`-fixtures utom `synthetic_hostile_*` är ersatta med riktig output och testerna är gröna, och (b) `dagag diagnose network` på Pin ger rätt overall och rotorsak i tre scenarier: fungerande uttag, urdragen kabel, uttag utan DHCP.

**Steg 3 – Fältläge och härdning**
`field/`, LED, låset, systemd-units, udev LED-regel, `nftables.conf`, `overlayroot.local.conf`, INSTALL del B, `docs/PLATFORM.md`.
*Klart när:* kabel in → LED visar rätt resultat inom budget i samma tre scenarier, **med hårdning och overlay på**, och verifieringslistan i 3.2 är genomförd.

**Steg 4 – USB-export**
`reports/usb_export.py`, udev-regel, systemd-mall.
*Klart när:* en förberedd sticka får `DAGAG/SENASTE.txt` och nya rapporter med overlay på, och en oförberedd sticka ignoreras.

**Steg 5 – Dashboard**
`web/`, `core/auth.py`, `cli/hash_password.py`.
*Klart när:* med `web_enabled=1` nås dashboarden via `http://<IP>:8080` (och `dagag.local:8080` från iOS/macOS/Windows/Android 13+), och `make measure` är under budget.

**Steg 6 – Datorläge**
Två delar, i den här ordningen:
1. *I DUBAR-repot, egen session:* uppladdningsflaggorna enligt `docs/DUBAR-UPLOAD.md`, med DUBAR:s egna tester och CI gröna. Tagga en ny DUBAR-version och lägg den i `/opt/dagag/dubar/`.
2. *I Dagag:* `pc/`, datorlägets routes, `pc.html`/`pc.css`/`pc.js` utifrån `docs/design/dubar-demo-template.html`, riktiga `results.json` från alla tre OS i `tests/fixtures/dubar/`.
*Klart när:* en Windows-dator, en Mac och en Linux-dator, var och en kopplad direkt till lådan med kabel, kan öppna `/pc`, ladda ner, köra och få sin rapport visad i webbläsaren, och LED visar rätt `overall`. Lådan svarar 404 på `/pc` när den sitter i ett vanligt uttag med DHCP.

**Steg 7 – Resten**
`diagnose dns/gateway/server`, `kb/` + artiklar, uppdateringsrutin i INSTALL.md (månadsvis: stäng av overlay eller använd `overlayroot-chroot`, `apt full-upgrade`, bygg om venv från låsta `requirements.txt`, skriv datum till `/etc/dagag/last-update`).

---

## 22. Om något är otydligt

Skriv: `"Kontraktet specificerar inte X. Jag föreslår Y eftersom Z. Fortsätt?"` och vänta. Det gäller inte saker under "Utanför v1" – där är svaret redan givet.

Hitta inte på extra funktioner. Lägg inte till förbättringar som inte står här.

## 23. Slutregel

Kvalitet över kvantitet. Fungerande över komplett. Mätbart över tyckande. Bygg det lilla, testa det, rapportera. Användaren bestämmer nästa steg.
