/*
 * KRIMI-RASTER - ein Logik-Krimi fuer den Game Boy Color
 *
 * Setze alle Personen in das Raster (genau eine pro Zeile und Spalte),
 * so dass alle Hinweise stimmen. Der Taeter war allein mit dem Opfer
 * in einem Raum.
 *
 * Gebaut mit GBDK-2020.
 */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <rand.h>
#include "tiles.h"
#include "cases.h"

#define GX 1                /* Rasterursprung in Kacheln */
#define GY 1
#define PANEL_X 13
#define TEXT_Y 13
#define NOBODY 0xFF

#define PAL_GREY  5
#define PAL_TEXT  6
#define PAL_HI    7

#define SPR_CURSOR 0        /* 2 Sprites */
#define SPR_GRID   2        /* 2 je Person */
#define SPR_PANEL  14       /* 2 je Person */

#define FONT_DIGIT 27

enum { ST_TITLE, ST_HELP1, ST_HELP2, ST_GAME, ST_PAUSE, ST_WRONG, ST_ACCUSE, ST_WIN };

/* ------------------------------------------------------------ Paletten */
#define WOOD  RGB(23, 16, 8)
#define DARK  RGB(9, 5, 3)
#define WALL  RGB(2, 2, 5)
static const palette_color_t bg_pal[] = {
    RGB(31, 26, 19), WOOD, DARK, WALL,       /* Raum 0 beige   */
    RGB(21, 27, 31), WOOD, DARK, WALL,       /* Raum 1 blau    */
    RGB(22, 30, 20), WOOD, DARK, WALL,       /* Raum 2 gruen   */
    RGB(31, 22, 24), WOOD, DARK, WALL,       /* Raum 3 rosa    */
    RGB(26, 24, 31), WOOD, DARK, WALL,       /* Raum 4 lila    */
    RGB(31, 31, 31), RGB(22, 22, 24), RGB(10, 10, 12), RGB(19, 19, 21), /* 5 grau   */
    RGB(31, 31, 31), RGB(22, 22, 24), RGB(10, 10, 12), RGB(2, 2, 5),    /* 6 Text   */
    RGB(31, 27, 12), RGB(22, 22, 24), RGB(10, 10, 12), RGB(2, 2, 5),    /* 7 Auswahl*/
};
#define OUTL RGB(2, 2, 5)
#define WHT  RGB(31, 31, 31)
static const palette_color_t spr_pal[] = {
    0, RGB(28, 5, 5),   WHT, OUTL,
    0, RGB(5, 11, 28),  WHT, OUTL,
    0, RGB(3, 19, 6),   WHT, OUTL,
    0, RGB(19, 6, 24),  WHT, OUTL,
    0, RGB(30, 15, 1),  WHT, OUTL,
    0, RGB(11, 11, 13), WHT, OUTL,   /* Opfer  */
    0, RGB(31, 14, 0),  WHT, OUTL,   /* Cursor */
    0, RGB(28, 2, 2),   WHT, OUTL,   /* Cursor blinkend */
};

/* ------------------------------------------------------------ Texte */
static const char *const room_short[12] = {
    "KUECHE", "BAD", "SALON", "BUERO", "FLUR", "GARTEN",
    "SCHLAFZIMMER", "BIBLIOTHEK", "ESSZIMMER", "KELLER", "ATELIER", "WINTERGARTEN"
};
static const char *const room_in[12] = {
    "IN DER KUECHE", "IM BAD", "IM SALON", "IM BUERO", "IM FLUR", "IM GARTEN",
    "IM SCHLAFZIMMER", "IN DER BIBLIOTHEK", "IM ESSZIMMER", "IM KELLER", "IM ATELIER",
    "IM WINTERGARTEN"
};
static const char *const obj_name[8] = {
    "", "STUHL", "BETT", "TEPPICH", "PFLANZE", "TISCH", "REGAL", "FERNSEHER"
};
static const char *const obj_dat[8] = {
    "", "EINEM STUHL", "EINEM BETT", "EINEM TEPPICH", "EINER PFLANZE",
    "EINEM TISCH", "EINEM REGAL", "EINEM FERNSEHER"
};
static const char *const on_text[4] = {
    "", "SASS AUF EINEM STUHL.", "LAG AUF EINEM BETT.", "STAND AUF EINEM TEPPICH."
};
/* Anfangsbuchstaben passen zu TOKEN_LETTERS */
static const char *const names[12] = {
    "ANNA", "BRUNO", "CARLA", "DORA", "EMIL", "FRIDA",
    "GRETA", "HUGO", "IDA", "JONAS", "LENA", "MAX"
};

/* ------------------------------------------------------------ Zustand */
static uint8_t state;
static uint8_t level;
static uint8_t n;                 /* Rastergroesse = Anzahl Personen */
static uint8_t room[36], obj[36], mark[36];
static uint8_t sol[6], placed[6];
static uint8_t clue[6][4];
static uint8_t murderer;
static uint8_t room_name[5];
static uint8_t person_name[6];    /* Index in names[]; Opfer = letzte Person */
static uint8_t cx, cy, sel;
static uint8_t accuse_sel;
static uint8_t menu_sel;
static uint8_t errors, hints;
static uint8_t frames, blink;
static uint16_t seconds;
static uint8_t keys, prev_keys, pressed, rep_timer;
static uint8_t last_case[3] = {255, 255, 255};
static uint8_t case_buf[CASE_SIZE];
static uint8_t case_no;
static char text[128];
static uint8_t tlen;

#define VICTIM (n - 1)

/* ------------------------------------------------------------ Ton */
static const uint16_t jingle[] = {1546, 1602, 1650, 1673, 0, 1750, 1797, 0};
static uint8_t jingle_pos = 255, jingle_timer;

static void snd_init(void) {
    NR52_REG = 0x80;
    NR51_REG = 0xFF;
    NR50_REG = 0x77;
}
static void beep(uint16_t f, uint8_t vol) {
    NR21_REG = 0x80 | 0x30;
    NR22_REG = (vol << 4) | 0x01;
    NR23_REG = (uint8_t)f;
    NR24_REG = 0xC0 | (uint8_t)(f >> 8);
}
static void noise(void) {
    NR41_REG = 0x20;
    NR42_REG = 0xA2;
    NR43_REG = 0x63;
    NR44_REG = 0xC0;
}
static void snd_move(void) { beep(1985, 4); }
static void snd_ok(void)   { beep(1899, 10); }
static void snd_back(void) { beep(1750, 6); }
static void snd_tick(void) {
    if (jingle_pos == 255) return;
    if (jingle_timer) { jingle_timer--; return; }
    if (jingle_pos >= sizeof(jingle) / sizeof(jingle[0])) { jingle_pos = 255; return; }
    uint16_t f = jingle[jingle_pos++];
    jingle_timer = 8;
    if (f) {
        NR10_REG = 0x00;
        NR11_REG = 0x80;
        NR12_REG = 0xF3;
        NR13_REG = (uint8_t)f;
        NR14_REG = 0x80 | (uint8_t)(f >> 8);
    }
}

/* ------------------------------------------------------------ Text */
static uint8_t ch2tile(char c) {
    if (c >= 'A' && c <= 'Z') return c - 'A' + 1;
    if (c >= '0' && c <= '9') return c - '0' + FONT_DIGIT;
    switch (c) {
        case ':': return 37;
        case '!': return 38;
        case '>': return 39;
        case '-': return 40;
        case '.': return 41;
        case '/': return 42;
        case '?': return 43;
        case ',': return 44;
        case '<': return 45;
    }
    return 0;
}

static void print(uint8_t x, uint8_t y, const char *s) {
    while (*s && x < 20) set_bkg_tile_xy(x++, y, ch2tile(*s++));
}
static void print_win(uint8_t x, uint8_t y, const char *s) {
    while (*s && x < 20) set_win_tile_xy(x++, y, ch2tile(*s++));
}
static void attr_rect(uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t pal) {
    VBK_REG = VBK_ATTRIBUTES;
    fill_bkg_rect(x, y, w, h, pal);
    VBK_REG = VBK_TILES;
}

static void t_clear(void) { tlen = 0; text[0] = 0; }
static void t_add(const char *s) {
    while (*s && tlen < sizeof(text) - 1) text[tlen++] = *s++;
    text[tlen] = 0;
}
static void t_num(uint8_t v) {
    char b[4];
    uint8_t k = 0;
    if (v >= 100) b[k++] = '0' + v / 100;
    if (v >= 10) b[k++] = '0' + (v / 10) % 10;
    b[k++] = '0' + v % 10;
    b[k] = 0;
    t_add(b);
}

static const char *pname(uint8_t p) {
    return p == VICTIM ? "OPFER" : names[person_name[p]];
}

/* Text mit Zeilenumbruch in Zeilen y0..y0+lines-1 (Breite 20) ausgeben */
static void print_wrapped(const char *s, uint8_t y0, uint8_t lines) {
    uint8_t x = 0, y = y0;
    fill_bkg_rect(0, y0, 20, lines, 0);
    while (*s) {
        while (*s == ' ') s++;
        uint8_t len = 0;
        while (s[len] && s[len] != ' ') len++;
        if (!len) break;
        if (x && x + len > 20) { x = 0; y++; }
        if (y >= y0 + lines) break;
        for (uint8_t k = 0; k < len && x < 20; k++) set_bkg_tile_xy(x++, y, ch2tile(s[k]));
        s += len;
        if (x < 20) x++;
    }
}

static void fmt_time(char *s) {
    uint16_t m = seconds / 60;
    if (m > 99) m = 99;
    s[0] = '0' + m / 10;
    s[1] = '0' + m % 10;
    s[2] = ':';
    s[3] = '0' + (seconds % 60) / 10;
    s[4] = '0' + (seconds % 60) % 10;
    s[5] = 0;
}

/* ------------------------------------------------------------ Eingabe */
static void read_keys(void) {
    prev_keys = keys;
    keys = joypad();
    pressed = keys & ~prev_keys;
    uint8_t dpad = keys & (J_UP | J_DOWN | J_LEFT | J_RIGHT);
    if (pressed & dpad) rep_timer = 18;
    else if (dpad && --rep_timer == 0) { pressed |= dpad; rep_timer = 5; }
}

static void shuffle(uint8_t *a, uint8_t cnt) {
    for (uint8_t i = cnt - 1; i > 0; i--) {
        uint8_t j = rand() % (i + 1);
        uint8_t t = a[i]; a[i] = a[j]; a[j] = t;
    }
}

/* ------------------------------------------------------------ Fall laden */
static uint8_t sym;   /* Bit0 spiegeln links/rechts, Bit1 oben/unten, Bit2 transponieren */

static uint8_t map_cell(uint8_t i) {
    uint8_t r = i / n, c = i % n, t;
    if (sym & 4) { t = r; r = c; c = t; }
    if (sym & 1) c = n - 1 - c;
    if (sym & 2) r = n - 1 - r;
    return r * n + c;
}

static void load_case(void) {
    uint8_t idx, i, p;
    uint8_t pool[12];
    do { idx = rand() % CASES_PER_LEVEL; } while (idx == last_case[level]);
    last_case[level] = idx;
    case_no = idx + 1;
    /* Fall aus seiner ROM-Bank in den Arbeitsspeicher kopieren */
    {
        uint8_t save = CURRENT_BANK;
        const uint8_t *src;
        if (level == 0)      { SWITCH_ROM(BANK(case_lvl0)); src = case_lvl0[idx]; }
        else if (level == 1) { SWITCH_ROM(BANK(case_lvl1)); src = case_lvl1[idx]; }
        else                 { SWITCH_ROM(BANK(case_lvl2)); src = case_lvl2[idx]; }
        for (i = 0; i < CASE_SIZE; i++) case_buf[i] = src[i];
        SWITCH_ROM(save);
    }
    const uint8_t *d = case_buf;
    n = d[0];
    sym = rand() & 7;
    for (i = 0; i < n * n; i++) {
        uint8_t j = map_cell(i);
        room[j] = d[1 + i] & 7;
        obj[j] = d[1 + i] >> 3;
        mark[j] = 0;
    }
    for (p = 0; p < n; p++) {
        sol[p] = map_cell(d[37 + p]);
        placed[p] = NOBODY;
        for (i = 0; i < 4; i += 2) {
            uint8_t t = d[44 + p * 4 + i], a = d[45 + p * 4 + i];
            if (t == C_ROW || t == C_COL) {
                uint8_t is_row = (t == C_ROW);
                if (sym & 4) is_row = !is_row;
                if (is_row) { t = C_ROW; if (sym & 2) a = n - 1 - a; }
                else        { t = C_COL; if (sym & 1) a = n - 1 - a; }
            }
            clue[p][i] = t;
            clue[p][i + 1] = a;
        }
    }
    murderer = d[43];
    for (i = 0; i < 12; i++) pool[i] = i;
    shuffle(pool, 12);
    for (i = 0; i < 5; i++) room_name[i] = pool[i];
    shuffle(pool, 12);
    for (p = 0; p < 6; p++) person_name[p] = pool[p];
    cx = cy = 0;
    sel = 0;
    errors = hints = 0;
    seconds = 0;
    frames = 0;
}

/* ------------------------------------------------------------ Hinweistext */
static void build_clue(uint8_t p) {
    t_clear();
    for (uint8_t k = 0; k < 4; k += 2) {
        uint8_t t = clue[p][k], a = clue[p][k + 1];
        if (t == C_NONE) continue;
        if (tlen) t_add(" ");
        switch (t) {
        case C_ROOM:    t_add("WAR "); t_add(room_in[room_name[a]]); t_add("."); break;
        case C_NOTROOM: t_add("WAR NICHT "); t_add(room_in[room_name[a]]); t_add("."); break;
        case C_ON:      t_add(on_text[a]); break;
        case C_BESIDE:  t_add("WAR NEBEN "); t_add(obj_dat[a]); t_add("."); break;
        case C_ROW:     t_add("WAR IN DER "); t_num(a + 1); t_add(". REIHE VON OBEN."); break;
        case C_COL:     t_add("WAR IN DER "); t_num(a + 1); t_add(". SPALTE VON LINKS."); break;
        case C_ALONE:   t_add("WAR ALLEIN IM RAUM."); break;
        case C_WITH:
            t_add("WAR IM SELBEN RAUM WIE ");
            t_add(a == VICTIM ? "DAS OPFER" : names[person_name[a]]);
            t_add(".");
            break;
        case C_FLOOR:   t_add("STAND AUF FREIEM BODEN."); break;
        }
    }
}

static void draw_clue(void) {
    fill_bkg_rect(0, TEXT_Y, 20, 1, 0);
    t_clear();
    t_add(pname(sel));
    t_add(":");
    print(1, TEXT_Y, text);
    attr_rect(0, TEXT_Y, 20, 1, PAL_HI);
    build_clue(sel);
    print_wrapped(text, TEXT_Y + 1, 4);
}

/* ------------------------------------------------------------ Raster */
static uint8_t person_at(uint8_t i) {
    for (uint8_t p = 0; p < n; p++)
        if (placed[p] == i) return p;
    return NOBODY;
}

static void draw_cell(uint8_t i) {
    uint8_t r = i / n, c = i % n;
    uint8_t rm = room[i];
    uint8_t top = (r == 0) || room[i - n] != rm;
    uint8_t bot = (r == n - 1) || room[i + n] != rm;
    uint8_t lef = (c == 0) || room[i - 1] != rm;
    uint8_t rig = (c == n - 1) || room[i + 1] != rm;
    uint8_t o = obj[i];
    uint8_t v = o;
    if (mark[i] && o <= O_CARPET) v = 8 + o;
    uint8_t base = CELL_BASE + v * 16;
    uint8_t t[4], a[4];
    t[0] = base + 0  + (top | (lef << 1));
    t[1] = base + 4  + (top | (rig << 1));
    t[2] = base + 8  + (bot | (lef << 1));
    t[3] = base + 12 + (bot | (rig << 1));
    a[0] = a[1] = a[2] = a[3] = rm;
    uint8_t x = GX + c * 2, y = GY + r * 2;
    set_bkg_tiles(x, y, 2, 2, t);
    VBK_REG = VBK_ATTRIBUTES;
    set_bkg_tiles(x, y, 2, 2, a);
    VBK_REG = VBK_TILES;
}

static void draw_info(void) {
    uint8_t i = cy * n + cx;
    t_clear();
    t_add(room_short[room_name[room[i]]]);
    if (obj[i]) { t_add(": "); t_add(obj_name[obj[i]]); }
    fill_bkg_rect(0, 0, 20, 1, 0);
    print(1, 0, text);
}

/* ------------------------------------------------------------ Sprites */
static void token_sprites(uint8_t s, uint8_t p) {
    uint8_t tile;
    uint8_t pal = p == VICTIM ? 5 : p;
    if (p == VICTIM) tile = SPR_SKULL;
    else tile = SPR_TOKEN + person_name[p] * 4;
    set_sprite_tile(s, tile);
    set_sprite_tile(s + 1, tile + 2);
    set_sprite_prop(s, pal);
    set_sprite_prop(s + 1, pal);
}

static void move_pair(uint8_t s, uint8_t x, uint8_t y) {
    move_sprite(s, x, y);
    move_sprite(s + 1, x + 8, y);
}

static void place_tokens(void) {
    for (uint8_t p = 0; p < 6; p++) {
        uint8_t s = SPR_GRID + p * 2;
        if (p < n && placed[p] != NOBODY) {
            uint8_t i = placed[p];
            move_pair(s, (GX + (i % n) * 2) * 8 + 8, (GY + (i / n) * 2) * 8 + 16);
        } else {
            move_pair(s, 0, 0);
        }
    }
}

static void place_cursor(void) {
    move_pair(SPR_CURSOR, (GX + cx * 2) * 8 + 8, (GY + cy * 2) * 8 + 16);
}

static void cursor_pal(uint8_t pal) {
    set_sprite_prop(SPR_CURSOR, pal);
    set_sprite_prop(SPR_CURSOR + 1, pal | S_FLIPX);
}

/* ------------------------------------------------------------ Seitenleiste */
static void draw_panel(void) {
    for (uint8_t p = 0; p < n; p++) {
        uint8_t y = GY + p * 2;
        fill_bkg_rect(PANEL_X + 2, y, 5, 2, 0);
        print(PANEL_X + 2, y, pname(p));
        uint8_t pal = PAL_TEXT;
        if (p == sel) pal = PAL_HI;
        else if (placed[p] != NOBODY) pal = PAL_GREY;
        attr_rect(PANEL_X + 2, y, 5, 1, pal);
    }
}

/* ------------------------------------------------------------ Bildschirme */
static void clear_screen(void) {
    fill_bkg_rect(0, 0, 20, 18, 0);
    attr_rect(0, 0, 20, 18, PAL_TEXT);
}

static void hide_sprites_all(void) {
    for (uint8_t i = 0; i < 40; i++) move_sprite(i, 0, 0);
}

static void big_word(uint8_t x, uint8_t y, const char *w, uint8_t pal) {
    while (*w) {
        uint8_t k = 0;
        while (TITLE_LETTERS[k] != *w) k++;
        uint8_t t = CELL_BASE + k * 4;
        set_bkg_tile_xy(x, y, t);
        set_bkg_tile_xy(x + 1, y, t + 1);
        set_bkg_tile_xy(x, y + 1, t + 2);
        set_bkg_tile_xy(x + 1, y + 1, t + 3);
        attr_rect(x, y, 2, 2, pal);
        x += 2;
        w++;
    }
}

static void draw_title_sel(void) {
    for (uint8_t i = 0; i < 3; i++) {
        set_bkg_tile_xy(3, 11 + i, i == level ? ch2tile('>') : 0);
        attr_rect(5, 11 + i, 11, 1, i == level ? PAL_HI : PAL_TEXT);
    }
}

static void show_title(void) {
    DISPLAY_OFF;
    HIDE_WIN;
    hide_sprites_all();
    set_bkg_data(0, T_HLINE + 1, bg_tiles);
    set_bkg_data(CELL_BASE, TITLE_TILE_COUNT, title_tiles);
    set_bkg_palette(0, 8, bg_pal);
    clear_screen();
    /* Titel: Raumfarben als Hintergrund der Buchstaben */
    big_word(5, 1, "KRIMI", 3);
    big_word(4, 4, "RASTER", 1);
    print(3, 7, "EIN LOGIK-KRIMI");
    fill_bkg_rect(1, 8, 18, 1, T_HLINE);
    print(3, 9, "SCHWIERIGKEIT");
    print(5, 11, "LEICHT  5X5");
    print(5, 12, "MITTEL  6X6");
    print(5, 13, "SCHWER  6X6");
    print(3, 15, "START: SPIELEN");
    print(3, 16, "SELECT: REGELN");
    draw_title_sel();
    DISPLAY_ON;
    state = ST_TITLE;
}

static void show_help1(void) {
    DISPLAY_OFF;
    clear_screen();
    print(1, 0, "SO WIRD ERMITTELT");
    attr_rect(0, 0, 20, 1, PAL_HI);
    print(1, 2, "SETZE ALLE PERSONEN");
    print(1, 3, "INS RASTER. JEDE");
    print(1, 4, "ZEILE UND SPALTE");
    print(1, 5, "HAT GENAU EINE.");
    print(1, 7, "AUF PFLANZE, TISCH,");
    print(1, 8, "REGAL, FERNSEHER");
    print(1, 9, "STEHT NIEMAND.");
    print(1, 11, "ALLE HINWEISE SIND");
    print(1, 12, "WAHR. NEBEN HEISST:");
    print(1, 13, "DIREKT DANEBEN IM");
    print(1, 14, "SELBEN RAUM.");
    print(1, 15, "TAETER: ALLEIN MIT");
    print(1, 16, "DEM OPFER IM RAUM.");
    attr_rect(0, 15, 20, 2, 3);
    print(10, 17, "A: WEITER");
    DISPLAY_ON;
    state = ST_HELP1;
}

static void show_help2(void) {
    DISPLAY_OFF;
    clear_screen();
    print(1, 0, "STEUERUNG");
    attr_rect(0, 0, 20, 1, PAL_HI);
    print(1, 2, "KREUZ: FELD");
    print(1, 3, "A: PERSON SETZEN");
    print(1, 4, "   ODER WEGNEHMEN");
    print(1, 5, "B: FELD MIT X");
    print(1, 6, "   AUSSCHLIESSEN");
    print(1, 7, "SELECT: NAECHSTE");
    print(1, 8, "   PERSON WAEHLEN");
    print(1, 9, "START: PAUSE, TIPP");
    fill_bkg_rect(1, 11, 18, 1, T_HLINE);
    print(1, 12, "OBEN STEHT DER RAUM");
    print(1, 13, "UNTER DEM CURSOR,");
    print(1, 14, "UNTEN DER HINWEIS");
    print(1, 15, "DER GEWAEHLTEN");
    print(1, 16, "PERSON.");
    print(9, 17, "A: ZURUECK");
    DISPLAY_ON;
    state = ST_HELP2;
}

static void refresh_all(void) {
    for (uint8_t i = 0; i < n * n; i++) draw_cell(i);
    draw_panel();
    draw_info();
    draw_clue();
    place_tokens();
    place_cursor();
}

static void start_game(void) {
    initrand(((uint16_t)DIV_REG << 8) | (uint8_t)(frames ^ blink ^ LY_REG));
    load_case();
    DISPLAY_OFF;
    HIDE_WIN;
    set_bkg_data(0, GAME_TILE_COUNT, bg_tiles);
    clear_screen();
    for (uint8_t p = 0; p < n; p++) {
        token_sprites(SPR_GRID + p * 2, p);
        token_sprites(SPR_PANEL + p * 2, p);
        move_pair(SPR_PANEL + p * 2, PANEL_X * 8 + 8, (GY + p * 2) * 8 + 16);
    }
    for (uint8_t p = n; p < 6; p++) move_pair(SPR_PANEL + p * 2, 0, 0);
    set_sprite_tile(SPR_CURSOR, 0);
    set_sprite_tile(SPR_CURSOR + 1, 0);
    cursor_pal(6);
    refresh_all();
    DISPLAY_ON;
    state = ST_GAME;
}

/* ------------------------------------------------------------ Fenster */
static void win_open(void) {
    fill_win_rect(0, 0, 20, 5, 0);
    fill_win_rect(0, 0, 20, 1, T_HLINE);
    VBK_REG = VBK_ATTRIBUTES;
    fill_win_rect(0, 0, 20, 5, PAL_TEXT);
    VBK_REG = VBK_TILES;
    move_win(7, TEXT_Y * 8);
    SHOW_WIN;
}

static void win_close(void) {
    HIDE_WIN;
    state = ST_GAME;
}

static void draw_pause_sel(void) {
    for (uint8_t i = 0; i < 3; i++)
        set_win_tile_xy(1, 2 + i, i == menu_sel ? ch2tile('>') : 0);
}

static void open_pause(void) {
    char t[6];
    win_open();
    t_clear();
    t_add("FALL ");
    t_num(case_no);
    print_win(1, 1, text);
    fmt_time(t);
    print_win(10, 1, "ZEIT");
    print_win(15, 1, t);
    print_win(2, 2, "WEITER");
    print_win(2, 3, "TIPP");
    print_win(2, 4, "NEUER FALL");
    menu_sel = 0;
    draw_pause_sel();
    state = ST_PAUSE;
}

static void draw_accuse(void) {
    fill_win_rect(0, 2, 20, 1, 0);
    t_clear();
    t_add("< ");
    t_add(names[person_name[accuse_sel]]);
    t_add(" >");
    print_win((20 - tlen) / 2, 2, text);
}

static void open_accuse(void) {
    win_open();
    print_win(1, 1, "WER IST DER TAETER?");
    print_win(1, 4, "KREUZ/A: ANKLAGEN");
    accuse_sel = 0;
    draw_accuse();
    jingle_pos = 0;
    jingle_timer = 0;
    state = ST_ACCUSE;
}

static void open_wrong(void) {
    win_open();
    print_win(1, 1, "DAS PASST NOCH");
    print_win(1, 2, "NICHT. PRUEFE DIE");
    print_win(1, 3, "HINWEISE!");
    print_win(10, 4, "A: WEITER");
    noise();
    state = ST_WRONG;
}

static void show_win(void) {
    char t[6];
    win_open();
    t_clear();
    t_add("FALL ");
    t_num(case_no);
    t_add(" GELOEST!");
    print_win(1, 1, text);
    VBK_REG = VBK_ATTRIBUTES;
    fill_win_rect(0, 1, 20, 1, PAL_HI);
    VBK_REG = VBK_TILES;
    t_clear();
    t_add(names[person_name[murderer]]);
    t_add(" WAR ES.");
    print_win(1, 2, text);
    fmt_time(t);
    t_clear();
    t_add("ZEIT ");
    t_add(t);
    t_add(" FEHLER ");
    t_num(errors > 99 ? 99 : errors);
    print_win(1, 3, text);
    print_win(1, 4, "A: NEUER FALL");
    jingle_pos = 0;
    jingle_timer = 0;
    state = ST_WIN;
}

/* ------------------------------------------------------------ Spiellogik */
static uint8_t all_placed(void) {
    for (uint8_t p = 0; p < n; p++)
        if (placed[p] == NOBODY) return 0;
    return 1;
}

static uint8_t correct(void) {
    for (uint8_t p = 0; p < n; p++)
        if (placed[p] != sol[p]) return 0;
    return 1;
}

static void select_person(uint8_t p) {
    sel = p;
    draw_panel();
    draw_clue();
}

static void next_unplaced(void) {
    for (uint8_t k = 1; k <= n; k++) {
        uint8_t p = (sel + k) % n;
        if (placed[p] == NOBODY) { select_person(p); return; }
    }
    draw_panel();
}

static void after_placement(void) {
    place_tokens();
    if (all_placed()) {
        draw_panel();
        if (correct()) open_accuse();
        else { if (errors < 99) errors++; open_wrong(); }
    } else {
        next_unplaced();
    }
}

static void press_a(void) {
    uint8_t i = cy * n + cx;
    uint8_t p = person_at(i);
    if (p != NOBODY) {
        /* Person aufnehmen */
        placed[p] = NOBODY;
        place_tokens();
        select_person(p);
        snd_back();
        return;
    }
    if (obj[i] > O_CARPET) { noise(); return; }
    /* Zeile/Spalte schon belegt? */
    for (uint8_t q = 0; q < n; q++) {
        if (q == sel || placed[q] == NOBODY) continue;
        if (placed[q] / n == cy || placed[q] % n == cx) { noise(); return; }
    }
    placed[sel] = i;
    if (mark[i]) { mark[i] = 0; draw_cell(i); }
    snd_ok();
    after_placement();
}

static void press_b(void) {
    uint8_t i = cy * n + cx;
    if (person_at(i) != NOBODY || obj[i] > O_CARPET) { noise(); return; }
    mark[i] ^= 1;
    draw_cell(i);
    snd_move();
}

static void give_hint(void) {
    uint8_t p;
    for (p = 0; p < n; p++)
        if (placed[p] != sol[p]) break;
    if (p == n) return;
    uint8_t target = sol[p];
    for (uint8_t q = 0; q < n; q++) {
        if (q == p || placed[q] == NOBODY) continue;
        if (placed[q] / n == target / n || placed[q] % n == target % n) placed[q] = NOBODY;
    }
    placed[p] = target;
    mark[target] = 0;
    draw_cell(target);
    cx = target % n;
    cy = target / n;
    sel = p;
    if (hints < 99) hints++;
    win_close();
    place_cursor();
    draw_info();
    draw_clue();
    snd_ok();
    after_placement();
}

static void update_game(void) {
    uint8_t moved = 0;
    if (pressed & J_LEFT)  { cx = cx ? cx - 1 : n - 1; moved = 1; }
    if (pressed & J_RIGHT) { cx = cx < n - 1 ? cx + 1 : 0; moved = 1; }
    if (pressed & J_UP)    { cy = cy ? cy - 1 : n - 1; moved = 1; }
    if (pressed & J_DOWN)  { cy = cy < n - 1 ? cy + 1 : 0; moved = 1; }
    if (moved) {
        place_cursor();
        draw_info();
        snd_move();
    }
    if (pressed & J_A) press_a();
    else if (pressed & J_B) press_b();
    else if (pressed & J_SELECT) { select_person((sel + 1) % n); snd_move(); }
    else if (pressed & J_START) { open_pause(); snd_ok(); }
}

static void update_pause(void) {
    if (pressed & J_UP)   { menu_sel = menu_sel ? menu_sel - 1 : 2; draw_pause_sel(); snd_move(); }
    if (pressed & J_DOWN) { menu_sel = menu_sel < 2 ? menu_sel + 1 : 0; draw_pause_sel(); snd_move(); }
    if (pressed & (J_B | J_START)) { win_close(); snd_back(); return; }
    if (pressed & J_A) {
        if (menu_sel == 0) { win_close(); snd_back(); }
        else if (menu_sel == 1) give_hint();
        else { snd_ok(); show_title(); }
    }
}

static void update_accuse(void) {
    uint8_t suspects = n - 1;
    if (pressed & J_LEFT)  { accuse_sel = accuse_sel ? accuse_sel - 1 : suspects - 1; draw_accuse(); snd_move(); }
    if (pressed & J_RIGHT) { accuse_sel = accuse_sel < suspects - 1 ? accuse_sel + 1 : 0; draw_accuse(); snd_move(); }
    if (pressed & J_A) {
        if (accuse_sel == murderer) {
            show_win();
        } else {
            if (errors < 99) errors++;
            noise();
            fill_win_rect(0, 3, 20, 1, 0);
            print_win(1, 3, "FALSCH VERDAECHTIGT!");
        }
    }
}

static void tick_clock(void) {
    if (++frames >= 60) {
        frames = 0;
        if (seconds < 5999) seconds++;
    }
}

/* ------------------------------------------------------------ main */
void main(void) {
    if (_cpu != CGB_TYPE) {
        /* Nur fuer Game Boy Color */
        set_bkg_data(0, T_HLINE + 1, bg_tiles);
        fill_bkg_rect(0, 0, 20, 18, 0);
        print(1, 7, "BITTE EINEN GAME BOY");
        print(1, 8, "COLOR VERWENDEN.");
        SHOW_BKG;
        DISPLAY_ON;
        while (1) vsync();
    }
    cpu_fast();
    set_bkg_palette(0, 8, bg_pal);
    set_sprite_palette(0, 8, spr_pal);
    LCDC_REG &= ~LCDCF_BG8000;
    set_sprite_data(0, SPR_TILE_COUNT, spr_tiles);
    SPRITES_8x16;
    SHOW_BKG;
    SHOW_SPRITES;
    snd_init();

    level = 0;
    show_title();

    while (1) {
        vsync();
        read_keys();
        snd_tick();
        blink++;
        switch (state) {
        case ST_TITLE:
            frames++;
            if (pressed & J_UP)   { level = level ? level - 1 : 2; draw_title_sel(); snd_move(); }
            if (pressed & J_DOWN) { level = level < 2 ? level + 1 : 0; draw_title_sel(); snd_move(); }
            if (pressed & J_SELECT) { snd_ok(); show_help1(); }
            else if (pressed & (J_START | J_A)) { snd_ok(); start_game(); }
            break;
        case ST_HELP1:
            if (pressed & (J_A | J_START | J_SELECT)) { snd_ok(); show_help2(); }
            else if (pressed & J_B) { snd_back(); show_title(); }
            break;
        case ST_HELP2:
            if (pressed & (J_A | J_B | J_START | J_SELECT)) { snd_back(); show_title(); }
            break;
        case ST_GAME:
            tick_clock();
            if ((blink & 15) == 0) cursor_pal((blink & 16) ? 7 : 6);
            update_game();
            break;
        case ST_PAUSE:
            update_pause();
            break;
        case ST_WRONG:
            tick_clock();
            if (pressed & (J_A | J_B | J_START)) { win_close(); snd_back(); }
            break;
        case ST_ACCUSE:
            update_accuse();
            break;
        case ST_WIN:
            if (pressed & (J_A | J_START)) { snd_ok(); show_title(); }
            break;
        }
    }
}
