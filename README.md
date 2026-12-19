# forum-signin

NodeSeek + 烧饼论坛（sb.sb）每日自动签到，跑在自己的 Linux VPS 上。
给 AI agent 接入用：照本文档部署即可，不需要改代码。

## 原理

- 服务器上装 Chromium + Xvfb 虚拟桌面，浏览器 profile 持久化保存登录态。
- 第一次登录由账号主人自己通过 VNC 远程桌面完成，密码不经过脚本、不存文件。
- 之后 cron 定时打开签到页自动签到，失败通过 Telegram bot 提醒。
- 每 6-8 小时随机访问一次保活 cookie。

## 两个站的坑（重要）

### NodeSeek（夜里 00:01 签）
- Cloudflare 验证：机房 IP 很多直接 403，先 curl 测目标机器能不能打开 nodeseek.com，200 才行。
- headless 浏览器过不了验证，必须 headed + Xvfb。
- 验证框位置固定，脚本坐标点击；Playwright 可以用。

### 烧饼论坛 sb.sb（早上 08:01 签）
- 人机验证是 Cap（cap-widget），能识别 Playwright 自动化，点击必失败
  （控制台报 Blocked by instrumentation）。
- 必须用普通 Chromium + xdotool 模拟鼠标点击，见 sbsb/run_x.sh。
- 账号若绑了通行密钥（passkey），远程浏览器过不了两步验证，
  需先在手机上解绑，登录成功后再绑回，登录态不受影响。
- 暴击卡：只在连续签到奖励时用，日常签到不要勾选「使用暴击卡」。
  脚本发现暴击卡不足会发 Telegram 提醒主人去商城补。

## 部署（Debian/Ubuntu，root）

```bash
apt-get install -y chromium xvfb x11vnc novnc websockify python3-venv xdotool fonts-noto-cjk imagemagick
mkdir -p /opt/nodeseek-signin /opt/sbsb-signin
cp -r nodeseek/* /opt/nodeseek-signin/
cp -r sbsb/* /opt/sbsb-signin/
cp keepalive.py keepalive.sh /opt/
python3 -m venv /opt/nodeseek-signin/venv && /opt/nodeseek-signin/venv/bin/pip install playwright
cp -r /opt/nodeseek-signin/venv /opt/sbsb-signin/venv
chmod +x /opt/nodeseek-signin/run.sh /opt/sbsb-signin/run.sh /opt/sbsb-signin/run_x.sh /opt/keepalive.sh
```

Telegram 提醒（可选）：把自己的 bot token 写进两个目录的 tg.env（chmod 600）：

```
TG_BOT_TOKEN=你的bot token
TG_CHAT_ID=你的chat id
```

## 第一次登录（每个站一次）

```bash
export DISPLAY=:99
Xvfb :99 -screen 0 1280x800x24 &
x11vnc -storepasswd <自设密码> /opt/vnc.pass
chromium --no-sandbox --user-data-dir=/opt/nodeseek-signin/profile --window-size=1280,800 https://www.nodeseek.com/signIn.html &
x11vnc -display :99 -rfbauth /opt/vnc.pass -localhost -forever -shared &
websockify --web=/usr/share/novnc 127.0.0.1:6080 127.0.0.1:5900 &
```

主人用 Termius 端口转发（本地 6080 -> 服务器 127.0.0.1:6080），
手机浏览器打开 http://127.0.0.1:6080/vnc.html 登录。
烧饼论坛 profile 换 /opt/sbsb-signin/profile，地址 https://sb.sb/login/ 。
登录完关掉 x11vnc 和 websockify，VNC 不要暴露公网。

## 定时（crontab，服务器时区设为 Asia/Shanghai 或 Asia/Singapore）

```
1 0 * * * /opt/nodeseek-signin/run.sh
11 0 * * * /opt/nodeseek-signin/run.sh
31 0 * * * /opt/nodeseek-signin/run.sh
1 8 * * * /opt/sbsb-signin/run.sh
11 8 * * * /opt/sbsb-signin/run.sh
31 8 * * * /opt/sbsb-signin/run.sh
17 */6 * * * /opt/keepalive.sh
```

## 验证

手动跑一次 /opt/nodeseek-signin/run.sh 和 /opt/sbsb-signin/run.sh，
看各自 signin.log 出现 OK。已签到的日子会显示 OK already。

## 注意

- profile 目录含登录 cookie，等同账号凭证，不要提交 git、不要外发。
- tg.env 含 bot token，不要提交 git。
- cookie 掉登录时脚本发 Telegram 提醒，重新走一次 VNC 登录即可。
