/* Mycel: världsgenerator och rena spelregler utan DOM (körs även under node för tester). Inga externa resurser. */
(function (root) {
  "use strict";

  function hashStr(s) {
    var h = 1779033703 ^ s.length;
    for (var i = 0; i < s.length; i++) {
      h = Math.imul(h ^ s.charCodeAt(i), 3432918353);
      h = (h << 13) | (h >>> 19);
    }
    h = Math.imul(h ^ (h >>> 16), 2246822507);
    h = Math.imul(h ^ (h >>> 13), 3266489909);
    return (h ^ (h >>> 16)) >>> 0;
  }

  function mulberry32(a) {
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // Jordens yta i canvas-koordinater (HUD-bandet nederst ligger utanför).
  var WORLD = { w: 960, top: 170, bottom: 650 };
  var SPEED = 60, MOLE_SPEED = 35, WORM_SPEED = 12, MOLE_R = 10, PICKUP_R = 12, WORM_R = 26, FORK_DEG = 35, STUB = 10, NODE_STEP = 8;
  var POINTS = { drop: 100, leaf: 250, worm: 500 }, LEVEL_TARGET = 10000, NET_CLEAR = 40;

  // Antal skott (tips) som är tillåtna utifrån poängen i den här nivån.
  function maxShoots(levelScore) { return levelScore >= 500 ? 4 : levelScore >= 250 ? 3 : levelScore >= 100 ? 2 : 1; }
  // Mullvadar finns först från nivå 5: 1 där, sedan +1 var 2:a nivå, högst 4.
  // mullvadar från nivå 1: en till att börja med, +1 var 3:e nivå, högst 4
  function moleCount(L) { return Math.min(4, 1 + Math.floor((L - 1) / 3)); }
  // långsamma i början, snabbare för varje nivå: 14 px/s på nivå 1, +4 per nivå, högst 60
  function moleSpeed(L) { return Math.min(60, 14 + 4 * (L - 1)); }

  function params(L) {
    return { clusters: Math.min(18, 6 + 2 * L), resources: Math.max(60, 90 - 3 * L), moles: moleCount(L), maxWorms: L < 3 ? 2 : 3 };
  }

  // ---------- geometri ----------
  function inStone(stones, x, y, infl) {
    for (var i = 0; i < stones.length; i++) {
      var s = stones[i], a = (x - s.x) / (s.rx + infl), b = (y - s.y) / (s.ry + infl);
      if (a * a + b * b < 1) return true;
    }
    return false;
  }
  function segDist(px, py, ax, ay, bx, by) {
    var dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy, t = l2 ? ((px - ax) * dx + (py - ay) * dy) / l2 : 0;
    t = Math.max(0, Math.min(1, t));
    var qx = ax + t * dx, qy = ay + t * dy;
    return { d: Math.hypot(px - qx, py - qy), t: t, x: qx, y: qy };
  }
  function nearNet(edges, x, y, dist) {
    for (var i = 0; i < edges.length; i++) {
      var e = edges[i];
      if (segDist(x, y, e[0], e[1], e[2], e[3]).d < dist) return true;
    }
    return false;
  }

  // Ny plats för en resurs eller mask: i jorden, inte i en sten, minst `minNet` px från alla trådar (edges = [x1,y1,x2,y2]).
  function spawnSpot(rng, stones, edges, minNet) {
    for (var t = 0; t < 40; t++) {
      var x = 20 + rng() * (WORLD.w - 40), y = WORLD.top + 20 + rng() * (WORLD.bottom - WORLD.top - 40);
      if (inStone(stones, x, y, 10)) continue;
      if (edges && nearNet(edges, x, y, minNet === undefined ? NET_CLEAR : minNet)) continue;
      return { x: Math.round(x), y: Math.round(y) };
    }
    return null;
  }

  // ---------- regler (rena funktioner) ----------
  // Förgrening: spetsen delas i två nya spetsar, +-35 grader, 10 px från gaffelpunkten. Vänster först.
  function fork(tip) {
    var r = FORK_DEG * Math.PI / 180, out = [];
    [-r, r].forEach(function (da) {
      var a = tip.a + da;
      out.push({ x: tip.x + Math.cos(a) * STUB, y: tip.y + Math.sin(a) * STUB, a: a });
    });
    return out;
  }

  // Nätet är ett träd: parent[i] = föräldranod (-1 för roten). Klipps sträckan mellan nod i och dess förälder
  // vissnar hela grenen under i. Returnerar de levande noderna som vissnar (inklusive i).
  function witherAfterCut(parent, alive, cutIdx) {
    var out = [];
    for (var i = 0; i < parent.length; i++) {
      if (!alive[i]) continue;
      for (var j = i, guard = 0; j >= 0 && guard < parent.length + 1; j = parent[j], guard++) {
        if (j === cutIdx) { out.push(i); break; }
      }
    }
    return out;
  }

  // Slumpvandring med mjuka riktningsändringar. m = { x, y, a }. Studsar mot stenar och kanter. Returnerar m.
  function wander(m, dt, speed, stones, rng, radius) {
    m.a += (rng() - 0.5) * 4 * dt;
    var nx = m.x + Math.cos(m.a) * speed * dt, ny = m.y + Math.sin(m.a) * speed * dt, r = radius || 10;
    if (nx < 20 || nx > WORLD.w - 20 || ny < WORLD.top + 16 || ny > WORLD.bottom - 16 || inStone(stones, nx, ny, r)) {
      m.a += Math.PI * (0.6 + rng() * 0.8);
      return m;
    }
    m.x = nx; m.y = ny;
    return m;
  }

  function genLevel(runSeed, L) {
    var P = params(L), rng = mulberry32(hashStr(runSeed + "|" + L)), top = WORLD.top, bot = WORLD.bottom;
    var rr = function (a, b) { return a + rng() * (b - a); }, ri = function (n) { return Math.floor(rng() * n); };
    var root = { x: 70, y: top + 6 };
    var lv = { seed: runSeed, level: L, root: root, stones: [], res: [], moles: [], resCount: P.resources, maxWorms: P.maxWorms, target: LEVEL_TARGET };
    var i, k;
    for (var c = 0; c < P.clusters; c++) {
      var ccx = rr(130, 940), ccy = rr(top + 40, bot - 30), n = 1 + ri(3);
      for (k = 0; k < n; k++) {
        var s = { x: Math.round(ccx + rr(-22, 22)), y: Math.round(ccy + rr(-16, 16)), rx: Math.round(rr(12, 28)), ry: Math.round(rr(9, 20)) };
        if (Math.hypot(s.x - root.x, s.y - root.y) < Math.max(s.rx, s.ry) + 70) continue;
        if (s.y + s.ry > bot - 4 || s.y - s.ry < top + 4) continue;
        lv.stones.push(s);
      }
    }
    for (i = 0; i < P.resources * 4 && lv.res.length < P.resources; i++) {
      var x = rr(20, WORLD.w - 20), y = rr(top + 20, bot - 20);
      if (inStone(lv.stones, x, y, 10) || Math.hypot(x - root.x, y - root.y) < 40) continue;
      lv.res.push({ x: Math.round(x), y: Math.round(y), t: rng() < 0.6 ? "drop" : "leaf" });
    }
    for (i = 0; i < P.moles; i++) {
      for (var t = 0; t < 30; t++) {
        var mx = rr(60, WORLD.w - 60), my = rr(top + 30, bot - 30);
        if (inStone(lv.stones, mx, my, 16) || Math.hypot(mx - root.x, my - root.y) < 160) continue;
        lv.moles.push({ x: Math.round(mx), y: Math.round(my), a: rr(0, 6.283) });
        break;
      }
    }
    return lv;
  }

  var api = {
    hashStr: hashStr, mulberry32: mulberry32, params: params, genLevel: genLevel, maxShoots: maxShoots, moleCount: moleCount, moleSpeed: moleSpeed,
    fork: fork, witherAfterCut: witherAfterCut, wander: wander, spawnSpot: spawnSpot, nearNet: nearNet,
    inStone: inStone, segDist: segDist,
    WORLD: WORLD, SPEED: SPEED, MOLE_SPEED: MOLE_SPEED, WORM_SPEED: WORM_SPEED, MOLE_R: MOLE_R, PICKUP_R: PICKUP_R, WORM_R: WORM_R,
    FORK_DEG: FORK_DEG, NODE_STEP: NODE_STEP, POINTS: POINTS, LEVEL_TARGET: LEVEL_TARGET, NET_CLEAR: NET_CLEAR
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.MycelGen = api;
})(typeof window !== "undefined" ? window : this);
