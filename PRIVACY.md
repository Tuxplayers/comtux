# COMTUX — Datenschutzerklärung / Privacy Policy

**Autor:** Heiko Schäfer (TUXPLAYER) | tuxhs.de
**Version:** 3.9 | **Datum:** 10.10.2026
**Lizenz:** GPL-3.0-or-later — siehe `LICENSE`

---

## Grundsatz: Lokal — Keine Cloud

COMTUX verarbeitet **alle Sprachdaten ausschließlich lokal** auf dem Gerät des Nutzers.
Es findet **kein Transfer von Sprachdaten, Befehlen oder persönlichen Informationen**
an externe Server, Cloud-Dienste oder Dritte statt.

**Eine Ausnahme, benannt:** Die Wetterbefehle (`wie wird das Wetter`,
`wetter morgen`) holen die Messwerte von `wttr.in`. Dabei verlässt **kein
Sprachdatum und kein Text** das Gerät — übertragen wird **ausschließlich der
Ortsname**. Kein API-Key, kein Konto, keine Kennung.

**Keine Ortung:** Den Ort nimmt COMTUX aus dem Wetter-Widget deiner
KDE-Plasma-Konfiguration — also aus einer lokalen Datei, die du selbst
gesetzt hast. Es findet **keine IP-Ortung** statt. Ist weder in KDE noch in
`config.json` ein Ort eingestellt, **fragt COMTUX nicht ab**, sondern
antwortet „Bitte Wetter in KDE einrichten".

**Warum nicht ganz lokal?** KDE speichert keine Wetterwerte auf der
Festplatte (geprüft am 07.10.2026). Die Plasma-Dataengine holt sie bei jeder
Aktualisierung selbst extern — bei Anbieter `wetter.com` oder `NOAA` — und
hält sie nur im Arbeitsspeicher von `plasmashell`. Lokal auslesbar ist allein
der eingestellte **Ort**. Für die Messwerte braucht es deshalb eine Abfrage;
sie geht an wttr.in und ist abschaltbar in `config.json`:

```json
"wetter": { "online": false }
```

Ist die Abfrage abgeschaltet, arbeitet COMTUX vollständig offline.

---

## Gestartete Programme — Messenger, Konferenzen, Browser

COMTUX startet und beendet auf Zuruf installierte Programme, darunter
WhatsApp (Whatsie oder WhatsApp Web), Threema, Telegram, Element, Discord
und Zoom.

**Was COMTUX dabei tut:** einen Prozess starten. Nicht mehr. Es wird **kein
Sprachdatum, kein transkribierter Text und keine Kennung** an das gestartete
Programm oder an dessen Anbieter übergeben. Der Sprachbefehl ist technisch
derselbe Vorgang wie ein Klick auf das Desktop-Symbol.

**Was die Programme selbst tun, liegt beim jeweiligen Anbieter.** WhatsApp
(Meta), Zoom, Discord und Telegram verarbeiten Daten nach ihren eigenen
Bedingungen und teils außerhalb der EU. Diese Entscheidung trifft der
Nutzer, indem er das Programm installiert und nutzt — COMTUX verändert
daran nichts und wird dadurch nicht selbst zur verarbeitenden Stelle für
diese Dienste.

**Datenschutzfreundlichste Variante unter den unterstützten:** `Threema`
(Schweiz, kein Zwang zur Adressbuch-Freigabe, keine Telefonnummer nötig).
Wer die Wahl hat, nimmt besser Threema oder Element als WhatsApp.

**Nichts davon ist Pflicht.** Erkannt und als Sprachbefehl angeboten werden
nur Programme, die auf dem Gerät **bereits installiert** sind — COMTUX
installiert nichts nach und lädt nichts herunter. Wer einen Messenger nicht
per Sprache steuern will, deinstalliert ihn oder entfernt den Eintrag aus
`APP_REGISTRY`.

---

## Soziale Medien — Entwürfe, keine Beiträge

COMTUX kann aus einem gesprochenen Satz einen **Beitragsentwurf** in
Sozial_Multitux anlegen:

```
"poste auf mastodon heute war ein guter tag im studio"
```

**Was dabei passiert — und was nicht:**

* Der Satz wird ein **Entwurf**. Er wird **nirgends veröffentlicht**, auch
  nicht verzögert, auch nicht nach Rückfrage. Die Freigabe ist ein eigener
  Weg in Sozial_Multitux, den die Sprachbrücke technisch nicht aufrufen
  kann — `comtux_sozial.py` kennt die Freigabe-Adresse nicht.
* Der Text verlässt den Rechner **nicht**. Übergeben wird er über
  `127.0.0.1:3000` oder über eine Datei im gemeinsamen Ordner. Beides ist
  lokal; es gibt dabei keine Verbindung nach außen.
* **Veröffentlichen ist derzeit überhaupt nicht angebunden.** Es gibt in
  Sozial_Multitux keinen Zugang zu Facebook, Instagram, X, LinkedIn,
  Mastodon oder Threads. „Freigegeben" heißt heute nur: der Mensch hat den
  Entwurf gelesen und gewollt.
* Erkannt wird der Befehl **nur am Satzanfang**. Mitten in einem Diktat ist
  er wirkungslos. Das ist Absicht: Whisper verhört sich, und ein
  versehentlich gestartetes Programm lässt sich schließen — ein Beitrag im
  Internet nicht.

**Der Unterschied zum übrigen COMTUX:** hier landet diktierter Text auf der
Platte, nämlich in `~/.local/share/sozial_multitux/entwuerfe.json`. Das ist
der Zweck der Sache. Löschen geht jederzeit — im Fenster über „Verwerfen",
oder von Hand:

```bash
rm -rf ~/.local/share/sozial_multitux
```

---

## Was COMTUX verarbeitet

| Datentyp | Verarbeitung | Speicherort |
|---|---|---|
| Spracheingabe (Mikrofon) | lokal, RAM | nicht persistent |
| Transkribierter Text | lokal via Whisper | `~/.local/share/comtux/history.log` |
| Ausgeführte Befehle | lokal geloggt | `~/.local/share/comtux/history.log` |
| Konfiguration | lokal | `config.json` |
| Wetterabfrage (optional) | nur der Ortsname an wttr.in | nicht gespeichert |
| Befehlsverlauf | lokal geloggt | SQLite `comtux.db` |
| Start- und Endezeiten | lokal, nur Zeitstempel, Version, PID | `~/.local/share/comtux/comtux-start.log` |
| Diktierter Beitragstext (nur auf Befehl) | lokal, an Sozial_Multitux übergeben | `~/.local/share/sozial_multitux/entwuerfe.json` |
| Kalendertermine (nur auf Befehl, wenn eingerichtet) | vom CalDAV-Server geholt, vorgelesen | **nicht gespeichert** — nur im Arbeitsspeicher |

---

## KI-Modelle — lokal

| Modell | Zweck | Herkunft |
|---|---|---|
| Whisper (faster-whisper) | Spracherkennung | lokal, kein Internet |
| Piper TTS | Sprachausgabe | lokal, kein Internet |
| Ollama `gemma4` (optional) | LLM-Antworten | lokal, kein Internet |

Alle Modelle werden **einmalig heruntergeladen** und danach **offline betrieben**.
Nach dem Download ist für die Sprachverarbeitung **keine Internetverbindung**
erforderlich. Das LLM läuft vollständig auf diesem Rechner — es gibt keine
Anfrage an Google, OpenAI oder einen anderen Modellanbieter.

---

## DSGVO-Konformität

- **Art. 5 DSGVO** — Datenminimierung: Es werden nur die für den Betrieb notwendigen Daten verarbeitet.
- **Art. 25 DSGVO** — Privacy by Design: Lokale Verarbeitung ist architektonisch verankert.
- **Art. 32 DSGVO** — Sicherheit: Keine Übertragung über unsichere Kanäle.
- **Kein Cloud-Transfer:** Keine Verbindung zu Google, Amazon, Microsoft oder anderen Cloud-Diensten. Einzige externe Abfrage ist das optionale Wetter (wttr.in, siehe oben).
- **Keine Telemetrie:** COMTUX sendet keine Nutzungsdaten.

---

## Log-Datei

Die Datei `~/.local/share/comtux/history.log` enthält Zeitstempel und transkribierten Text.
Sie verbleibt ausschließlich lokal und wird **nicht automatisch übertragen**.
Der Nutzer kann sie jederzeit löschen:

```bash
rm ~/.local/share/comtux/history.log
```

---

## Als systemd-Dienst: kein erkannter Text im Journal

Wird COMTUX über `install.sh` als Dienst eingerichtet, steht in der Unit

```ini
StandardOutput=null
StandardError=journal
```

Der Grund: COMTUX schreibt **jeden erkannten Satz** auf die Standardausgabe.
Ohne die erste Zeile läge gesprochener Text im System-Journal — also an einem
zweiten Ort, den dieses Dokument nicht nennt und den niemand erwartet. Die
zweite Zeile steht ausdrücklich daneben, weil `StandardError` sonst den Wert
von `StandardOutput` erbt: der Dienst würde dann auch dann schweigen, wenn er
gar nicht startet.

Sichtbar bleibt der erkannte Text dort, wo er hingehört: im Fenster, im
Web-Monitor auf `127.0.0.1` und in `history.log`.

---

## Externe Kontakte — vollständige Liste

| Kontakt | Wann | Was geht raus |
|---|---|---|
| `git fetch` | optionale Update-Prüfung | nichts außer der Anfrage selbst |
| `wttr.in` | nur bei einem Wetterbefehl | nur der Ortsname aus deiner KDE-Konfiguration |
| **dein CalDAV-Server** | nur bei einem Kalenderbefehl, und nur wenn `kalender.aktiv = true` | Anmeldedaten und die Abfrage des heutigen Tages — an **deinen eigenen** Server, nicht an Dritte |
| gestartete Programme | wenn du sie per Sprache startest | nichts von COMTUX — das Programm verbindet selbst, siehe Abschnitt oben |

**Zum Kalender:** Der Server ist deiner. COMTUX holt dort die Termine des
heutigen Tages, liest sie vor und **speichert sie nicht** — sie liegen nur im
Arbeitsspeicher, solange der Satz gesprochen wird. Standardmäßig ist der
Kalender **aus** (`kalender.aktiv = false`); ohne Einrichtung geht keine
einzige Anfrage hinaus.

Für das Passwort gilt eine Reihenfolge, und `config.json` ist der **letzte**
Weg: diese Datei liegt im Projektordner, wird von beiden Oberflächen
geschrieben und landet leicht in einem Backup. Empfohlen ist ein **App-Token**
aus Nextcloud (Einstellungen → Sicherheit → App-Passwort) in
`~/.config/comtux/caldav-token` mit `chmod 600` — nicht das Kontopasswort. Ein
App-Token lässt sich einzeln widerrufen, ohne das Konto anzufassen. Alternativ
die Umgebungsvariable `COMTUX_CALDAV_PASSWORT`.

Sozial_Multitux steht **nicht** in dieser Liste: die Sprachbrücke spricht nur
`127.0.0.1` an, und veröffentlichen kann Sozial_Multitux bisher nirgends.
Käme das dazu, wäre es ein neuer Eintrag hier — und er würde nur greifen,
wenn jemand einen Entwurf von Hand freigibt.

In beiden Fällen werden **keine Sprachdaten oder persönlichen Informationen**
übertragen. Das Wetter ist über `config.json` abschaltbar, die Update-Prüfung
ist ohnehin optional.

---

## Kontakt

**Heiko Schäfer (TUXPLAYER)**
tuxhs.de

*COMTUX — Deine Stimme bleibt auf deinem Gerät.*
