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
    askRunsFix: 'Det är programmet Diagnostic Utility Before Admin Resolution (D.U.B.A.R.) som körs på datorn. Det bara läser. Efteråt kan F.I.X.A.R. föreslå fixar.',
    askSafeFix: 'Inget ändras om du inte själv klickar JA på en fix. Resultatet sparas bara på D.A.G.A.G.',
    barAskFix: 'D.U.B.A.R. läser bara. F.I.X.A.R. ändrar inget utan ditt JA.',
    fxStageStarting: 'STARTAR', fxStageChecking: 'KOLLAR', fxStageNothing: 'INGET ATT FIXA', fxStageProposals: 'FÖRSLAG', fxStageWaitAnswer: 'VÄNTAR PÅ DITT SVAR', fxStageWaitAdmin: 'VÄNTAR PÅ ADMIN-FRÅGAN', fxStageDeclined: 'INGEN ADMIN', fxStageRunning: 'KÖR', fxStageVerifying: 'KONTROLLERAR', fxStageDone: 'KLART', fxStageError: 'FEL',
    fxQuiet: 'Inget hörs från datorn. Titta i PowerShell-fönstret.', fxLog: 'FÖRLOPP',
    fxNothingHead: 'INGET BEHÖVER FIXAS', fxNothingText: 'F.I.X.A.R. hittade inget den kan fixa automatiskt. Det är bra.',
    fxOpt: 'Erbjud fixar efteråt (F.I.X.A.R.)',
    fxOptSub: '(Fix Issues X-plained After Review) Inget körs utan ditt JA.',
    histLink: 'Tidigare körningar (den här kabelanslutningen)',
    tabHist: 'DATORER', histHead: 'TIDIGARE KÖRNINGAR', histNone: 'Inga körningar än på den här kabelanslutningen.',
    histNote: 'Bara körningar från den här datorn och den här anslutningen visas. Allt försvinner när D.A.G.A.G. startas om eller kabeln dras ur.',
    histOpen: 'ÖPPNA', histNoFix: 'ingen fix erbjöds', histFixed: (l) => 'fixat: ' + l, histNothingFixed: 'inget fixades', histOpenFix: 'F.I.X.A.R. pågår eller avbröts',
    histErr: 'Det gick inte att hämta listan.', histBack: 'TILLBAKA', hOK: 'OK', hDEGRADED: 'VARNING', hFAILED: 'FEL',
    fxTab: 'F.I.X.A.R.', fxTabPending: 'F.I.X.A.R. !',
    fxWait: 'Väntar på att F.I.X.A.R. ska starta på datorn…', fxWaitSub: 'Titta på det svarta fönstret på datorn: Windows kan fråga om F.I.X.A.R. får starta som administratör. Svarar du Nej hoppas fixar som kräver admin över.',
    fxStaleWait: 'Inget har kommit på ett tag. Har du svarat på Windows-frågan? Annars kan du stänga det här.',
    fxAsk: 'F.I.X.A.R. FÖRESLÅR', fxExplain: 'Vad det gör', fxWarnH: 'Tänk på', fxRisk: 'Risk', fxRiskLow: 'LÅG', fxRiskMed: 'MEDEL', fxRiskHigh: 'HÖG',
    fxAdmin: 'Kräver administratör', fxNoAdmin: 'Kräver inte administratör', fxYesWord: 'ja', fxNoWord: 'nej',
    fxCmd: 'Exakt kommando som körs på den här datorn om du svarar JA', fxYes: 'JA, KÖR', fxNo: 'NEJ', fxDefault: 'NEJ är förvalt. ENTER = nej. Inget körs utan att du klickar JA, KÖR.',
    fxMore: (n) => n + ' förslag till väntar.', fxSending: 'Skickar ditt svar...', fxSendErr: 'Svaret kom inte fram. Inget har körts. Försök igen.',
    fxRisky: 'Det här har inte låg risk. D.A.G.A.G. kör inget sådant: kontakta IT.',
    fxStateYes: 'Du sa ja. Körs på datorn nu och kollas efteråt (kan ta en minut)...', fxStateNo: 'Du sa nej. Inget ändrades.', fxStateTimeout: 'Ingen svarade i tid, så svaret blev nej. Inget ändrades.',
    fxRes: { fixed: 'FIXAT', still_there: 'FINNS KVAR', failed: 'MISSLYCKADES', skipped: 'HOPPADES ÖVER', declined: 'DU SA NEJ', not_allowed: 'KONTAKTA IT', done: 'ÅNGRAT' },
    fxDoneNone: 'F.I.X.A.R. hittade inget att fixa automatiskt.', fxDoneHead: 'F.I.X.A.R. ÄR KLAR',
    fxFixed: (n) => n + (n === 1 ? ' sak fixades.' : ' saker fixades.'), fxStill: 'Något finns kvar eller gick fel. Stanna här och kontakta IT. Visa dem rapporten.',
    fxAdvice: 'Kontakta IT om', fxAllNo: 'Inget kördes.',
    fxNotAdmin: 'F.I.X.A.R. kördes utan administratör, så fixar som kräver det hoppades över.', fxLib: 'Fixbibliotek', fxInvalid: 'Poster som inte användes',
    fxExpired: 'Tiden för F.I.X.A.R. gick ut. Det som hann göras står här. Inget körs längre.', fxNoLive: 'Den här körningen avslutades inte, så resultatet kan vara ofullständigt.',
    fxSay: { wait: 'Jag väntar på F.I.X.A.R....', ask: 'Du bestämmer. Nej är alltid ok.', fixed: 'Bra, det blev fixat!', still: 'Hmm, det hjälpte inte.', failed: 'Oj, det gick inte.', none: 'Inget att fixa här.', no: 'Okej, inget ändrades.' },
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
    askRunsFix: 'A program called Diagnostic Utility Before Admin Resolution (D.U.B.A.R.) runs on the computer. It only reads. Afterwards F.I.X.A.R. can suggest fixes.',
    askSafeFix: 'Nothing is changed unless you click YES on a fix yourself. The result is only saved on D.A.G.A.G.',
    barAskFix: 'D.U.B.A.R. only reads. F.I.X.A.R. changes nothing without your YES.',
    fxStageStarting: 'STARTING', fxStageChecking: 'CHECKING', fxStageNothing: 'NOTHING TO FIX', fxStageProposals: 'SUGGESTIONS', fxStageWaitAnswer: 'WAITING FOR YOUR ANSWER', fxStageWaitAdmin: 'WAITING FOR THE ADMIN QUESTION', fxStageDeclined: 'NO ADMIN', fxStageRunning: 'RUNNING', fxStageVerifying: 'VERIFYING', fxStageDone: 'DONE', fxStageError: 'ERROR',
    fxQuiet: 'Nothing is heard from the computer. Look in the PowerShell window.', fxLog: 'PROGRESS',
    fxNothingHead: 'NOTHING NEEDS FIXING', fxNothingText: 'F.I.X.A.R. found nothing it can fix automatically. That is good.',
    fxOpt: 'Offer fixes afterwards (F.I.X.A.R.)',
    fxOptSub: '(Fix Issues X-plained After Review) Nothing runs without your YES.',
    histLink: 'Earlier checks (this cable connection)',
    tabHist: 'COMPUTERS', histHead: 'EARLIER CHECKS', histNone: 'No checks yet on this cable connection.',
    histNote: 'Only checks from this computer and this connection are shown. Everything goes away when D.A.G.A.G. restarts or the cable is pulled.',
    histOpen: 'OPEN', histNoFix: 'no fixes offered', histFixed: (l) => 'fixed: ' + l, histNothingFixed: 'nothing was fixed', histOpenFix: 'F.I.X.A.R. is running or was stopped',
    histErr: 'Could not fetch the list.', histBack: 'BACK', hOK: 'OK', hDEGRADED: 'WARNING', hFAILED: 'ERROR',
    fxTab: 'F.I.X.A.R.', fxTabPending: 'F.I.X.A.R. !',
    fxWait: 'Waiting for F.I.X.A.R. to start on the computer…', fxWaitSub: 'Look at the black window on the computer: Windows may ask whether F.I.X.A.R. may start as administrator. If you say No, fixes that need admin are skipped.',
    fxStaleWait: 'Nothing has arrived for a while. Did you answer the Windows question? Otherwise you can close this.',
    fxAsk: 'F.I.X.A.R. SUGGESTS', fxExplain: 'What it does', fxWarnH: 'Keep in mind', fxRisk: 'Risk', fxRiskLow: 'LOW', fxRiskMed: 'MEDIUM', fxRiskHigh: 'HIGH',
    fxAdmin: 'Needs administrator', fxNoAdmin: 'Does not need administrator', fxYesWord: 'yes', fxNoWord: 'no',
    fxCmd: 'Exact command that runs on this computer if you answer YES', fxYes: 'YES, RUN', fxNo: 'NO', fxDefault: 'NO is the default. ENTER = no. Nothing runs unless you click YES, RUN.',
    fxMore: (n) => n + ' more suggestion' + (n === 1 ? '' : 's') + ' waiting.', fxSending: 'Sending your answer...', fxSendErr: 'The answer did not get through. Nothing has run. Try again.',
    fxRisky: 'This is not low risk. D.A.G.A.G. does not run anything like that: contact IT.',
    fxStateYes: 'You said yes. Running on the computer now and checked afterwards (can take a minute)...', fxStateNo: 'You said no. Nothing was changed.', fxStateTimeout: 'No answer in time, so it counted as no. Nothing was changed.',
    fxRes: { fixed: 'FIXED', still_there: 'STILL THERE', failed: 'FAILED', skipped: 'SKIPPED', declined: 'YOU SAID NO', not_allowed: 'CONTACT IT', done: 'UNDONE' },
    fxDoneNone: 'F.I.X.A.R. found nothing to fix automatically.', fxDoneHead: 'F.I.X.A.R. IS DONE',
    fxFixed: (n) => n + (n === 1 ? ' thing was fixed.' : ' things were fixed.'), fxStill: 'Something is still there or went wrong. Stop here and contact IT. Show them the report.',
    fxAdvice: 'Contact IT about', fxAllNo: 'Nothing was run.',
    fxNotAdmin: 'F.I.X.A.R. ran without administrator rights, so fixes that need it were skipped.', fxLib: 'Fix library', fxInvalid: 'Entries not used',
    fxExpired: 'The time for F.I.X.A.R. ran out. What got done is shown here. Nothing runs any more.', fxNoLive: 'This run was not finished, so the result may be incomplete.',
    fxSay: { wait: 'Waiting for F.I.X.A.R....', ask: 'You decide. No is always fine.', fixed: 'Nice, that got fixed!', still: 'Hmm, that did not help.', failed: 'Oops, that did not work.', none: 'Nothing to fix here.', no: 'Okay, nothing was changed.' },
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
  fixarOpt: false, tokRun: null, fx: { timer: null, sig: '', focusNonce: '', data: null, sending: false, err: false, fails: 0, since: 0, live: false, runId: null, tab: -1, ntabs: 6 },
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
/* Animerade poser (GIF, 200x150; reading/laptop/phone är 256x256 med maskoten ritad större). Övriga poser är stilla PNG.
   Vid "minska rörelser" i systemet används första rutan (-still.png). */
const ANIM_POSES = new Set(['waving', 'pointing', 'shrug', 'thinking', 'thumbsup', 'worried', 'reading', 'laptop', 'phone']);
/* Kvadratiska animationer (256x256): läser, sitter vid datorn, kollar telefonen. */
const SQ_POSES = new Set(['reading', 'laptop', 'phone']);
const reduceMotion = () => !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
function mascotSrc(pose) {
  if (!ANIM_POSES.has(pose)) return '/pc/static/img/dagag-' + pose + '.png';
  return '/pc/static/img/dagag-' + pose + (reduceMotion() ? '-still.png' : '.gif');
}
const mascot = (pose, cls) => {
  const sq = SQ_POSES.has(pose);
  return h('img', { class: 'mascot' + (sq ? ' sq' : '') + (cls ? ' ' + cls : ''), src: mascotSrc(pose), alt: '', width: sq ? '300' : '400', height: '300', 'data-pose': pose });
};
/* Byt maskot i en behållare utan att starta om GIF:en när posen är densamma (sätt aldrig om src i onödan). */
function setMascot(box, pose) {
  const cur = box.querySelector('img.mascot');
  if (cur && cur.getAttribute('data-pose') === pose) return;
  box.replaceChildren(mascot(pose));
}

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
  if (name !== 'phone-status' && name !== 'phone-run') stopPhone();  // telefonlägets pollning hör bara till de två skärmarna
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
const screenEl = $('#screen');
screenEl.addEventListener('animationend', (e) => { if (e.animationName === 'crtflick') screenEl.classList.remove('crt'); });
function crtFlicker() { screenEl.classList.remove('crt'); void screenEl.offsetWidth; screenEl.classList.add('crt'); }
function viewAsk() {
  // vinkar när man kommer in i D.A.G.A.G.; har man valt Windows/Mac/Linux sitter den vid datorn
  const pose = S.msg ? 'worried' : S.osPicked ? 'laptop' : 'waving';
  const osRow = h('div', { class: 'osrow' }, t('osLabel'),
    ['windows', 'mac', 'linux'].map(o => h('button', {
      type: 'button', class: S.os === o ? 'on' : '', onclick: (e) => { const same = S.os === o; S.os = o; S.osPicked = true; e.currentTarget.blur(); viewAsk(); tick(); if (!same) crtFlicker(); }
    }, o === 'mac' ? 'Mac' : o === 'linux' ? 'Linux' : 'Windows')));
  setView('ask', [
    tabsBar(t('tabAsk')),
    h('div', { class: 'flow ask' },
      h('div', null,
        h('h1', null, 'D.A.G.A.G.'), h('h2', null, t('subtitle')),
        S.msg ? h('div', { class: 'msg amber' }, '▲ ' + S.msg) : null,
        h('div', { class: 'lead' }, t('askLead')),
        h('p', { class: 'dim' }, t('askReads')),
        h('p', null, t(fixarOn() ? 'askRunsFix' : 'askRuns')),
        h('p', null, t(fixarOn() ? 'askSafeFix' : 'askSafe')),
        h('div', { class: 'btnrow' },
          btn('▶ ' + t('approve'), approve, 'big', true), btn(t('cancel'), cancelAsk, 'big sec'),
          btn(ph('btn'), viewPhoneChoose, 'sec'),
          h('a', { class: 'link', href: '#', onclick: (e) => { e.preventDefault(); viewMenu(); } }, t('pick'))),
        h('div', { class: 'hint' }, t('picked') + pickedText() + (S.when ? ' · ' + t(WHEN_KEYS.find(w => w[0] === S.when)[1]) : ''), '  ·  ',
          h('a', { class: 'link', href: '/pc/datorer', onclick: (e) => { e.preventDefault(); viewComputers(); } }, t('histLink'))),
        osRow,
        fixarOption()),
      h('div', { class: 'side' }, mascot(pose))),
    statusBar(barAskText())
  ], approve, cancelAsk);
}
/* Valet "Erbjud fixar efteråt": bara Windows, och bara om lådan har F.I.X.A.R. (info.fixar). Av som standard. */
const fixarPossible = () => S.os === 'windows' && !!(S.info && S.info.fixar);
const fixarOn = () => fixarPossible() && S.fixarOpt;
const barAskText = () => t(fixarOn() ? 'barAskFix' : 'barAsk');
function fixarOption() {
  if (!fixarPossible()) return null;
  const on = S.fixarOpt;
  return h('div', { class: 'fxopt' },
    h('button', { type: 'button', class: 'fxbox', role: 'checkbox', 'aria-checked': on ? 'true' : 'false', onclick: (e) => { S.fixarOpt = !S.fixarOpt; viewAsk(); tick(); const b = $('.fxbox'); if (b) b.focus(); } },
      h('span', { class: 'box' }, on ? '[■]' : '[ ]'), ' ' + t('fxOpt')),
    h('div', { class: 'hint' }, t('fxOptSub')));
}
function cancelAsk() { viewCancelled(); }
function viewCancelled() {
  S.msg = '';
  setView('cancelled', [
    tabsBar(t('tabCancel')),
    h('div', { class: 'flow' },
      h('div', null, h('div', { class: 'lead', style: 'margin-top:60px;font-size:54px' }, t('cancelled')), h('p', { class: 'dim' }, t('cancelledSub')),
        h('div', { class: 'btnrow' }, btn('▶ ' + t('restart'), toAsk, 'big', true))),
      h('div', { class: 'side' }, mascot('waving'))),
    statusBar(barAskText())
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
        mascot('pointing'), btn('▶ ' + t('menuDone'), viewAsk, 'big', true))),  // pekar mot knappen
    statusBar(barAskText())
  ], viewAsk, viewAsk);
}

/* ================= GODKÄNN: POST /pc/start ================= */
async function approve() {
  if (S.busy) return;
  S.busy = true; S.msg = '';
  try {
    const body = { os: S.os, symptoms: SYM_KEYS.filter(k => S.symptoms.has(k)), start: S.when, lang: S.lang };
    if (fixarPossible() && S.fixarOpt) body.fixar = true;
    const r = await api('/pc/start', { method: 'POST', headers: { 'X-Dagag': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    S.start = r; S.token = String(r.token || ''); S.tokRun = null; S.pstate = 'waiting'; S.pollFail = 0; S.demoT0 = Date.now();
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
      h('div', { class: 'side' }, mascot('laptop'))),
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
      h('div', { class: 'side' }, mascot('reading'))),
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
function stopPolling() { if (S.pollTimer) clearInterval(S.pollTimer); S.pollTimer = null; stopFixar(); if (typeof stopPhone === 'function') stopPhone(); }
async function poll() {
  const token = S.token;
  try {
    const r = await api('/pc/status?token=' + encodeURIComponent(token));
    if (token !== S.token || !S.pollTimer) return;
    S.pollFail = 0; S.pstate = r.state;
    if (r.state === 'done' || r.state === 'fixing') { stopPolling(); S.tokRun = r.state === 'fixing' ? Number(r.run_id) : null; loadReport(r.run_id); }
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
  const hasFixar = !!(resp.fixar && resp.fixar.offered);
  /* En telefonrapport (platform android/ios) har inga stegar, ingen kabel och ingen översiktstext till IT: de flikarna döljs. */
  const isPhone = R.platform === 'android' || R.platform === 'ios';
  const ALL_PANES = ['status', 'findings', 'ladders', 'system', 'handoff', 'cable'];
  const KEEP = isPhone ? ['status', 'findings', 'system'] : ALL_PANES;
  S.paneKeys = KEEP.concat(hasFixar ? ['fixar'] : []);
  S.fx.ntabs = S.paneKeys.length; S.fx.tab = hasFixar ? S.paneKeys.length - 1 : -1;
  stopFixar();
  const rtabs = h('div', { class: 'tabs' }, KEEP.map(k => rt('rTabs')[ALL_PANES.indexOf(k)]).concat(hasFixar ? [t('fxTab')] : []).map((name, i) => h('button', { class: 'tab', type: 'button', 'data-fx': i === S.fx.tab ? '1' : null, onclick: () => setTab(i) }, name, h('span', { class: 'k' }, String(i + 1)))));
  const mkPane = (k) => h('div', { class: 'pane' + (k === 'status' || k === 'ladders' || k === 'system' || k === 'cable' || k === 'fixar' ? ' scroll' : ''), id: 'p-' + k });
  const P = {}; ALL_PANES.concat(['fixar']).forEach(k => { P[k] = mkPane(k); });
  const panes = S.paneKeys.map(k => P[k]);  // flikarna som inte visas byggs men sätts aldrig in i sidan
  const { status: pStatus, findings: pFind, ladders: pLad, system: pSys, handoff: pHand, cable: pCable } = P;

  /* STATUS */
  const say = overall === 'Error' ? rt('sayError') : overall === 'Warning' ? rt('sayWarning') : rt('sayOK');
  /* Fel = bekymrad, varningar = tänker, allt bra = tummen upp. Hittat något men inget förslag att åtgärda (man får kolla själv) = axelryckning. */
  const pose = !S.F.length || (causes.length && !causes.some(c => c.fix)) ? 'shrug' : overall === 'Error' ? 'worried' : overall === 'Warning' ? 'thinking' : 'thumbsup';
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
  if (isPhone) {
    const FL = PH[S.rlang].facts, noteList = notChecked.map(x => h('div', null, h('span', null, str(x.what)), h('span', null, str(x.text))));
    pSys.append(h('div', { class: 'sec-h' }, PH[S.rlang].sysPhone), h('div', { class: 'facts' }, Object.entries(facts).map(([k, v]) => kv(FL[k] || k, v))),
      noteList.length ? [h('div', { class: 'sec-h', style: 'margin-top:22px' }, PH[S.rlang].sysNot), h('div', { class: 'facts' }, noteList)] : null);
  } else pSys.append(h('div', { class: 'sec-h' }, rt('rThisPc')), h('div', { class: 'facts' }, Object.entries(facts).map(([k, v]) => kv(k, v))),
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

  setView('report', [rtabs, ...panes, bar], null, () => { if (!S.fx.live) toAsk(); });
  setTab(0);
  if (hasFixar) startFixar(resp);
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
  const n = S.fx.ntabs; S.rtab = (i + n) % n;
  document.querySelectorAll('#view > .tabs .tab').forEach((el, j) => el.classList.toggle('on', j === S.rtab));
  S.paneKeys.forEach((k, j) => $('#p-' + k).classList.toggle('on', j === S.rtab));
  if (S.rtab === 1) renderFindings();
  beep(1000, .03);
}

/* ================= F.I.X.A.R.: förslag, Ja/Nej och resultat =================
   F.I.X.A.R. körs på datorn och skickar sina förslag till D.A.G.A.G., som bara visar dem här. Inget körs utan att
   personen klickar JA, KÖR i den här sidan. NEJ är förvalt (fokus, ENTER). D.A.G.A.G. skapar aldrig något förslag själv. */
const FX_ICON = { fixed: () => sp('', '✔'), done: () => sp('', '✔'), still_there: () => sp('red', '✖'), failed: () => sp('red', '✖'), skipped: () => sp('amber', '–'), declined: () => sp('dim', '–'), not_allowed: () => sp('amber', '⚿') };
const STAGE_ICON = { starting: '▶', checking: '…', nothing_to_fix: '✔', proposals: '▶', waiting_answer: '?', waiting_admin: '⚿', admin_declined: '▲', running: '▶', verifying: '…', done: '✔', error: '✖' };
const stageLabel = (st) => t({ starting: 'fxStageStarting', checking: 'fxStageChecking', nothing_to_fix: 'fxStageNothing', proposals: 'fxStageProposals', waiting_answer: 'fxStageWaitAnswer', waiting_admin: 'fxStageWaitAdmin', admin_declined: 'fxStageDeclined', running: 'fxStageRunning', verifying: 'fxStageVerifying', done: 'fxStageDone', error: 'fxStageError' }[st] || 'fxStageChecking');
function stopFixar() { if (S.fx.timer) clearInterval(S.fx.timer); S.fx.timer = null; S.fx.live = false; }
function startFixar(resp) {
  const fx = S.fx, f = resp.fixar || {};
  fx.lastEvt = Date.now(); fx.sig = ''; fx.focusNonce = ''; fx.data = null; fx.sending = false; fx.err = false; fx.fails = 0; fx.since = Date.now(); fx.runId = Number(resp.run_id);
  /* Live bara när den här sidan äger token för just den här körningen och F.I.X.A.R. inte är klar. */
  fx.live = f.state === 'fixing' && !!S.token && S.tokRun === fx.runId;
  fx.data = { state: f.state, proposals: null, stored: f, final: f.final || null, expired: false, events: [] };
  renderFixar();
  if (fx.live) { fx.timer = setInterval(pollFixar, 2000); pollFixar(); }
}
async function pollFixar() {
  const fx = S.fx, token = S.token;
  try {
    const r = await api('/pc/fixar/status?token=' + encodeURIComponent(token));
    if (token !== S.token || !fx.timer) return;
    fx.fails = 0;
    const evs = Array.isArray(r.events) ? r.events : [];
    if (evs.length !== ((fx.data && fx.data.events) || []).length) fx.lastEvt = Date.now();
    fx.data = { state: r.state, proposals: Array.isArray(r.proposals) ? r.proposals : [], final: r.final || null, stored: null, expired: false, events: evs };
    if (r.state !== 'fixing') { stopFixar(); renderFixar(); beep(660, .12, .05, 'sine'); return; }
    renderFixar();
  } catch (e) {
    if (token !== S.token) return;
    if (e.status === 404) { await fixarExpired(); return; }
    fx.fails++;
  }
}
/* Token slut (30 min eller omstart): visa det som sparats i körningen, utan kommandon. */
async function fixarExpired() {
  const fx = S.fx; stopFixar();
  try {
    const r = await api('/pc/runs/' + encodeURIComponent(fx.runId) + '.json');
    const f = r.fixar || {};
    fx.data = { state: f.state, proposals: null, stored: f, final: f.final || null, expired: f.state !== 'done' };
  } catch (e) { fx.data = { state: 'fixing', proposals: null, stored: {}, final: null, expired: true }; }
  renderFixar();
}
async function fixarDecide(nonce, answer, ev) {
  const fx = S.fx;
  if (fx.sending || !fx.live) return;
  if (answer === 'yes' && !(ev && ev.isTrusted)) return; /* ett JA måste vara ett riktigt klick, aldrig något som skripten skapat */
  fx.sending = true; fx.err = false; renderFixar();
  try {
    await api('/pc/fixar/decide', { method: 'POST', headers: { 'X-Dagag': '1', 'X-Dagag-Token': S.token, 'Content-Type': 'application/json' }, body: JSON.stringify({ nonce: nonce, answer: answer }) });
    tick();
  } catch (e) { if (e.status !== 409) fx.err = true; }
  fx.sending = false;
  await pollFixar();
  renderFixar();
}
function fixarRisk(r) { return { low: t('fxRiskLow'), medium: t('fxRiskMed'), high: t('fxRiskHigh') }[r] || str(r).toUpperCase(); }
/* En rad per förslag med läge och resultat. */
function fixarRow(p) {
  const res = p.result;
  let line, cls = '';
  if (res) { line = t('fxRes')[res] || str(res).toUpperCase(); cls = res === 'still_there' || res === 'failed' ? 'red' : res === 'fixed' || res === 'done' ? '' : 'amber'; }
  else if (p.answer === 'yes') line = t('fxStateYes');
  else if (p.answer === 'no') line = p.timed_out ? t('fxStateTimeout') : t('fxStateNo');
  else line = '';
  const ico = res ? (FX_ICON[res] || (() => sp('', '·')))() : p.answer === 'yes' ? sp('amber', '▶') : sp('dim', '–');
  return h('div', { class: 'fxrow' }, h('span', { class: 'i' }, ico), h('div', null, h('b', null, str(p.title) || str(p.fix_id)), h('div', { class: 'sm ' + cls }, line, p.error && res ? ' – ' + str(p.error) : ''),
    p.answer === 'yes' && !res ? h('div', { class: 'pbar run' }, h('i')) : null));
}
function fixarCard(p, morePending) {
  const fx = S.fx, risky = p.risk !== 'low';
  const no = h('button', { class: 'btn big no', type: 'button', 'data-fxno': '1', disabled: fx.sending ? 'disabled' : null, onclick: (e) => fixarDecide(p.nonce, 'no', e) }, t('fxNo'));
  const yes = risky ? null : h('button', { class: 'btn yes', type: 'button', disabled: fx.sending ? 'disabled' : null, onclick: (e) => fixarDecide(p.nonce, 'yes', e) }, t('fxYes'));
  return h('div', { class: 'fxcard' },
    h('div', { class: 'lab' }, t('fxAsk')),
    h('h3', null, str(p.title)),
    h('p', { class: 'ex' }, str(p.explain)),
    p.warn ? h('div', { class: 'notice warn' }, h('b', null, t('fxWarnH')), str(p.warn)) : null,
    h('div', { class: 'meta' }, t('fxRisk') + ': ', sp(risky ? 'amber' : '', fixarRisk(p.risk)), '  ·  ', p.admin ? t('fxAdmin') : t('fxNoAdmin')),
    h('div', { class: 'lab' }, t('fxCmd')),
    h('div', { class: 'cmd fxcmd', 'data-nonce': p.nonce }, str(p.command)),
    risky ? h('div', { class: 'notice warn' }, t('fxRisky')) : null,
    h('div', { class: 'btnrow' }, no, yes),
    h('div', { class: 'hint' }, t('fxDefault')),
    fx.sending ? h('div', { class: 'hint' }, t('fxSending')) : null,
    fx.err ? h('div', { class: 'msg amber' }, '▲ ' + t('fxSendErr')) : null,
    morePending ? h('div', { class: 'hint' }, t('fxMore')(morePending)) : null);
}
function renderFixar() {
  const pane = $('#p-fixar'), fx = S.fx, d = fx.data;
  if (!pane || !d) return;
  const live = Array.isArray(d.proposals);
  const items = live ? d.proposals : ((d.stored && d.stored.items) || []);
  const pending = live ? items.filter(p => p.answer === 'pending' && !p.result) : [];
  const final = d.final;
  const done = d.state === 'done' && !!final;
  const ev = Array.isArray(d.events) ? d.events : [], last = ev.length ? ev[ev.length - 1] : null;
  const quiet = fx.live && !done && !pending.length && Date.now() - fx.lastEvt > 60000; /* inget från datorn på en minut */
  /* Rita om bara när något ändrats, så att fokus på NEJ inte hoppar var 2:a sekund. */
  const sig = JSON.stringify([d.state, d.expired, items.map(p => [p.nonce, p.answer, p.result, p.timed_out]), !!final, fx.sending, fx.err, fx.live, fx.fails >= 3, ev.length, last && last.stage, quiet]);
  if (sig === fx.sig) return;
  fx.sig = sig;
  const results = done ? final.items.map(i => i.result) : items.map(p => p.result).filter(Boolean);
  const nFixed = results.filter(r => r === 'fixed').length, bad = results.some(r => r === 'still_there' || r === 'failed');
  let pose, say;
  if (pending.length) { pose = 'pointing'; say = t('fxSay').ask; }
  else if (done || d.expired) { pose = bad ? 'worried' : nFixed ? 'thumbsup' : 'shrug'; say = bad ? (results.includes('failed') ? t('fxSay').failed : t('fxSay').still) : nFixed ? t('fxSay').fixed : results.length ? t('fxSay').no : t('fxSay').none; }
  else {
    const st = last && last.stage;
    pose = { waiting_answer: 'pointing', waiting_admin: 'pointing', error: 'worried', admin_declined: 'worried', nothing_to_fix: 'shrug' }[st] || 'laptop';  // F.I.X.A.R. jobbar på datorn
    say = st ? stageLabel(st) : t('fxSay').wait;
  }
  const left = [];
  /* Stor rad med var F.I.X.A.R. är just nu, tills något ska besvaras eller allt är klart */
  if (!done && !d.expired && !pending.length) {
    left.push(h('div', { class: 'fxbig' }, last ? h('div', { class: 'lab' }, stageLabel(last.stage)) : null, h('h3', { class: 'cur' }, last ? str(last.text) : t('fxWait')),
      !last || ['starting', 'checking', 'running', 'verifying', 'waiting_admin'].includes(last.stage) ? h('div', { class: 'pbar' }, h('i')) : null,
      !last ? h('p', { class: 'dim' }, t('fxWaitSub')) : null));
  }
  if (pending.length) left.push(fixarCard(pending[0], pending.length - 1));
  const shown = items.filter(p => !pending.includes(p));
  if (shown.length) left.push(h('div', { class: 'fxlist' }, shown.map(fixarRow)));
  if (done) {
    const advice = final.items.filter(i => i.result === 'not_allowed');
    left.push(h('div', { class: 'fxdone' }, h('h3', null, final.nothing_to_fix ? t('fxNothingHead') : t('fxDoneHead')),
      !results.length ? h('p', null, final.nothing_to_fix ? t('fxNothingText') : t('fxDoneNone')) : null,
      nFixed ? h('p', null, t('fxFixed')(nFixed)) : (results.length && !bad ? h('p', null, t('fxAllNo')) : null),
      bad ? h('div', { class: 'notice warn' }, t('fxStill')) : null,
      advice.length ? h('p', { class: 'dim' }, t('fxAdvice') + ': ' + advice.map(a => (a.matches && a.matches.length ? a.matches.join(', ') : str(a.fix_id))).join('; ')) : null,
      (final.admin === false && !final.nothing_to_fix) ? h('p', { class: 'dim' }, t('fxNotAdmin')) : null,
      final.library && final.library.version ? h('p', { class: 'dim sm' }, t('fxLib') + ': ' + str(final.library.version) + (final.library.sha256 ? ' (SHA256 ' + str(final.library.sha256).slice(0, 12) + '…)' : '')) : null,
      final.invalid_entries && final.invalid_entries.length ? h('p', { class: 'dim sm' }, t('fxInvalid') + ': ' + final.invalid_entries.map(x => str(x.id)).join(', ')) : null));
  }
  if (ev.length) left.push(h('div', { class: 'fxlog' }, h('div', { class: 'lab' }, t('fxLog')),
    ev.slice(-8).map(e => h('div', { class: 'ev ' + (e.stage === 'error' ? 'red' : e.stage === 'admin_declined' ? 'amber' : '') }, h('span', { class: 'i' }, STAGE_ICON[e.stage] || '·'), h('span', null, str(e.text))))));
  if (quiet) left.push(h('div', { class: 'notice warn' }, t('fxQuiet')));
  if (d.expired) left.push(h('div', { class: 'notice warn' }, live || fx.live ? t('fxExpired') : (d.stored && d.stored.state === 'fixing' ? t('fxNoLive') : t('fxExpired'))));
  if (fx.fails >= 3 && fx.live) left.push(h('div', { class: 'msg amber' }, '▲ ' + t('waitLost')));
  /* Finns panelen redan uppdateras den på plats, så att maskotens GIF inte startar om för varje ny händelse. */
  const cols = pane.querySelector(':scope > .fxcols');
  if (cols) {
    cols.querySelector('.fxleft').replaceChildren(...left);
    cols.querySelector('.say').textContent = say;
    const im = cols.querySelector('.bubble img.mascot');
    if (!im || im.getAttribute('data-pose') !== pose) { const nm = mascot(pose); im ? im.replaceWith(nm) : cols.querySelector('.bubble').append(nm); }
  } else {
    pane.replaceChildren(h('div', { class: 'fxcols' }, h('div', { class: 'fxleft' }, left), h('div', { class: 'bubble fxside' }, h('div', { class: 'say' }, say), mascot(pose))));
  }
  /* Ett väntande förslag: NEJ får fokus (en gång per förslag) och ENTER = nej. */
  S.primary = pending.length ? () => { if (S.rtab === S.fx.tab) fixarDecide(pending[0].nonce, 'no'); } : null;
  const tabEl = document.querySelector('#view > .tabs .tab[data-fx]');
  if (tabEl) { tabEl.firstChild.textContent = pending.length ? t('fxTabPending') : t('fxTab'); tabEl.classList.toggle('amber', pending.length > 0); }
  if (pending.length && fx.focusNonce !== pending[0].nonce) {
    fx.focusNonce = pending[0].nonce;
    setTab(fx.tab);  /* ett nytt förslag tar fram F.I.X.A.R.-fliken */
    beep(880, .1, .05, 'sine');
    const b = pane.querySelector('[data-fxno]'); if (b) b.focus();
  } else if (pending.length && fx.sending === false && !pane.contains(document.activeElement)) {
    const b = pane.querySelector('[data-fxno]'); if (b && S.rtab === fx.tab) b.focus();
  }
}

/* ================= Tidigare körningar (/pc/datorer) =================
   Samma åtkomstregel som körningarna själva (CONTRACT 12b.8): bara den här klienten under den här uppstarten. */
async function viewComputers() {
  stopPolling();
  setView('computers', [tabsBar(t('tabHist')), h('div', { class: 'pane on scroll hist', id: 'p-hist' }, h('h3', { class: 'cur' }, t('histHead'))), statusBar(barAskText())], toAsk, toAsk);
  let data;
  try { data = await api('/pc/datorer.json'); } catch (e) { $('#p-hist').replaceChildren(h('div', { class: 'msg amber' }, '▲ ' + t('histErr')), btn(t('histBack'), () => toAsk(), 'sec')); return; }
  const cs = Array.isArray(data.computers) ? data.computers : [];
  const fxText = (f) => !f || !f.offered ? t('histNoFix') : f.state !== 'done' ? t('histOpenFix') : (f.fixed && f.fixed.length ? t('histFixed')(f.fixed.join(', ')) : t('histNothingFixed'));
  const ovCls = { OK: '', DEGRADED: 'amber', FAILED: 'red' };
  $('#p-hist').replaceChildren(h('div', { class: 'hhead' }, h('div', null, h('h3', null, t('histHead')), h('p', { class: 'dim' }, t('histNote'))), mascot('reading', 'hm')),
    ...(cs.length ? cs.map(c => h('div', { class: 'hcomp' }, h('h4', null, str(c.name)),
      (Array.isArray(c.runs) ? c.runs : []).map(r => h('div', { class: 'hrun' },
        h('span', { class: 'when' }, str(r.created).replace('T', ' ').slice(0, 16)),
        sp('ov ' + (ovCls[r.overall] || ''), t('h' + r.overall) || str(r.overall)),
        h('span', { class: 'fxs' }, fxText(r.fixar)),
        Number.isInteger(r.run_id) ? h('button', { class: 'btn', type: 'button', onclick: () => loadReport(r.run_id) }, t('histOpen')) : null)))) : [h('p', null, t('histNone'))]),
    btn(t('histBack'), () => toAsk(), 'sec'));
}

/* ================= Telefonläge: Pin kör D.U.B.A.R.:s telefonkoll själv (CONTRACT.md 12c) =================
   Flöde: välj Android/GrapheneOS eller iPhone -> instruktioner -> Pin tittar var 2:a s efter en telefon (GET /pc/phone/status)
   -> (iPhone) PARA IHOP efter klick -> KOLLA TELEFONEN (POST /pc/phone/check) -> rapporten i samma vy som för datorer.
   Sidan får aldrig se serienummer, udid eller telefonens namn: bara "phone 1" och ett tillstånd. */
const PH = {
  sv: {
    btn: 'Kolla en telefon', tab: 'TELEFON', tabHow: 'SÅ HÄR', tabStatus: 'TELEFON', tabRun: 'KOLLAR',
    chooseHead: 'Vilken sorts telefon?', chooseLead: 'Koppla telefonen till D.A.G.A.G.:s USB-port. D.U.B.A.R. läser bara av den. Inget ändras på telefonen.',
    android: 'ANDROID / GRAPHENEOS', ios: 'IPHONE', back: 'TILLBAKA',
    anon: 'Dölj telefonens modell i rapporten (anonymisera)', anonSub: 'Rapporten får en kod i stället för modellen. Serienummer och namn sparas aldrig, oavsett.',
    howAndroid: 'ANDROID', howGos: 'GRAPHENEOS', howIos: 'IPHONE',
    stepsAndroid: ['Öppna Inställningar > Om telefonen och tryck på Byggnummer 7 gånger.', 'Gå till Inställningar > System > Utvecklaralternativ och slå på USB-felsökning.', 'Koppla in telefonen i D.A.G.A.G.:s USB-port.', 'Tryck Tillåt på frågan "Tillåt USB-felsökning?" på telefonen.'],
    stepsGos: ['Lås upp telefonen först. USB-data är avstängt när den är låst, och då syns den inte för D.A.G.A.G.', 'Öppna Inställningar > Om telefonen och tryck på Byggnummer 7 gånger.', 'Gå till Inställningar > System > Utvecklaralternativ och slå på USB-felsökning.', 'Koppla in telefonen, håll den upplåst och tryck Tillåt på frågan på skärmen.'],
    stepsIos: ['Lås upp iPhonen.', 'Koppla in den i D.A.G.A.G.:s USB-port.', 'Tryck Lita på när iPhonen frågar "Lita på den här datorn?" och skriv koden.'],
    noteAndroid: 'Slå av USB-felsökning igen när du är klar: Inställningar > System > Utvecklaralternativ > USB-felsökning.',
    noteGos: 'Slå av USB-felsökning igen när du är klar. Den öppnar telefonen mot kabeln, och det är just det GrapheneOS annars stänger.',
    noteIos: 'Att lita på en dator sparar ett förtroendebevis på iPhonen och på D.A.G.A.G. Du kan ta bort det på iPhonen under Inställningar > Allmänt > Överför eller nollställ iPhone > Nollställ > Nollställ plats och integritet.',
    gos: 'Kör telefonen GrapheneOS?', gosYes: 'Ja, GrapheneOS', gosNo: 'Nej, vanlig Android',
    next: 'JAG HAR GJORT DET', statusHead: 'D.A.G.A.G. letar efter telefonen', pollNote: 'Sidan tittar var 2:a sekund. Du behöver inte trycka på något.',
    notools: 'Verktygen för den här telefonen saknas på D.A.G.A.G.', install: 'Installera på D.A.G.A.G. (via SSH):', noScript: 'D.U.B.A.R.:s telefonkoll saknas på D.A.G.A.G. (phone/dubar-phone.sh).',
    none: 'Ingen telefon hittad', noneT: 'Kolla kabeln (en del kablar laddar bara), prova en annan USB-port och gå igenom stegen igen.',
    otherKind: 'Det sitter en annan sorts telefon i. Gå tillbaka och välj rätt sort.',
    unauthorized: 'Tryck Tillåt på telefonen', unauthorizedT: 'Titta på telefonens skärm och tryck Tillåt på frågan om USB-felsökning. Kryssa i "Tillåt alltid från den här datorn" om du vill.',
    offline: 'Telefonen är inte redo', offlineT: 'Dra ur kabeln, lås upp telefonen och koppla in den igen.',
    noperm: 'D.A.G.A.G. får inte röra USB-porten', nopermT: 'Telefonen syns men D.A.G.A.G. saknar rättighet. Be den som installerat lådan kolla udev-regeln (deploy/51-dagag-android.rules, INSTALL.md "Telefonläget").',
    notPaired: 'iPhonen litar inte på D.A.G.A.G. än', notPairedT: 'Lås upp iPhonen och klicka PARA IHOP. Ihopparningen sparar ett förtroendebevis på både iPhonen och D.A.G.A.G. Tryck sedan Lita på på iPhonen och skriv koden.',
    pair: 'PARA IHOP', pairing: 'Paras ihop…', pairFail: 'Det gick inte än. Lås upp iPhonen, tryck Lita på och klicka PARA IHOP igen.', pairOk: 'Ihopparad.',
    ready: 'Telefonen är redo', readyT: 'D.A.G.A.G. ser telefonen. Kollen tar en halv minut och ändrar ingenting på den.', check: 'KOLLA TELEFONEN',
    several: 'Flera telefoner är anslutna. Bara den första kollas.',
    runHead: 'D.U.B.A.R. kollar telefonen', runT: 'Låt telefonen sitta kvar och vara upplåst. Det tar en halv minut.', runKeep: 'Dra inte ur kabeln.',
    errNo_phone: 'Telefonen försvann innan kollen hann börja. Kontrollera kabeln och försök igen.', errTimeout: 'Kollen tog för lång tid och avbröts. Lås upp telefonen och försök igen.',
    errBad_results: 'Kollen gav ett svar som D.A.G.A.G. inte kunde läsa.', errFailed: 'Kollen gick inte att köra.', errBusy: 'En telefonkoll pågår redan.', errStart: 'Kollen kunde inte startas.',
    barStatus: 'D.U.B.A.R. läser bara. Inget ändras på telefonen.', serverLost: 'Tappade kontakten med D.A.G.A.G.',
    sysPhone: 'TELEFONEN', sysNot: 'INTE KONTROLLERAT',
    facts: { platform: 'Plattform', model: 'Modell', maker: 'Tillverkare', android_version: 'Androidversion', build: 'Bygge', os_flavor: 'Programvara', security_patch: 'Säkerhetsuppdatering', patch_age_days: 'Uppdateringens ålder (dagar)', battery_level: 'Batterinivå (%)', battery_health: 'Batterihälsa', battery_health_percent: 'Batterihälsa (%)', battery_temp_c: 'Batteritemperatur (°C)', battery_capacity_percent: 'Batterikapacitet (% av nytt)', battery_cycles: 'Laddcykler', storage_free_percent: 'Ledigt utrymme (%)', uptime_days: 'Igång i (dagar)', product_type: 'Produkttyp', ios_version: 'iOS-version', ios_build: 'iOS-bygge' }
  },
  en: {
    btn: 'Check a phone', tab: 'PHONE', tabHow: 'HOW TO', tabStatus: 'PHONE', tabRun: 'CHECKING',
    chooseHead: 'Which kind of phone?', chooseLead: 'Plug the phone into the USB port of D.A.G.A.G. D.U.B.A.R. only reads it. Nothing is changed on the phone.',
    android: 'ANDROID / GRAPHENEOS', ios: 'IPHONE', back: 'BACK',
    anon: 'Hide the phone model in the report (anonymize)', anonSub: 'The report gets a code instead of the model. Serial number and name are never saved, either way.',
    howAndroid: 'ANDROID', howGos: 'GRAPHENEOS', howIos: 'IPHONE',
    stepsAndroid: ['Open Settings > About phone and tap Build number 7 times.', 'Go to Settings > System > Developer options and turn on USB debugging.', 'Plug the phone into the USB port of D.A.G.A.G.', 'Tap Allow on the "Allow USB debugging?" question on the phone.'],
    stepsGos: ['Unlock the phone first. USB data is off while it is locked, and then D.A.G.A.G. cannot see it.', 'Open Settings > About phone and tap Build number 7 times.', 'Go to Settings > System > Developer options and turn on USB debugging.', 'Plug the phone in, keep it unlocked and tap Allow on the question on the screen.'],
    stepsIos: ['Unlock the iPhone.', 'Plug it into the USB port of D.A.G.A.G.', 'Tap Trust when the iPhone asks "Trust This Computer?" and type the code.'],
    noteAndroid: 'Turn USB debugging off again when you are done: Settings > System > Developer options > USB debugging.',
    noteGos: 'Turn USB debugging off again when you are done. It opens the phone to the cable, which is exactly what GrapheneOS otherwise keeps closed.',
    noteIos: 'Trusting a computer saves a trust record on the iPhone and on D.A.G.A.G. You can remove it on the iPhone under Settings > General > Transfer or Reset iPhone > Reset > Reset Location & Privacy.',
    gos: 'Does the phone run GrapheneOS?', gosYes: 'Yes, GrapheneOS', gosNo: 'No, normal Android',
    next: 'I HAVE DONE THAT', statusHead: 'D.A.G.A.G. is looking for the phone', pollNote: 'The page looks every 2 seconds. You do not need to press anything.',
    notools: 'The tools for this phone are missing on D.A.G.A.G.', install: 'Install on D.A.G.A.G. (over SSH):', noScript: 'The phone check of D.U.B.A.R. is missing on D.A.G.A.G. (phone/dubar-phone.sh).',
    none: 'No phone found', noneT: 'Check the cable (some only charge), try another USB port and go through the steps again.',
    otherKind: 'A different kind of phone is connected. Go back and pick the right kind.',
    unauthorized: 'Tap Allow on the phone', unauthorizedT: 'Look at the phone screen and tap Allow on the USB debugging question. Tick "Always allow from this computer" if you like.',
    offline: 'The phone is not ready', offlineT: 'Unplug the cable, unlock the phone and plug it in again.',
    noperm: 'D.A.G.A.G. may not touch the USB port', nopermT: 'The phone is visible but D.A.G.A.G. lacks permission. Ask whoever installed the box to check the udev rule (deploy/51-dagag-android.rules, INSTALL.md "Telefonläget").',
    notPaired: 'The iPhone does not trust D.A.G.A.G. yet', notPairedT: 'Unlock the iPhone and click PAIR. Pairing saves a trust record on both the iPhone and D.A.G.A.G. Then tap Trust on the iPhone and type the code.',
    pair: 'PAIR', pairing: 'Pairing…', pairFail: 'Not yet. Unlock the iPhone, tap Trust and click PAIR again.', pairOk: 'Paired.',
    ready: 'The phone is ready', readyT: 'D.A.G.A.G. can see the phone. The check takes half a minute and changes nothing on it.', check: 'CHECK THE PHONE',
    several: 'More than one phone is connected. Only the first is checked.',
    runHead: 'D.U.B.A.R. is checking the phone', runT: 'Leave the phone plugged in and unlocked. It takes half a minute.', runKeep: 'Do not unplug the cable.',
    errNo_phone: 'The phone disappeared before the check could start. Check the cable and try again.', errTimeout: 'The check took too long and was stopped. Unlock the phone and try again.',
    errBad_results: 'The check gave an answer that D.A.G.A.G. could not read.', errFailed: 'The check could not be run.', errBusy: 'A phone check is already running.', errStart: 'The check could not be started.',
    barStatus: 'D.U.B.A.R. only reads. Nothing is changed on the phone.', serverLost: 'Lost contact with D.A.G.A.G.',
    sysPhone: 'THE PHONE', sysNot: 'NOT CHECKED',
    facts: { platform: 'Platform', model: 'Model', maker: 'Maker', android_version: 'Android version', build: 'Build', os_flavor: 'Software', security_patch: 'Security patch', patch_age_days: 'Patch age (days)', battery_level: 'Battery level (%)', battery_health: 'Battery health', battery_health_percent: 'Battery health (%)', battery_temp_c: 'Battery temperature (°C)', battery_capacity_percent: 'Battery capacity (% of new)', battery_cycles: 'Charge cycles', storage_free_percent: 'Free storage (%)', uptime_days: 'On for (days)', product_type: 'Product type', ios_version: 'iOS version', ios_build: 'iOS build' }
  }
};
const ph = (k) => (PH[S.lang][k] !== undefined ? PH[S.lang][k] : PH.en[k]);
Object.assign(S, { phKind: '', phGos: false, phAnon: false, phTimer: null, phStatus: null, phFail: 0, phMsg: '', phBusy: false, phPairing: false, phRunning: false });
const PHONE_POSE = { choose: 'phone', how: 'phone', none: 'shrug', unauthorized: 'pointing', offline: 'worried', noperm: 'worried', notPaired: 'pointing', ready: 'thumbsup', running: 'phone', notools: 'worried' };

function stopPhone() { if (S.phTimer) clearInterval(S.phTimer); S.phTimer = null; }
function phoneBar() { return statusBar(ph('barStatus')); }

function viewPhoneChoose() {
  stopPolling();
  S.phMsg = '';
  setView('phone-choose', [
    tabsBar(ph('tab')),
    h('div', { class: 'flow' },
      h('div', null,
        h('h3', null, ph('chooseHead')),
        h('p', { class: 'dim' }, ph('chooseLead')),
        h('div', { class: 'btnrow' },
          btn('▶ ' + ph('android'), () => { S.phKind = 'android'; viewPhoneGos(); }, 'big', true),
          btn('▶ ' + ph('ios'), () => { S.phKind = 'ios'; S.phGos = false; viewPhoneHow(); }, 'big')),
        h('div', { class: 'fxopt' },
          h('button', { type: 'button', class: 'fxbox', role: 'checkbox', 'aria-checked': S.phAnon ? 'true' : 'false', onclick: () => { S.phAnon = !S.phAnon; viewPhoneChoose(); tick(); const b = $('.fxbox'); if (b) b.focus(); } },
            h('span', { class: 'box' }, S.phAnon ? '[■]' : '[ ]'), ' ' + ph('anon')),
          h('div', { class: 'hint' }, ph('anonSub'))),
        h('div', { class: 'btnrow' }, btn(ph('back'), () => toAsk(), 'sec'))),
      h('div', { class: 'side' }, mascot(PHONE_POSE.choose))),
    phoneBar()
  ], null, () => toAsk());
}
function viewPhoneGos() {
  setView('phone-gos', [
    tabsBar(ph('tab')),
    h('div', { class: 'flow' },
      h('div', null, h('h3', null, ph('gos')),
        h('div', { class: 'btnrow' }, btn('▶ ' + ph('gosNo'), () => { S.phGos = false; viewPhoneHow(); }, 'big', true), btn(ph('gosYes'), () => { S.phGos = true; viewPhoneHow(); }, 'big sec'),
          btn(ph('back'), viewPhoneChoose, 'sec'))),
      h('div', { class: 'side' }, mascot(PHONE_POSE.choose))),
    phoneBar()
  ], () => { S.phGos = false; viewPhoneHow(); }, viewPhoneChoose);
}
function viewPhoneHow() {
  const ios = S.phKind === 'ios';
  const key = ios ? 'Ios' : S.phGos ? 'Gos' : 'Android';
  setView('phone-how', [
    tabsBar('1  ' + ph('tabHow') + ' · ' + ph('how' + key)),
    h('div', { class: 'flow wide' },
      h('div', null,
        h('h3', null, ph('how' + key)),
        h('ol', null, ph('steps' + key).map(s => h('li', null, s))),
        h('div', { class: 'notice warn' }, ph('note' + key)),
        h('div', { class: 'btnrow' }, btn('▶ ' + ph('next'), () => { S.phMsg = ''; viewPhoneStatus(); }, 'big', true), btn(ph('back'), ios ? viewPhoneChoose : viewPhoneGos, 'sec'))),
      h('div', { class: 'side' }, mascot(PHONE_POSE.how))),
    phoneBar()
  ], () => { S.phMsg = ''; viewPhoneStatus(); }, ios ? viewPhoneChoose : viewPhoneGos);
}

/* Telefonens läge: den första telefonen av vald sort. Rent funktion av svaret från /pc/phone/status. */
function phoneNow(st) {
  const kindTools = st.tools && st.tools[S.phKind === 'ios' ? 'ios' : 'adb'];
  if (!st.script) return { id: 'noScript', pose: PHONE_POSE.notools };
  if (!kindTools) return { id: 'notools', pose: PHONE_POSE.notools };
  const devs = Array.isArray(st.devices) ? st.devices : [];
  const mine = devs.filter(d => d.kind === S.phKind);
  if (!mine.length) return { id: devs.length ? 'otherKind' : 'none', pose: PHONE_POSE.none };
  const d = mine[0];
  const id = { ready: 'ready', unauthorized: 'unauthorized', not_paired: 'notPaired', offline: 'offline', no_permission: 'noperm' }[d.state] || 'offline';
  return { id, pose: PHONE_POSE[id] || PHONE_POSE.none, dev: d, several: devs.length > 1 };
}
function viewPhoneStatus() {
  stopPhone();
  S.phStatus = null; S.phFail = 0;
  setView('phone-status', [
    tabsBar('2  ' + ph('tabStatus')),
    h('div', { class: 'flow wide' }, h('div', null, h('h3', { class: 'cur', id: 'ph-head' }, ph('statusHead')), h('div', { id: 'ph-body' }), h('div', { class: 'hint', id: 'ph-note' }, ph('pollNote'))),
      h('div', { class: 'side', id: 'ph-side' }, mascot(PHONE_POSE.how))),
    phoneBar()
  ], null, viewPhoneHow);
  S.phTimer = setInterval(phonePoll, 2000); phonePoll();
}
async function phonePoll() {
  if (S.view !== 'phone-status' || S.phBusy) return;
  try {
    const st = await api('/pc/phone/status');
    if (S.view !== 'phone-status') return;
    S.phFail = 0; S.phStatus = st;
    if (st.running) { S.phRunning = true; return viewPhoneRunning(); }
    drawPhoneStatus();
  } catch (e) { S.phFail++; drawPhoneStatus(); }
}
function drawPhoneStatus() {
  if (S.view !== 'phone-status') return;
  const st = S.phStatus;
  const head = $('#ph-head'), body = $('#ph-body'), side = $('#ph-side');
  if (!head) return;
  if (!st) { body.replaceChildren(h('div', { class: 'notice warn' }, ph('serverLost'))); return; }
  const now = phoneNow(st);
  head.textContent = ph(now.id === 'noScript' ? 'notools' : now.id === 'otherKind' ? 'none' : now.id);
  const parts = [];
  if (S.phFail >= 3) parts.push(h('div', { class: 'notice warn' }, ph('serverLost')));
  if (S.phMsg) parts.push(h('div', { class: 'msg amber' }, '▲ ' + S.phMsg));
  if (now.id === 'noScript') parts.push(h('p', null, ph('noScript')));
  else if (now.id === 'notools') {
    const pk = (Array.isArray(st.missing_packages) ? st.missing_packages : []).map(String);
    const mine = pk.filter(p => (S.phKind === 'ios') === /libimobiledevice/.test(p));
    parts.push(h('p', null, ph('notools')), h('p', { class: 'dim' }, ph('install')), h('div', { class: 'cmd' }, 'sudo apt install ' + (mine.length ? mine : pk).join(' ')));
  } else if (now.id === 'none') parts.push(h('p', null, ph('noneT')));
  else if (now.id === 'otherKind') parts.push(h('p', null, ph('otherKind')));
  else if (now.id === 'ready') {
    parts.push(h('p', null, ph('readyT')), now.several ? h('div', { class: 'notice' }, ph('several')) : null,
      h('div', { class: 'btnrow' }, btn('▶ ' + ph('check'), phoneCheck, 'big', true)));
  } else if (now.id === 'notPaired') {
    parts.push(h('p', null, ph('notPairedT')), h('div', { class: 'btnrow' }, btn(S.phPairing ? ph('pairing') : ph('pair'), () => phonePair(now.dev.index), 'big', true)));
  } else parts.push(h('p', null, ph(now.id + 'T')));
  parts.push(h('div', { class: 'btnrow' }, btn(ph('back'), viewPhoneHow, 'sec')));
  body.replaceChildren(...parts.filter(x => x != null));
  setMascot(side, now.pose);
  S.primary = now.id === 'ready' ? phoneCheck : null;
}
async function phonePair(index) {
  if (S.phBusy || !Number.isInteger(index)) return;
  S.phBusy = true; S.phPairing = true; S.phMsg = ''; drawPhoneStatus();
  try {
    const r = await api('/pc/phone/pair', { method: 'POST', headers: { 'X-Dagag': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ index }) });
    S.phMsg = r.paired ? '' : ph('pairFail');
  } catch (e) { S.phMsg = e.status === 409 ? ph('errBusy') : ph('pairFail'); }
  S.phBusy = false; S.phPairing = false;
  phonePoll();
}
async function phoneCheck() {
  if (S.phBusy) return;
  S.phBusy = true; S.phMsg = '';
  try {
    await api('/pc/phone/check', { method: 'POST', headers: { 'X-Dagag': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ lang: S.lang, anonymize: S.phAnon }) });
    S.phBusy = false; viewPhoneRunning();
  } catch (e) {
    S.phBusy = false; S.phMsg = e.status === 409 ? ph('errBusy') : ph('errStart'); drawPhoneStatus();
  }
}
function viewPhoneRunning() {
  stopPhone();
  setView('phone-run', [
    tabsBar('3  ' + ph('tabRun')),
    h('div', { class: 'flow' }, h('div', null, h('h3', { class: 'cur' }, ph('runHead')), h('p', null, ph('runT')), h('div', { class: 'pbar' }, h('i')), h('p', { class: 'dim' }, ph('runKeep'))),
      h('div', { class: 'side' }, mascot(PHONE_POSE.running))),
    phoneBar()
  ], null, null);
  S.phTimer = setInterval(phoneRunPoll, 2000); phoneRunPoll();
}
async function phoneRunPoll() {
  if (S.view !== 'phone-run') return;
  try {
    const st = await api('/pc/phone/status');
    if (S.view !== 'phone-run' || st.running) return;
    stopPhone();
    if (Number.isInteger(st.run_id) && !st.error) return loadReport(st.run_id);
    S.phMsg = ph('err' + String(st.error || 'failed').replace(/^./, c => c.toUpperCase())) || ph('errFailed');
    viewPhoneStatus();
  } catch (e) { /* ett glapp i pollningen: nästa tick försöker igen */ }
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
    if (/^[1-7]$/.test(e.key) && +e.key <= S.fx.ntabs) { setTab(+e.key - 1); return; }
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
    return { lang: q.get('lang') === 'en' ? 'en' : 'sv', os: q.get('os') || 'windows', browser: q.get('browser') || 'edge', box_ip: '169.254.100.27', client_ip: '169.254.200.4', link: { speed_mbps: 100, duplex: 'full' }, dubar_version: '1.5', fixar: true, version: '0.1.0' };
  }
  if (path === '/pc/start') {
    const b = JSON.parse(opts.body);
    return b.os === 'windows' ? { token: 'demotoken', os: 'windows', fixar: !!b.fixar, download_url: '/pc/start/demotoken/dagag-start.cmd', expires_in: 1800 }
      : { token: 'demotoken', os: b.os, command: 'curl -fsS http://169.254.100.27:8080/pc/start/demotoken/dagag-start.sh | bash', expires_in: 1800 };
  }
  if (path.startsWith('/pc/status')) {
    const dt = Date.now() - S.demoT0;
    return dt < 3000 ? { state: 'waiting', run_id: null } : dt < 7000 ? { state: 'running', run_id: null } : { state: S.start && S.start.fixar ? 'fixing' : 'done', run_id: 1 };
  }
  if (path === '/pc/datorer.json') {
    return { computers: [{ name: 'DEMO-PC01', runs: [{ run_id: 1, overall: 'FAILED', created: new Date().toISOString(), fixar: { offered: true, state: 'done', fixed: ['Starta om utskriftskön'], counts: { fixed: 1 } } }] }] };
  }
  if (path.startsWith('/pc/fixar/status')) {
    const dt = Date.now() - S.demoT0, d = S.demoFix = S.demoFix || { answer: 'pending', at: 0 };
    const prop = { nonce: '0'.repeat(32), fix_id: 'FIX_RESTART_SPOOLER', title: 'Starta om utskriftskön', explain: 'Startar om tjänsten som hanterar utskrifter. Kön töms inte.', warn: '', risk: 'low', admin: true, command: 'Restart-Service -Name Spooler -Force', answer: d.answer, timed_out: false, result: null, error: '' };
    if (dt < 9000) return { state: 'fixing', run_id: 1, proposals: [], final: null };
    if (d.answer === 'yes' && Date.now() - d.at > 4000) { prop.result = 'fixed'; return { state: 'done', run_id: 1, proposals: [prop], final: { tool: 'F.I.X.A.R.', admin: true, library: { version: '2026.12.03-1', sha256: 'ab'.repeat(32) }, invalid_entries: [], items: [{ fix_id: prop.fix_id, result: 'fixed', matches: [] }] } }; }
    if (d.answer === 'no') { prop.result = 'declined'; return { state: 'done', run_id: 1, proposals: [prop], final: { tool: 'F.I.X.A.R.', admin: true, library: { version: '2026.12.03-1' }, invalid_entries: [], items: [{ fix_id: prop.fix_id, result: 'declined', matches: [] }] } }; }
    return { state: 'fixing', run_id: 1, proposals: [prop], final: null };
  }
  if (path === '/pc/fixar/decide') { const b = JSON.parse(opts.body); S.demoFix = S.demoFix || {}; S.demoFix.answer = b.answer; S.demoFix.at = Date.now(); return { nonce: b.nonce, answer: b.answer }; }
  if (/^\/pc\/runs\/\d+\.json$/.test(path)) {
    return { fixar: S.start && S.start.fixar ? { offered: true, state: 'fixing', items: [], final: null } : null, run_id: 1, overall: { Error: 'FAILED', Warning: 'DEGRADED', OK: 'OK' }[S.demoOverall], created: new Date().toISOString(), results: demoResults(S.demoOverall),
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
  if (location.pathname.replace(/\/+$/, '') === '/pc/datorer') return viewComputers();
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
