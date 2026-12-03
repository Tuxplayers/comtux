#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT      : COMTUX — Stimmgeraet und Spektralanalyse
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de — comtux.app
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
# VERSION      : 1.0.3
# BESCHREIBUNG : Grundton-Erkennung ueber HPS, Saitenerkennung und
#                Spektrogramm. Ohne Oberflaeche, damit es in einem
#                Hintergrundfaden laufen und geprueft werden kann.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
#
# HERKUNFT — DAS IST NICHT NEU ERFUNDEN
#
#   Die Tonhoehen-Erkennung stammt aus Heikos eigenem Stimmgeraet:
#
#       ~/scripts/musik/tux_guitar_tuning/tux_guitar_tuner_gui.py
#       "TUXPLAYER Guitar Tuner", 28.03.2026, MIT-Lizenz,
#       (c) 2026 Heiko Schaefer — also sein eigener Code.
#
#   Uebernommen sind das HPS-Verfahren aus _detect_hz(), die
#   Stimmungstabellen und die Schwellenwerte. Herausgeloest ist alles,
#   was mit Tkinter zu tun hatte: dort steckte die Erkennung mitten in
#   einer Fenster-Klasse und war nur mit laufender Oberflaeche zu
#   benutzen. Hier ist sie eine Funktion ueber einem numpy-Feld — und
#   damit pruefbar, in einem Faden benutzbar und in 3.9 wie in 4.0
#   einsetzbar.
#
# WARUM HPS UND NICHT EINFACH DIE STAERKSTE FREQUENZ
#
#   Eine gezupfte Saite ist am Grundton oft LEISER als an ihren
#   Obertoenen — besonders eine tiefe E-Saite an einem Tonabnehmer. Wer
#   die staerkste Frequenz nimmt, bekommt dann die Oktave darueber und
#   stimmt sauber auf den falschen Ton.
#
#   Das Harmonic Product Spectrum multipliziert das Spektrum mit seinen
#   eigenen Stauchungen (jede zweite, dritte, vierte, fuenfte Linie).
#   Nur dort, wo in ALLEN Stauchungen Energie liegt, bleibt etwas
#   stehen — und das ist genau der Grundton. Die Obertoene fallen in
#   sich zusammen, weil sie in den Stauchungen auf Luecken treffen.
#
# WARUM KEIN AUBIO HIER
#
#   aubio steht unter GPL-3, COMTUX ist proprietaer. Als eigenes
#   Programm aufgerufen ist das unbedenklich (comtux_analyse.py macht
#   genau das), aber fuer die Daueranalyse im Stimmgeraet braucht es
#   ohnehin kein fremdes Programm: numpy liegt schon im venv, ist BSD,
#   und das Verfahren oben ist Heikos eigenes. Gemessen rechnet es
#   einen Block in unter einer Millisekunde.
# ==============================================================================
"""Stimmgeraet und Spektralanalyse fuer COMTUX — reine Rechnung."""
import math
import re

import numpy as np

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
# Werte aus dem TUXPLAYER Guitar Tuner, unveraendert uebernommen
# ──────────────────────────────────────────────────────────────────────
BLOCK        = 2048     # Abtastwerte je Block
HISTORY      = 16       # Bloecke im Ringspeicher (~0,7 s bei 48 kHz)
SILENCE_THR  = 0.001    # darunter wird gar nicht erst gesucht
GITARRE_MIN  = 70.0     # Hz — unter E2 (82,41) liegt nur Brummen
GITARRE_MAX  = 350.0    # Hz — ueber E4 (329,63) nur noch Obertoene

STIMMUNGEN = {
    "standard": ("Standard E",
                 [(6, "E2", 82.41), (5, "A2", 110.00), (4, "D3", 146.83),
                  (3, "G3", 196.00), (2, "B3", 246.94), (1, "E4", 329.63)]),
    "dropd":    ("Drop D",
                 [(6, "D2", 73.42), (5, "A2", 110.00), (4, "D3", 146.83),
                  (3, "G3", 196.00), (2, "B3", 246.94), (1, "E4", 329.63)]),
    "openg":    ("Open G",
                 [(6, "D2", 73.42), (5, "G2", 98.00), (4, "D3", 146.83),
                  (3, "G3", 196.00), (2, "B3", 246.94), (1, "D4", 293.66)]),
    "opend":    ("Open D",
                 [(6, "D2", 73.42), (5, "A2", 110.00), (4, "D3", 146.83),
                  (3, "F#3", 185.00), (2, "A3", 220.00), (1, "D4", 293.66)]),
}

# Ab dieser Abweichung gilt eine Saite als gestimmt. 5 Cent sind unter
# der Schwelle, ab der ein geuebtes Ohr einen Unterschied hoert.
IN_TUNE_CENT = 5.0


# ──────────────────────────────────────────────────────────────────────
# Grundton
# ──────────────────────────────────────────────────────────────────────

def hps_tonhoehe(daten, samplerate: int,
                 min_hz: float = GITARRE_MIN,
                 max_hz: float = GITARRE_MAX,
                 oberwellen: int = 5) -> tuple:
    """Grundton eines Blocks ueber Harmonic Product Spectrum.

    -> (hz_oder_None, effektivwert)

    Das Verfahren stammt aus _detect_hz() des TUXPLAYER Guitar Tuner.
    Die vierfache Nullauffuellung ist wichtig und nicht Zierrat: ohne
    sie liegt die Frequenzaufloesung bei 48000/32768 = 1,46 Hz, und das
    sind bei der tiefen E-Saite (82,41 Hz) schon 31 Cent — mehr als die
    Grenze, ab der etwas als gestimmt gilt.
    """
    x = np.asarray(daten, dtype=np.float64).ravel()
    if x.size < 256:
        return None, 0.0
    rms = float(np.sqrt(np.mean(x ** 2)))
    if rms < SILENCE_THR:
        return None, rms

    fenster = x * np.hanning(x.size)
    n_fft = x.size * 4                      # Nullauffuellung
    mag = np.abs(np.fft.rfft(fenster, n=n_fft))
    freqs = np.fft.rfftfreq(n_fft, 1.0 / samplerate)

    hps = mag.copy()
    for h in range(2, oberwellen + 1):
        gestaucht = mag[::h]
        n = min(hps.size, gestaucht.size)
        hps[:n] *= gestaucht[:n]
        hps[n:] = 0.0

    bereich = (freqs >= min_hz) & (freqs <= max_hz)
    hps_b = np.where(bereich, hps, 0.0)
    if hps_b.max() < 1e-20:
        return None, rms
    return float(freqs[int(np.argmax(hps_b))]), rms


def saite_finden(hz: float, stimmung: str = "standard") -> dict:
    """Welche Saite ist gemeint, und wie weit daneben?

    -> {saite, note, ziel_hz, cent, gestimmt, richtung}

    Gesucht wird die Saite mit dem kleinsten Abstand in CENT, nicht in
    Hertz. Das ist der Unterschied, der zaehlt: zwischen E2 (82,41) und
    A2 (110,00) liegen 27,6 Hz, zwischen B3 (246,94) und E4 (329,63)
    dagegen 82,7 Hz. In Hertz gemessen zoege es jede Messung zu den
    tiefen Saiten; in Cent sind alle Abstaende gleich gewichtet.
    """
    name, saiten = STIMMUNGEN.get(stimmung, STIMMUNGEN["standard"])
    if not hz or hz <= 0:
        return {"saite": 0, "note": "", "ziel_hz": 0.0, "cent": 0.0,
                "gestimmt": False, "richtung": "", "stimmung": name}
    nummer, note, ziel = min(
        saiten, key=lambda s: abs(1200.0 * math.log2(hz / s[2])))
    cent = 1200.0 * math.log2(hz / ziel)
    if abs(cent) <= IN_TUNE_CENT:
        richtung = "passt"
    elif cent < 0:
        richtung = "zu tief"
    else:
        richtung = "zu hoch"
    return {"saite": nummer, "note": note, "ziel_hz": ziel, "cent": cent,
            "gestimmt": abs(cent) <= IN_TUNE_CENT, "richtung": richtung,
            "stimmung": name}


def stimmlage_sagen(befund: dict) -> str:
    """Ein Satz fuer die Sprachausgabe. Kurz — er wird oft wiederholt."""
    if not befund.get("saite"):
        return "Ich hoere keinen Ton."
    if befund["gestimmt"]:
        return f"Saite {befund['saite']}, {befund['note']}, ist gestimmt."
    return (f"Saite {befund['saite']}, {befund['note']}, "
            f"{abs(befund['cent']):.0f} Cent {befund['richtung']}.")


# ──────────────────────────────────────────────────────────────────────
# Spektrogramm
# ──────────────────────────────────────────────────────────────────────

def spektrogramm(daten, samplerate: int, baender: int = 64,
                 schritte: int = 120, min_hz: float = 60.0,
                 max_hz: float = 4000.0) -> np.ndarray:
    """Zeit-Frequenz-Bild als Feld [baender x schritte], Werte 0..1.

    Absichtlich klein gehalten: gezeichnet wird das auf eine Leinwand
    von einigen hundert Pixeln, und ein Feld mit 1025 Baendern muesste
    dafuer ohnehin wieder zusammengefasst werden. Lieber gleich in der
    Groesse rechnen, in der es gebraucht wird — das spart bei jedem
    Bild Arbeit, und bei einer Daueranzeige ist das jedes Bild.

    Die Baender sind LOGARITHMISCH verteilt, nicht linear. Eine Oktave
    ist eine Verdopplung; linear verteilt bekaeme die oberste Oktave
    halb so viele Baender wie alle anderen zusammen, und unten, wo die
    Gitarre spielt, waere nichts zu erkennen.
    """
    x = np.asarray(daten, dtype=np.float64).ravel()
    if x.size < 256:
        return np.zeros((baender, schritte), dtype=np.float32)

    fenster_laenge = max(256, min(2048, x.size // max(schritte, 1) * 2))
    schritt = max(1, (x.size - fenster_laenge) // max(schritte - 1, 1))
    kanten = np.logspace(np.log10(min_hz), np.log10(max_hz), baender + 1)

    bild = np.zeros((baender, schritte), dtype=np.float32)
    fen = np.hanning(fenster_laenge)
    freqs = np.fft.rfftfreq(fenster_laenge, 1.0 / samplerate)
    # Zu welchem Band gehoert welche Frequenzlinie? Einmal ausrechnen,
    # nicht je Zeitschritt — das ist der Unterschied zwischen fluessig
    # und ruckelnd.
    zuordnung = np.digitize(freqs, kanten) - 1

    for i in range(schritte):
        start = i * schritt
        stueck = x[start:start + fenster_laenge]
        if stueck.size < fenster_laenge:
            break
        mag = np.abs(np.fft.rfft(stueck * fen))
        for b in range(baender):
            treffer = mag[zuordnung == b]
            if treffer.size:
                bild[b, i] = treffer.max()

    if bild.max() > 0:
        # In Dezibel, dann auf 0..1. Linear waere das Bild fast schwarz:
        # zwischen einem leisen Oberton und dem Grundton liegen leicht
        # drei Zehnerpotenzen.
        db = 20.0 * np.log10(bild + 1e-10)
        db = np.clip(db, db.max() - 70.0, db.max())
        bild = ((db - db.min()) / (db.max() - db.min() + 1e-12)
                ).astype(np.float32)
    return bild


def farbe_fuer(wert: float) -> str:
    """Wert 0..1 -> Farbe im COMTUX-Ton (schwarz uber tuerkis nach weiss)."""
    w = max(0.0, min(1.0, float(wert)))
    if w < 0.5:
        t = w / 0.5
        r, g, b = int(10 + 6 * t), int(10 + 42 * t), int(10 + 48 * t)
    else:
        t = (w - 0.5) / 0.5
        r = int(16 + 239 * t * t)
        g = int(52 + 203 * t)
        b = int(58 + 146 * t)
    return f"#{r:02x}{g:02x}{b:02x}"


if __name__ == "__main__":
    import sys
    sr = 48000
    hz = float(sys.argv[1]) if len(sys.argv) > 1 else 82.41
    t = np.arange(int(sr * 0.5)) / sr
    # Mit Obertoenen, und der Grundton LEISER als sie — der Fall, an dem
    # eine einfache Spitzensuche scheitert.
    ton = (0.3 * np.sin(2 * np.pi * hz * t)
           + 0.6 * np.sin(2 * np.pi * 2 * hz * t)
           + 0.4 * np.sin(2 * np.pi * 3 * hz * t))
    erkannt, rms = hps_tonhoehe(ton, sr)
    print(f"COMTUX Stimmgeraet {VERSION}")
    print(f"  erzeugt  {hz:.2f} Hz (Grundton leiser als die Obertoene)")
    print(f"  erkannt  {erkannt:.2f} Hz   RMS {rms:.4f}")
    print(f"  {stimmlage_sagen(saite_finden(erkannt))}")
