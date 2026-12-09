# 技术架构（tech/）

本目录定义本仓的**技术架构、时间与环境口径**。

| 文档 | 内容 |
|---|---|
| [architecture.md](architecture.md) | 系统分层、组件职责与关键机制 |
| [environment.md](environment.md) | 环境变量：键名、读取方与失败语义 |
| [time-conventions.md](time-conventions.md) | 时间与时区：存储、解析、展示口径 |
| [environment-conventions.md](environment-conventions.md) | 环境变量与密钥：键登记、本机落盘与按名引用 |

## 阅读顺序

先读 [architecture](architecture.md) 看整体；涉及时间的存储、解析与展示时读
[TIME_CONVENTIONS](time-conventions.md)，涉及环境键与失败语义时读
[ENVIRONMENT](environment.md)，涉及密钥等敏感值时读
[ENVIRONMENT_CONVENTIONS](environment-conventions.md)；决策由来见 [`../decisions/`](../decisions/README.md)。
