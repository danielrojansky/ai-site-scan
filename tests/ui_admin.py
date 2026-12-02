"""Admin page UI test in a real browser, with /api/admin and /api/config mocked. Run: python3 tests/ui_admin.py [ROOT]"""
import json, os, sys, threading, time, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(SimpleHTTPRequestHandler, directory=ROOT))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
now = time.time()
STATS = {"ok": True, "days": 30, "scans": 42, "fresh": 30, "failed": 2, "sites": 12, "visitors": 9, "logged_in": 3, "avg_score": 58, "leads": 4, "leads_marketing": 2, "leads_total": 5,
  "per_day": [{"day": time.strftime("%Y-%m-%d"), "scans": 20, "sites": 7}], "top_hosts": [{"host": "a.com", "scans": 9, "last_at": "2026-12-02T10:00:00Z", "last_score": 71}, {"host": "<b>x.com", "scans": 1, "last_at": "2026-12-01T10:00:00Z", "last_score": None}],
  "countries": [{"country": "IL", "scans": 30}]}
LEADS = [{"email": "yes@x.com", "host": "a.com", "score": 71, "reminder": True, "marketing": True, "marketing_at": "2026-12-02T10:00:00Z", "unsubscribed_at": None, "requests": 1, "country": "IL", "created_at": "2026-12-02T10:00:00Z", "last_at": "2026-12-02T10:00:00Z"},
         {"email": "no@x.com", "host": "b.com", "score": 40, "reminder": False, "marketing": False, "marketing_at": None, "unsubscribed_at": None, "requests": 2, "country": "US", "created_at": "2026-12-01T10:00:00Z", "last_at": "2026-12-01T10:00:00Z"}]
ROLE = {"v": "owner"}; unsub = []
def handle(route):
    u = route.request.url
    if "/api/config" in u: return route.fulfill(json={"supabase": {"url": "https://rhbhkeuvftqwjjoyzseh.supabase.co", "key": "sb_publishable_x"}})
    if "/api/admin" in u:
        if ROLE["v"] != "owner": return route.fulfill(status=403, json={"error": "This page is only for the site owner."})
        a = u.split("do=")[1].split("&")[0]
        if a == "stats": return route.fulfill(json=STATS)
        if a == "scans": return route.fulfill(json={"ok": True, "rows": [{"created_at": "2026-12-02T18:30:00Z", "host": "a.com", "url": "https://a.com", "status": 200, "score": 71, "cached": False, "fresh": False, "country": "IL", "email": "buyer@x.com", "visitor": "ab", "duration_ms": 9000}]})
        if a == "leads": return route.fulfill(json={"ok": True, "rows": LEADS})
        if a == "users": return route.fulfill(json={"ok": True, "rows": [{"email": "buyer@x.com", "plan": "single", "orders": 1, "refunded": 0, "credits_used": 1, "credits_total": 1, "reports": 1, "sites": "a.com", "created_at": "2026-12-01T10:00:00Z", "provider": "email"}]})
        if a == "unsubscribe": unsub.append(route.request.post_data); LEADS[0]["unsubscribed_at"] = "2026-12-02T19:00:00Z"; return route.fulfill(json={"ok": True, "updated": 1})
    if "supabase.co" in u: return route.fulfill(status=500, json={})
    return route.continue_()
sess = {"access_token": "tok", "refresh_token": "r", "token_type": "bearer", "expires_in": 3600, "expires_at": int(now) + 3600, "user": {"id": "u1", "email": "daniel.rojansky@gmail.com"}}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-proxy-server"])
    errs = []
    # 1. not logged in
    pg = b.new_page(); pg.route("**/*", handle); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base + "/admin.html"); pg.wait_for_selector("text=Log in with the owner account first")
    # 2. owner
    ctx = b.new_context(viewport={"width": 1280, "height": 1000}); pg = ctx.new_page(); pg.route("**/*", handle); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script(f"localStorage.setItem('sb-rhbhkeuvftqwjjoyzseh-auth-token', {json.dumps(json.dumps(sess))})")
    pg.goto(base + "/admin.html"); pg.wait_for_selector("#tiles .tile")
    assert "42" in pg.inner_text("#tiles"), pg.inner_text("#tiles")
    assert pg.locator("#chart .c").count() == 30
    assert "<b>x.com" in pg.inner_text("#topT") and pg.locator("#topT b").count() == 0  # escaped
    pg.screenshot(path="/tmp/ui-admin-overview.png", full_page=True)
    pg.click("button[data-tab=leads]"); assert pg.locator("#leadsT tbody tr").count() == 2
    pg.check("#mktOnly"); assert pg.locator("#leadsT tbody tr").count() == 1
    pg.screenshot(path="/tmp/ui-admin-leads.png")
    with pg.expect_download() as dl: pg.click("[data-pane=leads] [data-csv=leads]")
    text = open(dl.value.path(), encoding="utf-8-sig").read(); assert text.startswith("Email,Site") and "yes@x.com" in text and "no@x.com" not in text, text
    pg.once("dialog", lambda d: d.accept()); pg.click("[data-unsub='yes@x.com']"); pg.wait_for_timeout(400)
    assert unsub and "yes@x.com" in unsub[0]; assert "Unsubscribed" in pg.inner_text("#leadsT") or pg.locator("#leadsT tbody tr").count() == 1
    pg.click("button[data-tab=scans]"); assert "buyer@x.com" in pg.inner_text("#scansT") and "20:30" in pg.inner_text("#scansT"), pg.inner_text("#scansT")
    pg.click("button[data-tab=users]"); assert "single" in pg.inner_text("#usersT")
    pg.click("button[data-tab=sites]"); pg.click("#sitesT th[data-sort=host]"); assert pg.locator("#sitesT tbody tr").count() == 2
    # 3. another account
    ROLE["v"] = "other"; pg2 = ctx.new_page(); pg2.route("**/*", handle); pg2.goto(base + "/admin.html"); pg2.wait_for_selector("text=only for the site owner")
    assert not errs, errs
    b.close()
print("admin UI tests passed")
