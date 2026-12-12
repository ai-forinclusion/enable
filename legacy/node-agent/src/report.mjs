// Evidence for humans: a PR comment (Markdown) and a demo page (HTML).
import { status } from './rgaa.mjs';

const ROLE_FR = { textbox: 'zone de texte', combobox: 'liste déroulante', checkbox: 'case à cocher', button: 'bouton',
  link: 'lien', radio: 'bouton radio', img: 'image', heading: 'titre' };
const say = s => s ? `${s.name ? `« ${s.name} », ` : ''}${ROLE_FR[s.role] || s.role}${s.name ? '' : ' (sans nom)'}` : '— (inaccessible au clavier)';
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const md = s => String(s ?? '').replace(/</g, '&lt;').replace(/\|/g, '\\|');
const axeCount = r => r.axe.reduce((n, v) => n + v.nodes.length, 0) + r.rtl.issues.length;

function rows(before, after) {
  const axeIds = [...new Set([...before.axe.map(v => v.id), ...after.axe.map(v => v.id)])];
  const n = (r, id) => r.axe.find(v => v.id === id)?.nodes.length || 0;
  const rtlIds = [...new Set([...before.rtl.issues, ...after.rtl.issues].map(i => i.id))];
  const m = (r, id) => r.rtl.issues.some(i => i.id === id) ? 1 : 0;
  return [...axeIds.map(id => ({ id, src: 'axe-core', b: n(before, id), a: n(after, id),
    help: (before.axe.find(v => v.id === id) || after.axe.find(v => v.id === id)).help })),
    ...rtlIds.map(id => ({ id, src: 'AR/FR', b: m(before, id), a: m(after, id),
      help: [...before.rtl.issues, ...after.rtl.issues].find(i => i.id === id).msg }))];
}

export function markdown({ task, before, verdict, fixes, review, images = {}, llm, links = {} }) {
  const after = verdict.after;
  const L = [];
  L.push(`## ♿ A11y Agent — ${task.title}`, '');
  L.push(`**Persona :** ${task.persona}`, '');
  L.push(`| | Avant | Après |`, `|---|---|---|`);
  L.push(`| Tâche réelle | ${before.task.success ? '✅ réussie' : '❌ **bloquée**'} (${before.task.stepsPassed}/${before.task.steps.length} étapes) | ${after.task.success ? '✅ **réussie**' : '❌ bloquée'} (${after.task.stepsPassed}/${after.task.steps.length} étapes) |`);
  L.push(`| Erreurs détectées (axe-core + AR/FR) | ${axeCount(before)} | ${axeCount(after)} |`);
  const sb = status(before), sa = status(after);
  L.push(`| Critères RGAA mesurés respectés | ${sb.filter(x => x.ok).length}/${sb.length} | ${sa.filter(x => x.ok).length}/${sa.length} |`, '');
  L.push(`**Vérificateur indépendant : ${verdict.ok ? '✅' : '⛔'} ${verdict.verdict}**`, '');
  for (const c of verdict.checks) L.push(`- ${c.ok ? '✅' : '❌'} ${md(c.msg)}`);
  L.push('');
  L.push(`### 🔊 Ce que le lecteur d'écran annonce, touche Tab par touche Tab`, '', `| Tab | Avant | Après |`, `|---|---|---|`);
  const len = Math.max(before.transcript.length, after.transcript.length);
  for (let i = 0; i < len; i++) L.push(`| ${i + 1} | ${say(before.transcript[i])} | ${say(after.transcript[i])} |`);
  L.push('', `### 🧭 Parcours « ${task.title} »`, '', `| Étape | Avant | Après |`, `|---|---|---|`);
  before.task.steps.forEach((s, i) => {
    const a = after.task.steps[i];
    L.push(`| ${s.say} | ${s.ok ? '✅' : `❌ ${md(s.why)}`} | ${a.ok ? '✅' : `❌ ${md(a.why)}`} |`);
  });
  L.push(`| ${task.expect.say} | ${before.task.expect.ok ? '✅' : `❌ ${before.task.expect.why}`} | ${after.task.expect.ok ? '✅' : `❌ ${after.task.expect.why}`} |`, '');
  if (before.exploration || after.exploration) {
    L.push(`### 🤖 Agent autonome (LLM) : on lui donne seulement le but, il n'entend que le lecteur d'écran`, '', `> ${md(task.goal)}`, '');
    for (const [k, r] of [['Avant', before.exploration], ['Après', after.exploration]]) {
      if (!r) continue;
      L.push(`**${k} : ${r.success ? '✅ inscription réussie' : '❌ échec'}** en ${r.turns} actions`, '');
      for (const a of r.log) L.push(`- \`${a.do}${a.stop !== undefined ? ' #' + a.stop : ''}\` ${md(a.reason || '')}`);
      L.push('');
    }
  }
  L.push(`### 🛠️ Corrections (${fixes.filter(f => f.kind === 'safe').length} sûres, ${fixes.filter(f => f.kind === 'review').length} à relire)`, '');
  for (const f of fixes) {
    L.push(`- ${f.kind === 'safe' ? '🟢' : '🟡'} **RGAA ${f.rgaa.join(', ')}** · WCAG ${f.wcag} · _${f.source}_ — ${md(f.what)}`);
    L.push('  ```diff', `  - ${f.before}`, `  + ${f.after}`, '  ```');
  }
  L.push('', `### 👤 Pour un humain`, '');
  const human = [...verdict.review, ...review.map(r => `RGAA ${r.rgaa} : ${r.what}`),
    ...after.axe.map(v => `axe \`${v.id}\` (${v.nodes.length}) : ${v.help} — non corrigé automatiquement (choix de design).`)];
  if (human.length) for (const h of human) L.push(`- [ ] ${md(h)}`); else L.push('- Rien.');
  L.push('');
  if (images.before && images.after) L.push(`### 📸 Preuves`, '', `| Avant (fin du parcours) | Après (fin du parcours) |`, `|---|---|`, `| <img src="${images.before}" width="420"> | <img src="${images.after}" width="420"> |`, '');
  if (links.declaration) L.push(`📄 [Brouillon de déclaration RGAA](${links.declaration}) — critères mesurés pré-remplis, critères manuels marqués pour l'auditeur.`, '');
  L.push(`<sub>A11y Agent · agent de tâche (clavier + arbre d'accessibilité) → correcteur → vérificateur indépendant · axe-core${llm ? ` · ${llm}` : ' · LLM désactivé (règles seules)'}</sub>`);
  return L.join('\n');
}

export function html({ task, before, verdict, fixes, review, declarationMd }) {
  const after = verdict.after;
  const len = Math.max(before.transcript.length, after.transcript.length);
  const tr = [];
  for (let i = 0; i < len; i++) tr.push(`<tr><td>${i + 1}</td><td class="${before.transcript[i]?.name ? '' : 'bad'}">${esc(say(before.transcript[i]))}</td><td class="${after.transcript[i]?.name ? 'good' : 'bad'}">${esc(say(after.transcript[i]))}</td></tr>`);
  const steps = before.task.steps.map((s, i) => `<tr><td>${esc(s.say)}</td><td class="${s.ok ? 'good' : 'bad'}">${s.ok ? '✅' : '❌ ' + esc(s.why)}</td><td class="${after.task.steps[i].ok ? 'good' : 'bad'}">${after.task.steps[i].ok ? '✅' : '❌ ' + esc(after.task.steps[i].why)}</td></tr>`).join('');
  const rules = rows(before, after).map(r => `<tr><td><code>${esc(r.id)}</code> <small>${r.src}</small></td><td>${esc(r.help)}</td><td class="${r.b ? 'bad' : ''}">${r.b}</td><td class="${r.a ? 'bad' : 'good'}">${r.a}</td></tr>`).join('');
  const fx = fixes.map(f => `<li><span class="tag ${f.kind}">${f.kind === 'safe' ? 'sûr' : 'à relire'}</span> <b>RGAA ${f.rgaa.join(', ')}</b> · <i>${esc(f.source)}</i> — ${esc(f.what)}<pre><span class="del">- ${esc(f.before)}</span>\n<span class="add">+ ${esc(f.after)}</span></pre></li>`).join('');
  const human = [...verdict.review, ...review.map(r => r.what), ...after.axe.map(v => `axe ${v.id} : ${v.help}`)].map(h => `<li>${esc(h)}</li>`).join('');
  const data = JSON.stringify({ before: before.transcript, after: after.transcript });
  return `<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>A11y Agent — rapport</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><style>
body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f6f8;color:#16212a}
header{background:#14213d;color:#fff;padding:22px 32px}header h1{margin:0;font-size:26px}header p{margin:6px 0 0;opacity:.85}
main{max-width:1100px;margin:0 auto;padding:24px}section{background:#fff;border-radius:12px;padding:20px 24px;margin-bottom:18px;box-shadow:0 2px 10px rgba(0,0,0,.06)}
h2{margin-top:0;font-size:20px}.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.kpi{border-radius:12px;padding:16px;background:#f4f6f8}
.kpi b{display:block;font-size:30px}.big{font-size:22px;font-weight:700}.ok{color:#1b7a3a}.ko{color:#b3261e}
table{width:100%;border-collapse:collapse}td,th{padding:8px 10px;border-bottom:1px solid #e3e8ec;text-align:start;vertical-align:top}
td.bad{background:#fdecea}td.good{background:#e8f5ec}.shots{display:grid;grid-template-columns:1fr 1fr;gap:16px}.shots img{width:100%;border:1px solid #ddd;border-radius:8px}
pre{background:#0f172a;color:#e2e8f0;padding:10px;border-radius:8px;overflow:auto;font-size:13px}.del{color:#fca5a5}.add{color:#86efac}
.tag{font-size:12px;padding:2px 8px;border-radius:10px}.tag.safe{background:#d1fae5}.tag.review{background:#fef3c7}
button{font:inherit;padding:10px 16px;border-radius:8px;border:0;background:#14213d;color:#fff;cursor:pointer;margin-inline-end:8px}button:focus{outline:3px solid #fca311;outline-offset:2px}
.verdict{font-size:18px;font-weight:700;padding:12px 16px;border-radius:10px;background:${verdict.ok ? '#e8f5ec' : '#fdecea'}}
</style></head><body><header><h1>♿ A11y Agent</h1><p>${esc(task.title)} — ${esc(task.persona)}</p></header><main>
<section><div class="kpis">
<div class="kpi">Tâche réelle<b class="${before.task.success ? 'ok' : 'ko'}">${before.task.stepsPassed}/${before.task.steps.length}</b>avant → <span class="big ${after.task.success ? 'ok' : 'ko'}">${after.task.stepsPassed}/${after.task.steps.length}</span> après</div>
<div class="kpi">Erreurs détectées<b class="ko">${axeCount(before)}</b>avant → <span class="big">${axeCount(after)}</span> après</div>
<div class="kpi">Critères RGAA mesurés<b>${status(before).filter(x => x.ok).length}/${status(before).length}</b>avant → <span class="big ok">${status(after).filter(x => x.ok).length}/${status(after).length}</span> après</div>
</div><p class="verdict">Vérificateur indépendant : ${esc(verdict.verdict)}</p><ul>${verdict.checks.map(c => `<li>${c.ok ? '✅' : '❌'} ${esc(c.msg)}</li>`).join('')}</ul></section>
<section><h2>🔊 Ce que le lecteur d'écran annonce</h2><p><button id="play-before">▶ Écouter avant</button><button id="play-after">▶ Écouter après</button></p>
<table><tr><th>Tab</th><th>Avant</th><th>Après</th></tr>${tr.join('')}</table></section>
${[['Avant', before.exploration], ['Après', after.exploration]].filter(x => x[1]).length ? `<section><h2>🤖 Agent autonome (LLM) — seulement le but, seulement l'audio</h2><p><i>${esc(task.goal)}</i></p><div class="shots">${[['Avant', before.exploration], ['Après', after.exploration]].filter(x => x[1]).map(([k, r]) => `<div><h3 class="${r.success ? 'ok' : 'ko'}">${k} : ${r.success ? '✅ réussie' : '❌ échec'} (${r.turns} actions)</h3><ol>${r.log.map(a => `<li><code>${esc(a.do)}${a.stop !== undefined ? ' #' + a.stop : ''}</code> ${esc(a.reason || '')}</li>`).join('')}</ol></div>`).join('')}</div></section>` : ''}
<section><h2>🧭 Parcours</h2><table><tr><th>Étape</th><th>Avant</th><th>Après</th></tr>${steps}</table></section>
<section><h2>📸 Fin du parcours</h2><div class="shots"><figure><img src="before-task.png" alt="Capture avant : formulaire non soumis, aucune confirmation"><figcaption>Avant</figcaption></figure><figure><img src="after-task.png" alt="Capture après : message « Inscription enregistrée » affiché"><figcaption>Après</figcaption></figure></div></section>
<section><h2>📋 Règles</h2><table><tr><th>Règle</th><th>Description</th><th>Avant</th><th>Après</th></tr>${rules}</table></section>
<section><h2>🛠️ Corrections</h2><ul>${fx}</ul></section>
<section><h2>👤 Pour un humain</h2><ul>${human || '<li>Rien.</li>'}</ul></section>
<section><h2>📄 Brouillon de déclaration RGAA</h2><pre style="white-space:pre-wrap;background:#f8fafc;color:#16212a">${esc(declarationMd)}</pre></section>
</main><script>
const T=${data};const R=${JSON.stringify(ROLE_FR)};
function speak(list){speechSynthesis.cancel();const vs=speechSynthesis.getVoices();
const ar=vs.find(v=>/^ar/i.test(v.lang)),fr=vs.find(v=>/^fr/i.test(v.lang));
for(const s of list){const role=R[s.role]||s.role;const text=s.name?s.name+', '+role:role;
const u=new SpeechSynthesisUtterance(text);const isAr=/[\\u0600-\\u06FF]/.test(text);u.lang=isAr?'ar-SA':'fr-FR';const v=isAr?ar:fr;if(v)u.voice=v;u.rate=1.05;speechSynthesis.speak(u);}}
document.getElementById('play-before').onclick=()=>speak(T.before);document.getElementById('play-after').onclick=()=>speak(T.after);
</script></body></html>`;
}
