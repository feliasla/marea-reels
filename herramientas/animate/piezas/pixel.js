// =====================================================================
//  MAREA · pixel art arcade (estilo pixel de Animate, MIT). Resolución interna 180x320 (pixel de 6 px).
//  Una "pantalla de juego": HUD con puntaje y vidas, cielo con dither, ladrillos, cuadro de diálogo con el
//  texto que se escribe solo. La toma REAL va en la pantalla central: se pinta verde puro y ffmpeg la llena.
//  Si el guion es un quiz (A/B/C) muestra las opciones, el cursor y la correcta con +1000.
// =====================================================================
const R = [180, 320], GREEN = '#00ff00', P = PAL16;
const plain = (s) => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[¿¡]/g, '').toUpperCase();
const SX = 12, SY = 62, SW = 156, SH = 120;                 // la pantalla de la toma (en pixeles de 6 px)
function sky(top, mid, bot) { pgrad(0, 0, 180, 250, [top, mid, bot]); }
function stars(seed) { const Rn = RNG('st', seed); for (let i = 0; i < 26; i++) { const x = Rn.i(2, 177), y = Rn.i(2, 60); if ((B + i) % 7) pset(x, y, i % 3 ? P.white : P.ice); } }
function clouds(t) { for (let k = 0; k < 3; k++) { const x = Math.floor(mod(k * 70 + t * (6 + k * 3), 230)) - 30, y = 210 + k * 9; prect(x, y, 26, 5, P.white); prect(x + 4, y - 3, 16, 3, P.white); prect(x + 2, y + 5, 22, 2, P.ice); } }
function bricks(y0, c = P.brown) {
  prect(0, y0, 180, 320 - y0, c);
  for (let y = y0; y < 320; y += 8) { prect(0, y, 180, 1, P.ink); for (let x = ((y - y0) / 8 % 2) * 8; x < 180; x += 16) prect(x, y, 1, 8, P.ink); }
  prect(0, y0, 180, 2, P.lime); prect(0, y0 + 2, 180, 1, P.green);
}
function screenHole(t0) {   // marco de pantalla con remaches + la ventana verde (se abre en escalones)
  const k = clamp((TT - t0) / 0.25), h = Math.max(2, Math.round(SH * EZ.o3(k)));
  const y = SY + Math.floor((SH - h) / 2);
  prect(SX - 4, y - 4, SW + 8, h + 8, P.slate); prect(SX - 3, y - 3, SW + 6, 1, P.grey); prect(SX - 3, y - 3, 1, h + 6, P.grey);
  prect(SX - 2, y - 2, SW + 4, h + 4, P.ink);
  prect(SX, y, SW, h, GREEN);
  [[SX - 3, y - 3], [SX + SW + 1, y - 3], [SX - 3, y + h + 1], [SX + SW + 1, y + h + 1]].forEach(([a, b]) => prect(a, b, 2, 2, P.yellow));
}
function hearts() { for (let k = 0; k < 3; k++) sprite(SPR.heart, { a: P.red, b: P.pink }, 138 + k * 10, 44); }
function dialog(str, t0, o = {}) {
  const s = plain(str), sc = s.length > 13 ? 1 : 2, tw = pixTextW(s, sc);
  pixBox(10, 188, 160, 30, { bg: o.bg ?? P.ink, edge: o.edge ?? P.white, shadow: '#07060c' });
  const n = Math.floor(ev(t0 + 0.15, 0.5) * s.length + 1e-6);
  pixText(s, 90, 203 - Math.floor(7 * sc / 2), o.fg ?? P.yellow, { scale: sc, count: n, align: 'center', cursor: true });
}
function coins(t0, n) { for (let k = 0; k < n; k++) { const t = TT - t0 - k * 0.1; if (t < 0) continue; const x = 20 + k * 20, y = 58 - Math.round(Math.min(1, t * 3) * 10) + (Math.floor(TT * 4 + k) % 2); pellipse(x, y, 3 - (Math.floor(TT * 8 + k) % 3 === 1 ? 1 : 0), 3, P.yellow); pset(x, y, P.orange); } }
function sparkles(seed) { const Rn = RNG('sp', seed, Math.floor(TT * 6)); for (let i = 0; i < 6; i++) sprite(SPR.twinkle, { a: P.yellow, b: P.white }, Rn.i(6, 170), Rn.i(176, 198)); }
const SETS = {
  nivel(p) {
    lowres(R, () => {
      sky(P.night, P.blue, P.sky); stars(p.i); clouds(TT); bricks(250);
      hearts(); pixText('SCORE ' + String(Math.floor((TT / PIECE.dur) * 9000)).padStart(6, '0'), 12, 44, P.white, { shadow: P.ink });
      screenHole(p.t0); dialog(p.key, p.t0);
      if (TT - p.t0 < 0.9) { const s = 'NIVEL ' + (p.i + 1); pixBox(90 - pixTextW(s, 2) / 2 - 4, 96, pixTextW(s, 2) + 8, 22, { bg: P.red, edge: P.white }); pixText(s, 90, 100, P.white, { scale: 2, align: 'center' }); }
    });
  },
  pregunta(p) {
    lowres(R, () => {
      sky(P.purple, P.night, P.ink); stars(p.i + 3); bricks(250, P.slate);
      hearts(); pixText('SCORE ' + String(Math.floor((TT / PIECE.dur) * 9000)).padStart(6, '0'), 12, 44, P.white, { shadow: P.ink });
      screenHole(p.t0); dialog(p.key, p.t0, { fg: P.ice });
      if (B % 6 < 4) { pixText('?', 160, 192, P.yellow, { scale: 3, shadow: P.ink }); }
    });
  },
  opciones(p) {
    lowres(R, () => {
      sky(P.night, P.blue, P.night); stars(p.i + 5); bricks(250);
      hearts(); pixText('SCORE ' + String(Math.floor((TT / PIECE.dur) * 9000)).padStart(6, '0'), 12, 44, P.white, { shadow: P.ink });
      screenHole(p.t0);
      pixBox(10, 188, 160, 44, { bg: P.ink, edge: P.white, shadow: '#07060c' });
      const L = Object.keys(PIECE.opts), cur = L.indexOf(p.opt);
      L.forEach((k, j) => {
        const on = j <= cur, y = 193 + j * 12, txt = plain(k + ') ' + PIECE.opts[k]).slice(0, 24);
        if (on) pixText(txt, 22, y, j === cur ? P.yellow : P.grey, { count: j === cur ? Math.floor(ev(p.t0 + 0.1, 0.5) * txt.length) : txt.length });
        if (j === cur && B % 4 < 3) pixText('>', 14, y, P.yellow);
      });
    });
  },
  respuesta(p) {
    lowres(R, () => {
      sky(P.green, P.lime, P.sky); clouds(TT * 1.5); bricks(250);
      hearts(); pixText('SCORE ' + String(Math.floor((TT / PIECE.dur) * 9000) + 1000).padStart(6, '0'), 12, 44, P.yellow, { shadow: P.ink });
      screenHole(p.t0); coins(p.t0, 8); sparkles(p.i);
      pixBox(10, 188, 160, 30, { bg: P.green, edge: P.white, shadow: '#07060c' });
      const s = 'CORRECTA: ' + (PIECE.ans || ''); pixText(s, 90, 196, P.white, { scale: 2, align: 'center', count: Math.floor(ev(p.t0 + 0.1, 0.4) * s.length) });
      if (TT - p.t0 > 0.3) { const y = 120 - Math.round(Math.min(1, (TT - p.t0 - 0.3) * 2) * 30); pixText('+1000', 90, y, P.yellow, { scale: 3, align: 'center', shadow: P.ink }); }
    });
  },
  jefe(p) {
    lowres(R, () => {
      const flash = B % 4 < 2; sky(flash ? P.red : P.ink, P.ink, P.night); bricks(250, P.slate);
      for (let x = -40 + Math.floor(TT * 24) % 16; x < 180; x += 16) { ppoly([[x, 36], [x + 8, 36], [x + 4, 42], [x - 4, 42]], P.yellow); }
      hearts(); screenHole(p.t0); dialog(p.key, p.t0, { edge: P.red, fg: P.white });
      pixText('!', 8, 192, P.red, { scale: 3, shadow: P.ink });
    });
  },
  puntos(p) {
    lowres(R, () => {
      sky(P.blue, P.sky, P.ice); clouds(TT); bricks(250);
      hearts(); pixText('SCORE ' + String(Math.floor((TT / PIECE.dur) * 9000)).padStart(6, '0'), 12, 44, P.white, { shadow: P.ink });
      screenHole(p.t0); coins(p.t0 + 0.2, 7); dialog(p.key, p.t0, { edge: P.yellow });
      if (TT - p.t0 > 0.4) pixText('+100', 150, 186 - Math.round(Math.min(1, (TT - p.t0 - 0.4) * 2) * 14), P.yellow, { align: 'center', shadow: P.ink });
    });
  },
};
const ORDER = PIECE.sets;
function scenePhrase(i) { const p = PIECE.phrases[i]; E0 = p.t0; SETS[p.set || ORDER[i % ORDER.length]](p); }
function sceneEnd() {
  const t0 = PIECE.dur;
  lowres(R, () => {
    sky(P.night, P.blue, P.purple); stars(99); bricks(262, P.blue);
    const k = clamp((TT - t0) / 0.3);
    pixText('NIVEL SUPERADO', 90, 40, B % 4 < 3 ? P.yellow : P.orange, { scale: 2, align: 'center', shadow: P.ink });
    // la pantalla con el producto real, más chica
    const sw = 120, sh = 100, x = 30, y = 66;
    prect(x - 4, y - 4, sw + 8, sh + 8, P.slate); prect(x - 2, y - 2, sw + 4, sh + 4, P.ink); prect(x, y, sw, Math.max(2, Math.round(sh * k)), GREEN);
    pixText(plain(PIECE.nombre), 90, 172, P.white, { scale: 2, align: 'center', shadow: P.ink, count: Math.floor(ev(t0 + 0.2, 0.4) * 13) });
    if (TT > t0 + 0.5) { pixText('ENCONTRALO EN', 90, 192, P.white, { scale: 2, align: 'center', shadow: P.ink }); }
    if (TT > t0 + 0.7) { pixBox(10, 211, 160, 24, { bg: '#ffe600', edge: P.ink, shadow: '#07060c' }); pixText('MERCADO LIBRE', 90, 216, P.ink, { scale: 2, align: 'center' }); }
    if (TT > t0 + 0.9) pixText('(MAREA) O EN LA WEB', 90, 242, P.white, { align: 'center', shadow: P.ink, scale: 1 });
    sparkles(7);
  });
}
