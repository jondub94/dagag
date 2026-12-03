# Dagag – Makefile (CONTRACT.md sektion 4)
# I utveckling: DAGAG_DATA_DIR=./var make init test lint
PY ?= python3
export DAGAG_DATA_DIR ?= ./var
export DAGAG_RUN_DIR ?= ./var/run

.PHONY: init test lint measure fixtures

init:
	$(PY) -m dagag.core.db

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m compileall -q dagag
	$(PY) -m pytest -q tests/test_ast_rules.py

measure:
	@mkdir -p "$(DAGAG_DATA_DIR)/reports"
	@out="$(DAGAG_DATA_DIR)/reports/perf-$$(date +%F).txt"; \
	{ echo "# Dagag mätning $$(date -Is)"; \
	  echo "## dagag status (3 körningar)"; \
	  for i in 1 2 3; do /usr/bin/time -f "%e s, %M KB maxRSS" $(PY) -m dagag.cli.main status >/dev/null; done 2>&1; \
	  echo "## importtid"; \
	  $(PY) -X importtime -m dagag.cli.main status 2>&1 >/dev/null | sort -t'|' -k2 -n | tail -5; \
	  echo "## minne"; free -m 2>/dev/null || true; \
	} | tee "$$out"; echo "Sparat: $$out"

fixtures:
	@echo "Kör de här på Pin (som din vanliga användare) och spara utdata i tests/fixtures/ med samma namn utan 'synthetic_':"
	@echo ""
	@echo "  ip -j addr show dev eth0 > ip_addr_lease.json          # kabel i router"
	@echo "  ip -j addr show dev eth0 > ip_addr_none.json           # kabel urdragen"
	@echo "  ip -j addr show dev eth0 > ip_addr_apipa.json          # direktkabel till laptop, vänta 2 min"
	@echo "  ip -j route show > ip_route_one.json                   # kabel i router"
	@echo "  ip -j route show > ip_route_two.json                   # om du kan: två default routes (annars hoppa över)"
	@echo "  ping -n -c 4 -i 0.2 -W 2 <gateway> > ping_ok.txt"
	@echo "  ping -n -c 4 -i 0.2 -W 2 192.0.2.1 > ping_loss100.txt  # adress som inte svarar"
	@echo "  dig -r +time=3 +tries=1 example.com A > dig_ok.txt"
	@echo "  dig -r +time=3 +tries=1 @192.0.2.53 example.com A > dig_timeout.txt"
	@echo "  dig -r +time=3 +tries=1 finns-inte.example A > dig_nxdomain.txt"
	@echo "  lldpcli -f json0 show neighbors ports eth0 details > lldp_0.json   # vanlig router utan LLDP"
	@echo "  lldpcli -f json0 show neighbors ports eth0 details > lldp_1.json   # styrd switch med LLDP/CDP"
	@echo "  nmcli -t -f DHCP4 device show eth0 > nmcli_dhcp4.txt"
	@echo "  cat /etc/resolv.conf > resolv.conf"
	@echo ""
	@echo "Fientliga fixtures (synthetic_hostile_*) behålls alltid."
