# 技术架构（tech/）

本目录定义平台的**技术架构与时间口径**。分发机制见 [architecture.md](architecture.md) §6，
配置契约见 [`contracts/`](../contracts/README.md)，操作要求见 [`guides/`](../guides/README.md)。

| 文档 | 内容 |
|---|---|
| [architecture.md](architecture.md) | 三层模型、组件职责、三层钩子、契约打包与分发四类 |
| [environment.md](environment.md) | 本仓环境变量：键名、读取方与失败语义 |
| [time-conventions.md](time-conventions.md) | 时间与时区：存储、解析、展示与业务时区口径 |
| [environment-conventions.md](environment-conventions.md) | 环境变量与密钥：键登记、本机落盘与按名引用 |

## 阅读顺序

先读 [architecture](architecture.md) 看分层与组件；涉及环境键与失败语义时读
[ENVIRONMENT](environment.md)，涉及时间的存储、解析与展示时读
[TIME_CONVENTIONS](time-conventions.md)，涉及密钥等敏感值时读
[ENVIRONMENT_CONVENTIONS](environment-conventions.md)。决策由来见 [`../decisions/`](../decisions/README.md)。
