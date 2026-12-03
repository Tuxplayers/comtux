#!/usr/bin/env python3
# Messe-Update: 07.04.2026 18:32:33
# -*- coding: utf-8 -*- 
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX)
# DATEI        : comtux_kern.py — der MOTOR. Start ueber COMTUX_4.py.
#                Hiess bis zum 19.10.2026 comtux_3_0.py.
# SYSTEM       : KI-gestützte Sprachsteuerung & Automatisierung
# AUTOR        : Heiko Schäfer (TUXPLAYER) - tuxhs.de
# DATUM        : 12.11.2026
# ZEIT         : 03:56:50
# VERSION      : 3.9.161
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
#                Alle Rechte am Design liegen bei Heiko Schäfer.
#                Freie Software unter GPL-3.0-or-later - Weitergabe erlaubt, siehe LICENSE.
#
# ZWECK FÜR MENSCHEN:
# Dieses Programm dient als intelligente Brücke zwischen menschlicher Sprache 
# und komplexer Computer-Automatisierung. Es ermöglicht die berührungslose 
# Steuerung des Betriebssystems, das Diktieren von Texten in die Zwischenablage 
# und die effiziente Sortierung von Dokumenten (z.B. ARGE/Privat) durch 
# Sprachbefehle. Es wurde entwickelt, um Workflows zu beschleunigen und die 
# Interaktion mit Technik natürlicher zu gestalten.
#
# TECHNIK:
# - Engine: Faster-Whisper (distil-large-v3) für DE/EN Erkennung.
# - UI: Tkinter mit nativem TUXPLAYER-Branding (Inkscape-basiert).
# - Integration: xdotool zur Steuerung externer Fenster (Sort-System).
#   Text wird unter Wayland mit ydotool getippt, nicht kopiert — siehe
#   V3.9.19 weiter unten.
#
# NEU IN V3.9.141 (08.11.2026, 14:54) — WECKWORT SOFORT: RAUSCHWERT AUS DEN
# STILLEN RAHMEN, NICHT AUS DER GANZEN AUFNAHME:
# - WAS: Die Verwerf-Schwelle (6 x Rauschen) bekommt ihr Rauschen auf
#   dem PipeWire-Weg jetzt aus dem leisesten 80-ms-Rahmen der Aufnahme
#   (PW_VAD_RUHE, gesetzt in _record_pipewire_vad()), nicht mehr aus
#   dem Effektivwert ueber die ganze Aufnahme. Enthaelt jede Aufnahme
#   Sprache, stand das Minimum sonst auf Sprachhoehe.
# - WARUM: Heiko, 08.11.2026: "Wenn ich Hey Comtux sage und Hotword
#   angeklickt habe, dann muss der eigentlich sofort funktionieren."
#   Laeufe 13:39 und 14:11: Rauschen 0,043 bis 0,048 aus lauter
#   Sprachaufnahmen, Schwelle 0,26 bis 0,29, das Weckwort mit 0,07 bis
#   0,09 wurde sechsmal verworfen, bis einmal drei Sekunden niemand
#   sprach. Im Video 14:11 belegt: Sprechen direkt nach der Begruessung.
# - WIE: eine Modulvariable, am Funktionsanfang auf None gesetzt und am
#   Erfolgsausgang gefuellt; der Loop nimmt sie nur auf dem PipeWire-
#   Weg, sonst wie bisher die Gesamt-RMS. Kein Deckel in
#   aufnahme_schwelle() (Entscheidung Heiko). Alter Code auskommentiert.
#
# NEU IN V3.9.140 (08.11.2026, 07:38) — ALLGEMEINE NAMEN: ZIP-PROGRAMM, KOOHA,
# ECHTES BILDSCHIRMFOTO, VIDEO SCHALTET KEIN MIKROFON:
# - WAS: Mikrofon-Befehle (pactl set-source-mute) treffen nicht mehr,
#   wenn ein Wort mit video, bildschirm oder screen im Satz steht
#   (_mikro_im_videokontext). Kooha hat einen Eintrag ("kooha", gehoert
#   auch "koha"). Ark kennt "zip programm", "zip", "archiv",
#   "archiv programm", "packprogramm"; Hoerformen alek und archivirus
#   werden korrigiert. "screenshot", "bildschirmfoto", "foto vom
#   bildschirm" machen ein Foto (spectacle -b, Spectacle-Standardordner
#   mit Benachrichtigung) statt nur das Fenster zu oeffnen; "spectacle",
#   "spektakel", "spektra" oeffnen weiter nur das Programm.
# - WARUM: Heiko, 08.11.2026: Umsteiger kennen die Linux-Namen nicht;
#   "videoaufnahme starten" schaltete das Mikrofon ein; "mach einen
#   neuen screenshot" meldete nur "laeuft bereits".
# - WIE: Eintraege in APP_REGISTRY und WHISPER_WORD_FIXES, Hilfsfunktion
#   und zwei Pruefstellen in befehl_finden(). Der Foto-Eintrag hat
#   proc None, sonst blockiert ein offenes Spectacle. Alter Code
#   auskommentiert. Keine neuen Texte. Bildschirmaufnahme (Video) und
#   Satzfilter kommen als eigene Auftraege.
#
# NEU IN V3.9.139 (07.11.2026, 22:32) — ERKENNUNG VON ARK UND SPECTACLE:
# - WAS: (1) Der Whisper-Wortschatz nennt Ark und Spectacle immer
#   (PROMPT_VORRANG) und darf 630 statt 600 Zeichen lang sein — mit
#   dem Tokenizer von faster-whisper-small gemessen, mindestens zehn
#   Token Abstand zur Grenze 223. (2) Ark hat einen Eintrag in
#   APP_REGISTRY: "öffne ark", "archivierungsprogramm öffnen". Dazu
#   Wortkorrekturen fuer gehoerte Formen (aak, alk,
#   kdearchivierungsprogramm). "arge" bewusst nicht: Konflikt mit
#   "sort arge" / "sortsystem arge".
# - WARUM: Live-Log 07.11.2026: sieben Versuche, Ark zu oeffnen,
#   endeten mit "kein Befehl gefunden" — Ark stand in keiner Tabelle.
#   Spectacle stand im Wortschatz nur als "spektra", und das
#   abgeschnitten.
# - WIE: drei Stellen, alter Code auskommentiert. Keine neuen Texte.
#
# NEU IN V3.9.138 (07.11.2026, 22:10) — WHISPER: KEIN SCHNITT NACH 7 SEKUNDEN,
# WORTPAAR-SCHLEIFEN ERKANNT:
# - WAS: (A) Im Befehlsmodus darf die PipeWire-Aufnahme so lange dauern
#   wie das Sprechtempo-Profil erlaubt (VAD_MAX_SECONDS, normal 20 s)
#   statt fest record_seconds (7 s); die Lauschphase bleibt bei ihrem
#   kurzen Fenster. (C) ist_halluzination() erkennt auch ein Wortpaar,
#   das sich dreimal oder oefter wiederholt ("spektakal, schli,
#   spektakal, schli, ...").
# - WARUM: Heiko: Whisper soll nicht unterbrechen und nichts erfinden.
#   Live-Log 07.11.2026: ueber 15-mal "Fenster insgesamt 9,1 s" =
#   7 s Aufnahme + 2,1 s Erkennung, Saetze endeten mitten im Wort.
#   max_sec wirkte auf dem PipeWire-Weg (Schalter "sox" aus
#   kanalweg_sichern) gar nicht.
# - WIE: zwei Stellen, alter Code auskommentiert. Keine neuen Texte.
#   Der transcribe-Aufruf ist unveraendert (Entscheidung Heiko).
#
# NEU IN V3.9.137 (07.11.2026, 20:46) — GANZE SAETZE OHNE ABSCHNEIDEN, LAENGERE
# AUFNAHME:
# - WAS: erkannte Saetze und COMTUX-Antworten gehen ungekuerzt in das
#   Feld ERKANNT, in den Verlauf, in die Statusdatei fuer den Web-
#   Monitor und ins Terminal. Bisher 60, 80, 100 oder 120 Zeichen.
#   Dazu die harte Aufnahmegrenze max_sec: schnell 10 -> 15 s, normal
#   15 -> 20 s, langsam 20 -> 25 s; sehr_langsam (30) und auto (20)
#   unveraendert.
# - WARUM: Heiko: "ganze Saetze ohne Abschneiden." Die Wetteransage
#   endete im Web-Monitor mit "Wind 2 Kilometer pr"; Reden ueber der
#   Grenze wurde mitten im Satz in zwei Aufnahmen zerteilt.
# - WIE: die [:N]-Kuerzungen an 20 Log- und Terminalzeilen sind
#   auskommentiert; drei Zahlen in SPRECHTEMPO_PROFILE. Unveraendert:
#   die einzeilige Statuszeile ([:40]), gesprochene Texte, die
#   [scan]-Zeile im Wartezustand (Radiotext), verworfene Zeilen und
#   Halluzinationen, die Stille-Wartezeiten (start/min/max).
#
# NEU IN V3.9.136 (07.11.2026, 20:37) — "BEREIT. ICH HOERE." WIRD NICHT MEHR
# GESPROCHEN:
# - WAS: der Satz nach der Begruessung entfaellt (Vorgabe Heiko,
#   07.11.2026). Kein Ersatzsatz, keine neue Zeile. Der Willkommenstext
#   ist unveraendert.
# - WARUM: Heiko: "Bereit. Ich hoere. entfernen."
# - WIE: der Aufruf in comtux_loslegen() ist auskommentiert, die
#   Konstante bleibt. begruessung_abwarten() wartet weiter das Ende
#   der Begruessung ab, ERST DANACH oeffnet audio_loop() das Mikrofon —
#   es oeffnet nur um die Sprechdauer des Satzes frueher.
#
# NEU IN V3.9.135 (07.11.2026, 19:20) — STATUSPUBLISHER: FELD "prozesse" FUER
# DEN WEB-MONITOR:
# - WAS: StatusPublisher.set_prozesse() und das Feld "prozesse" in
#   comtux_status.json — dieselbe Liste wie die Zeile OFFEN im Reiter
#   HOEREN. Geschrieben vom Programm-Scan in COMTUX_4.py.
# - WARUM: Heiko: "die webgui muss mitschreiben und auch das selber
#   ausgeben wie comtux selber." Der 4.0-Adapter LoopGui hatte seit dem
#   19.10.2026 keinen Publisher, der Web-Monitor zeigte einen
#   eingefrorenen Stand; der Adapter bekommt ihn jetzt (COMTUX_4.py).
# - WIE: drei Zeilen im Publisher, keine Logikaenderung im Kern. Im
#   Docker-Container bleibt das Feld leer (eigener PID-Namensraum).
#
# NEU IN V3.9.134 (07.11.2026, 17:35) — GWENVIEW IN DER PROGRAMMTABELLE:
# - WAS: Eintrag fuer Gwenview in APP_REGISTRY (Start "gwenview &",
#   Erkennung ueber which, Schliessen ueber den Prozessnamen gwenview,
#   Phrasen "gwenview", "bildbetrachter").
# - WARUM: Gwenview lief zweimal, erschien aber nicht in der Zeile OFFEN
#   und war nicht per Sprache zu schliessen — die Anzeige und der
#   psutil-Weg kennen nur Programme aus dieser Tabelle (Fund Heiko,
#   07.11.2026).
# - WIE: ein Tabelleneintrag nach dem Muster von Spectacle, keine
#   Logikaenderung.
#
# NEU IN V3.9.133 (07.11.2026, 16:55) — HINTERGRUND-SCAN: WELCHE PROGRAMME
# DER TABELLE LAUFEN (fuer die Anzeige in COMTUX_4.py):
# - WAS: laufende_programme() liefert ein Eintrag je Programm aus
#   KILLABLE_APPS, das gerade laeuft (Name, Tabellenname, Prozesszahl).
#   EIN Durchgang durch die Prozessliste statt 43 Einzelabfragen; die
#   cgroup wird nur fuer Sandkasten-Prozesse (bwrap, /app/...) gelesen.
#   Gleiche Schutzliste und gleiche Namensregeln wie beim Schliessen
#   (_binary_namen, FLATPAK_KILL_IDS). Ohne psutil: leere Liste.
# - WARUM: Heiko will in der Oberflaeche sehen, was COMTUX an laufenden
#   Programmen erkannt hat, bevor er sie per Sprache schliesst.
# - WIE: nur Lesen, nichts wird beendet. Der Faden und die Anzeige
#   liegen in COMTUX_4.py (prozess_scan_faden, Zeile OFFEN im Reiter
#   HOEREN). Keine Ansage, keine Terminalzeile aus dem Kern.
#
# NEU IN V3.9.132 (07.11.2026, 16:27) — SCHLIESSEN: FENSTERSUCHE STILL,
# PROGRAMME AUCH UEBER IHREN BINARY-NAMEN:
# - WAS: Findet COMTUX ein Programm aus der Tabelle weder als Prozess
#   noch als Fenster, sagt und druckt es nichts mehr (Fenstersuche mit
#   still=True, nur im psutil-Pfad des Schliessen-Zweigs). Rueckfragen
#   und "Mehrere Fenster passen" bleiben. prozesse_von() vergleicht
#   zusaetzlich den Binary-Namen aus dem Startbefehl der Programmtabelle
#   (_binary_namen(): erste Komponente, bei Symlinks das Ziel — zoom ->
#   ZoomLauncher, libreoffice -> soffice), weiter nur GANZE Namen, nie
#   Kommandozeile. Flatpaks nur ueber die cgroup (Entscheidung Heiko:
#   generische --command=-Namen wie run.sh koennten Fremde treffen).
# - WARUM: "findet nichts, tut es nichts, auch still." Und: Befehlsname
#   mit PID und Binary-Namen verknuepfen — Zoom ("/opt/zoom") und
#   Element ("/usr/bin/element") fand psutil bisher nicht.
# - WIE: Parameter still in fenster_schliessen_versuch(), neue Funktion
#   _binary_namen(). Getestet mit Dummy-Prozessen (kopiertes /bin/sleep
#   als bitwig-studio / telegram-desktop) und Fake-Fensterliste.
#
# NEU IN V3.9.131 (07.11.2026, 12:04) — PSUTIL: BEIM SCHLIESSEN NUR NOCH
# DAS GEMEINTE PROGRAMM:
# - WAS: Beim Schliessen eines Programms aus KILLABLE_APPS sucht COMTUX
#   mit psutil die echten Prozesse des Programms (prozesse_von(): nur
#   Prozessname oder Dateiname der Programmdatei GENAU, Flatpak ueber
#   die cgroup app-flatpak-<ID>) und beendet genau diese hoeflich per
#   SIGTERM, nur die Wurzelprozesse (prozesse_beenden()). Laeuft das
#   Programm nicht, wird nichts auf Verdacht geschlossen — die
#   Fenstersuche (Regeln aus Teil A) entscheidet, still. Fehlt psutil,
#   wird nichts geschlossen. _PROZESS_SCHUTZ: COMTUX selbst mitsamt
#   allen Eltern, Konsole, Claude Code, Shells, plasmashell, KWin.
#   Keine neue Ansage, keine neue Terminalzeile (Entscheidung Heiko:
#   ausfuehren, nicht dazwischenreden). "X wird beendet" bleibt.
# - WARUM: "pkill -f discord" traf jeden Prozess mit dem Wort in der
#   Kommandozeile — am 07.11.2026 die Shell von Claude Code. "whatsapp
#   schliessen" schickte fuenfmal "flatpak kill" an Whatsie, das gar
#   nicht lief, waehrend WhatsApp Web im Chrome offen war.
# - WIE: psutil>=7.0 in requirements-4.0.txt (im venv: 7.2.2). Die alte
#   pkill-Zeile ist auskommentiert, nicht geloescht. Getestet mit
#   harmlosen Dummy-Prozessen (kopiertes /bin/sleep) und Fake-Fenster-
#   liste, ohne ein echtes Programm zu beenden.
#
# NEU IN V3.9.129 (07.11.2026, 10:42) — "KDE" IST KEIN PROGRAMMNAME,
# ARK-VARIANTENWOERTER ERGAENZT:
# - WAS: "kde" steht jetzt in _FENSTER_FUELLER. Fuer Ark kommen weitere
#   von Whisper falsch gehoerte Woerter in _FENSTER_VARIANTEN (arge,
#   aleg, aude, auge, alex, aeg, aug, "a g", ag). Bewusst nicht drin:
#   "ab", "aus", "auf", "an".
# - WARUM: "kde" steckt in der Klasse fast jedes KDE-Fensters. "schliesse
#   kde arg" traf damit entweder mehrere Fenster (Rueckfrage "Welches
#   genau?") oder, bei nur einem offenen KDE-Fenster, das falsche
#   (Pruefung mit Fake-Fensterliste, 07.11.2026). Entscheidung Heiko:
#   "KDE ist die Oberflaeche und hat hier mit nichts zu tun."
# - WIE: zwei Tabelleneintraege, keine Logikaenderung. Die
#   Variantenersetzung laeuft weiter VOR dem Fuellwort-Filter, "kde
#   archivierungsprogramm" wird also als Ganzes zu "ark". Getestet mit
#   Fake-Fensterliste und Attrappen: alle 23 Faelle aus Teil A und die
#   neuen kde-/Varianten-Faelle.
#
# NEU IN V3.9.127 (07.11.2026, 09:32) — FALSCHES SCHLIESSEN VERHINDERN
# (TEIL A):
# - WAS: Am 06.11.2026 wurden "Emoji-Auswahl" (ueber "aus" als Wortanfang
#   von "auswahl") und "Spectacle" (ueber das Wort "nicht" im Titel
#   "Nicht gespeichert* — Spectacle") faelschlich geschlossen. Drei
#   Regeln im Fenster-Rueckfall (fenster_schliessen_versuch):
#     b) Wortanfang-Treffer in _fenster_treffer() erst ab 4 Zeichen,
#        kuerzere Woerter treffen nur noch exakt.
#     c) Mehr als 3 Restwoerter nach Abzug der Schliessen- und
#        Fuellwoerter sind ein Satz, kein Befehl — die Fensterliste wird
#        dann gar nicht erst abgefragt. Terminalzeile dazu (VORLAEUFIG).
#     d) Rueckfrage ueber _bestaetigt(), wenn der Treffer nur ueber den
#        Titel kam oder der Titel eine Ungespeichert-Markierung traegt
#        (_unsaved_markierung(): Stern vor dem Trenner, "nicht
#        gespeichert", "ungespeichert", "[modified]"). Zwei Texte
#        (_FENSTER_RUECKFRAGE_TITEL / _UNSAVED), beide VORLAEUFIG —
#        Wortlaut entscheidet Heiko. Browser-Text unveraendert.
#   AUSNAHME ARK (Vorgabe Heiko, 07.11.2026): ist das gesuchte Wort
#   "ark" (auch aus "arg"/"a" ueber _FENSTER_VARIANTEN) und das Ziel hat
#   die Klasse org.kde.ark, wird OHNE jede Rueckfrage geschlossen, auch
#   bei Ungespeichert-Markierung und auch bei Treffer nur ueber den
#   Titel. Nur fuer Ark.
# - WARUM: kurze Woerter ("aus", "ein", "neu", "nicht") hatten keinen
#   Fehlerpuffer gegen Wortanfaenge in Fenstertiteln, und ein ganzer
#   gesprochener Satz lief ungebremst in die Fenstersuche.
# - WIE: reine String-Logik, keine neue KWin-Abfrage. closeWindow()
#   bleibt, kein pkill. Schwelle _FENSTER_FUZZY_MIN 0.92 unveraendert.
#   Getestet mit Fake-Fensterliste und Attrappen fuer _kwin_fensterliste,
#   _kwin_fenster_zu, _bestaetigt und speak — kein echtes Fenster, kein
#   Mikrofon, keine Ansage.
#
# NEU IN V3.9.19 (10.10.2026, 21:34):
# - Sprachausgabe wurde am Anfang UND am Ende abgeschnitten. Der Vorlauf
#   stand schon auf 1200 ms, es fehlte trotzdem — die Messung zeigte
#   warum: Piper hat Real-Time-Factor 0.38, 219 Zeichen ergeben 11.9 s
#   Audio. Die Zeitgrenze fuer aplay lag aber FEST bei 20 s, die fuer
#   Piper ebenso. Eine Ollama-Antwort von 350 Zeichen wurde damit mitten
#   im Satz gekillt, bei noch mehr Text starb schon die Synthese und
#   schrieb eine WAV, die mitten im Wort endet.
#   Jetzt richten sich alle drei Grenzen nach der Laenge (Player:
#   WAV-Dauer + 15 s; Piper: 0.06 s je Zeichen + 10 s; espeak: 0.12 s je
#   Zeichen + 10 s; nie unter 20 s). Zusaetzlich liegt Stille HINTER der
#   Ausgabe (tts_nachlauf_ms, 300 ms): aplay schliesst den Stream nach
#   dem letzten Sample, die USB-Karte verwirft ihren Puffer — so wird
#   nur noch die Stille abgeschnitten. Die Logzeile stellt Soll gegen
#   Ist: "[Ton: aplay, 13.7s von 13.7s]".
# - Das Klipper-Fenster kam nach JEDEM Diktat dazwischen. Nicht erkannter
#   Text ging immer ueber wl-copy, und jedes Zwischenablage-Ereignis holt
#   den Klipper von Plasma nach vorne — der Fokus lag danach dort statt
#   im Editor. Jetzt wird direkt getippt (config.json: diktat_ziel).
#   Dabei kam heraus, dass wtype auf KDE NICHT geht: KWin gibt
#   zwp_virtual_keyboard_v1 nicht frei ("Compositor does not support the
#   virtual keyboard protocol"). COMTUX fragt deshalb einmal mit leerem
#   Text und nimmt sonst ydotool (ueber /dev/uinput, unterhalb des
#   Compositors; einmalig: systemctl --user enable --now ydotool.service).
#   Bleibt beides zu, greift die Zwischenablage als letzte Ebene.
# - safe_type() und safe_key() riefen im X11-Zweig SICH SELBST auf, also
#   eine Endlosrekursion. Auf X11 war beides unbenutzbar.
# - SoX (rec) nimmt jetzt auch auf, nicht nur zum Messen:
#   audio_backend = "sox" liest Rohdaten direkt aus der Pipe
#   (-t raw -r 16000 -c 1 -b 16) und rechnet selbst auf 16 kHz Mono um —
#   der Weg fuer Interfaces, die kein 16 Bit koennen. Mit sox_vad = true
#   erkennt SoX das Sprachende selbst, Rauschen erreicht Whisper dann
#   gar nicht.
# - Ghost-Eingaben: der Filter kannte nur wiederholte WOERTER. Durch
#   gingen "ffff", "waaaaah", "mhhhh", "thank you", "you" und
#   "we got a big call on". Jetzt drei Muster zusaetzlich: dasselbe
#   Zeichen vier Mal in Folge (im Deutschen gibt es das nicht —
#   "Schifffahrt" hat drei f und bleibt stehen), eine Liste bekannter
#   Untertitel-Rueckstaende aus Whispers Trainingsdaten, und der Anteil
#   eindeutig englischer Woerter (ab drei Woertern, ab zwei Dritteln).
#   Die Wortliste enthaelt bewusst nichts, was auch deutsch ist (in, an,
#   was, will, hat, die, der, man, so, ist). Wie beim Konfidenz-Filter:
#   zeigt der Text auf einen bekannten Befehl, bleibt er stehen.
#
# NEU IN V3.10.53 (18.10.2026) — DIE AUTOMATIK HAT SICH SELBST
# ABGESCHALTET:
# - Gemeldet als "der erkennt die automatische Umschalterei nicht mehr",
#   und auf die Vermutung, es sei so eingestellt worden, kam die
#   richtige Antwort: "Ich habe nichts verboten."
#   Der erste Eintrag der Geraeteliste heisst "Automatisch erkennen
#   (empfohlen)" und hat keinen Index. _save_settings schrieb diesen
#   MENUETEXT trotzdem als Mikrofonnamen nach config.json:
#       audio_device      = None
#       audio_device_name = "Automatisch erkennen (empfohlen)"
#       audio_quelle      = "Automatisch erkennen (empfohlen)"
#   Zwei Folgen: detect_input_device() suchte beim Start ein Mikrofon
#   dieses Namens und fand keines — und gewuenschtes_geraet() gab den
#   Satz als AUSDRUECKLICHEN Wunsch zurueck. Ein ausdruecklicher Wunsch
#   beendet mikrofon_besser_suchen() in den ersten Zeilen. Die Automatik
#   zu waehlen schaltete also die Automatik ab. Jetzt heisst Automatik:
#   kein Name. Dasselbe in 4.0 (mikrofon_waehlen).
# - Und der Grund, warum das so lange unsichtbar war: dass eine
#   Mikrofonwahl die Suche abschaltet, stand nirgends ausser im
#   Quelltext. Der Einstellungen-Reiter sagt es jetzt hin — ein
#   gewaehltes Mikrofon gilt fest, mit "Automatisch erkennen" wechselt
#   COMTUX dorthin, wo wirklich gesprochen wird.
# - Zur Einordnung, nachgesehen statt vermutet: der Eintrag ist in fuenf
#   Tagen ueber drei Geraete gewandert (13.10. Scarlett Solo, 14.10.
#   Studio 1824c, 15.10. papalook). Das ist kein Verbot, das ist
#   mitgeschriebener Zustand.
#
# NEU IN V3.10.52 (18.10.2026) — WAS DER STRESSTEST MIT MUSIK ERGAB:
#
#   Gemessen wurde nicht am Gefuehl, sondern an einem Mitschnitt: Tony
#   (Sonic Visualiser) lief waehrend des Tests auf DEMSELBEN Mikrofon
#   mit, 6:33 Minuten, 1573 Frames zu 0,25 s. Alles Folgende steht auf
#   diesen Zahlen.
#
# - Die Sprachschwelle richtet sich jetzt nach dem Raum. Der
#   Grundpegel der Musik lag bei RMS 0.1965, vad_speech_thresh bei
#   0.035 — sechzehnfach darunter. Damit galten 95.4 % der Zeit als
#   Sprache, die Sprachende-Erkennung sah nie eine Pause und schnitt
#   nie. Siehe VAD_GERAEUSCH_FAKTOR.
# - Mit DECKEL, und das ist kein Zusatz, sondern Bedingung: ohne ihn
#   verliert dasselbe Verfahren bei lauter Musik 20 % der Sprache
#   (Silero-VAD als Massstab). Mit Deckel 100 %.
#
# WAS AUSDRUECKLICH NICHT GEBAUT WURDE, UND WARUM:
#
# - Silero-VAD vor Whisper (faster_whisper kann das ueber vad_filter).
#   An denselben Stellen gemessen: Text gleich oder schlechter,
#   Konfidenz schlechter (-0.93 statt -0.23). Musik und Stimme liegen
#   ZEITGLEICH uebereinander; ein Sprachdetektor findet Sprache in der
#   Zeit, er trennt keine Quellen.
# - Bandpass auf das Sprachband. Trennschaerfe zwischen Sprache und
#   Rest: Breitband 0.39, Band 300-3400 Hz 0.28, Band 1000-3400 Hz
#   0.23 — der Filter macht es SCHLECHTER. Die Musik hat selbst
#   Gesang und ist genauso breitbandig wie die Stimme.
# - Kuerzere Fenster bei Laerm. Dieselbe Stelle, verschiedene Laengen:
#       15s  Konfidenz -0.33  'hey comtux, starte, bitwig, studio'
#        8s  Konfidenz -0.55  'musik, beende, firefox, starte, bitwig'
#        6s  Konfidenz -0.69  'beende, firefox, bitwig, studi'
#        4s  Konfidenz -0.64  'hektonux, starte, oeffne, firefox, ...'
#   Unter 10 Sekunden plappert Whisper den INITIAL_PROMPT zurueck —
#   "beende, firefox, lautstaerke" steht woertlich darin. Kurze
#   Fenster erfinden also Befehle, die niemand gesagt hat. Das ist das
#   Gegenteil von dem, was gewollt war.
# - "sprache": "de" statt "auto". An zehn Stellen geprueft: auto
#   erkannte 10 von 10 als Deutsch, der Text war ZEICHENGLEICH. Die
#   englischen Erfindungen im Protokoll ("hello, my name is tykel")
#   stammen aus Schnipseln OHNE Sprache, und die faengt der
#   Erfindungs-Filter ohnehin ab. Eine Umstellung waere Kosmetik.
#
# WAS DER TEST SONST GEZEIGT HAT: COMTUX versteht bei laufender Musik
# richtig. Aus dem Mitschnitt, 15-Sekunden-Fenster, unveraendertes
# Modell "small": 'hey comtux, starte, bitwig, studio' bei Konfidenz
# -0.33. Das Weckwort kam ueber das tiny-Modell in 1,40 s. Die Grenze
# liegt nicht in der Erkennung, sondern in der Physik: war die Musik
# so laut wie die Stimme, hilft nur ein naeheres oder richtendes
# Mikrofon — oder leisere Musik.
#
# NEU IN V3.10.51 (18.10.2026) — TAUB DURCH ZWEI WIDERSPRUECHLICHE
# EINSTELLUNGEN, UND EINE ABSCHALTUNG, DIE SICH NICHT ANSPRECHEN LIESS:
# - Gemeldet als "COMTUX hoert ueberhaupt nicht mehr zu, schaltet ab".
#   In config.json standen zwei Dinge, die sich widersprachen:
#       "audio_device":  "pw:alsa_input...papalook_AF_925..."
#       "audio_backend": "sox"
#   Der sox-Zweig in audio_device_waehlen() steigt sofort aus und laesst
#   die ganze Geraetesuche weg. Das im Fenster gewaehlte Mikrofon wurde
#   damit nie aufgeloest, ACTIVE_PW_QUELLE blieb leer — und aufgenommen
#   wurde ueber _record_sox(): sieben Sekunden am Stueck, ohne jeden
#   VAD-Schnitt. Bei laufender Musik ist in jedem dieser Bloecke Musik,
#   der Pegel kommt ueber min_aufnahme_rms, und Whisper bekommt sieben
#   Sekunden Musik zu hoeren. Aus dem Protokoll des Tages:
#       11:38:26  erkannt: "hello, my name is tykel."
#   Das hat niemand gesagt. Ein Weckwort faellt in sieben Sekunden
#   Musik nicht auf, also kam kein Befehl durch, also schaltete die
#   Leerlauf-Abschaltung nach einer Minute ab — mit der Begruendung, es
#   habe ja niemand etwas gewollt. Jetzt schlaegt eine ausdruecklich
#   gewaehlte "pw:"-Quelle den vorgegebenen Aufnahmeweg: der sox-Weg
#   ist fuer Interfaces gedacht, die kein 16 Bit koennen, nicht fuer
#   ein USB-Mikrofon mit eigener PipeWire-Quelle. Damit laeuft auch
#   wieder der Schnitt am Satzende — das ist der Grund, warum es
#   "so lange dauert": sieben feste Sekunden statt Sprachende.
# - Als Lebenszeichen zaehlte bis hierher nur ein VERSTANDENER Befehl.
#   Wer dreimal etwas sagt und dreimal falsch verstanden wird, hatte
#   nach dieser Rechnung eine Minute lang nichts getan — und wurde
#   mitten im Sprechen abgeschaltet. Ansage vom 18.10.2026: "solange
#   das Mikro was hoert, nicht abschalten." Jetzt faengt die
#   Leerlauf-Frist bei JEDER Aufnahme mit wirklichem Pegel von vorn an,
#   an der Stelle, an der beide Aufnahmewege zusammenlaufen (also hinter
#   min_aufnahme_rms, es geht nicht um Rauschen). Eine offene Rueckfrage
#   ("bist du noch da") ist damit ebenfalls beantwortet.
#
# NEU IN V3.10.50 (16.10.2026) — LATENZ UND BESTAETIGUNG:
# - Das Weckwort kostete fast sieben Sekunden, und keine davon war
#   Rechenzeit. Gemessen am Protokoll vom 16.10.2026, 00:25:
#
#       [scan] 'hey, comtux!'  ->  Ausgabe: Ja?  ->  [Ton: aplay, 2.5s]
#       Erkannt: '...'  (Fenster insgesamt 11.9s)
#
#   Zwei Ursachen, beide nachgesehen statt geraten:
#     1. _record_pipewire() nahm eine FESTE Dauer auf — 5 s im
#        Wartezustand, 7 s im Befehlsmodus. "hey comtux" dauert
#        1,2 s; die restlichen 3,8 s waren Stille, die aufgenommen,
#        uebertragen und von Whisper mitdekodiert wurde. sox_vad in
#        config.json half nicht: der Schalter wird nur in
#        _record_sox() gelesen, und sobald es eine PipeWire-Quelle
#        gibt, laeuft die Aufnahme ueber pw-record. Eine
#        Einstellung, die nichts tut, ist schlimmer als keine.
#        Jetzt gibt es _record_pipewire_vad(): sie liest den
#        laufenden Strom in 80-ms-Rahmen und hoert am SATZENDE auf.
#        Abschaltbar ueber config.json -> pipewire_vad = false.
#     2. Das "Ja?" selbst brauchte 2,5 s fuer zwei Buchstaben. Darin
#        steckten 1200 ms tts_vorlauf_ms, 300 ms Nachlauf und eine
#        frische Piper-Synthese bei JEDEM Weckwort. quittung() nimmt
#        dafuer jetzt eine einmal erzeugte WAV aus
#        ~/.cache/comtux/quittung/ und einen kurzen Vorlauf
#        (tts_vorlauf_kurz_ms, Standard 400 ms). Der lange Vorlauf
#        bleibt fuer ganze Saetze — er ist dort noetig, siehe
#        V3.9.19.
#   Dazu faellt in der reinen Lauschphase weg, was dort niemand
#   braucht: der volle Whisper-Wortschatz (595 Zeichen Vorgabe,
#   HOTWORD_PROMPT statt INITIAL_PROMPT), die Kopie der Aufnahme fuer
#   die Tonhoehen-Analyse und die Eingangssuche ueber alle Geraete.
#   Das allein genuegt aber NICHT fuer "unter einer Sekunde", und das
#   liegt an etwas, das sich nicht wegstellen laesst: Whispers Encoder
#   rechnet immer ein Fenster von 30 Sekunden, egal wie kurz der Ton
#   ist. Gemessen mit derselben Aufnahme "Hey Comtux." (1,27 s):
#       5,0 s Ton (feste Dauer)  ->  4,52 s Erkennung
#       1,3 s Ton (VAD-Schnitt)  ->  3,95 s Erkennung
#   Die Wartezeit faellt also um 3,3 s, die Rechenzeit bleibt. Darum
#   hoert in der Lauschphase 'tiny' zu (0,29 s statt 2,15 s fuer
#   dieselbe Aufnahme) und das Hauptmodell uebernimmt, sobald mehr als
#   das Weckwort gesagt wurde — siehe HOTWORD_MODELL_STANDARD, mit dem
#   Gegenbefund aus Commit 7f657c3 vom 07.10.2026, der 'base' fuer
#   BEFEHLE ausdruecklich verworfen hat.
#   Gemessen ergibt das ab Satzende: 0,45 s Stille-Schwelle + 0,29 s
#   Erkennung = Weckwort nach 0,74 s. Das "Ja?" spielt danach 1,45 s
#   statt 2,5 s.
# - Die Bestaetigung eines gefaehrlichen Befehls war nicht zu geben.
#   Im selben Protokoll:
#
#       Achtung! suspend erkannt. Bitte nochmal sagen zur Bestaetigung.
#       Befehl (aktiv): 'pc schlafmodus'
#       App-Cooldown: Warte noch 1s (suspend)
#
#   Der Pro-App-Cooldown (20 s) stand VOR der Bestaetigungspruefung
#   und setzte seinen Zeitstempel schon bei der ersten Nennung. Die
#   Bestaetigung lief damit in die Sperre, die der Befehl selbst
#   ausgeloest hatte — und nach 45 s Weckwort-Fenster musste man
#   wieder "hey comtux" sagen, was den Zeitstempel erneut setzte.
#   Ein Befehl, der sich nicht bestaetigen laesst, ist kaputt.
#   Jetzt steht die Bestaetigung VOR beiden Cooldowns, gefaehrliche
#   Befehle unterliegen ihnen gar nicht (ihr Zwei-Stufen-Schutz ist
#   strenger), und BESTAETIGUNG_BIS haelt COMTUX fuer
#   bestaetigung_direkt_s Sekunden (Standard 10) ohne Weckwort im
#   zuhoerenden Zustand.
# - "schaltet den pc auf suspend." wurde verworfen ("das war ein
#   Satz, kein Befehl"), weil "schaltet" und "pc" der
#   Imperativ-Schranke fremd waren. Beide stehen jetzt in
#   BEFEHL_BEIWORT. Die Schranke selbst bleibt, wie sie ist — sie
#   haelt den Radiotext, siehe tests/test_radio_filter.py.
# - Der Abschied wurde zweimal gesprochen. Ursache war NICHT nur der
#   doppelte Signalbehandler (den vermutete die Notiz vom 15.10.):
#   die Leerlauf-Abschaltung rief verabschieden() UND danach
#   beende_komplett(), und beende_komplett() verabschiedet selbst.
#   Der erste Aufruf ist weg, und verabschieden() haelt zusaetzlich
#   einen Riegel: einmal gesagt, nie zweimal — egal von welchem der
#   vier Beendigungswege. Dazu signale_loesen(): die 4.0-Oberflaeche
#   meldet die Behandler von 3.9 ab, bevor sie ihre eigenen setzt,
#   und signale_verbinden() setzt danach keine mehr.
# - Das eingestellte Mikrofon wird direkt angesprochen. Die
#   Eingangssuche nach 45 s Schweigen startete bisher bei JEDEM
#   Durchlauf pw-dump, auch wenn das gewaehlte Geraet laengst aktiv
#   war; jetzt endet sie davor, ohne einen einzigen Unterprozess.
#   Und die Pegelschranke im sox/PipeWire-Weg stand fest bei 0.015,
#   waehrend config.json 0.012 sagte — zwei Zahlen fuer dieselbe
#   Frage, die kleinere wirkungslos. Verworfen wurde dort stumm.
#   Jetzt gilt min_aufnahme_rms in BEIDEN Wegen, und der verworfene
#   Pegel steht im Protokoll. Nebenbei hebt der neue VAD-Schnitt den
#   gemessenen Pegel von selbst: 1,2 s Sprache in 7 s Aufnahme
#   ergaben RMS 0.0116, dieselbe Sprache ohne die Stille liegt
#   darueber.
#
# NEU IN V3.10.49 (13.10.2026):
# - CT startete pausiert. Ursache war nicht der Code, sondern eine
#   ALTE Steuerdatei: ~/.local/share/comtux/comtux_control.json stand
#   auf {"running": false}, vom letzten Pausieren ueber die Web-UI. Sie
#   ueberlebt das Beenden, und der Loop las sie beim naechsten Start
#   als frische Anweisung — zwanzig Sekunden nach "System bereit" stand
#   "Pausiert". Jetzt wird der Zeitstempel der Datei beim Start
#   uebernommen (es gilt nur, was DANACH gedrueckt wird) und die Datei
#   sofort auf den wahren Zustand gebracht.
# - Ampel am Tray-Symbol, drei Zustaende statt zwei:
#       gruen   aktiv     hoert zu oder wartet auf das Weckwort
#       orange  pausiert  Erkennung voruebergehend gestoppt
#       rot     fehler    Mikrofon offline, Aufnahme gestoert
#   Rot fehlte. Ohne das sah ein totes Mikrofon genauso aus wie ein
#   laufendes — und genau diese Lage hatte CT heute mehrfach. Gesetzt
#   wird es, wo es auffaellt: nach drei Fehlversuchen, nach acht
#   stillen Aufnahmen und wenn kein Eingang mehr Ton liefert. Kommt
#   wieder etwas an, wird es wieder gruen.
#   True/False bleibt als Aufruf erlaubt, damit aeltere Stellen stimmen.
# - Datum und Uhrzeit stehen zweizeilig und das Feld ist breiter
#   (138 -> 198 px). In einer Zeile wurde beidseitig abgeschnitten: aus
#   "Di 13.10.2026  22:12:05" wurde "3.10.2026  22:1". Ein Label kuerzt
#   links UND rechts — man sieht also nicht einmal, dass etwas fehlt.
#   Die Kopfzeile ist dafuer 10 px hoeher; die neuen Maße stehen auch
#   in KOPFZEILE_ENTWURF.md, und tests/test_kopfzeile.py haelt beide
#   gegeneinander.
#
# NEU IN V3.10.48 (13.10.2026):
# - Kopfzeile ohne Kasten-Rahmen. Heiko: "ohne den haesslichen Rahmen
#   links und rechts vom Logo wuerde das besser aussehen". Was trennt,
#   ist jetzt Abstand statt eines Kastens.
# - Die doppelte Aussage ist weg: vorher standen COMTUX-Schriftzug UND
#   rundes TUXPLAYER-Zeichen nebeneinander, dazu die Zeile
#   "COMTUX v3.9.x | comtux.app" direkt darunter — dreimal dasselbe auf
#   engstem Raum. Jetzt ein Logo, und die Version steht im Fenstertitel.
# - Die Felder sitzen an FESTEN Koordinaten (KOPF_X_*, KOPF_B_*) statt
#   per pack(). Liegt eine Datei kopfzeile.png, wird sie als
#   Hintergrund gezeichnet und das eingebaute Logo entfaellt: die
#   Gestaltung kommt dann ganz aus Inkscape, ohne dass eine Zeile
#   Python angefasst wird. Das ist die Entkopplung, um die es ging —
#   in Tkinter, denn COMTUX hat kein Qt: 82 tk.-Aufrufe, null Qt.
#   QSS und PyQt-Widgets gibt es hier nicht; das waere eine Portierung
#   des ganzen Fensters, keine Vorbereitung.
# - Die Maße stehen in KOPFZEILE_ENTWURF.md und im Code, und
#   tests/test_kopfzeile.py haelt beide gegeneinander. Ein verschobenes
#   Feld faellt damit sofort auf und nicht erst, wenn das Bild fertig
#   ist.
#
# NEU IN V3.10.47 (13.10.2026):
# - Mikrofonwechsel im Fenster wirkt jetzt wirklich. Gemeldet:
#   "Gespeichert und sofort aktiv", oben im Kopf stand aber weiter das
#   alte Geraet, und CT reagierte auf keine Spracheingabe mehr.
#   Zwei Ursachen, beide behoben:
#   1. Ausgeloest wurde der Wechsel nur, wenn sich der INDEX aendert.
#      Waehlt jemand ein anderes Geraet mit demselben Index — oder ist
#      er fuer beide None, weil der Anzeigename in der Liste nicht
#      gefunden wurde —, blieb alles stehen. Jetzt zaehlt auch der Name.
#   2. Nach einem erfolgreichen PipeWire-Wechsel lief IMMER noch
#      waehle_audio_geraet(), und das setzt ACTIVE_AUDIO_DEVICE_NAME
#      und AUDIO_BACKEND auf den PortAudio-Weg zurueck. Der Wechsel war
#      eine Zeile spaeter wieder weg. Jetzt entweder — oder.
# - Die Kopfzeile wird beim Speichern sofort neu gezeichnet, nicht erst
#   im naechsten Sekundentakt.
# - Laesst sich das gewaehlte Geraet nicht oeffnen (abgezogen, belegt),
#   sucht CT ein anderes, statt stumm zu bleiben.
# - Vor dem ERSTEN gesprochenen Satz eine halbe Sekunde Pause
#   (tts_geraet_wecken). Zusammen mit dem laengeren Vorlauf aus
#   V3.10.46: keines allein hat gereicht, "Willkomme" fehlte weiterhin.
#
# NEU IN V3.10.46 (13.10.2026):
# - Der erste Satz nach dem Start wurde vorn abgeschnitten: Thomas
#   sagte "...n bei COMTUX" statt "Willkommen bei COMTUX".
#   Nachgerechnet am Protokoll — "[Ton: aplay, 8.1s von 7.8s]", der
#   Satz dauert rund 6.3 s, Vor- und Nachlauf 1.5 s: der Vorlauf WAR
#   da. Das Ausgabegeraet hat trotzdem rund zwei Sekunden verschluckt,
#   weil PipeWire es suspendiert hatte und das Aufwecken dauert.
#   Jetzt bekommt nur der ERSTE Satz 2.5 s Vorlauf (einstellbar ueber
#   tts_vorlauf_kalt_ms). Jede weitere Ausgabe behaelt die kurzen
#   1.2 s: dort ist das Geraet wach, und ein langer Vorlauf waere nur
#   Wartezeit vor jeder Antwort.
#
# NEU IN V3.10.45 (13.10.2026):
# - Das EINGESTELLTE Mikrofon wird zurueckgeholt. Gemeldet: "mein Mikro
#   funktioniert gar nicht mehr, dabei ist PreSonus aktiv gesetzt."
#   CT hoerte auf dem Scarlett, an dem nichts steckte.
#   Beobachtet: PipeWire-Quellen kommen und gehen. Die des PreSonus war
#   beim Start nicht da (die Karte dagegen schon, frei und
#   ansprechbar), CT nahm das Scarlett — und blieb dort, auch als die
#   Quelle Minuten spaeter von selbst zurueckkam. Eine Wahl, die sich
#   nicht zurueckholen kann, ist keine.
#   Jetzt prueft die Suche nach langem Schweigen ZUERST, ob das
#   eingestellte Geraet wieder da ist, und wechselt dann dorthin —
#   ohne dass jemand sprechen muss.
# - Aeltere Konfigurationen gelten weiter. audio_quelle gibt es erst
#   seit heute; wer vorher gespeichert hat, hat nur audio_device_name
#   ("ALSA: Studio 1824c: USB Audio (hw:4,0)  (44100 Hz)"). Daraus wird
#   der Modellname gezogen, statt die Einstellung zu ignorieren.
# - Fehlt die PipeWire-Quelle des Wunschgeraets, nimmt CT es DIREKT
#   ueber ALSA, solange die Karte da ist. Still auf ein anderes Geraet
#   zu wechseln waere in dem Zeitfenster der falsche Schluss.
# - Hilfetext von --help nennt comtux.app statt tuxhs.de.
#
# NEU IN V3.10.44 (13.10.2026):
# - "Hallo Linux-, Mac- und Windows-Welt!" ist entfallen. COMTUX laeuft
#   auf Mac und Windows NICHT — es braucht xdotool, KWin, PipeWire
#   beziehungsweise ALSA und playerctl. Solange die Adresse comtux.app
#   im selben Kasten steht, ist so ein Satz keine Begruessung mehr,
#   sondern eine Zusage, die das Programm nicht halten kann. Jetzt:
#       Hallo Welt!
#       Ich bin COMTUX - dein Sprachassistent fuer Linux.
#       ... alles lokal, ohne Cloud, DSGVO-konform!
#   "Laeuft ohne Internet" ueberzeugt ohnehin mehr als eine Liste von
#   Systemen.
# - Ueberschrift und Fusszeile des Kastens werden gerechnet statt von
#   Hand abgezaehlt. Die alten Leerzeichen passten zum alten, laengeren
#   Text; nach der Aenderung stand die Ueberschrift sichtbar zu weit
#   links. kasten() selbst zentriert bewusst nichts — es fuellt nur
#   rechts auf —, also geschieht es einmal beim Laden.
# - Das Wetter fuer HEUTE nennt jetzt die Regenwahrscheinlichkeit.
#   Im Betrieb kam auf "Kirchentellinsfurt: Regen +11 Grad" prompt die
#   Rueckfrage: "das weiss ich ja schon, aber ich wollte wissen, ob es
#   regnet und ob ich rausgehen kann." Fuer morgen nannte COMTUX sie
#   laengst.
#   Genommen wird der hoechste Wert der noch KOMMENDEN Stunden, nicht
#   der des ganzen Tages: ob es heute Nacht um drei geregnet hat,
#   aendert nichts mehr an der Frage, ob man jetzt losgehen kann.
#   Faellt die ausfuehrliche Abfrage aus, bleibt das Kurzformat.
#
# NEU IN V3.10.43 (13.10.2026):
# - Das erste Strg+C sagt den Hinweis jetzt auch an ("Noch einmal fuer
#   Beenden."). Vorher stand er nur im Terminal — wer nicht gerade
#   dorthin sieht, erfuhr nichts. Inkonsequent war es obendrein: beim
#   Musikstopp zwei Zweige weiter oben sagte COMTUX laengst "Musik
#   gestoppt.".
#   Gesprochen wird in einem eigenen Thread: der Zweig IST ein
#   Signalbehandler, und Piper plus aplay brauchen zusammen gut zwei
#   Sekunden. Blockiert das den Hauptweg, kommt ein zweites Strg+C in
#   dieser Zeit gar nicht an. Der Satz ist kurz, weil das Fenster nur
#   fuenf Sekunden breit ist — ein langer wuerde es selbst auffressen.
#
# NEU IN V3.10.42 (13.10.2026):
# - Das Tray-Symbol zeigt endlich COMTUX. Vorher war es ein
#   selbstgezeichneter Kreis mit den Buchstaben "CT" in der
#   Standardschrift — auf einer dunklen Leiste kaum zu erkennen und mit
#   dem Programm nicht in Verbindung zu bringen. Jetzt das echte Logo
#   (logo_main.png liegt ohnehin als 64x64 bereit); ohne Logo bleibt
#   ein Ring in der Akzentfarbe mit grossem C.
# - Unten rechts sitzt ein Punkt fuer den Zustand: gruen hoert zu,
#   orange pausiert, dazu die Beschriftung "COMTUX — hoert zu". Das
#   Symbol allein sagt nur "laeuft" — die Frage vor einer Kontrollleiste
#   ist aber "hoert es auch wirklich zu". Nachgezogen wird beim
#   Umschalten ueber das Tray-Menue.
#   Zweck des Symbols, am 13.10.2026 nochmal benannt: man soll ueber
#   ALLE Arbeitsflaechen hinweg sehen, dass COMTUX laeuft — nicht nur
#   am Fenster, das gerade irgendwo liegt. Mit dem AppIndicator-Weg
#   (siehe V3.10.41) gilt das jetzt auch wirklich: ein
#   StatusNotifierItem gehoert zur Sitzung, nicht zu einer
#   Arbeitsflaeche.
#
# NEU IN V3.10.41 (13.10.2026):
# - Das Zucken in der KDE-Kontrollleiste kam von COMTUX. Fuer JEDE
#   Aufnahme wurde ein eigener pw-record gestartet und wieder beendet:
#   bei Fenstern von zwei bis sieben Sekunden sind das zehn bis
#   dreissig PipeWire-Streams pro Minute. Die Lautstaerkeleiste zeigt
#   laufende Streams an und baute ihre Liste darum sekuendlich neu auf.
#   Jetzt laeuft EIN Strom durch; vor jeder Aufnahme wird nur das
#   Angesammelte verworfen (sonst antwortet COMTUX auf Saetze, die
#   laengst vorbei sind). Nebenbei faellt die Startzeit je Aufnahme weg
#   — gemessen exakt 1.00 s statt 1.03 s fuer eine Sekunde Ton.
# - Die Mikrofon-Auswahl im Fenster war wirkungslos. Stand
#   audio_backend auf "sox", uebersprang COMTUX beim Start die
#   Geraetesuche und nahm sox_alsa_geraet. Im Aufklappmenue stand
#   "Studio 1824c", darueber "Aktuell aktiv: sox:hw:3,0" — gespeichert
#   wurde die Wahl, benutzt nie. Beim Speichern wird jetzt zusaetzlich
#   der Modellname als audio_quelle abgelegt, und der gilt vor allem
#   anderen. Wirksam wird das sofort, ohne Neustart.
# - Das Tray-Symbol wird modern angemeldet. Unter KDE Wayland erschien
#   ein Dialog "xembedsniproxy moechte Eingabegeraete steuern": pystray
#   nahm ohne das Modul "gi" den Weg "_xorg" und bettete ein altes
#   X11-Symbol ein — wofuer Plasma auf Wayland eine Bruecke starten
#   muss. python-gobject liegt auf dem System bereit, nur sah das venv
#   es nicht. Der Pfad wird jetzt ANGEHAENGT (das venv gewinnt weiter
#   bei jedem Paket) und pystray nimmt "_appindicator", also
#   StatusNotifierItem. Keine Bruecke, kein Dialog. Fehlt gi, bleibt
#   alles beim alten Weg.
#   Das Symbol selbst stammt uebrigens aus Commit 0b48459 vom
#   29.03.2026 — neu ist nur Plasmas Nachfrage.
#
# NEU IN V3.10.40 (13.10.2026):
# - Die Kopfzeile des Hauptfensters zeigt jetzt vier Dinge nebeneinander:
#       SPRACHE | MIKROFON | Logo | CPU | DATUM
#   Sprache und Mikrofon standen bisher nur im Protokoll. Wer das
#   Fenster ansieht, soll ohne Terminal erkennen, WAS COMTUX gerade
#   versteht und WORAUF es hoert — besonders, seit das Mikrofon im
#   laufenden Betrieb wechseln kann.
#   Bei "sprache": "auto" steht dort nicht bloss "auto", sondern
#   "auto · DE": was eingestellt ist, sagt dem Zuschauer nichts, was
#   Whisper zuletzt wirklich erkannt hat dagegen schon.
#   Datum als "Di 13.10.2026  19:18:56" — Punkte im Datum nach dem
#   TUXPLAYER-Standard, Doppelpunkte gehoeren zur Uhrzeit. Der
#   Wochentag steht davor, weil sich die meisten Fragen an COMTUX
#   ("Wetter morgen", Termine) auf Tage beziehen, nicht auf Daten.
#   Aktualisiert wird im Sekundentakt in einem eigenen Thread, mit
#   demselben Weg wie das Temperatur-Widget: gelesen im Thread,
#   angezeigt ueber gui_spaeter() im Haupt-Thread, und nur bei einer
#   AENDERUNG angestossen — sonst laeuft jede Sekunde ein config()
#   durch die Warteschlange und die Anzeige flackert.
#
# NEU IN V3.10.39 (13.10.2026):
# - Der PipeWire-Weg wurde ueberhaupt nicht genommen. Im Protokoll:
#       Aufnahme ueber sox (hw:3,0, aus config.json)
#       Noch still auf 'hw:3,0' (Pegel 0.00052)
#       Seit 8 Aufnahmen kommt gar nichts an
#   Ursache: ALSA nennt dieselbe Karte auf ZWEI Arten —
#       hw:3,0      Kartennummer  (arecord, config.json)
#       hw:USB,0    Kartenkuerzel (PipeWire, api.alsa.path)
#   Der Vergleich traf damit nie, COMTUX blieb auf dem alten ALSA-Weg
#   mit einem Geraet, das nichts lieferte, und wechselte erst nach 16
#   leeren Aufnahmen. hw_vereinheitlichen() loest beide Schreibweisen
#   ueber /proc/asound/cards auf.
# - Der Abschied nennt jetzt comtux.app statt tuxhs.de. COMTUX ist eine
#   Anwendung, und dort wird sie vertrieben; comtux.de zeigt als
#   Weiterleitung auf dieselbe Seite. Damit aendert sich die
#   Entscheidung vom 12.10.2026 ("tuxhs.de bleibt stehen") bewusst.
#   Geschrieben steht sie richtig (comtux.app), gesprochen glatt als
#   "comtux app" — ohne Punkt und ohne Kommas. Die buchstabierte Form
#   ("com tux, Punkt A, P, P") ist am 14.10.2026 wieder rausgeflogen:
#   jede Kommastelle war eine Pause, und aus dem Abschied wurde eine
#   Buchstabieruebung.
#
# NEU IN V3.10.38 (13.10.2026):
# - Das Startfenster richtet sich jetzt nach den ANZEIGEEINSTELLUNGEN
#   von KDE, nicht nach xrandr. Gemeldet: "Splashscreen ist an meinem
#   zweiten Monitor nicht zu sehen, wenn der andere aus ist."
#   xrandr nennt nur die Flaeche, KDE nennt die ABSICHT: welcher Schirm
#   Hauptbildschirm ist (priority 1) und welche ueberhaupt
#   eingeschaltet sind (enabled/connected). Ein abgeschalteter Ausgang
#   faellt damit von selbst weg, ohne Raten an Mauszeiger oder
#   Fensterlage. Gelesen ueber kscreen-doctor; ohne KDE gilt wieder
#   xrandr, und ohne beides das bisherige Verhalten.
#   Arbeitet jemand gerade auf einem der Schirme, gilt dieser —
#   erkannt am aktiven Fenster, dann am Mauszeiger. Das aktive Fenster
#   steht vorn, weil beim Start der Zeiger noch irgendwo liegen kann.
#   Scheinfenster von xdotool (Position -1,-1, Groesse 1x1) werden
#   verworfen.
# - Strg+C schneidet den Abschied nicht mehr ab. Strg+C schickt SIGINT
#   an die ganze Vordergrund-Prozessgruppe — also auch an aplay. Der
#   Satz brach mitten im Wort ab, und die Zeile "[Ton: ...]" fehlte
#   ganz. Der Abspieler laeuft jetzt in einer eigenen Sitzung
#   (start_new_session) und spielt zu Ende, auch waehrend COMTUX schon
#   beendet wird. Zusaetzlich faengt der Abschied BaseException: ein
#   zweites Strg+C ist ein KeyboardInterrupt und damit KEINE Exception —
#   er flog vorher heraus, und die Dienste wurden nicht mehr gestoppt.
#
# NEU IN V3.10.37 (13.10.2026):
# - Beim Start wird nicht mehr wegen Stille gewechselt. Gemeldet:
#   "erster Fehler mit dem Mikro, gehoert nach der Willkommensnachricht."
#   COMTUX hat beim Start das eingestellte Interface gemessen, Stille
#   gefunden, umgestellt — und das auch noch angesagt. Dabei gewann
#   ausgerechnet das lauteste GRUNDRAUSCHEN (ein einfaches USB-Mikrofon
#   mit 0.014) statt des guten Mikrofons, das in einem ruhigen Raum
#   darunter liegt.
#   Der Denkfehler war meiner: beim Start spricht niemand. Stille ist
#   dort der Normalfall, kein Fehler, und ein ruhiges Mikrofon ist kein
#   kaputtes. Gewechselt wird jetzt nur noch, wenn das Geraet gar nicht
#   aufnimmt (belegt, aus, abgezogen). Ob auf dem Eingang wirklich
#   jemand spricht, entscheidet mikrofon_besser_suchen() — und zwar
#   dann, wenn tatsaechlich gesprochen wird.
#
# NEU IN V3.10.36 (13.10.2026):
# - Geraete werden nach NAMEN erkannt, nicht nach Kartennummer. ALSA
#   vergibt die Nummern in der Reihenfolge des Einsteckens: am
#   13.10.2026 war hw:3,0 das PreSonus Studio 1824c — nach dem
#   Abstecken bekam das Focusrite Scarlett Solo dieselbe Nummer, und
#   das PreSonus kam als hw:4,0 zurueck. In config.json steht aber
#   weiterhin hw:3,0. Wer sich darauf verlaesst, oeffnet irgendwann ein
#   anderes Geraet und merkt es nicht.
#   Neuer Schluessel audio_quelle: ein Stueck des Namens genuegt
#   ("PreSonus_Studio_1824c", "papalook", "Input 1 Mic"). Der Quellname
#   traegt das Modell im Text und bleibt gleich, egal in welcher
#   Reihenfolge angesteckt wird. Die Kartennummer wird daraus
#   nachgezogen, statt ihr zu glauben.
#   Ist das Wunschgeraet nicht angeschlossen, sagt COMTUX das und nimmt
#   dann, was da ist — statt stehen zu bleiben.
#
# NEU IN V3.10.35 (13.10.2026):
# - Umstecken auf einen anderen EINGANG wird jetzt bemerkt. Gemeldet:
#   "ich wollte gerade auf einem anderen Kanal mein Mikro testen —
#   nichts erkannt. Das ist voll doof fuer Musikproduzenten, egal
#   welches Audiointerface."
#   Der Grund liegt in der Bauart, und die ist je Geraet verschieden:
#     PreSonus Studio 1824c   -> 18 Eingaenge als EIN Strom. Dort sucht
#       COMTUX den richtigen Kanal bei jeder Aufnahme selbst; ein
#       Umstecken faellt gar nicht auf.
#     Focusrite Scarlett Solo -> jeder Eingang eine EIGENE Quelle. Wer
#       das Kabel von Eingang 1 nach 2 steckt, wechselt damit das
#       Geraet, nicht den Kanal.
#   Die Taubheits-Erkennung half dort nicht. Sie verlangt bitgenaue
#   Stille, und die gibt es auf echter Hardware nicht: gemessen rauschte
#   jeder unbenutzte Eingang zwischen 0.00006 und 0.014 — immer ueber
#   der Grenze von 1e-5. COMTUX schaute also nie wieder nach.
# - Neu: mikrofon_besser_suchen(). Sie laeuft nicht nach Stille, sondern
#   nach SCHWEIGEN. Ist 45 Sekunden lang kein Wort angekommen, werden
#   alle Eingaenge kurz gemessen (je 0.6 s). Gewechselt wird nur, wenn
#   woanders wirklich gesprochen wird: ueber SPRACHE_PEGEL (0.02, also
#   ueber dem Grundrauschen eines einfachen USB-Mikrofons) UND
#   mindestens dreimal so laut wie der aktuelle Eingang. Sonst waere
#   COMTUX zum lautesten Rauschen gewandert statt zur Stimme, und bei
#   knappem Vorsprung haette es zwischen zwei Eingaengen gependelt.
#   45 Sekunden sind lang genug, dass eine normale Sprechpause nichts
#   ausloest, und kurz genug, dass ein umgestecktes Kabel nicht den
#   Abend kostet.
#
# NEU IN V3.10.34 (13.10.2026, Stresstest mit Focusrite Scarlett Solo):
# - Schwerer Messfehler behoben: pw-record schreibt ohne "--container
#   raw" einen AU-Dateikopf in den Datenstrom (er beginnt mit
#   646e732e, also ".snd"). Der Kopf ist bei JEDEM Geraet derselbe —
#   gemessen wurde damit nicht das Mikrofon, sondern der Dateikopf.
#   Alle drei Eingaenge meldeten darauf exakt denselben Pegel 0.8624,
#   und die Wahl war reiner Zufall. Mit "--container raw":
#       papalook AF 925            0.010651
#       Scarlett Input 2 Inst/Line 0.000122
#       Scarlett Input 1 Mic       0.000061
# - Schleifenschaltungen (snd_aloop) fliegen aus der Kandidatenliste.
#   Auf diesem Rechner stand die Schleifenschaltung sogar als
#   STANDARD-Eingabequelle mit 115 Prozent: COMTUX haette dort seine
#   eigene Sprachausgabe gehoert und sich selbst zugehoert. Besonders
#   tueckisch, weil so eine Quelle beim Durchmessen laut ist und jeden
#   Vergleich gewinnt. Monitore ("Monitor of ...") flogen schon vorher
#   raus, aus demselben Grund.
# - Zweite Bauart von Interface beruecksichtigt. PipeWire zeigt nicht
#   jedes Geraet gleich:
#       PreSonus Studio 1824c   -> EINE Quelle mit 18 Kanaelen
#       Focusrite Scarlett Solo -> ZWEI getrennte Quellen (je 1 Kanal)
#                                  mit demselben api.alsa.path
#   Beim Scarlett nannte pactl "Input 2 Inst/Line" zuerst — dort steckt
#   die Gitarre, nicht das Mikrofon. Teilen sich mehrere Quellen einen
#   ALSA-Pfad, gewinnt jetzt der Mikrofoneingang. Entschieden wird an
#   der Beschreibung ("Input 1 Mic"), nicht an der internen Kennung:
#   die heisst bei BEIDEN Eingaengen "Mic1"/"Mic2" und sagt nichts.
#
# NEU IN V3.10.33 (13.10.2026, Stresstest):
# - Umstecken im laufenden Betrieb wird jetzt verkraftet. Gemeldet:
#   "keine Antwort von COMTUX, wenn das Geraet abgesteckt und wieder
#   eingesteckt wird." Zwei Ursachen:
#   1. Die Kandidatensuche mass ueber "hw:" direkt — und bekam auf
#      einem PipeWire-Desktop reihenweise "belegt" fuer Geraete, die
#      voellig in Ordnung sind. Sie laeuft jetzt ueber PipeWire, wo
#      sich auch ein benutztes Geraet messen laesst. Der ALSA-Weg
#      bleibt als Rueckfall fuer Rechner ohne PipeWire.
#   2. Nach dem ersten vergeblichen Anlauf wurde erst nach 30 weiteren
#      Fehlversuchen noch einmal gesucht. Jetzt alle 8 — ein wieder
#      eingestecktes Mikrofon ist damit nach wenigen Sekunden zurueck,
#      auch wenn es eine andere Kartennummer bekommen hat.
# - Der Ladebildschirm war verschwunden. Mein Fehler von heute Mittag:
#   er landete auf dem "primaeren" Schirm — und KDE meldet einen
#   Ausgang auch dann noch als aktiv, wenn der Monitor ausgeschaltet
#   ist (nachgesehen: zwei aktivierte Ausgaenge, einer leuchtete).
#   Jetzt entscheidet der MAUSZEIGER: dort sieht der Mensch hin. Zum
#   Schluss wird die Lage in die Gesamtflaeche hineingezwungen — lieber
#   an der Kante als unauffindbar.
#
# NEU IN V3.10.32 (13.10.2026, nach Recherche zu Linux-Audio):
# - COMTUX nimmt jetzt standardmaessig ueber PipeWire auf, nicht direkt
#   ueber "hw:". Das ist der Kern des Problems, nicht ein Beiwerk.
#   "hw:3,0" verlangt vom Kernel die ALLEINIGE Kontrolle ueber die
#   Karte. Haelt sie schon jemand — auf einem PipeWire-Desktop fast
#   immer PipeWire selbst — gibt der Kernel EBUSY zurueck:
#   "snd_pcm_open error: Device or resource busy". Das ist keine
#   Fehlfunktion, sondern die Natur von "hw:".
#   Am 13.10.2026 an der Hardware nachgemessen, waehrend COMTUX lief:
#       sox -t alsa hw:3,0 ...          -> Device or resource busy
#       pw-record --target <quelle> ... -> 18 Kanaele, sauber
#   Und andersherum: solange COMTUX eine Karte ueber hw: haelt, nimmt
#   PipeWire deren Quelle aus der Liste. Von drei Eingaengen war nur
#   noch der Loopback uebrig. Beide Wege gleichzeitig gibt es nicht.
# - Mehrkanal-Interfaces sind damit ueberhaupt erst erreichbar. Ueber
#   "--channels" kommen ALLE Eingaenge herein; ohne das mischt PipeWire
#   auf Stereo herunter und ein Mikrofon auf Kanal 4 faellt weg.
# - Der Eingang wird JE AUFNAHME gewaehlt, nicht einmal beim Start
#   erraten. Grund, gemessen mit einem Shure SM7B auf Kanal 4 eines
#   PreSonus Studio 1824c, Regler mittig, stiller Raum:
#       Kanal 4 : RMS 0.000001 bis 0.000017  (schwankt stark)
#       Kanal 3 : Spitze 0.000031 = genau EIN Bit
#   In Stille ist ein angeschlossenes Mikrofon nicht von einem leeren
#   Eingang zu unterscheiden — eine Erkennung beim Start wuerde raten
#   und laege oft falsch. Wird dagegen bei jeder Aufnahme der lauteste
#   Eingang genommen, faellt die Entscheidung in dem Moment, in dem sie
#   zaehlt: wenn jemand spricht. Schweigt alles, ist sie gleichgueltig.
#   Das traegt auf jedem Interface — PreSonus mit 18 Eingaengen,
#   Focusrite Scarlett Solo mit zweien, Mikrofon auf Kanal 1, 2 oder 7.
#   Einzustellen ist dafuer nichts. Steht in config.json ausdruecklich
#   ein Kanal (audio_kanal), gilt weiterhin dieser.
# - Ohne benannte Quelle wird NICHT aufgenommen. pw-record ohne
#   --target nimmt die Standardquelle, also womoeglich ein ganz anderes
#   Geraet — im Versuch kam so der Loopback statt des Mikrofons.
#   Lieber gar nichts aufnehmen als heimlich das Falsche.
#
# NEU IN V3.10.31 (13.10.2026):
# - Geprueft wird jetzt schon BEIM START, nicht erst nach einem Dutzend
#   stiller Aufnahmen: mikrofon_beim_start_pruefen() misst das gewaehlte
#   Geraet einmal und sucht sofort weiter, wenn nichts ankommt. Wer
#   gerade gestartet hat, sprach sonst eine halbe Minute ins Leere.
# - Die Taubheits-Erkennung gab es nur im sounddevice-Zweig —
#   ausgerechnet nicht im sox-Zweig, der hier eingestellt ist. Jetzt in
#   beiden. Ein Geraet, das sich oeffnen laesst und bitgenaue Stille
#   liefert, faellt damit auf jedem Aufnahmeweg auf.
#
# NEU IN V3.10.30 (13.10.2026):
# - Das Ladefenster stand auf einem Zwei-Schirm-Platz zu weit rechts,
#   mit nur einem eingeschalteten Schirm halb daneben. Ursache: Tk kennt
#   nur EIN Rechteck — winfo_screenwidth() liefert die Breite ALLER
#   Schirme zusammen (hier 3840 statt 1920). Ein darauf zentriertes
#   Fenster landet genau auf der Naht. Neu: bildschirm_bereich() fragt
#   die wirkliche Aufteilung bei xrandr ab (geht auch unter Wayland,
#   weil Tk ueber XWayland laeuft) und nimmt den primaeren Schirm.
#   Abgeschaltete Monitore nennt xrandr gar nicht erst, der Fall loest
#   sich damit von selbst. Faellt xrandr aus (Docker, headless), bleibt
#   es beim alten Verhalten. Gilt fuer Ladefenster und Hauptfenster.
# - COMTUX findet jetzt selbst den richtigen EINGANG eines
#   Mehrkanal-Interfaces. Gemeldet am 13.10.2026: ein Shure SM7B steckt
#   auf Kanal 4 des PreSonus Studio 1824c. Das Interface meldet sich als
#   EIN Geraet mit 18 Kanaelen ("pro-input-0"); wer davon einen Kanal
#   anfordert, bekommt den ERSTEN. COMTUX mass darum Pegel 0.00000 und
#   hielt ein voellig gesundes Interface fuer tot.
#   kanal_mit_signal() nimmt einmal ueber alle Kanaele auf und wertet
#   danach jeden Kanal aus derselben Datei aus — das belegt das Geraet
#   nur einmal und ist schneller als Kanal fuer Kanal. Gefunden wird
#   damit auf JEDEM Interface (PreSonus, Focusrite Scarlett und so
#   weiter), ohne dass jemand etwas einstellen muss.
#   Beim Ausfall wird zuerst ein anderer EINGANG desselben Geraets
#   gesucht, erst danach ein anderes Geraet: ein Interface wegen eines
#   leeren Kanals 1 aufzugeben waere der falsche Schluss.
# - Rangfolge beim Eingang, bewusst so herum: ein gefundener Kanal
#   gewinnt nur, NACHDEM der eingestellte nachweislich nichts geliefert
#   hat. Was in config.json steht (audio_kanal), gilt sonst. Und die
#   Automatik schreibt nie etwas zurueck — gespeichert ist gespeichert,
#   beim naechsten Start gilt wieder die Wahl des Benutzers.
#
# NEU IN V3.10.29 (13.10.2026, nachmittags):
# - COMTUX war trotz des Wechsels von heute Vormittag taub. Der Ablauf
#   im Protokoll: hw:3,0 belegt -> Automatik stellt korrekt auf das
#   papalook um -> dann kommt "Mikrofon ueber PipeWire: Studio 1824c
#   Pro" aus config.json zurueck -> "Kein Signal (Pegel 0.00000)" ->
#   und es blieb trotzdem dabei. Danach nur noch "Hoere zu...".
#   Drei Luecken, alle drei geschlossen:
#   1. Der PipeWire-Zweig von waehle_audio_geraet() hat den Pegel gar
#      nicht geprueft, sondern sofort True gemeldet. Der Index-Zweig
#      direkt darunter prueft seit langem und lehnt stumme Geraete ab.
#      Jetzt prueft der PipeWire-Zweig genauso und stellt bei Stille
#      das vorige, funktionierende Mikrofon wieder her.
#   2. Der Erkennungs-Loop merkte Dauerstille nicht: die Aufnahme
#      gelingt ja, sie ist nur leer. Jetzt wird die lauteste Stelle je
#      Aufnahme mitgefuehrt; bleibt sie bitgenau 0, meldet COMTUX das
#      nach 8 Aufnahmen und sucht nach 12 ein anderes Mikrofon.
#      Die Grenze ist bewusst 1e-5 und nicht PEGEL_STUMM: ein stiller
#      Raum liefert Grundrauschen, ein totes Geraet exakt 0.0 — so
#      loest ein leiser Abend keinen Wechsel aus.
#   3. mikrofon_ersatz_suchen() stellte nur ACTIVE_ALSA_DEVICE um. Lief
#      COMTUX gerade ueber sounddevice, blieb der Wechsel wirkungslos.
#      Jetzt geht AUDIO_BACKEND auf "sox" mit: ueber SoX wurde das
#      Geraet gefunden und gemessen, also kann SoX es sicher oeffnen —
#      ob PortAudio das auch kann, ist offen (hier 10 von 22 Geraeten).
#
# NEU IN V3.10.28 (13.10.2026):
# - Ein ausgeschaltetes oder belegtes Mikrofon wird jetzt bemerkt.
#   Gemeldet am 13.10.2026: das PreSonus Studio 1824c war aus, in
#   config.json stand hw:3,0. SoX meldete bei jedem Versuch
#   "Device or resource busy", COMTUX druckte die Zeile ueber 60 Mal
#   und hoerte weiter zu. Dass daneben ein brauchbares Mikrofon steckte
#   (papalook AF 925), hat es nie bemerkt — umgestellt wurde von Hand.
#   Ursache: _record_sox() gab bei einem Fehlschlag Stille in voller
#   Laenge zurueck. Im Loop war das nicht von einem leisen Raum zu
#   unterscheiden, beides fiel durch dieselbe RMS-Schranke. Der
#   sounddevice-Weg zaehlte Fehlversuche seit laengerem, der SoX-Weg
#   nicht.
#   Jetzt: ein Fehlschlag kommt LEER zurueck (AUFNAHME_FEHLGESCHLAGEN),
#   der Grund steht in AUFNAHME_FEHLER_GRUND, und gedruckt wird im
#   Loop — beim 1., 3. und dann jedem 15. Versuch statt sekuendlich.
#   Nach fuenf Fehlversuchen sucht mikrofon_ersatz_suchen() ueber SoX
#   ein anderes ALSA-Geraet, nimmt das mit dem hoechsten Pegel und sagt
#   den Wechsel an. Findet sich keines, wird das gesagt statt stumm
#   weiterzuwarten, und alle 30 Versuche neu gesucht (das Interface
#   kann ja eingeschaltet werden). config.json bleibt unberuehrt: die
#   Umstellung ist Nothilfe, keine neue Einstellung des Benutzers.
# - Neuer Test tests/test_mikrofon_ausfall.py.
#
# NEU IN V3.10.27 (12.10.2026):
# - Erfundenes faellt jetzt VOR dem Weckwort weg. Anlass war ein Abend
#   mit Radio Bob in Zimmerlautstaerke: Whisper hat in 45 Minuten rund
#   80 Aufnahmen transkribiert — Liedtext, Nachrichten, Werbung und
#   seine eigenen Wiederholungsschleifen. ist_halluzination() und
#   ist_fremdsprachig() standen bis hierher HINTER dem Weckwort-Gate.
#   Das Gate hat also erfundenen Text auf Aehnlichkeit zu "comtux"
#   geprueft, bevor jemand ihn als erfunden erkannt hatte. Jetzt stehen
#   beide Pruefungen davor.
# - Satzzeichen-Baender gelten als erfunden. Im Protokoll stand eine
#   Zeile mit rund 400 Unterstrichen. Sie fiel durch alle vier Muster,
#   weil strip(punctuation) die Zeichen restlos abraeumt und gar kein
#   Wort zum Pruefen uebrig bleibt. ist_halluzination() sieht nun auch
#   die rohen Token, vor dem Strippen.
# - Das scan-Protokoll ist gekuerzt (100 Zeichen, dann " ..."). Eine
#   Whisper-Wiederholungsschleife kam mit ueber tausend Zeichen in
#   EINER Zeile und machte das Terminal unlesbar. Der ganze Text steht
#   weiter im Log und in der GUI.
# - weckwort_fuzzy() steht auf Modulebene statt als innere Funktion in
#   der Hauptschleife — nur so ist die Weckwort-Erkennung pruefbar.
#   Verhalten unveraendert.
# - Die Meldung "aber Befehl erkannt" heisst jetzt "Befehlswort im Text
#   — wird geprueft". Sie sagt nur, dass ein Alias im Text VORKOMMT;
#   ob daraus ein Befehl wird, entscheidet befehl_finden() samt
#   Imperativ-Schranke viel spaeter. Die alte Formulierung hat am
#   11.10.2026 die Fehlersuche in die falsche Richtung geschickt.
# - GEMESSEN und ausdruecklich NICHT geaendert: in vier von acht
#   gepruefte Radiozeilen findet die unscharfe Alias-Suche ein
#   Befehlswort —
#       "beten, go on in the sun, let's go!"      -> ton ein
#       "internet of the night, whatsie, micro,"  -> firefox
#       "i'm sure you know better than to ..."    -> wetter heute
#       "sort zurueck, sort stopp, wetter ..."    -> playerctl stop
#   Zum Befehl wird KEINE davon: befehl_finden() liefert bei allen 18
#   gepruefte Zeilen None, die Imperativ-Schranke haelt. Festgenagelt
#   in tests/test_radio_filter.py als Gegenprobe fuer jede kuenftige
#   Lockerung der Schranke und fuer jeden neuen Alias.
# - Eine Laengenschranke im Weckwort ("ab 12 Woertern nur klare
#   Treffer") wurde gebaut, gemessen und wieder VERWORFEN: keine der 18
#   Zeilen haette das Weckwort ausgeloest, auch ohne Schranke nicht.
#   Sie haette nur lange echte Saetze beschaedigt ("komm tux bitte mach
#   mir mal die musik etwas leiser, ich muss gleich telefonieren").
#
# NEU IN V3.10.26 (11.10.2026):
# - "ich hoere nix" ist jetzt ein Befehl. Keine Formulierung, sondern eine
#   Beschwerde — und als Befehl genau richtig: nachsehen, ob die Ausgabe
#   stumm ist, und es aufheben. War sie es nicht, kommt eine Diagnose
#   ("Der Ton war nicht stumm. 40 Prozent.") statt einer Aenderung.
#   Dazu "ich hoere nichts", "kein ton", "ton fehlt".
# - Musikwunsch mit Stilrichtung. Im Protokoll:
#       'spiel mir chill-out-musik.'  -> Kein Befehl, nur angezeigt
#   Eine Stilrichtung kann COMTUX nicht auswaehlen. Den Wunsch zu
#   ignorieren ist aber falscher, als ihn halb zu erfuellen: es sagt
#   "Eine Stilrichtung kann ich nicht auswaehlen" und spielt die
#   vorhandene Musik. Die Regel _MUSIK_WUNSCH_RE greift nur bei
#   hoechstens sechs Woertern, sonst traefe sie auch "mach dir keine
#   sorgen, die musik war damals wirklich gut".
#   Sie steht in befehl_finden() und nicht in execute_command, weil der
#   Musik-Modus dieselbe Antwort braucht — wer mitten im Album Musik
#   verlangt, meint einen Wechsel und keinen Liedtext. Und sie wird auf
#   BEIDEN Rueckgabewegen geprueft: bei "spiele mir jazz musik" fand die
#   unscharfe Suche etwas zu "jazz", verwarf es, und kehrte vorher
#   zurueck.
# - Zur Klarstellung, weil es anders vermutet wurde: die Sperre des
#   Musik-Modus war an den verworfenen Lautstaerkebefehlen NICHT
#   schuld. "[Musik laeuft - verworfen]" erscheint nur, wenn
#   befehl_finden() gar nichts findet; die Meldung ist das Symptom, nicht
#   der Grund. LAUTSTAERKE_CMDS ist seit V3.10.24 vollstaendig in
#   MUSIK_MODUS_ERLAUBT enthalten und per Test festgenagelt.
#
# NEU IN V3.10.25 (11.10.2026):
# - Verklebte Weckwoerter kosten keinen Befehl mehr. Whisper schreibt dem
#   Weckwort gern eine Silbe an; aus dem Protokoll vom 11.10.2026:
#       'naechcomtux ton wieder einschalten'   -> verworfen
#       'acomtux stummschalten aufheben'       -> verworfen
#       'decomtux youtube ton einschalten'     -> verworfen
#       'recomtux, spielemusik ab'
#   befehl_bereinigen() suchte \bcomtux\b, und bei "naechcomtux" fehlt
#   die Wortgrenze davor. Das Wort blieb stehen, zaehlte in der
#   Imperativ-Schranke als fremdes Wort, und der ganze Befehl fiel durch.
#   Jetzt faellt jedes Wort weg, in dem "comtux" steckt — per Teilstring
#   und bewusst nicht unscharf: "computer" ist zu "comtux" 71 Prozent
#   aehnlich und muss stehen bleiben.
# - Weitere Formen, so wie sie im Test gesagt wurden und nichts trafen:
#     Ton zurueck: "ton wieder einschalten", "wieder laut", "laut machen",
#                  "stummschaltung aufheben", "stummschalten aufheben",
#                  "mute aufheben", "entstummen"
#     100 Prozent: "lautstaerke 100", "lautstaerke wieder 100",
#                  "lautstaerke normal", "normale lautstaerke",
#                  "lautstaerke zuruecksetzen"
#
# NEU IN V3.10.24 (11.10.2026):
# - Lautstaerke und Stummschaltung haben einen eigenen Handler. Vorher
#   liefen sie durch den allgemeinen Zweig am Ende von execute_command,
#   und das ergab im Sprachtest vier Fehler auf einmal:
#
#     1. Es gab keinen Befehl, der die Stummschaltung wieder aufhebt.
#        "youtube ton einschalten" traf nichts.
#     2. "lauter" bei gesetztem Mute dreht ins Leere. Nach dem Test stand
#        das Geraet auf Mute: yes bei 120 Prozent — dreimal erhoeht, nichts
#        zu hoeren. Gesagt wurde dazwischen "ich hoere nix".
#     3. Der App-Cooldown von 20 Sekunden griff auch hier:
#            App-Cooldown: Warte noch 4s (lautstaerke hoch)
#        Lautstaerke sagt man aber mehrmals hintereinander.
#     4. Gesprochen wurde der Alias als Satz ("Starte stumm schalten"),
#        ohne zu sagen, was daraus geworden ist.
#
#   Jetzt: "pactl set-sink-mute @DEFAULT_SINK@ 0" als eigener Befehl
#   ("ton ein", "ton einschalten", "nicht mehr stumm", "stumm aus", ...);
#   lauter und leiser heben eine Stummschaltung zuerst auf und sagen das;
#   die Lautstaerke wird VOR dem Cooldown abgefangen; und gemeldet wird
#   der Zustand mit Prozentzahl statt des Alias.
# - Neuer Test tests/test_lautstaerke.py. Dort laeuft kein echtes pactl:
#   das Audiogeraet des Testrechners wird nicht angefasst.
#
# NEU IN V3.10.23 (11.10.2026):
# - Die unscharfe Wortkorrektur zerstoerte Befehle und diktierten Text.
#   Gemessen im Sprachtest:
#       'musik stumm schalten'   -> 'musik stumm ausschalten'   (0.842)
#       'laeuft trotzdem weiter' -> 'laeuft trotzdem writer'    (0.833)
#       'spielen musik ab'       -> 'abspielen musik ab'        (0.875)
#   Im ersten Fall war es ein gueltiger Befehl, der danach keinen Treffer
#   mehr hatte — COMTUX verwarf ihn als Liedtext. Alle drei Woerter sind
#   einwandfreies Deutsch; Whisper hatte sich gar nicht verhoert.
#   Drei Schranken jetzt: ein Wort, das selbst ein Alias ist, wird nicht
#   angefasst; steckt ein Wort im anderen (schalten/ausschalten), ist es
#   ein anderes Wort und keine Verhoerung; und die Grenze steigt von 0.80
#   auf 0.86 (WORTFIX_GRENZE) — echte Verhoerungen wie
#   stumschalzen/stummschalten liegen bei 0.880 und bleiben.
# - Neue Formen, so wie sie im Test wirklich gesagt wurden:
#     stumm:  "stumm schalten", "musik stumm", "stumm machen",
#             "ton abschalten"
#     stop:   "musik ausschalten", "musik abschalten", "musik beenden"
#     pause:  "musik pausieren", "pausieren"
# - "musik", "ton", "lied", "titel", "song" und "wiedergabe" sind jetzt
#   Beiwoerter. Vorher fiel "musik stumm schalten" durch die
#   Imperativ-Schranke, weil "musik" als fremdes Wort zaehlte — niemand
#   sagt nur "stumm", gesagt wird, WAS stumm werden soll. Durch
#   Gegenprobe abgesichert: diktierte Saetze mit "musik" darin werden
#   weiterhin nicht zum Befehl.
#
# NEU IN V3.10.22 (11.10.2026):
# - Strg+C beendet COMTUX nicht mehr sofort. Im Protokoll vom 11.10.2026
#   um 22:45 steht
#       Hoere zu...
#       ^S^C
#       Auf Wiedersehen! Besuche tuxhs.de fuer Updates.
#   Gewollt war, die MUSIK zu stoppen — beendet wurde die
#   Sprachsteuerung. Fuer die Shell ist Strg+C ein Abbruchsignal und
#   COMTUX hat gehorcht; fuer den Menschen davor war es ein Tastendruck,
#   der nichts wegraeumen sollte. (Das ^S davor ist XOFF und friert nur
#   die Terminalausgabe ein, Strg+Q loest das wieder.)
#   Jetzt zwei Stufen, dieselbe Logik wie bei den gefaehrlichen
#   Sprachbefehlen:
#     - Laeuft Musik, stoppt das erste Strg+C die Musik. Nur die. Danach
#       wird das Beenden-Fenster ausdruecklich NICHT geoeffnet, sonst
#       waere der Musikstopp eine Falle.
#     - Sonst warnt das erste Strg+C, und erst ein zweites innerhalb von
#       STRG_C_FENSTER_S (5 Sekunden) beendet COMTUX.
#   Ein harter Ausweg bleibt: Strg+Backslash (SIGQUIT) wirkt sofort.
#   SIGTERM und SIGHUP beenden weiterhin direkt — systemd, kill und das
#   Abmelden sollen nicht nachfragen muessen.
# - Neuer Test tests/test_strg_c.py.
#
# NEU IN V3.10.21 (11.10.2026):
# - VLC bekommt eine Wiedergabeliste, nicht mehr den Ordner. Der Grund
#   steht im Protokoll vom 11.10.2026: ~/Musik ist auf diesem Rechner kein
#   Musikordner, sondern ein Arbeitsbaum — 7864 .scl, 4210 .py, 3592
#   .bwpreset, Binaerdateien, Videos. Mit --recursive=expand versuchte VLC
#   jede davon zu oeffnen und schrieb hunderte Zeilen
#       libdvdread: Can't seek to block 3024130691
#   weil es Binaermuell als DVD zu lesen versuchte. Jetzt sammelt
#   _musik_liste_schreiben() nur Musikdateien in ~/.cache/comtux/musik.m3u
#   und VLC sieht nur die. Dazu --quiet und eine eigene Sitzung.
# - wav zaehlt nicht mehr als Musik. In ~/Musik lagen 4885 wav-Dateien,
#   davon praktisch alle Bitwig- und DrumGizmo-Samples: einzelne
#   Drum-Schlaege von einer halben Sekunde. Echte Titel waren es 268.
#   Nachtragbar in config.json unter musik_endungen.
# - Ein Player mit Status "Playing" zaehlt jetzt AUCH ohne Titel. Das war
#   die eigentliche Ursache dafuer, dass "musik anhalten" und "vlc stopp"
#   Erfolg meldeten und die Musik weiterlief: VLC hing beim Einlesen und
#   meldete keinen Titel, fiel damit aus der Playerwahl — und der Befehl
#   ging an den Kamerastream im Browser, der ihn brav annahm. Der Status
#   ist das verlaessliche Merkmal, der Titel nur schoener zu sagen.
# - --no-one-instance: eine fremde, schon offene VLC-Sitzung wird nicht
#   uebernommen. Sonst steuert playerctl hinterher den falschen Player.
#
# NEU IN V3.10.20 (11.10.2026):
# - "Musik ab" ohne laufenden Player startet jetzt die eigene Musik: VLC
#   mit ~/Music UND ~/Musik, sofort spielend, ohne Klick. Danach laeuft
#   alles ueber MPRIS, also per Sprache.
#   Der Anlass im Sprachtest war die Ansage
#       "plasma browser integration hat die Wiedergabe nicht gestartet"
#   — sachlich richtig (der einzige Eintrag auf dem Bus war der
#   Kamerastream "Live - Frigate" in einem Chromium-Tab, und ein
#   Livestream laesst sich nicht fortsetzen), aber unbrauchbar: der Name
#   ist nicht aussprechbar, und es fehlte der naechste Schritt.
# - Beide Ordnernamen, immer. Linux legt den Musikordner je nach
#   Spracheinstellung als "Music" oder "Musik" an; auf einem gewachsenen
#   System liegen beide da. VLC bekommt alle vorhandenen, nicht den
#   ersten. Einstellbar in config.json unter musik_ordner, die zwei
#   Standardorte kommen immer dazu.
# - Spotify, YouTube Music und Deezer sind neue Sprachbefehle. Sie
#   oeffnen nur die Seite und COMTUX sagt auch, dass dort einmal
#   geklickt werden muss — gesagt wurde dazu "weil keine Maus da ist zu
#   klicken", und genau deshalb ist der lokale Ordner der erste Weg und
#   nicht der Browser.
# - KEIN Abfrage-Modus dafuer. Ein Fenster "warte auf Antwort" wuerde
#   genau die Befehle schlucken, die waehrenddessen gebraucht werden:
#   play, naechster Titel, stop, zurueck. Die drei Dienste sind deshalb
#   gewoehnliche Befehle und gelten immer. Von selbst oeffnet COMTUX
#   nichts.
# - Lautstaerke bleibt in jedem Fall erreichbar: lauter, leiser, stumm
#   gehen an pactl, also am Abspielprogramm vorbei, und sind im
#   Musik-Modus freigegeben. Jetzt durch Test abgesichert.
# - "dieser" ist bewusst KEIN Alias fuer Deezer. Das Wort steht in jedem
#   zweiten diktierten Satz.
# - Der Plasma-Browser-Proxy steht in der Playerwahl hinten: er meldet
#   jede Medienwiedergabe im Browser, auch Kamerastreams.
# - tests/test_musik.py faengt jetzt Popen ab. Ohne das hat der erste
#   Lauf dieser Datei zehn VLC-Instanzen auf dem Rechner gestartet.
#
# NEU IN V3.10.19 (11.10.2026):
# - Musikbefehle: vier Ursachen aus dem Sprachtest, alle gemessen im
#   Protokoll vom 11.10.2026.
#
#   1. Umlaute. Die Alias-Listen stehen durchgehend in ae/oe/ue, Whisper
#      liefert echte Umlaute. "naechster titel" traf in "musik naechster
#      titel" nie — der Satz galt als Liedtext und wurde im Musik-Modus
#      verworfen. Bisher half nur, jede Form doppelt einzutragen; bei
#      ueber 200 Aliasen ist das nicht zu halten. Jetzt faltet falte()
#      zentral, und zwar NUR zum Vergleichen: der angezeigte und
#      diktierte Text behaelt seine Umlaute, sonst landet "schoene
#      Gruesse" in der Zwischenablage.
#   2. "musik stopp" und "wiedergabe stoppen" landeten im Smart-
#      Schliessen ("stopp"/"stoppe" stehen in den Triggern, "stoppen"
#      enthaelt beide), suchten ein Programm namens "musik" und brachen
#      ab, bevor die Befehlssuche lief. Zeigt ein Satz auf die Musik-
#      oder Lautstaerkesteuerung, geht er dort nicht mehr hinein.
#   3. Fehlende Aliase: "musik anhalten", "spiel mir musik", "spiele
#      musik", "musik weiter", "wiedergabe fortsetzen" — und "musik ab".
#      Letzteres war das gefaehrlichste: die unscharfe Suche hielt es
#      fuer "musik aus" und haette gestoppt statt gestartet.
#   4. "kdeconnect hat die Wiedergabe nicht gestartet. Status Paused."
#      Gesteuert wurde Spotify auf dem Handy, durchgereicht von KDE
#      Connect. Der Befehl geht ueber das Netz zum Telefon; die erste
#      Statusantwort danach ist noch der alte Wert. Jetzt wird bis zu
#      1,8 Sekunden nachgefragt, und laeuft der gewaehlte Player
#      trotzdem nicht an, bekommt der naechste mit Titel die Chance.
#      _musik_kandidaten() liefert dazu alle Player, spielende zuerst.
# - Neuer Test tests/test_umlaute.py; tests/test_musik.py kennt jetzt
#   einen Player, der "play" annimmt und trotzdem nicht anlaeuft.
#
# NEU IN V3.10.18 (11.10.2026):
# - Willkommensgruss beim Start, Text von Heiko:
#       ┌┐───────────────────────────────────────────┌┐
#       ││        Hallo Linux-, Mac- und Windows-Welt!         ││
#       ││     Ich spreche lokal.                              ││
#       ││   Du sprichst einfach in das Mikrofon deiner Webcam  ││
#       ││   ...                                               ││
#       ││   Ich erledige den Rest – alles lokal und            ││
#       ││   DSGVO-konform!                                    ││
#       ││        Besuche comtux.app fuer Updates               ││
#       └┘───────────────────────────────────────────└┘
# - Der Text stand zuerst im Docstring von kasten() — also in der
#   Dokumentation der Funktion, nicht in ihrer Ausgabe. Belegt: das Wort
#   "WINDOOF" kam in der Startausgabe null Mal vor, gedruckt wurde
#   weiter der kleine Kasten mit tuxhs.de.
# - ZWEI Fassungen, und das ist der Punkt: die lange braucht 93
#   Spalten, ein Standard-Terminal hat 80 (gemessen: Heikos Fenster
#   hatte 80). Dort wuerde sie umgebrochen, der Rahmen zerreisst — und
#   sieht genau so aus wie der Fehler, den kasten() in V3.10.17 gerade
#   behoben hat. willkommen_zeigen() misst darum die Terminalbreite und
#   nimmt die passende. Ohne Terminal (systemd-Dienst) liefert
#   get_terminal_size() den Ersatzwert 80, also die schmale — richtig
#   so, in einem Protokoll ist eine umgebrochene Zeichnung noch
#   unleserlicher als auf dem Bildschirm.
# - kasten() kennt jetzt Stile: "einfach" (ein Strich je Seite) und
#   "doppelt" (zwei Striche, an beiden Enden dasselbe Eckenpaar). Der
#   doppelte ist der Stil des Willkommensgrusses, so von Heiko gesetzt.
# - Die Zeilen tragen ihre Einrueckung selbst. kasten() fuellt nur
#   rechts auf und zentriert nichts: wo etwas steht, ist eine
#   Gestaltungsfrage und gehoert zum Text, nicht in die
#   Zeichenfunktion.
# - Rechtschreibung im Text korrigiert. Der wichtigste Punkt: "DSVGO
#   Comform" war verdreht, richtig ist DSGVO-konform. Das steht als
#   Zusage sichtbar im Banner, und gerade die Datenschutz-Aussage ist
#   bei COMTUX das Verkaufsargument. Dazu "Microphon" -> Mikrofon,
#   "Local" -> lokal, "jeweileige" -> jeweilige, "oder uch" -> oder
#   auch, Grossschreibung mitten im Satz. tests/test_kasten.py prueft
#   jeden dieser Dreher einzeln nach.
# - tuxhs.de steht unveraendert an acht weiteren Stellen, darunter im
#   GESPROCHENEN Abschied ("Besuche tux h s, Punkt D, E, fuer
#   Updates"). Das ist nicht mitgewandert: comtux.app braucht dort eine
#   eigene Lautschrift, sonst liest espeak es als ein Wort.
#
# NEU IN V3.10.17 (11.10.2026):
# - Der Kasten beim Start war kein Rechteck. Im Betrieb gemeldet:
#       ┌─────────────────────────────────┐
#       │  COMTUX — Sprachassistent       │
#       │  Besuche tuxhs.de fuer Updates             │
#       └─────────────────────────────────┘
#   Die Rahmen waren von Hand gesetzt, mit abgezaehlten Leerzeichen.
#   Nachgemessen: die Zeile mit "Updates" war 46 Spalten breit, der
#   Rahmen 35 — elf zu viel, und das an zwei Stellen gleich (Desktop
#   und Headless). Abgezaehlte Leerzeichen gehen genau so lange gut,
#   bis jemand ein Wort aendert.
# - Neu: kasten() rechnet die Breite aus der laengsten Zeile und fuellt
#   nach BILDSCHIRMSPALTEN, nicht nach Zeichen. Nicht len(): ein
#   Zeichen ist nicht immer eine Spalte — ostasiatische Zeichen und
#   viele Emoji belegen zwei, kombinierende Akzente keine. Fuer
#   "COMTUX — Sprachassistent" macht es keinen Unterschied, fuer ein
#   spaeter eingefuegtes Symbol schon, und dann stuende der Rahmen
#   wieder schief.
#   Alle drei Kaesten (Desktop, Headless, Sprechtempo-Einrichtung)
#   gehen jetzt darueber.
# - Im Start-Banner stand "Kostengüstiger ab GdB 30 — contact@tuxhs.de"
#   (samt Tippfehler). Die Preisfrage gehoert in die Lizenz, nicht in
#   jede Startmeldung — und was an dieser Stelle wirklich hilft, ist
#   eine Adresse fuer Fehlermeldungen:
#       Melden  : Probleme und Bugs unter contact@tuxhs.de
#   Die Konditionen stehen unveraendert in README.md und LICENSE.
# - Neuer Test tests/test_kasten.py. Er faellt, sobald wieder jemand
#   einen Rahmen von Hand in eine print-Zeile setzt.
#
# NEU IN V3.10.16 (11.10.2026):
# - Ein verhoertes "beenden" hat COMTUX waehrend laufender Musik
#   abgeschaltet. Im Protokoll (10:45:39) steht der Hergang:
#     10:44:37  e- of either sane.    <- erfundener Text aus der Musik
#     10:45:03  of either same.
#     10:45:39  beenden               <- und damit war es aus
#   "beenden" ist ein Alias von __quit__, und __quit__ war im
#   Musik-Modus freigegeben — damit niemand in der Falle sitzt, waehrend
#   ein Album laeuft. Die Absicht war richtig, die Umsetzung zu weit.
# - Jetzt braucht __quit__ im Musik-Modus einen Alias aus MEHREREN
#   Woertern: "comtux beenden" und "programm beenden" gehen weiter
#   durch, das einzelne "beenden" oder "tschuess" nicht. Beides laesst
#   sich haben — wer abschalten will, sagt zwei Woerter; ein verhoertes
#   Wort reicht nicht mehr.
#   Ohne Musik bleibt alles wie vorher.
#
# NEU IN V3.10.15 (11.10.2026):
# - Erkennung umgestellt (config.json):
#     whisper_model            base  -> small
#     audio_backend            auto  -> sox
#     sox_alsa_geraet          ''    -> hw:3,0   (papalook AF 925)
#     sox_vad                  false -> true
#     sox_vad_stille_s         1.0   -> 1.5      (sprechtempo = langsam)
#     sox_vad_schwelle_prozent 1%    -> 2%
#     confidence_min           -1.10 -> -0.90
#     beam_size                1     -> 1        (unveraendert, s.u.)
#   SoX schneidet jetzt selbst: die Aufnahme beginnt erst bei echtem
#   Schallpegel und endet nach 1,5 s Stille. Rauschen erreicht Whisper
#   damit gar nicht — dagegen half kein Filter, weil ein erfundener Satz
#   sprachlich einwandfrei ist.
#   beam_size bleibt bei 1: der Wert wurde in V3.10.0 von 5 auf 1
#   gesenkt, gemessen 2.89s -> 2.49s je Erkennung bei gleicher
#   Trefferzahl. Zurueckdrehen kostet Zeit ohne belegten Gewinn.
#   Preis von hw:3,0: COMTUX belegt das Mikrofon exklusiv. Zoom oder OBS
#   koennen es dann nicht gleichzeitig nutzen. Der Weg ueber PipeWire
#   waere geteilt, aber dessen Standardquelle ist auf diesem Rechner ein
#   MONITOR der Ausgabe — aufgenommen wuerden die Lautsprecher.
# - Musik-Modus. Im Betrieb gemeldet: "Ich hoere gerade Musik — wenn
#   Musik laeuft, sollte die Spracheingabe nicht ansprechen, ausser
#   Musik aus, leiser, lauter, naechster Titel, vor und zurueck."
#   Das Mikrofon hoert den Liedtext mit, Whisper transkribiert ihn, und
#   jeder Satz daraus laeuft durch dieselbe Befehlserkennung wie ein
#   gesprochener Befehl. Ein Lied mit "Feuer" oder "Telefon" darin ist
#   damit ein Befehl in Wartestellung — bei einem Album eine Stunde
#   lang.
#   Waehrend ein Player spielt, fuehrt COMTUX nur noch aus:
#   play, pause, stop, next, previous, lauter, leiser, stumm,
#   Lautstaerke maximal — dazu "comtux beenden" und "hilfe", damit
#   niemand in der Falle sitzt, waehrend ein Album laeuft.
#   Alles andere wird verworfen: nicht als Diktat abgelegt, nicht an das
#   LLM gegeben, nicht in die Zwischenablage. Liedtext still (eine
#   Ansage je Zeile waere schlimmer als das Problem), ein ECHTER Befehl
#   mit Ansage — aber hoechstens einmal pro Minute, sonst redet COMTUX
#   ueber die Musik. Abschaltbar ueber config.json -> musik_modus.
# - "vor" und "zurueck" stehen NICHT allein als Alias, obwohl sie
#   gewuenscht waren. Die Alias-Suche vergleicht mit "alias in text",
#   also als Teilstring: "vor" trifft in "davor", "vorbei",
#   "vormittag", "bevor". Genau diese Art kurzer Alias hat am
#   10.10.2026 ungefragt Programme gestartet (5c262e7). Stattdessen
#   "titel vor", "einen vor", "song zurueck", "spring zurueck" und
#   weitere — gesagt fast dasselbe, getroffen nur, was gemeint ist.
# - Neu: befehl_finden(). Die Befehlssuche aus execute_command steht
#   jetzt als eigene Funktion da, weil der Musik-Modus dieselbe Antwort
#   braucht. Zwei Suchen fuer dieselbe Frage laufen auseinander — und
#   genau das war im ersten Entwurf der Fall: das Gate nutzte nur
#   fuzzy_find_command(), und die hielt "einen vor" fuer "zeichnen"
#   (difflib, 82 Prozent) und damit fuer Inkscape. Ein gueltiger
#   Musikbefehl waere gesperrt worden.
# - _PREFIX_RE steht jetzt auf Modulebene. Es war in execute_command
#   lokal und wurde bei jedem Aufruf neu kompiliert; befehl_finden()
#   braucht es aber auch, und das laeuft vor execute_command.
# - musik_laeuft() fragt mit "playerctl -a status" ALLE Player in einem
#   Aufruf. Erst stand hier "-l" plus ein "status" je Player — bei zwei
#   Playern drei Unterprozesse, und das bei JEDER erkannten
#   Aeusserung. Dazu ein Zwischenspeicher von zwei Sekunden.
# - Neuer Test tests/test_musik_modus.py. In tests/test_messenger.py
#   und tests/test_sozial_bruecke.py ist der Musik-Modus abgeschaltet:
#   _playerctl nutzt subprocess.run(), run() ruft intern
#   subprocess.Popen — und das ist dort eine Attrappe. Der
#   playerctl-Aufruf landete damit SELBST als erster Eintrag im
#   Protokoll, start() gab ['playerctl', '-l'] zurueck statt des
#   Programmstarts. Aufgefallen nur beim ersten Aufruf je
#   Zwischenspeicher-Fenster — die Art Fehler, die man sonst fuer
#   Zufall haelt.
#
# NEU IN V3.10.14 (11.10.2026):
# - Kalender ueber CalDAV (Nextcloud und alles andere, was CalDAV
#   spricht):
#     "was steht im kalender"
#     "welche termine habe ich heute"
#     "welche aufgaben stehen heute an"
#   Vorgelesen wird VOLLSTAENDIG, nach Uhrzeit sortiert, mit Ort. Dazu
#   die Aufgaben, die heute faellig sind; ueberfaellige ausdruecklich
#   als solche benannt und zuletzt, sonst gehen sie zwischen den
#   heutigen unter. Ein "und drei weitere" waere genau die Information,
#   die fehlt — wer nach seinen Terminen fragt, will alle hoeren.
# - Serientermine werden aufgeloest (search(..., expand=True)). Ohne das
#   taucht ein woechentlicher Termin nur mit seinem ERSTEN Datum auf und
#   faellt fuer heute durch.
# - Ganztaegige Termine bekommen keine erfundene Uhrzeit. Sie kommen als
#   date ohne Zeit; daraus "null Uhr null" zu machen waere falsch.
# - Das Passwort wird in dieser Reihenfolge gesucht:
#     1. Umgebungsvariable COMTUX_CALDAV_PASSWORT
#     2. ~/.config/comtux/caldav-token  (chmod 600, empfohlen)
#     3. config.json -> kalender.passwort
#   config.json ist der LETZTE Weg, und das ist Absicht: die Datei liegt
#   im Projektordner, wird von beiden Oberflaechen geschrieben und
#   landet leicht in einem Backup oder Repository. Ein App-Token gehoert
#   dort nicht hinein. Ist die Tokendatei auch fuer andere lesbar, wird
#   sie gelesen UND darauf hingewiesen — sonst funktioniert der Kalender
#   nicht und niemand erfaehrt, warum.
# - In einer Fehlermeldung steht kein Zugangsdatum. Eine Serverantwort
#   kann Adresse und Benutzernamen enthalten, und die Sprachausgabe geht
#   ueber Lautsprecher in den Raum. Gesprochen wird "Der Kalenderserver
#   ist nicht erreichbar", die Einzelheiten stehen im Protokoll.
#   tests/test_kalender.py prueft das ausdruecklich nach.
# - Standardmaessig AUS (kalender.aktiv = false): ohne Zugangsdaten gibt
#   es nichts abzurufen, und ein Befehl, der immer scheitert, nervt mehr
#   als er hilft.
# - Neu: ergaenze_kalender_in_config(). load_or_create_config() ergaenzt
#   fehlende Schluessel NICHT — es gibt config.json unveraendert
#   zurueck. Ohne diese Funktion wuesste niemand, wie der Kalender
#   einzurichten ist. Dieselbe Bauart wie
#   ergaenze_tuning_in_config(), samt Doku-Zeilen in der Datei.
# - Die Aliase sind bewusst lange Fragen. "kalender" allein stand hier
#   zuerst, und das ist genau die Art kurzes Wort, das mitten in einem
#   Diktat trifft.
# - Neues Modul comtux_kalender.py, neuer Test tests/test_kalender.py.
#   PRIVACY.md fuehrt den CalDAV-Server jetzt in der Liste der externen
#   Kontakte — es ist der eigene Server, aber es ist einer.
#
# NEU IN V3.10.13 (11.10.2026):
# - WhatsApp (Whatsie) blieb leer. Im Betrieb gemeldet:
#     net::ERR_NO_SUPPORTED_PROXIES
#     Failed to read localStorage property: Storage is disabled inside
#     data URLs
#   Der zweite Fehler ist nur die Folge des ersten: Whatsie zeigt nach
#   dem gescheiterten Laden eine interne data:-Fehlerseite, und deren
#   Skript greift auf localStorage zu — in einer data:-URL ist der
#   gesperrt. Es ist also EIN Fehler, nicht zwei.
# - Nicht die Umgebung war schuld. Nachgesehen: weder in der Sitzung,
#   noch in /etc/environment oder /etc/profile.d, noch in der
#   systemd-User-Umgebung, noch im Flatpak-Sandkasten selbst ist eine
#   Proxy-Variable gesetzt. Auch kioslaverc (KDE-Proxy) existiert nicht.
# - Die Ursache steckt in Whatsies eigener Konfiguration,
#   ~/.var/app/com.ktechpit.whatsie/config/ktechpit/whatsie.conf:
#       [proxy]
#       mode=2
#       type=1
#   Aus den Oberflaechentexten im Programm selbst ("No proxy (direct)",
#   "following system configuration", "Manual") ergibt sich mode 2 =
#   Manual; type 1 ist in Qt QNetworkProxy::Socks5Proxy. Eingestellt ist
#   also ein manueller SOCKS5-Proxy — und proxy/host sowie proxy/port
#   fehlen in der Datei vollstaendig. Daraus kann QtWebEngine keinen
#   Proxy bauen.
# - Behoben wird das IN WHATSIE: Einstellungen → Network proxy → "No
#   proxy (direct)". Oder mode=0 in die Datei, waehrend Whatsie
#   GESCHLOSSEN ist — es schreibt sie beim Beenden neu und wirft eine
#   Aenderung sonst weg. COMTUX fasst die Datei darum nicht an, sondern
#   liest sie nur.
# - Was COMTUX jetzt tut:
#     1. Vorher nachsehen. "Manueller Proxy ohne Host" ist eindeutig
#        kaputt — dann startet COMTUX nicht in einen leeren Bildschirm,
#        sondern sagt die Ursache und weicht auf WhatsApp Web im Browser
#        aus (whatsapp-app.sh, ohnehin die stabilere Variante, weil die
#        Anmeldung erhalten bleibt).
#     2. Keine Proxy-Variablen in den Sandkasten lassen: der Startbefehl
#        trägt --unset-env fuer http_proxy, https_proxy, all_proxy und
#        die Grossschreibungen. Hier ist keine gesetzt, auf einem
#        anderen Geraet kann es anders sein.
#     3. Nach dem Start in einem eigenen Thread nachsehen, ob Whatsie
#        noch lebt. Faellt es um, kommt der Ersatzweg und eine Ansage.
#     4. In jedem Fall sprechen. Ein leeres Fenster ist fuer jemanden,
#        der den Bildschirm nicht sieht, kein Hinweis.
# - tests/test_messenger.py klammert die Vorpruefung bewusst aus: es
#   prueft, ob der Sprachbefehl die richtige App trifft, und braucht
#   dafuer den Startweg offen. Auf diesem Rechner wuerde es sonst auf
#   den Ersatzweg laufen und etwas anderes messen als gemeint.
# - Neuer Test tests/test_whatsapp.py.
#
# NEU IN V3.10.12 (11.10.2026):
# - "spiele musik ab" blieb stumm, wenn nichts geladen war. Der Befehl
#   lief durch den allgemeinen Zweig am Ende von execute_command():
#   subprocess.Popen(cmd, shell=True), ohne das Ergebnis anzusehen. Zwei
#   Fehler auf einmal — gesprochen wurde "Starte musik play" (der Alias
#   als Satz), und schlug es fehl, sagte COMTUX gar nichts. Wer nicht auf
#   den Bildschirm sehen kann, weiss dann nicht, ob der Befehl ankam.
# - Dazu ein Verhalten von playerctl, hier gemessen:
#       playerctl -l      chromium.instance2859
#                         plasma-browser-integration
#       playerctl status  Stopped          <- der ERSTE Player
#   Ohne "-p" nimmt playerctl den ersten Eintrag der Liste. Der war leer,
#   waehrend der zweite einen pausierten Titel hielt. "spiele musik ab"
#   tat deshalb nichts, obwohl ein Titel bereitlag.
# - Jetzt waehlt musik_steuern() den Player aus, statt ihn zu raten: wer
#   Status Playing/Paused UND einen Titel hat, bekommt den Befehl. Erst
#   wenn keiner das erfuellt, der erste der Liste.
# - Nach "play" wird nachgesehen, ob wirklich etwas laeuft. Ein
#   Rueckgabecode 0 heisst nur, dass die DBus-Nachricht abgesetzt wurde.
# - In jedem Fall eine Ansage, nie Stille:
#       kein Player        "Es laeuft kein Abspielprogramm. Sag zum
#                           Beispiel vee ell cee ..."
#       nichts geladen     "<Player> ist offen, aber es ist kein Titel
#                           geladen."
#       ohne Wirkung       "<Player> hat die Wiedergabe nicht gestartet.
#                           Status Stopped."
#       keine Antwort      "<Player> antwortet nicht."
#   "vee ell cee" buchstabiert, weil espeak "vlc" sonst als Wort liest.
# - Zeitgrenze drei Sekunden je playerctl-Aufruf: haengt ein Player auf
#   dem DBus, haengt sonst die Antwort und der Mensch wartet.
# - Pause, Stop, Weiter brauchen keinen Titel — sonst liesse sich eine
#   laufende Wiedergabe nicht anhalten, nur weil playerctl keinen Titel
#   liefert.
# - Neuer Test tests/test_musik.py. Dort laeuft kein echtes playerctl:
#   ein "play" wuerde im Browser des Nutzers Ton starten.
#
# NEU IN V3.10.11 (11.10.2026):
# - Ein Diktatsatz startete Firefox. Belegt im Befehlsverlauf
#   (comtux.db, 08:58:29):
#     "das wurde aber spottlich bis in dieses jahres jetzt dann auch
#      nur fuer app eine webseite zu entwickeln."
#   Dahinter stand NICHT das LLM — es hat den Satz nie gesehen.
#   Zugeschlagen hat der Schluesselwort-Vorcheck in
#   OllamaParser.verarbeite(): _KEYWORD_CMD fuehrt fuer "firefox" das
#   Wort "webseite", geprueft wurde mit einer Teilstring-Suche ueber den
#   ganzen Satz. Dasselbe traf "ich habe im internet nachgesehen" und
#   "wir haben die konsole gestern aufgeraeumt".
#   Der zweite Weg war der Prompt selbst. Dort stand als Beispiel
#     "ich moechte musik hoeren" -> {"intent":"command","command":"vlc"}
#   also eine Ich-Beschreibung, ausdruecklich als Befehl gelehrt.
# - Neue Regel: ein Systembefehl loest NUR aus, wenn der Satz mit einem
#   Steuerverb im Imperativ beginnt (ist_steuerbefehl() in
#   comtux_ollama.py). Positivliste, keine Liste verbotener Woerter —
#   "entwickle" ist selbst imperativisch gebaut, und es gibt beliebig
#   viele solche Verben. Aufzaehlen laesst sich nur, was COMTUX wirklich
#   steuern kann.
#   Dazu: hoechstens acht Woerter (sonst Erzaehlung, auch mit Steuerverb
#   vorne), und kein Personalpronomen direkt hinter dem Verb — "mach ich
#   gleich" ist eine Aussage, kein Befehl.
#   Geprueft wird der GESPROCHENE Satz, nicht der Befehl, den das Modell
#   daraus gemacht hat: aus einer Beschreibung formuliert es einen
#   saubereren Befehl als jeder Mensch, und an dem ist nicht mehr zu
#   erkennen, dass niemand ihn gegeben hat.
# - Der Vorcheck sucht jetzt an Wortgrenzen. "music" traf vorher in
#   "musical" und "musiker", "internet" in "internetseite".
# - Verwandt, aber nicht dasselbe: _ist_befehlssatz() prueft, ob um
#   einen BEKANNTEN Alias herum nur Beiwoerter stehen. Das traegt nicht,
#   wenn das LLM einen Befehl erst aus freiem Text erfindet.
# - _TIME_KW fuehrt jetzt "wie spaet" neben "wie spät". normalize_text()
#   faltet keine Umlaute, und fehlte die zweite Form, lief die Frage ins
#   LLM und damit in die CPU-Wartezeit.
# - CPU-Temperatur im Fensterkopf, rechts neben dem TUXPLAYER-Logo:
#     CPU  ● 59°C
#   Quelle ist sysfs (coretemp, Label "Core 0") — dieselbe Zahl, die
#   tux_temp_monitor.sh ueber sensors liest, aber ohne Unterprozess pro
#   Sekunde. acpitz bleibt aussen vor: das ist die Gehaeusetemperatur
#   und liegt regelmaessig 10 Grad unter dem Kern.
#   Schwellen wie im Monitor: gruen bis 80, gelb darueber, rot ab 92.
#   tests/test_temperatur.py prueft sie GEGEN tux_temp_monitor.sh —
#   sonst sagt das Fenster "gruen", waehrend die Benachrichtigung
#   "KRITISCH" meldet.
#   Gelesen wird in einem eigenen daemon-Thread mit Event.wait(1.0): ein
#   open() auf einem haengenden Sensor wuerde im Haupt-Thread die ganze
#   Oberflaeche anhalten. Die Anzeige laeuft ueber gui_spaeter(), denn
#   Tkinter darf nur aus dem Haupt-Thread angefasst werden. Gesetzt wird
#   nur bei einer Aenderung — sonst laeuft jede Sekunde ein config()
#   durch die Warteschlange, obwohl sich nichts geaendert hat.
#   Der Punkt wechselt zusaetzlich das Zeichen (● ◐ ▲), damit die
#   Aussage auch ohne Farbunterscheidung traegt. Ohne Sensor wird das
#   Widget gar nicht aufgebaut; faellt er spaeter aus, steht "--°C" und
#   nicht eine 0, die wie eine Messung aussieht.
# - Neues install.sh: COMTUX installiert sich als Benutzer, ohne root.
#   Verzeichnisse nach XDG, eigenes venv, Starter in ~/.local/bin,
#   Eintrag im Anwendungsmenue (stand bisher als offener Punkt in der
#   README), systemd-Dienst an graphical-session.target und nicht an
#   default.target — ohne Display bricht COMTUX beim Start ab.
#   Genau EIN Autostart-Weg, die anderen werden dabei geraeumt: bei
#   tux_temp_monitor liefen am 11.10. zwei nebeneinander, und bei COMTUX
#   waere das schlimmer — zwei Instanzen an einem Mikrofon, beide
#   schreiben config.json.
#   StandardOutput=null, weil COMTUX jeden erkannten Satz auf die
#   Standardausgabe schreibt. Im Journal laege damit gesprochener Text,
#   und PRIVACY.md nennt dafuer genau EINEN Ort. StandardError=journal
#   steht ausdruecklich dabei, sonst erbt es null und der Dienst
#   schweigt selbst dann, wenn er gar nicht startet.
#   config.json wird NIE ueberschrieben, der Dienst nach der
#   Installation NICHT gestartet (COMTUX spricht beim Start und belegt
#   das Mikrofon), --trockenlauf zeigt jeden Schritt vorher.
# - Neue Tests tests/test_intent_imperativ.py und
#   tests/test_temperatur.py.
#
# NEU IN V3.10.10 (11.10.2026):
# - Bruecke zu Sozial_Multitux: gesprochener Text wird Beitrags-ENTWURF.
#     "poste auf mastodon heute war ein guter tag im studio"
#     "entwurf fuer instagram neues bild vom aufbau"
#     "wie viele entwuerfe"      → sagt nur die Zahl, nicht die Texte
#     "sozial multitux"          → oeffnet die Anwendung
#   Veroeffentlicht wird NICHTS von selbst. Der Grund ist derselbe, aus
#   dem die Zwischenablage nur noch auf Befehl fuellt und ein Alias
#   allein kein Programm mehr startet: Whisper verhoert sich. Ein
#   versehentlich gestartetes Programm laesst sich schliessen, ein
#   Beitrag im Internet nicht — er ist in der Sekunde drin, in der er
#   abgeschickt wird. Die Freigabe ist darum ein eigener Weg in
#   Sozial_Multitux, den comtux_sozial.py nicht kennt und nicht
#   aufrufen kann.
# - Erkannt wird der Befehl nur am SATZANFANG. _ist_befehlssatz() laesst
#   neben einem Alias ein unbekanntes Wort zu — ein Diktat mit freiem
#   Text kaeme dort nie durch, und das ist richtig. Dieser Befehl
#   braucht deshalb eine eigene Regel: faengt der Satz mit "poste auf
#   mastodon" an, ist der Rest Inhalt. Mitten im Diktat ist er
#   wirkungslos.
# - Der Entwurfs-Handler steht VOR allen anderen in execute_command.
#   Sonst loest "poste auf mastodon alle fenster schliessen nach dem
#   konzert" das Schliessen aller Programme aus.
# - Zwei Wege zum Backend: HTTP auf 127.0.0.1:3000 wenn COMTUX nativ
#   laeuft, sonst eine JSON-Datei im gemeinsamen Ordner — dieselbe
#   Bauart wie comtux_relay.sh, nur in die andere Richtung. Im
#   HEADLESS_MODE wird HTTP nicht erst versucht: 127.0.0.1 ist dort der
#   Container selbst, und der Mensch wartet drei Sekunden auf nichts.
# - Zu kurzer Inhalt wird abgelehnt statt angelegt (unter 3 Woertern).
#   Ein Bruchstueck als Entwurf heisst, dass jemand es spaeter liest und
#   nicht mehr weiss, was gemeint war.
# - Neues Modul comtux_sozial.py, neuer Test
#   tests/test_sozial_bruecke.py.
#
# NEU IN V3.10.9 (10.10.2026):
# - COMTUX war taub. Im Betrieb gemeldet: "Der Wechsel bei Mikrofonen
#   klappt nicht mehr". Zwei Ursachen, beide behoben:
#     1. Gespeichert wurde der PortAudio-INDEX (config.json:
#        audio_device 2). Der ist nicht stabil — beim naechsten Start
#        gab es Index 2 gar nicht mehr und dieselbe Nummer zeigte auf
#        ein anderes Geraet. Jetzt wird audio_device_name gespeichert
#        und beim Start zum aktuellen Index aufgeloest; der Name gilt
#        vor der Nummer. Beide Schreibwege (Einstellungen-Tab und
#        Web-UI) nehmen ihn mit.
#     2. "Laesst sich oeffnen" wurde mit "funktioniert" verwechselt. Am
#        ersten Kanal des Studio 1824c steckt kein Mikrofon: das Geraet
#        oeffnet, liefert aber Stille. waehle_audio_geraet() misst nun
#        erst den Pegel und bleibt bei Stille auf dem alten Mikrofon,
#        statt stumm umzustellen.
# - Neuer Aufruf --audio-check: zeigt Soundsystem (PipeWire, PulseAudio,
#   JACK oder ALSA direkt), ALSA-Karten, PipeWire-Quellen und jedes
#   nutzbare Mikrofon mit gemessenem Pegel, dazu Abtastrate und Format
#   der laufenden Aufnahme — und fragt am Ende, welches Mikrofon in
#   config.json soll. Laeuft bewusst auch bei aktiver Instanz (umgeht
#   den Lock) und warnt dann, dass belegte Geraete "STILL" melden.
# - Die Stumm-Schwelle steht als PEGEL_STUMM an einer Stelle; vorher
#   stand 0.002 als Zahl im Erkennungs-Loop. Gemessen wird mit der
#   vorhandenen mikrofon_pegel() — eine zweite Pegelfunktion war
#   zwischenzeitlich doppelt da und ist wieder weg.
# - Ein niedriger Pegel heisst "Ruhepegel", nicht "zu leise": beim
#   Messen spricht meist niemand, und eine Falschmeldung schickt bei
#   der Fehlersuche in die falsche Richtung.
# - tts_vorlauf_ms von 500 auf 1200: mit 500 ms fehlte der Anfang der
#   Ansage weiterhin.
# - Neuer Test tests/test_audio_geraetewahl.py.
#
# NEU IN V3.10.8 (10.10.2026):
# - Der Anfang der Sprachausgabe fehlte. Im Betrieb gemeldet: von
#   "Willkommen bei COMTUX. Dein Sprachassistent fuer Linux." war nur der
#   zweite Satz zu hoeren.
#   Gemessen: Piper setzt bereits nach 50 ms mit voller Lautstaerke ein
#   (RMS 3 in den ersten 50 ms, dann 4880) — die erzeugte Datei ist also
#   vollstaendig. Verloren gehen die ersten Silben beim Abspielen, weil
#   die USB-Soundkarte Anlaufzeit braucht. Vor jede Ausgabe laeuft nun
#   Stille: config.json → tts_vorlauf_ms, Standard 500, 0 schaltet ab.
# - Startprotokoll mit Datum und Uhrzeit:
#     ~/.local/share/comtux/comtux-start.log
#   Je eine Zeile beim Start und beim Beenden, mit Zeitstempel, Version,
#   Prozessnummer und Modus. Damit laesst sich nachlesen, wann COMTUX
#   lief, ohne die Konsole offen gehabt zu haben. Bewusst eine
#   Textdatei: lesbar mit "tail", auch wenn COMTUX nicht startet. Die
#   alte history.log schreibt seit Maerz 2026 niemand mehr.
#   Die ENDE-Zeile nutzt die beim Start gemerkte Version
#   (_LAUFENDE_VERSION) — get_and_update_version() erhoeht die
#   Patchnummer und wuerde sie bei jedem Beenden hochzaehlen.
# - Neuer Test tests/test_sprachausgabe_start.py.
#
# NEU IN V3.10.7 (10.10.2026):
# - Messenger und Konferenzen als Sprachbefehle. Erkannt wird nur, was
#   wirklich installiert ist:
#     "whatsapp"      → Whatsie (Flatpak com.ktechpit.whatsie)
#     "whatsapp web"  → eigene Chrome-App, behaelt die Sitzung
#     "threema" / "telegram" / "element" / "discord"
#     "zoom", "videokonferenz"
#   Dazu passend das Beenden per Namen.
# - Der WhatsApp-Eintrag zeigte vorher auf die Flatpak-ID
#   "org.whatsapp.desktop". Die gibt es nicht — der Befehl lief ins Leere.
#   Whatsie und Threema brauchen ausserdem --command= im flatpak-Aufruf,
#   genau wie ihre .desktop-Dateien (whatsie bzw. run.sh).
# - WICHTIGER FIX in der Erkennung: es gewinnt jetzt der LAENGSTE passende
#   Alias, nicht der erste in COMMANDS. Vorher schlug jede kurze Phrase
#   eine laengere, spezifischere, sofern sie weiter oben stand —
#   "whatsapp web" landete bei Firefox, weil Firefox die Phrase "web"
#   fuehrt. Das betraf jeden zusammengesetzten Befehl, dessen Teilwort
#   woanders als eigene Phrase vorkommt.
# - Neuer detect-Typ ("file", "/pfad") fuer eigene Skripte ausserhalb des
#   PATH. Nur ausfuehrbare Dateien zaehlen, sonst verschwindet der Befehl
#   stillschweigend aus COMMANDS.
# - Zoom wird mit dem kill-Muster "/opt/zoom" beendet, nicht "zoom":
#   pkill -f haette sonst auch zoom_vocal_routing.sh getroffen.
# - PRIVACY.md benennt jetzt, was beim Starten eines Messengers passiert:
#   COMTUX startet nur den Prozess und uebergibt keine Sprach- oder
#   Textdaten. Was die Programme selbst uebertragen, liegt beim Anbieter.
# - "whatsapp" laeuft nie ins Leere: fehlt Whatsie, uebernimmt die
#   WhatsApp-Web-App den Befehl und oeffnet die Anmeldung per QR-Code im
#   Browser. Dafuer gibt es in APP_REGISTRY das neue Feld
#   phrases_fallback — Phrasen, die eine App nur uebernimmt, wenn kein
#   anderer Befehl sie belegt. Solange Whatsie da ist, greift der Ersatz
#   nicht, "whatsapp" startet dann weiter die Flatpak-App.
# - Das Web-Skript sucht sich selbst einen Browser: Chrome, Chromium oder
#   Brave per --app (eigenes Fenster ohne Adressleiste), sonst Firefox per
#   --new-window. Vorher stand dort fest "google-chrome-stable" — ohne
#   Chrome lief es ins Leere.
# - Neuer Test tests/test_messenger.py.
#
# NEU IN V3.10.6 (07.10.2026):
# - "alle Programme schliessen" funktioniert jetzt wirklich. Vorher kam
#   "Es war nichts zu schliessen", obwohl 20 Fenster offen waren:
#   xdotool sieht auf Wayland nur X11-Fenster, also praktisch nur COMTUX
#   selbst unter XWayland. Auf Wayland laeuft es nun ueber KWin-Scripting
#   per DBus (closeWindow(), also die normale Schliessanfrage — die
#   Programme duerfen noch nach ungespeicherten Dateien fragen).
#   xdotool bleibt fuer echte X11-Sitzungen erhalten.
# - Terminals bleiben bewusst stehen: dort laeuft fast immer Arbeit, die
#   ein missverstandener Satz nicht wegraeumen soll. Die Liste steht in
#   config.json unter fenster_nicht_schliessen und ist aenderbar.
#
# NEU IN V3.10.5 (07.10.2026):
# - Bestaetigungsfenster fuer gefaehrliche Befehle von 15 auf 45
#   Sekunden. 15 waren strukturell zu kurz: zwischen erster und zweiter
#   Nennung liegen die gesprochene Warnung (~5s) und eine komplette
#   Aufnahme samt Erkennung — im Betrieb 9 bis 17 Sekunden. "Alle
#   Programme schliessen" liess sich deshalb nie bestaetigen, COMTUX
#   fragte endlos nach. Betraf auch herunterfahren und neu starten.
#   Die Zahl steht jetzt als DANGEROUS_CONFIRM_WINDOW an einer Stelle.
# - "programme schliessen" ohne "alle" trifft denselben Befehl; vorher
#   landete der Satz im Smart-Schliessen und fand kein Programm.
#
# NEU IN V3.10.4 (07.10.2026):
# - Wetter kennt jetzt vier Tage statt zwei. Im Betrieb gemeldet:
#   "wie wird das wetter uebermorgen" und "... am wochenende" wurden
#   beide mit dem HEUTIGEN Wetter beantwortet. Ursache war die
#   Pruefreihenfolge: "uebermorgen" enthaelt "morgen", und jeder
#   Wetterbefehl enthaelt "wetter" — geprueft wird jetzt vom
#   Spezielleren zum Allgemeineren.
#     heute / morgen / uebermorgen  → wttr.in liefert genau diese drei
#     wochenende                     → Samstag oder Sonntag, sofern er in
#                                      den drei Tagen liegt
#   Liegt das Wochenende weiter weg, sagt COMTUX das ehrlich statt
#   irgendein Wetter zu nennen.
#
# NEU IN V3.10.3 (07.10.2026):
# - Pipeline-Reihenfolge getauscht: Fuzzy-Matching zuerst, das LLM nur
#   noch fuer den Rest. gemma4:12b rechnet auf diesem Rechner auf der
#   CPU (keine CUDA-GPU) — gemessen 70 bis 130 Sekunden pro Satz. Mit
#   dem LLM an erster Stelle wartete jeder Befehl erst in den
#   8-Sekunden-Timeout. Bekannte Befehle treffen jetzt wieder sofort.
# - Semaphore-Warnung beim Beenden behoben:
#     "resource_tracker: There appear to be 1 leaked semaphore objects"
#   Ursache: os._exit() ueberspringt jede Aufraeumarbeit. COMTUX selbst
#   benutzt kein multiprocessing, die Semaphore kommt aus einer
#   Abhaengigkeit. _multiprocessing_aufraeumen() holt vor dem harten
#   Ende genau das nach, was Python bei sys.exit() tut, und beendet den
#   resource_tracker. Kein Unterdruecken von stderr noetig.
# - Der Abschiedssatz ("Besuche tux h s, Punkt D, E, fuer Updates")
#   bleibt buchstabenweise — das ist Absicht, damit man ihn versteht.
#
# NEU IN V3.10.2 (07.10.2026):
# - Ollama-Modell von llama3.1:8b auf gemma4 umgestellt. gemma4 trifft
#   deutsche Befehlsabsichten zuverlaessiger; llama3.1:8b kippte bei
#   Umgangsformulierungen gern ins Englische.
# - Modell steht jetzt in config.json (ollama.modell), nicht mehr im Code.
#   Aktiv ist gemma4:12b (8.02 GB). Das staerkere gemma4:26b (18.73 GB)
#   steht als ziel_modell daneben: es passt nicht in diesen Rechner
#   (30 GB RAM, ~13 GB frei, Swap belegt, keine CUDA-GPU) und wuerde mit
#   keep_alive dauerhaft in den Swap drucken. Begruendung in config.json.
# - keep_alive -1 (Modell bleibt im RAM, kein Laden beim ersten Befehl)
#   und think=false (Thinking kostet Zeit, die eine Sprachsteuerung
#   nicht hat) gehen jetzt bei jedem Request mit.
# - Der LLM-Zweig in der Pipeline ist aktiv. Vorher stand dort "if False":
#   Ollama lief nur noch fuer Fragen und wurde fuer Befehle uebersprungen.
#   Abschaltbar ohne Codeaenderung ueber config.json → ollama.aktiv.
# - Fehlt das Modell, sagt der Start das jetzt hin ("Modell fehlt" statt
#   stillem Fuzzy-Fallback) und nennt den Pull-Befehl.
# - Neue Sprachbefehle:
#     "wie wird das wetter"        → aktuelle Lage (wttr.in)
#     "wie wird das wetter morgen" → Vorhersage mit Min/Max und Regenrisiko
#     "alle programme schliessen"  → schliesst alle Fenster ausser COMTUX
#   Musik (play/pause/naechster Song) und Lautstaerke (lauter/leiser/
#   stumm) waren bereits vorhanden und sind durch Tests abgesichert.
# - "alle programme schliessen" musste VOR das Smart-Schliessen oben in
#   execute_command: dort faengt "schliessen" jeden Satz ab und sucht
#   einen Programmnamen, den es hier nicht gibt. Geschlossen wird mit
#   xdotool windowclose (WM_DELETE_WINDOW) — die Programme duerfen noch
#   nach ungespeicherten Dateien fragen. Kein pkill. Zaehlt als
#   gefaehrlicher Befehl, braucht also die doppelte Bestaetigung.
# - Der Wetterort kommt aus der KDE-Plasma-Konfiguration (Wetter-Widget,
#   Abschnitt WeatherStation) — also aus einer lokalen Datei, die der
#   Nutzer selbst gesetzt hat. Damit entfaellt jede IP-Ortung. Ohne Ort
#   wird NICHT abgefragt, sondern "Bitte Wetter in KDE einrichten"
#   geantwortet.
#   Geprueft am 07.10.2026: KDE speichert selbst keine Wetterwerte auf
#   Platte, auch nicht nach einer Aktualisierung des Widgets. Die
#   Plasma-Dataengine holt sie extern (wetter.com bzw. NOAA) und haelt
#   sie nur im Speicher von plasmashell; lokal lesbar ist allein der
#   Ort. Die Messwerte kommen daher von wttr.in — benannt in PRIVACY.md
#   und ueber config.json → wetter.online abschaltbar.
# - Zwei Fehler im bis dahin unerreichbaren Wetterpfad mitgefixt:
#   urllib.request.quote gibt es nicht (nur urllib.parse), und der leere
#   Ort wurde als Ortsname "auto" verschickt.
# - sitz_sprueche.py nimmt dasselbe Modell aus config.json, damit nicht
#   zwei Modelle gleichzeitig im RAM liegen.
# - Neuer Test tests/test_gemma4.py.
#
# NEU IN V3.10.1 (07.10.2026):
# - Web-UI lauscht nur noch auf 127.0.0.1. Vorher stand fest 0.0.0.0 im
#   Quelltext: im Docker harmlos (die Freigabe begrenzt auf localhost),
#   seit dem Autostart auf dem Rechner aber im ganzen Netz erreichbar —
#   mitlesbar, schaltbar, ohne Passwort. COMTUX_WEBUI_HOST setzt es um,
#   der Container setzt dort bewusst 0.0.0.0.
# - Beenden im Headless-Betrieb stuerzte mit AttributeError ab: die
#   HeadlessGUI hat kein Fenster zum Verbergen. Damit endete ein
#   SIGTERM im Container ohne Abschied, ohne gestoppte Dienste und mit
#   Exit-Code 1. Gefunden vom neuen Test tests/test_beenden.py.
# - comtux-version-sync.py gleicht die Produktversion ab: Docker-Image,
#   Dockerfile und PRIVACY.md. Das Image hiess 3.3.0, waehrend der Code
#   bei 3.9.4 stand.
# - Interne Tests unter tests/ (nicht Teil der Auslieferung).
#
# NEU IN V3.10.0 (07.10.2026):
# - Antwortzeit verkuerzt. Gemessen auf dieser Maschine ueber neun
#   Testsaetze: 2.89s -> 2.49s je Erkennung, bei gleicher Trefferzahl.
#     beam_size 5 -> 1          (groesster Einzelposten)
#     temperature-Fallback aus  (Whisper probierte bis zu sechsmal)
#     cpu_threads 8 ausdruecklich gesetzt
#     Schluss-Stille wird vor der Erkennung abgeschnitten
# - Die Zeitangabe im Log war irrefuehrend: sie zaehlte ab Beginn des
#   Zuhoerens, enthielt also vor allem die Wartezeit, bis ueberhaupt
#   jemand sprach. Jetzt steht die Erkennungszeit getrennt vom
#   gesamten Fenster.
# - Die Feinjustierung ist jetzt WIRKLICH einstellbar. CONFIG wurde nie
#   aus config.json gelesen — config.json fuellt APPCONFIG, und das ist
#   ein anderer Topf. Die Schwellen standen also im Quelltext, obwohl
#   der Kommentar etwas anderes behauptete. uebernimm_tuning() holt sie
#   jetzt heraus, und fehlende Eintraege werden einmalig in config.json
#   ergaenzt, damit sie sichtbar sind.
#
# NEU IN V3.9.2 (07.10.2026):
# - "hey, comtux, schliesse firefox" liess "hey, ," im Befehl stehen.
#   Whisper schreibt Kommas, das alte Muster suchte "hey comtux" ohne.
#   Folge: der Rest stand im Text, in der Ansage ("hey, , schliesse
#   firefox wird beendet") — und "comtux beenden" wurde zu "hey, ,
#   beenden" und damit NICHT mehr als Beenden-Befehl erkannt.
#   Jetzt putzt befehl_bereinigen() an genau einer Stelle.
# - Die Ansage nennt das Programm statt den ganzen Satz:
#   "firefox wird beendet".
# - Nach einem Mikrofon-Wechsel wird der Pegel gemessen. Kommt nichts
#   an, steht das im Log, statt dass COMTUX einfach stumm bleibt.
# - Sprachausgabe nimmt wieder aplay zuerst und faellt bei einem Fehler
#   auf pw-play/paplay zurueck; die Zeile "[Ton: aplay, 5.2s]" sagt,
#   wer gespielt hat. Einstellbar ueber config.json: audio_player.
#
# NEU IN V3.9.1 (07.10.2026):
# - "sollte. sollte. sollte." auf Stille: drei Sicherungen statt einer.
#   Die Sprach-Schwelle liegt jetzt bei RMS 0.035 statt 0.020, die
#   fertige Aufnahme muss im Mittel 0.012 erreichen, und erfundene
#   Wiederholungen werden am Muster erkannt. Beide Schwellen stehen in
#   config.json. Gemessen an echter Raumstille: 0 von 32 Frames ueber
#   der Schwelle, Gesamt-RMS 0.0003.
# - Der Datenschutz-Tab nimmt Version und Datum aus dem laufenden
#   Programm. In PRIVACY.md stand 3.3.0 vom 06.10.2026 — eine zweite
#   Stelle, die beim Versionswechsel vergessen wurde.
#
# NEU IN V3.9.0 (07.10.2026):
# - Anzeige-Aenderungen aus fremden Threads laufen ueber eine
#   Warteschlange statt direkt in Tkinter (45 Aufrufe). Tcl ist nicht
#   gegen gleichzeitige Zugriffe gesichert; irgendwann traf ein
#   after() aus dem Audio-Thread in den Umbau der Ereignisliste — und
#   das Fenster stand. Gemessen: nach rund zehn Minuten Dauerbetrieb.
# - Mikrofone werden in einem EIGENEN Prozess ausprobiert. Mehrere
#   Knoten bringen PortAudio nicht zu einem Fehler, sondern zum
#   Absturz (upmix, vdownmix: Speicherzugriffsfehler; Studio 1824c Pro:
#   SIGABRT). Kein try/except hilft, der Absturz passiert in C. Beim
#   Durchprobieren der Geraete ist COMTUX genau daran gestorben.
# - Aufnahme mit der Rate, die das Geraet kann, statt starr 16000 Hz.
#   48-kHz-Interfaces liessen sich vorher gar nicht oeffnen.
# - Mikrofone ueber PipeWire waehlbar: damit ist JEDES angeschlossene
#   Geraet nutzbar, auch solche, die PortAudio nicht oeffnen kann.
#   Monitor-Quellen werden nie angeboten — die Standardquelle dieses
#   Systems war der Mitschnitt der Lautsprecher, COMTUX hat also
#   YouTube transkribiert statt zuzuhoeren.
# - Sprachausgabe ueber PipeWire statt direkt auf das ALSA-Geraet:
#   aplay kam an ein belegtes Standardgeraet nicht heran, der Abschied
#   blieb still. Fehler werden jetzt gemeldet statt verschluckt.
# - Web-Monitor wird mitgestartet und beim Beenden mitgenommen.
# - Sauberes Beenden auch bei SIGTERM und SIGHUP (Abmelden, kill).
# - Mausrad scrollt nur noch, statt die Auswahl zu verstellen; der
#   Hotword-Schalter schreibt seinen Zustand aus; "schliesse X"
#   startet X nicht mehr versehentlich; Startbild beim Laden.
# - Ruhigeres Design: eine Akzentfarbe fuer Struktur, Farbe sonst nur
#   da, wo sie einen Zustand bedeutet.
# - Docker startet nicht mehr von selbst neu (restart: "no").
#
# NEU IN V3.8.0 (07.10.2026):
# - Desktop-GUI nach TUXPLAYER-Standard, wie STUDIO-MASTER: alle Farben
#   und Schriftgroessen stehen jetzt an EINER Stelle (TUX_* und F_*).
#   Vorher stand jede Farbe als Zahl am Widget — so sind Grau auf Grau
#   und 8pt-Schrift durchgerutscht, ohne dass es jemandem auffiel.
# - Einstellungen im Stil der DaVinci-Resolve-Settings: farbiger
#   Abschnitts-Kopf, Trennlinie, jede Auswahl eine eigene Karte. Die
#   gewaehlte Karte ist komplett eingefaerbt — einen Punkt von wenigen
#   Pixeln sieht man auf Schwarz nicht.
# - Nichts mehr unter 11pt, Grundschrift #e8e8e8, Felder #1a1a1a.
# - Schaltflaechen farbig ueber die volle Breite, mit schwarzer Schrift
#   auf der Akzentflaeche (ueber 15:1 Kontrast).
# - Die Adresse steht als "tuxhs.de" im Fenster. Auseinandergezogen
#   gehoert sie nur in speak(). Nebenbei: LOGO_URL_MAIN zeigte auf
#   "https://tux h s punkt de/..." und konnte nie laden.
# - "hey comtux" liess den Rest "hey, !" stehen; COMTUX hielt das fuer
#   einen Befehl und fragte "Text in geany einfuegen?". Fuellwoerter
#   allein gelten jetzt nicht mehr als Eingabe.
# - Die Web-UI wird beim Beenden ueber /proc gesucht statt mit
#   "pkill -f comtux_webui.py". Das vergleicht gegen die ganze
#   Kommandozeile und erschlaegt jeden Prozess, in dem der Dateiname
#   vorkommt — beim Testen die aufrufende Shell.
#
# NEU IN V3.7.0 (07.10.2026):
# - COMTUX stand nach jedem diktierten Satz still, der kein Befehl war.
#   wl-copy gabelt sich ab; das Kind erbt die Pipes von capture_output
#   und haelt sie offen, bis jemand anders etwas kopiert. Gemessen:
#   46 Sekunden. Jetzt /dev/null statt Pipes, plus Zeitgrenze.
# - Mikrofon-Auswahl und Scrollbalken waren hellgrau mit schwarzer
#   Schrift: ttk-Thema "clam" bringt eigene Farben mit, wenn man keine
#   setzt. Jedes benutzte ttk-Widget hat jetzt ausdrueckliche Farben.
# - Das Fenster schliessen beendet jetzt ALLES: diesen Prozess, die
#   Web-UI (comtux_webui.py) und die Docker-Container comtux_headless
#   und comtux_webui. Danach startet COMTUX sofort wieder — "comtux-stop"
#   von Hand ist nicht mehr noetig.
#   Vorher lief der Container weiter, schrieb seine Status-Datei fort,
#   und die Instanz-Pruefung wies den naechsten Start ab.
# - Alle vier Beendigungsarten (X-Button, Tray-Menue, Sprachbefehl,
#   Strg+C) gehen durch beende_komplett() — eine Stelle, ein Verhalten.
#   Beendet wird mit os._exit() und einer Notbremse nach 25 Sekunden:
#   ein haengender PortAudio-Stream oder ein zaeher Container darf das
#   Beenden nicht aufhalten, sonst bleibt der Lock belegt.
# - Einstellungen wirken SOFORT, ohne Neustart: Mikrofon (der Audio-
#   Stream wird neu aufgebaut), Sprache, Sprechtempo und Whisper-Modell
#   (wird im Hintergrund nachgeladen). Eine laufende Aufnahme wird fuer
#   die Umstellung verworfen — die Umstellung dauert damit hoechstens
#   einen Frame, also 0,25 Sekunden.
# - Tabs in der Desktop-GUI bleiben beim Anklicken gleich gross und
#   behalten ihre helle Schrift. Der aktive Tab unterscheidet sich nur
#   noch durch den Hintergrund. Vorher zog das Thema "clam" den
#   gewaehlten Tab zusammen und faerbte die Schrift gruen — die ganze
#   Leiste wanderte bei jedem Klick.
#
# NEU IN V3.6.0 (06.10.2026):
# - Settings-Tab auch in der Web-UI (Port 7080), dieselben fuenf
#   Einstellungen wie auf dem Desktop.
# - Die Auswahllisten liegen nur hier und gehen ueber die Status-Datei
#   an die Web-UI — keine doppelte Pflege.
# - Uebergabedatei comtux_settings.json: die Web-UI laeuft im Docker in
#   einem eigenen Container und kaeme an config.json nicht heran.
#   COMTUX liest sie beim Start und im Betrieb und fuehrt config.json
#   nach; geschrieben wird jede Datei nur von einer Seite.
# - Werte aus der Web-UI werden geprueft, bevor sie uebernommen werden.
#
# NEU IN V3.5.0 (06.10.2026):
# - Settings-Tab in der Desktop-GUI: Sprechtempo, Whisper-Modell,
#   Sprache, Hotword und Mikrofon an einem Ort, Speicherung in
#   config.json.
# - Whisper-Modell und Sprache kommen jetzt aus config.json
#   (Reihenfolge: Umgebungsvariable > config.json > Code-Default).
# - Hotword-Schalter wirkt ohne Neustart; der Tab sagt bei jeder
#   Einstellung dazu, ob sie sofort greift oder einen Neustart braucht.
# - Ein konfiguriertes, gerade nicht verfuegbares Mikrofon bleibt in der
#   Auswahl stehen, statt beim Speichern still verworfen zu werden.
#
# NEU IN V3.4.0 (06.10.2026):
# - Sprechtempo fuer JEDEN Menschen, nicht nur fuer langsame:
#   Profile schnell / normal / langsam / sehr_langsam / auto.
# - Jedes Profil ist ein BAND, kein fester Wert — COMTUX regelt sich
#   darin auf die einzelne Person ein. Bewusst unsymmetrisch: schnell
#   anheben, langsam senken. Ein zu kurzes Fenster zerschneidet einen
#   Satz, ein zu langes kostet nur Zehntelsekunden.
# - Nachzuegler-Erkennung: setzt Sprache direkt nach dem Aufnahmeende
#   wieder ein, war der Abbruch zu frueh — das einzige verlaessliche
#   Signal fuer eine Pause oberhalb der eigenen Schwelle.
# - Abfrage beim ersten Start und per --setup; im GUI jederzeit
#   aenderbar (Button "Sprechtempo").
#
# NEU IN V3.3.0 (06.10.2026):
# - Home Assistant vollstaendig entfernt (~420 Zeilen): REST-API-Modul,
#   Sprachbefehle fuer Licht/Heizung/Solar/Wetter/Szenen/Kamera, Setup-GUI,
#   Pipeline-Stufe und __main__-Initialisierung.
# - Module homeassistant.py, ha_sprachparser.py, ha_setup_gui.py und
#   entity_mapper.py geloescht (in der Git-Historie erhalten).
# - Toter Code _open_ha_setup() entfernt (war nirgends aufgerufen).
# - database.py auf die Tabelle befehlsverlauf reduziert; der Verlauf
#   haengt nicht mehr am HA-Zweig, sondern protokolliert jeden erkannten
#   Befehl im allgemeinen Erkennungspfad.
# - config.json, docker/* und PRIVACY.md von HA-Eintraegen bereinigt.
#
# NEU IN V2.3.0:
# - Internationaler Modus (Automatische DE/EN Erkennung).
# - Dynamisches Branding-Interface (lädt lokales TUX-Banner alle 10 Min).
# - Optimierter Header mit vollständiger Human-Purpose Dokumentation.
#
# NEU IN V3.1.0:
# - --headless Flag: startet COMTUX ohne Tkinter-GUI (Docker / Industrie 4.0).
# - HeadlessGUI-Klasse: stdout-Logging ersetzt GUI-Elemente im headless Pfad.
# - Tkinter-Imports bedingt — headless benoetigt kein python3-tk Paket.
# - Tkinter-GUI bleibt vollstaendig erhalten (normaler Betrieb unveraendert).
#
# NEU IN V2.4.0:
# - Whisper initial_prompt: "comtux" wird zuverlässiger erkannt.
# - HOTWORD_FIXES: Normalisiert Schreibweisen wie "komm tux", "com-tux" → "comtux".
# - "zeige desktop" Befehl (wmctrl / xdotool).
# - System Tray Icon via pystray (optional, mit Rechtsklick-Menü).
# ==============================================================================

import warnings
warnings.filterwarnings("ignore")
import os
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav
# NICHT "as signal": der Name gehoert schon dem Signal-Modul der
# Standardbibliothek, eine Zeile weiter unten importiert.
import scipy.signal as scipy_signal
from math import gcd as _gcd
import math                      # Hauptauftrag 6: qualitaet_db (dBFS)
import subprocess, tempfile, sys, json, time, webbrowser, urllib.request, urllib.error, re, signal
import hashlib
from difflib import get_close_matches
# ─── Headless-Modus: --headless deaktiviert tkinter (Docker / I4.0) ──────────
_HEADLESS = "--headless" in sys.argv

if not _HEADLESS:
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError:
        tk = None
        messagebox = None
    import tkinter.ttk as ttk
    import tkinter.messagebox
else:
    # Stub-Objekte: GUI-Klassenkoerper bleiben definierbar, werden nie instanziiert
    from unittest.mock import MagicMock as _MM
    tk  = _MM()
    ttk = _MM()
    for _m in ("tkinter", "tkinter.ttk", "tkinter.messagebox"):
        sys.modules.setdefault(_m, _MM())

from threading import Thread, Lock, Event
import queue as _queue
from datetime import datetime
from faster_whisper import WhisperModel

_TIPPER_CACHE = None


def _tipper():
    """Womit laesst sich auf dieser Sitzung Text eintippen?

    Auf Wayland ist wtype der richtige Weg: es spricht
    zwp_virtual_keyboard_v1 und schickt die Zeichen als echte
    Tastatureingabe an das Fenster, das gerade den Fokus hat. Die
    Zwischenablage bleibt dabei unberuehrt — und genau die war das
    Problem: jedes wl-copy erzeugt ein Zwischenablage-Ereignis, worauf
    sich der Klipper von Plasma mit seinem Fenster in den Vordergrund
    schiebt. Der Fokus lag danach bei Klipper, nicht beim Editor, und
    der Ablauf stand.

    Nur: auf Plasma 6 laesst KWin wtype nicht an das Protokoll heran
    (geprueft am 10.10.2026). Dort bleibt ydotool — das tippt ueber
    /dev/uinput, also unterhalb des Compositors, und kommt deshalb an
    jedem Fenstersystem durch. Es braucht dafuer den Dienst ydotoold;
    laeuft der nicht, wartet der Aufruf ins Leere, darum wird er
    vorher geprueft.

    Geht keiner der beiden Wege, bleibt die Zwischenablage als letzte
    Ebene — mit Klipper-Fenster, aber lieber das als ein verlorener Satz.
    """
    global _TIPPER_CACHE
    if _TIPPER_CACHE is not None:
        return _TIPPER_CACHE
    from shutil import which
    if os.environ.get("XDG_SESSION_TYPE") != "wayland":
        _TIPPER_CACHE = "xdotool" if which("xdotool") else ""
        return _TIPPER_CACHE

    # "installiert" heisst auf Wayland nicht "nutzbar": geprueft am
    # 10.10.2026 auf Plasma 6 antwortet wtype mit "Compositor does not
    # support the virtual keyboard protocol" — KWin gibt
    # zwp_virtual_keyboard_v1 nicht an beliebige Programme frei. Darum
    # einmal wirklich fragen, mit leerem Text: das tippt nichts und sagt
    # trotzdem, ob der Weg offen ist. Sonst waere jeder Satz verloren.
    if which("wtype"):
        try:
            if subprocess.run(["wtype", "--", ""], capture_output=True,
                              timeout=5).returncode == 0:
                _TIPPER_CACHE = "wtype"
                return _TIPPER_CACHE
        except Exception:
            pass

    if which("ydotool") and _ydotoold_laeuft():
        _TIPPER_CACHE = "ydotool"
        return _TIPPER_CACHE

    _TIPPER_CACHE = ""
    if which("ydotool"):
        print(f"{Y}  Tippen nicht moeglich: der Dienst ydotoold laeuft "
              f"nicht. Einmalig einschalten mit\n"
              f"    systemctl --user enable --now ydotool.service{RST}",
              flush=True)
    else:
        print(f"{Y}  Tippen nicht moeglich: weder wtype (von KWin nicht "
              f"unterstuetzt) noch ydotool nutzbar — es bleibt die "
              f"Zwischenablage{RST}", flush=True)
    return _TIPPER_CACHE


def _ydotoold_laeuft() -> bool:
    """Laeuft der ydotool-Dienst? Ohne ihn blockiert jeder Aufruf."""
    try:
        return subprocess.run(["pgrep", "-x", "ydotoold"],
                              capture_output=True, timeout=3).returncode == 0
    except Exception:
        return False


def safe_type(text: str) -> bool:
    """Tippt Text in das Fenster mit Fokus. True, wenn getippt wurde.

    Tippt oder tippt nicht — in die Zwischenablage weicht diese Funktion
    NICHT aus. Das tut nur noch zwischenablage_befehl(), und zwar auf das
    gesprochene Wort hin. Ein stiller Umweg ueber wl-copy war genau der
    Weg, auf dem das Klipper-Fenster von Plasma nach vorne kam.

    Frueher stand hier das Gegenteil: auf Wayland ging es immer ueber
    wl-copy, und der X11-Zweig rief sich selbst auf — eine
    Endlosrekursion.
    """
    if not text:
        return False
    prog = _tipper()
    try:
        if prog == "wtype":
            # "--" trennt den Text von den Optionen; ein Satz, der mit
            # "-" beginnt, waere sonst ein unbekanntes Argument.
            r = subprocess.run(["wtype", "--", text],
                               capture_output=True, timeout=20)
            if r.returncode == 0:
                print(f"{C}  Text getippt (wtype){RST}", flush=True)
                return True
            print(f"{Y}  wtype meldet Fehler: "
                  f"{r.stderr.decode('utf-8', 'replace')[:120].strip()}{RST}",
                  flush=True)
        elif prog == "ydotool":
            r = subprocess.run(["ydotool", "type", "--", text],
                               capture_output=True, timeout=20)
            if r.returncode == 0:
                print(f"{C}  Text getippt (ydotool){RST}", flush=True)
                return True
        elif prog == "xdotool":
            r = subprocess.run(["xdotool", "type", "--clearmodifiers", "--", text],
                               capture_output=True, timeout=20)
            if r.returncode == 0:
                print(f"{C}  Text getippt (xdotool){RST}", flush=True)
                return True
    except subprocess.TimeoutExpired:
        print(f"{Y}  Tippen ({prog}) hat zu lange gebraucht{RST}", flush=True)
    except Exception as e:
        print(f"{Y}  Tippen ({prog}) nicht moeglich: {e}{RST}", flush=True)

    return False


def in_zwischenablage(text: str) -> bool:
    """Legt Text in die Zwischenablage. True bei Erfolg.

    stdout/stderr nach /dev/null, NICHT abgreifen: wl-copy gabelt sich
    ab und laesst einen Prozess stehen, der die Zwischenablage haelt,
    bis jemand anders etwas hineinkopiert. Dieses Kind erbt die Pipes
    von capture_output=True, und subprocess.run wartet, bis die Pipes
    schliessen — gemessen 46 Sekunden am 07.10.2026.
    """
    try:
        r = subprocess.run(["wl-copy", text], check=False,
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=5)
        if r.returncode == 0:
            print(f"{C}  Text in der Zwischenablage{RST}", flush=True)
            return True
    except (subprocess.TimeoutExpired, OSError) as e:
        print(f"{Y}  Zwischenablage nicht erreichbar: {e}{RST}", flush=True)
    return False


def safe_key(wid, taste) -> bool:
    """Schickt einen Tastendruck. True, wenn es geklappt hat.

    Auf X11 gezielt an das Fenster wid, auf Wayland an das Fenster mit
    Fokus — ein Protokoll, mit dem sich ein fremdes Fenster adressieren
    laesst, gibt es dort nicht. Vorher rief diese Funktion sich selbst
    auf und lief in eine Endlosrekursion.
    """
    try:
        if os.environ.get("XDG_SESSION_TYPE") == "wayland":
            from shutil import which
            if which("wtype"):
                return subprocess.run(["wtype", "-k", str(taste)],
                                      capture_output=True,
                                      timeout=5).returncode == 0
            return False
        return subprocess.run(
            ["xdotool", "key", "--window", str(wid), "--clearmodifiers",
             str(taste)],
            capture_output=True, timeout=5).returncode == 0
    except Exception as e:
        print(f"{Y}  Tastendruck nicht moeglich: {e}{RST}", flush=True)
        return False


# --- Befehlsverlauf-Datenbank (optional — nur geladen wenn vorhanden) ---
try:
    from database import ComtuxDB
    MODULES_OK = True
except ImportError as _me:
    MODULES_OK = False

# Verlaufs-Datenbank — wird in __main__ befüllt
COMTUX_DB: "ComtuxDB | None" = None

# Ollama LLM Parser (optional — läuft wenn ollama serve aktiv ist)
try:
    from comtux_ollama import OllamaParser
    _OLLAMA_AVAILABLE = True
except ImportError:
    _OLLAMA_AVAILABLE = False
OLLAMA_PARSER = None  # OllamaParser | None


def ollama_aktiv() -> bool:
    """
    Ob der LLM-Zweig in der Erkennungs-Pipeline laufen darf.

    Steuerung ueber config.json → ollama.aktiv, bei jedem Befehl neu
    gelesen. APPCONFIG wird erst in __main__ gefuellt, darum eine
    Funktion und keine Konstante.
    """
    return bool((APPCONFIG.get("ollama") or {}).get("aktiv", True))

# Headless-Modus: True wenn --headless gesetzt (Docker/I4.0)
# Programme können nicht direkt gestartet werden → Host-Relay nutzen
HEADLESS_MODE = False
RELAY_FILE    = os.environ.get("COMTUX_RELAY_FILE", "/data/comtux_launch.json")


def relay_launch(cmd_exec: str, display_name: str) -> bool:
    """
    Im Headless-Modus: schreibt Startbefehl in Relay-Datei statt direkt zu starten.
    comtux_relay.sh auf dem Host liest die Datei und führt den Befehl aus.
    Gibt True zurück damit der Caller weiß dass der Befehl übergeben wurde.
    """
    try:
        # Prozessname für pgrep-Check im Relay (nur bei App-Starts mit &)
        proc_name = cmd_exec.split()[0] if cmd_exec.rstrip().endswith("&") else ""
        payload = {"cmd": cmd_exec, "name": display_name,
                   "check_proc": proc_name,
                   "ts": datetime.now().isoformat(timespec="seconds")}
        tmp = RELAY_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(payload, f)
        os.replace(tmp, RELAY_FILE)
        return True
    except Exception as e:
        print(f"  Relay-Fehler: {e}", flush=True)
        return False

# System Tray ist optional — nur im GUI-Modus mit X11-Display sinnvoll.
# Im Headless-Modus (Docker/I4.0) wird pystray komplett uebersprungen,
# da pystray beim Import sofort X11 verbindet (Xlib.error.DisplayNameError).
def _tray_weg_waehlen() -> None:
    """Sorgt dafuer, dass das Tray-Symbol modern angemeldet wird.

    pystray kennt zwei Wege. Ohne das Modul "gi" nimmt es "_xorg" und
    bettet ein altes X11-Symbol ein. Auf einem Wayland-Desktop gibt es
    aber keinen X11-Tray mehr: Plasma muss dafuer die Bruecke
    xembedsniproxy starten, und die fragt den Benutzer um Erlaubnis,
    Eingabegeraete zu steuern. Am 13.10.2026 gemeldet — ein Dialog
    "xembedsniproxy moechte Eingabegeraete steuern", mitten im Betrieb,
    mit einer beunruhigenden Warnung daneben.

    Mit "gi" nimmt pystray "_appindicator" und meldet das Symbol ueber
    StatusNotifierItem an. Das ist der Weg, den Plasma selbst benutzt:
    keine Bruecke, kein Dialog, keine Berechtigung.

    python-gobject liegt auf diesem System bereit, nur sieht das venv
    es nicht (include-system-site-packages = false). Der Pfad wird
    darum ANGEHAENGT, nicht vorangestellt: so gewinnt bei jedem Paket
    weiterhin das venv, und es kommt nur dazu, was dort fehlt.
    """
    if os.environ.get("PYSTRAY_BACKEND"):
        return                       # von Hand gesetzt — nicht ueberstimmen
    try:
        import gi                                            # noqa: F401
    except ImportError:
        import glob
        v = f"{sys.version_info.major}.{sys.version_info.minor}"
        for pfad in glob.glob(f"/usr/lib/python{v}/site-packages"):
            if os.path.isdir(os.path.join(pfad, "gi")):
                sys.path.append(pfad)
                break
        try:
            import gi                                        # noqa: F401
        except ImportError:
            return                   # kein gi: beim alten Weg bleiben
    try:
        gi.require_version("AyatanaAppIndicator3", "0.1")
    except Exception:
        try:
            gi.require_version("AppIndicator3", "0.1")
        except Exception:
            return                   # keine Anbindung: alten Weg lassen
    os.environ["PYSTRAY_BACKEND"] = "appindicator"


try:
    if _HEADLESS:
        raise ImportError("Headless — pystray wird nicht benoetigt")
    _tray_weg_waehlen()
    import pystray
    from PIL import Image as _PILImg, ImageDraw as _PILDraw
    PYSTRAY_OK = True
except Exception:
    PYSTRAY_OK = False

SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")

DEFAULT_CONFIG = {
    "sprache":         "de",
    "stimme":          "de",
    "geschwindigkeit": 130,
    "pitch":           50,
    "hotword":         "hey comtux",
    "hotword_aktiv":   False,
    # Prompt 05 Teil 2 (11.11.2026): persoenliche Weckwort-Varianten, angelernt
    # oder eingetippt. Leer = nur "comtux" und die festen Verhoerer.
    "hotword_varianten": [],
    "_doku_hotword_varianten": (
        "Liste von Woertern oder kurzen Saetzen, die fuer DICH als Weckwort "
        "gelten, z. B. ['camtu', 'tux']. Gefuellt ueber 'Weckwort anlernen' "
        "(dreimal sagen, COMTUX merkt sich, was es hoert) oder von Hand. "
        "Warum: Dialekt, Akzent oder ein Sprachfehler schreiben 'comtux' "
        "anders, und eine feste Liste kann das nie abdecken (Heiko, "
        "11.11.2026). Je lockerer, desto eher loest ein Fernseher aus."),
    # Prompt 05 Teil 5 (11.11.2026, Heiko: "alles lokal ist ein Muss, mit
    # KI-Modell als Kern, nicht als Rueckfall"). Braucht ollama.aktiv = true.
    "ki_kern": True,
    "_doku_ki_kern": (
        "true heisst: jeder Satz nach dem Weckwort geht zuerst an das lokale "
        "Ollama-Modell (ollama.modell), mit Befehlskatalog, offenen Fenstern, "
        "laufenden Programmen, Mikrofonen und den letzten fuenf Austauschen. "
        "Das Modell antwortet mit JSON (Absicht, Befehl, Ziel, Antwortsatz). "
        "Ausgefuehrt wird NUR, was im Katalog oder in der Fensterliste steht, "
        "ueber dieselben Schutzwege wie bisher (Schutzliste, Ja/Nein). Kein "
        "Shell-Zugriff fuer das Modell. Antwortet das Modell nicht (Ollama aus, "
        "Zeitueberschreitung), gilt die Befehlstabelle wie bisher. Gemessen "
        "11.11.2026 23:45 auf Heikos NUC (CPU): llama3.2 5-6 s je Befehl und "
        "richtig, qwen2.5:7b 8-11 s, gemma4:12b 57-91 s und leer."),
    # Begruessung beim Start — eine Stelle fuer beide Fassungen.
    "startansage":     True,
    # Hauptauftrag 8 (12.11.2026): rechtliche Einwilligung beim ersten Start.
    # 0 = noch nicht erteilt. Steigt EINWILLIGUNG_VERSION, wird neu gefragt.
    "einwilligung_version": 0,
    "_doku_einwilligung_version": (
        "Welche Fassung des Hinweistexts (Datenschutz, wttr.in, GPL-Haftung) "
        "der Nutzer bestaetigt hat. 0 heisst: COMTUX fragt beim naechsten Start. "
        "Headless ohne Terminal: COMTUX_EINWILLIGUNG=ja setzt die Zustimmung."),
    # Ausfuehrliches Protokoll im Terminal.
    "protokoll_ausfuehrlich": False,
    "_doku_protokoll_ausfuehrlich": (
        "Zeigt im Terminal zusaetzlich jede Meldung, die zwischen dem "
        "Sprach-Loop und der Oberflaeche laeuft — erkannter Text, "
        "Zustand, Pegel, Ampel. Eingeschaltet wird das seit dem "
        "24.10.2026 NUR noch beim Start mit 'comtux --bruecke'; dieser "
        "Schluessel steuert es nicht mehr. Grund: er stand auf true, "
        "und in zwoelf Minuten kamen 1009 Meldungen, in denen das "
        "Erkannte unterging — dasselbe, was schon am 19.10.2026 mit "
        "'Warte auf Hotword' alle 15 Sekunden passiert war. Eine "
        "Einstellung, die dauerhaft gilt, wird vergessen; eine Flagge "
        "gilt fuer einen Lauf. Das Kaestchen im Reiter EINSTELLUNGEN "
        "steht noch da und wird weiter gespeichert, bewirkt aber "
        "nichts mehr — ob es bleibt, entscheidet Heiko"),
    "_doku_startansage": (
        "Sagt COMTUX beim Start 'Willkommen bei COMTUX ...'? true ist der "
        "Standard und das Verhalten von 3.9. false startet stumm: dann "
        "entfaellt auch die halbe Sekunde Pause davor, und der Loop "
        "beginnt sofort. Den ersten Satz schuetzt dann der kalte Vorlauf "
        "(tts_vorlauf_kalt_ms, 2500 ms) — das erste 'Ja?' nach dem "
        "Weckwort kommt also trotzdem vollstaendig. Die Begruessung wird "
        "VOR dem Mikrofon gesprochen und ganz abgewartet: hoert COMTUX "
        "sich selbst, wird daraus ein Befehl — am 13.10.2026 wurde aus "
        "'Dein' das Wort 'dateien', und der Dateimanager ging auf. "
        "Im Fenster: Reiter EINSTELLG, Schalter 'Begruessung beim Start'."),
    # Leerlauf: wie lange ohne Befehl, was dann, und wie lange COMTUX
    # auf eine Antwort wartet, nachdem er nachgefragt hat. Einstellbar
    # im Einstellungen-Reiter, siehe LEERLAUF_WAHL.
    "leerlauf_ende_s":   0,
    "leerlauf_aktion":   "beenden",
    "leerlauf_frage_s":  60,
    "max_verlauf":     20,
    "apps": {
        "browser":      "firefox",
        "editor":       "kate",
        "dateimanager": "nautilus",
        "terminal":     "xterm"
    },
    # schnell | normal | langsam | sehr_langsam | auto
    # Wird beim ersten Start abgefragt (--setup) und kann im GUI
    # jederzeit geaendert werden.
    "sprechtempo":   "auto",
    # tiny | base | small | medium | large-v3 — groesser trifft besser,
    # braucht aber mehr RAM und Rechenzeit.
    "whisper_model": "small",
    # auto | de | en — "auto" erkennt die Sprache je Aufnahme.
    "sprache":       "auto",
    "audio_device":  None,
    # COMTUX nimmt das Mikrofon, das in KDE eingestellt ist.
    "mikrofon_wie_kde": True,
    # COMTUX sucht sich NICHT selbst ein anderes Mikrofon.
    "mikrofon_automatik": False,
    # Hauptauftrag 3 (11.11.2026): automatik | systemstandard | fest
    "betriebsart": "automatik",
    "_doku_betriebsart": (
        "automatik heisst: COMTUX prueft die Quellen selbst (vorhanden, "
        "Monitor, Fehler, stumm, Takt) und nimmt die erste brauchbare in "
        "dieser Reihenfolge: Wahl aus Tux Mic Studio (active_mic.json), "
        "zuletzt erfolgreiche Quelle, audio_quelle aus dieser Datei, "
        "Systemstandard, dann alle uebrigen nach Bauart (Mic vor Line). "
        "Gewechselt wird nur bei gemessenem Problem, nie bei Stille, und "
        "hoechstens einmal je 60 Sekunden. systemstandard heisst: nur die "
        "PipeWire-Standardquelle (wie KDE). fest heisst: nur audio_quelle "
        "bzw. audio_device_name — liefert sie nichts, sagt COMTUX das und "
        "wechselt nicht. Fehlt der Schluessel, gilt automatik."),
    "_doku_mikrofon_automatik": (
        "false heisst: COMTUX wechselt das Mikrofon NIE von selbst. "
        "Gewaehlt wird allein im Einstellungen-Reiter oder per "
        "Sprachbefehl. Liefert das gewaehlte Mikrofon kein Signal, "
        "sagt COMTUX das und zeigt es im Fenster — umgeschaltet wird "
        "nicht. Warum das der Standard ist: am 24.10.2026 stand im "
        "Protokoll 'Mikrofon gewechselt auf papalook', obwohl in den "
        "Einstellungen das Studio 1824c stand und auch die "
        "PipeWire-Standardquelle unveraendert darauf zeigte. Heikos "
        "Satz dazu: 'Ich habe nichts umgestellt.' Ein Assistent, der "
        "sich unbemerkt ein anderes Mikrofon sucht, macht jede Messung "
        "wertlos und jede Fehlersuche doppelt so lang. true schaltet "
        "die alte Suche wieder ein: nach langer Stille misst COMTUX "
        "dann alle Eingaenge durch und wechselt zu dem, auf dem "
        "wirklich gesprochen wird."),
    "_doku_mikrofon_wie_kde": (
        "true heisst: COMTUX hoert auf der PipeWire-Standardquelle — "
        "also auf dem Mikrofon, das in den KDE-Systemeinstellungen "
        "unter Audio steht. Wer dort wechselt, wechselt COMTUX mit, "
        "ohne Neustart. COMTUX VERSTELLT die Standardquelle dabei nie "
        "(kein pactl set-default-source). Warum das der Standard ist: "
        "am 24.10.2026 stellte COMTUX beim Start die Quelle auf das "
        "papalook zurueck, obwohl in KDE das Studio 1824c stand. Heiko "
        "hatte das papalook heruntergedreht — im Fenster stand der eine "
        "Name, gehoert wurde das andere Geraet, und jede Aufnahme fiel "
        "mit RMS 0.0003 bis 0.009 durch min_aufnahme_rms. Gemessen "
        "wurde am selben Morgen auf dem 1824c RMS 0.0905 mit Spitze "
        "1.0000; am Mikrofon lag es also nicht. false nimmt wieder die "
        "feste Wahl aus audio_quelle beziehungsweise "
        "audio_device_name — die Option fuer Fortgeschrittene, etwa "
        "wenn COMTUX auf einem anderen Mikrofon hoeren soll als der "
        "Rest des Rechners. Diese Eintraege bleiben auch bei true "
        "STEHEN und dienen als Rueckfall, falls pactl keine Auskunft "
        "gibt."),
    # Waehrend Musik laeuft, nur noch Musikbefehle ausfuehren. Der
    # Liedtext kommt sonst als Befehlsstrom aus dem Mikrofon.
    "musik_modus": True,
    # Kalender ueber CalDAV (Nextcloud und alles andere, was CalDAV
    # spricht). Standardmaessig AUS: ohne Zugangsdaten gibt es nichts
    # abzurufen, und ein Befehl, der immer scheitert, nervt mehr als er
    # hilft.
    "kalender": {
        "aktiv":    False,
        "url":      "",
        "benutzer": "",
        "passwort": "",
        "kalender": "",
        "timeout":  10,
    },
}

# Auswahlmoeglichkeiten fuer den Settings-Tab (Desktop und Web).
WHISPER_MODELLE = [
    ("tiny",     "Tiny — sehr schnell, ungenau (~75 MB)"),
    ("base",     "Base — schnell (~145 MB)"),
    ("small",    "Small — ausgewogen (~480 MB)"),
    ("medium",   "Medium — genau, langsamer (~1,5 GB)"),
    ("large-v3", "Large v3 — am genauesten, braucht viel RAM (~3 GB)"),
]

SPRACH_OPTIONEN = [
    ("auto", "Automatisch — erkennt Deutsch und Englisch"),
    ("de",   "Nur Deutsch"),
    ("en",   "Nur Englisch"),
]

# Wird in __main__ befüllt — dann überall nutzbar.
APPCONFIG: dict = {}


# ── Der einzige Weg zur config.json ───────────────────────────────────────────
# Am 21.10.2026 um 18:27 schrumpfte Heikos config.json von 75 Schluesseln
# auf EINEN. Fuenf Faeden schrieben gleichzeitig, jeder mit seinem
# Teilstand; der letzte gewann. Verloren waren Mikrofonwahl, Sprache,
# Hotword, Wetterort, Sprechtempo und 18 Doku-Felder — wiederhergestellt
# wurde aus Git, zwei Tage alt.
#
# Sechs Stellen schrieben die Datei, jede auf eigene Faust: drei ueber
# denselben Zwischennamen ".tmp" (und zogen ihn sich gegenseitig weg),
# zwei ganz ohne Zwischenschritt — darunter load_or_create_config(), das
# eine beschaedigte Datei kommentarlos durch die Standardwerte ersetzte.
#
# Ab hier geht jeder Schreibvorgang durch diese eine Funktion.
_CONFIG_SPERRE = Lock()


def config_datei_schreiben(daten: dict, grund: str = "") -> bool:
    """Schreibt config.json atomar und unter Sperre. Einziger Weg dorthin.

    Drei Vorkehrungen, jede gegen einen Fehler, der wirklich passiert
    ist:

      1. SPERRE um Lesen und Schreiben. Ohne sie lasen fuenf Faeden
         dieselbe Datei, legten jeder SEINEN Schluessel hinein und
         schrieben zurueck — nachgemessen kamen von fuenf Werten zwei
         an, und alle fuenf meldeten Erfolg.

      2. EIGENER ZWISCHENNAME je Schreiber (Prozess- und Fadennummer).
         Mit einem gemeinsamen ".tmp" zog der erste die Datei weg, und
         die anderen meldeten "[Errno 2] Datei oder Verzeichnis nicht
         gefunden".

      3. SCHRUMPF-RIEGEL. Hat die bestehende Datei mehr als doppelt so
         viele Schluessel wie die neue, wird zuerst eine Sicherung
         angelegt und gewarnt. Ein Schreibvorgang, der 75 Schluessel
         auf einen reduziert, ist kein Speichern, sondern ein Fehler —
         dieser Riegel haette den 21.10. verhindert.
    """
    with _CONFIG_SPERRE:
        return _config_datei_schreiben_roh(daten, grund)


def _config_datei_schreiben_roh(daten: dict, grund: str = "") -> bool:
    """Der Schreibvorgang selbst. NUR unter _CONFIG_SPERRE aufrufen."""
    if not isinstance(daten, dict) or not daten:
        print(f"{R}  config.json NICHT geschrieben: nichts zu schreiben"
              f"{RST}", flush=True)
        return False

    # Schrumpf-Riegel: erst sichern, dann ueberschreiben.
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, encoding="utf-8") as f:
                vorher = json.load(f)
            if isinstance(vorher, dict) and len(vorher) > 2 * len(daten):
                from shutil import copy2
                sicherung = (f"{CONFIG_FILE}.vorher_"
                             f"{time.strftime('%Y-%m-%d_%H-%M-%S')}")
                copy2(CONFIG_FILE, sicherung)
                print(f"{Y}  config.json schrumpft von {len(vorher)} auf "
                      f"{len(daten)} Schluessel"
                      f"{f' ({grund})' if grund else ''} — Sicherung: "
                      f"{os.path.basename(sicherung)}{RST}", flush=True)
    except (json.JSONDecodeError, OSError):
        pass        # unlesbar: dann gibt es nichts zu vergleichen

    tmp = ""
    try:
        from _thread import get_ident
        tmp = f"{CONFIG_FILE}.tmp.{os.getpid()}.{get_ident()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(daten, f, indent=2, ensure_ascii=False)
        os.replace(tmp, CONFIG_FILE)
        return True
    except OSError as e:
        print(f"{Y}  config.json nicht schreibbar: {e}{RST}", flush=True)
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        return False


def load_or_create_config():
    """Lädt config.json oder erstellt sie mit Standardwerten."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                cfg = json.load(f)
            print(f"{G}  Config geladen: config.json  ✅{RST}")
            return cfg
        except Exception as e:
            # Die Datei ist da, aber unlesbar. Hier wurde sie bis zum
            # 21.10.2026 kommentarlos durch die Standardwerte ersetzt —
            # und damit war alles weg, was darin stand. Nach einem
            # abgebrochenen Schreibvorgang ist eine Datei aber nur halb
            # kaputt, nicht wertlos: sie wird zuerst beiseite gelegt.
            print(f"{Y}  Config-Fehler ({e}) — Defaults werden "
                  f"verwendet{RST}")
            try:
                from shutil import copy2
                kaputt = (f"{CONFIG_FILE}.unlesbar_"
                          f"{time.strftime('%Y-%m-%d_%H-%M-%S')}")
                copy2(CONFIG_FILE, kaputt)
                print(f"{Y}  Die unlesbare Fassung liegt als "
                      f"{os.path.basename(kaputt)} daneben{RST}", flush=True)
            except OSError:
                pass
    config_datei_schreiben(dict(DEFAULT_CONFIG), "erste Anlage")
    print(f"{G}  Config erstellt: config.json  ✅{RST}")
    return dict(DEFAULT_CONFIG)

# Der Listeneintrag fuer "nimm, was in KDE steht". Ein eigener Wert,
# weil None schon die Automatik ist und jeder echte Eintrag entweder
# eine Zahl oder ein "pw:"-Name.
KDE_WAHL = "kde"
KDE_WAHL_TEXT = "Wie in KDE eingestellt (Standard)"


def liste_audio_geraete():
    """Alle Eingabegeraete als [(index|None|KDE_WAHL, Anzeigename), ...].

    Ganz oben steht "wie in KDE", darunter die Automatik, darunter die
    einzelnen Geraete. Die Reihenfolge ist die Empfehlung: wer nichts
    weiter will, nimmt das Mikrofon, das der Rest des Rechners auch
    nimmt. Die feste Wahl bleibt fuer die Faelle darunter, in denen
    COMTUX bewusst auf einem ANDEREN Mikrofon hoeren soll.

    Faellt die Abfrage aus (kein PipeWire, kein ALSA), bleiben
    wenigstens diese beiden stehen — der Settings-Dialog soll nie wegen
    der Geraeteliste scheitern.
    """
    geraete = [(KDE_WAHL, KDE_WAHL_TEXT),
               (None, "Automatisch erkennen (empfohlen)")]

    # PipeWire-Quellen zuerst: hierueber ist JEDES angeschlossene
    # Mikrofon erreichbar — Webcam, USB-Mikrofon, Audio-Interface —
    # auch solche, die PortAudio nicht direkt oeffnen kann.
    for name, beschreibung in pipewire_quellen():
        geraete.append((f"pw:{name}", f"{beschreibung}"))

    try:
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) <= 0 or not geraet_ist_sicher(dev):
                continue
            name = dev.get("name", f"Geraet {idx}")
            with AUDIO_PRUEF_LOCK:
                geprueft = AUDIO_GEPRUEFT.get(idx)
            if geprueft is not None and not geprueft[0]:
                # Geprueft und durchgefallen: gar nicht erst anbieten.
                # Ein Geraet, das beim Oeffnen den Prozess mitnimmt,
                # darf nicht in einer Auswahlliste stehen.
                continue
            rate = (geprueft[1] if geprueft
                    else int(dev.get("default_samplerate") or 0))
            zusatz = f"  ({rate} Hz)" if rate else ""
            geraete.append((idx, f"ALSA: {name}{zusatz}"))
    except Exception as e:
        print(f"{Y}  Audio-Geraete nicht abfragbar: {e}{RST}")
    return geraete


EINWILLIGUNG_VERSION = 1
# VORLAEUFIG — Wortlaut entscheidet Heiko (Hauptauftrag 8, 12.11.2026)
EINWILLIGUNG_TEXT = (
    "COMTUX verarbeitet deine Stimme vollstaendig auf diesem Rechner. "
    "Es gibt keine Konten, keine Telemetrie und keine Cloud.\n"
    "Eine Ausnahme: Wetterbefehle fragen wttr.in nach dem Wetter fuer den "
    "eingestellten Ort. Dabei geht nur der Ortsname ins Netz. Abschaltbar in config.json.\n"
    "COMTUX ist freie Software unter der GPL-3.0-or-later und kommt ohne "
    "Gewaehrleistung (GPL, Abschnitte 15 und 16). Du nutzt es auf eigene Verantwortung.\n"
    "Einzelheiten: PRIVACY.md und LICENSE im Programmordner.")


def einwilligung_erteilt() -> bool:
    try:
        return int(APPCONFIG.get("einwilligung_version") or 0) >= EINWILLIGUNG_VERSION
    except (TypeError, ValueError):
        return False


def einwilligung_speichern() -> bool:
    APPCONFIG["einwilligung_version"] = EINWILLIGUNG_VERSION
    APPCONFIG["einwilligung_datum"] = datetime.now().isoformat(timespec="seconds")
    return config_zurueckschreiben({"einwilligung_version": EINWILLIGUNG_VERSION,
                                    "einwilligung_datum": APPCONFIG["einwilligung_datum"]})


def setup_sprechtempo(cfg, erzwingen=False):
    """Fragt das Sprechtempo ab und schreibt es nach config.json.

    Laeuft beim ersten Start (kein Eintrag vorhanden) oder mit --setup.
    Im Headless-Betrieb wird nichts gefragt — dort zaehlt die
    Umgebungsvariable COMTUX_SPRECHTEMPO.
    """
    if not erzwingen and cfg.get("sprechtempo"):
        return cfg["sprechtempo"]
    if not sys.stdin.isatty():
        return cfg.get("sprechtempo", "auto")

    reihenfolge = ["schnell", "normal", "langsam", "sehr_langsam", "auto"]
    print()
    # Hier stimmte die Breite, aber von Hand gesetzt bleibt sie nur so
    # lange richtig, bis jemand den Titel aendert.
    kasten(["COMTUX Einrichtung — Sprechtempo"], C)
    print(f"{W}  Wie sprechen Sie normalerweise?{RST}")
    print(f"{DIM}  COMTUX wartet danach genau so lange auf das naechste Wort,{RST}")
    print(f"{DIM}  wie Sie es brauchen — und regelt sich im Betrieb nach.{RST}\n")
    for i, key in enumerate(reihenfolge, 1):
        p = SPRECHTEMPO_PROFILE[key]
        print(f"   {G}{i}{RST}) {SPRECHTEMPO_TEXT[key]}")
        print(f"      {DIM}Wartezeit {p['start']:.2f}s "
              f"(regelt zwischen {p['min']:.2f}s und {p['max']:.2f}s){RST}")
    print()

    wahl = cfg.get("sprechtempo", "auto")
    try:
        eingabe = input(f"  Auswahl [1-{len(reihenfolge)}, Enter = Automatisch]: ").strip()
        if eingabe:
            idx = int(eingabe) - 1
            if 0 <= idx < len(reihenfolge):
                wahl = reihenfolge[idx]
            else:
                print(f"{Y}  Ungueltig — Automatisch wird verwendet.{RST}")
                wahl = "auto"
        else:
            wahl = "auto"
    except (ValueError, EOFError, KeyboardInterrupt):
        print(f"\n{Y}  Abgebrochen — Automatisch wird verwendet.{RST}")
        wahl = "auto"

    cfg["sprechtempo"] = wahl
    try:
        config_datei_schreiben(dict(cfg), "Sprechtempo")
        print(f"{G}  Gespeichert: sprechtempo = {wahl}  ✅{RST}")
        print(f"{DIM}  Spaeter aenderbar im GUI oder mit: "
              f"python comtux_kern.py --setup{RST}\n")
    except Exception as e:
        print(f"{R}  Konnte config.json nicht schreiben: {e}{RST}")
    return wahl


# Feinjustierung, die aus config.json uebernommen wird. Ohne diese
# Liste stehen die Werte zwar in CONFIG, lassen sich aber nirgends
# aendern — config.json fuellt APPCONFIG, und das ist ein anderer
# Topf. Genau daran waren "vad_speech_thresh" und die anderen
# Schwellen bisher nicht einstellbar, obwohl der Kommentar es
# behauptet hat.
TUNING_SCHLUESSEL = (
    "whisper_model", "compute_type", "beam_size", "cpu_threads",
    "temperature_fallback", "confidence_min", "min_text_length",
    "silence_threshold", "vad_speech_thresh", "min_aufnahme_rms",
    "rms_faktor", "rms_untergrenze",
    "audio_player", "record_seconds", "cooldown_seconds",
    # Seit V3.10.50: Latenz des Weckworts und die direkte Bestaetigung.
    "pipewire_vad", "pipewire_vad_schwelle", "vad_stille_kurz_s",
    "hotword_fenster_s", "hotword_modell",
    "tts_vorlauf_kurz_ms", "bestaetigung_direkt_s",
)


def uebernimm_tuning(cfg: dict) -> list:
    """Holt die Feinjustierung aus config.json nach CONFIG."""
    uebernommen = []
    for schluessel in TUNING_SCHLUESSEL:
        if schluessel not in cfg:
            continue
        wert, standard = cfg[schluessel], CONFIG.get(schluessel)
        # Nur uebernehmen, was zum erwarteten Typ passt — ein Tippfehler
        # in config.json darf die Erkennung nicht lahmlegen.
        if standard is not None and not isinstance(wert, type(standard)):
            print(f"{Y}  config.json: {schluessel}={wert!r} passt nicht "
                  f"(erwartet {type(standard).__name__}) — ignoriert{RST}",
                  flush=True)
            continue
        if CONFIG.get(schluessel) != wert:
            CONFIG[schluessel] = wert
            uebernommen.append(f"{schluessel}={wert}")
    return uebernommen


def ergaenze_tuning_in_config(cfg: dict) -> bool:
    """Schreibt fehlende Feinjustierung einmalig nach config.json.

    Damit stehen die Schrauben sichtbar in der Datei, statt nur im
    Quelltext — wer sie verstellen will, findet sie dort.
    """
    fehlend = {k: CONFIG[k] for k in TUNING_SCHLUESSEL
               if k not in cfg and k in CONFIG}
    if not fehlend:
        return False
    cfg.update(fehlend)
    try:
        if not config_datei_schreiben(dict(cfg), "fehlende Schluessel"):
            return False
        print(f"{C}  config.json um {len(fehlend)} Einstellungen "
              f"ergaenzt{RST}", flush=True)
        return True
    except Exception as e:
        print(f"{Y}  config.json nicht ergaenzbar: {e}{RST}", flush=True)
        return False


def ergaenze_kalender_in_config(cfg: dict) -> bool:
    """Schreibt den Abschnitt "kalender" einmalig nach config.json.

    Dieselbe Begruendung wie bei ergaenze_tuning_in_config(): die
    Schrauben sollen in der Datei stehen, nicht nur im Quelltext. Ohne
    den Abschnitt wuesste niemand, wie der Kalender einzurichten ist —
    load_or_create_config() ergaenzt fehlende Schluessel naemlich NICHT,
    es gibt config.json unveraendert zurueck.

    Die Doku-Zeilen stehen mit im Abschnitt. Sie kosten ein paar Zeilen
    und ersparen das Nachsehen im Quelltext — so wie beim Wetter.
    """
    if "kalender" in cfg and isinstance(cfg.get("kalender"), dict) \
            and "_doku_passwort" in cfg["kalender"]:
        return False

    vorhanden = cfg.get("kalender") if isinstance(cfg.get("kalender"),
                                                  dict) else {}
    abschnitt = dict(DEFAULT_CONFIG["kalender"])
    abschnitt.update(vorhanden)      # nichts ueberschreiben, was da ist
    abschnitt.update({
        "_doku_aktiv": (
            "false schaltet die Kalenderbefehle ab. Dann fragt COMTUX "
            "nichts beim Server und antwortet, dass der Kalender aus ist."),
        "_doku_url": (
            "CalDAV-Adresse. Bei Nextcloud: "
            "https://<server>/remote.php/dav  — die Benutzer- und "
            "Kalenderpfade findet caldav von dort aus selbst."),
        "_doku_benutzer": "Anmeldename auf dem Server.",
        "_doku_passwort": (
            "BESSER NICHT HIER. Ein Nextcloud-Token in config.json liegt "
            "im Projektordner und landet leicht in einem Backup oder "
            "Repository; beide Oberflaechen schreiben diese Datei. "
            "COMTUX sucht das Passwort in dieser Reihenfolge: "
            "1. Umgebungsvariable COMTUX_CALDAV_PASSWORT, "
            "2. Datei ~/.config/comtux/caldav-token (chmod 600), "
            "3. dieses Feld. Empfohlen ist Weg 2 mit einem App-Token "
            "aus Nextcloud (Einstellungen > Sicherheit > App-Passwort), "
            "nicht dem Kontopasswort — ein App-Token laesst sich einzeln "
            "widerrufen."),
        "_doku_kalender": (
            "Nur einen bestimmten Kalender lesen: Teil des Namens "
            "genuegt. Leer bedeutet alle."),
        "_doku_timeout": (
            "Sekunden, die COMTUX auf den Server wartet. Der Mensch hat "
            "gerade gesprochen — mehr als zehn fuehlt sich wie ein "
            "Fehler an."),
    })
    cfg["kalender"] = abschnitt
    try:
        if not config_datei_schreiben(dict(cfg), "fehlende Schluessel"):
            return False
        print(f"{C}  config.json um den Abschnitt 'kalender' "
              f"ergaenzt{RST}", flush=True)
        return True
    except Exception as e:
        print(f"{Y}  config.json nicht ergaenzbar: {e}{RST}", flush=True)
        return False


def apply_app_config(cfg):
    """Aktualisiert COMMANDS + PROC_CHECK mit App-Einstellungen aus config.json."""
    _uebernommen = uebernimm_tuning(cfg)
    if _uebernommen:
        print(f"{C}  Feinjustierung aus config.json: "
              f"{', '.join(_uebernommen)}{RST}", flush=True)
    ergaenze_tuning_in_config(cfg)
    ergaenze_kalender_in_config(cfg)
    apps = cfg.get("apps", {})
    mapping = [
        ("browser",      "firefox &",  "firefox"),
        ("dateimanager", "dolphin &",  "dolphin"),
        ("terminal",     "konsole &",  "konsole"),
    ]
    for key, old_cmd, old_proc in mapping:
        new_app = apps.get(key)
        if new_app and new_app != old_proc:
            new_cmd = f"{new_app} &"
            if old_cmd in COMMANDS:
                COMMANDS[new_cmd] = COMMANDS.pop(old_cmd)
            if old_cmd in PROC_CHECK:
                PROC_CHECK[new_cmd] = new_app
                del PROC_CHECK[old_cmd]
    editor = apps.get("editor", "gedit")
    if editor and f"{editor} &" not in COMMANDS:
        COMMANDS[f"{editor} &"] = [editor, "editor starten", "editor oeffnen"]
        PROC_CHECK[f"{editor} &"] = editor

LOGO_URL_MAIN  = "https://tuxhs.de/wp-content/uploads/2026/02/cropped-TUXPLAYER-LOGO-TUXHS-mit-50-DPI-1.png"
LOGO_CACHE_DIR = os.path.expanduser("~/.local/share/comtux/")
LOGO_MAIN_FILE = os.path.join(LOGO_CACHE_DIR, "logo_main.png")

R, G, Y, C, W, RST = "\033[1;31m", "\033[1;32m", "\033[1;33m", "\033[1;36m", "\033[1;37m", "\033[0m"
DIM = "\033[2m"

VERSION_FILE = os.path.join(LOGO_CACHE_DIR, "version.json")

# Aktives Mikrofon — wird einmalig beim Start per Auto-Detection gesetzt
ACTIVE_AUDIO_DEVICE: int | None = None   # sounddevice Index (None = default)
ACTIVE_AUDIO_DEVICE_NAME: str   = "auto"
AUDIO_BACKEND: str              = "sounddevice"  # "sounddevice" oder "arecord"
ACTIVE_ALSA_DEVICE: str         = ""             # ALSA-Name fuer arecord-Backend

# Grund des letzten gescheiterten Aufnahmeversuchs. Die Aufnahmewege
# melden ihn hier, statt ihn selbst zu drucken: sonst steht bei einem
# belegten Geraet dieselbe Zeile sekuendlich im Protokoll (im Betrieb am
# 13.10.2026 ueber 60 Mal), und der Zaehler, der den Mikrofonwechsel
# ausloest, haette keine Stelle zum Zaehlen.
AUFNAHME_FEHLER_GRUND: str      = ""

# Sprache, die Whisper zuletzt erkannt hat ("de", "en", ...). Steht bei
# "sprache": "auto" in der Kopfzeile, damit man sieht, was COMTUX gerade
# versteht — und nicht bloss, was eingestellt ist.
LETZTE_SPRACHE: str = ""


# Kanal, den die Automatik gefunden hat. 0 = noch nicht gesucht. Dieser
# Wert gilt SOFORT und ueberlebt kein Speichern — er muss auch nicht:
# gefunden wird er bei jedem Start neu. Ein Benutzer soll nie etwas
# einstellen muessen, damit sein Mikrofon gehoert wird.
ACTIVE_KANAL: int = 0


def aktiver_kanal() -> int:
    """Der Kanal, auf dem wirklich aufgenommen wird.

    Rangfolge, und sie ist bewusst so herum:

      1. ACTIVE_KANAL — nur gesetzt, NACHDEM der eingestellte Kanal
         nachweislich nichts geliefert hat. Taub bleiben ist keine
         Option, auch nicht aus Respekt vor einer Einstellung.
      2. audio_kanal() aus config.json — was gespeichert wurde, gilt.
      3. Kanal 1.

    Gespeichert wird dabei nichts: config.json bleibt unberuehrt, und
    beim naechsten Start gilt wieder die Wahl des Benutzers. Was er
    gespeichert hat, ueberschreibt COMTUX nie von selbst.
    """
    return ACTIVE_KANAL if ACTIVE_KANAL else audio_kanal()


def geraetename_kuerzen(anzeige: str) -> str:
    """Aus einem Listeneintrag den Geraetenamen holen.

    "ALSA: Studio 1824c: USB Audio (hw:4,0)  (44100 Hz)" -> "Studio 1824c"
    "papalook AF 925: USB Audio (hw:1,0)"               -> "papalook AF 925"

    Gebraucht wird das, weil die Auswahl im Fenster als Anzeigetext
    vorliegt, der Abgleich aber gegen PipeWire-Quellnamen laeuft
    ("alsa_input.usb-PreSonus_Studio_1824c_..."). Der Modellname ist das
    einzige Stueck, das in beiden vorkommt — und anders als eine
    Kartennummer wandert er nicht.
    """
    text = (anzeige or "").strip()
    for vorsatz in ("ALSA: ", "PipeWire: ", "PW: "):
        if text.startswith(vorsatz):
            text = text[len(vorsatz):]
            break
    text = text.split(":")[0]          # alles vor "…: USB Audio"
    text = re.sub(r"\s*\([^)]*\)\s*$", "", text)
    return text.strip()


def audio_kanal() -> int:
    """Welcher Eingang des eingestellten Interfaces benutzt wird (1-basiert).

    Ein Mehrkanal-Interface meldet sich als EIN Geraet. Das PreSonus
    Studio 1824c etwa erscheint als "pro-input-0" mit 18 Kanaelen — das
    ist nicht Kanal 1, sondern das ganze Geraet. Wer davon einen Kanal
    anfordert, bekommt den ERSTEN. Steckt das Mikrofon auf Kanal 4,
    nimmt COMTUX damit einen leeren Eingang auf und misst Pegel
    0.00000, obwohl alles richtig angeschlossen ist. Genau so war es am
    13.10.2026 mit einem Shure SM7B auf Kanal 4.

    Gilt nur fuer das eingestellte Hauptgeraet (sox_alsa_geraet bzw.
    audio_device). Beim Durchmessen anderer Mikrofone bleibt es beim
    Standard, denn deren Kanalbelegung ist eine andere.
    """
    try:
        k = int(APPCONFIG.get("audio_kanal", 1))
    except (TypeError, ValueError):
        return 1
    return k if 1 <= k <= 64 else 1

# Leeres Ergebnis = der Aufnahmeweg hat GAR NICHT aufgenommen. Stille
# dagegen kommt als Nullen in voller Laenge zurueck. Der Unterschied
# entscheidet, ob COMTUX weiterhoert oder das Mikrofon wechselt.
AUFNAHME_FEHLGESCHLAGEN = np.zeros(0, dtype=np.float32)

def _record_arecord(alsa_device: str, duration: int, samplerate: int = 16000) -> np.ndarray:
    """Aufnahme via arecord-Subprocess — umgeht PortAudio, funktioniert mit jedem ALSA-Geraet."""
    global AUFNAHME_FEHLER_GRUND
    import subprocess
    n_bytes = int(duration * samplerate) * 2  # S16_LE = 2 Bytes/Sample
    try:
        proc = subprocess.run(
            ["arecord", "-D", alsa_device, "-f", "S16_LE",
             "-r", str(samplerate), "-c", "1", "-d", str(duration), "-q"],
            capture_output=True, timeout=duration + 5
        )
        raw = proc.stdout[:n_bytes]
        if proc.returncode != 0 and not raw:
            # Geraet belegt, abgezogen oder aus: kein Ton, sondern gar
            # keine Aufnahme. Der Loop macht daraus einen Mikrofonwechsel.
            melde = (proc.stderr or b"").decode("utf-8", "replace").strip()
            AUFNAHME_FEHLER_GRUND = (melde.splitlines()[0][:90] if melde
                                     else "arecord ohne Grund gescheitert")
            return AUFNAHME_FEHLGESCHLAGEN
        if len(raw) < n_bytes // 2:
            return np.zeros(int(duration * samplerate), dtype=np.float32)
        return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    except Exception as e:
        AUFNAHME_FEHLER_GRUND = f"arecord: {e}"
        return AUFNAHME_FEHLGESCHLAGEN

def _record_sox(alsa_geraet: str, duration: float,
                samplerate: int = 16000) -> np.ndarray:
    """Aufnahme ueber SoX (rec) als Rohdaten-Pipe.

    Dritter Aufnahmeweg neben sounddevice und arecord. SoX bringt zwei
    Dinge mit, die hier zaehlen: es rechnet selbst auf die 16 kHz Mono
    um, die Whisper erwartet (auch von Interfaces, die nur 48 kHz und
    24 Bit koennen), und es kann mit "silence" selbst erkennen, wann
    gesprochen wurde — das Frame-VAD im Loop faellt dann weg.

    "-t raw" statt einer WAV-Datei: die Rohdaten kommen direkt aus der
    Pipe, ohne Umweg ueber die Platte und ohne WAV-Kopf, der bei einer
    abgebrochenen Aufnahme ohnehin eine falsche Laenge traegt.

    Einstellbar in config.json: "sox_vad" (an/aus), "sox_vad_stille_s"
    (wie lange Stille das Ende bedeutet) und "sox_vad_schwelle_prozent".
    """
    befehl = ["sox", "-q"] if alsa_geraet else ["rec", "-q"]
    if alsa_geraet:
        # "sox -t alsa <geraet>" — bei "rec -t alsa <geraet>" gilt das als
        # AUSGABE-Format und rec nimmt stillschweigend das Standardgeraet.
        # 48000/24 Bit als Eingang, weil manche Interfaces kein 16 Bit
        # koennen; SoX rechnet auf das Ausgabeformat unten um.
        befehl += ["-r", "48000", "-b", "24", "-t", "alsa", alsa_geraet]
    # Ausgabeformat: genau das, was Whisper braucht.
    befehl += ["-t", "raw", "-r", str(samplerate), "-c", "1", "-b", "16",
               "-e", "signed-integer", "-"]
    # remix muss VOR trim und silence stehen: beide sollen auf dem
    # fertigen Monosignal arbeiten, nicht auf 18 Rohkanaelen.
    _kanal = aktiver_kanal()
    if _kanal > 1:
        befehl += ["remix", str(_kanal)]
    befehl += ["trim", "0", str(duration)]

    _vad = bool(APPCONFIG.get("sox_vad", False))
    if _vad:
        # silence 1 0.1 <schwelle> 1 <stille> <schwelle>:
        # vorne wird gewartet, bis es laut wird, hinten abgebrochen,
        # sobald es die angegebene Zeit lang wieder still ist.
        _still = str(APPCONFIG.get("sox_vad_stille_s", 1.0))
        _schwelle = str(APPCONFIG.get("sox_vad_schwelle_prozent", "1%"))
        befehl += ["silence", "1", "0.1", _schwelle, "1", _still, _schwelle]

    global AUFNAHME_FEHLER_GRUND
    leer = np.zeros(int(duration * samplerate), dtype=np.float32)
    try:
        proc = subprocess.run(befehl, capture_output=True,
                              timeout=duration + 15)
        roh = proc.stdout
        if proc.returncode != 0 and not roh:
            melde = (proc.stderr or b"").decode("utf-8", "replace").strip()
            AUFNAHME_FEHLER_GRUND = (melde.splitlines()[0][:90] if melde
                                     else "SoX ohne Grund gescheitert")
            # Gemeldet wird im Loop, nicht hier — siehe
            # AUFNAHME_FEHLER_GRUND. "Device or resource busy" stand
            # sonst sekuendlich im Protokoll, und COMTUX hoerte weiter
            # einem Geraet zu, das gar nichts liefert.
            return AUFNAHME_FEHLGESCHLAGEN
        # Ungerade Byte-Zahl kaeme bei einer abgebrochenen Aufnahme vor
        # und wuerde frombuffer zum Stolpern bringen.
        if len(roh) % 2:
            roh = roh[:-1]
        if len(roh) < 2:
            return leer
        return np.frombuffer(roh, dtype=np.int16).astype(np.float32) / 32768.0
    except subprocess.TimeoutExpired:
        AUFNAHME_FEHLER_GRUND = "SoX-Aufnahme hat zu lange gebraucht"
        return AUFNAHME_FEHLGESCHLAGEN
    except Exception as e:
        AUFNAHME_FEHLER_GRUND = f"SoX nicht ausfuehrbar: {e}"
        return AUFNAHME_FEHLGESCHLAGEN


# ══════════════════════════════════════════════════════════════════════
# MIKROFONE ÜBER PIPEWIRE — damit JEDES Geraet nutzbar ist
# ══════════════════════════════════════════════════════════════════════
# PortAudio kann manche Geraete gar nicht oeffnen: die "Pro"-Knoten
# eines PreSonus Studio 1824c etwa bringen es zum Absturz. Ueber
# PipeWire sind dieselben Geraete problemlos erreichbar — man nimmt
# dann durch den Knoten "pipewire" auf und stellt dort ein, WELCHE
# Quelle das ist.
#
# Der zweite, wichtigere Grund: die Standard-Quelle dieses Systems war
# "...pro-output-0.monitor" — der Mitschnitt der Lautsprecher. COMTUX
# hat damit nicht das Mikrofon gehoert, sondern alles, was gerade
# lief. Darum klang "Spracherkennung haengt, wenn YouTube laeuft" nach
# einem Geraetekonflikt: in Wahrheit wurde YouTube transkribiert.
# Monitore werden deshalb nie als Mikrofon angeboten.

def pipewire_quellen(mit_monitoren: bool = False) -> list:
    """Echte Aufnahmequellen von PipeWire/PulseAudio.

    Liefert [(name, beschreibung), ...]. Monitore (Mitschnitt der
    Ausgabe) bleiben aussen vor — sie sind kein Mikrofon.
    """
    from shutil import which
    if which("pactl") is None:
        return []
    try:
        roh = subprocess.run(["pactl", "list", "sources"],
                             capture_output=True, text=True,
                             timeout=10).stdout
    except Exception:
        return []
    quellen, name, beschreibung = [], None, None
    for zeile in roh.splitlines():
        s = zeile.strip()
        if s.startswith("Name:"):
            name = s.split(":", 1)[1].strip()
        elif s.startswith(("Description:", "Beschreibung:")):
            beschreibung = s.split(":", 1)[1].strip()
            if name:
                ist_monitor = name.endswith(".monitor")
                if mit_monitoren or not ist_monitor:
                    quellen.append((name, beschreibung or name))
            name = beschreibung = None
    return quellen


def pipewire_standardquelle() -> str:
    """Die aktuell eingestellte Aufnahmequelle von PipeWire."""
    from shutil import which
    if which("pactl") is None:
        return ""
    try:
        return subprocess.run(["pactl", "get-default-source"],
                              capture_output=True, text=True,
                              timeout=5).stdout.strip()
    except Exception:
        return ""


def setze_pipewire_quelle(name: str) -> bool:
    """Stellt die Aufnahmequelle von PipeWire um."""
    try:
        r = subprocess.run(["pactl", "set-default-source", name],
                           capture_output=True, timeout=10)
        return r.returncode == 0
    except Exception:
        return False


def pipewire_geraet_index() -> int:
    """Der PortAudio-Index des Knotens "pipewire" (sonst "default")."""
    try:
        for d in sd.query_devices():
            if (d.get("max_input_channels", 0) > 0
                    and d.get("name", "").strip().lower() == "pipewire"):
                return d["index"]
        for d in sd.query_devices():
            if (d.get("max_input_channels", 0) > 0
                    and d.get("name", "").strip().lower() == "default"):
                return d["index"]
    except Exception:
        pass
    return None


# Ergebnis der Geraete-Pruefung: {index: (nutzbar, Abtastrate)}
AUDIO_GEPRUEFT = {}
AUDIO_PRUEF_LOCK = Lock()

_PRUEF_CODE = (
    "import sys, sounddevice as sd\n"
    "i = int(sys.argv[1]); w = int(sys.argv[2])\n"
    "d = sd.query_devices(i)\n"
    "raten = [w, int(d['default_samplerate'] or 48000), 48000, 44100]\n"
    "for r in raten:\n"
    "    try:\n"
    "        s = sd.InputStream(samplerate=r, channels=1, dtype='float32',\n"
    "                           device=i, blocksize=int(0.1 * r))\n"
    "        s.start(); s.read(int(0.05 * r)); s.stop(); s.close()\n"
    "        print(r); sys.exit(0)\n"
    "    except Exception:\n"
    "        pass\n"
    "sys.exit(1)\n"
)


def geraet_pruefen_isoliert(idx: int, wunsch: int = 16000,
                            timeout: float = 8.0) -> tuple:
    """Probiert ein Eingabegeraet in einem EIGENEN Prozess aus.

    Gibt (nutzbar, Abtastrate) zurueck.

    Der Grund fuer den eigenen Prozess: manche Knoten bringen PortAudio
    nicht zu einem Fehler, sondern zum Absturz. Auf dieser Maschine
    gemessen — "upmix" und "vdownmix" enden mit Speicherzugriffsfehler,
    das PreSonus "Studio 1824c Pro" mit SIGABRT. Kein try/except hilft
    dagegen, der Absturz passiert in C und nimmt den ganzen Prozess mit.
    Genau so ist COMTUX beim Durchprobieren der Geraete gestorben.

    Stuerzt der Kindprozess ab, stirbt nur er — COMTUX laeuft weiter und
    weiss, dass dieses Geraet nichts taugt.
    """
    with AUDIO_PRUEF_LOCK:
        if idx in AUDIO_GEPRUEFT:
            return AUDIO_GEPRUEFT[idx]
    ergebnis = (False, 0)
    try:
        r = subprocess.run([sys.executable, "-c", _PRUEF_CODE,
                            str(idx), str(wunsch)],
                           capture_output=True, timeout=timeout)
        aus = r.stdout.decode("utf-8", "replace").strip()
        if r.returncode == 0 and aus.isdigit():
            ergebnis = (True, int(aus))
    except Exception:
        pass
    with AUDIO_PRUEF_LOCK:
        AUDIO_GEPRUEFT[idx] = ergebnis
    return ergebnis


def audio_geraete_pruefen(wunsch: int = 16000) -> dict:
    """Prueft alle Eingabegeraete — eines nach dem anderen, isoliert.

    Laeuft beim Start in einem Hintergrund-Thread, damit der
    Einstellungen-Tab nur Geraete anbietet, die wirklich aufnehmen.
    """
    try:
        geraete = [d for d in sd.query_devices()
                   if d.get("max_input_channels", 0) > 0]
    except Exception:
        return {}
    for d in geraete:
        if not geraet_ist_sicher(d):
            with AUDIO_PRUEF_LOCK:
                AUDIO_GEPRUEFT[d["index"]] = (False, 0)
            continue
        geraet_pruefen_isoliert(d["index"], wunsch)
    nutzbar = sum(1 for v in AUDIO_GEPRUEFT.values() if v[0])
    print(f"{G}  Mikrofone geprueft: {nutzbar} von "
          f"{len(AUDIO_GEPRUEFT)} nutzbar{RST}", flush=True)
    return dict(AUDIO_GEPRUEFT)


_PRUEF_FADEN = [None]


def geraete_pruefen_im_hintergrund(wunsch: int = 16000):
    """Startet die Geraetepruefung nebenher und kehrt sofort zurueck.

    WARUM (24.10.2026): "'Mikrofone geprueft: 11 von 30 nutzbar' kostet
    8 s." Die Zahl stimmt. Auf diesem Rechner gibt es dreissig
    Eingabegeraete, und fuer jedes wird ein EIGENER Python-Prozess
    gestartet. Der eigene Prozess ist nicht uebertrieben, sondern
    noetig: PortAudio stuerzt bei manchen Knoten ab und nimmt den
    ganzen Prozess mit — gemessen am 13.10.2026 enden "upmix" und
    "vdownmix" mit Speicherzugriffsfehler, das Studio 1824c Pro mit
    SIGABRT, und kein try/except hilft dagegen. Dreissig Prozessstarts
    sind der Preis dafuer, dass COMTUX das Durchprobieren ueberlebt.

    Falsch war nur, WANN er bezahlt wird. Der Docstring von
    audio_geraete_pruefen() behauptet seit jeher "Laeuft beim Start in
    einem Hintergrund-Thread" — sie lief aber synchron mitten im
    Startweg. Der Kommentar beschrieb eine Absicht, nicht den Code.

    WESHALB das gefahrlos geht: AUDIO_GEPRUEFT wird an genau einer
    Stelle gelesen, naemlich von liste_audio_geraete() fuer das
    Aufklappmenue im Einstellungen-Reiter. Der Aufnahmeweg fragt es
    nie — und mit "Mikrofon wie KDE" erst recht nicht, denn der nimmt
    ueber pw-record auf und kennt keine PortAudio-Nummern. Der Reiter
    ist beim Start nicht offen; bis jemand ihn aufklappt, ist die
    Pruefung durch.

    Laeuft schon eine, wird KEINE zweite gestartet: COMTUX 4 kann den
    Loop anhalten und neu starten, und zwei Faeden am selben
    AUDIO_GEPRUEFT waeren sinnlos.
    """
    faden = _PRUEF_FADEN[0]
    if faden is not None and faden.is_alive():
        return faden
    faden = Thread(target=audio_geraete_pruefen, args=(wunsch,),
                   daemon=True, name="geraetepruefung")
    _PRUEF_FADEN[0] = faden
    faden.start()
    return faden


def interface_regler_setzen() -> list:
    """Stellt die Hardware-Regler des Interfaces, bevor COMTUX zuhoert.

    Anlass (14.10.2026): "die Umstellung muss festgeschrieben werden."
    Dreimal an einem Tag stand das PreSonus Studio 1824c wieder auf
    Taktquelle ADAT, und dreimal kamen alle 18 Kanaele bitgenau als
    Null an — Mikrofon an, Regler mittig, Phantom an, und trotzdem
    Stille.

    Es war kein Gehaeusefehler und kein Zufall. In
    /var/lib/alsa/asound.state stand

        name 'PreSonus Clock Selector Clock Source'
        value ADAT

    und alsa-restore.service schreibt diese Datei bei jedem Auftauchen
    der Karte zurueck — beim Hochfahren wie beim Umstecken. Das System
    stellte ADAT also zuverlaessig wieder her.

    Dagegen hilft nur, es jedes Mal zu richten. Gesetzt wird ueber den
    KARTENNAMEN, nicht ueber die Nummer: die wandert beim Umstecken
    (am 14.10. von 4 auf 3), der Name bleibt. Und ueber den
    REGLERNAMEN, nicht ueber numid: die Nummern haengen am Treiber.

    Was gesetzt wird, steht in config.json unter "audio_hardware" —
    hier ist nichts auf ein bestimmtes Geraet festgenagelt. Fehlt die
    Karte, passiert nichts; das ist kein Fehler, sondern der Normalfall
    auf einem anderen Rechner.

    Rueckgabe: die Regler, die wirklich geaendert wurden.
    """
    einst = APPCONFIG.get("audio_hardware") or {}
    if not einst.get("aktiv", True):
        return []
    regler = einst.get("regler") or []
    if not regler:
        return []

    vorhandene = set()
    try:
        with open("/proc/asound/cards", encoding="utf-8") as f:
            for zeile in f:
                t = re.match(r"\s*\d+\s+\[(\S+)\s*\]", zeile)
                if t:
                    vorhandene.add(t.group(1))
    except Exception:
        return []

    geaendert = []
    for eintrag in regler:
        karte = str(eintrag.get("karte") or "").strip()
        name  = str(eintrag.get("name") or "").strip()
        wert  = str(eintrag.get("wert") or "").strip()
        if not (karte and name and wert) or karte not in vorhandene:
            continue
        try:
            jetzt = subprocess.run(
                ["amixer", "-c", karte, "cget", f"name={name}"],
                capture_output=True, text=True, timeout=5)
            if jetzt.returncode != 0:
                continue
            # "  : values=2"  bzw.  "  : values=on"
            ist = ""
            for zeile in jetzt.stdout.splitlines():
                if ": values=" in zeile:
                    ist = zeile.split("=", 1)[1].strip()
            # Bei Auswahlreglern steht in values die Nummer, im Text
            # daneben der Name — beides vergleichen.
            klartext = ""
            for zeile in jetzt.stdout.splitlines():
                t = re.match(r"\s*; Item #(\d+) '(.+)'", zeile)
                if t and t.group(1) == ist:
                    klartext = t.group(2)
            if wert.lower() in (ist.lower(), klartext.lower()):
                continue                      # steht schon richtig
            gesetzt = subprocess.run(
                ["amixer", "-c", karte, "cset", f"name={name}", wert],
                capture_output=True, text=True, timeout=5)
            if gesetzt.returncode == 0:
                geaendert.append((karte, name, klartext or ist, wert))
        except Exception:
            continue

    for karte, name, vorher, nachher in geaendert:
        kurz = name.replace(" Switch", "").replace(" Source", "")
        print(f"{G}  Interface {karte}: {kurz} auf '{nachher}' gesetzt "
              f"(stand auf '{vorher}'){RST}", flush=True)
        grund = next((str(e.get("warum") or "") for e in regler
                      if e.get("karte") == karte and e.get("name") == name),
                     "")
        if grund:
            print(f"{DIM}    {grund}{RST}", flush=True)
    return geaendert


# Pfad zum Update-Fenster. Es liegt neben COMTUX und laeuft in einem
# EIGENEN Prozess — siehe den Dateikopf von comtux_update.py.
UPDATE_MODUL = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "comtux_update.py")


def _system_python() -> str:
    """Der Python, unter dem PyQt6 wirklich liegt.

    COMTUX laeuft im venv (../venv neben dem Projektordner). Dort
    ist PyQt6 nicht installiert, im System-Python dagegen schon. Mit
    sys.executable gestartet, kaeme das Fenster also nie hoch — mit der
    Meldung "No module named 'PyQt6'", die niemand mit dem venv in
    Verbindung bringt.
    """
    for pfad in ("/usr/bin/python3", "/usr/bin/python"):
        if os.path.exists(pfad):
            return pfad
    return sys.executable


# Zuletzt bekannter Paketstand fuer die Anzeige: (ampel, text).
# Gefuellt von paketstand_pruefen(), das im Hintergrund laeuft — die
# Abfrage redet mit Spiegelservern und darf den Start nicht aufhalten.
PAKETSTAND = {"ampel": "", "text": "noch nicht geprueft"}

PAKET_PUNKT = {"gruen": "●", "gelb": "●", "rot": "●"}


def paketstand_text() -> str:
    """Eine Zeile fuer Menue und Protokoll."""
    a = PAKETSTAND.get("ampel") or ""
    punkt = PAKET_PUNKT.get(a, "○")
    return f"{punkt} Systemaktualisierung — {PAKETSTAND.get('text', '')}"


def paketstand_pruefen(gui=None, sprechen: bool = False) -> None:
    """Fragt den Paketstand ab — im Hintergrund, ohne Fenster.

    Laeuft ueber "comtux_update.py --ampel". Das benutzt checkupdates
    und braucht darum keine Administratorrechte; es kann das System
    auch nicht in einen halben Stand bringen.

    Startet immer einen eigenen Faden: die Abfrage dauert je nach
    Spiegelserver etliche Sekunden, und weder der Start noch der
    Erkennungs-Loop duerfen darauf warten.
    """
    def _laeuft():
        if not os.path.exists(UPDATE_MODUL):
            return
        try:
            r = subprocess.run([_system_python(), UPDATE_MODUL, "--ampel"],
                               capture_output=True, text=True, timeout=240)
            zeile = (r.stdout or "").strip().splitlines()
            if not zeile:
                return
            teile = zeile[-1].split("\t", 1)
            PAKETSTAND["ampel"] = teile[0].strip()
            PAKETSTAND["text"] = (teile[1].strip() if len(teile) > 1
                                  else teile[0].strip())
        except (subprocess.TimeoutExpired, OSError):
            return
        print(f"{DIM}  {paketstand_text()}{RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.add_log, paketstand_text())
        if sprechen and PAKETSTAND["ampel"] in ("gelb", "rot"):
            ansage(PAKETSTAND["text"] + ".", gui)

    Thread(target=_laeuft, name="comtux-paketstand", daemon=True).start()


# Laeuft gerade eine Ja/Nein-Frage aus dem Update-Fenster? Dann steht
# hier der Prozess, dem die Antwort gehoert. Siehe update_antwort().
UPDATE_FRAGE = {"lauf": None, "satz": ""}


def update_antwort(text: str, gui=None) -> bool:
    """Beantwortet eine offene Frage des Update-Fensters per Sprache.

    True heisst: der Satz war die Antwort und ist damit erledigt.

    Steht ganz vorn in execute_command(), noch vor dem Musik-Modus: ein
    "ja" ist sonst nirgends ein Befehl und faellt durch jeden Filter.
    """
    lauf = UPDATE_FRAGE.get("lauf")
    if lauf is None or lauf.poll() is not None:
        UPDATE_FRAGE["lauf"] = None
        return False
    worte = set(re.findall(r"[a-zaeoeuess]+", (text or "").lower()))
    ja   = worte & {"ja", "jawohl", "jau", "klar", "gerne", "mach",
                    "bitte", "okay", "ok", "yes"}
    nein = worte & {"nein", "ne", "nee", "nicht", "no", "lass"}
    if not (ja or nein):
        return False
    # Beides im Satz ("ja, aber nicht...") ist keine Antwort.
    if ja and nein:
        return False
    antwort = "JA" if ja else "NEIN"
    try:
        lauf.stdin.write(antwort + "\n")
        lauf.stdin.flush()
    except (OSError, ValueError, AttributeError):
        UPDATE_FRAGE["lauf"] = None
        return False
    UPDATE_FRAGE["lauf"] = None
    print(f"{G}  Antwort ans Update-Fenster: {antwort}{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, f"Update-Frage beantwortet: {antwort}")
    return True


# Heikos eigenes Stimmgeraet. Es liegt ausserhalb des COMTUX-Ordners
# und wird darum ueber den vollen Pfad gesucht, nicht ueber den PATH.
TUNER_PFADE = (
    os.path.expanduser("~/scripts/musik/tux_guitar_tuning/"
                       "tux_guitar_tuner_gui.py"),
    os.path.expanduser("~/scripts/musik/tux_guitar_tuning/"
                       "tux_guitar_tuning.py"),
)


def stimmgeraet_oeffnen(gui=None) -> bool:
    """Startet den TUXPLAYER Guitar Tuner — als eigenes Programm.

    Eigener Prozess, nicht eingebunden: der Tuner haelt einen eigenen
    Aufnahmestrom, und zwei Stroeme auf demselben Mikrofon gibt es
    nicht. Waehrend er laeuft, hoert COMTUX auf diesem Geraet nichts
    mehr — darum wird es gesagt, statt es jemanden herausfinden zu
    lassen.
    """
    pfad = next((p for p in TUNER_PFADE if os.path.exists(p)), "")
    if not pfad:
        print(f"{Y}  Stimmgeraet nicht gefunden in "
              f"~/scripts/musik/tux_guitar_tuning/{RST}", flush=True)
        speak("Ich finde das Stimmgeraet nicht.")
        return True
    try:
        subprocess.Popen([sys.executable, pfad], start_new_session=True,
                         cwd=os.path.dirname(pfad))
    except OSError as e:
        print(f"{R}  Stimmgeraet liess sich nicht starten: {e}{RST}",
              flush=True)
        speak("Das Stimmgeraet liess sich nicht starten.")
        return True
    print(f"{G}  Stimmgeraet gestartet: {os.path.basename(pfad)}{RST}",
          flush=True)
    if gui:
        gui_spaeter(gui, gui.set_status, "Stimmgeraet laeuft", "#00ff88")
        gui_spaeter(gui, gui.add_log, "♪ Stimmgeraet gestartet")
    speak("Stimmgeraet geoeffnet. Solange es laeuft, teilen wir uns "
          "das Mikrofon.")
    return True


def tonhoehe_analysieren(gui=None) -> bool:
    """Misst die zuletzt aufgenommene Aeusserung — Pegel und Tonhoehe.

    Laeuft in einem eigenen Faden: die Rechnung dauert Sekundenbruch-
    teile bis Sekunden, und der Erkennungs-Loop darf nicht warten.
    """
    speak("Ich messe die letzte Aufnahme.")

    def _lauf():
        try:
            import comtux_tuner as ct
        except ImportError as e:
            ansage(f"Das Analysemodul fehlt.", gui)
            print(f"{R}  comtux_tuner: {e}{RST}", flush=True)
            return
        with LETZTE_AUFNAHME_LOCK:
            daten = (LETZTE_AUFNAHME["audio"].copy()
                     if LETZTE_AUFNAHME["audio"] is not None else None)
            sr = LETZTE_AUFNAHME["samplerate"]
        if daten is None or not daten.size:
            ansage("Es liegt noch keine Aufnahme vor. Sag erst etwas.", gui)
            return
        hz, rms = ct.hps_tonhoehe(daten, sr, min_hz=60.0, max_hz=1200.0)
        if hz is None:
            ansage(f"Kein klarer Ton. Pegel {rms:.3f}.", gui)
            print(f"{Y}  Tonhoehe: keine gefunden, RMS {rms:.5f}{RST}",
                  flush=True)
            return
        note, cent = _note_aus_hz(hz)
        satz = (f"{hz:.0f} Hertz, das ist {note}, "
                f"{abs(cent):.0f} Cent {'zu hoch' if cent > 0 else 'zu tief'}.")
        print(f"{G}  Tonhoehe {hz:.1f} Hz = {note} ({cent:+.0f} Cent), "
              f"Pegel {rms:.4f}{RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.add_log,
                        f"♪ {hz:.1f} Hz = {note} ({cent:+.0f}¢), "
                        f"Pegel {rms:.4f}")
        ansage(satz, gui)

    Thread(target=_lauf, name="comtux-tonhoehe", daemon=True).start()
    return True


def _note_aus_hz(hz: float):
    """440 Hz = a' = MIDI 69, von dort zwoelf Halbtoene je Oktave."""
    import math as _m
    namen = ("C", "Cis", "D", "Dis", "E", "F", "Fis", "G", "Gis", "A",
             "Ais", "H")
    halb = 12.0 * _m.log2(hz / 440.0) + 69.0
    n = int(round(halb))
    return f"{namen[n % 12]}{n // 12 - 1}", (halb - n) * 100.0


def systemupdate_sprachbefehl(gui=None) -> bool:
    """Der Sprachbefehl "Systemupdate".

    Gibt es das Hauptfenster mit dem Wartungsreiter, geht es dorthin:
    ein zweites Fenster daneben waere derselbe Inhalt zweimal. Nur im
    Headless-Betrieb oder wenn der Reiter fehlt, faellt es auf das
    eigene Qt-Fenster zurueck.
    """
    if gui is not None and hasattr(gui, "wartung_zeigen"):
        gui.wartung_zeigen()
        speak("Systemwartung. Ich suche nach Aktualisierungen.")
        paketstand_pruefen(gui, sprechen=True)
        return True
    return systemupdate_oeffnen(gui)


def systemupdate_oeffnen(gui=None) -> bool:
    """Oeffnet das Update-Fenster und liest seine Ansagen mit.

    Drei Dinge laufen hier auseinander, und das ist Absicht:

      1. Das FENSTER ist ein eigener Prozess. Es kann die Haupt-GUI
         weder blockieren noch mit herunterreissen; Qt und Tkinter
         haben jeder eine eigene Hauptschleife, und zwei davon in einem
         Prozess vertragen sich nicht.
      2. Das MITLESEN laeuft in einem eigenen Faden. Popen.stdout zu
         lesen blockiert, bis eine Zeile kommt — im Erkennungs-Loop
         waere das eine Pause mitten im Zuhoeren.
      3. GESPROCHEN wird hier, nicht dort. Das Fenster schickt nur den
         Wortlaut ("SPRICH\t..."), die Stimme bleibt an einer Stelle:
         mit Heikos Sprechtempo, Vor- und Nachlauf.

    Gesprochen wird ueber ansage(), nicht ueber speak(): laeuft gerade
    Musik oder ein Video, bleibt COMTUX still und der Stand steht im
    Fenster. Nur der erste Satz geht immer raus — wer den Befehl eben
    gesagt hat, soll eine Antwort bekommen.
    """
    if not os.path.exists(UPDATE_MODUL):
        print(f"{R}  Update-Modul fehlt: {UPDATE_MODUL}{RST}", flush=True)
        speak("Das Update-Modul ist nicht da.")
        return True

    speak("Ich oeffne die Systemaktualisierung.")
    if gui:
        gui_spaeter(gui, gui.set_status, "Systemaktualisierung", "#4a9eff")
        gui_spaeter(gui, gui.add_log, "▶ Systemaktualisierung geoeffnet")

    def _mitlesen():
        try:
            lauf = subprocess.Popen(
                [_system_python(), UPDATE_MODUL],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True, bufsize=1, start_new_session=True)
        except OSError as e:
            print(f"{R}  Update-Fenster liess sich nicht starten: {e}{RST}",
                  flush=True)
            ansage("Das Update-Fenster liess sich nicht oeffnen.", gui)
            return
        try:
            for zeile in lauf.stdout:
                zeile = zeile.rstrip("\n")
                if zeile.startswith("SPRICH\t"):
                    satz = zeile.split("\t", 1)[1].strip()
                    if satz:
                        ansage(satz, gui)
                elif zeile.startswith("FRAGE\t"):
                    satz = zeile.split("\t", 1)[1].strip()
                    UPDATE_FRAGE["lauf"] = lauf
                    UPDATE_FRAGE["satz"] = satz
                    # Eine Frage wird IMMER gesprochen, auch bei
                    # laufender Musik: sie wartet auf eine Antwort, und
                    # wer sie nicht hoert, kann nicht antworten.
                    speak(satz + " Sage ja oder nein.")
                elif zeile.strip():
                    print(f"{DIM}  [Update] {zeile}{RST}", flush=True)
        except Exception as e:
            print(f"{Y}  Update-Fenster: Verbindung abgerissen ({e}){RST}",
                  flush=True)
        finally:
            if UPDATE_FRAGE.get("lauf") is lauf:
                UPDATE_FRAGE["lauf"] = None
            for strom in (lauf.stdout, lauf.stdin):
                try:
                    strom.close()
                except Exception:
                    pass

    Thread(target=_mitlesen, name="comtux-update", daemon=True).start()
    return True


def config_zurueckschreiben(aenderungen: dict = None) -> bool:
    """Schreibt nach config.json, OHNE fremde Aenderungen zu ueberfahren.

    Anlass (15.10.2026): COMTUX war taub, weil in config.json

        "sox_alsa_geraet": "hw:4,0"

    stand — eine Karte, die es nicht mehr gab ("snd_pcm_open error: No
    such file or directory"). Dort war am Tag zuvor "hw:S1824c,0"
    eingetragen worden, der stabile Kartenname.

    Der Weg dahin, nachlesbar in der Versionsgeschichte:

      06:47  COMTUX startet, liest "hw:4,0" nach APPCONFIG
      07:03  config.json wird von aussen auf "hw:S1824c,0" geaendert
      07:09  COMTUX speichert Einstellungen -> schreibt den GANZEN
             APPCONFIG-Stand von 06:47 zurueck, also wieder "hw:4,0"

    Gespeichert wurde ein einziger Wert, zurueckgeschrieben wurde
    alles. Jede Aenderung an der Datei, die waehrend des Laufs
    passiert, war damit beim naechsten Speichern weg — auch solche,
    die COMTUX selbst beim Start gebraucht haette.

    Darum hier: die Datei frisch lesen, nur die genannten Schluessel
    hineinlegen, zurueckschreiben. Was COMTUX nicht angefasst hat,
    bleibt stehen.
    """
    with _CONFIG_SPERRE:
        return _config_schreiben(aenderungen)


def _config_schreiben(aenderungen=None) -> bool:
    """Der eigentliche Schreibvorgang. Nur unter _CONFIG_SPERRE rufen."""
    try:
        frisch = {}
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, encoding="utf-8") as f:
                frisch = json.load(f)
        if not isinstance(frisch, dict):
            frisch = {}
    except (json.JSONDecodeError, OSError):
        # Datei kaputt oder weg: dann ist der Stand im Speicher das
        # Beste, was es gibt.
        frisch = {}

    if aenderungen is None:
        # Ohne Angabe: alles uebernehmen, was sich gegenueber der Datei
        # unterscheidet — aber nur Schluessel, die COMTUX auch kennt.
        aenderungen = {k: v for k, v in APPCONFIG.items()
                       if frisch.get(k) != v}
    frisch.update(aenderungen)

    try:
        # Ein EIGENER Zwischenname je Schreiber.
        #
        # Am 21.10.2026 um 18:27 drueckte Heiko auf "Einstellungen
        # speichern", und im Protokoll stand dreimal:
        #
        #   config.json nicht schreibbar: [Errno 2] Datei oder
        #   Verzeichnis nicht gefunden: '...config.json.tmp' ->
        #   '...config.json'
        #
        # Geschrieben wird ueber denselben Weg wie ueberall sonst.
        # _config_schreiben() laeuft bereits unter _CONFIG_SPERRE,
        # darum hier die rohe Fassung — sonst wartete sie auf sich
        # selbst.
        return _config_datei_schreiben_roh(frisch, "Einstellung")
    except OSError as e:
        print(f"{R}  config.json nicht schreibbar: {e}{RST}", flush=True)
        return False


def mikrofon_pegel(device, dauer: float = 1.5) -> float:
    """Misst kurz, wie laut es am Eingang ist (RMS).

    Nach einem Geraetewechsel ist das die einzige ehrliche Auskunft:
    "umgestellt" heisst nicht "es kommt auch etwas an". Beim Wechsel
    auf ein Interface, an dem kein Mikrofon haengt, blieb COMTUX sonst
    einfach stumm, ohne dass irgendwo stand warum.
    """
    try:
        rate = geraete_abtastrate(device, CONFIG["samplerate"])
        rahmen = int(0.25 * rate)
        st = sd.InputStream(samplerate=rate, channels=1, dtype="float32",
                            device=device, blocksize=rahmen)
        st.start()
        werte = []
        for _ in range(max(1, int(dauer / 0.25))):
            daten, _u = st.read(rahmen)
            werte.append(float(np.sqrt(np.mean(daten.flatten() ** 2))))
        st.stop()
        st.close()
        return max(werte) if werte else 0.0
    except Exception as e:
        print(f"{Y}  Pegelmessung nicht moeglich: {e}{RST}", flush=True)
        return -1.0


def geraet_ist_sicher(dev) -> bool:
    """Darf dieses Geraet ueberhaupt angefasst werden?

    PortAudios JACK-Anbindung versucht beim Pruefen, sich mit einem
    JACK-Server zu verbinden. Laeuft keiner — der Normalfall auf einem
    PipeWire-Desktop —, bringt das den ganzen Prozess mit einem
    Speicherzugriffsfehler zu Fall. Kein Abfangen per try/except hilft
    dagegen, der Absturz passiert in C.

    Beim Durchprobieren aller Eingaenge ist COMTUX genau daran
    gestorben. Solche Knoten werden deshalb gar nicht erst beruehrt.
    """
    try:
        api = sd.query_hostapis(dev.get("hostapi", -1)).get("name", "")
    except Exception:
        api = ""
    if "jack" in api.lower():
        return False
    name = dev.get("name", "").strip().lower()
    if name in ("jack", "jackd"):
        return False
    # ALSA-Mischplugins: kein echtes Aufnahmegeraet, und das Oeffnen
    # endet hier zuverlaessig im Speicherzugriffsfehler.
    if name in ("upmix", "vdownmix", "surround21", "surround40",
                "surround41", "surround50", "surround51", "surround71"):
        return False
    return True


def geraete_abtastrate(device, wunsch: int = 16000) -> int:
    """Die hoechste passende Abtastrate, die dieses Geraet oeffnen kann.

    COMTUX hat bisher starr 16000 Hz verlangt. Professionelle Interfaces
    laufen aber fest auf 48000 Hz: das PreSonus Studio 1824c meldet bei
    16000 "Invalid sample rate" und liess sich gar nicht oeffnen — die
    Erkennung lief dann in eine Endlosschleife aus Fehlern, ohne je
    etwas zu verstehen.

    Jetzt wird mit der Rate aufgenommen, die das Geraet beherrscht.
    Whisper bekommt die Datei mit genau dieser Rate im Kopf und rechnet
    selbst auf seine 16000 Hz herunter — das macht sein Dekoder ohnehin.
    """
    versuche = [wunsch]
    try:
        info = sd.query_devices(device if device is not None
                                else sd.default.device[0])
        if not geraet_ist_sicher(info):
            return wunsch
        versuche.append(int(info.get("default_samplerate") or 48000))
    except Exception:
        pass
    versuche += [48000, 44100, 32000]
    gesehen = []
    for rate in versuche:
        if rate in gesehen:
            continue
        gesehen.append(rate)
        try:
            sd.check_input_settings(device=device, channels=1,
                                    dtype="float32", samplerate=rate)
            return rate
        except Exception:
            continue
    return wunsch


def detect_input_device(samplerate: int = 16000) -> tuple:
    """
    Findet automatisch das beste Input-Device. Kein Hardcoding.
    Laeuft auf jedem Rechner: Desktop (PipeWire), Docker (ALSA), RPi, I4.0.

    Reihenfolge:
      1. COMTUX_AUDIO_DEVICE env (manuelle Ueberschreibung per Index)
      2. sounddevice: alle Input-Devices testen, Loopback zuletzt
      3. arecord-Fallback: COMTUX_ALSA_DEVICE env (vom entrypoint.sh gesetzt)
      4. arecord-Fallback: alle ALSA hw-Devices aus 'arecord -l' testen

    Vorab prueft Schritt 0a, ob config.json einen Aufnahmeweg vorgibt
    ("audio_backend": sounddevice/arecord/sox); dann entfaellt die Suche.
    """
    global ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME, AUDIO_BACKEND, ACTIVE_ALSA_DEVICE

    # --- 0a. Aufnahmeweg per Hand vorgeben ---
    # config.json → "audio_backend": "auto" (Standard), "sounddevice",
    # "arecord" oder "sox". Steht dort etwas anderes als "auto", wird die
    # Automatik uebersprungen: wer den Weg vorgibt, will ihn auch haben
    # und nicht nach dem naechsten Start auf einem anderen landen.
    _wunsch = str(APPCONFIG.get("audio_backend", "auto")).strip().lower()
    # Ein ausdruecklich gewaehltes PipeWire-Mikrofon schlaegt den
    # vorgegebenen Aufnahmeweg.
    #
    # Anlass (18.10.2026): "COMTUX hoert ueberhaupt nicht mehr zu."
    # In config.json standen zwei Dinge, die sich widersprachen:
    #     "audio_device":  "pw:alsa_input...papalook_AF_925..."
    #     "audio_backend": "sox"
    # Der sox-Zweig hier steigt SOFORT aus und laesst die ganze
    # Geraetesuche weg. Damit blieb ACTIVE_PW_QUELLE leer, das im
    # Fenster gewaehlte Mikrofon wurde nie aufgeloest, und aufgenommen
    # wurde ueber _record_sox(): SIEBEN SEKUNDEN AM STUECK, ohne jeden
    # VAD-Schnitt. Bei laufender Musik liegt in jedem dieser Bloecke
    # Musik, der Pegel kommt ueber min_aufnahme_rms, und Whisper
    # bekommt sieben Sekunden Musik zu hoeren. Gemessen an dem Tag:
    #     11:38:26  erkannt: "hello, my name is tykel."
    # Das war kein Satz von jemandem, sondern eine Erfindung auf
    # Musik. Ein Weckwort faellt dabei nicht auf, kein Befehl kommt
    # durch, und nach einer Minute schaltete die Leerlauf-Abschaltung
    # COMTUX ab — mit der Begruendung, es habe ja niemand etwas
    # gewollt.
    #
    # Der sox-Weg ist fuer Interfaces gedacht, die kein 16 Bit koennen
    # (Studio 1824c). Ein gewoehnliches USB-Mikrofon mit eigener
    # PipeWire-Quelle braucht ihn nicht — und wer eine Quelle
    # ausdruecklich auswaehlt, will auf ihr aufnehmen.
    _pw_wunsch = (os.environ.get("COMTUX_AUDIO_DEVICE", "").strip()
                  or str(APPCONFIG.get("audio_device") or "").strip())
    if _wunsch in ("arecord", "sox") and _pw_wunsch.startswith("pw:"):
        print(f"{C}  audio_backend={_wunsch}, aber '{_pw_wunsch[3:]}' ist "
              f"ausdruecklich gewaehlt → PipeWire-Weg mit "
              f"Sprachende-Erkennung{RST}", flush=True)
        _wunsch = "auto"
    if _wunsch in ("arecord", "sox"):
        _alsa = (os.environ.get("COMTUX_ALSA_DEVICE", "").strip()
                 or str(APPCONFIG.get("sox_alsa_geraet", "")).strip())
        if _wunsch == "sox" and not sox_verfuegbar():
            print(f"{Y}  audio_backend=sox, aber rec/sox fehlen "
                  f"(pacman -S sox) → Automatik{RST}", flush=True)
        else:
            AUDIO_BACKEND = _wunsch
            ACTIVE_ALSA_DEVICE = _alsa
            ACTIVE_AUDIO_DEVICE = None
            ACTIVE_AUDIO_DEVICE_NAME = f"{_wunsch}:{_alsa or 'default'}"
            print(f"{G}  Aufnahme ueber {_wunsch} "
                  f"({_alsa or 'Standardgeraet'}, aus config.json){RST}",
                  flush=True)
            return None, ACTIVE_AUDIO_DEVICE_NAME
    elif _wunsch not in ("auto", "sounddevice", ""):
        print(f"{Y}  audio_backend='{_wunsch}' ist unbekannt "
              f"(auto/sounddevice/arecord/sox) → Automatik{RST}", flush=True)

    # --- 0. Manuelle Vorgabe per NAME (geht dem Index vor) ---
    # Der PortAudio-Index ist nicht stabil: kommt ein Geraet dazu oder faellt
    # eines weg, zeigt dieselbe Nummer auf ein anderes Mikrofon. Am
    # 10.10.2026 stand in config.json audio_device 2 (beim Wechsel das
    # Studio 1824c), beim naechsten Start gab es Index 2 gar nicht mehr —
    # COMTUX lief auf ein stummes Geraet und hoerte nichts mehr. Der Name
    # bleibt dagegen gleich.
    _env_name = os.environ.get("COMTUX_AUDIO_NAME", "").strip()
    _pw_automatik = (betriebsart() == "automatik"
                     and str(APPCONFIG.get("audio_device") or "").startswith("pw:"))
    if _env_name and _pw_automatik:
        # Hauptauftrag 7 (12.11.2026): eine PipeWire-Quelle ueber PortAudio zu
        # probieren scheitert immer an der Abtastrate ("[25] nicht nutzbar
        # (Invalid sample rate) -> Automatik" in jedem Start-Log). In Betriebsart
        # automatik entscheidet die Quellenwahl, die Probe entfaellt.
        print(f"{DIM}  '{_env_name}': PipeWire-Quelle, Betriebsart automatik — "
              f"die Quellenwahl entscheidet.{RST}", flush=True)
    elif _env_name:
        idx = geraet_nach_name(_env_name)
        if idx is not None:
            try:
                name = sd.query_devices(idx)["name"]
                sd.check_input_settings(
                    device=idx, channels=1, dtype="float32",
                    samplerate=geraete_abtastrate(idx, samplerate))
                print(f"{G}  Mikrofon: [{idx}] {name} "
                      f"(per Name aus config.json){RST}", flush=True)
                ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = idx, name
                AUDIO_BACKEND = "sounddevice"
                return idx, name
            except Exception as e:
                print(f"{Y}  '{_env_name}' [{idx}] nicht nutzbar ({e}) "
                      f"→ Automatik{RST}", flush=True)
        else:
            print(f"{Y}  Mikrofon '{_env_name}' aus config.json ist nicht "
                  f"angeschlossen → Automatik{RST}", flush=True)

    # --- 0.5 Manuelle Vorgabe als PipeWire-QUELLE ("pw:...") ---
    #
    # Anlass (18.10.2026, erster Lauf nach der sox-Reparatur):
    #
    #     COMTUX_AUDIO_DEVICE=pw:alsa_input...papalook... ungueltig
    #     (invalid literal for int() with base 10: 'pw:alsa_input...')
    #     → Auto-Detection
    #     Mikrofon: [18] pipewire (PipeWire auto-detect)
    #
    # Der Index-Zweig darunter ruft int() auf, und eine Quelle heisst
    # nun einmal nicht "7". Das im Fenster gewaehlte Mikrofon fiel
    # damit durch, und COMTUX nahm den allgemeinen Knoten "pipewire" —
    # also die STANDARDQUELLE von PipeWire. An diesem Tag war das
    # zufaellig dasselbe Geraet; waere die Standardquelle eine andere
    # gewesen, haette COMTUX stillschweigend am falschen Mikrofon
    # gehorcht, obwohl in der Konfiguration das richtige stand.
    #
    # Richtig ist, was mikrofon_umstellen() schon lange tut: die Quelle
    # bei PipeWire setzen und durch den Knoten "pipewire" aufnehmen.
    # So laeuft auch Hardware, die PortAudio nicht direkt oeffnen kann
    # — genau der Fall eine Zeile vorher im selben Protokoll:
    #
    #     'papalook AF 925 Pro' [25] nicht nutzbar
    #     (Invalid sample rate [PaErrorCode -9997])
    _env_pw = os.environ.get("COMTUX_AUDIO_DEVICE", "").strip()
    if _env_pw.startswith("pw:") and not mikrofon_wie_kde():
        # Nur bei fester Wahl. Mit "wie KDE" gilt ohnehin die
        # Standardquelle, und sie zu SETZEN waere genau der Griff in
        # fremde Einstellungen, den Heiko am 24.10.2026 abgestellt
        # haben wollte: COMTUX stellte beim Start auf papalook zurueck,
        # obwohl in KDE das Studio 1824c stand.
        _quelle = _env_pw[3:]
        if setze_pipewire_quelle(_quelle):
            _idx = pipewire_geraet_index()
            if _idx is not None:
                _anzeige = dict(pipewire_quellen()).get(_quelle, _quelle)
                print(f"{G}  Mikrofon: [{_idx}] {_anzeige} "
                      f"(PipeWire-Quelle aus config.json){RST}", flush=True)
                ACTIVE_AUDIO_DEVICE      = _idx
                ACTIVE_AUDIO_DEVICE_NAME = _anzeige
                AUDIO_BACKEND            = "sounddevice"
                return _idx, _anzeige
            print(f"{Y}  PipeWire-Quelle gesetzt, aber kein Knoten "
                  f"'pipewire' in PortAudio → Automatik{RST}", flush=True)
        else:
            print(f"{Y}  PipeWire-Quelle '{_quelle}' nicht setzbar "
                  f"→ Automatik{RST}", flush=True)

    # --- 1. Manuelle Vorgabe via sounddevice Index ---
    _env = os.environ.get("COMTUX_AUDIO_DEVICE", "").strip()
    # Mit "wie KDE" gilt die gespeicherte "pw:"-Quelle nicht mehr. Ohne
    # diese Zeile landete sie hier in int() , floege als ValueError
    # heraus und haette bei jedem Start eine gelbe Warnung
    # hinterlassen ("COMTUX_AUDIO_DEVICE=pw:... ungueltig") — und
    # danach raet die Automatik ein Geraet, waehrend in KDE eines
    # steht. Richtig ist der Weg darunter: Knoten "pipewire" nehmen und
    # die Quelle dort KDE ueberlassen.
    if _env.startswith("pw:") and mikrofon_wie_kde():
        _env = ""
    if _env and _env not in ("none", "None", ""):
        try:
            idx = int(_env)
            sd.check_input_settings(
                device=idx, channels=1, dtype="float32",
                samplerate=geraete_abtastrate(idx, samplerate))
            name = sd.query_devices(idx)["name"]
            print(f"{G}  Mikrofon: [{idx}] {name} (manuell via Env){RST}", flush=True)
            ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = idx, name
            AUDIO_BACKEND = "sounddevice"
            return idx, name
        except Exception as e:
            print(f"{Y}  COMTUX_AUDIO_DEVICE={_env} ungueltig ({e}) → Auto-Detection{RST}", flush=True)

    # --- 1.5 PipeWire by name (egal welche Device-Nummer) ---
    for dev in sd.query_devices():
        if not geraet_ist_sicher(dev):
            continue
        if "pipewire" in dev["name"].lower() and dev["max_input_channels"] > 0:
            idx, name = dev["index"], dev["name"]
            try:
                sd.check_input_settings(device=idx, channels=1, dtype="float32", samplerate=samplerate)
                print(f"{G}  Mikrofon: [{idx}] {name} (PipeWire auto-detect){RST}", flush=True)
                ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = idx, name
                AUDIO_BACKEND = "sounddevice"
                return idx, name
            except Exception:
                pass

    # --- 2. sounddevice: alle Input-Devices durchprobieren ---
    candidates = [d for d in sd.query_devices()
                  if d["max_input_channels"] > 0 and geraet_ist_sicher(d)]
    candidates.sort(key=lambda d: 1 if "loopback" in d["name"].lower() else 0)

    for dev in candidates:
        idx, name = dev["index"], dev["name"]
        try:
            # Erst im Kindprozess ausprobieren (Absturzgefahr), dann
            # hier mit der Rate oeffnen, die dort funktioniert hat.
            _nutzbar, _r = geraet_pruefen_isoliert(idx, samplerate)
            if not _nutzbar:
                print(f"{DIM}  [{idx:2d}] {name[:45]}: nicht nutzbar{RST}",
                      flush=True)
                continue
            test = sd.rec(int(0.15 * _r), samplerate=_r,
                          channels=1, dtype="float32", device=idx)
            sd.wait()
            rms = float(np.sqrt(np.mean(test ** 2)))
            if rms > 1e-7:
                print(f"{G}  Mikrofon: [{idx}] {name} (RMS={rms:.5f}){RST}", flush=True)
                ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = idx, name
                AUDIO_BACKEND = "sounddevice"
                return idx, name
            print(f"{DIM}  [{idx:2d}] {name[:45]}: kein Signal (RMS={rms:.2e}){RST}", flush=True)
        except Exception as e:
            print(f"{DIM}  [{idx:2d}] {name[:45]}: nicht nutzbar ({e}){RST}", flush=True)

    # --- 3. arecord-Fallback: COMTUX_ALSA_DEVICE env (entrypoint.sh setzt dies) ---
    _alsa_env = os.environ.get("COMTUX_ALSA_DEVICE", "").strip()
    if _alsa_env:
        test = _record_arecord(_alsa_env, 1, samplerate)
        rms = float(np.sqrt(np.mean(test ** 2)))
        if rms > 1e-7:
            name = _alsa_env
            print(f"{G}  Mikrofon: {name} via arecord (RMS={rms:.5f}){RST}", flush=True)
            ACTIVE_ALSA_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = _alsa_env, name
            AUDIO_BACKEND = "arecord"
            return None, name
        print(f"{DIM}  {_alsa_env}: kein Signal via arecord (RMS={rms:.2e}){RST}", flush=True)

    # --- 4. arecord-Fallback: alle hw-Devices aus 'arecord -l' testen ---
    try:
        import subprocess, re
        out = subprocess.run(["arecord", "-l"], capture_output=True, text=True, timeout=5).stdout
        for m in re.finditer(r"^card (\d+):.*$", out, re.MULTILINE):
            card = m.group(1)
            if "loopback" in m.group(0).lower():
                continue
            alsa_dev = f"plughw:{card},0"
            test = _record_arecord(alsa_dev, 1, samplerate)
            rms = float(np.sqrt(np.mean(test ** 2)))
            card_name = re.sub(r"^card \d+: \S+ \[([^\]]+)\].*", r"\1", m.group(0))
            if rms > 1e-7:
                print(f"{G}  Mikrofon: {alsa_dev} [{card_name}] via arecord (RMS={rms:.5f}){RST}", flush=True)
                ACTIVE_ALSA_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = alsa_dev, card_name
                AUDIO_BACKEND = "arecord"
                return None, card_name
            print(f"{DIM}  {alsa_dev} [{card_name}]: kein Signal (RMS={rms:.2e}){RST}", flush=True)
    except Exception as e:
        print(f"{DIM}  arecord-Scan fehlgeschlagen: {e}{RST}", flush=True)

    # --- 5. Letzter Fallback: sounddevice default ---
    print(f"{Y}  Kein aktives Mikrofon gefunden — verwende ALSA-default{RST}", flush=True)
    ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = None, "ALSA-default"
    AUDIO_BACKEND = "sounddevice"
    return None, "ALSA-default"

# ══════════════════════════════════════════════════════════════════════
# ANZEIGE AUS FREMDEN THREADS — warum das eine Warteschlange braucht
# ══════════════════════════════════════════════════════════════════════
# Tkinter darf ausschliesslich aus dem Thread angefasst werden, der die
# mainloop betreibt. Der Erkennungs-Loop, der Tray und die Sprachausgabe
# laufen aber in eigenen Threads und haben bisher direkt
# gui_spaeter(gui, ...) gerufen — an 44 Stellen.
#
# Das geht erstaunlich lange gut und faellt dann auf die Fuesse: Tcl
# haelt pro Interpreter einen Zustand, der nicht gegen gleichzeitige
# Zugriffe gesichert ist. Irgendwann trifft ein after() aus dem
# Audio-Thread genau in den Moment, in dem die mainloop ihre eigene
# Ereignisliste umbaut — und das Fenster steht. Beim Testen war nach
# etwa zehn Minuten Dauerbetrieb Schluss.
#
# Jetzt legt jeder fremde Thread seinen Auftrag nur noch in diese
# Warteschlange. Abgearbeitet wird er im Haupt-Thread, 25-mal pro
# Sekunde. Damit fasst genau ein Thread Tkinter an.
GUI_WARTESCHLANGE = _queue.Queue(maxsize=2000)


def gui_spaeter(gui, fn, *args):
    """Eine Anzeige-Aenderung aus einem fremden Thread anstossen.

    Im Headless-Betrieb gibt es keine mainloop — dort wird sofort
    ausgefuehrt, genau wie bisher.
    """
    if getattr(gui, "ist_tk", False):
        try:
            GUI_WARTESCHLANGE.put_nowait((fn, args))
        except _queue.Full:
            # Lieber eine Anzeige verlieren als den Erkennungs-Loop
            # anhalten. Dass die Schlange voll ist, heisst ohnehin,
            # dass das Fenster gerade nicht hinterherkommt.
            pass
    else:
        try:
            fn(*args)
        except Exception:
            pass


# Fuellwoerter, die Menschen vor oder nach dem Weckwort sagen. Allein
# stehend sind sie kein Befehl und kein Diktat.
HOTWORD_FUELLER = {
    "hey", "hei", "hi", "hallo", "he", "ey", "aeh", "äh", "ähm", "ehm", "hm",
    "okay", "ok", "ja", "so", "also", "mal", "bitte", "du", "jetzt",
}


def befehl_bereinigen(text: str) -> str:
    """Entfernt Weckwort, Anrede und Satzzeichen-Reste aus dem Befehl.

    Whisper schreibt "hey, comtux, schliesse firefox" — mit Kommas.
    Das alte Muster suchte "hey" plus Leerzeichen plus "comtux", also
    ohne Komma dazwischen, und traf nur "comtux". Uebrig blieb
    "hey, , schliesse
    firefox". Das hatte drei Folgen:

      - der Rest stand im Befehlstext,
      - und damit auch in der Bestaetigung: "hey, , schliesse firefox
        wird beendet",
      - "comtux beenden" wurde zu "hey, ,  beenden" und damit nicht
        mehr als Beenden-Befehl erkannt.

    Jetzt wird einmal sauber geputzt: Anrede und Weckwort raus,
    fuehrende Fuellwoerter raus, doppelte Satzzeichen zusammengezogen.
    """
    t = str(text)
    # Whisper klebt dem Weckwort gern eine Silbe an. Aus dem Protokoll
    # vom 11.10.2026:
    #     'naechcomtux ton wieder einschalten'
    #     'acomtux stummschalten aufheben'
    #     'decomtux youtube ton einschalten'
    #     'recomtux, spielemusik ab'
    # Das Muster unten sucht \bcomtux\b — bei "naechcomtux" fehlt die
    # Wortgrenze davor, das Wort blieb also stehen und zaehlte in der
    # Imperativ-Schranke als fremdes Wort. Damit fiel der ganze Befehl
    # durch. Darum zuerst jedes Wort weg, in dem "comtux" steckt.
    #
    # Bewusst per Teilstring und nicht unscharf: "computer" ist zu
    # "comtux" 71 Prozent aehnlich und soll stehen bleiben.
    t = " ".join(w for w in str(t).split()
                 if "comtux" not in falte(w.strip(" ,;.!?")))
    t = re.sub(r"\bhey\b",    " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\bcomtux\b", " ", t, flags=re.IGNORECASE)
    worte = [w for w in re.split(r"\s+", t) if w.strip(" ,;.!?")]
    while worte and worte[0].strip(" ,;.!?").lower() in HOTWORD_FUELLER:
        worte.pop(0)
    t = " ".join(worte)
    t = re.sub(r"[\s,;]{2,}", " ", t)        # ", ," zusammenziehen
    t = re.sub(r"\s+([,;.!?])", r"\1", t)    # Leerzeichen vor Komma weg
    t = re.sub(r"^[\s,;.!?]+", "", t)
    return t.strip(" ,;")


WECKWORT_LERNEN: dict = {"aktiv": False, "soll": 3, "gehoert": []}


def _wort_glatt(w: str) -> str:
    return re.sub(r"[^a-z0-9äöüß ]", "", str(w).lower()).strip()


def weckwort_varianten() -> list:
    """Persoenliche Weckwort-Varianten aus config.json, geglaettet, ohne Leere."""
    roh = APPCONFIG.get("hotword_varianten") or []
    if not isinstance(roh, (list, tuple)):
        return []
    aus = []
    for v in roh:
        g = _wort_glatt(v)
        if g and g not in aus:
            aus.append(g)
    return aus


def weckwort_treffer(text: str) -> tuple:
    """(exakt, fuzzy, fast): exakt = 'comtux' als Wort oder eine persoenliche
    Variante als Wort/Wortfolge; fuzzy = weckwort_fuzzy(); fast = kein Treffer,
    aber ein Wort ab vier Zeichen aehnelt dem Weckwort oder einer Variante ab
    0,5 — fuer den Hinweis 'klang wie Weckwort, nicht angenommen'."""
    t = str(text or "")
    glatt = " " + _wort_glatt(t) + " "
    exakt = bool(re.search(r"\bcomtux\b", t, flags=re.IGNORECASE)) or any(
        f" {v} " in glatt for v in weckwort_varianten())
    if exakt:
        return True, False, False
    if weckwort_fuzzy(t):
        return False, True, False
    from difflib import SequenceMatcher as _SM
    ziele = ["comtux"] + weckwort_varianten()
    fast = any(len(w) >= 4 and max(_SM(None, z, w).ratio() for z in ziele) >= 0.5
               for w in glatt.split())
    return False, False, fast


def weckwort_anlernen_starten(male: int = 3) -> None:
    """Knopf 'Weckwort anlernen': die naechsten <male> gehoerten Aeusserungen
    werden Varianten. Laeuft im normalen Loop, kein zweites Modell."""
    WECKWORT_LERNEN.update(aktiv=True, soll=max(1, int(male)), gehoert=[])
    print(f"{C}  Weckwort anlernen: sag dein Weckwort {WECKWORT_LERNEN['soll']} mal.{RST}", flush=True)


def weckwort_lernschritt(text: str, gui=None) -> bool:
    """Eine gehoerte Aeusserung ins Lernen nehmen. True = Aeusserung verbraucht."""
    if not WECKWORT_LERNEN.get("aktiv"):
        return False
    g = _wort_glatt(befehl_bereinigen(text) or text)
    if not g:
        return True
    WECKWORT_LERNEN["gehoert"].append(g)
    n, soll = len(WECKWORT_LERNEN["gehoert"]), WECKWORT_LERNEN["soll"]
    print(f"{C}  Weckwort gehoert ({n} von {soll}): '{g}'{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, f"Weckwort gehoert ({n} von {soll}): {g}")
    if n < soll:
        quittung(f"{n} von {soll}.")                      # VORLAEUFIG
        return True
    neu = weckwort_varianten()
    for v in WECKWORT_LERNEN["gehoert"]:
        if v not in neu and v != "comtux":
            neu.append(v)
    APPCONFIG["hotword_varianten"] = neu
    config_zurueckschreiben({"hotword_varianten": neu})
    WECKWORT_LERNEN.update(aktiv=False, gehoert=[])
    print(f"{G}  Weckwort gelernt: {', '.join(neu) or 'nichts Neues'}{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, "Weckwort gelernt: " + (", ".join(neu) or "nichts Neues"))
    quittung("Gelernt.")                                   # VORLAEUFIG
    return True


def weckwort_entfernen(text: str) -> str:
    """Fuzzy getroffene Weckwort-Woerter (Einzelwort oder Bigramm) aus dem Satz
    nehmen — dieselbe Regel wie im Wartezweig von audio_loop() (Prompt 05, 11.11.2026)."""
    import string as _str2
    from difflib import SequenceMatcher as _SM
    def _fsim(a, b): return _SM(None, a, b).ratio()
    text = str(text)
    for v in weckwort_varianten():                      # persoenliche Varianten exakt
        text = re.sub(r"(?<![\wäöüß])" + re.escape(v) + r"(?![\wäöüß])", " ", text, flags=re.IGNORECASE)
    words = text.split()
    keep = [True] * len(words)
    for _i, _w in enumerate(words):
        _wc = _w.strip(_str2.punctuation)
        if _fsim("comtux", _wc) >= 0.60:
            keep[_i] = False
        elif _i + 1 < len(words):
            _bg = _wc + words[_i + 1].strip(_str2.punctuation)
            if _fsim("comtux", _bg) >= 0.60:
                keep[_i] = False
                keep[_i + 1] = False
    return " ".join(w for w, k in zip(words, keep) if k)


def weckwort_fuzzy(t: str) -> bool:
    """Steckt eine verhoerte Form von "comtux" in dem Text?

    Whisper schreibt das Weckwort oft anders, als es gesprochen wurde:
    "komm dux", "komm, tux", "kontext". Darum wird nicht nur exakt
    verglichen, sondern auf Aehnlichkeit — einzelne Woerter ab vier
    Zeichen bei 0.75, und benachbarte Wortpaare zusammengezogen
    ("komm"+"dux" = "kommdux") bei 0.65, weil das Weckwort haeufig in
    zwei Teile zerfaellt.

    Eine Laengenschranke gegen Radiotext wurde am 12.10.2026 geprueft
    und VERWORFEN: keine der 18 Protokollzeilen vom Abend haette das
    Weckwort ausgeloest, auch ohne Schranke nicht. Sie haette dafuer
    lange echte Saetze beschaedigt ("komm dux bitte mach mir mal die
    musik etwas leiser, ich muss telefonieren").

    Der exakte Treffer auf "comtux" wird hier NICHT geprueft; das macht
    die aufrufende Stelle mit einem Wortgrenzen-Vergleich.
    """
    import string as _str
    from difflib import SequenceMatcher

    def _sim(a, b):
        return SequenceMatcher(None, a, b).ratio()

    words = [w.strip(_str.punctuation) for w in str(t).split()
             if w.strip(_str.punctuation)]

    # Einzelwoerter: mindestens 4 Zeichen UND hoeherer Schwellwert (0.75).
    # Verhindert Fehlausloesung durch kurze Woerter wie "tux", "dux", "kom".
    if any(_sim("comtux", w) >= 0.75 for w in words if len(w) >= 4):
        return True
    # Bigramme: je 2 benachbarte Woerter zusammen ("komm"+"dux" = "kommdux")
    for i in range(len(words) - 1):
        if _sim("comtux", words[i] + words[i + 1]) >= 0.65:
            return True
    return False


def ist_halluzination(text: str) -> bool:
    """Erkennt Whispers Wiederholungs-Muster auf Fast-Stille.

    Bekommt Whisper ein Stueck ohne echte Sprache, erfindet es gern ein
    Wort und wiederholt es: "sollte. sollte. sollte." oder "Vielen Dank.
    Vielen Dank." Das ist kein Erkennungsfehler im eigentlichen Sinn,
    sondern eine bekannte Eigenart des Modells — und mit der Lautstaerke
    allein nicht zu verhindern.

    Erkannt wird das an drei Mustern:

      1. Wenige verschiedene Woerter, und eines steht mindestens
         dreimal da ("sollte. sollte. sollte.").
      2. Dasselbe Zeichen vier Mal in Folge ("ffff", "waaaaah",
         "mhhhh") — im Deutschen gibt es das nicht.
      3. Der ganze Text ist eine der Phrasen, die Whisper auf Stille
         reproduzierbar erfindet (siehe WHISPER_GEISTER).
      4. Der Text ist ein Band aus einem einzigen Zeichen
         ("____...", "......") — auch dann, wenn nach dem Entfernen
         der Satzzeichen nichts uebrig bleibt.

    Die Muster 2 und 3 kamen am 10.10.2026 dazu: "ffff", "waaaaah" und
    "we got a big call on" gingen vorher alle durch, weil sie keine
    Wortwiederholung sind.
    """
    import string as _s
    worte = [w.strip(_s.punctuation + "¿¡…–—").lower()
             for w in str(text).split()]
    worte = [w for w in worte if w]

    # Muster 4: Satzzeichen-Baender. Whisper schreibt auf Rauschen
    # ganze Ketten aus einem einzigen Zeichen — am 12.10.2026 stand
    # eine Zeile mit rund 400 Unterstrichen im Protokoll. Die fiel
    # durch alle Muster, weil strip() die Satzzeichen restlos
    # abraeumt und gar kein Wort zum Pruefen uebrig bleibt. Darum
    # hier die ROHEN Token, vor dem Strippen.
    for _roh in str(text).split():
        if len(_roh) >= 4 and _hat_zeichenwiederholung(_roh):
            return True
    # Heikos Test 11.11.2026, 23:20: "s-t-r-e-l-e-s-t-r-e-s-t-r-e-..." lief
    # 7 s durch Whisper und landete als Befehl. Buchstaben mit Bindestrich
    # dazwischen sind kein Satz: ab 20 Zeichen mit einem Drittel Bindestrichen
    # oder zehn Einzelbuchstaben am Stueck.
    _r = str(text)
    if len(_r) >= 20 and _r.count("-") >= len(_r) // 3:
        return True
    _einzel = [w for w in re.split(r"[\s\-]+", _r) if w]
    if len(_einzel) >= 10 and sum(1 for w in _einzel if len(w.strip(".,!?")) == 1) >= 0.8 * len(_einzel):
        return True

    if not worte:
        return False

    # Muster 3: bekannte Geisterphrase, ganzer Text.
    if " ".join(worte) in WHISPER_GEISTER:
        return True

    # Muster 2: gedehnte Laute. Greift auch bei einem einzelnen Wort,
    # und genau das ist der haeufigste Fall.
    if any(_hat_zeichenwiederholung(w) for w in worte):
        return True

    # Muster 5 (07.11.2026): ein Wortpaar, das sich dreimal oder oefter
    # wiederholt und den Text traegt — "spektakal, schli, spektakal,
    # schli, spektakal, schli". Muster 1 sah hier drei verschiedene
    # Woerter und liess es durch.
    if len(worte) >= 6:
        paare = {}
        for a, b in zip(worte, worte[1:]):
            paare[(a, b)] = paare.get((a, b), 0) + 1
        oft_paar = max(paare.values())
        if oft_paar >= 3 and oft_paar * 2 >= 0.6 * len(worte):
            return True

    if len(worte) < 3:
        return False
    haeufigkeit = {}
    for w in worte:
        haeufigkeit[w] = haeufigkeit.get(w, 0) + 1
    oft = max(haeufigkeit.values())
    # Dreimal dasselbe Wort, und kaum etwas anderes drumherum.
    return oft >= 3 and len(haeufigkeit) <= max(2, len(worte) // 3)


# Phrasen, die Whisper auf Stille und Rauschen erfindet. Es sind keine
# Erkennungsfehler, sondern Rueckstaende aus den Trainingsdaten: das
# Modell wurde mit Untertiteln trainiert, und wo nichts zu hoeren ist,
# fuellt es die Luecke mit dem, was in Untertiteln am haeufigsten steht.
# Darum kommen immer wieder dieselben Saetze — am 10.10.2026 hier
# beobachtet: "we got a big call on".
#
# Verglichen wird der GANZE Text, nicht ein Teilstueck: "danke" als
# Rest eines echten Satzes soll bleiben, "danke" als einziger Inhalt
# einer Aufnahme ohne Sprache nicht.
WHISPER_GEISTER = frozenset({
    "we got a big call on",
    "thank you", "thank you very much", "thanks for watching",
    "thank you for watching", "please subscribe", "like and subscribe",
    "subtitles by the amara.org community", "amara.org",
    "untertitel von stephanie geiges", "untertitel im auftrag des zdf",
    "untertitelung aufgrund der amara.org-community",
    "copyright wdr", "mehr infos auf www.sportschau.de",
    "das war's", "bis zum naechsten mal", "tschuess",
    "the end", "you", "yeah", "oh", "hmm", "mhm", "uh", "ah",
})

# Woerter, die im Deutschen nicht vorkommen. Erfindet Whisper auf
# Rauschen einen englischen Satz, bestehen die meisten Woerter daraus.
# Bewusst ohne alles, was auch deutsch ist ("in", "an", "was", "will",
# "hat", "die", "der", "man", "so", "ist") — sonst traefe der Filter
# echte Befehle.
ENGLISCHE_GEISTERWOERTER = frozenset({
    "the", "we", "you", "your", "they", "their", "got", "big", "call",
    "thank", "thanks", "watching", "subscribe", "video", "channel",
    "this", "that", "with", "have", "would", "could", "should",
    "there", "about", "because", "people", "something", "really",
    "what", "when", "where", "which", "who", "going", "want",
    "know", "think", "just", "like", "from", "and", "but", "all",
    "right", "okay", "yeah", "gonna", "wanna", "let", "get", "make",
    "time", "back", "down", "out", "now", "here", "very", "much",
})


def _hat_zeichenwiederholung(wort: str, ab: int = 4) -> bool:
    """Steht in dem Wort dasselbe Zeichen mindestens ab-mal in Folge?

    Vier gleiche Buchstaben hintereinander gibt es im Deutschen nicht —
    "Schifffahrt" hat drei f, und das ist das Aeusserste. Whisper
    erzeugt auf Rauschen dagegen genau das: "ffff", "waaaaah", "mhhhh".
    """
    lauf = 1
    for vorher, jetzt in zip(wort, wort[1:]):
        if jetzt == vorher:
            lauf += 1
            if lauf >= ab:
                return True
        else:
            lauf = 1
    return False


def ist_fremdsprachig(text: str) -> bool:
    """Besteht der Text ueberwiegend aus eindeutig englischen Woertern?

    Gedacht fuer den Fall, dass Whisper auf Rauschen einen vollstaendigen
    englischen Satz erfindet ("we got a big call on"). Der ist sprachlich
    einwandfrei, laesst sich also weder an Wiederholungen noch an der
    Konfidenz erkennen — wohl aber daran, dass COMTUX auf Deutsch
    bedient wird.

    Die Grenze liegt bei drei Woertern und zwei Dritteln: ein einzelnes
    Lehnwort in einem deutschen Satz ("mach den browser auf") faellt
    damit nicht durch.
    """
    import string as _s
    worte = [w.strip(_s.punctuation + "¿¡…–—").lower()
             for w in str(text).split()]
    worte = [w for w in worte if w]
    if len(worte) < 3:
        return False
    treffer = sum(1 for w in worte if w in ENGLISCHE_GEISTERWOERTER)
    return treffer / len(worte) >= 0.66


def ist_brauchbarer_text(text: str) -> bool:
    """Bleibt nach Weckwort und Satzzeichen ueberhaupt etwas uebrig?

    "hey comtux" liess frueher den Rest "hey, !" stehen: das Weckwort
    wurde entfernt, das Fuellwort blieb. COMTUX nahm das fuer einen
    Befehl, fand keinen, legte es in die Zwischenablage und fragte
    "Text in geany einfuegen?" — fuer ein einzelnes "hey".

    Geprueft wird deshalb, ob nach dem Entfernen von Satzzeichen und
    Fuellwoertern noch mindestens zwei Buchstaben stehen.
    """
    import string as _s
    worte = [w.strip(_s.punctuation + "¿¡…–—") for w in str(text).split()]
    worte = [w for w in worte if w and w.lower() not in HOTWORD_FUELLER]
    return len("".join(worte)) >= 2


# Gesetzt, sobald sich eine Einstellung geaendert hat — vom Settings-Tab
# der Desktop-GUI oder ueber die Uebergabedatei der Web-UI. Der
# Erkennungs-Loop prueft das Ereignis bei jedem Frame und wendet die
# Aenderung sofort an. Vorher hiess es "Neustart noetig": Mikrofon,
# Sprache, Sprechtempo und Whisper-Modell wurden nur beim Start gelesen.
EINSTELLUNG_NEU = Event()


def waehle_audio_geraet(index, samplerate: int = 16000) -> tuple:
    """Setzt das Mikrofon im laufenden Betrieb. Gibt (erfolg, name).

    index None bedeutet Automatik — dann laeuft dieselbe Erkennung wie
    beim Start. Ein Geraet, das sich nicht oeffnen laesst (abgezogenes
    USB-Mikrofon), faellt auf die Automatik zurueck statt COMTUX
    stumm zu schalten.

    Der laufende InputStream muss VORHER geschlossen sein — darum ruft
    nur der Erkennungs-Loop diese Funktion auf, nie die GUI direkt.
    """
    global ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME, AUDIO_BACKEND

    # PipeWire-Quelle: dort umstellen und durch den Knoten "pipewire"
    # aufnehmen. So funktioniert auch Hardware, die PortAudio nicht
    # direkt oeffnen kann.
    if isinstance(index, str) and index.startswith("pw:"):
        quelle = index[3:]
        # Mit "wie KDE" wird die Standardquelle NICHT verstellt. Sie
        # ist dann schon das Ziel — und sie umzustellen hiesse, Heiko
        # in seine eigene Einstellung hineinzureden. Siehe
        # kde_standardquelle().
        if not mikrofon_wie_kde() and not setze_pipewire_quelle(quelle):
            print(f"{Y}  PipeWire-Quelle '{quelle}' nicht setzbar "
                  f"— Automatik{RST}", flush=True)
            os.environ.pop("COMTUX_AUDIO_DEVICE", None)
            _, name = detect_input_device(samplerate=samplerate)
            return False, name
        idx = pipewire_geraet_index()
        anzeige = dict(pipewire_quellen()).get(quelle, quelle)
        # Zustand merken, falls die Quelle nichts liefert. Am 13.10.2026
        # hat genau das COMTUX taub gemacht: die Automatik hatte schon
        # auf das papalook umgestellt, dann kam die PreSonus-Quelle aus
        # config.json zurueck, lieferte Pegel 0.00000 — und wurde
        # trotzdem behalten. Der Index-Zweig weiter unten prueft das
        # seit langem, der PipeWire-Zweig gab einfach True zurueck.
        _vorher = (ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME,
                   AUDIO_BACKEND, os.environ.get("COMTUX_AUDIO_DEVICE"))
        ACTIVE_AUDIO_DEVICE      = idx
        ACTIVE_AUDIO_DEVICE_NAME = anzeige
        AUDIO_BACKEND            = "sounddevice"
        if idx is not None:
            os.environ["COMTUX_AUDIO_DEVICE"] = str(idx)

        pegel = mikrofon_pegel(idx, 1.0) if idx is not None else -1.0
        if 0 <= pegel < PEGEL_STUMM:
            mikro_ursache_pruefen(None, anzeige)    # Hauptauftrag 2: gemessene Ursache ins Terminal
            (ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME,
             AUDIO_BACKEND, _env) = _vorher
            if _env is None:
                os.environ.pop("COMTUX_AUDIO_DEVICE", None)
            else:
                os.environ["COMTUX_AUDIO_DEVICE"] = _env
            print(f"{Y}  '{anzeige}' liefert keinen Ton "
                  f"(Pegel {pegel:.5f}) — nicht uebernommen.{RST}",
                  flush=True)
            print(f"{Y}  Mikrofon bleibt auf "
                  f"{ACTIVE_AUDIO_DEVICE_NAME}. Ist das Geraet "
                  f"eingeschaltet?{RST}", flush=True)
            return False, ACTIVE_AUDIO_DEVICE_NAME

        print(f"{G}  Mikrofon ueber PipeWire: {anzeige} "
              f"(Pegel {pegel:.4f}){RST}", flush=True)
        return True, anzeige

    if index is None:
        os.environ.pop("COMTUX_AUDIO_DEVICE", None)
        _, name = detect_input_device(samplerate=samplerate)
        print(f"{G}  Mikrofon: Automatik — {name}{RST}", flush=True)
        return True, name

    try:
        idx = int(index)
        # Erst im Kindprozess ausprobieren: ein Geraet, das PortAudio
        # abstuerzen laesst, darf hier nicht geoeffnet werden.
        nutzbar, _rate = geraet_pruefen_isoliert(idx, samplerate)
        if not nutzbar:
            raise RuntimeError("Geraet laesst sich nicht oeffnen")
        name = sd.query_devices(idx)["name"]
    except Exception as e:
        print(f"{Y}  Mikrofon [{index}] nicht nutzbar ({e}) "
              f"— zurueck zur Automatik{RST}", flush=True)
        os.environ.pop("COMTUX_AUDIO_DEVICE", None)
        _, name = detect_input_device(samplerate=samplerate)
        return False, name

    # Pegel pruefen, bevor umgestellt wird. Ein Geraet kann sich oeffnen
    # lassen und trotzdem nichts liefern — das Studio 1824c etwa, an dessen
    # erstem Kanal kein Mikrofon steckt. Vorher blieb COMTUX darauf stehen
    # und war taub, ohne dass es etwas gesagt haette.
    pegel = mikrofon_pegel(idx, 1.0)
    if 0 <= pegel < PEGEL_STUMM:
        print(f"{Y}  '{name}' laesst sich oeffnen, liefert aber keinen Ton "
              f"(Pegel {pegel:.5f}).{RST}", flush=True)
        print(f"{Y}  Mikrofon bleibt auf "
              f"[{ACTIVE_AUDIO_DEVICE}] {ACTIVE_AUDIO_DEVICE_NAME}. "
              f"Pruefe Kabel, Kanal und Eingangsregler am Geraet.{RST}",
              flush=True)
        return False, ACTIVE_AUDIO_DEVICE_NAME

    ACTIVE_AUDIO_DEVICE, ACTIVE_AUDIO_DEVICE_NAME = idx, name
    AUDIO_BACKEND = "sounddevice"
    os.environ["COMTUX_AUDIO_DEVICE"] = str(idx)
    os.environ["COMTUX_AUDIO_NAME"] = name
    print(f"{G}  Mikrofon gewechselt: [{idx}] {name} "
          f"(Pegel {pegel:.5f}){RST}", flush=True)
    return True, name


# Ab diesem RMS-Pegel gilt ein Mikrofon als "liefert Ton". Darunter ist
# es praktisch stumm: beim Studio 1824c, an dessen erstem Kanal kein
# Mikrofon steckt, wurden 0.00000 gemessen. Derselbe Wert wie in der
# Pruefung im Erkennungs-Loop — nur eben an einer Stelle definiert.
PEGEL_STUMM = 0.002

# Die zuletzt aufgenommene Aeusserung, fuer "Tonhoehe analysieren".
#
# Nur EINE, und nur im Speicher: auf die Platte gehoert sie nicht. Was
# jemand in sein Mikrofon spricht, soll nicht als Datei liegenbleiben,
# nur weil man vielleicht einmal die Frequenz wissen will. Beim Beenden
# ist sie weg, und das ist richtig so.
LETZTE_AUFNAHME = {"audio": None, "samplerate": 16000}
LETZTE_AUFNAHME_LOCK = Lock()

# Welcher Fehler im Loop schon gemeldet wurde: "Typ|datei:zeile in f()"
# -> wie oft. Siehe den Fehlerzweig am Ende von audio_loop().
_LOOP_FEHLER = {}

# Was zuletzt im Terminal ueber den Zustand stand. Siehe zustand_zeigen().
_ZUSTAND_ZULETZT = ""


def zustand_zeigen(zustand: str, zusatz: str = "") -> None:
    """Sagt im Terminal, ob COMTUX gerade zuhoert — und nur bei Wechsel.

    Ansage vom 14.10.2026: "Im Terminal muss auch explizit angezeigt
    werden 'hoere zu' und 'hoere nicht zu', das ist auch wichtig fuer
    den Endverbraucher."

    Vorher stand dort je Durchgang eine Zeile "Hoere zu...". Im
    Protokoll derselben Nacht waren das ueber sechzig gleiche Zeilen
    hintereinander — und trotzdem stand nirgends, dass COMTUX in
    diesen Minuten auf das Weckwort wartete und eben NICHT auf Befehle
    hoerte. Viel Text, wenig Auskunft: der eine Moment, der zaehlt
    (der Wechsel), ging zwischen den Wiederholungen unter.

    Darum eine Zeile je WECHSEL, nicht je Durchgang:

        ● Ich hoere zu.
        ○ Ich hoere nicht zu — sage "comtux", dann hoere ich.
        ○ Ich hoere nicht zu (pausiert).
    """
    global _ZUSTAND_ZULETZT
    schluessel = f"{zustand}|{zusatz}"
    if schluessel == _ZUSTAND_ZULETZT:
        return
    _ZUSTAND_ZULETZT = schluessel
    if zustand == "hoert":
        print(f"{G}  ● Ich hoere zu.{RST}", flush=True)
    elif zustand == "hotword":
        print(f"{Y}  ○ Ich hoere nicht zu — sage \"{zusatz or 'comtux'}\", "
              f"dann hoere ich.{RST}", flush=True)
    elif zustand == "pausiert":
        print(f"{Y}  ○ Ich hoere nicht zu (pausiert).{RST}", flush=True)
    elif zustand == "beendet":
        print(f"{Y}  ○ Ich hoere nicht mehr zu.{RST}", flush=True)


def geraet_nach_name(suche: str):
    """Index des Aufnahmegeraets, dessen Name 'suche' enthaelt — sonst None.

    Bevorzugt wird ein Geraet, das wirklich einen Eingang hat. Bei mehreren
    Treffern gewinnt der erste; "papalook AF 925" trifft damit sowohl
    "papalook AF 925: USB Audio (hw:3,0)" als auch "papalook AF 925 Pro".
    """
    suche = (suche or "").strip().lower()
    if not suche:
        return None
    try:
        geraete = sd.query_devices()
    except Exception:
        return None
    for i, d in enumerate(geraete):
        if d.get("max_input_channels", 0) > 0 and suche in d["name"].lower():
            return i
    return None


# ------------------------------------------------------------------------------
# SoX (rec) als zweiter Weg zum Mikrofon
# ------------------------------------------------------------------------------
# Warum ueberhaupt: PortAudio kann nicht jedes Geraet anfassen — auf diesem
# Rechner sind 12 von 23 nutzbar, der Rest wird uebersprungen, weil die
# JACK-Anbindung den Prozess sonst mit einem Speicherzugriffsfehler beendet
# (siehe geraet_ist_sicher). SoX laeuft als eigener Prozess: stuerzt es ab,
# stirbt nur dieses Kind, nicht COMTUX. Damit lassen sich Geraete messen und
# notfalls benutzen, die PortAudio verweigert.
#
# Geprueft am 10.10.2026 mit SoX_ng 14.8.0.1 — zwei Dinge sind anders, als
# man erwartet:
#   * "-b 16" ist NICHT universell. Das Studio 1824c lehnt es ab
#     ("can't encode 16-bit Signed Integer PCM") und rec faellt dann
#     stillschweigend auf 'default' zurueck — man misst das falsche Geraet.
#     Darum wird das Format beim Aufnehmen NICHT erzwungen, sondern
#     hinterher mit sox umgerechnet.
#   * Ein Geraet, das COMTUX gerade benutzt, ist fuer SoX gesperrt
#     ("Device or resource busy"). Parallel messen geht nur ueber PipeWire,
#     nicht ueber hw:X,Y.
SOX_ZIEL_RATE = 16000          # was Whisper erwartet


def sox_verfuegbar() -> str:
    """Version von SoX, oder "" wenn rec/sox fehlen."""
    from shutil import which
    if not (which("rec") and which("sox")):
        return ""
    try:
        r = subprocess.run(["sox", "--version"], capture_output=True,
                           text=True, timeout=5)
        teile = r.stdout.strip().split()
        return teile[-1] if teile else "unbekannt"
    except Exception:
        return ""


def sox_aufnehmen(sekunden: float, ziel: str, alsa_geraet: str = "",
                  still: bool = False, kanal: int = 1) -> bool:
    """Nimmt mit rec auf und legt das Ergebnis als 16 kHz Mono WAV ab.

    alsa_geraet leer  → Standardgeraet des Soundsystems.
    alsa_geraet z. B. "hw:1,0" → genau diese Karte.

    Das Aufnahmeformat wird bewusst offen gelassen und erst danach
    umgerechnet: erzwingt man 16 Bit, lehnen manche Interfaces die
    Aufnahme ab und rec nimmt unbemerkt ein anderes Geraet.
    """
    roh = ziel + ".roh.wav"
    if alsa_geraet:
        # Wichtig: "sox -t alsa <geraet> <ziel>" — bei "rec -t alsa <geraet>"
        # gilt das als AUSGABE-Format, rec nimmt dann stillschweigend das
        # Standardgeraet und man misst das falsche. Geprueft am 10.10.2026.
        # 48000/24 Bit, weil Interfaces wie das Studio 1824c kein 16 Bit
        # koennen; umgerechnet wird unten.
        befehl = ["sox", "-q", "-r", "48000", "-b", "24",
                  "-t", "alsa", alsa_geraet, roh]
        if kanal > 1:
            # Ohne das mittelt sox alle Kanaele zusammen: ein Signal auf
            # einem von 18 Eingaengen kommt dann nur mit einem Achtzehntel
            # seiner Staerke an und gilt als Stille.
            befehl += ["remix", str(kanal)]
        befehl += ["trim", "0", str(sekunden)]
    else:
        befehl = ["rec", "-q", "-c", "1", roh, "trim", "0", str(sekunden)]
    try:
        r = subprocess.run(befehl, capture_output=True, text=True,
                           timeout=sekunden + 15)
        if r.returncode != 0 or not os.path.exists(roh):
            # still=True beim Messen: dort wird der Grund schon im Urteil
            # genannt ("nicht messbar — die Karte ist belegt"), eine zweite
            # Fehlerzeile daneben verwirrt nur.
            if not still:
                melde = (r.stderr or "").strip().splitlines()
                print(f"{Y}  SoX-Aufnahme fehlgeschlagen: "
                      f"{melde[0][:90] if melde else 'kein Grund genannt'}"
                      f"{RST}", flush=True)
            return False
        # Umrechnen auf das, was Whisper braucht.
        u = subprocess.run(["sox", roh, "-r", str(SOX_ZIEL_RATE),
                            "-c", "1", "-b", "16", "-e", "signed-integer",
                            ziel],
                           capture_output=True, text=True, timeout=30)
        return u.returncode == 0 and os.path.exists(ziel)
    except subprocess.TimeoutExpired:
        if not still:
            print(f"{Y}  SoX hat zu lange gebraucht{RST}", flush=True)
        return False
    except Exception as e:
        if not still:
            print(f"{Y}  SoX nicht ausfuehrbar ({e}){RST}", flush=True)
        return False
    finally:
        try:
            os.unlink(roh)
        except OSError:
            pass


def sox_pegel(alsa_geraet: str = "", sekunden: float = 1.0,
              kanal: int = 1) -> float:
    """Spitzenpegel eines Geraets, gemessen ueber SoX. -1.0 = nicht messbar.

    Damit lassen sich auch die Geraete pruefen, die PortAudio nicht
    anfassen darf — genau die, die im Bericht sonst leer bleiben.
    """
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        ziel = f.name
    try:
        if not sox_aufnehmen(sekunden, ziel, alsa_geraet, still=True,
                             kanal=kanal):
            return -1.0
        r = subprocess.run(["sox", ziel, "-n", "stat"],
                           capture_output=True, text=True, timeout=20)
        for zeile in (r.stderr or "").splitlines():
            if "Maximum amplitude" in zeile:
                return abs(float(zeile.split(":")[1].strip()))
        return -1.0
    except Exception:
        return -1.0
    finally:
        try:
            os.unlink(ziel)
        except OSError:
            pass


# Quelle, ueber die COMTUX gerade durch PipeWire aufnimmt. Leer = der
# alte Weg direkt ueber ALSA.
ACTIVE_PW_QUELLE: str = ""
ACTIVE_PW_KANAELE: int = 0


def _karten_kuerzel() -> dict:
    """Karten-Kuerzel auf Kartennummer, aus /proc/asound/cards.

    ALSA nennt dieselbe Karte auf zwei Arten:
        hw:3,0      Kartennummer  (arecord, config.json)
        hw:USB,0    Kartenkuerzel (PipeWire, api.alsa.path)
    Am 13.10.2026 hat genau das den PipeWire-Weg verhindert: COMTUX
    suchte "hw:3,0", PipeWire bot "hw:USB,0" an, der Vergleich traf nie
    — und COMTUX nahm den alten ALSA-Weg mit einem Geraet, das nichts
    lieferte.
    """
    zuordnung = {}
    try:
        with open("/proc/asound/cards", encoding="utf-8") as f:
            for zeile in f:
                t = re.match(r"\s*(\d+)\s*\[([^\]]+)\]", zeile)
                if t:
                    zuordnung[t.group(2).strip()] = t.group(1)
    except Exception:
        pass
    return zuordnung


def hw_vereinheitlichen(hw: str) -> str:
    """"hw:USB,0" und "hw:3,0" auf dieselbe Schreibweise bringen."""
    t = re.match(r"hw:([^,]+)(,.*)?$", (hw or "").strip())
    if not t:
        return hw or ""
    karte, rest = t.group(1), t.group(2) or ",0"
    if not karte.isdigit():
        karte = _karten_kuerzel().get(karte, karte)
    return f"hw:{karte}{rest}"


def pipewire_eingaenge() -> list:
    """Echte Mikrofon-Eingaenge mit ALSA-Zuordnung und Kanalzahl.

    Rueckgabe: [(quellname, "hw:1,0", kanaele), ...]

    Gelesen wird aus 'pactl list sources'. Das oeffnet kein Geraet und
    geht deshalb auch dann, wenn die Karte gerade benutzt wird.

    Zwei Arten von Quellen fliegen raus, beide am 13.10.2026 auf diesem
    Rechner angetroffen:

      * Monitore ("Monitor of ...") sind der Mitschnitt der
        Lautsprecher. Wer da zuhoert, transkribiert YouTube statt den
        Menschen.
      * Schleifenschaltungen (snd_aloop) sind virtuelle Kabel. Auf
        diesem Rechner stand die Schleifenschaltung sogar als
        STANDARD-Eingabequelle mit 115 Prozent — COMTUX haette dort
        seine eigene Sprachausgabe gehoert und sich selbst zugehoert.
        Das ist besonders tueckisch, weil so eine Quelle beim
        Durchmessen laut ist und jeden Vergleich gewinnt.

    Beide Bauarten von Interface kommen vor und muessen gehen:
      * PreSonus Studio 1824c -> EINE Quelle mit 18 Kanaelen
      * Focusrite Scarlett Solo -> ZWEI getrennte Quellen (Mic1, Mic2)
        mit je einem Kanal und demselben api.alsa.path
    Darum wird jede Quelle einzeln gefuehrt, auch wenn sich mehrere
    denselben ALSA-Pfad teilen.
    """
    try:
        r = subprocess.run(["pactl", "list", "sources"],
                           capture_output=True, text=True, timeout=8)
    except Exception:
        return []

    gefunden = []
    klasse = treiber = ""                 # Eigenschaften der laufenden Quelle

    def merken(name, hw, kanaele, beschreibung):
        nonlocal klasse, treiber
        if not (name and hw and kanaele):
            return
        kleinschrift = (name + " " + beschreibung).lower()
        if ".monitor" in name or "monitor of" in kleinschrift:
            return
        if "snd_aloop" in kleinschrift or "schleifenschaltung" in kleinschrift:
            return
        if "loopback" in kleinschrift:
            return
        # Hauptauftrag 3 (11.11.2026): zusaetzlich die Eigenschaften, die
        # PipeWire selbst setzt (device.class, alsa.driver_name). Ein
        # Anzeigename ist frei waehlbar — KDE "Geraete umbenennen" hatte am
        # 10.11.2026 die snd_aloop-Schleife "Presonus Studio 1824c" genannt.
        # Die Namensfilter oben bleiben fuer Quellen ohne Eigenschaften.
        if klasse == "monitor" or treiber == "snd_aloop":
            return
        _PW_BESCHREIBUNG[name] = beschreibung
        gefunden.append((name, hw_vereinheitlichen(hw), kanaele))

    name = hw = beschreibung = klasse = treiber = ""
    kanaele = 0
    for zeile in r.stdout.splitlines():
        z = zeile.strip()
        if z.startswith("Source #"):
            merken(name, hw, kanaele, beschreibung)
            name = hw = beschreibung = klasse = treiber = ""
            kanaele = 0
        elif z.startswith("device.class"):
            klasse = z.split("=", 1)[1].strip().strip('"')
        elif z.startswith("alsa.driver_name"):
            treiber = z.split("=", 1)[1].strip().strip('"')
        elif z.startswith("Name:"):
            name = z.split(":", 1)[1].strip()
        elif z.startswith("Description:") or z.startswith("Beschreibung:"):
            beschreibung = z.split(":", 1)[1].strip()
        elif z.startswith("Sample Specification:"):
            t = re.search(r"(\d+)ch", z)
            kanaele = int(t.group(1)) if t else 0
        elif z.startswith("api.alsa.path"):
            hw = z.split("=", 1)[1].strip().strip('"')
    merken(name, hw, kanaele, beschreibung)
    return gefunden


# Klartextname je PipeWire-Quelle, gefuellt von pipewire_eingaenge().
# Die interne Kennung sagt zu wenig: beim Focusrite Scarlett Solo
# heissen BEIDE Eingaenge intern "Mic1"/"Mic2", erst die Beschreibung
# unterscheidet "Input 1 Mic" von "Input 2 Inst/Line".
_PW_BESCHREIBUNG: dict = {}


# ------------------------------------------------------------------------------
# ZUSTANDSDIAGNOSE (Ebene A, Hauptauftrag 2, 11.11.2026)
#
# Vor jeder Pegeldeutung werden Tatsachen gemessen: Ist die Quelle da? Ist sie
# stumm? Steht ihr Knoten auf Fehler? Passt ihre Rate zum PipeWire-Takt? Ist
# sie eine Wiedergabe-Monitorquelle? Erst wenn keine dieser Ursachen vorliegt,
# darf ein Pegel als "kein Signal" gedeutet werden.
#
# Herkunft: per Kopie aus tux_mic_studio.py (gleicher Urheber), Funktionen
# quellen_pactl, _rate_aus_spec, graph_lesen (Zustand/Fehler/Takt),
# geraete_fehler — angepasst, kein Import. Keines der dort belegten Risiken
# (USB-Reset, Modul-Index, Wiederherstellung, Waechter-Sperre) ist enthalten:
# dieser Block liest nur, er schaltet nichts.
# Nur Argumentlisten, nie Shell, immer Timeout. Kein Geraetename, kein Kanal.
# ------------------------------------------------------------------------------
class AudioBefehlsFehler(RuntimeError):
    """Ein Systemwerkzeug fehlt, scheitert oder antwortet nicht rechtzeitig."""


def _audio_lauf(argumente, timeout=5.0) -> str:
    """Argumentliste ohne Shell ausfuehren; stdout oder AudioBefehlsFehler."""
    import shutil as _shutil
    if _shutil.which(argumente[0]) is None:
        raise AudioBefehlsFehler(f"{argumente[0]} ist nicht installiert")
    try:
        r = subprocess.run(list(argumente), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise AudioBefehlsFehler(f"{argumente[0]} antwortet nicht ({timeout:.0f} s)")
    except OSError as e:
        raise AudioBefehlsFehler(f"{argumente[0]}: {e}")
    if r.returncode != 0:
        raise AudioBefehlsFehler((r.stderr or r.stdout or "").strip()[:200] or f"{argumente[0]} meldet Fehler {r.returncode}")
    return r.stdout


def _rate_aus_spec(spec) -> int | None:
    """'s32le 18ch 48000Hz' -> 48000; sonst None."""
    m = re.search(r"(\d+)\s*Hz", str(spec or ""))
    return int(m.group(1)) if m else None


def audio_quellen_zustand() -> list:
    """Alle Quellen aus 'pactl -f json list sources' mit Tatsachen je Quelle.

    Rueckgabe je Quelle: dict(name, beschreibung, kanaele, positionen, rate,
    stumm, monitor, zustand). 'monitor' kommt aus device.class oder dem
    Namensende '.monitor', nicht aus Anzeigenamen. Bei Fehler: AudioBefehlsFehler.
    """
    roh = _audio_lauf(["pactl", "-f", "json", "list", "sources"])
    try:
        daten = json.loads(roh)
    except json.JSONDecodeError as e:
        raise AudioBefehlsFehler(f"pactl lieferte kein JSON: {e}")
    aus = []
    for q in daten if isinstance(daten, list) else []:
        name = str(q.get("name", "")).strip()
        if not name:
            continue
        props = q.get("properties") or {}
        positionen = [t.strip() for t in str(q.get("channel_map") or "").split(",") if t.strip()]
        aus.append({
            "name": name,
            "beschreibung": str(q.get("description") or props.get("node.nick") or name).strip(),
            "kanaele": len(positionen) or None,
            "positionen": positionen,
            "rate": _rate_aus_spec(q.get("sample_specification")),
            "stumm": bool(q.get("mute", False)),
            "monitor": str(props.get("device.class", "")) == "monitor" or name.endswith(".monitor"),
            "zustand": str(q.get("state") or "").upper(),
        })
    return aus


def audio_graph_zustand() -> dict:
    """Aus EINEM pw-dump: {'knoten': {node.name: (zustand, fehlertext)}, 'takt': Hz oder None}
    fuer Audio/Source-Knoten. Ohne pw-dump: AudioBefehlsFehler."""
    roh = _audio_lauf(["pw-dump"], timeout=10.0)
    try:
        daten = json.loads(roh)
    except json.JSONDecodeError as e:
        raise AudioBefehlsFehler(f"pw-dump lieferte kein JSON: {e}")
    knoten, takt = {}, None
    for obj in daten if isinstance(daten, list) else []:
        typ = str(obj.get("type", ""))
        info = obj.get("info") or {}
        props = info.get("props") or {}
        if typ.endswith(":Node") and str(props.get("media.class", "")) == "Audio/Source" and props.get("node.name"):
            knoten[str(props["node.name"])] = (str(info.get("state") or ""), str(info.get("error") or ""))
        elif typ.endswith(":Metadata") and str((obj.get("props") or props).get("metadata.name")) == "settings":
            werte = {str(m.get("key")): m.get("value") for m in (obj.get("metadata") or []) if isinstance(m, dict)}
            for schluessel in ("clock.force-rate", "clock.rate"):
                try:
                    if int(werte.get(schluessel) or 0) > 0:
                        takt = int(werte[schluessel]); break
                except (TypeError, ValueError):
                    pass
    return {"knoten": knoten, "takt": takt}


def quelle_zustand(name: str, quellen=None, graph=None) -> dict:
    """Tatsachen zu EINER Quelle. name = PipeWire-Name oder Anzeigename (Teilstring).

    Rueckgabe: dict(gefunden, name, beschreibung, stumm, monitor, zustand,
    fehler, rate, takt, rate_konflikt, gemessen). gemessen=False heisst:
    pactl/pw-dump nicht verfuegbar — dann gilt der alte Pegelweg, nichts wird erfunden.
    """
    z = {"gefunden": False, "name": name, "beschreibung": name, "stumm": False, "monitor": False,
         "zustand": "", "fehler": "", "rate": None, "takt": None, "rate_konflikt": False, "gemessen": False}
    try:
        quellen = audio_quellen_zustand() if quellen is None else quellen
    except AudioBefehlsFehler:
        return z
    z["gemessen"] = True
    such = str(name or "").lower()
    # Exakter Name zuerst; ein Teilstring nur ueber Nicht-Monitorquellen, sonst
    # traefe "Studio 1824c Pro" zuerst "Monitor of Studio 1824c Pro".
    treffer = next((q for q in quellen if q["name"] == name), None) or \
              next((q for q in quellen if such and not q["monitor"]
                    and (such in q["name"].lower() or such in q["beschreibung"].lower())), None)
    if treffer is None:
        return z
    z.update(gefunden=True, name=treffer["name"], beschreibung=treffer["beschreibung"],
             stumm=treffer["stumm"], monitor=treffer["monitor"], zustand=treffer["zustand"], rate=treffer["rate"])
    try:
        graph = audio_graph_zustand() if graph is None else graph
    except AudioBefehlsFehler:
        return z
    zustand, fehler = graph["knoten"].get(treffer["name"], ("", ""))
    if zustand:
        z["zustand"] = zustand.upper()
    z["fehler"] = fehler
    z["takt"] = graph.get("takt")
    z["rate_konflikt"] = bool(z["rate"] and z["takt"] and int(z["rate"]) != int(z["takt"]))
    return z


def zustand_ursache(z: dict):
    """Gemessene Ursache fuer "kein Signal" oder None, wenn keine vorliegt.

    Rueckgabe (kennung, satz). Saetze VORLAEUFIG — Wortlaut entscheidet Heiko.
    Reihenfolge: fehlt > Monitor > Fehler > stumm > Rate. Keine Ursache heisst:
    Quelle da, nicht stumm, kein Fehler, Rate passt — erst dann darf der Pegel
    gedeutet werden (Gain/Phantomspeisung-Hinweis).
    """
    if not z.get("gemessen"):
        return None
    b = z.get("beschreibung") or z.get("name") or "das Mikrofon"
    if not z.get("gefunden"):
        return "fehlt", f"{b} ist nicht vorhanden. Ist es angesteckt und eingeschaltet?"
    if z.get("monitor"):
        return "monitor", f"{b} ist eine Wiedergabe-Monitorquelle, kein Mikrofon."
    if z.get("zustand") == "ERROR" or z.get("fehler"):
        return "fehler", f"{b} startet nicht: {z.get('fehler') or 'Fehlerzustand'}."
    if z.get("stumm"):
        return "stumm", f"{b} ist stummgeschaltet."
    if z.get("rate_konflikt"):
        return "rate", (f"{b} laeuft mit {z['rate']/1000:g} kHz, PipeWire mit {z['takt']/1000:g} kHz. "
                        f"Kartenprofil pruefen.")
    return None


# Letzter gemessener Zustand — eine Quelle fuer Terminal, HOEREN (ueber gui) und Web-Monitor.
MIKRO_ZUSTAND: dict = {"kennung": "", "text": "", "quelle": "", "zeit": ""}
_MIKRO_URSACHE_GESAGT = [""]     # Kennung der zuletzt angesagten Ursache; gleiche Ursache nicht wiederholen


def mikro_zustand_merken(kennung: str, text: str, quelle: str) -> None:
    MIKRO_ZUSTAND.update(kennung=kennung or "", text=text or "", quelle=quelle or "",
                         zeit=datetime.now().isoformat(timespec="seconds"))


def mikro_ursache_pruefen(gui=None, name: str = "") -> bool:
    """Misst den Zustand der aktiven Quelle. Liegt eine Ursache vor: ueberall
    melden (Terminal, gui.add_log/set_status, Web-Monitor ueber MIKRO_ZUSTAND)
    und True zurueckgeben — der Aufrufer deutet dann KEINEN Pegel.
    Ohne Ursache: Zustand 'ok' merken, False zurueckgeben."""
    quelle = ACTIVE_PW_QUELLE or name or str(ACTIVE_AUDIO_DEVICE_NAME or "")
    z = quelle_zustand(quelle)
    ursache = zustand_ursache(z)
    if ursache is None:
        mikro_zustand_merken("ok" if z.get("gemessen") else "ungeprueft",
                             "" if z.get("gemessen") else "Zustand nicht messbar (pactl/pw-dump fehlen)",
                             z.get("name") or quelle)
        return False
    kennung, satz = ursache
    mikro_zustand_merken(kennung, satz, z.get("name") or quelle)
    print(f"{Y}  Mikrofon-Zustand: {satz}{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, satz)
        _status = getattr(gui, "set_status", None)
        if callable(_status):
            gui_spaeter(gui, _status, f"Mikrofon: {satz[:60]}", "#ff9900")
    if _MIKRO_URSACHE_GESAGT[0] != kennung:
        _MIKRO_URSACHE_GESAGT[0] = kennung
        ansage(satz, gui)
        audiohilfe_aktualisieren(gui)      # Hauptauftrag 4: naechster Schritt, einmal je Ursache
    return True


def mikrofon_wie_kde() -> bool:
    """Soll COMTUX das Mikrofon nehmen, das in KDE eingestellt ist?

    Fehlt der Schluessel, gilt er als AN. Eine Konfiguration von vor
    dem 24.10.2026 kennt ihn nicht, und das Naheliegende soll ohne
    Zutun passieren.
    """
    return bool(APPCONFIG.get("mikrofon_wie_kde", True))


# Die Standardquelle wechselt selten; gefragt wird trotzdem oft.
_kde_quelle_merk = {"wann": 0.0, "name": ""}
# Welcher KDE-Quelle COMTUX zuletzt gefolgt ist.
_kde_gefolgt = {"name": ""}
KDE_QUELLE_CACHE_S = 2.0
# So oft sieht der Loop nach, ob in KDE umgestellt wurde.
KDE_WECHSEL_ABSTAND_S = 3.0
_kde_wechsel_zuletzt = 0.0


def kde_standardquelle() -> str:
    """Das Mikrofon, das in KDE eingestellt ist. "" wenn unbekannt.

    GELESEN, NIE GESETZT. Das ist der ganze Punkt dieser Funktion.
    COMTUX rief bis zum 24.10.2026 "pactl set-default-source" und
    stellte damit die Wahl des Benutzers um — Heiko: "COMTUX stellt
    beim Start die KDE-Quelle auf papalook zurueck. Das muss weg."

    Es war nicht nur unhoeflich, es war die Ursache des Live-Tests vom
    selben Morgen: im Fenster stand "Studio 1824c Pro", gehoert wurde
    das heruntergedrehte papalook, und jede Aufnahme fiel mit RMS
    0.0003 bis 0.009 durch min_aufnahme_rms. Auf dem 1824c lagen zur
    selben Zeit RMS 0.0905 und Spitze 1.0000 an.
    """
    jetzt = time.time()
    if jetzt - _kde_quelle_merk["wann"] < KDE_QUELLE_CACHE_S:
        return _kde_quelle_merk["name"]

    name = ""
    try:
        r = subprocess.run(["pactl", "info"], capture_output=True,
                           text=True, timeout=5)
        for zeile in (r.stdout or "").splitlines():
            if zeile.startswith("Default Source:"):
                name = zeile.split(":", 1)[1].strip()
                break
    except Exception:
        name = ""

    # Der Mitschnitt der Lautsprecher ist keine Mikrofonquelle. Stuende
    # er als Standard, hoerte COMTUX sich selbst zu — dieselbe Falle,
    # gegen die pipewire_eingaenge() die Monitore aussortiert.
    if name.endswith(".monitor"):
        name = ""

    _kde_quelle_merk.update({"wann": jetzt, "name": name})
    return name


def kde_wechsel_pruefen() -> bool:
    """Hat sich die KDE-Standardquelle geaendert? Dann umschalten.

    Gibt True zurueck, wenn ein Wechsel angestossen wurde.

    Angestossen wird ueber EINSTELLUNG_NEU — derselbe Weg, den auch der
    Speichern-Knopf geht. Der Loop hat den ganzen Umschaltcode schon
    (Stream schliessen, Weg neu waehlen, Kopfzeile nachziehen,
    Pegelpruefung); hier wird er nur ausgeloest. Ein zweiter Umschaltweg
    waere ein zweiter Ort zum Kaputtgehen.
    """
    global _kde_wechsel_zuletzt
    if not mikrofon_wie_kde():
        return False
    jetzt = time.time()
    if jetzt - _kde_wechsel_zuletzt < KDE_WECHSEL_ABSTAND_S:
        return False
    _kde_wechsel_zuletzt = jetzt

    neu = kde_standardquelle()
    if not neu:
        return False
    alt = _kde_gefolgt["name"]
    _kde_gefolgt["name"] = neu
    if not alt or alt == neu:
        # Beim ersten Blick gibt es nichts zu vergleichen. Wuerde hier
        # umgeschaltet, liefe bei jedem Start ein Geraetewechsel an,
        # der gar keiner ist.
        return False
    print(f"{C}  In KDE steht jetzt eine andere Aufnahmequelle — "
          f"ich wechsle mit.{RST}", flush=True)
    EINSTELLUNG_NEU.set()
    return True


def gewuenschtes_geraet() -> str:
    """Welches Mikrofon COMTUX nehmen soll — als Namensstueck.

    Drei Quellen, in dieser Reihenfolge:

      1. Die KDE-Standardquelle, wenn "wie KDE" an ist (der Standard).
         Zurueck kommt der volle Quellname; pipewire_weg_waehlen()
         sucht damit genau diese Quelle und keine andere.
      2. audio_quelle aus config.json — die feste Wahl.
      3. audio_device_name, gekuerzt. Den Schluessel gibt es laenger
         als audio_quelle (seit vor dem 13.10.2026); eine aeltere
         Konfiguration soll weiter gelten, sonst muesste jeder sein
         Mikrofon noch einmal auswaehlen.

    WARUM 2 und 3 auch bei "wie KDE" stehen bleiben: Heikos Auflage am
    24.10.2026 woertlich — "audio_quelle / audio_device_name /
    audio_device bei 'wie KDE' NICHT leeren, nur nicht nutzen. Meine
    feste Wahl bleibt als Rueckfall erhalten." Genau so ist es hier:
    gibt pactl keine Auskunft, greift wieder die gespeicherte Wahl,
    statt COMTUX taub zu lassen.
    """
    if mikrofon_wie_kde():
        kde = kde_standardquelle()
        if kde:
            return kde

    wunsch = str(APPCONFIG.get("audio_quelle") or "").strip()
    if wunsch:
        return wunsch
    return geraetename_kuerzen(str(APPCONFIG.get("audio_device_name") or ""))


def _eingang_rang(quelle: str) -> int:
    """Wie wahrscheinlich ist an diesem Eingang ein Mikrofon? Hoeher = eher.

    Teilen sich mehrere Quellen denselben ALSA-Pfad, muss COMTUX
    waehlen, ohne dass jemand spricht — und in Stille sagt kein
    Messwert etwas. Das Focusrite Scarlett Solo meldet am 13.10.2026
    zwei Quellen mit identischem "hw:USB,0":

        ...HiFi__Mic2__source   "Scarlett Solo USB Input 2 Inst/Line"
        ...HiFi__Mic1__source   "Scarlett Solo USB Input 1 Mic"

    Die Reihenfolge, in der pactl sie nennt, ist Zufall — "Inst/Line"
    stand vorn. Dort steckt aber die Gitarre, nicht das Mikrofon.
    PipeWire benennt die Eingaenge nach ihrer Bauart, und das ist eine
    verlaesslichere Auskunft als eine Messung im stillen Raum.
    """
    k = (quelle + " " + _PW_BESCHREIBUNG.get(quelle, "")).lower()
    if "inst" in k or "line" in k:
        return 0                       # Instrumenten- oder Line-Eingang
    if "mic" in k or "micro" in k:
        return 2                       # ausdruecklich ein Mikrofoneingang
    return 1


# ------------------------------------------------------------------------------
# QUELLENWAHL (Ebene B, Hauptauftrag 3, 11.11.2026)
#
# Ebene A (oben) misst Tatsachen je Quelle. Hier wird daraus gewaehlt: welche
# Quelle COMTUX wirklich benutzt. Drei Betriebsarten, eine Regel:
#   automatik      — erste brauchbare Quelle in Vorzugsreihenfolge
#   systemstandard — nur die PipeWire-Standardquelle (wie KDE)
#   fest           — nur die in config.json eingestellte Quelle
# Brauchbar heisst: vorhanden, kein Monitor, kein Fehlerzustand, nicht stumm,
# Takt passt (zustand_ursache() == None) UND sie liefert beim Anlesen Daten.
# Gewechselt wird nur bei gemessenem Problem, nie bei Stille, und nach einem
# Wechsel 60 s lang nicht noch einmal (sonst pendelt es zwischen zwei Quellen).
# Die Kanalwahl innerhalb einer Quelle bleibt bei _kanal_aus_block().
# ------------------------------------------------------------------------------
BETRIEBSARTEN = ("automatik", "systemstandard", "fest")
TMS_WAHL_DATEI = os.path.expanduser("~/.config/comtux/active_mic.json")
WECHSEL_SPERRE_S = 60.0
_QUELLE_ZULETZT_GUT = [""]        # zuletzt uebernommene Quelle, die Daten lieferte
_WECHSEL_ZULETZT = [0.0]          # Zeitpunkt des letzten echten Wechsels


def betriebsart() -> str:
    """automatik | systemstandard | fest — fehlt oder unbekannt: automatik."""
    art = str(APPCONFIG.get("betriebsart") or "").strip().lower()
    return art if art in BETRIEBSARTEN else "automatik"


def tux_mic_studio_wahl() -> str:
    """Quellname aus ~/.config/comtux/active_mic.json (Tux Mic Studio) oder ""."""
    try:
        with open(TMS_WAHL_DATEI, encoding="utf-8") as f:
            daten = json.load(f)
        if isinstance(daten, dict) and int(daten.get("schema", 0)) == 1:
            return str(daten.get("source_name") or "").strip()
    except (OSError, ValueError, TypeError):
        pass
    return ""


def tux_mic_studio_wahl_setzen(name: str, beschreibung: str = "") -> bool:
    """Ein Chef (11.11.2026, 22:15, Heikos Test): die Wahl im COMTUX-Einstellungsreiter
    schreibt dieselbe Datei wie das Pad in Tux Mic Studio. So gibt es nur EINE
    Stelle, die sagt, welches Mikrofon gilt — vorher zogen config.json und
    active_mic.json 45 s lang abwechselnd an COMTUX."""
    try:
        os.makedirs(os.path.dirname(TMS_WAHL_DATEI), exist_ok=True)
        tmp = TMS_WAHL_DATEI + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"schema": 1, "source_name": str(name), "description": str(beschreibung or name),
                       "set_at": datetime.now().isoformat(timespec="seconds"), "set_by": "comtux"},
                      f, ensure_ascii=False, indent=2)
        os.replace(tmp, TMS_WAHL_DATEI)
        return True
    except OSError as e:
        print(f"{Y}  active_mic.json nicht schreibbar: {e}{RST}", flush=True)
        return False


def _wunsch_quelle() -> str:
    """Welches Mikrofon zurueckgeholt werden darf: in Betriebsart automatik die
    Tux-Mic-Studio-Wahl, sonst (oder ohne Datei) die Wahl aus config.json."""
    return (tux_mic_studio_wahl() if betriebsart() == "automatik" else "") or gewuenschtes_geraet()


def _quelle_passt(name: str, beschreibung: str, wunsch: str) -> bool:
    w = (wunsch or "").strip().lower()
    return bool(w) and (name == wunsch or w in name.lower()
                        or w in (beschreibung or "").lower())


def quellen_kandidaten(quellen=None, graph=None) -> list:
    """Alle Aufnahmequellen mit Befund: [(name, hw, kanaele, grund), ...].
    grund "" = brauchbar nach Ebene A; sonst die Kennung aus zustand_ursache().
    Quellen aus pipewire_eingaenge() ohne Tatsachen (pactl-JSON fehlt oder
    nennt sie nicht) gelten als brauchbar — es wird nichts erfunden.
    Virtuelle Quellen ohne ALSA-Pfad (Kanal-Quellen aus Tux Mic Studio, z. B.
    "sm7db") kommen nur dazu, wenn jemand sie gewaehlt hat oder sie gerade
    die aktive Quelle sind.
    """
    try:
        quellen = audio_quellen_zustand() if quellen is None else quellen
    except AudioBefehlsFehler:
        quellen = []
    try:
        graph = audio_graph_zustand() if graph is None else graph
    except AudioBefehlsFehler:
        graph = {"knoten": {}, "takt": None}
    aus, bekannt = [], set()
    for name, hw, kanaele in pipewire_eingaenge():
        z = quelle_zustand(name, quellen, graph)
        ursache = zustand_ursache(z) if z.get("gefunden") else None
        aus.append((name, hw, kanaele, ursache[0] if ursache else ""))
        bekannt.add(name)
    vorzug = [tux_mic_studio_wahl(), str(APPCONFIG.get("audio_quelle") or ""),
              ACTIVE_PW_QUELLE, _QUELLE_ZULETZT_GUT[0]]   # die aktive bleibt immer Kandidat
    for q in quellen:
        if q["name"] in bekannt or q["monitor"]:
            continue
        if any(_quelle_passt(q["name"], q["beschreibung"], w) for w in vorzug):
            ursache = zustand_ursache(quelle_zustand(q["name"], quellen, graph))
            _PW_BESCHREIBUNG[q["name"]] = q["beschreibung"]
            aus.append((q["name"], "", int(q.get("kanaele") or 1),
                        ursache[0] if ursache else ""))
    return aus


def tms_wechsel_pruefen(gui=None) -> bool:
    """Pad in Tux Mic Studio geklickt (active_mic.json neu geschrieben): sofort
    auf die gewaehlte Quelle, ohne Sperrfrist. Nur in Betriebsart automatik.
    Nachtrag zu Hauptauftrag 3 (11.11.2026, 20:55, OK Heiko): bis dahin las
    COMTUX die TMS-Wahl nur beim Start und bei einem Problem — TMS zeigte
    SM7dB, COMTUX blieb auf dem 18-Kanal-Eingang."""
    if betriebsart() != "automatik":
        return False
    wahl = tux_mic_studio_wahl()
    if not wahl or wahl == ACTIVE_PW_QUELLE:
        return False
    print(f"{C}  Tux Mic Studio hat '{wahl}' gewaehlt — ich wechsle.{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, f"Tux Mic Studio: {wahl} gewaehlt")
    _WECHSEL_ZULETZT[0] = 0.0                 # Nutzerwahl kennt keine Sperrfrist
    return quelle_waehlen_automatisch(gui, "tux-mic-studio")


def _mikrofon_name_aus_satz(text: str) -> str:
    """'wechsel auf das papalook mikrofon' -> 'papalook'."""
    s = falte(text)
    for kw in COMMANDS.get("__mikrofon_wechseln__", []):
        s = s.replace(falte(kw), " ")
    for w in ("mikrofon", "mikro", "das", "den", "dem", "die", "bitte", "jetzt", "auf", "zum", "zu"):
        s = re.sub(r"(?<!\w)" + w + r"(?!\w)", " ", s)
    return re.sub(r"[\s.,!?]+", " ", s).strip()


def mikrofon_wechseln_name(name: str, gui=None) -> bool:
    """Prompt 05 Teil 5: Sprachbefehl 'wechsel auf <Mikrofon>'. Sucht den Namen in
    den brauchbaren Quellen, schreibt dieselbe Datei wie das Pad in Tux Mic Studio
    (ein Chef) und laesst die Quellenwahl den Wechsel machen. Texte VORLAEUFIG."""
    gesucht = _wort_glatt(name)
    if not gesucht:
        ansage("Welches Mikrofon meinst du?", immer=True)      # Antwort auf einen Befehl: immer sprechen
        return True
    kandidaten = quellen_kandidaten()
    treffer = [k for k in kandidaten
               if gesucht in _wort_glatt(k[0]) or gesucht in _wort_glatt(_PW_BESCHREIBUNG.get(k[0], ""))]
    if not treffer:
        from difflib import SequenceMatcher as _SM
        bewertet = sorted(((max(_SM(None, gesucht, _wort_glatt(k[0])).ratio(),
                                _SM(None, gesucht, _wort_glatt(_PW_BESCHREIBUNG.get(k[0], ""))).ratio()), k)
                           for k in kandidaten), key=lambda x: x[0], reverse=True)
        if bewertet and bewertet[0][0] >= 0.6:
            treffer = [bewertet[0][1]]
    if not treffer:
        namen = ", ".join(_PW_BESCHREIBUNG.get(k[0]) or k[0] for k in kandidaten) or "keines"
        ansage(f"Kein Mikrofon namens {name}. Ich kenne: {namen}.", immer=True)
        print(f"{Y}  Mikrofon '{name}' nicht gefunden ({namen}){RST}", flush=True)
        return True
    quelle, _hw, _k, grund = treffer[0]
    klar = _PW_BESCHREIBUNG.get(quelle) or quelle
    if grund:
        speak(f"{klar} ist gerade nicht brauchbar: {grund}.")
        return True
    if quelle == ACTIVE_PW_QUELLE:
        speak(f"Ich hoere schon auf {klar}.")
        return True
    tux_mic_studio_wahl_setzen(quelle, klar)
    _WECHSEL_ZULETZT[0] = 0.0
    if gui:
        gui_spaeter(gui, gui.add_log, f"Sprachbefehl: Mikrofon {klar}")
    if not quelle_waehlen_automatisch(gui, "sprachbefehl"):
        speak(f"{klar} liefert gerade keine Daten.")
    return True


# ------------------------------------------------------------------------------
# KI-KERN (Prompt 05 Teil 5, 11.11.2026, Heiko: "alles lokal, mit KI-Modell")
#
# Jeder Satz nach dem Weckwort geht an das lokale Modell. Es bekommt, was ein
# Mensch auch wuesste: den Befehlskatalog, die offenen Fenster, die laufenden
# Programme, die Mikrofone, Datum/Uhrzeit und die letzten fuenf Austausche.
# Es antwortet mit JSON. Ausgefuehrt wird ausschliesslich ueber die vorhandenen
# Wege (execute_command mit Tabelle, Fensterweg mit Rueckfrage, wetter_sagen,
# Quellenwahl) — das Modell hat keinen Shell-Zugriff. Antwortet es nicht, gilt
# die Tabelle wie bisher, damit COMTUX nie taub ist.
# ------------------------------------------------------------------------------
KI_VERLAUF: list = []            # [(gesagt, ergebnis)], hoechstens KI_VERLAUF_MAX
KI_VERLAUF_MAX = 5
KI_ABSICHTEN = ("befehl", "schliessen", "oeffnen", "wetter", "mikrofon", "frage", "nichts")
KI_WETTER_TAGE = ("heute", "morgen", "uebermorgen", "drei_tage", "zwei_tage", "wochenende")
KI_SYSTEM = (
    "Du bist COMTUX, ein lokaler deutscher Sprachassistent auf Linux. Du antwortest NUR mit einem JSON-Objekt "
    'mit genau diesen Feldern: "absicht", "befehl", "ziel", "antwort". '
    "absicht ist eines von: befehl, schliessen, oeffnen, wetter, mikrofon, frage, nichts.\n"
    "- befehl: der Nutzer will etwas aus dem Katalog; befehl = der Katalogsatz woertlich.\n"
    "- oeffnen / schliessen: ein Programm oder Fenster; ziel = sein Name aus Katalog oder Fensterliste.\n"
    "- wetter: ziel = heute | morgen | uebermorgen | zwei_tage (morgen und uebermorgen) | drei_tage | wochenende. "
    "Eine Nachfrage wie 'und uebermorgen?' nach einer Wetterfrage ist wieder wetter.\n"
    "- mikrofon: ziel = Name des gewuenschten Mikrofons, oder 'welches' bei der Frage, welches gerade hoert.\n"
    "- frage: Wissensfrage; antwort = die Antwort in einem Satz.\n"
    "- nichts: kein Auftrag an COMTUX (Erzaehlung, Gespraech mit anderen).\n"
    "Beispiele:\n"
    '"oeffne firefox" -> {"absicht":"oeffnen","befehl":"","ziel":"firefox","antwort":""}\n'
    '"musik pause" -> {"absicht":"befehl","befehl":"musik pause","ziel":"","antwort":""}\n'
    '"schliesse warentie einstellungen" (Fenster: variety: Variety-Einstellungen) -> {"absicht":"schliessen","befehl":"","ziel":"Variety-Einstellungen","antwort":""}\n'
    '"mach das fenster mit den bildern zu" (Fenster: gwenview: Bilder) -> {"absicht":"schliessen","befehl":"","ziel":"gwenview","antwort":""}\n'
    '"wie wird das wetter" -> {"absicht":"wetter","befehl":"","ziel":"heute","antwort":""}\n'
    '"wie wird das wetter morgen" -> {"absicht":"wetter","befehl":"","ziel":"morgen","antwort":""}\n'
    '"und uebermorgen?" (davor Wetter) -> {"absicht":"wetter","befehl":"","ziel":"uebermorgen","antwort":""}\n'
    '"wechsel auf papalook" -> {"absicht":"mikrofon","befehl":"","ziel":"papalook","antwort":""}\n'
    '"welches mikrofon hoerst du gerade ab" -> {"absicht":"mikrofon","befehl":"","ziel":"welches","antwort":""}\n'
    '"ich habe gestern telefoniert" -> {"absicht":"nichts","befehl":"","ziel":"","antwort":""}\n'
    '"wer hat linux erfunden" -> {"absicht":"frage","befehl":"","ziel":"","antwort":"Linus Torvalds, 1991."}\n'
    "Nie etwas erfinden, das nicht in Katalog oder Listen steht."
)


def ki_kern_aktiv() -> bool:
    return bool(APPCONFIG.get("ki_kern", True)) and ollama_aktiv()


def ki_katalog() -> str:
    """Befehlskatalog, wie ein Mensch ihn sagt: der erste Alias je Befehl. Die
    Schluessel selbst (z. B. 'firefox &', 'playerctl pause') bekommt das Modell
    nicht zu sehen — es waehlt einen Satz, COMTUX fuehrt ihn ueber die Tabelle aus."""
    zeilen = []
    for name, aliases in COMMANDS.items():
        if name.startswith("__") and name not in ("__alle_schliessen__",):
            continue
        erster = next((a for a in aliases if isinstance(a, str)), "")
        if erster:
            zeilen.append(erster)
    return "; ".join(zeilen)


def ki_lage() -> dict:
    """Was gerade ist: Fenster, Programme, Mikrofone, Zeit. Fehlende Werkzeuge = leere Listen."""
    wortschatz_laufend()                                  # fuellt den Fenster-Cache (60 s)
    fenster = [f"{f.get('klasse', '').split('.')[-1]}: {str(f.get('titel', ''))[:50]}"
               for f in _WORTSCHATZ_LAUFEND.get("fenster", [])][:25]
    try:
        programme = [e["name"] for e in laufende_programme()]
    except Exception:
        programme = []
    try:
        mikros = [(_PW_BESCHREIBUNG.get(n) or n) + ("" if not g else f" ({g})") for n, _h, _k, g in quellen_kandidaten()]
    except Exception:
        mikros = []
    return {"fenster": fenster, "programme": programme, "mikrofone": mikros,
            "aktiv": str(ACTIVE_AUDIO_DEVICE_NAME or ""),
            "zeit": datetime.now().strftime("%A %d.%m.%Y")}


def _ki_anfrage(text: str, system: str, verlauf: list) -> dict:
    """Ein /api/chat-Aufruf, JSON zurueck. {} bei Fehler oder Zeitueberschreitung."""
    try:
        import comtux_ollama as _om
    except Exception:
        return {}
    ocfg = APPCONFIG.get("ollama") or {}
    modell = str(ocfg.get("modell") or _om.OLLAMA_MODEL)
    timeout = max(float(ocfg.get("timeout", 8) or 8), 30.0)   # erster Satz nach dem Start braucht laenger
    nachrichten = [{"role": "system", "content": system}]
    for gesagt, ergebnis in verlauf:
        nachrichten.append({"role": "user", "content": gesagt})
        nachrichten.append({"role": "assistant", "content": ergebnis})
    nachrichten.append({"role": "user", "content": text})
    daten = {"model": modell, "stream": False, "format": "json",
             "keep_alive": ocfg.get("keep_alive", -1), "think": bool(ocfg.get("think", False)),
             "options": {"temperature": 0, "num_predict": 150},
             "messages": nachrichten}
    req = urllib.request.Request(f"{_om.OLLAMA_URL}/api/chat", data=json.dumps(daten).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            antwort = json.load(r)
        roh = (antwort.get("message") or {}).get("content", "")
        d = json.loads(roh)
        return d if isinstance(d, dict) else {}
    except Exception as e:
        print(f"{Y}  KI-Kern: keine Antwort ({type(e).__name__}: {str(e)[:60]}){RST}", flush=True)
        return {}


def ki_verstehen(text: str) -> dict:
    """Satz -> {absicht, befehl, ziel, antwort, dauer}. Leer, wenn das Modell schweigt."""
    lage = ki_lage()
    # Reihenfolge mit Absicht: fester Teil (Regeln, Beispiele, Katalog) zuerst — den
    # gleichen Anfang rechnet Ollama nicht noch einmal; die Lage (wechselt) am Ende.
    system = (KI_SYSTEM + "\nKatalog: " + ki_katalog()
              + "\nOffene Fenster: " + ("; ".join(lage["fenster"]) or "keine")
              + "\nLaufende Programme: " + (", ".join(lage["programme"]) or "keine")
              + "\nMikrofone: " + (", ".join(lage["mikrofone"]) or "keine")
              + f"\nAktives Mikrofon: {lage['aktiv'] or 'unbekannt'}. Datum: {lage['zeit']}.")
    t0 = time.time()
    d = _ki_anfrage(text, system, KI_VERLAUF[-KI_VERLAUF_MAX:])
    if not d:
        return {}
    aus = {"absicht": str(d.get("absicht") or d.get("intent") or "").strip().lower(),
           "befehl": str(d.get("befehl") or d.get("command") or "").strip(),
           "ziel": str(d.get("ziel") or "").strip(),
           "antwort": str(d.get("antwort") or "").strip(),
           "dauer": time.time() - t0}
    if aus["absicht"] not in KI_ABSICHTEN:
        aus["absicht"] = "nichts"
    # Nachregeln (Messung 12.11.2026 00:20, llama3.2 3/11): das Modell fuellt
    # oft 'befehl' oder 'ziel' richtig, setzt aber absicht auf 'nichts'.
    if aus["absicht"] == "nichts":
        stueck = _wort_glatt(aus["befehl"] or aus["ziel"])
        if stueck:
            if any(falte(aus["befehl"]) == falte(a) for al in COMMANDS.values() for a in al if isinstance(a, str)):
                aus["absicht"] = "befehl"
            elif any(stueck in _wort_glatt(_PW_BESCHREIBUNG.get(n) or n) for n, _h, _k, _g in quellen_kandidaten()):
                aus["absicht"], aus["ziel"] = "mikrofon", aus["ziel"] or aus["befehl"]
            elif "wetter" in stueck:
                aus["absicht"] = "wetter"
    return aus


def _ki_merken(gesagt: str, ergebnis: str) -> None:
    KI_VERLAUF.append((gesagt, ergebnis))
    del KI_VERLAUF[:-KI_VERLAUF_MAX]


def ki_befehl(text: str, gui=None) -> bool:
    """KI-Kern: Satz verstehen und ueber die vorhandenen Wege ausfuehren.
    True = erledigt (auch 'nichts' ist erledigt). False = Modell schweigt -> Tabelle."""
    d = ki_verstehen(text)
    if not d:
        return False
    absicht, befehl, ziel, antwort = d["absicht"], d["befehl"], d["ziel"], d["antwort"]
    print(f"{C}  KI ({d['dauer']:.1f}s): {absicht} befehl='{befehl}' ziel='{ziel}'"
          f"{' antwort=' + repr(antwort[:60]) if antwort else ''}{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, f"KI: {absicht} {befehl or ziel}".strip())
    erledigt, ergebnis = False, ""
    if absicht == "befehl" and befehl:
        # Nur ein Satz aus dem Katalog darf laufen: exakt als Alias oder ueber die
        # Tabellensuche gefunden. Alles andere wird genannt, nicht ausgefuehrt.
        bekannt = any(falte(befehl) == falte(a) for al in COMMANDS.values() for a in al if isinstance(a, str))
        schluessel = befehl if bekannt else ""
        if not schluessel:
            gefunden = befehl_finden(befehl)[0]
            schluessel = befehl if gefunden else ""
        if schluessel and befehl_finden(befehl)[0] == "__quit__" and befehl_finden(text)[0] != "__quit__":
            print(f"{Y}  KI wollte COMTUX beenden, der Satz sagt das nicht — nicht ausgefuehrt{RST}", flush=True)
            schluessel = ""
        if schluessel:
            erledigt = bool(execute_command(befehl, gui))      # Tabelle + Schutzliste wie bisher
            ergebnis = f"ausgefuehrt: {befehl}"
        else:
            print(f"{Y}  KI nannte '{befehl}', das steht nicht im Katalog — nicht ausgefuehrt{RST}", flush=True)
    elif absicht in ("schliessen", "oeffnen") and ziel:
        satz = ("schließe " if absicht == "schliessen" else "öffne ") + ziel
        erledigt = bool(execute_command(satz, gui))              # Fensterweg mit Rueckfrage
        ergebnis = satz
    elif absicht == "wetter":
        tag = _wort_glatt(ziel).replace(" ", "_") or "heute"
        # Heikos Test 12.11.2026 03:04: "wie wird das wetter?" -> Modell sagte uebermorgen.
        # Steht im Satz kein Tag, gilt heute — nachpruefbar, nicht geraten.
        _satz = falte(text)
        if not any(w in _satz for w in ("morgen", "übermorgen", "uebermorgen", "tage", "wochenende", "samstag", "sonntag")):
            tag = "heute"
        tag = {"übermorgen": "uebermorgen", "ubermorgen": "uebermorgen", "dreitage": "drei_tage",
               "zweitage": "zwei_tage"}.get(tag, tag)
        if tag not in KI_WETTER_TAGE:
            tag = "heute"
        erledigt = bool(wetter_sagen(tag, text, gui))
        ergebnis = f"wetter {tag}"
    elif absicht == "mikrofon":
        if not ziel or _wort_glatt(ziel) in ("welches", "aktiv", "aktuell"):
            erledigt = bool(mikrofon_ansagen(gui))
            ergebnis = "mikrofon welches"
        else:
            erledigt = bool(mikrofon_wechseln_name(ziel, gui))
            ergebnis = f"mikrofon {ziel}"
    elif absicht == "frage" and antwort:
        speak(antwort)
        if gui:
            gui_spaeter(gui, gui.set_status, antwort[:40], "#00ff88")
            gui_spaeter(gui, gui.add_log, f"⚙ {antwort}")
        erledigt, ergebnis = True, antwort
    elif absicht == "nichts":
        # Nicht 'erledigt': die Tabelle darf noch pruefen, ob doch ein Befehl
        # drinsteckt (Messung 00:20: 'oeffne firefox' kam als nichts zurueck).
        print(f"{DIM}  KI: kein Auftrag — '{text[:60]}' — Tabelle prueft{RST}", flush=True)
        erledigt, ergebnis = False, "kein Auftrag"
    _ki_merken(text, ergebnis or antwort or absicht)
    return erledigt


def ki_vorwaermen() -> None:
    """Modell beim Start in den Speicher holen (sonst wartet der erste Befehl 15-30 s)."""
    if not ki_kern_aktiv():
        return
    def _lauf():
        # Mit der ECHTEN Vorgabe (Katalog, Lage): Ollama behaelt den gleichen Anfang,
        # der erste echte Satz rechnet ihn dann nicht mehr. Heikos Test 12.11.2026
        # 02:30: Vorwaermen mit Kurztext 7 s, danach zweimal Zeitueberschreitung 20 s.
        t0 = time.time()
        d = ki_verstehen("hallo")
        print(f"{DIM}  KI-Kern vorgewaermt in {time.time() - t0:.1f}s"
              f"{'' if d else ' (ohne Antwort)'}{RST}", flush=True)
        KI_VERLAUF.clear()
    Thread(target=_lauf, name="ki-vorwaermen", daemon=True).start()


def _vorzugsliste() -> list:
    """Wunschnamen je Betriebsart, in Reihenfolge."""
    art = betriebsart()
    if art == "fest":
        return [str(APPCONFIG.get("audio_quelle") or "").strip()
                or geraetename_kuerzen(str(APPCONFIG.get("audio_device_name") or ""))]
    if art == "systemstandard":
        return [kde_standardquelle()]
    # Reihenfolge (12.11.2026): Pad in Tux Mic Studio, dann die gespeicherte Wahl
    # des Nutzers, dann die zuletzt gute Quelle, dann der Systemstandard. Bis
    # 3.9.160 stand "zuletzt gut" vor der gespeicherten Wahl — eine neue Wahl im
    # Einstellungsreiter blieb dann liegen (test_mikrofon_umschalten).
    return [tux_mic_studio_wahl(), gewuenschtes_geraet(),
            _QUELLE_ZULETZT_GUT[0], kde_standardquelle()]


def quelle_waehlen_automatisch(gui=None, grund: str = "") -> bool:
    """Waehlt und uebernimmt eine brauchbare Quelle. True = eine Quelle liefert.

    grund: "start" | "ersatz" | "ursache" — nur zur Meldung und fuer die
    Sperrfrist (beim Start gibt es keine). Ohne pw-record: False, der alte
    ALSA-Weg bleibt zustaendig.
    """
    global ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE, ACTIVE_ALSA_DEVICE
    global ACTIVE_AUDIO_DEVICE_NAME, AUDIO_BACKEND, ACTIVE_KANAL
    if not pw_record_da():
        return False
    kandidaten = quellen_kandidaten()
    if not kandidaten:
        print(f"{Y}  Quellenwahl ({grund or betriebsart()}): keine "
              f"Aufnahmequelle gefunden.{RST}", flush=True)
        return False
    brauchbar = [k for k in kandidaten if not k[3]]
    art = betriebsart()
    wuensche = [w for w in _vorzugsliste() if w]
    reihe = []
    for w in wuensche:
        for k in brauchbar:
            if k not in reihe and _quelle_passt(k[0], _PW_BESCHREIBUNG.get(k[0], ""), w):
                reihe.append(k)
    rest = []
    if art == "automatik":
        rest = sorted((k for k in brauchbar if k not in reihe),
                      key=lambda k: _eingang_rang(k[0]), reverse=True)
        reihe.extend(rest)
    if not reihe:
        befund = ", ".join(f"{_PW_BESCHREIBUNG.get(n) or n}: {g or 'passt nicht zur Betriebsart'}"
                           for n, _h, _k, g in kandidaten)
        print(f"{Y}  Quellenwahl ({art}): keine brauchbare Quelle — "
              f"{befund}{RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.add_log, "Keine brauchbare Aufnahmequelle")
        return False
    # Sperrfrist: nach einem Wechsel 60 s nur die aktive Quelle anfassen.
    seit = time.time() - _WECHSEL_ZULETZT[0]
    # Die Sperrfrist bremst nur die Automatik. Eine Wahl des Nutzers (Start,
    # Einstellungsreiter, Tux Mic Studio, Sprachbefehl, Audiohilfe) gilt sofort
    # (test_mikrofon_umschalten, 12.11.2026: zweite Wahl binnen 60 s blieb liegen).
    if grund not in ("start", "einstellung", "tux-mic-studio", "sprachbefehl", "hilfe") and seit < WECHSEL_SPERRE_S:
        reihe = [k for k in reihe if k[0] == ACTIVE_PW_QUELLE]
        rest = [k for k in rest if k in reihe]
        if not reihe:
            print(f"{DIM}  Quellenwahl: Sperrfrist, noch "
                  f"{WECHSEL_SPERRE_S - seit:.0f} s kein weiterer Wechsel{RST}",
                  flush=True)
            return False
    # Vorzugsquellen: die erste, die Daten liefert. Uebrige (nur automatik):
    # alle anlesen, der lauteste gewinnt, Bauart (Mic vor Line) entscheidet
    # bei Gleichstand — dieselbe Regel wie bisher in mikrofon_ersatz_suchen().
    wahl = None
    for name, hw, kanaele, _g in reihe:
        pegel = _pw_pegel(name, kanaele, 0.8)
        klar = _PW_BESCHREIBUNG.get(name) or name
        if pegel < 0:
            print(f"{DIM}  Quellenwahl: {klar} liefert keine Daten{RST}", flush=True)
            continue
        if (name, hw, kanaele, _g) in rest:
            schluessel = (round(pegel, 4), _eingang_rang(name), pegel)
            if pegel > 0 and (wahl is None or schluessel > wahl[0]):
                wahl = (schluessel, name, hw, kanaele, pegel)
            continue
        wahl = (None, name, hw, kanaele, pegel)
        break
    if wahl is not None:
        _schl, name, hw, kanaele, pegel = wahl
        klar = _PW_BESCHREIBUNG.get(name) or name
        gleich = (name == ACTIVE_PW_QUELLE)
        if not gleich:
            pw_strom_schliessen()
            _WECHSEL_ZULETZT[0] = time.time()
        ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = name, kanaele
        ACTIVE_ALSA_DEVICE = hw or ACTIVE_ALSA_DEVICE
        AUDIO_BACKEND = "sox"               # Loop nimmt den PipeWire-Zweig
        ACTIVE_KANAL = 0                    # Kanal je Aufnahme (_kanal_aus_block)
        ACTIVE_AUDIO_DEVICE_NAME = klar
        _QUELLE_ZULETZT_GUT[0] = name
        mikro_signal_vergessen()            # Zustand ok, Ansagen wieder frei
        print(f"{G}  Quellenwahl ({grund or art}): {klar} "
              f"({kanaele} Eingang(e), Pegel {pegel:.4f})"
              f"{'' if gleich else ' — uebernommen'}{RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.set_status, f"Mikrofon: {klar[:28]}", "#00ff88")
            if not gleich:
                gui_spaeter(gui, gui.add_log, f"Mikrofon gewechselt auf {klar}")
            tray_zustand_setzen(gui, "aktiv")
            _pub = getattr(gui, "publisher", None)
            if _pub is not None:
                _pub.write()
        if not gleich and grund != "start":
            ansage(f"Ich hoere dich jetzt auf {klar}.")
        return True
    print(f"{Y}  Quellenwahl ({art}): keine der {len(reihe)} brauchbaren "
          f"Quellen liefert Daten.{RST}", flush=True)
    return False


# ------------------------------------------------------------------------------
# AUDIOHILFE UND ERKENNUNGSEINSTELLUNG (Hauptauftrag 4, 11.11.2026)
#
# Per Kopie aus Tux Mic Studio 1.0.23 uebernommen (kein Import): Graph lesen,
# Geraetefehler, Kartenprofil, Rueckkopplungs-Links, USB-Pfad, Diagnose-Regeln.
# Nicht uebernommen: Kanal-Quellen (unload-module ohne Pruefung), Waechter,
# Ollama. Behoben: usb_pfad_der_karte faellt nicht mehr auf das erste
# USB-Geraet zurueck (Risiko 1 aus dem Audit vom 11.11.2026).
#
# Ebenen: A misst (oben), B waehlt (Quellenwahl), C greift ein. Jede C-Aktion
# laeuft nur mit freigabe=True, merkt sich den Vorzustand und kann mit
# audio_aktion_zuruecknehmen() zurueckgenommen werden. USB-Reset wird NIE
# ausgefuehrt, nur als Befehl genannt (Plan 08: "USB nur als Hinweis").
# Texte VORLAEUFIG — Wortlaut entscheidet Heiko.
# ------------------------------------------------------------------------------
AUDIO_PAUSE = Event()               # gesetzt: der Loop haelt den Aufnahmeweg geschlossen
USB_PFAD_MUSTER = re.compile(r"^/sys/bus/usb/devices/\d+-[\d.]+$")
AUDIO_AKTIONEN = ("entstummen", "profil_neu", "link_loesen", "quellenwahl")
AUDIOHILFE: dict = {"satz": "", "aktion": "", "ziel": "", "zeit": ""}
ERKENNUNG: dict = {"pegel": None, "zeit": ""}
_LETZTE_AKTION: dict = {}           # {"aktion", "ziel", "ruecknahme": [...]}
_PROFIL_VERSUCHT: dict = {}         # kartenname -> True, nachdem profil_neu lief


def audio_graph_lesen() -> dict:
    """Ganzer PipeWire-Graph aus EINEM pw-dump: knoten {id: props(+_zustand,_fehler)},
    ports {id: props}, links [(out_pid, in_pid, zustand)], takt. Ohne pw-dump: leer."""
    try:
        daten = json.loads(_audio_lauf(["pw-dump"], timeout=10.0))
    except (AudioBefehlsFehler, json.JSONDecodeError):
        return {"knoten": {}, "ports": {}, "links": [], "takt": None}
    knoten, ports, links, takt = {}, {}, [], None
    for obj in daten if isinstance(daten, list) else []:
        typ = str(obj.get("type", ""))
        info = obj.get("info") or {}
        props = info.get("props") or {}
        if typ.endswith(":Node"):
            knoten[obj["id"]] = props
            props["_zustand"] = str(info.get("state", ""))
            props["_fehler"] = str(info.get("error") or "")
        elif typ.endswith(":Port"):
            ports[obj["id"]] = props
        elif typ.endswith(":Link"):
            links.append((info.get("output-port-id"), info.get("input-port-id"),
                          str(info.get("state", ""))))
        elif typ.endswith(":Metadata") and str((obj.get("props") or props).get("metadata.name")) == "settings":
            werte = {str(m.get("key")): m.get("value") for m in (obj.get("metadata") or []) if isinstance(m, dict)}
            for schluessel in ("clock.force-rate", "clock.rate"):
                try:
                    if int(werte.get(schluessel) or 0) > 0:
                        takt = int(werte[schluessel]); break
                except (TypeError, ValueError):
                    pass
    return {"knoten": knoten, "ports": ports, "links": links, "takt": takt}


def geraete_fehler(graph: dict) -> dict:
    """{node.name: fehlertext} fuer Geraeteknoten (Audio/Source, Audio/Sink) im Zustand error."""
    ergebnis = {}
    for p in graph.get("knoten", {}).values():
        if str(p.get("media.class", "")) in ("Audio/Source", "Audio/Sink") and p.get("_zustand") == "error":
            ergebnis[str(p.get("node.name"))] = p.get("_fehler") or "Fehler ohne Text"
    return ergebnis


def karte_von_quelle(quellenname: str):
    """alsa_input.<karte>.<profil> -> alsa_card.<karte>; sonst None (kein ALSA-Geraet)."""
    m = re.match(r"^alsa_(?:input|output)\.(.+)\.[^.]+$", str(quellenname))
    return f"alsa_card.{m.group(1)}" if m else None


def karten_profil(kartenname: str):
    """Aktives Profil einer Karte laut pactl, sonst None."""
    try:
        karten = json.loads(_audio_lauf(["pactl", "-f", "json", "list", "cards"]))
    except (AudioBefehlsFehler, json.JSONDecodeError):
        return None
    for k in karten if isinstance(karten, list) else []:
        if k.get("name") == kartenname:
            return str(k.get("active_profile") or "") or None
    return None


def profil_neu_setzen(kartenname: str) -> str:
    """Kartenprofil aus und wieder auf das bisherige Profil: baut die Knoten des
    Geraets neu. Nur fuer Kartennamen aus pactl. Gibt das Profil zurueck."""
    profil = karten_profil(kartenname)
    if not profil or profil == "off":
        raise AudioBefehlsFehler(f"Kein aktives Profil fuer {kartenname}")
    _audio_lauf(["pactl", "set-card-profile", str(kartenname), "off"])
    time.sleep(1.5)
    _audio_lauf(["pactl", "set-card-profile", str(kartenname), profil])
    _PROFIL_VERSUCHT[kartenname] = True
    return profil


def rueckkopplungs_links(graph: dict, quellenname: str = "") -> list:
    """Links Audio/Source -> Audio/Sink: Mikrofon direkt auf Lautsprecher.
    Rueckgabe [(out_pid, in_pid, quelle, senke)]; mit quellenname nur diese Quelle."""
    knoten, ports = graph.get("knoten", {}), graph.get("ports", {})
    treffer = []
    for out_pid, in_pid, _z in graph.get("links", []):
        q = knoten.get(ports.get(out_pid, {}).get("node.id"), {})
        z = knoten.get(ports.get(in_pid, {}).get("node.id"), {})
        if str(q.get("media.class", "")) == "Audio/Source" and str(z.get("media.class", "")) == "Audio/Sink":
            if quellenname and str(q.get("node.name")) != quellenname:
                continue
            treffer.append((out_pid, in_pid, str(q.get("node.name")), str(z.get("node.name"))))
    return treffer


def stumm_setzen(name: str, stumm: bool) -> None:
    """Eine Quelle stumm (True) oder laut (False) schalten."""
    _audio_lauf(["pactl", "set-source-mute", str(name), "1" if stumm else "0"])


def usb_pfad_der_karte(kartenname: str, asound="/proc/asound", sysfs="/sys/bus/usb/devices"):
    """sysfs-Pfad des USB-Geraets zu einer ALSA-Karte, ueber /proc/asound/cardN/usbbus
    (Bus/Geraetenummer) und busnum/devnum in sysfs. None, wenn nicht USB, unbekannt
    oder der Produktname nicht zum Kartennamen passt — KEIN Rueckfall auf das erste
    USB-Geraet (das haette z. B. die Webcam getroffen)."""
    m = re.match(r"^alsa_card\.usb-(.+)$", str(kartenname))
    if not m:
        return None
    try:
        karten = open(os.path.join(asound, "cards"), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    kennung = m.group(1).lower()
    for zeile in karten.splitlines():
        mm = re.match(r"^\s*(\d+)\s+\[", zeile)
        if not mm:
            continue
        try:
            usbbus = open(os.path.join(asound, f"card{mm.group(1)}", "usbbus"), encoding="utf-8").read().strip()
        except OSError:
            continue
        bus, dev = (usbbus.split("/") + ["", ""])[:2]
        if not (bus.isdigit() and dev.isdigit()):
            continue
        try:
            eintraege = os.listdir(sysfs)
        except OSError:
            return None
        for e in eintraege:
            if ":" in e or not re.match(r"^\d+-[\d.]+$", e):
                continue
            pfad = os.path.join(sysfs, e)
            try:
                b = open(os.path.join(pfad, "busnum")).read().strip()
                d = open(os.path.join(pfad, "devnum")).read().strip()
                produkt = open(os.path.join(pfad, "product")).read().strip()
            except OSError:
                continue
            if int(b) == int(bus) and int(d) == int(dev) and produkt \
                    and produkt.lower().replace(" ", "_") in kennung:
                return pfad
    return None


def usb_reset_hinweis(pfad: str) -> str:
    """Nur der Befehlstext fuer einen USB-Reset — wird von COMTUX nie ausgefuehrt."""
    if not pfad or not USB_PFAD_MUSTER.match(str(pfad)):
        return ""
    return f"echo 0 > {pfad}/authorized; sleep 3; echo 1 > {pfad}/authorized  (als root)"


def audio_fakten() -> dict:
    """Tatsachen zur aktiven Quelle fuer diagnose_regeln(). Nichts wird erfunden:
    fehlende Werkzeuge ergeben fehlende Schluessel."""
    quelle = ACTIVE_PW_QUELLE or str(ACTIVE_AUDIO_DEVICE_NAME or "")
    z = quelle_zustand(quelle)
    f = {"quelle": z.get("name") or quelle, "anzeige": z.get("beschreibung") or quelle,
         "gemessen": z.get("gemessen", False), "gefunden": z.get("gefunden", False),
         "monitor": z.get("monitor", False), "stumm": z.get("stumm", False),
         "rate": z.get("rate"), "takt": z.get("takt"),
         "karte": karte_von_quelle(z.get("name") or quelle),
         "spitze": ERKENNUNG.get("pegel"), "rauschen": GRUNDRAUSCHEN.get("rms", 0.0),
         "schwelle": aufnahme_schwelle()}
    f["profil_versucht"] = bool(f["karte"] and _PROFIL_VERSUCHT.get(f["karte"]))
    if z.get("gemessen"):
        graph = audio_graph_lesen()
        fehler = geraete_fehler(graph)
        if z.get("fehler") and f["quelle"] not in fehler:
            fehler[f["quelle"]] = z["fehler"]
        f["geraete_fehler"] = {n: e for n, e in fehler.items()
                               if n == f["quelle"] or (f["karte"] and f["karte"][10:] in n)}
        f["rueckkopplung"] = [(q, s) for _o, _i, q, s in rueckkopplungs_links(graph, f["quelle"])]
        f["usb_pfad"] = usb_pfad_der_karte(f["karte"]) if f["karte"] else None
    return f


def diagnose_regeln(fakten: dict):
    """Fakten -> (satz, aktion, ziel). aktion aus AUDIO_AKTIONEN, "usb_hinweis",
    "keine" oder "ok". Reihenfolge wie zustand_ursache(): fehlt > Monitor > Fehler >
    Rueckkopplung > Takt > stumm > Pegel. Saetze VORLAEUFIG."""
    name = fakten.get("anzeige") or fakten.get("quelle") or "das Mikrofon"
    if not fakten.get("gemessen", True):
        return ("Zustand nicht messbar: pactl oder pw-dump fehlen.", "keine", None)
    if not fakten.get("gefunden", True):
        return (f"{name} ist nicht vorhanden. Naechster Schritt: anstecken und einschalten.", "keine", None)
    if fakten.get("monitor"):
        return (f"{name} ist eine Wiedergabe-Monitorquelle. Naechster Schritt: andere Quelle waehlen.",
                "quellenwahl", None)
    if fakten.get("geraete_fehler"):
        knoten, fehler = next(iter(fakten["geraete_fehler"].items()))
        if fakten.get("profil_versucht"):
            hinweis = usb_reset_hinweis(fakten.get("usb_pfad") or "")
            return (f"{name} startet nicht ({fehler}). Profil neu setzen hat nicht geholfen. "
                    f"Naechster Schritt: USB-Anschluss zuruecksetzen"
                    f"{': ' + hinweis if hinweis else ' (Geraet aus- und einschalten)'}.",
                    "usb_hinweis", fakten.get("usb_pfad"))
        return (f"{name} startet nicht ({fehler}). Naechster Schritt: Kartenprofil neu setzen.",
                "profil_neu", fakten.get("karte"))
    if fakten.get("rueckkopplung"):
        q, s = fakten["rueckkopplung"][0]
        return (f"{name} liegt direkt auf dem Lautsprecher {s}: Rueckkopplungsgefahr. "
                f"Naechster Schritt: Verbindung loesen.", "link_loesen", fakten.get("quelle"))
    if fakten.get("rate") and fakten.get("takt") and int(fakten["rate"]) != int(fakten["takt"]):
        return (f"{name} laeuft mit {fakten['rate']/1000:g} kHz, PipeWire mit {fakten['takt']/1000:g} kHz. "
                f"Naechster Schritt: Kartenprofil neu setzen (Pro Audio).", "profil_neu", fakten.get("karte"))
    if fakten.get("stumm"):
        return (f"{name} ist stummgeschaltet. Naechster Schritt: Stummschaltung aufheben.",
                "entstummen", fakten.get("quelle"))
    sp = fakten.get("spitze")
    if sp is not None and sp < MIKRO_LEBT_GRENZE:
        return ("Kein Signal: Kabel, Gain am Geraet und Kanal pruefen. Das Geraet selbst laeuft.",
                "keine", None)
    if sp is not None and sp >= 0.98:
        return ("Uebersteuert: Gain am Geraet zurueckdrehen.", "ok", None)
    return (f"Kette in Ordnung: Geraet laeuft, Takt passt, Signal kommt an "
            f"(Pegel {sp if sp is not None else 0:.3f}, Rauschen {fakten.get('rauschen', 0):.4f}, "
            f"Schwelle {fakten.get('schwelle', 0):.4f}).", "ok", None)


def audiohilfe_aktualisieren(gui=None) -> dict:
    """Diagnose fuer die aktive Quelle berechnen, in AUDIOHILFE merken und melden."""
    satz, aktion, ziel = diagnose_regeln(audio_fakten())
    AUDIOHILFE.update(satz=satz, aktion=aktion, ziel=ziel or "",
                      zeit=datetime.now().isoformat(timespec="seconds"))
    print(f"{C}  Audiohilfe: {satz}{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, f"Audiohilfe: {satz}")
    return dict(AUDIOHILFE)


def audio_aktion(aktion: str, ziel=None, freigabe: bool = False, gui=None) -> tuple:
    """Ebene C. Rueckgabe (ok, meldung). Ohne freigabe=True passiert nichts."""
    if aktion == "usb_hinweis":
        return False, "USB-Reset fuehrt COMTUX nicht aus. " + (usb_reset_hinweis(ziel or "") or "Pfad unbekannt.")
    if aktion not in AUDIO_AKTIONEN:
        return False, f"Unbekannte Aktion: {aktion}"
    if not freigabe:
        return False, f"Aktion '{aktion}' braucht deine Freigabe."
    try:
        if aktion == "entstummen":
            ziel = ziel or ACTIVE_PW_QUELLE
            if not ziel:
                return False, "Keine Quelle benannt."
            stumm_setzen(ziel, False)
            _LETZTE_AKTION.clear(); _LETZTE_AKTION.update(aktion=aktion, ziel=ziel,
                                                          ruecknahme=[("stumm", ziel)])
            meldung = f"{_PW_BESCHREIBUNG.get(ziel) or ziel}: Stummschaltung aufgehoben."
        elif aktion == "profil_neu":
            ziel = ziel or karte_von_quelle(ACTIVE_PW_QUELLE)
            if not ziel:
                return False, "Keine ALSA-Karte zur aktiven Quelle."
            AUDIO_PAUSE.set()                 # Loop schliesst den Aufnahmeweg
            try:
                pw_strom_schliessen()
                time.sleep(0.3)
                profil = profil_neu_setzen(ziel)
            finally:
                AUDIO_PAUSE.clear()
            _LETZTE_AKTION.clear(); _LETZTE_AKTION.update(aktion=aktion, ziel=ziel, ruecknahme=[])
            meldung = f"Kartenprofil {profil} neu gesetzt."
        elif aktion == "link_loesen":
            quelle = ziel or ACTIVE_PW_QUELLE
            links = rueckkopplungs_links(audio_graph_lesen(), quelle)
            if not links:
                return False, "Keine Verbindung Mikrofon -> Lautsprecher gefunden."
            rueck = []
            for out_pid, in_pid, q, s in links:
                _audio_lauf(["pw-link", "-d", str(int(out_pid)), str(int(in_pid))])
                rueck.append(("link", int(out_pid), int(in_pid)))
            _LETZTE_AKTION.clear(); _LETZTE_AKTION.update(aktion=aktion, ziel=quelle, ruecknahme=rueck)
            meldung = f"{len(rueck)} Verbindung(en) Mikrofon -> Lautsprecher geloest."
        else:                                 # quellenwahl
            _LETZTE_AKTION.clear()
            if not quelle_waehlen_automatisch(gui, "hilfe"):
                return False, "Keine brauchbare Quelle gefunden."
            meldung = f"Quelle gewaehlt: {ACTIVE_AUDIO_DEVICE_NAME}."
    except AudioBefehlsFehler as e:
        return False, f"Aktion '{aktion}' fehlgeschlagen: {e}"
    print(f"{G}  Audiohilfe: {meldung}{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log, f"Audiohilfe: {meldung}")
    return True, meldung


def audio_aktion_zuruecknehmen() -> tuple:
    """Letzte Ebene-C-Aktion rueckgaengig machen. Rueckgabe (ok, meldung)."""
    schritte = _LETZTE_AKTION.get("ruecknahme")
    if not _LETZTE_AKTION:
        return False, "Nichts zurueckzunehmen."
    if not schritte:
        return False, f"'{_LETZTE_AKTION.get('aktion')}' laesst sich nicht zuruecknehmen."
    try:
        for s in schritte:
            if s[0] == "stumm":
                stumm_setzen(s[1], True)
            elif s[0] == "link":
                _audio_lauf(["pw-link", str(s[1]), str(s[2])])
    except AudioBefehlsFehler as e:
        return False, f"Ruecknahme fehlgeschlagen: {e}"
    aktion = _LETZTE_AKTION.get("aktion")
    _LETZTE_AKTION.clear()
    return True, f"'{aktion}' zurueckgenommen."


# ---- Erkennungseinstellung ----------------------------------------------------
EMPFINDLICHKEIT_MAX = 10


def empfindlichkeit() -> int:
    """1..10 aus rms_faktor: 10 = empfindlich (Faktor 1), 5 = Standard (Faktor 6)."""
    try:
        faktor = float(APPCONFIG.get("rms_faktor", RMS_FAKTOR_STANDARD))
    except (TypeError, ValueError):
        faktor = RMS_FAKTOR_STANDARD
    return int(max(1, min(EMPFINDLICHKEIT_MAX, round(EMPFINDLICHKEIT_MAX + 1 - faktor))))


def empfindlichkeit_setzen(wert) -> int:
    """Regler -> rms_faktor, sofort wirksam (aufnahme_schwelle liest live) und
    in config.json gesichert. rms_untergrenze bleibt unberuehrt (manueller Wert)."""
    try:
        e = int(wert)
    except (TypeError, ValueError):
        e = EMPFINDLICHKEIT_MAX // 2
    e = max(1, min(EMPFINDLICHKEIT_MAX, e))
    APPCONFIG["rms_faktor"] = float(EMPFINDLICHKEIT_MAX + 1 - e)
    config_zurueckschreiben({"rms_faktor": APPCONFIG["rms_faktor"]})
    return e


def erkennung_merken(pegel) -> None:
    """Letzten Sprachpegel (sprach_pegel der Aufnahme) fuer Anzeige und Diagnose merken."""
    try:
        ERKENNUNG["pegel"] = float(pegel)
    except (TypeError, ValueError):
        return
    ERKENNUNG["zeit"] = datetime.now().isoformat(timespec="seconds")


def kalibrieren(sekunden: float = 2.0) -> tuple:
    """Rauschen der AKTIVEN Quelle neu messen: leisester 80-ms-Rahmen einer kurzen
    Aufnahme wird das Grundrauschen. Nur auf dem PipeWire-Weg. Rueckgabe (ok, wert|text)."""
    if not ACTIVE_PW_QUELLE:
        return False, "Kalibrierung nur auf dem PipeWire-Weg moeglich."
    audio = _record_pipewire(ACTIVE_PW_QUELLE, max(1, int(ACTIVE_PW_KANAELE or 1)),
                             aktiver_kanal(), float(sekunden), 16000)
    if audio is None or not getattr(audio, "size", 0):
        return False, f"Keine Aufnahme ({AUFNAHME_FEHLER_GRUND or 'kein Grund genannt'})."
    n = max(1, int(_PW_VAD_RAHMEN_S * 16000))
    rahmen = [float(np.sqrt(np.mean(np.square(audio[i:i + n], dtype=np.float64))))
              for i in range(0, max(1, audio.size - n + 1), n)]
    wert = max(1e-6, min(rahmen))
    GRUNDRAUSCHEN.update(quelle=ACTIVE_PW_QUELLE or str(ACTIVE_ALSA_DEVICE or ""),
                         werte=[wert], rms=wert)
    print(f"{G}  Kalibriert: Rauschen {wert:.5f}, Schwelle jetzt {aufnahme_schwelle():.4f}{RST}", flush=True)
    return True, wert


def erkennung_zuruecksetzen() -> dict:
    """Faktor und Untergrenze auf Standard, Rauschen vergessen, config.json nachziehen."""
    APPCONFIG["rms_faktor"] = RMS_FAKTOR_STANDARD
    APPCONFIG["rms_untergrenze"] = RMS_UNTERGRENZE_STANDARD
    GRUNDRAUSCHEN.update(rms=0.0, werte=[], quelle="")
    config_zurueckschreiben({"rms_faktor": RMS_FAKTOR_STANDARD,
                             "rms_untergrenze": RMS_UNTERGRENZE_STANDARD})
    return erkennung_status()


QUALITAET_GUT_DB, QUALITAET_KNAPP_DB = 20.0, 10.0


def qualitaet_db(sprache_rms, rausch_rms) -> dict:
    """Hauptauftrag 6 (12.11.2026): dieselbe Qualitaetszeile wie in Tux Mic Studio.
    Sprache und Rauschen in dBFS (RMS), Abstand in dB, Wort VORLAEUFIG:
    gut ab 20 dB, knapp ab 10 dB, schlecht darunter, still ohne Sprache."""
    def db(x):
        try:
            x = float(x)
        except (TypeError, ValueError):
            return None
        return 20.0 * math.log10(x) if x > 1e-6 else None
    s, r = db(sprache_rms), db(rausch_rms)
    abstand = (s - r) if (s is not None and r is not None) else None
    if s is None:
        wort = "still"
    elif abstand is None:
        wort = "kein Rauschwert"
    elif abstand >= QUALITAET_GUT_DB:
        wort = "gut"
    elif abstand >= QUALITAET_KNAPP_DB:
        wort = "knapp"
    else:
        wort = "schlecht"
    return {"sprache_db": s, "rauschen_db": r, "abstand_db": abstand, "wort": wort}


def qualitaet_text(q: dict) -> str:
    """'Sprache -42 dBFS · Rauschen -65 dBFS · Abstand 23 dB · gut' — gleichlautend in beiden Programmen."""
    s = f"{q['sprache_db']:.0f} dBFS" if q.get("sprache_db") is not None else "—"
    r = f"{q['rauschen_db']:.0f} dBFS" if q.get("rauschen_db") is not None else "—"
    a = f"{q['abstand_db']:.0f} dB" if q.get("abstand_db") is not None else "—"
    return f"Sprache {s} · Rauschen {r} · Abstand {a} · {q.get('wort', '')}"


def erkennung_status() -> dict:
    """Fuer StatusPublisher und Oberflaeche: Pegel, Rauschen, Schwelle, Regler."""
    q = qualitaet_db(ERKENNUNG.get("pegel"), GRUNDRAUSCHEN.get("rms", 0.0))
    return {"pegel": ERKENNUNG.get("pegel"), "rauschen": float(GRUNDRAUSCHEN.get("rms", 0.0)),
            "qualitaet": qualitaet_text(q), "qualitaet_wort": q["wort"],          # Hauptauftrag 6
            "sprache_db": q["sprache_db"], "rauschen_db": q["rauschen_db"], "abstand_db": q["abstand_db"],
            "schwelle": float(aufnahme_schwelle()), "empfindlichkeit": empfindlichkeit(),
            "faktor": float(APPCONFIG.get("rms_faktor", RMS_FAKTOR_STANDARD)),
            "untergrenze": float(APPCONFIG.get("rms_untergrenze", RMS_UNTERGRENZE_STANDARD)),
            "konfidenz": float(CONFIG.get("confidence_min", -0.9)),
            "quelle": str(ACTIVE_AUDIO_DEVICE_NAME or ""),
            "betriebsart": betriebsart(), "zeit": ERKENNUNG.get("zeit", "")}


def pipewire_weg_waehlen(alsa_geraet: str = "") -> bool:
    """Legt fest, dass ueber PipeWire aufgenommen wird — wenn es geht.

    Gesucht wird die PipeWire-Quelle, die zu dem eingestellten
    ALSA-Geraet gehoert (Zuordnung ueber api.alsa.path). Findet sich
    keine oder fehlt pw-record, bleibt es beim direkten ALSA-Weg.

    Reihenfolge ist wichtig, und zwar aus einem handfesten Grund:
    sobald COMTUX eine Karte ueber "hw:" exklusiv geoeffnet hat, kann
    PipeWire sie nicht mehr anfassen und NIMMT DIE QUELLE AUS DER
    LISTE. Am 13.10.2026 nachgesehen, waehrend COMTUX ueber hw: lief —
    von drei Eingaengen war nur noch der Loopback uebrig. Deshalb wird
    dieser Weg beim Start gewaehlt, bevor die erste Aufnahme laeuft,
    und nicht mittendrin.
    """
    global ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE, ACTIVE_ALSA_DEVICE
    # Der durchlaufende Strom gehoert zur alten Quelle. Bleibt er offen,
    # nimmt COMTUX weiter vom vorigen Geraet auf.
    pw_strom_schliessen()
    ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = "", 0
    if not pw_record_da():
        return False
    eingaenge = pipewire_eingaenge()

    # Zuerst nach NAMEN suchen, nicht nach Kartennummer. ALSA vergibt
    # die Nummern in der Reihenfolge des Einsteckens: am 13.10.2026 war
    # hw:3,0 das PreSonus Studio 1824c — nach dem Abstecken bekam das
    # Focusrite Scarlett Solo dieselbe Nummer. Wer sich auf "hw:3,0"
    # verlaesst, oeffnet irgendwann ein anderes Geraet und merkt es
    # nicht. Der Quellname traegt dagegen das Modell im Text
    # ("alsa_input.usb-PreSonus_Studio_1824c_...") und bleibt gleich,
    # egal in welcher Reihenfolge angesteckt wird.
    gewuenscht = gewuenschtes_geraet()
    if gewuenscht:
        for quelle, _hw, kanaele in eingaenge:
            if gewuenscht in quelle or gewuenscht in _PW_BESCHREIBUNG.get(
                    quelle, ""):
                ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = quelle, kanaele
                ACTIVE_ALSA_DEVICE = _hw
                return True
        # Keine PipeWire-Quelle dafuer — aber vielleicht die Karte?
        # Am 13.10.2026 beobachtet: die Quelle des PreSonus verschwand
        # und kam Minuten spaeter von selbst zurueck, waehrend die
        # Karte durchgehend da und frei war. In so einem Zeitfenster
        # ist der direkte ALSA-Weg richtig — still auf ein ANDERES
        # Geraet zu wechseln waere es nicht.
        for hw, name in alsa_geraete_auflisten():
            if gewuenscht.lower() in name.lower():
                ACTIVE_ALSA_DEVICE = hw_vereinheitlichen(hw)
                print(f"{Y}  '{name}' hat gerade keine PipeWire-Quelle "
                      f"— ich nehme es direkt ueber {ACTIVE_ALSA_DEVICE}."
                      f"{RST}", flush=True)
                return False          # Loop nimmt den sox-Weg
        # Hauptauftrag 6 (12.11.2026): in Betriebsart automatik entscheidet gleich
        # die Quellenwahl, und die kennt auch virtuelle Quellen (sm7db). Die alte
        # Zeile "ist nicht da" stand bei jedem Start, obwohl zwei Zeilen spaeter
        # genau dieses Mikrofon uebernommen wurde (Heikos Logs 11./12.11.).
        if betriebsart() == "automatik":
            print(f"{DIM}  '{gewuenscht}' hat keine PipeWire-Quelle mit ALSA-Pfad "
                  f"— die Quellenwahl entscheidet gleich.{RST}", flush=True)
        else:
            print(f"{Y}  Das eingestellte Mikrofon '{gewuenscht}' ist nicht "
                  f"da — ich nehme, was angeschlossen ist.{RST}", flush=True)

    ziel = hw_vereinheitlichen(alsa_geraet or ACTIVE_ALSA_DEVICE)
    if not ziel:
        return False
    passend = [(q, k) for q, hw, k in eingaenge if hw == ziel]
    if not passend:
        return False
    # Teilen sich mehrere Quellen denselben Pfad (Scarlett Solo), gewinnt
    # der Mikrofoneingang vor dem Instrumenteneingang.
    passend.sort(key=lambda x: _eingang_rang(x[0]), reverse=True)
    ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = passend[0]
    return True


def pw_record_da() -> bool:
    """Ist der PipeWire-Aufnahmeweg ueberhaupt benutzbar?"""
    from shutil import which
    return bool(which("pw-record") and which("sox"))


# Ein EINZIGER, durchlaufender Aufnahmeprozess. Vorher wurde fuer jede
# Aufnahme ein neuer pw-record gestartet und wieder beendet — bei
# Aufnahmefenstern von zwei bis sieben Sekunden sind das zehn bis
# dreissig PipeWire-Streams pro Minute, die entstehen und verschwinden.
# Am 13.10.2026 gemeldet: "in meiner Kontrollleiste komisches Zucken
# unter KDE bei den Lautstaerke-Einstellungen". Das war genau das: die
# Lautstaerkeleiste zeigt laufende Streams an und baute ihre Liste
# sekuendlich neu auf. Nebenbei kostete jeder Start Zeit.
_PW_STROM = None          # laufender pw-record-Prozess
_PW_STROM_SIG = None      # (quelle, kanaele, rate) — wofuer er laeuft


def pw_strom_schliessen() -> None:
    """Beendet den laufenden Aufnahmestrom. Beim Geraetewechsel noetig."""
    global _PW_STROM, _PW_STROM_SIG
    if _PW_STROM is not None:
        try:
            _PW_STROM.terminate()
            _PW_STROM.wait(timeout=3)
        except Exception:
            try:
                _PW_STROM.kill()
            except Exception:
                pass
    _PW_STROM, _PW_STROM_SIG = None, None


def _pw_strom(quelle: str, kanaele: int, samplerate: int):
    """Der laufende Aufnahmestrom — wird nur beim Wechsel neu gestartet."""
    global _PW_STROM, _PW_STROM_SIG
    kennung = (quelle, kanaele, samplerate)
    if (_PW_STROM is not None and _PW_STROM.poll() is None
            and _PW_STROM_SIG == kennung):
        return _PW_STROM
    pw_strom_schliessen()
    _PW_STROM = subprocess.Popen(
        ["pw-record", "--target", quelle, "--channels", str(kanaele),
         "--rate", str(samplerate), "--format", "s16",
         # OHNE das schreibt pw-record einen AU-Dateikopf in den
         # Datenstrom (er beginnt mit 646e732e, also ".snd"). Der Kopf
         # ist bei jedem Geraet derselbe — gemessen wurde damit nicht
         # das Mikrofon, sondern der Dateikopf, und ALLE Eingaenge
         # meldeten exakt denselben Pegel 0.8624.
         "--container", "raw", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
    _PW_STROM_SIG = kennung
    return _PW_STROM


def _strom_leeren(strom) -> None:
    """Wirft weg, was sich seit der letzten Aufnahme angesammelt hat.

    Ein durchlaufender Strom liefert auch waehrend der Erkennung weiter
    Ton. Ohne dieses Leeren bekaeme die naechste Aufnahme zuerst alte
    Sekunden zu hoeren — COMTUX wuerde auf Saetze antworten, die
    laengst vorbei sind.
    """
    import select
    fd = strom.stdout
    while True:
        bereit, _, _ = select.select([fd], [], [], 0)
        if not bereit:
            return
        # bufsize=0 liefert ein rohes FileIO. Das kennt read(), aber
        # kein read1() — ein Aufruf davon waere ein AttributeError
        # mitten in der Aufnahme.
        if not fd.read(262144):
            return


# Ueber so viel Zeit wird der Pegel einer Aeusserung gemittelt.
#
# Eine Sekunde ist der Kompromiss zwischen zwei Fehlern: kuerzer, und
# ein einzelnes Klicken reisst den Wert hoch (dann verwirft
# min_aufnahme_rms nichts mehr); laenger, und die Stille nach einem
# kurzen Befehl zieht ihn wieder herunter — genau der Fehler, um den es
# hier geht. Ein gesprochener Befehl dauert rund eine Sekunde.
SPRACH_FENSTER_S = 1.0


# Die Verwerf-Schwelle wird nicht mehr fest vorgegeben, sondern aus
# dem gemessenen Grundrauschen abgeleitet.
#
# WARUM (24.10.2026): min_aufnahme_rms stand fest auf 0.012. Heikos
# Saetze lagen am selben Abend bei 0.0020 bis 0.0098 - also wurde
# praktisch alles verworfen, was er sagte, und weil dabei
# _letzte_sprache nie zuruecksprang, meldete COMTUX nach 45 s auch
# noch ein totes Mikrofon. Eine feste Zahl kann das nicht loesen: sie
# muesste gleichzeitig zum Studio 1824c passen (Grundrauschen RMS
# 0.00015) und zum papalook AF 925 (0.0042), also zu Werten, die um
# den Faktor 28 auseinanderliegen - und sie muesste jede Stellung des
# Gain-Reglers ueberstehen.
#
# WIE das Grundrauschen OHNE Zeitverlust gemessen wird: gar nicht
# eigens. Jede Aufnahme liefert ohnehin ihren Effektivwert ueber die
# ganze Laenge; das Minimum darueber IST das Grundrauschen. Eine
# eigene Messung beim Start haette eine Sekunde gekostet, und
# Startzeit ist seit dem 24.10.2026 Heikos Prioritaet 1.
#
# WIE aus diesen Werten ein Rauschwert wird: als MINIMUM der letzten
# RAUSCH_FENSTER Aufnahmen, nicht als gleitender Mittelwert.
#
# Der erste Anlauf hier war ein Mittelwert, der nach unten sofort und
# nach oben nur mit einem Prozent folgte. Der Test hat ihn widerlegt:
# eine einzige laute Aufnahme (RMS 0.5) hob die Schaetzung von 0.0002
# auf 0.0052, also um das 26-fache - ein Prozent von einem grossen
# Wert ist eben nicht klein. Laute Aufnahmen sind aber der Normalfall,
# es sind die gesprochenen Saetze. Nach wenigen Saetzen waere die
# Schwelle auf Sprachhoehe geklettert und haette wieder alles
# verworfen: genau der Fehler, gegen den das hier gebaut ist.
#
# Das Minimum ueber ein Fenster kennt dieses Problem nicht: Sprache
# hebt es nie, und ein Wechsel von Mikrofon oder Gain wirkt sich aus,
# sobald die alten Werte hinten herausfallen.
RAUSCH_FENSTER = 20
GRUNDRAUSCHEN = {"rms": 0.0, "werte": [], "quelle": ""}   # quelle: Hauptauftrag 3
# Leisester 80-ms-Rahmen der letzten PipeWire-Aufnahme — das echte
# Grundrauschen, auch wenn in der Aufnahme gesprochen wurde (die
# Warterahmen vor dem ersten Laut und die Pausen). Gesetzt in
# _record_pipewire_vad(): am Anfang None, am Erfolgsausgang der Wert;
# gelesen in audio_loop() statt der Gesamt-RMS (08.11.2026).
PW_VAD_RUHE = {"rms": None}

# Faktor und Untergrenze, hergeleitet aus den Messungen vom
# 24.10.2026 (Heikos Wahl: Faktor 6):
#
#   Grundrauschen 1824c Kanal 4   RMS 0.00015  -> Schwelle 0.0009
#   Heikos leisester Satz         RMS 0.0020   -> 2.2-facher Abstand
#   Grundrauschen papalook        RMS 0.0042   -> Schwelle 0.025
#
# Faktor 10 haette nur 30 Prozent Luft gelassen - genau daran sind am
# selben Abend drei Saetze gescheitert. Faktor 4 liesse am papalook
# 0.017 durch und damit fast jedes Rascheln. Die Untergrenze
# verhindert, dass ein totes Geraet (Grundrauschen ~0) eine Schwelle
# von 0 erzeugt, bei der jedes Bit als Sprache gilt.
RMS_FAKTOR_STANDARD = 6.0
RMS_UNTERGRENZE_STANDARD = 0.0006


def grundrauschen_merken(rms_gesamt: float) -> None:
    """Den Effektivwert einer Aufnahme in die Rauschschaetzung geben."""
    try:
        wert = float(rms_gesamt)
    except (TypeError, ValueError):
        return
    if wert <= 0.0 or wert != wert:          # auch NaN faellt hier raus
        return
    # Hauptauftrag 3 (11.11.2026): das Rauschen gehoert zur QUELLE. Nach
    # einem Wechsel darf das alte Minimum nicht weitergelten — ein
    # Mikrofon mit mehr Grundrauschen haette sonst eine Schwelle aus dem
    # stilleren Geraet und faellt jede Aufnahme durch, oder umgekehrt.
    schluessel = ACTIVE_PW_QUELLE or str(ACTIVE_ALSA_DEVICE or "")
    if GRUNDRAUSCHEN.get("quelle") != schluessel:
        GRUNDRAUSCHEN["quelle"] = schluessel
        GRUNDRAUSCHEN["werte"] = []
        GRUNDRAUSCHEN["rms"] = 0.0
    werte = GRUNDRAUSCHEN["werte"]
    werte.append(wert)
    del werte[:-RAUSCH_FENSTER]
    GRUNDRAUSCHEN["rms"] = min(werte)


def aufnahme_schwelle() -> float:
    """Ab welchem Pegel eine Aufnahme als "da war Sprache" gilt.

    Solange noch nichts gemessen wurde, gilt min_aufnahme_rms aus
    config.json - sonst stuende die erste Aufnahme ohne Schwelle da.
    """
    rausch = GRUNDRAUSCHEN["rms"]
    if rausch <= 0.0:
        return float(CONFIG.get("min_aufnahme_rms", 0.012))
    faktor = float(APPCONFIG.get("rms_faktor", RMS_FAKTOR_STANDARD))
    unten = float(APPCONFIG.get("rms_untergrenze",
                                RMS_UNTERGRENZE_STANDARD))
    return max(unten, faktor * rausch)


def sprach_pegel(audio, samplerate: int = 16000,
                 fenster_s: float = SPRACH_FENSTER_S) -> float:
    """Der Pegel einer Aufnahme: ihr LAUTESTER Abschnitt, nicht ihr Mittel.

    WARUM (24.10.2026, Live-Test): "zu leise: RMS 0.0118 < 0.0120 —
    verworfen". Heiko hatte deutlich gesprochen. Verworfen wurde um
    zwei Tausendstel, und zwar weil der Pegel ueber die GANZE Aufnahme
    gebildet wurde — bei record_seconds = 7 also ueber sieben Sekunden,
    in denen eineinhalb Sekunden Sprache liegen und der Rest
    Grundrauschen ist:

        RMS(gesamt) = RMS(Sprache) * Wurzel(Sprachanteil)

    Bei 1,5 s in 7 s ist das der Faktor 0.46: aus 0.0255 werden 0.0118.
    Ob eine Aufnahme etwas taugt, haengt damit nicht daran, wie laut
    gesprochen wurde, sondern daran, wie lange man danach geschwiegen
    hat. An Heikos eigenem Mikrofon gemessen (24.10.2026, 08:27, 56 s
    auf dem Studio 1824c): Kanal 4 ueber alles RMS 0.090524, lautestes
    1-Sekunden-Fenster 0.374984 — Faktor 4 an derselben Aufnahme.

    WESHALB ein Fenster und nicht die Spitze: eine Spitze hat auch ein
    Klicken. Gemittelt ueber eine Sekunde traegt sie nicht, eine
    gesprochene Silbe schon. So verwirft min_aufnahme_rms wieder genau
    das, wofuer es gedacht ist — einen Knacks in Stille.

    Ist die Aufnahme kuerzer als das Fenster, gilt sie ganz.
    """
    if audio is None or not getattr(audio, "size", 0):
        return 0.0
    n = int(max(1, fenster_s * samplerate))
    if audio.size <= n:
        return float(np.sqrt(np.mean(audio ** 2)))
    # Gleitendes Mittel ueber die Quadrate — eine Summe statt einer
    # Schleife, damit es auch bei sieben Sekunden nichts kostet.
    quad = np.square(audio, dtype=np.float64)
    summe = np.concatenate(([0.0], np.cumsum(quad)))
    fenster = (summe[n:] - summe[:-n]) / n
    return float(np.sqrt(fenster.max()))


def _kanal_aus_block(daten, merken: bool = True):
    """Aus einer mehrkanaligen Aufnahme den einen Kanal holen, der zaehlt.

    Die Regel ist nicht neu — sie stand wortgleich in
    _record_pipewire() und in _record_pipewire_vad() und ist dort
    begruendet: steht in config.json ausdruecklich ein Kanal, gilt
    dieser; sonst gewinnt der lauteste DIESER Aufnahme, weil ein
    angeschlossenes Mikrofon im stillen Raum nicht von einem leeren
    Eingang zu unterscheiden ist.

    Nicht zu verwechseln mit _kanal_waehlen() weiter unten: das
    entscheidet beim START am Grundrauschen je Eingang, welcher Kanal
    das Mikrofon fuehrt. Hier geht es um eine fertige Aufnahme.

    WARUM sie jetzt an einer Stelle steht: weil sie an einer dritten
    gefehlt hat. Der Satzende-Erkenner in _record_pipewire_vad()
    rechnete seinen Pegel aus dem ROHEN, verschachtelten Rahmen — also
    ueber alle 18 Kanaele zugleich, und das VOR der Kanalwahl, die erst
    hinterher kam. Gemessen am 24.10.2026, 08:16, 50 Sekunden ueber
    pw-record an Heikos Studio 1824c, lautestes 1-Sekunden-Fenster:

        Kanal 4 allein      RMS 0.000294
        alle 18 gemischt    RMS 0.000069
        Verhaeltnis          4.24   =  sqrt(18) = 4.2426

    Auf zwei Stellen genau. 17 stille Kanaele teilen den Pegel durch
    sqrt(18), und die feste Schwelle 0.010 entsprach damit 0.042 auf
    dem Kanal, auf dem das Mikrofon wirklich steckt. Der VAD fand das
    Satzende nie, nahm die volle record_seconds auf (7 s) und schnitt
    nichts ab — und der Gesamt-RMS in audio_loop() wurde dann ueber
    sieben Sekunden gebildet, in denen eineinhalb Sekunden Sprache
    liegen. Gegen min_aufnahme_rms = 0.012 faellt das durch. Genau das
    stand am 24.10.2026 im Protokoll: "RMS 0.0003 bis 0.009 —
    verworfen", und 0.02 Sprechpegel auf 7 Sekunden verteilt ergibt
    0.0093.

    merken=False fuer die Messung JE RAHMEN: 80-Millisekunden-Rahmen
    sind in Sprechpausen beliebig, und ACTIVE_KANAL steuert die
    Anzeige. Die wuerde sonst zwoelf Mal in der Sekunde springen.
    """
    global ACTIVE_KANAL
    if daten.ndim == 1:
        return daten
    kanaele = daten.shape[1]
    if kanaele <= 1:
        return np.ascontiguousarray(daten[:, 0])

    gesetzt = audio_kanal()
    if 1 < gesetzt <= kanaele:
        return np.ascontiguousarray(daten[:, gesetzt - 1])

    staerke = np.sqrt((daten ** 2).mean(axis=0))
    bester = int(np.argmax(staerke))
    if merken and staerke[bester] > 0 and bester + 1 != ACTIVE_KANAL:
        ACTIVE_KANAL = bester + 1          # nur fuer die Anzeige
    return np.ascontiguousarray(daten[:, bester])


def _record_pipewire(quelle: str, kanaele: int, kanal: int,
                     duration: float, samplerate: int = 16000):
    """Aufnahme durch PipeWire — und der Kanal wird je Aufnahme gewaehlt.

    Zwei Dinge, die der direkte ALSA-Weg nicht kann, beide am
    13.10.2026 an einem PreSonus Studio 1824c und einem Shure SM7B
    nachgemessen:

    1. "hw:3,0" verlangt vom Kernel die ALLEINIGE Kontrolle ueber die
       Karte. Haelt sie schon jemand — auf einem PipeWire-Desktop fast
       immer PipeWire selbst — kommt EBUSY: "snd_pcm_open error:
       Device or resource busy". Genau diese Zeile stand ueber sechzig
       Mal im Protokoll. Gemessen, waehrend COMTUX lief:
           sox -t alsa hw:3,0 ...          -> Device or resource busy
           pw-record --target <quelle> ... -> 18 Kanaele, sauber
       PipeWire mischt mehrere Zugriffe, ALSA direkt nicht.

    2. Ein Interface meldet sich als EIN Geraet mit vielen Kanaelen.
       Wer einen Kanal anfordert, bekommt den ERSTEN. Ein Mikrofon auf
       Kanal 4 ist so gar nicht erreichbar.

    Warum der Kanal JE AUFNAHME gewaehlt wird und nicht einmal beim
    Start: in einem stillen Raum ist ein angeschlossenes Mikrofon nicht
    von einem leeren Eingang zu unterscheiden. Gemessen, SM7B auf
    Kanal 4, Regler mittig, niemand spricht:

        Kanal 4 : RMS 0.000001 bis 0.000017   (schwankt)
        Kanal 3 : Spitze 0.000031 = genau EIN Bit

    Eine Erkennung beim Start wuerde hier raten und laege oft falsch.
    Wird dagegen bei jeder Aufnahme der lauteste Kanal genommen, ist
    die Frage in dem Moment entschieden, in dem sie zaehlt: wenn
    jemand spricht. Schweigt alles, ist es gleichgueltig, welcher
    Kanal gewinnt — gesagt wurde ohnehin nichts.

    Das gilt fuer jedes Interface: PreSonus mit 18 Eingaengen,
    Focusrite Scarlett Solo mit zweien, Mikrofon auf Kanal 1, 2 oder 7.
    Einstellen muss der Benutzer dafuer nichts. Steht in config.json
    ausdruecklich ein Kanal (audio_kanal), gilt dieser — gespeichert
    ist gespeichert.
    """
    global AUFNAHME_FEHLER_GRUND, ACTIVE_KANAL
    if not quelle:
        # Ohne Ziel nimmt pw-record die Standardquelle — also
        # moeglicherweise ein voellig anderes Geraet, ohne es zu sagen.
        # Lieber gar nichts aufnehmen als heimlich das Falsche.
        AUFNAHME_FEHLER_GRUND = "keine PipeWire-Quelle benannt"
        return AUFNAHME_FEHLGESCHLAGEN

    import select
    kanaele = max(1, kanaele)
    gebraucht = int(duration * samplerate) * kanaele * 2      # s16 = 2 Byte
    try:
        strom = _pw_strom(quelle, kanaele, samplerate)
        _strom_leeren(strom)
        roh = b""
        ende = time.time() + duration + 10
        while len(roh) < gebraucht and time.time() < ende:
            bereit, _, _ = select.select([strom.stdout], [], [], 1.0)
            if not bereit:
                continue
            stueck = strom.stdout.read(min(262144, gebraucht - len(roh)))
            if not stueck:
                break                       # Strom abgerissen
            roh += stueck
    except Exception as e:
        AUFNAHME_FEHLER_GRUND = f"PipeWire-Aufnahme nicht moeglich: {e}"
        pw_strom_schliessen()
        return AUFNAHME_FEHLGESCHLAGEN

    if len(roh) < kanaele * 4:
        AUFNAHME_FEHLER_GRUND = "PipeWire lieferte nichts"
        pw_strom_schliessen()               # beim naechsten Mal neu aufbauen
        return AUFNAHME_FEHLGESCHLAGEN

    rest = len(roh) % (kanaele * 2)
    if rest:
        roh = roh[:-rest]
    daten = (np.frombuffer(roh, dtype=np.int16).astype(np.float32) / 32768.0)
    if kanaele == 1:
        return daten
    daten = daten.reshape(-1, kanaele)
    # Gesetzter Kanal, sonst der lauteste DIESER Aufnahme — die Regel
    # steht in _kanal_aus_block() und gilt auch fuer den VAD-Weg.
    return _kanal_aus_block(daten)


# Rahmenlaenge des VAD-Schnitts im PipeWire-Weg.
#
# 80 ms ist ein Kompromiss mit zwei harten Raendern: kuerzer wird der
# Pegel je Rahmen zu zappelig (einzelne Lautpausen innerhalb eines
# Wortes gelten dann als Satzende), laenger kostet jeder Rahmen
# Reaktionszeit, weil frueher nie abgebrochen wird als am Rahmenende.
# Der Frame-VAD im sounddevice-Weg nimmt 250 ms — dort geht es um
# ganze Saetze, hier um ein einzelnes Weckwort.
_PW_VAD_RAHMEN_S = 0.08


def _record_pipewire_vad(quelle: str, kanaele: int, kanal: int,
                         max_dauer: float, samplerate: int = 16000,
                         stille_s: float = 0.6, schwelle: float = 0.010,
                         min_sprache_s: float = 0.24):
    """Aufnahme ueber PipeWire, die am SATZENDE aufhoert — nicht an der Uhr.

    Der Unterschied zu _record_pipewire() ist eine einzige Zahl, und
    die kostete am 16.10.2026 fast sieben Sekunden je Weckwort.
    Gemessen im Protokoll:

        [scan] 'hey, comtux!'   Fenster insgesamt 11.9s

    "hey comtux" dauert gesprochen 1,2 s. Aufgenommen wurden 5 (im
    Wartezustand) bzw. 7 Sekunden, weil _record_pipewire() eine FESTE
    Dauer liest. Die restlichen 3,8 s waren Stille — und Stille ist
    nicht nur verlorene Wartezeit, sie ist auch Arbeit: sie wird
    uebertragen, in float32 gewandelt und von Whisper mitdekodiert.

    config.json hatte dafuer laengst einen Schalter, nur wirkte er
    nicht: sox_vad wird AUSSCHLIESSLICH in _record_sox() gelesen, und
    sobald es eine PipeWire-Quelle gibt, nimmt COMTUX ueber pw-record
    auf. Eine Einstellung, die nichts tut, ist schlimmer als keine —
    man glaubt, man habe etwas verbessert.

    Wie das Satzende gefunden wird:

      1. Der laufende Strom wird in Rahmen von _PW_VAD_RAHMEN_S
         gelesen, nicht in einem Stueck.
      2. Ein Rahmen gilt als Sprache, wenn sein Pegel ueber der
         Schwelle liegt. Die Schwelle ist nicht fest: mitgefuehrt wird
         der KLEINSTE bisher gesehene Rahmen als Grundrauschen, und
         gefordert wird das Vierfache davon. An einem leisen Mikrofon
         (papalook AF 925, gemessen RMS 0.0116 ueber eine volle
         Aufnahme) traegt eine feste Schwelle von 0.035 naemlich
         nicht — COMTUX wuerde das Satzende nie finden und wieder die
         ganze Dauer aufnehmen.
      3. Nach min_sprache_s Sprache beendet stille_s Stille die
         Aufnahme. Die Stille am Ende wird abgeschnitten; ein Rahmen
         bleibt als Luft stehen, damit kein Laut wegfaellt.

    Wurde gar nicht gesprochen, laeuft die volle max_dauer durch und
    das Ergebnis ist die Stille selbst — ABSICHTLICH, nicht als leeres
    Feld: ein leeres Feld heisst in audio_loop() "Aufnahme
    fehlgeschlagen" und zaehlt den Mikrofon-Fehlerzaehler hoch. Die
    Pegelpruefung dahinter verwirft Stille ohnehin, ohne Whisper
    anzufassen.

    Die Kanalwahl ist dieselbe wie in _record_pipewire() und steht
    dort begruendet: entschieden wird je Aufnahme am lautesten Kanal,
    es sei denn, in config.json steht ausdruecklich einer.
    """
    global AUFNAHME_FEHLER_GRUND, ACTIVE_KANAL
    PW_VAD_RUHE["rms"] = None            # kein alter Wert bleibt stehen
    if not quelle:
        AUFNAHME_FEHLER_GRUND = "keine PipeWire-Quelle benannt"
        return AUFNAHME_FEHLGESCHLAGEN

    import select
    kanaele     = max(1, kanaele)
    rahmen_byte = max(2 * kanaele,
                      int(_PW_VAD_RAHMEN_S * samplerate) * kanaele * 2)
    max_rahmen    = max(1, int(max_dauer / _PW_VAD_RAHMEN_S))
    stille_rahmen = max(1, round(stille_s / _PW_VAD_RAHMEN_S))
    min_rahmen    = max(1, round(min_sprache_s / _PW_VAD_RAHMEN_S))

    stuecke, sprach_rahmen, stille_lauf = [], 0, 0
    gesprochen, rausch = False, None
    try:
        strom = _pw_strom(quelle, kanaele, samplerate)
        _strom_leeren(strom)
        ende = time.time() + max_dauer + 10
        for _ in range(max_rahmen):
            roh = b""
            while len(roh) < rahmen_byte and time.time() < ende:
                bereit, _, _ = select.select([strom.stdout], [], [], 1.0)
                if not bereit:
                    continue
                stueck = strom.stdout.read(rahmen_byte - len(roh))
                if not stueck:
                    break                   # Strom abgerissen
                roh += stueck
            if len(roh) < rahmen_byte:
                break                       # abgerissen oder Zeit um
            stuecke.append(roh)
            werte = (np.frombuffer(roh, dtype=np.int16)
                     .astype(np.float32) / 32768.0)
            # Auf DEM Kanal messen, auf dem das Mikrofon steckt — nicht
            # ueber alle gemischt. Ueber 18 Kanaele geteilt lag Heikos
            # Sprache um sqrt(18) = 4.24 zu niedrig und blieb unter der
            # Schwelle; Begruendung samt Messung in _kanal_aus_block().
            # merken=False: ein 80-ms-Rahmen darf die Kanalanzeige nicht
            # zwoelf Mal je Sekunde umwerfen.
            if kanaele > 1 and werte.size >= kanaele:
                werte = _kanal_aus_block(werte.reshape(-1, kanaele),
                                         merken=False)
            pegel = float(np.sqrt(np.mean(werte ** 2))) if werte.size else 0.0
            rausch = pegel if rausch is None else min(rausch, pegel)
            if pegel >= max(schwelle, rausch * 4.0):
                gesprochen, sprach_rahmen, stille_lauf = True, sprach_rahmen + 1, 0
            elif gesprochen:
                stille_lauf += 1
                if (stille_lauf >= stille_rahmen
                        and sprach_rahmen >= min_rahmen):
                    break
    except Exception as e:
        AUFNAHME_FEHLER_GRUND = f"PipeWire-Aufnahme nicht moeglich: {e}"
        pw_strom_schliessen()
        return AUFNAHME_FEHLGESCHLAGEN

    if not stuecke:
        AUFNAHME_FEHLER_GRUND = "PipeWire lieferte nichts"
        pw_strom_schliessen()               # beim naechsten Mal neu aufbauen
        return AUFNAHME_FEHLGESCHLAGEN

    roh  = b"".join(stuecke)
    rest = len(roh) % (kanaele * 2)
    if rest:
        roh = roh[:-rest]
    daten = (np.frombuffer(roh, dtype=np.int16).astype(np.float32) / 32768.0)
    if kanaele > 1:
        daten = _kanal_aus_block(daten.reshape(-1, kanaele))

    # Die Stille am Ende wurde nur aufgenommen, um das Satzende zu
    # erkennen — Whisper braucht sie nicht. Derselbe Schnitt wie im
    # sounddevice-Weg, ein Rahmen bleibt als Luft stehen.
    if gesprochen and stille_lauf > 1:
        schnitt = int((stille_lauf - 1) * _PW_VAD_RAHMEN_S * samplerate)
        if 0 < schnitt < len(daten) - int(0.3 * samplerate):
            daten = daten[:len(daten) - schnitt]
    PW_VAD_RUHE["rms"] = rausch          # leisester Rahmen dieser Aufnahme
    return np.ascontiguousarray(daten, dtype=np.float32)


def _kanal_pegel_aus_datei(datei: str, kanaele: int) -> list:
    """Spitze und Grundrauschen je Kanal einer fertigen Aufnahme."""
    werte = []
    for k in range(1, kanaele + 1):
        a = subprocess.run(["sox", datei, "-n", "remix", str(k), "stat"],
                           capture_output=True, text=True, timeout=15)
        spitze = rausch = 0.0
        for zeile in (a.stderr or "").splitlines():
            try:
                if "Maximum amplitude" in zeile:
                    spitze = abs(float(zeile.split(":")[1].strip()))
                elif "RMS" in zeile and "amplitude" in zeile:
                    rausch = abs(float(zeile.split(":")[1].strip()))
            except ValueError:
                pass
        werte.append((k, spitze, rausch))
    return werte


def _kanal_waehlen(werte: list) -> tuple:
    """Welcher Kanal fuehrt das Mikrofon? Rueckgabe (kanal, pegel).

    Entschieden wird am GRUNDRAUSCHEN, nicht an einer festen Schwelle.
    Grund: am 13.10.2026 gemessen, Shure SM7B auf Kanal 4 eines PreSonus
    Studio 1824c, Regler mittig, stiller Raum:

        Kanal  3 : Spitze 0.000031   Rauschen 0.000004
        Kanal  4 : Spitze 0.002777   Rauschen 0.000596
        alle anderen: exakt 0.000000

    Absolut ist das leise — 0.000596 liegt UNTER PEGEL_STUMM. Im
    Verhaeltnis ist es eindeutig: 149-mal so viel wie der naechste
    Kanal. Ein angeschlossenes Mikrofon rauscht immer ein wenig, ein
    leerer Eingang liefert bitgenaue Nullen. Dieses Verhaeltnis traegt
    auf jedem Interface, unabhaengig von Regler und Empfindlichkeit.

    Liegen mehrere Kanaele gleichauf (Stereomikrofon), wird NICHT
    gewaehlt — dann ist der Standardweg richtig.
    """
    if not werte:
        return 0, 0.0
    sortiert = sorted(werte, key=lambda w: w[2], reverse=True)
    kanal, spitze, rausch = sortiert[0]
    if rausch <= 0.0 and spitze <= 0.0:
        return 0, 0.0                      # nirgends kommt etwas an
    zweiter = sortiert[1][2] if len(sortiert) > 1 else 0.0
    if rausch >= max(5.0 * zweiter, 1e-6) or spitze >= PEGEL_STUMM:
        return kanal, spitze
    return 0, 0.0                          # kein Kanal sticht heraus


def kanal_mit_signal(alsa_geraet: str, sekunden: float = 2.0) -> tuple:
    """Welcher Eingang eines Mehrkanal-Geraets fuehrt wirklich Signal?

    Rueckgabe: (kanal, pegel). (0, 0.0) wenn nichts herausragt.

    Hintergrund: ein Audiointerface meldet sich als EIN Geraet mit
    vielen Kanaelen. Das PreSonus Studio 1824c erscheint als
    "pro-input-0" mit 18 Kanaelen, ein Focusrite Scarlett Solo mit
    zweien. Fordert ein Programm davon einen Kanal an, bekommt es den
    ERSTEN — steckt das Mikrofon auf Kanal 4, hoert es nichts, obwohl
    alles richtig angeschlossen ist.

    Gesucht wird bevorzugt ueber PipeWire: das geht auch dann, wenn die
    Karte gerade benutzt wird. Der direkte ALSA-Weg braeuchte die
    alleinige Kontrolle und scheitert dann mit "Device or resource
    busy" — genau daran ist es am 13.10.2026 gescheitert.

    Aufgenommen wird EINMAL ueber alle Kanaele, ausgewertet wird danach
    aus derselben Datei. Das belegt das Geraet nur einmal und ist
    schneller, als Kanal fuer Kanal aufzunehmen.
    """
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        roh = f.name
    try:
        kanaele = 0
        # --- Weg 1: PipeWire, geht auch bei belegter Karte ---
        if pw_record_da():
            for quelle, hw, kan in pipewire_eingaenge():
                if hw == alsa_geraet and kan > 1:
                    pr = subprocess.Popen(
                        ["pw-record", "--target", quelle,
                         "--channels", str(kan), "--rate", "48000",
                         "--format", "s16", roh],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)
                    try:
                        pr.wait(timeout=sekunden)
                    except subprocess.TimeoutExpired:
                        pass
                    pr.terminate()
                    try:
                        pr.wait(timeout=3)
                    except Exception:
                        pr.kill()
                    if os.path.getsize(roh) > 1000:
                        kanaele = kan
                    break

        # --- Weg 2: direkt ueber ALSA, wenn PipeWire nichts hergab ---
        if not kanaele:
            r = subprocess.run(
                ["sox", "-q", "-r", "48000", "-b", "24", "-t", "alsa",
                 alsa_geraet, roh, "trim", "0", str(sekunden)],
                capture_output=True, text=True, timeout=sekunden + 15)
            if r.returncode != 0 or not os.path.exists(roh):
                return 0, 0.0
            i = subprocess.run(["sox", "--i", "-c", roh],
                               capture_output=True, text=True, timeout=10)
            try:
                kanaele = int(i.stdout.strip())
            except ValueError:
                return 0, 0.0

        if kanaele <= 1:
            return 0, 0.0          # einkanalig: hier gibt es nichts zu waehlen
        return _kanal_waehlen(_kanal_pegel_aus_datei(roh, kanaele))
    except Exception:
        return 0, 0.0
    finally:
        try:
            os.unlink(roh)
        except OSError:
            pass


def alsa_geraete_auflisten() -> list:
    """ALSA-Aufnahmegeraete als (hw-Name, Beschreibung) aus 'arecord -l'."""
    try:
        r = subprocess.run(["arecord", "-l"], capture_output=True,
                           text=True, timeout=5)
    except Exception:
        return []
    gefunden = []
    for zeile in r.stdout.splitlines():
        # "card 1: S1824c [Studio 1824c], device 0: USB Audio [USB Audio]"
        t = re.match(r"^(?:card|Karte) (\d+): \S+ \[([^\]]+)\], "
                     r"(?:device|Gerät) (\d+)", zeile)
        if t:
            # Die Schleifenschaltung (snd-aloop) ist kein Mikrofon. Sie ist
            # immer da, laesst sich immer oeffnen und liefert immer fast
            # nichts (gemessen 13.10.2026: Pegel 0.00003). Stand sie in der
            # Liste, wanderte COMTUX bei der Geraetesuche genau dorthin und
            # war danach endgueltig taub — der Weg zurueck fand sich nicht
            # mehr, weil sich der Loopback ja oeffnen liess. Der PipeWire-Weg
            # wirft sie schon in merken() heraus; hier fehlte das.
            if "loopback" in t.group(2).lower():
                continue
            gefunden.append((f"hw:{t.group(1)},{t.group(3)}", t.group(2)))
    return gefunden


def _pw_pegel(quelle: str, kanaele: int, sekunden: float = 0.8) -> float:
    """Spitzenpegel einer PipeWire-Quelle. -1.0 = gar keine Aufnahme."""
    audio = _record_pipewire(quelle, kanaele, aktiver_kanal(),
                             sekunden, 16000)
    if not audio.size:
        return -1.0
    return float(np.abs(audio).max())


# Nach so vielen Sekunden ohne ein einziges erkanntes Wort schaut COMTUX
# nach, ob woanders gesprochen wird. 45 Sekunden sind lang genug, dass
# eine normale Sprechpause nichts ausloest, und kurz genug, dass ein
# umgestecktes Kabel nicht den Abend kostet.
SPRACHE_SUCHE_NACH = 45.0

# Ab diesem Pegel gilt ein Eingang als "da spricht jemand". Gemessen am
# 13.10.2026: ein unbenutzter Eingang rauscht mit bis zu 0.014 (papalook
# AF 925, ein einfaches USB-Mikrofon). Darueber muss die Grenze liegen,
# sonst wandert COMTUX zum lautesten Rauschen statt zur Stimme.
SPRACHE_PEGEL = 0.02


def mikrofon_automatik() -> bool:
    """Darf COMTUX sich selbst ein anderes Mikrofon suchen?

    Fehlt der Schluessel, gilt NEIN. Eine Konfiguration von vor dem
    24.10.2026 kennt ihn nicht, und sie darf nicht heimlich das alte
    Verhalten behalten — genau darum geht es.
    """
    # Hauptauftrag 3 (11.11.2026): die Betriebsart entscheidet. "fest" und
    # "systemstandard" bleiben beim alten Schalter (Standard: kein Wechsel).
    if betriebsart() == "automatik":
        return True
    return bool(APPCONFIG.get("mikrofon_automatik", False))


# Der freigegebene Satz, wenn das gewaehlte Mikrofon schweigt.
# Wortlaut von Heiko am 24.10.2026 ausgewaehlt (seine Nummer 2).
MIKRO_STILL_TEXT = ("Auf {geraet} kommt kein Signal an. "
                    "Pruefe Gain und Phantomspeisung.")

# Der Hinweis darf nicht alle 45 Sekunden wiederkommen: die Suche
# laeuft nach jeder langen Stille, und ein Satz, der staendig kommt,
# wird nicht mehr gehoert. Gemerkt wird, dass schon gesagt wurde;
# zurueckgesetzt wird es, sobald wieder Signal da war.
_MIKRO_STILL_GESAGT = [False]


def mikro_signal_vergessen() -> None:
    """Naechste Stille darf wieder angesagt werden."""
    _MIKRO_STILL_GESAGT[0] = False
    _MIKRO_URSACHE_GESAGT[0] = ""
    mikro_zustand_merken("ok", "", MIKRO_ZUSTAND.get("quelle", ""))
    AUDIOHILFE.update(satz="", aktion="", ziel="", zeit="")   # Hauptauftrag 4: kein alter Rat bleibt stehen


# Ab welcher Spitze ein Eingang als LEBENDIG gilt.
#
# Gemessen am 24.10.2026 abends am Studio 1824c, Kanal 4:
#
#   tot           Spitze 0.000031   das ist exakt 1 LSB bei 16 Bit,
#                                   also digitale Stille
#   lebend, still Spitze 0.001007   stiller Raum, niemand spricht
#   lebend, still Spitze 0.009827   dasselbe am papalook AF 925
#
# 0.0002 liegt sechsfach ueber dem toten und fuenffach unter dem
# leisesten lebenden Wert. Absichtlich NICHT bei PEGEL_STUMM (0.002):
# das stille 1824c laege darunter und waere faelschlich tot.
MIKRO_LEBT_GRENZE = 0.0002


def mikro_pegel_jetzt() -> float:
    """Was kommt gerade am gewaehlten Mikrofon an? -1.0 = nicht messbar.

    Zurueck kommt die Spitze, nicht der Effektivwert: gesucht ist die
    Unterscheidung "Strom kommt an" gegen "digitale Stille", und dafuer
    ist die Spitze das robustere Mass.
    """
    try:
        if ACTIVE_PW_QUELLE:
            return _pw_pegel(ACTIVE_PW_QUELLE,
                             max(1, int(ACTIVE_PW_KANAELE or 1)))
    except Exception:
        pass
    try:
        if ACTIVE_ALSA_DEVICE:
            return float(sox_pegel(ACTIVE_ALSA_DEVICE, 0.8))
    except Exception:
        pass
    return -1.0


def mikro_kein_signal(gui=None, geraet: str = "") -> bool:
    """Sagt, dass das gewaehlte Mikrofon schweigt — und wechselt NICHT.

    Gibt immer False zurueck: "nicht gewechselt". Die Aufrufer werten
    genau das aus.

    GEMESSEN WIRD ZUERST (24.10.2026, Korrektur an 1e3e0cc): bis dahin
    stand in allen drei Suchfunktionen

        if not mikrofon_automatik():
            return mikro_kein_signal(gui)

    und damit kam der Satz, sobald die Suche ansprang — OHNE dass
    irgendwo ein Pegel angesehen wurde. Die Suche springt nach 45 s
    ohne durchgekommene Aufnahme an (SPRACHE_SUCHE_NACH), und
    "durchgekommen" heisst ueber min_aufnahme_rms = 0.012. Heikos
    Saetze lagen am selben Abend bei 0.0020 bis 0.0098. Also: seine
    Sprache wurde als zu leise verworfen, die Frist lief weiter, und
    nach 45 s sagte COMTUX "kommt kein Signal an", waehrend das
    Mikrofon die ganze Zeit lieferte. Nachgemessen mit pw-record:
    Kanal 4 Spitze 0.001007, also lebendig.

    WARUM es diese Funktion gibt (24.10.2026): im Protokoll stand
    "Mikrofon gewechselt auf usb-Sunplus_IT_Co_papalook_AF_925-02",
    waehrend in den Einstellungen das Studio 1824c stand und auch die
    PipeWire-Standardquelle unveraendert darauf zeigte. Heiko: "Ich
    habe nichts umgestellt."

    Seine Regel seitdem: COMTUX wechselt das Mikrofon NIE von selbst.
    Schweigt das gewaehlte, wird das gesagt und angezeigt — mehr nicht.
    Wer sucht, entscheidet damit, und diese Entscheidung gehoert ihm.
    """
    name = geraet or str(ACTIVE_AUDIO_DEVICE_NAME or "das Mikrofon")

    # Seit Hauptauftrag 2 (11.11.2026): ZUERST die Tatsachen — fehlt, Monitor,
    # Fehlerzustand, stumm, Rate. Liegt eine vor, ist sie die Meldung; der
    # Satz mit Gain und Phantomspeisung kommt nur ohne gemessene Ursache.
    if mikro_ursache_pruefen(gui, name):
        return False
    _MIKRO_URSACHE_GESAGT[0] = ""      # keine Ursache mehr: naechste darf wieder angesagt werden

    # Erst messen, dann reden.
    spitze = mikro_pegel_jetzt()
    if spitze >= MIKRO_LEBT_GRENZE:
        # Es liegt Signal an — der Satz waere falsch. Gesprochen wird
        # nichts; ins Terminal gehoert es trotzdem, denn 45 Sekunden
        # ohne verstandenes Wort sind auch dann eine Auffaelligkeit.
        print(f"{DIM}  45 s nichts verstanden, aber am Eingang liegt "
              f"Signal (Spitze {spitze:.5f}) — nicht angesagt{RST}",
              flush=True)
        return False
    if spitze < 0.0:
        # Nicht messbar. Dann gilt wie bisher die Ansage: lieber einmal
        # zu viel gewarnt als stumm bleiben, wenn wirklich nichts kommt.
        print(f"{DIM}  Pegel nicht messbar — Zustand ohne Befund, Ansage wie bisher{RST}",
              flush=True)
        mikro_zustand_merken("pegel_unmessbar", "Pegel nicht messbar, Zustand ohne Befund", name)

    if not _MIKRO_STILL_GESAGT[0]:
        _MIKRO_STILL_GESAGT[0] = True
        satz = MIKRO_STILL_TEXT.format(geraet=name)
        print(f"{Y}  {satz}{RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.add_log, satz)
            _status = getattr(gui, "set_status", None)
            if callable(_status):
                gui_spaeter(gui, _status, "Kein Signal", "#ff9900")
        ansage(satz, gui)
    return False


def _besser_suchen_alsa(gui=None) -> bool:
    """Dasselbe wie mikrofon_besser_suchen, aber ohne PipeWire.

    Anlass (13.10.2026, nachts): "ich habe gerade wieder ein anderes
    Mikro angesteckt, welches sage ich nicht, das muss COMTUX
    erkennen." Es hat es nicht erkannt — und zwar nicht aus Zufall.

    mikrofon_besser_suchen() steigt in der ersten Zeile aus, wenn es
    keine PipeWire-Quelle gibt. Bei "audio_backend": "sox" gibt es
    keine: dieser Weg nimmt ueber "hw:" auf und setzt ACTIVE_PW_QUELLE
    nie. Damit war die 45-Sekunden-Pruefung auf genau dem Weg
    abgeschaltet, auf dem dieser Rechner laeuft. Dazu ueberspringt
    "audio_backend": "sox" schon beim Start die ganze Geraetesuche
    (audio_device_waehlen, Schritt 0a) — COMTUX nahm sox_alsa_geraet
    und sah nie wieder nach. Ein neu angestecktes Mikrofon fiel nur
    auf, wenn das eingestellte VOLLSTAENDIG verstummte; lieferte es
    noch sein Grundrauschen, blieb COMTUX dort sitzen. Gemessen in
    derselben Nacht: papalook AF 925 auf hw:1,0 mit Spitze 0.271,
    waehrend COMTUX am Studio 1824c auf Kanal 4 mit 0.0057 hing — 47
    mal leiser, und trotzdem gewann es.

    Gewechselt wird nach derselben Regel wie im PipeWire-Zweig: nur zu
    einem Eingang, auf dem WIRKLICH gesprochen wird (ueber
    SPRACHE_PEGEL) und der dreimal lauter ist als der aktuelle. Sonst
    wandert COMTUX zum lautesten Rauschen statt zur Stimme.
    """
    # Heikos Regel vom 24.10.2026: COMTUX wechselt das Mikrofon NIE von
    # selbst. Schweigt das gewaehlte, wird das gesagt und angezeigt —
    # umgeschaltet wird nicht. Begruendung in mikro_kein_signal() und
    # im _doku_mikrofon_automatik der config.json.
    if not mikrofon_automatik():
        return mikro_kein_signal(gui)

    global ACTIVE_ALSA_DEVICE, ACTIVE_AUDIO_DEVICE_NAME, ACTIVE_KANAL

    geraete = alsa_geraete_auflisten()
    if len(geraete) < 2:
        return False

    aktuell_hw = hw_vereinheitlichen(ACTIVE_ALSA_DEVICE or "")

    # Dieselbe Regel wie im PipeWire-Zweig: eine ausdrueckliche Wahl
    # wird nicht ueberstimmt. Steht in der Konfiguration ein Mikrofon
    # und laeuft COMTUX schon darauf, wird hier nichts mehr gesucht.
    wunsch = gewuenschtes_geraet()
    if wunsch:
        for hw, name in geraete:
            if (hw_vereinheitlichen(hw) == aktuell_hw
                    and wunsch.lower() in name.lower()):
                return False

    # Der aktuelle Eingang wird auf SEINEM Kanal gemessen, nicht auf
    # Kanal 1 — sonst vergleicht man die Stimme auf Eingang 4 mit einem
    # leeren Eingang 1 und wechselt bei jeder Pruefung.
    aktuell_pegel = 0.0
    if aktuell_hw:
        p = sox_pegel(aktuell_hw, 0.6, max(aktiver_kanal(), 1))
        aktuell_pegel = max(p, 0.0)

    bester = None
    for hw, name in geraete:
        hw = hw_vereinheitlichen(hw)
        if hw == aktuell_hw:
            continue
        pegel = sox_pegel(hw, 0.6)
        if pegel < 0:
            continue                      # laesst sich nicht oeffnen
        kanal = 0
        if pegel < SPRACHE_PEGEL:
            # Vielleicht liegt die Stimme auf einem anderen Eingang
            # desselben Interfaces.
            kanal, kpegel = kanal_mit_signal(hw)
            if kanal:
                pegel = kpegel
        if bester is None or pegel > bester[0]:
            bester = (pegel, hw, name, kanal)

    if not bester:
        return False

    pegel, hw, name, kanal = bester
    if pegel < SPRACHE_PEGEL or pegel < 3.0 * max(aktuell_pegel, 1e-6):
        return False

    ACTIVE_ALSA_DEVICE = hw
    ACTIVE_KANAL = kanal                  # 0 = Standardkanal, kein remix
    ACTIVE_AUDIO_DEVICE_NAME = f"{name} ({hw})"
    _zusatz = f", Eingang {kanal}" if kanal else ""
    print(f"{G}  Hier wird gesprochen: {name} ({hw}{_zusatz}), "
          f"Pegel {pegel:.4f}, bisher {aktuell_pegel:.4f} — "
          f"umgestellt.{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.set_status, f"Mikrofon: {name[:28]}", "#00ff88")
        gui_spaeter(gui, gui.add_log, f"Mikrofon gewechselt auf {name}")
    ansage(f"Ich hoere dich jetzt auf {name}.")
    return True


def mikrofon_besser_suchen(gui=None) -> bool:
    """Nach langem Schweigen nachsehen, ob woanders gesprochen wird.

    Anlass (13.10.2026): "ich wollte gerade auf einem anderen Kanal mein
    Mikro testen — nichts erkannt. Das ist voll doof fuer
    Musikproduzenten, egal welches Audiointerface."

    Dahinter steckt ein Unterschied in der Bauart. Bei einem Geraet wie
    dem PreSonus Studio 1824c sind alle 18 Eingaenge EIN Strom — dort
    sucht sich COMTUX den richtigen bei jeder Aufnahme selbst, ein
    Umstecken faellt gar nicht auf. Beim Focusrite Scarlett Solo ist
    jeder Eingang eine EIGENE Quelle: wer das Kabel von Eingang 1 nach
    2 steckt, wechselt damit das Geraet, nicht den Kanal.

    Die Taubheits-Erkennung half dort nicht. Sie verlangt bitgenaue
    Stille, und die gibt es auf echter Hardware nicht: gemessen rauschte
    jeder unbenutzte Eingang zwischen 0.00006 und 0.014 — immer ueber
    der Grenze. COMTUX schaute also nie wieder nach.

    Darum diese zweite Pruefung. Sie laeuft nicht nach Stille, sondern
    nach langem SCHWEIGEN: ist seit 45 Sekunden kein Wort erkannt
    worden, werden alle Eingaenge kurz gemessen. Gewechselt wird nur,
    wenn woanders wirklich gesprochen wird — deutlich ueber dem
    Grundrauschen und deutlich lauter als der aktuelle Eingang. Sonst
    bliebe COMTUX am lautesten Rauschen haengen statt an der Stimme.
    """
    # Heikos Regel vom 24.10.2026: COMTUX wechselt das Mikrofon NIE von
    # selbst. Schweigt das gewaehlte, wird das gesagt und angezeigt —
    # umgeschaltet wird nicht. Begruendung in mikro_kein_signal() und
    # im _doku_mikrofon_automatik der config.json.
    if not mikrofon_automatik():
        return mikro_kein_signal(gui)
    # Hauptauftrag 3: liegt an der aktiven Quelle ein GEMESSENER Befund
    # vor (stumm, Fehler, Monitor, Takt), wird nach Tatsachen neu
    # gewaehlt. Stille allein bleibt kein Grund — darunter laeuft weiter
    # die alte Regel "woanders wird wirklich gesprochen". Eine Quelle,
    # die ganz verschwunden ist, bricht den Strom ab und landet ueber den
    # Fehlerzaehler des Loops in mikrofon_ersatz_suchen().
    global ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE, ACTIVE_ALSA_DEVICE
    global ACTIVE_AUDIO_DEVICE_NAME
    if ACTIVE_PW_QUELLE and next((g for n, _h, _k, g in quellen_kandidaten()
                                  if n == ACTIVE_PW_QUELLE), ""):
        mikro_ursache_pruefen(gui)          # Befund melden (Ebene A)
        return quelle_waehlen_automatisch(gui, "ursache")

    # Steht das GEWAEHLTE Geraet schon an, ist diese Suche fertig,
    # bevor sie beginnt.
    #
    # Die Pruefung weiter unten kam zu demselben Ergebnis ("wir sind
    # auf dem gewaehlten Geraet -> return False"), aber erst NACH
    # pipewire_eingaenge() — und das heisst pw-dump plus Auswertung
    # aller Knoten, alle 45 Sekunden Schweigen, mitten in der
    # Lauschphase. Gemessen wurde dabei nichts, was die Antwort noch
    # haette aendern koennen.
    #
    # Das ist der Punkt, den Heiko am 14.10.2026 schon einmal
    # angemeldet hat: "wenn ich Studio 1824c: USB Audio einstelle,
    # muss explizit auch die Quelle genommen werden und aktiv sein."
    # Eine Auswahl, um die herum gesucht wird, ist keine Auswahl —
    # auch dann nicht, wenn die Suche am Ende dasselbe Geraet behaelt.
    _wunsch = _wunsch_quelle()                 # ein Chef (11.11.2026)
    if _wunsch and ACTIVE_PW_QUELLE:
        _w = _wunsch.lower()
        if (_w in ACTIVE_PW_QUELLE.lower()
                or _w in str(ACTIVE_AUDIO_DEVICE_NAME or "").lower()
                or _w in _PW_BESCHREIBUNG.get(ACTIVE_PW_QUELLE, "").lower()):
            return False

    if not (pw_record_da() and ACTIVE_PW_QUELLE):
        # Kein PipeWire-Strom — das ist der Normalfall bei
        # "audio_backend": "sox". Dann ueber ALSA messen statt
        # aussteigen; bis zum 13.10.2026 endete die Pruefung hier.
        return _besser_suchen_alsa(gui)
    eingaenge = pipewire_eingaenge()

    # Zuerst: ist das EINGESTELLTE Geraet wieder da?
    #
    # PipeWire-Quellen kommen und gehen. Am 13.10.2026 war die des
    # PreSonus beim Start nicht da, CT nahm das Scarlett — und blieb
    # dort, auch als sie Minuten spaeter zurueckkam. Die Wahl des
    # Benutzers muss sich zurueckholen koennen, sonst ist sie keine.
    wunsch = _wunsch_quelle()                  # ein Chef (11.11.2026)
    if wunsch:
        for quelle, hw, kanaele in eingaenge:
            passt = (wunsch.lower() in quelle.lower()
                     or wunsch.lower() in _PW_BESCHREIBUNG.get(
                         quelle, "").lower())
            if not passt:
                continue
            if quelle == ACTIVE_PW_QUELLE:
                # Wir sind auf dem GEWAEHLTEN Geraet. Hier endet die
                # Suche — und zwar ohne Blick darauf, ob woanders
                # lauter gesprochen wird.
                #
                # Ansage vom 14.10.2026: "wenn ich Studio 1824c: USB
                # Audio einstelle, muss explizit auch die Quelle
                # genommen werden und aktiv sein."
                #
                # Vorher lief die Messung unten trotzdem weiter und
                # stellte auf den lautesten Eingang um. Eine Auswahl,
                # die nach 45 Sekunden ueberstimmt wird, ist keine
                # Auswahl. Automatik gibt es weiter — aber nur, wenn
                # gar nichts eingestellt ist (leeres audio_quelle)
                # oder das Eingestellte sich nicht oeffnen laesst.
                return False
            # Das eingestellte Geraet ist wieder da: zurueck darauf.
            #
            # Gemessen wird hier nur noch eines — ob es sich
            # ueberhaupt oeffnen laesst. Ob es LAUT ist, entscheidet
            # nicht ueber die Wahl des Benutzers.
            #
            # Dazwischen stand am 14.10.2026 kurz die Regel "nur
            # zurueck, wenn es laut genug ist". Die kam aus einem
            # echten Fehler (COMTUX lief zwischen einem stillen und
            # einem lauten Eingang im Kreis), war als Antwort darauf
            # aber falsch: der stille Eingang war nicht leise, er war
            # kaputt — Taktquelle auf ADAT, danach Phantomspeisung
            # aus. Die Ursache lag in der Hardware, und eine
            # Automatik, die daraufhin ein anderes Mikrofon nimmt,
            # verdeckt sie nur. Ein leises Mikrofon ist ein Grund,
            # den Regler zu suchen.
            pegel_wunsch = _pw_pegel(quelle, kanaele, 0.6)
            pegel_jetzt  = (_pw_pegel(ACTIVE_PW_QUELLE,
                                      ACTIVE_PW_KANAELE, 0.6)
                            if ACTIVE_PW_QUELLE else 0.0)
            # Nur ein Eingang, der sich NICHT OEFFNEN laesst (-1),
            # haelt den Rueckweg auf. "Leise" reicht nicht: ein
            # leises Mikrofon ist ein Grund, den Regler zu suchen,
            # kein Grund, hinter dem Ruecken des Benutzers ein
            # anderes zu nehmen.
            if pegel_wunsch < 0:
                # Die Wahl bleibt gespeichert — sie greift wieder,
                # sobald das Geraet Ton liefert.
                print(f"{Y}  '{_PW_BESCHREIBUNG.get(quelle) or quelle}' "
                      f"ist wieder da, liefert aber nichts "
                      f"(Pegel {max(pegel_wunsch, 0.0):.5f}). Ich bleibe "
                      f"bei {ACTIVE_AUDIO_DEVICE_NAME} "
                      f"({pegel_jetzt:.4f}).{RST}", flush=True)
                if gui:
                    gui_spaeter(gui, gui.add_log,
                                f"{_PW_BESCHREIBUNG.get(quelle) or quelle}"
                                f" liefert keinen Ton — bleibe beim "
                                f"lauteren Eingang")
                break
            pw_strom_schliessen()
            ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = quelle, kanaele
            ACTIVE_ALSA_DEVICE = hw
            name = _PW_BESCHREIBUNG.get(quelle) or quelle
            ACTIVE_AUDIO_DEVICE_NAME = name
            print(f"{G}  '{name}' ist wieder da — zurueck auf dein "
                  f"eingestelltes Mikrofon.{RST}", flush=True)
            if gui:
                gui_spaeter(gui, gui.set_status,
                            f"Mikrofon: {name[:28]}", "#00ff88")
                gui_spaeter(gui, gui.add_log,
                            f"Zurueck auf {name}")
            ansage(f"Dein Mikrofon ist wieder da.")
            return True

    if len(eingaenge) < 2:
        return False

    gemessen = []
    for quelle, hw, kanaele in eingaenge:
        gemessen.append((_pw_pegel(quelle, kanaele, 0.6), quelle, hw, kanaele))
    aktuell = next((p for p, q, _h, _k in gemessen
                    if q == ACTIVE_PW_QUELLE), 0.0)

    gemessen.sort(key=lambda x: x[0], reverse=True)
    pegel, quelle, hw, kanaele = gemessen[0]
    if quelle == ACTIVE_PW_QUELLE:
        return False
    if pegel < SPRACHE_PEGEL or pegel < 3.0 * max(aktuell, 1e-6):
        return False

    pw_strom_schliessen()
    ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = quelle, kanaele
    ACTIVE_ALSA_DEVICE = hw
    name = _PW_BESCHREIBUNG.get(quelle) or quelle
    ACTIVE_AUDIO_DEVICE_NAME = name
    print(f"{G}  Hier wird gesprochen: {name} (Pegel {pegel:.4f}, "
          f"bisher {aktuell:.4f}) — umgestellt.{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.set_status, f"Mikrofon: {name[:28]}", "#00ff88")
        gui_spaeter(gui, gui.add_log, f"Mikrofon gewechselt auf {name}")
    ansage(f"Ich hoere dich jetzt auf {name}.")
    return True


def mikrofon_ersatz_suchen(gui=None) -> bool:
    """Sucht ein brauchbares Mikrofon, wenn das eingestellte schweigt.

    Anlass (13.10.2026): das PreSonus Studio 1824c war ausgeschaltet.
    hw:3,0 meldete bei jedem Versuch "Device or resource busy", COMTUX
    druckte ueber 60 Mal dieselbe Zeile und hoerte weiter einem Geraet
    zu, das es nicht gab. Dass daneben ein brauchbares Mikrofon steckte
    (papalook AF 925), hat es nie bemerkt.

    Gesucht wird ueber PipeWire, nicht ueber "hw:". Der Unterschied ist
    nicht Geschmack: "hw:" verlangt die alleinige Kontrolle ueber die
    Karte, und auf einem PipeWire-Desktop haelt die fast immer
    PipeWire. Ein Durchmessen ueber "hw:" meldet darum reihenweise
    "belegt" fuer Geraete, die vollkommen in Ordnung sind. Ueber
    PipeWire laesst sich jedes Geraet messen, auch ein benutztes.

    Dasselbe traegt das Aus- und wieder Einstecken: die Liste wird bei
    jedem Aufruf neu gelesen. Ein zurueckgekehrtes Geraet ist sofort
    wieder dabei, auch wenn es eine andere Kartennummer bekommen hat —
    ohne Neustart von COMTUX.

    Der ALSA-Weg bleibt als Rueckfall fuer Rechner ohne PipeWire
    (Docker, Server, aeltere Systeme).
    """
    # Heikos Regel vom 24.10.2026: COMTUX wechselt das Mikrofon NIE von
    # selbst. Schweigt das gewaehlte, wird das gesagt und angezeigt —
    # umgeschaltet wird nicht. Begruendung in mikro_kein_signal() und
    # im _doku_mikrofon_automatik der config.json.
    if not mikrofon_automatik():
        return mikro_kein_signal(gui)
    # Hauptauftrag 3: erst die Quellenwahl nach Tatsachen (Ebene B). Erst
    # wenn sie nichts findet, laeuft die alte Pegelsuche weiter.
    if quelle_waehlen_automatisch(gui, "ersatz"):
        return True

    global ACTIVE_ALSA_DEVICE, ACTIVE_AUDIO_DEVICE_NAME, AUDIO_BACKEND
    global ACTIVE_KANAL, ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE

    # ── Weg 1: ueber PipeWire ────────────────────────────────────────
    if pw_record_da():
        eingaenge = pipewire_eingaenge()
        if eingaenge:
            print(f"{Y}  Suche ein brauchbares Mikrofon "
                  f"({len(eingaenge)} Eingaenge)...{RST}", flush=True)
            bester = None
            for quelle, hw, kanaele in eingaenge:
                pegel = _pw_pegel(quelle, kanaele)
                if pegel < 0:
                    continue                  # liefert gar nichts
                # Bei praktisch gleichem Pegel — also in Stille —
                # entscheidet die Bauart des Eingangs, nicht der Zufall
                # der Reihenfolge.
                schluessel = (round(pegel, 4), _eingang_rang(quelle), pegel)
                if bester is None or schluessel > bester[0]:
                    bester = (schluessel, pegel, quelle, hw, kanaele)

            if bester and bester[1] > 0:
                _schl, pegel, quelle, hw, kanaele = bester
                gleich = (quelle == ACTIVE_PW_QUELLE)
                if not gleich:
                    pw_strom_schliessen()
                ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = quelle, kanaele
                ACTIVE_ALSA_DEVICE = hw
                AUDIO_BACKEND = "sox"       # Loop nimmt den PipeWire-Zweig
                ACTIVE_KANAL = 0            # je Aufnahme neu entschieden
                name = quelle.split(".")[1] if "." in quelle else quelle
                ACTIVE_AUDIO_DEVICE_NAME = name
                if not gleich:
                    print(f"{G}  Mikrofon gewechselt: {name} "
                          f"({hw}, {kanaele} Eingang(e), "
                          f"Pegel {pegel:.4f}){RST}", flush=True)
                    if gui:
                        gui_spaeter(gui, gui.set_status,
                                    f"Mikrofon: {name[:28]}", "#00ff88")
                        gui_spaeter(gui, gui.add_log,
                                    f"Mikrofon gewechselt auf {name}")
                    ansage("Das eingestellte Mikrofon antwortet nicht. "
                           "Ich nehme jetzt ein anderes.")
                else:
                    print(f"{G}  Mikrofon ist wieder da "
                          f"(Pegel {pegel:.4f}){RST}", flush=True)
                if gui:
                    tray_zustand_setzen(gui, "aktiv")
                return True

            print(f"{R}  Kein Mikrofon liefert Ton. Ist das Interface "
                  f"eingeschaltet und angesteckt?{RST}", flush=True)
            if gui:
                gui_spaeter(gui, gui.set_status, "Kein Mikrofon", "#ff4444")
                gui_spaeter(gui, gui.add_log, "Kein Eingang liefert Ton")
                tray_zustand_setzen(gui, "fehler")
            return False

    # ── Weg 2: direkt ueber ALSA (Rechner ohne PipeWire) ─────────────
    aktuell = ACTIVE_ALSA_DEVICE
    if aktuell:
        kanal, pegel = kanal_mit_signal(aktuell)
        if kanal and kanal != aktiver_kanal():
            ACTIVE_KANAL = kanal
            AUDIO_BACKEND = "sox"
            print(f"{G}  Signal liegt auf Eingang {kanal} von "
                  f"'{ACTIVE_AUDIO_DEVICE_NAME}' (Pegel {pegel:.4f}) "
                  f"— umgestellt.{RST}", flush=True)
            if gui:
                gui_spaeter(gui, gui.add_log,
                            f"Mikrofon liegt auf Eingang {kanal}")
            ansage(f"Ich habe dein Mikrofon auf Eingang {kanal} gefunden.")
            return True

    kandidaten = [(hw, name) for hw, name in alsa_geraete_auflisten()
                  if hw != aktuell]
    if not kandidaten:
        print(f"{Y}  Kein anderes Aufnahmegeraet vorhanden.{RST}", flush=True)
        return False

    print(f"{Y}  Suche ein anderes Mikrofon "
          f"({len(kandidaten)} Kandidaten)...{RST}", flush=True)
    offen = []
    for hw, name in kandidaten:
        pegel = sox_pegel(hw, 0.7)
        if pegel < 0:
            continue                      # laesst sich nicht einmal oeffnen
        kanal = 0
        if pegel < PEGEL_STUMM:
            # Oeffnet sich, liefert aber nichts: vielleicht liegt das
            # Signal nur auf einem anderen Eingang. Gilt fuer jedes
            # Mehrkanal-Interface, nicht nur fuer ein bestimmtes.
            kanal, kpegel = kanal_mit_signal(hw)
            if kanal:
                pegel = kpegel
        offen.append((pegel, hw, name, kanal))

    if not offen:
        print(f"{R}  Kein Mikrofon ist ansprechbar. Ist das Interface "
              f"eingeschaltet?{RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.set_status, "Kein Mikrofon", "#ff4444")
            gui_spaeter(gui, gui.add_log, "Kein Aufnahmegeraet ansprechbar")
            tray_zustand_setzen(gui, "fehler")
        return False

    offen.sort(key=lambda x: x[0], reverse=True)
    pegel, hw, name, kanal = offen[0]
    ACTIVE_ALSA_DEVICE = hw
    ACTIVE_KANAL = kanal              # 0 = Standardkanal, kein remix noetig
    ACTIVE_AUDIO_DEVICE_NAME = f"{name} ({hw})"
    AUDIO_BACKEND = "sox"
    _zusatz = f", Eingang {kanal}" if kanal else ""
    print(f"{G}  Mikrofon gewechselt: {name} ({hw}{_zusatz}), "
          f"Pegel {pegel:.4f}{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.set_status, f"Mikrofon: {name}", "#00ff88")
        gui_spaeter(gui, gui.add_log, f"Mikrofon gewechselt auf {name}")
    if pegel < PEGEL_STUMM:
        print(f"{Y}  Achtung: dieses Mikrofon liefert kaum Pegel "
              f"({pegel:.5f}).{RST}", flush=True)
    ansage(f"Das eingestellte Mikrofon antwortet nicht. "
           f"Ich nehme jetzt {name}.")
    return True

class _BerichtModus(Exception):
    """Signal: nur den Audio-Bericht zeigen, keinen Instanz-Lock nehmen."""


def soundsystem_erkennen() -> str:
    """Welches Audio-System laeuft gerade — nicht welches installiert ist.

    Die Unterscheidung ist wichtig: ALSA ist immer da (es ist der
    Kernel-Teil), PipeWire oder PulseAudio liegen darueber. Wer nur
    "ALSA" meldet, sagt nichts darueber, wer die Geraete wirklich
    vergibt.
    """
    teile = []
    for name, anzeige in (("pipewire", "PipeWire"),
                          ("wireplumber", "WirePlumber"),
                          ("pulseaudio", "PulseAudio"),
                          ("jackd", "JACK"),
                          ("jackdbus", "JACK")):
        try:
            r = subprocess.run(["pgrep", "-x", name],
                               capture_output=True, timeout=3)
            if r.returncode == 0 and anzeige not in teile:
                teile.append(anzeige)
        except Exception:
            pass
    if not teile:
        return "ALSA direkt (kein PipeWire, kein PulseAudio)"
    return " + ".join(teile) + " ueber ALSA"


def audio_bericht(pegel_messen: bool = False) -> None:
    """Zeigt im Terminal, was COMTUX an Audio vorfindet.

    Entstanden aus einem konkreten Fall: COMTUX wechselte auf das Studio
    1824c, bekam dort Stille und hoerte nichts mehr — im Terminal stand
    nur "Kein Signal". Was fehlte, war die Uebersicht: welches Soundsystem
    vergibt die Geraete, welche gibt es, und bei welchem kommt wirklich
    Ton an.

    pegel_messen=True nimmt von jedem Geraet eine Sekunde auf. Das dauert,
    beantwortet aber die eigentliche Frage: liefert es Ton oder nicht.
    """
    print()
    print(f"{W}{'─' * 72}{RST}")
    print(f"{C}  AUDIO-BERICHT{RST}")
    print(f"{W}{'─' * 72}{RST}")
    print(f"  {W}Soundsystem :{RST} {soundsystem_erkennen()}")

    # Laeuft COMTUX schon, haelt es das Mikrofon besetzt. Andere Geraete
    # melden dann "STILL", obwohl sie in Ruhe Ton liefern wuerden. Ohne
    # diesen Hinweis fuehrt der Bericht in die Irre.
    try:
        _r = subprocess.run(["pgrep", "-f", "comtux_kern.py"],
                            capture_output=True, text=True, timeout=3)
        _fremd = [z for z in _r.stdout.split() if z != str(os.getpid())]
    except Exception:
        _fremd = []
    if _fremd:
        print(f"  {Y}Achtung     :{RST} COMTUX laeuft bereits "
              f"(PID {', '.join(_fremd)}) und belegt das Mikrofon.")
        print(f"      {DIM}Fremde Geraete koennen darum 'STILL' melden. "
              f"Fuer eine saubere Messung COMTUX beenden.{RST}")

    # ALSA-Karten: das ist die Hardware-Sicht, unabhaengig von PipeWire.
    try:
        r = subprocess.run(["arecord", "-l"], capture_output=True,
                           text=True, timeout=5)
        karten = [z.strip() for z in r.stdout.splitlines()
                  if z.startswith(("card", "Karte"))]
    except Exception:
        karten = []
    _sox = sox_verfuegbar()
    if _sox:
        print(f"  {W}SoX         :{RST} {_sox} "
              f"{DIM}(zweiter Weg zum Mikrofon, eigener Prozess){RST}")
    else:
        print(f"  {W}SoX         :{RST} {DIM}nicht installiert "
              f"(pacman -S sox){RST}")

    print(f"  {W}ALSA-Karten :{RST} {len(karten)} mit Aufnahme")
    for k in karten:
        print(f"      {DIM}{k[:66]}{RST}")

    # Jede Karte einmal direkt messen — unabhaengig von PortAudio und
    # PipeWire. Das trennt "COMTUX kommt nicht dran" von "da liegt kein
    # Signal an": beim Studio 1824c war Letzteres der Fall, und ohne
    # diese Messung sucht man den Fehler in der Software.
    if _sox and pegel_messen:
        print(f"  {W}Direkt an der Karte gemessen (ueber SoX):{RST}")
        for hw, beschreibung in alsa_geraete_auflisten():
            pegel = sox_pegel(hw, 1.0)
            if pegel < 0:
                urteil = (f"{DIM}nicht messbar — meist weil COMTUX oder ein "
                          f"anderes Programm die Karte haelt{RST}")
            elif pegel < PEGEL_STUMM:
                urteil = f"{R}STILL ({pegel:.5f}) — da liegt nichts an{RST}"
            elif pegel < 0.02:
                urteil = (f"{G}Grundpegel {pegel:.5f}{RST} "
                          f"{DIM}(Eigenrauschen, niemand spricht){RST}")
            else:
                urteil = f"{G}Ton {pegel:.5f}{RST}"
            print(f"      {hw:10} {beschreibung[:24]:24} {urteil}")

    # PipeWire-Quellen: hier faellt auf, wenn eine Karte zwar existiert,
    # aber kein Eingang eingerichtet ist — genau der Fall beim 1824c.
    try:
        r = subprocess.run(["wpctl", "status"], capture_output=True,
                           text=True, timeout=5)
        in_quellen, quellen = False, []
        for z in r.stdout.splitlines():
            if "Sources:" in z:
                in_quellen = True
                continue
            if in_quellen:
                if z.strip() in ("", "│") or "Filters:" in z or "Sinks:" in z:
                    in_quellen = False
                    continue
                t = z.strip(" │├└─*").strip()
                if t and t[0].isdigit():
                    quellen.append(t)
        if quellen:
            print(f"  {W}PipeWire    :{RST} {len(quellen)} Aufnahmequelle(n)")
            for s in quellen:
                print(f"      {DIM}{s[:66]}{RST}")
    except Exception:
        pass

    # Was COMTUX selbst sieht und benutzen kann.
    print()
    print(f"  {W}Mikrofone, die COMTUX nutzen kann:{RST}")
    try:
        geraete = sd.query_devices()
    except Exception as e:
        print(f"{R}      Geraeteliste nicht lesbar: {e}{RST}")
        geraete = []

    aktiv = ACTIVE_AUDIO_DEVICE
    for i, d in enumerate(geraete):
        if d.get("max_input_channels", 0) < 1:
            continue
        marke = f"{G}  <== in Benutzung{RST}" if i == aktiv else ""
        rate = int(d.get("default_samplerate") or 0)
        kan = d["max_input_channels"]
        zeile = (f"    [{i:2d}] {d['name'][:40]:40} "
                 f"{kan:3d} Kanal  {rate:6d} Hz")
        if pegel_messen:
            if not geraet_ist_sicher(d):
                # Diese Geraete bringen PortAudio zum Absturz, sobald man
                # sie oeffnet. Ohne diesen Hinweis sieht die leere Spalte
                # nach einem Messfehler aus.
                ton = f"{DIM}uebersprungen (Schutz){RST}"
            else:
                pegel = mikrofon_pegel(i, 0.6)
                if pegel < 0:
                    ton = f"{DIM}laesst sich nicht oeffnen{RST}"
                elif pegel < PEGEL_STUMM:
                    ton = f"{R}STILL ({pegel:.5f}){RST}"
                elif pegel < 0.01:
                    # Kein Mangel: so klingt ein stiller Raum.
                    ton = f"{G}Ruhepegel {pegel:.5f}{RST}"
                else:
                    ton = f"{G}Ton {pegel:.5f}{RST}"
            zeile += f"  {ton}"
        print(zeile + marke)

    if aktiv is not None:
        rate = geraete_abtastrate(aktiv, 16000)
        print()
        print(f"  {W}Aufnahme jetzt:{RST} [{aktiv}] {ACTIVE_AUDIO_DEVICE_NAME}")
        print(f"      Abtastrate {rate} Hz, 1 Kanal, 32-bit Gleitkomma")
        if rate != 16000:
            # Whisper arbeitet mit 16 kHz; alles andere wird umgerechnet.
            print(f"      {DIM}Das Geraet kann keine 16000 Hz — COMTUX "
                  f"rechnet fuer Whisper um.{RST}")
        pegel = mikrofon_pegel(aktiv, 1.0)
        if 0 <= pegel < PEGEL_STUMM:
            print(f"      {R}Es kommt KEIN Ton an. Pruefe Kabel, Kanal "
                  f"und Eingangsregler.{RST}")
        elif pegel >= PEGEL_STUMM:
            # Beim Messen spricht meist niemand. Ein niedriger Wert ist dann
            # der Ruhepegel des Raums und kein Mangel — "zu leise" waere
            # hier eine Falschmeldung.
            if pegel > 0.05:
                bewertung = "gut, da spricht jemand"
            elif pegel > 0.01:
                bewertung = "deutlich — Sprache oder lauter Raum"
            else:
                bewertung = "Ruhepegel (es spricht gerade niemand)"
            print(f"      Pegel gerade: {pegel:.5f} ({bewertung})")
            print(f"      {DIM}Zum echten Test etwas sagen und "
                  f"--audio-check erneut aufrufen.{RST}")
    print(f"{W}{'─' * 72}{RST}\n")


def audio_auswahl_anbieten() -> None:
    """Fragt nach dem Bericht, welches Mikrofon in config.json soll.

    Gespeichert wird der NAME, nicht die Nummer: der Index verschiebt
    sich, sobald ein Geraet dazukommt oder weggeht.
    """
    if not sys.stdin.isatty():
        print(f"{DIM}  (Keine Eingabe moeglich — nichts geaendert.){RST}")
        return
    try:
        geraete = [(i, d["name"]) for i, d in enumerate(sd.query_devices())
                   if d.get("max_input_channels", 0) > 0]
    except Exception:
        return
    print(f"{C}  Mikrofon in config.json eintragen?{RST}")
    print(f"{DIM}  Nummer eingeben, 'a' fuer Automatik, "
          f"Enter zum Abbrechen.{RST}")
    try:
        antwort = input("  > ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if not antwort:
        print(f"{DIM}  Nichts geaendert.{RST}")
        return

    cfg = load_or_create_config()
    if antwort in ("a", "auto", "automatik"):
        cfg["audio_device"] = None
        cfg["audio_device_name"] = ""
        text = "Automatik"
    else:
        try:
            idx = int(antwort)
            name = dict(geraete)[idx]
        except (ValueError, KeyError):
            print(f"{Y}  '{antwort}' ist keine der angebotenen Nummern — "
                  f"nichts geaendert.{RST}")
            return
        pegel = mikrofon_pegel(idx, 1.0)
        if 0 <= pegel < PEGEL_STUMM:
            print(f"{Y}  Achtung: '{name}' liefert gerade keinen Ton "
                  f"(Pegel {pegel:.5f}).{RST}")
            try:
                if input("  Trotzdem eintragen? [j/N] ").strip().lower() \
                        not in ("j", "ja", "y"):
                    print(f"{DIM}  Nichts geaendert.{RST}")
                    return
            except (EOFError, KeyboardInterrupt):
                print()
                return
        cfg["audio_device"] = idx
        cfg["audio_device_name"] = name
        text = f"[{idx}] {name}"

    try:
        if not config_datei_schreiben(dict(cfg), "Mikrofonwahl"):
            raise OSError("config.json nicht schreibbar")
        print(f"{G}  Gespeichert: {text}{RST}")
        print(f"{DIM}  Wirkt beim naechsten COMTUX-Start.{RST}")
    except Exception as e:
        print(f"{R}  config.json nicht schreibbar: {e}{RST}")


def get_and_update_version():
    """Liefert die Version aus dem eigenen Dateikopf.

    Frueher zaehlte diese Funktion einen Zaehler in version.json bei
    JEDEM Start um eins hoch. Dadurch zeigte COMTUX eine Nummer wie
    2.1.82, die mit der Version im Dateikopf (3.6.0) nichts zu tun
    hatte — zwei Nummernsysteme im selben Programm, was beim Nachsehen
    zuverlaessig in die Irre fuehrte.

    Jetzt gibt es nur noch eine Quelle: die Zeile "# VERSION : x.y.z"
    im Kopf dieser Datei, gepflegt von tuxhead.py beim gitsave. Eine
    alte version.json wird einmalig aufgeraeumt.
    """
    version = None
    try:
        with open(__file__, encoding="utf-8") as f:
            for _ in range(40):                   # nur der Dateikopf
                zeile = f.readline()
                if not zeile:
                    break
                treffer = re.match(r"#\s*VERSION\s*:\s*(\d+\.\d+\.\d+)", zeile)
                if treffer:
                    version = treffer.group(1)
                    break
    except OSError:
        pass

    # Ueberbleibsel des alten Zaehlers entfernen
    try:
        if os.path.exists(VERSION_FILE):
            os.remove(VERSION_FILE)
            print(f"{DIM}  version.json entfernt — Version kommt jetzt "
                  f"aus dem Dateikopf{RST}", flush=True)
    except OSError:
        pass

    return version or "3.0.0"

# ==============================================================================
# CPU-Temperatur fuer die Anzeige im Fenster
# ==============================================================================
# Dieselben Schwellen wie tux_temp_monitor.sh
# (~/scripts/tools/system/tux_temp_monitor/). Der Monitor warnt per
# notify-send, auch wenn kein Fenster offen ist — hier geht es nur um
# die Anzeige. Wenn dort jemand die Schwellen aendert, muss er sie hier
# mitaendern; darum stehen sie mit demselben Namen und derselben Zahl da.
TEMP_WARM = 80      # ab hier gelb
TEMP_KRIT = 92      # ab hier rot

# Kein "sensors"-Aufruf: die Anzeige aktualisiert sich jede Sekunde, und
# ein Unterprozess pro Sekunde ist fuer eine Zahl zu viel. sysfs liefert
# sie direkt.
#
# Gesucht wird in dieser Reihenfolge:
#   1. coretemp/k10temp mit der Beschriftung "Core 0" — genau das liest
#      tux_temp_monitor.sh aus der sensors-Ausgabe.
#   2. "Package id 0" (das Paket statt eines einzelnen Kerns).
#   3. der erste Temperaturwert, den die CPU-Karte hergibt.
# acpitz bleibt aussen vor: das ist die Gehaeusetemperatur und liegt
# regelmaessig 10 Grad unter dem Kern — eine Anzeige daraus waere
# beruhigend und falsch.
_TEMP_PFAD: str | None = None
_TEMP_GESUCHT = False


def _temp_pfad_finden() -> str | None:
    """Sucht die Datei mit der Kerntemperatur. Einmal, dann gemerkt."""
    import glob
    kandidaten = []
    for hwmon in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        try:
            with open(os.path.join(hwmon, "name"), encoding="utf-8") as f:
                name = f.read().strip()
        except Exception:
            continue
        if name not in ("coretemp", "k10temp", "zenpower"):
            continue
        for eingabe in sorted(glob.glob(os.path.join(hwmon, "temp*_input"))):
            label = ""
            try:
                with open(eingabe.replace("_input", "_label"),
                          encoding="utf-8") as f:
                    label = f.read().strip()
            except Exception:
                pass
            rang = 2
            if label == "Core 0":
                rang = 0
            elif label.startswith("Package id") or label == "Tctl":
                rang = 1
            kandidaten.append((rang, eingabe))
    if not kandidaten:
        return None
    kandidaten.sort()
    return kandidaten[0][1]


def cpu_temperatur() -> int | None:
    """Kerntemperatur in Grad Celsius, oder None wenn nicht lesbar.

    Gibt None statt einer Null zurueck: eine 0 im Fenster sieht aus wie
    eine Messung und ist keine.
    """
    global _TEMP_PFAD, _TEMP_GESUCHT
    if not _TEMP_GESUCHT:
        _TEMP_PFAD = _temp_pfad_finden()
        _TEMP_GESUCHT = True
    if not _TEMP_PFAD:
        return None
    try:
        with open(_TEMP_PFAD, encoding="utf-8") as f:
            return int(int(f.read().strip()) / 1000)
    except Exception:
        # Ein ausgestecktes Geraet oder ein Kernelmodul, das neu geladen
        # wurde: dann beim naechsten Mal neu suchen.
        _TEMP_GESUCHT = False
        return None


def temp_farbe(grad: int) -> str:
    """Farbe zur Temperatur — dieselben Stufen wie im Monitor."""
    if grad > TEMP_KRIT:
        return TUX_ROT
    if grad > TEMP_WARM:
        return TUX_ORANGE
    return TUX_GRUEN


def load_logo(url, cache_path, size=(260, 80)):
    try:
        from PIL import Image, ImageTk
        import urllib.request
        if not os.path.exists(cache_path):
            print(f"  Logo wird geladen von {url} ...")
            urllib.request.urlretrieve(url, cache_path)
        img = Image.open(cache_path)
        img.thumbnail(size, Image.LANCZOS)
        if img.mode in ("RGBA", "LA"):
            bg = Image.new("RGBA", img.size, (10, 10, 10, 255))
            bg.paste(img, mask=img.split()[-1])
            img = bg.convert("RGB")
        return ImageTk.PhotoImage(img)
    except ImportError:
        print(f"{Y}  Pillow nicht installiert -- pip install pillow{RST}")
        return None
    except Exception as e:
        print(f"{Y}  Logo konnte nicht geladen werden: {e}{RST}")
        return None

def load_logo_round(cache_path, size=48):
    try:
        from PIL import Image, ImageTk, ImageDraw
        if not os.path.exists(cache_path):
            return None
        img = Image.open(cache_path).convert("RGBA")
        img = img.resize((size, size), Image.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, size, size), fill=255)
        result = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        result.paste(img, mask=mask)
        return ImageTk.PhotoImage(result)
    except Exception:
        return None

# Schriftart der Desktop-GUI.
#
# "Helvetica" loest unter Linux auf Nimbus Sans auf — und dem fehlen die
# Glyphen fuer ↺ ✎ ▶ ⚠ ⚙ ✔ ✕. Tk zeichnet dafuer Platzhalter-Kaestchen,
# was im Log wie eine Reihe Warnsymbole aussieht, obwohl nichts kaputt
# ist. DejaVu Sans deckt alle hier benutzten Zeichen ab und liegt auf
# praktisch jedem Linux. Faellt sie aus, nimmt Tk ohnehin eine Ersatz-
# schrift — schlimmer als vorher wird es also nicht.
GUI_FONT = "DejaVu Sans"

# ── TUXPLAYER-DESIGN — derselbe Standard wie STUDIO-MASTER ─────────────
# Eine Quelle fuer alle Farben und Schriftgroessen des Fensters. Vorher
# stand jede Farbe als Zahl direkt am Widget; dabei ist mehrfach Grau
# auf Grau und 8pt-Schrift durchgerutscht, ohne dass es jemandem auffiel.
#
# Zwei Regeln, die hier nicht verhandelbar sind:
#   1. NICHTS unter 11pt.
#   2. KEIN Grau auf Grau — die dunkelste Schrift ist TUX_TEXT_DIM,
#      und die steht auf #0a0a0a immer noch bei ueber 10:1 Kontrast.
# ------------------------------------------------------------------------------
# Kopfzeile — Maße
# ------------------------------------------------------------------------------
# Diese Zahlen sind VERBINDLICH und stehen genauso in
# KOPFZEILE_ENTWURF.md. Wer sie hier aendert, muss die Datei mitaendern:
# danach wird in Inkscape gezeichnet, und ein verschobenes Feld faellt
# erst auf, wenn das Bild fertig ist.
#
# Aufteilung (860 breit, 14 px Rand, 12 px Abstand):
#   14 + 120 + 12 + 240 + 12 = 398   Logo beginnt
#   398 + 190 + 12           = 600   CPU
#   600 +  96 + 12           = 708   Datum
#   708 + 138 + 14 Rand      = 860
KOPF_BREITE   = 860
KOPF_HOEHE    = 110
KOPF_FELD_Y   = 12
KOPF_FELD_H   = 86
KOPF_X_SPRACHE, KOPF_B_SPRACHE = 14, 110
KOPF_X_MIKRO,   KOPF_B_MIKRO   = 136, 210
KOPF_X_LOGO,    KOPF_B_LOGO    = 358, 170
KOPF_X_CPU,     KOPF_B_CPU     = 540, 96
KOPF_X_DATUM,   KOPF_B_DATUM   = 648, 198

# Eigenes Kopfbild. Liegt die Datei, wird sie als Hintergrund gezeichnet
# und das eingebaute Logo entfaellt — die Gestaltung kommt dann ganz aus
# Inkscape, ohne dass eine Zeile Python angefasst wird.
KOPFZEILE_BILD = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "kopfzeile.png")

TUX_BG        = "#0a0a0a"   # Fensterhintergrund
TUX_BG_TAB    = "#111111"   # Flaeche der Tabs
TUX_FELD      = "#1a1a1a"   # Felder, Karten, Sektionsinhalt
TUX_FELD_KOPF = "#222222"   # Kopfzeile einer Sektion
TUX_TEXT      = "#e8e8e8"   # Grundschrift — nie dunkler im Inhalt
TUX_TEXT_DIM  = "#c8c8c8"   # Nebentext (Uhr, Fusszeile)
TUX_CYAN      = "#00ffcc"   # Akzent: Linien, Ueberschriften, Links
TUX_CYAN_TIEF = "#16343a"   # dieselbe Farbe als ruhige Flaeche
TUX_GRUEN     = "#00ff00"   # Zustand: laeuft
TUX_ORANGE    = "#ff9900"   # Zustand: Achtung
TUX_ROT       = "#ff5555"   # Zustand: aus
TUX_SCHWARZ   = "#000000"   # Schrift auf hellen Akzentflaechen
TUX_AUSWAHL   = "#16343a"   # Karte der gewaehlten Einstellung

# Schaltflaechen: getoente Flaeche mit heller Schrift statt voller
# Neonfarbe. Die Bedeutung bleibt an der Farbe erkennbar, das Fenster
# wird dabei deutlich ruhiger — eine leuchtend gruene Flaeche ueber die
# ganze Breite zieht jeden Blick auf sich, auch wenn gerade etwas
# anderes wichtig ist.
BTN_START   = ("#17351f", "#7df29a")   # (Flaeche, Schrift)
BTN_STOPP   = ("#3d1a1d", "#ff9d9d")
BTN_RUHIG   = ("#1a1a1a", "#e8e8e8")
BTN_AKZENT  = ("#1a1a1a", "#00ffcc")

F_GROSS   = (GUI_FONT, 17, "bold")   # Statuszeile
F_TITEL   = (GUI_FONT, 14, "bold")   # Sektions-Ueberschrift
F_TAB     = (GUI_FONT, 12, "bold")   # Tab-Beschriftung
F_BUTTON  = (GUI_FONT, 13, "bold")   # Schaltflaechen
F_TEXT_B  = (GUI_FONT, 12, "bold")
F_TEXT    = (GUI_FONT, 12)           # Grundtext
F_KLEIN   = (GUI_FONT, 11)           # Mindestgroesse — nie kleiner

# Die Adresse steht ausgeschrieben im Fenster. Auseinandergezogen
# ("tux h s punkt de") gehoert sie ausschliesslich in speak() — dort
# spricht Piper sie sonst als ein unverstaendliches Wort.
# Die Adresse der Anwendung, ueberall sichtbar: Kopfzeile, Fusszeile,
# Abschied, Web-Monitor. Seit 13.10.2026 comtux.app statt tuxhs.de —
# COMTUX ist eine Anwendung und wird dort vertrieben. comtux.de zeigt
# als Weiterleitung auf dieselbe Seite.
WEB_TEXT = "comtux.app"
WEB_URL  = "https://comtux.app"

CONFIG = {
    "whisper_model":     "small",
    "compute_type":      "int8",
    # "auto" = Sprache je Aufnahme erkennen (DE/EN). Feste Codes wie "de"
    # bleiben moeglich, falls die Auto-Erkennung im Einsatz zu oft kippt.
    "language":          "auto",
    "record_seconds":    7,
    "samplerate":        16000,
    "piper_model":       os.path.expanduser("~/.local/share/piper/de_DE-thorsten-high.onnx"),
    "min_text_length":   2,
    "silence_threshold": 0.001,
    # Ab welcher Lautstaerke ein Frame als Sprache gilt. Hoeher = weniger
    # Fehlauesloesungen durch Raumgeraeusche, Luefter oder Lautsprecher.
    # Gemessen auf dieser Maschine: Raumstille liegt bei RMS 0.0003,
    # gesprochene Sprache bei 0.05 bis 0.2 — dazwischen ist viel Luft.
    "vad_speech_thresh": 0.035,
    # Zusaetzlich muss die FERTIGE Aufnahme im Mittel so laut sein.
    # Faengt den Fall ab, dass ein einzelner Knacks die Aufnahme
    # ausloest und danach nur Stille folgt — genau daraus baut Whisper
    # seine Wiederholungen wie "sollte. sollte. sollte.".
    # Seit dem 24.10.2026 nur noch die RUECKFALL-Zahl: sie gilt, bis
    # die erste Aufnahme das Grundrauschen geliefert hat. Danach
    # rechnet aufnahme_schwelle() mit rms_faktor und rms_untergrenze.
    "min_aufnahme_rms": 0.012,
    # Die Verwerf-Schwelle = rms_faktor x gemessenes Grundrauschen,
    # mindestens rms_untergrenze. Herleitung der Zahlen steht bei
    # GRUNDRAUSCHEN im Quelltext.
    "rms_faktor": 6.0,
    "rms_untergrenze": 0.0006,
    # Hoert die PipeWire-Aufnahme am Satzende auf, statt eine feste
    # Dauer durchzulaufen? false nimmt wieder record_seconds bzw.
    # hotword_fenster_s am Stueck auf — der Stand bis V3.10.49.
    "pipewire_vad": True,
    # Ab welchem Rahmen-Pegel der VAD-Schnitt Sprache annimmt.
    # Bewusst niedriger als vad_speech_thresh (0.035): dieser Wert
    # entscheidet nur, WANN aufgehoert wird, nicht ob die Aufnahme
    # etwas wert ist — das prueft min_aufnahme_rms danach. Zu hoch
    # eingestellt hoert COMTUX ein leises Mikrofon nie aufhoeren.
    # Zusaetzlich fuehrt der Schnitt einen eigenen Grundrausch-Wert
    # nach (kleinster gesehener Rahmen x 4), damit er auch an einem
    # rauschenden Eingang traegt.
    "pipewire_vad_schwelle": 0.010,
    # Wie viel Stille das Ende des Weckworts bedeutet. Kurz, weil
    # "hey comtux" ein Wort ist und keine Rede: hier zaehlt die
    # Reaktionszeit. Fuer den Befehl danach gilt das Sprechtempo-
    # Profil, nicht dieser Wert.
    "vad_stille_kurz_s": 0.45,
    # Wie lange im Wartezustand hoechstens aufgenommen wird, falls
    # der VAD-Schnitt kein Satzende findet. War fest 5 s.
    "hotword_fenster_s": 3.0,
    # Kleines Whisper-Modell fuer die reine Lauschphase, siehe
    # HOTWORD_MODELL_STANDARD. "" oder "aus" nimmt ueberall das
    # Hauptmodell (Stand bis V3.10.49).
    "hotword_modell": "tiny",
    # Vorlauf-Stille vor einer KURZEN Quittung ("Ja?"). Der lange
    # Vorlauf (tts_vorlauf_ms, 1200 ms) ist fuer ganze Saetze gedacht
    # und dort noetig — bei zwei Buchstaben ist er die Antwortzeit
    # selbst. Fehlt das "J" am Anfang: hoeher stellen.
    "tts_vorlauf_kurz_ms": 400,
    # Wie lange COMTUX nach der Warnung vor einem gefaehrlichen Befehl
    # OHNE Weckwort weiter zuhoert. Wer gerade gefragt wurde, soll
    # antworten koennen, ohne sich erst wieder anzumelden.
    "bestaetigung_direkt_s": 10,
    # Wie lange COMTUX auf eine Antwort wartet, NACHDEM er wegen
    # Leerlauf gefragt hat "bist du noch da".
    #
    # Anlass (16.10.2026): "nach einer Minute vorher abfragen, falls man
    # versehentlich mal abgelegt ist, und wenn innerhalb der Minute
    # keine Antwort kommt, dann abschalten."
    #
    # Vorher beendete sich COMTUX nach leerlauf_ende_s ohne jede
    # Vorwarnung — dreimal am 16.10. mitten im Sprachtest. Eine
    # Abschaltung, die nicht fragt, trifft auch den, der nur kurz
    # weggesehen hat.
    #
    # 0 schaltet die Rueckfrage ab; dann gilt wieder der Stand bis
    # V3.10.50, sofortiges Beenden.
    #
    # Steht NICHT hier, sondern in DEFAULT_CONFIG: leerlauf_ende_s und
    # leerlauf_aktion liegen in APPCONFIG, und drei Schrauben fuer
    # dieselbe Sache gehoeren in denselben Topf. Siehe
    # TUNING_SCHLUESSEL — "config.json fuellt APPCONFIG, und das ist
    # ein anderer Topf" hat hier schon einmal Zeit gekostet.
    # Welches Programm die Sprachausgabe abspielt: "auto", "aplay",
    # "pw-play" oder "paplay". "auto" nimmt aplay und faellt bei einem
    # Fehler auf die anderen zurueck.
    "audio_player": "auto",
    "cooldown_seconds":  5,
    # Suchbreite des Decoders: 1 statt 5: auf dieser Maschine gemessen 2.38s statt
    # 3.34s je Befehl, bei gleicher Trefferquote auf den Testsaetzen.
    # Hoeher = minimal genauer, aber spuerbar langsamer.
    "beam_size":         1,
    # Whisper probiert bei unsicherem Ergebnis bis zu sechsmal mit
    # steigender "temperature" erneut. Das kostet im schlechten Fall
    # ein Vielfaches und bringt bei kurzen Befehlen nichts.
    "temperature_fallback": False,
    # Rechenkerne fuer die Erkennung. Mehr als 8 hat hier nichts mehr
    # gebracht — der Engpass ist der Encoder, nicht die Kernzahl.
    "cpu_threads":       8,
    # Untergrenze fuer Whispers eigene Konfidenz (avg_logprob, <= 0).
    # Bewusst mild: langsame oder undeutliche Sprache liegt von Haus aus
    # niedriger, und Barrierefreiheit geht hier vor Strenge.
    "confidence_min":    -1.10,
    # Sprechtempo-Profil, siehe SPRECHTEMPO_PROFILE.
    "sprechtempo":       "auto",
}

# Wie lange COMTUX auf das naechste Wort wartet, bevor es die Aufnahme
# beendet.
#
# Das ist ein Zielkonflikt: Wer langsam spricht, macht lange Pausen
# zwischen den Woertern — ein kurzes Fenster schneidet "starte ...
# firefox" nach dem ersten Wort ab. Wer schnell spricht, wartet bei
# einem langen Fenster unnoetig lange auf die Reaktion.
#
# "auto" loest das, statt sich fuer eine Gruppe zu entscheiden: Es
# startet kurz (schnelle Reaktion) und verlaengert das Fenster nur fuer
# die Person, die tatsaechlich pausiert — gemessen an ihren eigenen
# Sprechpausen, nicht an einer Annahme ueber sie. Siehe adaptives
# Nachfuehren weiter unten im Aufnahme-Loop.
#
# Die festen Profile bleiben waehlbar, wenn jemand ein berechenbares
# Verhalten einem lernenden vorzieht.
# Jedes Profil beschreibt ein BAND, keinen festen Wert: "start" ist der
# Ausgangspunkt, "min"/"max" die Grenzen, innerhalb derer sich COMTUX auf
# die jeweilige Person einregelt. Die Angabe beim Setup ist damit kein
# Korsett, sondern ein Startvorteil — wer "langsam" waehlt, wird vom
# ersten Befehl an nicht abgeschnitten, statt es das System erst
# herausfinden zu lassen.
SPRECHTEMPO_PROFILE = {
    # max_sec bis 3.9.136: schnell 10, normal 15, langsam 20 — Reden
    # darueber wurde mitten im Satz zerteilt (Heiko, 07.11.2026).
    # "schnell":      {"start": 1.00, "min": 0.50, "max": 1.75, "max_sec": 10},
    # "normal":       {"start": 1.50, "min": 0.75, "max": 2.50, "max_sec": 15},
    # "langsam":      {"start": 2.50, "min": 1.50, "max": 4.00, "max_sec": 20},
    "schnell":      {"start": 1.00, "min": 0.50, "max": 1.75, "max_sec": 15},
    "normal":       {"start": 1.50, "min": 0.75, "max": 2.50, "max_sec": 20},
    "langsam":      {"start": 2.50, "min": 1.50, "max": 4.00, "max_sec": 25},
    "sehr_langsam": {"start": 4.00, "min": 2.50, "max": 6.00, "max_sec": 30},
    # Ohne Angabe: breitestes Band, findet sich in wenigen Befehlen ein.
    "auto":         {"start": 2.00, "min": 0.75, "max": 4.00, "max_sec": 20},
}

# Waehlbare Leerlauf-Dauern fuer den Einstellungen-Reiter.
#
# Der Reiter von 3.9 hatte vier Abschnitte — Sprechtempo, Modell,
# Sprache, Hotword — und KEINEN fuer den Leerlauf, obwohl die
# Abschaltung seit dem 14.10.2026 scharf ist. Wer sie verstellen
# wollte, musste config.json von Hand aendern und COMTUX neu starten.
# Am 16.10.2026 hat sie dreimal mitten im Sprachtest abgeschaltet.
#
# Als Text, nicht als Zahl: ein Eingabefeld fuer Sekunden ist eine
# Einladung zu "600" statt "60", und gemeint sind immer dieselben paar
# Werte.
LEERLAUF_WAHL = [
    ("Nie abschalten",      0),
    ("nach 1 Minute",      60),
    ("nach 2 Minuten",    120),
    ("nach 5 Minuten",    300),
    ("nach 10 Minuten",   600),
    ("nach 30 Minuten",  1800),
    ("nach 1 Stunde",    3600),
]

LEERLAUF_FRAGE_WAHL = [
    ("Ohne Rueckfrage sofort abschalten",  0),
    ("Fragen und 30 Sekunden warten",     30),
    ("Fragen und 1 Minute warten",        60),
    ("Fragen und 2 Minuten warten",      120),
]

LEERLAUF_AKTION_WAHL = [
    ("COMTUX beenden",        "beenden"),
    ("Nur Erkennung pausieren", "pause"),
]

# Welches Feld im Einstellungen-Reiter Klartext anzeigt und einen
# anderen Wert speichert.
#
# Bewusst auf MODULEBENE und bewusst HIER, direkt unter den drei
# Listen: in einer Methode loest ein nackter Name nicht im
# Klassenkoerper auf — als Klassenattribut waere es ein NameError, und
# zwar erst in dem Moment, in dem jemand auf SPEICHERN druckt. Und
# oberhalb der Listen waere es ein NameError beim Import.
_SET_WAHLEN = {
    "leerlauf_ende_s":  LEERLAUF_WAHL,
    "leerlauf_frage_s": LEERLAUF_FRAGE_WAHL,
    "leerlauf_aktion":  LEERLAUF_AKTION_WAHL,
}


def _wahl_text(wahl: list, wert) -> str:
    """Der Anzeigetext zu einem gespeicherten Wert — oder der erste."""
    for text, w in wahl:
        if w == wert:
            return text
    return wahl[0][0]


SPRECHTEMPO_TEXT = {
    "schnell":      "Schnell — fluessig, kaum Pausen",
    "normal":       "Normal — gelegentliche kurze Pausen",
    "langsam":      "Langsam — deutliche Pausen zwischen den Woertern",
    "sehr_langsam": "Sehr langsam — lange Pausen, z.B. bei Sprechapraxie",
    "auto":         "Automatisch — COMTUX misst es selbst",
}

# Wird in __main__ aus COMMANDS aufgebaut (nach apply_config).
INITIAL_PROMPT = "comtux, starte, oeffne, beende"

# Vorgabe fuer die reine Lauschphase — nur das Weckwort.
#
# INITIAL_PROMPT ist der ganze Wortschatz: 595 Zeichen aus 78 Befehlen
# (so steht es beim Start im Protokoll). Jedes Zeichen davon geht bei
# JEDER Aufnahme als Vorgabe in den Decoder, auch wenn COMTUX gar nicht
# zuhoert und nur auf "comtux" wartet. Dort ist die Frage eine einzige:
# steht das Weckwort drin? Mit kurzer Vorgabe dekodiert Whisper
# weniger und antwortet schneller; sobald das Weckwort sitzt, gilt im
# Befehlsmodus wieder der vollstaendige Wortschatz.
HOTWORD_PROMPT = "comtux, hey comtux"

# Das kleine Modell, das in der Lauschphase die EINE Frage beantwortet:
# steht "comtux" drin?
#
# Gemessen am 16.10.2026 auf dieser Maschine (CPU, int8, 8 Kerne,
# dieselbe Aufnahme "Hey Comtux.", 1,27 s lang, Bestwert aus drei
# Laeufen):
#
#     tiny    0.29 s   Weckwort erkannt
#     base    0.63 s   Weckwort erkannt
#     small   2.15 s   Weckwort erkannt
#
# Das Kuerzen der Aufnahme allein bringt das Weckwort NICHT unter eine
# Sekunde, und zwar aus einem Grund, der sich nicht wegstellen laesst:
# Whispers Encoder rechnet immer ein Fenster von 30 Sekunden, egal wie
# kurz der Ton ist. Gemessen: 5,0 s Ton -> 4,52 s Erkennung, 1,3 s Ton
# -> 3,95 s. Die Aufnahmezeit faellt von 5,0 s auf 1,7 s, die
# Rechenzeit bleibt.
#
# Darum zwei Stufen:
#   1. In der Lauschphase hoert 'tiny' zu — 0,3 s, und es genuegt
#      vollauf, denn gesucht wird ein einzelnes, feststehendes Wort.
#   2. Findet 'tiny' das Weckwort NICHT, dekodiert das Hauptmodell die
#      SELBE Aufnahme noch einmal. Das kostet 0,3 s mehr als vorher,
#      aber es geht nichts verloren: 'tiny' verschluckt gelegentlich
#      das erste Wort (gemessen bei "Comtux, mach die Musik leiser" —
#      'tiny' und 'base' hoerten nur "macht die Musik leiser"), und
#      eine schnellere Antwort ist keine, wenn sie dabei Befehle
#      verliert.
#   3. Findet 'tiny' das Weckwort und steht noch etwas dahinter,
#      dekodiert das Hauptmodell ebenfalls nach — fuer das "Ja?"
#      reicht 'tiny', fuer einen Befehl nicht.
#
# WARUM 'tiny' NUR FUER DAS WECKWORT UND NIE FUER BEFEHLE
#
# Diese Frage ist am 07.10.2026 schon einmal gemessen und entschieden
# worden — Commit 7f657c3, "perf: Erkennung schneller, Zeitangabe
# ehrlich, Feinjustierung aus config.json". Dort steht:
#
#     Das Modell "base" braucht nur 0.77s statt 2.4s — macht aber zu
#     viele Wortfehler: "penden" statt "beenden", "lautstoecke hoch"
#     statt "lautstaerke hoch", "peltschoehn sperren" statt
#     "bildschirm sperren". Von sechs Befehlen kamen drei nicht an.
#
# Dieser Befund gilt unveraendert, und er ist der Grund, warum hier
# NICHT einfach das Hauptmodell getauscht wird. Der Unterschied zum
# damaligen Versuch ist der Umfang der Frage: ein Befehl ist einer von
# achtundsiebzig und muss Wort fuer Wort stimmen, das Weckwort ist ein
# einziges, feststehendes Wort — und dafuer darf das kleine Modell sich
# sogar verhoeren, weckwort_fuzzy() faengt "komm tux" und "com-tux"
# ohnehin ab. Deshalb die zweite Stufe: sobald mehr als das Weckwort
# gesagt wurde, rechnet wieder das Hauptmodell.
#
# "" oder "aus" schaltet die erste Stufe ab; dann gilt wieder der Stand
# bis V3.10.49, ein Modell fuer alles.
HOTWORD_MODELL_STANDARD = "tiny"
_HW_MODELL = None          # geladenes Modell
_HW_MODELL_NAME = None     # unter welchem Namen es geladen wurde


def hotword_modell_holen():
    """Das kleine Modell fuer die Lauschphase — beim ersten Mal geladen.

    Erst beim ersten Gebrauch, nicht beim Start: wer das Weckwort nicht
    benutzt, soll dafuer auch kein Modell im Speicher haben. 'tiny'
    laedt in 0,7 s und braucht als int8 rund 75 MB.

    Rueckgabe: das Modell, oder None wenn abgeschaltet oder nicht
    ladbar. None heisst immer "dann eben einstufig" — ein fehlendes
    Modell darf die Spracherkennung nicht anhalten.
    """
    global _HW_MODELL, _HW_MODELL_NAME
    name = str(CONFIG.get("hotword_modell", HOTWORD_MODELL_STANDARD) or "").strip()
    if not name or name.lower() in ("aus", "off", "none"):
        return None
    if name == CONFIG.get("whisper_model"):
        return None            # dasselbe Modell zweimal laden bringt nichts
    if _HW_MODELL is not None and _HW_MODELL_NAME == name:
        return _HW_MODELL
    try:
        t0 = time.time()
        _HW_MODELL = WhisperModel(
            name, device="cpu",
            compute_type=CONFIG.get("compute_type", "int8"),
            cpu_threads=int(CONFIG.get("cpu_threads", 8)))
        _HW_MODELL_NAME = name
        print(f"{C}  Weckwort-Modell '{name}' geladen in "
              f"{time.time() - t0:.1f}s — es antwortet in der Lauschphase."
              f"{RST}", flush=True)
    except Exception as e:
        print(f"{Y}  Weckwort-Modell '{name}' nicht ladbar ({e}) — "
              f"die Lauschphase nimmt das Hauptmodell.{RST}", flush=True)
        _HW_MODELL, _HW_MODELL_NAME = None, name
    return _HW_MODELL

# Wie oft die Status-Datei im Leerlauf neu geschrieben wird (Sekunden).
# Grundlage fuer den Docker-Healthcheck und ein ehrliches "updated".
HEARTBEAT_SEC = 30

# Whisper erkennt "comtux" manchmal als "komm tux", "com-tux" usw.
# Diese Liste normalisiert alle bekannten Fehlerkennungen zu "comtux".
HOTWORD_FIXES = [
    ("c-o-m-t-u-x",  "comtux"),
    ("c o m t u x",   "comtux"),
    ("com-tux",       "comtux"),
    ("kom tux",       "comtux"),
    ("komm tux",      "comtux"),
    ("kommtux",       "comtux"),
    ("com tux",       "comtux"),
    ("komtux",        "comtux"),
    # Heikos Test 11.11.2026, 22:27: "kommtuck!" dreimal im aktiven Fenster,
    # Aehnlichkeit zu "comtux" nur 0,57 — unter der Fuzzy-Grenze 0,60.
    ("kommtuck",      "comtux"),
    ("komtuck",       "comtux"),
    ("kommtuk",       "comtux"),
    ("komm tuck",     "comtux"),
    ("come tux",      "comtux"),
    # Whisper-Fehlerkennungen (medium-Modell, Deutsch)
    ("komtugs",       "comtux"),
    ("komtucks",      "comtux"),
    ("komtaks",       "comtux"),
    ("komtuks",       "comtux"),
    ("com tugs",      "comtux"),
    ("comtugs",       "comtux"),
    ("comtucks",      "comtux"),
    ("komm tugs",     "comtux"),
    ("comtox",        "comtux"),
    ("komtox",        "comtux"),
    # kumm-Varianten (Whisper hoert "ku" statt "co")
    ("kummtux",       "comtux"),
    ("kumm tux",      "comtux"),
    ("kumtux",        "comtux"),
    ("kum tux",       "comtux"),
    ("kummtucks",     "comtux"),
    ("kummtugs",      "comtux"),
    # weitere Schreibweisen
    ("comtuks",       "comtux"),
    ("comtaks",       "comtux"),
    ("komm tucks",    "comtux"),
    ("kommtucks",     "comtux"),
    # Hauptauftrag 5/8 (12.11.2026, Heiko: undeutliche Aussprache, Sprachbehinderung).
    # Varianten liegen hier in der Nachbearbeitung, nie in der Whisper-Vorgabe —
    # steht eine Falschschreibung in der Vorgabe, uebernimmt Whisper sie.
    ("comtax",        "comtux"), ("comtex",        "comtux"), ("komtex",        "comtux"),
    ("kontux",        "comtux"), ("kontucks",      "comtux"), ("contux",        "comtux"),
    ("condux",        "comtux"), ("comdux",        "comtux"), ("komdux",        "comtux"),
    ("komm dux",      "comtux"), ("komm ducks",    "comtux"), ("kamtux",        "comtux"),
    ("camtux",        "comtux"), ("camtu",         "comtux"), ("komtu",         "comtux"),
    ("comtu",         "comtux"), ("gumtux",        "comtux"), ("kumtucks",      "comtux"),
    ("kom tucks",     "comtux"), ("komtuck",       "comtux"), ("komtup",        "comtux"),
    ("kommtup",       "comtux"), ("comtuc",        "comtux"), ("komtuc",        "comtux"),
    ("kubtux",        "comtux"), ("kom tux",       "comtux"), ("com-tucks",     "comtux"),
    ("tux kom",       "comtux"),
]

# ==============================================================================
# APP_REGISTRY — Alle unterstützten Apps mit Auto-Detection beim Start.
# detect: ("which", "binary") für System-Apps
#         ("flatpak", "app.id") für Flatpak-Apps
#         ("file", "/pfad/skript") für eigene Skripte ausserhalb des PATH
# phrases_fallback: Phrasen, die diese App nur uebernimmt, wenn sie sonst
#         niemand belegt. So faengt die WhatsApp-Web-App den Befehl
#         "whatsapp" auf, falls Whatsie nicht installiert ist.
# Beim Start wird geprüft was installiert ist → nur diese landen in COMMANDS.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
APP_REGISTRY = [
    # Internet & Kommunikation
    {"cmd": "firefox &",                              "detect": ("which", "firefox"),
     "proc": "firefox",    "kill": ("firefox", "firefox"),
     "phrases": ["firefox", "browser", "internet", "web", "browser oeffnen",
                 "feierfox", "feier folk", "fire fox", "feuerfuchs"]},   # Hauptauftrag 5/8
    {"cmd": "firefox --new-window &",                 "detect": ("which", "firefox"),
     "proc": "firefox",    "kill": None,
     "phrases": ["neues fenster", "browser neu", "firefox neu"]},
    {"cmd": "chromium &",                             "detect": ("which", "chromium"),
     "proc": "chromium",   "kill": ("chromium", "chromium"),
     "phrases": ["chromium", "chrome", "google chrome", "google browser"]},
    {"cmd": "thunderbird &",                          "detect": ("which", "thunderbird"),
     "proc": "thunderbird","kill": ("thunderbird", "thunderbird"),
     "phrases": ["thunderbird", "email", "e-mail", "mail programm", "mails checken", "postfach",
                 "thunder bird", "sanderbird", "donnervogel", "fang der boerd", "mails"]},   # Hauptauftrag 5/8
    {"cmd": "flatpak run org.telegram.desktop &",     "detect": ("flatpak", "org.telegram.desktop"),
     "proc": "telegram-desktop", "kill": ("telegram", "telegram-desktop"),
     "phrases": ["telegram", "telegramm"]},
    # WhatsApp: Whatsie ist die hier installierte Variante (Flatpak). Der
    # Eintrag "org.whatsapp.desktop" stand hier vorher — diese Flatpak-ID
    # gibt es nicht, der Befehl lief also ins Leere. Der flatpak-Aufruf
    # braucht --command=whatsie, genau wie die .desktop-Datei der App.
    # --unset-env: ein gesetzter Proxy im Sandkasten laesst QtWebEngine
    # mit ERR_NO_SUPPORTED_PROXIES abbrechen. Auf diesem Rechner ist
    # keiner gesetzt (nachgesehen in der Sitzung, /etc/environment, der
    # systemd-Umgebung und im Sandkasten selbst) — auf einem anderen
    # kann es anders sein, und die Option kostet nichts.
    {"cmd": ("flatpak run"
             " --unset-env=http_proxy --unset-env=https_proxy"
             " --unset-env=all_proxy --unset-env=HTTP_PROXY"
             " --unset-env=HTTPS_PROXY --unset-env=ALL_PROXY"
             " --command=whatsie com.ktechpit.whatsie &"),
     "detect": ("flatpak", "com.ktechpit.whatsie"),
     "proc": "whatsie",    "kill": ("whatsapp", "whatsie"),
     "phrases": ["whatsapp", "whats app", "whatsie", "whatsapp oeffnen"]},
    # WhatsApp Web als eigene Chrome-App — eigenes Skript, nicht im PATH.
    # Nutzt dieselbe Chrome-Sitzung und verliert darum den QR-Code nicht,
    # anders als die Flatpak-App.
    {"cmd": os.path.expanduser("~/scripts/tools/Sozial_Multitux/whatsapp-app/whatsapp-app.sh") + " &",
     "detect": ("file", os.path.expanduser("~/scripts/tools/Sozial_Multitux/whatsapp-app/whatsapp-app.sh")),
     "proc": None,         "kill": None,
     "phrases": ["whatsapp web", "whats app web", "whatsapp im browser",
                 "whatsapp browser"],
     # Ist Whatsie nicht installiert, hoert diese App auch auf "whatsapp"
     # allein — dann oeffnet der Befehl die Web-Variante zum Anmelden per
     # QR-Code, statt ins Leere zu laufen.
     "phrases_fallback": ["whatsapp", "whats app", "whatsapp oeffnen"]},
    # Fallback fuer Systeme ohne Whatsie.
    {"cmd": "whatsapp-for-linux &",                   "detect": ("which", "whatsapp-for-linux"),
     "proc": "whatsapp-for-linux", "kill": ("whatsapp", "whatsapp-for-linux"),
     "phrases": ["whatsapp for linux"]},
    # Sozial_Multitux — die eigene Anwendung fuer Beitragsentwuerfe.
    # Liegt nicht im PATH, darum detect ("file", ...) wie bei
    # whatsapp-app.sh. Das Skript startet Backend und Fenster; ohne
    # Oberflaeche (Container, SSH) nur das Backend.
    {"cmd": os.path.expanduser("~/scripts/tools/Sozial_Multitux/sozial-multitux.sh") + " &",
     "detect": ("file", os.path.expanduser("~/scripts/tools/Sozial_Multitux/sozial-multitux.sh")),
     "proc": None,         "kill": None,
     "phrases": ["sozial multitux", "social multitux", "sozial maltitux",
                 "soziale medien", "sozial media", "social media",
                 "beitraege verwalten"]},
    # Threema laeuft ueber run.sh im Flatpak — auch hier braucht es --command.
    {"cmd": "flatpak run --command=run.sh ch.threema.threema-web-desktop &",
     "detect": ("flatpak", "ch.threema.threema-web-desktop"),
     "proc": "threema",    "kill": ("threema", "threema"),
     "phrases": ["threema", "trema", "treema", "threema oeffnen"]},
    {"cmd": "element &",                              "detect": ("which", "element"),
     "proc": "element",    "kill": ("element", "/usr/bin/element"),
     "phrases": ["element", "matrix", "element messenger"]},
    {"cmd": "discord &",                              "detect": ("which", "discord"),
     "proc": "discord",    "kill": ("discord", "discord"),
     "phrases": ["discord", "diskord"]},
    # Discover, die Paketverwaltung von Plasma — und "discord" gleich
    # darueber. Am 19.10.2026 gemeldet: "bis auf discover meinte er noch
    # discord". Zwei Ursachen, beide hier behoben:
    #
    #   1. "discover" gab es ueberhaupt nicht als Befehl, obwohl
    #      /usr/bin/plasma-discover installiert ist. Was COMTUX nicht
    #      kennt, kann es nur verwechseln.
    #   2. Die beiden Woerter sind sich zu 80 Prozent aehnlich und
    #      liegen damit dicht am unscharfen Schwellwert. Entscheidend
    #      ist darum, dass BEIDE im Whisper-Wortschatz stehen
    #      (build_initial_prompt): das Modell schreibt dann eher das
    #      Wort, das wirklich gesagt wurde, statt das einzige, das es
    #      aus der Vorgabe kennt.
    #
    # Die zusaetzlichen Formen fangen ab, was Whisper daraus macht:
    # "disgover" und "diskover" sind im Protokoll schon vorgekommen.
    {"cmd": "plasma-discover &",                      "detect": ("which", "plasma-discover"),
     "proc": "plasma-discover", "kill": ("plasma-discover", "plasma-discover"),
     "phrases": ["discover", "diskover", "disgover", "plasma discover",
                 "software zentrum", "programme installieren"]},
    # Zoom: /usr/bin/zoom ist ein Symlink auf /opt/zoom/ZoomLauncher. Das
    # kill-Muster ist darum "/opt/zoom" und nicht "zoom" — sonst traefe
    # pkill -f auch zoom_vocal_routing.sh aus dem Audio-Ordner.
    {"cmd": "zoom &",                                 "detect": ("which", "zoom"),
     "proc": "zoom",       "kill": ("zoom", "/opt/zoom"),
     "phrases": ["zoom", "zoom meeting", "videokonferenz", "zoom starten"]},
    # Multimedia
    {"cmd": "vlc &",                                  "detect": ("which", "vlc"),
     "proc": "vlc",        "kill": ("vlc", "vlc"),
     "phrases": ["vlc", "mediaplayer", "video abspielen", "vlc player starten", "vlc player oeffnen",
                 "vau el ce", "fau el ce", "vlc player", "videoplayer vlc"]},   # Hauptauftrag 5/8
    {"cmd": "obs &",                                  "detect": ("which", "obs"),
     "proc": "obs",        "kill": ("obs", "obs"),
     "phrases": ["obs", "obs starten", "streaming", "stream starten", "obs studio", "aufnahme programm", "o b s"]},   # Hauptauftrag 5/8
    {"cmd": "kdenlive &",                             "detect": ("which", "kdenlive"),
     "proc": "kdenlive",   "kill": ("kdenlive", "kdenlive"),
     "phrases": ["kdenlive", "videoschnitt", "video schneiden", "videoeditor", "schnitt programm"]},
    {"cmd": "bitwig-studio &",                        "detect": ("which", "bitwig-studio"),
     "proc": "bitwig-studio", "kill": ("bitwig", "bitwig-studio"),
     "phrases": ["bitwig", "bitwig starten", "daw starten", "bitwig studio starten",
                 "tonstudio starten", "musikprogramm", "studio oeffnen"]},
    {"cmd": "hydrogen &",                             "detect": ("which", "hydrogen"),
     "proc": "hydrogen",   "kill": ("hydrogen", "hydrogen"),
     "phrases": ["hydrogen", "drumcomputer"]},
    {"cmd": "audacity &",                             "detect": ("which", "audacity"),
     "proc": "audacity",   "kill": ("audacity", "audacity"),
     "phrases": ["audacity", "audioeditor", "audio schneiden"]},
    {"cmd": "flatpak run io.freetubeapp.FreeTube &",  "detect": ("flatpak", "io.freetubeapp.FreeTube"),
     "proc": "freetube",   "kill": ("freetube", "freetube"),
     "phrases": ["freetube", "freitube", "free tube", "youtube client", "frietube", "fri tube"]},   # Hauptauftrag 5/8
    {"cmd": "cheese &",                               "detect": ("which", "cheese"),
     "proc": "cheese",     "kill": ("cheese", "cheese"),
     "phrases": ["cheese", "kamera", "webcam"]},
    # Büro
    {"cmd": "libreoffice --writer &",                 "detect": ("which", "libreoffice"),
     "proc": "soffice",    "kill": ("libreoffice", "soffice"),
     "phrases": ["writer", "dokument", "textverarbeitung", "schreiben", "text editor",
                 "libreoffice", "open office", "openoffice", "buero"]},
    {"cmd": "libreoffice --calc &",                   "detect": ("which", "libreoffice"),
     "proc": "soffice",    "kill": None,
     "phrases": ["calc", "tabelle", "tabellenkalkulation", "spreadsheet"]},
    {"cmd": "libreoffice --impress &",                "detect": ("which", "libreoffice"),
     "proc": "soffice",    "kill": None,
     "phrases": ["impress", "praesentation", "folien", "vortrag", "presentation"]},
    {"cmd": "keepassxc &",                            "detect": ("which", "keepassxc"),
     "proc": "keepassxc",  "kill": ("keepass", "keepassxc"),
     "phrases": ["keepass", "keepassxc", "passwoerter", "passwort manager",
                 "kipas", "kipass", "key pass", "keypass", "kiepass", "kipas xc"]},   # Hauptauftrag 5/8
    # Grafik & Design
    {"cmd": "gimp &",                                 "detect": ("which", "gimp"),
     "proc": "gimp",       "kill": ("gimp", "gimp"),
     "phrases": ["gimp", "bildbearbeitung", "bild bearbeiten", "foto bearbeiten", "grafik editor", "kimp"]},   # Hauptauftrag 5/8
    {"cmd": "inkscape &",                             "detect": ("which", "inkscape"),
     "proc": "inkscape",   "kill": ("inkscape", "inkscape"),
     "phrases": ["inkscape", "vektorgrafik", "vektor", "svg editor", "zeichnen", "inkskape", "ink scape"]},   # Hauptauftrag 5/8
    {"cmd": "blender &",                              "detect": ("which", "blender"),
     "proc": "blender",    "kill": ("blender", "blender"),
     "phrases": ["blender", "3d editor", "3d animation"]},
    {"cmd": "freecad &",                              "detect": ("which", "freecad"),
     "proc": "freecad",    "kill": ("freecad", "freecad"),
     "phrases": ["freecad", "free cad", "cad programm"]},
    # Entwicklung
    {"cmd": "code &",                                 "detect": ("which", "code"),
     "proc": "code",       "kill": ("code", "code"),
     "phrases": ["code", "vs code", "visual studio", "code editor", "editor oeffnen"]},
    # System
    {"cmd": "dolphin &",                              "detect": ("which", "dolphin"),
     "proc": "dolphin",    "kill": ("dolphin", "dolphin"),
     "phrases": ["dateimanager", "dolphin", "dateien", "ordner oeffnen",
                 "dolfin", "delfin", "datei manager", "explorer"]},   # Hauptauftrag 5/8
    {"cmd": "nautilus &",                             "detect": ("which", "nautilus"),
     "proc": "nautilus",   "kill": ("nautilus", "nautilus"),
     "phrases": ["dateimanager", "nautilus", "dateien", "ordner oeffnen"]},
    {"cmd": "konsole &",                              "detect": ("which", "konsole"),
     "proc": None,         "kill": ("konsole", "konsole"),
     "phrases": ["terminal", "konsole", "kommandozeile", "shell oeffnen",
                 "terminal oeffnen", "konsole oeffnen", "terminal auf", "konsole auf"]},   # Hauptauftrag 5/8
    {"cmd": "xterm &",                                "detect": ("which", "xterm"),
     "proc": None,         "kill": ("xterm", "xterm"),
     "phrases": ["terminal", "xterm", "shell"]},
    {"cmd": "spectacle &",                            "detect": ("which", "spectacle"),
     "proc": "spectacle",  "kill": ("spectacle", "spectacle"),
     # "phrases": ["screenshot", "bildschirmfoto", "bildschirm fotografieren",
     #             "spectacle", "spektakel", "spektra"]},   # bis 3.9.139
     "phrases": ["spectacle", "spektakel", "spektra", "spectacle oeffnen"]},
    # Ein echtes Foto, kein Fenster (Heiko, 08.11.2026): -b nimmt im
    # Hintergrund auf, Spectacle speichert in seinen Standardordner und
    # zeigt seine Benachrichtigung. proc None, sonst meldet
    # is_app_running() "laeuft bereits", sobald Spectacle offen ist.
    # Gesprochen wird der bestehende Satz "Starte <erste Phrase>".
    # Phrasen VORLAEUFIG - Wortlaut entscheidet der Nutzer.
    {"cmd": "spectacle -b &",                         "detect": ("which", "spectacle"),
     "proc": None,         "kill": None,
     "phrases": ["screenshot", "bildschirmfoto", "bildschirm fotografieren",
                 "foto vom bildschirm", "screenshot machen",
                 "bildschirmfoto machen"]},
    {"cmd": "gwenview &",                             "detect": ("which", "gwenview"),
     "proc": "gwenview",   "kill": ("gwenview", "gwenview"),
     "phrases": ["gwenview", "bildbetrachter", "quinfue", "quellview", "quinview",
                 "when view", "gwen view", "gwenvue", "bilder anzeigen", "bilderanzeige"]},   # Hauptauftrag 5/8
    # Kooha, Bildschirmrekorder ohne Startparameter — nur oeffnen.
    # Phrasen VORLAEUFIG - Wortlaut entscheidet der Nutzer.
    {"cmd": "kooha &",                                "detect": ("which", "kooha"),
     "proc": "kooha",      "kill": ("kooha", "kooha"),
     "phrases": ["kooha"]},
    # Ark: Live-Log 07.11.2026, sieben Oeffnen-Versuche ohne Treffer.
    # Gehoerte Formen (aak, alk, kdearchivierungsprogramm) werden in
    # WHISPER_WORD_FIXES zu "ark" bzw. "kde archivierungsprogramm".
    # Beim Schliessen greifen zusaetzlich _FENSTER_VARIANTEN.
    {"cmd": "ark &",                                  "detect": ("which", "ark"),
     "proc": "ark",        "kill": ("ark", "ark"),
     # "phrases": ["ark", "archivierungsprogramm", "kde archivierungsprogramm",
     #             "archivprogramm", "kde archivprogramm"]},   # bis 3.9.139
     # Allgemeine Namen (Heiko, 08.11.2026: "ZIP-Programm oder ARC-
     # Programm, das muss nahtlos uebergreifen"). VORLAEUFIG.
     "phrases": ["ark", "archivierungsprogramm", "kde archivierungsprogramm",
                 "archivprogramm", "kde archivprogramm",
                 "zip programm", "zip", "archiv", "archiv programm",
                 "packprogramm"]},
    {"cmd": "gnome-screenshot &",                     "detect": ("which", "gnome-screenshot"),
     "proc": "gnome-screenshot", "kill": None,
     "phrases": ["screenshot", "bildschirmfoto"]},
    # Spiele
    {"cmd": "lutris &",                               "detect": ("which", "lutris"),
     "proc": "lutris",     "kill": ("lutris", "lutris"),
     "phrases": ["lutris", "spielebibliothek", "spielemanager"]},
    {"cmd": "steam &",                                "detect": ("which", "steam"),
     "proc": "steam",      "kill": ("steam", "steam"),
     "phrases": ["steam", "steam starten"]},
    {"cmd": "haruna &",                               "detect": ("which", "haruna"),
     "proc": "haruna",     "kill": ("haruna", "haruna"),
     "phrases": ["haruna", "haruna player", "haruna starten", "videoplayer"]},
    {"cmd": "flatpak run org.kde.kclock &",           "detect": ("flatpak", "org.kde.kclock"),
     "proc": "kclock",     "kill": ("kclock", "kclock"),
     "phrases": ["kclock", "uhr", "stoppuhr", "timer starten", "wecker"]},
]

def _detect_flatpak_ids():
    """Gibt Set aller installierten Flatpak-App-IDs zurück."""
    try:
        out = subprocess.run(
            ["flatpak", "list", "--app", "--columns=application"],
            capture_output=True, text=True, timeout=5
        ).stdout
        return set(line.strip() for line in out.splitlines() if line.strip())
    except Exception:
        return set()

# Ergebnis der Programmsuche. None heisst: noch nicht gesucht.
_APPS_GEFUNDEN = [None]


def apps_suche_vergessen() -> None:
    """Vergisst das Ergebnis der Programmsuche. Fuer Tests und Neulauf."""
    _APPS_GEFUNDEN[0] = None


def detect_installed_apps(neu: bool = False):
    """Prüft welche Apps installiert sind und befüllt COMMANDS, PROC_CHECK, KILLABLE_APPS.

    Gibt die Liste der gefundenen Programme zurueck.

    WARUM sie sich das Ergebnis merkt (24.10.2026): "Programmsuche
    laeuft doppelt ('Apps erkannt: 38' zweimal). Nur einmal, Ergebnis
    teilen." Zwei Aufrufer wollen dasselbe —

        COMTUX_4.py:1109   baut die Befehlsliste fuer das Fenster
        comtux_vorbereiten Schritt 8 im gemeinsamen Startweg

    — und beide suchten vollstaendig: fuer jeden Eintrag in
    APP_REGISTRY ein shutil.which(), die Flatpak-Liste oder ein Blick
    ins Dateisystem. Zweimal ist genau doppelt so viel.

    WESHALB hier und nicht bei den Aufrufern: beide duerfen weiter
    rufen, ohne voneinander zu wissen. Das ist die kleinere Aenderung,
    und sie haelt auch dann noch, wenn ein dritter Aufrufer dazukommt —
    anders als eine Absprache zwischen zwei Dateien, die beim naechsten
    Umbau niemand mehr kennt.

    neu=True sucht trotzdem. Gebraucht wird das, wenn waehrend des
    Betriebs ein Programm nachinstalliert wurde.
    """
    if not neu and _APPS_GEFUNDEN[0] is not None:
        return _APPS_GEFUNDEN[0]
    import shutil
    flatpak_ids = _detect_flatpak_ids()
    found, skipped = [], []

    for app in APP_REGISTRY:
        method, target = app["detect"]
        installed = False
        if method == "which":
            installed = shutil.which(target) is not None
        elif method == "flatpak":
            installed = target in flatpak_ids
        elif method == "file":
            # Eigene Skripte liegen nicht im PATH. Nur ausfuehrbare Dateien
            # zaehlen — ein Skript ohne +x startet sonst stumm nicht.
            installed = os.path.isfile(target) and os.access(target, os.X_OK)

        if installed:
            cmd = app["cmd"]
            # Doppelte Phrasen (z.B. dolphin + nautilus haben beide "dateimanager")
            # → nur wenn Befehl noch nicht in COMMANDS
            if cmd not in COMMANDS:
                COMMANDS[cmd] = app["phrases"]
            if app["proc"]:
                PROC_CHECK[cmd] = app["proc"]
            if app["kill"]:
                kill_alias, kill_proc = app["kill"]
                KILLABLE_APPS[kill_alias] = kill_proc
                if method == "flatpak":
                    FLATPAK_KILL_IDS[kill_proc] = target
            found.append(target)
        else:
            skipped.append(target)

    # Fallback-Phrasen: erst jetzt, wenn feststeht, was sonst belegt ist.
    # Eine Phrase wird nur nachgetragen, wenn kein anderer Befehl sie schon
    # fuehrt — sonst haetten zwei Befehle denselben Alias und es waere
    # Zufall, welcher trifft.
    for app in APP_REGISTRY:
        extra = app.get("phrases_fallback")
        cmd = app["cmd"]
        if not extra or cmd not in COMMANDS:
            continue
        belegt = {p for aliase in COMMANDS.values() for p in aliase}
        frei = [p for p in extra if p not in belegt]
        if frei:
            COMMANDS[cmd] = list(COMMANDS[cmd]) + frei
            print(f"\033[2m  Ersatzbefehl   : {', '.join(frei)} "
                  f"-> {cmd.split()[0]}\033[0m", flush=True)

    print(f"\033[0;32m  Apps erkannt   : {len(found)} installiert\033[0m", flush=True)
    if skipped:
        print(f"\033[2m  Nicht gefunden : {', '.join(skipped)}\033[0m", flush=True)
    _APPS_GEFUNDEN[0] = list(found)
    return _APPS_GEFUNDEN[0]

# Mapping: Shell-Befehl → Prozessname für pgrep-Check.
# Befehle ohne Eintrag (pactl, playerctl, …) werden immer ausgeführt.
# Wird durch detect_installed_apps() befüllt.
PROC_CHECK = {
    # "konsole &" bewusst NICHT in PROC_CHECK — Terminal darf mehrfach öffnen!
}

def is_app_running(cmd_exec):
    """True wenn der Prozess zu cmd_exec bereits läuft."""
    proc = PROC_CHECK.get(cmd_exec)
    if not proc:
        return False
    try:
        return subprocess.run(["pgrep", "-x", proc], capture_output=True).returncode == 0
    except Exception:
        return False

# Mapping: Sprachname → Prozessname für "X beenden" per pkill.
KILLABLE_APPS = {
    "firefox":     "firefox",
    # Hauptauftrag 5/8 (12.11.2026): Verhoerer aus Heikos Logs, kurze Formen
    "feierfox":    "firefox",   "feier folk": "firefox",   "fire fox":   "firefox",
    "kipas":       "keepassxc", "kipas xc":   "keepassxc", "kipass":     "keepassxc",
    "key pass":    "keepassxc", "keypass":    "keepassxc", "kiepass":    "keepassxc",
    "quinfue":     "gwenview",  "quellview":  "gwenview",  "quinview":   "gwenview",
    "when view":   "gwenview",  "gwen view":  "gwenview",  "bildbetrachter": "gwenview",
    "dolfin":      "dolphin",   "delfin":     "dolphin",   "dateimanager":   "dolphin",
    "sanderbird":  "thunderbird", "thunder bird": "thunderbird", "donnervogel": "thunderbird",
    "frietube":    "freetube",  "free tube":  "freetube",
    # Chrome fehlte: "schliesse google chrome" lief ins Leere. Der
    # Prozess heisst chrome (/opt/google/chrome/chrome), nicht
    # google-chrome-stable — das ist nur der Starter.
    "google chrome": "chrome",
    "chrome":        "chrome",
    # Whisper hoert "Chromium" oft als "Gromium"; die unscharfe Suche in
    # find_app_to_kill findet das ueber diesen Alias.
    "chromium":      "chromium",
    "kate":        "kate",
    "geany":       "geany",
    "code":        "code",
    "gimp":        "gimp",
    "blender":     "blender",
    "audacity":    "audacity",
    "vlc":         "vlc",
    "obs":         "obs",
    "kdenlive":    "kdenlive",
    "telegram":    "telegram-desktop",
    "thunderbird": "thunderbird",
    "inkscape":    "inkscape",
    "dolphin":     "dolphin",
    "konsole":     "konsole",
    "steam":       "steam",
    "freetube":    "freetube",
    "free tube":   "freetube",
    "freitube":    "freetube",
    "haruna":      "haruna",
    "webcam":      "cheese",
    "lutris":      "lutris",
    "hydrogen":    "hydrogen",
    "bitwig":      "bitwig-studio",
    "libreoffice": "soffice",
    "writer":      "soffice",
    "keepass":     "keepassxc",
    "terminal":    "konsole",
    # Nachgetragen aus dem laufenden Desktop: diese Fenster waren offen,
    # liessen sich aber nicht per Namen schliessen.
    "emoji":         "plasma-emojier",     # eigener Prozess, nicht plasmashell
    "emoji auswahl": "plasma-emojier",
    "spectacle":     "spectacle",
    "screenshot":    "spectacle",
    "spektakel":     "spectacle",   # Whisper hoert den Namen deutsch
    "spektra":       "spectacle",
    "ark":           "ark",
    "archiv":        "ark",
    "whatsapp":      "whatsie",
    "whatsie":       "whatsie",
    "systemeinstellungen": "systemsettings",
    "einstellungen": "systemsettings",
    "kdeconnect":    "kdeconnect",
    "kde connect":   "kdeconnect",
    "qpwgraph":      "qpwgraph",
    "patchbay":      "qpwgraph",
}

# Prozessname → Flatpak-ID fuer Programme aus der Sandbox. Gefuellt in
# detect_installed_apps() aus dem detect-Feld der Programmliste, damit
# die ID nur an einer Stelle steht. pkill -f sieht in der bwrap-Sandbox
# einen anderen Namen (Telegram statt telegram-desktop) und trifft nichts;
# "flatpak kill <id>" beendet die ganze Sandbox.
FLATPAK_KILL_IDS = {}

# ---- Laufende Prozesse eines Programms, per psutil (Stufe 1) -----------
# Nie getroffen werden: COMTUX selbst mitsamt allen Eltern (Shell,
# Konsole, Claude Code), Terminals, die Plasma-Oberflaeche und KWin.
_PROZESS_SCHUTZ = frozenset((
    "comtux", "comtux_4", "comtux_4.py", "python", "python3",
    "konsole", "yakuake", "claude", "bash", "zsh", "fish", "sh",
    "plasmashell", "kwin_wayland", "kwin_wayland_wrapper", "kwin_x11",
    "systemd",
))


def _psutil():
    """psutil, wenn es im venv liegt — sonst None."""
    try:
        import psutil
        return psutil
    except ImportError:
        return None


def _flatpak_id_von(pid: int) -> str:
    """Flatpak-ID aus der cgroup (app-flatpak-<ID>-<nr>.scope), sonst ''."""
    try:
        with open(f"/proc/{pid}/cgroup", encoding="utf-8") as fh:
            m = re.search(r"app-flatpak-(.+)-\d+\.scope", fh.read())
        return m.group(1).lower() if m else ""
    except OSError:
        return ""


def _binary_namen(programm: str) -> set:
    """Namen, unter denen `programm` als Prozess laufen kann.

    Der Tabellenname selbst, sein Dateiname ("/opt/zoom" -> "zoom"),
    dazu der Binary-Name aus dem Startbefehl der Programmtabelle
    (erste Komponente, bei Symlinks auch das aufgeloeste Ziel:
    zoom -> ZoomLauncher, libreoffice -> soffice). Flatpak-Befehle
    liefern hier NICHTS — --command=-Namen wie run.sh sind generisch
    und koennten ein fremdes Programm treffen (Entscheidung Heiko,
    07.11.2026); fuer Flatpaks gilt allein die cgroup in prozesse_von().
    Immer nur GANZE Namen, nie Teilstrings.
    """
    import shlex, shutil
    namen = {programm.lower(), os.path.basename(programm).lower()}
    befehle = [app["cmd"] for app in APP_REGISTRY
               if app.get("kill") and app["kill"][1] == programm]
    befehle += [cmd for cmd, proc in PROC_CHECK.items() if proc == programm]
    for cmd in befehle:
        try:
            teile = shlex.split(cmd.replace("&", " "))
        except ValueError:
            continue
        if not teile or teile[0] == "flatpak":
            continue
        namen.add(os.path.basename(teile[0]).lower())
        pfad = shutil.which(teile[0]) or teile[0]
        if os.path.exists(pfad):
            namen.add(os.path.basename(os.path.realpath(pfad)).lower())
    return {n for n in namen if n}


def prozesse_von(programm: str) -> list:
    """PIDs des eigenen Benutzers, die zu `programm` gehoeren.

    Trifft nur den Prozessnamen oder den Dateinamen der Programmdatei
    GENAU (kate -> /usr/bin/kate), zusaetzlich den Binary-Namen aus dem
    Startbefehl der Programmtabelle (_binary_namen(), 07.11.2026:
    "Befehlsname mit PID und Binary-Namen verknuepfen"), nie ein Wort
    in der Kommandozeile —
    das war der Fehler von pkill -f (07.11.2026: 'pgrep -f discord'
    traf die Shell von Claude Code). Gross/Klein spielt keine Rolle.
    Flatpak-Programme laufen im Sandkasten als bwrap; erkannt werden
    sie ueber die cgroup app-flatpak-<ID>. Eigener Prozess, alle Eltern
    und _PROZESS_SCHUTZ bleiben immer aussen vor. Ohne psutil: leer.
    """
    ps = _psutil()
    if not ps or not programm:
        return []
    ziele = _binary_namen(programm)
    flatpak_id = FLATPAK_KILL_IDS.get(programm, "").lower()
    try:
        ich = ps.Process(os.getpid())
        tabu = {ich.pid} | {p.pid for p in ich.parents()}
    except Exception:
        tabu = {os.getpid()}
    uid = os.getuid()
    treffer = []
    for p in ps.process_iter(["pid", "name", "exe", "uids"]):
        try:
            if p.pid in tabu or not p.info["uids"] or p.info["uids"].real != uid:
                continue
            name  = (p.info["name"] or "").lower()
            datei = os.path.basename(p.info["exe"] or "").lower()
            # Schutz gilt fuer Name UND Programmdatei: ein Skript wie
            # tux_temp_monitor.sh heisst anders, laeuft aber als
            # /usr/bin/bash (Fund im Test, 07.11.2026).
            if name in _PROZESS_SCHUTZ or datei in _PROZESS_SCHUTZ:
                continue
            if name in ziele or datei in ziele:
                treffer.append(p.pid)
            elif flatpak_id and _flatpak_id_von(p.pid) == flatpak_id:
                treffer.append(p.pid)
        except (ps.NoSuchProcess, ps.AccessDenied, ps.ZombieProcess):
            continue
    return treffer


def prozesse_beenden(pids: list) -> int:
    """Beendet GENAU diese PIDs hoeflich (SIGTERM, kein SIGKILL).

    Nur die Wurzeln der Gruppe bekommen das Signal — Firefox und Chrome
    raeumen ihre Unterprozesse selbst auf, wie beim Klick auf das
    Schliessen-Kreuz. Gibt die Zahl der signalisierten Prozesse zurueck.
    """
    ps = _psutil()
    if not ps or not pids:
        return 0
    menge = set(pids)
    n = 0
    for pid in pids:
        try:
            p = ps.Process(pid)
            if p.ppid() in menge:
                continue
            p.terminate()
            n += 1
        except (ps.NoSuchProcess, ps.AccessDenied, ps.ZombieProcess):
            continue
    return n


def laufende_programme() -> list:
    """Welche Programme der Tabelle laufen gerade — ein Eintrag je Programm.

    EIN Durchgang durch die Prozessliste (nicht ein prozesse_von() je
    Programm, das waeren 43 Durchgaenge): Name und Programmdatei werden
    einmal eingesammelt, die cgroup nur fuer Sandkasten-Prozesse
    (bwrap, /app/...) gelesen. Dann wird jedes Programm aus
    KILLABLE_APPS ueber _binary_namen() und FLATPAK_KILL_IDS
    nachgeschlagen. Chrome mit 70 Prozessen ist so EIN Eintrag.
    Gleiche Schutzliste wie beim Schliessen. Ohne psutil: leer.

    Rueckgabe: [{"name": gesprochener Name, "proc": Tabellenname,
                 "anzahl": Prozesse}], nach Name sortiert.
    """
    ps = _psutil()
    if not ps:
        return []
    uid = os.getuid()
    try:
        ich = ps.Process(os.getpid())
        tabu = {ich.pid} | {p.pid for p in ich.parents()}
    except Exception:
        tabu = {os.getpid()}
    nach_name, nach_cgroup = {}, {}
    for p in ps.process_iter(["pid", "name", "exe", "uids"]):
        try:
            if p.pid in tabu or not p.info["uids"] or p.info["uids"].real != uid:
                continue
            exe   = p.info["exe"] or ""
            name  = (p.info["name"] or "").lower()
            datei = os.path.basename(exe).lower()
            if name in _PROZESS_SCHUTZ or datei in _PROZESS_SCHUTZ:
                continue
            for schluessel in {name, datei} - {""}:
                nach_name.setdefault(schluessel, set()).add(p.pid)
            if name == "bwrap" or exe.startswith("/app/"):
                fid = _flatpak_id_von(p.pid)
                if fid:
                    nach_cgroup.setdefault(fid, set()).add(p.pid)
        except (ps.NoSuchProcess, ps.AccessDenied, ps.ZombieProcess):
            continue
    ergebnis, gesehen = [], set()
    for alias, proc in KILLABLE_APPS.items():
        if proc in gesehen:
            continue
        gesehen.add(proc)
        pids = set()
        for n in _binary_namen(proc):
            pids |= nach_name.get(n, set())
        fid = FLATPAK_KILL_IDS.get(proc, "").lower()
        if fid:
            pids |= nach_cgroup.get(fid, set())
        if pids:
            ergebnis.append({"name": alias, "proc": proc, "anzahl": len(pids)})
    return sorted(ergebnis, key=lambda e: e["name"])


def find_app_to_kill(text):
    """Erkennt 'X beenden/schließe/stoppe' — gibt Prozessnamen zurück oder None."""
    # Wortliste steht auf Modulebene als _KILL_WORTE — derselbe Satz
    # Woerter wird im Fenster-Rueckfall weggeworfen.
    t = text
    for kw in _KILL_WORTE:
        t = t.replace(kw, "").strip()
    if not t:
        return None
    # Prompt 05 Teil 3 (11.11.2026, Heikos Test 22:52): "schliesse
    # warentie-einstellungen" traf den Alias "einstellungen" und beendete die
    # Systemeinstellungen statt Variety. Regel: bleibt neben dem Alias noch ein
    # eigenes Wort (ab 4 Zeichen) uebrig, ist es ein ANDERES Programm — dann
    # kein Tabellentreffer, sondern der Fensterweg mit Rueckfrage.
    _fueller = (set(_FENSTER_FUELLER) | {w for kw in _KILL_WORTE for w in kw.split()}
                | {"mach", "zu", "player", "browser", "editor", "studio", "viewer",
                   "manager", "tool", "client"})
    def _glatt(s: str) -> str:
        return re.sub(r"[\-_]+", " ", falte(s))
    def _rest_hat_eigenes_wort(proc_name: str, gehoert: str = "") -> bool:
        """Alle Aliasse DIESES Programms aus dem Satz nehmen ('emoji' und
        'emoji auswahl' gehoeren zusammen); bleibt ein eigenes Wort, ist es
        ein anderes Programm."""
        rest = _glatt(t)
        if gehoert:                                   # das verhoerte Wort selbst ('gromium')
            rest = re.sub(r"(?<!\w)" + re.escape(_glatt(gehoert)) + r"(?!\w)", " ", rest)
        for al in sorted((a for a, pr in KILLABLE_APPS.items() if pr == proc_name), key=len, reverse=True):
            rest = re.sub(r"(?<!\w)" + re.escape(_glatt(al)) + r"(?!\w)", " ", rest)
        return any(len(w) >= 4 and w not in _fueller
                   for w in re.split(r"[\s.,:;!?]+", rest) if w)
    for alias, proc in KILLABLE_APPS.items():
        if alias_trifft(alias, t):
            if _rest_hat_eigenes_wort(proc):
                print(f"{DIM}  Alias '{alias}' passt nur zum Teil von '{t}' — "
                      f"kein Tabellentreffer, Fensterweg{RST}", flush=True)
                return None
            return proc
    alias_list = list(KILLABLE_APPS.keys())
    for word in t.split():
        if len(word) >= 4:
            hits = get_close_matches(word, alias_list, n=1, cutoff=0.70)
            if hits:
                if _rest_hat_eigenes_wort(KILLABLE_APPS[hits[0]], word):
                    return None
                return KILLABLE_APPS[hits[0]]
    return None

# EDITOR_PROCESSES und get_open_editor sind mit v3.9.20 entfallen. Sie
# suchten nach einem offenen Editor, um ihm ungefragt Text anzubieten —
# COMTUX fasst fremde Fenster nicht mehr von selbst an.

def fuzzy_find_command(text):
    """Findet Befehl per difflib wenn exakte Suche scheitert.
    Gibt (cmd_exec, matched_alias) oder (None, None) zurück."""
    # Sicherheitskritische Befehle: NUR exakter Match, kein Fuzzy
    _NO_FUZZY = {"__quit__", "systemctl poweroff", "systemctl reboot"}
    # Schluessel ist die gefaltete Form, der Wert behaelt den Alias im
    # Original — gemeldet wird im Protokoll, was in COMMANDS steht.
    candidates = {falte(alias): (cmd, alias)
                  for cmd, aliases in COMMANDS.items()
                  for alias in aliases
                  if len(alias) >= 5 and cmd not in _NO_FUZZY}
    alias_list = list(candidates.keys())
    words = falte(text).split()
    for word in words:
        if len(word) < 4:
            continue
        # Kurze App-Namen (4-5 Zeichen, z.B. "vlc") etwas toleranter
        co = 0.75 if len(word) <= 5 else 0.82
        hits = get_close_matches(word, alias_list, n=1, cutoff=co)
        if hits:
            return candidates[hits[0]]
    for i in range(len(words) - 1):
        phrase = f"{words[i]} {words[i+1]}"
        hits = get_close_matches(phrase, alias_list, n=1, cutoff=0.82)
        if hits:
            return candidates[hits[0]]
    return None, None

# Programme, die IMMER in den Wortschatz gehoeren, auch wenn die Liste
# hinten abgeschnitten wird (Heiko, 07.11.2026: Ark und Spectacle
# wurden nicht verstanden). Wortlaut entscheidet Heiko.
_WORTSCHATZ_LAUFEND = {"wann": 0.0, "text": ""}
WORTSCHATZ_LAUFEND_S = 60.0


def wortschatz_laufend() -> str:
    """Prompt 05 Teil 3 (11.11.2026): Namen der laufenden Programme und offenen
    Fenster (KWin-Klasse, erstes Titelwort) als Whisper-Vorgabe, damit Whisper
    'gwenview', 'variety', 'keepassxc' schreibt statt 'quellview', 'warentie',
    'kipas xc'. Hoechstens 200 Zeichen, alle 60 s neu (KWin-Abfrage dauert 1 s)."""
    jetzt = time.time()
    if jetzt - _WORTSCHATZ_LAUFEND["wann"] < WORTSCHATZ_LAUFEND_S:
        return _WORTSCHATZ_LAUFEND["text"]
    namen = []
    try:
        for e in laufende_programme():
            namen.append(str(e.get("name") or ""))
        _fenster = _kwin_fensterliste()
        _WORTSCHATZ_LAUFEND["fenster"] = _fenster          # fuer ki_lage()
        for f in _fenster:
            klasse = str(f.get("klasse") or "").split(".")[-1]
            namen.append(klasse)
            erstes = re.split(r"[\s\-_:|·/()\[\]]+", str(f.get("titel") or ""))[0]
            if len(erstes) >= 4:
                namen.append(erstes.lower())
    except Exception as e:
        print(f"{DIM}  Wortschatz laufend: {e}{RST}", flush=True)
    aus, gesehen = [], set()
    for n in namen:
        n = n.strip().lower()
        if len(n) >= 3 and n not in gesehen and "comtux" not in n:
            gesehen.add(n); aus.append(n)
    text = ""
    for n in aus:
        kandidat = f"{text}, {n}" if text else n
        if len(kandidat) > 200:
            break
        text = kandidat
    _WORTSCHATZ_LAUFEND.update(wann=jetzt, text=text)
    return text


def whisper_vorgabe() -> str:
    """Laufende Namen zuerst (Whisper behaelt bei zu langer Vorgabe das Ende),
    dann der feste Wortschatz."""
    dyn = wortschatz_laufend()
    return f"{dyn}, {INITIAL_PROMPT}" if dyn else INITIAL_PROMPT


PROMPT_VORRANG = ("ark", "spectacle", "spektakel")


# def build_initial_prompt(max_chars: int = 600) -> str:   # bis 3.9.138
def build_initial_prompt(max_chars: int = 630) -> str:
    """Baut den Whisper-initial_prompt aus allen bekannten Befehlswoertern.

    Der Prompt konditioniert das Modell auf genau den Wortschatz, den
    COMTUX erwartet. Das hebt die Treffsicherheit dort, wo sie zaehlt:
    bei Programmnamen wie "bitwig", "kdenlive" oder "keepassxc", die
    Whisper sonst als Alltagswoerter verschreibt.

    Whisper begrenzt den Prompt auf 224 Tokens und ignoriert stillschweigend
    alles darueber. Deshalb wird nach max_chars abgeschnitten: zuerst
    Hotword und Satz-Prefixe, danach je Befehl die kuerzeste und damit
    praegnanteste Phrase.
    """
    # teile   = ["comtux", "starte", "oeffne", "öffne", "beende", "zeige", "stoppe"]   # bis 3.9.138
    teile   = (["comtux", "starte", "oeffne", "öffne", "beende", "zeige", "stoppe"]
               + list(PROMPT_VORRANG))
    gesehen = set(teile)
    for aliases in COMMANDS.values():
        if not aliases:
            continue
        phrase = min(aliases, key=len).strip().lower()
        if phrase and phrase not in gesehen:
            gesehen.add(phrase)
            teile.append(phrase)

    prompt = ""
    for teil in teile:
        kandidat = f"{prompt}, {teil}" if prompt else teil
        if len(kandidat) > max_chars:
            break
        prompt = kandidat
    return prompt + "."


# ------------------------------------------------------------------------------
# Umlautfaltung fuer den VERGLEICH — nicht fuer die Anzeige
# ------------------------------------------------------------------------------
# Die Alias-Listen sind durchgehend in ae/oe/ue geschrieben, Whisper liefert
# aber echte Umlaute. Damit traf "naechster titel" nie, wenn gesagt wurde
# "musik naechster titel" — im Protokoll vom 11.10.2026 landete der Satz als
# Liedtext im Musik-Modus und wurde verworfen.
#
# Bisher half nur, jede Form doppelt einzutragen ("wie spaet" neben "wie
# spät"). Das ist bei ueber 200 Aliasen nicht zu halten: wer einen neuen
# anlegt, vergisst die zweite Form, und der Befehl fehlt still.
#
# Darum wird hier zentral gefaltet, und zwar NUR zum Vergleichen. Der
# angezeigte und diktierte Text behaelt seine Umlaute — faltet man ihn mit,
# landet "schöne Grüße" als "schoene Gruesse" in der Zwischenablage.
_FALTUNG = str.maketrans({
    "ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
    "Ä": "ae", "Ö": "oe", "Ü": "ue",
    "é": "e", "è": "e", "ê": "e", "á": "a", "à": "a", "í": "i", "ó": "o",
    "ú": "u", "â": "a", "ô": "o", "û": "u", "ç": "c", "ñ": "n",
})


def falte(text) -> str:
    """Vergleichsform eines Textes: klein, ohne Umlaute und Akzente."""
    return str(text).lower().translate(_FALTUNG)


def enthaelt(alias, text) -> bool:
    """Steht der Alias im Text? Umlautunabhaengig."""
    return falte(alias) in falte(text)


def alias_trifft(alias, text) -> bool:
    """Steht der Alias als ganzes Wort im Text? Umlautunabhaengig.

    Anlass (25.10.2026, 16:19): "oeffne vlc player" startete die
    Musikwiedergabe statt VLC. Der Alias "play" von "playerctl play"
    stand als Teilstring in "player", war mit vier Zeichen laenger als
    "vlc" mit drei, und der laengste Alias gewinnt. Dasselbe traf
    "player." allein und "oeffne.vlt-player".

    Darum fuer die ALIAS-Suche Wortgrenzen: "play" trifft "play", aber
    nicht "player" oder "playlist". Mehrwort-Aliase ("vlc player
    oeffnen") bleiben als Ganzes erhalten, Umlaute laufen wie bei
    enthaelt() ueber falte().

    enthaelt() bleibt daneben bestehen und ist weiter richtig fuer
    Woerter, die als WORTANFANG gemeint sind: die Schliess-Ausloeser
    ("schliess" in "schliessen"), "comtux beenden", "poste"/"posten"
    und die Wetter-Aliase ("wetter" in "wetterlage"). Mit Wortgrenze
    an diesen Stellen ginge "vlc player schliessen" in die Startsuche
    und wuerde VLC OEFFNEN - geprueft am 25.10.2026 an 108 Saetzen.
    """
    a = falte(alias)
    if not a:
        return False
    return re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", falte(text)) is not None


def normalize_text(text):
    """Normalisiert Whisper-Ausgabe: bereinigt Hotword-Schreibweisen."""
    t = text.lower()
    # seit 3.9.160: nur ganze Woerter ersetzen. Mit reinem replace machte die
    # Variante "comtu" aus einem schon richtigen "comtux" ein "comtuxx".
    for wrong, right in HOTWORD_FIXES:
        t = re.sub(r"(?<![a-zäöüß0-9])" + re.escape(wrong) + r"(?![a-zäöüß0-9])", right, t)
    # Führende Kommas/Punkte entfernen (Whisper-Artefakt bei kurzen Aufnahmen)
    t = t.lstrip(', .!?')
    return t

# ==============================================================================
# WHISPER_WORD_FIXES — Korrigiert häufige Whisper-Transkriptionsfehler
# für bekannte App-Namen und Befehle (Levenshtein via difflib).
# Wird in fuzzy_command_fix() genutzt, das in normalize_text_deep() aufgerufen wird.
# Bekannte Fehler: "reimer"→"timer", "thunderbolt"→"thunderbird", etc.
# TUXPLAYER-RHODIUM-STANDARD | Heiko Schäfer | tuxhs.de | GPL-3.0-or-later
# ==============================================================================
WHISPER_WORD_FIXES = {
    # App-Namen (Whisper-Fehler → korrekt)
    "thunderbolt":  "thunderbird",
    "thunderbit":   "thunderbird",
    "firefoxes":    "firefox",
    "firefoxx":     "firefox",
    "blander":      "blender",
    "blendr":       "blender",
    "inkskape":     "inkscape",
    "inkscap":      "inkscape",
    "bitwich":      "bitwig",
    "bitvick":      "bitwig",
    "gipm":         "gimp",
    "gemp":         "gimp",
    "audacit":      "audacity",
    "odacity":      "audacity",
    "hydrogens":    "hydrogen",
    "hydrogene":    "hydrogen",
    "fretube":      "freetube",
    "freetub":      "freetube",
    "freetubе":     "freetube",
    "keepas":       "keepass",
    "keepassx":     "keepassxc",
    "lüttris":      "lutris",
    "lutrias":      "lutris",
    "reimer":       "timer",
    "timer":        "timer",
    "kdenliv":      "kdenlive",
    "kdenlife":     "kdenlive",
    "spectakle":    "spectacle",
    "spectakel":    "spectacle",
    # Ark (07.11.2026): so hat Whisper den Namen gehoert. "arg", "auge"
    # und "arge" stehen bewusst NICHT hier — echte Woerter bzw. Konflikt
    # mit "sort arge"; beim Fenster-Schliessen gelten sie ueber
    # _FENSTER_VARIANTEN weiter.
    "aak":          "ark",
    "alk":          "ark",
    "kdearchivierungsprogramm": "kde archivierungsprogramm",
    # 08.11.2026: weitere Hoerformen aus dem Live-Test.
    "alek":         "ark",
    "archivirus":   "archivierungsprogramm",
    "koha":         "kooha",
    "telegramm":    "telegram",
    "telegrам":     "telegram",
    "libreoffis":   "libreoffice",
    "libreofficе":  "libreoffice",
    "freecaat":     "freecad",
    "free caat":    "freecad",
    # Befehle
    "startet":      "starte",
    "startens":     "starte",
    "öffnet":       "öffne",
    "öffnen":       "öffne",
    "beendet":      "beende",
    "schließt":     "schließe",
    "schliest":     "schließe",
}

# Ab welcher Aehnlichkeit ein Wort als verhoert gilt und ersetzt wird.
#
# Waren 0.80 — zu niedrig, gemessen am 11.10.2026:
#   schalten / ausschalten   0.842     (ein anderes Wort, keine Verhoerung)
#   weiter   / writer        0.833     (zerstoerte diktierten Text)
#   spielen  / abspielen     0.875     (ein anderes Wort)
# Echte Verhoerungen liegen darueber:
#   stumschalzen / stummschalten  0.880
#   musick       / musik          0.909
# Was zwischen 0.80 und 0.86 wirklich verhoert ist, steht als Paar in
# WHISPER_WORD_FIXES und wird in Schritt 1 ohnehin getroffen.
WORTFIX_GRENZE = 0.86


def fuzzy_command_fix(text: str) -> str:
    """
    Korrigiert Whisper-Transkriptionsfehler für bekannte App-Namen/Befehle.
    Schritt 1: Exakte Wort-Ersetzung aus WHISPER_WORD_FIXES.
    Schritt 2: Difflib-Fuzzy gegen alle bekannten Phrasen (cutoff 0.80).
    Gibt korrigierten Text zurück.
    """
    words = text.lower().split()
    corrected = []
    changed = False

    # Nur Einzel-Wörter aus COMMANDS sammeln (kein Multi-Wort-Match pro Wort,
    # verhindert z.B. "mikrofon" → "mikrofon an" durch false-positive Fuzzy-Match)
    known_terms = set()
    for aliases in COMMANDS.values():
        for a in aliases:
            if len(a) >= 4 and ' ' not in a:
                known_terms.add(a)
    known_list = sorted(known_terms)

    for word in words:
        # Schritt 1: direkte Wort-Fixes
        if word in WHISPER_WORD_FIXES:
            corrected.append(WHISPER_WORD_FIXES[word])
            changed = True
            continue

        # Schritt 2: Fuzzy gegen bekannte Terme (nur für längere Wörter)
        #
        # Diese Stufe hat am 11.10.2026 mehr zerstoert als geholfen:
        #
        #   'musik stumm schalten'    -> 'musik stumm ausschalten'
        #   'laeuft trotzdem weiter'  -> 'laeuft trotzdem writer'
        #   'spielen musik ab'        -> 'abspielen musik ab'
        #
        # Im ersten Fall war es ein gueltiger Befehl, der danach keinen
        # Treffer mehr hatte; in den anderen diktierter Text. Alle drei
        # Woerter sind einwandfreies Deutsch — Whisper hatte sich gar
        # nicht verhoert. Drei Schranken dagegen:
        if word in known_terms:
            # Das Wort IST schon ein Alias. Daran wird nicht gedreht.
            corrected.append(word)
            continue

        if len(word) >= 5:
            hits = get_close_matches(word, known_list, n=1,
                                     cutoff=WORTFIX_GRENZE)
            kandidat = hits[0] if hits else ""
            # Steckt das eine Wort im anderen, ist es keine Verhoerung,
            # sondern ein anderes Wort: schalten/ausschalten,
            # spielen/abspielen. Und eine echte Verhoerung ist etwa
            # gleich lang.
            steckt_drin = bool(kandidat) and (kandidat in word
                                              or word in kandidat)
            zu_verschieden = (bool(kandidat)
                              and abs(len(kandidat) - len(word)) > 2)
            if kandidat and kandidat != word and not steckt_drin \
                    and not zu_verschieden:
                corrected.append(kandidat)
                changed = True
                continue

        corrected.append(word)

    result = " ".join(corrected)
    if changed:
        print(f"\033[2m  [fix] '{text}' → '{result}'\033[0m", flush=True)
    return result

COMMANDS = {
    "playerctl play": [
        "musik play", "musik starten", "play", "abspielen",
        "wiedergabe starten",
        # Aus dem Sprachtest vom 11.10.2026: alles unten wurde gesagt und
        # traf nichts. "musik ab" ist dabei der wichtigste — die unscharfe
        # Suche hielt es fuer "musik aus" und haette gestoppt statt
        # gestartet. Ein exakter Alias schlaegt die unscharfe Suche.
        "musik ab", "spiel musik", "spiele musik", "spiel mir musik",
        "spiele mir musik", "musik weiter", "weiter spielen",
        "wiedergabe fortsetzen"
    ],
    "playerctl pause": [
        "musik pause", "pause", "musik stoppen",
        "wiedergabe pausieren",
        # "musik anhalten" wurde im Test als Liedtext verworfen.
        "musik anhalten", "wiedergabe anhalten", "musik pausieren",
        "pausieren"
    ],
    # "vor" und "zurueck" stehen hier NICHT allein, obwohl sie
    # ausdruecklich gewuenscht waren. Die Alias-Suche vergleicht mit
    # "alias in text", also als Teilstring: "vor" trifft in "davor",
    # "vorbei", "vormittag", "vorhin", "bevor"; "zurueck" in
    # "zurueckkommen", "zurueckrufen". Genau diese Art kurzer Alias hat
    # am 10.10.2026 ungefragt Programme gestartet (Commit 5c262e7).
    # Darum zwei Woerter — gesagt ist es fast dasselbe, getroffen wird
    # nur, was gemeint ist.
    "playerctl next": [
        "naechster song", "naechstes lied", "naechster titel",
        "skip", "naechster track", "titel vor", "song vor",
        "lied vor", "ein titel vor", "einen vor", "spring vor"
    ],
    "playerctl previous": [
        "vorheriger song", "vorheriges lied", "vorheriger titel",
        "vorheriger track", "titel zurueck", "song zurueck",
        "lied zurueck", "ein titel zurueck", "einen zurueck",
        "spring zurueck", "nochmal von vorne"
    ],
    "playerctl stop": [
        "musik aus", "stopp", "wiedergabe stoppen",
        # Aus dem Sprachtest: so wurde es wirklich gesagt.
        "musik ausschalten", "musik abschalten", "musik beenden",
        "wiedergabe beenden"
    ],
    # Antworten auf die Quellenfrage, und gleichzeitig eigene Befehle.
    # Sie oeffnen nur eine Seite im Browser — es wird nichts abgespielt,
    # bis der Mensch dort drueckt.
    #
    # Die Whisper-Varianten stehen dabei, weil sie im Betrieb so kamen.
    # NICHT dabei: "dieser" fuer Deezer. Das Wort steht in jedem zweiten
    # diktierten Satz; ein Alias darauf waere eine Falle.
    # Nur ueber die Regel _MUSIK_WUNSCH_RE erreichbar, nicht ueber diesen
    # Alias — den sagt niemand. Siehe befehl_finden().
    "__musik_wunsch__": ["musikwunsch"],
    "__musik_spotify__": [
        "spotify", "spotifai", "spotifay", "spotti fei", "spotti fai"
    ],
    "__musik_youtube__": [
        "youtube music", "youtube musik", "youtube", "you tube",
        "jutube", "juhtube", "yutube"
    ],
    "__musik_deezer__": [
        "deezer", "deeser", "diezer", "deazer"
    ],
    "wmctrl -k on || xdotool key super+d": [
        "zeige desktop", "desktop anzeigen", "desktop zeigen",
        "alle fenster minimieren", "fenster minimieren"
    ],
    "pactl set-sink-volume @DEFAULT_SINK@ +10%": [
        "lautstaerke hoch", "lauter", "volume hoch"
    ],
    "pactl set-sink-volume @DEFAULT_SINK@ -10%": [
        "lautstaerke runter", "leiser", "volume runter"
    ],
    "pactl set-sink-volume @DEFAULT_SINK@ 100%": [
        "lautstaerke maximal", "volle lautstaerke",
        # Gesagt wurde "ein lautstaerke wieder 100 prozent" — kein Treffer.
        "lautstaerke 100", "lautstaerke wieder 100", "lautstaerke normal",
        "normale lautstaerke", "lautstaerke zuruecksetzen"
    ],
    # Der Weg zurueck aus Stumm. Den gab es nicht, und das Protokoll vom
    # 11.10.2026 zeigt, wohin das fuehrt: "musik stumm schalten" setzte
    # Mute, danach liefen "lauter" und "lauter machen" ins Leere — die
    # Lautstaerke stieg auf 120 Prozent, zu hoeren war nichts. Gesagt
    # wurde dann "youtube ton einschalten", und das traf keinen Befehl.
    "pactl set-sink-mute @DEFAULT_SINK@ 0": [
        "ton ein", "ton einschalten", "ton an", "ton wieder an",
        "stumm aus", "nicht mehr stumm", "stummschaltung aus",
        "lautsprecher an",
        # So wurde es im Sprachtest wirklich gesagt — und traf nichts.
        "ton wieder einschalten", "wieder laut", "laut machen",
        "stummschaltung aufheben", "stummschalten aufheben",
        "stumm aufheben", "mute aufheben", "entstummen",
        # Keine Formulierung, sondern eine Beschwerde — und als Befehl
        # genau richtig: nachsehen, ob stumm ist, und es aufheben. Stand
        # im Protokoll vom 11.10.2026, als das Geraet auf Mute: yes bei
        # 120 Prozent stand. Hebt die Stummschaltung auf und nennt die
        # Lautstaerke; war nichts stumm, sagt es auch das.
        "ich hoere nix", "ich höre nix", "ich hoere nichts",
        "ich höre nichts", "hoere nichts", "höre nichts",
        "kein ton", "ton fehlt"
    ],
    "pactl set-sink-mute @DEFAULT_SINK@ toggle": [
        # Aus dem Sprachtest vom 11.10.2026: "musik stumm schalten" traf
        # nichts, weil nur das eine Wort "stumm" als Alias stand und
        # "musik" plus "schalten" daneben als fremder Text zaehlten.
        "stumm schalten", "musik stumm", "ton abschalten",
        "stumm machen",
        "stumm", "stummschalten", "ton aus", "mute"
    ],
    "pactl set-source-mute @DEFAULT_SOURCE@ 0": [
        "mikrofon an", "aufnahme starten", "mic an"
    ],
    "pactl set-source-mute @DEFAULT_SOURCE@ 1": [
        "mikrofon aus", "aufnahme stoppen", "mic aus"
    ],
    "systemctl --user restart pipewire pipewire-pulse": [
        "audio neu starten", "audio neu starte",
        "pipewire neu starten", "sound neu starten", "audio reset"
    ],
    "loginctl lock-session": [
        "bildschirm sperren", "sperren", "lock screen"
    ],
    "systemctl poweroff": [
        "herunterfahren", "ausschalten", "shutdown"
    ],
    "systemctl reboot": [
        "neu starten", "neustart", "reboot"
    ],
    "systemctl suspend": [
        "suspend", "ruhezustand", "schlafmodus", "energie sparen", "standby"
    ],
    # ------------------------------------------------------------------
    # SORT-SYSTEM Sprachbefehle (xdotool -> TUXPLAYER Sort-System Fenster)
    # ------------------------------------------------------------------
    "__sort_arge__": [
        "sortsystem arge", "sort arge", "arge beleg",
        "als arge ablegen", "beleg speichern"
    ],
    "__sort_privat__": [
        "sortsystem privat", "sort privat",
        "als privat ablegen", "privat speichern"
    ],
    "__sort_skip__": [
        "sortsystem ueberspringen", "sort ueberspringen",
        "naechstes bild", "bild ueberspringen",
        "weiter naechstes"
    ],
    "__sort_undo__": [
        "sortsystem zurueck", "sort zurueck",
        "rueckgaengig", "letztes zurueck"
    ],
    "__sort_beenden__": [
        "sortsystem beenden", "sort beenden",
        "sortierung beenden", "sort stopp"
    ],
    # ------------------------------------------------------------------
    # Wetter (wttr.in) und Sammel-Schliessen — eigene Handler, kein Popen
    # ------------------------------------------------------------------
    # Prompt 05 Teil 4 (11.11.2026, Heiko: "Wetter einzeln UND Drei-Tage-
    # Vorhersage ist wichtig", "oder morgen und uebermorgen"). Bis 3.9.149
    # antwortete jede Mehrtagesfrage mit dem heutigen Wetter.
    "__wetter_drei_tage__": [
        "wetter drei tage", "wetter 3 tage", "wetter fuer drei tage", "wetter für drei tage",
        "wetter fuer 3 tage", "wetter für 3 tage", "wetter fuer die naechsten drei tage",
        "wetter für die nächsten drei tage", "wetter fuer die naechsten 3 tage",
        "wetter für die nächsten 3 tage", "wetter naechste drei tage", "wetter nächste drei tage",
        "wetter die naechsten drei tage", "wetter die nächsten drei tage",
        "vorhersage drei tage", "vorhersage 3 tage", "wettervorhersage drei tage",
        "wettervorhersage 3 tage", "wettervorhersage fuer die naechsten 3 tage",
        "wettervorhersage für die nächsten 3 tage", "wettervorhersage fuer die naechsten drei tage",
        "wettervorhersage für die nächsten drei tage", "drei tage wetter", "3 tage wetter",
        "wetterforsage 3 tage", "wetterforsage drei tage", "wetter heute morgen und uebermorgen",
        "wetter heute morgen und übermorgen", "dreitagesvorhersage", "drei tages vorhersage",
        # Whisper hoerte "fuer den naechsten drei tage" (23:24): Kern der Frage reicht.
        "naechsten drei tage", "nächsten drei tage", "naechsten 3 tage", "nächsten 3 tage",
    ],
    "__wetter_zwei_tage__": [
        "wetter morgen und uebermorgen", "wetter morgen und übermorgen",
        "wie wird das wetter morgen und uebermorgen", "wie wird das wetter morgen und übermorgen",
        "wetter fuer morgen und uebermorgen", "wetter für morgen und übermorgen",
        "vorhersage morgen und uebermorgen", "vorhersage morgen und übermorgen",
    ],
    "__wetter_wochenende__": [
        "wetter am wochenende", "wetter wochenende",
        "wie wird das wetter am wochenende",
        "wetter am samstag", "wetter am sonntag"
    ],
    "__wetter_uebermorgen__": [
        "wetter uebermorgen", "wetter übermorgen",
        "wie wird das wetter uebermorgen",
        "wie wird das wetter übermorgen",
        "regnet es uebermorgen", "regnet es übermorgen"
    ],
    "__wetter_morgen__": [
        "wetter morgen", "wie wird das wetter morgen",
        "wettervorhersage morgen", "vorhersage morgen",
        "regnet es morgen", "wird es morgen warm"
    ],
    "__wetter_heute__": [
        "wie wird das wetter", "wie ist das wetter", "wetterbericht",
        "wetter", "temperatur draussen", "wie warm ist es",
        "regnet es", "wettervorhersage"
    ],
    "__alle_schliessen__": [
        "alle programme schliessen", "alle programme schließen",
        "alle programme beenden", "alle fenster beenden",
        # Ohne "alle" gesagt landete der Satz im Smart-Schliessen, das
        # dann einen Programmnamen suchte und keinen fand.
        "programme schliessen", "programme schließen",
        "alle fenster schliessen", "alle fenster schließen",
        "alles schliessen", "alles schließen",
        "schliesse alle programme", "schließe alle programme"
    ],
    # ------------------------------------------------------------------
    # In die Zwischenablage kommt Text NUR auf dieses Wort hin.
    #
    # Zweimal lief es anders, und zweimal war es falsch: bis v3.9.18
    # wanderte JEDER erkannte Satz, der kein Befehl war, von selbst ueber
    # wl-copy hinein. Jedes Zwischenablage-Ereignis holt den Klipper von
    # Plasma nach vorne, dazu sprang der Einfuegen-Dialog auf — der
    # Arbeitsablauf war hin. In v3.9.19 wurde stattdessen ungefragt in
    # fremde Fenster getippt, was es nicht besser machte.
    #
    # Jetzt entscheidet der Mensch, und zwar laut: gesagt wird
    # "zwischenablage kopieren", und erst dann wird der zuletzt erkannte
    # Satz abgelegt.
    "__zwischenablage__": [
        "zwischenablage kopieren", "in die zwischenablage",
        "in die zwischenablage kopieren", "text kopieren",
        "text in die zwischenablage", "kopiere den text",
        "kopiere das", "kopieren",
        # Whisper hoert hier oft etwas anderes — aus dem Betrieb
        # bekannte Varianten, damit der Befehl nicht ins Leere laeuft.
        "zwischen ablage kopieren", "zwischenablage",
    ],
    # ------------------------------------------------------------------
    # Kalender: was steht heute an?
    #
    # Die Aliase sind bewusst lang und spezifisch. "kalender" allein
    # stand hier zuerst — und ist genau die Art kurzes Wort, das mitten
    # in einem Diktat trifft. _handler_trifft() prueft zwar, ob der Satz
    # nach Befehl aussieht, aber ein kurzes Wort kommt dort leichter
    # durch als eine ganze Frage.
    "__kalender_heute__": [
        "was steht im kalender", "was steht heute im kalender",
        "welche termine habe ich heute", "welche termine habe ich",
        "welche aufgaben stehen heute an", "welche aufgaben stehen an",
        "meine termine heute", "termine heute", "kalender heute",
        "was steht heute an", "was habe ich heute vor",
        "aufgaben heute",
    ],
    # ------------------------------------------------------------------
    # Wie viele Beitragsentwuerfe warten? Nur die Zahl, nicht die Texte:
    # COMTUX spricht ueber Lautsprecher, und was jemand diktiert hat,
    # muss nicht im Raum vorgelesen werden, nur weil er nach dem Stand
    # fragt. Die Texte stehen in Sozial_Multitux.
    #
    # Das Anlegen eines Entwurfs steht NICHT hier — es braucht freien
    # Text hinter dem Befehl und wird darum in comtux_sozial.py am
    # Satzanfang erkannt, nicht ueber diese Alias-Liste.
    "__sozial_stand__": [
        "wie viele entwuerfe", "wie viele beitraege",
        "entwuerfe zeigen", "beitraege zeigen",
        "stand der entwuerfe", "warten entwuerfe",
        "sozialer stand", "entwuerfe stand",
    ],
    # ------------------------------------------------------------------
    # Fuer Musiker. Das Stimmgeraet laeuft als eigenes Programm
    # (~/scripts/musik/tux_guitar_tuning), die Tonhoehenanalyse rechnet
    # COMTUX selbst.
    "__tuner__": [
        "gitarren tuner", "gitarren tuner starten", "gitarrentuner",
        "stimmgeraet", "stimmgeraet oeffnen", "stimmgeraet starten",
        "gitarre stimmen", "tuner starten", "tuner oeffnen",
        "stimmgeraet anzeigen", "gitarre tunen",
    ],
    "__tonhoehe__": [
        "tonhoehe analysieren", "tonhoehe pruefen", "tonhoehe messen",
        "spektrogramm anzeigen", "spektrogramm", "frequenz analysieren",
        "pegel analysieren", "audio analysieren", "aufnahme analysieren",
    ],
    # Welches Mikrofon hoert gerade? Verlangt am 19.10.2026: "die
    # Mikrofon-Abfrage muss auch noch integriert werden — hey comtux,
    # mit welchem Mikrofon bin ich verbunden, bei mehreren!"
    #
    # Die Frage ist berechtigt und war bisher nur im Fenster zu
    # beantworten: an diesem Rechner haengen vier Soundkarten, und
    # welche davon COMTUX gerade hoert, hat an einem Tag dreimal
    # gewechselt. Wer die Hand nicht an der Maus hat, soll fragen
    # koennen.
    # Prompt 05 Teil 5 (11.11.2026): "wechsel auf papalook", "nimm das SM7dB".
    "__mikrofon_wechseln__": [
        "wechsel auf", "wechsle auf", "wechsel zum", "wechsle zum", "wechsel zu",
        "mikrofon wechseln auf", "mikrofon wechsel auf", "mikrofon umschalten auf",
        "schalte um auf", "nimm das mikrofon", "nimm das mikro", "hoere auf",
        "höre auf", "benutze das mikrofon", "benutze das mikro", "mikrofon wechseln",
    ],
    "__mikrofon_welches__": [
        "mit welchem mikrofon bin ich verbunden",
        "welches mikrofon ist aktiv", "welches mikrofon hoerst du",
        "welches mikrofon benutzt du", "welches mikrofon",
        "mikrofon status", "welche mikrofone gibt es",
        "auf welchem mikrofon hoerst du", "wo hoerst du zu",
        "hoerst du mich ueber welches mikrofon",
        # So gefragt am 19.10.2026: "wenn ich sage welches Mikro
        # angeschlossen ist, dann muss COMTUX antworten."
        "welches mikro ist angeschlossen",
        "welches mikrofon ist angeschlossen",
        "welches mikro", "welches mikro hoerst du",
        "welches mikro benutzt du", "mikro status",
        # Heikos Test 11.11.2026, 23:20: viermal "welches mikrofon hoerst du
        # gerade ab" und "welches mikrofon spricht gerade mit dir" -> nicht
        # verstanden ("gerade", "ab" galten als fremde Woerter).
        "welches mikrofon hoerst du gerade ab", "welches mikrofon hörst du gerade ab",
        "welches mikrofon spricht gerade mit dir", "welches mikrofon sprich gerade mit dir",
        "welches mikrofon spricht", "welches mikrofon nimmst du",
        "mit welchem mikrofon sprichst du", "mit welchem mikrofon hoerst du",
        "ueber welches mikrofon hoerst du", "über welches mikrofon hörst du",
    ],
    # ------------------------------------------------------------------
    # Systemaktualisierung. Die Liste ist absichtlich breit: wer sein
    # System aktualisieren will, sagt das auf ein Dutzend Arten, und
    # Whisper setzt die Wortgrenzen ohnehin frei ("system update" so oft
    # wie "systemupdate"). Lieber eine Zeile mehr hier als ein Befehl,
    # der nicht trifft.
    "__systemupdate__": [
        "systemupdate", "systemupdate starten", "system update",
        "system update starten", "systemaktualisierung",
        "system aktualisieren", "systemupdate oeffnen",
        "updates pruefen", "update pruefen", "pakete pruefen",
        "paket pruefen", "nach updates suchen", "updates suchen",
        "gibt es updates", "aktualisierungen pruefen",
        "aktualisierungen suchen", "paketverwaltung",
        "software aktualisieren", "rechner aktualisieren",
    ],
    # ------------------------------------------------------------------
    "__help__": [
        "hilfe", "was kannst du", "befehle zeigen",
        "kommandos", "hilfe zeigen"
    ],
    "__quit__": [
        "beenden", "tschuess", "auf wiedersehen",
        "programm beenden", "comtux beenden",
        # Hauptauftrag 5/8 (12.11.2026): kurze Formen fuer undeutliche Aussprache.
        # Kurz ist leichter (Cardiff 2024, Dysarthrie-Studie). Nur Formen, die
        # ohne "comtux" eindeutig COMTUX meinen oder es ausdruecklich nennen.
        "comtux aus", "comtux ende", "comtux schluss", "comtux stopp", "comtux tschuess",
        "comtux feierabend", "comtux gute nacht", "comtux bis spaeter", "comtux bis dann",
        "mach schluss", "feierabend", "schluss fuer heute", "bis dann", "bis spaeter",
        "gute nacht", "tschau", "ciao", "ade", "wiedersehen", "auf wiederhoeren",
        "beende dich", "beende comtux", "comtux beende dich", "sprachsteuerung beenden",
        "sprachsteuerung aus", "assistent beenden", "assistent aus",
        # Verhoerer von Whisper (Heikos Logs 11./12.11.: 'beenden' kommt sauber,
        # 'tschuess' nicht immer)
        "tschuss", "tschues", "tschüss", "tschuess comtux", "wieder sehen", "aufwiedersehen",
    ],
}

HELP_CATEGORIES = {
    "Multimedia & Musik":       ["bitwig", "vlc", "obs", "kdenlive", "musik play", "musik pause", "naechster song"],
    "Internet & Kommunikation": ["firefox", "neues fenster", "thunderbird",
                                  "whatsapp", "whatsapp web", "threema",
                                  "telegram", "element", "discord", "zoom"],
    "Buero & Produktivitaet":   ["writer", "calc", "impress", "keepass", "gimp", "inkscape", "code"],
    "System & Verwaltung":      ["systemupdate starten", "pakete pruefen",
                                  "dateimanager", "terminal", "screenshot", "lautstaerke hoch",
                                  "lautstaerke runter", "stumm", "mikrofon an",
                                  "audio neu starten", "suspend",
                                  "alle programme schliessen",
                                  "bildschirm sperren", "herunterfahren", "neu starten"],
    "Text & Zwischenablage":    ["zwischenablage kopieren"],
    "Soziale Medien":           ["sozial multitux",
                                  "poste auf mastodon <text>",
                                  "entwurf fuer instagram <text>",
                                  "wie viele entwuerfe"],
    "Musik & Analyse":          ["gitarren tuner starten",
                                  "stimmgeraet oeffnen",
                                  "tonhoehe analysieren",
                                  "spektrogramm anzeigen",
                                  "bitwig studio starten"],
    "Kalender":                 ["was steht im kalender",
                                  "welche termine habe ich heute",
                                  "welche aufgaben stehen heute an"],
    "Information":              ["wie wird das wetter", "wetter morgen",
                                  "wetter uebermorgen", "wetter am wochenende",
                                  "wie spaet ist es"],
}

last_command_time = 0
_last_cmd_per_app: dict = {}   # cmd_exec → timestamp (verhindert Doppelstart)

# Der zuletzt erkannte Satz, der KEIN Befehl war — das, was "zwischenablage
# kopieren" ablegt. Nur im Speicher, nichts auf Platte: er steht ohnehin
# schon im Verlauf, und ein zweiter Ablageort waere eine zweite Stelle,
# an der gesprochener Text liegen bleibt.
LETZTER_TEXT: str = ""


def letzten_text_merken(text: str) -> None:
    """Haelt den zuletzt erkannten Satz fuer den Kopier-Befehl fest."""
    global LETZTER_TEXT
    LETZTER_TEXT = str(text or "").strip()


def zwischenablage_befehl(gui=None) -> bool:
    """Legt den zuletzt erkannten Satz in die Zwischenablage.

    Der einzige Weg, auf dem Text von COMTUX dorthin gelangt. Dass
    danach der Klipper von Plasma nach vorne kommt, ist dann gewollt —
    es war ein ausdruecklicher Befehl.
    """
    if not LETZTER_TEXT:
        speak("Ich habe keinen Text zum Kopieren.")
        if gui:
            gui_spaeter(gui, gui.set_status, "Kein Text", "#ff9900")
        return True
    if in_zwischenablage(LETZTER_TEXT):
        # print(f"{G}  In der Zwischenablage: '{LETZTER_TEXT[:60]}'{RST}",   # bis 3.9.136
        print(f"{G}  In der Zwischenablage: '{LETZTER_TEXT}'{RST}",
              flush=True)
        speak("Text ist in der Zwischenablage.")
        if gui:
            gui_spaeter(gui, gui.set_status, "Kopiert", "#ffff00")
            gui_spaeter(gui, gui.add_log,
                        # f"Kopiert: {LETZTER_TEXT[:100]}")   # bis 3.9.136
                        f"Kopiert: {LETZTER_TEXT}")
    else:
        speak("Das Kopieren hat nicht geklappt.")
        if gui:
            gui_spaeter(gui, gui.set_status, "Nicht kopiert", "#ff9900")
    return True

# Gefährliche Befehle: erfordern doppelte Bestätigung (zweimal sagen innerhalb 15s)
DANGEROUS_CMDS = {"systemctl reboot", "systemctl poweroff", "systemctl suspend",
                  "__alle_schliessen__"}

# Whisper zerlegt "Programme" zuverlaessig unzuverlaessig. Aus dem Betrieb:
# "alle prograbe schliessen", "alle pro krabbe", "alle pro kabel",
# "alle pro grau beschliessen". Dagegen hilft keine Alias-Liste, nur ein
# Muster: "alle" plus kurz danach ein Wort, das mit schlie/beend anfaengt.
# Ein Musikwunsch mit Stilrichtung. Aus dem Protokoll vom 11.10.2026:
#     'spiel mir chill-out-musik.'  -> Kein Befehl, nur angezeigt
# Eine Stilrichtung kann COMTUX nicht auswaehlen — es spielt die eigenen
# Dateien oder einen offenen Player. Den Wunsch zu ignorieren ist aber
# falscher als ihn halb zu erfuellen: gespielt wird Musik, und gesagt
# wird, dass die Stilrichtung nicht geht.
#
# Hoechstens sechs Woerter: ein Befehl ist kurz. Sonst traefe die Regel
# auch "mach dir keine sorgen, die musik war gut".
_MUSIK_WUNSCH_RE = re.compile(
    r"^(spiel|spiele|leg|lege|mach)\b.{0,40}\bmusik", re.IGNORECASE)
_MUSIK_WUNSCH_MAX_WORTE = 6

_ALLE_ZU_RE = re.compile(r"\balle\b.{0,22}?(schlie|beend)", re.IGNORECASE)

# Wie lange die Bestaetigung eines gefaehrlichen Befehls gueltig bleibt.
#
# Waren 15 Sekunden — zu kurz, und zwar strukturell: zwischen der ersten
# und der zweiten Nennung liegt die gesprochene Warnung (~5s), die
# naechste Aufnahme und deren Erkennung. Im Betrieb gemessen 9 bis 17
# Sekunden fuer das Fenster allein. Die Bestaetigung kam darum regelmaessig
# zu spaet und COMTUX fragte endlos nach, statt zu handeln.
DANGEROUS_CONFIRM_WINDOW = 45

# Wie lange nach einem Strg+C ein zweites als Bestaetigung gilt.
STRG_C_FENSTER_S = 5
_strg_c_zuletzt = 0.0
_pending_dangerous: dict = {}  # cmd_exec → timestamp der ersten Nennung

# Bis wann COMTUX OHNE Weckwort weiter zuhoert, weil er gerade selbst
# eine Frage gestellt hat.
#
# Anlass (16.10.2026, Protokoll 00:25). COMTUX fragte nach, und die
# Antwort kam nicht an:
#
#     Ausgabe: Achtung! suspend erkannt. Bitte nochmal sagen zur
#              Bestaetigung.
#     Befehl (aktiv): 'pc schlafmodus'
#     App-Cooldown: Warte noch 1s (suspend)
#     ...
#     [scan] 'pc in den schlafmodus.'          <- Weckwort-Fenster zu
#
# Zweimal gescheitert, aus zwei verschiedenen Gruenden: erst an der
# Sperre, die der Befehl selbst gesetzt hatte, dann daran, dass das
# 45-Sekunden-Fenster inzwischen abgelaufen war und wieder "hey
# comtux" verlangt wurde. Wer gerade gefragt worden ist, muss
# antworten koennen, ohne sich erst wieder anzumelden — sonst ist die
# Rueckfrage keine Rueckfrage, sondern eine Pruefung.
#
# Das Fenster ist kurz (bestaetigung_direkt_s, Standard 10 s): es
# oeffnet das Mikrofon ohne Weckwort, und das soll es nur so lange
# tun, wie die Antwort wirklich zu erwarten ist.
BESTAETIGUNG_BIS = 0.0


def bestaetigung_offen() -> bool:
    """Wartet COMTUX gerade auf eine Antwort auf seine eigene Frage?"""
    return time.time() < BESTAETIGUNG_BIS


def bestaetigung_anfordern(sekunden: float = 0.0) -> None:
    """Oeffnet das direkte Zuhoeren fuer die Dauer der Rueckfrage.

    Ohne Angabe gilt bestaetigung_direkt_s — das ist der Fall des
    gefaehrlichen Befehls. Die Leerlauf-Rueckfrage gibt ihre eigene,
    laengere Frist mit: dort wartet COMTUX eine Minute auf ein
    Lebenszeichen, nicht zehn Sekunden.
    """
    global BESTAETIGUNG_BIS
    BESTAETIGUNG_BIS = time.time() + float(
        sekunden or CONFIG.get("bestaetigung_direkt_s", 10))


def bestaetigung_schliessen() -> None:
    """Beendet das direkte Zuhoeren — die Frage ist beantwortet."""
    global BESTAETIGUNG_BIS
    BESTAETIGUNG_BIS = 0.0

def _breite(text: str) -> int:
    """Wie breit ist der Text auf dem Bildschirm — in Spalten.

    Nicht len(): ein Zeichen ist nicht immer eine Spalte. Ostasiatische
    Zeichen und viele Emoji belegen zwei, kombinierende Akzente keine.
    Fuer "COMTUX — Sprachassistent" macht es keinen Unterschied, fuer
    ein spaeter eingefuegtes Symbol schon — und dann steht der Rahmen
    wieder schief.
    """
    from unicodedata import combining, east_asian_width
    spalten = 0
    for z in str(text):
        if combining(z):
            continue
        spalten += 2 if east_asian_width(z) in ("W", "F") else 1
    return spalten


# Rahmenstile. "doppelt" ist der Stil des Willkommensgrusses: zwei
# senkrechte Striche je Seite, und oben wie unten an BEIDEN Enden
# dasselbe Eckenpaar. So von Heiko gesetzt, nicht aus Versehen.
KASTEN_STILE = {
    "einfach": ("\u250c", "\u2510", "\u2502", "\u2502",
                "\u2514", "\u2518"),
    "doppelt": ("\u250c\u2510", "\u250c\u2510",
                "\u2502\u2502", "\u2502\u2502",
                "\u2514\u2518", "\u2514\u2518"),
}


def kasten(zeilen, farbe: str = "", einzug: str = "  ",
           stil: str = "einfach") -> None:
    """Zeichnet einen Rahmen, der wirklich ein Rechteck ist.

    Der Anlass, im Betrieb gemeldet: beim Start stand da

        ┌─────────────────────────────────┐
        │  COMTUX — Sprachassistent       │
        │  Besuche tuxhs.de fuer Updates             │
        └─────────────────────────────────┘

    Die Rahmen waren von Hand gesetzt, mit abgezaehlten Leerzeichen.
    Die Zeile mit "Updates" war 46 Spalten breit, der Rahmen 35 — elf
    zu viel, und das an zwei Stellen gleich. Abgezaehlte Leerzeichen
    gehen genau so lange gut, bis jemand ein Wort aendert.

    Jetzt wird gerechnet: die Breite ergibt sich aus der laengsten
    Zeile, und gefuellt wird nach Bildschirmspalten.
    """
    farbe = farbe or ""
    ende = RST if farbe else ""
    ol, orr, sl, sr, ul, ur = KASTEN_STILE.get(stil,
                                               KASTEN_STILE["einfach"])
    innen = max(_breite(z) for z in zeilen) + 4      # 2 links, 2 rechts
    strich = "\u2500" * innen
    print(f"{farbe}{einzug}{ol}{strich}{orr}{ende}")
    for z in zeilen:
        fuell = " " * (innen - _breite(z) - 2)
        print(f"{farbe}{einzug}{sl}  {z}{fuell}{sr}{ende}")
    print(f"{farbe}{einzug}{ul}{strich}{ur}{ende}")


# ==============================================================================
# Willkommensgruss beim Start
# ==============================================================================
# Der Text ist von Heiko. Er stand zuerst im Docstring von kasten() —
# also in der Dokumentation der Funktion, nicht in ihrer Ausgabe — und
# wurde darum nie gedruckt. Geprueft: "WINDOOF" kam in der Startausgabe
# null Mal vor.
#
# Zwei Fassungen, und das ist der Punkt: die lange braucht 91 Spalten,
# ein Standard-Terminal hat 80. Dort wuerde sie umgebrochen, der Rahmen
# zerreisst — und sieht genau so aus wie der Fehler, den kasten() gerade
# behoben hat. Darum wird gemessen, was Platz hat.
#
# Die Zeilen tragen ihre Einrueckung selbst: Ueberschrift und Fusszeile
# sind von Hand mittig gesetzt. kasten() fuellt nur rechts auf, es
# zentriert nichts — wo etwas steht, ist eine Gestaltungsfrage und
# gehoert zum Text, nicht in die Zeichenfunktion.

def _ueberschrift_mittig(zeilen: list) -> list:
    """Setzt erste und letzte Zeile mittig ueber die breiteste Zeile.

    Vorher waren die Leerzeichen von Hand abgezaehlt. Das haelt genau
    so lange, bis jemand den Text aendert: am 13.10.2026 wurde die
    Ueberschrift kuerzer, und sie stand danach sichtbar zu weit links.
    kasten() selbst zentriert bewusst nichts — es fuellt nur rechts
    auf. Also wird hier gerechnet, einmal beim Laden.
    """
    breite = max(len(z) for z in zeilen)
    aus = list(zeilen)
    for i in (0, len(aus) - 1):
        text = aus[i].strip()
        if text:
            aus[i] = " " * max(0, (breite - len(text)) // 2) + text
    return aus


# "Mac- und Windows-Welt" stand hier bis zum 13.10.2026 und ist an dem
# Tag bewusst entfallen. COMTUX laeuft dort NICHT: es braucht xdotool,
# KWin, PipeWire beziehungsweise ALSA und playerctl. Solange die
# Adresse comtux.app im selben Kasten steht, ist so ein Satz keine
# Begruessung mehr, sondern eine Zusage — und eine, die das Programm
# nicht halten kann. "Laeuft ohne Internet" ueberzeugt ohnehin mehr als
# eine Liste von Systemen.
WILLKOMMEN_BREIT = _ueberschrift_mittig([
    "Hallo Welt!",
    "",
    "   Ich bin COMTUX \u2013 dein Sprachassistent fuer Linux.",
    "",
    "Du sprichst einfach in das Mikrofon deiner Webcam",
    "oder deines Audiointerfaces, um das jeweilige Programm zu starten",
    "sowie Wetter- und Kalenderabfragen auf deinem Rechner, Handy oder "
    "Tablet durchzuf\u00fchren.",
    "Ich erledige den Rest \u2013 alles lokal, ohne Cloud, DSGVO-konform!",
    "",
    "Besuche comtux.app fuer Updates",
])

# Dieselbe Aussage, auf ein 80-Spalten-Fenster umbrochen. Von Hand und
# nicht mit textwrap: der Satz soll an einer sinnvollen Stelle enden,
# und wo die liegt, weiss keine Bibliothek. Die Einrueckung der
# Ueberschrift ist mitgezogen, damit sie auch hier mittig sitzt.
WILLKOMMEN_SCHMAL = _ueberschrift_mittig([
    "Hallo Welt!",
    "",
    "   Ich bin COMTUX \u2013 dein Sprachassistent",
    "   fuer Linux.",
    "",
    "Du sprichst einfach in das Mikrofon deiner Webcam",
    "oder deines Audiointerfaces, um das jeweilige",
    "Programm zu starten sowie Wetter- und",
    "Kalenderabfragen auf deinem Rechner, Handy oder",
    "Tablet durchzuf\u00fchren.",
    "Ich erledige den Rest \u2013 alles lokal, ohne Cloud,",
    "DSGVO-konform!",
    "",
    "Besuche comtux.app fuer Updates",
])


def willkommen_zeigen(farbe: str = "") -> None:
    """Druckt den Willkommensgruss in der Fassung, die ins Fenster passt.

    Gemessen wird die echte Terminalbreite. Laeuft COMTUX ohne Terminal
    (als systemd-Dienst etwa), liefert get_terminal_size() den
    Ersatzwert 80 — dann die schmale Fassung, und das ist richtig: in
    einem Protokoll ist eine umgebrochene Zeichnung noch unleserlicher
    als auf dem Bildschirm.
    """
    from shutil import get_terminal_size
    spalten = get_terminal_size((80, 24)).columns
    # +4 Polster, +4 fuer die zwei doppelten Raender, +2 Einzug.
    noetig = max(_breite(z) for z in WILLKOMMEN_BREIT) + 10
    zeilen = WILLKOMMEN_BREIT if spalten >= noetig else WILLKOMMEN_SCHMAL
    kasten(zeilen, farbe, stil="doppelt")


def print_banner(version):
    now = datetime.now()
    print(f"{W}{'=' * 93}{RST}")
    print()
    print(f"  {C}  ██████╗ ██████╗ ███╗   ███╗████████╗██╗   ██╗██╗  ██╗  {RST}")
    print(f"  {C} ██╔════╝██╔═══██╗████╗ ████║╚══██╔══╝██║   ██║╚██╗██╔╝  {RST}")
    print(f"  {C} ██║     ██║   ██║██╔████╔██║   ██║   ██║   ██║ ╚███╔╝   {RST}")
    print(f"  {C} ██║     ██║   ██║██║╚██╔╝██║   ██║   ██║   ██║ ██╔██╗   {RST}")
    print(f"  {C} ╚██████╗╚██████╔╝██║ ╚═╝ ██║   ██║   ╚██████╔╝██╔╝ ██╗  {RST}")
    print(f"  {C}  ╚═════╝ ╚═════╝ ╚═╝     ╚═╝   ╚═╝    ╚═════╝ ╚═╝  ╚═╝  {RST}")
    print()
    print(f"  {W}  Autor   : Heiko Schaefer (TUXPLAYER)  |  Version: {version}{RST}")
    print(f"  {W}  Datum   : {now.strftime('%Y-%m-%d')}  |  Zeit: {now.strftime('%H:%M:%S')}{RST}")
    print(f"  {W}  Lizenz  : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER){RST}")
    # Hier stand "Kostengüstiger ab GdB 30 — contact@tuxhs.de". Die
    # Preisfrage gehoert in die Lizenz, nicht in jede Startmeldung — und
    # was an dieser Stelle wirklich hilft, ist eine Adresse fuer
    # Fehlermeldungen. Die Konditionen stehen weiter in README.md und
    # LICENSE.
    print(f"  {W}  Melden  : Probleme und Bugs unter contact@tuxhs.de{RST}")
    print()
    print(f"{W}{'=' * 93}{RST}\n")

# Dauerhaftes Protokoll der Programmlaeufe. Steht ausdruecklich NICHT in
# der alten history.log (die schreibt seit Maerz 2026 niemand mehr) und
# nicht in der SQLite-Datenbank: eine einfache Textdatei laesst sich mit
# "tail" lesen, auch wenn COMTUX gar nicht startet.
START_LOG = os.path.expanduser("~/.local/share/comtux/comtux-start.log")

# Die Version dieses Laufs. Wird beim Start gesetzt und beim Beenden
# gebraucht. Nicht erneut aus dem Header lesen: get_and_update_version()
# erhoeht die Patchnummer und wuerde sie beim Beenden hochzaehlen.
_LAUFENDE_VERSION = "?"


def start_protokollieren(version: str, was: str = "START",
                         zusatz: str = "") -> None:
    """Schreibt eine Zeile mit Datum und Uhrzeit in das Startprotokoll.

    Damit laesst sich nachlesen, wann COMTUX lief, mit welcher Version und
    unter welcher Prozessnummer — ohne die Konsole offen gehabt zu haben.
    Fehler werden geschluckt: am Protokoll darf der Start nicht haengen.
    """
    global _LAUFENDE_VERSION
    if was == "START":
        _LAUFENDE_VERSION = version
    try:
        os.makedirs(os.path.dirname(START_LOG), exist_ok=True)
        jetzt = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        zeile = f"[{jetzt}] {was:<5} COMTUX {version}  PID {os.getpid()}"
        if zusatz:
            zeile += f"  |  {zusatz}"
        with open(START_LOG, "a", encoding="utf-8") as f:
            f.write(zeile + "\n")
        if was == "START":
            print(f"{DIM}  Protokoll: {START_LOG}{RST}", flush=True)
    except Exception as e:
        print(f"{Y}  Startprotokoll nicht geschrieben ({e}){RST}", flush=True)


def print_help():
    print(f"\n{W}  Verfuegbare Befehle:{RST}")
    print("  " + "-" * 50)
    for category, keys in HELP_CATEGORIES.items():
        print(f"\n  {Y}  {category}:{RST}")
        for k in keys:
            print(f"  {C}    {k}{RST}")
    print()

_ABSPIELER_CACHE = None

# Waehrend _wav_abspielen() ein Programm laufen laesst, soll audio_loop()
# das Mikrofon NICHT offen halten — sonst nimmt es die eigene Ausgabe
# akustisch wieder auf. Das war bisher nur fuer die Begruessung geloest
# (comtux_loslegen(): "steht das Mikrofon schon offen, waehrend COMTUX
# spricht, hoert es sich selbst" — 13.10.2026 wurde so aus "Dein" das
# Wort "dateien"). Dieses Flag gilt jetzt fuer JEDE Wiedergabe, nicht
# nur die erste.
TTS_AKTIV = Event()


def _abspieler():
    """Welches Abspielprogramm liegt auf diesem Rechner?

    Reihenfolge mit Absicht: pw-play und paplay reden mit PipeWire bzw.
    PulseAudio und werden dort dazugemischt. aplay geht dagegen direkt
    auf das ALSA-Standardgeraet — und das ist belegt, sobald ein
    Audio-Interface exklusiv benutzt wird. Genau daran ist die
    Verabschiedung still geblieben, obwohl piper sauber lief: der Ton
    wurde erzeugt und hatte dann keinen Weg nach draussen.
    """
    global _ABSPIELER_CACHE
    if _ABSPIELER_CACHE is None:
        from shutil import which
        gewuenscht = str(CONFIG.get("audio_player", "auto")).strip()
        if gewuenscht and gewuenscht != "auto" and which(gewuenscht):
            _ABSPIELER_CACHE = gewuenscht
            return _ABSPIELER_CACHE
        # aplay zuerst: ueber diesen Weg war die Sprachausgabe hier
        # nachweislich zu hoeren. pw-play und paplay bleiben als
        # Rueckfallebene, falls aplay das Geraet nicht bekommt.
        for name in ("aplay", "pw-play", "paplay"):
            if which(name):
                _ABSPIELER_CACHE = name
                break
        else:
            _ABSPIELER_CACHE = ""
    return _ABSPIELER_CACHE


def _wav_dauer(pfad: str) -> float:
    """Laenge der WAV-Datei in Sekunden, 0.0 wenn nicht lesbar."""
    try:
        import wave
        with wave.open(pfad, "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 0.0


def _wav_abspielen(pfad: str, timeout: int = 0) -> bool:
    """Spielt eine WAV-Datei ab. True, wenn es geklappt hat.

    Schlaegt das bevorzugte Programm fehl, werden die anderen
    probiert — ein stummes COMTUX ist schlimmer als ein zweiter
    Versuch. Die Zeile am Ende sagt, welches Programm gespielt hat
    und wie lange; ohne diese Angabe laesst sich "ich hoere nichts"
    nicht auseinanderhalten von "es wurde nichts abgespielt".
    """
    from shutil import which
    # Der Timeout muss zur Laenge passen, nicht umgekehrt. Mit festen
    # 20 Sekunden wurde jede laengere Antwort mitten im Satz gekillt:
    # gemessen am 10.10.2026 ergeben 219 Zeichen schon 11.9 s Audio,
    # eine Ollama-Antwort von 350 Zeichen liegt also jenseits der Grenze.
    # Deshalb Soll-Laenge plus Reserve fuer Geraete-Anlauf und Puffer.
    dauer = _wav_dauer(pfad)
    if timeout <= 0:
        timeout = int(dauer + 15) if dauer > 0 else 20
    reihenfolge = [_abspieler()] + [p for p in ("aplay", "pw-play", "paplay")
                                    if which(p) and p != _abspieler()]
    # TTS_AKTIV: garantiert im finally wieder frei, auch wenn ein
    # Abspielversuch eine Ausnahme wirft. audio_loop() schliesst das
    # Mikrofon, solange das Flag steht, und oeffnet es danach neu.
    TTS_AKTIV.set()
    try:
        for prog in [p for p in reihenfolge if p]:
            if _wav_versuch(prog, pfad, timeout, dauer):
                return True
        return False
    finally:
        TTS_AKTIV.clear()


def _stille_bytes(rahmen: int, sampwidth: int, nchannels: int,
                  weckton: bool) -> bytes:
    """Puffer-Samples: echte Stille, oder Stille mit Weckton.

    Reine Nullen sind digitale Stille — und genau daran ist der Vorlauf
    gescheitert. Gemessen am 10.10.2026 stehen alle Ausgabeknoten auf
    SUSPENDED (`pactl list short sinks`), und PipeWire weckt ein
    suspendiertes Geraet an einem Knoten, der nur Nullen schreibt, nicht
    zuverlaessig auf: es liegt kein Signal an, auf das der DAC anspringen
    koennte. Der Puffer lag also korrekt in der Datei (1200 ms, RMS 0
    nachgemessen) und half trotzdem nicht.

    Der Weckton ist ein Rechteck von +/-2 LSB, also rund -84 dBFS. Das
    ist ein echtes Signal, an dem die Karte aufwacht, und liegt etwa 70 dB
    unter Sprache — unhoerbar, auch ueber Kopfhoerer. Wichtig fuer
    COMTUX: blinde Nutzer bedienen den Rechner allein ueber diese
    Ausgabe, da darf kein Wort fehlen, und ein Nebengeraeusch waere
    genauso wenig hinnehmbar.

    Nur fuer 16 Bit; bei anderer Breite bleibt es bei Nullen, denn dann
    waere die Amplitude geraten.
    """
    breite = sampwidth * nchannels
    if not weckton or sampwidth != 2:
        return b"\x00" * (rahmen * breite)
    # Ein Rahmen "+2" und ein Rahmen "-2" im Wechsel: Gleichanteil null,
    # also kein Knacken beim Ein- und Ausschalten.
    hoch = (2).to_bytes(2, "little", signed=True) * nchannels
    tief = (-2).to_bytes(2, "little", signed=True) * nchannels
    paar = hoch + tief
    daten = paar * (rahmen // 2)
    if rahmen % 2:
        daten += hoch
    return daten


# Beim ERSTEN Satz nach dem Start ist das Ausgabegeraet am kaeltesten:
# PipeWire hat es suspendiert, und das Aufwecken dauert. Am 13.10.2026
# gemeldet — Thomas sagte "...n bei COMTUX" statt "Willkommen bei
# COMTUX". Nachgerechnet am Protokoll: "[Ton: aplay, 8.1s von 7.8s]",
# der Satz dauert rund 6.3 s, Vor- und Nachlauf 1.5 s. Der Vorlauf war
# also DA — das Geraet hat trotzdem rund zwei Sekunden verschluckt.
#
# Darum bekommt nur der erste Satz einen laengeren Vorlauf. Jede
# weitere Ausgabe behaelt den kurzen: dort ist das Geraet wach, und ein
# langer Vorlauf waere nur Wartezeit vor jeder Antwort.
_ERSTE_AUSGABE = True
VORLAUF_KALT_MS = 2500


def tts_geraet_wecken() -> None:
    """Kurze Pause, bevor zum ERSTEN Mal gesprochen wird.

    Direkt nach dem Start sind Whisper-Modell, GUI und Tray gerade
    fertig geworden, und PipeWire hat das Ausgabegeraet noch
    suspendiert. Eine halbe Sekunde reicht, damit es wirklich bereit
    ist — sonst verschluckt es den Anfang.

    Das ist die zweite Haelfte der Massnahme; die erste ist der
    laengere Vorlauf im ersten Satz, siehe _vorlauf_ms(). Beides
    zusammen, weil keines allein gereicht hat: mit 1.2 s Vorlauf fehlte
    am 13.10.2026 immer noch "Willkomme" am Satzanfang.
    """
    time.sleep(0.5)



# Der Begruessungssatz. Stand bis V3.9.83 zweimal im Quelltext — einmal
# im GUI-Pfad, einmal (anders) im Headless-Pfad. 4.0 hatte ihn gar
# nicht: es importiert diese Datei, und __main__ laeuft dabei nie.
STARTANSAGE_TEXT = ("Willkommen bei COMTUX. "
                    "Dein Sprachassistent fuer Linux. "
                    "Sage einen Befehl. Ich erledige den Rest.")


# Was COMTUX bis V3.9.135 sagte, wenn alles geladen war. Von Heiko am
# 24.10.2026 vorgegeben und am 07.11.2026 wieder gestrichen — der
# Aufruf in comtux_loslegen() ist auskommentiert, die Konstante bleibt.
BEREIT_TEXT = "Bereit. Ich hoere."

_BEGRUESSUNG_FADEN = [None]


def begruessung_vergessen() -> None:
    """Setzt den Begruessungsfaden zurueck. Fuer Tests und zweiten Start."""
    _BEGRUESSUNG_FADEN[0] = None


def begruessung_starten(gui=None):
    """Sagt die Begruessung NEBENHER und kehrt sofort zurueck.

    WARUM (24.10.2026, gemessen): "Start 09:28:10 → Begruessung
    09:28:20 → hoert zu 09:28:33 = 23 s." Die Begruessung war Schritt
    21 von 22 — sie kam, wenn alles fertig war. Gewuenscht ist das
    Umgekehrte: erst sprechen, waehrenddessen laden.

    Der Faden ist ausdruecklich KEIN Daemon. Genau daran ist am selben
    Tag die Verabschiedung gescheitert: ein Daemon stirbt mit dem
    Prozess, und der Satz brach mitten drin ab.

    Laeuft schon eine, wird keine zweite gestartet.
    """
    faden = _BEGRUESSUNG_FADEN[0]
    if faden is not None:
        return faden
    faden = Thread(target=startansage_sagen, kwargs={"gui": gui},
                   name="begruessung")
    _BEGRUESSUNG_FADEN[0] = faden
    faden.start()
    return faden


def begruessung_abwarten(grenze: float = 30.0) -> bool:
    """Wartet, bis die Begruessung zu Ende ist. True = fertig.

    WESHALB gewartet werden MUSS: danach oeffnet das Mikrofon. Steht es
    schon offen, waehrend COMTUX spricht, hoert es sich selbst — am
    13.10.2026 wurde aus "Dein" das Wort "dateien", und der
    Dateimanager ging auf.

    Wurde keine gestartet (startansage: false), ist sofort fertig.
    """
    faden = _BEGRUESSUNG_FADEN[0]
    if faden is None:
        return True
    faden.join(timeout=grenze)
    if faden.is_alive():
        print(f"{Y}  Die Begruessung braucht laenger als {grenze:.0f}s — "
              f"ich hoere trotzdem zu.{RST}", flush=True)
        return False
    return True


def startansage_sagen(text: str = "", gui=None) -> bool:
    """Weckt das Ausgabegeraet und sagt die Begruessung. SYNCHRON.

    WARUM synchron und VOR dem Loop: steht das Mikrofon schon offen,
    waehrend COMTUX spricht, hoert es sich selbst. Am 13.10.2026 wurde
    aus dem Wort "Dein" das Wort "dateien" — und der Dateimanager ging
    auf. Erst sprechen, dann hoeren.

    WESHALB hier und nicht im Loop: es ist eine Zustandsmeldung ueber
    COMTUX selbst, kein Antwortsatz. ansage() entscheidet darum auch,
    ob ueberhaupt gesprochen wird — laeuft Musik oder ein Video,
    schweigt sie und die Ampel im Systemtray sagt es stattdessen.

    WIE abschaltbar: config.json → "startansage": false. Dann bleibt
    nur die Pause weg und COMTUX startet stumm. Der Standard ist true,
    damit 3.9 sich nicht veraendert.

    Gibt True zurueck, wenn gesprochen wurde.
    """
    if not APPCONFIG.get("startansage", True):
        return False
    tts_geraet_wecken()
    return bool(ansage(text or STARTANSAGE_TEXT, gui))



def audio_wunsch_setzen() -> str:
    """Traegt das gewaehlte Mikrofon in die Umgebung ein — VOR der Suche.

    WARUM es diese Funktion gibt: detect_input_device() liest den Wunsch
    NICHT aus APPCONFIG, sondern aus den Umgebungsvariablen
    COMTUX_AUDIO_NAME und COMTUX_AUDIO_DEVICE (siehe dort, erste
    Zeilen). Wer die Suche aufruft, ohne sie gesetzt zu haben, bekommt
    die STANDARDQUELLE — und merkt es nur daran, dass nichts ankommt.

    WESHALB belegt: am 19.10.2026 um 13:05 startete 4.0 den Loop, und
    im Protokoll stand

        Mikrofon: [18] pipewire (PipeWire auto-detect)
        Aufnahmeweg: sounddevice (pipewire)
        [Raum: Grundpegel 0.0000 -> Sprachschwelle 0.0350]

    obwohl in config.json das Studio 1824c stand. 4.0 setzte die
    Variablen nicht — es rief nur detect_input_device(). Gehoert hat
    COMTUX in der ganzen Minute nichts, keine einzige Aufnahme.

    WIE: der NAME geht dem Index vor (der Index wandert beim
    Umstecken), und eine bereits gesetzte Umgebungsvariable gewinnt —
    wer COMTUX_AUDIO_NAME von Hand mitgibt, will das so.

    Gibt zurueck, was gesetzt wurde, oder "" bei Automatik.
    """
    name = str(APPCONFIG.get("audio_device_name") or "").strip()
    gesetzt = ""
    if name and not os.environ.get("COMTUX_AUDIO_NAME", "").strip():
        os.environ["COMTUX_AUDIO_NAME"] = name
        gesetzt = name
    geraet = APPCONFIG.get("audio_device")
    if (geraet is not None
            and not os.environ.get("COMTUX_AUDIO_DEVICE", "").strip()):
        os.environ["COMTUX_AUDIO_DEVICE"] = str(geraet)
        gesetzt = gesetzt or str(geraet)
    return gesetzt



# Die fuenf Punkte der DSGVO-Leiste. Eine Stelle fuer beide Fassungen.
DSGVO_PUNKTE = ("Whisper: lokal", "Piper TTS: lokal", "Ollama: lokal",
                "Kein Cloud-Transfer", "DSGVO Art. 5, 25, 32")


def privacy_text(version: str = "") -> str:
    """Der Inhalt von PRIVACY.md, mit frischer Version und frischem Datum.

    WARUM nicht einfach die Datei zeigen: in PRIVACY.md stand am
    07.10.2026 noch "3.3.0 vom 06.10.2026", waehrend COMTUX laengst
    weiter war — eine zweite Stelle, die beim Versionswechsel vergessen
    wird. Die Kopfzeile wird darum aus dem LAUFENDEN Programm gesetzt
    und kann gar nicht mehr veralten.

    WESHALB im Kern und nicht in der Oberflaeche: 4.0 zeigte bis zum
    19.10.2026 vier fest eingetippte Zeilen statt der
    Datenschutzerklaerung. Gemeldet: "die ganzen
    Datenschutzeinstellungen fehlen". Jetzt holen beide Fassungen
    denselben Text von derselben Stelle.
    """
    pfad = os.path.join(SCRIPT_DIR, "PRIVACY.md")
    try:
        with open(pfad, "r", encoding="utf-8") as f:
            inhalt = f.read()
    except OSError:
        return ("PRIVACY.md nicht gefunden.\n"
                "Alle Daten werden lokal verarbeitet — kein Cloud-Transfer.")
    return re.sub(
        r"\*\*Version:\*\*\s*\S+\s*\|\s*\*\*Datum:\*\*\s*\S+",
        f"**Version:** {version or VERSION_STR} | "
        f"**Datum:** {datetime.now().strftime('%d.%m.%Y')}",
        inhalt, count=1)


def _vorlauf_ms() -> int:
    """Wie lange der Puffer vor dem Satz laeuft."""
    global _ERSTE_AUSGABE
    normal = int(APPCONFIG.get("tts_vorlauf_ms", 1200))
    if _ERSTE_AUSGABE:
        _ERSTE_AUSGABE = False
        return max(normal, int(APPCONFIG.get("tts_vorlauf_kalt_ms",
                                             VORLAUF_KALT_MS)))
    return normal


def _wav_stille_umhuellen(pfad: str, vor_ms: int, nach_ms: int,
                          weckton: bool = True) -> None:
    """Legt Stille vor UND hinter die Sprachausgabe.

    Gemessen am 10.10.2026: Piper setzt bereits nach 50 ms mit voller
    Lautstaerke ein (RMS 3 in den ersten 50 ms, dann sofort 4880). Die
    erzeugte Datei ist also vollstaendig. Verloren gehen die ersten Silben
    erst beim Abspielen — eine USB-Soundkarte braucht einige hundert
    Millisekunden, bis sie wirklich wiedergibt. Aus "Willkommen bei COMTUX.
    Dein Sprachassistent fuer Linux." wurde so hoerbar nur der zweite Satz.

    Am Ende gilt dasselbe in der anderen Richtung: aplay schliesst den
    Stream, sobald die letzten Samples uebergeben sind, und die USB-Karte
    verwirft, was noch in ihrem Puffer liegt. Die letzte Silbe war damit
    weg. Ein Nachlauf aus Stille gibt dem Geraet Zeit auszuklingen, denn
    abgeschnitten wird dann nur noch die Stille.

    Beide Puffer laufen in der Anlauf- bzw. Ausklingzeit und kosten sonst
    nichts. Dauer in config.json unter "tts_vorlauf_ms" und
    "tts_nachlauf_ms"; 0 schaltet den jeweiligen Puffer ab.

    Gefuellt werden sie nicht mit Nullen, sondern mit einem unhoerbaren
    Weckton — siehe _stille_bytes(). Mit reiner Stille fehlte der Anfang
    weiterhin, weil PipeWire das suspendierte Geraet daran nicht
    aufweckt. Abschaltbar ueber "tts_weckton".
    """
    if vor_ms <= 0 and nach_ms <= 0:
        return
    try:
        import wave
        with wave.open(pfad, "rb") as quelle:
            par = quelle.getparams()
            daten = quelle.readframes(quelle.getnframes())
        vor = _stille_bytes(int(par.framerate * max(0, vor_ms) / 1000),
                            par.sampwidth, par.nchannels, weckton)
        nach = _stille_bytes(int(par.framerate * max(0, nach_ms) / 1000),
                             par.sampwidth, par.nchannels, weckton)
        with wave.open(pfad, "wb") as ziel:
            ziel.setparams(par)
            ziel.writeframes(vor + daten + nach)
    except Exception as e:
        # Ohne Puffer fehlen Anfang und Ende — stumm waere schlimmer.
        print(f"{Y}  Stille-Puffer nicht eingefuegt ({e}){RST}", flush=True)


def _wav_versuch(prog: str, pfad: str, timeout: int = 0,
                 dauer: float = 0.0) -> bool:
    if not prog:
        return False
    if timeout <= 0:
        timeout = int(dauer + 15) if dauer > 0 else 20
    # Waehrend gespielt wird, am Ausgang mithoeren.
    #
    # Anlass (24.10.2026): im Protokoll stand "[Ton: aplay, ...]" und
    # Heiko hoerte nichts. Die Zeile sagte, DASS gespielt wurde, aber
    # nicht WOHIN — und das war die Frage. Nachgemessen ist der
    # Abspielweg in Ordnung: aplay ohne -D geht an ALSA "default", und
    # default ist auf diesem Desktop PipeWire selbst
    # (99-pipewire-default.conf, playback_node "-1"), bestaetigt durch
    # "aplay -v": "ALSA <-> PipeWire PCM I/O Plugin". COMTUX folgt der
    # KDE-Standardausgabe also laengst. Zu sehen war davon nur nichts.
    #
    # Mit Ziel und gemessenem Pegel laesst sich "ich hoere nichts"
    # endlich auseinanderhalten:
    #     Pegel > 0  der Ton geht hinaus, die Boxen haengen woanders
    #     Pegel = 0  er kommt gar nicht erst an der Ausgabe an
    _gemessen = {"pegel": -1.0}

    # WIE LANGE mitgehoert wird, und warum nicht kurz:
    #
    # Hier stand die Voreinstellung von 0.25 s, und damit war die
    # Messung IMMER falsch. Vor jedem Satz liegt ein Puffer aus Stille
    # in der Datei — tts_vorlauf_ms, 1200 ms, beim ersten Satz 2500 ms
    # (siehe _vorlauf_ms()). Eine Vierteilsekunde ab Abspielbeginn
    # liegt vollstaendig darin. Gemessen wurde also zuverlaessig der
    # Vorlauf, und die Zeile meldete "am Ausgang kam nichts an",
    # waehrend der Satz voellig in Ordnung hinausging. Genau so stand
    # es am 24.10.2026 in Heikos Protokoll.
    #
    # Jetzt laeuft die Probe ueber den Satz hinweg und nimmt die
    # lauteste Stelle. Mindestens 1,5 s, damit der normale Vorlauf
    # sicher ueberschritten ist; hoechstens 4 s, weil danach nichts
    # mehr dazukommt — gesucht wird eine Spitze, keine Statistik.
    _probe_s = max(1.5, min(dauer if dauer > 0 else 2.0, 4.0))

    def _mithoeren():
        try:
            # frisch und ohne Merken: die eigene Stimme darf nicht im
            # Zwischenspeicher der Musikerkennung landen, sonst haelt
            # COMTUX sich selbst fuer Musik. Siehe _ausgabe_pegel().
            _gemessen["pegel"] = _ausgabe_pegel(_probe_s, frisch=True,
                                                merken=False)
        except Exception:
            _gemessen["pegel"] = -1.0

    try:
        _t0 = time.time()
        _ohr = Thread(target=_mithoeren, daemon=True)
        _ohr.start()
        # start_new_session: Strg+C schickt SIGINT an die ganze
        # Vordergrund-Prozessgruppe — also auch an aplay. Der Abschied
        # wurde dadurch mitten im Satz abgeschnitten, und die Zeile
        # "[Ton: ...]" fehlte ganz. In eigener Sitzung spielt der Ton
        # zu Ende, auch waehrend COMTUX schon beendet wird.
        r = subprocess.run([prog, pfad], capture_output=True,
                           timeout=timeout, start_new_session=True)
        _ist = time.time() - _t0
        if r.returncode == 0:
            # Soll neben Ist: ohne diesen Vergleich laesst sich "ich hoere
            # das Ende nicht" nicht von "es wurde nichts mehr abgespielt"
            # unterscheiden. Weicht Ist deutlich ab, hat das Geraet gekuerzt.
            _soll = f" von {dauer:.1f}s" if dauer > 0 else ""
            _warn = ""
            if dauer > 0 and _ist < dauer - 0.5:
                _warn = f" {Y}(zu kurz - Ende fehlt){RST}"
            _ohr.join(timeout=_probe_s + 1.5)
            _, _, _ziel = standard_senke()
            _wohin = f" → {_ziel}" if _ziel else ""
            _pegel = _gemessen["pegel"]
            if _pegel >= 0.0:
                _wohin += f", am Ausgang {_pegel:.5f}"
                if _pegel < TON_PROBE_SCHWELLE:
                    _warn += (f" {Y}(am Ausgang kam nichts an — hoerbar "
                              f"ist das nirgends){RST}")
            print(f"{DIM}  [Ton: {prog}, {_ist:.1f}s{_soll}{_wohin}]"
                  f"{RST}{_warn}", flush=True)
            return True
        print(f"{Y}  Tonausgabe ({prog}) meldet Fehler: "
              f"{r.stderr.decode('utf-8', 'replace')[:120].strip()}{RST}",
              flush=True)
    except subprocess.TimeoutExpired:
        print(f"{Y}  Tonausgabe ({prog}) nach {timeout}s abgebrochen - "
              f"das Ende fehlt{RST}", flush=True)
    except Exception as e:
        print(f"{Y}  Tonausgabe ({prog}) nicht moeglich: {e}{RST}", flush=True)
    return False


def ruhe_modus_an() -> bool:
    """Soll COMTUX seine Technik-Meldungen gerade fuer sich behalten?"""
    return bool(APPCONFIG.get("ruhe_modus", True)) and musik_laeuft()


def ansage(text, gui=None, zustand=None, immer=False) -> bool:
    """Eine Meldung UEBER COMTUX selbst — kein Antwortsatz an Heiko.

    Anlass (13.10.2026, nachts): "das Dazwischenquatschen stoert massiv,
    ich schaue gerade auf YouTube ein Video, das muss bereinigt werden
    bis keine Musik oder Podcast kommt, das ist kontraproduktiv —
    deswegen habe ich die Ampellogik mit eingebaut."

    In derselben Nacht sprach COMTUX ueber einen laufenden Podcast:
    9,6 s "Das eingestellte Mikrofon antwortet nicht, ich nehme jetzt
    Studio 1824c", dann 5,4 s dasselbe fuer den Loopback, dazu 7,8 s
    Begruessung. Keiner dieser Saetze war eine Antwort auf eine Frage.
    Es waren Zustandsmeldungen — und fuer Zustand ist die Ampel im
    Systemtray da, nicht die Stimme.

    Darum der Unterschied, der vorher fehlte:

      speak()  — Antwort auf etwas, das Heiko gefragt hat. Spricht
                 immer. Wer fragt, will eine Antwort hoeren.
      ansage() — Meldung ueber Technik. Geht ins Fenster und in die
                 Ampel. Gesprochen wird sie nur, wenn nichts laeuft.

    Rueckgabe: True, wenn wirklich gesprochen wurde.
    """
    if gui is not None:
        gui_spaeter(gui, gui.add_log, text)
    if zustand:
        tray_zustand_setzen(gui, zustand)

    if not immer and ruhe_modus_an():
        # Nicht sprechen — aber auch nicht verschweigen: im Terminal
        # steht die Meldung weiter, sonst sucht man den Grund im Code.
        print(f"{DIM}  Still (es laeuft Musik): {text}{RST}", flush=True)
        return False

    speak(text)
    return True


def speak(text):
    """Spricht einen Satz — ueber Piper, sonst espeak-ng. IMMER.

    WANN speak() und wann ansage()? Die Regel stammt von Heiko,
    19.10.2026: "dazwischenquatschen geht gar nicht, egal wo."

        speak()   Antwort auf einen Befehl. Wer etwas gefragt oder
                  angeordnet hat, bekommt Antwort — auch ueber Musik.
                  Kurz halten: "Musik laeuft auf Firefox", nicht der
                  ganze Titel.
        ansage()  Meldung UEBER COMTUX selbst: Zustand, Hinweis,
                  Nachfrage ohne Anlass. Laeuft Musik oder ein Video,
                  schweigt sie und die Ampel im Systray sagt es
                  stattdessen.

    Im Zweifel: Hat der Mensch gerade etwas gesagt? Dann speak().
    Sonst ansage().


    Piper schreibt in eine WAV-Datei statt in eine Rohdaten-Pipe. Damit
    faellt die feste Angabe "-r 22050 -f S16_LE" weg (die bei einem
    anderen Stimmmodell schon falsch waere), und das Abspielen laeuft
    ueber PipeWire statt direkt auf das ALSA-Geraet.

    Fehler werden gemeldet, nicht verschluckt: vorher fing ein nacktes
    "except: pass" jeden Fehler ab, und COMTUX blieb einfach stumm,
    ohne dass irgendwo stand warum.
    """
    print(f"{C}  Ausgabe: {text}{RST}", flush=True)

    piper_bin = "/piper/piper" if os.path.exists("/piper/piper") else "piper"
    m = CONFIG["piper_model"]
    if not os.path.exists(m):
        container_model = f"/models/piper/{os.path.basename(m)}"
        if os.path.exists(container_model):
            m = container_model

    # Zeitgrenze nach Textlaenge, nicht fest. Gemessen am 10.10.2026 mit
    # de_DE-thorsten-high: Real-Time-Factor 0.38, also rund 0.02 s
    # Rechenzeit pro Zeichen. Mit festen 20 s wurde eine lange Antwort
    # mitten in der Synthese gekillt, und die halbfertige WAV endete
    # mitten im Wort. Steht hier oben, damit die Fehlermeldung unten den
    # Wert auch dann nennen kann, wenn der Abbruch frueh kommt.
    _tmax = max(20, int(len(text) * 0.06) + 10)

    # WARUM der Grund gesammelt und erst unten gedruckt wird:
    #
    # Hier standen vier Ausgaenge aus dem Piper-Zweig, und DREI davon
    # meldeten einen Grund. Der vierte war stumm: lieferte
    # _wav_abspielen() False, lief der Code ohne ein Wort weiter nach
    # espeak-ng. Heiko am 24.10.2026, nachdem er OBS gestartet hatte:
    # "Nach 'oeffne obs' ist die Piper-Stimme weg (Computerstimme)."
    # Im Protokoll stand nicht, dass gewechselt wurde, und schon gar
    # nicht warum — die Stimme aenderte sich einfach.
    #
    # Gemeldet wird deshalb nicht mehr der Fehler ALLEIN, sondern der
    # Wechsel: eine Zeile, immer dieselbe, gleich welcher der vier
    # Ausgaenge genommen wurde. Ein Fehler, nach dem COMTUX trotzdem
    # spricht, sieht sonst aus wie einer, nach dem es schweigt.
    _piper_grund = ""
    if os.path.exists(m):
        ziel = None
        try:
            env = os.environ.copy()
            if os.path.exists("/piper"):
                env["LD_LIBRARY_PATH"] = "/piper:" + env.get("LD_LIBRARY_PATH", "")
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                ziel = f.name
            r = subprocess.run(
                [piper_bin, "--model", m, "--output_file", ziel],
                input=text.encode("utf-8"),
                capture_output=True, timeout=_tmax, env=env)
            if r.returncode == 0 and os.path.getsize(ziel) > 44:
                _wav_stille_umhuellen(
                    ziel,
                    _vorlauf_ms(),
                    int(APPCONFIG.get("tts_nachlauf_ms", 300)),
                    bool(APPCONFIG.get("tts_weckton", True)))
                if _wav_abspielen(ziel):
                    return
                # Der stille Ausgang. Piper selbst hat sauber
                # gearbeitet, die Datei liegt da — sie liess sich nur
                # nicht abspielen. Welches Programm woran gescheitert
                # ist, steht in den Zeilen darueber: _wav_versuch()
                # meldet jeden Versuch einzeln.
                _piper_grund = ("Piper hat gesprochen, aber kein "
                                "Abspielprogramm nahm die Datei an "
                                "(Grund je Programm steht darueber)")
            else:
                _piper_grund = ("Piper meldet Fehler: "
                                + r.stderr.decode("utf-8", "replace")
                                [-160:].strip())
        except subprocess.TimeoutExpired:
            _piper_grund = (f"Piper nach {_tmax}s abgebrochen "
                            f"({len(text)} Zeichen)")
        except Exception as e:
            _piper_grund = f"Piper nicht ausfuehrbar ({e})"
        finally:
            if ziel:
                try:
                    os.unlink(ziel)
                except OSError:
                    pass
    else:
        _piper_grund = f"Piper-Stimme nicht gefunden: {m}"

    print(f"{Y}  Piper faellt aus — {_piper_grund}. Ich spreche mit "
          f"espeak-ng weiter, die Stimme klingt darum anders.{RST}",
          flush=True)

    # espeak-ng als Rueckfallebene — klingt schlechter, ist aber da.
    #
    # Auch dieser Weg laeuft ueber eine WAV-Datei, nicht direkt auf die
    # Karte: sonst fehlt genau hier der Anfang. espeak sprach bis
    # v3.9.19 ohne jeden Puffer, und die Begruessung kommt aus diesem
    # Zweig, sobald Piper streikt — der Satz, bei dem das Fehlen zuerst
    # auffiel ("Willkommen bei COMTUX ..."), war also ausgerechnet der
    # ungeschuetzte.
    #
    # Die Zeitgrenze nach Laenge: espeak spricht etwa 130 Woerter je
    # Minute, ein langer Absatz braucht deutlich mehr als 20 s.
    _etmax = max(20, int(len(text) * 0.12) + 10)
    _ebefehl = [
        "espeak-ng",
        "-v", APPCONFIG.get("stimme", "de"),
        "-s", str(APPCONFIG.get("geschwindigkeit", 130)),
        "-p", str(APPCONFIG.get("pitch", 50)),
    ]
    eziel = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            eziel = f.name
        r = subprocess.run(_ebefehl + ["-w", eziel, text],
                           timeout=_etmax, capture_output=True)
        if r.returncode == 0 and os.path.getsize(eziel) > 44:
            _wav_stille_umhuellen(
                eziel,
                _vorlauf_ms(),
                int(APPCONFIG.get("tts_nachlauf_ms", 300)),
                bool(APPCONFIG.get("tts_weckton", True)))
            if _wav_abspielen(eziel):
                return
        # Konnte espeak keine Datei schreiben, bleibt der direkte Weg.
        # Dort fehlt der Anfang — aber stumm waere schlimmer, und fuer
        # einen blinden Nutzer ist ein angeschnittener Satz immer noch
        # eine Information, keine aber gar keine.
        print(f"{Y}  espeak konnte keine Datei schreiben, spreche "
              f"direkt (Anfang kann fehlen){RST}", flush=True)
        subprocess.run(_ebefehl + [text], timeout=_etmax,
                       capture_output=True)
    except subprocess.TimeoutExpired:
        print(f"{Y}  espeak nach {_etmax}s abgebrochen "
              f"({len(text)} Zeichen){RST}", flush=True)
    except Exception as e:
        print(f"{R}  Keine Sprachausgabe moeglich: {e}{RST}", flush=True)
    finally:
        if eziel:
            try:
                os.unlink(eziel)
            except OSError:
                pass


# Kurze Quittungen, die COMTUX oft und immer gleich sagt.
#
# Sie liegen als fertige WAV im Zwischenspeicher, weil bei ihnen etwas
# anderes zaehlt als bei einem Antwortsatz: nicht die Aussprache,
# sondern die Zeit bis zum ersten Ton. Gemessen am 16.10.2026 kostete
# das "Ja?" nach dem Weckwort 2,5 Sekunden fuer zwei Buchstaben —
# 1200 ms davon war Vorlauf-Stille, der Rest eine frische
# Piper-Synthese bei JEDEM Weckwort.
QUITTUNG_CACHE = os.path.join(
    os.path.expanduser("~/.cache/comtux"), "quittung")


def quittung(text: str) -> bool:
    """Sagt eine kurze, immer gleiche Rueckmeldung — so schnell wie moeglich.

    Zwei Unterschiede zu speak(), beide gemessen und beide noetig:

      1. Die WAV wird EINMAL erzeugt und behalten. Derselbe Satz
         klingt jedes Mal gleich; ihn jedes Mal neu zu synthetisieren
         ist Rechenzeit, die genau an der Stelle anfaellt, an der
         jemand auf eine Antwort wartet.
      2. Der Vorlauf ist kurz (tts_vorlauf_kurz_ms, Standard 400 ms
         statt 1200). Der lange Vorlauf stammt aus V3.9.19 und ist
         fuer ganze Saetze richtig — dort laeuft er in der Anlaufzeit
         der USB-Karte und kostet nichts. Bei "Ja?" IST er die
         Antwortzeit.

    Der Weckton bleibt: ohne ihn weckt PipeWire ein suspendiertes
    Ausgabegeraet nicht auf, und dann fehlt der Anfang ganz — siehe
    _stille_bytes(). Er steckt mit im Zwischenspeicher.

    Rueckgabe: True, wenn abgespielt wurde. Bei jedem Fehler faellt
    die Funktion auf speak() zurueck — lieber langsam als stumm.
    """
    vor  = int(CONFIG.get("tts_vorlauf_kurz_ms", 400))
    nach = int(APPCONFIG.get("tts_nachlauf_ms", 300))
    weck = bool(APPCONFIG.get("tts_weckton", True))
    modell = CONFIG.get("piper_model", "")
    # Der Name traegt alles, was den Klang bestimmt. Aendert sich eine
    # Einstellung, entsteht eine neue Datei — und nicht etwa eine alte
    # WAV mit dem alten Vorlauf wird weiterbenutzt.
    kennung = hashlib.sha1(
        f"{text}|{vor}|{nach}|{weck}|{modell}".encode("utf-8")).hexdigest()[:16]
    datei = os.path.join(QUITTUNG_CACHE, f"{kennung}.wav")

    print(f"{C}  Ausgabe: {text}{RST}", flush=True)
    try:
        if not (os.path.exists(datei) and os.path.getsize(datei) > 44):
            os.makedirs(QUITTUNG_CACHE, exist_ok=True)
            roh = datei + ".neu"
            if not _quittung_erzeugen(text, roh):
                raise RuntimeError("keine Sprachausgabe erzeugt")
            _wav_stille_umhuellen(roh, vor, nach, weck)
            os.replace(roh, datei)
            print(f"{DIM}  [Quittung '{text}' erzeugt und behalten]{RST}",
                  flush=True)
        if _wav_abspielen(datei):
            return True
    except Exception as e:
        print(f"{Y}  Quittung '{text}' nicht moeglich ({e}) — "
              f"spreche normal{RST}", flush=True)
    speak(text)
    return False


def _quittung_erzeugen(text: str, ziel: str) -> bool:
    """Synthetisiert text nach ziel — Piper, sonst espeak-ng."""
    piper_bin = "/piper/piper" if os.path.exists("/piper/piper") else "piper"
    m = CONFIG["piper_model"]
    if not os.path.exists(m):
        behaelter = f"/models/piper/{os.path.basename(m)}"
        if os.path.exists(behaelter):
            m = behaelter
    if os.path.exists(m):
        try:
            env = os.environ.copy()
            if os.path.exists("/piper"):
                env["LD_LIBRARY_PATH"] = "/piper:" + env.get("LD_LIBRARY_PATH", "")
            r = subprocess.run([piper_bin, "--model", m, "--output_file", ziel],
                               input=text.encode("utf-8"),
                               capture_output=True, timeout=30, env=env)
            if r.returncode == 0 and os.path.getsize(ziel) > 44:
                return True
        except Exception:
            pass
    try:
        r = subprocess.run(
            ["espeak-ng", "-v", APPCONFIG.get("stimme", "de"),
             "-s", str(APPCONFIG.get("geschwindigkeit", 130)),
             "-p", str(APPCONFIG.get("pitch", 50)), "-w", ziel, text],
            capture_output=True, timeout=30)
        return r.returncode == 0 and os.path.getsize(ziel) > 44
    except Exception:
        return False


def sort_xdotool(taste, alias_name, gui=None):
    """Sendet Tastendruck an TUXPLAYER Sort-System Fenster."""
    try:
        # Mit Zeitgrenze: dieser Aufruf liegt im Befehlspfad, und ein
        # haengendes xdotool wuerde die Spracherkennung mit anhalten.
        result = subprocess.run(
            ["xdotool", "search", "--name", "TUXPLAYER Sort-System"],
            capture_output=True, text=True, timeout=5
        )
        wid = result.stdout.strip().split("\n")[0]
        if wid:
            safe_key(wid, taste)
            print(f"  Sort: {alias_name} [{taste}]")
            if gui:
                gui_spaeter(gui, gui.set_status, f"Sort: {alias_name}", "#00bcd4")
                gui_spaeter(gui, gui.add_log, f"SORT [{taste}] {alias_name}")
        else:
            print(f"  Sort-Fenster nicht gefunden!")
            if gui:
                gui_spaeter(gui, gui.set_status, "Sort-Fenster nicht offen!", "#ff4444")
    except Exception as e:
        print(f"{R}  xdotool Fehler: {e}{RST}")

# ------------------------------------------------------------------------------
# Fenster und Wetter — eigene Handler, weil beides kein startbares Programm ist
# ------------------------------------------------------------------------------
# ------------------------------------------------------------------------------
# Sammel-Schliessen von Fenstern
# ------------------------------------------------------------------------------
# Auf Wayland sieht xdotool nur X11-Fenster, also praktisch nur COMTUX selbst
# (das laeuft unter XWayland). Im Betrieb kam darum "Es war nichts zu
# schliessen", obwohl 20 Programme offen waren. Auf Plasma laeuft es deshalb
# ueber KWin-Scripting per DBus; xdotool bleibt fuer echte X11-Sitzungen.
#
# Fenster, die immer stehen bleiben: COMTUX selbst (sonst schliesst sich die
# Sprachsteuerung mit), die Plasma-Shell mit Desktop, Panel und Tray — und
# Terminals. Ein Terminal traegt fast immer laufende Arbeit; ein
# missverstandener Satz darf die nicht wegraeumen. Wer das anders will,
# aendert die Liste in config.json unter fenster_nicht_schliessen.
_SCHUTZ_STANDARD = ["plasmashell", "xembedsniproxy", "yakuake", "konsole",
                    "org.kde.konsole", "gnome-terminal", "alacritty",
                    "kitty", "xterm"]


def _schutzliste() -> list:
    """Fensterklassen, die beim Sammel-Schliessen stehen bleiben."""
    eigene = APPCONFIG.get("fenster_nicht_schliessen")
    if isinstance(eigene, list) and eigene:
        return [str(x).lower() for x in eigene]
    return list(_SCHUTZ_STANDARD)


def _qdbus() -> str:
    """Der Name des qdbus-Programms — Qt6 nennt es qdbus6."""
    from shutil import which
    for name in ("qdbus6", "qdbus", "qdbus-qt6"):
        if which(name):
            return name
    return ""


def _ist_wayland() -> bool:
    return bool(os.environ.get("WAYLAND_DISPLAY")
                or os.environ.get("XDG_SESSION_TYPE") == "wayland")


def _kwin_fenster_schliessen(schutz: list) -> tuple:
    """
    Schliesst Fenster ueber KWin-Scripting. Gibt (geschlossen, geschont).

    closeWindow() schickt die normale Schliessanfrage — die Programme
    duerfen also noch nach ungespeicherten Dateien fragen. Kein pkill.

    Die Rueckmeldung laeuft ueber print() im KWin-Skript und landet im
    Journal; ein Zufallswort pro Lauf trennt die eigenen Zeilen von
    denen frueherer Laeufe.
    """
    qd = _qdbus()
    if not qd:
        print(f"{R}  qdbus nicht gefunden — kann KWin nicht ansprechen{RST}",
              flush=True)
        return [], []

    marke = f"COMTUX{int(time.time() * 1000) % 10_000_000}"
    js = """
var schutz = %s;
workspace.windowList().forEach(function (w) {
    if (!w.normalWindow) { return; }
    var klasse = String(w.resourceClass || "").toLowerCase();
    var titel  = String(w.caption || "");
    if (titel.toLowerCase().indexOf("comtux") !== -1) {
        print("%s|SKIP|" + titel); return;
    }
    for (var i = 0; i < schutz.length; i++) {
        if (klasse.indexOf(schutz[i]) !== -1) {
            print("%s|SKIP|" + titel); return;
        }
    }
    print("%s|ZU|" + titel);
    w.closeWindow();
});
""" % (json.dumps(schutz), marke, marke, marke)

    pfad = os.path.join(tempfile.gettempdir(), f"comtux_kwin_{marke}.js")
    name = f"comtux-schliessen-{marke}"
    try:
        with open(pfad, "w", encoding="utf-8") as f:
            f.write(js)
        subprocess.run([qd, "org.kde.KWin", "/Scripting", "loadScript",
                        pfad, name], capture_output=True, timeout=10)
        subprocess.run([qd, "org.kde.KWin", "/Scripting", "start"],
                       capture_output=True, timeout=10)
        time.sleep(1.5)        # KWin arbeitet die Liste asynchron ab
        protokoll = subprocess.run(
            ["journalctl", "--user", "-b", "-n", "400", "--no-pager"],
            capture_output=True, text=True, timeout=15).stdout
    except Exception as e:
        print(f"{R}  KWin-Skript fehlgeschlagen: {e}{RST}", flush=True)
        return [], []
    finally:
        try:
            subprocess.run([qd, "org.kde.KWin", "/Scripting",
                            "unloadScript", name],
                           capture_output=True, timeout=10)
            os.unlink(pfad)
        except Exception:
            pass

    zu, geschont = [], []
    for zeile in protokoll.splitlines():
        if marke not in zeile:
            continue
        teile = zeile.split(marke + "|", 1)[1].split("|", 1)
        if len(teile) != 2:
            continue
        art, titel = teile
        (zu if art == "ZU" else geschont).append(titel.strip())
    return zu, geschont


def _xdotool_fenster_schliessen(schutz: list) -> tuple:
    """Derselbe Zweck fuer echte X11-Sitzungen."""
    try:
        r = subprocess.run(
            ["xdotool", "search", "--onlyvisible", "--name", "."],
            capture_output=True, text=True, timeout=5)
    except Exception as e:
        print(f"{R}  xdotool nicht nutzbar: {e}{RST}", flush=True)
        return [], []

    zu, geschont = [], []
    for wid in r.stdout.split():
        def frage(unterbefehl):
            try:
                a = subprocess.run(["xdotool", unterbefehl, wid],
                                   capture_output=True, text=True, timeout=3)
                return a.stdout.strip()
            except Exception:
                return ""
        titel = frage("getwindowname")
        if not titel:
            continue            # namenlose Hilfsfenster sind keine Programme
        klasse = frage("getwindowclassname").lower()
        if ("comtux" in titel.lower()
                or any(x in klasse for x in schutz)):
            geschont.append(titel)
            continue
        try:
            subprocess.run(["xdotool", "windowclose", wid],
                           capture_output=True, timeout=3)
            zu.append(titel)
        except Exception as e:
            print(f"{Y}  '{titel}' liess sich nicht schliessen: {e}{RST}",
                  flush=True)
    return zu, geschont


# ──────────────────────────────────────────────────────────────────────────────
#  CUSTOM THINKER v0 — Fenster gezielt schliessen
# ──────────────────────────────────────────────────────────────────────────────
# Anlass: Protokoll vom 07.10.2026 04:34 (v3.9.5). Sechs Saetze, sechs Mal
# dieselbe Antwort:
#     "schliesse gitlab"    -> Schliessen gemeint, aber kein Programm erkannt
#     "schliesse solar"     -> dasselbe
#     "schliesse neochat"   -> dasselbe
#
# find_app_to_kill() vergleicht gegen KILLABLE_APPS, eine Liste mit 45
# Namen. Was nicht darin steht, wird nicht gefunden — und "gitlab" wird
# dort nie stehen: das ist ein Browser-TAB, kein Prozess. Die Liste
# laenger zu machen loest das also nicht, egal wie lang sie wird.
#
# Darum wird jetzt gefragt, was wirklich offen ist. Gemessen am
# 18.10.2026 an genau den sechs gemeldeten Faellen: der gesprochene Name
# steckt als TEILSTRING im Fenstertitel, und zwar in genau einem.
#     solar     -> 'Solar — Dolphin'                       1 Treffer
#     gitlab    -> 'GitLab · Projekte — Mozilla Firefox'    1 Treffer
#     neochat   -> 'NeoChat'                                1 Treffer
#     whatsapp  -> 'WhatsApp — Whatsie'                     1 Treffer
#     emoji     -> 'Emoji-Auswahl'                          1 Treffer
#     freetube  -> 'FreeTube'                               1 Treffer
# Unscharf suchen braucht es dafuer gar nicht. Umgekehrt liegen im
# unscharfen Korridor fast nur Verwechslungen (difflib-Ratio):
#     steam vs stream   0.91      neochat vs chat   0.73
#     code  vs chrome   0.60      gitlab  vs gitk   0.60
#     emoji vs email    0.60      firefox vs freetube 0.40
# Hier wird wirklich geschlossen, und ein Fehlgriff trifft fremde
# Arbeit. Also entscheidet der Teilstring, und die unscharfe Suche gilt
# erst ab 0.92 — oberhalb von "neochat/chat", und "steam/stream" (0.91)
# bleibt damit knapp draussen. Lieber nichts finden als das Falsche
# schliessen.
_FENSTER_FUZZY_MIN = 0.92

# Ein Browserfenster traegt ALLE Tabs. KWin schliesst das Fenster, nicht
# den Tab — "schliesse gitlab" wuerde also auch die 20 anderen Seiten
# mitnehmen. Darum nie still: Titel ansagen und doppelt bestaetigen
# lassen. Ueber config.json erweiterbar, wie fenster_nicht_schliessen.
_BROWSER_STANDARD = ("firefox", "chromium", "chrome", "brave", "vivaldi",
                     "opera", "epiphany", "falkon", "librewolf")

# Woerter, die den Schliess-Wunsch ausdruecken und nicht der Name des
# Fensters sind. Stand bis V3.9.81 nur lokal in find_app_to_kill() —
# jetzt an einer Stelle, damit beide Wege dieselben Woerter wegwerfen.
_KILL_WORTE = ("beenden", "schließe", "schliesse", "schlesse",
               "schließig", "beende", "stoppe", "mach zu", "zumachen",
               # Hauptauftrag 5/8 (12.11.2026): kurze und verhoerte Schliesswoerter
               "schließen", "schliessen", "schliesen", "schlisse", "schlies", "schliß",
               "schlesig", "schleese", "schlieze", "mach aus", "ausmachen", "aus damit",
               "weg damit", "wegmachen", "zu damit", "schließ", "schliess", "beend",
               "stopp", "halt", "fertig mit", "weg mit")

# Fuellwoerter, die im Satz stehen duerfen, ohne ein Fenstername zu sein.
# "kde" (Entscheidung Heiko, 07.11.2026): "KDE ist die Oberflaeche und hat
# hier mit nichts zu tun." Das Wort steckt in der Klasse fast jedes
# KDE-Fensters (org.kde.dolphin, org.kde.ark ...) und traf darum entweder
# mehrere Fenster ("Welches genau?") oder, bei nur einem offenen
# KDE-Fenster, das falsche. Die Variantenersetzung unten laeuft VOR diesem
# Filter, "kde archivierungsprogramm" wird also weiterhin als Ganzes zu
# "ark".
_FENSTER_FUELLER = frozenset((
    "das", "den", "die", "der", "dem", "mal", "bitte", "mir", "jetzt",
    "fenster", "programm", "anwendung", "app", "sofort", "doch", "auch",
    "kde",
))

# Gesprochene Varianten, die denselben Fenstertreffer ergeben sollen wie
# der echte Name. "ark" selbst braucht keinen Eintrag — das trifft schon
# ueber Stufe 1 in _fenster_treffer() (exakter Wortvergleich gegen Titel
# und Klasse "org.kde.ark"). Laengere Phrasen zuerst, sonst wuerde
# "archivprogramm" schon zuschlagen, bevor "kde archivprogramm" als
# Ganzes geprueft ist. "a" steht jetzt bewusst mit drin (Entscheidung
# Heiko, 05.11.2026 abends): Whisper liefert bei "Ark" oft nur noch
# dieses eine Zeichen. Die Ersetzung laeuft VOR dem Laengenfilter
# (len(w) >= 3) weiter unten, sonst faellt das ersetzte "ark" dort
# wieder heraus.
# Weitere Verhoerer fuer "Ark" (Entscheidung Heiko, 07.11.2026): "wenn
# man hier bloss ARG oder AG oder AUG oder sonst was faelschlicherweise
# versteht, muss man das halt in die Tabelle noch eintragen." Laengste
# zuerst, "a g" vor dem Einzelbuchstaben "a". Bewusst NICHT drin: "ab",
# "aus", "auf", "an" — normale Woerter, "schliesse das ab" darf nichts
# schliessen.
_FENSTER_VARIANTEN = (
    ("kde archivierungsprogramm", "ark"),
    ("kde archivprogramm",        "ark"),
    ("archivierungsprogramm",     "ark"),
    ("archivprogramm",            "ark"),
    ("arge",                      "ark"),
    ("aleg",                      "ark"),
    ("aude",                      "ark"),
    ("auge",                      "ark"),
    ("alex",                      "ark"),
    ("arg",                       "ark"),
    ("aeg",                       "ark"),
    ("aug",                       "ark"),
    ("a g",                       "ark"),
    ("ag",                        "ark"),
    ("a",                         "ark"),
    # Hauptauftrag 5/8 (12.11.2026): Verhoerer aus Heikos Logs 11./12.11.
    ("quinfue",                   "gwenview"),
    ("quellview",                 "gwenview"),
    ("quinview",                  "gwenview"),
    ("when view",                 "gwenview"),
    ("gwen view",                 "gwenview"),
    ("gwenvue",                   "gwenview"),
    ("wenn view",                 "gwenview"),
    ("bilderanzeige",             "gwenview"),
    ("warentie",                  "variety"),
    ("warrantie",                 "variety"),
    ("warranty",                  "variety"),
    ("warenty",                   "variety"),
    ("wiretisch",                 "variety"),
    ("variete",                   "variety"),
    ("varaity",                   "variety"),
    ("kipas xc",                  "keepassxc"),
    ("kipas",                     "keepassxc"),
    ("kipass",                    "keepassxc"),
    ("key pass",                  "keepassxc"),
    ("keypass",                   "keepassxc"),
    ("kiepass",                   "keepassxc"),
    ("feier folk",                "firefox"),
    ("feierfox",                  "firefox"),
    ("fire fox",                  "firefox"),
    ("fang der boerd",            "thunderbird"),
    ("fang der börd",             "thunderbird"),
    ("sanderbird",                "thunderbird"),
    ("thunder bird",              "thunderbird"),
    ("donnervogel",               "thunderbird"),
    ("dolfin",                    "dolphin"),
    ("delfin",                    "dolphin"),
    ("dschini",                   "geany"),
    ("jeannie",                   "geany"),
    ("genie",                     "geany"),
    ("kuh pw graph",              "qpwgraph"),
    ("qpw graph",                 "qpwgraph"),
    ("patchbay",                  "qpwgraph"),
    ("spektakel",                 "spectacle"),
    ("spektra",                   "spectacle"),
    ("frietube",                  "freetube"),
    ("free tube",                 "freetube"),
    ("bitwick",                   "bitwig"),
    ("bit wig",                   "bitwig"),
    ("inkskape",                  "inkscape"),
    ("ink scape",                 "inkscape"),
    ("kimp",                      "gimp"),
    ("o b s",                     "obs"),
    ("vau el ce",                 "vlc"),
    ("fau el ce",                 "vlc"),
    ("konsole",                   "konsole"),
    ("kommandozeile",             "konsole"),
)

# VORLAEUFIG - Wortlaut entscheidet der Nutzer. Zwei Texte statt einem:
# "nur ueber den Titel" stimmt nicht, wenn der Treffer ueber die Klasse
# kam und nur der Titel eine Ungespeichert-Markierung zeigt.
_FENSTER_RUECKFRAGE_TITEL = (
    "Nur ueber den Fenstertitel gefunden: {titel}. Wirklich schliessen?"
)
_FENSTER_RUECKFRAGE_UNSAVED = (
    "{titel} hat vermutlich ungespeicherte Aenderungen. Wirklich schliessen?"
)


def _browser_klassen() -> tuple:
    """Fensterklassen, die als Browser gelten — Rueckfrage statt still."""
    eigene = APPCONFIG.get("browser_klassen")
    if isinstance(eigene, list) and eigene:
        return tuple(str(x).lower() for x in eigene)
    return _BROWSER_STANDARD


def _kwin_fensterliste() -> list:
    """Alle normalen Fenster, die KWin kennt — Klasse, Kennung, Titel.

    Derselbe Weg wie _kwin_fenster_schliessen(), nur OHNE closeWindow():
    ein KWin-Skript schreibt die Liste per print() ins Journal, ein
    Zufallswort pro Lauf trennt die eigenen Zeilen von denen frueherer
    Laeufe. Das Trennzeichen "|" steht dreimal, der Titel kommt zuletzt
    — ein "|" im Titel bleibt damit unschaedlich.

    Kostet rund eine Sekunde (KWin arbeitet die Liste asynchron ab,
    dann wird das Journal gelesen). Darum wird die Liste erst geholt,
    wenn find_app_to_kill() nichts gefunden hat: bekannte Programme
    treffen weiter sofort.

    Hintergrund-Tabs stehen NICHT darin. KWin kennt Fenster, keine
    Tabs. Was nicht als Fenster offen ist, kann COMTUX nicht schliessen
    — und sagt das dann auch, statt zu raten.
    """
    qd = _qdbus()
    if not qd:
        print(f"{R}  qdbus nicht gefunden — kann KWin nicht fragen{RST}",
              flush=True)
        return []

    marke = f"COMTUXLIST{int(time.time() * 1000) % 10_000_000}"
    js = """
workspace.windowList().forEach(function (w) {
    if (!w.normalWindow) { return; }
    print("%s|" + String(w.resourceClass || "")
          + "|" + String(w.internalId || "")
          + "|" + String(w.caption || ""));
});
""" % marke

    pfad = os.path.join(tempfile.gettempdir(), f"comtux_kwin_{marke}.js")
    name = f"comtux-fensterliste-{marke}"
    try:
        with open(pfad, "w", encoding="utf-8") as f:
            f.write(js)
        subprocess.run([qd, "org.kde.KWin", "/Scripting", "loadScript",
                        pfad, name], capture_output=True, timeout=10)
        subprocess.run([qd, "org.kde.KWin", "/Scripting", "start"],
                       capture_output=True, timeout=10)
        time.sleep(1.0)
        protokoll = subprocess.run(
            ["journalctl", "--user", "-b", "-n", "400", "--no-pager"],
            capture_output=True, text=True, timeout=15).stdout
    except Exception as e:
        print(f"{R}  Fensterliste nicht lesbar: {e}{RST}", flush=True)
        return []
    finally:
        try:
            subprocess.run([qd, "org.kde.KWin", "/Scripting",
                            "unloadScript", name],
                           capture_output=True, timeout=10)
            os.unlink(pfad)
        except Exception:
            pass

    fenster = []
    for zeile in protokoll.splitlines():
        if marke not in zeile:
            continue
        teile = zeile.split(marke + "|", 1)[1].split("|", 2)
        if len(teile) != 3:
            continue
        klasse, kennung, titel = teile
        titel = titel.strip()
        if not titel:
            continue        # namenlose Hilfsfenster sind keine Programme
        fenster.append({"klasse":  klasse.strip().lower(),
                        "kennung": kennung.strip(),
                        "titel":   titel})
    return fenster


def _fenster_treffer(wort: str, fenster: list) -> list:
    """Welche der offenen Fenster passen zu dem gesprochenen Wort?

    Zwei Stufen, und die zweite ist absichtlich streng:

      1. Ganzes Wort oder Wortanfang im Titel beziehungsweise in der
         Fensterklasse — umlautfest ueber falte(), deckt alle sechs
         gemeldeten Faelle mit je genau einem Treffer.
         Ein beliebiger Teilstring war hier zu wenig: am 18.10.2026
         fand der eigene Test "chat" im Titel "NeoChat" und haette
         das Fenster geschlossen. Dasselbe haette "mail" mit
         "Gmail — Firefox" getan. Gesprochen wird der ANFANG eines
         Namens, nicht seine Mitte.
      2. Unscharf erst ab _FENSTER_FUZZY_MIN (0.92) und nur gegen
         EINZELNE Woerter. "emoji" gegen "Emoji-Auswahl" liegt als
         Ganzes bei 0.56 und wortweise bei 1.00 — darum wird auch am
         Bindestrich getrennt.

    COMTUX selbst und alles aus _schutzliste() fallen immer weg. Mehr
    als ein Treffer bleibt stehen: welches Fenster gemeint ist,
    entscheidet der Mensch, nicht das Programm.
    """
    schutz = _schutzliste()
    kandidaten = []
    for f in fenster:
        if "comtux" in falte(f.get("titel", "")):
            continue
        if any(s in f.get("klasse", "") for s in schutz):
            continue
        kandidaten.append(f)

    w = falte(wort).strip(" ,;.!?")
    if len(w) < 3:
        return []

    def _worte(f) -> list:
        """Titel und Klasse in einzelne Woerter, auch am Bindestrich.

        "Emoji-Auswahl" muss als "emoji" und "auswahl" zaehlen: als
        ganzer Text liegt es zu "emoji" bei 0.56, wortweise bei 1.00.
        """
        return [x for x in re.split(r"[\s\-_.,:;·|/()\[\]]+",
                                    f"{falte(f['titel'])} {f['klasse']}")
                if x]

    treffer = [f for f in kandidaten
               if any(x == w or (len(w) >= 4 and x.startswith(w))
                      for x in _worte(f))]
    if treffer:
        return treffer

    for f in kandidaten:
        lang = [x for x in _worte(f) if len(x) >= 4]
        if get_close_matches(w, lang, n=1, cutoff=_FENSTER_FUZZY_MIN):
            treffer.append(f)
    return treffer


def _kwin_fenster_zu(f: dict) -> bool:
    """Schliesst EIN Fenster ueber KWin. closeWindow(), kein kill.

    closeWindow() ist die normale Schliessanfrage — ein Programm mit
    ungespeicherter Arbeit darf nachfragen. Gesucht wird ueber die
    interne Kennung; liefert KWin die nicht, ueber den genauen Titel.
    Nie unscharf: hier wird wirklich geschlossen.
    """
    qd = _qdbus()
    if not qd:
        return False

    marke = f"COMTUXZU{int(time.time() * 1000) % 10_000_000}"
    js = """
var kennung = %s;
var titel   = %s;
workspace.windowList().forEach(function (w) {
    if (!w.normalWindow) { return; }
    var k = String(w.internalId || "");
    var t = String(w.caption || "");
    if ((kennung !== "" && k === kennung) || (kennung === "" && t === titel)) {
        print("%s|ZU|" + t);
        w.closeWindow();
    }
});
""" % (json.dumps(f.get("kennung", "")), json.dumps(f.get("titel", "")), marke)

    pfad = os.path.join(tempfile.gettempdir(), f"comtux_kwin_{marke}.js")
    name = f"comtux-fenster-zu-{marke}"
    try:
        with open(pfad, "w", encoding="utf-8") as fh:
            fh.write(js)
        subprocess.run([qd, "org.kde.KWin", "/Scripting", "loadScript",
                        pfad, name], capture_output=True, timeout=10)
        subprocess.run([qd, "org.kde.KWin", "/Scripting", "start"],
                       capture_output=True, timeout=10)
        time.sleep(1.0)
        protokoll = subprocess.run(
            ["journalctl", "--user", "-b", "-n", "200", "--no-pager"],
            capture_output=True, text=True, timeout=15).stdout
    except Exception as e:
        print(f"{R}  Fenster liess sich nicht schliessen: {e}{RST}",
              flush=True)
        return False
    finally:
        try:
            subprocess.run([qd, "org.kde.KWin", "/Scripting",
                            "unloadScript", name],
                           capture_output=True, timeout=10)
            os.unlink(pfad)
        except Exception:
            pass
    return any(f"{marke}|ZU|" in z for z in protokoll.splitlines())


def _klasse_worte(f: dict) -> list:
    """Nur die Fensterklasse in Worte zerlegt — ohne den Titel."""
    return [x for x in re.split(r"[\s\-_.,:;·|/()\[\]]+", f["klasse"]) if x]


_UNSAVED_MARKEN = ("nicht gespeichert", "ungespeichert", "[modified]")
_TITEL_TRENNER_RE = re.compile(r"\s[-\u2013\u2014]\s")


def _unsaved_markierung(titel: str) -> bool:
    """Deutet der Fenstertitel auf ungespeicherte Aenderungen hin?

    Nur der Teil VOR einem Trenner (Bindestrich, Gedankenstrich,
    Halbgeviertstrich) zaehlt fuer das Stern-Zeichen — "Datei – Editor"
    hat sonst nur den Trenner selbst im Weg, kein Sternchen im Kopf.
    """
    teile = _TITEL_TRENNER_RE.split(titel, maxsplit=1)
    kopf = teile[0] if teile else titel
    return ("*" in kopf) or any(m in falte(titel) for m in _UNSAVED_MARKEN)


def fenster_schliessen_versuch(text: str, gui=None, still: bool = False) -> bool:
    """Rueckfall, wenn kein Programmname erkannt wurde: offene Fenster.

    WARUM: eine Namensliste kann Browser-Tabs und selten genutzte
    Programme nicht kennen (siehe Kopf dieses Abschnitts).
    WESHALB hier und nicht in find_app_to_kill(): die Fensterliste
    kostet rund eine Sekunde, und bekannte Programme sollen weiter
    sofort treffen — KILLABLE_APPS bleibt also der erste Weg.
    WIE: KWin nach den offenen Fenstern fragen, Wort fuer Wort aus dem
    Satz dagegen halten, und vor dem Schliessen den ECHTEN Titel
    ansagen. Browserfenster nur gegen doppelte Bestaetigung.

    Gibt True zurueck, wenn der Satz behandelt wurde — auch dann, wenn
    nichts geschlossen wurde. Der Satz darf danach nicht weiterlaufen:
    sonst trifft "schliesse firefox" den Startbefehl "firefox", und
    COMTUX startet, was es schliessen sollte.

    still=True (nur der psutil-Pfad im Schliessen-Zweig, 07.11.2026):
    passt kein Fenster, wird weder gesprochen noch gedruckt noch der
    Status gesetzt — "findet nichts, tut es nichts, auch still."
    Die Rueckfragen und "Mehrere Fenster passen" bleiben auch dann.
    """
    if not _ist_wayland():
        return False        # X11 behaelt den alten Weg, unangetastet

    rest = falte(text)
    for kw in _KILL_WORTE:
        rest = rest.replace(falte(kw), " ")
    # Nur ganze Woerter/Phrasen ersetzen — dieselbe Wortgrenzen-Logik
    # wie alias_trifft() (Zeile 7399), sonst wuerde "arg" auch in
    # "Bargeld" oder "Zarge" zuschlagen.
    for variante, ziel in _FENSTER_VARIANTEN:
        rest = re.sub(r"(?<!\w)" + re.escape(falte(variante)) + r"(?!\w)",
                      ziel, rest)
    # seit 3.9.153 (Heikos KI-Test 12.11.2026 02:31): "schliesse Variety-Einstellungen"
    # blieb EIN Wort und traf kein Fenster. Bindestrich und Unterstrich trennen.
    worte = [w for w in re.split(r"[\s,;.!?\-_]+", rest)
             if len(w) >= 3 and w not in _FENSTER_FUELLER]
    if not worte:
        return False
    if len(worte) > 3:
        # VORLAEUFIG - Wortlaut entscheidet der Nutzer. Voller Satz, keine
        # Kuerzung: das steht nur im Terminal, nicht in der Ansage.
        print(f"{DIM}  Fenster-Rueckfall verworfen — zu viele Woerter "
              f"fuer einen Befehl: '{text}'{RST}", flush=True)
        return False

    fenster = _kwin_fensterliste()
    if not fenster:
        return False        # nichts gelesen — der alte Hinweis greift

    treffer, gesucht = [], ""
    je_wort = [(w, _fenster_treffer(w, fenster)) for w in worte]
    gemeinsam = None
    for w, tr in je_wort:
        if tr:
            kennungen = {id(x) for x in tr}
            gemeinsam = kennungen if gemeinsam is None else (gemeinsam & kennungen)
    if gemeinsam:
        # seit 3.9.153: zwei Variety-Fenster offen, "variety einstellungen" meint genau eines
        treffer = [x for x in fenster if id(x) in gemeinsam]
        gesucht = " ".join(w for w, tr in je_wort if tr)
    else:
        for w, tr in je_wort:
            if tr:
                treffer, gesucht = tr, w
                break

    if not treffer:
        if still:
            return True
        rede = (f"Dazu ist kein eigenes Fenster offen. "
                f"{worte[0].capitalize()} laeuft vielleicht als Tab im "
                f"Browser — einen Tab kann ich nicht einzeln schliessen.")
        speak(rede)
        print(f"{Y}  Kein Fenster passt zu '{text}' "
              f"({len(fenster)} Fenster offen){RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.set_status, "Kein eigenes Fenster",
                        "#ff9900")
            # gui_spaeter(gui, gui.add_log, f"? kein Fenster: {text[:60]}")   # bis 3.9.136
            gui_spaeter(gui, gui.add_log, f"? kein Fenster: {text}")
        return True

    if len(treffer) > 1:
        namen = ", ".join(t["titel"][:40] for t in treffer[:3])
        speak(f"Mehrere Fenster passen: {namen}. Welches genau?")
        print(f"{Y}  {len(treffer)} Fenster passen zu '{gesucht}': "
              f"{namen}{RST}", flush=True)
        if gui:
            gui_spaeter(gui, gui.set_status, "Welches Fenster?", "#ff9900")
            gui_spaeter(gui, gui.add_log, f"? mehrere: {namen[:80]}")
        return True

    ziel  = treffer[0]
    titel = ziel["titel"]

    # Ark: auf ausdrueckliche Vorgabe (Heiko, 07.11.2026) OHNE jede
    # Rueckfrage, auch bei Ungespeichert-Markierung im Titel und auch
    # bei einem Treffer nur ueber den Titel. Nur fuer Ark — andere
    # Programme durchlaufen die Rueckfragen unten unveraendert.
    _ist_ark = gesucht == "ark" and "ark" in _klasse_worte(ziel)

    # Browserfenster: alle Tabs haengen daran. Erst ansagen, dann
    # bestaetigen lassen — _bestaetigt() gibt beim ersten Mal False.
    _ist_browser = any(b in ziel["klasse"] for b in _browser_klassen())
    # Traf der Treffer nur den Titel, nicht die Fensterklasse?
    _nur_titel = not any(x == gesucht
                         or (len(gesucht) >= 4 and x.startswith(gesucht))
                         for x in _klasse_worte(ziel))
    _unsaved = _unsaved_markierung(titel)

    if not _ist_ark and (_ist_browser or _unsaved or _nur_titel):
        if _ist_browser:
            klartext = (f"Browserfenster mit allen Tabs schliessen: "
                        f"{titel[:60]}")
        elif _unsaved:
            klartext = _FENSTER_RUECKFRAGE_UNSAVED.format(titel=titel[:60])
        else:
            klartext = _FENSTER_RUECKFRAGE_TITEL.format(titel=titel[:60])
        if not _bestaetigt(f"__fenster_zu__{ziel['kennung'] or titel}",
                           klartext, gui, original=text):
            return True

    speak(f"Schliesse: {titel[:70]}")
    print(f"{C}  Schliesse Fenster: {titel[:70]}{RST}", flush=True)
    ok = _kwin_fenster_zu(ziel)
    if gui:
        gui_spaeter(gui, gui.set_status,
                    f"Geschlossen: {titel[:40]}" if ok
                    else f"Nicht geschlossen: {titel[:40]}",
                    "#ff9900" if ok else "#ff4444")
        gui_spaeter(gui, gui.add_log,
                    # f"{'✕' if ok else '!'} {titel[:80]}")   # bis 3.9.136
                    f"{'✕' if ok else '!'} {titel}")
    if not ok:
        print(f"{Y}  KWin hat nichts geschlossen — Fenster weg?{RST}",
              flush=True)
    return True


def mikrofon_beim_start_pruefen() -> None:
    """Liefert das gewaehlte Mikrofon ueberhaupt Ton? Sonst gleich suchen.

    Ohne diese Pruefung merkt COMTUX einen leeren Eingang erst im
    Betrieb, nach rund einem Dutzend stiller Aufnahmen. Wer gerade
    gestartet hat, spricht in der Zeit ins Leere und haelt das Programm
    fuer kaputt.

    Geprueft wird nur, was ueber ALSA laeuft (sox und arecord). Der
    sounddevice-Weg bringt seine eigene Pruefung in waehle_audio_geraet
    mit. Gesucht wird in dieser Reihenfolge: erst ein anderer EINGANG
    desselben Interfaces, dann ein anderes Geraet — siehe
    mikrofon_ersatz_suchen.
    """
    global ACTIVE_PW_QUELLE, ACTIVE_AUDIO_DEVICE_NAME
    # Hauptauftrag 3 (11.11.2026): in der Betriebsart automatik entscheidet
    # die Quellenwahl nach Tatsachen, unabhaengig vom Aufnahmeweg, den
    # detect_input_device() gesetzt hat. Findet sie nichts, alter Weg.
    if betriebsart() == "automatik" and quelle_waehlen_automatisch(None, "start"):
        return
    if AUDIO_BACKEND not in ("sox", "arecord") or not ACTIVE_ALSA_DEVICE:
        return

    # Zuerst den verlaesslichen Weg waehlen. Ueber PipeWire gibt es kein
    # "Device or resource busy", und ein Mikrofon auf Kanal 4 ist
    # ueberhaupt erst erreichbar.
    if pipewire_weg_waehlen():
        probe = _record_pipewire(ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE,
                                 aktiver_kanal(), 1.0, CONFIG["samplerate"])
        if probe.size:
            # Klartextnamen uebernehmen. Sonst steht in der Kopfzeile und
            # in den Einstellungen "sox:hw:3,0" — eine Kartennummer, die
            # niemandem sagt, welches Geraet gemeint ist, und die beim
            # Umstecken auch noch wandert.
            _klar = _PW_BESCHREIBUNG.get(ACTIVE_PW_QUELLE)
            if _klar:
                ACTIVE_AUDIO_DEVICE_NAME = _klar
            _k = aktiver_kanal()
            print(f"{G}  Aufnahme ueber PipeWire: {ACTIVE_PW_KANAELE} "
                  f"Eingang(e) am Geraet"
                  f"{f', eingestellt auf {_k}' if _k > 1 else ''}"
                  f"{RST}", flush=True)
            print(f"{DIM}  Der Eingang mit Stimme gewinnt bei jeder "
                  f"Aufnahme — nichts einzustellen.{RST}", flush=True)
            return
        print(f"{Y}  PipeWire liefert nichts "
              f"({AUFNAHME_FEHLER_GRUND}) — ich gehe direkt ueber "
              f"ALSA.{RST}", flush=True)
        ACTIVE_PW_QUELLE = ""

    if not sox_verfuegbar():
        return
    pegel = sox_pegel(ACTIVE_ALSA_DEVICE, 1.0, aktiver_kanal())
    if pegel < 0:
        print(f"{Y}  '{ACTIVE_ALSA_DEVICE}' ist belegt oder aus — "
              f"ich suche ein anderes Mikrofon.{RST}", flush=True)
        mikrofon_ersatz_suchen()
        return
    if pegel < PEGEL_STUMM:
        # NICHT wechseln. Beim Start spricht niemand — Stille ist der
        # Normalfall, kein Fehler. Am 13.10.2026 hat COMTUX genau hier
        # unnoetig umgestellt: das eingestellte Interface war einfach
        # ruhig, und gewonnen hat das lauteste GRUNDRAUSCHEN (ein
        # einfaches USB-Mikrofon mit 0.014) statt des guten Mikrofons.
        # Gesprochen wurde das auch noch, direkt nach der Begruessung.
        #
        # Ein ruhiges Mikrofon ist kein kaputtes. Entschieden wird erst,
        # wenn jemand spricht — dafuer sorgt mikrofon_besser_suchen()
        # nach 45 Sekunden ohne ein einziges Wort.
        print(f"{DIM}  Noch still auf '{ACTIVE_ALSA_DEVICE}' "
              f"(Pegel {pegel:.5f}) — das ist beim Start normal.{RST}",
              flush=True)
        return
    _k = aktiver_kanal()
    print(f"{G}  Mikrofon liefert Signal: {ACTIVE_ALSA_DEVICE}"
          f"{f', Eingang {_k}' if _k > 1 else ''} "
          f"(Pegel {pegel:.4f}){RST}", flush=True)


def alle_programme_schliessen(gui=None) -> bool:
    """
    Schliesst alle offenen Programmfenster — mit Ausnahmen, siehe
    _SCHUTZ_STANDARD. Waehlt den Weg nach Sitzungstyp.
    """
    schutz = _schutzliste()
    if _ist_wayland():
        zu, geschont = _kwin_fenster_schliessen(schutz)
    else:
        zu, geschont = _xdotool_fenster_schliessen(schutz)

    for t in zu:
        print(f"  ✕ {t[:70]}", flush=True)
    if geschont:
        print(f"{W}  Stehen bleiben: "
              f"{', '.join(g[:40] for g in geschont)}{RST}", flush=True)

    anzahl = len(zu)
    if anzahl == 0:
        rede = "Es war nichts zu schliessen."
    elif anzahl == 1:
        rede = "Ein Programm geschlossen."
    else:
        rede = f"{anzahl} Programme geschlossen."
    speak(rede)
    if gui:
        gui_spaeter(gui, gui.set_status, rede, "#ff9900")
        gui_spaeter(gui, gui.add_log, f"✕ {rede}")
    return True


_pending_text: dict = {}        # cmd_exec -> urspruenglich gesprochener Satz (Prompt 05 Teil 3)
JA_WORTE = ("ja", "jawohl", "okay", "ok", "mach", "machen", "schliessen", "schließen",
            "bitte", "genau", "richtig", "los")
NEIN_WORTE = ("nein", "nicht", "abbrechen", "abbruch", "stopp", "stop", "lass")


def bestaetigung_antwort(text: str, gui=None) -> bool:
    """Prompt 05 Teil 3 (11.11.2026, Heikos Test 22:53): die Rueckfrage verlangte
    denselben Befehl noch einmal — Whisper schrieb beim zweiten Mal 'wiretisch'
    statt 'warentie', die Bestaetigung konnte nie klappen. Jetzt genuegt ein
    kurzes Ja ('ja', 'bitte schliessen', 'mach') oder Nein ('nein', 'abbrechen').
    True = Antwort verbraucht."""
    jetzt = time.time()
    offen = [(ts, k) for k, ts in _pending_dangerous.items() if jetzt - ts < DANGEROUS_CONFIRM_WINDOW]
    if not offen:
        return False
    worte = [w for w in re.split(r"[\s,;.!?]+", falte(text)) if w]
    if not worte or len(worte) > 4:
        return False
    key = max(offen)[1]
    if any(w in NEIN_WORTE for w in worte):
        _pending_dangerous.pop(key, None); _pending_text.pop(key, None)
        bestaetigung_schliessen()
        print(f"{Y}  Rueckfrage: abgebrochen ('{text}'){RST}", flush=True)
        speak("Abgebrochen.")                                     # VORLAEUFIG
        if gui:
            gui_spaeter(gui, gui.add_log, "Abgebrochen.")
        return True
    if all(w in JA_WORTE for w in worte):
        satz = _pending_text.get(key, "")
        _pending_dangerous[key] = jetzt                          # Fenster frisch
        print(f"{G}  Rueckfrage: bestaetigt mit '{text}' -> {satz or key}{RST}", flush=True)
        if satz:
            execute_command(satz, gui)                           # derselbe Weg, jetzt mit BESTAETIGT
        return True
    return False


def _bestaetigt(cmd_exec: str, klartext: str, gui=None, original: str = "") -> bool:
    """
    Doppelte Bestaetigung fuer gefaehrliche Befehle.

    True erst bei der zweiten Nennung innerhalb von 15 Sekunden — gleiche
    Logik und gleicher Speicher wie die Pruefung in execute_command, nur
    auch von den eigenen Handlern aus nutzbar.
    """
    jetzt = time.time()
    if jetzt - _pending_dangerous.get(cmd_exec, 0) < DANGEROUS_CONFIRM_WINDOW:
        _pending_dangerous.pop(cmd_exec, None)
        bestaetigung_schliessen()
        print(f"{R}  BESTÄTIGT: {cmd_exec}{RST}", flush=True)
        return True

    _pending_dangerous[cmd_exec] = jetzt
    if original:
        _pending_text[cmd_exec] = original                       # fuer die Ja-Antwort (Prompt 05 Teil 3)
    # Ab jetzt hoert COMTUX ohne Weckwort zu — siehe BESTAETIGUNG_BIS.
    bestaetigung_anfordern()
    # speak(f"Achtung! {klartext} erkannt. Bitte nochmal sagen zur Bestätigung.")   # bis 3.9.148
    speak(f"Achtung! {klartext} erkannt. Sag ja oder nein.")      # VORLAEUFIG
    print(f"{Y}  GEFÄHRLICHER BEFEHL: Bestätigung erforderlich für "
          f"'{cmd_exec}'{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.set_status, f"Bestätigung nötig: {klartext}",
                    "#ff4444")
        gui_spaeter(gui, gui.add_log, f"⚠ Bestätigung nötig: {klartext}")
    return False



def mikrofon_ansagen(gui=None) -> bool:
    """Sagt, welches Mikrofon gerade hoert — und was es sonst gaebe.

    WARUM: an diesem Rechner haengen vier Soundkarten, und welche davon
    COMTUX hoert, hat am 19.10.2026 dreimal gewechselt. Im Fenster steht
    es oben rechts — wer die Hand nicht an der Maus hat, konnte es nicht
    erfahren. Verlangt an dem Tag: "hey comtux, mit welchem Mikrofon bin
    ich verbunden, bei mehreren!"

    WIE: zuerst das aktive Geraet, dann der Kanal (bei einem
    mehrkanaligen Interface entscheidend — Heikos Mikrofon haengt auf
    Kanal 4 von 18), und zum Schluss, was sonst zur Wahl steht. Die
    Liste kommt aus pipewire_eingaenge(), wird also bei jeder Frage neu
    gelesen: ein eben erst eingestecktes Geraet ist sofort dabei.
    """
    name = (ACTIVE_AUDIO_DEVICE_NAME
            or _PW_BESCHREIBUNG.get(ACTIVE_PW_QUELLE)
            or ACTIVE_PW_QUELLE or "").strip()
    if not name:
        return ansage("Ich weiss gerade nicht, welches Mikrofon ich "
                      "hoere.", gui)

    satz = f"Ich hoere ueber {geraetename_kuerzen(name)}"
    if ACTIVE_PW_KANAELE > 1:
        satz += f", Kanal {aktiver_kanal() or 1} von {ACTIVE_PW_KANAELE}"
    satz += "."

    # Was sonst da ist — aber nur, wenn es wirklich eine Wahl gibt.
    try:
        andere = [_PW_BESCHREIBUNG.get(q) or q.split(".")[1] if "." in q
                  else q for q, _hw, _k in pipewire_eingaenge()
                  if (_PW_BESCHREIBUNG.get(q) or q) != name]
    except Exception:
        andere = []
    if andere:
        satz += (f" Daneben haengt noch {andere[0]}." if len(andere) == 1
                 else f" Daneben haengen noch {len(andere)} weitere: "
                      f"{', '.join(andere[:3])}.")

    print(f"{G}  Mikrofon: {satz}{RST}", flush=True)
    if gui:
        # gui_spaeter(gui, gui.add_log, f"🎤 {satz[:120]}")   # bis 3.9.136
        gui_spaeter(gui, gui.add_log, f"🎤 {satz}")
    # speak(), nicht ansage(): es ist eine Antwort auf eine Frage.
    speak(satz)
    return True


def wetter_sagen(tag: str = "heute", text: str = "", gui=None) -> bool:
    """
    Sagt das Wetter an. tag = "heute" oder "morgen".

    Die Abfrage steckt in comtux_ollama._get_weather (wttr.in) und laeuft
    ohne LLM — die Wetterbefehle funktionieren also auch, wenn Ollama
    aus ist oder das Modell fehlt. Import erst hier, weil comtux_ollama.py
    optional ist.
    """
    try:
        from comtux_ollama import _get_weather, OllamaParser
    except Exception:
        speak("Fuer das Wetter fehlt das Modul comtux underscore ollama.")
        if gui:
            gui_spaeter(gui, gui.set_status, "comtux_ollama.py fehlt", "#ff4444")
        return True

    ort = OllamaParser._stadt(text) if text else ""
    if gui:
        gui_spaeter(gui, gui.set_status, "Hole Wetter...", "#4a9eff")
    # Prompt 05 Teil 4: mehrere Tage nacheinander, jeder Tag mit Namen davor.
    _mehrtage = {"drei_tage": (("heute", "Heute"), ("morgen", "Morgen"), ("uebermorgen", "Uebermorgen")),
                 "zwei_tage": (("morgen", "Morgen"), ("uebermorgen", "Uebermorgen"))}
    try:
        if tag in _mehrtage:
            teile = []
            for _t, _name in _mehrtage[tag]:
                _r = _get_weather(ort, _t)
                teile.append(_r if _r.lower().startswith(_name.lower()) else f"{_name}: {_r}")
            rede = " ".join(teile)
        else:
            rede = _get_weather(ort, tag)
    except Exception as e:
        print(f"{R}  Wetterabfrage fehlgeschlagen: {e}{RST}", flush=True)
        rede = "Das Wetter konnte ich nicht abrufen."

    print(f"{G}  Wetter ({tag}): {rede}{RST}", flush=True)
    speak(rede)
    if gui:
        gui_spaeter(gui, gui.set_status, rede[:40], "#00ff88")
        # gui_spaeter(gui, gui.add_log, f"☁ {rede[:120]}")   # bis 3.9.136
        gui_spaeter(gui, gui.add_log, f"☁ {rede}")
    return True


def sozial_entwurf(text: str, gui=None) -> bool:
    """Macht aus dem gesprochenen Satz einen Beitrags-ENTWURF.

    Gibt True zurueck, wenn der Satz ein Entwurfs-Befehl war (auch wenn
    er abgelehnt wurde) — dann ist execute_command fertig. False heisst:
    war keiner, bitte normal weitersuchen.

    Veroeffentlicht wird hier nichts und kann hier nichts. Der Weg endet
    an der Warteschlange von Sozial_Multitux; die Freigabe ist ein
    eigener Weg, den comtux_sozial.py nicht kennt. Der Grund steht dort
    oben: Whisper verhoert sich, und ein Beitrag im Internet laesst sich
    nicht zuruecknehmen wie ein versehentlich gestartetes Programm.

    Import erst hier, weil comtux_sozial.py optional ist — dieselbe
    Regel wie bei comtux_ollama.py in wetter_sagen().
    """
    try:
        import comtux_sozial
    except Exception:
        # Ohne das Modul ist "poste auf mastodon ..." kein Befehl. Nicht
        # sprechen und False zurueckgeben waere falsch — dann suchte
        # execute_command im diktierten Text nach Programmnamen.
        if any(enthaelt(w, text) for w in ("poste", "posten", "beitrag auf",
                                           "entwurf fuer", "entwurf auf")):
            speak("Fuer soziale Beitraege fehlt das Modul "
                  "comtux underscore sozial.")
            if gui:
                gui_spaeter(gui, gui.set_status,
                            "comtux_sozial.py fehlt", "#ff4444")
            return True
        return False

    zerlegt = comtux_sozial.satz_zerlegen(text)
    if not zerlegt:
        return False

    plattform, inhalt = zerlegt
    brauchbar, grund = comtux_sozial.inhalt_pruefen(inhalt)
    if not brauchbar:
        print(f"{Y}  Entwurf fuer {plattform} nicht angelegt: {grund}{RST}",
              flush=True)
        speak(grund)
        if gui:
            gui_spaeter(gui, gui.set_status, f"Entwurf unklar ({plattform})",
                        "#ff9900")
        return True

    if gui:
        gui_spaeter(gui, gui.set_status, f"Entwurf fuer {plattform}...",
                    "#4a9eff")

    erfolg, weg = comtux_sozial.entwurf_anlegen(
        plattform, inhalt, headless=HEADLESS_MODE)

    if not erfolg:
        print(f"{R}  Entwurf fuer {plattform} fehlgeschlagen: {weg}{RST}",
              flush=True)
        speak(f"Der Entwurf ging nicht. {weg}")
        if gui:
            gui_spaeter(gui, gui.set_status, "Entwurf fehlgeschlagen",
                        "#ff4444")
            gui_spaeter(gui, gui.add_log, f"✕ Entwurf {plattform}: {weg}")
        return True

    # Ausdruecklich sagen, dass nichts veroeffentlicht wurde. Wer den
    # Rechner blind bedient, muss hoeren koennen, was passiert ist —
    # "gespeichert" allein liesse offen, ob der Beitrag schon draussen
    # ist.
    print(f"{G}  Entwurf fuer {plattform} ({weg}): "
          f"'{inhalt[:70]}'{RST}", flush=True)
    speak(f"Entwurf fuer {plattform} gespeichert. "
          f"Veroeffentlicht ist noch nichts — das machst du in "
          f"Sozial Multitux.")
    if gui:
        gui_spaeter(gui, gui.set_status, f"Entwurf: {plattform}", "#00ff88")
        # gui_spaeter(gui, gui.add_log, f"✎ {plattform}: {inhalt[:100]}")   # bis 3.9.136
        gui_spaeter(gui, gui.add_log, f"✎ {plattform}: {inhalt}")
    return True


def kalender_sagen(gui=None) -> bool:
    """Liest die heutigen Termine und Aufgaben vor.

    Vollstaendig, nicht gekuerzt: wer nach seinen Terminen fragt, will
    alle hoeren. Ein "und drei weitere" waere genau die Information, die
    fehlt.

    Import erst hier, weil comtux_kalender.py optional ist — die
    Bibliothek caldav zieht lxml und icalendar mit. Dieselbe Regel wie
    bei comtux_ollama.py in wetter_sagen().
    """
    try:
        import comtux_kalender
    except Exception:
        speak("Fuer den Kalender fehlt das Modul comtux underscore "
              "kalender.")
        if gui:
            gui_spaeter(gui, gui.set_status, "comtux_kalender.py fehlt",
                        "#ff4444")
        return True

    if gui:
        gui_spaeter(gui, gui.set_status, "Hole Termine...", "#4a9eff")

    try:
        ok, satz = comtux_kalender.ansage()
    except Exception as e:
        # Eine Serverantwort kann Adresse und Benutzernamen enthalten.
        # Die geht ins Protokoll, nicht ueber den Lautsprecher in den
        # Raum.
        print(f"{R}  Kalenderfehler: {type(e).__name__}: {e}{RST}",
              flush=True)
        speak("Beim Kalender ist etwas schiefgegangen.")
        if gui:
            gui_spaeter(gui, gui.set_status, "Kalenderfehler", "#ff4444")
        return True

    farbe = "#00ff88" if ok else "#ff9900"
    print(f"{G if ok else Y}  Kalender: {satz}{RST}", flush=True)
    speak(satz)
    if gui:
        gui_spaeter(gui, gui.set_status, satz[:40], farbe)
        # gui_spaeter(gui, gui.add_log, f"🗓 {satz[:200]}")   # bis 3.9.136
        gui_spaeter(gui, gui.add_log, f"🗓 {satz}")
    return True


def sozial_stand(gui=None) -> bool:
    """Sagt, wie viele Entwuerfe auf Freigabe warten."""
    try:
        import comtux_sozial
    except Exception:
        speak("Fuer soziale Beitraege fehlt das Modul "
              "comtux underscore sozial.")
        return True

    satz = comtux_sozial.rueckmeldung(headless=HEADLESS_MODE)
    if not satz:
        # Das Backend laeuft nicht. Nicht "keine Entwuerfe" sagen — es
        # koennten welche liegen, nur fragt gerade niemand ab.
        satz = ("Sozial Multitux antwortet nicht. "
                "Starte es mit dem Befehl sozial multitux.")
        farbe = "#ff9900"
    else:
        farbe = "#00ff88"
    print(f"{G}  {satz}{RST}", flush=True)
    speak(satz)
    if gui:
        gui_spaeter(gui, gui.set_status, satz[:40], farbe)
        gui_spaeter(gui, gui.add_log, f"✎ {satz}")
    return True


# Woerter, die um einen Befehl herum stehen duerfen, ohne ihn zu einem
# Diktat zu machen: Anreden, Hoeflichkeit, Artikel, Verben des Startens.
BEFEHL_BEIWORT = {
    "starte", "start", "starten", "oeffne", "öffne", "oeffnen", "öffnen",
    "zeige", "zeig", "mach", "machen", "auf", "los", "fahre", "hoch",
    "bitte", "mal", "doch", "jetzt", "gleich", "kurz", "schnell",
    "der", "die", "das", "den", "dem", "ein", "eine", "einen", "einem",
    "programm", "app", "anwendung", "player", "fenster", "neu", "neues",
    "und", "mir", "uns", "dir", "ich", "du", "will", "moechte", "möchte",
    # Fragewoerter: ohne sie waere "wie wird das wetter morgen" kein
    # Befehl mehr, und das ist einer.
    "wie", "was", "wann", "wo", "wird", "ist", "sind", "steht", "heute",
    "alle", "alles", "am", "in", "im", "fuer", "für", "zu", "es",
    # Heikos Test 11.11.2026, 23:20: "welches mikrofon hoerst du gerade ab?"
    # fiel an "gerade" und "ab" durch — beides sagt nichts Eigenes.
    "gerade", "ab", "denn", "eigentlich", "noch",
    # Aus dem Sprachtest vom 11.10.2026: "musik stumm schalten" und
    # "musik anhalten" fielen durch, weil "musik" als fremdes Wort zaehlte.
    # Niemand sagt nur "stumm" — gesagt wird, WAS stumm werden soll.
    "musik", "ton", "lied", "titel", "song", "wiedergabe",
    # Aus dem Sprachtest vom 16.10.2026: "schaltet den pc auf
    # suspend." wurde verworfen ("das war ein Satz, kein Befehl"),
    # weil nach Abzug des Alias "suspend" die Woerter "schaltet" und
    # "pc" als fremd zaehlten — zwei, und erlaubt ist eines.
    # Beide sagen aber genau das Gegenteil von "Diktat": "schalte"
    # ist ein Imperativ, und "pc" benennt, WAS geschaltet werden
    # soll. Die Schranke selbst bleibt unangetastet; sie haelt den
    # Radiotext, und das ist in tests/test_radio_filter.py gemessen.
    "schalte", "schaltet", "schalten", "schalt",
    "pc", "rechner", "computer", "laptop", "notebook", "system",
}


# ==============================================================================
# WhatsApp: Whatsie, und was zu tun ist, wenn es die Seite nicht laedt
# ==============================================================================
# Im Betrieb gemeldet (11.10.2026):
#
#   net::ERR_NO_SUPPORTED_PROXIES
#   Failed to read localStorage property: Storage is disabled inside data URLs
#
# Der zweite Fehler ist nur die Folge des ersten: Whatsie zeigt nach dem
# gescheiterten Laden eine interne data:-Fehlerseite, und deren Skript
# greift auf localStorage zu — in einer data:-URL ist der gesperrt.
#
# Die Ursache steckt NICHT in Umgebungsvariablen. Nachgesehen: weder in
# der Sitzung, noch in /etc/environment, noch in der systemd-Umgebung,
# noch im Flatpak-Sandkasten ist ein Proxy gesetzt.
#
# Sie steckt in Whatsies eigener Konfiguration
# (~/.var/app/com.ktechpit.whatsie/config/ktechpit/whatsie.conf):
#
#   [proxy]
#   mode=2
#   type=1
#
# Aus den Oberflaechentexten im Programm selbst: mode 0 ist "No proxy
# (direct)", 1 "following system configuration", 2 "Manual". type 1 ist
# in Qt QNetworkProxy::Socks5Proxy. Eingestellt ist also ein manueller
# SOCKS5-Proxy — und proxy/host sowie proxy/port fehlen in der Datei
# vollstaendig. Daraus kann QtWebEngine keinen brauchbaren Proxy bauen.
#
# Behoben wird das in Whatsie, nicht in COMTUX: Einstellungen → Network
# proxy → "No proxy (direct)". Oder in der Datei mode=0 setzen, waehrend
# Whatsie GESCHLOSSEN ist — es schreibt die Datei beim Beenden neu und
# wirft eine Aenderung sonst weg.
#
# Was COMTUX dazu beitragen kann, und hier tut:
#
#   1. Den Fehler VORHER erkennen. Die Konfiguration ist lesbar, und
#      "manueller Proxy ohne Host" ist eindeutig kaputt. Dann startet
#      COMTUX Whatsie nicht in einen leeren Bildschirm, sondern sagt,
#      was los ist.
#   2. Keine Proxy-Variablen in den Sandkasten durchlassen. Auf diesem
#      Rechner ist keine gesetzt, auf einem anderen kann es anders sein.
#   3. Einen Rueckfallweg anbieten: WhatsApp Web im Browser. Das ist
#      ohnehin die stabilere Variante, weil die Anmeldung erhalten
#      bleibt.
#   4. In jedem Fall sprechen. Ein leeres Fenster ist fuer jemanden, der
#      den Bildschirm nicht sieht, kein Hinweis.

WHATSIE_ID = "com.ktechpit.whatsie"
WHATSIE_CONF = os.path.expanduser(
    "~/.var/app/com.ktechpit.whatsie/config/ktechpit/whatsie.conf")
WHATSAPP_WEB_SKRIPT = os.path.expanduser("~/scripts/tools/Sozial_Multitux/"
                                         "whatsapp-app/whatsapp-app.sh")   # Hauptauftrag 8: kein fester Nutzerpfad

# Wie lange nach dem Start gewartet wird, bevor nachgesehen wird, ob
# Whatsie noch lebt. Ein Flatpak mit QtWebEngine braucht auf diesem
# Rechner rund drei Sekunden bis zum Fenster.
WHATSIE_PRUEFZEIT = 6


def whatsie_proxy_defekt() -> tuple:
    """Ist in Whatsie ein Proxy eingestellt, der nicht funktionieren kann?

    -> (True, Grund) oder (False, "")

    Gelesen wird nur. Geaendert wird hier nichts: die Datei gehoert
    Whatsie, und Whatsie schreibt sie beim Beenden neu.
    """
    if not os.path.isfile(WHATSIE_CONF):
        return (False, "")
    try:
        import configparser
        cp = configparser.ConfigParser()
        # Whatsie schreibt Werte mit Zeichen, die ConfigParser sonst als
        # Fortsetzung liest (@ByteArray(...) ueber mehrere Zeilen gibt es
        # nicht, aber Prozentzeichen in Geometrie-Werten schon).
        cp = configparser.RawConfigParser()
        cp.read(WHATSIE_CONF, encoding="utf-8")
        if not cp.has_section("proxy"):
            return (False, "")
        modus = cp.get("proxy", "mode", fallback="0").strip()
        host  = cp.get("proxy", "host", fallback="").strip().strip('"')
        if modus == "2" and not host:
            return (True, "In WhatsApp ist ein Proxy ohne Adresse "
                          "eingestellt.")
    except Exception as e:
        # Eine unlesbare Konfiguration ist kein Grund, den Start zu
        # verweigern — dann eben ohne Vorpruefung.
        print(f"{Y}  whatsie.conf nicht lesbar: {e}{RST}", flush=True)
    return (False, "")


def _whatsapp_web_ersatz(gui=None) -> bool:
    """Oeffnet WhatsApp Web im Browser. -> True wenn es losging."""
    if not os.access(WHATSAPP_WEB_SKRIPT, os.X_OK):
        return False
    print(f"{C}  Ersatzweg: {WHATSAPP_WEB_SKRIPT}{RST}", flush=True)
    subprocess.Popen([WHATSAPP_WEB_SKRIPT])
    if gui:
        gui_spaeter(gui, gui.add_log, "▶ WhatsApp Web im Browser")
    return True


def _whatsie_nachsehen(gui=None) -> None:
    """Lebt Whatsie noch? Laeuft in einem eigenen Thread.

    Im Erkennungs-Loop waere das Warten eine Pause, in der COMTUX nicht
    zuhoert. Darum hier — und gesprochen wird nur, wenn etwas schiefging.
    """
    import time as _t
    _t.sleep(WHATSIE_PRUEFZEIT)
    try:
        lebt = subprocess.run(["pgrep", "-x", "whatsie"],
                              capture_output=True, timeout=3).returncode == 0
    except Exception:
        return
    if lebt:
        return
    print(f"{R}  Whatsie ist nach {WHATSIE_PRUEFZEIT}s nicht mehr da{RST}",
          flush=True)
    if _whatsapp_web_ersatz(gui):
        speak("WhatsApp liess sich nicht oeffnen. Ich nehme stattdessen "
              "WhatsApp Web im Browser.")
        if gui:
            gui_spaeter(gui, gui.set_status, "WhatsApp Web (Ersatz)", "#ff9900")
    else:
        speak("WhatsApp liess sich nicht oeffnen.")
        if gui:
            gui_spaeter(gui, gui.set_status, "WhatsApp fehlgeschlagen", "#ff4444")


def whatsapp_starten(cmd_exec: str, gui=None) -> bool:
    """Startet Whatsie — oder sagt, warum das nichts bringt.

    Gibt immer True zurueck: der Befehl war erkannt.
    """
    defekt, grund = whatsie_proxy_defekt()
    if defekt:
        # Nicht in einen leeren Bildschirm starten. Der Fehler ist
        # bekannt und die Ursache benennbar.
        print(f"{Y}  Whatsie-Proxy unbrauchbar — {grund}{RST}", flush=True)
        if _whatsapp_web_ersatz(gui):
            speak(f"{grund} Darum nehme ich WhatsApp Web im Browser.")
            if gui:
                gui_spaeter(gui, gui.set_status, "WhatsApp Web (Ersatz)",
                            "#ff9900")
                gui_spaeter(gui, gui.add_log, f"⚠ {grund}")
        else:
            speak(f"{grund} Bitte in den Einstellungen von WhatsApp auf "
                  f"kein Proxy stellen.")
            if gui:
                gui_spaeter(gui, gui.set_status, "WhatsApp: Proxy kaputt",
                            "#ff4444")
        return True

    if is_app_running(cmd_exec):
        speak("WhatsApp laeuft bereits")
        if gui:
            gui_spaeter(gui, gui.set_status, "Bereits offen: WhatsApp",
                        "#ff9900")
        return True

    speak("Starte WhatsApp")
    if gui:
        gui_spaeter(gui, gui.set_status, "Starte: WhatsApp", "#4a9eff")
        gui_spaeter(gui, gui.add_log, "▶ WhatsApp")
    subprocess.Popen(cmd_exec, shell=True)
    # Faellt es gleich wieder um, soll das nicht unbemerkt bleiben.
    Thread(target=_whatsie_nachsehen, args=(gui,),
           name="comtux-whatsie", daemon=True).start()
    return True


# ==============================================================================
# Musiksteuerung ueber playerctl
# ==============================================================================
# Vorher lief "playerctl play" durch den allgemeinen Zweig am Ende von
# execute_command(): subprocess.Popen(cmd, shell=True), ohne das
# Ergebnis anzusehen. Zwei Fehler auf einmal:
#
#   1. Gesprochen wurde "Starte musik play" — der Alias als Satz.
#   2. Schlug es fehl, blieb COMTUX stumm. Wer nicht auf den Bildschirm
#      sehen kann, weiss dann nicht, ob der Befehl angekommen ist.
#
# Dazu ein Verhalten von playerctl, das auf diesem Rechner gemessen
# wurde (11.10.2026):
#
#   playerctl -l      chromium.instance2859
#                     plasma-browser-integration
#   playerctl status  Stopped          <- der ERSTE Player
#
# Ohne "-p" nimmt playerctl den ersten Eintrag der Liste. Der war hier
# leer, waehrend der zweite einen pausierten Titel hielt
# ("50 Cent - Position of Power"). "spiele musik ab" tat deshalb nichts,
# obwohl ein Titel bereitlag — genau der gemeldete Fehler.
#
# Darum wird der Player jetzt ausgewaehlt, nicht geraten: wer einen
# Titel hat, bekommt den Befehl.

# Lautstaerke zaehlt zur Wiedergabe: diese Befehle duerfen nicht in der
# Programm-Suche des Smart-Schliessens landen ("stumm" neben "stoppe").
# ==============================================================================
# Wenn kein Musikprogramm antwortet: fragen, nicht raten
# ==============================================================================
# Im Sprachtest vom 11.10.2026 kam auf "spiele musik ab":
#
#   Musik (play): plasma browser integration hat die Wiedergabe nicht
#                 gestartet. Status Paused.
#
# Sachlich richtig — es lief wirklich kein Musikplayer. Der einzige Eintrag
# auf dem Bus mit Titel war "Live - Frigate", also ein Kamerastream in einem
# Chromium-Tab; ein Livestream laesst sich nicht fortsetzen. Unbrauchbar war
# die Antwort trotzdem: "plasma browser integration" ist nicht aussprechbar,
# und sie sagt nicht, was zu tun ist.
#
# Jetzt fragt COMTUX nach einer Quelle, statt eine auszuwaehlen. Welcher
# Dienst gespielt wird, entscheidet der Mensch — nicht das Programm.
MUSIK_QUELLEN = {
    "__musik_spotify__": ("Spotify",       "https://open.spotify.com"),
    "__musik_youtube__": ("YouTube Music", "https://music.youtube.com"),
    "__musik_deezer__":  ("Deezer",        "https://www.deezer.com"),
}

# Der Browser-Proxy von Plasma meldet JEDE Medienwiedergabe im Browser —
# auch einen Kamerastream. Als Musikplayer ist er die schlechteste Wahl und
# steht deshalb hinten, wenn ein echter Player daneben pausiert.
# Player, die zuletzt drankommen. Verglichen wird der KURZE Name —
# alles vor dem ersten Punkt, genau wie in _player_klartext().
#
# kdeconnect kam am 24.10.2026 dazu. Heiko sagte "spiel musik ab", und
# im Protokoll stand "Musik laeuft auf dem Handy. Brothers of Asgaard";
# seine Rueckfrage zwei Saetze spaeter: "wieso laeuft musik auf dem
# handy jetzt? verstehe ich nicht." COMTUX laeuft auf dem PC, die Musik
# gehoert auf den PC — das Handy nur, wenn sonst nichts da ist oder
# jemand es ausdruecklich nennt.
#
# Dass der Vergleich den kurzen Namen nimmt, ist kein Schoenheitsfehler:
# auf dem Bus heisst der Player
# "kdeconnect.mpris_07e8102b85f64e09b537754c26886f19". Ein exakter
# Vergleich haette den Eintrag wirkungslos gelassen — und dieselbe Falle
# gilt fuer jeden Player mit Instanznummer.
MUSIK_PLAYER_NACHRANG = ("plasma-browser-integration",)


def musik_nachrang(name: str) -> int:
    """0 = normal, 1 = kommt zuletzt dran. Fuer die Spielerwahl."""
    kurz = str(name or "").split(".")[0].lower()
    return 1 if kurz in MUSIK_PLAYER_NACHRANG else 0


# Player, die NUR auf ausdrueckliche Nennung drankommen — und die
# Woerter, mit denen man sie nennt.
#
# Anlass (24.10.2026, 12:47): Heiko sagte "spiel musik ab", und COMTUX
# startete die Wiedergabe auf seinem HANDY ("Musik laeuft auf dem
# Handy. Brothers of Asgaard"). Seine Rueckfrage, selbst ins Mikrofon
# gesprochen: "wieso laeuft musik auf dem handy jetzt? verstehe ich
# nicht."
#
# Nachrang allein reichte dafuer nicht, und das war der zweite Anlauf:
# ist zufaellig kein anderer Player auf dem Bus, gewinnt das Handy auch
# als Letzter. Heikos Vorgabe ist schaerfer — "spiel musik" und "musik
# stopp" betreffen IMMER nur Player auf dem PC, das Handy nur auf
# Zuruf. COMTUX laeuft auf dem PC; was dort niemand hoert, soll es
# nicht steuern.
#
# Die Woerter sind die, die man spricht, nicht die vom Bus: niemand
# sagt "kdeconnect.mpris_07e8102b85f64e09b537754c26886f19". Dass
# _player_klartext() denselben Player seit dem 19.10.2026 nach "dem
# Handy" uebersetzt, ist die Gegenrichtung derselben Zuordnung.
MUSIK_NUR_AUF_WUNSCH = {
    "kdeconnect": ("handy", "telefon", "smartphone", "kdeconnect"),
}


def musik_nur_auf_wunsch(name: str, wunsch: str = "") -> bool:
    """Muss dieser Player ausdruecklich genannt werden? True = ausblenden.

    False heisst: er darf mitspielen — entweder weil er ohnehin auf dem
    PC laeuft, oder weil er genannt wurde.
    """
    kurz = str(name or "").split(".")[0].lower()
    woerter = MUSIK_NUR_AUF_WUNSCH.get(kurz)
    if not woerter:
        return False
    gefaltet = falte(wunsch or "")
    return not any(falte(w) in gefaltet for w in woerter)

# Bewusst OHNE Abfrage-Modus. Ein Fenster "warte auf Antwort" wuerde
# genau die Befehle schlucken, die waehrenddessen gebraucht werden —
# play, naechster Titel, stop, zurueck. Die drei Dienste sind deshalb
# gewoehnliche Befehle und gelten immer, nicht nur nach der Frage.
#
# Und der wichtigste Punkt dabei, im Betrieb gesagt: "weil keine Maus da
# ist zu klicken". Spotify, YouTube und Deezer oeffnen eine Seite — dort
# muss jemand einen Titel anklicken, sonst spielt nichts. Fuer eine
# Sprachsteuerung ist das der falsche Weg herum.
#
# Darum ist der erste Weg der lokale Ordner: VLC startet damit sofort und
# spielt, ohne Klick. Danach laeuft alles ueber MPRIS, also per Sprache —
# naechster Titel, Pause, zurueck. Die Webdienste bleiben daneben
# erreichbar fuer den, der sie ausdruecklich will; dann sagt COMTUX auch,
# dass dort geklickt werden muss.
# Beide Schreibweisen, immer. Linux legt den Ordner je nach Spracheinstellung
# als "Music" oder als "Musik" an — bei einer deutschen Installation das eine,
# bei einer englischen das andere, und auf einem gewachsenen System liegen
# beide da. VLC bekommt deshalb alle, die es gibt, nicht nur den ersten.
MUSIK_ORDNER_STANDARD = ["~/Music", "~/Musik"]

# OHNE .wav — und das ist kein Versehen. Im Betrieb lagen in ~/Musik 4885
# wav-Dateien, davon praktisch alle Bitwig- und DrumGizmo-Samples: einzelne
# Drum-Schlaege von einer halben Sekunde. Eine Wiedergabeliste daraus ist
# keine Musik. Echte Titel waren es 269 (mp3, ogg, m4a). Wer wav wirklich
# als Musik hoert, traegt die Endung in config.json unter musik_endungen
# nach.
MUSIK_DATEI_ENDUNGEN = (".mp3", ".flac", ".ogg", ".opus", ".m4a", ".aac",
                        ".wma", ".mp2", ".mka")

# Obergrenze fuer die Wiedergabeliste. Schuetzt vor dem Fall, dass jemand
# den halben Rechner als Musikordner eintraegt.
MUSIK_LISTE_MAX = 5000
MUSIK_LISTE_DATEI = "~/.cache/comtux/musik.m3u"


def _musik_endungen() -> tuple:
    """Welche Endungen gelten als Musik? (config.json -> musik_endungen)"""
    roh = APPCONFIG.get("musik_endungen")
    if isinstance(roh, (list, tuple)) and roh:
        return tuple("." + str(e).lower().lstrip(".") for e in roh)
    return MUSIK_DATEI_ENDUNGEN


def _hat_musik(ordner: str) -> bool:
    """Liegt in diesem Baum ueberhaupt eine Musikdatei?"""
    endungen = _musik_endungen()
    for _wurzel, _dirs, dateien in os.walk(ordner):
        if any(d.lower().endswith(endungen) for d in dateien):
            return True
    return False


def _musik_liste_schreiben(ordner: list) -> tuple:
    """Sammelt die Musikdateien in eine m3u. -> (Pfad der Liste, Anzahl).

    Warum eine Liste und nicht einfach der Ordner: VLC bekam vorher die
    Ordner selbst mit --recursive=expand und versuchte daraufhin JEDE
    Datei darin zu oeffnen. In ~/Musik lagen aber 7864 .scl, 4210 .py,
    3592 .bwpreset, Binaerdateien und Videos — ein ganzer Arbeitsbaum.
    Das Ergebnis im Protokoll vom 11.10.2026 waren hunderte Zeilen

        libdvdread: Can't seek to block 3024130691

    weil VLC Binaermuell als DVD zu lesen versuchte. Und solange es daran
    hing, meldete es keinen Titel — damit fiel es aus der Playerwahl, und
    "pause" landete beim Kamerastream im Browser, der brav Erfolg meldete,
    waehrend die Musik weiterlief.

    Mit einer m3u sieht VLC nur Musik.
    """
    endungen = _musik_endungen()
    gefunden = []
    for basis in ordner:
        for wurzel, _dirs, dateien in os.walk(basis):
            for d in sorted(dateien):
                if d.lower().endswith(endungen):
                    gefunden.append(os.path.join(wurzel, d))
                    if len(gefunden) >= MUSIK_LISTE_MAX:
                        break
            if len(gefunden) >= MUSIK_LISTE_MAX:
                break
        if len(gefunden) >= MUSIK_LISTE_MAX:
            break

    if not gefunden:
        return ("", 0)

    liste = os.path.expanduser(MUSIK_LISTE_DATEI)
    os.makedirs(os.path.dirname(liste), exist_ok=True)
    with open(liste, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for pfad in gefunden:
            f.write(pfad + "\n")
    return (liste, len(gefunden))


def _musik_ordner() -> list:
    """Die Ordner mit der eigenen Musik — [] wenn keiner Dateien hat.

    Einstellbar in config.json unter musik_ordner; dort darf ein Pfad
    oder eine Liste stehen. Dazu kommen immer ~/Music und ~/Musik.

    Zurueck kommen alle vorhandenen Ordner, aber nur, wenn in mindestens
    einem wirklich Musik liegt. Sonst startet VLC mit einer leeren
    Wiedergabeliste — das war der stumme Fall, den es hier nicht mehr
    geben soll.
    """
    roh = APPCONFIG.get("musik_ordner") or []
    if isinstance(roh, str):
        roh = [roh]
    ordner, gesehen = [], set()
    for eintrag in list(roh) + MUSIK_ORDNER_STANDARD:
        pfad = os.path.realpath(os.path.expanduser(str(eintrag)))
        if pfad in gesehen or not os.path.isdir(pfad):
            continue
        gesehen.add(pfad)
        ordner.append(pfad)
    return ordner if any(_hat_musik(o) for o in ordner) else []


LAUTSTAERKE_CMDS = {
    "pactl set-sink-volume @DEFAULT_SINK@ +10%",
    "pactl set-sink-volume @DEFAULT_SINK@ -10%",
    "pactl set-sink-volume @DEFAULT_SINK@ 100%",
    "pactl set-sink-mute @DEFAULT_SINK@ toggle",
    "pactl set-sink-mute @DEFAULT_SINK@ 0",
}

# Was der Befehl bedeutet — fuer die Rueckmeldung und fuer die
# Entscheidung, ob vorher die Stummschaltung weg muss.
LAUTSTAERKE_AKTIONEN = {
    "pactl set-sink-volume @DEFAULT_SINK@ +10%":  "lauter",
    "pactl set-sink-volume @DEFAULT_SINK@ -10%":  "leiser",
    "pactl set-sink-volume @DEFAULT_SINK@ 100%":  "normal",
    "pactl set-sink-mute @DEFAULT_SINK@ toggle":  "umschalten",
    "pactl set-sink-mute @DEFAULT_SINK@ 0":       "ton_ein",
}

MUSIK_AKTIONEN = {
    "playerctl play":     ("play",     "Musik laeuft."),
    "playerctl pause":    ("pause",    "Pause."),
    "playerctl next":     ("next",     "Naechster Titel."),
    "playerctl previous": ("previous", "Vorheriger Titel."),
    "playerctl stop":     ("stop",     "Musik aus."),
}

# playerctl spricht ueber DBus. Haengt ein Player, haengt die Antwort —
# und der Mensch wartet. Drei Sekunden sind genug fuer eine lokale
# DBus-Runde.
MUSIK_ZEITGRENZE = 3


def _playerctl(*args) -> tuple:
    """Ruft playerctl auf. -> (Rueckgabecode, Ausgabe, Fehlertext).

    Code -1 heisst: playerctl fehlt oder hat nicht geantwortet.
    """
    try:
        r = subprocess.run(["playerctl", *args], capture_output=True,
                           text=True, timeout=MUSIK_ZEITGRENZE)
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except FileNotFoundError:
        return -1, "", "playerctl fehlt"
    except subprocess.TimeoutExpired:
        return -1, "", "playerctl hat nicht geantwortet"
    except Exception as e:
        return -1, "", str(e)


def _player_name(roh: str) -> str:
    """"chromium.instance2859" -> "chromium" — fuer die Sprachausgabe."""
    return str(roh or "").split(".")[0].replace("-", " ").strip()


# Wie lange auf das Anlaufen der Wiedergabe gewartet wird, und in welchen
# Schritten. Der Anlass steht im Protokoll vom 11.10.2026:
#
#   Musik (play): kdeconnect hat die Wiedergabe nicht gestartet. Status Paused.
#
# Gesteuert wurde Spotify auf dem Handy, durchgereicht von KDE Connect. Der
# Befehl geht dort ueber das Netz zum Telefon, das Telefon startet, und erst
# die naechste Statusmeldung kommt zurueck. Ein einziges "status" direkt nach
# dem "play" fragt zu fruueh und meldet den alten Wert.
MUSIK_PLAY_WARTEN_S = 1.8
MUSIK_PLAY_SCHRITT_S = 0.3


def _musik_kandidaten(wunsch: str = "") -> list:
    """Alle Player, die etwas geladen haben -> [(Name, Status, Titel), ...].

    Sortiert: wer schon spielt zuerst, dann die pausierten mit Titel. Wenn
    keiner etwas geladen hat, der erste der Liste ohne Titel — damit der
    Befehl irgendwo ankommt und die Rueckmeldung ehrlich bleibt.
    """
    rc, aus, _ = _playerctl("-l")
    spieler = [z.strip() for z in aus.splitlines() if z.strip()]
    if rc != 0 or not spieler:
        return []

    # Das Handy fliegt hier heraus, wenn es niemand genannt hat —
    # NICHT erst bei der Sortierung. Nachrang allein half nicht: ist
    # zufaellig kein anderer Player auf dem Bus, gewinnt es auch als
    # Letzter, und genau das passierte am 24.10.2026 um 12:47.
    spieler = [n for n in spieler if not musik_nur_auf_wunsch(n, wunsch)]
    if not spieler:
        return []

    spielt, pausiert = [], []
    for name in spieler:
        _, status, _ = _playerctl("-p", name, "status")
        if status not in ("Playing", "Paused"):
            continue
        _, titel, _ = _playerctl("-p", name, "metadata", "title")
        # Ein Player mit Status "Playing" zaehlt AUCH ohne Titel. Das war
        # ein Fehler mit Folgen, gemessen am 11.10.2026: VLC hing beim
        # Einlesen und meldete keinen Titel, fiel damit aus der Liste —
        # und "pause" ging an den Kamerastream im Browser, der Erfolg
        # meldete, waehrend die Musik weiterspielte. Der Status ist das
        # verlaesslichere Merkmal; der Titel ist nur schoener zu sagen.
        if status == "Playing":
            spielt.append((name, status, titel))
        elif titel:
            pausiert.append((name, status, titel))

    # Der Plasma-Browser-Proxy nach hinten: er haelt im Betrieb auch
    # Kamerastreams, und die lassen sich nicht abspielen. Das Handy
    # ebenso — siehe MUSIK_PLAYER_NACHRANG.
    def _nachrang(eintrag):
        return musik_nachrang(eintrag[0])

    spielt.sort(key=_nachrang)
    pausiert.sort(key=_nachrang)

    if spielt or pausiert:
        liste = spielt + pausiert
        # Wer einen Player NENNT, meint ihn auch.
        #
        # Am 19.10.2026 gemeldet: "spiel musik auf vlc" — und COMTUX
        # spielte FreeTube ab. Sortiert wurde allein nach Status, der
        # gesprochene Wunsch kam darin nicht vor. Jetzt steht der
        # genannte Player vorn; ist er nicht auf dem Bus, bleibt es bei
        # der alten Reihenfolge, statt gar nichts zu tun.
        if wunsch:
            w = falte(wunsch)
            passt = [e for e in liste if falte(e[0].split(".")[0]) in w]
            if passt:
                return passt + [e for e in liste if e not in passt]
        return liste

    name = spieler[0]
    _, status, _ = _playerctl("-p", name, "status")
    return [(name, status, "")]


def _musik_player_waehlen() -> tuple:
    """Welcher Player bekommt den Befehl? -> (Name, Status, Titel).

    Gewaehlt wird der erste, der ueberhaupt etwas geladen hat: Status
    "Playing" oder "Paused" UND ein Titel. Erst wenn keiner das
    erfuellt, der erste der Liste — dann gibt es nichts Besseres.

    Ohne diese Wahl nimmt playerctl den ersten Eintrag, und das war im
    Betrieb regelmaessig eine leere Browser-Instanz.
    """
    kandidaten = _musik_kandidaten()
    return kandidaten[0] if kandidaten else ("", "", "")


# ==============================================================================
# Musik-Modus: waehrend Musik laeuft, hoert COMTUX nur auf Musikbefehle
# ==============================================================================
# Der Anlass, im Betrieb gemeldet: "Ich hoere gerade Musik — wenn Musik
# laeuft, sollte die Spracheingabe nicht ansprechen, ausser Musik aus,
# leiser, lauter, naechster Titel, vor und zurueck."
#
# Das Mikrofon hoert den Liedtext mit. Whisper transkribiert ihn, und
# jeder Satz daraus laeuft durch dieselbe Befehlserkennung wie ein
# gesprochener Befehl. Ein Lied mit dem Wort "Feuer" oder "Telefon"
# darin ist damit ein Befehl in Wartestellung — und bei einem Album
# laeuft das eine Stunde lang.
#
# Dagegen hilft kein besserer Filter: der Liedtext IST sprachlich
# einwandfrei. Was hilft, ist die Lage zu kennen. Laeuft Musik, kommt
# ohnehin fast nur Liedtext aus dem Mikrofon, und was ein Mensch dann
# sagen will, ist mit grosser Wahrscheinlichkeit ein Musikbefehl.
#
# Darum: waehrend ein Player spielt, fuehrt COMTUX nur noch die Befehle
# unten aus. Alles andere wird verworfen — nicht als Diktat abgelegt,
# nicht an das LLM gegeben, nicht in die Zwischenablage. Es wird nur
# protokolliert, damit nachvollziehbar bleibt, was durchgefallen ist.
#
# Abschaltbar ueber config.json -> musik_modus = false.

MUSIK_MODUS_ERLAUBT = {
    # Wiedergabe
    "playerctl play", "playerctl pause", "playerctl stop",
    "playerctl next", "playerctl previous",
    # Lautstaerke
    "pactl set-sink-volume @DEFAULT_SINK@ +10%",
    "pactl set-sink-volume @DEFAULT_SINK@ -10%",
    "pactl set-sink-volume @DEFAULT_SINK@ 100%",
    "pactl set-sink-mute @DEFAULT_SINK@ toggle",
    "pactl set-sink-mute @DEFAULT_SINK@ 0",
    # Ein Musikwunsch waehrend laufender Musik ist ein Wechselwunsch,
    # kein Liedtext.
    "__musik_wunsch__",
    # "Welches Mikrofon hoerst du?" ist eine FRAGE, keine Handlung —
    # sie startet nichts, schliesst nichts, aendert nichts. Am
    # 21.10.2026 lief sie in den Musik-Modus und wurde verworfen,
    # obwohl gerade dann interessiert, wo COMTUX zuhoert: wenn naemlich
    # Musik spielt und es einen trotzdem verstehen soll.
    "__mikrofon_welches__",
    # Dasselbe gilt fuer das Wetter, und aus demselben Grund. Am
    # 24.10.2026 stand im Protokoll woertlich:
    #     ♪ gesperrt: wie wird das wetter
    # Heiko hatte gefragt, COMTUX hat die Frage verworfen. Eine
    # Wetterfrage startet nichts, schliesst nichts, aendert nichts —
    # der Musik-Modus ist dafuer da, einen Liedtext nicht als
    # Befehlsstrom zu lesen, und "wie wird das wetter" ist keiner.
    # Gerade WAEHREND Musik laeuft ist die Frage sinnvoll: dann sitzt
    # man nicht am Bildschirm.
    "__wetter_heute__", "__wetter_morgen__",
    "__wetter_uebermorgen__", "__wetter_wochenende__",
    "__wetter_drei_tage__", "__wetter_zwei_tage__",
    # COMTUX selbst muss erreichbar bleiben. Wer die Steuerung nicht
    # mehr loswird, waehrend ein Album laeuft, sitzt in der Falle.
    #
    # ABER nur mit der langen Form, siehe MUSIK_MODUS_MEHRWORT unten.
    "__quit__", "__help__",
}

# Diese Befehle brauchen im Musik-Modus einen Alias aus MEHREREN
# Woertern. Ein einzelnes Wort genuegt nicht.
#
# Der Anlass steht im Protokoll vom 11.10.2026, 10:45:39. Waehrend Musik
# lief, erkannte Whisper der Reihe nach
#
#   "e- of either sane."      "of either same."      "beenden"
#
# — die ersten zwei sind erfundener Text aus der Musik, das dritte hat
# COMTUX abgeschaltet. "beenden" steht als Alias in __quit__, und
# __quit__ war im Musik-Modus freigegeben, damit niemand in der Falle
# sitzt.
#
# Beides laesst sich haben: "comtux beenden" und "programm beenden"
# gehen weiter durch, das einzelne "beenden" nicht. Wer abschalten will,
# sagt zwei Woerter; ein verhoertes Wort reicht nicht mehr.
MUSIK_MODUS_MEHRWORT = {"__quit__"}

# Wie lange die Antwort von playerctl gilt. Pro erkannter Aeusserung
# wird einmal gefragt; der Zwischenspeicher verhindert, dass derselbe
# Zustand in einem Durchgang mehrfach abgefragt wird.
MUSIK_STATUS_CACHE_S = 2.0
_musik_status = {"wann": 0.0, "laeuft": False}

# ──────────────────────────────────────────────────────────────────────────────
#  Kommt wirklich Ton heraus? — die Tonprobe
# ──────────────────────────────────────────────────────────────────────────────
# Anlass (24.10.2026, Live-Test 07:51-07:54): schon bei der Begruessung
# stand "Still (es laeuft Musik)" im Protokoll, spaeter "[Musik laeuft —
# verworfen: 'kommtup.']". Heikos Satz dazu: "Es lief KEINE Musik."
#
# Nachgesehen um 08:18 auf demselben Rechner:
#     playerctl -a status   13 Zeilen, die 9. ist "Playing"
#     playerctl -l          die 9. ist chromium.instance114630
#     dessen Titel          "SCREAM FOR METAL SHOW | ... UNVERGESSEN"
# Ein Chromium-Tab meldet ueber MPRIS Playing, ohne dass Ton fliesst.
#
# Die billigen Gegenproben tragen nicht — beide zur selben Zeit gemessen,
# waehrend nichts hoerbar lief:
#     pactl list short sinks        eine Senke RUNNING
#     pactl list short sink-inputs  ein Strom, Corked: no,
#                                   application.name "Google Chrome"
# Chrome haelt einen offenen Strom und schiebt Stille hinein. Wer "gibt
# es einen Strom" fragt, bekommt dieselbe falsche Antwort wie von MPRIS.
#
# Ehrlich ist nur der Pegel am Mitschnitt (".monitor") der Ausgabe.
TON_PROBE_S = 0.25          # so lange wird hineingehoert
TON_PROBE_CACHE_S = 2.0     # so lange gilt das Ergebnis
# Ab hier gilt die Ausgabe als "da kommt wirklich etwas".
#
# Hier stand 0.0005, und das war falsch. Kalibriert war die Zahl an
# EINER Messung (0.000061), bei der die Senke zufaellig SUSPENDED war.
# Nachgemessen am 24.10.2026, 08:56, mit null Tonstroemen und ohne
# jedes Abspielprogramm:
#     0.000763  0.000580  0.000549  0.000641  0.000519  0.000580
# Der Grundpegel des Mitschnitts liegt also DURCHGEHEND darueber. Damit
# meldete _ausgabe_pegel() auf diesem Rechner immer "es fliesst Ton" —
# und zusammen mit einem haengenden Chromium-Tab stand die
# Musikerkennung dauerhaft an. Genau das war Heikos Live-Test von
# 08:43 bis 08:50: "Nur Musikbefehle", Wetter gesperrt, Ansagen still.
#
# Leise Musik zur selben Zeit (Sinus, vol 0.05), zum Vergleich:
#     0.001373  0.009552  0.008209  0.003113
# Zwischen 0.00076 und 0.00137 ist wenig Luft. Ein Pegel allein traegt
# die Entscheidung deshalb nicht mehr — siehe fremde_tonstroeme().
TON_PROBE_SCHWELLE = 0.0012

# Wie COMTUX seine eigene Sprachausgabe an der Ausgabe wiedererkennt.
# Diese Stroeme zaehlen nicht als Musik, sonst haelt COMTUX sich selbst
# dafuer und schweigt danach.
EIGENE_TONSTROEME = ("aplay", "pw-play", "paplay", "piper", "comtux")


def fremde_tonstroeme() -> int:
    """Wie viele FREMDE Programme gerade Ton an die Ausgabe schicken?

    Gelesen wird "pactl list sink-inputs". Gezaehlt wird ein Strom nur,
    wenn er laeuft (nicht "Corked: yes" — das ist Pause) und nicht von
    COMTUX selbst kommt.

    WARUM das neben der Pegelmessung noetig ist: ein Player, der gar
    keinen Strom haelt, kann keinen Ton machen. Im Live-Test vom
    24.10.2026 meldete chromium.instance114630 "Playing" und es gab
    NULL Tonstroeme — allein das haette den Fehlalarm beendet. Dazu
    kostet die Frage keine Aufnahme, waehrend die Pegelmessung eine
    Viertelsekunde braucht.

    WARUM es allein nicht reicht: am selben Tag um 08:18 hielt
    "Google Chrome" einen Strom mit Corked: no und schob Stille
    hinein. Ein offener Strom ist also noch kein Ton. Deshalb beide.

    Bei einer Stoerung kommt 0 zurueck: im Zweifel keine Musik, dann
    hoert COMTUX normal weiter, statt stumm zu bleiben.
    """
    try:
        r = subprocess.run(["pactl", "list", "sink-inputs"],
                           capture_output=True, text=True, timeout=5)
    except Exception:
        return 0

    anzahl, laeuft, eigen = 0, True, False

    def _werten():
        nonlocal anzahl
        if laeuft and not eigen:
            anzahl += 1

    gesehen = False
    for zeile in (r.stdout or "").splitlines():
        z = zeile.strip()
        if z.startswith("Sink Input #"):
            if gesehen:
                _werten()
            gesehen, laeuft, eigen = True, True, False
        elif z.startswith("Corked:"):
            laeuft = z.split(":", 1)[1].strip().lower() != "yes"
        elif z.startswith("application.name"):
            wert = z.split("=", 1)[-1].strip().strip('"').lower()
            if any(n in wert for n in EIGENE_TONSTROEME):
                eigen = True
    if gesehen:
        _werten()
    return anzahl
_ton_probe = {"wann": 0.0, "pegel": -1.0}
# Die Standardausgabe wechselt selten; ihre Kanalzahl noch seltener.
_senken_merk = {"wann": 0.0, "name": "", "kanaele": 0, "klartext": ""}
SENKE_CACHE_S = 5.0


def standard_senke() -> tuple:
    """Die Ausgabe, die KDE eingestellt hat: (name, kanaele, klartext).

    Gelesen, nie gesetzt. COMTUX hat nie ein "pactl set-default-sink"
    gerufen und soll es auch nicht anfangen — welche Boxen laufen,
    entscheidet der Benutzer in KDE.

    Die Kanalzahl wird mitgegeben, weil sie auf diesem Rechner nicht
    zwei ist. Heikos Standardausgabe ist das Studio 1824c im Profil
    "Pro" mit achtzehn Kanaelen (aux0...aux17), und ein Mitschnitt, der
    nur zwei Kanaele anfordert, bekommt dort BITGENAUE STILLE —
    gemessen am 24.10.2026, 08:23: derselbe Testton ergab mit
    --channels 2 die Spitze 0.000000 und mit --channels 18 die Spitze
    0.028137. Wer die Kanalzahl raet, misst Stille und haelt sie fuer
    eine Antwort.

    Der Klartextname ist das, was auch KDE anzeigt ("Studio 1824c
    Pro"). Er steht in der Tonzeile, denn ein Knotenname wie
    "alsa_output.usb-PreSonus_Studio_1824c_SC4E24080132-00.pro-output-0"
    beantwortet die Frage "wohin geht der Ton" nicht, er verstellt sie.

    ("", 0, "") heisst: nicht zu erfahren. Dann wird nicht gemessen.
    """
    jetzt = time.time()
    if jetzt - _senken_merk["wann"] < SENKE_CACHE_S:
        return (_senken_merk["name"], _senken_merk["kanaele"],
                _senken_merk["klartext"])

    name, kanaele, klartext = "", 0, ""
    try:
        r = subprocess.run(["pactl", "info"], capture_output=True,
                           text=True, timeout=5)
        for zeile in (r.stdout or "").splitlines():
            if zeile.startswith("Default Sink:"):
                name = zeile.split(":", 1)[1].strip()
                break
    except Exception:
        name = ""

    if name:
        # EIN Aufruf fuer Kanalzahl und Klartextnamen. "pactl list
        # sinks" ist laenger als die Kurzform, liefert dafuer beides —
        # und der Zwischenspeicher haelt es ohnehin fuenf Sekunden.
        try:
            r = subprocess.run(["pactl", "list", "sinks"],
                               capture_output=True, text=True, timeout=8)
            treffer = False
            for zeile in (r.stdout or "").splitlines():
                z = zeile.strip()
                if z.startswith("Name:"):
                    treffer = z.split(":", 1)[1].strip() == name
                elif treffer and z.startswith("Description:"):
                    klartext = z.split(":", 1)[1].strip()
                elif treffer and z.startswith("Sample Specification:"):
                    # "s32le 18ch 48000Hz" -> 18
                    for stueck in z.split():
                        if stueck.endswith("ch") and stueck[:-2].isdigit():
                            kanaele = int(stueck[:-2])
                            break
                    break
        except Exception:
            kanaele = 0

    _senken_merk.update({"wann": jetzt, "name": name,
                         "kanaele": kanaele or 2,
                         "klartext": klartext or name})
    return (_senken_merk["name"], _senken_merk["kanaele"],
            _senken_merk["klartext"])


def _ausgabe_pegel(sekunden: float = TON_PROBE_S, frisch: bool = False,
                   merken: bool = True) -> float:
    """Spitzenpegel am Mitschnitt der KDE-Standardausgabe. 0.0 = Stille.

    Aufgenommen wird kurz ueber pw-record vom ".monitor" der Senke und
    danach mit sox ausgewertet — derselbe Weg, den schon die
    Kanalmessung beim Start geht (siehe dort). Ein eigener, kurzer
    Prozess, kein Griff in den laufenden Mikrofonstrom: der gehoert dem
    Spracherkenner und darf fuer eine Nebenfrage nicht abgerissen
    werden.

    Mitgehoert wird dabei auch die eigene Sprachausgabe von COMTUX.
    Fuer die Musikerkennung ist das unschaedlich, weil die erst fragt,
    ob ueberhaupt ein MPRIS-Player spielt — und COMTUX ist keiner.

    frisch=True geht am Zwischenspeicher vorbei, merken=False legt das
    Ergebnis nicht hinein. BEIDES braucht die Tonzeile der
    Sprachausgabe, und zwar aus einem Grund, der schon einmal Schaden
    angerichtet hat: wuerde COMTUX seine eigene Stimme im
    Zwischenspeicher ablegen, faende musik_laeuft() zwei Sekunden lang
    einen hohen Pegel vor. Steht daneben ein Chromium-Tab auf
    "Playing", haelt COMTUX sich selbst fuer Musik und schweigt —
    genau der Fehler, der am 24.10.2026 behoben wurde.
    """
    jetzt = time.time()
    if not frisch and jetzt - _ton_probe["wann"] < TON_PROBE_CACHE_S:
        return _ton_probe["pegel"]

    pegel = 0.0
    senke, kanaele, _klartext = standard_senke()
    if senke and pw_record_da():
        datei = ""
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav",
                                             delete=False) as f:
                datei = f.name
            pr = subprocess.Popen(
                ["pw-record", "--target", f"{senke}.monitor",
                 "--channels", str(max(1, kanaele)), "--rate", "48000",
                 "--format", "s16", datei],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                pr.wait(timeout=sekunden)
            except subprocess.TimeoutExpired:
                pass
            pr.terminate()
            try:
                pr.wait(timeout=2)
            except Exception:
                pr.kill()
            if os.path.getsize(datei) > 1000:
                a = subprocess.run(["sox", datei, "-n", "stat"],
                                   capture_output=True, text=True,
                                   timeout=10)
                for zeile in (a.stderr or "").splitlines():
                    if "Maximum amplitude" in zeile:
                        pegel = abs(float(zeile.split(":")[1].strip()))
                        break
        except Exception:
            pegel = 0.0
        finally:
            if datei:
                try:
                    os.unlink(datei)
                except OSError:
                    pass

    if merken:
        _ton_probe.update({"wann": jetzt, "pegel": pegel})
    return pegel

# Damit der Hinweis nicht bei jeder Liedzeile kommt.
MUSIK_HINWEIS_ABSTAND_S = 60.0
_musik_hinweis_zuletzt = 0.0


# Natuerliche Prefixe vor einem Befehl ("starte firefox" -> "firefox").
#
# Stand bis v3.9.29 INNERHALB von execute_command() und wurde bei jedem
# Aufruf neu kompiliert. Jetzt auf Modulebene, weil befehl_finden() es
# auch braucht — und das wird aus dem Musik-Modus gerufen, also bevor
# execute_command seine lokale Fassung ueberhaupt angelegt haette.
# Mikrofon-Befehle (pactl set-source-mute) duerfen nicht treffen, wenn der
# Satz von Video oder Bildschirm handelt: "videoaufnahme starten" schaltete
# bis 3.9.139 das Mikrofon ein (Heiko, 08.11.2026). Wortanfang, damit
# "videoaufnahme" und "bildschirmaufnahme" als ein Wort zaehlen.
_VIDEO_KONTEXT_RE = re.compile(r"(?<!\w)(video|bildschirm|screen)")


def _mikro_im_videokontext(cmd_exec: str, text: str) -> bool:
    """True, wenn ein Mikrofon-Befehl in einem Video-Satz treffen wuerde."""
    return (str(cmd_exec).startswith("pactl set-source-mute")
            and bool(_VIDEO_KONTEXT_RE.search(falte(text))))


_PREFIX_RE = re.compile(
    r'^(starte|oeffne|öffne|zeige|mach auf|starten sie|bitte starte|'
    r'bitte oeffne|bitte öffne|starte bitte|oeffne bitte|öffne bitte)\s+',
    re.IGNORECASE
)


def _ist_musikwunsch(text: str) -> bool:
    """Bittet dieser kurze Satz um Musik? Siehe _MUSIK_WUNSCH_RE."""
    return (len(str(text).split()) <= _MUSIK_WUNSCH_MAX_WORTE
            and bool(_MUSIK_WUNSCH_RE.search(str(text))))


def _musikwunsch_treffer() -> tuple:
    """Die Antwort von befehl_finden() fuer einen Musikwunsch."""
    return ("__musik_wunsch__", COMMANDS["__musik_wunsch__"],
            "musikwunsch", "regel")


def befehl_finden(text: str, text_stripped: str | None = None) -> tuple:
    """Auf welchen Befehl zeigt dieser Satz? -> (cmd, aliase, alias, weg)

    weg ist "exakt", "fuzzy" oder "" — execute_command meldet den
    Fuzzy-Treffer im Protokoll, der Musik-Modus nicht.

    Dieselbe Suche, die execute_command benutzt. Sie steht hier als
    eigene Funktion, weil der Musik-Modus genau dieselbe Antwort
    braucht: er entscheidet, ob ein Satz ausgefuehrt werden darf, und
    wuerde mit einer anderen Suche andere Befehle erkennen als der
    Dispatcher.
    
    Beim Bauen des Musik-Modus ist genau das passiert: dort stand
    zuerst nur fuzzy_find_command(), und die hielt "einen vor" fuer
    "zeichnen" (difflib, 82 Prozent Aehnlichkeit) — also Inkscape statt
    naechster Titel. Ein gueltiger Musikbefehl waere gesperrt worden.
    """
    if text_stripped is None:
        text_stripped = _PREFIX_RE.sub("", text).strip()

    # Es gewinnt der LAENGSTE passende Alias, nicht der erste in
    # COMMANDS. Vorher nahm die Schleife den ersten Treffer in
    # Dict-Reihenfolge; damit schlug jede kurze Phrase eine laengere:
    # "whatsapp web" landete bei Firefox, weil Firefox die Phrase "web"
    # fuehrt und weiter oben steht.
    for t in ([text_stripped, text] if text_stripped != text else [text]):
        treffer, aliase, bester = None, None, ""
        for cmd_exec, aliases in COMMANDS.items():
            for alias in aliases:
                # "alias in t" allein genuegt nicht: ein einziges
                # verhoertes Wort hat sonst ungefragt ein Programm
                # gestartet. Siehe _ist_befehlssatz().
                # if (alias_trifft(alias, t) and len(alias) > len(bester)
                #         and _ist_befehlssatz(t, alias)):   # bis 3.9.139
                if (alias_trifft(alias, t) and len(alias) > len(bester)
                        and _ist_befehlssatz(t, alias)
                        # Audio und Video strikt getrennt (08.11.2026)
                        and not _mikro_im_videokontext(cmd_exec, t)):
                    treffer, aliase, bester = cmd_exec, aliases, alias
        if treffer:
            return (treffer, aliase, bester, "exakt")

    # Unscharfe Suche als Rueckfall — und mit demselben Schutz davor.
    treffer, alias = fuzzy_find_command(text_stripped)
    if not treffer and text_stripped != text:
        treffer, alias = fuzzy_find_command(text)
    if treffer and _mikro_im_videokontext(treffer, text):
        # Wortpaar "videoaufnahme starten" ~ "aufnahme starten": das ist
        # kein Mikrofon-Befehl (08.11.2026).
        return (None, None, alias, "verworfen")
    if treffer and not _ist_befehlssatz(text_stripped, alias or ""):
        # Die unscharfe Suche ist noch anfaelliger als die exakte: sie
        # trifft schon bei 75 Prozent Aehnlichkeit eines einzelnen
        # Wortes. In einem diktierten Satz findet sie dann fast immer
        # irgendetwas.
        #
        # Der Musikwunsch muss hier mitgeprueft werden, nicht nur am
        # Ende: bei "spiele mir jazz musik" fand die unscharfe Suche
        # etwas zu "jazz", verwarf es, und kehrte vor der Regel zurueck.
        if _ist_musikwunsch(text_stripped):
            return _musikwunsch_treffer()
        return (None, None, alias, "verworfen")
    if treffer:
        return (treffer, COMMANDS[treffer], alias, "fuzzy")

    # Letzter Ausweg: ein kurzer Satz, der um Musik bittet.
    if _ist_musikwunsch(text_stripped):
        return _musikwunsch_treffer()

    return (None, None, None, "")


def musik_modus_aktiv() -> bool:
    """Ist der Musik-Modus eingeschaltet? (config.json -> musik_modus)"""
    return bool(APPCONFIG.get("musik_modus", True))


def musik_laeuft() -> bool:
    """Laeuft Musik? Beides muss zutreffen, nicht nur das erste.

      1. Ein MPRIS-Player meldet "Playing".
      2. Aus der KDE-Standardausgabe kommt messbar Ton.

    WARUM die zweite Bedingung dazugekommen ist (24.10.2026): ein
    Chromium-Tab meldete Playing, ohne dass etwas zu hoeren war, und
    COMTUX verwarf daraufhin jede Aeusserung mit "[Musik laeuft —
    verworfen]". Heiko: "Es lief KEINE Musik." MPRIS sagt, in welchem
    Zustand ein Player sich SIEHT; ob Ton fliesst, weiss nur die
    Tonanlage. Die Messung und die verworfenen Alternativen stehen bei
    TON_PROBE_S.

    WARUM in dieser Reihenfolge: die Tonprobe kostet eine Viertelsekunde
    und laeuft nur, wenn ueberhaupt ein Player spielt. Meldet keiner
    etwas, ist die Frage schon beantwortet.

    "playerctl -a status" fragt ALLE Player in einem Aufruf und gibt je
    eine Zeile zurueck. Das ist hier wichtig in zwei Richtungen:

      - Richtigkeit: playerctl ohne -a und ohne -p nimmt den ERSTEN
        Player der Liste, und der ist regelmaessig eine leere
        Browser-Instanz mit Status "Stopped", waehrend daneben wirklich
        Musik laeuft. Derselbe Fehler steckte in "spiele musik ab"
        (v3.9.25).
      - Kosten: diese Funktion laeuft bei JEDER erkannten Aeusserung.
        Erst stand hier "-l" plus ein "status" je Player — bei zwei
        Playern also drei Unterprozesse. Jetzt genau einer.
    """
    jetzt = time.time()
    if jetzt - _musik_status["wann"] < MUSIK_STATUS_CACHE_S:
        return _musik_status["laeuft"]

    laeuft = False
    try:
        rc, aus, _ = _playerctl("-a", "status")
        if rc == 0:
            laeuft = any(z.strip() == "Playing" for z in aus.splitlines())
    except Exception:
        # Keine Antwort heisst "keine Musik": im Zweifel soll COMTUX
        # normal hoeren und nicht stumm bleiben.
        laeuft = False

    # Zweite Bedingung, und sie kostet keine Aufnahme: schickt
    # ueberhaupt ein fremdes Programm Ton an die Ausgabe? Ein Player
    # ohne Strom kann keinen machen. Im Live-Test vom 24.10.2026
    # meldete Chromium "Playing" bei NULL Tonstroemen.
    if laeuft and fremde_tonstroeme() <= 0:
        laeuft = False

    # Dritte Bedingung: kommt an der Ausgabe auch messbar etwas an?
    # Erst hier, nie vorher — die Tonprobe kostet eine Viertelsekunde.
    # Noetig bleibt sie, weil ein offener Strom noch kein Ton ist:
    # "Google Chrome" hielt am selben Tag einen Strom mit Corked: no
    # und schob Stille hinein.
    if laeuft and _ausgabe_pegel() < TON_PROBE_SCHWELLE:
        laeuft = False

    _musik_status.update({"wann": jetzt, "laeuft": laeuft})
    return laeuft



# Wie der Player in einer Ansage heisst. "Musik laeuft auf
# chromium.instance1234" will niemand hoeren.
_PLAYER_KLARTEXT = {
    "firefox": "Firefox", "chromium": "Chromium", "chrome": "Chrome",
    "vlc": "V L C", "haruna": "Haruna", "spotify": "Spotify",
    "mpv": "M P V", "audacious": "Audacious", "rhythmbox": "Rhythmbox",
    "clementine": "Clementine", "strawberry": "Strawberry",
    "freetube": "FreeTube", "brave": "Brave",
    # Der Plasma-Proxy heisst nach seinem Dienst, nicht nach dem
    # Programm. Am 19.10.2026 sagte COMTUX "Musik laeuft auf
    # plasma-browser-integration" — technisch richtig und zum
    # Vorlesen unbrauchbar.
    "plasma-browser-integration": "dem Browser",
    "plasma": "dem Browser", "kdeconnect": "dem Handy",
    "mpris": "dem Abspieler",
}


def _player_klartext(name: str) -> str:
    """Aus dem MPRIS-Namen einen Namen zum Vorlesen."""
    kurz = str(name or "").split(".")[0].lower()
    return _PLAYER_KLARTEXT.get(kurz, kurz or "dem Abspieler")


def musik_modus_blockiert(text: str, gui=None) -> bool:
    """Soll dieser Satz waehrend laufender Musik verworfen werden?

    True  -> verworfen, execute_command ist fertig
    False -> normal weiterverarbeiten

    Geprueft wird, auf welchen Befehl der Satz zeigt. Ein Liedtext zeigt
    auf keinen, und genau der soll fallen.
    """
    if not musik_modus_aktiv() or not musik_laeuft():
        return False

    # Dieselbe Suche wie der Dispatcher — nicht nur die unscharfe.
    # Mit fuzzy_find_command() allein wurde "einen vor" zu "zeichnen"
    # und damit zu Inkscape: ein gueltiger Musikbefehl waere gesperrt
    # worden.
    treffer, _aliase, alias, _weg = befehl_finden(text)
    if treffer in MUSIK_MODUS_ERLAUBT:
        # Fuer die gefaehrlichen unter den erlaubten: nur die lange
        # Form. Ein einzelnes verhoertes "beenden" hat COMTUX am
        # 11.10.2026 um 10:45:39 waehrend laufender Musik abgeschaltet.
        if treffer in MUSIK_MODUS_MEHRWORT and len(
                str(alias or "").split()) < 2:
            print(f"{Y}  [Musik laeuft — '{alias}' allein genuegt nicht, "
                  f"sag 'comtux beenden']{RST}", flush=True)
            if gui:
                gui_spaeter(gui, gui.add_log,
                            f"♪ zu kurz fuer Musik-Modus: {alias}")
            return True
        return False

    global _musik_hinweis_zuletzt
    if treffer is None:
        # Kein Befehl — mit grosser Wahrscheinlichkeit Liedtext. Nur
        # protokollieren. Darueber zu sprechen waere bei jeder Zeile
        # schlimmer als das Problem.
        print(f"{DIM}  Verworfen: Musik laeuft '{text[:60]}'{RST}",
              flush=True)
        if gui:
            gui_spaeter(gui, gui.add_log, f"♪ verworfen: {text[:90]}")
        return True

    # Ein echter Befehl, der gerade nicht an der Reihe ist. Das gehoert
    # gesagt, sonst haelt der Mensch COMTUX fuer taub — aber hoechstens
    # einmal pro Minute, sonst redet es ueber die Musik.
    # alias ist eine Zeichenkette, keine Liste. Hier stand zuerst
    # "aliase[0]" — und das war der erste BUCHSTABE, im Protokoll also
    # "'f' nicht ausgefuehrt" statt "firefox".
    name = alias or treffer
    print(f"{Y}  [Musik laeuft — '{name}' nicht ausgefuehrt]{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.set_status, f"Musik laeuft: {name} gesperrt",
                    "#ff9900")
        gui_spaeter(gui, gui.add_log, f"♪ gesperrt: {name}")
    jetzt = time.time()
    if jetzt - _musik_hinweis_zuletzt > MUSIK_HINWEIS_ABSTAND_S:
        _musik_hinweis_zuletzt = jetzt
        # Kurz halten. Hier standen bis zum 19.10.2026 drei Saetze:
        # "Es laeuft Musik. Ich hoere gerade nur auf Musikbefehle. Sag
        # Musik aus, wenn ich wieder alles hoeren soll." — gemessen
        # 9,4 Sekunden, mitten in die Musik hinein. Verlangt an dem
        # Tag: "wenn man musik abspielt will man kein gequatsche von
        # comtux ausser die bestaetigung." Der ganze Satz steht
        # weiterhin im Fenster und im Protokoll; gesprochen wird nur
        # noch das Noetige.
        speak("Nur Musikbefehle.")
    return True


# ==============================================================================
# Lautstaerke und Stummschaltung
# ==============================================================================
# Diese Befehle liefen vorher durch den allgemeinen Zweig am Ende von
# execute_command. Das hatte drei Folgen, alle im Protokoll vom 11.10.2026:
#
#   1. "lauter" bei gesetztem Mute drehte die Lautstaerke auf 120 Prozent,
#      zu hoeren war nichts. Gesagt wurde danach "ich hoere nix".
#   2. Der App-Cooldown von 20 Sekunden griff auch hier:
#          App-Cooldown: Warte noch 4s (lautstaerke hoch)
#      Lautstaerke sagt man aber mehrmals hintereinander.
#   3. Gesprochen wurde "Starte stumm schalten" — der Alias als Satz,
#      ohne zu sagen, was daraus geworden ist.


def _pactl(*args) -> tuple:
    """Ruft pactl auf. -> (Rueckgabecode, Ausgabe). Code -1: kein pactl."""
    try:
        r = subprocess.run(["pactl", *args], capture_output=True,
                           text=True, timeout=3)
        return (r.returncode, (r.stdout or "").strip())
    except FileNotFoundError:
        return (-1, "")
    except Exception:
        return (-1, "")


def _ton_stumm():
    """Ist die Ausgabe stumm? True/False, oder None wenn unbekannt."""
    rc, aus = _pactl("get-sink-mute", "@DEFAULT_SINK@")
    if rc != 0 or ":" not in aus:
        return None
    return aus.split(":", 1)[1].strip().lower().startswith("yes")


def _ton_prozent():
    """Lautstaerke in Prozent, oder None.

    pactl schreibt eine Zeile je Kanal:
        Volume: aux0: 78642 / 120% / 4,75 dB,  aux1: ...
    Alle Kanaele stehen gleich; der erste Prozentwert genuegt.
    """
    rc, aus = _pactl("get-sink-volume", "@DEFAULT_SINK@")
    if rc != 0:
        return None
    treffer = re.search(r"(\d+)%", aus)
    return int(treffer.group(1)) if treffer else None


def lautstaerke_steuern(cmd_exec: str, gui=None) -> bool:
    """Regelt Lautstaerke und Stummschaltung und sagt, was daraus wurde."""
    aktion = LAUTSTAERKE_AKTIONEN[cmd_exec]

    def melde(satz, farbe="#00ff88"):
        print(f"{G}  Ton ({aktion}): {satz}{RST}", flush=True)
        speak(satz)
        if gui:
            gui_spaeter(gui, gui.set_status, satz[:40], farbe)
            # gui_spaeter(gui, gui.add_log, f"🔊 {satz[:120]}")   # bis 3.9.136
            gui_spaeter(gui, gui.add_log, f"🔊 {satz}")
        return True

    if _pactl("info")[0] == -1:
        return melde("Fuer die Lautstaerke fehlt pactl.", "#ff4444")

    stumm = _ton_stumm()

    if aktion == "umschalten":
        _pactl("set-sink-mute", "@DEFAULT_SINK@", "toggle")
        if _ton_stumm():
            return melde("Stumm. Sag Ton ein, wenn du wieder hoeren willst.",
                         "#ff9900")
        return melde(f"Ton ist wieder an, {_ton_prozent() or '?'} Prozent.")

    if aktion == "ton_ein":
        if stumm is False:
            return melde(f"Der Ton war nicht stumm. "
                         f"{_ton_prozent() or '?'} Prozent.")
        _pactl("set-sink-mute", "@DEFAULT_SINK@", "0")
        return melde(f"Ton ist wieder an, {_ton_prozent() or '?'} Prozent.")

    # lauter / leiser / normal — bei gesetztem Mute zuerst den Ton zurueck.
    # Lautstaerke zu aendern, die niemand hoert, ist die Falle von vorhin.
    war_stumm = bool(stumm)
    if war_stumm:
        _pactl("set-sink-mute", "@DEFAULT_SINK@", "0")

    rc, _ = _pactl(*cmd_exec.split()[1:])
    if rc != 0:
        return melde("Die Lautstaerke liess sich nicht aendern.", "#ff9900")

    prozent = _ton_prozent()
    wort = {"lauter": "Lauter", "leiser": "Leiser",
            "normal": "Lautstaerke auf normal"}[aktion]
    if war_stumm:
        return melde(f"Der Ton war stumm — jetzt an. "
                     f"{wort}, {prozent if prozent is not None else '?'} "
                     f"Prozent.")
    return melde(f"{wort}, {prozent if prozent is not None else '?'} Prozent.")


def musik_lokal_starten(gui=None) -> bool:
    """Startet VLC mit dem eigenen Musikordner. -> True wenn es losging.

    Ohne Klick: VLC beginnt sofort zu spielen und meldet sich auf dem
    MPRIS-Bus an. Ab dann gehen Pause, naechster Titel und zurueck per
    Sprache. Genau das koennen Spotify, YouTube und Deezer im Browser
    nicht — dort muss zuerst jemand einen Titel anklicken.
    """
    from shutil import which
    ordner = _musik_ordner()
    if not ordner or not which("vlc"):
        return False

    liste, anzahl = _musik_liste_schreiben(ordner)
    if not liste:
        return False

    print(f"{C}  Lokale Musik: {anzahl} Titel aus "
          f"{', '.join(ordner)}{RST}", flush=True)
    subprocess.Popen(
        # --no-video:  Albumbilder oeffnen sonst ein Fenster, das den
        #              Fokus nimmt.
        # --random:    ohne eigene Reihenfolge ist das die brauchbarste.
        # --quiet:     VLC schrieb sonst seine Meldungen mit. Im
        #              Protokoll waren das hunderte libdvdread-Zeilen.
        # --no-one-instance: eine fremde, schon offene VLC-Sitzung soll
        #              nicht uebernommen werden — sonst steuert playerctl
        #              hinterher den falschen Player.
        ["vlc", "--no-video", "--random", "--quiet", "--no-one-instance",
         "--playlist-autostart", liste],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        # Eigene Sitzung: haengt nicht mehr am Terminal von COMTUX und
        # ueberlebt dessen Ende nicht als Zombie.
        start_new_session=True)
    namen = [os.path.basename(o.rstrip("/")) or o for o in ordner]
    speak(f"Ich spiele deine Musik. {anzahl} Titel aus "
          f"{' und '.join(namen)}.")
    if gui:
        gui_spaeter(gui, gui.set_status, f"Musik: {anzahl} Titel", "#00ff88")
        gui_spaeter(gui, gui.add_log,
                    f"♪ VLC mit {anzahl} Titeln aus {', '.join(ordner)}")
    return True


def musik_wunsch(gui=None) -> bool:
    """Ein Musikwunsch mit Stilrichtung — halb erfuellt, ehrlich gesagt.

    Aus dem Protokoll vom 11.10.2026:
        'spiel mir chill-out-musik.'  -> Kein Befehl, nur angezeigt
    Eine Stilrichtung kann COMTUX nicht auswaehlen: es spielt die eigenen
    Dateien oder einen offenen Player. Den Wunsch zu ignorieren ist aber
    falscher, als ihn halb zu erfuellen — also wird Musik gespielt und
    dazu gesagt, was nicht geht.
    """
    print(f"{Y}  Stilrichtung kann COMTUX nicht auswaehlen — "
          f"es spielt die vorhandene Musik.{RST}", flush=True)
    if gui:
        gui_spaeter(gui, gui.add_log,
                    "♪ Stilrichtung nicht moeglich — spiele vorhandene Musik")
    speak("Eine Stilrichtung kann ich nicht auswaehlen.")
    return musik_steuern("playerctl play", gui)


def musik_quelle_oeffnen(schluessel: str, gui=None) -> bool:
    """Oeffnet Spotify, YouTube Music oder Deezer im Browser.

    Es wird nichts abgespielt — das ginge nur mit einem Klick auf der
    Seite. COMTUX sagt das auch, statt es zu verschweigen.
    """
    klar, adresse = MUSIK_QUELLEN[schluessel]
    print(f"{C}  Musikquelle: {klar} -> {adresse}{RST}", flush=True)
    try:
        subprocess.Popen(["xdg-open", adresse],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        speak(f"{klar} liess sich nicht oeffnen.")
        print(f"{R}  xdg-open: {e}{RST}", flush=True)
        return True
    speak(f"{klar} ist offen. Dort musst du einmal einen Titel anklicken; "
          f"danach steuere ich die Wiedergabe wieder per Sprache.")
    if gui:
        gui_spaeter(gui, gui.set_status, f"{klar} offen", "#00ff88")
        gui_spaeter(gui, gui.add_log, f"♪ {klar}: {adresse}")
    return True


def musik_steuern(cmd_exec: str, gui=None, text: str = "") -> bool:
    """Steuert die Wiedergabe und sagt, was daraus geworden ist.

    Gibt immer True zurueck: der Befehl war erkannt. Ob er gewirkt hat,
    steht in der Sprachausgabe — stumm bleibt COMTUX hier nie.
    """
    aktion, erfolg_satz = MUSIK_AKTIONEN[cmd_exec]

    def melde(satz, farbe="#00ff88", zeichen="♪", gesprochen=None):
        """Zeigt den vollen Satz, spricht aber nur das Noetige.

        Verlangt am 19.10.2026: "wenn man musik abspielt will man kein
        gequatsche von comtux ausser die bestaetigung" — und auf die
        Rueckfrage, was die Bestaetigung sagen soll: "musik laeuft und
        auf was". Also der Player, nicht der Titel.

        Gemessen an dem Tag: "Musik laeuft. Sade Greatest Hits Full
        Album 2026 - Best of Sade Collection - Sade Be" brauchte 9,2
        Sekunden Ansage — ueber der Musik, die gerade anlief. Der
        Titel steht weiterhin im Fenster und im Protokoll, wo man ihn
        lesen kann, ohne dass jemand dazwischenredet.
        """
        print(f"{G}  Musik ({aktion}): {satz}{RST}", flush=True)
        speak(gesprochen if gesprochen is not None else satz)
        if gui:
            gui_spaeter(gui, gui.set_status, satz[:40], farbe)
            # gui_spaeter(gui, gui.add_log, f"{zeichen} {satz[:120]}")   # bis 3.9.136
            gui_spaeter(gui, gui.add_log, f"{zeichen} {satz}")
        return True

    from shutil import which
    if not which("playerctl"):
        return melde("Fuer die Musiksteuerung fehlt playerctl.",
                     "#ff4444", "✕")

    kandidaten = _musik_kandidaten(text)
    name, status, titel = kandidaten[0] if kandidaten else ("", "", "")

    if not name:
        # Kein MPRIS-Player auf dem Bus. Soll gespielt werden, ist der
        # lokale Ordner der einzige Weg ohne Maus — also zuerst der.
        if aktion == "play" and musik_lokal_starten(gui):
            return True
        if aktion == "play":
            return melde("Ich finde kein Musikprogramm und keinen "
                         "Musikordner. Sag Spotify, YouTube oder Deezer, "
                         "dann oeffne ich das im Browser.", "#ff9900", "♪")
        return melde("Es laeuft gerade keine Musik.", "#ff9900", "♪")

    klar = _player_name(name)

    # Nichts geladen und es soll abgespielt werden: playerctl wuerde 0
    # zurueckgeben und nichts tun. Genau hier blieb COMTUX stumm.
    if aktion == "play" and not titel and status not in ("Playing", "Paused"):
        return melde(f"{klar} ist offen, aber es ist kein Titel geladen. "
                     f"Lege zuerst etwas in die Wiedergabeliste.",
                     "#ff9900", "♪")

    rc, _, fehler = _playerctl("-p", name, aktion)
    if rc != 0:
        if "No players found" in fehler:
            return melde("Es laeuft kein Abspielprogramm.", "#ff9900", "♪")
        if "nicht geantwortet" in fehler:
            return melde(f"{klar} antwortet nicht.", "#ff9900", "♪")
        return melde(f"Das hat bei {klar} nicht geklappt.", "#ff9900", "♪")

    # Bei "play" nachsehen, ob wirklich etwas laeuft. Ein Rueckgabecode 0
    # heisst nur, dass playerctl die Nachricht abgesetzt hat.
    if aktion == "play":
        def _laeuft_jetzt(spieler: str) -> str:
            """Status abfragen, bis er "Playing" meldet oder die Zeit um ist.

            KDE Connect reicht den Befehl ueber das Netz an das Telefon
            weiter. Die erste Antwort danach ist regelmaessig noch der alte
            Wert — darum mehrmals fragen statt einmal.
            """
            frist = time.time() + MUSIK_PLAY_WARTEN_S
            letzter = ""
            while True:
                _, letzter, _ = _playerctl("-p", spieler, "status")
                if letzter == "Playing" or time.time() >= frist:
                    return letzter
                time.sleep(MUSIK_PLAY_SCHRITT_S)

        status2 = _laeuft_jetzt(name)
        if status2 != "Playing":
            # Der gewaehlte Player will nicht. Das war im Betrieb
            # kdeconnect: pausiert, mit Titel, also der erste Kandidat —
            # aber das Telefon startete nicht. Dann bekommt der naechste
            # Player eine Chance, statt dass COMTUX hier aufgibt.
            for name2, _s2, _t2 in kandidaten[1:]:
                rc2, _, _ = _playerctl("-p", name2, "play")
                if rc2 != 0:
                    continue
                if _laeuft_jetzt(name2) == "Playing":
                    name, klar = name2, _player_name(name2)
                    status2 = "Playing"
                    break
        if status2 != "Playing":
            # Keiner laeuft an. Im Betrieb war das ein Kamerastream im
            # Browser ("Live - Frigate"), der sich nicht fortsetzen
            # laesst. Dann die eigene Musik, das geht ohne Maus.
            if musik_lokal_starten(gui):
                return True
            return melde(f"{klar} hat die Wiedergabe nicht gestartet. "
                         f"Sag Spotify, YouTube oder Deezer, dann oeffne "
                         f"ich das im Browser.", "#ff9900", "♪")
        _, titel2, _ = _playerctl("-p", name, "metadata", "title")
        if titel2:
            # Der Titel steht im Fenster und im Protokoll, gesprochen
            # wird er nicht: "Musik laeuft. Sade Greatest Hits Full
            # Album 2026 - Best of Sade Collection - Sade Be" waren
            # 9,2 Sekunden Ansage ueber der gerade startenden Musik.
            return melde(f"Musik laeuft. {titel2[:70]}",
                         gesprochen=f"Musik laeuft auf {_player_klartext(name)}.")
        return melde(erfolg_satz)

    if aktion == "next" or aktion == "previous":
        _, titel2, _ = _playerctl("-p", name, "metadata", "title")
        if titel2:
            return melde(f"{erfolg_satz} {titel2[:70]}",
                         gesprochen=erfolg_satz)

    return melde(erfolg_satz)


def _ist_befehlssatz(text: str, alias: str) -> bool:
    """Ist das ein Befehl — oder ein Satz, in dem das Wort nur vorkommt?

    Der Grund (gemessen am 10.10.2026 im Befehlsverlauf, comtux.db):

      "vlc smetter mochen how's the weather tomorrow?"  -> VLC gestartet
      "trykke af play"                                  -> Musik gestartet
      "speederotstoolad app of freetube"                -> FreeTube gestartet
      "... das fenster fuer die zwischenablage kommt
       immer wieder dazwischen und wird nicht writer
       gefuehrt."                                       -> Writer gestartet

    Gesagt war jeweils etwas voellig anderes — "wie wird das Wetter
    morgen" zum Beispiel. Whisper verhoert sich, und weil die Suche nur
    fragte, ob der Alias IRGENDWO im Text steht, genuegte ein einziges
    verhoertes Wort, um ungefragt ein Programm zu starten. Fuer jemanden,
    der den Rechner blind bedient, ist ein Fenster, das aus dem Nichts
    aufgeht, nicht nur stoerend — er merkt es womoeglich gar nicht.

    Die Regel: Was neben dem Alias steht, muss nach Befehl klingen.
    Erlaubt sind Beiwoerter (siehe BEFEHL_BEIWORT) und Fuellwoerter, dazu
    EIN unbekanntes Wort — damit ein leicht verhoertes "starte" den
    Befehl nicht gleich zu Fall bringt. Mehr Fremdes heisst: Diktat.
    """
    import string as _s

    def _worte(roh):
        # Gefaltet, damit "nächster" und "naechster" dasselbe Wort sind —
        # sonst blieb ein Alias-Wort im Rest stehen und zaehlte als fremd.
        return [falte(w.strip(_s.punctuation + "¿¡…–—"))
                for w in str(roh).split() if w.strip(_s.punctuation + "¿¡…–—")]

    satz, teile = _worte(text), _worte(alias)
    if not satz or not teile:
        return False

    # Alias-Woerter einmal abziehen, nicht jedes Vorkommen.
    rest = list(satz)
    for w in teile:
        if w in rest:
            rest.remove(w)

    erlaubt = BEFEHL_BEIWORT | HOTWORD_FUELLER
    fremd = [w for w in rest if w not in erlaubt]
    return len(fremd) <= 1


def _handler_trifft(text: str, schluessel: str) -> bool:
    """Trifft ein eigener Handler — und ist es auch ein Befehl?

    Die Handler oben in execute_command fragten nur "steht der Alias
    irgendwo im Text". Damit loeste der diktierte Satz

      "... das fenster fuer die zwischenablage kommt immer wieder
       dazwischen ..."

    das Kopieren aus, weil darin das Wort "zwischenablage" vorkommt.
    Geprueft wird deshalb am laengsten passenden Alias, ob der Satz
    ueberhaupt nach Befehl aussieht.
    """
    treffer = [a for a in COMMANDS[schluessel] if alias_trifft(a, text)]
    if not treffer:
        return False
    return _ist_befehlssatz(text, max(treffer, key=len))


# Was COMTUX aus dem zuletzt erkannten Satz gemacht hat.
#
# WARUM es diesen Merker gibt: Heiko wollte im Terminal
# "Erkannt: '…' → <Aktion>" sehen. Die Aktion steht aber erst fest,
# wenn die Verarbeitung durch ist — gedruckt wird "Erkannt:" dagegen
# sofort, damit sichtbar ist, DASS gehoert wurde. Darum zwei Zeilen
# (Heikos Wahl vom 24.10.2026, Variante a) und ein Merker dazwischen.
#
# WESHALB nicht einfach befehl_finden() nach dem Ausfuehren: die
# Handler ganz oben in execute_command laufen VOR jeder Suche — eine
# Antwort auf die Update-Frage und der Musik-Modus. Fuer sie waere
# jede nachtraegliche Suche geraten.
AKTION = {"text": ""}


def aktion_merken(was: str) -> None:
    """Was gerade getan wurde — fuer die Zeile unter 'Erkannt:'."""
    AKTION["text"] = str(was or "").strip()


def aktion_klartext(cmd: str) -> str:
    """Aus einem COMMANDS-Schluessel das, was man vorlesen wuerde.

    "firefox &"        -> "firefox"
    "playerctl play"   -> "playerctl play"
    "__wetter__"       -> "wetter"
    """
    c = str(cmd or "").strip()
    if c.startswith("__") and c.endswith("__"):
        return c.strip("_").replace("_", " ")
    return c.rstrip("&").strip()


def execute_command(text, gui=None):
    """Fuehrt den Satz aus und merkt sich dabei, was daraus wurde.

    Der eigentliche Dispatcher steht unveraendert in
    _execute_command(). Hier liegt nur der Merker drumherum: der
    Dispatcher hat ueber vierzig Ausgaenge, und an jedem einzelnen
    eine Meldung einzubauen waere vierzig Stellen, an denen sie beim
    naechsten neuen Befehl fehlen kann.
    """
    AKTION["text"] = ""
    ergebnis = _execute_command(text, gui)
    if ergebnis and not AKTION["text"]:
        _cmd, _aliase, _alias, _weg = befehl_finden(text.lower())
        aktion_merken(aktion_klartext(_cmd) if _cmd else "ausgefuehrt")
    return ergebnis


def _execute_command(text, gui=None):
    global last_command_time, _last_cmd_per_app
    now = time.time()
    text = text.lower()

    # --- Eine offene Frage des Update-Fensters zuerst -------------------
    # "ja" und "nein" sind sonst nirgends ein Befehl. Steht die Frage
    # offen, gehoert die Antwort dorthin und nirgendwo anders hin.
    if update_antwort(text, gui):
        aktion_merken("Antwort auf die Update-Frage")
        return True

    # --- Musik-Modus steht VOR allem anderen ----------------------------
    # Laeuft Musik, hoert das Mikrofon den Liedtext mit, und jeder Satz
    # daraus laeuft sonst durch dieselbe Befehlserkennung wie ein
    # gesprochener Befehl. Dagegen hilft kein Filter — der Liedtext ist
    # sprachlich einwandfrei. Was hilft, ist die Lage zu kennen.
    #
    # Ganz vorne, weil auch der Entwurfs-Befehl und der Kalender nicht
    # auf Liedzeilen anspringen sollen.
    if musik_modus_blockiert(text, gui):
        aktion_merken("nichts — Musik laeuft")
        return True

    # --- Beitrags-Entwurf steht ganz vorne ------------------------------
    # Hinter diesem Befehl steht freier Text, und der darf alles
    # enthalten: "poste auf mastodon alle fenster schliessen nach dem
    # konzert" wuerde unten das Schliessen aller Programme ausloesen,
    # "poste auf mastodon wie wird das wetter morgen" den Wetterbericht.
    # Darum zuerst.
    #
    # Falsch ausloesen kann er trotzdem nicht: comtux_sozial.py erkennt
    # ihn nur, wenn der Satz MIT dem Auslöser anfaengt ("poste auf
    # mastodon ..."). Mitten im Diktat ist er wirkungslos.
    if sozial_entwurf(text, gui):
        return True

    if _handler_trifft(text, "__sozial_stand__"):
        return sozial_stand(gui)

    if _handler_trifft(text, "__kalender_heute__"):
        return kalender_sagen(gui)

    if _handler_trifft(text, "__systemupdate__"):
        return systemupdate_sprachbefehl(gui)

    if _handler_trifft(text, "__tuner__"):
        return stimmgeraet_oeffnen(gui)

    if _handler_trifft(text, "__tonhoehe__"):
        return tonhoehe_analysieren(gui)

    # Muss vor dem Smart-Schliessen stehen: "welches mikrofon" enthaelt
    # kein Schliesswort, aber "mikrofon status" wuerde sonst in der
    # Programm-Suche nach einem Programm namens "mikrofon" enden.
    if _handler_trifft(text, "__mikrofon_wechseln__"):           # Prompt 05 Teil 5
        return mikrofon_wechseln_name(_mikrofon_name_aus_satz(text), gui)
    if _handler_trifft(text, "__mikrofon_welches__"):
        return mikrofon_ansagen(gui)

    # --- Eigene Handler zuerst ------------------------------------------
    # Diese drei muessen VOR dem Smart-Schliessen stehen:
    #   "alle Programme schliessen" enthaelt "schliessen" und wuerde dort
    #   als Programmname-Suche enden ("kein Programm erkannt").
    #   Wetter wiederum ist kein startbares Programm und darf nie in den
    #   Popen-Zweig am Ende laufen.
    if (_handler_trifft(text, "__alle_schliessen__")
            or _ALLE_ZU_RE.search(text)):
        if not _bestaetigt("__alle_schliessen__",
                           "alle Programme schliessen", gui):
            return True
        return alle_programme_schliessen(gui)

    # Kopieren steht weit vorne: "text kopieren" wuerde sonst im
    # Smart-Schliessen nach einem Programm namens "text" suchen.
    if _handler_trifft(text, "__zwischenablage__"):
        return zwischenablage_befehl(gui)

    # Musikquellen im Browser. Stehen vor dem Smart-Schliessen, weil
    # "youtube" sonst in der Programm-Suche landet (FreeTube fuehrt den
    # Alias "youtube client"), und vor dem allgemeinen Zweig, weil es
    # kein startbares Programm ist.
    for _quelle in MUSIK_QUELLEN:
        if _handler_trifft(text, _quelle):
            return musik_quelle_oeffnen(_quelle, gui)

    # Reihenfolge ist entscheidend: "uebermorgen" enthaelt "morgen", und
    # jeder Wetterbefehl enthaelt "wetter". Vom Spezielleren zum
    # Allgemeineren, sonst beantwortet COMTUX "uebermorgen" mit heute.
    for _schluessel, _tag in (("__wetter_drei_tage__",   "drei_tage"),      # Prompt 05 Teil 4
                              ("__wetter_zwei_tage__",   "zwei_tage"),
                              ("__wetter_wochenende__",  "wochenende"),
                              ("__wetter_uebermorgen__", "uebermorgen"),
                              ("__wetter_morgen__",      "morgen"),
                              ("__wetter_heute__",       "heute")):
        if any(enthaelt(a, text) for a in COMMANDS[_schluessel]):
            return wetter_sagen(_tag, text, gui)

    # --- Smart schließen: "schließe/beende/stoppe X" → pkill X ---
    _KILL_TRIGGERS = ("beenden", "schließe", "schliesse", "schlesse",
                      "schließig", "schließ", "schliess", "beende",
                      "stoppe", "stopp", "mach zu", "zumachen", "beende",
                      # Hauptauftrag 5/8 (12.11.2026): wie _KILL_WORTE
                      "schließen", "schliessen", "schliesen", "schlisse", "schlies",
                      "schlesig", "schleese", "schlieze", "mach aus", "ausmachen",
                      "aus damit", "weg damit", "wegmachen", "zu damit", "beend",
                      "halt", "fertig mit", "weg mit")
    # "mach firefox zu" stand frueher nicht in der Liste: das Wortpaar
    # ist durch den Programmnamen getrennt und traf deshalb keinen
    # Eintrag. Jetzt wird es als Paar erkannt.
    _geteilt_zu = text.startswith("mach ") and text.rstrip(" .!?").endswith(" zu")
    # "stopp" und "stoppe" stehen in den Triggern, und "stoppen" enthaelt
    # beide. Damit landete im Protokoll vom 11.10.2026
    #
    #   "musik stopp"          -> Schliessen gemeint, aber kein Programm
    #   "wiedergabe stoppen"   -> Schliessen gemeint, aber kein Programm
    #
    # obwohl beides gueltige Aliase von "playerctl stop" sind. Die
    # Programm-Suche fand kein Programm namens "musik" und brach ab, bevor
    # die Befehlssuche ueberhaupt lief. Zeigt der Satz auf die Musik- oder
    # Lautstaerkesteuerung, gehoert er nicht hierher.
    _musik_treffer, _, _, _ = befehl_finden(text)
    if _musik_treffer in MUSIK_AKTIONEN or _musik_treffer in LAUTSTAERKE_CMDS:
        pass
    elif _geteilt_zu or any(enthaelt(kw, text) for kw in _KILL_TRIGGERS):
        comtux_quit_phrases = ("comtux beenden", "programm beenden",
                               "sprachsteuerung beenden", "dich beenden")
        _blank = text.strip(" ,;.!?")
        is_comtux_quit = (
            any(enthaelt(p, text) for p in comtux_quit_phrases)
            # Nach befehl_bereinigen() bleibt von "comtux beenden" nur
            # noch "beenden" uebrig — das IST der Beenden-Befehl und
            # darf nicht in der Programm-Suche landen.
            or _blank in ("beenden", "beende", "beenden.", "aufhoeren")
        )
        if not is_comtux_quit:
            app_proc = find_app_to_kill(text)
            if app_proc:
                # Der Programmname, nicht der ganze Satz: gesprochen
                # wurde sonst "schliesse firefox wird beendet".
                app_display = app_proc
                # Existenzpruefung per psutil (07.11.2026). Bis 3.9.130
                # ging "whatsapp schliessen" fuenfmal in "flatpak kill
                # com.ktechpit.whatsie" samt "wird nicht ausgefuehrt",
                # obwohl WhatsApp Web im Chrome lief; "pkill -f discord"
                # haette jeden Prozess mit dem Wort in der Kommandozeile
                # getroffen, an dem Tag die Shell von Claude Code.
                # Entscheidung Heiko: ausfuehren, nicht dazwischenreden —
                # darum hier keine neue Ansage und keine neue Zeile.
                if not _psutil():
                    # Ohne psutil wird nichts auf Verdacht geschlossen.
                    return True
                _pids = prozesse_von(app_proc)
                if not _pids:
                    # Laeuft nicht als eigener Prozess: die Fenstersuche
                    # (Regeln aus Teil A) entscheidet — still, egal wie.
                    fenster_schliessen_versuch(text, gui, still=True)
                    return True
                if app_proc in FLATPAK_KILL_IDS:
                    befehl = ["flatpak", "kill", FLATPAK_KILL_IDS[app_proc]]
                    subprocess.Popen(befehl)
                else:
                    # befehl = ["pkill", "-f", app_proc]   # bis 3.9.130:
                    # traf jede Kommandozeile mit dem Wort, nicht nur das
                    # Programm. Jetzt PID-genau und hoeflich (SIGTERM):
                    befehl = ["terminate"] + [str(p) for p in _pids]
                    prozesse_beenden(_pids)
                # Die Pfeilzeile unter "Erkannt:" zeigt sonst den
                # STARTbefehl, den befehl_finden() nachtraeglich zum
                # Programmnamen findet - "flatpak run ..." stand da,
                # obwohl geschlossen wurde.
                aktion_merken(" ".join(befehl))
                speak(f"{app_display} wird beendet")
                if gui:
                    gui_spaeter(gui, gui.set_status, f"Beendet: {app_display}", "#ff9900")
                    gui_spaeter(gui, gui.add_log, f"✕ {app_display}")
                return True
            # Kein bekannter Programmname — dann fragen, was wirklich
            # offen ist. KILLABLE_APPS kennt 45 Namen; "gitlab",
            # "solar" und "neochat" sind nicht darunter und gehoeren
            # auch nicht hinein (Protokoll 07.10.2026 04:34). Siehe
            # fenster_schliessen_versuch().
            if fenster_schliessen_versuch(text, gui):
                return True
            # Schliessen war gemeint, das Programm aber nicht erkannt.
            # Hier NICHT weitersuchen: sonst trifft "schliesse firefox"
            # weiter unten den Startbefehl "firefox" — und COMTUX
            # startet, was es schliessen sollte.
            print(f"{Y}  Schliessen gemeint, aber kein Programm erkannt: "
                  f"'{text}'{RST}", flush=True)
            if gui:
                gui_spaeter(gui, gui.set_status,
                            "Welches Programm schliessen?", "#ff9900")
                # gui_spaeter(gui, gui.add_log, f"? schliessen: {text[:80]}")   # bis 3.9.136
                gui_spaeter(gui, gui.add_log, f"? schliessen: {text}")
            return True

    # --- Befehl suchen: erst exakt, dann fuzzy ---
    text_stripped = _PREFIX_RE.sub('', text).strip()

    # Reines Prefix-Wort ohne Befehl ("öffne", "starte" allein) → ignorieren
    _PURE_PREFIX = {"starte", "oeffne", "öffne", "zeige", "mach auf",
                    "starten", "oeffnen", "öffnen"}
    if text_stripped in _PURE_PREFIX or text in _PURE_PREFIX:
        return False

    # Es gewinnt der LAENGSTE passende Alias, nicht der erste in COMMANDS.
    #
    # Vorher nahm diese Schleife den ersten Treffer in Dict-Reihenfolge. Damit
    # schlug jede kurze Phrase eine laengere, spezifischere, sofern sie weiter
    # oben stand: "whatsapp web" landete bei Firefox, weil Firefox die Phrase
    # "web" fuehrt und in der Registry vor WhatsApp steht. Dasselbe traf jeden
    # zusammengesetzten Befehl, dessen Teilwort woanders als eigene Phrase
    # vorkommt.
    # Die Suche steht in befehl_finden(), damit der Musik-Modus dieselbe
    # Antwort bekommt. Zwei Suchen fuer dieselbe Frage laufen
    # auseinander — beim Bauen des Musik-Modus war genau das der Fall.
    found_cmd, found_aliases, matched, _weg = befehl_finden(text,
                                                            text_stripped)
    if _weg == "verworfen":
        print(f"{DIM}  Fuzzy-Treffer '{matched}' verworfen — das war "
              f"ein Satz, kein Befehl{RST}", flush=True)
    elif _weg == "fuzzy":
        print(f"{Y}  Fuzzy-Match: '{matched}'{RST}")

    if not found_cmd:
        return False

    cmd_exec, aliases = found_cmd, found_aliases

    if cmd_exec == "__quit__":
        # Derselbe Weg wie der X-Button: Dienste und Container mit.
        beende_komplett(gui)
        # Hauptauftrag 7 (12.11.2026): ohne return lief der Befehl in den
        # App-Start weiter — nach "Auf Wiedersehen" sprach COMTUX noch
        # "Starte beenden" (Heikos Log 03:09:30).
        return True

    if cmd_exec == "__help__":
        print_help()
        speak("Ich zeige dir alle verfuegbaren Befehle.")
        return True

    sort_map = {
        "__sort_arge__":    "a",
        "__sort_privat__":  "p",
        "__sort_skip__":    "u",
        "__sort_undo__":    "z",
        "__sort_beenden__": "b",
    }
    if cmd_exec in sort_map:
        sort_xdotool(sort_map[cmd_exec], aliases[0], gui)
        return True

    # Zweites Netz: trifft das Fuzzy-Matching einen eigenen Handler, darf er
    # nicht in den Popen-Zweig weiterlaufen — "__wetter_heute__" ist kein
    # Shell-Befehl.
    if cmd_exec == "__zwischenablage__":
        return zwischenablage_befehl(gui)
    if cmd_exec == "__sozial_stand__":
        return sozial_stand(gui)
    if cmd_exec == "__kalender_heute__":
        return kalender_sagen(gui)
    if cmd_exec == "__systemupdate__":
        return systemupdate_sprachbefehl(gui)
    if cmd_exec == "__tuner__":
        return stimmgeraet_oeffnen(gui)
    if cmd_exec == "__tonhoehe__":
        return tonhoehe_analysieren(gui)
    # Musik vor dem allgemeinen Zweig: der wuerde "Starte musik play"
    # sagen und das Ergebnis nie ansehen.
    # WhatsApp vor dem allgemeinen Zweig: der startet und sieht nie
    # nach, ob die Seite geladen hat.
    if WHATSIE_ID in cmd_exec and not HEADLESS_MODE:
        return whatsapp_starten(cmd_exec, gui)
    # Vor dem App-Cooldown: Lautstaerke sagt man mehrmals hintereinander,
    # und 20 Sekunden Sperre sind dort keine Hilfe, sondern ein Fehler.
    if cmd_exec in LAUTSTAERKE_AKTIONEN and not HEADLESS_MODE:
        return lautstaerke_steuern(cmd_exec, gui)

    if cmd_exec == "__musik_wunsch__" and not HEADLESS_MODE:
        return musik_wunsch(gui)

    if cmd_exec in MUSIK_AKTIONEN:
        if HEADLESS_MODE:
            # Im Container gibt es keinen DBus-Player — der Host fuehrt
            # es aus, wie bei jedem Programmstart.
            relay_launch(cmd_exec, aliases[0])
            return True
        # Den gesprochenen Satz mitgeben: steht ein Player darin
        # ("spiel musik auf vlc"), soll der genommen werden.
        return musik_steuern(cmd_exec, gui, text)
    if cmd_exec == "__alle_schliessen__":
        if not _bestaetigt(cmd_exec, aliases[0], gui):
            return True
        return alle_programme_schliessen(gui)
    _wetter_tage = {"__wetter_heute__":       "heute",
                    "__wetter_drei_tage__":   "drei_tage",       # Prompt 05 Teil 4
                    "__wetter_zwei_tage__":   "zwei_tage",
                    "__wetter_morgen__":      "morgen",
                    "__wetter_uebermorgen__": "uebermorgen",
                    "__wetter_wochenende__":  "wochenende"}
    if cmd_exec in _wetter_tage:
        return wetter_sagen(_wetter_tage[cmd_exec], text, gui)

    # Sicherheits-Bestaetigung fuer gefaehrliche System-Befehle.
    #
    # Die steht hier VOR beiden Cooldowns, und das ist die Korrektur
    # vom 16.10.2026. Vorher lag sie dahinter, und der Pro-App-Cooldown
    # setzte seinen Zeitstempel schon bei der ERSTEN Nennung — also
    # bei der, die nur nachgefragt hat. Im Protokoll sah das so aus:
    #
    #     Ausgabe: Achtung! suspend erkannt. Bitte nochmal sagen ...
    #     Befehl (aktiv): 'pc schlafmodus'
    #     App-Cooldown: Warte noch 1s (suspend)
    #
    # Die Bestaetigung lief damit in eine Sperre, die der Befehl selbst
    # ausgeloest hatte. Ein gefaehrlicher Befehl braucht diese Sperre
    # auch nicht: sein Zwei-Stufen-Schutz ist strenger als jeder
    # Cooldown — er verlangt eine zweite, ausdrueckliche Nennung.
    _gefaehrlich = cmd_exec in DANGEROUS_CMDS
    if _gefaehrlich:
        pending_ts = _pending_dangerous.get(cmd_exec, 0)
        if now - pending_ts < DANGEROUS_CONFIRM_WINDOW:
            # Zweite Nennung innerhalb des Bestaetigungsfensters → ausfuehren
            _pending_dangerous.pop(cmd_exec, None)
            bestaetigung_schliessen()
            print(f"{R}  BESTÄTIGT: {cmd_exec}{RST}")
            # fall through to execution below
        else:
            # Erste Nennung → Bestaetigung anfordern, NICHT ausfuehren
            _pending_dangerous[cmd_exec] = now
            _pending_text[cmd_exec] = text                      # Prompt 05 Teil 3: Ja-Antwort
            # Ab jetzt zaehlt die Antwort auch ohne Weckwort.
            bestaetigung_anfordern()
            # warnung = f"Achtung! {aliases[0]} erkannt. Bitte nochmal sagen zur Bestätigung."   # bis 3.9.148
            warnung = f"Achtung! {aliases[0]} erkannt. Sag ja oder nein."   # VORLAEUFIG
            speak(warnung)
            print(f"{Y}  GEFÄHRLICHER BEFEHL: Bestätigung erforderlich für '{cmd_exec}'{RST}")
            print(f"{DIM}  Ich hoere die naechsten "
                  f"{float(CONFIG.get('bestaetigung_direkt_s', 10)):.0f}s "
                  f"direkt zu — ohne 'hey comtux'.{RST}", flush=True)
            if gui:
                gui_spaeter(gui, gui.set_status, f"Bestätigung nötig: {aliases[0]}", "#ff4444")
                gui_spaeter(gui, gui.add_log, f"⚠ Bestätigung nötig: {aliases[0]}")
            return True

    if not _gefaehrlich:
        elapsed   = now - last_command_time
        remaining = CONFIG["cooldown_seconds"] - elapsed
        if elapsed < CONFIG["cooldown_seconds"]:
            msg = f"Cooldown -- noch {remaining:.1f}s"
            print(f"{Y}  {msg}{RST}")
            if gui:
                gui_spaeter(gui, gui.set_status, msg, "#ff9900")
            return True

        last_command_time = now

        # Pro-App-Cooldown: verhindert Doppelstart durch Double-Buffer (naechstes Fenster
        # erkennt nochmal denselben Befehl weil Cooldown bereits abgelaufen war)
        _APP_COOLDOWN = 20  # Sekunden pro App (erhöht von 12 auf 20 wegen VLC-Doppelstart-Bug)
        _last_for_cmd = _last_cmd_per_app.get(cmd_exec, 0)
        if now - _last_for_cmd < _APP_COOLDOWN:
            remaining = _APP_COOLDOWN - (now - _last_for_cmd)
            msg = f"Warte noch {remaining:.0f}s ({aliases[0]})"
            print(f"{Y}  App-Cooldown: {msg}{RST}")
            if gui:
                gui_spaeter(gui, gui.set_status, msg, "#ff9900")
            return True
        _last_cmd_per_app[cmd_exec] = now
    else:
        last_command_time = now

    # is_app_running nutzt pgrep im Container — im Headless-Modus immer False (falsch)
    # Daher nur im Desktop-Modus pruefen
    if not HEADLESS_MODE and is_app_running(cmd_exec):
        speak(f"{aliases[0]} laeuft bereits")
        if gui:
            gui_spaeter(gui, gui.set_status, f"Bereits offen: {aliases[0]}", "#ff9900")
            gui_spaeter(gui, gui.add_log, f"Bereits offen: {aliases[0]}")
    else:
        speak(f"Starte {aliases[0]}")
        if gui:
            gui_spaeter(gui, gui.set_status, f"Starte: {aliases[0]}", "#4a9eff")
            gui_spaeter(gui, gui.add_log, f"▶ {aliases[0]}")
        if HEADLESS_MODE:
            relay_launch(cmd_exec, aliases[0])
        else:
            subprocess.Popen(cmd_exec, shell=True)
    return True

# ==============================================================================
# HEADLESS GUI — Ersatz fuer ComtuxGUI im --headless Modus (Docker / I4.0)
# TUXPLAYER-RHODIUM-STANDARD | Heiko Schaefer | tuxhs.de | GPL-3.0-or-later
# ==============================================================================
def default_status_path() -> str:
    """Pfad der Status-Datei, ueber die Desktop-GUI und Web-UI sprechen.

    COMTUX_STATUS_FILE hat Vorrang. Sonst /data — so liegt es im
    Container — sofern dort geschrieben werden darf, andernfalls das
    Nutzerverzeichnis. Dieselbe Aufloesung steckt in comtux_webui.py,
    damit beide Seiten ohne Konfiguration dieselbe Datei treffen.
    """
    env = os.environ.get("COMTUX_STATUS_FILE")
    if env:
        return env
    if os.path.isdir("/data") and os.access("/data", os.W_OK):
        return "/data/comtux_status.json"
    d = os.path.expanduser("~/.local/share/comtux")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "comtux_status.json")


def default_settings_path() -> str:
    """Uebergabedatei fuer Einstellungen aus der Web-UI.

    Im Docker laufen COMTUX und die Web-UI in getrennten Containern;
    config.json liegt im Image und ist fuer die Web-UI unerreichbar.
    Die Web-UI legt ihre Aenderungen deshalb hier ab — im gemeinsamen
    /data-Volume — und COMTUX uebernimmt sie in config.json. So bleibt
    es bei genau einem Schreiber pro Datei.
    """
    env = os.environ.get("COMTUX_SETTINGS_FILE")
    if env:
        return env
    if os.path.isdir("/data") and os.access("/data", os.W_OK):
        return "/data/comtux_settings.json"
    d = os.path.expanduser("~/.local/share/comtux")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "comtux_settings.json")


# Einstellungen, die die Web-UI setzen darf. Alles andere wird ignoriert —
# die Datei kommt aus einem anderen Container und ist nicht vertrauenswuerdig.
WEB_SETTINGS_ERLAUBT = {
    "sprechtempo":   lambda v: v in SPRECHTEMPO_PROFILE,
    "whisper_model": lambda v: v in {k for k, _ in WHISPER_MODELLE},
    "sprache":       lambda v: v in {k for k, _ in SPRACH_OPTIONEN},
    "hotword_aktiv": lambda v: isinstance(v, bool),
    "audio_device":  lambda v: v is None or (isinstance(v, str)
                                             and v.startswith("pw:")) or (isinstance(v, int) and 0 <= v < 256),
    # Hauptauftrag 4
    "betriebsart":   lambda v: isinstance(v, str) and v in BETRIEBSARTEN,
    "empfindlichkeit": lambda v: isinstance(v, int) and not isinstance(v, bool)
                                 and 1 <= v <= EMPFINDLICHKEIT_MAX,
}


def uebernimm_web_settings(pfad=None) -> list:
    """Liest die Uebergabedatei, pruefet sie und schreibt config.json.

    Gibt die Namen der tatsaechlich geaenderten Schluessel zurueck.
    Ungueltige oder unbekannte Felder werden verworfen, nicht uebernommen.
    """
    pfad = pfad or default_settings_path()
    try:
        with open(pfad) as f:
            daten = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []
    if not isinstance(daten, dict):
        return []

    geaendert = []
    for key, pruef in WEB_SETTINGS_ERLAUBT.items():
        if key not in daten:
            continue
        wert = daten[key]
        if not pruef(wert):
            print(f"{Y}  Web-Einstellung verworfen: {key}={wert!r}{RST}", flush=True)
            continue
        if key == "empfindlichkeit":                 # Hauptauftrag 4: Regler -> rms_faktor
            if empfindlichkeit() != wert:
                empfindlichkeit_setzen(wert)
                geaendert.append(key)
            continue
        if APPCONFIG.get(key) != wert:
            APPCONFIG[key] = wert
            geaendert.append(key)
            # Beim Mikrofon den Namen mitschreiben: der Index ist nicht
            # stabil, nur der Name ueberlebt das Ab- und Anstecken eines
            # anderen Geraets. Ohne das waehlte COMTUX beim naechsten
            # Start unter derselben Nummer ein fremdes, stummes Geraet.
            if key == "audio_device" and isinstance(wert, int):
                try:
                    APPCONFIG["audio_device_name"] = sd.query_devices(
                        wert)["name"]
                    geaendert.append("audio_device_name")
                except Exception:
                    pass

    if geaendert:
        # Nur die geaenderten Schluessel, nicht der ganze Speicherstand.
        config_zurueckschreiben({k: APPCONFIG[k] for k in geaendert
                                 if k in APPCONFIG})
        # Der Erkennungs-Loop uebernimmt die Werte beim naechsten Frame.
        EINSTELLUNG_NEU.set()
    return geaendert


def _andere_instanz(max_alter: float = 90.0):
    """Laeuft an einem ANDEREN Ort bereits COMTUX?

    Gibt (Pfad, Alter in Sekunden) zurueck, sonst None. Geprueft werden
    alle bekannten Ablageorte ausser dem eigenen: schreibt dort noch
    jemand die Status-Datei, laeuft dort eine Instanz.

    max_alter liegt bewusst ueber dem Heartbeat (HEARTBEAT_SEC = 30),
    damit eine kurz beschaeftigte Instanz nicht faelschlich als beendet
    gilt — aber niedrig genug, dass eine vor Stunden beendete Instanz
    nicht ewig blockiert.
    """
    eigener = os.path.realpath(default_status_path())
    for pfad in status_kandidaten():
        try:
            if os.path.realpath(pfad) == eigener or not os.path.exists(pfad):
                continue
            # Die Status-Datei des Containers behaelt ihren Zeitstempel,
            # auch wenn der Container laengst steht. Sie ist dann kein
            # Beweis fuer eine laufende Instanz — sonst blockierte ein
            # gerade gestoppter Container den Neustart noch 90 Sekunden.
            if (pfad.endswith(DOCKER_STATUS_DATEI)
                    and not container_laeuft("comtux_headless")):
                continue
            with open(pfad) as f:
                daten = json.load(f)
            # Eine bereits verabschiedete Instanz zaehlt nicht als aktiv.
            if daten.get("abschied"):
                continue
            alter = time.time() - os.path.getmtime(pfad)
            if alter <= max_alter:
                return pfad, alter
        except (OSError, ValueError):
            continue
    return None


def default_control_path() -> str:
    """Gegenstueck zu default_status_path() fuer die Steuer-Datei."""
    env = os.environ.get("COMTUX_CONTROL_FILE")
    if env:
        return env
    if os.path.isdir("/data") and os.access("/data", os.W_OK):
        return "/data/comtux_control.json"
    d = os.path.expanduser("~/.local/share/comtux")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "comtux_control.json")


_SETTINGS_OPTIONEN_CACHE = None


def _settings_optionen():
    """Auswahlmoeglichkeiten fuer den Settings-Tab der Web-UI.

    Die Geraeteliste wird einmal zwischengespeichert — sd.query_devices()
    bei jedem Status-Schreibvorgang aufzurufen waere teuer und laesst
    PipeWire zucken.
    """
    global _SETTINGS_OPTIONEN_CACHE
    if _SETTINGS_OPTIONEN_CACHE is None:
        _SETTINGS_OPTIONEN_CACHE = {
            "sprechtempo": [
                {"wert": k, "text": SPRECHTEMPO_TEXT[k],
                 "hinweis": f"Wartezeit {SPRECHTEMPO_PROFILE[k]['start']:.2f}s "
                            f"(regelt zwischen {SPRECHTEMPO_PROFILE[k]['min']:.2f}s "
                            f"und {SPRECHTEMPO_PROFILE[k]['max']:.2f}s)"}
                for k in ("schnell", "normal", "langsam", "sehr_langsam", "auto")
            ],
            "whisper_model": [{"wert": k, "text": t} for k, t in WHISPER_MODELLE],
            "sprache":       [{"wert": k, "text": t} for k, t in SPRACH_OPTIONEN],
            "audio_device":  [{"wert": i, "text": n} for i, n in liste_audio_geraete()],
            # Hauptauftrag 4 — Texte VORLAEUFIG, Wortlaut entscheidet Heiko
            "betriebsart": [
                {"wert": "automatik", "text": "Automatik",
                 "hinweis": "COMTUX prueft die Quellen und nimmt die erste brauchbare."},
                {"wert": "systemstandard", "text": "Systemstandard",
                 "hinweis": "Nur die Standardquelle des Systems (wie KDE)."},
                {"wert": "fest", "text": "Fest",
                 "hinweis": "Nur die eingestellte Quelle; liefert sie nichts, wird das gesagt."},
            ],
            "empfindlichkeit": [{"wert": i, "text": str(i)} for i in range(1, EMPFINDLICHKEIT_MAX + 1)],
        }
    return _SETTINGS_OPTIONEN_CACHE


class StatusPublisher:
    """Veroeffentlicht den COMTUX-Zustand als JSON fuer die Web-UI.

    Beide Oberflaechen benutzen denselben Publisher: die Tkinter-Desktop-GUI
    und die HeadlessGUI im Container. Dadurch zeigen Desktop- und Web-UI
    (Port 7080) denselben Status, dasselbe Log und dieselben Erkennungen.
    Vorher schrieb nur die HeadlessGUI — die Web-UI blieb im Desktop-
    Betrieb leer.

    Geschrieben wird atomar (tmp + os.replace), damit ein mitlesender
    SSE-Stream nie eine halbe Datei sieht.
    """

    def __init__(self, path: str | None = None, log_size: int = 60):
        self.path       = path or default_status_path()
        self._log_size  = log_size
        self._lock      = Lock()
        self._log       = []
        self._status    = "Startet..."
        self._color     = "#00ff00"
        self._recognized = ""
        self._prozesse  = ""      # Zeile OFFEN, siehe laufende_programme()
        self._running   = True
        self._abschied  = None   # gesetzt beim Beenden, siehe verabschieden()

    @staticmethod
    def _ts():
        return datetime.now().strftime("%H:%M:%S")

    # -- Zustand setzen (jede Aenderung schreibt sofort) ----------------
    def set_status(self, text, color=None):
        with self._lock:
            self._status = text
            self._color  = color or "#00ff00"
        self.write()

    def set_recognized(self, text):
        with self._lock:
            self._recognized = text
        self.write()

    def set_prozesse(self, text):
        """Welche Programme der Tabelle laufen — dieselbe Zeile wie OFFEN
        im Reiter HOEREN. Leer heisst: keines oder kein Scan."""
        with self._lock:
            self._prozesse = str(text or "")
        self.write()

    def add_log(self, text):
        with self._lock:
            self._log.append({"ts": self._ts(), "text": text})
            del self._log[:-self._log_size]
        self.write()

    def set_running(self, running: bool):
        with self._lock:
            self._running = bool(running)
        self.write()

    def verabschieden(self, text="COMTUX wurde beendet. "
                                 "Besuche comtux.app fuer Updates."):
        """Letzter Status vor dem Beenden — fuer die Web-UI.

        Ohne diesen Eintrag kann die Web-UI nicht unterscheiden, ob COMTUX
        beendet wurde oder nur die Verbindung haengt: Sie zeigt dann
        endlos "OFFLINE" und versucht weiter zu verbinden. Mit dem
        Abschied zeigt sie denselben Satz, den COMTUX ueber Piper
        ausspricht, und hoert auf zu suchen.
        """
        with self._lock:
            self._status    = "Beendet"
            self._color     = "#666666"
            self._running   = False
            self._abschied  = text
            self._log.append({"ts": self._ts(), "text": text})
            del self._log[:-self._log_size]
        self.write()

    # -- Schreiben -------------------------------------------------------
    def write(self):
        with self._lock:
            payload = {
                "status":     self._status,
                "color":      self._color,
                "recognized": self._recognized,
                "prozesse":   self._prozesse,
                "log":        list(self._log),
                "microphone": ACTIVE_AUDIO_DEVICE_NAME,
                "mikro_zustand": dict(MIKRO_ZUSTAND),    # Hauptauftrag 2: gemessene Ursache, gleichlautend
                "betriebsart": betriebsart(),            # Hauptauftrag 3: automatik | systemstandard | fest
                "erkennung":  erkennung_status(),        # Hauptauftrag 4: Pegel, Rauschen, Schwelle, Regler
                "audiohilfe": dict(AUDIOHILFE),          # Hauptauftrag 4: naechster Schritt bei Befund
                "running":    self._running,
                "updated":    datetime.now().isoformat(timespec="seconds"),
                "commands":   [
                    {"cmd": cmd, "phrase": aliases[0] if aliases else cmd}
                    for cmd, aliases in COMMANDS.items()
                ],
                # Damit die Web-UI ihren Settings-Tab aus Live-Daten
                # aufbauen kann, statt die Listen zu duplizieren.
                "settings": {
                    "sprechtempo":   APPCONFIG.get("sprechtempo", "auto"),
                    "whisper_model": APPCONFIG.get("whisper_model",
                                                   CONFIG["whisper_model"]),
                    "sprache":       APPCONFIG.get("sprache", CONFIG["language"]),
                    "hotword_aktiv": bool(APPCONFIG.get("hotword_aktiv", False)),
                    "audio_device":  APPCONFIG.get("audio_device"),
                    "betriebsart":   betriebsart(),          # Hauptauftrag 4
                    "empfindlichkeit": empfindlichkeit(),    # Hauptauftrag 4
                    "hotword_varianten": list(weckwort_varianten()),   # Hauptauftrag 6
                },
                "settings_options": _settings_optionen(),
                # Gesetzt, sobald COMTUX sich beendet — die Web-UI zeigt
                # dann den Abschied und stellt das Nachverbinden ein.
                "abschied":   self._abschied,
            }
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(payload, f)
            os.replace(tmp, self.path)   # atomares Schreiben
        except Exception:
            pass


# Seit 13.10.2026 wird comtux.app genannt, nicht mehr tuxhs.de: COMTUX
# ist eine Anwendung, und dort wird sie vertrieben. comtux.de zeigt als
# Weiterleitung auf dieselbe Seite. Damit aendert sich die Entscheidung
# vom 12.10.2026 ("tuxhs.de bleibt stehen") bewusst.
#
# Geschrieben steht die Adresse richtig: comtux.app. Gesprochen wird sie
# ohne Punkt und ohne Kommas — "comtux app".
#
# Vorher stand hier "com tux, Punkt A, P, P", buchstabenweise, damit man
# sich die Adresse merken kann. Gehoert hat sich das am 14.10.2026 so:
#
#     Auf Wiedersehen. Besuche com tux, Punkt A, P, P, fuer Updates.
#
# Jede Kommastelle ist eine Pause, und aus einem Abschiedssatz wurde
# eine Buchstabieruebung. Der Punkt im Text kostet dazu noch ein
# gesprochenes "Punkt". Mit dem jetzigen Stimmmodell traegt der glatte
# Satz; "comtux app" ist als Adresse eindeutig genug, die Schreibweise
# steht ja im Fenster und im Kasten daneben.
# Die Rueckfrage vor dem Abschalten.
#
# Sie laeuft ueber speak() und NICHT ueber ansage() — mit Absicht, und
# gegen die Regel von 13.10.2026, dass Zustandsmeldungen bei laufender
# Musik schweigen. Das hier ist keine Zustandsmeldung, sondern eine
# FRAGE an Heiko, und eine Frage, die niemand hoert, ist keine. Wer sie
# nicht hoert, wird abgeschaltet, ohne gefragt worden zu sein — genau
# das ist am 16.10. dreimal passiert.
LEERLAUF_FRAGE = ("Bist du noch da? Sag irgendwas, dann hoere ich "
                  "weiter. Sonst schalte ich ab.")

ABSCHIED_TEXT   = "COMTUX wurde beendet. Besuche comtux.app fuer Updates."
ABSCHIED_GESAGT = "Auf Wiedersehen. Besuche comtux app fuer Updates."


# Riegel fuer den Abschied: gesagt wird er genau einmal.
_ABSCHIED_LOCK   = Lock()
_ABSCHIED_GESAGT = False


def verabschieden(gui=None, sprechen=True):
    """Einheitlicher Abschied: Konsole, Stimme und Web-UI — GENAU EINMAL.

    Es gibt vier Wege, COMTUX zu beenden (Fenster schliessen, Sprach-
    befehl, Strg+C im Headless-Betrieb, Strg+C im GUI-Betrieb). Vorher
    sagte jeder davon seinen eigenen Satz, und keiner teilte es der
    Web-UI mit. Diese Funktion buendelt das.

    Der Riegel kam am 16.10.2026 dazu, auf die Frage "zweimalige
    abschiedsnachricht warum?". Zwei Ursachen, nicht eine:

      1. Die Leerlauf-Abschaltung in audio_loop() rief verabschieden()
         und DANACH beende_komplett() — und beende_komplett()
         verabschiedet selbst. Das war eine Dopplung im Klartext, von
         keinem Signal und keinem Faden verursacht. Der erste Aufruf
         ist weg.
      2. Zwei Behandler koennen gleichzeitig beenden wollen: die
         4.0-Oberflaeche setzt einen eigenen SIGINT-Behandler, und
         signale_verbinden() aus dieser Datei setzt ebenfalls einen.
         Dagegen hilft signale_loesen() — und dieser Riegel, falls
         doch einmal zwei Wege zugleich hier ankommen.

    Der Riegel steht ABSICHTLICH hier und nicht in beende_komplett():
    gedoppelt wurde der Satz, nicht das Beenden. Wer beende_komplett()
    zweimal ruft, soll weiter beendet werden.
    """
    global _ABSCHIED_GESAGT
    with _ABSCHIED_LOCK:
        if _ABSCHIED_GESAGT:
            print(f"{DIM}  (Abschied war schon gesagt — nicht zweimal){RST}",
                  flush=True)
            return
        _ABSCHIED_GESAGT = True

    print(f"{C}  Auf Wiedersehen! Besuche comtux.app fuer Updates.{RST}",
          flush=True)
    pub = getattr(gui, "publisher", None)
    if pub is not None:
        try:
            pub.verabschieden(ABSCHIED_TEXT)
        except Exception:
            pass
    if sprechen:
        try:
            speak(ABSCHIED_GESAGT)
        except BaseException:
            # Bewusst BaseException: ein zweites Strg+C waehrend des
            # Abschieds ist ein KeyboardInterrupt und damit KEINE
            # Exception. Frueher flog er hier heraus, der Satz brach ab
            # und die Dienste wurden nicht mehr gestoppt.
            pass


# Wie lange COMTUX hoechstens auf seinen eigenen Abschied wartet.
#
# Zehn Sekunden und nicht acht: gemessen am 24.10.2026 dauert der Satz
# 8,78 s — 2,4 s Piper-Synthese plus 6,4 s Wiedergabe
# ("[Ton: aplay, 6.4s von 6.3s → Studio 1824c Pro, am Ausgang
# 0.21536]"). Bei acht Sekunden waere er wieder abgeschnitten, diesmal
# nur knapp — und das waere schlimmer, weil es niemandem auffiele.
#
# Eine Grenze braucht es trotzdem: haengt Piper oder aplay, soll COMTUX
# nicht stehenbleiben. Danach greift die Notbremse in
# beende_komplett().
ABSCHIED_MAX_S = 10.0


def abschied_abwarten(gui=None, sprechen: bool = True,
                      grenze: float = ABSCHIED_MAX_S) -> bool:
    """Sagt den Abschied und WARTET, bis er zu Ende ist.

    Gibt True zurueck, wenn der Satz vollstaendig gesagt wurde.

    WARUM es diese Funktion gibt (24.10.2026): "Die Verabschiedung beim
    Beenden ist nicht zu hoeren. 'Ausgabe: Auf Wiedersehen …' steht da,
    aber keine [Ton: aplay …]-Zeile, dann sofort 'Ende'."

    Gefunden in COMTUX_4.py, _beenden_einmal():

        threading.Thread(target=_c39.verabschieden, daemon=True).start()
        fenster.after(0, fenster.destroy)

    Ein DAEMON-Faden, und direkt danach wird das Fenster zerstoert.
    mainloop() kehrt zurueck, main() kehrt zurueck, sys.exit() beendet
    den Prozess — und nimmt den Daemon-Faden mitten im Satz mit. Der
    Kommentar daneben nennt die Absicht ("das Fenster soll nicht so
    lange stehen bleiben"); die Abwaegung kostete aber den GANZEN
    Abschied, nicht nur sein Ende.

    Gemessen wurde dabei: speak() selbst ist in Ordnung — mit dem
    Abschiedssatz direkt gerufen kamen 6,4 s Wiedergabe und am Ausgang
    0.21536 an. Kaputt war nur, wer darauf wartet.

    Ein Faden und kein direkter Aufruf, damit die Grenze gilt: ohne sie
    bliebe COMTUX stehen, wenn Piper oder aplay haengen. Der Faden ist
    ausdruecklich KEIN Daemon — genau das war der Fehler.
    """
    faden = Thread(target=verabschieden,
                   kwargs={"gui": gui, "sprechen": sprechen},
                   name="abschied")
    faden.start()
    faden.join(timeout=grenze)
    if faden.is_alive():
        print(f"{Y}  Der Abschied braucht laenger als {grenze:.0f}s — "
              f"ich beende trotzdem.{RST}", flush=True)
        return False
    return True


# ==============================================================================
# KOMPLETTES BEENDEN — ein Weg fuer alle vier Beendigungsarten
# TUXPLAYER-RHODIUM-STANDARD | Heiko Schaefer | tuxhs.de | GPL-3.0-or-later
# ==============================================================================
# Schliesst jemand das Fenster, muss ALLES stehen: dieser Prozess, die
# Web-UI und die beiden Docker-Container. Blieb der Container laufen,
# schrieb er weiter in seine Status-Datei — und der naechste Start brach
# mit "Es laeuft bereits eine COMTUX-Instanz" ab. Genau das machte
# "comtux-stop" von Hand noetig.
COMTUX_CONTAINER = ("comtux_webui", "comtux_headless")


def status_kandidaten() -> list:
    """Alle Orte, an denen eine COMTUX-Instanz ihren Status ablegt.

    Eine Liste, zwei Nutzer: die Instanz-Pruefung beim Start und das
    Beenden. Frueher stand sie doppelt im Code — eine Aenderung an
    einem Ort haette die andere Seite stillschweigend ausgehebelt.
    """
    return [
        "/data/comtux_status.json",
        os.path.expanduser("~/.local/share/comtux/comtux_status.json"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "docker", "data", "comtux_status.json"),
    ]


DOCKER_STATUS_DATEI = os.path.join("docker", "data", "comtux_status.json")


def container_laeuft(name: str) -> bool:
    """True wenn der Docker-Container gerade laeuft (sonst immer False)."""
    from shutil import which
    if which("docker") is None:
        return False
    try:
        out = subprocess.run(["docker", "ps", "--format", "{{.Names}}"],
                             capture_output=True, text=True,
                             timeout=10).stdout
    except Exception:
        return False
    return name in out.split()


def webui_prozesse() -> list:
    """PIDs der Web-UI-Prozesse auf diesem Rechner.

    Bewusst NICHT "pkill -f comtux_webui.py": das vergleicht gegen die
    ganze Kommandozeile und trifft damit jeden Prozess, in dem der
    Dateiname nur vorkommt — einen Editor mit der Datei im Fenster,
    ein grep, eine Shell. Beim Testen hat genau das die aufrufende
    Shell miterschlagen.

    Geprueft wird stattdessen: Startprogramm ist ein Python, und das
    ausgefuehrte Skript heisst comtux_webui.py. Der eigene Prozess
    bleibt in jedem Fall verschont.
    """
    treffer = []
    eigene = {os.getpid(), os.getppid()}
    try:
        eintraege = os.listdir("/proc")
    except OSError:
        return treffer
    for eintrag in eintraege:
        if not eintrag.isdigit():
            continue
        pid = int(eintrag)
        if pid in eigene:
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                argv = [a for a in f.read().split(b"\0") if a]
        except OSError:
            continue
        if len(argv) < 2:
            continue
        if not os.path.basename(argv[0].decode("utf-8", "replace")).startswith("python"):
            continue
        # Nur das unmittelbar gestartete Skript zaehlt — nicht
        # irgendein Dateiname weiter hinten in der Zeile.
        rest = [a for a in argv[1:] if not a.startswith(b"-")]
        if not rest:
            continue
        if os.path.basename(rest[0].decode("utf-8", "replace")) == "comtux_webui.py":
            treffer.append(pid)
    return treffer


WEBUI_PORT = int(os.environ.get("COMTUX_WEBUI_PORT", "7080") or 7080)


def port_belegt(port: int) -> bool:
    """Hoert auf diesem Port schon jemand?"""
    import socket
    try:
        with socket.socket() as s:
            s.settimeout(0.4)
            return s.connect_ex(("127.0.0.1", port)) == 0
    except OSError:
        return False


def starte_webui() -> bool:
    """Startet die Web-UI auf Port 7080 als eigenen Prozess.

    Seit das Fenster-Schliessen alles mitnimmt — auch die Web-UI und die
    Container — war nach einem Neustart niemand mehr da, der auf 7080
    horcht: der Knopf "Web-Monitor" fuehrte ins Leere. COMTUX bringt sie
    deshalb selbst mit hoch und nimmt sie beim Beenden wieder mit.

    Die Pfade werden ausdruecklich weitergegeben, damit die Web-UI
    dieselbe Status-Datei liest, die dieses Fenster schreibt.
    """
    if webui_prozesse() or port_belegt(WEBUI_PORT):
        return False                      # laeuft schon
    skript = os.path.join(SCRIPT_DIR, "comtux_webui.py")
    if not os.path.exists(skript):
        print(f"{Y}  comtux_webui.py nicht gefunden — kein Web-Monitor{RST}",
              flush=True)
        return False
    umgebung = dict(os.environ)
    umgebung.update({
        "COMTUX_STATUS_FILE":   default_status_path(),
        "COMTUX_CONTROL_FILE":  default_control_path(),
        "COMTUX_SETTINGS_FILE": default_settings_path(),
        "COMTUX_WEBUI_PORT":    str(WEBUI_PORT),
        "PYTHONUNBUFFERED":     "1",
    })
    try:
        subprocess.Popen(
            [sys.executable, skript],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env=umgebung, start_new_session=True)
        print(f"{G}  Web-Monitor gestartet: http://localhost:{WEBUI_PORT}{RST}",
              flush=True)
        return True
    except Exception as e:
        print(f"{Y}  Web-Monitor nicht gestartet: {e}{RST}", flush=True)
        return False


def markiere_beendet(pfad: str) -> bool:
    """Kennzeichnet eine Status-Datei als beendet.

    Nach dem Stoppen behaelt die Datei des Containers ihren frischen
    Zeitstempel. _andere_instanz() wuerde sie darum noch bis zu 90 s
    als lebende Instanz lesen und den Neustart blockieren. Mit dem
    Abschied-Eintrag ist sie eindeutig als beendet gekennzeichnet.

    Geschrieben wird atomar ueber tmp + os.replace: die Datei des
    Containers gehoert einer anderen UID, aber das Verzeichnis ist
    schreibbar — ersetzen geht, hineinschreiben nicht.
    """
    try:
        if not os.path.exists(pfad):
            return False
        with open(pfad) as f:
            daten = json.load(f)
        if not isinstance(daten, dict):
            daten = {}
    except (OSError, ValueError):
        daten = {}
    daten.update({"running": False, "status": "Beendet",
                  "color": "#666666", "abschied": ABSCHIED_TEXT})
    try:
        tmp = pfad + ".tmp"
        with open(tmp, "w") as f:
            json.dump(daten, f)
        os.replace(tmp, pfad)
        return True
    except OSError:
        # Nicht schreibbar: dann faengt container_laeuft() in
        # _andere_instanz() den Fall auf.
        return False


def dienste_stoppen() -> list:
    """Beendet Web-UI und Docker-Container von COMTUX.

    Gibt zurueck, was tatsaechlich gestoppt wurde. Jeder Schritt ist
    einzeln abgesichert — ein fehlendes Docker darf das Beenden von
    COMTUX nie aufhalten.
    """
    gestoppt = []

    # 1. Docker-Container — nur die beiden von COMTUX, nichts anderes.
    laufende = [c for c in COMTUX_CONTAINER if container_laeuft(c)]
    if laufende:
        try:
            subprocess.run(["docker", "stop", "-t", "5", *laufende],
                           capture_output=True, timeout=40)
            gestoppt += ["Container " + c for c in laufende]
        except Exception as e:
            print(f"{Y}  Container nicht gestoppt: {e}{RST}", flush=True)

    # 2. Web-UI auf dem Host (comtux_webui.py ausserhalb von Docker).
    for pid in webui_prozesse():
        try:
            os.kill(pid, signal.SIGTERM)
            gestoppt.append(f"Web-UI (PID {pid})")
        except (ProcessLookupError, PermissionError):
            pass

    # 3. Alle Status-Dateien als beendet kennzeichnen.
    for pfad in status_kandidaten():
        markiere_beendet(pfad)

    return gestoppt


# Die gerade laufende Oberflaeche — damit ein Signal weiss, wem es den
# Abschied ausrichten soll.
AKTIVE_GUI = None


# Hat eine fremde Oberflaeche (COMTUX 4.0) die Signale uebernommen?
#
# Anlass (15.10.2026, aus der Feierabend-Notiz): "4.0 setzt einen
# eigenen SIGINT-Behandler, und das importierte comtux_kern setzt beim
# Laufen EBENFALLS einen. Bei Strg-C feuern beide."
#
# Wer zuletzt signal.signal() ruft, gewinnt — und das ist ein Rennen,
# das von der Ladereihenfolge abhaengt und sich beim naechsten Umbau
# anders entscheidet. Darum eine ausdrueckliche Abmeldung statt
# Hoffnung auf die Reihenfolge: signale_loesen() nimmt die Behandler
# zurueck UND setzt diese Sperre, sodass signale_verbinden() danach
# keine neuen mehr setzt.
SIGNALE_FREMD = False

# Was statt os._exit() geschehen soll, wenn eine fremde Oberflaeche
# das Beenden selbst in der Hand hat. None = COMTUX beendet selbst.
BEENDEN_HOOK = None


def signale_loesen() -> bool:
    """Gibt SIGINT, SIGTERM und SIGHUP zurueck an den Aufrufer.

    Gedacht fuer COMTUX 4.0: die Oberflaeche ruft das, bevor sie ihre
    eigenen Behandler setzt. Danach setzt signale_verbinden() keine
    mehr — auch nicht, wenn es spaeter noch einmal aufgerufen wird.

    Rueckgabe: True, wenn wirklich abgemeldet wurde. In einem
    Nebenfaden geht signal.signal() nicht (ValueError); dann bleibt
    nur die Sperre, und die genuegt, weil 3.9 dann auch keine setzen
    kann.
    """
    global SIGNALE_FREMD
    SIGNALE_FREMD = True
    geloest = False
    for _sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        try:
            signal.signal(_sig, signal.SIG_DFL)
            geloest = True
        except (ValueError, OSError, AttributeError):
            pass
    print(f"{DIM}  Signalbehandler von comtux_kern abgemeldet "
          f"({'erledigt' if geloest else 'nur gesperrt, Nebenfaden'}) — "
          f"die Oberflaeche beendet selbst.{RST}", flush=True)
    return geloest


def signale_verbinden(gui=None):
    """Sauberes Beenden auch bei SIGTERM und SIGHUP.

    Ohne das stirbt COMTUX beim Abmelden, bei "kill" oder beim Stoppen
    durch systemd sofort — ohne Abschied, ohne die Web-UI und die
    Container mitzunehmen, und mit einer Status-Datei, die noch
    "laeuft" behauptet. Der naechste Start wird dann abgewiesen.

    Hat eine fremde Oberflaeche die Signale uebernommen
    (signale_loesen), passiert hier NICHTS mehr — sonst feuern bei
    Strg+C zwei Behandler und der Abschied kommt zweimal.
    """
    global AKTIVE_GUI
    AKTIVE_GUI = gui
    if SIGNALE_FREMD:
        print(f"{DIM}  Signale liegen bei der Oberflaeche — "
              f"comtux_kern setzt keine eigenen.{RST}", flush=True)
        return

    def _beenden(signum, rahmen):
        print(f"\n{C}  Signal {signum} erhalten — COMTUX wird beendet.{RST}",
              flush=True)
        beende_komplett(AKTIVE_GUI, sprechen=(signum != signal.SIGHUP))

    for _sig in (signal.SIGTERM, signal.SIGHUP):
        try:
            signal.signal(_sig, _beenden)
        except (ValueError, OSError, AttributeError):
            pass

    # Strg+C beendet NICHT mehr sofort.
    #
    # Der Anlass steht im Protokoll vom 11.10.2026, 22:45. Dort steht
    #
    #     Hoere zu...
    #     ^S^C
    #     Auf Wiedersehen! Besuche tuxhs.de fuer Updates.
    #
    # Gewollt war, die Musik zu stoppen — beendet wurde die
    # Sprachsteuerung. Fuer die Shell ist Strg+C ein Abbruchsignal, und
    # COMTUX hat gehorcht; fuer den Menschen davor war es ein
    # Tastendruck, der nichts wegraeumen sollte.
    #
    # Darum zwei Stufen, dieselbe Logik wie bei den gefaehrlichen
    # Sprachbefehlen:
    #   - Laeuft Musik, stoppt das erste Strg+C die Musik. Nur die.
    #   - Sonst warnt das erste Strg+C, und erst ein zweites innerhalb
    #     von STRG_C_FENSTER_S beendet COMTUX.
    # Ein harter Ausweg bleibt: Strg+Backslash (SIGQUIT) wirkt sofort.
    def _strg_c(signum, rahmen):
        global _strg_c_zuletzt
        jetzt = time.time()

        _musik_status["wann"] = 0.0      # Zwischenspeicher nicht glauben
        if musik_laeuft():
            kandidaten = _musik_kandidaten()
            if kandidaten:
                _playerctl("-p", kandidaten[0][0], "pause")
                _musik_status["wann"] = 0.0
                print(f"\n{G}  Musik gestoppt. COMTUX laeuft weiter — "
                      f"zum Beenden sag 'comtux beenden' oder druecke "
                      f"zweimal Strg+C.{RST}", flush=True)
                speak("Musik gestoppt.")
                # Bewusst NICHT das Beenden-Fenster oeffnen: ein zweites
                # Strg+C soll nach dem Musikstopp nicht aus Versehen die
                # Sprachsteuerung mitnehmen.
                _strg_c_zuletzt = 0.0
                return

        if jetzt - _strg_c_zuletzt < STRG_C_FENSTER_S:
            print(f"\n{C}  Zweites Strg+C — COMTUX wird beendet.{RST}",
                  flush=True)
            beende_komplett(AKTIVE_GUI)
            return

        _strg_c_zuletzt = jetzt
        print(f"\n{Y}  Strg+C erkannt. COMTUX laeuft weiter.{RST}\n"
              f"{W}  Noch einmal Strg+C innerhalb von "
              f"{STRG_C_FENSTER_S:.0f} Sekunden beendet es, "
              f"oder sag 'comtux beenden'.{RST}", flush=True)
        # Auch sagen, nicht nur drucken. Beim Musikstopp zwei Zweige
        # weiter oben tat COMTUX das laengst — hier fehlte es, und wer
        # nicht gerade ins Terminal sieht, erfuhr nichts.
        #
        # In einem eigenen Thread: das hier IST ein Signalbehandler.
        # Piper und aplay brauchen zusammen gut zwei Sekunden, und so
        # lange darf der Hauptweg nicht stehen — sonst kaeme ein
        # zweites Strg+C in dieser Zeit gar nicht an.
        #
        # Der Satz ist kurz gehalten: das Fenster ist nur fuenf
        # Sekunden breit, ein langer Satz wuerde es selbst auffressen.
        Thread(target=lambda: speak("Noch einmal fuer Beenden."),
               daemon=True).start()

    try:
        signal.signal(signal.SIGINT, _strg_c)
    except (ValueError, OSError, AttributeError):
        pass


def _multiprocessing_aufraeumen() -> None:
    """
    Raeumt Semaphoren auf, die eine Bibliothek angelegt hat.

    os._exit() ueberspringt jede Aufraeumarbeit — darum meldete der
    resource_tracker beim Beenden:
      "UserWarning: resource_tracker: There appear to be 1 leaked
       semaphore objects to clean up at shutdown"

    COMTUX selbst benutzt kein multiprocessing; die Semaphore kommt aus
    einer Abhaengigkeit. _exit_function() ist genau die Aufraeumarbeit,
    die Python bei einem normalen sys.exit() ausfuehrt — hier wird sie
    vor dem harten Ende nachgeholt. Danach ist der resource_tracker
    leer und meldet nichts mehr; lebt er trotzdem noch, wird er
    beendet, sonst warnt er beim Schliessen seiner Pipe.

    Fehler werden geschluckt: das Beenden darf daran nicht haengen.
    """
    try:
        pw_strom_schliessen()
    except Exception:
        pass
    try:
        from multiprocessing import util as _mp_util
        _mp_util._exit_function()
    except Exception:
        pass
    try:
        from multiprocessing import resource_tracker as _rt
        _pid = getattr(getattr(_rt, "_resource_tracker", None), "_pid", None)
        if _pid:
            os.kill(_pid, signal.SIGTERM)
    except Exception:
        pass


def beende_komplett(gui=None, sprechen=True, code=0):
    """Der einzige Weg aus COMTUX heraus — und er kehrt nie zurueck.

    Abschied, Dienste stoppen und Prozessende an genau einer Stelle,
    damit alle vier Wege (Fenster schliessen, Tray-Menue, Sprachbefehl,
    Strg+C) dasselbe tun. Die Dienste werden parallel zum Abschiedssatz
    gestoppt — das Beenden dauert damit nicht laenger als die Stimme.

    Beendet wird mit os._exit(): sys.exit() wartet noch auf die
    atexit-Handler von PortAudio, und genau dort blieb COMTUX mit
    offenem Mikrofon-Stream gelegentlich haengen. Der Lock auf
    /tmp/comtux.lock blieb dann belegt und der naechste Start scheiterte.
    """
    # Notbremse: was auch passiert, nach 25 Sekunden ist dieser Prozess
    # weg. Haengt Piper, aplay oder "docker stop", bleibt sonst ein
    # Fenster-Schliessen ohne Wirkung — und der naechste Start scheitert
    # am Lock. Das Beenden darf nie von einem fremden Programm abhaengen.
    def _notbremse():
        time.sleep(25)
        print(f"{Y}  Beenden hat zu lange gedauert — harter Abbruch.{RST}",
              flush=True)
        _multiprocessing_aufraeumen()
        os._exit(code)

    Thread(target=_notbremse, daemon=True).start()

    # Fenster sofort aus dem Weg — der Rest laeuft im Hintergrund weiter.
    # Ueber die Warteschlange, weil dieser Weg auch aus dem
    # Erkennungs-Thread kommt (Sprachbefehl "beenden"). Beim X-Button
    # ist das Fenster schon weg, siehe on_close().
    # getattr statt master.withdraw: die HeadlessGUI hat ein
    # Ersatz-Fenster ohne withdraw(). Ohne diese Pruefung stirbt das
    # Beenden im Docker-Betrieb an einem AttributeError — ohne
    # Abschied, ohne die Dienste zu stoppen, mit Exit-Code 1.
    master = getattr(gui, "master", None)
    _verbergen = getattr(master, "withdraw", None) if master else None
    if callable(_verbergen):
        gui_spaeter(gui, _verbergen)

    ergebnis = []
    t = Thread(target=lambda: ergebnis.extend(dienste_stoppen()), daemon=True)
    t.start()
    verabschieden(gui, sprechen=sprechen)
    t.join(timeout=45)

    for eintrag in ergebnis:
        print(f"{C}  Gestoppt: {eintrag}{RST}", flush=True)
    # Gegenstueck zur START-Zeile: so steht im Protokoll, wie lange der
    # Lauf ging und ob er ueberhaupt sauber zu Ende kam.
    start_protokollieren(_LAUFENDE_VERSION, "ENDE")
    print(f"{G}  COMTUX ist vollstaendig beendet — sofort neu startbar.{RST}",
          flush=True)
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    _multiprocessing_aufraeumen()
    # Laeuft der Sprach-Loop INNERHALB einer fremden Oberflaeche (4.0),
    # gehoert ihm der Prozess nicht. os._exit() wuerde dort das Fenster
    # mitnehmen, ohne dass es seine eigene Aufraeumarbeit macht — und
    # genau das soll der Leerlauf nicht tun.
    if BEENDEN_HOOK is not None:
        try:
            BEENDEN_HOOK(code)
            return
        except Exception as e:
            print(f"{Y}  Die Oberflaeche konnte nicht beenden ({e}) — "
                  f"harter Abbruch.{RST}", flush=True)
    os._exit(code)


class HeadlessGUI:
    """
    Drop-in Ersatz fuer ComtuxGUI ohne jede Tkinter-Abhaengigkeit.
    gui_spaeter(gui, fn, *args) wird sofort ausgefuehrt — kein Event-Loop.
    Alle Status-Ausgaben landen als strukturierte Logs auf stdout.
    Perfekt fuer Docker-Container-Logs, systemd-Journal und I4.0-Monitoring.
    """

    class _FakeMaster:
        @staticmethod
        def after(delay_ms, fn, *args):
            try:
                fn(*args)
            except Exception:
                pass

    def __init__(self):
        self.running   = True
        self.master    = self._FakeMaster()
        # Gemeinsamer Publisher — identisch zu dem der Desktop-GUI.
        self.publisher     = StatusPublisher()
        self._status_file  = self.publisher.path
        self._control_file = default_control_path()
        self.publisher.set_running(True)

    @staticmethod
    def _ts():
        return datetime.now().strftime("%H:%M:%S")

    def set_status(self, text, color=None):
        print(f"  [{self._ts()}] STATUS  {text}", flush=True)
        self.publisher.set_running(self.running)
        self.publisher.set_status(text, color)

    def set_recognized(self, text):
        print(f"  [{self._ts()}] ERKANNT {text}", flush=True)
        self.publisher.set_recognized(text)

    def add_log(self, text):
        print(f"  [{self._ts()}] LOG     {text}", flush=True)
        self.publisher.add_log(text)

    def refresh_toggle_button(self):
        """Headless hat keinen Button — nur den Lauf-Zustand spiegeln."""
        self.publisher.set_running(self.running)

# ==============================================================================
# TKINTER GUI — vollstaendiger Tkinter-Betrieb (unveraendert erhalten)
# ==============================================================================

def kde_bildschirme() -> list:
    """Die Bildschirme, wie KDE sie selbst fuehrt.

    Rueckgabe: [(prioritaet, x, y, breite, hoehe), ...] — nur
    eingeschaltete und angeschlossene Ausgaenge, nach Prioritaet
    sortiert. Prioritaet 1 ist der Hauptbildschirm aus den
    Anzeigeeinstellungen.

    Warum nicht xrandr: xrandr nennt die Flaeche, KDE nennt die
    ABSICHT. Welchen Schirm der Mensch als Hauptbildschirm eingestellt
    hat, steht nur hier — und genau dort erwartet er ein Startfenster.
    Geprueft am 13.10.2026:

        HDMI-A-2  enabled connected  priority 2  Geometry 0,0 1920x1080
        HDMI-A-1  enabled connected  priority 1  Geometry 1920,0 1920x1080

    Ohne KDE (anderer Desktop, Docker, X ohne kscreen) kommt eine leere
    Liste zurueck und es gilt wieder xrandr.
    """
    try:
        r = subprocess.run(["kscreen-doctor", "-o"],
                           capture_output=True, text=True, timeout=6)
    except Exception:
        return []

    sauber = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout)
    schirme = []
    an = verbunden = False
    prio = 999
    lage = None
    for zeile in sauber.splitlines():
        z = zeile.strip()
        if z.startswith("Output:"):
            if an and verbunden and lage:
                schirme.append((prio,) + lage)
            an = verbunden = False
            prio, lage = 999, None
        elif z == "enabled":
            an = True
        elif z == "connected":
            verbunden = True
        elif z.startswith("priority"):
            try:
                prio = int(z.split()[1])
            except (IndexError, ValueError):
                pass
        elif z.startswith("Geometry:"):
            t = re.search(r"(-?\d+),(-?\d+)\s+(\d+)x(\d+)", z)
            if t:
                lage = (int(t.group(1)), int(t.group(2)),
                        int(t.group(3)), int(t.group(4)))
    if an and verbunden and lage:
        schirme.append((prio,) + lage)

    schirme.sort(key=lambda sch: sch[0])
    return schirme


def _aktives_fenster_position() -> tuple:
    """Mitte des Fensters, in dem gerade gearbeitet wird. (x, y) oder None.

    Besseres Signal als der Mauszeiger, vor allem beim Start: wer COMTUX
    aus einem Terminal startet, hat genau dieses Terminal im Blick — der
    Zeiger dagegen liegt oft noch irgendwo, womoeglich auf einem
    abgeschalteten Schirm.
    """
    try:
        r = subprocess.run(["xdotool", "getactivewindow", "getwindowgeometry"],
                           capture_output=True, text=True, timeout=3)
        lage = re.search(r"Position:\s*(-?\d+),(-?\d+)", r.stdout)
        mass = re.search(r"Geometry:\s*(\d+)x(\d+)", r.stdout)
        if lage:
            x, y = int(lage.group(1)), int(lage.group(2))
            b = int(mass.group(1)) if mass else 0
            h = int(mass.group(2)) if mass else 0
            # xdotool liefert manchmal ein Scheinfenster: Position -1,-1
            # und Groesse 1x1. Darauf darf nichts gebaut werden.
            if (x, y) == (-1, -1) or (0 < b < 50 and 0 < h < 50):
                return None
            return x + b // 2, y + h // 2
    except Exception:
        pass
    return None


def _maus_position() -> tuple:
    """Wo steht der Mauszeiger? (x, y) oder None."""
    try:
        r = subprocess.run(["xdotool", "getmouselocation"],
                           capture_output=True, text=True, timeout=3)
        t = re.search(r"x:(\d+)\s+y:(\d+)", r.stdout)
        if t:
            return int(t.group(1)), int(t.group(2))
    except Exception:
        pass
    return None


def bildschirm_bereich(root) -> tuple:
    """Flaeche des Bildschirms, auf dem COMTUX erscheinen soll.

    Rueckgabe: (x, y, breite, hoehe) in Bildpunkten.

    Tk kennt nur EIN Rechteck: winfo_screenwidth() liefert die Breite
    ALLER Schirme zusammen. Bei zwei Monitoren nebeneinander sind das
    hier 3840 statt 1920 — ein darauf zentriertes Fenster landet genau
    auf der Naht.

    Gewaehlt wird der Schirm, auf dem der MAUSZEIGER steht. Das ist
    nicht Spielerei, sondern der einzige verlaessliche Hinweis darauf,
    wo der Mensch gerade hinsieht: KDE meldet einen Ausgang auch dann
    noch als aktiv, wenn der Monitor ausgeschaltet ist. Am 13.10.2026
    nachgesehen — zwei aktivierte Ausgaenge, nur einer leuchtete. Wer
    in dem Fall den "primaeren" Schirm nimmt, legt das Fenster ins
    Dunkle; der Ladebildschirm war damit verschwunden.

    Faellt der Mauszeiger aus, gilt der primaere Schirm, dann der
    erste. Faellt xrandr ganz aus (Docker, headless, X ohne RandR),
    bleibt es beim bisherigen Verhalten — ein ganzer Bildschirm ab 0,0.
    """
    ganz = (0, 0, root.winfo_screenwidth(), root.winfo_screenheight())

    # Zuerst KDE fragen: dort steht, welchen Schirm der Mensch als
    # Hauptbildschirm eingestellt hat, und welche ueberhaupt
    # eingeschaltet sind. Ein abgeschalteter Ausgang faellt damit von
    # selbst weg — ohne Raten an Mauszeiger oder Fensterlage.
    kde = kde_bildschirme()
    if kde:
        if len(kde) == 1:
            return kde[0][1:]
        # Arbeitet jemand gerade auf einem der Schirme, gilt dieser;
        # sonst der Hauptbildschirm aus den Anzeigeeinstellungen.
        for stelle in (_aktives_fenster_position(), _maus_position()):
            if not stelle:
                continue
            mx, my = stelle
            for _prio, x, y, b, h in kde:
                if x <= mx < x + b and y <= my < y + h:
                    return (x, y, b, h)
        return kde[0][1:]

    try:
        r = subprocess.run(["xrandr", "--listmonitors"],
                           capture_output=True, text=True, timeout=5)
    except Exception:
        return ganz

    bereiche = []
    for zeile in r.stdout.splitlines():
        # " 0: +*HDMI-A-1 1920/598x1080/336+1920+0  HDMI-A-1"
        t = re.search(r"^\s*\d+:\s*\+(\*?)\S*\s+"
                      r"(\d+)/\d+x(\d+)/\d+\+(\d+)\+(\d+)", zeile)
        if t:
            bereiche.append((bool(t.group(1)), int(t.group(4)),
                             int(t.group(5)), int(t.group(2)),
                             int(t.group(3))))
    if not bereiche:
        return ganz
    if len(bereiche) == 1:
        _, x, y, b, h = bereiche[0]
        return (x, y, b, h)

    # Erst das Fenster, in dem gearbeitet wird, dann der Mauszeiger.
    # Beide sagen dasselbe, wenn alles normal laeuft — beim Start aber
    # ist das aktive Fenster verlaesslicher: der Zeiger kann noch auf
    # einem abgeschalteten Schirm liegen. KDE meldet so einen Ausgang
    # weiterhin als aktiv, xrandr nennt ihn also mit.
    for stelle in (_aktives_fenster_position(), _maus_position()):
        if not stelle:
            continue
        mx, my = stelle
        for _p, x, y, b, h in bereiche:
            if x <= mx < x + b and y <= my < y + h:
                return (x, y, b, h)

    for primaer, x, y, b, h in bereiche:
        if primaer:
            return (x, y, b, h)
    _, x, y, b, h = bereiche[0]
    return (x, y, b, h)


def mittig_setzen(fenster, breite: int, hoehe: int) -> None:
    """Setzt ein Fenster mittig auf den Bildschirm, nicht auf die Naht.

    Zum Schluss wird in die Gesamtflaeche hineingezwungen: liefert die
    Bildschirmsuche einmal einen Bereich, den es nicht mehr gibt — ein
    abgezogener Monitor, eine veraltete Angabe —, stuende das Fenster
    sonst ausserhalb und waere unauffindbar. Lieber an der Kante als
    weg.
    """
    wurzel = fenster.winfo_toplevel()
    bx, by, bb, bh = bildschirm_bereich(wurzel)
    x = bx + max(0, (bb - breite) // 2)
    y = by + max(0, (bh - hoehe) // 2)
    try:
        x = max(0, min(x, wurzel.winfo_screenwidth() - breite))
        y = max(0, min(y, wurzel.winfo_screenheight() - hoehe))
    except Exception:
        pass
    fenster.geometry(f"{breite}x{hoehe}+{x}+{y}")


class SplashScreen:
    """Startbild, solange Whisper geladen wird.

    Das Laden des Modells dauert je nach Groesse zwischen wenigen
    Sekunden und ueber einer Minute. Vorher passierte in dieser Zeit
    sichtbar nichts — wer COMTUX ueber ein Menue startet, sieht keine
    Konsole und weiss nicht, ob ueberhaupt etwas laeuft.

    Aufbau wie im STUDIO-MASTER: Name, Version, Fortschrittsbalken und
    eine Zeile, die sagt, woran gerade gearbeitet wird.
    """

    def __init__(self, root, version):
        self.root = root
        self.fenster = tk.Toplevel(root)
        self.fenster.overrideredirect(True)
        self.fenster.configure(bg=TUX_BG)
        b, h = 560, 300
        # Mittig auf dem primaeren Schirm, nicht auf der Mitte beider.
        mittig_setzen(self.fenster, b, h)
        self.fenster.attributes("-topmost", True)

        tk.Frame(self.fenster, bg=TUX_CYAN, height=3).pack(fill="x")

        self._logo = load_logo(
            os.path.join(SCRIPT_DIR, "comtux_logo.png"),
            os.path.join(SCRIPT_DIR, "comtux_logo.png"), size=(300, 104))
        if self._logo:
            tk.Label(self.fenster, image=self._logo,
                     bg=TUX_BG).pack(pady=(26, 0))
        else:
            tk.Label(self.fenster, text="COMTUX", fg=TUX_CYAN, bg=TUX_BG,
                     font=(GUI_FONT, 34, "bold")).pack(pady=(34, 0))

        tk.Label(self.fenster,
                 text=f"Sprachsteuerung fuer Linux   ·   v{version}",
                 fg=TUX_TEXT, bg=TUX_BG, font=F_TEXT).pack(pady=(8, 0))

        stil = ttk.Style()
        stil.configure("Tux.Horizontal.TProgressbar",
                       troughcolor=TUX_FELD, bordercolor=TUX_FELD,
                       background=TUX_CYAN, lightcolor=TUX_CYAN,
                       darkcolor=TUX_CYAN, thickness=10)
        self.balken = ttk.Progressbar(self.fenster, length=420,
                                      mode="determinate",
                                      style="Tux.Horizontal.TProgressbar")
        self.balken.pack(pady=(22, 8))

        self.zeile = tk.Label(self.fenster, text="Startet...",
                              fg=TUX_TEXT, bg=TUX_BG, font=F_KLEIN)
        self.zeile.pack()

        tk.Label(self.fenster,
                 text=f"© 2026 Heiko Schaefer (TUXPLAYER)  ·  {WEB_TEXT}",
                 fg=TUX_TEXT_DIM, bg=TUX_BG,
                 font=F_KLEIN).pack(side="bottom", pady=14)
        self.fenster.update()

    def melden(self, wert: int, text: str):
        """Fortschritt und Zeile setzen — nur aus dem Haupt-Thread."""
        try:
            self.balken["value"] = max(0, min(100, wert))
            self.zeile.config(text=text)
            self.fenster.update()
        except Exception:
            pass

    def schliessen(self):
        try:
            self.fenster.destroy()
        except Exception:
            pass


class ComtuxGUI:
    def __init__(self, master, version):
        self.master  = master
        self.running = True
        self.version = version
        self._logo_img   = None
        self._logo_round = None

        # Ganz zuerst: der Publisher wird schon von set_status/add_log
        # waehrend des Aufbaus benutzt. Derselbe Mechanismus wie in der
        # HeadlessGUI, damit die Web-UI auf 7080 mitlaeuft.
        self.publisher     = StatusPublisher()
        self._status_file  = self.publisher.path
        self._control_file = default_control_path()
        self.publisher.set_running(True)

        # Sagt gui_spaeter(), dass hier eine echte mainloop laeuft und
        # Auftraege darum ueber die Warteschlange gehen muessen.
        self.ist_tk = True

        master.title(f"COMTUX v{version}")
        # Groessere Schrift braucht mehr Platz — aber nie mehr, als der
        # Bildschirm hergibt. Ein fest eingetragenes Mass hat auf einem
        # 1080er Schirm die Fusszeile aus dem Bild geschoben.
        # Mass und Platz richten sich nach EINEM Schirm. Vorher stand
        # hier die Gesamtbreite aller Schirme (bei zwei Monitoren 3840),
        # was auf einem kleinen Einzelschirm zu grosse Fenster ergab.
        _bx, _by, _sb, _sh = bildschirm_bereich(master)
        _bw = min(860, max(680, _sb - 80))
        _bh = min(900, max(560, _sh - 140))
        mittig_setzen(master, _bw, _bh)
        master.minsize(680, 520)
        # Nicht mehr fest "ueber allem": COMTUX lag damit permanent ueber
        # dem Fenster, in dem gerade gearbeitet wurde. Einschaltbar ueber
        # config.json → fenster_immer_oben.
        if APPCONFIG.get("fenster_immer_oben", False):
            master.attributes("-topmost", True)
        master.configure(bg=TUX_BG)
        master.protocol("WM_DELETE_WINDOW", self.on_close)

        # --- Logo: COMTUX-Schrift links + rundes TUXPLAYER-Icon rechts ---
        # ── Kopfzeile ────────────────────────────────────────────────
        # Aufbau und Maße stehen in KOPFZEILE_ENTWURF.md und sind dort
        # verbindlich: die Zahlen hier und die Zeichenflaeche in
        # Inkscape muessen uebereinstimmen.
        #
        # Die Rahmen um die Felder sind am 13.10.2026 entfallen —
        # Heiko: "ohne den haesslichen Rahmen links und rechts vom Logo
        # wuerde das besser aussehen". Was trennt, ist jetzt Abstand,
        # nicht ein Kasten. Damit entsteht Platz fuer ein eigenes Bild.
        #
        # Liegt KOPFZEILE_BILD, wird es als Hintergrund gezeichnet und
        # die Werte kommen an die Koordinaten unten. Liegt es nicht da,
        # bleibt dieselbe Aufteilung ohne Bild. Die Zeichnung ist damit
        # vom Code getrennt: ein neues Bild aendert das Aussehen, ohne
        # dass eine Zeile Python angefasst wird.
        self.kopf_sprache = None
        self.kopf_mikro   = None
        self.kopf_zeit    = None
        self._kopf_letzt  = None
        self._kopf_stop   = Event()
        self._kopf_thread = None
        self.temp_wert    = None
        self.temp_punkt   = None
        self._temp_letzt  = None
        self._temp_stop   = Event()
        self._temp_thread = None

        _kopf = tk.Frame(master, bg=TUX_BG, height=KOPF_HOEHE)
        _kopf.pack(fill="x", pady=(10, 0))
        _kopf.pack_propagate(False)

        # Hintergrundbild, wenn vorhanden.
        self._kopf_bild = None
        if os.path.exists(KOPFZEILE_BILD):
            try:
                self._kopf_bild = load_logo(KOPFZEILE_BILD, KOPFZEILE_BILD,
                                            size=(KOPF_BREITE, KOPF_HOEHE))
            except Exception:
                self._kopf_bild = None
        if self._kopf_bild:
            tk.Label(_kopf, image=self._kopf_bild, bg=TUX_BG,
                     bd=0).place(x=0, y=0)

        def _feld(x, breite, ueberschrift, anker="center"):
            """Ein Feld an fester Stelle — ohne Rahmen, ohne Kasten."""
            kasten = tk.Frame(_kopf, bg=TUX_BG)
            kasten.place(x=x, y=KOPF_FELD_Y, width=breite,
                         height=KOPF_FELD_H)
            if ueberschrift:
                tk.Label(kasten, text=ueberschrift, fg=TUX_TEXT_DIM,
                         bg=TUX_BG, font=F_KLEIN).pack(anchor=anker)
            wert = tk.Label(kasten, text="--", fg=TUX_TEXT, bg=TUX_BG,
                            font=F_TEXT_B)
            wert.pack(anchor=anker)
            return kasten, wert

        _, self.kopf_sprache = _feld(KOPF_X_SPRACHE, KOPF_B_SPRACHE,
                                     "SPRACHE")
        _, self.kopf_mikro   = _feld(KOPF_X_MIKRO, KOPF_B_MIKRO,
                                     "MIKROFON")

        # Logo in der Mitte. Nur EINES: vorher standen hier der
        # COMTUX-Schriftzug UND das runde TUXPLAYER-Zeichen
        # nebeneinander, dazu eine Zeile "COMTUX v3.9.x | comtux.app"
        # direkt darunter — dreimal dieselbe Aussage auf engstem Raum.
        _logo_platz = tk.Frame(_kopf, bg=TUX_BG)
        _logo_platz.place(x=KOPF_X_LOGO, y=4, width=KOPF_B_LOGO,
                          height=KOPF_HOEHE - 8)
        _local_comtux = os.path.join(os.path.dirname(__file__),
                                     "comtux_logo.png")
        self._logo_comtux = load_logo(_local_comtux, _local_comtux,
                                      size=(KOPF_B_LOGO, KOPF_HOEHE - 16))
        if self._logo_comtux and not self._kopf_bild:
            _l = tk.Label(_logo_platz, image=self._logo_comtux, bg=TUX_BG,
                          cursor="hand2", bd=0)
            _l.pack(expand=True)
            _l.bind("<Button-1>", lambda e: webbrowser.open(WEB_URL))

        # CPU-Temperatur. Aufgebaut nur, wenn ein Sensor da ist — ein
        # leeres Feld nimmt Platz und sagt nichts.
        if cpu_temperatur() is not None:
            _box, self.temp_wert = _feld(KOPF_X_CPU, KOPF_B_CPU, "CPU")
            # Der Punkt traegt die Aussage auch fuer jemanden, der
            # Farben schlecht unterscheidet: er wechselt zusaetzlich
            # das Zeichen (● / ◐ / ▲).
            self.temp_punkt = tk.Label(_box, text="●", fg=TUX_GRUEN,
                                       bg=TUX_BG, font=F_KLEIN)
            self.temp_punkt.pack()
            self._temp_anzeigen(cpu_temperatur())
            self._temp_thread = Thread(target=self._temp_schleife,
                                       name="comtux-temp", daemon=True)
            self._temp_thread.start()

        _, self.kopf_zeit = _feld(KOPF_X_DATUM, KOPF_B_DATUM, "DATUM")

        self._kopf_aktualisieren()
        self._kopf_thread = Thread(target=self._kopf_schleife,
                                   name="comtux-kopf", daemon=True)
        self._kopf_thread.start()

        tk.Frame(master, bg=TUX_CYAN, height=2).pack(fill="x", padx=14,
                                                     pady=(10, 2))

        # --- Notebook mit 2 Tabs ---
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=TUX_BG, borderwidth=0,
                        tabmargins=(4, 4, 4, 0))
        # Polsterung bewusst knapp: vier Beschriftungen muessen auch
        # im kleinsten erlaubten Fenster (680 px) nebeneinander passen,
        # sonst schneidet ttk sie wortlos ab.
        style.configure("TNotebook.Tab", background=TUX_FELD,
                        foreground=TUX_TEXT,
                        font=F_TAB, padding=(11, 9), borderwidth=0)
        # Der aktive Tab unterscheidet sich NUR durch den Hintergrund.
        #
        # Vorher sprang die Schrift auf Gruen und das Thema "clam" zog
        # den gewaehlten Tab ueber seine expand-Vorgabe zusammen: beim
        # Klicken wanderte die ganze Leiste. Darum stehen Schriftgroesse,
        # Polsterung und expand hier fuer JEDEN Zustand ausdruecklich
        # gleich — nur die Flaeche wechselt die Farbe.
        # Der aktive Tab ist eine ruhige, dunkle Akzentflaeche mit
        # weisser Schrift. Eine volle Neonflaeche war zwar eindeutig,
        # zog aber den Blick staendig auf die Leiste statt auf den
        # Inhalt. Weiss auf #16343a liegt bei ueber 12:1 Kontrast.
        style.map("TNotebook.Tab",
                  background=[("selected", TUX_CYAN_TIEF),
                              ("active",   "#242424")],
                  foreground=[("selected", "#ffffff"),
                              ("active",   "#ffffff"),
                              ("!selected", TUX_TEXT)],
                  font=[("selected", F_TAB), ("active", F_TAB)],
                  padding=[("selected", (11, 9)), ("active", (11, 9))],
                  expand=[("selected", (0, 0, 0, 0)),
                          ("active",   (0, 0, 0, 0))])

        # ttk bringt mit dem Thema "clam" hellgraue Flaechen und schwarze
        # Schrift mit (#dcdad5 auf schwarz). Mitten in einer dunklen
        # Oberflaeche ist das unlesbar — und es faellt erst auf, wenn man
        # das Fenster wirklich ansieht: in der Mikrofon-Auswahl und an
        # den Scrollbalken. Darum bekommt JEDES hier benutzte ttk-Widget
        # ausdrueckliche Farben, nie die des Themas.
        style.configure("TCombobox",
                        fieldbackground=TUX_FELD, background=TUX_FELD,
                        foreground=TUX_TEXT, arrowcolor=TUX_CYAN,
                        bordercolor="#333333",
                        lightcolor=TUX_FELD, darkcolor=TUX_FELD,
                        selectbackground=TUX_CYAN,
                        selectforeground=TUX_SCHWARZ, padding=7)
        style.map("TCombobox",
                  fieldbackground=[("readonly", TUX_FELD),
                                   ("disabled", "#111111")],
                  foreground=[("readonly", TUX_TEXT),
                              ("disabled", "#888888"),
                              ("focus",    "#ffffff")],
                  background=[("active", "#242424"), ("pressed", "#242424")],
                  arrowcolor=[("active", "#ffffff")])

        # Die aufklappende Liste einer Combobox ist eine Tk-Listbox und
        # hoert nicht auf den ttk-Stil, sondern nur auf die
        # Options-Datenbank. Ohne das klappt weiss mit schwarzer Schrift
        # aus dem dunklen Fenster heraus.
        master.option_add("*TCombobox*Listbox.background",       TUX_FELD)
        master.option_add("*TCombobox*Listbox.foreground",       TUX_TEXT)
        master.option_add("*TCombobox*Listbox.selectBackground", TUX_CYAN)
        master.option_add("*TCombobox*Listbox.selectForeground", TUX_SCHWARZ)
        master.option_add("*TCombobox*Listbox.font",             F_TEXT)

        style.configure("TScrollbar",
                        background="#2a2a2a", troughcolor=TUX_BG_TAB,
                        bordercolor="#222222", arrowcolor=TUX_CYAN,
                        lightcolor="#2a2a2a", darkcolor="#2a2a2a",
                        width=14)
        style.map("TScrollbar",
                  background=[("active", "#3a3a3a"), ("pressed", "#3a3a3a")],
                  arrowcolor=[("active", "#ffffff")])

        nb = ttk.Notebook(master)
        nb.pack(fill="both", expand=True, padx=8, pady=4)

        tab1 = tk.Frame(nb, bg=TUX_BG_TAB)
        tab2 = tk.Frame(nb, bg=TUX_BG_TAB)
        tab3 = tk.Frame(nb, bg=TUX_BG_TAB)
        tab4 = tk.Frame(nb, bg=TUX_BG_TAB)
        tab5 = tk.Frame(nb, bg=TUX_BG_TAB)
        nb.add(tab1, text="● ERKENNUNG")
        nb.add(tab2, text="☰ BEFEHLE")
        nb.add(tab4, text="⚙ EINSTELLUNGEN")
        nb.add(tab3, text="▣ DATENSCHUTZ")
        nb.add(tab5, text="⟳ WARTUNG")

        self._build_tab_listen(tab1)
        self._build_tab_commands(tab2)
        self._build_tab_settings(tab4)
        self._build_tab_privacy(tab3)
        self._build_tab_wartung(tab5)
        # Gemerkt, damit der Sprachbefehl den Reiter nach vorn holen
        # kann — siehe wartung_zeigen().
        self._nb = nb
        self._tab_wartung = tab5

        # --- Uhr (immer sichtbar) ---
        # side="bottom": zuerst Gepacktes sitzt ganz unten. Reihenfolge
        # von unten nach oben also Link, Trennlinie, Uhr.
        link = tk.Label(master,
                        text=f"◎   Besuche {WEB_TEXT} fuer Updates.",
                        fg=TUX_CYAN, bg=TUX_BG_TAB,
                        font=F_TEXT_B, cursor="hand2")
        link.pack(side="bottom", fill="x", ipady=7)
        link.bind("<Button-1>", lambda e: webbrowser.open(WEB_URL))

        tk.Frame(master, bg=TUX_CYAN, height=2).pack(side="bottom", fill="x")

        self.clock_label = tk.Label(master, text="",
                                    fg=TUX_TEXT_DIM, bg=TUX_BG,
                                    font=F_KLEIN)
        self.clock_label.pack(side="bottom", pady=5)
        self._update_clock()
        self._warteschlange_abarbeiten()
        self._set_window_icon()

    def _sektion(self, parent, titel, farbe=None, padx=16):
        """Farbiger Abschnitts-Kopf mit Trennlinie.

        Derselbe Aufbau wie im SESSION-LOG von STUDIO-MASTER: eine
        farbige Linie, darunter eine Kopfzeile mit dem Titel in der
        Akzentfarbe. Damit sieht man auf einen Blick, wo ein Abschnitt
        anfaengt — vorher standen hier nur kleine graue Beschriftungen.

        Gibt das Titel-Label zurueck, damit ein Abschnitt seinen Text
        spaeter aktualisieren kann.
        """
        farbe = farbe or TUX_CYAN
        tk.Frame(parent, bg=farbe, height=2).pack(fill="x", padx=padx,
                                                  pady=(12, 0))
        kopf = tk.Frame(parent, bg=TUX_FELD_KOPF)
        kopf.pack(fill="x", padx=padx)
        lbl = tk.Label(kopf, text="  " + titel, fg=farbe, bg=TUX_FELD_KOPF,
                       font=F_TITEL, anchor="w")
        lbl.pack(fill="x", pady=6)
        return lbl

    def _build_tab_listen(self, parent):
        """Tab 1: Zustand, erkannter Text, Log und der Hauptschalter."""
        self.status_label = tk.Label(parent, text="● Hoere zu...",
                                     fg=TUX_GRUEN, bg=TUX_BG_TAB,
                                     font=F_GROSS)
        self.status_label.pack(pady=(14, 4))

        # --- Erkannter Text ---------------------------------------------
        self._sektion(parent, "ERKANNTER TEXT", TUX_CYAN)
        rec_frame = tk.Frame(parent, bg=TUX_BG_TAB)
        rec_frame.pack(fill="both", expand=True, padx=16)
        rec_scroll = tk.Scrollbar(rec_frame, bg="#2a2a2a",
                                  troughcolor=TUX_BG_TAB, relief="flat",
                                  activebackground="#3a3a3a",
                                  highlightthickness=0, bd=0, width=14)
        rec_scroll.pack(side="right", fill="y")
        self.rec_box = tk.Text(rec_frame, height=4, bg=TUX_FELD,
                               fg=TUX_TEXT, font=F_TEXT,
                               insertbackground=TUX_TEXT,
                               relief="flat", bd=0, padx=10, pady=8,
                               yscrollcommand=rec_scroll.set)
        self.rec_box.pack(side="left", fill="both", expand=True)
        rec_scroll.config(command=self.rec_box.yview)

        # --- Befehle-Log -------------------------------------------------
        self._sektion(parent, "BEFEHLE-LOG")
        self.log_box = tk.Text(parent, height=3, bg=TUX_FELD,
                               fg=TUX_GRUEN, font=F_TEXT,
                               relief="flat", bd=0, padx=10, pady=8,
                               state="disabled")
        self.log_box.pack(fill="x", padx=16)

        # --- Schalter: farbig, beschriftet, volle Breite ------------------
        btn_frame = tk.Frame(parent, bg=TUX_BG_TAB)
        btn_frame.pack(fill="x", padx=16, pady=(14, 14))
        self.btn = tk.Button(btn_frame, text="■   STOPP",
                             command=self.toggle,
                             bg=BTN_STOPP[0], fg=BTN_STOPP[1], font=F_BUTTON,
                             activebackground="#4d2024",
                             activeforeground=BTN_STOPP[1],
                             relief="flat", cursor="hand2", pady=11, bd=0)
        self.btn.pack(fill="x")
        self.dash_btn = tk.Button(
            btn_frame, text=f"◉   WEB-MONITOR   (localhost:{WEBUI_PORT})",
            command=self._web_monitor_oeffnen,
            bg=BTN_AKZENT[0], fg=BTN_AKZENT[1], font=F_BUTTON,
            activebackground="#242424", activeforeground=BTN_AKZENT[1],
            relief="flat", cursor="hand2", pady=9, bd=0)
        self.dash_btn.pack(fill="x", pady=(9, 0))

    def _build_tab_commands(self, parent):
        """Tab 2: Scrollbare Befehlstabelle."""
        self._sektion(parent, "ALLE SPRACHBEFEHLE", TUX_CYAN)

        tree_frame = tk.Frame(parent, bg=TUX_BG_TAB)
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        tree_scroll = tk.Scrollbar(tree_frame, bg="#2a2a2a",
                                   troughcolor=TUX_BG_TAB, relief="flat",
                                   activebackground="#3a3a3a",
                                   highlightthickness=0, bd=0, width=14)
        tree_scroll.pack(side="right", fill="y")

        ts = ttk.Style()
        ts.configure("Cmd.Treeview",
                     background=TUX_FELD, foreground=TUX_TEXT,
                     fieldbackground=TUX_FELD, borderwidth=0,
                     font=F_TEXT, rowheight=30)
        ts.configure("Cmd.Treeview.Heading",
                     background=TUX_FELD_KOPF, foreground=TUX_CYAN,
                     relief="flat", font=F_TEXT_B)
        ts.map("Cmd.Treeview",
               background=[("selected", TUX_CYAN)],
               foreground=[("selected", TUX_SCHWARZ)])
        ts.map("Cmd.Treeview.Heading",
               background=[("active", TUX_FELD_KOPF)])

        tree = ttk.Treeview(tree_frame,
                            columns=("befehl", "aktion", "beispiel"),
                            show="headings",
                            yscrollcommand=tree_scroll.set,
                            style="Cmd.Treeview")
        tree.heading("befehl",   text="Sprachbefehl")
        tree.heading("aktion",   text="Aktion")
        tree.heading("beispiel", text="Beispiel")
        tree.column("befehl",   width=210, anchor="w")
        tree.column("aktion",   width=220, anchor="w")
        tree.column("beispiel", width=190, anchor="w")
        tree.pack(side="left", fill="both", expand=True)
        tree_scroll.config(command=tree.yview)

        rows = [
            ("firefox",             "Firefox oeffnen",          "firefox"),
            ("browser oeffnen",     "Firefox oeffnen",          "browser oeffnen"),
            ("neues fenster",       "Firefox neues Fenster",    "neues fenster"),
            ("terminal",            "Neues Terminal oeffnen",   "terminal"),
            ("screenshot",          "Screenshot machen",        "screenshot"),
            ("zeige desktop",       "Desktop anzeigen",         "zeige desktop"),
            ("gimp",                "GIMP starten",             "gimp"),
            ("inkscape",            "Inkscape starten",         "inkscape"),
            ("blender",             "Blender 3D starten",       "blender"),
            ("audacity",            "Audacity starten",         "audacity"),
            ("freetube",            "FreeTube starten",         "freetube"),
            ("telegram",            "Telegram oeffnen",         "telegram"),
            ("vlc",                 "VLC starten",              "vlc"),
            ("obs",                 "OBS starten",              "obs"),
            ("bitwig",              "Bitwig Studio starten",    "bitwig"),
            ("kdenlive",            "Kdenlive starten",         "kdenlive"),
            ("writer",              "LibreOffice Writer",       "writer"),
            ("calc",                "LibreOffice Calc",         "calc"),
            ("impress",             "LibreOffice Impress",      "impress"),
            ("email",               "Thunderbird oeffnen",      "email"),
            ("code",                "VS Code oeffnen",          "code"),
            ("dateimanager",        "Dolphin oeffnen",          "dateimanager"),
            ("play",                "Musik abspielen",          "play"),
            ("pause",               "Musik pausieren",          "pause"),
            ("naechster song",      "Naechsten Track",          "naechster song"),
            ("vorheriger song",     "Vorherigen Track",         "vorheriger song"),
            ("musik aus",           "Wiedergabe stoppen",       "musik aus"),
            ("lautstaerke hoch",    "Lautstaerke +10%",         "lautstaerke hoch"),
            ("lautstaerke runter",  "Lautstaerke -10%",         "lautstaerke runter"),
            ("lautstaerke maximal", "Lautstaerke 100%",         "lautstaerke maximal"),
            ("stumm",               "Ton stumm/an",             "stumm"),
            ("mikrofon an",         "Mikrofon aktivieren",      "mikrofon an"),
            ("mikrofon aus",        "Mikrofon deaktivieren",    "mikrofon aus"),
            ("audio neu starten",   "PipeWire neustarten",      "audio neu starten"),
            ("bildschirm sperren",  "Bildschirm sperren",       "bildschirm sperren"),
            ("suspend",             "Ruhezustand (2x bestätigen!)",    "suspend"),
            ("herunterfahren",      "PC ausschalten (2x bestätigen!)", "herunterfahren"),
            ("neu starten",         "PC neustarten (2x bestätigen!)",  "neu starten"),
            ("firefox beenden",     "Firefox schliessen",       "firefox beenden"),
            ("gimp beenden",        "GIMP schliessen",          "gimp beenden"),
            ("hilfe",               "Befehle anzeigen",         "hilfe"),
            ("comtux beenden",      "COMTUX beenden",           "comtux beenden"),
            ("auf wiedersehen",     "COMTUX beenden",           "auf wiedersehen"),
        ]
        for row in rows:
            tree.insert("", "end", values=row)

    def _build_tab_wartung(self, parent):
        """Tab 5: Systemwartung — Ablauf, Auswahl, Passwort, Protokoll.

        Hier in Tkinter gebaut, wie die anderen vier Reiter. Qt-Widgets
        liessen sich nicht einhaengen: Qt und Tk haben jeder eine eigene
        Hauptschleife, und PyQt6 ist aus dem venv von COMTUX gar nicht
        importierbar (es liegt im System-Python). Das eigene Qt-Fenster
        bleibt daneben bestehen — der Knopf unten oeffnet es.

        Gerechnet wird in beiden Faellen mit derselben Logik aus
        comtux_update.py. Die kommt ohne Qt aus, genau dafuer ist die
        Datei so geschnitten.
        """
        self._sektion(parent, "SYSTEMWARTUNG")

        tk.Label(parent,
                 text="Was bei \u201eSystemupdate\u201c passiert — in dieser "
                      "Reihenfolge, und beim ersten Fehler ist Schluss:",
                 fg=TUX_TEXT, bg=TUX_BG_TAB, font=F_TEXT,
                 justify="left", anchor="w"
                 ).pack(anchor="w", padx=18, pady=(8, 2))
        tk.Label(parent,
                 text="1.  paru -Syu          Systempakete UND AUR in einem Zug\n"
                      "2.  flatpak update     Flatpaks auf den neuen Stand\n"
                      "3.  flatpak uninstall  Laufzeiten weg, die keiner braucht\n"
                      "4.  Zwischenspeicher   abgebrochene Downloads entfernen\n"
                      "5.  paccache -r        alte Paketdateien, letzte 3 bleiben",
                 fg=TUX_TEXT_DIM, bg=TUX_BG_TAB, font=F_TEXT,
                 justify="left", anchor="w"
                 ).pack(anchor="w", padx=34, pady=(0, 6))

        # ── Auswahl ──────────────────────────────────────────────────
        wahl = tk.Frame(parent, bg=TUX_BG_TAB)
        wahl.pack(anchor="w", padx=18, pady=(2, 6))
        self._w_aur = tk.BooleanVar(value=True)
        self._w_flat = tk.BooleanVar(value=True)
        for var, text in ((self._w_aur, "Systempakete und AUR (paru)"),
                          (self._w_flat, "Flatpaks")):
            tk.Checkbutton(wahl, text=text, variable=var,
                           fg=TUX_TEXT, bg=TUX_BG_TAB, font=F_TEXT,
                           activebackground=TUX_BG_TAB,
                           activeforeground=TUX_CYAN,
                           selectcolor=TUX_FELD,
                           highlightthickness=0, bd=0,
                           anchor="w").pack(anchor="w")

        # ── Ampel ────────────────────────────────────────────────────
        self._w_ampel = tk.Label(parent, text="\u25cb  noch nicht geprueft",
                                 fg=TUX_TEXT_DIM, bg=TUX_BG_TAB, font=F_TEXT_B,
                                 anchor="w")
        self._w_ampel.pack(anchor="w", padx=18, pady=(4, 4))

        # ── Passwort ─────────────────────────────────────────────────
        pw_reihe = tk.Frame(parent, bg=TUX_BG_TAB)
        pw_reihe.pack(anchor="w", fill="x", padx=18, pady=(2, 4))
        tk.Label(pw_reihe, text="Administrator-Passwort:",
                 fg=TUX_TEXT, bg=TUX_BG_TAB, font=F_TEXT
                 ).pack(side="left")
        # show="*" ist in Tk, was EchoMode.Password in Qt ist: die
        # Eingabe erscheint verdeckt. Sie wird nicht gespeichert, nicht
        # protokolliert und nicht gesprochen — siehe wartung_starten().
        self._w_pw = tk.Entry(pw_reihe, show="*", width=26,
                              bg=TUX_FELD, fg=TUX_TEXT, font=F_TEXT,
                              insertbackground=TUX_CYAN,
                              relief="flat", bd=4)
        self._w_pw.pack(side="left", padx=(8, 8))
        tk.Label(pw_reihe,
                 text="wird verdeckt, nicht gespeichert, nicht vorgelesen",
                 fg=TUX_TEXT_DIM, bg=TUX_BG_TAB, font=F_TEXT
                 ).pack(side="left")

        # ── Knoepfe ──────────────────────────────────────────────────
        knopf = tk.Frame(parent, bg=TUX_BG_TAB)
        knopf.pack(anchor="w", padx=18, pady=(4, 6))
        for text, ruf in (("Nach Updates suchen",
                           lambda: paketstand_pruefen(self, sprechen=True)),
                          ("Systemupdate starten", self.wartung_starten),
                          ("In eigenem Fenster oeffnen",
                           lambda: systemupdate_oeffnen(self)),
                          ("Im Terminal oeffnen", self.wartung_terminal)):
            tk.Button(knopf, text=text, command=ruf,
                      bg=TUX_CYAN_TIEF, fg=TUX_TEXT, font=F_TEXT,
                      activebackground=TUX_CYAN, activeforeground=TUX_SCHWARZ,
                      relief="flat", bd=0, padx=12, pady=6
                      ).pack(side="left", padx=(0, 8))

        # ── Protokoll ────────────────────────────────────────────────
        rahmen = tk.Frame(parent, bg=TUX_BG_TAB)
        rahmen.pack(fill="both", expand=True, padx=16, pady=(4, 10))
        rolle = tk.Scrollbar(rahmen, bg="#2a2a2a", troughcolor=TUX_BG_TAB,
                             relief="flat", activebackground="#3a3a3a",
                             highlightthickness=0, bd=0, width=14)
        rolle.pack(side="right", fill="y")
        self._w_log = tk.Text(rahmen, bg=TUX_FELD, fg=TUX_TEXT, font=F_TEXT,
                              relief="flat", bd=0, padx=10, pady=8,
                              wrap="word", yscrollcommand=rolle.set,
                              state="disabled", cursor="arrow")
        self._w_log.pack(side="left", fill="both", expand=True)
        rolle.config(command=self._w_log.yview)
        self.wartung_log("Noch nichts getan. \u201eNach Updates suchen\u201c "
                         "fragt die Paketquellen ab — das braucht keine "
                         "Administratorrechte.")

    # ── Hilfsmittel des Wartungsreiters ──────────────────────────────
    def wartung_log(self, text):
        """Schreibt ins Protokoll des Reiters. Aus jedem Faden sicher."""
        def _schreiben():
            feld = getattr(self, "_w_log", None)
            if feld is None:
                return
            feld.config(state="normal")
            feld.insert("end", text.rstrip("\n") + "\n")
            feld.see("end")
            feld.config(state="disabled")
        gui_spaeter(self, _schreiben)

    def wartung_ampel(self, ampel, text):
        """Haelt die Anzeige im Reiter mit der Sprachausgabe gleich."""
        farbe = {"gruen": TUX_GRUEN, "gelb": TUX_ORANGE,
                 "rot": TUX_ROT}.get(ampel, TUX_TEXT_DIM)
        def _setzen():
            marke = getattr(self, "_w_ampel", None)
            if marke is not None:
                marke.config(text=f"\u25cf  {text}", fg=farbe)
        gui_spaeter(self, _setzen)

    def wartung_zeigen(self):
        """Holt den Wartungsreiter nach vorn (fuer den Sprachbefehl)."""
        def _vor():
            nb = getattr(self, "_nb", None)
            tab = getattr(self, "_tab_wartung", None)
            if nb is not None and tab is not None:
                try:
                    nb.select(tab)
                    self.master.deiconify()
                    self.master.lift()
                except Exception:
                    pass
        gui_spaeter(self, _vor)

    def wartung_terminal(self):
        import comtux_update as cu
        quellen = cu.verfuegbare_quellen()
        befehl = cu.ablauf_als_text(
            cu.ablauf_bauen(quellen, True)).replace(" --noconfirm", "")
        geklappt, meldung = cu.im_terminal(befehl)
        self.wartung_log(meldung)

    def wartung_starten(self):
        """Fuehrt den Ablauf aus — im Hintergrund, mit Sprachfuehrung.

        Das Passwort wird aus dem Feld geholt, sofort daraus geloescht
        und nur an die Standardeingabe von sudo weitergereicht. Es geht
        nicht ins Protokoll, nicht in die Sprachausgabe und nicht in
        config.json.

        Alles Langlaufende steckt im Faden: ein Systemupdate dauert
        Minuten, und weder das Fenster noch der Erkennungs-Loop duerfen
        darauf warten.
        """
        import comtux_update as cu

        pw = self._w_pw.get()
        self._w_pw.delete(0, "end")

        mit_aur  = bool(self._w_aur.get())
        mit_flat = bool(self._w_flat.get())
        quellen = cu.verfuegbare_quellen()
        if not mit_flat:
            quellen = dict(quellen, flatpak=False)
        ablauf = cu.ablauf_bauen(quellen, mit_aur or mit_flat)

        self.wartung_ampel("gelb", "Aktualisierung vorbereitet")
        self.wartung_log("\n" + "─" * 60)
        self.wartung_log("Ablauf: " + cu.ablauf_als_text(ablauf))

        def _lauf():
            if cu.sudo_offen():
                ansage("Administratorrechte liegen vor. "
                       "Aktualisiere Pakete.", self)
            elif not pw:
                self.wartung_ampel("rot", "Passwort fehlt")
                self.wartung_log("Kein Passwort eingegeben — abgebrochen.")
                ansage("Bitte gib dein Administrator-Passwort ein.", self)
                return
            else:
                speak("System-Update gestartet. Bitte gib dein "
                      "Administrator-Passwort ein.")
                if not cu.sudo_pruefen(pw):
                    self.wartung_ampel("rot", "Passwort falsch")
                    self.wartung_log("Passwort falsch — nichts ausgefuehrt.")
                    ansage("Passwort falsch. Bitte erneut versuchen.", self)
                    return
                ansage("Passwort akzeptiert. Aktualisiere System, AUR und "
                       "Flatpaks." if (mit_aur and mit_flat)
                       else "Passwort akzeptiert. Aktualisiere Pakete.", self)

            self.wartung_ampel("gelb", "Aktualisierung laeuft ...")
            gesammelt, code = [], 0
            for name, befehl, braucht_sudo in ablauf:
                self.wartung_log(f"\n── {name} ──")
                if braucht_sudo:
                    for z in cu.sudo_lauf(befehl, pw):
                        if z.startswith("__ENDE__"):
                            code = int(z[len("__ENDE__"):] or -1)
                            break
                        gesammelt.append(z)
                        self.wartung_log(z)
                else:
                    try:
                        lauf = subprocess.Popen(
                            befehl, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1)
                    except OSError as e:
                        self.wartung_log(f"{name}: {e}")
                        code = -1
                        break
                    for z in lauf.stdout:
                        z = z.rstrip("\n")
                        gesammelt.append(z)
                        self.wartung_log(z)
                    lauf.wait()
                    code = lauf.returncode
                if code != 0:
                    self.wartung_log(f"\n'{name}' endete mit Code {code} "
                                     f"— abgebrochen.")
                    break

            if code == 0:
                self.wartung_ampel("gruen", "Aktualisierung abgeschlossen")
                ansage("Update erfolgreich abgeschlossen.", self)
                PAKETSTAND["ampel"] = "gruen"
                PAKETSTAND["text"] = "System ist aktuell"
                return

            self.wartung_ampel("rot", "Aktualisierung fehlgeschlagen")
            befunde = cu.konflikt_analysieren("\n".join(gesammelt))
            if not befunde:
                ansage("Die Aktualisierung ist fehlgeschlagen.", self)
                return
            for b in befunde:
                self.wartung_log(
                    f"\n━━ {b.titel} ━━\n"
                    f"WAS:   {b.was}\n"
                    f"WARUM: {b.warum}\n"
                    f"WIE:   {b.wie}"
                    + (f"\nBefehl: {b.befehl}" if b.befehl else ""))
            for b in befunde[:2]:
                ansage(b.gesprochen, self)

        Thread(target=_lauf, name="comtux-wartung", daemon=True).start()

    def _build_tab_privacy(self, parent):
        """Tab 3: Datenschutz / DSGVO — liest PRIVACY.md."""
        self._sektion(parent, "DATENSCHUTZ & DSGVO-KONFORMITAET")
        tk.Label(parent,
                 text="Alle Sprachdaten werden ausschließlich lokal verarbeitet.",
                 fg=TUX_TEXT, bg=TUX_BG_TAB,
                 font=F_TEXT).pack(anchor="w", padx=18, pady=(8, 4))

        txt_frame = tk.Frame(parent, bg=TUX_BG_TAB)
        txt_frame.pack(fill="both", expand=True, padx=16, pady=4)

        scroll = tk.Scrollbar(txt_frame, bg="#2a2a2a", troughcolor=TUX_BG_TAB,
                              relief="flat", activebackground="#3a3a3a",
                              highlightthickness=0, bd=0, width=14)
        scroll.pack(side="right", fill="y")

        txt = tk.Text(txt_frame,
                      bg=TUX_FELD, fg=TUX_TEXT,
                      font=F_TEXT,
                      relief="flat", bd=0, padx=10, pady=8,
                      wrap="word", state="normal",
                      yscrollcommand=scroll.set,
                      cursor="arrow")
        txt.pack(side="left", fill="both", expand=True)
        scroll.config(command=txt.yview)

        # Seit V3.9.86 ueber privacy_text() — dieselbe Quelle fuer
        # 4.0, das hier vorher vier eingetippte Zeilen zeigte.
        txt.insert("1.0", privacy_text(self.version))
        txt.config(state="disabled")

        # DSGVO-Status-Leiste
        status_frame = tk.Frame(parent, bg=TUX_FELD)
        status_frame.pack(fill="x", padx=16, pady=(8, 14))
        for chk in [f"✔  {p}" for p in DSGVO_PUNKTE]:
            tk.Label(status_frame, text=chk,
                     fg=TUX_GRUEN, bg=TUX_FELD,
                     font=F_KLEIN).pack(side="left", padx=10, pady=7)

    def _set_window_icon(self):
        self._logo_round = load_logo_round(LOGO_MAIN_FILE, size=64)
        if self._logo_round:
            try:
                self.master.iconphoto(True, self._logo_round)
            except:
                pass

    def _web_monitor_oeffnen(self):
        """Web-Monitor im Browser zeigen — und vorher starten, falls noetig."""
        if starte_webui():
            self.add_log("Web-Monitor wird gestartet...")
            # Der Server braucht einen Moment, bis er horcht.
            self.master.after(
                1200, lambda: webbrowser.open(f"http://localhost:{WEBUI_PORT}"))
        else:
            webbrowser.open(f"http://localhost:{WEBUI_PORT}")

    def _update_clock(self):
        self.clock_label.config(text=datetime.now().strftime("%Y-%m-%d  %H:%M:%S"))
        self.master.after(1000, self._update_clock)

    # ------------------------------------------------------------------
    # Kopfzeile: Sprache, Mikrofon, Datum
    # ------------------------------------------------------------------
    WOCHENTAGE = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")

    def _kopf_werte(self) -> tuple:
        """Was gerade in der Kopfzeile stehen soll. (Sprache, Mikro, Zeit)."""
        eingestellt = str(APPCONFIG.get("sprache", "auto")).lower()
        if eingestellt in ("auto", "none", ""):
            # Bei Automatik zaehlt, was Whisper zuletzt WIRKLICH erkannt
            # hat — "auto" allein sagt dem Zuschauer nichts.
            sprache = f"auto · {LETZTE_SPRACHE.upper()}" if LETZTE_SPRACHE \
                      else "auto"
        else:
            sprache = eingestellt.upper()

        mikro = ACTIVE_AUDIO_DEVICE_NAME or "--"
        if ACTIVE_PW_QUELLE:
            mikro = _PW_BESCHREIBUNG.get(ACTIVE_PW_QUELLE) or mikro
        # Der volle PipeWire-Name sprengt jede Kopfzeile.
        if len(mikro) > 26:
            mikro = mikro[:25] + "…"

        # Zwei Zeilen statt einer. In einer Zeile wurde am 13.10.2026
        # beidseitig abgeschnitten — aus "Di 13.10.2026  22:12:05" wurde
        # "3.10.2026  22:1". Ein Label kuerzt links UND rechts, man
        # sieht also nicht einmal, dass etwas fehlt.
        jetzt = datetime.now()
        zeit = (f"{self.WOCHENTAGE[jetzt.weekday()]} "
                f"{jetzt.strftime('%d.%m.%Y')}\n"
                f"{jetzt.strftime('%H:%M:%S')}")
        return sprache, mikro, zeit

    def _kopf_schleife(self):
        """Haelt die Kopfzeile aktuell — eigener Thread, im Sekundentakt.

        Gleicher Weg wie beim Temperatur-Widget: gelesen wird hier,
        angezeigt ueber gui_spaeter() im Haupt-Thread. Und angestossen
        wird nur bei einer Aenderung, sonst laeuft jede Sekunde ein
        config() durch die Warteschlange — das ist das Flackern, das man
        bei fortlaufend neu gesetzten Labels sieht.
        """
        while not self._kopf_stop.is_set():
            try:
                werte = self._kopf_werte()
            except Exception:
                werte = None
            if werte and werte != self._kopf_letzt:
                gui_spaeter(self, self._kopf_anzeigen, werte)
            self._kopf_stop.wait(1.0)

    def _kopf_anzeigen(self, werte):
        """Setzt die drei Felder. Laeuft im Haupt-Thread."""
        self._kopf_letzt = werte
        sprache, mikro, zeit = werte
        if self.kopf_sprache:
            self.kopf_sprache.config(text=sprache)
        if self.kopf_mikro:
            self.kopf_mikro.config(text=mikro)
        if self.kopf_zeit:
            self.kopf_zeit.config(text=zeit)

    def _kopf_aktualisieren(self):
        """Einmal sofort setzen, damit beim Aufbau nichts leer bleibt."""
        try:
            self._kopf_anzeigen(self._kopf_werte())
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Temperatur-Widget
    # ------------------------------------------------------------------
    def _temp_schleife(self):
        """Liest die Temperatur im Sekundentakt — in einem eigenen Thread.

        Warum nicht einfach an die Uhr haengen: der Haupt-Thread baut das
        Fenster und arbeitet die Anzeige-Warteschlange ab. Jeder
        Dateizugriff darin ist eine Stelle, an der das Fenster stehen
        bleiben kann. Ein sysfs-Lesen dauert zwar nur Mikrosekunden —
        aber auf einem haengenden USB-Sensor kann open() blockieren, und
        dann steht die ganze Oberflaeche.

        Die Anzeige selbst faellt NICHT hier, sondern ueber
        gui_spaeter(): Tkinter darf nur aus dem Haupt-Thread angefasst
        werden. Denselben Weg nimmt jede andere Meldung aus dem
        Erkennungs-Loop.

        wait() statt sleep(): so endet der Thread beim Schliessen sofort
        und haengt nicht noch eine Sekunde nach.
        """
        while not self._temp_stop.is_set():
            try:
                grad = cpu_temperatur()
            except Exception:
                grad = None
            # Nur bei einer Aenderung anstossen. Sonst laeuft jede
            # Sekunde ein config() durch die Warteschlange, obwohl sich
            # nichts geaendert hat — das ist das Flackern, das man bei
            # fortlaufend neu gesetzten Labels sieht.
            if grad != self._temp_letzt:
                gui_spaeter(self, self._temp_anzeigen, grad)
            self._temp_stop.wait(1.0)

    def _temp_anzeigen(self, grad):
        """Setzt Zahl, Farbe und Zeichen. Laeuft im Haupt-Thread."""
        if not self.temp_wert:
            return
        self._temp_letzt = grad
        if grad is None:
            # Sensor zwischendurch weg (Kernelmodul neu geladen, Geraet
            # ab). Nicht auf 0 springen — eine 0 sieht aus wie eine
            # Messung und ist keine.
            self.temp_wert.config(text="--°C", fg=TUX_TEXT_DIM)
            self.temp_punkt.config(text="○", fg=TUX_TEXT_DIM)
            return
        if grad > TEMP_KRIT:
            zeichen = "▲"
        elif grad > TEMP_WARM:
            zeichen = "◐"
        else:
            zeichen = "●"
        farbe = temp_farbe(grad)
        self.temp_wert.config(text=f"{grad}°C", fg=farbe)
        self.temp_punkt.config(text=zeichen, fg=farbe)

    def _temp_beenden(self):
        """Haelt die Lesethreads an. Wird aus on_close() gerufen."""
        self._temp_stop.set()
        self._kopf_stop.set()

    def _warteschlange_abarbeiten(self):
        """Auftraege fremder Threads ausfuehren — im Haupt-Thread.

        Pro Durchgang begrenzt: haette ein Thread sehr viele Auftraege
        auf einmal abgelegt, bliebe das Fenster sonst waehrend des
        Abarbeitens stehen. Ein Fehler in einem Auftrag darf die
        Abarbeitung nie beenden, sonst steht die Anzeige fuer immer.
        """
        for _ in range(60):
            try:
                fn, args = GUI_WARTESCHLANGE.get_nowait()
            except _queue.Empty:
                break
            try:
                fn(*args)
            except Exception as e:
                print(f"{Y}  Anzeige-Auftrag fehlgeschlagen: {e}{RST}",
                      flush=True)
        self.master.after(40, self._warteschlange_abarbeiten)

    # Jede Anzeige-Aenderung geht zusaetzlich an den Publisher, damit die
    # Web-UI auf Port 7080 exakt dasselbe zeigt wie dieses Fenster.
    def set_status(self, text, color="#00ff00"):
        self.status_label.config(text=f"● {text}", fg=color)
        self.publisher.set_running(self.running)
        self.publisher.set_status(text, color)

    def set_recognized(self, text):
        ts = datetime.now().strftime("%H:%M")
        self.rec_box.insert("end", f"[{ts}] {text}\n")
        self.rec_box.see("end")
        # max_verlauf: älteste Zeilen löschen wenn Limit überschritten
        max_lines = APPCONFIG.get("max_verlauf", 20)
        total = int(self.rec_box.index("end-1c").split(".")[0])
        if total > max_lines + 1:
            self.rec_box.delete("1.0", f"{total - max_lines}.0")
        self.publisher.set_recognized(text)

    def add_log(self, text):
        self.log_box.config(state="normal")
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_box.insert("end", f"{ts}  {text}\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")
        self.publisher.add_log(text)

    # ------------------------------------------------------------------
    # Settings-Tab
    # ------------------------------------------------------------------
    def _build_tab_settings(self, parent):
        """Tab: alle Einstellungen an einem Ort, Speicherung in config.json.

        Jede Einstellung wirkt sofort: der Erkennungs-Loop uebernimmt
        sie beim naechsten Frame — Mikrofon, Sprache und Sprechtempo
        ohne Unterbrechung, das Whisper-Modell mit kurzer Ladezeit.
        """
        self._set_vars = {}

        aussen = tk.Frame(parent, bg=TUX_BG_TAB)
        aussen.pack(fill="both", expand=True, padx=2, pady=2)

        # Scrollbarer Bereich — der Tab wird laenger als das Fenster.
        leinwand = tk.Canvas(aussen, bg=TUX_BG_TAB, highlightthickness=0)
        rollbar  = ttk.Scrollbar(aussen, orient="vertical", command=leinwand.yview)
        inhalt   = tk.Frame(leinwand, bg=TUX_BG_TAB)
        inhalt.bind("<Configure>",
                    lambda e: leinwand.configure(scrollregion=leinwand.bbox("all")))
        _fenster = leinwand.create_window((0, 0), window=inhalt, anchor="nw")
        leinwand.bind("<Configure>",
                      lambda e: leinwand.itemconfig(_fenster, width=e.width))
        leinwand.configure(yscrollcommand=rollbar.set)
        leinwand.pack(side="left", fill="both", expand=True)
        rollbar.pack(side="right", fill="y")
        # Mausrad: scrollt den Tab — und veraendert nichts.
        #
        # Zwei Fehler steckten hier. Erstens bind_all: das gilt fuer das
        # GANZE Fenster, also hat das Rad ueber der Befehlstabelle den
        # Einstellungen-Tab mitgescrollt. Zweitens bringt ttk.Combobox
        # eigene Rad-Bindungen mit, die den ausgewaehlten Wert
        # weiterschalten — Scrollen ueber der Mikrofon-Auswahl hat also
        # still das Mikrofon umgestellt. Nachgemessen: ein Radschritt,
        # und aus "B" wurde "A".
        #
        # "break" am Ende der eigenen Bindung verhindert, dass die
        # Klassenbindung der Combobox danach noch zum Zug kommt.
        def _rad(richtung):
            leinwand.yview_scroll(richtung, "units")
            return "break"

        def rad_binden(widget):
            widget.bind("<Button-4>",   lambda e: _rad(-2))
            widget.bind("<Button-5>",   lambda e: _rad(2))
            widget.bind("<MouseWheel>", lambda e: _rad(-2 if e.delta > 0 else 2))
            for kind in widget.winfo_children():
                rad_binden(kind)

        self._rad_binden = rad_binden
        rad_binden(leinwand)

        def abschnitt(titel, untertitel="", farbe=None):
            """Abschnitts-Kopf; gibt das Untertitel-Label zurueck.

            Aufbau wie im Einstellungs-Dialog von DaVinci Resolve: eine
            farbige Trennlinie, eine abgesetzte Kopfzeile, darunter der
            erklaerende Text in voller Lesegroesse. Vorher war der
            Untertitel 9pt in #888888 — ohne Lupe nicht zu lesen.

            Der Mikrofon-Abschnitt nennt das aktive Geraet und muss
            sich nach einem Wechsel auffrischen lassen.
            """
            farbe = farbe or TUX_CYAN
            tk.Frame(inhalt, bg=farbe, height=2).pack(fill="x", padx=16,
                                                      pady=(18, 0))
            kopf = tk.Frame(inhalt, bg=TUX_FELD_KOPF)
            kopf.pack(fill="x", padx=16)
            tk.Label(kopf, text="  " + titel, fg=farbe, bg=TUX_FELD_KOPF,
                     font=F_TITEL, anchor="w").pack(fill="x", pady=6)
            if untertitel:
                lbl = tk.Label(inhalt, text=untertitel, fg=TUX_TEXT,
                               bg=TUX_BG_TAB, font=F_KLEIN,
                               anchor="w", justify="left")
                lbl.pack(fill="x", padx=20, pady=(8, 4))
                return lbl
            return None

        def radio(key, optionen, aktuell, beschriftung=None):
            """Auswahl als Karten: jede Moeglichkeit eine eigene Flaeche.

            Die gewaehlte Karte wird komplett eingefaerbt. Ein Punkt von
            wenigen Pixeln ist auf einem dunklen Hintergrund schlecht zu
            treffen und noch schlechter zu erkennen — die ganze Flaeche
            dagegen sieht man aus zwei Metern Entfernung. Der Punkt
            bleibt zusaetzlich, gefuellt in der Akzentfarbe.

            highlightthickness=0 nimmt den Rahmen weg, den Tk sonst um
            jede Zeile zieht.
            """
            var = tk.StringVar(value=aktuell)
            self._set_vars[key] = var
            karten = []

            for wert, text in optionen:
                karte = tk.Frame(inhalt, bg=TUX_FELD)
                karte.pack(fill="x", padx=20, pady=3)
                rb = tk.Radiobutton(karte, text="  " + text, value=wert,
                                    variable=var,
                                    fg=TUX_TEXT, bg=TUX_FELD,
                                    selectcolor=TUX_CYAN,
                                    activebackground=TUX_FELD,
                                    activeforeground=TUX_CYAN,
                                    anchor="w", font=F_TEXT_B,
                                    highlightthickness=0, bd=0,
                                    padx=10, pady=8, cursor="hand2")
                rb.pack(fill="x")
                hinweis = None
                if beschriftung:
                    hint = beschriftung(wert)
                    if hint:
                        hinweis = tk.Label(karte, text="          " + hint,
                                           fg=TUX_TEXT, bg=TUX_FELD,
                                           font=F_KLEIN, anchor="w")
                        hinweis.pack(fill="x", pady=(0, 8))
                # Klick irgendwo auf die Karte waehlt die Option.
                for w in (karte, hinweis):
                    if w is not None:
                        w.bind("<Button-1>",
                               lambda e, v=wert: var.set(v))
                karten.append((wert, karte, rb, hinweis))

            def _markieren(*_):
                for wert, karte, rb, hinweis in karten:
                    aktiv = (var.get() == wert)
                    flaeche = TUX_AUSWAHL if aktiv else TUX_FELD
                    karte.config(bg=flaeche)
                    rb.config(bg=flaeche, activebackground=flaeche,
                              fg=TUX_CYAN if aktiv else TUX_TEXT)
                    if hinweis is not None:
                        hinweis.config(bg=flaeche)

            var.trace_add("write", _markieren)
            _markieren()

        # --- Sprechtempo ------------------------------------------------
        abschnitt("SPRECHTEMPO",
                  "Wie lange COMTUX auf das naechste Wort wartet.\n"
                  "COMTUX regelt sich innerhalb des Profils weiter auf Sie ein.")
        radio("sprechtempo",
              [(k, SPRECHTEMPO_TEXT[k])
               for k in ("schnell", "normal", "langsam", "sehr_langsam", "auto")],
              APPCONFIG.get("sprechtempo", "auto"),
              beschriftung=lambda k: (
                  f"Wartezeit {SPRECHTEMPO_PROFILE[k]['start']:.2f}s "
                  f"(regelt zwischen {SPRECHTEMPO_PROFILE[k]['min']:.2f}s "
                  f"und {SPRECHTEMPO_PROFILE[k]['max']:.2f}s)"))

        # --- Whisper-Modell ---------------------------------------------
        abschnitt("WHISPER-MODELL",
                  untertitel="Groesser trifft besser, braucht aber mehr RAM und Rechenzeit.\n"
                  "Wirkt sofort — das neue Modell wird im Hintergrund geladen.")
        radio("whisper_model", WHISPER_MODELLE,
              APPCONFIG.get("whisper_model", CONFIG["whisper_model"]))

        # --- Sprache -----------------------------------------------------
        abschnitt("SPRACHE",
                  untertitel="Bei festgelegter Sprache trifft Whisper etwas sicherer.\n"
                  "Wirkt sofort.")
        radio("sprache", SPRACH_OPTIONEN,
              APPCONFIG.get("sprache", CONFIG["language"]))

        # --- Hotword ------------------------------------------------------
        abschnitt("HOTWORD",
                  untertitel="Ist es an, reagiert COMTUX erst nach dem Weckwort "
                  "und danach fuer 45 Sekunden auf Befehle.")
        hw = tk.BooleanVar(value=bool(APPCONFIG.get("hotword_aktiv", False)))
        self._set_vars["hotword_aktiv"] = hw
        hw_karte = tk.Frame(inhalt, bg=TUX_FELD)
        hw_karte.pack(fill="x", padx=20, pady=3)
        hw_wort = APPCONFIG.get("hotword", "comtux")
        hw_knopf = tk.Checkbutton(
            hw_karte, variable=hw, fg=TUX_TEXT, bg=TUX_FELD,
            selectcolor=TUX_CYAN, activebackground=TUX_FELD,
            activeforeground=TUX_CYAN, anchor="w",
            highlightthickness=0, bd=0, padx=10, pady=8,
            font=F_TEXT_B, cursor="hand2")
        hw_knopf.pack(fill="x")
        hw_hinweis = tk.Label(hw_karte, fg=TUX_TEXT, bg=TUX_FELD,
                              font=F_KLEIN, anchor="w")
        hw_hinweis.pack(fill="x", pady=(0, 8))

        def _hw_zeigen(*_):
            """Zustand ausschreiben, nicht nur ankreuzen.

            Ein Haken von acht Pixeln ist auf dunklem Grund schwer zu
            erkennen — ob der Schalter an oder aus war, liess sich am
            Kaestchen allein nicht ablesen. Jetzt steht es als Wort da,
            und die Karte wechselt die Farbe.
            """
            an = bool(hw.get())
            flaeche = TUX_AUSWAHL if an else TUX_FELD
            hw_karte.config(bg=flaeche)
            hw_knopf.config(
                bg=flaeche, activebackground=flaeche,
                fg=TUX_CYAN if an else TUX_TEXT,
                text=(f'  Hotword verlangen  ("{hw_wort}")        '
                      + ("● EIN" if an else "○ AUS")))
            hw_hinweis.config(
                bg=flaeche,
                text=("          COMTUX reagiert erst nach dem Weckwort."
                      if an else
                      "          Jeder erkannte Satz wird direkt ausgewertet."))

        hw.trace_add("write", _hw_zeigen)
        _hw_zeigen()

        # --- Leerlauf ------------------------------------------------------
        # Seit V3.10.51 hier einstellbar. Vorher stand die Abschaltung
        # nur in config.json und verlangte einen Neustart — siehe
        # LEERLAUF_WAHL.
        abschnitt("LEERLAUF",
                  untertitel="Wie lange COMTUX ohne Befehl weiterlaeuft. "
                  "Vor dem Abschalten fragt er nach; antwortet jemand, "
                  "faengt die Zeit von vorn an.")

        _ll_var = tk.StringVar(value=_wahl_text(
            LEERLAUF_WAHL, int(APPCONFIG.get("leerlauf_ende_s", 0) or 0)))
        self._set_vars["leerlauf_ende_s"] = _ll_var
        ttk.Combobox(inhalt, textvariable=_ll_var,
                     values=[t for t, _ in LEERLAUF_WAHL],
                     state="readonly", font=F_TEXT,
                     height=8).pack(fill="x", padx=20, pady=(4, 2))

        _lf_var = tk.StringVar(value=_wahl_text(
            LEERLAUF_FRAGE_WAHL,
            int(APPCONFIG.get("leerlauf_frage_s", 60) or 0)))
        self._set_vars["leerlauf_frage_s"] = _lf_var
        ttk.Combobox(inhalt, textvariable=_lf_var,
                     values=[t for t, _ in LEERLAUF_FRAGE_WAHL],
                     state="readonly", font=F_TEXT,
                     height=6).pack(fill="x", padx=20, pady=(4, 2))

        _la_var = tk.StringVar(value=_wahl_text(
            LEERLAUF_AKTION_WAHL,
            str(APPCONFIG.get("leerlauf_aktion", "beenden"))))
        self._set_vars["leerlauf_aktion"] = _la_var
        ttk.Combobox(inhalt, textvariable=_la_var,
                     values=[t for t, _ in LEERLAUF_AKTION_WAHL],
                     state="readonly", font=F_TEXT,
                     height=4).pack(fill="x", padx=20, pady=(4, 2))

        # --- Mikrofon ------------------------------------------------------
        # Dass eine Mikrofonwahl die Suche abschaltet, stand nirgends.
        # Am 18.10.2026 gemeldet: "der erkennt die automatische
        # Umschalterei nicht mehr, was ist hier los" — und die Antwort
        # lag in einer Zeile von mikrofon_besser_suchen(), die niemand
        # zu sehen bekommt. Eine Einstellung, deren Nebenwirkung nur im
        # Quelltext steht, ist keine Einstellung.
        self._set_mikro_info = abschnitt(
            "MIKROFON",
            f"Aktuell aktiv: {ACTIVE_AUDIO_DEVICE_NAME}\n"
            "Wirkt sofort — der Audio-Stream wird neu aufgebaut.\n"
            "Ein hier gewaehltes Mikrofon gilt FEST: COMTUX sucht sich "
            "dann kein anderes mehr,\nauch nicht nach langem Schweigen. "
            "Mit \"Automatisch erkennen\" wechselt er dorthin,\nwo "
            "wirklich gesprochen wird.")
        geraete = liste_audio_geraete()
        aktuell_dev = APPCONFIG.get("audio_device")
        # Ein konfiguriertes Geraet, das gerade nicht da ist (abgezogenes
        # USB-Mikrofon, Abfrage fehlgeschlagen), bleibt sichtbar in der
        # Liste. Sonst wuerde ein Klick auf Speichern die Einstellung
        # stillschweigend auf "Automatisch" zuruecksetzen.
        if aktuell_dev is not None and all(i != aktuell_dev for i, _ in geraete):
            geraete.append((aktuell_dev, f"[{aktuell_dev}] zurzeit nicht verfuegbar"))
        self._set_geraete = geraete
        namen = [name for _, name in geraete]
        passend = next((n for i, n in geraete if i == aktuell_dev), namen[0])
        devvar = tk.StringVar(value=passend)
        self._set_vars["audio_device"] = devvar
        ttk.Combobox(inhalt, textvariable=devvar, values=namen,
                     state="readonly", font=F_TEXT,
                     height=12).pack(fill="x", padx=20, pady=(4, 2))

        # --- Speichern -------------------------------------------------
        tk.Frame(inhalt, bg=TUX_CYAN, height=2).pack(fill="x", padx=16,
                                                     pady=(20, 0))
        self._set_status = tk.Label(inhalt, text="", fg=TUX_GRUEN,
                                    bg=TUX_BG_TAB, font=F_TEXT_B)
        self._set_status.pack(pady=(10, 2))
        leiste = tk.Frame(inhalt, bg=TUX_BG_TAB)
        leiste.pack(fill="x", pady=(4, 18))
        tk.Button(leiste, text="✔   SPEICHERN", command=self._save_settings,
                  bg=BTN_START[0], fg=BTN_START[1], font=F_BUTTON,
                  activebackground="#1f4a2b", activeforeground=BTN_START[1],
                  relief="flat", cursor="hand2", pady=11,
                  bd=0).pack(fill="x", padx=20)
        # Die Felder stehen jetzt alle — Mausrad auf jedes einzelne.
        self.master.after(0, lambda: self._rad_binden(inhalt))

        tk.Button(leiste, text="↺   ZURUECKSETZEN", command=self._reset_settings,
                  bg=TUX_FELD, fg=TUX_TEXT, font=F_BUTTON,
                  activebackground="#242424", activeforeground=TUX_CYAN,
                  relief="flat", cursor="hand2", pady=9,
                  bd=0).pack(fill="x", padx=20, pady=(9, 0))

    def _save_settings(self):
        """Uebernimmt die Tab-Auswahl nach APPCONFIG und config.json."""
        neu = {}
        for key, var in self._set_vars.items():
            if key == "audio_device":
                name = var.get()
                _idx = next((i for i, n in self._set_geraete
                             if n == name), None)
                # "Wie in KDE eingestellt" ist kein Geraet, sondern ein
                # Schalter. Und zwar einer, der NICHTS loescht: Heikos
                # Auflage am 24.10.2026 woertlich — "audio_quelle /
                # audio_device_name / audio_device bei 'wie KDE' NICHT
                # leeren, nur nicht nutzen. Meine feste Wahl bleibt als
                # Rueckfall erhalten." Genau dafuer steht hier kein
                # einziges neu[...] fuer die drei Schluessel.
                if _idx == KDE_WAHL:
                    neu["mikrofon_wie_kde"] = True
                    continue
                neu["mikrofon_wie_kde"] = False
                neu[key] = _idx
                # "Automatisch erkennen (empfohlen)" ist der zweite
                # Eintrag der Liste und KEIN Geraetename.
                #
                # Anlass (18.10.2026): "Ich habe nichts verboten." Und
                # das stimmte. Hier stand bis V3.9.80 ohne Unterschied
                #     neu["audio_device_name"] = name or ""
                #     neu["audio_quelle"]      = geraetename_kuerzen(name)
                # Wer die Automatik waehlte, schrieb damit den MENUETEXT
                # als Mikrofonnamen in config.json:
                #     audio_device      = None
                #     audio_device_name = "Automatisch erkennen (empfohlen)"
                #     audio_quelle      = "Automatisch erkennen (empfohlen)"
                # Beim naechsten Start suchte COMTUX ein Mikrofon dieses
                # Namens, fand keines und meldete "ist nicht
                # angeschlossen". Schlimmer: gewuenschtes_geraet() gab
                # den Satz als ausdruecklichen Wunsch zurueck — und ein
                # ausdruecklicher Wunsch schaltet seit V3.9.60 die
                # Mikrofonsuche ab (mikrofon_besser_suchen, erste
                # Zeilen). Die Automatik abzuwaehlen hiess also: die
                # Automatik bleibt aus, UND es ist kein Geraet gewaehlt.
                #
                # Automatik heisst: kein Name. Dann greift sie auch.
                if _idx is None:
                    neu["audio_device_name"] = ""
                    neu["audio_quelle"]      = ""
                    continue
                # Den Namen mitspeichern: der Index ist nicht stabil und
                # zeigt nach dem Anstecken eines Geraets auf ein anderes
                # Mikrofon. Beim Start gilt darum der Name.
                neu["audio_device_name"] = name or ""
                # Und den Modellnamen als audio_quelle. Ohne das war die
                # Auswahl wirkungslos, sobald audio_backend auf "sox"
                # stand: COMTUX uebersprang dann die Geraetesuche und
                # nahm sox_alsa_geraet. Im Fenster stand das gewaehlte
                # Geraet, gehoert wurde ein anderes — am 13.10.2026
                # gemeldet ("Aktuell aktiv: sox:hw:3,0" neben
                # "Studio 1824c" im Aufklappmenue).
                neu["audio_quelle"] = geraetename_kuerzen(name)
            elif key in _SET_WAHLEN:
                # Angezeigt wird Klartext ("nach 5 Minuten"),
                # gespeichert die Zahl. Ohne diese Umkehr landete der
                # Satz selbst in config.json, und die Abschaltung waere
                # entweder wirkungslos oder dauerhaft an.
                _wahl = _SET_WAHLEN[key]
                _text = var.get()
                neu[key] = next((w for t, w in _wahl if t == _text),
                                _wahl[0][1])
            else:
                neu[key] = var.get()

        geaendert = [k for k, v in neu.items() if APPCONFIG.get(k) != v]

        APPCONFIG.update(neu)
        if not self.save_config():
            self._set_status.config(text="Konnte config.json nicht schreiben.",
                                    fg=TUX_ROT)
            return

        self.add_log("Einstellungen gespeichert")
        if geaendert:
            # Der Erkennungs-Loop sieht das Ereignis beim naechsten
            # Frame (hoechstens 0,25 s) und stellt dort um — auch das
            # Mikrofon, dessen Stream dafuer neu aufgebaut wird.
            EINSTELLUNG_NEU.set()
            self.add_log("Wird sofort uebernommen: " + ", ".join(geaendert))
            self._set_status.config(text="Gespeichert und sofort aktiv.",
                                    fg=TUX_GRUEN)
            if "audio_device" in geaendert:
                self.master.after(2500, self._refresh_mikro_info)
        else:
            self._set_status.config(text="Gespeichert — nichts geaendert.",
                                    fg=TUX_TEXT)

    def _refresh_mikro_info(self):
        """Zeigt im Settings-Tab, welches Mikrofon jetzt wirklich laeuft."""
        lbl = getattr(self, "_set_mikro_info", None)
        if lbl is None:
            return
        try:
            lbl.config(text=f"Aktuell aktiv: {ACTIVE_AUDIO_DEVICE_NAME}\n"
                            "Wirkt sofort — der Audio-Stream wird neu aufgebaut.")
        except Exception:
            pass

    def _reset_settings(self):
        """Setzt die Felder auf den Stand in config.json zurueck."""
        for key, var in self._set_vars.items():
            if key == "audio_device":
                # Ist "wie KDE" an, steht das auch im Menue — und zwar
                # unabhaengig davon, was als feste Wahl daneben
                # gespeichert bleibt. Sonst zeigte das Fenster ein
                # Geraet an, auf dem COMTUX gar nicht hoert; genau diese
                # Verwechslung kostete den 24.10.2026.
                aktuell = (KDE_WAHL if mikrofon_wie_kde()
                           else APPCONFIG.get("audio_device"))
                var.set(next((n for i, n in self._set_geraete if i == aktuell),
                             self._set_geraete[0][1]))
            elif key == "hotword_aktiv":
                var.set(bool(APPCONFIG.get("hotword_aktiv", False)))
            else:
                var.set(APPCONFIG.get(key, ""))
        self._set_status.config(text="Zurueckgesetzt.", fg=TUX_TEXT)

    def save_config(self, aenderungen: dict = None):
        """Schreibt nach config.json. True bei Erfolg.

        Geht ueber config_zurueckschreiben(), damit nur die wirklich
        geaenderten Werte in die Datei gehen — siehe dort, warum.
        """
        if config_zurueckschreiben(aenderungen):
            return True
        self.add_log("Config nicht gespeichert")
        return False

    def refresh_toggle_button(self):
        """Button-Beschriftung an self.running angleichen.

        Wird aus dem Audio-Loop gerufen, wenn die Web-UI den Lauf-Zustand
        umgeschaltet hat — sonst zeigte der Desktop-Button weiter den
        alten Stand.
        """
        if self.running:
            self.btn.config(text="■   STOPP", fg=BTN_STOPP[1], bg=BTN_STOPP[0],
                            activebackground="#4d2024")
        else:
            self.btn.config(text="▶   START", fg=BTN_START[1], bg=BTN_START[0],
                            activebackground="#1f4a2b")
        self.publisher.set_running(self.running)

    # Der Einfuegen-Dialog ist mit v3.9.20 entfallen. Er sprang nach
    # jedem diktierten Satz von selbst auf, mit "-topmost" ueber das
    # Fenster, in dem gerade gearbeitet wurde, und bot an, den Text in
    # einen fremden Editor zu tippen. Das hat den Arbeitsablauf
    # zerstoert. COMTUX zeigt erkannten Text jetzt nur noch im eigenen
    # Fenster und im Verlauf; was damit geschieht, entscheidet der
    # Mensch — siehe "diktat_ziel" in config.json.

    def toggle(self):
        if self.running:
            self.running = False
            self.btn.config(text="▶   START", fg=BTN_START[1], bg=BTN_START[0],
                            activebackground="#1f4a2b")
            self.set_status("Pausiert", color="#ff9900")
            self.add_log("Pausiert")
            # ansage(): Zustand, keine Antwort. Ueber laufender Musik
            # schweigt sie — die Ampel im Systray sagt es dann.
            Thread(target=lambda: ansage("Comtux pausiert.", self),
                   daemon=True).start()
        else:
            self.running = True
            self.btn.config(text="■   STOPP", fg=BTN_STOPP[1], bg=BTN_STOPP[0],
                            activebackground="#4d2024")
            self.set_status("Hoere zu...", color="#00ff00")
            self.add_log("Gestartet")
            Thread(target=lambda: ansage("Comtux aktiv.", self),
                   daemon=True).start()
        # Steuer-Datei nachziehen, damit die Web-UI den Desktop-Schalter
        # sieht. Der Audio-Loop vergleicht gegen gui.running und loest
        # deshalb keine Rueckkopplung aus.
        self._write_control()

    def _write_control(self):
        try:
            tmp = self._control_file + ".tmp"
            with open(tmp, "w") as f:
                json.dump({"running": self.running}, f)
            os.replace(tmp, self._control_file)
        except Exception:
            pass

    def on_close(self):
        """X-Button: COMTUX, Web-UI und Docker-Container beenden.

        Der X-Button ist fuer die meisten Menschen DER Aus-Schalter.
        Er muss deshalb alles mitnehmen, was COMTUX gestartet hat —
        sonst haengt hinterher ein Container am Mikrofon und der
        naechste Start wird abgewiesen.
        """
        self.running = False
        # Den Lesethread der Temperatur zuerst anhalten. Er ist ein
        # daemon-Thread und wuerde den Prozess nicht aufhalten, haette
        # aber noch bis zu eine Sekunde lang Anzeige-Auftraege fuer ein
        # Fenster abgelegt, das es dann nicht mehr gibt.
        self._temp_beenden()
        # Hier laeuft der Haupt-Thread — das Fenster darf direkt weg.
        # Ueber die Warteschlange ginge es nicht: beende_komplett()
        # blockiert diesen Thread waehrend des Abschieds, und die
        # Warteschlange wird genau von ihm abgearbeitet.
        # winfo_exists() zuerst: wurde das Fenster von aussen schon
        # zerstoert (manche Werkzeuge schicken kein WM_DELETE_WINDOW,
        # sondern loeschen es direkt), endet ein withdraw() in einem
        # fatalen X-Fehler. Der ist in Python nicht abfangbar — der
        # Prozess stirbt sofort, ohne Abschied und ohne die Dienste zu
        # stoppen. Genau das war im Test zu sehen.
        try:
            if self.master.winfo_exists():
                self.master.withdraw()
                self.master.update_idletasks()
        except Exception:
            pass
        beende_komplett(self)

# Ampel am Tray-Symbol. Drei Zustaende, am 13.10.2026 so festgelegt:
#   gruen   aktiv     — hoert zu oder wartet auf das Weckwort
#   orange  pausiert  — Erkennung voruebergehend gestoppt
#   rot     fehler    — Mikrofon offline, Aufnahme gestoert
# Rot fehlte bisher. Ohne das sah ein totes Mikrofon genauso aus wie
# ein laufendes — und genau diese Lage hatte CT heute mehrfach.
TRAY_AMPEL = {
    "aktiv":    (16, 185, 129, 255),
    "pausiert": (255, 153, 0, 255),
    "fehler":   (255, 68, 68, 255),
}
TRAY_TEXT = {
    "aktiv":    "COMTUX \u2014 hoert zu",
    "pausiert": "COMTUX \u2014 pausiert",
    "fehler":   "COMTUX \u2014 Mikrofon gestoert",
}


def _make_tray_image(zustand="aktiv"):
    """Das Symbol fuer die Kontrollleiste (64x64).

    Zweck, am 13.10.2026 nochmal benannt: man soll ueber ALLE
    Arbeitsflaechen hinweg sehen, dass COMTUX laeuft — nicht nur am
    Fenster, das gerade irgendwo liegt.

    Genommen wird das echte Logo, wenn es vorliegt. Vorher stand dort
    ein selbstgezeichneter Kreis mit den Buchstaben "CT" in der
    Standardschrift — auf einer dunklen Leiste kaum zu erkennen und mit
    dem Programm nicht in Verbindung zu bringen.

    Unten rechts sitzt ein Punkt fuer den Zustand: gruen hoert zu,
    orange pausiert. Das Symbol allein sagt nur "laeuft", der Punkt
    sagt "hoert auch wirklich zu" — und genau das ist die Frage, die
    man sich vor einer Leiste stellt.
    """
    img = None
    try:
        if os.path.exists(LOGO_MAIN_FILE):
            img = _PILImg.open(LOGO_MAIN_FILE).convert("RGBA")
            if img.size != (64, 64):
                img = img.resize((64, 64), _PILImg.LANCZOS)
    except Exception:
        img = None

    if img is None:
        # Rueckfall ohne Logo: Ring in der Akzentfarbe, grosses C.
        img = _PILImg.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = _PILDraw.Draw(img)
        d.ellipse([2, 2, 62, 62], fill=(11, 15, 25, 255))
        d.ellipse([4, 4, 60, 60], outline=(0, 243, 255, 255), width=4)
        d.text((22, 18), "C", fill=(232, 232, 232, 255))

    # True/False bleibt erlaubt: so rufen es aeltere Stellen auf.
    if isinstance(zustand, bool):
        zustand = "aktiv" if zustand else "pausiert"
    d = _PILDraw.Draw(img)
    farbe = TRAY_AMPEL.get(zustand, TRAY_AMPEL["aktiv"])
    # Dunkler Rand um den Punkt: sonst verschwindet er auf einem
    # hellen Teil des Logos.
    d.ellipse([41, 41, 63, 63], fill=(11, 15, 25, 255))
    d.ellipse([44, 44, 60, 60], fill=farbe)
    return img


def tray_zustand_setzen(gui, zustand="aktiv") -> None:
    """Punkt und Beschriftung am Tray-Symbol nachziehen.

    zustand: "aktiv", "pausiert" oder "fehler". True/False bleibt
    erlaubt, damit aeltere Aufrufe weiter stimmen.
    """
    if isinstance(zustand, bool):
        zustand = "aktiv" if zustand else "pausiert"
    icon = getattr(gui, "_tray_icon", None)
    if icon is None:
        return
    try:
        icon.icon = _make_tray_image(zustand)
        icon.title = TRAY_TEXT.get(zustand, TRAY_TEXT["aktiv"])
    except Exception:
        pass

def setup_tray(gui):
    """Startet pystray System Tray Icon im Hintergrund-Thread (optional)."""
    if not PYSTRAY_OK:
        print(f"{Y}  System Tray: pystray nicht gefunden — kein Tray-Icon.{RST}")
        print(f"{C}  Installation: pip install pystray --break-system-packages{RST}")
        return None

    # pystray laeuft in einem eigenen Thread — auch von dort darf
    # Tkinter nur ueber die Warteschlange angefasst werden.
    def show_window(icon, item):
        gui_spaeter(gui, gui.master.deiconify)
        gui_spaeter(gui, gui.master.lift)

    def toggle_listen(icon, item):
        gui_spaeter(gui, gui.toggle)
        # Nach dem Umschalten den Punkt nachziehen. Ueber die
        # Warteschlange, damit gui.running erst gesetzt ist.
        gui_spaeter(gui, lambda: tray_zustand_setzen(gui, gui.running))

    def quit_app(icon, item):
        icon.stop()
        gui_spaeter(gui, gui.on_close)

    def update_oeffnen(icon, item):
        systemupdate_oeffnen(gui)

    menu = pystray.Menu(
        pystray.MenuItem("COMTUX anzeigen",  show_window, default=True),
        pystray.MenuItem("Start / Stop",     toggle_listen),
        pystray.Menu.SEPARATOR,
        # Die Beschriftung traegt die Ampel mit: wer das Menue aufmacht,
        # sieht den Paketstand, ohne erst ein Fenster zu oeffnen.
        pystray.MenuItem(lambda item: paketstand_text(), update_oeffnen),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Beenden",          quit_app),
    )
    # Beim Start ist CT aktiv, nicht pausiert — siehe self.running.
    _start = "aktiv" if getattr(gui, "running", True) else "pausiert"
    icon = pystray.Icon("comtux", _make_tray_image(_start),
                        TRAY_TEXT[_start], menu)
    gui._tray_icon = icon
    t = Thread(target=icon.run, daemon=True)
    t.start()
    # WELCHEN Weg pystray genommen hat, nicht nur dass es laeuft.
    #
    # Anlass (16.10.2026): "kein system try symbol". Im Protokoll stand
    # nur "System Tray Icon aktiv" — und das sagt nichts darueber, ob
    # das Symbol auch ankommt. Unter Wayland+KDE nimmt pystray ohne
    # python-gobject den Weg "_xorg", bettet ein X11-Symbol ein und
    # braucht dafuer xembedsniproxy; fehlt das, sieht man nichts.
    # 4.0 schreibt diese Zeile seit dem 15.10., 3.9 nicht — darum war
    # dort nicht zu unterscheiden, ob das Symbol fehlt oder nur
    # unscharf ist.
    try:
        _weg = getattr(pystray.Icon, "__module__", "") or "unbekannt"
        _scharf = "_appindicator" in _weg
        print(f"{G if _scharf else Y}  System Tray Icon aktiv "
              f"(Rechtsklick für Menü) — Weg: {_weg}"
              f"{' (StatusNotifierItem, scharf)' if _scharf else ''}{RST}")
        if not _scharf:
            print(f"{DIM}    Unter Wayland+KDE ist das der alte "
                  f"XEmbed-Weg: unscharf, und ohne xembedsniproxy "
                  f"fehlt das Symbol ganz. Abhilfe: python-gobject "
                  f"im venv sichtbar machen (siehe "
                  f"_tray_weg_waehlen).{RST}", flush=True)
    except Exception:
        print(f"{G}  System Tray Icon aktiv (Rechtsklick für Menü){RST}")
    return icon


def pegel_melden(gui, rms: float) -> None:
    """Sagt der Oberflaeche, wie laut es gerade ist.

    WARUM: die Pegelanzeige in COMTUX_4 wurde bis zum 19.10.2026
    ausschliesslich vom Stimmgeraet gespeist. Lief das nicht, stand dort
    "kein Signal" — auch bei voll aufgedrehtem Mikrofon und laufender
    Erkennung. Gemeldet an dem Tag, mit einem Bild davon.

    WESHALB optional: HeadlessGUI und die Tk-Oberflaeche von 3.9 haben
    kein set_pegel(). Fehlt die Methode, passiert hier nichts — so
    bleibt der Loop fuer alle Fassungen derselbe, ohne dass jede eine
    Anzeige haben muss.

    Der Loop rechnet den Wert ohnehin: er entscheidet damit, ob eine
    Aufnahme zu leise war. Hier wird er nur weitergereicht.
    """
    melder = getattr(gui, "set_pegel", None)
    if melder is None:
        return
    try:
        gui_spaeter(gui, melder, float(rms))
    except Exception:
        pass   # eine Anzeige darf das Zuhoeren nie aufhalten


def audio_loop(model, gui):
    global LETZTE_SPRACHE
    global AUDIO_BACKEND, ACTIVE_AUDIO_DEVICE_NAME
    # --- Hotword-State-Machine ---
    # hotword_aktiv=True: erst "comtux" erkennen, dann Befehlsmodus fuer HOTWORD_TIMEOUT s
    HOTWORD_TIMEOUT  = 45     # Sekunden aktiv nach Hotword (erhöht: mehr Zeit fuer Befehl)
    HOTWORD_REC_DUR  = 5      # Fallback-Dauer wenn VAD kein Signal findet
    _hw_aktiv_bis    = 0.0    # Timestamp bis wann aktiv; 0 = wartet auf Hotword

    # --- VAD-Parameter (aus dem Sprechtempo-Profil) ---
    # Vorrang: Umgebungsvariable (Docker) > config.json > CONFIG-Default
    _tempo = str(os.environ.get("COMTUX_SPRECHTEMPO")
                 or APPCONFIG.get("sprechtempo")
                 or CONFIG["sprechtempo"]).lower()
    if _tempo not in SPRECHTEMPO_PROFILE:
        print(f"{Y}  Unbekanntes Sprechtempo '{_tempo}' — nutze 'normal'{RST}", flush=True)
        _tempo = "normal"
    _prof = SPRECHTEMPO_PROFILE[_tempo]

    VAD_FRAME_DUR         = 0.25   # Sekunden pro Frame (4 Frames/s)
    VAD_SPEECH_THRESH     = float(CONFIG.get("vad_speech_thresh", 0.035))

    # --- Die Sprachschwelle richtet sich nach dem Raum, nicht nach
    #     einer Zahl in der Konfiguration ---
    #
    # Gemessen am 18.10.2026 an einem Stresstest mit laufender Musik.
    # Mitgeschnitten wurde mit Tony ueber DASSELBE Mikrofon, 6:33
    # Minuten, 1573 Frames zu 0,25 s:
    #
    #     Grundpegel der Musik (Median RMS) : 0.1965
    #     vad_speech_thresh in config.json  : 0.035
    #
    # Die Musik lag also SECHZEHNFACH ueber der Schwelle, ab der
    # COMTUX "hier spricht jemand" annimmt. Was daraus folgt:
    #
    #     Schwelle 0.035 -> 95.4 % der Zeit gilt als Sprache
    #     Schwelle 0.012 -> 100   % (selbst der leiseste Frame)
    #
    # Damit sieht die Sprachende-Erkennung nie eine Pause und schneidet
    # nie. Im Protokoll desselben Tests:
    #
    #     Erkannt: '...'  (Fenster insgesamt 20.9s)
    #     Erkannt: '...'  (Fenster insgesamt 21.5s)
    #
    # Zwanzig Sekunden, in denen ein Befehl irgendwo in der Mitte
    # liegt, zusammen mit Musik. Das ist die Antwort auf "warum dauert
    # das so lange" — und zugleich der Grund, warum Whisper daraus
    # Unsinn macht.
    #
    # Eine FESTE Schwelle kann das nicht loesen. In derselben Aufnahme
    # wanderte der Grundpegel je 30 Sekunden zwischen 0.035 und 0.18 —
    # fuenffach, in einer einzigen Sitzung, weil die Musik lauter und
    # leiser wird. Ein stiller Raum liegt bei 0.001. Eine Zahl, die fuer
    # beides passt, gibt es nicht.
    #
    # Darum wird der Grundpegel gemessen: das 20. Perzentil der letzten
    # 60 Sekunden ist das, was der Raum OHNE Sprache macht. Sprache
    # muss das um VAD_GERAEUSCH_FAKTOR uebertreffen. An derselben
    # Aufnahme nachgerechnet:
    #
    #     Faktor 1.5x -> 59.4 % der Zeit gilt als Sprache
    #     Faktor 2.2x -> 29.1 %
    #     Faktor 3.0x -> 18.4 %
    #
    # 2.2 ist die Vorgabe: deutlich ueber dem Grundrauschen, aber nicht
    # so hoch, dass ein ruhiger Satz durchfaellt. Der Wert steht in
    # config.json als "vad_geraeusch_faktor"; 0 schaltet das Verfahren
    # ab und laesst wieder die feste Schwelle gelten.
    #
    # Das 20. Perzentil haelt auch, wenn viel geredet wird: erst wenn
    # mehr als vier Fuenftel der Zeit Sprache ist, hebt sich der
    # gemessene Boden. Und VAD_SPEECH_THRESH bleibt die UNTERGRENZE —
    # im stillen Raum wird die Schwelle nicht unter den eingestellten
    # Wert gezogen.
    VAD_GERAEUSCH_FAKTOR  = float(CONFIG.get("vad_geraeusch_faktor", 2.2))
    _pegel_speicher: list = []      # RMS der letzten Frames (60 s)
    _pegel_speicher_max   = int(60.0 / VAD_FRAME_DUR)
    _schwelle_jetzt       = VAD_SPEECH_THRESH
    _schwelle_gesagt      = 0.0     # zuletzt gemeldete Schwelle
    VAD_SILENCE_FRAMES    = max(1, round(_prof["start"] / VAD_FRAME_DUR))
    VAD_MIN_SPEECH_FRAMES = max(1, round(0.5            / VAD_FRAME_DUR))
    VAD_MAX_SECONDS       = _prof["max_sec"]

    # --- Adaptives Nachfuehren (nur im Profil "auto") ---
    #
    # Der Haken an naiver Anpassung: eine Pause, die laenger ist als die
    # eigene Abbruchschwelle, bekommt man nie zu sehen — man bricht ja
    # vorher ab. Ein Verfahren, das nur aus beobachteten Pausen lernt,
    # schneidet langsame Sprecher deshalb weiter ab.
    #
    # COMTUX nutzt darum zwei Signale:
    #   1. Pause nahe an der Schwelle (>= 70 %) -> die Person stoesst an
    #      das Limit. Schwelle anheben, BEVOR sie das naechste Mal
    #      abgeschnitten wird.
    #   2. Nachzuegler: faengt direkt nach dem Aufnahmeende (< 1,5 s)
    #      wieder Sprache an, war der Abbruch zu frueh. Das ist das
    #      einzige verlaessliche Signal fuer eine Pause oberhalb der
    #      Schwelle — und es kostet nichts, es auszuwerten.
    # Ohne Pausen in der Naehe der Schwelle sinkt sie langsam wieder, bis
    # zum Boden. Schnellsprecher landen so von selbst bei kurzer Reaktion.
    # Die Anpassung laeuft IMMER — aber nur innerhalb des Bandes, das
    # das gewaehlte Profil vorgibt. Wer "langsam" angibt, rutscht also
    # nie unter 1,5 s, egal wie fluessig ein einzelner Befehl war.
    VAD_ADAPTIV       = True
    VAD_PAUSE_EXTRA   = max(1, round(0.75 / VAD_FRAME_DUR))
    VAD_SILENCE_CEIL  = max(1, round(_prof["max"] / VAD_FRAME_DUR))
    VAD_SILENCE_FLOOR = max(1, round(_prof["min"] / VAD_FRAME_DUR))
    VAD_NACHZUEGLER   = 1.5

    def _vad_werte(tempo):
        """Die vier Profil-Groessen fuer ein Sprechtempo.

        Dieselbe Rechnung wie oben beim Start — nur als Funktion, damit
        ein Tempo-Wechsel im Betrieb sie neu ziehen kann, ohne dass
        COMTUX dafuer neu startet.
        """
        prof = SPRECHTEMPO_PROFILE.get(tempo, SPRECHTEMPO_PROFILE["normal"])
        return (max(1, round(prof["start"] / VAD_FRAME_DUR)),
                prof["max_sec"],
                max(1, round(prof["max"] / VAD_FRAME_DUR)),
                max(1, round(prof["min"] / VAD_FRAME_DUR)))

    # Aktuell gueltige Stille-Schwelle in Frames; wandert zwischen
    # FLOOR und CEIL mit dem Sprechverhalten dieser Person.
    _stop_frames   = VAD_SILENCE_FRAMES
    _ende_letzte   = 0.0    # Zeitstempel des letzten Aufnahmeendes
    _senk_sperre   = 0      # blockt das Verkleinern nach einem Anheben

    # Sprache fuer Whisper: None == automatische DE/EN-Erkennung
    _lang_cfg = str(CONFIG.get("language", "de")).lower()
    WHISPER_LANGUAGE = None if _lang_cfg in ("auto", "none", "") else CONFIG["language"]

    print(f"{C}  Sprechtempo '{_tempo}' — {SPRECHTEMPO_TEXT.get(_tempo, '')}{RST}",
          flush=True)
    print(f"{C}  Wartezeit {_prof['start']:.2f}s, regelt sich zwischen "
          f"{_prof['min']:.2f}s und {_prof['max']:.2f}s ein{RST}", flush=True)
    print(f"{C}  Sprache: {'automatisch (DE/EN)' if WHISPER_LANGUAGE is None else WHISPER_LANGUAGE}"
          f"  |  beam_size {CONFIG['beam_size']}"
          f"  |  Konfidenz-Grenze {CONFIG['confidence_min']}{RST}", flush=True)

    # Eine Einstellung, die nichts tut, ist schlimmer als keine: man
    # glaubt, man habe etwas verbessert.
    #
    # sox_vad wird AUSSCHLIESSLICH in _record_sox() gelesen, und die
    # Funktion laeuft nur bei audio_backend == "sox". Bei "auto" oder
    # "sounddevice" greift der Frame-VAD im Loop, und sox_vad bleibt
    # wirkungslos — ohne dass irgendwo etwas davon stand.
    if APPCONFIG.get("sox_vad", False) and AUDIO_BACKEND != "sox":
        # Hier stand bis V3.9.79 der Rat, audio_backend auf "sox" zu
        # setzen, damit sox_vad wirkt. Dieser Rat fuehrte am
        # 18.10.2026 genau in die Taubheit, die an dem Tag gesucht
        # wurde: der sox-Weg nimmt SIEBEN SEKUNDEN AM STUECK auf, ohne
        # Schnitt am Satzende — er ist fuer Interfaces gedacht, die
        # kein 16 Bit koennen, nicht fuer ein USB-Mikrofon. Der
        # sounddevice-Weg hat sein eigenes Frame-VAD und braucht
        # sox_vad gar nicht. Also kein Rat mehr, nur die Tatsache.
        print(f"{DIM}  Hinweis: sox_vad greift nur auf dem SoX-Weg; "
              f"hier schneidet das Frame-VAD von '{AUDIO_BACKEND}'. "
              f"Nichts zu tun.{RST}", flush=True)

    # Und der zweite Teil derselben Falle: der SoX-Weg ohne Geraeteangabe
    # nimmt das SoX-Standardgeraet, nicht das in config.json gewaehlte
    # Mikrofon. Auf diesem Rechner waere das die PreSonus oder die
    # Loopback — aufgenommen wuerde dann Stille.
    # ACTIVE_PW_QUELLE davor, und zwar aus einem handfesten Grund:
    # "sox" steht hier meistens gar nicht fuer das Programm sox,
    # sondern ist der SCHALTER, mit dem kanalweg_sichern() den
    # PipeWire-Weg einschaltet (seit fa966c6, 19.10.2026). Steht eine
    # PipeWire-Quelle, nimmt der Loop _record_pipewire_vad() und liest
    # sox_alsa_geraet nie; _record_sox() laeuft nur im else-Zweig, wenn
    # es GAR KEINE Quelle gibt — und bekommt dann ACTIVE_ALSA_DEVICE,
    # nicht diesen Schluessel.
    #
    # Ohne diese Bedingung erschien die Warnung bei jedem Start,
    # waehrend alles in Ordnung war. Am 24.10.2026 von Heiko gemeldet:
    # "Ist das seit Commit C/D ein Fehler, oder harmlos?" Harmlos — aber
    # eine Warnung, die immer kommt, liest nach drei Tagen niemand mehr,
    # auch dann nicht, wenn sie einmal recht hat.
    if (AUDIO_BACKEND == "sox" and not ACTIVE_PW_QUELLE and not str(
            APPCONFIG.get("sox_alsa_geraet", "")).strip()):
        print(f"{Y}  Hinweis: audio_backend = 'sox' ohne sox_alsa_geraet. "
              f"SoX nimmt dann sein Standardgeraet, nicht das gewaehlte "
              f"Mikrofon.{RST}", flush=True)
        print(f"{DIM}    Passenden Wert zeigt: "
              f"python comtux_kern.py --audio-check{RST}", flush=True)

    # Startwert nur fuer die Begruessung — im Loop wird live nachgelesen,
    # damit der Schalter im Settings-Tab ohne Neustart greift.
    hw_enabled = APPCONFIG.get("hotword_aktiv", False)

    if hw_enabled:
        print(f"{C}  Hotword-Modus: aktiv — warte auf 'comtux'{RST}", flush=True)
        gui_spaeter(gui, gui.set_status, "Warte auf Hotword...", "#ff9900")
    else:
        print(f"{C}  Hotword-Modus: aus — hoert alle Sprache{RST}", flush=True)

    # Stand, gegen den der Live-Abgleich vergleicht. Wichtig: das hier
    # muss sein, was WIRKLICH laeuft — nicht, was in config.json steht.
    # Im Container gewinnt die Umgebungsvariable; sonst wuerde die erste
    # beliebige Einstellungsaenderung das Mikrofon unnoetig umschalten.
    _env_dev = os.environ.get("COMTUX_AUDIO_DEVICE", "").strip()
    if _env_dev in ("none", "None"):
        _dev_aktiv = (None, gewuenschtes_geraet())   # Automatik
    elif _env_dev:
        try:
            _dev_aktiv = (int(_env_dev), gewuenschtes_geraet())
        except ValueError:
            _dev_aktiv = (APPCONFIG.get("audio_device"),
                          gewuenschtes_geraet())
    else:
        _dev_aktiv = (APPCONFIG.get("audio_device"),
                      gewuenschtes_geraet())
    # Steht EINSTELLUNG_NEU schon, wurde WAEHREND des Starts
    # gespeichert (25.10.2026, 17:16: Start 17:16:05, Speichern
    # 17:16:11, die Schleife lief erst nach der Begruessung an). Dann
    # ist APPCONFIG bereits der neue Wunsch, und ein Startwert daraus
    # haette ihn als "nichts geaendert" verschluckt - aufgenommen
    # wurde weiter mit dem Geraet aus comtux_vorbereiten(). Ein Wert,
    # der nie passt, zwingt die erste Runde durch den Umschaltblock.
    # Gewechselt wird damit nur, was der Mensch gespeichert hat.
    if EINSTELLUNG_NEU.is_set():
        _dev_aktiv = ("__ausstehend__", "__ausstehend__")

    # Geladen wurde CONFIG["whisper_model"] — inklusive aller
    # Ueberschreibungen durch COMTUX_WHISPER_MODEL.
    _modell_aktiv = str(CONFIG["whisper_model"])

    # Zeitstempel der Steuerdatei. BEWUSST der aktuelle Stand und nicht
    # 0: die Datei ueberlebt das Beenden. Stand dort beim letzten Mal
    # {"running": false}, las CT das beim naechsten Start als frische
    # Anweisung und pausierte sich selbst — am 13.10.2026 gemeldet,
    # zwanzig Sekunden nach "System bereit" stand da "Pausiert".
    # Gelten soll nur, was NACH dem Start gedrueckt wird.
    try:
        _ctrl_mtime = os.path.getmtime(gui._control_file)
    except (OSError, AttributeError):
        _ctrl_mtime = 0
    # Und die Datei auf den wahren Zustand bringen, damit die Web-UI
    # nicht "pausiert" anzeigt, waehrend CT zuhoert.
    try:
        gui._write_control()
    except Exception:
        pass
    _next_audio  = None  # Double-Buffer: naechste Aufnahme laeuft parallel zur Transkription
    _next_dur    = None  # Dauer der vorgestarteten Aufnahme
    _sd_stream   = None  # Persistenter InputStream (verhindert PipeWire-Zucken)
    _art_aktiv = betriebsart()   # Hauptauftrag 4: Betriebsart live uebernehmen
    try:                         # Nachtrag HA3: Stand der TMS-Wahl beim Start merken
        _tms_mtime = os.path.getmtime(TMS_WAHL_DATEI)
    except OSError:
        _tms_mtime = None
    _mikro_fehler = 0    # Fehlversuche beim Oeffnen in Folge
    _taub_runden  = 0    # Aufnahmen in Folge, die bitgenau still waren
    _letzte_sprache = time.time()   # wann zuletzt wirklich etwas ankam
    _letzte_handlung = time.time()  # wann zuletzt ein Befehl verstanden wurde
    _letzte_suche   = time.time()   # wann zuletzt alle Eingaenge geprueft
    _leerlauf_gefragt = False       # "bist du noch da" ist gestellt
    _leerlauf_frist   = 0.0         # bis wann eine Antwort zaehlt
    _sr_aufnahme  = CONFIG["samplerate"]   # tatsaechliche Rate des Geraets

    def _close_sd_stream():
        nonlocal _sd_stream
        if _sd_stream is not None:
            try: _sd_stream.stop(); _sd_stream.close()
            except Exception: pass
            _sd_stream = None

    _last_heartbeat  = 0.0
    _settings_datei  = default_settings_path()
    try:
        _settings_mtime = os.path.getmtime(_settings_datei)
    except OSError:
        _settings_mtime = None

    while True:
        try:
            # Wiedergabe laeuft gerade (_wav_abspielen() hat TTS_AKTIV
            # gesetzt) — Mikrofon jetzt schliessen statt nur nicht zu
            # lesen: sonst liegt die waehrend der Ausgabe aufgezeichnete
            # eigene Stimme im Puffer und wird beim naechsten read() als
            # neuer Befehl ausgewertet. Reihenfolge wie bei der
            # Begruessung in comtux_loslegen(), nur fuer jede Ausgabe.
            if TTS_AKTIV.is_set():
                _close_sd_stream()
                time.sleep(0.05)
                continue
            # Hauptauftrag 4: waehrend einer Ebene-C-Aktion (Kartenprofil)
            # bleibt der Aufnahmeweg zu, sonst zaehlt der Loop Fehlversuche.
            if AUDIO_PAUSE.is_set():
                _close_sd_stream()
                pw_strom_schliessen()
                time.sleep(0.1)
                continue

            # Steht in KDE jetzt ein anderes Mikrofon? Dann mitwechseln.
            # Die Funktion bremst sich selbst (KDE_WECHSEL_ABSTAND_S)
            # und stoesst nur EINSTELLUNG_NEU an — umgeschaltet wird
            # weiter unten, auf demselben Weg wie beim Speichern-Knopf.
            kde_wechsel_pruefen()

            # Einstellungen aus der Web-UI uebernehmen, sobald sich die
            # Uebergabedatei aendert.
            try:
                _set_mt = os.path.getmtime(_settings_datei)
            except OSError:
                _set_mt = None
            if _set_mt is not None and _set_mt != _settings_mtime:
                _settings_mtime = _set_mt
                _neu = uebernimm_web_settings(_settings_datei)
                if _neu:
                    gui.add_log("Einstellungen aus Web-UI: " + ", ".join(_neu))
            # Nachtrag HA3 (11.11.2026): Pad in Tux Mic Studio geklickt?
            # active_mic.json wird dort atomar neu geschrieben — hier reicht
            # der Zeitstempel, genau wie bei der Web-Einstellungsdatei.
            try:
                _tms_mt = os.path.getmtime(TMS_WAHL_DATEI)
            except OSError:
                _tms_mt = None
            if _tms_mt is not None and _tms_mt != _tms_mtime:
                _tms_mtime = _tms_mt
                tms_wechsel_pruefen(gui)

            # --- Einstellungen sofort uebernehmen ------------------------
            # Jede Aenderung (Settings-Tab oder Web-UI) setzt
            # EINSTELLUNG_NEU. Hier wird sie angewandt — noch vor der
            # naechsten Aufnahme, damit niemand COMTUX neu starten muss.
            if EINSTELLUNG_NEU.is_set():
                EINSTELLUNG_NEU.clear()

                # Mikrofon: erst den Stream schliessen, dann wechseln.
                # Ein offener PortAudio-Stream haelt das alte Geraet
                # fest und der Wechsel scheitert still.
                # Der INDEX allein reicht als Ausloeser nicht. Waehlt
                # jemand ein anderes Geraet, dessen Index zufaellig
                # derselbe ist — oder ist er fuer beide None, weil der
                # Anzeigename in der Liste nicht gefunden wurde —, blieb
                # der Wechsel aus. Am 13.10.2026 gemeldet: "Gespeichert
                # und sofort aktiv", oben im Kopf stand aber weiter das
                # alte Mikrofon, und CT reagierte auf nichts mehr.
                # Darum zaehlt auch der NAME.
                _dev_neu = (APPCONFIG.get("audio_device"),
                            gewuenschtes_geraet())
                if _dev_neu != _dev_aktiv:
                    _dev_aktiv = _dev_neu
                    _close_sd_stream()
                    # Ein Chef (11.11.2026): die Wahl im Einstellungsreiter schreibt
                    # dieselbe Datei wie das Pad in Tux Mic Studio.
                    if betriebsart() == "automatik" and str(_dev_neu[0] or "").startswith("pw:"):
                        tux_mic_studio_wahl_setzen(str(_dev_neu[0])[3:], _dev_neu[1])
                        try:
                            _tms_mtime = os.path.getmtime(TMS_WAHL_DATEI)
                        except OSError:
                            pass
                    # Auch den PipeWire-Weg neu bestimmen. Ohne das
                    # blieb der durchlaufende Strom auf dem alten
                    # Geraet, und die Auswahl im Fenster hatte keine
                    # Wirkung — sie stand nur in der Datei.
                    pw_strom_schliessen()

                    # Reihenfolge ist hier entscheidend. Vorher lief
                    # IMMER auch waehle_audio_geraet() — und das setzt
                    # ACTIVE_AUDIO_DEVICE_NAME und AUDIO_BACKEND auf den
                    # PortAudio-Weg zurueck. Ein gerade erfolgreicher
                    # PipeWire-Wechsel war damit eine Zeile spaeter
                    # wieder weg. Am 13.10.2026 gemeldet: "Gespeichert
                    # und sofort aktiv", oben im Kopf stand aber weiter
                    # das alte Mikrofon, und CT hoerte nichts mehr.
                    # Ein Chef: in automatik entscheidet die Quellenwahl, sie kennt auch
                    # virtuelle Quellen (sm7db). pipewire_weg_waehlen() kannte sie nicht
                    # und meldete "ist nicht da" (Heikos Test 11.11.2026, 22:01).
                    if betriebsart() == "automatik" and quelle_waehlen_automatisch(gui, "einstellung"):
                        _dev_name = ACTIVE_AUDIO_DEVICE_NAME
                        _pegel = _pw_pegel(ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE, 0.8)
                    elif pipewire_weg_waehlen():
                        _dev_name = (_PW_BESCHREIBUNG.get(ACTIVE_PW_QUELLE)
                                     or ACTIVE_PW_QUELLE)
                        ACTIVE_AUDIO_DEVICE_NAME = _dev_name
                        AUDIO_BACKEND = "sox"      # Loop nimmt PipeWire
                        _pegel = _pw_pegel(ACTIVE_PW_QUELLE,
                                           ACTIVE_PW_KANAELE, 0.8)
                        print(f"{G}  Jetzt ueber PipeWire: {_dev_name}"
                              f"{RST}", flush=True)
                    else:
                        _ok, _dev_name = waehle_audio_geraet(
                            _dev_neu[0], CONFIG["samplerate"])
                        gui.add_log(("Mikrofon aktiv: " if _ok
                                     else "Mikrofon ersetzt durch: ")
                                    + _dev_name)
                        _pegel = mikrofon_pegel(ACTIVE_AUDIO_DEVICE)

                    gui_spaeter(gui, gui.add_log,
                                f"Mikrofon: {_dev_name}")
                    # Kopfzeile sofort nachziehen, nicht erst beim
                    # naechsten Sekundentakt.
                    _kopf = getattr(gui, "_kopf_aktualisieren", None)
                    if callable(_kopf):
                        gui_spaeter(gui, _kopf)
                    _pub = getattr(gui, "publisher", None)
                    if _pub is not None:
                        _pub.write()      # neuer Name in die Web-UI

                    # Kommt am neuen Geraet ueberhaupt etwas an? Wenn
                    # nicht, wird gesucht statt stumm zu bleiben — ein
                    # Geraet, das nach dem Umstecken nicht mehr da ist,
                    # darf CT nicht taub zuruecklassen.
                    if _pegel < PEGEL_STUMM and mikro_ursache_pruefen(gui, _dev_name):
                        pass                     # Ursache gemessen und gemeldet (Hauptauftrag 2)
                    elif _pegel < 0:
                        print(f"{Y}  '{_dev_name}' laesst sich nicht "
                              f"oeffnen — ich suche ein anderes.{RST}",
                              flush=True)
                        mikrofon_ersatz_suchen(gui)
                        if callable(_kopf):
                            gui_spaeter(gui, _kopf)
                    elif _pegel < PEGEL_STUMM:
                        # Still ist kein Fehler: vielleicht spricht
                        # gerade niemand. Gesagt wird es trotzdem.
                        print(f"{DIM}  Noch still auf '{_dev_name}' "
                              f"(Pegel {_pegel:.5f}){RST}", flush=True)
                        gui_spaeter(gui, gui.set_status,
                                    f"Mikrofon: {_dev_name[:28]}", "#00ff88")
                    else:
                        print(f"{G}  Signal am Mikrofon: "
                              f"Pegel {_pegel:.4f}{RST}", flush=True)
                        gui_spaeter(gui, gui.add_log,
                                    f"Mikrofon liefert Signal "
                                    f"(Pegel {_pegel:.3f})")

                # Hauptauftrag 4: Betriebsart geaendert -> Quellenwahl sofort.
                _art_neu = betriebsart()
                if _art_neu != _art_aktiv:
                    _art_aktiv = _art_neu
                    gui.add_log(f"Betriebsart: {_art_neu}")
                    quelle_waehlen_automatisch(gui, "einstellung")
                # Sprechtempo: Profil-Band neu ziehen.
                _tempo_neu = str(APPCONFIG.get("sprechtempo", _tempo)).lower()
                if _tempo_neu != _tempo and _tempo_neu in SPRECHTEMPO_PROFILE:
                    _tempo = _tempo_neu
                    (VAD_SILENCE_FRAMES, VAD_MAX_SECONDS,
                     VAD_SILENCE_CEIL, VAD_SILENCE_FLOOR) = _vad_werte(_tempo)
                    _stop_frames = VAD_SILENCE_FRAMES
                    gui.add_log(f"Sprechtempo: {SPRECHTEMPO_TEXT.get(_tempo, _tempo)}")

                # Sprache fuer Whisper.
                _lang_neu = str(APPCONFIG.get("sprache", _lang_cfg)).lower()
                if _lang_neu and _lang_neu != _lang_cfg:
                    _lang_cfg = _lang_neu
                    CONFIG["language"] = _lang_cfg
                    WHISPER_LANGUAGE = (None if _lang_cfg in ("auto", "none", "")
                                        else _lang_cfg)
                    gui.add_log("Sprache: " + ("automatisch (DE/EN)"
                                               if WHISPER_LANGUAGE is None
                                               else WHISPER_LANGUAGE))

                # Whisper-Modell: wird nachgeladen. Das dauert je nach
                # Groesse einige Sekunden — darum mit Status-Hinweis,
                # und das alte Modell bleibt bei einem Fehler aktiv.
                _mod_neu = str(APPCONFIG.get("whisper_model", _modell_aktiv))
                if _mod_neu and _mod_neu != _modell_aktiv:
                    gui.set_status(f"Lade Modell {_mod_neu}...", "#ff9900")
                    gui.add_log(f"Whisper-Modell wird geladen: {_mod_neu}")
                    try:
                        model = WhisperModel(
                            _mod_neu, device="cpu",
                            compute_type=CONFIG["compute_type"],
                            cpu_threads=int(CONFIG.get("cpu_threads", 8)))
                        _modell_aktiv = _mod_neu
                        CONFIG["whisper_model"] = _mod_neu
                        gui.add_log(f"Whisper-Modell aktiv: {_mod_neu}")
                    except Exception as _me:
                        gui.add_log(f"Modell {_mod_neu} nicht geladen: {_me}")
                    gui.set_status("Hoere zu...", "#00ff00")

            # Hotword-Schalter bei jedem Durchlauf frisch lesen: der
            # Settings-Tab schreibt nach APPCONFIG, und der Nutzer soll
            # dafuer COMTUX nicht neu starten muessen.
            _hw_neu = bool(APPCONFIG.get("hotword_aktiv", False))
            if _hw_neu != hw_enabled:
                hw_enabled = _hw_neu
                if hw_enabled:
                    _hw_aktiv_bis = 0.0     # wieder auf Weckwort warten
                    gui.set_status("Warte auf Hotword...", "#ff9900")
                    gui.add_log("Hotword eingeschaltet")
                else:
                    gui.set_status("Hoere zu...", "#00ff00")
                    gui.add_log("Hotword ausgeschaltet")

            # Heartbeat: Status-Datei regelmaessig neu schreiben, auch wenn
            # sich nichts aendert. Sonst veraltet "updated" im Leerlauf und
            # der Docker-Healthcheck kann Lebendigkeit nicht pruefen.
            if time.time() - _last_heartbeat >= HEARTBEAT_SEC:
                _last_heartbeat = time.time()
                _pub = getattr(gui, "publisher", None)
                if _pub is not None:
                    _pub.set_running(gui.running)

            # Control-Datei pruefen (Web-UI Start/Stop Button)
            try:
                mt = os.path.getmtime(gui._control_file)
                if mt != _ctrl_mtime:
                    _ctrl_mtime = mt
                    with open(gui._control_file) as _cf:
                        _ctrl = json.load(_cf)
                    new_running = bool(_ctrl.get("running", True))
                    if new_running != gui.running:
                        gui.running = new_running
                        # Desktop-Button an den Web-Schalter angleichen
                        gui_spaeter(gui, gui.refresh_toggle_button)
                        tray_zustand_setzen(
                            gui, "aktiv" if gui.running else "pausiert")
                        if gui.running:
                            gui.set_status("Hoere zu...", "#00ff00")
                            gui.add_log("System gestartet")
                            ansage("Comtux aktiv.")
                        else:
                            gui.set_status("Pausiert", "#ff9900")
                            gui.add_log("System pausiert")
                            ansage("Comtux pausiert.")
                            # Laufende Voraufnahme verwerfen wenn pausiert
                            _next_audio = None
                            _close_sd_stream()
            except (FileNotFoundError, Exception):
                pass

            if not gui.running:
                zustand_zeigen("pausiert")
                _close_sd_stream()
                time.sleep(0.5)
                continue

            now = time.time()
            sr  = CONFIG["samplerate"]

            # Die reine Lauschphase: Weckwort verlangt, Fenster zu, und
            # COMTUX hat keine eigene Frage offen. NUR dann darf
            # abgekuerzt werden — eine Rueckfrage wird direkt
            # beantwortet, siehe bestaetigung_offen().
            _lauscht_nur = (hw_enabled and now > _hw_aktiv_bis
                            and not bestaetigung_offen())

            # Aufnahmedauer: kuerzer im Wartezustand fuer schnelle Hotword-Reaktion
            if _lauscht_nur:
                dur = float(CONFIG.get("hotword_fenster_s", HOTWORD_REC_DUR))
                gui_spaeter(gui, gui.set_status, "Warte auf Hotword...", "#ff9900")
            else:
                dur = CONFIG["record_seconds"]

            # Nach langem Leerlauf von selbst aufhoeren.
            #
            # Ansage vom 14.10.2026: "wenn nach einer Minute nichts
            # kommt, dass COMTUX automatisch beendet — auch einstellbar
            # in den Einstellungen, wie lange COMTUX aktiv sein soll, um
            # das Dazwischenquatschen zu vermeiden."
            #
            # Dahinter steckt mehr als Bequemlichkeit: ein Assistent,
            # der stundenlang unbenutzt mithoert, hat viele Stunden
            # Gelegenheit, sich zu irren — und jede Fehlerkennung faellt
            # in einen Podcast oder ein Video hinein. Wer nichts von
            # ihm will, soll ihn auch nicht hoeren.
            _leer_s = float(APPCONFIG.get("leerlauf_ende_s", 0) or 0)
            # Taub ist nicht dasselbe wie unbenutzt.
            #
            # Anlass (15.10.2026): "Läuft irgendwas hat es jetzt
            # zerschossen." COMTUX lief gar nicht mehr. Im Protokoll:
            #
            #     [14.10.2026 08:06:58] START COMTUX 3.9.73
            #     [14.10.2026 08:08:34] ENDE  COMTUX 3.9.73
            #
            # 96 Sekunden. Das war die Leerlauf-Abschaltung — und sie
            # hatte recht: es kam ja wirklich kein Befehl. Nur lag das
            # nicht daran, dass niemand etwas wollte, sondern daran,
            # dass in config.json "hw:4,0" stand und diese Karte nicht
            # mehr existierte. COMTUX war taub und hat sich dafuer
            # selbst beendet — die Ursache damit aus dem Fenster
            # getragen, bevor man sie lesen konnte.
            #
            # Darum: wer nichts hoert, hat keinen Leerlauf, sondern
            # einen Fehler. Der gehoert in die Ampel, nicht ins Ende.
            if _leer_s > 0 and (_taub_runden >= 8 or _mikro_fehler >= 3):
                # _taub_runden: Geraet antwortet, liefert aber Nullen.
                # _mikro_fehler: Geraet laesst sich gar nicht oeffnen —
                # genau der Fall vom 14.10. ("hw:4,0": No such file or
                # directory). Beide Male ist Schweigen kein Leerlauf.
                _leer_s = 0
            if _leer_s > 0 and time.time() - _letzte_handlung > _leer_s:
                _was = str(APPCONFIG.get("leerlauf_aktion", "beenden"))
                _min = _leer_s / 60.0

                # Erst fragen, dann abschalten.
                #
                # Ansage vom 16.10.2026: "nach einer Minute vorher
                # abfragen, falls man versehentlich mal abgelegt ist,
                # und wenn innerhalb der Minute keine Antwort kommt,
                # dann abschalten."
                #
                # Bis V3.10.50 beendete sich COMTUX nach leerlauf_ende_s
                # ohne Vorwarnung — am 16.10. dreimal mitten im
                # Sprachtest, und jedes Mal sah es wie ein Absturz aus.
                # Jetzt gibt es eine Stufe davor:
                #
                #   1. COMTUX fragt "bist du noch da" — ueber speak(),
                #      also auch bei laufender Musik hoerbar. Eine
                #      Frage, die niemand hoert, ist keine.
                #   2. Fuer leerlauf_frage_s Sekunden hoert er OHNE
                #      Weckwort zu (dasselbe Fenster wie bei der
                #      Bestaetigung gefaehrlicher Befehle). Es genuegt
                #      IRGENDEINE verstandene Aeusserung — kein Befehl,
                #      kein "ja", nur ein Lebenszeichen.
                #   3. Kommt nichts, wird abgeschaltet.
                #
                # leerlauf_frage_s = 0 schaltet die Stufe ab.
                _frage_s = float(APPCONFIG.get("leerlauf_frage_s", 60) or 0)
                if _frage_s > 0 and not _leerlauf_gefragt:
                    _leerlauf_gefragt  = True
                    _leerlauf_frist    = time.time() + _frage_s
                    print(f"{Y}  Seit {_min:.0f} Minute(n) kein Befehl — "
                          f"ich frage nach und warte "
                          f"{_frage_s:.0f}s auf Antwort.{RST}", flush=True)
                    gui_spaeter(gui, gui.set_status,
                                "Bist du noch da?", "#ff9900")
                    gui_spaeter(gui, gui.add_log,
                                f"Leerlauf: nachgefragt, {_frage_s:.0f}s "
                                f"Zeit zu antworten")
                    # Ohne Weckwort zuhoeren, so lange die Frist laeuft.
                    bestaetigung_anfordern(_frage_s)
                    # ansage() statt speak(): "Bist du noch da?" ist
                    # keine Antwort auf einen Befehl, sondern eine
                    # Meldung ueber COMTUX selbst — und laeuft gerade
                    # Musik, soll sie nicht hineinreden. Die Frist
                    # laeuft trotzdem, und das Fenster zeigt die Frage;
                    # wer antwortet, wird gehoert.
                    ansage(LEERLAUF_FRAGE, gui)
                    continue
                if _leerlauf_gefragt and time.time() < _leerlauf_frist:
                    continue          # die Frist laeuft noch

                print(f"{Y}  Seit {_min:.0f} Minute(n) kein Befehl"
                      f"{' und keine Antwort' if _leerlauf_gefragt else ''}"
                      f" — COMTUX "
                      f"{'beendet sich' if _was == 'beenden' else 'pausiert'}."
                      f"{RST}", flush=True)
                if _was == "beenden":
                    zustand_zeigen("beendet")
                    gui_spaeter(gui, gui.add_log,
                                f"Leerlauf: nach {_min:.0f} Minute(n) beendet")
                    # Hier stand bis V3.10.49 ein eigener
                    # verabschieden(gui) davor — und beende_komplett()
                    # verabschiedet selbst. Daher kam der Abschied
                    # zweimal. Ein Weg, ein Satz.
                    beende_komplett(gui)
                    return
                gui.running = False
                zustand_zeigen("pausiert")
                gui_spaeter(gui, gui.add_log,
                            f"Leerlauf: nach {_min:.0f} Minute(n) pausiert")
                tray_zustand_setzen(gui, "pausiert")
                _letzte_handlung  = time.time()
                _leerlauf_gefragt = False
                bestaetigung_schliessen()
                continue

            # Seit 45 Sekunden kein Wort? Dann kurz alle Eingaenge
            # messen. Wer sein Mikrofon umsteckt, soll nicht warten
            # muessen, bis ihm einfaellt, COMTUX neu zu starten.
            _jetzt = time.time()
            if (_jetzt - _letzte_sprache > SPRACHE_SUCHE_NACH
                    and _jetzt - _letzte_suche > SPRACHE_SUCHE_NACH):
                _letzte_suche = _jetzt
                if mikrofon_besser_suchen(gui):
                    _letzte_sprache = _jetzt

            if _lauscht_nur:
                zustand_zeigen("hotword", str(
                    APPCONFIG.get("hotword", "comtux")))
            else:
                zustand_zeigen("hoert")
            _t_listen_start = time.time()

            # --- VAD-Aufnahme: stoppt automatisch nach Sprachende ---
            # Nimmt 0.25s-Frames auf. Stoppt nach VAD_SILENCE_FRAMES Stille nach Sprache.
            # Fallback: arecord und sox nehmen am Stueck auf, ohne das
            # Frame-VAD hier. SoX kann das Sprachende selbst erkennen
            # (config.json → sox_vad), arecord nimmt feste Dauer.
            if AUDIO_BACKEND in ("arecord", "sox"):
                if AUDIO_BACKEND == "sox":
                    # Ueber PipeWire, wenn es dafuer eine Quelle gibt:
                    # dort gibt es kein "Device or resource busy", und
                    # alle Eingaenge des Interfaces kommen herein.
                    if ACTIVE_PW_QUELLE and CONFIG.get("pipewire_vad", True):
                        # Am Satzende aufhoeren statt an der Uhr. In der
                        # Lauschphase mit kurzer Stille-Schwelle: "hey
                        # comtux" ist ein Wort, keine Rede, und hier
                        # zaehlt allein die Reaktionszeit. Im
                        # Befehlsmodus gilt die Schwelle, die sich das
                        # Sprechtempo-Profil gerade eingeregelt hat
                        # (_stop_frames) — wer Pausen macht, soll nicht
                        # mitten im Satz abgeschnitten werden.
                        _stille = (float(CONFIG.get("vad_stille_kurz_s", 0.45))
                                   if _lauscht_nur
                                   else _stop_frames * VAD_FRAME_DUR)
                        audio = _record_pipewire_vad(
                            ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE,
                            # aktiver_kanal(), dur, sr,   # bis 3.9.137: dur =
                            # record_seconds (7 s) auch im Befehlsmodus —
                            # Saetze endeten nach 7 s mitten im Wort.
                            aktiver_kanal(),
                            dur if _lauscht_nur else VAD_MAX_SECONDS, sr,
                            stille_s=_stille,
                            schwelle=float(CONFIG.get(
                                "pipewire_vad_schwelle", 0.010)))
                    elif ACTIVE_PW_QUELLE:
                        audio = _record_pipewire(
                            ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE,
                            aktiver_kanal(), dur, sr)
                    else:
                        audio = _record_sox(ACTIVE_ALSA_DEVICE, dur, sr)
                else:
                    audio = _record_arecord(ACTIVE_ALSA_DEVICE, dur, sr)
                if audio.size and float(np.abs(audio).max()) < 1e-5:
                    # Aufnahme gelungen, aber bitgenau still: das Geraet
                    # laesst sich oeffnen und liefert trotzdem nichts.
                    # Diese Pruefung gab es nur im sounddevice-Zweig —
                    # ausgerechnet nicht in dem Weg, der hier eingestellt
                    # ist. Grenze 1e-5 statt PEGEL_STUMM, damit ein
                    # stiller Raum (der Grundrauschen hat) nichts
                    # ausloest.
                    _taub_runden += 1
                    if _taub_runden == 8:
                        print(f"{Y}  Seit 8 Aufnahmen kommt gar nichts an "
                              f"— '{ACTIVE_AUDIO_DEVICE_NAME}' liefert "
                              f"keinen Ton.{RST}", flush=True)
                        gui_spaeter(gui, gui.set_status,
                                    "Mikrofon ohne Signal", "#ff4444")
                        tray_zustand_setzen(gui, "fehler")
                    if _taub_runden >= 12 and _taub_runden % 8 == 0:
                        if mikrofon_ersatz_suchen(gui):
                            _taub_runden = 0
                    continue
                if audio.size:
                    if _taub_runden >= 8:
                        tray_zustand_setzen(gui, "aktiv")
                    _taub_runden = 0

                if audio.size == 0:
                    # Leer heisst: gar nicht aufgenommen — Geraet belegt,
                    # abgezogen oder ausgeschaltet. Vorher fiel das mit
                    # dem Stille-Fall zusammen und COMTUX hoerte endlos
                    # einem Geraet zu, das nichts liefert (13.10.2026,
                    # PreSonus aus: ueber 60 gleiche Fehlerzeilen).
                    _mikro_fehler += 1
                    _grund = AUFNAHME_FEHLER_GRUND or "kein Grund genannt"
                    if _mikro_fehler in (1, 3) or _mikro_fehler % 15 == 0:
                        print(f"{Y}  Aufnahme fehlgeschlagen ({_grund}) — "
                              f"Versuch {_mikro_fehler}{RST}", flush=True)
                    if _mikro_fehler == 3:
                        gui_spaeter(gui, gui.set_status,
                                    "Mikrofon antwortet nicht", "#ff4444")
                        tray_zustand_setzen(gui, "fehler")
                        gui_spaeter(gui, gui.add_log,
                                    f"Mikrofon {ACTIVE_ALSA_DEVICE}: {_grund}")
                    # Nach fuenf Fehlversuchen (rund fuenf Sekunden) ist
                    # klar, dass es kein kurzer Konflikt ist. Dann wird
                    # ein anderes Mikrofon gesucht, statt weiter zu warten.
                    # Alle paar Sekunden neu schauen: ein Mikrofon, das
                    # wieder eingesteckt wird, soll im laufenden Betrieb
                    # zurueckkommen — ohne Neustart.
                    if ((_mikro_fehler == 5 or _mikro_fehler % 8 == 0)
                            and mikrofon_ersatz_suchen(gui)):
                        _mikro_fehler = 0
                        continue
                    time.sleep(1.0)
                    continue
                _mikro_fehler = 0
                # Hier stand bis V3.10.49 eine FESTE 0.015, waehrend
                # config.json min_aufnahme_rms = 0.012 fuehrte: zwei
                # Zahlen fuer dieselbe Frage, und die einstellbare war
                # wirkungslos. Verworfen wurde ausserdem stumm — wer
                # "COMTUX hoert mich nicht" sucht, fand im Protokoll
                # keine Zeile dazu. Beides behoben.
                #
                # Der Pegel steigt mit dem VAD-Schnitt von selbst: 1,2 s
                # Sprache in einer 7-Sekunden-Aufnahme ergaben RMS
                # 0.0116, dieselbe Sprache ohne die angehaengte Stille
                # liegt deutlich darueber. Die Schranke verwirft damit
                # wieder, wofuer sie gedacht war — einen Knacks in
                # Stille, nicht ein leises Mikrofon.
                # Gemessen wird der LAUTESTE Abschnitt, nicht das Mittel
                # ueber die ganze Aufnahme. Am 24.10.2026 stand im
                # Protokoll "zu leise: RMS 0.0118 < 0.0120" fuer eine
                # deutlich gesprochene Aeusserung — verworfen wurde sie
                # fuer die Stille DAHINTER. Begruendung und Rechnung in
                # sprach_pegel().
                _rms = sprach_pegel(audio, _sr_aufnahme)
                erkennung_merken(_rms)                   # Hauptauftrag 4
                pegel_melden(gui, _rms)
                # Der Effektivwert ueber die GANZE Aufnahme ist das
                # Futter fuer die Rauschschaetzung - er wird ohnehin
                # gebraucht und kostet nichts.
                _ganz = float(np.sqrt(np.mean(audio ** 2)))
                # grundrauschen_merken mit _ganz   # bis 3.9.140: die GANZE
                # Aufnahme — bei Sprache in jedem Fenster blieb das
                # Minimum auf Sprachhoehe (Laeufe 08.11.2026 13:39 und
                # 14:11). Auf dem PipeWire-Weg zaehlt jetzt der leiseste
                # Rahmen der Aufnahme; arecord und sox bleiben beim alten
                # Wert.
                _ruhe = (PW_VAD_RUHE["rms"]
                         if ACTIVE_PW_QUELLE and CONFIG.get("pipewire_vad", True)
                         else None)
                grundrauschen_merken(_ruhe if _ruhe is not None else _ganz)
                _rms_min = aufnahme_schwelle()
                if _rms < _rms_min:
                    print(f"{DIM}  Verworfen: zu leise "
                          f"(RMS {_rms:.4f} < {_rms_min:.4f}, Rauschen "
                          f"{GRUNDRAUSCHEN['rms']:.5f}, ueber die "
                          f"ganze Aufnahme {_ganz:.4f}){RST}", flush=True)
                    continue
            else:
                _frames        = []
                _pegel_max     = 0.0   # lauteste Stelle dieser Aufnahme
                _speech_frames = 0
                _silence_count = 0
                _pause_lauf    = 0   # laengste Pause INNERHALB dieser Aeusserung
                _erster_ton    = 0.0 # wann die Sprache begann (Nachzuegler-Erkennung)
                _max_frames    = int(VAD_MAX_SECONDS / VAD_FRAME_DUR)

                # Einmal JE AUFNAHME bestimmt, nicht je Frame: eine
                # Schwelle, die mitten im Satz mitwaechst, schneidet
                # genau den lauten Sprecher ab, der sie hochgezogen hat.
                if (VAD_GERAEUSCH_FAKTOR > 0
                        and len(_pegel_speicher) >= 20):
                    _boden = float(np.percentile(_pegel_speicher, 20))
                    _schwelle_jetzt = max(VAD_SPEECH_THRESH,
                                          _boden * VAD_GERAEUSCH_FAKTOR)
                    # DECKEL — ohne ihn macht dieses Verfahren COMTUX
                    # bei lauter Musik taub, statt ihm zu helfen.
                    #
                    # Nachgerechnet am Stresstest vom 18.10.2026, mit
                    # Silero-VAD als Massstab fuer "hier spricht
                    # wirklich jemand":
                    #
                    #   feste Schwelle          Sprache erfasst 100.0%
                    #   Faktor 2.2 ohne Deckel  Sprache erfasst  80.2%
                    #   Faktor 2.2 mit Deckel   Sprache erfasst 100.0%
                    #
                    # Ein Fuenftel der Sprache weg — und zwar genau
                    # dann, wenn die Musik so laut ist wie die Stimme:
                    # der gemessene Boden steigt bis dicht an die
                    # Stimme heran, und die Schwelle darueber hinaus.
                    # Eine Schwelle, die kein Frame mehr erreicht, ist
                    # dasselbe wie ein abgeschaltetes Mikrofon.
                    #
                    # Der Deckel haengt die Schwelle unter das, was im
                    # Raum ueberhaupt vorkommt: 70 % des 90.
                    # Perzentils der letzten 60 Sekunden. Damit bleibt
                    # immer etwas uebrig, das die Schwelle reissen
                    # kann. Kostet in ruhiger Umgebung nichts — dort
                    # liegt der Boden bei 0.001 und der Deckel weit
                    # ueber VAD_SPEECH_THRESH.
                    _spitze = float(np.percentile(_pegel_speicher, 90))
                    _schwelle_jetzt = max(
                        VAD_SPEECH_THRESH,
                        min(_schwelle_jetzt, 0.7 * _spitze))
                    # Nur melden, wenn es sich wirklich bewegt hat —
                    # sonst steht die Zeile viermal pro Sekunde da.
                    if (_schwelle_gesagt <= 0
                            or abs(_schwelle_jetzt - _schwelle_gesagt)
                            > 0.25 * max(_schwelle_gesagt, 1e-6)):
                        _schwelle_gesagt = _schwelle_jetzt
                        print(f"{DIM}  [Raum: Grundpegel {_boden:.4f} → "
                              f"Sprachschwelle {_schwelle_jetzt:.4f}]"
                              f"{RST}", flush=True)
                else:
                    _schwelle_jetzt = VAD_SPEECH_THRESH
                # Die Aufnahmerate richtet sich nach dem Geraet, nicht
                # umgekehrt. Siehe geraete_abtastrate().
                if _sd_stream is None:
                    _sr_aufnahme = geraete_abtastrate(ACTIVE_AUDIO_DEVICE, sr)
                    if _sr_aufnahme != sr:
                        print(f"{C}  Aufnahme mit {_sr_aufnahme} Hz "
                              f"(Geraet kann keine {sr} Hz){RST}", flush=True)
                _frame_samples = int(VAD_FRAME_DUR * _sr_aufnahme)

                # Persistenter Stream: einmalig öffnen statt 4x/s neu (kein PipeWire-Zucken)
                if _sd_stream is None:
                    try:
                        _sd_stream = sd.InputStream(
                            samplerate=_sr_aufnahme, channels=1,
                            dtype="float32",
                            device=ACTIVE_AUDIO_DEVICE,
                            blocksize=_frame_samples)
                        _sd_stream.start()
                        _mikro_fehler = 0
                    except Exception as _se:
                        # Typisch, wenn gerade ein anderes Programm das
                        # Geraet belegt (Browser mit YouTube, Konferenz-
                        # Software). Kein Grund aufzugeben: kurz warten
                        # und neu versuchen, nach mehreren Fehlschlaegen
                        # das Geraet neu suchen.
                        _sd_stream   = None
                        _mikro_fehler += 1
                        print(f"{Y}  Mikrofon belegt oder weg ({_se}) — "
                              f"Versuch {_mikro_fehler}{RST}", flush=True)
                        if _mikro_fehler == 3:
                            gui_spaeter(gui, gui.set_status,
                                        "Mikrofon belegt — warte", "#ff9900")
                            gui_spaeter(gui, gui.add_log,
                                        "Mikrofon belegt (anderes Programm?)")
                        if _mikro_fehler % 8 == 0:
                            # Vielleicht ist das Geraet ganz verschwunden
                            # (USB abgezogen) — neu suchen.
                            detect_input_device(samplerate=sr)
                        time.sleep(1.0)
                        continue

                for _ in range(_max_frames):
                    if not gui.running:
                        break
                    # Eine neue Einstellung hat Vorrang: Aufnahme
                    # abbrechen, damit ein Mikrofon-Wechsel nicht bis
                    # zum Ende der laufenden Aufnahme warten muss.
                    if EINSTELLUNG_NEU.is_set():
                        break
                    # Ein Frame dauert VAD_FRAME_DUR (0,25 s). Dauert er
                    # deutlich laenger, haengt der Stream — das passiert,
                    # wenn PipeWire das Geraet unter COMTUX wegzieht,
                    # weil ein anderes Programm es uebernimmt. Dann wird
                    # der Stream verworfen und neu aufgebaut, statt im
                    # read() stehen zu bleiben.
                    _t_frame = time.time()
                    try:
                        _chunk_data, _ueberlauf = _sd_stream.read(_frame_samples)
                    except Exception as _re:
                        print(f"{Y}  Audio-Stream abgerissen ({_re}) — "
                              f"wird neu aufgebaut{RST}", flush=True)
                        _close_sd_stream()
                        _frames = []
                        break
                    if time.time() - _t_frame > max(3.0, VAD_FRAME_DUR * 10):
                        print(f"{Y}  Audio-Stream haengt — wird neu "
                              f"aufgebaut{RST}", flush=True)
                        _close_sd_stream()
                        _frames = []
                        break
                    _chunk_flat = _chunk_data.flatten()
                    _frms = float(np.sqrt(np.mean(_chunk_flat ** 2)))
                    if _frms > _pegel_max:
                        _pegel_max = _frms

                    # Jeder Frame geht ins Pegelgedaechtnis — auch die
                    # mit Sprache. Das 20. Perzentil sucht sich daraus
                    # die ruhigen heraus; eine getrennte "Messphase"
                    # waere ein Zustand mehr, der falsch stehen kann.
                    _pegel_speicher.append(_frms)
                    if len(_pegel_speicher) > _pegel_speicher_max:
                        del _pegel_speicher[:-_pegel_speicher_max]

                    if _frms >= _schwelle_jetzt:
                        if _speech_frames == 0:
                            _erster_ton = time.time()
                        # Es ging weiter — die Stille davor war also nur eine
                        # Sprechpause, kein Satzende.
                        if _silence_count > 0:
                            _pause_lauf = max(_pause_lauf, _silence_count)
                        _speech_frames += 1
                        _silence_count  = 0
                        _frames.append(_chunk_flat)
                    elif _speech_frames > 0:
                        _silence_count += 1
                        _frames.append(_chunk_flat)

                        _stop = _stop_frames if VAD_ADAPTIV else VAD_SILENCE_FRAMES
                        if (_silence_count >= _stop
                                and _speech_frames >= VAD_MIN_SPEECH_FRAMES):
                            break  # Sprachende erkannt
                    # Kein Signal bisher: warten ohne Speichern

                # Abgebrochen, weil eine neue Einstellung ansteht: die
                # Aufnahme verwerfen und oben umstellen. Die Schwelle
                # darf aus so einem Abbruch nichts lernen.
                if EINSTELLUNG_NEU.is_set():
                    continue

                # --- Schwelle nachfuehren ---
                #
                # Bewusst unsymmetrisch: anheben geht schnell, senken
                # langsam. Ein zu kurzes Fenster zerschneidet jemandem den
                # Satz — ein zu langes kostet nur Zehntelsekunden. Der
                # Fehler darf also nur in die harmlose Richtung gehen.
                if VAD_ADAPTIV and _speech_frames:
                    _alt = _stop_frames

                    # (1) Nachzuegler: Sprache setzte fast unmittelbar nach
                    #     dem Aufnahmeende wieder ein -> zu frueh gekappt.
                    #     Staerkstes Signal, also kraeftig anheben und
                    #     danach eine Weile nicht senken.
                    if (_ende_letzte
                            and _erster_ton - _ende_letzte < VAD_NACHZUEGLER):
                        _stop_frames  = min(VAD_SILENCE_CEIL, _stop_frames + 4)
                        _senk_sperre  = 3

                    # (2) Pause nahe an der Schwelle -> anheben, bevor die
                    #     Person das naechste Mal abgeschnitten wird.
                    elif _pause_lauf >= 0.7 * _stop_frames:
                        _stop_frames  = min(VAD_SILENCE_CEIL,
                                            _pause_lauf + VAD_PAUSE_EXTRA)
                        _senk_sperre  = 2

                    # (3) Zuegig gesprochen -> Fenster vorsichtig verkleinern.
                    elif _senk_sperre > 0:
                        _senk_sperre -= 1
                    elif _pause_lauf == 0:
                        # gar keine Pause: eindeutig fluessige Sprache
                        _stop_frames = max(VAD_SILENCE_FLOOR, _stop_frames - 2)
                    elif _pause_lauf < 0.4 * _stop_frames:
                        _stop_frames = max(VAD_SILENCE_FLOOR, _stop_frames - 1)

                    if _stop_frames != _alt:
                        print(f"{DIM}  [Sprechtempo: Wartezeit "
                              f"{_alt * VAD_FRAME_DUR:.2f}s -> "
                              f"{_stop_frames * VAD_FRAME_DUR:.2f}s]{RST}", flush=True)
                    _ende_letzte = time.time()

                if _sd_stream is None:
                    continue  # Stream wurde verworfen — naechster Anlauf

                # Ein Geraet, das sich oeffnen laesst und trotzdem NICHTS
                # liefert, faellt sonst durch jedes Raster: die Aufnahme
                # gelingt ja, sie ist nur leer. Am 13.10.2026 hat COMTUX
                # so eine halbe Stunde lang "Hoere zu..." gedruckt, ohne
                # ein einziges Mal etwas zu hoeren.
                #
                # Die Grenze ist absichtlich bitgenaue Stille und nicht
                # PEGEL_STUMM: ein stiller Raum liefert immer noch
                # Grundrauschen, ein totes Geraet liefert exakt 0.0.
                # So kann ein leiser Abend keinen Mikrofonwechsel
                # ausloesen.
                if _pegel_max < 1e-5:
                    _taub_runden += 1
                    if _taub_runden == 8:
                        print(f"{Y}  Seit 8 Aufnahmen kommt gar nichts an "
                              f"— '{ACTIVE_AUDIO_DEVICE_NAME}' liefert "
                              f"keinen Ton.{RST}", flush=True)
                        gui_spaeter(gui, gui.set_status,
                                    "Mikrofon ohne Signal", "#ff4444")
                        tray_zustand_setzen(gui, "fehler")
                        gui_spaeter(gui, gui.add_log,
                                    f"Kein Signal von {ACTIVE_AUDIO_DEVICE_NAME}")
                    if _taub_runden >= 12 and _taub_runden % 8 == 0:
                        _close_sd_stream()
                        if mikrofon_ersatz_suchen(gui):
                            _taub_runden = 0
                            continue
                else:
                    _taub_runden = 0

                if not _frames or _speech_frames < VAD_MIN_SPEECH_FRAMES:
                    continue  # Kein echtes Signal — überspringen

                audio = np.concatenate(_frames)

                # Die Stille am Ende wurde nur aufgenommen, um das
                # Satzende zu erkennen — Whisper braucht sie nicht.
                # Ein halbes Frame bleibt als Luft stehen, damit kein
                # Laut abgeschnitten wird.
                if _silence_count > 1:
                    _schnitt = int((_silence_count - 1) * VAD_FRAME_DUR
                                   * _sr_aufnahme)
                    if 0 < _schnitt < len(audio) - int(0.3 * _sr_aufnahme):
                        audio = audio[:len(audio) - _schnitt]

                # Die fertige Aufnahme muss laut genug sein. Ein
                # einzelner Knacks reicht sonst aus, um die Aufnahme
                # auszuloesen; der Rest ist Stille, und Whisper fuellt
                # Stille zuverlaessig mit erfundenen Wiederholungen.
                #
                # Gemessen wird der LAUTESTE Abschnitt, nicht das Mittel
                # ueber alles — dieselbe Reparatur wie im PipeWire-Zweig
                # weiter oben, und aus demselben Grund. Hier faellt sie
                # kleiner aus, weil der Frame-VAD die Stille am Ende
                # schon abgeschnitten hat; eine Pause MITTEN in der
                # Aeusserung zaehlt aber weiterhin mit. Begruendung und
                # Rechnung in sprach_pegel().
                _ges_rms = sprach_pegel(audio, _sr_aufnahme)
                erkennung_merken(_ges_rms)               # Hauptauftrag 4
                pegel_melden(gui, _ges_rms)
                _ganz = float(np.sqrt(np.mean(audio ** 2)))
                grundrauschen_merken(_ganz)
                _ges_min = aufnahme_schwelle()
                if _ges_rms < _ges_min:
                    print(f"{DIM}  Verworfen: zu leise "
                          f"(RMS {_ges_rms:.4f} < {_ges_min:.4f}, Rauschen "
                          f"{GRUNDRAUSCHEN['rms']:.5f}, ueber die ganze "
                          f"Aufnahme {_ganz:.4f}){RST}", flush=True)
                    continue

            # Hier laufen beide Aufnahmewege zusammen, und hier steht
            # fest: es kam wirklich etwas an. Damit beginnt die Frist
            # fuer die Eingangssuche von vorn — siehe SPRACHE_SUCHE_NACH.
            _letzte_sprache = time.time()
            # Es kam wieder etwas an: der naechste Stille-Hinweis darf
            # wieder gesagt werden. Ohne das kaeme er genau einmal je
            # Programmlauf — siehe mikro_kein_signal().
            mikro_signal_vergessen()

            # Und damit beginnt auch die Leerlauf-Frist von vorn.
            #
            # Ansage vom 18.10.2026: "auch wenn Musik laeuft darf das
            # nicht passieren, auch wenn ich einen Befehl eingebe —
            # solange das Mikro was hoert, nicht abschalten."
            #
            # Bis hierher zaehlte als Lebenszeichen nur ein VERSTANDENER
            # Befehl. Wer dreimal etwas sagt und dreimal falsch
            # verstanden wird, hatte nach dieser Rechnung eine Minute
            # lang nichts getan — und wurde abgeschaltet, mitten im
            # Sprechen. Genau anders herum ist es richtig: die
            # Abschaltung ist fuer ein Mikrofon gedacht, an dem
            # STILLE herrscht, nicht fuer eines, an dem geredet wird.
            #
            # Diese Stelle ist bewusst gewaehlt: sie liegt HINTER
            # min_aufnahme_rms, es geht also nicht um irgendein
            # Rauschen, sondern um eine Aufnahme mit wirklichem Pegel.
            # Eine offene Rueckfrage ("bist du noch da") ist damit
            # ebenfalls beantwortet — sonst fiele COMTUX beim naechsten
            # Ablauf ohne Nachfrage sofort ins Abschalten.
            _letzte_handlung = time.time()
            if _leerlauf_gefragt:
                _leerlauf_gefragt = False
                bestaetigung_schliessen()
                print(f"{G}  Es kommt Ton an — ich hoere weiter.{RST}",
                      flush=True)
                gui_spaeter(gui, gui.add_log,
                            "Leerlauf: Mikrofon hoert etwas, laeuft weiter")

            gui_spaeter(gui, gui.set_status, "Verarbeite...", "#4a9eff")
            _t_erkennung = time.time()

            # Whisper bekommt die Zahlen direkt, nicht den Umweg ueber
            # eine WAV-Datei.
            #
            # Anlass (14.10.2026): COMTUX stand reihenweise auf
            #
            #     Fehler: 'ascii' codec can't decode byte 0xc3 in
            #             position 37: ordinal not in range(128)
            #
            # Der Traceback zeigte es: faster_whisper liest eine
            # uebergebene DATEI mit PyAV/FFmpeg ein. Geht dabei etwas
            # schief, holt PyAV den Fehlertext von FFmpeg — und
            # dekodiert ihn als ASCII (av/error.pyx). Auf einem
            # deutschen System ist dieser Text deutsch, das erste
            # "ue" oder "ae" sprengt die Dekodierung, und die echte
            # Ursache ist nicht mehr zu sehen. Ein Fehler, der beim
            # Melden selbst abstuerzt.
            #
            # Die Aufnahme liegt hier bereits als float32 vor. Gibt man
            # sie als numpy-Feld weiter, laeuft faster_whisper gar nicht
            # erst in decode_audio() — "if not isinstance(audio,
            # np.ndarray)". Damit ist PyAV aus dem Weg, dazu fallen
            # Schreiben, Einlesen und Loeschen einer Datei je Aufnahme
            # weg.
            #
            # Verlangt werden 16 kHz Mono. sox und arecord liefern das
            # schon; sounddevice nimmt mit der Rate auf, die das Geraet
            # hergibt, und wird hier sauber heruntergerechnet —
            # resample_poly filtert dabei, einfaches Ausduennen wuerde
            # Aliasing erzeugen.
            _sr_quelle = (sr if AUDIO_BACKEND in ("arecord", "sox")
                          else _sr_aufnahme)
            hoerprobe = np.ascontiguousarray(audio, dtype=np.float32)
            if _sr_quelle != sr:
                _t = _gcd(int(sr), int(_sr_quelle))
                hoerprobe = scipy_signal.resample_poly(
                    hoerprobe, int(sr) // _t, int(_sr_quelle) // _t
                ).astype(np.float32)
            # Fuer "Tonhoehe analysieren" aufheben — eine Aufnahme,
            # im Speicher, ohne Umweg ueber die Platte.
            #
            # In der Lauschphase NICHT: dort wird jede Aufnahme kopiert,
            # die nur die Frage "steht comtux drin" beantworten soll,
            # und "Tonhoehe analysieren" kann man ohnehin erst sagen,
            # wenn COMTUX zuhoert. Die letzte ECHTE Aufnahme bleibt
            # damit stehen, statt von Raumgeraeusch ueberschrieben zu
            # werden — das ist nebenbei auch die richtigere Antwort.
            if not _lauscht_nur:
                with LETZTE_AUFNAHME_LOCK:
                    LETZTE_AUFNAHME["audio"] = hoerprobe.copy()
                    LETZTE_AUFNAHME["samplerate"] = sr

            def _dekodieren(mdl, vorgabe):
                """Eine Aufnahme durch ein Modell — Segmente und Infoblock.

                Steht hier als Funktion, weil die Lauschphase seit
                V3.10.50 zwei Modelle nacheinander fragen kann; zwei
                abgeschriebene transcribe()-Aufrufe wuerden beim
                naechsten Parameter auseinanderlaufen.
                """
                _segs, _inf = mdl.transcribe(
                    hoerprobe,
                    language=WHISPER_LANGUAGE,
                    beam_size=CONFIG["beam_size"],
                    initial_prompt=vorgabe,
                    # Verhindert, dass sich eine Fehlerkennung ueber
                    # mehrere Aufnahmen hinweg fortschreibt.
                    condition_on_previous_text=False,
                    # Ohne Fallback bleibt es bei einem Durchgang.
                    temperature=([0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
                                 if CONFIG.get("temperature_fallback")
                                 else 0.0),
                )
                return list(_segs), _inf

            def _auswerten(segs):
                """Text und Konfidenz aus den Segmenten."""
                _gew = sum(max(1, len(sg.text)) for sg in segs)
                _lp  = sum(sg.avg_logprob * max(1, len(sg.text))
                           for sg in segs) / _gew
                _t = normalize_text(" ".join(sg.text for sg in segs
                                             ).strip().lower())
                return fuzzy_command_fix(_t), _lp

            # --- Erste Stufe: in der Lauschphase hoert das kleine Modell -
            # 0,3 s statt 2,1 s, und gesucht wird ein einzelnes
            # feststehendes Wort. Siehe HOTWORD_MODELL_STANDARD.
            _hw_mdl = hotword_modell_holen() if _lauscht_nur else None
            _stufe1 = False
            if _hw_mdl is not None:
                seg_list, _info = _dekodieren(_hw_mdl, HOTWORD_PROMPT)
                _stufe1 = True
            else:
                seg_list, _info = _dekodieren(
                    model, HOTWORD_PROMPT if _lauscht_nur else INITIAL_PROMPT)

            # no_speech_prob liegt pro Segment — alle Segmente sammeln und pruefen
            if not seg_list:
                gui_spaeter(gui, gui.set_status, "Hoere zu...", "#00ff00")
                continue

            if _stufe1:
                # Zweite Stufe. Zwei Gruende, das Hauptmodell doch noch
                # zu fragen — beide am 16.10.2026 gemessen:
                #
                #   1. 'tiny' hat kein Weckwort gefunden. Es verschluckt
                #      gelegentlich das erste Wort: bei "Comtux, mach
                #      die Musik leiser" hoerten 'tiny' UND 'base' nur
                #      "macht die Musik leiser". Ohne diesen zweiten
                #      Durchgang waere der Befehl verloren — eine
                #      schnellere Antwort, die Befehle verliert, ist
                #      keine Verbesserung.
                #   2. 'tiny' hat das Weckwort gefunden, aber es steht
                #      noch etwas dahinter. Fuer das "Ja?" genuegt
                #      'tiny', fuer einen Befehl nicht.
                _t1, _ = _auswerten(seg_list)
                _hat_weckwort = any(weckwort_treffer(_t1)[:2])   # exakt, Variante oder Fuzzy
                _nur_weckwort = len(befehl_bereinigen(_t1).split()) == 0
                if _hat_weckwort and _nur_weckwort:
                    print(f"{DIM}  [Weckwort ueber "
                          f"'{_HW_MODELL_NAME}' in "
                          f"{time.time() - _t_erkennung:.2f}s]{RST}",
                          flush=True)
                else:
                    seg_list, _info = _dekodieren(model, whisper_vorgabe())   # Prompt 05 Teil 3
                    if not seg_list:
                        gui_spaeter(gui, gui.set_status, "Hoere zu...",
                                    "#00ff00")
                        continue

            # Halluzination-Filter: Durchschnitt nsp > 0.75 = echtes Rauschen/Stille
            # all() mit 0.50 war zu streng: Sprache über TV-Hintergrund wurde geblockt
            # Durchschnitt erlaubt einzelne Segmente mit hohem nsp wenn andere niedrig
            _avg_nsp = sum(s.no_speech_prob for s in seg_list) / len(seg_list)
            if _avg_nsp > 0.85:
                gui_spaeter(gui, gui.set_status, "Hoere zu...", "#00ff00")
                continue

            # Konfidenz: Whispers eigenes avg_logprob, laengengewichtet,
            # damit ein kurzes Rauschsegment ein langes sauberes Segment
            # nicht nach unten zieht.
            text, _avg_lp = _auswerten(seg_list)

            if len(text) < CONFIG["min_text_length"]:
                gui_spaeter(gui, gui.set_status, "Hoere zu...", "#00ff00")
                continue

            # --- Konfidenz-Filter ---------------------------------------
            # Unsicheres verwerfen, aber nie etwas, das klar auf einen
            # bekannten Befehl zeigt: wer langsam oder undeutlich spricht,
            # liegt systematisch niedriger, und genau diese Nutzer soll
            # COMTUX bedienen.
            if _avg_lp < CONFIG["confidence_min"]:
                _known, _ = fuzzy_find_command(text)
                if _known is None:
                    print(f"{DIM}  Verworfen: unsicher "
                          f"({_avg_lp:.2f}) '{text}'{RST}", flush=True)
                    gui_spaeter(gui, gui.set_status, "Unsicher — bitte wiederholen", "#ff9900")
                    # gui_spaeter(gui, gui.add_log, f"? unsicher ({_avg_lp:.2f}): {text[:80]}")   # bis 3.9.136
                    gui_spaeter(gui, gui.add_log, f"? unsicher ({_avg_lp:.2f}): {text}")
                    continue
                # Wortlaut bewusst vorsichtig: hier steht nur, dass ein
                # Alias im Text VORKOMMT. Ob daraus ein Befehl wird,
                # entscheidet befehl_finden() samt Imperativ-Schranke
                # viel spaeter. Die alte Meldung "aber Befehl erkannt"
                # hat am 11.10.2026 die Fehlersuche in die falsche
                # Richtung geschickt: bei Radiotext ("internet of the
                # night, whatsie, micro") stand sie im Protokoll,
                # obwohl befehl_finden() nichts fand und nichts lief.
                print(f"{DIM}  [niedrige Konfidenz {_avg_lp:.2f}, "
                      f"Befehlswort im Text — wird geprueft]{RST}",
                      flush=True)

            # Erkannte Sprache protokollieren (nur im Auto-Modus relevant)
            if WHISPER_LANGUAGE is None and _info is not None:
                LETZTE_SPRACHE = _info.language or ""
                print(f"{DIM}  [Sprache {_info.language} "
                      f"{_info.language_probability:.2f} | Konfidenz {_avg_lp:.2f}]{RST}",
                      flush=True)

            # --- Erfundenes faellt vor dem Weckwort weg (V3.10.27) ----
            # Laeuft Radio oder Musik, liefert Whisper im Minutentakt
            # Liedtext und Wiederholungsschleifen: "play, play, play, ..."
            # oder "wetter wochenende, wetter wochenende, ...". Darin
            # stehen Befehlswoerter. Bis hierher lief das erst durch das
            # Weckwort-Gate und wurde dort auf Aehnlichkeit zu "comtux"
            # geprueft — bei hundert Woertern trifft irgendein Bigramm.
            # Seit V3.10.27 steht die Pruefung davor: was erfunden ist,
            # erreicht das Weckwort gar nicht erst, und das Protokoll
            # bleibt bei laufender Musik lesbar.
            if ist_halluzination(text):
                print(f"{DIM}  Verworfen: Halluzination "
                      f"'{text[:60]}'{RST}", flush=True)
                gui_spaeter(gui, gui.set_status, "Hoere zu...", "#00ff00")
                continue

            # Whisper erfindet auf Rauschen auch ganze englische Saetze
            # ("we got a big call on"), und englischer Liedtext kommt
            # hier genauso an. Die sind sprachlich einwandfrei, also
            # weder an Wiederholungen noch an der Konfidenz zu erkennen —
            # wohl aber daran, dass COMTUX auf Deutsch bedient wird. Der
            # Schutz wie beim Konfidenz-Filter: zeigt der Text klar auf
            # einen bekannten Befehl, bleibt er stehen.
            # Prompt 05 Teil 2: Weckwort anlernen — die Aeusserung wird Variante.
            if WECKWORT_LERNEN.get("aktiv") and weckwort_lernschritt(text, gui):
                gui_spaeter(gui, gui.set_status, "Weckwort anlernen ...", "#00ff00")
                continue
            if ist_fremdsprachig(text):
                _known, _ = fuzzy_find_command(text)
                if _known is None:
                    print(f"{DIM}  Verworfen: Halluzination "
                          f"(fremdsprachig) '{text[:60]}'{RST}", flush=True)
                    gui_spaeter(gui, gui.set_status, "Hoere zu...", "#00ff00")
                    continue

            # --- Hotword-Gate ---
            #
            # Eine offene Rueckfrage hebt das Weckwort auf. COMTUX hat
            # gerade selbst gefragt ("Bitte nochmal sagen zur
            # Bestaetigung") — wer darauf antwortet, soll sich nicht
            # erst wieder mit "hey comtux" anmelden muessen. Das
            # Fenster ist kurz und wird mit der Antwort geschlossen,
            # siehe BESTAETIGUNG_BIS.
            if hw_enabled and bestaetigung_offen():
                now = time.time()
                text = befehl_bereinigen(text)
                if not text:
                    continue
                print(f"{G}  Antwort auf die Rueckfrage: '{text}'{RST}",
                      flush=True)
                if not _leerlauf_gefragt and bestaetigung_antwort(text, gui):
                    continue                                     # Prompt 05 Teil 3: ja/nein genuegt
                # Hier ist jemand. Das genuegt — die Leerlauf-Frist
                # faengt von vorn an, auch wenn aus dem Satz kein
                # Befehl wird. Gefragt war ja nicht nach einem Befehl,
                # sondern ob noch jemand da ist.
                if _leerlauf_gefragt:
                    _leerlauf_gefragt = False
                    _letzte_handlung  = time.time()
                    bestaetigung_schliessen()
                    print(f"{G}  Gut — ich hoere weiter.{RST}", flush=True)
                    gui_spaeter(gui, gui.add_log,
                                "Leerlauf: Antwort gekommen, laeuft weiter")
            elif hw_enabled:
                now = time.time()
                if now > _hw_aktiv_bis:
                    # Wartezustand: scan-Eintrag zeigen, auf Hotword warten
                    # Gekuerzt: Radiotext kam frueher mit tausend
                    # Zeichen in einer Zeile und machte das Protokoll
                    # unlesbar. Der ganze Text steht weiter im Log.
                    _scan_kurz = text if len(text) <= 100 else text[:100] + " ..."
                    print(f"{DIM}  [scan] '{_scan_kurz}'{RST}", flush=True)
                    # gui_spaeter(gui, gui.set_recognized, text[:60])   # bis 3.9.136
                    # gui_spaeter(gui, gui.add_log, f"↺ {text[:120]}")  # bis 3.9.136
                    gui_spaeter(gui, gui.set_recognized, text)
                    gui_spaeter(gui, gui.add_log, f"↺ {text}")
                    # Hotword-Check: exakt ODER fuzzy (fuer unbekannte
                    # Whisper-Varianten). Die Pruefung steht seit dem
                    # 12.10.2026 als weckwort_fuzzy() auf Modulebene,
                    # damit sie pruefbar ist.
                    _hw_exakt, _hw_fuzzy, _hw_fast = weckwort_treffer(text)
                    if _hw_fuzzy:
                        print(f"{Y}  Hotword fuzzy erkannt in: {text!r}{RST}", flush=True)
                    if _hw_exakt or _hw_fuzzy:
                        # Hotword erkannt → Befehlsmodus aktivieren / verlängern
                        _war_bereits_aktiv = (_hw_aktiv_bis > 0)  # immer False im Wartezustand
                        _hw_aktiv_bis = now + HOTWORD_TIMEOUT
                        _letzte_handlung = time.time()
                        # Das Weckwort ist ein Lebenszeichen: eine
                        # offene Leerlauf-Rueckfrage ist damit
                        # beantwortet.
                        _leerlauf_gefragt = False
                        print(f"{G}  Hotword erkannt → aktiv fuer {HOTWORD_TIMEOUT}s{RST}", flush=True)
                        gui_spaeter(gui, gui.set_status, "Aktiv!", "#00ff00")
                        gui_spaeter(gui, gui.add_log, "Hotword erkannt — aktiv")
                        # quittung() statt speak(): fertige WAV aus dem
                        # Zwischenspeicher und kurzer Vorlauf. Gemessen
                        # kostete "Ja?" ueber speak() 2,5 s — fuer zwei
                        # Buchstaben. Siehe quittung().
                        quittung("Ja?")   # nur im Wartezustand; im aktiven Modus unten behandelt
                        # Weckwort und Anrede raus, siehe befehl_bereinigen()
                        text = befehl_bereinigen(text)
                        if _hw_fuzzy:
                            # Fuzzy-Variante entfernen: Einzelwort oder Bigramm entfernen
                            import string as _str2
                            from difflib import SequenceMatcher as _SM
                            def _fsim(a, b): return _SM(None, a, b).ratio()
                            words = text.split()
                            keep = [True] * len(words)
                            for _i, _w in enumerate(words):
                                _wc = _w.strip(_str2.punctuation)
                                if _fsim("comtux", _wc) >= 0.60:
                                    keep[_i] = False
                                elif _i + 1 < len(words):
                                    _bg = _wc + words[_i+1].strip(_str2.punctuation)
                                    if _fsim("comtux", _bg) >= 0.60:
                                        keep[_i] = False
                                        keep[_i+1] = False
                            text = ' '.join(w for w, k in zip(words, keep) if k)
                        text = weckwort_entfernen(befehl_bereinigen(text))
                        if not text:
                            continue   # nur Hotword gesagt, kein Befehl dahinter
                    else:
                        if _hw_fast:
                            # Prompt 05 Teil 2: Fast-Treffer sichtbar machen, nicht annehmen
                            print(f"{DIM}  [Weckwort?] klang wie das Weckwort, nicht "
                                  f"angenommen: '{text[:60]}'{RST}", flush=True)
                            gui_spaeter(gui, gui.add_log, f"? Weckwort? {text[:120]}")
                        continue   # kein Hotword → ignorieren
                else:
                    # Aktiver Befehlsmodus: Timer verlängern falls "comtux" nochmal gehört
                    # Prompt 05, Dazwischenreden (11.11.2026, Heikos Test 22:27): im
                    # aktiven Fenster zaehlte nur das exakte Wort, und ein alleiniges
                    # Weckwort verschwand still — "kommtuck!" landete dreimal als
                    # Befehl und COMTUX antwortete nicht. Jetzt: Fuzzy wie im
                    # Wartezweig, und nur Weckwort -> "Ja?" wie dort.
                    _hw_hier, _hw_fuzzy_aktiv, _ = weckwort_treffer(text)
                    if _hw_hier or _hw_fuzzy_aktiv:
                        _hw_aktiv_bis = now + HOTWORD_TIMEOUT
                        _letzte_handlung = time.time()
                        _leerlauf_gefragt = False
                    text = befehl_bereinigen(text)
                    if _hw_hier or _hw_fuzzy_aktiv:
                        text = weckwort_entfernen(text)
                    if not text:
                        if _hw_hier or _hw_fuzzy_aktiv:
                            print(f"{G}  Weckwort im aktiven Fenster → weiter aktiv fuer "
                                  f"{HOTWORD_TIMEOUT}s{RST}", flush=True)
                            gui_spaeter(gui, gui.set_status, "Aktiv!", "#00ff00")
                            quittung("Ja?")
                        continue
                    print(f"{G}  Befehl (aktiv): '{text}'{RST}", flush=True)

            # Nach dem Weckwort bleibt oft nur ein Fuellwort stehen
            # ("hey, !"). Das ist kein Befehl und kein Diktat — und es
            # darf vor allem nicht den Einfuegen-Dialog aufrufen.
            if not ist_brauchbarer_text(text):
                print(f"{DIM}  [nur Fuellwort: '{text}'] — verworfen{RST}",
                      flush=True)
                gui_spaeter(gui, gui.set_status,
                                 "Warte auf Hotword..." if hw_enabled
                                 else "Hoere zu...",
                                 "#ff9900" if hw_enabled else "#00ff00")
                continue

            # Die alte Zahl war die Zeit seit Beginn des Zuhoerens —
            # darin steckte vor allem die Wartezeit, bis jemand ueberhaupt
            # anfing zu sprechen. Was zaehlt, ist die Zeit NACH dem
            # Satzende: Stille-Erkennung plus Erkennung.
            _t_resp  = time.time() - _t_listen_start
            _t_erk   = time.time() - _t_erkennung
            print(f"{G}  Erkannt: '{text}'  ⏱ {_t_erk:.1f}s Erkennung "
                  f"(Fenster insgesamt {_t_resp:.1f}s){RST}")
            gui_spaeter(gui, gui.set_recognized, text)
            # gui_spaeter(gui, gui.add_log, f"✎ {text[:120]}")   # bis 3.9.136
            gui_spaeter(gui, gui.add_log, f"✎ {text}")

            # ── Verarbeitungs-Pipeline ────────────────────────────────
            # 1. Fuzzy-Matching (klassisch, sofort)
            # 2. Ollama LLM (natürliche Sprache, freie Fragen)
            # 3. Diktat-Fallback (tippen, sonst Zwischenablage)
            #
            # Das LLM stand hier vorher an erster Stelle. Auf diesem
            # Rechner rechnet gemma4:12b aber auf der CPU — gemessen
            # 70 bis 130 Sekunden pro Satz. Jeder Befehl wartete damit
            # erst in den Timeout, bevor ihn das Fuzzy-Matching bekam.
            # Jetzt treffen bekannte Befehle sofort, und das Modell
            # bekommt nur noch, was sonst niemand versteht.
            # Es ist etwas angekommen und verstanden worden — die Frist
            # fuer die Leerlauf-Abschaltung beginnt von vorn.
            _letzte_handlung  = time.time()
            _leerlauf_gefragt = False

            # 1. Fuzzy-Matching
            # Prompt 05 Teil 5: KI-Kern zuerst. Schweigt das Modell, Tabelle wie bisher.
            handled = False
            # Hauptauftrag 7: Beenden geht nie ueber das Modell. "beenden" wartete
            # 21,5 s auf die KI (Heikos Log 03:09), und ein Modell darf COMTUX
            # nicht aus einem Nebensatz heraus beenden.
            _quit_direkt = befehl_finden(text)[0] == "__quit__"
            if ki_kern_aktiv() and not _quit_direkt:
                gui_spaeter(gui, gui.set_status, "Denke...", "#4a9eff")
                handled = ki_befehl(text, gui)
            if not handled:
                handled = execute_command(text, gui)
            # Die zweite Haelfte von Heikos Punkt 3: unter dem Erkannten
            # steht, was daraus wurde. Der Pfeil ist eingerueckt, damit
            # beide Zeilen als ein Vorgang zu lesen sind.
            if handled and AKTION["text"]:
                print(f"{G}         → {AKTION['text']}{RST}", flush=True)

            # 2. Ollama LLM — nur fuer den Rest. Abschaltbar ohne
            #    Codeaenderung ueber config.json → ollama.aktiv = false.
            if ollama_aktiv() and not handled and OLLAMA_PARSER:
                gui_spaeter(gui, gui.set_status, "Denke...", "#4a9eff")
                ok, antwort = OLLAMA_PARSER.verarbeite(
                    text,
                    execute_fn=lambda cmd: execute_command(cmd, gui)
                )
                if ok:
                    handled = True
                    # Ollama laeuft NACH execute_command: der Merker
                    # steht hier noch auf dem, was die Suche nicht
                    # gefunden hat. Darum ausdruecklich setzen.
                    # aktion_merken(f"Ollama: {antwort[:60]}" if antwort   # bis 3.9.136
                    aktion_merken(f"Ollama: {antwort}" if antwort
                                  else "Ollama")
                    if antwort:
                        speak(antwort)
                        gui_spaeter(gui, gui.set_status, antwort[:40], "#00ff88")
                        # gui_spaeter(gui, gui.add_log, f"⚙ {antwort[:120]}")   # bis 3.9.136
                        gui_spaeter(gui, gui.add_log, f"⚙ {antwort}")

            # Befehlsverlauf protokollieren — unabhaengig vom Trefferweg.
            # Haengt seit v3.3.0 nicht mehr am entfernten HA-Zweig.
            if COMTUX_DB:
                try:
                    COMTUX_DB.verlauf_add(text, "", erfolg=handled)
                except Exception as _dbe:
                    print(f"{Y}  Verlauf nicht gespeichert: {_dbe}{RST}")

            # 3. Diktat-Fallback: Text, der kein Befehl war.
            #
            # COMTUX fasst von sich aus KEIN fremdes Fenster an. Der Text
            # wird angezeigt und protokolliert, nichts weiter.
            #
            # Zwei Anlaeufe davor haben jeweils den Ablauf zerstoert:
            #   bis v3.9.18  ging jeder Satz ueber wl-copy in die
            #                Zwischenablage. Jedes Zwischenablage-
            #                Ereignis holt den Klipper von Plasma nach
            #                vorne, der Fokus lag danach dort.
            #   in v3.9.19   wurde stattdessen direkt in das Fenster mit
            #                Fokus getippt. Noch schlimmer: COMTUX
            #                schrieb ungefragt in fremde Editoren, und
            #                der Einfuegen-Dialog sprang dazu.
            #
            # Beides war dieselbe Fehlannahme — dass COMTUX wissen kann,
            # wohin ein Satz gehoert. Kann es nicht. Also entscheidet das
            # der Mensch:
            #   Zwischenablage  nur auf das gesprochene Wort hin, siehe
            #                   COMMANDS["__zwischenablage__"]. Von selbst
            #                   schreibt COMTUX dort NIE hinein.
            #   "nur_anzeigen"  Standard: im Fenster anzeigen, sonst
            #                   nichts anfassen.
            #   "tippen"        nur wer es ausdruecklich in config.json
            #                   einschaltet, bekommt Text in das Fenster
            #                   mit Fokus getippt.
            # Kein Modus oeffnet noch von selbst einen Dialog.
            if not handled:
                # Fuer "zwischenablage kopieren" festhalten — der Befehl
                # selbst landet hier nie, denn er IST ein Befehl und
                # kommt mit handled=True heraus. Der Satz ueberschreibt
                # sich also nicht selbst.
                letzten_text_merken(text)
                if not HEADLESS_MODE:
                    _ziel = str(APPCONFIG.get("diktat_ziel",
                                              "nur_anzeigen")).lower()
                    if _ziel == "tippen":
                        if safe_type(text):
                            gui_spaeter(gui, gui.set_status, "Getippt",
                                        "#00ff88")
                            gui_spaeter(gui, gui.add_log,
                                        # f"Getippt: {text[:100]}")   # bis 3.9.136
                                        f"Getippt: {text}")
                        else:
                            # Kein stiller Umweg ueber die Zwischenablage:
                            # wer tippen will, will nicht kopieren.
                            gui_spaeter(gui, gui.set_status,
                                        "Tippen ging nicht", "#ff9900")
                            gui_spaeter(gui, gui.add_log,
                                        # f"Tippen ging nicht: {text[:100]}")   # bis 3.9.136
                                        f"Tippen ging nicht: {text}")
                    else:
                        # "nur_anzeigen" und alles Unbekannte: der Text
                        # steht im Fenster und im Verlauf (oben schon
                        # protokolliert) und bleibt sonst, wo er ist.
                        # print(f"{DIM}  Nicht verstanden: '{text[:60]}' "   # bis 3.9.136
                        print(f"{DIM}  Nicht verstanden: '{text}' "
                              f"→ kein Befehl gefunden. Sage "
                              f"\"zwischenablage kopieren\", wenn der Text "
                              f"dorthin soll.{RST}", flush=True)
                        gui_spaeter(gui, gui.set_status, "Kein Befehl",
                                    "#ff9900")
                        # gui_spaeter(gui, gui.add_log, f"? {text[:120]}")   # bis 3.9.136
                        gui_spaeter(gui, gui.add_log, f"? {text}")
                else:
                    # Headless/Docker: weder Tippen noch Zwischenablage
                    gui_spaeter(gui, gui.set_status, "Nicht erkannt", "#ff9900")

        except KeyboardInterrupt:
            break
        except Exception as e:
            # Die Stelle MIT Herkunft melden, und zwar nur beim ersten
            # Mal je Fehler.
            #
            # Anlass (14.10.2026, nachts): im Terminal stand siebzehn Mal
            #
            #     Fehler: 'ascii' codec can't decode byte 0xc3 in
            #     position 37: ordinal not in range(128)
            #
            # und sonst nichts. Ohne Datei und Zeile war daran nicht zu
            # erkennen, welcher der rund hundert Schritte im Loop den
            # Fehler wirft — gesucht wurde im Mikrofonweg, im Protokoll
            # und in config.json. Eine Fehlermeldung, die nicht sagt wo,
            # kostet mehr Zeit als sie spart.
            #
            # Dasselbe Problem siebzehn Mal zu drucken hilft auch nicht:
            # es schiebt den Anfang aus dem Fenster, und gerade der
            # erste Fehler ist der interessante. Darum zaehlen
            # Wiederholungen nur noch.
            import traceback
            _stelle = "unbekannt"
            _spur = traceback.extract_tb(e.__traceback__)
            if _spur:
                _letzte = _spur[-1]
                _stelle = (f"{os.path.basename(_letzte.filename)}:"
                           f"{_letzte.lineno} in {_letzte.name}()")
            _schluessel = f"{type(e).__name__}|{_stelle}"
            _wie_oft = _LOOP_FEHLER.get(_schluessel, 0) + 1
            _LOOP_FEHLER[_schluessel] = _wie_oft
            if _wie_oft == 1:
                print(f"{R}  Fehler in {_stelle}: "
                      f"{type(e).__name__}: {e}{RST}", flush=True)
                for _z in traceback.format_exception(
                        type(e), e, e.__traceback__):
                    for _teil in _z.rstrip().splitlines():
                        print(f"{DIM}    {_teil}{RST}", flush=True)
            else:
                print(f"{R}  Fehler in {_stelle} "
                      f"(zum {_wie_oft}. Mal): {e}{RST}", flush=True)
            time.sleep(1)

# ── Instanz-Lock: einer fuer alle Fassungen ───────────────────────────────────
# Bis V3.9.82 stand diese Logik nur im __main__-Block dieser Datei. Der
# Prototyp 4.0 importiert comtux_kern als Modul — __main__ laeuft dabei
# nicht, also hatte 4.0 GAR KEINEN Lock. Am 18.10.2026 liefen abends
# "comtux" und "comtux4" gleichzeitig; beide wollten dasselbe Mikrofon.
#
# Darum hier auf Modulebene, mit demselben Pfad fuer jede Fassung: wer
# das Mikrofon belegt, nimmt den Lock — 3.9 beim Start, 4.0 beim Start
# des Sprach-Loops. Den Prototyp nur ANZUSEHEN bleibt erlaubt, solange
# er nicht hoert.
_INSTANZ_LOCK_FH = None
INSTANZ_LOCK_PFAD = "/tmp/comtux.lock"


def instanz_lock_nehmen(pfad: str = "", wer: str = "COMTUX") -> tuple:
    """Belegt den gemeinsamen Lock. Gibt (True, "") oder (False, Grund).

    Zwei Pruefungen, weil eine nicht reicht:

      1. flock auf eine Datei — greift nur innerhalb EINES
         Dateisystems.
      2. _andere_instanz() ueber die Status-Datei — Desktop und
         Docker-Container haben getrennte /tmp und wuerden sich sonst
         nicht sehen, sich aber um dasselbe Mikrofon streiten.

    Die Dateikennung bleibt in _INSTANZ_LOCK_FH liegen: faellt sie aus
    dem Gueltigkeitsbereich, gibt das Betriebssystem den flock wieder
    frei, und der Lock waere wirkungslos.

    Der Grund kommt als Text zurueck und wird NICHT gedruckt — 4.0
    zeigt ihn im Fenster, 3.9 im Terminal.
    """
    global _INSTANZ_LOCK_FH
    import fcntl as _fcntl
    pfad = pfad or INSTANZ_LOCK_PFAD
    try:
        fh = open(pfad, "w")
        _fcntl.flock(fh, _fcntl.LOCK_EX | _fcntl.LOCK_NB)
    except BlockingIOError:
        return (False, f"{wer} laeuft bereits. Nur eine Instanz darf "
                       f"am Mikrofon haengen — beende die laufende "
                       f"zuerst (Stopp-Knopf oder Strg+C).")
    except OSError as e:
        # Kein Lock moeglich (Rechte, volles Dateisystem). Das darf den
        # Start nicht verhindern: lieber ohne Lock hoeren als gar nicht.
        return (True, f"Lock nicht moeglich ({e}) — ohne Instanzschutz.")
    _INSTANZ_LOCK_FH = fh

    fremde = _andere_instanz()
    if fremde:
        ort, alter = fremde
        instanz_lock_freigeben()
        return (False, f"Es laeuft bereits eine COMTUX-Instanz an {ort} "
                       f"(vor {alter:.0f}s geschrieben). Entweder Desktop "
                       f"ODER Docker, sonst greifen beide auf dasselbe "
                       f"Mikrofon zu. Docker beenden: comtux-stop")
    return (True, "")


def instanz_lock_freigeben() -> None:
    """Gibt den Lock frei. Mehrfach aufrufbar."""
    global _INSTANZ_LOCK_FH
    if _INSTANZ_LOCK_FH is None:
        return
    try:
        _INSTANZ_LOCK_FH.close()
    except OSError:
        pass
    _INSTANZ_LOCK_FH = None


# ──────────────────────────────────────────────────────────────────────────────
#  DER START — einmal fuer alle Fassungen
# ──────────────────────────────────────────────────────────────────────────────
# Bis V3.9.86 stand der ganze Ablauf im __main__-Block dieser Datei, und
# COMTUX_4.py baute ihn nach. Das ging vier Mal schief, und jedes Mal hat
# es Heiko gefunden, nicht ich:
#
#   18.10.  der Instanz-Lock fehlte in 4.0      -> zwei COMTUX am Mikrofon
#   19.10.  die Startbegruessung fehlte          -> 4.0 startete stumm
#   19.10.  COMTUX_AUDIO_NAME wurde nie gesetzt -> 4.0 hoerte auf der
#           Standardquelle, Grundpegel 0.0000, eine Minute lang nichts
#   19.10.  der Pegel kam nie an der Anzeige an -> "kein Signal"
#
# Nachbauen heisst: beim naechsten Schritt fehlt wieder etwas. Darum
# steht der Ablauf jetzt hier, und beide Fassungen rufen dieselben zwei
# Funktionen.
#
# ZWEI und nicht eine, weil der Fensterbau MITTEN im Ablauf liegt: erst
# das Startbild, dann das Whisper-Modell, dann das Fenster. Die Trennung
# verlaeuft genau dort:
#
#   comtux_vorbereiten()  Schritt 1-15: alles vor der Oberflaeche
#   <die Fassung baut ihr Fenster bzw. ihren Adapter>
#   comtux_loslegen()     Schritt 16-19: Signale, Web-UI, Begruessung, Loop
#
# START_SCHRITTE protokolliert jeden Schritt mit. Der Abnahmetest laesst
# beide Fassungen laufen und vergleicht die Listen — fehlt in einer ein
# Schritt, schlaegt er an. Das ist der Ersatz fuer "hoffentlich habe ich
# an alles gedacht".
def kern_version() -> str:
    """Die Version dieses Motors — aus dem eigenen Dateikopf.

    Dieselbe Technik wie _version_aus_kopf() in COMTUX_4.py, und aus
    demselben Grund: die Version steht damit an EINER Stelle. gitsave
    hebt beim Commit nur den Kopf; eine zweite Zahl im Code waere ab
    dem naechsten Commit falsch und bliebe es dauerhaft, weil der
    Abstand nicht kleiner wird.
    """
    try:
        import pathlib
        kopf = pathlib.Path(__file__).read_text(
            encoding="utf-8", errors="replace")[:4000]
        for zeile in kopf.splitlines():
            m = re.match(r"^#?\s*VERSION\s*:\s*([0-9.]+)", zeile.strip())
            if m:
                return m.group(1)
    except Exception:
        pass
    return "unbekannt"


# Hier stand nichts — und VERSION_STR wurde an drei Stellen benutzt.
#
# Gefunden am 24.10.2026: der Name war nirgends gesetzt. Aufgefallen
# ist das nie, weil ueberall "version or VERSION_STR" steht und
# COMTUX_4 immer eine Version uebergibt; der zweite Teil wurde dadurch
# nie ausgewertet. Im Headless-Weg, wo version leer bleibt, waere es
# ein NameError mitten im Start gewesen.
VERSION_STR = kern_version()


def versionszeile(fassung: str = "") -> str:
    """Welche Fassung laeuft — fuer die erste Zeile im Terminal.

    WARUM (24.10.2026): "Mein Test lief versehentlich mit 4.0.35, weil
    ich nicht neu gestartet hatte." Eine Stunde Messungen gegen einen
    Stand, der zehn Commits alt war. Der Fenstertitel nannte die
    Version zwar, im Terminal stand sie nirgends — und dort schaut man
    hin, wenn man ein Protokoll liest.

    WESHALB ZWEI Zahlen: COMTUX_4.py zaehlt hoch, wenn das Fenster
    angefasst wird, comtux_kern.py bei jedem Commit am Motor. Genau das
    war der Fall — 4.0.35 war aktuell, der Kern darunter zehn Commits
    alt. Eine Zahl allein haette den Irrtum nicht gezeigt.
    """
    kern = VERSION_STR
    if fassung and fassung != kern:
        return f"COMTUX {fassung} · Kern {kern}"
    return f"COMTUX {kern}"


START_SCHRITTE = []

# Dazu, wie LANGE jeder Schritt gebraucht hat: [(name, sekunden), ...].
#
# Anlass (24.10.2026): "Protokoll 09:19:11 → Begruessung erst 09:19:26
# (15 s)." Dazu Heikos Auflage: "Mit Zeitmessung im Protokoll
# vorher/nachher belegen." Genau das ging nicht. START_SCHRITTE haelt
# fest, WAS der Start tut, nicht WIE LANGE — wer etwas beschleunigen
# will, misst sonst mit der Stoppuhr am Terminalprotokoll, und das
# taugt fuer "gefuehlt schneller", nicht fuer einen Beleg.
#
# WESHALB eine ZWEITE Liste und nicht Paare in der ersten:
# test_startablauf.py vergleicht START_SCHRITTE Element fuer Element
# mit einer festen Sollliste und haelt damit beide Fassungen
# gegeneinander. Wuerden daraus Paare, faellt genau der Abnahmetest
# aus, der der Ersatz fuer "hoffentlich habe ich an alles gedacht" ist.
START_ZEITEN = []
_SCHRITT_BEGINN = [0.0]      # wann der laufende Schritt anfing
_START_BEGINN = [0.0]        # wann der erste Schritt anfing


def _schritt(name: str) -> None:
    """Haelt fest, was der Start gerade tut — und wie lange das vorige dauerte.

    Die Dauer wird beim NAECHSTEN Aufruf festgeschrieben: vorher ist sie
    nicht bekannt. Den letzten Schritt schliesst
    startzeiten_abschliessen() ab.
    """
    jetzt = time.time()
    if START_SCHRITTE:
        START_ZEITEN.append((START_SCHRITTE[-1],
                             jetzt - _SCHRITT_BEGINN[0]))
    else:
        _START_BEGINN[0] = jetzt
    _SCHRITT_BEGINN[0] = jetzt
    START_SCHRITTE.append(name)


def startzeiten_abschliessen() -> float:
    """Schreibt die Dauer des letzten Schritts fest. Gibt die Gesamtzeit.

    Mehrfach aufrufbar: ist der letzte Schritt schon erfasst, passiert
    nichts weiter. COMTUX 4 kann den Loop anhalten und neu starten, und
    dann laeuft der ganze Ablauf ein zweites Mal.
    """
    if not START_SCHRITTE:
        return 0.0
    if len(START_ZEITEN) < len(START_SCHRITTE):
        START_ZEITEN.append((START_SCHRITTE[-1],
                             time.time() - _SCHRITT_BEGINN[0]))
    return sum(d for _, d in START_ZEITEN)


def startzeiten_melden(wieviele: int = 4) -> None:
    """Schreibt die Startdauer ins Protokoll — gesamt und die Bremsen.

    Genannt werden die langsamsten Schritte, nicht alle zweiundzwanzig:
    gesucht wird, woran es haengt, und das sind erfahrungsgemaess drei
    oder vier. Die vollstaendige Liste steht in START_ZEITEN und geht
    ueber comtux_vorbereiten() auch an den Abnahmetest.
    """
    gesamt = startzeiten_abschliessen()
    if not START_ZEITEN:
        return
    bremsen = sorted(START_ZEITEN, key=lambda x: x[1], reverse=True)
    teile = " | ".join(f"{n} {d:.1f}s" for n, d in bremsen[:wieviele]
                       if d >= 0.05)
    print(f"{C}  Start: {gesamt:.1f}s" + (f"  ({teile}){RST}" if teile
                                          else f"{RST}"), flush=True)



def kanalweg_sichern() -> bool:
    """Mehrkanalige Interfaces wirklich hoeren — nicht nur Kanal 1.

    WARUM (gemessen am 19.10.2026, 13:38): Heikos Mikrofon steckt auf
    EINGANG 4 des Studio 1824c. Die PipeWire-Quelle hat 18 Kanaele:

        Kanal  4: RMS 0.19654   Spitze 1.0000   <- das Mikrofon
        alle anderen 17:        still

    Der Loop nahm ueber sounddevice mit channels=1 auf und bekam damit
    Kanal 1. Der ist leer. COMTUX stand mit offenem Mikrofon da,
    meldete "Grundpegel 0.0000" und reagierte auf nichts.

    WESHALB das keine neue Funktion braucht: die Automatik ist seit
    langem gebaut. _record_pipewire() sucht den lautesten Kanal jeder
    Aufnahme (siehe dort), aktiver_kanal() regelt den Vorrang, und
    mikrofon_beim_start_pruefen() sagt im Kommentar sogar woertlich
    "ein Mikrofon auf Kanal 4 ist ueberhaupt erst erreichbar". Sie lief
    nur nicht mehr an:

        detect_input_device() findet das Geraet ueber den NAMEN aus
        config.json, setzt AUDIO_BACKEND = "sounddevice" und kehrt
        zurueck  ->  mikrofon_beim_start_pruefen() steigt in der ersten
        Zeile aus ("not in sox/arecord")  ->  pipewire_weg_waehlen()
        wird nie gerufen  ->  ACTIVE_PW_QUELLE bleibt leer  ->  der
        Loop nimmt den sounddevice-Weg mit channels=1.

    Eine Regression durch Reihenfolge, keine fehlende Funktion.

    WIE: nach der Geraetesuche nachsehen, ob es fuer das gewaehlte
    Geraet eine PipeWire-Quelle mit MEHR als einem Kanal gibt. Dann
    gewinnt der PipeWire-Weg, denn nur er sucht den Kanal. Bei einem
    gewoehnlichen Mono-Mikrofon bleibt alles wie es war — dort ist
    sounddevice der kuerzere Weg.

    Gibt True zurueck, wenn ab jetzt ueber PipeWire aufgenommen wird.
    """
    global ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE
    global AUDIO_BACKEND, ACTIVE_AUDIO_DEVICE_NAME

    if ACTIVE_PW_QUELLE:
        # Quelle steht schon — der Aufnahmeweg aber vielleicht nicht.
        #
        # Hier stand "return True # laeuft ohnehin schon so". Das
        # stimmt beim ersten Start immer: ACTIVE_PW_QUELLE ist dann
        # leer, denn setze_pipewire_quelle() ruft nur
        # "pactl set-default-source" und setzt die Variable gar nicht.
        #
        # Es stimmt NICHT beim zweiten Mal im selben Prozess. COMTUX 4
        # kann den Sprach-Loop anhalten und neu starten, und
        # comtux_vorbereiten() laeuft dann ein zweites Mal:
        # detect_input_device() setzt AUDIO_BACKEND wieder auf
        # "sounddevice", die Quelle von vorhin steht noch da — und
        # dieser Rueckgriff liess den Loop im PortAudio-Zweig mit
        # channels=1 zurueck. Auf einem mehrkanaligen Interface heisst
        # das Kanal 1, und Heikos Mikrofon steckt auf Kanal 4.
        #
        # Darum wird der Schalter hier noch einmal gesetzt statt ihm zu
        # glauben. Bei einem Mono-Mikrofon bleibt alles wie es war.
        if ACTIVE_PW_KANAELE > 1 and AUDIO_BACKEND not in ("sox",
                                                           "arecord"):
            AUDIO_BACKEND = "sox"
            ACTIVE_AUDIO_DEVICE_NAME = (_PW_BESCHREIBUNG.get(
                ACTIVE_PW_QUELLE) or ACTIVE_PW_QUELLE)
            print(f"{G}  {ACTIVE_AUDIO_DEVICE_NAME}: "
                  f"{ACTIVE_PW_KANAELE} Kanaele — Aufnahmeweg wieder "
                  f"auf PipeWire gestellt{RST}", flush=True)
        return True
    if AUDIO_BACKEND in ("sox", "arecord"):
        return False                    # eigener Weg, hat eigene Pruefung
    if not pw_record_da():
        return False

    merk_quelle, merk_kanaele = ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE
    if not pipewire_weg_waehlen():
        ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = merk_quelle, merk_kanaele
        return False

    if ACTIVE_PW_KANAELE <= 1:
        # Einkanalig: sounddevice reicht und startet schneller.
        ACTIVE_PW_QUELLE, ACTIVE_PW_KANAELE = merk_quelle, merk_kanaele
        return False

    # Und den Aufnahmeweg wirklich umstellen.
    #
    # Das hat am 23.10.2026 gefehlt, und es war die ganze Reparatur:
    # audio_loop() betritt den PipeWire-Zweig nur, wenn AUDIO_BACKEND
    # "sox" oder "arecord" ist (siehe dort). Stand es auf
    # "sounddevice" — was detect_input_device() setzt —, lief der
    # PortAudio-Zweig mit channels=1 weiter, und ACTIVE_PW_QUELLE war
    # gesetzt, ohne je benutzt zu werden.
    #
    # Gemessen an dem Tag, waehrend COMTUX lief:
    #     pactl: 8450 (18ch Quelle) geoeffnet mit "1ch"
    #     pw-record auf Kanal 4:    RMS 0.19060
    # COMTUX hoerte also Kanal 1, waehrend das Mikrofon auf Kanal 4
    # kraeftig lieferte. Im Fenster stand "kein Signal".
    #
    # "sox" heisst hier nicht, dass sox benutzt wird — es ist der
    # Schalter, mit dem der Loop den PortAudio-Weg verlaesst. Dieselbe
    # Zeile steht beim Mikrofonwechsel im Betrieb (dort mit dem
    # Kommentar "Loop nimmt PipeWire").
    anzeige = _PW_BESCHREIBUNG.get(ACTIVE_PW_QUELLE) or ACTIVE_PW_QUELLE
    AUDIO_BACKEND = "sox"
    ACTIVE_AUDIO_DEVICE_NAME = anzeige
    print(f"{G}  {anzeige}: {ACTIVE_PW_KANAELE} Kanaele — Aufnahme ueber "
          f"PipeWire, der Kanal wird je Aufnahme gesucht{RST}", flush=True)
    return True


def comtux_vorbereiten(*, headless: bool = False, setup: bool = False,
                       melden=None, version: str = "") -> dict:
    """Alles, was VOR der Oberflaeche passiert. Gibt das Modell zurueck.

    melden(prozent, text) ist der Rueckruf fuer den Fortschritt — in 3.9
    das Startbild, in 4.0 die Bruecke zum Fenster. Ohne Rueckruf laeuft
    es still durch (Headless, Tests).

    Reihenfolge ist Absicht und nicht verhandelbar:
      - der Lock VOR allem, was das Mikrofon anfasst
      - audio_wunsch_setzen() VOR detect_input_device(), sonst sucht die
        Erkennung ohne zu wissen, was gewaehlt ist
      - interface_regler_setzen() VOR geraete_pruefen_im_hintergrund(),
        sonst misst COMTUX ein Interface, das noch falsch steht. Die
        Pruefung selbst laeuft seit dem 24.10.2026 nebenher und haelt
        den Start nicht mehr auf
      - build_initial_prompt() NACH detect_installed_apps(), sonst fehlen
        die erkannten Programme im Wortschatz
    """
    global COMTUX_DB, INITIAL_PROMPT
    START_SCHRITTE.clear()
    START_ZEITEN.clear()

    def _melde(p, t):
        if melden:
            try:
                melden(p, t)
            except Exception:
                pass

    # 1. Instanz-Lock — bevor irgendetwas das Mikrofon belegt.
    _schritt("lock")
    _ok, _grund = instanz_lock_nehmen(wer="COMTUX")
    if not _ok:
        raise RuntimeError(_grund)
    if _grund:
        print(f"{Y}  {_grund}{RST}", flush=True)

    # 2. Startprotokoll — und als allererste Zeile, WELCHE Fassung das
    #    hier ist. Am 24.10.2026 lief eine Stunde Messung gegen einen
    #    Stand, der zehn Commits alt war, weil nicht neu gestartet
    #    worden war und die Version nur im Fenstertitel stand.
    #    Begruendung samt der zwei Zahlen in versionszeile().
    _schritt("startprotokoll")
    print(f"{C}  {versionszeile(version)}{RST}", flush=True)
    start_protokollieren(version or VERSION_STR, "START",
                         "headless" if headless else "Desktop")

    # 3./4. Konfiguration, dazu was die Web-UI hinterlegt hat.
    _schritt("config")
    APPCONFIG.update(load_or_create_config())
    _schritt("web_settings")
    _uebernommen = uebernimm_web_settings()
    if _uebernommen:
        print(f"{G}  Einstellungen aus Web-UI uebernommen: "
              f"{', '.join(_uebernommen)}  ✅{RST}")

    # 5. Sprechtempo — headless nie fragen, dort gilt COMTUX_SPRECHTEMPO.
    _schritt("einwilligung")
    if headless and not einwilligung_erteilt():
        if os.environ.get("COMTUX_EINWILLIGUNG", "").lower() in ("ja", "yes", "1"):
            einwilligung_speichern()
        elif sys.stdin.isatty():
            print(f"\n{C}{EINWILLIGUNG_TEXT}{RST}\n")
            if input("  Einverstanden? (ja/nein): ").strip().lower() in ("ja", "j", "yes"):
                einwilligung_speichern()
        if not einwilligung_erteilt():
            raise RuntimeError("Ohne Einwilligung startet COMTUX nicht. "
                               "Headless: COMTUX_EINWILLIGUNG=ja setzen.")
    _schritt("sprechtempo")
    if not headless:
        setup_sprechtempo(APPCONFIG, erzwingen=setup)

    # 6. Konfiguration anwenden.
    _schritt("app_config")
    apply_app_config(APPCONFIG)

    # 6b. Und ab hier wird geredet, waehrend der Rest laedt.
    #
    # Gemessen am 24.10.2026: Start 09:28:10, Begruessung erst 09:28:20,
    # zugehoert ab 09:28:33 — dreiundzwanzig Sekunden, in denen nichts
    # zu hoeren war. Die Begruessung stand als Schritt 21 von 22 ganz
    # hinten.
    #
    # Hier und nicht frueher: apply_app_config() setzt Stimme,
    # Sprechtempo und die Vorlaufzeiten der Tonausgabe. Davor gesprochen
    # klaenge es anders als eingestellt.
    #
    # Hier und nicht spaeter: der naechste lange Posten ist das
    # Whisper-Modell, und genau darueber soll der Satz laufen.
    _schritt("begruessung")
    begruessung_starten()

    # 7. Das gewaehlte Mikrofon in die Umgebung.
    _schritt("audio_wunsch")
    _gesetzt = audio_wunsch_setzen()
    if _gesetzt:
        print(f"{C}  Mikrofon aus config.json: '{_gesetzt}'{RST}", flush=True)

    # 8. Installierte Programme.
    _schritt("apps")
    _melde(8, "Programme werden gesucht...")
    print("  Suche installierte Apps...", flush=True)
    detect_installed_apps()

    # 9. Headless: Hotword an, damit Radio und Fernsehen nicht steuern.
    if headless:
        _schritt("headless_hotword")
        if not APPCONFIG.get("hotword_aktiv"):
            APPCONFIG["hotword_aktiv"] = True
            print(f"{C}  Headless: Hotword-Modus automatisch aktiviert{RST}",
                  flush=True)
        import sys as _sys2
        _sys2.modules[__name__].HEADLESS_MODE = True
        print(f"{C}  Headless: Host-Relay aktiv → {RELAY_FILE}{RST}",
              flush=True)

    # 10. Befehlsverlauf.
    _schritt("datenbank")
    if MODULES_OK:
        try:
            COMTUX_DB = ComtuxDB()
            print(f"{G}  Befehlsverlauf aktiv  ✅{RST}")
        except Exception as _dbe:
            COMTUX_DB = None
            print(f"{Y}  Verlaufs-Datenbank nicht verfuegbar: {_dbe}{RST}")
    else:
        print(f"{Y}  database.py nicht gefunden — kein Befehlsverlauf{RST}")

    # 11. Ollama als Rueckfall fuer alles, was Fuzzy nicht versteht.
    _schritt("ollama")
    _ollama_melden()

    # 12. Modellname und Sprache: Umgebung > config.json > Code.
    _schritt("modellwahl")
    if APPCONFIG.get("whisper_model"):
        CONFIG["whisper_model"] = APPCONFIG["whisper_model"]
    if APPCONFIG.get("sprache"):
        CONFIG["language"] = APPCONFIG["sprache"]
    _wm = os.environ.get("COMTUX_WHISPER_MODEL", "").strip()
    if _wm:
        CONFIG["whisper_model"] = _wm

    # 13. Hardware richten, DANN messen.
    _schritt("interface_regler")
    interface_regler_setzen()
    _schritt("geraete_pruefen")
    _melde(20, "Mikrofone werden geprueft...")
    # Nebenher. Das Ergebnis braucht nur das Aufklappmenue im
    # Einstellungen-Reiter, und der ist beim Start nicht offen —
    # Begruendung in geraete_pruefen_im_hintergrund(). Synchron kostete
    # das auf Heikos Rechner acht der dreiundzwanzig Startsekunden.
    geraete_pruefen_im_hintergrund(CONFIG["samplerate"])

    # 14. Whisper laden — mit Fortschritt, falls jemand zusieht.
    _schritt("whisper")
    _melde(25, f"Whisper-Modell '{CONFIG['whisper_model']}' wird geladen...")
    print(f"  Lade Whisper '{CONFIG['whisper_model']}' "
          f"(faster-whisper, int8)...")
    _laden = {}

    def _modell_laden():
        try:
            _laden["model"] = WhisperModel(
                CONFIG["whisper_model"], device="cpu",
                compute_type=CONFIG["compute_type"],
                cpu_threads=int(CONFIG.get("cpu_threads", 8)))
        except Exception as e:
            _laden["fehler"] = e
        _laden["fertig"] = True

    if melden:
        Thread(target=_modell_laden, daemon=True).start()
        _wert = 25
        while not _laden.get("fertig"):
            _wert = min(88, _wert + 1)
            _melde(_wert, f"Whisper-Modell '{CONFIG['whisper_model']}' "
                          f"wird geladen...")
            time.sleep(0.25)
    else:
        _modell_laden()
    if _laden.get("fehler"):
        raise _laden["fehler"]

    # 15. Wortschatz — NACH detect_installed_apps(), sonst fehlen die
    #     erkannten Programme darin.
    _schritt("wortschatz")
    INITIAL_PROMPT = build_initial_prompt()
    print(f"{C}  Whisper-Wortschatz: {len(INITIAL_PROMPT)} Zeichen "
          f"aus {len(COMMANDS)} Befehlen{RST}", flush=True)
    print(f"{G}  Bereit!{RST}")
    print(f"{C}  Besuche comtux.app fuer Updates.{RST}\n")

    # 16. Mikrofon aufloesen und pruefen, ob es wirklich liefert.
    _schritt("mikrofon")
    _melde(92, "Mikrofon wird gesucht...")
    print("  Suche Mikrofon...")
    detect_input_device(samplerate=CONFIG["samplerate"])
    # Mehrkanalige Interfaces: ohne diesen Schritt hoert COMTUX nur
    # Kanal 1, und Heikos Mikrofon steckt auf Kanal 4 (19.10.2026).
    _schritt("kanalweg")
    kanalweg_sichern()
    mikrofon_beim_start_pruefen()

    return {"modell": _laden["model"], "version": version or VERSION_STR,
            "schritte": list(START_SCHRITTE)}


def _ollama_melden() -> None:
    """Baut den Ollama-Parser auf und sagt, woran man ist."""
    if not _OLLAMA_AVAILABLE:
        print(f"{Y}  comtux_ollama.py nicht gefunden — "
              f"Fuzzy-Matching aktiv{RST}", flush=True)
        return
    import comtux_ollama as _ollama_mod
    import sys as _sys
    _op = OllamaParser(COMMANDS)
    if not _op.verfuegbar():
        print(f"{Y}  Ollama nicht erreichbar — "
              f"Fuzzy-Matching als Fallback{RST}", flush=True)
        return
    _sys.modules[__name__].OLLAMA_PARSER = _op
    ki_vorwaermen()                                   # Prompt 05 Teil 5
    _modell = _ollama_mod.OLLAMA_MODEL
    if not ollama_aktiv():
        print(f"{Y}  Ollama erreichbar, aber in config.json "
              f"abgeschaltet (ollama.aktiv = false){RST}", flush=True)
    elif _op.modell_vorhanden():
        print(f"{G}  Ollama LLM aktiv — Modell: {_modell}{RST}", flush=True)
    else:
        print(f"{Y}  Ollama laeuft, aber Modell '{_modell}' fehlt — "
              f"Fuzzy-Matching als Fallback{RST}", flush=True)
        print(f"{Y}    Holen mit: ollama pull {_modell}  "
              f"(braucht Ollama >= 0.21){RST}", flush=True)


def comtux_loslegen(modell, gui, *, headless: bool = False,
                    im_faden: bool = True) -> None:
    """Signale, Web-Monitor, Begruessung, Sprach-Loop. Schritt 17-20.

    im_faden=True startet den Loop in einem eigenen Faden und kehrt
    zurueck — so braucht es 3.9 (dort laeuft danach root.mainloop() im
    Hauptfaden) und so vertraegt es auch 4.0. Headless laeuft direkt
    hier weiter, dort gibt es keinen Hauptfaden, der wartet.

    Die Reihenfolge Begruessung VOR Loop ist keine Kosmetik: steht das
    Mikrofon schon offen, waehrend COMTUX spricht, hoert es sich selbst.
    Am 13.10.2026 wurde aus "Dein" das Wort "dateien", und der
    Dateimanager ging auf.
    """
    _schritt("signale")
    signale_verbinden(gui)

    _schritt("webui")
    starte_webui()

    def _reden_dann_hoeren():
        _schritt("bereit")
        # Die Begruessung laeuft seit Schritt 6b nebenher (siehe
        # begruessung_starten). Hier wird sie nur noch abgewartet —
        # denn gleich oeffnet das Mikrofon, und steht es offen waehrend
        # COMTUX spricht, hoert es sich selbst: am 13.10.2026 wurde aus
        # "Dein" das Wort "dateien" und der Dateimanager ging auf.
        if headless:
            # Headless hat keinen Fensteraufbau, ueber den sich etwas
            # legen koennte — dort bleibt der eigene Satz an seiner
            # Stelle.
            startansage_sagen("Willkommen bei COMTUX. Headless Modus aktiv. "
                              "Ich hoere zu.", gui=gui)
        else:
            begruessung_abwarten()
            # Bis V3.9.135 folgte hier "Bereit. Ich hoere." — am
            # 07.11.2026 von Heiko gestrichen. Das Mikrofon oeffnet
            # weiter erst nach dem Ende der Begruessung (join oben).
            # ansage(BEREIT_TEXT, gui)
        _schritt("loop")
        startzeiten_melden()
        audio_loop(modell, gui)

    if im_faden and not headless:
        Thread(target=_reden_dann_hoeren, daemon=True).start()
    else:
        _reden_dann_hoeren()


if __name__ == "__main__":
    import argparse as _ap


    _parser = _ap.ArgumentParser(
        description="COMTUX — KI-gestuetzte Sprachsteuerung (Heiko Schaefer / TUXPLAYER)",
        formatter_class=_ap.RawDescriptionHelpFormatter,
        epilog="  Besuche https://comtux.app fuer Updates und Dokumentation.")
    _parser.add_argument(
        "--headless", action="store_true",
        help="Headless-Modus: kein GUI — ideal fuer Docker und Industrie 4.0")
    _parser.add_argument(
        "--setup", action="store_true",
        help="Einrichtung: Sprechtempo abfragen und in config.json speichern")
    _parser.add_argument(
        "--audio-check", action="store_true",
        help="Audio-Bericht zeigen (Soundsystem, Geraete, Pegel) und "
             "optional das Mikrofon auswaehlen — startet COMTUX nicht")
    _args = _parser.parse_args()

    version = get_and_update_version()
    print_banner(version)

    # --audio-check laeuft fuer sich: Bericht zeigen, Mikrofon waehlen,
    # fertig. COMTUX selbst wird dabei nicht gestartet — so laesst sich
    # der Ton auch pruefen, wenn schon eine Instanz laeuft.
    if _args.audio_check:
        APPCONFIG.update(load_or_create_config())
        _name = str(APPCONFIG.get("audio_device_name") or "").strip()
        if _name:
            os.environ["COMTUX_AUDIO_NAME"] = _name
        elif APPCONFIG.get("audio_device") is not None:
            os.environ["COMTUX_AUDIO_DEVICE"] = str(APPCONFIG["audio_device"])
        detect_input_device()
        audio_bericht(pegel_messen=True)
        audio_auswahl_anbieten()
        sys.exit(0)

    if _args.headless:
        print(f"{C}  Modus    : HEADLESS  (Docker / Industrie 4.0){RST}")
        print(f"{C}  Befehl   : python comtux_kern.py --headless{RST}\n")

    # Im GUI-Betrieb laeuft das Laden hinter einem Startbild. Dafuer
    # muss Tk schon stehen — das Hauptfenster bleibt so lange verborgen.
    _root   = None
    _splash = None
    if not _args.headless and tk is not None:
        try:
            _root = tk.Tk()
            _root.withdraw()
            _splash = SplashScreen(_root, version)
            _splash.melden(8, "Mikrofone werden geprueft...")
        except Exception as _te:
            print(f"{Y}  Startbild nicht moeglich: {_te}{RST}", flush=True)
            _root = _splash = None

    # ── Der gemeinsame Start ────────────────────────────────────────────
    # Alles, was frueher hier stand, liegt seit V3.9.87 in
    # comtux_vorbereiten(): Lock, Startprotokoll, Konfiguration,
    # Web-Einstellungen, Sprechtempo, Mikrofonwunsch, Programme,
    # Datenbank, Ollama, Modellwahl, Interface-Regler, Geraetepruefung,
    # Whisper, Wortschatz, Mikrofon. COMTUX_4.py ruft dieselbe
    # Funktion — damit kann dort kein Schritt mehr fehlen.
    try:
        _z = comtux_vorbereiten(
            headless=_args.headless, setup=_args.setup,
            melden=(_splash.melden if _splash else None),
            version=version)
    except RuntimeError as _lockfehler:
        if _splash:
            _splash.schliessen()
        print(f"\033[1;31m  FEHLER: {_lockfehler}\033[0m\n")
        sys.exit(1)
    model = _z["modell"]

    if _args.headless:
        # ─── HEADLESS-PFAD: direkter Audio-Loop ohne Tkinter ─────────────
        gui = HeadlessGUI()
        kasten(["COMTUX — Headless / Docker",
                "Besuche comtux.app fuer Updates"], C)
        gui.add_log("Headless-System bereit")
        try:
            comtux_loslegen(model, gui, headless=True)
        except KeyboardInterrupt:
            print()
            beende_komplett(gui)
    else:
        # ─── GUI-PFAD: normaler Tkinter-Betrieb ──────────────────────────
        if _splash:
            _splash.melden(100, "COMTUX ist bereit.")
            time.sleep(0.4)
        root = _root if _root is not None else tk.Tk()
        gui  = ComtuxGUI(root, version)
        if _splash:
            _splash.schliessen()
        root.deiconify()

        def _start_background():
            """Wird von mainloop gerufen — erst dann sind after()
            Aufrufe sicher."""
            # Mikrofon-Boost fuer Heiko (PipeWire/CachyOS)
            try:
                import subprocess
                subprocess.run(["wpctl", "set-volume",
                                "@DEFAULT_AUDIO_SOURCE@", "1.2"], check=False)
            except Exception:
                pass
            # Hier stand ein kleiner Kasten mit "COMTUX —
            # Sprachassistent". Den Platz hat jetzt der
            # Willkommensgruss, der vorher im Docstring von kasten()
            # lag und darum nie gedruckt wurde.
            willkommen_zeigen(C)
            Thread(target=lambda: (time.sleep(3),
                                   gui_spaeter(gui, setup_tray, gui)),
                   daemon=True).start()
            gui.add_log("System bereit")

            # Signale, Web-Monitor, Begruessung und Loop — derselbe Weg
            # wie in COMTUX_4.py. Die Begruessung wird komplett
            # abgewartet, BEVOR das Mikrofon aufgeht: sonst hoert
            # COMTUX sich selbst (13.10.2026: aus "Dein" wurde
            # "dateien", und der Dateimanager ging auf).
            comtux_loslegen(model, gui)

        root.after(200, _start_background)

        try:
            root.mainloop()
        except KeyboardInterrupt:
            print()
            beende_komplett(gui)
