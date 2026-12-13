// Regard Plus licence codes (ECDSA P-256). Node 18+, no dependencies.
//
//   node tools/license.mjs keygen                 creates the key pair once and puts the public key in extension/quota.js
//   node tools/license.mjs sign 2027-01-12        prints a Plus code valid until that date (inclusive)
//   node tools/license.mjs sign +30               same, valid 30 days from today
//
// The private key stays in ~/.regard/license-private.jwk, outside the repository. Whoever has it can make
// Plus codes: never commit it, never put it in the extension. Later, the payment server signs the codes
// with the same key after each paid month.
import { webcrypto as crypto, randomUUID } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const KEY_DIR = join(homedir(), '.regard');
const PRIV = join(KEY_DIR, 'license-private.jwk');
const QUOTA = join(dirname(fileURLToPath(import.meta.url)), '..', 'extension', 'quota.js');
const ALG = { name: 'ECDSA', namedCurve: 'P-256' };
const b64u = buf => Buffer.from(buf).toString('base64url');

async function keygen() {
  if (existsSync(PRIV)) { console.error(`Une clé existe déjà : ${PRIV}. Supprimez-la vous-même pour en refaire une (les anciens codes ne marcheront plus).`); process.exit(1); }
  const kp = await crypto.subtle.generateKey(ALG, true, ['sign', 'verify']);
  const priv = await crypto.subtle.exportKey('jwk', kp.privateKey), pub = await crypto.subtle.exportKey('jwk', kp.publicKey);
  mkdirSync(KEY_DIR, { recursive: true });
  writeFileSync(PRIV, JSON.stringify(priv), { mode: 0o600 });
  const src = readFileSync(QUOTA, 'utf8').replace(/const PUBLIC_JWK = \{[^}]*\};/, `const PUBLIC_JWK = { kty: 'EC', crv: 'P-256', x: '${pub.x}', y: '${pub.y}' };`);
  writeFileSync(QUOTA, src);
  console.log(`Clé privée : ${PRIV}\nClé publique écrite dans extension/quota.js`);
}

async function sign(until) {
  if (!until) { console.error('Donnez une date (2027-01-12) ou un nombre de jours (+30).'); process.exit(1); }
  let exp = until;
  if (/^\+\d+$/.test(until)) { const d = new Date(); d.setDate(d.getDate() + Number(until.slice(1))); exp = d.toISOString().slice(0, 10); }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(exp)) { console.error('Date attendue au format AAAA-MM-JJ.'); process.exit(1); }
  const key = await crypto.subtle.importKey('jwk', JSON.parse(readFileSync(PRIV, 'utf8')), ALG, false, ['sign']);
  const head = `RGD1.${b64u(JSON.stringify({ plan: 'plus', exp, id: randomUUID().slice(0, 8) }))}`;
  const sig = await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, key, new TextEncoder().encode(head));
  console.log(`${head}.${b64u(sig)}`);
}

const [cmd, arg] = process.argv.slice(2);
if (cmd === 'keygen') await keygen();
else if (cmd === 'sign') await sign(arg);
else console.log('Usage : node tools/license.mjs keygen | sign AAAA-MM-JJ | sign +30');
