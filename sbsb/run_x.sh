#!/bin/bash
export DISPLAY=:99
[ -f /opt/sbsb-signin/config.env ] && set -a && . /opt/sbsb-signin/config.env && set +a
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 > /tmp/xvfb.log 2>&1 & sleep 2)
systemctl is-active --quiet sb-browser || systemctl start sb-browser
sleep 2
# check state first (read-only, persistent browser via CDP)
out=$(/opt/sbsb-signin/venv/bin/python /opt/sbsb-signin/signin.py 2>&1)
echo "$(date +%F\ %T) precheck: $out" >> /opt/sbsb-signin/signin.log
if echo "$out" | grep -q "OK already"; then exit 0; fi
if echo "$out" | grep -q "crit card empty"; then exit 4; fi
# bring sb window to front for xdotool clicks
xdotool search --name "sb.sb|烧饼|Check" windowactivate --sync 2>/dev/null || xdotool search --class chromium windowactivate --sync 2>/dev/null
sleep 2
xdotool mousemove 800 500; sleep 1
if [ "${SB_CRIT_MODE:-milestone}" = "daily" ]; then
  xdotool mousemove 864 345; sleep 1; xdotool click 1; sleep 1
  echo "$(date +%F\ %T) crit checkbox clicked" >> /opt/sbsb-signin/signin.log
fi
xdotool mousemove 955 322; sleep 1; xdotool click 1
sleep 4
xdotool mousemove 400 600; sleep 1
xdotool mousemove 543 508; sleep 1; xdotool click 1
sleep 14
import -window root /opt/sbsb-signin/x-result.png
/opt/sbsb-signin/venv/bin/python /opt/sbsb-signin/read_banner.py >> /opt/sbsb-signin/signin.log 2>&1
out=$(/opt/sbsb-signin/venv/bin/python /opt/sbsb-signin/signin.py 2>&1)
echo "$(date +%F\ %T) postcheck: $out" >> /opt/sbsb-signin/signin.log
echo "$out" | grep -q "OK already"
