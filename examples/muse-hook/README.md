# Muse hook 接入

`ilink-watch.sh` 每轮做一次 iLink 长轮询（服务端 hold 最多 35 秒）：有新消息先原子落盘 pending 队列再 wake worker；无消息 silent。同一 pending 批次的重复唤醒按 60 秒起、翻倍、上限 900 秒退避抑制。

包装脚本导出三个变量后 exec 本目录的 watch 脚本：

```bash
#!/usr/bin/env bash
set -euo pipefail
export ILINK_DATA_DIR="$HOME/.local/share/muse-wechat-bridge/data"
export ILINK_HOOK_STATE_DIR="$HOME/hooks/state"
export ILINK_CLIENT="$HOME/workspace/projects/muse-wechat-bridge/ilink-client.py"
exec "$HOME/workspace/projects/muse-wechat-bridge/examples/muse-hook/ilink-watch.sh"
```

hook 定义：间隔 5 秒、脚本超时 600 秒，worker 指令见仓库 `SKILL.md` 回复契约。dry-run 只在用户发测试消息之前做：dry-run 的 poll 同样向服务端取消息，实测服务端可能不再重投，首条消息会被吞掉（2026-12-13 实测）；不确定时跳过 dry-run，启用后用真实消息验证。看门狗：每 15 分钟 cron 跑 `ilink.py watchdog`，心跳过期 30 分钟才报，首报 + 恢复报。
