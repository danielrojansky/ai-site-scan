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

Version 3 settings. Each feature stays off until its settings exist. Add them in Vercel > Project > Settings > Environment Variables, then redeploy. The secrets are set for Production only, so previews have no paywall.

| Variable | Used by | Value |
|---|---|---|
| `SITE_URL` | all | `https://getaisitescan.com` |
| `SUPPORT_EMAIL` | config | `support@getaisitescan.com` |
| `SUPABASE_SECRET_KEY` | account, webhook, config | Supabase secret key (project ai-site-scan). Turns accounts and the paywall on |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | account, config | Optional: defaults point to the ai-site-scan project |
| `POLAR_PRODUCT_SINGLE`, `POLAR_PRODUCT_PRO` | account, webhook, email, config | Product IDs of "Full report" ($19 once, `af3b2092-7a79-4eec-a833-3c7884af041c`) and "Pro" ($29 a month, `dfb0dc4a-8115-4be4-b36c-6779d4340f36`) |
| `POLAR_ACCESS_TOKEN` | account | Organization token with scopes `checkouts:write`, `customer_sessions:write`, `orders:read` |
| `POLAR_WEBHOOK_SECRET` | polar-webhook | Secret of the webhook endpoint (events order.paid, order.refunded) |
| `POLAR_SERVER` | all Polar calls | `sandbox` for tests, empty for production |
| `POLAR_API_VERSION` | all Polar calls | Optional, default `2026-10` |
| `PAYMENTS` | config, account, email, self-check | Not set (the default): the full report is free with a login, no checkout. `on`: paid plans are back (also needs the two product IDs). See "Free full report and paid plans" |
| `FREE_REPORTS_PER_DAY` | account | Optional, default 40. New free full reports per user per day, per function instance |
| `PRICE_SINGLE`, `PRICE_PRO`, `PRO_REPORTS_PER_MONTH` | config, webhook | Optional, default 19, 29 and 10. Must match Polar |
| `LOGIN_GOOGLE` | config | `1` after Google login is set up in Supabase |
| `RESEND_API_KEY`, `EMAIL_FROM` | email, webhook, cron | Resend key and a sender on a verified domain |
| `OWNER_EMAIL` | webhook, cron | Where sale and self-check emails go |
| `PUBLIC_POSTHOG_KEY`, `PUBLIC_POSTHOG_HOST` | config | PostHog project key and host |
| `GADS_ID`, `GADS_PURCHASE_LABEL`, `GADS_CHECKOUT_LABEL`, `GADS_LEAD_LABEL`, `GADS_SCAN_LABEL` | config | Google Ads tag and conversion labels (plain, Production and Preview). See `06-google-ads.md` |
| `CRON_SECRET` | cron-selfcheck | Random string. Vercel sends it to the cron call. Not set yet: without it anyone can start the self-check (3 runs per hour per address) |
| `SELFCHECK_MIN_SCORE` | cron-selfcheck | Optional, default 90 |

## Accounts and payments (v3)

- Login: Supabase Auth, a 6-digit email code and Google. The page loads supabase-js only when needed, from our own copy `/vendor/supabase-js-2.119.2.js` with an integrity hash (cached for 1 year). Supabase sends its emails through Resend (custom SMTP). The templates "Confirm sign up" and "Magic link or OTP" both show `{{ .Token }}`.
- Database (Supabase project `ai-site-scan`, us-east-1): `grants` (credits from Polar orders), `unlocks` (a site unlocked by one credit, with its rescans), `reports` (saved reports). Row security: users read only their own rows. The server writes through `grant_order`, `revoke_order` and `claim_report` (see `supabase/migrations/`).
- Products in Polar: "Full report" $19 one-time (1 credit; the site gets 1 rescan within 30 days) and "Pro" $29 a month (10 credits per paid month, valid until the period end + 3 days; rescans of its sites are included). No benefits needed.
- Flow: log in > `/api/account?do=checkout` creates a Polar checkout for this user (`external_customer_id` = user id, email filled in) > success URL `/?paid=<plan>&checkout_id={CHECKOUT_ID}` > the page calls `sync` (reads this user's paid orders, in case the webhook is late) and `me` until a credit shows > `unlock` uses it for the scan on screen > `save` stores the guide and emails it with the guide attached.
- Webhook `order.paid` gives credits (a database error answers 500 so Polar retries). `order.refunded` (full) removes the order's credits and sites.
- If a webhook is missed: the return from checkout reads the buyer's paid orders (`sync`), and so does opening My sites (once per visit).
- Test with the 100% discount code `F53KRI8C` (shown as REVIEW100 in Polar). Never test with a real card. Polar asks for a card on the Pro subscription even at $0, so Pro cannot be tested this way.
- "Scan again" in My sites uses the site's included rescan in one click (the page remembers the request for 2 minutes).
- Analytics across the checkout: the page sends its PostHog ID and first-visit `utm_*` tags with the checkout; Polar keeps them in the order metadata, and the webhook uses them for the PostHog purchase event and the sale email.
- Support: Polar expects a reply within 48 hours when it loops us into a customer thread.

## Free full report and paid plans (v4.6)

The default is free: `/api/config` answers `free_report: true` and `paywall: false`. A visitor sees the first 3 fixes, logs in, and every fix opens. `unlock` saves a row in `reports` with no credit (`kind` full, `unlock_id` null). No database change was needed.

To sell again:
1. Set `PAYMENTS=on` in Vercel (Production) and redeploy. The checkout, the prices in the dialog, the tester links and the paywall self-check come back.
2. Put the prices back in the public pages. They were removed in 4.6.0. The paid wording is in git at version 4.5.0 (commit `f82debf`), for example `git show f82debf:pricing.html`. Edit `index.html` (the "Free, with the full report" section, the questions and the JSON-LD), `pricing.html`, `refund.html`, `terms.html`, `compare.html`, `sample.html`, `about.html`, `llms.txt`, `llms-full.txt`, `index.md`, `ai/*.json`, `sitemap.xml` and the links in `tools/pages.py`, then run `python3 tools/pages.py`.
3. Reports saved while it was free stay in the accounts.

While it is free: earlier buyers keep their reports and see "Receipts and subscription". The daily self-check alerts when `free_report` is off (missing `SUPABASE_SECRET_KEY`).

## Tester links

A tester link lets a person get full reports with no checkout. How it works: `02-architecture.md`, "Tester link".

Current links (2 Dec 2026):

| Link | Scans for each tester | Testers | Ends | State |
|---|---|---|---|---|
| `https://getaisitescan.com/?pass=testing` | 50 | 20 | 1 Jan 2027, 10:55 Israel time | Active |
| `https://getaisitescan.com/?pass=4gz3zIjCCt5u` | 1 | 20 | | Revoked on 2 Dec 2026, never used |

All changes are one row in the Supabase table `passes` (SQL Editor). No deployment is needed.

```sql
-- a new link: https://getaisitescan.com/?pass=MyCode2027
insert into public.passes (code, label, reports_per_user, max_users, expires_at)
values ('MyCode2027', 'Agency testers', 50, 20, now() + interval '30 days');

-- stop a link
update public.passes set revoked_at = now() where code = 'testing';

-- more testers, or a later end (more scans only applies to testers who join after the change)
update public.passes set max_users = 40, expires_at = now() + interval '60 days' where code = 'testing';

-- who used a link, and how many scans
select u.email, g.reports_used, g.reports_total, g.created_at
from public.grants g join auth.users u on u.id = g.user_id
where g.polar_order_id like 'pass:testing:%' order by g.created_at;
```

Notes:
- The word `testing` is easy to guess. `max_users` is the real limit, so keep it low.
- A tester gets one email for each full report (up to 50).
- A tester who already has paid credits uses the credits in the order of `claim_report` (the one that ends first). This does not matter for testers with a new account.
- When a tester sees prices: look for a red bar on top of the page. It means the code in the link is not valid, expired or full. On 2 Dec 2026 this happened because the revoked first link was opened.
- Check a link after a change: open it in a private window, scan a site, unlock, log in. The bar must show "1 of 50".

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
- Account, payment and email tests: `node tests/test_accounts.js` (22 tests with a fake Supabase, Polar, Resend and PostHog).
- Admin and lead tests: `node tests/test_admin.js` (10 tests). Scan log: `python3 tests/test_scanlog.py`. Admin page in real Chrome: `CHROME_PATH=/usr/bin/google-chrome python3 tests/ui_admin.py` (own server, mocked API).
- Browser test of the tester link: `python3 tests/ui_pass.py` (same server and hosts line as the paid flow test; 8 checks).
- Browser test of consent mode, the internal flag, the new events and the landing examples: `python3 tests/ui_conversion.py` (same server as below).
- Browser test of the paid flow: add `127.0.0.1 local.aisitescan.test` to `/etc/hosts`, run `python3 tests/devserver.py . 8765`, then `python3 tests/ui_flow.py` (Playwright with Chromium).
- A small dev server (a `ThreadingHTTPServer` that serves `index.html` and routes `/api/scan` to `api/scan.handler`) is the quickest way to test the real scan and the page together, without `vercel dev`. Set `RATE_MAX=1000` for it.
- To compare engine speed or scores, call `scan.scan(url)` in a Python shell. `scan.scan` runs the parallel path.

## Monitoring

- Vercel dashboard: Project `ai-site-scan` > Logs. Python errors are printed with a traceback to stderr. The Pro plan keeps 1 day of runtime logs.
- Each scan logs one access line. Payments log `order.paid id=... product=... credits=...` (a $0 order ends with `test`).
- Daily self-check at 05:00 UTC (`/api/cron-selfcheck`): a fresh scan of our own site, `/api/config` and the database. It emails `OWNER_EMAIL` when the score is under 90, something does not answer, or the paywall, Pro or email is off.
- PostHog (US): page views, typing in the address box (`scan_typing`), scans, pricing seen (`pricing_seen`), paywall views, logins, checkouts and purchases. A $0 order sends no purchase event. Session recordings are on (inputs masked).
- Own visits: open `https://getaisitescan.com/?internal=1` once in each browser and phone you use (`?internal=0` undoes it). The project's test-account filter (on by default) removes these visits, bots and other host names from reports.
- Google Ads: a scheduled task "AI Site Scan ads daily check" (08:36 Israel time, on Daniel's computer with Chrome open) reads spend, clicks, conversions and search terms and sends a short summary. It changes nothing.
- Admin panel: https://getaisitescan.com/admin (log in on the home page first with daniel.rojansky@gmail.com). Scans per day, sites, emails with marketing opt-in, accounts and buyers, CSV export.
- Polar: orders, customers, refunds. Supabase: Authentication > Users, Table Editor (`grants`, `unlocks`, `reports`, `webhook_events`, `passes`, `scan_log`, `leads`).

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

- Vercel Pro plan (since 28 Nov 2026), so commercial use is allowed. A Vercel Firewall rule limits each IP to 60 requests a minute on `/api/*` (the Polar webhook is excluded). Supabase, Resend, PostHog and Google Cloud run on free tiers. Polar takes its fee per sale. The screenshot function is the heaviest part (Chrome, 2 GB, a few seconds per image). Edge caching limits repeat cost.
