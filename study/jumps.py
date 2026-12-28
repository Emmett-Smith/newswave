"""Build period only. Find sudden price jumps, learn which markets move together (from earlier months only), and ask whether
the late ones can be predicted. Prices are the middle of the last buyer-paid and last seller-got price, never a quote."""
from tape import *
import numba as nb, time

T0, BAR = 1785542400, 300


@nb.njit(cache=True)
def mids(i, buy, px, n):
    """running middle price after each row, and the last price a buyer paid / a seller got"""
    A, B = np.full(n, np.nan), np.full(n, np.nan)
    m, a, b = np.empty(len(i), np.float32), np.empty(len(i), np.float32), np.empty(len(i), np.float32)
    for k in range(len(i)):
        j = i[k]
        if buy[k]:
            A[j] = px[k]
            if B[j] > px[k]: B[j] = px[k]  # a stale quote on the other side cannot be crossed
        else:
            B[j] = px[k]
            if A[j] < px[k]: A[j] = px[k]
        a[k], b[k] = A[j], B[j]
        x = (A[j] + B[j]) / 2
        m[k] = x if x == x and A[j] - B[j] <= 0.06 else px[k]
    return m, a, b


@nb.njit(cache=True)
def grid(i, t, mid, n, nb_):
    G = np.full((n, nb_), np.nan, np.float32)
    for k in range(len(i)):
        G[i[k], (t[k] - T0) // BAR] = mid[k]
    for j in range(n):
        for b in range(1, nb_):
            if G[j, b] != G[j, b]: G[j, b] = G[j, b - 1]
    return G


@nb.njit(cache=True)
def find(s, t, mid, usd, buy, W=120, H=0.04, MIN=300.0, QUIET=1800, STRICT=True):
    """rows (sorted by market, time) where the price has just moved H within W seconds on real money"""
    out = []
    n = len(s) - 1
    for j in range(n):
        lo = s[j]; last = -10**9; money = 0.0
        for k in range(s[j], s[j + 1]):
            money += usd[k]
            while t[k] - t[lo] > W: money -= usd[lo]; lo += 1
            if lo == s[j]: continue
            d = mid[k] - mid[lo - 1]
            if abs(d) >= H and money >= MIN and k - lo >= 2 and t[k] - last > QUIET:
                out.append((j, t[k], d, mid[k])); last = t[k]
            elif STRICT and abs(d) >= H: last = max(last, t[k] - QUIET + 300)  # a jump that starts on too little money is skipped for 5 minutes
    return out


def load(parts=BUILD):
    M, a = tape(parts)
    n = len(M)
    a["mid"], a["ask"], a["bid"] = mids(a["i"], a["buy"], a["last"], n)
    o = np.argsort(a["i"], kind="stable")
    S = {k: a[k][o] for k in ("i", "t", "mid", "ask", "bid", "usd", "buy")}
    s = np.searchsorted(S["i"], np.arange(n + 1))
    return M, a, S, s


if __name__ == "__main__":
    t0 = time.time()
    M, a, S, s = load()
    J = find(s, S["t"], S["mid"], S["usd"], S["buy"])
    print(f"{time.time()-t0:.0f} s; {len(J)} jumps in {len(set(j[0] for j in J))} markets")
    import collections
    print(collections.Counter(M[j[0]][-1] for j in J).most_common())
    ev = np.array([M[j[0]][1] for j in J]); tt = np.array([j[1] for j in J]); o = np.argsort(tt); ev, tt = ev[o], tt[o]
    # minutes with the most different events jumping together
    b = tt // 300; best = []
    for x in np.unique(b): best.append((len(set(ev[b == x])), int(x)))
    for c_, x in sorted(best, reverse=True)[:14]:
        names = [M[J[o[q]][0]][2][:38] for q in np.flatnonzero(b == x)]
        print(np.datetime64(x * 300, "s"), c_, "events:", list(dict.fromkeys(names))[:6])
