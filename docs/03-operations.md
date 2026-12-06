# AI Site Scan: operations

## Deploy

- Push to `main` on GitHub. Vercel builds and deploys to production automatically (about 30 to 70 seconds).
- Production URL: https://getaisitescan.com (the old https://ai-site-scan.vercel.app still works)
- Deployment protection is off, so the site is public.
- Do **not** use "Add New > Import" in Vercel for this repo. It creates a second project. Git is already connected in Project > Settings > Git.

## Configuration (`vercel.json`)

| Setting | Value | Why |
|---|---|---|
| `framework` | `null` (Other) | Stops Vercel from picking the Python framework preset, which fails with `PYTHON_ENTRYPOINT_NOT_FOUND` |
| `api/scan.py` | 60 s, 1024 MB | Full audit plus 14 bot probes, all in parallel. The scan itself stops at 50 s |
| `api/agent.py` | 40 s, 1024 MB | About 25 small requests and 5 DNS lookups. The check stops at 28 s |
| `api/webmcp.js` | 40 s, 2048 MB, includes `node_modules/@sparticuz/chromium/bin/**` | Chrome plus the page's own scripts. It waits up to 20 s for the page to settle |
| `api/shot.js` | 45 s, 2048 MB, includes `node_modules/@sparticuz/chromium/bin/**` | Chrome needs memory and its binary files |

Environment variables (optional):
- `RATE_MAX`: scans per IP per 10 minutes (default 10).
- `AGENT_RATE_MAX`: agent readiness checks per IP per 10 minutes (default 20).

Settings. Each feature stays off until its settings exist. Add them in Vercel > Project > Settings > Environment Variables, then redeploy. The secrets are set for Production only, so previews show the whole report with no gate.

| Variable | Used by | Value |
|---|---|---|
| `SITE_URL` | all | `https://getaisitescan.com` |
| `SUPPORT_EMAIL` | config, email | `support@getaisitescan.com` |
| `SUPABASE_SECRET_KEY` | account, admin, email, config, scan | Supabase secret key (project ai-site-scan). Turns accounts, leads and the scan log on |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | account, config | Optional: defaults point to the ai-site-scan project |
| `LOGIN_GOOGLE` | config | `1` after Google login is set up in Supabase. Turns on "Continue with Google" |
| `RESEND_API_KEY`, `EMAIL_FROM` | email, account, cron | Resend key and a sender on a verified domain. Turns on "Send it to my email" |
| `REPORT_LINK_SECRET` | email | Optional. Signs the report links in emails. Without it, a key is derived from the Supabase and Resend secrets (changing those then ends old links) |
| `OWNER_EMAIL` | cron | Where self-check emails go |
| `PUBLIC_POSTHOG_KEY`, `PUBLIC_POSTHOG_HOST` | config | PostHog project key and host |
| `GADS_ID`, `GADS_LEAD_LABEL`, `GADS_SCAN_LABEL` | config | Google Ads tag and conversion labels. See `06-google-ads.md` |
| `CRON_SECRET` | cron-selfcheck | Random string. Vercel sends it to the cron call. Not set yet: without it anyone can start the self-check (3 runs per hour per address) |
| `SELFCHECK_MIN_SCORE` | cron-selfcheck | Optional, default 90 |

Not used since 5.0.0 and safe to delete in Vercel: `POLAR_PRODUCT_SINGLE`, `POLAR_PRODUCT_PRO`, `POLAR_ACCESS_TOKEN`, `POLAR_WEBHOOK_SECRET`, `POLAR_SERVER`, `POLAR_API_VERSION`, `POLAR_ORG_ID`, `PRICE_SINGLE`, `PRICE_PRO`, `PRO_REPORTS_PER_MONTH`, `GADS_PURCHASE_LABEL`, `GADS_CHECKOUT_LABEL`.

## Accounts and the free full report (5.0)

- Login: Supabase Auth, Google (in the full report dialog and on My sites) and a 6-digit email code (on My sites, for people who used it before). The page loads supabase-js only when needed, from our own copy `/vendor/supabase-js-2.119.2.js` with an integrity hash (cached for 1 year). Supabase sends its emails through Resend (custom SMTP).
- Database (Supabase project `ai-site-scan`, us-east-1): `reports` (one row per user and scan result; `unlock_id` stays empty since 5.0), `leads` (every address that asked for a full report, by email or Google, with the marketing opt-in), `scan_log`, `scan_scores`. `grants`, `unlocks`, `webhook_events` and `passes` keep the paid-era data and are no longer written. No migration was needed for 5.0.
- How it works: `02-architecture.md`, "The full report (5.0)".
- Polar: the account stays open for the old orders and any refund question. Archive the two products in Polar and delete its webhook endpoint (it now points to a route that no longer exists).

## Tester links

Removed in 5.0.0: everyone gets the full report free. The `passes` table stays for the record.

## Run and test locally

```bash
pip install -r requirements.txt
npm install
npx vercel dev            # serves index.html and both functions
```

Notes for local tests:
- The engine refuses private addresses, so local test pages on 127.0.0.1 need the IP check patched in a test script only. Never ship that patch.
- For the screenshot and WebMCP functions outside Vercel, set `CHROME_PATH` to a local Chrome (they are plain handlers: a small Node server can call them).
- A browser test with Playwright can mock `/api/scan` and `/api/shot` and run the whole UI flow (scan, export, history, reopen, new scan).
- Offline tests for the checks: `python -m unittest discover -s tests` (144 tests, under a second, no network).
- Agent usability tests: `node tests/test_agentux.js` (11 unit tests; with `CHROME_PATH` set and `python3 -m http.server 8765` running in the repo, 3 more in real Chrome on `tests/fixtures/`). The UI test server (`devserver.py`) does not serve the fixtures, so do not run both on port 8765 at once.
- Account, report link and email tests: `node tests/test_accounts.js` (15 tests with a fake Supabase and Resend).
- Admin and lead tests: `node tests/test_admin.js` (10 tests). Scan log: `python3 tests/test_scanlog.py`. Admin page in real Chrome: `CHROME_PATH=/usr/bin/google-chrome python3 tests/ui_admin.py` (own server, mocked API).
- Browser test of consent mode, the internal flag, the new events and the landing examples: `python3 tests/ui_conversion.py` (same server as below).
- Browser test of the free full report (gate, email link, Google login, My sites, log out): add `127.0.0.1 local.aisitescan.test` to `/etc/hosts`, run `python3 tests/devserver.py . 8765`, then `python3 tests/ui_flow.py` (Playwright with Chromium).
- A small dev server (a `ThreadingHTTPServer` that serves `index.html` and routes `/api/scan` to `api/scan.handler`) is the quickest way to test the real scan and the page together, without `vercel dev`. Set `RATE_MAX=1000` for it.
- To compare engine speed or scores, call `scan.scan(url)` in a Python shell. `scan.scan` runs the parallel path.

## Monitoring

- Vercel dashboard: Project `ai-site-scan` > Logs. Python errors are printed with a traceback to stderr. The Pro plan keeps 1 day of runtime logs.
- Each scan logs one access line. Report requests log `unlock host=...` and `email host=...`.
- Daily self-check at 05:00 UTC (`/api/cron-selfcheck`): a fresh scan of our own site, `/api/config` and the database. It emails `OWNER_EMAIL` when the score is under 90, something does not answer, or Google login or email is off.
- PostHog (US): page views, typing in the address box (`scan_typing`), scans, the "free" section seen (`free_seen`), the full report dialog (`gate_seen`), report requests by Google or email (`report_requested`), report links opened (`report_link_opened`) and logins. Session recordings are on (inputs masked).
- Own visits: open `https://getaisitescan.com/?internal=1` once in each browser and phone you use (`?internal=0` undoes it). The project's test-account filter (on by default) removes these visits, bots and other host names from reports.
- Google Ads: a scheduled task "AI Site Scan ads daily check" (08:36 Israel time, on Daniel's computer with Chrome open) reads spend, clicks, conversions and search terms and sends a short summary. It changes nothing.
- Admin panel: https://getaisitescan.com/admin (log in on the home page first with daniel.rojansky@gmail.com). Scans per day, sites, emails with marketing opt-in, accounts, CSV export. The leads list holds everyone who asked for a full report.
- Supabase: Authentication > Users (Google and email-code logins), Table Editor (`reports`, `leads`, `scan_log`, `scan_scores`). Polar: only the old orders.

## Troubleshooting (problems already seen and fixed)

| Symptom | Cause | Fix |
|---|---|---|
| Build fails with `PYTHON_ENTRYPOINT_NOT_FOUND` | Project imported with the Python framework preset | `framework: null` in `vercel.json` |
| `FUNCTION_INVOCATION_FAILED` for unknown domains | On Vercel, a failed DNS lookup raises a plain `OSError`, not `socket.gaierror` | `socket.getaddrinfo` wrapper in `scan.py` converts it |
| Screenshot 502: "require() of ES Module" | `puppeteer-core` 25 is ESM only | Load it with `await import("puppeteer-core")` |
| Screenshot never loads (old version) | Free WordPress mShots service did not work from the user's phone | Replaced with own headless Chrome function |
| Page shows nothing, console "Invalid or unexpected token" | The text `</script>` inside the inline script ended the script tag | Write it as `<\/script>` |
| Score 0 and "HTTP 403" | The site blocks all cloud traffic (for example nytimes.com) | Expected. The report says "The site blocked the scan" |
| Page answers HTTP 202 and the AI view is empty (for example amazon.com) | AWS WAF bot check page | Expected. Detected as "The site blocked the scan" |
| Scan slow on blocked sites (old version) | The fetcher retried 429 and 5xx answers 3 times with backoff | The async fetcher does not retry. Only the page request retries once |
| "Sitemap does not work" for a site that has one | The site refuses our cloud server (403, 429) or times out | Not reported: only 404 and non-sitemap answers are |
| An agent readiness row says it could not check, or DNS-AID says the lookup failed | The site refused our cloud server for that path (403, 429, a timeout), or both DNS-over-HTTPS services failed | Expected now and then. The row is left out of the count. Rescan. Test the path with curl from another network |
| The WebMCP row says "The browser check did not run" | The Chrome function failed to start or crashed | The static result stays. Open the panel again after a rescan |
| The WebMCP row says the page was too busy | A very heavy page froze in our small Chrome before it registered any tool (vercel.com did, before the fix that sends tools out as they register) | The row is left out of the count. Expected on the heaviest pages |
| Googlebot, Bingbot or Applebot show "Refused" | The site checks bot IP addresses and refuses our imitation | Normal. Not reported as a problem. The note under the bot cards says so |

## Versioning and release

- Version number is `APP_VERSION` in `api/scan.py`, `api/agent.py` and `index.html` (footer shows it). Keep them equal, then run `python3 tools/pages.py --version X` for the other pages.
- A database change goes in `supabase/migrations/` and is applied to Supabase before the code that needs it is merged. Minor number up for each production push, major for big changes.
- Safe release: push a branch, open the Vercel preview URL, check `/api/scan?url=example.com` and the page, then merge to `main`.
- If `import _checks` fails in production, check that `api/_checks.py` is in the deployment and that `scan.py` puts its own folder on `sys.path` (it does).

## Costs

- Vercel: Pro plan from 28 Nov 2026 to 6 Dec 2026, needed while the site took payments. Downgraded to the free Hobby plan on 6 Dec 2026 after 5.0.0 went live (the site sells nothing, so it fits the non-commercial terms; Vercel refunded $14). On Hobby: 10 functions (limit 12), one daily cron, every function at most 60 seconds and 2 GB, and the Firewall rule "API rate limit per visitor" (60 requests a minute per IP on `/api`) is still on. Checked after the downgrade: scan, agent readiness, agent usability (headless Chrome) and config all answer. Supabase, Resend, PostHog and Google Cloud run on free tiers. The screenshot function is the heaviest part (Chrome, 2 GB, a few seconds per image). Edge caching limits repeat cost.
