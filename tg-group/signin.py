#!/usr/bin/env python3
"""向配置的 TG 群发送签到消息。cron 调用。"""
import asyncio, json, os, random, sys, time
from datetime import datetime
from telethon import TelegramClient

BASE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(BASE, "config.json")))

def log(msg):
    print(f"{datetime.now():%F %T} {msg}", flush=True)

async def main():
    # 随机延迟，避免每天整点规律发送
    delay = random.randint(0, cfg.get("random_delay_seconds", 600))
    log(f"delay {delay}s")
    await asyncio.sleep(delay)
    client = TelegramClient(os.path.join(BASE, "session"), cfg["api_id"], cfg["api_hash"])
    await client.connect()
    if not await client.is_user_authorized():
        log("FAIL session expired, rerun login.py")
        return 3
    rc = 0
    for target in cfg["targets"]:
        try:
            await client.send_message(target["chat"], target.get("message", "签到"))
            log(f"OK sent to {target['chat']}")
        except Exception as e:
            log(f"FAIL {target['chat']}: {e}")
            rc = 3
        await asyncio.sleep(random.randint(5, 20))
    await client.disconnect()
    return rc

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
