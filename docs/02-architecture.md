# AI Site Scan: architecture

## Big picture

```
Browser (index.html, one file, no build step)
  |-- GET /api/scan?url=...  -> Python function (api/scan.py)
  |       |  all of these run at the same time:
  |       |-- geo-optimizer-skill async audit (robots, llms.txt, schema, meta, content, ...)
  |       |-- 1 browser request + 14 bot requests (api/_checks.py judges them)
  |       |-- robots.txt, then the sitemap
  |       '-- page analysis: AI view, headings, links, language, JavaScript risk
  |       -> ranked actions + wins + platform scores + JSON response
  |-- GET /api/agent?url=...  -> Python function (api/agent.py), asked after the scan
  |       '-- ~25 requests to the site + DNS over HTTPS; api/_agentready.py judges them -> level + 23 checks
  |-- GET /api/webmcp?url=... -> Node function (api/webmcp.js), asked when the Agent readiness panel opens
  |       '-- headless Chrome with a WebMCP stand-in -> the tools the page registers
  |-- GET /api/shot?url=...  -> Node function (api/shot.js)
  |       '-- headless Chrome (@sparticuz/chromium + puppeteer-core) -> JPEG
  |-- /api/config            -> Node: public settings (paywall, prices, Supabase public key, PostHog)
  |-- Supabase Auth (supabase-js, self-hosted in /vendor): email code or Google -> access token
  |-- /api/account?do=...     -> Node (api/account.js), every call with the user's token
  |       |-- me, report: read grants, unlocks, reports (Supabase, secret key)
  |       |-- checkout: Polar checkout for this user -> polar.sh -> back to /?paid=<plan>
  |       |-- sync: read this user's paid Polar orders (if the webhook is late)
  |       |-- redeem: tester pass (?pass=CODE) -> redeem_pass() gives this user free scans, once
  |       |-- unlock: claim_report() uses a credit or a rescan for the scan on screen
  |       |-- unlock, free mode (the default): saves the report for this user, no credit
  |       '-- save: stores the fix guide, emails it with the guide attached (Resend)
  |-- /api/email               -> Node: free report email + llms.txt, one reminder 2 days later
  '-- localStorage: scan history (last 30), fixes ticked off
      Fix guide (.md): built in the browser from the scan JSON

Polar  -> POST /api/polar-webhook (order.paid gives credits, order.refunded removes them;
          sale email + PostHog purchase once per order)
Vercel cron 05:00 UTC -> /api/cron-selfcheck (score, config flags, database; emails the owner on a problem)
```
Hosting is on Vercel. Accounts, credits and saved reports are in Supabase (Postgres, us-east-1). Payments are on Polar, the merchant of record.

## Files

| File | Role |
|---|---|
| `index.html` | Whole frontend: HTML, CSS and JavaScript in one file |
| `api/scan.py` | Scan API (Python 3.12 on Vercel): handler, rate limit, cache, parallel scan, action ranking |
| `api/_checks.py` | Our checks as pure functions (no network): bot judging, page analysis, findings. The underscore keeps Vercel from making it an endpoint |
| `api/_location.py` | The local-business check as pure functions: does the page say where the business is, and does the business depend on a place? Place lists in Hebrew and English. Imported by `_checks.py` |
| `api/_buyer.py` | The shopping-agent check as pure functions: does the page sell something, and does it show the price, reviews, return terms, warranty and later price? Imported by `_checks.py` |
| `api/agent.py` | Agent readiness API (Python): fetches the files and records, handler, rate limit, cache |
| `api/_agentready.py` | The 23 agent readiness checks and the level rules as pure functions (no network) |
| `api/webmcp.js` | WebMCP API (Node): opens the page in headless Chrome and lists the tools it registers |
| `api/shot.js` | Screenshot API (Node 24), CommonJS handler with dynamic `import()` |
| `api/scan.py` `_benchmark()` | Writes the site address, date and score to Supabase `scan_scores` and reads `score_benchmark(s)`: how many sites (latest score each, 90 days) score lower. Needs `SUPABASE_SECRET_KEY`; fails quietly in about 2 s at most |
| `assets/site.css` | Shared style for the internal pages (pricing, compare, sample, how-we-test, about, contact, legal): the home page's header, title band, cards, tables, scan box and footer |
| `assets/site.js` | Header of the internal pages: account button from `aiSiteScan.me.v1`, History count, menu, table of contents |
| `tools/pages.py` | Builds the shared shell of the internal pages (header, title band, scan box, footer). Run after changing a page |
| `index.md`, `middleware.js` | The home page in Markdown. `middleware.js` (Vercel Routing Middleware, before static files) serves it on / for `Accept: text/markdown` |
| `sample.html` | Public sample report for react.dev |
| `api/agentux.js` | Agent usability API (Node): opens the page in headless Chrome at 1280 x 800 like a browser agent, returns the accessibility tree, the layers that cover the screen, a screenshot and the checks |
| `api/_agentux.js` | `snapshot()` and `motionProbe()` run inside the page; `evaluate()` is pure and turns a snapshot into checks and an A to F grade |
| `api/account.js` | Accounts API: me, report, checkout, unlock, save, sync, portal, redeem (one function for all; started under the Hobby function limit, kept as one on Pro) |
| `api/polar-webhook.js` | Polar webhook: checks the signature, gives or removes credits, sends the sale email and the PostHog purchase once per order |
| `api/config.js` | Public settings for the page. Each feature turns on when its settings exist |
| `api/email.js` | Free report email and the 2-day reminder (Resend). Saves the email in `leads` (with the marketing opt-in, if ticked) |
| `api/cron-selfcheck.js` | Daily self-check (Vercel cron). Also deletes `scan_log` rows older than 24 months |
| `api/admin.js`, `admin.html` | Admin panel: API (owner only) and the page at `/admin` |
| `api/_lib.js`, `api/_db.js` | Shared Node helpers: request reading, rate limit, Polar calls, webhook signature, Resend, PostHog; Supabase client, credits from an order, product IDs |
| `supabase/migrations/` | Tables `grants`, `unlocks`, `reports`, `webhook_events`, `scan_scores`, `passes`, `scan_log`, `leads`, row level security, and the functions `grant_order`, `revoke_order`, `claim_report`, `score_benchmark`, `redeem_pass`, `upsert_lead`, `admin_stats`. 5 files, the same 5 migrations as in the database |
| `vendor/supabase-js-2.119.2.js` | Self-hosted login library, loaded with an integrity hash |
| `tests/test_admin.js`, `tests/test_scanlog.py`, `tests/ui_admin.py` | Admin API and lead tests (fake Supabase), the scan log in `scan.py` (fake Supabase), and the admin page in real Chrome (mocked API) |
| `tests/test_accounts.js`, `tests/ui_flow.py`, `tests/devserver.py` | Account, webhook, email and self-check tests with fakes; browser test of the paid flow and its local server |
| `tests/ui_pass.py`, `tests/ui_flow_fakes.py` | Browser test of the tester link, and the fake Supabase client that the browser tests share |
| `tests/test_checks.py` | Offline tests for `_checks.py` and `_location.py` (`python -m unittest discover -s tests`) |
| `tests/test_buyer.py` | Offline tests for `_buyer.py` and how the report uses it |
| `tests/test_agentready.py` | Offline tests for `_agentready.py` |
| `tests/test_agentux.js`, `tests/fixtures/` | Agent usability tests and the test pages for real Chrome |
| `requirements.txt` | `geo-optimizer-skill[async]==4.28.0` (the async extra adds httpx) |
| `package.json` | `@sparticuz/chromium` 158.0.0, `puppeteer-core` 25.18.1, Node 24.x |
| `vercel.json` | Framework pinned to Other (`null`), function limits, security headers |
| `README.md` | Short repo readme |
| `docs/` | This documentation |

## Scan API: `GET /api/scan?url=<address>`

### Request handling (in order)

1. Read `url`. Empty or longer than 2048 characters: 400.
2. Add `https://` if no scheme. Host must have a dot: else 400.
3. SSRF check with the engine's `validate_public_url` (public IPs only, DNS resolved once). Unknown domain: 400 "This domain could not be found". Private or metadata address: 400 "URL not allowed".
4. Cache: same URL within 10 minutes returns the cached result with `cached: true` and `cached_age_s`. `fresh=1` skips the cache. Every Rescan in the page sends it, so a rescan after a fix never shows an old answer.
5. Rate limit: 10 scans per IP per 10 minutes, per function instance. Over the limit: 429 with `Retry-After`.
6. Run `scan(url)`. Site unreachable for both the engine and the page fetch: 502 with a clear message. Scan longer than 50 s: 502 "took too long". Any other error: 500, logged to stderr. The handler never crashes the function. One log line per scan: host, score, times.

### `scan(url)`: how it is fast

`scan_async` starts two tasks at once and waits for both (50 s limit):
1. **Engine:** `run_full_audit_async(url, load_plugins=False)`. It fetches the homepage and 7 site files in parallel. If the async engine fails for any reason, the one-by-one `run_full_audit` runs instead.
2. **`inspect_site`:** one browser request (10 MB max, one quiet retry on 429/5xx), 14 bot requests (at most 6 at a time), robots.txt and then the sitemap. The page analysis runs in a thread while the bots are still answering.

All requests use the engine's `fetch_url_async`: public addresses only, DNS pinned, every redirect checked, size capped, no retry with backoff (the old fetcher retried 429/5xx up to 3 times, which made blocked sites slow).

**Engine hook:** the engine's own CDN check requests 6 bots one by one (the slowest part). While a scan runs, `audit_cdn_ai_crawler` inside the engine module is replaced by `_cdn_check_from_probes`, which returns the result built from our parallel probes with the same rules and the same fields. A `ContextVar` carries the per-scan result, so concurrent scans do not mix. Outside a scan the original function runs. Result: identical scores, no duplicate requests.

Measured on 8 sites: scores identical, scan time 0.8 to 4.9 s (before: 3.2 to 10.2 s). Example: bluevine.com 6.3 s to 1.1 s.

### Response fields (main ones)

| Field | Meaning |
|---|---|
| `app_version` | Version of this app (also in the page footer) |
| `url`, `scanned_at` (UTC), `duration_ms`, `timings`, `cached` | Basics |
| `score`, `band` | Engine score 0 to 100 and band name |
| `error` | Engine error (for example "HTTP 403"), else null |
| `categories[]` | `key`, `label`, `score`, `max` for 9 areas |
| `penalty` | Negative points from the engine |
| `actions[]` | `category`, `label`, `priority`, `gain`, `items[]` (the steps), `source` (`engine` or `extra`), ranked. The `location` action also has `lead` (what is wrong, one sentence) and `note` (why it was flagged) |
| `wins[]` | Plain sentences about what already works |
| `missed` | What the AI agent missed: `items[]` (`stage`, `impact`, `title`, `detail`, `fix` = the action category that holds the how-to, `hint` = a one-line how-to for items that may have no action), `optional[]` (unproven conventions, not counted), `stages[]` (journey step with `status` ok, warn, fail or skipped), `count`, `potential` (score if every engine gain is earned, at most 100), `usable` (false if the page could not be read) |
| `platforms[]` | ChatGPT, Perplexity, Google AI: `score`, `strengths`, `tips` (from the engine) |
| `trust` | Trust grade and 5 layers with found and missing signals (from the engine) |
| `ai_view` | See below |
| `audit` | Full raw engine output (large) |
| `engine` | Name, version, repo |

### AI view (`ai_view`)

- The page is fetched with a normal Chrome user agent and decoded the way a browser would (header charset, meta charset, then a guess).
- Parse with BeautifulSoup + lxml. Read title, meta description, Open Graph, `lang`, canonical, JSON-LD types (and the count of invalid blocks), meta robots.
- Convert the `<body>` to Markdown-like text. Drop script, style, svg, iframe and hidden elements. Keep headings, links `[text](href)`, lists, tables, `**bold**`, code blocks, images as `[image: alt]` or `[image: no alt text]`, and form controls as `[button: ...]`. Limit: 40,000 characters.
- Count visible words (no script, style, template, noscript). Detect empty SPA roots and "enable JavaScript" messages.
- **JavaScript risk:** high if there is a "needs JavaScript" message, an empty SPA root with fewer than 200 words, or fewer than 50 words together with a script bundle and no real content. If there are fewer than 50 words but no script, or the page has an H1 or a full paragraph, the page is "thin" (little text, `thin: true`), not JavaScript-dependent. Medium below 120 words, else low.
- Also: headings summary, link and image counts, language check, response time, compression, `browser_challenge`, sitemap result, and `bot_access` (see below).
- Also: `location` (where the page says the business is, see the next section).

### Bot probes

14 bots in 3 roles: training (GPTBot, ClaudeBot, CCBot, meta-externalagent), AI search (OAI-SearchBot, Claude-SearchBot, PerplexityBot, Googlebot, Bingbot, Applebot, Amazonbot) and on request (ChatGPT-User, Claude-User, Perplexity-User). The first 8 (OpenAI, Anthropic, Perplexity) are "core". Each bot gets a verdict:
- `ok`: HTTP 200 and a page of a similar size to the browser's.
- `blocked`: HTTP 403, 429, 451 or 503 (or any error status the browser did not get), or a page under 30% of the browser's size (same rule as the engine).
- `challenge`: a bot check page (Cloudflare, Incapsula, PerimeterX and others).
- `error`: no answer. `different`: HTTP 200 but under 70% or over 150% of the browser's size.

The browser request itself is checked too: a bot check page there (for example AWS WAF, HTTP 202) means the whole scan was blocked.

### Where is the business (`ai_view.location`)

Built in `api/_location.py` while the page is parsed, before scripts are removed. An AI tool that reads the page as text cannot place a business that never says where it is, so it may skip it for local questions or put it in the wrong area. Three groups of facts:
- **`local`**: does the business depend on a place or a delivery area? Points: local business structured data 3, opening hours 2, a place to visit (branch, appointment, reservation) 1, delivery or pickup 1, phone number 1, online shop (cart words) 1, map 1. `strong` = local business data, or opening hours with 3 points, or 5 points. `likely` = 3 points. Otherwise `none`: the page is never flagged (software, media, documentation).
- **`visible`**: what the page text says. `status` is `ok` (a street address, PO box, postal code, "Address:" label with a value, `<address>` block, "located in" phrase, or a known place in the title, headings, header or footer), `area` (only a country or a delivery area such as "all over Israel"), `mention` (a place in passing, or only a map), `hidden` (nothing visible, but the structured data has an address) or `none`.
- **`schema`**: the business as the JSON-LD tells it (type, name, address, `geo` ok, empty or none, `areaServed`, phone, hours). A `Person` is ignored. `OnlineStore` is not a local type.

Severity (`location_impact`): strong and status `none` or `hidden` is **critical**; likely and `none` or `hidden` is **high**; strong and `area` or `mention` is **medium**; everything else is not flagged. The check is not in the score. It also adds the optional extra "empty map pin" (`geo_empty`, low) and a win ("The page says where the business is").

### Facts AI shoppers compare (`ai_view.buyer`)

Built in `api/_buyer.py` from the visible text, the JSON-LD, microdata and product meta tags. Source for the choice of facts: [a16z and The Prompting Company](https://a16z.com/welcome-to-the-b2a-economy-how-agents-buy/), 11,307 agent tests, 22 Oct to 8 Nov 2026.
- **`kind`**: `product` (one item for sale), `shop` (several products, or a cart and a price), `service` (Service or software data, or a recurring price with plans or sign-up links) or null (sells nothing: never flagged). Articles, job ads and free tools are null. "Checkout" alone is not a sign of a shop (Stripe Checkout).
- **`price`** (in the text, in the data, currency), **`reviews`** (text, data), **`returns`** (`terms` in the text, `data`, `link` only, or `none`), **`warranty`**, **`intro`** (an intro price with no later price on the page, else null). Related products and review subjects in the JSON-LD are ignored on a product page.

`buyer_gaps` turns the facts into gaps. Highest impact: no price on a product page is **high**. No return policy, no reviews on a product page, a price only in hidden code and an unknown later price are **medium**. The rest is low. Warranty is asked only on a page for one product that is not software or a subscription. Skipped when the page has almost no text without JavaScript. Not in the score. Return, review and warranty wording is recognised in English and Hebrew only (`wording`). On a page in another language only the price notes are shown, because "not found" would prove nothing.

### What the AI agent missed (`build_missed`)

Built in `api/_checks.py` from the same data as the actions, told from the agent's side. Only measured facts are listed. Each item has a stage, an impact (critical, high, medium, low), a title in the agent's voice ("Could not tell who you are") and a plain detail.
- **Get in:** page not found, server error or bot check page (then nothing else is listed, `usable` is false), AI crawlers refused, robots.txt blocks, long crawl delay, noindex or noai, slow server, huge page.
- **Read:** almost empty page (JavaScript) or very little text, text blocked by `data-nosnippet`, images without alt text, video without captions, cookie notice first, bots get a different page.
- **Understand:** no title, summary or H1, no sections, little text, no or broken or incomplete structured data (Organization, WebSite, FAQ), no canonical, language missing or wrong, no preview tags, different brand names, no numbers, key facts too late, **could not tell where the business is** (local businesses only, critical when nothing says where), empty map pin.
- **Trust:** no author (articles only), no date, no official profile links, no contact details, no About link, plain HTTP. On pages that sell: no price, reviews, return terms or warranty, unknown price after an intro offer.
- **Find more:** links that are not real links, sitemap missing, broken or not listed, nofollow.
- **Optional (listed apart, never counted):** llms.txt, news feed, AI files, Content Signals (a `Content-Signal` line in robots.txt). They are new, unproven conventions.

The stage status is `fail` if any critical or high item is in it, `warn` for medium or low, `ok` for none. Google, Bing and Apple bots are never counted as missed (many sites refuse imitations of them on purpose). `potential` is the score plus every engine gain, at most 100.
### Actions (`build_actions`)

Own checks first, then the engine's recommendations by category, then more own checks:
- `status`: page not found (404, 410), server error (5xx), soft 404 (HTTP 200 with a "not found" title).
- `access`: the site blocked the scan (critical); or core AI bots refused: critical from 4 of 8, else high. Googlebot, Bingbot and Applebot are not reported as a problem (many sites refuse imitations of them on purpose). The bot cards show them.
- `rendering` (critical or high) or `thin` (high); `structure` (no `<main>`, low).
- Engine categories: `gain` = category max minus category score. Priority: high if gain 8 or more, medium if 3 to 7, low otherwise. Critical if the text mentions noindex or noai. The engine's "blockers" category is high. Clean-up: remove `[G-XXX]` codes and warning emoji, replace CLI hints with plain text, remove long dashes, drop duplicates of our own checks (JavaScript items, the CDN block note, "no Sitemap: directive").
- Extra checks (no score, `source: "extra"`): `bot_content` (bots get a different page), `performance` (median answer time, HTML size, no compression), `language` (text script does not match `lang`), `headings` (empty H1, several H1, skipped levels), `links` (vague or empty links), `title_desc` (too long, or description too short), `crawl` (nofollow), `cookie` (a cookie banner is the first text), `sitemap` (declared but broken, or not declared), `trust` (page served over HTTP), `location` (a local business whose page text does not say where it is: critical, high or medium, see above), `buyer` (a page that sells without the facts AI shoppers compare: high, medium or low, see above).
- Sort: critical, high, medium, low. Inside one priority the `location` fix goes first, then the biggest gain.

## Agent readiness API: `GET /api/agent?url=<address>`

A separate function, so the main scan stays fast. The page asks for it right after the scan and shows the answer in the closed Details panel **Agent readiness**. It tests the public standards that isitagentready.com (Cloudflare) tests. We do not call that site. The rules come from its public documentation and our results were compared with its website on four real sites. The code is our own.

### Request handling

1. Same address checks as the scan (empty or over 2048 characters: 400, `https://` added, public addresses only).
2. Cache: 10 minutes per address. `fresh=1` skips it (every Rescan sends it). Rate limit: 20 per IP per 10 minutes per function instance (`AGENT_RATE_MAX`). Over the limit: 429 with `Retry-After`.
3. `gather` in `agent.py` asks in two waves, 6 requests at a time, all through the engine's `fetch_url_async` (public addresses only, DNS pinned, every redirect checked, size capped). Wave one: the 19 paths in the table, the homepage a second time with `Accept: text/markdown`, and 5 DNS lookups over HTTPS (Cloudflare first, then Google). Wave two, only when needed: the sitemap that robots.txt names, the second ARD path, the Poppy issuer file and the homepage scripts (to read WebMCP code). About 25 requests reach the site.
4. The check stops at 28 s (the function limit is 40 s). `evaluate` in `_agentready.py` turns the answers into the result. A broken answer makes one row "unable". It never crashes the function.

### The 23 checks

12 are scored for the level and the count (scored). The others are optional: they show in the panel with an "optional" tag and never lower the count. The five commerce rows are informational.

| Group | Check | Where we look | Passes when |
|---|---|---|---|
| Discoverability | robots.txt | `/robots.txt` | It answers 200 with at least one rule group |
| | Sitemap | the sitemap that robots.txt names, else `/sitemap.xml` | It is a valid sitemap. The note says whether robots.txt lists it |
| | Link headers | the `Link` header of the homepage | It has a registered relation: `api-catalog`, `service-desc`, `service-doc`, `describedby`, or `alternate` without `hreflang` |
| | DNS-AID | SVCB records under `_index._agents`, `_a2a._agents` and `_mcp._agents` of the domain (DNS over HTTPS) | A valid SVCB record exists. The note says whether DNSSEC was confirmed. A failed lookup is "unable" |
| Content for agents | Markdown negotiation | the homepage with `Accept: text/markdown` | It answers `Content-Type: text/markdown` |
| | Search for Agents (optional) | `/.well-known/search?q=ai`, and the endpoint named by `agent:endpoint` in the homepage meta tags or the Markdown front matter (same host only, `{query}` replaced by `ai`) | An endpoint answers Markdown (or a non-HTML answer with `Accept-Query`). The note says whether a page advertises it and whether it accepts QUERY. When none works the row carries a `cta`: Cloudflare Search for Agents setup (site already on Cloudflare, read from the `server` or `cf-ray` header) or Cloudflare's add-a-site guide |
| Bot access control | AI bot rules | robots.txt | It names AI crawlers (20 known names), or its `*` group sets rules for all crawlers |
| | Content Signals | robots.txt | A `Content-Signal` line with values (`ai-train`, `search`, `ai-input`) |
| | Web Bot Auth (optional) | `/.well-known/http-message-signatures-directory` | It lists public keys |
| APIs, auth, MCP and skills | API catalog | `/.well-known/api-catalog` | A valid linkset (RFC 9727) with at least one API |
| | OAuth and OIDC discovery (optional) | `/.well-known/openid-configuration`, then `/.well-known/oauth-authorization-server` | Valid metadata with an `issuer` |
| | OAuth Protected Resource (optional) | `/.well-known/oauth-protected-resource` | Valid metadata (RFC 9728) with a `resource` |
| | Auth.md (optional) | `/auth.md` | The file exists |
| | MCP Server Card | `/.well-known/mcp/server-card.json` | A card with a name, a version and an endpoint. Two real shapes are accepted |
| | A2A Agent Card (optional) | `/.well-known/agent-card.json` | A card with a name and skills |
| | Agent Skills index | `/.well-known/agent-skills/index.json` | Skills are listed, each with a type, a URL and a sha256 digest |
| | WebMCP | the homepage code, then the page run in a real browser | The page registers tools through `document.modelContext` or `navigator.modelContext`, or has forms with a `toolname` attribute |
| | ARD | `/.well-known/ai-catalog.json` (and the alternate path it names) | A catalog with entries |
| | Poppy (optional) | `/.well-known/poppy.json` | Discovery is found. The note says whether the issuer was verified or no session interfaces are declared |
| Commerce (all optional) | x402 | `/.well-known/x402`, an HTTP 402 answer, or a `_x402` DNS record | A manifest or payment terms |
| | MPP | `/openapi.json` | Operations with `x-payment-info` |
| | UCP | `/.well-known/ucp` | Valid metadata with a `protocol_version` |
| | ACP | `/.well-known/acp.json` | Valid metadata with a protocol version |

Status of a row: `pass`, `fail`, `neutral` (an optional check that is missing, so not a failure) or `unable` (blocked, timed out or the DNS lookup failed; left out of the count).

### Levels

The level is the highest step whose conditions are met, counting from 1 without gaps.

| Level | Name | Needs |
|---|---|---|
| 0 | Not Ready | |
| 1 | Basic Web Presence | two of robots.txt, a sitemap and Link headers |
| 2 | Bot-Aware | AI bot rules and Content Signals in robots.txt |
| 3 | Agent-Readable | Markdown negotiation |
| 4 | Agent-Integrated | one of MCP server card, A2A agent card, Agent Skills index or API catalog |
| 5 | Agent-Native | MCP server card, Agent Skills index and API catalog together, or Web Bot Auth together with OAuth, OIDC or Auth.md metadata |

### Response fields

| Field | Meaning |
|---|---|
| `level`, `level_name`, `next` | The level and what the next one needs (`next` is null at level 5) |
| `passed`, `scored`, `percent`, `unable` | Scored checks passed out of the scored checks that could be read |
| `groups[]` | Five groups with their counts |
| `checks[]` | 23 rows: `id`, `group`, `label`, `profile`, `scored`, `status`, `message`, `evidence[]` (what we asked and what came back), `why`, `fix`, `spec` (link to the standard). `webMcp` has `browser: true` when a real browser can still change its result |
| `reachable` | False when the site answered none of the requests |
| `is_commerce`, `shop_signals` | Whether the homepage looks like an online shop. It only changes the wording of the payment rows |
| `app_version`, `url`, `scanned_at`, `duration_ms` | Basics |

## WebMCP API: `GET /api/webmcp?url=<address>`

WebMCP lets a page offer actions to a browser agent as tools. A page registers them by running its JavaScript, so reading files cannot see them. This function opens the page in headless Chrome (same packages as the screenshot function). Real browsers do not offer the WebMCP API yet, so a small script is installed before the page runs. It provides `document.modelContext` and `navigator.modelContext`, answers like the real API, records every `registerTool` and `provideContext` call and sends each tool out of the page at once through a binding (`__webmcpReport`). Forms with a `toolname` attribute count too.

- Same protection as the screenshot function: public addresses only, private redirects and subresources blocked, no media or websockets.
- Every wait is bounded, so the function answers in JSON before the 40 s limit: the first answer from the page 12 s, then the network-idle wait 6 s, a 1.5 s pause, reading the forms 4 s. A watchdog at 30 s answers with what it has and stops Chrome.
- Tools are sent out the moment they are registered, so a heavy page that freezes its main thread afterwards (vercel.com does in our small Chrome on Vercel) still reports them. If the page never lets us read it and no tool came out, the answer has `partial: true` and the page shows the row as "unable".
- Answer: `toolCount`, `tools[]` (`name`, `title`, `description`, `hasSchema`, at most 50), `detectionMethod` (`imperative_api`, `declarative_html`, `both` or null), `via` and, when the page could not be read, `partial`. A complete answer has `Cache-Control: public, max-age=300, s-maxage=600`. A partial one is not cached.
- The page calls it once, when the Agent readiness panel opens and only if the row says `browser: true` (the static reading of the homepage did not find tools). The row shows "Checking in a real browser..." and then the browser result, and the counts are updated.

## Agent usability API: `GET /api/agentux?url=<address>`

Three kinds of AI visit a site. Search crawlers are the Scan API. This API covers the other two: agents that read the page (accessibility tree: Claude in Chrome, Perplexity Comet, ChatGPT agent) and agents that look at the screen (screenshots: ChatGPT agent, Gemini in Chrome).

- One Chrome visit, 1280 x 800, same public-address guard and request filter as `shot.js` (images allowed, media blocked). Waits: 12 s first answer, 6 s network idle, 1.2 s settle, each page read capped at 6 s, watchdog 33 s, function limit 40 s, 2 GB.
- `snapshot()` reads buttons, links and fields with their accessible names, same-name buttons, generic link text, labels and autocomplete, pointer-cursor boxes that are not controls, fixed layers over the screen (cookie, newsletter, chat, gate), search forms, #/ links, Product JSON-LD, price and stock text, and the first 32 lines of the tree plus up to 8 problem lines.
- `motionProbe()` runs twice, 2.5 s apart, to find sliders that change by themselves.
- Answer: `{grade, percent, passed, scored, is_shop, checks[{id, step, label, status, message, why, fix, data}], tree, overlays, viewport, counts, status, blocked, screenshot (JPEG data URL), checked_at}`. Cached at the edge for 10 minutes unless the site blocked us.
- 10 base checks plus 4 shop checks when the page sells something. Pass 1, warn 0.5, n/a left out. A 90%+, B 75%+, C 60%+, D 40%+, F below. Not part of the 0 to 100 score. Rules in full: `/how-we-test`.
- The page shows it as the "How AI sees this page" card with three tabs; the history keeps it without the screenshot. The fix guide adds the step "AI agents: make the page usable" with code built from `data`.

## Screenshot API: `GET /api/shot?url=<address>`

- Checks the host resolves only to public IPs (own `isPrivateIp` for IPv4 and IPv6). Else 400.
- Starts headless Chrome from `@sparticuz/chromium` (or `CHROME_PATH` for local tests).
- Request interception: blocks private addresses (also on redirects and subresources), media, websockets and event streams.
- Waits for `networkidle2` (20 s max), plus 0.8 s, then takes a 1280 x 1600 JPEG (quality 70).
- Response header `Cache-Control: public, max-age=300, s-maxage=600`, so the Vercel edge caches each image for 10 minutes.
- Error: 502 JSON with the error message.

## Frontend (`index.html`)

- Views: **Scan**, **History** and **My sites** (tabs in the sticky top bar; My sites shows as Log in when logged out). The brand name returns to the home screen. Clicking the active **Scan** tab scrolls to the address bar and selects the address.
- **One scan button.** The address bar button starts every scan. If the address is the same site as the report on screen it says **Rescan** (with a refresh icon, and a fresh scan is requested); for any other address it says **Scan**. It changes while you type. A one-line hint under the bar explains the two cases. There is no separate New scan button and no second Rescan button. After all fixes are ticked, a banner offers **Rescan now** and the bar button pulses.
- Scan flow: form, example chips, then a short scan screen (page mock with a laser line, mascot, one funny status line, progress bar), then the report.
- **Layout (v4):** one centered column. Order of the report: a dark verdict band with the score ring and the benchmark; a tile per AI platform; a "points to gain" card; the "How AI sees this page" card (three tabs: read, look, crawl, plus the agent usability checks); the AI journey (five steps, each a filter); "What AI gets wrong, worst first" (one list of issues, each once: what the AI saw, why it matters, the steps; a tick box marks it done; locked fixes show a blurred code preview); then closed Details panels (AI bots, Agent readiness, Key facts, Score breakdown). A bar at the bottom shows the locked fixes and the points to gain.
- Logged in, the header shows an account chip with a menu (email, plan, sites unlocked, My sites, receipts, upgrade, log out). The internal pages read the same login summary from `aiSiteScan.me.v1`. Log out removes the history, the ticked fixes and the purchase notes from this browser.
- **Joining the lists:** an issue is an action (the how-to, points, priority). The report adds the agent-voice items of `missed` whose `fix` equals the action category as "What the AI saw", and raises the severity to the worst of the two. A missed item with no action becomes its own row and uses its `hint`. Reports saved before 2.3.0 have no `fix`, so the page maps them with the same table (`FIX_FOR`).
- **Agent readiness panel (v2.4):** after the scan the page calls `/api/agent` in the background (with `fresh=1` after a Rescan). The header teaser reads "Level N of 5 · X of Y checks". Opened, it shows the level, a five-step bar, what the next level needs and the rows in five groups. A row opens to show what we asked, why it matters, how to fix it and a link to the standard. When the WebMCP row has `browser: true`, opening the panel calls `/api/webmcp` once and updates that row and the counts. The result is saved with the scan in the history, so an old report opens with no new request. If the check fails the panel says so and offers Try again.
- Motion: score count-up, smooth open and close, confetti only for a score of 80 or more with no critical issue, mascot mood and eyes. All of it is switched off for visitors who ask for reduced motion.
- **Location:** a critical `location` issue changes the verdict ("AI can't tell where the business is") and removes the confetti. It is also the first row, and it opens by itself.
- Ticked fixes are stored in `localStorage` key `aiSiteScan.done.v1` per site and reset on a fresh scan.
- `?url=` in the address runs a scan on load when the page was opened by a link or the scan box of another page (Share link uses this). A reload, Back/Forward or a tab Chrome restored (`performance` navigation type `reload` or `back_forward`, or `document.wasDiscarded`) opens the saved result from History instead; with no saved result the address is filled in and waits for Scan.
- Other URL parameters: `?view=history`, `?view=receipts` (Polar customer portal), `?logout=1`, `?paid=` and `?checkout_id=` (return from Polar), `?buy=`. Each is removed from the address once handled.
- History: `localStorage` key `aiSiteScan.history.v1`, max 30 entries. Each entry stores the scan JSON without the large raw `audit` (only the robots lists are kept). The agent readiness result (about 13 KB) is added to the entry when it arrives. If storage is full, the oldest entries are dropped.
- Times are shown in 24-hour format (`en-GB`).

### Fix guide generator (`buildFixGuide`)

Runs in the browser. It builds a Markdown file `ai-fix-guide-<host>.md` with:
1. Score and verdict.
2. How to use, plus a ready prompt for an AI coding tool (rules: no invented facts, replace TODO, show diffs).
3. Summary table of all fixes.
4. Steps, only for problems that were found:
   - Let AI crawlers reach the site (CDN and WAF steps, curl check).
   - Put content in the HTML (Next.js, Nuxt or generic advice, based on the detected framework).
   - JSON-LD Organization + WebSite, filled with name, URL, description and language. Adds `sameAs` and `contactPoint` only when the scan asks for them.
   - Say where your business is (comes first when found): a visible address block, a one-sentence template in the page language (Hebrew or English), title and heading advice, LocalBusiness JSON-LD filled from the site's own structured data, and a Google Business Profile note.
   - Show the facts AI shoppers compare: the missing facts as a list, and a Product or Service JSON-LD template with Offer, return policy, warranty and rating. Every value is a TODO.
   - `/llms.txt` template with the site's own internal links (from the AI view).
   - Head tags: canonical, viewport, Open Graph, description, RSS, modified time, author, `lang`.
   - robots.txt and sitemap with AI bots, plus the "search yes, training no" option and any sitemap findings.
   - Content structure (including heading findings), smaller improvements, optional agent readiness basics (Content Signals, a Link header and Markdown for agents, only when the Agent readiness result is loaded and the check failed; and a Search for Agents block when no search endpoint was found, with the Cloudflare steps for a site on Cloudflare or the add-the-site steps and `agent:` meta tags for one that is not), optional AI discovery files, and other findings with their "why".
5. Full findings list and "after you deploy" steps.

## Free full report (v4.6, the default)

Paid plans are off unless `PAYMENTS=on`. Three helpers in `api/_db.js` decide: `paymentsWanted()` (the setting), `paymentsOn()` (setting, database and product) and `freeOn()` (database, and payments off). `/api/config` sends `free_report` and `paywall`; the page has `freeOn()`, `payOn()` and `gateOn()`.

1. Logged out: the first 3 fixes are open. The others show "Log in to open, free". The bottom bar and the buttons say the same. No price is in the page text.
2. The button opens the same dialog as before with only the login (`openFree`). After the login `freeUnlock` calls `unlock`, then `save`. It also sends the Google Ads "lead" conversion.
3. `unlock` in free mode (`freeClaim` in `account.js`): finds or inserts the `reports` row for this user, site and scan result. `FREE_REPORTS_PER_DAY` limits new rows.
4. `save` emails the report once per site per day in free mode. A result opened from History, or after a reload, is saved with no email.
5. Logged in: every scan opens by itself (`autoFree`), with no dialog and no toast.
6. `me` has `free: true`. My sites shows every site with a saved report as "Full report".
7. PostHog: `paywall_seen` (with `free: true`), `report_unlocked` (`plan: free`, `auto`), `full_report_opened`, `guide_downloaded` (`from`), `guide_copied`. The lead email links to `/?url=...&full=1`, which opens the login dialog after the scan.

### The report page (`#viewReport`)

"Open the full report" shows the fix guide as a page, for the scan on screen (`openFull`) or a saved report (`openReport`). `mdHtml` is a small Markdown reader for our own guide (headings, lists, tables, code blocks, bold, code, links). All text is escaped first, so code from the guide stays text. The page has a contents list from the `##` headings, a number badge on each step, a Copy button on each code block, "Download Markdown", "Copy for a coding agent" and Print (print styles hide the header and the buttons). The old plain-text dialog (`#guideDlg`) is gone.

## Tester link (`?pass=CODE`)

Tester links work only with `PAYMENTS=on`. While the full report is free, the tester bar is hidden and no pass is redeemed.


A tester link gives the full report with no checkout. The rest of the page works the same.

1. The page reads `?pass=CODE`, keeps the code in the browser (`localStorage`, key `aiSiteScan.pass.v1`) and removes it from the address. A green bar (`#tbar`) shows "Tester access".
2. The tester scans a site and clicks the unlock button. The dialog shows no prices, only the login (email code or Google).
3. After login the page calls `POST /api/account?do=redeem {code}`. The database function `redeem_pass(user, code)` adds one grant for this user: plan `single`, `reports_total` = the pass's `reports_per_user`, order ID `pass:<code>:<user>`. A repeat does nothing. Answers in `pass_status`: `ok`, `already`, `invalid`, `expired`, `full`.
4. The normal `unlock` then uses 1 scan. `save` stores the report and emails it.
5. After the first login, each new scan unlocks by itself (`afterRender`), so the tester does not see the dialog again.
6. `me` returns `tester: {total, used}` (the sum of the user's pass grants). The bar shows "N of 50 scans used".

Rules:
- A pass grant gives no free rescan (`claim_report` sets `rescans_left` to 0 for it), so each new scan result uses 1 scan and the count is exact. The same result opened again uses nothing.
- No Polar order is made. So there is no sale email, no PostHog purchase and no Google Ads purchase.
- A link that is not valid, expired or full: the page removes the code, shows a red bar with the reason, and the normal prices apply.
- A login never starts a scan. After a Google login the page only reopens the saved result of the unlock the visitor was in, and only when that unlock started less than 20 minutes ago (`aiSiteScan.pending.v1` has a time).
- Table `passes`: `code` (6 to 40 letters or digits), `label`, `reports_per_user` (1 to 50), `max_users`, `expires_at`, `revoked_at`. Row security is on with no policies, so only the server reads it.
- PostHog events: `pass_link_opened`, `pass_redeemed` (`result`), and `paywall_seen` with `pass: true`.

## Admin panel (`/admin`)

The owner's view of scans, sites and emails, to see usage and to find customers to contact.

**Access.** The page `admin.html` holds no data. It loads the Supabase login of the home page (same browser storage) and calls `/api/admin` with the access token. `api/admin.js` checks the token with Supabase and allows only the confirmed email `daniel.rojansky@gmail.com` (constant `ADMIN_EMAIL` in the file). Not logged in: 401, the page links to the login. Any other account: 403, no data. The page has `noindex` (meta and `X-Robots-Tag`) and is not in the sitemap or robots.txt.

**What is logged.**
- `scan_log`: one row per answer of `/api/scan` (200 fresh, 200 from the 10-minute cache, 502, 500). Columns: time, site (no `www.`), URL, status, score, cached, fresh (rescan), country (`x-vercel-ip-country`), visitor (first 16 hex of SHA-256 of salt + IP; salt is `LOG_SALT` or the Supabase secret key; the IP is not stored), user ID (when the page sends the login token; checked with Supabase), duration. Bad input (400) and rate-limited (429) requests are not logged. Our own server calls (`fetchScan` in `_lib.js` sends `X-Internal-Scan: 1`: report email, daily self-check) are not logged. The write runs in a thread; the handler waits for it at most 1.5 s after the answer, and a failure never changes the answer.
- `leads`: one row per email and site, from `POST /api/email` after the email is sent. Score, reminder, country, request count, first and last time. `marketing` is true only when the visitor ticked "Also send me AI readiness tips and offers from AI Site Scan. I can unsubscribe at any time." `marketing_at` and `consent_text` (the server's own copy of the box text, not text from the request) are the proof of opt-in. A later request without the tick keeps an earlier consent. Unsubscribe (button in the panel) sets `marketing` false and `unsubscribed_at`.
- Accounts and buyers come from Supabase Auth and `grants` / `reports` (no new table).

**Hidden sites.** The panel leaves out test domains (example.com/.org/.net, `*.example`, `*.test`, `*.invalid`, `*.localhost`), the home page demo sites (react.dev, anthropic.com, excalidraw.com) and getaisitescan.com: SQL function `admin_hidden_host(host)`, used by the view `scan_log_visible` (the `scans` action) and by `admin_stats`. To change the list, replace that function. The rows stay in `scan_log`.

**Backfill.** Rows with `source = 'backfill'` were copied on 2 Dec 2026 from the Vercel runtime logs and PostHog, for fresh scans from 1 Dec 05:03 (Israel) until live logging started at 21:15.

**API** (`/api/admin?do=`): `stats` (SQL function `admin_stats(days)`: totals, scans per day in Israel days, top 100 sites, countries), `scans` (latest 1000, optional `host` filter, with the user's email), `leads` (5000), `users` (plan: pro, single, tester, refunded or free; orders, credits, reports, sites), `POST unsubscribe {email}`.

**Page.** Period (1 to 365 days), tabs Overview, Sites, Scans, Emails (leads), Accounts and buyers. Tables sort by column and filter; each has a CSV export (UTF-8 with BOM, for Excel). "Marketing OK only" filters the leads you may email.

**Marketing rule.** Israel's anti-spam law (Communications Law, section 30A) needs prior opt-in for advertising email, with an exception for existing customers (with an easy opt-out). Email only the "Marketing OK" leads and buyers, with a working reply address and an unsubscribe line. Emails sent before 4.4.0 were not saved, and that form promised "No other emails".

## Security

- SSRF protection in every function (DNS resolved once, private ranges blocked, redirects checked). The Python functions use the engine's client, the Node functions have their own check.
- Scan history lives in the browser. The server keeps accounts, reports, the scan log and report emails (see "Admin panel" and the privacy page). Only the server (secret key) reads `scan_log` and `leads`: row security is on with no policies.
- Security headers: `X-Content-Type-Options: nosniff`, `Referrer-Policy`.
- All values shown in the page are HTML-escaped. Links are created only for `http(s)` URLs.
- Public with no login. Abuse control is the basic in-memory rate limit (see the roadmap).
