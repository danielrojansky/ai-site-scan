# AI Site Scan: overview

Last updated: 3 Dec 2026, 14:33 (Asia/Jerusalem). App version 4.5.0
Owner: Daniel Rojansky

## What it is

AI Site Scan is a web app. You enter a website address. The app tells you how well AI tools (ChatGPT, Claude, Perplexity, Google AI Overviews) can reach, read and understand that site, and what to fix. The scan is free. The full report (every fix with ready-to-paste code) is paid: $19 once for one site, or Pro at $29 a month for 10 reports.

## Links

| Item | Value |
|---|---|
| Live app | https://getaisitescan.com (the old https://ai-site-scan.vercel.app still works) |
| GitHub repo | https://github.com/danielrojansky/ai-site-scan (branch `main`) |
| Vercel project | `ai-site-scan` (id `prj_mmAM1HwKQduftTI2wD2Rd9AjdcZt`) |
| Vercel team | `danielrojansky-8273s-projects` (id `team_xh9PcZyIa6lW6nLv8G0YrACi`) |
| Scan engine | geo-optimizer-skill 4.28.0, MIT, https://github.com/auriti-labs/geo-optimizer-skill (not named on the public site since 28 Nov 2026) |
| Accounts and data | Supabase project `ai-site-scan`, ref `rhbhkeuvftqwjjoyzseh`, us-east-1 |
| Payments | Polar, organization "Daniel Consulting" (merchant of record) |
| Email | Resend (sending, domain getaisitescan.com) and ImprovMX (support@ to Gmail) |
| Analytics | PostHog, US region |
| Advertising | Google Ads, account "Daniel Consulting" (775-559-8474), managed in the browser or with the Adspirer connector |

## What the user gets

1. **Home page:** a dark hero with an online store example next to what ChatGPT reads from it, the five AI steps, three kinds of AI, a report preview, pricing, a short comparison and questions.
2. **Score (0 to 100)** with a plain-language verdict, a tile per AI platform (ChatGPT, Perplexity, Google AI), "points to gain", and a benchmark ("better than N% of sites") once 30 sites are scanned.
3. **How AI sees this page:** three tabs. Agents that read the page (accessibility tree), agents that look at the screen (screenshot with covering layers marked), search crawlers (the page without JavaScript). 14 agent usability checks with an A to F grade.
4. **The AI journey and one list of issues,** worst first ("What AI gets wrong"). Each issue: what the AI saw, why it matters, how to fix it. The first 3 fixes are free; the others show a blurred code preview.
5. **Details:** the bot test (14 crawlers and assistants), agent readiness (23 standards, level 0 to 5), key facts and the score breakdown.
6. **Full report (paid):** log in (email code or Google), pay on Polar ($19 once for 1 site with 1 rescan in 30 days, or Pro at $29 a month for 10 reports). Every fix opens with ready-to-paste code. The fix guide (.md) is emailed and saved in **My sites**.
7. **Tester link:** `https://getaisitescan.com/?pass=testing` gives a tester the full report with no checkout: 50 scans for each tester, 20 testers, until 1 Jan 2027. The tester logs in (email code or Google), so each report is emailed and saved. A green bar on top shows "N of 50 scans used". See `03-operations.md`.
8. **History:** the last 30 scans in this browser. Logging out removes it. A reload or a restored tab shows the saved result and does not scan again.
9. **Public pages** with the same look: sample report (react.dev), compare tools, how we test, pricing, about, contact, terms, privacy, refunds.

## Status (2 Dec 2026)

- Live at getaisitescan.com. Since 4 Dec 2026 (version 4.6.0) the full report is free with a login. Paid plans (Full report $19, Pro $29 a month on Polar) are switched off and kept in the code.
- Admin panel (4.4.0): https://getaisitescan.com/admin, only for daniel.rojansky@gmail.com (also linked from the account menu when that account is logged in). Scans, sites, emails (leads) with marketing opt-in, accounts and buyers, CSV export. Logging started on 2 Dec 2026. See `02-architecture.md`, "Admin panel".
- Tested end to end on the live site on 28 Nov 2026: email code login, Google login, a $0 Full report order with a 100% discount code (webhook, credit, unlock, report email with the guide attached, My sites, the included rescan). The live Pro subscription was not bought, because Polar asks for a card even at $0.
- Tester link (2 Dec 2026): live. Tested in real Chrome with fake accounts (`tests/ui_pass.py`, 8 checks) and used once on the live site (1 tester, 1 scan).
- Own scan: home page 96, agent grade A on all 10 pages. 100 needs 3 sameAs links (see the roadmap).
- Paid traffic: a Google Ads Search test runs from 29 Nov to 7 Dec 2026 with a fixed total of ₪295 (about $100). See `06-google-ads.md`.
- Auto-deploy: each push to `main` deploys to production. Other branches get a preview URL. Previews have no account settings, so their paywall is off.
- Version history and test results: `04-decisions-and-changelog.md`.

## Documents in this project

| Doc | Content |
|---|---|
| `01-overview.md` | This file |
| `02-architecture.md` | How it works: components, API, logic, security |
| `03-operations.md` | Deploy, config, testing, troubleshooting |
| `04-decisions-and-changelog.md` | Why it is built this way, and what changed when |
| `05-roadmap.md` | Known limits and next steps |
| `06-google-ads.md` | Google Ads: conversion tracking, the live campaign, keywords, ads, decision points |
