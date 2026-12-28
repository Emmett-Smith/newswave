"""Second round: real standing offers. Best buyer and seller price of every studied market, to the millisecond, from the public
archive at archive.pendulumflow.com (CC BY-NC 4.0, newest 7 days free, so this starts on December 21). Nothing from it is redistributed here.
usage: books.py 2026-12-19T15 2026-12-23T23
Hours from December 24 on are the new held-out part: refused unless the file LOCKED2 exists."""
import datetime as D, duckdb, json, os, shutil, sys, tempfile, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = "https://dl.pendulumflow.com/v3.1/"
OUT = f"{ROOT}/data/books"
SKIP = {"sports", "esports", "weather", "earnings"}  # sports is most of the archive and almost all of it is single games
NEW = "2026-12-24T00"


def tokens(c):
    from tape import markets
    M = markets()
    k = {r[0]: r for r in c.sql(f"SELECT id::INTEGER, token1, token2 FROM '{ROOT}/data/tokens.parquet'").fetchall()}
    b = lambda s: int(s).to_bytes(32, "big")
    rows = []
    for i, m in enumerate(M):
        r = k.get(m[0])
        if r: rows += [(i, b(r[1]), False), (i, b(r[2]), True)]
    c.execute("CREATE TABLE k(i INTEGER, a BLOB, flip BOOLEAN)")
    for q in range(0, len(rows), 2000):
        c.execute("INSERT INTO k VALUES " + ",".join(["(?,?,?)"] * len(rows[q:q + 2000])), [x for r in rows[q:q + 2000] for x in r])


def get(url, path=None, size=None):
    """one whole file per request, never more than two at once: the archive allows 40 requests in ten seconds"""
    for go in range(8):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60)
            if not path: return json.load(r)
            with open(path, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            if size in (None, os.path.getsize(path)): return path  # else it was cut short: again
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503): raise
            time.sleep(12)
        except OSError: time.sleep(5)
    raise RuntimeError(url)


def hour(c, h):
    out = f"{OUT}/{h}"
    if os.path.exists(out + ".trades.parquet"): return
    d = f"{U}{h[:10]}/{h[11:]}/"
    m = get(f"{d}{h}.manifest.json")
    f = [(x["file"], x["size"]) for x in m["files"] if x["role"] == "lean" and x["category"] not in SKIP]
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        with ThreadPoolExecutor(2) as p: f = list(p.map(lambda x: get(d + x[0], f"{tmp}/{x[0]}", x[1]), f))
        c.execute("CREATE OR REPLACE TEMP TABLE r AS SELECT k.i, k.flip, event_type='last_trade_price' tr, epoch_ms(timestamp) t, row_ordinal o, best_bid::FLOAT b, best_ask::FLOAT a, price::FLOAT p, size::FLOAT s, side='BUY' buy "
                  "FROM read_parquet(?) x JOIN k ON x.asset_id=k.a WHERE event_type IN ('best_bid_ask','last_trade_price')", [f])
    c.sql(f"COPY (SELECT i, t, CASE WHEN flip THEN 1-a ELSE b END::FLOAT bid, CASE WHEN flip THEN 1-b ELSE a END::FLOAT ask FROM r WHERE NOT tr ORDER BY i, t, o) TO '{out}.quotes.parquet' (FORMAT parquet, COMPRESSION zstd)")
    c.sql(f"COPY (SELECT i, t, CASE WHEN flip THEN 1-r.p ELSE r.p END::FLOAT p, s, r.p*s usd, buy != flip buy FROM r WHERE tr ORDER BY i, t, o) TO '{out}.trades.tmp' (FORMAT parquet, COMPRESSION zstd)")
    os.rename(f"{out}.trades.tmp", f"{out}.trades.parquet")


if __name__ == "__main__":
    a, z = (D.datetime.strptime(x, "%Y-%m-%dT%H") for x in sys.argv[1:3])
    os.makedirs(OUT, exist_ok=True)
    c = duckdb.connect(); c.sql("SET threads=2; SET memory_limit='1200MB'; SET enable_progress_bar=false")
    tokens(c)
    H = [(a + D.timedelta(hours=q)).strftime("%Y-%m-%dT%H") for q in range(int((z - a).total_seconds() // 3600) + 1)]
    for h in H:
        assert h < NEW or os.path.exists(f"{ROOT}/LOCKED2"), "new held-out hours: lock the second round first"
        t0 = time.time()
        try: hour(c, h)
        except urllib.error.HTTPError as e: print(h, e.code, flush=True); continue
        print(h, f"{time.time()-t0:.1f} s", flush=True)
