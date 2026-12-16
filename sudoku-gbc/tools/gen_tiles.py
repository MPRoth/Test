#!/usr/bin/env python3
"""Erzeugt alle Kachelgrafiken (2bpp) als C-Datei src/tiles.c / tiles.h."""
import sys

FONT = {
    ' ': ["....."] * 7,
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    'J': ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '0': [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    '3': ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    ':': [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    '>': [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."],
    '-': [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    '/': ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    '?': [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ',': [".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."],
}
FONT_ORDER = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:!>-./?,"

MINI = {
    0: ["###", "#.#", "#.#", "#.#", "###"], 1: [".#.", "##.", ".#.", ".#.", "###"],
    2: ["###", "..#", "###", "#..", "###"], 3: ["###", "..#", ".##", "..#", "###"],
    4: ["#.#", "#.#", "###", "..#", "..#"], 5: ["###", "#..", "###", "..#", "###"],
    6: ["###", "#..", "###", "#.#", "###"], 7: ["###", "..#", "..#", ".#.", ".#."],
    8: ["###", "#.#", "###", "#.#", "###"], 9: ["###", "#.#", "###", "..#", "###"],
}

CLOCK = [  # 16x8, Farbe 3
    "......####......",
    ".....#....#.....",
    "....#..#...#....",
    "....#..#...#....",
    "....#..###.#....",
    "....#......#....",
    ".....#....#.....",
    "......####......",
]
CROSS = [
    "....##....##....",
    ".....##..##.....",
    "......####......",
    ".......##.......",
    "......####......",
    ".....##..##.....",
    "....##....##....",
    "................",
]


def blank(w, h, c=0):
    return [[c] * w for _ in range(h)]


def blit(canvas, glyph, x, y, color):
    for gy, row in enumerate(glyph):
        for gx, ch in enumerate(row):
            if ch == '#':
                canvas[y + gy][x + gx] = color


def epx(glyph):
    """Scale2x/EPX - verdoppelt die Groesse und rundet Diagonalen."""
    h, w = len(glyph), len(glyph[0])

    def px(x, y):
        if 0 <= x < w and 0 <= y < h:
            return glyph[y][x] == '#'
        return False
    out = [['.'] * (w * 2) for _ in range(h * 2)]
    for y in range(h):
        for x in range(w):
            p = px(x, y)
            a, b, c, d = px(x, y - 1), px(x + 1, y), px(x - 1, y), px(x, y + 1)
            e1 = a if (c == a and c != d and a != b) else p
            e2 = b if (a == b and a != c and b != d) else p
            e3 = c if (d == c and d != b and c != a) else p
            e4 = d if (b == d and b != a and d != c) else p
            for (ox, oy), v in zip(((0, 0), (1, 0), (0, 1), (1, 1)), (e1, e2, e3, e4)):
                out[y * 2 + oy][x * 2 + ox] = '#' if v else '.'
    return ["".join(r) for r in out]


def to_2bpp(canvas, tx=0, ty=0):
    data = []
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            c = canvas[ty + y][tx + x]
            lo = (lo << 1) | (c & 1)
            hi = (hi << 1) | ((c >> 1) & 1)
        data += [lo, hi]
    return data


def split16(canvas):
    """16x16 -> 4 Kacheln (TL, TR, BL, BR)."""
    return [to_2bpp(canvas, 0, 0), to_2bpp(canvas, 8, 0),
            to_2bpp(canvas, 0, 8), to_2bpp(canvas, 8, 8)]


# ------------------------------------------------------------- BG-Kacheln
bg = []
# Schrift (Index 0..43)
for ch in FONT_ORDER:
    cv = blank(8, 8)
    blit(cv, FONT[ch], 1, 0, 3)
    bg.append(to_2bpp(cv))
# Horizontale Linie (fuer Fensterrahmen)
cv = blank(8, 8)
for x in range(8):
    cv[0][x] = 2
bg.append(to_2bpp(cv))
FONT_COUNT = len(bg)  # 45

# Zellkacheln: 10 Ziffern (0 = leer) x 16 Varianten
# Variante: TL (links,oben)=l*3+t (0..8), TR=9+t, BL=12+l, BR=15
# l/t: 0 = keine Linie, 1 = duenne Linie (Farbe 1), 2 = dicke Linie (Farbe 2)
CELL_BASE = len(bg)
for d in range(10):
    glyph = epx(FONT[str(d)]) if d else None
    def cell(l, t):
        cv = blank(16, 16)
        if glyph:
            blit(cv, glyph, 3, 1, 3)
        if t:
            for x in range(16):
                cv[0][x] = t
        if l:
            for y in range(16):
                cv[y][0] = l
        return cv
    tiles = [None] * 16
    for l in range(3):
        for t in range(3):
            tiles[l * 3 + t] = split16(cell(l, t))[0]
    for t in range(3):
        tiles[9 + t] = split16(cell(0, t))[1]
    for l in range(3):
        tiles[12 + l] = split16(cell(l, 0))[2]
    tiles[15] = split16(cell(0, 0))[3]
    bg += tiles

# Seitenleiste, Spalte 18 (mit dicker Linie links): Ziffern 0-9, leer, Uhr-L, Kreuz-L
PANEL_L = len(bg)
def with_line(cv):
    for y in range(8):
        cv[y][0] = 2
    return cv
for d in range(10):
    cv = blank(8, 8)
    blit(cv, FONT[str(d)], 2, 0, 3)
    bg.append(to_2bpp(with_line(cv)))
bg.append(to_2bpp(with_line(blank(8, 8))))          # +10 leer
for art in (CLOCK, CROSS):                              # +11 Uhr, +12 Kreuz
    cv = blank(16, 8)
    blit(cv, art, 0, 0, 3)
    bg.append(to_2bpp(with_line(cv), 0, 0))
# Spalte 19: Uhr-R, Kreuz-R, Mini-Ziffern 0-9
PANEL_R = len(bg)
for art in (CLOCK, CROSS):
    cv = blank(16, 8)
    blit(cv, art, 0, 0, 3)
    bg.append(to_2bpp(cv, 8, 0))
for d in range(10):
    cv = blank(8, 8)
    blit(cv, MINI[d], 1, 2, 3)
    bg.append(to_2bpp(cv))
GAME_TILES = len(bg)
assert GAME_TILES <= 256, GAME_TILES

# Titel-Grossbuchstaben (ersetzen die Zellkacheln auf dem Titelbild)
TITLE_LETTERS = "SUDOK"
title = []
for ch in TITLE_LETTERS:
    cv = blank(16, 16)
    blit(cv, epx(FONT[ch]), 3, 1, 3)
    title += split16(cv)

# --------------------------------------------------------- Sprite-Kacheln
spr = []
cv = blank(8, 8)  # Cursor-Ecke
for y in range(2):
    for x in range(7):
        cv[y][x] = 1
for y in range(2, 7):
    for x in range(2):
        cv[y][x] = 1
spr.append(to_2bpp(cv))
for d in range(1, 10):  # Tastenfeld: grosse Ziffern auf deckendem Grund
    cv = blank(16, 16, 1)
    blit(cv, epx(FONT[str(d)]), 3, 1, 3)
    spr += split16(cv)


def c_array(name, tiles):
    flat = [b for t in tiles for b in t]
    s = "const uint8_t %s[%d] = {\n" % (name, len(flat))
    for i in range(0, len(flat), 16):
        s += "  " + ",".join("0x%02X" % b for b in flat[i:i + 16]) + ",\n"
    return s + "};\n"


def main():
    src, hdr = sys.argv[1], sys.argv[2]
    with open(src, "w") as f:
        f.write("/* Automatisch erzeugt von tools/gen_tiles.py */\n#include \"tiles.h\"\n\n")
        f.write(c_array("bg_tiles", bg))
        f.write(c_array("title_tiles", title))
        f.write(c_array("spr_tiles", spr))
    with open(hdr, "w") as f:
        f.write("""/* Automatisch erzeugt von tools/gen_tiles.py */
#ifndef TILES_H
#define TILES_H
#include <stdint.h>

#define FONT_ORDER "%s"
#define T_HLINE %d
#define CELL_BASE %d
#define PANEL_L %d
#define PANEL_R %d
#define GAME_TILE_COUNT %d
#define TITLE_TILE_COUNT %d
#define TITLE_LETTERS "%s"
#define SPR_TILE_COUNT %d

extern const uint8_t bg_tiles[];
extern const uint8_t title_tiles[];
extern const uint8_t spr_tiles[];

#endif
""" % (FONT_ORDER, FONT_COUNT - 1, CELL_BASE, PANEL_L, PANEL_R, GAME_TILES,
       len(title), TITLE_LETTERS, len(spr)))


if __name__ == "__main__":
    main()
