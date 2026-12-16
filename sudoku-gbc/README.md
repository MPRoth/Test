# SUDOKU für den Game Boy Color

Ein Sudoku-Spiel als echte Game-Boy-Color-ROM (`build/sudoku.gbc`), geschrieben in C mit
[GBDK-2020](https://github.com/gbdk-2020/gbdk-2020). Die ROM läuft auch auf dem klassischen Game Boy
(dann in Graustufen).

## Spielen

Die fertige ROM liegt unter **`build/sudoku.gbc`**. Sie läuft in jedem Game-Boy-Emulator
(z. B. SameBoy, mGBA, BGB, Emulicious) oder auf echter Hardware über ein Flashcart.

### Steuerung

| Taste        | Funktion                                        |
|--------------|-------------------------------------------------|
| Steuerkreuz  | Feld wählen (mit Tastenwiederholung)            |
| A            | Zahlenfeld öffnen, Zahl 1–9 wählen, A setzt sie |
| B            | Zahlenfeld schließen                            |
| SELECT       | Zahl im Feld löschen                            |
| START        | Pausenmenü: Weiter / Tipp / Neues Spiel         |

Im Titelbild wählst du die Schwierigkeit (Leicht, Mittel, Schwer). SELECT zeigt die Spielregeln.

### Funktionen

- 3 Schwierigkeitsstufen mit je 40 Grundrätseln. Jedes Rätsel hat genau eine Lösung.
  - **Leicht:** 38–42 Vorgaben, nur mit "Singles" lösbar
  - **Mittel:** 30–33 Vorgaben, braucht "Hidden Singles"
  - **Schwer:** 22–28 Vorgaben, braucht "Locked Candidates" oder Paare/Tripel
- Jedes Rätsel wird beim Start zufällig umgebaut: Ziffern vertauscht, Zeilen, Spalten und
  Blöcke gemischt, eventuell gespiegelt. So entstehen Milliarden Varianten, die alle lösbar bleiben.
- Farbige Hilfen (GBC): Zeile, Spalte und Block des Cursors sind blau. Gleiche Zahlen sind gelb.
  Falsche Zahlen sind rot.
- Seitenleiste mit Spielzeit, Fehlerzähler und der Anzahl, wie oft jede Ziffer noch fehlt
  (fertige Ziffern werden grau).
- Tipp-Funktion im Pausenmenü, Soundeffekte und eine kleine Melodie beim Lösen.

## Selbst bauen

Voraussetzungen: GBDK-2020 (getestet mit 4.3.0) und Python 3.

```sh
# GBDK herunterladen (Linux)
curl -L https://github.com/gbdk-2020/gbdk-2020/releases/download/4.3.0/gbdk-linux64.tar.gz | tar xz -C ..

make GBDK_HOME=../gbdk
```

`src/tiles.c` und `src/puzzles.c` werden von den Skripten in `tools/` erzeugt:

- `tools/gen_tiles.py`: Schrift, große Ziffern (mit Scale2x geglättet), Gitterlinien, Sprites
- `tools/gen_puzzles.py`: erzeugt eindeutige Rätsel und bewertet sie mit einem
  Logik-Löser nach Schwierigkeit

## Aufbau

```
src/main.c      Spiellogik, Bildschirme, Eingabe, Ton
src/tiles.*     Grafikdaten (generiert)
src/puzzles.*   Rätseldaten (generiert)
tools/          Python-Generatoren
build/          fertige ROM
```
