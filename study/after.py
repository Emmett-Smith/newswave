"""After scoring. The locked jump finder skips a market for five minutes when a jump's first trades are too small, which RULES.md
does not say. This scores the held-out weeks again without that skip, and with other cut-offs, to see whether it matters."""
import final, jumps, sys, json, io, contextlib
from concurrent.futures import ProcessPoolExecutor

def one(kw):
    f0 = jumps.find
    kw = dict(kw); minc = kw.pop("MINC", final.MINC); name = kw.pop("name")
    final.find = lambda s, t, m, u, b: f0(s, t, m, u, b, **{**dict(W=120, H=0.04, MIN=300.0, QUIET=1800, STRICT=True), **kw}); final.MINC = minc
    M, O, L, nj, bad = final.run(final.BUILD + ["2026-11b", "2026-12"], 1794121200, 1798070400)
    with contextlib.redirect_stdout(io.StringIO()): r = final.report(O, name)
    r = {k: r[k] for k in ("linked", "random, same topic")}; r["jumps"] = nj
    return name, r

if __name__ == "__main__":
    V = [dict(name="as scored"), dict(name="no five-minute skip", STRICT=False), dict(name="jump of 3 cents", H=0.03), dict(name="jump of 6 cents", H=0.06), dict(name="weaker links, 0.07", MINC=0.07), dict(name="stronger links, 0.15", MINC=0.15)]
    out = {}
    with ProcessPoolExecutor(2) as p:
        for n, r in p.map(one, V):
            q = r["linked"]; w = q["wave"]; out[n] = r
            print(f"{n:22s} {r['jumps']} jumps, {q['n']} followers | right way {q['right']:.3f} {q['right_range']} | at jump {w[2]/w[-1]:.2f}, 2 min {w[8]/w[-1]:.2f} of the one-hour move | forecast {q['gain']:+.1f}% | trade 6 s {q['trade6'][1:]} 2 min {q['trade120'][1:]} | random {r['random, same topic']['wave'][-2]:+.2f}c", flush=True)
    json.dump(out, open(f"{final.ROOT}/study/after.json", "w"), indent=1)
