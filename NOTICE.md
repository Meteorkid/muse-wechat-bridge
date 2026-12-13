# NOTICE / 来源与致谢

本项目为 MIT 许可的社区实现。

- **代码底座**：`gfydfhcf/wechat-ilink-muse-bridge`（MIT，Copyright (c) 2026 gfydfhcf），本仓库保留其 `LICENSE` 版权声明。长轮询、连发合并、媒体、幂等发送、主人白名单、hook 队列等核心实现源于该项目，并在此基础上做了安全加固与协议升级。
- **协议参考**：腾讯 `Tencent/openclaw-weixin` 的 iLink 协议文档（微信后端 API 协议，3.0 世代），用于校准二维码登录、请求头、`channel_version`/`bot_agent` 与登录状态机。未复制其代码。
- **生产经验参考**：`samirlindskog538-web/muse-wechat-ilink-skill`（MIT）记录的部署与故障经验，如 `context_token` 约 4.5 小时过期、重复唤醒 worker、看门狗只看轮询心跳等。只借思路与经验结论，文档为本项目重写。
- **无自更新思路参考**：`Afeng-ovo/muse-vx-ilink` 移除自更新与版本检查外联的做法。只借思路，未复制其打包代码。
- 其他社区 iLink 项目（SDK、其他 Agent 桥）仅作思路参考：主人自动绑定、发送死信/uncertain 状态机、doctor 与卸载预览等为本项目自写实现，未复制无许可证、AGPL 或 GPL 项目的代码或长文。

商标与服务归其各自权利人所有。本项目不是 Muse 官方通道，也不是腾讯官方客户端。
