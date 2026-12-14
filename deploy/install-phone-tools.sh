#!/bin/bash
# D.A.G.A.G.: installerar telefonverktygen (adb, libimobiledevice, usbmuxd) från .deb-filer i samma mapp, utan internet.
# Varje fil kontrolleras först mot Pins egen signerade paketlista (apt-cache SHA256). Stämmer en enda fil inte: inget installeras.
# Sedan läggs filerna i apt:s cache och apt installerar med --no-download (apt kontrollerar då hashen en gång till).
set -euo pipefail
cd "$(dirname "$0")"

fail=0
count=0
for f in *.deb; do
  p=$(dpkg-deb -f "$f" Package)
  v=$(dpkg-deb -f "$f" Version)
  want=$(apt-cache show "$p=$v" 2>/dev/null | awk '/^SHA256:/{print $2; exit}')
  got=$(sha256sum "$f" | cut -d' ' -f1)
  if [ -n "$want" ] && [ "$want" = "$got" ]; then
    echo "OK   $p $v"
  else
    echo "FEL  $p $v  (väntat: ${want:-finns inte i paketlistan}, fick: $got)"
    fail=1
  fi
  count=$((count + 1))
done
echo "Kontrollerade $count filer."
if [ "$fail" != 0 ] || [ "$count" -ne 15 ]; then
  echo "STOPP: någon fil stämmer inte eller saknas. Inget har installerats."
  exit 1
fi

# apt:s cache-namn: paket_version_arkitektur.deb, där ':' i versionen skrivs %3a
for f in *.deb; do
  p=$(dpkg-deb -f "$f" Package)
  v=$(dpkg-deb -f "$f" Version)
  a=$(dpkg-deb -f "$f" Architecture)
  sudo install -o root -g root -m 0644 "$f" "/var/cache/apt/archives/${p}_${v//:/%3a}_${a}.deb"
done

sudo apt-get install -y --no-download adb libimobiledevice-utils usbmuxd
sudo install -d -o dagag -g dagag -m 0700 /var/lib/dagag/adb
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/51-dagag-android.rules /etc/udev/rules.d/51-dagag-android.rules
sudo udevadm control --reload
sudo udevadm trigger --subsystem-match=usb
sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/dagag-web.service
sudo systemctl daemon-reload
sudo systemctl restart dagag-web
echo "dagag-web: $(systemctl is-active dagag-web)"
echo "adb: $(command -v adb || echo saknas)"
echo "idevice_id: $(command -v idevice_id || echo saknas)"
echo "KLART"
