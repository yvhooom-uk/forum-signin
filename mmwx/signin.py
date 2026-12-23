import datetime, os, re, sys
from playwright.sync_api import sync_playwright

def log(msg):
    print(datetime.datetime.now().strftime("%F %T"), msg, flush=True)

proxy = os.environ.get("MMWX_PROXY", "")
with sync_playwright() as p:
    # 常驻浏览器（systemd 服务）经 CDP 接入，不再每次开关浏览器
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
    ctx = browser.contexts[0]
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://license.miaomiaowux.com/backpack", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5000)
    if "/login" in page.url:
        log("FAIL not logged in")
        os._exit(2)
    text = page.inner_text("body")
    done = any(k in text for k in ("Checked in today","今日已签到","签到成功","本次未中奖","连续未中"))
    if not done:
        clicked = False
        for sel in ["button:has-text('Check in')", "button:has-text('签到')", "button:has-text('Daily check-in')"]:
            try:
                el = page.locator(sel).first
                if el.count() > 0 and el.is_visible():
                    el.click(timeout=5000, force=True)
                    clicked = True
                    log("clicked " + sel)
                    break
            except Exception as e:
                log("click fail " + sel + " " + str(e)[:100])
        page.wait_for_timeout(5000)
        text = page.inner_text("body")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    # 只报今日获得：暴击/中奖/未中奖那一行，排除规则说明行
    reward = [l for l in lines
              if any(k in l for k in ("Critical", "暴击", "爆击", "未中奖", "中奖了", "获得"))
              and not any(k in l for k in ("概率为", "每一份", "累计", "暴击率", "爆击率", "Crit rate"))]
    prob = re.search(r"本次概率\s*([\d.]+%)", text)
    crit = re.search(r"爆击率\s*(\d+%)（付费", text)
    parts = []
    if prob: parts.append(f"本次概率 {prob.group(1)}")
    if crit: parts.append(f"爆击率 {crit.group(1)}")
    suffix = "（" + "，".join(parts) + "）" if parts else ""
    log("RESULT " + (reward[0] if reward else "今日已签到，无奖励信息") + suffix)
    if any(k in text for k in ("Checked in today","今日已签到","签到成功","本次未中奖","连续未中")):
        log("OK checked in")
        os._exit(0)
    log("FAIL not checked in")
    os._exit(1)
