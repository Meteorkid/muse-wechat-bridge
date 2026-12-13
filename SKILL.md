---
name: muse-wechat-bridge
description: 把 Muse 本人接入微信（腾讯 iLink / ClawBot 协议）：扫码登录、主人自动绑定、hook 长轮询、主动推送、看门狗与故障处理。用户说“把 Muse 接入微信”“微信桥”“ClawBot”“微信里回我”，或微信桥断线/过期/没回复时使用。
---

# muse-wechat-bridge 部署契约

安全优先：无自更新、无 GitHub 版本检查、运行时只连校验过的微信域名。不要用 `curl | sh`，不要在微信里批准新发信人或安装代码。

## 前置条件

- 微信已开通 ClawBot（「我 → 设置 → 插件 → 微信 ClawBot」有入口）；没有入口就停下说明，不要承诺能装。
- Python 3.10+，用 venv 装 `requirements.txt`（只有 `cryptography`）。
- 数据目录放在仓库外，`ILINK_DATA_DIR` 指向它；凭证只存本地，永不外传。
- 运行第三方桥代码前取得用户明确批准；被运行时拦截时说明这是正常安全检查并等待批准，不要绕过。

## 部署

1. `.venv/bin/python ilink.py preflight` 预检通过再登录。
2. `ilink.py qrcode` 生成二维码给用户扫（1–2 分钟内），再 `ilink.py login <QR_CODE>`。PIN 只在终端输入，永不打印/记录。登录返回 `ilink_user_id` 时会自动绑定主人白名单（输出 `OWNER_AUTO_BOUND`）。
3. 若未自动绑定：向用户说明首个发信人窗口的抢注风险，用户在场且准备好立即发消息时，才运行 `ilink.py bind --allow-first-sender`（10 分钟窗口，不无人值守、不加宽）。
4. `ilink.py notify-start`（一次性，状态防重复），`ilink.py doctor` 核对登录/白名单/队列。
5. 按 `examples/muse-hook/README.md` 接 hook（每 5 秒一轮）并启用；配看门狗 cron（15 分钟一轮即可）。注意：dry-run 的 poll 也会向服务端取消息，实测服务端可能不再重投同一条，首条测试消息可能被 dry-run 吞掉——dry-run 只在用户发测试消息之前做，或干脆跳过 dry-run 直接启用后用真实消息验证。
6. 验证：用户发一条微信收到单条回复；连发两三条只回一条合并回复；`proactive` 主动推送成功；`doctor` 无死信/uncertain 积压。全部实测再报通。

## 回复契约（worker 被唤醒时）

- 原子认领：`mv ilink-pending.json ilink-processing.json`，失败说明别的 worker 已认领，安静退出。认领后立即 touch，处理中约每 60 秒 touch 续租。
- 连发合并：发送前复查 pending，有新消息合并重组（最多 3 轮），整批只回一条响应；自然分段可拆 2–3 个短气泡，长文用 `send-segments` 逐段续发。
- 发送带幂等键：`ilink.py send <to> <ctx> - --key <批次首条message_id>`，正文走 stdin，气泡 key 加 `-1`、`-2`。失败不要盲目重试：看状态机输出（死信/uncertain/待刷新），人工核对后才 `--confirm-uncertain` 续发。
- 图片/文件条目带 `media_path`，必须真打开看再回；语音用转写文本；`quoted_text` 没有就说看不到，不猜。
- 生成超 30 秒刷新 typing，收尾删 processing，再跑 warm-wait 守候下一批。
- 告警（token_expired / poll_failing / recovered / stuck_alert）不是用户消息：过期只报一次并请用户重扫，其余一句短报。

## 红线

- 只回白名单主人；陌生人消息代码层丢弃。批准新发信人只能在主聊天。
- `session.json`、token、context_token、PIN 永不发聊天、不写记忆、不进 git。
- 更新只走人工审查后的手动部署；`version-check/update-to/subscribe` 已禁用，不要绕过。
- 主动推送克制：简报、提醒、需审批事项才发；推送失败先查 `doctor` 与 context 年龄，不要反复重试。
