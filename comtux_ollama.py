#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX) — Ollama LLM Integration
# DATEI        : comtux_ollama.py
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de
# VERSION      : 3.2.12
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
#
# ZWECK        : Ersetzt Fuzzy-Matching durch lokale KI (Ollama gemma4).
#                Versteht natürliche Sprache, beantwortet Fragen, holt Wetter.
#
# MODELL       : gemma4 ist fuer deutsche Sprachsteuerung empfohlen. Welche
#                Groesse genutzt wird, steht in config.json unter "ollama" —
#                aktiv gemma4:12b (8.02 GB), Ziel gemma4:26b (18.73 GB, braucht
#                mehr RAM als dieser Rechner frei hat). Begruendung dort.
#
# VORAUSSETZUNG: Ollama >= 0.21 (0.20.2 weist gemma4 mit HTTP 412 ab),
#                ollama serve + ollama pull gemma4:12b
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================

import os, json, urllib.request, urllib.error, urllib.parse, subprocess, re
from datetime import datetime

# ------------------------------------------------------------------------------
# Konfiguration
# ------------------------------------------------------------------------------
_CFG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "config.json")


def _cfg(section: str) -> dict:
    """
    Liest einen Abschnitt aus config.json.

    Dieses Modul laeuft auch standalone (Selbsttest unten), darum liest es
    die Datei selbst statt sich auf APPCONFIG aus comtux_kern.py zu stuetzen.
    Fehlt die Datei oder ist sie kaputt, bleiben die Defaults stehen.
    """
    try:
        with open(_CFG_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get(section) or {}
    except Exception:
        return {}


_OCFG = _cfg("ollama")
_WCFG = _cfg("wetter")

OLLAMA_URL   = os.environ.get("OLLAMA_URL",   "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", _OCFG.get("modell",
                                                        "gemma4:12b"))
OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT",
                                    _OCFG.get("timeout", 8)))   # Sekunden

# keep_alive -1 haelt das Modell dauerhaft im RAM — der erste Befehl nach dem
# Start wartet dann nicht auf das Laden der Gewichte. Der Wert aus config.json
# gewinnt gegenueber OLLAMA_KEEP_ALIVE im systemd-Dienst, weil die REST-API
# den Request-Wert vorziehen laesst. Eigene ENV-Variable, damit sie nicht mit
# der serverseitigen OLLAMA_KEEP_ALIVE kollidiert.
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE_REQ",
                                   _OCFG.get("keep_alive", -1))

# Thinking kostet Sekunden, die eine Sprachsteuerung nicht hat.
OLLAMA_THINK = bool(_OCFG.get("think", False))

# Wetter ist die einzige Funktion mit Internetkontakt (wttr.in) — siehe
# PRIVACY.md. Abschaltbar ueber config.json → wetter.online.
WETTER_ONLINE = bool(_WCFG.get("online", True))
WETTER_ORT    = str(_WCFG.get("ort") or "")

# Plasma-Konfiguration des Wetter-Widgets. Daraus kommt der Ort, wenn in
# config.json keiner steht.
_PLASMA_APPLETS = os.path.expanduser(
    "~/.config/plasma-org.kde.plasma.desktop-appletsrc")


def _ort_saeubern(roh: str) -> str:
    """Macht aus einer Wetterstations-Kennung einen Ortsnamen.

    KDE speichert je nach Anbieter nicht den Ort, sondern die Kennung
    einer Messstation. Der DWD-Anbieter legt zum Beispiel

        placeDisplayName=Stuttgart-Echt.
        placeInfo=Stuttgart-Echt.|10738

    ab — das ist die Station Stuttgart-Echterdingen (Flughafen),
    abgekuerzt mit Punkt. Unveraendert an wttr.in gegeben ist das
    Unsinn, und zwar stiller Unsinn: gemessen am 10.10.2026 erkennt
    wttr.in darin "Gebroek" in der niederlaendischen Provinz Limburg,
    rund 450 km entfernt, und liefert dafuer brav Werte. COMTUX sagte
    also das Wetter eines fremden Landes an, ohne dass irgendwo ein
    Fehler stand.

    Ein abgekuerzter Zusatz endet auf einem Punkt; davor steht der Ort.
    Aus "Stuttgart-Echt." wird damit "Stuttgart", und das erkennt
    wttr.in richtig (Baden-Wuerttemberg, Deutschland).

    Wer den Ort genau treffen will, traegt ihn in config.json unter
    wetter.ort ein — der hat Vorrang und wird nicht geraten.
    """
    name = str(roh or "").split(",")[0].strip()
    if name.endswith("."):
        kopf = name.rstrip(". ")
        name = kopf.rsplit("-", 1)[0].strip() if "-" in kopf else kopf
    return name.strip()


def kde_wetterort() -> str:
    """
    Der im KDE-Wetter-Widget eingestellte Ort.

    Geprueft am 07.10.2026: KDE legt *keine* Wetterwerte auf Platte ab —
    weder unter ~/.cache noch unter ~/.local/share, auch direkt nach einer
    Aktualisierung nicht. Die Dataengine (plasma_engine_wettercom.so,
    plasma_engine_noaa.so) holt die Werte bei jedem Lauf extern und haelt
    sie nur im Speicher von plasmashell. Lokal lesbar ist deshalb allein
    der eingestellte Ort — und genau der wird hier geholt, damit COMTUX
    den Standort nicht per IP-Abfrage schaetzen muss.

    Rueckgabe: "Kirchentellinsfurt" aus "Kirchentellinsfurt,
    Baden-Wuerttemberg, DE", oder "" wenn kein Widget eingerichtet ist.
    """
    try:
        with open(_PLASMA_APPLETS, encoding="utf-8", errors="replace") as f:
            zeilen = f.read().splitlines()
    except Exception:
        return ""

    in_station = False
    for zeile in zeilen:
        if zeile.startswith("["):
            in_station = zeile.rstrip().endswith("[WeatherStation]")
            continue
        if in_station and zeile.startswith("placeDisplayName="):
            ganz = zeile.split("=", 1)[1].strip()
            # "Kirchentellinsfurt, Baden-Wuerttemberg, DE" → Stadt,
            # "Stuttgart-Echt." (DWD-Station) → "Stuttgart".
            stadt = _ort_saeubern(ganz)
            if stadt and stadt != ganz:
                print(f"  Wetterort aus KDE: '{ganz}' ist eine "
                      f"Stationskennung — gefragt wird nach '{stadt}'. "
                      f"Genauer wird es mit wetter.ort in config.json.",
                      flush=True)
            if stadt:
                return stadt
    return ""

# ------------------------------------------------------------------------------
# System-Prompt: definiert COMTUX-Persönlichkeit und JSON-Ausgabeformat
# ------------------------------------------------------------------------------
_SYSTEM = """\
Du bist COMTUX, ein freundlicher deutscher Sprachassistent auf Linux.
Entwickler: Heiko Schäfer (TUXPLAYER) — tuxhs.de.

Antworte IMMER mit validem JSON in diesem exakten Format:
{{"intent": "...", "command": "...", "antwort": "..."}}

Intent-Regeln mit Beispielen:
- "command"  → NUR bei einem ausdrücklichen Befehl im Imperativ.
  Der Satz muss mit einem Steuerverb beginnen: öffne, starte, schließe,
  beende, stoppe, spiele, mach, zeige, schalte.
  Beispiel: "starte firefox" → {{"intent":"command","command":"firefox","antwort":"Ich öffne Firefox."}}
  Beispiel: "mach mal leiser" → {{"intent":"command","command":"pactl set-sink-volume @DEFAULT_SINK@ -10%","antwort":"Ich mache leiser."}}

  KEIN "command" bei Beschreibungen, Erzählungen oder Absichten, auch
  wenn ein Programmname darin vorkommt. Solche Sätze sind Diktat.
  Beispiel: "ich entwickle gerade eine Webseite" → {{"intent":"dictation","command":"","antwort":""}}
  Beispiel: "ich möchte musik hören" → {{"intent":"dictation","command":"","antwort":""}}
  Beispiel: "ich habe im Internet nachgesehen" → {{"intent":"dictation","command":"","antwort":""}}
  Beispiel: "wir haben die Konsole gestern aufgeräumt" → {{"intent":"dictation","command":"","antwort":""}}

- "dictation" → gesprochener Text, der kein Befehl ist. Nichts ausführen.
  Beispiel: "notiere dass der Kunde morgen anruft" → {{"intent":"dictation","command":"","antwort":""}}

- "weather"  → ALLE Fragen nach Wetter, Temperatur, Regen, Sonne
  Beispiel: "wie wird das Wetter?" → {{"intent":"weather","command":"","antwort":""}}
  Beispiel: "wie ist das Wetter in Berlin?" → {{"intent":"weather","command":"Berlin","antwort":""}}
  Beispiel: "wie wird das Wetter morgen?" → {{"intent":"weather_morgen","command":"","antwort":""}}

- "weather_morgen" → Wetterfragen, die ausdruecklich MORGEN meinen
  Beispiel: "regnet es morgen in Stuttgart?" → {{"intent":"weather_morgen","command":"Stuttgart","antwort":""}}

- "weather_uebermorgen" → Wetterfragen, die UEBERMORGEN meinen
  Beispiel: "wie wird das wetter uebermorgen?" → {{"intent":"weather_uebermorgen","command":"","antwort":""}}

- "time"     → Uhrzeit oder Datum
  Beispiel: "wie spät ist es?" → {{"intent":"time","command":"","antwort":""}}
  Beispiel: "welcher tag ist heute?" → {{"intent":"time","command":"","antwort":""}}

- "question" → Wissensfrage, Unterhaltung, allgemeine Fragen
  Beispiel: "wer hat linux erfunden?" → {{"intent":"question","command":"","antwort":"Linus Torvalds hat Linux 1991 erfunden."}}
  Beispiel: "wie ist mein tagesablauf?" → {{"intent":"question","command":"","antwort":"Das liegt bei dir! Ich empfehle: Aufstehen, Kaffee, Coden."}}

- "unknown"  → gar nicht zuordbar

Befehlskategorien, die immer "command" sind — nimm den Namen links:
- Musik:       "playerctl play" (abspielen), "playerctl pause" (pause),
               "playerctl next" (naechster Song), "playerctl previous"
  Beispiel: "spiel den naechsten song" → {{"intent":"command","command":"playerctl next","antwort":"Naechster Song."}}
- Lautstaerke: "pactl set-sink-volume @DEFAULT_SINK@ +10%" (lauter),
               "pactl set-sink-volume @DEFAULT_SINK@ -10%" (leiser),
               "pactl set-sink-mute @DEFAULT_SINK@ toggle" (stumm)
  Beispiel: "mach mal leiser" → {{"intent":"command","command":"pactl set-sink-volume @DEFAULT_SINK@ -10%","antwort":"Ich mache leiser."}}
- System:      "__alle_schliessen__" (alle Programme schliessen),
               "loginctl lock-session" (sperren), "systemctl poweroff"
  Beispiel: "schliess alle programme" → {{"intent":"command","command":"__alle_schliessen__","antwort":"Ich schliesse alle Programme."}}

Verfügbare Befehle:
{commands}

Wichtig: antwort immer auf Deutsch, max 2 Sätze, kein Markdown.
"""

# ------------------------------------------------------------------------------
# Wetter via wttr.in (kostenlos, kein API-Key)
# ------------------------------------------------------------------------------
def _wttr(url: str, timeout: int = 5) -> str:
    """Eine wttr.in-Abfrage. Gibt den Rohtext zurueck oder '' bei Fehler."""
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "COMTUX/3.2 (tuxhs.de)"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", errors="replace").strip()
    except Exception:
        return ""


def _vorhersage(ort: str, ort_q: str, index: int, wort: str) -> str:
    """Eine Tagesvorhersage von wttr.in. index: 0 heute, 1 morgen, 2 uebermorgen."""
    roh = _wttr(f"https://wttr.in/{ort_q}?format=j1&lang=de", timeout=8)
    if roh:
        try:
            daten = json.loads(roh)
            tagdaten = daten["weather"][index]
            tmin = tagdaten["mintempC"]
            tmax = tagdaten["maxtempC"]
            # Mittagswert (hourly ist in 3-Stunden-Schritten) als
            # repraesentative Beschreibung des Tages.
            mittag = tagdaten["hourly"][4]
            beschr = (mittag.get("lang_de", [{}])[0].get("value")
                      or mittag["weatherDesc"][0]["value"]).strip()
            regen = mittag.get("chanceofrain", "0")
            satz = (f"{wort} in {ort}: {beschr}, "
                    f"{tmin} bis {tmax} Grad, "
                    f"Regenwahrscheinlichkeit {regen} Prozent")
            wind = mittag.get("windspeedKmph")
            if wind:
                satz += f", Wind {wind} Kilometer pro Stunde"
            return satz + "."
        except (KeyError, IndexError, ValueError, json.JSONDecodeError):
            pass
    return f"Die Vorhersage für {wort.lower()} konnte ich nicht laden."


_WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag",
               "Freitag", "Samstag", "Sonntag"]


def _letzter_vorhersagetag() -> str:
    """Der letzte Tag, den wttr.in liefert — heute plus zwei."""
    return _WOCHENTAGE[(datetime.now().weekday() + 2) % 7]


def _wochenend_tag() -> tuple:
    """
    Welcher Vorhersagetag ist "das Wochenende"?

    wttr.in liefert nur heute, morgen und uebermorgen. Liegt Samstag
    oder Sonntag in diesem Fenster, wird dieser Tag genommen; sonst
    sagt COMTUX ehrlich, dass die Vorhersage nicht so weit reicht.

    Rueckgabe: (index, bezeichnung) oder (None, "") wenn zu weit weg.
    """
    heute = datetime.now().weekday()          # Mo = 0 ... So = 6
    for versatz in (0, 1, 2):
        wochentag = (heute + versatz) % 7
        if wochentag in (5, 6):               # Samstag, Sonntag
            name = "Samstag" if wochentag == 5 else "Sonntag"
            return versatz, name
    return None, ""


def _get_weather(city: str = "", tag: str = "heute") -> str:
    """
    Holt Wetterdaten von wttr.in.

    city leer  → Ort aus config.json, sonst aus dem KDE-Wetter-Widget.
                 Findet sich keiner, wird nicht abgefragt.
    tag        → "heute" (aktuelle Lage), "morgen" oder "uebermorgen".

    Kein API-Key, keine IP-Ortung: uebertragen wird ausschliesslich der
    Ortsname, den du selbst eingestellt hast — siehe PRIVACY.md.
    """
    if not WETTER_ONLINE:
        return "Die Wetterabfrage ist in der Konfiguration abgeschaltet."

    # Reihenfolge: im Satz genannt → config.json → KDE-Widget.
    # Bleibt alles leer, wird NICHT abgefragt: ein leerer Pfad liesse
    # wttr.in den Ort aus der IP-Adresse schaetzen, und genau diese
    # Ortung soll nicht stattfinden.
    ort = (city or WETTER_ORT or kde_wetterort()).strip()
    if not ort:
        return ("Ich weiß nicht, für welchen Ort. "
                "Bitte Wetter in KDE einrichten.")
    ort_q = urllib.parse.quote(ort)

    if tag == "wochenende":
        index, wort = _wochenend_tag()
        if index is None:
            # Frueher hiess es "reicht nur drei Tage" — das wurde als
            # "drei Tage ab morgen" gelesen. Jetzt steht der konkrete
            # letzte Tag drin, dann gibt es keine Rechnerei.
            return (f"Das Wochenende kann ich noch nicht sagen. "
                    f"Die Vorhersage reicht nur bis {_letzter_vorhersagetag()}.")
        if index == 0:
            tag = "heute"                     # es IST Wochenende
        else:
            return _vorhersage(ort, ort_q, index, wort)

    if tag in ("morgen", "uebermorgen"):
        # wttr.in liefert drei Tage: [0] heute, [1] morgen, [2] uebermorgen.
        index = 1 if tag == "morgen" else 2
        wort  = "Morgen" if tag == "morgen" else "Übermorgen"
        return _vorhersage(ort, ort_q, index, wort)

    # heute / aktuell
    #
    # Frueher kam hier nur "Kirchentellinsfurt: Regen +11 Grad". Im
    # Betrieb am 13.10.2026 kam darauf prompt die Rueckfrage: "das weiss
    # ich ja schon, aber ich wollte wissen, ob es regnet und ob ich
    # rausgehen kann." Fuer morgen nannte COMTUX die
    # Regenwahrscheinlichkeit laengst, fuer heute nicht.
    #
    # Genommen wird der HOECHSTE Wert der noch kommenden Stunden, nicht
    # der des ganzen Tages: ob es heute Nacht um drei geregnet hat,
    # aendert nichts mehr an der Frage, ob man jetzt losgehen kann.
    roh = _wttr(f"https://wttr.in/{ort_q}?format=j1&lang=de", timeout=8)
    if roh:
        try:
            daten = json.loads(roh)
            jetzt = daten["current_condition"][0]
            grad = jetzt["temp_C"]
            beschr = (jetzt.get("lang_de", [{}])[0].get("value")
                      or jetzt["weatherDesc"][0]["value"]).strip()

            stunde = datetime.now().hour
            regen = []
            for eintrag in daten["weather"][0]["hourly"]:
                # "time" steht als "0", "300", "600" ... fuer 0, 3, 6 Uhr.
                try:
                    wann = int(eintrag.get("time", "0")) // 100
                except ValueError:
                    continue
                if wann >= stunde:
                    try:
                        regen.append(int(eintrag.get("chanceofrain", "0")))
                    except ValueError:
                        pass

            satz = f"{ort}: {beschr}, {grad} Grad"
            if regen:
                hoechst = max(regen)
                satz += (f", Regenwahrscheinlichkeit {hoechst} Prozent"
                         if hoechst else ", kein Regen erwartet")
            wind = jetzt.get("windspeedKmph")
            if wind:
                satz += f", Wind {wind} Kilometer pro Stunde"
            return satz + "."
        except (KeyError, IndexError, ValueError, json.JSONDecodeError):
            pass

    # Rueckfall: Kurzformat, dann das ausfuehrlichere.
    for fmt in [f"https://wttr.in/{ort_q}?format=3&lang=de",
                f"https://wttr.in/{ort_q}?format=%l:+%C+%t+%h+Luftfeuchtigkeit&lang=de"]:
        text = _wttr(fmt)
        if text and len(text) > 3 and "Unknown location" not in text:
            return text
    return "Wetterdaten konnten nicht geladen werden."


# ------------------------------------------------------------------------------
# Ollama REST-API Aufruf
# ------------------------------------------------------------------------------
def _call_ollama(user_text: str, system_prompt: str) -> dict:
    """
    Ruft Ollama API auf und gibt geparste JSON-Antwort zurück.
    Nutzt format='json' → garantiert valides JSON.
    temperature=0.1 → reproduzierbar, keine Halluzinationen.
    """
    payload = json.dumps({
        "model":      OLLAMA_MODEL,
        "prompt":     user_text,
        "system":     system_prompt,
        "stream":     False,
        "format":     "json",
        # Modell im RAM halten (siehe OLLAMA_KEEP_ALIVE oben).
        "keep_alive": OLLAMA_KEEP_ALIVE,
        # Thinking aus: eine Sprachsteuerung darf nicht erst nachdenken.
        "think":      OLLAMA_THINK,
        "options": {
            "temperature":   0.1,
            "num_predict":   150,
            "repeat_penalty": 1.1,
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as r:
            data    = json.load(r)
            raw     = data.get("response", "{}")
            parsed  = json.loads(raw)
            return parsed
    except urllib.error.URLError:
        return {"intent": "unknown", "command": "", "antwort": ""}
    except (json.JSONDecodeError, KeyError):
        return {"intent": "unknown", "command": "", "antwort": ""}
    except Exception:
        return {"intent": "unknown", "command": "", "antwort": ""}


# ------------------------------------------------------------------------------
# Hilfsfunktion: COMMANDS-Dict → lesbare Liste für System-Prompt
# ------------------------------------------------------------------------------
def _commands_to_text(commands: dict) -> str:
    lines = []
    for name, aliases in commands.items():
        if name.startswith("__"):
            continue
        preview = ", ".join(str(a) for a in aliases[:4] if isinstance(a, str))
        lines.append(f"  {name}: {preview}")
    return "\n".join(lines[:50])


# ==============================================================================
# OllamaParser — Drop-in Ersatz / Erweiterung für Fuzzy-Matching
# ==============================================================================
# ==============================================================================
# Imperativ-Schranke — wann ist ein Satz ein Steuerbefehl?
# ==============================================================================
# Der Anlass, nachgewiesen im Befehlsverlauf (comtux.db, 11.10.2026
# 08:58:29). Gesagt wurde ein Diktatsatz:
#
#   "das wurde aber spottlich bis in dieses jahres jetzt dann auch nur
#    fuer app eine webseite zu entwickeln."
#
# Firefox ging auf. Nicht das LLM war schuld — es hat den Satz nie
# gesehen. Zugeschlagen hat der Schluesselwort-Vorcheck unten:
# _KEYWORD_CMD fuehrt fuer "firefox" das Wort "webseite", und geprueft
# wurde mit einer reinen Teilstring-Suche ueber den ganzen Satz. Dasselbe
# traf "ich habe im internet nachgesehen" und "wir haben die konsole
# gestern aufgeraeumt".
#
# Der zweite Weg war der Prompt selbst. Dort stand als Beispiel
#
#   "ich moechte musik hoeren" -> {"intent":"command","command":"vlc"}
#
# also eine Ich-Beschreibung, die ausdruecklich als Befehl gelehrt wurde.
#
# Die Regel ab jetzt: Ein Systembefehl loest NUR aus, wenn der Satz mit
# einem Steuerverb im Imperativ beginnt. Alles andere ist Diktat.
#
# Warum eine Positivliste und keine Liste verbotener Woerter: "entwickle"
# ist selbst imperativisch gebaut ("entwickle eine Webseite"), und es
# gibt beliebig viele solche Verben. Aufzaehlen laesst sich nur, was
# COMTUX wirklich steuern kann — das sind diese hier.
#
# Verwandt, aber nicht dasselbe: _ist_befehlssatz() in comtux_kern.py
# prueft, ob um einen BEKANNTEN Alias herum nur Beiwoerter stehen. Das
# traegt nicht, wenn das LLM einen Befehl erst aus freiem Text
# erfindet — dann gibt es keinen Alias, an dem man messen koennte.

# Woerter, die einen Steuerbefehl eroeffnen duerfen.
STEUER_KOPF = {
    # starten, oeffnen
    "oeffne", "oeffnen", "starte", "start", "starten", "fahre", "rufe",
    "ruf", "lade",
    # beenden
    "schliesse", "schliess", "beende", "stoppe", "stopp", "stop",
    "schliessen", "beenden", "kill", "toete",
    # steuern
    "mach", "mache", "macht", "spiel", "spiele", "abspielen", "pausiere",
    "wechsle", "zeige", "zeig", "setze", "schalte", "dreh", "drehe",
    "sperre", "sperr", "druecke", "tippe", "kopiere", "poste", "posten",
    # Kopfwoerter, die ohne Verb schon ein Befehl sind
    "lauter", "leiser", "stumm", "weiter", "pause", "naechster",
    "naechste", "vorheriger", "vorherige", "hilfe",
}

# Darf vor dem Steuerverb stehen, ohne den Befehl zu einem Satz zu machen.
STEUER_VORLAUF = ("bitte", "mal", "jetzt", "doch", "hey", "comtux", "und",
                  "dann", "also", "so", "ok", "okay", "kurz", "schnell",
                  "gleich")

# Steht direkt hinter dem Verb ein Personalpronomen, ist es eine
# Aussage, kein Befehl: "mach ich gleich", "zeige ich dir spaeter",
# "starte ich nachher". Deutsch stellt dafuer um, das Verb steht vorn
# wie im Imperativ — nur folgt ein Subjekt.
STEUER_SUBJEKT = {"ich", "wir", "du", "er", "sie", "es", "man", "ihr"}

# Ein Steuerbefehl ist kurz. Mehr Woerter heissen Erzaehlung, auch wenn
# vorne zufaellig ein Steuerverb steht ("mach dir keine Sorgen, ich habe
# gestern die ganze Webseite ...").
STEUER_MAX_WORTE = 8


def _steuer_putzen(roh: str) -> str:
    """Kleinschreibung, Umlaute wie in COMMANDS, einfache Leerzeichen."""
    t = str(roh or "").lower().strip()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    return " ".join(t.split())


def ist_steuerbefehl(text: str) -> bool:
    """Ist das ein Steuerbefehl im Imperativ — oder eine Beschreibung?

    True  nur fuer Saetze, die mit einem Steuerverb beginnen und kurz
          sind: "oeffne firefox", "mach mal leiser", "spiel den
          naechsten song".
    False fuer alles, was erzaehlt oder erklaert: "ich entwickle gerade
          eine webseite", "ich moechte musik hoeren", "wir haben die
          konsole aufgeraeumt".

    Bewusst NICHT geprueft wird, ob ein Programmname vorkommt. Ein
    Programmname in einem Diktatsatz ist der Normalfall und war genau
    der Fehler — gesprochen wurde ueber eine Webseite, geoeffnet wurde
    ein Browser.
    """
    import string as _s
    zeichen = _s.punctuation + "¿¡…–—„“”»«"

    worte = [w.strip(zeichen) for w in _steuer_putzen(text).split()
             if w.strip(zeichen)]
    while worte and worte[0] in STEUER_VORLAUF:
        worte.pop(0)
    if not worte:
        return False
    if len(worte) > STEUER_MAX_WORTE:
        return False
    if worte[0] not in STEUER_KOPF:
        return False
    if len(worte) > 1 and worte[1] in STEUER_SUBJEKT:
        return False
    return True


class OllamaParser:
    """
    Verarbeitet Sprachbefehle via lokalem LLM (Ollama).

    Gibt (handled: bool, antwort: str) zurück.

    Reihenfolge im audio_loop:
      1. OllamaParser
      2. execute_command() Fuzzy-Fallback
    """

    def __init__(self, commands: dict, gui=None):
        self.commands  = commands
        self.gui       = gui
        self._system   = _SYSTEM.format(commands=_commands_to_text(commands))
        self._ok       = None   # None = noch nicht geprüft

    # ------------------------------------------------------------------
    def verfuegbar(self) -> bool:
        """Prüft ob Ollama erreichbar ist (einmalig gecacht)."""
        if self._ok is None:
            try:
                with urllib.request.urlopen(
                        f"{OLLAMA_URL}/api/tags", timeout=2) as r:
                    self._ok = r.status == 200
            except Exception:
                self._ok = False
        return self._ok

    # ------------------------------------------------------------------
    # Keyword-Listen für sichere Intent-Erkennung ohne LLM
    _WEATHER_KW = ["wetter", "temperatur", "regen", "sonne", "schnee",
                   "grad", "kalt", "warm", "bewölkt", "bewoelkt", "nebel",
                   "wind", "vorhersage", "regnet", "schneit"]
    # Nur in Verbindung mit einem Wetter-Wort ausgewertet — "morgen" allein
    # ist meistens eine Begruessung, kein Wetterwunsch.
    _MORGEN_KW  = ["morgen", "am naechsten tag", "am nächsten tag"]
    # Muss VOR _MORGEN_KW geprueft werden: "uebermorgen" enthaelt "morgen".
    _UEBERMORGEN_KW = ["uebermorgen", "übermorgen", "in zwei tagen"]
    _WOCHENENDE_KW  = ["wochenende", "samstag", "sonntag"]
    # Beide Schreibweisen, wie oben bei "bewölkt"/"bewoelkt":
    # normalize_text() faltet keine Umlaute, Whisper liefert aber nicht
    # immer welche. Fehlte die zweite Form, lief der Befehl ins LLM und
    # damit in die CPU-Wartezeit, statt sofort beantwortet zu werden.
    _TIME_KW    = ["wie spät", "wie spaet", "uhrzeit", "welcher tag",
                   "welches datum", "wochentag", "wie viel uhr"]
    # Direkte Keyword→Befehl Zuordnung als schnelle Abkürzung
    _KEYWORD_CMD = {
        "vlc":      ["musik hören", "musik abspielen", "video abspielen",
                     "film schauen", "lied abspielen", "music"],
        "firefox":  ["browser öffnen", "internet", "webseite", "surfen"],
        "terminal": ["terminal", "konsole", "bash", "kommandozeile"],
    }

    def verarbeite(self, text: str, execute_fn=None):
        """
        Hauptmethode: Sprachbefehl → (handled, antwort).
        handled=True  → COMTUX hat vollständig reagiert
        handled=False → Fuzzy-Matching übernimmt

        execute_fn: optionaler Callback zum Ausführen eines Befehls
                    execute_fn(command_key) → bool
        """
        if not self.verfuegbar():
            return False, ""

        text_lc = text.lower()

        # ── Keyword-Pre-Check: direkte Befehle ───────────────────────
        # Zwei Schranken davor, beide aus einem belegten Fehler:
        #
        #   1. Der Satz muss ein Imperativ sein. Vorher genuegte das
        #      Wort "webseite" irgendwo im Text, und "... fuer app eine
        #      webseite zu entwickeln" startete Firefox (comtux.db,
        #      11.10.2026 08:58:29).
        #   2. Wortgrenzen statt Teilstring. "music" traf sonst in
        #      "musical" und "musiker", "internet" in "internetseite".
        #
        # Dass hier ueberhaupt noch etwas ankommt, ist selten: diese
        # Methode laeuft erst, wenn execute_command() den Satz nicht
        # erkannt hat — echte Imperative wie "oeffne firefox" sind dann
        # schon weg. Fast jedes Schluesselwort unten dupliziert ohnehin
        # einen Alias aus APP_REGISTRY.
        if ist_steuerbefehl(text):
            for cmd_key, keywords in self._KEYWORD_CMD.items():
                if any(re.search(r"\b" + re.escape(kw) + r"\b", text_lc)
                       for kw in keywords):
                    matched = self._find_command(cmd_key)
                    if matched:
                        if execute_fn:
                            execute_fn(matched)
                        return True, f"Ich starte {matched}."

        # ── Keyword-Pre-Check: Wetter ─────────────────────────────────
        # Laeuft ohne LLM — die Wetterbefehle funktionieren also auch, wenn
        # das Modell fehlt oder noch geladen wird.
        if any(kw in text_lc for kw in self._WEATHER_KW):
            # "guten morgen" soll keine Vorhersage ausloesen.
            if any(kw in text_lc for kw in self._WOCHENENDE_KW):
                tag = "wochenende"
            elif any(kw in text_lc for kw in self._UEBERMORGEN_KW):
                tag = "uebermorgen"
            elif (any(kw in text_lc for kw in self._MORGEN_KW)
                    and "guten morgen" not in text_lc):
                tag = "morgen"
            else:
                tag = "heute"
            wetter = _get_weather(self._stadt(text), tag)
            rede   = wetter if wetter else "Wetterdaten nicht verfügbar."
            return True, rede

        # ── Keyword-Pre-Check: Uhrzeit ────────────────────────────────
        if any(kw in text_lc for kw in self._TIME_KW):
            now  = datetime.now()
            rede = (f"Es ist {now.strftime('%H:%M')} Uhr, "
                    f"der {now.strftime('%-d. %-m. %Y')}.")
            return True, rede

        # ── Ollama LLM ────────────────────────────────────────────────
        result  = _call_ollama(text, self._system)
        intent  = result.get("intent",  "unknown").lower()
        command = result.get("command", "").strip().lower()
        antwort = result.get("antwort", "").strip()

        if intent in ("weather", "weather_morgen", "weather_uebermorgen"):
            tag = {"weather_morgen": "morgen",
                   "weather_uebermorgen": "uebermorgen"}.get(intent, "heute")
            wetter = _get_weather(command, tag)
            return True, wetter or antwort

        if intent == "time":
            now = datetime.now()
            return True, (f"Es ist {now.strftime('%H:%M')} Uhr, "
                          f"der {now.strftime('%-d. %-m. %Y')}.")

        if intent == "question" and antwort:
            return True, antwort

        if intent == "command" and command:
            # Geprueft wird der GESPROCHENE Satz, nicht der Befehl, den
            # das Modell daraus gemacht hat. Genau darin lag die zweite
            # Haelfte des Fehlers: aus einer Beschreibung formuliert das
            # Modell einen saubereren Befehl ("firefox") als jeder
            # Mensch — und an dem ist nicht mehr zu erkennen, dass
            # niemand ihn gegeben hat.
            #
            # Der Prompt hat das aktiv gelehrt. Dort stand als Beispiel
            # "ich moechte musik hoeren" -> vlc. Das Beispiel ist jetzt
            # umgedreht, aber ein Prompt ist eine Bitte, keine Garantie:
            # ein Modell kann ihn jederzeit ignorieren. Darum steht die
            # Schranke hier im Code.
            if not ist_steuerbefehl(text):
                return False, ""
            matched = self._find_command(command)
            if matched:
                if execute_fn:
                    execute_fn(matched)
                return True, antwort or f"Ich starte {matched}."
            # Name nicht im Dict → Fuzzy-Fallback übernimmt
            return False, antwort

        return False, ""

    # ------------------------------------------------------------------
    def modell_vorhanden(self) -> bool:
        """
        Prueft, ob das eingestellte Modell wirklich geladen werden kann.

        verfuegbar() sagt nur, dass der Dienst antwortet — fehlt das Modell,
        laeuft jede Anfrage ins Leere und COMTUX faellt still auf
        Fuzzy-Matching zurueck. Diese Pruefung macht das beim Start sichtbar.
        """
        try:
            with urllib.request.urlopen(
                    f"{OLLAMA_URL}/api/tags", timeout=3) as r:
                namen = [m.get("name", "")
                         for m in json.load(r).get("models", [])]
        except Exception:
            return False
        # "gemma4:12b" trifft auch, wenn Ollama es als "gemma4:12b" fuehrt;
        # ohne Tag angegeben zaehlt jeder Tag des Modells.
        if ":" in OLLAMA_MODEL:
            return OLLAMA_MODEL in namen
        return any(n.split(":")[0] == OLLAMA_MODEL for n in namen)

    # ------------------------------------------------------------------
    @staticmethod
    def _stadt(text: str) -> str:
        """
        Zieht einen Ortsnamen aus dem Satz ("Wetter in Berlin" → "Berlin").

        Findet sich keiner, bleibt es leer — dann entscheidet config.json
        bzw. wttr.in per IP. Mehrteilige Namen wie "Bad Cannstatt" sind
        mitgefasst, Fuellwoerter dahinter ("in Berlin morgen") nicht.
        """
        m = re.search(r'\bin\s+((?:[A-ZÄÖÜ][a-zäöüß\-]+)(?:\s+[A-ZÄÖÜ][a-zäöüß\-]+)?)',
                      text)
        if not m:
            return ""
        ort = m.group(1).strip()
        # Satzreste, die wie ein Ort aussehen, aber keiner sind.
        if ort.lower() in ("der", "die", "das", "den", "dem", "morgen",
                           "deutschland"):
            return ""
        return ort

    # ------------------------------------------------------------------
    def _find_command(self, llm_command: str) -> str:
        """
        Findet den echten Befehls-Key im COMMANDS-Dict.
        Gibt den Key zurück (für execute_command) oder '' wenn nicht gefunden.
        """
        llm_lc = llm_command.lower()
        # 1. Exakter Match auf Key
        if llm_lc in self.commands:
            return llm_lc
        # 2. Key enthält LLM-Antwort
        for key in self.commands:
            if key.startswith("__"):
                continue
            if llm_lc in key.lower() or key.lower() in llm_lc:
                return key
        # 3. Alias-Match
        for key, aliases in self.commands.items():
            if key.startswith("__"):
                continue
            for alias in aliases:
                if isinstance(alias, str) and (
                        llm_lc in alias.lower() or alias.lower() in llm_lc):
                    return key
        return ""


# ==============================================================================
# Standalone-Test
# ==============================================================================
if __name__ == "__main__":
    test_commands = {
        "firefox":   ["firefox starten", "browser öffnen", "internet"],
        "vlc":       ["vlc starten", "musik abspielen", "video abspielen"],
        "terminal":  ["terminal öffnen", "konsole", "bash"],
        "licht_an":  ["licht an", "lampe an", "hell machen"],
        "licht_aus": ["licht aus", "lampe aus", "dunkel machen"],
    }

    parser = OllamaParser(test_commands)
    if not parser.verfuegbar():
        print("❌ Ollama nicht erreichbar — starte: ollama serve")
        exit(1)

    tests = [
        "wie wird das Wetter heute?",
        "ich möchte musik hören",
        "öffne den Browser",
        "wie spät ist es?",
        "wer hat Linux erfunden?",
        "mach das Licht an",
    ]

    print(f"\nOllama Test — Modell: {OLLAMA_MODEL}\n{'─'*50}")
    for t in tests:
        handled, antwort = parser.verarbeite(t)
        status = "✓" if handled else "✗ (Fallback)"
        print(f"  [{status}] '{t}'")
        if antwort:
            print(f"         → {antwort}")
    print()
