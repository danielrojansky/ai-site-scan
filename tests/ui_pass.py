"""Browser test of the tester link (?pass=CODE) with fake Supabase and a fake account API.
Run: add "127.0.0.1 local.aisitescan.test" to /etc/hosts, start `python3 tests/devserver.py . 8765`,
then `python3 tests/ui_pass.py`. Needs Playwright and Chrome.
Checks: no checkout and no prices for a tester, the ticker counts scans, a login starts no scan,
and a link that is not valid says so and shows the normal prices.
"""
import json, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, __import__("os").path.dirname(__file__))
from ui_flow_fakes import FAKE_SB  # the same fake Supabase as ui_flow.py

BASE = "http://local.aisitescan.test:8765"
SITE = BASE + "/"
TOTAL = 50
S = {}
def reset(valid=True):
    S.clear(); S.update(valid=valid, redeemed=False, used=0, checkouts=0, redeems=0, saved=0, keys=set())

def account(route, request):
    act = request.url.split("do=")[1].split("&")[0]
    body = json.loads(request.post_data or "{}") if request.method == "POST" else {}
    if not request.headers.get("authorization", "").startswith("Bearer tok-"):
        return route.fulfill(status=401, json={"error": "Please log in again."})
    if act == "me":
        left = TOTAL - S["used"] if S["redeemed"] else 0
        return route.fulfill(json={"ok": True, "email": "tester@example.com", "credits": {"single": left, "pro": 0, "pro_until": None}, "subscribed": False,
                                   "tester": {"total": TOTAL, "used": S["used"]} if S["redeemed"] else None, "sites": [], "reports": []})
    if act == "redeem":
        S["redeems"] += 1
        if not S["valid"]: return route.fulfill(json={"ok": False, "pass_status": "invalid", "error": "This tester link is not valid."})
        first = not S["redeemed"]; S["redeemed"] = True
        return route.fulfill(json={"ok": True, "pass_status": "ok" if first else "already"})
    if act == "unlock":
        if not S["redeemed"] or S["used"] >= TOTAL: return route.fulfill(status=402, json={"ok": False, "no_credit": True})
        if body["scan_key"] not in S["keys"]: S["keys"].add(body["scan_key"]); S["used"] += 1
        return route.fulfill(json={"ok": True, "report_id": "33333333-3333-4333-8333-333333333333", "kind": "full", "plan": "single"})
    if act == "save": S["saved"] += 1; return route.fulfill(json={"ok": True, "emailed": True})
    if act == "checkout": S["checkouts"] += 1; return route.fulfill(json={"ok": True, "url": SITE})
    if act == "sync": return route.fulfill(json={"ok": True, "orders": 0})
    route.fulfill(status=404, json={})

CONFIG = {"site": SITE, "support": "support@getaisitescan.com", "paywall": True, "pro": True, "prices": {"single": 19, "pro": 29}, "pro_reports": 10,
          "supabase": {"url": "https://fake.supabase.co", "key": "sb_publishable_test", "google": True}, "email": True, "posthog": None, "ads": None}
errors = []
ok = lambda m: print("ok", m)

def new_ctx(b):
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.route("**/api/config", lambda r, q: r.fulfill(json=CONFIG))
    ctx.add_init_script(FAKE_SB)
    ctx.route("**/api/account?**", account)
    ctx.route("**/api/agentux?**", lambda r, q: r.fulfill(status=500, json={"error": "off in this test"}))
    return ctx

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server", "--no-sandbox"])

    # ---- 1. a valid link: no scan on open, no prices, login, unlocked, ticker counts
    reset(); ctx = new_ctx(b); page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    scans = []; page.on("request", lambda r: scans.append(r.url) if "/api/scan?" in r.url else None)
    page.goto(SITE + "?pass=testing"); page.wait_for_selector("#tbar:not(.hide)")
    assert "pass=" not in page.url, page.url
    assert "Tester access" in page.inner_text("#tbar") and "free" in page.inner_text("#tbar"), page.inner_text("#tbar")
    page.wait_for_timeout(1500); assert not scans, scans
    ok("link opened: ticker bar is on, the code is out of the address, no scan started")

    page.fill("#u", SITE); page.press("#u", "Enter")
    page.wait_for_selector("#fixCta button[data-act=buy]", timeout=60000)
    assert "$" not in page.inner_text("#fixCta"), page.inner_text("#fixCta")
    page.click("#fixCta button[data-act=buy]"); page.wait_for_selector("#payDlg[open]")
    assert "Tester access" in page.inner_text("#payTitle")
    assert page.is_hidden("#payPlans") and page.is_hidden("#payNote"), "prices must not show for a tester"
    assert "$" not in page.inner_text("#payDlg"), page.inner_text("#payDlg")
    ok("unlock dialog for a tester: no prices, no checkout text, login form")

    page.fill("#payLogin .lmail", "tester@example.com"); page.click("#payLogin .lsend")
    page.wait_for_selector("#payLogin .lcodeRow:not(.hide)")
    page.fill("#payLogin .lcode", "123456"); page.click("#payLogin .lverify")
    page.wait_for_selector("#fixCta button[data-act=guide]", timeout=15000)
    page.wait_for_function("() => document.querySelector('#tbar').textContent.includes('1 of 50')")
    assert S["checkouts"] == 0 and S["redeems"] >= 1 and S["used"] == 1 and not page.is_visible("#payDlg[open]")
    page.wait_for_function("() => true"); page.wait_for_timeout(500); assert S["saved"] == 1, S
    ok("login with an email code: report unlocked and saved, no checkout, ticker says 1 of 50")

    n = len(scans)
    def later_scan(route, request):  # a later scan has a later time, so it is a new result (the time has minutes only)
        r = route.fetch(); d = r.json(); d["scanned_at"] = "2099-01-01 00:00 UTC"; route.fulfill(response=r, json=d)
    page.route("**/api/scan?**", later_scan)
    page.click("#go") if page.is_visible("#go") else page.press("#u", "Enter")
    page.wait_for_function("() => document.querySelector('#tbar').textContent.includes('2 of 50')", timeout=60000)
    assert len(scans) == n + 1 and S["checkouts"] == 0 and not page.is_visible("#payDlg[open]")
    page.wait_for_selector("#fixCta button[data-act=guide]")
    ok("next scan: unlocked by itself, no dialog, ticker says 2 of 50")

    page.unroute("**/api/scan?**")
    page.reload(); page.wait_for_selector("#tbar:not(.hide)"); page.wait_for_function("() => document.querySelector('#tbar').textContent.includes('2 of 50')")
    assert len(scans) == n + 1
    ok("reload: no new scan, ticker still 2 of 50")
    ctx.close()

    # ---- 2. a Google login returns to the page: no scan, even with an old site kept from a purchase
    reset(); S["redeemed"] = True; ctx = new_ctx(b); page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    scans = []; page.on("request", lambda r: scans.append(r.url) if "/api/scan?" in r.url else None)
    page.goto(SITE)
    page.evaluate("""() => { localStorage.setItem('aiSiteScan.buyhost.v1', 'https://react.dev');
      localStorage.setItem('aiSiteScan.pending.v1', JSON.stringify({plan: 'single', url: 'https://react.dev'}));  /* old: no time */
      localStorage.setItem('aiSiteScan.pass.v1', 'testing');
      localStorage.setItem('sb-fake-auth-token', JSON.stringify({access_token: 'tok-t@b.co', user: {email: 't@b.co'}})); }""")
    page.goto(SITE + "?login=google"); page.wait_for_function("() => document.querySelector('#tbar').textContent.includes('0 of 50')")
    page.wait_for_timeout(2500)
    assert not scans, scans; assert S["checkouts"] == 0
    assert page.input_value("#u") == "", page.input_value("#u")
    ok("back from a Google login: no scan, no checkout, empty address box, ticker says 0 of 50")
    ctx.close()

    # ---- 2b. Google login in the middle of an unlock: the saved result comes back unlocked, with no new scan
    reset(); ctx = new_ctx(b); page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    scans = []; page.on("request", lambda r: scans.append(r.url) if "/api/scan?" in r.url else None)
    page.goto(SITE + "?pass=testing"); page.fill("#u", SITE); page.press("#u", "Enter")
    page.wait_for_selector("#fixCta button[data-act=buy]", timeout=60000); page.click("#fixCta button[data-act=buy]")
    page.wait_for_selector("#payLogin .lgoogle"); page.click("#payLogin .lgoogle")  # the fake does not leave the page
    page.wait_for_function("() => (JSON.parse(localStorage.getItem('aiSiteScan.pending.v1') || '{}')).pass === true")
    page.evaluate("() => localStorage.setItem('sb-fake-auth-token', JSON.stringify({access_token: 'tok-t@b.co', user: {email: 't@b.co'}}))")
    n = len(scans); page.goto(SITE + "?login=google")
    page.wait_for_selector("#fixCta button[data-act=guide]", timeout=15000)
    page.wait_for_function("() => document.querySelector('#tbar').textContent.includes('1 of 50')")
    assert len(scans) == n and S["checkouts"] == 0 and S["used"] == 1, (len(scans), n, S)
    ok("Google login in the middle of an unlock: the saved result opens unlocked, no new scan, 1 of 50")
    ctx.close()

    # ---- 3. a link that is not valid: says so, then the normal prices
    reset(valid=False); ctx = new_ctx(b); page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto(SITE); page.evaluate("() => localStorage.setItem('sb-fake-auth-token', JSON.stringify({access_token: 'tok-t@b.co', user: {email: 't@b.co'}}))")
    page.goto(SITE + "?pass=oldcode123"); page.wait_for_selector("#tbar.bad")
    assert "not valid" in page.inner_text("#tbar"), page.inner_text("#tbar")
    page.fill("#u", SITE); page.press("#u", "Enter")
    page.wait_for_selector("#fixCta button[data-act=buy]", timeout=60000); page.click("#fixCta button[data-act=buy]")
    page.wait_for_selector("#payDlg[open]"); assert page.is_visible("#payPlans") and "$19" in page.inner_text("#payDlg")
    assert "not valid" in page.inner_text("#tbar")
    ok("a link that is not valid: the bar says so, and the normal prices show")
    ctx.close(); b.close()

print("errors:", errors or "none"); sys.exit(1 if errors else 0)
