"""Other shops selling Apple Watch S12 42mm Natural Titanium Milanese (MJGH4RK/A).

check_all() returns {shop: {"s": "InStock" | "OutOfStock" | "PreOrder" | ... | "ERROR ...", "p": price_uah or None}}.
A loud alert only when a shop is InStock at OFFICIAL_PRICE or cheaper.
"""
import re, urllib.request

OFFICIAL_PRICE = 45699
PRIORITY = ["Mr.Fix", "iSpace"]  # trusted shops: alert at any price and list first

SHOPS = {
    "Цитрус": "https://citrus.ua/smart-chasy/apple-watch-series-12-gps-plus-esim-42mm-natural-titanium-case-with-natural-milanese-loop-804578.html",
    "Allo": "https://allo.ua/ua/smart-chasy/apple-watch-series-12-gps-cellular-42mm-natural-titanium-case-with-natural-milanese-loop-mjgh4rk-a.html",
    "Stylus": "https://stls.store/uk/apple-watch-series-12-gps-plus-cellular-42mm-natural-titanium-case-with-natural-milanese-loop-mjgh4rka-p1483107c1518.html",
    "eStore": "https://estore.ua/ua/apple-watch-series-12-42mm-gps-cellular-natural-titanium-case-with-natural-milanese-loop-mjgh4/",
    "Mr.Fix": "https://www.mrfix.ua/ua/apple-watch-series-12-gps-cellular-42mm-natural-titanium-case-with-natural-milanese-loop-mjgh4/",
    "NewTime": "https://newtime.ua/rozumni-hodynnyky/apple-watch-series-12-gps-cellular-42mm-natural-titanium-case-with-natural-milanese-loop-mjgh4",
    "AppleFun": "https://applefun.com.ua/ua/chasy/series-12/apple-watch-series-12-gps-cellular-42mm-natural-titanium-case-with-natural-milanese-loop-mjgh4",
    "ЖУК": "https://zhuk.ua/product-apple-watch-series-12-gps-cellular-42mm-natural-titanium-case-w-natural-milanese-loop-mjgh4/",
    "GRO": "https://gro.ua/product/apple/apple-watch/apple-watch-series-12/smart-godinnik-apple-watch-series-12-gps-cellular-42mm-natural-titanium-case-with-natural-milanese-loop-mjgh4/",
    "iSpace": "https://ispace.ua/ru/product/apple-watch-series-12-gps-cellular-milanskii-setcatyi-braslet-42mm-natural-titanium-mjgh4rk-a",
    "aStore": "https://astore.org.ua/watch/watch-12/apple-watch-series-12-gps-cellular-42mm-natural-titanium-case-with-natural-milanese-loop-mjgh4",
}
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
AVAIL = r'"availability"\s*:\s*"(?:https?:\\?/\\?/schema\.org\\?/)?(\w+)"'


def status_of(html):
    # 1) the first availability inside JSON-LD is the page's own product
    for block in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', html, re.S):
        m = re.search(AVAIL, block)
        if m:
            return m.group(1)
    # 2) microdata / any schema.org availability
    m = re.search(AVAIL, html) or re.search(r'schema\.org\\?/(InStock|OutOfStock|PreOrder|BackOrder|SoldOut)', html)
    if m:
        return m.group(1)
    # 3) visible status text
    if re.search(r'>\s*(?:Є )?[Вв] наявності\s*<', html):
        return "InStock"
    if re.search(r'Немає в наявності|Закінчився', html):
        return "OutOfStock"
    return "UNKNOWN"


def price_of(html):
    """Lowest of the schema UAH price and the first visible UAH price (schema in USD is ignored)."""
    found = []
    m = re.search(r'"price"\s*:\s*"?([\d.]+)', html)
    cur = re.search(r'"priceCurrency"\s*:\s*"(\w+)"', html)
    if m and (not cur or cur.group(1) == "UAH") and float(m.group(1)) > 5000:
        found.append(int(float(m.group(1))))
    # first visible price that is not a menu filter like "до 25 000 грн", "від 50 000 грн" or "25 000 - 35 000 грн"
    v = re.search(r'(?<!до )(?<!від )(?<!- )\b(\d{2})[\s\u00a0\u202f]?(\d{3})\s*(?:₴|грн)', html)
    if v:
        found.append(int(v.group(1) + v.group(2)))
    return min(found) if found else None


def check(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "uk-UA,uk;q=0.9"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    return {"s": status_of(html), "p": price_of(html)}


def check_all():
    out = {}
    for shop, url in SHOPS.items():
        try:
            out[shop] = check(url)
        except Exception as e:
            out[shop] = {"s": f"ERROR {e}"[:80], "p": None}
    return out


if __name__ == "__main__":
    for k, v in check_all().items():
        print(f"{k:10} {v['s']:12} {v['p']}")


LABEL = {"InStock": "є в наявності", "OutOfStock": "немає в наявності", "PreOrder": "передзамовлення",
         "BackOrder": "під замовлення", "SoldOut": "розпродано"}


def good(e, shop=None):
    if e["s"] != "InStock":
        return False
    return shop in PRIORITY or (e["p"] is not None and e["p"] <= OFFICIAL_PRICE)


def order(shop, e):
    """Sort key: priority shops first, then by price."""
    return (PRIORITY.index(shop) if shop in PRIORITY else len(PRIORITY), e["p"] or 10**9)


def changes(old, new):
    """Yield (shop, before, after, priority) for real changes; errors keep the old entry.

    Loud (5) when a shop becomes InStock at <= OFFICIAL_PRICE (any price for PRIORITY shops),
    quiet (2) for other status changes.
    """
    merged = {k: (v if isinstance(v, dict) else {"s": v, "p": None}) for k, v in old.items()}
    events = []
    for shop, e in new.items():
        if e["s"].startswith("ERROR") or e["s"] == "UNKNOWN":
            continue
        before = merged.get(shop)
        merged[shop] = e
        if before is None:
            continue
        if good(e, shop) and not good(before, shop):
            events.append((shop, before, e, 5))
        elif e["s"] != before["s"]:
            events.append((shop, before, e, 2))
    old.clear(); old.update(merged)
    return events


def describe(e):
    st = LABEL.get(e["s"], e["s"])
    return f"{st}, {e['p']} ₴" if e.get("p") else st


def message(shop, before, after):
    if good(after, shop):
        title = f"⌚ {shop}: є за {after['p']} ₴!"
    else:
        title = f"⌚ {shop}: {describe(after)}"
    text = (f"{shop}: було «{describe(before)}», стало «{describe(after)}». "
            "Перед оплатою подзвони й уточни, чи годинник фізично на складі.")
    return title, text
