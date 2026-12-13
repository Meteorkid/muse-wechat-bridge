# 部署检查清单

- [ ] 微信 ClawBot 入口已确认
- [ ] venv 已建，`requirements.txt` 已装，`preflight` 通过
- [ ] 数据目录在仓库外，权限 0700，凭证不进 git
- [ ] 扫码登录成功；`OWNER_AUTO_BOUND` 或受控 bind 兜底已完成
- [ ] `doctor` 显示登录 present、白名单 1 人、队列为空
- [ ] hook 已启用（5 秒一轮），看门狗 cron 已配；dry-run 只在用户发测试消息之前做（dry-run poll 可能吞掉首条消息且服务端不重投，2026-12-13 实测）
- [ ] 实测：单条回复、连发合并、主动推送、媒体收发
- [ ] `dead-letters` / `uncertain` / `deferred` 无积压
- [ ] 卸载方式已知：停 hook/cron → `ilink.py uninstall` 预览 → `--confirm` → 微信内解除绑定
