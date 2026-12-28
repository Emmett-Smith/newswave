"""Build period only. The honest price: after the jump is visible, buy at the next price a buyer really paid (sell at the next
price a seller really got), and leave at the next real price on the other side an hour (or a day) later."""
from links import *


@nb.njit(cache=True)
def nxt(s, t, buy, px, j, when, want, upto):
    lo, hi = s[j], s[j + 1]
    while lo < hi:
        m = (lo + hi) // 2
        if t[m] < when: lo = m + 1
        else: hi = m
    while lo < s[j + 1] and t[lo] <= upto:
        if buy[lo] == want: return px[lo], t[lo]
        lo += 1
    return np.nan, 0


def boot(day, v, k=2000):
    r = np.random.default_rng(0); u, z = np.unique(day, return_inverse=True)
    a, n = np.bincount(z, v), np.bincount(z)
    q = r.integers(0, len(u), (k, len(u)))
    return np.quantile(a[q].sum(1) / n[q].sum(1), [.025, .975])


if __name__ == "__main__":
    M, a, S, s = load()
    px = np.where(S["buy"], S["ask"], S["bid"])
    for same, lab in ((0, "other events"), (1, "same event")):
        O = np.load(f"{ROOT}/data/links_{same}.npy")
        mo, i, j, tj, d, c, b, N, x0, x1, x2, x3, ask, bid, age = O.T
        pred = b * d
        for lag in (6, 30, 120):
            for th in (0.01, 0.02):
                for hold in (3600, 86400):
                    T = []
                    for k in np.flatnonzero((np.abs(pred) > th) & np.isfinite(pred)):
                        jj, t0, up = int(j[k]), int(tj[k]) + lag, pred[k] > 0
                        p, tp = nxt(s, S["t"], S["buy"], px, jj, t0, up, t0 + 600)
                        if p != p or not 0.03 < p < 0.97: continue
                        q, tq = nxt(s, S["t"], S["buy"], px, jj, tp + hold, not up, tp + hold + 86400)
                        if q != q: q = px[s[jj + 1] - 1]
                        mid, _ = at(s, S["t"], S["mid"], jj, tp + hold)
                        T.append((mo[k], tp, (q - p) if up else (p - q), (mid - p) if up else (p - mid), jj))
                    T = np.array(T)
                    if not len(T): continue
                    day = T[:, 1] // 86400
                    e = boot(day, T[:, 2]) * 100
                    print(f"{lab:13s} lag {lag:3d}s pred>{th} hold {hold//3600:2d}h | n {len(T):4d} days {len(np.unique(day)):3d} | round trip {100*T[:,2].mean():+.2f}c ({e[0]:+.2f} to {e[1]:+.2f}) median {100*np.median(T[:,2]):+.2f} win {np.mean(T[:,2]>0):.2f} | to middle {100*T[:,3].mean():+.2f}c | by month", " ".join(f"{100*T[T[:,0]==m,2].mean():+.2f}({(T[:,0]==m).sum()})" for m in (1, 2, 3)))
