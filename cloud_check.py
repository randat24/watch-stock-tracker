#!/usr/bin/env python3
"""Cloud stock check: loops for LOOP_MINUTES, checking every 2 min, pushes to ntfy when in stock."""
import json, os, pathlib, re, subprocess, time, urllib.request
import stores

URL = ("https://monomarket.ua/products/Smart-godinnik-Apple-Watch-Series-12-GPS-Cellular-"
       "42-mm-Natural-Titanium-Dark-Bronze-MJGH4RK-A-6762678")
PRODUCT_ID = "43dedd71-27bb-475e-8f10-4ee8785f1bb0"
TOPIC = os.environ["NTFY_TOPIC"]
LOOP_MINUTES = int(os.environ.get("LOOP_MINUTES", "40"))
STATE = pathlib.Path(__file__).parent / "state.json"


def fetch_status():
    req = urllib.request.Request(URL, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Accept-Language": "uk-UA,uk;q=0.9"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8").replace('\\"', '"')
    return parse(html, PRODUCT_ID)


def parse(html, pid):
    """(in_stock, price): available:true AND a price AND at least one seller offer in state "available"."""
    i = html.find('"id":"%s","available":' % pid)
    if i < 0:
        raise ValueError("stock marker not found on the page")
    block = html[i:i + 20000]
    available = block.startswith('"id":"%s","available":true' % pid)
    price = re.search(r'"priceMin":(\d+)', block)
    offers = re.search(r'"offers":\[\{"id":"[^"]+","state":"available"', block)
    return available and bool(price) and bool(offers), (int(price.group(1)) if price else None)


def push(title, text, priority, url=URL):
    body = json.dumps({"topic": TOPIC, "title": title, "message": text, "priority": priority,
                       "tags": ["watch", "rotating_light"], "click": url,
                       "actions": [{"action": "view", "label": "Відкрити", "url": url}]})
    urllib.request.urlopen(urllib.request.Request(
        "https://ntfy.sh/", data=body.encode(), headers={"Content-Type": "application/json"}), timeout=20)


STATUS = pathlib.Path(__file__).parent / "status.txt"
SAY = pathlib.Path(__file__).parent / "say.txt"
LINKS = pathlib.Path(__file__).parent / "links.txt"
HOTLINE = ("https://hotline.ua/ua/mobile-umnye-chasy-smartwatch/"
           "apple-watch-series-12-gps-plus-cellular-42mm-natural-titanium-case-with-natural-milanese-l/")
UNRELIABLE = {"Цитрус"}  # showed InStock but refunded the order


def say_and_links(shops, fresh):
    """Sentence to speak and URLs to open: Mr.Fix (priority) first, then shops at <= official price, cheapest first."""
    good = [("monomarket", mono, URL)] if stores.good(mono) else []
    good += sorted(((k, e, stores.SHOPS[k]) for k, e in shops.items()
                    if k in fresh and stores.good(e, k) and k not in UNRELIABLE),
                   key=lambda x: stores.order(x[0], x[1]))
    if not good:
        return ("Годинника за нормальною ціною поки ніде немає. Відкриваю Hotline.", [HOTLINE])
    names = ", ".join(f"{k} за {e['p']} гривень" for k, e, _ in good)
    return (f"Годинник є на сайтах: {names}. Перед оплатою подзвони в магазин. Відкриваю.",
            [u for _, _, u in good[:3]])
mono = {"s": "?", "p": None}


def status_text(shops, fresh):
    def line(name, e):
        return f"{name}: {stores.describe(e)}"
    rows = ["⌚ Apple Watch S12 42mm Natural Titanium (MJGH4RK/A)",
            f"Нормальна ціна: {stores.OFFICIAL_PRICE} ₴", "",
            line("monomarket", mono), ""]
    for shop, e in shops.items():
        rows.append(line(shop, e) if shop in fresh else f"{shop}: перевіряє тільки Mac (сайт блокує хмару)")
    rows += ["", "Хмара перевіряє кожні 2 хв, список оновлюється при будь-якій зміні.",
             "Статуси сайтів можуть брехати — перед оплатою дзвони в магазин."]
    return "\n".join(rows) + "\n"


def check_stores():
    old = json.loads(STATE.read_text())
    new = stores.check_all()
    print(time.strftime("%H:%M:%S"), "stores:", new, flush=True)
    for shop, was, now, prio in stores.changes(old, new):
        title, text = stores.message(shop, was, now)
        print("CHANGE", title, flush=True)
        push(title + " (хмара)", text, prio, stores.SHOPS[shop])
    fresh = {k for k, v in new.items() if not v["s"].startswith("ERROR")}
    state = json.dumps(old, ensure_ascii=False)
    status = status_text(old, fresh)
    say, links = say_and_links(old, fresh)
    links = "\n".join(links) + "\n"
    if (state != STATE.read_text() or not STATUS.exists() or status != STATUS.read_text()
            or not SAY.exists() or say != SAY.read_text() or links != LINKS.read_text()):
        STATE.write_text(state)
        STATUS.write_text(status)
        SAY.write_text(say)
        LINKS.write_text(links)
        subprocess.run("git add state.json status.txt say.txt links.txt && git commit -qm 'Update statuses' && "
                       "git pull -q --rebase && git push -q", shell=True, check=False)


end = time.time() + LOOP_MINUTES * 60
while True:
    try:
        ok, price = fetch_status()
        print(time.strftime("%H:%M:%S"), f"IN STOCK {price}" if ok else "out of stock", flush=True)
        if ok and price <= stores.OFFICIAL_PRICE:
            push("⌚ Є В НАЯВНОСТІ! (хмара)",
                 f"Apple Watch S12 42mm Natural Titanium (MJGH4RK/A) знову в наявності — {price} ₴. Купуй!", 5)
        elif ok and mono["s"] != "InStock":
            push(f"⌚ monomarket: є, але {price} ₴ (хмара)",
                 f"Годинник з'явився на monomarket, але за {price} ₴ (нормальна ціна {stores.OFFICIAL_PRICE} ₴).", 3)
        mono.update({"s": "InStock" if ok else "OutOfStock", "p": price if ok else None})
    except Exception as e:
        print(time.strftime("%H:%M:%S"), "ERROR", e, flush=True)
    try:
        check_stores()
    except Exception as e:
        print(time.strftime("%H:%M:%S"), "stores ERROR", e, flush=True)
    if time.time() + 120 > end:
        break
    time.sleep(120)
