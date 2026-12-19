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
- 你负责启动 Xvfb + x11vnc + websockify + chromium（命令见 README），
  全部只监听 127.0.0.1。
- 用户通过 SSH 端口转发打开 noVNC，自己输账号密码登录。
- 不要向用户索要论坛密码，不要替用户输密码。
- 烧饼账号绑了通行密钥时，提醒用户先在手机解绑，登录后再绑回。
- 登录完成后关闭 x11vnc 和 websockify。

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
