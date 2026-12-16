#!/usr/bin/env python3
"""Erzeugt eindeutig loesbare Sudoku-Raetsel in drei Schwierigkeitsstufen
und schreibt sie als C-Datei (src/puzzles.c).

Jede Zelle wird als ein Byte gespeichert:
  Bits 0-3: Loesungsziffer (1-9)
  Bit 4   : 1 = vorgegebene Zahl, 0 = vom Spieler zu fuellen

Auf dem Game Boy wird jedes Raetsel zusaetzlich zufaellig transformiert
(Ziffern permutieren, Zeilen/Spalten innerhalb von Baendern tauschen,
Baender tauschen, transponieren), wodurch aus jedem gespeicherten
Raetsel Milliarden verschiedene Varianten entstehen.
"""
import random
import sys

PER_LEVEL = 40
SEED = 20261216

ROWS = [[r * 9 + c for c in range(9)] for r in range(9)]
COLS = [[r * 9 + c for r in range(9)] for c in range(9)]
BOXES = [[(br * 3 + r) * 9 + bc * 3 + c for r in range(3) for c in range(3)]
         for br in range(3) for bc in range(3)]
UNITS = ROWS + COLS + BOXES
PEERS = []
for i in range(81):
    s = set()
    for u in UNITS:
        if i in u:
            s.update(u)
    s.discard(i)
    PEERS.append(sorted(s))
ALL = 0x3FE  # Bits 1..9


def popcount(x):
    return bin(x).count("1")


def count_solutions(grid, limit=2):
    """Bitmasken-Backtracking. Gibt die Anzahl Loesungen (max. limit) zurueck."""
    g = list(grid)
    row = [0] * 9
    col = [0] * 9
    box = [0] * 9
    empty = []
    for i, v in enumerate(g):
        r, c = divmod(i, 9)
        b = (r // 3) * 3 + c // 3
        if v:
            bit = 1 << v
            if (row[r] | col[c] | box[b]) & bit:
                return 0
            row[r] |= bit
            col[c] |= bit
            box[b] |= bit
        else:
            empty.append((i, r, c, b))
    count = 0

    def rec(rem):
        nonlocal count
        if not rem:
            count += 1
            return count >= limit
        best = None
        bestn = 10
        for k, (i, r, c, b) in enumerate(rem):
            m = ALL & ~(row[r] | col[c] | box[b])
            n = popcount(m)
            if n < bestn:
                bestn, best, bm = n, k, m
                if n <= 1:
                    break
        if bestn == 0:
            return False
        i, r, c, b = rem[best]
        rest = rem[:best] + rem[best + 1:]
        m = bm
        while m:
            bit = m & -m
            m ^= bit
            row[r] |= bit
            col[c] |= bit
            box[b] |= bit
            if rec(rest):
                return True
            row[r] ^= bit
            col[c] ^= bit
            box[b] ^= bit
        return False

    rec(empty)
    return count


def random_full_grid(rng):
    g = [0] * 81

    def rec(i):
        if i == 81:
            return True
        r, c = divmod(i, 9)
        digits = list(range(1, 10))
        rng.shuffle(digits)
        for d in digits:
            if all(g[p] != d for p in PEERS[i]):
                g[i] = d
                if rec(i + 1):
                    return True
        g[i] = 0
        return False

    rec(0)
    return g


# ---------------------------------------------------------------- Bewertung
def logic_solve(grid):
    """Loest mit menschlichen Techniken. Gibt (geloest, hoechste Stufe) zurueck.
    Stufen: 1 = Naked Single, 2 = Hidden Single, 3 = Locked Candidates,
            4 = Naked/Hidden Pairs/Triples."""
    g = list(grid)
    cand = [0] * 81
    for i in range(81):
        if g[i]:
            cand[i] = 0
        else:
            m = ALL
            for p in PEERS[i]:
                if g[p]:
                    m &= ~(1 << g[p])
            cand[i] = m
    level = 0

    def place(i, d):
        g[i] = d
        cand[i] = 0
        bit = 1 << d
        for p in PEERS[i]:
            cand[p] &= ~bit

    while True:
        if all(g):
            return True, level
        progress = False
        # Naked single
        for i in range(81):
            if not g[i] and popcount(cand[i]) == 1:
                place(i, cand[i].bit_length() - 1)
                level = max(level, 1)
                progress = True
        if progress:
            continue
        # Hidden single
        for u in UNITS:
            for d in range(1, 10):
                bit = 1 << d
                spots = [i for i in u if cand[i] & bit]
                if len(spots) == 1 and not g[spots[0]]:
                    place(spots[0], d)
                    level = max(level, 2)
                    progress = True
                    break
            if progress:
                break
        if progress:
            continue
        # Locked candidates (Pointing / Claiming)
        for bx in BOXES:
            for line in ROWS + COLS:
                inter = set(bx) & set(line)
                if not inter:
                    continue
                for d in range(1, 10):
                    bit = 1 << d
                    in_box = [i for i in bx if cand[i] & bit]
                    in_line = [i for i in line if cand[i] & bit]
                    if in_box and all(i in inter for i in in_box):
                        for i in line:
                            if i not in inter and cand[i] & bit:
                                cand[i] &= ~bit
                                progress = True
                    if in_line and all(i in inter for i in in_line):
                        for i in bx:
                            if i not in inter and cand[i] & bit:
                                cand[i] &= ~bit
                                progress = True
        if progress:
            level = max(level, 3)
            continue
        # Naked subsets (Paare/Tripel)
        from itertools import combinations
        for u in UNITS:
            cells = [i for i in u if not g[i]]
            for n in (2, 3):
                for combo in combinations(cells, n):
                    m = 0
                    for i in combo:
                        m |= cand[i]
                    if popcount(m) == n:
                        for i in cells:
                            if i not in combo and cand[i] & m:
                                cand[i] &= ~m
                                progress = True
            if progress:
                break
        if progress:
            level = max(level, 4)
            continue
        # Hidden subsets
        for u in UNITS:
            for n in (2, 3):
                for ds in combinations(range(1, 10), n):
                    m = sum(1 << d for d in ds)
                    spots = [i for i in u if cand[i] & m]
                    if len(spots) == n and all(
                            any(cand[i] & (1 << d) for i in spots) for d in ds):
                        for i in spots:
                            if cand[i] & ~m:
                                cand[i] &= m
                                progress = True
            if progress:
                break
        if progress:
            level = max(level, 4)
            continue
        return False, level


def make_puzzle(rng, min_clues, max_clues, want_levels):
    while True:
        sol = random_full_grid(rng)
        puz = list(sol)
        order = list(range(81))
        rng.shuffle(order)
        clues = 81
        for i in order:
            if clues <= min_clues:
                break
            # symmetrisch entfernen (Punktsymmetrie) fuer schoenere Raetsel
            j = 80 - i
            if not puz[i]:
                continue
            saved = (puz[i], puz[j])
            puz[i] = 0
            puz[j] = 0
            removed = 1 if i == j else 2
            if count_solutions(puz) == 1:
                clues -= removed
            else:
                puz[i], puz[j] = saved
        if clues > max_clues:
            continue
        ok, lvl = logic_solve(puz)
        if ok and lvl in want_levels:
            return sol, puz, clues


LEVELS = [
    # Name,    min, max clues, erlaubte Technikstufen
    ("leicht", 38, 42, (1, 2)),
    ("mittel", 30, 33, (2,)),
    ("schwer", 22, 28, (3, 4)),
]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "src/puzzles.c"
    rng = random.Random(SEED)
    lines = ["/* Automatisch erzeugt von tools/gen_puzzles.py - nicht von Hand aendern */",
             '#include "puzzles.h"', "",
             "const uint8_t puzzle_data[3][PUZZLES_PER_LEVEL][81] = {"]
    for name, lo, hi, lv in LEVELS:
        lines.append("  { /* %s */" % name)
        for n in range(PER_LEVEL):
            sol, puz, clues = make_puzzle(rng, lo, hi, lv)
            data = [s | (0x10 if p else 0) for s, p in zip(sol, puz)]
            lines.append("    { " + ",".join("0x%02X" % v for v in data) + " },")
            print("%s %2d: %d Vorgaben" % (name, n + 1, clues), file=sys.stderr)
        lines.append("  },")
    lines.append("};")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
