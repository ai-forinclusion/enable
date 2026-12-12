// Client stats, logged in with the license key (Authorization: Bearer A11Y1.…).
//   POST /api/stats {run}  the Action sends one run's NUMBERS (opt-in: stats-url input). Never code, never page text.
//   GET  /api/stats        the organization's totals and its last runs, for site/client.html.
import { getStore } from "@netlify/blobs";
import { verify, covers, PUBLIC_KEY, type License } from "../../lib/license.mts";

const MAX_RUNS = 200;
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
    at: new Date().toISOString(), repo, pr: pr || null,
    issues: int(run.issues), blocking: int(run.blocking), fixed: int(run.fixed), dropped: int(run.dropped),
    needs_human: int(run.needs_human), pages: int(run.pages, 1000),
    walks_ok_before: int(run.walks_ok_before, 1000), walks_ok_after: int(run.walks_ok_after, 1000), walks: int(run.walks, 1000),
    seconds: int(run.seconds, 86_400),
  };
}

type Run = NonNullable<ReturnType<typeof clean>>;

export function totals(runs: Run[]) {
  const sum = (k: keyof Run) => runs.reduce((a, r) => a + (Number(r[k]) || 0), 0);
  return {
    runs: runs.length, repos: new Set(runs.map((r) => r.repo)).size,
    issues: sum("issues"), fixed: sum("fixed"), dropped: sum("dropped"), needs_human: sum("needs_human"),
    median_seconds: runs.length ? [...runs].map((r) => r.seconds).sort((a, b) => a - b)[Math.floor((runs.length - 1) / 2)] : null,
  };
}

export default async (req: Request) => {
  const key = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  const lic = verify(key, process.env.A11Y_LICENSE_PUBLIC_KEY || PUBLIC_KEY);
  if (!lic) return json(401, { error: "Clé de licence invalide ou expirée." });
  const store = getStore("a11y-stats");
  const id = lic.org.toLowerCase();
  const runs = ((await store.get(id, { type: "json" })) as Run[] | null) || [];

  if (req.method === "POST") {
    const body = await req.json().catch(() => null);
    const run = body && typeof body === "object" ? clean(body as Record<string, unknown>, lic) : null;
    if (!run) return json(400, { error: "Run refusé : dépôt absent ou hors licence." });
    await store.setJSON(id, [...runs, run].slice(-MAX_RUNS));
    return json(201, { ok: true });
  }
  if (req.method === "GET") {
    return json(200, { org: lic.org, plan: lic.plan, expires: lic.expires, totals: totals(runs), runs: runs.slice(-50).reverse() });
  }
  return json(405, { error: "GET ou POST uniquement" });
};
