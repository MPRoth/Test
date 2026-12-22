//! KRIMI-RASTER - ein Logik-Krimi fuer den Game Boy Advance / Analog Pocket.
//!
//! Alle Personen werden so in den Grundriss gesetzt, dass alle Hinweise stimmen
//! (eine Person pro Zeile und Spalte). Der Taeter war allein mit dem Opfer in einem Raum.
#![no_std]
#![no_main]

extern crate alloc;

mod cases;
mod gfx_ids;
mod texts;

use agb::{
    display::{
        GraphicsFrame, Priority, Rgb15,
        font::{AlignmentKind, Font, Layout, LayoutSettings, RegularBackgroundTextRenderer},
        object::{Object, Sprite},
        tiled::{RegularBackground, RegularBackgroundSize, TileFormat, TileSetting},
    },
    include_aseprite, include_background_gfx, include_font,
    input::{Button, ButtonController},
    save::SaveSlotManager,
};
use alloc::format;
use alloc::string::String;
use alloc::vec::Vec;
use serde::{Deserialize, Serialize};

use cases::{CASES, CASES_PER_LEVEL, MAX_ID, NLEVELS};
use gfx_ids::*;
use texts::*;

include_background_gfx!(mod bg, TILES => "gfx/tiles.png");

include_aseprite!(mod spr,
    "gfx/sprites/chair.png", "gfx/sprites/bed.png", "gfx/sprites/carpet.png", "gfx/sprites/plant.png",
    "gfx/sprites/table.png", "gfx/sprites/shelf.png", "gfx/sprites/tv.png",
    "gfx/sprites/person0.png", "gfx/sprites/person1.png", "gfx/sprites/person2.png",
    "gfx/sprites/person3.png", "gfx/sprites/person4.png", "gfx/sprites/person5.png", "gfx/sprites/person6.png",
    "gfx/sprites/letter_a.png", "gfx/sprites/letter_b.png", "gfx/sprites/letter_c.png",
    "gfx/sprites/letter_d.png", "gfx/sprites/letter_e.png", "gfx/sprites/letter_f.png",
    "gfx/sprites/letter_g.png", "gfx/sprites/letter_h.png", "gfx/sprites/letter_i.png",
    "gfx/sprites/letter_j.png", "gfx/sprites/letter_k.png", "gfx/sprites/letter_l.png",
    "gfx/sprites/letter_m.png", "gfx/sprites/letter_n.png",
    "gfx/sprites/xmark.png", "gfx/sprites/cursor.png", "gfx/sprites/cursor2.png",
    "gfx/sprites/selframe.png", "gfx/sprites/check.png",
    "gfx/sprites/xauto.png", "gfx/sprites/conflict.png", "gfx/sprites/arrow.png",
    "gfx/sprites/cursor2_s.png", "gfx/sprites/conflict_s.png",
);

static FONT: Font = include_font!("gfx/font/ark-pixel-10px-proportional-latin.ttf", 10);

/// Ein Kriminalfall (erzeugt von tools/gen_cases.py).
pub struct Case {
    /// feste Fallnummer, unter der der Fortschritt gespeichert wird
    pub id: u16,
    pub n: u8,
    /// Raum (Bits 0-2) | Gegenstand << 3, zeilenweise
    pub cells: [u8; MAXC],
    /// Fenster in den Aussenwaenden: oben, unten, links, rechts (ein Bit pro Feld)
    pub win: [u8; 4],
    /// Raumtyp je Raum (Index in ROOM_NAMES)
    pub rooms: [u8; 6],
    /// Name je Person (Index in NAMES); die letzte Person ist das Opfer
    pub names: [u8; MAXN],
    /// Loesung: Feld je Person
    pub sol: [u8; MAXN],
    pub murderer: u8,
    /// bis zu drei Hinweise je Person: (Typ, Parameter)
    pub clues: [[(u8, u8); 3]; MAXN],
}

// Gegenstaende
const NONE: u8 = 0;
const CHAIR: u8 = 1;
const BED: u8 = 2;
const CARPET: u8 = 3;

// Hinweistypen
const C_NONE: u8 = 0;
const C_ROOM: u8 = 1;
const C_NOTROOM: u8 = 2;
const C_ON: u8 = 3;
const C_BESIDE: u8 = 4;
const C_ALONE: u8 = 5;
const C_WITH: u8 = 6;
const C_FLOOR: u8 = 7;
const C_WINDOW: u8 = 8;
const C_NOWINDOW: u8 = 9;

/// groesstes Raster (Experte 7x7)
const MAXN: usize = 7;
const MAXC: usize = MAXN * MAXN;
const TEXT_PAL: u8 = 15;
// Farbindizes der Schrift-Palette
const WHITE: u8 = 1;
const SHADOW: u8 = 2;
const GOLD: u8 = 3;
const GREY: u8 = 4;
const RED: u8 = 5;
const GREEN: u8 = 6;

const SAVE_MAGIC: [u8; 32] = *b"krimi-raster-gba-save-v1________";
const SAVE_MARKER: u32 = 0x4B52_4933; // "KRI3"
const SAVE_MARKER_V2: u32 = 0x4B52_4932; // "KRI2"
const SAVE_WORDS: usize = MAX_ID.div_ceil(32);

/// Speicherstand: ein Bit je fester Fallnummer (id), so bleibt der Fortschritt erhalten,
/// wenn Faelle hinzukommen.
#[derive(Clone, Serialize, Deserialize)]
struct SaveData {
    marker: u32,
    solved: [Vec<u32>; NLEVELS],
}

/// Speicherstand vor der Stufe Experte (drei Stufen).
#[derive(Clone, Serialize, Deserialize)]
struct SaveDataV2 {
    marker: u32,
    solved: [Vec<u32>; 3],
}

/// Alter Speicherstand (100 Faelle je Stufe, ein Bit je Listenplatz = id).
#[derive(Clone, Serialize, Deserialize)]
struct SaveDataV1 {
    solved: [[u8; 13]; 3],
}

fn load_progress(save: &mut SaveSlotManager) -> Option<[Vec<u32>; NLEVELS]> {
    if let Ok(d) = save.read::<SaveData>(0) {
        if d.marker == SAVE_MARKER {
            return Some(d.solved);
        }
    }
    let mut solved: [Vec<u32>; NLEVELS] = core::array::from_fn(|_| alloc::vec![0; SAVE_WORDS]);
    if let Ok(d) = save.read::<SaveDataV2>(0) {
        if d.marker == SAVE_MARKER_V2 {
            for (lvl, v) in d.solved.into_iter().enumerate() {
                solved[lvl] = v;
            }
            return Some(solved);
        }
    }
    let old = save.read::<SaveDataV1>(0).ok()?;
    for (lvl, bytes) in old.solved.iter().enumerate() {
        solved[lvl] = (0..SAVE_WORDS)
            .map(|w| (0..4).map(|b| (*bytes.get(w * 4 + b).unwrap_or(&0) as u32) << (8 * b)).fold(0, |a, v| a | v))
            .collect();
    }
    Some(solved)
}

// ------------------------------------------------------------------ Text auf dem Hintergrund
struct Text {
    renderers: Vec<RegularBackgroundTextRenderer>,
}

impl Text {
    fn new() -> Self {
        Text { renderers: Vec::new() }
    }

    fn clear(&mut self, bg: &mut RegularBackground) {
        self.renderers.clear();
        for y in 0..32 {
            for x in 0..32 {
                bg.set_tile((x, y), &bg::TILES.tiles, TileSetting::BLANK);
            }
        }
    }

    fn print(&mut self, bg: &mut RegularBackground, x: i32, y: i32, width: i32, s: &str, colour: u8, align: AlignmentKind) {
        let mut r = RegularBackgroundTextRenderer::new((x, y), TEXT_PAL);
        let mut layout = Layout::new(
            s,
            &FONT,
            &LayoutSettings::new()
                .with_max_line_length(width)
                .with_palette_index(colour)
                .with_drop_shadow(SHADOW)
                .with_alignment(align)
                .with_max_group_width(32),
        );
        while let Some(group) = layout.next() {
            r.show(bg, &group);
        }
        self.renderers.push(r);
    }

    fn left(&mut self, bg: &mut RegularBackground, x: i32, y: i32, width: i32, s: &str, colour: u8) {
        self.print(bg, x, y, width, s, colour, AlignmentKind::Left);
    }

    fn centre(&mut self, bg: &mut RegularBackground, x: i32, y: i32, width: i32, s: &str, colour: u8) {
        self.print(bg, x, y, width, s, colour, AlignmentKind::Centre);
    }
}

// ------------------------------------------------------------------ Kacheln setzen
fn ts(i: usize) -> TileSetting {
    bg::TILES.tile_settings[i]
}

fn put(b: &mut RegularBackground, x: i32, y: i32, t: TileSetting) {
    b.set_tile((x, y), &bg::TILES.tiles, t);
}

fn clear_bg(b: &mut RegularBackground) {
    for y in 0..32 {
        for x in 0..32 {
            put(b, x, y, TileSetting::BLANK);
        }
    }
}

/// Kasten aus 3x3-Teilkacheln (Ecken, Kanten, Mitte) auf w x h Kacheln aufziehen.
fn nine_patch(b: &mut RegularBackground, base: usize, x: i32, y: i32, w: i32, h: i32) {
    for yy in 0..h {
        for xx in 0..w {
            let cx = if xx == 0 { 0 } else if xx == w - 1 { 2 } else { 1 };
            let cy = if yy == 0 { 0 } else if yy == h - 1 { 2 } else { 1 };
            put(b, x + xx, y + yy, ts(base + cy * 3 + cx));
        }
    }
}

fn show(frame: &mut GraphicsFrame, s: &'static Sprite, x: i32, y: i32, prio: Priority) {
    Object::new(s).set_pos((x, y)).set_priority(prio).show(frame);
}

fn person_sprite(p: usize, victim: bool) -> &'static Sprite {
    if victim {
        return spr::PERSON5.sprite(0);
    }
    [&spr::PERSON0, &spr::PERSON1, &spr::PERSON2, &spr::PERSON3, &spr::PERSON4, &spr::PERSON6][p % 6].sprite(0)
}

fn letter_sprite(name: u8) -> &'static Sprite {
    [
        &spr::LETTER_A, &spr::LETTER_B, &spr::LETTER_C, &spr::LETTER_D, &spr::LETTER_E,
        &spr::LETTER_F, &spr::LETTER_G, &spr::LETTER_H, &spr::LETTER_I, &spr::LETTER_J,
        &spr::LETTER_K, &spr::LETTER_L, &spr::LETTER_M, &spr::LETTER_N,
    ][name as usize % 14]
        .sprite(0)
}

fn object_sprite(o: u8) -> &'static Sprite {
    [&spr::CHAIR, &spr::BED, &spr::CARPET, &spr::PLANT, &spr::TABLE, &spr::SHELF, &spr::TV][(o as usize).clamp(1, 7) - 1].sprite(0)
}

// ------------------------------------------------------------------ Ton
fn snd_reg(addr: usize, v: u16) {
    unsafe { core::ptr::write_volatile(addr as *mut u16, v) }
}
fn snd_init() {
    snd_reg(0x0400_0084, 0x0080);
    snd_reg(0x0400_0080, 0xFF77);
    snd_reg(0x0400_0082, 0x0002);
}
fn tone(freq: u16, env: u16) {
    snd_reg(0x0400_0068, 0x0080 | env);
    snd_reg(0x0400_006C, 0x8000 | (freq & 0x7FF));
}
fn snd_move() {
    tone(1900, 0x3100);
}
fn snd_place() {
    tone(1750, 0x8200);
}
fn snd_error() {
    snd_reg(0x0400_0078, 0xA200);
    snd_reg(0x0400_007C, 0x8054);
}
fn snd_win() {
    tone(1860, 0xF600);
}

// ------------------------------------------------------------------ Spielzustand
#[derive(Clone, Copy, PartialEq, Eq)]
enum Mode {
    Title,
    Rules,
    Difficulty,
    Levels,
    Play,
    Pause,
    Wrong,
    Solved,
}

struct Game {
    mode: Mode,
    rules_page: usize,
    rules_back: Mode,
    title_sel: i32,
    level: usize,
    level_sel: usize,
    case_idx: usize,
    case: &'static Case,
    placed: [Option<u8>; MAXN],
    marks: [bool; MAXC],
    cx: i32,
    cy: i32,
    sel: usize,
    menu_sel: i32,
    solved: [Vec<u32>; NLEVELS],
    hints: u32,
    errors: u32,
    redraw: bool,
    need_save: bool,
    panel_dirty: bool,
    timer: u32,
}

impl Game {
    fn new() -> Game {
        Game {
            mode: Mode::Title,
            rules_page: 0,
            rules_back: Mode::Title,
            title_sel: 0,
            level: 0,
            level_sel: 0,
            case_idx: 0,
            case: &CASES[0][0],
            placed: [None; MAXN],
            marks: [false; MAXC],
            cx: 0,
            cy: 0,
            sel: 0,
            menu_sel: 0,
            solved: core::array::from_fn(|_| alloc::vec![0; SAVE_WORDS]),
            hints: 0,
            errors: 0,
            redraw: true,
            need_save: false,
            panel_dirty: true,
            timer: 0,
        }
    }

    fn n(&self) -> i32 {
        self.case.n as i32
    }
    fn victim(&self) -> usize {
        self.case.n as usize - 1
    }
    fn room(&self, i: i32) -> u8 {
        self.case.cells[i as usize] & 7
    }
    fn obj(&self, i: i32) -> u8 {
        self.case.cells[i as usize] >> 3
    }
    fn occupiable(&self, i: i32) -> bool {
        matches!(self.obj(i), NONE | CHAIR | BED | CARPET)
    }
    fn is_solved(&self, lvl: usize, idx: usize) -> bool {
        let id = CASES[lvl][idx].id as usize;
        self.solved[lvl].get(id / 32).is_some_and(|w| w >> (id % 32) & 1 == 1)
    }
    fn solved_count(&self, lvl: usize) -> usize {
        (0..CASES_PER_LEVEL).filter(|&i| self.is_solved(lvl, i)).count()
    }
    fn first_unsolved(&self, lvl: usize) -> usize {
        (0..CASES_PER_LEVEL).find(|&i| !self.is_solved(lvl, i)).unwrap_or(0)
    }
    fn person_at(&self, i: i32) -> Option<usize> {
        (0..self.case.n as usize).find(|&p| self.placed[p] == Some(i as u8))
    }
    fn name(&self, p: usize) -> &'static str {
        NAMES[self.case.names[p] as usize]
    }
    fn room_type(&self, room: u8) -> usize {
        self.case.rooms[room as usize] as usize
    }
    /// Feldgroesse in Pixeln: 24 (3 Kacheln), beim 7x7-Raster 16 (2 Kacheln)
    fn cell(&self) -> i32 {
        if self.n() >= 7 { 16 } else { 24 }
    }
    /// Kacheln je Feld
    fn tpc(&self) -> i32 {
        self.cell() / 8
    }
    /// Pixelversatz des Rasters (x, y); 5x5 wird mittig gesetzt, 7x7 links fuer ein breiteres Panel
    fn board_off(&self) -> (i32, i32) {
        let y = (160 - (self.n() * self.cell() + 16)) / 2;
        (if self.n() >= 7 { 4 } else { y }, y)
    }
    fn panel_x(&self) -> i32 {
        if self.n() >= 7 { 140 } else { 162 }
    }
    /// Versatz der 16er-Sprites innerhalb eines Feldes
    fn inset(&self) -> i32 {
        (self.cell() - 16) / 2
    }
    fn cell_px(&self, i: i32) -> (i32, i32) {
        let (ox, oy) = self.board_off();
        let c = self.cell();
        (ox + 8 + (i % self.n()) * c, oy + 8 + (i / self.n()) * c)
    }

    fn start_case(&mut self, lvl: usize, idx: usize) {
        self.level = lvl;
        self.case_idx = idx;
        self.level_sel = idx;
        self.case = &CASES[lvl][idx];
        self.placed = [None; MAXN];
        self.marks = [false; MAXC];
        self.cx = 0;
        self.cy = 0;
        self.sel = 0;
        self.hints = 0;
        self.errors = 0;
        self.mode = Mode::Play;
        self.redraw = true;
    }

    fn clue_text(&self, p: usize) -> String {
        if p == self.victim() {
            // Das Opfer hat keine eigenen Hinweise
            return String::from("- War mit dem Täter allein im Raum.");
        }
        let mut s = String::new();
        for &(t, a) in self.case.clues[p].iter() {
            if t == C_NONE {
                continue;
            }
            let line = match t {
                C_ROOM => format!("War {}.", ROOM_IN[self.room_type(a)]),
                C_NOTROOM => format!("War nicht {}.", ROOM_IN[self.room_type(a)]),
                C_ON => String::from(ON_TEXT[a as usize]),
                C_BESIDE => format!("War neben {}.", OBJ_DAT[a as usize]),
                C_ALONE => String::from("War allein im Raum."),
                C_WITH => format!("War im selben Raum wie {}.", self.name(a as usize)),
                C_FLOOR => String::from("Stand auf freiem Boden."),
                C_WINDOW => String::from("Stand an einem Fenster."),
                C_NOWINDOW => String::from("Stand an keinem Fenster."),
                _ => String::new(),
            };
            if !s.is_empty() {
                s.push('\n');
            }
            s.push_str("- ");
            s.push_str(&line);
        }
        s
    }

    // -------------------------------------------------------------- Spielzuege
    fn select_next(&mut self, dir: i32) {
        let n = self.case.n as i32;
        self.sel = ((self.sel as i32 + dir).rem_euclid(n)) as usize;
        self.panel_dirty = true;
        snd_move();
    }

    fn next_unplaced(&mut self) {
        let n = self.case.n as usize;
        for k in 1..=n {
            let p = (self.sel + k) % n;
            if self.placed[p].is_none() {
                self.sel = p;
                return;
            }
        }
    }

    fn all_placed(&self) -> bool {
        (0..self.case.n as usize).all(|p| self.placed[p].is_some())
    }

    fn correct(&self) -> bool {
        (0..self.case.n as usize).all(|p| self.placed[p] == Some(self.case.sol[p]))
    }

    fn press_a(&mut self) {
        let i = self.cy * self.n() + self.cx;
        if let Some(p) = self.person_at(i) {
            // Person aufnehmen
            self.placed[p] = None;
            self.sel = p;
            self.panel_dirty = true;
            snd_move();
            return;
        }
        if !self.occupiable(i) {
            snd_error();
            return;
        }
        self.placed[self.sel] = Some(i as u8);
        self.marks[i as usize] = false;
        if self.conflict_of(self.sel).0 || self.conflict_of(self.sel).1 {
            snd_error();
        } else {
            snd_place();
        }
        self.after_placement();
    }

    /// (Zeile doppelt, Spalte doppelt) fuer eine gesetzte Person
    fn conflict_of(&self, p: usize) -> (bool, bool) {
        let n = self.n();
        let Some(i) = self.placed[p] else { return (false, false) };
        let (r, c) = (i as i32 / n, i as i32 % n);
        let mut res = (false, false);
        for q in 0..self.case.n as usize {
            if q == p {
                continue;
            }
            if let Some(j) = self.placed[q] {
                res.0 |= j as i32 / n == r;
                res.1 |= j as i32 % n == c;
            }
        }
        res
    }

    fn conflicts(&self) -> (bool, bool) {
        (0..self.case.n as usize).fold((false, false), |a, p| {
            let c = self.conflict_of(p);
            (a.0 || c.0, a.1 || c.1)
        })
    }

    fn after_placement(&mut self) {
        self.panel_dirty = true;
        if self.all_placed() {
            if self.correct() {
                self.mark_solved();
                self.need_save = true;
                self.mode = Mode::Solved;
                snd_win();
            } else {
                self.errors += 1;
                self.mode = Mode::Wrong;
                snd_error();
            }
            self.redraw = true;
        } else {
            self.next_unplaced();
        }
    }

    fn hint(&mut self) {
        let n = self.case.n as usize;
        // zuerst die gewaehlte Person, sonst die erste falsch gesetzte
        let p = if self.placed[self.sel] != Some(self.case.sol[self.sel]) {
            self.sel
        } else {
            match (0..n).find(|&p| self.placed[p] != Some(self.case.sol[p])) {
                Some(p) => p,
                None => return,
            }
        };
        let cell = self.case.sol[p];
        if let Some(q) = self.person_at(cell as i32) {
            self.placed[q] = None;
        }
        self.placed[p] = Some(cell);
        self.marks[cell as usize] = false;
        self.hints += 1;
        self.sel = p;
        self.cx = cell as i32 % self.n();
        self.cy = cell as i32 / self.n();
        self.mode = Mode::Play;
        self.redraw = true;
        self.after_placement();
    }

    fn mark_solved(&mut self) {
        let id = self.case.id as usize;
        let words = &mut self.solved[self.level];
        if words.len() <= id / 32 {
            words.resize(id / 32 + 1, 0);
        }
        words[id / 32] |= 1 << (id % 32);
    }

    // -------------------------------------------------------------- Zeichnen: Raster
    fn draw_board(&self, floor: &mut RegularBackground, walls: &mut RegularBackground) {
        clear_bg(floor);
        clear_bg(walls);
        let n = self.n();
        for i in 0..n * n {
            let (r, c) = (i / n, i % n);
            let ft = ts(FLOOR_BASE + self.room_type(self.room(i)));
            let edge = |dr: i32, dc: i32| -> usize {
                let (rr, cc) = (r + dr, c + dc);
                if rr < 0 || cc < 0 || rr >= n || cc >= n {
                    0
                } else if self.room(rr * n + cc) != self.room(i) {
                    2
                } else {
                    1
                }
            };
            let (l, rt, t, b) = (edge(0, -1), edge(0, 1), edge(-1, 0), edge(1, 0));
            let k = self.tpc();
            for ty in 0..k {
                for tx in 0..k {
                    let (x, y) = (1 + c * k + tx, 1 + r * k + ty);
                    put(floor, x, y, ft);
                    let el = if tx == 0 { l } else { 0 };
                    let er = if tx == k - 1 { rt } else { 0 };
                    let et = if ty == 0 { t } else { 0 };
                    let eb = if ty == k - 1 { b } else { 0 };
                    let idx = el + 3 * er + 9 * et + 27 * eb;
                    if idx != 0 {
                        put(walls, x, y, ts(EDGE_BASE + idx));
                    }
                }
            }
        }
        // Aussenwand mit Fenstern
        let tpc = self.tpc();
        let last = tpc * n + 1;
        put(walls, 0, 0, ts(F_CORNER));
        put(walls, last, 0, ts(F_CORNER).hflip(true));
        put(walls, 0, last, ts(F_CORNER).vflip(true));
        put(walls, last, last, ts(F_CORNER).hflip(true).vflip(true));
        let w = self.case.win;
        for k in 0..n {
            for t in 0..tpc {
                // Fensterteile: Anfang, Mitte, Ende (bei 2 Kacheln nur Anfang und Ende)
                let part = if t == 0 { 0 } else if t == tpc - 1 { 2 } else { 1 };
                let pos = 1 + k * tpc + t;
                let h = |bit: bool| if bit { ts(F_WH + part as usize) } else { ts(F_H) };
                let v = |bit: bool| if bit { ts(F_WV + part as usize) } else { ts(F_V) };
                put(walls, pos, 0, h(w[0] >> k & 1 == 1));
                put(walls, pos, last, h(w[1] >> k & 1 == 1).vflip(true));
                put(walls, 0, pos, v(w[2] >> k & 1 == 1));
                put(walls, last, pos, v(w[3] >> k & 1 == 1).hflip(true));
            }
        }
        let (ox, oy) = self.board_off();
        floor.set_scroll_pos((-ox, -oy));
        walls.set_scroll_pos((-ox, -oy));
    }

    fn draw_panel(&self, ui: &mut RegularBackground, text: &mut Text) {
        text.clear(ui);
        let px = self.panel_x();
        let w = 240 - px - 2;
        text.left(ui, px, 0, w, &format!("Fall {}", self.case_idx + 1), GOLD);
        text.print(ui, px, 0, w, LEVEL_NAMES[self.level], GREY, AlignmentKind::Right);
        let i = self.cy * self.n() + self.cx;
        match self.conflicts() {
            (true, true) => text.left(ui, px, 16, w, "Doppelt belegt!", RED),
            (true, false) => text.left(ui, px, 16, w, "Zeile doppelt!", RED),
            (false, true) => text.left(ui, px, 16, w, "Spalte doppelt!", RED),
            _ => text.left(ui, px, 16, w, ROOM_NAMES[self.room_type(self.room(i))], WHITE),
        }
        let p = self.sel;
        let nm = if p == self.victim() {
            format!("{} (Opfer)", self.name(p))
        } else {
            String::from(self.name(p))
        };
        text.left(ui, px, 72, w, &nm, GOLD);
        text.left(ui, px, 88, w, &self.clue_text(p), WHITE);
    }

    /// Feld liegt in Zeile oder Spalte einer gesetzten Person
    fn crossed(&self, i: i32) -> bool {
        let n = self.n();
        (0..self.case.n as usize).any(|p| match self.placed[p] {
            Some(j) => j as i32 / n == i / n || j as i32 % n == i % n,
            None => false,
        })
    }

    fn portrait_pos(&self, p: usize) -> (i32, i32) {
        let per_row = if self.n() >= 7 { 4 } else { 3 };
        (self.panel_x() + 4 + (p as i32 % per_row) * 25, 36 + (p as i32 / per_row) * 18)
    }

    fn draw_sprites(&self, frame: &mut GraphicsFrame) {
        let n = self.n();
        let blink = (self.timer / 20) % 2 == 0;
        let prio = Priority::P2;
        // Cursor
        let small = self.cell() < 24;
        // Rahmen (32er-Sprite) um ein Feld
        let fpos = |x: i32, y: i32| if small { (x - 8, y - 8) } else { (x - 4, y - 4) };
        let d = self.inset();
        if self.mode == Mode::Play {
            let (x, y) = self.cell_px(self.cy * n + self.cx);
            let s = match (blink, small) {
                (true, false) => spr::CURSOR.sprite(0),
                (false, false) => spr::CURSOR2.sprite(0),
                (true, true) => spr::SELFRAME.sprite(0),
                (false, true) => spr::CURSOR2_S.sprite(0),
            };
            let (fx, fy) = fpos(x, y);
            show(frame, s, fx, fy, prio);
        }
        // Personenleiste
        for p in 0..n as usize {
            let (x, y) = self.portrait_pos(p);
            if p == self.sel {
                show(frame, spr::SELFRAME.sprite(0), x - 8, y - 8, prio);
            }
            if self.placed[p].is_some() {
                show(frame, spr::CHECK.sprite(0), x + 11, y - 3, prio);
            }
            show(frame, letter_sprite(self.case.names[p]), x + 4, y + 4, prio);
            show(frame, person_sprite(p, p == self.victim()), x, y, prio);
        }
        // Personen im Raster (doppelte Zeile/Spalte rot markiert)
        for p in 0..n as usize {
            if let Some(i) = self.placed[p] {
                let (x, y) = self.cell_px(i as i32);
                let (cr, cc) = self.conflict_of(p);
                if cr || cc {
                    let (fx, fy) = fpos(x, y);
                    show(frame, if small { spr::CONFLICT_S.sprite(0) } else { spr::CONFLICT.sprite(0) }, fx, fy, prio);
                }
                show(frame, letter_sprite(self.case.names[p]), x + d + 4, y + d + 4, prio);
                show(frame, person_sprite(p, p == self.victim()), x + d, y + d, prio);
            }
        }
        // Notizen und Moebel
        for i in 0..n * n {
            let (x, y) = self.cell_px(i);
            if self.marks[i as usize] {
                show(frame, spr::XMARK.sprite(0), x + d, y + d, prio);
            } else if self.person_at(i).is_none() && self.occupiable(i) && self.crossed(i) {
                show(frame, spr::XAUTO.sprite(0), x + d, y + d, prio);
            }
            let o = self.obj(i);
            if o != NONE {
                show(frame, object_sprite(o), x + d, y + d, prio);
            }
        }
    }
}

fn board_visible(mode: Mode) -> bool {
    matches!(mode, Mode::Play | Mode::Pause | Mode::Wrong | Mode::Solved)
}

// ------------------------------------------------------------------ Hauptprogramm
#[agb::entry]
fn main(mut gba: agb::Gba) -> ! {
    let mut gfx = gba.graphics.get();
    gfx.set_background_palettes(bg::PALETTES);
    let pal = |r: u16, g: u16, b: u16| Rgb15(r | (g << 5) | (b << 10));
    gfx.set_background_palette_colour(TEXT_PAL as usize, WHITE as usize, pal(31, 31, 30));
    gfx.set_background_palette_colour(TEXT_PAL as usize, SHADOW as usize, pal(2, 2, 5));
    gfx.set_background_palette_colour(TEXT_PAL as usize, GOLD as usize, pal(31, 25, 9));
    gfx.set_background_palette_colour(TEXT_PAL as usize, GREY as usize, pal(19, 20, 24));
    gfx.set_background_palette_colour(TEXT_PAL as usize, RED as usize, pal(31, 9, 8));
    gfx.set_background_palette_colour(TEXT_PAL as usize, GREEN as usize, pal(10, 28, 12));
    // Hintergrundfarbe (Farbe 0 der Palette 0)
    gfx.set_background_palette_colour(0, 0, pal(4, 5, 9));

    let mut input = ButtonController::new();
    snd_init();

    let mut save: Option<SaveSlotManager> = gba.save.init_sram(1, SAVE_MAGIC).ok();
    let mut game = Game::new();
    if let Some(p) = save.as_mut().and_then(load_progress) {
        game.solved = p;
    }

    let mut text_bg = RegularBackground::new(Priority::P0, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);
    let mut panel_bg = RegularBackground::new(Priority::P1, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);
    let mut wall_bg = RegularBackground::new(Priority::P2, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);
    let mut floor_bg = RegularBackground::new(Priority::P3, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);
    let mut text = Text::new();

    loop {
        input.update();
        game.timer = game.timer.wrapping_add(1);
        // Vor dem Neuzeichnen eines ganzen Bildschirms den alten Text in einem eigenen Frame
        // entfernen: freigegebene Kacheln stehen erst nach dem naechsten Frame wieder zur Verfuegung.
        if game.redraw && game.mode != Mode::Play {
            text.clear(&mut text_bg);
            let mut f = gfx.frame();
            if board_visible(game.mode) {
                game.draw_sprites(&mut f);
                floor_bg.show(&mut f);
                wall_bg.show(&mut f);
            }
            panel_bg.show(&mut f);
            text_bg.show(&mut f);
            f.commit();
        }
        let mut frame = gfx.frame();
        let prev_mode = game.mode;

        match game.mode {
            // ---------------------------------------------------------- Titel
            Mode::Title => {
                if game.redraw {
                    text.clear(&mut text_bg);
                    clear_bg(&mut panel_bg);
                    let mut x = 3;
                    for ch in "KRIMI-RASTER".chars() {
                        if let Some(k) = TITLE_LETTERS.chars().position(|c| c == ch) {
                            let base = TITLE + k * 4;
                            put(&mut panel_bg, x, 3, ts(base));
                            put(&mut panel_bg, x + 1, 3, ts(base + 1));
                            put(&mut panel_bg, x, 4, ts(base + 2));
                            put(&mut panel_bg, x + 1, 4, ts(base + 3));
                        }
                        x += 2;
                    }
                    text.centre(&mut text_bg, 0, 48, 240, "Ein Logik-Krimi", GREY);
                    text.centre(&mut text_bg, 0, 80, 240, "Spielen", if game.title_sel == 0 { GOLD } else { WHITE });
                    text.centre(&mut text_bg, 0, 96, 240, "Regeln", if game.title_sel == 1 { GOLD } else { WHITE });
                    let total: usize = (0..NLEVELS).map(|l| game.solved_count(l)).sum();
                    text.centre(&mut text_bg, 0, 144, 240, &format!("{} von {} Fällen gelöst", total, NLEVELS * CASES_PER_LEVEL), GREY);
                    game.redraw = false;
                }
                // Tatortfiguren als Deko
                for k in 0..6usize {
                    let x = 48 + k as i32 * 24;
                    show(&mut frame, letter_sprite([0, 1, 2, 3, 4, 13][k]), x + 4, 120 + 4, Priority::P0);
                    show(&mut frame, person_sprite(k, k == 5), x, 120, Priority::P0);
                }
                if input.is_just_pressed(Button::Up) || input.is_just_pressed(Button::Down) {
                    game.title_sel = 1 - game.title_sel;
                    game.redraw = true;
                    snd_move();
                }
                if input.is_just_pressed(Button::A) || input.is_just_pressed(Button::Start) {
                    snd_place();
                    if game.title_sel == 0 {
                        game.mode = Mode::Difficulty;
                        game.menu_sel = game.level as i32;
                    } else {
                        game.rules_page = 0;
                        game.rules_back = Mode::Title;
                        game.mode = Mode::Rules;
                    }
                }
            }
            // ---------------------------------------------------------- Regeln
            Mode::Rules => {
                if game.redraw {
                    text.clear(&mut text_bg);
                    clear_bg(&mut panel_bg);
                    nine_patch(&mut panel_bg, PANEL, 0, 0, 30, 20);
                    let (title, body) = RULES[game.rules_page];
                    text.centre(&mut text_bg, 8, 8, 224, title, GOLD);
                    // Platz fuer 7 Zeilen (16 px) zwischen Titel und Tastenzeile
                    text.left(&mut text_bg, 12, 28, 216, body, WHITE);
                    text.centre(&mut text_bg, 8, 142, 224, &format!("Seite {}/{}   A: weiter   B: zurück", game.rules_page + 1, RULES.len()), GREY);
                    game.redraw = false;
                }
                if input.is_just_pressed(Button::A) || input.is_just_pressed(Button::Right) {
                    snd_move();
                    if game.rules_page + 1 < RULES.len() {
                        game.rules_page += 1;
                        game.redraw = true;
                    } else {
                        game.mode = game.rules_back;
                    }
                } else if input.is_just_pressed(Button::Left) && game.rules_page > 0 {
                    game.rules_page -= 1;
                    game.redraw = true;
                    snd_move();
                } else if input.is_just_pressed(Button::B) || input.is_just_pressed(Button::Start) {
                    game.mode = game.rules_back;
                    snd_move();
                }
            }
            // ---------------------------------------------------------- Schwierigkeit
            Mode::Difficulty => {
                if game.redraw {
                    text.clear(&mut text_bg);
                    clear_bg(&mut panel_bg);
                    text.centre(&mut text_bg, 0, 8, 240, "Schwierigkeit wählen", GOLD);
                    for l in 0..NLEVELS {
                        let y = 32 + l as i32 * 32;
                        let selc = game.menu_sel == l as i32;
                        let bx = if selc { BOX_SEL } else if game.solved_count(l) == CASES_PER_LEVEL { BOX_DONE } else { BOX };
                        nine_patch(&mut panel_bg, bx, 5, y / 8 - 1, 20, 3);
                        text.left(&mut text_bg, 52, y - 2, 120, LEVEL_LONG[l], if selc { GOLD } else { WHITE });
                        text.print(&mut text_bg, 100, y - 2, 92, &format!("{}/{}", game.solved_count(l), CASES_PER_LEVEL), GREY, AlignmentKind::Right);
                    }
                    text.centre(&mut text_bg, 0, 146, 240, "A: auswählen   B: zurück", GREY);
                    game.redraw = false;
                }
                let y = 32 + game.menu_sel * 32 - 8;
                let bob = if (game.timer / 15) % 2 == 0 { 0 } else { 2 };
                show(&mut frame, spr::ARROW.sprite(0), 26 + bob, y + 8, Priority::P0);
                if input.is_just_pressed(Button::Up) {
                    game.menu_sel = (game.menu_sel + NLEVELS as i32 - 1) % NLEVELS as i32;
                    game.redraw = true;
                    snd_move();
                }
                if input.is_just_pressed(Button::Down) {
                    game.menu_sel = (game.menu_sel + 1) % NLEVELS as i32;
                    game.redraw = true;
                    snd_move();
                }
                if input.is_just_pressed(Button::A) || input.is_just_pressed(Button::Start) {
                    game.level = game.menu_sel as usize;
                    game.level_sel = game.first_unsolved(game.level);
                    game.mode = Mode::Levels;
                    snd_place();
                }
                if input.is_just_pressed(Button::B) {
                    game.mode = Mode::Title;
                    snd_move();
                }
            }
            // ---------------------------------------------------------- Levelauswahl
            Mode::Levels => {
                const PER_PAGE: usize = 50;
                let page = game.level_sel / PER_PAGE;
                if game.redraw {
                    text.clear(&mut text_bg);
                    clear_bg(&mut panel_bg);
                    let pages = CASES_PER_LEVEL.div_ceil(PER_PAGE);
                    text.left(&mut text_bg, 4, 0, 120, LEVEL_LONG[game.level], GOLD);
                    text.print(&mut text_bg, 120, 0, 116, &format!("{}/{} gelöst", game.solved_count(game.level), CASES_PER_LEVEL), GREY, AlignmentKind::Right);
                    for k in 0..PER_PAGE {
                        let idx = page * PER_PAGE + k;
                        if idx >= CASES_PER_LEVEL {
                            break;
                        }
                        let (col, row) = ((k % 10) as i32, (k / 10) as i32);
                        let done = game.is_solved(game.level, idx);
                        nine_patch(&mut panel_bg, if done { BOX_DONE } else { BOX }, col * 3, 2 + row * 3, 3, 3);
                        let digits = if idx + 1 < 10 { 1 } else if idx + 1 < 100 { 2 } else { 3 };
                        // Ein Layout mit nur einem Zeichen wird nicht gezeichnet, daher ein Leerzeichen dahinter
                        let num = format!("{} ", idx + 1);
                        let nx = col * 24 + 12 - digits * 3 - if done { 2 } else { 0 };
                        text.left(&mut text_bg, nx, 16 + row * 24 + 6, 24, &num, WHITE);
                    }
                    text.left(&mut text_bg, 4, 144, 200, "A: Spielen   B: Zurück", GREY);
                    text.print(&mut text_bg, 120, 144, 116, &format!("L/R: Seite {}/{}", page + 1, pages), GREY, AlignmentKind::Right);
                    game.redraw = false;
                }
                let k = (game.level_sel % PER_PAGE) as i32;
                let (bx, by) = ((k % 10) * 24, 16 + (k / 10) * 24);
                let s = if (game.timer / 20) % 2 == 0 { spr::CURSOR.sprite(0) } else { spr::CURSOR2.sprite(0) };
                show(&mut frame, s, bx - 4, by - 4, Priority::P0);
                let old = game.level_sel;
                let mut sel = game.level_sel as i32;
                if input.is_just_pressed(Button::Left) {
                    sel -= 1;
                }
                if input.is_just_pressed(Button::Right) {
                    sel += 1;
                }
                if input.is_just_pressed(Button::Up) {
                    sel -= 10;
                }
                if input.is_just_pressed(Button::Down) {
                    sel += 10;
                }
                if input.is_just_pressed(Button::L) {
                    sel -= PER_PAGE as i32;
                }
                if input.is_just_pressed(Button::R) {
                    sel += PER_PAGE as i32;
                }
                game.level_sel = sel.clamp(0, CASES_PER_LEVEL as i32 - 1) as usize;
                if game.level_sel != old {
                    snd_move();
                    if game.level_sel / PER_PAGE != page {
                        game.redraw = true;
                    }
                }
                if input.is_just_pressed(Button::A) || input.is_just_pressed(Button::Start) {
                    snd_place();
                    game.start_case(game.level, game.level_sel);
                } else if input.is_just_pressed(Button::B) {
                    game.mode = Mode::Difficulty;
                    // menu_sel wird auch vom Pausemenue benutzt
                    game.menu_sel = game.level as i32;
                    snd_move();
                }
            }
            // ---------------------------------------------------------- Spielen
            Mode::Play => {
                if input.is_just_pressed(Button::Start) {
                    game.mode = Mode::Pause;
                    game.menu_sel = 0;
                    snd_move();
                } else {
                    let n = game.n();
                    let (ox, oy) = (game.cx, game.cy);
                    if input.is_just_pressed(Button::Left) {
                        game.cx = (game.cx + n - 1) % n;
                    }
                    if input.is_just_pressed(Button::Right) {
                        game.cx = (game.cx + 1) % n;
                    }
                    if input.is_just_pressed(Button::Up) {
                        game.cy = (game.cy + n - 1) % n;
                    }
                    if input.is_just_pressed(Button::Down) {
                        game.cy = (game.cy + 1) % n;
                    }
                    if (ox, oy) != (game.cx, game.cy) {
                        game.panel_dirty = true;
                    }
                    if input.is_just_pressed(Button::L) {
                        game.select_next(-1);
                    }
                    if input.is_just_pressed(Button::R) {
                        game.select_next(1);
                    }
                    if input.is_just_pressed(Button::A) {
                        game.press_a();
                    } else if input.is_just_pressed(Button::B) {
                        let i = (game.cy * n + game.cx) as usize;
                        if game.person_at(i as i32).is_none() && game.occupiable(i as i32) {
                            game.marks[i] = !game.marks[i];
                            snd_move();
                        }
                    }
                }
            }
            Mode::Pause => {
                if game.redraw {
                    text.clear(&mut text_bg);
                    clear_bg(&mut panel_bg);
                    nine_patch(&mut panel_bg, PANEL, 6, 2, 18, 16);
                    text.centre(&mut text_bg, 48, 32, 144, &format!("Fall {} – {}", game.case_idx + 1, LEVEL_NAMES[game.level]), GOLD);
                    for (k, item) in PAUSE_ITEMS.iter().enumerate() {
                        let c = if k as i32 == game.menu_sel { GOLD } else { WHITE };
                        let label = if k as i32 == game.menu_sel { format!("> {} <", item) } else { String::from(*item) };
                        text.centre(&mut text_bg, 48, 56 + k as i32 * 16, 144, &label, c);
                    }
                    game.redraw = false;
                }
                let cnt = PAUSE_ITEMS.len() as i32;
                if input.is_just_pressed(Button::Up) {
                    game.menu_sel = (game.menu_sel + cnt - 1) % cnt;
                    game.redraw = true;
                    snd_move();
                }
                if input.is_just_pressed(Button::Down) {
                    game.menu_sel = (game.menu_sel + 1) % cnt;
                    game.redraw = true;
                    snd_move();
                }
                if input.is_just_pressed(Button::B) || input.is_just_pressed(Button::Start) {
                    game.mode = Mode::Play;
                    snd_move();
                } else if input.is_just_pressed(Button::A) {
                    snd_place();
                    match game.menu_sel {
                        0 => game.mode = Mode::Play,
                        1 => game.hint(),
                        2 => {
                            game.rules_page = 0;
                            game.rules_back = Mode::Play;
                            game.mode = Mode::Rules;
                        }
                        3 => game.start_case(game.level, game.case_idx),
                        _ => {
                            game.level_sel = game.case_idx;
                            game.mode = Mode::Levels;
                        }
                    }
                }
            }
            Mode::Wrong => {
                if game.redraw {
                    text.clear(&mut text_bg);
                    clear_bg(&mut panel_bg);
                    nine_patch(&mut panel_bg, PANEL, 4, 6, 22, 8);
                    text.centre(&mut text_bg, 36, 56, 168, "Das passt noch nicht.", RED);
                    text.centre(&mut text_bg, 36, 72, 168, "Prüfe die Hinweise noch einmal!", WHITE);
                    text.centre(&mut text_bg, 36, 96, 168, "A: weiter", GREY);
                    game.redraw = false;
                }
                if input.is_just_pressed(Button::A) || input.is_just_pressed(Button::B) {
                    game.mode = Mode::Play;
                    snd_move();
                }
            }
            Mode::Solved => {
                if game.redraw {
                    text.clear(&mut text_bg);
                    clear_bg(&mut panel_bg);
                    nine_patch(&mut panel_bg, PANEL, 3, 4, 24, 13);
                    text.centre(&mut text_bg, 24, 48, 192, &format!("Fall {} gelöst!", game.case_idx + 1), GOLD);
                    let m = game.case.murderer as usize;
                    text.centre(&mut text_bg, 24, 64, 192, &format!("{} war es.", game.name(m)), WHITE);
                    let extra = match (game.hints, game.errors) {
                        (0, 0) => String::from("Ohne Tipp und ohne Fehler!"),
                        (h, e) => format!("Tipps: {}   Fehler: {}", h, e),
                    };
                    text.centre(&mut text_bg, 24, 80, 192, &extra, GREY);
                    text.centre(&mut text_bg, 24, 104, 192, "A: nächster Fall   B: Übersicht", WHITE);
                    game.redraw = false;
                }
                if input.is_just_pressed(Button::A) {
                    snd_place();
                    let lvl = game.level;
                    // naechster ungeloester Fall, aufsteigend ab dem aktuellen
                    let next = (game.case_idx + 1..CASES_PER_LEVEL)
                        .chain(0..game.case_idx)
                        .find(|&i| !game.is_solved(lvl, i));
                    match next {
                        Some(i) => game.start_case(lvl, i),
                        None => {
                            game.level_sel = game.case_idx;
                            game.mode = Mode::Levels;
                        }
                    }
                } else if input.is_just_pressed(Button::B) {
                    game.level_sel = game.first_unsolved(game.level);
                    game.mode = Mode::Levels;
                    snd_move();
                }
            }
        }

        if game.need_save {
            if let Some(sv) = save.as_mut() {
                let _ = sv.write(0, &SaveData { marker: SAVE_MARKER, solved: game.solved.clone() }, &());
            }
            game.need_save = false;
        }
        if game.mode != prev_mode {
            game.redraw = true;
            game.panel_dirty = true;
        }

        // Spielfeld anzeigen
        if board_visible(game.mode) {
            if game.mode == Mode::Play && (game.redraw || game.panel_dirty) {
                if game.redraw {
                    clear_bg(&mut panel_bg);
                    game.draw_board(&mut floor_bg, &mut wall_bg);
                    game.redraw = false;
                }
                game.draw_panel(&mut text_bg, &mut text);
                game.panel_dirty = false;
            }
            game.draw_sprites(&mut frame);
            floor_bg.show(&mut frame);
            wall_bg.show(&mut frame);
        }
        panel_bg.show(&mut frame);
        text_bg.show(&mut frame);
        frame.commit();
    }
}
