# Plattform – fylls i av människan under installationen

Agenten läser den här filen. Skriv svaren exakt som de kom.

| Fråga | Svar |
| --- | --- |
| Raspberry Pi OS-version (`/etc/os-release`) | Raspbian GNU/Linux 13 (trixie) |
| Kärna (`uname -r`) | 6.18.60+rpt-rpi-v7 (efter full-upgrade 2026-11-27; först 6.18.50) |
| Python (`python3 --version`) | 3.13.5 |
| NetworkManager (`nmcli --version`) | 1.52.1 |
| ACT-lampans namn (`ls /sys/class/leds`) | ACT (även PWR) |
| ACT-lampans standardtrigger | |
| eth0 speed/duplex med kabel i router | 100 / full |
| Tid ström → SSH | |
| Partitioner efter A2 (`lsblk`) | A2 ej gjord: p1 bootfs 512M vfat, p2 rootfs 29.2G ext4. Swap: zram0 920M + swapfil loop0 920M (rpi-swap) |
| Roten växte igen efter omstart? | |
| Link-local-mekanism (NetworkManager fallback / avahi-autoipd) | NetworkManager fallback (verifierad 2026-11-27) |
| Direktkabel: Pin-adress / laptop-adress / `ping dagag.local` | 169.254.100.27 / 169.254.200.4 / `ping -4 dagag.local` svarar 1–2 ms |
| SSH-värdnyckelns fingeravtryck (ed25519) | (visas med `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`) |
| DUBAR-tagg i `/opt/dagag/dubar` | |

## Avvikelser från kontraktet

(Skriv här om något inte fungerade som `CONTRACT.md` antar, t.ex. ett systemd-direktiv som fick tas bort i steg 3.)

- 2026-11-23: Rotpartitionen växte till hela kortet vid första start; A2 uppskjuten (ingen Linux-dator).
- 2026-11-23: Utan DHCP får eth0 ingen IPv4 förrän A8 är gjord; SSH över direktkabel går då via IPv6 link-local (`dagag.local` → fe80::). Därför stängs IPv6 av först efter att 169.254-fallback är verifierad.
- 2026-11-23: Underspänning (`0x50000`) med första laddaren; annan laddare/kabel gav `0x0`.
- 2026-11-27: lldpcli levereras 4750 _lldpd:adm; ändrat med dpkg-statoverride till _lldpd:_lldpd så att dagag kan läsa grannar utan adm.
- 2026-11-27: A8 steg 1 klart (link-local fallback, dhcp-timeout infinity). IPv6 kvar på tills direktkabeltest gjorts. Underspänning 0x50000 under uppstart med NFC-kortets laddare.
- 2026-11-27: Steg 2 verifierat på Pin i tre scenarier: uttag OK (#1–2), kabel ur → FAILED länk (#3), direktkabel utan DHCP → FAILED dhcp/apipa (#4). På direktkabel syntes en LLDP-granne (troligen datorns USB-C-docka), inte en switch.
