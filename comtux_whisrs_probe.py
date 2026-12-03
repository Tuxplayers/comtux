#!/usr/bin/env python3
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX)
# DATEI        : comtux_whisrs_probe.py — Probeclient fuer den whisrs-Socket
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de
# DATUM        : 14.11.2026
# ZEIT         : 09:55
# VERSION      : 1.0.0
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
#
# BESCHREIBUNG : WAS — das Konsolenwerkzeug zur whisrs-Anbindung: Zustand
#                abfragen, Auskunft holen, Aufnahme umschalten, abbrechen,
#                Verlauf ansehen.
#                SEIT 14.11.2026 ist die Socket-Logik in comtux_whisrs.py
#                ausgelagert — diese Datei ist nur noch die Bedienung von
#                der Konsole aus. So gibt es den Code einmal statt in zwei
#                Fassungen, die auseinanderlaufen.
#                WIE — ueber den Unix-Socket, den whisrs selbst anlegt
#                ($XDG_RUNTIME_DIR/whisrs.sock, Rueckfall /tmp/whisrs-<uid>.sock).
#                Das Protokoll steht in dessen src/ipc.rs: vier Byte Laenge
#                als u32 in Netzwerk-Reihenfolge, dahinter die JSON-Nutzlast.
#                Gebraucht werden nur socket, json und struct — alles aus der
#                Standardbibliothek, keine zusaetzliche Abhaengigkeit, keine
#                Rust-Werkzeuge auf dem Rechner des Nutzers.
#                WARUM — die Alternative waeren Python-Bindungen ueber PyO3.
#                Die braechten einen Compiler in den Installer, ein eigenes
#                Binaerteil je Python-Fassung, und ein Absturz im Rust-Teil
#                risse COMTUX mit, weil es derselbe Prozess waere. Ueber den
#                Socket bleiben beide Programme getrennt: laeuft whisrs
#                nicht, bekommt COMTUX ein sauberes Nein und arbeitet weiter.
#                Siehe WHISRS_ANBINDUNG.md.
#
#                ZWEI FEHLERARTEN, die auseinanderzuhalten sind
#                (gemessen am 14.11.2026): ein nicht erreichbarer Dienst
#                wirft ConnectionError. Ein erreichbarer Dienst, dem der
#                Befehl gerade nicht passt, ANTWORTET dagegen ganz normal
#                — mit {"status": "error", "message": ...}. So kam
#                cancel im Leerlauf zurueck: "invalid state transition
#                from idle on cancel". Wer nur ConnectionError abfaengt,
#                haelt eine Fehlerantwort fuer einen Erfolg. Dafuer gibt
#                es hier geglueckt().
#
# AUFRUF       : python3 comtux_whisrs_probe.py status
#                python3 comtux_whisrs_probe.py info
#                python3 comtux_whisrs_probe.py toggle [sprache]
#                python3 comtux_whisrs_probe.py cancel
#                python3 comtux_whisrs_probe.py log [anzahl]
#                Rueckgabe 0 = Antwort erhalten, 1 = Fehler (mit Klartext).
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
import json
import sys

# Die Socket-Logik liegt im Modul daneben — hier steht nur die Bedienung.
from comtux_whisrs import frage, geglueckt, socket_pfad, WhisrsNichtDa

def main(argumente: list) -> int:
    befehle = {
        "status": {"cmd": "status"},
        "info":   {"cmd": "info"},
        "toggle": {"cmd": "toggle"},
        "cancel": {"cmd": "cancel"},
        "log":    {"cmd": "log"},
    }
    wunsch = argumente[0] if argumente else "status"
    if wunsch not in befehle:
        print(f"Unbekannt: {wunsch}. Moeglich: {', '.join(sorted(befehle))}")
        return 1
    befehl = dict(befehle[wunsch])
    if wunsch == "toggle" and len(argumente) > 1:
        befehl["language"] = argumente[1]
    if wunsch == "log" and len(argumente) > 1:
        try:
            befehl["limit"] = int(argumente[1])
        except ValueError:
            print(f"Anzahl muss eine Zahl sein, nicht {argumente[1]!r}")
            return 1

    print(f"  Socket : {socket_pfad()}")
    print(f"  Befehl : {json.dumps(befehl)}")
    try:
        antwort = frage(befehl)
    except WhisrsNichtDa as e:
        print(f"  Fehler : {e}")
        print("  COMTUX wuerde hier einfach ohne whisrs weiterarbeiten.")
        return 1
    ok, grund = geglueckt(antwort)
    if not ok:
        print(f"  Abgelehnt: {grund}")
        print("  Der Dienst laeuft — der Befehl passt nur gerade nicht.")
        return 1

    if wunsch == "log":
        eintraege = antwort.get("entries") or []
        print(f"  Antwort: {len(eintraege)} Eintrag/Eintraege")
        for e in eintraege:
            if not isinstance(e, dict):
                continue
            # Der Text ist gesprochene Sprache des Nutzers. Hier wird
            # nur gekuerzt angezeigt, was ohnehin auf seinem Bildschirm
            # steht; weiter verarbeitet wird nichts.
            print(f"    [{e.get('timestamp', '?')}] "
                  f"{str(e.get('text', '')).strip()[:70]}"
                  f"  ({e.get('language', '?')}, "
                  f"{e.get('duration_secs', '?')}s)")
        return 0

    print(f"  Antwort: {json.dumps(antwort, ensure_ascii=False)[:400]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
