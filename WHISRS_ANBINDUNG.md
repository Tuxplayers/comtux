# COMTUX ↔ whisrs — Anbindung über den Unix-Socket

**Autor:** Heiko Schäfer (TUXPLAYER) | tuxhs.de
**Version:** 1.0.0 | **Datum:** 14.11.2026 | **Zeit:** 09:55
**Lizenz:** GPL-3.0-or-later — siehe `LICENSE`
**Stand:** Prototyp. Seit dem 14.11.2026 ist eine Anbindung im
Web-Monitor eingebaut — abschaltbar und ohne jede Abhängigkeit.
Bleibt die Antwort auf Issue #241 aus oder fällt sie negativ aus, lässt
sich alles in einem Zug entfernen: `comtux_whisrs.py`,
`comtux_whisrs_probe.py` und die mit `whisrs` benannten Stellen in
`comtux_webui.py`.

---

## Worum es geht

whisrs (github.com/y0sif/whisrs, MIT) ist ein Rust-Dienst für Diktat,
Vorlesen und sprachgesteuerte Befehle auf dem Linux-Desktop. Dieses
Dokument beschreibt, **wie** COMTUX mit ihm sprechen könnte — nicht, dass
es das tut. Der Probeclient `comtux_whisrs_probe.py` liegt daneben und ist
bewusst eigenständig: `comtux_kern.py` importiert ihn nicht.

Eine Entscheidung über die Zusammenarbeit steht aus (GitHub-Issue #241).

## Der Befund, der alles vereinfacht

**whisrs bringt die Schnittstelle schon mit.** Gemessen am 14.11.2026 auf
dem Entwicklungsrechner:

    $ python3 comtux_whisrs_probe.py info
      Socket : /run/user/1000/whisrs.sock
      Antwort: {"status": "info", "info": {"version": "0.2.0",
                "state": "idle", "backend": "local-whisper",
                "features": ["local-whisper","tray","overlay",
                             "hooks","recording","mcp"], ...}}

Der Dienst läuft dort seit dem 12.11.2026 und antwortete beim ersten
Versuch. `backend: local-whisper` heißt: er arbeitet offline, ohne Cloud.

## Das Protokoll

Abgelesen aus `whisrs/src/ipc.rs`, nicht geraten:

| | |
|---|---|
| Transport | Unix-Domain-Socket |
| Pfad | `$XDG_RUNTIME_DIR/whisrs.sock`, Rückfall `/tmp/whisrs-<uid>.sock` |
| Rahmung | 4 Byte Länge (`u32`, Netzwerk-Reihenfolge) + JSON |
| Befehl | `{"cmd": "status"}` — serde `tag = "cmd"`, kleingeschrieben |
| Antwort | `{"status": "ok", ...}` — serde `tag = "status"` |
| Ablauf | verbinden → Rahmen schreiben → **Schreibseite schließen** → Antwort lesen |

Bekannte Befehle: `toggle` (optional `language`), `cancel`, `status`,
`info`, `log` (mit `limit`), `clear-history`, `command`, `llm-command`
(mit `name`), `set-llm-instruction`, `speak`.

Dass whisrs `$XDG_RUNTIME_DIR` dem `/tmp`-Pfad vorzieht, ist dieselbe
Überlegung, aus der COMTUX seit dem 14.11.2026 seinen Instanz-Lock dort
ablegt (T4 in `SICHERHEITSANALYSE.md`): das Laufzeitverzeichnis gehört dem
angemeldeten Benutzer allein, `/tmp` gehört allen.

## Warum ein Socket und keine Sprachbindung

| | Aufwand | Gewicht | Haltbarkeit |
|---|---|---|---|
| **Socket (dieser Weg)** | gering | `socket`, `json`, `struct` — Standardbibliothek | gut |
| CLI über `subprocess` | sehr gering | ein Prozess je Aufruf, Textausgabe parsen | mäßig |
| PyO3-Bindungen | hoch | Rust-Toolchain, `maturin`, ein Binärteil je Python-Fassung | brüchig |

Gegen PyO3 sprechen zwei Dinge, die COMTUX gerade erst erreicht hat:

* **Der Installer braucht keinen Compiler.** `install.sh` läuft ohne root
  und ohne Build-Werkzeuge. Eine Rust-Toolchain wäre ein Rückschritt.
* **Ein Absturz risse COMTUX mit.** Bei PyO3 ist es derselbe Prozess.
  Über den Socket sind es zwei: fällt whisrs aus, bekommt COMTUX ein
  sauberes Nein.

## Fehlerresistenz — der eigentliche Punkt

COMTUX darf von whisrs **nie abhängen**. Der Probeclient wirft für jeden
Fall denselben Fehlertyp (`ConnectionError`) mit einem lesbaren Satz:

| Lage | Meldung |
|---|---|
| Dienst läuft nicht | `whisrs laeuft nicht (kein Socket unter …)` |
| Socket da, niemand nimmt ab | `Socket da, aber niemand nimmt ab: …` |
| Keine Antwort | `keine Antwort binnen 5 s` |
| Befehl unbekannt (Dienst legt auf) | `Dienst hat aufgelegt — Befehl unbekannt?` |
| Antwort kein JSON | `Antwort ist kein JSON: …` |

Der Aufrufer fängt genau diesen einen Typ ab und macht ohne whisrs
weiter.

### Zwei Fehlerarten, nicht eine

Gemessen am 14.11.2026, und der wichtigste Einzelbefund dieser Probe:

| Art | Erkennbar an | Bedeutung |
|---|---|---|
| **Verbindung** | `ConnectionError` | whisrs läuft nicht, antwortet nicht, Protokoll kaputt |
| **Fachlich** | `antwort["status"] == "error"` | whisrs läuft — der Befehl passt gerade nicht |

So kam `cancel` im Leerlauf zurück:

    {"status": "error", "message": "invalid state transition from idle on cancel"}

Das ist **keine** Ausnahme, sondern eine reguläre Antwort über denselben
Weg wie jede andere. Wer nur `ConnectionError` abfängt, hält dieses Nein
für ein Ja. `comtux_whisrs_probe.py` trennt beides mit `geglueckt()`:
`frage()` wirft bei Verbindungsproblemen, `geglueckt()` prüft danach die
fachliche Antwort. Zwei Fallstricke sind im Code bereits berücksichtigt:

* **`recv()` liefert oft weniger als verlangt.** Wer das übersieht, bekommt
  bei langen Antworten abgeschnittenes JSON und sucht den Fehler im
  Protokoll statt in der eigenen Schleife. `_genau_lesen()` liest in einer
  Schleife bis zur vollen Länge.
* **Die Längenangabe kommt von außen.** Über acht Megabyte wird abgelehnt,
  statt blind einen Puffer dieser Größe anzufordern.

## Was vor einer Anbindung geklärt sein muss

**Das Offline-Versprechen.** whisrs *kann* Groq, OpenAI und Deepgram —
hier läuft es auf `local-whisper`, also offline. Über den Socket bleibt
dieser Code in einem fremden Prozess: COMTUX schickt Befehle und
übernimmt keine Cloud-Pfade in den eigenen Quelltext. Bei PyO3 wäre das
anders. `PRIVACY.md` müsste dennoch sagen, dass ein zweites Programm
beteiligt ist und wie es eingestellt sein muss.

**Die Lizenzrichtung.** MIT darf in GPL-3.0 übernommen werden, umgekehrt
nicht. Bei zwei Programmen, die miteinander reden, stellt sich die Frage
gar nicht erst — ein weiterer Grund für den Socket.

## Empfehlung

Der Socket, und erst nach der Antwort auf Issue #241.

Als erster Schritt bietet sich nicht Diktat oder Spracherkennung an —
beides hat COMTUX selbst —, sondern die **Tastatur-Eingabe**: whisrs
beherrscht Tastaturbelegung, AltGr und tote Tasten; COMTUX braucht dafür
heute `ydotool`, das auf dem Laptop schlicht fehlte. Ein eng umrissenes
Stück, an dem sich zeigt, ob die Zusammenarbeit trägt.

## Was im Web-Monitor eingebaut ist (Prototyp)

| Teil | Datei |
|---|---|
| Socket-Logik | `comtux_whisrs.py` — einmal vorhanden, von beidem genutzt |
| Konsolenwerkzeug | `comtux_whisrs_probe.py` |
| Zustand abfragen | `GET /whisrs` |
| Aufnahme umschalten | `POST /whisrs` (verlangt `X-COMTUX`, wie `/toggle`) |
| Anzeige | Panel `whisrs-panel`, **unsichtbar solange der Dienst fehlt** |

Drei Dinge halten COMTUX unabhängig:

* **Der Import ist optional.** `comtux_webui.py` fängt ihn ab; fehlt
  `comtux_whisrs.py`, läuft der Web-Monitor unverändert weiter.
  Nachgewiesen mit einer Kopie ohne das Modul: `/status` antwortete
  weiter mit 200, `/whisrs` mit `{"da": false, "meldung": "Modul fehlt"}`.
* **`zustand()` wirft nie.** Die Rückgabe hat immer dieselben Schlüssel,
  auch wenn nichts läuft — die Oberfläche kennt keinen Sonderfall.
* **Nur Standardbibliothek.** `json`, `os`, `socket`, `struct`. Keine
  Rust-Werkzeuge im Installer, kein zusätzliches Paket.

Die Zeitgrenze liegt im Modul bei zwei Sekunden: Der Web-Monitor darf
nicht auf einen hängenden Dienst warten.

## Den Probeclient ausprobieren

    python3 comtux_whisrs_probe.py status       # fragt nur ab
    python3 comtux_whisrs_probe.py info         # Version, Backend, Faehigkeiten
    python3 comtux_whisrs_probe.py toggle       # Aufnahme an/aus
    python3 comtux_whisrs_probe.py toggle de    # mit Sprache fuer diese Sitzung
    python3 comtux_whisrs_probe.py cancel       # laufende Aufnahme abbrechen
    python3 comtux_whisrs_probe.py log 5        # die letzten fuenf Transkriptionen

`log` liefert je Eintrag `timestamp`, `text`, `backend`, `language` und
`duration_secs`. Der Text ist gesprochene Sprache des Nutzers — der
Probeclient zeigt ihn gekürzt an und verarbeitet ihn nicht weiter.

**Vorsicht bei `toggle`:** der Befehl startet die Aufnahme und lässt sie
laufen, bis ein zweites `toggle` oder ein `cancel` kommt.

Rückgabe 0 heißt: Antwort erhalten. 1 heißt: Fehler, im Klartext genannt.
Läuft whisrs nicht, ist das kein Absturz, sondern genau das Verhalten,
das COMTUX später zeigen soll.
