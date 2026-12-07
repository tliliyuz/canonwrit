# 变更记录

按日期追加，只记录行为变更，不记录内部重构细节。

## 2026-12-07

- **统一 Markdown 文件名（2026-12-07，accepted）**：文件名统一为小写和连字符，仅保留根目录 `AGENTS.md` 与 `CLAUDE.md` 的原名；决策编号仍用 `ADR-NNNN`。分发清单、双语初始化模板、默认配置与检查器同步使用新路径；暂存检查覆盖提交路径，终验覆盖仓库可见 Markdown。依据 [ADR-0031](decisions/adr-0031-lowercase-document-names.md)，存量仓先移动原文件再同步，避免丢弃自有正文。平台全量测试 273 项及批量终验通过。

- **防呆基线可继承化：验收登记骨架与首批机械检查落地（2026-12-07，accepted）**：基线文档落地后防呆仍不可继承——新仓只有一份要靠人读的规范，验收场景与机械把关仍由各仓自行补齐，防呆质量继续取决于当次投入。修复方式是把基线接到三件交付物：一是 C 类一次性骨架 `tests/acceptance/robustness.md`，新仓 `init` 生成，登记 R1–R10 十个维度的验收场景、RED 判据、验收测试入口与状态，维度编号、名称与基线批次由平台固定不可改写，存量仓由分发时补建（`sync` 不补建一次性骨架）；二是两项新检查——`robustness_coverage` 校验登记表存在、十维度完整、状态合法、标为「已覆盖」的入口在仓内真实存在、标为「不适用」须写理由，`browser_dialogs` 判定业务源码禁用原生 `alert`/`confirm`/`prompt`（测试、构建与 vendor 目录默认豁免，确需保留时用行内豁免标记），检查器由 12 项增至 14 项，README（中英）、架构文档与架构图同步计数；三是文档侧收尾——`PRODUCT_ROBUSTNESS`（中英）新增 §9，登记十维度到条款的映射、填写与状态语义、两项检查的裁决边界，`FRONTEND_INTERACTION`（中英）§12 补「原生弹窗不存在调用由 `browser_dialogs` 机械裁决、其余场景仍由人工浏览器验收」的分工。决策 [ADR-0030](decisions/adr-0030-product-robustness-baseline.md) 修订：基线条款一次发布完整，「两批」改为验收登记表的维度分组与落实顺序，首批机械检查收敛为上述两项，「集合查询端点声明分页参数」与「写接口声明幂等键」因要从接口描述或调用点推断意图、缺少低误报判据暂不纳入；ADR 检查命中第 7 项（基线、交互基线、入口计数与架构文档同步更新且共同依赖同一取舍），归入 ADR-0030 决策族，按 `DOCUMENT_FORMAT §3.2` 修订原 ADR 并附日期修订记录，不新建编号，负责人此前已裁决方案 B 与「模板 + 少量机械检查」的自动化深度。验收：平台仓全量测试 271 项通过（`python -m unittest discover -s tests -t .`），`canonwrit verify` 批量终验通过，`git diff --check` 无空白错误（仅 CRLF 提示），平台仓自身已按登记表逐维度标注状态与理由。消费层：三个消费仓（DynamicFocusGroup、memhub、eval-platform-for-ai）下次 `sync` 获得更新后的 `PRODUCT_ROBUSTNESS` 与 `FRONTEND_INTERACTION`；因 `sync` 不补建一次性骨架，各仓需手动补入 `tests/acceptance/robustness.md` 并逐维度填写验收场景与 RED 判据，含前端的仓需确认原生弹窗扫描的豁免范围。
- **产品健壮性与防呆基线建立（2026-12-07，accepted）**：防呆此前无跨仓基线，只有 `FRONTEND_INTERACTION` 覆盖前端交互层，且以文档加人工浏览器验收落地——每开一个新项目都要模拟用户逐项操作、事后补洞，经验不可继承。修复方式是新增受管 A 类文档 `docs/guides/product-robustness.md`（含英文译本，随 `sync` 下发），承载全栈防呆不变式：输入与数据校验、API 错误与恢复语义（RFC 9457 / RFC 9110）、权限与访问边界、幂等与防重、事务与数据完整性、配置与环境快速失败、后台任务重试与超时、导入导出校验；判据引用 OWASP ASVS、WCAG 2.2 AA 等成熟标准而不复制正文，校验库选型归各仓。配套：搬运清单与入口权威矩阵登记新行；`FRONTEND_INTERACTION`（中英）与 `backend-review`（中英）补反向指针；后续批次再落 `init` 验收测试模板与少量可机械裁决检查器（ADR-0030 批次二）。决策 [ADR-0030](decisions/adr-0030-product-robustness-baseline.md)；ADR 检查命中第 5 项（核心机制长期方案选型）与第 7 项（跨多份权威规范），负责人裁决采纳方案 B（新建跨层基线文档，`FRONTEND_INTERACTION` 保持纯交互职责并互引）。验收：`canonwrit verify` 与 `git diff --check` 通过，基线中英同变更更新，机械检查误报评估后另行纳入。消费层：三个消费仓（DynamicFocusGroup、memhub、eval-platform-for-ai）下次 `sync` 即获得 `PRODUCT_ROBUSTNESS` 与更新的矩阵行、审查命令块；各仓校验库选型按需在本仓权威文档登记。

## 2026-12-04

- **ADR 变更语义单源：收进受管 DOCUMENT_FORMAT 由各仓引用（2026-12-04，accepted）**：「修订 / 替代 / 澄清」的判定语义原先双源——受管下发的 `DOCUMENT_FORMAT §3.2` 只说「修订写入同一修订记录」，而各仓自有、`sync` 不下发的 `docs/decisions/readme.md` 各自表述，memhub 旧副本甚至写成「accepted 不修改正文、修订=新建 ADR」，导致同一规则在不同仓结论相反、ADR 反复叠加。修复方式是把「命中不等于必须新建 + 修订/替代/澄清三档」的完整定义收进 A 类 `docs/guides/document-format.md §3.2`（含英文译本，随 `sync` 下发），平台、`policy/scaffold/{zh,en}` 与 `scaffold.py` 骨架及各消费仓的 `docs/decisions/readme.md` 删除各自变更类型表述、改为一句指向该节的指针，只保留本仓触发清单、索引与模板。决策 [ADR-0029](decisions/adr-0029-adr-semantics-single-source.md)；ADR 检查命中第 5 项（在两种以上可行方案中为核心机制选长期方案）与第 7 项（同时改多份权威规范并共同依赖一个设计取舍），采纳方案 B（收进已有 A 类指南并引用，避免把 `decisions/readme.md` 变成受管章节宿主而触发 H2 编号约束），新建 ADR-0029。验收：`canonwrit verify` 与 `git diff --check` 通过，`DOCUMENT_FORMAT` 中英同变更更新。消费层：三个消费仓（DynamicFocusGroup、memhub、eval-platform-for-ai）下次 `sync` 即获得更新后的 `DOCUMENT_FORMAT`；各仓需一次性删除 `docs/decisions/readme.md` 自有的「修订/替代/澄清」表述（memhub 为相反口径）改为指向 `DOCUMENT_FORMAT §3.2`，由 owner 提交，块外触发清单与索引不动。

- **文档裁决不再强制固定话术（2026-12-04，规则修订）**：原 `DOCUMENT_GOVERNANCE` §6 要求以指定话术回复（`实现服从规范：<理由>`、`批准规范变更：<方案与理由>`、`修订 ADR-NNNN：<方案与理由>` 等），把「是否构成裁决」绑在形式短语上，负责人用「是，方案 1」这类言简回复选定方案时反而被判无效；产生机制是把语义要求误写成话术模板。修订为：只要点明所选方案或处置方式即构成有效裁决，措辞不限、言简即可（如「是，方案 1」）；只回「是」「可以」「继续」或仅给一个链接而未指明选哪个方案时，在有多个方案的情况下不构成裁决；ADR 场景同样只要求点明创建、修订哪份 ADR 或豁免。`docs/decisions/readme.md` 裁决流程同步取消固定话术要求。ADR 检查 1–8：否（单份规则文档的裁决认定口径澄清，不改变系统边界、契约、核心机制或迁移路径；依据是负责人对该认定口径的澄清）。验收：`canonwrit verify` 与 `git diff --check` 通过，`DOCUMENT_GOVERNANCE` 英文译本同变更更新。消费层：`DOCUMENT_GOVERNANCE` 属 A 类整份下发，三个消费仓（DynamicFocusGroup、memhub、eval-platform-for-ai）下次 `sync` 即获更新；`docs/decisions/readme.md` 属 C 类骨架、`sync` 不触碰，存量仓由 owner 按需移植。

- **退役台账清理补全钩子 exclude 中的旧路径残留（2026-12-04，实现纠偏）**：阶段三把旧契约文档路径登记进 `[[retire]]` 后，`sync` 删除了消费仓的旧文档，但 `end-of-file-fixer` 等钩子的 `exclude` 正则仍保留旧路径分支（正则转义写法 `docs/contracts/governance-toml\.md`），`manifest_complete` 又只按字面路径检查、看不见该残留，阶段三退出条件「消费仓无旧名引用」无法成立。产生机制是退役清理只覆盖文件删除与整条钩子，未处理 `exclude` 内的分支。修复方式：退役通道按引用位置清理——非 `exclude` 字段引用旧路径仍删除整条钩子，`exclude` 正则中与旧路径完全相等的分支（字面或转义写法）就地剪除，其余分支与 owner 自有内容不变，整行只剩旧路径时删除该行，分支写法无法安全判定时保留原文并提示人工处理；`exclude` 引用不再触发整条钩子删除。`manifest_complete` 的残留判定改为复用同一清理函数，按「`sync` 是否仍会改动该引用」判定，与清理语义不再分叉；`adopt` 复用同一清理路径，避免接入时留下同类残留。平台侧 `development.md` §6 与 `architecture.md` 同步补全清理与门禁语义。决策按修订路径同步 [ADR-0026](decisions/adr-0026-canonwrit-rename.md)（阶段三残留清理补全）、[ADR-0007](decisions/adr-0007-transport-manifest.md)（清理语义补全）与 [ADR-0011](decisions/adr-0011-adopt-existing-repos.md)（「只增不减」适用边界），不新建编号；ADR 检查命中第 7 项（跨规范影响：清理语义与残留门禁同时变更），依据是阶段三既有负责人裁决与 ADR-0007 的一次性迁移定位。验收：全量测试 246 项（新增 exclude 分支剪除、残留门禁与 `sync` 幂等用例 11 项）、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致。消费层：三个消费仓（DynamicFocusGroup、memhub、eval-platform-for-ai）下次 `sync` 会自动剪除钩子 `exclude` 中的旧路径分支并删除旧契约文档，无需人工改钩子；各仓仍需自行提交这次清理产生的改动。

- **旧契约文档退役台账与阶段三表述收敛（2026-12-04，实现纠偏）**：阶段三契约文档改名后消费仓残留的旧文档 `docs/contracts/governance-toml.md` 与新文档并存，产生双权威；修复方式是复用 `[[retire]]` 一次性迁移台账而非新增检查器——`policy/manifest.toml` 登记旧路径（承接方 `docs/contracts/canonwrit-toml.md`），`sync` 删除消费仓残留并移除引用钩子，`manifest_complete` 对残留与钩子引用报错；台账登记对象语义由「同源旧脚本」澄清为「同源旧内容」，`retire_superseded` 文档字符串同步。平台文档收敛阶段三后事实：`development.md` 删除「阶段二迁移窗口内旧命令别名仍可用」表述，`architecture.md` 注明旧别名已退役，`DOCUMENT_FORMAT`（含英文译本）删除「兼容旧 `governance:section:*`」——旧标记已退役，不再被识别为受管块。决策按修订路径同步 [ADR-0026](decisions/adr-0026-canonwrit-rename.md)（阶段三范围与验收条件补旧契约文档退役）与 [ADR-0007](decisions/adr-0007-transport-manifest.md)（登记范围澄清），不新建编号；ADR 检查命中第 7 项（台账范围调整并同步多处权威文档），依据是阶段三既有负责人裁决与 ADR-0007 的一次性迁移定位。验收：全量测试 235 项（新增台账登记、sync 退役行为、残留报告三项）、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致。消费层：三个消费仓（DynamicFocusGroup、memhub、eval-platform-for-ai）各需一次 `sync` 与 `verify`，`sync` 将删除各仓残留的 `docs/contracts/governance-toml.md` 并刷新受管内容，各仓自行提交删除；DFG 与 eval 的 `canonwrit.toml` 注释仍指向旧契约路径，删除后由 owner 改为新路径。
- **canonwrit 定名阶段三：旧名退役与契约文档改名（2026-12-04，accepted）**：旧配置名 `governance.toml` 不再被读取，`init` 只在 `canonwrit.toml` 不存在时生成初稿、`sync` 在仅见旧名时报「未初始化」；受管块标记只识别 `canonwrit:`，`manifest_complete`、`entry_budget`、`document_format` 对旧标记按缺失处理；`sync` 在受管宿主或章节文档仍含 `<!-- governance:` 时直接报「旧命名空间」错误，不自动在文件末尾追加重复块，旧审查命令的一次性迁移通道保留显式旧命名空间查找；`pyproject.toml` 删除 `governance` 命令别名，`governance.py` 脚本入口保留。负责人裁决阶段三范围一并包含契约文档改名：`docs/contracts/governance-toml.md` → `canonwrit-toml.md`（zh 原件与 `policy/docs/en` 译本同步），示例配置 `governance.toml.example` → `canonwrit.toml.example`，`policy/manifest.toml`、脚手架契约索引、README、架构文档与各引用点同步；平台仓自身入口与审查命令块外的 `governance sync` 散文改为 `canonwrit sync`。决策按修订路径更新 [ADR-0026](decisions/adr-0026-canonwrit-rename.md) 的阶段表与修订记录，不新建编号；ADR 检查命中第 2 项（改变对外契约文件名与配置读取口径），负责人裁决修订 ADR-0026。验收：全量测试 232 项、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致；`sync` 自刷新基线并报告契约文档新增/移除、两份技术文档与契约索引内容更新。消费层：三个消费仓（DynamicFocusGroup、memhub、eval-platform-for-ai）各需一次 `sync` 与 `verify`；owner 侧把 `governance.toml` 改名为 `canonwrit.toml`、把块外散文 `governance sync` 改为 `canonwrit sync`，局部安装的 pip 入口需重新安装；模块名 `governance_lib`、分发名 `governance-platform`、根脚本 `governance.py` 与 `.governance-syncstate.json` 仍留待独立 ADR 裁决。
- **纯机械格式化不适用原子拆分（2026-12-04，规则修订）**：全仓格式化（`ruff format`、`eslint --fix`、`prettier --write` 等工具自动产出、无人工逻辑改动）不再受 `atomic_layers` 的层纯度与 ≤20 文件判据约束：允许临时清空钩子注册后单次全仓提交，提交后恢复三层钩子并执行全量 `verify`；提交信息用 `style`/`format` 标明纯机械性质，是否纯机械由人判断，不得夹带人工逻辑改动。检查器不改——判据按文件路径判层，无法识别 diff 性质，豁免经既有的清空钩子注册通道执行。入口硬约束、平台 `development.md` 与 `architecture.md` 同步更新，决策按修订路径更新 [ADR-0001](decisions/adr-0001-governance-baseline.md)，不新建编号。ADR 检查命中第 1 项（绕过既有 accepted 决策）与第 8 项（开发门禁的长期例外），负责人裁决：修订 ADR-0001（方案 A）。验收：全量测试 231 项、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致；`sync` 已刷新内容基线，入口 `hard-constraints` 两处内容更新。消费层：入口 `hard-constraints` 块随下次 `sync` 下发；`development.md` 属 C 类骨架、`sync` 只刷新受管章节，各仓自己的提交规范由 owner 对齐，DFG 仓仍保留旧「4–6 段」规则待其收敛。

## 2026-12-03

- **治理内容按语言分发（2026-12-03，accepted）**：搬运清单为每个分发单元增加按语言映射的 `sources`（`zh`/`en`，缺省 `zh`），入口主题与受管章节源迁入 `policy/entry/{zh,en}/`、`policy/sections/{zh,en}/`，C 类骨架模板从 `scaffold.py` 常量搬到 `policy/scaffold/{zh,en}/`，A 类规范英文译本置于 `policy/docs/en/`。消费仓在 `canonwrit.toml` 顶层声明 `language`，`init`/`adopt` 用 `--lang zh|en` 写入，`sync` 只按声明刷新、不接受语言切换；平台 `verify` 校验已声明语言下各单元齐备、平台仓自身双语齐备。英文译本为派生产物，中文原件为唯一权威，顶部标注来源与「歧义以中文原文为准」（`DOCUMENT_GOVERNANCE` §7.3）。平台根 README 增加英文版 `readme.en.md` 并与中文版互链。决策 [ADR-0028](decisions/adr-0028-language-variants.md)。验收：全量测试 231 项、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致。消费层：现有中文仓下一次 `sync` 只按 `language = "zh"` 刷新、无内容差异；新仓可用 `--lang en` 直接产出英文；换语言由 owner 手工迁移、平台不提供自动迁移命令。
- **ADR 标题分隔符与骨架模板对齐格式规范（2026-12-03，文档修订）**：平台仓 6 份早期 ADR（0001–0005、0010）的 H1 由全角冒号改为 ` — `，`governance_lib/scaffold.py` 的 `ADR_0001` 骨架模板同步对齐，使新 `init` 仓的决策记录生成时即符合 `DOCUMENT_FORMAT §1.1`。ADR-0025 的标题冒号是标题内标点、分隔符本已是 ` — `，不在改动范围。`DOCUMENT_FORMAT` 规则未改，不新增检查器。ADR 检查 1–8：否（纯格式统一与模板对齐，无行为与契约变化；负责人裁决：批准方案 A）。验收：全量测试 208 项、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致；`sync` 仅报告一处骨架内容更新并刷新内容基线。消费层：`docs/decisions/` 属 C 类一次性骨架，`sync` 不改写消费仓存量 ADR；存量标题由各仓 owner 按需自行对齐，下次 `sync` 的差异行会提示 `scaffold:docs/decisions/adr-0001-governance-baseline.md` 内容更新。

- **平台仓采用 MIT 许可证（2026-12-03，治理执行）**：仓库根新增 `LICENSE`（MIT，版权行 `canonwrit contributors`）；`pyproject.toml` 以 PEP 639 元数据声明 `license = "MIT"` 与 `license-files = ["LICENSE"]`，构建依赖提升为 `setuptools>=77` 以支持该元数据。许可证只覆盖平台仓自身，不随 `init`/`sync` 下发到消费仓；各消费仓按自身项目决定许可证。ADR 检查 1–8：否（许可证是项目法律声明，不改变系统边界、数据所有权、公共契约、核心机制或迁移路径，也未偏离既有架构原则）。验收：`canonwrit verify`、全量测试、`git diff --check` 与包元数据构建校验通过。消费层：无——平台不分发许可证文件。
- **平台存量 ADR 清理：26 份收敛为 20 份（2026-12-03，治理执行）**：按决策索引新规则（修订/替代/澄清三分、不触发范围）逐份判定存量 ADR。撤回 2 份——ADR-0008（架构文档归 `docs/tech/`，单文档布局规则，记录留 CHANGELOG）、ADR-0023（检查闭环补强，判据纠偏无共同取舍）；归并 4 份——ADR-0018 与 ADR-0020、ADR-0022 的条款折入相关 ADR 修订记录（0011、0006/0014/0017、0006），ADR-0021 折入 ADR-0007 决策族修订记录；ADR-0005 状态修正为 `superseded`（核心决策已被 ADR-0006 替代）并补修订记录。索引、失效链接、代码注释与保留 ADR 的「相关决策」元数据同步清理。按既有决策治理规则执行存量修正，不新建 ADR，ADR 检查 1–8：否（负责人裁决「执行」）。验收：`canonwrit verify`、全量测试与 `git diff --check` 通过。消费层：无——本次只处理平台仓存量；各消费仓 decisions/README 属 C 类骨架，owner 移植四件刹车后按同一标准自行判定。
- **tier 2 平台受管漂移降级为警告（2026-12-03，accepted）**：`contract_pack` 与 `manifest_complete` 报告的受管内容漂移与完备性缺口，在 pre-commit 快速检查（tier 2）中改为 `[警告]` 输出、不阻塞提交；仓库自身违规（配置登记、引用格式、目录索引与链接等）仍在 tier 2 阻塞，全量终验（tier 3）仍对漂移报错并阻断推送。修复的机制是：消费仓滞后平台版本时，漂移检查与暂存变更无关却阻塞每次提交，开发被迫以 `--no-verify` 绕过，而绕过又触发 guard 钩子逐次确认。决策按修订路径更新 [ADR-0001](decisions/adr-0001-governance-baseline.md)，不新建编号，ADR 检查 1–8：命中第 5 项（核心机制长期方案）。验收：全量测试 208 项、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致。消费层：无待做——检查器随平台安装生效，各消费仓下一次提交即用新语义；各仓滞后的存量漂移仍待下一轮 `sync` 收敛，收敛前推送会被 tier 3 阻断。

- **ADR 防膨胀机制修复：四件刹车移植回平台（2026-12-03，规则修订）**：诊断 2026-11-26 初始化只搬入 8 项触发检查表，smb-leads 已验证的四件刹车缺失，平台 7 天新增 26 份 ADR 且以新增编号为主，宽松规则直接产出 ADR-0027 后撤回。修复分三处：`docs/decisions/readme.md` 重写为带刹车的决策治理——创建门禁（命中检查项不等于必须新增编号，归档动作分修订、替代、澄清三类）、触发清单收紧（第 3、7 项豁免注与决策族归并）、不触发范围、未命中须记录 `ADR 检查 1–8：否` 且评审阻断；`governance_lib/scaffold.py` 的 `DECISIONS_INDEX` 骨架同步携带同一规则，新 `init` 仓直接继承；`policy/entry/review-common.md` 增加 ADR 门禁审查原则，经 `sync` 注入三个分层审查命令。`DOCUMENT_GOVERNANCE` §6 有效裁决补 `修订 ADR-NNNN：<方案与理由>`，与修订路径对齐。本轮不新建 ADR：按 SDD §5 属规则文档修订，ADR 检查 1–8：否（负责人裁决：先修机制，各仓存量 ADR 治理下一轮处理）。验收：`canonwrit verify` 批量终验通过、全量测试 205 项通过、`git diff --check` 通过，入口镜像一致。消费层：新 `init` 仓直接继承新骨架；存量仓的 `docs/decisions/readme.md` 属 C 类骨架、`sync` 不触碰，需 owner 按平台版本自行移植；三个审查命令的受管块随下次 `sync` 更新。
- **根 README 写法纳入受管规范（2026-12-03）**：`DOCUMENT_FORMAT` §3.3 把根 README 的结构与表达红线写成可操作规则——结构为项目定位、核心功能、架构图、快速开始、文档入口；表达面向首次访问者，禁用项目自造词与内部进展/排期，通用技术名词与行业名词可用。`DOCUMENT_FORMAT` 是 A 类受管文档，消费仓下次 `sync` 即获更新；不新增文档、骨架或检查器（黑话与进展属语义判断，按平台口径人工兜底）。按 SDD §5 属单批次单会话的文档修订，不改机制与契约，无需 ADR。验收：`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致。消费层：各消费仓下次 `sync` 获取更新后的根 README 模板，并按模板审阅本仓根 README。
- **canonwrit 定名阶段二：配置双读与受管标记迁移（accepted）**：配置读取改为优先 `canonwrit.toml`、回退 `governance.toml`，`init`/`adopt` 只生成新配置名，`sync` 在仓内仅见旧名时输出改名建议且不改写 owner 配置；受管块标记双识别（`canonwrit:` 与 `governance:`），`sync` 就地把旧标记块替换为新标记块，迁移窗口内清单完备性检查不误报；ADR 引用前缀接受 `canonwrit ADR-NNNN`；钩子与文档主命令切换为 `canonwrit`，`python -m governance_lib` 模块入口按 ADR-0026 保持不变。决策 [ADR-0026](decisions/adr-0026-canonwrit-rename.md)。验收：全量测试 205 项、`canonwrit verify` 与 `git diff --check` 通过，入口镜像一致；旧名回退测试确认移除新配置后仍能用 `governance.toml` 启动。消费层：各消费仓完成一次 `sync` 与 `verify`，owner 自行把 `governance.toml` 改名为 `canonwrit.toml`。
- **项目定名 canonwrit 与阶段一改名（2026-12-03，accepted）**：平台品牌名由 governance-platform 改为 canonwrit（canon + writ，正典令），`pyproject.toml` 新增 `canonwrit` 命令入口并与 `governance` 并存；README、入口、架构与文档中心改用新展示名，钩子模板与 ADR-0001 骨架等生成文本同步品牌。`governance_lib` 模块、`governance.toml` 配置名与 `governance:section:*` 受管标记保持不变，配置双读、标记迁移与旧名退役按 [ADR-0026](decisions/adr-0026-canonwrit-rename.md) 分三阶段执行。阶段一验收：全量测试 195 项、`governance verify` 与 `git diff --check` 通过，入口镜像一致。

- **前端交互基线读取与 sync 必读提醒（accepted）**：权威文档矩阵导语由「按变更范围读取对应文档」细化为「逐一行判定读或不读并说明理由」，明确平台通用行与本仓登记行同等权威、不得因措辞跨仓通用而降权；`docs/guides/frontend-interaction.md` 正文增加下发一致性声明——文本跨仓一致不降低其对本仓的约束力，本仓前端变更的交互验收以本文件为判据来源。`governance sync` 在逐仓差异非空时输出必读清单提醒，与 [ADR-0025](decisions/adr-0025-sync-content-baseline.md) 的差异底稿配合，把「sync 后补读」从会话记忆转为机制输出。新增 CLI 提醒测试，全量测试 194 项通过。

- **架构分层模式作为受管规范（2026-12-03，accepted）**：新增 A 类受管文档 `docs/guides/architecture-layering.md`，统一定义源码目录的分包与分层模式选项——按技术层分包、按能力域 + 域内分层、进程或包为域的 monorepo、微服务，并要求 Agent 项目把共用能力收敛为横切件（单一门面或统一注册点），常见示例为统一工具注册中心与统一 memory 层，清单不封顶；给出选型判据、反模式与声明方式，**不设默认模式、不评判优劣、不做机械校验**，消费仓在自身 `docs/tech/architecture.md` 登记所选模式与理由。与 `ARCHITECTURE_BASELINE` 职责正交，后者 §3 增加反向指针；搬运清单登记为 `[[managed_doc]]`，入口权威矩阵与 `guides/README` 各加一行。不新增检查器（仍十二项），`governance.toml` 与契约不变。决策 [ADR-0024](decisions/adr-0024-architecture-layering-guide.md)。验收：全量测试、`governance verify` 与 `git diff --check` 通过，入口镜像一致。
- **sync 内容基线：逐仓差异由机器对比而非会话记忆（2026-12-03，accepted）**：新增 `governance_lib/syncstate.py`，`init`/`sync` 收尾把 A 类文档、guard 钩子、入口主题块、B 类章节与骨架的内容指纹写入仓库根 `.governance-syncstate.json`（随仓提交）；下次 `sync` 读取旧基线、写回新基线并输出「新增/移除/内容更新 <unit>」差异行，`governance sync` 单独成段打印。首次接入只报登记事实；状态文件读写失败静默，不阻断同步。`atomic_layers` 豁免该文件，不计入实现层。入口「本仓专属」的汇报口径改为以差异行为底稿、语义按 ADR 补述。决策 [ADR-0025](decisions/adr-0025-sync-content-baseline.md)。验收：新增 `SyncStateTest` 五项与原子层豁免用例，全量测试 193 项通过。

## 2026-12-02

- **检查闭环补强：遍历语义、权威类型、目录索引、引用域与环境键反向校验（2026-12-02，accepted）**：`Repo.files()` 在 Git 仓按 `git ls-files --cached --others --exclude-standard` 取参与检查的文件集，`.gitignore` 命中的目录（如 `.e2e/`）不再进入检查，非 Git 目录回落全量遍历并保留硬编码跳过集；`doc_matrix` 禁止 `authority_docs` 与 `[[doc_matrix]]` 指向 `docs/plans/`（计划不是长期真源）；`document_format` 检查 `docs/`、`contracts/`、`guides/`、`plans/`、`tech/`、`decisions/` 六个标准目录的 README 存在性，并对现行文档正文的裸 `ADR-NNNN` 引用报错，要求改为相对链接或标注「平台 ADR-NNNN」来源（`decisions_dir`、`docs/plans/`、`history_docs`、代码块与行内代码豁免）；`env_keys` 扫描 `os.environ[...]`、`os.environ.get(...)`、`os.getenv(...)`、`process.env.X` 字面量读取，代码读取但未在 `.env.example` 登记的键报错，测试路径默认豁免，新增 `env_scan_exclude` 配置键。契约、`DOCUMENT_FORMAT`、示例配置与平台自身文档同步补齐。决策 ADR-0023。验收：全量测试 187 项、`governance verify` 与 `git diff --check` 通过，入口镜像一致。
- **受管章节去编号化与宿主编号强制检查（2026-12-02，accepted）**：受管章节标题改为无编号语义标题（`## 验证矩阵`、`## 资源与浏览器验收`），`document_format` 把 `governance:section:*` 标记界定的块视为对宿主 H2 编号序列透明——块内无编号标题合法且不推进期望计数器，块外仍须连续编号；章节宿主文档自动并入编号检查，不再依赖 `numbered_docs` 登记，配置豁免通道失效。平台 `development.md` 的 owner 章节重排为 §1–§7，受管块位于 §2 与 §3 之间；契约、`DOCUMENT_FORMAT` 与示例配置补宿主强制语义。决策 ADR-0022。验收：全量测试、`governance verify` 与 `git diff --check` 通过，入口镜像一致。
- **`sync` 一次性退役消费仓同源存量脚本（2026-12-02，accepted）**：`policy/manifest.toml` 新增 `[[retire]]` 迁移台账（`path` 为消费仓相对路径，`superseded_by` 说明平台承接方），同源关系由负责人在清单登记，不做相似度或哈希自动判定；`sync` 先删除登记路径的文件、移除 `.pre-commit-config.yaml` 中引用它的钩子条目，再刷新受管内容，重复执行幂等，未登记的业务脚本不动；`adopt` 复用同一退役通道，删除 `adopt.py` 的 `SYNONYM_HOOK_MARKERS` 硬编码同义名单。残留文件与钩子引用并入 `manifest_complete` 报错并提示运行 `governance sync`，不新增检查器（仍十二项），本通道定位为一次性迁移而非常驻治理。首批退役六个脚本：`check_adr_governance.py`、`check_agent_entrypoints_sync.py`、`check_commit_message.py`、`check_document_format.py`、`check_document_ownership.py`、`check_env_example_keys.py`；存量仓下一次 `sync` 删除文件与钩子，之后由各仓自行提交删除。决策 ADR-0021。验收：全量测试 168 项、`governance verify` 与 `git diff --check` 通过，入口镜像一致。
- **治理范围校正：环境骨架、业务周期边界与入口矩阵完整性（2026-12-02，accepted）**：`docs/tech/environment.md` 升为 C 类骨架随 `init` 下发，`env_keys` 在骨架无键行且 `.env.example` 不存在时视为无环境变量面跳过，文档已声明键仍报模板缺失；`docs/tech/OPERATION_TIME.md` 移出平台分发（删矩阵行、骨架与 `tech/README` 模板行，`TIME_CONVENTIONS` 的「不负责」指针改为各仓业务文档），业务运行周期属产品语义不在治理范围，消费仓存量文件归 owner，继续使用的须在本仓 `[[doc_matrix]]` 登记；入口矩阵增加计划行指向 `docs/plans/readme.md`（非长期真源），plans 索引补齐两个日期规格；`DOCUMENT_GOVERNANCE` §2 增加前端事实按类分文规则（交互、页面形态、组件、视觉、测试不得混写一文），平台不新增前端骨架；`doc_matrix` 检查扩展为解析 `AGENTS.md` 入口矩阵块并校验每行首个行内代码路径落盘，平台行与本仓登记行共用同一判定。决策 ADR-0020，部分取代 [ADR-0006](decisions/adr-0006-entry-budget-and-standard-docs.md) 决策第 5 条。验收：全量测试 157 项、`governance verify` 与 `git diff --check` 通过，入口镜像一致。
- **前端交互基线落地为受管规范（2026-12-02，accepted）**：新增受管文档 `docs/guides/frontend-interaction.md`，按事实类规定交互底线——操作反馈与结果指向、禁用浏览器原生 `alert` / `confirm` / `prompt`、破坏性操作二次确认或撤销、防重复提交、集合容量边界（未声明时首次渲染不超过 100 行）、超 20 条或远程来源选项可搜索、表单经弹窗/抽屉/独立路由承载不覆盖列表、加载/空/无结果/错误/无权限状态覆盖、长内容与响应式、一致性可达性、导航与文案——并附最小浏览器验收场景（≥ 200 行列表、≥ 50 条选项、双击提交、取消表单、失败请求、长文本、窄屏与原生弹窗扫描）。搬运清单登记为 A 类整份下发，入口权威矩阵增加主题行，`frontend-review` 增加交互基线核对入口；阈值是默认底线，项目可收紧，放宽须在项目前端权威文档记录理由并经负责人裁决。不新增检查器，`governance.toml` 与契约文档不变。决策 [ADR-0019](decisions/adr-0019-frontend-interaction-baseline.md)，ADR 检查命中第 2、5、7 项。验收：全量测试、`governance verify` 与 `git diff --check` 通过，入口镜像一致。
- **`sync` 校正 end-of-file-fixer 受管排除（2026-12-02，accepted）**：`sync` 刷新受管内容后，把当前受管文档与 guard 钩子只增不减地并入 `end-of-file-fixer` 的 exclude：无配置文件或无该钩子时跳过，已完整时不写回，格式无法安全合并时提示人工处理且不改写；adopt 复用同一合并逻辑，修复已有 exclude 不补缺失路径的问题。修复消费仓实测的提交阻断：新增 `worktree.md` 后提交钩子补结尾换行，`contract_pack` 判漂移。决策 ADR-0018。验收：全量测试、`governance verify` 与 `git diff --check` 通过，入口镜像一致。
- **文档权威判定升级为事实级并闭环派生（2026-12-02，accepted）**：`DOCUMENT_GOVERNANCE` §4 门禁从变更级单判定改为事实级判定（先列事实类、逐类定位唯一权威文档、跨类变更同次更新全部承接文档），并新增 §7.2 权威文档派生闭环（触发条件、四件套交付物、不新建留痕），§8 评审检查表增加对应项；`policy/entry/review-common.md` 增加事实级归属评审要求，经 `sync` 进入三个分层审查命令。决策 [ADR-0017](decisions/adr-0017-fact-level-ownership.md)，ADR 检查命中第 5 项「改变核心机制」与第 7 项「跨规范影响」。纯文本规则，不新增检查器。验收：`governance verify` 与 `git diff --check` 通过，入口镜像一致。

## 2026-12-01

- 审查命令分层：`.claude/commands/review.md` 拆分为 `backend-review.md`、`frontend-review.md`、`doc-review.md`，公共审查原则由 `review-common` 主题块单一维护，三层各自承载本层清单。三层都增加反直觉审查：实现符合规范不等于规范正确，规范把反直觉、违背通用约定或损害可用性的行为固化时单独报告规范缺陷并给出替代方案，按 `DOCUMENT_GOVERNANCE` §6 交负责人裁决；前端以通用交互习惯、平台约定、无障碍与视觉审美为判据，项目文档不构成豁免。存量仓首次 `sync` 自动把旧命令迁移为后端命令并保留块外正文；目标已存在、旧块缺失或不完整时保留旧文件并提示人工处理。决策 [ADR-0016](decisions/adr-0016-review-command-split.md)。验收：全量测试 147 项与 `governance verify` 通过，`AGENTS.md` 与 `CLAUDE.md` 逐字节一致。
- 分支与 worktree 闭环升为受管规范：新增 `docs/guides/worktree.md`，统一分支来源、单数 `.claude/worktree/<主题>` 落点、禁用复数 `.claude/worktrees/` 与 `EnterWorktree`、验证后 `--no-ff` 合回并清理。入口硬约束改为携带落点与禁用路径并链接细则；文档矩阵新增平台行，DEVELOPMENT 行移交分支闭环职责。平台仓自身改用 `.claude/worktree/`，`excluded_prefixes` 与 `.gitignore` 排除该目录，示例配置默认排除。决策 [ADR-0015](decisions/adr-0015-worktree-loop-as-managed-rule.md)。验收：全量测试与 `governance verify` 通过，入口镜像一致。存量仓 owner 段落中的重复文本留待各自 `sync` 时收敛。
- 权威文档矩阵支持本仓登记：`governance.toml` 新增 `[[doc_matrix]]`（`topic` / `doc`），`sync` 将其渲染为入口「本仓登记」表，同主题覆盖平台行；无登记时入口与平台矩阵一致。新增 `doc_matrix` 检查：topic 非空且不重复、doc 为仓内相对路径且目标存在、`docs/` 下的文件型 doc 须同时登记 `authority_docs`；配置非法时 `sync` 在写入前拒绝。`contract_pack` 按各仓配置渲染期望块。入口源、契约、`DOCUMENT_GOVERNANCE` §2、示例配置与架构说明同步更新；决策 [ADR-0014](decisions/adr-0014-owner-doc-matrix.md)。验收：全量测试与 `governance verify` 通过，入口镜像一致。DFG 与 eval 的本仓行恢复/迁移留待下一轮。
- 沟通规范补「消息意图与回应方式」：把入口原有的「明确要求变更才动手」细化为提问 / 现象陈述 / 变更指令三类判定，明确陈述现象或缺陷不等于变更要求，必须给出归因与方案并等裁决；拿不准时按现象陈述处理，不得先做后问。入口核心规范同步改写为分类表述并链接 COMMUNICATION §2，验收自检增加动手时机一项。决策 [ADR-0013](decisions/adr-0013-communication-baseline.md) 修订记录追加。验收：`sync` 后入口镜像一致，全量测试与 `governance verify` 通过。

## 2026-11-30

- 精简入口硬性约束：14 条压缩为 8 条，入口 70 → 64 行。删去的细则由权威文档承接——任务范围与依赖纪律进 SDD §2，临时草稿只放 Git 忽略目录进 SDD §5，会话正文与用户内容边界进 SDD §6，未经批准不新增权威文档进 DOCUMENT_GOVERNANCE §7；文档元数据与历史规则因已被 DOCUMENT_FORMAT、DOCUMENT_GOVERNANCE 完整覆盖而直接从入口删除。规则语义不变，未新增权威文档与检查器。验收：`sync` 后入口镜像一致，全量测试与 `governance verify` 通过。
- 新增受管规范 `docs/guides/communication.md`：所有 Agent 输出按接收方需要的抽象层级组织——结论先行、面向决策、证据摘要；通用技术词正常使用，项目缩写与自造词首次出现给全称与解释，函数名/文件名/键名不作叙述主体；附反例与 worker 指令、评审、完成声明口径。入口硬约束加一行，`/review` 受管块补评审输出要求，文档矩阵加行。决策 [ADR-0013](decisions/adr-0013-communication-baseline.md)。验收：`governance verify` 与全量测试通过。
- 新增受管规范 `docs/guides/architecture-baseline.md`：`init` 后先写架构基线（系统边界与非目标、模块与依赖、数据与持久化、接口与接线、质量属性假设、扩展点）再开始实现；「最小实现」定义为贯通真实存储、真实读写、真实接口、真实接线并附端到端证据的纵切，列出静态页面冒充功能、示例数据当业务数据、死接口、临时脚本接线等反例；分阶段交付按 DOCUMENT_GOVERNANCE §5 登记迁移态。入口核心规范与文档矩阵各增一行，SDD 最小实现改为链接引用，`init` 架构骨架模板升级为六节必填；人工兜底，不新增检查器。决策 [ADR-0012](decisions/adr-0012-architecture-baseline.md)。验收：`governance verify` 与全量测试通过。
- 修复平台内容源解析歧义：目标仓自身是平台检出（含 `policy/manifest.toml`，如并行修改 policy 的 worktree）时，`init`/`sync`/`adopt`/`verify` 一律以该检出的 policy 源为准，不再按模块安装位置解析导致用其他检出的受管内容覆盖本仓修改；本地检出的清单为权威，缺失的源文件回退到安装位置（部分拷贝容错）。`manifest_complete` 同步按激活根加载清单。验收测试从 112 项增至 114 项，另以双 worktree 端到端验证：主仓 cwd 下对另一 worktree 执行 sync，worktree 本地 policy 改动正确进入其入口镜像。
- 新增「参照材料与产物边界」规范：受管 `sdd.md` 增 §6，区分开发期参照材料与项目正式产物——参照只校准做法，不得固化为运行时产物、平台功能或正式验收样本；SDD 新增 Agent 视角纪律（执行前先明确角色，需求含糊时先确认参照的是做法还是数据）。入口硬约束同步新增一条，`sync` 后 AGENTS.md/CLAUDE.md 一致。验收：`governance verify` 批量终验通过。

## 2026-11-29

- 新增 `governance adopt --repo <仓>`：面向已有自建治理文档与钩子的存量仓一次性接入。复用 `init` 的全部分发能力后，再做机械迁移——钩子合并（注入 governance 三层钩子、按名单移除同义钩子、`end-of-file-fixer` 与 ruff 类钩子对受管文档与 `.claude/hooks/` 加 exclude）、配置收敛（`[repo] name` 取主仓目录名而非 worktree 目录、探测技术包并写入 `[repo] pack`、按该包重建原子层、探测 `.claude/worktree/`、`out/` 等目录补 `excluded_prefixes`）、入口重建（按标题分块、列表逐条比对平台受管文本做 3-gram containment 去重，旧 H1 丢弃、保留标题降为 H3，其余迁入 `## 本仓专属`）、ADR 重号（治理基线 ADR 与存量编号冲突时改号）。无法机械裁决的语义项（灰区条目、专属块超预算、索引未登记）写入 `.governance-adopt-candidates.txt` 交负责人裁决，`adopt` 不伪造 `verify` 通过。验收测试从 112 项增至 126 项，规格 `docs/plans/spec/2026-11-29-adopt-existing-repos-spec.md`，决策 [ADR-0011](decisions/adr-0011-adopt-existing-repos.md)。
- 修复 adopt 在 worktree 中执行时的两处规格偏差：`excluded_prefixes` 同时探测主仓与工作副本（未跟踪的 `.claude/worktree/`、`out/` 只存在于主仓，DFG 迁移时因此扫到其他 worktree）；候选文件写入后自动追加 `.gitignore` 忽略行，候选消解时删除残留文件。测试增至 128 项。
- 环境变量落盘闭环：`env_keys` 在 `.env.example` 与 `environment.md` 双向一致之外，新增「本机 `.env` 存在时须覆盖 `.env.example` 全部键」的校验，键行必须存在、值可为空；`.env` 不存在时跳过，CI 与新克隆不受影响。新增配置键 `env_local`（默认 `.env`）。新增受管文档 `docs/tech/environment-conventions.md`，承载密钥从「被提供」到「被引用」的落盘与登记流程；入口硬约束只保留「只经 `.env` 注入、不进仓库」并指向该文档。

## 2026-11-28

- 资源约束补齐容器与 VM：`DEVELOPMENT` 受管章节 §4 要求验收前查看本仓占用的容器与 VM，结束后停止本次启动的容器（`docker compose down` 或等价方式）、关闭本次启动的 VM 并清理端口映射、卷与网络；启动前确认归属，不关闭负责人常驻的 daemon/宿主机服务；并发多开会话前取得确认。入口硬约束同步更新。

## 2026-11-27

- 治理完备性与钩子运行时契约（规格 `docs/plans/spec/2026-11-27-governance-completeness-spec.md`）：`hook_wiring` 校验 `.claude/settings.json` 的 guard 钩子 matcher 同时覆盖 Bash 与 PowerShell；`DOCUMENT_GOVERNANCE` §9 要求规则搬家同步机器引用；DEVELOPMENT 新增检查器正反例与解释器契约；pre-commit 模板注明解释器依赖；硬约束补「临时停用钩子只改注册、停用态不入库」。
- ADR-0010：决策记录补「代价与可评估性」——ADR 四栏（选了什么/放弃了什么/为什么/代价），结构性、不可逆或跨批次改动另写「验证方式」（样本、指标、成本口径），其余写不适用并给理由；同步 `decisions/README`、SDD §5 与骨架模板。
- 变更规格统一命名与位置：`docs/plans/spec/日期-名称-spec.md`（取消 `-plan` 后缀）；平台仓 P0–P6 迁入 `docs/plans/spec/`，全仓引用同步更新。
- 计划文件路径调整：`docs/plans/日期-名称-plan.md` → `docs/plans/spec/日期-名称-plan.md`（跨批次计划统一收在 `plans/spec/` 子目录）。
- 补齐 roadmap 自持缺口：`sdd.md` 明确 roadmap 为理想排期（不承诺时间、不作准入门槛）；`init` 为新仓生成 `docs/plans/roadmap.md` 骨架；平台仓自身补同结构 ROADMAP。
- 修正 ADR-0009/SDD 的工具耦合：中档需求的承载改为「仓外任务跟踪（工具由各仓自选）」，不再绑定具体任务系统。
- ADR-0009：确立平台自持原则（平台层治理 = 平台仓自身实践 = init 下发能力，三处一致）与交付物分档（小/中/大三档固定载体；计划文件只写批次/依赖/回滚/进度、不复述规范；roadmap 为理想排期，不作实现准入门槛）。
- `init` 产出分层目录 README：新仓自动获得 `docs/` 及 `contracts/`、`guides/`、`plans/`、`tech/` 的目录索引（职责、文件索引、阅读顺序），对齐 DOCUMENT_FORMAT §3.3；计划目录模板明确「单批次变更不写计划文件」。
- 补齐分层目录 README：`docs/` 及 `contracts/`、`guides/`、`plans/`、`tech/` 增加目录索引（职责、文件索引、阅读顺序），符合 DOCUMENT_FORMAT §3.3；补上入口矩阵引用的 `docs/contracts/readme.md`。
- ADR-0008：架构文档统一归入 `docs/tech/`——平台仓与 `init` 默认产物的架构文档
  从 `docs/architecture.md` 迁到 `docs/tech/architecture.md`，manifest、scaffold、
  入口矩阵与配置引用同步更新。
- ADR-0007：以 `policy/manifest.toml` 作为分发内容的唯一清单（搬运单元一等化）。
  `init`/`sync` 与入口渲染全部从清单推导，代码不再枚举受管内容；分发分四类：
  A 类整份逐字、B 类受管章节、C 类一次性骨架、D 类平台检查器。新增 P0 规格。
- 入口瘦身（ADR-0006 修订）：SDD 全文外移到受管文档 `docs/guides/sdd.md`，入口只
  承载 `intro`、`core`、`hard-constraints`、`doc-matrix` 四个主题块，生成后 63 行
  （原 117 行）；原 `policy/CORE_RULES.md` 拆分为 `policy/entry/` 与
  `policy/sections/` 渲染源后删除。
- B 类受管章节落地：`docs/guides/development.md` 的 `verification` 与 `resources`
  两节由 `sync` 按章节标记维护，块外内容归 owner。
- 新增 `manifest_complete` 检查：清单源存在且非空、宿主主题集合与清单一致、
  未登记块与缺失块都报错、骨架必须有模板；`contract_pack` 收敛为只校验已登记
  内容的逐字漂移。检查总数从十项增至十一项。
- 验收测试从 92 项增至 105 项。
- ADR-0005：入口文件承载完整通用规范——L0 补齐 SDD 全流程、归因、意图判断，
  新增分支与 worktree 闭环、范围与交付、验收环境与资源、代码审查、权威文档矩阵
  五章（§11–§15）；主题块覆盖全部 L0 章节，入口文件承载除 `review` 外的全部块。
- `.claude/commands/review.md` 纳入受管：`review` 块取自 L0 §14，块外归 owner；
  `init` 生成完整审查命令，`contract_pack` 在文件存在时校验块状态。
- 初始化产物修复：`governance.toml` 的 `[repo] name` 回填目录名、`[checks]` 补
  `hook_wiring`、头注释改为初稿语义；`init` 尾行改为安装 git 钩子的可执行下一步；
  第 2、3 层钩子加 `pass_filenames: false`；`guard-git-write` 对 `--no-verify`
  与 `commit -n` 返回 `ask`。
- 验收测试从 76 项增至 92 项。
- ADR-0004：`init` 搭建完整治理骨架（空仓执行后 `verify` 立即通过）；入口受管块
  按主题拆分并从 `policy/CORE_RULES.md` 渲染；钩子入口统一 `python -m governance_lib`；
  `guard-git-write` 钩子收归平台托管。新增 `hook_wiring` 检查与 P4 规格。
- 示例配置 `business_timezone` 改为留空，业务时区由 owner 显式声明。
- 验收测试从 60 项增至 76 项。
- 新增 `time_conventions` 检查：仓库在 `[time] business_timezone` 声明业务时区后
  启用，内置禁止无时区构造、按进程时区解析裸时间字符串与截取 ISO 时钟位的规则；
  支持 `[[time.forbid]]` 追加规则与 `allow_paths` 豁免，未声明时跳过。
- 新增 P2 规格与 ADR-0002，明确「存储/接口 UTC 绝对时刻、展示按业务时区」两条轴。
- 新增 `init` / `sync` 打包流程与 `contract_pack` 检查：`init` 一次写入配置初稿、
  契约文档与入口受管块，`sync` 刷新受管内容；契约文档或受管块与平台版本不一致
  即失败，防止各仓自行改写通用规范。
- 新增 `docs/contracts/governance-toml.md`、P3 规格与 ADR-0003。
- 验收测试从 28 项增至 59 项。

## 2026-11-26

- 初始化治理平台 P1 骨架：配置加载、六项治理检查、三层钩子生成、
  `check` 与 `verify` 两种执行模式、28 项验收测试。
- 原子提交门禁收敛为层纯度：单次至多一个实现层，tests/docs 可同提交。