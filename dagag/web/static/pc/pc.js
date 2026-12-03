/* D.A.G.A.G. datorläge – webbsidan.
   Tillståndsmaskin: FRÅGA -> (MENY) -> LADDA NER -> ÖPPNA FILEN -> VÄNTAR -> RAPPORT, plus AVBRUTEN.
   All data från servern sätts in med textContent / setAttribute (aldrig innerHTML).
   Förhandsvisning utan server: lägg till ?demo=1 i adressen (se längst ned). */
'use strict';

/* ================= Demodata (förminskad kopia av D.U.B.A.R.-demons results.json) ================= */
const DEMO = {
 "tool": "DUBAR",
 "version": "1.4",
 "language": "en",
 "computer": "DEMO-PC01",
 "symptoms": [
  "all"
 ],
 "overall": "Error",
 "facts": {
  "Computer": "DEMO-PC01",
  "Manufacturer": "ASUSTeK COMPUTER INC.",
  "Model": "ROG G700TF",
  "Type": "Desktop",
  "Windows": "Microsoft Windows 11 Home (10.0.26200, build 26200)",
  "BIOS": "9008 (2025-01-20)",
  "Last boot": "2026-11-11 16:32",
  "RAM": "32 GB",
  "Entra join": "AzureAdJoined=NO, DomainJoined=NO, WorkplaceJoined=YES, Tenant="
 },
 "most_likely_cause": [],
 "findings": [
  {
   "status": "Error",
   "area": "Audio",
   "title": "Sound is muted: Speakers/headphones (playback)",
   "text": "The default device PHL 243B9 (NVIDIA High Definition Audio) is muted.",
   "fix": "Click the sound icon at the bottom right and unmute, or press the mute key.",
   "details": "",
   "tags": [
    "audio",
    "office"
   ],
   "weight": 10,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "Warning",
   "area": "Updates",
   "title": "Pending updates",
   "text": "3 update(s) pending, of which 2 driver(s).",
   "fix": "Settings > Windows Update > Check for updates. Drivers are under Advanced options > Optional updates. Restart afterwards.",
   "details": "Security Intelligence Update for Microsoft Defender Antivirus - KB2267602 (Version 1.463.342.0) - Current Channel (Broad)\n[Driver] ASUSTeK COMPUTER INC. Firmware Driver Update (10.1.2.9046)\n[Driver] Microsoft Corporation AudioProcessingObject Driver Update (1.0.4.55794)",
   "tags": [
    "audio",
    "display",
    "keys",
    "slow"
   ],
   "weight": 9,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "Warning",
   "area": "Sign-in and management",
   "title": "Management works locally",
   "text": "Last sync/activity 2026-06-11 00:12 (3,830 hours ago).",
   "fix": "",
   "details": "LastSync=2026-06-11 00:12",
   "tags": [
    "signin",
    "office"
   ],
   "weight": 8,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "Warning",
   "area": "System",
   "title": "A restart is pending",
   "text": "Windows is waiting for a restart to finish: files replaced at restart. Drivers and updates are not fully installed until then.",
   "fix": "Save your work and choose Start > Power > Update and restart / Restart.",
   "details": "",
   "tags": [
    "audio",
    "display",
    "keys",
    "network",
    "printer",
    "office",
    "slow",
    "signin",
    "bluetooth",
    "camera"
   ],
   "weight": 8,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "Warning",
   "area": "Manufacturer",
   "title": "MyASUS",
   "text": "Not found. ASUS app for drivers and updates. Without it the Fn keys for sound and brightness often don't work, even when the sliders in Windows do.",
   "fix": "Open MyASUS > Customer Support > Live Update and install everything. No MyASUS? Get it from the Microsoft Store or asus.com/support for the model ROG G700TF.",
   "details": "",
   "tags": [
    "keys",
    "display",
    "audio"
   ],
   "weight": 5,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "Warning",
   "area": "Security",
   "title": "BitLocker on C:",
   "text": "Protection: Off, encryption: FullyDecrypted (0 %).",
   "fix": "",
   "details": "",
   "tags": [],
   "weight": 5,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "OK",
   "area": "Performance",
   "title": "Load right now",
   "text": "Programs are using about 2 % of the CPU. Free memory: 55 %. Top: System (CPU) and chrome (memory).",
   "fix": "",
   "details": "CPU (last 3 s):\n  System: 0.4 %\n  AsusFanControlService: 0.4 %\n  chrome: 0.3 %\n  ArmouryCrate.Service: 0.2 %\n  Illustrator: 0.1 %\n  Aac3572MbHal_x86: 0.1 %\n  svchost: 0.1 %\n  ArmouryCrate.UserSessionHelper: 0.1 %\n\nMemory:\n  chrome: 2341 MB\n  Memory Compression: 2021 MB\n  svchost: 1243 MB\n  Slack: 1022 MB\n  Illustrator: 662 MB\n  msedgewebview2: 627 MB\n  OneDrive: 483 MB\n  CEPHtmlEngine: 458 MB",
   "tags": [
    "slow"
   ],
   "weight": 7,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "Info",
   "area": "Printers",
   "title": "Installed printers",
   "text": "4 printer(s). Default: PRINTER-01 (HP Color LaserJet MFP M277dw)",
   "fix": "",
   "details": "OneNote (Desktop) - port nul:, status 3, offline: False\nPRINTER-01 (HP Color LaserJet MFP M277dw) [default] - port WSD-00000000-0000-0000-0000-000000000000, status 3, offline: False\nMicrosoft Print to PDF - port PORTPROMPT:, status 3, offline: False\nAdobe PDF - port Documents\\*.pdf, status 3, offline: False",
   "tags": [],
   "weight": 5,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "OK",
   "area": "Security",
   "title": "Secure Boot",
   "text": "On.",
   "fix": "",
   "details": "",
   "tags": [],
   "weight": 5,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "OK",
   "area": "Security",
   "title": "Firewall",
   "text": "The firewall is on for all profiles.",
   "fix": "",
   "details": "",
   "tags": [],
   "weight": 5,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  },
  {
   "status": "OK",
   "area": "Security",
   "title": "Microsoft Defender Antivirus",
   "text": "Real-time protection: on. Virus definitions are 0 days old.",
   "fix": "",
   "details": "",
   "tags": [],
   "weight": 5,
   "needs_admin": false,
   "applies_to": null,
   "not_applicable": false
  }
 ],
 "detected": {
  "identity": "entra_registered",
  "management": "other",
  "device": "desktop",
  "management_server": "Deploy Authority",
  "cloud": [
   "m365"
  ]
 },
 "ladders": [
  {
   "id": "network",
   "title": "Network",
   "failed_at": null,
   "cause": null,
   "unknown_cause": false,
   "related": [],
   "steps": [
    {
     "id": "net.1",
     "title": "Network adapter up",
     "status": "ok",
     "text": "Using WiFi (Wi-Fi).",
     "raw": "Judged: WiFi (Realtek 8851BE Wireless LAN WiFi 6 PCI-E NIC), default route metric 55\nOther adapters: Ethernet (Realtek PCIe 2.5GbE Family Controller, Disconnect"
    },
    {
     "id": "net.2",
     "title": "Connected",
     "status": "ok",
     "text": "Connected to the Wi-Fi network OFFICE-WIFI, signal 100 %.",
     "raw": "SSID OFFICE-WIFI, signal 100 %"
    },
    {
     "id": "net.3",
     "title": "Valid IP address",
     "status": "ok",
     "text": "Valid IP address 192.168.1.45.",
     "raw": "WiFi: IPv4 192.168.1.45/23, AddressState Preferred, PrefixOrigin Dhcp"
    },
    {
     "id": "net.4",
     "title": "Router answers",
     "status": "ok",
     "text": "The router 192.168.1.1 answers.",
     "raw": "Gateway 192.168.1.1, MAC AA-BB-CC-00-11-22, ping not used"
    },
    {
     "id": "net.5",
     "title": "Name lookup (DNS)",
     "status": "ok",
     "text": "DNS works.",
     "raw": "www.msftconnecttest.com: OK"
    },
    {
     "id": "net.6",
     "title": "Reaches the internet",
     "status": "ok",
     "text": "The internet answers.",
     "raw": "http://www.msftconnecttest.com/connecttest.txt: HTTP 200 (expected)"
    },
    {
     "id": "net.7",
     "title": "Reaches the organization's services",
     "status": "ok",
     "text": "All known services respond.",
     "raw": "Sign-in (Entra) (login.microsoftonline.com): OK\nOutlook (outlook.office365.com): OK\nTeams (teams.microsoft.com): OK\nSharePoint/OneDrive (www.office.com): OK\nInt"
    }
   ]
  },
  {
   "id": "identity",
   "title": "Sign-in and management",
   "failed_at": null,
   "cause": null,
   "unknown_cause": false,
   "related": [],
   "steps": [
    {
     "id": "id.1",
     "title": "Signed-in account",
     "status": "ok",
     "text": "Signed in as DEMO-PC01\\User (Entra registered).",
     "raw": "RunAs=DEMO-PC01\\User; type=entra_registered"
    },
    {
     "id": "id.2",
     "title": "Joined to an organization",
     "status": "ok",
     "text": "Microsoft Entra registered: the work account is added under Access work or school (typical for personal devices and Windows Home).",
     "raw": "AzureAdJoined=NO; DomainJoined=NO; WorkplaceJoined=YES; Tenant="
    },
    {
     "id": "id.3",
     "title": "Managed centrally",
     "status": "ok",
     "text": "Managed by MDM (unknown vendor) (Deploy Authority).",
     "raw": "management=other; server=Deploy Authority"
    },
    {
     "id": "id.4",
     "title": "Management works locally",
     "status": "warn",
     "text": "Last sync/activity 2026-06-11 00:12 (3,830 hours ago).",
     "raw": "LastSync=2026-06-11 00:12"
    },
    {
     "id": "id.5",
     "title": "Sign-in to the cloud works",
     "status": "n/a",
     "text": "No cloud sign-in token is judged for this account type (the SSO/PRT fields do not apply).",
     "raw": "AzureAdPrt=NO; ClockDiff=1s"
    }
   ]
  }
 ],
 "not_checked": [
  {
   "what": "Compliance and Conditional Access",
   "reason": "cloud",
   "text": "Decided in the cloud, check the management portal."
  }
 ]
};

/* ================= Texter ================= */
const UI = {
  sv: {
    subtitle: 'Diagnostic And General Administration Grid',
    tabAsk: 'D.A.G.A.G.', tabMenu: 'VAD STRULAR?', tabDl: 'LADDA NER', tabCmd: 'KÖR KOMMANDOT', tabOpen: 'ÖPPNA FILEN', tabWait: 'VÄNTAR', tabCancel: 'AVBRUTEN',
    askLead: 'D.A.G.A.G. vill kolla den här datorn.',
    askReads: 'Det som läses: ljud, bild, tangenter, nätverk, skrivare, Teams/Outlook/OneDrive, prestanda och minne, inloggning, Bluetooth, kamera, säkerhet och uppdateringar.',
    askRuns: 'Det är programmet Diagnostic Utility Before Admin Resolution (D.U.B.A.R.) som körs på datorn. Det bara läser.',
    askSafe: 'Ingenting ändras. Resultatet sparas bara på D.A.G.A.G.',
    approve: 'GODKÄNN', cancel: 'AVBRYT', pick: 'Välj vad som strular (valfritt)',
    picked: 'Vald koll: ', allPicked: 'Hela kollen', osLabel: 'Datorn är:',
    cancelled: 'Okej, inget har hänt.', cancelledSub: 'Inget har skickats och ingen fil har skapats.', restart: 'BÖRJA OM',
    menuHint: '↑↓ flytta · MELLANSLAG välj · ENTER klar · ESC tillbaka · M ljud',
    menuWhen: 'NÄR BÖRJADE DET?', menuDone: 'KLAR',
    whenToday: 'IDAG', whenYesterday: 'IGÅR', whenWeek: 'DENNA VECKA', whenUnsure: 'VET INTE',
    barAsk: 'D.A.G.A.G. läser bara. Inget ändras på datorn.',
    starting: 'Förbereder…', errStart: 'Det gick inte att starta. Kolla att kabeln sitter i och försök igen.',
    errExpired: 'Tiden gick ut innan filen kördes. Börja om, det går fort.',
    errReport: 'Det gick inte att hämta rapporten. Försök igen.',
    dlHead: 'Filen laddas ner', dlFile: 'Filen heter dagag-start.cmd. Den hämtar D.U.B.A.R. från D.A.G.A.G. och kör den.',
    dlAgain: 'LADDA NER IGEN', dlNext: 'NÄSTA',
    dlEdge: 'Edge: en ruta med nedladdningar dyker upp uppe till höger. Filen syns där.',
    dlChrome: 'Chrome: nedladdningsikonen (pil nedåt) uppe till höger lyser till. Klicka på den.',
    dlFirefox: 'Firefox: en pil dyker upp uppe till höger i verktygsfältet. Klicka på den.',
    dlOther: 'Titta efter en nedladdningsruta i webbläsaren, eller öppna mappen Hämtade filer.',
    dlKeepH: 'Står det att filen inte laddas ner ofta?',
    dlKeep: 'Det är normalt, filen är ny. Välj Behåll.',
    dlSketch: 'Så här kan det se ut. Din webbläsare kan se lite annorlunda ut.',
    keepWord: 'Behåll', removeWord: 'Ta bort', dlTitle: 'Nedladdningar', dlTitleFx: 'Hämtningar', dlRare: 'Den laddas inte ner ofta.',
    openHead: 'Öppna filen',
    openHow: 'Klicka på dagag-start.cmd i nedladdningsrutan, eller dubbelklicka på den i mappen Hämtade filer.',
    openBlack: 'Ett svart fönster öppnas. Stäng det inte. Det visar vad som händer och är klart av sig självt.',
    warnH: 'Rutan "Öppna fil – säkerhetsvarning"',
    warnT: 'Windows frågar om du vill köra filen, eftersom den kommer från nätet. Knappen heter Kör.',
    smartH: 'Rutan "Windows skyddade datorn" (SmartScreen)',
    smartT: 'Windows känner inte igen filen. Är det en jobbdator? Fråga IT innan du kör den. Är det din egen dator och det var du som startade det här: Mer information, sedan Kör ändå.',
    openNext: 'JAG HAR ÖPPNAT FILEN',
    cmdHead: 'Kopiera kommandot', cmdCopy: 'KOPIERA', cmdCopied: 'KOPIERAT', cmdNext: 'JAG HAR KÖRT DET',
    cmdMac: 'Öppna Terminal: tryck Cmd+Mellanslag, skriv Terminal och tryck Enter.',
    cmdLinux: 'Öppna Terminal (ofta Ctrl+Alt+T).',
    cmdPaste: 'Klistra in raden och tryck Enter.',
    cmdWork: 'Är det en jobbdator? Fråga IT innan du kör den.',
    waitHead: 'D.U.B.A.R. kollar datorn', waitWaiting: 'Väntar på att filen ska öppnas…',
    waitRunning: 'D.U.B.A.R. kör… det tar runt en minut.', waitKeep: 'Låt det svarta fönstret vara öppet.',
    waitStuck: 'Har du öppnat filen?', waitStuckT: 'Det har gått en stund och inget har startat än.', waitShow: 'VISA STEGEN IGEN',
    waitLost: 'Tappade kontakten med D.A.G.A.G. Försöker igen…',
    barWait: 'Väntar på D.U.B.A.R.…', back: 'TILLBAKA', esc: 'ESC',
    /* rapporten (språk enligt results.language) */
    rTabs: ['STATUS', 'FYND', 'STEGAR', 'SYSTEM', 'TILL IT', 'KABELN'],
    rOK: 'ALLT SER BRA UT', rWarning: 'VARNINGAR HITTADE', rError: 'PROBLEM HITTADE',
    rErrs: n => n + (n === 1 ? ' FEL' : ' FEL'), rWarns: n => n + (n === 1 ? ' VARNING' : ' VARNINGAR'), rInfo: n => n + ' INFO', rOk: n => n + ' OK',
    rNotChecked: n => '· ' + n + ' EJ KOLLAT',
    rCause: 'TROLIGASTE ORSAKEN', rNoCause: 'Inga fel eller varningar hittades.',
    sayError: 'Oj. Börja med nummer 1, den förklarar problemet bäst.',
    sayWarning: 'Inget är trasigt, men några saker är värda att titta på.',
    sayOK: 'Det ser bra ut! Inget här förklarar problemet.',
    rAll: 'ALLA', rSt: { Error: 'FEL', Warning: 'VARNING', Info: 'INFO', OK: 'OK', 'Needs admin': 'KRÄVER ADMIN' },
    rNeedsAdmin: ' · KRÄVER ADMIN', rStatus: 'STATUS: ', rFound: 'VAD VI HITTADE', rDo: 'VAD DU KAN GÖRA', rTech: 'TEKNISKA DETALJER', rFor: 'GÄLLER', rGeneral: 'allmänt',
    rNothing: 'Inget här.',
    rLadder: 'STEG-FÖR-STEG', rBreaks: ' · BRYTS VID ', rNoBreak: ' · INGET BROTT', rNoLadders: 'Inga stegar i den här rapporten.',
    rThisPc: 'DEN HÄR DATORN', rSetup: 'SÅ ÄR DEN INSTÄLLD', rIdentity: 'Identitet', rMgmt: 'Hantering', rDevice: 'Typ', rCloud: 'Moln',
    rSumTitle: 'SAMMANFATTNING · klistra in i ärendet', rCopy: 'KOPIERA', rCopied: 'KOPIERAT ✔',
    rDlSum: 'LADDA NER SAMMANFATTNING.TXT', rDlJson: 'LADDA NER RESULTS.JSON',
    rSumHead: (pc) => 'Felsökning av ' + pc, rResult: 'Resultat', rNotCheckedH: 'Inte kollat:', rDo2: 'Gör så här: ',
    rCableTitle: 'KABELN', rPc: 'DATORN', rBox: 'D.A.G.A.G.', rSpeed: 'Hastighet', rDuplex: 'Duplex', rPcIp: 'Datorns adress', rBoxIp: 'D.A.G.A.G.:s adress', rUnknown: 'okänt',
    rFull: 'full', rHalf: 'halv', rLinkLine: 'Kabeln mellan datorn och D.A.G.A.G.',
    rCableGood: 'Kabeln fungerar bra.', rCableSlow: 'Kabeln går långsamt. Prova en annan kabel eller ett annat uttag.', rCableHalf: 'Kabeln kör halv duplex, det tyder på en dålig kabel eller kontakt. Prova en annan kabel.', rCableUnk: 'Det gick inte att läsa av hastigheten på kabeln.',
    rCableApipa: 'Adresser som börjar på 169.254 är helt normala när två enheter kopplas ihop direkt utan router. Datorn och D.A.G.A.G. hittade varandra.',
    rBarHint: 'ESC NY KOLL', rBarHealth: 'HÄLSA',
    sound: 'LJUD', on: 'PÅ', off: 'AV', tab: 'flik',
    sym: {
      audio: ['Ljud', 'Inget ljud, fel utgång, mikrofonen hörs inte.'],
      display: ['Bild / ljusstyrka', 'Ljusstyrkan ändras inte, problem med extern skärm.'],
      keys: ['Tangenter / Fn-tangenter', 'Volym, ljusstyrka eller andra Fn-tangenter gör inget.'],
      network: ['Nätverk / Wi-Fi / internet', 'Inget internet, Wi-Fi tappar, når inte jobbets tjänster.'],
      printer: ['Skrivare', 'Kan inte skriva ut, skrivaren saknas eller är offline.'],
      office: ['Teams / Outlook / OneDrive', 'Microsoft 365-appar fungerar inte, synkproblem.'],
      slow: ['Långsam dator', 'Allt går segt, fläktarna går, program hänger sig.'],
      signin: ['Inloggning / MFA', 'Kan inte logga in, MFA-frågor, ingen åtkomst.'],
      bluetooth: ['Bluetooth / headset', 'Headset kopplas inte eller ger inget ljud.'],
      camera: ['Kamera / webbkamera', 'Kameran syns inte i Teams eller är svart.'],
      all: ['Hela kollen (allt)', 'Kör alla kontroller. Tar runt en minut.']
    }
  },
  en: {
    subtitle: 'Diagnostic And General Administration Grid',
    tabAsk: 'D.A.G.A.G.', tabMenu: 'WHAT IS NOT WORKING?', tabDl: 'DOWNLOAD', tabCmd: 'RUN THE COMMAND', tabOpen: 'OPEN THE FILE', tabWait: 'WAITING', tabCancel: 'CANCELLED',
    askLead: 'D.A.G.A.G. wants to check this computer.',
    askReads: 'What it reads: sound, display, keys, network, printers, Teams/Outlook/OneDrive, performance and memory, sign-in, Bluetooth, camera, security and updates.',
    askRuns: 'A program called Diagnostic Utility Before Admin Resolution (D.U.B.A.R.) runs on the computer. It only reads.',
    askSafe: 'Nothing is changed. The result is only saved on D.A.G.A.G.',
    approve: 'APPROVE', cancel: 'CANCEL', pick: 'Pick what is not working (optional)',
    picked: 'Selected: ', allPicked: 'Full check', osLabel: 'This computer is:',
    cancelled: 'OK, nothing has happened.', cancelledSub: 'Nothing was sent and no file was created.', restart: 'START OVER',
    menuHint: '↑↓ move · SPACE select · ENTER done · ESC back · M sound',
    menuWhen: 'WHEN DID IT START?', menuDone: 'DONE',
    whenToday: 'TODAY', whenYesterday: 'YESTERDAY', whenWeek: 'THIS WEEK', whenUnsure: 'NOT SURE',
    barAsk: 'D.A.G.A.G. only reads. Nothing is changed on the computer.',
    starting: 'Getting ready…', errStart: 'Could not start. Check that the cable is plugged in and try again.',
    errExpired: 'Time ran out before the file was run. Start over, it is quick.',
    errReport: 'Could not fetch the report. Try again.',
    dlHead: 'The file is downloading', dlFile: 'The file is called dagag-start.cmd. It fetches D.U.B.A.R. from D.A.G.A.G. and runs it.',
    dlAgain: 'DOWNLOAD AGAIN', dlNext: 'NEXT',
    dlEdge: 'Edge: a box with downloads appears at the top right. The file is listed there.',
    dlChrome: 'Chrome: the download icon (arrow down) at the top right lights up. Click it.',
    dlFirefox: 'Firefox: an arrow appears at the top right of the toolbar. Click it.',
    dlOther: 'Look for a download box in the browser, or open the Downloads folder.',
    dlKeepH: 'Does it say the file is not commonly downloaded?',
    dlKeep: 'That is normal, the file is new. Choose Keep.',
    dlSketch: 'This is roughly how it looks. Your browser may look a little different.',
    keepWord: 'Keep', removeWord: 'Delete', dlTitle: 'Downloads', dlTitleFx: 'Downloads', dlRare: 'Not commonly downloaded.',
    openHead: 'Open the file',
    openHow: 'Click dagag-start.cmd in the download box, or double-click it in the Downloads folder.',
    openBlack: 'A black window opens. Do not close it. It shows what is going on and finishes by itself.',
    warnH: 'The "Open File – Security Warning" box',
    warnT: 'Windows asks if you want to run the file because it came from the internet. The button is called Run.',
    smartH: 'The "Windows protected your PC" box (SmartScreen)',
    smartT: 'Windows does not recognise the file. Is this a work computer? Ask IT before you run it. If it is your own computer and you started this yourself: More info, then Run anyway.',
    openNext: 'I HAVE OPENED THE FILE',
    cmdHead: 'Copy the command', cmdCopy: 'COPY', cmdCopied: 'COPIED', cmdNext: 'I HAVE RUN IT',
    cmdMac: 'Open Terminal: press Cmd+Space, type Terminal and press Enter.',
    cmdLinux: 'Open Terminal (often Ctrl+Alt+T).',
    cmdPaste: 'Paste the line and press Enter.',
    cmdWork: 'Is this a work computer? Ask IT before you run it.',
    waitHead: 'D.U.B.A.R. is checking the computer', waitWaiting: 'Waiting for the file to be opened…',
    waitRunning: 'D.U.B.A.R. is running… it takes about a minute.', waitKeep: 'Leave the black window open.',
    waitStuck: 'Have you opened the file?', waitStuckT: 'It has been a while and nothing has started yet.', waitShow: 'SHOW THE STEPS AGAIN',
    waitLost: 'Lost contact with D.A.G.A.G. Trying again…',
    barWait: 'Waiting for D.U.B.A.R.…', back: 'BACK', esc: 'ESC',
    rTabs: ['STATUS', 'FINDINGS', 'LADDERS', 'SYSTEM', 'HAND-OFF', 'CABLE'],
    rOK: 'ALL GOOD', rWarning: 'WARNINGS FOUND', rError: 'PROBLEMS FOUND',
    rErrs: n => n + (n === 1 ? ' ERROR' : ' ERRORS'), rWarns: n => n + (n === 1 ? ' WARNING' : ' WARNINGS'), rInfo: n => n + ' INFO', rOk: n => n + ' OK',
    rNotChecked: n => '· ' + n + ' NOT CHECKED',
    rCause: 'MOST LIKELY CAUSE', rNoCause: 'No errors or warnings were found.',
    sayError: 'Uh-oh. Start with #1, it explains the problem best.',
    sayWarning: 'Nothing broken, but a few things to look at.',
    sayOK: 'Looks good! Nothing here explains the problem.',
    rAll: 'ALL', rSt: { Error: 'ERROR', Warning: 'WARNING', Info: 'INFO', OK: 'OK', 'Needs admin': 'NEEDS ADMIN' },
    rNeedsAdmin: ' · NEEDS ADMIN', rStatus: 'STATUS: ', rFound: 'WHAT WE FOUND', rDo: 'WHAT TO DO', rTech: 'TECHNICAL DETAILS', rFor: 'RELEVANT FOR', rGeneral: 'general',
    rNothing: 'Nothing here.',
    rLadder: 'LADDER', rBreaks: ' · BREAKS AT ', rNoBreak: ' · NO BREAK', rNoLadders: 'No ladders in this report.',
    rThisPc: 'THIS COMPUTER', rSetup: 'HOW IT IS SET UP', rIdentity: 'Identity', rMgmt: 'Management', rDevice: 'Device type', rCloud: 'Cloud',
    rSumTitle: 'SUMMARY · paste into the ticket', rCopy: 'COPY', rCopied: 'COPIED ✔',
    rDlSum: 'DOWNLOAD SUMMARY.TXT', rDlJson: 'DOWNLOAD RESULTS.JSON',
    rSumHead: (pc) => 'Troubleshooting ' + pc, rResult: 'Result', rNotCheckedH: 'Not checked:', rDo2: 'What to do: ',
    rCableTitle: 'THE CABLE', rPc: 'THE COMPUTER', rBox: 'D.A.G.A.G.', rSpeed: 'Speed', rDuplex: 'Duplex', rPcIp: "Computer's address", rBoxIp: "D.A.G.A.G.'s address", rUnknown: 'unknown',
    rFull: 'full', rHalf: 'half', rLinkLine: 'Cable between the computer and D.A.G.A.G.',
    rCableGood: 'The cable works fine.', rCableSlow: 'The cable is slow. Try another cable or another port.', rCableHalf: 'The cable runs half duplex, which points to a bad cable or connector. Try another cable.', rCableUnk: 'Could not read the speed of the cable.',
    rCableApipa: 'Addresses starting with 169.254 are completely normal when two devices are connected directly without a router. The computer and D.A.G.A.G. found each other.',
    rBarHint: 'ESC NEW CHECK', rBarHealth: 'HEALTH',
    sound: 'SOUND', on: 'ON', off: 'OFF', tab: 'tab',
    sym: {
      audio: ['Sound', 'No sound, wrong output device, microphone not picked up.'],
      display: ['Brightness / display', 'Brightness does not change, external monitor problems.'],
      keys: ['Fn keys / hotkeys', 'Volume, brightness or other Fn keys do nothing.'],
      network: ['Network / Wi-Fi / internet', 'No internet, Wi-Fi drops, cannot reach company services.'],
      printer: ['Printer', 'Cannot print, printer missing or offline.'],
      office: ['Teams / Outlook / OneDrive', 'Microsoft 365 apps not working, sync problems.'],
      slow: ['Slow computer', 'Everything is slow, fans running, programs hang.'],
      signin: ['Sign-in / MFA / access', 'Cannot sign in, MFA prompts, no access to company resources.'],
      bluetooth: ['Bluetooth / headset', 'Headset will not pair or has no sound.'],
      camera: ['Camera / webcam', 'Camera not found in Teams or shows black.'],
      all: ['Full check (everything)', 'Runs every check. Takes about a minute.']
    }
  }
};
const SYM_KEYS = ['audio', 'display', 'keys', 'network', 'printer', 'office', 'slow', 'signin', 'bluetooth', 'camera', 'all'];
const WHEN_KEYS = [['today', 'whenToday'], ['yesterday', 'whenYesterday'], ['week', 'whenWeek'], ['', 'whenUnsure']];

/* t('nyckel') = text på UI-språket. rt('nyckel') = text på rapportens språk (results.language). */
const S = {
  demo: false, lang: 'sv', rlang: 'sv', info: null, os: 'windows', browser: 'other',
  symptoms: new Set(['all']), when: '', symCur: 10,
  view: '', primary: null, back: null, msg: '', busy: false,
  start: null, token: null, pollTimer: null, pollFail: 0, pstate: 'waiting', waitSince: 0, demoT0: 0,
  report: null, F: [], fsel: 0, ffilter: 'All', rtab: 0, overall: 'OK', demoOverall: 'Error'
};
const t = (k) => (UI[S.lang][k] !== undefined ? UI[S.lang][k] : UI.en[k]);
const rt = (k) => (UI[S.rlang][k] !== undefined ? UI[S.rlang][k] : UI.en[k]);

/* ================= DOM-hjälpare (ingen innerHTML) ================= */
/* h('div', {class:'x', href:'…', onclick:fn}, barn…) – barn är noder eller text (text blir textnod) */
function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  if (props) for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  for (const c of kids.flat(Infinity)) {
    if (c == null || c === false) continue;
    e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return e;
}
const $ = (s) => document.querySelector(s);
const sp = (cls, txt) => h('span', { class: cls }, txt);
const mascot = (pose, cls) => h('img', { class: 'mascot' + (cls ? ' ' + cls : ''), src: '/pc/static/img/dagag-' + pose + '.png', alt: '', width: '400', height: '300' });

/* ================= Skalning av scenen (som demon) ================= */
const stage = $('#stage');
function fit() { stage.style.transform = 'scale(' + Math.min(innerWidth / 1300, innerHeight / 820) + ')'; }
addEventListener('resize', fit); fit();

/* ================= Ljud (av som standard, M växlar) ================= */
let AC = null, soundOn = false;
function beep(f = 900, d = .03, v = .04, type = 'square') {
  if (!soundOn) return;
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)();
    const o = AC.createOscillator(), g = AC.createGain();
    o.type = type; o.frequency.value = f; g.gain.value = v;
    o.connect(g); g.connect(AC.destination); o.start();
    g.gain.exponentialRampToValueAtTime(.0001, AC.currentTime + d); o.stop(AC.currentTime + d + .01);
  } catch (e) { /* inget ljud, inget problem */ }
}
const tick = () => beep(1400, .015, .025);

/* ================= Klocka ================= */
function clockText() {
  const d = new Date();
  return d.toLocaleDateString(S.lang === 'sv' ? 'sv-SE' : 'en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).toUpperCase() + '  ' + d.toTimeString().slice(0, 5);
}
setInterval(() => { document.querySelectorAll('.clock').forEach(e => { e.textContent = clockText(); }); }, 1000);
const soundLabel = () => t('sound') + ' ' + (soundOn ? t('on') : t('off')) + ' [M]';
function updateSoundLabels() { document.querySelectorAll('.snd').forEach(e => { e.textContent = soundLabel(); }); }

/* ================= API ================= */
async function api(path, opts) {
  if (S.demo) return demoApi(path, opts);
  const r = await fetch(path, Object.assign({ credentials: 'same-origin', cache: 'no-store' }, opts || {}));
  if (!r.ok) { const e = new Error('HTTP ' + r.status); e.status = r.status; throw e; }
  return r.json();
}

/* ================= Gemensamma delar av skärmarna ================= */
function tabsBar(label) { return h('div', { class: 'tabs' }, h('div', { class: 'tab on' }, label)); }
function statusBar(text) {
  return h('div', { class: 'bar' },
    h('div', null, 'D.A.G.A.G.' + (S.info && S.info.version ? ' v' + S.info.version : '')),
    h('div', { class: 'grow' }, text),
    h('div', { class: 'snd' }, soundLabel()),
    h('div', { class: 'clock' }, clockText()));
}
function setView(name, nodes, primary, back) {
  S.view = name; S.primary = primary || null; S.back = back || null;
  $('#view').replaceChildren(...nodes.flat().filter(x => x != null));
  updateSoundLabels();
}
const btn = (label, fn, cls, primary) => h('button', { class: 'btn' + (cls ? ' ' + cls : ''), type: 'button', 'data-primary': primary ? '1' : null, onclick: fn }, label);

/* ================= Skärm 1: FRÅGA ================= */
function pickedText() {
  if (S.symptoms.has('all')) return t('allPicked');
  return SYM_KEYS.filter(k => S.symptoms.has(k)).map(k => t('sym')[k][0]).join(', ');
}
const OS_POSE = { windows: 'happy', mac: 'confident', linux: 'arrogant' };
const screenEl = $('#screen');
screenEl.addEventListener('animationend', (e) => { if (e.animationName === 'crtflick') screenEl.classList.remove('crt'); });
function crtFlicker() { screenEl.classList.remove('crt'); void screenEl.offsetWidth; screenEl.classList.add('crt'); }
function viewAsk() {
  const pose = S.msg ? 'confused' : (OS_POSE[S.os] || 'happy');
  const osRow = h('div', { class: 'osrow' }, t('osLabel'),
    ['windows', 'mac', 'linux'].map(o => h('button', {
      type: 'button', class: S.os === o ? 'on' : '', onclick: (e) => { const same = S.os === o; S.os = o; e.currentTarget.blur(); viewAsk(); tick(); if (!same) crtFlicker(); }
    }, o === 'mac' ? 'Mac' : o === 'linux' ? 'Linux' : 'Windows')));
  setView('ask', [
    tabsBar(t('tabAsk')),
    h('div', { class: 'flow' },
      h('div', null,
        h('h1', null, 'D.A.G.A.G.'), h('h2', null, t('subtitle')),
        S.msg ? h('div', { class: 'msg amber' }, '▲ ' + S.msg) : null,
        h('div', { class: 'lead' }, t('askLead')),
        h('p', { class: 'dim' }, t('askReads')),
        h('p', null, t('askRuns')),
        h('p', null, t('askSafe')),
        h('div', { class: 'btnrow' },
          btn('▶ ' + t('approve'), approve, 'big', true), btn(t('cancel'), cancelAsk, 'big sec'),
          h('a', { class: 'link', href: '#', onclick: (e) => { e.preventDefault(); viewMenu(); } }, t('pick'))),
        h('div', { class: 'hint' }, t('picked') + pickedText() + (S.when ? ' · ' + t(WHEN_KEYS.find(w => w[0] === S.when)[1]) : '')),
        osRow),
      h('div', { class: 'side' }, mascot(pose))),
    statusBar(t('barAsk'))
  ], approve, cancelAsk);
}
function cancelAsk() { viewCancelled(); }
function viewCancelled() {
  S.msg = '';
  setView('cancelled', [
    tabsBar(t('tabCancel')),
    h('div', { class: 'flow' },
      h('div', null, h('div', { class: 'lead', style: 'margin-top:60px;font-size:54px' }, t('cancelled')), h('p', { class: 'dim' }, t('cancelledSub')),
        h('div', { class: 'btnrow' }, btn('▶ ' + t('restart'), toAsk, 'big', true))),
      h('div', { class: 'side' }, mascot('relieved'))),
    statusBar(t('barAsk'))
  ], toAsk, toAsk);
}
function toAsk(msg) { stopPolling(); S.msg = typeof msg === 'string' ? msg : ''; S.busy = false; viewAsk(); }

/* ================= Meny: vad strular? ================= */
function viewMenu() {
  const list = h('div', { class: 'list' });
  const desc = h('div'); const whenRow = h('div', { class: 'when' });
  function draw() {
    list.replaceChildren(...SYM_KEYS.map((k, i) => h('div', { class: 'it' + (i === S.symCur ? ' sel' : ''), onmousemove: () => { if (S.symCur !== i) { S.symCur = i; draw(); tick(); } }, onclick: () => toggleSym(i) },
      h('span', { class: 'box' }, S.symptoms.has(k) ? '[■]' : '[ ]'), h('span', null, String(i + 1).padStart(2, ' ') + '. ' + t('sym')[k][0]))));
    const [n, d] = t('sym')[SYM_KEYS[S.symCur]];
    desc.replaceChildren(h('h3', null, n.toUpperCase()), h('p', { class: 'dim' }, d));
    whenRow.replaceChildren(...WHEN_KEYS.map(([v, k]) => h('button', { type: 'button', class: S.when === v ? 'on' : '', onclick: (e) => { S.when = v; draw(); tick(); } }, t(k))));
  }
  function toggleSym(i) {
    const k = SYM_KEYS[i];
    if (k === 'all') S.symptoms = new Set(['all']);
    else { S.symptoms.delete('all'); S.symptoms.has(k) ? S.symptoms.delete(k) : S.symptoms.add(k); if (!S.symptoms.size) S.symptoms.add('all'); }
    draw(); beep(700, .04);
  }
  S.menuToggle = toggleSym; S.menuDraw = draw;
  draw();
  setView('menu', [
    tabsBar(t('tabMenu')),
    h('div', { class: 'cols' },
      h('div', null, list, h('div', { class: 'hint', style: 'margin-top:8px' }, t('menuHint'))),
      h('div', { class: 'panel' }, desc, h('div', { style: 'margin-top:22px;font-size:26px' }, t('menuWhen')), whenRow,
        mascot('confident'), btn('▶ ' + t('menuDone'), viewAsk, 'big', true))),
    statusBar(t('barAsk'))
  ], viewAsk, viewAsk);
}

/* ================= GODKÄNN: POST /pc/start ================= */
async function approve() {
  if (S.busy) return;
  S.busy = true; S.msg = '';
  try {
    const body = { os: S.os, symptoms: SYM_KEYS.filter(k => S.symptoms.has(k)), start: S.when, lang: S.lang };
    const r = await api('/pc/start', { method: 'POST', headers: { 'X-Dagag': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    S.start = r; S.token = String(r.token || ''); S.pstate = 'waiting'; S.pollFail = 0; S.demoT0 = Date.now();
    S.busy = false;
    viewDownload(true);
    startPolling();
  } catch (e) {
    S.busy = false;
    toAsk(t('errStart'));
  }
}

/* ================= Skärm 2: LADDA NER ================= */
/* Bara en förväntad sökväg från vår egen server får användas som nedladdningslänk. */
function safeDownloadUrl(u) { return /^\/pc\/start\/[A-Za-z0-9_-]+\/dagag-start\.cmd$/.test(String(u || '')) ? String(u) : null; }
function triggerDownload() {
  const u = safeDownloadUrl(S.start && S.start.download_url);
  if (!u || S.demo) return;
  const a = h('a', { href: u, download: 'dagag-start.cmd', class: 'hide' });
  document.body.append(a); a.click(); a.remove();
}
/* Ritad ledtråd: en ruta som liknar webbläsarens nedladdningsbubbla uppe till höger. */
function browserHint(browser) {
  const fx = browser === 'firefox';
  const icoChar = fx ? '↓' : '↓';
  const bar = h('div', { class: 'bbar' }, h('div', { class: 'url' }, 'dagag.local'),
    browser === 'chrome' ? h('div', { class: 'ico' }, '☺') : null,
    h('div', { class: 'ico ring' }, icoChar),
    h('div', { class: 'ico' }, fx ? '≡' : '⋯'));
  const bubble = h('div', { class: 'bub' },
    h('div', { class: 'tt' }, browser === 'edge' ? t('dlTitle').toUpperCase() : fx ? t('dlTitleFx').toUpperCase() : ''),
    h('div', { class: 'fn' }, 'dagag-start.cmd'),
    h('div', { class: 'wr' }, t('dlRare')),
    h('div', { class: 'b2' }, h('span', { class: 'hl' }, t('keepWord')), h('span', null, t('removeWord'))));
  return h('div', null, h('div', { class: 'bwin' }, bar, h('div', { class: 'bpage' }, h('i'), h('i', { style: 'width:70%' }), h('i', { style: 'width:85%' })), bubble), h('div', { class: 'bcap' }, t('dlSketch')));
}
function viewDownload(first) {
  if (first) triggerDownload();
  if (S.os !== 'windows') return viewCommand();
  const how = { edge: t('dlEdge'), chrome: t('dlChrome'), firefox: t('dlFirefox') }[S.browser] || t('dlOther');
  setView('download', [
    tabsBar('1  ' + t('tabDl')),
    h('div', { class: 'flow wide' },
      h('div', null,
        h('h3', null, t('dlHead')),
        h('p', { class: 'dim' }, t('dlFile')),
        h('ul', null, h('li', null, how)),
        h('div', { class: 'notice warn' }, h('b', null, t('dlKeepH')), t('dlKeep')),
        h('div', { class: 'btnrow' }, btn('▶ ' + t('dlNext'), viewOpen, 'big', true),
          h('a', { class: 'link', href: '#', onclick: (e) => { e.preventDefault(); triggerDownload(); } }, t('dlAgain'))),
        h('div', { class: 'hint' }, t('esc') + ' = ' + t('back'))),
      h('div', { class: 'side' }, browserHint(S.browser))),
    statusBar(t('barWait'))
  ], viewOpen, () => toAsk());
}
/* Mac/Linux: kommandot i en ruta med KOPIERA */
function viewCommand() {
  const cmd = String((S.start && S.start.command) || '');
  const cbtn = h('button', { class: 'btn', type: 'button', onclick: async (e) => {
    const b = e.currentTarget;
    try { await navigator.clipboard.writeText(cmd); } catch (err) { const r = document.createRange(); r.selectNodeContents($('.cmd')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); try { document.execCommand('copy'); } catch (e2) { /* markerad, användaren kan kopiera själv */ } }
    b.textContent = t('cmdCopied'); beep(1500, .05);
  } }, t('cmdCopy'));
  setView('download', [
    tabsBar('1  ' + t('tabCmd')),
    h('div', { class: 'flow wide' },
      h('div', null,
        h('h3', null, t('cmdHead')),
        h('div', { class: 'cmd' }, cmd),
        h('div', { class: 'btnrow' }, cbtn),
        h('ol', null, h('li', null, S.os === 'mac' ? t('cmdMac') : t('cmdLinux')), h('li', null, t('cmdPaste')), h('li', null, t('openBlack'))),
        h('div', { class: 'notice warn' }, t('cmdWork')),
        h('div', { class: 'btnrow' }, btn('▶ ' + t('cmdNext'), viewWait, 'big', true))),
      h('div', { class: 'side' }, mascot('confident'))),
    statusBar(t('barWait'))
  ], viewWait, () => toAsk());
}

/* ================= Skärm 3: ÖPPNA FILEN ================= */
function viewOpen() {
  setView('open', [
    tabsBar('2  ' + t('tabOpen')),
    h('div', { class: 'flow wide' },
      h('div', null,
        h('h3', null, t('openHead')),
        h('p', null, t('openHow')),
        h('p', null, t('openBlack')),
        h('div', { class: 'notice' }, h('b', null, t('warnH')), t('warnT')),
        h('div', { class: 'notice warn' }, h('b', null, t('smartH')), t('smartT')),
        h('div', { class: 'btnrow' }, btn('▶ ' + t('openNext'), viewWait, 'big', true), h('span', { class: 'hint' }, t('esc') + ' = ' + t('back')))),
      h('div', { class: 'side' }, browserHint(S.browser))),
    statusBar(t('barWait'))
  ], viewWait, viewDownload);
}

/* ================= Skärm 4: VÄNTAR + polling ================= */
function viewWait() {
  if (S.view !== 'wait') S.waitSince = Date.now();
  setView('wait', [
    tabsBar('3  ' + t('tabWait')),
    h('div', { class: 'flow' },
      h('div', null, h('h3', { class: 'cur', id: 'w-head' }, t('waitHead')), h('p', { id: 'w-text' }), h('div', { class: 'pbar' }, h('i')), h('p', { class: 'dim', id: 'w-keep' }), h('div', { id: 'w-extra' }),
        h('div', { class: 'btnrow' }, btn(t('cancel'), () => toAsk(), 'sec'))),
      h('div', { class: 'side' }, mascot('thoughtful'))),
    statusBar(t('barWait'))
  ], null, () => toAsk());
  updateWait();
}
function updateWait() {
  if (S.view !== 'wait') return;
  const running = S.pstate === 'running';
  $('#w-text').textContent = running ? t('waitRunning') : t('waitWaiting');
  $('#w-keep').textContent = S.pollFail >= 3 ? t('waitLost') : t('waitKeep');
  const extra = $('#w-extra');
  if (!running && Date.now() - S.waitSince > 120000) {
    extra.replaceChildren(h('div', { class: 'notice warn' }, h('b', null, t('waitStuck')), t('waitStuckT')), btn(t('waitShow'), () => viewDownload(false), 'sec'));
  } else extra.replaceChildren();
}
function startPolling() { stopPolling(); S.pollTimer = setInterval(poll, 3000); poll(); }
function stopPolling() { if (S.pollTimer) clearInterval(S.pollTimer); S.pollTimer = null; }
async function poll() {
  const token = S.token;
  try {
    const r = await api('/pc/status?token=' + encodeURIComponent(token));
    if (token !== S.token || !S.pollTimer) return;
    S.pollFail = 0; S.pstate = r.state;
    if (r.state === 'done') { stopPolling(); loadReport(r.run_id); }
    else if (r.state === 'expired') toAsk(t('errExpired'));
    else if (r.state === 'running') { if (S.view !== 'wait') viewWait(); else updateWait(); }
    else updateWait();
  } catch (e) {
    if (token !== S.token) return;
    if (e.status === 404) return toAsk(t('errExpired'));
    S.pollFail++; updateWait();
  }
}

/* ================= Skärm 5: RAPPORT ================= */
async function loadReport(id) {
  try {
    const r = await api('/pc/runs/' + encodeURIComponent(Number(id)) + '.json');
    showReport(r);
  } catch (e) { toAsk(t('errReport')); }
}
const SEV = { Error: 4, 'Needs admin': 3, Warning: 2, Info: 1, OK: 0 };
const OVERALL_FROM_DAGAG = { OK: 'OK', DEGRADED: 'Warning', FAILED: 'Error' };
const ICON = { Error: () => sp('red', '✖'), Warning: () => sp('amber', '▲'), 'Needs admin': () => sp('amber', '⚿'), Info: () => sp('', 'i'), OK: () => sp('', '✔') };
const icon = (s) => (ICON[s] || ICON.Info)();
const str = (v) => (v == null ? '' : String(v));
const FF = () => (S.ffilter === 'All' ? S.F : S.F.filter(f => f.status === S.ffilter));
const stCls = (s) => (s === 'Error' ? 'red' : s === 'Warning' || s === 'Needs admin' ? 'amber' : '');

function showReport(resp) {
  const R = (resp && resp.results) || {};
  S.report = resp;
  S.rlang = R.language === 'en' ? 'en' : R.language === 'sv' ? 'sv' : S.lang;
  S.F = (Array.isArray(R.findings) ? R.findings : []).map(f => Object.assign({ tags: [] }, f, { tags: Array.isArray(f.tags) ? f.tags : [] }));
  S.F.sort((a, b) => ((SEV[b.status] || 0) - (SEV[a.status] || 0)) || ((b.weight || 0) - (a.weight || 0)));
  S.fsel = 0; S.ffilter = 'All'; S.rtab = 0;
  const n = (s) => S.F.filter(f => f.status === s).length;
  const err = n('Error'), warn = n('Warning'), ok = n('OK'), info = n('Info');
  S.overall = ['OK', 'Warning', 'Error'].includes(R.overall) ? R.overall : (OVERALL_FROM_DAGAG[resp.overall] || (err ? 'Error' : warn ? 'Warning' : 'OK'));
  const overall = S.overall;
  const notChecked = Array.isArray(R.not_checked) ? R.not_checked : [];
  const causes = S.F.filter(f => !f.not_applicable && (f.status === 'Error' || f.status === 'Warning')).slice(0, 3);
  const health = Math.max(5, Math.round(100 - err * 22 - warn * 7));
  const computer = str(R.computer);
  const runId = Number(resp.run_id);

  /* flikar */
  const rtabs = h('div', { class: 'tabs' }, rt('rTabs').map((name, i) => h('button', { class: 'tab', type: 'button', onclick: () => setTab(i) }, name, h('span', { class: 'k' }, String(i + 1)))));
  const panes = ['status', 'findings', 'ladders', 'system', 'handoff', 'cable'].map(k => h('div', { class: 'pane' + (k === 'ladders' || k === 'system' || k === 'cable' ? ' scroll' : ''), id: 'p-' + k }));
  const [pStatus, pFind, pLad, pSys, pHand, pCable] = panes;

  /* STATUS */
  const say = overall === 'Error' ? rt('sayError') : overall === 'Warning' ? rt('sayWarning') : rt('sayOK');
  const pose = overall === 'Error' ? 'distressed' : overall === 'Warning' ? 'uncomfortable' : 'happy';
  const cls = overall === 'Error' ? 'red' : overall === 'Warning' ? 'amber' : '';
  const dlButtons = h('div', { style: 'margin-top:8px' }, dlLinks(runId));
  pStatus.append(
    h('div', { class: 'big ' + cls }, rt('r' + overall)),
    h('div', { class: 'counts' }, sp('red', '✖ ' + rt('rErrs')(err)), sp('amber', '▲ ' + rt('rWarns')(warn)), sp('', 'i ' + rt('rInfo')(info)), sp('', '✔ ' + rt('rOk')(ok)), notChecked.length ? sp('dim', rt('rNotChecked')(notChecked.length)) : null),
    h('div', { style: 'font-size:28px;margin-bottom:10px;letter-spacing:2px' }, rt('rCause')),
    h('div', { style: 'width:780px' }, causes.length ? causes.map((c, i) => h('div', { class: 'cause', onclick: () => { S.fsel = S.F.indexOf(c); S.ffilter = 'All'; setTab(1); } },
      h('span', { class: 'n' }, String(i + 1)), h('b', null, icon(c.status), ' ' + str(c.title)), h('div', { class: 'dim tx' }, str(c.text)), c.fix ? h('div', { class: 'fx' }, '▶ ' + str(c.fix)) : null))
      : h('div', { class: 'cause' }, rt('rNoCause'))),
    dlButtons,
    h('div', { class: 'bubble' }, h('div', { class: 'say' }, say), mascot(pose)));

  /* FINDINGS */
  pFind.append(h('div', { class: 'subtabs', id: 'fsub' }), h('div', { class: 'fl' }, h('div', { class: 'flist', id: 'flist' }), h('div', { class: 'det', id: 'fdet' })));

  /* LADDERS */
  const ladders = Array.isArray(R.ladders) ? R.ladders : [];
  const sCls = { ok: '', warn: 'warn', fail: 'fail', error: 'fail' }, sIco = { ok: '✔', warn: '▲', fail: '✖', error: '✖', 'n/a': '–', not_tested: '·' };
  pLad.append(ladders.length ? h('div', { class: 'ladders' }, ladders.map(l => h('div', { class: 'ladder' },
    h('h3', null, str(l.title).toUpperCase() + ' ' + rt('rLadder'), l.failed_at ? sp('red', rt('rBreaks') + str(l.failed_at)) : sp('dim', rt('rNoBreak'))),
    (Array.isArray(l.steps) ? l.steps : []).map(s => h('div', { class: 'step ' + (sCls[s.status] || ''), onclick: (e) => { e.currentTarget.classList.toggle('open'); tick(); } },
      h('span', { class: 'dot ' + (s.status === 'warn' ? 'amber' : (s.status === 'fail' || s.status === 'error') ? 'red' : '') }, sIco[s.status] || '?'),
      h('div', null, h('div', { class: 't' }, str(s.id) + ' ' + str(s.title)), h('div', { class: 'x' }, str(s.text)), h('div', { class: 'raw' }, str(s.raw)))))))) : h('div', { style: 'font-size:28px' }, rt('rNoLadders')));

  /* SYSTEM */
  const facts = R.facts && typeof R.facts === 'object' ? R.facts : {};
  const det = R.detected && typeof R.detected === 'object' ? R.detected : {};
  const idn = S.rlang === 'sv' ? { entra_registered: 'Entra-registrerad', entra_joined: 'Entra-ansluten', ad: 'Active Directory', local: 'Lokalt konto' } : { entra_registered: 'Entra registered', entra_joined: 'Entra joined', ad: 'Active Directory', local: 'Local account' };
  const kv = (a, b) => h('div', null, h('span', null, a), h('span', null, str(b)));
  pSys.append(h('div', { class: 'sec-h' }, rt('rThisPc')), h('div', { class: 'facts' }, Object.entries(facts).map(([k, v]) => kv(k, v))),
    h('div', { class: 'sec-h', style: 'margin-top:22px' }, rt('rSetup')),
    h('div', { class: 'facts' }, kv(rt('rIdentity'), idn[det.identity] || det.identity), kv(rt('rMgmt'), str(det.management) + (det.management_server ? ' (' + str(det.management_server) + ')' : '')),
      kv(rt('rDevice'), det.device), kv(rt('rCloud'), (Array.isArray(det.cloud) ? det.cloud : []).join(', ').replace('m365', 'Microsoft 365'))));

  /* HAND-OFF */
  const sumLines = [rt('rSumHead')(computer), rt('rResult') + ': ' + rt('r' + overall) + ' (' + rt('rErrs')(err) + ', ' + rt('rWarns')(warn) + ')', '',
    ...causes.flatMap(c => ['* ' + str(c.status) + ': ' + str(c.title) + ' - ' + str(c.text), ...(c.fix ? ['  ' + rt('rDo2') + str(c.fix)] : [])]), '',
    ...(notChecked.length ? [rt('rNotCheckedH'), ...notChecked.map(x => '- ' + str(x.what) + ': ' + str(x.text))] : [])];
  const sum = sumLines.join('\n');
  const copyBtn = h('button', { class: 'btn', type: 'button', onclick: () => { navigator.clipboard && navigator.clipboard.writeText(sum).then(() => { copyBtn.textContent = rt('rCopied'); beep(1500, .05); }).catch(() => {}); } }, rt('rCopy'));
  pHand.append(h('div', { style: 'font-size:28px;margin-bottom:8px' }, rt('rSumTitle')), h('pre', { class: 'sum' }, sum), h('div', { style: 'margin-top:14px' }, copyBtn, dlLinks(runId)));

  /* KABELN */
  const c = resp.cable || {};
  const spd = Number(c.speed_mbps) > 0 ? Number(c.speed_mbps) : null;
  const dup = c.duplex === 'full' ? rt('rFull') : c.duplex === 'half' ? rt('rHalf') : null;
  const line = spd === null ? rt('rCableUnk') : c.duplex === 'half' ? rt('rCableHalf') : spd < 100 ? rt('rCableSlow') : rt('rCableGood');
  const wcls = spd === null ? '' : (c.duplex === 'half' || spd < 10) ? 'bad' : spd < 100 ? 'warn' : '';
  const speedTxt = spd === null ? rt('rUnknown') : (spd >= 1000 ? (spd / 1000) + ' Gbit/s' : spd + ' Mbit/s');
  pCable.append(h('div', { class: 'sec-h' }, rt('rCableTitle')),
    h('div', { class: 'cable' },
      h('div', { class: 'node' }, h('b', null, rt('rPc')), h('span', null, str(c.client_ip) || '?')),
      h('div', { class: 'wire ' + wcls }, speedTxt + (dup ? ' · ' + dup : '')),
      h('div', { class: 'node' }, h('b', null, rt('rBox')), h('span', null, str(c.box_ip) || '?'))),
    h('div', { class: 'facts' }, kv(rt('rSpeed'), speedTxt), kv(rt('rDuplex'), dup || rt('rUnknown')), kv(rt('rPcIp'), c.client_ip || '?'), kv(rt('rBoxIp'), c.box_ip || '?')),
    h('div', { class: 'cablesay' }, h('p', null, line), h('p', { class: 'dim' }, rt('rCableApipa'))));

  /* statusrad */
  const meter = h('i'); meter.style.width = 'calc(' + health + '% - 4px)';
  const bar = h('div', { class: 'bar' }, h('div', null, 'D.A.G.A.G.'), h('div', null, computer), h('div', null, rt('rBarHealth') + ' ', h('span', { class: 'meter' }, meter)),
    h('div', { class: 'grow' }, sp('red', 'ERR ' + err), '  ', sp('amber', 'WARN ' + warn), '  OK ' + ok),
    h('div', null, rt('rBarHint')), h('div', { class: 'snd' }, soundLabel()), h('div', { class: 'clock' }, clockText()));

  setView('report', [rtabs, ...panes, bar], null, () => toAsk());
  setTab(0);
  beep(520, .1, .05, 'sine'); setTimeout(() => beep(err ? 330 : 780, .2, .05, 'sine'), 120);
}
/* Nedladdningsknappar. Länkarna byggs av körnings-id som ett tal, aldrig av serverns text. */
function dlLinks(runId) {
  if (!Number.isInteger(runId)) return null;
  return [h('a', { class: 'btn', href: '/pc/runs/' + runId + '/sammanfattning.txt', download: 'sammanfattning.txt' }, rt('rDlSum')),
    h('a', { class: 'btn', href: '/pc/runs/' + runId + '/results.json', download: 'results.json' }, rt('rDlJson'))];
}
function renderFindings() {
  const filters = ['All', 'Error', 'Warning', 'Info', 'OK'];
  const fsub = $('#fsub');
  fsub.replaceChildren(...filters.map(f => h('button', { type: 'button', class: f === S.ffilter ? 'on' : '', onclick: () => { S.ffilter = f; const l = FF(); S.fsel = l[0] ? S.F.indexOf(l[0]) : 0; renderFindings(); tick(); } },
    (f === 'All' ? rt('rAll') : rt('rSt')[f]) + ' (' + (f === 'All' ? S.F.length : S.F.filter(x => x.status === f).length) + ')')));
  const list = FF();
  if (!list.includes(S.F[S.fsel])) S.fsel = list[0] ? S.F.indexOf(list[0]) : 0;
  $('#flist').replaceChildren(...list.map(f => { const i = S.F.indexOf(f); return h('div', { class: 'it' + (i === S.fsel ? ' sel' : ''), onclick: () => { S.fsel = i; renderFindings(); tick(); } }, h('span', null, icon(f.status)), h('span', null, str(f.title))); }));
  const f = list.length ? S.F[S.fsel] : null;
  $('#fdet').replaceChildren(...(f ? ([
    h('span', { class: 'lab' }, str(f.area).toUpperCase()),
    h('h3', null, icon(f.status), ' ' + str(f.title)),
    h('div', { class: 'kv' }, rt('rStatus'), sp(stCls(f.status), (rt('rSt')[f.status] || str(f.status).toUpperCase())), f.needs_admin ? rt('rNeedsAdmin') : ''),
    h('span', { class: 'lab' }, rt('rFound')), h('div', { class: 'kv' }, str(f.text)),
    f.fix ? [h('span', { class: 'lab' }, rt('rDo')), h('div', { class: 'kv' }, '▶ ' + str(f.fix))] : null,
    f.details ? [h('span', { class: 'lab' }, rt('rTech')), h('div', { class: 'raw' }, str(f.details))] : null,
    h('span', { class: 'lab' }, rt('rFor')), h('div', { class: 'kv dim' }, f.tags.length ? f.tags.join(' · ') : rt('rGeneral'))
  ]).flat().filter(x => x != null) : [h('div', { style: 'font-size:28px' }, rt('rNothing'))]));
  const s = $('#flist .sel'); if (s) s.scrollIntoView({ block: 'nearest' });
}
function setTab(i) {
  const n = 6; S.rtab = (i + n) % n;
  document.querySelectorAll('#view > .tabs .tab').forEach((el, j) => el.classList.toggle('on', j === S.rtab));
  ['status', 'findings', 'ladders', 'system', 'handoff', 'cable'].forEach((k, j) => $('#p-' + k).classList.toggle('on', j === S.rtab));
  if (S.rtab === 1) renderFindings();
  beep(1000, .03);
}

/* ================= Tangentbord ================= */
addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === 'm' || e.key === 'M') { soundOn = !soundOn; updateSoundLabels(); beep(900, .05); return; }
  if (e.key === 'Enter') {
    /* Enter på en annan knapp (t.ex. AVBRYT) ska göra just den knappens sak, inte godkänna. */
    const el = e.target.closest && e.target.closest('button,a,select');
    if (el && !el.dataset.primary) return;
    if (S.primary) { e.preventDefault(); S.primary(); }
    return;
  }
  if (e.key === 'Escape') { if (S.back) { e.preventDefault(); S.back(); } return; }
  if (S.view === 'menu') {
    if (e.key === 'ArrowDown') { S.symCur = (S.symCur + 1) % SYM_KEYS.length; S.menuDraw(); tick(); e.preventDefault(); }
    else if (e.key === 'ArrowUp') { S.symCur = (S.symCur - 1 + SYM_KEYS.length) % SYM_KEYS.length; S.menuDraw(); tick(); e.preventDefault(); }
    else if (e.key === ' ') { S.menuToggle(S.symCur); e.preventDefault(); }
    return;
  }
  if (S.view === 'report') {
    if (/^[1-6]$/.test(e.key)) { setTab(+e.key - 1); return; }
    if (e.key === 'ArrowRight' || e.key === 'e') { setTab(S.rtab + 1); return; }
    if (e.key === 'ArrowLeft' || e.key === 'q') { setTab(S.rtab - 1); return; }
    if (S.rtab === 1 && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
      const l = FF(), k = l.indexOf(S.F[S.fsel]); const nk = Math.max(0, Math.min(l.length - 1, k + (e.key === 'ArrowDown' ? 1 : -1)));
      S.fsel = S.F.indexOf(l[nk]); renderFindings(); tick(); e.preventDefault();
    }
  }
});

/* ================= Demoläge (?demo=1): falska svar, ingen server ================= */
function demoResults(overall) {
  const d = JSON.parse(JSON.stringify(DEMO));
  d.language = new URLSearchParams(location.search).get('rlang') === 'sv' ? 'sv' : 'en';
  if (overall !== 'Error') d.findings = d.findings.filter(f => f.status !== 'Error');
  if (overall === 'OK') {
    d.findings = d.findings.filter(f => f.status !== 'Warning');
    d.ladders.forEach(l => l.steps.forEach(s => { if (s.status === 'warn') s.status = 'ok'; }));
  }
  d.overall = overall;
  return d;
}
async function demoApi(path, opts) {
  await new Promise(r => setTimeout(r, 150));
  if (path === '/pc/info') {
    const q = new URLSearchParams(location.search);
    return { lang: q.get('lang') === 'en' ? 'en' : 'sv', os: q.get('os') || 'windows', browser: q.get('browser') || 'edge', box_ip: '169.254.100.27', client_ip: '169.254.200.4', link: { speed_mbps: 100, duplex: 'full' }, dubar_version: '1.5', version: '0.1.0' };
  }
  if (path === '/pc/start') {
    const b = JSON.parse(opts.body);
    return b.os === 'windows' ? { token: 'demotoken', os: 'windows', download_url: '/pc/start/demotoken/dagag-start.cmd', expires_in: 1800 }
      : { token: 'demotoken', os: b.os, command: 'curl -fsS http://169.254.100.27:8080/pc/start/demotoken/dagag-start.sh | bash', expires_in: 1800 };
  }
  if (path.startsWith('/pc/status')) {
    const dt = Date.now() - S.demoT0;
    return dt < 3000 ? { state: 'waiting', run_id: null } : dt < 7000 ? { state: 'running', run_id: null } : { state: 'done', run_id: 1 };
  }
  if (/^\/pc\/runs\/\d+\.json$/.test(path)) {
    return { run_id: 1, overall: { Error: 'FAILED', Warning: 'DEGRADED', OK: 'OK' }[S.demoOverall], created: new Date().toISOString(), results: demoResults(S.demoOverall),
      cable: { speed_mbps: 100, duplex: 'full', client_ip: '169.254.200.4', box_ip: '169.254.100.27' } };
  }
  throw new Error('demo: okänd route ' + path);
}

/* ================= Start ================= */
async function init() {
  const q = new URLSearchParams(location.search);
  S.demo = q.get('demo') === '1';
  const ov = q.get('overall'); S.demoOverall = ['Error', 'Warning', 'OK'].includes(ov) ? ov : 'Error';
  let info = null;
  try { info = await api('/pc/info'); } catch (e) { info = { lang: 'sv', os: 'windows', browser: 'other' }; }
  S.info = info;
  S.lang = info.lang === 'en' ? 'en' : 'sv'; S.rlang = S.lang;
  document.documentElement.lang = S.lang;
  S.os = ['windows', 'mac', 'linux'].includes(info.os) ? info.os : 'windows';
  S.browser = ['edge', 'chrome', 'firefox', 'safari', 'other'].includes(info.browser) ? info.browser : 'other';
  if (S.demo && q.get('screen')) return demoScreen(q.get('screen'));
  viewAsk();
}
/* ?demo=1&screen=… hoppar direkt till en skärm (för granskning) */
async function demoScreen(name) {
  S.demoT0 = Date.now(); S.token = 'demotoken';
  S.start = await api('/pc/start', { method: 'POST', body: JSON.stringify({ os: S.os }) });
  if (name === 'report') { await loadReport(1); return; }
  if (name === 'menu') return viewMenu();
  if (name === 'download') return viewDownload(false);
  if (name === 'open') return viewOpen();
  if (name === 'wait') { viewWait(); startPolling(); return; }
  if (name === 'cancelled') return viewCancelled();
  viewAsk();
}
init();
