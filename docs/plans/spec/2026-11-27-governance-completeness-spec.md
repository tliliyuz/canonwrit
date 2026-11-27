# 治理完备性与钩子运行时契约

| 适用范围 | 门禁完备性补强（引用同步、检查器正反例、状态单一真源）与钩子运行时契约（matcher 覆盖、解释器依赖、临时停用） |
| 不负责 | 决策记录结构与测量口径（见 ADR-0010）；各仓具体命令与目录 |

## 1. 背景与来源

本轮治理反哺来自跨仓提炼（memhub 知识库）。与本文相关的四条：

- 规则搬家后机器引用未同步：钩子、脚本注释、pre-commit 配置与命令文档仍指向旧位置
  （dfg/update-machine-references）。
- 门禁脚本自身缺正反例验收，静默失效无感知（eval/gate-script-validation）。
- 钩子 matcher 只配 `Bash`，Windows 上用 PowerShell 跑 git 可绕过（dfg/powershell-bypass）。
- 本地钩子用 `language: system` 隐式依赖宿主 Python 与激活的 venv（memhub/mypy-hook）。
- 临时停用钩子被误用「替换脚本 `exit 0`」，且停用态配置有被提交的风险
  （dfg/temporary-hook-disable）。

按第一性原理：门禁只验执行不验完备，且门禁自身也是代码，必须有夹具与覆盖面校验。

## 2. 范围与验收条件

| # | 验收条件 | 载体 |
|---|---|---|
| 1 | 移动或重命名规则文档时，机器引用（guard 钩子、脚本注释、pre-commit、命令文档）必须同步；`manifest_complete` 只覆盖受管块，其余由文档治理兜底 | `DOCUMENT_GOVERNANCE` §9 |
| 2 | 平台新增或修改检查器必须先有正例（clean 不报）与反例（命中报错）夹具，并观察到反例的 RED | `DEVELOPMENT` 检查器开发约定 |
| 3 | `.claude/settings.json` 注册了 guard 钩子时，`hook_wiring` 校验 matcher 同时覆盖 `Bash` 与 `PowerShell`；仅覆盖其一即失败 | `governance_lib/checks/hook_wiring.py` |
| 4 | 下发的 pre-commit 模板注明本地钩子解释器与依赖契约，治理钩子统一 `python -m governance_lib`，不依赖 PATH 顺序 | `governance_lib/hooks.py` |
| 5 | 临时停用 Git 钩子只能改注册、不改脚本本体；停用态配置先恢复再暂存，不得提交 | `policy/entry/hard-constraints.md` |

## 3. 影响与回滚

- 影响：新增一条 hook_wiring 判据（对已接线仓库可能暴露 matcher 缺口）；文档与模板变更经
  `sync` 下发，需在平台仓重新 `sync` 后 `verify`。
- 回滚：撤回本次提交即可；hook_wiring 判据无状态、无迁移。

## 4. 验证

- `PYTHONPATH=. python -X utf8 -m unittest discover -s tests -t .`
- `python -X utf8 governance.py verify`
- 新增测试：`HookWiringTest` 的 matcher 覆盖用例。
