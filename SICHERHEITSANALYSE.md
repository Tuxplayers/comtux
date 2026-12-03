# COMTUX — Sicherheitsanalyse und Härtungs-Fahrplan

**Autor:** Heiko Schäfer (TUXPLAYER) | tuxhs.de
**Version:** 1.0.0 | **Datum:** 14.11.2026
**Lizenz:** GPL-3.0-or-later — siehe `LICENSE`
**Stand des Codes:** Branch `feature/v2.4-gui-tray-v2`, Commit `ea8f1fa`

---

## Stand 14.11.2026, 09:40 — sechzehn von siebzehn Schritten umgesetzt

| Punkt | Stand |
|---|---|
| T1, T2 | erledigt (Commit 4f9f7f7) — `shell=True` in `sitz_sprueche.py` und `hupen_warnung.py` |
| T3, T4, T6 bis T17 | **erledigt (14.11.2026)** — siehe die Tabelle unten, jeder Punkt ist dort abgehakt |
| **T5 — Git-Historie saeubern** | **zurueckgestellt. Nicht ausfuehren.** Ausdrueckliche Anweisung von Heiko. |
| whisrs-Integration | wartet auf die Antwort zu GitHub-Issue #241 im Projekt y0sif/whisrs. Bis dahin wird nichts uebernommen, gebaut oder eingebunden. |

T5 bleibt als einziger Punkt offen — und es ist der einzige, der sich nach
einem oeffentlichen Push nicht mehr zurueckholen laesst. Ein oeffentliches
Repository gibt jede alte Fassung her, und Forks, Klone und Archivdienste
bleiben auch nach einer spaeteren Korrektur bestehen. Die Entscheidung
darueber faellt Heiko vor dem 18. Dezember.

Termine, oeffentlich zugesagt im genannten Issue: **18.12.2026** Release,
**24.12.2026** Quellcode und Installationspaket zum Herunterladen.

---

## Worum es in diesem Dokument geht

COMTUX soll als freie Software auf GitHub veröffentlicht werden. Ab dem Tag,
an dem das Repository öffentlich ist, liest jeder den Quelltext — auch
Menschen, die darin nach Schwachstellen suchen. Dieses Dokument hält fest,
was eine vollständige Durchsicht des Projekts ergeben hat: was geprüft wurde,
welche Schwachstellen gefunden wurden und welche Schritte sie schließen.

Die Durchsicht war **rein lesend**. Es wurde keine Programmdatei geändert und
nichts ausgeführt, was in das laufende System eingreift. Was hier steht, ist
eine Bestandsaufnahme — die Umsetzung ist ein eigener Auftrag.

Der Blickwinkel war der eines Angreifers mit zwei Ausgangslagen, weil genau
die bei COMTUX realistisch sind:

1. **Der lokale Browser.** COMTUX bringt einen Web-Monitor auf Port 7080 mit.
   Dass dieser nur auf `127.0.0.1` lauscht, schützt weniger, als man denkt:
   der Browser des Nutzers steht ja auf demselben Rechner. Eine beliebige
   besuchte Seite kann im Hintergrund an `localhost` schicken.
2. **Die lokale Ausführung.** COMTUX startet und beendet Programme, schreibt
   Dateien nach `/tmp` und gibt Text an andere Programme weiter. Überall dort
   ist die Frage: Was passiert, wenn an einer dieser Stellen etwas anderes
   steht als erwartet?

---

## 1. Geprüfte Komponenten

| # | Komponente | Was daran geprüft wurde |
|---|---|---|
| 1 | `comtux_webui.py` | HTTP-Server, Prüfung von Origin und Host, die `X-COMTUX`-Sperre gegen fremde Seiten, der Ereignisstrom (SSE), und der gesamte HTML- und JavaScript-Teil, der im Browser läuft |
| 2 | `comtux_kern.py` | Befehlsausführung, Prozesssteuerung über `psutil`, der KWin-Rückfall, die Audio-Wege, die Übernahme von Einstellungen aus der Übergabedatei, der Instanz-Lock |
| 3 | `comtux_ollama.py` | Auswertung der KI-Antwort, Wetterabfrage bei wttr.in, Ermittlung des Ortsnamens |
| 4 | `comtux_release_export.py` | Die Filter und Verbotsmuster, mit denen der Werkszustand für GitHub zusammengestellt wird |
| 5 | `comtux_relay.sh` und `relay_launch()` | Der Weg vom Docker-Container auf den Host — die einzige Stelle, an der Container-Inhalte zu Programmstarts auf dem Rechner werden |
| 6 | `comtux_update.py` | Der pacman-Helfer und wie er mit dem sudo-Passwort umgeht |
| 7 | `docker/` | Dockerfile, docker-compose.yml, requirements.txt |
| 8 | `comtux.py`, `sitz_sprueche.py`, `hupen_warnung.py` | Ältere und kleinere Skripte, die beim Export mit ins Release wandern würden |
| 9 | Datenablage | `config.json`, `comtux.db`, Status-, Control- und Settings-Dateien, die `/tmp`-Pfade und die Dateirechte, mit denen das alles auf der Platte liegt |
| 10 | Git-Historie | Was früher einmal eingecheckt war und beim Veröffentlichen mit ans Licht käme |

### Was dabei ausdrücklich in Ordnung ist

Das gehört zum Bild, weil es zeigt, wo das Projekt bereits gut gebaut ist —
und weil man diese Stellen bei der Härtung nicht versehentlich verschlimmbessern soll:

- **Prozesse beenden.** `prozesse_von()` trifft nur exakte Prozess- und
  Dateinamen, prüft die Benutzerkennung, lässt den eigenen Prozess samt allen
  Elternprozessen und die Schutzliste außen vor und schickt ausschließlich
  SIGTERM. Kein `pkill -f`. Genau das hat früher die Shell von Claude Code
  mit erwischt und ist bewusst abgeschafft worden.
- **Die KI darf nichts Freies ausführen.** `ki_befehl()` vergleicht das, was
  das Modell vorschlägt, gegen den eigenen Befehlskatalog. Was nicht darin
  steht, wird genannt, nicht ausgeführt. Zusätzlich gibt es die Sonderregel,
  dass die KI COMTUX nicht beenden darf, wenn der gesprochene Satz das nicht
  selbst sagt.
- **Audio-Aufrufe ohne Shell.** Alle `pw-record`- und `pw-play`-Aufrufe
  übergeben Argumentlisten, keine zusammengebauten Befehlszeilen.
- **Netzwerk.** Der Web-Monitor bindet sich standardmäßig an `127.0.0.1`,
  und die Docker-Freigabe lautet `127.0.0.1:7080:7080`. Nach außen geht
  ausschließlich die Wetterabfrage an wttr.in.
- **Das sudo-Passwort** im Update-Helfer wird über die Standardeingabe
  übergeben, taucht in keiner Rückgabe auf, und der Aufruf ist eine Liste,
  keine Shell-Zeile.

---

## 2. Gefundene Risiken

Die Spalte **Risiko** bewertet, wie schlimm ein erfolgreicher Missbrauch
wäre und wie leicht er zu erreichen ist — nicht, wie wahrscheinlich es ist,
dass gerade jemand danach sucht.

| # | Kategorie | Fundstelle | Beschreibung | Risiko |
|---|---|---|---|---|
| R1 | Befehlseinschleusung | `sitz_sprueche.py:85` | Die Antwort des Sprachmodells wird ungefiltert in eine Shell-Zeile `echo "{text}" \| …` eingesetzt und mit `shell=True` ausgeführt. Enthält die Antwort `$(…)` oder Backticks, führt die Shell deren Inhalt aus. Die Datei würde beim Export mit ins Release wandern. | **Hoch** |
| R2 | Unsichere temporäre Datei | `comtux_kern.py:11195`, `11475`, `11602` | Das KWin-Skript wird unter einem vorhersagbaren Namen abgelegt: `/tmp/comtux_kwin_<Millisekunden>.js` (die Marke entsteht in `comtux_kern.py:11175` aus der Uhrzeit). `open(…, "w")` folgt einem dort vorbereiteten Symlink, und zwischen dem Schreiben und `loadScript` lässt sich der Inhalt austauschen. Dann führt KWin fremden Code in der Sitzung des angemeldeten Nutzers aus. | **Hoch** |
| R3 | Vertraulichkeit | Git-Historie | `config.json` steckt in 47 Commits, `comtux.db` in 44. Darin stehen die Seriennummer des Audio-Interfaces (`SC4E24080132`), der Wohnort (Kirchentellinsfurt) und der Befehlsverlauf mit Zeitstempeln — also mitgeschriebene Sprache. `comtux_release_export.py` säubert nur den aktuellen Arbeitsstand, nicht die Historie. | **Hoch** (bei Veröffentlichung) |
| R4 | Befehlseinschleusung | `hupen_warnung.py:66` | Es werden nur `"` und `'` aus dem Text entfernt. `$(…)` und Backticks bleiben stehen, und der Aufruf läuft mit `shell=True`. Die Texte sind heute fest eingetragen, also derzeit nicht auslösbar — das Muster bleibt aber offen und die Datei wandert mit ins Release. | Mittel |
| R5 | Dateirechte | `config.json`, `comtux.db`, `~/.local/share/comtux/` | Alles liegt mit 0644 beziehungsweise 0755 auf der Platte. Jeder andere Benutzer desselben Rechners kann den Befehlsverlauf, den erkannten Text, das Startprotokoll und die Kalenderfelder mitlesen. An keiner Schreibstelle wird `chmod 600` gesetzt; in `comtux_kalender.py:79` steht es nur als Hinweistext für den Nutzer. | Mittel |
| R6 | Unsichere Ablage | `comtux_webui.py:77` | Lässt sich das Verzeichnis unter `~/.local/share` nicht anlegen, weicht der Web-Monitor auf `/tmp/<datei>` aus — für Status-, Control- und Settings-Datei. In `/tmp` kann ein anderer Benutzer diese Dateien vorher anlegen und damit Einstellungen setzen. Das ist genau der Weg, den die Origin-Sperre an der Vordertür verschließt. | Mittel |
| R7 | Fehlerbehandlung | `comtux_webui.py:1302` | `int(self.headers.get("Content-Length", 0))` steht ungeschützt da. Ein POST mit `Content-Length: abc` löst mitten im Handler einen ValueError aus; der Server antwortet mit einem Traceback im Terminal statt mit einer klaren Absage. | Mittel |
| R8 | Falsche Rückmeldung | `comtux_webui.py:1318-1330` | `/toggle` antwortet mit 200 und dem neuen Zustand, auch wenn das Schreiben der Control-Datei fehlgeschlagen ist — der Fehler wird nur auf die Konsole gedruckt. Der Knopf im Browser springt um, COMTUX bekommt den Befehl aber nie zu sehen. `/settings` behandelt denselben Fall nebenan korrekt mit 500. | Mittel |
| R9 | Datenverlust | `comtux_release_export.py:40`, `:61` | `--ziel` ohne nachfolgenden Pfad führt zu einem IndexError. Schlimmer: `shutil.rmtree(ziel)` läuft ohne jede Prüfung. Ein Tippfehler wie `--ziel ~` löscht den genannten Ordner mitsamt Inhalt. | Mittel |
| R10 | Sperrliste statt Positivliste | `comtux_relay.sh:70-85` | Das Relay weist Befehle mit Sonderzeichen ab, gleicht sie aber nicht gegen die Befehlstabelle ab. Außerdem steht `$SAUBER` unquoted, wodurch `*` und `?` noch expandieren. Wer die Relay-Datei schreiben kann, startet beliebige Programme ohne Sonderzeichen auf dem Host. | Mittel |
| R11 | Alter Code im Release | `comtux.py:66`, `:82` | Eine ältere Fassung mit `shell=True` und `echo "{text}"`. Das Ausschlussmuster in `comtux_release_export.py:22` fängt `comtux_2_*`, `comtux_3_1` und `komtux*` ab — aber nicht `comtux.py`, `hupen_warnung.py` und `sitz_sprueche.py`. | Mittel |
| R12 | Rest-Angriffsfläche im Browser | `comtux_webui.py:1076`, `1108` | `escHtml` ersetzt nur `&`, `<` und `>`, keine Anführungszeichen. In `data-id="${e.id}"` wird überhaupt nicht maskiert. Heute nicht ausnutzbar, weil die IDs serverseitige Ganzzahlen sind — die Funktion trägt aber nicht, sobald dort einmal Daten in ein Attribut geraten. | Niedrig |
| R13 | Abhängigkeiten | `docker/requirements.txt` | Ausschließlich `>=`-Angaben, keine festen Versionen und keine Prüfsummen. Jeder Neubau zieht andere Stände; ein Fehler oder eine untergeschobene Version in einem Paket landet unbemerkt im Container. | Niedrig |
| R14 | Symlink / Startblockade | `comtux_kern.py:18786` | `/tmp/comtux.lock` hat einen festen Namen und wird mit `open(…, "w")` geöffnet. Ein anderer Benutzer kann die Datei vorher anlegen. | Niedrig |
| R15 | URL-Aufbau | `comtux_ollama.py:307` | `urllib.parse.quote(ort)` lässt Schrägstriche durch, weil die Voreinstellung `safe='/'` lautet, und der Ortsname kann aus dem gesprochenen Satz stammen. Der Zielrechner ist fest verdrahtet, es bleibt also beim Verbiegen des Pfads bei wttr.in. | Niedrig |
| R16 | Zeitfenster zwischen Prüfung und Tat | `comtux_kern.py:9063` → `9109` | Zwischen dem Einsammeln der PIDs in `prozesse_von()` und dem `terminate()` in `prozesse_beenden()` kann eine PID bereits an einen anderen Prozess neu vergeben worden sein. | Niedrig |

---

## 3. To-Do-Liste zur Härtung

Jeder Punkt nennt **was** zu tun ist, **wie** es umzusetzen ist und **warum**
es zählt. Die Reihenfolge ist absichtlich gewählt: zuerst die Wege, über die
Code zur Ausführung kommt, dann alles, was vor der Veröffentlichung erledigt
sein muss, danach die Sorgfaltsarbeiten.

### Stufe 1 — Ausführungswege schließen

| Nr. | Was | Wie | Warum |
|---|---|---|---|
| T1 | `spreche()` ohne Shell aufrufen | `sitz_sprueche.py:85-93`: statt `echo "{text}" \| piper …` mit `shell=True` ein `subprocess.Popen([PIPER_BIN, "--model", …], stdin=PIPE)` und den Text über die Standardeingabe schicken, die Ausgabe an `paplay` weiterreichen | Solange die Antwort des Sprachmodells durch eine Shell läuft, genügt ein `$(…)` in einer Modellantwort, um auf dem Rechner Befehle auszuführen. Ein Modell lässt sich über den gesprochenen Text beeinflussen — damit wird eine Wortmeldung zur Befehlsausführung |
| T2 | Dieselbe Umstellung am zweiten Fundort | `hupen_warnung.py:66-74`: ebenfalls auf Argumentliste und Standardeingabe umstellen und das Entfernen von Anführungszeichen ersatzlos streichen | Das Herausfiltern einzelner Zeichen ist der falsche Ansatz: `"` und `'` sind weg, `$(…)` bleibt. Wer Zeichen filtert, vergisst immer eines. Wer keine Shell startet, muss gar nichts filtern |
| T3 ✔ | KWin-Skripte sicher ablegen | `comtux_kern.py:11195`, `11475`, `11602`: `tempfile.mkstemp(suffix=".js")` verwenden statt `gettempdir()` plus Zeitstempel. Das Aufräumen über `os.unlink()` im `finally` bleibt wie es ist | `mkstemp` erzeugt den Namen zufällig und legt die Datei direkt mit den Rechten 0600 an. Damit lässt sie sich weder vorher als Symlink unterschieben noch nachträglich austauschen. Heute ist der Name aus der Uhrzeit ableitbar — und der Inhalt wird anschließend von KWin ausgeführt |
| T4 ✔ | Instanz-Lock aus `/tmp` holen | `comtux_kern.py:18786`: Pfad auf `$XDG_RUNTIME_DIR/comtux.lock` legen, nur wenn die Variable fehlt auf den bisherigen Pfad zurückfallen | `$XDG_RUNTIME_DIR` gehört dem angemeldeten Benutzer allein (0700). Dort kann niemand sonst eine Datei vorbereiten. Die Erkennung der zweiten Instanz über die Status-Datei bleibt davon unberührt |

### Stufe 2 — vor der Veröffentlichung

| Nr. | Was | Wie | Warum |
|---|---|---|---|
| T5 | **ZURUECKGESTELLT (14.11.2026) — nicht ausfuehren.** Entscheidung zur Git-Historie treffen | Entweder das Repository ohne Historie veröffentlichen (aus dem Export-Ordner einen frischen ersten Commit machen) oder die Historie mit `git filter-repo --path config.json --path comtux.db --invert-paths` säubern. Der zweite Weg schreibt alle Commit-Kennungen neu | Ein öffentliches Repository gibt jede alte Fassung her, nicht nur die neueste. In der Historie stehen die Seriennummer der Hardware, der Wohnort und der Befehlsverlauf. Einmal gepusht, lässt sich das nicht zurückholen: Kopien, Forks und Archivdienste bleiben bestehen |
| T6 ✔ | Exportfilter nachziehen | `comtux_release_export.py:22`: `comtux\.py`, `hupen_warnung\.py` und `sitz_sprueche\.py` in das Ausschlussmuster aufnehmen — oder T1 und T2 zuerst erledigen und die Dateien dann bewusst mitliefern | Diese drei Dateien wandern heute mit ins Release und enthalten `shell=True` mit zusammengebauten Befehlszeilen. Wer das Projekt bewertet, sieht zuerst den schwächsten Quelltext darin, nicht den stärksten |
| T7 ✔ | Sensible Dateien eng stellen | Beim Anlegen von `config.json`, `comtux.db` und den Status-, Control- und Settings-Dateien `os.chmod(…, 0o600)` setzen, das Verzeichnis `~/.local/share/comtux` auf `0o700` | `PRIVACY.md` sagt zu, dass Sprachdaten das Gerät nicht verlassen. Das ist richtig — aber auf dem Gerät liegen sie derzeit für jeden mitlesbar. Auf einem Rechner mit mehreren Konten ist das ein echter Mangel, und es ist die Art Detail, die bei einer Prüfung auffällt |
| T8 ✔ | Den `/tmp`-Rückfall abschaffen | `comtux_webui.py:73-78`: zuerst `$XDG_RUNTIME_DIR` versuchen; lässt sich auch dort nichts anlegen, mit einer verständlichen Meldung abbrechen statt still nach `/tmp` auszuweichen | Ein stiller Rückfall auf ein Verzeichnis, in das alle schreiben dürfen, hebelt die gesamte Absicherung des Web-Monitors aus — über die Datei statt über das Netz. Lieber ein klarer Abbruch als ein unbemerkt offener Zustand |

### Stufe 3 — Fehlerbehandlung und Sorgfalt

| Nr. | Was | Wie | Warum |
|---|---|---|---|
| T9 ✔ | `Content-Length` sauber lesen | `comtux_webui.py:1302`: in `try/except (TypeError, ValueError)` fassen, negative Werte mit 400 abweisen | Werte aus einem HTTP-Kopf kommen von außen und müssen keine Zahl sein. Ein Traceback im Terminal ist keine Antwort — und er verrät Pfade und Zeilennummern |
| T10 ✔ | `/toggle` ehrlich antworten lassen | `comtux_webui.py:1318-1330`: bei Schreibfehler mit 500 antworten, so wie `_settings_schreiben` es tut, und die Antwort über `_json_antwort()` erzeugen statt die Kopfzeilen ein zweites Mal von Hand zu bauen | Ein Knopf, der umspringt, obwohl nichts geschrieben wurde, belügt den Bedienenden. Bei einer Sprachsteuerung ist das besonders unangenehm: man glaubt, das Mikrofon sei aus, und es ist an |
| T11 ✔ | Den Export gegen Fehlbedienung sichern | `comtux_release_export.py:38-67`: `--ziel` ohne Wert abfangen; vor `rmtree` prüfen, dass das Ziel weder `/` noch das Benutzerverzeichnis noch das Projektverzeichnis noch ein übergeordneter Ordner davon ist; die Kopierschleife in `try/except OSError` fassen und bei Abbruch sagen, dass der Zielordner unvollständig ist | Ein Werkzeug, das rekursiv löscht, muss wissen, was es löscht. Der Standardpfad ist harmlos — ein von Hand getippter `--ziel`-Pfad ist es nicht, und genau dann ist man meist in Eile |
| T12 ✔ | Git-Aufruf im Export absichern | `comtux_release_export.py:34`: `FileNotFoundError` (kein git vorhanden) und `subprocess.CalledProcessError` (kein Repository) abfangen und als verständlichen Satz ausgeben; das Ergebnis einmal in einer Variablen halten, statt in Zeile 67 ein zweites Mal `git ls-files` aufzurufen | Wer das Projekt frisch herunterlädt und das Skript außerhalb eines Repositories startet, bekommt derzeit einen Traceback. Der zweite Aufruf ist zudem ein zweiter Fehlerpunkt ohne Gegenwert |
| T13 ✔ | Relay auf Positivliste umstellen | `comtux_relay.sh:70-85`: nur Startbefehle annehmen, die wörtlich in der Befehlstabelle stehen, und den Aufruf ohne Dateinamen-Expansion ausführen (`set -f`) | Die jetzige Sperrliste ist bereits ein großer Fortschritt gegenüber dem früheren `eval`. Sie verbietet aber nur Zeichen, nicht Programme — `systemctl poweroff` kommt ohne jedes Sonderzeichen aus. Die Entwickler-Direktive verlangt an dieser Stelle ausdrücklich das Whitelist-Prinzip |
| T14 ✔ | `escHtml` vollständig machen | `comtux_webui.py:1108`: zusätzlich `"` zu `&quot;` und `'` zu `&#39;` ersetzen; in Zeile 1076 `data-id="${escHtml(e.id)}"` schreiben | Die Funktion sieht aus, als würde sie überall tragen, und tut es in Attributen nicht. Das ist eine Falle für jede künftige Änderung an dieser Seite — heute harmlos, beim nächsten neuen Feld nicht mehr |
| T15 ✔ | Abhängigkeiten festnageln | `docker/requirements.txt`: die Versionen des laufenden venv per `pip freeze` ermitteln und als `==` eintragen | Ohne feste Versionen baut derselbe Quelltext morgen etwas anderes. Für ein Projekt, das jemand nachbauen soll, ist das die erste Hürde — und eine untergeschobene Paketversion fiele niemandem auf |
| T16 ✔ | Ortsnamen vollständig kodieren | `comtux_ollama.py:307`: `urllib.parse.quote(ort, safe="")` | Der Ortsname kann aus dem gesprochenen Satz kommen. Ein Schrägstrich darin verbiegt den Pfad der Anfrage. Die Wirkung ist gering, der Aufwand auch |
| T17 ✔ | PID vor dem Beenden erneut prüfen | `comtux_kern.py:9109-9130`: in `prozesse_beenden()` unmittelbar vor `terminate()` Name und Benutzerkennung noch einmal gegen das Ziel halten | Zwischen Einsammeln und Beenden vergeht Zeit, und Prozessnummern werden wiederverwendet. Die Lücke ist klein, aber die Prüfung kostet nichts — und COMTUX beendet fremde Programme, also muss die Trefferliste bis zur letzten Sekunde stimmen |

---

## Zum Weiterarbeiten

Dieses Dokument ist eine Bestandsaufnahme, kein Umbauauftrag. Jeder Punkt der
To-Do-Liste ist für sich umsetzbar und einzeln prüfbar. Sinnvoll ist, Stufe 1
und Stufe 2 vor dem ersten öffentlichen Push abzuschließen — alles darin ist
entweder ein Weg, auf dem fremder Code zur Ausführung kommt, oder etwas, das
sich nach der Veröffentlichung nicht mehr zurückholen lässt. Stufe 3 kann
danach in Ruhe folgen.
