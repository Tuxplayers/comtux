<!--
================================================================================
 PROJEKT      : COMTUX (Communication with TUX)
 DATEI        : CHANGELOG.md
 AUTOR        : Heiko Schäfer (TUXPLAYER) — tuxhs.de
 VERSION      : 1.6.2
 DATUM        : 23.10.2026
 UHRZEIT      : 22:35:00
 LIZENZ       : Proprietär / Commercial License — © 2026 Heiko Schäfer
 ZWECK        : Was wurde wann geändert — in verständlichen Worten.
 TUXPLAYER-RHODIUM-STANDARD
================================================================================
-->

# Änderungen an COMTUX

Damit ich in einem halben Jahr noch weiß, was hier passiert ist — und warum.

---

## 23.10.2026, 22:35 — Abnahmetest für den Mikrofonwechsel

`tests/test_mikrofon_umschalten.py` fährt den **echten** `audio_loop()` in
einem Faden und schaltet über den **echten** Speicherweg von COMTUX 4 um
(`_mikro_gewaehlt`). Nachgebaut ist davon nichts — ein Test, der den
Umschaltweg selbst nachbaut, hätte die Lücke mitgebaut, um die es geht.

Erfunden sind nur die Außenwelt und das Modell: zwei PipeWire-Eingänge,
eine Aufnahme, die einen Sinus liefert und mitschreibt, **welche Quelle
gefragt wurde**, und ein Modell, das immer denselben bekannten Befehl
zurückgibt. `execute_command()` ist stillgelegt — es führt sonst wirklich
Programme aus.

Geprüft wird die Strecke, die Heiko live geht:

```
papalook              → erkennt
umschalten auf 1824c  → erkennt, 18 Kanäle, PipeWire-Zweig
zurück auf papalook   → erkennt
```

Dazu zwei Zusicherungen, damit das nicht wieder auseinanderläuft: COMTUX 4
**meldet nur** (drei `EINSTELLUNG_NEU.set()`, kein `pipewire_weg_waehlen`,
kein `setze_pipewire_quelle`, kein `AUDIO_BACKEND =` im Fenster), und der
Kern **hat** den Code, auf den gemeldet wird.

Gegenprobe gemacht: mit stillgelegtem `EINSTELLUNG_NEU` fallen genau die
fünf Umschalt-Prüfungen durch. Der Test kann also scheitern.

`config.json` wird nicht angefasst — `CONFIG_FILE` zeigt während des Tests
auf eine Kopie im Zwischenspeicher.

---

## 23.10.2026, 22:15 — v4.0.33: Das Mikrofon lässt sich im Betrieb wieder umschalten

*„das hatte aber vorher alles funktioniert, das Umschalten."* Heiko hatte
recht — in **3.9.82 ging es, in COMTUX 4 nie.** Sein Protokoll vom
23.10.:

```
20:43:53  papalook        → Hotword erkannt, Wetter beantwortet
20:44:29  umgeschaltet auf 1824c  → Kopfzeile wechselt, grüner Haken
20:44:35  „Verarbeite…"   → nichts mehr erkannt
```

Der Vergleich mit **bd3b812 (v3.9.82)** hat zuerst alles ausgeschlossen,
was naheliegt. Die neun Funktionen der Aufnahme- und Mikrofonkette —
`detect_input_device`, `setze_pipewire_quelle`, `pipewire_weg_waehlen`,
`mikrofon_beim_start_pruefen`, `mikrofon_besser_suchen`,
`mikrofon_ersatz_suchen`, `_record_pipewire`, `_record_pipewire_vad`,
`aktiver_kanal` — sind **zeichengleich** mit 3.9.82. In `audio_loop()`
sind es vier Zeilen Unterschied, und keine betrifft die Erkennung:

```
13594  "comtux_3_0.py" → "comtux_kern.py"   (Hilfetext)
13968  speak(LEERLAUF_FRAGE) → ansage(LEERLAUF_FRAGE, gui)
14122  + pegel_melden(gui, _rms)
14387  + pegel_melden(gui, _ges_rms)
```

**Es fehlte eine Zeile.** Der Umschaltcode steht seit langem fertig in
`comtux_kern.py:13687` und wartet auf das Ereignis `EINSTELLUNG_NEU`: er
schließt den PortAudio- und den PipeWire-Strom, wählt die Quelle neu,
setzt `AUDIO_BACKEND` und sucht einen Ersatz, wenn am neuen Gerät nichts
ankommt. In 3.9 löste `_save_settings()` das aus
(`comtux_kern.py:13115`), in der Web-Oberfläche
`uebernimm_web_settings()` (`:10759`). COMTUX 4 schrieb nur die Datei —
`grep EINSTELLUNG_NEU COMTUX_4.py` fand nichts.

Damit war in COMTUX 4 der ganze Block toter Code: **auch Sprechtempo,
Sprache und Whisper-Modell** wurden im Betrieb nie übernommen.

Jetzt melden alle drei Speicherwege von COMTUX 4 ihre Änderung an den
Loop — `_alles_speichern`, `_einstellung_speichern`, `_mikro_gewaehlt`.
Kein eigener Umschaltcode im Fenster, nur der Anstoß; umgestellt wird im
Kern, auf demselben Weg wie in 3.9.82.

---

## 23.10.2026, 21:40 — v3.9.95: Der Aufnahmeweg wird wirklich umgestellt

Gemessen am 23.10.2026, während COMTUX lief:

```
pactl list source-outputs   8450  PipeWire  float32le 1ch 16000Hz
                                            ^^^ eine 18-Kanal-Quelle, mit 1ch geöffnet
pw-record --channels 18     Kanal  4: RMS 0.19060   ← das Mikrofon
                            Kanal  1: still         ← das, was COMTUX bekam
```

Im Fenster stand „kein Signal", und das war richtig.

`kanalweg_sichern()` hatte die PipeWire-Quelle gesetzt, aber nicht den
Schalter, der darüber entscheidet, ob sie überhaupt benutzt wird:
`audio_loop()` betritt den PipeWire-Zweig nur, wenn `AUDIO_BACKEND` auf
`sox` oder `arecord` steht. `detect_input_device()` setzt es auf
`sounddevice` — also lief der PortAudio-Weg mit `channels=1` weiter und
`ACTIVE_PW_QUELLE` war gesetzt, ohne je gelesen zu werden. `sox` heißt an
dieser Stelle nicht, dass sox benutzt wird; es ist der Schalter, mit dem
der Loop den PortAudio-Weg verlässt.

Dazu der zweite Fall, gefunden beim Vergleich mit v3.9.82: der Rückgriff
`if ACTIVE_PW_QUELLE: return True  # laeuft ohnehin schon so`. Beim
ersten Start stimmt das immer — `setze_pipewire_quelle()` ruft nur
`pactl set-default-source` und setzt die Variable gar nicht. Beim
**zweiten** Mal im selben Prozess stimmt es nicht: COMTUX 4 kann den
Sprach-Loop anhalten und neu starten, `comtux_vorbereiten()` läuft dann
erneut, `detect_input_device()` stellt `AUDIO_BACKEND` zurück auf
`sounddevice` — und die Quelle von vorhin steht noch da. Der Loop blieb
im PortAudio-Zweig. Jetzt wird der Schalter neu gesetzt statt ihm zu
glauben; bei einem Mono-Mikrofon bleibt alles wie es war.

`tests/test_kanalweg.py` prüft beide Fälle, 21 Prüfungen.

---

## 23.10.2026, 16:05 — v4.0.32: Die Ampel hört auf zu flackern

*„die Ampel schaltet viel zu schnell auf Zuhören und nicht Zuhören."* Im
Protokoll stand es im Zehn-Sekunden-Takt:

```
15:48:01  Tray: Start            → Ampel: aktiv
15:48:11  Warte auf Hotword...   → Ampel: pausiert
15:48:17  Tray: Start            → Ampel: aktiv
15:48:25  Warte auf Hotword...   → Ampel: pausiert
```

Übersetzt wurde bis dahin die **Farbe des Statustextes**, und „Warte auf
Hotword…" kommt in Orange (`#ff9900`) — derselbe Ton wie eine Pause.
Dabei ist das der **normale Hörzustand**: COMTUX lauscht auf das
Weckwort. Der Loop setzt diesen Status alle paar Sekunden neu und zog
damit jedes Mal die Ampel um, auch direkt nachdem Heiko im Tray auf Start
gedrückt hatte.

**Die Ampel folgt jetzt dem Schalter**, nicht dem Text: `adapter.running`
sagt, ob COMTUX zuhört. Nur ein echter Fehler (rot, etwa „Mikrofon ohne
Signal") sticht das. Die Zustandszeile im Fenster zeigt den Text
unverändert weiter — dort ist „Warte auf Hotword…" ja richtig.

Das ist mehr als Kosmetik: Die Ampel ist die einzige Anzeige, wenn das
Fenster zugedeckt ist. Eine, die zwischen grün und orange springt, ohne
dass sich etwas geändert hat, sagt nichts mehr — man gewöhnt sich daran,
sie zu ignorieren.

Neu: `tests/test_ampel.py`. Er spielt genau die Meldungsfolge aus dem
Protokoll durch (`COMTUX hoert zu`, `Warte auf Hotword...`,
`Verarbeite...`, `Unsicher`, `Kein Befehl`) und prüft, dass die Ampel
dabei **durchgehend** grün bleibt — und dass sie trotzdem auf Pause geht,
wenn der Schalter aus ist, und auf Rot bei einem echten Fehler.

---

## 21.10.2026, 22:00 — v3.9.94 / v4.0.31: Einstellungen gehen nie wieder verloren

**Heikos `config.json` schrumpfte von 75 Schlüsseln auf einen.** Um 18:27
drückte er auf „Einstellungen speichern" — den Knopf, den ich am 19.10.
eingebaut habe. Im Protokoll standen danach drei Fehler:

```
config.json nicht schreibbar: [Errno 2] Datei oder Verzeichnis nicht
gefunden: '...config.json.tmp' -> '...config.json'
FEHLER  einstellung  sprechtempo liess sich nicht speichern
```

Davor fünfmal `FADEN einstellung einstellung laeuft an`. **Das war mein
Fehler:** `_alles_speichern()` rief `_einstellung_speichern()` fünfmal,
und jeder Aufruf startete einen eigenen Faden. Fünf Fäden schrieben
dieselbe `config.json.tmp` und riefen `os.replace()` — der erste zog die
Datei weg, die anderen suchten sie vergeblich. Und wer durchkam, schrieb
seinen Teilstand über alles andere.

Verloren waren Mikrofonwahl, Sprache, Hotword, Wetterort, Sprechtempo und
18 Doku-Felder. **Wiederhergestellt aus Git** (`7f2b548`, 19.10. 19:50),
die seitdem gesetzten Werte aus dem Protokoll nachgetragen: 75 Schlüssel,
Studio 1824c Pro, Sprache `de`. Der kaputte Stand liegt als
`config.json.kaputt_2026-10-21_18-29` daneben.

**Sechs Schreibstellen, jede auf eigene Faust.** Beim Nachsehen waren es
nicht vier, sondern sechs: drei mit demselben Zwischennamen `.tmp`, zwei
**ganz ohne** — darunter `load_or_create_config()`, das eine beschädigte
Datei kommentarlos durch die Standardwerte ersetzte. Ein einziger
Lesefehler hätte also gereicht.

Alle sechs laufen jetzt durch **`config_datei_schreiben()`**. Nachgemessen:
`os.replace` steht nur noch an **einer** Stelle im ganzen Kern. Drei
Vorkehrungen, jede gegen einen Fehler, der wirklich passiert ist:

| | |
|---|---|
| **Sperre** | um Lesen *und* Schreiben. Ohne sie kamen von fünf Werten zwei an — und alle fünf meldeten Erfolg |
| **Eigener Zwischenname** | Prozess- und Fadennummer. Kein Schreiber zieht einem anderen die Datei weg |
| **Schrumpf-Riegel** | Hat die alte Datei mehr als doppelt so viele Schlüssel wie die neue, wird **zuerst gesichert** und gewarnt. Ein Schreibvorgang, der 75 Schlüssel auf einen reduziert, ist kein Speichern, sondern ein Fehler |

Dazu legt `load_or_create_config()` eine unlesbare Datei als
`.unlesbar_<Zeit>` beiseite, bevor es neu schreibt. Nach einem
abgebrochenen Schreibvorgang ist eine Datei halb kaputt, nicht wertlos.

**Der Speichern-Knopf steht jetzt oben.** *„das Speicherfenster muss
irgendwie neben die Mikrofonauswahl, nicht zu weit unten."* Richtig — wer
ein Mikrofon auswählt, will die Bestätigung sehen, ohne zu scrollen. Und
er schreibt **einmal** statt fünfmal: fünf Werte sind eine Änderung.

**Die Mikrofon-Abfrage war bei laufender Musik gesperrt.** Aufgefallen,
weil der Test bei spielender Musik rot wurde. „Welches Mikrofon hörst du?"
ist eine **Frage** — sie startet nichts und ändert nichts, und gerade bei
laufender Musik interessiert, wo COMTUX zuhört. Steht jetzt in
`MUSIK_MODUS_ERLAUBT`.

Neu: `tests/test_einstellungen_speichern.py` — er lässt **für jeden der
Schreibwege** fünf Fäden gleichzeitig laufen und prüft, dass die Datei
heil bleibt, nichts verloren geht und kein Zwischenstand liegenbleibt.
Dazu der Schrumpf-Riegel und die Stelle des Knopfes.

---

## 19.10.2026, 22:00 — config.json und comtux.db sind kein Quelltext mehr

Beide standen in der Versionierung und änderten sich bei **jedem Lauf**:
`config.json` in **46** Commits, `comtux.db` in **43** — meist ohne jeden
Bezug zu deren Inhalt, weil `gitsave` ein `git add -A` macht.

Schwerer wiegt, **was** darin steht:

- **`config.json`** trägt, was zu *einem* Rechner gehört: die
  **Seriennummer** des Audiointerfaces
  (`…Studio_1824c_SC4E24080132-00…`), den Wohnort für das Wetter, die
  Felder für den Kalender-Zugang.
- **`comtux.db`** ist der Befehlsverlauf — heute **359 erkannte Sätze**
  mit Zeitstempel. Mitgeschriebene Sprache gehört nicht auf einen
  Server.

Beide jetzt in `.gitignore` und mit `git rm --cached` aus der
Versionierung genommen. **Die Dateien bleiben auf der Platte**, COMTUX
läuft unverändert weiter: `load_or_create_config()` legt beim ersten
Start selbst eine `config.json` an, ein frischer Klon funktioniert also
ohne Zutun.

Neu daneben: **`config.example.json`** — alle 73 Schlüssel mit
vernünftigen Werten und den 18 `_doku`-Feldern, die erklären, wofür jeder
einzelne gut ist. Gerätefelder, Wetterort und Kalender-Zugang sind
**absichtlich leer**: leeres Gerätefeld heißt Automatik, leerer Wetterort
heißt, COMTUX ortet selbst. Die Seriennummer kommt darin nicht vor.

**Die Historie bleibt unangetastet.** Bei einem gepushten Branch mit
gesetztem Tag wäre Umschreiben der falsche Weg — die beiden Dateien
wandern ab jetzt einfach nicht mehr mit.

---

## 19.10.2026, 19:55 — install.sh zieht den Meilenstein nach

Gefragt: *„eigentlich war geplant, dass COMTUX die installierten
Programme abfragt … ich habe bisher noch kein Installationsskript
gesehen … ich will sehen, wie die Installation mit Try Run vonstatten
geht."*

**Beides gibt es — und die Programmerkennung ist besser als geplant.**
`install.sh` hat 918 Zeilen und einen **Trockenlauf** (`--trockenlauf`,
auch `--dry-run`), dazu `--status`. Die Programme werden nicht einmal bei
der Installation gescannt, sondern bei **jedem Start**:
`detect_installed_apps()` prüft `which` (alles aus pacman, yay, paru),
Flatpak-IDs und eigene Skripte. Auf diesem Rechner: 38 erkannt, 3 nicht
gefunden.

**Der Trockenlauf hat aber drei Stellen gezeigt, die seit dem Meilenstein
falsch waren:**

1. **`COMTUX_4.py` stand bei den optionalen Dateien** — als
   „Oberflaechen-Prototyp 4.0". Eine Installation hätte den Starter
   angelegt und die Datei, die er startet, **nicht mitgenommen**. Jetzt
   Pflichtdatei, zusammen mit `comtux_kern.py`.
2. **`customtkinter` galt als Zugabe**, mit der Meldung *„COMTUX 3.9
   laeuft trotzdem; nur COMTUX_4.py nicht."* Das stimmte, solange 4.0 ein
   Prototyp war — jetzt startet ohne customtkinter gar nichts. Steht bei
   den Pflichtpaketen.
3. **Der erzeugte Starter rief `comtux_kern.py`** auf, also den Motor
   statt des Programms. Dazu suchte die Prozesserkennung per `pgrep` nur
   nach `comtux_kern.py` — ein laufendes COMTUX galt damit als beendet,
   und der Installer hätte darüber installiert. Jetzt werden **beide**
   Namen geprüft (der alte bleibt: eine ältere Installation im selben
   `$HOME` läuft noch so), und die Versionsanzeige liest `COMTUX_4.py`
   mit Rückfall auf den Kern.

Trockenlauf danach: `Pflicht : COMTUX_4.py`, `pip install … customtkinter`,
`exec … COMTUX_4.py`. **Nichts verändert** — das Skript hält, was der
Name sagt.

---

## 19.10.2026, 19:43 — v3.9.93 / v4.0.30: „Mit welchem Mikrofon bin ich verbunden?"

Aus dem Live-Test: *„fast voller Erfolg, sämtliche Sprachbefehle erkannt,
bis auf discover — meinte er noch discord."*

**1. Discover gab es gar nicht.** `/usr/bin/plasma-discover` ist
installiert, stand aber in keiner Befehlstabelle. Was COMTUX nicht kennt,
kann es nur verwechseln — und die beiden Wörter sind sich zu **80 %**
ähnlich, liegen also dicht am unscharfen Schwellwert. Jetzt mit den
Formen, die Whisper daraus macht: `discover`, `diskover`, `disgover`,
`plasma discover`, `software zentrum`, `programme installieren`.

Ehrlich dazu: Dass Whisper **hört** „discord" statt „discover", ändert
das nur mittelbar. Beide Wörter fallen aus dem Whisper-Wortschatz heraus,
der bei 600 Zeichen gedeckelt ist. Den Deckel hebe ich **nicht** — am
18.10. war gemessen, dass Whisper Prompt-Wörter nachplappert und daraus
Befehle erfindet, die niemand gesagt hat.

**2. Die Mikrofon-Abfrage per Sprache.** *„hey comtux, mit welchem
Mikrofon bin ich verbunden, bei mehreren!"* Berechtigt: An diesem Rechner
hängen vier Soundkarten, und welche COMTUX hört, hat an einem Tag
**dreimal** gewechselt. Im Fenster steht es oben rechts — wer die Hand
nicht an der Maus hat, konnte es nicht erfahren.

Neu: `mikrofon_ansagen()` und vierzehn Formulierungen (`welches mikro ist
angeschlossen`, `wo hoerst du zu`, `mikrofon status` …). Die Antwort:

> „Ich hoere ueber Studio 1824c Pro, **Kanal 4 von 18**. Daneben haengt
> noch papalook AF 925 Pro."

**Der Kanal gehört dazu** — er war am 19.10. genau der Unterschied
zwischen „hört zu" und „hört nichts". Bei einem Mono-Mikrofon entfällt
die Zahl, sie wäre nur Ballast. Weiß COMTUX es nicht, sagt es das, statt
eine Zahl zu erfinden. Und es läuft über `speak()`: Es ist eine **Antwort
auf eine Frage** und muss auch über Musik kommen.

**3. Der Einstellungen-Reiter hatte keinen Bildlauf.** *„die Fenster bei
den Einstellungen sprengen den gesamten Eindruck und haben keinen
Bildlauf zum Scrollen."* Verursacht habe ich das selbst — Begrüßung,
Protokoll-Schalter und Speichern-Knopf kamen heute dazu. Jetzt liegt ein
`CTkScrollableFrame` dazwischen: Reiterhöhe bleibt, der Inhalt darf
länger sein.

Neu: `tests/test_mikrofon_abfrage.py`. **39 Tests grün.**

---

## 19.10.2026, 19:19 — v3.9.92 / v4.0.29: Das Protokoll wieder einschaltbar — und ein Player, den man vorlesen kann

Zwei Dinge aus dem Live-Test von 19:08, der sonst **bestanden** hat:
Hotword **0,98 s**, Befehle **2,1–2,6 s**, Pegel `0.0047` und `0.0745`
statt `0.0000`, Musik-Ansage kurz, Fenster geschlossen, sauber beendet.

**1. Das ausführliche Protokoll ist zurück — als Schalter.** Heute früh
abgeschaltet, weil „Warte auf Hotword" alle 15 Sekunden das Erkannte
überdeckte; am Abend der Gegenwunsch: *„wäre nett wenn der gesprochene
Text, auch was er erkannt hat, weiterhin in der Konsole erscheint während
der Entwicklungszeit, oder dass man das einstellen kann"* — für eine
Bildschirmaufnahme mit Kooha.

Beides stimmt, und beides geht. Neu: `protokoll_ausfuehrlich` in
`DEFAULT_CONFIG` (Standard **aus**), dazu der Schalter **„Ausführliches
Protokoll im Terminal"** im Reiter EINSTELLUNGEN. **`comtux --bruecke`
gewinnt über die Einstellung** — wer das tippt, will es jetzt sehen und
nicht erst etwas umstellen, das er danach zurücksetzt.

**2. „Musik laeuft auf plasma-browser-integration."** Technisch richtig,
zum Vorlesen unbrauchbar — ein Mangel in meiner eigenen Änderung von
heute Mittag. Der Plasma-Proxy heißt nach seinem Dienst, nicht nach dem
Programm. Jetzt: **„auf dem Browser"**, `kdeconnect` → **„auf dem
Handy"**, `mpris` → „auf dem Abspieler".

Neu: `tests/test_protokoll_schalter.py` — er hält die Rangfolge fest
(Flagge vor Einstellung) und dass der Schalter wirklich verdrahtet ist:
Kästchen, Speichern, Laden, Sammelknopf. **38 Tests grün.**

---

## 19.10.2026, 14:34 — v3.9.91: Wann COMTUX spricht und wann nicht

*„dazwischenquatschen geht gar nicht, egal wo."* Und schon am 13.10.2026
nachts: *„ich schaue gerade auf YouTube ein Video."*

Es gibt zwei Wege, und der Unterschied ist die ganze Regel — er stand
aber nirgends:

| | |
|---|---|
| `speak()` | spricht **immer** — Antwort auf einen Befehl |
| `ansage()` | schweigt bei Musik und Video — Zustandsmeldung, die Ampel sagt es dann |

Alle 60 Aufrufe durchgegangen. Die allermeisten sind Antworten und
bleiben: „wird beendet", „Text ist in der Zwischenablage", das Wetter,
die Rückfrage bei gefährlichen Befehlen, der Abschied. **Drei waren
falsch zugeordnet**, und alle drei reden ohne Anlass:

- **„Bist du noch da?"** (Leerlauf-Nachfrage). Niemand hat etwas gesagt,
  COMTUX fragt von selbst — und das über laufender Musik. Jetzt
  `ansage()`. Die Frist läuft trotzdem, das Fenster zeigt die Frage, und
  wer antwortet, wird gehört.
- **„Comtux pausiert."** und **„Comtux aktiv."** vom Schalter im Fenster.
  Das ist ein Zustand, keine Antwort.

Dazu steht die Regel jetzt **im Docstring von `speak()`** — dort sucht
sie, wer eine neue Meldung einbaut. Mit dem Merksatz: *Hat der Mensch
gerade etwas gesagt? Dann speak(). Sonst ansage().*

Neu: `tests/test_nicht_dazwischenreden.py`. Er hält die drei Fälle fest
**und** die Antworten, die kommen müssen — ein Test, der nur das
Schweigen prüft, würde irgendwann alles verstummen lassen.

Zwei Tests nachgezogen: `test_leerlauf_rueckfrage` erwartete `speak()`;
`test_sprachausgabe_start` suchte in den ersten 2000 Zeichen nach
`def speak(` — durch den längeren Docstring rutschte der Aufruf aus dem
Fenster, obwohl sich am Code nichts geändert hatte. **37 Tests grün.**

---

## 19.10.2026, 14:29 — v3.9.90 / v4.0.28: Der Pegel kommt aus dem Loop (Commit c von 3)

„kein Signal" stand im Fenster, während das Mikrofon voll aufgedreht war
und die Erkennung lief. Die Pegelanzeige wurde **ausschließlich vom
Stimmgerät** gespeist (`COMTUX_4.py`, Kommentar: *„Der Tuner misst
dauernd — damit hat der Hauptreiter eine LEBENDE Pegelanzeige"*). Lief
das Stimmgerät nicht, blieb der Startwert für immer stehen.

Das ist schlimmer als eine leere Anzeige: **„kein Signal" ist eine
Aussage.** Sie schickt einen zum Mikrofon, zum Kabel, zum Gain — an
diesem Tag mehrfach, obwohl alles in Ordnung war.

Neu: **`pegel_melden(gui, rms)`** im Kern, gerufen an **beiden**
Aufnahmewegen des Loops — und zwar **vor** dem Verwerfen zu leiser
Aufnahmen, denn gerade dann schaut man auf die Anzeige. Der Loop rechnet
den Wert ohnehin, um zu entscheiden, ob eine Aufnahme zu leise war; er
wird jetzt nur weitergereicht.

Die Methode ist **optional**: `HeadlessGUI` und die Tk-Oberfläche von 3.9
haben kein `set_pegel()`, dort passiert nichts. Und eine kaputte Anzeige
hält das Zuhören nicht auf — der Aufruf ist gekapselt.

**Kein „Prototyp" mehr, wo es jemand liest.** Der Kopf von `COMTUX_4.py`
sagte noch „DIES IST EIN PROTOTYP, KEIN ERSATZ" und „enthaelt KEINE
Spracherkennung"; im Reiter WARTUNG stand „Prototyp. Hier laeuft nichts
wirklich." Beides berichtigt — der Wartungstext bleibt ehrlich („noch
nicht angeschlossen"), nur das falsche Wort ist weg. `UMSTIEG_4_0.md`
sagt es jetzt in der Kopfzeile.

Neu: `tests/test_pegelanzeige.py`. **36 Tests grün.**

---

## 19.10.2026, 14:24 — v4.0.27: COMTUX 4 baut den Start nicht mehr nach (Commit b von 3)

`sprachloop_starten()` in `COMTUX_4.py` schrumpft von **217 auf 91
Zeilen**. Was wegfällt, ist der nachgebaute Startablauf: Lock, Config,
Programme, Mikrofonwunsch, Gerätesuche, Interface-Regler, Gerätprüfung,
Whisper, Wortschatz, Mikrofonprüfung, Web-Monitor, Begrüßung, Loop —
vierzehn Schritte, die es parallel zum Kern führte.

Genau dieser Nachbau war der Grund für vier Fehler in zwei Tagen, und
**jeden hat Heiko gefunden, nicht der Code**: der fehlende Instanz-Lock,
die fehlende Startbegrüßung, die nie gesetzten
Mikrofon-Umgebungsvariablen und die ungenutzte Kanalwahl. Seine Ansage:
*„Nicht mehr Stück für Stück nachbauen."*

Jetzt ruft 4.0 dieselben zwei Funktionen wie 3.9:

```
c39.comtux_vorbereiten(melden=…, version=…)   → alles bis zum Modell
      ↓  dazwischen baut jede Fassung ihre Oberfläche
LoopGui(…)                                     → hier der Adapter
      ↓
c39.comtux_loslegen(modell, adapter)           → Signale, Web-Monitor,
                                                 Begrüßung, Loop
```

Der Fortschritt des Ladens geht über einen `melden`-Rückruf in die
Zustandszeile — was in 3.9 das Startbild zeigt, zeigt 4.0 im Fenster.
Ein belegter Lock kommt als `RuntimeError` an und landet sichtbar im
Fenster, statt still nichts zu tun.

**Die Abnahme steht in `test_startablauf.py`:** Sie prüft, dass 4.0 beide
Funktionen ruft — und dass **vierzehn Einzelschritte dort nicht mehr
vorkommen**. Taucht einer wieder auf, ist es ein Nachbau, und der nächste
fehlende Schritt wäre nur eine Frage der Zeit. Ein Listenvergleich ist
dafür gar nicht nötig: es gibt nur noch **eine** Quelle für die
Schrittfolge.

Vier Tests zeigten noch auf `COMTUX_4.py` und wurden auf den Kern
gezogen (`test_sprachloop_4_0`, `test_startansage`,
`test_v4_hoert_beim_start`, `test_instanz_lock`). **35 Tests grün.**

Dazu berichtigt: der Eintrag von 14:35 trug eine geschätzte Uhrzeit — der
Commit lief um **14:14**.

---

## 19.10.2026, 14:14 — v4.0.26: Die Oberfläche aufgeräumt

Fünf Punkte aus dem Live-Test am 27-Zoll-Schirm.

**Zwei Felder, ein Inhalt.** „ERKANNTER TEXT" und darunter „VERLAUF"
zeigten dasselbe — einmal den blanken Satz, einmal denselben Satz mit
Zeichen davor. *„keine doppelte Fenster, Verlauf und Spracheingabe ist
doch dasselbe."* Geblieben ist **ein** Feld, und zwar das mit den
Zeichen, weil es mehr sagt: **↺** gehört, **✎** als Befehl verstanden,
**♪** an die Musik gegeben, **?** nicht sicher. Der blanke Satz steckt
darin. Das halbiert auch die Höhe des Reiters.

**Die Schrift war zu klein.** Alle 34 Schriftangaben angehoben: 9→11,
10→12, 11→13, 12→14. Der TUXPLAYER-Standard verlangt mindestens 11pt;
unten lagen Werte bei 9 und 10.

**Der Speichern-Knopf fehlte.** *„wo ist der Speicher-Knopf bei
Einstellungen und die Bestätigung, was übernommen wurde?"* Hier stand
stattdessen ein grauer Satz, dass es **keinen** Knopf gibt, und die
Bestätigung war klein und grau am unteren Rand. Jetzt:
**„✔ Einstellungen speichern"** in Cyan, 38 Pixel hoch, und die
Bestätigung darunter **fett in Grün** mit allem, was gilt. Gespeichert
wird weiterhin sofort bei jeder Änderung — wer COMTUX mit der Stimme
bedient, soll keinen Knopf suchen müssen. Der Knopf ist für die
Gewissheit da, nicht als Bedingung.

**Der Monitor-Link war keiner.** *„was bringt ein Link, wenn er physisch
nicht da ist?"* Richtig — in der Fußzeile stand `Monitor:
localhost:7080` als toter Text. Jetzt öffnet ein Klick den Browser, der
Zeiger wird zur Hand, und ein **⧉** sagt, dass dort etwas aufgeht.

Offen aus demselben Durchgang: was das Spektrogramm („numpy") im Alltag
beitragen soll — dazu fehlt mir noch, was genau stören soll.

---

## 19.10.2026, 14:01 — v3.9.89 / v4.0.25: Weniger Lärm — im Terminal und in der Ansage

Drei Beschwerden aus dem Live-Test, alle berechtigt.

**1. „was soll das mit der Brücke, ich konnte vorher alles sehen was COMTUX
erkannt hatte."** Stimmte: `[13:38:40] BRUECKE haupt loop_status Warte auf
Hotword...` kam alle 15 Sekunden, dazu „Verarbeite…/Hoere zu…" bei jeder
Aufnahme. Das Erkannte stand zwischen hunderten Zustandszeilen. Dabei ist
**jede** Brückenmeldung eine Doppelung dessen, was der Kern schon druckt.
Sie sind jetzt **standardmäßig aus**; für die Fehlersuche gibt es
`--bruecke`.

**2. „wenn man musik abspielt will man kein gequatsche von comtux ausser
die bestaetigung."** Gemessen im selben Lauf:

| Ansage | Dauer |
|---|---|
| „Es laeuft Musik. Ich hoere gerade nur auf Musikbefehle. Sag Musik aus…" | **9,4 s** |
| „Musik laeuft. Sade Greatest Hits Full Album 2026 - Best of Sade Collection…" | **9,2 s** |

Beides mitten in die Musik hinein. Jetzt: „Nur Musikbefehle." und — auf die
Rückfrage, was die Bestätigung sagen soll (*„musik laeuft und auf was"*) —
**„Musik laeuft auf Firefox."** Der Titel steht weiterhin im Fenster und im
Protokoll, wo man ihn lesen kann, ohne dass jemand dazwischenredet. Auch
beim Weiterschalten wird der neue Titel nicht mehr vorgelesen.

**3. „ich habe vlc gesagt und der hat freetube abgespielt."** `spiel musik
auf vlc` ging an den erstbesten Player: `_musik_kandidaten()` sortierte nur
nach Status, der gesprochene Wunsch kam darin gar nicht vor. Jetzt bekommt
`musik_steuern()` den Satz mit, und der **genannte Player steht vorn**. Ist
er nicht auf dem Bus (`spiel musik auf spotify`, Spotify läuft nicht),
bleibt es bei der alten Reihenfolge — statt gar nichts zu tun.

Nachgezogen: `test_musik` prüft jetzt, dass der Titel **nicht** gesprochen
wird und die Bestätigung den Player nennt; der Mock in `test_umlaute` kennt
den neuen Parameter.

---

## 19.10.2026, 13:52 — v3.9.88: Das Mikrofon auf Kanal 4 wird wieder gehört

COMTUX stand mit offenem Mikrofon da und reagierte auf nichts. Gemessen
am laufenden Gerät, statt geraten:

```
Kanal  4: RMS 0.19654  Spitze 1.0000   ← das Mikrofon, am Anschlag
alle anderen 17 Kanäle: still
```

Das Studio 1824c meldet sich als **eine Quelle mit 18 Kanälen**. Der Loop
nahm über sounddevice mit `channels=1` auf und bekam damit **Kanal 1** —
der ist leer. Daher „Grundpegel 0.0000" und „kein Signal", bei perfekt
eingestelltem Gain.

**Das war keine fehlende Funktion, sondern eine Regression.** Heikos
Hinweis: *„das programm muss automatisch erkennen, sieh doch in der
historie nach."* Er hatte recht — die Automatik ist lange gebaut:
`_record_pipewire()` sucht den lautesten Kanal jeder Aufnahme,
`aktiver_kanal()` regelt den Vorrang, und `mikrofon_beim_start_pruefen()`
sagt im Kommentar wörtlich *„ein Mikrofon auf Kanal 4 ist überhaupt erst
erreichbar"*. Sie lief nur nicht mehr an:

> `detect_input_device()` findet das Gerät über den **Namen**, setzt
> `AUDIO_BACKEND = "sounddevice"` und kehrt zurück → 
> `mikrofon_beim_start_pruefen()` steigt in der ersten Zeile aus
> (`not in ("sox", "arecord")`) → `pipewire_weg_waehlen()` wird nie
> gerufen → `ACTIVE_PW_QUELLE` bleibt leer → der Loop nimmt
> `channels=1`.

Neu: **`kanalweg_sichern()`**, aufgerufen in `comtux_vorbereiten()`
zwischen Gerätesuche und Mikrofonprüfung. Hat das gewählte Gerät eine
PipeWire-Quelle mit **mehr als einem Kanal**, gewinnt der PipeWire-Weg —
denn nur dort wird der Kanal gesucht. Ein gewöhnliches Mono-Mikrofon
bleibt beim kürzeren sounddevice-Weg, der sox-Weg bleibt unangetastet.

**Am echten Gerät nachgewiesen:**
```
Studio 1824c Pro: 18 Kanaele — Aufnahme ueber PipeWire,
                  der Kanal wird je Aufnahme gesucht
Probeaufnahme 2s: RMS 0.01367  →  Kanal 4
```

Dazu `tests/test_kanalweg.py`. Der Abnahmetest `test_startablauf` hat den
neuen Schritt sofort gemeldet — so soll er arbeiten.

**Noch zu beachten:** `audio_device_name` steht in der config inzwischen
auf leer (Automatik), und die PipeWire-Standardquelle ist das **papalook**
— COMTUX hört dann dort, nicht am 1824c. Wer das 1824c will, wählt es im
Reiter EINSTELLUNGEN; dann greift der neue Weg.

---

## 19.10.2026, 13:38 — v3.9.87: Ein Startablauf für alle Fassungen (Commit a von 3)

Vier Mal hat in COMTUX 4 ein Startschritt gefehlt, und vier Mal hat Heiko
es gefunden, nicht ich: Instanz-Lock, Startbegrüßung, die
Mikrofon-Umgebungsvariablen, die Pegelanzeige. Seine Ansage: *„Nicht mehr
Stück für Stück nachbauen."* Richtig — nachbauen heißt, beim nächsten
Schritt fehlt wieder etwas.

Der Ablauf steht jetzt **einmal** im Kern:

- **`comtux_vorbereiten()`** — Schritt 1–17: Lock, Startprotokoll, Config,
  Web-Einstellungen, Sprechtempo, `apply_app_config`, Mikrofonwunsch,
  Programme, Headless-Hotword, Datenbank, Ollama, Modellwahl,
  Interface-Regler, Gerätprüfung, Whisper, Wortschatz, Mikrofon.
- **`comtux_loslegen()`** — Signale, Web-Monitor, Begrüßung, Loop.

**Zwei Funktionen statt einer**, weil der Fensterbau mitten im Ablauf
liegt: erst das Startbild, dann das Modell, dann das Fenster. Genau dort
verläuft die Trennung — dazwischen baut jede Fassung ihre Oberfläche.

`__main__` schrumpft von **297 auf 107 Code-Zeilen** und behält nur, was
dorthin gehört: Aufrufargumente, Banner, `--audio-check`, Fensterbau,
`mainloop`. Ein Test prüft, dass keiner der elf Startschritte mehr doppelt
dort steht.

**`tests/test_startablauf.py` ist die Abnahme.** Er hält die Schrittfolge
fest — fällt einer weg oder rutscht einer an die falsche Stelle, schlägt
er an. Mit den Regeln, die sich teuer erarbeitet haben: Lock ganz vorn;
Mikrofonwunsch **vor** der Gerätesuche (sonst Standardquelle, 19.10.);
Hardware richten **vor** dem Messen; Programme erkennen **vor** dem
Wortschatz; Begrüßung **vor** dem Loop (sonst hört COMTUX sich selbst,
13.10.).

**Beweis, dass 3.9 unverändert ist:** 31 Tests grün, kein COMTUX
gestartet. Dazu die Falle, die bei so einem Umzug am teuersten wäre —
Modulvariablen, die in einer Funktion still lokal werden: nachgemessen,
`INITIAL_PROMPT` wächst von 30 auf 595 Zeichen und `COMTUX_DB` wird
gesetzt, die `global`-Deklarationen greifen also.

Vier Tests zeigten auf `__main__` und wurden auf die Funktionen gezogen
(`test_instanz_lock`, `test_startansage`, `test_v4_hoert_beim_start`,
`test_audio_geraetewahl`).

Dazu: **`comtux` startet ab jetzt `COMTUX_4.py`.** Der Alias `comtux4`
ist entfallen — es gibt keine zweite Fassung mehr zum Danebenherlaufen.
Sicherungen: `~/.local/bin/comtux.bak_20261019_vor_v4` und
`bashrc.bak_20261019_133004`.

---

## 19.10.2026, 13:24 — Nachweis: 4.0 kann Spracheingabe, Befehle und Wetter

Verlangt: *„ich bin noch unzufrieden dass Version 4 nicht das kann was die
Dreier konnte — Spracheingabe, Befehle und Wetterabfrage müssen in
Version 4 funktionieren."*

Zweimal hatte ich die Parität durch **Lesen** geprüft und zweimal etwas
übersehen (die Umgebungsvariablen fürs Mikrofon, die Pegelanzeige).
Gelesener Code beweist nichts. `tests/test_paritaet_4_0.py` geht den Weg
jetzt wirklich — mit dem **echten** `LoopGui`-Adapter aus `COMTUX_4.py`
als Oberfläche, headless, ohne Mikrofon und ohne dass ein Programm
startet:

| | Nachgewiesen |
|---|---|
| **Spracheingabe** | `hey comtux` und das verhörte `komm tux` treffen, `computer` nicht; das Weckwort wird sauber aus dem Befehl geschnitten; das `tiny`-Modell lädt in 0,4 s |
| **Befehle** | `firefox` startet wirklich, `musik pause` geht an playerctl, `lautstaerke hoch` an pactl; verhört (`firefux`) findet die unscharfe Suche |
| **Wetter** | `wie wird das wetter` wird gesprochen beantwortet, **ohne** ein Programm zu starten; `morgen` hat seinen eigenen Weg |
| **Gefährliche Befehle** | `herunterfahren` fährt nicht herunter, sondern fragt nach |
| **Custom Thinker v0** | `schliesse gitlab` startet nicht versehentlich Firefox |
| **Oberfläche** | alle sieben Dinge, die `audio_loop()` am gui-Objekt anfasst, kennt der Adapter; Status und erkannter Text kommen an |

Beim ersten Lauf schlug der Test fehl: `befehl_finden("firefox")` fand
nichts. Das war **kein** Fehler in 4.0, sondern im Test — `COMMANDS` ist
beim Import fast leer, erst `detect_installed_apps()` trägt ein, was auf
diesem Rechner steht (im Betrieb 77 Befehle, 434 Aliase). 4.0 ruft das
beim Start, genau wie 3.9. Der Test bildet den Start jetzt nach.

**Was noch fehlt:** die Pegelanzeige im Reiter HOEREN. Sie wird
ausschließlich vom Stimmgerät gefüttert (`COMTUX_4.py:1831`) — läuft das
nicht, steht „kein Signal" für immer da, egal wie laut gesprochen wird.
Der Sprach-Loop meldet keinen Pegel; die Statusdatei für den Web-Monitor
enthält auch keinen. Das braucht eine achte Methode an der
`LoopGui`-Schnittstelle und einen Eingriff in `audio_loop()`.

---

## 19.10.2026, 13:21 — v3.9.86 / v4.0.24: Die Dateien heißen jetzt, was sie sind

`comtux_3_0.py` → **`comtux_kern.py`** (der Motor)
`comtux_4_0_test.py` → **`COMTUX_4.py`** (hier wird gestartet)

Mit `git mv`, die Historie bleibt also erhalten. 193 Stellen in 55 Dateien
nachgezogen. **Nicht** angefasst wurden `CHANGELOG.md`,
`FEIERABEND_*.txt` und `UEBERGABE_*.md`: das sind historische Protokolle,
dort stand der alte Name zu Recht. Ebenso `comtux_3_1.py` — eigener
Auftrag.

Beide Köpfe sagen jetzt, was die Datei ist: `COMTUX_4.py — START. Die
gueltige Fassung.` und `comtux_kern.py — der MOTOR. Start ueber
COMTUX_4.py. Hiess bis zum 19.10.2026 comtux_3_0.py.`

**Der Datenschutz-Reiter in 4.0 war fast leer.** Vier fest eingetippte
Zeilen, während 3.9 die vollständige `PRIVACY.md` zeigt und darunter die
DSGVO-Leiste. Gemeldet: *„die ganzen Datenschutzeinstellungen fehlen"* —
stimmte. Neu: `privacy_text()` und `DSGVO_PUNKTE` im Kern, von beiden
Fassungen genutzt. Die Kopfzeile der Erklärung trägt die Version des
**laufenden** Programms, kann also nicht veralten (in `PRIVACY.md` stand
schon einmal 3.3.0, während COMTUX längst weiter war).

**Der Reiter heißt wieder ausgeschrieben:** `EINSTELLUNGEN` statt
`EINSTELLG`. Die Breitenprüfung im Test ging von 14 auf 15 Zeichen — ein
Wort, das niemand lesen kann, spart keinen Platz.

Zwei Tests nachgezogen: `test_umlaute` schaltet KWin im Test ab (der
qdbus-Aufruf von Custom Thinker v0 landete im Popen-Wächter und ließ den
Satz aussehen, als wäre er im Popen-Zweig gelandet), `test_oberflaeche_4_0`
trägt die neue Breitengrenze.

**Achtung beim Start:** `~/.local/bin/comtux` und der Alias `comtux4`
zeigen noch auf die alten Dateinamen und müssen nachgezogen werden.

---

## 19.10.2026, 13:11 — v3.9.85 / v4.0.23: COMTUX 4 hört beim Start zu — und auf dem richtigen Mikrofon

Zwei Fehler, ein Lauf. Um 13:05 lief COMTUX 4 eine Minute und hörte
**nichts**.

**1. Das eingestellte Mikrofon kam nie an.** Im Protokoll stand
`Mikrofon: [18] pipewire (PipeWire auto-detect)` und
`[Raum: Grundpegel 0.0000]`, obwohl in `config.json` das Studio 1824c
steht. Der Grund: `detect_input_device()` liest den Wunsch aus den
**Umgebungsvariablen** `COMTUX_AUDIO_NAME` und `COMTUX_AUDIO_DEVICE`,
nicht aus `APPCONFIG`. 3.9 setzt sie vor dem Aufruf, 4.0 setzte sie
**nirgends** — und bekam die Standardquelle. Keine einzige Aufnahme in
der ganzen Minute.

Neu: `audio_wunsch_setzen()` auf Modulebene, von beiden Fassungen
gerufen, in 4.0 **vor** `detect_input_device()`. Der Name geht dem Index
vor, und eine von Hand gesetzte Umgebungsvariable gewinnt.

**2. `--loop` ist entfallen.** Ohne die Flagge rührte 4.0 das Mikrofon
nicht an und meldete „Prototyp laeuft — keine Spracherkennung". Gemeldet
mit den Worten: *„was soll das mit dem loop überhaupt, ich habe doch
gesagt dass COMTUX 4 voll funktionstüchtig sein soll."* Berechtigt — die
Flagge war ein Zugeständnis an den Prototyp und gehört nicht in eine
Fassung, die COMTUX sein soll.

Jetzt hört COMTUX 4 beim Start zu. Wer nur ins Fenster schauen will,
startet mit **`--nur-ansehen`**; dann bleibt das Mikrofon frei und 3.9
darf daneben laufen. `--loop` wird weiter angenommen, damit alte Aufrufe
nicht ins Leere laufen.

Dazu berichtigt: die Oberfläche behauptete von sich, keine
Spracherkennung zu haben — falsch seit v4.0.11, als der echte Loop aus
3.9 angeschlossen wurde.

**Was diese beiden Fehler verbindet:** Meine Paritätsprüfung von heute
Morgen hat auf Funktionsaufrufe geschaut und Umgebungsvariablen nicht
betrachtet. Darum stand die Mikrofon-Lücke in keiner der sechs Zeilen.
`tests/test_v4_hoert_beim_start.py` hält beides fest — es sind stille
Fehler: Fenster steht, Ampel ist grün, und niemand hört etwas.

Nachgezogen: `test_sprachloop_4_0` prüft jetzt `--nur-ansehen` statt
`--loop`, `test_audio_geraetewahl` die neue Lock-Funktion.

---

## 19.10.2026, 10:57 — v3.9.84 / v4.0.22: Die Begrüßung beim Start — für beide Fassungen, abschaltbar

4.0 sprach beim Start **gar nicht**. Der Satz stand nur im
`__main__`-Block von `comtux_3_0.py`, und den führt ein Import nie aus.

Damit fiel auch `tts_geraet_wecken()` aus — und das war die eigentliche
Lücke. Die halbe Sekunde Pause hilft nämlich nur, wenn **unmittelbar
danach** gesprochen wird; sonst hat PipeWire das Ausgabegerät längst
wieder suspendiert. Hätte man sie einfach vor `audio_loop()` gesetzt,
wäre sie wirkungslos gewesen: in 4.0 kommt die erste Ausgabe erst beim
ersten „Ja?" nach dem Weckwort, also Minuten später.

**Neu:** `startansage_sagen()` auf Modulebene, mit `STARTANSAGE_TEXT`.
Der Satz stand bis dahin **zweimal** im Quelltext (GUI- und
Headless-Pfad, mit unterschiedlichem Wortlaut) — jetzt an einer Stelle.
Beide Pfade von 3.9 rufen die Funktion, 4.0 ruft sie in
`sprachloop_starten()` nach dem Modell-Laden.

**Die Reihenfolge ist keine Kosmetik:** Pause → Ansage (synchron
abgewartet) → **erst dann** der Loop. Steht das Mikrofon schon offen,
während COMTUX spricht, hört es sich selbst — am 13.10.2026 wurde aus dem
Wort „Dein" das Wort „dateien", und der Dateimanager ging auf. Der Test
schlägt an, wenn die Begrüßung je hinter den Loop rutscht.

**Abschaltbar, und zwar im Fenster:** `DEFAULT_CONFIG` trägt
`startansage: true` (Verhalten wie 3.9) samt `_doku_startansage` — eine
Stelle für beide Fassungen. Dazu im Reiter **EINSTELLG** der Schalter
**„Begrüßung beim Start"**. Wer COMTUX ohne Hände bedient, editiert keine
JSON-Datei.

Ist die Ansage aus, entfällt auch die Pause und der Loop beginnt sofort —
**stumm heißt nicht taub.** Den ersten Satz schützt dann der kalte Vorlauf
(`tts_vorlauf_kalt_ms`, 2500 ms), das erste „Ja?" kommt also trotzdem
vollständig. Eine eigene Prüfung hält das fest: zwischen Ansage und Loop
darf kein `return` stehen.

Nebenbei bleibt `ansage()` zuständig dafür, **ob** gesprochen wird: läuft
Musik oder ein Video, schweigt sie und die Ampel im Systemtray sagt es
stattdessen.

Neu: `tests/test_startansage.py`. Er hat einen wiederkehrenden Fehler in
meinen eigenen Prüfungen aufgedeckt — dreimal an zwei Tagen suchte eine
Prüfung einen Funktionsnamen und fand ihn in der **Begründung darüber**
statt im Aufruf darunter (einmal 3 Treffer statt 2, zweimal eine falsche
Reihenfolge). Der Test filtert Kommentarzeilen jetzt weg.

Zweiter Punkt von sechs. Offen: `start_protokollieren()`,
`signale_verbinden()`, `setup_sprechtempo()`, `audio_bericht()`.

---

## 19.10.2026, 09:19 — v3.9.83 / v4.0.20: Der Instanz-Lock gilt jetzt für beide Fassungen

Am Abend des 18.10.2026 liefen `comtux` (3.9) und `comtux4` (4.0)
**gleichzeitig**. Beide wollten dasselbe Mikrofon.

Möglich war das, weil der Lock allein im `__main__`-Block von
`comtux_3_0.py` stand — und den führt ein Import nie aus. 4.0 importiert
die Datei als Modul und hatte damit **gar keinen** Instanzschutz.

**Neu:** `instanz_lock_nehmen()` und `instanz_lock_freigeben()` stehen auf
Modulebene, mit `INSTANZ_LOCK_PFAD = "/tmp/comtux.lock"` — demselben Pfad
für jede Fassung. Beide Prüfungen bleiben: `flock` (greift nur innerhalb
eines Dateisystems) **und** `_andere_instanz()` über die Status-Datei, denn
Desktop und Docker-Container haben getrenntes `/tmp`.

- **3.9** ruft die Funktion in `__main__` statt eigener Zeilen; kein
  Doppelcode mehr. `--audio-check` nimmt weiterhin keinen Lock — der
  Bericht soll gerade dann laufen, wenn schon eine Instanz hört.
- **4.0** nimmt ihn in `sprachloop_starten()`, **bevor**
  `mikrofon_beim_start_pruefen()` Pegel misst, und gibt ihn im `finally`
  zurück. Bewusst dort und nicht beim Fensterbau: den Prototyp
  **anzusehen** bleibt erlaubt, während 3.9 läuft — erst wer zuhört,
  belegt das Gerät.

Zwei Entwurfsentscheidungen: Die Funktion **druckt nichts**, sondern gibt
`(ok, grund)` zurück — 3.9 zeigt den Grund im Terminal, 4.0 im Fenster.
Und lässt sich gar kein Lock anlegen (Rechte, volles Dateisystem), startet
COMTUX **trotzdem** mit Warnung: lieber ohne Instanzschutz hören als gar
nicht.

Neu: `tests/test_instanz_lock.py`. Er prüft nicht nur, dass es die Funktion
gibt, sondern dass sie **wirklich sperrt** — ein zweiter Prozess versucht
denselben `flock` und muss scheitern.

Dazu berichtigt: die Tabelle „Was 4.0 noch fehlt" in `UMSTIEG_4_0.md`
stammte vom 15.10.2026, also von vor v4.0.11, und war überholt. Seitdem
ruft 4.0 den echten Loop aus 3.9 (1475 Zeilen) und hat damit Aufnahme,
Whisper, Sprachausgabe, Ruhe-Modus, Leerlauf, Hotword und alle Befehle
geerbt. Was wirklich fehlte, stand im `__main__`-Block — sechs Punkte,
die Etappe 1 abarbeitet.

Erster Punkt von sechs. Offen: `tts_geraet_wecken()`,
`start_protokollieren()`, `signale_verbinden()`, `setup_sprechtempo()`,
`audio_bericht()`.

---

## 18.10.2026, 20:52 — v3.9.82: Custom Thinker v0: Fenster schließen über KWin-Fensterliste

Am 07.10.2026 um 04:34 antwortete COMTUX auf sechs Sätze immer dasselbe:
„Schließen gemeint, aber kein Programm erkannt" — bei `gitlab`, `emoji`,
`solar`, `freetube`, `neochat` und `whatsapp`.

Gesucht wurde gegen `KILLABLE_APPS`, eine Liste mit 45 Namen. Die Liste zu
verlängern löst es nicht: **`gitlab` und `solar` sind Browser-Tabs, keine
Prozesse** — sie können darin nie stehen. Also wird jetzt gefragt, was
wirklich offen ist.

**Neu:** `fenster_schliessen_versuch()` greift erst, wenn `find_app_to_kill()`
nichts gefunden hat. `_kwin_fensterliste()` fragt KWin per DBus nach den
offenen Fenstern (kein xdotool — das sieht auf Wayland nur COMTUX selbst),
`_fenster_treffer()` hält die Wörter des Satzes dagegen, und
`_kwin_fenster_zu()` schließt **ein** Fenster über `closeWindow()`. Kein
`pkill`: ein Programm mit ungespeicherter Arbeit darf nachfragen.

**Die Grenze wurde gemessen, nicht geschätzt.** Bei allen sechs Fällen steckt
der gesprochene Name als eigenes Wort im Fenstertitel (`solar` →
„Solar — Dolphin"). Im unscharfen Korridor darunter liegen fast nur
Verwechslungen: `steam`/`stream` 0.91, `neochat`/`chat` 0.73, `gitlab`/`gitk`
0.60. Darum entscheidet das Wort, und unscharf gilt erst ab **0.92**.

Ein beliebiger Teilstring war dabei zu wenig: der eigene Test fand `chat` im
Titel „NeoChat" und hätte das Fenster geschlossen — dasselbe hätte `mail` mit
„Gmail — Firefox" getan. Es gilt jetzt Wort oder **Wortanfang**; gesprochen
wird der Anfang eines Namens, nicht seine Mitte.

**Was nie still passiert:**

- **Browserfenster** tragen alle Tabs. Erst wird der echte Titel angesagt,
  dann muss über `_bestaetigt()` doppelt bestätigt werden.
- **Kein Treffer** heißt ehrlich: „Dazu ist kein eigenes Fenster offen.
  GitLab läuft vielleicht als Tab im Browser" — statt zu raten. Ein
  Hintergrund-Tab ist für KWin nicht sichtbar.
- **Mehrere Treffer** werden vorgelesen und nachgefragt, nicht gewürfelt.
- **COMTUX selbst, plasmashell und Terminals** fallen immer heraus.

Vor dem Schließen steht immer der echte Fenstertitel in der Ansage
(„Schließe: Solar — Dolphin").

Neu: `tests/test_fenster_dynamisch.py` — headless, mit gemocktem DBus. Kein
Mikrofon, kein Desktop, es wird nichts geschlossen.

---

## 11.10.2026, 13:20 — v3.9.32: Der Willkommensgruß wird jetzt gedruckt

Heikos Text stand im **Docstring von `kasten()`** — in der Dokumentation der
Funktion, nicht in ihrer Ausgabe. Belegt: das Wort „WINDOOF" kam in der
Startausgabe **null Mal** vor, gedruckt wurde weiter der kleine Kasten mit
`tuxhs.de`.

### Zwei Fassungen, und warum

Die lange braucht **93 Spalten**. Heikos Fenster hatte **80**. Dort würde sie
umgebrochen, der Rahmen zerreißt — und sieht genau so aus wie der Fehler, den
`kasten()` einen Commit vorher behoben hat.

`willkommen_zeigen()` misst darum die Terminalbreite:

```
200 Spalten  ->  breite Fassung   (93 Spalten, 13 Zeilen)
 80 Spalten  ->  schmale Fassung  (60 Spalten, 16 Zeilen)
 60 Spalten  ->  schmale Fassung
```

Ohne Terminal — als systemd-Dienst etwa — liefert `get_terminal_size()` den
Ersatzwert 80, also die schmale. Richtig so: in einem Protokoll ist eine
umgebrochene Zeichnung noch unleserlicher als auf dem Bildschirm.

Beide sind exakte Rechtecke, je **eine** Breite. Geprüft.

### `kasten()` kennt jetzt Stile

`einfach` (ein Strich je Seite) und `doppelt` (zwei Striche, an beiden Enden
dasselbe Eckenpaar). Der doppelte ist Heikos Stil für den Gruß — keine
Nachlässigkeit, sondern so gesetzt.

Die Zeilen tragen ihre Einrückung selbst. `kasten()` füllt nur rechts auf und
zentriert nichts: wo etwas steht, ist eine Gestaltungsfrage und gehört zum
Text, nicht in die Zeichenfunktion.

### Rechtschreibung

Der wichtigste Punkt: **„DSVGO Comform" war verdreht** — richtig ist
**DSGVO-konform**. Das steht als Zusage sichtbar im Banner, und gerade die
Datenschutz-Aussage ist bei COMTUX das Verkaufsargument; ein Dreher in einem
Rechtsbegriff liest sich wie Nachlässigkeit.

Dazu `Microphon` → Mikrofon, `Local` → lokal, `jeweileige` → jeweilige,
`oder uch` → oder auch, Großschreibung mitten im Satz.
`tests/test_kasten.py` prüft jeden dieser Dreher einzeln nach — damit sie
nicht beim nächsten Umbau zurückkommen.

### Nicht mitgewandert

`tuxhs.de` steht unverändert an acht weiteren Stellen, darunter im
**gesprochenen** Abschied („Besuche tux h s, Punkt D, E, fuer Updates").
`comtux.app` braucht dort eine eigene Lautschrift, sonst liest espeak es als
ein Wort. Das ist eine eigene Entscheidung und keine Nebenwirkung.

---

## 11.10.2026, 12:20 — v3.9.31: Der Kasten beim Start war kein Rechteck

Im Betrieb gemeldet, und genau so sah es aus:

```
┌─────────────────────────────────┐
│  COMTUX — Sprachassistent       │
│  Besuche tuxhs.de fuer Updates             │
└─────────────────────────────────┘
```

Die Rahmen waren von Hand gesetzt, mit abgezählten Leerzeichen.
Nachgemessen: die Zeile mit „Updates" war **46 Spalten** breit, der Rahmen
**35** — elf zu viel, und das an zwei Stellen gleich (Desktop und Headless).

Abgezählte Leerzeichen gehen genau so lange gut, bis jemand ein Wort ändert.

### Jetzt wird gerechnet

`kasten()` nimmt die Breite aus der längsten Zeile und füllt nach
**Bildschirmspalten**, nicht nach Zeichen. Nicht `len()`: ein Zeichen ist
nicht immer eine Spalte — ostasiatische Zeichen und viele Emoji belegen zwei,
kombinierende Akzente keine. Für „COMTUX — Sprachassistent" macht das keinen
Unterschied, für ein später eingefügtes Symbol schon — und dann stünde der
Rahmen wieder schief.

Alle drei Kästen gehen darüber: Desktop, Headless und die
Sprechtempo-Einrichtung. Letzterer stimmte zwar, war aber genauso von Hand
gesetzt.

`tests/test_kasten.py` fällt, sobald wieder jemand einen Rahmen von Hand in
eine `print`-Zeile setzt.

### Das Start-Banner

Dort stand `Kostengüstiger ab GdB 30 — contact@tuxhs.de`, samt Tippfehler. Die
Preisfrage gehört in die Lizenz, nicht in jede Startmeldung — und was an
dieser Stelle wirklich hilft, ist eine Adresse für Fehlermeldungen:

```
Melden  : Probleme und Bugs unter contact@tuxhs.de
```

Die Konditionen stehen unverändert in `README.md` und `LICENSE`.

---

## 11.10.2026, 12:05 — v3.9.30: Ein verhörtes „beenden" hat COMTUX abgeschaltet

Passiert, während der Musik-Modus gerade gebaut wurde. Das Protokoll zeigt den
Hergang lückenlos:

```
10:44:37  ✎ e- of either sane.    ← erfundener Text aus der Musik
10:45:03  ✎ of either same.
10:45:39  COMTUX wurde beendet. Besuche tuxhs.de fuer Updates.
10:45:39  ✎ beenden               ← und damit war es aus
```

`beenden` ist ein Alias von `__quit__`, und `__quit__` hatte ich im
Musik-Modus **freigegeben** — damit niemand in der Falle sitzt, während ein
Album läuft. Die Absicht war richtig, die Umsetzung zu weit.

Jetzt braucht `__quit__` im Musik-Modus einen Alias aus **mehreren Wörtern**:
`comtux beenden` und `programm beenden` gehen weiter durch, das einzelne
`beenden` oder `tschuess` nicht. Beides lässt sich haben — wer abschalten
will, sagt zwei Wörter; ein verhörtes Wort reicht nicht mehr.

Ohne Musik bleibt alles wie vorher.

---

## 11.10.2026, 11:50 — v3.9.29: Musik-Modus und die Erkennung umgestellt

### „Wenn Musik läuft, soll COMTUX sich zurückhalten"

So gemeldet. Das Mikrofon hört den Liedtext mit, Whisper transkribiert ihn,
und jeder Satz daraus läuft durch dieselbe Befehlserkennung wie ein
gesprochener Befehl. Ein Lied mit „Feuer" oder „Telefon" darin ist damit ein
Befehl in Wartestellung — bei einem Album eine Stunde lang.

Dagegen hilft **kein besserer Filter**: der Liedtext ist sprachlich
einwandfrei. Was hilft, ist die Lage zu kennen.

Spielt ein Player, führt COMTUX nur noch aus: `play`, `pause`, `stop`,
`next`, `previous`, `lauter`, `leiser`, `stumm`, `Lautstärke maximal` — dazu
`comtux beenden` und `hilfe`, damit niemand in der Falle sitzt, während ein
Album läuft.

Alles andere wird verworfen: **nicht** als Diktat abgelegt, **nicht** an das
LLM gegeben, **nicht** in die Zwischenablage. Liedtext still — eine Ansage je
Zeile wäre schlimmer als das Problem. Ein *echter* Befehl mit Ansage, aber
höchstens einmal pro Minute, sonst redet COMTUX über die Musik.

Abschaltbar über `musik_modus` in `config.json`.

### „vor" und „zurück" stehen nicht allein

Ausdrücklich gewünscht, und trotzdem nicht so gebaut. Die Alias-Suche
vergleicht mit `alias in text`, also als Teilstring: „vor" trifft in „davor",
„vorbei", „vormittag", „bevor"; „zurueck" in „zurückkommen". Genau diese Art
kurzer Alias hat am 10.10.2026 ungefragt Programme gestartet.

Stattdessen `titel vor`, `einen vor`, `song vor`, `spring vor`,
`titel zurueck`, `einen zurueck`, `nochmal von vorne` und weitere. Gesagt ist
es fast dasselbe, getroffen wird nur, was gemeint ist. Geprüft: „das war der
Termin **davor**" löst keinen Titelsprung aus.

### Zwei Fehler im eigenen Entwurf

**Das Gate nutzte die falsche Suche.** Im ersten Entwurf fragte es
`fuzzy_find_command()` — und die hielt „einen vor" für „zeichnen" (difflib,
82 % Ähnlichkeit) und damit für Inkscape. Ein gültiger Musikbefehl wäre
gesperrt worden. Die Befehlssuche aus `execute_command()` steht jetzt als
`befehl_finden()` da, und beide benutzen sie. Zwei Suchen für dieselbe Frage
laufen auseinander.

**Der Protokollname war ein Buchstabe.** `fuzzy_find_command()` gibt
`(cmd, alias)` zurück — `alias` ist eine Zeichenkette, keine Liste. Im Log
stand darum „'f' nicht ausgeführt" statt „firefox".

### Und einer in den Tests

`test_messenger.py` und `test_sozial_bruecke.py` schlugen plötzlich fehl,
aber nur bei *einzelnen* Wörtern und nur beim ersten Aufruf. Ursache:
`_playerctl` nutzt `subprocess.run()`, und `run()` ruft intern
`subprocess.Popen` — das in diesen Tests eine Attrappe ist. Der
playerctl-Aufruf landete damit **selbst** als erster Eintrag im Protokoll,
und `start()` gab `['playerctl', '-l']` zurück statt des Programmstarts.

Sichtbar nur beim ersten Aufruf je Zwischenspeicher-Fenster (2 s) — die Art
Fehler, die man sonst für Zufall hält. Der Musik-Modus ist in beiden Tests
jetzt ausgeschaltet, mit Begründung im Quelltext.

Nebenbei: `musik_laeuft()` fragt jetzt mit `playerctl -a status` **alle**
Player in einem Aufruf. Vorher `-l` plus ein `status` je Player — bei zwei
Playern drei Unterprozesse, und das bei *jeder* erkannten Äußerung.

### Die Erkennung umgestellt

| Schraube | vorher | jetzt |
|---|---|---|
| `whisper_model` | `base` | `small` |
| `audio_backend` | `auto` | `sox` |
| `sox_alsa_geraet` | `''` | `hw:3,0` |
| `sox_vad` | `false` | `true` |
| `sox_vad_stille_s` | `1.0` | `1.5` |
| `sox_vad_schwelle_prozent` | `1%` | `2%` |
| `confidence_min` | `-1.10` | `-0.90` |
| `beam_size` | `1` | `1` — unverändert |

SoX schneidet jetzt selbst: die Aufnahme beginnt erst bei echtem Schallpegel
und endet nach 1,5 s Stille. Rauschen erreicht Whisper damit gar nicht.

`beam_size` bleibt bei 1, obwohl „optimieren" gewünscht war: der Wert wurde in
V3.10.0 von 5 auf 1 **gesenkt**, gemessen 2,89 s → 2,49 s je Erkennung bei
gleicher Trefferzahl. Zurückdrehen kostet Zeit ohne belegten Gewinn.

**Preis von `hw:3,0`:** COMTUX belegt das Mikrofon exklusiv — Zoom oder OBS
können es nicht gleichzeitig nutzen. Der Weg über PipeWire wäre geteilt, aber
dessen Standardquelle ist hier ein *Monitor* der Ausgabe; aufgenommen würden
die Lautsprecher.

---

## 11.10.2026, 11:10 — v3.9.27: Der Kalender spricht

CalDAV — Nextcloud und alles andere, was das Protokoll spricht.

```
"was steht im kalender"              "welche termine habe ich heute"
"welche aufgaben stehen heute an"    "was steht heute an"
```

COMTUX liest die Termine des heutigen Tages **vollständig** vor, nach Uhrzeit
sortiert, mit Ort — und dazu die Aufgaben, die heute fällig sind.

### Vier Entscheidungen, die man kennen sollte

**Vollständig, nicht gekürzt.** Wer nach seinen Terminen fragt, will alle
hören. Ein „und drei weitere" wäre genau die Information, die fehlt.

**Überfällige Aufgaben zuletzt und ausdrücklich benannt.** Zwischen den
heutigen gehen sie sonst unter.

**Serientermine werden aufgelöst** (`search(..., expand=True)`). Ohne das
taucht ein wöchentlicher Termin nur mit seinem *ersten* Datum auf und fällt
für heute durch.

**Ganztägige Termine bekommen keine erfundene Uhrzeit.** Sie kommen als
`date` ohne Zeit; daraus „null Uhr null" zu machen wäre falsch — der Termin
hat keine Uhrzeit.

### Das Passwort gehört nicht in config.json

Gesucht wird in dieser Reihenfolge:

1. Umgebungsvariable `COMTUX_CALDAV_PASSWORT`
2. `~/.config/comtux/caldav-token` mit `chmod 600` ← **empfohlen**
3. `config.json` → `kalender.passwort`

`config.json` ist der **letzte** Weg, und das ist Absicht: die Datei liegt im
Projektordner, wird von beiden Oberflächen geschrieben und landet leicht in
einem Backup oder Repository. Ein Nextcloud-Token gehört dort nicht hinein.

Empfohlen ist ein **App-Token** (Nextcloud → Einstellungen → Sicherheit →
App-Passwort), nicht das Kontopasswort: ein Token lässt sich einzeln
widerrufen, ohne das Konto anzufassen.

Ist die Tokendatei auch für andere lesbar, wird sie **gelesen und darauf
hingewiesen** — nicht verweigert. Sonst funktioniert der Kalender nicht und
niemand erfährt, warum.

### Keine Zugangsdaten in der Sprachausgabe

Eine Serverantwort kann Adresse und Benutzernamen enthalten (`401
Unauthorized for https://… by heiko`). Die Sprachausgabe geht über
Lautsprecher in den Raum, also wird dort gesagt: „Der Kalenderserver ist
nicht erreichbar." Die Einzelheiten stehen im Protokoll.

`tests/test_kalender.py` prüft das ausdrücklich nach: Token, Benutzername,
Serveradresse und der HTTP-Code dürfen im gesprochenen Satz nicht vorkommen.

### Standardmäßig aus

`kalender.aktiv = false`. Ohne Zugangsdaten gibt es nichts abzurufen, und ein
Befehl, der immer scheitert, nervt mehr als er hilft. `PRIVACY.md` führt den
CalDAV-Server jetzt in der Liste der externen Kontakte — es ist der eigene
Server, aber es ist einer.

### Nebenbei: config.json ergänzt sich selbst

`load_or_create_config()` ergänzt fehlende Schlüssel **nicht** — es gibt die
Datei unverändert zurück. Ohne `ergaenze_kalender_in_config()` wüsste niemand,
wie der Kalender einzurichten ist. Dieselbe Bauart wie
`ergaenze_tuning_in_config()`, samt Doku-Zeilen in der Datei. Geprüft: 49 → 50
Schlüssel, nichts verloren.

Die Aliase sind bewusst lange Fragen. „kalender" allein stand zuerst da — und
das ist genau die Art kurzes Wort, das mitten in einem Diktat trifft.

---

## 11.10.2026, 10:45 — v3.9.26: WhatsApp blieb leer — ein Proxy ohne Adresse

Im Betrieb gemeldet:

```
net::ERR_NO_SUPPORTED_PROXIES
Failed to read localStorage property: Storage is disabled inside data URLs
```

Das sind **nicht zwei Fehler, sondern einer**. Nach dem gescheiterten Laden
zeigt Whatsie eine interne `data:`-Fehlerseite, und deren Skript greift auf
`localStorage` zu — in einer `data:`-URL ist der gesperrt. Die zweite Zeile
ist die Folge der ersten.

### Nicht die Umgebung war schuld

Nachgesehen und jeweils leer:

| Ort | Ergebnis |
|---|---|
| Sitzung (`env \| grep -i proxy`) | nichts |
| `/etc/environment`, `/etc/profile.d/*` | nichts |
| `systemctl --user show-environment` | nichts |
| `~/.config/kioslaverc` (KDE-Proxy) | Datei existiert nicht |
| Flatpak-Sandkasten selbst | nichts |

### Die Ursache steckt in Whatsie

`~/.var/app/com.ktechpit.whatsie/config/ktechpit/whatsie.conf`:

```ini
[proxy]
mode=2
type=1
```

Aus den Oberflächentexten im Programm selbst — „No proxy (direct)",
„following system configuration", „Manual" — ergibt sich `mode=2` =
**Manual**. `type=1` ist in Qt `QNetworkProxy::Socks5Proxy`.

Eingestellt ist also ein manueller SOCKS5-Proxy, und `proxy/host` sowie
`proxy/port` **fehlen in der Datei vollständig**. Daraus kann QtWebEngine
keinen brauchbaren Proxy bauen.

**Behoben wird das in Whatsie**, nicht in COMTUX: *Einstellungen → Network
proxy → „No proxy (direct)"*. Oder `mode=0` in die Datei schreiben, **während
Whatsie geschlossen ist** — es schreibt die Datei beim Beenden neu und wirft
eine Änderung sonst weg. COMTUX fasst sie darum nicht an, sondern liest nur.

### Was COMTUX dazu beiträgt

1. **Vorher nachsehen.** „Manueller Proxy ohne Host" ist eindeutig kaputt.
   COMTUX startet dann nicht in einen leeren Bildschirm, sondern sagt die
   Ursache und nimmt WhatsApp Web im Browser — ohnehin die stabilere
   Variante, weil die Anmeldung erhalten bleibt.
2. **Keine Proxy-Variablen in den Sandkasten.** Der Startbefehl trägt
   `--unset-env` für `http_proxy`, `https_proxy`, `all_proxy` und die
   Großschreibungen. Hier ist keine gesetzt, auf einem anderen Gerät kann es
   anders sein, und die Option kostet nichts.
3. **Nach dem Start nachsehen**, in einem eigenen Thread: fällt Whatsie
   innerhalb von sechs Sekunden um, kommt der Ersatzweg und eine Ansage. Im
   Erkennungs-Loop wäre das Warten eine Pause, in der COMTUX nicht zuhört.
4. **In jedem Fall sprechen.** Ein leeres Fenster ist für jemanden, der den
   Bildschirm nicht sieht, kein Hinweis.

`tests/test_messenger.py` klammert die Vorprüfung bewusst aus: es prüft, ob
der Sprachbefehl die richtige App trifft, und braucht dafür den Startweg
offen. Auf diesem Rechner würde es sonst auf den Ersatzweg laufen und etwas
anderes messen als gemeint.

---

## 11.10.2026, 10:20 — v3.9.25: „Spiele Musik ab" blieb stumm

Der Befehl lief durch den allgemeinen Zweig am Ende von
`execute_command()`: `subprocess.Popen(cmd, shell=True)`, ohne das Ergebnis
anzusehen. Zwei Fehler auf einmal — gesprochen wurde „Starte musik play"
(der Alias als Satz), und schlug es fehl, sagte COMTUX **gar nichts**.

### Warum nichts lief, obwohl ein Titel bereitlag

Auf diesem Rechner gemessen:

```
$ playerctl -l
chromium.instance2859
plasma-browser-integration

$ playerctl status
Stopped                       ← der ERSTE Player

$ playerctl -p plasma-browser-integration status
Paused
$ playerctl -p plasma-browser-integration metadata title
50 Cent - Position of Power (Acapella) 86 BPM
```

Ohne `-p` nimmt `playerctl` den ersten Eintrag der Liste. Der war eine leere
Browser-Instanz, während der zweite einen pausierten Titel hielt. „spiele
musik ab" tat deshalb nichts — und sagte auch nicht, warum.

### Der Player wird jetzt gewählt, nicht geraten

`musik_steuern()` nimmt den ersten Player, der Status `Playing` oder `Paused`
**und** einen Titel hat. Erst wenn keiner das erfüllt, den ersten der Liste —
dann gibt es nichts Besseres, und die Rückmeldung bleibt ehrlich.

Nach `play` wird nachgesehen, ob wirklich etwas läuft. Ein Rückgabecode 0
heißt nur, dass die DBus-Nachricht abgesetzt wurde.

### In jedem Fall eine Ansage

| Lage | Was COMTUX sagt |
|---|---|
| kein Player auf dem Bus | „Es läuft kein Abspielprogramm. Sag zum Beispiel vee ell cee …" |
| Player offen, nichts geladen | „⟨Player⟩ ist offen, aber es ist kein Titel geladen." |
| `play` ohne Wirkung | „⟨Player⟩ hat die Wiedergabe nicht gestartet. Status Stopped." |
| DBus antwortet nicht | „⟨Player⟩ antwortet nicht." |
| es läuft | „Musik läuft. 50 Cent - Position of Power …" |

„vee ell cee" buchstabiert, weil espeak `vlc` sonst als Wort liest.

Zeitgrenze drei Sekunden je `playerctl`-Aufruf: hängt ein Player auf dem
DBus, hängt sonst die Antwort und der Mensch wartet.

Pause, Stop und Weiter brauchen keinen Titel — sonst ließe sich eine laufende
Wiedergabe nicht anhalten, nur weil `playerctl` keinen Titel liefert.

`tests/test_musik.py` prüft alle Fälle, darunter ausdrücklich „in KEINEM Fall
bleibt COMTUX stumm" über alle fünf Musikbefehle. Dort läuft kein echtes
`playerctl`: ein `play` würde im Browser des Nutzers Ton starten.

---

## 11.10.2026, 10:05 — v3.9.24: Ein Diktatsatz startete Firefox

Im Befehlsverlauf belegt (`comtux.db`, 08:58:29). Gesprochen wurde:

> „das wurde aber spottlich bis in dieses jahres jetzt dann auch nur für
> app eine **webseite** zu entwickeln."

Firefox ging auf, `erfolg=1` steht in der Datenbank.

### Nicht das LLM war schuld

Gemma hat den Satz nie gesehen. Zugeschlagen hat ein Schlüsselwort-Vorcheck,
der **vor** dem Modell läuft:

```python
_KEYWORD_CMD = {"firefox": ["browser öffnen", "internet", "webseite", "surfen"]}
if any(kw in text_lc for kw in keywords):   # Teilstring über den ganzen Satz
    execute_fn(matched)
```

Nachgestellt trifft derselbe Vorcheck auch „ich entwickle gerade eine
webseite", „ich habe im internet nachgesehen" und „wir haben die konsole
gestern aufgeräumt". Die echten Imperative — „öffne firefox", „starte vlc" —
treffen ihn dagegen **gar nicht**: die fängt `execute_command()` vorher ab.
Der Vorcheck feuerte also strukturell nur auf Beschreibungen, und fast jedes
seiner Schlüsselwörter dupliziert ohnehin einen Alias aus `APP_REGISTRY`.

Der zweite Weg war der Prompt selbst. Dort stand als Beispiel:

```
"ich möchte musik hören" → {"intent":"command","command":"vlc"}
```

Eine Ich-Beschreibung, ausdrücklich als Befehl gelehrt.

### Die Regel

Ein Systembefehl löst nur aus, wenn der Satz mit einem **Steuerverb im
Imperativ** beginnt. `ist_steuerbefehl()` in `comtux_ollama.py`.

Eine Positivliste, keine Liste verbotener Wörter: „entwickle" ist selbst
imperativisch gebaut, und es gibt beliebig viele solche Verben. Aufzählen
lässt sich nur, was COMTUX wirklich steuern kann.

Dazu zwei Zusatzregeln, beide aus echten Sätzen:

* **Höchstens acht Wörter.** Sonst reicht ein „mach" am Satzanfang, um einen
  ganzen Absatz als Befehl durchzureichen.
* **Kein Personalpronomen direkt hinter dem Verb.** „mach ich gleich",
  „zeige ich dir später" — Deutsch stellt für Aussagen um, das Verb steht
  vorn wie im Imperativ, nur folgt ein Subjekt.

Geprüft wird der **gesprochene** Satz, nicht der Befehl, den das Modell
daraus gemacht hat. Genau darin lag die zweite Hälfte des Fehlers: aus einer
Beschreibung formuliert ein Modell einen saubereren Befehl („firefox") als
jeder Mensch — und an dem ist nicht mehr zu erkennen, dass niemand ihn
gegeben hat. Der Prompt ist zwar umgedreht, aber ein Prompt ist eine Bitte,
keine Garantie; die Schranke steht darum im Code.

Der Vorcheck sucht jetzt zusätzlich an Wortgrenzen. „music" traf vorher in
„musical" und „musiker", „internet" in „internetseite".

`tests/test_intent_imperativ.py` prüft es mit den echten Sätzen aus
`comtux.db` — und mit einem Modell-Ersatz, der **immer** „command firefox"
antwortet. Hält die Schranke dagegen, hält sie auch gegen ein Modell, das den
Prompt ignoriert.

### CPU-Temperatur im Fensterkopf

Rechts neben dem TUXPLAYER-Logo:

```
   ┌──────────┐
   │   CPU    │
   │  ● 59°C  │
   └──────────┘
```

Quelle ist sysfs (`coretemp`, Label „Core 0") — dieselbe Zahl, die
`tux_temp_monitor.sh` über `sensors` liest, aber ohne einen Unterprozess pro
Sekunde. `acpitz` bleibt außen vor: das ist die Gehäusetemperatur und liegt
regelmäßig 10 °C unter dem Kern, eine Anzeige daraus wäre beruhigend und
falsch.

Gelesen wird in einem eigenen Daemon-Thread mit `Event.wait(1.0)`. Ein
`open()` auf einem hängenden Sensor würde im Haupt-Thread die ganze
Oberfläche anhalten. Die Anzeige läuft über `gui_spaeter()`, denn Tkinter darf
nur aus dem Haupt-Thread angefasst werden — und gesetzt wird nur bei einer
**Änderung**, sonst läuft jede Sekunde ein `config()` durch die
Warteschlange, obwohl sich nichts geändert hat. Das ist das Flackern, das man
bei fortlaufend neu gesetzten Labels sieht.

Schwellen wie im Monitor: grün bis 80, gelb darüber, rot ab 92.
`tests/test_temperatur.py` prüft sie **gegen** `tux_temp_monitor.sh` — sonst
sagt das Fenster „grün", während die Benachrichtigung „KRITISCH" meldet.

Der Punkt wechselt zusätzlich das Zeichen (`●` `◐` `▲`), damit die Aussage
auch ohne Farbunterscheidung trägt. Ohne Sensor wird das Widget gar nicht
aufgebaut; fällt er später aus, steht `--°C` und nicht eine 0, die wie eine
Messung aussieht.

### Neu: `install.sh` — COMTUX installiert sich als Benutzer

Ohne root. Verzeichnisse nach XDG, eigenes venv, Starter in
`~/.local/bin/comtux`, Eintrag im Anwendungsmenü (stand bisher als offener
Punkt in der README).

**Genau ein Autostart-Weg**, die anderen werden dabei geräumt. Bei
`tux_temp_monitor` liefen am selben Tag zwei nebeneinander; bei COMTUX wäre
das schlimmer — zwei Instanzen an einem Mikrofon, und beide schreiben
dieselbe `config.json`.

Der Dienst hängt an `graphical-session.target`, nicht an `default.target`:
COMTUX baut ein Fenster und ein Tray-Symbol, ohne Display bricht es ab.
`StandardOutput=null`, weil COMTUX jeden erkannten Satz auf die
Standardausgabe schreibt — im Journal läge damit gesprochener Text, und
`PRIVACY.md` nennt dafür genau einen Ort. Nach der Installation wird **nicht**
gestartet: COMTUX spricht beim Start und belegt das Mikrofon.

Drei Fehler hat erst der Trockenlauf gezeigt:

1. Der vorhandene Starter `~/.local/bin/comtux` (ein Symlink vom 07.04. auf
   ein Skript, das das **Repository** startet) wäre überschrieben worden —
   der Befehl `comtux` hätte lautlos von „mein Arbeitsstand" auf „die
   Installation" gewechselt. Wird jetzt mit Zeitstempel beiseite gelegt.
2. `pgrep -f comtux_3_0.py` fand Geisterprozesse: jede Shell, in deren
   Kommandozeile der Name als Text vorkommt. Jetzt argumentweise über
   `/proc/PID/cmdline`.
3. Der Web-Monitor wurde mit `enable --now` gestartet. Eine Installation darf
   keinen Port aufmachen.

### Kleinigkeit

`_TIME_KW` führt jetzt „wie spaet" neben „wie spät". `normalize_text()` faltet
keine Umlaute, und fehlte die zweite Form, lief die Frage ins LLM und damit in
die CPU-Wartezeit von 70 bis 130 Sekunden, statt sofort beantwortet zu werden.

---

## 11.10.2026, 08:10 — v3.9.23: Sprechen darf einen Entwurf anlegen, keinen Beitrag

Sozial_Multitux lag seit dem 16.12.2025 pausiert — ein Gerüst, der Code im
Stash. Es ist jetzt wieder lauffähig, und COMTUX kann hineinsprechen:

```
"poste auf mastodon heute war ein guter tag im studio"
"entwurf fuer instagram neues bild vom aufbau"
"wie viele entwuerfe"          → nur die Zahl, nicht die Texte
"sozial multitux"              → öffnet die Anwendung
```

### Warum daraus kein Beitrag wird

Zwei Fehler aus den Tagen davor stehen hinter dieser Entscheidung. Am
10.10. startete ein einziges verhörtes Wort ungefragt Programme — gesagt
war „wie wird das Wetter morgen", gestartet wurde VLC. Und davor wanderte
jeder erkannte Satz von selbst in die Zwischenablage.

Beides ließ sich zurücknehmen: Fenster zu, Zwischenablage überschreiben.
Ein Beitrag im Internet nicht. Der ist in der Sekunde drin, in der er
abgeschickt wird, und Screenshots bleiben.

Deshalb endet der Sprachweg an einem **Entwurf**. Die Freigabe ist ein
eigener Weg in Sozial_Multitux, und `comtux_sozial.py` kennt deren Adresse
nicht — es ist also keine Prüfung, die man übersehen kann, sondern ein Weg,
der nicht existiert. `tests/test_sozial_bruecke.py` hält das fest: fällt der
Schutz, fällt zuerst dieser Test.

Zusätzlich verdrahtet `warteschlange.js` den Zustand `entwurf` fest. Eine
Nutzlast mit `"status": "freigegeben"` kommt trotzdem als Entwurf an —
geprüft, auch für den Dateiweg, der der schwächste Punkt ist: wer in den
Ordner schreiben kann, schreibt dort, was er will.

### Erkannt nur am Satzanfang

`_ist_befehlssatz()` erlaubt neben einem Alias **ein** unbekanntes Wort. Das
ist genau der Schutz vom 10.10. — und bei einem Befehl mit freiem Text
dahinter trägt er nicht, denn der Text besteht aus unbekannten Wörtern.

Also eine andere Regel: der Satz muss **mit** dem Auslöser anfangen. Mitten
im Diktat ist „poste auf mastodon" wirkungslos; es müssten drei Wörter in
Folge erfunden werden. Geprüft gegen die Sätze, die im Befehlsverlauf
(`comtux.db`) wirklich Schaden angerichtet haben.

Der Handler steht **vor** allen anderen in `execute_command()`. Sonst löst
der Inhalt des Beitrags die Befehle aus, die darin vorkommen: „poste auf
mastodon alle fenster schliessen nach dem konzert" hätte alle Programme
geschlossen.

### Zwei Wege zum Backend

| Lage | Weg |
|---|---|
| COMTUX nativ | HTTP auf `127.0.0.1:3000` |
| COMTUX im Container (`HEADLESS_MODE`) | JSON-Datei im gemeinsamen Ordner |

Im Container wird HTTP **nicht erst versucht**: `127.0.0.1` ist dort der
Container selbst, und der Mensch wartet drei Sekunden auf nichts. Der
Dateiweg ist dieselbe Bauart wie `comtux_relay.sh`, nur in der anderen
Richtung — erst in eine Nebendatei, dann umbenennen, damit ein Absturz
mitten im Schreiben keinen halben Entwurf hinterlässt.

### Kleinigkeiten, die auffielen

* Zu kurzer Inhalt (unter drei Wörtern) wird **abgelehnt statt angelegt**.
  Ein Bruchstück als Entwurf heißt, dass jemand es später liest und nicht
  mehr weiß, was gemeint war.
* Das Backend lauschte an `0.0.0.0` — `app.listen(PORT)` ohne Adresse. Jeder
  im WLAN hätte diktierte Texte lesen können. Jetzt `127.0.0.1`, dieselbe
  Regel wie beim Web-Monitor, und `tests/test_sozial_bruecke.py` prüft es
  nach.
* COMTUX sagt ausdrücklich „Veröffentlicht ist noch nichts". Wer den Rechner
  blind bedient, muss das hören können — „gespeichert" allein ließe offen,
  ob der Beitrag schon draußen ist.
* Die Oberfläche von Sozial_Multitux hatte `#666` auf Weiß. Jetzt die
  COMTUX-Palette (`#e8e8e8` auf `#1a1a1a`, Akzent `#00ffcc`), mindestens
  11 pt.

**Noch nicht da:** veröffentlichen. Es gibt keinen Zugang zu einer einzigen
Plattform. „Freigegeben" heißt heute: gelesen und gewollt.

**Neu:** `comtux_sozial.py`, `tests/test_sozial_bruecke.py`,
im Nachbarprojekt `backend/warteschlange.js`, `backend/comtux_bruecke.js`,
`sozial-multitux.sh` und `tests/warteschlange.test.js`.

---

## 10.10.2026, 22:36 — v3.9.22: Das Wetter kam aus den Niederlanden

Im Betrieb gemeldet: „mein wetterdienst ist irgendwie kaputt". COMTUX
antwortete auf Wetterfragen mit Werten zu **„Stuttgart-Echt."** — und
das ist kein Ortsname. KDE speichert je nach Anbieter nicht den Ort,
sondern die Kennung einer Messstation:

```ini
[…][Configuration][WeatherStation]
placeDisplayName=Stuttgart-Echt.
placeInfo=Stuttgart-Echt.|10738
provider=dwd
```

Das ist die DWD-Station Stuttgart-**Echterdingen** (Flughafen, 10738),
abgekürzt mit Punkt. `kde_wetterort()` splittete nur am Komma — und weil
hier keines steht, ging die Kennung unverändert an wttr.in. Nachgemessen
am 10.10.2026:

| gefragt | wttr.in erkennt | Entfernung |
|---|---|---|
| `Stuttgart-Echt.` | **Gebroek / Limburg / Niederlande** (51.095, 5.873) | ~450 km |
| `Stuttgart` | Stuttgart / Baden-Württemberg / Deutschland (48.767, 9.183) | — |

COMTUX sagte also das Wetter eines fremden Landes an, und **nirgends
stand ein Fehler**: wttr.in liefert für jede Eingabe brav Werte. Genau
das macht den Fehler gefährlich — für jemanden, der den Rechner blind
bedient, klingt eine falsche Antwort wie eine richtige.

Zwei Dinge geändert:

* `_ort_saeubern()` macht aus einer Stationskennung einen Ortsnamen.
  Ein abgekürzter Zusatz endet auf einem Punkt, davor steht der Ort:
  `Stuttgart-Echt.` → `Stuttgart`, `Muenchen-Stadt.` → `Muenchen`. Ein
  Bindestrich **ohne** Punkt ist ein echter Stadtteil und bleibt stehen
  (`Berlin-Tempelhof`). Greift die Säuberung, steht das im Log, samt
  Hinweis auf die genauere Einstellung.
* `wetter.ort` in `config.json` steht jetzt ausdrücklich auf
  **`Kirchentellinsfurt`** (72138) — dem tatsächlichen Ort, der ohnehin
  ein dritter war. Dieser Eintrag hat Vorrang und wird nicht geraten.

```
heute  : Kirchentellinsfurt: 🌦️  +6°C
morgen : Morgen in Kirchentellinsfurt: Örtlich Regen, 4 bis 14 Grad,
         Regenwahrscheinlichkeit 12 Prozent.
```

**Nicht die Ursache war IPv6.** Geprüft: wttr.in hat gar keinen
AAAA-Record (`getent ahostsv6` liefert nur die IPv4-mapped Adresse
`::ffff:5.9.243.187`), ist also IPv4-only — und über IPv4 antwortet es
in 97 ms mit HTTP 200. Ein Neustart von `plasmashell` hätte am falschen
Ortsnamen nichts geändert. Das Fragezeichen im KDE-**Widget** ist ein
davon getrenntes Thema: dort holt die Plasma-Dataengine die Werte selbst
beim DWD, COMTUX ist daran unbeteiligt.

Neuer Test: `tests/test_wetterort.py`.

---

## 10.10.2026, 22:22 — v3.9.21: Ein verhörtes Wort startete Programme

Im Betrieb gemeldet: ein VLC-Icon in der Kontrollleiste, das niemand
angefordert hatte. Die Ursache stand im Befehlsverlauf (`comtux.db`):

| # | Zeit | was Whisper verstand | Folge |
|---|---|---|---|
| 163 | 22:01:56 | `vlc smetter mochen how's the weather tomorrow?` | **VLC gestartet** |
| 160 | 21:52:46 | `trykke af play` | **Musik gestartet** |
| 159 | 21:52:31 | `speederotstoolad app of freetube` | **FreeTube gestartet** |
| 156 | 21:09:38 | `… das fenster für die zwischenablage kommt immer wieder dazwischen und wird nicht writer geführt.` | **Writer gestartet** |

Gesagt war jeweils etwas völlig anderes — bei Nr. 163 „wie wird das
Wetter morgen". Die Befehlssuche fragte nur, ob der Alias **irgendwo**
im Text steht:

```python
if alias in t and len(alias) > beste_laenge:
```

Ein einziges verhörtes Wort genügte damit, um ungefragt ein Programm zu
starten. Für jemanden, der den Rechner blind bedient, ist ein Fenster,
das aus dem Nichts aufgeht, nicht nur störend — er merkt es womöglich
gar nicht.

Jetzt muss das, was neben dem Alias steht, nach Befehl klingen
(`_ist_befehlssatz()`): erlaubt sind Beiwörter wie „starte", „öffne",
„bitte", „den" und Füllwörter, dazu **ein** unbekanntes Wort — damit ein
leicht verhörtes „starte" den Befehl nicht gleich zu Fall bringt. Mehr
Fremdes heißt: Diktat, kein Befehl.

| Eingabe | vorher | jetzt |
|---|---|---|
| `vlc` · `starte vlc` · `oeffne bitte mal den vlc player` | Befehl | **Befehl** |
| `stade vlc` (verhörtes „starte") | Befehl | **Befehl** (ein Wort Toleranz) |
| `vlc smetter mochen how's the weather tomorrow?` | Befehl | Diktat |
| `trykke af play` · `trykke af vlc` | Befehl | Diktat |
| `wie wird das wetter morgen` | Befehl | **Befehl** |
| `… die zwischenablage kommt immer wieder dazwischen …` | Befehl | Diktat |

Dasselbe gilt für die unscharfe Suche — die ist noch anfälliger, weil
sie schon bei 75 % Ähnlichkeit eines einzelnen Wortes trifft — und für
die eigenen Handler: `__zwischenablage__` und `__alle_schliessen__`
prüften vorher auch nur auf Vorkommen.

**Nicht COMTUX:** `xembedsniproxy` gehört zu `plasma-workspace` und wird
über `/etc/xdg/autostart/` mit der Plasma-Sitzung gestartet. Es
übersetzt alte X11-Tray-Icons in die moderne Leiste — es zeigt das
VLC-Icon also an, startet VLC aber nicht. Auch `musik play` ist
unbeteiligt: es führt `playerctl play` aus, steuert damit einen
laufenden Player über MPRIS und öffnet selbst nichts.

---

## 10.10.2026, 22:02 — v3.9.20: COMTUX fasst nichts mehr von selbst an

### Der Anfang der Sprachausgabe fehlte weiterhin

Der Puffer lag korrekt in der Datei — nachgemessen: 1200 ms, RMS 0 über
die ganze Strecke, Sprache erst danach. Und der Anfang fehlte trotzdem.
Die Erklärung stand in `pactl list short sinks`:

```
alsa_output.usb-PreSonus_Studio_1824c_...pro-output-0   SUSPENDED
```

**Jeder** Ausgabeknoten stand auf `SUSPENDED`. PipeWire weckt ein
suspendiertes Gerät an einem Knoten, der nur Nullen schreibt, nicht
zuverlässig auf — es liegt kein Signal an, auf das der DAC anspringen
könnte. Digitale Stille ist für die Hardware eben nicht dasselbe wie
Stille.

Vor- und Nachlauf tragen deshalb jetzt einen **Weckton**: ein Rechteck
von ±2 LSB.

| | gemessen |
|---|---|
| Puffer mit Weckton | RMS 2,00 = **−84,3 dBFS** |
| Sprache | RMS 7518 = **−12,8 dBFS** |
| Abstand | **71,5 dB** — unhörbar, auch über Kopfhörer |
| Gleichanteil | **0,000** (Min −2, Max +2) — kein Knacken |

Dazu lief der **espeak-Rückfall** völlig ohne Puffer direkt auf die
Karte. Ausgerechnet aus diesem Zweig kommt die Begrüßung, sobald Piper
streikt — der Satz, bei dem das Fehlen zuerst auffiel. espeak schreibt
jetzt mit `-w` in eine WAV und bekommt denselben Puffer.

Für COMTUX ist das keine Kleinigkeit: blinde Nutzer bedienen den
Rechner allein über diese Ausgabe. Da darf kein Wort fehlen — und ein
Nebengeräusch wäre genauso wenig hinnehmbar, daher die 71 dB Abstand.

### Kein ungefragtes Einfügen mehr — in keiner Form

Zwei Anläufe, zwei zerstörte Arbeitsabläufe:

| Version | was passierte | Folge |
|---|---|---|
| bis 3.9.18 | jeder Satz ging über `wl-copy` | Klipper sprang nach vorne, Fokus weg |
| 3.9.19 | stattdessen Tippen ins Fokus-Fenster | COMTUX schrieb ungefragt in fremde Editoren |
| beide | Einfügen-Dialog mit `-topmost` | legte sich über das Arbeitsfenster |

Beides war dieselbe Fehlannahme: dass COMTUX wissen kann, wohin ein
Satz gehört. Kann es nicht. Jetzt entscheidet der Mensch:

* **Standard `nur_anzeigen`** — der Text steht im COMTUX-Fenster und im
  Verlauf. Sonst nichts. Kein fremdes Fenster, keine Zwischenablage,
  kein Dialog.
* **Zwischenablage nur auf das gesprochene Wort hin** —
  „zwischenablage kopieren", „text kopieren", „kopiere das",
  „in die zwischenablage". Kopiert wird der zuletzt erkannte Satz.
  Dass danach der Klipper nach vorne kommt, ist dann gewollt.
* **`diktat_ziel: "tippen"`** bleibt als ausdrückliches Opt-in für wen
  das will.

Konkret entfernt: `ask_insert_text` in beiden GUI-Klassen,
`EDITOR_PROCESSES`, `get_open_editor()` und der Clipboard-Umweg in
`safe_type()`. Im ganzen Programm gibt es jetzt **genau einen** Aufruf
von `in_zwischenablage()` — den im Befehl.

### Das Hauptfenster klebte über allem

`master.attributes("-topmost", True)` stand fest im Code: COMTUX lag
permanent über dem Fenster, in dem gerade gearbeitet wurde. Jetzt hängt
das an `fenster_immer_oben` und ist standardmäßig **aus**.

---

## 10.10.2026, 21:34 — v3.9.19: Ton, Diktat, Aufnahme und Geister

Vier Dinge, die im Betrieb gestört haben. Jeder Punkt hier ist gemessen,
nicht vermutet.

### Sprachausgabe wurde am Anfang *und* am Ende abgeschnitten

Der Vorlauf aus Stille stand schon auf 1200 ms, und der Anfang fehlte
weiter — die Theorie „die USB-Karte braucht Anlaufzeit" trug also nicht
mehr allein. Die Messung zeigte etwas anderes:

| | gemessen am 10.10.2026 |
|---|---|
| Piper, `de_DE-thorsten-high` | Real-Time-Factor **0,38** |
| 219 Zeichen Text | **11,9 s Audio**, 5,1 s Synthese |
| Zeitgrenze für `aplay` | fest **20 s** |
| Zeitgrenze für Piper | fest **20 s** |

Eine Ollama-Antwort von rund 350 Zeichen ergibt also über 20 s Audio —
`aplay` wurde mitten im Satz gekillt. Bei noch längerem Text starb schon
Piper und schrieb eine WAV, die mitten im Wort endet.

* Die Zeitgrenzen richten sich jetzt nach der Länge: für den Player
  WAV-Dauer + 15 s, für Piper 0,06 s je Zeichen + 10 s, für espeak
  0,12 s je Zeichen + 10 s. Nie unter 20 s.
* Zusätzlich liegt jetzt Stille **hinter** der Ausgabe
  (`tts_nachlauf_ms`, Standard 300 ms). `aplay` schließt den Stream,
  sobald das letzte Sample übergeben ist, und die Karte verwirft, was
  noch in ihrem Puffer liegt — abgeschnitten wird so nur noch Stille.
* Die Protokollzeile stellt Soll gegen Ist:
  `[Ton: aplay, 13.7s von 13.7s]`. Weicht es ab, steht
  *„(zu kurz – Ende fehlt)"* daneben. Ohne diesen Vergleich ließ sich
  „ich höre das Ende nicht" nicht von „es wurde nichts mehr abgespielt"
  unterscheiden.

### Das Klipper-Fenster kam nach jedem Diktat dazwischen

Jeder erkannte Satz, der kein Befehl war, ging über `wl-copy` in die
Zwischenablage. Jedes Zwischenablage-Ereignis holt den Klipper von
Plasma nach vorne, der Fokus lag danach dort statt im Editor — und der
Text musste trotzdem noch von Hand eingefügt werden.

Jetzt wird direkt getippt (`diktat_ziel: "tippen"`). Dabei kam heraus,
dass `wtype` auf KDE **nicht** funktioniert: KWin gibt
`zwp_virtual_keyboard_v1` nicht an beliebige Programme frei
(*„Compositor does not support the virtual keyboard protocol"*). COMTUX
fragt deshalb einmal mit leerem Text, ob der Weg offen ist, und nimmt
sonst `ydotool` (über `/dev/uinput`, unterhalb des Compositors). Ist
auch das nicht da, bleibt die Zwischenablage als letzte Ebene — mit
Klipper-Fenster, aber ein verlorener Satz wäre schlimmer.

Einmalig einzuschalten:

```bash
systemctl --user enable --now ydotool.service
```

Nebenbei behoben: `safe_type()` und `safe_key()` riefen im X11-Zweig
**sich selbst** auf, liefen also in eine Endlosrekursion. Auf X11 war
beides unbenutzbar.

### SoX (`rec`) als dritter Aufnahmeweg

SoX war bisher nur zum *Messen* angebunden. Jetzt nimmt es auch auf:
`audio_backend: "sox"` liest die Rohdaten direkt aus der Pipe
(`-t raw -r 16000 -c 1 -b 16 -e signed-integer`), ohne Umweg über die
Platte. SoX rechnet dabei selbst auf 16 kHz Mono um — der richtige Weg
für Interfaces, die kein 16 Bit können und bei denen PortAudio
aussteigt.

Mit `sox_vad: true` erkennt SoX über seinen `silence`-Effekt selbst,
wann gesprochen wurde, und bricht nach der Stille ab. Rauschen erreicht
Whisper dann gar nicht.

### Ghost-Eingaben: `ffff`, `waaaaah`, `we got a big call on`

Der Filter erkannte bisher nur wiederholte **Wörter**
(`sollte. sollte. sollte.`). Alles andere ging durch, nachgeprüft am
10.10.2026:

| Eingabe | vorher | jetzt |
|---|---|---|
| `ffff`, `ffffffffff` | durch | verworfen |
| `waaaaah`, `mhhhh`, `ähhhh` | durch | verworfen |
| `thank you`, `you`, `amara.org` | durch | verworfen |
| `we got a big call on` | durch | verworfen |
| `schifffahrt` (drei f, echtes Wort) | durch | **durch** |
| `mach den browser auf` | durch | **durch** |

Dazu drei Muster: dasselbe Zeichen vier Mal in Folge (im Deutschen gibt
es das nicht — „Schifffahrt" hat drei f, und das ist das Äußerste), eine
Liste bekannter Untertitel-Rückstände aus Whispers Trainingsdaten, und
der Anteil eindeutig englischer Wörter (ab drei Wörtern, ab zwei
Dritteln). Die Wortliste enthält bewusst nichts, was auch deutsch ist
(`in`, `an`, `was`, `will`, `hat`, `die`, `der`, `man`, `so`, `ist`) —
sonst träfe der Filter echte Befehle. Und wie beim Konfidenz-Filter
gilt: zeigt der Text klar auf einen bekannten Befehl, bleibt er stehen.

---

## 07.10.2026 — Desktop-GUI nach TUXPLAYER-Standard

Vorbild: **TUXPLAYER STUDIO-MASTER**, für den Einstellungen-Tab zusätzlich
der Settings-Dialog von **DaVinci Resolve**.

### Alle Farben und Größen an einer Stelle

Vorher stand jede Farbe als Zahl direkt am Widget — über 120 Stellen. So
ist mehrfach Grau auf Grau durchgerutscht (`#888888` auf `#0a0a0a`,
Hinweistexte in 8pt), ohne dass es beim Schreiben auffiel. Jetzt gibt es
`TUX_*` für Farben und `F_*` für Schriftgrößen, mit zwei Regeln im Code:
**nichts unter 11pt, kein Grau auf Grau.**

| | vorher | jetzt |
|---|---|---|
| Grundschrift | `#888888` / `#cccccc` | `#e8e8e8` |
| Hinweistexte | 8–9pt in `#4a7a4a` | 11pt in `#e8e8e8` |
| Felder | `#0d0d0d` | `#1a1a1a` |
| Uhr | `#2a2a2a` auf `#0a0a0a` — unsichtbar | `#c8c8c8` |
| Akzente | blau `#4a9eff` gemischt | Cyan `#00ffcc`, Grün `#00ff00`, Orange `#ff9900` |

### Einstellungen-Tab

Jede Sektion hat jetzt eine farbige Trennlinie, eine abgesetzte Kopfzeile
mit farbiger Überschrift und darunter den erklärenden Text in voller
Lesegröße. Jede Auswahlmöglichkeit ist eine eigene Karte; die gewählte
Karte wird **komplett eingefärbt**. Ein Punkt von wenigen Pixeln ist auf
schwarzem Grund schlecht zu treffen und noch schlechter zu erkennen — eine
ganze Fläche sieht man aus zwei Metern. Ein Klick irgendwo auf die Karte
wählt die Option.

### Fenster

Logo und Versionszeile mittig, darunter eine Cyan-Trennlinie. Tabs flach
und alle gleich groß; der aktive Tab ist eine volle Cyan-Fläche mit
schwarzer Schrift. Schaltflächen farbig über die volle Breite. Die
Fenstergröße richtet sich nach dem Bildschirm, statt fest eingetragen zu
sein — auf einem 1080er Schirm war die Fußzeile sonst aus dem Bild
geschoben.

### Die Adresse wird nicht mehr auseinandergeschrieben

Im Fenster stand „tux h s punkt de". Diese Schreibweise ist für Piper
gedacht, damit die Sprachausgabe die Adresse vorliest statt sie zu
verschlucken — im Fenster hat sie nichts zu suchen. Sie steht jetzt nur
noch in `speak()`. Dabei fiel auf: auch `LOGO_URL_MAIN` zeigte auf
`https://tux h s punkt de/...` und konnte nie laden; das Logo kam
ausschließlich aus dem Zwischenspeicher.

### „hey comtux" löste den Einfügen-Dialog aus

Nach dem Weckwort blieb der Rest „hey, !" stehen: das Weckwort wurde
entfernt, das Füllwort nicht. COMTUX hielt das für einen Befehl, fand
keinen, legte es in die Zwischenablage und fragte „Text in geany
einfügen?". Füllwörter allein („hey", „okay", „also", „ähm") gelten jetzt
nicht mehr als Eingabe.

### Web-UI-Suche beim Beenden war zu grob

Der Fix von heute Nacht benutzte `pkill -f comtux_webui.py`. Das
vergleicht gegen die **ganze Kommandozeile** und trifft jeden Prozess, in
dem der Dateiname nur vorkommt — einen Editor mit der Datei im Fenster,
ein `grep`, eine Shell. Beim Testen hat es die aufrufende Shell
miterschlagen. Jetzt wird `/proc` gelesen und geprüft, ob das
Startprogramm ein Python ist und das ausgeführte Skript wirklich
`comtux_webui.py` heißt.

---

## 07.10.2026 — Nachtschicht: fünf Fehler, die im Weg standen

### 1. Fenster schließen beendete nicht alles — Neustart war blockiert

**Was war kaputt:** Nach dem Klick auf das X lief COMTUX weiter: die Web-UI
`comtux_webui.py` und die Docker-Container `comtux_headless` und
`comtux_webui` blieben stehen. Ein neuer Start wurde abgewiesen mit
„Es läuft bereits eine COMTUX-Instanz". Erst `comtux-stop` von Hand machte
den Weg frei.

**Warum:** Die Instanz-Prüfung (eingeführt, damit Desktop und Docker sich
nicht um dasselbe Mikrofon streiten) erkennt eine fremde Instanz daran, dass
deren Status-Datei frisch geschrieben wurde. Der Container schrieb sie
munter weiter — also war aus Sicht der Prüfung noch jemand da. Und selbst
nach `docker stop` behielt die Datei ihren frischen Zeitstempel und
blockierte weitere 90 Sekunden.

**Was jetzt anders ist:** Das Beenden läuft über eine einzige Funktion
`beende_komplett()`, die alle vier Wege benutzen (X-Button, Tray-Menü,
Sprachbefehl „beenden", Strg+C):

1. Der Abschied geht an Konsole, Stimme und Web-UI.
2. Parallel dazu — nicht hintereinander, das Beenden soll nicht länger
   dauern als der gesprochene Satz — werden die beiden COMTUX-Container
   gestoppt und eine Web-UI auf dem Rechner beendet.
3. Alle Status-Dateien werden als „beendet" gekennzeichnet, damit die
   Instanz-Prüfung sie nicht mehr für eine lebende Instanz hält.
4. Der Prozess endet mit `os._exit()`. Ein hängender Mikrofon-Stream hat
   COMTUX gelegentlich beim Aufräumen festgehalten, der Lock auf
   `/tmp/comtux.lock` blieb belegt — genau das darf nicht passieren.
5. Notbremse: Dauert das Ganze länger als 25 Sekunden, bricht COMTUX hart
   ab. Das Beenden darf nie davon abhängen, dass Piper, aplay oder Docker
   antworten.

Zusätzlich prüft die Instanz-Erkennung jetzt nach, ob der Container
überhaupt noch läuft. Eine Status-Datei ohne laufenden Container ist kein
Beweis für eine zweite Instanz.

**Gemessen:** X-Button → Prozess weg, Exit-Code 0, Container gestoppt.
Kein Hängen, kein `comtux-stop`.

### 2. Einstellungen verlangten einen Neustart

**Was war kaputt:** Mikrofon, Sprache, Sprechtempo und Whisper-Modell wurden
nur beim Start gelesen. Wer in den Einstellungen das Mikrofon wechselte, las
„Neustart nötig".

**Warum:** Der Erkennungs-Loop zog diese Werte einmalig in lokale Variablen
und hielt den Audio-Stream dauerhaft offen (bewusst, sonst zuckt PipeWire
viermal pro Sekunde). Nachgelesen wurde im Betrieb nur der Hotword-Schalter.

**Was jetzt anders ist:** Jede Änderung — aus dem Settings-Tab oder aus der
Web-UI — setzt ein Ereignis. Der Loop prüft es bei jedem Frame und stellt um:

* **Mikrofon:** Der Stream wird geschlossen und mit dem neuen Gerät neu
  aufgebaut. Ein Gerät, das sich nicht öffnen lässt (abgezogenes
  USB-Mikrofon), fällt auf die Automatik zurück statt COMTUX stumm zu
  schalten.
* **Sprechtempo:** Das Profil-Band wird neu gezogen.
* **Sprache:** Greift bei der nächsten Erkennung.
* **Whisper-Modell:** Wird im Hintergrund nachgeladen, mit Status-Hinweis.
  Schlägt das Laden fehl, bleibt das alte Modell aktiv.

Eine laufende Aufnahme wird für die Umstellung verworfen, damit ein
Mikrofon-Wechsel nicht bis zum Ende der Aufnahme warten muss. Die Umstellung
dauert damit höchstens einen Frame — 0,25 Sekunden. Die Hinweise „Neustart
nötig" sind aus der Desktop-GUI und aus der Web-UI verschwunden; dort steht
jetzt „wirkt sofort".

### 3. COMTUX stand nach jedem diktierten Satz still

**Was war kaputt:** Nach einer Spracheingabe, die kein Befehl war, reagierte
COMTUX minutenlang nicht mehr. Gemessen am 07.10.2026 um 02:31 Uhr:
46 Sekunden zwischen „öffne, whatsapp?" erkannt und „In Zwischenablage".

**Warum:** `wl-copy` gabelt sich ab und lässt einen Prozess im Hintergrund
stehen, der die Zwischenablage hält — bis jemand anders etwas hineinkopiert.
Dieses abgespaltene Kind erbt die Pipes von `capture_output=True`, und
`subprocess.run` wartet, bis die Pipes schließen. COMTUX wartete also darauf,
dass irgendein anderes Programm die Zwischenablage übernimmt. Das traf jeden
diktierten Satz, der kein Befehl war — also den Normalfall beim Diktieren.

**Was jetzt anders ist:** `stdout` und `stderr` gehen nach `/dev/null` statt
in Pipes, dazu eine Zeitgrenze von 5 Sekunden. Gemessen: 12 Sekunden Blockade
(abgebrochen) vorher, 0,0 Sekunden jetzt. Der Aufruf von `xdotool` im
Befehlspfad hat aus demselben Grund jetzt auch eine Zeitgrenze.

### 4. Schwarze Schrift auf grauem Hintergrund

**Was war kaputt:** Die Mikrofon-Auswahl im Einstellungen-Tab und die
Scrollbalken waren hellgrau mit schwarzer Schrift — mitten in einer schwarzen
Oberfläche.

**Warum:** ttk bringt mit dem Thema „clam" eigene Farben mit: `#dcdad5` mit
schwarzer Schrift. Wer ein ttk-Widget benutzt, ohne ihm ausdrücklich Farben
zu geben, bekommt diese. Bei `ttk.Combobox` und den Scrollbalken war genau
das passiert. Nachgemessen über die tatsächlichen Widget-Farben im laufenden
Fenster, nicht nach Augenmaß.

**Was jetzt anders ist:** Combobox und Scrollbalken sind ausdrücklich dunkel
(`#1a1a1a`, Schrift `#ffffff`). Auch die aufklappende Liste der Combobox —
die ist eine Tk-Listbox und hört nicht auf den ttk-Stil, sondern nur auf die
Options-Datenbank; ohne das klappt sie weiß mit schwarzer Schrift aus einem
schwarzen Fenster heraus.

### 5. Tabs wurden beim Anklicken kleiner und grün

**Was war kaputt:** Ein Klick auf einen Tab machte ihn kleiner und die
Schrift grün. Die ganze Leiste wanderte dabei.

**Warum:** Das ttk-Thema „clam" gibt dem gewählten Tab eine eigene
`expand`-Vorgabe — er wird gestaucht. Dazu kam die eigene Zuordnung
`foreground=grün` für den Zustand „selected".

**Was jetzt anders ist:** Schriftgröße, Polsterung und `expand` stehen für
jeden Zustand ausdrücklich gleich. Die Schrift ist hell (`#e8e8e8`, aktiv
`#ffffff`) — auch besser lesbar als das alte Grau `#666666`. Der aktive Tab
unterscheidet sich nur noch durch den Hintergrund (`#1f3b5c`).

---

## 06.10.2026 — Großer Aufräum- und Ausbautag

### 1. Der Web-Monitor brach beim Neuladen ab

**Was war kaputt:** Die Seite auf `localhost:7080` verlor die Verbindung,
sobald man sie neu lud. Und schlimmer: Log-Zeilen gingen dabei verloren.

**Warum:** Zwei Gründe. Erstens hat der Browser-Code bei jedem Fehler die
Verbindung selbst gekappt und 3 Sekunden gewartet — dabei wirft er genau die
Information weg, mit der der Browser dem Server sagen könnte „ich war bis
Zeile 152 da". Zweitens kannte der Server gar keine Zeilennummern. Er konnte
nach einem Abriss nur den aktuellen Stand schicken, also die letzten 60
Zeilen. Alles, was in der Lücke dazwischen lag, war weg.

**Gemessen vorher:** 116 von 200 Log-Zeilen verloren bei 3 Sekunden Abriss.

**Was jetzt anders ist:** Der Server führt ein Journal mit fortlaufenden
Nummern und hält 2000 statt 60 Zeilen vor. Meldet sich ein Browser zurück,
sagt er seine letzte Nummer und bekommt exakt das Versäumte nachgeliefert.

**Gemessen nachher:** 0 von 250 Zeilen verloren.

### 2. Home Assistant ist raus

Rund 420 Zeilen aus `comtux_3_0.py` entfernt, dazu vier ganze Dateien
(`homeassistant.py`, `ha_sprachparser.py`, `ha_setup_gui.py`,
`entity_mapper.py`). Die Datei ist von 2484 auf 2077 Zeilen geschrumpft.

**Wichtig:** Die Befehlshistorie hing vorher *am* Home-Assistant-Zweig und
wäre mit untergegangen. Sie läuft jetzt eigenständig und protokolliert jeden
erkannten Befehl. Die Datenbank `comtux.db` räumt sich beim nächsten Start
selbst auf — die alten HA-Tabellen fliegen raus, der Verlauf bleibt.

### 3. Spracherkennung — für alle, nicht nur für langsame

Das war der wichtigste Punkt des Tages, und ich lag zweimal daneben, bevor
es stimmte.

**Erster Versuch:** Ich habe die Wartezeit einfach auf 2,5 Sekunden gesetzt,
damit langsame Sprecher nicht abgeschnitten werden. Das bremst aber jeden
aus, der normal spricht.

**Zweiter Versuch:** COMTUX sollte die Pausen selbst messen und sich
anpassen. Klingt gut, funktioniert aber nicht — man kann keine Pause messen,
die länger ist als die eigene Abbruchzeit. Der Rechner hört vorher auf. Die
Simulation hat gezeigt: langsame Sprecher wären weiter abgeschnitten worden.

**Was jetzt drin ist — beides zusammen:**

- **Bei der Einrichtung wird gefragt:** schnell, normal, langsam, sehr
  langsam oder automatisch. Jede Antwort ist kein fester Wert, sondern ein
  Bereich.
- **Darin regelt COMTUX sich selbst ein** — und zwar absichtlich schief:
  Wartezeit *schnell* verlängern, *langsam* verkürzen. Begründung: ein zu
  kurzes Fenster zerschneidet jemandem den Satz, ein zu langes kostet nur
  Zehntelsekunden. Der Fehler darf nur in die harmlose Richtung gehen.
- **Nachzügler-Erkennung:** Fängt jemand direkt nach dem Aufnahmeende wieder
  an zu reden, war der Abbruch zu früh. Das ist das einzige verlässliche
  Zeichen für eine zu lange Pause, und COMTUX lernt daraus.

**Ergebnis der Simulation:** Mit Angabe bei der Einrichtung **null**
abgeschnittene Befehle — bei jedem Sprechertyp. Ohne Angabe findet sich die
Automatik auch ein, kostet aber 2 bis 3 abgeschnittene Befehle am Anfang.

Außerdem: Whisper bekommt jetzt alle Befehlswörter vorab mitgeteilt (51
Stück, auch `bitwig`, `kdenlive`, `keepassxc`), damit es Programmnamen nicht
als Alltagswörter verschreibt. Dazu ein Sicherheits-Filter gegen Unsinn —
der aber nie etwas verwirft, das klar nach einem bekannten Befehl aussieht.
Undeutliche Sprache hat von Natur aus schlechtere Werte, und genau die
Leute soll COMTUX ja bedienen.

### 4. Desktop und Browser zeigen dasselbe

Vorher schrieb nur der Docker-Betrieb die Statusdatei. Startete man die
normale Desktop-Oberfläche, blieb der Browser-Monitor leer. Jetzt hängen
beide am selben Mechanismus. Der START/STOPP-Knopf wirkt in beide
Richtungen.

### 5. Einstellungen an einem Ort

Neuer Tab, auf dem Desktop *und* im Browser, mit fünf Einstellungen:
Sprechtempo, Whisper-Modell, Sprache, Hotword, Mikrofon. Gespeichert in
`config.json`.

Am Feld steht jeweils dran, ob es sofort wirkt oder einen Neustart braucht.
Nur das Hotword wirkt sofort — das habe ich extra dafür umgebaut, damit die
Anzeige nicht lügt.

Im Docker gibt es eine Besonderheit: Die Web-Oberfläche läuft dort in einem
eigenen Container und kommt an `config.json` gar nicht heran. Sie legt ihre
Änderungen deshalb in einer Übergabedatei ab, und COMTUX schreibt sie in die
echte Konfiguration. Jede Datei hat genau einen Schreiber.

### 6. Lizenz ist jetzt eindeutig

Vorher stand in der `LICENSE` **GPLv3** und in jedem Dateikopf
**CC BY-NC-ND**. Das passt nicht zusammen: GPLv3 erlaubt genau das
Weitergeben, das CC BY-NC-ND verbietet — und verkaufen für 599 € kann man so
auch nicht sauber.

Jetzt: **proprietär**, eigene Lizenz, alle Rechte vorbehalten.
CC BY-NC-ND gilt nur noch für Design und Logo, nicht für den Code.

Kostenlos ab GdB 30. Dabei korrigiert: Einen **Schwerbehindertenausweis gibt
es erst ab GdB 50**. Wer 30 oder 40 hat, besitzt gar keinen — deshalb nennt
die Lizenz alle drei möglichen Nachweise.

Zusätzlich aufgenommen: ein Abschnitt zu den fremden Bausteinen (Whisper,
Piper, NumPy …). „Alle Rechte vorbehalten" über fremdem MIT-Code wäre eine
Behauptung, die nicht haltbar ist.

### 7. Docker aufgeräumt

Die Audio-Gruppe war fest auf `996` verdrahtet — auf jedem anderen Rechner
hätte der Ton nicht funktioniert. Jetzt über `.env` einstellbar, ebenso die
Benutzer-ID und der Piper-Pfad.

Der Healthcheck prüfte vorher nur, ob eine Bibliothek sich laden lässt. Das
sagt nichts darüber, ob COMTUX noch läuft. Jetzt wird geprüft, ob die
Statusdatei frisch ist — dafür schreibt COMTUX sie alle 30 Sekunden neu.
Die Web-Oberfläche hatte gar keinen Healthcheck, jetzt schon.

**Noch nicht getestet:** Ein kompletter Durchlauf mit
`docker compose --profile webui up -d` steht aus. Geprüft sind bisher nur
die Syntax und die Healthcheck-Skripte einzeln.

### 8. Werkzeuge nebenbei repariert

In `tuxhead.py` (im Ordner `tuxplayer_dev`):

- Das Datum wurde als `2026-10-06` geschrieben statt `06.10.2026`. Dadurch
  hat jedes `gitsave` meine Korrektur wieder zunichte gemacht.
- Die Uhrzeit hatte keine Sekunden.
- Das Feld `UHRZEIT` wurde **überhaupt nicht erkannt** — nur `ZEIT`. Die
  Zeitstempel in `comtux_webui.py`, `database.py`, `Dockerfile` und
  `docker-compose.yml` wären also nie aktualisiert worden.

### Was ich dabei kaputt gemacht und repariert habe

Ein Test von mir hat die echte `comtux.db` migriert und einen Testeintrag
hinterlassen. Aus Git wiederhergestellt, es ging nichts verloren.

---

## Merkzettel: Versionsnummern bei `gitsave`

> **Erst `git add`, dann `gitsave` — sonst bleibt die Versionsnummer stehen.**

`gitsave` lässt `tuxhead` ganz am Anfang laufen, und das schaut nur auf
bereits vorgemerkte Dateien. Das `git add -A` kommt erst danach — zu spät.

> **`tuxhead` zählt nur `.py` und `.sh`.**

Bei `.md`, `.yml`, `Dockerfile` und `requirements.txt` muss die Version von
Hand hoch.

---

## Erledigt am selben Abend

**Gitea-Push:** Auf dem Server lag noch `f1c6141` mit der alten
Home-Assistant-Oberfläche. Der wurde erst als Tag gesichert
(`archiv/v2.1.67-ha-tabs`, in Gitea unter *Tags* zu finden), danach hat
`--force-with-lease` den aktuellen Stand durchgesetzt. Seitdem sind
Rechner und Server identisch, und `git pull` ist wieder gefahrlos.

## 06.10.2026, spaeter Abend — erste Praxistests

### Die Warndreiecke im Log waren gar keine Fehler

Im Desktop-Log standen Reihen von `⚠`-Symbolen. Es war nie ein Fehler: Die
Schrift `Helvetica` loest unter Linux auf *Nimbus Sans* auf, und der fehlen
die Zeichen `↺` und `✎`, mit denen jede Log-Zeile beginnt. Tk zeichnet fuer
fehlende Zeichen ein Platzhalter-Kaestchen — das sah aus wie eine Warnung.

Insgesamt fehlten 20 Zeichen. Umgestellt auf **DejaVu Sans** (deckt alle
ab, liegt auf jedem Linux) und die acht Emoji ersetzt, die in *keiner*
Standardschrift enthalten sind. In der Web-UI bleiben die Emoji — Browser
koennen sie darstellen.

### Web-UI zeigte Zeiten zwei Stunden in der Vergangenheit

Zwei Ursachen zugleich:

1. **Es liefen zwei COMTUX gleichzeitig** — die Desktop-GUI und der
   Docker-Container. Beide schrieben in verschiedene Dateien, und die
   Web-UI auf Port 7080 gehoert zum Container. Sie konnte die
   Desktop-Ereignisse gar nicht sehen.
2. **Der Container lief in UTC**, weil `TZ` nicht gesetzt war. Daher
   exakt zwei Stunden Unterschied.

Behoben: `TZ=Europe/Berlin` in beiden Diensten. Gegen das Doppelstarten
prueft COMTUX jetzt beim Start auch die Status-Datei der anderen Seite —
der bisherige `flock` greift nicht zwischen Host und Container, weil die
getrennte `/tmp` haben.

### Docker-Build war kaputt

Das Dockerfile kopierte noch die vier Home-Assistant-Dateien, die am
Nachmittag geloescht wurden. Der Build brach ab. Zeilen entfernt.

### Abschied auch in der Web-UI

COMTUX verabschiedet sich per Sprachausgabe, die Web-UI wusste davon
nichts und zeigte endlos „OFFLINE". Jetzt erscheint dort „COMTUX wurde
beendet. Besuche tuxhs.de fuer Updates.", die Anzeige wird grau, der
STOPP-Knopf gesperrt, und es wird nicht mehr nachverbunden. Alle vier
Beende-Wege (Fenster, Sprachbefehl, Strg+C im Headless- und im
GUI-Betrieb) laufen jetzt ueber dieselbe Funktion.

## Richtigstellung vom selben Abend

Ich hatte zuerst notiert, Docker sei „nie durchgelaufen". **Das stimmte
nicht.** Die Container laufen seit Monaten — aber mit dem alten Image
`comtux:3.1.0-headless`, in dem noch Home Assistant steckt. Von den
Änderungen dieses Tages ist dort nichts drin. Das neue Image muss erst
gebaut werden: `comtux-stop && comtux-docker`.

Ebenfalls dabei aufgefallen: `get_and_update_version()` zählte einen
Zähler in `version.json` bei jedem Start hoch und zeigte deshalb `2.1.82`,
während im Dateikopf `3.6.0` stand. Zwei Nummern für dasselbe Programm.
Die Funktion liest die Version jetzt aus dem Dateikopf, `version.json`
wird beim nächsten Start entfernt.

## Offen

- Docker-Image `3.3.0` bauen und den Stack damit durchlaufen lassen.
- Spracherkennung mit echter Stimme testen, alle Profile durch.
- Alle Commits sind unsigniert (GPG-Abfrage lief in die Zeitüberschreitung).
