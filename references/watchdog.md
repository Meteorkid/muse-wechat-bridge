# 看门狗

每 15 分钟 cron 跑 `ilink.py watchdog`：hook 心跳过期 30 分钟才报，首报 + 恢复报，中间静默。有意停用时在 hook 状态目录 touch `ilink-watchdog-off` 静音，恢复时删除。
