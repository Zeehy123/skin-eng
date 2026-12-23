from apps.recommender.shop_import import parse_product

PAGE = """<meta property="og:title" content="{name} | Shop">
<meta property="og:image" content="https://x.test/a.jpg">
<meta property="product:price:amount" content="6950">
<meta property="product:availability" content="instock">
<h2>Ingredients</h2><p>Water (Aqua), <a href="#">Glycerin</a>, Niacinamide, Salicylic Acid,
Ceramide NP, Citric Acid, Parfum, Sodium Benzoate, Phenoxyethanol</p><h2>Directions</h2>
<table><tr><th>Skin Type</th><td>Oily Skin, Normal Skin</td></tr></table>"""


def test_reads_a_product():
    product, reason = parse_product(PAGE.format(name="Foaming Cleanser"), "https://x.test/shop/c/")
    assert reason is None
    assert (product["step"], product["form"], product["price_naira"]) == ("cleanser", "foaming", 6950)
    assert product["skin_types"] == ["normal", "oily"]
    assert {"salicylic_acid", "fragrance", "glycerin"} <= set(product["ingredients"])


def test_skips_what_it_cannot_check():
    assert parse_product(PAGE.format(name="Tretinoin Cream"), "https://x.test/shop/t/")[0] is None
    bare = PAGE.format(name="Face Cream").replace("Ingredients", "About")
    assert parse_product(bare, "https://x.test/shop/f/")[1].startswith("no full ingredient")
