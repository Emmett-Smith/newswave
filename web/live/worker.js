// Learning happens off the main thread, so the sea keeps moving.
importScripts("learn.js?v=1");
onmessage = ({ data: { M, H, from, bars, bar, day } }) => {
  const G = Learn.grid(H, from, bars, bar), R = Learn.moves(G, 0.4), two = bars - 2 * day;
  postMessage({ score: Learn.check(M, G, Learn.links(R, 0, two, day), two, bars) }); // learned on the days before, scored on the last two
  const L = Learn.links(R, 0, bars, day);
  postMessage({ L, X: Learn.relax(M, L) });
};
