# Bygger D.U.B.A.R.:s manual (MANUAL.html) i samma CRT-stil som D.A.G.A.G.-manualen. Använder template.html och maskoterna härifrån.
import html, json, pathlib, base64, os, sys
H = pathlib.Path(__file__).parent
_cands = [os.environ.get("DAGAG_IMG"), H.parent.parent / "dagag" / "web" / "static" / "pc" / "img", H / "img"]
IMGDIR = next(pathlib.Path(c) for c in _cands if c and (pathlib.Path(c) / "dagag-waving.gif").is_file())
b64 = lambda f: base64.b64encode((IMGDIR / f).read_bytes()).decode()
SQ = {"reading", "laptop", "phone"}
FONT = (H / "font.b64").read_text()
e = html.escape
# Blocktyper: ("p", text) ("h", rubrik) ("code", kommando, etikett) ("list", [..]) ("steps", [..])
# ("table", [rubriker], [[celler]]) ("note", text) ("warn", text) ("sec", stor avsnittsrubrik) ("mb", [LED-kort])
# I text: `kod` blir <code>, **fet** blir <b>.
import re
def inline(t):
    t = e(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    return t


def block(b):
    k = b[0]
    if k == "p": return f"<p>{inline(b[1])}</p>"
    if k == "h": return f"<h3>{inline(b[1])}</h3>"
    if k == "sec": return f'<h3 class="sec">{inline(b[1])}</h3>'
    if k == "note": return f'<p class="note">› {inline(b[1])}</p>'
    if k == "warn": return f'<p class="warn">▲ {inline(b[1])}</p>'
    if k == "list": return "<ul>" + "".join(f"<li>{inline(x)}</li>" for x in b[1]) + "</ul>"
    if k == "steps": return "<ol>" + "".join(f"<li>{inline(x)}</li>" for x in b[1]) + "</ol>"
    if k == "code":
        return (f'<div class="code"><div class="cl"><span>{e(b[2])}</span><button type="button" class="cp">KOPIERA</button></div>'
                f"<pre><code>{e(b[1])}</code></pre></div>")
    if k == "mb":
        cards = "".join(
            f'<div class="mbc"><div class="mb" data-mb="{e(m)}" role="img" aria-label="{e(n)}">' + "<i></i>" * 25 + "</div>"
            f'<div><h4>{e(n)} <code>{e(m)}</code></h4><p>{inline(look)}</p><p class="mbs">♪ {inline(snd)}</p><p class="mbm">› {inline(mean)}</p></div></div>'
            for m, n, look, snd, mean in b[1])
        return f'<div class="mbgrid">{cards}</div>'
    if k == "table":
        head = "".join(f"<th>{inline(x)}</th>" for x in b[1])
        rows = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in b[2])
        return f'<div class="scroll"><table class="stack"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
    raise ValueError(k)

TABS = []
def tab(key, title, pose, say, blocks):
    TABS.append((key, title, pose, say, blocks))

tab("start", "START", "waving", "Hej! Kör mig innan du hör av dig till IT.", [
 ("p", "**Det här är** D.U.B.A.R. (Diagnostic Utility Before Admin Resolution): ett felsökningsverktyg som du kör från ett USB-minne på Windows, Mac eller Linux."),
 ("p", "**Använd det när** något strular, till exempel ljud, nätverk eller kamera. Du säger vad som strular. Verktyget letar efter orsaker och skriver en rapport på vanlig svenska: **vad som troligast är fel** och **vad du kan göra själv**."),
 ("h", "Lägg den på ett USB-minne"),
 ("steps", ["Gå till **https://github.com/jondub94/dubar**, klicka på den gröna knappen **Code** och välj **Download ZIP**.",
            "Packa upp ZIP-filen (högerklicka > Extrahera alla på Windows, dubbelklicka på Mac).",
            "Kopiera hela mappen till USB-minnet. Rapporterna sparas sedan i mappen `reports` på minnet."]),
 ("warn", "**Windows:** högerklicka på ZIP-filen > Egenskaper > bocka i **Avblockera** > OK innan du packar upp. Annars kan Windows stoppa skripten."),
 ("h", "Var hittar jag vad?"),
 ("table", ["Flik", "Innehåll"], [
   ["**KÖR**", "Starta på Windows, Mac eller Linux och välj vad som strular"],
   ["**RAPPORTEN**", "Läs rapporten och skicka den till IT"],
   ["**F.I.X.A.R.**", "Fixa det som går (bara Windows)"],
   ["**TELEFON**", "Läs av en Android-telefon eller iPhone"],
   ["**FELSÖKNING**", "När något strular med själva verktyget"]]),
 ("h", "Det här gör den inte"),
 ("list", ["Den **ändrar ingenting** på datorn. D.U.B.A.R. har inget fixa-läge. Fixar görs av F.I.X.A.R., och bara efter ett ja.",
           "Den **installerar ingenting**.",
           "Den **skickar ingenting** till någon. Rapporterna stannar på USB-minnet (om det är skrivskyddat: i mappen `Dubar-rapporter` på skrivbordet).",
           "Den samlar inga lösenord, personliga filer eller webbhistorik. Nätverkskontrollen kontaktar bara de adresser Windows, macOS och Android själva använder för att testa internet."]),
 ("note", "Tryck 1–6 på tangentbordet för att byta flik. Alla grå kodrutor har en KOPIERA-knapp."),
])

tab("kor", "KÖR", "laptop", "Sätt i minnet och dubbelklicka. Det tar ungefär en minut.", [
 ("h", "Windows"),
 ("steps", ["Sätt i USB-minnet och öppna mappen.",
            "Dubbelklicka på **`Starta-Windows.bat`**. Vill du ha fler kontroller: dubbelklicka på **`Starta-Windows-som-admin.bat`** och svara Ja när Windows frågar om administratörsrättigheter.",
            "Följ frågorna i det svarta fönstret (se Välj vad som strular nedan). Rapporten öppnas i webbläsaren när den är klar."]),
 ("warn", "**Windows skyddade datorn (SmartScreen)** betyder att Windows inte känner igen filen och vill att du ska vara försiktig. På en jobbdator: fråga IT först och kör inte om du inte fått OK. På din egen dator: klicka **Mer information** och sedan **Kör ändå**."),
 ("note", "Kör som den användare som har problemet. Om en admin loggar in med ett annat konto läser verktyget admin-kontots inställningar i stället, och rapporten varnar för det."),
 ("h", "Mac"),
 ("steps", ["Dubbelklicka på **`Starta-Mac.command`**.",
            "**Första gången:** högerklicka på filen > **Öppna** > **Öppna** igen i rutan. Då slutar macOS varna om okänd utvecklare.",
            "Ett Terminal-fönster öppnas. Om macOS frågar om Terminal får komma åt en mapp eller ett USB-minne: svara **OK**, annars kan rapporten inte sparas på minnet.",
            "Fler kontroller: öppna Terminal i verktygsmappen och kör kommandot nedan."]),
 ("code", "sudo bash mac-linux/dubar.sh --lang sv", "Mac"),
 ("h", "Linux"),
 ("p", "Öppna en terminal i verktygsmappen och kör:"),
 ("code", "bash starta-linux.sh", "Linux"),
 ("p", "Fler kontroller:"),
 ("code", "sudo bash starta-linux.sh", "Linux"),
 ("h", "Välj vad som strular"),
 ("p", "Verktyget visar en meny. Skriv siffran för det som inte fungerar och tryck Enter:"),
 ("table", ["Siffra", "Problem"], [
   ["1", "Ljud"], ["2", "Ljusstyrka/skärm"], ["3", "Fn-tangenter"], ["4", "Nätverk/Wi-Fi/internet"], ["5", "Skrivare"],
   ["6", "Teams/Outlook/OneDrive"], ["7", "Långsam dator"], ["8", "Inloggning/MFA"], ["9", "Bluetooth/headset"],
   ["10", "Kamera"], ["11", "Full kontroll (allt)"]]),
 ("list", ["Flera problem: skriv siffrorna med mellanslag eller komma, till exempel `1 4`. Bara Enter ger full kontroll.",
           "**När började problemet?** Skriv ett datum (ÅÅÅÅ-MM-DD), `idag` eller `igår`. Enter betyder vet inte. Händelser runt det datumet markeras i rapporten.",
           "**Anonymisera rapporten?** Skriv `j` för att kryssa i rutan om du ska dela rapporten utanför IT. Enter betyder nej."]),
])

tab("rapport", "RAPPORTEN", "reading", "Här står vad som troligast är fel, och vad du kan göra.", [
 ("p", "**Det här är** rapporten **`rapport.html`**. Den ligger i `reports/` på minnet, i en mapp med datorns namn och tid. Dubbelklicka på den om den inte öppnades själv."),
 ("h", "Läs rapporten"),
 ("table", ["Del", "Vad den visar"], [
   ["**Mest trolig orsak**", "Högst upp: det som bäst förklarar problemet"],
   ["**Gör så här**", "Under varje fynd: nästa steg i klartext"],
   ["**Felsökningsstegar**", "För nätverk och inloggning: visar steg för steg var det tar stopp"],
   ["**Alla kontroller**", "Allt som kollades, grönt (OK) till rött (Fel). Tekniska detaljer är ihopfällda."],
   ["**Vad har hänt senaste 30 dagarna**", "Uppdateringar, drivrutiner, installationer, krascher och omstarter"],
   ["**Inte kontrollerat**", "Sådant verktyget inte kunde se, med skäl (till exempel Kräver admin)"]]),
 ("note", "En tom problemlista betyder inte att allt är bra om något står under Inte kontrollerat."),
 ("h", "Skicka till IT"),
 ("p", "I rapportmappen finns tre saker att skicka:"),
 ("table", ["Fil", "Använd till"], [
   ["**`sammanfattning.txt`**", "Kort text att klistra in i ett ärende eller ett chattmeddelande"],
   ["**ZIP-filen** med samma namn som mappen", "Allt i ett. Ligger bredvid mappen, bifoga den i ärendet."],
   ["**`results.json`**", "Samma resultat för skript och ärendesystem (för IT)"]]),
 ("warn", "Rapporten innehåller datornamn, användarnamn och IP-adresser. Ska den delas utanför IT: kryssa i **Anonymisera** (skriv `j`) innan körning och läs igenom rapporten innan du skickar den."),
])

tab("fixar", "F.I.X.A.R.", "pointing", "Jag föreslår, du bestämmer. Nej är alltid okej.", [
 ("p", "**Det här är** F.I.X.A.R. (Fix Issues X-plained After Review), följeslagaren till D.U.B.A.R. Den läser den senaste rapporten, letar efter fynd den kan fixa och föreslår fixarna en i taget. Bara Windows."),
 ("p", "**Använd det när** rapporten visar något som går att fixa och du vill slippa göra det för hand."),
 ("h", "Så startar du"),
 ("steps", ["Kör först D.U.B.A.R. så det finns en rapport.",
            "Dubbelklicka på **`Starta-FIXAR-som-admin.bat`** och svara Ja när Windows frågar om administratörsrättigheter. De flesta fixar kräver admin.",
            "F.I.X.A.R. visar varje förslag med det exakta kommandot och frågar om du vill köra det. Svara `j` för ja."]),
 ("h", "Tre regler"),
 ("list", ["**Inget körs utan ett ja.** Standardsvaret är nej, så Enter betyder nej.",
           "**Bara riskfria fixar kan köras.** Allt riskigare är bara ett råd, till exempel kontakta IT. Det gäller bland annat avstängda tjänster och en WMI som har stannat.",
           "**Pin kör aldrig något på distans.** Jaet ges alltid vid datorn."]),
 ("p", "**Efter varje fix** kör F.I.X.A.R. D.U.B.A.R. igen för det symptomet och kollar att fyndet är borta. Är det kvar erbjuds ångra om det finns, annars står det stoppa här och kontakta IT. Resten av fixarna hoppas då över."),
 ("h", "Fixar i version 1"),
 ("table", ["Fix", "Vad den gör", "Bra att veta"], [
   ["`FIX_FLUSH_DNS`", "Töm DNS-cachen", "Hjälper när en sida inte hittas men internet verkar fungera"],
   ["`FIX_RENEW_IP`", "Förnya IP-adressen", "Nätverket bryts en kort stund. Erbjuds inte via direktkabel till Pin."],
   ["`FIX_RESTART_SPOOLER`", "Starta om utskriftskön", "Hjälper när utskrifter hänger sig"],
   ["`FIX_START_DNSCACHE`", "Starta DNS-klienten", "Startar tjänsten om den har stannat"],
   ["`FIX_START_AUDIO`", "Starta ljudtjänsterna", "Startar Windows ljudtjänster om dom har stannat"],
   ["`FIX_SYNC_TIME`", "Synka klockan", "Rättar en klocka som går fel"],
   ["`FIX_GPUPDATE`", "Uppdatera grupprinciper", "Bara på domänanslutna datorer"],
   ["`FIX_CLEAR_TEAMS_CACHE_NEW / _CLASSIC`", "Rensa Teams-cachen", "Teams måste vara stängt. F.I.X.A.R. måste köras som den inloggade användaren."]]),
 ("p", "**Loggen** sparas i `reports\\_fixar\\fixar_<dator>_<tid>.json` och `.txt`. Var rapporten anonymiserad står en kod i stället för datornamnet."),
 ("warn", "**Jobbdator:** på en dator som någon annan ansvarar för ska du fråga IT innan du kör F.I.X.A.R. Den ändrar saker och behöver admin."),
])

tab("telefon", "TELEFON", "phone", "Koppla in telefonen i datorn, så läser jag av den.", [
 ("p", "**Det här är** telefonkollen: D.U.B.A.R. läser av en telefon som sitter i datorn med USB-kabel. Den läser bara: inget ändras på telefonen och inga fixar görs. Du får en rapport med råd, precis som för datorn."),
 ("p", "**Använd det när** en telefon strular och du vill veta varför."),
 ("h", "Vilken fil ska jag köra?"),
 ("table", ["Dator", "Android och GrapheneOS", "iPhone"], [
   ["Mac", "`Starta-Telefon-Mac.command` (kräver `adb`)", "Samma fil (kräver libimobiledevice)"],
   ["Linux", "`bash starta-telefon-linux.sh` (kräver paketet `adb`)", "Samma fil (kräver `libimobiledevice-utils` och `usbmuxd`)"],
   ["Windows", "`Starta-Telefon-Windows.bat` (kräver Googles `adb`, se nedan)", "Går inte. Koppla in den i en Mac, Linux eller D.A.G.A.G."]]),
 ("h", "Förbered telefonen"),
 ("list", ["**Android:** Inställningar > Om telefonen, tryck på Byggnummer 7 gånger. Gå sedan till Inställningar > System > Utvecklaralternativ och slå på USB-felsökning. Koppla in telefonen och tryck **Tillåt** på telefonen.",
           "**GrapheneOS:** samma som Android, men lås upp telefonen innan du kopplar in den. GrapheneOS stänger USB-data när telefonen är låst.",
           "**iPhone:** lås upp telefonen, koppla in den och tryck **Lita på**."]),
 ("h", "adb på Windows"),
 ("p", "Ladda ner Googles **SDK Platform-Tools** från developer.android.com/tools/releases/platform-tools och lägg `adb.exe`, `AdbWinApi.dll` och `AdbWinUsbApi.dll` i mappen `tools\\adb` på USB-minnet. D.U.B.A.R. skickar inte med adb."),
 ("h", "Vad den kollar"),
 ("p", "Version och säkerhetsuppdatering, batteriets hälsa och temperatur, lagring, flygläge, Wi-Fi, mobildata, automatisk tid, appar som kraschar och hur länge telefonen varit igång. Serienummer, IMEI, telefonnummer, nätverksnamn och telefonens namn sparas aldrig."),
 ("warn", "**Slå av USB-felsökning igen när du är klar**, särskilt på GrapheneOS. Jobbtelefoner kan ha utvecklaralternativen spärrade: fråga IT först."),
])

tab("fel", "FELSÖKNING", "worried", "Strular jag själv? Leta här först.", [
 ("table", ["Det här händer", "Gör så här"], [
   ["Windows stoppar filen eller skripten", "Avblockera ZIP-filen före uppackning (fliken **START**). Kräver företaget signerade skript kan bara IT lösa det."],
   ["Mac säger okänd utvecklare", "Högerklicka på `Starta-Mac.command` > Öppna."],
   ["Rapporten öppnades inte", "Körs verktyget som admin eller root öppnas inte webbläsaren. Öppna `rapport.html` i mappen själv (på Mac och Linux skrivs sökvägen ut i fönstret)."],
   ["Rapporten hamnade på skrivbordet", "USB-minnet är skrivskyddat, så rapporten sparas i mappen `Dubar-rapporter` på skrivbordet (eller i hemmappen)."],
   ["Något står som Kräver admin", "Kör igen med `Starta-Windows-som-admin.bat` (Windows) eller `sudo` (Mac/Linux), eller lämna det till IT."],
   ["Okänt symptom", "Du skrev något utanför menyn. Starta om och välj en siffra, eller `all`."]]),
 ("h", "På engelska"),
 ("p", "Använd `Start-Windows.bat`, `Start-Windows-as-admin.bat`, `Start-Mac.command` eller `bash start-linux.sh`. Allt är då på engelska (`report.html`, `summary.txt`)."),
 ("h", "Namnen"),
 ("p", "**D.U.B.A.R.** = Diagnostic Utility Before Admin Resolution. **F.I.X.A.R.** = Fix Issues X-plained After Review. Samma innehåll finns som vanlig text i `MANUAL.md`."),
])

POSES = sorted({t[2] for t in TABS})
MASCOTS = {n: [b64(f"dagag-{n}.gif"), b64(f"dagag-{n}-still.png")] for n in POSES}
nav = "".join(f'<a href="#{t[0]}" data-t="{t[0]}">{e(t[1])}<span class="k">{(i+1)%10}</span></a>' for i, t in enumerate(TABS))
secs = "".join(
    f'<section id="{k}" class="pane"><div class="top"><div><h2>{e(title)}</h2>' +
    f'<div class="say">{e(say)}</div></div><img class="mascot{" sq" if pose in SQ else ""}" alt="" data-m="{pose}" width="{160 if pose in SQ else 200}" height="{160 if pose in SQ else 150}"></div>' +
    "".join(block(b) for b in blocks) + "</section>" for k, title, pose, say, blocks in TABS)
VERSION = os.environ.get("DUBAR_VERSION", "1.8.0")
tpl = (H / "template.html").read_text()
for a, b in [("<title>D.A.G.A.G. – manual</title>", "<title>D.U.B.A.R. – manual</title>"),
             ("<h1>D.A.G.A.G.</h1><p>Diagnostic And General Administration Grid · manual</p>", "<h1>D.U.B.A.R.</h1><p>Diagnostic Utility Before Admin Resolution · manual</p>"),
             ('<div class="ver">VERSION 0.1 · 2026-11-30</div>', f'<div class="ver">VERSION {VERSION}</div>'),
             ('<div class="bar"><span>D.A.G.A.G.</span>', '<div class="bar"><span>D.U.B.A.R.</span>')]:
    assert tpl.count(a) == 1, a
    tpl = tpl.replace(a, b)
page = tpl.replace("@@FONT@@", FONT).replace("@@KEYS@@", f"1–{len(TABS)}").replace("@@MASCOTS@@", json.dumps(MASCOTS)).replace("@@NAV@@", nav).replace("@@SECS@@", secs)
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H / "dubar-manual.html"
out.write_text(page)
print(out, len(page), POSES)
