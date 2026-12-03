# Bygger D.A.G.A.G.-manualen (en fil, inget externt). Innehållet ligger i CONTENT nedan.
import html, json, pathlib

H = pathlib.Path(__file__).parent
IMG = {n: (H / f"{n}.b64").read_text() for n in ["happy", "confident", "thoughtful", "confused", "relieved", "excited", "distrustful", "silly", "fake-smile", "pout", "shocked-2", "puffed-up", "content"]}
FONT = (H / "font.b64").read_text()
e = html.escape

# Blocktyper: ("p", text) ("h", rubrik) ("code", kommando, etikett) ("list", [..]) ("steps", [..])
# ("table", [rubriker], [[celler]]) ("note", text) ("warn", text)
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

tab("start", "START", "happy", "Hej! Jag är D.A.G.A.G. Börja här.", [
 ("h", "Vad är D.A.G.A.G.?"),
 ("p", "**D.A.G.A.G.** (Diagnostic And General Administration Grid) är en liten låda, en Raspberry Pi 2, som felsöker nätverk och datorer på vilken arbetsplats som helst. Den läser bara och ändrar aldrig något."),
 ("p", "Lådan kallas **Pin** i den här manualen. På datorn som ska undersökas körs **D.U.B.A.R.** (Diagnostic Utility Before Admin Resolution), som Pin delar ut."),
 ("note", "Manualen finns också på Pin: öppna `http://dagag.local:8080/manual` med direktkabel, eller `http://<Pins IP>:8080/manual`. Den följer med varje koduppdatering."),
 ("h", "Spelet Mycel"),
 ("p", "Pin har ett litet spel: du är svampen Lumi och växer ditt mycel genom jorden. Öppna `http://dagag.local:8080/spel` med direktkabel. Banorna slumpas varje gång, och rekordet sparas på Pin."),
 ("table", ["Tangent", "Gör"], [
   ["Håll ↑", "Väx framåt. Maskar och mullvadar rör sig hela tiden, även när du står still."],
   ["← →", "Styr spetsen som en ratt: → medurs, ← moturs. Håll in för att gå hela varv."],
   ["E eller mellanslag", "Förgrena: spetsen delar sig i två"],
   ["1–9, Tab eller klick på en spets", "Välj vilken spets du växer från"],
   ["Klick på nätet", "Starta en ny gren därifrån"],
   ["R / N / M", "Om banan / ny omgång / ljud av och på"]]),
 ("p", "Vattendroppar ger 100 poäng, löv 250 och maskar 500. Maskarna dyker upp en stund och gräver sedan ner sig igen: det räcker att de nuddar nätet. Vid 10 000 poäng på en bana går Lumi vidare till nästa. Du får fler skott samtidigt vid 100, 250 och 500 poäng (upp till 4). Mullvadar vandrar runt redan från bana 1, långsamt i början och snabbare för varje bana, och biter av trådar: det som inte längre hänger ihop med Lumi vissnar, och finns ingen spets kvar börjar du om från Lumi."),
 ("h", "Tre sätt att använda Pin"),
 ("table", ["Läge", "Så kopplar du", "Det får du"], [
   ["**Nätverksläget**", "Pin i ett nätverksuttag i väggen", "Fungerar uttaget? Länk, DHCP, gateway, DNS, internet och vilken switchport det är."],
   ["**Datorläget**", "Kabel direkt från Pin till datorn", "D.U.B.A.R. kollar datorn: ljud, bild, minne, Windows, säkerhet med mera. Rapporten visas i webbläsaren."],
   ["**Poseditorn**", "Kabel direkt från Pin till datorn", "Rita och ändra maskotens 48 poser. Pin använder ändringarna direkt."]]),
 ("h", "Snabbstart"),
 ("steps", ["Sätt i strömmen. Vänta ungefär en minut tills Pin har startat.",
            "Vill du testa ett uttag: koppla Pin till väggen, logga in med SSH (fliken **SSH**) och kör `dagag diagnose network`.",
            "Vill du kolla en dator: koppla kabeln direkt mellan Pin och datorn och öppna `http://dagag.local:8080/pc` i datorns webbläsare.",
            "När du är klar: stäng av ordentligt med `sudo poweroff` (fliken **KOPPLA IN**)."]),
 ("note", "Tryck 1–9 och 0 på tangentbordet för att byta flik. Alla grå kodrutor har en KOPIERA-knapp."),
])

tab("koppla", "KOPPLA IN", "excited", "Rätt kabel på rätt ställe, så sköter jag resten.", [
 ("h", "Ström"),
 ("p", "Använd en strömkälla på **5,1 V / 2,5 A**, gärna den officiella. En för svag laddare gör Pin ostabil."),
 ("h", "Nätverk: två sätt"),
 ("table", ["Koppling", "Pins adress", "Används till"], [
   ["Vanligt uttag i väggen", "Från nätverkets DHCP, t.ex. 172.16.x.x", "Nätverksläget, uppdateringar, internet"],
   ["Direktkabel till en dator", "169.254.x.x (tar den själv)", "Datorläget och poseditorn"]]),
 ("p", "Byter du koppling tar det ungefär en minut innan Pin och datorn har nya adresser."),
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
 ("p", "Direktkabel till en dator utan DHCP kan först visa ✖ DHCP. Det är sant: kabeln har ingen DHCP. Öppna datorläget så byter Pin läge."),
 ("h", "Stänga av"),
 ("code", "sudo poweroff", "Pin"),
 ("p", "Vänta tills den gröna lampan slutat blinka, ungefär 10–20 sekunder, och dra sedan ur strömmen. Dra aldrig ur strömmen medan Pin är igång: SD-kortet kan ta skada."),
 ("h", "Starta om"),
 ("code", "sudo reboot", "Pin"),
])

tab("ssh", "SSH", "distrustful", "Så kommer du in i mig från en dator.", [
 ("h", "Välkomstskärmen"),
 ("p", "När du loggar in med `ssh pi@dagag.local` visar Pin en välkomstskärm med en hälsning på ett nytt språk varje gång, till exempel ”Bonjour (hej på franska)! Härligt att du är här!”, och sen IP-adress, länk, om webben, fältläget och micro:biten är igång, senaste testet, och adresserna till datorläget, manualen, poseditorn och spelet. Efter inloggningen fungerar `dagag status`, `dagag runs list` med flera direkt, utan `cd /tmp && sudo -u dagag`. Visa skärmen igen med `dagag welcome`."),
 ("code", "ssh -t pi@dagag.local 'sudo install -o root -g root -m 0755 /opt/dagag/app/deploy/update-motd-dagag /etc/update-motd.d/20-dagag && sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/profile-dagag.sh /etc/profile.d/dagag.sh && sudo cp -n /etc/motd /etc/motd.orig && sudo truncate -s 0 /etc/motd && /opt/dagag/venv/bin/dagag welcome'", "PowerShell: slå på välkomstskärmen (en gång, efter koduppdateringen)"),
 ("h", "Var är jag nu?"),
 ("table", ["Står det …", "… så är du i", "Kör här"], [
   ["`PS C:\\>`", "Windows (PowerShell)", "`scp`, `Expand-Archive`, `ssh`"],
   ["`pi@dagag:~ $`", "Pin", "`sudo …`, `dagag …`"]]),
 ("p", "Skriv `exit` för att lämna Pin och komma tillbaka till Windows."),
 ("h", "Logga in från din dator"),
 ("code", "ssh pi@dagag.local", "PowerShell"),
 ("h", "Logga in från en andra dator"),
 ("code", "ssh -i $env:USERPROFILE\\.ssh\\dagag_dator2 pi@dagag.local", "PowerShell"),
 ("h", "Från Mac eller Linux"),
 ("code", "ssh pi@dagag.local", "Terminal"),
 ("h", "Lägg till en ny dator"),
 ("steps", ["Datorn måste vara på samma nätverk som Pin, eller kopplad direkt med kabel.",
            "Kör `ssh pi@dagag.local`. Första gången: skriv `yes` och sedan ditt lösenord till Pin.",
            "Efter säkerhetssteget B1 fungerar bara nycklar. Lägg då till den nya datorns nyckel innan B1, eller från en dator som redan kommer in (se nedan)."]),
 ("code", "ssh-keygen -t ed25519 -f $env:USERPROFILE\\.ssh\\dagag_ny", "PowerShell, ny dator: skapa nyckel"),
 ("code", "type $env:USERPROFILE\\.ssh\\dagag_ny.pub | ssh pi@dagag.local \"cat >> ~/.ssh/authorized_keys\"", "PowerShell, ny dator: skicka nyckeln"),
 ("code", "ssh -i $env:USERPROFILE\\.ssh\\dagag_ny pi@dagag.local", "PowerShell, ny dator: logga in"),
 ("p", "På Mac och Linux: byt `$env:USERPROFILE\\.ssh\\` mot `~/.ssh/` och `type` mot `cat`."),
 ("h", "Ta bort en dator"),
 ("p", "Gör det när du slutar använda en dator, t.ex. en dator du lämnar tillbaka. Kontrollera först att en annan dator kommer in, så att du inte låser ute dig själv."),
 ("code", "cat -n ~/.ssh/authorized_keys", "Pin: lista nycklarna"),
 ("p", "Varje rad är en nyckel. Sist på raden står namnet på datorn den kommer från. Ta bort rätt rad genom att byta `2` mot radnumret:"),
 ("code", "sed -i '2d' ~/.ssh/authorized_keys && cat -n ~/.ssh/authorized_keys", "Pin: ta bort rad 2"),
 ("p", "Logga ut och in igen från en dator som ska ha kvar sin åtkomst, för att se att den fortfarande fungerar."),
 ("code", "ssh-keygen -R dagag.local", "PowerShell på datorn du lämnar: glöm Pin"),
 ("p", "Nyckelfilen på den datorn (i `.ssh`-mappen) kan raderas om den bara användes för Pin. Används den till annat, t.ex. GitHub: låt den vara."),
 ("h", "Hittas inte dagag.local?"),
 ("p", "Använd Pins IP-adress i stället, t.ex. `ssh pi@172.29.41.18`. Adressen står i `dagag status` på Pin eller i routerns lista över enheter. I direktkabel börjar den på 169.254."),
 ("warn", "Låna aldrig ut lösenordet och lägg bara in nycklar på datorer du litar på. Den som kommer in med SSH kan styra hela Pin. På en jobbdator som inte är din: fråga IT först."),
])

tab("kommandon", "KOMMANDON", "silly", "Mina kommandon. Kör dem på Pin.", [
 ("p", "Kör kommandona på Pin. Börja med `cd /tmp` och kör som användaren `dagag`:"),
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
 ("p", "Medan fältläget testar svarar `dagag diagnose network` \"diagnos pågår\". Vänta tills testet är klart."),
 ("h", "Rapportfilerna"),
 ("code", "sudo ls /var/lib/dagag/reports", "Pin"),
 ("code", "scp pi@dagag.local:/var/lib/dagag/reports/FILNAMN.txt \"$env:USERPROFILE\\Desktop\\\"", "PowerShell: hämta en rapport"),
 ("h", "Visa maskotens poser i terminalen"),
 ("code", "/opt/dagag/venv/bin/python3 -c \"from dagag.mascot.ansi import render; print(render('happy'))\"", "Pin"),
 ("p", "Gör SSH-fönstret brett. Byt `happy` mot vilken pose som helst."),
])

tab("datorlaget", "DATORLÄGET", "fake-smile", "Koppla kabeln, tryck GODKÄNN, så kollar vi datorn.", [
 ("h", "Så går det till"),
 ("steps", ["Koppla kabeln direkt mellan Pin och datorn. Vänta ungefär en minut.",
            "Öppna `http://dagag.local:8080/pc` i datorns webbläsare.",
            "Läs vad som kollas och tryck **GODKÄNN**. Vill du välja vad som strular: klicka på länken under knapparna.",
            "**Windows:** filen `dagag-start.cmd` laddas ner. Öppna den. Säger webbläsaren att filen inte laddas ner ofta: välj Behåll.",
            "**Mac och Linux:** kopiera raden på skärmen, öppna Terminal och klistra in.",
            "Ett svart fönster visar vad D.U.B.A.R. gör. Stäng det inte. Det tar ungefär en minut.",
            "Rapporten öppnas av sig själv i webbläsaren."]),
 ("h", "Rapportens flikar"),
 ("table", ["Flik", "Innehåll"], [
   ["STATUS", "Resultatet och de troligaste orsakerna"],
   ["FYND", "Allt D.U.B.A.R. hittade. Klicka för förklaring och vad du kan göra."],
   ["STEGAR", "Nätverk och inloggning steg för steg"],
   ["SYSTEM", "Fakta om datorn"],
   ["TILL IT", "Text att kopiera in i ett ärende"],
   ["KABELN", "Vad Pin såg av kabeln: hastighet och adresser"]]),
 ("warn", "Varnar Windows för filen på en jobbdator: fråga IT innan du kör den. Klicka aldrig förbi en säkerhetsvarning på en dator som någon annan ansvarar för."),
 ("h", "Bra att veta"),
 ("list", ["D.U.B.A.R. läser bara. Inget ändras på datorn, utom en mapp i TEMP och D.U.B.A.R.:s egen rapport.",
           "Startfilen fungerar en gång och slutar gälla efter 30 minuter.",
           "Utan admin hoppar D.U.B.A.R. över några kontroller, t.ex. diskens slitage. Det står i rapporten.",
           "Sidan svarar bara i direktkabel. I ett vanligt uttag säger den \"not found\", och det är rätt.",
           "Windows är provat på riktigt. Mac och Linux är provade i simulering."]),
])

tab("poser", "POSEDITORN", "pout", "Här kan du rita om mig. Var snäll.", [
 ("h", "Öppna"),
 ("p", "Koppla kabeln direkt mellan Pin och datorn och öppna `http://dagag.local:8080/poser`. Tryck **SPARA PÅ D.A.G.A.G.** (Ctrl+S) så använder Pin ändringen direkt, både i terminalen och i datorläget."),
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
 ("h", "Lager"),
 ("list", ["Upp till 8 lager per pose. Det understa heter Bakgrund.",
           "På lagren ovanför gör suddet genomskinligt.",
           "Ögat döljer ett lager. Dubbelklicka på namnet för att döpa om.",
           "Lagren sparas på Pin. Terminalen använder alltid den sammanslagna bilden."]),
 ("h", "Ångra allt"),
 ("p", "Knappen ÅTERSTÄLL tar tillbaka originalet för en pose. Alla ändringar på en gång:"),
 ("code", "sudo rm -rf /var/lib/dagag/poses", "Pin"),
])

tab("microbit", "MICRO:BIT", "shocked-2", "Min lilla skärm med ljud. Koppla den till Pin.", [
 ("p", "En **micro:bit v2** kopplad till Pin med USB visar läget med bilder och ljud, och har två knappar. Den får ström från Pin. Använd en USB-kabel som klarar data, inte en ren laddkabel."),
 ("p", "När fältläget är igång (tjänsten `dagag-field`) styr Pin micro:biten själv. Dra i kabeln så byter den bild av sig själv."),
 ("h", "Vad den visar"),
 ("p", "Varje läge har ett namn. Namnet i `kod` är det Pin skickar till micro:biten (till exempel `S:nolink`), och det står också i loggen."),
 ("mb", [
   ("unknown", "Vågen", "En våg som guppar fram och tillbaka.", "Två höga pip vid start", "Startar, eller har inte hört av Pin på 30 sekunder"),
   ("nolink", "Droppen", "En prick i mitten som andas, ljusare och mörkare.", "Tyst", "Ingen kontakt: ingen kabel, men Pin lever"),
   ("link", "Ringarna", "Ringar som sprids ut från mitten, som på vatten.", "Tyst", "Kontakt med ett nätverk eller en dator, inget pågår"),
   ("running", "Snurran", "En prick med en svag svans som går runt kanten.", "Lugn tänkemelodi som går runt", "Testet pågår"),
   ("ok", "Bocken", "En bock som står still.", "Trudelutt, sedan glada toner uppåt", "OK"),
   ("degraded", "Utropet", "Ett utropstecken som står still.", "Trudelutt, två pip och en glidande ton", "Varningar"),
   ("failed", "Krysset", "Ett kryss, och efter en och en halv sekund rullar orsaken förbi, till exempel DHCP.", "Trudelutt, sedan en ton som glider ner", "Fel"),
   ("export", "Pilen", "En pil nedåt som blinkar.", "Tyst", "USB-export pågår"),
   ("exportdone", "Bocken (export)", "En bock som står still.", "Gnistrande trappa uppåt", "USB-export klar"),
   ("exportfail", "Krysset (export)", "Ett kryss som står still.", "Ton som glider ner", "USB-export misslyckades"),
   ("pcwait", "Datorn", "En liten dator som står still.", "Ett blip", "Datorläget väntar på D.U.B.A.R."),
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
 ("p", "Den gula lampan på baksidan blinkar några sekunder, sedan startar micro:biten om med två pip och vågen."),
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
 ("code", "echo \"S:nolink\" | sudo tee /dev/ttyACM0", "Ingen kontakt: droppen som andas"),
 ("code", "echo \"S:link\" | sudo tee /dev/ttyACM0", "Kontakt: ringar på vattnet"),
 ("code", "echo \"IP:172.29.41.18\" | sudo tee /dev/ttyACM0", "Ge micro:biten en IP-adress att visa på B"),
 ("code", "sudo systemctl start dagag-field", "Pin: starta fältläget igen"),
 ("p", "Andra lägen: `S:export`, `S:exportdone`, `S:exportfail`, `S:pcwait`. Ljud spelas bara när läget ändras, och trudelutten bara efter `S:running`. Hör micro:biten inget på 30 sekunder går den tillbaka till vågen."),
 ("h", "Om något inte fungerar"),
 ("table", ["Det här händer", "Gör så här"], [
   ["`ls /dev/ttyACM*` visar inget", "Kabeln är troligen en ren laddkabel. Prova en annan."],
   ["Inget händer när du skickar", "Kör `stty`-raden igen (micro:biten har startat om)."],
   ["Fel i editorn: \"';' expected\"", "Du är i MakeCode. Använd python.microbit.org."],
   ["Ser ut som förut efter ny fil", "Kontrollera filen med `sha256sum ~/DAGAG-MB.hex` och jämför med det jag skrev."]]),
 ("p", "Ljuden ändras högst upp i `dagag_microbit.py` under rubriken LJUD."),
])

tab("uppdatera", "UPPDATERA", "puffed-up", "Ny kod? Fyra rader, en gång var.", [
 ("p", "Låt Pin sitta i ett vanligt uttag. Kör allt i **PowerShell**, en rad i taget, och vänta tills varje rad är klar."),
 ("code", "ssh pi@dagag.local \"rm -rf ~/dagag-app\"", "1. Töm den gamla kopian på Pin"),
 ("code", "Expand-Archive \"$env:USERPROFILE\\Desktop\\dagag-projekt\\dagag-kod.zip\" \"$env:USERPROFILE\\Desktop\\dagag-projekt\\Dagag\\dagag\" -Force", "2. Packa upp den nya koden"),
 ("code", "scp -r \"$env:USERPROFILE\\Desktop\\dagag-projekt\\Dagag\\dagag\" pi@dagag.local:~/dagag-app", "3. Skicka koden (EN gång)"),
 ("code", "ssh -t pi@dagag.local \"ls ~/dagag-app/pyproject.toml && sudo rm -rf /opt/dagag/app && sudo mv ~/dagag-app /opt/dagag/app && sudo chown -R root:root /opt/dagag/app && sudo chmod -R u=rwX,go=rX /opt/dagag/app && sudo /opt/dagag/venv/bin/pip install --force-reinstall --no-deps --no-build-isolation /opt/dagag/app && sudo systemctl restart dagag-web && systemctl is-active dagag-web\"", "4. Installera och starta om"),
 ("p", "Sista raden ska visa `active`. Ladda sedan om webbsidorna med **Ctrl+Shift+R**."),
 ("warn", "Kör inte steg 3 två gånger: då hamnar en extra kopia inne i koden. Hände det: börja om från steg 1."),
 ("h", "En gång: slå på fältläget"),
 ("p", "Efter uppdateringen som innehåller fältläget. Kör på Pin, raderna i ordning."),
 ("code", "sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/99-dagag-led.rules /etc/udev/rules.d/99-dagag-led.rules && sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=leds", "Pin: ge D.A.G.A.G. tillgång till lampan"),
 ("code", "sudo usermod -aG dialout dagag", "Pin: ge D.A.G.A.G. tillgång till micro:biten"),
 ("code", "sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-field.service /etc/systemd/system/dagag-field.service && sudo install -o root -g root -m 0644 /opt/dagag/app/deploy/dagag-web.service /etc/systemd/system/dagag-web.service && sudo systemctl daemon-reload && sudo systemctl restart dagag-web && sudo systemctl enable --now dagag-field", "Pin: installera och starta fältläget"),
 ("code", "systemctl is-active dagag-field && journalctl -u dagag-field -n 20 --no-pager", "Pin: kontrollera"),
 ("p", "Ska visa `active`. Står det \"kan inte skriva trigger\" i loggen fungerar allt utom den gröna lampan: kör lampraden igen."),
 ("h", "Uppdatera D.U.B.A.R. på Pin"),
 ("p", "Det är den D.U.B.A.R. som datorläget delar ut. Spara den nya zippen (till exempel `dubar-1.6.1.zip`) i `dagag-projekt` och kör raderna i PowerShell. Byt `1.6.1` mot den nya versionen."),
 ("code", "Expand-Archive \"$env:USERPROFILE\\Desktop\\dagag-projekt\\dubar-1.6.1.zip\" \"$env:USERPROFILE\\Desktop\\dagag-projekt\" -Force", "Windows: packa upp (ersätter mappen Diagnostic Utility Before Admin Resolution)"),
 ("code", "ssh pi@dagag.local \"rm -rf ~/dubar\"", "Windows: rensa gammal kopia på Pin"),
 ("code", "scp -r \"$env:USERPROFILE\\Desktop\\dagag-projekt\\Diagnostic Utility Before Admin Resolution\" pi@dagag.local:~/dubar", "Windows: kopiera till Pin"),
 ("code", "ssh -t pi@dagag.local \"ls ~/dubar/CHANGELOG.md && sudo rm -rf /opt/dagag/dubar && sudo mv ~/dubar /opt/dagag/dubar && sudo rm -rf /opt/dagag/dubar/reports /opt/dagag/dubar/.github && sudo chown -R root:root /opt/dagag/dubar && sudo chmod -R u=rwX,go=rX /opt/dagag/dubar && echo 1.6.1 | sudo tee /opt/dagag/dubar/DAGAG_DUBAR_TAG && sudo systemctl restart dagag-web && systemctl is-active dagag-web\"", "Windows: installera på Pin"),
 ("p", "Ska sluta med `1.6.1` och `active`. Kopiera också mappen till USB-stickan."),
 ("h", "Säkerhetskopior"),
 ("table", ["Vad", "Var"], [
   ["Hela projektet", "`dagag-projekt\\dagag-projekt.zip`"],
   ["Koden", "`dagag-projekt\\dagag-kod.zip`"],
   ["SD-kortet", "Win32 Disk Imager → **Read** (aldrig Write). Se `deploy/INSTALL.md`."]]),
 ("p", "En kopia av SD-kortet innehåller nycklar och körningar med datornamn: behandla den som känslig."),
])

tab("fel", "FELSÖKNING", "confused", "Något strular? Leta här först.", [
 ("table", ["Det här händer", "Gör så här"], [
   ["Sidan säger \"not found\"", "Pin sitter i ett vanligt uttag. Datorläget och poseditorn svarar bara i direktkabel. Kolla med `ip -4 addr show eth0`: bara 169.254 ska synas."],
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
   ["Röd text i det svarta fönstret", "Oftast en kontroll som kräver admin. D.U.B.A.R. hoppar över den och fortsätter."]]),
 ("h", "Loggar"),
 ("code", "journalctl -u dagag-web -n 20 --no-pager", "Pin: webbtjänsten"),
 ("code", "systemctl is-active dagag-web", "Pin: kör webbtjänsten?"),
])

tab("om", "OM", "content", "Allt om mig på ett ställe.", [
 ("h", "Var saker ligger på Pin"),
 ("table", ["Sökväg", "Innehåll"], [
   ["`/opt/dagag/app`", "Koden"], ["`/opt/dagag/venv`", "Pythonmiljön som kör koden"],
   ["`/opt/dagag/dubar`", "D.U.B.A.R. 1.6.1 som delas ut i datorläget"],
   ["`/var/lib/dagag`", "Databas, rapporter och ändrade poser"], ["`/etc/dagag`", "Inställningar"]]),
 ("h", "Säkerhet"),
 ("list", ["Pin läser bara: inga kommandon ändrar nätverket eller datorn.",
           "Datorläget och poseditorn svarar bara i direktkabel, och startfilen fungerar bara en gång.",
           "Max 500 körningar sparas. Kör `dagag purge --all` mellan kunder.",
           "Kommande säkerhetssteg (B1 i `deploy/INSTALL.md`): brandvägg, bara nyckel för SSH, borttagning av rpi-connect-lite och hårdare webbtjänst."]),
 ("h", "Kvar att bygga"),
 ("list", ["Fältläge med LED som visar resultatet utan skärm",
           "USB-export med HTML-rapport",
           "Admin-dashboard i webbläsaren",
           "Test av datorläget på riktig Mac och Linux"]),
 ("h", "Namnen"),
 ("p", "**D.A.G.A.G.** = Diagnostic And General Administration Grid. **D.U.B.A.R.** = Diagnostic Utility Before Admin Resolution. Kommandon och adresser skrivs med små bokstäver: `dagag`, `dagag.local`."),
])

def block(b):
    k = b[0]
    if k == "p": return f"<p>{inline(b[1])}</p>"
    if k == "h": return f"<h3>{inline(b[1])}</h3>"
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
    f'<div class="say">{e(say)}</div></div><img class="mascot" alt="" src="data:image/png;base64,{IMG[pose]}" width="200" height="150"></div>' +
    "".join(block(b) for b in blocks) + "</section>" for k, title, pose, say, blocks in TABS)

page = (H / "template.html").read_text().replace("@@FONT@@", FONT).replace("@@NAV@@", nav).replace("@@SECS@@", secs)
(H / "dagag-manual.html").write_text(page)
print(len(page))
