// The three API functions end to end, on a real in-memory Postgres (PGlite) with db/schema.sql. No Neon account needed.
import { test, before, beforeEach, after } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import nacl from "tweetnacl";
import { PGlite } from "@electric-sql/pglite";
import { setQuery } from "./db.mts";
import { issue, verify } from "./license.mts";
import trial from "../netlify/functions/trial.mts";
import quote from "../netlify/functions/quote.mts";
import stats from "../netlify/functions/stats.mts";

const kp = nacl.sign.keyPair();
const priv = Buffer.from(kp.secretKey.slice(0, 32)).toString("base64url");
const pub = Buffer.from(kp.publicKey).toString("base64url");
process.env.A11Y_LICENSE_PRIVATE_KEY = priv;
process.env.A11Y_LICENSE_PUBLIC_KEY = pub;

const pg = new PGlite();
const useDb = () => setQuery(async (text, params) => (await pg.query(text, params)).rows as Record<string, any>[]);
const post = (body: unknown, key = "") => new Request("http://x/api", {
  method: "POST", body: JSON.stringify(body), headers: { authorization: `Bearer ${key}` } });
const get = (key: string) => new Request("http://x/api", { headers: { authorization: `Bearer ${key}` } });
const keyFor = (org: string) => issue(priv, org, "team", [`${org}/*`], 30).key;

before(async () => {
  const schema = readFileSync(new URL("../db/schema.sql", import.meta.url), "utf8");
  await pg.exec(schema);
  await pg.exec(schema);   // applying it twice must be harmless
});
beforeEach(async () => { useDb(); await pg.exec("TRUNCATE trials, quotes, runs"); });
after(() => pg.close());

test("trial: one per organization, whatever the case; the key is never given again", async () => {
  const a = await (await trial(post({ org: "Acme", email: "a@b.tn" }))).json();
  assert.equal(verify(a.key, pub)?.org, "Acme");
  const res = await trial(post({ org: "ACME", email: "c@d.tn" }));
  assert.equal(res.status, 409);
  assert.ok(!(await res.text()).includes(a.key));
});

test("trial: of simultaneous requests, only one gets a key", async () => {
  const all = await Promise.all([1, 2, 3, 4].map((i) => trial(post({ org: i % 2 ? "acme" : "Acme", email: "a@b.tn" }))));
  assert.deepEqual(all.map((r) => r.status).sort(), [200, 409, 409, 409]);
});

test("quote: stored as text, SQL in a field is not executed", async () => {
  const name = "x'); DROP TABLE quotes; --";
  assert.equal((await quote(post({ name, email: "a@b.tn", plan: "enterprise", message: "Bonjour" }))).status, 200);
  assert.equal((await quote(post({ name: "", email: "a@b.tn" }))).status, 400);
  const { rows } = await pg.query<Record<string, unknown>>("SELECT name, plan FROM quotes");
  assert.deepEqual(rows, [{ name, plan: "enterprise" }]);
});

test("stats: totals and runs, isolated per organization", async () => {
  const key = keyFor("acme");
  const empty = await (await stats(get(key))).json();
  assert.equal(empty.totals.runs, 0); assert.equal(empty.totals.median_seconds, null); assert.deepEqual(empty.runs, []);

  await Promise.all([   // sent together: none may be lost
    stats(post({ repo: "acme/a", pr: 7, issues: 5, fixed: 3, seconds: 60 }, key)),
    stats(post({ repo: "acme/b", issues: 2, fixed: 1, seconds: 10 }, key)),
    stats(post({ repo: "other/z", issues: 99, seconds: 1 }, keyFor("other"))),
  ]);
  const d = await (await stats(get(key))).json();
  assert.deepEqual(d.totals, { runs: 2, repos: 2, issues: 7, fixed: 4, dropped: 0, needs_human: 0, median_seconds: 10 });
  assert.deepEqual(d.runs.map((r: { repo: string }) => r.repo).sort(), ["acme/a", "acme/b"]);
  assert.ok(!Number.isNaN(Date.parse(d.runs[0].at)));

  assert.equal((await stats(post({ repo: "other/z" }, key))).status, 400);
  assert.equal((await stats(get("bad"))).status, 401);
});

test("database down or not configured: 503, no internal detail", async (t) => {
  t.mock.method(console, "error", () => {});
  setQuery(async () => { throw new Error("secret-host refused"); });
  for (const res of [await trial(post({ org: "acme", email: "a@b.tn" })), await quote(post({ name: "n", email: "a@b.tn" })), await stats(get(keyFor("acme")))]) {
    assert.equal(res.status, 503);
    assert.ok(!(await res.text()).includes("secret-host"));
  }
  setQuery(null);
  delete process.env.DATABASE_URL;
  assert.equal((await stats(get(keyFor("acme")))).status, 503);
});
