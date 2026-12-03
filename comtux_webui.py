#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX) — Web-UI Monitor
# DATEI        : comtux_webui.py
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de
# VERSION      : 3.3.17
# DATUM        : 14.11.2026
# UHRZEIT      : 10:21:24
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
# TUXPLAYER-RHODIUM-STANDARD
#
# ZWECK        : Browser-Monitor fuer den COMTUX Headless-Container.
#                Zeigt Status, erkannten Text und Live-Log.
#                Design: 1:1 Tkinter-Farben + TUXPLAYER-Branding.
#
# AENDERUNG    : Feld "Offene Programme" (07.11.2026)
#                - zeigt s.prozesse aus comtux_status.json — dieselbe
#                  Liste wie die Zeile OFFEN im Reiter HOEREN von 4.0
#                - Beschriftung VORLAEUFIG - Wortlaut entscheidet der Nutzer
#                - im Container bleibt das Feld leer (kein Host-Scan)
#
# AENDERUNG    : Settings-Tab (v3.3.0)
#                - Tab-Leiste: Monitor / Einstellungen
#                - Sprechtempo, Whisper-Modell, Sprache, Hotword, Mikrofon
#                - Formular wird aus dem Status-Stream aufgebaut; die
#                  Auswahllisten stehen nur in comtux_kern.py
#                - POST /settings schreibt NICHT config.json (liegt im
#                  Image des anderen Containers), sondern die Uebergabe-
#                  datei im gemeinsamen /data-Volume. COMTUX fuehrt
#                  config.json nach — ein Schreiber pro Datei.
#                - Eingaben werden auf beiden Seiten geprueft
#
#                SSE-Stream reconnect-fest gemacht (v3.2.0)
#                - Log-Journal mit monoton steigenden Event-IDs
#                - Last-Event-ID-Replay: Reload verliert keine Log-Zeile
#                - Ein zentraler Poller statt Polling pro Client
#                - HTTP/1.1, Connection: close, kein Proxy-Buffering
#                - Initialer Snapshot auch ohne vorhandene Status-Datei
#
# START        : python comtux_webui.py
#                Aufruf im Browser: http://localhost:7080
#
# UMGEBUNG     : COMTUX_STATUS_FILE   = /data/comtux_status.json (Container)
#                                      bzw. ~/.local/share/comtux/ (Desktop)
#                COMTUX_WEBUI_PORT    = 7080
#                COMTUX_SSE_JOURNAL   = 2000  (vorgehaltene Log-Zeilen)
#                COMTUX_SSE_RETRY_MS  = 1500  (Browser-Reconnect-Intervall)
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================

import os, json, time, threading, select, socket
from collections import deque
from http.server import BaseHTTPRequestHandler
from socketserver import ThreadingMixIn, TCPServer

class ThreadingHTTPServer(ThreadingMixIn, TCPServer):
    allow_reuse_address = True
    daemon_threads = True

def _default_path(env_name: str, filename: str) -> str:
    """Dieselbe Aufloesung wie default_status_path() in comtux_kern.py.

    Ohne gesetzte Umgebungsvariable: /data im Container, sonst das
    Nutzerverzeichnis. Dadurch treffen Desktop-GUI und lokal gestartete
    Web-UI ohne jede Konfiguration dieselbe Datei — vorher zeigte die
    Web-UI im Desktop-Betrieb nichts an.
    """
    env = os.environ.get(env_name)
    if env:
        return env
    if os.path.isdir("/data") and os.access("/data", os.W_OK):
        return f"/data/{filename}"
    d = os.path.expanduser("~/.local/share/comtux")
    try:
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, filename)
    except OSError:
        pass
    # Frueher wich die Web-UI hier still nach /tmp aus. Dort darf jeder
    # schreiben: ein fremder Benutzer kann die Dateien vorher anlegen und
    # damit Einstellungen setzen — derselbe Angriff, den die Origin-Sperre
    # an der Vordertuer verhindert, nur ueber das Dateisystem (T8).
    # $XDG_RUNTIME_DIR gehoert dem angemeldeten Benutzer allein (0700).
    laufzeit = os.environ.get("XDG_RUNTIME_DIR")
    if laufzeit and os.path.isdir(laufzeit):
        d = os.path.join(laufzeit, "comtux")
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
            return os.path.join(d, filename)
        except OSError:
            pass
    raise SystemExit(
        f"COMTUX Web-Monitor: weder {d} noch XDG_RUNTIME_DIR sind "
        f"beschreibbar. Ein Ausweichen nach /tmp waere unsicher — dort "
        f"koennte ein anderer Benutzer die Statusdatei unterschieben.")
    return os.path.join(d, filename)


# whisrs-Anbindung (PROTOTYP, 14.11.2026). Optional: fehlt das Modul,
# laeuft der Web-Monitor unveraendert weiter und die Sektion bleibt aus.
# COMTUX haengt in keiner Weise von whisrs ab.
try:
    import comtux_whisrs as _whisrs
except Exception:                               # Modul fehlt oder kaputt
    _whisrs = None

STATUS_FILE   = _default_path("COMTUX_STATUS_FILE",   "comtux_status.json")
CONTROL_FILE  = _default_path("COMTUX_CONTROL_FILE",  "comtux_control.json")
SETTINGS_FILE = _default_path("COMTUX_SETTINGS_FILE", "comtux_settings.json")

# Einstellungen, die ueber /settings gesetzt werden duerfen, mit Pruefung.
# COMTUX prueft beim Einlesen ein zweites Mal — diese Seite ist die
# erste Schranke, nicht die einzige.
SETTINGS_ERLAUBT = {
    "sprechtempo":   lambda v: v in ("schnell", "normal", "langsam",
                                     "sehr_langsam", "auto"),
    "whisper_model": lambda v: v in ("tiny", "base", "small", "medium", "large-v3"),
    "sprache":       lambda v: v in ("auto", "de", "en"),
    "hotword_aktiv": lambda v: isinstance(v, bool),
    "audio_device":  lambda v: v is None or (isinstance(v, int)
                                             and not isinstance(v, bool)
                                             and 0 <= v < 256),
    # Hauptauftrag 4
    "betriebsart":   lambda v: v in ("automatik", "systemstandard", "fest"),
    "empfindlichkeit": lambda v: isinstance(v, int) and not isinstance(v, bool)
                                 and 1 <= v <= 10,
}
def _eigene_version() -> str:
    """Die Versionsnummer aus dem Kopf DIESER Datei.

    Stand bis 14.11.2026 zweimal als "v3.1" fest in der Seite, waehrend
    der Kopf laengst auf 3.3.15 war — die Anzeige log also um zwei
    Fassungen. Jetzt gibt es die Zahl nur an einer Stelle, und
    tuxhead.py zaehlt sie bei jedem gitsave mit hoch (Rhodium-Standard,
    sichtbare Version).
    """
    try:
        with open(__file__, encoding="utf-8") as f:
            for zeile in f.read().split("\n")[:40]:
                if zeile.startswith("# VERSION"):
                    return zeile.split(":", 1)[1].strip()
    except OSError:
        pass
    return "?"


VERSION = _eigene_version()
PORT         = int(os.environ.get("COMTUX_WEBUI_PORT", 7080))

# --- SSE-Parameter ------------------------------------------------------
JOURNAL_CAPACITY = int(os.environ.get("COMTUX_SSE_JOURNAL",  2000))
RETRY_MS         = int(os.environ.get("COMTUX_SSE_RETRY_MS", 1500))
POLL_INTERVAL    = 0.25   # s — Status-Datei-Abtastung (zentral, nicht pro Client)
KEEPALIVE_SEC    = 10     # s — Heartbeat fuer Proxies/Browser
PEER_CHECK_SEC   = 0.5    # s — Taktung der Dead-Peer-Pruefung
MAX_STREAMS      = 24     # gleichzeitige /stream-Verbindungen


# ==============================================================================
# Status-Journal — Grundlage fuer verlustfreien SSE-Reconnect
# ==============================================================================
class StatusJournal:
    """Fuehrt ein fortlaufendes Journal ueber die Log-Zeilen der Status-Datei.

    Die Status-Datei (geschrieben von comtux_kern.py) enthaelt nur ein
    gleitendes Fenster der letzten 60 Log-Eintraege und diese ohne eigene
    Kennung. Fuer einen verlustfreien Reconnect reicht das nicht: faellt
    die Verbindung laenger aus, als das Fenster breit ist, sind die
    dazwischen liegenden Zeilen unwiederbringlich weg.

    Das Journal vergibt deshalb monoton steigende Sequenz-IDs und haelt
    JOURNAL_CAPACITY Eintraege vor. Ein Client, der mit Last-Event-ID
    zurueckkommt, bekommt exakt die verpassten Zeilen nachgeliefert.

    Ein einzelner Poller-Thread liest die Datei; alle SSE-Verbindungen
    warten auf einer Condition. Dadurch bleibt die I/O-Last unabhaengig
    von der Anzahl offener Browser-Tabs.
    """

    def __init__(self, capacity=JOURNAL_CAPACITY):
        self._cond     = threading.Condition()
        self._entries  = deque(maxlen=capacity)   # [(seq, {"ts","text"}), ...]
        self._prev_log = []
        self._seq      = 0
        self._rev      = 0        # steigt bei jeder Aenderung
        self._state    = {}       # Status-Felder ohne "log"
        self._mtime    = None
        self._primed   = False

    # -- Hilfsfunktion ----------------------------------------------------
    @staticmethod
    def _overlap(prev, new):
        """Groesstes k mit prev[-k:] == new[:k] (Ueberlappung der Fenster)."""
        k = min(len(prev), len(new))
        while k > 0:
            if prev[-k:] == new[:k]:
                return k
            k -= 1
        return 0

    # -- Poller -----------------------------------------------------------
    def start(self):
        t = threading.Thread(target=self._loop, name="status-poller", daemon=True)
        t.start()

    def _loop(self):
        while True:
            try:
                self.refresh()
            except Exception as e:                      # Poller darf nie sterben
                print(f"  JOURNAL Poll-Fehler: {e}", flush=True)
            time.sleep(POLL_INTERVAL)

    def refresh(self):
        """Status-Datei pruefen und neue Log-Zeilen journalisieren."""
        try:
            mtime = os.path.getmtime(STATUS_FILE)
        except OSError:
            mtime = None
        if self._primed and mtime == self._mtime:
            return

        data  = _read_status()
        log   = data.get("log") or []
        state = {k: v for k, v in data.items() if k != "log"}

        with self._cond:
            self._mtime  = mtime
            changed      = not self._primed
            self._primed = True

            if log != self._prev_log:
                k = self._overlap(self._prev_log, log)
                for entry in log[k:]:
                    self._seq += 1
                    self._entries.append((self._seq, entry))
                self._prev_log = list(log)
                changed = True

            if state != self._state:
                self._state = state
                changed = True

            if changed:
                self._rev += 1
                self._cond.notify_all()

    # -- Leser ------------------------------------------------------------
    def wait(self, rev, timeout):
        """Blockiert bis sich etwas aendert; liefert die neue Revision."""
        with self._cond:
            if self._rev == rev:
                self._cond.wait(timeout)
            return self._rev

    def revision(self):
        with self._cond:
            return self._rev

    def state(self):
        with self._cond:
            return dict(self._state)

    def snapshot(self):
        """Vollbild: aktueller Status + gesamtes vorgehaltenes Log."""
        with self._cond:
            return {
                "state":   dict(self._state),
                "log":     [dict(e, id=s) for s, e in self._entries],
                "last_id": self._seq,
            }

    def since(self, last_id):
        """Eintraege nach last_id — oder None, wenn das Journal zu weit
        rotiert ist und nur noch ein Vollbild korrekt waere."""
        with self._cond:
            if last_id > self._seq:
                return None                  # Client kennt hoehere IDs: Server-Neustart
            if not self._entries:
                return []
            oldest = self._entries[0][0]
            if last_id < oldest - 1:
                return None                  # Luecke: Journal bereits rotiert
            return [dict(e, id=s) for s, e in self._entries if s > last_id]


_JOURNAL      = StatusJournal()
_STREAM_LOCK  = threading.Lock()
_STREAM_COUNT = 0
LOGO_B64    = "data:image/png;base64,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Gp6JfTu4DTPLFMqi0jnNwPs/T31f7/YnpntG9z/Vu0+d/YcZzRLl37tvVXmeZ394VizW8dCKyIrly169HD9n+XvoCeposA2FsyFG8RwZGCjnyWmGbK1Bt0ym3vfH50383oXyr2HgvxcM1cPCbDHmlG9X35F2XscAn9WAnJztrfE979uuFzGIzwYxiufM81YgZzVOTzLg4ud/l43OOjKtU84VS2VPXIbnef8TODiDDtPTOEjrXPddYekM+sRlZx8np71/1bViDJ8tYhQFQViuIE4age/0Ul0o77dZtnWNvfCXiRhFQRCe2Ah83w1Av06+7/Xx14QYRUEQnsmSuCD8NSCxTwVBOBUxhML3hWd/gFoQBEEQ/kIRoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIgkCO/wfwxOMutHm2JwAAAABJRU5ErkJggg=="

# ==============================================================================
# HTML — 1:1 Tkinter-Farben: bg #0a0a0a, green #00ff00, cyan #4a9eff
# ==============================================================================
HTML_PAGE = r"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>COMTUX Monitor — TUXPLAYER</title>
  <style>
    /* ── Farbpalette ──────────────────────────────────────────────
       Dunkel ist der Standard und entspricht exakt dem bisherigen
       Design. Hell ist auf hohen Kontrast ausgelegt: gedaempfte
       Grautoene werden dort DUNKLER statt heller — ein blasses Grau
       auf Weiss waere fuer sehbehinderte Nutzer schlechter lesbar
       als gar keine Umschaltung. */
    :root {
      --ab-bg: #140a0a;
      --ab-rand: #5a2a2a;
      --akzent: #00ff88;
      --akzent-2: #00cc66;
      --an-bg: #001a00;
      --an-rand: #004400;
      --aus-bg: #1a0000;
      --aus-rand: #440000;
      --bg: #0a0a0a;
      --bg-hover: #0d1a0d;
      --bg-knopf: #111111;
      --bg-panel: #0d0d0d;
      --bg-tab-an: #06140a;
      --bg-tief: #060606;
      --dim: #2a6a4a;
      --dim-2: #1a4a1a;
      --dim-3: #1a6a1a;
      --dim-4: #2a6a2a;
      --fehler: #ff4444;
      --fehler-2: #ff6666;
      --fehler-3: #aa8888;
      --grau: #888888;
      --grau-2: #666666;
      --grau-3: #555;
      --gruen: #00ff00;
      --gruen-2: #00cc00;
      --gruen-3: #00aa00;
      --link: #00BFFF;
      --rand: #1a1a1a;
      --rand-dunkel: #2a2a2a;
      --rand-grau: #333;
      --rand-gruen: #1a3a1a;
      --rand-mittel: #444;
      --rand-weich: #222;
      --text: #cccccc;
      --warn: #ff9900;
      --warn-rand: #5a4a1a;
    }
    html[data-thema="hell"] {
      --ab-bg: #ffecec;
      --ab-rand: #a60000;
      --akzent: #00452b;
      --akzent-2: #00633c;
      --an-bg: #d4f2d4;
      --an-rand: #005500;
      --aus-bg: #ffdcdc;
      --aus-rand: #a60000;
      --bg: #ffffff;
      --bg-hover: #dcefdc;
      --bg-knopf: #e6e6e6;
      --bg-panel: #f2f2f2;
      --bg-tab-an: #ffffff;
      --bg-tief: #ffffff;
      --dim: #3a3a3a;
      --dim-2: #4a4a4a;
      --dim-3: #3a3a3a;
      --dim-4: #3a3a3a;
      --fehler: #a60000;
      --fehler-2: #8a0000;
      --fehler-3: #5a3030;
      --grau: #333333;
      --grau-2: #454545;
      --grau-3: #555555;
      --gruen: #005500;
      --gruen-2: #00631f;
      --gruen-3: #00631f;
      --link: #0045a0;
      --rand: #b0b0b0;
      --rand-dunkel: #9a9a9a;
      --rand-grau: #8a8a8a;
      --rand-gruen: #6a9a6a;
      --rand-mittel: #767676;
      --rand-weich: #c4c4c4;
      --text: #000000;
      --warn: #804400;
      --warn-rand: #804400;
    }


    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'Courier New', Courier, monospace;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
    }

    /* ── Header ── */
    header {
      width: 100%;
      background: linear-gradient(180deg, var(--bg-knopf) 0%, var(--bg) 100%);
      border-bottom: 1px solid var(--rand-gruen);
      padding: 18px 32px;
      display: flex;
      align-items: center;
      gap: 24px;
    }
    header img.comtux-logo {
      height: 80px;
      object-fit: contain;
      filter: drop-shadow(0 0 10px rgba(0,200,100,0.3));
    }
    .header-title {
      display: flex;
      flex-direction: column;
    }
    .header-title h1 {
      font-size: 1.8rem;
      color: var(--akzent);
      letter-spacing: 5px;
      font-weight: bold;
      text-shadow: 0 0 18px rgba(0,255,136,0.4);
    }
    .header-title small {
      color: var(--dim);
      font-size: 0.78rem;
      letter-spacing: 1px;
    }


    /* ── Abschied (COMTUX beendet) ── */
    #abschied {
      display: none;
      margin: 16px auto 0;
      width: 100%; max-width: 860px;
      padding: 26px 22px;
      text-align: center;
      background: var(--ab-bg);
      border: 1px solid var(--ab-rand);
      border-radius: 6px;
    }
    #abschied .ab-titel {
      font-size: 1.15rem; color: var(--fehler-2); font-weight: bold;
      letter-spacing: 2px; margin-bottom: 10px;
    }
    #abschied .ab-text { color: var(--fehler-3); font-size: 0.9rem; line-height: 1.7; }
    #abschied a { color: var(--link); text-decoration: none; font-weight: bold; }
    #abschied a:hover { text-decoration: underline; }
    body.beendet #status-dot { background: var(--grau-3) !important; box-shadow: none !important; }
    body.beendet main { opacity: 0.45; }

    /* ── Hell/Dunkel-Umschalter ── */
    #thema-knopf {
      margin-left: auto;              /* schiebt ihn nach rechts */
      padding: 9px 16px;
      font-family: inherit; font-size: 0.82rem; font-weight: bold;
      letter-spacing: 1px; cursor: pointer; white-space: nowrap;
      background: var(--bg-knopf);
      color: var(--gruen);
      border: 1px solid var(--rand-gruen);
      border-radius: 4px;
    }
    #thema-knopf:hover { border-color: var(--gruen); }
    #thema-knopf:focus-visible { outline: 3px solid var(--link); outline-offset: 2px; }

    /* Im Hellmodus sind die Leuchteffekte nicht nur nutzlos, sondern
       schaedlich: weicher Schein auf Weiss senkt den Kontrast. */
    html[data-thema="hell"] .header-title h1 { text-shadow: none; }
    html[data-thema="hell"] header img.comtux-logo { filter: none; }
    html[data-thema="hell"] #status-dot { box-shadow: none !important; }
    /* Der Schein ist inline gesetzt und braucht deshalb !important. */
    html[data-thema="hell"] .logo-gross { filter: none !important; }

    /* ── Tabs ── */
    .tabbar {
      width: 100%; max-width: 860px; margin: 14px auto 0;
      display: flex; gap: 4px; padding: 0 4px;
    }
    .tabbar button {
      flex: 1; padding: 10px 6px; cursor: pointer;
      font-family: inherit; font-size: 0.86rem; font-weight: bold;
      letter-spacing: 1px; background: var(--bg-panel); color: var(--dim);
      border: 1px solid var(--rand-gruen); border-bottom: none;
      border-radius: 4px 4px 0 0;
    }
    .tabbar button.aktiv { background: var(--bg-tab-an); color: var(--akzent); }
    .tabbar button:hover { color: var(--akzent-2); }

    /* ── Einstellungen ── */
    .set-gruppe { margin-bottom: 20px; }
    .set-gruppe h3 {
      font-size: 0.92rem; color: var(--akzent); margin-bottom: 2px;
      letter-spacing: 1px;
    }
    .set-gruppe .set-hilfe {
      font-size: 0.74rem; color: var(--dim); margin-bottom: 8px;
      line-height: 1.45;
    }
    .set-opt {
      display: block; padding: 5px 8px; border-radius: 3px;
      cursor: pointer; font-size: 0.82rem; line-height: 1.4;
    }
    .set-opt:hover { background: var(--bg-hover); }
    .set-opt input { margin-right: 8px; accent-color: var(--gruen-2); }
    .set-opt .set-hint {
      display: block; margin-left: 24px;
      color: var(--dim); font-size: 0.7rem;
    }
    .set-sofort {
      display: inline-block; margin-left: 8px; padding: 1px 7px;
      border: 1px solid var(--rand-gruen); border-radius: 3px;
      color: var(--gruen-2); font-size: 0.64rem; letter-spacing: 0.5px;
    }
    #set-select {
      width: 100%; padding: 7px; background: var(--bg-tief); color: var(--gruen-2);
      border: 1px solid var(--rand-gruen); border-radius: 3px;
      font-family: inherit; font-size: 0.82rem;
    }
    #set-status { margin-top: 10px; font-size: 0.82rem; min-height: 1.2em; }
    .set-knopf {
      padding: 9px 26px; font-family: inherit; font-size: 0.86rem;
      font-weight: bold; cursor: pointer; border-radius: 4px;
      background: var(--an-bg); color: var(--gruen); border: 1px solid var(--gruen);
    }
    .set-knopf:disabled { opacity: 0.45; cursor: default; }
    .set-knopf.sekundaer { background: var(--bg-knopf); color: var(--grau); border-color: var(--rand-grau); }

    /* Das hidden-Attribut wirkt ueber die Browser-Standardregel
       [hidden]{display:none}. Eine eigene Regel wie "main{display:flex}"
       hat Vorrang davor — der ausgeblendete Tab blieb deshalb sichtbar
       und hing unter dem Monitor. Diese Regel stellt das richtig und
       gilt fuer jedes kuenftige hidden-Element mit. */
    [hidden] { display: none !important; }

    /* ── Main Grid ── */
    main {
      width: 100%;
      max-width: 860px;
      padding: 16px 12px 32px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    /* ── Panel ── */
    .panel {
      background: var(--bg-panel);
      border: 1px solid var(--rand-weich);
      border-radius: 4px;
      padding: 12px 16px;
    }
    .panel-label {
      color: var(--rand-mittel);
      font-size: 0.75rem;
      text-transform: uppercase;
      letter-spacing: 2px;
      margin-bottom: 8px;
    }

    /* ── Status ── */
    #status-dot {
      display: inline-block;
      width: 11px; height: 11px;
      border-radius: 50%;
      background: var(--gruen);
      margin-right: 8px;
      box-shadow: 0 0 8px currentColor;
      vertical-align: middle;
    }
    #status-text {
      font-size: 1.1rem;
      font-weight: bold;
      color: var(--gruen);
      vertical-align: middle;
    }

    /* ── Erkannter Text ── */
    #recognized {
      font-size: 1.1rem;
      color: var(--text);
      min-height: 1.6em;
      word-break: break-word;
    }

    /* ── Offene Programme (dieselbe Zeile wie OFFEN im Reiter HOEREN) ── */
    #offen {
      font-size: 1.0rem;
      color: var(--text);
      min-height: 1.6em;
      word-break: break-word;
    }

    /* ── Log ── */
    #log-box {
      background: var(--bg-tief);
      border: 1px solid var(--rand);
      border-radius: 3px;
      height: 280px;
      overflow-y: auto;
      padding: 8px 10px;
      font-size: 0.82rem;
      color: var(--gruen-3);
      line-height: 1.55;
      scroll-behavior: smooth;
    }
    .log-line {
      display: block;
      white-space: normal;
      word-break: break-word;
      padding: 2px 0;
    }
    .log-ts   { color: var(--dim-4); margin-right: 6px; white-space: nowrap; }
    .log-text { color: var(--gruen-2); }

    /* ── Footer ── */
    footer {
      margin-top: auto;
      width: 100%;
      text-align: center;
      background: var(--bg-panel);
      border-top: 1px solid var(--bg-knopf);
      padding: 10px;
      font-size: 0.75rem;
      color: var(--link);
    }
    footer a { color: var(--link); text-decoration: none; }
    footer a:hover { text-decoration: underline; }

    /* ── Uhr ── */
    #clock {
      color: var(--rand-dunkel);
      font-size: 0.8rem;
      text-align: center;
      padding: 4px 0 0;
    }

    /* ── Verbindungsstatus ── */
    #conn-badge {
      position: fixed;
      top: 10px; right: 14px;
      font-size: 0.72rem;
      padding: 3px 8px;
      border-radius: 3px;
      background: var(--an-bg);
      color: var(--gruen);
      border: 1px solid var(--an-rand);
    }
    #conn-badge.offline {
      background: var(--aus-bg);
      color: var(--fehler);
      border-color: var(--aus-rand);
    }
  </style>
</head>
<body>

<div id="conn-badge">● LIVE</div>

<!-- Header mit Logo -->
<header>
  <img class="comtux-logo" src="LOGO_B64_PLACEHOLDER" alt="COMTUX Logo">
  <div class="header-title">
    <h1>COMTUX</h1>
    <small>v__VERSION__ &nbsp;|&nbsp; Headless Monitor &nbsp;|&nbsp; comtux.app</small>
  </div>
  <button id="thema-knopf" onclick="themaUmschalten()"
          aria-label="Zwischen hellem und dunklem Design wechseln">☀ Hell</button>
</header>

<!-- COMTUX Logo (Inkscape, Heiko Schaefer / TUXPLAYER) -->
<div style="text-align:center;padding:16px 0 4px;">
  <img src="data:image/png;base64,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Gp6JfTu4DTPLFMqi0jnNwPs/T31f7/YnpntG9z/Vu0+d/YcZzRLl37tvVXmeZ394VizW8dCKyIrly169HD9n+XvoCeposA2FsyFG8RwZGCjnyWmGbK1Bt0ym3vfH50383oXyr2HgvxcM1cPCbDHmlG9X35F2XscAn9WAnJztrfE979uuFzGIzwYxiufM81YgZzVOTzLg4ud/l43OOjKtU84VS2VPXIbnef8TODiDDtPTOEjrXPddYekM+sRlZx8np71/1bViDJ8tYhQFQViuIE4age/0Ul0o77dZtnWNvfCXiRhFQRCe2Ah83w1Av06+7/Xx14QYRUEQnsmSuCD8NSCxTwVBOBUxhML3hWd/gFoQBEEQ/kIRoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIguARoygIgiAIHjGKgiAIgkCO/wfwxOMutHm2JwAAAABJRU5ErkJggg=="
       alt="COMTUX — Local Voice Control | Industry 4.0"
       class="logo-gross"
         style="max-height:90px;object-fit:contain;filter:drop-shadow(0 0 8px #00cccc44);">
</div>

<div id="abschied">
  <div class="ab-titel">COMTUX wurde beendet</div>
  <div class="ab-text">
    <span id="ab-nachricht">Vielen Dank, dass du COMTUX benutzt hast.</span><br>
    Besuche <a href="https://comtux.app" target="_blank">comtux.app</a> fuer Updates.
  </div>
</div>

<div class="tabbar">
  <button id="tab-btn-monitor"  class="aktiv" onclick="zeigeTab('monitor')">📊  MONITOR</button>
  <button id="tab-btn-settings"            onclick="zeigeTab('settings')">⚙  EINSTELLUNGEN</button>
</div>

<main id="tab-monitor">

  <!-- Status -->
  <div class="panel">
    <div class="panel-label">● Status</div>
    <div>
      <span id="status-dot"></span>
      <span id="status-text">Verbinde...</span>
    </div>
    <button id="toggle-btn" onclick="toggleRunning()"
      style="margin-top:10px; padding:8px 28px; font-family:inherit;
             font-size:14px; font-weight:bold; cursor:pointer;
             border:none; border-radius:4px;
             background:var(--an-bg); color:var(--gruen); border:1px solid var(--gruen);">
      ■ STOPP
    </button>
  </div>

  <!-- Erkannter Text -->
  <div class="panel">
    <div class="panel-label">Erkannter Text (letzte Eingabe)</div>
    <div id="recognized">—</div>
  </div>

  <!-- whisrs (PROTOTYP, 14.11.2026) — bleibt unsichtbar, solange der
       Dienst nicht laeuft. Wer whisrs nicht hat, sieht nichts davon. -->
  <div class="panel" id="whisrs-panel" style="display:none">
    <div class="panel-label">whisrs <span style="color:var(--grau-2)">(Prototyp)</span></div>
    <div>
      <span id="whisrs-dot"></span>
      <span id="whisrs-text">—</span>
    </div>
    <button id="whisrs-btn" onclick="whisrsUmschalten()"
      style="margin-top:10px; padding:8px 28px; font-family:inherit;
             font-size:14px; font-weight:bold; cursor:pointer;
             border-radius:4px; background:var(--bg-knopf);
             color:var(--gruen); border:1px solid var(--gruen);">
      ● AUFNAHME
    </button>
    <div class="panel-label" style="margin-top:14px">Diktierfeld</div>
    <div style="color:var(--grau-2); font-size:12px; margin-bottom:6px">
      Hier hineinklicken, dann tippt whisrs direkt in dieses Feld.
      Ohne Klick landen die Tastendruecke auf der Seite — und
      jedes Leerzeichen blaettert sie nach unten.
    </div>
    <textarea id="whisrs-eingabe" rows="4" spellcheck="false"
      placeholder="hier hineinklicken und diktieren ..."
      style="width:100%; box-sizing:border-box; resize:vertical;
             font-family:inherit; font-size:13px; line-height:1.5;
             padding:8px; border-radius:4px;
             background:var(--bg); color:var(--vordergrund);
             border:1px solid var(--rand-mittel);"></textarea>
    <div style="margin-top:6px; display:flex; gap:8px; flex-wrap:wrap">
      <button onclick="whisrsKopieren()" style="padding:5px 14px;
        font-family:inherit; font-size:12px; cursor:pointer;
        border-radius:4px; background:var(--bg-knopf);
        color:var(--grau); border:1px solid var(--rand-mittel);">
        Kopieren
      </button>
      <button onclick="whisrsLeeren()" style="padding:5px 14px;
        font-family:inherit; font-size:12px; cursor:pointer;
        border-radius:4px; background:var(--bg-knopf);
        color:var(--grau); border:1px solid var(--rand-mittel);">
        Leeren
      </button>
      <button onclick="whisrsUebernehmen()" style="padding:5px 14px;
        font-family:inherit; font-size:12px; cursor:pointer;
        border-radius:4px; background:var(--bg-knopf);
        color:var(--gruen); border:1px solid var(--gruen);">
        Letzten Satz einfuegen
      </button>
      <span id="whisrs-hinweis" style="color:var(--grau-2); font-size:12px"></span>
    </div>

    <div class="panel-label" style="margin-top:14px">Erkannt</div>
    <div id="whisrs-verlauf" style="font-size:13px; line-height:1.6">—</div>
  </div>

  <!-- Mikrofon-Zustand (Hauptauftrag 2) — VORLAEUFIG - Wortlaut entscheidet der Nutzer -->
  <div class="panel">
    <div class="panel-label">Mikrofon</div>
    <div id="mikro-zustand">—</div>
  </div>

  <!-- Erkennung und Audiohilfe (Hauptauftrag 4) — VORLAEUFIG - Wortlaut entscheidet der Nutzer -->
  <div class="panel">
    <div class="panel-label">Erkennung</div>
    <div id="erkennung">—</div>
  </div>
  <div class="panel">
    <div class="panel-label">Qualitaet</div>
    <div id="qualitaet">—</div>
  </div>
  <div class="panel">
    <div class="panel-label">Audiohilfe</div>
    <div id="audiohilfe">—</div>
  </div>

  <!-- Offene Programme — VORLAEUFIG - Wortlaut entscheidet der Nutzer -->
  <div class="panel">
    <div class="panel-label">Offene Programme</div>
    <div id="offen">—</div>
  </div>

  <!-- Live-Log -->
  <div class="panel">
    <div class="panel-label">Befehle-Log &nbsp;<span style="color:var(--dim-2)">(letzte 60 Eintraege)</span></div>
    <div id="log-box"></div>
  </div>

  <!-- Verfuegbare Befehle (aufklappbar) -->
  <div class="panel">
    <div class="panel-label" id="cmd-toggle" onclick="toggleCmds()"
         style="cursor:pointer;user-select:none;">
      Verfuegbare Befehle &nbsp;<span id="cmd-arrow" style="color:var(--dim-2)">▶ aufklappen</span>
    </div>
    <div id="cmd-box" style="display:none;margin-top:8px;
         display:none;column-count:2;column-gap:12px;
         font-size:0.78rem;line-height:1.7;"></div>
  </div>

  <div id="clock"></div>

</main>

<main id="tab-settings" hidden>

  <div class="panel">
    <div class="panel-label">⚙ Einstellungen</div>
    <div id="set-formular" style="margin-top:10px;">
      <div style="color:var(--dim);font-size:0.82rem;">Warte auf COMTUX ...</div>
    </div>
    <div id="set-status"></div>
    <div style="margin-top:12px;display:flex;gap:10px;">
      <button class="set-knopf" id="set-speichern" onclick="settingsSpeichern()" disabled>
        💾  Speichern
      </button>
      <button class="set-knopf sekundaer" onclick="settingsAufbauen(true)">
        ↺  Zuruecksetzen
      </button>
    </div>
  </div>

</main>

<footer>
  <a href="https://comtux.app" target="_blank">🌐 comtux.app</a>
  &nbsp;|&nbsp; COMTUX v__VERSION__ &nbsp;|&nbsp;
  Heiko Schaefer (TUXPLAYER) &nbsp;|&nbsp;
  <span style="color:var(--rand-grau)">&copy; 2026 Heiko Schaefer &middot; GPL-3.0-or-later</span>
</footer>

<script>
  const statusDot  = document.getElementById('status-dot');
  const statusText = document.getElementById('status-text');
  const recognized = document.getElementById('recognized');
  const offen      = document.getElementById('offen');
  const logBox     = document.getElementById('log-box');
  const connBadge  = document.getElementById('conn-badge');
  const clock      = document.getElementById('clock');
  const toggleBtn  = document.getElementById('toggle-btn');

  // ── Uhr ──────────────────────────────────────────────────────────────
  function updateClock() {
    const now = new Date();
    clock.textContent = now.toLocaleString('de-DE');
  }
  updateClock();
  setInterval(updateClock, 1000);

  // ── Hell/Dunkel ───────────────────────────────────────────────────────
  // Dunkel ist der Standard. Hell ist fuer sehbehinderte Nutzer gedacht und
  // deshalb auf hohen Kontrast ausgelegt, nicht auf ein "helles Design".
  //
  // Die Statusfarben kommen vom Server als rohes Hex (z.B. #00ff00 fuer
  // "Hoere zu"). Auf Weiss waeren die unlesbar — Reingruen hat gegen Weiss
  // nur rund 1,4:1 Kontrast. Deshalb werden sie hier uebersetzt.
  const FARBEN_HELL = {
    '#00ff00': '#005500',   // Hoere zu / aktiv
    '#00cc00': '#00631f',
    '#00ff88': '#00452b',
    '#00bfff': '#0045a0',
    '#4a9eff': '#0045a0',   // Verarbeite
    '#ff9900': '#804400',   // Pausiert / unsicher
    '#ff4444': '#a60000',   // Fehler
    '#ffff00': '#665500',   // Kopiert
    '#666666': '#454545',   // Beendet
    '#444444': '#3a3a3a',
  };

  let _thema = 'dunkel';
  let _letzterStatus = null;      // fuer das Neuzeichnen beim Umschalten

  function themaFarbe(c) {
    if (!c || _thema !== 'hell') return c;
    return FARBEN_HELL[String(c).toLowerCase()] || c;
  }

  function themaSetzen(name, speichern) {
    _thema = (name === 'hell') ? 'hell' : 'dunkel';
    document.documentElement.dataset.thema = _thema;
    const k = document.getElementById('thema-knopf');
    if (k) k.textContent = (_thema === 'hell') ? '🌙 Dunkel' : '☀ Hell';
    if (speichern) {
      // localStorage kann fehlen oder gesperrt sein (privates Fenster,
      // blockierte Seitendaten). Das darf die Umschaltung nicht verhindern.
      try { localStorage.setItem('comtux-thema', _thema); } catch (_) {}
    }
    if (_letzterStatus) applyState(_letzterStatus);
  }

  function themaUmschalten() {
    themaSetzen(_thema === 'hell' ? 'dunkel' : 'hell', true);
  }

  (function themaLaden() {
    let gespeichert = null;
    try { gespeichert = localStorage.getItem('comtux-thema'); } catch (_) {}
    themaSetzen(gespeichert || 'dunkel', false);
  })();

  // ── Tabs ──────────────────────────────────────────────────────────────
  function zeigeTab(name) {
    ['monitor','settings'].forEach(t => {
      document.getElementById('tab-' + t).hidden = (t !== name);
      document.getElementById('tab-btn-' + t).classList.toggle('aktiv', t === name);
    });
    // Beim Wechsel an den Anfang — sonst landet man mitten im neuen Tab,
    // wenn der vorherige weit gescrollt war.
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  // ── Einstellungen ─────────────────────────────────────────────────────
  // Felder und Auswahlmoeglichkeiten kommen aus dem Status-Stream, damit
  // die Listen nicht doppelt gepflegt werden muessen. Jede Einstellung
  // wirkt sofort — COMTUX uebernimmt sie beim naechsten Frame.
  const SET_FELDER = [
    {key:'sprechtempo',   titel:'🗣  Sprechtempo', sofort:true,
     hilfe:'Wie lange COMTUX auf das naechste Wort wartet. COMTUX regelt sich innerhalb des Profils weiter auf Sie ein.'},
    {key:'whisper_model', titel:'🧠  Whisper-Modell', sofort:true,
     hilfe:'Groesser trifft besser, braucht aber mehr RAM und Rechenzeit. Das neue Modell wird im Hintergrund geladen.'},
    {key:'sprache',       titel:'🌍  Sprache', sofort:true,
     hilfe:'Bei festgelegter Sprache trifft Whisper etwas sicherer.'},
    {key:'audio_device',  titel:'🎤  Mikrofon', sofort:true, auswahl:true,
     hilfe:'Welches Eingabegeraet COMTUX benutzt. Der Audio-Stream wird dafuer neu aufgebaut.'},
    // Hauptauftrag 4 — Texte VORLAEUFIG, Wortlaut entscheidet der Nutzer
    {key:'betriebsart',   titel:'🎚  Betriebsart Mikrofon', sofort:true,
     hilfe:'Automatik: COMTUX prueft die Quellen selbst. Systemstandard: wie KDE. Fest: nur die eingestellte Quelle.'},
    {key:'empfindlichkeit', titel:'🎛  Empfindlichkeit', sofort:true, bereich:true,
     hilfe:'1 = nur laute Sprache, 10 = sehr empfindlich. Schwelle = Faktor mal Rauschen; 5 ist der Standard (Faktor 6).'},
  ];

  let _setAktuell = null;   // zuletzt vom Server gemeldeter Stand
  let _setOptionen = null;
  let _setGebaut  = false;

  function settingsAufbauen(erzwingen) {
    if (!_setAktuell || !_setOptionen) return;
    if (_setGebaut && !erzwingen) return;
    _setGebaut = true;

    const box = document.getElementById('set-formular');
    let html = '';

    for (const feld of SET_FELDER) {
      const opts = _setOptionen[feld.key] || [];
      html += `<div class="set-gruppe"><h3>${escHtml(feld.titel)}` +
              (feld.sofort ? '<span class="set-sofort">wirkt sofort</span>' : '') +
              `</h3><div class="set-hilfe">${escHtml(feld.hilfe)}</div>`;

      if (feld.bereich) {
        const akt = parseInt(_setAktuell[feld.key], 10) || 5;
        html += `<label class="set-opt"><input type="range" min="1" max="10" step="1" ` +
                `data-bereich="${feld.key}" value="${akt}" ` +
                `oninput="this.nextElementSibling.textContent=this.value"><span class="set-hint">${akt}</span></label>`;
      } else if (feld.auswahl) {
        html += `<select id="set-select" data-key="${feld.key}">`;
        for (const o of opts) {
          const sel = (o.wert === _setAktuell[feld.key]) ? ' selected' : '';
          html += `<option value="${o.wert === null ? '' : escHtml(o.wert)}"${sel}>${escHtml(o.text)}</option>`;
        }
        html += '</select>';
      } else {
        for (const o of opts) {
          const chk = (o.wert === _setAktuell[feld.key]) ? ' checked' : '';
          html += `<label class="set-opt"><input type="radio" name="set-${feld.key}" ` +
                  `value="${escHtml(o.wert)}"${chk}>${escHtml(o.text)}` +
                  (o.hinweis ? `<span class="set-hint">${escHtml(o.hinweis)}</span>` : '') +
                  '</label>';
        }
      }
      html += '</div>';
    }

    // Hotword als einziger Schalter, der sofort greift
    html += '<div class="set-gruppe"><h3>🔑  Hotword</h3>' +
            '<div class="set-hilfe">Ist es an, reagiert COMTUX erst nach dem Weckwort ' +
            'und danach fuer 45 Sekunden auf Befehle. Wirkt sofort.</div>' +
            '<label class="set-opt"><input type="checkbox" id="set-hotword"' +
            (_setAktuell.hotword_aktiv ? ' checked' : '') + '>Hotword verlangen' +
            '<span class="set-hint">Aus: jeder erkannte Satz wird direkt ausgewertet.</span>' +
            '</label>' +
            // Hauptauftrag 6: angelernte Weckwort-Varianten sichtbar (aendern im Fenster, EINSTELLUNGEN)
            '<div class="set-hilfe">Meine Weckwort-Varianten: ' +
            escHtml((_setAktuell.hotword_varianten || []).join(', ') || 'keine') +
            ' — anlernen im COMTUX-Fenster unter EINSTELLUNGEN.</div>' +
            '</div>';

    box.innerHTML = html;
    document.getElementById('set-speichern').disabled = false;
    if (erzwingen) setStatusZeile('Zurueckgesetzt.', 'var(--grau)');
  }

  function setStatusZeile(text, farbe) {
    const el = document.getElementById('set-status');
    el.textContent = text;
    el.style.color = farbe || 'var(--gruen)';
  }

  function settingsSpeichern() {
    if (!_setAktuell) return;
    const nutzlast = {};
    for (const feld of SET_FELDER) {
      if (feld.bereich) {
        const r = document.querySelector(`[data-bereich="${feld.key}"]`);
        if (r) nutzlast[feld.key] = parseInt(r.value, 10);
      } else if (feld.auswahl) {
        const sel = document.querySelector(`[data-key="${feld.key}"]`);
        if (!sel) continue;
        nutzlast[feld.key] = sel.value === '' ? null : parseInt(sel.value, 10);
      } else {
        const g = document.querySelector(`input[name="set-${feld.key}"]:checked`);
        if (g) nutzlast[feld.key] = g.value;
      }
    }
    const hw = document.getElementById('set-hotword');
    if (hw) nutzlast.hotword_aktiv = hw.checked;

    const knopf = document.getElementById('set-speichern');
    knopf.disabled = true;
    setStatusZeile('Speichere ...', 'var(--grau)');

    fetch('/settings', {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-COMTUX': '1'},
      body: JSON.stringify(nutzlast)
    })
      .then(r => r.json().then(d => ({ok: r.ok, d})))
      .then(({ok, d}) => {
        if (!ok || d.error) throw new Error(d.error || 'Fehler');
        const neu = d.geaendert || [];
        if (!neu.length) {
          setStatusZeile('Keine Aenderung.', 'var(--grau)');
        } else if (neu.every(k => ['hotword_aktiv', 'betriebsart', 'empfindlichkeit'].includes(k))) {
          setStatusZeile('Gespeichert und sofort aktiv.', 'var(--gruen)');   // Hauptauftrag 4
        } else {
          setStatusZeile('Gespeichert. COMTUX neu starten fuer: ' +
                         neu.filter(k => !['hotword_aktiv', 'betriebsart', 'empfindlichkeit'].includes(k)).join(', '), 'var(--warn)');
        }
      })
      .catch(err => setStatusZeile('Fehler: ' + err.message, 'var(--fehler)'))
      .finally(() => { knopf.disabled = false; });
  }

  // ── Abschied: COMTUX hat sich beendet ─────────────────────────────────
  // Ohne dieses Signal zeigte die Seite endlos "OFFLINE" und versuchte
  // weiter zu verbinden — man konnte nicht unterscheiden, ob COMTUX
  // beendet wurde oder nur die Leitung haengt.
  let _beendet = false;

  function zeigeAbschied(text) {
    if (_beendet) return;
    _beendet = true;

    if (text) document.getElementById('ab-nachricht').textContent = text;
    document.getElementById('abschied').style.display = 'block';
    document.body.classList.add('beendet');

    statusText.textContent = 'Beendet';
    statusText.style.color = 'var(--grau)';
    connBadge.textContent  = '○ BEENDET';
    connBadge.className    = 'offline';

    toggleBtn.disabled      = true;
    toggleBtn.textContent   = '— BEENDET';
    toggleBtn.style.color       = 'var(--grau-2)';
    toggleBtn.style.borderColor = 'var(--rand-mittel)';
    toggleBtn.style.background  = 'var(--bg-knopf)';
    toggleBtn.style.cursor      = 'default';

    const sp = document.getElementById('set-speichern');
    if (sp) sp.disabled = true;

    // Endgueltig: kein Reconnect mehr, kein Watchdog.
    clearInterval(watchdog);
    watchdog = null;
    if (es) { try { es.close(); } catch(_) {} }
    es = null;
  }

  // ── Status-Felder updaten (ohne Log) ──────────────────────────────────
  function applyState(s) {
    if (!s) return;
    if (s.abschied) { zeigeAbschied(s.abschied); return; }
    _letzterStatus = s;
    const sf = themaFarbe(s.color) || 'var(--gruen)';
    statusText.textContent  = s.status  || '—';
    statusText.style.color  = sf;
    statusDot.style.background = sf;
    statusDot.style.boxShadow  = (_thema === 'hell') ? 'none' : `0 0 8px ${sf}`;

    // Toggle-Button State
    const running = s.running !== false;
    toggleBtn.textContent = running ? '■ STOPP' : '▶ START';
    toggleBtn.style.color       = running ? 'var(--gruen)' : 'var(--fehler)';
    toggleBtn.style.borderColor = running ? 'var(--gruen)' : 'var(--fehler)';
    toggleBtn.style.background  = running ? 'var(--an-bg)' : 'var(--aus-bg)';

    recognized.textContent  = s.recognized || '—';
    offen.textContent       = s.prozesse   || '—';
    // Hauptauftrag 2: gemessener Mikrofon-Zustand, gleichlautend mit Terminal und HOEREN
    const mz = document.getElementById('mikro-zustand');
    if (mz) {
      const z = s.mikro_zustand || {};
      let name = s.microphone || '—';
      if (!/^mikro/i.test(name)) name = 'Mikrofon ' + name;      // Heikos Bild 12.11.: "Mikrofon Mikrofon SM7dB"
      if (z.text) { mz.textContent = name + ': ' + z.text; mz.style.color = 'var(--fehler)'; }
      else if (z.kennung === 'ok') { mz.textContent = name + ': in Ordnung'; mz.style.color = 'var(--gruen)'; }
      else { mz.textContent = name; mz.style.color = 'var(--dim-3)'; }
    }

    // Hauptauftrag 4: Erkennung (Pegel, Rauschen, Schwelle, Regler) und Audiohilfe
    const ek = document.getElementById('erkennung');
    if (ek && s.erkennung) {
      const e = s.erkennung;
      const f = (x, n) => (x === null || x === undefined) ? '—' : Number(x).toFixed(n);
      ek.textContent = 'Pegel ' + f(e.pegel, 3) + ' · Rauschen ' + f(e.rauschen, 4) +
                       ' · Schwelle ' + f(e.schwelle, 4) + ' · Empfindlichkeit ' + e.empfindlichkeit +
                       '/10 · Konfidenz ' + f(e.konfidenz, 2) + ' · Betriebsart ' + (e.betriebsart || '—');
    }
    // Hauptauftrag 6: Qualitaetszeile, gleichlautend mit HOEREN und Tux Mic Studio
    const qu = document.getElementById('qualitaet');
    if (qu && s.erkennung) {
      const e = s.erkennung;
      qu.textContent = (e.quelle || '—') + ' · ' + (e.qualitaet || '—');
      qu.style.color = {gut: 'var(--gruen)', knapp: 'var(--warn)', schlecht: 'var(--fehler)'}[e.qualitaet_wort] || 'var(--dim-3)';
    }
    const ah = document.getElementById('audiohilfe');
    if (ah) {
      const h = s.audiohilfe || {};
      if (h.satz) { ah.textContent = h.satz; ah.style.color = (h.aktion === 'ok') ? 'var(--gruen)' : 'var(--fehler)'; }
      else { ah.textContent = 'Kein Befund.'; ah.style.color = 'var(--dim-3)'; }
    }

    // Befehle-Liste (einmalig befuellen, dann nicht mehr ueberschreiben)
    // Einstellungen und Auswahllisten aus dem Stream uebernehmen.
    // Das Formular wird nur einmal gebaut, damit eine laufende Eingabe
    // nicht bei jedem Status-Update unter den Fingern weggerissen wird.
    if (s.settings)         _setAktuell  = s.settings;
    if (s.settings_options) _setOptionen = s.settings_options;
    if (_setAktuell && _setOptionen) settingsAufbauen(false);

    const cmdBox = document.getElementById('cmd-box');
    if (s.commands && s.commands.length && !cmdBox._loaded) {
      cmdBox._loaded = true;
      cmdBox.innerHTML = s.commands.map(c =>
        `<div style="break-inside:avoid;padding:1px 0;">` +
        `<span style="color:var(--dim-3)">▸</span> ` +
        `<span style="color:var(--gruen-2)">${escHtml(c.phrase)}</span>` +
        `</div>`
      ).join('');
    }
  }

  // ── Log inkrementell fuehren ──────────────────────────────────────────
  // Jede Zeile traegt ihre Journal-ID. Nach einem Reconnect liefert der
  // Server nur die verpassten Zeilen nach; bereits gerenderte bleiben
  // stehen. Die ID-Pruefung haelt Doppelzeilen zuverlaessig raus.
  const LOG_MAX = 500;
  let _seenIds = new Set();

  function logLineHtml(e) {
    return `<span class="log-line" data-id="${escHtml(e.id)}">` +
           `<span class="log-ts">[${escHtml(e.ts)}]</span>` +
           `<span class="log-text"> ${escHtml(e.text)}</span></span>`;
  }

  function appendLog(entries, reset) {
    if (reset) { logBox.innerHTML = ''; _seenIds = new Set(); }
    const fresh = (entries || []).filter(e => e && !_seenIds.has(e.id));
    if (!fresh.length) return;

    const wasBottom =
      logBox.scrollHeight - logBox.scrollTop - logBox.clientHeight < 40;

    fresh.forEach(e => _seenIds.add(e.id));
    logBox.insertAdjacentHTML('beforeend', fresh.map(logLineHtml).join(''));

    while (logBox.childElementCount > LOG_MAX) {
      const first = logBox.firstElementChild;
      _seenIds.delete(Number(first.dataset.id));
      first.remove();
    }
    if (wasBottom) logBox.scrollTop = logBox.scrollHeight;
  }

  let _cmdOpen = false;
  function toggleCmds() {
    _cmdOpen = !_cmdOpen;
    const box = document.getElementById('cmd-box');
    const arrow = document.getElementById('cmd-arrow');
    box.style.display = _cmdOpen ? 'block' : 'none';
    arrow.textContent  = _cmdOpen ? '▼ einklappen' : '▶ aufklappen';
  }

  // ── whisrs (PROTOTYP) ────────────────────────────────────────────────
  //
  // Die Sektion bleibt verborgen, solange der Dienst nicht antwortet.
  // Gefragt wird ueber einen eigenen Weg — faellt whisrs aus, merkt der
  // Rest der Seite nichts davon.
  const whisrsPanel = document.getElementById('whisrs-panel');
  const whisrsDot   = document.getElementById('whisrs-dot');
  const whisrsText  = document.getElementById('whisrs-text');
  const whisrsBtn   = document.getElementById('whisrs-btn');
  const whisrsVerlauf = document.getElementById('whisrs-verlauf');

  function whisrsAnzeigen(z) {
    if (!z || !z.da) { whisrsPanel.style.display = 'none'; return; }
    whisrsPanel.style.display = '';
    const nimmt = (z.zustand === 'recording');
    whisrsDot.textContent = nimmt ? '●' : '○';
    whisrsDot.style.color = nimmt ? 'var(--rot)' : 'var(--gruen)';
    const teile = [];
    if (z.version) teile.push('v' + z.version);
    if (z.backend) teile.push(z.backend);
    whisrsText.textContent = (nimmt ? 'nimmt auf' : 'bereit') +
      (teile.length ? '  ·  ' + teile.join('  ·  ') : '');
    whisrsBtn.textContent = nimmt ? '■ STOPP' : '● AUFNAHME';
    whisrsBtn.style.color       = nimmt ? 'var(--rot)' : 'var(--gruen)';
    whisrsBtn.style.borderColor = nimmt ? 'var(--rot)' : 'var(--gruen)';

    // Der erkannte Text. escHtml ist hier Pflicht, nicht Kuer: es ist
    // beliebiger gesprochener Text, der in die Seite geraet.
    const v = z.verlauf || [];
    whisrsLetzter = (v[0] && v[0].text) ? v[0].text : '';
    whisrsVerlauf.innerHTML = v.length
      ? v.map(e =>
          '<div style="margin-bottom:6px">' +
          '<span style="color:var(--grau-2)">[' + escHtml(e.zeit || '?') + ']</span> ' +
          escHtml(e.text || '') +
          '</div>').join('')
      : '<span style="color:var(--grau-2)">noch nichts erkannt</span>';
  }

  const whisrsEingabe = document.getElementById('whisrs-eingabe');
  const whisrsHinweis = document.getElementById('whisrs-hinweis');
  let whisrsLetzter = '';

  function whisrsSagen(text) {
    whisrsHinweis.textContent = text;
    setTimeout(() => { whisrsHinweis.textContent = ''; }, 2500);
  }

  function whisrsKopieren() {
    const t = whisrsEingabe.value;
    if (!t) { whisrsSagen('nichts da'); return; }
    // Ueber die Zwischenablage des Browsers. Faellt sie aus (aelterer
    // Browser, fehlende Berechtigung), wird der Text wenigstens markiert,
    // damit Strg+C greift.
    if (navigator.clipboard) {
      navigator.clipboard.writeText(t)
        .then(() => whisrsSagen('kopiert'))
        .catch(() => { whisrsEingabe.select(); whisrsSagen('bitte Strg+C'); });
    } else {
      whisrsEingabe.select();
      whisrsSagen('bitte Strg+C');
    }
  }

  function whisrsLeeren() {
    whisrsEingabe.value = '';
    whisrsEingabe.focus();
  }

  function whisrsUebernehmen() {
    if (!whisrsLetzter) { whisrsSagen('noch nichts erkannt'); return; }
    if (whisrsEingabe.value && !whisrsEingabe.value.endsWith(' ')) {
      whisrsEingabe.value += ' ';
    }
    whisrsEingabe.value += whisrsLetzter;
    whisrsEingabe.focus();
  }

  function whisrsHolen() {
    fetch('/whisrs').then(r => r.json())
      .then(whisrsAnzeigen)
      .catch(() => whisrsAnzeigen(null));   // still ausblenden, nicht meckern
  }

  function whisrsUmschalten() {
    whisrsBtn.disabled = true;
    fetch('/whisrs', {method: 'POST',
                      headers: {'Content-Type': 'application/json',
                                'X-COMTUX': '1'},
                      body: '{}'})
      .then(r => r.json())
      .then(d => {
        if (!d.ok) { whisrsText.textContent = d.grund || 'nicht moeglich'; }
        whisrsHolen();
      })
      .catch(() => { whisrsText.textContent = 'keine Verbindung'; })
      .finally(() => { whisrsBtn.disabled = false; });
  }

  whisrsHolen();
  setInterval(whisrsHolen, 5000);

  function escHtml(s) {
    // Auch die Anfuehrungszeichen: ohne sie traegt die Funktion in
    // Attributen nicht, und genau dort wird sie benutzt (T14).
    return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
                    .replace(/>/g,'&gt;').replace(/"/g,'&quot;')
                    .replace(/'/g,'&#39;');
  }

  // ── Server-Sent Events ────────────────────────────────────────────────
  // Der Stream wird NICHT mehr bei jedem Fehler haendisch geschlossen und
  // nach 3 s neu aufgebaut. Das warf die eingebaute Reconnect-Logik von
  // EventSource weg — und damit den Last-Event-ID-Header, auf dem die
  // verlustfreie Wiederaufnahme beruht. Jetzt reconnectet EventSource
  // selbst im vom Server vorgegebenen retry-Intervall; ein Watchdog
  // greift nur, wenn der Browser den Stream endgueltig schliesst.
  let es = null, watchdog = null;

  function setBadge(online) {
    connBadge.textContent = online ? '● LIVE' : '○ OFFLINE';
    connBadge.className   = online ? '' : 'offline';
  }

  function handle(fn) {
    return ev => { try { fn(JSON.parse(ev.data)); setBadge(true); } catch(_) {} };
  }

  function connect() {
    if (_beendet) return;          // nach dem Abschied nicht neu verbinden
    if (es) { try { es.close(); } catch(_) {} }
    es = new EventSource('/stream');

    es.onopen = () => setBadge(true);

    // Vollbild: Erstverbindung oder Journal-Luecke
    es.addEventListener('snapshot', handle(d => {
      applyState(d.state);
      appendLog(d.log, true);
      if (d.state && d.state.abschied) zeigeAbschied(d.state.abschied);
    }));
    // Nur Statusfelder
    es.addEventListener('state',  handle(d => applyState(d)));
    // Eine nachgelieferte oder neue Log-Zeile
    es.addEventListener('append', handle(d => appendLog([d], false)));

    es.onerror = () => {
      if (es && es.readyState !== EventSource.OPEN) setBadge(false);
      // kein close() — EventSource verbindet selbst neu (retry vom Server)
    };
  }

  // Watchdog: CLOSED heisst, der Browser gibt nicht mehr von selbst nach.
  function startWatchdog() {
    clearInterval(watchdog);
    watchdog = setInterval(() => {
      if (_beendet) { clearInterval(watchdog); watchdog = null; return; }
      if (!es || es.readyState === EventSource.CLOSED) connect();
    }, 5000);
  }

  // Tab wieder sichtbar / aus dem bfcache zurueck -> Stream sicherstellen
  document.addEventListener('visibilitychange', () => {
    if (_beendet) return;
    if (!document.hidden && (!es || es.readyState === EventSource.CLOSED)) connect();
  });
  window.addEventListener('pageshow', ev => { if (ev.persisted && !_beendet) connect(); });

  // Beim Reload den Socket sofort freigeben, statt ihn vom GC einsammeln
  // zu lassen. Sonst haelt der Server die tote Verbindung bis zum
  // naechsten Heartbeat und der Browser laeuft ins 6-Verbindungs-Limit.
  window.addEventListener('beforeunload', () => { if (es) es.close(); });

  connect();
  startWatchdog();

  function toggleRunning() {
    toggleBtn.disabled = true;
    fetch('/toggle', {method: 'POST', headers: {'X-COMTUX': '1'}})
      .then(r => {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(d => {
        const running = d.running !== false;
        toggleBtn.textContent       = running ? '■ STOPP' : '▶ START';
        toggleBtn.style.color       = running ? 'var(--gruen)' : 'var(--fehler)';
        toggleBtn.style.borderColor = running ? 'var(--gruen)' : 'var(--fehler)';
        toggleBtn.style.background  = running ? 'var(--an-bg)' : 'var(--aus-bg)';
      })
      .catch(err => { console.error('toggle:', err); })
      .finally(() => { toggleBtn.disabled = false; });
  }
</script>
</body>
</html>
""".replace("LOGO_B64_PLACEHOLDER", LOGO_B64)


# ==============================================================================
# HTTP Handler
# ==============================================================================
class ComtuxHandler(BaseHTTPRequestHandler):

    # HTTP/1.1: alle normalen Antworten setzen Content-Length, der SSE-Stream
    # setzt explizit "Connection: close". Vorher lief alles als HTTP/1.0 —
    # dadurch konnte der Browser den Stream nicht sauber vom Keep-Alive-Pool
    # trennen und Proxies pufferten die Antwort.
    protocol_version         = "HTTP/1.1"
    timeout                  = 65     # raeumt untaetige Keep-Alive-Threads ab
    disable_nagle_algorithm  = True   # Events ohne 40ms-Verzoegerung ausliefern

    def log_message(self, fmt, *args):
        pass   # Kein Access-Log im Container

    # ── Schutz gegen fremde Webseiten ───────────────────────────────
    #
    # Nachgewiesen am 14.10.2026 auf einem Testport:
    #
    #   curl -X POST -H "Origin: https://boeser-server.example" \
    #        -H "Content-Type: text/plain" --data '{"hotword_aktiv": false}' \
    #        http://127.0.0.1:7099/settings
    #   -> {"ok": true, "geaendert": ["hotword_aktiv"]}
    #
    # Dass die Web-UI nur auf 127.0.0.1 lauscht, schuetzt davor NICHT.
    # Der Browser des Benutzers steht ja auf diesem Rechner: eine
    # beliebige besuchte Seite kann an localhost schicken. Mit
    # Content-Type text/plain gilt der POST als "einfache Anfrage",
    # der Browser fragt vorher nicht um Erlaubnis (keine Preflight),
    # und der Server hier liest den Rumpf ohnehin als JSON — der
    # Content-Type war nie eine Huerde.
    #
    # Das Schlimme daran ist nicht das Umschalten, sondern
    # "hotword_aktiv": false. Danach hoert COMTUX auf JEDEN Satz im
    # Raum statt erst nach "comtux" — lautlos umgestellt von einer
    # Seite, die im Hintergrund offen ist.
    #
    # Geprueft wird:
    #   Origin  — den setzt der Browser bei jedem POST ueber Kreuz und
    #             laesst sich aus JavaScript nicht faelschen. Fehlt er
    #             ganz (curl, eigene Skripte auf diesem Rechner), ist
    #             es kein Browser-Angriff.
    #   Host    — gegen DNS-Rebinding: ein Name, der auf 127.0.0.1
    #             zeigt, macht aus einer fremden Seite sonst doch eine
    #             gleiche Herkunft.
    _ERLAUBTE_HOSTS = ("127.0.0.1", "localhost", "[::1]", "::1")

    @classmethod
    def _ist_lokal(cls, wert: str) -> bool:
        """Zeigt diese Adresse auf diesen Rechner?"""
        if not wert:
            return False
        rest = wert.split("://", 1)[-1]
        # Port abtrennen, IPv6 in Klammern beachten
        if rest.startswith("["):
            name = rest.split("]", 1)[0] + "]"
        else:
            name = rest.split(":", 1)[0]
        return name in cls._ERLAUBTE_HOSTS

    def _fremde_herkunft(self) -> bool:
        """True -> Anfrage ablehnen. Meldet den Grund auf der Konsole."""
        host = (self.headers.get("Host") or "").strip()
        if host and not self._ist_lokal(host):
            print(f"  ABGELEHNT: Host '{host}' ist nicht dieser Rechner "
                  f"(DNS-Rebinding?)", flush=True)
            return True
        herkunft = (self.headers.get("Origin") or "").strip()
        if herkunft and herkunft != "null" and not self._ist_lokal(herkunft):
            print(f"  ABGELEHNT: POST von fremder Seite '{herkunft}'",
                  flush=True)
            return True
        return False

    def do_GET(self):
        if self._fremde_herkunft():
            self.send_error(403, "forbidden origin")
            return
        if self.path == "/":
            self._html()
        elif self.path == "/status":
            self._json()
        elif self.path == "/stream":
            self._sse()
        elif self.path == "/whisrs":
            self._whisrs_zustand()
        else:
            self.send_error(404)

    def do_POST(self):
        if self._fremde_herkunft():
            self.send_error(403, "forbidden origin")
            return
        # Eigener Kopf als zweite Sperre gegen fremde Seiten (CSRF): ein
        # Browser schickt ihn nur, wenn die Seite ihn selbst setzt, und
        # fuer fremde Herkunft verlangt er dafuer eine Vorabfrage (OPTIONS),
        # die dieser Server nicht beantwortet. Eigene Skripte: -H "X-COMTUX: 1".
        if self.headers.get("X-COMTUX") is None:
            print("  ABGELEHNT: POST ohne X-COMTUX-Kopf", flush=True)
            self.send_error(403, "missing X-COMTUX header")
            return
        # Body lesen (auch wenn leer) — verhindert Verbindungs-Haenger.
        # Content-Length kommt von aussen und muss keine Zahl sein: bei
        # "Content-Length: abc" warf int() einen ValueError mitten im
        # Handler, und der Server antwortete mit einem Traceback im
        # Terminal statt mit einer klaren Absage (T9).
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            length = -1
        if length < 0:
            self.send_error(400, "bad Content-Length")
            return
        body_roh = b""
        if length > 0:
            if length > 64 * 1024:          # mehr braucht keine Einstellung
                self.send_error(413, "body too large")
                return
            body_roh = self.rfile.read(length)

        if self.path == "/settings":
            self._settings_schreiben(body_roh)
            return

        if self.path == "/whisrs":
            self._whisrs_umschalten(body_roh)
            return

        if self.path == "/toggle":
            # Aktuellen running-Status aus Status-Datei lesen, invertieren
            data = _read_status()
            new_running = not data.get("running", True)
            try:
                tmp = CONTROL_FILE + ".tmp"
                with open(tmp, "w") as f:
                    json.dump({"running": new_running}, f)
                os.replace(tmp, CONTROL_FILE)
            except OSError as e:
                # Vorher ging hier trotz fehlgeschlagenem Schreiben ein
                # 200 mit dem neuen Zustand hinaus: der Knopf im Browser
                # sprang um, COMTUX bekam den Befehl aber nie zu sehen.
                # /settings meldet denselben Fall schon immer als 500 (T10).
                print(f"CONTROL write error: {e}", flush=True)
                self._json_antwort({"error": f"nicht schreibbar: {e}"}, 500)
                return
            self._json_antwort({"running": new_running})
        else:
            self.send_error(404)

    def _settings_schreiben(self, body_roh):
        """Nimmt Einstellungen entgegen und legt sie fuer COMTUX ab.

        Geschrieben wird NICHT config.json — die liegt im Image des
        anderen Containers. Stattdessen die Uebergabedatei im gemeinsamen
        /data-Volume; COMTUX uebernimmt sie und fuehrt config.json nach.
        """
        try:
            daten = json.loads(body_roh.decode("utf-8") or "{}")
            if not isinstance(daten, dict):
                raise ValueError("Objekt erwartet")
        except Exception as e:
            self._json_antwort({"error": f"ungueltiges JSON: {e}"}, 400)
            return

        sauber, verworfen = {}, []
        for key, wert in daten.items():
            pruef = SETTINGS_ERLAUBT.get(key)
            if pruef is None or not pruef(wert):
                verworfen.append(key)
                continue
            sauber[key] = wert

        if verworfen:
            print(f"  SETTINGS verworfen: {verworfen}", flush=True)
        if not sauber:
            self._json_antwort({"error": "keine gueltigen Felder",
                                "verworfen": verworfen}, 400)
            return

        # Nur die tatsaechlichen Aenderungen melden
        aktuell = _read_status().get("settings") or {}
        geaendert = [k for k, v in sauber.items() if aktuell.get(k) != v]

        try:
            tmp = SETTINGS_FILE + ".tmp"
            with open(tmp, "w") as f:
                json.dump(sauber, f, ensure_ascii=False)
            os.replace(tmp, SETTINGS_FILE)      # atomar
        except Exception as e:
            print(f"SETTINGS write error: {e}", flush=True)
            self._json_antwort({"error": f"nicht schreibbar: {e}"}, 500)
            return

        self._json_antwort({"ok": True, "geaendert": geaendert,
                            "verworfen": verworfen})

    def _whisrs_zustand(self):
        """Kurzer Zustand des whisrs-Dienstes (PROTOTYP).

        Antwortet IMMER mit 200 und denselben Schluesseln — auch wenn der
        Dienst fehlt. Die Oberflaeche soll keinen Sonderfall kennen, und
        ein fehlendes whisrs ist kein Fehler des Web-Monitors.
        """
        if _whisrs is None:
            self._json_antwort({"da": False, "zustand": "", "version": "",
                                "backend": "", "meldung": "Modul fehlt",
                                "verlauf": []})
            return
        zustand = _whisrs.zustand()
        # Den erkannten Text gleich mitliefern: eine Abfrage statt zwei,
        # und die Seite kennt nur einen Weg.
        zustand["verlauf"] = _whisrs.verlauf(3) if zustand.get("da") else []
        self._json_antwort(zustand)

    def _whisrs_umschalten(self, body_roh):
        """Aufnahme an/aus (PROTOTYP).

        Verbindungsfehler und fachliche Absage werden getrennt gemeldet:
        beides kommt als 200 mit ok=false und einem Grund im Klartext,
        damit die Seite es anzeigen kann, ohne zwischen Fehlerarten
        unterscheiden zu muessen.
        """
        if _whisrs is None:
            self._json_antwort({"ok": False, "grund": "Modul fehlt"})
            return
        sprache = ""
        if body_roh:
            try:
                daten = json.loads(body_roh.decode("utf-8") or "{}")
                if isinstance(daten, dict):
                    wunsch = daten.get("sprache")
                    # Nur zwei Buchstaben, sonst nichts: der Wert geht an
                    # einen fremden Dienst weiter.
                    if isinstance(wunsch, str) and wunsch.isalpha() \
                            and len(wunsch) == 2:
                        sprache = wunsch.lower()
            except Exception:
                pass
        ok, auskunft = _whisrs.umschalten(sprache)
        if ok:
            self._json_antwort({"ok": True, "zustand": auskunft})
        else:
            print(f"  whisrs: {auskunft}", flush=True)
            self._json_antwort({"ok": False, "grund": auskunft})

    def _json_antwort(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self):
        # __VERSION__ wird erst hier ersetzt: HTML_PAGE ist eine
        # Zeichenkette auf Modulebene, VERSION steht dort schon fest.
        body = HTML_PAGE.replace("__VERSION__", VERSION).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _json(self):
        data = _read_status()
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # -- SSE-Hilfsfunktionen ----------------------------------------------
    def _emit(self, text):
        self.wfile.write(text.encode("utf-8"))
        self.wfile.flush()

    def _peer_gone(self):
        """Hat der Browser die Verbindung geschlossen (Reload/Tab zu)?

        Ein SSE-Client sendet nie Daten. Ist der Socket trotzdem lesbar,
        steht dort ein EOF — die Gegenstelle ist weg. Ohne diese Pruefung
        faellt das erst beim naechsten Schreibversuch auf, und zwar erst
        beim zweiten (der erste landet noch im Kernel-Puffer). Ein
        Reload-Burst wuerde sonst tote Streams stapeln, bis MAX_STREAMS
        greift und der Browser ein 503 bekommt.
        """
        try:
            r, _, _ = select.select([self.connection], [], [], 0)
            if not r:
                return False
            return self.connection.recv(1, socket.MSG_PEEK) == b""
        except OSError:
            return True

    def _event(self, name, payload, seq=None):
        """Ein SSE-Event. Nur Log-Events bekommen eine id — damit zeigt
        Last-Event-ID beim Reconnect immer auf eine Journal-Position."""
        chunk = f"id: {seq}\n" if seq is not None else ""
        chunk += f"event: {name}\n"
        chunk += f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
        self._emit(chunk)

    def _sse(self):
        """Server-Sent Events mit verlustfreiem Reconnect.

        Der Browser schickt beim Wiederverbinden automatisch den Header
        Last-Event-ID mit der zuletzt empfangenen Event-ID. Liegt diese
        noch im Journal, werden ausschliesslich die verpassten Log-Zeilen
        nachgeliefert (event: append) — das bereits gerenderte Log bleibt
        stehen. Nur wenn das Journal zu weit rotiert ist, geht ein
        Vollbild raus (event: snapshot, gap=true).
        """
        global _STREAM_COUNT
        with _STREAM_LOCK:
            if _STREAM_COUNT >= MAX_STREAMS:
                self.send_error(503, "too many streams")
                return
            _STREAM_COUNT += 1
        try:
            self._sse_loop()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass            # Client weg (Reload/Tab zu) — voellig normal
        finally:
            with _STREAM_LOCK:
                _STREAM_COUNT -= 1

    def _sse_loop(self):
        self.close_connection = True       # nie in den Keep-Alive-Pool
        self.send_response(200)
        self.send_header("Content-Type",  "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Connection",    "close")
        self.send_header("X-Accel-Buffering", "no")   # kein Proxy-Buffering
        self.end_headers()

        # Reconnect-Intervall fuer den Browser festlegen (ms)
        self._emit(f"retry: {RETRY_MS}\n\n")

        # --- Last-Event-ID auswerten ------------------------------------
        raw = self.headers.get("Last-Event-ID")
        try:
            last_id = int(raw)
        except (TypeError, ValueError):
            last_id = -1

        missed = _JOURNAL.since(last_id) if last_id >= 0 else None

        if missed is None:
            # Erstverbindung oder Journal-Luecke -> Vollbild.
            # Wird immer gesendet, auch wenn die Status-Datei (noch) fehlt;
            # _read_status() liefert dann den Platzhalter-Status.
            snap = _JOURNAL.snapshot()
            self._event("snapshot", {
                "state": snap["state"],
                "log":   snap["log"],
                "gap":   last_id >= 0,
            }, seq=snap["last_id"])
            sent_id = snap["last_id"]
        else:
            # Nahtloser Reconnect: nur Status + verpasste Zeilen.
            self._event("state", _JOURNAL.state())
            for item in missed:
                self._event("append", item, seq=item["id"])
            sent_id = missed[-1]["id"] if missed else last_id

        last_state = _JOURNAL.state()
        rev        = _JOURNAL.revision()
        last_beat  = time.monotonic()

        while True:
            # Kurze Warte-Scheiben: ein geschlossener Socket faellt damit
            # binnen PEER_CHECK_SEC auf, nicht erst beim naechsten Heartbeat.
            rev = _JOURNAL.wait(rev, PEER_CHECK_SEC)
            if self._peer_gone():
                return
            entries = _JOURNAL.since(sent_id)

            if entries is None:                 # Journal rotiert: neu aufsetzen
                snap = _JOURNAL.snapshot()
                self._event("snapshot", {
                    "state": snap["state"], "log": snap["log"], "gap": True,
                }, seq=snap["last_id"])
                sent_id    = snap["last_id"]
                last_state = snap["state"]
                last_beat  = time.monotonic()
                continue

            state = _JOURNAL.state()
            if state != last_state:
                self._event("state", state)
                last_state = state
                last_beat  = time.monotonic()

            for item in entries:
                self._event("append", item, seq=item["id"])
                sent_id   = item["id"]
                last_beat = time.monotonic()

            # Heartbeat deckt tote Sockets auf, bevor sich Threads stapeln
            if time.monotonic() - last_beat >= KEEPALIVE_SEC:
                self._emit(": keepalive\n\n")
                last_beat = time.monotonic()


def _read_status() -> dict:
    try:
        with open(STATUS_FILE) as f:
            return json.load(f)
    except Exception:
        return {
            "status":     "Warte auf COMTUX...",
            "color":      "#444444",
            "recognized": "",
            "log":        [],
            "updated":    "",
        }


# ==============================================================================
# Start
# ==============================================================================
# An welche Adresse sich die Web-UI bindet.
#
# Standard ist 127.0.0.1 — also NUR dieser Rechner. Vorher stand hier
# fest 0.0.0.0, und damit lauschte die Web-UI auf allen Netzwerk-
# schnittstellen. Im Docker fiel das nicht auf, weil die Portfreigabe
# in docker-compose.yml auf 127.0.0.1:7080 begrenzt ist. Sobald die
# Web-UI aber direkt auf dem Rechner laeuft, haengt sie ohne diese
# Begrenzung im ganzen Netz: jeder im selben WLAN sieht mit, was
# diktiert wird, und kann die Erkennung an- und ausschalten. Eine
# Zugangspruefung gibt es nicht.
#
# Im Container wird COMTUX_WEBUI_HOST bewusst auf 0.0.0.0 gesetzt —
# dort MUSS auf allen Schnittstellen gelauscht werden, damit die
# Freigabe greift, und die Begrenzung uebernimmt Docker.
HOST = os.environ.get("COMTUX_WEBUI_HOST", "127.0.0.1").strip() or "127.0.0.1"


if __name__ == "__main__":
    _JOURNAL.start()          # zentraler Status-Poller fuer alle SSE-Clients
    server = ThreadingHTTPServer((HOST, PORT), ComtuxHandler)
    if HOST not in ("127.0.0.1", "localhost", "::1"):
        print(f"  \033[1;33mACHTUNG: Web-UI lauscht auf {HOST} — im Netz "
              f"erreichbar, ohne Passwortschutz.\033[0m", flush=True)
    print(f"  COMTUX Web-UI gestartet: http://{HOST}:{PORT}", flush=True)
    print(f"  Status-Datei: {STATUS_FILE}", flush=True)
    print(f"  SSE-Journal:  {JOURNAL_CAPACITY} Zeilen, retry {RETRY_MS} ms", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("  Web-UI beendet.", flush=True)
