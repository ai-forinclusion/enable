// npm run db:migrate: applies schema.sql to the database in DATABASE_URL (site/.env or the environment).
import { readFileSync } from "node:fs";
import { neon } from "@neondatabase/serverless";

const url = process.env.DATABASE_URL;
if (!url) {
  console.error("DATABASE_URL is not set: copy .env.example to .env and paste your Neon connection string.");
  process.exit(1);
}
const sql = neon(url);
const schema = readFileSync(new URL("./schema.sql", import.meta.url), "utf8").replace(/^\s*--.*$/gm, "");
const statements = schema.split(";").map((s) => s.trim()).filter(Boolean);
await sql.transaction(statements.map((s) => sql.query(s)));
const tables = await sql.query("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY 1");
console.log(`Schema applied. Tables: ${tables.map((t) => t.table_name).join(", ")}`);
