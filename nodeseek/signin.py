import datetime, os, re, sys
from playwright.sync_api import sync_playwright

def log(msg):
    print(datetime.datetime.now().strftime("%F %T"), msg, flush=True)

def wait_cf(page, tries=24):
    for i in range(tries):
        page.wait_for_timeout(5000)
        if "请稍候" not in page.title():
            return True
        if i == 1:
            try:
                page.mouse.move(300, 300, steps=20)
                page.wait_for_timeout(800)
                page.mouse.move(425, 148, steps=25)
                page.wait_for_timeout(700)
                page.mouse.down()
                page.wait_for_timeout(120)
                page.mouse.up()
                log("clicked cf checkbox once")
            except Exception as e:
                log("cf click fail " + str(e)[:80])
    return "请稍候" not in page.title()


def log_level(page):
    try:
        page.goto("https://www.nodeseek.com/", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3000)
        m = re.search(r"等级\s*Lv\s*(\d+)", page.inner_text("body"))
        if m: log("LEVEL " + m.group(1))
    except Exception as e:
        log("level fail " + str(e)[:80])

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        "/opt/nodeseek-signin/profile",
        proxy={"server": os.environ["SIGNIN_PROXY"]} if os.environ.get("SIGNIN_PROXY") else None,
        executable_path="/usr/bin/chromium",
        headless=False,
        args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
        viewport={"width":1280,"height":800},
        locale="zh-CN",
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://www.nodeseek.com/board", wait_until="domcontentloaded", timeout=60000)
    if not wait_cf(page):
        log("FAIL cloudflare challenge timeout")
        page.screenshot(path="/opt/nodeseek-signin/fail.png")
        ctx.close(); sys.exit(1)
    page.wait_for_timeout(2000)
    text = page.inner_text("body")
    if "今日签到获得" in text:
        for line in text.splitlines():
            if "今日签到获得" in line:
                log("OK already " + line.strip())
        log_level(page)
        ctx.close(); sys.exit(0)
    if "登录" in text and "鸡腿" not in text:
        log("FAIL not logged in")
        page.screenshot(path="/opt/nodeseek-signin/fail.png")
        ctx.close(); sys.exit(2)
    # try clicking sign-in button
    clicked = False
    try:
        btns = page.evaluate("() => Array.from(document.querySelectorAll('button,a')).map(e=>(e.innerText||'').trim()).filter(t=>t)")
        log("buttons " + str(btns[:20]))
    except Exception:
        pass
    mode = os.environ.get("SIGNIN_MODE", "random")  # random=拼手气 fixed=固定5个
    log("mode " + mode)
    sels = (["text=试试手气", "button:has-text('试试手气')", "text=随机", "button:has-text('随机')"] if mode == "random" else []) + ["text=签到", "button:has-text('签到')", "a:has-text('签到')"]
    for sel in sels:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible():
                el.click(timeout=5000)
                clicked = True
                log("clicked " + sel)
                break
        except Exception as e:
            log("click fail " + sel + " " + str(e)[:100])
    if not clicked:
        rnd = "true" if mode == "random" else "false"
        res = page.evaluate("""async () => {
            const r = await fetch('/api/attendance', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({random:RND})});
            return {status: r.status, body: (await r.text()).slice(0,300)};
        }""".replace("RND", rnd))
        log("api " + str(res))
    page.wait_for_timeout(4000)
    page.reload(wait_until="domcontentloaded")
    wait_cf(page)
    text = page.inner_text("body")
    if "今日签到获得" in text:
        for line in text.splitlines():
            if "今日签到获得" in line:
                log("OK " + line.strip())
        log_level(page)
        ctx.close(); sys.exit(0)
    log("FAIL signin not confirmed")
    page.screenshot(path="/opt/nodeseek-signin/fail.png")
    ctx.close(); sys.exit(3)
