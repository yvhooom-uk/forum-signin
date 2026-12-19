# forum-signin

NodeSeek + 烧饼论坛（sb.sb）每日自动签到，跑在你自己的 Linux VPS 上。
部署好之后每天自动签，失败会发 Telegram 提醒你，不用再惦记。

**人看**：照下面步骤一步步做。
**AI 看**：把仓库链接发给你的 AI 助手（Muse / ChatGPT / Codex 等），
让它先读 [AGENTS.md](AGENTS.md) 再照本文档部署。

## 这是什么原理

- VPS 上装一个 Chromium 浏览器加 Xvfb 虚拟桌面，浏览器资料（profile）持久化保存，
  登录一次，cookie 一直留着。
- 第一次登录由你自己通过远程桌面（VNC）完成，密码不经过脚本、不存任何文件。
- 之后 cron 定时打开签到页自动点签到；每 6-8 小时随机访问一次保活登录态。
- 签到失败或登录过期，通过你自己的 Telegram bot 发消息提醒。

## 需要准备

- 一台 Linux VPS（Debian 12/13 或 Ubuntu 22.04+，root 权限，1GB 内存够用，ARM/x86 都行）
- NodeSeek 和/或烧饼论坛账号（两个站可以只装一个）
- 一个 Telegram bot（可选，用于失败提醒；找 @BotFather 创建，拿到 token 和你的 chat id）

先测你的 VPS 能不能打开 NodeSeek，很多机房 IP 被 Cloudflare 直接拦（403）：

```bash
curl -o /dev/null -s -w "%{http_code}\n" https://www.nodeseek.com/
```

返回 200 才能用这台签 NodeSeek；403 就换一台（甲骨文、搬瓦工等有些 IP 可以，
RackNerd、DMIT 等很多不行，自己测）。烧饼论坛一般不拦机房 IP。

## 部署

以下以 root 执行，两个站都装；只装一个就跳过另一个的目录。

```bash
# 1. 装依赖
apt-get update
apt-get install -y chromium xvfb x11vnc novnc websockify python3-venv xdotool fonts-noto-cjk imagemagick

# 2. 拉代码放好
git clone https://github.com/yvhooom-uk/forum-signin.git
cd forum-signin
mkdir -p /opt/nodeseek-signin /opt/sbsb-signin
cp -r nodeseek/* /opt/nodeseek-signin/
cp -r sbsb/* /opt/sbsb-signin/
cp keepalive.py keepalive.sh /opt/

# 3. Python 环境（Playwright 只用来读页面状态，不下载它自带的浏览器）
python3 -m venv /opt/nodeseek-signin/venv
/opt/nodeseek-signin/venv/bin/pip install playwright
cp -r /opt/nodeseek-signin/venv /opt/sbsb-signin/venv
chmod +x /opt/nodeseek-signin/run.sh /opt/sbsb-signin/run.sh /opt/sbsb-signin/run_x.sh /opt/keepalive.sh
```

Telegram 失败提醒（可选但推荐）：在两个目录各放一个 tg.env，填你自己的 bot：

```bash
cat > /opt/nodeseek-signin/tg.env <<'EOF2'
TG_BOT_TOKEN=你的bot token
TG_CHAT_ID=你的chat id
EOF2
cp /opt/nodeseek-signin/tg.env /opt/sbsb-signin/tg.env
chmod 600 /opt/nodeseek-signin/tg.env /opt/sbsb-signin/tg.env
```

## 第一次登录（每个站做一次）

在 VPS 上启动虚拟桌面和远程桌面（只监听本机，不暴露公网）：

```bash
export DISPLAY=:99
Xvfb :99 -screen 0 1280x800x24 &
x11vnc -storepasswd <自设一个VNC密码> /opt/vnc.pass
x11vnc -display :99 -rfbauth /opt/vnc.pass -localhost -forever -shared &
websockify --web=/usr/share/novnc 127.0.0.1:6080 127.0.0.1:5900 &
```

然后打开浏览器登录 NodeSeek：

```bash
chromium --no-sandbox --user-data-dir=/opt/nodeseek-signin/profile \
  --window-size=1280,800 https://www.nodeseek.com/signIn.html &
```

你这边：用 Termius（或 ssh -L 6080:127.0.0.1:6080）把 VPS 的 6080 转发到本地，
手机/电脑浏览器打开 http://127.0.0.1:6080/vnc.html ，输 VNC 密码，
就能看到 VPS 上的浏览器，自己输账号密码登录（Cloudflare 验证框自己点一下）。

烧饼论坛同理，profile 和地址换掉：

```bash
pkill -x chromium
chromium --no-sandbox --user-data-dir=/opt/sbsb-signin/profile \
  --window-size=1280,800 https://sb.sb/login/ &
```

注意：烧饼账号如果绑了通行密钥（passkey）两步验证，远程浏览器过不了，
先在手机上解绑通行密钥，密码登录成功后再绑回去，登录态不受影响。

两个站都登录完，关掉远程桌面：

```bash
pkill -x chromium; pkill x11vnc; pkill websockify
```

## 定时签到

服务器时区先设成 Asia/Shanghai（或 Asia/Singapore），然后 crontab -e 加：

```
1 0 * * * /opt/nodeseek-signin/run.sh
11 0 * * * /opt/nodeseek-signin/run.sh
31 0 * * * /opt/nodeseek-signin/run.sh
1 8 * * * /opt/sbsb-signin/run.sh
11 8 * * * /opt/sbsb-signin/run.sh
31 8 * * * /opt/sbsb-signin/run.sh
17 */6 * * * /opt/keepalive.sh
```

NodeSeek 夜里 0 点签（排名靠前），烧饼早上 8 点签，
每个时间点失败后 10 分钟、30 分钟各重试一次。
保活每 6 小时触发、随机延迟 0-2 小时，实际间隔 6-8 小时。

## 验证是否装好

手动跑一次（当天已签过会显示 OK already，这也是正常的）：

```bash
/opt/nodeseek-signin/run.sh; tail -3 /opt/nodeseek-signin/signin.log
/opt/sbsb-signin/run.sh; tail -3 /opt/sbsb-signin/signin.log
```

日志出现 OK 就成了。之后每天看 Telegram 有没有失败提醒即可，
没消息就是签上了。

## 两个站的坑（改代码前先看）

### NodeSeek
- Cloudflare 验证：headless 浏览器过不了，必须 headed + Xvfb（脚本已处理）。
- 验证框位置固定，脚本用坐标点击；Playwright 在这个站可以用。
- 机房 IP 被拦是 IP 问题，换机器，别折腾脚本。

### 烧饼论坛
- 人机验证是 Cap（cap-widget），能识别 Playwright 自动化，
  用 Playwright 点验证必失败（控制台报 Blocked by instrumentation）。
- 所以烧饼走普通 Chromium + xdotool 模拟鼠标点击（sbsb/run_x.sh），
  Playwright 只用来签到前后读页面确认状态。不要改回 Playwright 点击。
- 点击坐标是按 1280x800 窗口定的，改窗口大小要同步改坐标。
- 暴击卡：脚本默认不勾「使用暴击卡」，只在连续签到奖励时才该用。
  暴击卡不足时脚本会发 Telegram 提醒你去商城补。

## 常见问题

**签到失败收到提醒怎么办？**
先看对应目录 signin.log 最后几行。多数是登录过期，重新走一次「第一次登录」即可，
profile 不要删。烧饼失败截图在 /opt/sbsb-signin/x-result.png。

**cookie 能保持多久？**
不确定，保活就是为延长它。掉了会有提醒，重新登录一次几分钟的事。

**VNC 安全吗？**
x11vnc 和 websockify 都只监听 127.0.0.1，靠 SSH 转发访问，
不要改成监听公网。登录完记得关掉。

**profile 目录能备份/迁移吗？**
可以，整个目录拷到新机器同路径即可。但它含登录 cookie，
等同你的账号凭证，不要上传网盘、不要提交 git、不要发给任何人。
tg.env 含 bot token，同理。

## 目录结构

```
nodeseek/   NodeSeek 签到（signin.py + run.sh）
sbsb/       烧饼签到（signin.py 读状态 + run_x.sh 模拟点击 + run.sh 入口）
keepalive.py / keepalive.sh   登录态保活
tg.env.example   Telegram 提醒配置示例
```

## 说明

自用工具，签到规则和页面改版可能导致失效，失效时看日志和截图调整。
请遵守两个论坛的规则，风险自负。
