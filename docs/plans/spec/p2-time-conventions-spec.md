# P2 时间与时区规范封装规格

## 1. 目标

把「存储与接口用 UTC 绝对时刻、展示按业务时区」的约定从分散在各仓的文本规则，
收敛成治理平台内可配置、可机械裁决的检查。消费仓只声明自己的业务时区，不再
各自维护一套时间口径。

相关决策：[ADR-0002](../../decisions/adr-0002-time-conventions.md)。

## 2. 两条轴

| 轴 | 约束 | 覆盖方式 |
|---|---|---|
| 存储与接口 | 绝对时刻，UTC ISO 8601（`Z`）；时间列使用带时区类型 | L0 文本规则与各仓接口测试 |
| 业务与展示 | 每个仓声明唯一 `business_timezone`；展示必须经显式 `timeZone` 的格式化函数 | `time_conventions` 检查 |

把两条轴分开，是因为「业务时区是上海」与「存储用 UTC」并不冲突：memhub 与
eval-platform 的业务时区是 UTC，DynamicFocusGroup 与 smb-leads 的业务时区是
Asia/Shanghai；四仓的存储都应统一为绝对时刻。

## 3. 配置契约

L2 `governance.toml` 声明业务时区；L1 技术包也可以提供默认的追加规则。

```toml
[time]
business_timezone = "Asia/Shanghai"   # IANA 名或 ±HH:MM；不声明则跳过本检查
allow_paths = ["scripts/migrations/"] # 追加到内置豁免路径

[[time.forbid]]
pattern = 'datetime\.now\(\s*\)'
globs = ["*.py"]
message = "禁止无时区构造"
```

- `business_timezone` 未声明时检查跳过（opt-in），未迁移的仓库不受影响。
- `[[time.forbid]]` 追加到内置默认规则，不覆盖默认规则。
- `globs` 省略时作用于全部支持的源文件后缀；`allow_paths` 追加到内置测试豁免。

TOML 键序：`[time]` 内的标量键必须写在任何 `[[time.forbid]]` 之前，否则会被解析
进最后一个规则表。

## 4. 内置规则

| 后缀 | 模式 | 原因 |
|---|---|---|
| `*.py` | `datetime.utcnow(` | 返回 naive 时间，丢失时区 |
| `*.py` | `datetime.now()` | 不带时区，依赖进程本地时区 |
| `*.py` | `datetime.today()` | 依赖进程本地时区 |
| `*.py` | `date.today()` | 日界依赖进程本地时区 |
| TS/JS | `new Date(x.replace(` | 按进程时区解释裸时间字符串 |
| TS/JS | `.slice(11, 19)` | 截取 ISO 串的时钟位，直接展示 UTC |
| TS/JS | `replace('T', ' ')` | 把 ISO 串替换成空格后直接展示 |

默认豁免：`tests/`、`test/`、`conftest.py` 与 `*.test.*` / `*.spec.*`；可用
`allow_paths` 追加其他路径。检查不做语义级数据流分析，裸 DATETIME 是否透出仍由
各仓接口测试与代码评审覆盖。

## 5. 验收条件

1. 未声明 `business_timezone` 时检查跳过，退出 0。
2. `business_timezone` 既非 IANA 名也非 `±HH:MM` 时报错。
3. Python 的四条默认规则各自命中对应写法，合规写法（`datetime.now(UTC)`）放行。
4. TS/JS 的三条默认规则各自命中对应写法，显式 `timeZone` 的格式化放行。
5. 内置豁免路径与 `allow_paths` 中的文件不被扫描。
6. staged 模式只扫描暂存文件；verify 模式扫描全仓。
7. `[[time.forbid]]` 自定义规则生效。

## 6. 非目标

- 不在本阶段迁移任何消费仓；各仓在接入时声明 `[time]`。
- 不引入第三方依赖或运行时时间库；检查只做静态模式裁决。
