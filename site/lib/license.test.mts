// cd site && node --test --experimental-strip-types lib/license.test.mts
import { test } from "node:test";
import assert from "node:assert/strict";
import nacl from "tweetnacl";
import { issue, verify, covers } from "./license.mts";
import { clean, totals } from "../netlify/functions/stats.mts";

const kp = nacl.sign.keyPair();
const priv = Buffer.from(kp.secretKey.slice(0, 32)).toString("base64url");
const pub = Buffer.from(kp.publicKey).toString("base64url");

test("a key we issued verifies; a forged, foreign or expired one does not", () => {
  const { key } = issue(priv, "acme", "team", ["acme/*"], 30);
  assert.equal(verify(key, pub)?.org, "acme");
  const [p, body, sig] = key.split(".");
  const other = Buffer.from(JSON.stringify({ org: "evil", plan: "team", repos: ["*/*"], expires: "2099-01-01" })).toString("base64url");
  assert.equal(verify(`${p}.${other}.${sig}`, pub), null);
  assert.equal(verify(key, Buffer.from(nacl.sign.keyPair().publicKey).toString("base64url")), null);
  assert.equal(verify(issue(priv, "acme", "team", ["acme/*"], 1, new Date("2020-01-01")).key, pub), null);
  assert.equal(verify("not a key", pub), null);
  assert.ok(body);
});

test("org/* covers the org's repos only", () => {
  const lic = verify(issue(priv, "acme", "team", ["acme/*", "other/one"], 30).key, pub)!;
  assert.ok(covers(lic, "acme/app") && covers(lic, "ACME/App") && covers(lic, "other/one"));
  assert.ok(!covers(lic, "acme-evil/app") && !covers(lic, "other/two") && !covers(lic, "acme/a/b"));
});

test("stats keep numbers only, for repos the key covers", () => {
  const lic = verify(issue(priv, "acme", "team", ["acme/*"], 30).key, pub)!;
  const run = clean({ repo: "acme/app", issues: 5, fixed: 3, seconds: 60, diff: "SECRET", issues_text: "x", pr: 7 }, lic)!;
  assert.equal(JSON.stringify(run).includes("SECRET"), false);
  assert.equal(run.issues, 5); assert.equal(run.pr, 7);
  assert.equal(clean({ repo: "evil/app", issues: 1 }, lic), null);
  assert.equal(clean({ repo: "acme/app", issues: -4 }, lic)!.issues, 0);
  const t = totals([run, { ...run, repo: "acme/b", seconds: 10 }]);
  assert.deepEqual([t.runs, t.repos, t.fixed, t.median_seconds], [2, 2, 6, 10]);
});
