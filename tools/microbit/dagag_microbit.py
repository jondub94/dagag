# D.A.G.A.G. – micro:bit v2 som statuslampa för fältläget
# Klistra in på https://python.microbit.org och tryck "Send to micro:bit".
#
# Pin skickar en rad i taget över USB (115200 baud), t.ex.:
#   S:nolink  S:link  S:running  S:ok  S:degraded  S:failed:DHCP
#   S:export  S:exportdone  S:exportfail  S:pcwait
#   S:game  (någon spelar Mycel: Konami-koden rullar)  S:gym  (G.Y.M.-pass: skaka = räkna hopp)
#   S:music  (M.E.E.P.-pianot är öppet: en ton visas som notsymbol)
#   N:440              (spela en ton, hz 20-20000; den ljuder tills nästa N. N:0 = tyst)
#   T:valfri text      (rullar texten en gång)
#   IP:172.16.16.18    (sparas, visas när du trycker B)
#   PING               (micro:bit svarar PONG)
# micro:bit skickar tillbaka: HELLO DAGAG-MB 1, BTN:A, BTN:B, BTN:AB
# Knapparna kan bara be Pin att testa igen eller visa info. De ändrar aldrig något.
# Håll in A+B i 2 sekunder: ljud av/på (bara på micro:biten).
# I G.Y.M.-läget tränar micro:biten med dig: skaka = ett hopp till, A = nollställ, B = knäböj, A+B = hopp.
# Då skickas knapparna inte till Pin.
# Pianot (S:music + N:<hz>) spelas även när ljudet är avstängt med A+B: avstängningen gäller bara statusljuden.
# Knapparna fungerar som vanligt i musikläget. Hör micro:biten inget N på 5 s tystnar tonen (sidan skickar om
# den hållna tonen var 2:a sekund).

from microbit import *
import audio
import math
import music

# ---------------------------------------------------------------- LJUD (Game Boy-stil)
# Ändra fritt här. ton("C5", ms) = fyrkantsvåg, arp([...]) = snabbt ackord, paus(ms) = tyst.
SE = audio.SoundEffect
SQ = SE.WAVEFORM_SQUARE
NAMN = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3,
        "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}


def hz(n):
    t, okt = n[:-1], int(n[-1])
    return int(440 * 2 ** ((NAMN[t] + 12 * (okt - 4)) / 12))


def ton(n, ms=60, vol=170, till=None, fx=SE.FX_NONE, avtona=False, vag=SQ):
    f = hz(n)
    return SE(freq_start=f, freq_end=hz(till) if till else f, duration=ms,
              vol_start=vol, vol_end=20 if avtona else vol,
              waveform=vag, fx=fx, shape=SE.SHAPE_LINEAR)


def paus(ms=40):
    return SE(freq_start=100, freq_end=100, duration=ms, vol_start=0, vol_end=0)


def arp(noter, ms=35, varv=1):
    return [ton(n, ms) for _ in range(varv) for n in noter]


LJUD_START = [ton("E6", 50), paus(30), ton("B6", 260, avtona=True)]
# Tänkemelodi: lugn och låg, som en långsam andning. Tre mjuka toner som tonar ut,
# sedan lång tystnad. Sinusvåg (ingen skarp Game Boy-ton här).
# (micro:bitens högtalare hörs dåligt under ca 500 Hz, därför oktav 5 och triangelvåg)
def pling(n, ms=800, vol=150):
    f = hz(n)
    return SE(freq_start=f, freq_end=f, duration=ms, vol_start=vol, vol_end=10,
              waveform=SE.WAVEFORM_TRIANGLE, fx=SE.FX_NONE, shape=SE.SHAPE_LINEAR)


LJUD_TANKER = [pling("C5", 260), paus(60), pling("G5", 260), paus(60), pling("E5", 400), paus(500)]
LJUD_KLAR = arp(["C5", "E5", "G5", "C6"], 35) + [paus(60), ton("G5", 70), ton("C6", 70),
            ton("E6", 320, avtona=True, fx=SE.FX_VIBRATO)]
LJUD_OK = arp(["C5", "E5", "G5"]) + [ton("C6", 200, avtona=True, fx=SE.FX_VIBRATO)]
LJUD_VARNING = [ton("A4", 70), paus(40), ton("A4", 70), ton("E5", 120, till="D5")]
LJUD_FEL = [ton("C5", 320, till="C3", avtona=True),
            SE(freq_start=800, freq_end=200, duration=90, vol_start=150, vol_end=0, waveform=SE.WAVEFORM_NOISE)]
LJUD_EXPORT_KLAR = arp(["C5", "G5", "C6", "E6", "G6"], 30) + [ton("C7", 150, avtona=True)]
LJUD_BLIP = [ton("E6", 25, vol=120)]
LJUD_SPEL = arp(["E5", "E5", "C5", "E5", "G5"], 45) + [ton("G4", 120, avtona=True)]   # någon börjar spela
LJUD_HOPP = [ton("C6", 30, vol=120), ton("G6", 40, vol=120)]                      # ett hopp till
# --------------------------------------------------------------------------------

mute = False
ton_pa = False      # musikläget: en ton ljuder just nu
sista_not = 0       # när senaste N: kom (running_time)


def spela(ljud):
    """Spelar utan att vänta, och avbryter det som spelas just nu."""
    if mute:
        return
    audio.stop()
    audio.play(ljud, wait=False)

uart.init(baudrate=115200)

OK = Image.YES
FAIL = Image.NO
WARN = Image("00900:00900:00900:00000:00900")
PC = Image("99999:90009:99999:00900:09990")
DOWN = Image.ARROW_S
FRAGA = Image("09990:00009:00990:00000:00900")   # frågetecken: väntar på Pin
LEDSEN = Image("09090:09090:00000:09990:90009")  # ledsen gubbe: ingen kabel
# G.Y.M.: gubben som hoppar och gör knäböj
HOPP1 = Image("90909:09990:00900:09090:90009")
HOPP2 = Image("00900:09990:90909:09090:09090")
KNA1 = Image("00000:90000:09900:09090:90009")
KNA2 = Image("00000:00000:90000:09990:90009")


def banderoll(bilder):
    # lägger 5x5-bilder bredvid varandra med en tom kolumn emellan, plus 5 tomma kolumner sist
    bred = len(bilder) * 6 + 5
    ut = Image(bred, 5)
    for i, bild in enumerate(bilder):
        for y in range(5):
            for x in range(5):
                ut.set_pixel(i * 6 + x, y, bild.get_pixel(x, y))
    return ut


# Konami-koden: upp upp ner ner vänster höger vänster höger B A
BOKST_B = Image("99900:90090:99900:90090:99900")
BOKST_A = Image("09900:90090:99990:90090:90090")
U, N, V, H = Image.ARROW_N, Image.ARROW_S, Image.ARROW_W, Image.ARROW_E
KONAMI = banderoll([U, U, N, N, V, H, V, H, BOKST_B, BOKST_A])
KONAMI_STEG_MS = 110   # tid per kolumn när banderollen rullar

state = "nolink"
reason = ""
ip = ""
frame = 0
state_t0 = running_time()   # när läget började: animationerna räknar från klockan, inte från antal varv
last_msg = running_time()
last_tick = 0
buf = ""
scroll_until = 0      # animationen väntar tills rullande text är klar
pending = None        # (tid, text): text som ska rulla lite senare


def send(text):
    uart.write(text + "\n")


def scroll(text):
    global scroll_until
    display.scroll(text, delay=90, wait=False)
    # ungefär 6 kolumner per tecken plus 5 för att rulla ut, 90 ms per kolumn
    scroll_until = running_time() + (len(text) * 6 + 5) * 90


def set_state(new, why=""):
    global state, reason, frame, pending, state_t0
    changed = new != state
    was_running = state == "running"
    pending = None
    reason = why
    if not changed:
        return
    if state == "music":
        tysta_ton()
    state, frame = new, 0
    state_t0 = running_time()
    # efter ett test: trudelutten först, sedan resultatet
    klar = LJUD_KLAR + [paus(120)] if was_running else []
    if new == "ok":
        display.show(OK)
        spela(klar + LJUD_OK)
    elif new == "degraded":
        display.show(WARN)
        spela(klar + LJUD_VARNING)
    elif new == "failed":
        display.show(FAIL)
        spela(klar + LJUD_FEL)
        # X:et pulserar tre andetag (animate), sedan rullar orsaken
        if why:
            pending = (running_time() + PULS_MS + 200, why)
    elif new == "exportdone":
        display.show(OK)
        spela(LJUD_EXPORT_KLAR)
    elif new == "exportfail":
        display.show(FAIL)
        spela(LJUD_FEL)
    elif new == "pcwait":
        display.show(PC)
        spela(LJUD_BLIP)
    elif new == "export":
        display.show(DOWN)
    elif new == "game":
        spela(LJUD_SPEL)
    elif new == "gym":
        display.show(HOPP1)
        spela(LJUD_BLIP)
    elif new == "music":
        audio.stop()
        display.show(Image.MUSIC_QUAVER)
        spela(LJUD_BLIP)
    else:
        audio.stop()
        display.clear()


def tysta_ton():
    global ton_pa
    music.stop()
    ton_pa = False


def spela_not(text):
    global ton_pa, sista_not
    try:
        f = int(text)
    except Exception:
        return
    if state != "music":
        return
    if f <= 0:
        tysta_ton()
    else:
        f = max(20, min(20000, f))
        music.pitch(f, duration=-1, wait=False)
        ton_pa = True
        sista_not = running_time()


def handle(line):
    global ip, last_msg
    last_msg = running_time()
    if line == "PING":
        send("PONG")
    elif line.startswith("S:"):
        parts = line[2:].split(":", 1)
        set_state(parts[0], parts[1] if len(parts) > 1 else "")
    elif line.startswith("N:"):
        spela_not(line[2:])
    elif line.startswith("T:"):
        scroll(line[2:])
    elif line.startswith("IP:"):
        ip = line[3:]


ANDETAG_MS = 1400      # ett lugnt andetag när en bild pulserar
PULS_MS = 3 * ANDETAG_MS   # bocken, utropet och krysset pulserar tre andetag och står sedan still


def visa_med_styrka(bild, b):
    # samma bild men med ljusstyrka b (1-9) på alla tända pixlar
    for y in range(5):
        for x in range(5):
            display.set_pixel(x, y, b if bild.get_pixel(x, y) else 0)


def andas(bild, el, minst=1):
    # bilden tonar upp och ner, ett andetag per ANDETAG_MS
    b = int(round(5 + 4 * math.cos(2 * math.pi * el / ANDETAG_MS)))
    visa_med_styrka(bild, max(minst, min(9, b)))


def puls(bild, el):
    # tre andetag, sedan står bilden still
    if el < PULS_MS:
        andas(bild, el)
    else:
        display.show(bild)


def ringar(frame):
    # ringar på vattnet som växer utåt från mitten
    t = frame % 20
    r = t * 0.35
    for y in range(5):
        for x in range(5):
            d = math.sqrt((x - 2) ** 2 + (y - 2) ** 2)
            b = (9 - abs(d - r) * 9) * max(0, 1 - r / 3.2)
            display.set_pixel(x, y, max(0, min(9, int(b))))


def vag(frame):
    # en liten våg som guppar sakta från sida till sida
    display.clear()
    fas = frame / 3
    for x in range(5):
        y = 2 + int(round(math.sin(fas + x * 1.2) * 1.4))
        display.set_pixel(x, max(0, min(4, y)), 6)
        if y + 1 <= 4:
            display.set_pixel(x, y + 1, 2)


def animate(now):
    """Körs ungefär var 40:e ms. Allt räknas från klockan, så ett hack i loopen syns aldrig som ett hopp."""
    global frame
    el = now - state_t0
    frame = el // 100
    if state == "running":
        # testet pågår: ringar som sprids från mitten (tänkemelodin spelas samtidigt)
        ringar(frame)
    elif state == "ok":
        # bocken pulserar tre lugna andetag och står sedan still
        puls(OK, el)
    elif state == "degraded":
        # utropstecknet pulserar tre lugna andetag och står sedan still
        puls(WARN, el)
    elif state == "failed":
        # krysset pulserar tre andetag och står sedan still (orsaken rullar efter pulsen)
        puls(FAIL, el)
    elif state == "nolink":
        # ingen kabel: en ledsen gubbe som andas, Pin lever
        andas(LEDSEN, el, minst=2)
    elif state == "link":
        # kontakt med nätverk eller dator, inget pågår: vågen
        vag(frame)
    elif state == "export":
        display.show(DOWN if frame % 10 < 7 else Image())
    elif state == "game":
        # Konami-koden rullar förbi som en banderoll, om och om igen
        x = (el // KONAMI_STEG_MS) % (KONAMI.width() - 4)
        display.show(KONAMI.crop(x, 0, 5, 5))
    elif state == "gym":
        # gubben hoppar i lugn takt medan passet pågår
        display.show(HOPP1 if (el // 600) % 2 == 0 else HOPP2)
    elif state == "music":
        # pianot är öppet: noter när en ton ljuder, annars en lugn enkel not som andas
        if ton_pa:
            display.show(Image.MUSIC_QUAVERS)
        else:
            andas(Image.MUSIC_QUAVER, el)
    elif state == "unknown":
        # ett frågetecken som pulserar: micro:biten väntar på Pin
        andas(FRAGA, el)


hopp = 0   # G.Y.M.: antal hopp (skakningar), nollställs med A


def visa_ruta(bilder, ms=400):
    for bild in bilder:
        display.show(bild)
        sleep(ms)


def gym_hopp():
    global hopp
    hopp += 1
    spela(LJUD_HOPP)
    if hopp < 10:
        display.show(hopp)
        sleep(400)
    else:
        display.scroll(str(hopp), delay=70)
    visa_ruta([HOPP1, HOPP2])


send("HELLO DAGAG-MB 1")
display.clear()
state = "unknown"
spela(LJUD_START)

while True:
    # läs det som kommit från Pin, en rad i taget
    if uart.any():
        data = uart.read()
        if data:
            try:
                buf += str(data, "utf-8")
            except Exception:
                buf = ""
            while "\n" in buf:
                line, buf = buf.split("\n", 1)
                line = line.strip()
                if line:
                    handle(line)
            if len(buf) > 200:
                buf = ""

    # G.Y.M.: varje skakning är ett hopp till
    if state == "gym" and accelerometer.was_gesture("shake"):
        gym_hopp()

    # knappar
    a, b = button_a.was_pressed(), button_b.was_pressed()
    if (a and b) or (button_a.is_pressed() and button_b.is_pressed()):
        t0 = running_time()
        while button_a.is_pressed() and button_b.is_pressed() and running_time() - t0 < 2000:
            sleep(20)
        if running_time() - t0 >= 2000:
            mute = not mute
            audio.stop()
            scroll("tyst" if mute else "ljud")
            if not mute:
                spela(LJUD_BLIP)
        elif state == "gym":
            visa_ruta([HOPP1, HOPP2])   # A+B i G.Y.M.: hopp
        else:
            send("BTN:AB")
        button_a.was_pressed()
        button_b.was_pressed()
    elif a and state == "gym":
        hopp = 0                       # A i G.Y.M.: nollställ
        display.show(0)
        spela(LJUD_BLIP)
        sleep(400)
    elif b and state == "gym":
        visa_ruta([KNA1, KNA2])        # B i G.Y.M.: knäböj
    elif a:
        send("BTN:A")
    elif b:
        send("BTN:B")
        if ip:
            scroll(ip)
        else:
            scroll("ingen IP")

    # hör vi inget från Pin på 30 s: tillbaka till frågetecknet
    if running_time() - last_msg > 30000 and state != "unknown":
        if state == "music":
            tysta_ton()
        state = "unknown"
        audio.stop()
        display.clear()

    # pianot: tystnar tonen om sidan slutat skicka om den hållna tonen
    if ton_pa and running_time() - sista_not > 5000:
        tysta_ton()

    # tänkemelodin går runt så länge testet pågår
    if state == "running" and not mute and not audio.is_playing():
        audio.play(LJUD_TANKER, wait=False)

    if pending and running_time() >= pending[0]:
        scroll(pending[1])
        pending = None
    if running_time() - last_tick >= 40 and running_time() >= scroll_until:
        last_tick = running_time()
        animate(last_tick)
    sleep(10)
