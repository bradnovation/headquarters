// engine.js - the same terms(), weigh() and score() as ../engine.py, for the page.
// parity.py holds the two to the same results. STOP and SYN arrive with the record, so they cannot drift.
const HQ = (() => {
  let R = [], byId = new Map(), post = new Map(), avg = 1, STOP = new Set(), SYN = new Map(), SECT = 0.5;
  const HIST = /\b(used to|previous\w*|before|earlier|former\w*|old|original\w*|chang\w+|history|was|were|first|when did|since when|until)\b/i;
  const EXQ = /\b(example|sample|worked|fictional|demo|template|skeleton)\b/i;
  function stem(w) {
    if (w.length > 4) {
      for (const [a, b] of [["ies","y"],["sses","ss"],["ing",""],["edly",""],["ed",""],["ly",""],["es","e"],["s",""]])
        if (w.endsWith(a) && w.length - a.length >= 3 && !w.endsWith("ss")) { w = w.slice(0, w.length - a.length) + b; break; }
      if (w.length > 3 && w.at(-1) === w.at(-2) && !"aeiouls".includes(w.at(-1))) w = w.slice(0, -1);
      if (w.length > 4 && w.endsWith("e")) w = w.slice(0, -1);
    }
    return w;
  }
  const terms = s => (s.toLowerCase().replace(/(?<![0-9-])([0-9]{1,2})-([0-9]{1,2})(?![0-9-])/g, "$1.$2").match(/[a-z0-9]+(?:\.[0-9]+)*/g) || [])
    .filter(w => !STOP.has(w)).map(stem);
  function load(head, rows) {
    STOP = new Set(head.stop); SECT = head.sect; R = rows; let total = 0;
    for (const g of head.syn) { const st = g.map(stem); for (const w of st) { if (!SYN.has(w)) SYN.set(w, new Set()); st.forEach(x => x !== w && SYN.get(w).add(x)); } }
    R.forEach((p, n) => {
      const tf = new Map(), add = (w, v) => tf.set(w, (tf.get(w) || 0) + v);
      terms(p.text).forEach(w => add(w, 1)); new Set(terms(p.trail)).forEach(w => add(w, 1));
      new Set(terms(p.path.replace(/[/_.-]/g, " "))).forEach(w => add(w, .5));
      p.len = 0; tf.forEach((v, w) => { p.len += v; if (!post.has(w)) post.set(w, []); post.get(w).push([n, v]); });
      total += p.len; byId.set(p.id, p);
    });
    avg = total / R.length;
  }
  function score(queries, asof, k) {
    const N = R.length, fused = new Map(), cover = new Map();
    for (const q of queries) {
      const qt = [...new Set(terms(q))], hist = HIST.test(q), exq = EXQ.test(q), want = new Map();
      qt.forEach(w => want.set(w, [1, w]));
      qt.forEach(w => [...(SYN.get(w) || [])].sort().forEach(s => want.has(s) || want.set(s, [.45, w])));
      const acc = new Map(), hit = new Map(), idfs = {};
      for (const [w, [wt, src]] of want) {
        const ps = post.get(w); if (!ps) continue;
        const idf = Math.log(1 + (N - ps.length + .5) / (ps.length + .5));
        idfs[src] = Math.max(idfs[src] || 0, wt === 1 ? idf : idf * .8);
        for (const [n, tf] of ps) {
          acc.set(n, (acc.get(n) || 0) + wt * idf * tf * 2.2 / (tf + 1.2 * (.35 + .65 * R[n].len / avg)));
          if (!hit.has(n)) hit.set(n, {}); const h = hit.get(n); h[src] = Math.max(h[src] || 0, wt);
        }
      }
      const full = qt.reduce((a, w) => a + (idfs[w] ?? Math.log(1 + (N + .5) / .5)), 0) || 1, sect = new Map();
      for (const n of acc.keys()) {
        const p = R[n]; if (p.died && !asof) continue;
        const key = p.path + "\0" + p.trail; if (!sect.has(key)) sect.set(key, {});
        const d = sect.get(key), h = hit.get(n); for (const w in h) d[w] = Math.max(d[w] || 0, h[w]);
      }
      const sum = o => { let a = 0; for (const w in o) a += idfs[w] * o[w]; return a / full; };
      const ranked = [];
      for (let [n, s] of acc) {
        const p = R[n]; if (asof && (p.bdate > asof || (p.ddate && p.ddate <= asof))) continue;
        const cov = sum(hit.get(n)); s *= 1 + .5 * cov + SECT * sum(sect.get(p.path + "\0" + p.trail) || {});
        if (p.died && !asof) s *= hist ? .8 : .45;
        if (p.flag === "example" && !exq) s *= .6;
        if (p.flag === "superseded") s *= hist ? .8 : .45;
        if (p.kind === "ruling" && (p.flag === "live" || p.flag === "amended")) s *= 1.35;
        ranked.push([s, n, cov]);
      }
      ranked.sort((a, b) => b[0] - a[0] || a[1] - b[1]);
      ranked.slice(0, Math.max(60, k)).forEach(([s, n, cov], r) => {
        fused.set(n, (fused.get(n) || 0) + 1 / (8 + r) + .02 * s / (ranked[0][0] || 1));
        cover.set(n, Math.max(cover.get(n) || 0, cov));
      });
    }
    return [...fused].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, k).map(([n]) => [n, cover.get(n)]);
  }
  function search(queries, asof, k = 6) {
    const out = [], seen = new Map();
    for (const [n, cover] of score(queries, asof, k * 4)) {
      const p = { ...R[n], cover, also: [] }, old = !!p.died || p.flag === "superseded";
      const t = p.text.split("\n").map(x => x.replace(/^[#>*\s-]+/, "")).join(" ").trim().split(/\s+/).join(" ") + "\0" + old;
      if (seen.has(t)) {
        const q = seen.get(t);
        if (old && !asof) { if (q.died && !p.died) { out[out.indexOf(q)] = p; seen.set(t, p); } } else q.also.push(p);
      } else if (out.length < k) { seen.set(t, p); out.push(p); }
    }
    return out;
  }
  function status(p, asof) {
    if (asof && (p.flag === "live" || p.flag === "amended")) return "In force on " + asof;
    if (p.died) return (p.next ? "Replaced " : "Removed ") + p.ddate;
    return { example: "Example, not a real ruling", template: "Blank, not filled in", superseded: "Superseded by " + p.by, amended: "Current, partly replaced by " + p.by }[p.flag] || "Current";
  }
  const older = p => { const o = []; let q = byId.get(p.prev); while (q && o.length < 3 && !o.includes(q)) { o.push(q); q = byId.get(q.prev); } return o; };
  const flat = s => s.toLowerCase().replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/[*_`>#|]/g, " ").split(/\s+/).join(" ").trim();
  // Is this quote really in that file? Joined per section, since a sentence may run over two passages.
  function check(path, quote, asof) {
    const want = flat(quote); if (want.length < 6) return null;
    const ps = R.filter(p => p.path === path && (asof ? p.bdate <= asof && !(p.ddate && p.ddate <= asof) : true) && (flat(p.text).includes(want) || flat(p.trail).includes(want)));
    return ps.sort((a, b) => (a.died ? 1 : 0) - (b.died ? 1 : 0))[0] || null;
  }
  // the line of the file where the quote begins
  function lineOf(p, quote) {
    const ls = p.text.split("\n"), want = flat(quote); let i = 0;
    while (i + 1 < ls.length && flat(ls.slice(i + 1).join("\n")).includes(want)) i++;
    return p.l0 + i;
  }
  return { lineOf, load, search, status, older, check, terms, get: id => byId.get(id), get rows() { return R; } };
})();
if (typeof module !== "undefined") module.exports = HQ;
