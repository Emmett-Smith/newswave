(function () {
  const F = RESULTS.final, L = RESULTS.lags, NS = "http://www.w3.org/2000/svg", $ = (id) => document.getElementById(id),
    c = (v, d = 1) => (v < -0.5 * 10 ** -d ? "−" : v > 0.5 * 10 ** -d ? "+" : "") + Math.abs(v).toFixed(d) + "¢";
  const el = (p, t, a, x) => {
    const e = document.createElementNS(NS, t);
    for (const k in a) e.setAttribute(k, a[k]);
    if (x !== undefined) e.textContent = x;
    p.append(e);
    return e;
  };
  const tip = document.createElement("div");
  tip.id = "tip";
  tip.hidden = true;
  document.body.append(tip);
  const hover = (e, text) => {
    for (const [k, v] of [["tabindex", 0], ["role", "img"], ["aria-label", text]]) e.setAttribute(k, v);
    const on = () => {
      const r = e.getBoundingClientRect();
      tip.textContent = text;
      tip.hidden = false;
      tip.style.left = Math.min(innerWidth - tip.offsetWidth - 8, Math.max(8, r.left + r.width / 2 - tip.offsetWidth / 2)) + "px";
      tip.style.top = r.top + scrollY - 8 + "px";
    };
    e.addEventListener("pointerenter", on);
    e.addEventListener("focus", on);
    for (const k of ["pointerleave", "blur"]) e.addEventListener(k, () => (tip.hidden = true));
  };
  const box = (id, h, hs) => {
    const b = $(id), small = b.clientWidth < 620, W = small ? 380 : 940, H = small ? hs : h;
    b.innerHTML = "";
    return { small, W, H, s: el(b, "svg", { viewBox: `0 0 ${W} ${H}`, role: "group" }) };
  };
  function wave() {
    const { small, W, H, s } = box("c1", 380, 300), X0 = 46, X1 = W - 16, B = H - 34, T = 14,
      lab = { "-60": "1 min before", "-10": "10 s before", 0: "jump", 6: "6 s", 10: "10 s", 20: "20 s", 30: "30 s", 60: "1 min", 120: "2 min", 300: "5 min", 600: "10 min", 3600: "1 hour" },
      use = L.map((_, i) => i).filter((i) => ![10].includes(L[i])), X = (q) => X0 + 20 + ((X1 - X0 - 40) * q) / (use.length - 1), Y = (v) => T + ((3 - v) / 3.2) * (B - T);
    for (const v of [0, 1, 2, 3]) {
      el(s, "line", { x1: X0, x2: X1, y1: Y(v), y2: Y(v), class: v ? "grid" : "zero" });
      el(s, "text", { x: X0 - 8, y: Y(v) + 5, "text-anchor": "end" }, v + "¢");
    }
    const j = use.findIndex((i) => L[i] === 0);
    el(s, "line", { x1: X(j), x2: X(j), y1: T, y2: B, class: "jump" });
    use.forEach((i, q) => (small && ![0, 30, 120, 3600].includes(L[i])) || el(s, "text", { x: X(q), y: H - 8, "text-anchor": small && q === 0 ? "start" : small && q === use.length - 1 ? "end" : "middle" }, lab[L[i]]));
    for (const [k, a] of [["random, same topic", "b"], ["linked", "a"]]) {
      const v = F[k].wave;
      el(s, "path", { d: use.map((i, q) => (q ? "L" : "M") + X(q) + " " + Y(v[i])).join(""), class: "l" + a });
      use.forEach((i, q) => {
        el(s, "circle", { cx: X(q), cy: Y(v[i]), r: 6, class: "d" + a });
        hover(el(s, "rect", { x: X(q) - 20, y: Y(v[i]) - 20, width: 40, height: 40, fill: "transparent" }), `${lab[L[i]]}: ${c(v[i], 2)} on average, in the expected direction`);
      });
    }
    $("n1").textContent = `Average price move since ten minutes before, in the direction the program expected. ${F.linked.n.toLocaleString("en-US")} followers of ${F.linked.jumps.toLocaleString("en-US")} jumps, November 8 to December 23. The time axis is not evenly spaced.`;
  }
  function dots(id, rows, o) {
    const { small, W, H, s } = box(id, 40 + rows.length * 62, 40 + rows.length * 76), X0 = small ? 10 : 330, X1 = W - (small ? 30 : 90), B = H - 30,
      X = (v) => X0 + ((v - o.lo) / (o.hi - o.lo)) * (X1 - X0);
    for (const v of o.ticks) {
      el(s, "line", { x1: X(v), x2: X(v), y1: 4, y2: B, class: v === o.zero ? "zero" : "grid" });
      el(s, "text", { x: X(v), y: H - 6, "text-anchor": "middle" }, o.tick(v));
    }
    rows.forEach(([name, v, a, b, cls], i) => {
      const y = small ? 48 + i * 76 : 36 + i * 62;
      el(s, "text", small ? { x: 0, y: y - 22, class: "lab" } : { x: X0 - 24, y: y + 6, class: "lab", "text-anchor": "end" }, name);
      el(s, "line", { x1: X(a), x2: X(b), y1: y, y2: y, class: "r" + cls });
      el(s, "circle", { cx: X(v), cy: y, r: 9, class: "d" + cls });
      el(s, "text", small ? { x: W, y: y - 22, class: "val", "text-anchor": "end" } : { x: W, y: y + 7, class: "val", "text-anchor": "end" }, o.fmt(v));
      hover(el(s, "rect", { x: X(a) - 6, y: y - 16, width: X(b) - X(a) + 12, height: 32, fill: "transparent" }), `${name}: ${o.fmt(v)}, range ${o.fmt(a)} to ${o.fmt(b)}`);
    });
  }
  function all() {
    wave();
    dots("c2", [["All tied markets", "linked", "a"], ["Tied, same event", "same event", "a"], ["Tied, different events", "other events", "a"], ["Random, same topic", "random, same topic", "b"]].map(([n, k, q]) => [n, 100 * F[k].right, 100 * F[k].right_range[0], 100 * F[k].right_range[1], q]),
      { lo: 33, hi: 82, ticks: [40, 50, 60, 70, 80], zero: 50, tick: (v) => (v === 50 ? "50% (coin flip)" : v + "%"), fmt: (v) => v.toFixed(0) + "%" });
    dots("c3", [[6, "6 seconds after the jump"], [30, "30 seconds after"], [120, "2 minutes after"]].map(([k, n]) => [n, ...F.linked["trade" + k].slice(1), "a"]),
      { lo: -2.5, hi: 4, ticks: [-2, -1, 0, 1, 2, 3], zero: 0, tick: (v) => (v ? c(v, 0) : "0"), fmt: (v) => c(v) });
  }
  let w = innerWidth;
  addEventListener("resize", () => innerWidth !== w && ((w = innerWidth), all()));
  all();
})();
