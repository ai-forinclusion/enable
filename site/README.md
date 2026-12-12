# A11y Agent sales site

Static page (`index.html`) + two Netlify functions:
- `POST /api/trial {org, email}` → a 14-day **Team** key for `<org>/*`, signed in the exact format the agent verifies
  (`agent/a11y_agent/license.py`). One trial per organization (Netlify Blobs store `a11y-trials`).
- `POST /api/quote {name, email, plan, message}` → stored in Blobs store `a11y-quotes`.

## Deploy (from your laptop)
```bash
python -m a11y_agent.license keygen          # once: put PUBLIC in agent/a11y_agent/license.py, keep PRIVATE offline
cd site && npm install
netlify deploy --prod                         # first time: netlify init
netlify env:set A11Y_LICENSE_PRIVATE_KEY <PRIVATE>
```
Card payments: create a Stripe Payment Link for Team and paste it in `CFG.stripeTeamLink` in `index.html`.
Until then "Acheter Team" opens the quote form. Without the env var, `/api/trial` answers 503 and the page says so.
