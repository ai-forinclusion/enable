// Client stats, logged in with the license key (Authorization: Bearer A11Y1.…).
//   POST /api/stats {run}  the Action sends one run's NUMBERS (opt-in: stats-url input). Never code, never page text.
//   GET  /api/stats        the organization's totals and its last runs, for site/public/client.html.
import { verify, covers, PUBLIC_KEY, type License } from "../../lib/license.mts";
import { addRun, recentRuns, totals } from "../../lib/db.mts";

const REPO = /^[A-Za-z0-9][A-Za-z0-9-]{0,38}\/[A-Za-z0-9._-]{1,100}$/;
const json = (status: number, data: unknown) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });

const int = (v: unknown, max = 100_000) => (Number.isInteger(v) && (v as number) >= 0 && (v as number) <= max ? (v as number) : 0);

/** Keep only known numeric fields: whatever else a client sends is dropped. */
export function clean(run: Record<string, unknown>, lic: License) {
  const repo = String(run.repo || "");
  if (!REPO.test(repo) || !covers(lic, repo)) return null;
  const pr = int(run.pr, 10_000_000);
  return {
    repo, pr: pr || null,
    issues: int(run.issues), blocking: int(run.blocking), fixed: int(run.fixed), dropped: int(run.dropped),
    needs_human: int(run.needs_human), pages: int(run.pages, 1000),
    walks_ok_before: int(run.walks_ok_before, 1000), walks_ok_after: int(run.walks_ok_after, 1000), walks: int(run.walks, 1000),
    seconds: int(run.seconds, 86_400),
  };
}

export type Run = NonNullable<ReturnType<typeof clean>>;

export default async (req: Request) => {
  const key = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  const lic = verify(key, process.env.A11Y_LICENSE_PUBLIC_KEY || PUBLIC_KEY);
  if (!lic) return json(401, { error: "Clé de licence invalide ou expirée." });
  try {
    if (req.method === "POST") {
      const body = await req.json().catch(() => null);
      const run = body && typeof body === "object" ? clean(body as Record<string, unknown>, lic) : null;
      if (!run) return json(400, { error: "Run refusé : dépôt absent ou hors licence." });
      await addRun(lic.org, run);
      return json(201, { ok: true });
    }
    if (req.method === "GET") {
      const [sums, runs] = await Promise.all([totals(lic.org), recentRuns(lic.org)]);
      return json(200, { org: lic.org, plan: lic.plan, expires: lic.expires, totals: sums, runs });
    }
  } catch (e) {
    console.error("stats:", e);
    return json(503, { error: "Base de données indisponible. Réessayez plus tard." });
  }
  return json(405, { error: "GET ou POST uniquement" });
};
