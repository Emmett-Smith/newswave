"""Build-period trades of slow-news markets as one time-sorted tape, and price jumps found in it."""
import duckdb, os, sys
import numpy as np
from groups import topic, ROOT

BUILD = ["2026-08", "2026-09", "2026-10", "2026-11a"]


def markets():
    c = duckdb.connect()
    r = c.execute(f"SELECT id::INTEGER, event_id::BIGINT, event_title, question, answer1, born, ends, neg_risk FROM '{ROOT}/data/markets.parquet' ORDER BY 1").fetchall()
    out = []
    for x in r:
        t = topic(x[2], x[3])
        if t not in ("game", "short"): out.append((*x, t))
    return out


def tape(parts=BUILD):
    M = markets()
    ids = np.array([m[0] for m in M])
    c = duckdb.connect(); c.register("k", {"m": ids})
    f = ",".join(f"'{ROOT}/data/t_{p}.parquet'" for p in parts)
    a = c.sql(f"SELECT m,t,buy,last,vwap,usd FROM read_parquet([{f}]) SEMI JOIN k USING(m) ORDER BY t,m,buy").fetchnumpy()
    a = {k: np.asarray(v) for k, v in a.items()}
    a["i"] = np.searchsorted(ids, a["m"]).astype(np.int32)
    return M, a


if __name__ == "__main__":
    M, a = tape()
    print(len(M), "slow markets;", len(a["t"]), "rows;", f"${a['usd'].sum()/1e6:.0f}M")
    n = np.bincount(a["i"], minlength=len(M))
    print("markets with >=200 rows", (n >= 200).sum(), ">=1000", (n >= 1000).sum())
    d = (a["t"] - 1785542400) // 86400
    for k in np.argsort(-np.bincount(d))[:8]: print("busy day", np.datetime64(int(k) * 86400 + 1785542400, "s").astype("datetime64[D]"), np.bincount(d)[k])
