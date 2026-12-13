# muse-wechat-bridge

把 Muse 本人接进微信：基于腾讯官方 iLink / ClawBot 协议，扫码登录、主人白名单、hook 长轮询、主动推送与看门狗。安全优先的社区实现，不是 Muse 官方通道，也不是腾讯官方客户端。

## 定位与边界

- 你在微信 ClawBot 会话里发消息，Muse 收到并回复；Muse 也能在 `context_token` 有效窗口内主动推送提醒。
- 只能看到发给机器人的消息。看不到你的其他微信聊天、通讯录和朋友圈，也不能以你的身份给好友或群发消息。
- 需要微信已开通 ClawBot（微信「我 → 设置 → 插件 → 微信 ClawBot」有入口），且有一台常驻运行环境跑 hook。
- 登录会话有效期不固定，过期需重新扫码。主动推送依赖最近入站消息刷新 `context_token`，实测约 4.5 小时后可能失效；失效时给机器人发任意一条消息即可刷新，无需重扫。

## 与同类项目的区别

- **无自更新、无电话回家**：运行时不访问 GitHub、不检查新版、不在微信里一句话替换自己的代码。`version-check` / `update-to` / `subscribe` 是明确报错的空操作，更新靠人工审查 diff 后手动部署。
- **出站白名单**：服务端返回的媒体 `full_url`、`upload_full_url`、登录 `redirect_host`、会话 `baseurl` 全部校验 HTTPS + 微信域名 + 无内嵌凭证/异常端口；HTTP 重定向不自动跟随。
- **扫码即绑定主人**：优先用登录返回的 `ilink_user_id` 自动建立白名单，废弃默认的“首个发信人抢注”窗口；服务端未返回时才允许显式 `--allow-first-sender` 兜底（见安全说明）。
- **发送状态机**：明确拒绝进死信、传输异常标 `uncertain` 暂停自动重试、`ret/errcode=-2` 记待刷新补发、`-14` stale 与真过期分离。配合幂等键与意图账本，不重复投递。
- **唤醒去重**：pending 队列落盘与 worker 唤醒分离，同一批次重复唤醒按退避抑制，队列不丢、回复不重复。
- **协议 3.0**：`POST get_bot_qrcode` 带 `local_token_list`，`channel_version` 为 `3.0.0/muse-wechat-bridge-<版本>`，带 `bot_agent` 与 `iLink-App-*` 头，完整登录状态机（含 PIN、重定向主机、已绑定）。

## 快速开始（给 Muse 执行）

把仓库交给你的 Muse，并让它先读 `SKILL.md`。人工步骤只有扫码；若服务端未返回 `ilink_user_id`，还需在受控窗口内给机器人发一条绑定消息。

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
export ILINK_DATA_DIR="$HOME/.local/share/muse-wechat-bridge/data"
.venv/bin/python ilink.py preflight
.venv/bin/python ilink.py qrcode      # 用微信扫码
.venv/bin/python ilink.py login <QR_CODE>
.venv/bin/python ilink.py doctor
```

之后按 `examples/muse-hook/README.md` 接入每 5 秒一轮的 Muse hook，并配看门狗。不要用 `curl | sh` 安装，不要把凭证发到聊天或提交到 git。

## 实测状态（2026-12-13，真实账号）

- 协议 3.0 扫码登录一次通过，主人自动绑定，无需首个发信人窗口。
- 主动推送成功，服务端接受耗时约 1.3 秒；入站消息回复实测约 24 秒（主要为 worker 冷启动与生成）。
- 已知坑：hook dry-run 的 poll 同样向服务端取消息，实测服务端可能不再重投，首条测试消息会被吞掉。dry-run 只在用户发测试消息之前做，或跳过 dry-run 直接启用。
- 媒体收发、连发合并、context_token 实际过期时长仍待更多真实使用验证。

## 常用命令

```bash
ilink.py doctor|status          # 本地状态汇总（不联网、不打印凭证）
ilink.py health [--offline]     # 健康检查
ilink.py dead-letters           # 服务端明确拒绝的发送
ilink.py uncertain              # 结果不确定、暂停自动重试的发送
ilink.py deferred               # 等 context_token 刷新的补发
ilink.py send-segments <to> <ctx> - --key <id>   # 长消息分段续发
ilink.py notify-start|notify-stop
ilink.py uninstall              # 预览；--confirm 才删桥自有状态文件
```

## 安全

见 `SECURITY.md`。要点：数据目录 `0700`、凭证文件 `0600`；白名单默认拒绝，批准新发信人只能在 Muse 主聊天；日志不记正文、token 与 CDN 参数；媒体大小/TTL 与引用缓存保留可通过环境变量配置（`ILINK_MEDIA_MAX_MB`、`ILINK_MEDIA_TTL_DAYS`、`ILINK_MEDIA_MAX_TOTAL_MB`、`ILINK_QUOTE_CACHE_TTL_DAYS`、`ILINK_QUOTE_CACHE_CAP`）。

## 路线图

- 长消息分段已支持逐段幂等键与断点续发；更细的逐句进度展示待协议支持。
- 多账号、实名绑定、语音发送不在当前范围（语音条会被通道静默丢弃）。

## 来源与许可

MIT。底座与致谢见 `NOTICE.md`。
