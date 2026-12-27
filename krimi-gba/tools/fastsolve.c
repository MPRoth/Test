/* Schneller Loeser fuer tools/gen_cases.py (per ctypes geladen).
 * Bildet Board.solve in Python exakt nach: gleiche Suchreihenfolge, gleiche Knotenzahl. */
#include <string.h>

#define MAXN 8
static int N, V, LIMIT, PRUNE, NR;
static const int *CAND, *CLEN, *ROOM, *ALONE, *WITH;
static int OFF[MAXN], ORDER[MAXN], POS[MAXN], CNT[64], UR[MAXN], UC[MAXN];
static long long NODES;
static int COUNT;

static int final_ok(void) {
    int rooms[MAXN];
    for (int p = 0; p < N; p++) rooms[p] = ROOM[POS[p]];
    for (int p = 0; p < N; p++) {
        if (ALONE[p]) {
            int c = 0;
            for (int q = 0; q < N; q++) c += rooms[q] == rooms[p];
            if (c != 1) return 0;
        }
        for (int a = 0; a < N; a++)
            if (WITH[p * N + a] && rooms[a] != rooms[p]) return 0;
    }
    int c = 0;
    for (int q = 0; q < N; q++) c += rooms[q] == rooms[V];
    return c == 2;
}

static int partial_ok(int p) {
    int rm = ROOM[POS[p]];
    if (CNT[rm] > 1)
        for (int q = 0; q < N; q++)
            if (POS[q] >= 0 && ALONE[q] && ROOM[POS[q]] == rm) return 0;
    if (POS[V] >= 0 && CNT[ROOM[POS[V]]] > 2) return 0;
    for (int a = 0; a < N; a++)
        if (WITH[p * N + a] && POS[a] >= 0 && ROOM[POS[a]] != rm) return 0;
    for (int q = 0; q < N; q++)
        if (WITH[q * N + p] && POS[q] >= 0 && ROOM[POS[q]] != rm) return 0;
    return 1;
}

static int rec(int k) {
    NODES++;
    if (k == N) {
        if (final_ok()) COUNT++;
        return COUNT >= LIMIT;
    }
    int p = ORDER[k];
    for (int j = 0; j < CLEN[p]; j++) {
        int i = CAND[OFF[p] + j], r = i / N, c = i % N;
        if (UR[r] || UC[c]) continue;
        POS[p] = i;
        CNT[ROOM[i]]++;
        if (!PRUNE || partial_ok(p)) {
            UR[r] = UC[c] = 1;
            if (rec(k + 1)) return 1;
            UR[r] = UC[c] = 0;
        }
        CNT[ROOM[i]]--;
        POS[p] = -1;
    }
    return 0;
}

/* order: Reihenfolge der Personen (wie in Python berechnet) */
int solve(int n, const int *cand, const int *clen, const int *order, const int *room, int nrooms,
          const int *alone, const int *with, int victim, int limit, int prune, long long *nodes) {
    N = n; V = victim; LIMIT = limit; PRUNE = prune; NR = nrooms;
    CAND = cand; CLEN = clen; ROOM = room; ALONE = alone; WITH = with;
    int o = 0;
    for (int p = 0; p < n; p++) { OFF[p] = o; o += clen[p]; ORDER[p] = order[p]; POS[p] = -1; UR[p] = UC[p] = 0; }
    memset(CNT, 0, sizeof CNT);
    NODES = 0; COUNT = 0;
    rec(0);
    *nodes = NODES;
    return COUNT;
}
