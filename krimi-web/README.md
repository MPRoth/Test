# KRIMI-RASTER – Web-Fassung für iPhone, iPad und Browser

Der Logik-Krimi aus `krimi-gba/` als Web-App für Touch: **7200 Fälle** – 1800 je Stufe (Leicht, Mittel, Schwer,
Experte), darunter alle 1200 Fälle der GBA-Fassung – mit denselben Regeln und Pixel-Grafiken, aber zum Antippen
statt mit Steuerkreuz. Die Fallübersicht zeigt je 100 Fälle pro Seite.

## Spielen

- Adresse (nach dem Einschalten von GitHub Pages): **https://mproth.github.io/Test/**
- **Auf dem iPhone/iPad als App:** Die Adresse in **Safari** öffnen → Teilen-Symbol → **„Zum Home-Bildschirm“**.
  Danach startet Krimi-Raster wie eine App im Vollbild und läuft auch **offline**.
- Der Fortschritt (gelöste Fälle und der angefangene Fall) wird auf dem Gerät gespeichert.

## Bedienung

- Oben eine Person antippen, dann ein Feld: Die Person steht dort. Danach ist automatisch die nächste Person gewählt.
- Eine gesetzte Person antippen: Sie wird wieder aufgenommen.
- **Langes Drücken** oder das Werkzeug **„Kreuz setzen“**: Feld ausschließen (Notiz).
- Graue Kreuze zeigen automatisch Zeile und Spalte gesetzter Personen; doppelte Zeilen oder Spalten werden rot markiert.
- Sind alle Personen gesetzt, prüft das Spiel sofort.
- Unter dem Grundriss steht, welcher Boden zu welchem Raum gehört.
- **Einstellungen** (Startbildschirm oder „Aa ♪“ im Spiel): Schriftgröße (Normal, Groß, Sehr groß),
  Konzentrationsmusik und Töne beim Setzen.
- Die **Konzentrationsmusik** erzeugt das Spiel selbst mit der Web-Audio-Schnittstelle (ruhige Akkordflächen
  mit Hall und leisen Glockentönen). Es gibt keine Audiodateien und keine fremden Stücke, also auch keine Lizenzfrage.
  Auf dem iPhone ist sie nur bei ausgeschaltetem Stummschalter zu hören.
- Mit Tastatur: Zahlentasten 1–7 wählen eine Person.

## GitHub Pages einschalten (einmalig)

1. Im Repository **Settings → Pages** öffnen.
2. Bei **Source** „**GitHub Actions**“ wählen.
3. Der Workflow `.github/workflows/pages.yml` veröffentlicht den Ordner `krimi-web/` bei jedem Push auf `main`
   (oder von Hand unter **Actions → Krimi-Raster auf GitHub Pages → Run workflow**).

## Aufbau

- `index.html`, `style.css`, `app.js` – die App (ohne Build-Schritt, kein Framework)
- `tools/cases_web.rs` – die Fälle der Web-Fassung, erzeugt mit dem Generator der GBA-Fassung
  (`CASES_PER_LEVEL=1800 python3 ../krimi-gba/tools/gen_cases.py ../krimi-web/tools/cases_web.rs`, aus `krimi-gba/`
  aufgerufen; vorhandene Fälle bleiben erhalten), geprüft mit
  `python3 ../krimi-gba/tools/verify_cases.py ../krimi-web/tools/cases_web.rs`
- `cases.json`, `img/` – daraus erzeugt mit `python3 tools/export.py`
- `manifest.webmanifest`, `sw.js` – Home-Bildschirm-App und Offline-Speicher
  (bei Änderungen `VERSION` in `sw.js` erhöhen, damit installierte Apps die neue Fassung laden)

Lokal testen: `python3 -m http.server` im Ordner `krimi-web` und `http://localhost:8000` öffnen.
