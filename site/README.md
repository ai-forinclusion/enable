# A11y Agent sales site

Static pages (`public/`, the only folder served) + four Netlify functions, backed by Neon PostgreSQL (`db/schema.sql`, all SQL in `lib/db.mts`):
- `POST /api/trial {org, email}` → a 14-day **Team** key for `<org>/*`, signed in the exact format the agent verifies
  (`agent/a11y_agent/license.py`). One trial per organization (table `trials`): a second request gets 409, never the existing key.
- `POST /api/quote {name, email, plan, message}` → stored in table `quotes`.
- `POST /api/stats` (one run's numbers) and `GET /api/stats` (totals + last 50 runs), license key as Bearer token → table `runs`.
- `POST /api/regard`, license key as Bearer token → a Regard Plus code for the organization's people, valid 30 days at most
  and never longer than the license. Nothing is stored. A code can be shared and cannot be revoked: no per-seat limit yet.

## Database
```bash
cp .env.example .env     # paste the Neon connection string in DATABASE_URL
npm install
npm run db:migrate       # creates the tables, safe to run again
npm test                 # runs the real SQL on an in-memory Postgres (PGlite), no Neon account needed
```

## Deploy (from your laptop)
```bash
python -m a11y_agent.license keygen          # once: put PUBLIC in agent/a11y_agent/license.py, keep PRIVATE offline
cd site && npm install
netlify deploy --prod                         # first time: netlify init
netlify env:set A11Y_LICENSE_PRIVATE_KEY <PRIVATE>
netlify env:set DATABASE_URL <NEON CONNECTION STRING>
netlify env:set REGARD_LICENSE_PRIVATE_JWK <content of ~/.regard/license-private.jwk>
npm run regard:zip                            # before each deploy: builds regard-extension.zip from the last commit
```
Card payments: create a Stripe Payment Link for Team and paste it in `CFG.stripeTeamLink` in `public/index.html`.
Until then "Acheter Team" opens the quote form. Without the env var, `/api/trial` answers 503 and the page says so.
