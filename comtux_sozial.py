#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT: COMTUX — Bruecke zu Sozial_Multitux
# AUTOR: Heiko Schäfer (TUXPLAYER) — tuxhs.de
# DATUM: 19.10.2026
# VERSION: 1.0.2
# BESCHREIBUNG: Macht aus einem gesprochenen Satz einen Beitrags-ENTWURF
#               in Sozial_Multitux. Nie einen veroeffentlichten Beitrag.
#
# Warum nur Entwurf:
#
#   Whisper verhoert sich. In COMTUX hat genau das schon zweimal Schaden
#   angerichtet — ein verhoertes Wort startete ungefragt Programme
#   (5c262e7), und davor wanderte jeder erkannte Satz von selbst in die
#   Zwischenablage (9fe3571). Beides liess sich zuruecknehmen.
#
#   Ein Beitrag im Internet nicht. Darum endet dieser Weg an der
#   Warteschlange von Sozial_Multitux, und die Freigabe ist ein eigener
#   Weg, den dieses Modul nicht kennt und nicht aufrufen kann.
#
# Warum das Modul getrennt liegt:
#
#   comtux_kern.py weiss nichts ueber soziale Netze, und Sozial_Multitux
#   weiss nichts ueber Spracherkennung. Dazwischen steht genau ein
#   Vertrag: plattform + text -> Entwurf. Import erst im Handler, damit
#   COMTUX ohne dieses Modul unveraendert laeuft — dieselbe Regel wie
#   bei comtux_ollama.py.
#
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================

import json
import os
import string
import time
import urllib.error
import urllib.request
from datetime import datetime

VERSION = "1.0.0"

# ------------------------------------------------------------------------------
# Wo das Backend liegt
# ------------------------------------------------------------------------------
# 127.0.0.1, nicht localhost: localhost kann auf ::1 aufgeloest werden,
# das Backend lauscht aber auf IPv4. Dann laeuft alles und nichts kommt an.
API_BASIS = os.environ.get("COMTUX_SOZIAL_API", "http://127.0.0.1:3000")

_XDG = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
EINGANG = os.environ.get("COMTUX_SOZIAL_EINGANG",
                         os.path.join(_XDG, "sozial_multitux", "eingang"))

# Kurz halten: der Mensch hat gerade gesprochen und wartet auf Antwort.
# Laeuft das Backend nicht, soll COMTUX nach drei Sekunden Bescheid
# geben und nicht still haengen.
ZEITGRENZE = float(os.environ.get("COMTUX_SOZIAL_TIMEOUT", "3"))

# ------------------------------------------------------------------------------
# Plattformen
# ------------------------------------------------------------------------------
# Die Schreibweisen daneben sind keine Zierde: Whisper hoert bei
# Eigennamen regelmaessig daneben, besonders bei den englischen. Was hier
# fehlt, laesst den Befehl ins Leere laufen.
PLATTFORM_ALIAS = {
    "mastodon":  ("mastodon", "masterdon", "mastodont", "mastodons",
                  "mastodo", "master don"),
    "twitter":   ("twitter", "twittr", "twitta", "tvitter", "x"),
    "facebook":  ("facebook", "face book", "fazebook", "feisbuk",
                  "facebuch"),
    "instagram": ("instagram", "insta", "instergram", "instagramm",
                  "inster gram"),
    "linkedin":  ("linkedin", "linked in", "linkt in", "linkedln",
                  "linkein"),
    "threads":   ("threads", "treds", "fredz", "thread"),
}

# Nur diese Satzanfaenge loesen einen Entwurf aus.
#
# Das ist der Kern der Sicherung. _ist_befehlssatz() in comtux_kern.py
# laesst neben einem Alias genau EIN unbekanntes Wort zu — ein Diktat
# mit freiem Text kaeme dort nie durch, und das ist richtig so. Fuer
# diesen Befehl braucht es darum eine eigene Regel: der Auslöser muss am
# ANFANG des Satzes stehen, erst dann ist der Rest Inhalt.
#
# Ein verhoertes Wort mitten im Diktat kann so keinen Beitrag anlegen —
# es muesste am Satzanfang "poste auf mastodon" erfunden werden, und das
# sind drei Woerter in Folge.
VERB_PHRASEN = (
    "poste auf", "poste bei", "poste nach", "poste in", "poste zu",
    "posten auf", "posten bei", "post auf", "post bei",
    "poste", "posten",
    "beitrag auf", "beitrag fuer", "beitrag bei", "beitrag in",
    "neuer beitrag auf", "neuer beitrag fuer", "neuer beitrag bei",
    "entwurf auf", "entwurf fuer", "entwurf bei", "entwurf in",
    "neuer entwurf auf", "neuer entwurf fuer",
    "schreibe auf", "schreibe bei", "schreib auf", "schreib bei",
    "veroeffentliche auf", "veroeffentliche bei",
    "sozialer beitrag auf", "sozialer beitrag fuer",
)

# Woerter, die vor dem Auslöser stehen duerfen. Mehr nicht — jedes
# weitere erlaubte Wort vergroessert das Fenster, in dem ein verhoerter
# Satz doch noch als Befehl durchgeht.
VORLAUF = ("bitte", "mal", "jetzt", "doch", "comtux", "hey", "und",
           "kannst", "du", "koenntest", "wuerdest", "wuerdest du")

# So kurz kann kein gemeinter Beitrag sein. Darunter ist es ein
# abgebrochener Satz oder ein Hoerfehler — dann wird nachgefragt, statt
# einen Entwurf aus Bruchstuecken anzulegen.
MIN_WOERTER = 3
MIN_ZEICHEN = 10

_SATZZEICHEN = string.punctuation + "¿¡…–—„“”»«"


def _putzen(roh: str) -> str:
    """Kleinschreibung, Umlaute wie in COMMANDS, einfache Leerzeichen."""
    t = str(roh or "").lower().strip()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    return " ".join(t.split())


def _vorlauf_abschneiden(text: str) -> str:
    """Entfernt erlaubte Hoeflichkeiten vor dem Auslöser."""
    worte = text.split()
    while worte and worte[0].strip(_SATZZEICHEN) in VORLAUF:
        worte.pop(0)
    return " ".join(worte)


def _ausloeser_liste():
    """Alle Satzanfaenge, die einen Entwurf auslösen: Verb + Plattform.

    Nach Laenge sortiert, laengster zuerst — sonst gewinnt "poste" gegen
    "poste auf" und die Plattform landet im Text. Derselbe Fehler stand
    schon in execute_command, bevor dort nach Alias-Laenge gewaehlt
    wurde: "whatsapp web" landete bei Firefox, weil "web" kuerzer ist
    und frueher stand.
    """
    paare = []
    for plattform, aliase in PLATTFORM_ALIAS.items():
        for verb in VERB_PHRASEN:
            for alias in aliase:
                paare.append((f"{verb} {alias}", plattform))
    paare.sort(key=lambda p: len(p[0]), reverse=True)
    return paare


_AUSLOESER = _ausloeser_liste()


def satz_zerlegen(roh: str):
    """Ist das ein Entwurfs-Befehl? -> (plattform, inhalt) oder None.

    inhalt ist "" wenn der Auslöser stimmt, aber kein Text folgte. Der
    Unterschied ist wichtig: dann hat der Mensch den Befehl gemeint und
    bekommt eine Nachfrage. Bei None war es gar kein Befehl und COMTUX
    schweigt dazu.
    """
    text = _vorlauf_abschneiden(_putzen(roh))
    if not text:
        return None

    for ausloeser, plattform in _AUSLOESER:
        if text == ausloeser:
            return (plattform, "")
        if text.startswith(ausloeser + " "):
            rest = text[len(ausloeser):].strip()
            # Fuellwoerter direkt nach dem Auslöser gehoeren nicht in den
            # Beitrag: "poste auf mastodon folgendes: ..." soll nicht mit
            # "folgendes:" anfangen.
            for fueller in ("folgendes", "folgender text", "den text",
                            "diesen text", "das", "dass", "und zwar"):
                if rest.startswith(fueller + " ") or rest == fueller:
                    rest = rest[len(fueller):].strip(" :,;.")
                    break
            return (plattform, rest.strip(" :,;"))
    return None


def inhalt_pruefen(inhalt: str):
    """Ist der Text brauchbar? -> (True, "") oder (False, Grund zum Sagen)."""
    t = str(inhalt or "").strip()
    if not t:
        return False, "Was soll in dem Beitrag stehen?"
    if len(t) < MIN_ZEICHEN or len(t.split()) < MIN_WOERTER:
        # Nicht einfach anlegen: ein Bruchstueck als Entwurf abzulegen
        # heisst, dass jemand es spaeter liest und nicht mehr weiss, was
        # gemeint war.
        return False, ("Das war mir zu kurz fuer einen Beitrag. "
                       "Sag den Satz noch einmal ganz.")
    return True, ""


# ------------------------------------------------------------------------------
# Zustellung
# ------------------------------------------------------------------------------
def _per_http(nutzlast: dict):
    """Weg 1: COMTUX laeuft nativ und erreicht 127.0.0.1."""
    daten = json.dumps(nutzlast).encode("utf-8")
    anfrage = urllib.request.Request(
        f"{API_BASIS}/api/comtux/entwurf", data=daten,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(anfrage, timeout=ZEITGRENZE) as antwort:
        return json.loads(antwort.read().decode("utf-8"))


def _per_datei(nutzlast: dict):
    """Weg 2: COMTUX laeuft im Container und hat keinen Netzweg zum Host.

    Dieselbe Bauart wie relay_launch() in comtux_kern.py: erst in eine
    Nebendatei, dann umbenennen. Ein Absturz mitten im Schreiben laesst
    sonst halbes JSON liegen, und das Backend wirft es weg — mit dem
    diktierten Text darin.
    """
    os.makedirs(EINGANG, exist_ok=True)
    name = f"entwurf_{int(time.time() * 1000)}.json"
    ziel = os.path.join(EINGANG, name)
    tmp = ziel + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(nutzlast, f, ensure_ascii=False)
    os.replace(tmp, ziel)
    return {"ok": True, "weg": "datei", "datei": ziel}


def entwurf_anlegen(plattform: str, text: str, headless: bool = False):
    """Legt einen Entwurf an. -> (True, weg) oder (False, Grund).

    weg ist "http" oder "datei" — das steht in der Rueckmeldung, damit
    im Protokoll sichtbar ist, welcher Weg getragen hat.
    """
    nutzlast = {
        "plattform": plattform,
        "text": text,
        "quelle": "comtux-sprache",
        "gesprochen_am": datetime.now().isoformat(timespec="seconds"),
    }

    # Im Container gar nicht erst HTTP versuchen: 127.0.0.1 ist dort der
    # Container selbst, der Versuch laeuft in die Zeitgrenze und der
    # Mensch wartet drei Sekunden auf nichts.
    if not headless:
        try:
            antwort = _per_http(nutzlast)
            if antwort.get("ok"):
                return True, "http"
            return False, str(antwort.get("grund") or "Das Backend hat abgelehnt.")
        except urllib.error.HTTPError as e:
            try:
                grund = json.loads(e.read().decode("utf-8")).get("grund")
            except Exception:
                grund = None
            return False, str(grund or f"Das Backend antwortete mit {e.code}.")
        except Exception:
            pass    # kein Backend erreichbar -> Dateiweg

    try:
        _per_datei(nutzlast)
        return True, "datei"
    except Exception as e:
        return False, f"Der Entwurf liess sich nicht ablegen: {e}"


def rueckmeldung(headless: bool = False):
    """Wie viele Entwuerfe warten? -> Satz zum Vorlesen oder None.

    Ohne Backend gibt es keine Antwort: die Entwuerfe liegen dort. Der
    Dateiweg ist eine Einbahnstrasse.
    """
    if headless:
        return None
    try:
        with urllib.request.urlopen(f"{API_BASIS}/api/comtux/rueckmeldung",
                                    timeout=ZEITGRENZE) as antwort:
            daten = json.loads(antwort.read().decode("utf-8"))
        return daten.get("satz")
    except Exception:
        return None
