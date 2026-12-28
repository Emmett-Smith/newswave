"""After scoring, for the page only: the map of which markets move together over all the weeks, and where each one floats."""
from final import *


@nb.njit(cache=True)
def relax(X, A, B, Wt, home, rad, steps=700):
    n = len(X)
    for it in range(steps):
        h = 0.12 * (1 - it / steps) + 0.004
        F = (home - X) * 0.02
        for a in range(n):
            for b in range(a + 1, n):
                dx, dy = X[a, 0] - X[b, 0], X[a, 1] - X[b, 1]
                r2 = dx * dx + dy * dy + 1e-4
                need = rad[a] + rad[b]
                if r2 > 9: continue
                f = 0.035 / r2 + (6.0 * (need / np.sqrt(r2) - 1) if r2 < need * need else 0.0)
                F[a, 0] += f * dx; F[a, 1] += f * dy; F[b, 0] -= f * dx; F[b, 1] -= f * dy
        for e in range(len(A)):
            a, b = A[e], B[e]
            for c in range(2):
                f = (X[b, c] - X[a, c]) * Wt[e]
                F[a, c] += f; F[b, c] -= f
        for a in range(n):
            m = np.sqrt(F[a, 0] ** 2 + F[a, 1] ** 2)
            k = min(1.0, 0.8 / m) if m > 0 else 0.0
            X[a] += h * F[a] * k * 3
    return X


def build(cap=1100):
    M, a, S, s = load(BUILD + ["2026-11b", "2026-12"])
    n = len(M)
    G = grid(a["i"], a["t"], a["mid"], n, int((1798070400 - T0) // BAR) + 1)
    R = np.zeros_like(G); R[:, 1:] = np.nan_to_num(G[:, 1:] - G[:, :-1]); R[np.abs(R) < 0.004] = 0; R = np.clip(R, -.25, .25)
    J = find(s, S["t"], S["mid"], S["usd"], S["buy"])
    for b in odd_minutes(M, J):  # an exchange problem is not a link
        q = b - T0 // 300
        if 0 <= q < R.shape[1]: R[:, q] = 0
    V = (R.astype(np.float64) ** 2).sum(1).astype(np.float32)
    W = R.copy(); W[:, 1:] += R[:, :-1]; W[:, :-1] += R[:, 1:]
    src = np.flatnonzero(np.diff(s) >= 250).astype(np.int32)
    B, C, N = slopes(R, W, V, src)
    C = np.where(N >= 3, C, 0)[:, src]; B = B[:, src]
    np.fill_diagonal(C, 0)
    C2 = np.where(np.minimum(np.abs(C), np.abs(C.T)) >= 0.08, (C + C.T) / 2, 0)
    money = np.bincount(a["i"], a["usd"], n)[src]
    want = (np.abs(C2).max(1) > 0) * (np.abs(C2).sum(1) + 0.15 * np.log10(money + 1))
    order, left, keep = np.argsort(-want), {}, []
    for k in order:  # hundreds of near-identical Bitcoin price levels would fill the map, so crypto gets a share
        q = M[src[k]][-1]; left[q] = left.get(q, 0) + 1
        if want[k] > 0 and len(keep) < cap and left[q] <= (180 if q == "Crypto" else 400): keep.append(k)
    keep = np.sort(np.array(keep))
    return M, a, S, s, src[keep], C2[np.ix_(keep, keep)], B[np.ix_(keep, keep)], money[keep]


if __name__ == "__main__":
    t0 = time.time()
    M, a, S, s, ids, C, B, money = build()
    tops = [t for t, _ in __import__("groups").TOPIC] + ["Other"]
    tp = np.array([tops.index(M[i][-1]) for i in ids])
    print(len(ids), "markets", int((C != 0).sum() / 2), "links", {t: int((tp == k).sum()) for k, t in enumerate(tops)}, f"{time.time()-t0:.0f} s")
    rng = np.random.default_rng(3)
    ang = {k: 2 * np.pi * q / 9 for q, k in enumerate([0, 4, 5, 7, 6, 8, 3, 1, 2])}
    home = np.array([[7 * np.cos(ang[k]), 7 * np.sin(ang[k])] for k in tp])
    rad = 0.13 + 0.12 * np.clip((np.log10(money + 1) - 4) / 4, 0, 1)
    A, Bb = np.nonzero(np.triu(C)); w = 0.25 + 1.6 * np.abs(C[A, Bb])
    X = relax(home + rng.normal(0, 2.2, home.shape), A.astype(np.int64), Bb.astype(np.int64), w, home, rad)
    print("spread", np.abs(X).max(0), f"{time.time()-t0:.0f} s")
    np.savez(f"{ROOT}/data/map.npz", ids=ids, C=C, B=B, money=money, X=X, tp=tp, rad=rad)
