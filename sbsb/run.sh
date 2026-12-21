#!/bin/bash
export DISPLAY=:99
# 通用配置：同目录 config.env（见仓库 config.example.env），改配置不用改脚本
[ -f /opt/sbsb-signin/config.env ] && set -a && . /opt/sbsb-signin/config.env && set +a
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 > /tmp/xvfb.log 2>&1 & sleep 2)
# ensure-proxy: config.env 配 SIGNIN_PROXY_SSH 时走 SSH SOCKS 出口
if [ -n "$SIGNIN_PROXY_SSH" ] && ! curl -s -m 5 --socks5-hostname 127.0.0.1:1080 https://api.ipify.org > /dev/null; then
  nohup su signin -c "ssh -i /opt/mmwx-signin/proxy.key -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=60 -N -D 127.0.0.1:1080 $SIGNIN_PROXY_SSH" > /tmp/socks.log 2>&1 &
  sleep 5
fi
pkill -TERM -x chromium 2>/dev/null; sleep 3
/opt/sbsb-signin/run_x.sh
rc=$?
notify=0
if [ $rc -eq 4 ]; then
  touch "/opt/sbsb-signin/.pending-crit-$(date +%F)"
  stamp=/opt/sbsb-signin/.crit-notified-$(date +%F)
  [ -f "$stamp" ] || { notify=1; touch "$stamp"; }
elif [ $rc -ne 0 ]; then
  notify=1
fi
if [ $notify -eq 1 ]; then
  [ -f /opt/sbsb-signin/tg.env ] && set -a && . /opt/sbsb-signin/tg.env && set +a
  if [ $rc -eq 4 ]; then msg="烧饼暴击卡不足，今天还没签到，请补购暴击卡，补好后脚本每小时自动检查并签到"; else msg="sbsb-signin 签到失败 rc=$rc $(tail -1 /opt/sbsb-signin/signin.log)"; fi
  curl -s -m 15 "https://api.telegram.org/bot${TG_BOT_TOKEN}/sendMessage" -d chat_id="${TG_CHAT_ID}" --data-urlencode text="$msg" > /dev/null
fi
# 签到成功报告（每天一次）：连续天数 + 最近连击奖励还有几天
if [ $rc -eq 0 ]; then
  rm -f "/opt/sbsb-signin/.pending-crit-$(date +%F)"
  stamp=/opt/sbsb-signin/.success-notified-$(date +%F)
  # 只在当天真正签到那次报告：日志里有 crit checkbox clicked 或 postcheck，且还没报过
  if [ ! -f "$stamp" ] && [ -f /opt/sbsb-signin/tg.env ] && grep -q "2026-12-20.*crit checkbox clicked" /opt/sbsb-signin/signin.log; then
    info=$(grep -E "STREAK|MILESTONE" /opt/sbsb-signin/signin.log | tail -2 | sed 's/^[^ ]* [^ ]* //')
    if [ -n "$info" ]; then
      set -a; . /opt/sbsb-signin/tg.env; set +a
      curl -s -m 15 "https://api.telegram.org/bot${TG_BOT_TOKEN}/sendMessage" -d chat_id="${TG_CHAT_ID}" --data-urlencode text="烧饼签到成功 $info" > /dev/null
      touch "$stamp"
    fi
  fi
fi
exit $rc
