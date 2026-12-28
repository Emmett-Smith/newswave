"""Which markets are about slow news (elections, wars, rates, seasons) and which are single games or short price bets."""
import duckdb, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = re.compile(r"\bvs\.?\b|\bvs\b| @ |\bgame \d|\bmap \d|\(BO\d\)|\bset \d\b|match winner|qualification round", re.I)
SHORT = re.compile(r"up or down|above ___|price on |tweets|# (of )?posts|temperature|highest|lowest temp|price range|between ___|closes? (above|at)|finish .* week", re.I)
TOPIC = [
    ("Fed and economy", r"\bfed\b|fomc|rate cut|rate hike|inflation|\bcpi\b|recession|unemployment|\bgdp\b|jobs|payroll|tariff|bank of|\becb\b|treasury|interest rate|shutdown|debt"),
    ("War and world", r"iran|israel|gaza|hamas|hezbollah|houthi|ukrain|russia|putin|zelensk|nato|china|taiwan|xi jinping|venezuela|maduro|korea|strike|ceasefire|troops|invade|invasion|military|nuclear|yemen|syria|lebanon|saudi|cuba|greenland|war\b"),
    ("Elections", r"election|senate|house\b|governor|president|nominee|primary|midterm|parliament|prime minister|democrat|republican|mayor|vote|seats|congress|chancellor|party|poll|approval"),
    ("Washington", r"trump|vance|cabinet|supreme court|impeach|pardon|epstein|doge|attorney general|fbi|resign|out as|fired|bill\b|\bact\b|musk"),
    ("Crypto", r"bitcoin|\bbtc\b|ethereum|\beth\b|solana|xrp|crypto|airdrop|token|fdv|coinbase|microstrategy|stablecoin|hyperliquid|doge"),
    ("Companies and AI", r"openai|anthropic|google|gemini|\bai\b|gpt|grok|nvidia|tesla|apple|microsoft|amazon|meta\b|spacex|ipo|market cap|largest company|acquire|earnings|stock|s&p|nasdaq|gold|silver|oil|crude"),
    ("Sports seasons", r"champion|winner|mvp|league|cup|season|playoff|\bnba\b|\bnfl\b|\bmlb\b|\bnhl\b|f1|world series|super bowl|ballon|heisman|tournament|grand prix|open\b|coach|transfer|next team|relegat|top \d|finish"),
    ("Culture", r"oscar|grammy|emmy|movie|box office|album|song|spotify|netflix|time person|nobel|gta|taylor|celebrity|show|episode|award|wedding|married|pregnan"),
]
TOPIC = [(n, re.compile(p, re.I)) for n, p in TOPIC]


def topic(event, q):
    s = f"{event} | {q}"
    if GAME.search(s): return "game"
    if SHORT.search(s): return "short"
    for text in (event or "", s):
        for n, p in TOPIC:
            if p.search(text): return n
    return "Other"


if __name__ == "__main__":
    c = duckdb.connect()
    r = c.execute(f"SELECT id, event_title, question, volume FROM '{ROOT}/data/markets.parquet'").fetchall()
    import collections
    n, v = collections.Counter(), collections.Counter()
    ex = collections.defaultdict(list)
    for i, e, q, vol in r:
        t = topic(e, q); n[t] += 1; v[t] += vol; ex[t].append((vol, e))
    for t, k in n.most_common(): print(f"{t:18s} {k:6d} markets ${v[t]/1e6:7.0f}M ", list(dict.fromkeys(e for _, e in sorted(ex[t], reverse=True)[:60]))[:7])
