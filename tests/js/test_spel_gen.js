// Körs med: node tests/js/test_spel_gen.js  (inga beroenden)
"use strict";
const path = require("path");
const assert = require("assert");
const G = require(path.join(__dirname, "..", "..", "dagag", "web", "static", "spel", "gen.js"));
const W = G.WORLD;

// --- generatorn: deterministisk, olika per seed, inga resurser i stenar ---
const seen = new Set();
for (let s = 0; s < 300; s++) {
  const seed = "T" + s;
  for (let L = 1; L <= 8; L++) {
    const lv = G.genLevel(seed, L);
    assert.ok(lv.res.length >= 60 && lv.res.length <= 90, `${seed} L${L}: antal resurser ${lv.res.length}`);
    const drops = lv.res.filter((r) => r.t === "drop").length;
    assert.ok(drops / lv.res.length > 0.3 && drops / lv.res.length < 0.85, "ca 60 % droppar");
    for (const r of lv.res) {
      assert.ok(!G.inStone(lv.stones, r.x, r.y, 0), `${seed} L${L}: resurs i sten`);
      assert.ok(r.x > 0 && r.x < W.w && r.y > W.top && r.y < W.bottom);
      assert.ok(Math.hypot(r.x - lv.root.x, r.y - lv.root.y) >= 39);
    }
    assert.ok(!G.inStone(lv.stones, lv.root.x, lv.root.y, 0), "sten på start");
    assert.strictEqual(lv.moles.length, G.moleCount(L));
    for (const m of lv.moles) assert.ok(!G.inStone(lv.stones, m.x, m.y, 0) && Math.hypot(m.x - lv.root.x, m.y - lv.root.y) >= 160);
    if (L === 1) seen.add(JSON.stringify(lv));
    if (s < 20) assert.strictEqual(JSON.stringify(G.genLevel(seed, L)), JSON.stringify(lv), "inte deterministisk");
  }
}
assert.strictEqual(seen.size, 300, "olika seeds ska ge olika banor");

// --- max antal skott efter poäng i nivån ---
[[0, 1], [99, 1], [100, 2], [249, 2], [250, 3], [499, 3], [500, 4], [9999, 4]].forEach(([sc, n]) => assert.strictEqual(G.maxShoots(sc), n, "maxShoots " + sc));

// --- mullvadar från nivå 1, +1 var 3:e nivå, högst 4; långsamma först och snabbare per nivå ---
assert.deepStrictEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 20].map(G.moleCount), [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4]);
assert.deepStrictEqual([1, 2, 5, 10, 13, 20].map(G.moleSpeed), [14, 18, 30, 50, 60, 60]);
assert.strictEqual(G.params(1).moles, 1);

// --- ny plats får aldrig ligga i en sten eller närmare än 40 px från nätet ---
const lv0 = G.genLevel("SPOT", 6), rng = G.mulberry32(5);
for (let trial = 0; trial < 200; trial++) {
  const edges = [];
  let x = 70, y = W.top + 6;
  for (let k = 0; k < 60; k++) { const nx = x + (rng() - 0.3) * 30, ny = y + rng() * 14; edges.push([x, y, nx, ny]); x = nx; y = ny; }
  for (let k = 0; k < 20; k++) {
    const sp = G.spawnSpot(rng, lv0.stones, edges, 40);
    if (!sp) continue;
    assert.ok(!G.inStone(lv0.stones, sp.x, sp.y, 0), "plats i sten");
    assert.ok(edges.every((e) => G.segDist(sp.x, sp.y, e[0], e[1], e[2], e[3]).d >= 40), "plats nära nätet");
    assert.ok(sp.x > 0 && sp.x < W.w && sp.y > W.top && sp.y < W.bottom);
  }
}

// --- mullvad/mask: slumpvandring håller sig i jorden och utanför stenar ---
const m = { x: 400, y: 400, a: 0 }, wr = G.mulberry32(9);
for (let i = 0; i < 5000; i++) {
  G.wander(m, 0.05, G.MOLE_SPEED, lv0.stones, wr, G.MOLE_R);
  assert.ok(m.x >= 20 && m.x <= W.w - 20 && m.y >= W.top + 16 && m.y <= W.bottom - 16 && !G.inStone(lv0.stones, m.x, m.y, 0));
}

// --- klipp och vissning på en liten graf:  0 - 1 - 2 - 3,  1 - 4 - 5 ---
const parent = [-1, 0, 1, 2, 1, 4], alive = [true, true, true, true, true, true];
assert.deepStrictEqual(G.witherAfterCut(parent, alive, 2), [2, 3]);
assert.deepStrictEqual(G.witherAfterCut(parent, alive, 4), [4, 5]);
assert.deepStrictEqual(G.witherAfterCut(parent, alive, 1), [1, 2, 3, 4, 5]);
assert.deepStrictEqual(G.witherAfterCut(parent, [true, true, false, false, true, true], 1), [1, 4, 5]);

// --- förgrening: två spetsar, +-35 grader, 10 px från gaffelpunkten, vänster först ---
const tip = { x: 100, y: 200, a: 1.2 };
const [l, r] = G.fork(tip);
const deg = (k) => Math.atan2(k.y - tip.y, k.x - tip.x) * 180 / Math.PI;
assert.ok(Math.abs(l.a - (tip.a - 35 * Math.PI / 180)) < 1e-9 && Math.abs(r.a - (tip.a + 35 * Math.PI / 180)) < 1e-9);
assert.ok(Math.abs(deg(r) - deg(l) - 70) < 1e-6);
assert.ok(Math.abs(Math.hypot(l.x - tip.x, l.y - tip.y) - 10) < 1e-9);

assert.deepStrictEqual([G.POINTS.drop, G.POINTS.leaf, G.POINTS.worm, G.LEVEL_TARGET], [100, 250, 500, 10000]);
console.log("ok: 2400 nivåer");
