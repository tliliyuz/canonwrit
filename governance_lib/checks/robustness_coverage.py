"""防呆验收场景登记检查：十项维度逐项登记，状态与验收测试入口须自洽。

防呆基线（PRODUCT_ROBUSTNESS §9）要求每个防呆维度至少落一个可执行验收场景，并登记在
固定骨架 `tests/acceptance/robustness.md`。本检查只裁决可机械判定的边界：骨架存在、
十个维度齐备、状态取值合法、必填单元格非占位、标为「已覆盖」时验收测试入口指向仓内
真实存在的文件。产品语义（某场景是否真的覆盖该维度、某维度是否确实不适用）仍由负责人
裁决，本检查不以登记代替判断。

缺失文件只在全量终验（`verify`）报错，暂存区快速检查跳过：骨架由 `init` 一次性写入、
归 owner 所有，存量仓补入前不应阻断无关提交。这与 `document_format` 只在终验检查目录
索引同源。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

from ..context import CheckContext

REGISTRY_PATH = "tests/acceptance/robustness.md"
BEGIN_MARKER = "<!-- canonwrit:robustness begin -->"
END_MARKER = "<!-- canonwrit:robustness end -->"


class Dimension(NamedTuple):
    id: str
    zh: str
    en: str
    batch: int  # 1 或 2，对应基线批次


# 防呆基线的十个维度：编号、中英文名与所属基线批次。骨架模板须与此表逐行一致，
# 由测试用例守护，避免下发模板与检查器口径漂移。
DIMENSIONS: tuple[Dimension, ...] = (
    Dimension("R1", "输入与数据校验", "Input and data validation", 1),
    Dimension("R2", "API 错误与恢复语义", "API error and recovery semantics", 1),
    Dimension("R3", "反馈与状态覆盖", "Feedback and state coverage", 1),
    Dimension("R4", "数据容量与分页", "Data capacity and pagination", 1),
    Dimension("R5", "权限与访问边界", "Permission and access boundaries", 2),
    Dimension("R6", "幂等与防重", "Idempotency and deduplication", 2),
    Dimension("R7", "事务与数据完整性", "Transactions and data integrity", 2),
    Dimension("R8", "配置与环境快速失败", "Configuration and environment fail-fast", 2),
    Dimension("R9", "后台任务重试与超时", "Background tasks, retries, and timeouts", 2),
    Dimension("R10", "导入与导出校验", "Import and export validation", 2),
)


class Vocabulary(NamedTuple):
    columns: tuple[str, ...]
    pending: str
    covered: str
    not_applicable: str
    batches: tuple[str, str]


# 表头、状态取值与批次标签随仓声明语言（ADR-0028）；结构规则不因语言改变。
VOCABULARY: dict[str, Vocabulary] = {
    "zh": Vocabulary(
        columns=("编号", "维度", "基线批次", "验收场景", "RED 判据", "验收测试入口", "状态", "说明"),
        pending="待交付",
        covered="已覆盖",
        not_applicable="不适用",
        batches=("批次一", "批次二"),
    ),
    "en": Vocabulary(
        columns=("ID", "Dimension", "Batch", "Scenario", "RED criterion", "Acceptance test", "Status", "Notes"),
        pending="Pending",
        covered="Covered",
        not_applicable="Not applicable",
        batches=("Batch 1", "Batch 2"),
    ),
}

# 占位值不计为已填：防止用「待填」等空话通过必填校验。
PLACEHOLDERS = frozenset({"", "-", "—", "待填", "待补", "todo", "tbd", "n/a", "无", "none"})

_SEPARATOR_CELL_RE = re.compile(r"^:?-{2,}:?$")
_ENTRY_SPLIT_RE = re.compile(r"[\s,，、;；]+")


def run(ctx: CheckContext, failures: list[str]) -> None:
    path = REGISTRY_PATH
    if not (ctx.repo.root / path).is_file():
        if ctx.staged is None:
            failures.append(
                f"缺少 {path}：防呆验收场景须登记于此文件；"
                "按 PRODUCT_ROBUSTNESS §9 建立，或从 canonwrit init 骨架复制"
            )
        return

    text = ctx.repo.read(path)
    if text is None:
        failures.append(f"{path} 无法读取")
        return

    language = ctx.config.language
    vocab = VOCABULARY.get(language, VOCABULARY["zh"])
    rows = _parse_rows(text, vocab)
    if rows is None:
        failures.append(
            f"{path} 缺少 canonwrit:robustness 标记块，或标记块内八列表头与骨架不一致"
        )
        return
    _check_rows(path, rows, vocab, language, ctx.repo.root, failures)


def _parse_rows(text: str, vocab: Vocabulary) -> list[dict[str, str]] | None:
    lines = text.split("\n")
    begins = [index for index, line in enumerate(lines) if line.strip() == BEGIN_MARKER]
    ends = [index for index, line in enumerate(lines) if line.strip() == END_MARKER]
    if len(begins) != 1 or len(ends) != 1 or ends[0] <= begins[0]:
        return None
    block = lines[begins[0] + 1 : ends[0]]
    table = [line for line in block if line.strip().startswith("|")]
    if len(table) < 2:
        return None
    if tuple(_split_row(table[0])) != vocab.columns:
        return None
    rows: list[dict[str, str]] = []
    for raw in table[1:]:
        cells = _split_row(raw)
        if cells and all(_SEPARATOR_CELL_RE.match(cell) for cell in cells if cell):
            continue
        if not any(cells):
            continue
        cells = (cells + [""] * len(vocab.columns))[: len(vocab.columns)]
        rows.append(dict(zip(vocab.columns, cells)))
    return rows


def _split_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _check_rows(
    path: str,
    rows: list[dict[str, str]],
    vocab: Vocabulary,
    language: str,
    root: Path,
    failures: list[str],
) -> None:
    seen: dict[str, dict[str, str]] = {}
    for row in rows:
        dim_id = row[vocab.columns[0]].strip().upper()
        if not dim_id:
            failures.append(f"{path} 存在编号为空的维度行")
            continue
        if dim_id in seen:
            failures.append(f"{path} 维度编号重复：{dim_id}")
            continue
        seen[dim_id] = row

    canonical = {dim.id for dim in DIMENSIONS}
    for dim in DIMENSIONS:
        if dim.id not in seen:
            failures.append(
                f"{path} 缺少维度 {dim.id}（{getattr(dim, language)}）；"
                "骨架的十项维度不得删除"
            )
    for dim_id in seen:
        if dim_id not in canonical:
            failures.append(f"{path} 出现未登记维度编号 {dim_id}；只允许 R1–R10")

    for dim in DIMENSIONS:
        row = seen.get(dim.id)
        if row is not None:
            _check_row(path, dim, row, vocab, language, root, failures)


def _check_row(
    path: str,
    dim: Dimension,
    row: dict[str, str],
    vocab: Vocabulary,
    language: str,
    root: Path,
    failures: list[str],
) -> None:
    columns = vocab.columns

    def get(index: int) -> str:
        return row[columns[index]].strip()

    label = f"{path} 维度 {dim.id}"

    dimension = get(1)
    if dimension != getattr(dim, language):
        failures.append(
            f"{label} 的维度名应为「{getattr(dim, language)}」，实际「{dimension}」；"
            "十项维度名与编号不得改写"
        )

    expected_batch = vocab.batches[dim.batch - 1]
    if get(2) != expected_batch:
        failures.append(f"{label} 的基线批次应为「{expected_batch}」，实际「{get(2)}」")

    if _is_placeholder(get(3)):
        failures.append(f"{label} 的验收场景为空；须写明该维度如何制造业务 RED")
    if _is_placeholder(get(4)):
        failures.append(f"{label} 的 RED 判据为空；须写明缺失目标行为时的失败表现")

    status = get(6)
    entry = get(5)
    note = get(7)
    if status == vocab.covered:
        _check_entry_exists(label, entry, root, failures)
    elif status == vocab.not_applicable:
        if not _is_placeholder(entry):
            failures.append(
                f"{label} 标为「{vocab.not_applicable}」却填写了验收测试入口；两者矛盾"
            )
        if _is_placeholder(note):
            failures.append(f"{label} 标为「{vocab.not_applicable}」须在说明写明理由")
    elif status != vocab.pending:
        allowed = "、".join((vocab.pending, vocab.covered, vocab.not_applicable))
        failures.append(f"{label} 的状态「{status}」非法；只能是 {allowed}")


def _check_entry_exists(
    label: str, entry: str, root: Path, failures: list[str]
) -> None:
    if _is_placeholder(entry):
        failures.append(
            f"{label} 标为已覆盖但验收测试入口为空；须指向仓内已存在的可执行测试"
        )
        return
    candidates = [
        token
        for token in _ENTRY_SPLIT_RE.split(entry)
        if token and ("/" in token or "\\" in token or "." in token)
    ]
    if not candidates:
        failures.append(f"{label} 的验收测试入口无可识别的测试路径：{entry}")
        return
    missing: list[str] = []
    for token in candidates:
        cleaned = token.strip("`'\"()（）[]")
        cleaned = cleaned.split("::", 1)[0].split("#", 1)[0].split(":", 1)[0]
        normalized = cleaned.replace("\\", "/")
        if not normalized:
            continue
        if (root / normalized).exists():
            return
        missing.append(cleaned)
    failures.append(
        f"{label} 的验收测试入口指向仓内不存在的路径：{'、'.join(missing) or entry}"
    )


def _is_placeholder(text: str) -> bool:
    return text.strip().strip("`'\"（）()[]").strip().lower() in PLACEHOLDERS
