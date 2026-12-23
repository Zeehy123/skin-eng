"""Read Beauty by Daz pages. Anything we cannot safety-check is skipped, with a reason."""

import re
from html.parser import HTMLParser

# engine ingredient code -> pattern matched against one ingredient on the label
PATTERNS = {
    "water": r"^(purified )?(water|aqua|eau)\b", "glycerin": r"^(glycerin|glycerol)$",
    "hyaluronic_acid": r"hyaluron", "ceramides": r"ceramide", "panthenol": r"panthenol",
    "aloe": r"aloe", "squalane": r"^squalane", "shea_butter": r"butyrospermum|shea",
    "lactic_acid": r"^lactic acid", "glycolic_acid": r"^glycolic acid",
    "salicylic_acid": r"salicylic acid|betaine salicylate", "retinol": r"retinol|retinal\b|retinyl",
    "niacinamide": r"niacinamide", "vitamin_c_derivative": r"ascorbyl|ascorbate",
    "ascorbic_acid_l": r"^(l-)?ascorbic acid", "azelaic_acid": r"azelaic",
    "alpha_arbutin": r"arbutin", "tranexamic_acid": r"tranexamic", "zinc_oxide": r"zinc oxide",
    "chemical_uv_filters": r"avobenzone|methoxydibenzoylmethane|octocrylene|homosalate|octisalate|"
    r"octinoxate|methoxycinnamate|ethylhexyl salicylate|triazone|benzotriazol|triazine|"
    r"hydroxybenzoyl|drometrizole|terephthalylidene|butamido",
    "sodium_lauryl_sulfate": r"sodium (lauryl|laureth) sulfate",
    "cocamidopropyl_betaine": r"cocamidopropyl betaine", "glyceryl_stearate": r"^glyceryl stearate",
    "phenoxyethanol": r"phenoxyethanol",
    "fragrance": r"parfum|fragrance|perfume|limonene|linalool|citronellol|geraniol",
    "denatured_alcohol": r"alcohol denat|denatured alcohol|sd alcohol|^alcohol$|^ethanol$",
    "dyes": r"^ci \d", "physical_scrub": r"walnut|shell powder|seed powder",
    "essential_oils": r"(lavandula|citrus|melaleuca|mentha|eucalyptus|rosmarinus).*\boil",
}
# Strong or medicinal ingredients the engine has no rules for: never recommend these.
NO_RULES = re.compile(
    r"tretinoin|adapalene|benzoyl peroxide|hydroquinone|kojic|mandelic|gluconolactone|"
    r"lactobionic|capryloyl salicylic|sulfur|clindamycin|clobetasol|betamethasone|hydrocortisone"
)
NOT_ROUTINE = re.compile(
    r"\b(toner|mist|mask|lips?|eyes?|kit|set|bundle|body|soap|bar|patch|powder|micellar|oil|balm|"
    r"supplement|makeup)\b"
)
STEPS = [
    ("sunscreen", r"spf|sunscreen|\bsun\b"),
    ("cleanser", r"cleanser|cleansing (foam|gel)|face wash|facial wash|gel wash|foam\b"),
    ("serum", r"serum|ampoule|essence"),
    ("moisturiser", r"cream|moisturi|lotion"),
]
ACTIVES = {
    "niacinamide", "azelaic_acid", "retinol", "lactic_acid", "glycolic_acid", "salicylic_acid",
    "vitamin_c_derivative", "ascorbic_acid_l", "alpha_arbutin", "tranexamic_acid",
}
SKIN = ["normal", "dry", "oily", "combination"]
BLOCKS = {"p", "div", "h1", "h2", "h3", "h4", "li", "tr", "th", "td", "br", "table", "ul"}


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.links, self.parts, self._hidden = {}, [], [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("content"):
            self.meta.setdefault(a.get("property") or a.get("name"), a["content"])
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag in ("script", "style"):
            self._hidden += 1
        if tag in BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._hidden -= 1
        if tag in BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._hidden:
            self.parts.append(data.replace("\n", " "))


def _read(html):
    page = _Page()
    page.feed(html)
    lines = [" ".join(x.split()) for x in "".join(page.parts).split("\n")]
    return page, [x for x in lines if x]


def product_links(html):
    page, _ = _read(html)
    return list(dict.fromkeys(u for u in page.links if "/shop/" in u and "?" not in u and
                              not u.rstrip("/").endswith("/shop")))


def ingredient_codes(label):
    codes = []
    for token in re.split(r",(?![^()]*\))", label.lower()):
        token = re.sub(r"\(.*?\)|[\d.]+ ?%|\*", "", token).strip(" .")
        for code, pattern in PATTERNS.items():
            if re.search(pattern, token) and code not in codes:
                codes.append(code)
    return codes


def _label(lines):
    for i, line in enumerate(lines):
        if re.fullmatch(r"(full )?ingredients( list)?:?", line, re.I):
            found = []
            for text in lines[i + 1 :]:
                if re.match(r"(directions|how to|weight|precaution|rated|reviews|add a)", text, re.I):
                    break
                found.append(text)
            return " ".join(found)
    return ""


def parse_product(html, url):
    """Return (product, None), or (None, why it was skipped)."""
    page, lines = _read(html)
    meta = page.meta
    name = next((x for x in lines if x == meta.get("twitter:title")), None)
    name = name or meta.get("og:title", "").split("|")[0].strip()
    # SEO titles differ from product names, so the address is the second clue.
    words = f"{name} {url.rstrip('/').split('/')[-1].replace('-', ' ')}".lower()
    if meta.get("product:availability") != "instock":
        return None, "not in stock"
    if NOT_ROUTINE.search(words):
        return None, "not a routine step"
    step = next((s for s, p in STEPS if re.search(p, words)), None)
    if step is None:
        return None, "could not tell which step it is"
    label = _label(lines)
    if NO_RULES.search(f"{words} {label.lower()}"):
        return None, "strong or medicinal ingredient with no safety rule"
    if label.count(",") < 7:
        return None, "no full ingredient list on the page"
    codes = ingredient_codes(label)
    price = meta.get("product:price:amount", "")
    if not price or not meta.get("og:image"):
        return None, "no price or picture"
    if step == "serum":
        step = "treatment_serum" if ACTIVES & set(codes) else "hydrating_serum"
    skin = next((lines[i + 1].lower() for i, x in enumerate(lines[:-1]) if x == "Skin Type"), "")
    form = next((f for f, p in [("foaming", "foam"), ("milk", "milk"), ("gel", "gel"),
                                ("lotion", "lotion")] if p in words), "cream")
    slug = url.rstrip("/").split("/")[-1]
    return {
        "code": f"shop-{slug}"[:80], "name": name[:200], "step": step, "form": form,
        "skin_types": [s for s in SKIN if s in skin] or SKIN, "ingredients": codes,
        "price_naira": round(float(price)), "buy_url": url, "image_url": meta["og:image"],
    }, None
