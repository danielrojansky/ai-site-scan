"""Browser test of the free full report (paid plans switched off) with fake Supabase and a fake account API.
Run: add "127.0.0.1 local.aisitescan.test" to /etc/hosts, start `python3 tests/devserver.py . 8765`,
then `python3 tests/ui_free.py`. Needs Playwright and Chrome.
Checks: no prices anywhere, the locked fixes ask only for a login, the report opens after the login and is
saved once, the full report page is formatted (steps, code blocks, contents), the Markdown file downloads,
a logged-in visitor's scan opens by itself, and a saved report opens on the same page.
"""
import json, os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
from ui_flow_fakes import FAKE_SB

BASE = "http://local.aisitescan.test:8765"
SITE = BASE + "/"
SHOTS = os.environ.get("SHOTS_DIR")
S = {}
def reset():
    S.clear(); S.update(unlocks=0, saves=[], checkouts=0, keys={}, guide="")

def account(route, request):
    act = request.url.split("do=")[1].split("&")[0]
    body = json.loads(request.post_data or "{}") if request.method == "POST" else {}
    if not request.headers.get("authorization", "").startswith("Bearer tok-"):
        return route.fulfill(status=401, json={"error": "Please log in again."})
    if act == "me":
        reports = [{"id": rid, "host": "local.aisitescan.test", "url": SITE, "kind": "full", "score": 92, "created_at": "2026-12-04T10:00:00Z", "scan_key": key}
                   for key, rid in S["keys"].items() if rid in [x["report_id"] for x in S["saves"]]]
        return route.fulfill(json={"ok": True, "email": "free@example.com", "credits": {"single": 0, "pro": 0, "pro_until": None}, "subscribed": False,
                                   "free": True, "tester": None, "sites": [], "reports": reports})
    if act == "unlock":
        S["unlocks"] += 1
        rid = S["keys"].setdefault(body["scan_key"], "33333333-3333-4333-8333-%012d" % (len(S["keys"]) + 1))
        return route.fulfill(json={"ok": True, "report_id": rid, "kind": "full", "plan": "free"})
    if act == "save":
        S["saves"].append(body); S["guide"] = body.get("guide_md", "")
        return route.fulfill(json={"ok": True, "emailed": body.get("email") is not False})
    if act == "report":
        return route.fulfill(json={"ok": True, "report": {"id": "r", "host": "local.aisitescan.test", "score": 92, "created_at": "2026-12-04T10:00:00Z", "guide_md": S["guide"]}})
    if act == "checkout": S["checkouts"] += 1; return route.fulfill(status=503, json={"error": "This plan is not on sale yet."})
    if act == "sync": return route.fulfill(json={"ok": True, "orders": 0})
    route.fulfill(status=404, json={})

CONFIG = {"site": SITE, "support": "support@getaisitescan.com", "free_report": True, "paywall": False, "pro": False, "prices": {"single": 19, "pro": 29}, "pro_reports": 10,
          "supabase": {"url": "https://fake.supabase.co", "key": "sb_publishable_test", "google": True}, "email": True, "posthog": None, "ads": None}
errors = []
ok = lambda m: print("ok", m)
shot = lambda page, name: SHOTS and page.screenshot(path=os.path.join(SHOTS, name + ".png"), full_page=False)

def new_ctx(b, **kw):
    ctx = b.new_context(viewport=kw.get("viewport") or {"width": 1280, "height": 900}, accept_downloads=True)
    ctx.route("**/api/config", lambda r, q: r.fulfill(json=CONFIG))
    ctx.add_init_script(FAKE_SB)
    ctx.route("**/api/account?**", account)
    ctx.route("**/api/agentux?**", lambda r, q: r.fulfill(status=500, json={"error": "off in this test"}))
    return ctx

def no_price(page, sel):
    t = page.inner_text(sel)  # the scanned test page is our own home page, so other tools' prices can show in its findings
    assert not any(w in t for w in ("$19", "Unlock", "Polar", "Upgrade", "Pro,", "checkout", "locked")), (sel, t)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH", "/usr/bin/google-chrome"), args=["--no-proxy-server", "--no-sandbox"])

    # ---- 1. logged out: the locked fixes ask for a login, with no price anywhere
    reset(); ctx = new_ctx(b); page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto(SITE); page.fill("#u", SITE); page.press("#u", "Enter")
    page.wait_for_selector("#fixCta button[data-act=buy]", timeout=60000)
    assert "free" in page.inner_text("#fixCta").lower(), page.inner_text("#fixCta")
    no_price(page, "#fixCta"); no_price(page, "#issues")
    assert page.is_visible("#tabAcct") and page.inner_text("#tabAcct") == "Log in"
    if page.is_visible("#ubar"):
        no_price(page, "#ubar"); assert page.is_hidden("#ubar .ulink")
    assert page.inner_text("#exportBtn") == "Get the full report, free", page.inner_text("#exportBtn")
    shot(page, "free-1-locked")
    html = page.evaluate("() => { const b = document.body.cloneNode(true); b.querySelectorAll('script,style,#out').forEach(e => e.remove()); return b.textContent; }")
    assert "$19" not in html and "merchant of record" not in html and "Upgrade to Pro, $" not in html and "Polar" not in html, "the page text, shown or hidden, must hold none of our prices"
    ok("logged out: locked fixes say free with a login, no price in the report, the bar, the buttons or the page HTML")

    page.click("#fixCta button[data-act=buy]"); page.wait_for_selector("#payDlg[open]")
    assert "free" in page.inner_text("#payTitle").lower()
    assert page.is_hidden("#payPlans") and page.is_hidden("#payNote") and page.is_hidden("#payCredit")
    no_price(page, "#payDlg"); assert "Polar" not in page.inner_text("#payDlg")
    shot(page, "free-2-login")
    ok("dialog: only the login, no plans, no checkout text")

    page.fill("#payLogin .lmail", "free@example.com"); page.click("#payLogin .lsend")
    page.wait_for_selector("#payLogin .lcodeRow:not(.hide)")
    page.fill("#payLogin .lcode", "123456"); page.click("#payLogin .lverify")
    page.wait_for_selector("#fixCta button[data-act=guide]", timeout=15000)
    page.wait_for_timeout(800)
    assert not page.is_visible("#payDlg[open]") and S["checkouts"] == 0
    assert S["unlocks"] == 1 and len(S["saves"]) == 1, S["unlocks"]
    assert S["saves"][0].get("email") is not False and S["guide"].startswith("# AI readiness fix guide")
    assert page.locator("#issues .locked").count() == 0 and page.is_hidden("#ubar")
    assert page.inner_text("#exportBtn") == "Open the full report"
    ok("login with an email code: every fix is open, the report is saved and emailed once, no checkout")

    # ---- 2. the full report page: formatted, with contents, code blocks and the Markdown file
    page.click("#fixCta button[data-act=guide]"); page.wait_for_selector("#viewReport:not(.hide)")
    assert page.is_hidden("#viewScan")
    assert "local.aisitescan.test" in page.inner_text("#repTitle") and "of 100" in page.inner_text("#repSub")
    doc = page.locator("#repDoc")
    assert doc.locator("h1").count() == 1 and doc.locator("h2").count() >= 3, doc.locator("h2").count()
    assert doc.locator(".cb pre").count() >= 1 and doc.locator("table").count() >= 1
    assert doc.locator("h2 .stepn").count() >= 1, "steps have number badges"
    assert page.locator("#repToc a").count() == doc.locator("h2").count()
    raw = page.inner_text("#repDoc")
    assert "```" not in raw and "**" not in raw and "\n## " not in raw and "|---" not in raw, "Markdown marks must not show"
    assert not page.evaluate("() => !!document.querySelector('#repDoc script')"), "code from the guide must stay text"
    page.evaluate("() => Object.defineProperty(navigator, 'clipboard', {value: {writeText: async t => { window.__copied = t; }}, configurable: true})")
    page.locator("#repDoc [data-copy]").first.click()
    assert page.evaluate("() => window.__copied") == doc.locator(".cb pre").first.inner_text()
    page.locator("#repToc a").nth(2).click(); page.wait_for_timeout(700)
    assert page.evaluate("() => scrollY") > 100 and "#" not in page.url
    shot(page, "free-3-report")
    with page.expect_download() as dl: page.click("#repDl")
    assert dl.value.suggested_filename == "ai-fix-guide-local.aisitescan.test.md", dl.value.suggested_filename
    md = open(dl.value.path(), encoding="utf8").read(); assert md.startswith("# AI readiness fix guide") and "## Step 1" in md  # built again on click, so the time line can differ from the saved copy
    page.click("#repCopy"); assert page.evaluate("() => window.__copied") == md
    page.click("#repBack"); page.wait_for_selector("#viewScan:not(.hide)"); assert page.is_hidden("#viewReport")
    with page.expect_download() as dl2: page.click("#fixCta button[data-act=guide-dl]")
    assert dl2.value.suggested_filename.endswith(".md")
    ok("full report page: headings, numbered steps, code blocks with Copy, contents, Markdown download, copy all, back")

    # ---- 3. logged in: the next scan opens by itself, and the same result is not saved twice
    def later_scan(route, request):
        r = route.fetch(); d = r.json(); d["scanned_at"] = "2099-01-01 00:00 UTC"; route.fulfill(response=r, json=d)
    page.route("**/api/scan?**", later_scan)
    page.click("#go") if page.is_visible("#go") else page.press("#u", "Enter")
    page.wait_for_function("() => document.querySelector('#exportBtn') && document.querySelector('#exportBtn').textContent === 'Open the full report' && !document.querySelector('#out').classList.contains('hide')", timeout=60000)
    page.wait_for_timeout(1000)
    assert not page.is_visible("#payDlg[open]") and page.locator("#issues .locked").count() == 0
    assert len(S["saves"]) == 2, len(S["saves"])
    page.unroute("**/api/scan?**")
    page.reload(); page.wait_for_selector("#fixCta button[data-act=guide]", timeout=15000); page.wait_for_timeout(1000)
    assert len(S["saves"]) == 2, "a reload must not save or email again"
    ok("logged in: a new scan opens by itself with no dialog; a reload saves nothing new")

    # ---- 4. My sites: no prices, no plans; a saved report opens on the report page
    page.click("#tabAcct"); page.wait_for_selector("#acctReports [data-open]")
    no_price(page, "#viewAcct"); assert "free" in page.inner_text("#acctPlan").lower()
    assert page.locator("#portalBtn").count() == 0 and page.is_hidden("#acctNudge")
    assert "Full report" in page.inner_text("#acctSites")
    page.click("#acctChip"); assert page.is_hidden("#amPro") and page.is_hidden("#amPortal"); page.keyboard.press("Escape")
    page.locator("#acctReports [data-open]").first.click(); page.wait_for_selector("#viewReport:not(.hide)")
    assert page.locator("#repDoc h2").count() >= 3
    page.click("#repBack"); page.wait_for_selector("#viewAcct:not(.hide)")
    shot(page, "free-4-sites")
    ok("My sites: no prices or plans, full report badge, a saved report opens formatted, Back returns")
    ctx.close()

    # ---- 5. phone width: the report page fits the screen
    reset(); ctx = new_ctx(b, viewport={"width": 390, "height": 800}); page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto(SITE); page.evaluate("() => localStorage.setItem('sb-fake-auth-token', JSON.stringify({access_token: 'tok-f@b.co', user: {email: 'f@b.co'}}))")
    page.goto(SITE + "?url=" + SITE)
    page.wait_for_selector("#fixCta button[data-act=guide]", timeout=60000); page.click("#fixCta button[data-act=guide]")
    page.wait_for_selector("#viewReport:not(.hide)")
    assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"), "the report page must not scroll sideways"
    shot(page, "free-5-phone")
    ok("phone: a logged-in visitor's link scan opens by itself; the report page fits the screen")
    ctx.close(); b.close()

print("errors:", errors or "none"); sys.exit(1 if errors else 0)
