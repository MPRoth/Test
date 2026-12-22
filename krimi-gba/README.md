# KRIMI-RASTER – Logik-Krimi für den Game Boy Advance

Die GBA-Fassung von Krimi-Raster, geschrieben in **Rust** mit [agb](https://agbrs.dev).
Läuft auf dem **Analog Pocket** (openFPGA-GBA-Core oder GBA-Modul-Adapter), auf jedem
Game Boy Advance und in Emulatoren. Die ROM liegt unter `build/krimi.gba`.

Prinzip „Sudoku trifft Mordfall“: Alle Personen werden so in den Grundriss gesetzt, dass alle
Hinweise stimmen – dann ist der Täter überführt. Alle Fälle, Namen, Texte und Grafiken sind eigene Inhalte.

## Regeln

- Das Raster (5×5, 6×6 oder 7×7) ist durch Wände in Räume geteilt; jeder Raum hat seinen eigenen Boden.
- Alle Personen (Verdächtige und das Opfer) kommen ins Raster: **genau eine pro Zeile und Spalte**.
- Auf **Stuhl, Bett und Teppich** darf man stehen, auf **Pflanze, Tisch, Regal und Fernseher** nicht.
- In den Außenwänden gibt es **Fenster**. Wer „an einem Fenster stand“, stand auf dem Feld direkt davor.
- „Neben“ heißt: direkt waagrecht oder senkrecht daneben, im selben Raum.
- **Der Täter war allein mit dem Opfer in einem Raum.** Stehen alle Personen richtig, ist der Fall gelöst.

Hinweisarten: im Raum X / nicht im Raum X, saß auf einem Stuhl / lag auf einem Bett / stand auf einem
Teppich, stand auf freiem Boden, neben einem Gegenstand, an einem / an keinem Fenster, allein im Raum,
im selben Raum wie Person Y.

Es gibt **keine Reihen- oder Spaltenhinweise**. Beim **Opfer** steht nur „War mit dem Täter allein im Raum.“ –
sein Platz ergibt sich allein aus den Hinweisen der anderen Personen. Kein Hinweis nennt das Opfer.

## Steuerung

| Taste       | Funktion |
|-------------|----------|
| Steuerkreuz | Feld wählen |
| A           | gewählte Person setzen – oder eine gesetzte Person wieder aufnehmen |
| B           | Feld durchstreichen (Notiz) |
| **L / R**   | vorherige / nächste Person (ihre Hinweise stehen rechts) |
| START       | Pause: Weiter, Tipp, Regeln, Fall neu beginnen, Zur Fallübersicht |

Rechts stehen der Raum unter dem Cursor, alle Personen (Haken = gesetzt) und die Hinweise der gewählten Person.

- In Zeile und Spalte jeder gesetzten Person erscheinen automatisch **graue Kreuze**.
- Stehen zwei Personen in derselben Zeile oder Spalte, bekommen sie einen **roten Rahmen**, und rechts oben steht ein Hinweis.
- Sind alle Personen gesetzt, prüft das Spiel sofort: Bei Erfolg kommt der Lösungsbildschirm,
  sonst ein Hinweis, dass noch etwas nicht stimmt.

## Fälle und Fortschritt

- 4 Stufen mit je **300 Fällen** (insgesamt 1200): **Leicht** (5×5), **Mittel** (6×6), **Schwer** (6×6, mehr indirekte Hinweise)
  und **Experte** (7×7 mit 7 Personen, bis zu drei Hinweise je Person, kleinere Felder).
- Nach der Wahl der Stufe erscheinen die Fälle als **Kacheln 1 bis 300** (sechs Seiten zu je 50, L/R blättert).
  Gelöste Fälle sind grün mit **Haken**; der Cursor steht automatisch auf dem **ersten noch ungelösten** Fall.
- Die Fälle sind innerhalb einer Stufe **aufsteigend nach Schwierigkeit** sortiert. Nach einem gelösten
  Fall geht es mit „A: nächster Fall“ beim nächsten ungelösten weiter.
- Der Fortschritt wird im **Speicher (SRAM)** des Moduls bzw. vom Pocket-Core auf der SD-Karte gesichert.
  Jeder Fall hat eine feste Nummer (`id`), unter der „gelöst“ gespeichert wird. Kommen neue Fälle hinzu,
  bleibt der Fortschritt erhalten; Spielstände älterer Fassungen werden automatisch übernommen.
- Jeder Fall hat **genau eine Lösung**. Das prüft der Generator und zusätzlich ein unabhängiger Prüfer
  (`tools/verify_cases.py`).

## Auf dem Analog Pocket spielen

1. Den GBA-Core für openFPGA installieren (z. B. über den *Pocket Updater*). Er braucht das GBA-BIOS
   `gba_bios.bin` in `/Assets/gba/common/`.
2. `build/krimi.gba` auf die SD-Karte nach **`/Assets/gba/common/`** kopieren.
3. Auf dem Pocket den GBA-Core starten und *krimi* wählen.

## Selbst bauen

```sh
cargo install agb-gbafix      # einmalig
make                          # erzeugt build/krimi.gba
make assets                   # Grafiken und Fälle neu erzeugen (Python 3 + Pillow)
python3 tools/verify_cases.py # alle Fälle unabhängig prüfen
```

Das passende Rust-Nightly (mit `rust-src`) wird durch `rust-toolchain.toml` automatisch installiert.

- `src/main.rs` – Bildschirme, Spiellogik, Zeichnen, Speichern, Ton
- `src/texts.rs` – Namen, Räume, Hinweistexte, Regeln
- `src/cases.rs` – erzeugte Fälle (`tools/gen_cases.py`; vorhandene Fälle bleiben beim Neuerzeugen erhalten,
  es werden nur fehlende ergänzt – für mehr Fälle `CASES_PER_LEVEL` erhöhen)
- `src/gfx_ids.rs`, `gfx/` – erzeugte Grafiken (`tools/gen_gfx.py`)

Schrift: *Ark Pixel* von TakWolf, SIL Open Font License 1.1 (`gfx/font/OFL.txt`).
