import datetime, os, sys
from playwright.sync_api import sync_playwright
site = sys.argv[1]
conf = {
  "ns": ("/opt/nodeseek-signin/profile", "https://www.nodeseek.com/board", "鸡腿"),
  "sb": ("/opt/sbsb-signin/profile", "https://sb.sb/checkin/", "今日"),
  "mmwx": ("/opt/mmwx-signin/profile", "https://license.miaomiaowux.com/backpack", "签到"),
}[site]
profile, url, marker = conf
def log(m): print(datetime.datetime.now().strftime("%F %T"), site, m, flush=True)
with sync_playwright() as p:
    kwargs = {}
    proxy = os.environ.get("MMWX_PROXY", "")
    if site == "mmwx" and proxy:
        kwargs["proxy"] = {"server": proxy}
    ctx = p.chromium.launch_persistent_context(
        profile, executable_path="/usr/bin/chromium", headless=False,
        args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
        viewport={"width":1280,"height":800}, locale="zh-CN", **kwargs)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    for i in range(12):
        page.wait_for_timeout(5000)
        if "请稍候" not in page.title():
            break
        if i == 1 and site == "ns":
            page.mouse.move(425,148,steps=20); page.wait_for_timeout(600)
            page.mouse.down(); page.wait_for_timeout(120); page.mouse.up()
    text = page.inner_text("body")
    log("alive" if marker in text else "check-login " + page.url)
    ctx.close()
