# Bygger D.A.G.A.G.-manualen (en fil, inget externt). Innehållet ligger i CONTENT nedan.
import html, json, pathlib

H = pathlib.Path(__file__).parent
# Maskoterna är animerade GIF (med första rutan som PNG för "minska rörelser"). De ligger i webbens bildmapp:
# docs/manual/ i repot -> ../../dagag/web/static/pc/img, annars $DAGAG_IMG eller ./img.
import base64, os
_cands = [os.environ.get("DAGAG_IMG"), H.parent.parent / "dagag" / "web" / "static" / "pc" / "img", H / "img"]
IMGDIR = next(pathlib.Path(c) for c in _cands if c and (pathlib.Path(c) / "dagag-waving.gif").is_file())
b64 = lambda f: base64.b64encode((IMGDIR / f).read_bytes()).decode()
SQ = {"reading", "laptop", "phone"}
MASCOTS = {n: [b64(f"dagag-{n}.gif"), b64(f"dagag-{n}-still.png")]
           for n in ["pointing", "reading", "thinking", "thumbsup", "waving", "worried", "laptop", "phone", "evil-om"]}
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

TABS = []
def tab(key, title, pose, say, blocks):
    TABS.append((key, title, pose, say, blocks))

tab("start", "START", "waving", "Hej! Jag är D.A.G.A.G. Börja här.", [
 ("p", "**Det här är** D.A.G.A.G. (Diagnostic And General Administration Grid): en liten låda, en Raspberry Pi 2, som felsöker nätverk och datorer på vilken arbetsplats som helst. Den läser bara och ändrar aldrig något. Lådan kallas **Pin** i den här manualen."),
 ("p", "**Använd det när** du undrar var du ska börja, eller vilken flik du ska öppna. På datorn som ska undersökas körs **D.U.B.A.R.** (Diagnostic Utility Before Admin Resolution), som Pin delar ut."),
 ("h", "Tre sätt att använda Pin"),
 ("table", ["Läge", "Så kopplar du", "Det får du", "Gå till"], [
   ["**Fältläget** (testa ett uttag)", "Pin i ett nätverksuttag i väggen", "Fungerar uttaget? Länk, DHCP (att nätverket delar ut en adress), gateway (vägen ut), DNS (adressboken), internet och vilken switchport (uttag på nätverkets växel) det är. Svaret syns på lampan och på micro:biten.", "fliken **KOPPLA IN**"],
   ["**Datorläget**", "Kabel direkt från Pin till datorn", "D.U.B.A.R. kollar datorn: ljud, bild, minne, Windows, säkerhet med mera. Rapporten visas i webbläsaren. På Windows kan F.I.X.A.R. sedan erbjuda fixar.", "fliken **DATORLÄGET**"],
   ["**Telefonläget**", "Datorn kopplad till Pin med direktkabel, telefonen i Pins USB-port", "D.U.B.A.R. läser av telefonen (Android, GrapheneOS eller iPhone) och ger en rapport med råd.", "fliken **TELEFON**"]]),
 ("note", "Vill du rita om maskoten, koppla micro:biten eller logga in med SSH (ett sätt att skriva kommandon till Pin från en annan dator)? Det finns i fliken **OM**."),
 ("h", "Snabbstart"),
 ("steps", ["Sätt i strömmen. Vänta ungefär en minut tills Pin har startat.",
            "Vill du testa ett uttag: koppla Pin till väggen. Pin testar själv (fliken **KOPPLA IN**). Vill du köra testet för hand: logga in med SSH (fliken **OM**, avsnittet Logga in med SSH) och kör `dagag diagnose network`.",
            "Vill du kolla en dator: koppla kabeln direkt mellan Pin och datorn och öppna `http://dagag.local:8080/pc` i datorns webbläsare (fliken **DATORLÄGET**).",
            "Vill du kolla en telefon: se fliken **TELEFON**.",
            "När du är klar: stäng av ordentligt med `sudo poweroff` (fliken **KOPPLA IN**)."]),
 ("h", "Bra att veta"),
 ("list", ["**Startsidan** på Pin har länkar till allt: öppna `http://dagag.local:8080/` med direktkabel, eller `http://<Pins IP>:8080/`. Rutan **Spel** leder till spelsidan `/spelen` med Mycel och U.P.L.I.N.K. Knappen ⌂ D.A.G.A.G. i ett hörn på varje sida tar dig tillbaka till startsidan.",
           "Manualen finns också på Pin: öppna `http://dagag.local:8080/manual` med direktkabel, eller `http://<Pins IP>:8080/manual`. Den följer med varje koduppdatering.",
           "Tryck 1–8 på tangentbordet för att byta flik. Alla grå kodrutor har en KOPIERA-knapp.",
           "Pin har också två spel, Mycel och U.P.L.I.N.K., intervalltimern G.Y.M. för träning och pianot M.E.E.P. för micro:bit. Alla står under fliken **OM**.",
           "Vilken flik som gör vad: **KOPPLA IN** = kablar och ström, **KOMMANDON** = det du skriver på Pin, **UPPDATERA** = ny kod, **FELSÖKNING** = när något strular."]),
])

tab("koppla", "KOPPLA IN", "pointing", "Rätt kabel på rätt ställe, så sköter jag resten.", [
 ("p", "**Det här är** det som rör ström, kablar och lampor, och fältläget: Pin testar ett nätverksuttag av sig själv utan dator."),
 ("p", "**Använd det när** du startar Pin för första gången, byter kabel, vill läsa av den gröna lampan eller ska stänga av."),
 ("h", "Gör så här"),
 ("steps", ["Koppla strömmen. Använd en strömkälla på **5,1 V / 2,5 A**, gärna den officiella. En för svag laddare gör Pin ostabil.",
            "Koppla nätverkskabeln: till ett vägguttag för att testa uttaget, eller direkt till en dator för datorläget (se tabellen nedan).",
            "Vänta ungefär en minut. Byter du koppling tar det lika lång tid innan Pin och datorn har fått nya adresser.",
            "Läs av den gröna lampan på kortet (eller micro:biten) i tabellen längre ner.",
            "När du är klar: stäng av med `sudo poweroff` (se längst ner)."]),
 ("h", "Nätverk: två sätt"),
 ("table", ["Koppling", "Pins adress", "Används till"], [
   ["Vanligt uttag i väggen", "Från nätverkets DHCP, t.ex. 172.16.x.x", "Fältläget, uppdateringar, internet"],
   ["Direktkabel till en dator", "169.254.x.x (tar den själv)", "Datorläget, telefonläget och poseditorn"]]),
 ("h", "Fältläget: testa ett uttag utan dator"),
 ("p", "Sätt kabeln från Pin i ett vägguttag. Pin testar uttaget av sig själv och visar svaret på den gröna lampan på kortet och på micro:biten (om den sitter i)."),
 ("table", ["Grön lampa", "Betyder"], [
   ["Kort blink var 3:e sekund", "Ingen kabel"],
   ["Kort blink varje sekund", "Kabel i, inget test pågår (t.ex. direktkabel till en dator)"],
   ["Hjärtslag", "Testet pågår (upp till en minut)"],
   ["Fast sken", "OK"],
   ["1 s på, 1 s av", "Varningar"],
   ["Snabbt blink", "Fel"],
   ["Två korta blink", "Datorläget väntar på D.U.B.A.R."]]),
 ("h", "Stänga av"),
 ("code", "sudo poweroff", "Pin"),
 ("p", "Vänta tills den gröna lampan slutat blinka, ungefär 10–20 sekunder, och dra sedan ur strömmen."),
 ("h", "Starta om"),
 ("code", "sudo reboot", "Pin"),
 ("h", "Bra att veta"),
 ("list", ["Direktkabel till en dator utan DHCP kan först visa ✖ DHCP. Det är sant: kabeln har ingen DHCP. Öppna datorläget så byter Pin läge.",
           "Byter du koppling tar det ungefär en minut innan Pin och datorn har nya adresser."]),
 ("warn", "Dra aldrig ur strömmen medan Pin är igång: SD-kortet kan ta skada."),
])

tab("kommandon", "KOMMANDON", "reading", "Mina kommandon. Kör dem på Pin.", [
 ("p", "**Det här är** listan över kommandon du skriver på Pin, till exempel för att se status, köra ett test eller styra tjänsterna (programmen som körs i bakgrunden)."),
 ("p", "**Använd det när** du vill kolla eller styra Pin för hand i stället för med lampan eller webbsidorna."),
 ("h", "Gör så här"),
 ("steps", ["Logga in på Pin med SSH (fliken **OM**, avsnittet Logga in med SSH).",
            "Börja med `cd /tmp` och kör kommandot som användaren `dagag`, så här:",
            "Byt `dagag status` mot kommandot du vill köra i tabellen nedan."]),
 ("code", "cd /tmp && sudo -u dagag dagag status", "Pin"),
 ("table", ["Kommando", "Gör"], [
   ["`dagag status`", "Pins läge, länk, adresser och senaste körning"],
   ["`dagag diagnose network`", "Testar uttaget: länk, DHCP, gateway, DNS, internet, switchport"],
   ["`dagag diagnose network --report`", "Samma, och skriver hela rapporten"],
   ["`dagag runs list`", "De senaste körningarna"],
   ["`dagag runs show 8`", "Visar körning nummer 8 som rapport"],
   ["`dagag purge --all`", "Raderar alla körningar och rapporter (gör det mellan kunder)"],
   ["`dagag settings get`", "Visar inställningarna"],
   ["`dagag help`", "Hjälptexten"]]),
 ("p", "Alla kommandon ovan skrivs som `sudo -u dagag dagag …` efter `cd /tmp`."),
 ("h", "Tjänsterna"),
 ("table", ["Kommando", "Gör"], [
   ["`systemctl is-active dagag-field dagag-web`", "Kör fältläget och webben?"],
   ["`sudo systemctl stop dagag-field`", "Stoppa fältläget (t.ex. för att testa micro:biten för hand)"],
   ["`sudo systemctl start dagag-field`", "Starta fältläget"],
   ["`sudo systemctl disable --now dagag-field`", "Stäng av fältläget helt"],
   ["`journalctl -u dagag-field -n 20 --no-pager`", "Fältlägets logg"]]),
 ("h", "Rapportfilerna"),
 ("code", "sudo ls /var/lib/dagag/reports", "Pin"),
 ("code", "scp pi@dagag.local:/var/lib/dagag/reports/FILNAMN.txt \"$env:USERPROFILE\\Desktop\\\"", "PowerShell: hämta en rapport"),
 ("h", "Visa maskotens poser i terminalen"),
 ("code", "/opt/dagag/venv/bin/python3 -c \"from dagag.mascot.ansi import render; print(render('happy'))\"", "Pin"),
 ("p", "Gör SSH-fönstret brett. Byt `happy` mot vilken pose som helst."),
 ("h", "Bra att veta"),
 ("list", ["Medan fältläget testar svarar `dagag diagnose network` \"diagnos pågår\". Vänta tills testet är klart.",
           "Efter inloggning med SSH fungerar `dagag status`, `dagag runs list` med flera direkt, utan `cd /tmp && sudo -u dagag` (se fliken **OM**)."]),
])

tab("datorlaget", "DATORLÄGET", "laptop", "Koppla kabeln, tryck GODKÄNN, så kollar vi datorn.", [
 ("p", "**Det här är** datorläget: D.U.B.A.R. kollar datorn (ljud, bild, minne, Windows, säkerhet med mera) och visar en rapport i webbläsaren. På Windows kan F.I.X.A.R. sedan erbjuda fixar."),
 ("p", "**Använd det när** en dator strular och du vill veta varför. För en telefon: se fliken **TELEFON**."),
 ("h", "Gör så här"),
 ("steps", ["Koppla kabeln direkt mellan Pin och datorn. Vänta ungefär en minut.",
            "Öppna `http://dagag.local:8080/pc` i datorns webbläsare.",
            "Läs vad som kollas och tryck **GODKÄNN**. Vill du välja vad som strular: klicka på länken under knapparna.",
            "**Windows:** filen `dagag-start.cmd` laddas ner. Öppna den. Säger webbläsaren att filen inte laddas ner ofta: välj Behåll.",
            "**Mac och Linux:** kopiera raden på skärmen, öppna Terminal och klistra in.",
            "Ett svart fönster visar vad D.U.B.A.R. gör. Stäng det inte. Det tar ungefär en minut.",
            "Rapporten öppnas av sig själv i webbläsaren."]),
 ("warn", "Varnar Windows för filen på en jobbdator: fråga IT innan du kör den. Klicka aldrig förbi en säkerhetsvarning på en dator som någon annan ansvarar för."),
 ("h", "Rapportens flikar"),
 ("table", ["Flik", "Innehåll"], [
   ["STATUS", "Resultatet och de troligaste orsakerna"],
   ["FYND", "Allt D.U.B.A.R. hittade. Klicka för förklaring och vad du kan göra."],
   ["STEGAR", "Nätverk och inloggning steg för steg"],
   ["SYSTEM", "Fakta om datorn"],
   ["TILL IT", "Text att kopiera in i ett ärende"],
   ["KABELN", "Vad Pin såg av kabeln: hastighet och adresser"]]),
 ("h", "Vad maskoten betyder"),
 ("table", ["Maskoten", "Betyder"], [
   ["Vinkar", "Välkommen, du har kommit in i D.A.G.A.G."],
   ["Med telefonen", "Telefonläget"],
   ["Pekar", "Tryck på knappen: starta felsökningen eller svara F.I.X.A.R."],
   ["Sitter vid datorn", "Du har valt Windows, Mac eller Linux, kommandot ska köras på datorn, eller F.I.X.A.R. jobbar"],
   ["Läser dokument", "D.U.B.A.R. kollar igenom datorn"],
   ["Tummen upp", "Allt ser bra ut"],
   ["Tänker", "Det finns varningar"],
   ["Bekymrad", "Det finns fel"],
   ["Rycker på axlarna", "Något hittades men det finns ingen fix. Kolla upp det själv eller fråga IT."]]),
 ("h", "F.I.X.A.R.: fixa det som går (Windows)"),
 ("p", "**F.I.X.A.R.** (Fix Issues X-plained After Review) läser D.U.B.A.R.:s rapport och föreslår fixar en i taget. Du bestämmer allt. Bara Windows."),
 ("steps", ["Kryssa i **Erbjud fixar efteråt (F.I.X.A.R.)** på startsidan, innan du trycker GODKÄNN.",
            "Kör D.U.B.A.R. som vanligt. När rapporten är uppladdad kollar F.I.X.A.R. först om något går att fixa. Finns det inget slutar den där, och du får ingen admin-fråga. Finns det något frågar Windows om admin (UAC). Svara Ja.",
            "Fliken F.I.X.A.R. i webbläsaren visar hela tiden vad som händer, steg för steg. Står det still länge: titta i PowerShell-fönstret på datorn. Det stängs inte förrän du trycker Enter.",
            "Förslagen visas i webbläsaren på datorn, i en F.I.X.A.R.-ruta med maskoten: rubrik, förklaring, risk och det exakta kommandot.",
            "Tryck **Ja, kör** eller **Nej**. Nej är förvalt, och Enter betyder Nej.",
            "Resultatet syns i rapporten på Pin. Sidan `/pc/datorer` visar historiken per dator."]),
 ("list", ["Inget körs utan ett ja, och bara riskfria fixar kan köras. Riskigare saker är bara råd, till exempel \"kontakta IT\".",
           "Pin kör aldrig något på distans. Jaet ges alltid vid datorn.",
           "Efter varje fix kollar F.I.X.A.R. att fyndet är borta. Är det kvar erbjuds ångra, eller \"stoppa här och kontakta IT\", och resten hoppas över.",
           "Säger du Nej i UAC-rutan hoppas fixar som kräver admin över.",
           "Historiken på `/pc/datorer` finns bara kvar under samma kabelkoppling eller uppstart, precis som rapporterna."]),
 ("warn", "På en jobbdator som någon annan ansvarar för: fråga IT innan du kryssar i F.I.X.A.R. Fixarna ändrar saker och kräver admin."),
 ("h", "Bra att veta"),
 ("list", ["D.U.B.A.R. läser bara. Inget ändras på datorn, utom en mapp i TEMP och D.U.B.A.R.:s egen rapport.",
           "Startfilen fungerar en gång och slutar gälla efter 30 minuter.",
           "Utan admin hoppar D.U.B.A.R. över några kontroller, t.ex. diskens slitage. Det står i rapporten.",
           "Sidan svarar bara i direktkabel. I ett vanligt uttag säger den \"not found\", och det är rätt.",
           "Windows är provat på riktigt. Mac och Linux är provade i simulering."]),
])

tab("telefon", "TELEFON", "phone", "Koppla in telefonen i mig, så läser jag av den.", [
 ("p", "**Det här är** telefonläget: Pin läser av en telefon (Android, GrapheneOS eller iPhone) som sitter i Pins USB-port. D.U.B.A.R. läser bara. Inget ändras på telefonen, och inga fixar görs. Du får en rapport med råd."),
 ("p", "**Använd det när** en telefon beter sig konstigt, till exempel dåligt batteri, slut på lagring eller kraschande appar, och du vill ha en första koll."),
 ("h", "Gör så här"),
 ("steps", ["Koppla datorn till Pin med direktkabel och öppna `http://dagag.local:8080/pc`.",
            "Tryck **Kolla en telefon** och välj Android/GrapheneOS eller iPhone.",
            "Förbered telefonen enligt tabellen nedan och koppla in den i Pins USB-port.",
            "Tryck **Kolla telefonen**. Rapporten visas i flikarna STATUS, FYND och SYSTEM."]),
 ("table", ["Telefon", "Så förbereder du den"], [
   ["**Android**", "Inställningar › Om telefonen, tryck på Byggnummer 7 gånger. Sedan Inställningar › System › Utvecklaralternativ › slå på USB-felsökning (ett läge som låter datorn prata med telefonen). Koppla in telefonen i Pin och tryck Tillåt på telefonen."],
   ["**GrapheneOS**", "Samma som Android, men lås upp telefonen innan du kopplar in den. GrapheneOS stänger USB-data när telefonen är låst."],
   ["**iPhone**", "Lås upp telefonen, koppla in den i Pin och tryck Lita på. Behövs det trycker du **Para ihop** på sidan. Det sparar ett förtroende både på telefonen och på Pin."]]),
 ("warn", "Jobbtelefoner kan ha utvecklaralternativen spärrade. Fråga IT innan du slår på USB-felsökning på en telefon som någon annan ansvarar för."),
 ("h", "Installera telefonverktygen på Pin (en gång)"),
 ("p", "Pin behöver telefonverktygen en gång. Saknas de säger sidan vad som fattas."),
 ("p", "**Med internet på Pin** (kabel i väggen eller routern): kör installationen enligt INSTALL.md, avsnittet Telefonläget."),
 ("p", "**Utan internet på Pin** (direktkabel, som på jobbet): datorn laddar ner paketen, och Pin kontrollerar varje fil mot sin egen signerade paketlista innan något installeras. Stämmer en enda fil inte stoppas allt."),
 ("steps", ["Ladda ner de 15 paketen till `dagag-projekt\\pin-debs` på datorn (raden finns i `deploy/INSTALL.md`, avsnittet Telefonläget, \"utan internet\"). Lägg `deploy/install-phone-tools.sh` från koden i samma mapp.",
            "Kopiera mappen till Pin över direktkabeln:"]),
 ("code", "scp -r \"$env:USERPROFILE\\Desktop\\dagag-projekt\\pin-debs\" pi@169.254.100.27:~/pin-debs", "Windows: kopiera paketen"),
 ("code", "ssh -t pi@169.254.100.27 \"bash ~/pin-debs/install-phone-tools.sh\"", "Windows: kontrollera och installera"),
 ("p", "Det ska stå OK framför alla 15 paket och sluta med `KLART`. Fungerar inte `dagag.local` så använd IP-adressen, som ovan. Raden \"usbmuxd is a disabled or static unit\" är normal: tjänsten startar när en iPhone kopplas in."),
 ("h", "Bra att veta"),
 ("list", ["Den kollar: version och säkerhetsuppdatering, batteriets hälsa och temperatur, lagring, flygläge, Wi-Fi, mobildata, automatisk tid, appar som kraschar och hur länge telefonen varit igång.",
           "Serienummer, IMEI, telefonnummer, nätverksnamn och telefonens namn sparas aldrig. Kryssa i anonymisera så står det en kod i stället för modellen.",
           "Slå av USB-felsökning igen när du är klar, särskilt på GrapheneOS.",
           "Från USB-stickan finns samma koll: `Starta-Telefon-Mac.command`, `starta-telefon-linux.sh` och `Starta-Telefon-Windows.bat` (Windows: bara Android, och Googles adb måste ligga i `tools\\adb` på stickan).",
           "Telefon som inte syns? Se fliken **FELSÖKNING**."]),
])

tab("uppdatera", "UPPDATERA", "thumbsup", "Ny kod? Fyra rader, en gång var.", [
 ("p", "**Det här är** hur du lägger in ny kod på Pin: fyra rader i PowerShell, en gång var. Längre ner finns också hur du slår på fältläget och uppdaterar D.U.B.A.R."),
 ("p", "**Använd det när** du har fått en ny kodzip (`dagag-kod.zip`) eller en ny D.U.B.A.R.-zip."),
 ("h", "Gör så här: uppdatera koden"),
 ("p", "Låt Pin sitta i ett vanligt uttag. Kör allt i **PowerShell**, en rad i taget, och vänta tills varje rad är klar."),
 ("code", "ssh pi@dagag.local \"rm -rf ~/dagag-app\"", "1. Töm den gamla kopian på Pin"),
 ("code", "Expand-Archive \"$env:USERPROFILE\\Desktop\\dagag-projekt\\dagag-kod.zip\" \"$env:USERPROFILE\\Desktop\\dagag-projekt\\Dagag\\dagag\" -Force", "2. Packa upp den nya koden"),
 ("code", "scp -r \"$env:USERPROFILE\\Desktop\\dagag-projekt\\Dagag\\dagag\" pi@dagag.local:~/dagag-app", "3. Skicka koden (EN gång)"),
 ("code", "ssh -t pi@dagag.local \"ls ~/dagag-app/pyproject.toml && sudo rm -rf /opt/dagag/app && sudo mv ~/dagag-app /opt/dagag/app && sudo chown -R root:root /opt/dagag/app && sudo chmod -R u=rwX,go=rX /opt/dagag/app && sudo /opt/dagag/venv/bin/pip install --force-reinstall --no-deps --no-build-isolation /opt/dagag/app && sudo systemctl restart dagag-web && systemctl is-active dagag-web\"", "4. Installera och starta om"),
 ("p", "Sista raden ska visa `active`. Ladda sedan om webbsidorna med **Ctrl+Shift+R**."),
 ("warn", "Kör inte steg 3 två gånger: då hamnar en extra kopia inne i koden. Hände det: börja om från steg 1."),
 ("h", "En gång: slå på fältläget"),
 ("p", "Efter uppdateringen som innehåller fältläget. Kör på Pin, raderna i ordning. Första raden lägger in en udev-regel (en regel som talar om för Linux vilket program som får använda en enhet, här lampan)."),
 ("code", "sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/99-dagag-led.rules /etc/udev/rules.d/99-dagag-led.rules && sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=leds", "Pin: ge D.A.G.A.G. tillgång till lampan"),
 ("code", "sudo usermod -aG dialout dagag", "Pin: ge D.A.G.A.G. tillgång till micro:biten"),
 ("code", "sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-field.service /etc/systemd/system/dagag-field.service && sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/dagag-web.service && sudo systemctl daemon-reload && sudo systemctl restart dagag-web && sudo systemctl enable --now dagag-field", "Pin: installera och starta fältläget"),
 ("code", "systemctl is-active dagag-field && journalctl -u dagag-field -n 20 --no-pager", "Pin: kontrollera"),
 ("p", "Ska visa `active`. Står det \"kan inte skriva trigger\" i loggen fungerar allt utom den gröna lampan: kör lampraden igen."),
 ("h", "Uppdatera D.U.B.A.R. på Pin"),
 ("p", "Det är den D.U.B.A.R. som datorläget delar ut. Spara den nya zippen (till exempel `dubar-1.8.0.zip`) i `dagag-projekt` och kör raderna i PowerShell. Byt `1.8.0` mot den nya versionen."),
 ("code", "Expand-Archive \"$env:USERPROFILE\\Desktop\\dagag-projekt\\dubar-1.8.0.zip\" \"$env:USERPROFILE\\Desktop\\dagag-projekt\" -Force", "Windows: packa upp (ersätter mappen Diagnostic Utility Before Admin Resolution)"),
 ("code", "ssh pi@dagag.local \"rm -rf ~/dubar\"", "Windows: rensa gammal kopia på Pin"),
 ("code", "scp -r \"$env:USERPROFILE\\Desktop\\dagag-projekt\\Diagnostic Utility Before Admin Resolution\" pi@dagag.local:~/dubar", "Windows: kopiera till Pin"),
 ("code", "ssh -t pi@dagag.local \"ls ~/dubar/CHANGELOG.md && sudo rm -rf /opt/dagag/dubar && sudo mv ~/dubar /opt/dagag/dubar && sudo rm -rf /opt/dagag/dubar/reports /opt/dagag/dubar/.github && sudo chown -R root:root /opt/dagag/dubar && sudo chmod -R u=rwX,go=rX /opt/dagag/dubar && echo 1.8.0 | sudo tee /opt/dagag/dubar/DAGAG_DUBAR_TAG && sudo systemctl restart dagag-web && systemctl is-active dagag-web\"", "Windows: installera på Pin"),
 ("p", "Ska sluta med `1.8.0` och `active`. Kopiera också mappen till USB-stickan."),
 ("h", "Säkerhetskopior"),
 ("table", ["Vad", "Var"], [
   ["Hela projektet", "`dagag-projekt\\dagag-projekt.zip`"],
   ["Koden", "`dagag-projekt\\dagag-kod.zip`"],
   ["SD-kortet", "Win32 Disk Imager → **Read** (aldrig Write). Se `deploy/INSTALL.md`."]]),
 ("h", "Bra att veta"),
 ("list", ["Ladda om webbsidorna med Ctrl+Shift+R efter en uppdatering, annars kan du se gammal text och gammalt utseende.",
           "En kopia av SD-kortet innehåller nycklar och körningar med datornamn: behandla den som känslig."]),
])

tab("fel", "FELSÖKNING", "worried", "Något strular? Leta här först.", [
 ("p", "**Det här är** en lista över vanliga fel, både för datorer och telefoner, och vad du gör åt dem."),
 ("p", "**Använd det när** något inte svarar, ger ett konstigt felmeddelande eller ser fel ut."),
 ("h", "Gör så här"),
 ("steps", ["Hitta raden i tabellen som liknar det du ser.",
            "Gör det som står i högra kolumnen.",
            "Hjälper det inte: titta i loggarna längst ner och fråga IT."]),
 ("table", ["Det här händer", "Gör så här"], [
   ["Sidan säger \"not found\"", "Pin sitter i ett vanligt uttag eller i routern. Där är manualen, Mycel, G.Y.M., M.E.E.P. och U.P.L.I.N.K. öppna, men poseditorn och datorläget kräver inloggning på `/login` (fliken **OM**, avsnittet Nätverksläget). Står det not found på `/pc` eller `/poser` utan att inloggningen visas: inget lösenord är satt på Pin, kör `sudo dagag web password`."],
   ["Inloggningen säger \"För många försök\"", "Fem fel på en minut från samma dator. Vänta en minut."],
   ["Gammal text eller utseende efter uppdatering", "Tryck Ctrl+Shift+R på sidan."],
   ["`dagag.local` hittas inte", "Använd IP-adressen. Står i `dagag status`, eller 169.254.x.x i direktkabel."],
   ["`rm -rf` ger fel i PowerShell", "Du är i Windows. Logga in på Pin först, eller kör `ssh pi@dagag.local \"…\"`."],
   ["`scp: stat local … No such file`", "Du är på Pin. Skriv `exit` och kör `scp` i PowerShell."],
   ["`Temporary failure in name resolution`", "Pin har inget internet. Koppla den till ett vanligt uttag."],
   ["`Permission denied` på reports", "Mappen ägs av `dagag`. Använd `sudo`."],
   ["Maskoten visar frågetecken eller blir trasig", "SSH-fönstret är för smalt, eller saknar färger. Använd Windows Terminal och gör fönstret brett."],
   ["Mac: \"Safari hittar inte servern\"", "Tryck B på micro:biten och skriv IP-adressen i Safari, till exempel `http://169.254.100.27:8080/pc`. Stäng av Wi-Fi under testet."],
   ["Mac: ingen 169.254-adress (`ifconfig | grep \"inet 169.254\"` visar inget)", "Macen ser inte adaptern som nätverkskort. Kolla `networksetup -listallhardwareports`: adaptern ska synas där. Saknas den: annan port, annan adapter, eller så blockerar IT-profilen. `en4` med `ac:de:48:00:11:22` är Macens interna T2-länk, inte adaptern."],
   ["Vilken körning är vilken? (`runs list`)", "`network` = Pins egna nätverkstest, `pc` = D.U.B.A.R.-rapport från en dator. Hämta en med `dagag --json runs show <nr>`."],
   ["Linux-dator får ingen 169.254-adress", "Slå på link-local med `nmcli` (se `deploy/INSTALL.md`)."],
   ["Röd text i det svarta fönstret", "Oftast en kontroll som kräver admin. D.U.B.A.R. hoppar över den och fortsätter."],
   ["Telefonen syns inte på sidan", "Lås upp telefonen. Tryck Tillåt (Android) eller Lita på (iPhone) när den frågar. Använd en USB-kabel som klarar data. Se fliken **TELEFON**."],
   ["\"D.A.G.A.G. får inte röra USB-porten\"", "Udev-regeln för telefoner (`51-dagag-android.rules`) saknas eller har inte laddats om. Följ `deploy/INSTALL.md`, avsnittet Telefonläget."],
   ["GrapheneOS: telefonen syns inte", "GrapheneOS stänger USB-data när telefonen är låst. Lås upp den och koppla in den igen."],
   ["Sidan säger att telefonverktygen saknas", "Installera dem på Pin, en gång. Se fliken **TELEFON**, rutan \"Installera telefonverktygen på Pin\"."]]),
 ("h", "Loggar"),
 ("code", "journalctl -u dagag-web -n 20 --no-pager", "Pin: webbtjänsten"),
 ("code", "systemctl is-active dagag-web", "Pin: kör webbtjänsten?"),
 ("h", "Bra att veta"),
 ("list", ["Många fel beror på fel koppling. Kolla först att kabeln sitter rätt: vanligt uttag eller direktkabel (fliken **KOPPLA IN**).",
           "Datorläget, telefonläget och poseditorn svarar bara i direktkabel."]),
])

tab("om", "OM", "evil-om", "Allt om mig på ett ställe. Även det jag helst döljer.", [
 ("p", "**Det här är** fliken för det som inte hör hemma i någon annan flik: hur du loggar in med SSH, micro:biten, poseditorn och fakta om hur Pin är byggd."),
 ("p", "**Använd det när** du ska skriva kommandon på Pin, ändra micro:biten, rita om maskoten eller undrar var saker ligger. Hoppa med rullningslisten: avsnitten kommer i den ordningen."),
 ("list", ["Logga in med SSH", "micro:bit – Pins lilla skärm", "Poseditorn – rita om maskoten", "Om D.U.B.A.R. och Pin (sökvägar, säkerhet, namnen), spelet Mycel, G.Y.M., M.E.E.P. och U.P.L.I.N.K."]),

 ("sec", "Logga in med SSH"),
 ("p", "**Det här är** SSH (Secure Shell): ett säkert sätt att skriva kommandon till Pin från en annan dator, över nätverket eller direktkabeln."),
 ("p", "**Använd det när** du ska köra `dagag`-kommandon, uppdatera koden eller hämta rapporter."),
 ("h", "Gör så här"),
 ("steps", ["Datorn måste vara på samma nätverk som Pin, eller kopplad direkt med kabel.",
            "Kör kommandot för din dator (nedan). Första gången: skriv `yes`. Pin släpper bara in datorer vars nyckel är inlagd (se Lägg till en ny dator).",
            "Står det `pi@dagag:~ $` är du inne på Pin."]),
 ("code", "ssh pi@dagag.local", "PowerShell: från jobbdatorn"),
 ("code", "ssh -i $env:USERPROFILE\\.ssh\\dagag_dator2 pi@dagag.local", "PowerShell: från den andra datorn"),
 ("code", "ssh pi@dagag.local", "Terminal: från Mac eller Linux"),
 ("h", "Var är jag nu?"),
 ("table", ["Står det …", "… så är du i", "Kör här"], [
   ["`PS C:\\>`", "Windows (PowerShell)", "`scp`, `Expand-Archive`, `ssh`"],
   ["`pi@dagag:~ $`", "Pin", "`sudo …`, `dagag …`"]]),
 ("p", "Skriv `exit` för att lämna Pin och komma tillbaka till Windows."),
 ("h", "Välkomstskärmen"),
 ("p", "När du loggar in med `ssh pi@dagag.local` visar Pin en välkomstskärm med en hälsning på ett nytt språk varje gång, till exempel ”Bonjour (hej på franska)! Härligt att du är här!”, och sen IP-adress, länk, om webben, fältläget och micro:biten är igång, senaste testet, och adresserna till datorläget, manualen, poseditorn och spelet. Efter inloggningen fungerar `dagag status`, `dagag runs list` med flera direkt, utan `cd /tmp && sudo -u dagag`. Visa skärmen igen med `dagag welcome`."),
 ("code", "ssh -t pi@dagag.local 'sudo install -o root -g root -m 0755 /opt/dagag/app/deploy/update-motd-dagag /etc/update-motd.d/20-dagag && sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/profile-dagag.sh /etc/profile.d/dagag.sh && sudo cp -n /etc/motd /etc/motd.orig && sudo truncate -s 0 /etc/motd && /opt/dagag/venv/bin/dagag welcome'", "PowerShell: slå på välkomstskärmen (en gång, efter koduppdateringen)"),
 ("h", "Lägg till en ny dator"),
 ("steps", ["Pin släpper bara in med nyckel (en nyckelfil på datorn), inte med lösenord. Står det `Permission denied (publickey)` saknas datorns nyckel på Pin.",
            "Skapa en nyckel på den nya datorn. Tryck bara Enter när den frågar efter lösenfras, eller skriv en du kommer ihåg. Den frågar efter den varje gång.",
            "Ge nyckeln ett namn som inte redan finns i `.ssh`-mappen. Ett namn som finns skriver över den gamla nyckeln, och då slutar den fungera.",
            "Lägg in nyckeln på Pin: från en dator som redan kommer in (första sättet nedan), eller med USB-sticka, tangentbord och skärm direkt på Pin (andra sättet)."]),
 ("code", "ssh-keygen -t ed25519 -f $env:USERPROFILE\\.ssh\\dagag_ny", "PowerShell, ny dator: skapa nyckel"),
 ("code", "type $env:USERPROFILE\\.ssh\\dagag_ny.pub | ssh pi@dagag.local \"cat >> ~/.ssh/authorized_keys\"", "PowerShell, ny dator: skicka nyckeln"),
 ("p", "**Andra sättet, utan en dator som kommer in:** kopiera filen `dagag_ny.pub` (inte `dagag_ny`, den är hemlig) till en USB-sticka formaterad som **FAT32**. exFAT och NTFS kan Pin inte läsa utan extra paket. Koppla skärm (HDMI) och tangentbord till Pin, logga in som `jonathan` och sätt i stickan. Kör en rad i taget:"),
 ("code", "lsblk", "Pin: hitta stickan (oftast sdb1; sda på 64 MB är micro:biten)"),
 ("code", "sudo mount /dev/sdb1 /mnt", "Pin: montera stickan"),
 ("code", "mkdir -p ~/.ssh && cat /mnt/*.pub >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys", "Pin: lägg till nyckeln (två >, annars försvinner de andra nycklarna)"),
 ("code", "sudo umount /mnt", "Pin: koppla från stickan"),
 ("code", "ssh -i $env:USERPROFILE\\.ssh\\dagag_ny pi@dagag.local", "PowerShell, ny dator: logga in"),
 ("p", "På Mac och Linux: byt `$env:USERPROFILE\\.ssh\\` mot `~/.ssh/` och `type` mot `cat`."),
 ("h", "Ta bort en dator"),
 ("p", "Gör det när du slutar använda en dator, t.ex. en jobbdator du lämnar tillbaka. Kontrollera först att en annan dator kommer in, så att du inte låser ute dig själv."),
 ("code", "cat -n ~/.ssh/authorized_keys", "Pin: lista nycklarna"),
 ("p", "Varje rad är en nyckel. Sist på raden står namnet på datorn den kommer från. Ta bort rätt rad genom att byta `2` mot radnumret:"),
 ("code", "sed -i '2d' ~/.ssh/authorized_keys && cat -n ~/.ssh/authorized_keys", "Pin: ta bort rad 2"),
 ("p", "Logga ut och in igen från en dator som ska ha kvar sin åtkomst, för att se att den fortfarande fungerar."),
 ("code", "ssh-keygen -R dagag.local", "PowerShell på datorn du lämnar: glöm Pin"),
 ("p", "Nyckelfilen på den datorn (i `.ssh`-mappen) kan raderas om den bara användes för Pin. Används den till annat, t.ex. GitHub: låt den vara."),
 ("h", "Hittas inte dagag.local?"),
 ("p", "Använd Pins IP-adress i stället, t.ex. `ssh pi@172.16.16.18`. Adressen står i `dagag status` på Pin eller i routerns lista över enheter. I direktkabel börjar den på 169.254."),
 ("sec", "Nätverksläget – Pin i routern eller ett vanligt uttag"),
 ("p", "**Det här är** hur webben på Pin fungerar när Pin har en vanlig adress från ett nätverk, t.ex. `192.168.1.42`, i stället för direktkabel. Manualen, Mycel, G.Y.M., M.E.E.P. och U.P.L.I.N.K. är öppna för alla i nätverket. Poseditorn och datorläget kräver lösenord. Med direktkabel behövs inget lösenord, precis som förut."),
 ("p", "**Använd det när** Pin sitter hemma i routern och du vill rita i poseditorn, eller köra datorläget på en dator i samma nätverk utan att koppla kabel mellan dom."),
 ("p", "Startsidan `http://<Pins adress>:8080/` visar allt. Det som kräver inloggning är märkt, och klickar du på det hamnar du på inloggningen först."),
 ("h", "Sätt lösenordet (en gång)"),
 ("p", "Gör det efter att koden är uppdaterad (fliken **UPPDATERA**). Samma steg byter också ett gammalt lösenord mot ett nytt."),
 ("steps", ["Logga in på Pin med SSH. Det ska stå `pi@dagag:~ $`.",
            "Kör det första kommandot nedan **ensamt**. Klistra inte in det tillsammans med andra rader, då tar Pin nästa rad som lösenord.",
            "Det står `Nytt lösenord:`. Skriv lösenordet och tryck Enter. Inget syns när du skriver, inte ens stjärnor. Det är normalt.",
            "Det står `Samma lösenord igen:`. Skriv det en gång till och tryck Enter.",
            "Det ska stå `Lösenordet är sparat i /etc/dagag/dagag.env.` Först då är det klart.",
            "Starta om webben med det andra kommandot. Lösenordet gäller från och med nu."]),
 ("code", "sudo /opt/dagag/venv/bin/dagag web password", "Pin: sätt lösenordet (användaren heter admin)"),
 ("code", "sudo systemctl restart dagag-web", "Pin: starta om webben"),
 ("table", ["Det står …", "Gör så här"], [
   ["`lösenordet måste ha minst 8 tecken`", "Lösenordet var för kort, eller så blev svaret tomt för att flera rader klistrades in samtidigt. Kör kommandot igen, ensamt."],
   ["`lösenorden var inte lika`", "Du skrev olika andra gången. Kör kommandot igen."],
   ["`kan inte skriva /etc/dagag/dagag.env; kör med sudo`", "`sudo` saknades först på raden."],
   ["`[sudo] password for pi:`", "Det är Pins eget lösenord för `pi`, inte det nya webblösenordet. Skriv det och tryck Enter."]]),
 ("p", "Vill du ha ett annat användarnamn än `admin`: lägg till `--user namn` sist på första kommandot."),
 ("note", "Glömt lösenordet? Det går inte att läsa ut. Sätt ett nytt med samma steg."),
 ("h", "Logga in"),
 ("steps", ["Ta reda på Pins adress: knapp B på micro:biten, välkomstskärmen eller routerns lista.",
            "Öppna `http://<Pins adress>:8080/login` och logga in med `admin` och lösenordet.",
            "Du hamnar i datorläget. Poseditorn finns på `/poser`. Inloggningen gäller i 8 timmar eller tills du öppnar `/logout`."]),
 ("p", "I datorläget via nätverket hämtar datorn startfilen som vanligt. Startfilen får prata med Pin från samma dator som loggade in. D.U.B.A.R. körs då utan `-DirectCable`, så ett riktigt DHCP-fel syns som fel."),
 ("warn", "Webben är okrypterad (HTTP). Den som avlyssnar nätverket kan se lösenordet när du loggar in. Använd därför ett eget lösenord för D.A.G.A.G., och logga bara in på nät du litar på. På en arbetsplats: använd direktkabel."),
 ("h", "Sidorna via SSH-tunnel"),
 ("p", "**Det här är** ett sätt att öppna manualen, poseditorn, Mycel, G.Y.M., M.E.E.P. och U.P.L.I.N.K. när Pin sitter i routern eller ett vanligt uttag. Webbläsaren pratar med en port på din egen dator, och SSH skickar trafiken krypterad till Pin. Bara den som kommer in med SSH-nyckel når sidorna den vägen."),
 ("p", "**Använd det när** du inte vill skicka lösenordet okrypterat över nätverket. Tunneln ger manualen, poseditorn, Mycel, G.Y.M., M.E.E.P. och U.P.L.I.N.K. utan inloggning. Datorläget (`/pc`) fungerar inte via tunneln: logga in i nätverksläget eller använd direktkabel."),
 ("steps", ["Ta reda på Pins adress: knapp B på micro:biten, `dagag status` eller routerns lista.",
            "Starta tunneln (nedan) och låt fönstret vara öppet. Tunneln finns bara så länge SSH-sessionen är igång.",
            "Öppna `http://localhost:18080/manual` i webbläsaren på samma dator. `/poser`, `/spel`, `/gym`, `/meep` och `/uplink` fungerar likadant.",
            "Skriv `exit` i SSH-fönstret när du är klar."]),
 ("code", "ssh -i $env:USERPROFILE\\.ssh\\dagag_ny -L 18080:localhost:8080 pi@192.168.1.42", "PowerShell: starta tunneln (byt nyckel och adress mot dina)"),
 ("p", "Port 18080 är vald för att 8080 kan vara upptagen på datorn, t.ex. av VMware. Står det `bind: Address already in use`, byt till t.ex. 18081 på båda ställena."),
 ("h", "Bra att veta"),
 ("list", ["Skriv `exit` när du är klar, så kommer du tillbaka till din egen dator.",
           "Fungerar inte namnet `dagag.local` så fungerar IP-adressen alltid."]),
 ("warn", "Låna aldrig ut lösenordet och lägg bara in nycklar på datorer du litar på. Den som kommer in med SSH kan styra hela Pin. På en jobbdator som inte är din: fråga IT först."),

 ("sec", "micro:bit – Pins lilla skärm"),
 ("p", "**Det här är** en **micro:bit v2** kopplad till Pin med USB. Den visar läget med bilder och ljud, och har två knappar. Den får ström från Pin."),
 ("p", "**Använd det när** du vill se resultatet av ett test utan skärm, till exempel ute vid ett uttag, eller när du ska lägga in ett nytt program på den."),
 ("h", "Gör så här"),
 ("steps", ["Koppla micro:biten till Pins USB-port. Använd en USB-kabel som klarar data, inte en ren laddkabel.",
            "Se till att fältläget är igång (tjänsten `dagag-field`). Då styr Pin micro:biten själv.",
            "Dra i nätverkskabeln eller sätt i den igen. Micro:biten byter bild av sig själv."]),
 ("h", "Vad den visar"),
 ("p", "Varje läge har ett namn. Namnet i `kod` är det Pin skickar till micro:biten (till exempel `S:nolink`), och det står också i loggen."),
 ("mb", [
   ("unknown", "Frågetecknet", "Ett frågetecken som pulserar, ljusare och mörkare.", "Två höga pip vid start", "Startar, eller har inte hört av Pin på 30 sekunder"),
   ("nolink", "Ledsna gubben", "En ledsen gubbe som andas, ljusare och mörkare.", "Tyst", "Ingen kontakt: ingen kabel, men Pin lever"),
   ("link", "Vågen", "En våg som guppar fram och tillbaka.", "Tyst", "Kontakt med ett nätverk eller en dator, inget pågår"),
   ("running", "Ringarna", "Ringar som sprids ut från mitten, som på vatten.", "Lugn tänkemelodi som går runt", "Testet pågår"),
   ("ok", "Bocken", "En bock som pulserar tre lugna andetag och sedan står still.", "Trudelutt, sedan glada toner uppåt", "OK"),
   ("degraded", "Utropet", "Ett utropstecken som pulserar tre lugna andetag och sedan står still.", "Trudelutt, två pip och en glidande ton", "Varningar"),
   ("failed", "Krysset", "Krysset pulserar tre lugna andetag, sedan rullar orsaken förbi, till exempel DHCP, och krysset står kvar.", "Trudelutt, sedan en ton som glider ner", "Fel"),
   ("export", "Pilen", "En pil nedåt som blinkar.", "Tyst", "USB-export pågår"),
   ("exportdone", "Bocken (export)", "En bock som står still.", "Gnistrande trappa uppåt", "USB-export klar"),
   ("exportfail", "Krysset (export)", "Ett kryss som står still.", "Ton som glider ner", "USB-export misslyckades"),
   ("pcwait", "Datorn", "En liten dator som står still.", "Ett blip", "Datorläget väntar på D.U.B.A.R."),
   ("game", "Konami-koden", "Pilarna upp upp ner ner vänster höger vänster höger, sedan B A, rullar förbi som en banderoll.", "En liten spelfanfar när någon börjar spela", "Någon spelar Mycel på Pin"),
   ("music", "Noten", "En not som andas. När en ton spelas visas två noter.", "Tonerna från M.E.E.P.", "M.E.E.P. är öppet på Pin"),
   ("gym", "Gubben som hoppar", "En gubbe som hoppar i lugn takt. Skaka micro:biten så räknas ett hopp och siffran visas.", "Ett blip, och ett pling för varje hopp", "Ett G.Y.M.-pass pågår"),
   ("ip", "IP-texten", "Pins IP-adress rullar förbi när du trycker B.", "Tyst", "Svar på knapp B (\"ingen IP\" om Pin inte skickat någon)")]),
 ("h", "Knappar"),
 ("table", ["Knapp", "Gör"], [
   ["A", "Kör nätverkstestet igen (när kabeln sitter i och inget test pågår)"],
   ["B", "Rulla Pins IP-adress. Står det \"ingen IP\" har Pin inte skickat någon än."],
   ["A+B kort", "Visa senaste resultatet igen"],
   ["A+B i 2 sekunder", "Ljud av/på. Skärmen visar \"tyst\" eller \"ljud\"."]]),
 ("p", "Knapparna kan bara be Pin testa eller visa något. De ändrar aldrig något."),
 ("h", "Lägga in programmet via Pin"),
 ("p", "Filen `DAGAG-MB.hex` ligger i `dagag-projekt`. Låt micro:biten sitta i Pin."),
 ("code", "scp \"$env:USERPROFILE\\Desktop\\dagag-projekt\\DAGAG-MB.hex\" pi@dagag.local:~/", "PowerShell"),
 ("code", "sudo mkdir -p /mnt/microbit; sudo umount -l /mnt/microbit 2>/dev/null; sudo mount /dev/disk/by-label/MICROBIT /mnt/microbit && sudo cp ~/DAGAG-MB.hex /mnt/microbit/ && sync && echo KOPIERAD", "Pin"),
 ("p", "Den gula lampan på baksidan blinkar några sekunder, sedan startar micro:biten om med två pip och frågetecknet."),
 ("h", "Lägga in programmet från datorn"),
 ("steps", ["Koppla micro:biten till datorn.",
            "Öppna `dagag_microbit.py` (i `dagag-projekt`) i Anteckningar och kopiera allt.",
            "Gå till python.microbit.org (inte MakeCode), ta bort koden som står där och klistra in.",
            "Tryck **Send to micro:bit**."]),
 ("h", "Testa för hand"),
 ("p", "Fältläget äger micro:biten medan det kör. Stoppa det först, och starta det igen när du är klar."),
 ("code", "sudo systemctl stop dagag-field", "Pin: stoppa fältläget"),
 ("code", "sudo stty -F /dev/ttyACM0 115200 raw -echo", "Pin: en gång efter varje omstart av micro:biten"),
 ("code", "echo \"S:running\" | sudo tee /dev/ttyACM0", "Testet pågår"),
 ("code", "echo \"S:ok\" | sudo tee /dev/ttyACM0", "OK (byt mot S:degraded eller S:failed:DHCP)"),
 ("code", "echo \"S:nolink\" | sudo tee /dev/ttyACM0", "Ingen kontakt: den ledsna gubben som andas"),
 ("code", "echo \"S:link\" | sudo tee /dev/ttyACM0", "Kontakt: vågen"),
 ("code", "echo \"IP:172.16.16.18\" | sudo tee /dev/ttyACM0", "Ge micro:biten en IP-adress att visa på B"),
 ("code", "sudo systemctl start dagag-field", "Pin: starta fältläget igen"),
 ("p", "Andra lägen: `S:export`, `S:exportdone`, `S:exportfail`, `S:pcwait`, `S:music` (följt av `N:440` för en ton och `N:0` för tyst). Ljud spelas bara när läget ändras, och trudelutten bara efter `S:running`. Hör micro:biten inget på 30 sekunder går den tillbaka till frågetecknet."),
 ("h", "Om något inte fungerar"),
 ("table", ["Det här händer", "Gör så här"], [
   ["`ls /dev/ttyACM*` visar inget", "Kabeln är troligen en ren laddkabel. Prova en annan."],
   ["Inget händer när du skickar", "Kör `stty`-raden igen (micro:biten har startat om)."],
   ["Fel i editorn: \"';' expected\"", "Du är i MakeCode. Använd python.microbit.org."],
   ["Ser ut som förut efter ny fil", "Kontrollera filen med `sha256sum ~/DAGAG-MB.hex` och jämför med det jag skrev."]]),
 ("h", "Bra att veta"),
 ("list", ["Ljuden ändras högst upp i `dagag_microbit.py` under rubriken LJUD.",
           "Dra i kabeln så byter micro:biten bild av sig själv, så länge fältläget är igång."]),

 ("sec", "Poseditorn – rita om maskoten"),
 ("p", "**Det här är** ett ritprogram i webbläsaren där du kan rita och ändra maskotens 48 poser. Pin använder ändringarna direkt."),
 ("p", "**Använd det när** du vill ge maskoten ett nytt utseende eller laga en pose."),
 ("h", "Gör så här"),
 ("steps", ["Koppla kabeln direkt mellan Pin och datorn och öppna `http://dagag.local:8080/poser`.",
            "Rita. Tangenterna i tabellen nedan går fortare än musen.",
            "Tryck **SPARA PÅ D.A.G.A.G.** (Ctrl+S). Då använder Pin ändringen direkt, både i terminalen och i datorläget."]),
 ("p", "Utan Pin: dubbelklicka på `dagag-projekt\\Dagag\\poseditor\\dagag-poseditor.html`. Ladda ner ZIP och lägg den i `dagag-projekt\\dagag-poser`."),
 ("h", "Kortkommandon"),
 ("table", ["Tangent", "Gör"], [
   ["B", "Penna"], ["E", "Sudd (högerklick suddar också)"], ["I", "Pipett, tillbaka till förra verktyget efteråt"],
   ["G", "Fyll"], ["L", "Linje"], ["R", "Rektangel, med Shift fylld"], ["M", "Spegla: ritar på båda sidor om mitten"],
   ["Q", "Lasso. Shift lägger till, Alt drar ifrån"], ["V", "Flytta markeringen"],
   ["Pilar", "Flytta markeringen 1 pixel, med Shift 10. Utan markering: byt pose"],
   ["Ctrl+C / X / V", "Kopiera, klipp ut, klistra in (även mellan poser)"],
   ["Enter / Esc", "Lägg ner det inklistrade, eller ångra"], ["Delete", "Töm det markerade"],
   ["F / Shift+F", "Spegla vågrätt eller lodrätt"], ["Ctrl+A / Ctrl+D", "Markera allt, avmarkera"],
   ["N", "Nytt lager"], ["Ctrl+E", "Slå ihop med lagret under"],
   ["1–6", "Färg"], ["X", "Byt mellan två färger"], ["[ ]", "Penselstorlek"],
   ["H", "Rutnät"], ["O (håll in)", "Visa originalet"], ["Ctrl+Z / Ctrl+Y", "Ångra, gör om"],
   ["+ / −", "Zooma"], ["Mellanslag + dra", "Flytta bilden"], ["?", "Visa alla kortkommandon"]]),
 ("h", "Ångra allt"),
 ("p", "Knappen ÅTERSTÄLL tar tillbaka originalet för en pose. Alla ändringar på en gång:"),
 ("code", "sudo rm -rf /var/lib/dagag/poses", "Pin"),
 ("h", "Bra att veta"),
 ("list", ["Lager: du kan ha upp till 8 lager per pose. Det understa heter Bakgrund.",
           "På lagren ovanför gör suddet genomskinligt.",
           "Ögat döljer ett lager. Dubbelklicka på namnet för att döpa om.",
           "Lagren sparas på Pin. Terminalen använder alltid den sammanslagna bilden.",
           "Poseditorn svarar bara i direktkabel."]),

 ("sec", "Om D.U.B.A.R. och Pin"),
 ("h", "Var saker ligger på Pin"),
 ("table", ["Sökväg", "Innehåll"], [
   ["`/opt/dagag/app`", "Koden"], ["`/opt/dagag/venv`", "Pythonmiljön som kör koden"],
   ["`/opt/dagag/dubar`", "D.U.B.A.R. 1.8.0 som delas ut i datorläget"],
   ["`/var/lib/dagag`", "Databas, rapporter och ändrade poser"], ["`/etc/dagag`", "Inställningar"]]),
 ("h", "Säkerhet"),
 ("list", ["Pin läser bara: inga kommandon ändrar nätverket eller datorn. Fixar med F.I.X.A.R. körs bara på datorn och bara efter ett ja där.",
           "Datorläget och poseditorn svarar bara i direktkabel, och startfilen fungerar bara en gång.",
           "Max 500 körningar sparas. Kör `dagag purge --all` mellan kunder.",
           "Kommande säkerhetssteg (B1 i `deploy/INSTALL.md`): brandvägg, bara nyckel för SSH, borttagning av rpi-connect-lite och hårdare webbtjänst."]),
 ("h", "Kvar att bygga"),
 ("list", ["Fältläge med LED som visar resultatet utan skärm",
           "USB-export med HTML-rapport",
           "Admin-dashboard i webbläsaren",
           "Test av datorläget på riktig Mac och Linux"]),
 ("h", "Namnen"),
 ("p", "**D.A.G.A.G.** = Diagnostic And General Administration Grid. **D.U.B.A.R.** = Diagnostic Utility Before Admin Resolution. **F.I.X.A.R.** = Fix Issues X-plained After Review. Kommandon och adresser skrivs med små bokstäver: `dagag`, `dagag.local`."),
 ("h", "Spelet Mycel"),
 ("p", "Pin har ett litet spel: du är svampen Lumi och växer ditt mycel genom jorden. Öppna `http://dagag.local:8080/spel` med direktkabel. Banorna slumpas varje gång, och rekordet sparas på Pin."),
 ("p", "Sitter micro:biten i rullar Konami-koden förbi på den medan du spelar: upp upp ner ner vänster höger vänster höger B A."),
 ("table", ["Tangent", "Gör"], [
   ["Håll ↑", "Väx framåt. Maskar och mullvadar rör sig hela tiden, även när du står still."],
   ["← →", "Styr spetsen som en ratt: → medurs, ← moturs. Håll in för att gå hela varv."],
   ["E eller mellanslag", "Förgrena: spetsen delar sig i två"],
   ["1–9, Tab eller klick på en spets", "Välj vilken spets du växer från"],
   ["Klick på nätet", "Starta en ny gren därifrån"],
   ["R / N / M", "Om banan / ny omgång / ljud av och på"]]),
 ("p", "Vattendroppar ger 100 poäng, löv 250 och maskar 500. Maskarna dyker upp en stund och gräver sedan ner sig igen: det räcker att de nuddar nätet. Vid 10 000 poäng på en bana går Lumi vidare till nästa. Du får fler skott samtidigt vid 100, 250 och 500 poäng (upp till 4). Mullvadar vandrar runt redan från bana 1, långsamt i början och snabbare för varje bana, och biter av trådar: det som inte längre hänger ihop med Lumi vissnar, och finns ingen spets kvar börjar du om från Lumi."),

 ("h", "G.Y.M. – intervalltimern"),
 ("p", "**Det här är** G.Y.M. (Grow Your Muscles): en intervalltimer för träning i samma CRT-stil som resten av Pin. Du bygger ett pass av övningar och vila, och timern räknar ner och piper åt dig."),
 ("p", "**Använd det när** du vill köra ett träningspass med fasta tider, till exempel 40 sekunder övning och 20 sekunder vila i flera varv. Öppna `http://dagag.local:8080/gym` med direktkabel."),
 ("steps", ["Tryck **+ LÄGG TILL ÖVNING** och välj en övning eller vila. Ställ in tiden för varje rad. Pilarna flyttar raden, ⧉ kopierar den och ✕ tar bort den.",
            "En uppvärmning överst kan köras bara i första intervallen: kryssa i **HA BARA UPPVÄRMNING FÖRSTA INTERVALLEN**.",
            "Ställ in **Intervall** med − och +: hur många varv passet ska gå. **Total tid** räknas ut av sig själv.",
            "Tryck **STARTA PASS**. Skärmen visar TRÄNA eller VILA, tiden som är kvar, vilken övning som kommer härnäst och när nästa vila kommer.",
            "Under passet: **PAUS**, **HOPPA ÖVER** eller **AVBRYT**.",
            "När passet är klart står det UPPDRAG SLUTFÖRT med tränad tid, antal övningar och intervall. Där kan du **SPARA PASSET**, **KÖRA IGEN** eller göra ett **NYTT PASS**."]),
 ("table", ["Inställning", "Gör"], [
   ["Textstorlek", "Liten, mellan eller stor text. Stor syns bättre på avstånd."],
   ["Glöd", "Hur mycket skärmen lyser, 0–100 %"],
   ["Ljud", "Volymen på pipen, 0–100 %"],
   ["Nedräkning", "De sista 3, 5 eller 10 sekunderna av en övning blir klockan röd och piper varje sekund. AV stänger av det."]]),
 ("list", ["Sparade pass och inställningar sparas i webbläsaren på datorn du använder, inte på Pin. Byter du dator eller webbläsare börjar den om.",
           "Sidan behöver inget internet. Den fungerar också som egen fil: öppna `index.html` i mappen GYM.",
           "Håll utkik efter en ond svamp."]),
 ("h", "micro:biten tränar med dig"),
 ("p", "Kör du G.Y.M. från Pin och micro:biten sitter i, tränar den med dig medan passet pågår. Pin märker att passet går och micro:biten byter till gubben som hoppar. När passet är slut, eller sidan stängs, går den tillbaka av sig själv efter ungefär 15 sekunder."),
 ("table", ["Gör så här", "Det händer"], [
   ["Skaka micro:biten", "Ett hopp till: siffran visas och gubben hoppar"],
   ["Tryck **A**", "Nollställ räkningen"],
   ["Tryck **B**", "Gubben gör en knäböj"],
   ["Tryck **A + B**", "Gubben hoppar"]]),
 ("note", "I G.Y.M.-läget skickas knapparna inte till Pin, så A startar inget nätverkstest. Håll in A + B i 2 sekunder för att stänga av eller sätta på ljudet, som vanligt."),

 ("h", "U.P.L.I.N.K. – håll D.A.G.A.G. vid liv"),
 ("p", "**Det här är** U.P.L.I.N.K. (Urgent Provisions Line In Need of Kindness): ett snabbt spel där du skickar förnödenheter till D.A.G.A.G. innan tiden tar slut. Svampen pratar med dig i rutan högst upp och blir gladare eller oroligare efter hur det går."),
 ("p", "**Använd det när** du vill ha en kort paus. Öppna `http://<Pins adress>:8080/uplink`. Det fungerar med direktkabel, i nätverket utan lösenord och genom SSH-tunneln."),
 ("table", ["Tangent", "Gör"], [
   ["Piltangenterna, WASD eller pilknapparna på skärmen", "Spela. Vilken pil som helst startar en ny omgång."],
   ["Esc", "Paus"],
   ["SND", "Ljud av och på"]]),
 ("p", "Rekordet sparas i webbläsaren på datorn du spelar på, inte på Pin. En annan dator eller webbläsare börjar om från noll."),

 ("h", "M.E.E.P. – pianot för micro:bit"),
 ("p", "**Det här är** M.E.E.P. (micro:bit Emitting Electronic Piano): ett piano i webbläsaren. Det spelar ljud i datorn, och öppnar du det från Pin spelar **Pins micro:bit** samma toner."),
 ("p", "**Använd det när** du vill spela lite. Öppna `http://<Pins adress>:8080/meep`. Det fungerar med direktkabel, i nätverket och genom SSH-tunneln."),
 ("table", ["Tangent", "Gör"], [
   ["A S D F G H J K", "Vita tangenter"],
   ["W E T Y U", "Svarta tangenter"],
   ["Z / X", "Oktav ner / upp"]]),
 ("p", "**Pins micro:bit spelar:** öppna M.E.E.P. från Pin. Efter någon sekund står det `LINK: PIN` och micro:biten visar en not. Varje ton du spelar spelas också på micro:biten. Det fungerar från alla datorer och mobiler som når Pin, utan inställningar. Micro:biten spelar även om ljudet är avstängt med A + B, eftersom avstängningen bara gäller statusljuden."),
 ("p", "Stänger du sidan går micro:biten tillbaka till vanligt läge efter ungefär 15 sekunder. Musikläget tar aldrig över under ett test, i datorläget eller under en export."),
 ("p", "**Egen micro:bit i datorn (valfritt):** CONNECT MICRO:BIT är för en micro:bit som sitter i **din dator** med USB, med ett eget program (tryck HELP på sidan och kopiera koden till makecode.microbit.org)."),
 ("warn", "CONNECT MICRO:BIT fungerar bara i Chrome eller Edge, och bara på en säker sida. Från `http://169.254…` eller `http://192.168…` är knappen grå. Då gäller den egna micro:biten bara genom SSH-tunneln (`http://localhost:18080/meep`) eller om sidan öppnas som fil. Pins micro:bit fungerar ändå."),
 ("note", "Pins micro:bit behöver programmet från 2026-12-15 eller senare (`DAGAG-MB.hex`, fliken OM, avsnittet Lägga in programmet via Pin). Med ett äldre program står det `LINK: PIN` men micro:biten är tyst."),
])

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

nav = "".join(f'<a href="#{t[0]}" data-t="{t[0]}">{e(t[1])}<span class="k">{(i+1)%10}</span></a>' for i, t in enumerate(TABS))
secs = "".join(
    f'<section id="{k}" class="pane"><div class="top"><div><h2>{e(title)}</h2>' +
    f'<div class="say">{e(say)}</div></div><img class="mascot{" sq" if pose in SQ else ""}" alt="" data-m="{pose}" width="{160 if pose in SQ else 200}" height="{160 if pose in SQ else 150}"></div>' +
    "".join(block(b) for b in blocks) + "</section>" for k, title, pose, say, blocks in TABS)

page = (H / "template.html").read_text().replace("@@FONT@@", FONT).replace("@@KEYS@@", f"1–{len(TABS)}").replace("@@MASCOTS@@", json.dumps(MASCOTS)).replace("@@NAV@@", nav).replace("@@SECS@@", secs)
(H / "dagag-manual.html").write_text(page)
print(len(page))
