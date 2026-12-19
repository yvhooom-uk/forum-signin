#!/bin/bash
sleep $((RANDOM % 7200))
export DISPLAY=:99
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 > /tmp/xvfb.log 2>&1 & sleep 2)
pkill -x chromium 2>/dev/null; sleep 2
/opt/nodeseek-signin/venv/bin/python /opt/keepalive.py ns >> /opt/keepalive.log 2>&1
pkill -x chromium 2>/dev/null; sleep 2
/opt/sbsb-signin/venv/bin/python /opt/keepalive.py sb >> /opt/keepalive.log 2>&1
