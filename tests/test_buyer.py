"""Offline tests for api/_buyer.py and how the report uses it. Run: python -m unittest discover -s tests"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

import _buyer as B  # noqa: E402
import _checks as C  # noqa: E402

FILL = "<p>" + "This paragraph describes the item in plain words for the reader. " * 20 + "</p>"
CART = "<button>Add to cart</button>"


def page(body, ld=None, head=""):
    s = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld is not None else ""
    return f"<html lang=en><head><title>T</title>{head}{s}</head><body><main><h1>Item</h1>{body}{FILL}</main></body></html>"


def scan(body, ld=None, head=""):
    ai = C.analyze_html(page(body, ld, head), "https://shop.test/p")
    ai.update(ok=True, browser_status=200, final_url="https://shop.test/p")
    return ai


def gaps(body, ld=None, head=""):
    return {g["id"]: g for g in B.buyer_gaps(scan(body, ld, head)["buyer"])}


def product(**kw):
    return {"@context": "https://schema.org", "@type": "Product", "name": "Kettle", **kw}


OFFER = {"@type": "Offer", "price": "49.00", "priceCurrency": "USD"}
RATING = {"@type": "AggregateRating", "ratingValue": "4.7", "reviewCount": 120}


class SellsSomething(unittest.TestCase):
    def kind(self, *a, **k):
        return scan(*a, **k)["buyer"]["kind"]

    def test_pages_that_sell(self):
        self.assertEqual(self.kind("<p>$49</p>", product(offers=OFFER)), "product")
        self.assertEqual(self.kind(f"<p>$49</p><p>$59</p>{CART}"), "shop")
        self.assertEqual(self.kind("<p>$29 per month</p><a href='/signup'>Start free</a>"), "service")
        self.assertEqual(self.kind("<p>We fix roofs.</p>", {"@type": "Service", "name": "Roofs"}), "service")
        self.assertEqual(self.kind('<p>89 ₪</p><button>הוסף לסל</button>'), "shop")

    def test_pages_that_do_not_sell(self):
        self.assertIsNone(self.kind("<p>We are a charity.</p>"))
        self.assertIsNone(self.kind("<p>The company raised $50 million and pays $120k a year.</p><a href='/pricing'>Pricing</a>"))
        self.assertIsNone(self.kind("<p>It costs $49.</p>", {"@type": "BlogPosting", "headline": "x"}))
        self.assertIsNone(self.kind("<p>It costs $49.</p>", {"@type": "Review", "itemReviewed": product()}, '<meta property="og:type" content="article">'))
        self.assertIsNone(self.kind("<p>Free tool.</p>", {"@type": "SoftwareApplication", "offers": {"@type": "Offer", "price": 0, "priceCurrency": "USD"}}))
        self.assertIsNone(self.kind("<p>Our pump, sold by dealers.</p>", product()))
        self.assertEqual(gaps("<p>We are a charity.</p>"), {})

    def test_checkout_as_a_product_name_is_not_a_shop(self):  # the real case: stripe.com
        self.assertIsNone(self.kind("<p>Pay $0.01 per call.</p><a href='/payments/checkout'>Checkout</a>"))

    def test_a_cart_icon_and_prices_make_a_shop(self):  # the real case: the Allbirds home page
        self.assertEqual(self.kind('<button aria-label="View Cart"> <svg></svg> </button><p>Runner $100</p>'), "shop")
        self.assertEqual(self.kind("<a href='/cart'><svg></svg></a><p>Runner $100</p><p>Lounger $95</p>"), "shop")

    def test_plans_are_a_service_even_with_a_buy_button(self):
        self.assertEqual(self.kind("<p>$29 per month</p><a href='/p'>Pricing</a><a href='/b'>Buy now</a>"), "service")

    def test_a_subscription_needs_no_warranty(self):
        self.assertNotIn("buy_warranty", gaps("<p>$2.99 / mo</p><a href='/b'>Buy now</a>", product(offers=OFFER)))

    def test_related_products_do_not_make_a_list_page(self):
        b = scan("<p>$49</p>", product(offers=OFFER, isRelatedTo=[product(name="Mug", aggregateRating=RATING)]))["buyer"]
        self.assertEqual(b["kind"], "product")
        self.assertFalse(b["reviews"]["data"])  # the rating belongs to the mug

    def test_a_list_of_products_is_a_shop(self):
        ld = {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "item": product(name=n, offers=OFFER)} for n in "ab"]}
        self.assertEqual(self.kind("<p>$49.00</p>", ld), "shop")


class Price(unittest.TestCase):
    def test_complete(self):
        self.assertNotIn("buy_price", gaps("<p>$49.00</p>", product(offers=OFFER)))

    def test_missing_everywhere(self):
        g = gaps(CART, product(offers={"@type": "Offer"}))["buy_price"]
        self.assertEqual((g["impact"], g["title"]), ("high", "Could not find a price"))

    def test_only_in_data(self):
        self.assertIn("hidden code", gaps("<p>Nice</p>", product(offers=OFFER))["buy_price"]["title"])

    def test_only_in_text(self):
        g = gaps(f"<p>€ 49,90</p>{CART}", product())["buy_price"]
        self.assertEqual(g["impact"], "medium")
        self.assertIn("€ 49,90", g["detail"])

    def test_no_currency(self):
        self.assertIn("no currency", gaps("<p>$49</p>", product(offers={"@type": "Offer", "price": 49}))["buy_price"]["title"])

    def test_other_places_for_the_price(self):
        nested = {"@type": "Offer", "priceSpecification": [{"@type": "UnitPriceSpecification", "price": "1299", "priceCurrency": "USD"}]}
        self.assertNotIn("buy_price", gaps("<p>$1,299</p>", product(offers=[nested])))
        self.assertNotIn("buy_price", gaps("<p>$5 to $9</p>", product(offers={"@type": "AggregateOffer", "lowPrice": 5, "priceCurrency": "USD"})))
        micro = ('<div itemscope itemtype="https://schema.org/Product"><span itemprop="name">K</span>$<span itemprop="price">49</span>'
                 '<meta itemprop="priceCurrency" content="USD"></div>')
        self.assertNotIn("buy_price", gaps(micro))

    def test_unknown_currency_sign_is_matched_by_the_number(self):
        self.assertNotIn("buy_price", gaps("<p>1.299,50 Dhs</p>", product(offers={"@type": "Offer", "price": 1299.5, "priceCurrency": "AED"})))

    def test_number(self):
        for raw, want in (("29,99", 29.99), ("1,299.00", 1299.0), ("1.299,50", 1299.5), ("$5", 5.0), ("", None), (None, None), (True, None)):
            self.assertEqual(B._number(raw), want)


class Terms(unittest.TestCase):
    def ret(self, body):
        return scan(f"<p>$49</p>{body}", product(offers=OFFER))["buyer"]["returns"]

    def test_returns(self):
        for t in ("Free returns", "Return it within 30 days", "30-day money-back guarantee", "Cancel anytime", "Final sale",
                  "אפשר להחזיר תוך 14 יום"):
            self.assertEqual(self.ret(f"<p>{t}</p>"), "terms", t)
        self.assertEqual(self.ret('<a href="/policies/refund-policy">Policy</a>'), "link")
        self.assertEqual(self.ret("<p>Nice kettle</p>"), "none")

    def test_return_policy_in_data_counts(self):
        ld = product(offers={**OFFER, "hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy", "merchantReturnDays": 30}})
        self.assertNotIn("buy_returns", gaps("<p>$49</p>", ld))

    def test_service_wording(self):
        g = gaps("<p>$29 per month</p><a href='/signup'>Start free</a>")["buy_returns"]
        self.assertEqual((g["impact"], g["title"]), ("low", "Found no cancellation terms"))

    def test_warranty(self):
        def has(t):
            return scan(f"<p>$49 {t}</p>", product(offers=OFFER))["buyer"]["warranty"]
        self.assertTrue(has("2 year warranty"))
        self.assertTrue(has("שנת אחריות"))
        self.assertFalse(has("sold without warranty"))
        self.assertFalse(has("אנחנו לוקחים אחריות"))  # "we take responsibility"
        self.assertNotIn("buy_warranty", gaps(f"<p>$49</p>{CART}"))  # only on a product page

    def test_reviews(self):
        self.assertEqual(gaps("<p>$49</p>", product(offers=OFFER))["buy_reviews"]["impact"], "medium")
        self.assertEqual(gaps("<p>$49, 120 reviews</p>", product(offers=OFFER))["buy_reviews"]["impact"], "low")
        self.assertNotIn("buy_reviews", gaps("<p>$49</p>", product(offers=OFFER, aggregateRating=RATING)))
        for t in ("0 reviews", "No reviews yet. Be the first to review"):
            self.assertEqual(gaps(f"<p>$49</p><p>{t}</p>", product(offers=OFFER))["buy_reviews"]["impact"], "medium", t)
        empty = {"@type": "AggregateRating", "ratingValue": 0, "reviewCount": 0}
        self.assertIn("buy_reviews", gaps("<p>$49</p>", product(offers=OFFER, aggregateRating=empty)))


class IntroPrice(unittest.TestCase):
    def test_flagged(self):
        for t in ("$5 a month for the first 3 months", "Only $0.99 for the first year", "First year $9.99",
                  "Introductory price $10", "19 ₪ לחודשיים הראשונים"):
            self.assertIsNotNone(B._intro(t + ". Great value."), t)

    def test_later_price_is_stated(self):
        for t in ("$5 a month for the first 3 months, then $12 a month", "$0.99 for the first year. Renews at $14.99",
                  "First year $9.99. Regular price $20", "19 ₪ לחודשיים הראשונים, לאחר מכן 49 ₪"):
            self.assertIsNone(B._intro(t), t)

    def test_not_a_price_offer(self):
        for t in ("Customers save $300 in the first year", "We raised $2 in our first year", "First month free", "$12 a month"):
            self.assertIsNone(B._intro(t), t)


class InTheReport(unittest.TestCase):
    def test_action_and_missed_items_join(self):
        ai = scan(CART, product(offers={"@type": "Offer"}))
        a = C.check_buyer(ai)
        self.assertEqual((a["category"], a["priority"], a["gain"], a["source"]), ("buyer", "high", None, "extra"))
        m = C.build_missed(ai, {}, {}, {}, 50, [a])
        mine = [i for i in m["items"] if i["id"].startswith("buy_")]
        self.assertEqual(len(mine), len(a["items"]))
        self.assertTrue(all(i["fix"] == "buyer" and i["stage"] == "trust" for i in mine))

    def test_silent_when_the_page_has_no_text(self):
        ai = {**scan(CART, product(offers={"@type": "Offer"})), "js_risk": "high"}
        self.assertIsNone(C.check_buyer(ai))
        self.assertIsNone(C.check_buyer({}))  # an old cached result has no buyer facts

    def test_win(self):
        full = scan("<p>$49.00. Free returns. 2 year warranty.</p>", product(offers=OFFER, aggregateRating=RATING))
        self.assertIsNone(C.check_buyer(full))
        self.assertIn("AI shoppers can find your price, reviews and return or cancellation terms.", C.build_wins(full, {}, {}, None, []))

    def test_other_languages_get_price_notes_only(self):
        html = page("<p>Schöner Kessel</p><a href='/cart'>Warenkorb</a>", product(offers={"@type": "Offer"})).replace("lang=en", "lang=de-DE")
        self.assertEqual([g["id"] for g in B.buyer_gaps(C.analyze_html(html, "https://shop.test/p")["buyer"])], ["buy_price"])

    def test_house_style(self):
        for b in ({"kind": k, "price": p, "reviews": {}, "returns": r, "intro": "$5 first year"}
                  for k in ("product", "shop", "service") for r in ("none", "link")
                  for p in ({}, {"data": True}, {"text": True, "sample": "$5"}, {"text": True, "data": True})):
            for g in B.buyer_gaps(b):
                self.assertNotIn("—", g["title"] + g["detail"] + g["fix"])
                self.assertLess(len(g["fix"]), 200)


if __name__ == "__main__":
    unittest.main()
