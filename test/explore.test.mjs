import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

test('agentic mode: blind LLM user is stuck before, registers after (mock LLM)', async () => {
  const mock = spawn(process.execPath, ['test/mock-llm.mjs'], { env: { ...process.env, PORT: '8799' }, stdio: 'ignore' });
  await new Promise(r => setTimeout(r, 500));
  process.env.ANTHROPIC_API_KEY = 'test';
  process.env.ANTHROPIC_BASE_URL = 'http://127.0.0.1:8799';
  try {
    const { audit } = await import('../src/audit.mjs');
    const { fixSite } = await import('../src/fix.mjs');
    const task = JSON.parse(fs.readFileSync('tasks/inscription.json', 'utf8'));
    const out = fs.mkdtempSync(path.join(os.tmpdir(), 'a11y-'));
    const before = await audit({ site: 'demo-site', task, outDir: out, label: 'b' });
    assert.equal(before.exploration.success, false);
    assert.equal(before.exploration.log.at(-1).do, 'stuck');
    const site = path.join(out, 'site'); fs.cpSync('demo-site', site, { recursive: true });
    const { fixes } = await fixSite({ site, task });
    assert.ok(fixes.some(f => f.rule === 'image-alt' && f.source === 'LLM' && /[؀-ۿ]/.test(f.alt) && /Logo/.test(f.alt)));
    const after = await audit({ site, task, outDir: out, label: 'a' });
    assert.equal(after.exploration.success, true);
  } finally { mock.kill(); }
});
