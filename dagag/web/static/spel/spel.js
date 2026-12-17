/* Mycel – ett spel på D.A.G.A.G. Canvas 2D, inga ramverk, inga bilder, inga externa resurser. */
(function () {
  "use strict";
  var G = window.MycelGen, WD = G.WORLD;
  var W = 960, H = 720, HUD_B = 70, GY = WD.top, GY2 = WD.bottom;
  var C = { bg: "#020c04", d1: "#0a2f12", d2: "#155e22", g: "#2bd146", b: "#41ff5a", h: "#b8ffc0", red: "#ff5c4d" };
  var qs = new URLSearchParams(location.search);
  var DEBUG = qs.get("debug") === "1";
  var RM = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var cv = document.getElementById("c"), ctx = cv.getContext("2d");
  var crt = document.getElementById("crt");
  var FONT = "VT323, monospace";
  var TURN = 150 * Math.PI / 180;   // styrfart, rad/s
  var MAXTIPS = 12;

  // ---------- sprites (små pixelmatriser) ----------
  function sprite(rows, pal) {
    var c = document.createElement("canvas"); c.width = rows[0].length; c.height = rows.length;
    var x = c.getContext("2d");
    for (var y = 0; y < rows.length; y++) for (var i = 0; i < rows[y].length; i++) {
      var ch = rows[y][i];
      if (ch !== ".") { x.fillStyle = pal[ch]; x.fillRect(i, y, 1, 1); }
    }
    return c;
  }
  var PAL = { k: C.d2, d: C.g, g: C.b, h: C.h };
  var SP = {
    leaf: sprite(["....kkk.", "..kkdddk", ".kdddhdk", ".kddhddk", "kdddddk.", "kddddk..", "kdkkk...", "k......."], PAL),
    drop: sprite(["...hh...", "..hhhh..", "..hhhh..", ".hhhghh.", ".hhghhh.", ".hhhhgh.", "..hgggh.", "...gg..."], PAL),
    mole: sprite(["...oooooo...", "..oggggggo..", ".ogggggggggo", ".oggggggeggr", ".ogggggggggo", "..oggghhggo.", "..hh.oggo.hh"],
      { o: C.bg, g: C.g, e: C.bg, r: C.red, h: C.h }),
    heart: sprite([".hh.hh.", "hhhhhhh", "hhhhhhh", ".hhhhh.", "..hhh..", "...h..."], { h: C.b }),
    heartLow: sprite([".hh.hh.", "hhhhhhh", "hhhhhhh", ".hhhhh.", "..hhh..", "...h..."], { h: C.red })
  };

  // ---------- Lumi: ritad av användaren (kroppen), ben och studs från tools/make_lumi_walk.py: 8 rutor à 96 x 108 px ----------
  var LUMI = new Image();
  LUMI.src = "/spel/static/lumi-walk.png";
  var WALK_N = 8, WALK_MS = 110, WALK_V = 0.08, WALK_MAX = 3600;   // ben med kängor (häl) från tools/make_lumi_walk.py
  var FW = 96, FH = 108, HIDE = Math.round(FH * 0.3);   // så mycket av benen göms bakom jorden i spel
  // o: { x, feet, frame 0-7, t, s (skala), dx, jump, squash, alpha, grey }
  function drawLumi(o) {
    if (!LUMI.complete || !LUMI.naturalWidth) return;
    var s = o.s || 1, dw = FW * s, dh = Math.round(FH * s * (o.squash || 1));
    ctx.save();
    ctx.globalAlpha = o.alpha === undefined ? 1 : o.alpha;
    if (o.grey && "filter" in ctx) ctx.filter = "grayscale(1)";
    ctx.drawImage(LUMI, (o.frame || 0) * FW, 0, FW, FH, Math.round(o.x - dw / 2 + (o.dx || 0)), Math.round(o.feet - dh - (o.jump || 0)), dw, dh);
    ctx.restore();
  }

  // ---------- spelstate ----------
  var S = {
    mode: "title", runSeed: "", level: 1, score: 0, scoreStart: 0, lv: null,
    nodes: [], tips: [], ai: 0, maxD: 1, worldT: 0, levelScore: 0, shootCap: 1, res: [], moles: [], worms: [], respawn: [], nextWorm: 8, rng: null, popups: [], withering: [], fx: [], postedScore: -1,
    pose: "idle", poseUntil: 0, poseT0: 0, toast: "", toastUntil: 0, bump: null, win: null, slide: null, best: null,
    forest: null, soil: null, hover: null, hl: null, parts: [], idle: true
  };
  var keys = { up: false, left: false, right: false };
  var muted = true, AC = null, now = 0, lastT = 0;

  function randSeed() {
    var a = "ABCDEFGHJKMNPQRSTUVWXYZ23456789", s = "";
    for (var i = 0; i < 6; i++) s += a[Math.floor(Math.random() * a.length)];
    return s;
  }
  function cleanSeed(s) { return (s || "").replace(/[^A-Za-z0-9-]/g, "").slice(0, 24); }
  function toast(t, ms) { S.toast = t; S.toastUntil = now + (ms || 1600); }
  function setPose(p, ms) { S.pose = p; S.poseT0 = now; S.poseUntil = now + (RM ? ms * 0.6 : ms); }

  // ---------- ljud ----------
  function tone(f, d, type, vol, delay) {
    if (muted) return;
    try {
      if (!AC) AC = new (window.AudioContext || window.webkitAudioContext)();
      if (AC.state === "suspended") AC.resume();
      var t0 = AC.currentTime + (delay || 0), o = AC.createOscillator(), g = AC.createGain();
      o.type = type || "square"; o.frequency.setValueAtTime(f, t0);
      g.gain.setValueAtTime(vol || 0.05, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
      o.connect(g); g.connect(AC.destination); o.start(t0); o.stop(t0 + d + 0.02);
    } catch (e) { muted = true; }
  }
  var lastTick = 0;
  var SFX = {
    grow: function () { if (now - lastTick > 90) { lastTick = now; tone(150 + Math.random() * 40, 0.035, "square", 0.03); } },
    no: function () { tone(80, 0.07, "square", 0.05); },
    blip: function () { tone(880, 0.05, "triangle", 0.06); tone(1175, 0.06, "triangle", 0.05, 0.04); },
    fork: function () { tone(330, 0.06, "square", 0.05); tone(495, 0.08, "square", 0.05, 0.06); tone(660, 0.1, "square", 0.05, 0.12); },
    leaf: function () { tone(660, 0.07, "square", 0.05); tone(990, 0.12, "square", 0.05, 0.07); },
    drop: function () { tone(520, 0.06, "triangle", 0.09); tone(780, 0.14, "triangle", 0.09, 0.06); },
    bite: function () { tone(150, 0.07, "square", 0.07); tone(110, 0.07, "square", 0.07, 0.07); tone(80, 0.12, "square", 0.07, 0.14); },
    win: function () { [523, 659, 784, 1047, 1319].forEach(function (f, i) { tone(f, 0.18, "triangle", 0.1, i * 0.11); }); },
    worm: function () { tone(440, 0.06, "square", 0.06); tone(660, 0.06, "square", 0.06, 0.06); tone(880, 0.06, "square", 0.06, 0.12); tone(1320, 0.14, "square", 0.06, 0.18); }
  };

  // ---------- bakgrund ----------
  function mk(w, h) { var c = document.createElement("canvas"); c.width = w; c.height = h; return c; }
  var fctx = null;
  function pine(x, y, h, px, col, shade) {
    var f = fctx; f.fillStyle = col; f.fillRect(x - px, y - px * 4, px * 2, px * 4);
    var layers = Math.max(3, Math.floor(h / (px * 3)));
    for (var i = 0; i < layers; i++) {
      var ly = y - px * 4 - i * px * 3, w = (layers - i) * px * 2 + px * 2;
      f.fillStyle = col; f.fillRect(x - w / 2, ly - px * 3, w, px * 3);
      f.fillStyle = shade; f.fillRect(x - w / 2, ly - px, w, px);
    }
  }
  function oak(x, y, h, px, col, shade) {
    var f = fctx; f.fillStyle = col; f.fillRect(x - px, y - h * 0.5, px * 2, h * 0.5);
    var r = Math.floor(h * 0.3 / px), cyy = y - h * 0.62;
    for (var j = -r; j <= r; j++) {
      var half = Math.floor(Math.sqrt(r * r - j * j)) * px + px;
      f.fillStyle = col; f.fillRect(x - half, cyy + j * px, half * 2, px);
      if (j > r / 3) { f.fillStyle = shade; f.fillRect(x - half, cyy + j * px, half * 2, px); }
    }
  }
  function buildForest(lv) {
    var rng = G.mulberry32(G.hashStr(lv.seed + "|forest|" + lv.level)), px = 4, x, y;
    var c = mk(W, GY), f = c.getContext("2d");
    fctx = f;
    f.fillStyle = C.bg; f.fillRect(0, 0, W, GY);
    for (y = 0; y < GY; y += px) for (x = 0; x < W; x += px) {
      if (rng() < Math.pow(y / GY, 2.2) * 0.42) { f.fillStyle = C.d1; f.fillRect(x, y, px, px); }
    }
    for (x = -20; x < W + 20; x += 34 + Math.floor(rng() * 40)) (rng() < 0.7 ? pine : oak)(x, GY, GY * (0.45 + rng() * 0.3), px, C.d1, C.d1);
    for (x = 10; x < W; x += 90 + Math.floor(rng() * 90)) (rng() < 0.55 ? pine : oak)(x, GY, GY * (0.55 + rng() * 0.35), px, C.d2, C.d1);
    for (x = 0; x < W; x += 28 + Math.floor(rng() * 50)) {                 // ormbunkar
      var dir = rng() < 0.5 ? -1 : 1, fx = x, fy = GY - 4;
      for (var t = 0; t < 9; t++) {
        fx += dir * px; if (t < 5) fy -= px;
        f.fillStyle = C.g; f.fillRect(fx, fy, px, px);
        if (t > 0 && t < 8) { f.fillStyle = C.d2; f.fillRect(fx, fy + px, px, px); f.fillRect(fx - dir * px, fy - px, px, px); }
      }
    }
    for (x = 0; x < W; x += 4) {                                           // gräslinjen
      var gh = 4 + Math.floor(rng() * 3) * 4 * (rng() < 0.35 ? 1 : 0);
      f.fillStyle = rng() < 0.5 ? C.g : C.d2; f.fillRect(x, GY - gh, 4, gh);
    }
    S.forest = c;
    S.parts = [];
    for (var i = 0; i < 34; i++) S.parts.push({ x: rng() * W, y: rng() * GY * 0.9, a: 6 + rng() * 14, f: 0.0004 + rng() * 0.0008, p: rng() * 6.28, big: rng() < 0.25 });
  }

  function buildSoil(lv) {
    var rng = G.mulberry32(G.hashStr(lv.seed + "|soil|" + lv.level)), h = GY2 - GY, c = mk(W, h), f = c.getContext("2d"), x, y, i;
    f.fillStyle = C.d1; f.fillRect(0, 0, W, h);
    for (y = 0; y < h; y += 2) for (x = 0; x < W; x += 2) {
      var v = rng(), depth = y / h;
      if (v < 0.1 + depth * 0.2) { f.fillStyle = C.bg; f.fillRect(x, y, 2, 2); }
      else if (v > 0.93 - (1 - depth) * 0.08) { f.fillStyle = C.d2; f.fillRect(x, y, 2, 2); }
    }
    for (i = 0; i < 110; i++) {                                           // stenkross
      var px = Math.floor(rng() * W), py = Math.floor(rng() * h);
      f.fillStyle = C.bg; f.fillRect(px - 2, py - 2, 8, 6); f.fillStyle = C.d2; f.fillRect(px, py, 4, 2);
      f.fillStyle = C.g; f.globalAlpha = 0.5; f.fillRect(px, py, 2, 2); f.globalAlpha = 1;
    }
    // stenar: oregelbundna klumpar som union av ellipser, ritade på ett 4 px-raster
    var Q = 4, mw = W / Q, mh = h / Q, mask = new Uint8Array(mw * mh), st = lv.stones;
    for (i = 0; i < st.length; i++) {
      var s = st[i];
      for (var gy = Math.max(0, Math.floor((s.y - GY - s.ry) / Q)); gy <= Math.min(mh - 1, Math.ceil((s.y - GY + s.ry) / Q)); gy++) {
        for (var gx = Math.max(0, Math.floor((s.x - s.rx) / Q)); gx <= Math.min(mw - 1, Math.ceil((s.x + s.rx) / Q)); gx++) {
          var a = (gx * Q + 2 - s.x) / s.rx, b = (gy * Q + 2 - (s.y - GY)) / s.ry;
          if (a * a + b * b < 1) mask[gy * mw + gx] = 1;
        }
      }
    }
    function m(gx, gy) { return gx >= 0 && gy >= 0 && gx < mw && gy < mh && mask[gy * mw + gx]; }
    for (var yy = 0; yy < mh; yy++) for (var xx = 0; xx < mw; xx++) {
      if (!mask[yy * mw + xx]) continue;
      var col = C.d2;
      if (!m(xx, yy - 1) || !m(xx - 1, yy)) col = C.g;
      else if (!m(xx, yy + 1) || !m(xx + 1, yy)) col = C.bg;
      else if (rng() < 0.08) col = C.d1;
      f.fillStyle = col; f.fillRect(xx * Q, yy * Q, Q, Q);
    }
    for (x = 0; x < W; x += 4) {                                          // gräskant överst i jorden
      f.fillStyle = rng() < 0.5 ? C.g : C.d2; f.fillRect(x, 0, 4, 4 + (rng() < 0.3 ? 4 : 0));
    }
    S.soil = c;
  }

  // ---------- nivå och nät ----------
  function setupLevel(L, resetScore) {
    S.level = L;
    if (resetScore) S.scoreStart = S.score;
    var lv = G.genLevel(S.runSeed, L);
    S.lv = lv; S.worldT = 0; S.levelScore = 0; S.shootCap = 1; S.popups = []; S.worms = []; S.respawn = [];
    S.rng = G.mulberry32(G.hashStr(lv.seed + "|play|" + lv.level)); S.nextWorm = 6 + S.rng() * 6;
    S.nodes = [{ x: lv.root.x, y: lv.root.y, p: -1, d: 0, alive: true }];
    S.tips = [{ node: 0, x: lv.root.x, y: lv.root.y, a: Math.PI / 2 }]; S.ai = 0; S.maxD = 1;
    S.res = lv.res.map(function (r) { return { x: r.x, y: r.y, t: r.t, born: -1e9 }; });
    S.moles = lv.moles.map(function (m) { return { x: m.x, y: m.y, a: m.a, cool: 0 }; });
    S.withering = []; S.fx = []; S.pose = "idle"; S.poseUntil = 0; S.win = null; S.bump = null;
    buildForest(lv); buildSoil(lv);
  }

  function addNode(x, y, p) {
    var n = S.nodes[p], d = n.d + Math.hypot(x - n.x, y - n.y);
    S.nodes.push({ x: x, y: y, p: p, d: d, alive: true });
    if (d > S.maxD) S.maxD = d;
    return S.nodes.length - 1;
  }
  function recomputeDist() {
    var N = S.nodes, kids = [], i, st = [0];
    for (i = 0; i < N.length; i++) kids.push([]);
    for (i = 1; i < N.length; i++) if (N[i].alive && N[i].p >= 0) kids[N[i].p].push(i);
    N[0].d = 0; S.maxD = 1;
    while (st.length) {
      var u = st.pop();
      kids[u].forEach(function (v) { N[v].d = N[u].d + Math.hypot(N[v].x - N[u].x, N[v].y - N[u].y); if (N[v].d > S.maxD) S.maxD = N[v].d; st.push(v); });
    }
  }

  function blockedPt(x, y) {
    return x < 6 || x > W - 6 || y < GY + 4 || y > GY2 - 4 || G.inStone(S.lv.stones, x, y, 3);
  }

  // Växer spetsen `dist` px framåt (gratis). Returnerar hur långt den kom.
  function growTip(tip, dist) {
    var moved = 0;
    while (dist > 0.001) {
      var st = Math.min(2, dist), nx = tip.x + Math.cos(tip.a) * st, ny = tip.y + Math.sin(tip.a) * st;
      if (blockedPt(nx, ny)) {
        if (!S.bump || now - S.bump.t > 400) { SFX.no(); toast("Sten i vägen. Styr undan", 900); }
        S.bump = { x: nx, y: ny, t: now };
        break;
      }
      tip.x = nx; tip.y = ny; moved += st; dist -= st;
      var pn = S.nodes[tip.node];
      if (Math.hypot(tip.x - pn.x, tip.y - pn.y) >= G.NODE_STEP) tip.node = addNode(tip.x, tip.y, tip.node);
    }
    return moved;
  }

  function edgeList() {
    var N = S.nodes, out = [];
    for (var i = 1; i < N.length; i++) if (N[i].alive) { var q = N[N[i].p]; out.push([N[i].x, N[i].y, q.x, q.y]); }
    return out;
  }

  // Världens klocka: går hela tiden under spelet (dtw = sekunder).
  function advanceWorld(dtw) {
    S.worldT += dtw;
    var lv = S.lv, i;
    // resurser fyller på sig själva efter några sekunder, aldrig nära nätet eller i stenar
    for (i = S.respawn.length - 1; i >= 0; i--) {
      if (S.respawn[i] > S.worldT || S.res.length >= lv.resCount) continue;
      var sp = G.spawnSpot(S.rng, lv.stones, edgeList(), G.NET_CLEAR);
      if (!sp) continue;
      S.respawn.splice(i, 1);
      S.res.push({ x: sp.x, y: sp.y, t: S.rng() < 0.6 ? "drop" : "leaf", born: now });
      S.fx.push({ x: sp.x, y: sp.y, t0: now, kind: "spark" });
    }
    // maskar dyker upp, kryper långsamt och gräver ner sig igen
    if (S.worldT >= S.nextWorm && S.worms.length < lv.maxWorms) {
      var wsp = G.spawnSpot(S.rng, lv.stones, edgeList(), 20);
      if (wsp) {
        S.worms.push({ x: wsp.x, y: wsp.y, a: S.rng() * 6.283, born: S.worldT, life: 10 + S.rng() * 5 });
        S.fx.push({ x: wsp.x, y: wsp.y, t0: now, kind: "spark" });
      }
      S.nextWorm = S.worldT + 6 + S.rng() * 6;
    }
    S.worms = S.worms.filter(function (w) { return S.worldT - w.born < w.life; });
    S.worms.forEach(function (w) { G.wander(w, dtw, G.WORM_SPEED, lv.stones, S.rng, 6); });
    // mullvadar vandrar slumpmässigt över hela jorden och biter av trådar
    S.moles.forEach(function (m) {
      G.wander(m, dtw, G.moleSpeed(S.level), lv.stones, S.rng, G.MOLE_R);
      m.cool = Math.max(0, m.cool - dtw);
      if (m.cool > 0) return;
      var N = S.nodes;
      for (var j = 1; j < N.length; j++) {
        if (!N[j].alive) continue;
        var q = N[N[j].p], sd = G.segDist(m.x, m.y, N[j].x, N[j].y, q.x, q.y);
        if (sd.d <= G.MOLE_R + 2) { m.cool = 0.7; cutEdge(j, sd.x, sd.y); break; }
      }
    });
  }

  function cutEdge(i, x, y) {
    var N = S.nodes, parent = N.map(function (n) { return n.p; }), alive = N.map(function (n) { return n.alive; });
    var gone = G.witherAfterCut(parent, alive, i), set = {}, edges = [];
    gone.forEach(function (j) { set[j] = 1; });
    gone.forEach(function (j) { var q = N[N[j].p]; edges.push([N[j].x, N[j].y, q.x, q.y, N[j].d]); });
    gone.forEach(function (j) { N[j].alive = false; });
    var cur = S.tips[S.ai];
    S.tips = S.tips.filter(function (t) { return !set[t.node]; });
    var regrow = !S.tips.length;
    if (regrow) S.tips = [{ node: 0, x: N[0].x, y: N[0].y, a: Math.PI / 2 }];
    var j = S.tips.indexOf(cur); S.ai = j >= 0 ? j : 0;
    S.withering.push({ t0: now, edges: edges });
    S.fx.push({ x: x, y: y, t0: now, kind: "bite" });
    recomputeDist();
    SFX.bite(); setPose("shocked", 1200); toast(regrow ? "Avbiten! Börja om från Lumi" : gone.length > 1 ? "Mullvad! Grenen vissnar" : "Mullvad! Tråden bits av", 2200);
  }

  function addScore(n, x, y) {
    S.score += n; S.levelScore += n;
    S.popups.push({ x: x, y: y, t0: now, text: "+" + n });
    var cap = G.maxShoots(S.levelScore);
    if (cap > S.shootCap) {
      S.shootCap = cap; toast("Nytt skott upplåst! (" + cap + ")", 2200); SFX.fork();
      var tp = S.tips[S.ai];
      if (tp) { S.fx.push({ x: tp.x, y: tp.y, t0: now, kind: "spark" }); S.fx.push({ x: S.lv.root.x, y: GY - 50, t0: now, kind: "spark" }); }
    }
  }

  function pickups() {
    S.tips.forEach(function (t) {
      for (var i = S.res.length - 1; i >= 0; i--) {
        var r = S.res[i];
        if (now - r.born < 400 || Math.hypot(r.x - t.x, r.y - t.y) > G.PICKUP_R) continue;
        S.res.splice(i, 1);
        S.respawn.push(S.worldT + 3 + S.rng() * 4);
        if (r.t === "leaf") SFX.leaf(); else SFX.drop();
        addScore(G.POINTS[r.t], r.x, r.y - 8);
        S.fx.push({ x: r.x, y: r.y, t0: now, kind: "spark" });
        setPose("happy", 1000);
      }
      for (i = S.worms.length - 1; i >= 0; i--) {
        var w = S.worms[i];
        if (Math.hypot(w.x - t.x, w.y - t.y) > G.WORM_R) continue;
        S.worms.splice(i, 1);
        SFX.worm(); addScore(G.POINTS.worm, w.x, w.y - 10);
        for (var b = 0; b < 3; b++) S.fx.push({ x: w.x + b * 4 - 4, y: w.y, t0: now, kind: "spark" });
        setPose("happy", 1200);
      }
    });
    // maskar: räcker att de nuddar nätet var som helst, inte bara en spets
    for (var wi = S.worms.length - 1; wi >= 0; wi--) {
      var ww = S.worms[wi], hit = false;
      for (var ni = 0; ni < S.nodes.length && !hit; ni++) {
        var nd = S.nodes[ni];
        if (nd.alive !== false && Math.abs(nd.x - ww.x) < G.WORM_R && Math.abs(nd.y - ww.y) < G.WORM_R && Math.hypot(nd.x - ww.x, nd.y - ww.y) <= G.WORM_R) hit = true;
      }
      if (!hit) continue;
      S.worms.splice(wi, 1);
      SFX.worm(); addScore(G.POINTS.worm, ww.x, ww.y - 10);
      for (var bb = 0; bb < 3; bb++) S.fx.push({ x: ww.x + bb * 4 - 4, y: ww.y, t0: now, kind: "spark" });
      setPose("happy", 1200);
    }
  }

  // ---------- handlingar ----------
  function newRun(seed) {
    postRun(S.level - 1);
    S.runSeed = seed || randSeed(); S.score = 0; S.scoreStart = 0; S.postedScore = -1;
    try { history.replaceState(null, "", "?seed=" + S.runSeed + (DEBUG ? "&debug=1" : "")); } catch (e) { /* ignoreras */ }
    setupLevel(1, true);
  }
  function start() { newRun(S.runSeed); S.mode = "play"; pulse(); }
  // Medan någon spelar: en puls var 5:e s, så visar Pins lampa och micro:bit att spelet pågår (micro:biten rullar Konami-koden).
  function pulse() {
    if (S.mode !== "play" || document.visibilityState !== "visible") return;
    fetch("/spel/active", { method: "POST", headers: { "X-Dagag": "1" } }).catch(function () {});
  }
  setInterval(pulse, 5000);
  function restartLevel() { postRun(S.level - 1); S.score = S.scoreStart; setupLevel(S.level, false); S.mode = "play"; toast("Samma bana igen", 1000); }
  // Rekordet skickas när en nivå är klar och när man startar om (N/R). Fel ignoreras tyst.
  function postRun(levels) {
    if (S.score <= 0 || S.score === S.postedScore) return;
    S.postedScore = S.score;
    postBest({ levels: Math.max(0, levels), score: Math.min(10000000, S.score), seed: S.runSeed });
  }

  function denied() { SFX.no(); toast("Fler skott vid 100/250/500 poäng", 1800); }

  function expand() {
    if (S.mode !== "play") return;
    if (S.tips.length >= G.maxShoots(S.levelScore)) return denied();
    var tip = S.tips[S.ai], hub = tip.node;
    if (Math.hypot(tip.x - S.nodes[hub].x, tip.y - S.nodes[hub].y) > 0.5) hub = addNode(tip.x, tip.y, hub);
    var kids = G.fork(tip), tips = kids.map(function (k) {
      var ok = !blockedPt(k.x, k.y);
      return ok ? { node: addNode(k.x, k.y, hub), x: k.x, y: k.y, a: k.a } : { node: hub, x: tip.x, y: tip.y, a: k.a };
    });
    S.tips.splice(S.ai, 1, tips[0], tips[1]);   // vänster gren blir aktiv, höger kommer direkt efter
    S.fx.push({ x: tip.x, y: tip.y, t0: now, kind: "spark" });
    SFX.fork(); toast("Förgrening! Tab byter spets");
  }

  function selectTip(i) {
    if (S.mode !== "play" || i < 0 || i >= S.tips.length) return;
    S.ai = i; S.hl = { node: S.tips[i].node, t0: now }; SFX.blip();
  }
  function cycleTip() {
    if (S.mode !== "play") return;
    if (S.tips.length < 2) return toast("Bara en spets. E förgrenar, eller klicka på nätet");
    selectTip((S.ai + 1) % S.tips.length);
  }
  // Vad ligger under pekaren? En spets (inom 14 px) väljs gratis, en sträcka (inom 8 px) ger en ny gren.
  function hit(x, y) {
    var N = S.nodes, i, bi = -1, bd = 14, best = null;
    for (i = 0; i < S.tips.length; i++) { var d = Math.hypot(S.tips[i].x - x, S.tips[i].y - y); if (d < bd) { bd = d; bi = i; } }
    if (bi >= 0) return { k: "tip", i: bi };
    for (i = 1; i < N.length; i++) {
      if (!N[i].alive) continue;
      var q = N[N[i].p], sd = G.segDist(x, y, N[i].x, N[i].y, q.x, q.y);
      if (sd.d <= 8 && (!best || sd.d < best.sd.d)) best = { i: i, sd: sd };
    }
    return best ? { k: "seg", best: best } : null;
  }

  // Klick: på en spets = välj den; på nätet = ny spets där (om fler skott är upplåsta).
  function clickNet(x, y) {
    if (S.mode !== "play") return;
    var N = S.nodes, h = hit(x, y);
    if (!h) return;
    if (h.k === "tip") return selectTip(h.i);
    var best = h.best;
    if (S.tips.length >= G.maxShoots(S.levelScore)) return denied();
    var i2 = best.i, par = N[i2].p, px = best.sd.x, py = best.sd.y, node;
    if (Math.hypot(px - N[i2].x, py - N[i2].y) < 3) node = i2;
    else if (Math.hypot(px - N[par].x, py - N[par].y) < 3) node = par;
    else {
      node = N.length; N.push({ x: px, y: py, p: par, d: 0, alive: true }); N[i2].p = node; recomputeDist();
    }
    var segA = Math.atan2(N[i2].y - N[par].y, N[i2].x - N[par].x), na = segA + Math.PI / 2;
    if ((x - px) * Math.cos(na) + (y - py) * Math.sin(na) < 0) na += Math.PI;
    var hx = px + Math.cos(na) * 10, hy = py + Math.sin(na) * 10;
    var tip = blockedPt(hx, hy) ? { node: node, x: px, y: py, a: na } : { node: addNode(hx, hy, node), x: hx, y: hy, a: na };
    S.tips.push(tip); S.ai = S.tips.length - 1; S.hl = { node: tip.node, t0: now };
    S.fx.push({ x: px, y: py, t0: now, kind: "spark" });
    SFX.fork(); toast("Ny gren");
  }

  function startWin() {
    S.mode = "win";
    S.win = { t0: now, phase: 1, gain: S.levelScore, x0: S.lv.root.x, d0: S.maxD };
    setPose("happy", 1500);
    SFX.win();
    postRun(S.level);
  }
  function nextLevel() {
    var snap = mk(W, H); snap.getContext("2d").drawImage(cv, 0, 0);
    setupLevel(S.level + 1, true);
    S.slide = { t0: now, snap: snap }; S.mode = "slide";
  }
  // Styrning som en ratt: → svänger medurs och ← moturs, så länge du håller in. Inget stopp, du kan gå hela varv.
  function steer() {
    return (keys.right ? 1 : 0) - (keys.left ? 1 : 0);
  }

  function update(dt) {
    if (S.mode !== "play") { S.idle = true; return; }
    var tip = S.tips[S.ai];
    var turn = steer();
    if (turn) tip.a = (tip.a + turn * TURN * dt) % (2 * Math.PI);
    var grown = keys.up ? growTip(tip, G.SPEED * dt) : 0;
    S.idle = false;   // maskar och mullvadar rör sig hela tiden, även när du står still
    if (grown > 0) SFX.grow();
    advanceWorld(Math.min(dt, 0.1));
    pickups();
    if (S.levelScore >= G.LEVEL_TARGET) startWin();
  }

  // ---------- rekord ----------
  function loadBest() {
    fetch("/spel/highscore", { cache: "no-store" }).then(function (r) { return r.json(); })
      .then(function (j) { S.best = j && j.best ? j.best : null; }).catch(function () { /* tyst */ });
  }
  function postBest(body) {
    fetch("/spel/highscore", { method: "POST", headers: { "Content-Type": "application/json", "X-Dagag": "1" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json(); })
      .then(function (j) { if (j && j.best) S.best = j.best; }).catch(function () { /* tyst */ });
  }

  // ---------- indata ----------
  function keyName(k) {
    return k === "ArrowUp" || k === "w" || k === "W" ? "up" : k === "ArrowLeft" || k === "a" || k === "A" ? "left"
      : k === "ArrowRight" || k === "d" || k === "D" ? "right" : null;
  }
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    var k = e.key, kn = keyName(k);
    if (k.indexOf("Arrow") === 0 || k === " " || k === "Tab") e.preventDefault();
    if (kn) { keys[kn] = true; return; }
    if (k === "m" || k === "M") { muted = !muted; if (!muted) SFX.leaf(); return; }
    if (S.mode === "title") { if (k === "Enter") start(); else if (k === "n" || k === "N") { S.runSeed = randSeed(); setupLevel(1, true); } return; }
    if (k === "n" || k === "N") { newRun(randSeed()); S.mode = "play"; return; }
    if (k >= "1" && k <= "9" && k.length === 1) { selectTip(+k - 1); return; }
    if (k === "r" || k === "R") { if (S.mode === "play") restartLevel(); return; }
    if (k === " " || k === "e" || k === "E") { if (!e.repeat) expand(); }
    else if (k === "Tab") { if (!e.repeat) cycleTip(); }
  });
  document.addEventListener("keyup", function (e) { var kn = keyName(e.key); if (kn) keys[kn] = false; });
  window.addEventListener("blur", function () { keys.up = keys.left = keys.right = false; });
  function mouseXY(e) {
    var rect = cv.getBoundingClientRect();
    return { x: (e.clientX - rect.left) * W / rect.width, y: (e.clientY - rect.top) * H / rect.height };
  }
  cv.addEventListener("mousemove", function (e) { S.hover = mouseXY(e); });
  cv.addEventListener("mouseleave", function () { S.hover = null; });
  cv.addEventListener("click", function (e) {
    var m = mouseXY(e), x = m.x, y = m.y;
    if (S.mode === "title") return start();
    clickNet(x, y);
  });
  function fit() {
    var s = Math.min(innerWidth / W, innerHeight / H);
    crt.style.width = Math.floor(W * s) + "px"; crt.style.height = Math.floor(H * s) + "px";
  }
  window.addEventListener("resize", fit); fit();

  // ---------- ritning ----------
  function T(str, x, y, size, col, align, glow) {
    ctx.font = size + "px " + FONT; ctx.fillStyle = col; ctx.textAlign = align || "left"; ctx.textBaseline = "top";
    if (glow) { ctx.shadowColor = C.b; ctx.shadowBlur = glow; }
    ctx.fillText(str, x, y);
    ctx.shadowBlur = 0;
  }
  function sprDraw(spr, x, y, w, h, flip) {
    if (flip) { ctx.save(); ctx.translate(Math.round(x), 0); ctx.scale(-1, 1); ctx.drawImage(spr, Math.round(-w / 2), Math.round(y - h / 2), w, h); ctx.restore(); }
    else ctx.drawImage(spr, Math.round(x - w / 2), Math.round(y - h / 2), w, h);
  }

  // Tråd som pixelstämplar (2 px-raster) längs sträckan; tjockare nära roten, tunnare mot spetsarna.
  function stamp(x, y, sz) { ctx.fillRect(Math.round(x / 2) * 2 - sz / 2, Math.round(y / 2) * 2 - sz / 2, sz, sz); }
  function wig(i) { var h = G.hashStr("w" + i); return [((h & 7) - 3.5) * 0.35, (((h >> 3) & 7) - 3.5) * 0.35]; }
  function line(x1, y1, x2, y2, sz, step) {
    var l = Math.max(1, Math.hypot(x2 - x1, y2 - y1)), n = Math.ceil(l / step);
    for (var k = 0; k <= n; k++) stamp(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n, sz);
  }
  function thick(d) { return d < 160 ? 6 : d < 420 ? 4 : 2; }
  function tone4(d) { var k = 1 - Math.min(1, d / 900); return k > 0.66 ? C.b : k > 0.33 ? C.g : "#1d8a30"; }

  function edgesOf(list) {   // levande kanter som [x1,y1,x2,y2,d] inklusive spetsarnas halvfärdiga stycke
    var N = S.nodes, out = [], i;
    for (i = 1; i < N.length; i++) {
      if (!N[i].alive) continue;
      var q = N[N[i].p], a = wig(i), b = wig(N[i].p);
      out.push([N[i].x + a[0], N[i].y + a[1], q.x + (N[i].p ? b[0] : 0), q.y + (N[i].p ? b[1] : 0), N[i].d]);
    }
    S.tips.forEach(function (t) { var n = N[t.node]; if (Math.hypot(t.x - n.x, t.y - n.y) > 0.5) out.push([t.x, t.y, n.x, n.y, n.d + 4]); });
    return out;
  }
  function drawEdges(edges, alpha, boost, glowA) {
    var i, e, pass;
    for (pass = 0; pass < 4; pass++) {
      for (i = 0; i < edges.length; i++) {
        e = edges[i];
        var sz = thick(e[4]), bst = boost ? boost(e[4]) : 0;
        if (pass === 0) { if (glowA <= 0) continue; ctx.globalAlpha = alpha * glowA; ctx.fillStyle = C.b; line(e[0], e[1], e[2], e[3], sz + 6, 4); }
        else if (pass === 1) { ctx.globalAlpha = alpha * 0.85; ctx.fillStyle = C.bg; line(e[0], e[1], e[2], e[3], sz + 2, 2); }
        else if (pass === 2) { ctx.globalAlpha = alpha; ctx.fillStyle = bst > 0.5 ? C.h : tone4(e[4]); line(e[0], e[1], e[2], e[3], sz, 2); }
        else if (sz >= 4 || bst > 0) { ctx.globalAlpha = alpha * (bst > 0.5 ? 0.9 : 0.5); ctx.fillStyle = C.h; line(e[0], e[1], e[2], e[3], 2, 4); }
      }
    }
    ctx.globalAlpha = 1;
  }

  function lumiPose(t) {
    if (S.mode === "win") return "happy";
    return S.poseUntil > t ? S.pose : "idle";
  }

  function drawScene(t) {
    var i;
    ctx.drawImage(S.forest, 0, 0);
    for (i = 0; i < S.parts.length; i++) {
      var p = S.parts[i], px = p.x + (RM ? 0 : Math.sin(t * p.f + p.p) * p.a), py = p.y + (RM ? 0 : Math.cos(t * p.f * 1.3 + p.p) * p.a * 0.6);
      ctx.globalAlpha = 0.35 + 0.65 * Math.abs(Math.sin(t * p.f * 2 + p.p));
      ctx.fillStyle = p.big ? C.h : C.b; ctx.fillRect(Math.round(px), Math.round(py), p.big ? 4 : 2, p.big ? 4 : 2);
    }
    ctx.globalAlpha = 1;
    // Lumi: benen göms bakom jorden (jorden ritas över); vinst: stiger upp och går åt höger
    var w = S.win, feet = GY + HIDE, lx = S.lv.root.x, frame = 0, winGlow = 0, boost = null;
    var lo = { t: t }, pose = lumiPose(t), age = t - S.poseT0, act = S.poseUntil > t;
    if (S.mode === "win" && w) {
      var tt = t - w.t0, D1 = RM ? 600 : 1500;
      if (w.phase === 1) {
        winGlow = 0.03 + 0.03 * Math.sin(tt / 120);
        var D = Math.max(w.d0, 60) + 40;
        boost = function (d) { var ph = (1 - (tt / D1 * 2) % 1) * D; return Math.abs(d - ph) < 40 ? 1 : 0; };
      } else {
        var rise = RM ? 200 : 500, tr = t - w.t1, pr = Math.min(1, tr / rise);
        feet = GY + HIDE - (HIDE + 12) * pr * pr * (3 - 2 * pr);   // står ovanpå gräset när den går
        lo.s = 1 + 0.5 * pr * pr * (3 - 2 * pr);   // växer till 1,5x när den kliver upp, så att benen syns
        if (tr > rise) { var wt = tr - rise; lx = w.x0 + wt * (RM ? 0.9 : WALK_V); frame = RM ? 0 : Math.floor(wt / WALK_MS) % WALK_N; }   // studsen finns i bildrutorna
        winGlow = 0.02;
      }
    } else {
      if (!RM) feet += Math.floor(t / 700) % 2;                       // lugn andning
      if (act && pose === "happy" && age < 320 && !RM) lo.jump = 9 * Math.sin(age / 320 * Math.PI);
      if (act && pose === "shocked" && age < 400 && !RM) { lo.jump = 12 * Math.sin(Math.min(1, age / 300) * Math.PI); lo.dx = Math.round(Math.sin(age / 25) * 3); }
    }
    lo.x = lx; lo.feet = feet; lo.frame = frame;
    drawLumi(lo);
    if (S.mode === "play" && act && pose === "shocked") T("!", lx, feet - FH - 26, 40, C.red, "center", 8);
    ctx.drawImage(S.soil, 0, GY);
    S.res.forEach(function (r, ri) {
      var fade = Math.min(1, (t - r.born) / 600);
      ctx.globalAlpha = (0.18 + 0.12 * Math.sin(t / 300 + ri)) * fade; ctx.fillStyle = r.t === "leaf" ? C.b : C.h; ctx.fillRect(r.x - 10, r.y - 10, 20, 20);
      ctx.globalAlpha = fade; sprDraw(SP[r.t], r.x, r.y + (RM ? 0 : Math.round(Math.sin(t / 350 + ri))), 16, 16); ctx.globalAlpha = 1;
    });
    // maskar: segmenterade och slingrande
    S.worms.forEach(function (w, wi) {
      var age = S.worldT - w.born, fade = Math.max(0, Math.min(1, age / 0.6, (w.life - age) / 1.0)), dx = Math.cos(w.a), dy = Math.sin(w.a);
      ctx.fillStyle = C.h; ctx.globalAlpha = fade * (0.15 + 0.1 * Math.sin(t / 200 + wi)); ctx.fillRect(w.x - 18, w.y - 14, 36, 28);
      ctx.globalAlpha = fade;
      for (var k = 6; k >= 0; k--) {
        var wav = RM ? 0 : Math.sin(t / 130 - k * 0.9) * 3, px = w.x - dx * k * 5 - dy * wav, py = w.y - dy * k * 5 + dx * wav, sz = k === 0 ? 8 : 6;
        ctx.fillStyle = C.bg; ctx.fillRect(Math.round(px) - sz / 2 - 1, Math.round(py) - sz / 2 - 1, sz + 2, sz + 2);
        ctx.fillStyle = k === 0 ? C.h : (k % 2 ? C.b : C.g); ctx.fillRect(Math.round(px) - sz / 2, Math.round(py) - sz / 2, sz, sz);
        if (k === 0) { ctx.fillStyle = C.bg; ctx.fillRect(Math.round(px + dx * 2 - dy * 2), Math.round(py + dy * 2 + dx * 2) - 1, 2, 2); }
      }
      ctx.globalAlpha = 1;
    });
    // vissnande grenar
    S.withering = S.withering.filter(function (wd) { return t - wd.t0 < (RM ? 250 : 800); });
    S.withering.forEach(function (wd) { drawEdges(wd.edges, Math.max(0, 0.7 * (1 - (t - wd.t0) / (RM ? 250 : 800))), null, 0); });
    drawEdges(edgesOf(), 1, boost, winGlow || (S.mode === "play" ? 0.025 : 0));
    // vald väg tillbaka till roten
    if (S.hl && t - S.hl.t0 < 700 && S.mode === "play") {
      var ch = [], nn = S.hl.node, N2 = S.nodes;
      while (nn > 0 && N2[nn] && N2[nn].alive) { var qq = N2[N2[nn].p]; ch.push([N2[nn].x, N2[nn].y, qq.x, qq.y, N2[nn].d]); nn = N2[nn].p; }
      drawEdges(ch, 1 - (t - S.hl.t0) / 700, function () { return 1; }, 0.05);
    }
    // spetsar: alla har en glödande knopp, den aktiva en blinkande ring och en pil, alla numreras
    if (S.mode === "play") {
      var blink = RM || Math.floor(t / 280) % 2 === 0;
      S.tips.forEach(function (tp, k) {
        var x = Math.round(tp.x), y = Math.round(tp.y), act = k === S.ai;
        var pu = RM ? 0.5 : 0.5 + 0.5 * Math.sin(t / 300 + k * 1.3);
        ctx.globalAlpha = 0.2 + 0.2 * pu; ctx.fillStyle = C.b; var hr = act ? 10 : 8 + Math.round(3 * pu); ctx.fillRect(x - hr, y - hr, hr * 2, hr * 2); ctx.globalAlpha = 1;
        ctx.fillStyle = C.h; ctx.fillRect(x - 5, y - 5, 10, 10);                  // knopp ca 8 px med ljus kontur
        ctx.fillStyle = act ? C.b : C.g; ctx.fillRect(x - 4, y - 4, 8, 8);
        ctx.fillStyle = C.bg; ctx.fillRect(x - 1, y - 1, 2, 2);
        if (act) {
          if (blink) { ctx.fillStyle = C.h; ctx.fillRect(x - 12, y - 12, 24, 2); ctx.fillRect(x - 12, y + 10, 24, 2); ctx.fillRect(x - 12, y - 12, 2, 24); ctx.fillRect(x + 10, y - 12, 2, 24); }
          ctx.save(); ctx.translate(x, y); ctx.rotate(tp.a);
          ctx.fillStyle = C.h; ctx.fillRect(15, -1, 10, 2); ctx.fillRect(23, -4, 2, 8); ctx.fillRect(25, -3, 2, 6); ctx.fillRect(27, -2, 2, 4); ctx.fillRect(29, -1, 2, 2);
          ctx.restore();
        }
        if (k < 9) {   // siffran i en mörk ruta vid sidan av tråden
          var bx = Math.round(x + Math.cos(tp.a - Math.PI / 2) * 19), by = Math.round(y + Math.sin(tp.a - Math.PI / 2) * 19);
          ctx.fillStyle = C.bg; ctx.fillRect(bx - 8, by - 9, 16, 18); ctx.fillStyle = act ? C.h : C.g;
          ctx.fillRect(bx - 8, by - 9, 16, 1); ctx.fillRect(bx - 8, by + 8, 16, 1); ctx.fillRect(bx - 8, by - 9, 1, 18); ctx.fillRect(bx + 7, by - 9, 1, 18);
          T(String(k + 1), bx, by - 8, 16, act ? C.h : C.b, "center");
        }
      });
      // förhandsvisning under pekaren
      var hv = S.hover && hit(S.hover.x, S.hover.y);
      if (hv && hv.k === "tip") {
        var ht = S.tips[hv.i]; ctx.strokeStyle = C.h; ctx.lineWidth = 2; ctx.strokeRect(Math.round(ht.x) - 10, Math.round(ht.y) - 10, 20, 20);
        T("välj", Math.round(ht.x) + 12, Math.round(ht.y) + 6, 18, C.h);
      } else if (hv && hv.k === "seg") {
        var gx = Math.round(hv.best.sd.x), gy = Math.round(hv.best.sd.y);
        ctx.globalAlpha = 0.6; ctx.fillStyle = C.h; ctx.fillRect(gx - 3, gy - 3, 6, 6); ctx.fillStyle = C.b; ctx.fillRect(gx - 7, gy - 1, 14, 2); ctx.fillRect(gx - 1, gy - 7, 2, 14); ctx.globalAlpha = 1;
        T("ny gren", gx + 10, gy + 4, 18, S.tips.length < G.maxShoots(S.levelScore) ? C.h : C.red);
      }
    }
    // mullvadar
    S.moles.forEach(function (m) { sprDraw(SP.mole, m.x, m.y, 28, 18, Math.cos(m.a) < 0); });
    // gnistor, bett och sten-stöt
    S.fx = S.fx.filter(function (f) { return t - f.t0 < 450; });
    S.fx.forEach(function (f) {
      var a = (t - f.t0) / 450;
      for (var k = 0; k < 6; k++) {
        var ang = k * 1.047 + 0.5;
        ctx.globalAlpha = 1 - a; ctx.fillStyle = f.kind === "bite" ? (k % 2 ? C.red : C.h) : (k % 2 ? C.b : C.h);
        ctx.fillRect(Math.round(f.x + Math.cos(ang) * a * 22) - 2, Math.round(f.y + Math.sin(ang) * a * 22) - 2, 4, 4);
      }
      ctx.globalAlpha = 1;
    });
    if (S.bump && t - S.bump.t < 250) {
      ctx.fillStyle = C.red; ctx.globalAlpha = 1 - (t - S.bump.t) / 250;
      ctx.fillRect(Math.round(S.bump.x) - 5, Math.round(S.bump.y) - 1, 10, 2); ctx.fillRect(Math.round(S.bump.x) - 1, Math.round(S.bump.y) - 5, 2, 10);
      ctx.globalAlpha = 1;
    }
    S.popups = S.popups.filter(function (p) { return t - p.t0 < 1100; });
    S.popups.forEach(function (p) {
      var a = (t - p.t0) / 1100;
      ctx.globalAlpha = 1 - a * a; T(p.text, Math.round(p.x), Math.round(p.y - (RM ? 0 : a * 26)) - 8, 24, p.text === "+500" ? C.h : C.b, "center", 4); ctx.globalAlpha = 1;
    });
  }

  function pad5(n) { return String(Math.min(99999, n)).padStart(5, "0"); }

  function drawHud(t) {
    T("POÄNG " + pad5(S.score), 14, 6, 34, C.b, "left", 6);
    var cap = G.maxShoots(S.levelScore), prog = Math.min(1, S.levelScore / G.LEVEL_TARGET);
    ctx.fillStyle = C.bg; ctx.fillRect(14, 46, 250, 20);
    ctx.fillStyle = C.b; ctx.fillRect(14, 46, 250, 2); ctx.fillRect(14, 64, 250, 2); ctx.fillRect(14, 46, 2, 20); ctx.fillRect(262, 46, 2, 20);
    ctx.fillRect(18, 50, Math.round(242 * prog), 12);
    T(String(Math.min(S.levelScore, G.LEVEL_TARGET)).replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " / 10 000", 272, 42, 24, C.g);
    T("Spetsar: " + S.tips.length + "/" + cap, 14, 70, 24, S.tips.length >= cap ? C.h : C.g);
    T("NIVÅ " + S.level, W - 16, 10, 44, C.b, "right", 6);
    T("SEED " + S.runSeed, W - 16, 54, 20, C.g, "right");
    if (S.toastUntil > t) T(S.toast, W / 2 + 40, 92, 24, C.h, "center");
    else if (S.mode === "play" && S.idle) {
      ctx.fillStyle = C.g; ctx.fillRect(W / 2 - 58, 96, 5, 14); ctx.fillRect(W / 2 - 50, 96, 5, 14);
      T("världen står still", W / 2 - 36, 92, 22, C.g);
    }
    ctx.fillStyle = C.bg; ctx.fillRect(0, GY2, W, HUD_B);
    ctx.fillStyle = C.d2; ctx.fillRect(0, GY2, W, 2);
    ctx.fillStyle = C.d1; ctx.fillRect(8, GY2 + 8, 200, 54); ctx.fillRect(W - 208, GY2 + 8, 200, 54);
    T("VÄX", 18, GY2 + 8, 30, C.b);
    T("håll ↑  ·  ← → styr", 18, GY2 + 38, 20, C.g);
    T("FÖRGRENA", W - 198, GY2 + 8, 30, C.b);
    T("E / mellanslag", W - 198, GY2 + 38, 20, C.g);
    T("↑ väx · ← → styr · E förgrena · R om · N ny · M ljud: " + (muted ? "av" : "på"), W / 2, GY2 + 12, 17, C.g, "center");
    T("1–9 / Tab / klick på en spets = välj spets · klick på nätet = ny gren", W / 2, GY2 + 38, 17, C.g, "center");
  }

  function dim(a) { ctx.fillStyle = "rgba(2,12,4," + a + ")"; ctx.fillRect(0, 0, W, H); }
  function bestLine() {
    var b = S.best;
    return b ? "Rekord: " + b.levels + " nivåer klarade, " + b.score + " poäng (seed " + b.seed + ")" : "Inget rekord än";
  }

  function drawTitle(t) {
    dim(0.8);
    T("MYCEL", W / 2, 30, 150, C.b, "center", 24);
    T("ett spel på D.A.G.A.G.", W / 2, 168, 34, C.g, "center");
    drawLumi({ x: 840, feet: 296, s: 2, frame: RM ? 0 : Math.floor(t / WALK_MS) % WALK_N, t: t });
    var L = ["Du är Lumi, en liten kantarell. Låt mycelet växa under jorden och samla näring.",
      "Håll ↑ för att växa och ← → för att styra. Maskar och mullvadar rör sig hela tiden.",
      "Samla vattendroppar (+100), löv (+250) och maskar (+500). 10 000 poäng = nästa nivå.",
      "E förgrenar. 1–9 / Tab / klick på en spets = välj spets. Fler skott vid 100, 250 och 500 poäng.",
      "Mullvadar vandrar runt och biter av trådar, långsamt först och snabbare för varje nivå."];
    L.forEach(function (s, i) { T(s, W / 2, 306 + i * 29, 24, i >= 3 ? C.g : C.h, "center"); });
    T(bestLine(), W / 2, 486, 28, C.b, "center");
    T("Seed " + S.runSeed + "   (N = ny seed)", W / 2, 522, 22, C.g, "center");
    if (RM || Math.floor(t / 600) % 2 === 0) T("Tryck Enter för att börja", W / 2, 580, 40, C.b, "center", 10);
    T("M = ljud: " + (muted ? "av" : "på"), W / 2, 650, 22, C.g, "center");
  }

  function frame(t) {
    var dt = Math.min(0.05, Math.max(0, (t - (lastT || t)) / 1000)); lastT = t; now = t;
    var w = S.win;
    update(dt);
    if (S.mode === "win" && w) {
      var D1 = RM ? 600 : 1500;
      if (w.phase === 1 && t - w.t0 > D1) { w.phase = 2; w.t1 = t; }
      else if (w.phase === 2) {
        var tr = t - w.t1, rise = RM ? 200 : 500;
        if (tr > rise && (w.x0 + (tr - rise) * (RM ? 0.9 : WALK_V) > W + 80 || tr - rise > WALK_MAX)) nextLevel();
      }
    }
    ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = C.bg; ctx.fillRect(0, 0, W, H);
    if (S.mode === "slide") {
      var k = Math.min(1, (t - S.slide.t0) / (RM ? 150 : 600)), e = 1 - Math.pow(1 - k, 3);
      ctx.drawImage(S.slide.snap, -e * W, 0);
      ctx.save(); ctx.translate((1 - e) * W, 0); drawScene(t); ctx.restore();
      if (k >= 1) { S.mode = "play"; S.slide = null; toast("Nivå " + S.level, 1200); }
    } else drawScene(t);
    if (S.mode === "title") drawTitle(t);
    else {
      drawHud(t);
      if (S.mode === "win" && w) {
        ctx.fillStyle = "rgba(2,12,4,.88)"; ctx.fillRect(W / 2 - 220, 310, 440, 76);
        ctx.fillStyle = C.d2; ctx.fillRect(W / 2 - 220, 310, 440, 2); ctx.fillRect(W / 2 - 220, 384, 440, 2);
        T("Nivå klar!  " + w.gain + " poäng", W / 2, 322, 44, C.h, "center", 10);
      }
    }
    requestAnimationFrame(frame);
  }

  // ---------- start ----------
  if (document.fonts && document.fonts.load) document.fonts.load("20px VT323").catch(function () { /* ritas om varje bildruta */ });
  S.runSeed = cleanSeed(qs.get("seed")) || randSeed();
  setupLevel(1, true);
  loadBest();
  cv.focus();
  requestAnimationFrame(frame);

  if (DEBUG) {
    window.__mycel = {
      state: S, gen: G,
      winNow: function () { if (S.mode === "play") startWin(); },
      expand: expand, clickNet: clickNet,
      addScore: function (n) { addScore(n, S.lv.root.x, GY - 80); },
      gotoLevel: function (L) { S.mode = "play"; setupLevel(L, true); }
    };
  }
})();
