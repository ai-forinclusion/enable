// POST /api/trial {org, email} → a 14-day Team key for <org>/*. One trial per organization.
import { getStore } from "@netlify/blobs";
import { issue } from "../../lib/license.mts";

const ORG = /^[A-Za-z0-9][A-Za-z0-9-]{0,38}$/;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const json = (status: number, data: unknown) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json" } });

export default async (req: Request) => {
  if (req.method !== "POST") return json(405, { error: "POST uniquement" });
  const priv = process.env.A11Y_LICENSE_PRIVATE_KEY;
  if (!priv) return json(503, { error: "Délivrance des clés non configurée sur ce site." });
  const { org = "", email = "" } = await req.json().catch(() => ({}));
  if (!ORG.test(org)) return json(400, { error: "Nom d'organisation GitHub invalide." });
  if (!EMAIL.test(email)) return json(400, { error: "Adresse e-mail invalide." });

  const store = getStore("a11y-trials");
  const id = org.toLowerCase();
  const prev = await store.get(id, { type: "json" }) as { key: string; expires: string; repos: string[] } | null;
  if (prev) return json(200, { key: prev.key, expires: prev.expires, repos: prev.repos, reused: true });

  const lic = issue(priv, org, "team", [`${org}/*`], 14);
  await store.setJSON(id, { ...lic, email, at: new Date().toISOString() });
  return json(200, { key: lic.key, expires: lic.expires, repos: lic.repos });
};
