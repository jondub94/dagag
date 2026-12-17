"""Startsidan (`/`) och hemlänken som läggs in i Pins andra sidor.

Startsidan listar allt som finns på Pin. Vad som går att öppna beror på hur man kommer:
direktkabel = allt, nätverket = allt öppet utom datorläget och poseditorn (de kräver inloggning),
SSH-tunneln = allt utom datorläget.
"""

from __future__ import annotations

import html

# (sökväg, namn, förklaring, vad den gör, skydd) — skydd: "" öppen, "login" inloggning i nätverket,
# "cable" bara direktkabel eller inloggning (aldrig via tunneln)
PAGES = (
    ("/pc", "Datorläget", "", "Undersök en dator med D.U.B.A.R. och få en rapport. F.I.X.A.R. kan erbjuda fixar.", "cable"),
    ("/poser", "Poseditorn", "", "Rita om maskotens 48 poser. Pin använder ändringarna direkt.", "login"),
    ("/manual", "Manualen", "", "Allt om Pin: koppla in, kommandon, uppdatera, felsökning.", ""),
    ("/spelen", "Spel", "", "Mycel och U.P.L.I.N.K. Klicka här för att välja spel.", ""),
    ("/gym/", "G.Y.M.", "Grow Your Muscles", "Intervalltimer för träning. Micro:biten tränar med dig.", ""),
    ("/meep/", "M.E.E.P.", "micro:bit Emitting Electronic Piano", "Ett piano i webbläsaren, med eller utan micro:bit.", ""),
)

# Spelsidan (/spelen): alla spel på Pin. Nya spel läggs till här.
GAMES = (
    ("/spel", "Mycel", "", "Du är svampen Lumi och växer ditt mycel genom jorden. Rekordet sparas på Pin.", ""),
    ("/uplink/", "U.P.L.I.N.K.", "Urgent Provisions Line In Need of Kindness",
     "Skicka förnödenheter och håll D.A.G.A.G. vid liv. Rekordet sparas i webbläsaren.", ""),
)

_VIA_TEXT = {
    "cable": "Direktkabel: allt är öppet.",
    "lan": "Nätverket: inloggad.",
    "public": "Nätverket: datorläget och poseditorn kräver inloggning.",
    "tunnel": "SSH-tunnel: allt utom datorläget.",
}

_STYLE = """
@font-face{font-family:"VT323";src:url("/pc/static/vt323.woff2") format("woff2");font-display:swap;size-adjust:120%}
:root{--bg:#020c04;--panel:#071a0b;--line:#155e22;--dim:#2bd146;--ink:#41ff5a;--hi:#b8ffc0;--lock:#e0b040;
  --font:"VT323","Courier New",Consolas,monospace;color-scheme:dark}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%}
body{background:var(--bg);color:var(--dim);font:20px/1.3 var(--font);padding:24px 16px 40px}
main{max-width:980px;margin:0 auto}
header{display:flex;gap:18px;align-items:center;margin-bottom:6px}
header img{width:160px;height:120px;image-rendering:pixelated;flex:none}
h1{font:400 46px/1 var(--font);color:var(--ink);margin:0;letter-spacing:1px}
.full{margin:4px 0 0;color:var(--dim)}
.say{color:var(--hi);margin:8px 0 0}
.status{margin:18px 0 22px;padding:8px 12px;border:1px solid var(--line);background:var(--panel);display:flex;
  flex-wrap:wrap;gap:6px 18px;align-items:center}
.status b{color:var(--ink);font-weight:400}
.status a{color:var(--ink)}
ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:14px}
li a,li .off{display:block;height:100%;padding:14px 16px;border:1px solid var(--line);background:var(--panel);
  color:var(--dim);text-decoration:none;border-radius:2px}
li a:hover{border-color:var(--ink);background:#0b2611}
li a:focus-visible{outline:2px solid var(--hi);outline-offset:2px}
li .off{opacity:.55}
.name{display:block;font-size:30px;line-height:1;color:var(--ink)}
.exp{display:block;font-size:16px;margin-top:2px}
.what{display:block;margin-top:8px}
.path{display:block;margin-top:8px;font-size:16px;opacity:.75}
.lock{color:var(--lock)}
footer{margin-top:26px;font-size:16px;opacity:.8}
.back{display:inline-block;margin:0 0 14px;color:var(--ink);text-decoration:none;border:1px solid var(--line);padding:4px 10px}
.back:hover{border-color:var(--ink)}
@media (max-width:560px){header img{width:96px;height:72px}h1{font-size:34px}}
"""


def _e(text: str) -> str:
    return html.escape(text, quote=True)


def _tiles(items, via: str, login_configured: bool) -> str:
    tiles = []
    for path, name, exp, what, guard in items:
        exp_html = f'<span class="exp">{_e(exp)}</span>' if exp else ""
        shown = path.rstrip("/") or "/"
        blocked = (guard == "cable" and via == "tunnel")
        needs_login = guard in ("login", "cable") and via == "public"
        if blocked:
            body = (f'<span class="name">{_e(name)}</span>{exp_html}<span class="what">{_e(what)}</span>'
                    f'<span class="path lock">Bara med direktkabel eller inloggning i nätverket.</span>')
            tiles.append(f'<li><span class="off" aria-disabled="true">{body}</span></li>')
            continue
        note = ""
        if needs_login:
            note = (' <span class="lock">· kräver inloggning</span>' if login_configured
                    else ' <span class="lock">· inget lösenord satt på Pin</span>')
        href = f"/login?next={shown}" if needs_login and login_configured else path
        body = (f'<span class="name">{_e(name)}</span>{exp_html}<span class="what">{_e(what)}</span>'
                f'<span class="path">{_e(shown)}{note}</span>')
        if needs_login and not login_configured:
            tiles.append(f'<li><span class="off" aria-disabled="true">{body}</span></li>')
        else:
            tiles.append(f'<li><a href="{_e(href)}">{body}</a></li>')
    return "".join(tiles)


def _status(via: str, box_ip: str | None, login_configured: bool) -> str:
    status = [f"<span>{_e(_VIA_TEXT.get(via, ''))}</span>"]
    if box_ip:
        status.append(f"<span>Pin: <b>{_e(box_ip)}</b></span>")
    if via == "lan":
        status.append('<span><a href="/logout">Logga ut</a></span>')
    elif via == "public" and login_configured:
        status.append('<span><a href="/login">Logga in</a></span>')
    return "".join(status)


def _shell(title: str, mascot: str, heading: str, sub: str, say: str, top: str, status: str, tiles: str,
           footer: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="sv">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(title)}</title>
<style>{_STYLE}</style>
</head>
<body>
<main>
  {top}
  <header>
    <img src="/pc/static/img/dagag-{_e(mascot)}.gif" alt="">
    <div>
      <h1>{_e(heading)}</h1>
      <p class="full">{_e(sub)}</p>
      <p class="say">{_e(say)}</p>
    </div>
  </header>
  <div class="status">{status}</div>
  <ul>
    {tiles}
  </ul>
  <footer>{_e(footer)}</footer>
</main>
</body>
</html>
"""


def render(via: str, *, box_ip: str | None = None, login_configured: bool = False) -> str:
    """HTML för startsidan. via: cable, lan (inloggad), public (nätverket, inte inloggad) eller tunnel."""
    return _shell("D.A.G.A.G.", "waving", "D.A.G.A.G.", "Diagnostic And General Administration Grid",
                  "Hej! Välj vart du vill gå.", "", _status(via, box_ip, login_configured),
                  _tiles(PAGES, via, login_configured),
                  "Hemlänken ⌂ D.A.G.A.G. i hörnet på varje sida tar dig tillbaka hit.")


def render_games(via: str, *, box_ip: str | None = None, login_configured: bool = False) -> str:
    """HTML för spelsidan (/spelen)."""
    return _shell("D.A.G.A.G. – spel", "thumbsup", "Spel", "Spelen på D.A.G.A.G.", "Välj ett spel!",
                  '<a class="back" href="/">‹ Startsidan</a>', _status(via, box_ip, login_configured),
                  _tiles(GAMES, via, login_configured),
                  "Hemlänken ⌂ D.A.G.A.G. i hörnet i spelen tar dig tillbaka till startsidan.")


# Hemlänken: läggs in före </body> när Pin skickar en sida. Liten och halvgenomskinlig, i ett hörn där sidan
# inte har något: nere till vänster som standard, men datorläget har en statusrad där (uppe till vänster i
# stället, ovanför ramen) och poseditorn har sin verktygsrad nere (uppe till höger, efter knapparna).
CORNERS = {"bl": "left:8px;bottom:8px", "tl": "left:8px;top:8px", "tr": "right:8px;top:8px"}


def home_link(corner: str = "bl") -> str:
    where = CORNERS.get(corner, CORNERS["bl"])
    return (
        f'<a href="/" id="dagag-home" title="Till startsidan" style="position:fixed;{where};z-index:2147483000;'
        'font:16px/1 \'VT323\',\'Courier New\',Consolas,monospace;color:#41ff5a;background:rgba(2,12,4,.85);'
        'border:1px solid #155e22;border-radius:2px;padding:4px 8px;text-decoration:none;opacity:.7" '
        'onmouseover="this.style.opacity=1" onmouseout="this.style.opacity=.7" '
        'onfocus="this.style.opacity=1" onblur="this.style.opacity=.7">&#8962; D.A.G.A.G.</a>'
    )


HOME_LINK = home_link()


def with_home_link(page: bytes, corner: str = "bl") -> bytes:
    """Lägger hemlänken före sista </body>. Sidor utan </body>, eller som redan har länken, lämnas som de är."""
    marker = b"</body>"
    i = page.lower().rfind(marker)
    if i < 0 or b'id="dagag-home"' in page:
        return page
    return page[:i] + home_link(corner).encode("utf-8") + b"\n" + page[i:]


__all__ = ["CORNERS", "GAMES", "HOME_LINK", "PAGES", "home_link", "render", "render_games", "with_home_link"]
