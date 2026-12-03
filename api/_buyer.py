"""Buyer facts: can an AI shopping agent find what it compares before it picks a seller?

Price, reviews, return or cancellation terms, warranty, and what an intro price becomes later.
Why these five: a16z and The Prompting Company ran 11,307 agent tests (Oct 22 to Nov 8, 2026). Agents picked mostly on
price and reviews, and worked out the full cost, with returns and warranty.
https://a16z.com/welcome-to-the-b2a-economy-how-agents-buy/

Pure functions, tested offline. A page that sells nothing is never flagged. Wording is checked in English and Hebrew; in other languages only the price is.
"""

from __future__ import annotations

import re

MAX_TEXT = 200_000
_PRODUCT = {"product", "productgroup", "productmodel", "individualproduct", "vehicle", "car"}
_DIGITAL = {"softwareapplication", "webapplication", "mobileapplication", "videogame"}
_SERVICE = {"service", "financialproduct", "course", "event"} | _DIGITAL
_ARTICLE = {"article", "blogposting", "newsarticle", "techarticle", "report", "scholarlyarticle", "jobposting"}
_OFFER = {"offer", "aggregateoffer"}
# Other products on the page (related items, lists, the subject of a review). Their facts are not this product's facts.
_ELSEWHERE = {"itemlistelement", "isrelatedto", "issimilarto", "isaccessoryorsparepartfor", "isconsumablefor", "itemreviewed"}

_SYM = r"(?:US\$|C\$|A\$|R\$|[$€£₪¥₹₩₺₽₴฿₫₱]|zł|Kč|kr\.?|CHF|USD|EUR|GBP|ILS|NIS|AUD|CAD|ש\"ח|ש״ח)"
_NUM = r"\d[\d.,]*"
_PRICE = rf"(?:(?<![A-Za-z]){_SYM}\s?{_NUM}|\b{_NUM}\s?{_SYM}(?![A-Za-z]))"
# "$50 million", "$120k", "$3B" are not prices of something for sale
PRICE_RE = re.compile(_PRICE + r"(?!\s?(?:[kmb]n?\b|million|billion|trillion|thousand|מיליון|מיליארד|אלף))", re.I)
_PER = re.compile(_PRICE + r"\s*(?:/|per\b|a\b|each\b|every\b)\s*(?:\w+\s*/\s*)?(?:mo\b|month|yr\b|year|week|user|seat|לחודש|חודש|שנה)"
                  + "|" + _PRICE + r"\s*(?:לחודש|לשנה|בחודש|בשנה)", re.I)
# "Checkout" alone is left out: it is also the name of payment products (Stripe Checkout)
_BUY = re.compile(r"\b(?:add to (?:cart|bag|basket|trolley)|buy (?:it )?now|order now|shop now|subscribe now|pre-?order"
                  r"|book now|buy tickets?|choose (?:a |your )?plan|select plan)\b"
                  r"|הוס(?:ף|פה|יפו|יפי) ל(?:סל|עגלה)|קנ(?:ה|ו|י|ייה|יה) עכשיו|לרכישה|הזמ(?:ן|ינו|נה) עכשיו|לתשלום", re.I)
_CART = re.compile(r"\b(?:add to|view|your|shopping) (?:cart|bag|basket|trolley)\b|הוס(?:ף|פה|יפו|יפי) ל(?:סל|עגלה)|(?:סל|עגלת) (?:ה)?קניות", re.I)
_CART_HREF = re.compile(r"/(?:cart|basket|shopping-?bag)(?:[/?#.]|$)", re.I)
_PLANS = re.compile(r"\b(?:pricing|plans|sign up|start (?:for )?free|free trial|get started)\b|מחירון|מסלולים|הרשמה", re.I)

_DUR = r"(?:\d+|one|two|three|six|seven|ten|twelve|fourteen|thirty|sixty|ninety)[- ]?(?:calendar |business )?(?:day|week|month|year)s?"
_TERMS = re.compile(
    rf"\b{_DUR}\b[^.]{{0,40}}\b(?:returns?|refunds?|money[- ]back|exchanges?|cancel)"
    rf"|\b(?:returns?|refunds?|refunded|exchanges?|cancel(?:led|ed|lation)?)\b[^.]{{0,40}}\b{_DUR}\b"
    r"|\bfree (?:returns?|cancell?ation)\b|\bmoney[- ]back\b|\bno (?:returns|refunds)\b|\bnon-?refundable\b|\bfinal sale\b"
    r"|\bcancel (?:at )?any ?time\b|\b(?:full|partial) refunds?\b"
    r"|(?:החזר(?:ה|ות|ים)?|להחזיר|ביטול|לבטל|החלפ(?:ה|ות))[^.]{0,40}\d+ (?:יום|ימים|ימי)|\d+ (?:יום|ימים|ימי)[^.]{0,40}(?:החזר|ביטול|החלפ)"
    r"|החזר כספי|החזר מלא|ביטול בכל עת|ללא החזרות", re.I)
_TERMS_LINK = re.compile(r"\b(?:returns?|refunds?|cancell?ations?)\b|החזר(?:ות|ה|ים)|ביטול(?:י)? (?:עסק|הזמנ)|מדיניות ביטול", re.I)
_WARRANTY = re.compile(r"(?<!without )(?<!without any )(?<!disclaims all )\bwarrant(?:y|ies)\b|\blifetime guarantee\b"
                       rf"|\b{_DUR} guarantee\b|\bguaranteed for (?:\d+|life)"
                       r"|(?:שנת|שנות|חודשי|תעודת|כתב|כולל) אחריות|אחריות (?:יצרן|יבואן|מלאה|ל(?:שנ|\d)|של)|\d+ (?:שנים|חודשים) אחריות", re.I)
_REVIEWS = re.compile(r"\b(?!0\b)\d[\d,.]*k?\+? (?:[a-z]+ ){0,2}(?:reviews|ratings|review|rating)\b"
                      r"|\b[1-5](?:[.,]\d+)?\s?(?:/|out of)\s?5\b|\brated [1-5][.,]\d|\b(?:customer|verified) reviews\b|[★⭐]"
                      r"|(?<!\d)(?!0 )\d[\d,.]* (?:ביקורות|חוות דעת|דירוגים)|ביקורות (?:לקוחות|גולשים)|לקוחות (?:ממליצים|מספרים)", re.I)
_NO_REVIEWS = re.compile(r"\bno reviews(?: yet)?\b|\bbe the first to (?:write a )?review\b|אין (?:עדיין )?(?:ביקורות|חוות דעת)", re.I)

_FIRST = (r"(?:(?:for |in |on )?(?:the |your )?first (?:(?:\d+|two|three|six|twelve) )?(?:year|month)s?"
          r"|intro(?:ductory)? (?:price|offer|rate|deal|pricing)|new customers? (?:only|price|offer)"
          r"|ל?(?:שנה|חודש) ה?ראשונ(?:ה|ים)?|ל?ב?(?:חודשיים|חודשים|שנה|חודש) הראשו(?:נים|נה|ן)|מחיר היכרות)")
_INTRO = re.compile(rf"(?P<a>{_PRICE}[^.!?]{{0,40}}?{_FIRST})|(?P<b>{_FIRST}[^.!?\d]{{0,30}}?{_PRICE})", re.I)
_NOT_INTRO = re.compile(r"(?:save|saved|saving|earn|earned|made|raised|revenue|worth|cost us|חסכ\w*|חיסכון)\W+(?:\w+\W+){0,3}$", re.I)
_LATER = re.compile(r"(?:\bthen\b|\bthereafter\b|\bafter(?:wards| that| the| your| \d)|\brenew(?:s|al|ed|ing)?\b|\bregular(?:ly)?\b"
                    r"|\bstandard (?:price|rate)|\b(?:rises|increases|goes up) to\b|\bfrom (?:month|year) \d|\bfull price\b"
                    r"|לאחר מכן|אחר כך|ואז|בחידוש|מחיר (?:רגיל|מלא)|מהחודש ה)", re.I)


def _list(v) -> list:
    return v if isinstance(v, list) else [] if v is None else [v]


def _types(node: dict) -> set[str]:
    return {str(t).rsplit("/", 1)[-1].lower() for t in _list(node.get("@type")) if t}


def _number(v) -> float | None:
    """A price or rating as a number. None for an empty or unreadable value."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"\d[\d.,]*", str(v))
    if not m:
        return None
    s = m.group(0).rstrip(".,")
    if re.search(r",\d{1,2}$", s):  # 29,99
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def _walk(node, out: list[dict], skip: bool, depth: int = 0) -> None:
    """Every JSON-LD node, nested ones included. With skip, nodes about other products are left out."""
    if len(out) >= 400 or depth > 10:
        return
    if isinstance(node, list):
        for x in node:
            _walk(x, out, skip, depth + 1)
    elif isinstance(node, dict):
        out.append(node)
        for k, v in node.items():
            if isinstance(v, (dict, list)) and not (skip and k.lower() in _ELSEWHERE):
                _walk(v, out, skip, depth + 1)


def _itemprops(soup, name: str) -> list[str]:
    return [str(el.get("content") or el.get_text(" ")).strip() for el in soup.find_all(attrs={"itemprop": name})[:20]]


def _meta(soup, *props: str) -> str:
    for p in props:
        el = soup.find("meta", attrs={"property": p})
        if el and (el.get("content") or "").strip():
            return el["content"].strip()
    return ""


def _in_text(value: float, text: str) -> bool:
    """Is this number in the visible text, in any usual spelling (1299, 1,299.00, 1.299,00, 1 299)?"""
    whole, cents = int(value), round((value - int(value)) * 100)
    sep = r"[.,\s  ]?"
    digits = f"{whole:,}".replace(",", sep)
    tail = rf"\s?[.,]?\s?{cents:02d}(?!\d)" if cents else r"(?!\d)"
    return re.search(rf"(?<!\d){digits}{tail}", text) is not None


def _intro(text: str) -> str | None:
    """The first intro price on the page when no later price is stated anywhere. None when there is nothing to flag."""
    first = None
    for m in _INTRO.finditer(text):
        if _NOT_INTRO.search(text[max(0, m.start() - 40):m.start()]) or not PRICE_RE.search(m.group(0)):
            continue
        first = first or re.sub(r"\s+", " ", m.group(0)).strip()
    if not first:
        return None
    for m in _LATER.finditer(text):
        # "then $20 a month", "renews at $20", "regular price $20", "$20 after that"
        if PRICE_RE.search(text[m.end():m.end() + 50]) or PRICE_RE.search(text[max(0, m.start() - 20):m.start()]):
            return None
    return first[:90]


def buyer_facts(soup, text: str, jsonld: list, lang: str | None = None) -> dict:
    """What a shopping agent can learn on this page. `jsonld` holds the parsed JSON-LD blocks, `text` the visible text."""
    text = text[:MAX_TEXT]
    every: list[dict] = []
    _walk(jsonld, every, skip=False)
    own: list[dict] = []
    _walk(jsonld, own, skip=True)

    products = [n for n in own if _types(n) & _PRODUCT]
    # variants and bundled parts repeat the product: one name, or one ProductGroup, is one product
    names = {str(n.get("name") or "").strip().lower() for n in products}
    grouped = any("productgroup" in _types(n) for n in products)
    og_product = _meta(soup, "og:type").lower() in ("product", "og:product", "product.item")
    micro_product = soup.find_all(attrs={"itemtype": re.compile(r"schema\.org/Product$", re.I)})
    single = og_product or grouped or len(names) == 1 or (not products and len(micro_product) == 1)
    nodes = own if single and products else every  # on a shop or list page, every listed product counts

    kinds: set[str] = set()
    for n in every:
        kinds |= _types(n)
    top: set[str] = set()
    for n in own:
        top |= _types(n)

    # --- price in the data ---
    prices, currency = [], False
    for n in nodes:
        for k in ("price", "lowPrice", "minPrice"):
            v = _number(n.get(k))
            if v is not None:
                prices.append(v)
                currency = currency or bool(n.get("priceCurrency") or n.get("currency"))
        if n.get("priceCurrency"):
            currency = True
    for v in [*_itemprops(soup, "price"), *_itemprops(soup, "lowPrice"), _meta(soup, "product:price:amount", "og:price:amount")]:
        if _number(v) is not None:
            prices.append(_number(v))
    currency = currency or any(_itemprops(soup, "priceCurrency")) or bool(_meta(soup, "product:price:currency", "og:price:currency"))
    offers = bool(kinds & _OFFER) or bool(prices)

    # --- price in the text ---
    seen = [m.group(0).strip() for m in PRICE_RE.finditer(text)]
    paid_text = [p for p in seen if (_number(p) or 0) > 0]
    price_text = bool(paid_text) or any(p > 0 and _in_text(p, text) for p in prices[:20])

    # --- does this page sell something? ---
    controls = " | ".join((el.get_text(" ").strip() or el.get("value") or el.get("aria-label") or "")[:80]
                          for el in soup.find_all(["a", "button", "input"])[:1500])
    buy = bool(_BUY.search(controls))
    cart = bool(_CART.search(controls)) or any(_CART_HREF.search(a["href"]) for a in soup.find_all("a", href=True)[:1500])
    recurring = bool(_PER.search(text))
    plans = recurring and bool(_PLANS.search(controls))
    article = bool(top & _ARTICLE) or _meta(soup, "og:type").lower() == "article"
    free_only = bool(prices) and not any(p > 0 for p in prices) and not paid_text
    if free_only or (article and not ((buy or cart) and offers)):
        kind = None
    elif single:
        kind = "product"
    elif products or micro_product or (kinds & _PRODUCT) or (cart and price_text):
        kind = "shop"
    elif (kinds & _SERVICE) or (plans and price_text):
        kind = "service"
    elif buy and price_text:
        kind = "shop"
    else:
        kind = None
    if kind == "product" and not (offers or price_text or buy or cart):
        kind = None  # a product described by its maker, not for sale here

    # --- reviews ---
    rated = False
    for n in nodes:
        if "aggregaterating" in _types(n) or "ratingValue" in n:
            count = [_number(n.get(k)) for k in ("reviewCount", "ratingCount") if n.get(k) is not None]
            rated = rated or (bool(_number(n.get("ratingValue"))) and (not count or any(count)))
        elif "review" in _types(n) and not article:
            rated = True
    rated = rated or any(_number(v) for v in _itemprops(soup, "ratingValue"))
    reviews_text = bool(_REVIEWS.search(_NO_REVIEWS.sub(" ", text)))

    # --- returns, cancellation, warranty ---
    returns_data = any("merchantreturnpolicy" in _types(n) or n.get("hasMerchantReturnPolicy") for n in every)
    terms_link = any(_TERMS_LINK.search(f"{a.get_text(' ')} {re.sub(r'[-_/]', ' ', a.get('href') or '')}")
                     for a in soup.find_all("a", href=True)[:1500])
    returns = "terms" if _TERMS.search(text) else "data" if returns_data else "link" if terms_link else "none"
    warranty = any("warrantypromise" in _types(n) or n.get("warranty") for n in nodes) or bool(_WARRANTY.search(text))

    return {
        # we know return, review and warranty wording in these languages only: elsewhere "not found" proves nothing
        "wording": (lang or "en").lower().replace("_", "-").split("-")[0] in ("en", "he", "iw"),
        "kind": kind,  # product (one item for sale), shop (several), service (plans or a service), None (sells nothing)
        "digital": bool(kinds & _DIGITAL) or (recurring and not cart),  # software or a subscription: no warranty to expect
        "price": {"text": price_text, "data": any(p > 0 for p in prices), "currency": currency, "sample": (paid_text[:1] or [None])[0]},
        "reviews": {"text": reviews_text, "data": rated},
        "returns": returns,
        "warranty": warranty,
        "intro": _intro(text),
    }


def buyer_gaps(b: dict | None) -> list[dict]:
    """The facts a shopping agent could not find. Each gap: id, impact, title and detail (what it saw), fix (one step)."""
    if not b or not b.get("kind"):
        return []
    kind, price, rev = b["kind"], b.get("price") or {}, b.get("reviews") or {}
    product = kind == "product"
    out: list[dict] = []

    def gap(id_: str, impact: str, title: str, detail: str, fix: str) -> None:
        out.append({"id": id_, "impact": impact, "title": title, "detail": detail, "fix": fix})

    if not price.get("text") and not price.get("data"):
        gap("buy_price", "high" if product else "medium", "Could not find a price",
            "The page sells something, but there is no price in the text or in the structured data. "
            "Price is the first thing shopping agents compare, so they may pick a seller that shows one.",
            "Print the price with its currency as plain text near the top of the page. If you quote per job, give a starting price or a range.")
    elif not price.get("text"):
        gap("buy_price", "medium", "Found the price only in hidden code",
            "The structured data has a price, but the page text does not. Tools that read only the visible text never see it.",
            "Print the same price in the page HTML, not only in the structured data or through JavaScript.")
    elif not price.get("data"):
        gap("buy_price", "medium" if product else "low", "Had to guess which number is the price",
            f"The text shows a price ({price['sample']}), but no structured data says what it is for." if price.get("sample")
            else "The text shows a price, but no structured data says what it is for.",
            "Add an Offer with price and priceCurrency to the structured data (JSON-LD), with the same price as on the page.")
    elif not price.get("currency"):
        gap("buy_price", "medium" if product else "low", "Found a price with no currency",
            "The structured data has a price but no currency, so an agent cannot compare it with other sellers.",
            "Add priceCurrency (for example USD) next to the price in the structured data.")

    if b.get("intro"):
        gap("buy_intro", "medium", "Could not tell the price after the intro offer",
            f"The page shows an intro price (\"{b['intro']}\") but not what it costs later. "
            "Agents add up the full cost, and an unknown later price counts against you.",
            "Next to the intro price, say what it becomes and when. For example: \"$5 a month for 3 months, then $12 a month\".")

    if not b.get("wording", True):
        return out

    if b.get("returns") == "none":
        gap("buy_returns", "medium" if kind != "service" else "low",
            "Found no cancellation terms" if kind == "service" else "Found no return policy",
            ("There are no refund or cancellation terms on the page, and no link to them." if kind == "service"
             else "There are no return or refund terms on the page, and no link to them.")
            + " When two sellers ask the same price, agents tend to pick the one with the better terms.",
            "Say how to cancel and get a refund in one sentence on the page, and link to the full terms." if kind == "service"
            else "Say how many days buyers have, who pays for the return and how the refund is paid, in one sentence on the page. Link to the full policy.")
    elif b.get("returns") == "link" and product:
        gap("buy_returns", "low", "Return terms are on another page",
            "The page links to a return policy but does not say what it is. An agent that reads one page misses it.",
            "Add the short version next to the price. For example: \"Free returns within 30 days\".")

    if not rev.get("text") and not rev.get("data"):
        gap("buy_reviews", "medium" if product else "low", "Found no reviews",
            "There is no rating or customer review in the text or in the structured data. After price, reviews are what agents check most.",
            "Show real customer reviews in the page HTML, with the average rating and how many there are. Never invent reviews.")
    elif product and not rev.get("data"):
        gap("buy_reviews", "low", "Reviews are not in the structured data",
            "The page text mentions reviews, but the product data has no rating, so an agent cannot compare it exactly.",
            "Add AggregateRating (ratingValue and reviewCount) to the Product data, with the same numbers buyers see on the page.")

    if product and not b.get("digital") and not b.get("warranty"):
        gap("buy_warranty", "low", "Found no warranty",
            "The page does not mention a warranty or guarantee. It matters most for things that can break.",
            "If the product has a warranty, say how long it lasts and who gives it. If it has none, skip this step.")
    return out
