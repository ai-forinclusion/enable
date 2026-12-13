// POST /api/regard, license key as Bearer token → a Regard Plus code the organization gives to its people.
// They get the code, never the license key: the key also opens the organization's statistics.
import { verify, PUBLIC_KEY } from "../../lib/license.mts";
import { issueRegard } from "../../lib/regard.mts";

const json = (status: number, data: unknown) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

export default async (req: Request) => {
  if (req.method !== "POST") return json(405, { error: "POST uniquement" });
  const key = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  const lic = verify(key, process.env.A11Y_LICENSE_PUBLIC_KEY || PUBLIC_KEY);
  if (!lic) return json(401, { error: "Clé de licence invalide ou expirée." });
  const priv = process.env.REGARD_LICENSE_PRIVATE_JWK;
  if (!priv) return json(503, { error: "Les codes Regard Plus ne sont pas encore configurés sur ce site." });
  try {
    return json(200, await issueRegard(priv, lic.org, lic.expires));
  } catch (e) {
    console.error("regard:", e instanceof Error ? e.name : "error");   // never log the message: it may quote the key
    return json(503, { error: "Impossible de créer un code pour l'instant. Réessayez plus tard." });
  }
};
