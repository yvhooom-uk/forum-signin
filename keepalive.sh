#!/bin/bash
sleep $((RANDOM % 7200))
export DISPLAY=:99
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 > /tmp/xvfb.log 2>&1 & sleep 2)
pkill -TERM -x chromium 2>/dev/null; sleep 3
/opt/nodeseek-signin/venv/bin/python /opt/keepalive.py ns >> /opt/keepalive.log 2>&1
pkill -TERM -x chromium 2>/dev/null; sleep 3
/opt/sbsb-signin/venv/bin/python /opt/keepalive.py sb >> /opt/keepalive.log 2>&1
# 装了 mmwx 模块才跑这一段（登录态短，不保活一天就掉）
if [ -d /opt/mmwx-signin/profile ]; then
  pkill -TERM -x chromium 2>/dev/null; sleep 3
  [ -f /opt/mmwx-signin/config.env ] && set -a && . /opt/mmwx-signin/config.env && set +a
  if [ -n "$MMWX_PROXY_SSH" ] && ! curl -s -m 5 --socks5-hostname 127.0.0.1:1080 https://api.ipify.org > /dev/null; then
    nohup ssh -i /opt/mmwx-signin/proxy.key -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=60 -N -D 127.0.0.1:1080 $MMWX_PROXY_SSH > /tmp/socks.log 2>&1 &
    sleep 5
  fi
  MMWX_PROXY=${MMWX_PROXY:-} /opt/mmwx-signin/venv/bin/python /opt/keepalive.py mmwx >> /opt/keepalive.log 2>&1
fi
