"""A made-up market with known answers: 15 pairs where the second market repeats the first one's jumps 40 seconds later,
two of them upside down, and 30 markets that wander alone. No download needed. usage: python tests/test_links.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "study"))
from fills import *

r = np.random.default_rng(4); n, days, LATE = 60, 20, 40
rows = []
def trade(i, t, p, usd): rows.append((i, int(t), True, p + .005, usd)); rows.append((i, int(t), False, p - .005, usd))
base = r.uniform(.35, .65, n); p = base.copy()
flip = {31, 37}
for d in range(days):
    p = base.copy()
    for k in range(20): 
        for i in range(n): trade(i, T0 + d * 86400 + k * 2000 + r.integers(0, 900), p[i], 50)
    for i in list(range(15)) + list(range(30, 60)):  # one jump a day; markets 15 to 29 follow 0 to 14
        t = T0 + d * 86400 + 42100 + int(r.integers(0, 43000)) ; s = r.choice([-1, 1]) * .12
        trade(i, t - 20, p[i], 50); trade(i, t - 10, p[i], 50)
        trade(i, t, p[i] + s, 400); trade(i, t + 2, p[i] + s, 400)
        if i < 15: trade(i + 15, t + LATE, p[i + 15] + s * (-1 if i in (1, 7) else 1), 100)
rows.sort()
i, t, buy, px, usd = (np.array(x) for x in zip(*rows)); i = i.astype(np.int32); t = t.astype(np.int32); px = px.astype(np.float32); usd = usd.astype(np.float32)
o = np.lexsort((buy, i, t)); mid = np.empty(len(i), np.float32); m, a, b = mids(i[o], buy[o], px[o], n); mid[o] = m
s = np.searchsorted(i, np.arange(n + 1)); q = np.lexsort((buy, t, i))
i, t, buy, px, usd, mid = i[q], t[q], buy[q], px[q], usd[q], mid[q]

def links(mid):
    G = grid(i, t, mid, n, days * 288); R = np.zeros_like(G); R[:, 1:] = np.nan_to_num(G[:, 1:] - G[:, :-1]); R[np.abs(R) < .004] = 0
    def fit(b):
        Q = R[:, :b]; V = (Q.astype(float) ** 2).sum(1).astype(np.float32); W = Q.copy(); W[:, 1:] += Q[:, :-1]; W[:, :-1] += Q[:, 1:]
        B, C, N = slopes(Q, W, V, np.arange(n, dtype=np.int32)); C = np.where(N >= 3, C, 0); np.fill_diagonal(C, 0); return C
    return fit
C = links(mid)(days * 288)
best = np.argmax(np.abs(C), 1)
assert all(best[k] == k + 15 for k in range(15)), best[:15]
assert all((C[k, k + 15] < 0) == (k in (1, 7)) for k in range(15))
alone = np.abs(C[30:]).max(); tied = min(abs(C[k, k + 15]) for k in range(15))
print(f"15 of 15 pairs found, weakest {tied:.2f}; strongest false link {alone:.2f}"); assert tied > 2 * alone
# links made at day 10 must not change when everything later is scrambled
late = t >= T0 + 10 * 86400; mid2 = mid.copy(); mid2[late] = r.permutation(mid2[late])
assert np.array_equal(links(mid)(10 * 288), links(mid2)(10 * 288)); print("links at day 10 ignore everything after it")
J = find(s, t, mid, usd, buy); assert len({(j[0], j[1] // 86400) for j in J if j[0] < 15}) == 15 * days; print(len(J), "jumps found, none of the leaders' missed")
k = next(j for j in J if j[0] == 0); up = (k[2] > 0)
f, tf = nxt(s, t, buy, px, 15, k[1] + 6, bool(up), k[1] + 606); assert tf - k[1] in (LATE, LATE - 2); print("a trade 6 seconds after a jump waits for the next real price,", tf - k[1], "s later")
