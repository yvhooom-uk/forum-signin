#!/bin/bash
# 每小时重试入口：只有当天因暴击卡不足没签成（存在 pending 标记）才真正检查，
# 已签到或正常签完的日子直接退出，不打开浏览器。
[ -f "/opt/sbsb-signin/.pending-crit-$(date +%F)" ] || exit 0
exec /opt/sbsb-signin/run.sh
