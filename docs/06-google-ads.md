# Google Ads

Paid search test for AI Site Scan. Set up 28 Nov 2026, live from 29 Nov 2026.

## Conversion tracking

The page loads the Google tag on every visit with Google Consent Mode v2 (`loadAds()` in index.html): storage is denied until the visitor accepts cookies, so before that the tag sets no cookies and sends only cookieless pings, which Google uses to model conversions. Accept grants storage. Browsers marked internal (`?internal=1`) send no conversions. Settings in Vercel:

| Variable | Conversion action | Fires |
|---|---|---|
| `GADS_ID` | AW-18601350810 | tag ID |
| `GADS_PURCHASE_LABEL` | Purchase (count: every, value in USD, transaction ID = Polar checkout ID) | return from Polar with `?paid=` |
| `GADS_CHECKOUT_LABEL` | Begin checkout (count: one) | checkout started |
| `GADS_LEAD_LABEL` | Submit lead form (count: one) | "Email me this report" |
| `GADS_SCAN_LABEL` | Free scan done (Page view category, count: one) | every finished scan |

A purchase is sent once per Polar order (transaction ID = order ID): on the return from checkout and whenever the buyer opens My sites within 30 days (the page reads the paid orders through `sync`). A buyer who never comes back is not counted; that needs the Google Ads API (offline conversion import), which needs an approved developer token.

Results in PostHog: the saved funnel "Google Ads test funnel (from 29 Nov 2026)" (https://us.posthog.com/project/772825/insights/z302VoIz).

Enhanced conversions are off (they send hashed emails; the privacy policy does not cover that).

## Account

- "Daniel Consulting", customer ID 775-559-8474, owned by daniel.rojansky@gmail.com (in Chrome it is `authuser=1`). Currency ILS (cannot be changed), time zone Israel. Automatic payments.
- The account has no phone number (call asset). The number Google added at sign-up was not Daniel's and was removed on 29 Nov 2026.
- Changes can be made in the Google Ads website or through the Adspirer Search Ads connector. Its free plan allows 15 actions a month, so reading is done in the browser.

## Campaigns

| Campaign | ID | Status | Budget |
|---|---|---|---|
| AI Site Scan - Search $100 test | 24573343196 | Enabled | Campaign total budget ₪295 (about $100), 29 Nov to 7 Dec 2026 |
| AI Site Scan - Search test | 24565415757 | Removed 29 Nov 2026 | First build with a daily budget |
| AI Site Scan - Search test #2 | 24568486272 | Removed 29 Nov 2026 | A copy made while testing |
| Campaign #1 | | Paused | Made by Google at sign-up |

## Live campaign settings

- Search only: no Search partners, no Display, no AI Max (text customization and final URL expansion off).
- Locations: United States, United Kingdom, Canada, Australia, people located there only ("Presence").
- Budget: a campaign total budget of ₪295 (about $100 at 2.95 ILS per USD). Google does not charge more than a total budget. A daily budget can spend up to 2 times its amount on one day, which is why the first campaign was rebuilt.
- Bidding: Maximize clicks with a maximum CPC limit of ₪12 (about $4.07) since 30 Nov 2026; it was ₪8 before. No conversion bidding until there is enough data. All 4 conversions are primary (the new setup has no "secondary"); with Maximize clicks they are for reporting only.
- Keywords: phrase and exact match only, 60 in 3 ad groups (lists below). No broad match.
- Final URL suffix: `utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={adgroupid}&utm_term={keyword}` (PostHog sees the source even when the Google tag is not loaded).
- Daily check: a scheduled task "AI Site Scan ads daily check" runs at 08:36 Israel time on Daniel's computer (Chrome must be open). It only reads, and sends spend, clicks, conversions, status problems and bad search terms. It ends with a final summary after 8 Dec 2026.

Keyword Planner, US, top-of-page bid range (28 Nov 2026): ai visibility checker ₪39.88 to ₪136.25; ai seo audit ₪26.72 to ₪89.59; geo audit tool ₪45.79 to ₪207.38; llms txt generator ₪3.72 to ₪15.82; llms txt file ₪1.71 to ₪9.55; ai bot checker ₪0.82 to ₪6.37. The ₪8 limit means the "AI visibility checker" group will show less often than the llms.txt and robots.txt groups.

## Changes on 30 Nov 2026

First data (PostHog, 29 to 30 Nov): 9 ad visitors, all from "ai bot checker", all on phones (8 UK, 1 Canada). 1 finished a scan, 0 started checkout. One visitor pasted an essay into the scan box 3 times, so the keyword also brings people who look for an AI writing detector.

- "ai bot checker" is paused in both match types (the phrase one was paused before, the exact one on 30 Nov).
- Campaign negative keywords added (broad): detector, detection, essay, text, writing, content, plagiarism, humanizer, turnitin, gptzero. Some were already there, so check the list for doubles. "text" can also stop searches such as "llms text file": remove it if the llms.txt group gets no impressions.
- Mobile bid adjustment: -90% (the connector does not allow -100%).
- Maximum CPC limit raised from ₪8 to ₪12 (campaign setting, all groups). Reason: it covers most of the llms.txt bid range. The "AI visibility checker" keywords start at ₪27 to ₪46 for the top of the page, which is too much for a ₪295 test and a $19 product.

## Status on 3 Dec 2026 (from PostHog, not from the ad account)

Visitors from Google Ads since 29 Nov, without visits from Israel and without internal visits:

| Step | People |
|---|---|
| Landed | 26 |
| Started a scan | 12 |
| Finished a scan | 10 |
| Saw the locked fixes | 3 |
| Started checkout | 0 |
| Bought | 0 |

- About 4 of 10 ad visitors finish a scan. This step works.
- No ad visitor started a checkout. The sample is small (26), so this does not prove the price is wrong.
- Spend, clicks and search terms were not read on 3 Dec: the Adspirer plan has no calls left until 29 Dec. Read them in Google Ads.
- Still open from 30 Nov: the negative keyword "text" (it can stop "llms text" searches), and phones at -90%, not -100%.
- The campaign ends on 7 Dec 2026.

## 4 Dec 2026: the paywall was removed

Version 4.6.0 makes the full report free with a login. "Begin checkout" and "Purchase" can no longer happen, so the decision points below (1 sale or 3 checkouts) no longer fit. The signal to watch is `report_unlocked` in PostHog (a login that opens a full report). The page sends it to Google Ads as "Submit lead form". Nothing was changed in the Google Ads account.

## Decision points

- About ₪130 spent: stop search terms that cost money and bring no scans; move effort to the best ad group.
- End (7 Dec, about ₪295): 1 sale or 3 started checkouts means one more week. No checkouts means stop.

### Ad group: AI visibility checker

Final URL: https://getaisitescan.com/

Keywords (each as phrase and exact match): ai visibility checker, ai seo checker, ai seo audit, ai search visibility tool, ai readiness checker, website ai readiness, geo audit tool, generative engine optimization checker, llm seo checker, chatgpt seo checker, is my website visible to chatgpt, can chatgpt read my website.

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

Keywords (each as phrase and exact match): llms.txt generator, llms txt generator, llms.txt checker, llms.txt validator, create llms.txt, llms.txt file, generate llms.txt, llms.txt for website.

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

Keywords (each as phrase and exact match): gptbot robots.txt, allow gptbot, block gptbot, claudebot robots.txt, perplexitybot robots.txt, ai crawler checker, ai bot checker, robots.txt ai crawlers, check robots.txt for ai bots, oai-searchbot.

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

### Campaign negative keywords (broad match)

job, jobs, career, salary, internship, course, courses, certification, training, definition, meaning, wikipedia.

### Sitelinks

- Sample report (https://getaisitescan.com/sample): See a real full report / Every fix, with code.
- Pricing (https://getaisitescan.com/pricing): Free check, $19 report / Or Pro at $29 a month.
- How we test (https://getaisitescan.com/how-we-test): 3 kinds of AI, tested / Our rules and sources.
- Compare tools (https://getaisitescan.com/compare): Us vs 5 other checkers / Features side by side.

### Callouts

Free check, no login; 14 AI crawlers tested; Ready-to-paste code; Results in seconds; Full report $19 once.
