#!/usr/bin/env python3
"""Put every internal page in the shared shell of the home page.

Usage:  python3 tools/pages.py [--version 4.1.0]

Each page keeps its own <head> (title, meta, JSON-LD) and its own content.
This script writes the parts that must look the same on every page:
the dark header with the account button, the dark title band, the page body,
the scan box band and the footer. Run it again after you change a page or
this shell. It reads both the old layout (before 4.1) and its own output.
"""
import argparse
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# name: (path, table of contents, lead when the page has none)
PAGES = {
    "pricing": ("/pricing", False, None),
    "compare": ("/compare", False, None),
    "how-we-test": ("/how-we-test", True, None),
    "sample": ("/sample", False, None),
    "about": ("/about", False, None),
    "contact": ("/contact", False, None),
    "terms": ("/terms", True, "The rules for using AI Site Scan, your account and the reports you buy."),
    "privacy": ("/privacy", True, "What data we collect and why, who processes it, how long we keep it, and your rights."),
    "refund": ("/refund", True, "How reports are delivered, how to cancel Pro, and how refunds work."),
}
TOPLINKS = [("/sample", "Sample report"), ("/compare", "Compare"), ("/pricing", "Pricing")]
FLINKS = [("/sample", "Sample report"), ("/compare", "Compare tools"), ("/how-we-test", "How we test"), ("/pricing", "Pricing"),
          ("/about", "About"), ("/contact", "Contact"), ("/terms", "Terms"), ("/privacy", "Privacy"),
          ("/refund", "Refunds and delivery"), ("/llms-txt", "llms.txt checker"), ("/ai-robots-txt", "AI robots.txt checker")]
EXAMPLES = ["react.dev", "anthropic.com", "excalidraw.com"]
GLOBE = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
         '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>')
LOUPE = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>')
CHEVRON = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
           '<path d="m6 9 6 6 6-6"/></svg>')


def cur(path, here):
    return ' aria-current="page"' if path == here else ""


def header(here):
    top = "".join(f'<a href="{p}"{cur(p, here)}>{t}</a>' for p, t in TOPLINKS)
    return f"""<a class="skip" href="#content">Skip to content</a>
<header class="top">
  <div class="col">
    <a class="brand" href="/" aria-label="AI Site Scan home"><span class="dot"></span><span class="t">AI Site Scan</span></a>
    <nav class="toplinks" aria-label="Main">{top}</nav>
    <nav class="nav" aria-label="Views"><a href="/">Scan</a><a href="/?view=history">History<span class="count hide" id="hcount">0</span></a><a href="/?view=reports" id="tabAcct">Log in</a></nav>
    <div class="acctwrap hide" id="acctWrap">
      <button type="button" id="acctChip" aria-haspopup="menu" aria-expanded="false" aria-controls="acctMenu" aria-label="Account menu"><span class="av" id="acctAv" aria-hidden="true"></span><span class="an"><b id="acctName"></b><small id="acctPlanLbl"></small></span>{CHEVRON}</button>
      <div class="amenu hide" id="acctMenu" role="menu" aria-label="Account">
        <div class="amhead"><b id="amName"></b><span id="amEmail"></span><div class="ambadges" id="amBadges"></div></div>
        <a role="menuitem" href="/?view=reports">My sites</a>
        <a role="menuitem" href="/?view=receipts">Receipts and subscription</a>
        <a role="menuitem" href="/pricing" class="ampro" id="amPro">Upgrade to Pro, $29 a month</a>
        <a role="menuitem" href="/admin" class="hide" id="amAdmin">Admin panel</a>
        <a role="menuitem" href="/?logout=1" class="amout">Log out</a>
      </div>
    </div>
  </div>
</header>"""


def scanband():
    chips = "\n        ".join(f'<a class="chip" href="/?url={e}">{e}</a>' for e in EXAMPLES)
    return f"""<section class="scanband" id="scan" aria-labelledby="scanH">
  <div class="col">
    <div>
      <h2 id="scanH">See your website the way AI sees it.</h2>
      <p class="sl">Most AI tools read your raw HTML and skip what scripts draw. Scan free in 3 seconds and see what they miss.</p>
    </div>
    <div>
      <form class="scan" action="/" method="get">
        <div class="inputwrap">{GLOBE}<input id="su" name="url" type="text" inputmode="url" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="yoursite.com" aria-label="Website address" required></div>
        <button type="submit">{LOUPE}Scan</button>
      </form>
      <div class="examples">Free, no login. Try
        {chips}
      </div>
    </div>
  </div>
</section>"""


def footer(here, version, notes):
    links = " · ".join(f'<a href="{p}"{cur(p, here)}>{t}</a>' for p, t in FLINKS)
    extra = "".join(f'<p class="fnote">{n}</p>' for n in notes)
    return (f'<footer><nav class="flinks" aria-label="Site links">{links}</nav>'
            '<p class="fbiz">© 2026 Daniel Rojansky (Daniel Consulting), Israel · <a href="mailto:support@getaisitescan.com">support@getaisitescan.com</a>'
            ' · Payments by Polar, our merchant of record</p>A higher score means AI finds your site easier to read. It does not promise citations.'
            f'<span class="ver">v{version}</span>{extra}</footer>')


def slug(text):
    t = re.sub(r"<[^>]+>", "", text)
    t = html.unescape(t).lower()
    t = re.sub(r"^\d+\.\s*", "", t)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60] or "section"


def add_ids(body):
    """Give every h2 an id, and return the list for the table of contents."""
    toc, used = [], set()

    def fix(m):
        attrs, inner = m.group(1), m.group(2)
        idm = re.search(r'\sid="([^"]+)"', attrs)
        hid = idm.group(1) if idm else slug(inner)
        while hid in used:
            hid += "-2"
        used.add(hid)
        toc.append((hid, re.sub(r"<[^>]+>", "", inner)))
        return f'<h2{attrs}>{inner}</h2>' if idm else f'<h2 id="{hid}"{attrs}>{inner}</h2>'

    return re.sub(r"<h2((?:\s[^>]*)?)>(.*?)</h2>", fix, body), toc


def one(rx, text, flags=re.S):
    m = re.search(rx, text, flags)
    return m.group(1).strip() if m else None


def parse_old(page, body):
    """The layout before 4.1: <main class="wrap"><article class="card"> ... </article></main>."""
    notes = []
    fm = re.search(r"<footer>(.*?)</footer>", body, re.S)
    if fm:
        for p in re.findall(r"<p>(.*?)</p>", fm.group(1), re.S):
            if not p.startswith("©") and "merchant of record" not in p:
                notes.append(p.strip())
    if page == "sample":
        band = one(r'<section class="band"[^>]*>(.*?)</section>', body)
        d = {"kick": one(r'<p class="kick">(.*?)</p>', band), "h1": one(r"<h1[^>]*>(.*?)</h1>", band),
             "lead": one(r'<p class="lead">(.*?)</p>', band), "stats": one(r'(<div class="stats">.*?</div>)\s*</div>\s*$', band) or "",
             "content": one(r'<article class="card">(.*?)</article>', body), "aside": one(r"<aside>(.*?)</aside>", body), "notes": notes}
        return d
    art = one(r'<article class="card">(.*)</article>', body)
    h1 = one(r"<h1[^>]*>(.*?)</h1>", art)
    meta = one(r'<p class="meta">(.*?)</p>', art)
    rest = re.sub(r"^.*?<p class=\"meta\">.*?</p>\s*", "", art, count=1, flags=re.S)
    lead = None
    m = re.match(r'<p class="lead">(.*?)</p>\s*', rest, re.S)
    if m:
        lead, rest = m.group(1).strip(), rest[m.end():]
    kick = (meta or "").replace(" · by ", ", by ")
    return {"kick": kick, "h1": h1, "lead": lead, "stats": "", "content": rest, "aside": None, "notes": notes}


def parse_new(page, body):
    band = one(r'<section class="pband"[^>]*>(.*?)</section>', body)
    return {"kick": one(r'<p class="kick">(.*?)</p>', band), "h1": one(r'<h1 id="pageH">(.*?)</h1>', band),
            "lead": one(r'<p class="lead">(.*?)</p>', band), "stats": one(r"<!--stats-->(.*?)<!--/stats-->", band) or "",
            "content": one(r"<!--content-->(.*?)<!--/content-->", body), "aside": one(r"<!--aside-->(.*?)<!--/aside-->", body),
            "notes": re.findall(r'<p class="fnote">(.*?)</p>', body, re.S)}


def clean_content(c):
    c = re.sub(r'\s*<a class="cta[^"]*" href="[^"]*">[^<]*</a>', "", c)        # the scan box at the end replaces these
    c = c.replace('<div style="overflow-x:auto">', '<div class="tw">')
    return c.strip()


def build(page, version):
    path = ROOT / f"{page}.html"
    src = path.read_text(encoding="utf-8")
    here, want_toc, lead_default = PAGES[page]
    head, body = src.split("</head>", 1)
    d = parse_new(page, body) if 'class="pband"' in body else parse_old(page, body)
    if not d["h1"] or d["content"] is None:
        sys.exit(f"{page}: could not read the page content")

    head = re.sub(r"\s*<style>.*?</style>", "", head, flags=re.S)
    head = re.sub(r'\s*<link rel="stylesheet" href="/assets/site\.css[^"]*">', "", head)
    head = re.sub(r'\s*<script src="/assets/site\.js[^"]*" defer></script>', "", head)
    head = head.rstrip() + f'\n<link rel="stylesheet" href="/assets/site.css?v={version}">\n<script src="/assets/site.js?v={version}" defer></script>\n'

    content = clean_content(d["content"])
    content, toc = add_ids(content)
    if page == "pricing" and 'class="plansnote"' not in content:
        content = content.replace("</div>\n<h2", '</div>\n<div class="plansnote"><p><b>Every plan starts with a free scan.</b> You see your score and every issue before you pay.</p>'
                                  '<a class="btn" href="#scan">Scan your site free</a></div>\n<h2', 1)
    lead = d["lead"] or lead_default
    lead_html = f'\n    <p class="lead">{lead}</p>' if lead else ""
    stats_html = f'\n    <!--stats-->{d["stats"]}<!--/stats-->' if d["stats"] else ""

    if page == "sample":
        aside = (d["aside"] or "").strip()
        aside = aside.replace('<a class="cta" href="/" style="display:block;text-align:center">', '<a class="btn" href="#scan">')
        aside = aside.replace('<h2 style="color:#fff">', "<h2>").replace('<p style="font-size:13px;margin-bottom:0">', '<p class="fine">')
        aside = aside.replace(' style="color:#9fe8f2"', "").replace('<span style="color:var(--muted)">', "<span>")
        main_inner = (f'<div class="col pbody withside">\n<article class="report prose">\n<!--content-->\n{content}\n<!--/content-->\n</article>\n'
                      f'<aside aria-label="Get this report">\n<!--aside-->\n{aside}\n<!--/aside-->\n</aside>\n</div>')
    elif want_toc and len(toc) >= 3:
        items = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in toc)
        main_inner = (f'<div class="col pbody withtoc">\n<nav class="toc" aria-label="On this page"><p>On this page</p><ol>{items}</ol></nav>\n'
                      f'<article class="prose">\n<!--content-->\n{content}\n<!--/content-->\n</article>\n</div>')
    else:
        main_inner = f'<div class="col pbody">\n<article class="prose">\n<!--content-->\n{content}\n<!--/content-->\n</article>\n</div>'

    out = f"""{head}</head>
<body class="pg-{page}">
{header(here)}
<main id="content">
<section class="pband" aria-labelledby="pageH">
  <div class="col">
    <h1 id="pageH">{d["h1"]}</h1>{lead_html}
    <p class="kick">{d["kick"]}</p>{stats_html}
  </div>
</section>
{main_inner}
{scanband()}
</main>
{footer(here, version, d["notes"])}
</body>
</html>
"""
    path.write_text(out, encoding="utf-8")
    return len(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=None)
    a = ap.parse_args()
    version = a.version or re.search(r'APP_VERSION\s*=\s*"([\d.]+)"', (ROOT / "index.html").read_text()).group(1)
    for p in PAGES:
        print(f"{p}.html", build(p, version))


if __name__ == "__main__":
    main()
