// Ecrans dessines en direct dans des canvas (moniteurs, tablette, telephone, fenetre).
import * as THREE from 'three';
const MONO = '"JetBrains Mono",ui-monospace,Menlo,monospace', SANS = 'Inter,system-ui,sans-serif';
function surface(w, h) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const tex = new THREE.CanvasTexture(c); tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  return { g: c.getContext('2d'), tex, w, h };
}
function rr(g, x, y, w, h, r, fill) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); }
function chrome(g, w, title) {
  g.fillStyle = '#16233a'; g.fillRect(0, 0, w, 40);
  ['#f0836a', '#fbbf24', '#34d399'].forEach((c, i) => { g.beginPath(); g.arc(24 + i * 22, 20, 6, 0, 7); g.fillStyle = c; g.fill(); });
  g.fillStyle = '#a7b6cf'; g.font = '500 17px ' + MONO; g.fillText(title, 104, 26);
}
const CODE = `import { Agent } from "./agents";
import { syncDocs } from "./sync";

const rh = new Agent({
  nom: "chatbot-rh",
  sources: ["docs/ai/*.md"],
});

export async function repondre(q) {
  const ctx = await rh.chercher(q);
  if (!ctx.length) {
    return rh.passerAUnHumain(q);
  }
  return rh.rediger(q, ctx);
}

// tous les soirs
cron("0 2 * * *", async () => {
  const diff = await syncDocs();
  await rh.reindexer(diff);
});

app.get("/api/profil", (_, res) =>
  res.json({
    nom: "Mehdi Beghdadi",
    ville: "Cergy",
    stack: ["React", "Node.js"],
    disponible: true,
  }));
`.split('\n');
const TOK = /(\/\/.*$)|("[^"]*")|\b(import|from|const|new|export|async|function|await|if|return|true)\b|([A-Za-zÀ-ÿ_]+)(?=\()/g;
function line(g, s, x, y, cw) {
  g.fillStyle = '#d7e6fb'; g.fillText(s, x, y);
  for (const m of s.matchAll(TOK)) {
    g.fillStyle = m[1] ? '#7d93b5' : m[2] ? '#6ee7b7' : m[3] ? '#c4a6ff' : '#5fd8ee';
    rr(g, x + m.index * cw, y - 18, m[0].length * cw, 24, 0, '#0b1424');
    g.fillStyle = m[1] ? '#7d93b5' : m[2] ? '#6ee7b7' : m[3] ? '#c4a6ff' : '#5fd8ee'; g.fillText(m[0], x + m.index * cw, y);
  }
}
export function codeScreen() {
  const s = surface(1024, 602), g = s.g, LH = 29, total = CODE.reduce((a, l) => a + l.length + 6, 0);
  s.draw = t => {
    g.fillStyle = '#0b1424'; g.fillRect(0, 0, s.w, s.h);
    let n = (t * 22 + 330) % (total + 90), row = 0, rest = n;
    while (row < CODE.length - 1 && rest > CODE[row].length + 6) { rest -= CODE[row].length + 6; row++; }
    const top = Math.max(0, row - 16); g.font = '500 21px ' + MONO; const cw = g.measureText('0').width;
    for (let i = top; i <= row; i++) {
      const y = 78 + (i - top) * LH; g.fillStyle = '#4c5f7e'; g.fillText(String(i + 1).padStart(2), 18, y);
      const txt = i === row ? CODE[i].slice(0, Math.floor(rest)) : CODE[i]; line(g, txt, 66, y, cw);
      if (i === row && t % 1 < .6) { g.fillStyle = '#22d3ee'; g.fillRect(68 + txt.length * cw, y - 18, 11, 24); }
    }
    chrome(g, s.w, 'agent.ts'); s.tex.needsUpdate = true;
  };
  return s;
}
export function agentsScreen() {
  const s = surface(1024, 602), g = s.g;
  const N = [['Orchestrateur', 512, 300, 46, '#22d3ee'], ['Chatbot RH', 210, 165, 33, '#34d399'], ['Consultants', 225, 455, 33, '#60a5fa'], ['Docs .md', 815, 160, 33, '#a78bfa'], ['MyIntranet', 820, 450, 33, '#fbbf24']];
  s.draw = t => {
    g.fillStyle = '#0b1424'; g.fillRect(0, 0, s.w, s.h);
    N.slice(1).forEach((n, i) => {
      g.strokeStyle = 'rgba(125,211,252,.35)'; g.lineWidth = 3; g.beginPath(); g.moveTo(N[0][1], N[0][2]); g.lineTo(n[1], n[2]); g.stroke();
      const u0 = (t * .45 + i * .27) % 1, u = i % 2 ? u0 : 1 - u0;
      g.beginPath(); g.arc(N[0][1] + (n[1] - N[0][1]) * u, N[0][2] + (n[2] - N[0][2]) * u, 8, 0, 7); g.fillStyle = n[4]; g.fill();
    });
    g.textAlign = 'center'; g.font = '600 22px ' + SANS;
    N.forEach((n, i) => {
      const r = n[3] + Math.sin(t * 2 + i) * 2.5; g.beginPath(); g.arc(n[1], n[2], r + 11, 0, 7); g.fillStyle = n[4] + '2e'; g.fill();
      g.beginPath(); g.arc(n[1], n[2], r, 0, 7); g.fillStyle = n[4]; g.fill(); g.fillStyle = '#eef4ff'; g.fillText(n[0], n[1], n[2] + n[3] + 40);
    });
    g.textAlign = 'left'; chrome(g, s.w, 'agents'); s.tex.needsUpdate = true;
  };
  return s;
}
export function intranetScreen() {
  const s = surface(768, 476), g = s.g; g.fillStyle = '#eef3f8'; g.fillRect(0, 0, 768, 476);
  g.fillStyle = '#17304a'; g.fillRect(0, 0, 168, 476); g.fillStyle = '#fff'; g.font = '800 24px ' + SANS; g.fillText('MyIntranet', 18, 46);
  ['Consultants', 'Missions', 'CRA', 'Paie'].forEach((m, i) => { if (i === 2) rr(g, 10, 172, 148, 40, 9, '#22a6c4'); g.fillStyle = i === 2 ? '#fff' : '#a9bfd4'; g.font = '600 18px ' + SANS; g.fillText(m, 24, 108 + i * 45); });
  g.fillStyle = '#17304a'; g.font = '700 27px ' + SANS; g.fillText('Compte rendu d’activité', 196, 50);
  for (let r = 0; r < 5; r++) for (let c = 0; c < 7; c++) {
    const wk = c > 4; rr(g, 196 + c * 78, 84 + r * 72, 70, 62, 9, wk ? '#dbe4ec' : (r * 7 + c) < 24 ? '#8fdcbd' : '#ffffff');
    g.fillStyle = '#3d556c'; g.font = '600 17px ' + SANS; if (r * 7 + c < 31) g.fillText(String(r * 7 + c + 1), 207 + c * 78, 110 + r * 72);
  }
  s.tex.needsUpdate = true; return s;
}
export function phoneScreen() {
  const s = surface(300, 626), g = s.g; g.fillStyle = '#10202c'; g.fillRect(0, 0, 300, 626);
  rr(g, 20, 34, 260, 190, 22, '#2dd4bf'); g.fillStyle = '#06251f'; g.font = '800 48px ' + SANS; g.fillText('KZN', 42, 120); g.font = '700 32px ' + SANS; g.fillText('Street', 42, 160);
  [['#e6733a', '#60a5fa'], ['#a78bfa', '#fbbf24']].forEach((r, i) => r.forEach((c, j) => { rr(g, 20 + j * 136, 246 + i * 150, 124, 98, 18, c); rr(g, 20 + j * 136, 354 + i * 150, 84, 12, 6, '#5d7689'); }));
  rr(g, 100, 584, 100, 8, 4, '#d7e6fb'); s.tex.needsUpdate = true; return s;
}
export function windowView() { // Cergy la nuit : les douze colonnes de l'Axe Majeur et la passerelle rouge
  const s = surface(1024, 512), g = s.g, sky = g.createLinearGradient(0, 0, 0, 512);
  sky.addColorStop(0, '#0a1734'); sky.addColorStop(.6, '#234a86'); sky.addColorStop(1, '#6f8fbd'); g.fillStyle = sky; g.fillRect(0, 0, 1024, 512);
  let r = 7; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 110; i++) { g.fillStyle = `rgba(255,255,255,${.25 + rnd() * .6})`; const z = rnd() < .12 ? 3 : 1.7; g.fillRect(rnd() * 1024, rnd() * 270, z, z); }
  const mg = g.createRadialGradient(690, 110, 20, 690, 110, 130); mg.addColorStop(0, 'rgba(255,246,220,.5)'); mg.addColorStop(1, 'rgba(255,246,220,0)'); g.fillStyle = mg; g.fillRect(540, 0, 300, 260);
  g.beginPath(); g.arc(690, 110, 30, 0, 7); g.fillStyle = '#fdf3d8'; g.fill();
  for (let x = 0; x < 1024;) { const w = 34 + rnd() * 52, h = 30 + rnd() * 74; g.fillStyle = '#172c50'; g.fillRect(x, 400 - h, w, h + 112); for (let y = 408 - h; y < 392; y += 13) for (let k = 6; k < w - 8; k += 12) if (rnd() < .3) { g.fillStyle = '#ffd48a'; g.fillRect(x + k, y, 5, 6); } x += w + 2; }
  g.fillStyle = '#0f2140'; g.fillRect(0, 400, 1024, 112);
  for (let i = 0; i < 12; i++) { const x = 330 + i * 31, gr = g.createLinearGradient(0, 250, 0, 410); gr.addColorStop(0, '#cfdcf0'); gr.addColorStop(1, '#fff0cc'); g.fillStyle = gr; g.fillRect(x, 262, 11, 146); }
  g.fillStyle = '#dbe5f3'; g.fillRect(318, 406, 374, 8); g.fillStyle = '#d8402f'; g.fillRect(0, 442, 1024, 7); for (let x = 8; x < 1024; x += 40) g.fillRect(x, 430, 4, 40);
  s.tex.needsUpdate = true; return s;
}
