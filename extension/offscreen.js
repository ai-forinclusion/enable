// Regard: offscreen engine. Runs the webcam and MediaPipe Face Landmarker once for the whole browser,
// and Tesseract OCR. Pages talk to it through a port named "regard-cam". Nothing leaves this computer.

const MP = chrome.runtime.getURL('lib/mediapipe');
const video = document.getElementById('video');
const thumb = document.getElementById('thumb');
const median = a => { const s = [...a].sort((x, y) => x - y); return s[s.length >> 1]; };

// ---------------------------------------------------------------------------------------------
// Ports: several tabs may be connected, frames go to the one that started the camera last.
// ---------------------------------------------------------------------------------------------
const ports = new Set();
let owner = null, preview = 'off', stopTimer = 0;
const send = (port, msg) => { try { port?.postMessage(msg); } catch {} };

chrome.runtime.onConnect.addListener(port => {
  if (port.name !== 'regard-cam') return;
  ports.add(port); clearTimeout(stopTimer);
  port.onMessage.addListener(msg => onMessage(port, msg));
  port.onDisconnect.addListener(() => {
    ports.delete(port);
    if (owner === port) { owner = null; preview = 'off'; }
    if (!ports.size) stopTimer = setTimeout(stopCamera, 5000);   // page closed or reloaded: free the camera
  });
});

function onMessage(port, msg) {
  if (msg.type === 'start') { owner = port; startCamera(port); }
  else if (msg.type === 'claim') { if (stream) { owner = port; send(port, { type: 'started' }); } }
  else if (msg.type === 'stop') { if (owner === port) { owner = null; stopCamera(); } }
  else if (msg.type === 'preview') { if (owner === port) preview = msg.mode; }
  else if (msg.type === 'ocr') ocr(port, msg);
}

// ---------------------------------------------------------------------------------------------
// Camera + landmarks
// ---------------------------------------------------------------------------------------------
let stream = null, landmarker = null, loading = null, timer = 0, lastVideoTime = -1, lastLm = null;

async function loadLandmarker() {
  const { FaceLandmarker, FilesetResolver } = await import(MP + '/vision_bundle.mjs');
  const files = await FilesetResolver.forVisionTasks(MP + '/wasm');
  const opts = d => ({ baseOptions: { modelAssetPath: MP + '/face_landmarker.task', delegate: d }, runningMode: 'VIDEO', numFaces: 1,
    outputFacialTransformationMatrixes: true, outputFaceBlendshapes: true });
  try { return await FaceLandmarker.createFromOptions(files, opts('GPU')); }
  catch { return await FaceLandmarker.createFromOptions(files, opts('CPU')); }
}

async function startCamera(port) {
  try {
    if (!stream) {
      const perm = await navigator.permissions.query({ name: 'camera' }).catch(() => null);
      if (perm?.state === 'denied') throw Object.assign(new Error('permission'), { name: 'NeedPermission' });
      // "prompt": this hidden page cannot show the question; getUserMedia then fails with NotAllowedError
      // and the panel offers the one-time permission page.
      stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' } });
      video.srcObject = stream; await video.play();
    }
    if (!landmarker) {
      send(port, { type: 'loading' });
      landmarker = await (loading ||= loadLandmarker());
    }
    send(port, { type: 'started' });
    clearInterval(timer); timer = setInterval(detect, 15);
  } catch (e) {
    stopCamera();
    send(port, { type: 'error', name: e.name || 'Error', message: e.message || String(e) });
  }
}

function stopCamera() {
  clearInterval(timer); timer = 0;
  stream?.getTracks().forEach(t => t.stop()); stream = null; video.srcObject = null; lastLm = null;
  Q.det = []; Q.nose = []; Q.times = []; Q.lum = Q.bg = null;
}

// MediaPipe face-mesh indices. Eye A: corners 33/133, lids 159/145, iris 468. Eye B: 362/263, 386/374, iris 473.
const EYES = [{ c1: 33, c2: 133, top: 159, bottom: 145, iris: 468 }, { c1: 362, c2: 263, top: 386, bottom: 374, iris: 473 }];
function eye(lm, e) {
  const a = lm[e.c1], b = lm[e.c2], i = lm[e.iris], t = lm[e.top], d = lm[e.bottom];
  const ax = b.x - a.x, ay = b.y - a.y, len2 = ax * ax + ay * ay, len = Math.sqrt(len2);
  if (len2 < 1e-8) return null;
  const px = i.x - a.x, py = i.y - a.y, mx = (t.x + d.x) / 2 - a.x, my = (t.y + d.y) / 2 - a.y;
  return { h: (px * ax + py * ay) / len2, v: ((py * ax - px * ay) - (my * ax - mx * ay)) / len2, open: Math.hypot(d.x - t.x, d.y - t.y) / len };
}
function measure(res) {
  const lm = res.faceLandmarks?.[0];
  if (!lm || lm.length < 478) return null;
  const A = eye(lm, EYES[0]), B = eye(lm, EYES[1]);
  if (!A || !B) return null;
  const m = res.facialTransformationMatrixes?.[0]?.data;
  let head = [0, 0, 0, 0, 0, 0, 0];
  if (m) {
    const colMajor = Math.abs(m[14]) > Math.abs(m[11]);
    const t = colMajor ? [m[12], m[13], m[14]] : [m[3], m[7], m[11]];
    head = [m[2], m[6], m[8], m[9], t[0] / 10, t[1] / 10, t[2] / 10];
  }
  const bs = {};
  for (const c of res.faceBlendshapes?.[0]?.categories || []) bs[c.categoryName] = c.score;
  const g = k => bs[k] ?? 0;
  return { h: (A.h + B.h) / 2, v: (A.v + B.v) / 2, open: (A.open + B.open) / 2, head,
    hA: A.h, vA: A.v, hB: B.h, vB: B.v,
    bsH: g('eyeLookInLeft') + g('eyeLookOutRight') - g('eyeLookOutLeft') - g('eyeLookInRight'),
    bsV: g('eyeLookUpLeft') + g('eyeLookUpRight') - g('eyeLookDownLeft') - g('eyeLookDownRight'),
    blink: (g('eyeBlinkLeft') + g('eyeBlinkRight')) / 2, hasBs: 'eyeBlinkLeft' in bs,
    nose: [lm[1].x, lm[1].y], iod: Math.hypot(lm[33].x - lm[263].x, lm[33].y - lm[263].y) };
}

let lastQualityAt = 0, lastThumbAt = 0, failSince = 0;
function detect() {
  if (!stream || !landmarker || video.readyState < 2 || video.currentTime === lastVideoTime) return;
  lastVideoTime = video.currentTime;
  const now = performance.now();
  let res = {};
  try { res = landmarker.detectForVideo(video, now); failSince = 0; }
  catch (e) {                                  // a bad frame counts as "no face"; a camera that never works is reported
    self.__err = String(e?.message || e);
    failSince ||= now;
    if (now - failSince > 4000) { failSince = 0; send(owner, { type: 'warn', message: 'Le modèle n\'arrive pas à lire l\'image de la caméra.' }); }
  }
  lastLm = res.faceLandmarks?.[0] || null;
  const r = measure(res);
  trackQuality(now, r);
  send(owner, { type: 'frame', r });
  if (now - lastQualityAt > 300) { lastQualityAt = now; send(owner, { type: 'quality', list: quality(), fps: Q.times.length }); }
  const every = preview === 'big' ? 120 : preview === 'mini' ? 450 : 0;
  if (every && now - lastThumbAt > every) { lastThumbAt = now; send(owner, { type: 'thumb', url: paint() }); }
}

// ---------- Quality checks (same rules as the Regard page) ----------
const Q = { det: [], nose: [], times: [], lum: null, bg: null, iris: 0, n: 0, r: null };
const off = new OffscreenCanvas(96, 54);
function trackQuality(now, r) {
  Q.det.push([now, !!r]); while (Q.det.length && now - Q.det[0][0] > 1500) Q.det.shift();
  Q.times.push(now); while (Q.times.length && now - Q.times[0] > 1000) Q.times.shift();
  if (r) Q.nose.push([now, r.nose]); while (Q.nose.length && now - Q.nose[0][0] > 1000) Q.nose.shift();
  Q.r = r;
  const lm = lastLm;
  if (lm && video.videoWidth) Q.iris = Math.hypot((lm[469].x - lm[471].x) * video.videoWidth, (lm[469].y - lm[471].y) * video.videoHeight);
  if (lm && ++Q.n % 10 === 0) {
    const c = off.getContext('2d', { willReadFrequently: true }); c.drawImage(video, 0, 0, 96, 54);
    const d = c.getImageData(0, 0, 96, 54).data;
    let x0 = 1, x1 = 0, y0 = 1, y1 = 0; for (const p of lm) { x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y); }
    let fi = 0, fn = 0, bi = 0, bn = 0;
    for (let y = 0; y < 54; y++) for (let x = 0; x < 96; x++) {
      const k = (y * 96 + x) * 4, L = 0.299 * d[k] + 0.587 * d[k + 1] + 0.114 * d[k + 2];
      if (x / 96 >= x0 && x / 96 <= x1 && y / 54 >= y0 && y / 54 <= y1) { fi += L; fn++; } else { bi += L; bn++; }
    }
    Q.lum = fn ? fi / fn : null; Q.bg = bn ? bi / bn : null;
  }
}
function quality() {
  const rate = Q.det.length ? Q.det.filter(d => d[1]).length / Q.det.length : 0, r = Q.r, fps = Q.times.length;
  const sd = a => { if (a.length < 5) return 1; const m = a.reduce((s, v) => s + v, 0) / a.length; return Math.sqrt(a.reduce((s, v) => s + (v - m) ** 2, 0) / a.length); };
  const still = Math.max(sd(Q.nose.map(n => n[1][0])), sd(Q.nose.map(n => n[1][1])));
  const back = Q.lum !== null && Q.bg !== null && Q.bg - Q.lum > 45;
  return [
    { k: 'face', label: 'Visage détecté', ok: rate > 0.85, val: Math.round(rate * 100) + ' %', tip: 'Mettez-vous face à la caméra, rien devant les yeux (cheveux, main).' },
    { k: 'light', label: 'Lumière sur le visage', ok: Q.lum !== null && Q.lum >= 70 && Q.lum <= 225 && !back, val: Q.lum === null ? '—' : Math.round(Q.lum / 2.55) + ' %',
      tip: Q.lum === null ? '' : back ? 'Contre-jour : la lumière est derrière vous. Tournez-vous vers la fenêtre ou allumez une lampe devant vous.'
        : Q.lum < 70 ? 'Trop sombre : allumez une lampe face à vous (derrière l\'écran).' : 'Trop de lumière directe : baissez-la ou éloignez la lampe.' },
    { k: 'dist', label: 'Distance', ok: !!r && r.iod >= 0.065 && r.iod <= 0.21, val: r ? (r.iod < 0.065 ? 'trop loin' : r.iod > 0.21 ? 'trop près' : 'bonne') : '—',
      tip: r && r.iod > 0.21 ? 'Reculez un peu (50–70 cm de l\'écran).' : 'Rapprochez-vous (50–70 cm de l\'écran).' },
    { k: 'center', label: 'Visage centré', ok: !!r && Math.abs(r.nose[0] - 0.5) < 0.16 && Math.abs(r.nose[1] - 0.5) < 0.22, val: r ? 'ok' : '—',
      tip: 'Placez votre visage au milieu de l\'image ; la caméra doit être à hauteur des yeux.' },
    { k: 'iris', label: 'Taille de l\'iris', ok: Q.iris >= 9, val: lastLm ? Math.round(Q.iris) + ' px' : '—',
      tip: 'Iris trop petit à l\'image : rapprochez-vous, nettoyez l\'objectif, ou utilisez une caméra HD.' },
    { k: 'still', label: 'Tête stable', ok: still < 0.006, val: Q.nose.length > 4 ? (still < 0.006 ? 'oui' : 'bouge') : '—', tip: 'Gardez la tête immobile (appuyez-vous au dossier).' },
    { k: 'fps', label: 'Vitesse', ok: fps >= 15, val: fps + ' i/s', tip: 'Calcul trop lent : fermez des onglets, branchez le chargeur.' },
  ];
}

// ---------- What the model sees: mirrored camera image with eyes and irises ----------
const EYE_A = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246];
const EYE_B = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398];
function paint() {
  const c = thumb.getContext('2d'), w = thumb.width, h = thumb.height, vw = video.videoWidth, vh = video.videoHeight;
  c.fillStyle = '#0B0B0F'; c.fillRect(0, 0, w, h);
  if (!vw) return thumb.toDataURL('image/jpeg', 0.7);
  c.save(); c.translate(w, 0); c.scale(-1, 1); c.drawImage(video, 0, 0, vw, vh, 0, 0, w, h); c.restore();
  const lm = lastLm;
  if (!lm) {
    c.fillStyle = 'rgba(196,39,27,.92)'; c.font = '700 26px system-ui'; c.textAlign = 'center'; c.fillText('Aucun visage détecté', w / 2, h / 2);
    return thumb.toDataURL('image/jpeg', 0.7);
  }
  const X = p => (1 - p.x) * w, Y = p => p.y * h;
  const good = quality().filter(q => ['face', 'iris', 'light'].includes(q.k)).every(q => q.ok), col = good ? '#4CC38A' : '#FF8A80';
  const poly = idx => { c.beginPath(); idx.forEach((k, i) => (i ? c.lineTo(X(lm[k]), Y(lm[k])) : c.moveTo(X(lm[k]), Y(lm[k])))); c.closePath(); c.stroke(); };
  c.strokeStyle = col; c.lineWidth = 2; poly(EYE_A); poly(EYE_B);
  for (const [ci, ei] of [[468, 469], [473, 474]]) {
    const cx = X(lm[ci]), cy = Y(lm[ci]), rr = Math.hypot(cx - X(lm[ei]), cy - Y(lm[ei]));
    c.beginPath(); c.arc(cx, cy, rr, 0, 7); c.stroke(); c.fillStyle = col; c.beginPath(); c.arc(cx, cy, Math.max(2, rr / 4), 0, 7); c.fill();
  }
  return thumb.toDataURL('image/jpeg', 0.7);
}

// ---------------------------------------------------------------------------------------------
// OCR (Tesseract.js, French + Arabic, all files packaged with the extension)
// ---------------------------------------------------------------------------------------------
let ocrWorker = null, ocrPort = null;
async function getWorker() {
  if (ocrWorker) return ocrWorker;
  ocrWorker = await Tesseract.createWorker(['fra', 'ara'], 1, {
    workerPath: chrome.runtime.getURL('lib/tesseract/worker.min.js'),
    corePath: chrome.runtime.getURL('lib/tesseract/core'),
    langPath: chrome.runtime.getURL('lib/tesseract/lang'),
    gzip: true, workerBlobURL: false, cacheMethod: 'none',
    logger: m => { if (m.status === 'recognizing text') send(ocrPort, { type: 'ocr-progress', pc: Math.round(m.progress * 100) }); },
  });
  return ocrWorker;
}

/** Tesseract paragraphs -> blocks. Lines clearly taller than the usual line are headings. */
function ocrBlocks(data) {
  const lineH = median((data.lines || []).map(l => l.bbox.y1 - l.bbox.y0)) || 1;
  const groups = [], linesOf = p => (p.lines?.length ? p.lines : [{ text: p.text, bbox: p.bbox, confidence: p.confidence }]);
  const gaps = (data.paragraphs || []).flatMap(p => linesOf(p).slice(1).map((l, i) => l.bbox.y0 - linesOf(p)[i].bbox.y1));
  const splitGap = Math.max(lineH * 0.9, (gaps.length ? median(gaps) : lineH * 0.5) * 2.2);
  for (const p of data.paragraphs || []) {
    let cur = null, prev = null;
    for (const l of linesOf(p)) {
      if (!cur || (prev && l.bbox.y0 - prev.bbox.y1 > splitGap)) groups.push(cur = []);
      cur.push(l); prev = l;
    }
  }
  const blocks = groups.map(lines => {
    const h = median(lines.map(l => l.bbox.y1 - l.bbox.y0));
    const text = lines.map(l => l.text.trim()).join('\n').replace(/-\n(?=\p{Ll})/gu, '').replace(/\s*\n\s*/g, ' ').trim();
    const caps = /\p{Lu}/u.test(text) && text === text.toUpperCase();
    const heading = lines.length <= 2 && text.length < 90 && (h > lineH * 1.3 || (lines.length === 1 && (caps || (h > lineH * 1.12 && !/[.,;:!?]$/.test(text)))));
    const bbox = { x0: Math.min(...lines.map(l => l.bbox.x0)), y0: Math.min(...lines.map(l => l.bbox.y0)), x1: Math.max(...lines.map(l => l.bbox.x1)), y1: Math.max(...lines.map(l => l.bbox.y1)) };
    return { text, heading, conf: lines.reduce((s, l) => s + (l.confidence ?? 100), 0) / lines.length, bbox };
  }).filter(b => b.text);
  return blocks.length ? blocks : (data.text || '').split(/\n\s*\n/).map(t => ({ text: t.trim().replace(/\s*\n\s*/g, ' ') })).filter(b => b.text);
}

let ocrBusy = false;
async function ocr(port, { id, url, dataUrl }) {
  if (ocrBusy) return send(port, { type: 'ocr-error', id, code: 'busy', message: 'Une image est déjà en cours de lecture.' });
  ocrBusy = true; ocrPort = port;
  try {
    let blob;
    try { blob = await (await fetch(dataUrl || url, { credentials: 'omit' })).blob(); }
    catch { return send(port, { type: 'ocr-error', id, code: 'fetch', message: 'image non téléchargeable' }); }
    if (!blob.type.startsWith('image/')) return send(port, { type: 'ocr-error', id, code: 'fetch', message: 'pas une image' });
    const bmp = await createImageBitmap(blob); const w = bmp.width, h = bmp.height; bmp.close();
    send(port, { type: 'ocr-progress', pc: 0, stage: 'load' });
    const worker = await getWorker();
    const { data } = await worker.recognize(blob);
    send(port, { type: 'ocr-result', id, blocks: ocrBlocks(data), confidence: Math.round(data.confidence || 0), w, h });
  } catch (e) {
    send(port, { type: 'ocr-error', id, code: 'ocr', message: e.message || String(e) });
  } finally { ocrBusy = false; }
}
