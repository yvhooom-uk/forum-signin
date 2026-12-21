#!/bin/bash
export DISPLAY=:99
# 通用配置：同目录 config.env（见仓库 config.example.env），改配置不用改脚本
[ -f /opt/nodeseek-signin/config.env ] && set -a && . /opt/nodeseek-signin/config.env && set +a
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 > /tmp/xvfb.log 2>&1 & sleep 2)
pkill -TERM -x chromium 2>/dev/null; sleep 3
out=$(/opt/nodeseek-signin/venv/bin/python /opt/nodeseek-signin/signin.py 2>&1)
rc=$?
echo "$out" >> /opt/nodeseek-signin/signin.log
if [ -f /opt/nodeseek-signin/tg.env ]; then
  set -a; . /opt/nodeseek-signin/tg.env; set +a
  result=$(echo "$out" | grep -oE "获得鸡腿[0-9]+个" | tail -1)
  [ -z "$result" ] && result=$(echo "$out" | grep -E "OK |FAIL" | tail -1 | sed 's/^[^ ]* [^ ]* //')
  if [ $rc -eq 0 ]; then msg="NodeSeek签到成功 $result"; else msg="NodeSeek签到失败 rc=$rc $result"; fi
  # 兜底重试已签到时不重复报成功
  if [ $rc -ne 0 ] || ! echo "$out" | grep -q "OK already"; then
    curl -s -m 15 "https://api.telegram.org/bot${TG_BOT_TOKEN}/sendMessage" -d chat_id="${TG_CHAT_ID}" --data-urlencode text="$msg" > /dev/null
  fi
fi
exit $rc
