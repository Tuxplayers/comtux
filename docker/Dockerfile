# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX) — Docker Image
# DATEI        : Dockerfile
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de
# VERSION      : 3.3.1
# DATUM        : 06.10.2026
# UHRZEIT      : 23:38:00
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
#                Freie Software — Weitergabe erlaubt, siehe LICENSE.
#
# ZWECK        : Headless-Container fuer COMTUX — KI-gestuetzte Sprachsteuerung
#                fuer den barrierefreien Industrie-4.0-Einsatz.
#
# BUILD        : docker build -t comtux:3.9 .
#                (Build-Kontext: whisper/ Verzeichnis)
#
# AUDIO        : /dev/snd via --device (ALSA direkt, kein PulseAudio noetig)
# CONFIG       : Umgebungsvariablen (siehe .env.example)
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================

FROM python:3.12-slim

LABEL maintainer="Heiko Schaefer (TUXPLAYER) <https://tuxhs.de>" \
      version="3.9-headless" \
      description="COMTUX — KI Sprachsteuerung / Barrierefreiheit / Industrie 4.0" \
      license="GPL-3.0-or-later"

# ------------------------------------------------------------------------------
# System-Pakete
# ------------------------------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Audio: PipeWire (Mikrofon + Lautsprecher) + ALSA-Fallback
    alsa-utils \
    libasound2 \
    libportaudio2 \
    portaudio19-dev \
    libpulse0 \
    pipewire \
    pipewire-alsa \
    # TTS: espeak als Fallback wenn kein Piper-Modell vorhanden
    espeak-ng \
    # Clipboard: wl-copy fuer Wayland (xclip als X11-Fallback)
    wl-clipboard \
    # Mediensteuerung: playerctl fuer Musik-Befehle
    playerctl \
    # Prozess-Tools (fuer pgrep/pkill Befehle in comtux)
    procps \
    # Build-Werkzeuge (Python-Extensions kompilieren)
    gcc \
    python3-dev \
    # Netzwerk-Diagnose
    curl \
    && rm -rf /var/lib/apt/lists/*

# ------------------------------------------------------------------------------
# Python-Abhaengigkeiten
# ------------------------------------------------------------------------------
COPY docker/requirements.txt /tmp/comtux-requirements.txt
RUN pip install --no-cache-dir -r /tmp/comtux-requirements.txt \
    && rm /tmp/comtux-requirements.txt

# ------------------------------------------------------------------------------
# Verzeichnisstruktur
# ------------------------------------------------------------------------------
# /app          — COMTUX Quellcode (GPL-3.0-or-later)
# /models/piper — Piper TTS Stimmmodelle (Volume oder bind-mount)
# /data         — SQLite-Datenbank, Logs (persistentes Volume)
RUN mkdir -p /app /models/piper /data

WORKDIR /app

# ------------------------------------------------------------------------------
# COMTUX Quellcode kopieren
# (Build-Kontext ist das whisper/ Verzeichnis)
# ------------------------------------------------------------------------------
COPY comtux_kern.py        ./
COPY comtux_webui.py      ./
COPY comtux_ollama.py     ./
COPY database.py          ./
COPY config.json          ./
COPY comtux_logo.png      ./

# ------------------------------------------------------------------------------
# Bytecode vorkompilieren (schnellerer Kaltstart)
# .py Dateien bleiben erhalten — Entrypoint benoetigt comtux_kern.py
# ------------------------------------------------------------------------------
RUN python -m compileall -q /app

# ------------------------------------------------------------------------------
# Nicht-Root-Benutzer fuer Sicherheit
# Gruppe 'audio' fuer /dev/snd Zugriff
# ------------------------------------------------------------------------------
RUN groupadd -r comtux \
    && useradd -r -m -d /home/comtux -g comtux comtux \
    && (usermod -aG audio comtux 2>/dev/null || true) \
    && mkdir -p /home/comtux/.local/share/comtux \
    && chown -R comtux:comtux /app /data /models /home/comtux

# Entrypoint
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

USER comtux

# ------------------------------------------------------------------------------
# Umgebungsvariablen (Defaults — werden via docker-compose/.env ueberschrieben)
# ------------------------------------------------------------------------------
ENV COMTUX_SPRECHTEMPO="langsam"  \
    COMTUX_WHISPER_MODEL="small"  \
    COMTUX_LANGUAGE="de"          \
    COMTUX_LOG_LEVEL="info"       \
    PIPER_MODEL_PATH="/models/piper/de_DE-thorsten-high.onnx" \
    PYTHONUNBUFFERED="1"          \
    PYTHONDONTWRITEBYTECODE="1"   \
    HF_HUB_DISABLE_IMPLICIT_TOKEN="1"

# ------------------------------------------------------------------------------
# Volumes
# /data         — SQLite-DB und Konfiguration (persistent)
# /models       — Whisper + Piper Modelle (bind-mount empfohlen)
# ------------------------------------------------------------------------------
VOLUME ["/data", "/models"]

ENTRYPOINT ["/entrypoint.sh"]
