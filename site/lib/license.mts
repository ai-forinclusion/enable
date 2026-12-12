// Issues keys in the exact format the agent verifies (agent/a11y_agent/license.py):
//   A11Y1.<base64url(JSON payload)>.<base64url(Ed25519 signature of the base64url payload)>
import nacl from "tweetnacl";

const b64u = (b: Uint8Array) => Buffer.from(b).toString("base64url");
const fromB64u = (s: string) => new Uint8Array(Buffer.from(s, "base64url"));

export type Plan = "team" | "enterprise";

export function issue(privateKeyB64u: string, org: string, plan: Plan, repos: string[], days: number, today = new Date()) {
  const seed = fromB64u(privateKeyB64u);           // 32-byte seed, same as PyNaCl SigningKey bytes
  if (seed.length !== 32) throw new Error("A11Y_LICENSE_PRIVATE_KEY must be a 32-byte base64url seed");
  const kp = nacl.sign.keyPair.fromSeed(seed);
  const iso = (d: Date) => d.toISOString().slice(0, 10);
  const expires = new Date(today.getTime() + days * 86_400_000);
  const payload = { expires: iso(expires), issued: iso(today), org, plan, repos };
  const body = b64u(new TextEncoder().encode(JSON.stringify(payload)));
  const sig = nacl.sign.detached(new TextEncoder().encode(body), kp.secretKey);
  return { key: `A11Y1.${body}.${b64u(sig)}`, ...payload };
}
