# forum-signin

NodeSeek + 烧饼论坛（sb.sb）每日自动签到，跑在你自己的 Linux VPS 上。
另有可选的 Telegram 群签到（往群里自动发「签到」），不用可以不装。
部署好之后每天自动签，失败会发 Telegram 提醒你，不用再惦记。

**人看**：照下面步骤一步步做。
**AI 看**：把仓库链接发给你的 AI 助手（Muse / ChatGPT / Codex 等），
让它先读 [AGENTS.md](AGENTS.md) 再照本文档部署。

## 这是什么原理

- VPS 上装一个 Chromium 浏览器加 Xvfb 虚拟桌面，浏览器资料（profile）持久化保存，
  登录一次，cookie 一直留着。
- 第一次登录由你自己通过远程桌面（VNC）完成，密码不经过脚本、不存任何文件。
- 之后三个页面（NodeSeek、烧饼、mmwx）各开一个常驻浏览器不关，
每小时自动刷新一次保活登录态；cron 定时经 CDP 接入常驻页面点签到，
不再反复开关浏览器。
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

登录要你本人操作：VPS 上开一个远程桌面，你通过 SSH 隧道连过去，
在 VPS 的浏览器里输账号密码。密码只进论坛网站，不经过脚本、不存文件。

### 第 1 步：在 VPS 上启动远程桌面

SSH 登录 VPS，执行（只监听 127.0.0.1，不暴露公网）：

```bash
export DISPLAY=:99
Xvfb :99 -screen 0 1280x800x24 &
x11vnc -storepasswd <自设一个VNC密码> /opt/vnc.pass
x11vnc -display :99 -rfbauth /opt/vnc.pass -localhost -forever -shared &
websockify --web=/usr/share/novnc 127.0.0.1:6080 127.0.0.1:5900 &
```

再打开浏览器到 NodeSeek 登录页：

```bash
chromium --no-sandbox --user-data-dir=/opt/nodeseek-signin/profile \
  --window-size=1280,800 https://www.nodeseek.com/signIn.html &
```

### 第 2 步：把 VPS 的 6080 转发到你本地

三选一：

**Termius（手机/电脑）**：新建 Port Forwarding 规则，类型选 Local：
- Local（本地端口）：6080
- Intermediate / Host（中间主机）：选你的 VPS
- Destination（目标）：127.0.0.1，端口 6080

保存后点启动，保持连接不要断。

**电脑终端**：

```bash
ssh -L 6080:127.0.0.1:6080 root@你的VPS地址
```

保持这个终端开着。

**已经 SSH 登录 VPS 的人**：另开一个终端执行上面命令，
不要在已登录的会话里套娃。

### 第 3 步：浏览器打开远程桌面并登录

手机/电脑浏览器打开：http://127.0.0.1:6080/vnc.html
点 Connect，输入第 1 步自设的 VNC 密码，就能看到 VPS 上的浏览器窗口。

- 地址栏显示 127.0.0.1「未加密」是正常的：这一段在你自己设备内部，
  真正过网络的那段走 SSH 隧道，是加密的。
- 在页面里输 NodeSeek 账号密码登录，Cloudflare 验证框自己点一下。
- 手机上打字：点页面里的输入框后用 noVNC 的虚拟键盘按钮调出键盘，
  粘贴通常不好使，密码建议手动输入。
- 登录成功看到论坛首页即可，关掉浏览器标签页。

### 第 4 步：烧饼论坛同理

VPS 上换一个浏览器 profile 打开烧饼登录页，重复第 3 步：

```bash
pkill -x chromium
chromium --no-sandbox --user-data-dir=/opt/sbsb-signin/profile \
  --window-size=1280,800 https://sb.sb/login/ &
```

注意：烧饼账号如果绑了通行密钥（passkey）两步验证，远程浏览器过不了，
先在手机上解绑通行密钥，密码登录成功后再绑回去，登录态不受影响。

### 第 5 步：关掉远程桌面

两个站都登录完，在 VPS 上执行，并断开本地转发：

```bash
pkill -x chromium; pkill x11vnc; pkill websockify
```

以后登录过期需要重登时，重复这五步即可，profile 目录不要删。

## 配置（通用）

所有可选项都在 config.env 里，改配置不用改脚本：
把 config.example.env 复制到对应模块目录改名为 config.env，按注释修改。
目前可配：NodeSeek 收益模式 SIGNIN_MODE（random 拼手气 / fixed 固定 5 个）、
烧饼暴击卡模式 SB_CRIT_MODE（milestone 只在连签奖励时用 / daily 每天都用 / never 不用）。
不放 config.env 就全部用默认值。

## mmwx 许可证站签到（可选模块）

license.miaomiaowux.com 的 Backpack & Check-in 每日签到，模块在 mmwx/，
部署到 /opt/mmwx-signin/，方法同上（首次 VNC 手动登录）。
注意：mmwx 登录页 Turnstile 对出口 IP 很挑，甲骨文、搬瓦工等机房 IP
实测直接验证失败，连点都不给过；换一个干净的美国出口 IP 后不用点、
自动 Success。部署前先拿出口 IP 试登录页，验证能自动过再用。
在 config.env 里配 MMWX_PROXY + MMWX_PROXY_SSH，让浏览器走干净出口的
SSH SOCKS（建议与其它模块分开端口，如 mmwx 用 1083、其它用 1080），
proxy.key 放模块目录，出口机公钥建议加 restrict,port-forwarding 限制。
签到结果（概率、暴击、奖励）通过 Telegram 报告。

## 定时签到

服务器时区先设成 Asia/Shanghai（或 Asia/Singapore），然后 crontab -e 加：

```
1 0 * * * /opt/nodeseek-signin/run.sh
11 0 * * * /opt/nodeseek-signin/run.sh
31 0 * * * /opt/nodeseek-signin/run.sh
1 8 * * * /opt/sbsb-signin/run.sh
11 8 * * * /opt/sbsb-signin/run.sh
31 8 * * * /opt/sbsb-signin/run.sh
43 * * * * /opt/signin-refresh.sh
```

NodeSeek 夜里 0 点签（排名靠前），烧饼早上 8 点签，
每个时间点失败后 10 分钟、30 分钟各重试一次。
常驻浏览器：persistent/ 下有三个 systemd 服务（ns/sb/mmwx-browser），
页面常开不关，refresh.sh 每小时（随机延迟 0-10 分钟）刷新三个页面。
签到脚本经 CDP（9224/9225/9223）接入常驻页面，不杀浏览器；
脚本退出用 os._exit，避免 Playwright 清理时把常驻浏览器带关。
旧 keepalive.* 已弃用，不要再装。

## 验证是否装好

手动跑一次（当天已签过会显示 OK already，这也是正常的）：

```bash
/opt/nodeseek-signin/run.sh; tail -3 /opt/nodeseek-signin/signin.log
/opt/sbsb-signin/run.sh; tail -3 /opt/sbsb-signin/signin.log
```

日志出现 OK 就成了。之后每天看 Telegram 有没有失败提醒即可，
没消息就是签上了。

## 可选：Telegram 群签到

有些 TG 群每天在群里发「签到」领积分。这个模块用你的 TG 账号定时往群里发消息。

**先说清风险，再决定装不装：**
- 这是把你的 TG 账号登录态（session 文件）放在 VPS 上，session 等同账号凭证，
  机器被入侵等于账号被盗。只建议放在你完全信任的机器上。
- 自动化发消息违反 Telegram 服务条款，理论上有封号风险；脚本已加随机延迟降低规律性，
  但不能保证。介意就别装，手动发也一样。

装的话：

```bash
# 1. 在 my.telegram.org 登录，API development tools 里申请 api_id 和 api_hash
mkdir -p /opt/tg-group-signin
cp -r tg-group/* /opt/tg-group-signin/
cd /opt/tg-group-signin
cp config.example.json config.json
# 编辑 config.json：填 api_id、api_hash、目标群（@用户名或群ID）、签到消息内容
python3 -m venv venv && ./venv/bin/pip install telethon
chmod +x run.sh

# 2. 首次登录（自己运行，交互式输手机号、验证码、两步验证密码）
./venv/bin/python login.py

# 3. 手动测一次，确认群里收到消息
./run.sh; tail -3 signin.log

# 4. 定时：crontab -e 加一行（时间按群的签到规则改，脚本内还有 0-10 分钟随机延迟）
# 5 8 * * * /opt/tg-group-signin/run.sh
```

失败提醒：把前面用的 tg.env 拷一份到 /opt/tg-group-signin/ 即可（bot 提醒，不影响账号本身）。
session 过期时日志报 FAIL session expired，重新跑 login.py。


## 两个站的坑（改代码前先看）

### NodeSeek
- Cloudflare 验证：headless 浏览器过不了，必须 headed + Xvfb（脚本已处理）。
- 验证框位置固定，脚本用坐标点击；Playwright 在这个站可以用。
- 机房 IP 被拦是 IP 问题，换机器，别折腾脚本。
- 收益模式可选，改配置不用改脚本：把仓库的 config.example.env 复制到
  /opt/nodeseek-signin/config.env，SIGNIN_MODE=random 是拼手气（默认），
  SIGNIN_MODE=fixed 是固定 5 个。

### 烧饼论坛
- 人机验证是 Cap（cap-widget），能识别 Playwright 自动化，
  用 Playwright 点验证必失败（控制台报 Blocked by instrumentation）。
- 所以烧饼走普通 Chromium + xdotool 模拟鼠标点击（sbsb/run_x.sh），
  Playwright 只用来签到前后读页面确认状态。不要改回 Playwright 点击。
- 点击坐标是按 1280x800 窗口定的，改窗口大小要同步改坐标。
- 暴击卡模式 SB_CRIT_MODE（config.env 里配）：milestone（默认，只在连续签到奖励时用）、
  daily（每天签到都勾「使用暴击卡」）、never（不用）。
- daily 模式下暴击卡为 0 时脚本不签到，发 Telegram 通知你补购（每天只通知一次），
  之后靠每小时的 cron 重试：你补好卡后一小时内自动用卡签到，当天任务结束。
  用 daily 模式记得在 crontab 加每小时一行：`7 9-23 * * * /opt/sbsb-signin/hourly.sh`
  （hourly.sh 只在当天因暴击卡不足没签成时才真正检查；已签到的日子直接退出，不打开浏览器。）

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
tg-group/   可选：Telegram 群签到（login.py + signin.py + run.sh）
```

## 说明

自用工具，签到规则和页面改版可能导致失效，失效时看日志和截图调整。
请遵守两个论坛的规则，风险自负。
