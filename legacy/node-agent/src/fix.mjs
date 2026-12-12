// The fixer: edits the SOURCE html with minimal, surgical text edits (no reformatting),
// only for barriers it can fix safely. Everything else is reported for a human.
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';
import { parse } from 'parse5';
import { serve, launch } from './browser.mjs';
import { describeImage, nameControl, llmEnabled } from './llm.mjs';

const AR = /[؀-ۿ]/;
const LATIN = /[A-Za-zÀ-ÿ]/;
const INTERACTIVE = new Set(['a', 'button', 'input', 'select', 'textarea', 'label', 'option']);
const CONTROLS = new Set(['input', 'select', 'textarea']);

const attr = (n, k) => n.attrs?.find(a => a.name === k)?.value;
const has = (n, k) => !!n.attrs?.some(a => a.name === k);
const children = n => n.childNodes || [];
const elements = n => children(n).filter(c => c.tagName);
function* walk(n) { yield n; for (const c of children(n)) yield* walk(c); if (n.content) yield* walk(n.content); }
const textOf = n => n.nodeName === '#text' ? n.value : children(n).map(textOf).join('');
const clean = s => s.replace(/\s+/g, ' ').trim();
const hasInteractive = n => [...walk(n)].some(x => x !== n && INTERACTIVE.has(x.tagName));
const escAttr = s => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;');

class Editor {
  constructor(src) { this.src = src; this.edits = []; }
  insertAttrs(node, text) {
    const t = node.sourceCodeLocation.startTag;
    const selfClose = this.src[t.endOffset - 2] === '/';
    const at = t.endOffset - (selfClose ? 2 : 1);
    this.edits.push({ start: at, end: at, text: ' ' + text });
  }
  renameTag(node, newTag, extra = '') {
    const l = node.sourceCodeLocation;
    const s = l.startTag.startOffset + 1;
    this.edits.push({ start: s, end: s + node.tagName.length, text: newTag + (extra ? ' ' + extra : '') });
    if (l.endTag) { const e = l.endTag.startOffset + 2; this.edits.push({ start: e, end: e + node.tagName.length, text: newTag }); }
  }
  snippet(node) { const l = node.sourceCodeLocation.startTag; return this.src.slice(l.startOffset, l.endOffset); }
  apply() {
    let out = this.src;
    for (const e of [...this.edits].sort((a, b) => b.start - a.start)) out = out.slice(0, e.start) + e.text + out.slice(e.end);
    return out;
  }
}

/** Accessible name present without our help? */
function hasName(ctrl, doc) {
  if (['aria-label', 'aria-labelledby', 'title'].some(k => attr(ctrl, k)?.trim())) return true;
  if (['hidden', 'submit', 'button', 'reset', 'image'].includes(attr(ctrl, 'type'))) return true;
  for (let p = ctrl.parentNode; p; p = p.parentNode) if (p.tagName === 'label') return true;
  const id = attr(ctrl, 'id');
  return !!id && [...walk(doc)].some(n => n.tagName === 'label' && attr(n, 'for') === id);
}

/** The visible text a sighted user reads as this control's label. */
function visualLabel(ctrl) {
  const sibs = elements(ctrl.parentNode);
  const i = sibs.indexOf(ctrl);
  const isCheck = ['checkbox', 'radio'].includes(attr(ctrl, 'type'));
  const order = isCheck ? [sibs[i + 1], sibs[i - 1]] : [sibs[i - 1], sibs[i + 1]];
  for (const c of order) if (c && !CONTROLS.has(c.tagName) && c.tagName !== 'img' && !hasInteractive(c) && clean(textOf(c))) return c;
  return null;
}

export async function fixSite({ site, task, hints = {} }) {
  const fixes = [], review = [];
  const files = fs.readdirSync(site).filter(f => f.endsWith('.html'));
  const srv = await serve(site);
  const browser = await launch();
  const page = await browser.newPage({ viewport: { width: 1100, height: 900 } });
  try {
    for (const file of files) {
      const src = fs.readFileSync(path.join(site, file), 'utf8');
      const doc = parse(src, { sourceCodeLocationInfo: true });
      const ed = new Editor(src);
      const all = [...walk(doc)];
      const ids = new Set(all.map(n => attr(n, 'id')).filter(Boolean));
      const newId = base => { let id = base, k = 2; while (ids.has(id)) id = `${base}-${k++}`; ids.add(id); return id; };
      const html = all.find(n => n.tagName === 'html');
      const body = all.find(n => n.tagName === 'body');
      const bodyText = textOf(body);
      const ar = (bodyText.match(/[؀-ۿ]/g) || []).length;
      const lat = (bodyText.match(/[A-Za-zÀ-ÿ]/g) || []).length;
      const css = fs.readdirSync(site).filter(f => f.endsWith('.css')).map(f => fs.readFileSync(path.join(site, f), 'utf8')).join('\n');
      const cssRtl = /body\s*\{[^}]*direction:\s*rtl/.test(css);
      const lang = (cssRtl || ar * 2 > lat) ? 'ar' : 'fr';
      const add = (f) => fixes.push({ file, ...f });

      // 1. Page language and direction (RGAA 8.3, 8.10)
      const want = [];
      if (!has(html, 'lang')) want.push(`lang="${lang}"`);
      if (lang === 'ar' && attr(html, 'dir') !== 'rtl' && !has(html, 'dir')) want.push('dir="rtl"');
      if (want.length) {
        const before = ed.snippet(html);
        ed.insertAttrs(html, want.join(' '));
        add({ rule: 'lang-dir', rgaa: ['8.3', '8.10'], wcag: '3.1.1', kind: 'safe', source: 'règle',
          what: `Langue et sens de lecture déclarés sur <html> (${want.join(' ')}) : NVDA/JAWS lisent l'arabe avec une voix arabe.`,
          before, after: before.replace(/>$/, ' ' + want.join(' ') + '>') });
      }

      // 2. French passages inside an Arabic page (RGAA 8.7)
      if (lang === 'ar') {
        const marked = new Set();
        for (const n of all) {
          if (!n.tagName || !n.sourceCodeLocation || ['script', 'style', 'option', 'title', 'head', 'html', 'body'].includes(n.tagName)) continue;
          const t = clean(textOf(n));
          if (!t || AR.test(t) || !LATIN.test(t) || has(n, 'lang')) continue;
          if (hasInteractive(n) || CONTROLS.has(n.tagName)) continue;
          let p = n.parentNode, inside = false;
          while (p) { if (marked.has(p)) inside = true; p = p.parentNode; }
          if (inside) continue;
          marked.add(n);
          ed.insertAttrs(n, 'lang="fr"');
        }
        if (marked.size) add({ rule: 'lang-fr', rgaa: ['8.7'], wcag: '3.1.2', kind: 'safe', source: 'règle',
          what: `${marked.size} passage(s) en français marqué(s) lang="fr" : le lecteur d'écran change de voix au bon moment.`,
          before: `<${[...marked][0].tagName} class="…">`, after: `<${[...marked][0].tagName} class="…" lang="fr">` });
      }

      // 3. Form controls without an accessible name (RGAA 11.1)
      for (const ctrl of all.filter(n => CONTROLS.has(n.tagName) && n.sourceCodeLocation)) {
        if (hasName(ctrl, doc)) continue;
        const vis = visualLabel(ctrl);
        const before = ed.snippet(ctrl);
        if (vis) {
          let lid = attr(vis, 'id');
          if (!lid) { lid = newId(`lbl-${attr(ctrl, 'id') || ctrl.tagName}`); ed.insertAttrs(vis, `id="${lid}"`); }
          ed.insertAttrs(ctrl, `aria-labelledby="${lid}"`);
          add({ rule: 'label', rgaa: ['11.1'], wcag: '1.3.1 / 4.1.2', kind: 'safe', source: 'règle',
            what: `Champ relié à son étiquette visible « ${clean(textOf(vis))} ».`,
            before, after: before.replace(/(\/?>)$/, ` aria-labelledby="${lid}"$1`) });
        } else {
          const context = clean(textOf(ctrl.parentNode)).slice(0, 300);
          const proposal = await nameControl({ html: before, context, pageLang: lang });
          const name = proposal ? `${proposal.ar} / ${proposal.fr}` : clean(attr(ctrl, 'placeholder') || attr(ctrl, 'name') || attr(ctrl, 'id') || '');
          if (!name) { review.push({ file, rgaa: '11.1', what: `Champ sans étiquette ni indice : ${before}` }); continue; }
          ed.insertAttrs(ctrl, `aria-label="${escAttr(name)}"`);
          add({ rule: 'label', rgaa: ['11.1', '11.2'], wcag: '4.1.2', kind: 'review', source: proposal ? 'LLM' : 'règle',
            what: `Nom accessible proposé « ${name} » (à relire : aucune étiquette visible).`, before,
            after: before.replace(/(\/?>)$/, ` aria-label="${escAttr(name)}"$1`) });
        }
      }

      // 4. Clickable non-buttons (RGAA 7.1, 7.3, 12.x)
      for (const n of all.filter(n => n.sourceCodeLocation && has(n, 'onclick') && !INTERACTIVE.has(n.tagName) && !has(n, 'role'))) {
        if (!['div', 'span', 'li', 'p', 'td'].includes(n.tagName) || hasInteractive(n) || !clean(textOf(n))) {
          review.push({ file, rgaa: '7.1', what: `Élément cliquable non standard à revoir : ${ed.snippet(n)}` }); continue;
        }
        const before = ed.snippet(n);
        ed.renameTag(n, 'button', 'type="button"');
        add({ rule: 'clickable-div', rgaa: ['7.1', '7.3'], wcag: '2.1.1 / 4.1.2', kind: 'safe', source: 'règle',
          what: `<${n.tagName}> cliquable « ${clean(textOf(n))} » remplacé par un vrai <button> : focus clavier, Entrée/Espace, annoncé « bouton ».`,
          before, after: before.replace(new RegExp('^<' + n.tagName), '<button type="button"') });
      }

      // 5. Status messages written by script, never announced (RGAA 7.5)
      const scripts = all.filter(n => n.tagName === 'script').map(textOf).join('\n');
      for (const n of all.filter(n => n.sourceCodeLocation && attr(n, 'id'))) {
        const id = attr(n, 'id');
        const written = new RegExp(`getElementById\\(['"]${id}['"]\\)`).test(scripts) && /\.(textContent|innerHTML|innerText)\s*=/.test(scripts);
        const empty = !clean(textOf(n)) && !elements(n).length;
        if (!(empty && (written || hints.dynamicId === id)) || has(n, 'role') || has(n, 'aria-live')) continue;
        if (CONTROLS.has(n.tagName)) continue;
        const before = ed.snippet(n);
        ed.insertAttrs(n, 'role="status" aria-live="polite"');
        add({ rule: 'status-message', rgaa: ['7.5'], wcag: '4.1.3', kind: 'safe', source: 'règle',
          what: `Zone de message #${id} déclarée role="status" : la confirmation et les erreurs sont lues à voix haute.`,
          before, after: before.replace(/>$/, ' role="status" aria-live="polite">') });
      }

      // 6. Images without alt (RGAA 1.1, 1.3) — needs judgement, so LLM + human review
      await page.goto(srv.url + file);
      for (const img of all.filter(n => n.tagName === 'img' && n.sourceCodeLocation && !has(n, 'alt'))) {
        const src = attr(img, 'src') || '';
        const before = ed.snippet(img);
        const context = clean(textOf(img.parentNode.parentNode || img.parentNode)).slice(0, 400);
        let shot = null;
        try { shot = (await page.locator(`img[src="${src}"]`).first().screenshot()).toString('base64'); } catch {}
        const d = shot ? await describeImage({ pngBase64: shot, context, pageLang: lang }) : null;
        let alt, source = 'LLM';
        if (d?.decorative) alt = '';
        else if (d?.ar || d?.fr) alt = [d.ar, d.fr].filter(Boolean).join(' — ');
        else { source = 'règle'; alt = fallbackAlt(img, src); }
        ed.insertAttrs(img, `alt="${escAttr(alt)}"`);
        add({ rule: 'image-alt', rgaa: ['1.1', '1.3'], wcag: '1.1.1', kind: 'review', source,
          what: alt ? `Alternative proposée pour ${src} : « ${alt} »` : `${src} jugée décorative : alt="".`,
          before, after: before.replace(/(\/?>)$/, ` alt="${escAttr(alt)}"$1`), alt, img: src });
      }

      const out = ed.apply();
      if (out !== src) fs.writeFileSync(path.join(site, file), out);
    }
  } finally { await browser.close(); await srv.close(); }
  return { fixes, review, llm: llmEnabled() };
}

function fallbackAlt(img, src) {
  const words = path.basename(src).replace(/\.\w+$/, '').replace(/[-_]+/g, ' ').trim();
  const near = elements(img.parentNode).map(n => clean(textOf(n))).filter(Boolean)[0] || '';
  if (/logo/i.test(src)) return `Logo ${near}`.trim();
  return near ? `${near} : exemple (${words})` : words;
}

// CLI: node src/fix.mjs <site> [before.json]
if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [site, beforeFile] = process.argv.slice(2);
  const hints = beforeFile ? { dynamicId: JSON.parse(fs.readFileSync(beforeFile, 'utf8')).task.dynamicId } : {};
  const r = await fixSite({ site, hints });
  console.log(JSON.stringify(r, null, 1));
}
