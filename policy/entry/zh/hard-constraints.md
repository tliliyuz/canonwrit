## 2. 硬性约束

以下约束依赖人工判断兜底，机械检查无法完全覆盖。

- 密钥、token、口令只经 `.env` 注入，禁止进入仓库、文档与提交信息；登记与落盘见 `docs/tech/environment-conventions.md`。
- `main` 只接受负责人授权的合入；集成分支由 `canonwrit.toml` 的 `branches_integration` 声明（默认 `dev`），所有修改（含文档与治理）从集成分支拉独立分支，在单数 `.claude/worktree/<主题>` 的 worktree 中完成，禁用复数 `.claude/worktrees/` 与 `EnterWorktree`；验收后 `--no-ff` 合回并清理，细则见 `docs/guides/worktree.md`。
- Git 本地写操作直接执行，仅远端操作需按当前操作授权；单次提交至多一个实现层，tests 与 docs 收尾可同提交；纯机械格式化（工具自动产出、无人工逻辑改动，是否纯机械由人判断）不适用原子拆分，可临时清空钩子注册后单次全仓提交，提交后恢复钩子并执行全量 `verify`，提交信息用 `style`/`format` 标明纯机械性质。
- 临时停用 Git 钩子只能清空注册，不得改脚本本体或提交停用态；提交信息用中文描述实际改动、不加工具署名，注释与文档用中文、代码标识符用英文。
- 存储与接口使用 UTC ISO 8601 绝对时刻与带时区时间列，业务时区在 `canonwrit.toml` 声明并由展示显式转换；细则见 `docs/tech/time-conventions.md`。
- 输出按接收方需要的抽象层级组织：结论先行，项目缩写与自造词首次出现给全称与解释，标识符不作叙述主体；细则见 `docs/guides/communication.md`。
- 参照材料与会话内容只校准做法：会话正文与用户内容不得硬编码进源码、测试或文档，参照材料不得固化进产物、接口、指标或功能形态；细则见 `docs/guides/sdd.md` §6。
- 浏览器验收与资源占用按 `docs/guides/development.md` 受管章节执行，结束后清理本次启动的标签页、进程、容器与 VM；代码与文档审查用 `/backend-review`、`/frontend-review`、`/doc-review` 按需触发，不是合并前置门禁。