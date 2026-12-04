#!/usr/bin/env python3
"""Cloud stock check: loops for LOOP_MINUTES, checking every 2 min, pushes to ntfy when in stock."""
import json, os, re, time, urllib.request

URL = ("https://monomarket.ua/products/Smart-godinnik-Apple-Watch-Series-12-GPS-Cellular-"
       "42-mm-Natural-Titanium-Dark-Bronze-MJGH4RK-A-6762678")
PRODUCT_ID = "43dedd71-27bb-475e-8f10-4ee8785f1bb0"
TOPIC = os.environ["NTFY_TOPIC"]
LOOP_MINUTES = int(os.environ.get("LOOP_MINUTES", "40"))


def fetch_status():
    req = urllib.request.Request(URL, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Accept-Language": "uk-UA,uk;q=0.9"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8").replace('\\"', '"')
    m = re.search(r'"id":"%s","available":(true|false)' % PRODUCT_ID, html)
    if not m:
        raise ValueError("stock marker not found on the page")
    return m.group(1) == "true"


def push(title, text, priority):
    body = json.dumps({"topic": TOPIC, "title": title, "message": text, "priority": priority,
                       "tags": ["watch", "rotating_light"], "click": URL,
                       "actions": [{"action": "view", "label": "Купити", "url": URL}]})
    urllib.request.urlopen(urllib.request.Request(
        "https://ntfy.sh/", data=body.encode(), headers={"Content-Type": "application/json"}), timeout=20)


end = time.time() + LOOP_MINUTES * 60
while True:
    try:
        ok = fetch_status()
        print(time.strftime("%H:%M:%S"), "IN STOCK" if ok else "out of stock", flush=True)
        if ok:
            push("⌚ Є В НАЯВНОСТІ! (хмара)",
                 "Apple Watch S12 42mm Natural Titanium (MJGH4RK/A) знову в наявності — купуй!", 5)
    except Exception as e:
        print(time.strftime("%H:%M:%S"), "ERROR", e, flush=True)
    if time.time() + 120 > end:
        break
    time.sleep(120)
