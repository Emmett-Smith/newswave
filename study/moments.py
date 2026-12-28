"""After scoring. The biggest news moments in all the weeks: many LINKED markets jumping within ten minutes."""
from final import *

if __name__ == "__main__":
    M, a, S, s = load(BUILD + ["2026-11b", "2026-12"])
    J = find(s, S["t"], S["mid"], S["usd"], S["buy"]); bad = odd_minutes(M, J)
    J = sorted((x for x in J if int(x[1]) // 300 not in bad), key=lambda x: x[1])
    L = {}
    for f in ("build_rows", "final_rows"):
        for r in np.load(f"{ROOT}/data/{f}.npy"):
            if r[0]: L[(int(r[1]), int(r[2]))] = r[5]; L[(int(r[2]), int(r[1]))] = r[5]
    import collections, datetime as D
    nb_ = collections.defaultdict(set)
    for i, j in L: nb_[i].add(j)
    t = np.array([x[1] for x in J]); best = []
    for k, x in enumerate(J):
        q = [J[z] for z in range(k, np.searchsorted(t, x[1] + 900))]
        grp, todo = {x[0]}, [x[0]]; pool = {z[0] for z in q}
        while todo:
            for j in nb_[todo.pop()] & pool - grp: grp.add(j); todo.append(j)
        best.append((len(grp), x[1], x[0], len({M[g][1] for g in grp})))
    used = []
    for n, tt, i, e in sorted(best, reverse=True):
        if any(abs(tt - u) < 5400 for u in used): continue
        used.append(tt)
        print(n, "markets", e, "events", D.datetime.fromtimestamp(tt, D.timezone(D.timedelta(hours=-5))).strftime("%b %d %H:%M:%S EST"), "|", M[i][3][:90])
        if len(used) > 34: break
    print(len(L), len(nb_))
