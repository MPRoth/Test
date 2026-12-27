#!/usr/bin/env python3
"""Prueft alle Faelle unabhaengig vom Generator: genau eine Loesung, richtiger Taeter,
das Opfer hat keine eigenen Hinweise (nur: allein mit dem Taeter im Raum),
kein Hinweis nennt das Opfer, und jede Fallnummer (id) kommt je Stufe nur einmal vor."""
import re, itertools, os, sys
# Aufruf: verify_cases.py [Datei] (Standard: src/cases.rs der GBA-Fassung)
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'cases.rs')
src = open(path).read()
# Stufe je Fall aus den Bloecken der Datei
blocks = src.split('pub static CASES')[1].split('\n    [\n')[1:]
level_of = []
for l, blk in enumerate(blocks):
    level_of += [l] * blk.count('Case{')
pat = re.compile(r'Case\{(?:id:(?P<id>\d+),)?n:(\d+),cells:\[([^\]]*)\],win:\[([^\]]*)\],rooms:\[([^\]]*)\],names:\[([^\]]*)\],sol:\[([^\]]*)\],murderer:(\d+),clues:\[(.*?)\]\}')
L = lambda s: [int(v) for v in s.split(',')]
bad = 0; total = 0; ids = set()
for m in pat.finditer(src):
    total += 1
    lvl = level_of[total - 1]
    if m.group('id') is not None:
        key = (lvl, int(m.group('id')))
        if key in ids: print(total, 'doppelte id'); bad += 1
        ids.add(key)
    n = int(m.group(2)); cells = L(m.group(3)); win = L(m.group(4)); sol = L(m.group(7))[:n]; mur = int(m.group(8))
    clues = [[(int(a), int(b)) for a, b in re.findall(r'\((\d+),(\d+)\)', grp) if int(a)][:3] for grp in re.findall(r'\[([^\[\]]*)\]', m.group(9))][:n]
    room = [c & 7 for c in cells[:n*n]]; obj = [c >> 3 for c in cells[:n*n]]
    V = n - 1
    errs = []
    for p, cl in enumerate(clues):
        for t, a in cl:
            if p == V: errs.append('Opfer hat eigene Hinweise')
            if t == 6 and a == V: errs.append('Hinweis nennt Opfer')
            if t > 9: errs.append('unbekannter Typ')
    def window(i):
        r, c = divmod(i, n)
        return (r == 0 and win[0] >> c & 1) or (r == n-1 and win[1] >> c & 1) or (c == 0 and win[2] >> r & 1) or (c == n-1 and win[3] >> r & 1)
    def beside(i, o):
        r, c = divmod(i, n)
        for rr, cc in ((r+1,c),(r-1,c),(r,c+1),(r,c-1)):
            if 0 <= rr < n and 0 <= cc < n and room[rr*n+cc] == room[i] and obj[rr*n+cc] == o: return True
        return False
    def ok_unary(i, t, a):
        return {1: room[i] == a, 2: room[i] != a, 3: obj[i] == a, 4: beside(i, a), 7: obj[i] == 0,
                8: bool(window(i)), 9: not window(i)}.get(t, True)
    sols = []
    free = [i for i in range(n*n) if obj[i] <= 3]
    for perm in itertools.permutations(range(n)):          # Spalte je Zeile
        cellset = [r*n + perm[r] for r in range(n)]
        if any(obj[i] > 3 for i in cellset): continue
        # Personen den Zellen zuordnen
        cand = [[i for i in cellset if all(ok_unary(i, t, a) for t, a in clues[p])] for p in range(n)]
        if any(not c for c in cand): continue
        for assign in itertools.product(*cand):
            if len(set(assign)) < n: continue
            rooms = [room[i] for i in assign]
            good = rooms.count(rooms[V]) == 2
            for p in range(n):
                for t, a in clues[p]:
                    if t == 5 and rooms.count(rooms[p]) != 1: good = False
                    if t == 6 and rooms[a] != rooms[p]: good = False
            if good: sols.append(assign)
    if len(sols) != 1 or list(sols[0]) != sol: errs.append('Loesungen: %d' % len(sols))
    else:
        rooms = [room[i] for i in sol]
        w = [p for p in range(n-1) if rooms[p] == rooms[V]]
        if w != [mur]: errs.append('Taeter falsch')
    if errs:
        bad += 1; print(total, errs)
print('geprueft:', total, 'fehlerhaft:', bad)
