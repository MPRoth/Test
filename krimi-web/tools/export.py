#!/usr/bin/env python3
"""Uebernimmt Faelle und Grafiken fuer die Web-App (Grafiken aus krimi-gba, Faelle aus tools/cases_web.rs).

  * cases.json: je Stufe eine Liste von Faellen
      [id, n, cells, win, rooms, names, sol, murderer, clues]
    cells: Raum (Bits 0-2) | Gegenstand << 3, zeilenweise (n*n Werte)
    clues: je Person eine Liste [Typ, Parameter]; die letzte Person ist das Opfer
  * img/: Bodenkacheln, Figuren, Gegenstaende und App-Icons
Aufruf aus dem Ordner krimi-web: python3 tools/export.py
"""
import json, os, re, shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.dirname(HERE)
GBA = os.path.join(WEB, '..', 'krimi-gba')
IMG = os.path.join(WEB, 'img')

CASE_RE = re.compile(r'Case\{id:(\d+),n:(\d+),cells:\[([^\]]*)\],win:\[([^\]]*)\],rooms:\[([^\]]*)\],'
                     r'names:\[([^\]]*)\],sol:\[([^\]]*)\],murderer:(\d+),clues:\[(.*?)\]\}')


def cases():
    # Die Web-Fassung hat mehr Faelle (tools/cases_web.rs, erzeugt mit
    # CASES_PER_LEVEL=1800 python3 ../krimi-gba/tools/gen_cases.py tools/cases_web.rs);
    # ohne diese Datei werden die Faelle der GBA-Fassung genommen.
    web = os.path.join(HERE, 'cases_web.rs')
    src = open(web if os.path.exists(web) else os.path.join(GBA, 'src', 'cases.rs')).read()
    body = src.split('pub static CASES')[1]
    levels = []
    for block in body.split('\n    [\n')[1:]:
        lv = []
        for m in CASE_RE.finditer(block):
            L = lambda g: [int(v) for v in g.split(',')]
            n = int(m.group(2))
            cells = L(m.group(3))[:n * n]
            nrooms = max(v & 7 for v in cells) + 1
            groups = re.findall(r'\[([^\[\]]*)\]', m.group(9))[:n]
            clues = [[[int(a), int(b)] for a, b in re.findall(r'\((\d+),(\d+)\)', g) if int(a)] for g in groups]
            lv.append([int(m.group(1)), n, cells, L(m.group(4)), L(m.group(5))[:nrooms],
                       L(m.group(6))[:n], L(m.group(7))[:n], int(m.group(8)), clues])
        levels.append(lv)
    with open(os.path.join(WEB, 'cases.json'), 'w') as f:
        f.write('[\n' + ',\n'.join('[\n' + ',\n'.join(json.dumps(c, separators=(',', ':')) for c in lv) + '\n]'
                                   for lv in levels) + '\n]\n')
    print('Faelle:', [len(lv) for lv in levels])


def images():
    os.makedirs(IMG, exist_ok=True)
    tiles = Image.open(os.path.join(GBA, 'gfx', 'tiles.png')).convert('RGBA')
    for k in range(9):
        tiles.crop((k * 8, 0, k * 8 + 8, 8)).save(os.path.join(IMG, 'floor%d.png' % k))
    spr = os.path.join(GBA, 'gfx', 'sprites')
    for name in ['chair', 'bed', 'carpet', 'plant', 'table', 'shelf', 'tv', 'xmark', 'xauto'] + \
                ['person%d' % k for k in range(7)]:
        shutil.copy(os.path.join(spr, name + '.png'), os.path.join(IMG, name + '.png'))
    # App-Icon: Grundriss-Ausschnitt mit einer Figur
    for size, name in ((180, 'apple-touch-icon.png'), (192, 'icon-192.png'), (512, 'icon-512.png')):
        base = Image.new('RGBA', (32, 32), (28, 32, 60, 255))
        for ty in range(3):
            for tx in range(3):
                base.paste(tiles.crop((((tx + ty) % 2) * 8 + 16, 0, ((tx + ty) % 2) * 8 + 24, 8)), (4 + tx * 8, 4 + ty * 8))
        p = Image.open(os.path.join(spr, 'person0.png')).convert('RGBA')
        base.alpha_composite(p, (8, 8))
        base.resize((size, size), Image.NEAREST).save(os.path.join(IMG, name))


if __name__ == '__main__':
    cases()
    images()
