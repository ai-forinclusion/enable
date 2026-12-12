-- Neon PostgreSQL schema. Apply with `npm run db:migrate` (safe to run again: every statement is IF NOT EXISTS).
-- migrate.mts splits on semicolons: keep them out of comments and strings.

-- One trial per organization. org_id = lower(GitHub org).
CREATE TABLE IF NOT EXISTS trials (
  org_id      text PRIMARY KEY,
  email       text NOT NULL,
  license_key text NOT NULL,
  repos       text[] NOT NULL,
  expires     date NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS quotes (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name       text NOT NULL,
  email      text NOT NULL,
  plan       text NOT NULL DEFAULT '',
  message    text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now()
);

-- One row per Action run. Numbers only: never code, never page text.
-- No foreign key to trials: paid organizations have a key without ever taking a trial.
CREATE TABLE IF NOT EXISTS runs (
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  org_id          text NOT NULL,
  repo            text NOT NULL,
  pr              integer,
  issues          integer NOT NULL CHECK (issues >= 0),
  blocking        integer NOT NULL CHECK (blocking >= 0),
  fixed           integer NOT NULL CHECK (fixed >= 0),
  dropped         integer NOT NULL CHECK (dropped >= 0),
  needs_human     integer NOT NULL CHECK (needs_human >= 0),
  pages           integer NOT NULL CHECK (pages >= 0),
  walks           integer NOT NULL CHECK (walks >= 0),
  walks_ok_before integer NOT NULL CHECK (walks_ok_before >= 0),
  walks_ok_after  integer NOT NULL CHECK (walks_ok_after >= 0),
  seconds         integer NOT NULL CHECK (seconds >= 0),
  created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS runs_org_recent ON runs (org_id, id DESC);
