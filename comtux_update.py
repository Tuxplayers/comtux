#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT      : COMTUX — Systemaktualisierung
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de — comtux.app
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
# VERSION      : 1.0.5
# BESCHREIBUNG : Eigenes Fenster (PyQt6) zum Suchen und Einspielen von
#                Paketaktualisierungen. Erkennt Konflikte und sagt, WAS
#                das Problem ist, WARUM es auftritt und WIE es zu loesen
#                ist — statt nur die Fehlermeldung durchzureichen.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================
#
# WARUM EIN EIGENER PROZESS, NICHT NUR EIN EIGENES FENSTER
#
#   COMTUX ist Tkinter (82 tk.-Aufrufe, 0 Qt). Qt und Tk haben jeder
#   eine eigene Hauptschleife; zwei davon in EINEM Prozess vertragen
#   sich nicht — es gibt keine gemeinsame Ereigniswarteschlange, und wer
#   es trotzdem versucht, bekommt Einfrieren oder Abstuerze, die sich
#   nicht nachstellen lassen.
#
#   Dazu kommt ein handfester Grund: PyQt6 liegt hier im SYSTEM-Python,
#   COMTUX laeuft aber im venv (../venv neben dem Projektordner).
#   Aus dem venv heraus ist PyQt6 gar nicht importierbar.
#
#   Beides zeigt in dieselbe Richtung: ein eigener Prozess, gestartet mit
#   dem System-Python. Damit ist die Forderung "die Haupt-GUI niemals
#   blockieren oder zerstoeren" nicht nur erfuellt, sondern vom
#   Betriebssystem garantiert — ein Absturz hier kann COMTUX nicht
#   anfassen.
#
# WARUM NICHTS SCHREIBENDES AUS DIESEM FENSTER LAEUFT
#
#   Gesucht wird mit "checkupdates". Das synchronisiert in eine Kopie
#   der Datenbank unter /tmp und braucht KEIN root. Der naheliegende
#   Weg "pacman -Sy" waere falsch: er bringt die Paketliste auf den
#   neuesten Stand, ohne die Pakete mitzuziehen. Wer danach ein
#   einzelnes Paket installiert, holt es gegen neue Bibliotheken, die
#   noch gar nicht da sind — das ist das bekannte "partial upgrade", und
#   es zerlegt Arch-Systeme zuverlaessig.
#
#   Eingespielt wird im TERMINAL, nicht hier. Nicht aus Bequemlichkeit:
#   pacman stellt Rueckfragen ("Replace X with Y? [y/N]"), und ein
#   Fenster, das sie nicht beantworten kann, haengt. Im Terminal sieht
#   man die Frage, die Antwort und jede Zeile Ausgabe.
#
# Dieser Datei-Kopf ist Absicht: wer in einem Jahr hier hineinsieht,
# soll nicht raten muessen, warum es so und nicht anders gebaut ist.
# ==============================================================================
"""COMTUX-Systemaktualisierung — Logik und Fenster.

Der Logik-Teil (alles bis zum Abschnitt FENSTER) kommt ohne Qt aus und
ist damit pruefbar, auch wo PyQt6 fehlt — zum Beispiel im venv, in dem
die Tests laufen.
"""
import os
import re
import shutil
import subprocess
import sys

def _version_aus_kopf() -> str:
    """Liest die Version aus dem eigenen Dateikopf.

    Sie steht damit nur noch an EINER Stelle. Vorher gab es sie zweimal
    — als Kommentar im Kopf und als Konstante im Code — und gitsave
    hebt beim Commit nur den Kopf. Am 15.10.2026 sofort passiert: Kopf
    4.0.5, Code 4.0.4. Die angezeigte Version war damit um genau einen
    Commit zu alt, und zwar dauerhaft, weil der Abstand bei jedem
    weiteren Commit gleich blieb.

    Ein Test dagegen haette nicht geholfen: er laeuft VOR gitsave und
    sieht beide Werte noch gleich.
    """
    try:
        import pathlib
        t = re.search(r"^#\s*VERSION\s*:\s*(\S+)",
                      pathlib.Path(__file__).read_text(encoding="utf-8"),
                      re.M)
        return t.group(1) if t else "0.0.0"
    except OSError:
        return "0.0.0"


VERSION = _version_aus_kopf()

# ──────────────────────────────────────────────────────────────────────
# Ampel
# ──────────────────────────────────────────────────────────────────────
# Dieselben drei Zustaende wie beim Tray-Symbol von COMTUX, damit man
# nicht zwei Farblehren im Kopf behalten muss.
GRUEN = "gruen"      # alles aktuell
GELB  = "gelb"       # Aktualisierungen liegen bereit
ROT   = "rot"        # Konflikt oder Fehler — Handarbeit noetig

AMPEL_TEXT = {
    GRUEN: "System ist aktuell",
    GELB:  "Aktualisierungen verfuegbar",
    ROT:   "Konflikt — bitte ansehen",
}
AMPEL_FARBE = {GRUEN: "#00ff88", GELB: "#ff9900", ROT: "#ff4444"}


# ──────────────────────────────────────────────────────────────────────
# Sprachausgabe
# ──────────────────────────────────────────────────────────────────────
#
# Dieses Fenster laeuft in einem EIGENEN Prozess (siehe Dateikopf) und
# kann speak() von COMTUX darum nicht aufrufen — der Piper-Aufruf liegt
# im anderen Prozess, mitsamt Stimme, Sprechtempo und Vor-/Nachlauf.
#
# Statt das alles zu doppeln, wird gesagt, WAS gesprochen werden soll:
# eine Zeile auf die Standardausgabe, mit Kennung davor. COMTUX liest
# mit und spricht. Das kostet nichts, haelt die Stimme an EINER Stelle
# und bleibt verstaendlich, wenn jemand das Fenster von Hand startet —
# dann stehen die Saetze einfach im Terminal.
#
# Gelesen wird zeilenweise, darum muss jede Zeile sofort hinaus
# (flush). Ohne das sammelt Python die Ausgabe in seinem Puffer, und
# COMTUX spraeche alles auf einmal, wenn das Fenster schon zu ist.
SPRECH_KENNUNG = "SPRICH\t"

# Eine Frage, die COMTUX laut stellen und per Sprache beantworten lassen
# kann. Der Weg hin geht ueber die Standardausgabe (wie SPRICH), der Weg
# zurueck ueber die Standardeingabe: COMTUX schreibt "JA" oder "NEIN".
# Damit laesst sich das Fenster bedienen, ohne es anzusehen — der ganze
# Sinn der Sache.
FRAGE_KENNUNG   = "FRAGE\t"
ANTWORT_JA      = "JA"
ANTWORT_NEIN    = "NEIN"


def frage_stellen(satz: str) -> None:
    """Stellt eine Ja/Nein-Frage, die COMTUX vorliest und entgegennimmt."""
    satz = " ".join(str(satz or "").split())
    if satz:
        print(f"{FRAGE_KENNUNG}{satz}", flush=True)


def sprich(satz: str) -> None:
    """Bittet COMTUX, diesen Satz zu sprechen.

    Kurz halten: das hier wird vorgelesen, waehrend jemand etwas
    anderes tut. Ein Satz, kein Absatz.
    """
    satz = " ".join(str(satz or "").split())
    if satz:
        print(f"{SPRECH_KENNUNG}{satz}", flush=True)


# ──────────────────────────────────────────────────────────────────────
# Konflikt-Erkennung
# ──────────────────────────────────────────────────────────────────────
#
# Die Muster stammen NICHT aus dem Gedaechtnis, sondern aus den
# Uebersetzungsdateien des Systems:
#
#     msgunfmt /usr/share/locale/de/LC_MESSAGES/pacman.mo
#     msgunfmt /usr/share/locale/de/LC_MESSAGES/libalpm.mo
#
# Das ist wichtig, weil pacman seine Meldungen uebersetzt: auf diesem
# Rechner steht "verletzt Abhängigkeit", auf einem englischen System
# "breaks dependency". Ein Muster allein findet nur die Haelfte der
# Faelle. Beide Sprachen stehen darum nebeneinander.
#
# Eine Ausnahme gibt es: "%s and %s are in conflict" ist gar nicht
# uebersetzt und erscheint auch auf einem deutschen System englisch.

class Befund:
    """Ein erkanntes Problem — was, warum, wie.

    `befehl` ist ein Vorschlag, kein Auftrag: ausgefuehrt wird er erst
    nach ausdruecklicher Bestaetigung, und auch dann im Terminal.
    `gefahr` markiert Befehle, die Schaden anrichten koennen, wenn man
    sie unbesehen abnickt.
    """

    def __init__(self, titel, was, warum, wie, befehl="", gefahr=False,
                 gesprochen=""):
        self.titel  = titel
        self.was    = was
        self.warum  = warum
        self.wie    = wie
        self.befehl = befehl
        self.gefahr = gefahr
        # Was davon vorgelesen wird. Der Fliesstext oben ist zum LESEN
        # gedacht und waere gesprochen eine Zumutung — drei Saetze
        # Erklaerung, waehrend man auf den Bildschirm schaut. Hier steht
        # darum eine kurze Fassung, die das Paket beim Namen nennt.
        self.gesprochen = gesprochen or f"Achtung. {titel}."

    def __repr__(self):
        return f"<Befund {self.titel!r} befehl={self.befehl!r}>"


def _paket_aus(zeile: str, muster: str) -> str:
    t = re.search(muster, zeile)
    return t.group(1) if t else ""


def konflikt_analysieren(ausgabe: str) -> list:
    """Liest eine pacman-Ausgabe und erklaert, was darin schiefging.

    Rueckgabe: Liste von Befund. Leer heisst: nichts Bekanntes gefunden.
    """
    text = ausgabe or ""
    befunde = []

    # ── Dateikonflikt ─────────────────────────────────────────────────
    # "paket: /pfad/datei existiert im Dateisystem (gehört zu anderes)"
    dateien = re.findall(
        r"^([\w.+-]+):\s+(\S+)\s+(?:existiert im Dateisystem|exists in filesystem)"
        r"(?:\s*\((?:gehört zu|owned by)\s+([\w.+-]+)\))?",
        text, re.M)
    if dateien:
        paket, datei, besitzer = dateien[0]
        fremd = [d for d in dateien if d[2] and d[2] != d[0]]
        if fremd:
            p, d, b = fremd[0]
            befunde.append(Befund(
                "Dateikonflikt zwischen zwei Paketen",
                f"'{p}' will {d} anlegen, aber die Datei gehoert "
                f"bereits '{b}'.",
                "Fast immer eine Paket-Umbenennung: der Inhalt von "
                f"'{b}' ist nach '{p}' gewandert, und die alte Huelle "
                "liegt noch im System. pacman weigert sich zu Recht, "
                "fremde Dateien zu ueberschreiben.",
                f"Die alte Huelle entfernen, dann erneut aktualisieren. "
                f"-Rdd uebergeht dabei die Abhaengigkeitspruefung — "
                f"genau deshalb ist er hier noetig und genau deshalb "
                f"vorher lesen, WAS entfernt wird.",
                f"sudo pacman -Rdd {b}", gefahr=True,
                gesprochen=f"Achtung. Dateikonflikt zwischen {p} und {b}."))
        else:
            befunde.append(Befund(
                "Datei liegt schon im Dateisystem",
                f"'{paket}' will {datei} anlegen, die Datei ist aber "
                f"schon da und gehoert keinem Paket.",
                "Meist von Hand kopiert oder von einem Installer "
                "ausserhalb von pacman abgelegt. pacman verwaltet sie "
                "nicht und fasst sie darum nicht an.",
                "Die vorhandene Datei beiseitelegen (umbenennen), dann "
                "erneut aktualisieren. Loeschen erst, wenn klar ist, "
                "woher sie kommt.",
                f"sudo mv {datei} {datei}.alt",
                gesprochen=f"Eine Datei von {paket} liegt schon da."))

    # ── Verletzte Abhaengigkeit ───────────────────────────────────────
    t = re.search(
        r"(?:Installation von|installing)\s+(\S+)\s+\([^)]*\)\s+"
        r"(?:verletzt Abhängigkeit|breaks dependency)\s+[»'\"]?([^»'\"]+)"
        r"[»'\"]?,?\s*(?:benötigt von|required by)\s+(\S+)", text)
    if t:
        neu, abh, braucht = t.group(1), t.group(2).strip(), t.group(3)
        befunde.append(Befund(
            "Aktualisierung verletzt eine Abhaengigkeit",
            f"'{neu}' wuerde aktualisiert, aber '{braucht}' verlangt "
            f"weiterhin »{abh}«.",
            f"'{braucht}' ist noch nicht auf dem neuen Stand — bei "
            "Fremdpaketen (AUR) ist das der Normalfall, weil die nicht "
            "mit den offiziellen Paketen zusammen gebaut werden.",
            f"'{braucht}' neu bauen lassen. Erst wenn das nicht geht, "
            f"ueberlegen, ob es wirklich noch gebraucht wird.",
            f"paru -S {braucht}" if shutil.which("paru")
            else f"yay -S {braucht}",
            gesprochen=f"Achtung. {neu} verletzt eine Abhaengigkeit "
                       f"von {braucht}."))

    t = re.search(
        r"(?:Entfernen von|removing)\s+(\S+)\s+"
        r"(?:verletzt Abhängigkeit|breaks dependency)\s+[»'\"]?([^»'\"]+)"
        r"[»'\"]?,?\s*(?:benötigt von|required by)\s+(\S+)", text)
    if t:
        weg, abh, braucht = t.group(1), t.group(2).strip(), t.group(3)
        befunde.append(Befund(
            "Entfernen wuerde etwas anderes kaputtmachen",
            f"'{weg}' soll weg, aber '{braucht}' braucht »{abh}«.",
            "Das Paket haengt noch im System. pacman schuetzt hier vor "
            "einem halben System.",
            f"Beide zusammen entfernen — oder '{weg}' stehen lassen. "
            f"Vorher nachsehen, was '{braucht}' ist.",
            f"pacman -Qi {braucht}",
            gesprochen=f"Entfernen von {weg} wuerde {braucht} "
                       f"kaputtmachen."))

    # ── Zwei Pakete beanspruchen dasselbe ─────────────────────────────
    t = re.search(r"(\S+)\s+and\s+(\S+)\s+are in conflict", text)
    if t:
        a, b = t.group(1), t.group(2)
        befunde.append(Befund(
            "Zwei Pakete schliessen einander aus",
            f"'{a}' und '{b}' koennen nicht zusammen installiert sein.",
            "Entweder sind es zwei Fassungen desselben Programms "
            "(etwa -git gegen die normale), oder eines hat das andere "
            "abgeloest und traegt dessen Aufgabe jetzt mit.",
            f"Entscheiden, welches bleibt. In aller Regel das neue — "
            f"dann '{b}' entfernen.",
            f"sudo pacman -R {b}",
            gesprochen=f"Achtung. Paketkonflikt zwischen {a} und {b}."))

    # ── Signatur / Schluesselbund ─────────────────────────────────────
    if re.search(r"(?:Ungültiges oder beschädigtes Paket|invalid or corrupted "
                 r"package)\s*\((?:PGP-Signatur|PGP signature)\)", text) or \
       re.search(r"(?:unbekanntes Vertrauen|unknown trust|marginal trust)", text):
        befunde.append(Befund(
            "Signatur laesst sich nicht pruefen",
            "Ein Paket traegt eine Signatur, der dieser Rechner nicht "
            "vertraut.",
            "Meist ein veralteter Schluesselbund: die Entwickler haben "
            "einen neuen Schluessel, der hier noch fehlt. Seltener eine "
            "unterbrochene Uebertragung.",
            "Schluesselbund erneuern, dann erneut aktualisieren. "
            "NIEMALS die Signaturpruefung abschalten — sie ist der "
            "einzige Schutz davor, dass jemand Fremdes Pakete "
            "unterschiebt.",
            "sudo pacman -Sy archlinux-keyring && sudo pacman-key --populate",
            gesprochen="Achtung. Eine Paketsignatur laesst sich nicht "
                       "pruefen."))

    # ── Pruefsumme ────────────────────────────────────────────────────
    if re.search(r"(?:Ungültiges oder beschädigtes Paket|invalid or corrupted "
                 r"package)\s*\((?:Prüfsumme|checksum)\)", text):
        befunde.append(Befund(
            "Heruntergeladenes Paket ist beschaedigt",
            "Die Pruefsumme stimmt nicht — die Datei ist unterwegs "
            "kaputtgegangen.",
            "Abgebrochener Download oder ein Spiegelserver, der eine "
            "halbe Datei ausliefert.",
            "Den Zwischenspeicher dieses Pakets leeren und neu laden.",
            "sudo pacman -Sc",
            gesprochen="Ein heruntergeladenes Paket ist beschaedigt."))

    # ── Datenbank gesperrt ────────────────────────────────────────────
    if re.search(r"(?:Datenbank konnte nicht gesperrt werden|"
                 r"could not lock database|unable to lock database)", text):
        befunde.append(Befund(
            "Die Paketdatenbank ist gesperrt",
            "Ein anderer Vorgang haelt die Datenbank — oder hat sie "
            "beim Abbruch gesperrt zurueckgelassen.",
            "pacman laesst immer nur einen Schreiber zu. Die Sperre "
            "liegt als Datei unter /var/lib/pacman/db.lck.",
            "ZUERST nachsehen, ob wirklich nichts mehr laeuft "
            "(Octopi, pamac, ein zweites Terminal). Erst wenn nichts "
            "laeuft, die Sperrdatei entfernen — sonst zerschiesst man "
            "die Datenbank des laufenden Vorgangs.",
            "pgrep -a pacman", gefahr=True,
            gesprochen="Die Paketdatenbank ist gesperrt. Laeuft noch eine "
                       "Paketverwaltung?"))

    # ── Unaufloesbar / Abhaengigkeiten nicht erfuellbar ───────────────
    if re.search(r"(?:Nicht auflösbare Paketkonflikte gefunden|"
                 r"unresolvable package conflicts detected)", text) \
            and not befunde:
        befunde.append(Befund(
            "Pacman kommt allein nicht weiter",
            "Mehrere Pakete beanspruchen dasselbe, und pacman findet "
            "keinen Weg, der alle zufriedenstellt.",
            "Typisch nach laengerer Pause: in der Zwischenzeit wurden "
            "Pakete zusammengelegt oder umbenannt.",
            "Im Terminal aktualisieren und die Rueckfragen von pacman "
            "LESEN — dort steht, welches Paket ersetzt werden soll.",
            "sudo pacman -Syu",
            gesprochen="Achtung. Nicht aufloesbare Paketkonflikte."))

    if re.search(r"(?:Kann Abhängigkeiten nicht erfüllen|"
                 r"could not satisfy dependencies)", text) and not befunde:
        befunde.append(Befund(
            "Eine Abhaengigkeit fehlt",
            "Ein Paket verlangt etwas, das in keinem eingeschalteten "
            "Depot zu finden ist.",
            "Entweder ist das Paket aus dem AUR und sein Unterbau fehlt, "
            "oder ein Depot ist in /etc/pacman.conf abgeschaltet.",
            "Nachsehen, welches Paket fehlt, und woher es kommen soll.",
            "pacman -Ss ",
            gesprochen="Eine Abhaengigkeit fehlt."))

    return befunde


# ──────────────────────────────────────────────────────────────────────
# Lesende Abfragen
# ──────────────────────────────────────────────────────────────────────

def werkzeug_fehlt() -> str:
    """'' wenn alles da ist, sonst ein Satz, was fehlt."""
    if not shutil.which("pacman"):
        return ("Dieses Modul ist fuer Arch-artige Systeme (pacman). "
                "Auf diesem Rechner gibt es kein pacman.")
    if not shutil.which("checkupdates"):
        return ("'checkupdates' fehlt — es gehoert zum Paket "
                "pacman-contrib. Ohne das muesste zum Suchen die "
                "Datenbank mit root-Rechten angefasst werden, und genau "
                "das soll dieses Fenster nicht tun.\n\n"
                "Nachinstallieren: sudo pacman -S pacman-contrib")
    return ""


def updates_suchen(zeitgrenze: int = 180) -> tuple:
    """Sucht Aktualisierungen. -> (ampel, liste, meldung).

    Laeuft ueber 'checkupdates': synchronisiert in eine Kopie der
    Datenbank unter /tmp, braucht KEIN root und kann kein halbes
    System erzeugen.

    Rueckgabecodes von checkupdates:
        0  es gibt Aktualisierungen
        1  ein Fehler
        2  nichts zu tun
    """
    fehlt = werkzeug_fehlt()
    if fehlt:
        return ROT, [], fehlt
    try:
        r = subprocess.run(["checkupdates"], capture_output=True, text=True,
                           timeout=zeitgrenze)
    except subprocess.TimeoutExpired:
        return ROT, [], (f"Die Suche hat laenger als {zeitgrenze} Sekunden "
                         f"gebraucht und wurde abgebrochen. Meist ein "
                         f"Spiegelserver, der nicht antwortet.")
    except OSError as e:
        return ROT, [], f"checkupdates liess sich nicht starten: {e}"

    zeilen = [z.strip() for z in (r.stdout or "").splitlines() if z.strip()]
    if r.returncode == 2 or (r.returncode == 0 and not zeilen):
        return GRUEN, [], "Alle Pakete sind auf dem neuesten Stand."
    if r.returncode not in (0, 2):
        meldung = (r.stderr or r.stdout or "").strip()
        befunde = konflikt_analysieren(meldung)
        return ROT, [], meldung or "checkupdates meldete einen Fehler."
    return GELB, zeilen, f"{len(zeilen)} Aktualisierung(en) bereit."


def paket_zeile_zerlegen(zeile: str) -> tuple:
    """'ark 26.08.1-1.1 -> 26.08.2-2.1' -> ('ark', '26.08.1-1.1', '26.08.2-2.1')"""
    t = re.match(r"^(\S+)\s+(\S+)\s+->\s+(\S+)$", zeile.strip())
    return (t.group(1), t.group(2), t.group(3)) if t else (zeile.strip(), "", "")


# ──────────────────────────────────────────────────────────────────────
# Paketquellen
# ──────────────────────────────────────────────────────────────────────
#
# Drei Quellen, drei verschiedene Rechte — das ist der Grund, warum sie
# nicht einfach hintereinander laufen koennen:
#
#   pacman    braucht root. Laeuft ueber sudo mit dem Passwort von unten.
#   paru/yay  duerfen NICHT als root laufen und weigern sich auch. Sie
#             rufen sudo selbst auf. Das geht ohne zweite Passwortfrage,
#             weil die sudo-Sitzung vom pacman-Lauf noch gilt (sudo
#             merkt sich die Bestaetigung einige Minuten lang).
#   flatpak   braucht fuer die Pakete des Benutzers gar kein root. Nur
#             systemweit installierte verlangen eine Bestaetigung ueber
#             polkit — die stellt das System selbst.
#
# Darum wird gefragt, statt alles stillschweigend mitzunehmen: ein
# AUR-Durchlauf baut unter Umstaenden minutenlang Pakete neu, und wer
# nur schnell die Sicherheitsaktualisierungen wollte, sitzt dann da.

AUR_HELFER = ("paru", "yay")


def verfuegbare_quellen() -> dict:
    """Welche Paketverwaltungen gibt es auf diesem Rechner?

    -> {"pacman": True, "aur": "paru"|"", "flatpak": True, "flatpaks": 45}
    """
    quellen = {"pacman": bool(shutil.which("pacman")), "aur": "",
               "flatpak": bool(shutil.which("flatpak")), "flatpaks": 0}
    for helfer in AUR_HELFER:
        if shutil.which(helfer):
            quellen["aur"] = helfer
            break
    if quellen["flatpak"]:
        try:
            r = subprocess.run(["flatpak", "list", "--columns=application"],
                               capture_output=True, text=True, timeout=30)
            quellen["flatpaks"] = len(
                [z for z in (r.stdout or "").splitlines() if z.strip()])
        except (OSError, subprocess.TimeoutExpired):
            pass
    return quellen


def zusatzquellen_frage(quellen: dict) -> str:
    """Der Satz, der gefragt wird — oder '' wenn es nichts zu fragen gibt."""
    teile = []
    if quellen.get("aur"):
        teile.append(f"AUR-Pakete ueber {quellen['aur']}")
    if quellen.get("flatpak"):
        anzahl = quellen.get("flatpaks") or 0
        teile.append(f"Flatpaks{f' ({anzahl})' if anzahl else ''}")
    if not teile:
        return ""
    return "Moechtest du auch " + " sowie ".join(teile) + " aktualisieren?"


def zusatzbefehle(quellen: dict) -> list:
    """Die zusaetzlichen Laeufe. -> [(beschriftung, befehl), ...]"""
    laeufe = []
    if quellen.get("aur"):
        laeufe.append((f"AUR ({quellen['aur']})",
                       [quellen["aur"], "-Sua", "--noconfirm"]))
    if quellen.get("flatpak"):
        laeufe.append(("Flatpak", ["flatpak", "update", "-y"]))
    return laeufe


def ablauf_bauen(quellen: dict, mit_zusatz: bool) -> list:
    """Der komplette Ablauf. -> [(beschriftung, befehl, braucht_sudo), ...]

    HERKUNFT: Heikos eigener Befehl aus ~/.bashrc, Zeile 309, Modul
    "[Rh-Lvl5] TUX-SYSTEM-MAINTENANCE" vom 25.03.2026:

        alias system-update="paru -Syu && flatpak update -y
          && flatpak uninstall --unused -y
          && sudo rm -rf /var/cache/pacman/pkg/download-*
          && sudo paccache -r"

    Drei Dinge daraus sind uebernommen, weil sie richtig sind und mir
    beim ersten Entwurf gefehlt haben:

      1. "paru -Syu" macht pacman UND AUR in einem Zug — paru ist eine
         Huelle um pacman. Ich hatte beides getrennt ("pacman -Syu",
         danach "paru -Sua"). Das Ergebnis ist dasselbe, aber der
         Umweg laedt die Paketliste zweimal und kann dazwischen einen
         halben Stand erzeugen, wenn der erste Lauf scheitert.
      2. "flatpak uninstall --unused" raeumt Laufzeitumgebungen weg,
         die kein Programm mehr braucht. Die sammeln sich sonst an;
         eine einzelne wiegt schnell ein Gigabyte.
      3. Das Aufraeumen des Paketzwischenspeichers. Hier lagen am
         15.10.2026 6,9 GB. "paccache -r" behaelt die letzten drei
         Fassungen je Paket — damit bleibt der Rueckweg offen, falls
         eine Aktualisierung etwas kaputtmacht.

    Das "&&" der Vorlage heisst: beim ersten Fehler ist Schluss. Das
    gilt hier auch, und aus demselben Grund — nach einem Fehlschlag
    weiterzubauen bringt nichts, weil die naechsten Schritte gegen
    Bibliotheken bauen, die gerade nicht aktualisiert werden konnten.

    Abweichung von der Vorlage, bewusst: "--noconfirm". Die braucht es,
    weil hier kein Terminal mitlaeuft, in dem jemand "Replace X with Y?"
    beantworten koennte. Wer die Fragen selbst beantworten will, nimmt
    "Im Terminal oeffnen" — dort laeuft der Befehl ohne diesen Schalter.
    """
    ablauf = []

    # 1. Systempakete (und AUR, wenn paru/yay das uebernimmt)
    helfer = quellen.get("aur") or ""
    if mit_zusatz and helfer:
        ablauf.append((f"System und AUR ({helfer})",
                       [helfer, "-Syu", "--noconfirm"], False))
    elif quellen.get("pacman"):
        ablauf.append(("Systempakete (pacman)",
                       ["pacman", "-Syu", "--noconfirm"], True))

    # 2. Flatpak — aktualisieren und aufraeumen
    if mit_zusatz and quellen.get("flatpak"):
        ablauf.append(("Flatpak aktualisieren",
                       ["flatpak", "update", "-y"], False))
        ablauf.append(("Flatpak aufraeumen",
                       ["flatpak", "uninstall", "--unused", "-y"], False))

    # 3. Zwischenspeicher aufraeumen — immer, auch ohne Zusatzquellen.
    #    Halbe Downloads sind nie zu gebrauchen, und paccache laesst die
    #    letzten drei Fassungen stehen.
    ablauf.append(("Abgebrochene Downloads entfernen",
                   ["bash", "-c",
                    "rm -rf /var/cache/pacman/pkg/download-*"], True))
    if shutil.which("paccache"):
        ablauf.append(("Alte Paketdateien aufraeumen",
                       ["paccache", "-r"], True))
    return ablauf


def ablauf_als_text(ablauf: list) -> str:
    """Der Ablauf, wie man ihn im Terminal eintippen wuerde."""
    teile = []
    for _name, befehl, sudo_noetig in ablauf:
        zeile = " ".join(befehl)
        if befehl[:2] == ["bash", "-c"]:
            zeile = befehl[2]
        teile.append(("sudo " if sudo_noetig else "") + zeile)
    return " && ".join(teile)


# ──────────────────────────────────────────────────────────────────────
# Administratorrechte
# ──────────────────────────────────────────────────────────────────────
#
# WARUM ES DIESEN WEG UEBERHAUPT GIBT
#
#   Normalerweise gehoert ein Passwort in das Fenster, das das System
#   selbst stellt (polkit) oder in ein sichtbares Terminal. Hier gibt es
#   trotzdem ein eigenes Feld, und zwar aus einem Grund: wer den
#   Bildschirm nicht sehen kann, erfaehrt sonst nie, dass irgendwo eine
#   Passwortfrage wartet. Das Terminal geht hinter anderen Fenstern auf,
#   der Mauszeiger blinkt, und nichts sagt etwas. COMTUX kann es sagen —
#   aber nur, wenn es weiss, dass gefragt wird.
#
# VIER REGELN, DIE HIER NICHT VERHANDELBAR SIND
#
#   1. Das Passwort geht ueber die STANDARDEINGABE, nie als Argument.
#      Argumente stehen in /proc/<pid>/cmdline und sind fuer jeden
#      Benutzer am Rechner lesbar — ein Passwort in argv ist ein
#      Passwort in der Zeitung.
#   2. Es wird nie gesprochen, nie gedruckt, nie protokolliert und
#      landet in keinem Fenstertext. sprich() bekommt in dieser Datei
#      ausschliesslich festen Wortlaut, nie eine Variable mit Eingabe.
#   3. Es wird nach Gebrauch ueberschrieben und fallengelassen, nicht
#      in einem Feld aufbewahrt.
#   4. Nach drei Fehlversuchen ist Schluss, und es geht ins Terminal.
#      Ein Fenster, das unbegrenzt weiterfragt, ist eine Einladung zum
#      Durchprobieren.

SUDO_FRAGE   = ("System-Update gestartet. "
                "Bitte gib dein Administrator-Passwort ein.")
SUDO_OK      = "Passwort akzeptiert. Aktualisiere Pakete."
SUDO_FALSCH  = "Passwort falsch. Bitte erneut versuchen."
SUDO_VERSUCHE = 3


def sudo_offen() -> bool:
    """Laeuft schon eine gueltige sudo-Sitzung? Dann keine Frage noetig.

    "sudo -n -v" prueft nur und fragt nichts (-n = non-interactive).
    Spart die Passwortfrage, wenn eben erst eine beantwortet wurde.
    """
    if not shutil.which("sudo"):
        return False
    try:
        r = subprocess.run(["sudo", "-n", "-v"],
                           capture_output=True, timeout=10)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def sudo_pruefen(passwort: str) -> bool:
    """Stimmt dieses Passwort? -> True/False. Fuehrt NICHTS aus.

    "-S" liest das Passwort von der Standardeingabe, "-p ''" unterdrueckt
    die Eingabeaufforderung (sie wuerde sonst in der Fehlerausgabe
    landen), "-v" erneuert nur die Sitzung, ohne einen Befehl zu starten.

    Das Passwort kommt ueber stdin herein und verlaesst diese Funktion
    nicht: weder Rueckgabewert noch Meldung enthalten es.
    """
    if not shutil.which("sudo"):
        return False
    try:
        r = subprocess.run(["sudo", "-S", "-k", "-p", "", "-v"],
                           input=(passwort or "") + "\n",
                           capture_output=True, text=True, timeout=30)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
    finally:
        # Nicht als Beweis fuer Sicherheit zu verstehen — Python-Strings
        # sind unveraenderlich, der Inhalt kann noch im Speicher liegen.
        # Es sorgt aber dafuer, dass die Variable hier nicht weiterlebt
        # und versehentlich irgendwo landet.
        passwort = ""
        del passwort


def sudo_lauf(befehl: list, passwort: str = "", zeitgrenze: int = 3600):
    """Startet `befehl` mit Administratorrechten und gibt Zeilen zurueck.

    Rueckgabe: ein Erzeuger (Generator) von Ausgabezeilen. Der Aufrufer
    liest sie in einem eigenen Faden — darum blockiert hier nichts.

    `passwort` wird einmal auf die Standardeingabe geschrieben und
    danach fallengelassen. Es taucht in keiner zurueckgegebenen Zeile
    auf: sudo gibt es nicht aus, und "-p ''" verhindert die
    Eingabeaufforderung.
    """
    aufruf = ["sudo", "-S", "-p", "", *befehl]
    try:
        lauf = subprocess.Popen(aufruf, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True,
                                bufsize=1)
    except OSError as e:
        yield f"Konnte nicht starten: {e}"
        return
    try:
        if lauf.stdin:
            lauf.stdin.write((passwort or "") + "\n")
            lauf.stdin.flush()
            lauf.stdin.close()
    except (BrokenPipeError, OSError):
        pass
    passwort = ""
    del passwort

    try:
        for zeile in lauf.stdout:
            yield zeile.rstrip("\n")
    finally:
        try:
            lauf.stdout.close()
        except Exception:
            pass
        try:
            lauf.wait(timeout=zeitgrenze)
        except subprocess.TimeoutExpired:
            lauf.kill()
    yield f"__ENDE__{lauf.returncode}"


# ──────────────────────────────────────────────────────────────────────
# Uebergabe ans Terminal
# ──────────────────────────────────────────────────────────────────────
#
# Eingespielt wird dort, nicht hier — siehe Dateikopf. Gesucht wird der
# Terminal-Emulator, den es auf diesem Rechner wirklich gibt; die Reihe
# beginnt mit dem von KDE, weil das hier die Arbeitsumgebung ist.
TERMINALS = [
    ("konsole",   ["-e", "bash", "-c"]),
    ("alacritty", ["-e", "bash", "-c"]),
    ("kitty",     ["bash", "-c"]),
    ("gnome-terminal", ["--", "bash", "-c"]),
    ("xfce4-terminal", ["-x", "bash", "-c"]),
    ("xterm",     ["-e", "bash", "-c"]),
]


def terminal_aufruf(befehl: str) -> list:
    """Baut den Aufruf, der `befehl` in einem sichtbaren Terminal zeigt.

    Leere Liste heisst: kein Terminal gefunden.

    Nach dem Befehl bleibt das Fenster offen ("read"). Ohne das schliesst
    es sich in dem Moment, in dem pacman fertig ist — samt der Zeile, die
    man lesen wollte.
    """
    for name, vor in TERMINALS:
        if shutil.which(name):
            return [name, *vor,
                    f"{befehl}; echo; "
                    f"echo '--- fertig. Fenster schliessen mit Enter ---'; "
                    f"read -r _"]
    return []


def im_terminal(befehl: str) -> tuple:
    """Startet `befehl` in einem Terminal. -> (geklappt, meldung)."""
    aufruf = terminal_aufruf(befehl)
    if not aufruf:
        return False, ("Kein Terminal gefunden (konsole, alacritty, kitty, "
                       "gnome-terminal, xfce4-terminal, xterm). Bitte den "
                       "Befehl von Hand ausfuehren:\n\n" + befehl)
    try:
        subprocess.Popen(aufruf, start_new_session=True)
        return True, f"Im Terminal gestartet: {befehl}"
    except OSError as e:
        return False, f"Terminal liess sich nicht starten: {e}"


# ──────────────────────────────────────────────────────────────────────
# Stand fuer COMTUX — ohne Qt, ohne Fenster
# ──────────────────────────────────────────────────────────────────────

def ampel_kurz(zeitgrenze: int = 60) -> tuple:
    """Fuer die Anzeige in COMTUX. -> (ampel, kurztext).

    Absichtlich knapp: das hier haengt an keinem Fenster und soll den
    Erkennungs-Loop nicht aufhalten.
    """
    ampel, liste, meldung = updates_suchen(zeitgrenze)
    if ampel == GELB:
        return ampel, f"{len(liste)} Aktualisierung(en) verfuegbar"
    if ampel == ROT:
        return ampel, meldung.splitlines()[0][:70] if meldung else "Fehler"
    return ampel, AMPEL_TEXT[GRUEN]


# ══════════════════════════════════════════════════════════════════════
# FENSTER — ab hier wird Qt gebraucht
# ══════════════════════════════════════════════════════════════════════

def _qt_laden():
    """Qt erst hier importieren, damit der Logik-Teil ohne es auskommt."""
    from PyQt6.QtCore import Qt, QThread, pyqtSignal
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
        QLineEdit, QListWidget, QMainWindow, QMessageBox, QPushButton,
        QTextEdit, QVBoxLayout, QWidget)
    return locals()


# Farben wie im Hauptfenster von COMTUX — siehe TUX_* in comtux_kern.py.
# Keine Schrift unter 11 pt und kein Grau auf Grau: der Standard gilt
# hier genauso, auch wenn das Fenster aus einer anderen Werkzeugkiste
# kommt.
STIL = """
QMainWindow, QWidget { background: #0a0a0a; color: #e8e8e8; }
QLabel { color: #e8e8e8; font-size: 11pt; }
QLabel#kopf { font-size: 15pt; font-weight: bold; color: #00ffcc; }
QLabel#ampel { font-size: 13pt; font-weight: bold; }
QListWidget, QTextEdit {
    background: #1a1a1a; color: #e8e8e8; border: 1px solid #16343a;
    font-size: 11pt;
}
QPushButton {
    background: #16343a; color: #e8e8e8; border: 1px solid #00ffcc;
    padding: 8px 14px; font-size: 11pt;
}
QPushButton:hover  { background: #1d464e; }
QPushButton:disabled { color: #777777; border-color: #333333; }
QPushButton#gefahr { border-color: #ff9900; }
"""


def fenster_starten() -> int:
    """Baut das Fenster und laeuft, bis es geschlossen wird."""
    q = _qt_laden()
    Qt, QThread, pyqtSignal = q["Qt"], q["QThread"], q["pyqtSignal"]
    QApplication, QMainWindow = q["QApplication"], q["QMainWindow"]
    QWidget, QVBoxLayout, QHBoxLayout = (q["QWidget"], q["QVBoxLayout"],
                                         q["QHBoxLayout"])
    QLabel, QListWidget, QTextEdit = (q["QLabel"], q["QListWidget"],
                                      q["QTextEdit"])
    QPushButton, QMessageBox = q["QPushButton"], q["QMessageBox"]
    QDialog, QDialogButtonBox = q["QDialog"], q["QDialogButtonBox"]
    QLineEdit = q["QLineEdit"]

    class PasswortFrage(QDialog):
        """Fragt das Administrator-Passwort — maskiert und barrierefrei.

        Barrierefrei heisst hier konkret: COMTUX sagt, dass gefragt
        wird. Ohne das merkt jemand, der den Bildschirm nicht sieht,
        ueberhaupt nicht, dass das Update auf eine Eingabe wartet.

        Das Feld steht auf EchoMode.Password — auf dem Bildschirm
        erscheinen nur Punkte. Was eingetippt wurde, verlaesst diesen
        Dialog ausschliesslich ueber wert(), geht von dort direkt in
        die Standardeingabe von sudo und wird nirgends sonst abgelegt.
        """

        def __init__(self, eltern=None, versuch=1):
            super().__init__(eltern)
            self.setWindowTitle("Administrator-Passwort")
            self.setMinimumWidth(460)
            self.setStyleSheet(STIL)
            senk = QVBoxLayout(self)
            senk.setContentsMargins(16, 16, 16, 16)
            senk.setSpacing(10)

            if versuch == 1:
                kopf = ("Fuer die Aktualisierung werden "
                        "Administratorrechte gebraucht.")
            else:
                kopf = (f"Passwort falsch. Versuch {versuch} von "
                        f"{SUDO_VERSUCHE}.")
            marke = QLabel(kopf)
            marke.setWordWrap(True)
            senk.addWidget(marke)

            self.feld = QLineEdit()
            self.feld.setEchoMode(QLineEdit.EchoMode.Password)
            self.feld.setPlaceholderText("Passwort")
            # Fuer Vorleseprogramme: der Name steht am Feld, nicht nur
            # als Platzhalter — Platzhalter werden oft nicht vorgelesen.
            self.feld.setAccessibleName("Administrator-Passwort")
            self.feld.setAccessibleDescription(
                "Eingabe wird verdeckt dargestellt und nicht gespeichert.")
            senk.addWidget(self.feld)

            hinweis = QLabel("Die Eingabe wird verdeckt, nicht gespeichert "
                             "und nicht vorgelesen.")
            hinweis.setStyleSheet("color: #c8c8c8; font-size: 11pt;")
            hinweis.setWordWrap(True)
            senk.addWidget(hinweis)

            knoepfe = QDialogButtonBox(
                QDialogButtonBox.StandardButton.Ok
                | QDialogButtonBox.StandardButton.Cancel)
            knoepfe.accepted.connect(self.accept)
            knoepfe.rejected.connect(self.reject)
            senk.addWidget(knoepfe)
            self.feld.setFocus()

        def wert(self) -> str:
            return self.feld.text()

        def leeren(self) -> None:
            """Feld ueberschreiben und leeren, sobald es gelesen wurde."""
            self.feld.setText("x" * 64)
            self.feld.clear()

    class Sucher(QThread):
        """Sucht im Hintergrund.

        Ohne eigenen Faden steht das Fenster waehrend der Suche still —
        'checkupdates' redet mit Spiegelservern und braucht je nach
        Leitung etliche Sekunden. Ein Fenster, das in dieser Zeit nicht
        auf Klicks reagiert, sieht abgestuerzt aus.
        """
        fertig = pyqtSignal(str, list, str)

        def run(self):
            ampel, liste, meldung = updates_suchen()
            self.fertig.emit(ampel, liste, meldung)

    class Pruefer(QThread):
        """Prueft das Passwort im Hintergrund.

        Eigener Faden, weil sudo bei falschem Passwort absichtlich ein
        paar Sekunden wartet (Schutz gegen Durchprobieren). Im
        Hauptfaden waere das Fenster in dieser Zeit eingefroren.
        """
        fertig = pyqtSignal(bool)

        def __init__(self, passwort):
            super().__init__()
            self._pw = passwort

        def run(self):
            ok = sudo_pruefen(self._pw)
            self._pw = ""
            self.fertig.emit(ok)

    class Einspieler(QThread):
        """Spielt die Aktualisierungen ein und meldet jede Zeile.

        Die Ausgabe laeuft zeilenweise ins Fenster, damit man sieht,
        dass etwas passiert — und damit Konflikte auffallen, waehrend
        sie entstehen, nicht erst am Ende.
        """
        zeile_da = pyqtSignal(str)
        fertig   = pyqtSignal(int, str)

        def __init__(self, passwort, ablauf=None):
            super().__init__()
            self._pw = passwort
            self._ablauf = list(ablauf or [])

        def run(self):
            gesammelt = []
            code = 0
            for name, befehl, braucht_sudo in self._ablauf:
                self.zeile_da.emit(f"\n── {name} ──")
                if braucht_sudo:
                    # Ueber sudo, mit dem bestaetigten Passwort.
                    for z in sudo_lauf(befehl, self._pw):
                        if z.startswith("__ENDE__"):
                            try:
                                code = int(z[len("__ENDE__"):])
                            except ValueError:
                                code = -1
                            break
                        gesammelt.append(z)
                        self.zeile_da.emit(z)
                else:
                    # Als Benutzer. paru und yay WEIGERN sich als root
                    # zu laufen — sie bauen fremden Quelltext, und das
                    # gehoert nicht in eine root-Sitzung. Ihr eigenes
                    # sudo fragt nicht noch einmal: die Bestaetigung von
                    # oben gilt einige Minuten.
                    try:
                        lauf = subprocess.Popen(
                            befehl, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1)
                    except OSError as e:
                        self.zeile_da.emit(f"{name} liess sich nicht "
                                           f"starten: {e}")
                        code = -1
                        break
                    for z in lauf.stdout:
                        z = z.rstrip("\n")
                        gesammelt.append(z)
                        self.zeile_da.emit(z)
                    lauf.wait()
                    code = lauf.returncode

                if code != 0:
                    # Wie das "&&" in Heikos Vorlage: beim ersten Fehler
                    # ist Schluss. Weiterzubauen haette keinen Sinn.
                    self.zeile_da.emit(
                        f"\n'{name}' endete mit Code {code} — abgebrochen.")
                    break
            self._pw = ""
            self.fertig.emit(code, "\n".join(gesammelt))

    class Fenster(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle(f"COMTUX — Systemaktualisierung {VERSION}")
            self.resize(880, 620)
            self.setStyleSheet(STIL)
            self._sucher = None
            self._befunde = []

            mitte = QWidget()
            self.setCentralWidget(mitte)
            senkrecht = QVBoxLayout(mitte)
            senkrecht.setContentsMargins(16, 16, 16, 16)
            senkrecht.setSpacing(10)

            kopf = QLabel("Systemaktualisierung")
            kopf.setObjectName("kopf")
            senkrecht.addWidget(kopf)

            self.ampel = QLabel("Noch nicht gesucht.")
            self.ampel.setObjectName("ampel")
            senkrecht.addWidget(self.ampel)

            self.liste = QListWidget()
            senkrecht.addWidget(self.liste, 3)

            self.text = QTextEdit()
            self.text.setReadOnly(True)
            senkrecht.addWidget(self.text, 2)

            knopfreihe = QHBoxLayout()
            self.b_suchen = QPushButton("Nach Aktualisierungen suchen")
            self.b_suchen.clicked.connect(self.suchen)
            knopfreihe.addWidget(self.b_suchen)

            self.b_einspielen = QPushButton("Aktualisierungen einspielen")
            self.b_einspielen.setObjectName("gefahr")
            self.b_einspielen.setEnabled(False)
            self.b_einspielen.clicked.connect(self.einspielen)
            knopfreihe.addWidget(self.b_einspielen)

            self.b_terminal = QPushButton("Im Terminal oeffnen")
            self.b_terminal.clicked.connect(self._terminal_weg)
            knopfreihe.addWidget(self.b_terminal)
            knopfreihe.addStretch(1)
            senkrecht.addLayout(knopfreihe)

            self.loesung = QHBoxLayout()
            senkrecht.addLayout(self.loesung)

            self.setze_ampel(GELB, "Noch nicht gesucht.")
            sprich("Systemupdate geoeffnet.")
            self.text.setPlainText(
                "Gesucht wird mit 'checkupdates' — das braucht keine "
                "Administratorrechte und kann das System nicht in einen "
                "halben Stand bringen.\n\n"
                "Eingespielt wird im Terminal, damit die Rueckfragen von "
                "pacman sichtbar sind und beantwortet werden koennen.")

        # ── Anzeige ──────────────────────────────────────────────────
        def setze_ampel(self, ampel, text=""):
            punkt = {GRUEN: "●", GELB: "●", ROT: "●"}[ampel]
            self.ampel.setText(f"{punkt}  {text or AMPEL_TEXT[ampel]}")
            self.ampel.setStyleSheet(f"color: {AMPEL_FARBE[ampel]};")

        def _loesungen_leeren(self):
            while self.loesung.count():
                p = self.loesung.takeAt(0)
                if p.widget():
                    p.widget().deleteLater()

        # ── Suchen ───────────────────────────────────────────────────
        def suchen(self):
            self.b_suchen.setEnabled(False)
            self.b_einspielen.setEnabled(False)
            self._loesungen_leeren()
            self.liste.clear()
            self.setze_ampel(GELB, "Suche laeuft ...")
            self.text.setPlainText("Frage die Paketquellen ab ...")
            self._sucher = Sucher()
            self._sucher.fertig.connect(self.gefunden)
            self._sucher.start()

        def gefunden(self, ampel, liste, meldung):
            self.b_suchen.setEnabled(True)
            # Ein Satz zum Ergebnis. Bei GELB die Zahl, weil genau die
            # den Unterschied macht zwischen "schnell mitnehmen" und
            # "dafuer brauche ich einen Moment".
            if ampel == GRUEN:
                sprich("Das System ist aktuell.")
            elif ampel == GELB:
                sprich(f"{len(liste)} Aktualisierungen verfuegbar.")
            else:
                sprich("Achtung. Bei der Suche gab es ein Problem.")
            self.liste.clear()
            for z in liste:
                name, alt, neu = paket_zeile_zerlegen(z)
                self.liste.addItem(f"{name:28} {alt}  →  {neu}"
                                   if alt else name)
            self.setze_ampel(ampel, AMPEL_TEXT[ampel])
            self.text.setPlainText(meldung)
            self.b_einspielen.setEnabled(ampel == GELB and bool(liste))
            if ampel == ROT:
                self.befunde_zeigen(konflikt_analysieren(meldung))

        # ── Konflikte erklaeren ──────────────────────────────────────
        def befunde_zeigen(self, befunde):
            self._befunde = befunde
            self._loesungen_leeren()
            # Hoechstens zwei vorlesen: wer fuenf Konflikte hat, ist
            # mit einer Litanei nicht geholfen — das steht im Fenster.
            for b in befunde[:2]:
                sprich(b.gesprochen)
            if len(befunde) > 2:
                sprich(f"Und {len(befunde) - 2} weitere im Fenster.")
            if not befunde:
                self.text.append(
                    "\n\nDieses Problem kennt COMTUX nicht. Der Wortlaut "
                    "oben hilft bei der Suche weiter; 'Im Terminal "
                    "oeffnen' zeigt die ganze Ausgabe.")
                return
            teile = []
            for b in befunde:
                teile.append(
                    f"━━ {b.titel} ━━\n\n"
                    f"WAS:   {b.was}\n\n"
                    f"WARUM: {b.warum}\n\n"
                    f"WIE:   {b.wie}")
                if b.befehl:
                    teile[-1] += f"\n\nBefehl: {b.befehl}"
            self.text.setPlainText("\n\n\n".join(teile))

            for b in befunde:
                if not b.befehl:
                    continue
                k = QPushButton(("⚠ " if b.gefahr else "") + b.befehl)
                if b.gefahr:
                    k.setObjectName("gefahr")
                k.clicked.connect(
                    lambda _=False, bb=b: self._uebergeben(
                        bb.befehl, gefahr=bb.gefahr))
                self.loesung.addWidget(k)
            self.loesung.addStretch(1)

        # ── Ausfuehren: nur nach ausdruecklicher Zustimmung ───────────
        def _uebergeben(self, befehl, frage=True, gefahr=False):
            if frage:
                hinweis = ""
                if gefahr:
                    hinweis = ("\n\nACHTUNG: Dieser Befehl kann Schaden "
                               "anrichten, wenn er im falschen Moment "
                               "laeuft. Bitte vorher lesen, was er "
                               "entfernt.")
                antwort = QMessageBox.question(
                    self, "Wirklich ausfuehren?",
                    f"Dieser Befehl wird in einem Terminal gestartet:\n\n"
                    f"    {befehl}\n{hinweis}\n\nDort fragt das System "
                    f"nach deinem Passwort, und du siehst jede Zeile der "
                    f"Ausgabe.",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if antwort != QMessageBox.StandardButton.Yes:
                    self.text.append("\n\nAbgebrochen — nichts ausgefuehrt.")
                    return
            geklappt, meldung = im_terminal(befehl)
            self.text.append(f"\n\n{meldung}")
            if geklappt:
                # Wichtig genug zum Sagen: das Terminal kann hinter
                # anderen Fenstern aufgehen, und dort wartet gleich eine
                # Passwortfrage.
                sprich("Der Befehl laeuft jetzt im Terminal. "
                       "Dort wird nach dem Passwort gefragt.")
            else:
                sprich("Es wurde kein Terminal gefunden.")
                self.setze_ampel(ROT, "Terminal nicht gefunden")

        def _terminal_weg(self):
            """Derselbe Ablauf im Terminal — dort OHNE --noconfirm.

            Im Terminal sitzt jemand davor, der die Rueckfragen von
            pacman beantworten kann. Dann ist --noconfirm nicht nur
            unnoetig, sondern falsch: es wuerde die Entscheidung
            wegnehmen.
            """
            quellen = verfuegbare_quellen()
            ablauf = ablauf_bauen(quellen, True)
            befehl = ablauf_als_text(ablauf).replace(" --noconfirm", "")
            self._uebergeben(befehl, frage=False)

        # ── Einspielen mit Sprachfuehrung ────────────────────────────
        def einspielen(self):
            """Fragt nach, holt das Passwort, spielt ein — alles gesagt.

            Die Rueckfrage nennt --noconfirm beim Namen. Der Schalter ist
            noetig, weil hier kein Terminal mitlaeuft, in dem jemand
            "Replace X with Y? [y/N]" beantworten koennte — pacman
            bliebe sonst stehen und das Fenster waere scheinbar haengen.
            Er bedeutet aber auch: pacman nimmt bei jeder Rueckfrage die
            Vorgabe. Wer das nicht will, nimmt "Im Terminal oeffnen"; da
            steht jede Frage und man antwortet selbst.
            """
            antwort = QMessageBox.question(
                self, "Aktualisierungen einspielen?",
                "Es wird ausgefuehrt:\n\n"
                "    sudo pacman -Syu --noconfirm\n\n"
                "--noconfirm heisst: pacman stellt keine Rueckfragen und "
                "nimmt ueberall die Vorgabe. Das ist noetig, weil hier "
                "kein Terminal mitlaeuft, in dem du antworten koenntest.\n\n"
                "Willst du die Fragen selbst beantworten, nimm "
                "'Im Terminal oeffnen'.",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if antwort != QMessageBox.StandardButton.Yes:
                self.text.append("\n\nAbgebrochen — nichts ausgefuehrt.")
                return

            self._quellen_fragen()

        def _quellen_fragen(self):
            """Sollen AUR und Flatpak mit? Zu beantworten per Knopf ODER
            per Sprache — darum geht die Frage auch an COMTUX hinaus."""
            quellen = verfuegbare_quellen()
            satz = zusatzquellen_frage(quellen)
            if not satz:
                self._mit_zusatz = False
                self._ablauf = ablauf_bauen(quellen, False)
                self._weiter_zum_passwort()
                return
            # Dieselbe Frage sichtbar und hoerbar. Die gesprochene geht
            # ueber FRAGE, nicht ueber SPRICH: COMTUX hoert danach auf
            # ein Ja oder Nein und schickt es zurueck.
            frage_stellen(satz)
            kasten = QMessageBox(self)
            kasten.setWindowTitle("Weitere Paketquellen?")
            kasten.setText(satz)
            kasten.setInformativeText(
                "Ja  — zusaetzlich " + ", ".join(
                    n for n, _ in zusatzbefehle(quellen)) + "\n"
                "Nein — nur die Systempakete (pacman)\n\n"
                "Du kannst auch einfach \"ja\" oder \"nein\" sagen.")
            kasten.setStyleSheet(STIL)
            ja = kasten.addButton("Ja", QMessageBox.ButtonRole.YesRole)
            nein = kasten.addButton("Nein", QMessageBox.ButtonRole.NoRole)
            kasten.setDefaultButton(nein)
            self._frage_kasten = kasten
            self._frage_quellen = quellen

            # Kommt die Antwort per Sprache, schliesst COMTUX den Kasten
            # von aussen — siehe stimme_hoeren().
            kasten.exec()
            mit = kasten.clickedButton() is ja
            self._frage_kasten = None
            self._mit_zusatz = mit
            self._ablauf = ablauf_bauen(quellen, mit)
            if mit:
                sprich("Gut. AUR und Flatpaks kommen mit.")
            else:
                sprich("Gut. Nur die Systempakete.")
            self.text.append("\n\nAblauf:\n    "
                             + ablauf_als_text(self._ablauf))
            self._weiter_zum_passwort()

        def sprachantwort(self, ja: bool):
            """Von COMTUX hereingereicht: gesprochenes Ja oder Nein."""
            kasten = getattr(self, "_frage_kasten", None)
            if kasten is None:
                return
            for knopf in kasten.buttons():
                passt = (kasten.buttonRole(knopf)
                         == (QMessageBox.ButtonRole.YesRole if ja
                             else QMessageBox.ButtonRole.NoRole))
                if passt:
                    knopf.click()
                    return

        def _weiter_zum_passwort(self):
            if sudo_offen():
                # Es laeuft schon eine gueltige Sitzung: nicht noch
                # einmal fragen, aber trotzdem sagen, was passiert.
                sprich("Administratorrechte liegen vor. "
                       "Aktualisiere System, AUR und Flatpaks."
                       if getattr(self, "_mit_zusatz", False)
                       else "Administratorrechte liegen vor. "
                            "Aktualisiere Pakete.")
                self._einspielen_starten("")
                return

            sprich(SUDO_FRAGE)
            self._passwort_holen(versuch=1)

        def _passwort_holen(self, versuch):
            if versuch > SUDO_VERSUCHE:
                sprich("Dreimal falsch. Ich gebe an das Terminal ab.")
                self.text.append(
                    f"\n\n{SUDO_VERSUCHE} Fehlversuche — abgebrochen. "
                    f"Im Terminal fragt das System selbst nach dem "
                    f"Passwort.")
                self.setze_ampel(ROT, "Passwort nicht bestaetigt")
                return
            dialog = PasswortFrage(self, versuch)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                dialog.leeren()
                sprich("Abgebrochen.")
                self.text.append("\n\nAbgebrochen — nichts ausgefuehrt.")
                return
            pw = dialog.wert()
            dialog.leeren()
            self.b_einspielen.setEnabled(False)
            self.text.append("\n\nPruefe die Berechtigung ...")
            self._pruefer = Pruefer(pw)
            # pw wandert in den Faden und wird hier fallengelassen; ab
            # jetzt gibt es im Fenster keinen Verweis mehr darauf.
            self._pruefer.fertig.connect(
                lambda ok, p=pw, v=versuch: self._geprueft(ok, p, v))
            self._pruefer.start()
            del pw

        def _geprueft(self, ok, pw, versuch):
            if not ok:
                sprich(SUDO_FALSCH)
                self.b_einspielen.setEnabled(True)
                self._passwort_holen(versuch + 1)
                return
            sprich("Passwort akzeptiert. Aktualisiere System, AUR und "
                   "Flatpaks." if getattr(self, "_mit_zusatz", False)
                   else SUDO_OK)
            self._einspielen_starten(pw)

        def _einspielen_starten(self, pw):
            self.setze_ampel(GELB, "Aktualisierung laeuft ...")
            self.text.append("\n\nAktualisierung laeuft. Bitte warten ...")
            self.b_suchen.setEnabled(False)
            self.b_einspielen.setEnabled(False)
            self._einspieler = Einspieler(pw, getattr(self, "_ablauf", []))
            self._einspieler.zeile_da.connect(self._lauf_zeile)
            self._einspieler.fertig.connect(self._lauf_fertig)
            self._einspieler.start()

        def _lauf_zeile(self, zeile):
            self.text.append(zeile)

        def _lauf_fertig(self, code, ganze_ausgabe):
            self.b_suchen.setEnabled(True)
            if code == 0:
                self.setze_ampel(GRUEN, "Aktualisierung abgeschlossen")
                sprich("Update erfolgreich abgeschlossen.")
                self.liste.clear()
                return
            # Fehlgeschlagen: jetzt lohnt die Analyse erst recht.
            self.setze_ampel(ROT, "Aktualisierung fehlgeschlagen")
            befunde = konflikt_analysieren(ganze_ausgabe)
            if befunde:
                self.befunde_zeigen(befunde)
            else:
                sprich("Die Aktualisierung ist fehlgeschlagen.")
                self.text.append(
                    f"\n\npacman endete mit Code {code}. Der Wortlaut "
                    f"steht oben.")
            self.b_einspielen.setEnabled(True)

    class StimmeHoeren(QThread):
        """Liest JA/NEIN, das COMTUX auf die Standardeingabe schreibt.

        Eigener Faden, weil Lesen von stdin blockiert, bis eine Zeile
        kommt — im Hauptfaden stuende das Fenster still. Laeuft das
        Modul von Hand im Terminal, passiert hier einfach nichts.
        """
        antwort = pyqtSignal(bool)

        def run(self):
            try:
                for zeile in sys.stdin:
                    wort = zeile.strip().upper()
                    if wort == ANTWORT_JA:
                        self.antwort.emit(True)
                    elif wort == ANTWORT_NEIN:
                        self.antwort.emit(False)
            except (OSError, ValueError):
                return

    app = QApplication(sys.argv)
    f = Fenster()
    f.show()
    _stimme = StimmeHoeren()
    _stimme.antwort.connect(f.sprachantwort)
    _stimme.daemon = True
    _stimme.start()
    # Gleich beim Oeffnen suchen: wer das Fenster aufmacht, will den
    # Stand sehen und nicht erst einen Knopf suchen.
    f.suchen()
    return app.exec()


def main() -> int:
    if "--ampel" in sys.argv:
        # Fuer COMTUX: nur den Stand ausgeben, ohne Fenster.
        ampel, text = ampel_kurz()
        print(f"{ampel}\t{text}")
        return 0 if ampel != ROT else 1
    try:
        return fenster_starten()
    except ImportError:
        print("PyQt6 fehlt. Nachinstallieren mit:\n"
              "    sudo pacman -S python-pyqt6", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
