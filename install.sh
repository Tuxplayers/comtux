#!/usr/bin/env bash
# ==============================================================================
# Script Name   : install.sh
# Projekt       : COMTUX (Communication with TUX)
# Date          : 14.11.2026
# Time          : 07:58:55
# Author        : Heiko Schäfer (TUXPLAYER) — tuxhs.de
# VERSION       : 1.0.3
# Description   : Installiert COMTUX als Benutzer auf einem Zielgeraet.
#                 Ohne root, ohne Eingriff ins System-Python.
#
#                 WAS (14.11.2026): Schritt 5 "Sprachausgabe" holt piper
#                 und die deutsche Stimme de_DE-thorsten-high nach, wenn
#                 sie fehlen; die Pruefung bricht deswegen nicht mehr ab,
#                 wenn gar keine Sprachausgabe da ist, und meldet
#                 zusaetzlich eine fehlende AppIndicator-Bibliothek.
#                 WIE: beide Dateien kommen ohne Administratorrechte ins
#                 Benutzerverzeichnis — das Programm nach
#                 ~/.local/lib/comtux/piper mit Verweis in ~/.local/bin,
#                 die Stimme nach ~/.local/share/piper, wo COMTUX sie
#                 sucht. Der Schritt fragt vorher und laesst sich mit
#                 "n" ueberspringen; vorhandene Dateien bleiben
#                 unberuehrt. Die Schritte danach heissen jetzt 6 bis 9.
#                 WARUM: ohne Stimmmodell faellt COMTUX auf espeak
#                 zurueck und klingt blechern — eine Installation, nach
#                 der man von Hand nachruesten muss, ist keine fertige
#                 Installation.
# How-To        : bash install.sh --trockenlauf     zeigt nur, was waere
#                 bash install.sh                   fragt nach und installiert
#                 bash install.sh --status          zeigt den Stand
#                 bash install.sh --autostart=systemd|kde|keine
# License       : GPL-3.0-or-later — (c) 2026 Heiko Schäfer (TUXPLAYER)
# Notice        : Freie Software unter GPL-3.0-or-later — Weitergabe erlaubt, siehe LICENSE.
#
# Hinweis zur Schreibweise VERSION: tuxhead.py erkennt den Kopf mit
# IGNORECASE (Zeile 87), schreibt die neue Nummer aber nur in Zeilen,
# die GROSS geschrieben sind (Zeile 156, ohne IGNORECASE). Mit
# '# Version' wurde diese Datei bei jedem gitsave erkannt und nie
# hochgezaehlt — aufgefallen am 14.11.2026, sie stand noch auf 1.0.0.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
#
# Was dieser Installer anders macht als der erste Versuch von Hand:
#
#   Am 11.10.2026 lief tux_temp_monitor.sh dreifach, weil systemd-Unit
#   UND KDE-Autostart nebeneinander eingerichtet waren — zweimal von
#   Hand, ohne dass etwas gewarnt haette. Ergebnis: 23.000 ueberfluessige
#   Journal-Zeilen pro Tag und doppelte Hitzewarnungen.
#
#   Bei COMTUX waere derselbe Fehler schlimmer: zwei Instanzen greifen
#   gleichzeitig auf EIN Mikrofon zu, beide schreiben config.json, beide
#   sprechen. Darum richtet dieser Installer genau EINEN Autostart-Weg
#   ein und raeumt die anderen dabei weg.
#
# Was ausdruecklich NICHT installiert wird:
#
#   tests/            Steht so in tests/README.md: "Vor einer
#                     Auslieferung an Kunden fliegt er raus."
#   comtux_2_*.py     Archiv. Der laufende Stand ist comtux_kern.py.
#   *.bak*            Sicherungen aus der Entwicklung.
#   comtux.db         Der Befehlsverlauf des Entwicklers. Auf dem
#                     Zielgeraet wird eine leere Datenbank angelegt.
#   hupen_warnung.py  Eigene Nebenprojekte, von COMTUX nicht importiert.
#   sitz_sprueche.py
#   comtux-version-sync.py   Entwicklerwerkzeug.
#
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================

set -uo pipefail

QUELL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ------------------------------------------------------------------------------
# Zielverzeichnisse — alles im Benutzerprofil, nichts unter /usr
# ------------------------------------------------------------------------------
ZIEL_DIR="${COMTUX_ZIEL:-$HOME/.local/lib/comtux}"
BIN_DIR="$HOME/.local/bin"
STARTER="$BIN_DIR/comtux"
DATEN_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/comtux"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
AUTOSTART_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
BEISEITE_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/autostart.aus"
DESKTOP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"
VENV_DIR="$ZIEL_DIR/venv"

UNIT_HAUPT="comtux.service"
UNIT_WEBUI="comtux-webui.service"
DESKTOP_DATEI="$DESKTOP_DIR/comtux.desktop"
AUTOSTART_DATEI="$AUTOSTART_DIR/comtux.desktop"

# config.json liegt NEBEN dem Programm, nicht unter ~/.config.
#
# Nicht aus Bequemlichkeit: comtux_kern.py schreibt
#   CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
# also festverdrahtet neben das Skript, ohne Umgebungsvariable. Eine
# Datei unter ~/.config/comtux/ wuerde COMTUX nie lesen. Das gehoert in
# einer kuenftigen Fassung auf XDG umgestellt; bis dahin steht es hier,
# damit niemand an der falschen Stelle sucht.
CONFIG_ZIEL="$ZIEL_DIR/config.json"

# ------------------------------------------------------------------------------
# Was ausgeliefert wird
# ------------------------------------------------------------------------------
# Pflicht — ohne diese startet COMTUX nicht.
DATEIEN_PFLICHT=(
    # Seit dem 19.10.2026: COMTUX_4.py IST das Programm, comtux_kern.py
    # der Motor dahinter. Bis dahin stand hier nur der Kern, und
    # COMTUX_4.py galt als Zugabe — eine Installation haette den
    # Starter angelegt und die Datei nicht mitgenommen.
    COMTUX_4.py              # START — die gueltige Fassung
    comtux_kern.py           # der Motor: Erkennung, Befehle, Sprache
    database.py              # SQLite-Befehlsverlauf
)
# Optional — COMTUX laeuft auch ohne, importiert sie aber, wenn da.
DATEIEN_OPTIONAL=(
    comtux_webui.py          # Browser-Monitor auf Port 7080
    comtux_ollama.py         # LLM-Parser (lokales Ollama)
    comtux_sozial.py         # Bruecke zu Sozial_Multitux
    comtux_kalender.py       # CalDAV-Termine
    comtux_logo.png          # Schriftzug (alter Pfad, siehe assets/)
    # Seit 15.10.2026 — bis dahin wurden sie NICHT mitinstalliert, und
    # eine Installation hatte die Befehle "systemupdate", "stimmgeraet"
    # und "tonhoehe analysieren" zwar in der Tabelle, aber ohne Modul
    # dahinter.
    comtux_analyse.py        # Pegel und Tonhoehe (SoX, aubio)
    comtux_tuner.py          # Stimmgeraet (HPS) und Spektrogramm
    comtux_update.py         # Systemwartung, eigenes Fenster
    comtux_whisrs.py         # whisrs-Anbindung via Unix-Socket
    comtux_whisrs_probe.py   # whisrs-Diagnose und Probe
)
# Ganze Verzeichnisse, die mitgehen.
VERZEICHNISSE=(
    assets                   # Logo rund und Schriftzug — siehe assets/HERKUNFT.md
)
# Unterlagen, die mitgehen muessen.
DATEIEN_DOKU=(
    LICENSE
    PRIVACY.md
    README.md
    CHANGELOG.md
    ollama-comtux.conf       # Beispiel, kein Eingriff — braucht root
    WHISRS_ANBINDUNG.md      # Dokumentation whisrs-Integration
)

# ------------------------------------------------------------------------------
# Farben und Helfer
# ------------------------------------------------------------------------------
TROCKEN=0

if [ -t 1 ]; then
    GR='\033[0;32m'; YE='\033[1;33m'; RE='\033[0;31m'
    CY='\033[0;36m'; BO='\033[1m';    RS='\033[0m'; DIM='\033[2m'
else
    GR=''; YE=''; RE=''; CY=''; BO=''; RS=''; DIM=''
fi

sep()  { printf '%b\n' "${CY}--------------------------------------------------------------------${RS}"; }
kopf() { printf '\n%b\n' "${BO}${CY}  $*${RS}"; }
info() { printf '  %b\n' "$*"; }
leise(){ printf '  %b\n' "${DIM}$*${RS}"; }
ok()   { if [ "$TROCKEN" -eq 1 ]; then printf '  %b\n' "${CY}○${RS} waere: $*"
         else printf '  %b\n' "${GR}✔${RS} $*"; fi; }
warn() { printf '  %b\n' "${YE}⚠${RS} $*"; }
fehl() { printf '  %b\n' "${RE}✖${RS} $*"; }

# Welche COMTUX-Prozesse laufen wirklich?
#
# "pgrep -f comtux_kern.py" allein genuegt nicht: es durchsucht die ganze
# Kommandozeile als Text und findet damit jede Shell, in deren Zeile der
# Name vorkommt — auch dieses Installationsskript, wenn es aus einer
# solchen Shell gestartet wurde. Beim Pruefen stand genau so ein Geist
# in der Liste. Derselbe Fehler steckte zuvor in
# system/tux_temp_monitor/install.sh.
#
# Darum argumentweise ueber /proc/PID/cmdline: der Dateiname muss ein
# eigenes Argument sein, nicht irgendwo im Text stehen.
# Gesucht wird nach BEIDEN Namen. Seit dem 19.10.2026 startet
# COMTUX_4.py, und comtux_kern.py wird nur noch importiert — wer allein
# nach dem Kern sucht, haelt ein laufendes COMTUX fuer beendet und
# installiert darueber. Der alte Name bleibt trotzdem drin: eine
# aeltere Installation im selben $HOME laeuft noch so.
comtux_pids() {
    local kandidat arg raus="" name
    for kandidat in $(pgrep -f "COMTUX_4.py\|comtux_kern.py" 2>/dev/null); do
        [ "$kandidat" = "$$" ] && continue
        [ -r "/proc/$kandidat/cmdline" ] || continue
        # -d '' heisst NUL als Trenner — genau so trennt /proc die
        # Argumente. "-d '\0'" waere ein Backslash als Trenner.
        while IFS= read -r -d '' arg; do
            name="$(basename "$arg")"
            if [ "$name" = "COMTUX_4.py" ] || [ "$name" = "comtux_kern.py" ]; then
                raus="$raus$kandidat "
                break
            fi
        done < "/proc/$kandidat/cmdline"
    done
    printf '%s' "$raus"
}

# Jede Veraenderung laeuft hier durch. Im Trockenlauf wird sie nur
# genannt. Wer ein Zielgeraet einrichtet, will vorher sehen, was
# passiert — besonders bei einem Programm, das ein Mikrofon belegt.
tun() {
    if [ "$TROCKEN" -eq 1 ]; then
        printf '%b\n' "  ${CY}[trocken]${RS} $*"
        return 0
    fi
    "$@"
}

darf_schreiben() {
    if [ "$TROCKEN" -eq 1 ]; then
        printf '%b\n' "  ${CY}[trocken]${RS} wuerde schreiben: $1"
        return 1
    fi
    return 0
}

# ------------------------------------------------------------------------------
# Argumente
# ------------------------------------------------------------------------------
WAHL=""
NUR_STATUS=0
MIT_WEBUI=""
MIT_VENV=1

for arg in "$@"; do
    case "$arg" in
        --autostart=systemd)     WAHL="1" ;;
        --autostart=kde)         WAHL="2" ;;
        --autostart=keine)       WAHL="3" ;;
        --status)                NUR_STATUS=1 ;;
        --trockenlauf|--dry-run) TROCKEN=1 ;;
        --webui)                 MIT_WEBUI=1 ;;
        --kein-webui)            MIT_WEBUI=0 ;;
        --ohne-venv)             MIT_VENV=0 ;;
        --ziel=*)                ZIEL_DIR="${arg#*=}"
                                 VENV_DIR="$ZIEL_DIR/venv"
                                 CONFIG_ZIEL="$ZIEL_DIR/config.json" ;;
        -h|--help)
            awk 'NR>2 && /^# ={5,}/{exit} NR>2' "${BASH_SOURCE[0]}" \
                | sed 's/^# \{0,1\}//'
            exit 0 ;;
        *)
            fehl "Unbekannte Option: $arg"
            info "Erlaubt: --autostart=systemd|kde|keine, --status,"
            info "         --trockenlauf, --webui, --kein-webui,"
            info "         --ohne-venv, --ziel=PFAD, --help"
            exit 2 ;;
    esac
done

# ==============================================================================
# Vorbedingungen
# ==============================================================================
# ------------------------------------------------------------------------------
# Fehlende Systempakete einsammeln und auf Wunsch nachinstallieren
#
# WAS: pruefe_vorbedingungen() meldet jeden Fund ueber fehlendes_paket();
#      systempakete_nachinstallieren() fragt danach EINMAL und holt alles
#      in einem Aufruf.
# WIE: Nur Namen aus der Tabelle unten kommen durch — ein Schluessel wie
#      "appindicator" wird erst dort zum echten Paketnamen der jeweiligen
#      Distribution. Was nicht in der Tabelle steht, wird verworfen und
#      gemeldet. So kann aus einer Pruefung kein beliebiger Paketname in
#      einen Aufruf mit Administratorrechten geraten.
# WARUM: Der Installer arbeitet sonst ohne root — das bleibt die Regel.
#      Diese eine Stelle ist die Ausnahme, weil ein Endnutzer sonst nach
#      der Installation von Hand nachruesten muesste (Heiko, 14.11.2026).
#      Sie fragt, sie ueberrumpelt nicht, und ein Nein laesst die
#      Installation normal weiterlaufen.
# ------------------------------------------------------------------------------
FEHLENDE_SCHLUESSEL=""

fehlendes_paket() {
    case " $FEHLENDE_SCHLUESSEL " in
        *" $1 "*) return 0 ;;
    esac
    FEHLENDE_SCHLUESSEL="$FEHLENDE_SCHLUESSEL $1"
}

# Schluessel -> Paketname je Paketverwaltung. Die einzige erlaubte Quelle
# fuer alles, was mit Administratorrechten installiert wird.
paketname() {
    case "$1:$2" in
        tk:pacman)                 echo "tk" ;;
        tk:apt)                    echo "python3-tk" ;;
        tk:dnf)                    echo "python3-tkinter" ;;
        alsa-utils:*)              echo "alsa-utils" ;;
        sox:*)                     echo "sox" ;;
        wl-clipboard:*)            echo "wl-clipboard" ;;
        ydotool:*)                 echo "ydotool" ;;
        espeak-ng:*)               echo "espeak-ng" ;;
        appindicator:pacman)       echo "libayatana-appindicator" ;;
        appindicator:apt)          echo "libayatana-appindicator3-1" ;;
        appindicator:dnf)          echo "libayatana-appindicator-gtk3" ;;
        *)                         echo "" ;;
    esac
}

systempakete_nachinstallieren() {
    [ -z "${FEHLENDE_SCHLUESSEL// /}" ] && return 0

    local verwaltung="" befehl=""
    if   command -v pacman >/dev/null 2>&1; then verwaltung="pacman"; befehl="pacman -S --needed --noconfirm"
    elif command -v apt    >/dev/null 2>&1; then verwaltung="apt";    befehl="apt install -y"
    elif command -v dnf    >/dev/null 2>&1; then verwaltung="dnf";    befehl="dnf install -y"
    else
        warn "Unbekannte Paketverwaltung — bitte von Hand nachinstallieren."
        return 0
    fi

    local pakete="" unbekannt="" name=""
    for schluessel in $FEHLENDE_SCHLUESSEL; do
        name="$(paketname "$schluessel" "$verwaltung")"
        if [ -n "$name" ]; then
            pakete="$pakete $name"
        else
            unbekannt="$unbekannt $schluessel"
        fi
    done
    [ -n "${unbekannt// /}" ] && warn "Nicht in der Tabelle, uebersprungen:$unbekannt"
    [ -z "${pakete// /}" ] && return 0

    kopf "Fehlende Systembibliotheken"
    info "Ohne sie fehlen einzelne Funktionen — Leistensymbol,"
    info "Zwischenablage, Aufnahme oder Diktat."
    leise "Nachzuinstallieren:$pakete"
    leise "Dafuer werden Administratorrechte gebraucht (sudo)."
    printf '  %b' "${YE}  Jetzt installieren? [J/n]: ${RS}"
    local antwort=""
    [ "$TROCKEN" -eq 0 ] && read -r antwort
    case "$antwort" in
        [nN]*)
            leise "Uebersprungen. Von Hand:  sudo $befehl$pakete"
            return 0
            ;;
    esac

    if [ "$TROCKEN" -eq 1 ]; then
        ok "sudo $befehl$pakete"
        return 0
    fi
    # shellcheck disable=SC2086
    if sudo $befehl $pakete; then
        ok "Systembibliotheken installiert."
    else
        warn "Installation fehlgeschlagen — COMTUX laeuft trotzdem."
        leise "Von Hand:  sudo $befehl$pakete"
    fi
}

pruefe_vorbedingungen() {
    local hart=0

    kopf "Vorbedingungen"

    # --- Quelle vollstaendig? -------------------------------------------------
    local f
    for f in "${DATEIEN_PFLICHT[@]}"; do
        if [ ! -f "$QUELL_DIR/$f" ]; then
            fehl "Pflichtdatei fehlt in der Quelle: $f"
            hart=1
        fi
    done
    [ "$hart" -eq 0 ] && ok "Alle Pflichtdateien vorhanden."

    # --- Python ---------------------------------------------------------------
    if ! command -v python3 >/dev/null 2>&1; then
        fehl "python3 fehlt."
        hart=1
    else
        local pv
        pv="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
        ok "Python $pv"
        if ! python3 -c "import tkinter" 2>/dev/null; then
            # Kein harter Abbruch: --headless laeuft ohne Fenster.
            warn "tkinter fehlt — das Fenster geht nicht, nur --headless."
            leise "Arch/CachyOS:  sudo pacman -S tk"
        fehlendes_paket tk
            leise "Debian/Ubuntu: sudo apt install python3-tk"
        else
            ok "tkinter vorhanden (Fenster moeglich)"
        fi
    fi

    # --- Ton ------------------------------------------------------------------
    local ton_ok=0
    command -v arecord >/dev/null 2>&1 && ton_ok=1
    command -v sox     >/dev/null 2>&1 && ton_ok=1
    if [ "$ton_ok" -eq 1 ]; then
        ok "Aufnahmeweg vorhanden ($(command -v arecord >/dev/null 2>&1 && echo -n 'arecord ')$(command -v sox >/dev/null 2>&1 && echo -n 'sox'))"
    else
        fehl "Weder arecord noch sox — COMTUX kann nichts aufnehmen."
        leise "Arch/CachyOS:  sudo pacman -S alsa-utils sox"
        fehlendes_paket alsa-utils
        fehlendes_paket sox
        hart=1
    fi

    # --- Sprachausgabe --------------------------------------------------------
    if command -v piper >/dev/null 2>&1; then
        ok "piper vorhanden"
        if ! ls "${XDG_DATA_HOME:-$HOME/.local/share}"/piper/*.onnx \
                >/dev/null 2>&1; then
            warn "piper hat keine Stimme — COMTUX faellt auf espeak zurueck."
            leise "Stimmen: https://github.com/rhasspy/piper/releases"
        fi
    elif command -v espeak-ng >/dev/null 2>&1 || command -v espeak >/dev/null 2>&1; then
        warn "Nur espeak — verstaendlich, aber deutlich blecherner als piper."
        leise "Schritt 5 bietet an, piper und die deutsche Stimme zu laden."
    else
        # Frueher brach die Installation hier ab. Das war richtig,
        # solange der Installer nichts dagegen tun konnte — seit
        # Schritt 5 kann er: piper und die Stimme kommen ohne
        # Administratorrechte ins Benutzerverzeichnis. Ein Abbruch
        # an dieser Stelle haette den Schritt nie erreicht und den
        # Endnutzer mit Nacharbeit sitzen lassen.
        warn "Noch keine Sprachausgabe vorhanden."
        leise "Schritt 5 laedt piper und die deutsche Stimme (ohne root)."
        # espeak-ng als Rueckfall, falls der Download in Schritt 5
        # scheitert oder abgelehnt wird. Dann spricht COMTUX wenigstens.
        fehlendes_paket espeak-ng
    fi

    # --- Optionales -----------------------------------------------------------
    if command -v wl-copy >/dev/null 2>&1; then
        ok "wl-clipboard vorhanden (Befehl 'zwischenablage kopieren')"
    else
        warn "wl-clipboard fehlt — 'zwischenablage kopieren' geht nicht."
        fehlendes_paket wl-clipboard
    fi
    # Ohne diese Bibliothek findet pystray unter Plasma/Wayland keinen
    # Weg in die Leiste. COMTUX startet trotzdem, schreibt aber einen
    # Fehlerbericht ins Terminal (gesehen auf dem Laptop, 14.11.2026).
    if ls /usr/lib/girepository-1.0/ 2>/dev/null | grep -qi "indicator"; then
        ok "AppIndicator vorhanden (Symbol in der Leiste)"
    else
        warn "AppIndicator fehlt — kein Symbol in der Leiste."
        leise "Arch/CachyOS:  sudo pacman -S libayatana-appindicator"
        fehlendes_paket appindicator
    fi
    if command -v ydotool >/dev/null 2>&1; then
        ok "ydotool vorhanden (Diktat tippen, braucht ydotool.service)"
    else
        leise "ydotool fehlt — Diktat kann dann nur angezeigt werden."
        fehlendes_paket ydotool
    fi
    if curl -sf -m 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
        ok "Ollama antwortet (LLM-Parser nutzbar)"
    else
        leise "Ollama antwortet nicht — COMTUX nutzt dann Fuzzy-Matching."
    fi

    # --- Platz ----------------------------------------------------------------
    # Das Whisper-Modell laedt COMTUX beim ersten Start selbst nach:
    # small ~480 MB, dazu die Python-Pakete im venv (~1,5 GB mit
    # faster-whisper und seinen CUDA-freien Abhaengigkeiten).
    local frei_mb
    frei_mb="$(df -Pm "$HOME" 2>/dev/null | awk 'NR==2{print $4}')"
    if [ -n "${frei_mb:-}" ] && [ "$frei_mb" -lt 3000 ]; then
        warn "Nur ${frei_mb} MB frei in \$HOME. venv und Whisper-Modell"
        leise "brauchen zusammen gut 2 GB."
    else
        ok "Platz in \$HOME: ${frei_mb:-?} MB"
    fi

    # --- Docker-Konflikt ------------------------------------------------------
    # Die README sagt es ausdruecklich: entweder Desktop ODER Docker.
    # Beide gleichzeitig heisst zwei Instanzen an einem Mikrofon, und
    # beide schreiben dieselbe config.json.
    if command -v docker >/dev/null 2>&1; then
        local laufende
        laufende="$(docker ps --filter "name=comtux" --format '{{.Names}}' \
                    2>/dev/null | tr '\n' ' ')"
        if [ -n "${laufende// /}" ]; then
            fehl "COMTUX-Container laufen bereits: $laufende"
            info "    Entweder Desktop ODER Docker — nicht beides."
            info "    Erst stoppen:  docker stop $laufende"
            hart=1
        fi
    fi

    # --- Laeuft COMTUX gerade? ------------------------------------------------
    local pids
    pids="$(comtux_pids)"
    if [ -n "${pids// /}" ]; then
        warn "COMTUX laeuft gerade (PID $pids)."
        info "    Eine Installation ueber den laufenden Prozess hinweg ist"
        info "    moeglich, aber er haelt die alten Dateien im Speicher und"
        info "    ueberschreibt beim Beenden womoeglich config.json."
        info "    Besser vorher beenden."
    fi

    return $hart
}

# ==============================================================================
# Stand anzeigen
# ==============================================================================
zeige_stand() {
    kopf "Aktueller Stand"

    if [ -d "$ZIEL_DIR" ]; then
        # Die Version der Fassung, die wirklich startet. Der Kern
        # fuehrt seine eigene (3.9.x) und bleibt der Rueckfall fuer
        # aeltere Installationen ohne COMTUX_4.py.
        local v=""
        [ -f "$ZIEL_DIR/COMTUX_4.py" ] && \
            v="$(grep -m1 '^# VERSION' "$ZIEL_DIR/COMTUX_4.py" \
                 | sed 's/.*: *//')"
        [ -z "$v" ] && [ -f "$ZIEL_DIR/comtux_kern.py" ] && \
            v="$(grep -m1 '^# VERSION' "$ZIEL_DIR/comtux_kern.py" \
                 | sed 's/.*: *//')"
        info "Installiert    : $ZIEL_DIR${v:+  (Version $v)}"
    else
        info "Installiert    : nein"
    fi

    if [ -f "$CONFIG_ZIEL" ]; then
        info "config.json    : vorhanden (bleibt unberuehrt)"
    else
        info "config.json    : noch keine"
    fi
    if [ -x "$STARTER" ]; then
        info "Starter        : $STARTER"
    else
        info "Starter        : nicht angelegt"
    fi
    if [ -d "$VENV_DIR" ]; then
        info "venv           : $VENV_DIR"
    else
        info "venv           : keines"
    fi

    local u
    for u in "$UNIT_HAUPT" "$UNIT_WEBUI"; do
        if [ -f "$UNIT_DIR/$u" ]; then
            local a="inaktiv" e="nicht enabled"
            systemctl --user is-active  --quiet "$u" 2>/dev/null && a="laeuft"
            systemctl --user is-enabled --quiet "$u" 2>/dev/null && e="enabled"
            info "$(printf '%-15s' "$u"): $e, $a"
        else
            info "$(printf '%-15s' "$u"): nicht eingerichtet"
        fi
    done

    if [ -f "$AUTOSTART_DATEI" ]; then
        info "KDE-Autostart  : vorhanden"
    else
        info "KDE-Autostart  : nicht eingerichtet"
    fi
    if [ -f "$DESKTOP_DATEI" ]; then
        info "Anwendungsmenue: Eintrag vorhanden"
    else
        info "Anwendungsmenue: kein Eintrag"
    fi

    # Genau der Fehler, der bei tux_temp_monitor passiert ist.
    if [ -f "$UNIT_DIR/$UNIT_HAUPT" ] && [ -f "$AUTOSTART_DATEI" ] \
       && systemctl --user is-enabled --quiet "$UNIT_HAUPT" 2>/dev/null; then
        warn "BEIDE Autostart-Wege aktiv — COMTUX startet doppelt."
    fi

    local pids
    pids="$(comtux_pids)"
    if [ -n "${pids// /}" ]; then
        info "Laufend        : PID $pids"
    else
        info "Laufend        : nicht"
    fi
    echo
}

# ==============================================================================
# Schritte
# ==============================================================================
verzeichnisse_anlegen() {
    kopf "1. Verzeichnisse"
    local d
    for d in "$ZIEL_DIR" "$BIN_DIR" "$DATEN_DIR" "$UNIT_DIR" \
             "$DESKTOP_DIR" "$ICON_DIR"; do
        tun mkdir -p "$d"
    done
    ok "Verzeichnisse angelegt."
    leise "Programm : $ZIEL_DIR"
    leise "Starter  : $STARTER"
    leise "Daten    : $DATEN_DIR   (Protokolle, comtux.db, Statusdatei)"
}

dateien_kopieren() {
    kopf "2. Programmdateien"
    local f
    for f in "${DATEIEN_PFLICHT[@]}"; do
        tun cp -p "$QUELL_DIR/$f" "$ZIEL_DIR/$f"
        leise "Pflicht  : $f"
    done
    for f in "${DATEIEN_OPTIONAL[@]}"; do
        if [ -f "$QUELL_DIR/$f" ]; then
            tun cp -p "$QUELL_DIR/$f" "$ZIEL_DIR/$f"
            leise "Optional : $f"
        else
            leise "Optional : $f  (nicht in der Quelle, uebersprungen)"
        fi
    done
    for f in "${DATEIEN_DOKU[@]}"; do
        if [ -f "$QUELL_DIR/$f" ]; then
            tun cp -p "$QUELL_DIR/$f" "$ZIEL_DIR/$f"
            leise "Unterlage: $f"
        fi
    done
    local d
    for d in "${VERZEICHNISSE[@]}"; do
        if [ -d "$QUELL_DIR/$d" ]; then
            tun mkdir -p "$ZIEL_DIR/$d"
            tun cp -pr "$QUELL_DIR/$d/." "$ZIEL_DIR/$d/"
            leise "Verzeichnis: $d/"
        fi
    done
    ok "Dateien kopiert."

    # Das Symbol dorthin, wo Arbeitsumgebungen es suchen.
    #
    # Genommen wird das RUNDE Logo aus assets/, nicht mehr der
    # Schriftzug. Grund: ein Symbol wird auf 22 bis 48 Pixel verkleinert
    # dargestellt, und ein 453 x 195 breiter Schriftzug ist dann ein
    # unleserlicher Strich. Das runde Logo ist 64 x 64 und dafuer
    # gemacht. Der Schriftzug bleibt fuer die Kopfzeile.
    if [ -f "$QUELL_DIR/assets/comtux_logo_rund.png" ]; then
        tun cp -p "$QUELL_DIR/assets/comtux_logo_rund.png" \
            "$ICON_DIR/comtux.png"
        ok "Symbol installiert: $ICON_DIR/comtux.png (rundes Logo)"
    elif [ -f "$QUELL_DIR/comtux_logo.png" ]; then
        tun cp -p "$QUELL_DIR/comtux_logo.png" "$ICON_DIR/comtux.png"
        ok "Symbol installiert: $ICON_DIR/comtux.png (Schriftzug)"
    fi
}

config_anlegen() {
    kopf "3. Einstellungen"
    if [ -f "$CONFIG_ZIEL" ]; then
        # NIE ueberschreiben. Darin stehen Mikrofonwahl, Wetterort,
        # Sprechtempo — alles geraetespezifisch und von Hand eingestellt.
        # Eine Neuinstallation darf das nicht wegwerfen.
        ok "config.json ist vorhanden und bleibt unveraendert."
        leise "$CONFIG_ZIEL"
    elif [ -f "$QUELL_DIR/config.json" ]; then
        tun cp -p "$QUELL_DIR/config.json" "$CONFIG_ZIEL"
        ok "config.json angelegt (Vorlage aus der Quelle)."
        warn "Vor dem ersten Start pruefen:"
        leise "audio_device_name  — welches Mikrofon"
        leise "wetter.ort         — sonst kommt das Wetter woanders her"
        leise "whisper_model      — 'small' ist der empfohlene Mittelweg"
    else
        leise "Keine Vorlage in der Quelle — COMTUX legt beim ersten Start"
        leise "eine Standard-config.json an."
    fi
}

venv_einrichten() {
    kopf "4. Python-Umgebung"
    if [ "$MIT_VENV" -eq 0 ]; then
        leise "Uebersprungen (--ohne-venv). Dann muessen faster-whisper,"
        leise "sounddevice, numpy und scipy im System-Python liegen."
        return 0
    fi
    if [ -d "$VENV_DIR" ]; then
        ok "venv ist vorhanden — nur Pakete nachziehen."
    else
        tun python3 -m venv "$VENV_DIR"
        ok "venv angelegt: $VENV_DIR"
    fi
    # Eigene Umgebung statt System-Python: faster-whisper zieht eine
    # Reihe von Paketen mit, die man einem System nicht aufdraengt.
    tun "$VENV_DIR/bin/pip" install --upgrade pip
    # customtkinter steht seit dem 19.10.2026 bei den Pflichtpaketen.
    # Bis dahin wurde es getrennt und ohne Abbruch installiert, mit der
    # Begruendung "wer nur den Sprachassistenten will, soll keine
    # Fehlermeldung bekommen, weil eine Vorschau fehlt" — das galt,
    # solange COMTUX_4.py ein Prototyp war. Jetzt IST es das Programm:
    # ohne customtkinter startet gar nichts, und die Warnung "COMTUX
    # 3.9 laeuft trotzdem" waere schlicht falsch.
    tun "$VENV_DIR/bin/pip" install \
        faster-whisper sounddevice numpy scipy pystray pillow customtkinter
    ok "Pakete installiert."
    leise "faster-whisper sounddevice numpy scipy pystray pillow customtkinter"
    leise "Das Whisper-Modell laedt COMTUX beim ersten Start selbst nach"
    leise "(small ~480 MB nach ~/.cache/huggingface)."
}

# Woher piper und die deutsche Stimme kommen.
#
# Beide Adressen am 14.11.2026 geprueft, beide antworten mit 200. Das
# Tag heisst 2023.11.14-2, NICHT v1.2.0 — 1.2.0 ist die Versionsnummer
# im Archiv, ein Tag dieses Namens gibt es nicht und der Download
# liefe in einen 404.
PIPER_URL="https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_linux_x86_64.tar.gz"
STIMME_BASIS="https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/high"
STIMME_NAME="de_DE-thorsten-high.onnx"

sprachausgabe_einrichten() {
    kopf "5. Sprachausgabe (piper)"

    local stimmen_dir="${XDG_DATA_HOME:-$HOME/.local/share}/piper"
    local piper_dir="$ZIEL_DIR/piper"
    local hat_piper=0 hat_stimme=0

    command -v piper >/dev/null 2>&1 && hat_piper=1
    [ -x "$piper_dir/piper" ] && hat_piper=1
    ls "$stimmen_dir"/*.onnx >/dev/null 2>&1 && hat_stimme=1

    if [ "$hat_piper" -eq 1 ] && [ "$hat_stimme" -eq 1 ]; then
        ok "piper und Stimme sind vorhanden — nichts zu tun."
        return 0
    fi

    if ! command -v curl >/dev/null 2>&1; then
        warn "curl fehlt — piper laesst sich nicht laden."
        leise "Arch/CachyOS:  sudo pacman -S curl"
        return 0
    fi

    # Ohne Stimme klingt COMTUX blechern, und ohne piper spricht er
    # ueber espeak. Beides laeuft ohne root: das Programm liegt neben
    # der Installation, die Stimme dort, wo COMTUX sie sucht.
    info "piper spricht deutlich natuerlicher als espeak."
    leise "Programm ~20 MB, Stimme ~110 MB, beides ohne Administratorrechte."
    leise "Quelle: github.com/rhasspy/piper und huggingface.co/rhasspy/piper-voices"
    printf '  %b' "${YE}  piper und die deutsche Stimme jetzt laden? [J/n]: ${RS}"
    local antwort=""
    [ "$TROCKEN" -eq 0 ] && read -r antwort
    case "$antwort" in
        [nN]*)
            leise "Uebersprungen. Spaeter nachholen: bash install.sh"
            return 0
            ;;
    esac

    # --- Programm ------------------------------------------------------------
    if [ "$hat_piper" -eq 0 ]; then
        local archiv="$piper_dir/piper_linux_x86_64.tar.gz"
        tun mkdir -p "$piper_dir"
        if darf_schreiben "$archiv"; then
            if curl -fL --progress-bar -o "$archiv" "$PIPER_URL"; then
                # Das Archiv bringt einen eigenen Ordner "piper/" mit.
                # --strip-components=1 legt den Inhalt direkt hierher,
                # sonst entstuende $ZIEL_DIR/piper/piper/piper.
                tar -xzf "$archiv" -C "$piper_dir" --strip-components=1
                rm -f "$archiv"
                chmod +x "$piper_dir/piper" 2>/dev/null
                # Verweis in den PATH. piper findet seine Bibliotheken
                # ueber den echten Pfad, darum genuegt ein Symlink.
                mkdir -p "$BIN_DIR"
                ln -sf "$piper_dir/piper" "$BIN_DIR/piper"
                ok "piper installiert: $piper_dir/piper"
                leise "Aufrufbar als 'piper' ueber $BIN_DIR/piper"
            else
                warn "piper konnte nicht geladen werden — COMTUX nimmt espeak."
                leise "Von Hand: $PIPER_URL"
            fi
        else
            ok "piper nach $piper_dir"
        fi
    else
        ok "piper ist schon da."
    fi

    # --- Stimme --------------------------------------------------------------
    if [ "$hat_stimme" -eq 0 ]; then
        tun mkdir -p "$stimmen_dir"
        if darf_schreiben "$stimmen_dir/$STIMME_NAME"; then
            # Die .json daneben beschreibt Abtastrate und Lautschrift.
            # Ohne sie startet piper nicht, darum beide oder keine.
            if curl -fL --progress-bar -o "$stimmen_dir/$STIMME_NAME" \
                    "$STIMME_BASIS/$STIMME_NAME" \
               && curl -fL -s -o "$stimmen_dir/$STIMME_NAME.json" \
                    "$STIMME_BASIS/$STIMME_NAME.json"; then
                ok "Stimme installiert: $stimmen_dir/$STIMME_NAME"
            else
                rm -f "$stimmen_dir/$STIMME_NAME" "$stimmen_dir/$STIMME_NAME.json"
                warn "Stimme konnte nicht geladen werden — COMTUX nimmt espeak."
                leise "Von Hand: $STIMME_BASIS/$STIMME_NAME"
            fi
        else
            ok "Stimme nach $stimmen_dir"
        fi
    else
        ok "Eine Stimme ist schon da."
    fi
}

starter_anlegen() {
    kopf "6. Starter"

    # Einen fremden Starter NICHT stillschweigend ueberschreiben.
    #
    # Auf dem Entwicklungsrechner lag hier ein Symlink vom 07.04.2026 auf
    # ein eigenes Skript, das das REPOSITORY startet (voice/venv plus
    # whisper/comtux_kern.py). Der Starter unten zeigt dagegen auf die
    # installierte Kopie. Ein Ueberschreiben haette den Befehl "comtux"
    # lautlos von "mein Arbeitsstand" auf "die Installation" umgestellt —
    # und das faellt erst auf, wenn eine Aenderung im Repo keine Wirkung
    # mehr zeigt.
    if [ -e "$STARTER" ] || [ -L "$STARTER" ]; then
        if grep -q "Angelegt von COMTUX install.sh" "$STARTER" 2>/dev/null; then
            leise "Bestehender Starter ist von diesem Installer — wird erneuert."
        else
            local ziel_alt sicherung
            ziel_alt="$(readlink -f "$STARTER" 2>/dev/null || echo "$STARTER")"
            sicherung="$STARTER.vorher_$(date +%Y-%m-%d_%H-%M-%S)"
            warn "Es gibt schon einen Starter, der nicht von hier kommt:"
            leise "$STARTER -> $ziel_alt"
            if tun mv "$STARTER" "$sicherung"; then
                ok "Beiseite gelegt: $sicherung"
            else
                fehl "Liess sich nicht sichern — Starter wird NICHT angelegt."
                return 1
            fi
        fi
    fi

    if darf_schreiben "$STARTER"; then
    cat > "$STARTER" <<EOF
#!/usr/bin/env bash
# Angelegt von COMTUX install.sh am $(date '+%d.%m.%Y %H:%M:%S')
# Startet COMTUX aus $ZIEL_DIR mit der eigenen Python-Umgebung.
set -uo pipefail
cd "$ZIEL_DIR" || exit 1
PY="$VENV_DIR/bin/python"
[ -x "\$PY" ] || PY="\$(command -v python3)"
# COMTUX_4.py ist seit dem 19.10.2026 der Start; comtux_kern.py ist
# der Motor und wird von dort importiert, nicht selbst aufgerufen.
exec "\$PY" "$ZIEL_DIR/COMTUX_4.py" "\$@"
EOF
    tun chmod +x "$STARTER"
    ok "Starter angelegt: $STARTER"
    fi
    case ":$PATH:" in
        *":$BIN_DIR:"*) ok "$BIN_DIR liegt im PATH." ;;
        *) warn "$BIN_DIR liegt NICHT im PATH — 'comtux' wird nicht gefunden."
           leise "In ~/.bashrc:  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
    esac
}

menueeintrag_anlegen() {
    kopf "7. Anwendungsmenue"
    # Stand bisher als offener Punkt in der README: "Desktop-Icon
    # (.desktop) fehlt — COMTUX taucht im Anwendungsmenue nicht auf."
    if darf_schreiben "$DESKTOP_DATEI"; then
    cat > "$DESKTOP_DATEI" <<EOF
[Desktop Entry]
# Angelegt von COMTUX install.sh am $(date '+%d.%m.%Y %H:%M:%S')
Type=Application
Name=COMTUX
GenericName=Sprachsteuerung
Comment=Sprachsteuerung fuer Linux, die sich an den Menschen anpasst
Exec=$STARTER
Icon=comtux
Terminal=false
Categories=Utility;Accessibility;AudioVideo;
Keywords=Sprache;Voice;Barrierefreiheit;Accessibility;
StartupNotify=true
EOF
    ok "Menueeintrag angelegt: $DESKTOP_DATEI"
    fi
}

# ------------------------------------------------------------------------------
# Autostart raeumen
# ------------------------------------------------------------------------------
kde_weg_raeumen() {
    # Plasma erzeugt aus jeder .desktop-Datei eine eigene Unit. Erst die
    # stoppen, sonst laeuft der Prozess bis zur naechsten Anmeldung
    # weiter und die Doppelung bleibt.
    local kde_unit="app-comtux@autostart.service"
    if systemctl --user is-active --quiet "$kde_unit" 2>/dev/null; then
        if tun systemctl --user stop "$kde_unit"; then
            ok "Plasma-Autostart-Unit gestoppt ($kde_unit)."
        else
            warn "$kde_unit liess sich nicht stoppen."
        fi
    fi
    # Auch aeltere, von Hand angelegte Eintraege mit anderem Namen.
    local d gefunden=0
    for d in "$AUTOSTART_DIR"/*comtux*.desktop; do
        [ -f "$d" ] || continue
        gefunden=1
        local name stempel
        name="$(basename "$d")"
        stempel="$(date +%Y-%m-%d_%H-%M-%S)"
        tun mkdir -p "$BEISEITE_DIR"
        # Verschieben, nicht loeschen: es ist eine Datei des Benutzers.
        if tun mv "$d" "$BEISEITE_DIR/$name.$stempel"; then
            ok "KDE-Autostart deaktiviert: $name"
            leise "liegt jetzt: $BEISEITE_DIR/$name.$stempel"
        else
            warn "$name liess sich nicht verschieben."
        fi
    done
    [ "$gefunden" -eq 0 ] && leise "Kein KDE-Autostart gefunden."
    return 0
}

systemd_weg_raeumen() {
    local u
    for u in "$UNIT_HAUPT" "$UNIT_WEBUI"; do
        [ -f "$UNIT_DIR/$u" ] || continue
        if systemctl --user is-enabled --quiet "$u" 2>/dev/null \
           || systemctl --user is-active --quiet "$u" 2>/dev/null; then
            if tun systemctl --user disable --now "$u"; then
                ok "$u gestoppt und abgeschaltet."
            else
                warn "$u liess sich nicht abschalten."
            fi
        fi
    done
    return 0
}

unit_schreiben() {
    kopf "8. systemd-Dienste"
    tun mkdir -p "$UNIT_DIR"

    if [ -f "$UNIT_DIR/$UNIT_HAUPT" ]; then
        local sicherung
        sicherung="$UNIT_DIR/$UNIT_HAUPT.bak_$(date +%Y-%m-%d_%H-%M-%S)"
        tun cp "$UNIT_DIR/$UNIT_HAUPT" "$sicherung"
        ok "Bestehende Unit gesichert: $(basename "$sicherung")"
    fi

    if darf_schreiben "$UNIT_DIR/$UNIT_HAUPT"; then
    cat > "$UNIT_DIR/$UNIT_HAUPT" <<EOF
# Angelegt von COMTUX install.sh am $(date '+%d.%m.%Y %H:%M:%S')
[Unit]
Description=COMTUX Sprachsteuerung
Documentation=file://$ZIEL_DIR/README.md

# An die grafische Sitzung gebunden, NICHT an default.target.
# COMTUX baut ein Tkinter-Fenster und ein Tray-Symbol; ohne Display
# bricht es beim Start ab. default.target feuert zu frueh.
After=graphical-session.target
PartOf=graphical-session.target
Requisite=graphical-session.target

# Kein Dauer-Neustart: haelt das Mikrofon oder die Soundkarte nicht
# her, startet COMTUX sonst alle zehn Sekunden neu und spricht jedes
# Mal den Willkommensgruss.
#
# Diese zwei Zeilen standen bis zum 15.10.2026 unter [Service] und
# waren damit WIRKUNGSLOS. systemd sagt es selbst:
#
#     systemd-analyze verify probe.service
#     Unknown key 'StartLimitIntervalSec' in section [Service], ignoring.
#
# Seit systemd 229 gehoeren sie nach [Unit]. Im alten Zustand haette
# ein Mikrofonfehler COMTUX endlos neu starten lassen — genau das, was
# hier verhindert werden sollte.
StartLimitBurst=3
StartLimitIntervalSec=120

[Service]
Type=simple
WorkingDirectory=$ZIEL_DIR
ExecStart=$STARTER
Restart=on-failure
RestartSec=10

# COMTUX schreibt jeden erkannten Satz auf die Standardausgabe. Im
# Journal wuerde damit gesprochener Text liegen — und PRIVACY.md nennt
# dafuer genau EINEN Ort: ~/.local/share/comtux/history.log. Ein zweiter,
# nicht erklaerter Ablageort waere ein Datenschutzproblem, kein Komfort.
StandardOutput=null

# Fehler bleiben sichtbar. Ohne diese Zeile erbt StandardError den Wert
# von StandardOutput — also auch null, und dann schweigt der Dienst
# selbst dann, wenn er gar nicht startet.
StandardError=journal

[Install]
WantedBy=graphical-session.target
EOF
    ok "Unit geschrieben: $UNIT_DIR/$UNIT_HAUPT"
    fi

    if [ "${MIT_WEBUI:-0}" = "1" ]; then
        if darf_schreiben "$UNIT_DIR/$UNIT_WEBUI"; then
        cat > "$UNIT_DIR/$UNIT_WEBUI" <<EOF
# Angelegt von COMTUX install.sh am $(date '+%d.%m.%Y %H:%M:%S')
[Unit]
Description=COMTUX Web-Monitor (127.0.0.1:7080)
Documentation=file://$ZIEL_DIR/PRIVACY.md
After=network.target

[Service]
Type=simple
WorkingDirectory=$ZIEL_DIR
ExecStart=$VENV_DIR/bin/python $ZIEL_DIR/comtux_webui.py
Restart=on-failure
RestartSec=10

# Lauscht nur auf 127.0.0.1 — der Monitor zeigt erkannten Sprachtext.
# tests/test_webui_bindung.py sichert das im Quellprojekt ab. Ueber
# einen Reverse Proxy nach aussen gegeben widerspricht es PRIVACY.md,
# auch mit Passwort davor.
Environment=COMTUX_WEBUI_HOST=127.0.0.1
Environment=COMTUX_WEBUI_PORT=7080
StandardOutput=null
StandardError=journal

[Install]
WantedBy=default.target
EOF
        ok "Unit geschrieben: $UNIT_DIR/$UNIT_WEBUI"
        fi
    else
        leise "Web-Monitor nicht eingerichtet (--webui schaltet ihn ein)."
    fi

    tun systemctl --user daemon-reload
}

# ------------------------------------------------------------------------------
# Autostart-Varianten
# ------------------------------------------------------------------------------
autostart_systemd() {
    unit_schreiben
    kopf "9. Autostart: systemd"
    kde_weg_raeumen
    if tun systemctl --user enable "$UNIT_HAUPT"; then
        ok "$UNIT_HAUPT eingeschaltet."
    else
        fehl "$UNIT_HAUPT liess sich nicht einschalten."
        return 1
    fi
    # enable, aber kein --now: eine Installation soll keinen Port
    # aufmachen. Der Monitor zeigt erkannten Sprachtext — das startet
    # der Mensch, nicht ein Installationsskript.
    if [ "${MIT_WEBUI:-0}" = "1" ]; then
        tun systemctl --user enable "$UNIT_WEBUI"
    fi
    # Kein --now ohne Nachfrage: COMTUX spricht beim Start und belegt
    # das Mikrofon. Das soll niemand als Nebenwirkung einer Installation
    # erleben — gefragt wird aber, damit der Endnutzer danach nicht noch
    # von Hand einen Befehl eintippen muss (Heiko, 14.11.2026).
    info "COMTUX spricht beim Start und belegt das Mikrofon."
    printf '  %b' "${YE}  Jetzt starten? [J/n]: ${RS}"
    local antwort=""
    [ "$TROCKEN" -eq 0 ] && read -r antwort
    case "$antwort" in
        [nN]*)
            leise "Nicht gestartet. Spaeter:  systemctl --user start $UNIT_HAUPT"
            return 0
            ;;
    esac

    if [ "${MIT_WEBUI:-0}" = "1" ]; then
        tun systemctl --user start "$UNIT_WEBUI"
    fi
    if tun systemctl --user start "$UNIT_HAUPT"; then
        ok "$UNIT_HAUPT gestartet."
        leise "Stand ansehen:  systemctl --user status $UNIT_HAUPT"
    else
        warn "Start fehlgeschlagen."
        leise "Ursache suchen:  journalctl --user -u $UNIT_HAUPT -n 40"
    fi
    return 0
}

autostart_kde() {
    unit_schreiben
    kopf "9. Autostart: KDE/Plasma"
    systemd_weg_raeumen
    tun mkdir -p "$AUTOSTART_DIR"
    if darf_schreiben "$AUTOSTART_DATEI"; then
    cat > "$AUTOSTART_DATEI" <<EOF
[Desktop Entry]
# Angelegt von COMTUX install.sh am $(date '+%d.%m.%Y %H:%M:%S')
Type=Application
Name=COMTUX
Comment=Sprachsteuerung — startet mit der Plasma-Sitzung
Exec=$STARTER
Icon=comtux
Terminal=false
X-KDE-AutostartScript=true
EOF
    ok "KDE-Autostart angelegt: $AUTOSTART_DATEI"
    fi
    warn "Zwei Dinge zu diesem Weg:"
    leise "- Kein Neustart, wenn COMTUX abstuerzt (systemd kann das)."
    leise "- Nur bei einer Plasma-Sitzung. Bei Anmeldung per SSH oder TTY"
    leise "  startet nichts."
    return 0
}

autostart_keiner() {
    unit_schreiben
    kopf "9. Autostart: keiner"
    systemd_weg_raeumen
    kde_weg_raeumen
    ok "Kein Autostart eingerichtet."
    leise "Starten ueber das Anwendungsmenue oder:  comtux"
    return 0
}

# ==============================================================================
# Hauptteil
# ==============================================================================
echo
sep
printf '%b\n' "${BO}${CY}  COMTUX — Installation als Benutzer${RS}"
printf '%b\n' "${CY}  Heiko Schaefer (TUXPLAYER) | https://tuxhs.de${RS}"
[ "$TROCKEN" -eq 1 ] && printf '%b\n' "${YE}  TROCKENLAUF — es wird nichts veraendert${RS}"
sep

info "Quelle : $QUELL_DIR"
info "Ziel   : $ZIEL_DIR"

zeige_stand

if [ "$NUR_STATUS" -eq 1 ]; then
    exit 0
fi

if ! pruefe_vorbedingungen; then
    echo
    fehl "Abbruch: Vorbedingungen nicht erfuellt."
    exit 1
fi
echo

# --- Web-Monitor? -------------------------------------------------------------
if [ -z "$MIT_WEBUI" ]; then
    if [ -t 0 ]; then
        printf '%b' "  ${YE}Web-Monitor auf 127.0.0.1:7080 mit einrichten? [j/N]: ${RS}"
        read -r a
        case "${a,,}" in j|ja|y|yes) MIT_WEBUI=1 ;; *) MIT_WEBUI=0 ;; esac
    else
        MIT_WEBUI=0
    fi
fi

# --- Autostart-Weg ------------------------------------------------------------
if [ -z "$WAHL" ]; then
    if [ ! -t 0 ]; then
        fehl "Keine Eingabe moeglich (kein Terminal)."
        info "    Dann mit Angabe aufrufen:"
        info "    bash install.sh --autostart=systemd"
        exit 2
    fi
    kopf "Wie soll COMTUX starten?"
    printf '%b\n' "    ${BO}1)${RS} systemd User-Service   ${GR}(empfohlen)${RS}"
    printf "       An die grafische Sitzung gebunden, Neustart bei Absturz\n"
    printf "       (hoechstens dreimal in zwei Minuten).\n\n"
    printf '%b\n' "    ${BO}2)${RS} KDE/Plasma Autostart"
    printf "       Startet mit der Plasma-Sitzung. Kein Neustart bei\n"
    printf "       Absturz, nichts bei Anmeldung ohne Plasma.\n\n"
    printf '%b\n' "    ${BO}3)${RS} Kein Autostart"
    printf "       Start ueber das Anwendungsmenue oder den Befehl 'comtux'.\n\n"
    while true; do
        printf '%b' "  ${YE}Auswahl [1-3, Enter = 1]: ${RS}"
        read -r e
        e="${e// /}"
        [ -z "$e" ] && e="1"
        case "$e" in 1|2|3) WAHL="$e"; break ;; *) warn "Bitte 1, 2 oder 3." ;; esac
    done
fi

# --- Ausfuehren ---------------------------------------------------------------
systempakete_nachinstallieren
verzeichnisse_anlegen
dateien_kopieren
config_anlegen
venv_einrichten
sprachausgabe_einrichten
starter_anlegen
menueeintrag_anlegen

case "$WAHL" in
    1) autostart_systemd ;;
    2) autostart_kde ;;
    3) autostart_keiner ;;
esac
ERGEBNIS=$?

echo
sep
zeige_stand
if [ "$ERGEBNIS" -eq 0 ]; then
    if [ "$TROCKEN" -eq 1 ]; then
        printf '%b\n' "${CY}${BO}  Trockenlauf beendet — nichts veraendert.${RS}"
    else
        printf '%b\n' "${GR}${BO}  Installation abgeschlossen.${RS}"
    fi
else
    printf '%b\n' "${RE}${BO}  Mit Fehlern beendet — siehe oben.${RS}"
fi
echo
info "Stand nachsehen :  bash install.sh --status"
info "Trockenlauf     :  bash install.sh --trockenlauf"
echo
exit "$ERGEBNIS"
