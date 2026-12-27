#!/usr/bin/env python3
"""Erzeugt die Kriminalfaelle fuer KRIMI-RASTER (GBA) und schreibt src/cases.rs.

Regeln:
  * n x n Raster, durch Waende in Raeume geteilt; an den Aussenwaenden gibt es Fenster.
  * Gegenstaende: Stuhl, Bett, Teppich (betretbar), Pflanze, Tisch, Regal, Fernseher (nicht betretbar).
  * n Personen (n-1 Verdaechtige + Opfer), genau eine pro Zeile und Spalte.
  * Der Taeter ist der einzige Verdaechtige, der mit dem Opfer allein in einem Raum war.
  * Keine Hinweise auf Reihen oder Spalten. Das Opfer hat keine Hinweise auf andere Personen,
    und kein Hinweis nennt das Opfer (sonst waere der Taeter verraten).
Jeder Fall hat genau eine Loesung. Innerhalb einer Stufe sind die Faelle nach Schwierigkeit
aufsteigend sortiert.
"""
import ctypes
import os
import random
import re
import subprocess
import sys
from multiprocessing import Pool

CASES_PER_LEVEL = int(os.environ.get("CASES_PER_LEVEL", "300"))

# ------------------------------------------------------------------ schneller Loeser (C, optional)
_HERE = os.path.dirname(os.path.abspath(__file__))
_PURE_PYTHON = False


def _load_fast():
    """Laedt tools/fastsolve.c als Bibliothek (wird bei Bedarf mit gcc uebersetzt).
    Ohne C-Compiler laeuft der langsamere Python-Loeser mit gleichem Ergebnis."""
    src, lib = os.path.join(_HERE, "fastsolve.c"), os.path.join(_HERE, "fastsolve.so")
    try:
        if not os.path.exists(lib) or os.path.getmtime(lib) < os.path.getmtime(src):
            subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", lib, src], check=True)
        f = ctypes.CDLL(lib).solve
        f.restype = ctypes.c_int
        return f
    except Exception:
        return None


_FAST = _load_fast()


def _fast_solve(n, room, cand, order, clues, victim, limit, prune):
    IA = lambda v: (ctypes.c_int * max(1, len(v)))(*v)
    flat = [i for cs in cand for i in cs]
    alone = [int(any(t == C_ALONE for t, _ in clues[p])) for p in range(n)]
    withm = [0] * (n * n)
    for p in range(n):
        for t, a in clues[p]:
            if t == C_WITH:
                withm[p * n + a] = 1
    nodes = ctypes.c_longlong(0)
    cnt = _FAST(n, IA(flat), IA([len(c) for c in cand]), IA(order), IA(room), max(room) + 1,
                IA(alone), IA(withm), victim, limit, int(prune), ctypes.byref(nodes))
    return cnt, nodes.value

NLEVELS = 4
MAXN = 7          # groesstes Raster (Experte)
MAXROOMS = 6
SEED = 1887

NONE, CHAIR, BED, CARPET, PLANT, TABLE, SHELF, TV = range(8)
OCCUPIABLE = {NONE, CHAIR, BED, CARPET}
BLOCKED = [PLANT, TABLE, SHELF, TV]

(C_NONE, C_ROOM, C_NOTROOM, C_ON, C_BESIDE, C_ALONE, C_WITH, C_FLOOR,
 C_WINDOW, C_NOWINDOW) = range(10)
NROOMTYPES = 9
NNAMES = 14


def make_layout(rng, n, nrooms):
    while True:
        room = [-1] * (n * n)
        for k, s in enumerate(rng.sample(range(n * n), nrooms)):
            room[s] = k
        while -1 in room:
            cand = []
            for i in range(n * n):
                if room[i] != -1:
                    continue
                for j in neighbors(n, i):
                    if room[j] != -1:
                        cand.append((i, room[j]))
            i, k = rng.choice(cand)
            room[i] = k
        if min(room.count(k) for k in range(nrooms)) >= 3:
            return room


def neighbors(n, i):
    r, c = divmod(i, n)
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rr, cc = r + dr, c + dc
        if 0 <= rr < n and 0 <= cc < n:
            yield rr * n + cc


def at_window(n, win, i):
    r, c = divmod(i, n)
    return ((r == 0 and win[0] >> c & 1) or (r == n - 1 and win[1] >> c & 1) or
            (c == 0 and win[2] >> r & 1) or (c == n - 1 and win[3] >> r & 1))


class Board:
    def __init__(self, n, room, obj, win):
        self.n, self.room, self.obj, self.win = n, room, obj, win
        self.beside = [{obj[j] for j in neighbors(n, i) if room[j] == room[i] and obj[j] != NONE}
                       for i in range(n * n)]
        self.window = [bool(at_window(n, win, i)) for i in range(n * n)]

    def unary_ok(self, i, clue):
        t, a = clue
        if t == C_ROOM: return self.room[i] == a
        if t == C_NOTROOM: return self.room[i] != a
        if t == C_ON: return self.obj[i] == a
        if t == C_FLOOR: return self.obj[i] == NONE
        if t == C_BESIDE: return a in self.beside[i]
        if t == C_WINDOW: return self.window[i]
        if t == C_NOWINDOW: return not self.window[i]
        return True

    def true_clues(self, pos, p, victim):
        i = pos[p]
        rm = self.room[i]
        out = [(C_ROOM, rm)]
        out += [(C_NOTROOM, k) for k in range(max(self.room) + 1) if k != rm]
        if self.obj[i] in (CHAIR, BED, CARPET):
            out.append((C_ON, self.obj[i]))
        if self.obj[i] == NONE:
            out.append((C_FLOOR, 0))
        out += [(C_BESIDE, o) for o in self.beside[i]]
        out.append((C_WINDOW, 0) if self.window[i] else (C_NOWINDOW, 0))
        if p != victim:
            same = [q for q in range(len(pos)) if q != p and self.room[pos[q]] == rm]
            if not same:
                out.append((C_ALONE, 0))
            out += [(C_WITH, q) for q in same if q != victim]
        return out

    def solve(self, clues, limit=2, prune=True):
        """Gibt (Anzahl Loesungen bis limit, Suchknoten) zurueck."""
        n, room = self.n, self.room
        victim = n - 1
        cand = []
        for p in range(n):
            cs = [i for i in range(n * n) if self.obj[i] in OCCUPIABLE
                  and all(self.unary_ok(i, cl) for cl in clues[p])]
            if not cs:
                return 0, 0
            cand.append(cs)
        order = sorted(range(n), key=lambda p: len(cand[p]))
        if _FAST is not None and not _PURE_PYTHON:
            return _fast_solve(n, room, cand, order, clues, victim, limit, prune)
        pos = [None] * n
        used_r, used_c = [False] * n, [False] * n
        res = [0, 0]

        def final_ok():
            rooms = [room[pos[p]] for p in range(n)]
            for p in range(n):
                for t, a in clues[p]:
                    if t == C_ALONE and rooms.count(rooms[p]) != 1: return False
                    if t == C_WITH and rooms[a] != rooms[p]: return False
            return rooms.count(rooms[victim]) == 2

        # Teilpruefung waehrend der Suche (aendert nur die Knotenzahl, nicht die Loesungen)
        alone = [any(t == C_ALONE for t, _ in clues[p]) for p in range(n)]
        withs = [[a for t, a in clues[p] if t == C_WITH] for p in range(n)]
        cnt = [0] * (max(room) + 1)

        def partial_ok(p):
            rm = room[pos[p]]
            if cnt[rm] > 1:
                for q in range(n):
                    if pos[q] is not None and alone[q] and room[pos[q]] == rm:
                        return False
            if pos[victim] is not None and cnt[room[pos[victim]]] > 2:
                return False
            for a in withs[p]:
                if pos[a] is not None and room[pos[a]] != rm:
                    return False
            for q in range(n):
                if p in withs[q] and pos[q] is not None and room[pos[q]] != rm:
                    return False
            return True

        def rec(k):
            res[1] += 1
            if k == n:
                if final_ok():
                    res[0] += 1
                return res[0] >= limit
            p = order[k]
            for i in cand[p]:
                r, c = divmod(i, n)
                if used_r[r] or used_c[c]:
                    continue
                pos[p] = i
                cnt[room[i]] += 1
                if not prune or partial_ok(p):
                    used_r[r] = used_c[c] = True
                    if rec(k + 1):
                        return True
                    used_r[r] = used_c[c] = False
                cnt[room[i]] -= 1
                pos[p] = None
            return False

        rec(0)
        return res[0], res[1]


WEIGHTS = {  # Typ: (leicht, mittel, schwer, experte)
    C_ROOM: (6, 3, 1, 1), C_NOTROOM: (1, 3, 5, 5), C_ON: (5, 3, 2, 2), C_BESIDE: (2, 3, 4, 4),
    C_ALONE: (2, 2, 3, 3), C_WITH: (2, 3, 4, 4), C_FLOOR: (1, 2, 3, 3), C_WINDOW: (4, 3, 3, 3),
    C_NOWINDOW: (1, 2, 3, 3),
}
MAX_CLUES = (2, 2, 2, 3)
GRID = (5, 6, 6, 7)


def complete_clues(rng, b, cands, clues, lvl):
    """Ergaenzt Hinweise (hoechstens MAX_CLUES je Person), bis die Loesung eindeutig ist,
    und entfernt danach ueberfluessige. Das Opfer bekommt keine Hinweise (cands leer)."""
    n = b.n
    w = lambda cl: WEIGHTS[cl[0]][lvl]
    ok = False
    for _ in range(n * MAX_CLUES[lvl]):
        cnt, _ = b.solve(clues)
        if cnt == 1:
            ok = True
            break
        best = None
        for p in range(n):
            if len(clues[p]) >= MAX_CLUES[lvl]:
                continue
            for cl in rng.sample(cands[p], min(7, len(cands[p]))):
                if cl in clues[p]:
                    continue
                trial = [list(x) for x in clues]
                trial[p].append(cl)
                c2, _ = b.solve(trial, limit=60)
                if c2 == 0:
                    continue
                score = c2 * 10 + (10 - w(cl)) + rng.random() * 3
                if best is None or score < best[0]:
                    best = (score, trial)
        if best is None:
            break
        clues = best[1]
    if not ok:
        return None
    changed = True
    while changed:
        changed = False
        for p in rng.sample(range(n), n):
            if len(clues[p]) > 1:
                for k in range(len(clues[p])):
                    trial = [list(x) for x in clues]
                    del trial[p][k]
                    if b.solve(trial)[0] == 1:
                        clues = trial
                        changed = True
                        break
    return clues


def make_case(rng, lvl):
    n = GRID[lvl]
    victim = n - 1
    while True:
        nrooms = {5: (4,), 6: (4, 5), 7: (5, 6)}[n]
        nrooms = rng.choice(nrooms)
        room = make_layout(rng, n, nrooms)
        obj = [NONE] * (n * n)
        cells = list(range(n * n))
        rng.shuffle(cells)
        nb = rng.randint(n, n + 3) if n < 7 else rng.randint(n + 3, n + 7)
        no = rng.randint(n - 1, n + 1)
        for i in cells[:nb]:
            obj[i] = rng.choice(BLOCKED)
        for i in cells[nb:nb + no]:
            obj[i] = rng.choice((CHAIR, CHAIR, BED, CARPET))
        # Fenster: Seiten (oben, unten, links, rechts), je ein Bit pro Feld
        win = [0, 0, 0, 0]
        slots = [(s, k) for s in range(4) for k in range(n)]
        for s, k in rng.sample(slots, rng.randint(n, n + 2)):
            win[s] |= 1 << k
        b = Board(n, room, obj, win)
        perm = list(range(n))
        rng.shuffle(perm)
        pos = [r * n + perm[r] for r in range(n)]
        if any(obj[i] not in OCCUPIABLE for i in pos):
            continue
        rng.shuffle(pos)
        vr = room[pos[victim]]
        with_v = [p for p in range(n - 1) if room[pos[p]] == vr]
        if len(with_v) != 1:
            continue
        murderer = with_v[0]
        cands = [b.true_clues(pos, p, victim) if p != victim else [] for p in range(n)]
        w = lambda cl: WEIGHTS[cl[0]][lvl]
        clues = [[rng.choices(cands[p], weights=[w(c) for c in cands[p]])[0]] if p != victim else []
                 for p in range(n)]
        clues = complete_clues(rng, b, cands, clues, lvl)
        if clues is None:
            continue
        direct = sum(1 for c in clues for t, _ in c if t == C_ROOM)
        if lvl >= 2 and direct > 1:
            continue
        if lvl == 1 and direct > 3:
            continue
        rtypes = rng.sample(range(NROOMTYPES), nrooms)
        names = rng.sample(range(NNAMES), n)
        c = dict(n=n, room=room, obj=obj, win=win, pos=pos, murderer=murderer,
                 clues=clues, rtypes=rtypes, names=names)
        c['score'] = case_score(c, lvl)
        return c


def case_score(c, lvl):
    """Schwierigkeit: Suchaufwand des Loesers plus Anzahl Hinweise."""
    b = Board(c['n'], c['room'], c['obj'], c['win'])
    nodes = b.solve(c['clues'], limit=99, prune=c['n'] >= 7)[1]
    direct = sum(1 for cl in c['clues'] for t, _ in cl if t == C_ROOM)
    return nodes + 25 * sum(len(x) for x in c['clues']) + (200 if lvl and direct == 0 else 0)


def work(args):
    lvl, seed = args
    return make_case(random.Random(seed), lvl)


def rust_case(c):
    n = c['n']
    cells = [c['room'][i] | (c['obj'][i] << 3) for i in range(n * n)]
    clues = []
    for p in range(MAXN):
        cl = list(c['clues'][p]) if p < n else []
        cl += [(C_NONE, 0)] * (3 - len(cl))
        clues.append("[" + ",".join("(%d,%d)" % x for x in cl) + "]")
    pad = lambda v, k: list(v) + [0] * (k - len(v))
    return ("Case{id:%d,n:%d,cells:%s,win:%s,rooms:%s,names:%s,sol:%s,murderer:%d,clues:[%s]}" % (
        c['id'], n, pad(cells, MAXN * MAXN), c['win'], pad(c['rtypes'], MAXROOMS), pad(c['names'], MAXN),
        pad(c['pos'], MAXN), c['murderer'], ",".join(clues))).replace(" ", "")


CASE_RE = re.compile(r'Case\{(?:id:(\d+),)?n:(\d+),cells:\[([^\]]*)\],win:\[([^\]]*)\],rooms:\[([^\]]*)\],'
                     r'names:\[([^\]]*)\],sol:\[([^\]]*)\],murderer:(\d+),clues:\[(.*?)\]\}')


def read_existing(path):
    """Liest vorhandene Faelle. Sie bleiben erhalten und behalten ihre feste Nummer (id),
    unter der der Fortschritt gespeichert wird. Faelle ohne id bekommen ihren Listenplatz."""
    try:
        src = open(path).read()
    except FileNotFoundError:
        return [[] for _ in range(NLEVELS)], [-1] * NLEVELS
    levels = [[] for _ in range(NLEVELS)]
    used = [-1] * NLEVELS   # hoechste je vergebene id (auch entfernter Faelle)
    body = src.split('pub static CASES')[1]
    for lvl, block in enumerate(body.split('\n    [\n')[1:NLEVELS + 1]):
        for k, m in enumerate(CASE_RE.finditer(block)):
            L = lambda g: [int(v) for v in g.split(',')]
            n = int(m.group(2))
            cells = L(m.group(3))[:n * n]
            groups = re.findall(r'\[([^\[\]]*)\]', m.group(9))[:n]
            clues = [[(int(a), int(b)) for a, b in re.findall(r'\((\d+),(\d+)\)', g) if int(a)] for g in groups]
            room = [v & 7 for v in cells]
            c = dict(id=int(m.group(1)) if m.group(1) else k, n=n, room=room, obj=[v >> 3 for v in cells],
                     win=L(m.group(4)), rtypes=L(m.group(5))[:max(room) + 1], names=L(m.group(6))[:n],
                     pos=L(m.group(7))[:n], murderer=int(m.group(8)), clues=clues)
            used[lvl] = max(used[lvl], c['id'])
            c = convert_case(c, lvl)
            if c is not None:
                c['score'] = case_score(c, lvl)
                levels[lvl].append(c)
    m = re.search(r'pub const USED_IDS: \[usize; \d\] = \[([\d, ]+)\]', src)
    if m:  # ids entfernter Faelle nie wieder vergeben
        old = [int(v) - 1 for v in m.group(1).split(',')]
        used = [max(u, v) for u, v in zip(used, old + [-1] * NLEVELS)]
    return levels, used


def convert_case(c, lvl):
    """Passt einen vorhandenen Fall an die Regel an, dass das Opfer keine eigenen Hinweise hat
    (nur: es war mit dem Taeter allein im Raum). Grundriss, Loesung und id bleiben gleich.
    Gibt None zurueck, wenn sich der Fall so nicht eindeutig machen laesst."""
    n = c['n']
    victim = n - 1
    if not c['clues'][victim]:
        return c
    b = Board(n, c['room'], c['obj'], c['win'])
    cands = [b.true_clues(c['pos'], p, victim) if p != victim else [] for p in range(n)]
    clues = [list(x) for x in c['clues']]
    clues[victim] = []
    clues = complete_clues(random.Random(SEED + lvl * 7919 + c['id']), b, cands, clues, lvl)
    if clues is None:
        return None
    c = dict(c)
    c['clues'] = clues
    return c


def key_of(c):
    return (tuple(c['room']), tuple(c['obj']), tuple(c['pos']))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "src/cases.rs"
    existing, used = read_existing(out)
    lines = ["// Automatisch erzeugt von tools/gen_cases.py - nicht von Hand aendern",
             "// id = feste Fallnummer fuer den Speicherstand; die Liste ist nach Schwierigkeit sortiert.",
             "use crate::Case;", "",
             "pub const CASES_PER_LEVEL: usize = %d;" % CASES_PER_LEVEL, "",
             "pub const NLEVELS: usize = %d;" % NLEVELS, "",
             "pub static CASES: [[Case; CASES_PER_LEVEL]; NLEVELS] = ["]
    max_id = 0
    with Pool() as pool:
        for lvl in range(NLEVELS):
            old = existing[lvl][:CASES_PER_LEVEL]
            need = CASES_PER_LEVEL - len(old)
            seen = {key_of(c) for c in old}
            new = []
            if need > 0:
                master = random.Random(SEED * 1000 + lvl * 100 + len(old))
                seeds = [(lvl, master.getrandbits(48)) for _ in range(need * 3)]
                for c in pool.imap(work, seeds):
                    if key_of(c) not in seen:
                        seen.add(key_of(c))
                        new.append(c)
                    if len(new) >= (need * 3 // 2 if lvl < 3 else need * 6 // 5):
                        break
                # gleichmaessig ueber die Schwierigkeit auswaehlen
                new.sort(key=lambda c: c['score'])
                step = len(new) / need
                new = [new[int(k * step)] for k in range(need)]
                next_id = used[lvl] + 1
                for k, c in enumerate(new):
                    c['id'] = next_id + k
            sel = sorted(old + new, key=lambda c: (c['score'], c['id']))
            used[lvl] = max([used[lvl]] + [c['id'] for c in sel])
            max_id = max(max_id, max(c['id'] for c in sel))
            print("Stufe %d: %d Faelle (%d neu), Hinweise %.1f im Schnitt" % (
                lvl, len(sel), len(new), sum(sum(len(x) for x in c['clues']) for c in sel) / len(sel)),
                file=sys.stderr)
            lines.append("    [")
            lines += ["        " + rust_case(c) + "," for c in sel]
            lines.append("    ],")
    lines.append("];")
    lines.insert(5, "/// Groesste feste Fallnummer + 1 (Groesse des Speicherstands)")
    lines.insert(6, "pub const MAX_ID: usize = %d;" % (max_id + 1))
    lines.insert(7, "/// je Stufe: hoechste jemals vergebene id + 1 (wird beim Ergaenzen nie wiederverwendet)")
    lines.insert(8, "#[allow(dead_code)]")
    lines.insert(9, "pub const USED_IDS: [usize; %d] = [%s];" % (NLEVELS, ", ".join(str(u + 1) for u in used)))
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
