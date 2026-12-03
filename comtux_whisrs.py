#!/usr/bin/env python3
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX)
# DATEI        : comtux_whisrs.py — Anbindung an den whisrs-Dienst
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de
# DATUM        : 14.11.2026
# ZEIT         : 10:05
# VERSION      : 1.0.0
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
#
# BESCHREIBUNG : WAS — die Socket-Anbindung an whisrs als eigenes Modul.
#                Der Web-Monitor nutzt sie fuer Statusanzeige und Umschalter,
#                comtux_whisrs_probe.py als Werkzeug fuer die Konsole. Es
#                gibt sie damit nur EINMAL und nicht in zwei Fassungen, die
#                auseinanderlaufen.
#                WIE — ueber den Unix-Socket, den whisrs selbst anlegt
#                ($XDG_RUNTIME_DIR/whisrs.sock, Rueckfall /tmp/whisrs-<uid>.sock).
#                Protokoll aus dessen src/ipc.rs: vier Byte Laenge als u32 in
#                Netzwerk-Reihenfolge, dahinter JSON. Gebraucht werden nur
#                socket, json und struct — Standardbibliothek, keine
#                zusaetzliche Abhaengigkeit, keine Rust-Werkzeuge beim Nutzer.
#                WARUM — COMTUX darf von whisrs NIE abhaengen. Laeuft der
#                Dienst nicht, meldet dieses Modul das als Zustand und
#                COMTUX arbeitet weiter; es gibt keinen Import, der
#                fehlschlagen koennte, und keinen Aufruf, der haengen
#                bleibt. Zwei Fehlerarten werden getrennt: eine gescheiterte
#                Verbindung wirft WhisrsNichtDa, eine fachliche Absage des
#                laufenden Dienstes kommt als Antwort mit status "error"
#                zurueck. Siehe WHISRS_ANBINDUNG.md.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
import json
import os
import socket
import struct

ZEITGRENZE = 2.0          # s — der Web-Monitor darf darauf nicht warten
GROESSTE_ANTWORT = 8 * 1024 * 1024


class WhisrsNichtDa(ConnectionError):
    """Der Dienst ist nicht erreichbar — nicht zu verwechseln mit einer
    fachlichen Absage des laufenden Dienstes."""


def socket_pfad() -> str:
    """Wo der whisrs-Dienst lauscht (Reihenfolge aus dessen ipc.rs)."""
    laufzeit = os.environ.get("XDG_RUNTIME_DIR")
    if laufzeit and os.path.isdir(laufzeit):
        return os.path.join(laufzeit, "whisrs.sock")
    return f"/tmp/whisrs-{os.getuid()}.sock"


def vorhanden() -> bool:
    """Gibt es den Socket ueberhaupt? Billiger Vortest ohne Verbindung."""
    try:
        return os.path.exists(socket_pfad())
    except OSError:
        return False


def _rahmen(nutzlast: bytes) -> bytes:
    return struct.pack(">I", len(nutzlast)) + nutzlast


def _genau_lesen(verbindung, anzahl: int) -> bytes:
    """Liest genau so viele Bytes. recv() darf weniger liefern."""
    stuecke = []
    offen = anzahl
    while offen > 0:
        stueck = verbindung.recv(offen)
        if not stueck:
            raise WhisrsNichtDa("Gegenstelle hat aufgelegt")
        stuecke.append(stueck)
        offen -= len(stueck)
    return b"".join(stuecke)


def frage(befehl: dict, pfad: str = "", zeitgrenze: float = ZEITGRENZE) -> dict:
    """Schickt einen Befehl, gibt die Antwort als dict zurueck.

    Wirft WhisrsNichtDa, wenn die Verbindung scheitert. Eine fachliche
    Absage des laufenden Dienstes ist KEIN Fehler dieser Funktion,
    sondern kommt als Antwort zurueck — dafuer gibt es geglueckt().
    """
    pfad = pfad or socket_pfad()
    nutzlast = json.dumps(befehl).encode("utf-8")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as verbindung:
            verbindung.settimeout(zeitgrenze)
            verbindung.connect(pfad)
            verbindung.sendall(_rahmen(nutzlast))
            # whisrs wartet sonst auf mehr und antwortet nie.
            verbindung.shutdown(socket.SHUT_WR)
            laenge = struct.unpack(">I", _genau_lesen(verbindung, 4))[0]
            if laenge > GROESSTE_ANTWORT:
                raise WhisrsNichtDa(f"unglaubwuerdige Laenge: {laenge} Bytes")
            roh = _genau_lesen(verbindung, laenge)
    except FileNotFoundError:
        raise WhisrsNichtDa(f"whisrs laeuft nicht (kein Socket unter {pfad})")
    except ConnectionRefusedError:
        raise WhisrsNichtDa(f"Socket da, aber niemand nimmt ab: {pfad}")
    except socket.timeout:
        raise WhisrsNichtDa(f"keine Antwort binnen {zeitgrenze:.0f} s")
    except struct.error:
        raise WhisrsNichtDa("Dienst hat aufgelegt — Befehl unbekannt?")
    except OSError as e:
        raise WhisrsNichtDa(f"Verbindung gescheitert: {e}")
    try:
        return json.loads(roh.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise WhisrsNichtDa(f"Antwort ist kein JSON: {e}")


def geglueckt(antwort: dict) -> tuple:
    """-> (True, "") oder (False, Grund). Prueft die FACHLICHE Antwort.

    Gemessen am 14.11.2026: cancel im Leerlauf kam nicht als Ausnahme,
    sondern als regulaere Antwort mit status "error" und der Begruendung
    "invalid state transition from idle on cancel". Wer nur die
    Verbindung prueft, haelt dieses Nein fuer ein Ja.
    """
    if antwort.get("status") == "error":
        return False, str(antwort.get("message") or "ohne Begruendung")
    return True, ""


def zustand() -> dict:
    """Ein kurzer Zustand fuer die Oberflaeche. Wirft NIE.

    Rueckgabe immer mit denselben Schluesseln, damit die Anzeige keine
    Sonderfaelle kennen muss:
        da        - laeuft der Dienst?
        zustand   - "idle", "recording", ... oder ""
        version   - Fassung des Dienstes oder ""
        backend   - z. B. "local-whisper" (wichtig: oertlich oder Cloud)
        meldung   - Klartext fuer den Menschen
    """
    leer = {"da": False, "zustand": "", "version": "",
            "backend": "", "meldung": "nicht erreichbar"}
    if not vorhanden():
        leer["meldung"] = "whisrs laeuft nicht"
        return leer
    try:
        antwort = frage({"cmd": "info"})
    except WhisrsNichtDa as e:
        leer["meldung"] = str(e)
        return leer
    except Exception as e:                      # darf die Anzeige nie reissen
        leer["meldung"] = f"unerwartet: {e}"
        return leer
    ok, grund = geglueckt(antwort)
    if not ok:
        leer["meldung"] = grund
        return leer
    info = antwort.get("info") or {}
    return {"da": True,
            "zustand": str(info.get("state") or ""),
            "version": str(info.get("version") or ""),
            "backend": str(info.get("backend") or ""),
            "meldung": "bereit"}


def verlauf(anzahl: int = 3) -> list:
    """Die letzten erkannten Saetze. Wirft NIE, liefert sonst [].

    Jeder Eintrag: {"zeit", "text", "sprache", "dauer"}. Der Text ist
    gesprochene Sprache des Nutzers — er wird hier nur durchgereicht und
    weder gespeichert noch weitergegeben. Die Anzeige im Web-Monitor
    laeuft ueber escHtml(), weil beliebiger Text in eine Seite geraet.
    """
    anzahl = max(1, min(int(anzahl or 1), 20))
    try:
        antwort = frage({"cmd": "log", "limit": anzahl})
    except WhisrsNichtDa:
        return []
    except Exception:
        return []
    ok, _grund = geglueckt(antwort)
    if not ok:
        return []
    heraus = []
    for eintrag in (antwort.get("entries") or [])[:anzahl]:
        if not isinstance(eintrag, dict):
            continue
        zeit = str(eintrag.get("timestamp") or "")
        # Aus 2026-11-14T09:46:43.529484849+01:00 wird 09:46:43 — mehr
        # braucht niemand, der auf eine Statusseite sieht.
        if "T" in zeit:
            zeit = zeit.split("T", 1)[1][:8]
        heraus.append({"zeit": zeit,
                       "text": str(eintrag.get("text") or "").strip(),
                       "sprache": str(eintrag.get("language") or ""),
                       "dauer": eintrag.get("duration_secs")})
    return heraus


def umschalten(sprache: str = "") -> tuple:
    """Aufnahme an/aus. -> (True, neuer_zustand) oder (False, Grund)."""
    befehl = {"cmd": "toggle"}
    if sprache:
        befehl["language"] = sprache
    try:
        antwort = frage(befehl)
    except WhisrsNichtDa as e:
        return False, str(e)
    ok, grund = geglueckt(antwort)
    if not ok:
        return False, grund
    return True, str(antwort.get("state") or "")
