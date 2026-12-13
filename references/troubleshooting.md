# 故障排查

先跑 `ilink.py doctor`，再按症状查。所有结论以命令输出为准，不猜。

## 主动推送失败（PROACTIVE_CONTEXT_EXPIRED / ret=-2）

`context_token` 过期或不在可推送窗口。实测约 4.5 小时后失效。让主人在微信给机器人发任意一条消息，下一轮轮询刷新 token 后再补发；不用重扫码。`doctor` 的 `context_age_secs` 可提前预警。

## 发送 uncertain / 死信

- `ilink.py uncertain`：传输异常、结果不确定。先在微信确认是否已收到，再用同一 `--key --confirm-uncertain` 续发（复用 client_id 去重）。不要换 key 重发。
- `ilink.py dead-letters`：服务端明确拒绝。先修原因（正文、媒体、权限），再确认续发。
- `ilink.py deferred`：等 context 刷新，见上。

## 收不到消息但 hook 在跑

查心跳文件时间与 `ilink.py health`；发信人不在白名单时 poll 阶段直接丢弃并记入待批名单，批准只能在主聊天。

## 回复了两条

检查 `--key` 是否为批次首条 message_id、多气泡 key 是否加后缀、hook 是否重复启用。pending 原子认领与唤醒去重应保证单 worker 处理；仍重复时保留 `send_audit.jsonl` 时间线排查（审计不含正文）。

## token 过期 / stale

- `TOKEN_STALE`（-14 退避窗内）：可能自愈，不要让用户重扫，等待重试。
- `TOKEN_EXPIRED`：会话真过期，通知用户重扫一次即可，不要反复催。

## 二维码与 PIN

二维码 1–2 分钟过期，`login` 会自动刷新（上限 3 次）。出现 PIN 时把微信里显示的数字输入终端；PIN 不落日志。`verify_code_blocked` 会换新码。

## 推送断了但看门狗正常

看门狗只看轮询心跳，不覆盖发送路径。查 `doctor` 的 last_send、死信/uncertain/deferred 计数与 context 年龄。
