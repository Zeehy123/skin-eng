"""Collect face products from beautybydaz.com. Ask the shop for permission first."""

import csv
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.recommender.shop_import import parse_product, product_links

CATEGORY = "https://beautybydaz.com/product-category/face/"


def fetch(url):
    time.sleep(1)  # be gentle with their server
    request = Request(url, headers={"User-Agent": "skincare-demo-importer"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


class Command(BaseCommand):
    help = "Write seed/shop_products.json from the shop. Then run load_real_products."

    def add_arguments(self, parser):
        parser.add_argument("--pages", type=int, default=29)
        parser.add_argument("--limit", type=int, help="Stop after this many products (trial run).")

    def handle(self, *args, **options):
        links = []
        for number in range(1, options["pages"] + 1):
            try:
                found = product_links(fetch(CATEGORY + (f"page/{number}/" if number > 1 else "")))
            except HTTPError as error:
                self.stderr.write(f"Page {number}: {error}")
                break
            links += [u for u in found if u not in links]
            self.stdout.write(f"Page {number}: {len(links)} products so far")
            if options["limit"] and len(links) >= options["limit"]:
                break
        products, skipped = [], []
        for url in links[: options["limit"]]:
            try:
                product, reason = parse_product(fetch(url), url)
            except (OSError, ValueError) as error:
                product, reason = None, str(error)
            if product:
                products.append(product)
            else:
                skipped.append((url, reason))
        if not products:
            raise CommandError(f"Nothing imported ({len(skipped)} skipped). Old file kept.")
        seed = settings.BASE_DIR / "seed"
        text = json.dumps({"products": products}, indent=2)
        (seed / "shop_products.json").write_text(text + "\n", encoding="utf-8")
        with open(seed / "shop_skipped.csv", "w", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerows([("url", "reason"), *skipped])
        self.stdout.write(f"Imported {len(products)}, skipped {len(skipped)} (see shop_skipped.csv).")
