"""Page data: the map, the replays (public trade prices, in cents) and the chart numbers. usage: export.py"""
from final import *
import datetime as D

E = D.timezone(D.timedelta(hours=-4)); W = D.timezone(D.timedelta(hours=-5))
ts = lambda z, *a: int(D.datetime(2026, *a, tzinfo=z).timestamp())
# name, zero of the clock, from, to (seconds around zero), step, seconds of news per second on screen, what happened, source
MOMENTS = [
    dict(id="jobs", name="Jobs report", date="September 4", zero=ts(E, 9, 4, 8, 30), a=-30, b=600, step=1, speed=16, note="162,000 new jobs, about three times what economists expected. A rate hike suddenly looks likelier.", src="https://www.cnbc.com/2026/09/04/jobs-report-august-2026.html"),
    dict(id="fed", name="Fed decision", date="September 16", zero=ts(E, 9, 16, 14, 0), a=-30, b=600, step=1, speed=16, note="The Fed raises rates for the first time in three years.", src="https://www.cnbc.com/2026/09/16/fed-rate-decision-september-2026.html"),
    dict(id="iran", name="Iran ceasefire odds", date="October 19", zero=ts(E, 10, 19, 11, 52), a=-60, b=900, step=2, speed=24, note="After a weekend of threats, bets that the US and Iran ceasefire will hold collapse in minutes. I could not find the exact headline.", src="https://www.iranintl.com/en/202610194621"),
    dict(id="election", name="Election night", date="November 3", zero=ts(W, 11, 3, 18, 0), a=0, b=7 * 3600, step=30, speed=600, note="Polls close from 6 PM Eastern, and hundreds of races settle one by one.", src=None),
    dict(id="bitcoin", name="Bitcoin slides", date="December 4", zero=ts(W, 12, 4, 17, 40), a=-30, b=1200, step=2, speed=30, note="Bitcoin has just had one of its worst weeks, falling below $50,000. Price bets reach each other in waves.", src="https://www.cnbc.com/2026/12/04/bitcoin-price-today-quantum-fears.html"),
]

if __name__ == "__main__":
    Z = np.load(f"{ROOT}/data/map.npz"); ids, C, B, X, tp, rad = (Z[k] for k in ("ids", "C", "B", "X", "tp", "rad"))
    M, a, S, s = load(BUILD + ["2026-11b", "2026-12"])
    t = S["t"]
    nodes = []
    for k, i in enumerate(ids):
        o = [int(j) for j in np.argsort(-np.abs(C[k]))[:10] if C[k, j] != 0]
        nodes.append([M[i][3].strip(), int(tp[k]), round(float(X[k, 0]), 2), round(float(X[k, 1]), 2), round(float(rad[k]), 2), [[j, round(float(C[k, j]), 2)] for j in o], M[i][2].strip()])
    out = []
    for m in MOMENTS:
        grid_t = np.arange(m["a"], m["b"] + 1, m["step"]); R = []
        for k, i in enumerate(ids):
            row = t[s[i]:s[i + 1]]; mid = S["mid"][s[i]:s[i + 1]]
            q = np.searchsorted(row, m["zero"] + grid_t, side="right") - 1
            z = np.searchsorted(row, m["zero"] + m["a"] - 1, side="right") - 1
            if z < 0 or m["zero"] - row[z] > 5 * 86400 or row[-1] < m["zero"]: continue  # not trading yet, or already over
            v = np.round(100 * mid[q], 1); ch = np.flatnonzero(np.diff(v, prepend=v[0]) != 0)
            R.append([k, round(float(v[0]), 1), [x for c in ch for x in (int(c), round(float(v[c] - v[0]), 1))]])
        big = sorted(R, key=lambda r: -max([abs(x) for x in r[2][1::2]] or [0]))[:8]
        print(m["name"], len(R), "trading,", sum(1 for r in R if max([abs(x) for x in r[2][1::2]] or [0]) >= 3), "moved 3 cents or more"); [print("    ", r[1], max(r[2][1::2] or [0], key=abs), "first at", int(grid_t[r[2][0]]) if r[2] else None, nodes[r[0]][0][:80]) for r in big]
        out.append({**{k: m[k] for k in ("id", "name", "date", "a", "b", "step", "speed", "note", "src")}, "clock": D.datetime.fromtimestamp(m["zero"], E if m["zero"] < ts(W, 11, 1, 2) else W).strftime("%H:%M"), "rows": R})
    os.makedirs(f"{ROOT}/web", exist_ok=True)
    open(f"{ROOT}/web/sea.js", "w").write("window.SEA=" + json.dumps(dict(topics=[x for x, _ in __import__("groups").TOPIC] + ["Other"], nodes=nodes, moments=out), separators=(",", ":"), ensure_ascii=False) + ";\n")
    f, b = json.load(open(f"{ROOT}/study/final.json")), json.load(open(f"{ROOT}/study/build.json"))
    open(f"{ROOT}/web/results.js", "w").write("window.RESULTS=" + json.dumps(dict(lags=LAGS, final=f, build=b), separators=(",", ":")) + ";\n")
    print(os.path.getsize(f"{ROOT}/web/sea.js") / 1e3, "KB")
