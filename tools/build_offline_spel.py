"""Bygger en fristående Mycel (en enda HTML-fil, utan Pin) för att testa spelet.
Rekordet sparas i webbläsaren i stället för på Pin.  Kör: python3 tools/build_offline_spel.py <ut.html>"""
import base64, re, sys
from pathlib import Path

S = Path(__file__).resolve().parents[1] / "dagag" / "web" / "static"
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
js = (S / "spel" / "spel.js").read_text(encoding="utf-8")
store = '''function loadBest() { try { var v = localStorage.getItem("mycel-best"); S.best = v ? JSON.parse(v) : null; } catch (e) { S.best = S.best || null; } }
function postBest(b) { if (!S.best || b.score > S.best.score || (b.score === S.best.score && b.levels > S.best.levels)) {
  S.best = { levels: b.levels, score: b.score, seed: b.seed, at: new Date().toISOString() };
  try { localStorage.setItem("mycel-best", JSON.stringify(S.best)); } catch (e) {} } }'''
js = re.sub(r"  function loadBest\(\) \{.*?\n  \}\n  function postBest\(body\) \{.*?\n  \}\n", "", js, flags=re.S)
assert "fetch(" not in js, "fetch kvar"
js = js.replace("// ---------- rekord ----------", "// ---------- rekord (fristående: i webbläsaren) ----------\n" + store, 1)
js = js.replace("/spel/static/lumi-walk.png", "data:image/png;base64," + b64(S / "spel" / "lumi-walk.png"))
css = (S / "spel" / "spel.css").read_text(encoding="utf-8").replace(
    "url(/pc/static/vt323.woff2)", "url(data:font/woff2;base64," + b64(S / "pc" / "vt323.woff2") + ")")
html = (S / "spel" / "index.html").read_text(encoding="utf-8")
html = html.replace('<link rel="stylesheet" href="/spel/static/spel.css">', "<style>" + css + "</style>")
html = html.replace('<script src="/spel/static/gen.js"></script>', "<script>" + (S / "spel" / "gen.js").read_text(encoding="utf-8") + "</script>")
html = html.replace('<script src="/spel/static/spel.js"></script>', "<script>" + js + "</script>")
assert "/spel/static" not in html and "/pc/static" not in html
Path(sys.argv[1]).write_text(html, encoding="utf-8")
