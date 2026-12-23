# 给 AI agent 的部署说明

用户让你部署这个仓库时，按以下顺序执行，不要自由发挥改脚本逻辑。

## 前置检查
1. 确认目标机器：Debian/Ubuntu、root、时区 Asia/Shanghai 或 Asia/Singapore。
2. 测 NodeSeek 可达性：`curl -o /dev/null -s -w "%{http_code}" https://www.nodeseek.com/`
   不是 200 就告诉用户这台机器 IP 被 Cloudflare 拦，签不了 NodeSeek，换机器；
   烧饼论坛不受影响，可单独部署。

## 部署
照 README「部署」一节命令执行。注意：
- Playwright 只 pip install，不要 `playwright install` 下载浏览器，用系统 chromium。
- tg.env 用用户自己的 Telegram bot token/chat id，用户没给就跳过提醒功能并说明。

## 登录（必须用户本人操作）
- 你负责启动 Xvfb + x11vnc + websockify + chromium（命令见 README 第一次登录第 1 步），
  全部只监听 127.0.0.1，VNC 密码让用户自设或生成后明确告诉用户。
- 把转发方法讲清楚让用户照做（README 第 2 步）：Termius 选 Local 转发，
  本地 6080、中间主机选 VPS、目标 127.0.0.1:6080；或电脑执行
  ssh -L 6080:127.0.0.1:6080 root@VPS地址 并保持终端开着。
- 用户浏览器打开 http://127.0.0.1:6080/vnc.html 输 VNC 密码，
  自己输论坛账号密码登录。提醒用户 127.0.0.1 显示未加密正常，过网段走 SSH 加密。
- 两个站 profile 分开：nodeseek 用 /opt/nodeseek-signin/profile，
  烧饼用 /opt/sbsb-signin/profile，切换前 pkill -TERM -x chromium 并等 3 秒正常关闭，不要强杀，强杀会丢登录态。
- 不要向用户索要论坛密码，不要替用户输密码。
- 烧饼账号绑了通行密钥时，提醒用户先在手机解绑，登录后再绑回。
- 登录完成后关闭 x11vnc 和 websockify。

## 常驻浏览器与保活（必须自己加，不要等用户提醒）
- 三个页面各开一个常驻浏览器不关：persistent/ 下 systemd 服务
  ns-browser（CDP 9224）、sb-browser（9225）、mmwx-browser（9223），
  refresh.py/refresh.sh 每小时刷新三个页面，crontab 加 43 * * * *。
- 签到脚本经 CDP 接入常驻页面，禁止 pkill 杀浏览器；退出用 os._exit，
  否则 Playwright 清理会把常驻浏览器带关。
- mmwx 出口 IP 必须干净：机房 IP 过不了 Turnstile，先实测登录页
  能自动 Success 再部署；mmwx 出口与其它模块分开端口。

## 定时与验证
- crontab 照 README 表格加，不要改时间（NodeSeek 0 点、烧饼 8 点是签到规则决定的）。
- 手动各跑一次 run.sh，日志出现 OK 或 OK already 才算部署完成，
  把日志结果报给用户。失败看 signin.log 和截图排查，不要盲目重试超过 3 次。

## 禁止事项
- 不要用 Playwright 点击烧饼的人机验证（Cap 会识别自动化，必失败），
  烧饼点击只能走 sbsb/run_x.sh 的 xdotool 路径。
- 不要把 profile 目录、tg.env 提交 git 或外发，含登录凭证。
- 不要把 VNC 暴露到公网。
- 日常签到不要勾选烧饼的「使用暴击卡」，只在连续签到奖励时用。

## 可选模块：TG 群签到
- 默认不装。用户明确要装才部署，并先把风险讲清：session 等同账号凭证放 VPS 上、
  自动化发消息违反 TG 条款有封号风险。用户确认后再继续。
- api_id/api_hash 让用户自己去 my.telegram.org 申请，不要替用户申请。
- login.py 必须用户自己交互运行输手机号/验证码，不要索要验证码。
- session 文件和 config.json 不要提交 git、不要外发。
