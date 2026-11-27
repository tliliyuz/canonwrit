## 1. 核心规范

- 任何业务行为先有可审查的规范，再由测试转成可验收条件，最后才写实现；流程、RED/GREEN 规则与 ADR 检查见 [SDD 指南](docs/guides/SDD.md)。
- 修改任何 Markdown 前完整阅读 [DOCUMENT_FORMAT](docs/guides/DOCUMENT_FORMAT.md) 与 [DOCUMENT_GOVERNANCE](docs/guides/DOCUMENT_GOVERNANCE.md)，改后按 [DEVELOPMENT](docs/guides/DEVELOPMENT.md) 的验证矩阵执行检查。
- 任何问题先按第一性原理归因并消除产生机制；长期事实当次落盘；接消息先判断意图，诊断只给结论，明确要求变更才动手。