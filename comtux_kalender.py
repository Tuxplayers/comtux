#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT: COMTUX — Kalender ueber CalDAV (Nextcloud)
# AUTOR: Heiko Schäfer (TUXPLAYER) — tuxhs.de
# DATUM: 11.10.2026
# VERSION: 1.0.1
# BESCHREIBUNG: Liest die heutigen Termine und Aufgaben von einem
#               CalDAV-Server und gibt sie als vorlesbaren Satz zurueck.
#
# Getrennt vom Hauptprogramm, wie comtux_ollama.py und comtux_sozial.py:
# die Bibliothek caldav zieht lxml, icalendar und einiges mehr mit. Fehlt
# sie, soll COMTUX unveraendert laufen und nur dieser eine Befehl sagen,
# was fehlt. Import darum erst im Handler.
#
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================

import json
import os
from datetime import datetime, timedelta

VERSION = "1.0.0"

_CFG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "config.json")

# Wo das Passwort stehen darf, in dieser Reihenfolge:
#
#   1. Umgebungsvariable COMTUX_CALDAV_PASSWORT
#   2. Datei ~/.config/comtux/caldav-token  (nur fuer den Besitzer lesbar)
#   3. config.json → kalender.passwort
#
# Die Reihenfolge ist Absicht. config.json wird von beiden
# Oberflaechen geschrieben, liegt im Projektordner und landet damit
# leicht in einem Backup oder in einem Repository. Ein Nextcloud-Token
# gehoert dort nicht hinein. Die Datei unter ~/.config ist der
# empfohlene Weg: sie wird beim Lesen auf ihre Rechte geprueft.
TOKEN_DATEI = os.path.expanduser("~/.config/comtux/caldav-token")

# Wie lange auf den Server gewartet wird. Der Mensch hat gerade
# gesprochen und wartet auf Antwort — laenger als zehn Sekunden fuehlt
# sich wie ein Fehler an.
STANDARD_TIMEOUT = 10


def _cfg() -> dict:
    """Der Abschnitt "kalender" aus config.json."""
    try:
        with open(_CFG_FILE, encoding="utf-8") as f:
            return json.load(f).get("kalender") or {}
    except Exception:
        return {}


def passwort_lesen(cfg: dict | None = None) -> tuple:
    """Holt das Passwort. -> (passwort, woher)

    woher ist "umgebung", "datei", "config" oder "" — das steht im
    Protokoll, damit nachvollziehbar ist, welcher Weg getragen hat.
    """
    cfg = cfg if cfg is not None else _cfg()

    aus_umgebung = os.environ.get("COMTUX_CALDAV_PASSWORT", "").strip()
    if aus_umgebung:
        return (aus_umgebung, "umgebung")

    if os.path.isfile(TOKEN_DATEI):
        try:
            # Rechte pruefen, nicht erzwingen: ein Token, das jeder lesen
            # kann, ist kein Token. Gelesen wird er trotzdem — sonst
            # funktioniert der Kalender nicht und niemand erfaehrt, warum.
            modus = os.stat(TOKEN_DATEI).st_mode & 0o077
            with open(TOKEN_DATEI, encoding="utf-8") as f:
                wert = f.read().strip()
            if wert:
                if modus:
                    print(f"  Warnung: {TOKEN_DATEI} ist auch fuer andere "
                          f"lesbar. Besser: chmod 600 {TOKEN_DATEI}",
                          flush=True)
                return (wert, "datei")
        except Exception:
            pass

    aus_config = str(cfg.get("passwort") or "").strip()
    if aus_config:
        return (aus_config, "config")

    return ("", "")


def eingerichtet() -> tuple:
    """Ist der Kalender nutzbar? -> (True, "") oder (False, Grund).

    Der Grund ist so formuliert, dass COMTUX ihn vorlesen kann.
    """
    cfg = _cfg()
    if not cfg:
        return (False, "In der Konfiguration fehlt der Abschnitt Kalender.")
    if not cfg.get("aktiv", False):
        return (False, "Der Kalender ist in der Konfiguration "
                       "abgeschaltet.")
    if not str(cfg.get("url") or "").strip():
        return (False, "Für den Kalender fehlt die Serveradresse.")
    if not str(cfg.get("benutzer") or "").strip():
        return (False, "Für den Kalender fehlt der Benutzername.")
    if not passwort_lesen(cfg)[0]:
        return (False, "Für den Kalender fehlt das Passwort "
                       "beziehungsweise das App-Token.")
    return (True, "")


# ------------------------------------------------------------------------------
# Lesen
# ------------------------------------------------------------------------------
def _zeitspanne_heute() -> tuple:
    """Von heute 00:00 bis morgen 00:00, in Ortszeit."""
    heute = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    return (heute, heute + timedelta(days=1))


def _uhrzeit_sprechbar(wert) -> str:
    """"14:30" — oder "" bei einem ganztaegigen Eintrag.

    Ein ganztaegiger Termin kommt als date ohne Zeit. Daraus "null Uhr
    null" zu machen waere falsch: der Termin hat keine Uhrzeit.
    """
    if wert is None:
        return ""
    if isinstance(wert, datetime):
        return wert.strftime("%H:%M")
    return ""


def _feld(komponente, name: str, standard=""):
    """Einen Wert aus einer iCalendar-Komponente holen."""
    try:
        wert = komponente.get(name)
        if wert is None:
            return standard
        return str(wert).strip()
    except Exception:
        return standard


def termine_lesen() -> tuple:
    """Liest Termine und Aufgaben von heute.

    -> (True, {"termine": [...], "aufgaben": [...]}) oder (False, Grund)

    Jeder Termin ist ein dict: {"zeit": "14:30", "titel": "...",
    "ort": "..."}. Jede Aufgabe: {"titel": "...", "faellig": "14:30"}.
    """
    ok, grund = eingerichtet()
    if not ok:
        return (False, grund)

    try:
        import caldav
    except Exception:
        return (False, "Für den Kalender fehlt die Bibliothek caldav. "
                       "Nachinstallieren mit pip install caldav.")

    cfg = _cfg()
    url = str(cfg["url"]).strip()
    benutzer = str(cfg["benutzer"]).strip()
    passwort, woher = passwort_lesen(cfg)
    timeout = int(cfg.get("timeout") or STANDARD_TIMEOUT)
    nur = str(cfg.get("kalender") or "").strip()

    von, bis = _zeitspanne_heute()
    termine, aufgaben = [], []

    try:
        klient = caldav.DAVClient(url=url, username=benutzer,
                                  password=passwort, timeout=timeout)
        principal = klient.principal()
        kalender = principal.calendars()
    except Exception as e:
        # Keine Einzelheiten vorlesen: eine Serverantwort kann die
        # Adresse und den Benutzernamen enthalten, und das geht ueber
        # Lautsprecher in den Raum. Ins Protokoll darf sie.
        print(f"  CalDAV-Fehler: {type(e).__name__}: {e}", flush=True)
        return (False, "Der Kalenderserver ist nicht erreichbar.")

    if not kalender:
        return (False, "Auf dem Server ist kein Kalender zu finden.")

    for kal in kalender:
        try:
            name = str(getattr(kal, "name", "") or "")
        except Exception:
            name = ""
        # Ein bestimmter Kalender gewuenscht? Dann die anderen
        # ueberspringen. Ohne Angabe werden alle gelesen.
        if nur and nur.lower() not in name.lower():
            continue

        # --- Termine ---
        try:
            # expand=True loest Serien auf: ein woechentlicher Termin
            # taucht sonst nur mit seinem ERSTEN Datum auf und faellt
            # fuer heute durch.
            treffer = kal.search(start=von, end=bis, event=True, expand=True)
        except Exception as e:
            print(f"  Termine aus {name!r} nicht lesbar: {e}", flush=True)
            treffer = []

        for eintrag in treffer:
            try:
                for komp in eintrag.icalendar_instance.walk("VEVENT"):
                    beginn = komp.get("DTSTART")
                    beginn = beginn.dt if beginn is not None else None
                    termine.append({
                        "zeit":  _uhrzeit_sprechbar(beginn),
                        "titel": _feld(komp, "SUMMARY", "ohne Titel"),
                        "ort":   _feld(komp, "LOCATION"),
                        "_sort": _uhrzeit_sprechbar(beginn) or "00:00",
                    })
            except Exception as e:
                print(f"  Ein Termin liess sich nicht lesen: {e}", flush=True)

        # --- Aufgaben ---
        # Aufgaben ohne Faelligkeitsdatum sind offen, aber nicht "heute".
        # Gezeigt wird, was heute faellig ist oder ueberfaellig.
        try:
            offen = kal.search(todo=True, include_completed=False)
        except Exception as e:
            print(f"  Aufgaben aus {name!r} nicht lesbar: {e}", flush=True)
            offen = []

        for eintrag in offen:
            try:
                for komp in eintrag.icalendar_instance.walk("VTODO"):
                    due = komp.get("DUE")
                    if due is None:
                        continue
                    d = due.dt
                    tag = d.date() if isinstance(d, datetime) else d
                    if tag > von.date():
                        continue          # erst spaeter faellig
                    aufgaben.append({
                        "titel":   _feld(komp, "SUMMARY", "ohne Titel"),
                        "faellig": _uhrzeit_sprechbar(d),
                        "spaet":   tag < von.date(),
                    })
            except Exception as e:
                print(f"  Eine Aufgabe liess sich nicht lesen: {e}",
                      flush=True)

    termine.sort(key=lambda t: t["_sort"])
    for t in termine:
        t.pop("_sort", None)
    return (True, {"termine": termine, "aufgaben": aufgaben,
                   "passwort_aus": woher})


# ------------------------------------------------------------------------------
# Vorlesen
# ------------------------------------------------------------------------------
def _liste_sprechbar(dinge: list) -> str:
    """["a", "b", "c"] -> "a, b und c" — damit es sich sagen laesst."""
    if not dinge:
        return ""
    if len(dinge) == 1:
        return dinge[0]
    return ", ".join(dinge[:-1]) + " und " + dinge[-1]


def ansage() -> tuple:
    """Baut den Satz, den COMTUX vorliest. -> (ok, satz)

    Vollstaendig, nicht gekuerzt: wer nach seinen Terminen fragt, will
    alle hoeren. Ein "und drei weitere" waere genau die Information, die
    fehlt.
    """
    ok, ergebnis = termine_lesen()
    if not ok:
        return (False, ergebnis)

    termine = ergebnis["termine"]
    aufgaben = ergebnis["aufgaben"]

    teile = []

    if not termine:
        teile.append("Heute steht kein Termin im Kalender.")
    else:
        anzahl = len(termine)
        teile.append("Heute " + ("steht ein Termin" if anzahl == 1
                                 else f"stehen {anzahl} Termine")
                     + " im Kalender.")
        for t in termine:
            satz = f"{t['zeit']} Uhr, {t['titel']}" if t["zeit"] \
                   else f"Ganztaegig, {t['titel']}"
            if t["ort"]:
                satz += f", in {t['ort']}"
            teile.append(satz + ".")

    if aufgaben:
        ueberfaellig = [a for a in aufgaben if a["spaet"]]
        heute = [a for a in aufgaben if not a["spaet"]]
        if heute:
            teile.append(("Eine Aufgabe ist heute faellig: "
                          if len(heute) == 1
                          else f"{len(heute)} Aufgaben sind heute faellig: ")
                         + _liste_sprechbar([a["titel"] for a in heute]) + ".")
        if ueberfaellig:
            # Ueberfaellige zuletzt und ausdruecklich benannt — sonst
            # gehen sie zwischen den heutigen unter.
            teile.append(("Ueberfaellig ist " if len(ueberfaellig) == 1
                          else "Ueberfaellig sind ")
                         + _liste_sprechbar([a["titel"]
                                             for a in ueberfaellig]) + ".")

    return (True, " ".join(teile))


# ==============================================================================
# Von Hand pruefen
# ==============================================================================
if __name__ == "__main__":
    ok, grund = eingerichtet()
    print(f"Eingerichtet: {ok}" + (f"  ({grund})" if grund else ""))
    if ok:
        ok2, satz = ansage()
        print(f"\n{satz if ok2 else 'Fehler: ' + satz}")
