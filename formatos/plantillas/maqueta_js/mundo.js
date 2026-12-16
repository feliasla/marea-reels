// Mundo en maqueta 3D (juguete / diorama) para "Historia en maqueta 3D".
// Todo se dibuja desde el tiempo de la línea (hf-seek): renderAt(t) es una función pura de t.
// Lo dibujado NUNCA es una pileta de Marea: el producto aparece solo en video real (tarjetas HTML encima).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'rbox';

const CFG = window.MAQUETA;              // {tot, tramos:[{set, v, a, b, beats:[], lupa, tipo}], ficcion}
const W = 1080, H = 1920;
const PAL = {
  tabla: '#E9C79A', tablaLado: '#B07A4A', pasto: '#8CC66A', pasto2: '#7AB55A', calle: '#6E6A73', vereda: '#E8DCC8',
  cielo: '#FFE2B8', cieloCalor: '#FFB27A', agua: '#4FB6E8', aguaTurbia: '#8A7650', arena: '#F2D49B',
  piel: '#F6C9A0', pelo: '#5A3A28', gorro: '#FFD23F', remera: '#2FB4C8', short: '#FF6B4A', blanco: '#FFFDF7', ink: '#1B2440',
  rojo: '#E8453C', azul: '#2A62D6', crema: '#FFF4E0',
  casas: ['#F28C6B', '#F6C86A', '#9BD3C9', '#E7A4C1', '#B9B4EE', '#F4E3B5', '#8FC3EA', '#F5A65B'],
};

// ------------------------------------------------------------------ util
function hash(i) { let x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const ease = (x) => { x = clamp(x, 0, 1); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const lerp = (a, b, k) => a + (b - a) * k;
const MATS = {};
function mat(color, o) {
  o = o || {};
  const k = color + JSON.stringify(o);
  if (!MATS[k]) MATS[k] = new THREE.MeshStandardMaterial({ color, roughness: o.r ?? .72, metalness: o.m ?? 0, transparent: !!o.op, opacity: o.op ?? 1,
    emissive: o.e || '#000', emissiveIntensity: o.ei ?? 0, side: o.side || THREE.FrontSide });
  return MATS[k];
}
function sombra(m, c = true, r = true) { m.traverse(o => { if (o.isMesh) { o.castShadow = c; o.receiveShadow = r; } }); return m; }
function caja(w, h, d, color, r = .08, o) {
  const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.2, h / 2.2, d / 2.2)), mat(color, o));
  m.castShadow = m.receiveShadow = true; return m;
}
function cil(rt, rb, h, color, seg = 24, o) { const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat(color, o)); m.castShadow = m.receiveShadow = true; return m; }
function esf(r, color, o, ws = 24, hs = 18) { const m = new THREE.Mesh(new THREE.SphereGeometry(r, ws, hs), mat(color, o)); m.castShadow = m.receiveShadow = true; return m; }
function at(m, x, y, z) { m.position.set(x, y, z); return m; }
// tiro de cámara en órbita: mira al punto m desde distancia d, azimut az (0 = de frente, +z) y elevación el (grados)
function orb(m, d, az, el) { const a = az * Math.PI / 180, e = el * Math.PI / 180; return { p: [m[0] + d * Math.sin(a) * Math.cos(e), m[1] + d * Math.sin(e), m[2] + d * Math.cos(a) * Math.cos(e)], m }; }
function grupo(...hijos) { const g = new THREE.Group(); hijos.forEach(h => h && g.add(h)); return g; }

// texto en un cartel (canvas -> textura)
function textura(lineas, o = {}) {
  const cw = o.w || 1024, ch = o.h || 512, c = document.createElement('canvas'); c.width = cw; c.height = ch;
  const x = c.getContext('2d');
  x.fillStyle = o.bg || PAL.crema; x.fillRect(0, 0, cw, ch);
  if (o.borde) { x.strokeStyle = o.borde; x.lineWidth = 28; x.strokeRect(14, 14, cw - 28, ch - 28); }
  x.textAlign = 'center'; x.textBaseline = 'middle';
  const n = lineas.length;
  lineas.forEach((l, i) => {
    const [txt, size, color, font] = Array.isArray(l) ? l : [l, o.size || 120, o.color || PAL.ink, o.font || 'MareaBlack'];
    x.font = `900 ${size}px ${font || 'MareaBlack'}`; x.fillStyle = color || PAL.ink;
    let s = size; while (x.measureText(txt).width > cw * .88 && s > 20) { s -= 4; x.font = `900 ${s}px ${font || 'MareaBlack'}`; }
    x.fillText(txt, cw / 2, ch * (i + .5) / n + (o.dy || 0));
  });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function cartel(lineas, w, h, o = {}) {
  const g = new THREE.Group();
  const tab = new THREE.Mesh(new RoundedBoxGeometry(w, h, .08, 2, .04), [mat(o.lado || '#C9A27A'), mat(o.lado || '#C9A27A'), mat(o.lado || '#C9A27A'), mat(o.lado || '#C9A27A'),
    new THREE.MeshStandardMaterial({ map: textura(lineas, { ...o, w: 1024, h: Math.round(1024 * h / w) }), roughness: .8 }), mat(o.lado || '#C9A27A')]);
  tab.castShadow = true; g.add(tab);
  if (o.patas !== false) { const pa = o.alto || 1.1; g.add(at(cil(.05, .05, pa, '#8A5A3A'), -w * .35, -h / 2 - pa / 2, 0), at(cil(.05, .05, pa, '#8A5A3A'), w * .35, -h / 2 - pa / 2, 0)); }
  return g;
}

// ------------------------------------------------------------------ personaje fijo de Marea: Tito (nene chibi con gorro piluso amarillo)
function persona(o = {}) {
  const g = new THREE.Group(); const s = o.s || 1;
  const piel = o.piel || PAL.piel, remera = o.remera || PAL.remera, short = o.short || PAL.short;
  const cuerpo = caja(.62, .58, .42, remera, .2); at(cuerpo, 0, .66, 0);
  if (o.raya !== false && !o.vestido) { const r = caja(.64, .09, .44, PAL.blanco, .04); at(r, 0, .72, 0); g.add(r); }
  if (o.vestido) { const v = new THREE.Mesh(new THREE.ConeGeometry(.48, .7, 24, 1, true), mat(o.vestido, { side: THREE.DoubleSide })); at(v, 0, .42, 0); v.castShadow = true; g.add(v); }
  const sh = caja(.6, .22, .42, o.vestido ? piel : short, .1); at(sh, 0, .32, 0);
  const pi = [-.15, .15].map((x, i) => { const p = new THREE.Group(); p.add(at(cil(.08, .08, .26, piel, 12), 0, -.13, 0)); p.add(at(caja(.17, .09, .24, o.zapa || PAL.blanco, .04), 0, -.27, .04)); at(p, x, .26, 0); p.name = 'pierna' + i; return p; });
  const br = [-1, 1].map((sx, i) => { const b = new THREE.Group(); b.add(at(cil(.07, .07, .36, piel, 12), 0, -.18, 0)); b.add(at(esf(.09, piel), 0, -.38, 0)); at(b, sx * .38, .86, 0); b.rotation.z = sx * .18; b.name = 'brazo' + i; return b; });
  const cab = new THREE.Group(); cab.name = 'cabeza';
  cab.add(esf(.5, piel));
  const pelo = new THREE.Mesh(new THREE.SphereGeometry(.53, 24, 18, 0, Math.PI * 2, 0, Math.PI * .52), mat(o.pelo || PAL.pelo)); pelo.rotation.x = -.18; cab.add(pelo);
  if (o.trenzas) [-1, 1].forEach(sx => cab.add(at(esf(.16, o.pelo || PAL.pelo), sx * .5, -.1, -.1)));
  [-1, 1].forEach(sx => {
    const ojo = at(esf(.075, PAL.ink, { r: .3 }, 16, 12), sx * .17, .02, .45); ojo.scale.set(1, 1.25, .6); ojo.name = 'ojo'; cab.add(ojo);
    cab.add(at(esf(.025, '#fff', { e: '#fff', ei: .6 }, 8, 6), sx * .17 + .025, .06, .5));
    const mej = at(esf(.07, '#F49A8B', { op: .85 }, 12, 8), sx * .3, -.12, .4); mej.scale.set(1, .6, .4); cab.add(mej);
  });
  const boca = new THREE.Mesh(new THREE.TorusGeometry(.07, .022, 8, 16, Math.PI), mat('#8C3B2E')); at(boca, 0, -.15, .47); boca.rotation.z = Math.PI; boca.name = 'boca'; cab.add(boca);
  const bocaO = at(esf(.06, '#8C3B2E', null, 12, 8), 0, -.17, .46); bocaO.scale.set(1, 1.2, .5); bocaO.visible = false; bocaO.name = 'bocaO'; cab.add(bocaO);
  if (o.gorro !== false) {
    const gc = o.gorro || PAL.gorro;
    if (o.sombrero) { cab.add(at(cil(.34, .38, .26, gc, 24), 0, .5, 0)); cab.add(at(cil(.6, .6, .04, gc, 32), 0, .38, 0)); cab.add(at(cil(.385, .385, .07, PAL.ink, 24), 0, .42, 0)); }
    else { cab.add(at(cil(.42, .5, .26, gc, 28), 0, .46, 0)); const ala = at(cil(.72, .74, .05, gc, 32), 0, .34, .02); ala.rotation.x = .12; cab.add(ala); cab.add(at(cil(.505, .505, .06, PAL.ink, 28), 0, .37, 0)); }
  }
  if (o.anteojos) [-1, 1].forEach(sx => { const a = new THREE.Mesh(new THREE.TorusGeometry(.11, .018, 8, 20), mat(PAL.ink)); at(a, sx * .17, .03, .48); cab.add(a); });
  if (o.bigote) { const b = caja(.26, .05, .05, o.pelo || PAL.pelo, .02); at(b, 0, -.08, .49); cab.add(b); }
  at(cab, 0, 1.38, 0);
  const gota = at(esf(.07, '#9ED8F5', { op: .9 }, 12, 8), .38, 1.6, .3); gota.scale.set(.8, 1.3, .8); gota.visible = false; gota.name = 'gota'; g.add(gota);
  g.add(cuerpo, sh, ...pi, ...br, cab);
  g.scale.setScalar(s);
  g.userData.anim = (lt, modo, k = 0) => animar(g, lt, modo, k);
  return sombra(g);
}
function animar(g, t, modo, k) {
  const ph = t * 7 + k * 1.7, cab = g.getObjectByName('cabeza');
  const pi0 = g.getObjectByName('pierna0'), pi1 = g.getObjectByName('pierna1'), b0 = g.getObjectByName('brazo0'), b1 = g.getObjectByName('brazo1');
  const gota = g.getObjectByName('gota'); gota.visible = false;
  g.getObjectByName('boca').visible = true; g.getObjectByName('bocaO').visible = false;
  pi0.rotation.x = pi1.rotation.x = 0; b0.rotation.x = b1.rotation.x = 0; b0.rotation.z = -.18; b1.rotation.z = .18; cab.rotation.set(0, 0, 0); cab.position.y = 1.38;
  const y0 = g.userData.y0 ?? g.position.y; g.userData.y0 = y0; g.position.y = y0;
  if (modo === 'camina') { pi0.rotation.x = Math.sin(ph) * .6; pi1.rotation.x = -Math.sin(ph) * .6; b0.rotation.x = -Math.sin(ph) * .5; b1.rotation.x = Math.sin(ph) * .5; g.position.y = y0 + Math.abs(Math.sin(ph)) * .06; }
  else if (modo === 'calor') { cab.rotation.z = Math.sin(t * 2 + k) * .08; b1.rotation.z = 2.4 + Math.sin(t * 14 + k) * .35; b1.rotation.x = -.3; gota.visible = true; gota.position.y = 1.65 - ((t * .8 + k * .3) % 1) * .5; }
  else if (modo === 'abanico') { b1.rotation.z = 2.2 + Math.sin(t * 16 + k) * .4; cab.rotation.y = Math.sin(t + k) * .2; gota.visible = (k % 2 === 0); gota.position.y = 1.65 - ((t * .7 + k * .2) % 1) * .5; }
  else if (modo === 'sorpresa') { g.getObjectByName('boca').visible = false; g.getObjectByName('bocaO').visible = true; b0.rotation.z = -2.5; b1.rotation.z = 2.5; g.position.y = y0 + Math.max(0, Math.sin(clamp(t * 5, 0, Math.PI))) * .35; }
  else if (modo === 'mira') { cab.rotation.y = Math.sin(t * 1.3 + k) * .5; cab.rotation.x = -.15; }
  else if (modo === 'saluda') { b1.rotation.z = 2.6 + Math.sin(t * 9 + k) * .35; }
  else if (modo === 'nada') { b0.rotation.z = -.9 + Math.sin(ph * .7) * .5; b1.rotation.z = .9 - Math.sin(ph * .7) * .5; cab.rotation.z = Math.sin(t * 2 + k) * .1; g.position.y = y0 + Math.sin(t * 2.4 + k) * .05; }
  else if (modo === 'triste') { cab.rotation.x = .3; b0.rotation.z = -.05; b1.rotation.z = .05; }
  else { cab.rotation.y = Math.sin(t * .9 + k) * .15; g.position.y = y0 + Math.sin(t * 2 + k) * .015; }
}

// ------------------------------------------------------------------ piezas
function tablero(w, d, top = PAL.pasto) {
  const g = new THREE.Group();
  g.add(at(caja(w + .4, .5, d + .4, PAL.tablaLado, .18), 0, -.3, 0));
  g.add(at(caja(w, .14, d, top, .06), 0, 0, 0));
  return g;
}
function casa(w, h, d, color, i = 0, o = {}) {
  const g = new THREE.Group();
  g.add(at(caja(w, h, d, color, .06), 0, h / 2, 0));
  const pisos = Math.max(1, Math.round(h / .9)), cols = Math.max(1, Math.round(w / .7));
  for (let p = 0; p < pisos; p++) for (let c = 0; c < cols; c++) {
    const v = new THREE.Group(); const x = (c - (cols - 1) / 2) * (w / cols), y = .55 + p * (h - .3) / pisos;
    v.add(at(caja(.34, .42, .05, '#5B87B8', .03, { r: .3 }), 0, 0, 0));
    const pers = caja(.38, .44, .06, o.persiana || '#3E6E4A', .02); pers.name = 'persiana'; pers.scale.y = .001; at(pers, 0, .2, .02); v.add(pers);
    v.add(at(caja(.42, .06, .1, PAL.blanco, .02), 0, -.24, .03));
    at(v, x, y, d / 2 + .02); g.add(v);
  }
  if (o.techo) { const t = new THREE.Mesh(new THREE.ConeGeometry(Math.max(w, d) * .75, .6, 4), mat(o.techo)); t.rotation.y = Math.PI / 4; at(t, 0, h + .3, 0); t.castShadow = true; g.add(t); }
  else g.add(at(caja(w + .1, .1, d + .1, PAL.blanco, .03), 0, h, 0));
  if (o.puerta !== false) g.add(at(caja(.36, .6, .06, '#7A4A2E', .03), (hash(i) - .5) * w * .5, .3, d / 2 + .02));
  return g;
}
function arbol(s = 1, c = '#5FA84F') {
  const g = new THREE.Group(); g.add(at(cil(.09, .13, .8, '#8A5A3A', 10), 0, .4, 0));
  g.add(at(esf(.55, c, null, 14, 10), 0, 1.05, 0), at(esf(.42, c, null, 14, 10), .3, .9, .1), at(esf(.4, c, null, 14, 10), -.28, .95, -.1));
  g.scale.setScalar(s); return sombra(g);
}
function farol() { const g = new THREE.Group(); g.add(at(cil(.04, .05, 1.6, '#3A3A48', 8), 0, .8, 0)); g.add(at(esf(.12, '#FFF3C4', { e: '#FFE08A', ei: .4 }), 0, 1.65, 0)); return sombra(g); }
function auto(color) {
  const g = new THREE.Group(); g.add(at(caja(1.5, .4, .7, color, .18), 0, .38, 0)); g.add(at(caja(.85, .32, .62, color, .15), -.05, .7, 0));
  g.add(at(caja(.7, .22, .64, '#BFE3F5', .08, { r: .2 }), -.05, .72, 0));
  [[-.5, .36], [.5, .36], [-.5, -.36], [.5, -.36]].forEach(([x, z]) => { const r = cil(.17, .17, .12, '#222', 16); r.rotation.x = Math.PI / 2; at(r, x, .18, z); g.add(r); });
  g.add(at(caja(.1, .1, .14, '#FFF7B0', .03, { e: '#FFF0A0', ei: .5 }), .76, .42, .22), at(caja(.1, .1, .14, '#FFF7B0', .03, { e: '#FFF0A0', ei: .5 }), .76, .42, -.22));
  return sombra(g);
}
function sol(r = 1.2, color = '#FFC93C') { const s = esf(r, color, { e: color, ei: .9 }); s.castShadow = false; return s; }
function ondas(n, ancho) {           // aire caliente: cintas transparentes que ondulan
  const g = new THREE.Group();
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(ancho, .08, 40, 1), mat('#FFFFFF', { op: .22, side: THREE.DoubleSide })); at(m, (hash(i) - .5) * 2, 3 + i * .5, (hash(i + 9) - .5) * 2); m.userData.base = m.geometry.attributes.position.array.slice(); m.name = 'onda'; g.add(m); }
  return g;
}
function animarOndas(g, t) {
  g.traverse(m => { if (m.name !== 'onda') return; const p = m.geometry.attributes.position, b = m.userData.base;
    for (let i = 0; i < p.count; i++) p.array[i * 3 + 1] = b[i * 3 + 1] + Math.sin(b[i * 3] * 3 + t * 4 + m.position.y) * .12; p.needsUpdate = true; m.position.y += 0; });
}
function aguaPlano(w, d, color) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d, 48, 24), new THREE.MeshStandardMaterial({ color, roughness: .25, metalness: .05, transparent: true, opacity: .93 }));
  m.rotation.x = -Math.PI / 2; m.receiveShadow = true; m.userData.base = m.geometry.attributes.position.array.slice(); m.name = 'agua'; return m;
}
function animarAgua(m, t, amp = .06) {
  const p = m.geometry.attributes.position, b = m.userData.base;
  for (let i = 0; i < p.count; i++) { const x = b[i * 3], y = b[i * 3 + 1]; p.array[i * 3 + 2] = Math.sin(x * 1.3 + t * 2) * amp + Math.cos(y * 1.7 + t * 1.6) * amp * .7; }
  p.needsUpdate = true; m.geometry.computeVertexNormals();
}
function termometro(alto = 3) {
  const g = new THREE.Group();
  g.add(at(caja(.9, alto + .6, .25, PAL.blanco, .12), 0, (alto + .6) / 2, 0));
  const vidrio = cil(.1, .1, alto, '#E8F4FA', 16, { r: .2, op: .22 }); at(vidrio, 0, alto / 2 + .35, .14); g.add(vidrio);
  g.add(at(esf(.22, PAL.rojo, { r: .35 }), 0, .32, .14));
  const merc = cil(.075, .075, 1, PAL.rojo, 12, { r: .35, e: PAL.rojo, ei: .35 }); merc.name = 'mercurio'; at(merc, 0, .35, .14); g.add(merc);
  for (let i = 0; i <= 10; i++) g.add(at(caja(i % 5 === 0 ? .26 : .16, .025, .02, PAL.ink, .005), -.25, .45 + i * (alto - .2) / 10, .14));
  g.userData.alto = alto;
  return sombra(g);
}
function nivelMercurio(g, k) { const m = g.getObjectByName('mercurio'), a = g.userData.alto - .1; m.scale.y = Math.max(.02, k * a); m.position.y = .35 + m.scale.y / 2; }
function sombrilla(color) { const g = new THREE.Group(); g.add(at(cil(.03, .03, 1.5, '#ddd', 8), 0, .75, 0)); const c = new THREE.Mesh(new THREE.ConeGeometry(.8, .35, 12), mat(color)); at(c, 0, 1.55, 0); c.castShadow = true; g.add(c); return g; }
function cabina(color) { const g = new THREE.Group(); g.add(at(caja(.6, 1, .6, color, .05), 0, .5, 0)); g.add(at(caja(.7, .1, .7, PAL.blanco, .03), 0, 1.05, 0)); g.add(at(caja(.3, .6, .02, PAL.blanco, .02), 0, .4, .31)); return g; }
function baranda(largo) { const g = new THREE.Group(); g.add(at(caja(largo, .08, .14, PAL.blanco, .03), 0, .5, 0)); for (let x = -largo / 2; x <= largo / 2; x += .22) g.add(at(cil(.035, .035, .45, PAL.blanco, 8), x, .26, 0)); return sombra(g); }
function billete() {
  const t = textura([['$100', 210, '#1E5E3A', 'MareaBlack'], ['DÓLARES', 70, '#1E5E3A', 'MareaXB']], { bg: '#BFE3B4', borde: '#5E9C6A', w: 1024, h: 460 });
  const m = new THREE.Mesh(new RoundedBoxGeometry(2.2, 1, .03, 2, .02), [mat('#BFE3B4'), mat('#BFE3B4'), mat('#BFE3B4'), mat('#BFE3B4'), new THREE.MeshStandardMaterial({ map: t, roughness: .7 }), mat('#BFE3B4')]);
  m.castShadow = true; return m;
}
function estrellas() { const g = new THREE.Group(); for (let i = 0; i < 5; i++) { const s = new THREE.Mesh(new THREE.OctahedronGeometry(.12), mat('#FFD23F', { e: '#FFD23F', ei: .6 })); s.name = 'estrella'; g.add(s); } return g; }
function cinta(largo) { const g = new THREE.Group(); const t = textura([['PELIGRO · NO PASAR · PELIGRO', 90, PAL.ink, 'MareaBlack']], { bg: '#FFD23F', w: 1024, h: 128 });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(largo, .25), new THREE.MeshStandardMaterial({ map: t, side: THREE.DoubleSide })); g.add(m); return g; }

// ------------------------------------------------------------------ tobogán con rulo (curva)
function curvaRulo() {
  const P = [[-3.2, 3.6, 0], [-2, 3.1, 0], [-.8, 1.8, 0], [.2, .9, 0], [1.2, 1.0, .15], [1.7, 2.0, .3], [1.2, 2.9, .45], [.4, 2.4, .6], [.5, 1.2, .75], [1.6, .55, .9], [2.8, .45, 1.0], [3.6, .45, 1.1]];
  return new THREE.CatmullRomCurve3(P.map(p => new THREE.Vector3(...p)));
}
function tobogan(curva) {
  const g = new THREE.Group();
  const tubo = new THREE.Mesh(new THREE.TubeGeometry(curva, 160, .26, 16, false), mat('#2FB4C8', { r: .35, side: THREE.DoubleSide, op: .92 }));
  tubo.castShadow = true; g.add(tubo);
  const torre = new THREE.Group(); torre.add(at(caja(1.1, .12, 1.1, '#F6C86A', .04), 0, 3.4, 0));
  [[-.45, -.45], [.45, -.45], [-.45, .45], [.45, .45]].forEach(([x, z]) => torre.add(at(cil(.06, .06, 3.4, '#E8453C', 8), x, 1.7, z)));
  for (let y = .4; y < 3.4; y += .4) torre.add(at(caja(.08, .04, .9, '#FFFDF7', .01), .45, y, 0));
  at(torre, -3.6, 0, 0); g.add(sombra(torre));
  [[0, 0], [1.4, .2], [.9, .6], [2.4, .95]].forEach(([x, z]) => { const p = curva.getPoint(.3 + x * .1); g.add(at(cil(.05, .05, Math.max(.2, p.y), '#E8453C', 8), p.x, p.y / 2, p.z)); });
  return g;
}

// ------------------------------------------------------------------ escenas (sets)
// Cada set: {g, tiros:[{p:[x,y,z], m:[x,y,z], fov}], lupas:{nombre:[x,y,z]}, upd(lt, v, T), cielo}
const SETS = {};
function setCiudad(v) {
  const g = new THREE.Group(); g.add(tablero(14, 12, PAL.vereda));
  g.add(at(caja(14, .04, 3.2, PAL.calle, .02), 0, .08, 0));
  for (let x = -6; x <= 6; x += 1.5) g.add(at(caja(.6, .02, .12, '#F4F1E8', .01), x, .11, 0));
  const casas = [];
  for (let i = 0; i < 7; i++) {
    const w = 1.5 + hash(i) * .5, h = 1.6 + hash(i + 3) * 2.2; const c = casa(w, h, 1.6, PAL.casas[i % 8], i, { techo: i % 3 === 1 ? '#C8553D' : null, persiana: ['#3E6E4A', '#8C4A3A', '#4A5E8C'][i % 3] });
    at(c, -6 + i * 2, .07, -3.6); g.add(c); casas.push(c);
    const c2 = casa(1.4 + hash(i + 7) * .4, .95 + hash(i + 11) * .25, 1.4, PAL.casas[(i + 3) % 8], i + 20, { techo: i % 2 ? '#B84A3A' : '#D9774F' });   // fila de adelante baja: la cámara ve por arriba
    c2.rotation.y = Math.PI; at(c2, -6 + i * 2 + .6, .07, 4.4); g.add(c2); casas.push(c2);
  }
  for (let i = 0; i < 5; i++) { g.add(at(arbol(.9 + hash(i) * .3, ['#5FA84F', '#6DB85A', '#4E9A44'][i % 3]), -5 + i * 2.6, .07, -2.1)); g.add(at(farol(), -4 + i * 2.6, .07, 2.1)); }
  const a1 = auto('#5B8BD9'); at(a1, -2, .07, .7); g.add(a1); const a2 = auto('#E86A5A'); a2.rotation.y = Math.PI; at(a2, 3, .07, -.7); g.add(a2);
  const tito = persona(); at(tito, .6, .07, 1.9); tito.rotation.y = -.3; g.add(tito);
  const gente = [];
  const cols = [['#F2E9D8', '#4A5E8C'], ['#E7A4C1', '#E7A4C1'], ['#B9B4EE', '#5A4A3A'], ['#F6C86A', '#6B4A3A'], ['#9BD3C9', '#3A3A48']];
  for (let i = 0; i < 5; i++) {
    const p = persona({ s: 1.18, gorro: i % 2 ? '#E9DCC0' : false, sombrero: i % 2 === 1, remera: cols[i][0], short: cols[i][1], vestido: i === 1 || i === 3 ? cols[i][0] : null, pelo: ['#3A2A20', '#7A4A2A', '#2A2A2A', '#B07A4A', '#5A3A28'][i], bigote: i === 2, trenzas: i === 3, raya: false });
    at(p, -5 + i * 2.3 + hash(i) * .6, .07, i % 2 ? 2.6 : -2.5); p.rotation.y = i % 2 ? Math.PI * .1 : Math.PI * .9; g.add(p); gente.push(p);
  }
  const s = sol(v === 'manana' ? .9 : 1.5, v === 'manana' ? '#FFD36A' : '#FF9F43'); at(s, v === 'manana' ? -5 : 2, v === 'manana' ? 5 : 8, -7); g.add(s);
  const on = ondas(5, 9); on.visible = v !== 'manana'; g.add(on);
  const termo = termometro(2.2); at(termo, 4.6, .07, -2.3); termo.rotation.y = -.2; termo.visible = v === 'record'; g.add(termo);
  const fac = casas[2];
  const tiros = {
    manana: [orb([0, 1, 0], 19, -35, 40), orb([1.2, 1, 1.9], 8, -20, 30), orb([0, 1, 0], 17, 25, 46)],
    calle_calor: [orb([0, 1, 0], 16, 30, 36), orb([.6, 1.2, 1.9], 6.5, 12, 26), orb([0, 1, 0], 18, -20, 55)],
    persianas: [orb([-2, 2, -3.6], 7.5, 0, 16), orb([-2, 2.4, -3.6], 9.5, -25, 22), orb([-1.2, 1.7, -3.4], 6.5, 20, 14)],
    sombra: [orb([-5, 1, -1.6], 8.5, 25, 30), orb([-5, 1, -1.4], 6, -15, 24), orb([-4, 1, -1], 12, 40, 42)],
    record: [orb([4.4, 1.6, -2.1], 9.5, -20, 24), orb([4.6, 2, -2.2], 7, 18, 16), orb([3, 1, -1.5], 16, -30, 44)],
  }[v] || [{ p: [-7, 6, 9], m: [0, 1, 0] }];
  const upd = (t) => {
    tito.userData.anim(t, v === 'manana' ? 'camina' : v === 'record' ? 'sorpresa' : v === 'persianas' ? 'mira' : 'calor', 0);
    if (v === 'manana') tito.position.x = .6 + t * .35;
    gente.forEach((p, i) => p.userData.anim(t, v === 'manana' ? 'camina' : v === 'sombra' ? 'abanico' : v === 'record' ? (i % 2 ? 'sorpresa' : 'calor') : 'calor', i));
    if (v === 'manana') gente.forEach((p, i) => p.position.x = -5 + i * 2.3 + hash(i) * .6 + (i % 2 ? -1 : 1) * t * .3);
    if (v === 'sombra') gente.forEach((p, i) => { p.position.set(-5.6 + (i % 3) * .55, .07, -1.5 + Math.floor(i / 3) * .6); p.rotation.y = .3; });
    if (v === 'record') { gente.forEach((p, i) => { const a = [1.3, 1.95, 2.6, -1.3, -1.95][i]; p.position.set(4.6 + Math.sin(a) * 1.7, .07, -2.3 + Math.cos(a) * 1.7); p.rotation.y = a + Math.PI; });
      tito.position.set(3.4, .07, -1.0); tito.rotation.y = -2.5; }
    if (on.visible) animarOndas(on, t);
    casas.forEach((c, i) => c.traverse(o => { if (o.name === 'persiana') o.scale.y = v === 'persianas' ? clamp((t - i * .12) * 1.3, .001, 1) : v === 'manana' ? .001 : v === 'sombra' || v === 'calle_calor' || v === 'record' ? 1 : .001; }));
    a1.position.x = v === 'manana' ? -2 + t * 1.2 : -2; a2.position.x = v === 'manana' ? 3 - t * 1 : 3;
    if (v === 'record') nivelMercurio(termo, clamp(t / 1.6, 0, 1) * .93);
  };
  return { g, tiros, lupas: { termometro: [4.6, 2.2, -2.1] }, upd, cielo: v === 'manana' ? PAL.cielo : PAL.cieloCalor, sol: v === 'manana' ? .9 : 1.25 };
}
function setObservatorio(v) {
  const g = new THREE.Group(); g.add(tablero(10, 10, PAL.pasto));
  const edif = new THREE.Group(); edif.add(at(caja(3, 2.2, 2.4, '#F4E3B5', .06), 0, 1.1, 0));
  edif.add(at(cil(1.05, 1.05, .6, '#E9DCC0', 28), 0, 2.5, 0));
  const domo = new THREE.Mesh(new THREE.SphereGeometry(1.05, 28, 14, 0, Math.PI * 2, 0, Math.PI / 2), mat('#C9D3DA', { m: .25, r: .4 })); at(domo, 0, 2.8, 0); domo.castShadow = true; edif.add(domo);
  edif.add(at(caja(.3, 1, .1, '#3A4A5A', .03), 0, 3.3, .95));
  edif.add(at(caja(.6, 1, .06, '#7A4A2E', .03), 0, .5, 1.21));
  const letrero = cartel([['OBSERVATORIO', 110, PAL.ink]], 2.2, .45, { patas: false, bg: PAL.crema }); at(letrero, 0, 1.9, 1.24); edif.add(letrero);
  at(edif, -1.6, .07, -1.8); g.add(sombra(edif));
  const abrigo = new THREE.Group(); abrigo.add(at(caja(.9, .8, .7, PAL.blanco, .04), 0, 1.4, 0));
  for (let y = 1.1; y < 1.75; y += .1) abrigo.add(at(caja(.92, .02, .02, '#D8D2C4', .005), 0, y, .36));
  [[-.35, -.25], [.35, -.25], [-.35, .25], [.35, .25]].forEach(([x, z]) => abrigo.add(at(cil(.035, .035, 1, PAL.blanco, 8), x, .5, z)));
  const termo = termometro(.55); termo.scale.setScalar(.8); at(termo, 0, 1.08, .4); abrigo.add(termo);
  at(abrigo, 2.2, .07, .6); g.add(sombra(abrigo));
  const cien = persona({ s: 1.2, gorro: false, remera: '#FFFFFF', short: '#4A5E8C', anteojos: true, bigote: true, pelo: '#8A8A8A', raya: false }); at(cien, 1.6, .07, 1.8); cien.rotation.y = .7; g.add(cien);
  const tito = persona(); at(tito, 3.4, .07, 2.1); tito.rotation.y = -.9; g.add(tito);
  for (let i = 0; i < 3; i++) g.add(at(arbol(.9), -4 + i * .9, .07, 3 - i * 1.4));
  const s = sol(1.4, '#FF9F43'); at(s, 4, 7, -6); g.add(s);
  const tiros = [orb([0, 1.5, 0], 16, 30, 32), orb([2.2, 1.3, .8], 7.5, -10, 15), orb([1.5, 1.5, 1.2], 9.5, 40, 22)];
  const upd = (t) => { nivelMercurio(termo, clamp(.55 + t * .25, 0, .96)); cien.userData.anim(t, t > 1.2 ? 'sorpresa' : 'mira', 0); tito.userData.anim(t, 'mira', 1); };
  return { g, tiros, lupas: { termometro: [2.2, 1.45, 1.05] }, upd, cielo: PAL.cieloCalor, sol: 1.2 };
}
function setTermometro(v) {
  const g = new THREE.Group(); g.add(tablero(8, 6, PAL.vereda));
  const termo = termometro(4); at(termo, 0, .07, 0); g.add(termo);
  const val = cartel([['43,3 °C', 190, PAL.rojo, 'MareaBlack']], 2.6, 1, { patas: false, bg: PAL.crema, borde: PAL.rojo }); at(val, 1.55, 3.3, .5); val.rotation.y = -.15; g.add(val);
  const tito = persona(); at(tito, -1.6, .07, 1.2); tito.rotation.y = .5; g.add(tito);
  const tiros = [orb([.6, 2.4, 0], 11, -15, 12), orb([.9, 3.2, 0], 8, 15, 10), orb([.5, 2.2, 0], 13.5, 30, 25)];
  const upd = (t) => { const k = ease(t / 2.2); nivelMercurio(termo, lerp(.45, .93, k)); val.visible = t > 1.6; val.scale.setScalar(t > 1.6 ? Math.min(1, (t - 1.6) * 5) : .01); tito.userData.anim(t, t > 1.6 ? 'sorpresa' : 'calor', 0); };
  return { g, tiros, lupas: { termometro: [0, 3.95, .2] }, upd, cielo: PAL.cieloCalor, sol: 1.2 };
}
function setCostanera(v) {
  const turbia = v === 'agua_turbia' || v === 'vacio' || v === 'prohibido';
  const g = new THREE.Group();
  g.add(at(caja(14.4, .5, 12.4, PAL.tablaLado, .18), 0, -.55, 0));                 // base de la maqueta
  g.add(at(caja(14, .14, 6.5, PAL.vereda, .06), 0, .0, 2.75));                     // tierra firme (z -0.5 a 6)
  g.add(at(caja(14, .1, 5.5, turbia ? '#4A5230' : '#1E6FA8', .04), 0, -.32, -3.25)); // lecho del río
  const rio = aguaPlano(14, 5.5, turbia ? PAL.aguaTurbia : PAL.agua); at(rio, 0, -.04, -3.25); g.add(rio);
  g.add(at(caja(14, .62, .5, '#D8CFC0', .04), 0, -.02, -.3));                     // murallón de la costanera
  const bar = baranda(13); at(bar, 0, .3, -.3); g.add(bar);
  for (let i = 0; i < 6; i++) g.add(at(farol(), -6 + i * 2.4, .07, .35));
  const arena = at(caja(5, .06, 2.4, PAL.arena, .03), -3.5, .09, 2.5); g.add(arena);
  const somb = [], cab = [];
  if (v !== 'vacio' && v !== 'prohibido') for (let i = 0; i < 4; i++) { const s = sombrilla(['#E8453C', '#FFD23F', '#2A62D6', '#2FB4C8'][i]); at(s, -5.2 + i * 1.2, .14, 2.4 + (i % 2) * .5); g.add(s); somb.push(s); }
  for (let i = 0; i < 3; i++) { const c = cabina(['#2A62D6', '#E8453C', '#FFFDF7'][i]); at(c, 2 + i * .9, .07, 2.4); g.add(c); cab.push(c); }
  const banistas = [];
  const n = v === 'vacio' || v === 'prohibido' ? 0 : turbia ? 2 : 7;
  for (let i = 0; i < n; i++) { const p = persona({ s: .9, gorro: i % 3 ? false : '#FFFFFF', remera: i % 2 ? '#2A62D6' : '#E8453C', vestido: i % 2 ? '#2A62D6' : null, short: '#1B2440', raya: true, trenzas: !!(i % 2) });
    at(p, -5 + i * 1.5, -.85, -1.6 - (i % 3) * 1.2); g.add(p); banistas.push(p); }
  const tito = persona(); at(tito, 1.2, .07, 1.2); tito.rotation.y = -.4; g.add(tito);
  const rg = cartel([['BALNEARIO MUNICIPAL', 92, PAL.azul], ['HOMBRES Y MUJERES, SEPARADOS', 64, PAL.ink], ['MÁXIMO ½ HORA EN EL AGUA', 64, PAL.rojo]], 2.8, 1.5, { bg: PAL.crema, borde: PAL.azul, alto: 1.2 });
  at(rg, -1, 2.0, 1.95); rg.rotation.y = .1; rg.visible = v === 'reglas' || v === 'balneario' || v === 'costanera'; g.add(rg);
  const pr = cartel([['PROHIBIDO', 150, PAL.blanco], ['BAÑARSE', 150, PAL.blanco], ['1975', 90, '#FFD23F']], 2.4, 1.6, { bg: PAL.rojo, borde: PAL.blanco, lado: '#A02A22', alto: 1.2 });
  at(pr, -1, 2.0, 1.95); pr.visible = v === 'prohibido'; g.add(pr);
  const papeles = []; if (v === 'vacio') for (let i = 0; i < 4; i++) { const pp = caja(.25, .02, .3, '#F2F2EA', .01); g.add(pp); papeles.push(pp); }
  const s = sol(1.2, '#FFC93C'); at(s, -4, 6.5, -8); g.add(s);
  const tiros = {
    costanera: [orb([0, 0, -1], 20, -30, 40), orb([-2, 0, -2], 14, 25, 30), orb([0, 0, -1], 17, 0, 55)],
    balneario: [orb([-3, .2, -1.5], 11, -20, 28), orb([-3.5, .4, 1.8], 9, 30, 25), orb([-2, 0, -1], 14, 10, 42)],
    reglas: [orb([-1, 2, 1.95], 6.5, 0, 8), orb([-1, 1.9, 1.95], 8.5, -25, 15)],
    agua_turbia: [orb([0, -.2, -3], 12, 20, 35), orb([-2, -.2, -3], 9, -30, 25), orb([0, -.2, -2.5], 16, 0, 55)],
    vacio: [orb([-2, .3, 1.5], 14, -30, 30), orb([-3.5, .3, 2.5], 8, 20, 20), orb([0, 0, 0], 18, 10, 45)],
    prohibido: [orb([-1, 2, 1.95], 7, 10, 8), orb([-1, 1.9, 1.95], 9.5, -20, 18)],
  }[v];
  const upd = (t) => {
    animarAgua(rio, t, turbia ? .03 : .07);
    banistas.forEach((p, i) => { p.userData.anim(t, 'nada', i); p.position.y = -.85 + Math.sin(t * 2 + i) * .05; });
    tito.userData.anim(t, v === 'prohibido' || v === 'vacio' ? 'triste' : v === 'reglas' ? 'mira' : 'saluda', 2);
    papeles.forEach((pp, i) => { const k = (t * .35 + hash(i)) % 1; pp.position.set(-6 + k * 9, .2 + Math.abs(Math.sin(k * 9 + i)) * .5, 2 + hash(i + 4) * 1); pp.rotation.set(k * 6, k * 4, 0); });
  };
  return { g, tiros, lupas: { cartel: [-1, 1.55, 2.0] }, upd, cielo: turbia ? '#F2D7B0' : PAL.cielo, sol: 1.05 };
}
function setParque(v) {
  const g = new THREE.Group(); g.add(tablero(14, 12, PAL.pasto));
  const curva = curvaRulo(); const tb = tobogan(curva); at(tb, 0, .07, -1.5); g.add(tb);
  const pozo = aguaPlano(3, 2.2, PAL.agua); at(pozo, 4.3, .2, -.4); g.add(pozo); g.add(at(caja(3.3, .16, 2.5, '#FFFDF7', .06), 4.3, .07, -.4));
  for (let x = -6.5; x <= 6.5; x += .55) g.add(at(caja(.08, .7, .08, '#FFFDF7', .02), x, .42, 5.2));
  g.add(at(caja(13.2, .06, .06, '#FFFDF7', .02), 0, .72, 5.2));
  const arco = new THREE.Group(); arco.add(at(cil(.12, .12, 2.6, '#E8453C', 10), -1.3, 1.3, 0), at(cil(.12, .12, 2.6, '#E8453C', 10), 1.3, 1.3, 0));
  const letrero = cartel([['PARQUE ACUÁTICO', 110, '#FFFDF7'], ['NUEVA JERSEY · AÑOS 80', 64, '#FFD23F']], 2.9, .8, { patas: false, bg: '#2A62D6', borde: '#FFD23F' }); at(letrero, 0, 2.6, 0); arco.add(letrero);
  at(arco, -3.5, .07, 5.2); g.add(sombra(arco));
  const fila = [];
  const nf = v === 'abierto' ? 7 : v === 'parque' ? 4 : 0;
  for (let i = 0; i < nf; i++) { const p = persona({ s: 1.05, gorro: i % 3 === 0 ? '#E8453C' : false, remera: PAL.casas[i % 8], short: '#1B2440', trenzas: !!(i % 2), vestido: i % 4 === 1 ? PAL.casas[(i + 2) % 8] : null }); at(p, -4.6 + i * .7, .07, 3.6 - i * .35); p.rotation.y = -.6; g.add(p); fila.push(p); }
  const empleados = [];
  if (v === 'billete') for (let i = 0; i < 3; i++) { const p = persona({ s: 1.1, gorro: '#E8453C', remera: '#FFD23F', short: '#1B2440' }); at(p, -1.6 + i * .9, .07, 2.4); p.rotation.y = Math.PI * .95; g.add(p); empleados.push(p); }
  const jefe = persona({ s: 1.35, gorro: false, remera: '#3A4A6A', short: '#2A2A38', bigote: true, pelo: '#3A2A20', raya: false });
  at(jefe, -.7, .07, .9); jefe.visible = v === 'billete'; g.add(jefe);
  const bill = billete(); bill.visible = v === 'billete'; at(bill, -.7, 3.35, 1.5); g.add(bill);
  const jinete = persona({ s: .7, gorro: false, remera: '#FFD23F', short: '#2A62D6' }); g.add(jinete);
  const est = estrellas(); est.visible = v === 'golpe'; g.add(est);
  const curita = caja(.22, .07, .03, '#F2C29A', .02); curita.rotation.z = .6; jinete.getObjectByName('cabeza').add(at(curita, .18, .2, .5));
  const nariz = at(esf(.07, PAL.rojo, { e: PAL.rojo, ei: .25 }, 12, 8), 0, -.05, .5); jinete.getObjectByName('cabeza').add(nariz);
  const cerr = cartel([['CERRADO', 170, '#FFFDF7']], 2.4, .8, { bg: PAL.rojo, borde: '#FFFDF7', lado: '#A02A22', alto: .9 }); at(cerr, -3.5, 1.4, 5.5); cerr.visible = v === 'cerrado'; g.add(cerr);
  const ci = cinta(4.6); at(ci, -3.5, .9, 5.35); ci.rotation.z = .12; ci.visible = v === 'cerrado'; g.add(ci);
  const tito = persona(); at(tito, 1.5, .07, 3.4); tito.rotation.y = -.5; g.add(tito);
  const s = sol(1.2, '#FFC93C'); at(s, 4, 7.5, -7); g.add(s);
  const pos = (k) => { const p = curva.getPointAt(clamp(k, 0, 1)); return new THREE.Vector3(p.x, p.y + .07 + .1, p.z - 1.5); };
  const kOf = (t) => v === 'bajada' ? clamp(t / 2.6, 0, 1) : v === 'rulo' ? clamp((t % 3.2) / 3.2, 0, 1) : 0;
  const tiros = {
    parque: [orb([0, 1.5, 0], 20, -25, 35), orb([0, 1.5, -1], 15, 30, 28), orb([-3.5, 1.5, 4.5], 9.5, -10, 15)],
    rulo: [orb([1.2, 1.8, -1], 8.5, 15, 15), orb([1.2, 1.8, -1], 10.5, -30, 25), orb([1, 1.5, -1], 7.5, 40, 10)],
    billete: [orb([-.7, 2.4, 1.4], 7.5, 0, 8), orb([-.4, 1.8, 1.6], 10, 25, 16), orb([-.7, 2.8, 1.4], 6, -12, 4)],
    bajada: [{ follow: true }],
    golpe: [orb([4.3, .8, -.3], 6, 15, 15), orb([4.3, .8, -.3], 4.5, -10, 10)],
    abierto: [orb([-3.5, 1.2, 4], 11, -15, 20), orb([-3, 1, 3.5], 14, 30, 30), orb([-3.5, 1.4, 4.4], 8.5, 10, 12)],
    cerrado: [orb([-3.5, 1.2, 5.3], 9.5, -10, 12), orb([-3.5, 1.2, 5.3], 6.5, 20, 8)],
  }[v];
  const upd = (t, cam, off) => {
    animarAgua(pozo, t, .04);
    jinete.visible = v === 'rulo' || v === 'bajada' || v === 'golpe';
    if (v === 'golpe') { jinete.position.set(4.3, .16, -.3); jinete.rotation.set(0, 0, 0); jinete.userData.anim(t, 'triste', 0); }
    else if (jinete.visible) { const k = kOf(t), p = pos(k), q = pos(Math.min(1, k + .01)); jinete.position.copy(p); jinete.lookAt(q.x, q.y, q.z); jinete.rotateY(Math.PI / 2); jinete.userData.anim(t, 'sorpresa', 0); }
    nariz.visible = curita.visible = v === 'golpe';
    est.children.forEach((s, i) => { const a = t * 3 + i * 1.256; s.position.set(4.3 + Math.cos(a) * .45, 1.15 + Math.sin(t * 5 + i) * .05, -.3 + Math.sin(a) * .45); s.rotation.y = t * 4; });
    fila.forEach((p, i) => p.userData.anim(t, v === 'abierto' ? 'saluda' : 'idle', i));
    empleados.forEach((p, i) => p.userData.anim(t, 'sorpresa', i));
    jefe.userData.anim(t, 'saluda', 0);
    bill.rotation.z = Math.sin(t * 3) * .06; bill.position.y = 3.35 + Math.sin(t * 2.2) * .06;
    tito.userData.anim(t, v === 'cerrado' ? 'triste' : 'mira', 3);
    if (v === 'bajada' && cam) { const k = kOf(t), p = pos(k), q = pos(Math.min(1, k + .06)); cam.position.set(p.x + 3.2 + off.x, p.y + 1.8 + off.y, p.z + 4.2 + off.z); cam.lookAt(q.x + off.x, q.y + off.y, q.z + off.z); }
  };
  return { g, tiros, lupas: { billete: [-.7, 3.35, 1.53], nariz: [4.3, 1.02, .05], rulo: [1.2, 2, -.9] }, upd, cielo: PAL.cielo, sol: 1.1, sigue: v === 'bajada' };
}
const FAB = { ciudad: setCiudad, observatorio: setObservatorio, termometro: setTermometro, costanera: setCostanera, parque: setParque };

// ------------------------------------------------------------------ escena y cámara
const canvas = document.getElementById('c3d');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.outputColorSpace = THREE.SRGBColorSpace;
const escena = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(38, W / H, .1, 200);
const hemi = new THREE.HemisphereLight('#FFF1DC', '#C48A5A', 1.1); escena.add(hemi);
const sol_ = new THREE.DirectionalLight('#FFE3B8', 2.6); sol_.castShadow = true; sol_.shadow.mapSize.set(2048, 2048); sol_.shadow.bias = -.0004; sol_.shadow.normalBias = .02;
Object.assign(sol_.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: .5, far: 40 }); escena.add(sol_); escena.add(sol_.target);
const rim = new THREE.DirectionalLight('#B8D4FF', .6); rim.position.set(-6, 5, -8); escena.add(rim);

const instancias = {};      // key set+v -> set construido (cada uno en su propia isla)
const lupaEl = document.getElementById('lupa'), maskEl = document.getElementById('lupamask');
function obtener(set, v, i) {
  const k = set + ':' + v;
  if (!instancias[k]) { const S = FAB[set](v); S.off = new THREE.Vector3(i * 60, 0, 0); S.g.position.copy(S.off); escena.add(S.g); S.g.visible = false; instancias[k] = S; }
  return instancias[k];
}
CFG.tramos.forEach((tr, i) => { if (tr.set) obtener(tr.set, tr.v, i); });

function tiroDe(S, j) { const T = S.tiros; return T[((j % T.length) + T.length) % T.length]; }
function v3(a, off) { return new THREE.Vector3(a[0] + off.x, a[1] + off.y, a[2] + off.z); }
const tmp = new THREE.Vector3();
function renderAt(t) {
  const tr = CFG.tramos.find(x => t >= x.a && t < x.b) || CFG.tramos[CFG.tramos.length - 1];
  Object.values(instancias).forEach(S => S.g.visible = false);
  lupaEl.style.opacity = 0; maskEl.style.opacity = 0;
  if (!tr.set) { renderer.render(escena, cam); return; }
  const S = instancias[tr.set + ':' + tr.v]; S.g.visible = true;
  const lt = t - tr.a;
  escena.background = new THREE.Color(S.cielo); escena.fog = new THREE.Fog(S.cielo, 22, 48);
  sol_.intensity = 2.6 * (S.sol || 1);
  sol_.position.set(S.off.x + 6, 12, 8); sol_.target.position.copy(S.off);
  // tiros de cámara: uno por plano (beats); la cámara viaja al siguiente en .7 s y sigue derivando despacio
  const beats = tr.beats; let j = 0; for (let i = 0; i < beats.length; i++) if (t >= beats[i]) j = i;
  const lupaOn = tr.lupa && S.lupas[tr.lupa] && j === beats.length - 1 && beats.length > 1 || tr.lupa && beats.length === 1 && lt > .5;
  let A = tiroDe(S, j - 1 < 0 ? 0 : j - 1), B = tiroDe(S, j);
  let tb = beats[j], k = j === 0 ? 1 : ease((t - tb) / .7);
  if (lupaOn) { const L = S.lupas[tr.lupa]; B = orb(L, 4.6, 15, 12); A = tiroDe(S, j); tb = beats.length === 1 ? tr.a + .5 : tb; k = ease((t - tb) / .6); }
  if (!(S.sigue)) {
    const deriva = (t - tb) * .08;
    const pA = v3(A.p, S.off), pB = v3(B.p, S.off), mA = v3(A.m, S.off), mB = v3(B.m, S.off);
    cam.position.lerpVectors(pA, pB, k); tmp.lerpVectors(mA, mB, k);
    const dir = cam.position.clone().sub(tmp).normalize(); cam.position.addScaledVector(dir, -deriva);   // empuje lento hacia adentro
    cam.lookAt(tmp);
  }
  S.upd(lt, S.sigue ? cam : null, S.off);
  cam.updateMatrixWorld();
  renderer.render(escena, cam);
  if (lupaOn) {
    const L = S.lupas[tr.lupa]; const p = v3(L, S.off).project(cam);
    const x = (p.x * .5 + .5) * W, y = (-p.y * .5 + .5) * H, a = clamp((t - tb - .25) / .25, 0, 1);
    lupaEl.style.opacity = a; lupaEl.style.left = (x - 230) + 'px'; lupaEl.style.top = (y - 230) + 'px'; lupaEl.style.transform = `scale(${.6 + .4 * ease(a)})`;
    maskEl.style.opacity = a * .9; maskEl.style.background = `radial-gradient(circle at ${x}px ${y}px, rgba(0,0,0,0) 205px, rgba(20,16,30,.62) 215px)`;
  }
}
window.addEventListener('hf-seek', e => renderAt(e.detail.time));
window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
window.__hf.buildReady.maqueta = (async () => {
  try { await Promise.all(['900 80px MareaBlack', '800 80px MareaXB'].map(f => document.fonts.load(f))); } catch (e) {}
  // las texturas de texto se dibujaron antes de que cargaran las fuentes: se vuelven a dibujar
  Object.keys(instancias).forEach(k => { const S = instancias[k]; escena.remove(S.g); delete instancias[k]; });
  CFG.tramos.forEach((tr, i) => { if (tr.set) obtener(tr.set, tr.v, i); });
  renderAt(0);
})();
renderAt(0);
