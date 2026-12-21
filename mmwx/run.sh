#!/bin/bash
export DISPLAY=:99
[ -f /opt/mmwx-signin/config.env ] && set -a && . /opt/mmwx-signin/config.env && set +a
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 > /tmp/xvfb.log 2>&1 & sleep 2)
# 出口代理（甲骨文 IP 过不了 Turnstile 时用，config.env 里配 MMWX_PROXY_SSH=root@host）
if [ -n "$MMWX_PROXY_SSH" ] && ! curl -s -m 5 --socks5-hostname 127.0.0.1:1080 https://api.ipify.org > /dev/null; then
  nohup su signin -c "ssh -i /opt/mmwx-signin/proxy.key -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=60 -N -D 127.0.0.1:1080 $MMWX_PROXY_SSH" > /tmp/socks.log 2>&1 &
  sleep 5
fi
pkill -TERM -x chromium 2>/dev/null; sleep 3
out=$(su signin -c "DISPLAY=:99 MMWX_PROXY=${MMWX_PROXY:-} /opt/mmwx-signin/venv/bin/python /opt/mmwx-signin/signin.py" 2>&1)
rc=$?
echo "$out" >> /opt/mmwx-signin/signin.log
if [ -f /opt/mmwx-signin/tg.env ]; then
  set -a; . /opt/mmwx-signin/tg.env; set +a
  result=$(echo "$out" | grep RESULT | sed 's/^[^ ]* [^ ]* RESULT //')
  if [ $rc -eq 0 ]; then msg="mmwx签到成功 $result"; else msg="mmwx签到失败 rc=$rc $result"; fi
  curl -s -m 15 "https://api.telegram.org/bot${TG_BOT_TOKEN}/sendMessage" -d chat_id="${TG_CHAT_ID}" --data-urlencode text="$msg" > /dev/null
fi
exit $rc
