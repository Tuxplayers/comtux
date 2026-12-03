# COMTUX v4.0.50 — GitHub-Release-Uebersicht

## Was Nutzer fuer den Betrieb brauchen

- **Pflichtdateien:**
  - `COMTUX_4.py` — Hauptanwendung / Oberflaeche
  - `comtux_kern.py` — Kernlogik, Spracherkennung, Befehle, Sprachausgabe
  - `database.py` — lokale SQLite-Datenbank fuer Befehlsverlauf
  - `install.sh` — Installationsskript (`--trockenlauf`, `--status`, `--autostart=...`, `--ziel=...`)
  - `requirements-4.0.txt` — Python-Abhaengigkeiten
- **Optionale Module (werden geladen, falls vorhanden):**
  - `comtux_webui.py` — Web-Oberflaeche / Monitor
  - `comtux_ollama.py` — lokale LLM-Anbindung ueber Ollama
  - `comtux_sozial.py` — Anbindung an Sozial-/Messenger-Bruecke
  - `comtux_kalender.py` — Kalender-/CalDAV-Anbindung
  - `comtux_analyse.py` — Audio-/Pegel-/Tonhoehenanalyse
  - `comtux_tuner.py` — Stimmgeraet / Spektrogramm
  - `comtux_update.py` — Systemwartung / Update-Fenster
  - `comtux_whisrs.py` — Anbindung an den externen `whisrs`-Dienst ueber Unix-Socket
  - `comtux_whisrs_probe.py` — Diagnose- und Pruefskript fuer `whisrs`
- **Spracherkennung mit `whisrs`:**
  - `COMTUX` funktioniert mit seiner eigenen Spracherkennung; `whisrs` (`whisrsd`) ist ein optionaler externer Dienst ueber den Unix-Socket (`/run/user/1000/whisrs.sock`).
  - Details stehen in `WHISRS_ANBINDUNG.md`.
- **Konfiguration & Dokumentation:**
  - `config.example.json` — Beispielkonfiguration (eigene `config.json` bleibt bei Neuinstallation erhalten)
  - `README.md`, `WHISRS_ANBINDUNG.md`, `PRIVACY.md`, `SICHERHEITSANALYSE.md`, `CHANGELOG.md`, `LICENSE`
  - `assets/` und `docker/` — Logos sowie Docker-/Piper-Vorlagen

## Installation

- **Ueber Git (`git clone`) oder Release-ZIP:** Archiv entpacken, in das Verzeichnis wechseln und `bash install.sh` ausfuehren (vorher optional `bash install.sh --trockenlauf`).
