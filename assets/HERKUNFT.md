# COMTUX — Bilddateien

Hier liegen die Bilder, die COMTUX zum Starten braucht. Sie gehoeren ins
Repository und nicht in einen Zwischenspeicher — der Grund steht unten.

| Datei | Groesse | Was |
|---|---|---|
| `comtux_logo_rund.png` | 64 x 64 | Das runde Logo mit den Equalizer-Balken. Kopfzeile, Leistensymbol, Fenstersymbol. |
| `comtux_schriftzug.png` | 453 x 195 | Der Schriftzug "COMTUX — Local Voice Control \| Industry 4.0". |

## Warum sie hier liegen und nicht nur im Zwischenspeicher

Bis zum 15.10.2026 holte COMTUX sein Logo beim Start aus dem Netz:

    LOGO_URL_MAIN  = "https://tuxhs.de/wp-content/uploads/2026/02/
                      cropped-TUXPLAYER-LOGO-TUXHS-mit-50-DPI-1.png"
    LOGO_MAIN_FILE = ~/.local/share/comtux/logo_main.png

Das ist aus drei Gruenden unguenstig:

1. **Es haengt an einer Webseite.** Ist tuxhs.de nicht erreichbar, der
   Pfad umbenannt oder WordPress neu aufgesetzt, startet COMTUX ohne
   sein Gesicht.
2. **Der Zwischenspeicher ist kein Aufbewahrungsort.**
   `~/.local/share` wird von Aufraeumwerkzeugen geleert, und beim
   naechsten Benutzer ist er ohnehin leer.
3. **Es widerspricht dem Versprechen.** COMTUX wirbt mit "alles lokal,
   ohne Cloud" — und laedt dann beim Start eine Datei von einem
   Webserver.

Im Repository liegen sie versioniert, sind bei jedem `git clone` dabei
und brauchen keine Verbindung.

## Hoehere Aufloesung

`comtux_logo_rund.png` ist 64 x 64 Pixel — das ist genau die Groesse
fuer ein Leistensymbol, fuer eine Kopfzeile auf einem hochaufloesenden
Bildschirm aber knapp. Eine groessere Fassung lag am 15.10.2026 nirgends
auf diesem Rechner; gesucht wurde in ~/Bilder, ~/Dokumente und
~/Downloads.

Gibt es das Original noch (Inkscape, GIMP), gehoert es als SVG oder als
256 x 256 PNG hierher. Dann einfach ersetzen — die Namen bleiben.

## Was die Suche in der Git-Historie ergab (15.10.2026)

Gesucht wurde nach den Originalbildern der 3.x-Fassung — ueber ALLE
Branches und Tags, nicht nur im aktuellen Stand:

    git rev-list --all --objects | grep -iE '\.(png|jpg|svg|ico|gif|webp|xcf)$'

Gefunden wurden genau vier Bilder, und zwar diese:

| Datei | seit | was |
|---|---|---|
| `comtux_logo.png` | 06.04.2026 (e2d72cf) | der Schriftzug, 453 x 195 |
| `Comtux_app_Domain_*.png` | 13.10.2026 | Bildschirmfoto der Domainverwaltung |
| `Comtux_de_Domain_*.png` | 13.10.2026 | dasselbe fuer comtux.de |
| `COMTUX_Kopfzeile_Vorlage_*.svg` | 13.10.2026 | Inkscape-Vorlage |

Geprueft wurden auch die Tags `v3.6.1-winterentwicklung` und
`archiv/v2.1.67-ha-tabs` sowie die Branches `main` und
`feature/branding-v2.3.0`. Von `comtux_logo.png` gibt es in der ganzen
Geschichte **eine einzige Fassung** (Blob 3d1c864, 29446 Bytes).

**Das runde Logo mit den Equalizer-Balken war NIE im Repository.** Es
existierte ausschliesslich als heruntergeladene Kopie unter
`~/.local/share/comtux/logo_main.png` — gezogen von tuxhs.de. Es ist
also nicht "verlorengegangen", sondern war nie gesichert; haette jemand
den Zwischenspeicher geleert, waere es weg gewesen.

Genau diese Kopie liegt jetzt als `comtux_logo_rund.png` hier und ist
damit zum ersten Mal versioniert.
