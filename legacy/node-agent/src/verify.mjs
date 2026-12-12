// The verifier: a separate agent that does NOT trust the fixer.
// It only gets the original site, the fixed site and the list of claimed fixes, then checks:
//   1. the real task now succeeds with keyboard + screen reader semantics,
//   2. no accessibility rule got worse (no regression),
//   3. the page looks the same for sighted users (pixel diff),
//   4. AI-written alt texts are plausible, and flags them for a human anyway.
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';
import { audit } from './audit.mjs';
import { serve, launch } from './browser.mjs';

const MAX_VISUAL_CHANGE = 0.005; // 0.5% of pixels

async function shoot(site, page, file) {
  const srv = await serve(site);
  const browser = await launch();
  try {
    const p = await browser.newPage({ viewport: { width: 1100, height: 900 } });
    await p.goto(srv.url + page);
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: file, fullPage: true });
  } finally { await browser.close(); await srv.close(); }
}

function visualDiff(a, b, out) {
  const A = PNG.sync.read(fs.readFileSync(a)), B = PNG.sync.read(fs.readFileSync(b));
  if (A.width !== B.width || A.height !== B.height) return { ratio: 1, note: `taille différente ${A.width}x${A.height} → ${B.width}x${B.height}` };
  const diff = new PNG({ width: A.width, height: A.height });
  const n = pixelmatch(A.data, B.data, diff.data, A.width, A.height, { threshold: 0.1 });
  fs.writeFileSync(out, PNG.sync.write(diff));
  return { ratio: n / (A.width * A.height), pixels: n };
}

const BAD_ALT = /^(image|img|photo|picture|صورة|logo)\b|\.(png|jpe?g|svg|gif|webp)\b/i;

export async function verify({ originalSite, fixedSite, task, before, fixes, outDir }) {
  const checks = [];
  const after = await audit({ site: fixedSite, task, outDir, label: 'after' });

  checks.push({ id: 'task', ok: after.task.success,
    msg: after.task.success
      ? `Tâche « ${task.title} » réussie au clavier seul (${after.task.stepsPassed}/${after.task.steps.length} étapes, confirmation annoncée).`
      : `Tâche toujours bloquée : ${[...after.task.steps.filter(s => !s.ok).map(s => s.why), after.task.expect.why].filter(Boolean).join(' ')}` });

  const count = list => Object.fromEntries(list.map(v => [v.id, v.nodes.length]));
  const b = count(before.axe), a = count(after.axe);
  const worse = Object.keys(a).filter(k => a[k] > (b[k] || 0));
  checks.push({ id: 'no-regression', ok: worse.length === 0,
    msg: worse.length ? `Régression axe : ${worse.map(k => `${k} ${b[k] || 0}→${a[k]}`).join(', ')}` :
      `Aucune régression : ${Object.values(b).reduce((x, y) => x + y, 0)} → ${Object.values(a).reduce((x, y) => x + y, 0)} éléments en erreur axe.` });

  const pa = path.join(outDir, 'verify-original.png'), pb = path.join(outDir, 'verify-fixed.png');
  await shoot(originalSite, task.page, pa);
  await shoot(fixedSite, task.page, pb);
  const vd = visualDiff(pa, pb, path.join(outDir, 'verify-diff.png'));
  checks.push({ id: 'visual', ok: vd.ratio <= MAX_VISUAL_CHANGE,
    msg: vd.note || `Rendu visuel inchangé pour les voyants : ${(vd.ratio * 100).toFixed(2)} % de pixels modifiés (seuil ${MAX_VISUAL_CHANGE * 100} %).` });

  const review = [];
  for (const f of fixes.filter(f => f.rule === 'image-alt')) {
    if (f.alt === '') { review.push(`${f.img} : marquée décorative, à confirmer.`); continue; }
    const bad = BAD_ALT.test(f.alt) || f.alt.length < 5 || f.alt.length > 250;
    review.push(`${f.img} : « ${f.alt} » ${bad ? '— texte faible, à réécrire' : '— plausible'} (source ${f.source}, relecture humaine requise).`);
  }
  for (const f of fixes.filter(f => f.kind === 'review' && f.rule !== 'image-alt')) review.push(f.what);

  const ok = checks.every(c => c.ok);
  return { verdict: ok ? (review.length ? 'ACCEPTÉ — relecture humaine des textes IA' : 'ACCEPTÉ') : 'REJETÉ',
    ok, checks, review, after, visual: vd };
}

// CLI: node src/verify.mjs <originalSite> <fixedSite> <task.json> <reportDir>
if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [originalSite, fixedSite, taskFile, outDir = 'report'] = process.argv.slice(2);
  const task = JSON.parse(fs.readFileSync(taskFile, 'utf8'));
  const before = JSON.parse(fs.readFileSync(path.join(outDir, 'before.json'), 'utf8'));
  const fx = fs.existsSync(path.join(outDir, 'fixes.json')) ? JSON.parse(fs.readFileSync(path.join(outDir, 'fixes.json'), 'utf8')).fixes : [];
  const r = await verify({ originalSite, fixedSite, task, before, fixes: fx, outDir });
  console.log(r.verdict); for (const c of r.checks) console.log(c.ok ? '✓' : '✗', c.msg); for (const x of r.review) console.log('?', x);
  process.exit(r.ok ? 0 : 1);
}
