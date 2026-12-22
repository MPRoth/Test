# KRIMI-RASTER – ein Logik-Krimi für den Game Boy Color

Ein Logikrätsel-Spiel als Game-Boy-Color-ROM (`build/krimi.gbc`), geschrieben in C mit
[GBDK-2020](https://github.com/gbdk-2020/gbdk-2020). Es nutzt das Prinzip „Sudoku trifft Mordfall“:
Personen werden so in einen Grundriss gesetzt, dass alle Hinweise stimmen, und dann wird der Täter
überführt. Alle Fälle, Namen, Texte und Grafiken sind eigene Inhalte.

## Regeln

- Das Raster (5×5 oder 6×6) ist durch Wände in farbige Räume geteilt.
- Alle Personen (Verdächtige und das Opfer) kommen ins Raster: **genau eine pro Zeile und Spalte**.
- Auf **Stuhl, Bett und Teppich** darf man stehen, auf **Pflanze, Tisch, Regal und Fernseher** nicht.
- Jede Person hat einen oder zwei Hinweise, und alle sind wahr. „Neben“ heißt: direkt waagrecht oder
  senkrecht daneben, im selben Raum.
- **Der Täter war allein mit dem Opfer in einem Raum.** Sind alle richtig gesetzt, klagst du ihn an.

Hinweisarten: im Raum X / nicht im Raum X, saß auf einem Stuhl / lag auf einem Bett / stand auf einem
Teppich, stand auf freiem Boden, neben einem Gegenstand, in Reihe/Spalte k, allein im Raum,
im selben Raum wie Person Y.

## Steuerung

| Taste       | Funktion                                           |
|-------------|----------------------------------------------------|
| Steuerkreuz | Feld wählen                                        |
| A           | gewählte Person setzen, oder Person aufnehmen      |
| B           | Feld mit X ausschließen (Notiz)                    |
| SELECT      | nächste Person wählen (ihr Hinweis steht unten)    |
| START       | Pause: Weiter / Tipp / Neuer Fall                  |

Oben steht der Raum unter dem Cursor, rechts die Personenliste, unten der Hinweis der gewählten
Person. Sind alle Personen gesetzt, prüft das Spiel die Lösung. Ist sie richtig, wählst du den Täter.

## Fälle

- 3 Stufen mit je 150 Fällen (insgesamt 450): **Leicht** (5×5), **Mittel** (6×6), **Schwer** (6×6, mehr indirekte
  Hinweise wie „nicht im…“, „neben…“, „im selben Raum wie…“).
- Jeder Fall hat **genau eine Lösung**. Das prüft ein Löser in `tools/gen_cases.py` beim Erzeugen.
- Beim Start wird jeder Fall zufällig gedreht oder gespiegelt, die Raumnamen und die Namen der
  Verdächtigen werden neu vergeben. Dadurch sieht jeder Fall anders aus.

## Selbst bauen

Voraussetzungen: GBDK-2020 (getestet mit 4.3.0) und Python 3.

```sh
curl -L https://github.com/gbdk-2020/gbdk-2020/releases/download/4.3.0/gbdk-linux64.tar.gz | tar xz -C ..
make GBDK_HOME=../gbdk
```

- `tools/gen_cases.py` erzeugt die Fälle (Grundriss, Gegenstände, Lösung, Hinweise) nach
  `src/cases0.c` bis `src/cases2.c`. Jede Stufe liegt in einer eigenen ROM-Bank (MBC5, 64 KB).
- `tools/gen_tiles.py` erzeugt Schrift, Raum- und Möbelkacheln sowie die Figuren nach `src/tiles.c`.

Die Fallnummer steht im Pausenmenü und beim Lösen.

Die ROM läuft nur auf dem Game Boy Color (oder in einem Emulator im GBC-Modus).
