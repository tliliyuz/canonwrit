# 对外契约（contracts/）

本目录定义平台的**对外契约**：消费仓依赖的配置形状、文件归属与分发口径。契约由平台
持有唯一版本，随 `init`/`sync` 下发；消费仓不本地改写。

| 文档 | 内容 | 归属 |
|---|---|---|
| [governance-toml.md](governance-toml.md) | `governance.toml` 键清单、分层合并、初始化与同步流程、漂移门禁 | 平台 |

## 阅读顺序

接入治理平台先读 [governance-toml.md](governance-toml.md) 确认配置键与受管文件归属；
分发机制与四类内容见 [architecture.md](../tech/architecture.md) §6。
