# Dagag

**Diagnostic And General Administration Grid** – en bärbar diagnoslåda på en Raspberry Pi 2 för IT-tekniker. Den testar nätverksuttag och analyserar datorer som kopplas direkt till den (med DUBAR). Maskot: en pixel-kantarell som heter Dagag.

Dagag är byggt för att fungera på vilken arbetsplats som helst. Inget i koden är knutet till ett visst företag; det som skiljer mellan platser ställs in med `dagag settings set`.

- Kontraktet som styr bygget: [`CONTRACT.md`](CONTRACT.md)
- Installation på Pin: [`deploy/INSTALL.md`](deploy/INSTALL.md)

## Status

Steg 2 av 7 (första användbara versionen): `dagag diagnose network`, `dagag runs`, `dagag purge`, rapporter (TXT/CSV/JSON), gallring och maskoten, ovanpå grunden från steg 1 (kärnmoduler, parsers, `status`, `settings`, `help`).

## Utveckling

```bash
make init test lint        # DAGAG_DATA_DIR=./var som standard
python3 -m dagag.cli.main status
python3 -m dagag.cli.main settings get
python3 -m dagag.cli.main diagnose network
python3 -m dagag.cli.main runs list
```

Testerna kräver varken nätverk eller root.

## Integritet

Rapporter innehåller nätverksuppgifter från de nät lådan kopplas in i. Kör `dagag purge --all` efter varje uppdrag. Radering på SD-kort garanterar inte att data är borta: en förlorad låda betyder läckt historik sedan senaste purge.
