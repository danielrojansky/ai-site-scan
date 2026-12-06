# AI Site Scan: decisions and changelog

## Key decisions

| Decision | Chosen | Alternatives considered | Why |
|---|---|---|---|
| Scan engine | geo-optimizer-skill (Python, MIT) | open-agent-readiness (Node), geolint, LLMScout, own checks | Most complete open-source audit, scored 0 to 100, ranked recommendations, built-in SSRF protection |
| Hosting | Vercel (Python + Node functions) | Run only on the user's computer; artifact page | A browser page cannot fetch other sites (CORS), so a server is needed. Vercel was already connected |
| "AI view" | Raw HTML with no JavaScript, as text | Headless browser render | Matches what most AI crawlers and fetch tools get |
| Visitor screenshot | Own headless Chrome function | WordPress mShots (first version), paid screenshot APIs | mShots failed on the user's phone. Own function has no outside dependency |
| History | Browser localStorage, 30 scans | Server database with login | Private, no accounts, no database cost. Limit: one browser only |
| Fix guide | Templates in the browser, filled with site data | AI-written guide per scan | No cost per scan, no invented facts. TODO marks where only the owner knows the value |
| Access | Public, no login, basic rate limit | Login, Vercel Firewall rule | Simple to start. Firewall rule is the next step if traffic grows |
| Writing style | Short, plain English, no long dashes | | Owner preference |
| Scan speed (v2) | Engine async path + parallel probes, engine CDN check fed from our probes | Keep the one-by-one engine; own fast scanner instead of the engine | Same score, 4 to 6 times faster, no extra fetches, engine stays the source of the score |
| Extra checks (v2) | Own pure functions in `api/_checks.py`, shown as "extra check", not in the score | Add them to the score; fork the engine | The score stays the engine's, so it can be compared and trusted. Extra checks are testable offline |
| Bot imitations (v2) | Report only AI-vendor bots as a problem; show Google, Bing and Apple in the table | Report every refused bot | Many sites refuse imitations of verified bots on purpose, so it would raise false alarms |
| Interface (v2) | Playful motion and a mascot in plain CSS and JS | Animation library; separate asset files | Keeps one file with no build step. Motion is off for "reduce motion" |
| One scan button (v2.1) | One address-bar button: Rescan for the same site, Scan for another; Rescan skips the cache; no separate New scan or second Rescan | Keep both buttons and rename them; keep a New scan button in the top bar | Two primary buttons and three ways to rescan confused people. One control that names what it will do needs no explaining |
| What the AI missed (v2.1) | Free section right after the score, from measured data only; optional conventions kept apart | Show best-practice lists; lock the details now | It shows owners what they are missing in the agent's own words. Payment is not built; the section is the teaser for it |
| Local business location (v2.2) | A check that flags a local business whose page text never says where it is. Critical when the page clearly depends on a place (local business data, opening hours, or 5 signals), high for a shop or delivery business, medium when only a country or area is named. Not in the score. Software and media sites are never flagged | A score penalty; flag every site without an address; ask an AI model | The score stays the engine's. A flag on every site would be a false alarm, so it applies only to a business that depends on a place. Found on a real site: the address was only in hidden JSON-LD, so most AI tools never saw it |
| New interface (v2.3) | One narrow column. One list of issues (each issue once: what the AI saw, how to fix), severe first. The AI journey is a strip that filters the list. Details (AI view, bots, platforms, key facts, score breakdown) are closed panels. The screenshot loads only when its panel opens | Keep the separate "What the AI missed", "Start here" and "All fixes" sections; remove the mascot; keep the wide layout | Daniel asked for less visible text, everything still reachable, severe issues first. Showing one issue three times (missed, top fixes, all fixes) was the main source of text. The mascot stays small and calm |
| Agent readiness (v2.4) | A separate function `/api/agent` and a closed Details panel with 23 rows and a level from 0 to 5. The page asks for it after the scan. Only WebMCP uses a real browser, once, when the panel opens. Not in the score | Put the checks in `/api/scan`; add them to the score; run every check in Chrome; depend on isitagentready.com's own scanner | The scan stays at 1 to 3 seconds and the score stays the engine's. Files, headers and DNS can be read exactly and cheaply. Only WebMCP needs a running page. We apply the public standards and the rules in isitagentready.com's public documentation ourselves, and compared the results with its website on four real sites |
| Payments (v2.5) | Polar as merchant of record. One-time products with a License Key benefit. Checkout links, no own checkout page. The key unlocks the guide; one activation per site (label = host) | Stripe (Daniel would be the seller and handle tax himself); Dodo Payments; Lemon Squeezy; own database of buyers | Polar handles tax and receipts in every country, pays out to Israel, and keeps the keys. No database to run |
| Accounts (v3) | Supabase Auth and Postgres, one serverless function for all account actions | Own email codes and a KV store; Clerk or Auth0 | Free at this size, row security, Google login built in, and one function keeps the project under Vercel's function limit |
| Key delivery (v2.5) | `/api/claim`: the success URL carries the checkout ID; the server reads the checkout, opens a customer session and reads the new key; the page applies it | Buyer pastes the key from Polar's email; webhook that emails the key | No copy and paste, so "instant delivery" is true. Paste stays as a fallback |
| Design v4 "X-ray" (4.0) | Dark navy hero that shows a page next to what ChatGPT reads; status colors only for meaning; Schibsted Grotesk with IBM Plex Mono only for machine-read text; fonts self-hosted in /vendor | Keep v3; a light SaaS-card look; Google Fonts | The old site looked generic. The X-ray is the product's own idea, shown before any text. Self-hosting keeps the CSP strict and no third party sees visitors |
| Benchmark (4.0) | Store site address, date and score (no user data) in Supabase, latest score per site in 90 days; show "better than N%" only from 30 sites | Client-side posting; invented numbers; no comparison | Server-side writes cannot be faked from the page; a threshold keeps the number honest |
| Markdown for agents (4.0) | A Markdown copy of the home page at /index.md, served on / when a request asks for text/markdown, plus a Link header | No Markdown | Counts in the score (AI discovery) and in agent readiness, and helps agents that prefer Markdown |
| Agent usability (v3.2) | One Chrome visit per scan that reads the accessibility tree and the screen at load; 14 checks with an A to F grade, outside the score; code fixes in the paid report | Only the crawler view; screenshots only; an AI model to judge the page; add it to the score | Browser agents read the accessibility tree (Claude in Chrome, Comet) or screenshots (ChatGPT agent, Gemini), per their makers. Rules are measurable and testable offline. The score stays the engine's |
| Comparison page (v3.1) | Static `/compare` page with named tools, dated sources and "Not stated" where unknown; rows where others win stay in | No comparison; unnamed "other tools"; claims without sources | AI crawlers read static HTML and quote sourced, fair tables. Honest rows build trust and keep the claims safe |
| Merchant review pages (v2.5) | Pricing, contact, refunds and delivery, terms, privacy, built from one template with the same footer on every page | Policy generator text; one long legal page | Polar, Dodo and card networks check that prices, delivery, refund and cancellation terms, a contact route and the seller's identity are on the live site and match the account form |
| Reload of a report (v4.1.2) | A reload, Back/Forward or a restored tab shows the saved result; only a link, the scan box or the Scan button starts a scan | Always scan when `?url=` is present (old); remove `?url=` from the address | Chrome reloads tabs it unloaded, so open reports scanned again by themselves. The address stays shareable |
| Ad measurement (v4.2) | Google Consent Mode v2 (advanced): tag always on, storage denied until Accept | Tag only after Accept (old); Consent Mode basic | Only 13 of about 30 human visitors chose Accept, so Google saw few conversions and could not learn. Advanced mode sends cookieless pings and lets Google model the rest |
| Paid traffic test (Nov 2026) | Google Search only, US, UK, Canada, Australia, a campaign total budget of ₪295 (about $100) for 9 days, Maximize clicks with an ₪8 limit, phrase and exact keywords | A daily budget (Google can spend 2 times it on one day); broad match; Display and Search partners | A fixed total cannot be passed. Only a campaign created with a total budget can have one, so the first campaign was rebuilt |
| Admin panel (v4.4) | Own page `/admin` and `api/admin.js`, data in Supabase (`scan_log`, `leads`), access by one owner email checked on the server | PostHog dashboards only; Supabase Table Editor; a password page | PostHog does not keep the emails, and the Table Editor has no counts or CSV for leads. The owner email check reuses the existing login, with no new secret |
| Leads for marketing (v4.4) | Save every report email, but mark "Marketing OK" only with an unticked opt-in box, with time and text | Treat every report email as a lead | The form promised "No other emails", and Israeli anti-spam law needs prior opt-in for advertising email |
| Facts AI shoppers compare (v4.5) | A check on pages that sell: price, reviews, return or cancellation terms, warranty, and the price after an intro offer. A fact in the text or in the structured data counts. Shown in the free report under Trust, outside the score | Structured data only; paid report only; add it to the score | Agents read both text and data, so asking for data only would raise false alarms. The findings are free like every other finding. The score stays the engine's |

| Free full report (5.0) | Google login or an email with a signed 30-day link; fixes stay closed until one of them is done | Open everything with no gate; email code login only; unlock on screen right after an email is typed | Daniel wants the emails to follow who uses the site. A link in the email proves the address works. Google is one click and keeps the reports in My sites |
## Changelog

All times Asia/Jerusalem, 24 Nov 2026.

| Time | Change |
|---|---|
| 22:50 | Requirements agreed: Vercel, geo-optimizer-skill, repo and project named ai-site-scan, text AI view, public, English |
| 23:03 | First version live: scan API, AI view, bot access test, ranked actions, single-page frontend |
| 23:05 | JavaScript risk check tuned (was too strict); engine "blockers" set to high, not critical |
| 23:07 | Clear 502 error when the site cannot be reached |
| 23:08 | Fixed crash on unknown domains (DNS `OSError` on Vercel) |
| 23:10 | Clear report when a site blocks all scans (for example nytimes.com) |
| 23:15 | Duplicate Vercel project from "Import" deleted. `framework: null` pinned. Git auto-deploy connected and verified |
| 23:25 | Screenshot moved from mShots to own headless Chrome function (`api/shot.js`). Fixed ESM import |
| 23:40 | New scan button, History tab, friendlier report (verdict, top 3, filters, "why it matters"), Markdown fix guide export, share link, copy summary. Long dashes removed from all output |
| 23:42 | Wording for pages with no text ("No words are in the HTML") |

### 25 Nov 2026, version 2.0.0

All times Asia/Jerusalem.

| Time | Change |
|---|---|
| 00:40 | Scan engine: async audit, parallel probes, engine CDN check fed from our probes. Scores identical, 4 to 6 times faster |
| 00:40 | 14 bots instead of 3, with bot check page detection, size comparison and roles (training, search, on request) |
| 00:40 | New checks: sitemap (declared but broken), server speed and page size, headings, link text, language, title and description length, nofollow, cookie banner first, bots get a different page, soft 404 |
| 00:40 | Fixes: 404 and 5xx are no longer shown as "blocked"; AWS WAF and Cloudflare bot check pages are detected; pages with little text and no JavaScript are no longer called "needs JavaScript" (for example paulgraham.com and example.com); non-UTF-8 pages are decoded correctly; pages up to 10 MB are read (cnn.com was 6.7 MB); the "since last scan" number compared a scan with itself |
| 00:40 | New interface: animated hero with mascot, scan stage, count-up score ring, confetti, reveal on scroll, "Already working", bot cards, platform scores, tick-off fix list with progress, "fixed since last scan", trend line, 8 key facts, sticky section nav, back to top |
| 00:40 | Version shown in the footer. Offline tests added (`tests/`) |

### 25 Nov 2026, version 2.1.0

All times Asia/Jerusalem.

| Time | Change |
|---|---|
| 01:07 | New section "What the AI agent missed" right after the score: journey bar (get in, read, understand, trust, find more), a card for every blind spot, optional extras apart, and a call to action for the full report and fix guide |
| 01:07 | One smart Scan/Rescan button in the address bar. The top-bar New scan button and the second Rescan button are gone. Rescan always asks for a fresh scan (`fresh=1`), because a cached answer made a rescan look like it did nothing |
| 01:07 | Cache age shown ("cached, 3 min ago"); an "all fixes ticked" banner with Rescan now; clicking the address selects it all |
| 01:07 | Wording: slow servers and big pages are described with hedged claims, not unverified numbers. 12 new tests (60 in all) |

### 25 Nov 2026, version 2.2.0

All times Asia/Jerusalem.

| Time | Change |
|---|---|
| 22:40 | New check "Say where your business is" (`api/_location.py`). Found on a Hebrew chocolate workshop page: the address was only in hidden JSON-LD, the page text named no place, and the engine scored the page 80 with no hint. Now it is a critical fix, first in "Start here", with a card "Could not tell where you are" in the Understand stage |
| 22:40 | Red alert under the score, a new verdict ("AI can read this page, but cannot tell where the business is"), a mascot line, no confetti while the problem stands |
| 22:40 | The fix guide gets a first step with a visible address block, a one-sentence template in Hebrew or English and LocalBusiness JSON-LD filled from the site's own data |
| 22:40 | Extras: empty map pin (`geo` with no latitude and longitude), Content Signals line in robots.txt (optional, never counted). 14 new tests (74 in all) |
| 22:40 | Checked on about 60 real pages: only the page above got a critical flag. Software, media and documentation sites were never flagged. Three national brands got a medium flag (they name only the country) |

### 25 Nov 2026, version 2.3.0

All times Asia/Jerusalem.

| Time | Change |
|---|---|
| 22:59 | The whole interface is rebuilt: one narrow column, a score card with the verdict, severity pills and the main button, then the AI journey strip, then **Fix first** (critical and high), **More to improve**, **What works**, and five closed **Details** panels |
| 22:59 | The three lists (What the AI missed, Start here, All fixes) became one list. API: each missed item now has `fix` (the action category) and some have `hint`; the `location` action has `lead` and `note`; its steps are shorter |
| 22:59 | Less text: shorter verdicts, one-line summaries on rows, steps shown three at a time, the home screen is a headline, the address box and examples. The screenshot loads only when its panel is opened (it took 5 to 20 seconds on every scan before) |
| 22:59 | Reports saved by older versions still open (the page maps missed items to fixes itself). 2 new tests (76 in all) |

### 25 Nov 2026, version 2.4.0

All times Asia/Jerusalem.

| Time | Change |
|---|---|
| 23:37 | New **Agent readiness** panel in Details: 23 checks of the standards AI agents look for, the same set that isitagentready.com tests (robots.txt, sitemap, Link headers, DNS-AID, Markdown negotiation, Search for Agents, AI bot rules, Content Signals, Web Bot Auth, API catalog, OAuth and OIDC, OAuth Protected Resource, Auth.md, MCP server card, A2A agent card, Agent Skills, WebMCP, ARD, Poppy, x402, MPP, UCP, ACP). A level from 0 (Not Ready) to 5 (Agent-Native), what the next level needs, and for every check what we asked, why it matters, how to fix it and a link to the standard. It does not change the score |
| 23:37 | Two new functions: `api/agent.py` (files, headers and DNS over HTTPS, about 25 requests to the site) and `api/webmcp.js` (headless Chrome with a WebMCP stand-in). The page asks for the first after the scan and for the second when the panel opens. The result is saved in the history |
| 23:37 | The fix guide gets an optional step for Content Signals, a Link header and Markdown for agents |
| 23:37 | The WebMCP function bounds every wait and sends each tool out of the page the moment it registers. Found on the first preview: vercel.com froze our small Chrome and the function hit the 40 s platform limit. Now a heavy page answers in time, or shows as "unable", never as a platform timeout |
| 23:37 | Compared with the isitagentready.com website on four sites: the level matched on all four (a small shop at level 1, developers.cloudflare.com at level 5, isitagentready.com at level 5, vercel.com at level 1). Differences are listed in the roadmap |
| 23:37 | 32 new tests (108 in all) |

### 27 Nov 2026, version 2.5.0

All times Asia/Jerusalem.

| Time | Change |
|---|---|
| 21:00 | Own domain getaisitescan.com (www redirects to it). robots.txt with Content Signals, sitemap.xml, llms.txt, llms-full.txt, feed.xml, /.well-known/ai.txt, /ai/summary.json (with the WebMCP tool), /ai/faq.json, /ai/service.json, logo, favicon, Open Graph image |
| 21:00 | Home page: brand line in the H1, JSON-LD graph (Organization, WebSite, WebPage, WebApplication with the 3 offers, FAQPage), a visible "What AI Site Scan checks" section with pricing and 7 questions, WebMCP attributes on the scan form. Own score on a local copy: 62 before, 92 after |
| 21:00 | New pages: /pricing, /contact, /about, /refund (refunds, cancellation and delivery), /terms, /privacy. Same header and footer on every page. Business details: Daniel Rojansky, sole trader in Israel, trading as Daniel Consulting. Polar named as merchant of record |
| 21:00 | Paywall: the first 3 fixes stay free, the rest and the fix guide need a license key. $19 for one site, $49 for 10 sites. It stays off until the Polar settings exist in Vercel |
| 21:00 | New functions: `/api/config` (public settings), `/api/unlock` (license key activation per site), `/api/claim` (key delivery after checkout), `/api/email` (report and llms.txt by email, optional reminder), `/api/polar-webhook` (sale event and email), `/api/cron-selfcheck` (daily scan of our own site). Every Polar call pins `Polar-Version: 2026-10` |
| 21:00 | Analytics and ads: PostHog without cookies until the visitor accepts, Google Ads tag only after consent. Both stay off until their settings exist |
| 21:00 | Landing pages /llms-txt and /ai-robots-txt (the same app with their own headline) |
| 21:00 | 13 new handler tests with a fake Polar (claim, unlock, config, webhook signature) and a browser test of the paywall, the return from checkout and every page |

### 28 Nov 2026, version 3.0.0

| Change |
|---|
| Accounts: log in with an email code or Google (Supabase). The free check still needs no login |
| New plans: Full report $19 once (1 site, 1 rescan within 30 days) and Pro $29 a month (10 reports). License keys and the 10-site pack are gone |
| Reports are emailed (guide attached) and saved in "My reports", where they open again later |
| New `/api/account` function (me, checkout, unlock, save, sync, portal, report). `/api/claim` and `/api/unlock` removed |
| Webhook gives and removes credits. Pricing, terms, refund and privacy pages describe the subscription, renewal and cancellation |
| Tests: 13 account and webhook tests with a fake Supabase and Polar, credit rules tested in the database, browser test of scan, login, pay, unlock, workspace |

### 28 Nov 2026, after launch

| Change |
|---|
| Scoring-engine credit removed from public pages, llms files, FAQ data and scan output |
| Webhook: sale email and PostHog revenue sent once per order (`webhook_events`), even when Polar repeats a delivery |
| $0 orders (100% discount) are marked "Test order (free)" and send no revenue event; the buyer still gets the report |
| Headers: `X-Frame-Options: DENY`, `frame-ancestors 'none'`, `Permissions-Policy`, and a report-only Content-Security-Policy |
| Caching: `/vendor/` for 1 year (versioned file names), logo, OG image and favicon for 1 day |
| Product IDs come from `POLAR_PRODUCT_SINGLE` and `POLAR_PRODUCT_PRO`. The old `POLAR_CHECKOUT_*` and `POLAR_PORTAL_URL` settings are deleted |
| Report email attaches the guide as `text/markdown`. The score counts up only the first time a result is shown |
| Google login live (Google Auth Platform app "AI Site Scan", in production) |
| Tests moved into the repo: `tests/test_accounts.js` (16), `tests/ui_flow.py` with `tests/devserver.py` |

### 28 Nov 2026, version 3.0.1

| Change |
|---|
| "Scan again" in My reports uses the included rescan in one click |
| The lead email ("Email me this report") links to the full fix guide again. It read the deleted `POLAR_CHECKOUT_SINGLE` setting |
| Daily self-check also emails when the paywall, Pro or email is off, or the database does not answer |
| Report-only Content-Security-Policy allows PostHog's assets host (it was the only violation seen) |
| Tests: 18 account tests (lead email, self-check), browser test covers the one-click rescan |

### 28 Nov 2026, version 3.0.2

| Change |
|---|
| The checkout sends the visitor's PostHog ID (as `reference_id`) and first-visit campaign tags (`utm_*`) to Polar. The webhook's purchase event then joins the visitor's funnel, and the sale email names the source. Campaign tags are kept across pages only after the visitor accepts cookies |
| Tests: 19 account tests |

### 28 Nov 2026, version 3.0.3

| Change |
|---|
| Opening My reports reads the buyer's paid Polar orders once per visit, so a missed webhook heals by itself (before, only the return from checkout did this) |

### 28 Nov 2026, version 3.1.0

| Change |
|---|
| Vercel moved to Pro. Docs updated: commercial use allowed, 1 day of logs |
| New page `/compare`: AI Site Scan vs HubSpot AI Search Grader, Semrush/Backlinko AI Agent Readiness, Hostinger AI Visibility Checker, Cloudflare isitagentready.com and Otterly.AI. Static HTML, JSON-LD, dated sources, "Not stated" where a tool's page does not say, and a "When another tool is a better fit" section |
| Home page: short "How AI Site Scan compares" table with a link to `/compare`. Compare link in the nav and footer of every page |
| `/compare` added to llms.txt, llms-full.txt (full table in Markdown), sitemap.xml and ai/summary.json |
| Vercel Firewall rule: rate limit of 60 requests a minute per IP on `/api/*`, except `/api/polar-webhook` |

### 28 Nov 2026, version 3.2.0

| Change |
|---|
| New `/api/agentux` (headless Chrome) and `api/_agentux.js`: how browser agents see the page. Accessibility tree with unnamed and same-name parts marked, screenshot at load with every covering layer marked, and 14 checks (find, read, act, forms, pop-ups, sliders, and shop checks when the page sells) with an A to F grade. Not part of the score |
| Results: new "How AI sees this page" card with three tabs (agents that read the page, agents that look at the screen, search crawlers) and the agent checks. Code for the fixes is locked until the report is unlocked |
| Fix guide: new step "AI agents: make the page usable", with code built from the page (aria-labels on the real elements, labels and autocomplete on the real fields, search form, cookie bar, Product JSON-LD) and a list of checkout items to check by hand |
| New page `/how-we-test` with every rule, the limits and the sources (OpenAI, Anthropic, Google, Search Engine Journal, Cloudflare, and the Instinct checklist). Linked from the footer, llms.txt, llms-full.txt, sitemap and ai/summary.json |
| Tests: `tests/test_agentux.js` (11 unit tests, plus 2 real-Chrome runs on `tests/fixtures/agent-bad.html` and `agent-good.html` when CHROME_PATH is set); UI test checks the card, the tabs, the lock and the guide step |

### 28 Nov 2026, version 3.2.1

| Change |
|---|
| Agent checks: names of buttons, links and headings in sections the browser has not laid out yet (content-visibility: auto) were read as empty. They now fall back to the element's text, as the accessibility tree does. Found on react.dev (24 links wrongly reported without a name). Page text for price and stock is read the same way. Test page covers it |

### 28 Nov 2026, version 4.0.0

| Change |
|---|
| New design "X-ray": dark hero with an example page next to what ChatGPT reads, the five AI steps, three kinds of AI (with sources), a report preview, pricing, comparison and questions. Fonts Schibsted Grotesk and IBM Plex Mono, self-hosted |
| Header: links to the sample report, compare and pricing; when logged in, an account chip with a menu (email, plan, sites unlocked, My sites, receipts, upgrade to Pro, log out) |
| Results: dark verdict band, a tile per AI platform, a "points to gain" card, the "How AI sees this page" card with three tabs right after it, then the journey and "What AI gets wrong, worst first". Locked fixes show a blurred code preview. A bar at the bottom shows the locked fixes and the points to gain |
| My sites (was My reports): tiles (sites, average score, points to gain, weakest reader), a table of sites with each platform's score and report status, a Pro offer from the real number of locked sites, saved reports |
| Benchmark: table `scan_scores` and function `score_benchmark` in Supabase; the scan stores the site address, date and score and returns `benchmark {n, below_pct}`; the verdict shows it from 30 sites. Privacy page, about page and FAQ updated |
| New page `/sample`: a real full report for react.dev, shortened. Linked from the header, footers, llms.txt, llms-full.txt and the sitemap |
| Static pages share `/assets/site.css` with the v4 look |
| Score: links to OpenAI, Anthropic and Google sources on the home page; `/index.md` and `Accept: text/markdown` on /; Link header (describedby llms.txt, service-doc How we test, alternate Markdown) |
| Link check: links hidden with aria-hidden no longer count as empty links (react.dev was reported with 5) |

### 28 Nov 2026, version 4.0.1

| Change |
|---|
| Markdown for agents now works: a request for / with `Accept: text/markdown` gets /index.md from a Vercel Routing Middleware (`middleware.js`). The vercel.json rewrite did not apply because the static index.html wins, and its header rule labeled HTML as Markdown; both removed |

### 28 Nov 2026, version 4.0.2

| Change |
|---|
| The bakery example in the hero is drawn with CSS (content from data-t attributes), so crawlers do not read its address, hours and price as ours. Our own scan had started to flag "Say where your business is" |
| Smaller one-line cookie banner (under 5% of the screen), so the pop-up check passes on our own page |

### 28 Nov 2026, version 4.1.0

| Change |
|---|
| One look for every page. The 9 internal pages (pricing, compare, how we test, sample, about, contact, terms, privacy, refunds) now have the home page's dark header, a dark title band, the same cards, tables and buttons, the home page scan box at the end and the same footer. Long pages (terms, privacy, refunds, how we test) get an "On this page" list that marks the section on screen |
| `tools/pages.py` builds the shared parts of the internal pages. Each page keeps its own head and content. Run it after you change a page or the shell |
| The account button (initial, name, plan, menu) shows on every page. The home page saves a small summary (`aiSiteScan.me.v1`: email, plan, Pro, number of sites) when you log in and removes it when you log out. `assets/site.js` reads it with the Supabase session key and loads nothing else |
| New home page links for the other pages: `?view=history`, `?view=receipts` (opens the Polar customer portal) and `?logout=1` |
| The hero example is now an online store product page ("Trail Runner 2, Red" on trailhead-shoes.example), still drawn with CSS so crawlers do not read it. ChatGPT's side reads `Loading...` and finds no product, price, stock or cart button |
| Agent check: a sticky menu or table of contents (header or nav) is never a cookie banner, even when it links to "Cookies". A link to another site, or a long link name such as "Search Engine Journal: ...", no longer counts as a search box. Both made our own pages lose points |
| Privacy policy: names the login summary in browser storage |
| Tests: 14 agent usability tests (new fixture with a sticky table of contents), browser test covers the header of the other pages, History link and log out from another page |

### 28 Nov 2026, version 4.1.1

| Change |
|---|
| Bug fix: after you log out, your scan history stayed visible in History, in the History count and in the other pages' header. Log out now removes from this browser: the login summary, the scan history, the fixes marked done and the purchase notes. The cookie choice stays, because it belongs to the browser. Other open tabs update too. Log out then opens the empty home page |
| Scans made without a login keep their history as before, until a log out |
| Privacy policy, About and the home page question "Do you store my results?" say that logging out removes the history |
| Tests: the browser test checks that log out empties History on the home page and on the other pages |

### 29 Nov 2026, version 4.1.2

| Change |
|---|
| Bug fix: when a tab with a report stayed open for a few hours, Chrome reloaded it and the scan ran again by itself. Now a scan runs only when someone asks for it (the Scan button, a link or the scan box on another page). A reload, Back or Forward, or Chrome restoring an unloaded tab shows the saved result from this browser. If there is no saved result, the address is filled in and waits for Scan |
| Tests: the browser test reloads the report page and goes Back and Forward, and checks that no new scan starts |

### 29 Nov 2026, version 4.2.0

| Change |
|---|
| Google Consent Mode v2: the Google Ads tag loads on every visit with storage denied (no cookies, no ad ID, only cookieless conversion pings). Accept grants storage. Before, the tag loaded only after Accept, so Google missed most conversions. Privacy page and llms-full.txt updated |
| Own visits: open any page once with `?internal=1` to mark the browser (`?internal=0` clears it). PostHog tags its events `internal=true`, and Google Ads gets no conversions from it |
| PostHog test-account filter (on by default): the internal cohort, `internal=true`, bots (`$virt_is_bot`) and any host other than getaisitescan.com |
| New events: `scan_typing` (first typing in the address box) and `pricing_seen` (pricing section on screen), once per page |
| The /llms-txt and /ai-robots-txt landing pages show an example that matches the ad: a missing llms.txt next to the file we write, and a robots.txt next to what 6 AI bots got. The home page keeps the store example |
| Less jumping (layout shift was 0.32 on phones): the scan line moves its background instead of its position, the footer stays below the screen while a report loads, and a scan link (`?url=`) opens with the short hero |
| Tests: `tests/ui_conversion.py` (consent mode, internal flag, events, landing examples, short hero) |

### 29 Nov 2026, version 4.2.1

| Change |
|---|
| Sales reach Google Ads even when the buyer comes back later: `sync` returns the buyer's real (non-zero, not refunded, last 30 days) Polar orders, and the page sends each one once as a purchase conversion with the Polar order ID as transaction ID. This runs on the return from checkout and when My sites opens. Before, only the return page counted a sale, with the checkout ID |
| Logging out also removes the list of sales already sent |
| Tests: sync returns the sales (account tests); one conversion per order (`ui_conversion.py`) |

### 30 Nov 2026, version 4.2.2

| Change |
|---|
| Wording: the unlock bar and the compare page said Pro covers "10 sites". Pro is 10 reports a month, as on the pricing page. Both now say "10 reports" |
| The "Do you store my results?" answer (home page, its FAQ JSON-LD, the about page and llms-full.txt) now says that reports you buy are saved in your account. Before, it only said that history stays in the browser |

### 2 Dec 2026, version 4.3.0

| Change |
|---|
| Search for Agents check extended after Cloudflare's post "Introducing Search for Agents" (25 Nov 2026). It reads the `agent:endpoint` meta tags (homepage) and the `agent:` front matter (Markdown answer), fetches the advertised endpoint when it is on the same host, and reports found, advertised and QUERY support (`Accept-Query`) |
| An HTML page with only an `Accept-Query` header no longer counts as an endpoint (it passed before) |
| When no endpoint works, the row shows a "Fastest way" link: Cloudflare's Search for Agents setup if the site is already served by Cloudflare, otherwise Cloudflare's add-a-site guide. The check stays optional and out of the score |
| The paid fix guide (step "Optional: agent readiness basics") gets a Search for Agents block when no endpoint is found: the one-switch Cloudflare steps if the site is on Cloudflare, otherwise add-the-site-first steps plus the `agent:` meta tags to paste. So the free row links to Cloudflare and the Full report carries the steps |
| 4 new tests in `tests/test_agentready.py`. `api/agent.py` now reports the same app version as the rest |

### 2 Dec 2026, version 4.3.1

| Change |
|---|
| Tester pass: a link `https://getaisitescan.com/?pass=CODE` gives the full report with no checkout. The tester scans a site, clicks the unlock button and logs in (email code or Google). The report opens, is emailed and is saved in the account, the same as a paid one |
| How it works: the page keeps the code in the browser (`aiSiteScan.pass.v1`). After login it calls `POST /api/account?do=redeem`. The database function `redeem_pass` adds one `single` grant for that user (order ID `pass:<code>:<user>`), then the normal unlock uses it. No Polar order, so no sale email and no Google Ads purchase |
| Limits are in the `passes` table (Supabase): `reports_per_user`, `max_users`, `expires_at`, `revoked_at`. To stop a link, set `revoked_at`. To make a new link, add a row |
| PostHog events: `pass_link_opened`, `pass_redeemed` (status), and `paywall_seen` has `pass: true` |
| Tests: redeem gives credits with no checkout; a full or bad pass is refused (account tests) |

### 2 Dec 2026, version 4.3.2

| Change |
|---|
| Bug fix: a login no longer starts a scan. Before, after a Google login the page scanned the last site kept for a purchase (for example react.dev from an old session). Now the page only shows the saved result of the unlock the visitor was in, and only when that unlock started less than 20 minutes ago |
| Tester link is now `https://getaisitescan.com/?pass=testing`: 50 scans for each tester, 20 testers, ends 1 Jan 2027. The first link (`4gz3zIjCCt5u`) is revoked. The word is easy to guess, so `max_users` is the real limit |
| Tester ticker: a green bar on top of the page shows "Tester access, N of 50 scans used". `me` returns `tester: {total, used}` from the pass grants |
| A logged-in tester never sees the pay dialog: each new scan unlocks by itself and uses 1 scan. The first time, the tester clicks unlock once and logs in |
| Database (`20261202b_pass_scans.sql`): a pass grant gives no free rescan, so the count is exact. The same grant can unlock the same site again (before, this broke the unique rule on `unlocks`) |

### 2 Dec 2026, version 4.3.3

| Change |
|---|
| A tester link that is not valid now says so in a red bar on top of the page ("This tester link is not valid. Ask for a new link. The normal prices apply."). Before, only a short toast showed, and then the prices came with no reason. This happened on 2 Dec: the revoked first link was opened, not `?pass=testing` |
| The redeem answer uses `pass_status` (the page put the HTTP status over `status`, so PostHog showed "200"). The PostHog event `pass_redeemed` now has `result` |
| New browser test `tests/ui_pass.py` (real Chrome, fake accounts): a tester sees no prices and no checkout, the ticker counts 1 and 2 of 50, a reload and a Google login start no scan, a Google login in the middle of an unlock opens the saved result, and a bad link shows the prices |

### 2 Dec 2026, version 4.3.4, cook design pass

| Change |
|---|
| Design pass with the rules of the cook skill (github.com/Leonxlnx/cook): no purple, no eyebrow labels, no numbered counters, no glow, no decorative particles, no pulsing rings, no uppercase labels |
| Purple removed from the old color layer, the mascot antenna and the confetti colors. Purple-tinted card grounds (fix call-out, highlighted plan) are flat `accent-soft` |
| Home: the "AI Site Scan" label above the headline is gone. The five steps (Get in, Read, Understand, Trust, Find more) are cards with icons, not numbers 1 to 5, and the long line above them is gone |
| The scan line and the progress laser are solid bars with no glow. Small section labels are in sentence case |
| Decorative motion removed: confetti (the `burst` function returns at once), the pulse rings on the logo, the scan button and critical chips, the floating and bobbing robot, and the sheen on buttons and the progress bar. Loaders, the scan line, the error shake and row entrances stay |
| Inner pages (`tools/pages.py`): the date and author line moved from above the title to under the lead, in grey |

### 2 Dec 2026, version 4.4.2

| Change |
|---|
| The panel hides test domains (example.com/.org/.net, `*.example`, `*.test`, `*.invalid`, `*.localhost`), the home page demo sites (react.dev, anthropic.com, excalidraw.com) and getaisitescan.com. SQL function `admin_hidden_host`, view `scan_log_visible`, `admin_stats` uses the same rule. The rows stay in `scan_log` |
| Backfill: the 13 fresh scans from 1 Dec 05:03 to 2 Dec 16:50 (Israel time), before live logging, were copied into `scan_log` with `source = 'backfill'`, from the Vercel runtime logs (`scan host=... score=...`), with country from PostHog `scan_done` where it had one, and the user from `reports` for unlocked scans. The daily self-checks of our own site were left out. Cached repeat scans in that time left no record. New column `scan_log.source` ('live' or 'backfill'), shown in the Scans table |
| Migration `20261202d_admin_backfill_hidden.sql` |


### 6 Dec 2026, version 5.0.0, the full report is free

| Change |
|---|
| The paywall is gone. The full report (every fix with code, the agent fix code and the fix guide) is free with a Google login or an email address. The first 3 fixes stay open to everyone |
| One dialog, "Get the full report, free": Continue with Google (every fix opens at once, the guide is emailed and saved in My sites) or Send it to my email (an email with a signed link, valid 30 days, that opens every fix on the site) |
| `/api/email` signs the report link (`signLink`, HMAC-SHA256, no email in the token) and checks it on `GET ?r=`. The form under the fixes uses the same email |
| A logged-in visitor sees every fix of each new scan at once, saved in My sites without another email. Google logins are added to `leads`, so the admin panel lists everyone who asked for a report |
| Removed: Polar checkout, customer portal, order sync, the Polar webhook (`api/polar-webhook.js`), the tester link, prices, the Pro plan, "Receipts and subscription", the Pro nudge, Google Ads purchase and checkout conversions. `account.js` keeps me, report, unlock and save |
| Pages: `/pricing` and `/refund` deleted (redirects to `/` and `/terms`). Home, about, compare, contact, sample, terms and privacy say the report is free. JSON-LD offers, llms.txt, llms-full.txt, index.md, ai/*.json, sitemap and feed updated |
| Self-check: warns when Google login or email is off (was: paywall and Pro) |
| Tests: `test_accounts.js` rewritten (15 tests), `ui_flow.py` rewritten for the gate, the email link and the Google return (16 checks), `ui_conversion.py` updated, `ui_pass.py` removed. All suites pass |
| Why: the Google Ads test (29 Nov to 6 Dec, ₪214) brought 20 free scans and no checkout. Daniel chose to collect emails instead of selling, and to move Vercel back to the free Hobby plan, whose terms do not allow commercial use |

### 3 Dec 2026, version 4.5.0

| Change |
|---|
| New check for pages that sell: "Show the facts AI shoppers compare". It looks for five facts: price (with currency), reviews, return or cancellation terms, warranty, and what an intro price becomes later. A page that sells nothing is never flagged. Not in the score |
| Why: a LinkedIn post Daniel shared about [a16z's agent shopping study](https://a16z.com/welcome-to-the-b2a-economy-how-agents-buy/) (11,307 runs). Read at the source: agents pick mainly on price and reviews, and with equal prices they chose the better return policy in 86% of tests |
| New file `api/_buyer.py`, new field `ai_view.buyer`, new action `buyer`, new missed items `buy_price`, `buy_intro`, `buy_returns`, `buy_reviews`, `buy_warranty`, one new win |
| The fix guide has a new step with a Product or Service JSON-LD template. The "How we test" page explains the check and its source |
| Checked on about 20 live pages. Fixed on the way: Stripe looked like a shop (a product called "Checkout"), and the Allbirds home page did not (its cart is an icon button) |
| Tests: 144 offline tests (new file `tests/test_buyer.py`) |

### 3 Dec 2026, version 4.4.3

| Change |
|---|
| One image count in the whole report. Before, the "what AI missed" list used the engine's count (for example 30 of 38) and the details table used ours (15 of 37, only images with no alt attribute). Now both use our page view: images with no alt attribute plus images with an empty alt, and 1 x 1 pixels are left out. The text says how many of each kind |
| `ai_view.images` has a new field `empty_alt` |
| The engine's "Keyword stuffing detected" line is reworded: "The word 'payment' is 4.2% of the page text. This is normal if it is your main topic. If it is not, use more varied words." The engine flags any word over about 4%, which is a false alarm for a site's own topic. The score is not changed |
| Not a bug: on 2 Dec a report read through a scraping tool showed "Wrap the main page content in a  element". The API sends the `<main>` tag correctly. The scraping tool removed it |
| Housekeeping: the old pull request 9 (PostHog wizard) is closed. The 37 branches of merged pull requests are still on GitHub: Claude's session cannot delete branches. Daniel can delete them on the GitHub Branches page, or turn on "Automatically delete head branches" in the repository settings |
| Tests: 115 offline tests (2 new for the image count) |


### 3 Dec 2026, documentation and sync (no app version)

| Change |
|---|
| Daniel's local folder (`~/Claude/Projects/ai-site-scan`) was at 4.3.0 (commit `88cb80c`, 2 Dec 08:15) with no changes of its own. It is now a copy of `main`. The folder is not a git clone, so it does not update by itself |
| Docs: the offline test count is 115, the roadmap date and version are current, and `06-google-ads.md` has the funnel numbers of 3 Dec |
| Open at the time of this check, released later the same day: pull request 43, "4.5.0: check the facts AI shoppers compare" |

### 2 Dec 2026, version 4.4.1

| Change |
|---|
| The account menu shows "Admin panel" (to `/admin`) only when the logged-in email is daniel.rojansky@gmail.com, on the home page and on every other page (`tools/pages.py`, `assets/site.js`). It is only a shortcut: `/api/admin` still checks the login on the server |
| `tests/ui_flow.py`: the link is hidden for another account and shown for the owner, on the home page and on /about |

### 2 Dec 2026, version 4.4.0, admin panel

| Change |
|---|
| New admin panel at `/admin` (`admin.html` + `api/admin.js`), only for daniel.rojansky@gmail.com: scans per day, unique sites and visitors, failed scans, top sites, countries, latest scans with the logged-in user, emails (leads) with marketing opt-in and an Unsubscribe button, accounts and buyers with plan and credits. CSV export for each table |
| New tables `scan_log` and `leads`, functions `upsert_lead` and `admin_stats` (migration `20261202c_admin_panel.sql`, applied to Supabase before the push) |
| `/api/scan` logs each answer (fresh, cached, 502, 500) with country and a salted IP hash, not the IP. The page sends the login token with the scan, so the log knows logged-in users. Our own server calls are not logged (`X-Internal-Scan: 1`) |
| Report email form: a second, unticked box "Also send me AI readiness tips and offers from AI Site Scan. I can unsubscribe at any time." The email is saved in `leads` with the consent time and text. The email footer says how to unsubscribe when the box was ticked, and keeps "No other emails" when not |
| Privacy page, About, FAQ and llms-full.txt: the scan log (24 months), report emails and tips and offers. The daily self-check deletes `scan_log` rows older than 24 months |
| Tests: `tests/test_admin.js` (10), `tests/test_scanlog.py`, `tests/ui_admin.py`. Existing tests pass (accounts 22, checks 113, ui_flow, ui_pass, ui_conversion) |

### 2 Dec 2026, documentation and sync (no app version)

| Change |
|---|
| Docs: the tester link is in the overview, the architecture ("Tester link"), the operations guide ("Tester links", with the SQL to add, stop and list links) and the roadmap limits |
| The migration `scan_scores_benchmark` was in the database but not in the repo. It is now `supabase/migrations/20261128b_scan_scores_benchmark.sql`. Repo and database have the same 4 migrations |
| Checked on 2 Dec 2026, 11:30: `main` = production on Vercel (4.3.3), all version numbers equal, 4 of 4 migrations applied, link `testing` active (1 tester, 1 scan used) |

### 29 Nov 2026, housekeeping (no app version)

| Change |
|---|
| Google Ads: the 2 paused extra campaigns ("Search test", "Search test #2") were removed. Only "AI Site Scan - Search $100 test" is left |
| Polar: the 100% code `F53KRI8C` (REVIEW100) is limited to 8 uses in total (6 used) and ends 8 Dec 2026. The 2 old 2.5 products are archived; only "Full report" and "Pro" are active |
| PostHog: saved funnel "Google Ads test funnel (from 29 Nov 2026)", starred: ad visit, typed an address, scan done, saw locked fixes, checkout started, purchase |

### 28 to 29 Nov 2026, Google Ads (no app version)

| Change |
|---|
| Google Ads conversion tracking: tag and 4 conversions (purchase, begin checkout, lead form, free scan done), set in Vercel as `GADS_*` |
| Search campaign "AI Site Scan - Search $100 test": campaign total budget ₪295 (about $100), 29 Nov to 7 Dec 2026, built through the Adspirer connector. Details in `06-google-ads.md` |
| A daily read-only check (a scheduled task, 08:36 Israel time) reports spend, clicks, conversions and bad search terms |

## Test results at launch

| Site | Score | Notes |
|---|---|---|
| anthropic.com | 57 | Readable, no JSON-LD, no llms.txt |
| react.dev | 63 | Readable (Next.js SSR), has llms.txt |
| excalidraw.com | 50 | JavaScript-only, critical |
| duet121.com | 45 | JavaScript-only (0 words in HTML), critical |
| nytimes.com | 0 | Blocks all cloud traffic (HTTP 403) |
| nonexistent domain | n/a | 400 "domain could not be found" |
| 169.254.169.254 | n/a | 400, SSRF blocked |

## Test results version 2.0.0 (old engine time to new engine time, same score)

| Site | Score | Time | Notes |
|---|---|---|---|
| bluevine.com | 77 | 6.3 s to 1.1 s | |
| anthropic.com | 57 | 3.2 s to 0.8 s | |
| react.dev | 63 | 4.6 s to 1.2 s | Extra: two H1, heading levels skip |
| excalidraw.com | 50 | 3.9 s to 0.9 s | JavaScript-only, critical |
| stripe.com | 86 | 8.6 s to 2.0 s | 14 of 14 bots, 8 things working |
| paulgraham.com | 35 | 10.2 s to 2.0 s | Little text (not JavaScript), declared sitemap returns 404 |
| duet121.com | 45 | 7.8 s to 1.6 s | JavaScript-only |
| wikipedia.org | 69 | 9.4 s to 4.9 s | 5 bots refused (ClaudeBot and the IP-checked ones) |
| nytimes.com | 0 | 1.2 s to 0.9 s | Blocks all cloud traffic |
| cnn.com | 57 | n/a | HTML is 6.7 MB, all 8 AI bots refused (HTTP 451) |
| amazon.com | 36 | n/a | AWS WAF bot check page detected |
| mozilla.org | 47 | n/a | Bots get 42% of the browser's page (no language header) |
