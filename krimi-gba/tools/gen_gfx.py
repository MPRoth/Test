#!/usr/bin/env python3
"""Erzeugt die Grafiken fuer KRIMI-RASTER (GBA):
  gfx/tiles.png      Hintergrundkacheln (Boeden, Waende, Aussenwand mit Fenstern, Kaesten, Titel)
  gfx/sprites/*.png  Moebel, Spielfiguren, Buchstaben, Markierungen
  src/gfx_ids.rs     Kachelnummern
"""
import os
import sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import font

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = None  # transparent

# ------------------------------------------------------------------ Hilfen
def canvas(w, h, fill=T):
    return [[fill] * w for _ in range(h)]


def px(cv, x, y, c):
    if 0 <= y < len(cv) and 0 <= x < len(cv[0]):
        cv[y][x] = c


def rect(cv, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px(cv, x, y, c)


def art(cv, rows, mp, ox=0, oy=0):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in mp:
                px(cv, ox + x, oy + y, mp[ch])


def outline(cv, col):
    h, w = len(cv), len(cv[0])
    add = []
    for y in range(h):
        for x in range(w):
            if cv[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < w and 0 <= yy < h and cv[yy][xx] not in (None, col):
                        add.append((x, y))
                        break
    for x, y in add:
        cv[y][x] = col


tiles = []
MAGENTA = (255, 0, 255)


def add8(cv, ox=0, oy=0):
    tiles.append([row[ox:ox + 8] for row in cv[oy:oy + 8]])
    return len(tiles) - 1


def add_block(cv):
    """Fuegt eine Leinwand (Vielfaches von 8) zeilenweise als Kacheln hinzu."""
    first = len(tiles)
    for ty in range(len(cv) // 8):
        for tx in range(len(cv[0]) // 8):
            add8(cv, tx * 8, ty * 8)
    return first


def save_tiles(path):
    w = 32
    h = (len(tiles) + w - 1) // w
    img = Image.new('RGBA', (w * 8, h * 8), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        ox, oy = (i % w) * 8, (i // w) * 8
        for y in range(8):
            for x in range(8):
                c = t[y][x]
                if c is not None:
                    img.putpixel((ox + x, oy + y), c + (255,))
    img.save(path)


def save_sprite(name, cv):
    img = Image.new('RGBA', (len(cv[0]), len(cv)), (0, 0, 0, 0))
    for y, row in enumerate(cv):
        for x, c in enumerate(row):
            if c is not None:
                img.putpixel((x, y), c + (255,))
    img.save(os.path.join(ROOT, 'gfx', 'sprites', name + '.png'))


# ------------------------------------------------------------------ Farben
K = (24, 20, 28)
WHITE = (244, 240, 232)
GOLD = (240, 196, 72)
WALL = (58, 44, 40)
FAINT = (40, 34, 36)
EXT = (122, 96, 82)
EXT2 = (96, 74, 64)
GLASS = (140, 196, 236)
GLASS2 = (196, 228, 248)
FRAMEC = (236, 232, 220)
NAVY = (28, 32, 60)
NAVY2 = (48, 56, 100)
GREEN = (64, 176, 88)
GREEN2 = (40, 120, 60)
BOXC = (64, 70, 120)
BOXC2 = (92, 100, 160)

# ------------------------------------------------------------------ Boeden
def floor(kind):
    cv = canvas(8, 8)
    if kind == 0:      # Kueche: Schachbrett
        for y in range(8):
            for x in range(8):
                cv[y][x] = (222, 218, 206) if ((x // 4) + (y // 4)) % 2 == 0 else (104, 104, 116)
    elif kind == 1:    # Bad: hellblaue Fliesen
        rect(cv, 0, 0, 7, 7, (172, 212, 232))
        rect(cv, 0, 7, 7, 7, (132, 176, 200)); rect(cv, 7, 0, 7, 7, (132, 176, 200))
        rect(cv, 3, 3, 3, 3, (200, 230, 244))
    elif kind == 2:    # Salon: rotes Parkett
        for y in range(8):
            for x in range(8):
                cv[y][x] = (154, 72, 60) if ((x + (y // 2) * 2) // 4) % 2 == 0 else (124, 54, 48)
    elif kind == 3:    # Buero: Holzdielen
        rect(cv, 0, 0, 7, 7, (178, 130, 82))
        rect(cv, 0, 3, 7, 3, (120, 82, 50)); rect(cv, 0, 7, 7, 7, (120, 82, 50))
        px(cv, 2, 1, (150, 106, 64)); px(cv, 6, 5, (150, 106, 64)); px(cv, 3, 3, (178, 130, 82))
    elif kind == 4:    # Flur: Steinplatten
        rect(cv, 0, 0, 7, 7, (162, 158, 150))
        rect(cv, 0, 7, 7, 7, (124, 120, 114)); rect(cv, 7, 0, 7, 3, (124, 120, 114))
        rect(cv, 3, 4, 3, 7, (124, 120, 114)); px(cv, 5, 2, (182, 178, 170))
    elif kind == 5:    # Schlafzimmer: Teppichboden
        rect(cv, 0, 0, 7, 7, (148, 120, 170))
        for (x, y) in ((1, 1), (5, 2), (3, 5), (7, 6), (0, 4)):
            px(cv, x, y, (128, 100, 152))
    elif kind == 6:    # Bibliothek: dunkles Holz
        rect(cv, 0, 0, 7, 7, (112, 76, 52))
        rect(cv, 3, 0, 3, 7, (84, 56, 38)); rect(cv, 7, 0, 7, 7, (84, 56, 38))
        px(cv, 1, 5, (96, 64, 44)); px(cv, 5, 2, (96, 64, 44))
    elif kind == 7:    # Esszimmer: helles Parkett
        for y in range(8):
            for x in range(8):
                cv[y][x] = (214, 184, 132) if ((x - y) // 4) % 2 == 0 else (192, 160, 110)
    else:              # Wintergarten: gruene Fliesen
        rect(cv, 0, 0, 7, 7, (142, 182, 112))
        rect(cv, 0, 7, 7, 7, (104, 140, 80)); rect(cv, 7, 0, 7, 7, (104, 140, 80))
        px(cv, 2, 2, (170, 204, 140))
    return cv


FLOOR_BASE = len(tiles)
for k in range(9):
    add8(floor(k))

# ------------------------------------------------------------------ Kanten (Waende/Raster)
# Index = l + 3*r + 9*t + 27*b, Wert 0 = nichts, 1 = feine Rasterlinie, 2 = Wand
EDGE_BASE = len(tiles)
for b in range(3):
    for t in range(3):
        for r in range(3):
            for l in range(3):
                cv = canvas(8, 8)
                for side, v in (('l', l), ('r', r), ('t', t), ('b', b)):
                    if v == 1:
                        for k in range(0, 8, 2):
                            if side == 'l': px(cv, 0, k, FAINT)
                            if side == 'r': px(cv, 7, k + 1, FAINT)
                            if side == 't': px(cv, k, 0, FAINT)
                            if side == 'b': px(cv, k + 1, 7, FAINT)
                for side, v in (('l', l), ('r', r), ('t', t), ('b', b)):
                    if v == 2:
                        if side == 'l': rect(cv, 0, 0, 1, 7, WALL)
                        if side == 'r': rect(cv, 6, 0, 7, 7, WALL)
                        if side == 't': rect(cv, 0, 0, 7, 1, WALL)
                        if side == 'b': rect(cv, 0, 6, 7, 7, WALL)
                add8(cv)

# ------------------------------------------------------------------ Aussenwand und Fenster
def ext_h():
    cv = canvas(8, 8)
    rect(cv, 0, 0, 7, 0, K)
    rect(cv, 0, 1, 7, 6, EXT)
    rect(cv, 0, 3, 7, 3, EXT2)
    px(cv, 2, 1, EXT2); px(cv, 2, 2, EXT2); px(cv, 6, 4, EXT2); px(cv, 6, 5, EXT2)
    rect(cv, 0, 7, 7, 7, WALL)
    return cv


def rot(cv):  # 90 Grad: oben -> links
    return [[cv[x][7 - y] for x in range(8)] for y in range(8)][::-1] if False else \
        [[cv[x][y] for x in range(8)] for y in range(8)]


def window_h(part):
    cv = ext_h()
    x0 = 3 if part == 0 else 0
    x1 = 4 if part == 2 else 7
    rect(cv, x0, 1, x1, 6, FRAMEC)
    gx0 = x0 + (1 if part == 0 else 0)
    gx1 = x1 - (1 if part == 2 else 0)
    rect(cv, gx0, 2, gx1, 5, GLASS)
    if part == 1:
        rect(cv, 3, 1, 4, 6, FRAMEC)
        px(cv, 1, 3, GLASS2); px(cv, 6, 3, GLASS2)
    if part == 0:
        px(cv, 5, 3, GLASS2); px(cv, 6, 2, GLASS2)
    return cv


def corner():
    cv = canvas(8, 8)
    rect(cv, 0, 0, 7, 7, K)
    rect(cv, 1, 1, 7, 7, EXT)
    rect(cv, 3, 3, 7, 7, EXT2)
    rect(cv, 7, 7, 7, 7, WALL)
    return cv


F_CORNER = add8(corner())
F_H = add8(ext_h())
F_V = add8(rot(ext_h()))
F_WH = [add8(window_h(p)) for p in range(3)]
F_WV = [add8(rot(window_h(p))) for p in range(3)]

# ------------------------------------------------------------------ Kaesten (Levelauswahl) und Fenster
def box_tiles(fill, edge, check=False):
    cv = canvas(24, 24)
    rect(cv, 1, 1, 22, 22, K)
    rect(cv, 2, 2, 21, 21, edge)
    rect(cv, 3, 3, 20, 20, fill)
    if check:
        mark = ["......##", ".....##.", "#...##..", "##.##...", ".###....", "..#....."]
        art(cv, mark, {'#': WHITE}, 14, 3)
    return cv


BOX = add_block(box_tiles(BOXC, BOXC2))
BOX_DONE = add_block(box_tiles(GREEN2, GREEN, True))
BOX_SEL = add_block(box_tiles((112, 84, 40), GOLD))


def panel_tiles():
    cv = canvas(24, 24, NAVY)
    rect(cv, 0, 0, 23, 0, GOLD); rect(cv, 0, 23, 23, 23, GOLD)
    rect(cv, 0, 0, 0, 23, GOLD); rect(cv, 23, 0, 23, 23, GOLD)
    rect(cv, 1, 1, 22, 1, NAVY2); rect(cv, 1, 1, 1, 22, NAVY2)
    return cv


PANEL = add_block(panel_tiles())

# ------------------------------------------------------------------ Titel (grosse Buchstaben)
def epx(rows):
    h, w = len(rows), len(rows[0])
    P = lambda x, y: rows[y][x] == '#' if 0 <= x < w and 0 <= y < h else False
    out = [['.'] * (w * 2) for _ in range(h * 2)]
    for y in range(h):
        for x in range(w):
            p = P(x, y)
            a, b, c, d = P(x, y - 1), P(x + 1, y), P(x - 1, y), P(x, y + 1)
            e = [a if (c == a and c != d and a != b) else p, b if (a == b and a != c and b != d) else p,
                 c if (d == c and d != b and c != a) else p, d if (b == d and b != a and d != c) else p]
            for (ox, oy), v in zip(((0, 0), (1, 0), (0, 1), (1, 1)), e):
                out[y * 2 + oy][x * 2 + ox] = '#' if v else '.'
    return out


TITLE_LETTERS = "KRIMASTE-"
TITLE = len(tiles)
for ch in TITLE_LETTERS:
    cv = canvas(16, 16)
    src = font.G[ch][:7]
    big = epx(src)
    if ch in 'KRMET':  # linke Kante eckig lassen
        for y in range(len(src)):
            if src[y][0] == '#':
                for yy in (y * 2, y * 2 + 1):
                    big[yy][0] = big[yy][1] = '#'
    for y, row in enumerate(big):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 4, y + 2, (90, 20, 24))
    for y, row in enumerate(big):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 3, y + 1, GOLD if y < 7 else (232, 120, 48))
    add_block(cv)

save_tiles(os.path.join(ROOT, 'gfx', 'tiles.png'))

with open(os.path.join(ROOT, 'src', 'gfx_ids.rs'), 'w') as f:
    f.write("// Automatisch erzeugt von tools/gen_gfx.py - nicht von Hand aendern\n")
    for name, v in (('FLOOR_BASE', FLOOR_BASE), ('EDGE_BASE', EDGE_BASE), ('F_CORNER', F_CORNER),
                    ('F_H', F_H), ('F_V', F_V), ('F_WH', F_WH[0]), ('F_WV', F_WV[0]),
                    ('BOX', BOX), ('BOX_DONE', BOX_DONE), ('BOX_SEL', BOX_SEL), ('PANEL', PANEL), ('TITLE', TITLE)):
        f.write("pub const %s: usize = %d;\n" % (name, v))
    f.write('pub const TITLE_LETTERS: &str = "%s";\n' % TITLE_LETTERS)

# ------------------------------------------------------------------ Sprites
os.makedirs(os.path.join(ROOT, 'gfx', 'sprites'), exist_ok=True)

WOOD, WOOD2, WOOD3 = (170, 112, 62), (128, 80, 44), (206, 150, 90)


def chair():
    cv = canvas(16, 16)
    rect(cv, 4, 2, 11, 4, WOOD2)          # Lehne
    rect(cv, 4, 5, 11, 12, WOOD)          # Sitz
    rect(cv, 5, 6, 10, 11, WOOD3)
    rect(cv, 4, 13, 5, 14, WOOD2); rect(cv, 10, 13, 11, 14, WOOD2)
    outline(cv, K)
    return cv


def bed():
    cv = canvas(16, 16)
    rect(cv, 2, 0, 13, 15, WOOD2)
    rect(cv, 3, 1, 12, 14, (230, 230, 236))
    rect(cv, 4, 2, 11, 4, WHITE)          # Kissen
    rect(cv, 3, 6, 12, 14, (70, 110, 200))  # Decke
    rect(cv, 3, 6, 12, 6, (120, 160, 230))
    rect(cv, 3, 10, 12, 10, (56, 90, 170))
    outline(cv, K)
    return cv


def carpet():
    cv = canvas(16, 16)
    rect(cv, 1, 1, 14, 14, (178, 52, 56))
    rect(cv, 3, 3, 12, 12, (214, 164, 64))
    rect(cv, 4, 4, 11, 11, (178, 52, 56))
    rect(cv, 7, 5, 8, 10, (214, 164, 64)); rect(cv, 5, 7, 10, 8, (214, 164, 64))
    for k in range(2, 14, 2):
        px(cv, k, 0, (214, 164, 64)); px(cv, k, 15, (214, 164, 64))
    return cv


def plant():
    cv = canvas(16, 16)
    L1, L2, L3 = (52, 140, 64), (36, 104, 48), (96, 184, 88)
    art(cv, ["....#..#....",
             ".#.##.###.#.",
             "##.#####.##.",
             ".##########.",
             "####L###L###",
             ".####L#L###.",
             "..###LL###..",
             "....#LL#...."], {'#': L1, 'L': L2}, 2, 0)
    px(cv, 5, 3, L3); px(cv, 9, 2, L3); px(cv, 11, 4, L3); px(cv, 4, 5, L3)
    rect(cv, 4, 9, 11, 14, (186, 98, 56))
    rect(cv, 4, 9, 11, 9, (214, 128, 76))
    rect(cv, 5, 13, 10, 14, (150, 74, 44))
    outline(cv, K)
    return cv


def table():
    cv = canvas(16, 16)
    rect(cv, 1, 3, 14, 12, WOOD)
    rect(cv, 2, 4, 13, 11, WOOD3)
    rect(cv, 2, 11, 13, 11, WOOD)
    rect(cv, 2, 13, 3, 14, WOOD2); rect(cv, 12, 13, 13, 14, WOOD2)
    rect(cv, 6, 6, 9, 8, WHITE)  # Deckchen
    outline(cv, K)
    return cv


def shelf():
    cv = canvas(16, 16)
    rect(cv, 1, 0, 14, 15, WOOD2)
    rect(cv, 2, 1, 13, 6, (60, 40, 30)); rect(cv, 2, 8, 13, 13, (60, 40, 30))
    cols = [(200, 60, 60), (60, 110, 200), (220, 190, 70), (70, 160, 90), (170, 90, 190)]
    x = 2
    for i in range(6):
        c = cols[i % 5]
        rect(cv, x, 2 + (i % 2), x + 1, 6, c)
        rect(cv, x, 9 + ((i + 1) % 2), x + 1, 13, cols[(i + 2) % 5])
        x += 2
    outline(cv, K)
    return cv


def tv():
    cv = canvas(16, 16)
    rect(cv, 1, 2, 14, 11, (60, 60, 68))
    rect(cv, 2, 3, 13, 10, (40, 64, 96))
    rect(cv, 3, 4, 6, 5, (120, 160, 210))
    rect(cv, 6, 12, 9, 12, (90, 90, 100))
    rect(cv, 4, 13, 11, 14, (90, 90, 100))
    outline(cv, K)
    return cv


for name, fn in (('chair', chair), ('bed', bed), ('carpet', carpet), ('plant', plant),
                 ('table', table), ('shelf', shelf), ('tv', tv)):
    save_sprite(name, fn())

PERSON_COLS = [((220, 64, 64), (150, 36, 40)), ((64, 112, 232), (36, 64, 160)),
               ((60, 172, 84), (32, 110, 50)), ((176, 84, 204), (112, 48, 140)),
               ((242, 150, 40), (170, 92, 20)), ((150, 150, 164), (96, 96, 110)),
               ((40, 190, 190), (20, 120, 124))]
for k, (c1, c2) in enumerate(PERSON_COLS):
    cv = canvas(16, 16)
    disc = ["....######....",
            "..##########..",
            ".############.",
            ".############.",
            "##############",
            "##############",
            "##############",
            "##############",
            "##############",
            "##############",
            ".############.",
            ".############.",
            "..##########..",
            "....######...."]
    art(cv, disc, {'#': c1}, 1, 1)
    for y in range(9, 15):
        for x in range(16):
            if cv[y][x] == c1 and (x + y) % 1 == 0 and y >= 11:
                cv[y][x] = c2
    px(cv, 4, 3, tuple(min(255, v + 60) for v in c1)); px(cv, 3, 4, tuple(min(255, v + 60) for v in c1))
    outline(cv, K)
    if k == 5:  # Opfer: rotes Kreuz-Abzeichen
        pass
    save_sprite('person%d' % k, cv)

# Buchstaben fuer die Spielfiguren (A-N)
for ch in "ABCDEFGHIJKLMN":
    cv = canvas(8, 8)
    rows = font.G[ch]
    for y, row in enumerate(rows[:7]):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 1, y, WHITE)
    outline(cv, K)
    save_sprite('letter_' + ch.lower(), cv)

# Markierungen
cv = canvas(16, 16)
for k in range(10):
    for d in (0, 1):
        px(cv, 3 + k, 3 + k + d - 0, (232, 48, 48)); px(cv, 12 - k, 3 + k + d - 0, (232, 48, 48))
outline(cv, K)
save_sprite('xmark', cv)

for name, col, size, off in (('cursor', (255, 220, 64), 28, 2), ('cursor2', (255, 140, 40), 28, 2),
                             ('conflict', (240, 40, 40), 28, 2),
                             ('selframe', (255, 220, 64), 20, 6),
                             ('cursor2_s', (255, 140, 40), 20, 6), ('conflict_s', (240, 40, 40), 20, 6)):
    cv = canvas(32, 32)
    a, b = off, off + size - 1
    for (x, y, dx, dy) in ((a, a, 1, 1), (b, a, -1, 1), (a, b, 1, -1), (b, b, -1, -1)):
        for k in range(6 if size > 20 else 5):
            for t in (0, 1):
                px(cv, x + k * dx, y + t * dy, col)
                px(cv, x + t * dx, y + k * dy, col)
    outline(cv, K)
    save_sprite(name, cv)

# automatisches Kreuz (Zeile/Spalte einer gesetzten Person): kleiner und grau
cv = canvas(16, 16)
for k in range(7):
    px(cv, 4 + k, 4 + k, (150, 140, 150)); px(cv, 11 - k, 4 + k, (150, 140, 150))
    px(cv, 5 + k, 4 + k, (110, 100, 112)); px(cv, 10 - k, 4 + k, (110, 100, 112))
save_sprite('xauto', cv)

# Pfeil fuer Menues
cv = canvas(8, 8)
art(cv, ["#.....", "###...", "#####.", "######", "#####.", "###...", "#....."], {'#': GOLD}, 1, 0)
outline(cv, K)
save_sprite('arrow', cv)

cv = canvas(8, 8)
art(cv, [".......#", "......##", "#....##.", "##..##..", ".####...", "..##...."], {'#': (96, 224, 112)}, 0, 1)
outline(cv, K)
save_sprite('check', cv)

print("Kacheln:", len(tiles))
