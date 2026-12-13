// Codes made by /api/regard are checked by the extension's own code (regard/extension/quota.js), with a test key pair.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { webcrypto as crypto } from "node:crypto";
import nacl from "tweetnacl";
import { issue } from "./license.mts";
import { issueRegard } from "./regard.mts";
import regard from "../netlify/functions/regard.mts";

const ed = nacl.sign.keyPair();
const edPriv = Buffer.from(ed.secretKey.slice(0, 32)).toString("base64url");
process.env.A11Y_LICENSE_PUBLIC_KEY = Buffer.from(ed.publicKey).toString("base64url");

const ec = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
const jwk = JSON.stringify(await crypto.subtle.exportKey("jwk", ec.privateKey));
const { x, y } = await crypto.subtle.exportKey("jwk", ec.publicKey);

const src = readFileSync(new URL("../../regard/extension/quota.js", import.meta.url), "utf8");
const patched = src.replace(/const PUBLIC_JWK = \{[^}]*\};/, `const PUBLIC_JWK = { kty: 'EC', crv: 'P-256', x: '${x}', y: '${y}' };`);
assert.notEqual(patched, src);
const { verifyLicense } = await import("data:text/javascript;base64," + Buffer.from(patched).toString("base64"));

const call = (key: string, method = "POST") => regard(new Request("http://x/api/regard", { method, headers: { authorization: `Bearer ${key}` } }));
const keyFor = (days: number, today?: Date) => issue(edPriv, "acme", "team", ["acme/*"], days, today);

test("a licensed organization gets a code the extension accepts, 30 days at most", async () => {
  process.env.REGARD_LICENSE_PRIVATE_JWK = jwk;
  const res = await call(keyFor(365).key);
  assert.equal(res.status, 200);
  const { code, expires } = await res.json();
  const p = await verifyLicense(code);
  assert.equal(p.plan, "plus"); assert.equal(p.org, "acme"); assert.equal(p.exp, expires);
  assert.ok(Date.parse(expires) <= Date.now() + 30 * 86_400_000);
});

test("the code never outlives the license", async () => {
  process.env.REGARD_LICENSE_PRIVATE_JWK = jwk;
  const lic = keyFor(5);
  assert.equal((await (await call(lic.key)).json()).expires, lic.expires);
});

test("the extension refuses an edited or expired code", async () => {
  const { code } = await issueRegard(jwk, "acme", "2099-01-01");
  const [head, , sig] = code.split(".");
  const body = Buffer.from(JSON.stringify({ plan: "plus", exp: "2099-01-01" })).toString("base64url");
  await assert.rejects(verifyLicense(`${head}.${body}.${sig}`));
  await assert.rejects(verifyLicense((await issueRegard(jwk, "acme", "2020-01-01")).code));
});

test("no code without a valid license; no key detail in errors", async (t) => {
  const log = t.mock.method(console, "error", () => {});
  process.env.REGARD_LICENSE_PRIVATE_JWK = jwk;
  assert.equal((await call("bad")).status, 401);
  assert.equal((await call(keyFor(1, new Date("2020-01-01")).key)).status, 401);
  assert.equal((await call(keyFor(30).key, "GET")).status, 405);
  process.env.REGARD_LICENSE_PRIVATE_JWK = "SECRET-not-json";
  const res = await call(keyFor(30).key);
  assert.equal(res.status, 503);
  assert.ok(!(await res.text()).includes("SECRET"));
  assert.ok(!JSON.stringify(log.mock.calls.map((c) => c.arguments)).includes("SECRET"));
  delete process.env.REGARD_LICENSE_PRIVATE_JWK;
  assert.equal((await call(keyFor(30).key)).status, 503);
});
