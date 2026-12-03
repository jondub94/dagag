#!/usr/bin/env python3
"""Bygger den fristående poseditorn (en enda HTML-fil, fungerar utan server).

Läser dagag/mascot/pose_pixels.json och dagag/web/static/poser/index.html och
skriver dagag-poseditor.html med `const POSEDATA = {...}` inbäddad.

Användning:  python3 tools/build_offline_editor.py [utfil]   (standard: ./dagag-poseditor.html)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIXELS = ROOT / "dagag" / "mascot" / "pose_pixels.json"
TEMPLATE = ROOT / "dagag" / "web" / "static" / "poser" / "index.html"


def main(argv):
    out = Path(argv[1] if len(argv) > 1 else "dagag-poseditor.html")
    data = json.loads(PIXELS.read_text(encoding="utf-8"))
    posedata = {
        "palette": data["palette"],
        "w": data["w"],
        "h": data["h"],
        "poses": [
            {"name": p["name"], "rle": p["rle"], "original": list(p["rle"]), "edited": False}
            for p in data["poses"]
        ],
    }
    # "</" får inte stå i en <script>, även om datan bara innehåller siffror och namn
    js = json.dumps(posedata, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8")
    # Typsnittsfilen finns bara på Pin (/pc/static/); utan den ger file:// ett onödigt konsolfel
    html = "".join(l for l in html.splitlines(keepends=True) if "/pc/static/vt323.woff2" not in l)
    marker = "<script>\n\"use strict\";"
    if html.count(marker) != 1:
        sys.exit("Hittar inte huvudskriptet i " + str(TEMPLATE))
    html = html.replace(marker, "<script>\nconst POSEDATA = " + js + ";\n</script>\n" + marker)
    out.write_text(html, encoding="utf-8")
    print(f"Skrev {out} ({out.stat().st_size // 1024} KB, {len(posedata['poses'])} poser)")


if __name__ == "__main__":
    main(sys.argv)
