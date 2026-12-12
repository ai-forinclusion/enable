// All SQL of the site. Neon over HTTP: no connection to keep open between function calls.
// Every value goes through a $n parameter, never into the SQL text.
import { neon } from "@neondatabase/serverless";
import type { Run } from "../netlify/functions/stats.mts";

export type Query = (text: string, params?: unknown[]) => Promise<Record<string, any>[]>;

let query: Query | null = null;

/** Tests plug in an in-memory Postgres here. */
export function setQuery(q: Query | null) { query = q; }

function db(): Query {
  if (!query) {
    const url = process.env.DATABASE_URL;
    if (!url) throw new Error("DATABASE_URL is not set");
    const sql = neon(url);
    query = (text, params = []) => sql.query(text, params);
  }
  return query;
}

export type Trial = { key: string; expires: string; repos: string[] };

export async function findTrial(org: string): Promise<Trial | null> {
  const rows = await db()(
    "SELECT license_key AS key, expires::text AS expires, repos FROM trials WHERE org_id = $1", [org.toLowerCase()]);
  return (rows[0] as Trial) ?? null;
}

/** False if the organization already had a trial, even when two requests arrive together. */
export async function createTrial(org: string, email: string, t: Trial): Promise<boolean> {
  const rows = await db()(
    `INSERT INTO trials (org_id, email, license_key, repos, expires) VALUES ($1, $2, $3, $4, $5)
     ON CONFLICT (org_id) DO NOTHING RETURNING org_id`,
    [org.toLowerCase(), email, t.key, t.repos, t.expires]);
  return rows.length === 1;
}

export async function addQuote(q: { name: string; email: string; plan: string; message: string }) {
  await db()("INSERT INTO quotes (name, email, plan, message) VALUES ($1, $2, $3, $4)", [q.name, q.email, q.plan, q.message]);
}

const RUN_COLS = ["repo", "pr", "issues", "blocking", "fixed", "dropped", "needs_human", "pages",
  "walks", "walks_ok_before", "walks_ok_after", "seconds"] as const;

export async function addRun(org: string, run: Run) {
  await db()(
    `INSERT INTO runs (org_id, ${RUN_COLS.join(", ")}) VALUES ($1, ${RUN_COLS.map((_, i) => `$${i + 2}`).join(", ")})`,
    [org.toLowerCase(), ...RUN_COLS.map((c) => run[c])]);
}

export async function recentRuns(org: string, limit = 50) {
  return db()(
    `SELECT created_at AS at, ${RUN_COLS.join(", ")} FROM runs WHERE org_id = $1 ORDER BY id DESC LIMIT $2`,
    [org.toLowerCase(), limit]);
}

/** Over every run of the organization, not only the ones listed. float8: the driver returns bigint as text. */
export async function totals(org: string) {
  const [row] = await db()(
    `SELECT count(*)::float8 AS runs, count(DISTINCT lower(repo))::float8 AS repos,
            coalesce(sum(issues), 0)::float8 AS issues, coalesce(sum(fixed), 0)::float8 AS fixed,
            coalesce(sum(dropped), 0)::float8 AS dropped, coalesce(sum(needs_human), 0)::float8 AS needs_human,
            percentile_disc(0.5) WITHIN GROUP (ORDER BY seconds) AS median_seconds
     FROM runs WHERE org_id = $1`, [org.toLowerCase()]);
  return row;
}
