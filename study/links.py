"""Build period only. Links are learned on earlier months; each later jump is scored: do linked markets in OTHER events still
have to move, `lag` seconds after the jump is visible, and does it cover the cost of trading?"""
from jumps import *


@nb.njit(cache=True, parallel=True)
def slopes(R, W, V, src):
    """beta[k, j]: how much market j moves per unit move of src[k]; the correlation; and on how many days they moved together.
    The day with the biggest shared move is thrown out of both, so one coincidence cannot make a link."""
    K, n = len(src), R.shape[0]
    B, C, N = np.zeros((K, n), np.float32), np.zeros((K, n), np.float32), np.zeros((K, n), np.int16)
    for k in nb.prange(K):
        i = src[k]
        w = np.flatnonzero(R[i] != 0)
        for j in range(n):
            if V[j] == 0: continue
            x = 0.0; top = 0.0; day = -1; dx = 0.0; days = 0
            for q in w:
                if W[j, q] == 0: continue
                d = q // 288
                if d != day:
                    if day >= 0:
                        x += dx
                        if abs(dx) > abs(top): top = dx
                    day = d; dx = 0.0; days += 1
                dx += R[i, q] * W[j, q]
            if day >= 0:
                x += dx
                if abs(dx) > abs(top): top = dx
            x -= top
            B[k, j] = x / (V[i] + 0.01); C[k, j] = x / np.sqrt((V[i] + 1e-3) * (V[j] + 1e-3)); N[k, j] = days
    return B, C, N


@nb.njit(cache=True)
def at(s, t, x, j, when):
    """value of x in market j at the last row at or before `when` (nan if none), and its row"""
    lo, hi = s[j], s[j + 1]
    while lo < hi:
        m = (lo + hi) // 2
        if t[m] <= when: lo = m + 1
        else: hi = m
    return (x[lo - 1], lo - 1) if lo > s[j] else (np.nan, -1)


def month(t): return 0 if t < 1788220800 else 1 if t < 1790812800 else 2 if t < 1793491200 else 3


def study(lag=6, same=False):
    M, a, S, s = load()
    n = len(M); t, mid = S["t"], S["mid"]
    J = find(s, t, mid, S["usd"], S["buy"])
    G = grid(a["i"], a["t"], a["mid"], n, int((1794121200 - T0) // BAR))
    R = np.zeros_like(G); R[:, 1:] = np.nan_to_num(G[:, 1:] - G[:, :-1]); R[np.abs(R) < 0.004] = 0
    R = np.clip(R, -.25, .25)
    ev = np.array([m[1] for m in M])
    edge = [0] + [(x - T0) // BAR for x in (1788220800, 1790812800, 1793491200)]
    out = []
    for mo in (1, 2, 3):
        Q = R[:, : edge[mo]]
        V = (Q.astype(np.float64) ** 2).sum(1).astype(np.float32)
        js = [x for x in J if month(x[1]) == mo]
        src = np.array(sorted(set(x[0] for x in js)), np.int32); pos = {int(v): k for k, v in enumerate(src)}
        # a thin market may only trade minutes later, so its move is counted one bar either side as well
        W = Q.copy(); W[:, 1:] += Q[:, :-1]; W[:, :-1] += Q[:, 1:]
        B, C, N = slopes(Q, W, V, src)
        for i, t0, d, p in js:
            k = pos[i]
            c = np.where((ev == ev[i]) != same, 0, C[k]) * (N[k] >= 3); c[i] = 0
            for j in np.argsort(-np.abs(c))[:12]:
                if abs(c[j]) < 0.04: break
                (x0, _), (x1, r1) = at(s, t, mid, j, t0 - 121), at(s, t, mid, j, t0 + lag)
                if x0 != x0 or t0 - t[r1] > 86400 or not 0.03 < x1 < 0.97: continue
                (x2, _), (x3, _) = at(s, t, mid, j, t0 + 600), at(s, t, mid, j, t0 + 3600)
                (ask, _), (bid, _) = at(s, t, S["ask"], j, t0 + lag), at(s, t, S["bid"], j, t0 + lag)
                out.append((mo, i, j, t0, d, c[j], B[k, j], N[k, j], x0, x1, x2, x3, ask, bid, t0 - t[r1]))
    return M, np.array(out, float)


def report(M, O, lab0):
    mo, i, j, tj, d, c, b, N, x0, x1, x2, x3, ask, bid, age = O.T
    pred = b * d; y10, y60 = x2 - x1, x3 - x1
    print(f"== {lab0}: {len(O)} pairs, {len(np.unique(tj))} jumps, {len(np.unique(j))} followers")
    G = [("all", np.ones(len(O), bool))] + [(f"month {k}", mo == k) for k in (1, 2, 3)] + [(f"corr>{q}", np.abs(c) > q) for q in (.1, .2, .35)] + [(f"pred>{q}", np.abs(pred) > q) for q in (.02, .04)] + [("traded <10 min ago", age < 600)]
    for name, m in G:
        g = m & (np.abs(pred) >= 0.005)
        r = []
        for y in (y10, y60):
            mv = g & (np.abs(y) > 1e-4)
            r.append(f"slope {(pred[g]*y[g]).sum()/(pred[g]**2).sum():+.3f} moved {mv.sum()/max(1,g.sum()):.2f} right {np.mean(np.sign(pred[mv])==np.sign(y[mv])):.3f}")
        # trade: pay the last price a buyer paid (or sell at the last seller's), value it at the middle an hour later
        q = g & np.isfinite(ask) & np.isfinite(bid) & (age < 3600) & (np.abs(pred) > 0.02)
        pnl = np.where(pred > 0, x3 - ask, bid - x3)[q]
        print(f"{name:20s} n {g.sum():5d} | already {(pred[g]*(x1-x0)[g]).sum()/(pred[g]**2).sum():+.2f} of it | 10 min {r[0]} | 1 h {r[1]} | trade n {q.sum()} mean {100*pnl.mean() if q.any() else 0:+.2f}c")
    seen = set()
    for k in np.argsort(-np.abs(c)):
        key = (M[int(i[k])][2], M[int(j[k])][2])
        if key in seen: continue
        seen.add(key); print(f"  {c[k]:+.2f} {int(N[k])}d | {M[int(i[k])][3][:66]}  ->  {M[int(j[k])][3][:66]}")
        if len(seen) > 21: break


if __name__ == "__main__":
    for same, lab in ((False, "other events"), (True, "same event")):
        M, O = study(same=same); np.save(f"{ROOT}/data/links_{int(same)}.npy", O); report(M, O, lab)
