// Regard: the panel injected into the visited page. Reads the page's own paragraphs, draws the reading
// focus over them, reads aloud, navigates, scans for dyslexia, reads images (OCR) and follows the eyes
// (the camera runs in the extension's offscreen engine). Wrapped in a function: the file can be injected
// again on the same page, which then just opens or closes the panel.
(() => {
if (window.__regard) { window.__regard.toggle(); return; }
// After the extension is reloaded or updated, the copy already on the page is cut off from it (its buttons
// would do nothing) and lives in another world, so it is not seen above: tell it to leave, and remove its panel.
document.dispatchEvent(new CustomEvent('regard-replaced'));
document.querySelectorAll('regard-root').forEach(el => el.remove());
const api = {}; window.__regard = api;

const URL_ = p => chrome.runtime.getURL(p);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const median = a => { const s = [...a].sort((x, y) => x - y); return s[s.length >> 1]; };
const reduceMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const cleanup = [];                                   // functions run when Regard is closed
const on = (target, type, fn, opts) => { target.addEventListener(type, fn, opts); cleanup.push(() => target.removeEventListener(type, fn, opts)); };

// =====================================================================================
// Settings (chrome.storage: they follow the user from site to site)
// =====================================================================================
const DEFAULTS = { mode: 'para', focusStyle: 'spot', scale: 100, dys: false, comfort: false, gain: 1, stab: 3,
  autoDys: true, showHard: false, blinkGesture: true, autoscroll: true, continuous: true, dot: false };
let S = { ...DEFAULTS };
const save = () => chrome.storage.local.set({ settings: S });

// =====================================================================================
// Fonts: loaded from the extension as data (page CSP cannot block them), named "Regard …"
// =====================================================================================
const FONTS = [
  ['Regard Poppins', 'poppins-latin-600-normal', 600], ['Regard Poppins', 'poppins-latin-700-normal', 700],
  ['Regard Inter', 'inter-latin-400-normal', 400], ['Regard Inter', 'inter-latin-500-normal', 500], ['Regard Inter', 'inter-latin-600-normal', 600],
  ['Regard Plex Arabic', 'ibm-plex-sans-arabic-arabic-400-normal', 400], ['Regard Plex Arabic', 'ibm-plex-sans-arabic-arabic-600-normal', 600],
  ['Regard OpenDyslexic', 'opendyslexic-latin-400-normal', 400], ['Regard OpenDyslexic', 'opendyslexic-latin-700-normal', 700],
];
const addedFonts = [];
const fontsReady = Promise.all(FONTS.map(async ([family, file, weight]) => {
  try {
    const buf = await (await fetch(URL_(`fonts/${file}.woff2`))).arrayBuffer();
    const f = new FontFace(family, buf, { weight: String(weight) }); await f.load(); document.fonts.add(f); addedFonts.push(f);
  } catch {}
}));

// =====================================================================================
// Shadow root: the panel and every overlay
// =====================================================================================
const host = document.createElement('regard-root');
host.style.cssText = 'all:initial !important; position:fixed !important; inset:0 !important; z-index:2147483647 !important; pointer-events:none !important; display:block !important;';
const shadow = host.attachShadow({ mode: 'open' });
const ICONS = {
  mark: '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="currentColor" d="M24 3a21 21 0 0 0-21 21 21 21 0 0 0 21 21h18.5a2.5 2.5 0 0 0 1.8-4.3l-3.2-3.2A21 21 0 0 0 24 3Zm0 8a13 13 0 1 1 0 26 13 13 0 0 1 0-26Z"/><path fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" d="M17.5 21a7 7 0 0 1 6-5.8"/><path fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" d="m33 33 8 8"/></svg>',
  cam: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" d="M3 8a2 2 0 0 1 2-2h2l1.5-2h7L17 6h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/><circle cx="12" cy="12.5" r="3.5" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
  mouse: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="3" width="12" height="18" rx="6" fill="none" stroke="currentColor" stroke-width="2"/><path stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M12 7v3"/></svg>',
  speak: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M3 9v6h4l5 5V4L7 9H3zm13.5 3A4.5 4.5 0 0014 8v8a4.5 4.5 0 002.5-4z"/></svg>',
  stop: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/></svg>',
  reset: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M4 12a8 8 0 1 0 2.4-5.7M4 4v4h4"/></svg>',
  scan: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M8 9h8M8 12h8M8 15h5"/></svg>',
  target: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="3" fill="currentColor"/></svg>',
  min: '<svg viewBox="0 0 24 24" aria-hidden="true"><path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" d="M6 12h12"/></svg>',
  close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path stroke="currentColor" stroke-width="2.2" stroke-linecap="round" d="M6 6l12 12M18 6 6 18"/></svg>',
  up: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="m6 15 6-6 6 6"/></svg>',
  down: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="m6 9 6 6 6-6"/></svg>',
};
shadow.innerHTML = `
<section class="panel" id="panel" role="region" aria-label="Regard, lecteur d'aide à la lecture" lang="fr">
  <div class="head">
    <div class="brand">${ICONS.mark}<div><b>Regard</b><small>par Qally</small></div></div>
    <button class="btn icon" id="minimize" type="button" aria-label="Réduire le panneau" title="Réduire">${ICONS.min}</button>
    <button class="btn icon" id="close" type="button" aria-label="Fermer Regard (Alt+Maj+R)" title="Fermer">${ICONS.close}</button>
  </div>
  <div class="body">
    <p id="status" role="status" aria-live="polite"></p>
    <div class="plan" id="planBar">
      <div class="planTop"><b id="planName">Gratuit</b><span id="planLeft">…</span><button class="link" id="plansBtn" type="button">Offres</button></div>
      <div class="progress" role="progressbar" id="planMeterBar" aria-label="Jetons utilisés aujourd'hui" aria-valuemin="0"><i id="planMeter"></i></div>
      <p class="note" id="planNote">Images : 5 jetons · regard : 1 jeton par minute. Lecture, navigation et affichage : gratuits.</p>
    </div>
    <div class="row">
      <button class="btn primary grow" id="cam" type="button" aria-pressed="false">${ICONS.cam}<span>Activer la caméra</span></button>
      <button class="btn" id="mouse" type="button" aria-pressed="false" title="La souris joue le rôle du regard">${ICONS.mouse}<span>Souris</span></button>
    </div>
    <div class="row">
      <button class="btn ink grow" id="speak" type="button" aria-pressed="false" title="Alt+L">${ICONS.speak}<span>Lire</span></button>
      <button class="btn danger grow" id="reset" type="button" title="Alt+R : tous les réglages par défaut, avec Annuler">${ICONS.reset}<span>Réinitialiser</span></button>
    </div>
    <button class="btn" id="permBtn" type="button" hidden>${ICONS.cam}<span>Autoriser la caméra (une seule fois)</span></button>

    <div class="card" id="navCard">
      <h2><span><span class="eyebrow">01</span>Navigation</span><small id="pos">—</small></h2>
      <div class="row">
        <button class="btn grow" id="prev" type="button" title="Alt+↑">${ICONS.up}<span>Précédent</span></button>
        <button class="btn grow" id="next" type="button" title="Alt+↓">${ICONS.down}<span>Suivant</span></button>
        <button class="btn grow" id="nextH" type="button" title="Alt+T (Maj : titre précédent)">Titre suivant</button>
      </div>
      <p class="note" id="readSummary"></p>
    </div>

    <div class="card">
      <h2><span><span class="eyebrow">02</span>Affichage</span></h2>
      <div class="two">
        <label class="f">Focus
          <select class="field" id="mode"><option value="para">Paragraphe</option><option value="band">Bande de lecture</option><option value="none">Aucun</option></select>
        </label>
        <label class="f">Style
          <select class="field" id="focusStyle"><option value="spot">Projecteur</option><option value="frame">Cadre seul</option></select>
        </label>
      </div>
      <div class="size" style="margin-top:10px">
        <button class="btn icon" id="smaller" type="button" aria-label="Texte plus petit">A−</button>
        <output id="scaleOut" aria-live="polite">100 %</output>
        <button class="btn icon" id="bigger" type="button" aria-label="Texte plus grand">A+</button>
        <span class="note" style="margin:0">taille du texte de la page</span>
      </div>
      <div class="row" style="margin-top:10px">
        <button class="btn grow" id="dyslexic" type="button" aria-pressed="false">OpenDyslexic</button>
        <button class="btn grow" id="comfort" type="button" aria-pressed="false">Espacements</button>
      </div>
    </div>

    <div class="card">
      <h2><span><span class="eyebrow">03</span>Scanner dyslexie</span></h2>
      <div class="score"><b id="scoreVal">—</b><span id="scoreText">analyse de la page…</span></div>
      <ul class="scan" id="scanList"></ul>
      <div class="checks">
        <label class="check"><input type="checkbox" id="autoDys"> OpenDyslexic automatique si le texte est difficile (score sous 70)</label>
        <label class="check"><input type="checkbox" id="showHard"> Souligner les mots difficiles</label>
      </div>
    </div>

    <div class="card" id="ocrCard">
      <h2><span><span class="eyebrow">04</span>Image vers texte</span><small id="ocrConf"></small></h2>
      <div class="row">
        <label class="btn file grow">${ICONS.scan}<span>Choisir une image</span><input type="file" id="ocrFile" accept="image/*"></label>
        <button class="btn" id="ocrBack" type="button" hidden>Revenir à la page</button>
      </div>
      <p class="note" id="ocrHint">Ou clic droit sur une image de la page → « Lire cette image avec Regard », ou collez une image (Ctrl+V).</p>
      <div class="progress" id="ocrProg" hidden><i></i></div>
      <div id="ocrOut" hidden>
        <div class="owrap" style="margin-top:10px"><img id="ocrImg" alt=""><div class="oboxes" id="ocrBoxes" role="group" aria-label="Blocs de texte sur l'image"></div></div>
        <div class="otext" id="ocrText" dir="auto" aria-label="Texte reconnu"></div>
      </div>
    </div>

    <div class="card">
      <h2><span><span class="eyebrow">05</span>Caméra</span><small id="fps"></small></h2>
      <img class="mini" id="mini" alt="Image de la caméra avec les repères des yeux" hidden>
      <div class="meters" id="meters"></div>
      <p class="note" id="precision">Caméra éteinte. Sans caméra, utilisez « Souris » ou le clavier.</p>
      <div class="range"><span>Sensibilité</span><output id="gainOut">×1,0</output><input type="range" id="gain" min="0.6" max="2.4" step="0.1" aria-label="Sensibilité du suivi"></div>
      <div class="range"><span>Stabilité</span><output id="stabOut">3</output><input type="range" id="stab" min="1" max="5" step="1" aria-label="Stabilité du suivi"></div>
      <div class="row" style="margin-top:6px"><button class="btn grow" id="recal" type="button" hidden>${ICONS.target}<span>Recalibrer</span></button></div>
      <div class="checks">
        <label class="check"><input type="checkbox" id="blinkGesture"> Clignement long (½ s) : lire / arrêter</label>
        <label class="check"><input type="checkbox" id="autoscroll"> Défilement quand je regarde en bas</label>
        <label class="check"><input type="checkbox" id="continuous"> Lecture continue au paragraphe suivant</label>
        <label class="check"><input type="checkbox" id="dot"> Montrer le point du regard</label>
      </div>
    </div>

    <details class="card">
      <summary>Raccourcis clavier</summary>
      <ul class="keys">
        <li><kbd>Alt+L</kbd> lire / arrêter</li>
        <li><kbd>Alt+↓</kbd><kbd>Alt+↑</kbd> paragraphe suivant / précédent</li>
        <li><kbd>Alt+T</kbd> titre suivant (<kbd>Maj</kbd> : précédent)</li>
        <li><kbd>Alt+R</kbd> réinitialiser les réglages</li>
        <li><kbd>Échap</kbd> arrêter la lecture</li>
        <li><kbd>Alt+Maj+R</kbd> ouvrir / fermer Regard</li>
      </ul>
    </details>
  </div>
</section>
<button class="pill" id="pill" type="button" hidden aria-label="Ouvrir le panneau Regard">${ICONS.mark}<span>Regard</span></button>
<div class="spot" id="spot"></div><div class="band" id="band"></div><div class="gdot" id="gdot"></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<div class="screen" id="preflight" role="dialog" aria-modal="true" aria-labelledby="pfTitle" lang="fr">
  <div class="sheet">
    <h2 id="pfTitle">Vérification avant calibration</h2>
    <p class="lead">Tout doit passer au vert : lumière de face, visage centré, à 50–70 cm de l'écran.</p>
    <div class="pf"><img class="big" id="big" alt="Image de la caméra avec les repères des yeux et des iris"><ul class="cl" id="checklist"></ul></div>
    <div class="row"><button class="btn primary big2" id="goCalib" type="button" disabled>Lancer la calibration</button><button class="btn big2" id="pfCancel" type="button">Annuler</button></div>
  </div>
</div>
<div class="screen" id="calib" aria-live="polite" lang="fr"><div class="cbar" id="calibBar"></div><div class="target" id="target"></div><p class="cmsg" id="calibMsg"></p></div>
<div class="screen" id="results" role="dialog" aria-modal="true" aria-labelledby="rTitle" lang="fr">
  <div class="sheet res">
    <h2 id="rTitle">Calibration terminée <span class="chip" id="grade"></span></h2>
    <p class="lead" id="gradeText"></p>
    <svg id="resSvg" role="img" aria-label="Points visés et positions estimées du regard"></svg>
    <ul class="tips" id="tips"></ul>
    <div class="row"><button class="btn primary big2" id="startReading" type="button">Commencer la lecture</button><button class="btn big2" id="redo" type="button">Recommencer</button></div>
  </div>
</div>`;
const $ = id => shadow.getElementById(id);
const say = msg => { $('status').textContent = msg; };
let toastTimer = 0;
function toast(msg, ms = 2600, action = null) {
  const t = $('toast'); t.replaceChildren(Object.assign(document.createElement('span'), { textContent: msg }));
  if (action) { const b = Object.assign(document.createElement('button'), { className: 'btn', type: 'button', textContent: action.label });
    b.onclick = () => { t.classList.remove('on'); action.run(); }; t.append(b); }
  t.classList.add('on'); clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('on'), ms);
}
const btnLabel = (id, icon, text) => { $(id).innerHTML = `${ICONS[icon]}<span>${text}</span>`; };
const showScreen = id => { $(id).classList.add('on'); $(id).querySelector('.btn.primary:not([disabled])')?.focus(); };
const hideScreen = id => $(id).classList.remove('on');
const isOn = id => $(id).classList.contains('on');

// =====================================================================================
// The page's paragraphs ("blocks")
// =====================================================================================
const BLOCK = 'p,li,h1,h2,h3,h4,h5,h6,blockquote,dd,dt,figcaption,pre,td,th,summary,caption,[role=heading]';
const SKIP = 'nav,footer,aside,[role=navigation],[role=contentinfo],[role=complementary],[role=search],[role=menu],[role=menubar],[role=toolbar],[aria-hidden=true],script,style,noscript,template,svg,regard-root';
let pageBlocks = [];
const isHeading = el => /^H[1-6]$/.test(el.tagName) || el.getAttribute('role') === 'heading' || el.classList?.contains('h');
function visible(el) {
  const r = el.getBoundingClientRect();
  if (r.width < 4 || r.height < 4) return false;
  const cs = getComputedStyle(el);
  return cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.05;
}
function collectBlocks() {
  const root = document.querySelector('main, [role=main]') || document.body;
  const out = [];
  for (const el of root.querySelectorAll(BLOCK)) {
    if (el.closest(SKIP) || host.contains(el)) continue;
    if (el.querySelector(BLOCK)) continue;                                    // keep the innermost block only
    const t = el.textContent.replace(/\s+/g, ' ').trim();
    if (t.length < (isHeading(el) ? 2 : 25)) continue;                        // menus, buttons, short list items
    if (!visible(el)) continue;
    out.push(el);
  }
  if (out.length < 3) {                                                       // pages built only with <div>: blocks = elements holding long text
    const seen = new Set(out), walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      if (n.data.trim().length < 60) continue;
      const el = n.parentElement;
      if (!el || seen.has(el) || el.closest(SKIP) || host.contains(el) || !visible(el)) continue;
      seen.add(el); out.push(el);
    }
    out.sort((a, b) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
  }
  for (const el of pageBlocks) if (!out.includes(el)) { el.removeAttribute('data-regard-b'); restoreSize(el); }
  for (const el of out) el.setAttribute('data-regard-b', '');
  pageBlocks = out;
  applyScale();
}
let refreshTimer = 0;
const observer = new MutationObserver(muts => {
  if (muts.every(m => host.contains(m.target) || m.target === host)) return;
  clearTimeout(refreshTimer); refreshTimer = setTimeout(() => { collectBlocks(); scheduleScan(); }, 900);
});

// Which list is being read: the page, or the text of an image (OCR).
let docMode = 'page';
const blocks = () => (docMode === 'ocr' ? [...$('ocrText').children] : pageBlocks);

// =====================================================================================
// Gaze math: eye + head pose -> screen point, fitted by calibration (same as the Regard page)
// =====================================================================================
const isBlink = (r, refOpen) => (r.hasBs ? r.blink > 0.45 : !!refOpen && r.open < 0.55 * refOpen);
function features(r) {
  const { h, v, open, head, bsH, bsV } = r;
  return [1, r.hA, r.vA, r.hB, r.vB, open, bsH, bsV, bsH * bsH, bsV * bsV, bsH * bsV,
    h * h, v * v, h * v, h * head[2], v * head[3], ...head, ...r.nose, r.iod];
}
function solve(A, b) {
  const n = b.length, M = A.map((r, i) => [...r, b[i]]);
  for (let c = 0; c < n; c++) {
    let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
    [M[c], M[p]] = [M[p], M[c]];
    if (Math.abs(M[c][c]) < 1e-12) continue;
    for (let r = 0; r < n; r++) { if (r === c) continue; const k = M[r][c] / M[c][c]; for (let j = c; j <= n; j++) M[r][j] -= k * M[c][j]; }
  }
  return M.map((r, i) => (Math.abs(r[i]) < 1e-12 ? 0 : r[n] / r[i]));
}
function fitModel(samples, lambda = 0.02) {
  const X = samples.map(s => features(s.r)), n = X.length, d = X[0].length, mean = Array(d).fill(0), sd = Array(d).fill(1);
  for (let j = 1; j < d; j++) {
    let s = 0; for (const r of X) s += r[j]; mean[j] = s / n;
    let q = 0; for (const r of X) q += (r[j] - mean[j]) ** 2; sd[j] = Math.max(1e-4, Math.sqrt(q / n));
  }
  const A = Array.from({ length: d }, () => Array(d).fill(0)), bx = Array(d).fill(0), by = Array(d).fill(0), z = Array(d);
  X.forEach((r, k) => {
    for (let j = 0; j < d; j++) z[j] = j ? (r[j] - mean[j]) / sd[j] : 1;
    for (let i = 0; i < d; i++) { bx[i] += z[i] * samples[k].x; by[i] += z[i] * samples[k].y; for (let j = i; j < d; j++) A[i][j] += z[i] * z[j]; }
  });
  for (let i = 0; i < d; i++) { for (let j = 0; j < i; j++) A[i][j] = A[j][i]; if (i) A[i][i] += lambda * n; }
  const wx = solve(A, bx), wy = solve(A, by);
  return r => {
    const f = features(r); let x = 0, y = 0;
    for (let j = 0; j < d; j++) { const v = j ? (f[j] - mean[j]) / sd[j] : 1; x += wx[j] * v; y += wy[j] * v; }
    return { x, y };
  };
}
function cvFit(samples) {
  const groups = [...new Set(samples.filter(s => s.g >= 0).map(s => s.g))];
  let best = { lambda: 0.02, err: null, oof: [] };
  if (groups.length >= 5) for (const lambda of [0.002, 0.007, 0.02, 0.06, 0.2]) {
    const errs = [], oof = [];
    for (const g of groups) {
      const test = samples.filter(s => s.g === g), m = fitModel(samples.filter(s => s.g !== g), lambda), pr = test.map(s => m(s.r));
      const px = median(pr.map(p => p.x)), py = median(pr.map(p => p.y));
      oof.push({ px, py, x: test[0].x, y: test[0].y });
      errs.push(Math.hypot(px - test[0].x, py - test[0].y));
    }
    const e = median(errs);
    if (best.err === null || e < best.err) best = { lambda, err: e, oof };
  }
  const raw = fitModel(samples, best.lambda), stretch = gainCorrection(best.oof);
  return { model: r => stretch(raw(r)), ...best };
}
function gainCorrection(oof) {
  const id = p => p;
  if (oof.length < 5) return id;
  const axis = (a, b) => {
    const ma = a.reduce((s, v) => s + v, 0) / a.length, mb = b.reduce((s, v) => s + v, 0) / b.length;
    let cov = 0, va = 0; a.forEach((v, i) => { cov += (v - ma) * (b[i] - mb); va += (v - ma) ** 2; });
    const s = va > 1e-6 ? cov / va : 1, k = Math.max(0.9, Math.min(2.2, 1 + 0.85 * (s - 1)));
    return { k, ma, mb };
  };
  const X = axis(oof.map(o => o.px), oof.map(o => o.x)), Y = axis(oof.map(o => o.py), oof.map(o => o.y));
  return p => ({ x: X.mb + X.k * (p.x - X.ma), y: Y.mb + Y.k * (p.y - Y.ma) });
}
function fixationFilter(radius = 70, maxN = 14, confirm = 3) {
  let c = null, n = 0, pend = [];
  return p => {
    if (!c) { c = { ...p }; n = 1; return c; }
    if (Math.hypot(p.x - c.x, p.y - c.y) < radius) { n = Math.min(n + 1, maxN); c = { x: c.x + (p.x - c.x) / n, y: c.y + (p.y - c.y) / n }; pend = []; return c; }
    pend.push(p);
    const m = { x: pend.reduce((s, q) => s + q.x, 0) / pend.length, y: pend.reduce((s, q) => s + q.y, 0) / pend.length };
    if (pend.some(q => Math.hypot(q.x - m.x, q.y - m.y) > radius)) pend = [p];
    else if (pend.length >= confirm) { c = m; n = pend.length; pend = []; }
    return c;
  };
}
function cleanPoint(list, checkEyes = true) {
  if (list.length < 5) return list;
  const openMed = median(list.map(r => r.open));
  let out = list.filter(r => r.open > 0.6 * openMed && !(r.hasBs && r.blink > 0.45));
  if (checkEyes) for (const k of ['h', 'v']) {
    const m = median(out.map(r => r[k])), mad = Math.max(1e-4, median(out.map(r => Math.abs(r[k] - m))));
    out = out.filter(r => Math.abs(r[k] - m) < 3 * mad);
  }
  return out;
}
function oneEuro(minCutoff = 0.6, beta = 0.004, dCutoff = 1) {
  let x = null, dx = 0, last = 0;
  const alpha = (c, dt) => 1 / (1 + 1 / (2 * Math.PI * c * dt));
  return (v, now) => {
    if (x === null) { x = v; last = now; return v; }
    const dt = Math.max(1e-3, (now - last) / 1000); last = now;
    dx += alpha(dCutoff, dt) * ((v - x) / dt - dx);
    x += alpha(minCutoff + beta * Math.abs(dx), dt) * (v - x);
    return x;
  };
}
const smoother = (minCutoff = 0.6) => { const fx = oneEuro(minCutoff), fy = oneEuro(minCutoff); return (p, now) => ({ x: fx(p.x, now), y: fy(p.y, now) }); };

// =====================================================================================
// Focus engine: which block is looked at
// =====================================================================================
const DWELL_MS = 300;
let active = false, source = null, gaze = null, candidate = null, since = 0, bandY = null, focusP = null, focusKind = null;

// On a real site the targets are many small blocks close together (a line of a list is ~25 px), and webcam
// gaze wanders by about `precisionPx` around the point looked at. So the block is chosen from the median of
// the gaze points of the last half second, which is much steadier than any single point, and it must stay
// the same for DWELL_MS. No "sticky" margin around the focused block: it would swallow the next lines.
const WINDOW_MS = 450;
let gazeWin = [];
const gazeSpread = () => (source === 'cam' ? Math.max(30, Math.min(140, precisionPx)) : 12);   // the mouse is exact
// The real extent of a block's text: the union of its line boxes. The element's own box can be much wider,
// for example a paragraph whose lines wrap around a floated image still has a box running under the image.
// Measured once per animation frame.
const textRange = document.createRange();
let rectCache = new Map();
function textRect(el) {
  const hit = rectCache.get(el); if (hit) return hit;
  let out = null;
  try {
    textRange.selectNodeContents(el);
    let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
    for (const q of textRange.getClientRects()) {
      if (q.width < 1 || q.height < 1) continue;
      l = Math.min(l, q.left); t = Math.min(t, q.top); r = Math.max(r, q.right); b = Math.max(b, q.bottom);
    }
    if (r > l) out = { left: l, top: t, right: r, bottom: b, width: r - l, height: b - t };
  } catch {}
  out ||= el.getBoundingClientRect();
  rectCache.set(el, out);
  return out;
}
function blockAt(x, y) {                      // forgiving: take the nearest block, mostly by vertical distance
  let best = null, bestD = Infinity;
  for (const p of blocks()) {
    const b = textRect(p);
    if (b.bottom < -80 || b.top > innerHeight + 80 || !b.height) continue;
    const dy = y < b.top ? b.top - y : y > b.bottom ? y - b.bottom : 0;
    const dx = x < b.left - 120 ? b.left - 120 - x : x > b.right + 120 ? x - b.right - 120 : 0;
    const d = dy + dx * 0.5 - (p === focusP ? 8 : 0);       // a slight preference for the block being read
    if (d < bestD) { bestD = d; best = p; }
  }
  return bestD < Math.max(90, gazeSpread() * 1.3) ? best : null;
}
/** True when the point is on Regard's panel or pill: the gaze is there, not on the page. (Not the short messages:
 *  they sit over the bottom of the page for several seconds and would block the gaze there.) */
function onRegardUi(x, y) {
  for (const id of ['panel', 'pill']) {
    const el = $(id); if (el.hidden) continue;
    const r = el.getBoundingClientRect();
    if (x >= r.left - 10 && x <= r.right + 10 && y >= r.top - 10 && y <= r.bottom + 10) return true;
  }
  return false;
}
function setFocus(p, kind) {
  if (p === focusP && kind === focusKind) return;
  if (focusP && docMode === 'ocr') focusP.classList?.remove('focus');
  focusP = p; focusKind = p ? kind : null;
  if (p && docMode === 'ocr') p.classList.add('focus');
}
function onGaze(p) {
  gaze = p;
  if (S.mode === 'band') { bandY = p.y; setFocus(null); return; }
  if (S.mode === 'none') return;
  if (onRegardUi(p.x, p.y)) { gazeWin = []; return; }        // reading the panel: keep the page focus where it is
  if (source !== 'cam') { const z = blockAt(p.x, p.y); if (z) setFocus(z, 'gaze'); return; }   // the mouse is exact
  const now = performance.now();
  gazeWin.push({ t: now, x: p.x, y: p.y });
  while (gazeWin.length && now - gazeWin[0].t > WINDOW_MS) gazeWin.shift();
  if (gazeWin.length < 4) return;
  const med = k => { const a = gazeWin.map(q => q[k]).sort((u, v) => u - v), m = a.length >> 1; return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2; };
  const z = blockAt(med('x'), med('y'));
  if (z !== candidate) { candidate = z; since = now; return; }
  if (z && z !== focusP && now - since >= DWELL_MS) setFocus(z, 'gaze');
}

// =====================================================================================
// Read aloud, word by word (CSS Custom Highlight API: the page text is never changed)
// =====================================================================================
let speechOn = false, speaking = null;
const HL = () => (docMode === 'ocr' ? 'regard-ocr-word' : 'regard-word');
function textMap(p) {
  let text = ''; const map = [];
  (function walk(n) { for (const c of n.childNodes) {
    if (c.nodeType === 3) { map.push({ node: c, start: text.length }); text += c.data; }
    else if (c.nodeName === 'BR') text += '\n';
    else if (c.nodeType === 1 && !/^(SCRIPT|STYLE|NOSCRIPT|SVG)$/i.test(c.nodeName)) walk(c);
  } })(p);
  return { text, map };
}
function markWord(map, text, idx, len) {
  if (!window.CSS?.highlights) return;
  if (!len) len = (text.slice(idx).match(/^\S+/) || [' '])[0].length;
  const e = [...map].reverse().find(m => m.start <= idx);
  if (!e || idx - e.start >= e.node.data.length) return;
  const r = new Range(); r.setStart(e.node, idx - e.start); r.setEnd(e.node, Math.min(e.node.data.length, idx - e.start + len));
  CSS.highlights.set(HL(), new Highlight(r));
}
const clearWord = () => { CSS.highlights?.delete('regard-word'); CSS.highlights?.delete('regard-ocr-word'); };
function langOf(p) {
  const t = p.textContent;
  if ((t.match(/[؀-ۿ]/g) || []).length * 2 > (t.match(/[A-Za-zÀ-ÿ]/g) || []).length) return 'ar';
  const l = (p.closest?.('[lang]')?.getAttribute('lang') || document.documentElement.lang || 'fr').toLowerCase();
  return l.split('-')[0] || 'fr';
}
const VOICE_LANG = { fr: 'fr-FR', ar: 'ar-SA', en: 'en-US', es: 'es-ES', de: 'de-DE', it: 'it-IT' };
function voiceFor(lang) {
  const vs = speechSynthesis.getVoices().filter(v => v.lang.toLowerCase().startsWith(lang));
  return vs.find(v => /natural|online|neural|google/i.test(v.name)) || vs[0] || null;
}
const nextOf = p => { const list = blocks(), i = list.indexOf(p); return i >= 0 ? list[i + 1] : null; };
function speakP(p) {
  const { text, map } = textMap(p);
  if (!text.trim()) { const n = nextOf(p); return n && speechOn ? speakP(n) : stopSpeech(); }
  const u = new SpeechSynthesisUtterance(text), lang = langOf(p), v = voiceFor(lang);
  u.lang = VOICE_LANG[lang] || lang; if (v) u.voice = v;
  if (!v && lang === 'ar') toast('Aucune voix arabe installée sur cet ordinateur (Paramètres Windows → Heure et langue → Voix).', 5000);
  u.onboundary = e => { if (!e.name || e.name === 'word') markWord(map, text, e.charIndex, e.charLength); };
  u.onend = u.onerror = () => {
    if (speaking !== p) return;
    p.classList?.remove('voice'); speaking = null; clearWord();
    const n = nextOf(p);
    if (speechOn && S.continuous && n) speakP(n); else stopSpeech();
  };
  speaking = p; if (docMode === 'ocr') p.classList.add('voice');
  const b = p.getBoundingClientRect();
  if (docMode === 'page' && (b.top < 60 || b.bottom > innerHeight)) p.scrollIntoView({ behavior: reduceMotion() ? 'auto' : 'smooth', block: 'center' });
  if (docMode === 'ocr') p.scrollIntoView({ block: 'nearest' });
  speechSynthesis.speak(u);
}
const firstVisible = () => blocks().find(x => { const b = x.getBoundingClientRect(); return b.bottom > 60 && b.top < innerHeight; });
function startSpeech(from) {
  const p = from || focusP || (bandY !== null && blockAt(innerWidth / 2, bandY)) || firstVisible();
  if (!p) return toast('Rien à lire sur cette page.');
  speechOn = true; $('speak').setAttribute('aria-pressed', 'true'); btnLabel('speak', 'stop', 'Arrêter');
  speechSynthesis.cancel(); speaking = null; speakP(p);
}
function stopSpeech() {
  speechOn = false; $('speak').setAttribute('aria-pressed', 'false'); btnLabel('speak', 'speak', 'Lire');
  const s = speaking; speaking = null; s?.classList?.remove('voice'); speechSynthesis.cancel(); clearWord();
}
const toggleSpeech = () => (speechOn ? stopSpeech() : startSpeech());
speechSynthesis.getVoices();

// =====================================================================================
// Navigation: keyboard, buttons and OCR boxes share one "go to this block" path
// =====================================================================================
function goTo(p) {
  if (!p) return;
  p.scrollIntoView({ behavior: reduceMotion() ? 'auto' : 'smooth', block: docMode === 'ocr' ? 'nearest' : 'center' });
  candidate = p; setFocus(p, 'nav');
  const list = blocks(), kind = isHeading(p) ? 'Titre' : 'Paragraphe', t = p.textContent.replace(/\s+/g, ' ').trim();
  say(`${kind} ${list.indexOf(p) + 1} sur ${list.length} : ${t.slice(0, 90)}${t.length > 90 ? '…' : ''}`);
  if (speechOn) { stopSpeech(); startSpeech(p); }
}
const currentP = () => speaking || focusP || firstVisible();
function step(dir, headingsOnly = false) {
  const list = blocks(), cur = currentP(), i = cur ? list.indexOf(cur) : -1;
  if (!list.length) return toast('Aucun paragraphe trouvé sur cette page.');
  for (let k = i + dir; k >= 0 && k < list.length; k += dir) if (!headingsOnly || isHeading(list[k])) return goTo(list[k]);
  toast(headingsOnly ? (list.some(isHeading) ? 'Plus de titre dans ce sens.' : 'Aucun titre détecté.') : dir > 0 ? 'Fin du texte.' : 'Début du texte.');
}
$('prev').onclick = () => step(-1);
$('next').onclick = () => step(1);
$('nextH').onclick = e => step(e.shiftKey ? -1 : 1, true);

// =====================================================================================
// Display: focus style, text size, OpenDyslexic, spacing
// =====================================================================================
const root = document.documentElement;
function restoreSize(el) {
  if (el.dataset.regardFs === undefined) return;
  el.style.removeProperty('font-size'); el.style.removeProperty('line-height');
  if (el.dataset.regardFs) el.style.setProperty('font-size', el.dataset.regardFs);
  delete el.dataset.regardFs;
}
function applyScale() {
  const k = S.scale / 100;
  for (const el of pageBlocks) {
    if (k === 1) { restoreSize(el); continue; }
    if (el.dataset.regardFs === undefined) { el.dataset.regardFs = el.style.getPropertyValue('font-size'); el.dataset.regardBase = parseFloat(getComputedStyle(el).fontSize); }
    el.style.setProperty('font-size', (+el.dataset.regardBase * k).toFixed(1) + 'px', 'important');
    el.style.setProperty('line-height', '1.6', 'important');
  }
  $('scaleOut').textContent = S.scale + ' %';
}
function setScale(v) { S.scale = Math.max(80, Math.min(250, v)); applyScale(); save(); scheduleScan(); }
$('bigger').onclick = () => setScale(S.scale + 10);
$('smaller').onclick = () => setScale(S.scale - 10);
let dysAuto = false, dysManual = false;
function setDyslexic(v, { auto = false } = {}) {
  root.classList.toggle('regard-dys', v); host.classList.toggle('dys', v); $('dyslexic').setAttribute('aria-pressed', v);
  dysAuto = v && auto;
  if (!auto) { S.dys = v; save(); }
}
$('dyslexic').onclick = () => { dysManual = true; setDyslexic(!root.classList.contains('regard-dys')); say(root.classList.contains('regard-dys') ? 'Police OpenDyslexic activée.' : 'Police de la page.'); };
function setComfort(v) { S.comfort = v; root.classList.toggle('regard-comfort', v); $('comfort').setAttribute('aria-pressed', v); save(); }
$('comfort').onclick = () => setComfort(!S.comfort);
$('mode').onchange = e => { S.mode = e.target.value; setFocus(null); bandY = null; save(); };
$('focusStyle').onchange = e => { S.focusStyle = e.target.value; save(); };
const CHECKS = ['autoDys', 'showHard', 'blinkGesture', 'autoscroll', 'continuous', 'dot'];
for (const id of CHECKS) $(id).onchange = e => { S[id] = e.target.checked; save();
  if (id === 'showHard') updateHard(); if (id === 'autoDys' && e.target.checked) { dysManual = false; scanText(); } };
const fmtGain = v => '×' + (+v).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
$('gain').oninput = e => { S.gain = +e.target.value; $('gainOut').textContent = fmtGain(S.gain); save(); };
$('stab').oninput = e => { S.stab = +e.target.value; $('stabOut').textContent = S.stab; save(); makeFilters(); };

function applyAll() {
  $('mode').value = S.mode; $('focusStyle').value = S.focusStyle;
  for (const id of CHECKS) $(id).checked = !!S[id];
  $('gain').value = S.gain; $('gainOut').textContent = fmtGain(S.gain);
  $('stab').value = S.stab; $('stabOut').textContent = S.stab;
  applyScale(); setComfort(S.comfort); setDyslexic(S.dys, { auto: false }); if (S.dys) dysManual = true;
  makeFilters(); updateHard();
}

// =====================================================================================
// Dyslexia scanner: measures what makes the page hard, switches to OpenDyslexic if needed
// =====================================================================================
const LONG_WORD = 12, WORD = /[\p{L}’'-]+/gu;
let scanTimer = 0, lastScore = null;
function updateHard() {
  if (!window.CSS?.highlights) return;
  if (!S.showHard) return CSS.highlights.delete('regard-hard');
  const ranges = [];
  for (const el of pageBlocks) {
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) for (const m of n.data.matchAll(WORD)) {
      const w = m[0];
      if (w.length > LONG_WORD || (w.length > 3 && /\p{Lu}/u.test(w) && w === w.toUpperCase())) {
        const r = new Range(); r.setStart(n, m.index); r.setEnd(n, m.index + w.length); ranges.push(r);
      }
    }
  }
  CSS.highlights.set('regard-hard', new Highlight(...ranges));
}
let pxCache = 16;
const textPx = () => pxCache;
function measurePx() {
  const sizes = pageBlocks.filter(el => !isHeading(el)).slice(0, 60).map(el => parseFloat(getComputedStyle(el).fontSize)).filter(Boolean);
  return (pxCache = sizes.length ? Math.round(median(sizes)) : 16);
}
function scanText({ auto = true } = {}) {
  const ps = pageBlocks;
  const latin = ps.map(p => p.textContent.replace(/[؀-ۿ]+/g, ' '));
  const all = latin.join(' ').match(WORD) || [];
  const list = $('scanList');
  if (all.length < 15) { $('scoreVal').textContent = '—'; $('scoreText').textContent = 'Pas assez de texte latin à analyser sur cette page.'; list.replaceChildren(); lastScore = null; updateHard(); return; }
  const sentences = latin.join('\n').split(/(?<=[.!?…])\s+|\n+/).map(s => (s.match(WORD) || []).length).filter(Boolean);
  const longW = all.filter(w => w.length > LONG_WORD).length / all.length;
  const longS = sentences.filter(n => n > 25).length / sentences.length;
  const caps = all.filter(w => w.length > 3 && /\p{Lu}/u.test(w) && w === w.toUpperCase()).length / all.length;
  const dense = latin.filter(t => (t.match(WORD) || []).length > 120).length / Math.max(1, ps.length);
  const avg = all.reduce((s, w) => s + w.length, 0) / all.length;
  const px = measurePx();
  const pc = v => Math.round(v * 100) + ' %';
  const checks = [
    { ok: longW < 0.06, label: `Mots de plus de ${LONG_WORD} lettres`, val: pc(longW) },
    { ok: longS < 0.2, label: 'Phrases de plus de 25 mots', val: pc(longS) },
    { ok: caps < 0.03, label: 'Mots en majuscules', val: pc(caps) },
    { ok: dense < 0.34, label: 'Paragraphes de plus de 120 mots', val: pc(dense) },
    { ok: avg < 6.2, label: 'Longueur moyenne des mots', val: avg.toLocaleString('fr-FR', { maximumFractionDigits: 1 }) },
    { ok: px >= 16, label: 'Taille du texte', val: px + ' px' },
  ];
  const score = Math.round(Math.max(0, Math.min(100, 100 - longW * 300 - longS * 70 - caps * 400 - dense * 40 - Math.max(0, avg - 5) * 15 - (px < 16 ? 10 : 0))));
  lastScore = score;
  $('scoreVal').textContent = score;
  $('scoreText').textContent = `/ 100 · ${score >= 75 ? 'facile à lire' : score >= 55 ? 'moyennement difficile' : 'difficile à lire'} · ${all.length} mots`;
  list.replaceChildren(...checks.map(c => {
    const li = document.createElement('li');
    li.innerHTML = `<span class="chip ${c.ok ? 'ok' : 'bad'}">${c.ok ? '✓ Réussi' : '× À revoir'}</span><span>${c.label} <b>${c.val}</b></span>`;
    return li;
  }));
  updateHard();
  if (!auto || !S.autoDys || dysManual) return;
  const hard = score < 70, isDys = root.classList.contains('regard-dys');
  if (hard && !isDys) {
    setDyslexic(true, { auto: true });
    setTimeout(() => { say(`Texte difficile (${score}/100) : police OpenDyslexic et espacements larges activés automatiquement.`);
      toast(`Texte difficile (${score}/100) : OpenDyslexic activé.`, 7000, { label: 'Désactiver', run: () => { dysManual = true; setDyslexic(false); say('Police de la page.'); } }); }, 60);
  } else if (!hard && isDys && dysAuto) { setDyslexic(false, { auto: true }); say(`Texte facile (${score}/100) : police de la page.`); }
}
const scheduleScan = () => { clearTimeout(scanTimer); scanTimer = setTimeout(() => scanText(), 700); };

// =====================================================================================
// Plan and daily jetons (counted by the service worker, see quota.js)
// =====================================================================================
let quota = null, lowWarned = false;
function renderQuota(q) {
  if (!q || q.error) return;
  quota = q;
  $('planName').textContent = q.tier === 'plus' ? `Regard Plus · jusqu'au ${q.exp.split('-').reverse().join('/')}` : 'Gratuit';
  $('planLeft').textContent = `${q.left} / ${q.daily} jetons aujourd'hui`;
  const bar = $('planMeterBar'); bar.setAttribute('aria-valuemax', q.daily); bar.setAttribute('aria-valuenow', q.used);
  bar.setAttribute('aria-valuetext', `${q.left} jetons restants sur ${q.daily}`);
  $('planMeter').style.width = Math.min(100, q.used / q.daily * 100) + '%';
  $('planBar').classList.toggle('low', q.left < 10);
  $('plansBtn').textContent = q.tier === 'plus' ? 'Mon abonnement' : 'Passer à Plus';
  if (q.left >= 10) lowWarned = false;
}
const refreshQuota = () => chrome.runtime.sendMessage({ type: 'quota' }).then(renderQuota, () => {});
const onStorage = (ch, area) => { if (area === 'local' && (ch.usage || ch.plan)) refreshQuota(); };
chrome.storage.onChanged.addListener(onStorage);
cleanup.push(() => chrome.storage.onChanged.removeListener(onStorage));
$('plansBtn').onclick = () => chrome.runtime.sendMessage({ type: 'open-plans' });
const openPlans = { label: 'Voir les offres', run: () => chrome.runtime.sendMessage({ type: 'open-plans' }) };
function noJetons(what) {
  const q = quota || { daily: 50, tier: 'free' };
  const msg = `Plus assez de jetons aujourd'hui pour ${what} (${q.daily} par jour). La lecture à voix haute, la navigation et l'affichage restent gratuits. Les jetons reviennent à minuit${q.tier === 'free' ? ', ou passez à Regard Plus (19 DT par mois)' : ''}.`;
  say(msg); toast(msg, 9000, q.tier === 'free' ? openPlans : null);
}
/** True if `kind` can be paid now (does not take the jetons). */
async function canPay(kind) {
  const q = await chrome.runtime.sendMessage({ type: 'quota' }).catch(() => null);
  if (!q || q.error) return true;                  // the counter is unreachable: never block the user for our own bug
  renderQuota(q);
  return q.left >= q.cost[kind];
}
/** Takes the jetons for `kind`. Returns false when there are not enough. */
async function pay(kind) {
  const r = await chrome.runtime.sendMessage({ type: 'spend', kind }).catch(() => null);
  if (!r || r.error) return true;
  renderQuota(r);
  if (r.ok && r.left < 10 && !lowWarned) { lowWarned = true; toast(`Plus que ${r.left} jetons aujourd'hui.`, 5000, r.tier === 'free' ? openPlans : null); }
  return r.ok;
}

// =====================================================================================
// OCR: an image of the page, a file or a pasted image becomes navigable text
// =====================================================================================
let ocrSeq = 0, ocrPending = null;
function setDocMode(m) {
  if (docMode === m) return;
  stopSpeech(); setFocus(null); candidate = null;
  docMode = m; $('ocrBack').hidden = m !== 'ocr';
  say(m === 'ocr' ? 'Lecture du texte de l\'image. Alt+↓ pour avancer.' : 'Lecture de la page.');
}
$('ocrBack').onclick = () => setDocMode('page');
function ocrStart(label) {
  $('panel').hidden = false; $('pill').hidden = true;
  $('ocrProg').hidden = false; $('ocrProg').firstElementChild.style.width = '0';
  $('ocrCard').scrollIntoView({ block: 'nearest' });
  say(`Lecture de ${label}…`);
}
function ocrRequest(payload) {
  return new Promise((resolve, reject) => {
    const id = ++ocrSeq; ocrPending = { id, resolve, reject };
    link().then(p => p.postMessage({ type: 'ocr', id, ...payload }), reject);
  });
}
async function ocrImageElement(srcUrl) {
  const img = [...document.images].find(i => i.currentSrc === srcUrl || i.src === srcUrl);
  if (!(await canPay('ocr'))) { $('panel').hidden = false; $('pill').hidden = true; return noJetons('lire une image'); }
  ocrStart('l\'image');
  try {
    let res, shown = srcUrl;
    try { res = await ocrRequest({ url: srcUrl }); }
    catch (e) {
      if (e.code !== 'fetch' || !img) throw e;
      shown = await captureElement(img);                        // the image cannot be downloaded: read what is on screen
      res = await ocrRequest({ dataUrl: shown });
    }
    showOcr(res, shown, img?.alt || 'image de la page');
  } catch (e) { ocrFail(e); }
}
async function ocrDataUrl(dataUrl, name) {
  if (!(await canPay('ocr'))) return noJetons('lire une image');
  ocrStart(name);
  try { showOcr(await ocrRequest({ dataUrl }), dataUrl, name); } catch (e) { ocrFail(e); }
}
function ocrFail(e) {
  $('ocrProg').hidden = true;
  say(`Lecture de l'image impossible : ${e.message || e}.`);
  toast('Lecture de l\'image impossible.', 5000);
}
const loadImg = src => new Promise((ok, ko) => { const i = new Image(); i.onload = () => ok(i); i.onerror = ko; i.src = src; });
async function captureElement(el) {
  el.scrollIntoView({ block: 'center', behavior: 'auto' });
  await sleep(350);
  host.style.setProperty('visibility', 'hidden', 'important');
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  let shot;
  try { shot = await chrome.runtime.sendMessage({ type: 'capture' }); } finally { host.style.removeProperty('visibility'); }
  if (!shot?.dataUrl) throw new Error(shot?.error || 'capture d\'écran impossible');
  const r = el.getBoundingClientRect(), img = await loadImg(shot.dataUrl), k = img.naturalWidth / innerWidth;
  const x0 = Math.max(0, r.left) * k, y0 = Math.max(0, r.top) * k, x1 = Math.min(innerWidth, r.right) * k, y1 = Math.min(innerHeight, r.bottom) * k;
  const up = (x1 - x0) < 900 ? 2 : 1, c = document.createElement('canvas');
  c.width = Math.max(1, (x1 - x0) * up); c.height = Math.max(1, (y1 - y0) * up);
  const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(img, x0, y0, x1 - x0, y1 - y0, 0, 0, c.width, c.height);
  return c.toDataURL('image/png');
}
function showOcr({ blocks: bl, confidence, w, h }, src, label) {
  $('ocrProg').hidden = true;
  if (!bl.length) { say('Aucun texte trouvé dans cette image.'); toast('Aucun texte trouvé : essayez une image plus nette.', 6000); return; }
  pay('ocr');                                       // jetons are taken only when text was found
  const text = $('ocrText');
  text.replaceChildren(...bl.map(b => {
    const p = document.createElement('p'); p.dir = 'auto'; p.textContent = b.text;
    if (b.heading) { p.classList.add('h'); p.setAttribute('role', 'heading'); p.setAttribute('aria-level', '3'); }
    if (b.conf !== undefined && b.conf < 60) { p.classList.add('low'); p.title = `Reconnaissance incertaine (${Math.round(b.conf)} %) : vérifiez ce passage.`; }
    p._bbox = b.bbox; p.onclick = () => { setDocMode('ocr'); goTo(p); };
    return p;
  }));
  const img = $('ocrImg'); img.src = src; img.alt = `Image lue : ${label}`;
  const ps = [...text.children];
  $('ocrBoxes').replaceChildren(...ps.filter(p => p._bbox).map(p => {
    const b = p._bbox, el = document.createElement('button');
    el.type = 'button'; el.className = 'obox' + (p.classList.contains('low') ? ' low' : '');
    Object.assign(el.style, { left: b.x0 / w * 100 + '%', top: b.y0 / h * 100 + '%', width: (b.x1 - b.x0) / w * 100 + '%', height: (b.y1 - b.y0) / h * 100 + '%' });
    el.setAttribute('aria-label', `${p.classList.contains('h') ? 'Titre' : 'Bloc'} ${ps.indexOf(p) + 1} : ${p.textContent.slice(0, 70)}`);
    el.onclick = () => { setDocMode('ocr'); goTo(p); }; p._box = el; return el;
  }));
  $('ocrOut').hidden = false; $('ocrHint').hidden = true;
  $('ocrConf').textContent = `confiance ${confidence} %`;
  docMode = 'page'; setDocMode('ocr'); goTo(ps[0]);
  const heads = ps.filter(isHeading).length, low = ps.filter(p => p.classList.contains('low')).length;
  say(`Image lue : ${ps.length} blocs, dont ${heads} titre${heads > 1 ? 's' : ''}. Confiance ${confidence} %.${low ? ` ${low} passage${low > 1 ? 's' : ''} incertain${low > 1 ? 's' : ''}, soulignés en pointillés.` : ''} Alt+↓ pour avancer.`);
  toast(confidence < 50 ? 'Texte reconnu, mais l\'image est difficile : vérifiez les passages soulignés.' : `Image lue : ${ps.length} blocs.`, 5000);
}
const fileToDataUrl = f => new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = ko; r.readAsDataURL(f); });
$('ocrFile').onchange = async e => { const f = e.target.files[0]; e.target.value = ''; if (f) ocrDataUrl(await fileToDataUrl(f), f.name); };
on(window, 'paste', async e => {
  const f = [...(e.clipboardData?.files || [])].find(x => x.type.startsWith('image/'));
  if (!f) return;
  const t = e.target; if (t !== host && (t?.isContentEditable || /^(INPUT|TEXTAREA)$/.test(t?.tagName))) return;   // let editors take their own pastes
  e.preventDefault(); ocrDataUrl(await fileToDataUrl(f), 'image collée');
});

// =====================================================================================
// Engine link (offscreen document): camera frames, quality, OCR
// =====================================================================================
let port = null, linking = null;
function link() {
  if (port) return Promise.resolve(port);
  linking ||= (async () => {
    const r = await chrome.runtime.sendMessage({ type: 'ensure-offscreen' });
    if (!r?.ok) throw new Error(r?.error || 'moteur indisponible');
    port = chrome.runtime.connect({ name: 'regard-cam' });
    port.onMessage.addListener(onEngine);
    port.onDisconnect.addListener(() => { port = null; if (camOn) { stopCamera(); say('Le moteur de Regard s\'est arrêté : réactivez la caméra.'); } });
    return port;
  })().finally(() => { linking = null; });
  return linking;
}
function onEngine(msg) {
  switch (msg.type) {
    case 'loading': say('Chargement du modèle de visage…'); break;
    case 'started': cameraStarted(); break;
    case 'error': cameraError(msg); break;
    case 'warn': say(msg.message); break;
    case 'frame': onFrame(msg.r); break;
    case 'quality': Qlist = msg.list; renderQuality(msg.fps); if (isOn('preflight')) updatePreflight(); break;
    case 'thumb': if (isOn('preflight')) $('big').src = msg.url; else { $('mini').src = msg.url; $('mini').hidden = false; } break;
    case 'ocr-progress': $('ocrProg').firstElementChild.style.width = msg.pc + '%'; if (msg.pc && msg.pc % 25 === 0) say(`Lecture de l'image : ${msg.pc} %`); break;
    case 'ocr-result': if (ocrPending?.id === msg.id) { ocrPending.resolve(msg); ocrPending = null; } break;
    case 'ocr-error': if (ocrPending?.id === msg.id) { ocrPending.reject(Object.assign(new Error(msg.message), { code: msg.code })); ocrPending = null; } break;
  }
}

// =====================================================================================
// Camera, calibration, gaze
// =====================================================================================
let camOn = false, model = null, calibSamples = [], clickSamples = [], bestLambda = 0.02, precisionPx = 80, ref = null;
let collecting = null, pursuitBuf = null, calibrating = false, last = null, lastFace = 0, warned = false, closedAt = 0, poseWarnAt = 0;
let cW = innerWidth, cH = innerHeight, Qlist = [];
let fix = fixationFilter(), smooth = smoother();
const STAB = { radius: [0.6, 0.8, 1, 1.3, 1.7], confirm: [2, 2, 3, 4, 5], cutoff: [1.6, 1, 0.6, 0.4, 0.25] };
function makeFilters() {
  const s = Math.max(0, Math.min(4, S.stab - 1));
  fix = fixationFilter(Math.max(35, Math.min(200, precisionPx * 0.9 * STAB.radius[s])), 14, STAB.confirm[s]);
  smooth = smoother(STAB.cutoff[s]);
}

const onMouse = e => onGaze({ x: e.clientX, y: e.clientY });
function setMouse(v) {
  if (v && camOn) stopCamera();
  $('mouse').setAttribute('aria-pressed', v);
  window.removeEventListener('pointermove', onMouse);
  if (v) { window.addEventListener('pointermove', onMouse); active = true; source = 'mouse'; say('Simulation : la souris joue le rôle du regard.'); }
  else if (source === 'mouse') { active = false; source = null; gaze = null; setFocus(null); }
}
cleanup.push(() => window.removeEventListener('pointermove', onMouse));
$('mouse').onclick = () => setMouse($('mouse').getAttribute('aria-pressed') !== 'true');

async function startCamera() {
  if (!(await canPay('gazeMinute'))) { chrome.storage.local.set({ camWanted: false }); return noJetons('le suivi du regard'); }
  setMouse(false); $('cam').disabled = true; $('permBtn').hidden = true;
  say('Démarrage de la caméra…');
  try { (await link()).postMessage({ type: 'start' }); }
  catch (e) { $('cam').disabled = false; say(`Impossible de démarrer le moteur : ${e.message}`); }
}
function cameraStarted() {
  camOn = true; source = 'cam'; $('cam').disabled = false;
  $('cam').setAttribute('aria-pressed', 'true'); btnLabel('cam', 'cam', 'Arrêter la caméra'); $('recal').hidden = false;
  chrome.storage.local.set({ camWanted: true });
  port?.postMessage({ type: 'preview', mode: 'mini' });
  chrome.storage.local.get('calib').then(({ calib }) => {
    if (model) { active = true; return; }
    if (calib && Math.abs(calib.cW - innerWidth) / calib.cW < 0.15 && Math.abs(calib.cH - innerHeight) / calib.cH < 0.15 && calib.samples?.length > 80) {
      cW = calib.cW; cH = calib.cH; calibSamples = calib.samples; ref = calib.ref; precisionPx = calib.precision ?? 80;
      const fit = cvFit(calibSamples); model = fit.model; bestLambda = fit.lambda; makeFilters();
      active = true; $('precision').textContent = `Calibration reprise · précision ≈ ${Math.round(precisionPx)} px`;
      say('Caméra active, calibration précédente reprise. « Recalibrer » si le suivi est décalé.');
      if (!gazeTip()) toast('Suivi du regard actif. Fermez les yeux ½ s pour écouter.', 4000);
    } else { say('Caméra active. Vérifiez que tout passe au vert.'); openPreflight(); }
  });
}
function cameraError({ name, message }) {
  $('cam').disabled = false; camOn = false;
  if (name === 'NeedPermission' || name === 'NotAllowedError') {
    $('permBtn').hidden = false;
    say('Regard n\'a pas encore accès à la caméra. Cliquez sur « Autoriser la caméra » : une page s\'ouvre, autorisez-la une seule fois.');
    $('permBtn').focus();
  } else say(name === 'NotFoundError' ? 'Aucune caméra trouvée. Utilisez la souris ou le clavier.'
    : name === 'NotReadableError' ? 'La caméra est utilisée par une autre application (Teams, Zoom…). Fermez-la et réessayez.'
    : `Impossible de démarrer le suivi : ${message}`);
  toast($('status').textContent, 6000);
}
$('permBtn').onclick = () => chrome.runtime.sendMessage({ type: 'open-permission' });
function stopCamera() {
  camOn = false; model = null; collecting = null; calibrating = false;
  if (source === 'cam') { active = false; source = null; gaze = null; setFocus(null); }
  port?.postMessage({ type: 'stop' });
  ['preflight', 'calib', 'results'].forEach(hideScreen);
  $('cam').setAttribute('aria-pressed', 'false'); btnLabel('cam', 'cam', 'Activer la caméra'); $('recal').hidden = true;
  $('mini').hidden = true; $('meters').replaceChildren(); $('fps').textContent = '';
  $('precision').textContent = 'Caméra éteinte. Sans caméra, utilisez « Souris » ou le clavier.';
}
$('cam').onclick = () => { if (camOn) { stopCamera(); chrome.storage.local.set({ camWanted: false }); say('Caméra arrêtée.'); } else startCamera(); };
$('recal').onclick = () => openPreflight();

// Eye tracking costs 1 jeton per minute of real tracking: preflight, calibration and hidden tabs are free.
let gazeSecs = 0;
const gazeTimer = setInterval(async () => {
  if (!(camOn && model && active && source === 'cam' && !calibrating && !document.hidden)) return;
  if (++gazeSecs < 60) return;
  gazeSecs = 0;
  if (!(await pay('gazeMinute'))) { stopCamera(); chrome.storage.local.set({ camWanted: false }); noJetons('le suivi du regard'); }
}, 1000);
cleanup.push(() => clearInterval(gazeTimer));

function onFrame(r) {
  if (!camOn) return;
  const now = performance.now();
  if (!r) {
    if (now - lastFace > 1500 && !warned && active) { warned = true; say('Visage non détecté : placez-vous face à la caméra, bien éclairé.'); }
    return;
  }
  if (warned) { warned = false; say('Visage retrouvé.'); }
  lastFace = now; last = { r, t: now };
  if (collecting) collecting.push(r);
  if (pursuitBuf) pursuitBuf.push({ r, t: now });
  if (!model || !active || calibrating) return;
  const closed = isBlink(r, ref?.open);                     // long blink (0.35–1.5 s) = read aloud / stop
  if (closed) { if (!closedAt) closedAt = now; return; }
  if (closedAt) {
    const d = now - closedAt; closedAt = 0;
    if (d > 350 && d < 1500 && S.blinkGesture) { toast(speechOn ? 'Clignement long : arrêt' : 'Clignement long : lecture à voix haute'); toggleSpeech(); }
  }
  if (ref && now > poseWarnAt && (Math.abs(r.iod - ref.iod) / ref.iod > 0.18 || Math.hypot(r.nose[0] - ref.nose[0], r.nose[1] - ref.nose[1]) > 0.12)) {
    poseWarnAt = now + 9000; toast('Vous avez bougé : revenez à votre position, ou recalibrez.', 4000);
  }
  const p = model(r), sx = innerWidth / cW, sy = innerHeight / cH, g = S.gain;
  const x = (cW / 2 + g * (p.x - cW / 2)) * sx, y = (cH / 2 + g * (p.y - cH / 2)) * sy;
  onGaze(smooth(fix({ x: Math.max(-40, Math.min(innerWidth + 40, x)), y: Math.max(-40, Math.min(innerHeight + 40, y)) }), now));
}
function renderQuality(fps) {
  $('meters').replaceChildren(...Qlist.map(q => { const d = document.createElement('div'); d.className = 'meter ' + (q.val === '—' ? 'na' : q.ok ? 'ok' : 'bad');
    d.title = q.ok ? '' : q.tip; d.innerHTML = `${q.label.split(' ')[0]}<b>${q.val}</b>`; return d; }));
  $('fps').textContent = camOn ? `${fps} i/s` : '';
}

let pfOpenedAt = 0, allOkSince = 0;
function openPreflight() {
  if (!camOn) return;
  hideScreen('results'); active = false; setFocus(null); pfOpenedAt = performance.now(); allOkSince = 0;
  port?.postMessage({ type: 'preview', mode: 'big' }); showScreen('preflight'); updatePreflight();
}
function closePreflight() { hideScreen('preflight'); port?.postMessage({ type: 'preview', mode: 'mini' }); }
function updatePreflight() {
  const ok = Qlist.length && Qlist.every(q => q.ok), now = performance.now();
  $('checklist').replaceChildren(...Qlist.map(q => { const li = document.createElement('li'); li.className = q.val === '—' ? '' : q.ok ? 'ok' : 'bad';
    li.innerHTML = `<span>${q.val === '—' ? '…' : q.ok ? '✓' : '!'}</span><span>${q.label}</span><b>${q.val}</b>${!q.ok && q.tip ? `<small>${q.tip}</small>` : ''}`; return li; }));
  const btn = $('goCalib');
  if (ok) allOkSince ||= now; else allOkSince = 0;
  if (ok && now - allOkSince > 700) { btn.disabled = false; btn.textContent = 'Tout est prêt : lancer la calibration'; }
  else if (now - pfOpenedAt > 6000) { btn.disabled = false; btn.textContent = 'Continuer quand même'; }
  else { btn.disabled = true; btn.textContent = 'Lancer la calibration'; }
}
$('goCalib').onclick = () => { closePreflight(); calibrate(); };
$('pfCancel').onclick = () => { closePreflight(); if (model) active = true; };

let targetPos = { x: 0, y: 0 };
async function lookAt(x, y, html, settle, ms) {
  const t = $('target');
  targetPos = { x, y }; t.style.left = x + 'px'; t.style.top = y + 'px'; t.classList.remove('collect');
  $('calibMsg').innerHTML = html;
  await sleep(settle);
  void t.offsetWidth; t.classList.add('collect'); collecting = [];
  await sleep(ms);
  const got = collecting; collecting = null; return got;
}
async function pursuit(W, H, run, ms = 22000) {
  const t = $('target'), LAG = 110;
  const path = s => ({ x: (0.5 + 0.43 * Math.sin(2 * Math.PI * 2 * s + Math.PI / 2)) * W, y: (0.5 + 0.41 * Math.sin(2 * Math.PI * 1.5 * s)) * H });
  const p0 = path(0);
  t.classList.remove('collect', 'pursuit'); t.style.left = p0.x + 'px'; t.style.top = p0.y + 'px';
  $('calibMsg').innerHTML = 'Suivez des yeux le point qui se déplace, sans bouger la tête <small>تابع النقطة المتحركة بعينيك دون تحريك رأسك</small>';
  await sleep(900);
  t.classList.add('pursuit'); pursuitBuf = [];
  const t0 = performance.now();
  while (run() && performance.now() - t0 < ms) {
    const p = path((performance.now() - t0) / ms); t.style.left = p.x + 'px'; t.style.top = p.y + 'px';
    await new Promise(r => requestAnimationFrame(r));
  }
  const buf = pursuitBuf || []; pursuitBuf = null; t.classList.remove('pursuit');
  const openMed = buf.length ? median(buf.map(b => b.r.open)) : 0, out = [];
  for (const { r, t: ft } of buf) {
    const s = (ft - LAG - t0) / ms;
    if (s < 1000 / ms || s > 1 || r.open < 0.6 * openMed || (r.hasBs && r.blink > 0.45)) continue;
    const p = path(s); out.push({ r, x: p.x, y: p.y, g: -1 });
  }
  return out;
}
async function calibrate() {
  calibrating = true; active = false; model = null; calibSamples = []; clickSamples = []; makeFilters(); ref = null;
  cW = innerWidth; cH = innerHeight;
  showScreen('calib'); $('panel').inert = true;
  let cancelled = false;
  const esc = e => { if (e.key === 'Escape') { cancelled = true; e.stopPropagation(); } };
  window.addEventListener('keydown', esc, true);
  const run = () => camOn && !cancelled, W = cW, H = cH, TOTAL = 21;
  let n = 0; const bar = () => { $('calibBar').style.width = (++n / TOTAL * 100) + '%'; };
  $('calibBar').style.width = '0';
  const vres = [];
  try {
    const pts = [];
    for (const fy of [0.07, 0.5, 0.93]) for (const fx of [0.06, 0.5, 0.94]) pts.push([fx, fy]);
    pts.push([0.28, 0.28], [0.72, 0.28], [0.28, 0.72], [0.72, 0.72]);
    pts.sort(() => Math.random() - 0.5);
    for (let i = 0; i < pts.length && run(); i++) {
      const [x, y] = [pts[i][0] * W, pts[i][1] * H];
      const got = await lookAt(x, y, `Fixez le point jusqu'à ce que le cercle se referme <small>${i + 1} / ${pts.length} · ثبّت نظرك على النقطة · Échap pour annuler</small>`, 650, 1000);
      for (const r of cleanPoint(got)) calibSamples.push({ r, x, y, g: i }); bar();
    }
    if (run()) { calibSamples.push(...await pursuit(W, H, run)); bar(); }
    for (const [fx, fy] of [[0.5, 0.5], [0.5, 0.15]]) {
      if (!run()) break;
      const got = await lookAt(fx * W, fy * H, 'Gardez les yeux sur le point et bougez <b>doucement</b> la tête ← → ↑ ↓ <small>حرّك رأسك ببطء مع إبقاء عينيك على النقطة</small>', 700, 2600);
      for (const r of cleanPoint(got, false)) calibSamples.push({ r, x: fx * W, y: fy * H, g: -2 }); bar();
    }
    if (!run()) return;
    if (calibSamples.filter(s => s.g >= 0).length < 80) { hideScreen('calib'); say('Calibration échouée : visage trop peu détecté.'); toast('Visage trop peu détecté : vérifiez la lumière.', 5000); openPreflight(); return; }
    $('calibMsg').innerHTML = 'Calcul du modèle… <small>جارٍ الحساب</small>'; await sleep(30);
    let fit = cvFit(calibSamples); model = fit.model;
    const vpts = [[0.5, 0.5], [0.25, 0.38], [0.75, 0.38], [0.33, 0.8], [0.67, 0.8]], extra = [];
    for (let i = 0; i < vpts.length && run(); i++) {
      const [x, y] = [vpts[i][0] * W, vpts[i][1] * H];
      const got = cleanPoint(await lookAt(x, y, `Vérification de la précision <small>${i + 1} / ${vpts.length} · التحقق من الدقة</small>`, 650, 900));
      bar();
      if (got.length < 3) continue;
      const pred = got.map(model);
      vres.push({ x, y, px: median(pred.map(p => p.x)), py: median(pred.map(p => p.y)) });
      for (const r of got) extra.push({ r, x, y, g: 100 + i });
    }
    if (!run()) { model = null; return; }
    calibSamples.push(...extra);
    fit = cvFit(calibSamples); model = fit.model; bestLambda = fit.lambda;
    ref = { open: median(calibSamples.map(s => s.r.open)), iod: median(calibSamples.map(s => s.r.iod)),
      nose: [median(calibSamples.map(s => s.r.nose[0])), median(calibSamples.map(s => s.r.nose[1]))] };
  } finally {
    window.removeEventListener('keydown', esc, true); collecting = null; calibrating = false; hideScreen('calib'); $('panel').inert = false;
    if (cancelled) { say('Calibration annulée.'); openPreflight(); }
  }
  if (model) showResults(vres);
}
function showResults(vres) {
  const errs = vres.map(v => Math.hypot(v.px - v.x, v.py - v.y)), err = errs.length ? Math.round(median(errs)) : null;
  const g = err === null ? ['—', 'mute'] : err < 70 ? ['Excellent', 'ok'] : err < 110 ? ['Bon', 'ok'] : err < 170 ? ['Moyen', 'info'] : ['Faible', 'bad'];
  $('grade').textContent = g[0]; $('grade').className = 'chip ' + g[1];
  $('gradeText').textContent = err === null ? 'Précision non mesurée.'
    : `Erreur médiane : ${err} px. ` + (err < 110 ? 'Le suivi par paragraphe va bien fonctionner.' : 'Le mode « Bande de lecture » est activé : il tolère mieux l\'imprécision.');
  if (err !== null && err >= 110) { S.mode = 'band'; $('mode').value = 'band'; save(); setFocus(null); }
  precisionPx = err ?? 80; makeFilters();
  chrome.storage.local.set({ calib: { samples: calibSamples, cW, cH, ref, precision: precisionPx } });
  const sw = cW / 320;
  $('resSvg').setAttribute('viewBox', `0 0 ${cW} ${cH}`);
  $('resSvg').innerHTML = `<rect width="${cW}" height="${cH}" rx="${sw * 8}" fill="#0B0B0F"/>` +
    `<text x="${cW / 2}" y="${cH - sw * 8}" fill="#B4B5BE" font-size="${sw * 7}" text-anchor="middle">○ point visé   ● regard estimé</text>` +
    vres.map((v, i) => `<circle cx="${v.x}" cy="${v.y}" r="${Math.max(sw * 6, errs[i])}" fill="#A996FF1f" stroke="#A996FF77" stroke-width="${sw}"/>
      <line x1="${v.x}" y1="${v.y}" x2="${v.px}" y2="${v.py}" stroke="#A996FF" stroke-width="${sw * 1.2}"/>
      <circle cx="${v.x}" cy="${v.y}" r="${sw * 5}" fill="none" stroke="#fff" stroke-width="${sw * 1.4}"/>
      <circle cx="${v.px}" cy="${v.py}" r="${sw * 4}" fill="#A996FF"/>
      <text x="${v.x + sw * 8}" y="${v.y - sw * 7}" fill="#F5F5F7" font-size="${sw * 7}">${Math.round(errs[i])} px</text>`).join('');
  const tips = err !== null && err >= 110 ? Qlist.filter(q => !q.ok && q.tip).map(q => q.tip) : [];
  if (err !== null && err >= 110 && !tips.length) tips.push('Pendant la calibration, fixez bien chaque point jusqu\'à ce que le cercle se referme.', 'Éclairez votre visage de face et gardez la tête immobile.');
  $('tips').replaceChildren(...tips.map(t => Object.assign(document.createElement('li'), { textContent: t })));
  $('precision').textContent = err === null ? 'Calibré.' : `Précision : ≈ ${err} px (${g[0]})`;
  say(err === null ? 'Calibration terminée.' : `Calibration terminée : précision ≈ ${err} px.`);
  showScreen('results');
}
$('startReading').onclick = () => { hideScreen('results'); active = true; if (!gazeTip()) toast('Lisez ! Fermez les yeux ½ s pour écouter le paragraphe.', 4000); };
/** When the lines of the page are smaller than the measured precision, offers to enlarge them. Returns true if shown. */
function gazeTip() {
  const line = textPx() * S.scale / 100 * (S.comfort ? 1.9 : 1.5);
  if (S.scale >= 130 || line >= precisionPx * 0.8) return false;
  toast(`Les lignes de cette page (≈ ${Math.round(line)} px) sont plus petites que la précision de la caméra (≈ ${Math.round(precisionPx)} px). Agrandir le texte rend le suivi plus juste.`, 10000,
    { label: 'Agrandir', run: () => { setScale(Math.max(S.scale, 130)); setComfort(true); say('Texte agrandi à 130 % avec espacements : le suivi du regard est plus juste.'); } });
  return true;
}
$('redo').onclick = () => { hideScreen('results'); openPreflight(); };

// Every click on the page is a free calibration point: we almost always look where we click.
on(window, 'pointerdown', e => {
  if (source !== 'cam' || !model || !active || !last || performance.now() - last.t > 150 || e.composedPath().includes(host)) return;
  clickSamples.push({ r: last.r, x: e.clientX * cW / innerWidth, y: e.clientY * cH / innerHeight });
  if (clickSamples.length > 40) clickSamples.shift();
  model = fitModel([...calibSamples, ...clickSamples.flatMap(s => Array(10).fill(s))], bestLambda);
}, true);

// =====================================================================================
// Reset: every reading setting back to default, in one press, with Undo
// =====================================================================================
const attn = new Map();
function snapshot() { return { S: { ...S }, dysAuto, dysManual, dysOn: root.classList.contains('regard-dys'), attn: new Map(attn) }; }
function restore(s) {
  S = { ...s.S }; applyAll(); setDyslexic(s.dysOn, { auto: s.dysAuto }); dysAuto = s.dysAuto; dysManual = s.dysManual;
  attn.clear(); s.attn.forEach((v, k) => attn.set(k, v)); save(); scanText({ auto: false });
}
function resetAll() {
  const before = snapshot();
  stopSpeech(); setFocus(null); bandY = null;
  S = { ...DEFAULTS }; dysManual = false; attn.clear(); applyAll(); setDyslexic(false);
  chrome.storage.local.remove('settings');
  scanText({ auto: false });
  say('Réglages par défaut : taille de la page, police de la page, focus paragraphe, sensibilité ×1,0, stabilité 3, lecture effacée. La calibration de la caméra est conservée.');
  toast('Réglages réinitialisés.', 8000, { label: 'Annuler', run: () => { restore(before); say('Réglages précédents restaurés.'); } });
}
$('reset').onclick = resetAll;

// =====================================================================================
// Keyboard, panel, messages from the extension
// =====================================================================================
on(window, 'keydown', e => {
  const k = e.key.toLowerCase();
  let used = true;
  if (e.altKey && !e.ctrlKey && !e.metaKey && k === 'l') toggleSpeech();
  else if (e.altKey && !e.ctrlKey && !e.shiftKey && k === 'r') resetAll();
  else if (e.altKey && !e.ctrlKey && (k === 'arrowdown' || k === 'arrowup')) step(k === 'arrowdown' ? 1 : -1);
  else if (e.altKey && !e.ctrlKey && k === 't') step(e.shiftKey ? -1 : 1, true);
  else if (e.key === 'Escape' && (speechOn || isOn('preflight') || isOn('results') || (focusKind === 'nav'))) {
    if (speechOn) stopSpeech(); else if (isOn('preflight')) $('pfCancel').click(); else if (isOn('results')) $('startReading').click(); else setFocus(null);
  } else used = false;
  if (used) { e.preventDefault(); e.stopPropagation(); }
}, true);

$('minimize').onclick = () => { $('panel').hidden = true; $('pill').hidden = false; $('pill').focus(); };
$('pill').onclick = () => { $('panel').hidden = false; $('pill').hidden = true; $('minimize').focus(); };
$('close').onclick = () => destroy();
api.toggle = () => destroy();

const onRuntime = (msg, _sender, reply) => {
  if (msg.type === 'ocr-image') { ocrImageElement(msg.srcUrl); reply?.({ ok: true }); }
  else if (msg.type === 'say-selection') {
    stopSpeech();
    const u = new SpeechSynthesisUtterance(msg.text), lang = (msg.text.match(/[؀-ۿ]/g) || []).length > msg.text.length / 4 ? 'ar' : langOf(document.body);
    u.lang = VOICE_LANG[lang] || lang; const v = voiceFor(lang); if (v) u.voice = v;
    speechSynthesis.speak(u); say('Lecture de la sélection.'); reply?.({ ok: true });
  } else if (msg.type === 'cam-granted') { $('permBtn').hidden = true; toast('Caméra autorisée.'); startCamera(); }
};
chrome.runtime.onMessage.addListener(onRuntime);
cleanup.push(() => chrome.runtime.onMessage.removeListener(onRuntime));

const onVisible = () => { if (document.visibilityState === 'visible' && camOn) port?.postMessage({ type: 'claim' }); };
on(document, 'visibilitychange', onVisible);

// =====================================================================================
// Main loop: draws the focus over the page, counts reading time, scrolls hands-free
// =====================================================================================
let raf = 0, lastDraw = performance.now(), lowSince = 0, highSince = 0, scrollCool = 0, slow = 0;
const words = p => Math.max(1, (p.textContent.match(/\S+/g) || []).length);
function place(el, r, pad = 6) {
  Object.assign(el.style, { display: 'block', left: r.left - pad + 'px', top: r.top - pad + 'px', width: r.width + pad * 2 + 'px', height: r.height + pad * 2 + 'px' });
}
function draw(now) {
  const dt = now - lastDraw; lastDraw = now;
  rectCache = new Map();
  const spot = $('spot'), band = $('band'), shade = S.focusStyle === 'spot';
  const target = docMode === 'page' ? (speaking || (S.mode === 'para' ? focusP : focusKind === 'nav' ? focusP : null)) : null;
  if (target && target.isConnected) {
    place(spot, textRect(target));
    spot.classList.toggle('shade', shade && !!(active || speechOn || focusKind === 'nav'));
    spot.classList.toggle('voice', target === speaking);
  } else spot.style.display = 'none';
  if (S.mode === 'band' && bandY !== null && active && docMode === 'page') {
    const h = Math.max(90, textPx() * S.scale / 100 * 1.6 * 3.2), w = Math.min(innerWidth - 40, 900);
    Object.assign(band.style, { display: 'block', left: (innerWidth - w) / 2 + 'px', width: w + 'px', top: Math.max(0, Math.min(innerHeight - h, bandY - h / 2)) + 'px', height: h + 'px' });
    band.classList.toggle('shade', shade);
  } else band.style.display = 'none';
  const gd = $('gdot');
  if (gaze && active && S.dot) Object.assign(gd.style, { display: 'block', left: gaze.x + 'px', top: gaze.y + 'px' }); else gd.style.display = 'none';
  if (active && dt < 200) {
    const p = S.mode === 'band' ? (bandY !== null ? blockAt(innerWidth / 2, bandY) : null) : focusKind === 'gaze' ? focusP : null;
    if (p) attn.set(p, (attn.get(p) || 0) + dt);
  }
  if (source === 'cam' && active && S.autoscroll && gaze && !speaking && docMode === 'page' && !calibrating) {
    if (gaze.y > innerHeight * 0.85) { lowSince ||= now; if (now - lowSince > 1100 && now > scrollCool) { scrollBy({ top: innerHeight * 0.42, behavior: reduceMotion() ? 'auto' : 'smooth' }); scrollCool = now + 1500; lowSince = 0; } } else lowSince = 0;
    if (gaze.y < 90 && scrollY > 0) { highSince ||= now; if (now - highSince > 1100 && now > scrollCool) { scrollBy({ top: -innerHeight * 0.42, behavior: reduceMotion() ? 'auto' : 'smooth' }); scrollCool = now + 1500; highSince = 0; } } else highSince = 0;
  }
  if (now - slow > 300) {
    slow = now;
    const list = blocks(), cur = speaking || focusP, i = cur ? list.indexOf(cur) : -1;
    $('pos').textContent = list.length ? `${i >= 0 ? i + 1 : '–'} / ${list.length}` : '0';
    const read = pageBlocks.filter(p => (attn.get(p) || 0) >= words(p) * 220 * 0.45).length;
    $('readSummary').textContent = docMode === 'ocr' ? 'Vous lisez le texte de l\'image.' : `${pageBlocks.length} paragraphes sur la page${attn.size ? ` · ${read} lus du regard` : ''}.`;
    for (const b of $('ocrBoxes').children) b.classList.remove('cur');
    if (docMode === 'ocr') cur?._box?.classList.add('cur');
  }
  raf = requestAnimationFrame(draw);
}

// =====================================================================================
// Start and stop
// =====================================================================================
function destroy() {
  stopSpeech();
  if (camOn) port?.postMessage({ type: 'stop' });
  try { port?.disconnect(); } catch {}
  port = null;
  cancelAnimationFrame(raf); observer.disconnect(); clearTimeout(refreshTimer); clearTimeout(scanTimer);
  cleanup.forEach(f => { try { f(); } catch {} });
  for (const el of pageBlocks) { el.removeAttribute('data-regard-b'); restoreSize(el); }
  root.classList.remove('regard-dys', 'regard-comfort');
  CSS.highlights?.delete('regard-hard'); clearWord();
  addedFonts.forEach(f => document.fonts.delete(f));
  host.remove();
  delete window.__regard;
}
on(document, 'regard-replaced', destroy);                       // a newer copy of Regard was opened on this page
const orphanTimer = setInterval(() => { if (!chrome.runtime?.id) destroy(); }, 2000);   // the extension was reloaded or removed
cleanup.push(() => clearInterval(orphanTimer));

(async () => {
  const { settings, camWanted } = await chrome.storage.local.get(['settings', 'camWanted']);
  S = { ...DEFAULTS, ...(settings || {}) };
  shadow.adoptedStyleSheets = [await (async () => { const sh = new CSSStyleSheet(); sh.replaceSync(await (await fetch(URL_('panel.css'))).text()); return sh; })()];
  (document.body || document.documentElement).append(host);
  await fontsReady;
  collectBlocks(); applyAll();
  observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  raf = requestAnimationFrame(draw);
  say(`Regard est prêt : ${pageBlocks.length} paragraphes trouvés. Alt+↓ pour avancer, Alt+L pour écouter.`);
  scanText();
  refreshQuota();
  $('cam').focus({ preventScroll: true });
  if (camWanted) startCamera();
})();
})();
