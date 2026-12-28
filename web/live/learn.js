// The whole method in one file, run by the page in the background and by the tests. Prices in cents, no words: which markets move
// together is learned from prices alone. Topics below come from the words, and are used only to sort markets on the map.
(function (root) {
  const GAME = /\bvs\.?\b| @ |\bgame \d|\bmap \d|\(BO\d\)|\bset \d\b|match winner|qualification round/i,
    SHORT = /up or down|above ___|price on |tweets|# (of )?posts|temperature|highest temp|lowest temp|price range|between ___|closes? (above|at)|finish .* week|\bon december \d|\bon january \d|\bon\.\.\.\?|opening weekend/i,
    TOPICS = [
      ["Fed and economy", /\bfed\b|fomc|rate cut|rate hike|inflation|\bcpi\b|recession|unemployment|\bgdp\b|jobs|payroll|tariff|bank of|\becb\b|treasury|interest rate|shutdown|debt/i],
      ["War and world", /iran|israel|gaza|hamas|hezbollah|houthi|ukrain|russia|putin|zelensk|nato|china|taiwan|xi jinping|venezuela|maduro|korea|strike|ceasefire|troops|invade|invasion|military|nuclear|yemen|syria|lebanon|saudi|cuba|greenland|war\b/i],
      ["Elections", /election|senate|house\b|governor|president|nominee|primary|midterm|parliament|prime minister|democrat|republican|mayor|vote|seats|congress|chancellor|party|poll|approval/i],
      ["Washington", /trump|vance|cabinet|supreme court|impeach|pardon|epstein|attorney general|fbi|resign|out as|fired|bill\b|\bact\b|musk/i],
      ["Crypto", /bitcoin|\bbtc\b|ethereum|\beth\b|solana|xrp|crypto|airdrop|token|fdv|coinbase|microstrategy|stablecoin|hyperliquid|doge/i],
      ["Companies and AI", /openai|anthropic|google|gemini|\bai\b|gpt|grok|nvidia|tesla|apple|microsoft|amazon|meta\b|spacex|ipo|market cap|largest company|acquire|earnings|stock|s&p|nasdaq|gold|silver|oil|crude/i],
      ["Sports seasons", /champion|winner|mvp|league|cup|season|playoff|\bnba\b|\bnfl\b|\bmlb\b|\bnhl\b|f1|world series|super bowl|ballon|heisman|tournament|grand prix|open\b|coach|transfer|next team|relegat|top \d|finish/i],
      ["Culture", /oscar|grammy|emmy|movie|box office|album|song|spotify|netflix|time person|nobel|gta|taylor|celebrity|show|episode|award|wedding|married|pregnan/i],
      ["Other", /./],
    ];
  // -1: a single game or a bet that ends within days, left out
  function topic(event, q) {
    const s = `${event} | ${q}`;
    if (GAME.test(s) || SHORT.test(s)) return -1;
    for (const t of [event || "", s]) for (let k = 0; k < 8; k++) if (TOPICS[k][1].test(t)) return k;
    return 8;
  }
  // one row per market, one column per bar. Holes in the record stay empty, so nothing "moves" across them
  function grid(hist, from, bars, bar) {
    return hist.map((h) => {
      const g = new Float32Array(bars).fill(NaN);
      for (const [t, p] of h) {
        const k = Math.floor((t - from) / bar);
        if (k >= 0 && k < bars) g[k] = p;
      }
      for (let k = 1, gap = 0; k < bars; k++) {
        if (g[k] === g[k]) gap = 0;
        else if (++gap <= 3) g[k] = g[k - 1];
      }
      return g;
    });
  }
  const moves = (g, least) => g.map((r) => r.map((v, k) => { const d = k ? v - r[k - 1] : 0; return Math.abs(d) >= least ? Math.max(-25, Math.min(25, d)) : 0; }));
  // how far market j moves for each cent of market i, the correlation, and on how many days they moved together.
  // The day with the biggest shared move is thrown out, so one coincidence can't make a link.
  function links(R, a, b, day) {
    const n = R.length, V = new Float64Array(n), W = [];
    for (let i = 0; i < n; i++) {
      const w = new Float32Array(b - a);
      for (let k = a; k < b; k++) {
        const x = R[i][k];
        if (!x) continue;
        V[i] += x * x;
        for (const o of [-1, 0, 1]) if (k + o >= a && k + o < b) w[k + o - a] += x;
      }
      W.push(w);
    }
    const B = new Float32Array(n * n), C = new Float32Array(n * n);
    for (let i = 0; i < n; i++) {
      const at = [];
      for (let k = a; k < b; k++) if (R[i][k]) at.push(k);
      if (!at.length) continue;
      for (let j = 0; j < n; j++) {
        if (j === i || !V[j]) continue;
        let sum = 0, top = 0, d = -1, dx = 0, days = 0;
        const w = W[j], r = R[i], end = () => { sum += dx; if (Math.abs(dx) > Math.abs(top)) top = dx; };
        for (const k of at) {
          const y = w[k - a];
          if (!y) continue;
          const q = Math.floor(k / day);
          if (q !== d) { if (d >= 0) end(); d = q; dx = 0; days++; }
          dx += r[k] * y;
        }
        if (d >= 0) end();
        if (days < 3) continue;
        sum -= top;
        B[i * n + j] = sum / (V[i] + 100);
        C[i * n + j] = sum / Math.sqrt((V[i] + 10) * (V[j] + 10));
      }
    }
    return { n, B, C };
  }
  // a jump: 4 cents within two bars after half an hour of quiet
  function jumps(g, a, b, quiet, H = 4) {
    const out = [];
    g.forEach((r, i) => {
      let last = -1e9;
      for (let k = Math.max(2, a); k < b; k++) {
        const d = r[k] - r[k - 2];
        if (Math.abs(d) >= H && k - last > quiet) out.push([i, k, d]), (last = k);
      }
    });
    return out.sort((x, y) => x[1] - y[1]);
  }
  // the markets a jump should pull along, strongest link first
  function followers(L, i, d, top = 12, minc = 0.1, minp = 0.5) {
    const o = [];
    for (let j = 0; j < L.n; j++) {
      const c = L.C[i * L.n + j], p = L.B[i * L.n + j] * d;
      if (j !== i && Math.abs(c) >= minc && Math.abs(p) >= minp) o.push([j, c, p]);
    }
    return o.sort((x, y) => Math.abs(y[1]) - Math.abs(x[1])).slice(0, top);
  }
  // how often tied markets went the way the links said, on days the links had not seen, next to random markets on the same topic.
  // "Went" means the price changed by half a cent or more between ten minutes before and ten minutes after the jump.
  function check(M, G, L, a, b) {
    let seed = 7;
    const rnd = () => (seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff) / 0x7fffffff, n = M.length, z = { jumps: 0, tied: [0, 0], other: [0, 0], news: [0, 0], random: [0, 0] };
    const went = (j, k) => { const y = G[j][k + 2] - G[j][k - 4]; return Math.abs(y) >= 0.5 ? Math.sign(y) : 0; };
    for (const [i, k, d] of jumps(G, a, b - 3, 6)) {
      const F = followers(L, i, d);
      if (F.length) z.jumps++;
      for (const [j, , p] of F) {
        const w = went(j, k);
        if (w) for (const q of [z.tied, M[i].e !== M[j].e && z.other, M[i].k !== 4 && M[j].k !== 4 && z.news]) if (q) q[0]++, w * p > 0 && q[1]++;
        for (let g = 0; g < 60; g++) {
          const r = Math.floor(rnd() * n);
          if (M[r].k !== M[j].k || M[r].e === M[i].e || M[r].e === M[j].e) continue;
          const v = went(r, k);
          if (v) z.random[0]++, v * p > 0 && z.random[1]++;
          break;
        }
      }
    }
    return z;
  }
  // where each buoy floats: tied markets pull together, all others push apart
  function relax(M, L, steps = 420) {
    const n = M.length, order = [0, 4, 5, 7, 6, 8, 3, 1, 2], home = M.map((m) => { const a = (2 * Math.PI * order.indexOf(m.k)) / 9; return [7 * Math.cos(a), 7 * Math.sin(a)]; }),
      X = M.map((m) => [m.x, m.z]), F = M.map(() => [0, 0]), E = [];
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const c = Math.min(Math.abs(L.C[i * n + j]), Math.abs(L.C[j * n + i]));
      if (c >= 0.08) E.push([i, j, 0.25 + 1.6 * c]);
    }
    const deg = new Float32Array(n);
    for (const [a, b, w] of E) (deg[a] += w), (deg[b] += w);
    for (const q of E) q[2] /= Math.max(1, Math.sqrt(deg[q[0]] * deg[q[1]])); // a bet tied to twenty others is not pulled twenty times as hard
    for (let s = 0; s < steps; s++) {
      const h = 0.12 * (1 - s / steps) + 0.004;
      for (let a = 0; a < n; a++) (F[a][0] = (home[a][0] - X[a][0]) * 0.02), (F[a][1] = (home[a][1] - X[a][1]) * 0.02);
      for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) {
        const dx = X[a][0] - X[b][0], dy = X[a][1] - X[b][1], r2 = dx * dx + dy * dy + 1e-4;
        if (r2 > 9) continue;
        const need = M[a].r + M[b].r + 0.05, f = 0.06 / r2 + (r2 < need * need ? 6 * (need / Math.sqrt(r2) - 1) : 0);
        (F[a][0] += f * dx), (F[a][1] += f * dy), (F[b][0] -= f * dx), (F[b][1] -= f * dy);
      }
      for (const [a, b, w] of E) for (const c of [0, 1]) { const f = (X[b][c] - X[a][c]) * w; (F[a][c] += f), (F[b][c] -= f); }
      for (let a = 0; a < n; a++) { const m = Math.hypot(F[a][0], F[a][1]), k = (m > 0.8 ? 0.8 / m : 1) * 3 * h; (X[a][0] += F[a][0] * k), (X[a][1] += F[a][1] * k); }
    }
    return X;
  }
  root.Learn = { TOPICS: TOPICS.map((t) => t[0]), topic, grid, moves, links, jumps, followers, check, relax };
})(typeof self !== "undefined" ? self : globalThis);
