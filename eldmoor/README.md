# ELDMOOR – Chroniken der Grenzlande

Ein kleines Fantasy-Rollenspiel mit den typischen Mechaniken eines Online-Rollenspiels –
für den **Analog Pocket** (GBA-Core bzw. GBA-Modul-Adapter) und jeden Game Boy Advance.
Geschrieben in **Rust** mit der Bibliothek [agb](https://agbrs.dev).

![Weltkarte](gfx/map_preview.png)

## Was steckt drin?

- **3 Klassen** mit je 3 Fähigkeiten und Abklingzeiten:
  - **Krieger** – viel Leben, baut im Kampf *Wut* auf (Hieb, Heldenstoß, Wirbelwind)
  - **Magier** – Fernkampf mit Mana (Frostblitz verlangsamt, Feuerball, Frostnova friert ein)
  - **Priester** – Heiliger Schlag, Heilung, Lichtwelle (Flächenschaden + Selbstheilung)
- **Tab-Targeting** wie im MMO: Ziel-Rahmen mit Lebensbalken, `L` wechselt das Ziel
- **Offene Welt** (1280×960 Pixel): das Dorf Lindhain, der Grauwald, das Nebelmoor und die alte Mine
- **6 Gegnertypen** mit Aggro-Radius, Verfolgung, Leine (sie laufen nach Hause und heilen sich) und Respawn;
  Wildeber sind neutral und greifen erst an, wenn man sie angreift
- **Boss Krogg** in der Mine mit angekündigtem Bodenstampfer – rechtzeitig ausweichen!
- **8 Quests** in einer Questreihe (töten, sammeln, erkunden) mit `!` und `?` über den Köpfen,
  Quest-Tracker am Bildschirmrand und Questlog
- **Beute**: Gold, Quest-Gegenstände, Heiltränke; **Händler** für Tränke, Waffen und Rüstungen
- **Stufen 1–10** mit Erfahrungsbalken; weniger EP für viel schwächere Gegner
- **Tod & Geist**: Wiederbelebung am Friedhof mit halbem Leben
- Andere „Abenteurer“ laufen durch die Welt, im Welt-Chat wird nach Gruppen gesucht
- **Speicherstand** (SRAM) – speichern im Menü, automatisch nach jeder abgeschlossenen Quest

Alle Namen, Figuren, Grafiken und Texte sind eigene Erfindungen.

## Steuerung

| Taste        | Funktion |
|--------------|----------|
| Steuerkreuz  | Laufen |
| **A**        | Mit Figuren sprechen / Kräuter sammeln – sonst Fähigkeit 1 |
| **B**        | Fähigkeit 2 |
| **R**        | Fähigkeit 3 |
| **L**        | Ziel wechseln (nächster Gegner in Reichweite) |
| **SELECT**   | Heiltrank trinken (stellt 50 % Leben her) |
| **START**    | Menü: Questlog / Charakter (L/R blättern, SELECT speichert) |

Fähigkeiten suchen sich automatisch das nächste Ziel, wenn keines ausgewählt ist.

## Auf dem Analog Pocket spielen

1. Den GBA-Core von *spiritualized* für openFPGA installieren (z. B. über den *Pocket Updater*).
   Der Core braucht das GBA-BIOS `gba_bios.bin` in `/Assets/gba/common/`.
2. `build/eldmoor.gba` auf die SD-Karte nach **`/Assets/gba/common/`** kopieren.
3. Auf dem Pocket: *Core → GBA → ELDMOOR* starten. Der Spielstand wird als SRAM erkannt
   und vom Core auf der SD-Karte gesichert.

Alternativ läuft die ROM auf einem Flash-Modul im GBA-Adapter des Pockets, auf einem echten
Game Boy Advance oder in Emulatoren wie mGBA.

## Selbst bauen

```sh
cargo install agb-gbafix      # einmalig
make                          # erzeugt build/eldmoor.gba
make run                      # startet die ROM in mGBA
```

Das passende Rust-Nightly (mit `rust-src`) wird durch `rust-toolchain.toml` automatisch installiert.
Grafiken und Karte werden von Python-Skripten erzeugt (`make assets`, benötigt Pillow):

- `tools/gen_world.py` – Schrift, Oberfläche, Kacheln, Weltkarte, Spawnpunkte → `gfx/tiles.png`, `src/map_data.rs`
- `tools/gen_sprites.py` – Spielfiguren, Gegner, Effekte → `gfx/sprites/`

## Aufbau des Codes

- `src/main.rs` – Spielzustände, Spieler, Gegner-KI, Kampf, Quests, Händler, Zeichnen, Ton
- `src/data.rs` – Klassen, Fähigkeiten, Gegnerwerte, Quests und alle Texte
- `src/ui.rs` – Text, Fenster, Balken und Symbole auf der Oberflächen-Ebene
- `src/map_data.rs` – erzeugte Karte (80×60 Metakacheln) und Spawnpunkte
