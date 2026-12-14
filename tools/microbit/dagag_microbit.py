# D.A.G.A.G. – micro:bit v2 som statuslampa för fältläget
# Klistra in på https://python.microbit.org och tryck "Send to micro:bit".
#
# Pin skickar en rad i taget över USB (115200 baud), t.ex.:
#   S:nolink  S:link  S:running  S:ok  S:degraded  S:failed:DHCP
#   S:export  S:exportdone  S:exportfail  S:pcwait
#   T:valfri text      (rullar texten en gång)
#   IP:172.29.41.18    (sparas, visas när du trycker B)
#   PING               (micro:bit svarar PONG)
# micro:bit skickar tillbaka: HELLO DAGAG-MB 1, BTN:A, BTN:B, BTN:AB
# Knapparna kan bara be Pin att testa igen eller visa info. De ändrar aldrig något.
# Håll in A+B i 2 sekunder: ljud av/på (bara på micro:biten).

from microbit import *
import audio
import math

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
# --------------------------------------------------------------------------------

mute = False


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
# Snurra för "testet pågår": en lysande prick som går runt kanten
RING = [(1, 0), (2, 0), (3, 0), (4, 1), (4, 2), (4, 3), (3, 4), (2, 4), (1, 4), (0, 3), (0, 2), (0, 1)]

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
        # X:et blinkar tre gånger (animate), sedan rullar orsaken
        if why:
            pending = (running_time() + FAIL_BLINK_MS + 200, why)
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
    else:
        audio.stop()
        display.clear()


def handle(line):
    global ip, last_msg
    last_msg = running_time()
    if line == "PING":
        send("PONG")
    elif line.startswith("S:"):
        parts = line[2:].split(":", 1)
        set_state(parts[0], parts[1] if len(parts) > 1 else "")
    elif line.startswith("T:"):
        scroll(line[2:])
    elif line.startswith("IP:"):
        ip = line[3:]


FAIL_BLINK_MS = 1800   # tre blinkningar: 300 ms på, 300 ms av
SPIN_STEP_MS = 90      # snurran: tid per steg runt kanten (12 steg = ett varv)
SVANS = (9, 6, 3, 1)   # ljusstyrka på huvudet och svansen bakom det


def visa_med_styrka(bild, b):
    # samma bild men med ljusstyrka b (1-9) på alla tända pixlar
    for y in range(5):
        for x in range(5):
            display.set_pixel(x, y, b if bild.get_pixel(x, y) else 0)


def animate(now):
    """Körs ungefär var 40:e ms. Allt räknas från klockan, så ett hack i loopen syns aldrig som ett hopp."""
    global frame
    el = now - state_t0
    frame = el // 100
    if state == "running":
        # mjuk snurra: huvudet tonar in på nästa pixel medan svansen tonar ut, varvet går runt utan skarv
        pos = (el / SPIN_STEP_MS) % len(RING)
        i = int(pos)
        f = pos - i
        n = len(RING)
        ljus = [0] * n
        for k, b in enumerate(SVANS):
            ljus[(i - k) % n] = max(ljus[(i - k) % n], int(round(b - (b - (SVANS[k + 1] if k + 1 < len(SVANS) else 0)) * f)))
        ljus[(i + 1) % n] = max(ljus[(i + 1) % n], int(round(9 * f)))
        display.clear()
        for k in range(n):
            if ljus[k]:
                x, y = RING[k]
                display.set_pixel(x, y, ljus[k])
    elif state == "degraded":
        # utropstecknet pulserar tre lugna andetag (1,4 s vardera) och står sedan still
        if el < 3 * 1400:
            b = int(round(5 + 4 * math.cos(2 * math.pi * el / 1400)))
            visa_med_styrka(WARN, max(1, min(9, b)))
        else:
            display.show(WARN)
    elif state == "failed":
        # först blinkar X:et tre gånger, sedan står det still (orsaken rullar emellan)
        if el < FAIL_BLINK_MS:
            display.show(FAIL if (el // 300) % 2 == 0 else Image())
        else:
            display.show(FAIL)
    elif state == "nolink":
        # ingen kabel: en droppe i mitten som andas (tonar upp och ner), Pin lever
        b = int(4.5 + 4.5 * math.sin(frame / 3.2))
        display.clear()
        display.set_pixel(2, 2, max(1, min(9, b)))
    elif state == "link":
        # kontakt med nätverk eller dator: ringar på vattnet som växer utåt
        t = frame % 20
        r = t * 0.35
        for y in range(5):
            for x in range(5):
                d = math.sqrt((x - 2) ** 2 + (y - 2) ** 2)
                b = (9 - abs(d - r) * 9) * max(0, 1 - r / 3.2)
                display.set_pixel(x, y, max(0, min(9, int(b))))
    elif state == "export":
        display.show(DOWN if frame % 10 < 7 else Image())
    elif state == "unknown":
        # en liten våg som guppar sakta: micro:biten väntar på Pin
        display.clear()
        fas = frame / 3
        for x in range(5):
            y = 2 + int(round(math.sin(fas + x * 1.2) * 1.4))
            display.set_pixel(x, max(0, min(4, y)), 6)
            if y + 1 <= 4:
                display.set_pixel(x, y + 1, 2)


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
        else:
            send("BTN:AB")
        button_a.was_pressed()
        button_b.was_pressed()
    elif a:
        send("BTN:A")
    elif b:
        send("BTN:B")
        if ip:
            scroll(ip)
        else:
            scroll("ingen IP")

    # hör vi inget från Pin på 30 s: tillbaka till vågen
    if running_time() - last_msg > 30000 and state != "unknown":
        state = "unknown"
        audio.stop()
        display.clear()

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
