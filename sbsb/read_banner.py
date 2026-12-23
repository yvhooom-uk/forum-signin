import re, datetime
from playwright.sync_api import sync_playwright
def log(m): print(datetime.datetime.now().strftime("%F %T"), m, flush=True)
try:
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9225")
        page = b.contexts[0].pages[0]
        text = page.inner_text("body")
        for l in text.splitlines():
            if "饼" in l and ("基础" in l or "翻倍" in l):
                log("REWARDLINE " + l.strip()[:120])
        rw = re.search(r"基础\s*(\d+)\s*饼(?:，连击奖励\s*(\d+)\s*饼)?(?:，翻倍后共\s*(\d+)\s*饼)?", text)
        if rw:
            parts=[f"基础{rw.group(1)}饼"]
            if rw.group(2): parts.append(f"连击奖励{rw.group(2)}饼")
            if rw.group(3): parts.append(f"翻倍后共{rw.group(3)}饼")
            log("REWARD " + "，".join(parts))
except Exception as e:
    log("banner read fail " + str(e)[:100])
