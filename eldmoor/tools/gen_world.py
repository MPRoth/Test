#!/usr/bin/env python3
"""Erzeugt gfx/tiles.png (Schrift, Oberflaeche, Weltkacheln) und src/map_data.rs (Karte, Spawns)."""
import random
import sys
from PIL import Image

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import font

# ------------------------------------------------------------------ Farben
C = dict(
    T=(255, 0, 255),  # transparent (Platzhalter)
    k=(16, 16, 24), w=(248, 248, 240), panel=(24, 28, 56), panel2=(48, 56, 104), gold=(240, 200, 64),
    g1=(96, 172, 76), g2=(80, 152, 64), g3=(56, 120, 52), fr=(216, 72, 72), fy=(240, 216, 88),
    d1=(186, 148, 98), d2=(150, 114, 72), wa=(64, 124, 208), wl=(120, 172, 236), wd=(44, 88, 168),
    t1=(36, 92, 44), t2=(56, 128, 58), t3=(84, 160, 72), tr=(104, 72, 40),
    r1=(132, 132, 140), r2=(180, 180, 188), r3=(84, 84, 96),
    s1=(96, 108, 66), s2=(76, 96, 80), s3=(60, 76, 64), mud=(100, 82, 58),
    c1=(92, 76, 68), c2=(60, 50, 50), c3=(104, 92, 86), c4=(40, 32, 34),
    wo=(156, 104, 62), wo2=(104, 66, 38), rf=(180, 66, 50), rf2=(124, 42, 34),
    wc=(228, 212, 172), ws=(188, 170, 130), win=(92, 156, 204), st=(164, 156, 140), st2=(132, 124, 112),
    hp=(208, 48, 48), hp2=(120, 24, 24), mp=(56, 112, 224), mp2=(24, 48, 120),
    xp=(168, 88, 216), xp2=(72, 32, 104), bar0=(12, 12, 20), fire=(248, 136, 32), ice=(160, 220, 248),
    holy=(255, 236, 140), grey=(120, 120, 130),
)


def canvas(w, h, fill='T'):
    return [[fill] * w for _ in range(h)]


def rect(cv, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= y < len(cv) and 0 <= x < len(cv[0]):
                cv[y][x] = c


def px(cv, x, y, c):
    if 0 <= y < len(cv) and 0 <= x < len(cv[0]):
        cv[y][x] = c


def art(cv, rows, mapping, ox=0, oy=0):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in mapping:
                px(cv, ox + x, oy + y, mapping[ch])


tiles = []  # Liste von 8x8-Leinwaenden


def add8(cv, ox=0, oy=0):
    t = [row[ox:ox + 8] for row in cv[oy:oy + 8]]
    tiles.append(t)
    return len(tiles) - 1


def add16(cv):
    i = add8(cv, 0, 0); add8(cv, 8, 0); add8(cv, 0, 8); add8(cv, 8, 8)
    return i


# ------------------------------------------------------------------ Schrift
FONT_BASE = len(tiles)
for ch in font.CHARS:
    cv = canvas(8, 8, 'panel')
    rows = font.G[ch]
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 2, y + 1 if False else y, 'k') if False else None
    # Schatten, dann Glyphe
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 2, y + 1, 'k')
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 1, y, 'w')
    add8(cv)
# gelbe Schrift (Ueberschriften/Hervorhebung): nur Grossbuchstaben, Ziffern, Satzzeichen ueber denselben Index + Offset
FONT_HI_BASE = len(tiles)
for ch in font.CHARS:
    cv = canvas(8, 8, 'panel')
    rows = font.G[ch]
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 2, y + 1, 'k')
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 1, y, 'gold')
    add8(cv)

# ------------------------------------------------------------------ Oberflaeche
UI = {}
cv = canvas(8, 8, 'panel'); UI['panel'] = add8(cv)
# Rahmen: Ecke oben links, oben, links (Rest per Spiegelung)
cv = canvas(8, 8, 'panel'); rect(cv, 0, 0, 7, 0, 'k'); rect(cv, 0, 0, 0, 7, 'k'); rect(cv, 1, 1, 7, 1, 'panel2'); rect(cv, 1, 1, 1, 7, 'panel2'); UI['corner'] = add8(cv)
cv = canvas(8, 8, 'panel'); rect(cv, 0, 0, 7, 0, 'k'); rect(cv, 0, 1, 7, 1, 'panel2'); UI['edge_h'] = add8(cv)
cv = canvas(8, 8, 'panel'); rect(cv, 0, 0, 0, 7, 'k'); rect(cv, 1, 0, 1, 7, 'panel2'); UI['edge_v'] = add8(cv)
# Balken: 9 Fuellstufen je Farbe
for name, a, b in (('hp', 'hp', 'hp2'), ('mp', 'mp', 'mp2'), ('xp', 'xp', 'xp2'), ('rage', 'fire', 'hp2')):
    UI['bar_' + name] = len(tiles)
    for lv in range(9):
        cv = canvas(8, 8, 'panel')
        rect(cv, 0, 1, 7, 6, 'k')
        rect(cv, 0, 2, 7, 5, 'bar0')
        if lv:
            rect(cv, 0, 2, lv - 1, 5, a)
            rect(cv, 0, 5, lv - 1, 5, b)
            rect(cv, 0, 2, lv - 1, 2, 'w') if False else rect(cv, 0, 2, lv - 1, 2, a)
        add8(cv)
cv = canvas(8, 8, 'panel'); art(cv, ["..###...", ".#####..", "##w####.", "#######.", "#######.", ".#####..", "..###..."], {'#': 'gold', 'w': 'w'}, 0, 0); UI['coin'] = add8(cv)
cv = canvas(8, 8, 'panel'); art(cv, ["..ww....", "..kk....", ".#hh#...", "#hhhh#..", "#hwhh#..", "#hhhh#..", ".####..."], {'w': 'w', 'k': 'wo2', '#': 'k', 'h': 'hp'}, 1, 0); UI['potion'] = add8(cv)

# Faehigkeitssymbole 16x16 (je normal + abklingend)
ICONS = {
    'hieb': ["..............ww", ".............www", "............www.", "...........www..", "..........www...", ".........www....", "........www.....", "..#....www......", "..##..www.......", "...####w........", "....###.........", "...##.##........", "..##...##.......", ".##.............", "................", "................"],
    'stoss': ["................", "..w.......w.....", "...w.....w......", "....w...w.......", ".....w.w........", "......w.........", ".....w.w........", "....w...w.......", "...ww...ww......", "..www...www.....", "....gggg........", "...gg..gg.......", "...g....g.......", "...gg..gg.......", "....gggg........", "................"],
    'wirbel': ["................", ".....wwwwww.....", "...ww......ww...", "..w..........w..", ".w....wwww....w.", ".w...w....w...w.", "w...w......w...w", "w...w..ww..w...w", "w...w..ww......w", "w....w........w.", ".w....wwww...w..", ".w..........w...", "..w........w....", "...ww....ww.....", ".....wwww.......", "................"],
    'frost': ["................", "................", "..........iiii..", ".........iiwwi..", "........iiwwwi..", ".......iiwwwii..", "......iiwwwii...", ".....iiwwii.....", "....iiwii.......", "...iiii.........", "..ii............", ".i..............", "................", "................", "................", "................"],
    'feuer': ["......f.........", ".....ff..f......", "....fff.ff......", "...ffffff.f.....", "...fffyyff......", "..ffyyyyyff.....", "..fyywwyyyf.....", ".ffyywwwyyff....", ".fyywwwwwyyf....", ".fyywwwwwyyf....", ".ffyywwwyyff....", "..ffyyyyyff.....", "...fffffff......", ".....fff........", "................", "................"],
    'nova': ["................", ".......i........", "...i...i...i....", "....i..i..i.....", ".....i.i.i......", "......iii.......", ".iiiiiiwiiiiii..", "......iii.......", ".....i.i.i......", "....i..i..i.....", "...i...i...i....", ".......i........", "................", "................", "................", "................"],
    'schlag': ["................", "....yyyyyy......", "....yywwyy......", "....yyyyyy......", "......ww........", "......ww........", "......ww........", "......ww........", "......ww........", "......ww........", "......ww........", "......ww........", "................", "................", "................", "................"],
    'heil': ["................", "......gggg......", "......gwwg......", "......gwwg......", "......gwwg......", ".ggggggwwgggggg.", ".gwwwwwwwwwwwwg.", ".gwwwwwwwwwwwwg.", ".ggggggwwgggggg.", "......gwwg......", "......gwwg......", "......gwwg......", "......gggg......", "................", "................", "................"],
    'licht': ["................", ".......y........", "...y...y...y....", "....y.....y.....", "......yyy.......", ".....yyyyy......", ".yy..yywyy..yy..", ".....yyyyy......", "......yyy.......", "....y.....y.....", "...y...y...y....", ".......y........", "................", "................", "................", "................"],
}
ICON_ORDER = ['hieb', 'stoss', 'wirbel', 'frost', 'feuer', 'nova', 'schlag', 'heil', 'licht']
UI['icons'] = len(tiles)
for name in ICON_ORDER:
    for dim in (False, True):
        cv = canvas(16, 16, 'k')
        rect(cv, 1, 1, 14, 14, 'panel2' if not dim else 'bar0')
        mp = {'w': 'w', 'i': 'ice', 'f': 'fire', 'y': 'gold', 'g': 'g1', '#': 'wo'}
        if dim:
            mp = {k: 'grey' for k in mp}
        art(cv, ICONS[name], mp)
        rect(cv, 0, 0, 15, 0, 'k'); rect(cv, 0, 15, 15, 15, 'k'); rect(cv, 0, 0, 0, 15, 'k'); rect(cv, 15, 0, 15, 15, 'k')
        add16(cv)


# Titel-Logo: grosse Buchstaben (Scale2x)
def epx(glyph):
    h, w = len(glyph), len(glyph[0])
    def P(x, y):
        return 0 <= x < w and 0 <= y < h and glyph[y][x] == '#'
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
TITLE_LETTERS = "ELDMOR"
UI['title'] = len(tiles)
for ch in TITLE_LETTERS:
    cv = canvas(16, 16, 'k')
    big = epx(font.G[ch][:7])
    if ch in 'DE':  # linke Kante eckig lassen, sonst sieht D wie O aus
        src = font.G[ch][:7]
        for y in range(len(src)):
            if src[y][0] == '#':
                big[y * 2][0] = big[y * 2][1] = big[y * 2 + 1][0] = big[y * 2 + 1][1] = '#'
    for y, row in enumerate(big):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 4, y + 2, 'wo2')
    for y, row in enumerate(big):
        for x, p in enumerate(row):
            if p == '#':
                px(cv, x + 3, y + 1, 'gold' if y < 7 else 'fire')
    add16(cv)
cv = canvas(8, 8, 'k'); UI['black'] = add8(cv)

# ------------------------------------------------------------------ Weltkacheln (16x16)
rng = random.Random(7)
META = []      # (Name, solid)
META_BASE = len(tiles)


def meta(name, solid, cv):
    add16(cv)
    META.append((name, solid))
    return len(META) - 1


def grass(var=0):
    cv = canvas(16, 16, 'g1')
    r = random.Random(var * 31 + 5)
    for _ in range(10):
        x, y = r.randrange(16), r.randrange(16)
        px(cv, x, y, 'g2')
    for _ in range(3 + var * 3):
        x, y = r.randrange(1, 15), r.randrange(2, 15)
        px(cv, x, y, 'g3'); px(cv, x - 1, y - 1, 'g3'); px(cv, x + 1, y - 1, 'g3')
    return cv


M = {}
M['grass'] = meta('grass', False, grass(0))
M['grass2'] = meta('grass2', False, grass(1))
cv = grass(2)
for (x, y, c) in ((3, 4, 'fr'), (11, 3, 'fy'), (7, 9, 'fr'), (13, 12, 'fy'), (2, 12, 'fy'), (9, 14, 'w')):
    px(cv, x, y, c); px(cv, x + 1, y, c); px(cv, x, y + 1, c); px(cv, x + 1, y + 1, c); px(cv, x, y + 2, 'g3')
M['flowers'] = meta('flowers', False, cv)
cv = canvas(16, 16, 'd1')
for _ in range(14):
    px(cv, rng.randrange(16), rng.randrange(16), 'd2')
M['path'] = meta('path', False, cv)


def water(dark=False):
    cv = canvas(16, 16, 'wa' if not dark else 'wd')
    for (x, y) in ((2, 3), (9, 6), (4, 11), (12, 13)):
        rect(cv, x, y, x + 3, y, 'wl')
    return cv


M['water'] = meta('water', True, water())
cv = grass(0)
art(cv, ["....tttttt......", "..tt222222tt....", ".t2222332222t...", "t222233332222t..", "t22233333322 2t.", "t2223333333222t.", "t222333333322t..", ".t22223333222t..", "..tt22222222tt..", "....tt2222tt....", "......trrt......", "......trrt......", ".....ttrrtt.....", "................", "................", "................"],
    {'t': 't1', '2': 't2', '3': 't3', 'r': 'tr'})
M['tree'] = meta('tree', True, cv)
cv = grass(1)
art(cv, ["................", "................", "................", "................", "....tttttt......", "..tt222222tt....", ".t22233332222t..", "t222333333222t..", "t2223333332222t.", ".t222333322222t.", "..tt22222222tt..", "....tttttttt....", "................", "................", "................", "................"], {'t': 't1', '2': 't2', '3': 't3'})
M['bush'] = meta('bush', True, cv)
cv = grass(0)
art(cv, ["................", "................", "................", ".....kkkkk......", "...kk22222kk....", "..k2222221111k..", ".k22221111111k..", ".k22111111111k..", "k221111111113k..", "k211111111133k..", "k21111111133k...", ".k111111333kk...", "..kk3333kkk.....", "....kkkk........", "................", "................"], {'k': 'r3', '2': 'r2', '1': 'r1', '3': 'r3'})
M['rock'] = meta('rock', True, cv)
# Haus
cv = canvas(16, 16, 'wc'); rect(cv, 0, 0, 15, 1, 'ws'); rect(cv, 0, 14, 15, 15, 'ws'); rect(cv, 0, 0, 0, 15, 'wo2'); rect(cv, 15, 0, 15, 15, 'wo2'); rect(cv, 0, 7, 15, 7, 'wo2')
M['wall'] = meta('wall', True, cv)
cv = canvas(16, 16, 'wc'); rect(cv, 0, 14, 15, 15, 'ws'); rect(cv, 0, 0, 0, 15, 'wo2'); rect(cv, 15, 0, 15, 15, 'wo2'); rect(cv, 3, 3, 12, 11, 'wo2'); rect(cv, 4, 4, 11, 10, 'win'); rect(cv, 7, 4, 8, 10, 'wo2'); rect(cv, 4, 7, 11, 7, 'wo2')
M['window'] = meta('window', True, cv)
cv = canvas(16, 16, 'wc'); rect(cv, 0, 0, 0, 15, 'wo2'); rect(cv, 15, 0, 15, 15, 'wo2'); rect(cv, 3, 2, 12, 15, 'wo2'); rect(cv, 4, 3, 11, 15, 'wo'); px(cv, 10, 9, 'gold'); rect(cv, 7, 3, 8, 15, 'wo2')
M['door'] = meta('door', True, cv)
for nm, edge in (('roof_l', 'l'), ('roof_m', 'm'), ('roof_r', 'r')):
    cv = canvas(16, 16, 'rf')
    for y in range(0, 16, 4):
        rect(cv, 0, y + 3, 15, y + 3, 'rf2')
        for x in range((y // 4 % 2) * 4, 16, 8):
            px(cv, x, y, 'rf2'); px(cv, x, y + 1, 'rf2'); px(cv, x, y + 2, 'rf2')
    if edge == 'l':
        for y in range(16):
            for x in range(0, max(0, 6 - y // 2)):
                px(cv, x, y, 'T' if False else 'g1')
            px(cv, max(0, 6 - y // 2), y, 'rf2')
    if edge == 'r':
        for y in range(16):
            for x in range(16 - max(0, 6 - y // 2), 16):
                px(cv, x, y, 'g1')
            px(cv, 15 - max(0, 6 - y // 2), y, 'rf2')
    M[nm] = meta(nm, True, cv)
cv = grass(0); rect(cv, 0, 5, 15, 6, 'wo'); rect(cv, 0, 10, 15, 11, 'wo'); rect(cv, 2, 3, 3, 14, 'wo2'); rect(cv, 12, 3, 13, 14, 'wo2')
M['fence'] = meta('fence', True, cv)
cv = water(); rect(cv, 0, 1, 15, 14, 'wo')
for y in range(1, 15, 3):
    rect(cv, 0, y, 15, y, 'wo2')
rect(cv, 0, 0, 15, 0, 'wo2'); rect(cv, 0, 15, 15, 15, 'wo2')
M['bridge'] = meta('bridge', False, cv)
cv = canvas(16, 16, 's1')
for _ in range(16):
    px(cv, rng.randrange(16), rng.randrange(16), 's3')
M['swamp'] = meta('swamp', False, cv)
cv = canvas(16, 16, 's2')
for (x, y) in ((2, 4), (9, 8), (5, 13)):
    rect(cv, x, y, x + 2, y, 's1')
M['swampwater'] = meta('swampwater', True, cv)
cv = canvas(16, 16, 'mud')
for _ in range(12):
    px(cv, rng.randrange(16), rng.randrange(16), 's3')
M['mud'] = meta('mud', False, cv)
cv = canvas(16, 16, 's1')
for x in (2, 5, 9, 12, 14):
    h = rng.randrange(5, 11)
    rect(cv, x, 15 - h, x, 15, 't2'); px(cv, x, 14 - h, 'wo2'); px(cv, x, 15 - h, 'wo2')
M['reeds'] = meta('reeds', False, cv)
cv = canvas(16, 16, 'c1')
for _ in range(14):
    px(cv, rng.randrange(16), rng.randrange(16), 'c3')
M['cave'] = meta('cave', False, cv)
cv = canvas(16, 16, 'c2')
for y in range(0, 16, 5):
    rect(cv, 0, y, 15, y, 'c4')
    for x in range((y % 2) * 3, 16, 7):
        rect(cv, x, y, x, y + 4, 'c4')
rect(cv, 0, 1, 15, 1, 'c3')
M['cavewall'] = meta('cavewall', True, cv)
cv = canvas(16, 16, 'c4'); rect(cv, 0, 0, 15, 3, 'r3'); rect(cv, 0, 0, 2, 15, 'r3'); rect(cv, 13, 0, 15, 15, 'r3'); rect(cv, 3, 4, 12, 15, 'k')
M['entrance'] = meta('entrance', False, cv)
cv = canvas(16, 16, 'st')
for y in (0, 8):
    rect(cv, 0, y, 15, y, 'st2')
rect(cv, 4, 0, 4, 7, 'st2'); rect(cv, 12, 0, 12, 7, 'st2'); rect(cv, 0, 8, 0, 15, 'st2'); rect(cv, 8, 8, 8, 15, 'st2')
M['plaza'] = meta('plaza', False, cv)
cv = canvas(16, 16, 'st')
art(cv, ["................", "...kkkkkkkkkk...", "..kr2222222rrk..", ".kr2wwwwwwww2rk.", ".kr2wwwwwwww2rk.", ".kr2wwwwwwww2rk.", ".kr2wwwwwwww2rk.", "..kr22222222rk..", "...kkkkkkkkkk...", "...o........o...", "...o........o...", "..oooooooooooo..", "................", "................", "................", "................"], {'k': 'r3', 'r': 'r1', '2': 'r2', 'w': 'wd', 'o': 'wo2'})
M['well'] = meta('well', True, cv)
cv = grass(1); art(cv, ["................", "................", ".....kkkkk......", "....k22222k.....", "....k2r2r2k.....", "....k22222k.....", "....k2r2r2k.....", "....k22222k.....", "....k22222k.....", "....k22222k.....", "...kkkkkkkkk....", "...k3333333k....", "...kkkkkkkkk....", "................", "................", "................"], {'k': 'r3', '2': 'r2', 'r': 'r1', '3': 'g3'})
M['grave'] = meta('grave', True, cv)
cv = canvas(16, 16, 's1'); art(cv, ["................", "..r......r......", "...r....r...r...", "....r..r...r....", ".....rrr..r.....", "......rr.r......", "......rrr.......", "......rr........", "......rr........", "......rr........", "......rr........", ".....rrrr.......", "....rr..rr......", "................", "................", "................"], {'r': 'wo2'})
M['deadtree'] = meta('deadtree', True, cv)
cv = canvas(16, 16, 'c2')
for y in range(0, 16, 5):
    rect(cv, 0, y, 15, y, 'c4')
art(cv, ["................", "................", "......ff........", ".....ffyf.......", ".....fyyf.......", "......ff........", "......ww........", "......ww........", ".....wwww.......", "................"], {'f': 'fire', 'y': 'gold', 'w': 'wo2'})
M['torch'] = meta('torch', True, cv)
cv = canvas(16, 16, 'st'); rect(cv, 0, 0, 15, 5, 'rf'); 
for x in range(0, 16, 4):
    rect(cv, x, 0, x + 1, 5, 'wc')
rect(cv, 1, 6, 1, 15, 'wo2'); rect(cv, 14, 6, 14, 15, 'wo2'); rect(cv, 0, 9, 15, 12, 'wo'); px(cv, 4, 8, 'fr'); px(cv, 6, 8, 'fy'); px(cv, 9, 8, 'g1'); px(cv, 11, 8, 'fr')
M['stall'] = meta('stall', True, cv)
cv = grass(0); rect(cv, 2, 2, 13, 9, 'wo'); rect(cv, 2, 2, 13, 2, 'wo2'); rect(cv, 2, 9, 13, 9, 'wo2'); rect(cv, 7, 10, 8, 15, 'wo2'); rect(cv, 4, 5, 11, 5, 'wo2'); rect(cv, 4, 7, 9, 7, 'wo2')
M['sign'] = meta('sign', True, cv)
cv = canvas(16, 16, 's1')
for (x, y) in ((3, 4), (10, 9), (6, 12)):
    art(cv, [".ff.", "ffff", ".ww."], {'f': 'fr', 'w': 'wc'}, x, y)
M['mushrooms'] = meta('mushrooms', False, cv)
cv = canvas(16, 16, 'g1')
for x in range(0, 16, 4):
    rect(cv, x + 1, 2, x + 1, 14, 'g3'); px(cv, x + 1, 1, 'fy'); px(cv, x + 2, 2, 'fy'); px(cv, x, 3, 'fy')
M['wheat'] = meta('wheat', False, cv)
cv = canvas(16, 16, 'r3')
for _ in range(20):
    px(cv, rng.randrange(16), rng.randrange(16), 'r1')
rect(cv, 0, 0, 15, 1, 'r2')
M['cliff'] = meta('cliff', True, cv)

# ------------------------------------------------------------------ Karte
W, H = 80, 60
mp = [[M['grass']] * W for _ in range(H)]
r = random.Random(1234)


def fill(x0, y0, x1, y1, t):
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            mp[y][x] = t


def scatter(x0, y0, x1, y1, t, p, on=None):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= x < W and 0 <= y < H and r.random() < p and (on is None or mp[y][x] in on):
                mp[y][x] = t


for y in range(H):
    for x in range(W):
        mp[y][x] = M['grass2'] if r.random() < 0.15 else M['grass']
scatter(0, 0, W - 1, H - 1, M['flowers'], 0.03)

# Gebirge im Norden mit Mine
fill(36, 0, 79, 13, M['cliff'])
fill(40, 2, 76, 10, M['cavewall'])
fill(42, 4, 74, 8, M['cave'])
fill(43, 3, 50, 9, M['cave'])
fill(52, 3, 58, 5, M['cave'])
fill(60, 6, 66, 9, M['cave'])
fill(68, 3, 74, 9, M['cave'])       # Bosshoehle
fill(66, 5, 67, 6, M['cave'])
for x in (44, 48, 54, 58, 62, 70, 73):
    mp[2][x] = M['torch']
fill(57, 9, 58, 12, M['cave'])
mp[13][57] = M['entrance']; mp[13][58] = M['entrance']
fill(57, 14, 58, 20, M['path'])

# Fluss
for y in range(H):
    x = 30 + int(2 * __import__('math').sin(y / 6))
    if y >= 14 or True:
        fill(x, y, x + 2, y, M['water'])
# Bruecken
for y in (31, 47):
    x = 30 + int(2 * __import__('math').sin(y / 6))
    fill(x, y, x + 2, y + 1, M['bridge'])

# Wald Grauwald (Osten)
scatter(34, 15, 78, 40, M['tree'], 0.22, on=(M['grass'], M['grass2'], M['flowers']))
scatter(34, 15, 78, 40, M['bush'], 0.04, on=(M['grass'], M['grass2']))
for (cx, cy, rad) in ((44, 24, 3), (54, 30, 4), (66, 22, 4), (70, 34, 3), (50, 19, 3)):
    for y in range(cy - rad, cy + rad + 1):
        for x in range(cx - rad, cx + rad + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= rad * rad:
                mp[y][x] = M['grass'] if r.random() < 0.85 else M['flowers']

# Moor (Suedosten)
fill(34, 42, 78, 57, M['swamp'])
scatter(34, 42, 78, 57, M['swampwater'], 0.12, on=(M['swamp'],))
scatter(34, 42, 78, 57, M['mud'], 0.12, on=(M['swamp'],))
scatter(34, 42, 78, 57, M['reeds'], 0.08, on=(M['swamp'],))
scatter(34, 42, 78, 57, M['deadtree'], 0.04, on=(M['swamp'],))
scatter(34, 42, 78, 57, M['mushrooms'], 0.03, on=(M['swamp'],))

# Wege
def hpath(x0, x1, y):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for yy in (y, y + 1):
            if mp[yy][x] not in (M['water'], M['bridge']):
                mp[yy][x] = M['path']


def vpath(x, y0, y1):
    for y in range(min(y0, y1), max(y0, y1) + 1):
        for xx in (x, x + 1):
            if mp[y][xx] not in (M['water'], M['bridge']):
                mp[y][xx] = M['path']


hpath(10, 77, 31)     # Hauptstrasse nach Osten
vpath(57, 14, 31)     # zur Mine
hpath(20, 60, 47)     # Suedstrasse ins Moor
vpath(20, 31, 47)
vpath(16, 8, 31)      # nach Norden zu den Feldern

# Dorf Lindhain
fill(8, 24, 26, 39, M['grass'])
fill(13, 28, 22, 34, M['plaza'])
mp[31][17] = M['well']


def house(x, y, w=4):
    fill(x, y, x + w - 1, y, M['roof_m']); mp[y][x] = M['roof_l']; mp[y][x + w - 1] = M['roof_r']
    fill(x, y + 1, x + w - 1, y + 1, M['roof_m']); mp[y + 1][x] = M['roof_l']; mp[y + 1][x + w - 1] = M['roof_r']
    fill(x, y + 2, x + w - 1, y + 2, M['window'])
    mp[y + 2][x + w // 2] = M['door']


house(9, 24); house(15, 24); house(21, 24, 5)
house(9, 35); house(22, 35)
mp[34][14] = M['stall']; mp[34][15] = M['stall']; mp[34][20] = M['stall']
mp[30][23] = M['sign']
hpath(11, 13, 27); hpath(17, 17, 27); hpath(22, 23, 27)
# Friedhof (Wiederbelebung)
fill(14, 37, 19, 39, M['grass2'])
for x in (14, 16, 18):
    mp[37][x] = M['grave']
# Zaun ums Dorf
for x in range(7, 28):
    if mp[22][x] not in (M['path'],):
        mp[22][x] = M['fence']
    if mp[41][x] not in (M['path'],):
        mp[41][x] = M['fence']
for y in range(22, 42):
    if mp[y][7] != M['path']:
        mp[y][7] = M['fence']
    if mp[y][27] != M['path']:
        mp[y][27] = M['fence']
# Felder im Norden
fill(8, 6, 24, 16, M['wheat'])
fill(8, 11, 24, 11, M['path'])
scatter(2, 2, 28, 20, M['tree'], 0.05, on=(M['grass'], M['grass2']))
# Wiesen im Suedwesten
scatter(2, 43, 28, 57, M['tree'], 0.12, on=(M['grass'], M['grass2'], M['flowers']))
scatter(2, 43, 28, 57, M['rock'], 0.03, on=(M['grass'], M['grass2']))
# Rand
for y in range(H):
    for x in range(W):
        if x < 2 or y < 2 and x < 36 or x >= W - 2 or y >= H - 2:
            if mp[y][x] not in (M['cliff'], M['cavewall']):
                mp[y][x] = M['tree']
for y in range(0, 14):
    for x in range(36, 80):
        if x in (36, 37, 78, 79) or y in (0, 1):
            if mp[y][x] == M['cave']:
                mp[y][x] = M['cavewall']

def tile_at(x, y):
    return mp[y][x]


def solid(x, y):
    return META[mp[y][x]][1]


def free_spots(x0, y0, x1, y1, allowed):
    return [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
            if mp[y][x] in allowed and not solid(x, y)]


# ------------------------------------------------------------------ Spawns
MOB = dict(wolf=0, boar=1, spider=2, kobold=3, boss=4, lurker=5)
spawns = []
pick = random.Random(99)
grassy = (M['grass'], M['grass2'], M['flowers'])
for (kind, n, area, allowed) in (
    ('boar', 10, (34, 15, 52, 40), grassy),
    ('wolf', 12, (46, 15, 78, 40), grassy),
    ('boar', 5, (3, 44, 27, 56), grassy),
    ('spider', 12, (36, 43, 77, 56), (M['swamp'], M['mud'], M['reeds'], M['mushrooms'])),
    ('lurker', 5, (55, 48, 77, 56), (M['swamp'], M['mud'], M['reeds'])),
    ('kobold', 14, (42, 3, 66, 9), (M['cave'],)),
):
    spots = free_spots(*area, allowed)
    pick.shuffle(spots)
    for (x, y) in spots[:n]:
        spawns.append((MOB[kind], x * 16 + 8, y * 16 + 8))
spawns.append((MOB['boss'], 72 * 16, 6 * 16))

# Moorlilien (Sammelobjekte) und Spaeher
herbs = []
spots = free_spots(36, 43, 77, 56, (M['swamp'], M['reeds']))
pick.shuffle(spots)
for (x, y) in spots[:8]:
    herbs.append((x * 16 + 8, y * 16 + 8))
scout = (74 * 16 + 8, 54 * 16 + 8)
mp[54][74] = M['swamp']

npcs = [  # (Art, x, y)
    (0, 24 * 16 + 8, 32 * 16),     # Hauptmann Brandt am Osttor
    (1, 11 * 16 + 8, 28 * 16),     # Kraeuterfrau Mira
    (2, 17 * 16 + 8, 35 * 16 + 8), # Haendler Olaf
    (3, 15 * 16, 30 * 16),         # Buerger
    (3, 20 * 16, 33 * 16),
]
start = (18 * 16, 29 * 16)
graveyard = (16 * 16 + 8, 39 * 16)

# ------------------------------------------------------------------ Ausgabe
def to_png(path):
    cols = 32
    rows = (len(tiles) + cols - 1) // cols
    img = Image.new("RGBA", (cols * 8, rows * 8), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        ox, oy = (i % cols) * 8, (i // cols) * 8
        for y in range(8):
            for x in range(8):
                c = t[y][x]
                if c != 'T':
                    img.putpixel((ox + x, oy + y), C[c] + (255,))
    img.save(path)


def main():
    root = __file__.rsplit('/', 2)[0]
    to_png(root + '/gfx/tiles.png')
    lut = [0] * 256
    for i, ch in enumerate(font.CHARS):
        if ord(ch) < 256:
            lut[ord(ch)] = i
    with open(root + '/src/map_data.rs', 'w') as f:
        f.write("#![allow(dead_code)]\n// Automatisch erzeugt von tools/gen_world.py - nicht von Hand aendern\n\n")
        f.write("pub const FONT_BASE: usize = %d;\n" % FONT_BASE)
        f.write("pub const FONT_HI_BASE: usize = %d;\n" % FONT_HI_BASE)
        f.write("pub const FONT_LUT: [u8; 256] = %s;\n" % lut)
        for k, v in UI.items():
            f.write("pub const UI_%s: usize = %d;\n" % (k.upper(), v))
        f.write("pub const META_BASE: usize = %d;\n" % META_BASE)
        f.write("pub const MAP_W: i32 = %d;\npub const MAP_H: i32 = %d;\n" % (W, H))
        f.write("pub const SOLID: [bool; %d] = [%s];\n" % (len(META), ", ".join("true" if s else "false" for _, s in META)))
        for k, v in M.items():
            f.write("pub const T_%s: u8 = %d;\n" % (k.upper(), v))
        flat = [mp[y][x] for y in range(H) for x in range(W)]
        f.write("pub static MAP: [u8; %d] = [\n" % len(flat))
        for y in range(H):
            f.write("    " + ",".join(str(v) for v in flat[y * W:(y + 1) * W]) + ",\n")
        f.write("];\n")
        f.write("pub static MOB_SPAWNS: [(u8, i32, i32); %d] = %s;\n" % (len(spawns), "[" + ", ".join("(%d, %d, %d)" % s for s in spawns) + "]"))
        f.write("pub static HERBS: [(i32, i32); %d] = %s;\n" % (len(herbs), "[" + ", ".join("(%d, %d)" % h for h in herbs) + "]"))
        f.write("pub static NPCS: [(u8, i32, i32); %d] = %s;\n" % (len(npcs), "[" + ", ".join("(%d, %d, %d)" % n for n in npcs) + "]"))
        f.write("pub const SCOUT: (i32, i32) = (%d, %d);\n" % scout)
        f.write("pub const START: (i32, i32) = (%d, %d);\n" % start)
        f.write("pub const GRAVEYARD: (i32, i32) = (%d, %d);\n" % graveyard)
    # Vorschau der Karte
    prev = Image.new("RGB", (W * 4, H * 4))
    pal = {}
    for i, (name, s) in enumerate(META):
        t0 = tiles[META_BASE + i * 4]
        c = t0[4][4]
        pal[i] = C[c] if c != 'T' else (0, 0, 0)
    for y in range(H):
        for x in range(W):
            for dy in range(4):
                for dx in range(4):
                    prev.putpixel((x * 4 + dx, y * 4 + dy), pal[mp[y][x]])
    for k, x, yy in spawns:
        prev.putpixel((x // 4, yy // 4), (255, 0, 0))
    prev.save(root + '/gfx/map_preview.png')
    print("Kacheln:", len(tiles), "Metakacheln:", len(META), "Spawns:", len(spawns))


main()
