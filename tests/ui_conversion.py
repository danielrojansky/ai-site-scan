"""Browser test of the measurement and landing changes (4.2.0): Google Consent Mode v2, the internal flag,
the funnel events, the landing page examples, and no jump when a scan link opens.
Run like ui_flow.py: `python3 tests/devserver.py . 8765` must be running. Needs Playwright with Chromium."""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://local.aisitescan.test:8765"
CFG = {"site": BASE + "/", "paywall": False, "posthog": None, "email": False,
       "ads": {"id": "AW-1", "scan": "S", "purchase": "P", "checkout": "C", "lead": "L"}}
errors = []
ok = lambda m: print("ok", m)

def consent_calls(page):
    return page.evaluate("""() => (window.dataLayer || []).filter(a => a[0] === 'consent').map(a => [a[1], a[2].ad_storage])""")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server", "--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 800})
    ctx.route("**/api/config", lambda r, q: r.fulfill(json=CFG))
    ctx.route("**/www.googletagmanager.com/**", lambda r, q: r.fulfill(body="", content_type="text/javascript"))
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    # Consent Mode: the tag loads before a choice, with storage denied; Accept grants it; conversions still go out before a choice
    page.goto(BASE + "/", wait_until="networkidle")
    assert page.evaluate("() => typeof window.gtag === 'function'")
    assert consent_calls(page) == [["default", "denied"]], consent_calls(page)
    page.evaluate("() => adConv('scan')")
    assert page.evaluate("() => window.dataLayer.some(a => a[0] === 'event' && a[1] === 'conversion' && a[2].send_to === 'AW-1/S')")
    page.click('[data-consent="yes"]')
    assert consent_calls(page)[-1] == ["update", "granted"], consent_calls(page)
    page.reload(wait_until="networkidle")
    assert consent_calls(page) == [["default", "denied"], ["update", "granted"]], consent_calls(page)
    ok("consent mode: denied by default, tag still loads, Accept grants, the choice is kept")

    # Internal flag: ?internal=1 marks the browser, leaves the address clean, and stops Ads conversions
    page.goto(BASE + "/?internal=1", wait_until="networkidle")
    assert "internal" not in page.url and page.evaluate("() => localStorage.getItem('aiSiteScan.internal.v1')") == "1"
    page.evaluate("() => { window.dataLayer.length = 0; adConv('scan'); }")
    assert not page.evaluate("() => window.dataLayer.some(a => a[0] === 'event' && a[1] === 'conversion')")
    page.goto(BASE + "/?internal=0", wait_until="networkidle")
    assert page.evaluate("() => localStorage.getItem('aiSiteScan.internal.v1')") is None
    ok("internal flag: set and cleared from the address, no Ads conversion while set")

    # Sales from sync go to Google Ads once per Polar order, with the order ID
    page.evaluate("() => { window.dataLayer.length = 0; localStorage.removeItem('aiSiteScan.adsales.v1'); sendSales({sales: [{id: 'ord-9', value: 19}]}); sendSales({sales: [{id: 'ord-9', value: 19}]}); }")
    conv = page.evaluate("() => window.dataLayer.filter(a => a[0] === 'event' && a[1] === 'conversion').map(a => [a[2].send_to, a[2].value, a[2].transaction_id])")
    assert conv == [["AW-1/P", 19, "ord-9"]], conv
    ok("sales: one Google Ads purchase per order, with the order ID")

    # Funnel events: typing in the address box and reaching the pricing section, each once per page
    page.evaluate("() => { window.__ev = []; const t = track; window.track = (e, p) => { window.__ev.push(e); t(e, p); }; }")
    page.fill("#u", "exa"); page.fill("#u", "example.com")
    page.locator("#pricing").scroll_into_view_if_needed(); page.wait_for_timeout(600)
    evs = page.evaluate("() => window.__ev")
    assert evs.count("scan_typing") == 1 and evs.count("pricing_seen") == 1, evs
    ok("events: scan_typing and pricing_seen, once each")

    # Landing pages show an example that matches the ad, with the mascot kept
    for path, want in [("/llms-txt", "404 Not Found"), ("/ai-robots-txt", "GPTBot")]:
        page.goto(BASE + path, wait_until="networkidle")
        txt = page.evaluate("() => [...document.querySelectorAll('#hero .xray [data-t]')].map(e => e.dataset.t).join(' ')")
        assert want in txt, (path, txt[:200])
        assert page.locator("#hero .xray #heroBot").count() == 1 and page.locator("#hero .xshop").count() == 0
        assert page.locator("#hero .xray").get_attribute("aria-label").startswith("Example")
        page.locator("#hero").screenshot(path=f"/tmp/hero{path.replace('/', '_')}.png")
    page.goto(BASE + "/", wait_until="networkidle")
    assert page.locator("#hero .xshop").count() == 1
    ok("landing pages: llms.txt and robots.txt examples, home keeps the store")

    # A scan link opens with the short hero: no jump before the report
    page.route("**/api/scan?**", lambda r, q: r.fulfill(status=500, json={"error": "test"}))
    page.goto(BASE + "/?url=example.com")
    assert page.evaluate("() => document.getElementById('hero').classList.contains('compact')")
    ok("scan link: the hero is short from the first paint")
    b.close()

print("errors:", errors or "none")
sys.exit(1 if errors else 0)
