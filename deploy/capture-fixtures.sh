#!/bin/bash
# Samlar riktig output från Pin till testerna (CONTRACT §21 steg 2a).
# Kör på Pin:  bash capture-fixtures.sh <läge>
#   läge = lease     (Pin i router/uttag med DHCP)
#          apipa     (Pin direkt i en dator, ingen DHCP)
#          nocarrier (kabeln ur – starta med systemd-run, se nedan)
# Filerna hamnar i ~/fixtures-real/<läge>/.
# Kör som den användare Dagag kör som (dagag), så rättigheter blir som i verkligheten.
set -u
MODE="${1:-lease}"
OUT="$HOME/fixtures-real/$MODE"
[ "$(id -un)" = "dagag" ] && OUT="/tmp/fixtures-real/$MODE"
mkdir -p "$OUT"
IF=eth0
run() {  # run <fil> <kommando...>   sparar stdout, stderr och exitkod
  local f="$1"; shift
  "$@" >"$OUT/$f.out" 2>"$OUT/$f.err"
  echo $? >"$OUT/$f.rc"
}
GW="$(ip -4 route show default 2>/dev/null | awk '{print $3; exit}')"
DNS="$(awk '/^nameserver/ && $2 ~ /^[0-9.]+$/ {print $2; exit}' /etc/resolv.conf 2>/dev/null)"

run ip_addr      ip -j addr show dev "$IF"
run ip_route     ip -j route show
run nmcli_dhcp4  nmcli -t -f DHCP4 device show "$IF"
cp /etc/resolv.conf "$OUT/resolv.conf" 2>/dev/null
cat /sys/class/net/$IF/carrier >"$OUT/sys_carrier" 2>&1
cat /sys/class/net/$IF/speed   >"$OUT/sys_speed"   2>&1
cat /sys/class/net/$IF/duplex  >"$OUT/sys_duplex"  2>&1
run lldp         lldpcli -f json0 show neighbors ports "$IF" details
run ping_ext     ping -n -c 4 -i 0.2 -W 2 1.1.1.1
[ -n "$GW" ]  && run ping_gw   ping -n -c 4 -i 0.2 -W 2 "$GW"
run ping_noreply ping -n -c 4 -i 0.2 -W 1 192.0.2.1
run dig_ok       dig -r +time=3 +tries=1 example.com A
[ -n "$DNS" ] && run dig_server dig -r +time=3 +tries=1 "@$DNS" example.com A
run dig_nxdomain dig -r +time=3 +tries=1 finns-inte.dagag-test.invalid A
run dig_timeout  dig -r +time=2 +tries=1 @192.0.2.1 example.com A

echo "Klart: $OUT"
ls -l "$OUT"
