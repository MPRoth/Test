#!/usr/bin/env python3
"""Erzeugt Kriminalfaelle fuer KRIMI-RASTER und schreibt src/cases0.c .. cases2.c
(eine Datei und ROM-Bank pro Schwierigkeitsstufe).

Regeln:
  * n x n Raster, durch Waende in Raeume geteilt.
  * Gegenstaende: Stuhl, Bett, Teppich (betretbar), Pflanze, Tisch, Regal,
    Fernseher (nicht betretbar).
  * n Personen (n-1 Verdaechtige + Opfer), genau eine pro Zeile und Spalte.
  * Der Taeter ist der einzige Verdaechtige, der mit dem Opfer allein in
    einem Raum war (der Raum des Opfers enthaelt genau 2 Personen).
Jeder Fall hat genau eine Loesung.

Datenformat pro Fall (CASE_SIZE Bytes):
  [0]       n
  [1..36]   Zellen (zeilenweise, n*n genutzt): Raum (Bits 0-2) | Objekt << 3
  [37..42]  Loesung: Zellindex je Person (Person n-1 = Opfer)
  [43]      Taeter (Personenindex)
  [44..67]  Hinweise: je Person 2 x (Typ, Parameter)
"""
import random
import sys

CASES_PER_LEVEL = 150
SEED = 4711
CASE_SIZE = 68

# Objekte
NONE, CHAIR, BED, CARPET, PLANT, TABLE, SHELF, TV = range(8)
OCCUPIABLE = {NONE, CHAIR, BED, CARPET}
BLOCKED = [PLANT, TABLE, SHELF, TV]

# Hinweistypen
C_NONE, C_ROOM, C_NOTROOM, C_ON, C_BESIDE, C_ROW, C_COL, C_ALONE, C_WITH, C_FLOOR = range(10)


def make_layout(rng, n, nrooms):
    while True:
        room = [-1] * (n * n)
        seeds = rng.sample(range(n * n), nrooms)
        for k, s in enumerate(seeds):
            room[s] = k
        frontier = True
        while -1 in room:
            cand = []
            for i in range(n * n):
                if room[i] != -1:
                    continue
                r, c = divmod(i, n)
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < n and 0 <= cc < n and room[rr * n + cc] != -1:
                        cand.append((i, room[rr * n + cc]))
            i, k = rng.choice(cand)
            room[i] = k
        sizes = [room.count(k) for k in range(nrooms)]
        if min(sizes) >= 3:
            return room


def neighbors(n, i):
    r, c = divmod(i, n)
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rr, cc = r + dr, c + dc
        if 0 <= rr < n and 0 <= cc < n:
            yield rr * n + cc


def beside_objs(n, room, obj, i):
    return {obj[j] for j in neighbors(n, i) if room[j] == room[i] and obj[j] != NONE}


def true_clues(n, room, obj, pos, p):
    """Alle wahren Hinweise fuer Person p."""
    i = pos[p]
    r, c = divmod(i, n)
    rm = room[i]
    out = [(C_ROOM, rm), (C_ROW, r), (C_COL, c)]
    nrooms = max(room) + 1
    for k in range(nrooms):
        if k != rm:
            out.append((C_NOTROOM, k))
    if obj[i] in (CHAIR, BED, CARPET):
        out.append((C_ON, obj[i]))
    if obj[i] == NONE:
        out.append((C_FLOOR, 0))
    for o in beside_objs(n, room, obj, i):
        out.append((C_BESIDE, o))
    same = [q for q in range(n) if q != p and room[pos[q]] == rm]
    if not same:
        out.append((C_ALONE, 0))
    for q in same:
        out.append((C_WITH, q))
    return out


def unary_ok(n, room, obj, i, clue):
    t, a = clue
    if t == C_ROOM:
        return room[i] == a
    if t == C_NOTROOM:
        return room[i] != a
    if t == C_ON:
        return obj[i] == a
    if t == C_FLOOR:
        return obj[i] == NONE
    if t == C_BESIDE:
        return a in beside_objs(n, room, obj, i)
    if t == C_ROW:
        return i // n == a
    if t == C_COL:
        return i % n == a
    return True


def count_solutions(n, room, obj, clues, limit=2):
    victim = n - 1
    cand = []
    for p in range(n):
        cs = [i for i in range(n * n) if obj[i] in OCCUPIABLE
              and all(unary_ok(n, room, obj, i, cl) for cl in clues[p])]
        if not cs:
            return 0
        cand.append(cs)
    order = sorted(range(n), key=lambda p: len(cand[p]))
    pos = [None] * n
    used_r = set()
    used_c = set()
    count = 0

    def final_ok():
        rooms = [room[pos[p]] for p in range(n)]
        for p in range(n):
            for t, a in clues[p]:
                if t == C_ALONE and rooms.count(rooms[p]) != 1:
                    return False
                if t == C_WITH and rooms[a] != rooms[p]:
                    return False
        return rooms.count(rooms[victim]) == 2

    def rec(k):
        nonlocal count
        if k == n:
            if final_ok():
                count += 1
            return count >= limit
        p = order[k]
        for i in cand[p]:
            r, c = divmod(i, n)
            if r in used_r or c in used_c:
                continue
            pos[p] = i
            used_r.add(r)
            used_c.add(c)
            if rec(k + 1):
                return True
            used_r.discard(r)
            used_c.discard(c)
        pos[p] = None
        return False

    rec(0)
    return count


WEIGHTS = {
    # Typ: (leicht, mittel, schwer)
    C_ROOM: (5, 3, 1),
    C_NOTROOM: (1, 2, 4),
    C_ON: (4, 3, 2),
    C_BESIDE: (2, 3, 4),
    C_ROW: (3, 2, 1),
    C_COL: (3, 2, 1),
    C_ALONE: (2, 2, 3),
    C_WITH: (2, 3, 4),
    C_FLOOR: (1, 2, 3),
}


def pick(rng, clues, lvl):
    w = [WEIGHTS[t][lvl] for t, _ in clues]
    return rng.choices(clues, weights=w)[0]


def make_case(rng, lvl):
    n = 5 if lvl == 0 else 6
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
        # Loesung
        perm = list(range(n))
        rng.shuffle(perm)
        pos = [r * n + perm[r] for r in range(n)]
        if any(obj[i] not in OCCUPIABLE for i in pos):
            continue
        rng.shuffle(pos)
        victim = n - 1
        vr = room[pos[victim]]
        with_v = [p for p in range(n - 1) if room[pos[p]] == vr]
        if len(with_v) != 1:
            continue
        murderer = with_v[0]
        # Hinweise
        cands = [true_clues(n, room, obj, pos, p) for p in range(n)]
        clues = [[pick(rng, cands[p], lvl)] for p in range(n)]
        ok = False
        for _ in range(n):
            cnt = count_solutions(n, room, obj, clues)
            if cnt == 1:
                ok = True
                break
            best = None
            for p in range(n):
                if len(clues[p]) >= 2:
                    continue
                for cl in rng.sample(cands[p], min(6, len(cands[p]))):
                    if cl in clues[p]:
                        continue
                    trial = [list(x) for x in clues]
                    trial[p].append(cl)
                    c2 = count_solutions(n, room, obj, trial, limit=50)
                    score = c2 * 10 + (10 - WEIGHTS[cl[0]][lvl]) + rng.random()
                    if best is None or score < best[0]:
                        best = (score, trial)
            if best is None:
                break
            clues = best[1]
        if not ok:
            continue
        # unnoetige Zweithinweise entfernen
        for p in range(n):
            if len(clues[p]) == 2:
                for k in (0, 1):
                    trial = [list(x) for x in clues]
                    del trial[p][k]
                    if count_solutions(n, room, obj, trial) == 1:
                        clues = trial
                        break
        two = sum(len(c) == 2 for c in clues)
        if lvl == 2 and sum(1 for c in clues for t, _ in c if t in (C_ROOM, C_ROW, C_COL)) > 2:
            continue
        return n, room, obj, pos, murderer, clues


def encode(case):
    n, room, obj, pos, murderer, clues = case
    data = [n]
    cells = [room[i] | (obj[i] << 3) for i in range(n * n)]
    data += cells + [0] * (36 - len(cells))
    data += pos + [0] * (6 - n)
    data.append(murderer)
    for p in range(6):
        cl = clues[p] if p < n else []
        cl = list(cl) + [(C_NONE, 0)] * (2 - len(cl))
        for t, a in cl:
            data += [t, a]
    assert len(data) == CASE_SIZE
    return data


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "src"
    rng = random.Random(SEED)
    for lvl, name in enumerate(("leicht", "mittel", "schwer")):
        seen = set()
        rows = []
        while len(rows) < CASES_PER_LEVEL:
            case = make_case(rng, lvl)
            data = encode(case)
            key = tuple(data)
            if key in seen:
                continue
            seen.add(key)
            rows.append("  { " + ",".join(str(v) for v in data) + " },")
            print("%s %3d: %d Hinweise" % (name, len(rows), sum(len(c) for c in case[5])),
                  file=sys.stderr)
        lines = ["/* Automatisch erzeugt von tools/gen_cases.py - nicht von Hand aendern */",
                 "/* Stufe: %s */" % name,
                 "#pragma bank 255",
                 "#include <gbdk/platform.h>",
                 '#include "cases.h"', "",
                 "BANKREF(case_lvl%d)" % lvl,
                 "const uint8_t case_lvl%d[CASES_PER_LEVEL][CASE_SIZE] = {" % lvl]
        lines += rows + ["};"]
        with open("%s/cases%d.c" % (outdir, lvl), "w") as f:
            f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
