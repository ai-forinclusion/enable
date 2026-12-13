// POST /api/trial {org, email} → a 14-day Team key for <org>/*. One trial per organization.
// The key is shown once: whoever types the organization's name later must not get it (it also opens its statistics).
import { issue } from "../../lib/license.mts";
import { createTrial, hasTrial } from "../../lib/db.mts";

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

  const taken = () => json(409, { error: "Cette organisation a déjà eu son essai. Clé perdue ? Écrivez-nous par le formulaire de contact." });
  try {
    if (await hasTrial(org)) return taken();
    const lic = issue(priv, org, "team", [`${org}/*`], 14);
    if (!(await createTrial(org, email, lic))) return taken();   // another request won the race
    return json(200, { key: lic.key, expires: lic.expires, repos: lic.repos });
  } catch (e) {
    console.error("trial:", e);
    return json(503, { error: "Base de données indisponible. Réessayez plus tard." });
  }
};
