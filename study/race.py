"""Second round. The same links and the same jumps, but prices are now real standing offers, to the millisecond:
how fast do tied markets follow, and can you buy the followers' old offers before they change?
usage: race.py look   (December 21 to 23, days the first round had already opened)
       race.py score a|b  (new days, each once, after LOCKED2 exists)"""
import glob
from final import *

LAG = [-60, -10, -1, 0, .1, .25, .5, 1, 2, 5, 10, 30, 60, 120, 300, 600, 3600]
LATE = [.1, .5, 2, 6, 30, 120]  # seconds between the jump and my order
FEE = {"Fed and economy": .01, "War and world": 0, "Elections": .05, "Washington": .01, "Crypto": .01, "Companies and AI": .05, "Sports seasons": .05, "Culture": .01, "Other": .05}
LEARN = 1797750000  # links from everything before December 20, as the first round's two-week schedule had it
PARTS = dict(a=("2026-12-24T00", "2026-12-26T14"), b=("2026-12-28T00", "2027-01-02T23"))  # b was not yet published when this was locked


def books(a, z):
    c = duckdb.connect()
    H = sorted(f[:-15] for f in glob.glob(f"{ROOT}/data/books/*.quotes.parquet"))
    H = [h for h in H if a <= os.path.basename(h) <= z]
    q = lambda k, what, o: {x: np.asarray(v) for x, v in c.execute(f"SELECT {what} FROM read_parquet(?) ORDER BY {o}", [[f"{h}.{k}.parquet" for h in H]]).fetchnumpy().items()}
    return H, q("quotes", "i, t, bid, ask", "i, t"), q("trades", "i, t, p AS p, usd, buy", "i, t")


@nb.njit(cache=True)
def quote(s, t, x, j, when):
    lo, hi = s[j], s[j + 1]
    while lo < hi:
        m = (lo + hi) // 2
        if t[m] <= when: lo = m + 1
        else: hi = m
    return x[lo - 1] if lo > s[j] else np.nan


@nb.njit(cache=True)
def half(s, t, bid, ask, j, t0, t1):
    """when the middle price first got halfway from where it stood at t0 to where it stood at t1"""
    a, b = quote(s, t, bid, j, t0) + quote(s, t, ask, j, t0), quote(s, t, bid, j, t1) + quote(s, t, ask, j, t1)
    d = b - a
    if not abs(d) >= 0.02: return np.nan  # moved a cent or more (these are sums of two prices)
    k = s[j] + np.searchsorted(t[s[j]:s[j + 1]], t0, side="right")
    while k < s[j + 1] and t[k] <= t1:
        if (bid[k] + ask[k] - a) / d >= 0.5: return float(t[k])
        k += 1
    return np.nan


@nb.njit(cache=True)
def shifts(s, t, bid, ask, stay, H=0.04, W=120000, QUIET=1800000, WIDE=0.06):
    """jumps in the offers themselves: the middle price is 4 cents from where it stood two minutes ago, and has been for `stay` ms"""
    out = []
    for j in range(len(s) - 1):
        last = -10**15; since = -1; lo = s[j]; sign = 0
        for k in range(s[j], s[j + 1]):
            end = t[k + 1] if k + 1 < s[j + 1] else t[k]
            if ask[k] - bid[k] > WIDE or t[k] - t[s[j]] < W: since = -1; continue
            while t[lo + 1] <= t[k] - W: lo += 1
            if ask[lo] - bid[lo] > WIDE: since = -1; continue
            d = (bid[k] + ask[k] - bid[lo] - ask[lo]) / 2
            if abs(d) < H - 1e-6: since = -1; continue
            g = 1 if d > 0 else -1
            if since < 0 or g != sign: since = t[k]; sign = g
            if end - since >= stay and since + stay - last > QUIET:
                when = max(since + stay, t[k]); out.append((j, when, d, (bid[k] + ask[k]) / 2)); last = when
    return out


def race(a, z, seed=0, stay=3000):
    # with stay=None a jump is found in trades, as in the first round, instead of in the offers
    H, Q, X = books(a, z)
    M = markets_(); n = len(M)
    sq, sx = np.searchsorted(Q["i"], np.arange(n + 1)), np.searchsorted(X["i"], np.arange(n + 1))
    o = np.argsort(X["t"], kind="stable")
    m, _, _ = mids(X["i"][o].astype(np.int32), X["buy"][o], X["p"][o], n)
    mid = np.empty_like(m); mid[o] = m
    J = find(sx, X["t"], mid, X["usd"], X["buy"], 120000, 0.04, 300.0, 1800000, False)
    if stay is not None: J = shifts(sq, Q['t'], Q['bid'], Q['ask'], stay)
    bad = odd_minutes(M, [(i, t // 1000, d, p) for i, t, d, p in J])
    J = [x for x in J if x[1] // 300000 not in bad]
    # links learned from trades before December 20 only
    _, A, _, _ = load(BUILD + ["2026-11b", "2026-12"])
    k = A["t"] < LEARN
    G = grid(A["i"][k], A["t"][k], A["mid"][k], n, int((LEARN - T0) // BAR) + 1)
    R = np.zeros_like(G); R[:, 1:] = np.nan_to_num(G[:, 1:] - G[:, :-1]); R[np.abs(R) < 0.004] = 0; R = np.clip(R, -.25, .25); del G
    V = (R.astype(np.float64) ** 2).sum(1).astype(np.float32); W = R.copy(); W[:, 1:] += R[:, :-1]; W[:, :-1] += R[:, 1:]
    src = np.array(sorted({x[0] for x in J}), np.int32); B, C, N = slopes(R, W, V, src); C = np.where(N >= 3, C, 0)
    ev = np.array([x[1] for x in M]); top = np.array([x[-1] for x in M]); fee = np.array([FEE[x] for x in top]); rng = np.random.default_rng(seed)
    first = np.full(n, 2 ** 62); g_ = np.flatnonzero(np.diff(sq) > 0); first[g_] = Q['t'][sq[g_]]
    live = g_; end = Q["t"].max(); out = []
    at_ = lambda j, t: (quote(sq, Q["t"], Q["bid"], j, t), quote(sq, Q["t"], Q["ask"], j, t))
    for i, t0, d, _ in J:
        r = np.searchsorted(src, i); c = np.abs(C[r]).copy(); c[i] = 0; c[first > t0 - 600000] = 0  # only markets that already had offers
        for j in [int(j) for j in np.argsort(-c)[:TOP] if c[j] >= MINC and abs(B[r, j] * d) >= MINP]:
            same = live[(top[live] == top[j]) & (ev[live] != ev[i]) & (ev[live] != ev[j])]
            for real, jj in ((1, j), (0, int(rng.choice(same)) if len(same) else -1)):
                if jj < 0 or t0 + 3720000 > end: continue
                up = B[r, j] * d > 0
                P = [at_(jj, t0 + int(x * 1000)) for x in LAG]
                b0, a0 = at_(jj, t0 - 600000)
                if not all(p[0] == p[0] and p[1] - p[0] <= .10 for p in P + [(b0, a0)]): continue  # both sides quoted, at most 10 cents apart
                row = [real, i, jj, t0, d, C[r, j], B[r, j], ev[i] == ev[jj], (b0 + a0) / 2, *[(p[0] + p[1]) / 2 for p in P]]
                for lag in LATE:
                    b, a_ = at_(jj, t0 + int(lag * 1000)); zb, za = at_(jj, t0 + int(lag * 1000) + 3600000)
                    p, x = (a_, zb) if up else (1 - b, 1 - za)
                    row += [x - p - fee[jj] * (p * (1 - p) + x * (1 - x)), x - p] if .03 < p < .97 and x == x else [np.nan, np.nan]
                h = [(half(sq, Q['t'], Q['bid'], Q['ask'], q, t0 - 600000, t0 + 600000) - t0) / 1000 for q in (i, jj)]
                out.append(row + h)
    return M, np.array(out, float), J, len(H), len(bad)


def markets_():
    from tape import markets
    return markets()


def tell(M, O, J, hours, bad):
    TOP = np.array([m[-1] for m in M]); res = dict(hours=hours, jumps=len(J), odd=bad); nl = len(LAG)
    print(hours, "hours,", len(J), "jumps,", bad, "odd stretches")
    for lab, g in (("linked", O[:, 0] == 1), ("other events", (O[:, 0] == 1) & (O[:, 7] == 0)), ("same event", (O[:, 0] == 1) & (O[:, 7] == 1)), ("no crypto", (O[:, 0] == 1) & (TOP[O[:, 1].astype(int)] != "Crypto")), ("random", O[:, 0] == 0)):
        q = O[g]
        if len(q) < 5: continue
        sg = np.sign(q[:, 6] * q[:, 4]); P = q[:, 9:9 + nl]; mv = np.clip(sg[:, None] * (P - q[:, 8:9]), -.3, .3).mean(0); jump = (q[:, 3] // 10800000).astype(int)  # ranges resample three-hour blocks, so one rally counts once
        r = dict(n=len(q), jumps=len(np.unique(q[:, 3])), wave=[round(100 * float(x), 2) for x in mv])
        for nm, f in (("all", -60), ("late", 6)):  # which way it went: the whole move, and only what was left after 6 seconds
            y = sg * (P[:, LAG.index(600)] - (q[:, 8] if nm == "all" else P[:, LAG.index(5)])); k = np.abs(y) > .0049
            r["right_" + nm] = [int(k.sum()), round(float((y[k] > 0).mean()), 3), *[round(float(x), 3) for x in boot(jump[k], (y[k] > 0).astype(float))]] if k.sum() > 5 else None
        lag = q[:, -1] - q[:, -2]; k = np.isfinite(lag) & (sg * (P[:, LAG.index(600)] - q[:, 8]) > 0); u = lag[k]  # seconds from the jumping market's halfway point to the follower's
        if k.sum() > 5:
            r["lag"] = dict(n=int(k.sum()), median=round(float(np.median(u)), 3), first=round(float((u < 0).mean()), 3), **{f"within{w}": round(float((np.abs(u) <= w).mean()), 3) for w in (.1, 1, 5, 30, 120)}, quart=[round(float(x), 2) for x in np.quantile(u, [.25, .75])])
        for w, lag in enumerate(LATE):
            v, u = q[:, 9 + nl + 2 * w], q[:, 10 + nl + 2 * w]; ok = np.isfinite(v)
            r[f"trade{lag}"] = [int(ok.sum()), round(100 * float(v[ok].mean()), 2), *[round(100 * float(x), 2) for x in boot(jump[ok], v[ok])], round(100 * float(u[ok].mean()), 2)]
        res[lab] = r
        print(f"{lab:13s} n {r['n']} from {r['jumps']} jumps | whole move right {r['right_all']} | after 5 s right {r['right_late']}")
        print("     wave ", dict(zip(LAG, r["wave"])))
        print("     lag  ", r.get("lag"))
        print("     trade", {k: v for k, v in r.items() if k.startswith("trade")})
    return res


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] == "look":
        r = race("2026-12-21T17", "2026-12-23T23", stay=3000); np.save(f"{ROOT}/data/race_look.npy", r[1]); json.dump(tell(*r), open(f"{ROOT}/study/race_look.json", "w"), indent=1)
    if sys.argv[1] == "score":
        part = sys.argv[2]; a, z = PARTS[part]; f = f"{ROOT}/study/race_{part}.json"
        assert os.path.exists(f"{ROOT}/LOCKED2") and not os.path.exists(f), "not locked, or already scored"
        r = race(a, z, stay=3000); np.save(f"{ROOT}/data/race_{part}.npy", r[1]); json.dump(tell(*r), open(f, "w"), indent=1)
    print(f"{time.time()-t0:.0f} s")
