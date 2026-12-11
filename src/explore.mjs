// Agentic mode: an LLM plays a blind user. It is given a GOAL in plain words, never a script.
// Each turn it only "hears" what a screen reader would announce (role, accessible name, state)
// and chooses one keyboard action. If labels are missing, it is as lost as a real user would be.
import { ask, llmEnabled } from './llm.mjs';

const MAX_TURNS = 16;

/** Everything reachable with Tab, as a screen reader announces it. */
/** Like Ctrl+Home in a screen reader: move the Tab starting point back to the top of the page. */
async function toTop(page) {
  await page.evaluate(() => {
    let s = document.getElementById('__a11y_start');
    if (!s) { s = document.createElement('span'); s.id = '__a11y_start'; s.tabIndex = -1; document.body.prepend(s); }
    s.focus(); window.scrollTo(0, 0);
  });
}

async function hear(page) {
  await toTop(page);
  const stops = [], seen = new Set();
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press('Tab');
    const s = await page.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body) return null;
      if (!el.dataset.a11yId) el.dataset.a11yId = String(Math.random()).slice(2, 10);
      const typed = el.matches('input:not([type=checkbox]):not([type=radio]),textarea,select');
      return { id: el.dataset.a11yId, value: typed ? el.value || null : null, checked: el.type === 'checkbox' ? el.checked : null };
    });
    if (!s || seen.has(s.id)) break;
    seen.add(s.id);
    let aria = '';
    try { aria = await page.locator(':focus').ariaSnapshot({ timeout: 800 }); } catch {}
    stops.push({ ...s, announce: (aria.split('\n')[0] || '').replace(/^- /, '') });
  }
  const live = await page.evaluate(() => [...document.querySelectorAll('[aria-live]:not([aria-live=off]),[role=status],[role=alert]')]
    .map(e => e.textContent.trim()).filter(Boolean));
  return { stops, live };
}

async function focusStop(page, n) {
  await toTop(page);
  for (let i = 0; i <= n; i++) await page.keyboard.press('Tab');
}

export async function explore(page, task) {
  if (!llmEnabled()) return null;
  const log = [];
  for (let turn = 0; turn < MAX_TURNS; turn++) {
    const { stops, live } = await hear(page);
    const heard = stops.map((s, i) => `${i}: ${s.announce || '(silence)'}${s.value ? ` — valeur « ${s.value} »` : ''}${s.checked ? ' — coché' : ''}`).join('\n');
    const prompt = `Tu es ${task.persona}. Tu n'as PAS accès à l'écran : tu entends seulement ce que ton lecteur d'écran annonce.
Ton but : ${task.goal}
Ce que tu entends en appuyant sur Tab, élément par élément :
${heard || '(rien n\'est atteignable au clavier)'}
Messages annoncés par la page : ${live.length ? live.join(' | ') : '(aucun)'}
Actions déjà faites : ${log.map(l => `${l.do} ${l.stop ?? ''} ${l.value ?? ''}`).join('; ') || '(aucune)'}
Choisis UNE action. Si un élément n'a pas de nom, tu ne peux pas savoir à quoi il sert : ne devine pas au hasard.
Réponds uniquement en JSON : {"do":"fill|select|check|press|done|stuck","stop":<numéro>,"value":"...","reason":"phrase courte en français"}`;
    let a;
    try { a = JSON.parse((await ask([{ type: 'text', text: prompt }], 200)).match(/\{[\s\S]*\}/)[0]); }
    catch (e) { log.push({ do: 'stuck', reason: `Erreur LLM : ${e.message}` }); break; }
    log.push(a);
    if (a.do === 'done' || a.do === 'stuck') break;
    const s = stops[a.stop];
    if (!s) { a.reason += ' (élément inexistant)'; continue; }
    await focusStop(page, a.stop);
    if (a.do === 'fill') { await page.keyboard.press('Control+A'); await page.keyboard.type(String(a.value ?? '')); }
    else if (a.do === 'select') {
      // Native <select> is keyboard-operable; pick the option whose spoken text matches.
      const v = await page.locator(':focus').evaluate((el, want) => {
        const o = [...(el.options || [])].find(o => o.text.toLowerCase().includes(String(want).toLowerCase()) || o.value === want);
        return o ? o.value : null;
      }, a.value);
      if (v !== null) await page.locator(':focus').selectOption(v); else a.reason += ' (option introuvable)';
    }
    else if (a.do === 'check') await page.keyboard.press('Space');
    else if (a.do === 'press') { await page.keyboard.press('Enter'); await page.waitForTimeout(300); }
  }
  const found = page.getByText(task.expect.text).first();
  const shown = (await found.count()) > 0 && await found.isVisible();
  const announced = shown && await found.evaluate(el => !!el.closest('[aria-live]:not([aria-live="off"]),[role=status],[role=alert]'));
  return { success: shown && announced, turns: log.length, log };
}
