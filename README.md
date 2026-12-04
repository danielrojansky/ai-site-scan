# AI Site Scan

A small web app. Enter a URL and get a score and a to-do list in seconds. The report is built in layers. The full report is free and needs a login (paid plans are switched off, see `docs/03-operations.md`):

1. **The score card**: an AI readiness score (0 to 100), a one-line verdict, how many issues are critical, high, medium or low, and the main button for the fix guide. Under it, the AI agent's journey in five steps (get in, read, understand, trust, find more). Tap a step to see only its issues.
2. **One list of issues**, severe first. Each issue shows once: what the AI saw, why it matters and how to fix it. Tick issues off as you fix them. This is the free teaser for the full report and the fix guide.
3. **Details, closed until you open them**: how AI sees your page (the page without JavaScript next to a screenshot), the bot access test (14 crawlers and AI assistants tested at once), agent readiness (23 standards that AI agents look for, with a level from 0 to 5), AI platforms, key facts and the score breakdown.

Current version: **4.6.0** (shown in the page footer). Live at https://getaisitescan.com.

## Documentation

Full docs are in [`docs/`](docs/): overview, architecture, operations, decisions and changelog, roadmap, Google Ads.

## Features

- **One scan button** in the address bar. It says **Rescan** when the address is the report on screen (always a fresh scan, never a cached one) and **Scan** for any other address. It changes as you type.
- **History** tab: the last 30 scans are saved in the browser (localStorage). Open any old report, rescan it, or delete it. Score changes and "fixed since last scan" are shown. Logging out removes the history from the browser.
- **A scan runs only when asked.** A report link (`?url=`) or the scan box starts a scan. A reload, Back/Forward or Chrome restoring a tab shows the saved result instead.
- **Fix guide (.md)**: a Markdown file with each fix, why it matters, ready-to-paste code filled in for the site (JSON-LD, llms.txt, robots.txt, head tags, SSR advice), how to check each fix, and a prompt for AI coding tools.
- Plain-language verdict, severity counts, share link, copy summary. The AI journey strip filters the issue list.
- **Where is the business?** A shop, clinic, restaurant or delivery business must say where it is in the page text. If the address is missing, or only in hidden structured data, the report shows a red alert under the score, a critical fix at the top and a ready-to-paste fix (an address block and LocalBusiness JSON-LD filled from the site's own data). Software and media sites are never flagged.
- **Agent readiness** (a closed Details panel): 23 checks for the standards AI agents look for. They are the same ones isitagentready.com (Cloudflare) tests: robots.txt, sitemap, Link headers, DNS-AID, Markdown for agents, Search for Agents, AI bot rules, Content Signals, Web Bot Auth, API catalog, OAuth and OIDC metadata, Auth.md, MCP server card, A2A agent card, Agent Skills, WebMCP, ARD, Poppy, and the payment protocols x402, MPP, UCP and ACP. Each row shows what we asked, why it matters and how to fix it. The result is a level from 0 (Not Ready) to 5 (Agent-Native). It does not change the score.
- **How AI sees this page** (v3.2): three tabs for agents that read the page (accessibility tree), agents that look at the screen (screenshot with covering layers marked) and search crawlers, plus 14 agent usability checks with an A to F grade. Not part of the score.
- **Full report (free with a login)**: the first 3 fixes are open to everyone. A visitor logs in (email code or Google) and every fix opens, with no payment. The report is saved in "My sites" and emailed (once per site per day). "Open the full report" shows it as a formatted page: contents, numbered steps, code blocks with a Copy button, Print, "Download Markdown" and "Copy for a coding agent". A logged-in visitor's scans open by themselves.
- **Paid plans (switched off)**: the Polar checkout ($19 once for 1 site, Pro at $29 a month) is kept in the code. `PAYMENTS=on` in Vercel brings it back.
- **Tester link** (only with `PAYMENTS=on`): `/?pass=CODE` gives a tester full reports with no checkout (login still needed, so reports are emailed and saved). A bar on top counts the scans used. Links are rows in the Supabase table `passes`. See `docs/03-operations.md`.
- **Public pages** with the same look as the home page: sample report, compare tools, how we test, pricing, about, contact and the legal pages (shared shell from `tools/pages.py`).
- Calm, playful interface: a small mascot, a count-up score ring, smooth open and close, confetti only for a great score with no critical issue. It respects "reduce motion".

## How it works

- `index.html`: the whole frontend (no build step).
- `api/scan.py`: a Vercel Python function. `GET /api/scan?url=...`
  - Runs the audit with [geo-optimizer-skill](https://github.com/auriti-labs/geo-optimizer-skill) (MIT), using its async path.
  - At the same time it probes the site as 14 bots, reads robots.txt and the sitemap, and builds the AI view. Everything runs in parallel, so a scan takes about 1 to 3 seconds (it took 3 to 10 before).
  - The engine's one-by-one CDN check is fed from our parallel probes (same rules), so the score is unchanged and nothing is fetched twice.
  - `api/_checks.py` holds our own checks (pure functions, tested offline): bot access, server speed and size, heading structure, link text, language, sitemap, soft 404 and more.
  - `api/_location.py` decides whether the page says where the business is (visible text and structured data) and whether the business depends on a place.
  - `api/_buyer.py` decides whether the page sells something, and whether an AI shopping agent can find the price, reviews, return terms, warranty and the price after an intro offer.
  - Uses the engine's SSRF protection (public addresses only, DNS pinning, every redirect checked).
  - Basic rate limit (10 scans per IP per 10 minutes, per function instance) and a 10 minute result cache.
- `api/agent.py`: a Python function. `GET /api/agent?url=...` runs the agent readiness checks: about 25 small requests to the site (6 at a time) and DNS lookups over HTTPS. The page asks for it after the scan, so the scan stays fast. `api/_agentready.py` holds the rules as pure functions (tested offline).
- `api/webmcp.js`: a Node function that opens the page in headless Chrome with a stand-in for the WebMCP API and lists the tools the page registers. The page calls it only when the Agent readiness panel is opened.
- `api/shot.js`: a Node function that opens the page in headless Chrome (`@sparticuz/chromium` + `puppeteer-core`) and returns a JPEG. It blocks private addresses and caches each image at the Vercel edge for 10 minutes.
- `api/agentux.js`: a Node function that opens the page in headless Chrome like a browser agent and returns the accessibility tree, the covering layers, a screenshot and the agent usability checks (`api/_agentux.js`).
- Database changes: `supabase/migrations/` (4 files, applied to the Supabase project).
- Accounts and payments: `api/account.js`, `api/polar-webhook.js`, `api/config.js`, `api/email.js`, `api/cron-selfcheck.js` (Supabase, Polar, Resend, PostHog). See `docs/02-architecture.md`.

## Run locally

```bash
pip install -r requirements.txt
npx vercel dev
```

## Test

```bash
python -m unittest discover -s tests   # scan checks (Python)
node tests/test_accounts.js             # accounts, checkout, webhook (fake Supabase, Polar, Resend, PostHog)
node tests/test_admin.js                # admin API and saved leads (fake Supabase)
python3 tests/test_scanlog.py           # scan log for the admin panel (fake Supabase)
CHROME_PATH=/usr/bin/google-chrome python3 tests/ui_admin.py   # admin page in real Chrome (mocked API)
node tests/test_agentux.js              # agent usability checks; with CHROME_PATH set and `python3 -m http.server 8765` running, also real Chrome on the fixtures
# browser flow: add "127.0.0.1 local.aisitescan.test" to /etc/hosts, then
python3 tests/devserver.py . 8765 &
python3 tests/ui_flow.py                # needs Playwright with Chromium
python3 tests/ui_free.py                # free full report: login gate, report page, Markdown download
python3 tests/ui_pass.py                # tester link: no checkout, ticker, no scan after login
python3 tests/ui_conversion.py          # consent mode, internal flag, events, landing examples
```

## Limits

- It scans one page (the URL you enter), plus site files like robots.txt, llms.txt and sitemap.
- The AI view does not run JavaScript. Google and some agents do run it, so their view can be richer.
- The location check knows Israeli towns and about 230 big cities worldwide. A place that is not on the list is still found when the page prints a street address, an "Address:" label or an `<address>` block. It reads the page you scan, not the whole site.
- The bot test copies each bot's name from a cloud server. Sites that check bot IP addresses (many do for Googlebot, Bingbot and Applebot) can refuse the copy and still let the real bot in.
- Agent readiness checks public standards only. A pass means the file or answer is there and valid. It does not mean agents use it. Only WebMCP needs a real browser, so only that row is checked in Chrome. DNS-AID records are read over DNS-over-HTTPS (Cloudflare, then Google). Payment protocol rows are informational.
- The rate limit is in memory. For heavy public use, add a Vercel Firewall rule or a KV store.

## Deploy

The Vercel project `ai-site-scan` is connected to this repo. Each push to `main` deploys to https://getaisitescan.com (and https://ai-site-scan.vercel.app). Other branches get a preview URL.
Do not use "Import" in Vercel again: it creates a second project.
Bump the version in `api/scan.py` (`APP_VERSION`) and `index.html` (`APP_VERSION` and the footer) on every production push, then run `python3 tools/pages.py --version X` for the other pages.
