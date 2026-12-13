// Regard Plus codes, in the exact format the extension verifies (regard/extension/quota.js):
//   RGD1.<base64url(JSON payload)>.<base64url(ECDSA P-256 signature of "RGD1.<payload>")>
import { webcrypto as crypto, randomUUID } from "node:crypto";

const ALG = { name: "ECDSA", namedCurve: "P-256" };
const b64u = (b: string | ArrayBuffer) => Buffer.from(b as string).toString("base64url");

export const MAX_DAYS = 30;   // a code cannot be revoked: keep it short, the client makes a new one each month

/** A Plus code for an organization's people. Never valid longer than the organization's own license. */
export async function issueRegard(privateJwk: string, org: string, licenseExpires: string, today = new Date()) {
  const key = await crypto.subtle.importKey("jwk", JSON.parse(privateJwk), ALG, false, ["sign"]);
  const month = new Date(today.getTime() + MAX_DAYS * 86_400_000).toISOString().slice(0, 10);
  const exp = month < licenseExpires ? month : licenseExpires;
  const head = `RGD1.${b64u(JSON.stringify({ plan: "plus", exp, id: randomUUID().slice(0, 8), org }))}`;
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, new TextEncoder().encode(head));
  return { code: `${head}.${b64u(sig)}`, expires: exp };
}
