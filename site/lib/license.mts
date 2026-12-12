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

// The agent's public key (agent/a11y_agent/license.py PUBLIC_KEY). A11Y_LICENSE_PUBLIC_KEY overrides it.
export const PUBLIC_KEY = "3kUKJohSoMjDd9MwH2LnJWdMt2wDYKrpBY3RO1uSFmk";

export type License = { org: string; plan: Plan; repos: string[]; expires: string; issued: string };

/** The key's payload if its signature is ours and it has not expired, else null. Same rules as license.py. */
export function verify(key: string, publicKeyB64u = PUBLIC_KEY, today = new Date()): License | null {
  const parts = (key || "").trim().split(".");
  if (parts.length !== 3 || parts[0] !== "A11Y1") return null;
  try {
    const [, body, sig] = parts;
    const ok = nacl.sign.detached.verify(new TextEncoder().encode(body), fromB64u(sig), fromB64u(publicKeyB64u));
    if (!ok) return null;
    const p = JSON.parse(Buffer.from(body, "base64url").toString("utf8")) as License;
    if (p.plan !== "team" && p.plan !== "enterprise") return null;
    if (!p.expires || p.expires < today.toISOString().slice(0, 10)) return null;
    return p;
  } catch {
    return null;
  }
}

/** True if owner/name is one of the key's repos ("org/*" covers every repo of org). Case-insensitive, like GitHub. */
export function covers(lic: License, repo: string): boolean {
  const r = repo.toLowerCase();
  return lic.repos.some((p) => {
    const q = p.toLowerCase();
    return q.endsWith("/*") ? r.startsWith(q.slice(0, -1)) && !r.slice(q.length - 1).includes("/") : q === r;
  });
}
