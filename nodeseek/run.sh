#!/bin/bash
export DISPLAY=:99
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 > /tmp/xvfb.log 2>&1 & sleep 2)
pkill -x chromium 2>/dev/null; sleep 2
/opt/nodeseek-signin/venv/bin/python /opt/nodeseek-signin/signin.py >> /opt/nodeseek-signin/signin.log 2>&1
rc=$?
if [ $rc -ne 0 ]; then
  set -a; . /opt/nodeseek-signin/tg.env; set +a
  msg="nodeseek-signin 签到失败 rc=$rc $(tail -1 /opt/nodeseek-signin/signin.log)"
  curl -s -m 15 "https://api.telegram.org/bot${TG_BOT_TOKEN}/sendMessage" -d chat_id="${TG_CHAT_ID}" --data-urlencode text="$msg" > /dev/null
fi
exit $rc
