// The "user agent": runs a real task the way a blind, keyboard-only user would.
// It may only (1) find things by role + accessible name, as a screen reader exposes them,
// and (2) move with the Tab key and act with Enter / Space / typing. No mouse, no CSS selectors.
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { serve, launch } from './browser.mjs';
import { explore } from './explore.mjs';

const require = createRequire(import.meta.url);
const AXE = require.resolve('axe-core/axe.min.js');
const MAX_TABS = 40;
const ROLE_FR = { textbox: 'champ de texte', combobox: 'liste déroulante', checkbox: 'case à cocher', button: 'bouton', link: 'lien' };
const fr = r => ROLE_FR[r] || r;

const isFocused = loc => loc.evaluate(el => el === document.activeElement).catch(() => false);

/** What a screen reader says on the focused element, from the accessibility tree. */
async function speakFocused(page) {
  const info = await page.evaluate(() => {
    const el = document.activeElement;
    if (!el || el === document.body) return null;
    if (!el.dataset.a11yId) el.dataset.a11yId = String(Math.random()).slice(2, 10);
    return { id: el.dataset.a11yId, tag: el.tagName.toLowerCase() };
  });
  if (!info) return null;
  let aria = '';
  try { aria = await page.locator(':focus').ariaSnapshot({ timeout: 1000 }); } catch {}
  const first = (aria.split('\n')[0] || '').replace(/^- /, '').trim();
  const m = first.match(/^([a-z]+)(?: "(.*?)")?/);
  return { id: info.id, tag: info.tag, role: m ? m[1] : info.tag, name: m && m[2] ? m[2] : '' };
}

/** Tab through the whole page and record what is announced at each stop. */
async function transcript(page) {
  await page.evaluate(() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); });
  const stops = [], seen = new Set();
  for (let i = 0; i < MAX_TABS; i++) {
    await page.keyboard.press('Tab');
    const s = await speakFocused(page);
    if (!s || seen.has(s.id)) break;
    seen.add(s.id);
    stops.push({ role: s.role, name: s.name });
  }
  return stops;
}

/** Interactive-looking elements a keyboard can never reach (clickable divs, etc.). */
async function unreachableClickables(page) {
  return page.evaluate(() => {
    const out = [];
    for (const el of document.querySelectorAll('body *')) {
      const clickable = el.hasAttribute('onclick') || getComputedStyle(el).cursor === 'pointer';
      const native = el.matches('a[href],button,input,select,textarea,summary,[tabindex]');
      if (clickable && !native && !el.closest('a[href],button,label')) {
        out.push({ tag: el.tagName.toLowerCase(), text: el.textContent.trim().slice(0, 80) });
      }
    }
    return out;
  });
}

/** Language and direction checks for Arabic / French pages (beyond axe). */
async function rtlChecks(page) {
  return page.evaluate(() => {
    const text = document.body.innerText;
    const ar = (text.match(/[؀-ۿ]/g) || []).length;
    const lat = (text.match(/[A-Za-zÀ-ÿ]/g) || []).length;
    const cssRtl = getComputedStyle(document.body).direction === 'rtl';
    // Arabic words use fewer letters than French ones, so weigh Arabic letters x2.
    const main = (cssRtl || ar * 2 > lat) ? 'ar' : 'fr';
    const html = document.documentElement;
    const issues = [];
    const lang = html.getAttribute('lang');
    if (!lang) issues.push({ id: 'lang-missing', rgaa: '8.3', impact: 'serious',
      msg: `Pas d'attribut lang : le lecteur d'écran lit la page (${main === 'ar' ? 'arabe' : 'français'}) avec la mauvaise voix.` });
    else if (!lang.toLowerCase().startsWith(main)) issues.push({ id: 'lang-mismatch', rgaa: '8.3', impact: 'serious',
      msg: `lang="${lang}" mais le texte est majoritairement en ${main === 'ar' ? 'arabe' : 'français'}.` });
    if (main === 'ar' && html.getAttribute('dir') !== 'rtl') issues.push({ id: 'dir-missing', rgaa: '8.10', impact: 'moderate',
      msg: 'Page en arabe sans dir="rtl" sur <html> : le sens de lecture n\'est donné que par le CSS, pas aux technologies d\'assistance.' });
    return { mainLang: main, arabicChars: ar, latinChars: lat, issues };
  });
}

async function runAxe(page) {
  await page.addScriptTag({ path: AXE });
  const r = await page.evaluate(() => window.axe.run(document, { resultTypes: ['violations'] }));
  return r.violations.map(v => ({
    id: v.id, impact: v.impact, help: v.help, tags: v.tags,
    nodes: v.nodes.map(n => n.target.join(' ')),
  }));
}

/** Explain why a step failed, in words a product owner understands. */
async function diagnose(page, step) {
  const re = new RegExp(step.name, 'i');
  const visible = page.getByText(re).first();
  if (await visible.count()) {
    const tag = await visible.evaluate(el => ({ tag: el.tagName.toLowerCase(), click: el.hasAttribute('onclick') }));
    if (step.role === 'button' && tag.click)
      return `Le bouton « ${(await visible.innerText()).trim()} » est un <${tag.tag}> cliquable : pas de rôle bouton, pas de focus clavier.`;
    return `Le texte « ${(await visible.innerText()).trim()} » est affiché, mais il n'est pas relié au champ : le lecteur d'écran annonce « ${fr(step.role)} » sans nom.`;
  }
  return `Aucun élément « ${fr(step.role)} » nommé « ${step.name} » dans l'arbre d'accessibilité.`;
}

/** Run one task with keyboard + accessibility tree only. */
async function runTask(page, task) {
  await page.evaluate(() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); });
  const steps = [];
  for (const step of task.steps) {
    const loc = page.getByRole(step.role, { name: new RegExp(step.name, 'i') }).first();
    const r = { say: step.say, role: step.role, name: step.name, ok: false };
    if (!(await loc.count())) { r.why = await diagnose(page, step); r.blocker = 'introuvable'; steps.push(r); continue; }
    let reached = await isFocused(loc), tabs = 0;
    while (!reached && tabs < MAX_TABS) { await page.keyboard.press('Tab'); tabs++; reached = await isFocused(loc); }
    if (!reached) { r.why = `L'élément « ${fr(step.role)} » ${step.name} existe mais n'est pas atteignable avec Tab.`; r.blocker = 'clavier'; steps.push(r); continue; }
    if (step.do === 'fill') await page.keyboard.type(step.value);
    else if (step.do === 'select') await loc.selectOption(step.value); // native <select> is keyboard-operable
    else if (step.do === 'check') await page.keyboard.press('Space');
    else if (step.do === 'press') await page.keyboard.press('Enter');
    r.ok = true; r.tabs = tabs; steps.push(r);
  }
  await page.waitForTimeout(400);
  const e = task.expect;
  const found = await page.getByText(e.text).first();
  const shown = (await found.count()) > 0 && await found.isVisible();
  const announced = shown && await found.evaluate(el => !!el.closest('[aria-live]:not([aria-live="off"]),[role=status],[role=alert],output'));
  const expect = { say: e.say, text: e.text, shown, announced, ok: shown && (!e.announced || announced) };
  if (!shown) expect.why = 'La confirmation n\'apparaît jamais : la tâche n\'a pas pu être terminée.';
  else if (e.announced && !announced) expect.why = 'La confirmation s\'affiche mais n\'est pas annoncée (pas de role="status" / aria-live).';
  let dynamicId = null;
  if (shown) dynamicId = await found.evaluate(el => (el.id ? el.id : el.closest('[id]')?.id) || null);
  return { steps, expect, success: steps.every(s => s.ok) && expect.ok, dynamicId,
    stepsPassed: steps.filter(s => s.ok).length };
}

/** Full audit of a site folder for one task. Writes screenshots into outDir. */
export async function audit({ site, task, outDir, label }) {
  fs.mkdirSync(outDir, { recursive: true });
  const srv = await serve(site);
  const browser = await launch();
  try {
    const ctx = await browser.newContext({ viewport: { width: 1100, height: 900 }, locale: 'ar-TN' });
    const page = await ctx.newPage();
    const url = srv.url + task.page;
    await page.goto(url);
    const shot = path.join(outDir, `${label}-page.png`);
    await page.screenshot({ path: shot, fullPage: true });
    const axe = await runAxe(page);
    await page.goto(url);
    const rtl = await rtlChecks(page);
    const clickables = await unreachableClickables(page);
    const sr = await transcript(page);
    await page.goto(url);
    const result = await runTask(page, task);
    const taskShot = path.join(outDir, `${label}-task.png`);
    await page.screenshot({ path: taskShot, fullPage: true });
    let exploration = null;
    if (task.goal) { await page.goto(url); exploration = await explore(page, task); }
    return { label, url: task.page, task: { id: task.id, title: task.title, persona: task.persona, ...result },
      axe, rtl, clickables, transcript: sr, exploration,
      screenshots: { page: path.basename(shot), task: path.basename(taskShot) } };
  } finally { await browser.close(); await srv.close(); }
}

// CLI: node src/audit.mjs <site> <task.json> <outDir> [label]
if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [site, taskFile, outDir = 'report', label = 'audit'] = process.argv.slice(2);
  const task = JSON.parse(fs.readFileSync(taskFile, 'utf8'));
  const r = await audit({ site, task: task, outDir, label });
  fs.writeFileSync(path.join(outDir, `${label}.json`), JSON.stringify(r, null, 2));
  console.log(JSON.stringify({ success: r.task.success, steps: `${r.task.stepsPassed}/${r.task.steps.length}`,
    axe: r.axe.map(v => `${v.id}(${v.nodes.length})`), rtl: r.rtl.issues.map(i => i.id), transcript: r.transcript }, null, 1));
}
