/*
 * SUDOKU fuer den Game Boy Color
 * Gebaut mit GBDK-2020.
 */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include <rand.h>
#include "tiles.h"
#include "puzzles.h"

/* ------------------------------------------------------------ Konstanten */
#define PAL_GIVEN     0
#define PAL_USER      1
#define PAL_ERROR     2
#define PAL_PEER      3   /* +1 = Spielerzahl */
#define PAL_SAME      5   /* +1 = Spielerzahl */
#define PAL_DIM       7

#define SPR_CURSOR    0   /* Sprites 0-3   */
#define SPR_PAD       4   /* Sprites 4-39  */

#define FONT_DIGIT    27  /* Kachel der Ziffer '0' in der Schrift */

#define PANEL_BLANK_L ((uint8_t)(PANEL_L + 10))
#define PANEL_CLOCK_L ((uint8_t)(PANEL_L + 11))
#define PANEL_CROSS_L ((uint8_t)(PANEL_L + 12))
#define PANEL_CLOCK_R ((uint8_t)(PANEL_R + 0))
#define PANEL_CROSS_R ((uint8_t)(PANEL_R + 1))
#define PANEL_MINI ((uint8_t)(PANEL_R + 2))
#define PANEL_DIGITS_Y 8

enum { ST_TITLE, ST_HELP, ST_GAME, ST_PAD, ST_PAUSE, ST_WIN };

/* ------------------------------------------------------------ Paletten */
static const palette_color_t bg_pal[] = {
    /* weiss,           duenne Linie,      dicke Linie,      Ziffer          */
    RGB(31, 31, 31), RGB(21, 23, 27), RGB(5, 7, 15),  RGB(2, 2, 6),    /* 0 Vorgabe   */
    RGB(31, 31, 31), RGB(21, 23, 27), RGB(5, 7, 15),  RGB(3, 11, 30),  /* 1 Spieler   */
    RGB(31, 31, 31), RGB(21, 23, 27), RGB(5, 7, 15),  RGB(29, 3, 3),   /* 2 Fehler    */
    RGB(24, 28, 31), RGB(19, 22, 27), RGB(5, 7, 15),  RGB(2, 2, 6),    /* 3 Zeile/Sp. */
    RGB(24, 28, 31), RGB(19, 22, 27), RGB(5, 7, 15),  RGB(3, 11, 30),  /* 4           */
    RGB(31, 28, 14), RGB(24, 22, 12), RGB(5, 7, 15),  RGB(2, 2, 6),    /* 5 gleiche Z */
    RGB(31, 28, 14), RGB(24, 22, 12), RGB(5, 7, 15),  RGB(3, 11, 30),  /* 6           */
    RGB(31, 31, 31), RGB(21, 23, 27), RGB(5, 7, 15),  RGB(20, 20, 22), /* 7 grau      */
};
static const palette_color_t spr_pal[] = {
    RGB(0, 0, 0), RGB(31, 15, 0),  RGB(0, 0, 0), RGB(0, 0, 0),   /* 0 Cursor        */
    RGB(0, 0, 0), RGB(31, 22, 10), RGB(0, 0, 0), RGB(5, 7, 15),  /* 1 Taste hell    */
    RGB(0, 0, 0), RGB(29, 18, 6),  RGB(0, 0, 0), RGB(5, 7, 15),  /* 2 Taste dunkel  */
    RGB(0, 0, 0), RGB(5, 7, 15),   RGB(0, 0, 0), RGB(31, 31, 31),/* 3 Taste gewaehlt*/
    RGB(0, 0, 0), RGB(29, 3, 3),   RGB(0, 0, 0), RGB(0, 0, 0),   /* 4 Cursor blink  */
};

/* ------------------------------------------------------------ Zustand */
static uint8_t is_cgb;
static uint8_t state;
static uint8_t level;
static uint8_t sol[81];
static uint8_t cur[81];
static uint8_t given[81];
static uint8_t cx, cy;
static uint8_t errors, hints;
static uint8_t frames;
static uint16_t seconds;
static uint8_t menu_sel;
static uint8_t pad_sel, pad_x, pad_y;
static uint8_t last_digit = 5;
static uint8_t last_puzzle[3] = {255, 255, 255};
static uint8_t keys, prev_keys, pressed;
static uint8_t rep_timer;
static uint8_t blink;
static uint8_t buf[18 * 18];

/* ------------------------------------------------------------ Ton */
static const uint16_t jingle[] = {1797, 1849, 1881, 1923, 0, 1881, 1923, 0};
static uint8_t jingle_pos = 255, jingle_timer;

static void snd_init(void) {
    NR52_REG = 0x80;
    NR51_REG = 0xFF;
    NR50_REG = 0x77;
}

static void beep(uint16_t freq, uint8_t vol) {
    NR21_REG = 0x80 | 0x30;            /* 50% Puls, kurze Laenge */
    NR22_REG = (vol << 4) | 0x01;
    NR23_REG = (uint8_t)freq;
    NR24_REG = 0xC0 | (uint8_t)(freq >> 8);
}

static void noise(void) {
    NR41_REG = 0x20;
    NR42_REG = 0xA2;
    NR43_REG = 0x63;
    NR44_REG = 0xC0;
}

static void snd_move(void)  { beep(1985, 5); }
static void snd_ok(void)    { beep(1899, 10); }
static void snd_back(void)  { beep(1750, 6); }

static void snd_tick(void) {
    if (jingle_pos == 255) return;
    if (jingle_timer) { jingle_timer--; return; }
    if (jingle_pos >= sizeof(jingle) / sizeof(jingle[0])) { jingle_pos = 255; return; }
    uint16_t f = jingle[jingle_pos++];
    jingle_timer = 7;
    if (f) {
        NR10_REG = 0x00;
        NR11_REG = 0x80;
        NR12_REG = 0xF3;
        NR13_REG = (uint8_t)f;
        NR14_REG = 0x80 | (uint8_t)(f >> 8);
    }
}

/* ------------------------------------------------------------ Hilfen */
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
    }
    return 0;
}

static void print(uint8_t x, uint8_t y, const char *s) {
    while (*s) set_bkg_tile_xy(x++, y, ch2tile(*s++));
}

static void print_win(uint8_t x, uint8_t y, const char *s) {
    while (*s) set_win_tile_xy(x++, y, ch2tile(*s++));
}

static void attr_rect(uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t pal) {
    if (!is_cgb) return;
    VBK_REG = VBK_ATTRIBUTES;
    fill_bkg_rect(x, y, w, h, pal);
    VBK_REG = VBK_TILES;
}

static void num2(char *s, uint8_t v) {
    if (v > 99) v = 99;
    s[0] = '0' + v / 10;
    s[1] = '0' + v % 10;
}

/* "MM:SS" in s[0..4] */
static void fmt_time(char *s) {
    uint16_t m = seconds / 60;
    num2(s, m > 99 ? 99 : (uint8_t)m);
    s[2] = ':';
    num2(s + 3, (uint8_t)(seconds % 60));
}

static void shuffle(uint8_t *a, uint8_t n) {
    for (uint8_t i = n - 1; i > 0; i--) {
        uint8_t j = rand() % (i + 1);
        uint8_t t = a[i]; a[i] = a[j]; a[j] = t;
    }
}

static void read_keys(void) {
    prev_keys = keys;
    keys = joypad();
    pressed = keys & ~prev_keys;
    /* Steuerkreuz mit Tastenwiederholung */
    uint8_t dpad = keys & (J_UP | J_DOWN | J_LEFT | J_RIGHT);
    if (pressed & dpad) {
        rep_timer = 18;
    } else if (dpad) {
        if (--rep_timer == 0) {
            pressed |= dpad;
            rep_timer = 5;
        }
    }
}

static void clear_screen(void) {
    fill_bkg_rect(0, 0, 20, 18, 0);
    attr_rect(0, 0, 20, 18, PAL_GIVEN);
}

static void hide_all_sprites(void) {
    for (uint8_t i = 0; i < 40; i++) move_sprite(i, 0, 0);
}

/* ------------------------------------------------------------ Raetsel laden */
static void load_puzzle(void) {
    uint8_t idx;
    uint8_t perm[9], band[3], stack[3], rin[9], cin[9];
    uint8_t rowmap[9], colmap[9];
    uint8_t i, r, c;

    do { idx = rand() % PUZZLES_PER_LEVEL; } while (idx == last_puzzle[level]);
    last_puzzle[level] = idx;

    for (i = 0; i < 9; i++) { perm[i] = i + 1; rin[i] = cin[i] = i % 3; }
    for (i = 0; i < 3; i++) { band[i] = stack[i] = i; }
    shuffle(perm, 9);
    shuffle(band, 3);
    shuffle(stack, 3);
    for (i = 0; i < 9; i += 3) { shuffle(rin + i, 3); shuffle(cin + i, 3); }
    for (i = 0; i < 9; i++) {
        rowmap[i] = band[i / 3] * 3 + rin[i];
        colmap[i] = stack[i / 3] * 3 + cin[i];
    }
    uint8_t transpose = rand() & 1;
    const uint8_t *src = puzzle_data[level][idx];

    i = 0;
    for (r = 0; r < 9; r++) {
        for (c = 0; c < 9; c++, i++) {
            uint8_t sr = rowmap[r], sc = colmap[c];
            uint8_t v = transpose ? src[sc * 9 + sr] : src[sr * 9 + sc];
            sol[i] = perm[(v & 0x0F) - 1];
            given[i] = v & 0x10;
            cur[i] = given[i] ? sol[i] : 0;
        }
    }
    cx = cy = 4;
    errors = hints = 0;
    seconds = 0;
    frames = 0;
}

/* ------------------------------------------------------------ Spielfeld */
static uint8_t edge(uint8_t n) {
    if (n == 0) return 0;
    return (n % 3 == 0) ? 2 : 1;
}

static void cell_tiles(uint8_t i, uint8_t *t, uint8_t stride) {
    uint8_t r = i / 9, c = i % 9;
    uint8_t l = edge(c), tp = edge(r);
    uint8_t base = CELL_BASE + cur[i] * 16;
    t[0] = base + l * 3 + tp;
    t[1] = base + 9 + tp;
    t[stride] = base + 12 + l;
    t[stride + 1] = base + 15;
}

static void draw_cell(uint8_t i) {
    uint8_t t[4];
    cell_tiles(i, t, 2);
    set_bkg_tiles((i % 9) * 2, (i / 9) * 2, 2, 2, t);
}

static void draw_grid(void) {
    for (uint8_t i = 0; i < 81; i++) {
        cell_tiles(i, buf + (i / 9) * 36 + (i % 9) * 2, 18);
    }
    set_bkg_tiles(0, 0, 18, 18, buf);
}

/* Attribut-Puffer: 18 Zeilen x 32 Spalten, 16-Byte-ausgerichtet fuer GBC-DMA.
 * Wird in der naechsten VBlank-Phase per DMA in die Attributkarte kopiert. */
#define ATTR_ROWS 18
__at(0xD000) uint8_t attr_buf[ATTR_ROWS * 32];
static uint8_t attr_dirty;
static const uint8_t div3[9] = {0, 0, 0, 1, 1, 1, 2, 2, 2};

static void attr_flush(void) {
    VBK_REG = VBK_ATTRIBUTES;
    HDMA1_REG = 0xD0;
    HDMA2_REG = 0x00;
    HDMA3_REG = 0x98;
    HDMA4_REG = 0x00;
    HDMA5_REG = (ATTR_ROWS * 32 / 16) - 1;   /* allgemeine DMA, blockiert bis fertig */
    VBK_REG = VBK_TILES;
    attr_dirty = 0;
}

static void draw_attrs(void) {
    if (!is_cgb) return;
    uint8_t sel = cur[cy * 9 + cx];
    uint8_t bcy = div3[cy], bcx = div3[cx];
    uint8_t i = 0;
    uint8_t *row = attr_buf;
    for (uint8_t r = 0; r < 9; r++, row += 64) {
        uint8_t prow = (r == cy);
        uint8_t pbox = (div3[r] == bcy);
        uint8_t *q = row;
        for (uint8_t c = 0; c < 9; c++, i++, q += 2) {
            uint8_t v = cur[i];
            uint8_t user = given[i] ? 0 : 1;
            uint8_t p;
            if (v && user && v != sol[i]) p = PAL_ERROR;
            else if (sel && v == sel) p = PAL_SAME + user;
            else if (prow || c == cx || (pbox && div3[c] == bcx)) p = PAL_PEER + user;
            else p = PAL_GIVEN + user;
            q[0] = q[1] = q[32] = q[33] = p;
        }
    }
    attr_dirty = 1;
}

static void panel_attr(uint8_t y, uint8_t pal) {
    uint8_t *q = attr_buf + (uint16_t)y * 32 + 18;
    q[0] = q[1] = pal;
    attr_dirty = 1;
}

/* ------------------------------------------------------------ Seitenleiste */
static void draw_two(uint8_t y, uint8_t v) {
    if (v > 99) v = 99;
    set_bkg_tile_xy(18, y, PANEL_L + v / 10);
    set_bkg_tile_xy(19, y, FONT_DIGIT + v % 10);
}

static void draw_time(void) {
    uint16_t m = seconds / 60;
    draw_two(1, m > 99 ? 99 : (uint8_t)m);
    draw_two(2, (uint8_t)(seconds % 60));
}

static void draw_errors(void) {
    draw_two(5, errors);
}

static void draw_counts(void) {
    uint8_t cnt[10];
    uint8_t i;
    for (i = 0; i < 10; i++) cnt[i] = 0;
    for (i = 0; i < 81; i++) cnt[cur[i]]++;
    for (i = 1; i <= 9; i++) {
        uint8_t y = PANEL_DIGITS_Y + i - 1;
        uint8_t rem = cnt[i] >= 9 ? 0 : 9 - cnt[i];
        set_bkg_tile_xy(18, y, PANEL_L + i);
        set_bkg_tile_xy(19, y, rem ? PANEL_MINI + rem : 0);
        panel_attr(y, rem ? PAL_GIVEN : PAL_DIM);
    }
}

static void draw_panel(void) {
    for (uint8_t y = 0; y < 18; y++) {
        set_bkg_tile_xy(18, y, PANEL_BLANK_L);
        set_bkg_tile_xy(19, y, 0);
    }
    for (uint8_t y = 0; y < 18; y++) panel_attr(y, PAL_GIVEN);
    set_bkg_tile_xy(18, 0, PANEL_CLOCK_L);
    set_bkg_tile_xy(19, 0, PANEL_CLOCK_R);
    set_bkg_tile_xy(18, 4, PANEL_CROSS_L);
    set_bkg_tile_xy(19, 4, PANEL_CROSS_R);
    panel_attr(4, PAL_ERROR);
    panel_attr(5, PAL_ERROR);
    draw_time();
    draw_errors();
    draw_counts();
}

/* ------------------------------------------------------------ Sprites */
static void place_cursor(void) {
    uint8_t x = cx * 16 + 8, y = cy * 16 + 16;
    move_sprite(SPR_CURSOR + 0, x, y);
    move_sprite(SPR_CURSOR + 1, x + 8, y);
    move_sprite(SPR_CURSOR + 2, x, y + 8);
    move_sprite(SPR_CURSOR + 3, x + 8, y + 8);
}

static void hide_cursor(void) {
    for (uint8_t i = 0; i < 4; i++) move_sprite(SPR_CURSOR + i, 0, 0);
}

static void cursor_palette(uint8_t p) {
    set_sprite_prop(SPR_CURSOR + 0, p);
    set_sprite_prop(SPR_CURSOR + 1, p | S_FLIPX);
    set_sprite_prop(SPR_CURSOR + 2, p | S_FLIPY);
    set_sprite_prop(SPR_CURSOR + 3, p | S_FLIPX | S_FLIPY);
}

static void draw_pad(void) {
    for (uint8_t k = 0; k < 9; k++) {
        uint8_t x = pad_x + (k % 3) * 16 + 8;
        uint8_t y = pad_y + (k / 3) * 16 + 16;
        uint8_t prop;
        if (k + 1 == pad_sel) prop = 3 | S_PALETTE;          /* DMG: OBP1 = invertiert */
        else prop = ((k % 3 + k / 3) & 1) ? 2 : 1;
        uint8_t s = SPR_PAD + k * 4;
        for (uint8_t q = 0; q < 4; q++) {
            set_sprite_tile(s + q, 1 + k * 4 + q);
            set_sprite_prop(s + q, prop);
        }
        move_sprite(s + 0, x, y);
        move_sprite(s + 1, x + 8, y);
        move_sprite(s + 2, x, y + 8);
        move_sprite(s + 3, x + 8, y + 8);
    }
}

static void hide_pad(void) {
    for (uint8_t i = SPR_PAD; i < SPR_PAD + 36; i++) move_sprite(i, 0, 0);
}

/* ------------------------------------------------------------ Bildschirme */
static void show_title(void) {
    static const uint8_t title_pal[6] = {PAL_ERROR, PAL_USER, PAL_ERROR, PAL_USER, PAL_ERROR, PAL_USER};
    static const uint8_t letters[6] = {0, 1, 2, 3, 4, 1}; /* S U D O K U */
    DISPLAY_OFF;
    HIDE_WIN;
    hide_all_sprites();
    set_bkg_data(0, T_HLINE + 1, bg_tiles);
    set_bkg_data(CELL_BASE, TITLE_TILE_COUNT, title_tiles);
    clear_screen();
    for (uint8_t k = 0; k < 6; k++) {
        uint8_t t = CELL_BASE + letters[k] * 4;
        uint8_t x = 4 + k * 2;
        set_bkg_tile_xy(x, 2, t);
        set_bkg_tile_xy(x + 1, 2, t + 1);
        set_bkg_tile_xy(x, 3, t + 2);
        set_bkg_tile_xy(x + 1, 3, t + 3);
        attr_rect(x, 2, 2, 2, title_pal[k]);
    }
    fill_bkg_rect(1, 5, 18, 1, T_HLINE);
    print(2, 6, "DAS ZAHLENRAETSEL");
    print(3, 9, "SCHWIERIGKEIT");
    print(6, 11, "LEICHT");
    print(6, 12, "MITTEL");
    print(6, 13, "SCHWER");
    print(3, 15, "START: SPIELEN");
    print(3, 16, "SELECT: HILFE");
    attr_rect(3, 15, 14, 2, PAL_USER);
    DISPLAY_ON;
    state = ST_TITLE;
}

static void draw_title_sel(void) {
    for (uint8_t i = 0; i < 3; i++) {
        set_bkg_tile_xy(4, 11 + i, i == level ? ch2tile('>') : 0);
        attr_rect(6, 11 + i, 6, 1, i == level ? PAL_SAME : PAL_GIVEN);
    }
}

static void show_help(void) {
    DISPLAY_OFF;
    clear_screen();
    print(5, 0, "SPIELREGELN");
    print(1, 2, "JEDE ZEILE, SPALTE");
    print(1, 3, "UND JEDER 3X3-BLOCK");
    print(1, 4, "ENTHAELT 1 BIS 9.");
    fill_bkg_rect(1, 6, 18, 1, T_HLINE);
    print(1, 7, "KREUZ:  FELD");
    print(1, 8, "A:      ZAHL SETZEN");
    print(1, 9, "B:      ABBRECHEN");
    print(1, 10, "SELECT: LOESCHEN");
    print(1, 11, "START:  PAUSE/TIPP");
    fill_bkg_rect(1, 12, 18, 1, T_HLINE);
    print(1, 13, "ROT:  FALSCHE ZAHL");
    attr_rect(0, 13, 20, 1, PAL_ERROR);
    print(1, 14, "GELB: GLEICHE ZAHL");
    attr_rect(0, 14, 20, 1, PAL_SAME);
    print(1, 15, "BLAU: ZEILE/SPALTE");
    attr_rect(0, 15, 20, 1, PAL_PEER);
    print(4, 17, "A: ZURUECK");
    attr_rect(0, 17, 20, 1, PAL_USER);
    DISPLAY_ON;
    state = ST_HELP;
}

static void start_game(void) {
    initrand(((uint16_t)DIV_REG << 8) | (uint16_t)(frames ^ blink ^ LY_REG));
    load_puzzle();
    DISPLAY_OFF;
    HIDE_WIN;
    set_bkg_data(0, GAME_TILE_COUNT, bg_tiles);
    clear_screen();
    draw_grid();
    draw_attrs();
    draw_panel();
    if (is_cgb) attr_flush();
    for (uint8_t i = 0; i < 4; i++) set_sprite_tile(SPR_CURSOR + i, 0);
    cursor_palette(0);
    place_cursor();
    DISPLAY_ON;
    state = ST_GAME;
}

/* Fenster (Pause/Gewonnen) am unteren Rand */
static void win_frame(void) {
    fill_win_rect(0, 0, 20, 7, 0);
    fill_win_rect(0, 0, 20, 1, T_HLINE);
    if (is_cgb) {
        VBK_REG = VBK_ATTRIBUTES;
        fill_win_rect(0, 0, 20, 7, PAL_GIVEN);
        VBK_REG = VBK_TILES;
    }
    move_win(7, 144 - 56);
}

static void win_time(void) {
    char t[11] = "ZEIT 00:00";
    fmt_time(t + 5);
    print_win(10, 1, t);
}

static void draw_pause_sel(void) {
    for (uint8_t i = 0; i < 3; i++)
        set_win_tile_xy(1, 3 + i, i == menu_sel ? ch2tile('>') : 0);
}

static void open_pause(void) {
    hide_cursor();
    win_frame();
    print_win(1, 1, "PAUSE");
    win_time();
    print_win(2, 3, "WEITER");
    print_win(2, 4, "TIPP");
    print_win(2, 5, "NEUES SPIEL");
    menu_sel = 0;
    draw_pause_sel();
    SHOW_WIN;
    state = ST_PAUSE;
}

static void close_pause(void) {
    HIDE_WIN;
    place_cursor();
    state = ST_GAME;
}

static void show_win(void) {
    char s[10] = "FEHLER 00";
    hide_cursor();
    win_frame();
    print_win(1, 1, "GELOEST!");
    win_time();
    num2(s + 7, errors);
    print_win(1, 3, s);
    s[0] = 'T'; s[1] = 'I'; s[2] = 'P'; s[3] = 'P'; s[4] = 'S'; s[5] = ' '; s[6] = ' ';
    num2(s + 7, hints);
    print_win(11, 3, s);
    print_win(1, 5, "A: NEUES SPIEL");
    if (is_cgb) {
        VBK_REG = VBK_ATTRIBUTES;
        fill_win_rect(1, 1, 8, 1, PAL_ERROR);
        fill_win_rect(1, 5, 14, 1, PAL_USER);
        VBK_REG = VBK_TILES;
    }
    SHOW_WIN;
    jingle_pos = 0;
    jingle_timer = 0;
    state = ST_WIN;
}

/* ------------------------------------------------------------ Spiellogik */
static uint8_t solved(void) {
    for (uint8_t i = 0; i < 81; i++)
        if (cur[i] != sol[i]) return 0;
    return 1;
}

static void after_change(uint8_t i) {
    draw_cell(i);
    draw_attrs();
    draw_counts();
    if (solved()) show_win();
}

static void set_value(uint8_t i, uint8_t d) {
    cur[i] = d;
    if (d) {
        last_digit = d;
        if (d != sol[i]) {
            if (errors < 99) errors++;
            draw_errors();
            noise();
        } else {
            snd_ok();
        }
    } else {
        snd_back();
    }
    after_change(i);
}

static void give_hint(void) {
    uint8_t i = cy * 9 + cx;
    if (given[i] || cur[i] == sol[i]) {
        /* Cursorfeld ist schon richtig: naechstes offene/falsche Feld suchen */
        uint8_t k;
        for (k = 1; k < 81; k++) {
            uint8_t j = (i + k) % 81;
            if (!given[j] && cur[j] != sol[j]) { i = j; break; }
        }
        if (k == 81) return;
        cx = i % 9;
        cy = i / 9;
    }
    cur[i] = sol[i];
    given[i] = 0x10;
    if (hints < 99) hints++;
    snd_ok();
    close_pause();
    after_change(i);
}

static void open_pad(void) {
    uint8_t i = cy * 9 + cx;
    if (given[i]) { snd_back(); return; }
    pad_sel = cur[i] ? cur[i] : last_digit;
    pad_x = (cx <= 4) ? cx * 16 + 16 : cx * 16 - 48;
    int16_t py = (int16_t)cy * 16 - 16;
    if (py < 0) py = 0;
    if (py > 96) py = 96;
    pad_y = (uint8_t)py;
    hide_cursor();
    draw_pad();
    snd_move();
    state = ST_PAD;
}

static void close_pad(void) {
    hide_pad();
    place_cursor();
    if (state == ST_PAD) state = ST_GAME;
}

static void update_game(void) {
    uint8_t moved = 0;
    if (pressed & J_LEFT)  { cx = cx ? cx - 1 : 8; moved = 1; }
    if (pressed & J_RIGHT) { cx = cx < 8 ? cx + 1 : 0; moved = 1; }
    if (pressed & J_UP)    { cy = cy ? cy - 1 : 8; moved = 1; }
    if (pressed & J_DOWN)  { cy = cy < 8 ? cy + 1 : 0; moved = 1; }
    if (moved) {
        place_cursor();
        draw_attrs();
        snd_move();
    }
    if (pressed & J_A) {
        open_pad();
    } else if (pressed & J_SELECT) {
        uint8_t i = cy * 9 + cx;
        if (!given[i] && cur[i]) set_value(i, 0);
    } else if (pressed & J_START) {
        open_pause();
    }
}

static void update_pad(void) {
    uint8_t k = pad_sel - 1;
    uint8_t r = k / 3, c = k % 3;
    if (pressed & J_LEFT)  c = c ? c - 1 : 2;
    if (pressed & J_RIGHT) c = c < 2 ? c + 1 : 0;
    if (pressed & J_UP)    r = r ? r - 1 : 2;
    if (pressed & J_DOWN)  r = r < 2 ? r + 1 : 0;
    if (r * 3 + c + 1 != pad_sel) {
        pad_sel = r * 3 + c + 1;
        draw_pad();
        snd_move();
    }
    if (pressed & J_A) {
        uint8_t i = cy * 9 + cx;
        close_pad();
        if (cur[i] != pad_sel) set_value(i, pad_sel);
    } else if (pressed & J_SELECT) {
        uint8_t i = cy * 9 + cx;
        close_pad();
        if (cur[i]) set_value(i, 0);
    } else if (pressed & (J_B | J_START)) {
        close_pad();
        snd_back();
    }
}

static void update_pause(void) {
    if (pressed & J_UP)   { menu_sel = menu_sel ? menu_sel - 1 : 2; draw_pause_sel(); snd_move(); }
    if (pressed & J_DOWN) { menu_sel = menu_sel < 2 ? menu_sel + 1 : 0; draw_pause_sel(); snd_move(); }
    if (pressed & (J_B | J_START)) { close_pause(); snd_back(); return; }
    if (pressed & J_A) {
        if (menu_sel == 0) { close_pause(); snd_back(); }
        else if (menu_sel == 1) give_hint();
        else { snd_ok(); show_title(); draw_title_sel(); }
    }
}

static void tick_clock(void) {
    if (++frames >= 60) {
        frames = 0;
        if (seconds < 5999) seconds++;
        draw_time();
    }
}

/* ------------------------------------------------------------ main */
void main(void) {
    is_cgb = (_cpu == CGB_TYPE);
    if (is_cgb) {
        cpu_fast();
        set_bkg_palette(0, 8, bg_pal);
        set_sprite_palette(0, 5, spr_pal);
    }
    /* DMG-Paletten: BG normal, OBP0 normal, OBP1 invertiert */
    BGP_REG = 0xE4;
    OBP0_REG = 0xE4;
    OBP1_REG = 0x1C;
    LCDC_REG &= ~LCDCF_BG8000;

    set_sprite_data(0, SPR_TILE_COUNT, spr_tiles);
    SPRITES_8x8;
    SHOW_BKG;
    SHOW_SPRITES;
    snd_init();

    level = 0;
    show_title();
    draw_title_sel();

    while (1) {
        vsync();
        if (attr_dirty) attr_flush();
        read_keys();
        snd_tick();
        blink++;

        switch (state) {
        case ST_TITLE:
            frames++;
            if (pressed & J_UP)   { level = level ? level - 1 : 2; draw_title_sel(); snd_move(); }
            if (pressed & J_DOWN) { level = level < 2 ? level + 1 : 0; draw_title_sel(); snd_move(); }
            if (pressed & J_SELECT) { snd_ok(); show_help(); }
            else if (pressed & (J_START | J_A)) { snd_ok(); start_game(); }
            break;
        case ST_HELP:
            if (pressed & (J_A | J_B | J_START | J_SELECT)) {
                snd_back();
                show_title();
                draw_title_sel();
            }
            break;
        case ST_GAME:
            tick_clock();
            if (is_cgb && (blink & 15) == 0) cursor_palette((blink & 16) ? 4 : 0);
            update_game();
            break;
        case ST_PAD:
            tick_clock();
            update_pad();
            break;
        case ST_PAUSE:
            update_pause();
            break;
        case ST_WIN:
            if (pressed & (J_A | J_START)) {
                snd_ok();
                show_title();
                draw_title_sel();
            }
            break;
        }
    }
}
