# Full demo on one laptop (Windows)

Story: a client visits our site, sends a quote request, we answer with a price and a license key,
the client logs in to "Espace client", runs the agent on their site (Club Horizon), and the site gets fixed.

Three terminals. Everything runs from `Documents\enable`, after `git pull origin main`.

## Once: setup (10 min)

```bat
cd /d "%USERPROFILE%\Documents\enable"
python -m venv .venv
.venv\Scripts\pip install -e "agent[llm,graph]"
.venv\Scripts\python -m playwright install chromium
npm install
cd site && npm install && cd ..
```

Make our signing keys (keep PRIVATE secret, never commit it):
```bat
.venv\Scripts\python -m a11y_agent.license keygen
```
It prints a PRIVATE line and a PUBLIC line.

Create `site\.env` (copy `site\.env.example`) with:
```
DATABASE_URL=<Neon connection string>
A11Y_LICENSE_PRIVATE_KEY=<PRIVATE>
A11Y_LICENSE_PUBLIC_KEY=<PUBLIC>
```
Create the tables: `cd site && npm run db:migrate`

## Terminal 1: our website + backend + database

```bat
cd /d "%USERPROFILE%\Documents\enable\site"
npx netlify-cli dev --port 8888 --functions netlify/functions --internal-disable-edge-functions
```
On Windows, netlify dev may not read `site\.env` or find the functions by itself. In PowerShell, load the file
first and pass `--functions` (you should see "Loaded function quote / stats / trial"):
```powershell
Get-Content .env | ForEach-Object { if ($_ -match '^([A-Z0-9_]+)=(.*)$') { Set-Item "env:$($matches[1])" $matches[2].Trim().Trim('"', "'") } }
npx netlify-cli dev --port 8888 --functions netlify/functions --internal-disable-edge-functions
```
Open http://localhost:8888. The `/api/*` functions run locally and write to Neon.

## Step 1. The client asks for a quote

On http://localhost:8888, "Tarifs" > "Demander un devis": name, e-mail, plan Team,
message "Site du Club Horizon, 2 pages, FR + AR". The row lands in Neon, table `quotes`
(Neon console > SQL Editor: `SELECT * FROM quotes ORDER BY id DESC;`).

## Step 2. We send a price and a license key

Price: Team, from 200 TND. Issue the key (terminal 2):
```bat
cd /d "%USERPROFILE%\Documents\enable"
set A11Y_LICENSE_PRIVATE_KEY=<PRIVATE>
.venv\Scripts\python -m a11y_agent.license issue --org club-horizon --plan team --repos "club-horizon/*" --days 30
```
(The free trial was removed from the site: keys are issued by us, after the quote.)

## Step 3. The client logs in

http://localhost:8888/client.html, paste the key: "Licence team · club-horizon". No runs yet.

## Step 4. The client runs the agent on their site (terminal 3)

The client's site must be its own git repo:
```bat
xcopy /E /I "%USERPROFILE%\Documents\enable\demos\club-site" C:\demo\club-site
cd /d C:\demo\club-site
git init && git add -A && git commit -m "club site"
```
Show the site BEFORE: `cd site && python -m http.server 8000`, open http://localhost:8000 (Tab: no focus, Read aloud: no Arabic).
Then run the agent:
```bat
cd /d "%USERPROFILE%\Documents\enable"
set A11Y_LICENSE=<the key>
set A11Y_LICENSE_PUBKEY=<PUBLIC>
set GITHUB_REPOSITORY=club-horizon/site
set A11Y_STATS_URL=http://localhost:8888/api/stats
set GROQ_API_KEY=<your Groq key>
.venv\Scripts\python -m a11y_agent.orchestrator --repo C:\demo\club-site
```
About 1 to 3 minutes. The report is `reports\pr-body.md`, the verified fixes `reports\a11y-fix.patch`.

## Step 5. The website changes

```bat
cd /d C:\demo\club-site
git apply "%USERPROFILE%\Documents\enable\reports\a11y-fix.patch"
```
Refresh http://localhost:8000: Arabic is declared (Read aloud switches voice), the fields have labels,
the confirmation is announced. Then refresh "Espace client": the run appears with its numbers.

## Measured on the club site (rules only, no AI, Dec 12)
9 verified fixes: lang + dir on the Arabic page, 4 field labels, 2 announced confirmations, 2 contrast colours.
Still for a human or the AI: images without alt, icon-only buttons (names need judgement), page structure.
