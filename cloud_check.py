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
    m = re.search(r'"id":"%s","available":(true|false)' % PRODUCT_ID, html)
    if not m:
        raise ValueError("stock marker not found on the page")
    return m.group(1) == "true"


def push(title, text, priority, url=URL):
    body = json.dumps({"topic": TOPIC, "title": title, "message": text, "priority": priority,
                       "tags": ["watch", "rotating_light"], "click": url,
                       "actions": [{"action": "view", "label": "Відкрити", "url": url}]})
    urllib.request.urlopen(urllib.request.Request(
        "https://ntfy.sh/", data=body.encode(), headers={"Content-Type": "application/json"}), timeout=20)


def check_stores():
    old = json.loads(STATE.read_text())
    before = dict(old)
    new = stores.check_all()
    print(time.strftime("%H:%M:%S"), "stores:", new, flush=True)
    for shop, was, now, prio in list(stores.changes(old, new)):
        title, text = stores.message(shop, was, now)
        print("CHANGE", title, flush=True)
        push(title + " (хмара)", text, prio, stores.SHOPS[shop])
    if old != before:
        STATE.write_text(json.dumps(old, ensure_ascii=False))
        subprocess.run("git add state.json && git commit -qm 'Update shop statuses' && git push -q",
                       shell=True, check=False)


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
    try:
        check_stores()
    except Exception as e:
        print(time.strftime("%H:%M:%S"), "stores ERROR", e, flush=True)
    if time.time() + 120 > end:
        break
    time.sleep(120)
