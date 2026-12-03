# Fixtures

## real/lease/
Riktig output från Pin (Raspbian trixie) på ett fungerande uttag med DHCP, tagen med `deploy/capture-fixtures.sh lease`.
Anonymiserad: värdnamnet är `TEST-PC` och MAC-adresser ligger i dokumentationsintervallet `00:00:5e:00:53:xx`.
IP-adresser (172.29.41.x, publika resolvers) är oförändrade.

## synthetic_* (har ingen riktig motsvarighet än)
Alla nedan: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier).

- `synthetic_ip_addr_apipa.json`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_ip_addr_none.json`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_ip_route_none.json`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_ip_route_two.json`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_ping_partial_loss.txt`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_ping_slow.txt`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_ping_eperm.stderr`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_ping_unreachable.stderr`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_dig_servfail.txt`, `synthetic_dig_refused.txt`, `synthetic_dig_noanswer.txt`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)
- `synthetic_lldp_0.json`, `synthetic_lldp_1.json`, `synthetic_lldp_2.json`, `synthetic_lldp_cdp_novlan.json`: ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier). Den riktiga lldp.out är en PC, inte en switch.
- `synthetic_resolv.conf`: ogiltiga nameserver-rader, ersätts med riktig output när scenariot fångats (deploy/capture-fixtures.sh apipa|nocarrier)

## synthetic_hostile_*
Fientliga fixtures (ESC-sekvenser, långa strängar, injektionsförsök). Behålls alltid, ersätts aldrig.

## dubar/
Minimal låtsas-DUBAR för datorlägets tester (`DAGAG_DUBAR_DIR` pekar hit). `Dubar.ps1` och `dubar.sh` är påhittade
och gör ingenting. `LICENSE` och `docs/results.schema.json` är kopior från DUBAR. `results_windows_demo.json` är
`const DATA` ur `docs/design/dubar-demo-template.html` (en riktig DUBAR 1.4-rapport från demodatorn).
Två fynd i demon (nr 17 och 30) saknade `details`, som schemat kräver; där är `"details": null` tillagt.
