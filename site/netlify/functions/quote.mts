// POST /api/quote {name, email, plan, message} → stored for the team (Postgres table "quotes").
import { addQuote } from "../../lib/db.mts";

const json = (status: number, data: unknown) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json" } });
const clip = (v: unknown, n: number) => String(v ?? "").slice(0, n);

export default async (req: Request) => {
  if (req.method !== "POST") return json(405, { error: "POST uniquement" });
  const b = await req.json().catch(() => ({})) as Record<string, unknown>;
  const q = { name: clip(b.name, 120), email: clip(b.email, 160), plan: clip(b.plan, 40), message: clip(b.message, 2000) };
  if (!q.name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(q.email)) return json(400, { error: "Nom et e-mail requis." });
  try {
    await addQuote(q);
    return json(200, { ok: true });
  } catch (e) {
    console.error("quote:", e);
    return json(503, { error: "Base de données indisponible. Réessayez plus tard." });
  }
};
