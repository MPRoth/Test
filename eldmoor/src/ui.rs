//! Text, Balken, Rahmen und Symbole auf dem Oberflaechen-Hintergrund.

use agb::display::tiled::{RegularBackground, TileSetting};
use alloc::string::String;
use alloc::vec::Vec;

use crate::bg;
use crate::map_data::*;

pub fn ts(i: usize) -> TileSetting {
    bg::TILES.tile_settings[i]
}

pub fn put(ui: &mut RegularBackground, x: i32, y: i32, tile: TileSetting) {
    ui.set_tile((x, y), &bg::TILES.tiles, tile);
}

pub fn clear(ui: &mut RegularBackground, x: i32, y: i32, w: i32, h: i32) {
    for yy in y..y + h {
        for xx in x..x + w {
            ui.set_tile((xx, yy), &bg::TILES.tiles, TileSetting::BLANK);
        }
    }
}

pub fn clear_all(ui: &mut RegularBackground) {
    clear(ui, 0, 0, 32, 21);
}

fn glyph(c: char, hi: bool) -> usize {
    let code = c as u32;
    let idx = if code < 256 { FONT_LUT[code as usize] as usize } else { 0 };
    idx + if hi { FONT_HI_BASE } else { FONT_BASE }
}

/// Schreibt Text; gibt die Anzahl geschriebener Zeichen zurueck.
pub fn text(ui: &mut RegularBackground, x: i32, y: i32, s: &str, hi: bool) -> i32 {
    let mut cx = x;
    for c in s.chars() {
        if cx >= 30 {
            break;
        }
        put(ui, cx, y, ts(glyph(c, hi)));
        cx += 1;
    }
    cx - x
}

/// Text rechtsbuendig, endet vor Spalte `right`
pub fn text_right(ui: &mut RegularBackground, right: i32, y: i32, s: &str, hi: bool) {
    let n = s.chars().count() as i32;
    text(ui, right - n, y, s, hi);
}

pub fn panel(ui: &mut RegularBackground, x: i32, y: i32, w: i32, h: i32) {
    for yy in y..y + h {
        for xx in x..x + w {
            put(ui, xx, yy, ts(UI_PANEL));
        }
    }
}

/// Fenster mit Rahmen
pub fn window(ui: &mut RegularBackground, x: i32, y: i32, w: i32, h: i32) {
    panel(ui, x, y, w, h);
    let r = x + w - 1;
    let b = y + h - 1;
    for xx in x + 1..r {
        put(ui, xx, y, ts(UI_EDGE_H));
        put(ui, xx, b, ts(UI_EDGE_H).vflip(true));
    }
    for yy in y + 1..b {
        put(ui, x, yy, ts(UI_EDGE_V));
        put(ui, r, yy, ts(UI_EDGE_V).hflip(true));
    }
    put(ui, x, y, ts(UI_CORNER));
    put(ui, r, y, ts(UI_CORNER).hflip(true));
    put(ui, x, b, ts(UI_CORNER).vflip(true));
    put(ui, r, b, ts(UI_CORNER).hflip(true).vflip(true));
}

/// Balken aus `w` Kacheln (je 8 Stufen)
pub fn bar(ui: &mut RegularBackground, x: i32, y: i32, w: i32, val: i32, max: i32, base: usize) {
    let max = max.max(1);
    let filled = (val.clamp(0, max) * w * 8) / max;
    for i in 0..w {
        let lv = (filled - i * 8).clamp(0, 8) as usize;
        put(ui, x + i, y, ts(base + lv));
    }
}

pub fn icon(ui: &mut RegularBackground, x: i32, y: i32, icon: usize, dim: bool) {
    let base = UI_ICONS + (icon * 2 + dim as usize) * 4;
    put(ui, x, y, ts(base));
    put(ui, x + 1, y, ts(base + 1));
    put(ui, x, y + 1, ts(base + 2));
    put(ui, x + 1, y + 1, ts(base + 3));
}

pub fn big_title(ui: &mut RegularBackground, x: i32, y: i32, word: &str) {
    const LETTERS: &str = "ELDMOR";
    let mut cx = x;
    for c in word.chars() {
        if let Some(k) = LETTERS.chars().position(|l| l == c) {
            let base = UI_TITLE + k * 4;
            put(ui, cx, y, ts(base));
            put(ui, cx + 1, y, ts(base + 1));
            put(ui, cx, y + 1, ts(base + 2));
            put(ui, cx + 1, y + 1, ts(base + 3));
        }
        cx += 2;
    }
}

pub fn fill_black(ui: &mut RegularBackground) {
    for y in 0..20 {
        for x in 0..30 {
            put(ui, x, y, ts(UI_BLACK));
        }
    }
}

/// Bricht Text in Zeilen der Breite `width` um.
pub fn wrap(s: &str, width: usize) -> Vec<String> {
    let mut lines = Vec::new();
    let mut line = String::new();
    let mut len = 0usize;
    for word in s.split(' ') {
        let wl = word.chars().count();
        if len > 0 && len + 1 + wl > width {
            lines.push(core::mem::take(&mut line));
            len = 0;
        }
        if len > 0 {
            line.push(' ');
            len += 1;
        }
        line.push_str(word);
        len += wl;
    }
    if !line.is_empty() {
        lines.push(line);
    }
    lines
}
