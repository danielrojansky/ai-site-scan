"""Browser test of the free full report (5.0) with a fake Supabase: scan, the gate, the email link,
the Google login, report saved, My sites, a logged-in rescan, the other pages' header, log out.
Run: add "127.0.0.1 local.aisitescan.test" to /etc/hosts, start `python3 tests/devserver.py . 8765`,
then `python3 tests/ui_flow.py`. Needs Playwright with Chromium."""
import json, os, sys, tempfile
SHOTS = os.environ.get("SHOTS_DIR") or tempfile.mkdtemp(prefix="aiss-shots-")
from playwright.sync_api import sync_playwright

BASE = "http://local.aisitescan.test:8765"
SITE = BASE + "/"
STATE = {"unlocks": 0, "saved": [], "emails": [], "save_email": None}
GOOD_TOKEN = "bG9jYWwuYWlzaXRlc2Nhbi50ZXN0LjE5OTk5OTk5OTk.abcdefghijklmnopqrstuvwxyz012345"

FAKE_SB = r"""
const KEY = "sb-fake-auth-token";  /* same pattern as the real key: sb-<project>-auth-token */
let listeners = [];
function load(){ try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch { return null; } }
function emit(ev, s){ listeners.forEach(f => f(ev, s)); }
window.supabase = { createClient };
function createClient(){
  return { auth: {
    async getSession(){ return {data: {session: load()}}; },
    onAuthStateChange(f){ listeners.push(f); return {data: {subscription: {unsubscribe(){}}}}; },
    async signInWithOtp({email}){ window.__otpTo = email; return {error: null}; },
    async verifyOtp({email, token}){ if(token !== "123456") return {data: {}, error: {message: "bad"}}; const s = {access_token: "tok-" + email, user: {email}}; localStorage.setItem(KEY, JSON.stringify(s)); emit("SIGNED_IN", s); return {data: {session: s}, error: null}; },
    async signOut(){ localStorage.removeItem(KEY); emit("SIGNED_OUT", null); return {error: null}; },
    async signInWithOAuth(){ const s = {access_token: "tok-google@example.com", user: {email: "google@example.com"}}; localStorage.setItem(KEY, JSON.stringify(s)); location.href = "/?login=google"; return {error: null}; }
  }};
}
"""

def account(route, request):
    url = request.url; act = url.split("do=")[1].split("&")[0]
    body = json.loads(request.post_data or "{}") if request.method == "POST" else {}
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer tok-"): return route.fulfill(status=401, json={"error": "Please log in again."})
    if act == "me":
        reports = [{"id": r, "host": "local.aisitescan.test", "url": SITE, "kind": "full", "score": 92, "created_at": "2026-12-06T10:00:00Z", "scan_key": "x"} for r in STATE["saved"]]
        sites = [{"host": "local.aisitescan.test"}] if reports else []
        return route.fulfill(json={"ok": True, "email": STATE.get("email", "google@example.com"), "sites": sites, "reports": reports})
    if act == "unlock":
        STATE["unlocks"] += 1
        return route.fulfill(json={"ok": True, "report_id": "33333333-3333-4333-8333-33333333333%d" % (STATE["unlocks"] % 10), "kind": "full", "host": "local.aisitescan.test"})
    if act == "save":
        STATE["saved"].append(body["report_id"]); STATE["guide_len"] = len(body.get("guide_md", "")); STATE["guide_md"] = body.get("guide_md", ""); STATE["save_email"] = body.get("email")
        return route.fulfill(json={"ok": True, "emailed": body.get("email") is not False})
    if act == "report":
        return route.fulfill(json={"ok": True, "report": {"id": "r", "host": "local.aisitescan.test", "score": 92, "created_at": "2026-12-06T10:00:00Z", "guide_md": "# AI fix guide\nsaved"}})
    route.fulfill(status=404, json={})

def email_api(route, request):
    if request.method == "POST":
        STATE["emails"].append(json.loads(request.post_data or "{}"))
        return route.fulfill(json={"ok": True, "reminder": False})
    if "r=" + GOOD_TOKEN in request.url:
        return route.fulfill(json={"ok": True, "host": "local.aisitescan.test", "until": "2030-01-01T00:00:00Z"})
    route.fulfill(json={"ok": False, "error": "This report link has expired or is not valid. Enter your email again to get a new one."})

errors = []
ok = lambda m: print("ok", m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server", "--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.route("**/api/config", lambda r, q: r.fulfill(json={"site": SITE, "support": "support@getaisitescan.com", "gate": True, "accounts": True, "supabase": {"url": "https://fake.supabase.co", "key": "sb_publishable_x", "google": True}, "email": True, "posthog": None, "ads": None}))
    ctx.add_init_script(FAKE_SB)  # the page skips loading /vendor when window.supabase exists
    ctx.route("**/api/account?**", account)
    ctx.route("**/api/email**", email_api)
    AGENTUX = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "agentux-bad.json")).read()
    ctx.route("**/api/agentux?**", lambda r, q: r.fulfill(body=AGENTUX, content_type="application/json"))
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    page.goto(SITE, wait_until="networkidle")
    assert page.locator("#tabAcct").is_visible() and page.locator("#tabAcct").inner_text() == "Log in"
    assert "Pricing" not in page.inner_text("header") and "$19" not in page.content() and "Polar" not in page.inner_text("body")
    ok("home: no pricing link, no prices, no Polar")
    page.fill("#u", SITE); page.press("#u", "Enter")
    page.wait_for_function("() => typeof DATA !== 'undefined' && DATA && ISSUES.length > 0", timeout=90000)
    page.wait_for_timeout(800)
    assert page.locator(".locked").count() >= 1
    ok("scan: fixes after the first 3 are locked")
    page.wait_for_function("() => document.querySelector('#agGrade').textContent === 'F'", timeout=20000)
    assert page.locator("#agents").is_visible() and "pass" in page.locator("#agSub").inner_text()
    assert page.locator("#agP-tree .agtree .bad").count() >= 1 and page.locator(".aglock").is_visible()
    page.locator("#agents").screenshot(path=SHOTS + "/agents_tree.png")
    page.click("#agT-shot"); assert page.locator("#agP-shot .agshot img").is_visible() and page.locator("#agP-shot .ov").count() >= 1
    page.locator("#agents").screenshot(path=SHOTS + "/agents_shot.png")
    page.click("#agT-crawl"); assert "Text it can read" in page.locator("#agP-crawl").inner_text()
    page.click("#agT-tree")
    ok("agents: grade, tree with problems, screenshot with pop-up box, crawler view, locked code note")
    scans = []
    page.on("request", lambda r: scans.append(r.url) if "/api/scan?" in r.url else None)
    assert "url=" in page.url
    page.reload(wait_until="networkidle"); page.wait_for_timeout(1500)
    assert not scans, scans
    assert page.evaluate("() => !!DATA && ISSUES.length > 0") and "url=" in page.url
    page.go_back(); page.go_forward(wait_until="networkidle"); page.wait_for_timeout(1000)
    assert not scans, scans
    ok("reload and Back/Forward show the saved result and do not scan again")

    # 5.0: the gate is free. Two ways in: Google, or an email with a link.
    page.locator('[data-act="buy"]').first.click(); page.wait_for_selector("#payDlg[open]")
    t = page.locator("#payDlg").inner_text()
    assert "free" in t and "$" not in t and "Continue with Google" in t and "Send it to my email" in t, t
    assert page.locator("#gateGoogle").is_visible() and page.locator("#gateMail").is_visible()
    page.screenshot(path=SHOTS + "/gate.png")
    page.fill("#gateMailIn", "nope"); page.click("#gateMailBtn")
    assert "valid email" in page.locator("#payMsg").inner_text()
    page.fill("#gateMailIn", "lead@example.com"); page.check("#gateMkt"); page.click("#gateMailBtn")
    page.wait_for_function("() => document.querySelector('#payMsg').textContent.includes('Sent to')")
    assert STATE["emails"][-1]["email"] == "lead@example.com" and STATE["emails"][-1]["marketing"] is True, STATE["emails"]
    assert page.locator(".locked").count() >= 1
    ok("gate: free, Google and email shown; email sent, fixes stay locked until the link is opened")
    page.keyboard.press("Escape")

    scans.clear()
    page.goto(SITE + "?url=" + SITE + "&r=" + GOOD_TOKEN, wait_until="networkidle")
    page.wait_for_function("() => typeof DATA !== 'undefined' && DATA && ISSUES.length > 0", timeout=90000)
    page.wait_for_function("() => document.querySelectorAll('.locked').length === 0", timeout=20000)
    assert "r=" not in page.url and page.locator("#exportBtn").inner_text() == "Download the fix guide"
    assert page.locator("#ubar.hide").count() == 1 and page.locator(".aglock").count() == 0
    assert page.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('aiSiteScan.open.v1')))") == ["local.aisitescan.test"]
    with page.expect_download() as dl:
        page.click("#exportBtn")
    assert dl.value.suggested_filename == "ai-fix-guide-local.aisitescan.test.md"
    page.screenshot(path=SHOTS + "/email_link_open.png")
    ok("email link: every fix opens, the link leaves the address bar, the guide downloads")
    page.goto(SITE + "?r=bad.token", wait_until="networkidle"); page.wait_for_timeout(500)
    assert "not valid" in page.locator("#toast").inner_text()
    ok("email link: a bad link says so")
    page.evaluate("() => localStorage.removeItem('aiSiteScan.open.v1')")

    page.goto(SITE + "?url=" + SITE, wait_until="networkidle")
    page.wait_for_function("() => typeof DATA !== 'undefined' && DATA && ISSUES.length > 0", timeout=90000)
    assert page.locator(".locked").count() >= 1
    page.locator('[data-act="buy"]').first.click(); page.wait_for_selector("#payDlg[open]")
    with page.expect_navigation(timeout=30000):
        page.click("#gateGoogleBtn")  # the fake Google login comes back to /?login=google
    page.wait_for_function("() => typeof CUR !== 'undefined' && CUR && CUR.report_id", timeout=60000)
    page.wait_for_function("() => document.querySelectorAll('.locked').length === 0", timeout=20000)
    assert "login=" not in page.url and STATE["unlocks"] == 1
    for _ in range(20):
        if STATE["saved"]: break
        page.wait_for_timeout(250)
    assert STATE["saved"] and STATE["guide_len"] > 500 and STATE["save_email"] is True, STATE
    page.screenshot(path=SHOTS + "/after_google.png")
    ok("google: back from the login, the same scan opens in full, report saved and emailed (%d chars)" % STATE["guide_len"])
    g = STATE["guide_md"]
    assert "AI agents: make the page usable" in g and 'aria-label="TODO: what this does"' in g and "priceCurrency" in g and "Label every form field" in g, g[-3000:]
    ok("report: agent fixes with code are in the saved guide")

    page.click("#tabAcct"); page.wait_for_selector("#acctReports .rrow")
    assert page.locator("#tabAcct").inner_text() == "My sites"
    assert "free" in page.locator("#acctPlan").inner_text() and "Receipts" not in page.inner_text("body")
    page.screenshot(path=SHOTS + "/account.png", full_page=True)
    page.click("#acctReports [data-open]"); page.wait_for_selector("#guideDlg[open]")
    assert "saved" in page.locator("#guideText").inner_text()
    ok("My sites: report listed and opens, no receipts or plans")
    page.keyboard.press("Escape")

    before = STATE["unlocks"]
    def later_scan(route, request):  # a scan in the same minute counts as the same result; make this one new
        resp = route.fetch(); d = resp.json(); d["scanned_at"] = "2030-01-01 00:00 UTC"
        route.fulfill(response=resp, json=d)
    page.route("**/api/scan?**", later_scan)
    page.click("#acctReports [data-rescan]")
    for _ in range(120):
        if STATE["unlocks"] > before: break
        page.wait_for_timeout(500)
    assert STATE["unlocks"] == before + 1, STATE
    page.wait_for_timeout(800)
    assert page.locator("#payDlg[open]").count() == 0 and page.locator(".locked").count() == 0 and STATE["save_email"] is False
    ok("logged in: a new scan opens in full by itself, saved without a second email")

    # 4.1: every other page shows the same account button, from the summary the home page saved
    me = page.evaluate("() => JSON.parse(localStorage.getItem('aiSiteScan.me.v1'))")
    assert me and me["email"] and me["plan"], me
    for path in ["/terms", "/sample", "/compare"]:
        page.goto(BASE + path); page.wait_for_selector("#acctWrap:not(.hide)")
        assert page.locator("#tabAcct").inner_text() == "My sites", path
        assert page.locator("#acctName").inner_text() == me["email"].split("@")[0], path
    page.click("#acctChip"); assert page.locator("#acctMenu:not(.hide)").count() == 1
    page.keyboard.press("Escape"); assert page.locator("#acctMenu.hide").count() == 1
    f = page.eval_on_selector(".scanband form", "f => [f.getAttribute('action'), f.method, f.querySelector('input').name]")
    assert f == ["/", "get", "url"], f
    page.screenshot(path=SHOTS + "/sample-logged-in.png")
    ok("other pages: same header with the account button, scan box at the end")
    page.goto(BASE + "/?view=history"); page.wait_for_selector("#viewHistory:not(.hide)")
    assert "view=" not in page.url
    ok("History link from the other pages opens History")

    page.goto(BASE + "/"); page.click("#tabAcct"); page.wait_for_selector("#logoutBtn:not(.hide)")
    assert page.evaluate("() => JSON.parse(localStorage.getItem('aiSiteScan.history.v1') || '[]').length") > 0
    page.click("#logoutBtn"); page.wait_for_function("() => document.querySelector('#tabAcct').textContent === 'Log in'")
    gone = page.evaluate("() => ['aiSiteScan.me.v1', 'aiSiteScan.history.v1', 'aiSiteScan.done.v1', 'aiSiteScan.open.v1'].map(k => localStorage.getItem(k))")
    assert gone == [None, None, None, None], gone
    assert page.locator("#hcount.hide").count() == 1 and page.locator("#viewScan:not(.hide)").count() == 1 and page.locator("#out.hide").count() == 1
    page.click("#tabHistory"); assert "No scans yet" in page.locator("#hlist").inner_text()
    page.goto(BASE + "/about"); assert page.locator("#acctWrap.hide").count() == 1 and page.locator("#tabAcct").inner_text() == "Log in"
    assert page.locator("#hcount.hide").count() == 1
    ok("log out removes the scan history from this browser (home and other pages)")

    page.evaluate("""() => { localStorage.setItem('sb-fake-auth-token', JSON.stringify({access_token: 'tok-a@b.co', user: {email: 'a@b.co'}}));
                             localStorage.setItem('aiSiteScan.me.v1', JSON.stringify({email: 'a@b.co', plan: 'Logged in', sites: 0})); }""")
    page.goto(BASE + "/about"); page.wait_for_selector("#acctWrap:not(.hide)")
    assert page.locator("#amAdmin.hide").count() == 1  # not the owner: no admin link
    page.click("#acctChip"); page.click("#acctMenu a.amout")
    page.wait_for_function("() => !localStorage.getItem('aiSiteScan.me.v1') && !localStorage.getItem('sb-fake-auth-token')")
    page.wait_for_function("() => !location.search.includes('logout')")
    ok("log out from the account menu of another page")

    page.evaluate("""() => { localStorage.setItem('sb-fake-auth-token', JSON.stringify({access_token: 'tok-o', user: {email: 'Daniel.Rojansky@gmail.com'}}));
                             localStorage.setItem('aiSiteScan.me.v1', JSON.stringify({email: 'Daniel.Rojansky@gmail.com', plan: 'Logged in', sites: 0})); }""")
    page.goto(BASE + "/about"); page.wait_for_selector("#acctWrap:not(.hide)")
    page.click("#acctChip"); assert page.locator("#acctMenu a#amAdmin:not(.hide)").get_attribute("href") == "/admin"
    for who, shown in [("visitor@example.com", False), ("daniel.rojansky@gmail.com", True)]:
        STATE["email"] = who
        page.evaluate("e => localStorage.setItem('sb-fake-auth-token', JSON.stringify({access_token: 'tok-' + e, user: {email: e}}))", who)
        page.goto(BASE + "/"); page.wait_for_selector("#acctWrap:not(.hide)")
        page.click("#acctChip")
        assert page.locator("#acctMenu #amAdmin:not(.hide)").count() == (1 if shown else 0), who
        if shown:
            page.click("#amAdmin"); page.wait_for_url("**/admin")
    STATE.pop("email", None)
    page.evaluate("() => { localStorage.removeItem('sb-fake-auth-token'); localStorage.removeItem('aiSiteScan.me.v1'); }")
    ok("the admin panel link shows only in the owner's account menu (home and other pages)")
    b.close()

print("errors:", errors or "none")
sys.exit(1 if errors else 0)
