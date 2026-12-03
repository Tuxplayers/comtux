#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX)
# DATEI        : COMTUX_4.py — START. Die gueltige Fassung.
# SYSTEM       : Oberflaeche auf CustomTkinter, Motor in comtux_kern.py
# STAND        : Seit dem 19.10.2026 kein Prototyp mehr, sondern DIE
#                Fassung: comtux startet diese Datei, der Startablauf
#                ist derselbe wie in 3.9 (comtux_vorbereiten).
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de — comtux.app
# DATUM        : 14.11.2026
# ZEIT         : 10:32:10
# VERSION      : 4.0.50
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
# BESCHREIBUNG : Die Oberflaeche von COMTUX auf CustomTkinter: sechs
#                Reiter, abgerundete Schaltflaechen, maskiertes
#                Passwortfeld und eine threadsichere Bruecke fuer die
#                Audio- und Whisper-Faeden. Angefangen als Probelauf
#                fuer den Wechsel von nacktem Tkinter — seit dem
#                19.10.2026 ist es das Programm selbst.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
#
# WEB-MONITOR BEKOMMT WIEDER DEN LIVE-STAND (07.11.2026, 19:20, V4.0.41)
#
#   Fund 07.11.2026: comtux_status.json trug den Stand vom 19.10.2026,
#   obwohl COMTUX 4.0 taeglich lief. Der Adapter LoopGui hatte keinen
#   StatusPublisher — HeadlessGUI (Container) und die alte 3.9-
#   Oberflaeche schrieben, 4.0 nicht. Heiko: "die webgui muss
#   mitschreiben und auch das selber ausgeben wie comtux selber."
#   Jetzt bekommt LoopGui in sprachloop_starten() einen Publisher und
#   spiegelt Status, Erkanntes, Log und Lauf-Zustand hinein; der
#   Programm-Scan schreibt die OFFEN-Liste als Feld "prozesse". Beim
#   Beenden bekommt abschied_abwarten() den Adapter, damit "Beendet"
#   in der Datei steht. Die Instanzpruefung (_andere_instanz) ueber-
#   springt die eigene Datei, ein Neustart nach Strg+C bleibt frei.
#
# OFFENE PROGRAMME IM REITER HOEREN (07.11.2026, 16:55, V4.0.40)
#
#   Heiko: "Was COMTUX an laufenden Programmen erkannt hat, muss in der
#   GUI transparent angezeigt werden." Unter der Pegelzeile steht jetzt
#   die Zeile OFFEN mit den Programmen aus der Tabelle, die gerade
#   laufen. Gefuellt wird sie von prozess_scan_faden(): ein eigener
#   Faden, der alle prozess_scan_s Sekunden (Standard 5, aus config.json,
#   0 schaltet ab) comtux_kern.laufende_programme() fragt und das
#   Ergebnis NUR ueber die Bruecke meldet. Erster Durchgang 2 s nach dem
#   Loop-Start. Ins Terminal schreibt er nur, wenn sich die Liste
#   geaendert hat oder der Scan fehlschlaegt — mit Datum, die Uhrzeit
#   stempelt log() selbst. Keine Ansage, kein Eintrag im Verlauf.
#   Beschriftung "OFFEN" und Platzhalter "—": VORLAEUFIG - Wortlaut
#   entscheidet der Nutzer.
#
# DIES IST COMTUX — NICHT MEHR DER PROBELAUF DAFUER
#
#   Angefangen hat die Datei als Prototyp mit einer einzigen Frage:
#   traegt CustomTkinter die Oberflaeche von COMTUX, ohne dass wir uns
#   die Threadsicherheit kaputtmachen? Die Antwort war ja.
#
#   Seit dem 19.10.2026 ist sie das Programm: "comtux" startet diese
#   Datei, die Spracherkennung laeuft, und der Startablauf ist
#   derselbe wie in 3.9 — comtux_vorbereiten() und comtux_loslegen()
#   im Kern, von beiden Fassungen gerufen. Nachgebaut wird hier
#   nichts mehr; genau der Nachbau hatte vier Mal einen Schritt
#   vergessen (Lock, Begruessung, Mikrofon-Umgebung, Kanalwahl).
#
#   comtux_kern.py ist der Motor und bleibt es.
#
# WARUM DIE THREADBRUECKE DER KERN IST
#
#   Tkinter ist nicht threadsicher, und CustomTkinter liegt obendrauf —
#   es erbt diese Eigenschaft vollstaendig. Ein Widget-Aufruf aus einem
#   fremden Faden geht meistens gut und stuerzt dann irgendwann ab, an
#   einer Stelle, die mit der Ursache nichts zu tun hat. Genau das ist
#   bei COMTUX gefaehrlich: dort laufen Aufnahme, Whisper, Tray,
#   Web-Monitor und das Update-Modul alle neben der Oberflaeche.
#
#   Darum hier der Weg, der auch in 4.0 gelten soll: ein Faden schreibt
#   NUR in eine queue.Queue. Die Oberflaeche holt sich das in ihrem
#   eigenen Takt ueber after() ab. Kein fremder Faden fasst je ein
#   Widget an.
#
# WAS HIER STEHT UND WAS IM KERN
#
#   hier  : Fenster, sechs Reiter, dunkles Thema, abgerundete
#           Schaltflaechen, maskiertes Passwortfeld, Protokollfeld,
#           Haken, Ampel, Systray, Stimmgeraet — und die Threadbruecke,
#           ueber die alles davon aus fremden Faeden erreichbar ist.
#   Kern  : Spracherkennung, Mikrofonwahl, Hotword, Piper, Befehle,
#           Wetter, Musik, der ganze Sprach-Loop. COMTUX_4.py ruft
#           ihn, statt ihn zu kennen.
#
#   Die Trennung ist der Grund, warum 4.0 nichts verpasst: was im Kern
#   dazukommt, hat diese Datei automatisch.
#
# WAS 4.0 AUS 3.9 ERBT, OHNE DASS ES HIER STEHT (18.10.2026)
#
#   Gefragt wurde: "muss alles in die neue Version auch uebernommen
#   werden." Fuer die beiden Reparaturen von V3.9.79 ist dafuer nichts
#   zu tun — und das ist kein Zufall, sondern der Grund, warum 4.0 den
#   Loop nicht nachbaut, sondern aufruft:
#
#       _wahl = c39.detect_input_device(...)   <- Reparatur 1 sitzt hier
#       c39.audio_loop(modell, adapter)        <- Reparatur 2 sitzt hier
#
#   1. Ein ausdruecklich gewaehltes "pw:"-Mikrofon schlaegt
#      audio_backend = "sox". Vorher widersprachen sich in config.json
#      "audio_device": "pw:...papalook..." und "audio_backend": "sox";
#      der sox-Zweig liess die ganze Geraetesuche weg und nahm SIEBEN
#      SEKUNDEN AM STUECK auf, ohne Schnitt am Satzende. Bei laufender
#      Musik bekam Whisper damit sieben Sekunden Musik zu hoeren und
#      erfand Saetze ("hello, my name is tykel.").
#   2. Die Leerlauf-Frist faengt bei jeder Aufnahme mit wirklichem
#      Pegel von vorn an, nicht erst bei einem verstandenen Befehl.
#      Solange das Mikrofon etwas hoert, schaltet COMTUX nicht ab.
#
#   Was 4.0 selbst tragen muss, ist die ANZEIGE davon: der
#   Einstellungen-Reiter zeigt leerlauf_ende_s und leerlauf_frage_s,
#   und der Leerlauf-Hinweis im Protokoll kommt ueber die Bruecke aus
#   dem Loop. Beides steht schon hier.
#
# Aufruf:
#     python COMTUX_4.py              Fenster oeffnen
#     python COMTUX_4.py --selbsttest Alles bauen, pruefen, Ende
# ==============================================================================
"""COMTUX 4 — die Oberflaeche. Der Motor steht in comtux_kern.py."""
import json
import os
import re
import queue
import sys
import threading
import time

import numpy as np

def _venv_sicherstellen() -> None:
    """Startet sich selbst im venv neu, wenn customtkinter hier fehlt.

    Anlass (15.10.2026): der direkte Aufruf scheiterte zweimal
    hintereinander.

        $ ./COMTUX_4.py
        bash: ... Keine Berechtigung          <- Datei war nicht +x

    Und danach waere der naechste Fehler gleich gefolgt: der Shebang
    sagt "/usr/bin/env python3", und der System-Python hat kein
    customtkinter — das liegt im venv unter
    ../venv neben dem Projektordner.

    Zwei Fehlermeldungen hintereinander fuer ein "ich will das
    Programm starten" sind zwei zu viel. Darum sucht sich das Programm
    den richtigen Python jetzt selbst.

    Keine Endlosschleife: vor dem Neustart wird eine Umgebungsvariable
    gesetzt, und ist sie schon da, wird nicht noch einmal gestartet.

    NICHT ueber realpath vergleichen — das war der erste Versuch und
    ging schief. Der Python eines venv ist ein SYMLINK auf den
    Systempython:

        venv/bin/python  ->  /usr/bin/python3.14
        /usr/bin/python3 ->  /usr/bin/python3.14

    Ueber realpath sind beide dieselbe Datei, und das Programm hielt
    sich fuer schon richtig gestartet. Was ein venv ausmacht, ist nicht
    die Datei, sondern sys.prefix — und den sieht man erst nach dem
    Start.
    """
    # Nur beim direkten Start, NIE beim Import.
    #
    # Anlass (18.10.2026): tests/test_versionspflicht.py prueft die
    # Version ueber __import__("COMTUX_4"). Lief der Test in
    # einem Python ohne customtkinter, griff os.execve() weiter unten —
    # und ersetzte den TESTPROZESS durch einen laufenden COMTUX 4.0,
    # samt Web-Monitor auf Port 7080. Der Test gab dabei minutenlang
    # keine Zeile aus, es sah nur nach einem Haenger aus.
    #
    # Sechs Tests importieren diese Datei (test_versionspflicht,
    # test_sprachloop_4_0, test_einstellungen_4_0, test_systray_4_0,
    # test_assets_und_systemd, test_temperatur). Jeden einzeln zu
    # markieren waere sechs Mal dieselbe Sorgfalt — und beim siebten
    # waere es vergessen. Darum hier: wer importiert, bekommt ein
    # Modul, kein Programm.
    if __name__ != "__main__":
        return

    try:
        import customtkinter                                # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("COMTUX4_NEUSTART"):
        return                      # schon versucht, es half nicht

    hier = os.path.dirname(os.path.abspath(__file__))
    kandidaten = [
        os.path.join(os.path.dirname(hier), "venv", "bin", "python"),
        os.path.expanduser("~/scripts/tools/voice/venv/bin/python"),
    ]
    for python in kandidaten:
        if not os.path.exists(python):
            continue
        # Laufen wir schon IN diesem venv? sys.prefix zeigt dann auf
        # dessen Wurzel, nicht auf /usr.
        wurzel = os.path.dirname(os.path.dirname(python))
        if os.path.abspath(sys.prefix) == os.path.abspath(wurzel):
            continue
        umgebung = dict(os.environ, COMTUX4_NEUSTART="1")
        print(f"  Starte neu im venv: {python}", flush=True)
        os.execve(python, [python, os.path.abspath(__file__),
                           *sys.argv[1:]], umgebung)


_venv_sicherstellen()


def _version_aus_kopf() -> str:
    """Liest die Version aus dem eigenen Dateikopf.

    Sie steht damit nur noch an EINER Stelle. Vorher gab es sie zweimal
    — als Kommentar im Kopf und als Konstante im Code — und gitsave
    hebt beim Commit nur den Kopf. Am 15.10.2026 sofort passiert: Kopf
    4.0.5, Code 4.0.4. Die angezeigte Version war damit um genau einen
    Commit zu alt, und zwar dauerhaft, weil der Abstand bei jedem
    weiteren Commit gleich blieb.

    Ein Test dagegen haette nicht geholfen: er laeuft VOR gitsave und
    sieht beide Werte noch gleich.
    """
    try:
        import pathlib
        t = re.search(r"^#\s*VERSION\s*:\s*(\S+)",
                      pathlib.Path(__file__).read_text(encoding="utf-8"),
                      re.M)
        return t.group(1) if t else "0.0.0"
    except OSError:
        return "0.0.0"


VERSION = _version_aus_kopf()

# ──────────────────────────────────────────────────────────────────────
# 1. Vorpruefung
# ──────────────────────────────────────────────────────────────────────
#
# Lieber ein klarer Satz als ein Rueckverfolgungsbericht: wer das hier
# zum ersten Mal startet, soll in einer Zeile lesen, was fehlt und wie
# es dazukommt.

INSTALL_HINWEIS = """
CustomTkinter fehlt in diesem Python.

  Im venv von COMTUX (empfohlen, kein sudo, leicht rueckgaengig):
      ../venv/bin/python -m pip install customtkinter

  Systemweit ueber das AUR:
      paru -S python-customtkinter

Geprueft am 15.10.2026: customtkinter 6.0.0 laeuft im venv.
"""


def ctk_laden():
    """Laedt CustomTkinter. -> (modul, '') oder (None, meldung)."""
    try:
        import customtkinter as ctk
    except ImportError:
        return None, INSTALL_HINWEIS.strip()
    fehlt = [n for n in ("CTkTabview", "CTkFrame", "CTkButton", "CTkEntry",
                         "CTkTextbox", "CTkCheckBox", "CTkLabel")
             if not hasattr(ctk, n)]
    if fehlt:
        return None, (f"CustomTkinter {getattr(ctk, '__version__', '?')} "
                      f"kennt diese Widgets nicht: {', '.join(fehlt)}. "
                      f"Mindestens Fassung 5 wird gebraucht.")
    return ctk, ""


# ──────────────────────────────────────────────────────────────────────
# 1b. Entwicklerprotokoll
# ──────────────────────────────────────────────────────────────────────
#
# Ansage vom 15.10.2026: "COMTUX muss im Terminal saemtliche Aktionen,
# Audio-Pegel, Whisper-States und Thread-Meldungen live und farblich
# markiert ausgeben — kein stummes Hintergrund-Laufen waehrend der
# Entwicklung."
#
# Der Grund ist handfest und diese Woche mehrfach belegt: eine
# Oberflaeche zeigt immer nur den Zustand von JETZT. Was zu ihm gefuehrt
# hat, steht im Terminal. Am 14.10. war COMTUX einen halben Tag taub,
# und gefunden wurde es ueber zwei Zeilen Protokoll — "hw:4,0: No such
# file or directory" und "ENDE COMTUX 96 Sekunden nach START". Im
# Fenster stand davon nichts.
#
# Drei Regeln, damit das Protokoll auch brauchbar bleibt:
#
#   1. Jede Zeile nennt die Uhrzeit, den FADEN und die Art der Meldung.
#      Ohne den Faden ist bei fuenf gleichzeitigen Faeden nicht zu
#      sehen, wer gerade redet.
#   2. Gedruckt wird mit flush=True. Ohne das sammelt Python die
#      Ausgabe, und bei einem Absturz fehlen genau die letzten Zeilen —
#      also die interessanten.
#   3. Farben gehen NUR an ein echtes Terminal. In eine Datei
#      umgeleitet stuenden sonst Steuerzeichen statt Text.

R, G, Y, C, W, RST = ("\033[1;31m", "\033[1;32m", "\033[1;33m",
                      "\033[1;36m", "\033[1;37m", "\033[0m")
DIM = "\033[2m"

if not sys.stdout.isatty():
    R = G = Y = C = W = RST = DIM = ""

# Was wie eingefaerbt wird. Die Namen sind kurz, damit die Spalte
# schmal bleibt und der eigentliche Text vorn steht.
_ARTEN = {
    "START":   (G, "Programmstart, Aufbau, Beenden"),
    "GUI":     (C, "Fenster, Reiter, Knoepfe"),
    "FADEN":   (W, "Faden startet, laeuft, endet"),
    "BRUECKE": (DIM, "Nachrichten aus den Faeden"),
    "AUDIO":   (C, "Aufnahme, Pegel, Geraete"),
    "TUNER":   (G, "Tonhoehe, Saite, Cent"),
    "ANALYSE": (C, "SoX, aubio, Messwerte"),
    "WHISPER": (W, "Spracherkennung"),
    "WARNUNG": (Y, "etwas stimmt nicht, laeuft aber"),
    "FEHLER":  (R, "etwas ist schiefgegangen"),
    "PROZESSE": (C, "Hintergrund-Scan: welche Programme laufen"),
}

# Die Aufrufargumente EINMAL festhalten.
#
# Nicht aus Ordnungsliebe: sys.argv ist global und veraenderlich, und
# genau das ist am 15.10.2026 schiefgegangen. Der Faden, der die
# Befehlstabelle aus 3.9 holt, setzt waehrend des Imports
#
#     sys.argv = ["COMTUX_4", "--headless"]
#
# und stellt es im finally wieder her — der Import dauert aber 2,7
# Sekunden. main() liest unmittelbar danach nach "--loop" und sah in
# diesem Fenster die ERSETZTE Liste. Der Schalter wirkte nicht, und im
# Protokoll stand dazu nichts, weil gar nichts passierte.
#
# Mit einer Kopie ist die Frage erledigt: was beim Start uebergeben
# wurde, kann kein Faden mehr aendern.
ARGUMENTE = list(sys.argv[1:])

# Die Bruecken-Meldungen im Terminal: aus, ausser man will sie sehen.
# Siehe Bruecke._abholen() — sie wiederholen nur, was der Kern schon
# gedruckt hat, und ueberdecken dabei das Wesentliche.
#
# Zwei Wege, sie einzuschalten: --bruecke fuer diesen einen Start, und
# der Schalter im Reiter EINSTELLUNGEN fuer dauerhaft. Verlangt am
# 19.10.2026: "waere nett wenn der gesprochene Text, auch was er
# erkannt hat, weiterhin in der Konsole erscheint waehrend der
# Entwicklungszeit, oder dass man das einstellen kann" — fuer
# Bildschirmaufnahmen mit Kooha.
BRUECKE_PROTOKOLL = "--bruecke" in ARGUMENTE


def bruecke_protokoll_an() -> bool:
    """Sollen die Bruecken-Meldungen ins Terminal? NUR mit --bruecke.

    Hier stand bis zum 24.10.2026 zusaetzlich protokoll_ausfuehrlich
    aus config.json. Bei Heiko stand der Schalter auf true, und damit
    kamen die Brueckenmeldungen dauerhaft — in einem Lauf von zwoelf
    Minuten 1009 zugestellte Nachrichten, in denen das Erkannte
    unterging. Sein Satz dazu: "KEINE BRUECKE-Zeilen, keine
    Zeichen-Sammlungen, keine Wiederholungen von
    loop_pegel/loop_status."

    Die Entwicklerprotokolle sind damit genau das: fuer die
    Entwicklung, und einzuschalten fuer einen Lauf. Der Schalter
    protokoll_ausfuehrlich bleibt bestehen und bleibt im Reiter
    EINSTELLUNGEN — er steuert diese Zeilen nur nicht mehr.
    """
    return BRUECKE_PROTOKOLL

PROTOKOLL_AN = True          # mit --leise abschaltbar


def log(art: str, text: str, *, immer: bool = False) -> None:
    """Eine Zeile ins Entwicklerprotokoll. Aus jedem Faden aufrufbar.

    print() ist in CPython durch die GIL praktisch atomar fuer eine
    Zeile — darum braucht es hier keine Sperre. Das ist der Grund,
    warum die Faeden ins Terminal schreiben duerfen, aber niemals in
    ein Widget: Tk ist nicht threadsicher, die Standardausgabe schon.
    """
    if not (PROTOKOLL_AN or immer):
        return
    # Zeilenumbrueche zusammenfalten: eine Meldung ist EINE Zeile.
    # Sonst zerreisst z. B. das zweizeilige Datum aus der Kopfzeile die
    # Ausgabe, und die Spalten stimmen ab da nicht mehr.
    text = " ".join(str(text).split())
    farbe = _ARTEN.get(art, (W, ""))[0]
    faden = threading.current_thread().name
    if faden == "MainThread":
        faden = "haupt"
    faden = faden.replace("comtux-", "")
    print(f"{DIM}[{time.strftime('%H:%M:%S')}]{RST} "
          f"{farbe}{art:<8}{RST} {DIM}{faden:<9}{RST} {text}", flush=True)


def banner_zeigen(c39=None) -> None:
    """Das grosse ASCII-Logo und die Willkommenskiste — aus 3.9.

    Verlangt am 15.10.2026: "stelle den urspruenglichen Start-Ablauf
    und die Transparenz aus der v3.9.73-Serie vollstaendig wieder her".

    Nachgebaut wird nichts: print_banner() und willkommen_zeigen()
    stehen in comtux_kern.py und sind dort gewachsen — die
    Willkommenskiste misst sogar die Terminalbreite und waehlt zwischen
    zwei Fassungen. Zwei Kisten zu pflegen waere derselbe Fehler wie
    zwei Sprach-Loops.

    Ohne 3.9 (etwa wenn nur der Prototyp ausgeliefert wird) faellt es
    auf eine schlichte Zeile zurueck — ein fehlendes Logo ist kein
    Grund, nicht zu starten.
    """
    if c39 is None:
        print()
        print(f"{C}  COMTUX {VERSION}{RST} — Oberflaeche auf CustomTkinter")
        print(f"{DIM}  Heiko Schaefer (TUXPLAYER) · comtux.app · "
              f"GPL-3.0-or-later{RST}")
        print()
        return
    try:
        c39.print_banner(f"{VERSION} (Oberflaeche 4.0)")
        print(f"  {DIM}Protokoll: {c39.START_LOG}{RST}", flush=True)
    except Exception as e:
        log("WARNUNG", f"Banner: {e}")


def willkommen_zeigen(c39=None) -> None:
    """Die 'Hallo Welt!'-Kiste — ebenfalls aus 3.9."""
    if c39 is None:
        return
    try:
        c39.willkommen_zeigen(C)
    except Exception as e:
        log("WARNUNG", f"Willkommenskiste: {e}")


def log_kopf() -> None:
    """Was in dieser Fassung laeuft — Python, venv, Modulversionen."""
    import platform
    log("START", f"Python   {platform.python_version()}  "
                 f"({sys.executable})")
    log("START", f"venv     {sys.prefix}")
    try:
        import customtkinter as _c
        log("START", f"CustomTk {_c.__version__}")
    except ImportError:
        log("FEHLER", "CustomTkinter fehlt")
    for name, modul in (("Analyse", "comtux_analyse"),
                        ("Tuner", "comtux_tuner")):
        try:
            m = __import__(modul)
            log("START", f"{name:8} {m.VERSION}")
        except ImportError as e:
            log("WARNUNG", f"{name}: {e}")
    log("START", "Protokoll laeuft mit. Abschalten mit --leise.")


# ──────────────────────────────────────────────────────────────────────
# 2. Farben
# ──────────────────────────────────────────────────────────────────────
#
# Dieselben Werte wie in comtux_kern.py (TUX_*). Der TUXPLAYER-Standard
# gilt weiter: mindestens 11 pt, Grundschrift #e8e8e8, kein Grau auf
# Grau. CustomTkinter bringt ein eigenes Thema mit ("dark-blue"); die
# Farben darunter werden hier gesetzt, damit 4.0 nicht anders aussieht
# als 3.9 — ein Umbau der Technik soll kein Umbau des Aussehens sein.
# Oberflaechenfarben (die Terminalfarben stehen oben bei log()).
TUX_BG        = "#0a0a0a"
TUX_BG_TAB    = "#111111"
TUX_FELD      = "#1a1a1a"
TUX_TEXT      = "#e8e8e8"
TUX_TEXT_DIM  = "#c8c8c8"
TUX_CYAN      = "#00ffcc"
TUX_CYAN_TIEF = "#16343a"
TUX_GRUEN     = "#00ff00"
TUX_ORANGE    = "#ff9900"
TUX_ROT       = "#ff5555"
TUX_SCHWARZ   = "#000000"

# Kurze Beschriftungen: bei 680 Pixeln Breite teilen sich sechs Reiter
# den Platz, das sind rund 110 Pixel je Kopf. "EINSTELLUNGEN" allein
# braucht mehr. Die Zeichen davor bleiben — sie tragen die Bedeutung
# auch dann, wenn das Wort kurz ist.
# Auswahl fuer die Leerlauf-Abschaltung. Die Werte gehen als Sekunden
# nach config.json ("leerlauf_ende_s"); 0 schaltet sie ab.
#
# Die Reihenfolge ist Absicht: "Nie" steht ganz vorn, weil das die
# sicherste Wahl ist. Wer COMTUX zum ersten Mal einrichtet, soll nicht
# aus Versehen ein Programm bekommen, das nach einer Minute weg ist —
# genau das ist am 14.10.2026 passiert und sah aus wie ein Absturz.
LEERLAUF_WAHL = {
    "Nie (immer an)":  0,
    "nach 1 Minute":   60,
    "nach 5 Minuten":  300,
    "nach 15 Minuten": 900,
    "nach 30 Minuten": 1800,
    "nach 1 Stunde":   3600,
}


# Und wie lange COMTUX auf eine Antwort wartet, NACHDEM er wegen
# Leerlauf nachgefragt hat ("leerlauf_frage_s").
#
# Ansage vom 16.10.2026: "nach einer Minute vorher abfragen, falls man
# versehentlich mal abgelegt ist, und wenn innerhalb der Minute keine
# Antwort kommt, dann abschalten." Vorher schaltete COMTUX ohne
# Vorwarnung ab — an diesem Abend dreimal mitten im Sprachtest.
LEERLAUF_FRAGE_WAHL = {
    "Ohne Rueckfrage sofort":  0,
    "Fragen, 30 Sekunden":    30,
    "Fragen, 1 Minute":       60,
    "Fragen, 2 Minuten":     120,
}


def leerlauf_frage_text(sekunden) -> str:
    """Sekunden -> der passende Eintrag im Aufklappmenue."""
    try:
        s = int(sekunden if sekunden is not None else 60)
    except (TypeError, ValueError):
        s = 60
    for text, wert in LEERLAUF_FRAGE_WAHL.items():
        if wert == s:
            return text
    return f"Fragen, {s} Sekunden"


def leerlauf_text(sekunden) -> str:
    """Sekunden -> der passende Eintrag im Aufklappmenue."""
    try:
        s = int(sekunden or 0)
    except (TypeError, ValueError):
        s = 0
    for text, wert in LEERLAUF_WAHL.items():
        if wert == s:
            return text
    # Ein Wert, der nicht in der Liste steht (von Hand eingetragen),
    # darf nicht stillschweigend auf etwas anderes springen.
    return f"nach {s // 60} Minuten" if s else "Nie (immer an)"


REITER = ["● HOEREN", "☰ BEFEHLE", "⚙ EINSTELLUNGEN",
          "▣ DATENSCHUTZ", "⟳ WARTUNG", "♪ MUSIK"]


# ──────────────────────────────────────────────────────────────────────
# 3. Die Threadbruecke
# ──────────────────────────────────────────────────────────────────────

class Bruecke:
    """Der einzige erlaubte Weg aus einem Faden in die Oberflaeche.

    Ein Faden ruft melden(). Das legt eine Nachricht in eine Queue und
    kehrt sofort zurueck — es fasst kein Widget an und wartet auf
    nichts. Die Oberflaeche holt die Nachrichten in ihrem eigenen Takt
    ueber after() ab, also im Hauptfaden, wo Tk sie verarbeiten darf.

    Warum nicht einfach after() aus dem Faden heraus? Weil auch das ein
    Tk-Aufruf ist. In CPython geht es meistens gut, aber "meistens" ist
    bei einem Programm, das stundenlang laeuft, keine Eigenschaft,
    sondern ein Zufall.

    TAKT_MS: wie oft nachgesehen wird. 50 ms sind fuer das Auge sofort
    und kosten nichts Messbares. Kuerzer bringt nichts, laenger laesst
    Protokollzeilen ruckeln.
    """

    TAKT_MS = 50

    def __init__(self):
        self.post = queue.Queue()
        self._lauf = False
        self._zugestellt = 0

    def melden(self, was, *werte):
        """Aus JEDEM Faden sicher aufrufbar."""
        self.post.put((was, werte))

    def starten(self, fenster, empfang):
        """Beginnt das Abholen. `empfang(was, werte)` laeuft im Hauptfaden."""
        self._lauf = True

        def _abholen():
            if not self._lauf:
                return
            # Alles nehmen, was gerade da ist — aber in Schritten, damit
            # ein Faden, der viel schreibt, die Oberflaeche nicht
            # festhaelt.
            for _ in range(200):
                try:
                    was, werte = self.post.get_nowait()
                except queue.Empty:
                    break
                self._zugestellt += 1
                # Standardmaessig still. Jede Bruecken-Meldung ist eine
                # Doppelung dessen, was der Kern schon gedruckt hat —
                # "Erkannt: ...", "Ausgabe: ...", "[Sprache de ...]".
                # Dazu kommt "loop_status Warte auf Hotword..." alle 15
                # Sekunden und "Verarbeite.../Hoere zu..." bei jeder
                # Aufnahme. Am 19.10.2026 gemeldet, zu Recht: "was soll
                # das mit der Bruecke, ich konnte vorher alles sehen was
                # COMTUX erkannt hatte." Man konnte es nicht mehr: das
                # Erkannte stand zwischen hunderten Zustandszeilen.
                #
                # Fuer die Fehlersuche gibt es sie weiter — mit
                # --bruecke. "uhr" bleibt auch dann aus, die tickt jede
                # Sekunde und sagt nichts.
                if was != "uhr" and bruecke_protokoll_an():
                    log("BRUECKE", f"{was}" + (
                        f"  {werte[0]}" if werte and isinstance(werte[0], str)
                        else f"  ({len(werte)} Werte)" if werte else ""))
                try:
                    empfang(was, werte)
                except Exception as e:      # eine kaputte Nachricht darf
                    print(f"  Bruecke: {e}", flush=True)   # nicht alles
            try:                                           # anhalten
                fenster.after(self.TAKT_MS, _abholen)
            except Exception:
                self._lauf = False

        fenster.after(self.TAKT_MS, _abholen)

    def anhalten(self):
        self._lauf = False

    @property
    def zugestellt(self):
        return self._zugestellt


# ──────────────────────────────────────────────────────────────────────
# 4. Das Fenster
# ──────────────────────────────────────────────────────────────────────

def fenster_bauen(ctk, sichtbar=True):
    """Baut das Hauptfenster. -> (fenster, teile-als-dict)."""
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("dark-blue")

    fenster = ctk.CTk()
    fenster.title(f"COMTUX v{VERSION} | comtux.app")
    # Schlanker, nicht kleiner: 680 statt 900 Pixel breit, dafuer
    # hoeher. Gewuenscht am 15.10.2026 ("kompakter Messenger-Stil").
    #
    # 680 ist kein Zufall: darunter passen "ALSA: papalook AF 925
    # (hw:p925,0)" und die Reiterbeschriftungen nicht mehr nebeneinander,
    # ohne dass abgeschnitten wird. Die Mindestgroesse haelt das fest —
    # ein Fenster, das man kleiner ziehen kann, als sein Inhalt
    # braucht, erzeugt nur abgeschnittene Texte.
    fenster.geometry("680x820")
    fenster.minsize(640, 560)
    fenster.configure(fg_color=TUX_BG)
    if not sichtbar:
        # Fuer den Selbsttest: alles bauen, aber nichts auf den
        # Bildschirm werfen. Sonst blitzt mitten in der Arbeit ein
        # Fenster auf.
        fenster.withdraw()

    teile = {"bruecke": Bruecke(), "fenster": fenster}

    # Das Fenstersymbol — das, was in der Fensterleiste und beim
    # Umschalten mit Alt-Tab erscheint. Ohne das zeigt die
    # Arbeitsumgebung ein leeres Blatt oder das Python-Symbol, und
    # COMTUX sieht aus wie ein fremdes Skript.
    _logo = logo_pfad()
    if _logo:
        try:
            import tkinter as _tk
            fenster._comtux_symbol = _tk.PhotoImage(file=_logo)
            fenster.iconphoto(True, fenster._comtux_symbol)
            log("GUI", f"Fenstersymbol gesetzt: {os.path.basename(_logo)}")
        except Exception as e:
            log("WARNUNG", f"Fenstersymbol nicht moeglich: {e}")
    else:
        log("WARNUNG", "Kein Logo gefunden — weder in assets/ noch im "
                       "Zwischenspeicher")

    # ── Kopfzeile ────────────────────────────────────────────────────
    # Dieselben fuenf Felder wie in 3.9 (KOPF_X_*). Die Masse stehen
    # dort noch in Pixeln, weil ein Inkscape-Bild darunterliegt; hier
    # genuegt die Aufteilung — der Prototyp soll zeigen, dass es passt,
    # nicht das Bild ersetzen.
    kopf = ctk.CTkFrame(fenster, fg_color=TUX_BG_TAB, corner_radius=10)
    kopf.pack(fill="x", padx=8, pady=(8, 4))

    # Anordnung, verlangt am 15.10.2026:
    #
    #     SPRACHE   |   [Logo] COMTUX   |   MIKROFON
    #       links         Mitte             rechts
    #
    # CPU, Datum und Uhrzeit stehen in der Fusszeile.
    #
    # Die Mitte traegt Gewicht 0, die Seiten Gewicht 1. Damit bleibt
    # der Block in der Mitte wirklich mittig — bei Gewicht 1 fuer alle
    # drei bekaeme jede Spalte ein Drittel, und der Logoblock saesse
    # mittig in SEINEM Drittel, nicht im Fenster. Der Unterschied faellt
    # auf, sobald der Mikrofonname laenger wird.
    kopf.grid_columnconfigure(0, weight=1, uniform="kopf")
    kopf.grid_columnconfigure(1, weight=0)
    kopf.grid_columnconfigure(2, weight=1, uniform="kopf")

    # ── links: Sprache ───────────────────────────────────────────────
    links = ctk.CTkFrame(kopf, fg_color="transparent")
    links.grid(row=0, column=0, sticky="w", padx=(12, 6), pady=8)
    ctk.CTkLabel(links, text="SPRACHE", text_color=TUX_TEXT_DIM,
                 font=("", 12), anchor="w").pack(anchor="w")
    teile["kopf_sprache"] = ctk.CTkLabel(
        links, text="DE", text_color=TUX_TEXT, font=("", 15, "bold"),
        anchor="w")
    teile["kopf_sprache"].pack(anchor="w")

    # ── Mitte: Logo und Name ─────────────────────────────────────────
    mitte = ctk.CTkFrame(kopf, fg_color="transparent")
    mitte.grid(row=0, column=1, pady=6)
    logo_bild = None
    for pfad in LOGO_PFADE:
        if not os.path.exists(pfad):
            continue
        try:
            from PIL import Image
            roh = Image.open(pfad).convert("RGBA")
            # Auf 34 Pixel Hoehe bringen, Seitenverhaeltnis behalten.
            # CTkImage statt PhotoImage: nur das skaliert bei einer
            # hohen Bildschirmaufloesung mit, sonst steht das Logo
            # briefmarkengross neben grosser Schrift.
            breit = max(1, int(roh.width * 34 / roh.height))
            logo_bild = ctk.CTkImage(light_image=roh, dark_image=roh,
                                     size=(breit, 34))
            log("GUI", f"Logo geladen: {os.path.basename(pfad)} "
                       f"({roh.width}x{roh.height})")
            break
        except Exception as e:
            log("WARNUNG", f"Logo {os.path.basename(pfad)}: {e}")
    if logo_bild is not None:
        ctk.CTkLabel(mitte, image=logo_bild, text="").pack(side="left",
                                                           padx=(0, 8))
    teile["kopf_logo"] = logo_bild
    namensblock = ctk.CTkFrame(mitte, fg_color="transparent")
    namensblock.pack(side="left")
    ctk.CTkLabel(namensblock, text="COMTUX", text_color=TUX_CYAN,
                 font=("", 19, "bold")).pack()
    teile["kopf_comtux"] = ctk.CTkLabel(
        namensblock, text=f"v{VERSION}", text_color=TUX_TEXT_DIM,
        font=("", 12))
    teile["kopf_comtux"].pack()

    # ── rechts: Mikrofon ─────────────────────────────────────────────
    rechts = ctk.CTkFrame(kopf, fg_color="transparent")
    rechts.grid(row=0, column=2, sticky="e", padx=(6, 12), pady=8)
    ctk.CTkLabel(rechts, text="MIKROFON", text_color=TUX_TEXT_DIM,
                 font=("", 12), anchor="e").pack(anchor="e")
    teile["kopf_mikrofon"] = ctk.CTkLabel(
        rechts, text="papalook AF 925", text_color=TUX_TEXT,
        font=("", 14, "bold"), anchor="e")
    teile["kopf_mikrofon"].pack(anchor="e")

    # ── Zustandszeile ────────────────────────────────────────────────
    teile["status"] = ctk.CTkLabel(
        fenster, text="●  Warte auf Hotword ...",
        text_color=TUX_ORANGE, font=("", 14, "bold"), anchor="w")
    teile["status"].pack(fill="x", padx=16, pady=(2, 4))

    # ── Die fuenf Reiter ─────────────────────────────────────────────
    #
    # CTkTabview statt ttk.Notebook. Der Unterschied, der zaehlt: die
    # Reiterkoepfe sind hier normale Schaltflaechen, also abgerundet und
    # einfaerbbar — in ttk ging das nur ueber Themenschichten, und auch
    # dann nicht zuverlaessig auf jedem System.
    # Die Reiter bleiben in EINER Zeile. CTkTabview legt seine Koepfe
    # in ein CTkSegmentedButton, und das bricht nicht von selbst um —
    # es staucht. Damit dabei nichts unleserlich wird, ist die Schrift
    # hier kleiner gesetzt und die Beschriftungen sind kurz (siehe
    # REITER). Bei 680 Pixeln bleiben so rund 108 Pixel je Kopf.
    tabs = ctk.CTkTabview(fenster, fg_color=TUX_BG_TAB,
                          segmented_button_fg_color=TUX_FELD,
                          segmented_button_selected_color=TUX_CYAN_TIEF,
                          segmented_button_selected_hover_color=TUX_CYAN_TIEF,
                          segmented_button_unselected_color=TUX_FELD,
                          text_color=TUX_TEXT, corner_radius=10)
    try:
        tabs._segmented_button.configure(font=("", 13, "bold"))
    except Exception:
        pass
    tabs.pack(fill="both", expand=True, padx=8, pady=4)
    for name in REITER:
        tabs.add(name)
    teile["tabs"] = tabs

    _reiter_erkennung(ctk, tabs.tab(REITER[0]), teile)
    _reiter_befehle(ctk, tabs.tab(REITER[1]), teile)
    # Der Einstellungen-Reiter laeuft ueber den Fensterrand hinaus und
    # hatte keinen Bildlauf: Mikrofon, Sprache, Hotword, Begruessung,
    # Abschaltung, Sprechtempo, Protokoll, Speichern-Knopf. Am
    # 19.10.2026 gemeldet: "die Fenster bei den Einstellungen sprengen
    # den gesamten Eindruck und haben keinen Bildlauf zum Scrollen."
    # Darum ein scrollbarer Rahmen dazwischen — die Reiterhoehe bleibt,
    # der Inhalt darf laenger sein.
    _e_rahmen = ctk.CTkScrollableFrame(
        tabs.tab(REITER[2]), fg_color="transparent",
        scrollbar_button_color=TUX_CYAN_TIEF,
        scrollbar_button_hover_color=TUX_CYAN)
    _e_rahmen.pack(fill="both", expand=True, padx=0, pady=0)
    _reiter_einstellungen(ctk, _e_rahmen, teile)
    _reiter_datenschutz(ctk, tabs.tab(REITER[3]), teile)
    _reiter_wartung(ctk, tabs.tab(REITER[4]), teile)
    _reiter_musik(ctk, tabs.tab(REITER[5]), teile)

    # ── Fusszeile ────────────────────────────────────────────────────
    #
    # Hierher sind CPU, Datum und Uhrzeit gewandert (15.10.2026). Eine
    # Zeile, drei Werte, links nach rechts — kein Stapeln, auch nicht
    # bei 640 Pixeln: die Werte selbst sind kurz ("54 °C",
    # "15.10.2026  07:51:23"), und der Hinweis rechts darf schrumpfen.
    fuss = ctk.CTkFrame(fenster, fg_color=TUX_BG_TAB, corner_radius=10)
    fuss.pack(fill="x", padx=8, pady=(2, 6))

    # Anordnung, verlangt am 15.10.2026:
    #
    #     CPU 40 °C  |  (c) Heiko Schaefer @ comtux.app  |  15.10.2026 09:02
    #        links              Mitte                         rechts
    #
    # Die Mitte traegt das Gewicht, nicht die Seiten: so bleibt der
    # Hinweis wirklich mittig, auch wenn die Temperatur zweistellig
    # und die Uhrzeit mit Sekunden laeuft. Haetten alle drei Gewicht,
    # saesse er mittig in SEINEM Drittel — und das waende bei
    # unterschiedlich breiten Seiten sichtbar daneben.
    fuss.grid_columnconfigure(0, weight=0)
    fuss.grid_columnconfigure(1, weight=1)
    fuss.grid_columnconfigure(2, weight=0)

    teile["fuss_cpu"] = ctk.CTkLabel(
        fuss, text="CPU  — °C", text_color=TUX_TEXT_DIM,
        font=("", 13), anchor="w")
    teile["fuss_cpu"].grid(row=0, column=0, sticky="w", padx=(12, 10),
                           pady=5)

    teile["fuss_copyright"] = ctk.CTkLabel(
        fuss, text="(c) Heiko Schaefer @ comtux.app",
        text_color=TUX_CYAN, font=("", 13, "bold"))
    teile["fuss_copyright"].grid(row=0, column=1, pady=5)

    teile["fuss_datum"] = ctk.CTkLabel(
        fuss, text=time.strftime("%d.%m.%Y  %H:%M:%S"),
        text_color=TUX_TEXT, font=("", 13, "bold"), anchor="e")
    teile["fuss_datum"].grid(row=0, column=2, sticky="e", padx=(10, 12),
                             pady=5)
    return fenster, teile


def _ueberschrift(ctk, eltern, text):
    ctk.CTkLabel(eltern, text=text, text_color=TUX_CYAN,
                 font=("", 14, "bold"), anchor="w"
                 ).pack(fill="x", padx=14, pady=(12, 6))


def _protokollfeld(ctk, eltern):
    feld = ctk.CTkTextbox(eltern, fg_color=TUX_FELD, text_color=TUX_TEXT,
                          font=("", 14), corner_radius=8, wrap="word")
    feld.pack(fill="both", expand=True, padx=14, pady=(4, 12))
    return feld



def _monitor_oeffnen() -> None:
    """Oeffnet den Web-Monitor im Browser."""
    import subprocess
    try:
        subprocess.Popen(["xdg-open", "http://localhost:7080"],
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        log("GUI", "Web-Monitor im Browser geoeffnet")
    except Exception as e:
        log("WARNUNG", f"Browser nicht gestartet: {e}")


def _whisrs_leiste(ctk, eltern, teile):
    """Die Zeile mit der Ueberschrift ERKANNT und rechts whisrs (PROTOTYP).

    WAS: links die gewohnte Ueberschrift, rechts Punkt, Fassung, Backend
    und ein Knopf fuer die Aufnahme.
    WIE: die rechte Haelfte bleibt leer und unsichtbar, solange der
    Dienst nicht antwortet. Gefragt wird in einem eigenen Faden — der
    Socket darf bis zu zwei Sekunden brauchen, und so lange darf das
    Fenster nicht stehen. Das Ergebnis kommt ueber after() zurueck in
    den Fensterfaden, wie alles andere auch.
    WARUM: COMTUX haengt nicht von whisrs ab. Fehlt das Modul oder der
    Dienst, sieht man an dieser Stelle schlicht nichts, und der Reiter
    ist derselbe wie vorher.
    """
    zeile = ctk.CTkFrame(eltern, fg_color="transparent")
    zeile.pack(fill="x", padx=14, pady=(12, 6))
    ctk.CTkLabel(zeile, text="ERKANNT", text_color=TUX_CYAN,
                 font=("", 14, "bold"), anchor="w").pack(side="left")

    try:
        import comtux_whisrs as whisrs
    except Exception:
        return                                  # kein Modul, keine Anzeige

    rechts = ctk.CTkFrame(zeile, fg_color="transparent")
    knopf = ctk.CTkButton(
        rechts, text="●  AUFNAHME", width=140, height=26, corner_radius=8,
        font=("", 12, "bold"), fg_color=TUX_CYAN_TIEF,
        hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _whisrs_umschalten(teile))
    marke = ctk.CTkLabel(rechts, text="", text_color=TUX_TEXT_DIM,
                         font=("", 12), anchor="e")
    marke.pack(side="left", padx=(0, 10))
    knopf.pack(side="left")

    teile["whisrs_modul"] = whisrs
    teile["whisrs_zeile"] = rechts
    teile["whisrs_marke"] = marke
    teile["whisrs_knopf"] = knopf
    teile["whisrs_sichtbar"] = False
    _whisrs_nachfragen(teile, eltern)


def _whisrs_anzeigen(teile, stand):
    """Traegt den Stand ins Fenster. Laeuft im Fensterfaden."""
    rechts = teile.get("whisrs_zeile")
    if rechts is None:
        return
    if not stand.get("da"):
        if teile.get("whisrs_sichtbar"):
            rechts.pack_forget()
            teile["whisrs_sichtbar"] = False
        return
    if not teile.get("whisrs_sichtbar"):
        rechts.pack(side="right")
        teile["whisrs_sichtbar"] = True

    nimmt = stand.get("zustand") == "recording"
    angaben = [a for a in ("v" + stand["version"] if stand.get("version") else "",
                           stand.get("backend") or "") if a]
    teile["whisrs_marke"].configure(
        text=("●  nimmt auf" if nimmt else "○  bereit")
             + ("   ·   " + "  ·  ".join(angaben) if angaben else ""),
        text_color=TUX_ROT if nimmt else TUX_GRUEN)
    teile["whisrs_knopf"].configure(
        text="■  STOPP" if nimmt else "●  AUFNAHME",
        fg_color=TUX_FELD if nimmt else TUX_CYAN_TIEF,
        text_color=TUX_ROT if nimmt else TUX_TEXT)


def _whisrs_nachfragen(teile, fenster, takt_ms: int = 5000):
    """Fragt den Dienst in einem eigenen Faden und traegt das Ergebnis nach."""
    whisrs = teile.get("whisrs_modul")
    if whisrs is None:
        return

    def holen():
        try:
            stand = whisrs.zustand()
        except Exception:                       # darf das Fenster nie reissen
            stand = {"da": False}
        try:
            fenster.after(0, lambda: _whisrs_anzeigen(teile, stand))
        except Exception:
            pass                                # Fenster schon zu

    threading.Thread(target=holen, name="comtux-whisrs", daemon=True).start()
    try:
        fenster.after(takt_ms, lambda: _whisrs_nachfragen(teile, fenster, takt_ms))
    except Exception:
        pass


def _whisrs_umschalten(teile):
    """Aufnahme an/aus. Laeuft ebenfalls im eigenen Faden."""
    whisrs = teile.get("whisrs_modul")
    if whisrs is None:
        return
    knopf = teile.get("whisrs_knopf")
    if knopf is not None:
        knopf.configure(state="disabled")

    def schalten():
        ok, auskunft = whisrs.umschalten()
        if not ok:
            log("WARNUNG", f"whisrs: {auskunft}")
        try:
            fenster = knopf.winfo_toplevel()
            fenster.after(0, lambda: knopf.configure(state="normal"))
            fenster.after(200, lambda: _whisrs_nachfragen(teile, fenster, 0))
        except Exception:
            pass

    threading.Thread(target=schalten, name="comtux-whisrs-schalt",
                     daemon=True).start()


def _reiter_erkennung(ctk, eltern, teile):
    """Ein Feld, nicht zwei.

    Hier standen bis zum 19.10.2026 "ERKANNTER TEXT" und darunter
    "VERLAUF" — und beide zeigten dasselbe: einmal den blanken Satz,
    einmal denselben Satz mit Zeichen davor. Gemeldet: "keine doppelte
    Fenster, Verlauf und Spracheingabe ist doch dasselbe, warum muss
    man das im Programm anzeigen."

    Geblieben ist das Feld MIT den Zeichen, denn es sagt mehr: ↺ gehoert
    hat COMTUX es, ✎ als Befehl verstanden, ♪ an die Musik gegeben,
    ? nicht sicher. Der blanke Satz steckt darin.
    """
    _whisrs_leiste(ctk, eltern, teile)
    teile["verlauf"] = _protokollfeld(ctk, eltern)
    teile["verlauf"].insert("end", "Noch nichts erkannt.\n")
    # Dasselbe Widget unter beiden Namen: audio_loop() meldet ueber
    # set_recognized() UND add_log(), und beides soll hier landen —
    # ohne dass der Satz zweimal dasteht (siehe empfang_bauen).
    teile["erkannt"] = teile["verlauf"]

    # ── Die Erkennung an- und abschalten ─────────────────────────────
    #
    # Nicht beim Start von selbst: der Loop laedt Whisper (einige
    # Sekunden) und belegt danach das Mikrofon. Wer den Prototyp nur
    # ansehen will, soll das koennen, ohne dass ihm das Geraet
    # weggenommen wird — und waehrend COMTUX 3.9 laeuft, geht es
    # ohnehin nicht, weil beide dasselbe Mikrofon wollen.
    loopzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    loopzeile.pack(fill="x", padx=14, pady=(0, 4))
    teile["l_knopf"] = ctk.CTkButton(
        loopzeile, text="▶  Erkennung starten", corner_radius=10,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _loop_umschalten(teile))
    teile["l_knopf"].pack(side="left")
    ctk.CTkLabel(loopzeile,
                 text="SoX/PipeWire · faster-whisper · Ollama · Piper "
                      "— der Loop aus 3.9",
                 text_color=TUX_TEXT_DIM, font=("", 12), anchor="w"
                 ).pack(side="left", padx=10)

    # ── Pegelampel ───────────────────────────────────────────────────
    #
    # Die ausfuehrliche Messung (Spitze, Effektivwert, Tonhoehe, Note,
    # Schwankung) ist am 15.10.2026 in den Wartungsreiter gewandert.
    # Hier steht nur noch die eine Frage, die man beim Sprechen hat:
    # kommt mein Ton sauber an?
    #
    # Drei Zustaende, wie bestellt:
    #     gruen   in Ordnung
    #     gelb    zu laut (dicht an der Grenze)
    #     rot     uebersteuert
    #
    # Dazu ein vierter, der sich nicht vermeiden laesst: kommt GAR
    # nichts an, ist das kein Pegelproblem, sondern ein Fehler — und
    # Fehler sind rot. Der Text daneben sagt, welches Rot gemeint ist.
    pegelzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    pegelzeile.pack(fill="x", padx=14, pady=(2, 6))

    teile["p_ampel"] = ctk.CTkLabel(
        pegelzeile, text="○", text_color=TUX_TEXT_DIM,
        font=("", 20, "bold"), width=24)
    teile["p_ampel"].pack(side="left")

    # Der Balken: eine schlichte Leinwand, 10 Pixel hoch. Mehr braucht
    # es nicht, und ein Fortschrittsbalken von CustomTkinter koennte
    # die Farbe nicht je nach Pegel wechseln.
    import tkinter as tk
    teile["p_balken"] = tk.Canvas(pegelzeile, height=12, bg=TUX_FELD,
                                  highlightthickness=0, bd=0)
    teile["p_balken"].pack(side="left", fill="x", expand=True, padx=10)

    teile["p_text"] = ctk.CTkLabel(
        pegelzeile, text="kein Signal", text_color=TUX_TEXT_DIM,
        font=("", 13), anchor="e", width=150)
    teile["p_text"].pack(side="right")

    # Was gerade offen ist — gefuellt vom Hintergrund-Scan (prozess_scan_
    # faden), nur Anzeige, keine Ansage. VORLAEUFIG - Wortlaut entscheidet
    # der Nutzer (Beschriftung "OFFEN" und Platzhalter "—").
    # --- Hauptauftrag 4 (11.11.2026): was COMTUX hoert, wie es entscheidet,
    # was zu tun ist. Texte VORLAEUFIG — Wortlaut entscheidet Heiko.
    # GEHOERT: die Lauschphase und Unsicheres, bisher vom Fenster verworfen
    # ("loop_erkannt" -> pass). ERKANNT bleibt den Befehlen vorbehalten.
    gehoertzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    gehoertzeile.pack(fill="x", padx=14, pady=(0, 2))
    ctk.CTkLabel(gehoertzeile, text="GEHOERT", text_color=TUX_TEXT_DIM,
                 font=("", 12, "bold")).pack(side="left")
    teile["gehoert"] = ctk.CTkLabel(gehoertzeile, text="—",
                                    text_color=TUX_TEXT_DIM, font=("", 13),
                                    anchor="w", justify="left")
    teile["gehoert"].pack(side="left", fill="x", expand=True, padx=10)
    # ERKENNUNG: Betriebsart, Quelle, Rauschen, Schwelle, Konfidenz — aus
    # comtux_kern.erkennung_status(), im Sekundentakt (erkennung_faden).
    erkzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    erkzeile.pack(fill="x", padx=14, pady=(0, 2))
    ctk.CTkLabel(erkzeile, text="ERKENNUNG", text_color=TUX_TEXT_DIM,
                 font=("", 12, "bold")).pack(side="left")
    teile["erk_text"] = ctk.CTkLabel(erkzeile, text="—", text_color=TUX_TEXT,
                                     font=("", 13), anchor="w", justify="left",
                                     wraplength=560)          # Heikos Bild 12.11.: abgeschnitten
    teile["erk_text"].pack(side="left", fill="x", expand=True, padx=10)
    # QUALITAET (Hauptauftrag 6, 12.11.2026): Mikrofon, Sprache, Rauschen,
    # Abstand in dB — Wortlaut gleich mit Tux Mic Studio. VORLAEUFIG.
    qualzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    qualzeile.pack(fill="x", padx=14, pady=(0, 2))
    ctk.CTkLabel(qualzeile, text="QUALITAET", text_color=TUX_TEXT_DIM,
                 font=("", 12, "bold")).pack(side="left")
    teile["erk_qual"] = ctk.CTkLabel(qualzeile, text="—", text_color=TUX_TEXT,
                                     font=("", 13), anchor="w", justify="left")
    teile["erk_qual"].pack(side="left", fill="x", expand=True, padx=10)
    # REGLER: Betriebsart und Empfindlichkeit, wirken sofort und bleiben
    # in config.json (ueber comtux_kern, derselbe Weg wie im Web-Monitor).
    reglerzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    reglerzeile.pack(fill="x", padx=14, pady=(0, 2))
    ctk.CTkLabel(reglerzeile, text="BETRIEBSART", text_color=TUX_TEXT_DIM,
                 font=("", 12, "bold")).pack(side="left")
    teile["erk_art"] = ctk.CTkOptionMenu(
        reglerzeile, values=["automatik", "systemstandard", "fest"],
        fg_color=TUX_CYAN_TIEF, button_color=TUX_CYAN_TIEF,
        button_hover_color=TUX_CYAN, text_color=TUX_TEXT, corner_radius=8,
        width=150, command=lambda wahl: _einstellung_speichern(
            teile, "betriebsart", wahl))
    teile["erk_art"].pack(side="left", padx=10)
    ctk.CTkLabel(reglerzeile, text="EMPFINDLICHKEIT", text_color=TUX_TEXT_DIM,
                 font=("", 12, "bold")).pack(side="left", padx=(10, 0))
    teile["erk_regler"] = ctk.CTkSlider(
        reglerzeile, from_=1, to=10, number_of_steps=9, width=160,
        fg_color=TUX_FELD, progress_color=TUX_CYAN_TIEF, button_color=TUX_CYAN,
        command=lambda v: teile["erk_regler_wert"].configure(text=str(int(round(v)))))
    teile["erk_regler"].set(5)
    teile["erk_regler"].pack(side="left", padx=10)
    teile["erk_regler"].bind("<ButtonRelease-1>",
                             lambda _e: _empfindlichkeit_speichern(teile))
    teile["erk_regler_wert"] = ctk.CTkLabel(reglerzeile, text="5",
                                            text_color=TUX_TEXT, font=("", 13, "bold"),
                                            width=24)
    teile["erk_regler_wert"].pack(side="left")
    teile["erk_kalib"] = ctk.CTkButton(
        reglerzeile, text="Kalibrieren", corner_radius=8, width=110,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _erkennung_aktion(teile, "kalibrieren"))
    teile["erk_kalib"].pack(side="left", padx=(10, 4))
    ctk.CTkButton(
        reglerzeile, text="Zuruecksetzen", corner_radius=8, width=120,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _erkennung_aktion(teile, "zuruecksetzen")).pack(side="left")
    # AUDIOHILFE: Befund und naechster Schritt; Eingriff (Ebene C) nur nach
    # Rueckfrage, mit Ruecknahme.
    hilfezeile = ctk.CTkFrame(eltern, fg_color="transparent")
    hilfezeile.pack(fill="x", padx=14, pady=(0, 6))
    ctk.CTkLabel(hilfezeile, text="AUDIOHILFE", text_color=TUX_TEXT_DIM,
                 font=("", 12, "bold")).pack(side="left")
    teile["hilfe_text"] = ctk.CTkLabel(hilfezeile, text="Kein Befund.",
                                       text_color=TUX_TEXT_DIM, font=("", 13),
                                       anchor="w", justify="left", wraplength=560)
    teile["hilfe_text"].pack(side="left", fill="x", expand=True, padx=10)
    teile["hilfe_aktion"] = ("", "")
    teile["hilfe_knopf"] = ctk.CTkButton(
        hilfezeile, text="Ausfuehren", corner_radius=8, width=100, state="disabled",
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _hilfe_ausfuehren(teile))
    teile["hilfe_knopf"].pack(side="right")
    ctk.CTkButton(
        hilfezeile, text="Ruecknahme", corner_radius=8, width=100,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _erkennung_aktion(teile, "ruecknahme")).pack(side="right", padx=(0, 6))

    offenzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    offenzeile.pack(fill="x", padx=14, pady=(0, 6))
    ctk.CTkLabel(offenzeile, text="OFFEN", text_color=TUX_TEXT_DIM,
                 font=("", 12, "bold")).pack(side="left")
    teile["offen"] = ctk.CTkLabel(offenzeile, text="—", text_color=TUX_TEXT,
                                  font=("", 13), anchor="w", justify="left")
    teile["offen"].pack(side="left", fill="x", expand=True, padx=10)

    # "VERLAUF" stand hier als zweites Feld und zeigte dasselbe wie
    # oben. Entfallen am 19.10.2026 — siehe _reiter_erkennung().


# Die Grenzen der Pegelampel. Gemessen in dieser Woche am echten
# Gerät: ein stummer Eingang liefert 0.00002, das Shure SM7B am leise
# eingestellten Vorverstaerker 0.0057, das papalook 0.27. Bei 1.0 ist
# oben Schluss und der Ton wird abgeschnitten.
PEGEL_STUMM   = 0.002
PEGEL_LEISE   = 0.05
PEGEL_LAUT    = 0.80     # ab hier gelb: dicht an der Grenze
PEGEL_CLIP    = 0.98     # ab hier rot: uebersteuert


def pegel_ampel(spitze: float) -> tuple:
    """Spitzenpegel -> (ampel, kurztext). Reine Rechnung, kein Widget."""
    if spitze >= PEGEL_CLIP:
        return "rot", f"uebersteuert ({spitze:.2f})"
    if spitze >= PEGEL_LAUT:
        return "gelb", f"zu laut ({spitze:.2f})"
    if spitze < PEGEL_STUMM:
        # Kein Pegelproblem, sondern ein Fehler — und Fehler sind rot.
        return "rot", f"kein Signal ({spitze:.4f})"
    if spitze < PEGEL_LEISE:
        return "gelb", f"sehr leise ({spitze:.3f})"
    return "gruen", f"in Ordnung ({spitze:.2f})"


def _pegel_zeichnen(teile, spitze: float) -> None:
    """Malt den Balken und setzt die Ampel. Nur aus dem Hauptfaden."""
    cv = teile.get("p_balken")
    if cv is None:
        return
    ampel, text = pegel_ampel(spitze)
    farbe = {"gruen": TUX_GRUEN, "gelb": TUX_ORANGE,
             "rot": TUX_ROT}.get(ampel, TUX_TEXT_DIM)

    cv.delete("all")
    breite = max(cv.winfo_width(), 100)
    hoehe = 12
    # Logarithmisch: linear waere alles unter 0.1 ein unsichtbarer
    # Stummel, und genau dort spielt sich Sprache ab.
    import math as _m
    anteil = 0.0
    if spitze > 0:
        db = 20 * _m.log10(max(spitze, 1e-5))      # -100 .. 0
        anteil = max(0.0, min(1.0, (db + 60.0) / 60.0))
    # Marken bei den Grenzen, damit man sieht, wohin man zielt.
    for grenze in (PEGEL_LEISE, PEGEL_LAUT, PEGEL_CLIP):
        x = ((20 * _m.log10(grenze) + 60.0) / 60.0) * breite
        cv.create_line(x, 0, x, hoehe, fill="#444444")
    if anteil > 0:
        cv.create_rectangle(0, 2, anteil * breite, hoehe - 2,
                            fill=farbe, outline="")

    teile["p_ampel"].configure(text="●", text_color=farbe)
    teile["p_text"].configure(text=text, text_color=farbe)


def _einwilligung_dann_loop(teile):
    """Hauptauftrag 8 (12.11.2026): rechtlicher Hinweis beim ersten Start, modal.
    Text VORLAEUFIG — Wortlaut entscheidet Heiko. Ohne Zustimmung kein Mikrofon."""
    try:
        c39 = _kern_laden()
        if c39.einwilligung_erteilt():
            _loop_umschalten(teile)
            return
        from tkinter import messagebox
        if messagebox.askyesno("COMTUX — bevor es losgeht",
                               c39.EINWILLIGUNG_TEXT + "\n\nEinverstanden?"):
            c39.einwilligung_speichern()
            log("START", "Einwilligung erteilt und gespeichert")
            _loop_umschalten(teile)
        else:
            log("START", "Einwilligung abgelehnt — Spracherkennung bleibt aus")
            teile["bruecke"].melden("status", "Ohne Einwilligung bleibt das Mikrofon aus", "rot")
    except Exception as e:
        log("FEHLER", f"Einwilligung: {type(e).__name__}: {e}")
        _loop_umschalten(teile)


def _loop_umschalten(teile):
    """Startet den Sprach-Loop oder haelt die Erkennung an.

    Angehalten wird ueber dieselbe Flagge, die auch der Schalter in der
    Web-UI setzt (gui.running). Der Loop selbst laeuft weiter und
    schlaeft — ihn hart zu beenden waere mitten in einer Aufnahme, und
    das Geraet bliebe belegt.
    """
    adapter = teile.get("loop_gui")
    if adapter is None:
        log("GUI", "Erkennung: starte Sprach-Loop")
        teile["l_knopf"].configure(text="… laedt Whisper")
        sprachloop_starten(teile)
        return
    adapter.running = not adapter.running
    adapter._write_control(adapter.running)
    log("GUI", f"Erkennung: {'laeuft' if adapter.running else 'angehalten'}")
    teile["l_knopf"].configure(
        text=("■  Erkennung anhalten" if adapter.running
              else "▶  Erkennung starten"))
    tray_ampel(teile, "aktiv" if adapter.running else "pausiert",
               "hoert zu" if adapter.running else "angehalten")


def _pruefton_bauen():
    """Erzeugt einen Ton zum Vorfuehren, wenn keine Aufnahme da ist.

    Der Prototyp nimmt nichts auf — die Aufnahme haengt in
    comtux_kern.py. Damit die Analyse trotzdem vorzufuehren ist, baut
    SoX hier einen Ton: 1,5 s a' mit leichtem Vibrato, also etwas, das
    eine Tonhoehe HAT und trotzdem nicht bitgenau gerade ist.
    """
    import shutil
    import subprocess
    import tempfile
    if not shutil.which("sox"):
        return ""
    ziel = os.path.join(tempfile.gettempdir(), "comtux_4_0_pruefton.wav")
    try:
        subprocess.run(["sox", "-n", ziel, "synth", "1.5", "sine", "440",
                        "vol", "0.4", "tremolo", "5", "20"],
                       capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return ziel if os.path.exists(ziel) else ""


def _analyse_anstossen(teile):
    datei = teile.get("letzte_aufnahme") or _pruefton_bauen()
    if not datei:
        teile["bruecke"].melden(
            "analyse_fehler",
            "Keine Aufnahme da, und sox fehlt zum Erzeugen eines "
            "Prueftons.")
        return
    teile["letzte_aufnahme"] = datei
    _faden_starten(analyse_faden, "analyse", teile["bruecke"], datei)


def _tony_anstossen(teile):
    datei = teile.get("letzte_aufnahme") or _pruefton_bauen()
    if not datei:
        teile["bruecke"].melden("analyse_fehler", "Keine Datei zum Oeffnen.")
        return
    teile["letzte_aufnahme"] = datei

    def _lauf():
        import comtux_analyse as ca
        geklappt, meldung = ca.tony_oeffnen(datei)
        teile["bruecke"].melden("verlauf", meldung)

    _faden_starten(_lauf, "tony")


def _reiter_befehle(ctk, eltern, teile):
    """Die ECHTEN Befehle aus comtux_kern.py, nicht fuenf Beispiele.

    Angemerkt am 15.10.2026: "bitte alle Befehle auch zum Testen aus
    der Version 3.9 herausnehmen, da fehlt einiges noch." Stimmt — hier
    standen fuenf Zeilen Platzhalter, waehrend 3.9 siebenundsiebzig
    Befehle mit 434 Schreibweisen fuehrt.

    Geladen wird im Hintergrund: der Import von comtux_kern dauert 2,7
    Sekunden, weil faster-whisper mitkommt. Im Hauptfaden waere das
    Fenster so lange leer und nicht anklickbar — und genau das soll
    4.0 ja besser machen.

    Der Import startet nichts von selbst: nachgemessen laeuft danach
    kein einziger zusaetzlicher Faden, kein Audiostrom, kein Fenster.
    Das ist die Voraussetzung dafuer, die echte Erkennung spaeter
    schrittweise herueberzuholen.
    """
    _ueberschrift(ctk, eltern, "BEFEHLE AUS COMTUX 3.9")

    teile["b_kopf"] = ctk.CTkLabel(
        eltern, anchor="w", text_color=TUX_TEXT_DIM, font=("", 14),
        text="Lade die Befehlstabelle aus comtux_kern.py ...")
    teile["b_kopf"].pack(fill="x", padx=14, pady=(0, 4))

    reihe = ctk.CTkFrame(eltern, fg_color="transparent")
    reihe.pack(fill="x", padx=14, pady=(0, 4))
    teile["b_suche"] = ctk.CTkEntry(
        reihe, placeholder_text="suchen ... (z. B. musik, wetter, fenster)",
        fg_color=TUX_FELD, text_color=TUX_TEXT, corner_radius=8)
    teile["b_suche"].pack(side="left", fill="x", expand=True)
    teile["b_suche"].bind("<KeyRelease>",
                          lambda _e: _befehle_zeigen(teile))
    ctk.CTkButton(reihe, text="Neu laden", width=100, corner_radius=10,
                  fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN,
                  text_color=TUX_TEXT,
                  command=lambda: _befehle_laden(teile)).pack(side="left",
                                                              padx=(8, 0))

    teile["befehle"] = _protokollfeld(ctk, eltern)
    teile["befehle"].insert("end", "Wird geladen ...\n")


def _befehle_laden(teile):
    """Holt COMMANDS und HELP_CATEGORIES aus 3.9 — in einem Faden."""
    def _lauf():
        import sys as _sys
        alt_argv = list(_sys.argv)
        # --headless: sonst versucht 3.9 beim Import Dinge, die ein
        # Fenster brauchen.
        _sys.argv = ["COMTUX_4", "--headless"]
        try:
            import comtux_kern as c39
            log("START", f"comtux_kern geladen (v{c39.VERSION_STR})"
                if hasattr(c39, "VERSION_STR") else "comtux_kern geladen")
            c39.detect_installed_apps()
            befehle = {k: list(v) for k, v in c39.COMMANDS.items()}
            rubriken = {k: list(v) for k, v in c39.HELP_CATEGORIES.items()}
            log("START", f"{len(befehle)} Befehle, "
                         f"{sum(len(v) for v in befehle.values())} Aliase, "
                         f"{len(rubriken)} Rubriken")
            teile["bruecke"].melden("befehle", befehle, rubriken)
        except Exception as e:
            log("FEHLER", f"comtux_kern nicht ladbar: "
                          f"{type(e).__name__}: {e}")
            teile["bruecke"].melden("befehle_fehler", str(e))
        finally:
            _sys.argv = alt_argv

    _faden_starten(_lauf, "befehle")


def _befehle_zeigen(teile):
    """Zeichnet die Liste neu — gefiltert nach dem Suchfeld.

    Laeuft im Hauptfaden (aus dem Tastatur-Rueckruf oder aus der
    Bruecke). Hier wird nichts gerechnet, nur angezeigt.
    """
    feld = teile.get("befehle")
    befehle = teile.get("b_daten") or {}
    rubriken = teile.get("b_rubriken") or {}
    if feld is None:
        return
    suche = ""
    if teile.get("b_suche") is not None:
        suche = teile["b_suche"].get().strip().lower()

    feld.delete("1.0", "end")
    if not befehle:
        feld.insert("end", "Noch nichts geladen.\n")
        return

    gezeigt = 0
    # Erst die Rubriken aus der Hilfe — so wie "hilfe" es vorliest.
    for rubrik, eintraege in rubriken.items():
        treffer = [e for e in eintraege if not suche or suche in e.lower()]
        if not treffer:
            continue
        feld.insert("end", f"\n━━ {rubrik} ━━\n")
        for e in treffer:
            feld.insert("end", f"   {e}\n")
            gezeigt += 1

    # Dann die vollstaendige Tabelle: dort stehen alle Schreibweisen,
    # und genau die will man beim Testen sehen.
    feld.insert("end", f"\n\n━━ Alle Befehle und Schreibweisen ━━\n")
    for schluessel in sorted(befehle):
        aliase = befehle[schluessel]
        passt = (not suche or suche in schluessel.lower()
                 or any(suche in a.lower() for a in aliase))
        if not passt:
            continue
        name = schluessel.strip("_") if schluessel.startswith("__") \
            else schluessel
        feld.insert("end", f"\n{name}\n")
        feld.insert("end", "   " + " · ".join(aliase) + "\n")
        gezeigt += len(aliase)

    if teile.get("b_kopf") is not None:
        gesamt = sum(len(v) for v in befehle.values())
        teile["b_kopf"].configure(
            text=(f"{len(befehle)} Befehle · {gesamt} Schreibweisen"
                  + (f" · {gezeigt} passen zu {suche!r}" if suche else "")),
            text_color=TUX_TEXT)
    feld.see("1.0")


def _reiter_einstellungen(ctk, eltern, teile):
    """Einstellungen, die wirklich gespeichert werden.

    Bis v4.0.11 war das hier Anzeige ohne Wirkung: drei Aufklappmenues
    mit erfundenen Werten. Wer sein Mikrofon umstellte, hatte beim
    naechsten Start wieder das alte — und merkte es erst, wenn COMTUX
    nichts mehr hoerte.

    Jetzt kommt die Liste aus comtux_kern.liste_audio_geraete(), und
    gespeichert wird ueber config_zurueckschreiben() von dort. Das ist
    wichtig: diese Funktion liest config.json frisch und legt NUR die
    geaenderten Schluessel hinein. Der naive Weg — den ganzen
    Speicherstand zurueckschreiben — hat am 14.10.2026 eine
    Mikrofoneinstellung ueberfahren und COMTUX einen halben Tag taub
    gemacht.
    """
    _ueberschrift(ctk, eltern, "MIKROFON")
    teile["e_mikro_info"] = ctk.CTkLabel(
        eltern, text="Lade Geraeteliste ...", text_color=TUX_TEXT_DIM,
        font=("", 13), anchor="w", justify="left")
    teile["e_mikro_info"].pack(fill="x", padx=14, pady=(0, 4))

    teile["e_mikro"] = ctk.CTkOptionMenu(
        eltern, values=["(wird geladen)"],
        fg_color=TUX_CYAN_TIEF, button_color=TUX_CYAN_TIEF,
        button_hover_color=TUX_CYAN, text_color=TUX_TEXT, corner_radius=8,
        dynamic_resizing=False, width=520,
        command=lambda wahl: _mikro_gewaehlt(teile, wahl))
    teile["e_mikro"].pack(anchor="w", padx=14, pady=(0, 4))

    # Speichern-Knopf und Bestaetigung — hier oben, neben der
    # Mikrofonwahl.
    #
    # Sie standen bis V4.0.30 ganz unten im Reiter. Am 21.10.2026
    # gemeldet: "das Speicherfenster muss irgendwie neben die
    # Mikrofonauswahl, und nicht zu weit unten, denke das ist auch ein
    # Hindernis." Richtig — wer ein Mikrofon auswaehlt, will die
    # Bestaetigung sehen, ohne erst zu scrollen. Und das Wichtigste in
    # einem Reiter gehoert nicht an sein Ende.
    #
    # Gespeichert wird weiterhin sofort bei jeder Aenderung: wer COMTUX
    # mit der Stimme bedient, soll keinen Knopf suchen muessen. Der
    # Knopf schreibt alles noch einmal und sagt es laut — er ist fuer
    # die Gewissheit da, nicht als Bedingung.
    speicherzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    speicherzeile.pack(fill="x", padx=14, pady=(8, 2))
    teile["e_knopf"] = ctk.CTkButton(
        speicherzeile, text="✔  Einstellungen speichern", corner_radius=10,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        font=("", 14, "bold"), height=38, width=240,
        command=lambda: _alles_speichern(teile))
    teile["e_knopf"].pack(side="left")
    teile["e_stand"] = ctk.CTkLabel(
        speicherzeile, text="Jede Aenderung wird sofort gespeichert.",
        text_color=TUX_TEXT_DIM, font=("", 13), anchor="w",
        justify="left", wraplength=420)
    teile["e_stand"].pack(side="left", padx=(12, 0))

    _ueberschrift(ctk, eltern, "SPRACHE")
    teile["e_sprache"] = ctk.CTkOptionMenu(
        eltern, values=["auto", "de", "en"],
        fg_color=TUX_CYAN_TIEF, button_color=TUX_CYAN_TIEF,
        button_hover_color=TUX_CYAN, text_color=TUX_TEXT, corner_radius=8,
        command=lambda wahl: _einstellung_speichern(teile, "sprache", wahl))
    teile["e_sprache"].pack(anchor="w", padx=14, pady=(0, 4))

    _ueberschrift(ctk, eltern, "HOTWORD")
    teile["e_hotword"] = ctk.CTkCheckBox(
        eltern, text='Hotword verlangen ("hey comtux")',
        text_color=TUX_TEXT, fg_color=TUX_CYAN_TIEF,
        hover_color=TUX_CYAN, corner_radius=6,
        command=lambda: _einstellung_speichern(
            teile, "hotword_aktiv", bool(teile["e_hotword"].get())))
    teile["e_hotword"].pack(anchor="w", padx=14, pady=(0, 4))
    # Prompt 05 Teil 2 (11.11.2026): Weckwort anlernen und eigene Varianten.
    # Texte VORLAEUFIG — Wortlaut entscheidet Heiko.
    ctk.CTkLabel(
        eltern, anchor="w", justify="left", text_color=TUX_TEXT_DIM,
        font=("", 13), wraplength=600,
        text="Wer 'comtux' anders ausspricht (Dialekt, Akzent, Sprachfehler), "
             "lernt COMTUX sein Weckwort an: Knopf druecken, dreimal sagen. "
             "Oder ein eigenes Wort eintippen, z. B. 'tux'.").pack(
        anchor="w", padx=14, pady=(0, 2))
    teile["e_hw_varianten"] = ctk.CTkLabel(
        eltern, text="Meine Varianten: keine", text_color=TUX_TEXT,
        font=("", 13), anchor="w", justify="left", wraplength=600)
    teile["e_hw_varianten"].pack(anchor="w", padx=14, pady=(0, 4))
    hwzeile = ctk.CTkFrame(eltern, fg_color="transparent")
    hwzeile.pack(fill="x", padx=14, pady=(0, 4))
    ctk.CTkButton(
        hwzeile, text="Weckwort anlernen (3x sagen)", corner_radius=8, width=220,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _weckwort_anlernen(teile)).pack(side="left")
    teile["e_hw_neu"] = ctk.CTkEntry(hwzeile, width=160, font=("", 13),
                                     placeholder_text="eigenes Wort")
    teile["e_hw_neu"].pack(side="left", padx=(10, 4))
    ctk.CTkButton(
        hwzeile, text="Hinzufuegen", corner_radius=8, width=100,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _weckwort_variante(teile, "hinzu")).pack(side="left")
    ctk.CTkButton(
        hwzeile, text="Alle loeschen", corner_radius=8, width=100,
        fg_color="#3a2a2a", hover_color="#5a3a3a", text_color=TUX_TEXT,
        command=lambda: _weckwort_variante(teile, "leeren")).pack(side="left", padx=(6, 0))

    _ueberschrift(ctk, eltern, "BEGRUESSUNG")
    ctk.CTkLabel(
        eltern, anchor="w", justify="left", text_color=TUX_TEXT_DIM,
        font=("", 13), wraplength=600,
        text="Sagt COMTUX beim Start 'Willkommen bei COMTUX ...'?\n"
             "Aus heisst: COMTUX startet stumm und hoert sofort zu. Das "
             "erste 'Ja?' nach dem Weckwort kommt trotzdem vollstaendig "
             "— dafuer sorgt der kalte Vorlauf.").pack(
        anchor="w", padx=14, pady=(0, 2))
    teile["e_startansage"] = ctk.CTkCheckBox(
        eltern, text="Begruessung beim Start",
        text_color=TUX_TEXT, fg_color=TUX_CYAN_TIEF,
        hover_color=TUX_CYAN, corner_radius=6,
        command=lambda: _einstellung_speichern(
            teile, "startansage", bool(teile["e_startansage"].get())))
    teile["e_startansage"].pack(anchor="w", padx=14, pady=(0, 4))

    _ueberschrift(ctk, eltern, "PROTOKOLL")
    ctk.CTkLabel(
        eltern, anchor="w", justify="left", text_color=TUX_TEXT_DIM,
        font=("", 13), wraplength=600,
        text="Zeigt im Terminal zusaetzlich jede Meldung zwischen "
             "Erkennung und Fenster — erkannter Text, Zustand, Pegel.\n"
             "Fuer Entwicklung und Bildschirmaufnahmen: alles an einer "
             "Stelle, zum Kopieren. Aus heisst nicht weniger Information, "
             "sondern weniger Wiederholung.").pack(
        anchor="w", padx=14, pady=(0, 2))
    teile["e_protokoll"] = ctk.CTkCheckBox(
        eltern, text="Ausfuehrliches Protokoll im Terminal",
        text_color=TUX_TEXT, fg_color=TUX_CYAN_TIEF,
        hover_color=TUX_CYAN, corner_radius=6, font=("", 14),
        command=lambda: _einstellung_speichern(
            teile, "protokoll_ausfuehrlich",
            bool(teile["e_protokoll"].get())))
    teile["e_protokoll"].pack(anchor="w", padx=14, pady=(0, 4))

    _ueberschrift(ctk, eltern, "AUTOMATISCH ABSCHALTEN")
    ctk.CTkLabel(
        eltern, anchor="w", justify="left", text_color=TUX_TEXT_DIM,
        font=("", 13), wraplength=600,
        text="Nach dieser Zeit ohne verstandenen Befehl hoert COMTUX "
             "von selbst auf. Das Weckwort zaehlt als Befehl.\n"
             "Hoert COMTUX gar nichts (Mikrofon kaputt), greift die "
             "Abschaltung NICHT — das waere ein Fehler, kein Leerlauf."
    ).pack(fill="x", padx=14, pady=(0, 4))
    teile["e_leerlauf"] = ctk.CTkOptionMenu(
        eltern, values=list(LEERLAUF_WAHL),
        fg_color=TUX_CYAN_TIEF, button_color=TUX_CYAN_TIEF,
        button_hover_color=TUX_CYAN, text_color=TUX_TEXT, corner_radius=8,
        width=200,
        command=lambda wahl: _einstellung_speichern(
            teile, "leerlauf_ende_s", LEERLAUF_WAHL[wahl]))
    teile["e_leerlauf"].pack(anchor="w", padx=14, pady=(0, 4))

    ctk.CTkLabel(
        eltern, anchor="w", justify="left", text_color=TUX_TEXT_DIM,
        font=("", 13), wraplength=600,
        text="Davor fragt COMTUX nach ('Bist du noch da?') und hoert "
             "fuer diese Zeit OHNE Weckwort zu. Es genuegt irgendeine "
             "Antwort — kein Befehl noetig."
    ).pack(fill="x", padx=14, pady=(6, 4))
    teile["e_leerlauf_frage"] = ctk.CTkOptionMenu(
        eltern, values=list(LEERLAUF_FRAGE_WAHL),
        fg_color=TUX_CYAN_TIEF, button_color=TUX_CYAN_TIEF,
        button_hover_color=TUX_CYAN, text_color=TUX_TEXT, corner_radius=8,
        width=200,
        command=lambda wahl: _einstellung_speichern(
            teile, "leerlauf_frage_s", LEERLAUF_FRAGE_WAHL[wahl]))
    teile["e_leerlauf_frage"].pack(anchor="w", padx=14, pady=(0, 4))

    _ueberschrift(ctk, eltern, "SPRECHTEMPO")
    teile["e_tempo"] = ctk.CTkOptionMenu(
        eltern, values=["schnell", "normal", "langsam", "sehr_langsam"],
        fg_color=TUX_CYAN_TIEF, button_color=TUX_CYAN_TIEF,
        button_hover_color=TUX_CYAN, text_color=TUX_TEXT, corner_radius=8,
        command=lambda wahl: _einstellung_speichern(
            teile, "sprechtempo", wahl))
    teile["e_tempo"].pack(anchor="w", padx=14, pady=(0, 4))




def _alles_speichern(teile):
    """Schreibt alle sichtbaren Einstellungen und sagt, was gilt."""
    werte = {
        "sprache":      teile["e_sprache"].get(),
        "hotword_aktiv": bool(teile["e_hotword"].get()),
        "startansage":  bool(teile["e_startansage"].get()),
        "sprechtempo":  teile["e_tempo"].get(),
        "protokoll_ausfuehrlich": bool(teile["e_protokoll"].get()),
    }
    # EIN Schreibvorgang, nicht fuenf.
    #
    # Bis V4.0.30 lief hier eine Schleife ueber
    # _einstellung_speichern(), und jeder Aufruf startete einen eigenen
    # Faden. Am 21.10.2026 um 18:27 schrieben damit fuenf Faeden
    # gleichzeitig dieselbe config.json.tmp; drei meldeten "[Errno 2]
    # Datei oder Verzeichnis nicht gefunden", und von den Werten kamen
    # nur zwei an. Der Kern ist seitdem gegen Gleichzeitigkeit
    # abgesichert — aber der richtige Ort fuer die Reparatur ist hier:
    # fuenf Werte sind EINE Aenderung.
    def _lauf():
        import sys as _sys
        alt_argv = list(_sys.argv)
        _sys.argv = ["COMTUX_4", "--headless"]
        try:
            import comtux_kern as c39
        except Exception as e:
            teile["bruecke"].melden("e_stand", f"Kern nicht ladbar: {e}",
                                    "rot")
            return
        finally:
            _sys.argv = alt_argv
        if c39.config_zurueckschreiben(dict(werte)):
            c39.APPCONFIG.update(werte)
            c39.apply_app_config(c39.APPCONFIG)
            # Und dem laufenden Loop sagen, dass es etwas Neues gibt.
            #
            # WARUM diese eine Zeile: der Umschaltcode steht seit langem
            # fertig in comtux_kern.audio_loop() und wartet auf dieses
            # Ereignis (siehe dort, "Einstellungen sofort uebernehmen").
            # Er schliesst den PortAudio- und den PipeWire-Strom, waehlt
            # die Quelle neu, setzt AUDIO_BACKEND und sucht einen Ersatz,
            # wenn am neuen Geraet nichts ankommt. In 3.9 loeste das
            # _save_settings() aus, in der Web-Oberflaeche
            # uebernimm_web_settings().
            #
            # WESHALB es gefehlt hat: COMTUX 4 schrieb nur die Datei. Am
            # 23.10.2026 um 20:44 hat Heiko im Fenster auf das Studio
            # 1824c umgeschaltet — Kopfzeile und gruener Haken wechselten,
            # der Loop nahm weiter das papalook auf und erkannte nichts
            # mehr. Sein Satz dazu: "das hatte aber vorher alles
            # funktioniert, das Umschalten." Er hatte recht: in 3.9.82
            # ging es, in 4 nie. Der Vergleich mit bd3b812 zeigte, dass
            # die ganze Aufnahmekette unveraendert ist — es fehlte allein
            # der Anstoss.
            #
            # WIE: hier nur melden, nichts selbst umstellen. Sprechtempo,
            # Sprache und Whisper-Modell haengen am selben Ereignis und
            # greifen damit ebenfalls ohne Neustart.
            c39.EINSTELLUNG_NEU.set()
            log("GUI", f"gespeichert: {len(werte)} Einstellungen")
            teile["bruecke"].melden(
                "e_stand",
                "Gespeichert: " + ", ".join(f"{k} = {v}"
                                            for k, v in werte.items()),
                "gruen")
        else:
            log("FEHLER", "Einstellungen liessen sich nicht speichern")
            teile["bruecke"].melden(
                "e_stand", "Einstellungen liessen sich NICHT speichern",
                "rot")

    _faden_starten(_lauf, "einstellung")


def _einstellung_speichern(teile, schluessel, wert, leise=False):
    """Schreibt EINEN Wert nach config.json — im Hintergrund.

    Ueber comtux_kern.config_zurueckschreiben(): die Datei wird frisch
    gelesen und nur dieser Schluessel hineingelegt. Alles andere bleibt
    stehen, auch was ein anderer Prozess dazwischen geaendert hat.
    """
    def _lauf():
        import sys as _sys
        alt = list(_sys.argv)
        _sys.argv = ["COMTUX_4", "--headless"]
        try:
            import comtux_kern as c39
        except Exception as e:
            log("FEHLER", f"Speichern nicht moeglich: {e}")
            teile["bruecke"].melden("e_stand",
                                    f"comtux_kern fehlt: {e}", "rot")
            return
        finally:
            _sys.argv = alt
        if not c39.APPCONFIG:
            c39.APPCONFIG.update(c39.load_or_create_config())
        c39.APPCONFIG[schluessel] = wert
        if c39.config_zurueckschreiben({schluessel: wert}):
            # Anstoss an den laufenden Loop — Begruendung in
            # _alles_speichern().
            c39.EINSTELLUNG_NEU.set()
            log("GUI", f"gespeichert: {schluessel} = {wert!r}")
            teile["bruecke"].melden(
                "e_stand", f"Gespeichert: {schluessel} = {wert}",
                "gruen") if not leise else None
        else:
            log("FEHLER", f"{schluessel} liess sich nicht speichern")
            teile["bruecke"].melden(
                "e_stand", f"{schluessel} liess sich NICHT speichern", "rot")

    _faden_starten(_lauf, "einstellung")


def _weckwort_anlernen(teile):
    """Prompt 05 Teil 2: Lernmodus im Kern einschalten; der Loop sammelt 3 Aeusserungen."""
    def _lauf():
        try:
            c39 = _kern_laden()
            c39.weckwort_anlernen_starten(3)
            teile["bruecke"].melden("e_stand", "Weckwort anlernen: jetzt dreimal sagen.", "gruen")
        except Exception as e:
            teile["bruecke"].melden("e_stand", f"Anlernen nicht moeglich: {e}", "rot")
    _faden_starten(_lauf, "weckwort-anlernen")


def _weckwort_variante(teile, was):
    """Prompt 05 Teil 2: Variante eintippen oder alle loeschen; speichert hotword_varianten."""
    def _lauf():
        try:
            c39 = _kern_laden()
            liste = list(c39.weckwort_varianten())
            if was == "hinzu":
                wort = c39._wort_glatt(teile["e_hw_neu"].get())
                if not wort:
                    teile["bruecke"].melden("e_stand", "Bitte ein Wort eintippen.", "rot")
                    return
                if wort not in liste:
                    liste.append(wort)
            else:
                liste = []
            c39.APPCONFIG["hotword_varianten"] = liste
            if c39.config_zurueckschreiben({"hotword_varianten": liste}):
                log("GUI", f"gespeichert: hotword_varianten = {liste!r}")
                teile["bruecke"].melden("hw_varianten", liste)
                teile["bruecke"].melden("e_stand", "Weckwort-Varianten gespeichert.", "gruen")
            else:
                teile["bruecke"].melden("e_stand", "Varianten liessen sich NICHT speichern.", "rot")
        except Exception as e:
            teile["bruecke"].melden("e_stand", f"Varianten: {e}", "rot")
    _faden_starten(_lauf, "weckwort-variante")


def _kern_laden():
    """comtux_kern headless importieren (derselbe Weg wie _einstellung_speichern)."""
    import sys as _sys
    alt = list(_sys.argv)
    _sys.argv = ["COMTUX_4", "--headless"]
    try:
        import comtux_kern as c39
    finally:
        _sys.argv = alt
    if not c39.APPCONFIG:
        c39.APPCONFIG.update(c39.load_or_create_config())
    return c39


def _empfindlichkeit_speichern(teile):
    """Hauptauftrag 4: Regler losgelassen -> rms_faktor im Kern, sofort wirksam."""
    wert = int(round(float(teile["erk_regler"].get())))
    def _lauf():
        try:
            c39 = _kern_laden()
            e = c39.empfindlichkeit_setzen(wert)
            log("GUI", f"gespeichert: empfindlichkeit = {e} (rms_faktor {c39.APPCONFIG.get('rms_faktor')})")
            teile["bruecke"].melden("hilfe_ergebnis", f"Empfindlichkeit {e} gespeichert, "
                                    f"Schwelle jetzt {c39.aufnahme_schwelle():.4f}", "gruen")
        except Exception as e:
            log("FEHLER", f"Empfindlichkeit: {type(e).__name__}: {e}")
            teile["bruecke"].melden("hilfe_ergebnis", f"Regler nicht gespeichert: {e}", "rot")
    _faden_starten(_lauf, "empfindlichkeit")


def _erkennung_aktion(teile, was):
    """Hauptauftrag 4: kalibrieren | zuruecksetzen | ruecknahme — im Faden."""
    def _lauf():
        try:
            c39 = _kern_laden()
            if was == "kalibrieren":
                teile["bruecke"].melden("hilfe_ergebnis", "Kalibriere 2 s — bitte still sein ...", "gelb")
                ok, wert = c39.kalibrieren(2.0)
                text = (f"Kalibriert: Rauschen {wert:.5f}, Schwelle {c39.aufnahme_schwelle():.4f}"
                        if ok else f"Kalibrierung: {wert}")
            elif was == "zuruecksetzen":
                st = c39.erkennung_zuruecksetzen()
                ok, text = True, (f"Zurueckgesetzt: Faktor {st['faktor']:g}, "
                                  f"Untergrenze {st['untergrenze']:g}, Rauschen neu")
            else:
                ok, text = c39.audio_aktion_zuruecknehmen()
            log("GUI", f"Erkennung: {text}")
            teile["bruecke"].melden("hilfe_ergebnis", text, "gruen" if ok else "rot")
        except Exception as e:
            log("FEHLER", f"Erkennung ({was}): {type(e).__name__}: {e}")
            teile["bruecke"].melden("hilfe_ergebnis", f"{was}: {e}", "rot")
    _faden_starten(_lauf, f"erkennung-{was}")


def _hilfe_ausfuehren(teile):
    """Hauptauftrag 4: Ebene-C-Aktion nur nach Ja. Freigabe = der Klick auf Ja."""
    aktion, ziel = teile.get("hilfe_aktion", ("", ""))
    if not aktion:
        return
    from tkinter import messagebox
    satz = teile["hilfe_text"].cget("text")
    if not messagebox.askyesno("COMTUX Audiohilfe",
                               f"{satz}\n\nAktion '{aktion}' jetzt ausfuehren?"):
        return
    def _lauf():
        try:
            c39 = _kern_laden()
            ok, text = c39.audio_aktion(aktion, ziel or None, freigabe=True,
                                        gui=teile.get("loop_gui"))
            log("GUI", f"Audiohilfe ({aktion}): {text}")
            teile["bruecke"].melden("hilfe_ergebnis", text, "gruen" if ok else "rot")
        except Exception as e:
            log("FEHLER", f"Audiohilfe ({aktion}): {type(e).__name__}: {e}")
            teile["bruecke"].melden("hilfe_ergebnis", f"{aktion}: {e}", "rot")
    _faden_starten(_lauf, f"audiohilfe-{aktion}")


def _mikro_gewaehlt(teile, anzeigename):
    """Mikrofonwahl speichern — Name UND Index UND Kurzname.

    Drei Werte, und jeder hat seinen Grund:

        audio_device       der PortAudio-Index. Schnell, aber NICHT
                           stabil: kommt ein Geraet dazu, zeigt
                           dieselbe Nummer auf ein anderes Mikrofon.
        audio_device_name  der volle Anzeigename. Ueberlebt das
                           Umstecken und wird beim Start zum aktuellen
                           Index aufgeloest.
        audio_quelle       der Modellname. Ohne den war die Auswahl
                           wirkungslos, sobald audio_backend auf "sox"
                           stand — COMTUX uebersprang dann die
                           Geraetesuche und nahm sox_alsa_geraet.
                           Gemeldet am 13.10.2026.
    """
    geraete = teile.get("e_geraete") or []
    index = next((i for i, n in geraete if n == anzeigename), None)

    def _lauf():
        import sys as _sys
        alt = list(_sys.argv)
        _sys.argv = ["COMTUX_4", "--headless"]
        try:
            import comtux_kern as c39
        except Exception as e:
            log("FEHLER", f"Mikrofon nicht speicherbar: {e}")
            return
        finally:
            _sys.argv = alt
        if not c39.APPCONFIG:
            c39.APPCONFIG.update(c39.load_or_create_config())
        # "Automatisch erkennen (empfohlen)" ist der erste Eintrag der
        # Liste und KEIN Geraetename. Stand er hier als Name, suchte
        # COMTUX beim Start ein Mikrofon mit diesem Namen — und
        # gewuenschtes_geraet() gab den Menuetext als ausdruecklichen
        # Wunsch zurueck, was die Mikrofonsuche abschaltet. Die
        # Automatik zu waehlen schaltete sie damit ab. Siehe
        # _save_settings in comtux_kern.py, V3.9.81.
        # "Wie in KDE eingestellt" ist kein Geraet, sondern ein
        # Schalter — und einer, der NICHTS loescht. Heikos Auflage am
        # 24.10.2026 woertlich: "audio_quelle / audio_device_name /
        # audio_device bei 'wie KDE' NICHT leeren, nur nicht nutzen.
        # Meine feste Wahl bleibt als Rueckfall erhalten." Darum steht
        # in diesem Zweig genau ein Schluessel.
        if index == getattr(c39, "KDE_WAHL", "kde"):
            neu = {"mikrofon_wie_kde": True}
        elif index is None:
            neu = {"mikrofon_wie_kde": False,
                   "audio_device": None,
                   "audio_device_name": "",
                   "audio_quelle": ""}
        else:
            neu = {
                "mikrofon_wie_kde": False,
                "audio_device": index,
                "audio_device_name": anzeigename,
                "audio_quelle": c39.geraetename_kuerzen(anzeigename),
            }
        c39.APPCONFIG.update(neu)
        if c39.config_zurueckschreiben(neu):
            # Bei "wie KDE" steht keine Quelle in neu — dann sagt die
            # Meldung, worauf COMTUX jetzt hoert, statt auf einen
            # Schluessel zu zeigen, den es hier gar nicht gibt.
            _wohin = neu.get("audio_quelle", anzeigename)
            log("GUI", f"Mikrofon gespeichert: {anzeigename} "
                       f"(Index {index}, Quelle {_wohin!r})")
            teile["bruecke"].melden(
                "e_stand", f"Gespeichert: {_wohin}", "gruen")
            teile["bruecke"].melden("kopf_mikro", _wohin)
            # "Eingestellt:" im Reiter kam bisher nur beim Start
            # (einziger Aufruf von _einstellungen_laden) und zeigte
            # nach dem Speichern weiter das alte Mikrofon.
            _einstellungen_laden(teile)
            # Der Anstoss, ohne den die Auswahl nur in der Datei stand
            # — Begruendung in _alles_speichern(). Hier ZULETZT, nach
            # Kopfzeile und Haken: der Loop stellt das Mikrofon
            # innerhalb von 0,25 s um und schreibt dabei selbst in die
            # Anzeige ("Mikrofon: <Name>"). Stuende dieser Aufruf
            # davor, koennte seine Meldung unter der unseren landen und
            # das Fenster waere eine Zeile hinterher.
            c39.EINSTELLUNG_NEU.set()
        else:
            teile["bruecke"].melden(
                "e_stand", "Mikrofon liess sich NICHT speichern", "rot")

    _faden_starten(_lauf, "mikrofon")


def _einstellungen_laden(teile):
    """Holt Geraeteliste und gespeicherte Werte — im Hintergrund."""
    def _lauf():
        import sys as _sys
        alt = list(_sys.argv)
        _sys.argv = ["COMTUX_4", "--headless"]
        try:
            import comtux_kern as c39
        except Exception as e:
            log("FEHLER", f"Einstellungen nicht ladbar: {e}")
            return
        finally:
            _sys.argv = alt
        if not c39.APPCONFIG:
            c39.APPCONFIG.update(c39.load_or_create_config())
        try:
            geraete = c39.liste_audio_geraete()
        except Exception as e:
            log("WARNUNG", f"Geraeteliste: {e}")
            geraete = []
        jetzt = c39.APPCONFIG.get("audio_device")
        name = str(c39.APPCONFIG.get("audio_device_name") or "")
        # Ein eingestelltes Geraet, das gerade nicht da ist, bleibt in
        # der Liste. Sonst setzte das Aufklappmenue die Einstellung
        # stillschweigend auf den ersten Eintrag zurueck — und ein
        # abgezogenes USB-Mikrofon waere nach einem Blick in die
        # Einstellungen dauerhaft weg.
        if name and all(n != name for _i, n in geraete):
            geraete.append((jetzt, f"{name}  (zurzeit nicht da)"))
        log("START", f"{len(geraete)} Audiogeraete, eingestellt: "
                     f"{c39.APPCONFIG.get('audio_quelle') or '(automatisch)'}")
        teile["bruecke"].melden("einstellungen", geraete, {
            "audio_device_name": name,
            "sprache": str(c39.APPCONFIG.get("sprache") or "auto"),
            "hotword_aktiv": bool(c39.APPCONFIG.get("hotword_aktiv", False)),
            "hotword_varianten": list(c39.weckwort_varianten()),   # Prompt 05 Teil 2
            # Standard true: ohne Eintrag verhaelt sich 4.0 wie 3.9.
            "startansage": bool(c39.APPCONFIG.get("startansage", True)),
            "protokoll_ausfuehrlich": bool(
                c39.APPCONFIG.get("protokoll_ausfuehrlich", False)),
            "sprechtempo": str(c39.APPCONFIG.get("sprechtempo") or "normal"),
            "leerlauf_ende_s": c39.APPCONFIG.get("leerlauf_ende_s", 0),
            "leerlauf_frage_s": c39.APPCONFIG.get("leerlauf_frage_s", 60),
            "audio_quelle": str(c39.APPCONFIG.get("audio_quelle") or ""),
        })

    _faden_starten(_lauf, "einstellungen")


def _reiter_musik(ctk, eltern, teile):
    """Stimmgeraet und Spektrogramm.

    Eigener Reiter statt eines Kastens im Erkennungsreiter: wer stimmt,
    schaut minutenlang nur hierher, und dafuer soll der Platz da sein.
    """
    _ueberschrift(ctk, eltern, "STIMMGERAET  (HPS — TUXPLAYER Guitar Tuner)")

    kopf = ctk.CTkFrame(eltern, fg_color="transparent")
    kopf.pack(fill="x", padx=14, pady=(0, 4))
    teile["m_stimmung"] = ctk.CTkOptionMenu(
        kopf, values=["Standard E", "Drop D", "Open G", "Open D"],
        fg_color=TUX_CYAN_TIEF, button_color=TUX_CYAN_TIEF,
        button_hover_color=TUX_CYAN, text_color=TUX_TEXT, corner_radius=8,
        width=150)
    teile["m_stimmung"].pack(side="left")
    teile["m_knopf"] = ctk.CTkButton(
        kopf, text="▶  Stimmgeraet starten", corner_radius=10,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _tuner_umschalten(teile))
    teile["m_knopf"].pack(side="left", padx=10)

    # ── Die grossen Zahlen ───────────────────────────────────────────
    # Beim Stimmen schaut man aus zwei Metern Abstand auf den
    # Bildschirm, mit der Gitarre in der Hand. Darum gross.
    teile["m_note"] = ctk.CTkLabel(eltern, text="—", text_color=TUX_TEXT,
                                   font=("", 48, "bold"))
    teile["m_note"].pack(pady=(6, 0))
    teile["m_cent"] = ctk.CTkLabel(eltern, text="kein Ton",
                                   text_color=TUX_TEXT_DIM,
                                   font=("", 16, "bold"))
    teile["m_cent"].pack()

    # ── Der Zeiger ───────────────────────────────────────────────────
    # Eine schlichte Skala von -50 bis +50 Cent. Mehr braucht es nicht:
    # darueber hinaus ist ohnehin die Nachbarnote naeher.
    import tkinter as tk
    teile["m_skala"] = tk.Canvas(eltern, height=56, bg=TUX_FELD,
                                 highlightthickness=0, bd=0)
    teile["m_skala"].pack(fill="x", padx=14, pady=(6, 8))

    # ── Spektrogramm ─────────────────────────────────────────────────
    _ueberschrift(ctk, eltern, "SPEKTROGRAMM  (numpy — eigene Rechnung)")
    teile["m_spek"] = tk.Canvas(eltern, height=180, bg=TUX_BG,
                                highlightthickness=0, bd=0)
    teile["m_spek"].pack(fill="both", expand=True, padx=14, pady=(0, 6))

    teile["m_info"] = ctk.CTkLabel(
        eltern, anchor="w", text_color=TUX_TEXT_DIM, font=("", 13),
        text="Gerechnet wird mit numpy — kein fremdes Programm, keine "
             "GPL-Abhaengigkeit im Rechenweg.")
    teile["m_info"].pack(fill="x", padx=14, pady=(0, 10))


def _skala_zeichnen(teile, cent=None):
    """Zeichnet die Cent-Skala neu. Nur aus dem Hauptfaden aufrufen."""
    cv = teile.get("m_skala")
    if cv is None:
        return
    cv.delete("all")
    breite = max(cv.winfo_width(), 200)
    mitte = breite / 2
    for c in range(-50, 51, 10):
        x = mitte + (c / 50.0) * (breite / 2 - 14)
        hoch = 16 if c % 50 == 0 else (10 if c % 20 == 0 else 6)
        farbe = TUX_CYAN if c == 0 else "#444444"
        cv.create_line(x, 28 - hoch, x, 28 + hoch, fill=farbe,
                       width=2 if c == 0 else 1)
    # Der gruene Bereich: hier gilt die Saite als gestimmt.
    halb = (5.0 / 50.0) * (breite / 2 - 14)
    cv.create_rectangle(mitte - halb, 10, mitte + halb, 46,
                        outline="", fill="#0d2a1a")
    cv.create_line(mitte, 10, mitte, 46, fill=TUX_CYAN, width=2)
    if cent is None:
        return
    c = max(-50.0, min(50.0, cent))
    x = mitte + (c / 50.0) * (breite / 2 - 14)
    farbe = (TUX_GRUEN if abs(cent) <= 5 else
             TUX_ORANGE if abs(cent) <= 20 else TUX_ROT)
    cv.create_polygon(x, 8, x - 9, 48, x + 9, 48, fill=farbe, outline="")


def _spektrogramm_zeichnen(teile, bild):
    """Malt das Spektrogramm. Nur aus dem Hauptfaden aufrufen.

    Gezeichnet werden Rechtecke statt eines Bildes: ein PhotoImage je
    Durchgang neu aufzubauen kostet bei 64x120 Punkten mehr als die
    paar tausend Rechtecke hier, und Pillow waere eine Abhaengigkeit
    mehr an einer Stelle, die ohne auskommt.
    """
    import comtux_tuner as ct
    cv = teile.get("m_spek")
    if cv is None or bild is None:
        return
    cv.delete("all")
    breite = max(cv.winfo_width(), 200)
    hoehe = max(cv.winfo_height(), 120)
    baender, schritte = bild.shape
    bw = breite / schritte
    bh = hoehe / baender
    for b in range(baender):
        y = hoehe - (b + 1) * bh          # tiefe Frequenzen nach unten
        for i in range(schritte):
            w = float(bild[b, i])
            if w < 0.08:                  # fast schwarz — nicht zeichnen
                continue
            cv.create_rectangle(i * bw, y, (i + 1) * bw, y + bh,
                                fill=ct.farbe_fuer(w), outline="")


def _tuner_umschalten(teile):
    """Startet oder stoppt den Daueranalyse-Faden."""
    lauf = teile.get("m_lauf")
    if lauf is not None and not lauf.is_set():
        log("GUI", "Stimmgeraet: angehalten")
        lauf.set()
        teile["m_knopf"].configure(text="▶  Stimmgeraet starten")
        teile["bruecke"].melden("tuner_aus")
        return
    ende = threading.Event()
    teile["m_lauf"] = ende
    teile["m_knopf"].configure(text="■  Stimmgeraet anhalten")
    stimmung = {"Standard E": "standard", "Drop D": "dropd",
                "Open G": "openg", "Open D": "opend"}.get(
        teile["m_stimmung"].get(), "standard")
    log("GUI", f"Stimmgeraet: gestartet ({teile['m_stimmung'].get()})")
    _faden_starten(tuner_faden, "tuner", teile["bruecke"], ende, stimmung)


def _markdown_entschaerfen(text: str) -> str:
    """Markdown-Zeichen aus PRIVACY.md fuer das Textfeld entfernen (11.11.2026).

    Das CTkTextbox kann kein Markdown: Sternchen, Backticks, "---" und
    "## Kontakt" standen roh im Fenster (Bildschirmfoto 20:22). Hier wird
    nur die Auszeichnung entfernt, kein Wort geaendert: Ueberschriften in
    Grossbuchstaben, Trennlinie als Linie, Aufzaehlung mit Punkt.
    """
    import re as _re
    # Fett zuerst ueber den ganzen Text: in PRIVACY.md laeuft **...** auch
    # ueber einen Zeilenumbruch hinweg (Zeile 15/17, 46/47).
    text = _re.sub(r"\*\*(.+?)\*\*", r"\1", str(text or ""), flags=_re.S)
    zeilen = []
    for zeile in text.splitlines():
        s = zeile.rstrip()
        if _re.match(r"^\s*-{3,}\s*$", s):
            zeilen.append("─" * 60)
            continue
        m = _re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            zeilen.append(m.group(2).strip().upper())
            continue
        s = _re.sub(r"^(\s*)[-*]\s+", r"\1•  ", s)          # Aufzaehlung
        s = _re.sub(r"\*\*(.+?)\*\*", r"\1", s)             # fett
        s = _re.sub(r"(?<!\w)\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"\1", s)   # kursiv
        s = s.replace("`", "")                                  # Code
        zeilen.append(s)
    return "\n".join(zeilen) + "\n"


def _reiter_datenschutz(ctk, eltern, teile):
    """Die vollstaendige Erklaerung aus PRIVACY.md — nicht vier Zeilen.

    Hier standen bis V4.0.24 vier fest eingetippte Saetze, waehrend 3.9
    die ganze PRIVACY.md zeigte und darunter die DSGVO-Leiste.
    Gemeldet am 19.10.2026: "die ganzen Datenschutzeinstellungen
    fehlen". Beides kommt jetzt aus comtux_kern.privacy_text() und
    comtux_kern.DSGVO_PUNKTE, also aus derselben Quelle wie in 3.9 —
    und die Kopfzeile traegt die Version des LAUFENDEN Programms,
    damit sie nicht veralten kann.
    """
    _ueberschrift(ctk, eltern, "DATENSCHUTZ & DSGVO-KONFORMITAET")
    ctk.CTkLabel(
        eltern, anchor="w", justify="left", text_color=TUX_TEXT,
        font=("", 14, "bold"),
        text="Alle Sprachdaten werden ausschliesslich lokal "
             "verarbeitet.").pack(anchor="w", padx=16, pady=(0, 4))

    feld = _protokollfeld(ctk, eltern)
    try:
        import comtux_kern as _c39
        # feld.insert("end", _c39.privacy_text(VERSION))   # bis 4.0.42: Markdown roh
        feld.insert("end", _markdown_entschaerfen(_c39.privacy_text(VERSION)))
        punkte = _c39.DSGVO_PUNKTE
    except Exception as e:
        feld.insert("end", f"PRIVACY.md nicht lesbar: {e}\n\n"
                           "Alle Daten werden lokal verarbeitet — "
                           "kein Cloud-Transfer.")
        punkte = ("Whisper: lokal", "Piper TTS: lokal", "Ollama: lokal",
                  "Kein Cloud-Transfer", "DSGVO Art. 5, 25, 32")
    teile["datenschutz"] = feld

    # Die Leiste wie in 3.9: auf einen Blick, was lokal laeuft.
    leiste = ctk.CTkFrame(eltern, fg_color=TUX_FELD, corner_radius=8)
    leiste.pack(fill="x", padx=14, pady=(6, 12))
    for punkt in punkte:
        ctk.CTkLabel(leiste, text=f"✔  {punkt}", text_color=TUX_GRUEN,
                     font=("", 13)).pack(side="left", padx=10, pady=7)


def _reiter_wartung(ctk, eltern, teile):
    _ueberschrift(ctk, eltern, "SYSTEMWARTUNG")
    ctk.CTkLabel(
        eltern, justify="left", anchor="w", text_color=TUX_TEXT_DIM,
        font=("", 14),
        text=("1.  paru -Syu          Systempakete UND AUR in einem Zug\n"
              "2.  flatpak update     Flatpaks auf den neuen Stand\n"
              "3.  flatpak uninstall  Laufzeiten weg, die keiner braucht\n"
              "4.  Zwischenspeicher   abgebrochene Downloads entfernen\n"
              "5.  paccache -r        alte Paketdateien, letzte 3 bleiben")
    ).pack(fill="x", padx=24, pady=(0, 6))

    wahl = ctk.CTkFrame(eltern, fg_color="transparent")
    wahl.pack(anchor="w", padx=14)
    teile["w_aur"] = ctk.CTkCheckBox(wahl, text="Systempakete und AUR (paru)",
                                     text_color=TUX_TEXT,
                                     fg_color=TUX_CYAN_TIEF,
                                     hover_color=TUX_CYAN, corner_radius=6)
    teile["w_flat"] = ctk.CTkCheckBox(wahl, text="Flatpaks",
                                      text_color=TUX_TEXT,
                                      fg_color=TUX_CYAN_TIEF,
                                      hover_color=TUX_CYAN, corner_radius=6)
    teile["w_aur"].select()
    teile["w_flat"].select()
    teile["w_aur"].pack(anchor="w", pady=2)
    teile["w_flat"].pack(anchor="w", pady=2)

    teile["w_ampel"] = ctk.CTkLabel(eltern, text="○  noch nicht geprueft",
                                    text_color=TUX_TEXT_DIM,
                                    font=("", 14, "bold"), anchor="w")
    teile["w_ampel"].pack(fill="x", padx=14, pady=(8, 4))

    pw_reihe = ctk.CTkFrame(eltern, fg_color="transparent")
    pw_reihe.pack(fill="x", padx=14, pady=4)
    ctk.CTkLabel(pw_reihe, text="Administrator-Passwort:",
                 text_color=TUX_TEXT, font=("", 14)).pack(side="left")
    # show="*" geht als kwarg an das Tk-Entry darunter durch. In
    # CustomTkinter 6.0.0 steht es nicht in der Signatur, wird von
    # configure() aber ausdruecklich behandelt — nachgesehen in
    # inspect.getsource(ctk.CTkEntry.configure).
    #
    # KEIN placeholder_text an diesem Feld. Gemessen am 15.10.2026 mit
    # customtkinter 6.0.0:
    #
    #     CTkEntry(show="*", placeholder_text="Passwort")  leer -> show=''
    #     CTkEntry(show="*")                               leer -> show='*'
    #
    # CustomTkinter schaltet die Maskierung ab, solange der Platzhalter
    # zu sehen ist — sonst stuenden dort Sternchen statt des Hinweises.
    # Sobald jemand tippt, schaltet es sie wieder ein; in der Messung
    # hat das auch zuverlaessig geklappt.
    #
    # Fuer ein Passwortfeld ist mir dieses Zeitfenster trotzdem zu viel.
    # Es haengt an fremdem Code, der sich mit der naechsten Fassung
    # aendern kann, und wenn das Wiedereinschalten einmal ausbleibt,
    # steht das Passwort im Klartext auf dem Bildschirm. Die
    # Beschriftung links davon sagt ohnehin, was hineingehoert — der
    # Platzhalter trug nichts bei, was diesen Preis wert waere.
    teile["w_pw"] = ctk.CTkEntry(pw_reihe, show="*", width=240,
                                 fg_color=TUX_FELD, text_color=TUX_TEXT,
                                 corner_radius=8)
    teile["w_pw"].pack(side="left", padx=10)
    ctk.CTkLabel(pw_reihe,
                 text="wird verdeckt, nicht gespeichert, nicht vorgelesen",
                 text_color=TUX_TEXT_DIM, font=("", 13)).pack(side="left")

    knopf = ctk.CTkFrame(eltern, fg_color="transparent")
    knopf.pack(anchor="w", padx=14, pady=8)
    for text in ("Nach Updates suchen", "Systemupdate starten",
                 "Im Terminal oeffnen"):
        ctk.CTkButton(knopf, text=text, corner_radius=10,
                      fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN,
                      text_color=TUX_TEXT,
                      command=lambda t=text: teile["bruecke"].melden(
                          "log", f"[{t}] — noch ohne Wirkung, siehe Reiter WARTUNG.")
                      ).pack(side="left", padx=(0, 8))

    # ── Audio-Analyse ────────────────────────────────────────────────
    # Hierher verschoben (15.10.2026). Sie gehoert zur Wartung: man
    # schaut hin, wenn etwas nicht stimmt, nicht waehrend man spricht.
    _ueberschrift(ctk, eltern, "AUDIO-ANALYSE  (SoX · aubio)")

    teile["a_ampel"] = ctk.CTkLabel(
        eltern, text="○  noch nichts gemessen",
        text_color=TUX_TEXT_DIM, font=("", 14, "bold"), anchor="w")
    teile["a_ampel"].pack(fill="x", padx=14, pady=(0, 4))

    kacheln = ctk.CTkFrame(eltern, fg_color=TUX_FELD, corner_radius=8)
    kacheln.pack(fill="x", padx=14, pady=(0, 6))
    for spalte, (schluessel, titel) in enumerate((
            ("a_spitze", "SPITZE"), ("a_rms", "EFFEKTIV"),
            ("a_hz", "TONHOEHE"), ("a_note", "NOTE"),
            ("a_schwank", "SCHWANK."))):
        kacheln.grid_columnconfigure(spalte, weight=1)
        ctk.CTkLabel(kacheln, text=titel, text_color=TUX_TEXT_DIM,
                     font=("", 11)).grid(row=0, column=spalte, pady=(6, 0))
        marke = ctk.CTkLabel(kacheln, text="—", text_color=TUX_TEXT,
                             font=("", 14, "bold"))
        marke.grid(row=1, column=spalte, pady=(0, 6))
        teile[schluessel] = marke

    aknopf = ctk.CTkFrame(eltern, fg_color="transparent")
    aknopf.pack(anchor="w", padx=14, pady=(0, 6))
    teile["a_knopf"] = ctk.CTkButton(
        aknopf, text="Letzte Aufnahme messen", corner_radius=10,
        fg_color=TUX_CYAN_TIEF, hover_color=TUX_CYAN, text_color=TUX_TEXT,
        command=lambda: _analyse_anstossen(teile))
    teile["a_knopf"].pack(side="left", padx=(0, 8))
    teile["a_tony"] = ctk.CTkButton(
        aknopf, text="In Tony oeffnen", corner_radius=10,
        fg_color=TUX_FELD, hover_color=TUX_CYAN_TIEF, text_color=TUX_TEXT,
        command=lambda: _tony_anstossen(teile))
    teile["a_tony"].pack(side="left")

    teile["w_log"] = _protokollfeld(ctk, eltern)
    teile["w_log"].insert(
        "end", "Die Systemwartung ist noch nicht angeschlossen — "
               "die Knoepfe oben schreiben nur hierher.\n")


# ──────────────────────────────────────────────────────────────────────
# 5. Nachrichten aus den Faeden
# ──────────────────────────────────────────────────────────────────────

def fenster_zeigen(teile):
    """Holt das Fenster nach vorn. Nur aus dem Hauptfaden."""
    f = teile.get("fenster")
    if f is None:
        return
    try:
        f.deiconify()
        f.lift()
        f.focus_force()
        log("GUI", "Fenster nach vorn geholt")
    except Exception as e:
        log("WARNUNG", f"Fenster liess sich nicht zeigen: {e}")


def empfang_bauen(teile):
    """Die einzige Stelle, die Widgets anfasst — immer im Hauptfaden."""
    ampel_farbe = {"gruen": TUX_GRUEN, "gelb": TUX_ORANGE, "rot": TUX_ROT}

    def empfang(was, werte):
        if was == "status":
            text, zustand = (list(werte) + ["gelb"])[:2]
            teile["status"].configure(
                text=f"●  {text}",
                text_color=ampel_farbe.get(zustand, TUX_TEXT_DIM))
            # Dieselbe Ampel auch in die Leiste. Hier, damit es genau
            # EINE Stelle gibt, an der der Zustand gesetzt wird —
            # sonst laufen Fenster und Symbol irgendwann auseinander.
            tray_ampel(teile, {"gruen": "aktiv", "gelb": "pausiert",
                               "rot": "fehler"}.get(zustand, "aktiv"), text)
        elif was == "erkannt":
            teile["erkannt"].insert("end", werte[0] + "\n")
            teile["erkannt"].see("end")
        elif was == "log":
            teile["w_log"].insert("end", werte[0] + "\n")
            teile["w_log"].see("end")
        elif was == "verlauf":
            teile["verlauf"].insert("end", werte[0] + "\n")
            teile["verlauf"].see("end")
        elif was == "ampel":
            text, zustand = (list(werte) + ["gelb"])[:2]
            teile["w_ampel"].configure(
                text=f"●  {text}",
                text_color=ampel_farbe.get(zustand, TUX_TEXT_DIM))
        elif was == "uhr":
            teile["fuss_datum"].configure(text=werte[0])
            if len(werte) > 1 and werte[1]:
                teile["fuss_cpu"].configure(text=werte[1])
        elif was == "prozesse":
            teile["offen"].configure(text=werte[0] or "—")
        elif was == "analyse_lauf":
            teile["a_ampel"].configure(text=f"●  messe {werte[0]} ...",
                                       text_color=TUX_ORANGE)
            teile["a_knopf"].configure(state="disabled")
        elif was == "analyse_fehler":
            teile["a_ampel"].configure(text=f"●  {werte[0]}",
                                       text_color=TUX_ROT)
            teile["a_knopf"].configure(state="normal")
            teile["verlauf"].insert("end", werte[0] + "\n")
            teile["verlauf"].see("end")
        elif was == "tray_zeigen":
            fenster_zeigen(teile)
        elif was == "tray_start":
            adapter = teile.get("loop_gui")
            if adapter is None:
                log("GUI", "Tray: Start — Sprach-Loop wird geladen")
                sprachloop_starten(teile)
            else:
                adapter.running = True
                adapter._write_control(True)
                log("GUI", "Tray: Start")
            tray_ampel(teile, "aktiv", "hoert zu")
            teile["l_knopf"].configure(text="■  Erkennung anhalten")
        elif was == "tray_pause":
            # Pause = Ruhe-Modus: der Loop laeuft weiter und schlaeft.
            # Ihn hart zu beenden waere mitten in einer Aufnahme, und
            # das Mikrofon bliebe belegt.
            adapter = teile.get("loop_gui")
            if adapter is not None:
                adapter.running = False
                adapter._write_control(False)
            log("GUI", "Tray: Pause (Ruhe-Modus)")
            tray_ampel(teile, "pausiert", "pausiert")
            teile["l_knopf"].configure(text="▶  Erkennung starten")
        elif was == "tray_stopp":
            adapter = teile.get("loop_gui")
            if adapter is not None:
                adapter.running = False
                adapter._write_control(False)
            log("GUI", "Tray: Stopp — Erkennung aus")
            tray_ampel(teile, "gestoppt", "Erkennung aus")
            teile["l_knopf"].configure(text="▶  Erkennung starten")
        elif was == "tray_musik":
            fenster_zeigen(teile)
            try:
                teile["tabs"].set(REITER[5])
            except Exception:
                pass
        elif was == "tray_beenden":
            log("START", "Beenden ueber das Leistensymbol")
            teile["beenden"]()
        elif was == "einstellungen":
            geraete, werte_cfg = werte[0], werte[1]
            teile["e_geraete"] = geraete
            namen = [n for _i, n in geraete] or ["(keine gefunden)"]
            teile["e_mikro"].configure(values=namen)
            gewaehlt = werte_cfg.get("audio_device_name") or ""
            teile["e_mikro"].set(gewaehlt if gewaehlt in namen else namen[0])
            teile["e_mikro_info"].configure(
                text=(f"Eingestellt: {werte_cfg.get('audio_quelle') or '(automatisch)'}"
                      f"   ·   {len(geraete)} Geraet(e) gefunden"),
                text_color=TUX_TEXT)
            teile["e_sprache"].set(werte_cfg.get("sprache", "auto"))
            teile["e_tempo"].set(werte_cfg.get("sprechtempo", "normal"))
            _frage = leerlauf_frage_text(
                werte_cfg.get("leerlauf_frage_s", 60))
            if teile.get("e_leerlauf_frage") is not None:
                if _frage not in LEERLAUF_FRAGE_WAHL:
                    teile["e_leerlauf_frage"].configure(
                        values=list(LEERLAUF_FRAGE_WAHL) + [_frage])
                teile["e_leerlauf_frage"].set(_frage)
            _leer = leerlauf_text(werte_cfg.get("leerlauf_ende_s", 0))
            if _leer not in LEERLAUF_WAHL:
                # Ein von Hand eingetragener Zwischenwert: in die Liste
                # aufnehmen, statt ihn beim naechsten Klick zu verlieren.
                teile["e_leerlauf"].configure(
                    values=[_leer] + list(LEERLAUF_WAHL))
            teile["e_leerlauf"].set(_leer)
            if werte_cfg.get("hotword_aktiv"):
                teile["e_hotword"].select()
            else:
                teile["e_hotword"].deselect()
            _hv = werte_cfg.get("hotword_varianten") or []          # Prompt 05 Teil 2
            teile["e_hw_varianten"].configure(
                text="Meine Varianten: " + (", ".join(_hv) if _hv else "keine"))
        elif was == "hw_varianten":                                   # Prompt 05 Teil 2
            _hv = list(werte[0] or [])
            teile["e_hw_varianten"].configure(
                text="Meine Varianten: " + (", ".join(_hv) if _hv else "keine"))
            teile["e_hw_neu"].delete(0, "end")
            # .get() mit Standard True: fehlt der Schluessel in einer
            # alten config.json, steht das Haekchen trotzdem richtig.
            if werte_cfg.get("startansage", True):
                teile["e_startansage"].select()
            else:
                teile["e_startansage"].deselect()
            if werte_cfg.get("protokoll_ausfuehrlich", False):
                teile["e_protokoll"].select()
            else:
                teile["e_protokoll"].deselect()
            if werte_cfg.get("audio_quelle"):
                teile["kopf_mikrofon"].configure(
                    text=werte_cfg["audio_quelle"])
        elif was == "e_stand":
            teile["e_stand"].configure(
                text=werte[0],
                text_color={"gruen": TUX_GRUEN,
                            "rot": TUX_ROT}.get(
                    werte[1] if len(werte) > 1 else "", TUX_TEXT_DIM))
        elif was == "pruefung":
            teile["verlauf"].insert("end", f"System: {werte[0]}\n")
            teile["verlauf"].see("end")
        elif was == "webui":
            # Gefragt am 19.10.2026: "was bringt ein Link, wenn er
            # physisch nicht da ist?" Richtig — ein Text, der aussieht
            # wie ein Link und auf den man nicht klicken kann, ist
            # keiner. Jetzt oeffnet ein Klick den Browser, und der
            # Zeiger wird zur Hand.
            if werte[0]:
                teile["fuss_copyright"].configure(
                    text="(c) Heiko Schaefer @ comtux.app   ·   "
                         "Monitor: localhost:7080  ⧉",
                    cursor="hand2")
                teile["fuss_copyright"].bind(
                    "<Button-1>", lambda _e: _monitor_oeffnen())
        elif was == "kopf_mikro":
            teile["kopf_mikrofon"].configure(text=werte[0])
        elif was == "kopf_version":                   # Hauptauftrag 6: Kern-Version sichtbar
            teile["kopf_comtux"].configure(text=f"v{VERSION} · Kern {werte[0]}")
        elif was == "loop_status":
            text, farbe = werte[0], (werte[1] if len(werte) > 1 else "#00ff00")
            teile["status"].configure(text=f"●  {text}", text_color=farbe)

            # Die Ampel folgt dem SCHALTER, nicht der Textfarbe.
            #
            # Gemeldet am 23.10.2026: "die Ampel schaltet viel zu
            # schnell auf Zuhoeren und nicht Zuhoeren". Im Protokoll
            # stand es im Zehn-Sekunden-Takt:
            #
            #   15:48:01  Tray: Start           -> Ampel: aktiv
            #   15:48:11  Warte auf Hotword...  -> Ampel: pausiert
            #   15:48:17  Tray: Start           -> Ampel: aktiv
            #   15:48:25  Warte auf Hotword...  -> Ampel: pausiert
            #
            # Uebersetzt wurde bis dahin die FARBE des Statustextes, und
            # "Warte auf Hotword..." kommt in Orange (#ff9900) wie eine
            # Pause. Dabei ist das der normale Hoerzustand: COMTUX
            # lauscht auf das Weckwort. Der Loop setzt diesen Status
            # alle paar Sekunden neu — und zog damit jedes Mal die
            # Ampel um, auch direkt nachdem Heiko im Tray auf Start
            # gedrueckt hatte.
            #
            # Der Lauf-Zustand steht am Adapter: running sagt, ob
            # COMTUX zuhoert. Nur ein echter Fehler (rot) sticht das.
            adapter = teile.get("loop_gui")
            if farbe == "#ff4444":
                zustand = "fehler"
            elif adapter is not None and not adapter.running:
                zustand = "pausiert"
            else:
                zustand = "aktiv"
            tray_ampel(teile, zustand, text)
        elif was == "loop_erkannt":
            # Nichts tun. Der Satz kommt gleich noch einmal als
            # loop_log, dort mit Zeichen davor (↺ gehoert, ✎ Befehl,
            # ♪ Musik, ? unsicher). Beides anzuzeigen hiesse, jeden
            # Satz doppelt ins selbe Feld zu schreiben.
            # Hauptauftrag 4 (11.11.2026): bis 4.0.41 verworfen — jetzt in
            # die GEHOERT-Zeile, nicht ins ERKANNT-Feld (kein Doppel).
            # pass
            teile["gehoert"].configure(text=str(werte[0])[:160] or "—",
                                       text_color=TUX_TEXT_DIM)
        elif was == "loop_log":
            # Nur die Fenster-Anzeige wird gefiltert: diese drei
            # Zeilentypen sind Terminal-Protokoll, keine Mitteilung an
            # den Nutzer — "Warte auf Hotword..." oben zeigt denselben
            # Zustand schon ueber die Statuszeile. comtux_kern.py,
            # Hotword-Logik, Schwellen und Ansagetexte bleiben
            # unveraendert; die Zeilen werden dort weiter erzeugt und
            # stehen weiter im Terminal.
            zeile = str(werte[0])
            # Hauptauftrag 4: Lauschphase und Unsicheres in die GEHOERT-Zeile.
            # if (zeile.startswith("↺ ") or zeile.startswith("? unsicher (")
            #         or zeile == "Hotword erkannt — aktiv"):
            #     pass
            if zeile.startswith("↺ "):
                teile["gehoert"].configure(text=zeile[2:][:160], text_color=TUX_TEXT_DIM)
            elif zeile.startswith("? unsicher (") or zeile.startswith("? Weckwort? "):
                teile["gehoert"].configure(text=zeile[2:][:160], text_color=TUX_ORANGE)
            elif zeile == "Hotword erkannt — aktiv":
                pass
            else:
                teile["verlauf"].insert("end", zeile + "\n")
                teile["verlauf"].see("end")
        elif was == "loop_pegel":
            # Derselbe Weg wie beim Stimmgeraet, nur eine andere
            # Quelle: der Sprach-Loop misst den RMS ohnehin, um zu
            # leise Aufnahmen zu verwerfen. Faktor 3 wie dort, damit
            # die Skala zwischen beiden Quellen gleich aussieht.
            _pegel_zeichnen(teile, float(werte[0]) * 3.0)
        elif was == "erkennung":                    # Hauptauftrag 4
            text, regler, art, satz, aktion, ziel, quelle, qual, qwort = (list(werte) + [""] * 9)[:9]
            teile["erk_text"].configure(text=text)
            if qual:                                          # Hauptauftrag 6
                teile["erk_qual"].configure(
                    text=qual, text_color={"gut": TUX_GRUEN, "knapp": TUX_ORANGE,
                                           "schlecht": TUX_ROT}.get(qwort, TUX_TEXT_DIM))
            # Heikos Test 11.11.2026 22:49-23:11: Kopfzeile sagte "papalook", der Loop
            # hoerte auf SM7dB. Die Kopfzeile kam nur aus dem Speichern im Reiter,
            # nie aus dem, was wirklich laeuft. Jetzt folgt sie dem Kern.
            if quelle and teile["kopf_mikrofon"].cget("text") != quelle:
                teile["kopf_mikrofon"].configure(text=quelle)
            if not teile.get("erk_init"):
                teile["erk_init"] = True
                teile["erk_regler"].set(int(regler))
                teile["erk_regler_wert"].configure(text=str(int(regler)))
                if art:
                    teile["erk_art"].set(art)
            if satz:
                teile["hilfe_text"].configure(
                    text=satz, text_color=TUX_GRUEN if aktion == "ok" else TUX_ORANGE)
            else:
                teile["hilfe_text"].configure(text="Kein Befund.", text_color=TUX_TEXT_DIM)
            ausfuehrbar = aktion in ("entstummen", "profil_neu", "link_loesen", "quellenwahl")
            teile["hilfe_aktion"] = (aktion if ausfuehrbar else "", ziel)
            teile["hilfe_knopf"].configure(state="normal" if ausfuehrbar else "disabled")
        elif was == "hilfe_ergebnis":               # Hauptauftrag 4
            teile["hilfe_text"].configure(
                text=str(werte[0]),
                text_color={"gruen": TUX_GRUEN, "rot": TUX_ROT,
                            "gelb": TUX_ORANGE}.get(werte[1] if len(werte) > 1 else "", TUX_TEXT))
        elif was == "loop_schalter":
            teile["l_knopf"].configure(
                text=("■  Erkennung anhalten" if werte[0]
                      else "▶  Erkennung starten"))
        elif was == "loop_fehler":
            teile["status"].configure(text=f"●  Sprach-Loop: {werte[0]}",
                                      text_color=TUX_ROT)
            tray_ampel(teile, "fehler", "Sprach-Loop gestoert")
            teile["l_knopf"].configure(text="▶  Erkennung starten")
        elif was == "befehle":
            teile["b_daten"], teile["b_rubriken"] = werte[0], werte[1]
            _befehle_zeigen(teile)
        elif was == "befehle_fehler":
            teile["b_kopf"].configure(
                text=f"comtux_kern.py liess sich nicht laden: {werte[0]}",
                text_color=TUX_ROT)
            teile["befehle"].delete("1.0", "end")
            teile["befehle"].insert("end", werte[0] + "\n")
        elif was == "tuner_an":
            teile["m_cent"].configure(text="hoere zu ...",
                                      text_color=TUX_ORANGE)
            _skala_zeichnen(teile)
            tray_ampel(teile, "aktiv", "Stimmgeraet hoert zu")
        elif was == "tuner_aus":
            tray_ampel(teile, "pausiert", "Stimmgeraet angehalten")
            teile["m_note"].configure(text="—", text_color=TUX_TEXT)
            teile["m_cent"].configure(text="angehalten",
                                      text_color=TUX_TEXT_DIM)
            teile["m_knopf"].configure(text="▶  Stimmgeraet starten")
        elif was == "tuner_fehler":
            teile["m_cent"].configure(text=werte[0], text_color=TUX_ROT)
            teile["m_knopf"].configure(text="▶  Stimmgeraet starten")
            tray_ampel(teile, "fehler", "Mikrofon gestoert")
        elif was == "tuner_wert":
            hz, rms, befund, bild = werte
            if befund and befund.get("saite"):
                teile["m_note"].configure(
                    text=befund["note"],
                    text_color=(TUX_GRUEN if befund["gestimmt"]
                                else TUX_TEXT))
                teile["m_cent"].configure(
                    text=f"Saite {befund['saite']} · {hz:.1f} Hz · "
                         f"{befund['cent']:+.0f} Cent {befund['richtung']}",
                    text_color=(TUX_GRUEN if befund["gestimmt"]
                                else TUX_ORANGE))
                _skala_zeichnen(teile, befund["cent"])
            else:
                teile["m_note"].configure(text="—", text_color=TUX_TEXT_DIM)
                teile["m_cent"].configure(text=f"kein Ton (RMS {rms:.4f})",
                                          text_color=TUX_TEXT_DIM)
                _skala_zeichnen(teile)
            _spektrogramm_zeichnen(teile, bild)
            # Der Tuner misst dauernd — damit hat der Hauptreiter eine
            # LEBENDE Pegelanzeige, ohne dafuer selbst aufzunehmen.
            _pegel_zeichnen(teile, float(rms) * 3.0)
        elif was == "analyse_fertig":
            ergebnis, text = werte[0], werte[1]
            kw = ergebnis.get("kennwerte", {})
            z  = ergebnis.get("zusammen", {})
            teile["a_spitze"].configure(text=f"{kw.get('spitze', 0):.3f}")
            teile["a_rms"].configure(text=f"{kw.get('rms', 0):.3f}")
            if z.get("punkte"):
                teile["a_hz"].configure(text=f"{z['median_hz']:.0f} Hz")
                teile["a_note"].configure(
                    text=f"{z['note']} {z['cent']:+.0f}¢")
                teile["a_schwank"].configure(
                    text=f"{z['schwankung_cent']:.0f}¢")
            else:
                for k in ("a_hz", "a_note", "a_schwank"):
                    teile[k].configure(text="—")
            teile["a_ampel"].configure(
                text=f"●  {ergebnis.get('pegel_satz', '')}",
                text_color=ampel_farbe.get(ergebnis.get("ampel"),
                                           TUX_TEXT_DIM))
            # Dieselbe Messung speist die schlanke Ampel im Hauptreiter.
            _pegel_zeichnen(teile, float(kw.get("spitze", 0.0)))
            teile["a_knopf"].configure(state="normal")
            teile["verlauf"].insert("end", text + "\n\n")
            teile["verlauf"].see("end")

    return empfang


# ──────────────────────────────────────────────────────────────────────
# Audio-Analyse im Hintergrund
# ──────────────────────────────────────────────────────────────────────

def analyse_faden(bruecke, datei):
    """Misst eine Aufnahme und meldet das Ergebnis — in einem Faden.

    Was hier passiert, dauert: sox liest die Datei einmal durch,
    aubiopitch rechnet ueber jeden Block eine Autokorrelation. Bei einer
    Minute Aufnahme sind das schnell einige Sekunden. Im Hauptfaden
    waere die Oberflaeche so lange tot, und zwar genau in dem Moment,
    in dem jemand auf das Ergebnis schaut.

    Dieser Faden fasst — wie der Uhrfaden — KEIN Widget an. Er legt
    fertige Nachrichten in die Warteschlange; gezeichnet wird im
    Hauptfaden.
    """
    try:
        import comtux_analyse as ca
    except ImportError as e:
        bruecke.melden("analyse_fehler", f"comtux_analyse fehlt: {e}")
        return

    log("ANALYSE", f"starte Messung: {os.path.basename(datei)}")
    bruecke.melden("analyse_lauf", os.path.basename(datei))
    fehlt = ca.fehlende_werkzeuge()
    if fehlt:
        bruecke.melden("analyse_fehler", fehlt)
        return
    try:
        ergebnis = ca.vollanalyse(datei)
    except Exception as e:                  # ein Messfehler darf die
        bruecke.melden("analyse_fehler", str(e))   # Oberflaeche nicht
        return                                     # mitnehmen
    # EINE Nachricht mit allem drin, statt vieler kleiner. So kann die
    # Anzeige nicht halb aktualisiert dastehen, wenn dazwischen etwas
    # schiefgeht.
    kw = ergebnis.get("kennwerte", {})
    z = ergebnis.get("zusammen", {})
    log("ANALYSE", f"Spitze {kw.get('spitze', 0):.4f}  "
                   f"RMS {kw.get('rms', 0):.4f}  "
                   f"{kw.get('dauer_s', 0):.2f}s  "
                   f"Ampel {ergebnis.get('ampel')}")
    if z.get("punkte"):
        log("ANALYSE", f"Tonhoehe {z['median_hz']:.1f} Hz = {z['note']} "
                       f"({z['cent']:+.0f} Cent), {z['punkte']} Punkte")
    bruecke.melden("analyse_fertig", ergebnis, ca.bericht(ergebnis))


# ──────────────────────────────────────────────────────────────────────
# Systray mit Ampel
# ──────────────────────────────────────────────────────────────────────
#
# Angemerkt am 15.10.2026: "das Systray in KDE 6 fehlt auch, mit
# Ampel-Logik — bisher habe ich das noch nirgends gesehen, das gab es
# auch schon mal."
#
# Stimmt. In 3.9 gibt es das seit dem 13.10.2026 (setup_tray,
# _make_tray_image, TRAY_AMPEL), im Prototyp war es noch nicht drin.
# Die Farben und die drei Zustaende sind von dort uebernommen, damit
# man nicht zwei Farblehren im Kopf behalten muss:
#
#     gruen    hoert zu
#     orange   pausiert
#     rot      Mikrofon gestoert
#
# WARUM DAS SYMBOL UEBERHAUPT
#
#   Ein Fenster liegt irgendwo, oft hinter anderen oder auf einer
#   anderen Arbeitsflaeche. Die Leiste ist auf jeder zu sehen. Das
#   Symbol beantwortet die Frage "laeuft er noch?", der Punkt darauf
#   die wichtigere: "hoert er auch wirklich zu?"
#
# ZU KDE 6
#
#   KDE 6 ist reines Wayland und kennt keine X11-Einbettung mehr.
#   pystray meldet das Symbol darum als StatusNotifierItem an — das
#   ist der Weg, den Plasma 6 erwartet. In 3.9 war der Umstieg darauf
#   der Grund, warum der Dialog "xembedsniproxy moechte Eingabegeraete
#   steuern" verschwunden ist.
#
# Faellt pystray oder Pillow aus, laeuft alles Uebrige weiter: ein
# fehlendes Symbol in der Leiste ist kein Grund, das Programm nicht zu
# starten.

# Die Ampel. Dieselben Farben wie in 3.9 (TRAY_AMPEL dort), damit man
# nicht zwei Farblehren im Kopf behalten muss.
#
#     gruen    hoert zu
#     orange   pausiert (Ruhe-Modus)
#     grau     gestoppt — Erkennung aus, Programm laeuft
#     rot      Fehler, etwa ein stummes Mikrofon
TRAY_AMPEL = {
    "aktiv":     (16, 185, 129, 255),
    "pausiert":  (255, 153, 0, 255),
    "gestoppt":  (120, 120, 120, 255),
    "fehler":    (255, 68, 68, 255),
}
# Der Text am Leistensymbol — NUR latin-1-faehige Zeichen.
#
# Gemessen am 15.10.2026: mit einem Gedankenstrich (U+2014) scheiterte
# die Anmeldung still und das Symbol fehlte ganz —
#
#     'latin-1' codec can't encode character '\u2014' in position 13
#
# pystray faellt hier auf den X11-Weg zurueck (pystray._xorg), und der
# kodiert Fensternamen nach alter X-Sitte als latin-1. Ein einfacher
# Bindestrich tut dasselbe und laeuft ueberall.
TRAY_TEXT = {
    "aktiv":    f"COMTUX {VERSION} - hoert zu",
    "pausiert": f"COMTUX {VERSION} - pausiert (Ruhe-Modus)",
    "gestoppt": f"COMTUX {VERSION} - Erkennung aus",
    "fehler":   f"COMTUX {VERSION} - Mikrofon gestoert",
}
# Wo das Logo gesucht wird — PROJEKT zuerst.
#
# Bis zum 15.10.2026 lag es nur unter ~/.local/share/comtux/, und dort
# landete es durch einen Download von tuxhs.de. Drei Nachteile: es
# haengt an einer Webseite, ein Zwischenspeicher wird geleert, und ein
# Programm, das mit "alles lokal, ohne Cloud" wirbt, sollte beim Start
# keine Datei aus dem Netz holen.
#
# Jetzt liegt es als assets/comtux_logo_rund.png im Repository. Der
# alte Pfad bleibt als zweite Wahl stehen — wer eine aeltere
# Installation hat, soll sein Logo behalten.
_HIER = os.path.dirname(os.path.abspath(__file__))
LOGO_PFADE = (
    os.path.join(_HIER, "assets", "comtux_logo_rund.png"),
    os.path.expanduser("~/.local/share/comtux/logo_main.png"),
    os.path.join(_HIER, "comtux_logo.png"),
)


def logo_pfad() -> str:
    """Der erste Logopfad, der wirklich existiert. '' wenn keiner."""
    for pfad in LOGO_PFADE:
        if os.path.exists(pfad):
            return pfad
    return ""


LOGO_DATEI = logo_pfad()


def gi_bereitstellen() -> str:
    """Macht python-gobject sichtbar, damit pystray den SNI-Weg nimmt.

    -> der Name des Hintergrunds, den pystray danach waehlt.

    DAS IST DIE URSACHE DER UNSCHARFEN DARSTELLUNG
    ------------------------------------------------
    Gemessen am 15.10.2026 auf diesem Rechner:

        XDG_SESSION_TYPE    wayland
        XDG_CURRENT_DESKTOP KDE
        pystray nimmt       pystray._xorg        <- falsch

    Der _xorg-Weg legt ein kleines X11-Fenster an und laesst es in die
    Leiste einbetten (XEmbed). Unter Wayland laeuft das ueber XWayland
    und wird von xembedsniproxy weitergereicht — dabei wird das Bild
    skaliert, und genau davon kommt die Unschaerfe neben der Uhr.
    Plasma 6 erwartet stattdessen ein StatusNotifierItem.

    pystray kann das (pystray._appindicator), braucht dafuer aber
    python-gobject. Das liegt im System (gi 3.58.0, AyatanaAppIndicator3
    vorhanden), nur nicht im venv — der ist mit
    "include-system-site-packages = false" angelegt.

    Darum wird das Systemverzeichnis ANGEHAENGT, nicht vorangestellt:
    bei allem, was es doppelt gibt, gewinnt weiter der venv. Nur was
    dort fehlt — gi — kommt von aussen dazu.

        vorher   pystray._xorg
        nachher  pystray._appindicator
    """
    try:
        import gi                                           # noqa: F401
    except ImportError:
        import glob
        muster = f"/usr/lib/python3.{sys.version_info.minor}/site-packages"
        for pfad in sorted(glob.glob(muster)):
            if os.path.isdir(pfad) and pfad not in sys.path:
                sys.path.append(pfad)
        try:
            import gi                                       # noqa: F401
            log("GUI", f"python-gobject aus dem System nachgeladen "
                       f"(gi {gi.__version__}) — fuer den "
                       f"StatusNotifierItem-Weg von Plasma")
        except ImportError:
            log("WARNUNG", "python-gobject fehlt — das Leistensymbol "
                           "laeuft ueber XWayland und wird unscharf. "
                           "Abhilfe: sudo pacman -S python-gobject "
                           "libayatana-appindicator")
            return ""
    try:
        import pystray
        return pystray.Icon.__module__
    except ImportError:
        return ""


def tray_bild(zustand="aktiv", groesse: int = 128):
    """Das Leistensymbol mit Ampelpunkt. -> Pillow-Bild oder None.

    Gezeichnet wird in 128 Pixeln, nicht in 64. Die Leiste verkleinert
    selbst auf ihre Hoehe (meist 22 bis 48), und Verkleinern sieht
    immer besser aus als Vergroessern. Der Ampelpunkt waechst mit, statt
    bei jeder Groesse neu geraten zu werden.
    """
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        log("WARNUNG", "Pillow fehlt — kein Leistensymbol")
        return None

    bild = None
    pfad = logo_pfad()
    # Rechte ausdruecklich pruefen. os.path.exists() sagt nur, DASS die
    # Datei da ist — nicht, ob sie sich lesen laesst. Eine Datei mit
    # falschen Rechten faellt sonst erst beim Oeffnen auf, und zwar als
    # Ausnahme mitten im Aufbau.
    if pfad and not os.access(pfad, os.R_OK):
        log("WARNUNG", f"Logo nicht lesbar (Rechte): {pfad}")
        pfad = ""
    try:
        if pfad:
            bild = Image.open(pfad).convert("RGBA")
            if bild.size != (groesse, groesse):
                bild = bild.resize((groesse, groesse), Image.LANCZOS)
    except (OSError, ValueError) as e:
        log("WARNUNG", f"Logo {os.path.basename(pfad or '?')}: {e}")
        bild = None
    if bild is None:
        bild = Image.new("RGBA", (groesse, groesse), (0, 0, 0, 0))
        d = ImageDraw.Draw(bild)
        rand = groesse // 32
        d.ellipse([rand, rand, groesse - rand, groesse - rand],
                  fill=(11, 15, 25, 255))
        d.ellipse([rand * 2, rand * 2, groesse - rand * 2,
                   groesse - rand * 2],
                  outline=(0, 255, 204, 255), width=max(2, groesse // 16))

    d = ImageDraw.Draw(bild)
    farbe = TRAY_AMPEL.get(zustand, TRAY_AMPEL["aktiv"])
    # Der Ampelpunkt unten rechts, mit dunklem Rand — ohne den
    # verschwindet er auf einem hellen Teil des Logos.
    p = groesse
    d.ellipse([p * 0.62, p * 0.62, p * 0.99, p * 0.99],
              fill=(11, 15, 25, 255))
    d.ellipse([p * 0.67, p * 0.67, p * 0.94, p * 0.94], fill=farbe)
    return bild


def tray_starten(teile, fenster):
    """Haengt das Symbol in die Leiste. -> Symbol oder None.

    Das Menue bietet Start, Pause und Stopp — dieselben drei Zustaende
    wie die Ampel. pystray ruft die Eintraege in SEINEM Faden auf; sie
    duerfen darum kein Widget anfassen, sondern melden ueber dieselbe
    Bruecke wie alles andere.
    """
    hintergrund = gi_bereitstellen()
    try:
        import pystray
    except ImportError:
        log("WARNUNG", "pystray fehlt — kein Symbol in der Leiste "
                       "(pip install pystray)")
        return None
    except Exception as e:
        log("WARNUNG", f"pystray nicht nutzbar: {e}")
        return None

    bild = tray_bild("aktiv")
    if bild is None:
        return None

    def zeigen(_symbol=None, _punkt=None):
        teile["bruecke"].melden("tray_zeigen")

    def starten(_symbol=None, _punkt=None):
        teile["bruecke"].melden("tray_start")

    def pausieren(_symbol=None, _punkt=None):
        teile["bruecke"].melden("tray_pause")

    def stoppen(_symbol=None, _punkt=None):
        teile["bruecke"].melden("tray_stopp")

    def stimmgeraet(_symbol=None, _punkt=None):
        teile["bruecke"].melden("tray_musik")

    def beenden(symbol=None, _punkt=None):
        teile["bruecke"].melden("tray_beenden")
        try:
            symbol.stop()
        except Exception:
            pass

    # Haken am aktuellen Zustand: so sieht man im Menue, was gerade
    # gilt, ohne das Fenster zu oeffnen.
    def _ist(zustand):
        return lambda _i: teile.get("tray_zustand") == zustand

    menue = pystray.Menu(
        pystray.MenuItem("COMTUX anzeigen", zeigen, default=True),
        pystray.MenuItem(lambda _i: teile.get("tray_lage", "Zustand: —"),
                         zeigen, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Start — zuhoeren", starten,
                         checked=_ist("aktiv"), radio=True),
        pystray.MenuItem("Pause — Ruhe-Modus", pausieren,
                         checked=_ist("pausiert"), radio=True),
        pystray.MenuItem("Stopp — Erkennung aus", stoppen,
                         checked=_ist("gestoppt"), radio=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Stimmgeraet", stimmgeraet),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Beenden", beenden),
    )
    try:
        symbol = pystray.Icon("comtux4", bild, TRAY_TEXT["aktiv"], menue)
        teile["tray"] = symbol
        teile["tray_zustand"] = "aktiv"
        teile["tray_lage"] = "Zustand: hoert zu"
        threading.Thread(target=symbol.run, name="comtux-tray",
                         daemon=True).start()
    except Exception as e:
        log("WARNUNG", f"Leistensymbol nicht moeglich: {e}")
        return None

    scharf = hintergrund.endswith("_appindicator")
    log("GUI", f"Systray ueber {hintergrund or '?'} "
               f"({'StatusNotifierItem — scharf' if scharf else 'XEmbed/XWayland — unscharf'})")
    return symbol


def tray_ampel(teile, zustand: str, text: str = "") -> None:
    """Setzt die Ampel am Leistensymbol. Aus jedem Faden aufrufbar."""
    symbol = teile.get("tray")
    if symbol is None or teile.get("tray_zustand") == zustand:
        return
    teile["tray_zustand"] = zustand
    teile["tray_lage"] = f"Zustand: {text or zustand}"
    try:
        symbol.icon = tray_bild(zustand)
        # Das Menue neu zeichnen lassen, damit der Haken wandert.
        try:
            symbol.update_menu()
        except Exception:
            pass
        symbol.title = TRAY_TEXT.get(zustand, TRAY_TEXT["aktiv"])
        log("GUI", f"Ampel: {zustand}" + (f" ({text})" if text else ""))
    except Exception as e:
        log("WARNUNG", f"Ampel liess sich nicht setzen: {e}")


# ══════════════════════════════════════════════════════════════════════
# Der echte Sprach-Loop aus 3.9
# ══════════════════════════════════════════════════════════════════════
#
# WARUM WIEDERVERWENDET UND NICHT KOPIERT
#
#   audio_loop() in comtux_kern.py ist 1450 Zeilen lang. Darin stecken
#   zwei Aufnahmewege, Hotword, Konfidenzschranken, Halluzinationsfilter,
#   Fremdsprachenerkennung, Mikrofonwechsel im Betrieb, Musik-Modus,
#   Ruhe-Modus, Leerlauf-Abschaltung und die Anbindung an Ollama.
#
#   Das abzuschreiben hiesse, zwei Fassungen zu pflegen. Beim ersten
#   Fehler, der nur in einer behoben wird, laufen sie auseinander — und
#   die Woche vom 13. bis 15.10.2026 hat gezeigt, wie viele Fehler in
#   genau diesem Code stecken und wie teuer jeder einzelne war.
#
#   Darum: der Loop bleibt, wo er ist. 4.0 gibt ihm nur eine andere
#   Oberflaeche.
#
# WIE DAS GEHT — DIE SCHNITTSTELLE IST KLEIN
#
#   Nachgemessen am 15.10.2026: audio_loop() fasst am gui-Objekt genau
#   SIEBEN Dinge an.
#
#       set_status(text, farbe)     Zustandszeile
#       set_recognized(text)        erkannter Satz
#       add_log(text)               Verlauf
#       refresh_toggle_button()     Knopfbeschriftung
#       running                     laeuft die Erkennung?
#       _control_file               Pfad fuer den Web-Schalter
#       _write_control(an)          diesen Pfad schreiben
#
#   Mehr nicht. Ein Adapter, der diese sieben bedient und alles in die
#   Bruecke schiebt, reicht vollstaendig.
#
#   gui_spaeter() fragt vorher "ist_tk". Steht das auf False, ruft es
#   direkt auf — und unsere Methoden tun nichts, als eine Nachricht in
#   die Warteschlange zu legen. Das ist aus jedem Faden sicher.


class LoopGui:
    """Was audio_loop() fuer eine Oberflaeche haelt.

    Kein einziges Widget. Jede Methode legt eine Nachricht in die
    Bruecke; gezeichnet wird im Hauptfaden, wie bei allem anderen auch.
    """

    # gui_spaeter() prueft das: False heisst "ruf mich direkt auf".
    # Richtig so — unsere Methoden sind threadsicher, die
    # Tk-Warteschlange von 3.9 waere hier die zweite Schlange neben
    # unserer eigenen.
    ist_tk = False

    def __init__(self, bruecke, steuerdatei: str, publisher=None):
        self.bruecke = bruecke
        # Web-Monitor: derselbe StatusPublisher wie in HeadlessGUI. Ohne
        # ihn schrieb 4.0 seit dem 19.10.2026 keine comtux_status.json
        # mehr — der Web-Monitor zeigte einen eingefrorenen Stand
        # (Fund 07.11.2026). Alles, was die Oberflaeche bekommt, geht
        # ab jetzt auch dorthin.
        self.publisher = publisher
        self.running = True
        self._control_file = steuerdatei
        self._tray_icon = None          # tray_zustand_setzen() prueft das
        self.master = None

    # ── was audio_loop() ruft ────────────────────────────────────────
    def set_status(self, text, farbe="#00ff00"):
        self.bruecke.melden("loop_status", str(text), str(farbe))
        if self.publisher:
            self.publisher.set_running(self.running)
            self.publisher.set_status(str(text), str(farbe))

    def set_recognized(self, text):
        self.bruecke.melden("loop_erkannt", str(text))
        if self.publisher:
            self.publisher.set_recognized(str(text))

    def add_log(self, text):
        self.bruecke.melden("loop_log", str(text))
        if self.publisher:
            self.publisher.add_log(str(text))

    def refresh_toggle_button(self):
        self.bruecke.melden("loop_schalter", bool(self.running))
        if self.publisher:
            self.publisher.set_running(bool(self.running))

    def set_pegel(self, rms):
        """Wie laut es gerade ist — vom Sprach-Loop, nicht vom Tuner.

        Bis zum 19.10.2026 speiste nur das Stimmgeraet die Anzeige. Lief
        das nicht, stand dort "kein Signal", auch bei voll aufgedrehtem
        Mikrofon und laufender Erkennung.
        """
        self.bruecke.melden("loop_pegel", float(rms))

    def _write_control(self, an: bool):
        """Den Lauf-Zustand fuer die Web-UI ablegen.

        Dieselbe Datei wie in 3.9 — damit der Schalter im Browser auch
        unter 4.0 wirkt und beide Fassungen sich nicht in die Quere
        kommen.
        """
        try:
            os.makedirs(os.path.dirname(self._control_file), exist_ok=True)
            vorlaeufig = self._control_file + ".tmp"
            with open(vorlaeufig, "w", encoding="utf-8") as f:
                json.dump({"running": bool(an)}, f)
            os.replace(vorlaeufig, self._control_file)
        except OSError as e:
            log("WARNUNG", f"Steuerdatei nicht schreibbar: {e}")


def sprachloop_starten(teile):
    """Startet COMTUX — ueber den gemeinsamen Ablauf aus dem Kern.

    WARUM hier fast nichts mehr steht: bis V4.0.26 baute diese Funktion
    den Start von comtux_kern.py nach, Schritt fuer Schritt. Vier Mal
    hat dabei ein Schritt gefehlt, und vier Mal hat Heiko es gefunden,
    nicht der Code:

        18.10.  Instanz-Lock       -> zwei COMTUX an einem Mikrofon
        19.10.  Startbegruessung   -> 4.0 startete stumm
        19.10.  COMTUX_AUDIO_NAME  -> hoerte auf der Standardquelle,
                                      eine Minute lang nichts
        19.10.  Kanalwahl          -> Mikrofon auf Kanal 4 ungehoert

    Seine Ansage: "Nicht mehr Stueck fuer Stueck nachbauen." Darum ruft
    4.0 jetzt dieselben zwei Funktionen wie 3.9 — comtux_vorbereiten()
    und comtux_loslegen(). Was dort dazukommt, hat 4.0 automatisch,
    ohne dass hier jemand nachzieht.

    WIE die Trennung verlaeuft: comtux_vorbereiten() macht alles bis
    zum geladenen Modell, dann baut JEDE Fassung ihre Oberflaeche (hier
    der LoopGui-Adapter), dann uebernimmt comtux_loslegen() mit
    Signalen, Web-Monitor, Begruessung und Loop.
    """
    if teile.get("loop_laeuft"):
        log("WARNUNG", "Der Sprach-Loop laeuft schon")
        return

    def _lauf():
        import sys as _sys
        alt_argv = list(_sys.argv)
        _sys.argv = ["COMTUX_4", "--headless"]
        try:
            import comtux_kern as c39
        except Exception as e:
            log("FEHLER", f"comtux_kern nicht ladbar: {type(e).__name__}: {e}")
            teile["bruecke"].melden("loop_fehler", str(e))
            return
        finally:
            _sys.argv = alt_argv

        def _fortschritt(prozent, text):
            """Was 3.9 im Startbild zeigt, zeigt 4.0 in der Zustandszeile."""
            teile["bruecke"].melden("status", text, "gelb")
            log("START", f"{prozent:3d}%  {text}")

        try:
            teile["loop_laeuft"] = True
            try:                                          # Hauptauftrag 6 (CLAUDE.md Punkt 6)
                teile["bruecke"].melden("kopf_version", c39.kern_version())
            except Exception:
                pass
            z = c39.comtux_vorbereiten(melden=_fortschritt, version=VERSION)

            # Die Oberflaeche: hier der Adapter, in 3.9 das Tk-Fenster.
            steuerdatei = os.path.expanduser(
                "~/.local/share/comtux/comtux_control.json")
            # adapter = LoopGui(teile["bruecke"], steuerdatei)   # bis 4.0.40: ohne Publisher
            adapter = LoopGui(teile["bruecke"], steuerdatei,
                              publisher=c39.StatusPublisher())
            teile["loop_gui"] = adapter
            # Hintergrund-Scan der laufenden Programme (Zeile OFFEN im
            # Reiter HOEREN). prozess_scan_s aus config.json, Standard 5,
            # 0 schaltet ab. Nur einmal starten, auch bei Neustart des Loops.
            takt = float(c39.APPCONFIG.get("prozess_scan_s", 5) or 0)
            if takt > 0 and "scan_ende" not in teile:
                teile["scan_ende"] = threading.Event()
                _faden_starten(prozess_scan_faden, "prozesse",
                               teile["bruecke"], teile["scan_ende"], c39, takt,
                               adapter.publisher)
            # Der Schalter aus der Web-UI darf einen alten Stand nicht
            # als frische Anweisung mitbringen — derselbe Fehler wie am
            # 13.10.2026 in 3.9.
            adapter._write_control(True)
            # Und den Knopf nachfuehren: audio_loop() meldet den
            # Schalter nur bei einem WECHSEL, nie beim Start. Ohne das
            # blieb er auf "… laedt Whisper" stehen (18.10.2026).
            adapter.refresh_toggle_button()
            if "erk_ende" not in teile:                       # Hauptauftrag 4
                teile["erk_ende"] = threading.Event()
                _faden_starten(erkennung_faden, "erkennung",
                               teile["bruecke"], teile["erk_ende"], c39)

            teile["bruecke"].melden("status", "COMTUX hoert zu", "gruen")
            log("START", "comtux_loslegen() uebernimmt — Signale, "
                         "Web-Monitor, Begruessung, Loop")
            c39.comtux_loslegen(z["modell"], adapter, im_faden=False)
        except RuntimeError as lockfehler:
            # Der Lock ist belegt: eine andere Instanz hoert schon.
            log("FEHLER", str(lockfehler))
            teile["bruecke"].melden("loop_fehler", str(lockfehler))
        except Exception as e:
            import traceback
            log("FEHLER", f"Sprach-Loop: {type(e).__name__}: {e}")
            for z_ in traceback.format_exc().splitlines()[-6:]:
                log("FEHLER", z_)
            teile["bruecke"].melden("loop_fehler", str(e))
        finally:
            teile["loop_laeuft"] = False
            # Lock zurueckgeben, sonst blockiert die eigene Instanz
            # einen Neustart der Erkennung im selben Fenster.
            try:
                c39.instanz_lock_freigeben()
            except Exception:
                pass
            log("START", "Sprach-Loop beendet")

    _faden_starten(_lauf, "sprachloop")


def _systempruefung(teile, c39) -> None:
    """Was auf DIESEM Rechner da ist — bei jedem Start neu gefragt.

    Nichts davon steht fest verdrahtet im Code:

      Programme   ueber "which"/flatpak — welche Apps installiert sind,
                  entscheidet der Rechner, nicht eine Liste.
      Audiogeraete aus /proc/asound/cards und ueber PipeWire. Die
                  Kartennummern wandern beim Umstecken (am 14.10.2026
                  von 4 auf 3), darum wird jedes Mal neu gelesen.
      Mikrofone   werden wirklich geoeffnet und gemessen, nicht nur
                  aufgezaehlt. Ein Geraet, das in der Liste steht und
                  sich nicht oeffnen laesst, ist kein Mikrofon.
      Wortschatz  aus der Befehlstabelle, die wiederum von den
                  gefundenen Programmen abhaengt.
    """
    try:
        apps = len([k for k in c39.COMMANDS if not k.startswith("__")])
        karten = []
        try:
            with open("/proc/asound/cards", encoding="utf-8") as f:
                for zeile in f:
                    t = re.match(r"\s*(\d+)\s+\[(\S+)\s*\]", zeile)
                    if t:
                        karten.append(f"{t.group(2)}({t.group(1)})")
        except OSError:
            pass
        geraete = c39.alsa_geraete_auflisten()
        log("AUDIO", f"Kernel meldet {len(karten)} Soundkarte(n): "
                     f"{', '.join(karten) or 'keine'}")
        log("AUDIO", f"davon aufnahmefaehig: {len(geraete)} "
                     f"({', '.join(n for _h, n in geraete) or 'keine'})")
        try:
            quellen = c39.pipewire_eingaenge()
            log("AUDIO", f"PipeWire-Eingaenge: {len(quellen)}")
        except Exception:
            log("AUDIO", "PipeWire nicht erreichbar — ALSA direkt")
        log("START", f"Befehle aus der Tabelle: {apps} Programme")
        wortschatz = getattr(c39, "INITIAL_PROMPT", "") or ""
        if wortschatz:
            log("WHISPER", f"Wortschatz: {len(wortschatz)} Zeichen "
                           f"aus der Befehlstabelle")
        teile["bruecke"].melden(
            "pruefung", f"{len(karten)} Soundkarte(n), "
                        f"{len(geraete)} aufnahmefaehig, {apps} Programme")
    except Exception as e:
        log("WARNUNG", f"Systempruefung: {e}")


def _faden_starten(ziel, name, *args):
    """Startet einen Faden und schreibt es ins Protokoll.

    Eine Stelle fuer alle: sonst steht es bei dreien drin und beim
    vierten vergisst man es.
    """
    def _huelle():
        log("FADEN", f"{name} laeuft an")
        try:
            ziel(*args)
        except Exception as e:
            log("FEHLER", f"{name}: {type(e).__name__}: {e}")
            raise
        finally:
            log("FADEN", f"{name} beendet")

    f = threading.Thread(target=_huelle, name=f"comtux-{name}", daemon=True)
    f.start()
    return f


def tuner_faden(bruecke, ende: threading.Event, stimmung="standard"):
    """Hoert dauernd zu und meldet Tonhoehe und Spektrogramm.

    Der Faden nimmt selbst auf — ueber sounddevice, mit einem eigenen
    Strom. Das ist Absicht und zugleich die Stelle, an der es in 4.0
    anders laufen muss: in COMTUX haelt der Erkennungs-Loop das
    Mikrofon, und zwei Stroeme auf demselben Geraet gibt es nicht.
    Dort wird das Stimmgeraet seine Bloecke vom Aufnahmefaden
    BEKOMMEN, statt sich einen zweiten Strom aufzumachen.
    Im Prototyp, der nichts anderes aufnimmt, ist der eigene Strom der
    einfachere Weg.

    Wie die anderen Faeden: kein Widget, nur bruecke.melden().
    """
    try:
        import sounddevice as sd
        import comtux_tuner as ct
    except ImportError as e:
        bruecke.melden("tuner_fehler", f"fehlt: {e}")
        return

    sr = 48000
    ring = np.zeros(ct.BLOCK * ct.HISTORY, dtype=np.float32)
    sperre = threading.Lock()

    def rein(daten, rahmen, zeit, status):
        # Lautesten Kanal nehmen — wie im Vorbild. An einem Interface
        # mit acht Eingaengen haengt die Gitarre selten auf Kanal 1.
        if daten.ndim > 1 and daten.shape[1] > 1:
            staerke = np.sqrt((daten ** 2).mean(axis=0))
            mono = daten[:, int(np.argmax(staerke))]
        else:
            mono = daten.ravel()
        with sperre:
            n = len(mono)
            ring[:-n] = ring[n:]
            ring[-n:] = mono

    try:
        strom = sd.InputStream(samplerate=sr, blocksize=ct.BLOCK,
                               channels=1, dtype="float32", callback=rein)
        strom.start()
    except Exception as e:
        log("FEHLER", f"Mikrofon nicht verfuegbar: {e}")
        bruecke.melden("tuner_fehler",
                       f"Mikrofon nicht verfuegbar: {e}")
        return

    log("TUNER", f"Strom offen: {sr} Hz, Block {ct.BLOCK}, "
                 f"Stimmung {stimmung}")
    bruecke.melden("tuner_an", stimmung)
    _letzte_saite = None
    try:
        while not ende.is_set():
            with sperre:
                daten = ring.copy()
            hz, rms = ct.hps_tonhoehe(daten, sr)
            befund = ct.saite_finden(hz, stimmung) if hz else None
            bild = ct.spektrogramm(daten[-sr // 2:], sr,
                                   baender=48, schritte=80)
            # Nicht jede Messung protokollieren — das waeren acht
            # Zeilen je Sekunde. Nur, wenn sich die Saite aendert oder
            # eine gestimmt ist.
            if befund and befund.get("saite") != _letzte_saite:
                _letzte_saite = befund.get("saite") if befund else None
                if befund:
                    log("TUNER", f"Saite {befund['saite']} {befund['note']}  "
                                 f"{hz:.1f} Hz  {befund['cent']:+.0f} Cent  "
                                 f"{befund['richtung']}  RMS {rms:.4f}")
            bruecke.melden("tuner_wert", hz, rms, befund, bild)
            ende.wait(0.12)
    finally:
        try:
            strom.stop()
            strom.close()
        except Exception:
            pass
        bruecke.melden("tuner_aus")


def erkennung_faden(bruecke, ende: threading.Event, c39):
    """Hauptauftrag 4: Betriebsart, Quelle, Rauschen, Schwelle, Konfidenz und
    Audiohilfe aus dem Kern lesen und ueber die Bruecke melden. Nur Zahlen
    und Texte, kein Widget — das macht empfang()."""
    letzte = None
    while not ende.is_set():
        try:
            st = c39.erkennung_status()
            hilfe = dict(c39.AUDIOHILFE)
            pegel = st.get("pegel")
            text = (f"{st.get('betriebsart', '—')} · {st.get('quelle') or '—'} · "
                    f"Pegel {pegel:.3f} · " if pegel is not None else
                    f"{st.get('betriebsart', '—')} · {st.get('quelle') or '—'} · ")
            text += (f"Rauschen {st.get('rauschen', 0):.4f} · Schwelle {st.get('schwelle', 0):.4f}"
                     f" · Konfidenz {st.get('konfidenz', 0):.2f}")
            paket = (text, int(st.get("empfindlichkeit", 5)), str(st.get("betriebsart", "")),
                     hilfe.get("satz", ""), hilfe.get("aktion", ""), hilfe.get("ziel", ""),
                     str(st.get("quelle") or ""),        # Kopfzeile MIKROFON (11.11.2026, 23:11)
                     f"{st.get('quelle') or '—'} · {st.get('qualitaet', '')}",   # Hauptauftrag 6
                     str(st.get("qualitaet_wort", "")))
            if paket != letzte:
                letzte = paket
                bruecke.melden("erkennung", *paket)
        except Exception as e:
            log("FEHLER", f"Erkennungsfaden: {type(e).__name__}: {e}")
        ende.wait(1.0)


def prozess_scan_faden(bruecke, ende: threading.Event, c39, takt_s: float,
                       publisher=None):
    """Fragt alle takt_s Sekunden, welche Programme der Tabelle laufen.

    Laeuft als eigener Faden, meldet nur ueber die Bruecke und fasst kein
    Widget an. Erster Durchgang erst 2 s nach dem Loop-Start. Gemessen
    (07.11.2026): ein Durchgang 39 bis 121 ms bei 263 Prozessen.

    Terminal nur, wenn es etwas zu sagen gibt (Heiko: "dass hier im
    Terminal genau angezeigt wird, was Sache ist"): bei einer Aenderung
    der Liste und bei einem Fehler, je eine Zeile mit Datum — die
    Uhrzeit stempelt log() selbst. Kein Wort, keine Ansage, kein
    Eintrag im Verlauf.
    """
    ende.wait(2.0)
    letzte = None
    while not ende.is_set():
        try:
            liste = c39.laufende_programme()
            text = ", ".join(e["name"] for e in liste)
            if text != letzte:
                letzte = text
                log("PROZESSE", f"{time.strftime('%d.%m.%Y')}  offen: "
                                f"{text or '—'}", immer=True)
                if publisher:
                    publisher.set_prozesse(text)   # dieselbe Zeile im Web-Monitor
            bruecke.melden("prozesse", text)
        except Exception as e:
            log("FEHLER", f"{time.strftime('%d.%m.%Y')}  Prozess-Scan: "
                          f"{type(e).__name__}: {e}", immer=True)
        ende.wait(takt_s)


def _cpu_temperatur() -> str:
    """CPU-Temperatur aus /sys. '' wenn sie dort nicht steht.

    Ueber /sys und nicht ueber ein Programm wie "sensors": das ist ein
    Dateizugriff, keine Prozessstartzeit, und der Wert wird jede
    Sekunde geholt.
    """
    for pfad in ("/sys/class/thermal/thermal_zone0/temp",
                 "/sys/class/hwmon/hwmon0/temp1_input",
                 "/sys/class/hwmon/hwmon1/temp1_input"):
        try:
            with open(pfad) as f:
                roh = int(f.read().strip())
            grad = roh / 1000.0 if roh > 1000 else float(roh)
            if 0 < grad < 150:
                return f"CPU  {grad:.0f} °C"
        except (OSError, ValueError):
            continue
    return ""


def uhr_faden(bruecke, ende: threading.Event):
    """Steht fuer Audio und Whisper: ein Faden, der dauernd meldet.

    Er fasst kein Widget an — er legt nur Nachrichten in die Queue.
    Genau so sollen in 4.0 auch der Aufnahme- und der Erkennungsfaden
    arbeiten.
    """
    while not ende.is_set():
        bruecke.melden("uhr", time.strftime("%d.%m.%Y  %H:%M:%S"),
                       _cpu_temperatur())
        ende.wait(1.0)


# ──────────────────────────────────────────────────────────────────────
# 6. Selbsttest
# ──────────────────────────────────────────────────────────────────────

def selbsttest() -> int:
    """Baut alles, prueft es und raeumt wieder ab. Ohne sichtbares Fenster."""
    fehler = []

    def pruefe(bedingung, text):
        if bedingung:
            print(f"  ok    {text}")
        else:
            print(f"  FEHLT {text}")
            fehler.append(text)

    print(f"COMTUX {VERSION} — Selbsttest der Oberflaeche\n")

    ctk, meldung = ctk_laden()
    pruefe(ctk is not None, "CustomTkinter ist da"
                            + (f" ({ctk.__version__})" if ctk else ""))
    if ctk is None:
        print("\n" + meldung)
        return 1

    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("  Kein Bildschirm erreichbar — Fenster nicht pruefbar.")
        return 1

    # Den eigenen Quelltext einmal lesen — mehrere Abschnitte pruefen
    # darin, und zweimal oeffnen waere nur eine weitere Stelle, die
    # auseinanderlaufen kann.
    quelle = open(os.path.abspath(__file__), encoding="utf-8").read()

    def _funktion(name):
        """Schneidet EINE Funktion heraus — von 'def name(' bis zur
        naechsten Definition auf Spaltenebene 0.

        Nicht "von hier bis zur naechsten bekannten Funktion": zweimal
        schiefgegangen. Einmal lag der Tray-Code dazwischen, einmal
        stand die Endmarke im Quelltext VOR der Startmarke, und der
        Ausschnitt war leer — der Test meldete dann, der halbe
        Wartungsreiter fehle.
        """
        import re as _r
        t = _r.search(rf"^def {name}\(", quelle, _r.M)
        if not t:
            return ""
        rest = quelle[t.start() + 1:]
        weiter = _r.search(r"^(def |class |# ═)", rest, _r.M)
        return rest[:weiter.start()] if weiter else rest

    fenster, teile = fenster_bauen(ctk, sichtbar=False)
    try:
        fenster.update()

        print("\nDie fuenf Reiter")
        for name in REITER:
            try:
                pruefe(teile["tabs"].tab(name) is not None, f"{name} da")
            except (ValueError, KeyError):
                pruefe(False, f"{name} da")

        print("\nDie Widgets, auf die es ankommt")
        pruefe(isinstance(teile["w_pw"], ctk.CTkEntry),
               "Passwortfeld ist ein CTkEntry")
        pruefe(teile["w_pw"].cget("show") == "*",
               f"und maskiert, auch LEER "
               f"(show={teile['w_pw'].cget('show')!r})")
        teile["w_pw"].insert(0, "probe-geheim")
        fenster.update()
        pruefe(teile["w_pw"].cget("show") == "*",
               "maskiert auch mit Inhalt")
        pruefe(teile["w_pw"]._entry.cget("show") == "*",
               "und das Tk-Entry darunter ebenso")
        pruefe(teile["w_pw"].get() == "probe-geheim",
               "der Inhalt bleibt fuer das Programm lesbar")
        teile["w_pw"].delete(0, "end")
        fenster.update()
        pruefe(teile["w_pw"].get() == "", "Feld laesst sich leeren")

        # Gegenprobe: mit Platzhalter waere die Maskierung im leeren
        # Zustand aus. Steht hier, damit die Entscheidung oben nicht
        # irgendwann "aus Versehen" zurueckgenommen wird.
        _mit_ph = ctk.CTkEntry(fenster, show="*", placeholder_text="Passwort")
        fenster.update()
        pruefe(_mit_ph.cget("show") == "",
               "Gegenprobe: ein Platzhalter WUERDE die Maskierung "
               "aussetzen")
        _mit_ph.destroy()
        quelle_selbst = open(os.path.abspath(__file__),
                             encoding="utf-8").read()
        i_pw = quelle_selbst.find('teile["w_pw"] = ctk.CTkEntry')
        pruefe("placeholder_text" not in quelle_selbst[i_pw:i_pw + 300],
               "das Passwortfeld hat darum keinen Platzhalter")
        pruefe(isinstance(teile["w_log"], ctk.CTkTextbox),
               "Protokoll ist eine CTkTextbox")
        pruefe(isinstance(teile["erkannt"], ctk.CTkTextbox),
               "Erkennungsfeld ist eine CTkTextbox")
        pruefe(teile["tabs"].cget("corner_radius") > 0,
               "die Reiter sind abgerundet")

        print("\nDunkles Thema")
        pruefe(ctk.get_appearance_mode() == "Dark",
               f"Erscheinungsbild: {ctk.get_appearance_mode()}")
        pruefe(fenster.cget("fg_color") == TUX_BG,
               f"Fensterfarbe {fenster.cget('fg_color')} = COMTUX-Schwarz")

        print("\nDie Threadbruecke — mit einem echten Faden")
        bruecke = teile["bruecke"]
        bruecke.starten(fenster, empfang_bauen(teile))
        ende = threading.Event()
        faden = threading.Thread(target=uhr_faden, args=(bruecke, ende),
                                 daemon=True)
        faden.start()
        # Ein paar Nachrichten aus einem FREMDEN Faden — genau der Fall,
        # der ohne Bruecke irgendwann abstuerzt.
        for i in range(25):
            threading.Thread(
                target=lambda n=i: bruecke.melden(
                    "log", f"Nachricht {n} aus Faden "
                           f"{threading.current_thread().name}"),
                daemon=True).start()
        for _ in range(40):            # ~2 s Ereignisschleife
            fenster.update()
            time.sleep(0.05)
        ende.set()
        bruecke.anhalten()

        pruefe(bruecke.zugestellt >= 25,
               f"alle Nachrichten angekommen ({bruecke.zugestellt})")
        inhalt = teile["w_log"].get("1.0", "end")
        pruefe("Nachricht 24" in inhalt,
               "auch die letzte steht im Protokoll")
        pruefe("." in teile["fuss_datum"].cget("text"),
               f"der Uhrfaden hat die Fusszeile gesetzt: "
               f"{teile['fuss_datum'].cget('text')!r}")
        pruefe("fuss_cpu" in teile, "CPU-Feld sitzt in der Fusszeile")
        pruefe("kopf_datum" not in teile and "kopf_cpu" not in teile,
               "und nicht mehr in der Kopfzeile")

        print("\nDie Pegelampel im Hauptreiter")
        for k in ("p_ampel", "p_balken", "p_text"):
            pruefe(k in teile, f"{k} vorhanden")
        for wert, soll in ((0.30, "gruen"), (0.85, "gelb"), (0.99, "rot"),
                           (0.0001, "rot"), (0.01, "gelb")):
            ampel, text = pegel_ampel(wert)
            pruefe(ampel == soll,
                   f"{wert:7.4f} -> {ampel:6} ({text})")
        _pegel_zeichnen(teile, 0.30)
        fenster.update()
        pruefe(teile["p_ampel"].cget("text") == "●",
               "die Ampel leuchtet")
        pruefe("Ordnung" in teile["p_text"].cget("text"),
               f"mit Text: {teile['p_text'].cget('text')}")
        pruefe(len(teile["p_balken"].find_all()) >= 3,
               f"Balken gezeichnet "
               f"({len(teile['p_balken'].find_all())} Elemente)")

        print("\nDie Audio-Analyse sitzt im Wartungsreiter")
        hoeren = _funktion("_reiter_erkennung")
        wartung = _funktion("_reiter_wartung")
        pruefe(bool(hoeren) and bool(wartung),
               "beide Reiterfunktionen gefunden")
        pruefe("AUDIO-ANALYSE" not in hoeren,
               "nicht mehr im Hauptreiter")
        pruefe("a_spitze" not in hoeren and "a_tony" not in hoeren,
               "auch die Kacheln und Tony nicht")
        pruefe("AUDIO-ANALYSE" in wartung, "dafuer im Wartungsreiter")
        for k in ("a_spitze", "a_rms", "a_hz", "a_note", "a_schwank",
                  "a_knopf", "a_tony"):
            pruefe(k in wartung, f"  {k} dort")

        print("\nDie Audio-Analyse im Wartungsreiter misst")
        # Die Bruecke wurde oben angehalten — fuer den Messlauf braucht
        # es sie wieder. Ohne das kaeme das Ergebnis zwar an, aber
        # niemand holte es ab, und die Kacheln blieben auf "—" stehen.
        # (Genau so beim ersten Lauf passiert.)
        bruecke.starten(fenster, empfang_bauen(teile))
        for k, titel in (("a_ampel", "Ampel"), ("a_spitze", "Spitze"),
                         ("a_rms", "Effektivwert"), ("a_hz", "Tonhoehe"),
                         ("a_note", "Note"), ("a_schwank", "Schwankung"),
                         ("a_knopf", "Messknopf")):
            pruefe(k in teile, f"{titel} vorhanden")
        try:
            import comtux_analyse                             # noqa: F401
            analyse_da = True
        except ImportError:
            analyse_da = False
        pruefe(analyse_da, "comtux_analyse laesst sich importieren")

        if analyse_da:
            # Ein echter Messlauf durch die Bruecke — derselbe Weg, den
            # spaeter Aufnahme und Whisper nehmen.
            _analyse_anstossen(teile)
            for _ in range(160):              # bis zu 8 s
                fenster.update()
                time.sleep(0.05)
                if teile["a_knopf"].cget("state") == "normal" and \
                        teile["a_spitze"].cget("text") != "—":
                    break
            pruefe(teile["a_spitze"].cget("text") != "—",
                   f"Spitze gemessen: {teile['a_spitze'].cget('text')}")
            pruefe(teile["a_hz"].cget("text") != "—",
                   f"Tonhoehe gemessen: {teile['a_hz'].cget('text')}")
            pruefe(teile["a_note"].cget("text") not in ("—", ""),
                   f"Note bestimmt: {teile['a_note'].cget('text')}")
            pruefe(teile["a_knopf"].cget("state") == "normal",
                   "der Knopf ist danach wieder bedienbar")

        print("\nDer Musikreiter")
        for k, titel in (("m_stimmung", "Stimmungsauswahl"),
                         ("m_knopf", "Startknopf"), ("m_note", "Note"),
                         ("m_cent", "Cent-Anzeige"), ("m_skala", "Zeiger"),
                         ("m_spek", "Spektrogramm")):
            pruefe(k in teile, f"{titel} vorhanden")
        pruefe(REITER[5] in [r for r in REITER], "sechster Reiter MUSIK")
        try:
            teile["tabs"].tab(REITER[5])
            pruefe(True, "und im Reiterwerk eingehaengt")
        except (ValueError, KeyError):
            pruefe(False, "und im Reiterwerk eingehaengt")

        # Anzeige ohne Mikrofon pruefen: die Nachricht geht denselben
        # Weg wie spaeter die echte Messung.
        import comtux_tuner as ct
        _np = __import__("numpy")
        ton = 0.3 * _np.sin(2 * _np.pi * 82.41
                            * _np.arange(24000) / 48000)
        for i, f in enumerate((2, 3), start=2):
            ton = ton + 0.5 * _np.sin(2 * _np.pi * 82.41 * f
                                      * _np.arange(24000) / 48000)
        hz, rms = ct.hps_tonhoehe(ton, 48000)
        befund = ct.saite_finden(hz)
        bild = ct.spektrogramm(ton, 48000, baender=48, schritte=80)
        bruecke.melden("tuner_wert", hz, rms, befund, bild)
        for _ in range(20):
            fenster.update()
            time.sleep(0.05)
        pruefe(teile["m_note"].cget("text") == "E2",
               f"Note angezeigt: {teile['m_note'].cget('text')}")
        pruefe("Saite 6" in teile["m_cent"].cget("text"),
               f"Saite erkannt: {teile['m_cent'].cget('text')[:46]}")
        pruefe(len(teile["m_spek"].find_all()) > 50,
               f"Spektrogramm gezeichnet "
               f"({len(teile['m_spek'].find_all())} Elemente)")
        pruefe(len(teile["m_skala"].find_all()) > 5,
               f"Zeiger gezeichnet "
               f"({len(teile['m_skala'].find_all())} Elemente)")

        print("\nKein fremder Faden fasst ein Widget an")
        for name, bezeichnung in (("uhr_faden", "Uhrfaden"),
                                  ("analyse_faden", "Analysefaden"),
                                  ("tuner_faden", "Tunerfaden")):
            koerper = _funktion(name)
            pruefe(bool(koerper), f"{bezeichnung} gefunden")
            pruefe("configure(" not in koerper,
                   f"{bezeichnung}: kein configure()")
            pruefe("teile[" not in koerper,
                   f"{bezeichnung}: fasst kein Widget an")
        pruefe("create_rectangle" not in _funktion("tuner_faden"),
               "der Tunerfaden zeichnet auch nicht selbst")
    finally:
        try:
            fenster.destroy()
        except Exception:
            pass

    print()
    if fehler:
        print(f"FEHLER: {len(fehler)}")
        for f in fehler:
            print(f"  - {f}")
        return 1
    print("Alles gruen. Der Wechsel auf CustomTkinter traegt.")
    return 0


def main() -> int:
    global PROTOKOLL_AN
    if "--leise" in ARGUMENTE:
        PROTOKOLL_AN = False

    if "--selbsttest" in ARGUMENTE:
        return selbsttest()

    # 3.9 einmal laden — fuer Banner, Willkommenskiste und spaeter die
    # Geraeteliste. Das kostet 2,7 Sekunden und passiert hier bewusst
    # VOR dem Fenster: so steht im Terminal schon etwas, waehrend
    # gewartet wird, und die Faeden danach finden das Modul fertig vor.
    _c39 = None
    try:
        _alt_argv = list(sys.argv)
        sys.argv = ["COMTUX_4", "--headless"]
        import comtux_kern as _c39
        sys.argv = _alt_argv
    except Exception as _e:
        sys.argv = _alt_argv
        print(f"  COMTUX 3.9 nicht ladbar: {_e}", file=sys.stderr)

    banner_zeigen(_c39)
    log_kopf()

    ctk, meldung = ctk_laden()
    if ctk is None:
        log("FEHLER", "CustomTkinter fehlt")
        print(meldung, file=sys.stderr)
        return 2

    log("START", "baue Fenster ...")
    fenster, teile = fenster_bauen(ctk)
    log("GUI", f"Fenster steht, {len(REITER)} Reiter: "
               f"{', '.join(r.split(maxsplit=1)[-1] for r in REITER)}")

    bruecke = teile["bruecke"]
    bruecke.starten(fenster, empfang_bauen(teile))
    log("START", f"Bruecke laeuft, Takt {Bruecke.TAKT_MS} ms")

    ende = threading.Event()
    _faden_starten(uhr_faden, "uhr", bruecke, ende)
    # Zwischenstand, bis der Sprach-Loop uebernimmt. Hier stand bis
    # V4.0.22 "Prototyp laeuft — keine Spracherkennung", und das war
    # schon seit v4.0.11 falsch: 4.0 ruft den echten Loop aus 3.9.
    # Gemeldet am 19.10.2026, zu Recht — die Oberflaeche behauptete von
    # sich, nicht zu koennen, was sie kann.
    if "--nur-ansehen" in ARGUMENTE:
        bruecke.melden("status", "Nur ansehen — Mikrofon bleibt frei",
                       "gelb")
        bruecke.melden("erkannt", "Mit --nur-ansehen gestartet: COMTUX "
                                  "hoert nicht zu.")
        bruecke.melden("erkannt", 'Starte ohne die Flagge, oder druecke '
                                  '"Erkennung starten".')
    else:
        bruecke.melden("status", "Startet — Whisper wird geladen", "gelb")
        bruecke.melden("erkannt", "COMTUX 4 startet. Die Spracherkennung "
                                  "kommt gleich.")
    if _c39 is not None:
        willkommen_zeigen(_c39)
        # Die Systempruefungen — bei JEDEM Start neu aus dem Kernel,
        # nicht aus einer Liste im Code. Genau das macht COMTUX auf
        # einem fremden Rechner brauchbar: welche Programme da sind,
        # welche Audiogeraete der Kernel meldet und was davon wirklich
        # aufnimmt, steht nirgends fest — es wird gefragt.
        _faden_starten(_systempruefung, "pruefung", teile, _c39)

    _befehle_laden(teile)
    _einstellungen_laden(teile)

    # --loop startet die Erkennung sofort. Fuer Pruefungen gedacht:
    # sonst muesste jemand den Knopf druecken, und ein Lauf ohne
    # Bildschirm ist dann nicht moeglich.
    # COMTUX 4 hoert beim Start zu. Punkt.
    #
    # Bis V4.0.22 brauchte es dafuer "--loop", und ohne die Flagge
    # meldete das Protokoll "Prototyp laeuft — keine Spracherkennung".
    # Das war ein Zugestaendnis an den Prototyp und gehoert nicht in
    # eine Fassung, die COMTUX sein soll: wer das Programm startet,
    # will sprechen koennen, nicht erst einen Knopf suchen.
    #
    # Umgekehrt bleibt der Blick ins Fenster moeglich — mit
    # --nur-ansehen wird das Mikrofon nicht angefasst, und dann darf
    # 3.9 auch daneben laufen. "--loop" wird weiter angenommen, damit
    # alte Aufrufe und Notizen nicht ins Leere laufen.
    if "--nur-ansehen" in ARGUMENTE:
        log("START", "--nur-ansehen: Fenster ohne Spracherkennung")
    else:
        log("START", "starte die Spracherkennung")
        # Hauptauftrag 8: beim ersten Start erst die Einwilligung, dann der Loop.
        fenster.after(600, lambda: _einwilligung_dann_loop(teile))

    # Beenden gibt es nur EINMAL, egal wer es ausloest.
    #
    # Anlass (16.10.2026): "zweimalige abschiedsnachricht warum?"
    # Zwei Wege endeten vorher jeder fuer sich — das Fenster-X ueber
    # schliessen(), Strg-C ueber den Signalbehandler — und der
    # Sprach-Loop aus 3.9 hat mit beende_komplett() noch einen
    # dritten. Drei Wege, drei Abschiede, je nach Zeitpunkt auch zwei
    # gleichzeitig.
    #
    # Darum dieses Tor: wer zuerst kommt, beendet; alle weiteren
    # Aufrufe sehen den gesetzten Riegel und tun nichts. Den
    # Abschiedssatz sagt 3.9 (verabschieden), weil dort auch die
    # Web-UI und die Status-Datei mitgenommen werden — und weil er
    # dort seinen eigenen Riegel hat.
    _ende_lauft = threading.Event()

    def _beenden_einmal(grund: str, code: int = 0, sprechen: bool = True):
        if _ende_lauft.is_set():
            log("START", f"Beenden laeuft schon ({grund} ignoriert)")
            return
        _ende_lauft.set()
        log("START", f"Beenden: {grund}")
        ende.set()
        if "scan_ende" in teile:          # Hintergrund-Scan anhalten
            teile["scan_ende"].set()
        bruecke.anhalten()
        symbol = teile.get("tray")
        if symbol is not None:
            try:
                symbol.stop()
            except Exception:
                pass
        if sprechen and _c39 is not None:
            # Hier stand ein DAEMON-Faden, und darunter sofort
            # fenster.destroy(). mainloop() kehrte zurueck, main()
            # kehrte zurueck, sys.exit() beendete den Prozess — und
            # nahm den Faden mitten im Satz mit. Am 24.10.2026
            # gemeldet: "'Ausgabe: Auf Wiedersehen …' steht da, aber
            # keine [Ton: aplay …]-Zeile, dann sofort 'Ende'."
            #
            # Die alte Absicht war richtig ("das Fenster soll nicht so
            # lange stehen bleiben") — nur kostete sie den ganzen
            # Abschied. Jetzt verschwindet das Fenster ZUERST, und
            # danach wird auf den Satz gewartet: es sieht genauso
            # schnell aus und ist trotzdem zu Ende gesprochen.
            try:
                fenster.withdraw()
                fenster.update_idletasks()
            except Exception:
                pass          # aus einem Signalbehandler heraus geht
                              # das nicht; dann bleibt es kurz stehen
            try:
                # _c39.abschied_abwarten()   # bis 4.0.40: ohne Adapter —
                # verabschieden() fand keinen Publisher, "Beendet" kam
                # nie in die Status-Datei (Fund 07.11.2026).
                _c39.abschied_abwarten(teile.get("loop_gui"))
            except Exception as e:
                log("WARNUNG", f"Abschied nicht moeglich: {e}")
        try:
            fenster.after(0, fenster.destroy)
        except Exception:
            try:
                fenster.destroy()
            except Exception:
                pass

    def schliessen():
        _beenden_einmal("Fenster geschlossen")

    teile["beenden"] = schliessen
    fenster.protocol("WM_DELETE_WINDOW", schliessen)

    # Beendet sich der Sprach-Loop von 3.9 selbst — etwa durch die
    # Leerlauf-Abschaltung oder den Sprachbefehl "comtux beenden" —,
    # darf er NICHT os._exit() rufen: der Prozess gehoert hier dem
    # Fenster. Mit diesem Haken laeuft auch dieser Weg durch
    # _beenden_einmal(), und der Abschied kommt einmal.
    if _c39 is not None:
        _c39.BEENDEN_HOOK = lambda code=0: _beenden_einmal(
            "comtux_kern beendet sich", code, sprechen=False)

    # Das Leistensymbol erst, wenn die Hauptschleife laeuft.
    #
    # Direkt vor mainloop() aufgerufen blieb das Programm stehen: im
    # Protokoll endete alles nach "befehle laeuft an", kein Fenster,
    # keine Bruecke, nichts. pystray baut auf X eine EIGENE
    # Anzeigeverbindung auf, und solange Tk seine noch nicht in der
    # Hauptschleife bedient, warten beide aufeinander.
    #
    # Ueber after() laeuft es in der Hauptschleife, also erst, wenn Tk
    # bereit ist. comtux_kern.py macht es seit dem 13.10.2026 genauso
    # (dort mit drei Sekunden Vorlauf) — das haette ich gleich
    # nachsehen sollen.
    fenster.after(1200, lambda: tray_starten(teile, fenster))

    # Strg-C sauber abfangen — mit einem echten Signalbehandler.
    #
    # Ein try/except um mainloop() reicht NICHT. Zweimal belegt:
    #
    #   15.10.2026, beim Benutzer: Strg-C endete mit einem
    #   Rueckverfolgungsbericht quer durch tkinter —
    #       File ".../ctk_tk.py", line 170, in mainloop
    #       KeyboardInterrupt
    #   Das sieht nach Absturz aus und war doch nur "ich will
    #   aufhoeren".
    #
    #   Danach hier im Versuch: mit try/except lief das Programm nach
    #   dem Signal einfach WEITER, 33 Sekunden lang bis zur Zeitgrenze.
    #   Tk faengt Ausnahmen in seinen Rueckrufen selbst ab und meldet
    #   sie nur; die Hauptschleife laeuft danach weiter.
    #
    # Mit einem eigenen Behandler kommt das Signal dort an, wo es
    # hingehoert, und das Fenster wird ueber after() aus dem Hauptfaden
    # heraus geschlossen — nicht aus dem Signalzusammenhang, in dem
    # Tk-Aufrufe nichts zu suchen haben.
    import signal as _signal

    def _strg_c(_nummer, _rahmen):
        print()
        _beenden_einmal(f"Signal {_nummer}")

    # ZUERST die Behandler von 3.9 abmelden, DANN die eigenen setzen.
    #
    # Aus der Feierabend-Notiz vom 15.10.2026: "4.0 setzt einen
    # eigenen SIGINT-Behandler, und das importierte comtux_kern setzt
    # beim Laufen EBENFALLS einen. Bei Strg-C feuern beide."
    #
    # Sich auf die Reihenfolge zu verlassen genuegt nicht: wer zuletzt
    # signal.signal() ruft, gewinnt, und das haengt daran, wann
    # welcher Faden wie weit ist. signale_loesen() nimmt die Behandler
    # zurueck UND sperrt sie — signale_verbinden() in 3.9 setzt danach
    # keine neuen mehr, auch nicht aus dem Sprach-Loop heraus.
    if _c39 is not None:
        try:
            _c39.signale_loesen()
        except Exception as e:
            log("WARNUNG", f"3.9-Signale nicht abgemeldet: {e}")

    try:
        _signal.signal(_signal.SIGINT, _strg_c)
        _signal.signal(_signal.SIGTERM, _strg_c)
    except (ValueError, OSError):
        pass        # kein Hauptfaden — dann bleibt es beim Fenster-X

    log("START", "bereit. Beenden mit Strg-C oder ueber das Fenster.")
    try:
        fenster.mainloop()
    except KeyboardInterrupt:
        _beenden_einmal("Strg-C in der Hauptschleife")
    log("START", f"Ende. {bruecke.zugestellt} Nachrichten zugestellt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
