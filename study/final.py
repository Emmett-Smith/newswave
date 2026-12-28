"""The whole test in one file. Links are relearned every two weeks from everything before; each jump after that is scored.
usage: final.py build   (walk forward over September to November 7, to choose and to write predictions from)
       final.py score   (November 8 to December 23, once, after LOCKED exists)"""
import json
from fills import *

LAGS = [-60, -10, 0, 6, 10, 20, 30, 60, 120, 300, 600, 3600]
MINC, MINP, TOP = 0.10, 0.005, 12  # link strength, smallest predicted move, most followers per jump
LOCK = f"{ROOT}/study/locked.json"


def inputs(O):
    """what the forecast sees 6 seconds after the jump: which way and how strong the link is, the move it implies, the move so far"""
    pred = O[:, 6] * O[:, 4]
    return np.stack([np.sign(pred) * np.minimum(np.abs(pred), .02), np.sign(pred) * np.abs(O[:, 5]), O[:, 9 + LAGS.index(6)] - O[:, 8]], 1)


def odd_minutes(M, J):
    """five-minute stretches where six or more events from four or more topics jump: an exchange problem, not news"""
    B = {}
    for i, t, *_ in J: B.setdefault(int(t) // 300, set()).add((M[i][1], M[i][-1]))
    bad = {b for b, v in B.items() if len({e for e, _ in v}) >= 6 and len({q for _, q in v}) >= 4}
    return bad | {b + 1 for b in bad} | {b - 1 for b in bad}


def run(parts, start, end, seed=0):
    M, a, S, s = load(parts)
    n = len(M); t, mid = S["t"], S["mid"]
    px = np.where(S["buy"], S["ask"], S["bid"])
    J = find(s, t, mid, S["usd"], S["buy"])
    bad = odd_minutes(M, J)
    G = grid(a["i"], a["t"], a["mid"], n, int((end - T0) // BAR) + 1)
    R = np.zeros_like(G); R[:, 1:] = np.nan_to_num(G[:, 1:] - G[:, :-1]); R[np.abs(R) < 0.004] = 0; R = np.clip(R, -.25, .25); del G
    ev = np.array([m[1] for m in M]); top = np.array([m[-1] for m in M]); rng = np.random.default_rng(seed)
    out, links, njump = [], {}, 0
    for w in range(start, end, 14 * 86400):
        q = int((w - T0) // BAR)
        Q = R[:, :q]; V = (Q.astype(np.float64) ** 2).sum(1).astype(np.float32)
        W = Q.copy(); W[:, 1:] += Q[:, :-1]; W[:, :-1] += Q[:, 1:]
        js = [x for x in J if w <= x[1] < min(end, w + 14 * 86400) and int(x[1]) // 300 not in bad]
        njump += len(js)
        src = np.array(sorted({x[0] for x in js}), np.int32); pos = {int(v): k for k, v in enumerate(src)}
        B, C, N = slopes(Q, W, V, src)
        C = np.where(N >= 3, C, 0)
        busy = np.array([at(s, t, mid, k, w)[1] for k in range(n)])
        live = np.flatnonzero((busy >= 0) & (w - t[np.maximum(busy, 0)] < 7 * 86400))
        for i, t0, d, _ in js:
            k = pos[i]; c = np.abs(C[k]).copy(); c[i] = 0
            f = [int(j) for j in np.argsort(-c)[:TOP] if c[j] >= MINC and abs(B[k, j] * d) >= MINP]
            for j in f:
                links[(i, j)] = float(C[k, j])
                same_topic = live[(top[live] == top[j]) & (ev[live] != ev[i]) & (ev[live] != ev[j])]
                for real, jj in ((1, j), (0, int(rng.choice(same_topic)) if len(same_topic) else -1)):  # 0: a random market on the same topic
                    if jj < 0: continue
                    base = at(s, t, mid, jj, t0 - 600)[0]
                    P = [at(s, t, mid, jj, t0 + x)[0] for x in LAGS]
                    row = [real, i, jj, t0, d, C[k, j], B[k, j], ev[i] == ev[jj], base, *P]
                    up = B[k, j] * d > 0
                    for lag in (6, 30, 120):
                        p, tp = nxt(s, t, S["buy"], px, jj, t0 + lag, up, t0 + lag + 600)
                        if p != p or not 0.03 < p < 0.97: row.append(np.nan); continue
                        z, _ = nxt(s, t, S["buy"], px, jj, tp + 3600, not up, tp + 3600 + 86400)
                        if z != z: z = px[s[jj + 1] - 1]
                        row.append((z - p) if up else (p - z))
                    out.append(row)
    return M, np.array(out, float), links, njump, len(bad)


def report(O, name):
    res = {}
    real = O[:, 0] == 1
    sg = np.sign(O[:, 6] * O[:, 4]); base = O[:, 8]; P = O[:, 9:9 + len(LAGS)]; F = O[:, 9 + len(LAGS):]
    same = O[:, 7] == 1; day = O[:, 3] // 86400
    for lab, g in (("linked", real), ("  other events", real & ~same), ("  same event", real & same), ("random, same topic", ~real)):
        g = g & np.isfinite(base) & np.isfinite(P).all(1)
        mv = np.clip(sg[:, None] * (P - base[:, None]), -.3, .3)[g].mean(0)
        now, then = P[g, LAGS.index(6)], P[g, LAGS.index(600)]
        y = then - now
        h = inputs(O)[g] @ np.array(json.load(open(LOCK))["w"]) if os.path.exists(LOCK) else 0 * y; m = np.abs(y) > 1e-4
        wk = day[g] // 7
        r = dict(n=int(g.sum()), jumps=len(np.unique(O[g, 3])), days=len(np.unique(day[g])), wave=[round(100 * float(x), 2) for x in mv],
                 share=[round(float(x / mv[-2]), 3) for x in mv], moved=float(m.mean()), right=float(np.mean(np.sign(y[m]) == sg[g][m])),
                 gain=100 * float(1 - np.sqrt(((y - h) ** 2).mean() / (y ** 2).mean())), corr=float(np.corrcoef(h, y)[0, 1]) if np.std(h) else 0.0,
                 weeks_better=[int(sum(((y - h)[wk == w] ** 2).sum() < (y[wk == w] ** 2).sum() for w in np.unique(wk))), len(np.unique(wk))])
        for q, lag in enumerate((6, 30, 120)):
            v = F[g, q]; ok = np.isfinite(v)
            r[f"trade{lag}"] = [int(ok.sum()), round(100 * float(v[ok].mean()), 2), *[round(100 * float(x), 2) for x in boot(day[g][ok], v[ok])]] if ok.sum() > 5 else None
        rb = boot(day[g][m], (np.sign(y[m]) == sg[g][m]).astype(float)); r["right_range"] = [round(float(x), 3) for x in rb]
        res[lab.strip()] = r
        print(f"{name} {lab:19s} n {r['n']} on {r['days']} days | right way {r['right']:.3f} {r['right_range']} (moved {r['moved']:.2f}) | forecast error {r['gain']:+.1f}% smaller, corr {r['corr']:.2f}, weeks {r['weeks_better']} | trades {r['trade6']} {r['trade30']} {r['trade120']}")
        print("      wave", dict(zip(LAGS, r["wave"])), "share at 0/30/120 s", r["share"][2], r["share"][6], r["share"][8])
    return res


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] == "build":
        M, O, L, nj, nb_ = run(BUILD, 1788220800, 1794121200)
        g = (O[:, 0] == 1) & np.isfinite(O[:, 8:9 + len(LAGS)]).all(1)
        X, y = inputs(O[g]), np.clip(O[g, 9 + LAGS.index(600)] - O[g, 9 + LAGS.index(6)], -.3, .3)
        json.dump(dict(w=np.linalg.solve(X.T @ X + 1e-4 * np.eye(3), X.T @ y).tolist()), open(LOCK, "w"))
        res = report(O, "build")
        np.save(f"{ROOT}/data/build_rows.npy", O)
        json.dump(res, open(f"{ROOT}/study/build.json", "w"), indent=1)
    if sys.argv[1] == "score":
        f = f"{ROOT}/study/final.json"
        assert os.path.exists(f"{ROOT}/LOCKED") and not os.path.exists(f), "not locked, or already scored"
        M, O, L, nj, nb_ = run(BUILD + ["2026-11b", "2026-12"], 1794121200, 1798070400)
        np.save(f"{ROOT}/data/final_rows.npy", O)
        res = report(O, "held-out"); res["jumps"] = nj; res["odd_stretches"] = nb_; res["links"] = len(L)
        json.dump(res, open(f, "w"), indent=1)
    print(nj, "jumps", len(L), "links used", nb_, "odd stretches", f"{time.time()-t0:.0f} s")
