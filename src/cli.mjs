#!/usr/bin/env node
// A11y Agent pipeline: audit (task agent) → fix → verify (independent agent) → evidence.
// Usage: node src/cli.mjs --site demo-site --task tasks/inscription.json [--out report] [--apply]
import fs from 'node:fs';
import path from 'node:path';
import { audit } from './audit.mjs';
import { fixSite } from './fix.mjs';
import { verify } from './verify.mjs';
import { markdown, html } from './report.mjs';
import { declaration } from './rgaa.mjs';
import { llmModel } from './llm.mjs';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const site = opt('site', 'demo-site');
const taskFile = opt('task', 'tasks/inscription.json');
const out = opt('out', 'report');
const apply = args.includes('--apply');
const imgBase = opt('img-base', '');

const task = JSON.parse(fs.readFileSync(taskFile, 'utf8'));
fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });
const log = (...m) => console.log('[a11y-agent]', ...m);

log(`1/4 Agent de tâche : « ${task.title} » au clavier seul sur ${site}`);
const before = await audit({ site, task, outDir: out, label: 'before' });
log(`    ${before.task.success ? 'RÉUSSIE' : 'BLOQUÉE'} ${before.task.stepsPassed}/${before.task.steps.length} étapes, ${before.axe.length} règles axe en échec`);

log('2/4 Correcteur : corrections sûres sur une copie du code source');
const work = path.join('.a11y-tmp', 'fixed');
fs.rmSync('.a11y-tmp', { recursive: true, force: true });
fs.cpSync(site, work, { recursive: true });
const { fixes, review } = await fixSite({ site: work, task, hints: { dynamicId: before.task.dynamicId } });
fs.writeFileSync(path.join(out, 'fixes.json'), JSON.stringify({ fixes, review }, null, 2));
log(`    ${fixes.length} corrections (${fixes.filter(f => f.kind === 'safe').length} sûres), ${review.length} points pour un humain`);

log('3/4 Vérificateur indépendant : rejoue la tâche, compare les règles et le rendu');
const verdict = await verify({ originalSite: site, fixedSite: work, task, before, fixes, outDir: out });
log(`    ${verdict.verdict}`); for (const c of verdict.checks) log(`    ${c.ok ? '✓' : '✗'} ${c.msg}`);

log('4/4 Preuves : rapport, commentaire de PR, brouillon de déclaration RGAA');
const date = new Date().toISOString().slice(0, 10);
const declarationMd = declaration({ site, task, before, after: verdict.after, date, llm: llmModel() });
fs.writeFileSync(path.join(out, 'declaration-rgaa.md'), declarationMd);
const images = imgBase ? { before: imgBase + 'before-task.png', after: imgBase + 'after-task.png' } : {};
const links = imgBase ? { declaration: imgBase.replace('?raw=true', '') + 'declaration-rgaa.md' } : {};
fs.writeFileSync(path.join(out, 'comment.md'), markdown({ task, before, verdict, fixes, review, images, llm: llmModel(), links }));
fs.writeFileSync(path.join(out, 'index.html'), html({ task, before, verdict, fixes, review, declarationMd }));
for (const f of ['before.json']) fs.writeFileSync(path.join(out, f), JSON.stringify(before, null, 2));
fs.writeFileSync(path.join(out, 'after.json'), JSON.stringify(verdict.after, null, 2));

const changed = fs.readdirSync(work).filter(f => f.endsWith('.html') &&
  fs.readFileSync(path.join(work, f), 'utf8') !== fs.readFileSync(path.join(site, f), 'utf8'));
if (apply && verdict.ok) for (const f of changed) fs.copyFileSync(path.join(work, f), path.join(site, f));
const summary = { taskBefore: before.task.success, taskAfter: verdict.after.task.success,
  stepsBefore: `${before.task.stepsPassed}/${before.task.steps.length}`, stepsAfter: `${verdict.after.task.stepsPassed}/${verdict.after.task.steps.length}`,
  fixes: fixes.length, verified: verdict.ok, verdict: verdict.verdict, changedFiles: changed.map(f => path.join(site, f)), applied: apply && verdict.ok };
fs.writeFileSync(path.join(out, 'summary.json'), JSON.stringify(summary, null, 2));
log(`Rapport : ${path.join(out, 'index.html')}${summary.applied ? ` · corrections appliquées à ${changed.join(', ')}` : ''}`);
