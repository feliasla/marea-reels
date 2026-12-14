// =====================================================================
//  MAREA · recortes de papel (estilo cut-paper de Animate, MIT).
//  El papel, los decorados y los carteles se dibujan en código; las tomas REALES se ven a través de
//  ventanas recortadas: hole() las pinta de verde puro (#00ff00) y ffmpeg pone el video real detrás.
//  Nunca se dibuja el producto ni a los chicos: eso es siempre la toma real.
// =====================================================================
const GREEN = '#00ff00';
function hole(P, key, o = {}) {
  const Q = torn(wobble(P, true, 2.5, key, 9), key, 2.2);
  ctx.save(); ctx.shadowColor = 'rgba(35,20,10,0.38)'; ctx.shadowBlur = 22; ctx.shadowOffsetY = 10; ctx.shadowOffsetX = 4;
  trace(Q, true); ctx.fillStyle = '#fbf6ea'; ctx.fill(); ctx.restore();
  ctx.save(); trace(Q, true); ctx.fillStyle = GREEN; ctx.fill(); ctx.restore();
  ctx.save(); trace(Q, true); ctx.strokeStyle = o.rim || '#fbf6ea'; ctx.lineWidth = 12; ctx.lineJoin = 'round'; ctx.stroke(); ctx.restore();
  return Q;
}
// a window that pops in with a little overshoot and a tilt, then breathes
function popHole(P, key, t0, cx, cy, tilt = 0) {
  const k = TT < t0 ? 0 : EZ.back(clamp((TT - t0) / 0.32));
  if (k <= 0.01) return;
  ctx.save(); ctx.translate(cx, cy); ctx.rotate(tilt + Math.sin((TT - t0) * 1.7) * 0.006); ctx.scale(k, k); ctx.translate(-cx, -cy);
  hole(P, key); ctx.restore();
}
function tape(x, y, a, key) { ctx.save(); ctx.translate(x, y); ctx.rotate(a); cut(rect(-70, -22, 140, 44, 2), 'rgba(246,236,200,0.82)', { key, shadow: false, tear: 0.6, grain: 0.4, shade: false }); ctx.restore(); }
function word(str, x, y, size, color, t0, rot = 0) {   // a big cut-out word, one letter strip at a time
  const s = TT < t0 ? 0 : EZ.back(clamp((TT - t0) / 0.28)); if (s <= 0) return;
  const w = handW(str, size, 700) + 70;
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  cut(rect(-w / 2, -size * 0.78, w, size * 1.12, 6), PAL.paper, { key: 'wd' + str, tear: 1.6, sb: 10 });
  handText(str, -w / 2 + 35, size * 0.18, size, color, { key: 'wt' + str, weight: 700 });
  ctx.restore();
}
function grass(y, c1 = PAL.green, c2 = PAL.greenD, key = 'g') {
  cut([[-40, y + 20], [260, y - 10], [600, y + 25], [1120, y - 5], [1120, 2000], [-40, 2000]], c1, { key: key + '1', sy: -4, pat: pat.stripes('rgba(255,255,255,0.10)', 4, 26, 0.3) });
  cut([[-40, y + 140], [380, y + 110], [820, y + 150], [1120, y + 120], [1120, 2000], [-40, 2000]], c2, { key: key + '2', sy: -4 });
}
function cloud(x, y, s, key) { [[0, 0, 80, 34], [-60, 12, 52, 26], [62, 10, 58, 28]].forEach(([dx, dy, rx, ry], i) => cut(ellipsePts(x + dx * s, y + dy * s, rx * s, ry * s, 0, 22), '#ffffff', { key: key + i, sb: 6, sy: 4 })); }
function towel(x, y, w, h, c, k, key) {
  if (k <= 0) return; ctx.save(); ctx.translate(x, y); ctx.rotate(Math.sin(TT * 2 + x) * 0.04); ctx.scale(1, k);
  cut(rect(-w / 2, 0, w, h, 4), c, { key, pat: pat.stripes('rgba(255,255,255,0.30)', 10, 46, 0) }); ctx.restore();
  cut(rect(x - 8, y - 14, 16, 30, 3), PAL.woodD, { key: key + 'p', sb: 3 });
}
function bubble(str, x, y, s, t0, flip, key) {
  const k = popS(t0); if (k <= 0) return;
  ctx.save(); ctx.translate(x, y); ctx.scale(k * (flip ? -1 : 1), k);
  cut([...ellipsePts(0, 0, 150 * s, 78 * s, 0, 30)], '#ffffff', { key, sb: 10 });
  cut([[-40 * s, 50 * s], [-90 * s, 130 * s], [10 * s, 62 * s]], '#ffffff', { key: key + 't', sb: 6, shadow: false });
  ctx.scale(flip ? -1 : 1, 1); handText(str, -handW(str, 64 * s, 700) / 2, 22 * s, 64 * s, PAL.ink, { key: key + 'x', weight: 700 }); ctx.restore();
}
function flower(x, y, k, i) {
  if (k <= 0) return; ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
  ink([[0, 0], [0, 100]], { w: 7, color: PAL.greenD, key: 'stem' + i });
  for (let p = 0; p < 5; p++) { const a = p / 5 * TAU; cut(ellipsePts(Math.cos(a) * 24, Math.sin(a) * 24, 20, 13, a, 14), [PAL.pink, PAL.purple, '#ffffff', PAL.yellow][i % 4], { key: 'pet' + i + p, sb: 4 }); }
  cut(ellipsePts(0, 0, 13, 13, 0, 14), PAL.orange, { key: 'mid' + i, shadow: false }); ctx.restore();
}
function sunFace(x, y, r, mood, key) {
  for (let i = 0; i < 10; i++) { const a = i / 10 * TAU + TT * 0.25; cut(xform([[0, -r * 1.12], [r * 0.16, -r * 1.42], [-r * 0.16, -r * 1.42]], x, y, a), PAL.mustard, { key: key + 'r' + i, sb: 4, shadow: false }); }
  cut(ellipsePts(x, y, r, r, 0, 36), PAL.yellow, { key, crayon: '#e6b23a' }); face(x, y + r * 0.1, r / 90, mood);
}
// ------------------------------------------------------------------ escenas (una por frase, rotan)
const SETS = {
  patio(p) {   // la pared de ladrillos del patio, macetas, una ventana a la toma real
    cut(rect(-30, -30, W + 60, H + 60, 0), PAL.brick, { key: 'wall' + p.i, shadow: false, tear: 0, shade: false, pat: (bb) => { ctx.strokeStyle = 'rgba(80,40,30,0.22)'; ctx.lineWidth = 5; for (let y = 0, r = 0; y < H; y += 70, r++) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); for (let x = (r % 2) * 80; x < W; x += 160) { ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + 70); ctx.stroke(); } } } });
    grass(1180, PAL.green, PAL.greenD, 'gp' + p.i);
    popHole(rect(110, 360, 860, 720, 10), 'h' + p.i, p.t0, 540, 720, -0.025);
    tape(190, 372, -0.5, 'ta' + p.i); tape(890, 376, 0.45, 'tb' + p.i);
    plant(150, 1260, 1.25, PAL.orange, 'pl1' + p.i); plant(930, 1250, 1.1, PAL.blue, 'pl2' + p.i);
    word(p.key, 540, 300, 92, PAL.orangeD, p.t0 + 0.25, -0.03);
  },
  cielo(p) {   // cielo de verano: sol con cara, nubes que pasan, lomas
    cut(rect(-30, -30, W + 60, H + 60, 0), PAL.sky, { key: 'sky' + p.i, shadow: false, tear: 0, shade: false, pat: pat.stripes('rgba(255,255,255,0.20)', 26, 90, 0) });
    sunFace(860, 300, 100, 'happy', 'sun' + p.i);
    cloud(200 + ((TT - p.t0) * 40) % 300, 270, 1.1, 'c1' + p.i); cloud(640 - ((TT - p.t0) * 30) % 200, 1160, 0.9, 'c2' + p.i);
    grass(1230, PAL.green, PAL.greenD, 'gc' + p.i);
    popHole(rrectPts(130, 430, 820, 680, 120, 10), 'h' + p.i, p.t0, 540, 770, 0.02);
    word(p.key, 360, 330, 86, PAL.blue, p.t0 + 0.3, 0.04);
  },
  soga(p) {   // la soga con toallas que aparecen de a una
    cut(rect(-30, -30, W + 60, H + 60, 0), PAL.cream, { key: 'wc' + p.i, shadow: false, tear: 0, shade: false, pat: pat.gingham('rgba(76,111,181,0.10)', 26) });
    ink([[-20, 320], [300, 352], [620, 362], [1100, 330]], { w: 6, color: PAL.ink, key: 'rope' + p.i });
    const cols = [PAL.orange, PAL.blue, PAL.yellow, PAL.pink, PAL.teal, PAL.purple];
    for (let k = 0; k < 6; k++) towel(110 + k * 172, 340 + Math.sin(k * 1.3) * 12, 130, 190 + (k % 2) * 40, cols[k], EZ.back(clamp((TT - p.t0 - 0.12 * k) / 0.3)), 'tw' + p.i + k);
    grass(1240, PAL.green, PAL.greenD, 'gs' + p.i);
    popHole(rect(120, 600, 840, 560, 8), 'h' + p.i, p.t0 + 0.1, 540, 880, 0.03);
    word(p.key, 540, 1310, 80, PAL.orangeD, p.t0 + 0.4, -0.02);
  },
  flores(p) {   // el jardín de la abuela: flores que brotan alrededor de la ventana
    cut(rect(-30, -30, W + 60, H + 60, 0), PAL.mint, { key: 'wm' + p.i, shadow: false, tear: 0, shade: false, pat: pat.stripes('rgba(255,255,255,0.18)', 30, 80) });
    popHole(ellipsePts(540, 730, 420, 380, 0, 48), 'h' + p.i, p.t0, 540, 730, 0);
    grass(1180, PAL.green, PAL.greenD, 'gf' + p.i);
    for (let k = 0; k < 7; k++) flower(110 + k * 145, 1150 + (k % 2) * 60, EZ.back(clamp((TT - p.t0 - 0.2 - k * 0.12) / 0.3)), p.i * 10 + k);
    word(p.key, 540, 300, 90, PAL.purple, p.t0 + 0.25, 0.03);
  },
  globos(p) {   // ruido: globos de diálogo alrededor de la toma
    cut(rect(-30, -30, W + 60, H + 60, 0), PAL.orange, { key: 'wo' + p.i, shadow: false, tear: 0, shade: false, pat: pat.dots('rgba(255,255,255,0.16)', 9, 64) });
    popHole(rect(150, 470, 780, 640, 8), 'h' + p.i, p.t0, 540, 790, -0.035);
    const S = ['¡AAAH!', '¡WIII!', '¡OTRA!', '¡JAJA!'];
    bubble(S[p.i % 4], 270, 360, 0.95, p.t0 + 0.15, false, 'b1' + p.i); bubble(S[(p.i + 1) % 4], 800, 330, 0.85, p.t0 + 0.35, true, 'b2' + p.i);
    bubble(S[(p.i + 2) % 4], 820, 1220, 0.8, p.t0 + 0.55, true, 'b3' + p.i);
    for (let k = 0; k < 8; k++) sparkle(LX(0.1 + 0.11 * k), 1300 + Math.sin(k * 2.1 + TT * 3) * 40, 14 + (k % 3) * 6, '#fff3c4');
  },
  tarde(p) {   // la tarde cae: franjas de atardecer, sol en el horizonte, reposera de papel
    const bands = ['#f6cf55', '#f2a55a', '#ec7a4f', '#e05f62', '#b9507a'];
    bands.forEach((c, k) => cut(rect(-30, -30 + k * 250, W + 60, 300, 0), c, { key: 'sb' + p.i + k, shadow: k > 0, tear: 0.8, shade: false }));
    cut(ellipsePts(540, 1180, 230, 230, 0, 40), '#fff0b8', { key: 'ss' + p.i, shadow: false });
    grass(1180, '#4f8f52', '#3a6e45', 'gt' + p.i);
    popHole(rect(140, 380, 800, 700, 8), 'h' + p.i, p.t0, 540, 730, 0.02);
    // la reposera (papel rayado)
    ctx.save(); ctx.translate(820, 1290); ctx.rotate(-0.05);
    ink([[-90, 120], [60, -40]], { w: 10, color: PAL.woodD, key: 'r1' + p.i }); ink([[-20, 120], [-110, 0]], { w: 10, color: PAL.woodD, key: 'r2' + p.i });
    cut([[-130, -10], [70, -60], [100, 10], [-100, 50]], '#ffffff', { key: 'rs' + p.i, pat: pat.stripes('rgba(76,111,181,0.75)', 18, 36, 0.4) });
    ctx.restore();
    word(p.key, 420, 300, 88, '#7a3360', p.t0 + 0.3, -0.04);
  },
};
const ORDER = PIECE.sets;
function scenePhrase(i) { const p = PIECE.phrases[i]; E0 = p.t0; SETS[ORDER[i % ORDER.length]](p); }
function sceneEnd() {
  const t0 = PIECE.dur;
  cut(rect(-30, -30, W + 60, H + 60, 0), PAL.blue, { key: 'eb', shadow: false, tear: 0, shade: false, pat: pat.stripes('rgba(255,255,255,0.10)', 40, 120, 0.5) });
  popHole(ellipsePts(540, 640, 330, 330, 0, 44), 'he', t0, 540, 640, 0);
  for (let k = 0; k < 9; k++) { const a = k / 9 * TAU + TT * 0.4; sparkle(540 + Math.cos(a) * 400, 640 + Math.sin(a) * 400, 18, '#fff3c4'); }
  word(PIECE.nombre, 540, 1100, 104, PAL.blue, t0 + 0.2, -0.03);
  word('Encontralo en', 540, 1250, 66, PAL.ink, t0 + 0.4, 0.02);
  const k = EZ.back(clamp((TT - t0 - 0.55) / 0.3));
  if (k > 0) { ctx.save(); ctx.translate(540, 1370); ctx.rotate(-0.025); ctx.scale(k, k); cut(rect(-330, -62, 660, 124, 8), '#ffe600', { key: 'ml', tear: 1.4 }); handText('Mercado Libre', -handW('Mercado Libre', 84, 700) / 2, 28, 84, '#1b1b1b', { key: 'mlt', weight: 700 }); ctx.restore(); }
  word('(Marea) o en la web', 540, 1500, 62, PAL.ink, t0 + 0.75, -0.015);
}
