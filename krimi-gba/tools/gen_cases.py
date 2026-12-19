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
import random
import sys
from multiprocessing import Pool

CASES_PER_LEVEL = 100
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

    def solve(self, clues, limit=2):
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
                used_r[r] = used_c[c] = True
                if rec(k + 1):
                    return True
                used_r[r] = used_c[c] = False
            return False

        rec(0)
        return res[0], res[1]


WEIGHTS = {  # Typ: (leicht, mittel, schwer)
    C_ROOM: (6, 3, 1), C_NOTROOM: (1, 3, 5), C_ON: (5, 3, 2), C_BESIDE: (2, 3, 4),
    C_ALONE: (2, 2, 3), C_WITH: (2, 3, 4), C_FLOOR: (1, 2, 3), C_WINDOW: (4, 3, 3),
    C_NOWINDOW: (1, 2, 3),
}
MAX_CLUES = (2, 2, 2)


def make_case(rng, lvl):
    n = 5 if lvl == 0 else 6
    victim = n - 1
    while True:
        nrooms = rng.choice((4, 5)) if n == 6 else 4
        room = make_layout(rng, n, nrooms)
        obj = [NONE] * (n * n)
        cells = list(range(n * n))
        rng.shuffle(cells)
        nb = rng.randint(n, n + 3)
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
        cands = [b.true_clues(pos, p, victim) for p in range(n)]
        w = lambda cl: WEIGHTS[cl[0]][lvl]
        clues = [[rng.choices(cands[p], weights=[w(c) for c in cands[p]])[0]] for p in range(n)]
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
            continue
        # ueberfluessige Hinweise entfernen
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
        direct = sum(1 for c in clues for t, _ in c if t == C_ROOM)
        if lvl == 2 and direct > 1:
            continue
        if lvl == 1 and direct > 3:
            continue
        nodes = b.solve(clues, limit=99)[1]
        rtypes = rng.sample(range(NROOMTYPES), nrooms)
        names = rng.sample(range(NNAMES), n)
        score = nodes + 25 * sum(len(c) for c in clues) + (200 if lvl and direct == 0 else 0)
        return dict(n=n, room=room, obj=obj, win=win, pos=pos, murderer=murderer,
                    clues=clues, rtypes=rtypes, names=names, score=score)


def work(args):
    lvl, seed = args
    return make_case(random.Random(seed), lvl)


def rust_case(c):
    n = c['n']
    cells = [c['room'][i] | (c['obj'][i] << 3) for i in range(n * n)] + [0] * (36 - n * n)
    clues = []
    for p in range(6):
        cl = list(c['clues'][p]) if p < n else []
        cl += [(C_NONE, 0)] * (3 - len(cl))
        clues.append("[" + ",".join("(%d,%d)" % x for x in cl) + "]")
    pad = lambda v, k: list(v) + [0] * (k - len(v))
    return ("Case{n:%d,cells:%s,win:%s,rooms:%s,names:%s,sol:%s,murderer:%d,clues:[%s]}" % (
        n, pad(cells, 36), c['win'], pad(c['rtypes'], 5), pad(c['names'], 6),
        pad(c['pos'], 6), c['murderer'], ",".join(clues))).replace(" ", "")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "src/cases.rs"
    master = random.Random(SEED)
    lines = ["// Automatisch erzeugt von tools/gen_cases.py - nicht von Hand aendern",
             "use crate::Case;", "",
             "pub const CASES_PER_LEVEL: usize = %d;" % CASES_PER_LEVEL, "",
             "pub static CASES: [[Case; CASES_PER_LEVEL]; 3] = ["]
    with Pool() as pool:
        for lvl in range(3):
            seeds = [(lvl, master.getrandbits(48)) for _ in range(CASES_PER_LEVEL * 2)]
            got, seen = [], set()
            for c in pool.imap(work, seeds):
                key = (tuple(c['room']), tuple(c['obj']), tuple(c['pos']))
                if key not in seen:
                    seen.add(key)
                    got.append(c)
                if len(got) >= CASES_PER_LEVEL * 3 // 2:
                    break
            # gleichmaessig ueber die Schwierigkeit auswaehlen, dann aufsteigend sortieren
            got.sort(key=lambda c: c['score'])
            step = len(got) / CASES_PER_LEVEL
            sel = [got[int(k * step)] for k in range(CASES_PER_LEVEL)]
            print("Stufe %d: %d Faelle, Hinweise %.1f im Schnitt" % (
                lvl, len(sel), sum(sum(len(x) for x in c['clues']) for c in sel) / len(sel)),
                file=sys.stderr)
            lines.append("    [")
            lines += ["        " + rust_case(c) + "," for c in sel]
            lines.append("    ],")
    lines.append("];")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
