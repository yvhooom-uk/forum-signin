#!/bin/bash
cd /opt/tg-group-signin
./venv/bin/python signin.py >> signin.log 2>&1
rc=$?
if [ $rc -ne 0 ] && [ -f tg.env ]; then
  set -a; . ./tg.env; set +a
  msg="tg-group-signin 失败 rc=$rc $(tail -1 signin.log)"
  curl -s -m 15 "https://api.telegram.org/bot${TG_BOT_TOKEN}/sendMessage" -d chat_id="${TG_CHAT_ID}" --data-urlencode text="$msg" > /dev/null
fi
exit $rc
