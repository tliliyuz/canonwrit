# ADR-0002 — 时间与时区规范以可配置检查落地

## 元数据

| 状态 | accepted |
| 日期 | 2026-11-27 |
| 决策者 | 负责人 |

## 背景

四个仓的时区口径不一致：memhub 与 eval-platform 以 UTC 为业务时区，
DynamicFocusGroup 与 smb-leads 以 Asia/Shanghai 为业务时区。更具体地，
DynamicFocusGroup 同时存在 ISO UTC 接口、裸 DATETIME 透出与按进程时区解析三种
形态；eval-platform 的 SPA 直接渲染 UTC 字符串；memhub 的展示依赖浏览器本地时区。
同一套「时区规范」没有可执行的载体，每个新页面都可能再造一种口径。

## 决策

采用两条轴的统一契约，并在治理平台封装为 opt-in 的 `time_conventions` 检查：

- 存储与接口：绝对时刻，UTC ISO 8601（`Z`）；时间列使用带时区类型。
- 业务与展示：每个仓在 `governance.toml` 的 `[time] business_timezone` 声明唯一
  业务时区；展示必须经过显式 `timeZone` 的格式化函数。
- 检查内置禁止无时区构造、按进程时区解析裸时间字符串、截取 ISO 时钟位的默认
  规则；仓库可通过 `[[time.forbid]]` 追加规则、通过 `allow_paths` 豁免路径。
- `business_timezone` 未声明时检查跳过，未迁移的仓库不受影响。

## 影响

- 消费仓只需声明业务时区；规则与默认规则由平台统一演进，不再各仓复制脚本。
- DynamicFocusGroup 的两种解析口径、eval-platform 的原始 UTC 展示、memhub 的
  浏览器本地展示，都会在接入后受同一组规则约束。
- 静态检查不做数据流分析；存储类型与接口形状仍由各仓接口测试与代码评审覆盖。

## 备选方案

- 只在 L0 写文本规则：零成本，但无法机械裁决，已否决。
- 各仓各写一套 lint：能覆盖语言细节，但规则会再次漂移，已否决。
- 检查默认开启并要求所有仓立即声明：会阻断未迁移仓库，已否决。
