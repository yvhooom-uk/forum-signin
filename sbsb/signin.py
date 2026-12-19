import datetime, os, re, sys
from playwright.sync_api import sync_playwright

def log(msg):
    print(datetime.datetime.now().strftime("%F %T"), msg, flush=True)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        "/opt/sbsb-signin/profile",
        executable_path="/usr/bin/chromium",
        headless=False,
        args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
        viewport={"width":1280,"height":800},
        locale="zh-CN",
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://sb.sb/checkin/", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    if "/login" in page.url:
        log("FAIL not logged in")
        ctx.close(); sys.exit(2)
    text = page.inner_text("body")
    m = re.search(r"背包里有\s*(\d+)\s*张", text)
    crit = int(m.group(1)) if m else -1
    log(f"CRIT={crit}")
    crit_mode = os.environ.get("SB_CRIT_MODE", "milestone")  # daily=每天用 milestone=连签奖励才用 never=不用
    if "今日已签到" not in text and crit_mode == "daily" and crit == 0:
        log("WARN crit card empty, wait for restock")
        ctx.close(); sys.exit(4)
    ms = re.findall(r"距\s*(\d+)\s*天连击\s*\+(\d+)\s*还有\s*(\d+)\s*天", text)
    if ms:
        log("MILESTONE " + "; ".join(f"{a}天连击+{b}还有{c}天" for a, b, c in ms))
    streak = re.search(r"(\d+)\s*\n?\s*连续签到|连续签到第\s*(\d+)\s*天", text)
    if streak:
        log("STREAK " + (streak.group(1) or streak.group(2)))
    if "今日已签到" in text:
        log("OK already signed")
        ctx.close(); sys.exit(0)
    clicked = False
    for sel in ["button:has-text('立即签到')", "button:has-text('签到')", "a:has-text('立即签到')", "text=立即签到"]:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible():
                el.click(timeout=5000)
                clicked = True
                log("clicked " + sel)
                break
        except Exception as e:
            log("click fail " + sel + " " + str(e)[:100])
    # human verification (turnstile) after clicking
    for attempt in range(6):
        page.wait_for_timeout(3000)
        # Cap captcha widget
        try:
            cap = page.locator("cap-widget").first
            if cap.count() > 0 and cap.is_visible():
                box = cap.bounding_box()
                log("cap-widget box " + str(box))
                cap.click(position={"x": 28, "y": 33}, timeout=5000)
                log("clicked cap-widget")
                page.wait_for_timeout(15000)
                break
        except Exception as e:
            log("cap click fail " + str(e)[:120])
        frames = [f for f in page.frames if "challenges.cloudflare" in f.url or "turnstile" in f.url]
        if frames:
            try:
                el = page.locator("iframe[src*='challenges.cloudflare'], iframe[src*='turnstile']").first
                box = el.bounding_box()
                log("turnstile box " + str(box))
                if box:
                    x, y = box["x"] + 28, box["y"] + box["height"] / 2
                    page.mouse.move(x - 80, y - 40, steps=15)
                    page.wait_for_timeout(600)
                    page.mouse.move(x, y, steps=20)
                    page.wait_for_timeout(600)
                    page.mouse.down(); page.wait_for_timeout(120); page.mouse.up()
                    log("clicked turnstile checkbox")
                    page.wait_for_timeout(5000)
                    break
            except Exception as e:
                log("turnstile click fail " + str(e)[:120])
        # maybe a confirm button appears
        try:
            btn = page.locator("button:has-text('确定'), button:has-text('确认签到'), button:has-text('提交')").first
            if btn.count() > 0 and btn.is_visible():
                btn.click(timeout=3000)
                log("clicked confirm")
                page.wait_for_timeout(3000)
                break
        except Exception:
            pass
    # milestone reward card selection (7/30/50/100 day streak)
    for attempt in range(4):
        page.wait_for_timeout(3000)
        try:
            cands = page.evaluate("""() => {
              const els = Array.from(document.querySelectorAll('button,a,[role=button],[class*=card],[class*=reward],[class*=modal] div'));
              return els.map((e,i)=>{
                const r=e.getBoundingClientRect();
                const t=(e.innerText||'').trim();
                return {i, t:t.slice(0,60), x:r.x+r.width/2, y:r.y+r.height/2, w:r.width, h:r.height, vis:r.width>0&&r.height>0};
              }).filter(o=>o.vis && /(领取|选择|奖励|连击|翻牌|抽奖)/.test(o.t) && o.t.length<60);
            }""")
            if cands:
                log("milestone candidates " + str(cands)[:400])
                page.screenshot(path="/opt/sbsb-signin/milestone.png")
                import re as _re
                def score(c):
                    m=_re.search(r"\+(\d+)", c["t"])
                    return int(m.group(1)) if m else 0
                # do not waste crit card on low rewards
                # crit card only for streak milestone rewards, never daily
                filtered=[c for c in cands if not ("暴击" in c["t"] and not any(k in c["t"] for k in ("连击","连续","奖励")))]
                if not filtered:
                    log("only crit card with low reward, skip")
                    break
                best=max(filtered, key=score)
                page.mouse.click(best["x"], best["y"])
                log("clicked milestone " + best["t"])
                page.wait_for_timeout(3000)
                page.screenshot(path="/opt/sbsb-signin/milestone-after.png")
                break
        except Exception as e:
            log("milestone fail " + str(e)[:120])
    page.screenshot(path="/opt/sbsb-signin/after-click.png")
    page.wait_for_timeout(2000)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    text = page.inner_text("body")
    if any(k in text for k in ("暴击卡不足","暴击卡不够","没有暴击卡","暴击卡剩余 0","暴击卡剩余0")):
        log("WARN crit card low")
    if "今日已签到" in text:
        log("OK signed")
        ctx.close(); sys.exit(0)
    log("FAIL not confirmed clicked=" + str(clicked))
    page.screenshot(path="/opt/sbsb-signin/fail.png")
    ctx.close(); sys.exit(3)
