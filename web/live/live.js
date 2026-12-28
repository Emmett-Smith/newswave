(function () {
  const $ = (id) => document.getElementById(id), Q = new URLSearchParams(location.search), still = matchMedia("(prefers-reduced-motion: reduce)").matches,
    BAR = 300, DAY = 288, BARS = 15 * DAY, SHOWN = 3, wait = (ms) => new Promise((r) => setTimeout(r, ms)), now = () => Date.now() / 1000;
  const cents = (v) => `${v < 1 ? "<1" : v > 99 ? ">99" : Math.round(v)}¢`, el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
  let sea, M = [], G, L, from, waves = [], mode = "load", at = 0, pick = -1, open = null, feed = { up: false, n: 0 }, base, cur;
  const say = (s) => ($("status").textContent = s);

  // 1. the busiest slow bets on Polymarket right now
  async function markets() {
    const pages = await Promise.all([0, 100, 200].map((o) => fetch(`https://gamma-api.polymarket.com/events?closed=false&active=true&order=volume1wk&ascending=false&limit=100&offset=${o}`).then((r) => { if (!r.ok) throw 0; return r.json(); })));
    const all = [], seen = new Set();
    for (const e of pages.flat()) {
      const ms = [];
      for (const m of e.markets || []) {
        const k = Learn.topic(e.title, m.question), p = 100 * +((m.outcomePrices || "").match(/[\d.]+/) || [0])[0], id = (String((m.version === "v2" && m.positionIds) || m.clobTokenIds).match(/\d{10,}/) || [])[0];
        if (m.closed || !m.enableOrderBook || k < 0 || !id || seen.has(id) || !(p >= 3 && p <= 97) || !(m.volume1wk > 2000)) continue;
        seen.add(id);
        ms.push({ q: m.question.trim(), e: e.title, k, id, v: m.volume1wk, p });
      }
      all.push(...ms.sort((a, b) => b.v - a.v).slice(0, 12)); // one event with 128 candidates would fill the map
    }
    return all.sort((a, b) => b.v - a.v).slice(0, innerWidth < 760 ? 360 : 540);
  }
  // 2. fifteen days of five-minute prices for each
  async function history(m, a, b) {
    for (let go = 0; go < 4; go++) {
      try {
        const r = await fetch(`https://data-api.polymarket.com/v2/prices-history?token_id=${m.id}&bucket_seconds=${BAR}&start=${a}&end=${b}&limit=10000`);
        if (r.ok) return ((await r.json()).data || []).map((x) => [x.timestamp, Math.round(x.price * 1000) / 10]);
        if (r.status < 500 && r.status !== 429) return [];
      } catch {}
      await wait(700 * (go + 1));
    }
    return [];
  }
  async function start() {
    try { M = await markets(); } catch { return say("Polymarket's market list did not answer. Reload to try again."); }
    const order = [0, 4, 5, 7, 6, 8, 3, 1, 2];
    M.forEach((m, i) => {
      const a = (2 * Math.PI * order.indexOf(m.k)) / 9, h = (q) => { const v = Math.sin(i * q + 1.3) * 43758.5; return v - Math.floor(v); }, z = 6.283 * h(12.99), d = 2.8 * Math.sqrt(h(78.23));
      m.x = 7 * Math.cos(a) + d * Math.cos(z); m.z = 7 * Math.sin(a) + d * Math.sin(z);
      m.r = 0.17 + 0.14 * Math.max(0, Math.min(1, (Math.log10(m.v + 1) - 4) / 3));
      m.live = []; m.seen = 0; m.last = -1e9;
    });
    sea = new Sea($("gl"), M.map((m) => [m.q, m.k, m.x, m.z, m.r, []]));
    base = new Float32Array(M.length); cur = new Float32Array(M.length);
    requestAnimationFrame(frame);
    const end = Math.floor(now() / BAR) * BAR, H = [];
    from = end - BARS * BAR;
    let i = 0, done = 0;
    await Promise.all(Array.from({ length: 20 }, async () => {
      while (i < M.length) {
        const k = i++;
        H[k] = await history(M[k], from + 60, end);
        done++;
        if (H[k].length > 50) sea.show[k] = 1;
        say(`Reading 15 days of prices: ${done} of ${M.length} bets`);
      }
    }));
    if (H.filter((h) => h.length > 50).length < 50) return say("Polymarket's price history did not answer. Reload to try again.");
    say("Learning who follows whom…");
    G = Learn.grid(H, from, BARS, BAR);
    const w = new Worker("worker.js?v=1");
    w.onmessage = ({ data: d }) => { if (d.score) score(d.score); else { w.terminate(); learned(d); } };
    w.postMessage({ M: M.map(({ e, k, x, z, r }) => ({ e, k, x, z, r })), H, from, bars: BARS, bar: BAR, day: DAY });
  }
  // 3. links are in: tied markets drift together, then the last day plays, then it is live
  function learned(d) {
    L = d.L;
    M.forEach((m, i) => {
      m.to = d.X[i];
      const o = [];
      for (let j = 0; j < M.length; j++) { const c = L.C[i * M.length + j]; if (Math.abs(c) >= 0.08 && M[j]) o.push([j, c]); }
      sea.nodes[i][5] = o.sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 10);
      const g = G[i];
      let v = g[BARS - DAY]; if (v !== v) v = M[i].p;
      base[i] = v;
    });
    // yesterday's jumps, each with the bets it should have pulled along
    for (const [i, k, move] of Learn.jumps(G, BARS - DAY, BARS, 6)) wave(i, from + (k + 1) * BAR, move, G[i][k - 2]);
    for (const m of M) m.last = Math.max(-1e9, ...waves.filter((w) => M[w.i] === m).map((w) => w.t));
    connect();
    mode = still ? "live" : "replay";
    at = BARS - DAY;
    buttons();
  }
  function wave(i, t, move, was) {
    const F = Learn.followers(L, i, move, 8);
    if (!F.length) return;
    waves.push({ i, t, move, was, F: F.map(([j, c, p]) => ({ j, up: p > 0 })) });
    waves.sort((a, b) => b.t - a.t);
  }
  const price = (i, t) => { // cents at a moment: the live feed where it covers it, five-minute history before that
    const a = M[i].live;
    if (a.length && t >= a[0][0]) { let v = a[0][1]; for (const x of a) { if (x[0] > t) break; v = x[1]; } return v; }
    const k = Math.floor((t - from) / BAR) - 1;
    return G[i][Math.max(0, Math.min(BARS - 1, k))];
  };
  // how a wave went: each tied bet's move from ten minutes before the jump to ten minutes after (or to now)
  const went = (w, t) => w.F.map((f) => { const d = price(f.j, Math.min(t, w.t + 600)) - price(f.j, w.t - 900); return { ...f, d, r: Math.abs(d) < 0.5 || d !== d ? 0 : d > 0 === f.up ? 1 : -1 }; });

  // 4. the live feed: best buyer and seller of every bet on the map
  function connect() {
    const ws = new WebSocket("wss://ws-subscriptions-clob.polymarket.com/ws/market"), at = new Map(M.map((m, i) => [m.id, i]));
    let ping;
    ws.onopen = () => { feed.up = true; ws.send(JSON.stringify({ type: "market", assets_ids: M.map((m) => m.id), custom_feature_enabled: true })); ping = setInterval(() => ws.send("PING"), 10000); };
    ws.onclose = () => { feed.up = false; clearInterval(ping); setTimeout(connect, 4000); };
    ws.onmessage = (e) => {
      let d;
      try { d = JSON.parse(e.data); } catch { return; }
      for (const x of Array.isArray(d) ? d : [d]) {
        if (x.event_type === "best_bid_ask") quote(at.get(x.asset_id), +x.best_bid, +x.best_ask);
        else if (x.event_type === "price_change") for (const c of x.price_changes || []) at.has(c.asset_id) && c.best_bid && quote(at.get(c.asset_id), +c.best_bid, +c.best_ask);
      }
    };
  }
  function quote(i, b, a) {
    if (i == null || !(a > b) || a - b > 0.06 || b <= 0) return; // with buyers and sellers far apart there is no price to speak of
    const v = 50 * (a + b), m = M[i], q = m.live;
    if (q.length && q[q.length - 1][1] === v) return;
    if (!q.length) { const g = G[i][BARS - 1]; q.push([now() - 1, g === g ? g : v]); }
    q.push([now(), v]);
    m.seen++; feed.n++;
    if (mode === "live") sea.pop[i] = Math.max(sea.pop[i], 0.45);
    if (q.length > 6000) q.splice(0, 2000);
  }
  // every second: has any bet moved 4 cents in two minutes, and stayed there for three seconds?
  setInterval(() => {
    if (!L) return;
    const t = now();
    M.forEach((m, i) => {
      if (m.live.length < 2 || t - m.last < 1800) return;
      const v = price(i, t), u = price(i, t - 3), p = price(i, t - 120), d = v - p;
      if (Math.abs(d) >= 4 && Math.abs(u - p) >= 4 && d * (u - p) > 0) { m.last = t; if (mode === "live") sea.ring(i, d); wave(i, t, d, p); }
    });
    if (mode === "live") show();
  }, 1000);

  // 5. drawing
  const T = () => (mode === "replay" ? from + (at + 1) * BAR : now()), hm = (t, s) => new Date(t * 1000).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", ...(s ? { second: "2-digit" } : {}) });
  const ago = (s) => (s < 60 ? "just now" : s < 5400 ? `${Math.round(s / 60)} min ago` : `${Math.round(s / 3600)} h ago`);
  let listed = "";
  function show() {
    const t = T(), top = [];
    let n = 0;
    for (let i = 0; i < M.length; i++) {
      let v = mode === "replay" ? mix(i) : price(i, t);
      if (v !== v) v = base[i];
      cur[i] = v;
      sea.want[i] = Sea.lift(v - base[i]);
      if (sea.show[i] && Math.abs(v - base[i]) >= SHOWN) n++;
    }
    $("clock").textContent = hm(t, mode === "live");
    $("when").textContent = mode === "live" ? (feed.up ? "Live" : "Reconnecting…") : new Date(t * 1000).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
    $("when").className = mode === "live" && feed.up ? "on" : "";
    say(mode === "live" ? `${n} of ${M.length} bets moved ${SHOWN}¢ or more in a day. ${feed.n.toLocaleString("en-US")} price changes since you opened this.` : "The last 24 hours, then live.");
    $("scrub").value = mode === "live" ? BARS : at;
    const W = waves.filter((w) => w.t <= t).slice(0, innerWidth < 760 ? 2 : 5), key = W.map((w) => [w.i, w.t, went(w, t).map((f) => f.r).join(""), mode === "live" ? ago(t - w.t) : ""].join()).join("|") + (open ? open.t : "");
    if (key === listed) return;
    listed = key;
    $("movers").replaceChildren(...W.map((w) => {
      const li = el("li"), b = el("button"), r = went(w, t), ok = r.filter((f) => f.r > 0).length, no = r.filter((f) => f.r < 0).length;
      b.append(el("b", `${cents(w.was)} → ${cents(w.was + w.move)}`, w.move > 0 ? "up" : "down"), el("i", mode === "live" ? ago(t - w.t) : hm(w.t)), el("span", M[w.i].q), el("em", ok + no ? `Tied bets: ${ok} of ${ok + no} went as expected` : t - w.t < 600 ? "Waiting for the tied bets" : "No tied bet moved"));
      b.setAttribute("aria-pressed", open === w);
      b.onclick = () => choose(w.i, open === w ? null : w);
      li.append(b);
      return li;
    }));
    if (!W.length) $("movers").append(el("li", "No jumps yet", "none"));
    if (pick >= 0) card();
    web();
  }
  const mix = (i) => { const k = Math.floor(at), a = G[i][Math.max(0, Math.min(BARS - 1, k))], b = G[i][Math.max(0, Math.min(BARS - 1, k + 1))]; return b === b ? a + (b - a) * (at - k) : a; };
  let tied = [];
  function web() {
    const t = T(), p = (tied = []);
    for (const w of open ? [open] : pick >= 0 ? [] : waves.filter((w) => w.t <= t && t - w.t < 3600)) for (const f of w.F) p.push([w.i, f.j]);
    if (pick >= 0 && !open) for (const [j] of sea.nodes[pick][5]) p.push([pick, j]);
  }
  function choose(k, w = null) {
    pick = k; open = w; listed = "";
    $("card").hidden = k < 0;
    sea.lit = k < 0 ? null : new Set([k, ...(w ? w.F.map((f) => f.j) : sea.nodes[k][5].map((x) => x[0]))]);
    if (L) { if (k >= 0) card(); web(); show(); }
  }
  function card() {
    const t = T(), m = M[pick];
    $("cq").textContent = m.q;
    $("cp").textContent = `${cents(base[pick])} a day ago, ${cents(cur[pick])} now`;
    $("news").href = "https://news.google.com/search?q=" + encodeURIComponent(m.q.replace(/^Will (the )?|\?$|\bby .*$|\bin (December|January|20\d\d).*$/g, "").trim());
    $("ch").textContent = open ? "Should follow" : sea.nodes[pick][5].length ? "Usually moves with" : "Not tied to any other bet here";
    $("cl").replaceChildren(...(open ? went(open, t) : sea.nodes[pick][5].slice(0, 5).map(([j, c]) => ({ j, c }))).slice(0, 6).map((f) => {
      const li = el("li"), b = el("button");
      if (f.c == null) b.append(el("b", f.r ? `${f.d > 0 ? "+" : "−"}${Math.abs(f.d) < 1 ? "<1" : Math.round(Math.abs(f.d))}¢` : t - open.t > 600 ? "No move" : f.up ? "Up?" : "Down?", f.r > 0 ? "good" : f.r < 0 ? "bad" : "same"));
      else b.append(el("b", f.c > 0 ? "Same way" : "Opposite", f.c > 0 ? "same" : "opp"));
      b.append(" " + M[f.j].q);
      b.onclick = () => choose(f.j);
      li.append(b);
      return li;
    }));
  }
  function score(z) {
    const pc = (x) => (x[0] ? (100 * x[1]) / x[0] : 0), row = (name, x, cls) => { const d = el("div", null, "row"); d.append(el("span", name), el("b", `${Math.round(pc(x))}%`)); const t = el("div", null, "bar"), f = el("i", null, cls); f.style.width = pc(x) + "%"; t.append(f); d.append(t, el("small", `${x[1].toLocaleString("en-US")} of ${x[0].toLocaleString("en-US")} moves`)); return d; };
    if (z.tied[0] < 20) return ($("score").textContent = "Too few jumps in the last two days to say.");
    $("score").replaceChildren(row("Tied bets", z.tied, "a"), row("Tied, crypto left out", z.news, "a"), row("Random bets on the same topic", z.random, "b"));
    $("scored").textContent = `${z.jumps} jumps in the last two days. Worked out in your browser a moment ago.`;
  }
  $("close").onclick = () => choose(-1);
  $("gl").addEventListener("click", (e) => { if (!sea || !L || sea.moved > 6) return; const b = $("gl").getBoundingClientRect(); choose(sea.pick(e.clientX - b.left, e.clientY - b.top)); });
  function buttons() {
    $("bar").hidden = false;
    $("day").setAttribute("aria-pressed", mode === "replay");
    $("now").setAttribute("aria-pressed", mode === "live");
    listed = "";
    show();
  }
  let paused = false, rang = 0;
  $("day").onclick = () => { if (!L) return; mode = "replay"; at = rang = BARS - DAY; paused = false; sea.rings = []; choose(-1); buttons(); };
  $("now").onclick = () => { if (!L) return; mode = "live"; paused = false; buttons(); };
  $("scrub").min = BARS - DAY; $("scrub").max = BARS; $("scrub").step = 1;
  $("scrub").oninput = (e) => { const v = +e.target.value; if (v >= BARS) return $("now").onclick(); mode = "replay"; paused = true; at = rang = v; buttons(); };
  // names on the water
  const tags = Learn.TOPICS.map((t, k) => { const e = el("span", t); $("tags").append(e); return { e, k }; });
  function place() {
    const used = [];
    for (const g of tags) {
      const p = sea.nodes.filter((q, i) => q[1] === g.k && sea.show[i]), med = (c) => p.map((q) => q[c]).sort((a, b) => a - b)[p.length >> 1];
      g.n = p.length;
      if (g.n) (g.x = med(2)), (g.z = med(3));
    }
    for (const g of [...tags].sort((a, b) => b.n - a.n)) {
      let hide = g.n < 8 || g.k === 8;
      if (!hide) {
        const [x, y] = sea.screen(g.x, 0, g.z + 1.6);
        hide = used.some(([a, b]) => Math.abs(a - x) < 120 && Math.abs(b - y) < 24);
        g.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-50%)`;
        if (!hide) used.push([x, y]);
      }
      g.e.style.opacity = hide ? 0 : 1;
    }
  }
  function step(dt) {
    if (L) for (let i = 0; i < M.length; i++) { const q = sea.nodes[i], a = 1 - Math.exp(-dt * 1.6); (q[2] += (M[i].to[0] - q[2]) * a), (q[3] += (M[i].to[1] - q[3]) * a); }
    if (mode === "replay" && !paused) {
      at = Math.min(BARS, at + dt * (DAY / 26));
      for (const w of waves) { const k = (w.t - from) / BAR - 1; if (k > rang && k <= at) sea.ring(w.i, w.move); }
      rang = at;
      show();
      if (at >= BARS - 0.01) (mode = "live"), buttons();
    }
    sea.links(tied, true); // from buoy to buoy, at the height each one has now
    sea.draw(dt);
    place();
  }
  let then = performance.now(), auto = true;
  function frame(t) {
    const dt = Math.min(0.1, Math.max(0, (t - then) / 1000));
    then = t;
    if (auto && scrollY < innerHeight) step(dt);
    requestAnimationFrame(frame);
  }
  addEventListener("resize", () => sea && sea.resize());
  start();
  window.LIVE = { get sea() { return sea; }, get waves() { return waves; }, get M() { return M; }, get mode() { return mode; }, feed, step, choose, go: (v) => (auto = v), quote, wave };
})();
