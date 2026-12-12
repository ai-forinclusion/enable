import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { audit } from '../src/audit.mjs';
import { fixSite } from '../src/fix.mjs';
import { verify } from '../src/verify.mjs';
import { status } from '../src/rgaa.mjs';

const task = JSON.parse(fs.readFileSync('tasks/inscription.json', 'utf8'));
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'a11y-'));
const copySite = () => { const d = path.join(tmp(), 'site'); fs.cpSync('demo-site', d, { recursive: true }); return d; };

test('task agent is blocked on the original site and explains why', async () => {
  const r = await audit({ site: 'demo-site', task, outDir: tmp(), label: 'b' });
  assert.equal(r.task.success, false);
  assert.equal(r.task.stepsPassed, 0);
  assert.match(r.task.steps.at(-1).why, /div/);
  assert.ok(r.transcript.every(s => !s.name), 'every focus stop is nameless');
  assert.ok(r.rtl.issues.some(i => i.id === 'lang-missing'));
});

test('fixer makes minimal edits, is idempotent, and the task then succeeds', async () => {
  const site = copySite();
  const original = fs.readFileSync(path.join(site, 'index.html'), 'utf8');
  const { fixes } = await fixSite({ site, task });
  const fixed = fs.readFileSync(path.join(site, 'index.html'), 'utf8');
  assert.ok(fixes.length >= 8);
  assert.equal(fixed.split('\n').length, original.split('\n').length, 'no reformatting: same line count');
  assert.match(fixed, /<html lang="ar" dir="rtl">/);
  assert.match(fixed, /<button type="button" class="btn"/);
  const again = await fixSite({ site, task });
  assert.equal(again.fixes.length, 0, 'second run finds nothing left to fix');
  const r = await audit({ site, task, outDir: tmp(), label: 'a' });
  assert.equal(r.task.success, true);
  assert.equal(status(r).find(c => c.id === '11.1').ok, true);
});

test('verifier rejects a "fix" that changes what sighted users see', async () => {
  const site = copySite();
  const before = await audit({ site: 'demo-site', task, outDir: tmp(), label: 'b' });
  await fixSite({ site, task });
  fs.appendFileSync(path.join(site, 'style.css'), '\n.card { background: #fde68a; }\n');
  const v = await verify({ originalSite: 'demo-site', fixedSite: site, task, before, fixes: [], outDir: tmp() });
  assert.equal(v.ok, false);
  assert.equal(v.checks.find(c => c.id === 'visual').ok, false);
  assert.equal(v.checks.find(c => c.id === 'task').ok, true);
});

test('verifier rejects an unfixed site (task still blocked)', async () => {
  const before = await audit({ site: 'demo-site', task, outDir: tmp(), label: 'b' });
  const v = await verify({ originalSite: 'demo-site', fixedSite: 'demo-site', task, before, fixes: [], outDir: tmp() });
  assert.equal(v.ok, false);
  assert.equal(v.checks.find(c => c.id === 'task').ok, false);
});
