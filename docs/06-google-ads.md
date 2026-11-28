# Google Ads

Paid search test for AI Site Scan, started 28 Nov 2026. Account: "Daniel Consulting" (currency ILS, time zone Israel), owned by daniel.rojansky@gmail.com.

## Conversion tracking

The page loads the Google tag only after the visitor accepts cookies (`loadAds()` in index.html). Settings in Vercel:

| Variable | Conversion action | Fires |
|---|---|---|
| `GADS_ID` | AW-18601350810 | tag ID |
| `GADS_PURCHASE_LABEL` | Purchase (count: every, value in USD, transaction ID = Polar checkout ID) | return from Polar with `?paid=` |
| `GADS_CHECKOUT_LABEL` | Begin checkout (count: one) | checkout started |
| `GADS_LEAD_LABEL` | Submit lead form (count: one) | "Email me this report" |
| `GADS_SCAN_LABEL` | Free scan done (Page view category, count: one) | every finished scan |

Enhanced conversions are off (they send hashed emails; the privacy policy does not cover that).

## Campaign plan

- Search only: no Search partners, no Display, no AI Max, no auto-applied recommendations.
- Locations: United States, United Kingdom, Canada, Australia (people in the location). Language: English.
- Budget: about $15 a day (₪50) for 7 days, about $105 in total. Google can spend up to 2 times the daily budget on one day.
- Bidding: Maximize clicks with a maximum CPC limit of about $2.50 (₪8). No conversion bidding until there is enough data.
- Final URL suffix: `utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={adgroupid}&utm_term={keyword}` (PostHog sees the source even when the Google tag is not loaded).
- Day 3 (about $45): stop search terms with cost and no scans; move budget to the best ad group.
- Day 7 (about $105): 1 sale or 3 started checkouts: one more week. No checkouts: stop.

### Ad group: AI visibility checker

Final URL: https://getaisitescan.com/

Keywords (phrase and exact match): ai visibility checker, ai seo checker, ai seo audit, ai search visibility tool, ai readiness checker, website ai readiness, geo audit tool, generative engine optimization checker, llm seo checker, chatgpt seo checker, is my website visible to chatgpt, can chatgpt read my website.

Headlines:

- Free AI Visibility Checker
- See Your Site the Way AI Does
- Can ChatGPT Read Your Site?
- Find What AI Tools Miss
- Ranked Fixes With Code
- See the Page as AI Reads It
- Check AI Agent Usability
- Fix JSON-LD and llms.txt
- Scan Your Site in Seconds
- AI SEO Audit, Free Score
- AI Readiness Score 0 to 100
- Free Check, No Login Needed
- 14 AI Crawlers Tested Live
- Results in About 3 Seconds
- Full Fix Report $19 One Time

Descriptions:

- Enter your address and see your page the way AI tools read it, next to a screenshot.
- 14 AI bots request your page. See who gets in, what they read and what they miss.
- Free score and top 3 fixes. Full report with ready-to-paste code: $19, one time.
- No login for the free check. Every fix ranked by impact, with steps your dev can follow.

### Ad group: llms.txt

Final URL: https://getaisitescan.com/llms-txt

Keywords (phrase and exact match): llms.txt generator, llms txt generator, llms.txt checker, llms.txt validator, create llms.txt, llms.txt file, generate llms.txt, llms.txt for website.

Headlines:

- Free llms.txt Checker
- llms.txt Generator
- Check Your llms.txt Free
- Get an llms.txt Written
- llms.txt Built From Your Pages
- Is Your llms.txt Valid?
- Ready-to-Paste llms.txt
- See What AI Tools Miss
- Plus robots.txt and JSON-LD
- Help AI Tools Read Your Site
- AI Readiness Score 0 to 100
- Free Check, No Login Needed
- 14 AI Crawlers Tested Live
- Results in About 3 Seconds
- Full Fix Report $19 One Time

Descriptions:

- Check whether your site has a valid llms.txt, and get one written from your own pages.
- Free AI readiness score from 0 to 100, plus a test of 14 AI bots. No login needed.
- The full report adds every fix with ready-to-paste code: llms.txt, robots.txt, JSON-LD.
- One-time $19 for one site with 1 rescan, or Pro at $29 a month for 10 reports.

### Ad group: AI crawlers robots.txt

Final URL: https://getaisitescan.com/ai-robots-txt

Keywords (phrase and exact match): gptbot robots.txt, allow gptbot, block gptbot, claudebot robots.txt, perplexitybot robots.txt, ai crawler checker, ai bot checker, robots.txt ai crawlers, check robots.txt for ai bots, oai-searchbot.

Headlines:

- Can GPTBot Read Your Site?
- AI Robots.txt Checker
- Test 14 AI Crawlers Free
- GPTBot and ClaudeBot Test
- See Which AI Bots Get In
- Real Requests, Real Answers
- Check robots.txt for AI Bots
- Is Your Firewall Blocking AI?
- PerplexityBot and 11 More
- Ready-to-Paste robots.txt
- AI Readiness Score 0 to 100
- Free Check, No Login Needed
- 14 AI Crawlers Tested Live
- Results in About 3 Seconds
- Full Fix Report $19 One Time

Descriptions:

- We request your page as GPTBot, ClaudeBot, PerplexityBot and 11 more AI bots.
- See which bots your server lets in and which it refuses, with the real answers.
- Free AI readiness score from 0 to 100 and the top 3 fixes. No login needed.
- Full report: every fix with ready-to-paste robots.txt, llms.txt and JSON-LD. $19 once.

### Campaign negative keywords

job, jobs, career, salary, internship, course, courses, certification, training, definition, meaning, wikipedia.

### Sitelinks

- Sample report (https://getaisitescan.com/sample): See a real full report. Every fix, with code.
- Pricing (https://getaisitescan.com/pricing): Free check, $19 report. Or Pro at $29 a month.
- How we test (https://getaisitescan.com/how-we-test): 3 kinds of AI, tested. Our rules and sources.
- Compare tools (https://getaisitescan.com/compare): Us vs 5 other checkers. Features side by side.

### Callouts

Free check, no login, 14 AI crawlers tested, Ready-to-paste code, Results in seconds, Full report $19 once.
