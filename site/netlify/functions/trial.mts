// POST /api/trial {org, email} → a 14-day Team key for <org>/*. One trial per organization.
import { issue } from "../../lib/license.mts";
import { createTrial, findTrial, type Trial } from "../../lib/db.mts";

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

  const reused = (t: Trial) => json(200, { key: t.key, expires: t.expires, repos: t.repos, reused: true });
  try {
    const prev = await findTrial(org);
    if (prev) return reused(prev);

    const lic = issue(priv, org, "team", [`${org}/*`], 14);
    if (!(await createTrial(org, email, lic))) return reused((await findTrial(org))!);   // another request won the race
    return json(200, { key: lic.key, expires: lic.expires, repos: lic.repos });
  } catch (e) {
    console.error("trial:", e);
    return json(503, { error: "Base de données indisponible. Réessayez plus tard." });
  }
};
