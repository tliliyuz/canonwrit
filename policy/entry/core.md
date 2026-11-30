## 1. 核心规范

- 任何业务行为先有可审查的规范，再由测试转成可验收条件，最后才写实现；流程、RED/GREEN 规则与 ADR 检查见 [SDD 指南](docs/guides/SDD.md)。
- 新仓 `init` 后先写架构基线再写实现；「最小实现」是贯通真实存储、真实接口与真实接线的纵切，不得以静态页面、假数据或临时脚本替代；细则见 [ARCHITECTURE_BASELINE](docs/guides/ARCHITECTURE_BASELINE.md)。
- 修改任何 Markdown 前完整阅读 [DOCUMENT_FORMAT](docs/guides/DOCUMENT_FORMAT.md) 与 [DOCUMENT_GOVERNANCE](docs/guides/DOCUMENT_GOVERNANCE.md)，改后按 [DEVELOPMENT](docs/guides/DEVELOPMENT.md) 的验证矩阵执行检查。
- 任何问题先按第一性原理归因并消除产生机制；长期事实当次落盘；接消息先判断意图，诊断只给结论，明确要求变更才动手。