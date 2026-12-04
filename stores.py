"""Other shops selling Apple Watch S12 42mm Natural Titanium Milanese (MJGH4RK/A).

check_all() returns {shop: "InStock" | "OutOfStock" | "PreOrder" | ... | "ERROR ..."}.
"""
import re, urllib.request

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


def check(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "uk-UA,uk;q=0.9"})
    return status_of(urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore"))


def check_all():
    out = {}
    for shop, url in SHOPS.items():
        try:
            out[shop] = check(url)
        except Exception as e:
            out[shop] = f"ERROR {e}"[:80]
    return out


if __name__ == "__main__":
    for k, v in check_all().items():
        print(f"{k:10} {v}")


LABEL = {"InStock": "є в наявності", "OutOfStock": "немає в наявності", "PreOrder": "передзамовлення",
         "BackOrder": "під замовлення", "SoldOut": "розпродано"}


def changes(old, new):
    """Yield (shop, before, after, priority) for real status changes; errors keep the old status."""
    merged = dict(old)
    for shop, st in new.items():
        if st.startswith("ERROR") or st == "UNKNOWN":
            continue
        merged[shop] = st
        before = old.get(shop)
        if before is not None and before != st:
            yield shop, before, st, (5 if st == "InStock" else 2)
    old.clear(); old.update(merged)


def message(shop, before, after):
    title = f"⌚ {shop}: {LABEL.get(after, after)}"
    text = (f"{shop}: було «{LABEL.get(before, before)}», стало «{LABEL.get(after, after)}». "
            "Перед оплатою подзвони й уточни, чи годинник фізично на складі.")
    return title, text
