"""Build period only. How fast does a jump reach linked markets? Average follower move, in the direction the link says, as a
share of where it stands an hour later. Oct 29 17:00 to 19:00 UTC is left out (unrelated markets all jumped at once)."""
from links import *

LAGS = np.array([-300, -120, -60, -30, -10, 0, 4, 10, 20, 30, 60, 120, 180, 300, 600, 1200, 1800, 3600])
OUT = (1793293200, 1793300400)

if __name__ == "__main__":
    M, a, S, s = load()
    for same, lab in ((0, "other events"), (1, "same event")):
        O = np.load(f"{ROOT}/data/links_{same}.npy")
        mo, i, j, tj, d, c, b, N, *_ = O.T
        pred = b * d
        g = (np.abs(pred) >= 0.005) & (np.abs(c) > 0.1) & ~((tj > OUT[0]) & (tj < OUT[1]))
        F, L = [], []
        for k in np.flatnonzero(g):
            base = at(s, S["t"], S["mid"], int(j[k]), tj[k] - 600)[0]
            lead = at(s, S["t"], S["mid"], int(i[k]), tj[k] - 600)[0]
            F.append([np.sign(pred[k]) * np.clip(at(s, S["t"], S["mid"], int(j[k]), tj[k] + x)[0] - base, -.3, .3) for x in LAGS])
            L.append([np.sign(d[k]) * np.clip(at(s, S["t"], S["mid"], int(i[k]), tj[k] + x)[0] - lead, -.3, .3) for x in LAGS])
        F, L = np.array(F), np.array(L); f, l = np.nanmean(F, 0), np.nanmean(L, 0)
        print(lab, len(F), "pairs")
        for x, u, v in zip(LAGS, f, l): print(f"  {x:5d} s  follower {100*u:+.2f}c ({100*u/f[-1]:4.0f}%)   leader {100*v:+.2f}c ({100*v/l[-1]:4.0f}%)")
