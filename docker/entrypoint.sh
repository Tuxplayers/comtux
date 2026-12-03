#!/bin/bash
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX) — Docker Entrypoint
# DATEI        : entrypoint.sh
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de
# VERSION      : 3.1.5
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
# ZWECK        : Container-Startskript. Prueft Audio, setzt Pfade,
#                startet comtux_kern.py --headless.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
set -e

CY='\033[0;36m'
GR='\033[0;32m'
YE='\033[1;33m'
RE='\033[0;31m'
RS='\033[0m'

echo -e "\n${CY}══════════════════════════════════════════════════════════════${RS}"
echo -e "${CY}  COMTUX v3.1.0 — Headless Container (Industrie 4.0)${RS}"
echo -e "${CY}  Heiko Schaefer (TUXPLAYER) | tuxhs.de | (c) 2026 — GPL-3.0-or-later${RS}"
echo -e "${CY}══════════════════════════════════════════════════════════════${RS}\n"

# --- Audio-Device pruefen ---
if [ ! -e /dev/snd ]; then
    echo -e "${YE}  WARNUNG: /dev/snd nicht gefunden — kein Audio-Geraet gemountet.${RS}"
    echo -e "${YE}  Spracherkennung und TTS werden ohne Audio-Ausgabe laufen.${RS}"
else
    echo -e "${GR}  Audio-Geraet: /dev/snd gefunden  ✓${RS}"
fi

# --- PipeWire-Status ---
if [ -S "${PIPEWIRE_RUNTIME_DIR:-/run/user/1000}/pipewire-0" ]; then
    echo -e "${GR}  PipeWire-Socket: gefunden  ✓${RS}"
else
    echo -e "${YE}  PipeWire-Socket nicht gefunden — ALSA-Fallback aktiv${RS}"
fi

# --- Piper TTS Modell pruefen ---
PIPER_MODEL="${PIPER_MODEL_PATH:-/models/piper/de_DE-thorsten-high.onnx}"
if [ ! -f "$PIPER_MODEL" ]; then
    echo -e "${YE}  WARNUNG: Piper-Modell nicht gefunden: ${PIPER_MODEL}${RS}"
    echo -e "${YE}  TTS (Sprachausgabe) wird deaktiviert. Modell unter /models/piper/ ablegen.${RS}"
else
    echo -e "${GR}  Piper-Modell: ${PIPER_MODEL}  ✓${RS}"
fi

echo -e "${CY}  Whisper-Modell : ${COMTUX_WHISPER_MODEL:-small}${RS}"
echo -e "${CY}  Sprache        : ${COMTUX_LANGUAGE:-de}${RS}\n"

# --- Datenbank-Verzeichnis sicherstellen ---
mkdir -p /data

# --- COMTUX starten (headless) ---
echo -e "${GR}  Starte COMTUX --headless ...${RS}\n"
exec python /app/comtux_kern.py --headless
