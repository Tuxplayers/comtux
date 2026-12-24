# COMTUX v4.0.50

Lokaler Sprachassistent für Linux mit Kernlogik, SQLite-Befehlsverlauf, optionalen Modulen sowie Unterstützung für lokale Sprachmodelle (Ollama), Kalender (CalDAV/Nextcloud), Sozial_Multitux-Entwürfe und whisrs. Deine Stimme bleibt auf deinem Gerät.

## Code und Repository holen

Per Git klonen und ins Verzeichnis wechseln:

```bash
git clone https://github.com/Tuxplayers/comtux.git
cd comtux
```

Alternativ auf GitHub über **Code -> Download ZIP** das Archiv herunterladen oder das Release-Archiv entpacken und in das Projektverzeichnis wechseln.

## Installation auf einem Zielgerät (install.sh)

```bash
bash install.sh --trockenlauf
bash install.sh
bash install.sh --status
```

Weitere Optionen von `install.sh`: `--autostart=...`, `--ziel=...`.

Was der Installer übernimmt:
- Ohne root im Benutzerverzeichnis: Programm + eigenes venv unter `~/.local/lib/comtux/`, Starter unter `~/.local/bin/comtux` (bestehender Starter wird mit Zeitstempel gesichert), Daten (Protokolle, `comtux.db`, Statusdatei) unter `~/.local/share/comtux/`, Anwendungsmenü und Icon unter `~/.local/share/applications/` und `~/.local/share/icons/`.
- Sprachausgabe (Piper TTS): Lädt bei Bedarf Piper nach `~/.local/lib/comtux/piper/` (Link in `~/.local/bin/`) und die deutsche Stimme `de_DE-thorsten-high` nach `~/.local/share/piper/` nach (vorhandene Dateien bleiben unberührt; überspringbar).
- Systembibliotheken: Fragt einmalig nach, bevor fehlende Systempakete (`pacman`, `apt` oder `dnf` anhand einer festen Paketliste im Skript) nachinstalliert werden.
- Genau ein Autostart-Weg: systemd-Benutzerdienst (`~/.config/systemd/user/comtux.service` an `graphical-session.target`, `StandardOutput=null`, `StandardError=journal`) oder KDE/Plasma-Autostart oder keiner — andere Wege werden bereinigt. Nach der Installation wird nicht ungefragt gestartet (`Jetzt starten? [J/n]`).
- `config.json` bleibt erhalten und wird bei Neuinstallation nicht überschrieben.

## Lokale Einrichtung (Entwicklung / manuell)

Voraussetzungen: Linux, Python 3.11+, PipeWire oder ALSA, ein Mikrofon.

```bash
# Arch / CachyOS
sudo pacman -S pipewire pipewire-pulse pipewire-audio tk python ollama

# Fedora
sudo dnf install pipewire pipewire-pulseaudio pipewire-utils python3-tkinter

# Debian / Ubuntu
sudo apt install pipewire pipewire-pulse pipewire-utils python3-tk python3-venv
```

Repository klonen und virtuelle Umgebung einrichten:

```bash
git clone https://github.com/Tuxplayers/comtux.git
cd comtux

python3 -m venv venv
venv/bin/pip install faster-whisper sounddevice numpy scipy pillow pystray
venv/bin/pip install -r requirements-4.0.txt
```

## Starten

```bash
venv/bin/python COMTUX_4.py
venv/bin/python comtux_kern.py --headless
venv/bin/python comtux_webui.py
```

Beim ersten Start fragt COMTUX um Einwilligung (Mikrofon, lokale Verarbeitung, Wetterabfrage über `wttr.in`), fragt das Sprechtempo ab und legt `config.json` an. Beim ersten Durchlauf lädt `faster-whisper` das gewählte Modell herunter (small ca. 480 MB); danach läuft die Erkennung lokal.

Wichtig: Entweder Desktop ODER Docker — nicht gleichzeitig, damit zwei Instanzen nicht um dasselbe Mikrofon und dieselbe `config.json` konkurrieren.

## Funktionen und Verhalten im Überblick

- Befehle vs. Diktat: Systembefehle lösen nur mit passendem Steuerverb im Imperativ am Satzanfang aus (höchstens 8 Wörter, kein Personalpronomen direkt dahinter wie „mach ich gleich“). Beschreibungen („ich entwickle gerade eine Webseite“) bleiben Diktat.
- Musik-Modus: Läuft Musik, reduziert COMTUX sich auf Wiedergabebefehle (`musik aus`, `musik pause`, `musik play`, `lauter`, `leiser`, `stumm`, `naechster titel` / `naechster song`, `titel vor` / `einen vor`, `song zurueck` / `spring zurueck`, `vorheriger titel`, `hilfe`, `comtux beenden` / `programm beenden`). Kurzes „beenden“ reicht im Musik-Modus nicht. COMTUX wählt aktiv spielende/pausierte Player mit geladenem Titel über `playerctl` gezielt statt blind den ersten Eintrag zu nehmen und gibt bei Problemen stets eine Sprachrückmeldung.
- Zwischenablage und Tippen: Text landet nur auf ausdrücklichen Sprachbefehl („zwischenablage kopieren“, „text kopieren“, „kopiere das“, „in die zwischenablage“) in der Zwischenablage. Für `diktat_ziel: "tippen"` unter Wayland/KDE Plasma 6 wird mangels `zwp_virtual_keyboard_v1` in KWin `ydotool` (`systemctl --user enable --now ydotool.service`, Gruppe `input`) genutzt, mit Zwischenablage als Rückfall.
- Sprachausgabe: Vor- und Nachlauf mit unhörbarem Weckton (±2 LSB, -84,3 dBFS) wecken suspendierte Ausgabegeräte (z. B. PipeWire/ALSA) zuverlässig auf, damit Anfang und Ende von Sätzen nicht abgeschnitten werden.
- Kalender (CalDAV / Nextcloud): Liest heutige Termine (inklusive aufgelöster Serientermine mit `expand=True`) und heutige/überfällige Aufgaben vor. Zugangsdaten idealerweise über `COMTUX_CALDAV_PASSWORT` oder `~/.config/comtux/caldav-token` (`chmod 600`) mit App-Passwort statt Klartext in `config.json`.
- Soziale Medien (Sozial_Multitux): Legt über `127.0.0.1:3000` (nativ) oder JSON-Datei im gemeinsamen Ordner (im Container) ausschließlich Entwürfe an — kein automatisches Veröffentlichen.
- CPU-Temperatur: Zeigt im Fensterkopf die Kerntemperatur (`coretemp`, nicht `acpitz`) mit Schwellen und Symbolen (`●` / `◐` / `▲`).

## Was Nutzer für den Betrieb brauchen

- Pflichtdateien:
  - `COMTUX_4.py` — Hauptanwendung / Oberfläche
  - `comtux_kern.py` — Kernlogik, Spracherkennung, Befehle, Sprachausgabe
  - `database.py` — lokale SQLite-Datenbank für Befehlsverlauf
  - `install.sh` — Installationsskript (`--trockenlauf`, `--status`, `--autostart=...`, `--ziel=...`)
  - `requirements-4.0.txt` — Python-Abhängigkeiten
- Optionale Module (werden geladen, falls vorhanden):
  - `comtux_webui.py` — Web-Oberfläche / Monitor (`http://localhost:7080`)
  - `comtux_ollama.py` — lokale LLM-Anbindung über Ollama sowie Wetterabfrage
  - `comtux_sozial.py` — Entwurfs-Brücke zu Sozial_Multitux
  - `comtux_kalender.py` — Kalender- und Aufgabenabfrage über CalDAV
  - `comtux_analyse.py` — Audio-/Pegel-/Tonhöhenanalyse
  - `comtux_tuner.py` — Stimmgerät / Spektrogramm
  - `comtux_update.py` — Systemwartung / Update-Fenster
  - `comtux_whisrs.py` — Anbindung an den externen whisrs-Dienst über Unix-Socket (`/run/user/1000/whisrs.sock`)
  - `comtux_whisrs_probe.py` — Diagnose- und Prüfskript für whisrs
- Konfiguration und Dokumentation:
  - `config.example.json` — Beispielkonfiguration (Rangfolge: Umgebungsvariable > `config.json` > Code-Default)
  - `GITHUB_RELEASE.md`, `WHISRS_ANBINDUNG.md`, `PRIVACY.md`, `SICHERHEITSANALYSE.md`, `CHANGELOG.md`, `LICENSE`
  - `assets/` und `docker/` — Logos sowie Docker-/Piper-Vorlagen

## Docker-Betrieb

```bash
cd docker
cp .env.example .env
getent group audio
id -u
mkdir -p models/piper
cp ~/.local/share/piper/*.onnx models/piper/
docker compose up -d
docker compose --profile webui up -d
```

Wichtige `.env`-Variablen: `AUDIO_GID`, `HOST_UID`, `PIPER_BIN`, `COMTUX_SPRECHTEMPO`, `COMTUX_WHISPER_MODEL`. Web-UI und Sozial_Multitux bleiben lokal auf `127.0.0.1` gebunden; Fernzugriff läuft über Tunnel wie WireGuard oder SSH.

## Lizenz

Freie Software. © 2026 Heiko Schäfer (TUXPLAYER).

- Programmcode: GNU General Public License v3 oder später (GPL-3.0-or-later), siehe `LICENSE`.
- Design, Branding, Logo und Bildmarke: CC BY-NC-ND 4.0 (ausschließlich für Design/Marke, nicht für den Programmcode).
- Fremdkomponenten (u. a. faster-whisper, CTranslate2, Piper, NumPy, SciPy) stehen unter ihren jeweiligen Lizenzen.

## Unterstützen

COMTUX ist kostenlos und bleibt es. Wer die Entwicklung und Hardware-/Infrastrukturkosten unterstützen möchte:

- PayPal: [https://paypal.me/tuxplayer](https://paypal.me/tuxplayer)
- Ko-fi: [https://ko-fi.com/tuxplayer](https://ko-fi.com/tuxplayer)
- Buy Me a Coffee: [https://buymeacoffee.com/schaefer.heiko](https://buymeacoffee.com/schaefer.heiko)
- Patreon: [https://www.patreon.com/c/user?u=19664883](https://www.patreon.com/c/user?u=19664883)

Weitere Links & Kontakt:
- Website: [https://tuxhs.de/](https://tuxhs.de/)
- GitHub: [https://github.com/Tuxplayers](https://github.com/Tuxplayers)
- YouTube: [https://www.youtube.com/@TUXPLAYER](https://www.youtube.com/@TUXPLAYER)
- Spotify: [https://open.spotify.com/intl-de/artist/3fLE7luGckdhQeVlMVJKbs](https://open.spotify.com/intl-de/artist/3fLE7luGckdhQeVlMVJKbs)
- E-Mail: contact@tuxhs.de
