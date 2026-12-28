(function () {
  const $ = (id) => document.getElementById(id),
    N = SEA.nodes,
    still = matchMedia("(prefers-reduced-motion: reduce)").matches,
    Q = new URLSearchParams(location.search),
    SHOWN = 3; // cents that count as a move
  const sea = new Sea($("gl"), N);
  let m, rows, at, playing = !still, auto = true, pick = -1, hold = 0, last = -1;
  const cents = (v) => `${v < 1 ? "<1" : v > 99 ? ">99" : Math.round(v)}¢`;
  function prepare(m) {
    if (m.by) return;
    m.by = new Map();
    m.rings = [];
    for (const [k, base, ch] of m.rows) {
      const r = { k, base, t: [], v: [], first: Infinity };
      let ref = 0, was = -1e9;
      for (let i = 0; i < ch.length; i += 2) {
        const s = m.a + ch[i] * m.step, v = ch[i + 1];
        r.t.push(s);
        r.v.push(v);
        if (Math.abs(v) >= SHOWN && s < r.first) r.first = s;
        const gap = m.step * 45;
        if (Math.abs(v - ref) >= SHOWN) {
          if (s - was > gap || Math.abs(v - ref) >= 4 * SHOWN) m.rings.push([s, k, v - ref]), (was = s);
          ref = v;
        }
      }
      m.by.set(k, r);
    }
    m.rings.sort((a, b) => a[0] - b[0]);
    // links between markets that both moved, drawn when the later one moves
    m.web = [];
    for (const r of m.by.values()) {
      if (r.first === Infinity) continue;
      for (const [j] of N[r.k][5]) {
        const q = m.by.get(j);
        if (q && q.first < Infinity && (q.first < r.first || (q.first === r.first && j < r.k))) m.web.push([r.first, j, r.k]);
      }
    }
    m.web.sort((a, b) => a[0] - b[0]);
  }
  const value = (r, t) => {
    let lo = 0, hi = r.t.length;
    while (lo < hi) {
      const c = (lo + hi) >> 1;
      r.t[c] <= t ? (lo = c + 1) : (hi = c);
    }
    return lo ? r.v[lo - 1] : 0;
  };
  function open(id) {
    m = SEA.moments.find((x) => x.id === id) || SEA.moments[0];
    prepare(m);
    at = last = m.a;
    hold = 0;
    choose(-1);
    for (const b of $("moments").children) {
      b.setAttribute("aria-pressed", b.dataset.id === m.id);
      if (b.dataset.id === m.id) $("moments").scrollLeft = b.offsetLeft - $("moments").offsetLeft - 60;
    }
    $("scrub").min = m.a;
    $("scrub").max = m.b;
    $("scrub").step = m.step;
    $("when").textContent = `${m.date}, 2026`;
    $("note").textContent = m.note + " ";
    if (m.src) {
      const a = document.createElement("a");
      a.href = m.src;
      a.textContent = "News story";
      $("note").append(a);
    }
    for (let i = 0; i < N.length; i++) sea.show[i] = m.by.has(i) ? 1 : 0;
    sea.rings = [];
    show();
    names();
  }
  function clock(t) {
    const [h, mi] = m.clock.split(":").map(Number);
    let s = h * 3600 + mi * 60 + Math.floor(t);
    s = ((s % 86400) + 86400) % 86400;
    const H = Math.floor(s / 3600), z = (x) => String(x).padStart(2, "0");
    return `${H % 12 || 12}:${z(Math.floor((s % 3600) / 60))}${m.step < 30 ? ":" + z(s % 60) : ""} ${H < 12 ? "AM" : "PM"}`;
  }
  const after = (s) => (s < 0 ? "before the news" : s < 90 ? `after ${s} s` : s < 5400 ? `after ${Math.round(s / 60)} min` : `after ${(s / 3600).toFixed(1)} h`);
  let listed = "";
  function show() {
    let n = 0;
    const top = [];
    for (let i = 0; i < N.length; i++) sea.want[i] = 0;
    for (const r of m.by.values()) {
      const v = value(r, at);
      sea.want[r.k] = Sea.lift(v);
      if (Math.abs(v) >= SHOWN) n++, top.push([Math.abs(v), r, v]);
    }
    top.sort((a, b) => b[0] - a[0]);
    $("clock").textContent = clock(at);
    $("count").textContent = n;
    $("of").textContent = `of ${m.by.size} markets moved ${SHOWN}¢ or more`;
    $("scrub").value = at;
    sea.links(m.web.filter((w) => w[0] <= at && (pick < 0 || w[1] === pick || w[2] === pick)).map((w) => [w[1], w[2]]));
    const list = top.slice(0, innerWidth < 760 ? 2 : 6),
      key = list.map(([, r, v]) => r.k + ":" + Math.round(v)).join();
    if (key !== listed) {
      listed = key;
      $("movers").innerHTML = "";
      for (const [, r, v] of list) {
        const li = document.createElement("li"), b = document.createElement("button"), q = document.createElement("span"), p = document.createElement("b"), t = document.createElement("i");
        p.className = v > 0 ? "up" : "down";
        p.textContent = `${cents(r.base)} → ${cents(r.base + v)}`;
        q.textContent = N[r.k][0];
        t.textContent = after(r.first);
        b.append(p, t, q);
        b.onclick = () => choose(r.k);
        li.append(b);
        $("movers").append(li);
      }
    }
  }
  // tap a buoy: what it asks, and what usually moves with it
  function choose(k) {
    pick = k;
    $("card").hidden = k < 0;
    sea.lit = k < 0 ? null : new Set([k, ...N[k][5].map((x) => x[0])]);
    if (k < 0) return;
    const r = m.by.get(k);
    $("cq").textContent = N[k][0];
    $("cp").textContent = r ? `${cents(r.base)} at the start, ${cents(r.base + value(r, at))} now` : "Not trading at this moment";
    $("cl").innerHTML = "";
    for (const [j, c] of N[k][5].slice(0, 5)) {
      const li = document.createElement("li"), b = document.createElement("button");
      b.innerHTML = `<b class="${c > 0 ? "same" : "opp"}">${c > 0 ? "Same way" : "Opposite"}</b>`;
      b.append(" " + N[j][0]);
      b.onclick = () => choose(j);
      li.append(b);
      $("cl").append(li);
    }
    show();
  }
  $("close").onclick = () => choose(-1);
  $("gl").addEventListener("click", (e) => {
    if (sea.moved > 6) return;
    const b = $("gl").getBoundingClientRect();
    choose(sea.pick(e.clientX - b.left, e.clientY - b.top));
    show();
  });
  $("find").onchange = (e) => {
    const k = N.findIndex((q) => q[0] === e.target.value);
    if (k >= 0) choose(k), show(), (e.target.value = "");
  };
  for (const q of [...new Set(N.map((q) => q[0]))].sort()) $("all").append(new Option(q));
  // names on the water
  const tags = SEA.topics.map((t, k) => {
    const e = document.createElement("span");
    e.textContent = t;
    $("tags").append(e);
    return { e, k };
  });
  function names() {
    for (const g of tags) {
      const p = N.filter((q, i) => q[1] === g.k && sea.show[i]);
      g.n = p.length;
      if (!g.n) continue;
      const med = (f) => p.map(f).sort((a, b) => a - b)[g.n >> 1];
      g.x = med((q) => q[2]);
      g.z = med((q) => q[3]);
    }
  }
  function place() {
    const used = [];
    for (const g of [...tags].sort((a, b) => b.n - a.n)) {
      let hide = g.n < 12 || SEA.topics[g.k] === "Other";
      if (!hide) {
        const [x, y] = sea.screen(g.x, 0, g.z + 1.6);
        hide = used.some(([a, b]) => Math.abs(a - x) < 110 && Math.abs(b - y) < 24);
        g.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-50%)`;
        if (!hide) used.push([x, y]);
      }
      g.e.style.opacity = hide ? 0 : 1;
    }
  }
  function play(v) {
    if (v && at >= m.b) (at = last = m.a), (sea.rings = []);
    playing = v;
    $("play").textContent = v ? "Pause" : at >= m.b ? "Again" : "Play";
  }
  $("play").onclick = () => play(!playing);
  $("scrub").oninput = (e) => {
    play(false);
    at = last = +e.target.value;
    $("play").textContent = at >= m.b ? "Again" : "Play";
    show();
  };
  for (const x of SEA.moments) {
    const b = document.createElement("button");
    b.dataset.id = x.id;
    b.innerHTML = `<b></b><span></span>`;
    b.firstChild.textContent = x.name;
    b.lastChild.textContent = x.date;
    b.onclick = () => (open(x.id), play(!still));
    $("moments").append(b);
  }
  function step(dt) {
    if (playing) {
      at = Math.min(m.b, at + dt * m.speed);
      for (const [s, k, v] of m.rings) if (s > last && s <= at) sea.ring(k, v);
      last = at;
      show();
      if (at >= m.b) {
        play(false);
      }
    }
    sea.draw(dt);
    place();
  }
  addEventListener("resize", () => sea.resize());
  open(Q.get("m") || "jobs");
  play(playing);
  sea.jump();
  let then = performance.now();
  (function frame(now) {
    const dt = Math.min(0.1, Math.max(0, (now - then) / 1000 || 0));
    then = now || then;
    if (auto && scrollY < innerHeight) step(dt);
    requestAnimationFrame(frame);
  })();
  window.WAVE = {
    sea, open, choose, step,
    seek(id, t) {
      // run the replay up to t in small steps, so the rings are where they would be
      auto = false;
      open(id);
      sea.jump();
      play(true);
      at = last = t - m.speed * 5;
      if (at < m.a) at = last = m.a;
      show();
      sea.jump();
      while (at < t && playing) step(Math.min(1 / 30, (t - at) / m.speed));
    },
    go: (v) => (auto = v),
  };
})();
