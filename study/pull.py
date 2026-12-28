"""Stream public Polymarket trades (Hugging Face, SII-WANGZJ/Polymarket_data, MIT) and keep only slow-lived markets.
usage: pull.py markets | pull.py trades 2026-08 [2026-09 2026-10 2026-11a | 2026-11b 2026-12]
November 8, 2026 on is the held-out part: `trades` refuses it unless the file LOCKED exists."""
import duckdb, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = "https://huggingface.co/datasets/SII-WANGZJ/Polymarket_data/resolve/main/2026-12-24/"
HELD = 1794121200  # Nov 8, 2026 00:00 America/Denver
# UTC months, with November split where the held-out part starts
SPAN = {"2026-08": (1785542400, 1788220800), "2026-09": (1788220800, 1790812800), "2026-10": (1790812800, 1793491200), "2026-11a": (1793491200, HELD), "2026-11b": (HELD, 1796083200), "2026-12": (1796083200, 1798070400)}
c = duckdb.connect()
c.sql("INSTALL httpfs; LOAD httpfs; SET threads=4; SET memory_limit='4GB'; SET preserve_insertion_order=false; SET enable_progress_bar=false; SET http_retries=8")
D = f"{ROOT}/data"

if sys.argv[1] == "markets":
    # nothing about how a market ended is kept. Volume is a total over its life, so it only sets which markets are fetched
    c.sql(f"""COPY (SELECT id, question, event_id, event_title, event_slug, answer1, answer2, epoch(created_at)::BIGINT born, epoch(end_date)::BIGINT ends, neg_risk, volume
      FROM read_parquet('{U}markets.parquet') WHERE volume >= 20000 AND end_date - created_at >= INTERVAL 3 DAY AND end_date >= '2026-08-08')
      TO '{D}/markets.parquet' (FORMAT parquet, COMPRESSION zstd)""")
    print(c.sql(f"SELECT count(*) n, count(DISTINCT event_id) events, sum(volume)/1e9 bn FROM '{D}/markets.parquet'"))

if sys.argv[1] == "trades":
    c.sql(f"CREATE TABLE rg AS SELECT row_group_id g, stats_min_value::BIGINT lo, stats_max_value::BIGINT hi FROM parquet_metadata('{U}quant.parquet') WHERE path_in_schema='timestamp'")
    c.sql(f"CREATE TABLE mk AS SELECT id FROM '{D}/markets.parquet'")
    for mo in sys.argv[2:]:
        lo, hi = SPAN[mo]
        assert hi <= HELD or os.path.exists(f"{ROOT}/LOCKED"), "held-out weeks: lock the model first"
        out = f"{D}/t_{mo}.parquet"
        if os.path.exists(out): continue
        t0 = time.time()
        c.sql(f"""COPY (SELECT market_id::INTEGER m, timestamp::INTEGER t, (side='BUY') buy, arg_max(price, log_index)::FLOAT last, (sum(price*token_amount)/nullif(sum(token_amount),0))::FLOAT vwap, sum(usd_amount)::FLOAT usd, count(*)::INTEGER n
          FROM read_parquet('{U}quant.parquet') WHERE timestamp >= {lo} AND timestamp < {hi} AND market_id IN (SELECT id FROM mk) GROUP BY ALL ORDER BY m, t) TO '{out}.tmp' (FORMAT parquet, COMPRESSION zstd)""")
        os.rename(out + ".tmp", out)
        print(mo, f"{time.time()-t0:.0f} s", os.path.getsize(out) / 1e6, "MB", c.sql(f"SELECT count(*), count(DISTINCT m), sum(usd)/1e9 FROM '{out}'").fetchall(), flush=True)
