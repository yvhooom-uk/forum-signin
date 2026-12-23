import datetime, sys
from playwright.sync_api import sync_playwright
PAGES = {
    "mmwx": (9223, "https://license.miaomiaowux.com/backpack"),
    "ns": (9224, "https://www.nodeseek.com/board"),
    "sb": (9225, "https://sb.sb/checkin/"),
}
name = sys.argv[1]
port, url = PAGES[name]
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
    ctx = browser.contexts[0]
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    print(datetime.datetime.now().strftime("%F %T"), name, "refreshed", page.url, flush=True)
