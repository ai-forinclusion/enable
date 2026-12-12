// POST /api/quote {name, email, plan, message} → stored for the team (Netlify Blobs "a11y-quotes").
import { getStore } from "@netlify/blobs";

const json = (status: number, data: unknown) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json" } });
const clip = (v: unknown, n: number) => String(v ?? "").slice(0, n);

export default async (req: Request) => {
  if (req.method !== "POST") return json(405, { error: "POST uniquement" });
  const b = await req.json().catch(() => ({})) as Record<string, unknown>;
  const q = { name: clip(b.name, 120), email: clip(b.email, 160), plan: clip(b.plan, 40), message: clip(b.message, 2000) };
  if (!q.name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(q.email)) return json(400, { error: "Nom et e-mail requis." });
  const at = new Date().toISOString();
  await getStore("a11y-quotes").setJSON(`${at}-${q.email}`, { ...q, at });
  return json(200, { ok: true });
};
