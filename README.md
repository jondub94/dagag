# D.A.G.A.G.

**Diagnostic And General Administration Grid**

En bärbar diagnoslåda på en Raspberry Pi 2 för IT-tekniker. Koppla in den i ett nätverksuttag för att testa nätet, eller koppla den direkt till en dator för att analysera datorn med D.U.B.A.R. (Diagnostic Utility Before Admin Resolution). Lådan läser bara och ändrar aldrig något på det den testar. Den är byggd för att fungera var som helst, och inget i koden är knutet till en viss arbetsplats.

[![tests](https://github.com/jondub94/dagag/actions/workflows/tests.yml/badge.svg)](https://github.com/jondub94/dagag/actions/workflows/tests.yml)
[![Licens: MIT](https://img.shields.io/badge/licens-MIT-green.svg)](LICENSE)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)

![Datorlägets startsida](docs/screenshots/pc-start.png)

## In English

D.A.G.A.G. is a portable diagnostic box built on a Raspberry Pi 2, aimed at IT technicians. Plug it into a wall jack and it tests the link, DHCP, gateway, DNS, internet access and the switch port (via LLDP). Or connect it directly to a computer with a cable: a web page on the box starts D.U.B.A.R., a read-only troubleshooting script, on the computer and shows the report in the browser. A field mode watches the cable, runs the test on its own and shows the result on the ACT LED and on an optional BBC micro:bit v2. The box also serves a manual, a pixel-art pose editor and a small game. Everything is read-only, nothing is sent anywhere, and the web pages only answer on a direct link-local cable. The documentation is in Swedish. MIT licensed.

## Vad den gör

### Nätverksläget

Koppla lådans nätverkskabel till ett vägguttag eller en switch. Då kör `dagag diagnose network` och kontrollerar i tur och ordning:

- länk (hastighet och duplex)
- DHCP och tilldelad adress
- gateway
- DNS
- internet
- switchport via LLDP, när switchen skickar det

Resultatet sparas som en körning med rapport i TXT, CSV och JSON. Är något fel pekar rapporten ut den troligaste orsaken, till exempel `dhcp`. Körningarna listas med `dagag runs list` och visas med `dagag runs show`.

### Datorläget

Koppla lådan direkt till en dator med en kabel, utan switch och utan DHCP-server. Båda sidor tar då varsin 169.254-adress av sig själva.

1. Öppna `http://dagag.local:8080/pc` i datorns webbläsare.
2. Klicka **GODKÄNN**.
3. På Windows laddas en startfil (`dagag-start.cmd`) ner. På Mac och Linux visar sidan en rad att klistra in i Terminal.
4. D.U.B.A.R. körs på datorn, bara läsande, och skickar resultatet till lådan.
5. Rapporten visas i webbläsaren med flikarna STATUS, FYND, STEGAR, SYSTEM, TILL IT och KABELN. Sammanfattning och resultat går att ladda ner.

Windows, Mac och Linux stöds. På Mac och Linux är det här mindre provat än på Windows (se `deploy/INSTALL.md`).

![Startsidan med GODKÄNN](docs/screenshots/pc-start.png)

![En färdig rapport med demodata](docs/screenshots/pc-report.png)

Rapporten ovan kommer från demodata (`DEMO-PC01`), inte från en riktig dator.

### Fältläget

Fältläget (`dagag field watch`, körs som tjänsten `dagag-field`) bevakar nätverkskabeln. När du kopplar in lådan i ett uttag startar testet av sig självt, och läget syns på den gröna ACT-lampan. Sitter en BBC micro:bit v2 i lådan med USB visar den animationer och spelar ljud för varje läge: ingen kontakt, kontakt, test pågår, OK, varningar, fel (med orsaken, till exempel DHCP) och USB-export.

- Knapp A på micro:biten kör ett nytt test.
- Knapp B visar lådans IP-adress.
- A och B hållna i två sekunder slår ljudet av och på.

Programmet till micro:biten ligger i `tools/microbit/dagag_microbit.py`.

### Manualen på lådan

Manualen finns på `http://dagag.local:8080/manual` och följer med varje koduppdatering. Den har åtta flikar: START, KOPPLA IN, KOMMANDON, DATORLÄGET, TELEFON, UPPDATERA, FELSÖKNING och OM. SSH, micro:biten och poseditorn finns som egna avsnitt under fliken OM. Bläddra med siffertangenterna 1–8.

![Manualens startflik](docs/screenshots/manual.png)

![Avsnittet om micro:biten (fliken OM) med animerade LED-kort](docs/screenshots/manual-microbit.png)

### Poseditorn

På `http://dagag.local:8080/poser` kan du rita om lådans pixelkantarell. Det finns lager, penna, sudd, fyll, lasso och spegling, och en förhandsvisning av hur posen ser ut i terminalen. Ändrade poser sparas på lådan och används både i terminalen och på datorlägets sida. Originalen i paketet ändras aldrig.

![Poseditorn](docs/screenshots/poser.png)

### Spelet Mycel

På `http://dagag.local:8080/spel` finns ett litet spel. Du är Lumi, en kantarell, och låter mycelet växa under jorden. Håll uppil för att växa och vänster/höger för att styra, och tryck E för att grena. Samla vattendroppar, löv och maskar för poäng, och undvik mullvadarna som biter av trådar. Banorna genereras från en seed, så samma seed ger samma bana. Rekordet sparas på lådan.

![Mycel, en bana i spel](docs/screenshots/mycel.png)

![Lumis gång](docs/screenshots/lumi-walk.gif)

### Välkomstskärm vid SSH

När du loggar in med SSH visar lådan en kort skärm (`dagag welcome`) med adress, länk, tjänsterna, senaste testet, webbadresserna och de vanligaste kommandona.

![Välkomstskärmen](docs/screenshots/welcome.png)

## Hårdvara

- Raspberry Pi 2 eller nyare, med Raspberry Pi OS (Raspbian) trixie
- microSD-kort (32 GB är lagom)
- nätverkskabel
- nätaggregat, 5,1 V och 2,5 A
- valfritt: BBC micro:bit v2 och en USB-kabel som klarar data, inte bara laddning
- valfritt: USB-C-till-Ethernet-adapter för Mac-datorer utan nätverksport

## Kom igång

Den fullständiga steg-för-steg-guiden finns i [`deploy/INSTALL.md`](deploy/INSTALL.md). Den går igenom flashning, partitioner, paket, nätverksinställningar, brandvägg och tjänster. I korthet:

```bash
# paket (se INSTALL.md A3 för hela listan)
sudo apt install -y python3-venv dnsutils iputils-ping iproute2 lldpd avahi-daemon nftables

# koden ligger i /opt/dagag/app, installeras i en egen venv
sudo python3 -m venv /opt/dagag/venv
sudo /opt/dagag/venv/bin/pip install /opt/dagag/app
sudo /opt/dagag/venv/bin/pip install flask waitress
sudo ln -sf /opt/dagag/venv/bin/dagag /usr/local/bin/dagag

# tjänster: datorläget (webben) och fältläget
sudo install -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/
sudo install -m 0644 /opt/dagag/app/deploy/dagag-field.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now dagag-web dagag-field
```

Det här är en sammanfattning, inte en komplett installation. Användaren `dagag`, data-partitionen, `/etc/dagag/dagag.env`, lldpd, NetworkManager och brandväggen sätts upp i `deploy/INSTALL.md`. D.U.B.A.R. ska ligga i `/opt/dagag/dubar` för att datorläget ska fungera.

## Säkerhet och integritet

- Lådan läser bara. Datorläget kör D.U.B.A.R. i skrivskyddat läge och ändrar inget på datorn.
- Webbsidorna (`/pc`, `/manual`, `/poser`, `/spel`) svarar bara när lådan sitter i en direktkabel mot en dator: lådan har bara en 169.254-adress och klienten också. Annars ger de 404.
- Brandväggen (`deploy/nftables.conf`, nftables) har policy drop för inkommande trafik.
- Rapporter innehåller nätverksuppgifter från de nät lådan kopplats in i. Kör `dagag purge --all` efter varje uppdrag. Radering på ett SD-kort garanterar inte att data är borta, så en förlorad låda kan betyda läckt historik sedan senaste rensning.
- Lådan skickar ingenting någonstans. Alla sidor och teckensnitt serveras från lådan själv.
- D.U.B.A.R. kan anonymisera sina rapporter (namn på dator och användare, serienummer, e-post, wifi-namn, IP och MAC) med flaggan `--anonymize`.

## Utveckling

```bash
make init test lint        # DAGAG_DATA_DIR=./var som standard
python3 -m pytest -q tests
node tests/js/test_spel_gen.js
```

Testerna kräver varken nätverk eller root. Kontraktet som styr bygget finns i [`CONTRACT.md`](CONTRACT.md), och API:erna är beskrivna i `docs/PC-MODE-API.md` och `docs/POSER-API.md`. CI (GitHub Actions, `.github/workflows/tests.yml`) kör samma tester vid varje push.

## Relaterat

D.U.B.A.R. (Diagnostic Utility Before Admin Resolution), felsökningsverktyget som körs på datorn, finns på https://github.com/jondub94.

## Licens

MIT, se [`LICENSE`](LICENSE).
