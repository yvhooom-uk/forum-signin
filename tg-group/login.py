#!/usr/bin/env python3
"""首次登录 Telegram 账号，生成 session 文件。由账号主人自己运行。"""
import json, os, sys
from telethon.sync import TelegramClient

BASE = os.path.dirname(os.path.abspath(__file__))
cfg_path = os.path.join(BASE, "config.json")
if not os.path.exists(cfg_path):
    sys.exit("先 cp config.example.json config.json 并填 api_id/api_hash")
cfg = json.load(open(cfg_path))

client = TelegramClient(os.path.join(BASE, "session"), cfg["api_id"], cfg["api_hash"])
client.start()  # 交互式输手机号、验证码、两步验证密码
me = client.get_me()
print(f"登录成功: {me.first_name} (@{me.username})")
print("session 文件已生成，不要外发，等同账号凭证。")
client.disconnect()
