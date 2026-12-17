# Installera Dagag på en Raspberry Pi 2 – del A (grund)

Del A gör Pin redo för steg 1 och 2. **Overlay och härdning ingår inte här** (de kommer i del B, steg 3; säkerhetsdelen B1 finns längre ner). Koppla inte in lådan på någon annans nät förrän del B är klar.

Allt här är neutralt: inget är knutet till en viss arbetsplats. Det som skiljer mellan platser ställs in efteråt med `dagag settings set`.

Skriv in svaren från kontrollerna i `docs/PLATFORM.md` medan du går.

---

## A0. Innan du börjar

- Raspberry Pi 2 Model B, microSD (32 GB), officiellt nätaggregat eller minst 2 A, nätverkskabel.
- En laptop med SSH-nyckel (`ssh-keygen -t ed25519`).
- **En dator som kan köra Linux en stund**, för att dela upp SD-kortet (A2). En Ubuntu-live-USB på din laptop räcker, eller en Linux-dator i skolans labb.
- Projektmappen `dagag` på din laptop (koden kopieras till Pin med `scp`, inget publiceras online).

## A1. Flasha

1. Raspberry Pi Imager → enhet **Raspberry Pi 2** → **Raspberry Pi OS Lite (32-bit)**.
2. Inställningar i Imager:
   - värdnamn `dagag`
   - din egen användare (inte `pi`)
   - SSH: bara publik nyckel (klistra in din `~/.ssh/id_ed25519.pub`)
   - inget wifi
   - tidszon och tangentbord
3. Sätt i kortet, koppla kabel till en router med DHCP, slå på strömmen.
4. Vänta tills `ssh <användare>@dagag.local` fungerar. Ta tid från ström till SSH och skriv in i `PLATFORM.md`.
5. Kör och spara svaren:

```bash
cat /etc/os-release
uname -r
python3 --version
nmcli --version
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS
ls /sys/class/leds
cat /sys/class/leds/ACT/trigger 2>/dev/null || cat /sys/class/leds/led0/trigger
cat /sys/class/net/eth0/speed /sys/class/net/eth0/duplex
```

## A2. Data-partitionen

Kan skjutas upp om du inte har en Linux-dator till hands. Allt i del A fungerar utan den (se A4).

Vid första uppstarten växer rotpartitionen till hela kortet. Vi krymper den i efterhand på en Linux-dator, eftersom det fungerar oavsett hur just din version av Raspberry Pi OS sköter tillväxten.

1. På Pin: `sudo poweroff`. Ta ut kortet.
2. Sätt kortet i Linux-datorn och starta **GParted**.
3. Välj SD-kortet (kontrollera storleken så att du inte tar fel disk!).
4. Högerklicka på rotpartitionen (ext4, `rootfs`) → *Resize/Move* → ny storlek **8192 MiB**. Verkställ.
5. Skapa en ny partition i det lediga utrymmet efter den: **ext4**, etikett **`DAGAGDATA`**. Verkställ.
6. Tillbaka i Pin och starta. Kontrollera:

```bash
lsblk -o NAME,SIZE,FSTYPE,LABEL
# Förväntat: mmcblk0p1 (vfat, bootfs), mmcblk0p2 (ext4, ~8G), mmcblk0p3 (ext4, DAGAGDATA)
```

Om roten har vuxit igen efter omstarten: notera det i `PLATFORM.md` och säg till agenten innan du går vidare.

## A3. Paket

Kräver internet: Pin ska sitta i en router (direktkabel till en dator ger inget internet). `sudo` frågar efter lösenordet för din användare; det syns inte när du skriver. Kontrollera strömmen efteråt med `vcgencmd get_throttled` (ska vara `0x0`).

```bash
sudo apt update
sudo apt full-upgrade -y
sudo apt install -y python3-venv dnsutils iputils-ping iproute2 lldpd avahi-daemon \
                    nftables linux-sysctl-defaults fake-hwclock tcpdump
```

`tcpdump` behövs bara för verifieringar och kan tas bort efter del B.

## A4. Användaren `dagag` och data-partitionen

```bash
sudo useradd --system --home-dir /var/lib/dagag --no-create-home --shell /usr/sbin/nologin dagag
sudo usermod -aG _lldpd dagag
sudo mkdir -p /var/lib/dagag
# Bara om A2 är gjord (DAGAGDATA finns i lsblk). Annars: hoppa över de tre raderna nedan,
# /var/lib/dagag blir en vanlig mapp på roten tills vidare.
echo 'LABEL=DAGAGDATA  /var/lib/dagag  ext4  defaults,nosuid,nodev,noexec,noatime  0  2' | sudo tee -a /etc/fstab
sudo systemctl daemon-reload
sudo mount /var/lib/dagag
sudo chown dagag:dagag /var/lib/dagag
sudo chmod 0700 /var/lib/dagag
findmnt /var/lib/dagag      # ska visa ext4 och rw
```

## A5. `/etc/dagag` och hemligheter

```bash
sudo mkdir -p /etc/dagag
sudo install -o root -g dagag -m 0640 /dev/null /etc/dagag/dagag.env
SECRET=$(python3 -c 'import secrets;print(secrets.token_hex(32))')
printf 'DAGAG_DATA_DIR=/var/lib/dagag\nDAGAG_ADMIN_USER=admin\nDAGAG_SECRET_KEY=%s\nDAGAG_BIND_HOST=0.0.0.0\nDAGAG_BIND_PORT=8080\n' "$SECRET" \
  | sudo tee /etc/dagag/dagag.env >/dev/null
unset SECRET
date +%F | sudo tee /etc/dagag/last-update >/dev/null
```

Lösenordshashen för admin-dashboarden läggs till i steg 5. Läs aldrig in `dagag.env` med `source`.

## A6. lldpd: bara lyssna, aldrig sända

```bash
sudo cp deploy/default-lldpd /etc/default/lldpd     # från repot
sudo systemctl restart lldpd
# Debian levererar lldpcli som 4750 _lldpd:adm, så bara gruppen adm får köra den.
# Byt grupp till _lldpd (dagag är medlem) i stället för att ge dagag adm (adm läser loggar):
sudo dpkg-statoverride --remove /usr/sbin/lldpcli          # paketet har redan en override (_lldpd adm)
sudo dpkg-statoverride --update --add _lldpd _lldpd 4750 /usr/sbin/lldpcli
sudo -u dagag lldpcli show neighbors                # ska svara, utan "permission denied"
sudo lldpcli show configuration | grep -i receive    # "Receive mode: yes"
```

## A7. ping utan root

```bash
sysctl net.ipv4.ping_group_range        # ska täcka dagags grupp-id (t.ex. "0 2147483647")
getent group dagag
sudo -u dagag ping -c1 -i 0.2 "$(ip -4 route show default | awk '{print $3; exit}')"
```

Om ping ger *Operation not permitted*: kontrollera att `linux-sysctl-defaults` är installerat och starta om.

## A8. NetworkManager

Gör det i **två steg**. Över direktkabel går SSH just nu via IPv6 link-local (`fe80::`). Stänger du av IPv6 innan IPv4-fallback fungerar låser du ute dig själv. Gör A8 med Pin i routern.

**Steg 1: fallback och DHCP (IPv6 lämnas på):**

```bash
nmcli -t -f NAME,DEVICE connection show       # hitta profilen för eth0 (oftast "Wired connection 1", stort W)
CON="<namnet från raden ovan>"
sudo nmcli connection modify "$CON" \
  ipv4.dhcp-timeout infinity \
  connection.autoconnect-retries 0 \
  ipv4.dhcp-send-hostname no \
  ipv4.link-local fallback
sudo nmcli connection up "$CON"
nmcli -f ipv4.link-local,ipv4.dhcp-timeout,ipv6.method connection show "$CON"
ls /etc/netplan/                                 # NetworkManager skriver tillbaka hit på Trixie
```

`ipv4.link-local fallback` kräver NetworkManager 1.48 eller senare (Pin har 1.52.1). Med den får Pin en 169.254-adress när ingen DHCP svarar, och släpper den när DHCP kommer.

**Kontroll av direktkabel (grunden för datorläget):**

1. Koppla Pin direkt till laptopen med kabel.
2. Vänta 1–2 minuter.
3. På Pin (via `ssh pi@dagag.local`, går fortfarande över IPv6): `ip -4 addr show eth0` → en `169.254.x.x`-adress.
4. På laptopen: `ipconfig` (Windows) eller `ip -4 addr` → också en `169.254.x.x`-adress.
5. På laptopen: `ping -4 dagag.local` → svar från 169.254.x.x.
6. Skriv in resultatet i `PLATFORM.md`. Koppla sedan tillbaka Pin till routern och kontrollera att den får en vanlig adress igen.

**Steg 2: stäng av IPv6, bara om kontrollen ovan gick igenom:**

```bash
sudo nmcli connection modify "$CON" ipv6.method disabled
sudo nmcli connection up "$CON"
```

Om 169.254 inte kommer på direktkabel: hoppa över steg 2, skriv det i `PLATFORM.md` och säg till agenten (alternativet är `avahi-autoipd`).

## A9. Klockan

```bash
echo 'FILE=/var/lib/dagag/fake-hwclock.data' | sudo tee /etc/default/fake-hwclock
sudo fake-hwclock save
ls -l /var/lib/dagag/fake-hwclock.data
```

## A10. cloud-init

Raspberry Pi OS på Trixie kör cloud-init vid första uppstarten. Stäng av det efteråt så att det inte skriver om inställningar senare:

```bash
sudo touch /etc/cloud/cloud-init.disabled
```

## A11. SSH-nyckelns fingeravtryck

```bash
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Skriv in det i `PLATFORM.md`. Om du någon gång klonar kortet till en ny låda: kör `sudo rm /etc/ssh/ssh_host_* && sudo ssh-keygen -A` och skapa en ny `DAGAG_SECRET_KEY` på den nya lådan.

## A12. Installera Dagag

Från laptopen (PowerShell: `PS C:\>`, **inte** på Pin), i mappen där `dagag` ligger:

```bash
scp -r dagag <användare>@dagag.local:~/dagag-app
```

Sedan på Pin:

```bash
sudo mkdir -p /opt/dagag
sudo rm -rf /opt/dagag/app && sudo mv ~/dagag-app /opt/dagag/app
sudo chown -R root:root /opt/dagag/app
sudo chmod -R u=rwX,go=rX /opt/dagag/app        # filer från Windows-scp kan sakna läsrätt för andra
sudo python3 -m venv /opt/dagag/venv
sudo /opt/dagag/venv/bin/pip install /opt/dagag/app
sudo ln -sf /opt/dagag/venv/bin/dagag /usr/local/bin/dagag
sudo -u dagag env DAGAG_DATA_DIR=/var/lib/dagag /opt/dagag/venv/bin/python -m dagag.core.db
sudo -u dagag dagag status
```

Dagags data är bara läsbar för användaren `dagag`, så CLI:t körs som `sudo -u dagag dagag ...`.

## A13. DUBAR (behövs först i steg 6, men kan läggas dit nu)

Från laptopen:

```bash
scp -r dubar <användare>@dagag.local:~/dubar
```

På Pin (byt `1.6.1` mot versionen överst i DUBAR:s `CHANGELOG.md`):

```bash
sudo rm -rf /opt/dagag/dubar && sudo mv ~/dubar /opt/dagag/dubar
sudo chown -R root:root /opt/dagag/dubar
sudo chmod -R u=rwX,go=rX /opt/dagag/dubar
sudo rm -rf /opt/dagag/dubar/reports /opt/dagag/dubar/.github   # inga gamla rapporter på lådan
echo "1.6.1" | sudo tee /opt/dagag/dubar/DAGAG_DUBAR_TAG
```

## A14. Klart med del A när

- [ ] `lsblk` visar tre partitioner och `findmnt /var/lib/dagag` visar ext4, rw
- [ ] `sudo -u dagag lldpcli show neighbors` och `sudo -u dagag ping -c1 -i 0.2 <gateway>` fungerar
- [ ] Direktkabel till laptopen ger 169.254-adresser på båda sidor
- [ ] `sudo -u dagag dagag status` visar läge, länk och adress
- [ ] `docs/PLATFORM.md` är ifylld
- [ ] Du har tagit en avbildning av SD-kortet (Win32 Disk Imager eller `dd`)

## Datorläget (steg 6, förhandsversion)

Webbservern för datorläget (`dagag web serve`). Admin-dashboarden finns inte än; bara `/pc` svarar, och bara när
Dagag sitter i en direktkabel mot en dator (inga DHCP-adresser, bara 169.254.x.x). Kräver att DUBAR ligger i
`/opt/dagag/dubar` (A13) och att databasen är skapad (A12).

```bash
sudo /opt/dagag/venv/bin/pip install flask waitress
sudo rm -rf /opt/dagag/app && sudo mv ~/dagag-app /opt/dagag/app     # ny kod från laptopen, som i A12
sudo chown -R root:root /opt/dagag/app && sudo chmod -R u=rwX,go=rX /opt/dagag/app
sudo /opt/dagag/venv/bin/pip install setuptools        # en gång, med internet: då kan koden installeras utan internet
sudo /opt/dagag/venv/bin/pip install --force-reinstall --no-deps --no-build-isolation /opt/dagag/app
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/dagag-web.service
sudo systemctl daemon-reload
sudo systemctl enable --now dagag-web
sudo systemctl status dagag-web --no-pager
```

Värd och port kommer från `/etc/dagag/dagag.env` (`DAGAG_BIND_HOST`, `DAGAG_BIND_PORT`, standard `0.0.0.0:8080`).
Ändrar du dem: `sudo systemctl restart dagag-web`. `dagag settings set pc_mode_enabled 0` stänger datorläget.

Poseditorn för D.A.G.A.G.:s poser finns på `/poser`: öppna `http://dagag.local:8080/poser` i datorns webbläsare över direktkabeln
(samma villkor som `/pc`, ingen inloggning i den här enkla versionen). Ändrade poser sparas i `/var/lib/dagag/poses` och används direkt
av terminalen och av datorlägets sida; paketets original i `/opt/dagag` ändras aldrig och en uppdatering skriver inte över ändringarna.
Ångra alla ändringar på en gång: `sudo rm -rf /var/lib/dagag/poses`.

Prova med direktkabel (Dagag till datorn, ingen switch, ingen DHCP-server):

1. Vänta tills båda har 169.254-adresser (Windows kan behöva upp till en minut). Lådans adress står i `sudo -u dagag dagag status`.
2. Öppna `http://dagag.local:8080/pc` i datorns webbläsare. Fungerar inte mDNS: `http://<lådans 169.254-adress>:8080/pc`.
3. Klicka GODKÄNN. Windows laddar ner `dagag-start.cmd`; Mac/Linux visar en rad att klistra in i Terminal.
4. När DUBAR körts klart visas rapporten i webbläsaren. Körningen ligger kvar i `dagag runs list` (typ `pc`).

**Mac och Linux** (simulerat 2026-11-30, inte provat på riktig dator än):

- **Mac** tar en 169.254-adress av sig själv och hittar `dagag.local`. Sidan visar en rad att klistra in i Terminal (Cmd+Mellanslag, skriv Terminal).
- **Linux med NetworkManager** (Ubuntu, Fedora m.fl.) tar ofta **ingen** adress alls när det saknas DHCP, och når då inte D.A.G.A.G. Slå på link-local för den trådbundna anslutningen en gång:
  ```
  nmcli -t -f NAME,DEVICE connection show --active        # namnet på den trådbundna anslutningen
  sudo nmcli connection modify "<namn>" ipv4.link-local fallback ipv4.dhcp-timeout 10
  sudo nmcli connection up "<namn>"
  ```
  (Äldre NetworkManager utan `fallback`: skapa en egen anslutning med `ipv4.method link-local`.)
  Hittas inte `dagag.local` (avahi saknas): använd lådans 169.254-adress, den står i `sudo -u dagag dagag status`.

Svarar sidan 404: kontrollera att `ip -4 addr show eth0` bara visar en 169.254-adress och att datorns adress också är 169.254.x.x.
Loggar: `journalctl -u dagag-web -e`.

## Telefonläget

Med telefonläget kan D.A.G.A.G. kolla en telefon (Android, GrapheneOS eller iPhone) som sitter i Pins USB-port. Pin kör
D.U.B.A.R.:s skrivskyddade telefonkoll (`/opt/dagag/dubar/phone/dubar-phone.sh`) själv, som användaren `dagag`, och visar rapporten
i samma sida som datorläget. Inget ändras på telefonen. Sidan: `http://dagag.local:8080/pc` > "Kolla en telefon" (samma villkor som
datorläget: bara direktkabel, klient 169.254.x.x). Utan verktygen fungerar resten som vanligt; sidan säger då vilka paket som saknas.

**Pin:** paket, adb-nycklar och udev-regel.

```bash
sudo apt install adb libimobiledevice-utils usbmuxd
sudo install -d -o dagag -g dagag -m 0700 /var/lib/dagag/adb          # adb-nycklarna (HOME för adb), så att "Tillåt alltid" överlever omstart
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/51-dagag-android.rules /etc/udev/rules.d/51-dagag-android.rules
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=usb
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/dagag-web.service
sudo systemctl daemon-reload && sudo systemctl restart dagag-web
```

- **adb** pratar med Android-telefoner direkt över USB. Udev-regeln `51-dagag-android.rules` ger gruppen `dagag` läs- och skrivrätt (`GROUP="dagag", MODE="0660"`)
  för USB-enheter från Google (18d1), Samsung (04e8), OnePlus (2a70), Xiaomi (2717), Motorola (22b8), Sony (0fce), LG (1004), Huawei (12d1) och Nothing (2b0e).
  Saknas din tillverkare: `lsusb` visar id:t (före kolonet), lägg till en rad i regelfilen. GrapheneOS-telefoner (Pixel) använder Googles id.
  Visar sidan "D.A.G.A.G. får inte röra USB-porten" är det här regeln som inte slagit till (`adb devices -l` säger "no permissions").
- **adb-nycklarna** hamnar i `/var/lib/dagag/adb/.android/` (adb får `HOME=/var/lib/dagag/adb` av Dagag). Katalogen ägs av `dagag`, läge 0700, ligger på data-partitionen
  och rensas med `sudo rm -rf /var/lib/dagag/adb` (då frågar telefonen om Tillåt på nytt).
- **usbmuxd** måste köra för iPhone. Paketet installerar en udev-regel som startar den när en iPhone sätts i (socket-aktivering, `/var/run/usbmuxd`); inget extra
  att slå på. Kontroll: sätt i en iPhone och kör `systemctl status usbmuxd` (ska vara `active`), sedan `idevice_id -l` (visar ett udid).
  iPhone behöver ingen rättighet på USB-noden för `dagag`: webbtjänsten pratar bara med usbmuxd över socketen.
- **Webbtjänsten** (`deploy/dagag-web.service`) har tre tillägg, annars gömmer `PrivateDevices=yes` USB-noderna: `BindPaths=-/dev/bus/usb` (binder in USB-noderna i
  den privata `/dev`) och `DeviceAllow=char-usb_device rw` (släpper till USB-enheter för läsning och skrivning). Allt annat i härdningen är orört. Grupprättigheten kommer
  från udev-regeln (`GROUP="dagag"`), så ingen `SupplementaryGroups` behövs. adb startar en server på `127.0.0.1:5037` (AF_INET är redan tillåtet) och libusb använder
  netlink (AF_NETLINK, redan tillåtet). **Inte provat på riktig Pin än:** om `adb devices -l` ändå inte ser telefonen under tjänsten men fungerar som `sudo -u dagag adb devices -l`
  i ett vanligt skal, byt `PrivateDevices=yes` mot `PrivateDevices=no` plus `DevicePolicy=closed` och behåll `DeviceAllow=char-usb_device rw`
  (och ändra raden i `tests/test_deploy_security.py`), och skriv det i `docs/PLATFORM.md`.

**Utan internet på Pin (direktkabel).** Ladda ner paketen på en Windows-dator med internet och installera dem med
`deploy/install-phone-tools.sh`. Skriptet kontrollerar varje .deb mot Pins signerade paketlista (`apt-cache show` SHA256),
stoppar om en enda fil inte stämmer, lägger filerna i apt-cachen och kör `apt-get install --no-download`, och gör sedan
samma steg som ovan (adb-katalogen, udev-regeln, tjänstefilen). Versionerna nedan gällde 2026-12-11 (Raspbian trixie armhf).
Har Pin fått nyare paketlistor kan apt vilja ha andra versioner: kör då `sudo apt install --print-uris adb libimobiledevice-utils usbmuxd`
på Pin för att se de aktuella adresserna.

```powershell
$d="$env:USERPROFILE\Desktop\dagag-projekt\pin-debs"; New-Item -ItemType Directory -Force $d | Out-Null; $b='http://raspbian.raspberrypi.com/raspbian/pool/main/'; @('a/android-platform-tools/android-liblog_34.0.5-12%2bb1_armhf.deb','a/android-platform-tools/android-libbase_34.0.5-12%2bb1_armhf.deb','a/android-platform-external-boringssl/android-libboringssl_13.0.0%2br24-2%2brpi1_armhf.deb','a/android-platform-tools/android-libcutils_34.0.5-12%2bb1_armhf.deb','a/android-platform-tools/android-libziparchive_34.0.5-12%2bb1_armhf.deb','p/protobuf/libprotobuf32t64_3.21.12-11%2bdeb13u1_armhf.deb','a/android-udev-rules/android-udev-rules_0%7e20250314%2bds-5_all.deb','a/android-platform-tools/adb_34.0.5-12%2bb1_armhf.deb','libp/libplist/libplist-2.0-4_2.6.0-2%2bb1_armhf.deb','libi/libimobiledevice-glue/libimobiledevice-glue-1.0-0_1.3.1-1_armhf.deb','libu/libusbmuxd/libusbmuxd-2.0-7_2.1.0-1_armhf.deb','libi/libimobiledevice/libimobiledevice-1.0-6_1.3.0%2bgit20250228-2_armhf.deb','libt/libtatsu/libtatsu0_1.0.3-1_armhf.deb','libi/libimobiledevice/libimobiledevice-utils_1.3.0%2bgit20250228-2_armhf.deb','u/usbmuxd/usbmuxd_1.1.1-6%2bdeb13u1_armhf.deb') | ForEach-Object { $f=[uri]::UnescapeDataString(($_ -split '/')[-1]); Invoke-WebRequest -UseBasicParsing ($b+$_) -OutFile (Join-Path $d $f) }; (Get-ChildItem $d -Filter *.deb).Count
```

Lägg `deploy/install-phone-tools.sh` i samma mapp och kör:

```powershell
scp -r "$env:USERPROFILE\Desktop\dagag-projekt\pin-debs" pi@169.254.100.27:~/pin-debs
ssh -t pi@169.254.100.27 "bash ~/pin-debs/install-phone-tools.sh"
```

Kör hela kontrollen som ett skript på Pin, inte som en lång rad i PowerShell: PowerShell 5.1 ändrar citattecken i argument till `ssh`.

**Prova:**

1. Android: slå på USB-felsökning (Inställningar > Om telefonen > tryck på Byggnummer 7 gånger, sedan Utvecklaralternativ > USB-felsökning), sätt i telefonen, kontrollera som
   `dagag`: `sudo -u dagag env HOME=/var/lib/dagag/adb adb devices -l` ska visa `unauthorized` (tryck Tillåt på telefonen) och sedan `device`.
2. iPhone: lås upp, sätt i, `sudo -u dagag idevice_id -l` ska visa ett udid. Pin parar aldrig ihop av sig själv: det sker bara när du klickar PARA IHOP i sidan
   (det sparar ett förtroendebevis på iPhonen och på Pin. Pin lagrar det via usbmuxd, normalt i `/var/lib/lockdown`; annars under `/var/lib/dagag/adb/.config/libimobiledevice`.
   Inte verifierat på riktig Pin än: titta var `.plist`-filen hamnar efter första ihopparningen och skriv det i `docs/PLATFORM.md`. Ta bort ihopparningen på Pin genom att radera filen).
3. Öppna `http://dagag.local:8080/pc` från en dator över direktkabeln, klicka "Kolla en telefon" och följ stegen. Resultatet ligger kvar i `dagag runs list` (typ `phone`)
   och micro:biten visar `running` under kollen och sedan ok/degraded/failed.

Serienummer, udid och telefonens namn sparas aldrig (inte i databasen, inte i rapporterna, inte i loggen). Rapporten följer samma läsregel som datorrapporter:
bara klienten som startade kollen, under samma uppstart.

## Välkomstmeddelande vid inloggning

När du loggar in med SSH visar Pin en kort välkomstskärm (`dagag welcome`): adress, länk, tjänsterna, senaste testet, adresserna
till webbsidorna och de vanligaste kommandona. Den visas bara vid interaktiv inloggning, inte vid `ssh dagag.local "kommando"`.
Dessutom får din användare (t.ex. `pi`) ett skalkommando `dagag …` som slipper `cd /tmp && sudo -u dagag`. Kör från datorn
(PowerShell-vänlig rad med enkla citattecken; ny kod ska redan ligga i `/opt/dagag/app`, se A12):

```powershell
ssh -t pi@dagag.local 'sudo install -o root -g root -m 0755 /opt/dagag/app/deploy/update-motd-dagag /etc/update-motd.d/20-dagag && sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/profile-dagag.sh /etc/profile.d/dagag.sh && sudo cp -n /etc/motd /etc/motd.orig && sudo truncate -s 0 /etc/motd && /opt/dagag/venv/bin/dagag welcome'
```

- `20-dagag` körs av `pam_motd` som root. Skärmen läser bara (ingen databas skrivs, inga filer skapas i `/var/lib/dagag`) och har
  `timeout 3`, så en trasig tjänst kan aldrig hänga inloggningen.
- `/etc/profile.d/dagag.sh` läses av nya interaktiva skal (logga ut och in igen). `sudo` frågar efter lösenordet en gång per
  sudo-timeout. `sudo -u dagag /opt/dagag/venv/bin/dagag …` fungerar som förut.
- Raderna med `/etc/motd` är valfria: de tömmer Debians juridiska text (originalet sparas i `/etc/motd.orig`). Utelämna dem om du vill
  behålla texten.
- Testa utan att logga ut: `/opt/dagag/venv/bin/dagag welcome` (färg i terminal; `--color` tvingar färg, `--no-color` stänger av).

**Ångra:**

```powershell
ssh -t pi@dagag.local 'sudo rm -f /etc/update-motd.d/20-dagag /etc/profile.d/dagag.sh && if [ -f /etc/motd.orig ]; then sudo cp /etc/motd.orig /etc/motd; fi'
```

## Fältläget

Fältläget (`dagag-field.service`, `dagag field watch`) bevakar nätverkskabeln, kör `diagnose network` själv när du kopplar in
Pin i ett uttag och visar läget på den gröna ACT-lampan och, om den sitter i, på en BBC micro:bit v2 över USB. Det kräver
databasen (A12) och att `dagag` finns (A4). Webben (`dagag-web`) behövs inte, men om den körs delar de `/run/dagag`.

**Pin:** installera lampregeln, tjänsten och gruppen. Kör från `/opt/dagag/app` (ny kod enligt A12).

```bash
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/99-dagag-led.rules /etc/udev/rules.d/99-dagag-led.rules
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=leds
ls -l /sys/class/leds/ACT/trigger /sys/class/leds/ACT/brightness      # grupp dagag, g+w (-rw-rw-r--)

sudo usermod -aG dialout dagag                                          # micro:biten (/dev/ttyACM0)
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-field.service /etc/systemd/system/dagag-field.service
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/dagag-web.service   # nu med RuntimeDirectory=dagag
sudo systemctl daemon-reload
sudo systemctl restart dagag-web          # bara om webben redan körs
sudo systemctl enable --now dagag-field
```

Heter lampan `led0` i stället för `ACT` (äldre kärna) matchar regeln den också. Fungerar `ls -l` inte som ovan: kör
`sudo udevadm trigger --subsystem-match=leds --action=add` och titta igen.

**Pin:** kontrollera att den går.

```bash
systemctl is-active dagag-field            # active
journalctl -u dagag-field -n 20            # inga "kan inte skriva trigger", inga fel
ls -l /run/dagag/                          # diagnose.lock (och led_override.json när datorläget eller USB-exporten använt den)
```

Står det "ingen ACT-lampa hittades" eller "kan inte skriva trigger/brightness" i loggen går tjänsten ändå vidare, utan lampa.
Då saknas lampregeln eller så har inte udev körts om (se ovan).

**micro:biten** (valfri): flasha `tools/microbit/dagag_microbit.py` på https://python.microbit.org och koppla den med USB till Pin.
Den hittas som `/dev/serial/by-id/*micro*bit*` (annars `/dev/ttyACM*`). Dras den ur eller kopplas in senare tar Pin upp
kontakten igen inom några sekunder. **Så länge `dagag-field` körs äger den `/dev/ttyACM0`:** vill du prova med
`echo "S:ok" > /dev/ttyACM0` för hand, stoppa tjänsten först (`sudo systemctl stop dagag-field`) och starta den efteråt.

**Testlista:**

- [ ] Dra ut kabeln: lampan går till en kort puls var tredje sekund (`no_link`), micro:biten visar den ledsna gubben som andas.
- [ ] Koppla in kabeln i ett vanligt vägguttag: vågen i någon sekund, sedan ringarna på vattnet medan testerna går
      (upp till en minut, test 9 tar längst), sedan resultatet: fast sken = OK, 1 s på/1 s av = DEGRADED, snabbt blink = FAILED.
      `sudo -u dagag dagag runs list` visar en körning med trigger `field`.
- [ ] Knapp A på micro:biten gör en ny diagnos (bara när kabeln sitter i och ingen diagnos pågår). `sudo -u dagag dagag diagnose network`
      medan fältläget kör svarar "diagnos pågår" (exitkod 3). Knapp A+B visar senaste resultatet igen, knapp B rullar IP-adressen.
- [ ] Dra ut kabeln mitt i en diagnos: lampan blir `no_link` direkt, körningen sparas ändå.
- [ ] Koppla kabeln direkt till en dator (ingen DHCP): först ringar på vattnet. Hinner Pin inte få sin 169.254-adress innan
      testet startar körs ett vanligt test som slutar med FAILED/DHCP (✖ DHCP på micro:biten) – det är sant, kabeln har ingen DHCP.
      Har Pin redan en 169.254-adress startar ingen diagnos och ringarna står kvar. Öppna `http://dagag.local:8080/pc` på datorn: lampan går till två korta blink och micro:biten visar datorsymbolen
      (`pc_waiting`); när D.U.B.A.R.:s resultat laddats upp visas OK/varning/fel. Dra kabeln: tillbaka till `no_link`.
- [ ] `sudo systemctl restart dagag-field` och `sudo systemctl stop dagag-field`: lampan går tillbaka till sin vanliga funktion
      (`cat /sys/class/leds/ACT/trigger` visar `[mmc0]` igen).

**Stoppa fältläget:**

```bash
sudo systemctl disable --now dagag-field
```

Ångra helt: `sudo rm /etc/systemd/system/dagag-field.service /etc/udev/rules.d/99-dagag-led.rules && sudo systemctl daemon-reload`.

## Del B1 – säkerhet (steg 3)

Det här är första halvan av del B. Allt här görs på Pin med SSH och går att ångra. **Overlay (skrivskyddad rot), fältläget och LED kommer i nästa del (B2) och ingår inte här.** Koppla fortfarande inte in lådan på kundnät.

Regler för hela avsnittet:

- Gör varje **Pin** i tur och ordning. Kör verifieringen innan du går vidare.
- Ha **minst en SSH-session öppen hela tiden** och testa nya saker i en *andra* session. Stänger du den första förlorar du din räddningslina.
- Lådan ska sitta i en router med DHCP medan du gör detta (internet behövs för `apt`).
- Filerna ligger i `/opt/dagag/app/deploy/` (kopierade i A12 eller datorläget). Har du nyare kod: kopiera om den först, som i A12.

### B1a. Brandvägg (nftables)

**Pin:** installera, kontrollera filen och lägg ut en nödbroms *innan* du slår på.

```bash
sudo apt install -y nftables
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/nftables.conf /etc/nftables.conf
sudo nft -c -f /etc/nftables.conf && echo "SYNTAX OK"
```

Fortsätt bara om det står `SYNTAX OK`. `nft -c` kontrollerar bara filen och ändrar ingenting.

**Pin:** nödbroms. Om du låser ute dig tömmer Pin själv regelverket efter 5 minuter (då är alla portar öppna igen, så du kommer in).

```bash
sudo systemd-run --unit=dagag-nft-safety --on-active=5min /usr/sbin/nft flush ruleset
systemctl list-timers dagag-nft-safety.timer --no-pager
```

**Pin:** slå på (med din SSH-session öppen) och testa i en ny session.

```bash
sudo systemctl enable --now nftables
sudo nft list ruleset | head -50
```

Öppna nu ett **nytt** terminalfönster på laptopen och kör `ssh <användare>@dagag.local`. Fungerar det, och `ping dagag.local` svarar: stäng av nödbromsen.

```bash
sudo systemctl stop dagag-nft-safety.timer
systemctl list-timers --no-pager | grep dagag-nft || echo "nödbroms avstängd"
sudo nft list chain inet dagag input | grep -E "policy drop|dport 22|dport 8080|dport 5353"
```

Verifiera att reglerna överlever omstart: `sudo reboot`, logga in igen och kör `sudo nft list chain inet dagag input | head -3` (ska visa `policy drop`).

**Ångra:** `sudo systemctl disable --now nftables && sudo nft flush ruleset`.

Noteringar:

- Port 8080 är öppen från alla nät. Appen avgör själv vad som svarar: med direktkabel allt, i ett vanligt nät bara manualen, Mycel och G.Y.M., och poseditorn och datorläget efter inloggning (lösenordet sätts med `sudo dagag web password`). Vill du stänga nätverksläget helt: lägg till `ip saddr 169.254.0.0/16` före `accept` i 8080-regeln i `/etc/nftables.conf`, kontrollera med `nft -c -f` och kör `sudo systemctl restart nftables`.
- LLDP/CDP är lager 2 och påverkas inte av brandväggen.
- Gör ändringar i `deploy/nftables.conf` i repot och installera om med första kommandot ovan. Redigera inte bara `/etc/nftables.conf` på lådan.

### B1b. Ta bort Raspberry Pi Connect

**Pin:** `rpi-connect-lite` öppnar en fjärråtkomst via Raspberry Pi:s moln. Den ska bort.

```bash
sudo apt purge -y rpi-connect-lite rpi-connect
sudo apt autoremove -y
dpkg -l | grep -i rpi-connect || echo "rpi-connect borta"
systemctl --user list-unit-files 2>/dev/null | grep -i rpi-connect || true
sudo ss -tulpn
```

Meddelandet `Unable to locate package rpi-connect` är okej, det betyder bara att just det paketet inte fanns. Förväntat i `ss`: bara 22, 5353 (avahi), 8080 (när webben körs), samt UDP 68 (DHCP-klienten) och lokala portar på 127.0.0.1.

**Ångra:** `sudo apt install -y rpi-connect-lite` (görs normalt inte).

### B1c. SSH: bara nyckel

**Risk:** får du fel här kan du bli utelåst från lådan (då hjälper bara tangentbord och skärm, eller SD-kortet i en dator). Därför görs det i den här ordningen.

**Pin:** bekräfta att **båda** nycklarna fungerar *innan* lösenordsinloggning stängs av: den första datorns nyckel och den andra datorns `dagag_dator2`. Från varje dator, i ett eget fönster:

```bash
ssh -o PreferredAuthentications=publickey -o PasswordAuthentication=no <användare>@dagag.local 'echo nyckel funkar'
# Hemifrån, med den specifika nyckeln:
ssh -i ~/.ssh/dagag_dator2 -o PreferredAuthentications=publickey -o PasswordAuthentication=no <användare>@dagag.local 'echo nyckel funkar'
```

Båda ska skriva `nyckel funkar` utan att fråga efter lösenord. **Fortsätt inte förrän båda gör det.** Saknas en nyckel: lägg in den med `ssh-copy-id -i <nyckel>.pub <användare>@dagag.local` medan lösenord fortfarande funkar.

**Pin:** skriv drop-in-filen (byt `<användare>` mot din inloggning), testa och ladda om.

```bash
sudo tee /etc/ssh/sshd_config.d/10-dagag.conf >/dev/null <<'CONF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
AllowUsers <användare>
MaxAuthTries 3
LoginGraceTime 20
CONF
sudo sshd -t && echo "SSHD OK"
```

Fortsätt bara vid `SSHD OK` (annars ta bort filen: `sudo rm /etc/ssh/sshd_config.d/10-dagag.conf`). Ladda om och kontrollera att inget annat drop-in skriver över (första träffen gäller i sshd):

```bash
sudo systemctl reload ssh
sudo sshd -T | grep -E "^(passwordauthentication|kbdinteractiveauthentication|permitrootlogin|allowusers|maxauthtries|logingracetime) "
```

**Verifiera i ett nytt fönster** (behåll det gamla öppet): nyckelinloggning funkar, och `ssh -o PubkeyAuthentication=no <användare>@dagag.local` ger `Permission denied (publickey)`.

CONTRACT.md 3.2 vill också att sudo kräver lösenord. Kontrollera att du har ett lösenord (`sudo -k; sudo -v` frågar efter det) och ta sedan bort undantaget om filen finns:

```bash
sudo ls /etc/sudoers.d/010_pi-nopasswd 2>/dev/null && sudo rm /etc/sudoers.d/010_pi-nopasswd
sudo -k; sudo -v        # ska fråga efter lösenord
```

**Ångra:** `sudo rm /etc/ssh/sshd_config.d/10-dagag.conf && sudo systemctl reload ssh`. Står du utelåst: SD-kortet i en dator, ta bort filen under `/etc/ssh/sshd_config.d/` på rotpartitionen.

### B1d. Härdad webbtjänst (systemd)

Enhetsfilen `deploy/dagag-web.service` har nu hela härdningen från CONTRACT.md 3.3 (`ProtectHome`, `PrivateDevices`, `ProtectKernel*`, `RestrictAddressFamilies=AF_INET AF_UNIX AF_NETLINK`, tom `CapabilityBoundingSet`, `SystemCallArchitectures=native`, `MemoryDenyWriteExecute`, `SystemCallFilter=@system-service`, `MemoryMax=128M` med flera).

**Pin:** installera och starta om. Spara den gamla filen för återgång.

```bash
sudo cp /etc/systemd/system/dagag-web.service /root/dagag-web.service.bak
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/dagag-web.service
sudo systemd-analyze verify /etc/systemd/system/dagag-web.service
sudo systemctl daemon-reload
sudo systemctl restart dagag-web
sudo systemctl status dagag-web --no-pager
```

**Pin:** kontrollera att den går och att sandlådan är på.

```bash
systemctl is-active dagag-web                      # active
sudo journalctl -u dagag-web -b --no-pager | tail -30
sudo journalctl -b --no-pager | grep -iE "dagag-web.*(SIGSYS|status=31|status=11|Failed|denied)" || echo "inga sandlådefel"
systemd-analyze security dagag-web --no-pager       # betyg, ska vara runt 1-3 (OK/MEDIUM), inte UNSAFE
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/pc    # 404 på ett uttag med DHCP
sudo -u dagag dagag status
```

`404` är rätt svar när lådan sitter i ett vanligt uttag (datorläget kräver bara 169.254-adress och klient från 169.254). `Connection refused` betyder att tjänsten inte startat.

**Om tjänsten kraschar** (`status=31/SYS` = syscallfiltret, `status=11/SEGV` eller `ImportError`/`PermissionError` = minnesskydd eller skrivskyddat `/sys`): ta bort **ett** direktiv i taget i `/etc/systemd/system/dagag-web.service` i den här ordningen, kör `sudo systemctl daemon-reload && sudo systemctl restart dagag-web` efter varje och testa igen:

1. `SystemCallFilter=@system-service`
2. `MemoryDenyWriteExecute=yes`
3. `ProtectKernelTunables=yes`

Skriv i `docs/PLATFORM.md` vilket direktiv som togs bort och varför, och säg till (CONTRACT.md 3.3).

**Direktkabel-checklista (datorläget ska fungera som förut):**

- [ ] Koppla Pin direkt till en dator, vänta 1-2 minuter. `ip -4 addr show eth0` på Pin visar bara en 169.254-adress.
- [ ] `sudo -u dagag dagag status` visar läge "dator" och lådans 169.254-adress (netlink/`ip` fungerar i sandlådan).
- [ ] På datorn: `http://dagag.local:8080/pc` öppnas (brandväggen släpper in 8080 från 169.254).
- [ ] GODKÄNN laddar ner `dagag-start.cmd` (eller visar raden för Mac/Linux). D.U.B.A.R. i `/opt/dagag/dubar` kan läsas.
- [ ] Rapporten visas, och `sudo -u dagag dagag runs list` visar körningen (typ `pc`). Data skrivs till `/var/lib/dagag`.
- [ ] `sudo journalctl -u dagag-web -e` visar inga `SIGSYS`/`denied`.
- [ ] Koppla tillbaka till routern: `/pc` svarar 404 igen och SSH fungerar.

**Ångra härdningen:**

```bash
sudo cp /root/dagag-web.service.bak /etc/systemd/system/dagag-web.service
sudo systemctl daemon-reload && sudo systemctl restart dagag-web
```

### B1e. Uppdateringar: inget automatiskt

`unattended-upgrades` aktiveras **inte**. CONTRACT.md 3.2 stänger av apt-timers och uppdateringar görs manuellt varje månad (steg 7), eftersom overlay gör att allt som installeras annars försvinner vid omstart.

**Pin:**

```bash
sudo systemctl disable --now apt-daily.timer apt-daily-upgrade.timer
sudo apt purge -y unattended-upgrades 2>/dev/null || true
systemctl list-timers --no-pager | grep -E "apt-daily" || echo "inga apt-timers"
```

**Ångra:** `sudo systemctl enable --now apt-daily.timer apt-daily-upgrade.timer`.

### Klart med B1 när

- [ ] `sudo nft list chain inet dagag input` visar `policy drop`, och regeln överlever omstart
- [ ] `dpkg -l | grep rpi-connect` ger ingenting
- [ ] Båda SSH-nycklarna fungerar, lösenordsinloggning avvisas
- [ ] `systemctl is-active dagag-web` är `active` och direktkabel-checklistan är avbockad
- [ ] Inga apt-timers
- [ ] Nästa: B2 (avahi, journald, udev/LED, fältläget, sedan overlay allra sist)

---

## Säkerhetskopia av SD-kortet

Allt som installerats på Pin (paket, inställningar, `/etc/dagag`, databasen) finns bara på SD-kortet. Gör en kopia när Pin fungerar som den ska, och efter större ändringar.

1. Stäng av Pin: `sudo poweroff`. Vänta tills den gröna lampan slutat blinka och dra ur strömmen.
2. Sätt SD-kortet i datorn (kortläsare).
3. **Windows:** öppna Win32 Disk Imager (gratis), välj kortets enhetsbokstav, skriv ett filnamn, t.ex. `dagag-2026-11-27.img`, och tryck **Read** (inte Write!). Windows kan fråga om kortet ska formateras: svara **Avbryt**.
4. Spara `.img`-filen på ett säkert ställe (den är lika stor som kortet; packa gärna med 7-Zip).
5. Återställning: samma program, välj filen och **Write** till ett kort av minst samma storlek, eller Raspberry Pi Imager → *Use custom*.

Kopian innehåller SSH-värdnycklar och körningar med datornamn och användarnamn: behandla den som känslig.
