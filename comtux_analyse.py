#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT      : COMTUX — Audio-Analyse (SoX, aubio, Tony)
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de — comtux.app
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
# VERSION      : 1.0.4
# BESCHREIBUNG : Pegel, Kennwerte und Tonhoehenverlauf einer Aufnahme.
#                Reine Logik, ohne Oberflaeche — damit sie sich pruefen
#                laesst und sowohl in 3.9 (Tkinter) als auch in 4.0
#                (CustomTkinter) benutzt werden kann.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
#
# WAS TONY KANN UND WAS NICHT
#
#   Gebeten war um eine "Schnittstelle fuer Tony (Pitch-Analyse)". Die
#   gibt es nicht. Nachgesehen am 15.10.2026:
#
#       tony --help
#       Usage: tony [--no-audio] [--no-sonification]
#                   [--no-spectrogram] [<file> ...]
#
#   Das ist alles. Tony ist ein interaktives Programm zum Annotieren von
#   Tonhoehen — ein AppImage mit Qt-Oberflaeche, ohne Stapelbetrieb,
#   ohne Export auf der Befehlszeile. Es kann COMTUX keine Zahlen
#   zurueckgeben, egal wie man es aufruft.
#
#   Darum die ehrliche Aufteilung:
#
#     SoX         Kennwerte der Aufnahme — Spitze, Effektivwert,
#                 Gleichspannungsanteil, grobe Frequenz.
#     aubiopitch  Der Tonhoehenverlauf ueber die Zeit. Rechnet mit YIN,
#                 derselben Familie wie Tonys pYIN — Tony benutzt die
#                 wahrscheinlichkeitsbasierte Fassung davon.
#     Tony        Uebergabe. Wie beim Terminal im Update-Modul: COMTUX
#                 reicht die Datei hinueber, und dort arbeitet ein
#                 Mensch damit weiter. Das ist Tonys Staerke und soll
#                 nicht nachgebaut werden.
#
#   Lieber eine Uebergabe, die ehrlich heisst, was sie ist, als eine
#   "Schnittstelle", die in Wahrheit nur ein Fenster aufmacht.
# ==============================================================================
"""Audio-Analyse fuer COMTUX — Kennwerte, Tonhoehe, Uebergabe an Tony."""
import math
import os
import re
import shutil
import subprocess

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

# Unter diesem Pegel gilt eine Aufnahme als stumm. Derselbe Wert wie
# PEGEL_STUMM in comtux_kern.py — zwei Grenzen fuer dieselbe Frage waeren
# eine zu viel.
PEGEL_STUMM = 0.002

# aubiopitch meldet 0.000000, wenn es keine Tonhoehe findet (Stille,
# Rauschen, Konsonanten). Diese Punkte gehoeren nicht in den Verlauf.
# Dazu eine Spanne, in der eine menschliche Stimme ueberhaupt liegen
# kann: unter 50 Hz ist Brummen, ueber 2000 Hz kein Grundton mehr.
STIMME_MIN_HZ = 50.0
STIMME_MAX_HZ = 2000.0

NOTEN = ("C", "Cis", "D", "Dis", "E", "F", "Fis", "G", "Gis", "A", "Ais", "H")


def werkzeuge() -> dict:
    """Was ist auf diesem Rechner da? -> {name: pfad-oder-leer}"""
    return {name: (shutil.which(name) or "")
            for name in ("sox", "soxi", "aubiopitch", "tony",
                         "sonic-visualiser")}


def fehlende_werkzeuge() -> str:
    """'' wenn das Noetige da ist, sonst ein Satz, was fehlt."""
    da = werkzeuge()
    fehlt = []
    if not da["sox"]:
        fehlt.append("sox (Kennwerte) — sudo pacman -S sox")
    if not da["aubiopitch"]:
        fehlt.append("aubiopitch (Tonhoehe) — sudo pacman -S aubio")
    return "\n".join(fehlt)


# ──────────────────────────────────────────────────────────────────────
# Noten
# ──────────────────────────────────────────────────────────────────────

def note_aus_hz(hz: float, kammerton: float = 440.0) -> tuple:
    """Frequenz -> (Notenname, Abweichung in Cent).

    440 Hz ist das a' und liegt auf MIDI-Nummer 69. Von dort rechnet
    sich jede andere Note ueber zwoelf gleich grosse Halbtonschritte je
    Oktave: n = 69 + 12 * log2(f / 440).

    Die Abweichung in Cent (ein Hundertstel Halbton) sagt, wie sauber
    getroffen wurde. Mehr als 50 Cent gibt es nicht — dann ist die
    Nachbarnote naeher.
    """
    if not hz or hz <= 0:
        return "", 0.0
    halbtoene = 12.0 * math.log2(hz / kammerton) + 69.0
    naechste = int(round(halbtoene))
    cent = (halbtoene - naechste) * 100.0
    name = NOTEN[naechste % 12]
    oktave = naechste // 12 - 1
    return f"{name}{oktave}", cent


# ──────────────────────────────────────────────────────────────────────
# SoX — Kennwerte
# ──────────────────────────────────────────────────────────────────────

def sox_kennwerte(datei: str, zeitgrenze: int = 60) -> dict:
    """Kennwerte einer Aufnahme ueber "sox <datei> -n stat".

    Rueckgabe-Schluessel: dauer_s, spitze, rms, gleichanteil,
    grob_hz, fehler.

    SoX schreibt diese Auskunft auf die FEHLERausgabe, nicht auf die
    Standardausgabe. Das ist kein Fehler, sondern Absicht: stdout
    bleibt frei fuer Tondaten, damit sich Befehle verketten lassen.
    Wer hier stdout liest, bekommt eine leere Antwort und sucht lange.
    """
    ergebnis = {"dauer_s": 0.0, "spitze": 0.0, "rms": 0.0,
                "gleichanteil": 0.0, "grob_hz": 0.0, "fehler": ""}
    if not shutil.which("sox"):
        ergebnis["fehler"] = "sox ist nicht installiert."
        return ergebnis
    if not os.path.exists(datei):
        ergebnis["fehler"] = f"Datei nicht gefunden: {datei}"
        return ergebnis
    try:
        r = subprocess.run(["sox", datei, "-n", "stat"],
                           capture_output=True, text=True,
                           timeout=zeitgrenze)
    except subprocess.TimeoutExpired:
        ergebnis["fehler"] = "sox hat zu lange gebraucht."
        return ergebnis
    except OSError as e:
        ergebnis["fehler"] = f"sox liess sich nicht starten: {e}"
        return ergebnis

    felder = {
        "Length (seconds)":  "dauer_s",
        "Maximum amplitude": "spitze",
        "RMS     amplitude": "rms",
        "Mean    amplitude": "gleichanteil",
        "Rough   frequency": "grob_hz",
    }
    for zeile in (r.stderr or "").splitlines():
        for suchen, schluessel in felder.items():
            if zeile.startswith(suchen):
                try:
                    ergebnis[schluessel] = float(zeile.split(":", 1)[1])
                except (ValueError, IndexError):
                    pass
    if not any((ergebnis["dauer_s"], ergebnis["spitze"], ergebnis["rms"])):
        ergebnis["fehler"] = ((r.stderr or "").strip().splitlines() or
                              ["sox lieferte keine Kennwerte."])[0]
    return ergebnis


def pegel_beurteilen(kw: dict) -> tuple:
    """-> (ampel, satz). Was die Zahlen fuer die Aufnahme bedeuten.

    Die Grenzen stammen aus der Arbeit am Mikrofon dieser Woche:
    gemessen wurden 0.00002 bei einem stummen Eingang, 0.0057 beim
    Shure SM7B am leise eingestellten Vorverstaerker und 0.27 beim
    papalook. Darueber faengt Uebersteuerung an.
    """
    if kw.get("fehler"):
        return "rot", kw["fehler"]
    spitze, rms = kw.get("spitze", 0.0), kw.get("rms", 0.0)
    if spitze >= 0.99:
        return "rot", (f"Uebersteuert — die Spitze liegt bei {spitze:.2f}. "
                       f"Der Ton ist oben abgeschnitten; am Vorverstaerker "
                       f"zurueckdrehen.")
    if spitze < PEGEL_STUMM:
        return "rot", (f"Praktisch stumm (Spitze {spitze:.5f}). Entweder "
                       f"ist nichts angekommen oder der Regler steht zu "
                       f"weit unten.")
    if spitze < 0.05:
        return "gelb", (f"Sehr leise (Spitze {spitze:.3f}). Whisper kommt "
                        f"damit meist zurecht, lauter waere sicherer.")
    if spitze > 0.9:
        return "gelb", (f"Dicht an der Grenze (Spitze {spitze:.2f}). Noch "
                        f"heil, aber eine laute Silbe reicht zum Anschlagen.")
    abw = abs(kw.get("gleichanteil", 0.0))
    if abw > 0.01:
        return "gelb", (f"Pegel in Ordnung (Spitze {spitze:.2f}), aber ein "
                        f"Gleichspannungsanteil von {abw:.3f} — meist ein "
                        f"Hardwarefehler oder ein falscher Eingangstyp.")
    return "gruen", (f"Pegel in Ordnung: Spitze {spitze:.2f}, "
                     f"Effektivwert {rms:.3f}.")


# ──────────────────────────────────────────────────────────────────────
# aubio — Tonhoehenverlauf
# ──────────────────────────────────────────────────────────────────────

def tonhoehen_verlauf(datei: str, zeitgrenze: int = 120) -> tuple:
    """Tonhoehe ueber die Zeit. -> ([(sekunde, hz), ...], fehler).

    "aubiopitch -i <datei>" gibt je Zeile eine Zeit und eine Frequenz.
    0.000000 heisst: keine Tonhoehe gefunden — Stille, Rauschen oder
    ein Konsonant. Diese Punkte fliegen heraus, sonst zoege der Verlauf
    bei jeder Pause auf null und saehe aus wie ein Sprung.
    """
    if not shutil.which("aubiopitch"):
        return [], "aubiopitch ist nicht installiert (Paket: aubio)."
    if not os.path.exists(datei):
        return [], f"Datei nicht gefunden: {datei}"
    try:
        r = subprocess.run(["aubiopitch", "-i", datei],
                           capture_output=True, text=True,
                           timeout=zeitgrenze)
    except subprocess.TimeoutExpired:
        return [], "aubiopitch hat zu lange gebraucht."
    except OSError as e:
        return [], f"aubiopitch liess sich nicht starten: {e}"

    verlauf = []
    for zeile in (r.stdout or "").splitlines():
        teile = zeile.split()
        if len(teile) != 2:
            continue
        try:
            zeit, hz = float(teile[0]), float(teile[1])
        except ValueError:
            continue
        if STIMME_MIN_HZ <= hz <= STIMME_MAX_HZ:
            verlauf.append((zeit, hz))
    if not verlauf:
        return [], ("Keine Tonhoehe gefunden. Bei Sprache ist das normal, "
                    "wenn nur gefluestert oder nichts gesagt wurde.")
    return verlauf, ""


def _median(werte: list) -> float:
    if not werte:
        return 0.0
    s = sorted(werte)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2.0


def verlauf_zusammenfassen(verlauf: list) -> dict:
    """Macht aus vielen Messpunkten ein paar brauchbare Zahlen.

    Der Median statt des Mittelwerts: ein einzelner Ausreisser — und die
    gibt es bei Tonhoehenverfolgung immer, besonders am Wortanfang —
    zieht den Mittelwert sofort weg, den Median nicht.

    "schwankung_cent" ist die halbe Spanne zwischen dem 10. und dem 90.
    Hundertstel, in Cent. Bei einem gehaltenen Ton liegt sie nahe null,
    bei normaler Sprache bei einigen hundert.
    """
    if not verlauf:
        return {"punkte": 0}
    hz = [h for _t, h in verlauf]
    mitte = _median(hz)
    s = sorted(hz)
    unten = s[int(len(s) * 0.10)]
    oben  = s[min(int(len(s) * 0.90), len(s) - 1)]
    schwankung = (1200.0 * math.log2(oben / unten) / 2.0) if unten > 0 else 0.0
    note, cent = note_aus_hz(mitte)
    return {
        "punkte":          len(verlauf),
        "dauer_s":         verlauf[-1][0] - verlauf[0][0],
        "median_hz":       mitte,
        "tiefste_hz":      min(hz),
        "hoechste_hz":     max(hz),
        "note":            note,
        "cent":            cent,
        "schwankung_cent": schwankung,
    }


def stimme_beurteilen(z: dict) -> tuple:
    """-> (ampel, satz). Was der Verlauf ueber die Aufnahme sagt."""
    if not z.get("punkte"):
        return "gelb", "Keine Tonhoehe gefunden."
    mitte = z["median_hz"]
    note  = z["note"]
    if z["schwankung_cent"] < 25:
        art = (f"ein gehaltener Ton — {note} bei {mitte:.1f} Hz, "
               f"{z['cent']:+.0f} Cent daneben")
    elif z["schwankung_cent"] < 250:
        art = (f"ruhige Sprache um {note} ({mitte:.0f} Hz)")
    else:
        art = (f"bewegte Sprache oder Gesang um {note} ({mitte:.0f} Hz)")
    return "gruen", (f"{z['punkte']} Messpunkte ueber {z['dauer_s']:.1f} s: "
                     f"{art}. Spanne {z['tiefste_hz']:.0f} bis "
                     f"{z['hoechste_hz']:.0f} Hz.")


# ──────────────────────────────────────────────────────────────────────
# Tony — Uebergabe
# ──────────────────────────────────────────────────────────────────────

def tony_oeffnen(datei: str) -> tuple:
    """Gibt die Aufnahme an Tony weiter. -> (geklappt, meldung).

    Keine Analyse, eine Uebergabe — siehe Dateikopf. Tony startet mit
    eigener Oberflaeche in einem eigenen Prozess; COMTUX wartet nicht
    darauf und bekommt nichts zurueck.
    """
    if not shutil.which("tony"):
        return False, ("Tony ist nicht installiert. Es ist ein eigenes "
                       "Programm zur Tonhoehen-Annotation: "
                       "https://www.sonicvisualiser.org/tony/")
    if not os.path.exists(datei):
        return False, f"Datei nicht gefunden: {datei}"
    try:
        subprocess.Popen(["tony", datei], start_new_session=True,
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    except OSError as e:
        return False, f"Tony liess sich nicht starten: {e}"
    return True, f"In Tony geoeffnet: {os.path.basename(datei)}"


# ──────────────────────────────────────────────────────────────────────
# Alles auf einmal — fuer den Hintergrundfaden
# ──────────────────────────────────────────────────────────────────────

def vollanalyse(datei: str) -> dict:
    """Kennwerte und Tonhoehe in einem Rutsch.

    Gedacht fuer einen Hintergrundfaden: der Aufruf dauert je nach
    Laenge der Aufnahme von Sekundenbruchteilen bis zu einigen
    Sekunden, und waehrenddessen darf keine Oberflaeche stehen.

    Die Rueckgabe ist ein einfaches Woerterbuch — es wandert als EINE
    Nachricht durch die Warteschlange zur Oberflaeche, statt dass der
    Faden irgendwo hineinschreibt.
    """
    kw = sox_kennwerte(datei)
    pegel_ampel, pegel_satz = pegel_beurteilen(kw)
    verlauf, fehler = tonhoehen_verlauf(datei)
    z = verlauf_zusammenfassen(verlauf)
    if fehler:
        stimm_ampel, stimm_satz = "gelb", fehler
    else:
        stimm_ampel, stimm_satz = stimme_beurteilen(z)
    # Die schlechtere der beiden Ampeln gilt.
    rang = {"gruen": 0, "gelb": 1, "rot": 2}
    gesamt = max((pegel_ampel, stimm_ampel), key=lambda a: rang.get(a, 0))
    return {
        "datei":       datei,
        "kennwerte":   kw,
        "pegel_ampel": pegel_ampel, "pegel_satz": pegel_satz,
        "verlauf":     verlauf,
        "zusammen":    z,
        "stimm_ampel": stimm_ampel, "stimm_satz": stimm_satz,
        "ampel":       gesamt,
    }


def bericht(ergebnis: dict) -> str:
    """Das Ergebnis als Text fuer ein Protokollfeld."""
    kw = ergebnis.get("kennwerte", {})
    z  = ergebnis.get("zusammen", {})
    zeilen = [f"Datei: {os.path.basename(ergebnis.get('datei', ''))}", ""]
    if kw.get("fehler"):
        zeilen.append(f"SoX: {kw['fehler']}")
    else:
        zeilen += [
            "── Kennwerte (SoX) ──",
            f"  Dauer          {kw.get('dauer_s', 0):.2f} s",
            f"  Spitze         {kw.get('spitze', 0):.5f}",
            f"  Effektivwert   {kw.get('rms', 0):.5f}",
            f"  Gleichanteil   {kw.get('gleichanteil', 0):+.5f}",
            f"  Grobe Frequenz {kw.get('grob_hz', 0):.0f} Hz",
            f"  -> {ergebnis.get('pegel_satz', '')}", ""]
    if z.get("punkte"):
        zeilen += [
            "── Tonhoehe (aubio, YIN) ──",
            f"  Messpunkte     {z['punkte']}",
            f"  Median         {z['median_hz']:.1f} Hz  = {z['note']} "
            f"({z['cent']:+.0f} Cent)",
            f"  Spanne         {z['tiefste_hz']:.0f} – "
            f"{z['hoechste_hz']:.0f} Hz",
            f"  Schwankung     {z['schwankung_cent']:.0f} Cent",
            f"  -> {ergebnis.get('stimm_satz', '')}"]
    else:
        zeilen.append(f"── Tonhoehe ──\n  {ergebnis.get('stimm_satz', '')}")
    return "\n".join(zeilen)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print(f"COMTUX Audio-Analyse {VERSION}\n"
              f"  Aufruf: python comtux_analyse.py <datei.wav>\n")
        for name, pfad in werkzeuge().items():
            print(f"  {name:18} {pfad or 'fehlt'}")
        sys.exit(0)
    print(bericht(vollanalyse(sys.argv[1])))
