import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import dataSrc from './index.js';

const require = createRequire(import.meta.url + '/../../demo-app/');
const babel = await import(pathToFileURL(require.resolve('@babel/core')).href);

const run = (code) => babel.transformSync(code, {
  filename: '/repo/demo-app/src/pages/X.tsx', babelrc: false, configFile: false,
  parserOpts: { plugins: ['jsx', 'typescript'] }, plugins: [[dataSrc, { root: '/repo/demo-app' }]],
}).code;

test('adds file:line to host elements only', () => {
  const out = run('const a = (x: number) => (\n  <div>\n    <Modal><input /></Modal>\n  </div>\n);');
  assert.match(out, /<div data-src="src\/pages\/X\.tsx:2">/);
  assert.match(out, /<input data-src="src\/pages\/X\.tsx:3" \/>/);
  assert.match(out, /<Modal>/);
  assert.match(out, /x: number/, 'TypeScript is preserved for the next compiler');
});

test('is idempotent', () => {
  assert.equal(run(run('const a = <p>hi</p>;')).match(/data-src/g).length, 1);
});
