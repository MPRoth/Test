#!/usr/bin/env python3
"""Erzeugt alle Sprites als PNG (1 Bild) oder GIF (Animation) in gfx/sprites/."""
import os
from PIL import Image

ROOT = __file__.rsplit('/', 2)[0]
OUT = ROOT + '/gfx/sprites'
os.makedirs(OUT, exist_ok=True)

K = (16, 16, 24)
W = (248, 248, 240)
SKIN = (240, 192, 150)
SKIN2 = (200, 150, 110)
COL = dict(
    steel=(176, 184, 200), steel2=(110, 118, 140), red=(184, 48, 48), red2=(120, 28, 28),
    blue=(56, 88, 200), blue2=(32, 48, 128), white=(232, 228, 216), white2=(176, 168, 150),
    gold=(232, 192, 64), brown=(120, 80, 44), brown2=(80, 52, 28), green=(64, 140, 64), green2=(36, 92, 40),
    hair=(96, 60, 32), blond=(224, 196, 112), grey=(140, 140, 150), grey2=(92, 92, 104), purple=(112, 56, 140),
    purple2=(64, 28, 88), orange=(232, 128, 40), ice=(168, 224, 248), fire=(248, 140, 40), yellow=(248, 232, 120),
    kob=(176, 92, 64), kob2=(124, 60, 40), swamp=(104, 140, 80), swamp2=(64, 96, 56), black=(30, 30, 40),
)


def new(w, h):
    return [[None] * w for _ in range(h)]


def P(cv, x, y, c):
    if 0 <= y < len(cv) and 0 <= x < len(cv[0]) and c is not None:
        cv[y][x] = c


def R(cv, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            P(cv, x, y, c)


def outline(cv):
    h, w = len(cv), len(cv[0])
    out = [row[:] for row in cv]
    for y in range(h):
        for x in range(w):
            if cv[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < w and 0 <= yy < h and cv[yy][xx] is not None and cv[yy][xx] != K:
                        out[y][x] = K
                        break
    return out


def img(cv):
    h, w = len(cv), len(cv[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            if cv[y][x] is not None:
                im.putpixel((x, y), cv[y][x] + (255,))
    return im


def save(name, frames, duration=200):
    ims = [img(outline(f)) for f in frames]
    if len(ims) == 1:
        ims[0].save(f"{OUT}/{name}.png")
    else:
        ims[0].save(f"{OUT}/{name}.gif", save_all=True, append_images=ims[1:], duration=duration,
                    loop=0, disposal=2, transparency=0)


def save_raw(name, frames):
    """ohne automatischen Umriss"""
    ims = [img(f) for f in frames]
    if len(ims) == 1:
        ims[0].save(f"{OUT}/{name}.png")
    else:
        ims[0].save(f"{OUT}/{name}.gif", save_all=True, append_images=ims[1:], duration=200, loop=0, disposal=2)


# ---------------------------------------------------------------- Humanoide
def humanoid(d, f, body, body2, hair, hat=None, weapon=None, skin=SKIN, legs=None, small=False):
    """d: 'down' | 'up' | 'side'(nach rechts), f: 0/1 Schrittphase"""
    cv = new(16, 16)
    legs = legs or COL['brown2']
    oy = 1 if small else 0
    # Beine
    if d == 'side':
        a, b = (6, 9) if f == 0 else (7, 8)
        R(cv, a, 13, a + 1, 15, legs); R(cv, b, 13, b + 1, 15, legs)
    else:
        if f == 0:
            R(cv, 5, 13, 6, 15, legs); R(cv, 9, 13, 10, 14, legs)
        else:
            R(cv, 5, 13, 6, 14, legs); R(cv, 9, 13, 10, 15, legs)
    # Koerper
    if d == 'side':
        R(cv, 5, 7 + oy, 10, 13, body); R(cv, 5, 12, 10, 12, body2)
        R(cv, 8, 8 + oy, 9, 11, body2)  # Arm
        R(cv, 8, 12, 9, 12, skin)
    else:
        R(cv, 4, 7 + oy, 11, 13, body); R(cv, 4, 12, 11, 12, body2)
        R(cv, 3, 8 + oy, 3, 11, body2); R(cv, 12, 8 + oy, 12, 11, body2)
        P(cv, 3, 12, skin); P(cv, 12, 12, skin)
        if d == 'down':
            R(cv, 7, 7 + oy, 8, 12, body2)
    # Kopf
    hx = 5 if d != 'side' else 6
    R(cv, hx, 2 + oy, hx + 5, 6 + oy, skin)
    R(cv, hx, 1 + oy, hx + 5, 2 + oy, hair)
    if d == 'down':
        P(cv, hx + 1, 4 + oy, K); P(cv, hx + 4, 4 + oy, K)
        P(cv, hx, 3 + oy, hair); P(cv, hx + 5, 3 + oy, hair)
    elif d == 'up':
        R(cv, hx, 2 + oy, hx + 5, 5 + oy, hair)
    else:
        R(cv, hx, 2 + oy, hx + 1, 4 + oy, hair)
        P(cv, hx + 4, 4 + oy, K)
        P(cv, hx + 6, 4 + oy, skin)
    # Kopfbedeckung
    if hat == 'helm':
        R(cv, hx - 1 if d != 'side' else hx, 0 + oy, hx + 5, 2 + oy, COL['steel'])
        P(cv, hx + 2, 0 + oy, COL['steel2']); P(cv, hx + 3, 0 + oy, COL['steel2'])
        if d == 'down':
            R(cv, hx, 3 + oy, hx, 5 + oy, COL['steel']); R(cv, hx + 5, 3 + oy, hx + 5, 5 + oy, COL['steel'])
    elif hat == 'wizard':
        R(cv, hx - 1, 2 + oy, hx + 6, 2 + oy, body2)
        R(cv, hx, 1, hx + 5, 1, body); R(cv, hx + 1, 0, hx + 4, 0, body)
        P(cv, hx + 3, 0, COL['yellow'])
    elif hat == 'hood':
        R(cv, hx - 1, 1 + oy, hx + 6, 2 + oy, body); R(cv, hx - 1, 3 + oy, hx - 1, 6 + oy, body)
        R(cv, hx + 6, 3 + oy, hx + 6, 6 + oy, body)
        if d == 'up':
            R(cv, hx - 1, 1 + oy, hx + 6, 6 + oy, body)
    elif hat == 'candle':
        R(cv, hx + 2, 0, hx + 3, 1 + oy, COL['white']); P(cv, hx + 2, 0, COL['fire']) if oy else P(cv, hx + 2, 0, COL['fire'])
        R(cv, hx - 1, 2 + oy, hx + 6, 2 + oy, COL['brown'])
    elif hat == 'cap':
        R(cv, hx - 1, 0 + oy, hx + 6, 1 + oy, COL['green2'])
    # Waffe
    if weapon == 'sword':
        if d == 'side':
            R(cv, 11, 3, 11, 10, COL['steel']); P(cv, 11, 2, W); R(cv, 10, 10, 12, 10, COL['gold']); P(cv, 11, 11, COL['brown'])
        elif d == 'down':
            R(cv, 13, 4, 13, 11, COL['steel']); P(cv, 13, 3, W); R(cv, 12, 11, 14, 11, COL['gold'])
        else:
            R(cv, 2, 4, 2, 11, COL['steel']); R(cv, 1, 11, 3, 11, COL['gold'])
    elif weapon == 'staff':
        x = 12 if d == 'side' else (13 if d == 'down' else 2)
        R(cv, x, 3, x, 15, COL['brown']); R(cv, x - 1, 1, x + 1, 2, COL['ice']); P(cv, x, 1, W)
    elif weapon == 'mace':
        x = 12 if d == 'side' else (13 if d == 'down' else 2)
        R(cv, x, 6, x, 13, COL['brown']); R(cv, x - 1, 4, x + 1, 6, COL['gold'])
    return cv


CLASSES = {
    'warrior': dict(body=COL['red'], body2=COL['steel2'], hair=COL['hair'], hat='helm', weapon='sword', legs=COL['steel2']),
    'mage': dict(body=COL['blue'], body2=COL['blue2'], hair=COL['blond'], hat='wizard', weapon='staff', legs=COL['blue2']),
    'priest': dict(body=COL['white'], body2=COL['gold'], hair=COL['brown'], hat='hood', weapon='mace', legs=COL['white2']),
}
for name, kw in CLASSES.items():
    for d in ('down', 'up', 'side'):
        save(f"{name}_{d}", [humanoid(d, 0, **kw), humanoid(d, 1, **kw)])

NPCS = {
    'guard': dict(body=COL['blue'], body2=COL['steel2'], hair=COL['hair'], hat='helm', weapon='sword', legs=COL['steel2']),
    'herbalist': dict(body=COL['green'], body2=COL['green2'], hair=COL['hair'], hat='cap', legs=COL['green2']),
    'merchant': dict(body=COL['brown'], body2=COL['white2'], hair=COL['grey'], legs=COL['brown2']),
    'villager': dict(body=COL['orange'], body2=COL['brown'], hair=COL['blond'], legs=COL['brown2']),
}
for name, kw in NPCS.items():
    save(f"npc_{name}", [humanoid('down', 0, **kw), humanoid('down', 0, **kw)])

# Kobold (klein, Kerze auf dem Kopf)
kob = dict(body=COL['brown'], body2=COL['brown2'], hair=COL['kob2'], hat='candle', skin=COL['kob'], legs=COL['kob2'], small=True)
save("kobold", [humanoid('side', 0, weapon=None, **kob), humanoid('side', 1, weapon=None, **kob)])


# ---------------------------------------------------------------- Tiere
def wolf(f):
    cv = new(16, 16)
    g, g2 = COL['grey'], COL['grey2']
    R(cv, 3, 7, 11, 11, g); R(cv, 3, 10, 11, 11, g2)
    R(cv, 11, 5, 14, 9, g); P(cv, 15, 8, g2); P(cv, 15, 7, g); P(cv, 13, 6, K)
    P(cv, 11, 4, g); P(cv, 12, 3, g)  # Ohr
    R(cv, 0, 6, 2, 7, g); P(cv, 0, 5, g)  # Schwanz
    legs = [(4, 12), (6, 12), (9, 12), (11, 12)] if f == 0 else [(3, 12), (7, 12), (8, 12), (12, 12)]
    for x, y in legs:
        R(cv, x, y, x, y + 3, g2)
    return cv


def boar(f):
    cv = new(16, 16)
    b, b2 = COL['brown'], COL['brown2']
    R(cv, 2, 6, 11, 12, b); R(cv, 3, 5, 10, 5, b2); R(cv, 2, 11, 11, 12, b2)
    R(cv, 11, 7, 14, 11, b); R(cv, 14, 9, 15, 10, COL['kob']); P(cv, 12, 8, K)
    P(cv, 13, 11, W); P(cv, 14, 12, W)  # Hauer
    P(cv, 11, 5, b2); P(cv, 1, 7, b2)
    legs = [(3, 13), (5, 13), (9, 13), (11, 13)] if f == 0 else [(2, 13), (6, 13), (8, 13), (12, 13)]
    for x, y in legs:
        R(cv, x, y, x, y + 2, b2)
    return cv


def spider(f):
    cv = new(16, 16)
    p, p2 = COL['purple'], COL['purple2']
    R(cv, 5, 5, 10, 11, p); R(cv, 6, 3, 9, 5, p2); P(cv, 6, 4, COL['fire']); P(cv, 9, 4, COL['fire'])
    R(cv, 6, 7, 9, 9, p2)
    off = 0 if f == 0 else 1
    for i, y in enumerate((5, 7, 9, 11)):
        dy = off if i % 2 else -off
        R(cv, 1, y + dy, 4, y + dy, K); P(cv, 0, y + dy + 1, K)
        R(cv, 11, y - dy, 14, y - dy, K); P(cv, 15, y - dy + 1, K)
    return cv


def lurker(f):
    cv = new(16, 16)
    s, s2 = COL['swamp'], COL['swamp2']
    top = 5 if f == 0 else 6
    R(cv, 2, top + 3, 13, 14, s); R(cv, 4, top, 11, top + 3, s); R(cv, 2, 13, 13, 14, s2)
    P(cv, 6, top + 2, COL['yellow']); P(cv, 9, top + 2, COL['yellow']); P(cv, 6, top + 3, K); P(cv, 9, top + 3, K)
    R(cv, 6, top + 6, 9, top + 6, K)
    for x in (3, 7, 11):
        P(cv, x, top + 5, s2)
    return cv


save("wolf", [wolf(0), wolf(1)])
save("boar", [boar(0), boar(1)])
save("spider", [spider(0), spider(1)])
save("lurker", [lurker(0), lurker(1)])


def boss(f):
    cv = new(32, 32)
    k, k2 = COL['kob'], COL['kob2']
    oy = 0 if f == 0 else 1
    R(cv, 8, 14 + oy, 23, 27, COL['brown']); R(cv, 8, 25, 23, 27, COL['brown2'])  # Koerper
    R(cv, 9, 4 + oy, 22, 14 + oy, k); R(cv, 9, 12 + oy, 22, 14 + oy, k2)  # Kopf
    P(cv, 12, 8 + oy, COL['fire']); P(cv, 13, 8 + oy, COL['fire']); P(cv, 18, 8 + oy, COL['fire']); P(cv, 19, 8 + oy, COL['fire'])
    R(cv, 13, 11 + oy, 18, 11 + oy, K); P(cv, 13, 12 + oy, W); P(cv, 18, 12 + oy, W)
    R(cv, 7, 6 + oy, 8, 9 + oy, k); R(cv, 23, 6 + oy, 24, 9 + oy, k)  # Ohren
    # Krone
    R(cv, 10, 2 + oy, 21, 4 + oy, COL['gold'])
    for x in (10, 13, 16, 19, 21):
        P(cv, x, 1 + oy, COL['gold'])
    P(cv, 15, 3 + oy, COL['red']); P(cv, 12, 3 + oy, COL['blue'])
    # Arme + Spitzhacke
    R(cv, 5, 15 + oy, 7, 22, k); R(cv, 24, 15 + oy, 26, 22, k)
    R(cv, 27, 6, 27, 26, COL['brown']); R(cv, 24, 4 + oy * 2, 31, 6 + oy * 2, COL['steel'])
    # Beine
    R(cv, 10, 28, 13, 31, k2); R(cv, 18, 28, 21, 31, k2)
    R(cv, 8, 19, 23, 19, COL['gold'])  # Guertel
    return cv


save("boss", [boss(0), boss(1)], duration=300)

# ---------------------------------------------------------------- Effekte & Marker
def small(rows, mp):
    h = len(rows); w = len(rows[0])
    cv = new(w, h)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in mp:
                P(cv, x, y, mp[ch])
    return cv


save_raw("mark_quest", [small(["..kkk...", "..kyk...", "..kyk...", "..kyk...", "..kyk...", "..kkk...", "..kyk...", "..kkk..."], {'k': K, 'y': COL['gold']})])
save_raw("mark_done", [small([".kkkkk..", "kyyyyyk.", "kykkkyk.", "kkkkyyk.", "..kyykk.", "..kkkk..", "..kyyk..", "..kkkk.."], {'k': K, 'y': COL['gold']})])
save_raw("target", [small(["................", "....rrrrrrrr....", "..rr........rr..", ".r............r.", "..rr........rr..", "....rrrrrrrr....", "................", "................"], {'r': (232, 48, 48)})])
save("frostbolt", [small(["........", "...ii...", "..iwwi..", ".iwwwwi.", ".iwwwwi.", "..iwwi..", "...ii...", "........"], {'i': COL['ice'], 'w': W})])
save("fireball", [small(["........", "...ff...", "..fyyf..", ".fyywyf.", ".fyyyyf.", "..fyyf..", "...ff...", "........"], {'f': COL['fire'], 'y': COL['yellow'], 'w': W})])
save("holybolt", [small(["........", "...yy...", "..ywwy..", ".yw..wy.", ".yw..wy.", "..ywwy..", "...yy...", "........"], {'y': COL['yellow'], 'w': W})])
save_raw("slash", [small(["................", "..........www...", "............ww..", ".............ww.", "..............w.", "..............w.", "..............w.", ".............ww.", "............ww..", "..........www...", "................", "................", "................", "................", "................", "................"], {'w': W})])
save_raw("loot", [small(["........", "...kk...", "..kbbk..", ".kbybbk.", ".kbbbbk.", ".kbbbbk.", "..kkkk..", "........"], {'k': K, 'b': COL['brown'], 'y': COL['gold']})])
save("herb", [small(["................", "................", "......w.w.......", ".....wpwpw......", "......wpw.......", ".......g........", "......gg........", ".......g.g......", ".......gg.......", "................"] + ["................"] * 6, {'w': W, 'p': (232, 140, 200), 'g': COL['green']})])
save("scout", [small(["................", "................", "................", "................", "................", "................", "....hhss........", "...hhssss.bbbbb.", "...hhssss.bbbbb.", "....hhss..bbbbb.", "..........ll.ll.", "................", "................", "................", "................", "................"], {'h': COL['hair'], 's': SKIN, 'b': COL['green2'], 'l': COL['brown2']})])


def ring(color, r0, r1, n=32):
    cv = new(32, 32)
    for y in range(32):
        for x in range(32):
            d = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5
            if r0 <= d <= r1:
                P(cv, x, y, color)
    return cv


save_raw("nova", [ring(COL['ice'], 11, 14), ring(W, 13, 15)])
save_raw("whirl", [ring(W, 12, 14), ring(COL['steel'], 13, 15)])
save_raw("lightwave", [ring(COL['yellow'], 11, 14), ring(W, 13, 15)])
heal = small(["................", "......gg........", "......gg........", "....gggggg......", "....gggggg......", "......gg........", "......gg..g.....", ".........ggg....", "..g.......g.....", ".ggg............", "..g.............", "................", "................", "................", "................", "................"], {'g': (96, 232, 96)})
save_raw("healfx", [heal])

# Schadenszahlen: 8x8 je Ziffer, drei Farben
DIG = {
    '0': [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."], '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"], '3': ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."], '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."], '7': ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."], '9': [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    '+': [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
}
for cname, col in (('y', COL['yellow']), ('r', (248, 72, 72)), ('g', (112, 240, 112))):
    frames = []
    for ch in "0123456789+":
        cv = new(8, 8)
        for y, row in enumerate(DIG[ch]):
            for x, p in enumerate(row):
                if p == '#':
                    P(cv, x + 1, y, col)
        frames.append(outline(cv))
    ims = [img(f) for f in frames]
    ims[0].save(f"{OUT}/digits_{cname}.gif", save_all=True, append_images=ims[1:], duration=100, loop=0, disposal=2)

print("Sprites:", len(os.listdir(OUT)))
