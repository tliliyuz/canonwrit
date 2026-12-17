"""治理门禁验收测试（规格：docs/plans/spec/p1-skeleton-spec.md）。

测试只通过公开接口驱动检查器：`Repo` + `Config` + 各 check 模块与 runner。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from tests.fixtures import build_clean, build_violating

from governance_lib import pack, scaffold, syncstate
from governance_lib.checks import manifest_complete, robustness_coverage
from governance_lib.cli import main as cli_main
from governance_lib.config import Config, DocMatrixRow, load_config
from governance_lib.repo import Repo
from governance_lib.runner import commit_msg, staged_fast, verify


class BaseCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def clean_repo(self) -> Repo:
        return Repo(build_clean(self.root))

    def violating_repo(self) -> Repo:
        return Repo(build_violating(self.root))


class RunnerTest(BaseCase):
    def test_clean_repo_staged_fast_passes(self) -> None:
        exit_code = staged_fast(
            self.clean_repo(), staged=["docs/guides/development.md"], quiet=True
        )
        self.assertEqual(exit_code, 0)

    def test_violating_repo_staged_fast_fails(self) -> None:
        exit_code = staged_fast(
            self.violating_repo(), staged=["docs/guides/development.md"], quiet=True
        )
        self.assertEqual(exit_code, 1)

    def test_clean_repo_verify_passes(self) -> None:
        self.assertEqual(verify(self.clean_repo(), quiet=True), 0)

    def test_violating_repo_verify_fails(self) -> None:
        self.assertEqual(verify(self.violating_repo(), quiet=True), 1)

    def test_authority_doc_missing_metadata_fails(self) -> None:
        repo = self.clean_repo()
        (self.root / "docs/guides/development.md").write_text(
            "# 开发指南\n\n## 1. 入门\n\n内容。\n", encoding="utf-8"
        )
        config = Config(authority_docs=("docs/guides/development.md",))
        exit_code = verify(repo, config=config, quiet=True)
        self.assertEqual(exit_code, 1)

    def test_disabled_check_is_skipped(self) -> None:
        config = Config(authority_docs=("docs/guides/development.md",), disabled_checks=("document_ownership",))
        exit_code = verify(self.clean_repo(), config=config, quiet=True)
        self.assertEqual(exit_code, 0)


class Tier2DriftTest(BaseCase):
    """tier 2 只阻塞与变更相关的仓库自身违规；平台受管漂移降级为警告（ADR-0001 修订）。"""

    def _drifted_doc_repo(self) -> Repo:
        repo = self.clean_repo()
        doc = self.root / "docs/contracts/canonwrit-toml.md"
        doc.write_text(
            doc.read_text(encoding="utf-8") + "\n本地漂移。\n", encoding="utf-8"
        )
        return repo

    def test_staged_fast_warns_on_managed_doc_drift(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = staged_fast(self._drifted_doc_repo(), staged=["src/service.py"])
        output = stderr.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("[警告][contract_pack]", output)
        self.assertIn("canonwrit sync", output)
        self.assertIn("暂存区快速检查通过", stdout.getvalue())

    def test_staged_fast_warns_on_missing_managed_section(self) -> None:
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        text = doc.read_text(encoding="utf-8")
        stripped = re.sub(
            r"<!-- canonwrit:section:verification begin -->.*?"
            r"<!-- canonwrit:section:verification end -->\n?",
            "",
            text,
            flags=re.DOTALL,
        )
        self.assertNotEqual(stripped, text)
        doc.write_text(stripped, encoding="utf-8")
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = staged_fast(repo, staged=["src/service.py"])
        output = stderr.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("[警告][manifest_complete]", output)
        self.assertIn("缺少受管章节", output)

    def test_verify_still_blocks_managed_doc_drift(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = verify(self._drifted_doc_repo())
        output = stderr.getvalue()
        self.assertEqual(exit_code, 1)
        self.assertIn("[contract_pack]", output)
        self.assertNotIn("[警告][contract_pack]", output)


class EntrypointsTest(BaseCase):
    def test_divergent_entrypoints_fail(self) -> None:
        repo = self.violating_repo()
        failures = repo_check(repo, "entrypoints")
        self.assertTrue(any("逐字节一致" in message for message in failures))

    def test_clean_entrypoints_pass(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "entrypoints"), [])


EOF_HOOK = """
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: end-of-file-fixer
"""


def _append_eof_hook(path: Path, exclude: str | None = None) -> None:
    block = EOF_HOOK
    if exclude is not None:
        block += f"        exclude: {exclude}\n"
    path.write_text(path.read_text(encoding="utf-8") + block, encoding="utf-8")


def _exclude_pattern(text: str) -> re.Pattern[str]:
    value = next(
        line.split("exclude:", 1)[1].strip()
        for line in text.splitlines()
        if line.strip().startswith("exclude:")
    )
    return re.compile(value)


class ContractPackTest(BaseCase):
    """初始化与同步（规格：docs/plans/spec/p3-init-packaging-spec.md）。"""

    def test_init_packages_empty_repo(self) -> None:
        pack.init_repo(self.root)
        self.assertTrue((self.root / "canonwrit.toml").is_file())
        self.assertFalse((self.root / "governance.toml").exists())
        doc = self.root / pack.CONTRACT_DOC
        self.assertEqual(doc.read_text(encoding="utf-8"), pack.contract_doc_text())
        for name in pack.ENTRYPOINTS:
            text = (self.root / name).read_text(encoding="utf-8")
            for topic in pack.ENTRY_TOPICS:
                self.assertIn(f"<!-- canonwrit:{topic} begin -->", text)
                self.assertIn(f"<!-- canonwrit:{topic} end -->", text)
        self.assertEqual(
            (self.root / "AGENTS.md").read_bytes(),
            (self.root / "CLAUDE.md").read_bytes(),
        )

    def test_init_then_verify_passes(self) -> None:
        build_clean(self.root)
        pack.init_repo(self.root)
        self.assertEqual(verify(Repo(self.root), quiet=True), 0)

    def test_init_is_idempotent(self) -> None:
        pack.init_repo(self.root)
        before = {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in self.root.rglob("*")
            if path.is_file()
        }
        second = pack.init_repo(self.root)
        self.assertEqual(
            [a for a in second if "未改动" not in a],
            [],
            second,
        )
        after = {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in self.root.rglob("*")
            if path.is_file()
        }
        self.assertEqual(before, after)

    def test_init_preserves_existing_entrypoints(self) -> None:
        original = "# 自定义入口\n\n本仓自己的前言。\n"
        (self.root / "AGENTS.md").write_text(original, encoding="utf-8")
        (self.root / "CLAUDE.md").write_text(original, encoding="utf-8")
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith(original))
        self.assertIn("<!-- canonwrit:intro begin -->", text)
        self.assertEqual(
            (self.root / "AGENTS.md").read_bytes(),
            (self.root / "CLAUDE.md").read_bytes(),
        )

    def test_sync_repairs_drift(self) -> None:
        pack.init_repo(self.root)
        for name in pack.ENTRYPOINTS:
            path = self.root / name
            path.write_text(
                path.read_text(encoding="utf-8").replace("第一性原理", "本仓自定义规范"),
                encoding="utf-8",
            )
        (self.root / pack.CONTRACT_DOC).write_text("被改", encoding="utf-8")
        self.assertTrue(pack.sync_repo(self.root))
        self.assertEqual(
            (self.root / pack.CONTRACT_DOC).read_text(encoding="utf-8"),
            pack.contract_doc_text(),
        )
        for name in pack.ENTRYPOINTS:
            text = (self.root / name).read_text(encoding="utf-8")
            self.assertIn("<!-- canonwrit:core begin -->", text)
            self.assertNotIn("本仓自定义规范", text)

    def test_sync_requires_init(self) -> None:
        with self.assertRaises(RuntimeError):
            pack.sync_repo(self.root)

    def test_sync_rejects_dangling_block(self) -> None:
        pack.init_repo(self.root)
        target = self.root / "AGENTS.md"
        broken = target.read_text(encoding="utf-8").replace("canonwrit:intro end", "")
        target.write_text(broken, encoding="utf-8")
        with self.assertRaises(ValueError):
            pack.sync_repo(self.root)
        self.assertEqual(target.read_text(encoding="utf-8"), broken)

    def test_sync_leaves_config_and_surrounding_content(self) -> None:
        pack.init_repo(self.root)
        config = self.root / "canonwrit.toml"
        config.write_text(
            config.read_text(encoding="utf-8") + "\n# owner 注释\n", encoding="utf-8"
        )
        stored = config.read_text(encoding="utf-8")
        for name in pack.ENTRYPOINTS:
            path = self.root / name
            path.write_text(
                path.read_text(encoding="utf-8").replace("治理契约：", "本地契约："),
                encoding="utf-8",
            )
        pack.sync_repo(self.root)
        self.assertEqual(config.read_text(encoding="utf-8"), stored)
        for name in pack.ENTRYPOINTS:
            text = (self.root / name).read_text(encoding="utf-8")
            self.assertIn("canonwrit:core begin", text)
            self.assertNotIn("本地契约：", text)

    def test_sync_adds_eof_managed_exclude(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".pre-commit-config.yaml"
        _append_eof_hook(path)
        actions = pack.sync_repo(self.root)
        pattern = _exclude_pattern(path.read_text(encoding="utf-8"))
        for entry in pack.managed_exclude_entries():
            self.assertIsNotNone(pattern.search(entry), entry)
        self.assertIn("end-of-file-fixer 受管排除", "\n".join(actions))

    def test_sync_merges_existing_eof_exclude_and_is_idempotent(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".pre-commit-config.yaml"
        _append_eof_hook(
            path, exclude=r"^(docs/contracts/canonwrit-toml\.md|vendor/(.*)\.txt)$"
        )
        pack.sync_repo(self.root)
        text = path.read_text(encoding="utf-8")
        pattern = _exclude_pattern(text)
        for entry in pack.managed_exclude_entries():
            self.assertIsNotNone(pattern.search(entry), entry)
        # owner 自定义的分组分支原样保留。
        self.assertIsNotNone(pattern.search("vendor/notes.txt"))
        # 已完整时再次 sync 不产生动作，也不改动文件。
        self.assertEqual(pack.sync_repo(self.root), [])
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_sync_skips_eof_correction_without_eof_hook(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".pre-commit-config.yaml"
        stored = path.read_text(encoding="utf-8")
        actions = pack.sync_repo(self.root)
        self.assertEqual(path.read_text(encoding="utf-8"), stored)
        self.assertNotIn("end-of-file-fixer", "\n".join(actions))

    def test_sync_tolerates_missing_pre_commit_config(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".pre-commit-config.yaml"
        path.unlink()
        pack.sync_repo(self.root)
        self.assertFalse(path.exists())

    def test_sync_reports_unparsable_eof_exclude(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".pre-commit-config.yaml"
        _append_eof_hook(path, exclude="^docs/")
        stored = path.read_text(encoding="utf-8")
        actions = pack.sync_repo(self.root)
        self.assertEqual(path.read_text(encoding="utf-8"), stored)
        self.assertTrue(any("未校正" in action for action in actions))


class SyncStateTest(BaseCase):
    """sync 状态基线：逐仓差异由机器对比，不靠会话记忆（ADR-0025）。"""

    def test_first_sync_reports_no_baseline_and_writes_state(self) -> None:
        pack.init_repo(self.root)
        (self.root / ".governance-syncstate.json").unlink()
        actions = pack.sync_repo(self.root)
        self.assertTrue(
            any("首次接入" in action for action in actions), actions
        )
        self.assertTrue((self.root / ".governance-syncstate.json").is_file())

    def test_idempotent_sync_reports_no_diff(self) -> None:
        pack.init_repo(self.root)
        actions = pack.sync_repo(self.root)
        self.assertFalse(
            any(action.startswith("相对上次 sync：") for action in actions),
            actions,
        )

    def test_platform_change_appears_as_diff(self) -> None:
        pack.init_repo(self.root)
        # 模拟平台在上次 sync 后修改了某受管文档：直接把基线里该单元的指纹改成旧值。
        path = self.root / ".governance-syncstate.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        key = f"doc:{pack.CONTRACT_DOC}"
        data["fingerprints"][key] = "stale-fingerprint"
        path.write_text(json.dumps(data), encoding="utf-8")
        actions = pack.sync_repo(self.root)
        self.assertTrue(
            any(f"内容更新 {key}" in action for action in actions), actions
        )
        # 写回新基线后再 sync 不再报差异。
        self.assertFalse(
            any(a.startswith("相对上次 sync：") for a in pack.sync_repo(self.root))
        )

    def test_corrupt_baseline_falls_back_to_first_time(self) -> None:
        pack.init_repo(self.root)
        (self.root / ".governance-syncstate.json").write_text("{bad", encoding="utf-8")
        actions = pack.sync_repo(self.root)
        self.assertTrue(any("首次接入" in action for action in actions))
        # 损坏的基线被重写为合法 JSON。
        syncstate.read_baseline(self.root)

    def test_state_file_is_ignored_by_document_checks(self) -> None:
        build_clean(self.root)
        pack.init_repo(self.root)
        self.assertEqual(verify(Repo(self.root), quiet=True), 0)


class ContractPackCheckTest(BaseCase):
    def packaged_repo(self) -> Repo:
        pack.init_repo(self.root)
        return Repo(self.root)

    def test_packaged_repo_passes(self) -> None:
        self.assertEqual(repo_check(self.packaged_repo(), "contract_pack"), [])

    def test_missing_doc_fails(self) -> None:
        repo = self.packaged_repo()
        (self.root / pack.CONTRACT_DOC).unlink()
        failures = repo_check(repo, "contract_pack")
        self.assertTrue(any("缺失" in message for message in failures))

    def test_modified_doc_fails(self) -> None:
        repo = self.packaged_repo()
        (self.root / pack.CONTRACT_DOC).write_text("被改", encoding="utf-8")
        failures = repo_check(repo, "contract_pack")
        self.assertTrue(any("不一致" in message for message in failures))

    def test_missing_block_fails(self) -> None:
        repo = self.packaged_repo()
        for name in pack.ENTRYPOINTS:
            (self.root / name).write_text("# 入口\n", encoding="utf-8")
        # 完备性归 manifest_complete：缺失登记块在这里报错
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(any("缺少登记主题块" in message for message in failures))
        # contract_pack 只校验已安装内容的漂移，缺失块不重复报告
        self.assertEqual(repo_check(repo, "contract_pack"), [])

    def test_stale_block_fails(self) -> None:
        repo = self.packaged_repo()
        for name in pack.ENTRYPOINTS:
            path = self.root / name
            path.write_text(
                path.read_text(encoding="utf-8").replace("第一性原理", "本地规范"),
                encoding="utf-8",
            )
        failures = repo_check(repo, "contract_pack")
        self.assertTrue(any("不一致" in message for message in failures))

    def test_dangling_block_fails(self) -> None:
        repo = self.packaged_repo()
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("canonwrit:intro end", ""),
            encoding="utf-8",
        )
        failures = repo_check(repo, "contract_pack")
        self.assertTrue(any("结束标记" in message for message in failures))


class DocMatrixTest(BaseCase):
    """本仓权威文档矩阵登记（ADR-0014）。"""

    UI_DOC = "docs/specs/ui.md"
    UI_TOPIC = "前端页面形态与交互"

    def write_ui_doc(self) -> None:
        path = self.root / self.UI_DOC
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "# UI — 页面与交互\n\n"
            "| 适用范围 | 页面形态与交互 |\n"
            "| 不负责 | 组件与视觉 token |\n",
            encoding="utf-8",
        )

    def register_row(self, topic: str = UI_TOPIC, doc: str = UI_DOC) -> None:
        self.write_ui_doc()
        path = self.root / "canonwrit.toml"
        text = path.read_text(encoding="utf-8")
        text = re.sub(
            r"(?m)^authority_docs = .*$",
            f'authority_docs = ["{doc}"]',
            text,
        )
        text += (
            "\n[[doc_matrix]]\n"
            f'topic = "{topic}"\n'
            f'doc = "{doc}"\n'
        )
        path.write_text(text, encoding="utf-8")

    def test_render_without_rows_has_no_owner_section(self) -> None:
        text = pack.render_block("doc-matrix", Config())
        self.assertNotIn("### 本仓登记", text)
        self.assertNotIn(pack.DOC_MATRIX_OWNER_MARKER, text)
        self.assertIn("| 主题 | 唯一权威来源 |", text)

    def test_render_appends_owner_rows(self) -> None:
        config = Config(
            authority_docs=(self.UI_DOC,),
            doc_matrix=(DocMatrixRow(self.UI_TOPIC, self.UI_DOC),),
        )
        text = pack.render_block("doc-matrix", config)
        self.assertIn("### 本仓登记", text)
        self.assertIn(f"| {self.UI_TOPIC} | `{self.UI_DOC}` |", text)

    def test_owner_row_overrides_platform_topic(self) -> None:
        topic = "时间与时区：存储、解析、展示与业务时区"
        config = Config(doc_matrix=(DocMatrixRow(topic, "docs/tech/time.md"),))
        text = pack.render_block("doc-matrix", config)
        self.assertEqual(text.count(f"| {topic} |"), 1)
        self.assertNotIn("`docs/tech/time-conventions.md`", text)
        self.assertIn(f"| {topic} | `docs/tech/time.md` |", text)

    def test_sync_renders_rows_into_both_entries(self) -> None:
        build_clean(self.root)
        pack.init_repo(self.root)
        self.register_row()
        pack.sync_repo(self.root)
        for name in pack.ENTRYPOINTS:
            text = (self.root / name).read_text(encoding="utf-8")
            self.assertIn("### 本仓登记", text)
            self.assertIn(f"| {self.UI_TOPIC} | `{self.UI_DOC}` |", text)
        self.assertEqual(
            (self.root / "AGENTS.md").read_bytes(),
            (self.root / "CLAUDE.md").read_bytes(),
        )
        self.assertEqual(verify(Repo(self.root), quiet=True), 0)

    def test_config_change_without_sync_fails_contract_pack(self) -> None:
        build_clean(self.root)
        pack.init_repo(self.root)
        self.register_row()
        pack.sync_repo(self.root)
        config_path = self.root / "canonwrit.toml"
        config_path.write_text(
            config_path.read_text(encoding="utf-8")
            + '\n[[doc_matrix]]\ntopic = "开发流程"\ndoc = "docs/guides/development.md"\n',
            encoding="utf-8",
        )
        failures = repo_check(
            Repo(self.root), "contract_pack", config=load_config(self.root)
        )
        self.assertTrue(any("doc-matrix" in message for message in failures))

    def test_sync_rejects_invalid_config_before_writing(self) -> None:
        pack.init_repo(self.root)
        config_path = self.root / "canonwrit.toml"
        config_path.write_text(
            config_path.read_text(encoding="utf-8")
            + '\n[[doc_matrix]]\ntopic = "重复"\ndoc = "docs/a.md"\n'
            + '\n[[doc_matrix]]\ntopic = "重复"\ndoc = "docs/b.md"\n',
            encoding="utf-8",
        )
        before = (self.root / "AGENTS.md").read_bytes()
        with self.assertRaises(RuntimeError):
            pack.sync_repo(self.root)
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), before)

    def test_missing_target_fails(self) -> None:
        config = Config(doc_matrix=(DocMatrixRow("主题", "docs/missing.md"),))
        failures = repo_check(Repo(self.root), "doc_matrix", config=config)
        self.assertTrue(any("不存在" in message for message in failures))

    def test_file_not_registered_as_authority_fails(self) -> None:
        self.write_ui_doc()
        config = Config(doc_matrix=(DocMatrixRow(self.UI_TOPIC, self.UI_DOC),))
        failures = repo_check(Repo(self.root), "doc_matrix", config=config)
        self.assertTrue(any("authority_docs" in message for message in failures))

    def test_duplicate_topic_fails(self) -> None:
        self.write_ui_doc()
        config = Config(
            authority_docs=(self.UI_DOC,),
            doc_matrix=(
                DocMatrixRow(self.UI_TOPIC, self.UI_DOC),
                DocMatrixRow(self.UI_TOPIC, self.UI_DOC),
            ),
        )
        failures = repo_check(Repo(self.root), "doc_matrix", config=config)
        self.assertTrue(any("topic 重复" in message for message in failures))

    def test_registered_row_passes(self) -> None:
        self.write_ui_doc()
        config = Config(
            authority_docs=(self.UI_DOC,),
            doc_matrix=(DocMatrixRow(self.UI_TOPIC, self.UI_DOC),),
        )
        self.assertEqual(repo_check(Repo(self.root), "doc_matrix", config=config), [])

    def test_rendered_matrix_missing_target_fails(self) -> None:
        """入口渲染矩阵的每一行都必须落到实际文件或目录。"""
        repo = self.clean_repo()
        (self.root / "docs" / "plans" / "README.md").unlink()
        failures = repo_check(repo, "doc_matrix")
        self.assertTrue(
            any(
                "入口文档矩阵" in message and "docs/plans/README.md" in message
                for message in failures
            ),
            failures,
        )

    def test_authority_docs_plans_entry_fails(self) -> None:
        """计划不是长期真源，不得登记为权威文档。"""
        config = Config(authority_docs=("docs/plans/README.md",))
        failures = repo_check(self.clean_repo(), "doc_matrix", config=config)
        self.assertTrue(any("docs/plans/" in message for message in failures), failures)

    def test_doc_matrix_row_plans_entry_fails(self) -> None:
        config = Config(
            authority_docs=("docs/plans/README.md",),
            doc_matrix=(DocMatrixRow("实施计划", "docs/plans/README.md"),),
        )
        failures = repo_check(self.clean_repo(), "doc_matrix", config=config)
        self.assertTrue(
            any("第 1 行" in message and "docs/plans/" in message for message in failures),
            failures,
        )


class CliPackagingTest(BaseCase):
    def test_init_command_packages(self) -> None:
        approvals: list[str] = []
        for path in sorted(pack.pending_authority_docs(self.root, "zh")):
            approvals.extend(["--approve-doc", path])
        self.assertEqual(
            cli_main(["--repo", str(self.root), "init", *approvals]), 0
        )
        self.assertTrue((self.root / "canonwrit.toml").is_file())
        self.assertTrue((self.root / pack.CONTRACT_DOC).is_file())

    def test_sync_command_requires_init(self) -> None:
        self.assertEqual(cli_main(["--repo", str(self.root), "sync"]), 1)

    def test_sync_command_after_init(self) -> None:
        pack.init_repo(self.root)
        self.assertEqual(cli_main(["--repo", str(self.root), "sync"]), 0)

    def test_sync_command_prints_read_reminder_on_diff(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".governance-syncstate.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["fingerprints"][f"doc:{pack.CONTRACT_DOC}"] = "stale"
        path.write_text(json.dumps(data), encoding="utf-8")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(cli_main(["--repo", str(self.root), "sync"]), 0)
        emitted = output.getvalue()
        self.assertIn("必读清单", emitted)
        self.assertIn("同等权威", emitted)

    def test_hooks_emits_module_entry(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(cli_main(["hooks"]), 0)
        emitted = output.getvalue()
        self.assertIn("python -m governance_lib commit-msg", emitted)
        self.assertNotIn("governance.py", emitted)


class AdrTest(BaseCase):
    def test_missing_index_entry_fails(self) -> None:
        repo = self.violating_repo()
        failures = repo_check(repo, "adr")
        self.assertTrue(any("未出现在" in message for message in failures))

    def test_clean_adr_passes(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "adr"), [])

    def test_decisions_index_fixed_path_passes(self) -> None:
        """ADR 校验仍从固定决策索引 README.md 读取。"""
        repo = self.clean_repo()
        self.assertEqual(repo_check(repo, "adr"), [])

    def test_custom_case_filename_adr_is_validated(self) -> None:
        """ADR 文件名和扩展名大小写变化后仍校验状态与索引。"""
        repo = self.clean_repo()
        decisions = repo.root / "docs" / "decisions"
        adr = decisions / "adr-0001-governance-baseline.md"
        custom = decisions / "GovernancePolicy.MD"
        adr.rename(custom)
        index = decisions / "README.md"
        index.write_text(
            index.read_text(encoding="utf-8").replace(
                "adr-0001-governance-baseline.md", "GovernancePolicy.MD"
            ),
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "adr"), [])

        custom.write_text(
            custom.read_text(encoding="utf-8").replace("accepted", "pending"),
            encoding="utf-8",
        )
        failures = repo_check(repo, "adr")
        self.assertTrue(any("pending 不合法" in message for message in failures), failures)

    def test_duplicate_adr_h1_number_detected_with_custom_filenames(self) -> None:
        repo = self.clean_repo()
        decisions = repo.root / "docs" / "decisions"
        duplicate = decisions / "AnotherDecision.MD"
        duplicate.write_text("# ADR-0001 — 重复\n\n| 状态 | accepted |\n", encoding="utf-8")
        index = decisions / "README.md"
        index.write_text(
            index.read_text(encoding="utf-8")
            + "\n| [ADR-0001](AnotherDecision.MD) | 重复 | accepted |\n",
            encoding="utf-8",
        )
        failures = repo_check(repo, "adr")
        self.assertTrue(any("ADR 编号 0001" in message and "重复使用" in message for message in failures))

    def test_invalid_status_fails(self) -> None:
        repo = self.clean_repo()
        adr = repo.root / "docs" / "decisions" / "adr-0001-governance-baseline.md"
        adr.write_text(
            "# ADR-0001：治理基线\n\n## 元数据\n\n| 状态 | pending |\n", encoding="utf-8"
        )
        failures = repo_check(repo, "adr")
        self.assertTrue(any("不合法" in message for message in failures))

    def test_duplicate_number_fails(self) -> None:
        repo = self.clean_repo()
        decisions = repo.root / "docs" / "decisions"
        (decisions / "adr-0001-second.md").write_text(
            "# ADR-0001：重复\n\n| 状态 | accepted |\n", encoding="utf-8"
        )
        failures = repo_check(repo, "adr")
        self.assertTrue(any("重复使用" in message for message in failures))


class DocumentFormatTest(BaseCase):
    def test_consumer_names_pass_without_a_filename_gate(self) -> None:
        repo = self.clean_repo()
        names = ("docs/PRD.md", "docs/SKILL.md", "docs/Release_notes.MD", "docs/产品说明.md")
        for path in names:
            doc = repo.root / path
            doc.parent.mkdir(exist_ok=True)
            doc.write_text("# 说明\n", encoding="utf-8")
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_uppercase_readme_passes(self) -> None:
        """根 README 与目录索引使用大写，不受小写命名规则约束。"""
        repo = self.clean_repo()
        for path in ("README.md", "README.en.md", "notes/README.md"):
            doc = repo.root / path
            doc.parent.mkdir(exist_ok=True)
            doc.write_text("# 说明\n", encoding="utf-8")
        failures = repo_check(
            repo, "document_format", config=Config(excluded_prefixes=("notes/",))
        )
        self.assertEqual(failures, [])

    def test_directory_readme_fixed_path_passes(self) -> None:
        repo = self.clean_repo()
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_lowercase_readme_does_not_satisfy_fixed_index_path(self) -> None:
        """目录索引要求的固定 README.md 路径仍按原样检查。"""
        repo = self.clean_repo()
        index = self.root / "docs" / "tech" / "README.md"
        index.rename(index.with_name("readme.md"))
        failures = repo_check(repo, "document_format")
        self.assertTrue(
            any("docs/tech/" in message and "缺少 README.md" in message for message in failures),
            failures,
        )

    def test_staged_check_only_checks_staged_names(self) -> None:
        repo = self.clean_repo()
        failures = repo_check(
            repo, "document_format", staged=["notes/Bad.Md", "CLAUDE.md", "notes/good.en.md"],
            config=Config(excluded_prefixes=("notes/",)),
        )
        self.assertEqual(failures, [])

    def test_uppercase_extension_still_gets_structure_checks(self) -> None:
        repo = self.clean_repo()
        doc = repo.root / "docs" / "Custom.MD"
        doc.write_text("# 一\n\n# 二\n", encoding="utf-8")
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("Custom.MD" in message and "H1" in message for message in failures))

    def test_custom_named_adr_still_gets_heading_checks(self) -> None:
        repo = self.clean_repo()
        adr = repo.root / "docs" / "decisions" / "Decision.MD"
        adr.write_text("# ADR-0002 — 决策\n\n## 1. 背景\n\n## 1. 决策\n", encoding="utf-8")
        failures = repo_check(repo, "document_format")
        self.assertTrue(
            any("Decision.MD" in message and "手工数字编号" in message for message in failures),
            failures,
        )

    def test_control_character_fails(self) -> None:
        repo = self.violating_repo()
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("控制字符" in message for message in failures))

    def test_clean_document_passes(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "document_format"), [])

    def test_two_h1_fails(self) -> None:
        repo = self.clean_repo()
        doc = repo.root / "docs" / "guides" / "development.md"
        doc.write_text("# 一\n\n# 二\n", encoding="utf-8")
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("H1" in message for message in failures))

    def test_broken_link_fails(self) -> None:
        repo = self.clean_repo()
        doc = repo.root / "docs" / "guides" / "development.md"
        doc.write_text("# 开发指南\n\n见 [不存在](missing.md)。\n", encoding="utf-8")
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("不存在的相对路径" in message for message in failures))

    def test_managed_section_headings_are_unnumbered(self) -> None:
        """受管章节标题不带数字编号，块对编号序列透明。"""
        repo = self.clean_repo()
        text = (self.root / "docs/guides/development.md").read_text(encoding="utf-8")
        self.assertIn("<!-- canonwrit:section:verification begin -->\n## 验证矩阵", text)
        self.assertIn("<!-- canonwrit:section:resources begin -->\n## 资源与浏览器验收", text)
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_host_numbering_gap_fails_even_when_not_in_numbered_docs(self) -> None:
        """宿主文档自动并入编号检查，与 numbered_docs 配置无关。"""
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8").replace("## 2. 验证", "## 3. 验证"),
            encoding="utf-8",
        )
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("期望编号 2" in message for message in failures), failures)

    def test_unnumbered_h2_outside_section_block_fails(self) -> None:
        """块外无编号 H2 仍报错；透明豁免只覆盖受管块内。"""
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8") + "\n## 附录\n\n内容。\n", encoding="utf-8"
        )
        failures = repo_check(repo, "document_format")
        self.assertTrue(
            any("必须使用连续整数编号" in message for message in failures), failures
        )

    def test_readme_section_host_keeps_semantic_headings(self) -> None:
        """目录索引作为受管章节宿主时保持语义标题，不自动纳入编号检查。"""
        repo = self.clean_repo()
        text = (self.root / "docs/decisions/README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- canonwrit:section:decision-families begin -->", text)
        self.assertIn("## 当前索引", text)
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_readme_section_host_numbered_when_registered(self) -> None:
        """显式登记到 numbered_docs 后，README 宿主仍按连续整数编号检查。"""
        repo = self.clean_repo()
        failures = repo_check(
            repo,
            "document_format",
            config=Config(numbered_docs=("docs/decisions/README.md",)),
        )
        self.assertTrue(
            any(
                "docs/decisions/README.md" in message and "连续整数编号" in message
                for message in failures
            ),
            failures,
        )

    def test_missing_directory_readme_fails(self) -> None:
        repo = self.clean_repo()
        (self.root / "docs" / "tech" / "README.md").unlink()
        failures = repo_check(repo, "document_format")
        self.assertTrue(
            any("docs/tech/" in message and "README.md" in message for message in failures),
            failures,
        )

    def test_bare_adr_reference_fails(self) -> None:
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8") + "\n参见 ADR-0001 的结论。\n", encoding="utf-8"
        )
        failures = repo_check(repo, "document_format")
        self.assertTrue(
            any("ADR-0001" in message and "链接" in message for message in failures),
            failures,
        )

    def test_linked_adr_reference_passes(self) -> None:
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8")
            + "\n参见 [ADR-0001](../decisions/adr-0001-governance-baseline.md) 的结论。\n",
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_platform_marked_adr_reference_passes(self) -> None:
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8") + "\n参照 平台 ADR-0007 的做法。\n",
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_bare_adr_in_inline_code_passes(self) -> None:
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8") + "\n标题字段写作 `ADR-0009`。\n",
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "document_format"), [])


class DocumentOwnershipTest(BaseCase):
    def test_secret_value_fails(self) -> None:
        repo = self.clean_repo()
        doc = repo.root / "docs" / "guides" / "development.md"
        doc.write_text(
            "# 开发指南\n\n## 1. 入门\n\npassword: hunter2secret\n", encoding="utf-8"
        )
        failures = repo_check(
            repo, "document_ownership", staged=["docs/guides/development.md"]
        )
        self.assertTrue(any("密钥" in message for message in failures))

    def test_missing_metadata_fails(self) -> None:
        repo = self.clean_repo()
        (self.root / "docs/guides/development.md").write_text(
            "# 开发指南\n\n## 1. 入门\n\n内容。\n", encoding="utf-8"
        )
        config = Config(authority_docs=("docs/guides/development.md",))
        failures = repo_check(repo, "document_ownership", staged=None, config=config)
        self.assertTrue(any("适用范围" in message for message in failures))

    def test_clean_document_passes(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "document_ownership"), [])


class EnvKeysTest(BaseCase):
    def test_mismatch_fails(self) -> None:
        repo = self.violating_repo()
        failures = repo_check(repo, "env_keys")
        self.assertTrue(any("EXTRA_KEY" in message for message in failures))

    def test_clean_env_passes(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "env_keys"), [])

    def test_both_absent_passes(self) -> None:
        repo = self.clean_repo()
        (repo.root / ".env.example").unlink()
        (repo.root / "docs" / "tech" / "environment.md").unlink()
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_one_side_absent_fails(self) -> None:
        repo = self.clean_repo()
        (repo.root / ".env.example").unlink()
        failures = repo_check(repo, "env_keys")
        self.assertTrue(any("不存在" in message for message in failures))

    def test_empty_skeleton_without_template_passes(self) -> None:
        """环境骨架已建但未登记键，且无 `.env.example` 时视为无环境变量面。"""
        repo = self.clean_repo()
        (repo.root / ".env.example").unlink()
        (repo.root / "docs" / "tech" / "environment.md").write_text(
            "# 环境变量\n\n"
            "| 适用范围 | 本仓环境变量的键名与读取方 |\n"
            "| 不负责 | 密钥值本身 |\n\n"
            "## 2. 键清单\n\n"
            "| 键 | 读取方 | 必需 | 失败语义 |\n"
            "|---|---|---|---|\n"
            "| （暂无） | | | |\n",
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_local_env_covering_declared_keys_passes(self) -> None:
        repo = self.clean_repo()
        (repo.root / ".env").write_text("MEMHUB_KB_DB_URL=\n", encoding="utf-8")
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_local_env_absent_skips_local_side(self) -> None:
        """本机 .env 不存在（新克隆或 CI）时只做入库文件比对。"""
        self.assertEqual(repo_check(self.clean_repo(), "env_keys"), [])

    def test_local_env_missing_declared_key_fails(self) -> None:
        repo = self.clean_repo()
        (repo.root / ".env").write_text("OTHER_KEY=value\n", encoding="utf-8")
        failures = repo_check(repo, "env_keys")
        self.assertTrue(
            any("MEMHUB_KB_DB_URL" in message and ".env" in message for message in failures),
            failures,
        )

    def test_local_env_extra_keys_pass(self) -> None:
        repo = self.clean_repo()
        (repo.root / ".env").write_text(
            "MEMHUB_KB_DB_URL=\nLOCAL_ONLY=dev\n", encoding="utf-8"
        )
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_env_local_config_override(self) -> None:
        repo = self.clean_repo()
        (repo.root / ".env.local").write_text("OTHER=\n", encoding="utf-8")
        failures = repo_check(
            repo, "env_keys", config=Config(env_local=".env.local")
        )
        self.assertTrue(
            any("MEMHUB_KB_DB_URL" in message for message in failures), failures
        )

    def test_source_read_unregistered_key_fails(self) -> None:
        repo = self.clean_repo()
        (self.root / "src" / "worker.py").write_text(
            "import os\n\nDB = os.environ.get('NEW_DB_URL')\n", encoding="utf-8"
        )
        failures = repo_check(repo, "env_keys")
        self.assertTrue(any("NEW_DB_URL" in message for message in failures), failures)

    def test_source_read_registered_key_passes(self) -> None:
        repo = self.clean_repo()
        (self.root / "src" / "worker.py").write_text(
            "import os\n\nDB = os.environ.get('MEMHUB_KB_DB_URL')\n", encoding="utf-8"
        )
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_source_read_index_and_getenv_fail(self) -> None:
        repo = self.clean_repo()
        (self.root / "src" / "worker.py").write_text(
            "import os\nA = os.environ['A_KEY']\nB = os.getenv('B_KEY')\n",
            encoding="utf-8",
        )
        failures = repo_check(repo, "env_keys")
        self.assertTrue(any("A_KEY" in message for message in failures), failures)
        self.assertTrue(any("B_KEY" in message for message in failures), failures)

    def test_source_read_process_env_fails(self) -> None:
        repo = self.clean_repo()
        (self.root / "web" / "src" / "cfg.ts").write_text(
            "export const v = process.env.WEB_KEY\n", encoding="utf-8"
        )
        failures = repo_check(repo, "env_keys")
        self.assertTrue(any("WEB_KEY" in message for message in failures), failures)

    def test_tests_dir_env_read_exempt(self) -> None:
        repo = self.clean_repo()
        (self.root / "tests").mkdir(exist_ok=True)
        (self.root / "tests" / "test_x.py").write_text(
            "import os\nK = os.getenv('TEST_ONLY')\n", encoding="utf-8"
        )
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_env_scan_exclude_prefix(self) -> None:
        repo = self.clean_repo()
        (self.root / "scripts").mkdir(exist_ok=True)
        (self.root / "scripts" / "gen.py").write_text(
            "import os\nK = os.getenv('GEN_KEY')\n", encoding="utf-8"
        )
        failures = repo_check(
            repo, "env_keys", config=Config(env_scan_exclude=("scripts/",))
        )
        self.assertEqual(failures, [])

    def test_repo_config_loads_env_scan_exclude(self) -> None:
        (self.root / "canonwrit.toml").write_text(
            'env_scan_exclude = ["scripts/", "tools/"]\n\n'
            '[repo]\nname = "sample"\npack = "python-service"\n',
            encoding="utf-8",
        )
        config = load_config(self.root)
        self.assertEqual(config.env_scan_exclude, ("scripts/", "tools/"))


class EnvDeadKeyTest(BaseCase):
    """死键层：登记的键必须有源码读取方；豁免口径与源码读取层一致。"""

    def _declare(self, repo: Repo, extra: list[str]) -> None:
        rows = "\n".join(f"| `{k}` | test | 是 | 启动失败 |" for k in extra)
        env_doc = repo.root / "docs" / "tech" / "environment.md"
        text = env_doc.read_text(encoding="utf-8")
        env_doc.write_text(text + rows + "\n", encoding="utf-8")
        example = repo.root / ".env.example"
        example.write_text(
            example.read_text(encoding="utf-8") + "\n".join(f"{k}=\n" for k in extra),
            encoding="utf-8",
        )

    def test_key_without_reader_fails(self) -> None:
        repo = self.clean_repo()
        self._declare(repo, ["DEAD_KEY"])
        failures = repo_check(repo, "env_keys")
        self.assertTrue(any("DEAD_KEY" in m and "读取方" in m for m in failures), failures)

    def test_key_read_dynamically_by_concatenation_passes(self) -> None:
        """按前缀拼接读取的键允许在源码出现前缀字面量而非全键名。"""
        repo = self.clean_repo()
        self._declare(repo, ["MEMHUB_JUDGE_1_TIMEOUT"])
        (repo.root / "src" / "service.py").write_text(
            "import os\nPREFIX = 'MEMHUB_JUDGE_'\n"
            "timeout = os.environ.get(f'{PREFIX}1_TIMEOUT')\n",
            encoding="utf-8",
        )
        failures = repo_check(repo, "env_keys")
        self.assertEqual(failures, [])

    def test_scan_exclude_reader_still_counts(self) -> None:
        """豁免目录（如运维脚本）中的读取方仍视为读取方，不算死键。"""
        repo = self.clean_repo()
        self._declare(repo, ["SCRIPT_ONLY"])
        scripts = repo.root / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        (scripts / "entry.py").write_text(
            "import os\nprint(os.environ['SCRIPT_ONLY'])\n", encoding="utf-8"
        )
        failures = repo_check(repo, "env_keys", config=Config(env_scan_exclude=("scripts/",)))
        self.assertEqual(failures, [])


class EnvDocDuplicationTest(BaseCase):
    """单权威层：其他文档不得枚举已声明键；豁免历史、计划、ADR 与环境文档。"""

    def _declare_three(self, repo: Repo) -> None:
        extra = ["EXTRA_ONE", "EXTRA_TWO"]
        rows = "\n".join(f"| `{k}` | test | 是 | 启动失败 |" for k in extra)
        env_doc = repo.root / "docs" / "tech" / "environment.md"
        text = env_doc.read_text(encoding="utf-8")
        env_doc.write_text(text + rows + "\n", encoding="utf-8")
        (repo.root / ".env.example").write_text(
            "MEMHUB_KB_DB_URL=\nEXTRA_ONE=\nEXTRA_TWO=\n", encoding="utf-8"
        )
        (repo.root / "src" / "service.py").write_text(
            "import os\n"
            "A = os.environ['MEMHUB_KB_DB_URL']\n"
            "B = os.environ['EXTRA_ONE']\n"
            "C = os.environ['EXTRA_TWO']\n",
            encoding="utf-8",
        )

    def test_other_doc_enumerating_declared_keys_fails(self) -> None:
        repo = self.clean_repo()
        self._declare_three(repo)
        (repo.root / "docs" / "tech" / "architecture.md").write_text(
            "# 架构说明\n\n"
            "| 适用范围 | 本仓的系统拓扑与关键机制 |\n"
            "| 不负责 | 通用治理规范 |\n\n"
            "## 1. 配置\n\n"
            "| 键 |\n|---|\n"
            "| `MEMHUB_KB_DB_URL` |\n"
            "| `EXTRA_ONE` |\n"
            "| `EXTRA_TWO` |\n",
            encoding="utf-8",
        )
        failures = repo_check(repo, "env_keys")
        self.assertTrue(
            any("architecture.md" in m and "枚举" in m for m in failures), failures
        )

    def test_two_keys_mentioned_passes(self) -> None:
        """交叉引用允许保留摘要：低于阈值（三个）不报。"""
        repo = self.clean_repo()
        self._declare_three(repo)
        (repo.root / "docs" / "tech" / "architecture.md").write_text(
            "# 架构说明\n\n"
            "| 适用范围 | 本仓的系统拓扑与关键机制 |\n"
            "| 不负责 | 通用治理规范 |\n\n"
            "## 1. 配置\n\n"
            "数据库连接经 `MEMHUB_KB_DB_URL` 注入，附加项经 `EXTRA_ONE` 注入。\n",
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_history_plans_and_env_doc_exempt(self) -> None:
        repo = self.clean_repo()
        self._declare_three(repo)
        for rel in (
            "docs/changelog.md",
            "docs/plans/README.md",
            "docs/decisions/adr-0001-governance-baseline.md",
            "docs/tech/environment.md",
            "docs/tech/environment-conventions.md",
        ):
            path = repo.root / rel
            path.write_text(
                path.read_text(encoding="utf-8")
                + "\n\n| 键 |\n|---|\n"
                + "| `EXTRA_ONE` |\n| `EXTRA_TWO` |\n| `MEMHUB_KB_DB_URL` |\n",
                encoding="utf-8",
            )
        self.assertEqual(repo_check(repo, "env_keys"), [])


class NewAuthorityDocTest(BaseCase):
    """新增权威文档须登记 authority_docs；记录型文档豁免。"""

    NEW_DOC = (
        "# 数据模型\n\n"
        "| 适用范围 | 本仓持久化表与索引 |\n"
        "| 不负责 | 业务规则 |\n\n"
        "## 1. 表\n\n内容。\n"
    )

    def _git_repo(self) -> Repo:
        import subprocess

        repo = self.clean_repo()
        subprocess.run(["git", "init", "-q"], cwd=repo.root, check=True)
        subprocess.run(
            ["git", "add", "-A"], cwd=repo.root, check=True
        )
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
            cwd=repo.root,
            check=True,
        )
        return repo

    def test_new_doc_with_boundary_metadata_unregistered_fails(self) -> None:
        repo = self._git_repo()
        (repo.root / "docs" / "tech" / "data-model.md").write_text(
            self.NEW_DOC, encoding="utf-8"
        )
        failures = repo_check(repo, "new_authority_doc")
        self.assertTrue(
            any("data-model.md" in m and "authority_docs" in m for m in failures),
            failures,
        )

    def test_staged_new_doc_fails(self) -> None:
        """真实 pre-commit：新文件已 `git add` 进索引，仍须按新增判定。"""
        repo = self._git_repo()
        (repo.root / "docs" / "tech" / "data-model.md").write_text(
            self.NEW_DOC, encoding="utf-8"
        )
        subprocess.run(["git", "add", "docs/tech/data-model.md"], cwd=repo.root, check=True)
        failures = repo_check(
            repo, "new_authority_doc", staged=["docs/tech/data-model.md"]
        )
        self.assertTrue(failures, failures)

    def test_staged_modification_of_existing_doc_not_flagged(self) -> None:
        """已跟踪文档的修改不是「新增」，不触发登记要求。"""
        repo = self._git_repo()
        path = repo.root / "docs" / "tech" / "architecture.md"
        path.write_text(
            path.read_text(encoding="utf-8")
            + "\n| 适用范围 | 补充 |\n| 不负责 | 其他 |\n",
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "docs/tech/architecture.md"], cwd=repo.root, check=True)
        self.assertEqual(
            repo_check(repo, "new_authority_doc", staged=["docs/tech/architecture.md"]),
            [],
        )

    def test_repo_without_head_is_skipped(self) -> None:
        """无提交基线无法区分新增与存量，跳过而非把全部文件当新增。"""
        repo = self.clean_repo()
        subprocess.run(["git", "init", "-q"], cwd=repo.root, check=True)
        self.assertEqual(repo_check(repo, "new_authority_doc"), [])

    def test_registered_new_doc_passes(self) -> None:
        repo = self._git_repo()
        (repo.root / "docs" / "tech" / "data-model.md").write_text(
            self.NEW_DOC, encoding="utf-8"
        )
        config = Config(authority_docs=("docs/tech/data-model.md",))
        self.assertEqual(repo_check(repo, "new_authority_doc", config=config), [])

    def test_existing_tracked_doc_not_flagged(self) -> None:
        repo = self._git_repo()
        self.assertEqual(repo_check(repo, "new_authority_doc"), [])

    def test_record_docs_exempt(self) -> None:
        repo = self._git_repo()
        for rel, body in (
            ("docs/plans/spec/new-spec.md", "# 规格\n\n| 适用范围 | 跨批次计划 |\n| 不负责 | 长期真源 |\n"),
            ("docs/decisions/adr-0033-example.md", "# ADR-0033\n\n| 适用范围 | 单项决策 |\n| 不负责 | 其他决策 |\n"),
        ):
            path = repo.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        self.assertEqual(repo_check(repo, "new_authority_doc"), [])


class AtomicLayersTest(BaseCase):
    def test_single_layer_passes(self) -> None:
        failures = repo_check(
            self.clean_repo(), "atomic_layers", staged=["docs/guides/development.md"]
        )
        self.assertEqual(failures, [])

    def test_two_implementation_layers_fail(self) -> None:
        failures = repo_check(
            self.clean_repo(),
            "atomic_layers",
            staged=["app/services/a.py", "app/routers/b.py"],
        )
        self.assertTrue(any("实现层" in message for message in failures))

    def test_implementation_with_closing_passes(self) -> None:
        """层纯度规则：实现层可与 tests/docs 收尾层同提交。"""
        failures = repo_check(
            self.clean_repo(),
            "atomic_layers",
            staged=["app/services/a.py", "tests/test_a.py"],
        )
        self.assertEqual(failures, [])

    def test_sync_state_file_is_not_a_layer(self) -> None:
        """sync 生成的状态文件随任一提交产生，不计入实现层（ADR-0025）。"""
        failures = repo_check(
            self.clean_repo(),
            "atomic_layers",
            staged=["app/services/a.py", ".governance-syncstate.json"],
        )
        self.assertEqual(failures, [])


class TimeConventionsTest(BaseCase):
    def enabled(self, **overrides) -> Config:
        return Config(business_timezone="Asia/Shanghai", **overrides)

    def write(self, relative: str, content: str) -> Repo:
        repo = self.clean_repo()
        path = repo.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return repo

    def test_unset_timezone_skips(self) -> None:
        repo = self.write(
            "src/bad.py", "from datetime import datetime\nnow = datetime.utcnow()\n"
        )
        self.assertEqual(repo_check(repo, "time_conventions"), [])

    def test_invalid_timezone_fails(self) -> None:
        failures = repo_check(
            self.clean_repo(),
            "time_conventions",
            config=Config(business_timezone="Shanghai"),
        )
        self.assertTrue(any("非法" in message for message in failures))

    def test_naive_now_fails(self) -> None:
        repo = self.write(
            "src/bad.py", "from datetime import datetime\nnow = datetime.now()\n"
        )
        failures = repo_check(repo, "time_conventions", config=self.enabled())
        self.assertTrue(any("datetime.now()" in message for message in failures))

    def test_utcnow_fails(self) -> None:
        repo = self.write(
            "src/bad.py", "from datetime import datetime\nnow = datetime.utcnow()\n"
        )
        failures = repo_check(repo, "time_conventions", config=self.enabled())
        self.assertTrue(any("utcnow" in message for message in failures))

    def test_date_today_fails(self) -> None:
        repo = self.write(
            "src/bad.py", "from datetime import date\ntoday = date.today()\n"
        )
        failures = repo_check(repo, "time_conventions", config=self.enabled())
        self.assertTrue(any("date.today()" in message for message in failures))

    def test_clean_source_passes(self) -> None:
        self.assertEqual(
            repo_check(self.clean_repo(), "time_conventions", config=self.enabled()),
            [],
        )

    def test_process_timezone_parse_fails(self) -> None:
        repo = self.write(
            "web/src/bad.ts", "const parsed = new Date(value.replace(' ', 'T'))\n"
        )
        failures = repo_check(repo, "time_conventions", config=self.enabled())
        self.assertTrue(any("裸时间字符串" in message for message in failures))

    def test_iso_clock_slice_fails(self) -> None:
        repo = self.write(
            "web/src/bad.ts", "export const clock = (iso: string) => iso.slice(11, 19)\n"
        )
        failures = repo_check(repo, "time_conventions", config=self.enabled())
        self.assertTrue(any("时钟位" in message for message in failures))

    def test_raw_iso_display_fails(self) -> None:
        repo = self.write(
            "web/src/bad.ts", "const shown = serverNow.replace('T', ' ')\n"
        )
        failures = repo_check(repo, "time_conventions", config=self.enabled())
        self.assertTrue(any("空格" in message for message in failures))

    def test_tests_are_allowed(self) -> None:
        repo = self.write(
            "tests/test_time.py", "from datetime import datetime\nnow = datetime.now()\n"
        )
        self.assertEqual(
            repo_check(repo, "time_conventions", config=self.enabled()), []
        )

    def test_allow_paths_appends(self) -> None:
        repo = self.write(
            "scripts/legacy.py", "from datetime import datetime\nnow = datetime.now()\n"
        )
        config = Config(business_timezone="UTC", time_allow_paths=("scripts/",))
        self.assertEqual(repo_check(repo, "time_conventions", config=config), [])

    def test_staged_mode_only_scans_staged(self) -> None:
        repo = self.write(
            "src/bad.py", "from datetime import datetime\nnow = datetime.now()\n"
        )
        self.assertEqual(
            repo_check(
                repo,
                "time_conventions",
                staged=["docs/guides/development.md"],
                config=self.enabled(),
            ),
            [],
        )
        failures = repo_check(
            repo, "time_conventions", staged=["src/bad.py"], config=self.enabled()
        )
        self.assertTrue(failures)

    def test_repo_config_loads_time_section(self) -> None:
        (self.root / "canonwrit.toml").write_text(
            """[repo]
name = "sample"
pack = "python-service"

[time]
business_timezone = "Asia/Shanghai"
allow_paths = ["scripts/"]

[[time.forbid]]
pattern = "CUSTOM_TIME"
globs = ["*.py"]
message = "自定义"
""",
            encoding="utf-8",
        )
        config = load_config(self.root)
        self.assertEqual(config.business_timezone, "Asia/Shanghai")
        self.assertEqual(config.time_allow_paths, ("scripts/",))
        self.assertEqual(
            config.time_forbid, (("CUSTOM_TIME", ("*.py",), "自定义"),)
        )

    def test_custom_forbid_rule(self) -> None:
        repo = self.write("src/bad.py", "VALUE = 'TODO_TIME'\n")
        config = Config(
            business_timezone="UTC",
            time_forbid=((r"TODO_TIME", ("*.py",), "自定义禁止"),),
        )
        failures = repo_check(repo, "time_conventions", config=config)
        self.assertTrue(any("自定义禁止" in message for message in failures))


class CommitMessageTest(BaseCase):
    def test_signature_rejected(self) -> None:
        path = self.root / "msg.txt"
        path.write_text("feat: 新增\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n", encoding="utf-8")
        self.assertEqual(commit_msg(path, quiet=True), 1)

    def test_clean_message_passes(self) -> None:
        path = self.root / "msg.txt"
        path.write_text("feat: 新增\n", encoding="utf-8")
        self.assertEqual(commit_msg(path, quiet=True), 0)


class ScaffoldTest(BaseCase):
    """init 骨架（规格：docs/plans/spec/p4-init-scaffold-spec.md §3.1/§4）。"""

    def test_init_empty_repo_then_verify_passes(self) -> None:
        pack.init_repo(self.root)
        self.assertEqual(verify(Repo(self.root), quiet=True), 0)

    def test_init_scaffolds_minimal_docs(self) -> None:
        pack.init_repo(self.root)
        for relative in (
            "docs/README.md",
            "docs/contracts/README.md",
            "docs/guides/README.md",
            "docs/plans/README.md",
            "docs/plans/roadmap.md",
            "docs/tech/README.md",
            "docs/decisions/README.md",
            "docs/decisions/adr-0001-governance-baseline.md",
            "docs/guides/development.md",
            "docs/tech/architecture.md",
            "docs/tech/environment.md",
            "docs/guides/document-governance.md",
            "docs/guides/document-format.md",
            "docs/tech/time-conventions.md",
            "docs/changelog.md",
            "tests/acceptance/robustness.md",
            ".pre-commit-config.yaml",
            ".claude/hooks/guard-git-write.py",
            ".claude/settings.json",
        ):
            self.assertTrue((self.root / relative).is_file(), relative)
        self.assertFalse((self.root / "docs/tech/OPERATION_TIME.md").exists())
        tech_index = (self.root / "docs/tech/README.md").read_text(encoding="utf-8")
        self.assertIn("environment.md", tech_index)
        self.assertNotIn("OPERATION_TIME", tech_index)

    def test_init_writes_layer_readmes(self) -> None:
        """分层 README 属于 init 骨架（DOCUMENT_FORMAT §3.3 的目录索引）。"""
        pack.init_repo(self.root)
        for relative in pack.scaffold_paths():
            if relative.endswith("README.md") and "decisions" not in relative:
                text = (self.root / relative).read_text(encoding="utf-8")
                self.assertIn("阅读顺序", text, relative)

    def test_scaffold_uses_module_entry(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertIn("python -m governance_lib commit-msg", text)
        self.assertIn("python -m governance_lib check --staged --fast", text)
        self.assertIn("python -m governance_lib verify", text)
        self.assertNotIn("governance.py", text)

    def test_scaffold_stages_are_complete(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertIn("stages: [commit-msg]", text)
        self.assertIn("stages: [pre-commit]", text)
        self.assertIn("stages: [pre-push]", text)

    def test_skeleton_docs_are_owner_owned(self) -> None:
        pack.init_repo(self.root)
        dev = self.root / "docs/guides/development.md"
        dev.write_text("# 开发指南\n\n本仓自定义内容。\n", encoding="utf-8")
        pack.sync_repo(self.root)
        text = dev.read_text(encoding="utf-8")
        self.assertIn("本仓自定义内容。", text)  # 块外 owner 正文保留
        # 受管章节仍按清单写入，块外结构不被 sync 重写
        for spec in pack.sections_for("docs/guides/development.md"):
            key, expected = pack.render_section(spec)
            self.assertEqual(pack.block_state(text, key, expected), "ok")

    def test_section_blocks_filled_and_drift_detected(self) -> None:
        pack.init_repo(self.root)
        dev = self.root / "docs/guides/development.md"
        text = dev.read_text(encoding="utf-8")
        for spec in pack.sections_for("docs/guides/development.md"):
            key, expected = pack.render_section(spec)
            self.assertEqual(pack.block_state(text, key, expected), "ok")
        dev.write_text(
            text.replace("验证结果必须附在完成声明中", "本仓自定义验证"), encoding="utf-8"
        )
        failures = repo_check(Repo(self.root), "contract_pack")
        self.assertTrue(any("verification" in message for message in failures))


class ManagedBlocksTest(BaseCase):
    """主题受管块（规格：docs/plans/spec/p4-init-scaffold-spec.md §3.2/§4）。"""

    def test_init_installs_all_topics(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for topic in pack.ENTRY_TOPICS:
            self.assertIn(f"<!-- canonwrit:{topic} begin -->", text)
            self.assertIn(f"<!-- canonwrit:{topic} end -->", text)
        self.assertEqual(
            (self.root / "AGENTS.md").read_bytes(),
            (self.root / "CLAUDE.md").read_bytes(),
        )

    def test_blocks_render_from_entry_fragments(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for spec in pack.manifest().entries:
            if spec.topic not in pack.ENTRY_TOPICS:
                continue
            if spec.topic == pack.DOC_MATRIX_TOPIC:
                # 源片段含本仓登记占位；渲染后由平台表与本仓表替换。
                self.assertIn("| 主题 | 唯一权威来源 |", text)
                continue
            self.assertIn(pack.entry_text(spec.topic), text)

    def test_stale_topic_block_fails_check(self) -> None:
        pack.init_repo(self.root)
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("第一性原理", "本地改写"), encoding="utf-8"
        )
        failures = repo_check(Repo(self.root), "contract_pack")
        self.assertTrue(any("core" in message for message in failures))

    def test_dangling_topic_block_fails_sync(self) -> None:
        pack.init_repo(self.root)
        target = self.root / "AGENTS.md"
        broken = target.read_text(encoding="utf-8").replace("canonwrit:core end", "")
        target.write_text(broken, encoding="utf-8")
        with self.assertRaises(ValueError):
            pack.sync_repo(self.root)
        self.assertEqual(target.read_text(encoding="utf-8"), broken)


class FullRulesEntryTest(BaseCase):
    """入口保持精简并承载核心规范（规格：docs/plans/spec/p6-entry-budget-spec.md §3/§4）。"""

    def test_entry_topics_match_l0_sections(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for topic in pack.ENTRY_TOPICS:
            self.assertEqual(
                pack.block_state(text, topic, pack.render_block(topic)),
                "ok",
                f"入口主题块 {topic} 缺失或未按 L0 渲染",
            )
        for topic in (
            "review-common",
            "backend-review",
            "frontend-review",
            "doc-review",
        ):
            self.assertNotIn(f"canonwrit:{topic} begin", text)

    def test_entry_keeps_core_rules(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for marker in ("第一性原理", "接消息先分类意图", "权威文档矩阵",
                       "docs/guides/sdd.md", "canonwrit sync"):
            self.assertIn(marker, text)

    def test_entry_carries_worktree_landing_rule(self) -> None:
        """worktree 落点与禁用路径是跨仓硬约束，入口必须可见。"""
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for marker in (
            "单数 `.claude/worktree/<主题>`",
            "禁用复数 `.claude/worktrees/` 与 `EnterWorktree`",
            "docs/guides/worktree.md",
        ):
            self.assertIn(marker, text)

    def test_sdd_full_text_externalized(self) -> None:
        """方案乙：SDD 全文外移到受管文档，入口只保留指针。"""
        pack.init_repo(self.root)
        entry = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("## 流程", entry)
        sdd = self.root / "docs/guides/sdd.md"
        self.assertTrue(sdd.is_file())
        self.assertEqual(
            sdd.read_text(encoding="utf-8"),
            pack.managed_doc_text("docs/guides/sdd.md"),
        )

    def test_frontend_interaction_wired_into_entry_and_review(self) -> None:
        """前端交互基线接入入口矩阵与前端审查（ADR-0019）。"""
        pack.init_repo(self.root)
        entry = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(
            "| 前端交互基线：反馈、确认、数据容量、表单承载与状态覆盖 | "
            "`docs/guides/frontend-interaction.md` |",
            entry,
        )
        review = (self.root / ".claude/commands/frontend-review.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("docs/guides/frontend-interaction.md", review)
        self.assertIn("最小浏览器验收场景", review)

    def test_entry_has_owner_section(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("本仓专属", text)


class EntryBudgetTest(BaseCase):
    """入口预算检查（规格：docs/plans/spec/p6-entry-budget-spec.md §3/§4）。"""

    def init(self) -> Repo:
        pack.init_repo(self.root)
        return Repo(self.root)

    def test_init_entry_within_budget(self) -> None:
        self.assertEqual(repo_check(self.init(), "entry_budget"), [])

    def test_over_line_cap_fails(self) -> None:
        repo = self.init()
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8") + "填充\n" * 200, encoding="utf-8"
        )
        failures = repo_check(repo, "entry_budget")
        self.assertTrue(any("超过上限" in message for message in failures))

    def test_unmanaged_h2_fails(self) -> None:
        repo = self.init()
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8") + "\n## 额外章节\n\n长篇论述。\n",
            encoding="utf-8",
        )
        failures = repo_check(repo, "entry_budget")
        self.assertTrue(any("受管块外" in message for message in failures))

    def test_owner_section_cap(self) -> None:
        repo = self.init()
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8") + "补充\n" * 30, encoding="utf-8"
        )
        config = Config(entry_max_lines=500, entry_max_owner_lines=10)
        failures = repo_check(repo, "entry_budget", config=config)
        self.assertTrue(any("本仓专属" in message for message in failures))


class ManagedDocsTest(BaseCase):
    """通用标准文档随 init 下发并防漂移（规格：docs/plans/spec/p6-entry-budget-spec.md §3/§4）。"""

    def test_init_installs_standard_docs(self) -> None:
        pack.init_repo(self.root)
        for relative in pack.MANAGED_DOCS:
            path = self.root / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(
                path.read_text(encoding="utf-8"), pack.managed_doc_text(relative)
            )

    def test_worktree_guide_installed_with_loop(self) -> None:
        """worktree 闭环细则随 init 下发，包含创建、禁用路径与清理。"""
        pack.init_repo(self.root)
        path = self.root / "docs/guides/worktree.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for marker in (
            "git worktree add .claude/worktree/<主题> -b <分支> <集成分支>",
            "只允许单数",
            "EnterWorktree",
            "git worktree remove",
            "git branch -d",
            "无须重复请示",
            "派单方负责跟踪闭环",
        ):
            self.assertIn(marker, text)
        english = pack.managed_doc_text("docs/guides/worktree.md", "en")
        self.assertIn("do not ask again", english)
        self.assertIn("The dispatcher tracks closure", english)

    def test_frontend_interaction_guide_installed(self) -> None:
        """前端交互基线随 init 下发（ADR-0019），覆盖反馈、原生弹窗、容量与承载。"""
        pack.init_repo(self.root)
        path = self.root / "docs/guides/frontend-interaction.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for marker in (
            "| 适用范围 |",
            "window.alert",
            "二次确认或提供撤销",
            "不得超过 100 行",
            "选项超过 20 条或来源为远程数据时必须可搜索",
            "使用弹窗、抽屉或独立路由",
            "## 12. 最小浏览器验收场景",
        ):
            self.assertIn(marker, text)

    def test_standard_doc_drift_fails(self) -> None:
        pack.init_repo(self.root)
        target = self.root / pack.MANAGED_DOCS[0]
        target.write_text("被改\n", encoding="utf-8")
        failures = repo_check(Repo(self.root), "contract_pack")
        self.assertTrue(any("不一致" in message for message in failures))

    def test_sync_repairs_standard_doc(self) -> None:
        pack.init_repo(self.root)
        relative = pack.MANAGED_DOCS[0]
        target = self.root / relative
        target.write_text("被改\n", encoding="utf-8")
        pack.sync_repo(self.root)
        self.assertEqual(
            target.read_text(encoding="utf-8"), pack.managed_doc_text(relative)
        )


class ReviewCommandsTest(BaseCase):
    """分层审查命令受管（规格：docs/decisions/adr-0016-review-command-split.md）。"""

    COMMANDS = {
        ".claude/commands/backend-review.md": ("review-common", "backend-review"),
        ".claude/commands/frontend-review.md": ("review-common", "frontend-review"),
        ".claude/commands/doc-review.md": ("review-common", "doc-review"),
    }

    def test_init_generates_three_review_commands(self) -> None:
        pack.init_repo(self.root)
        for relative, topics in self.COMMANDS.items():
            path = self.root / relative
            self.assertTrue(path.is_file(), relative)
            text = path.read_text(encoding="utf-8")
            for topic in topics:
                self.assertEqual(
                    pack.block_state(text, topic, pack.render_block(topic)),
                    "ok",
                    f"{relative} 的主题块 {topic} 缺失或未按 L0 渲染",
                )
            self.assertIn("本仓专属检查项", text)
            self.assertIn("反直觉", text)
            self.assertIn("\n\n<!-- canonwrit:review-common begin -->", text, relative)
        backend = (self.root / ".claude/commands/backend-review.md").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("canonwrit:review begin", backend)

    def test_sync_repairs_all_review_commands(self) -> None:
        pack.init_repo(self.root)
        for relative in self.COMMANDS:
            path = self.root / relative
            path.write_text("被改\n", encoding="utf-8")
        pack.sync_repo(self.root)
        for relative, topics in self.COMMANDS.items():
            text = (self.root / relative).read_text(encoding="utf-8")
            for topic in topics:
                self.assertEqual(
                    pack.block_state(text, topic, pack.render_block(topic)), "ok"
                )

    def test_review_block_drift_fails(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".claude/commands/backend-review.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("阻断 / 严重 / 建议", "阻断/建议"),
            encoding="utf-8",
        )
        failures = repo_check(Repo(self.root), "contract_pack")
        self.assertTrue(any("backend-review" in message for message in failures))

    def test_sync_preserves_review_owner_content(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".claude/commands/frontend-review.md"
        owner = "\n## 本仓模块\n\n| 路径 | 模块 |\n|---|---|\n| web/ | 页面 |\n"
        path.write_text(path.read_text(encoding="utf-8") + owner, encoding="utf-8")
        pack.sync_repo(self.root)
        text = path.read_text(encoding="utf-8")
        self.assertIn("| web/ | 页面 |", text)

    def test_missing_review_command_is_not_an_error(self) -> None:
        pack.init_repo(self.root)
        for relative in self.COMMANDS:
            (self.root / relative).unlink()
        self.assertEqual(repo_check(Repo(self.root), "contract_pack"), [])

    def test_legacy_review_migrates_with_owner_content(self) -> None:
        legacy = self.root / pack.LEGACY_REVIEW_DOC
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(
            "# /review — 代码审查\n\n"
            "## 迁移前说明\n\n- 前置内容也要保留\n\n"
            "<!-- governance:review begin -->\n旧审查正文\n"
            "<!-- governance:review end -->\n\n"
            "## 本仓模块\n\n- 保留我\n",
            encoding="utf-8",
        )
        pack.init_repo(self.root)
        target = self.root / pack.MIGRATED_REVIEW_DOC
        self.assertFalse(legacy.exists())
        self.assertTrue(target.is_file())
        text = target.read_text(encoding="utf-8")
        for topic in ("review-common", "backend-review"):
            self.assertEqual(
                pack.block_state(text, topic, pack.render_block(topic)), "ok"
            )
        self.assertIn("前置内容也要保留", text)
        self.assertIn("保留我", text)

    def test_legacy_review_without_block_warns(self) -> None:
        legacy = self.root / pack.LEGACY_REVIEW_DOC
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text("# 自定义审查命令\n\n- 旧内容\n", encoding="utf-8")
        actions = pack.init_repo(self.root)
        self.assertTrue(legacy.exists())
        self.assertTrue(any("手动迁移" in item for item in actions))

    def test_dangling_legacy_review_is_left_untouched(self) -> None:
        legacy = self.root / pack.LEGACY_REVIEW_DOC
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(
            "<!-- governance:review begin -->\n旧审查正文\n", encoding="utf-8"
        )
        actions = pack.init_repo(self.root)
        self.assertTrue(legacy.exists())
        self.assertEqual(legacy.read_text(encoding="utf-8"),
                         "<!-- governance:review begin -->\n旧审查正文\n")
        self.assertTrue(any("无法安全迁移" in item for item in actions))

    def test_legacy_review_not_deleted_when_target_exists(self) -> None:
        legacy = self.root / pack.LEGACY_REVIEW_DOC
        target = self.root / pack.MIGRATED_REVIEW_DOC
        legacy.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# 既有后端审查命令\n", encoding="utf-8")
        legacy.write_text(
            "<!-- governance:review begin -->\n旧审查正文\n"
            "<!-- governance:review end -->\n",
            encoding="utf-8",
        )
        actions = pack.init_repo(self.root)
        self.assertTrue(legacy.exists())
        self.assertTrue(any("并存" in item for item in actions))


class HookWiringTest(BaseCase):
    """hook_wiring 检查（规格：docs/plans/spec/p4-init-scaffold-spec.md §3.4/§4）。"""

    CI_ENV_FALSE = {
        "CI": "",
        "GITHUB_ACTIONS": "",
        "GITLAB_CI": "",
        "TF_BUILD": "",
        "BUILDKITE": "",
        "CIRCLECI": "",
        "TRAVIS": "",
        "JENKINS_URL": "",
        "TEAMCITY_VERSION": "",
        "APPVEYOR": "",
    }

    def test_no_config_passes(self) -> None:
        self.assertEqual(repo_check(Repo(self.root), "hook_wiring"), [])

    def test_wired_config_passes(self) -> None:
        pack.init_repo(self.root)
        self.assertEqual(repo_check(Repo(self.root), "hook_wiring"), [])

    def test_missing_hooks_fail(self) -> None:
        pack.init_repo(self.root)
        (self.root / ".pre-commit-config.yaml").write_text(
            "repos:\n  - repo: local\n    hooks:\n      - id: other\n", encoding="utf-8"
        )
        failures = repo_check(Repo(self.root), "hook_wiring")
        self.assertTrue(failures)

    def test_absolute_entry_fails(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".pre-commit-config.yaml"
        path.write_text(
            path.read_text(encoding="utf-8").replace(
                "python -m governance_lib", 'python "D:/somewhere/governance.py"'
            ),
            encoding="utf-8",
        )
        failures = repo_check(Repo(self.root), "hook_wiring")
        self.assertTrue(any("python -m governance_lib" in message for message in failures))

    def test_settings_without_powershell_matcher_fails(self) -> None:
        pack.init_repo(self.root)
        settings = self.root / ".claude/settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        guard_hooks = data["hooks"]["PreToolUse"][0]["hooks"]
        data["hooks"]["PreToolUse"] = [{"matcher": "Bash", "hooks": guard_hooks}]
        settings.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        failures = repo_check(Repo(self.root), "hook_wiring")
        self.assertTrue(any("PowerShell" in message for message in failures))

    def _git_hook_repo(self) -> Path:
        pack.init_repo(self.root)
        subprocess.run(
            ["git", "init", "--quiet", str(self.root)],
            check=True,
            capture_output=True,
        )
        return self.root / ".git" / "hooks"

    def test_fresh_clone_without_local_hooks_passes_without_rewriting_config(self) -> None:
        hooks = self._git_hook_repo()
        config = (self.root / ".pre-commit-config.yaml").read_bytes()
        git_config = (self.root / ".git" / "config").read_bytes()
        with patch.dict(os.environ, self.CI_ENV_FALSE):
            self.assertEqual(repo_check(Repo(self.root), "hook_wiring"), [])
            self.assertEqual(verify(Repo(self.root), quiet=True), 0)
        self.assertEqual((self.root / ".pre-commit-config.yaml").read_bytes(), config)
        self.assertEqual((self.root / ".git" / "config").read_bytes(), git_config)
        self.assertFalse((hooks / "pre-commit").exists())

    def test_partial_local_hook_installation_fails(self) -> None:
        hooks = self._git_hook_repo()
        (hooks / "pre-commit").write_text(
            "#!/bin/sh\n# File generated by pre-commit\nexit 0\n", encoding="utf-8"
        )
        with patch.dict(os.environ, self.CI_ENV_FALSE):
            failures = repo_check(Repo(self.root), "hook_wiring")
        self.assertTrue(any("缺少 commit-msg" in failure for failure in failures))
        self.assertTrue(any("缺少 pre-push" in failure for failure in failures))

    def test_ci_skips_local_hook_installation_check(self) -> None:
        hooks = self._git_hook_repo()
        (hooks / "pre-commit").write_text(
            "#!/bin/sh\n# File generated by pre-commit\n", encoding="utf-8"
        )
        with patch.dict(os.environ, self.CI_ENV_FALSE | {"CI": "true"}):
            self.assertEqual(repo_check(Repo(self.root), "hook_wiring"), [])

    def test_installed_hooks_must_be_executable_on_posix(self) -> None:
        if os.name == "nt":
            self.skipTest("Windows Git hooks do not use POSIX execute bits")
        hooks = self._git_hook_repo()
        for name in ("pre-commit", "commit-msg", "pre-push"):
            path = hooks / name
            path.write_text(
                "#!/bin/sh\n# File generated by pre-commit\nexit 0\n",
                encoding="utf-8",
            )
            path.chmod(0o755)
        (hooks / "pre-push").chmod(0o644)
        with patch.dict(os.environ, self.CI_ENV_FALSE):
            failures = repo_check(Repo(self.root), "hook_wiring")
        self.assertTrue(any("没有执行权限" in failure for failure in failures))


class GuardHookManagedTest(BaseCase):
    """guard 钩子托管（规格：docs/plans/spec/p4-init-scaffold-spec.md §3.1/§4）。"""

    def test_guard_hook_matches_platform(self) -> None:
        pack.init_repo(self.root)
        installed = (self.root / ".claude/hooks/guard-git-write.py").read_text(encoding="utf-8")
        self.assertEqual(installed, pack.guard_hook_text())

    def test_drifted_guard_hook_fails(self) -> None:
        pack.init_repo(self.root)
        path = self.root / ".claude/hooks/guard-git-write.py"
        path.write_text(path.read_text(encoding="utf-8") + "# 本地改动\n", encoding="utf-8")
        failures = repo_check(Repo(self.root), "contract_pack")
        self.assertTrue(failures)

    def test_existing_settings_not_overwritten(self) -> None:
        pack.init_repo(self.root)
        settings = self.root / ".claude/settings.json"
        custom = '{"hooks": {"PreToolUse": []}}'
        settings.write_text(custom, encoding="utf-8")
        pack.init_repo(self.root)
        self.assertEqual(settings.read_text(encoding="utf-8"), custom)


class InitProductTest(BaseCase):
    """初始化产物修复（规格：docs/plans/spec/p5-full-generic-rules-spec.md §3.4/§4）。"""

    def test_config_backfills_repo_name(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "canonwrit.toml").read_text(encoding="utf-8")
        expected = f'name = {json.dumps(self.root.name, ensure_ascii=False)}'
        self.assertIn(expected, text)
        self.assertNotIn('name = "example"', text)

    def test_config_declares_hook_wiring(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "canonwrit.toml").read_text(encoding="utf-8")
        self.assertIn("hook_wiring = true", text)

    def test_generated_config_is_not_a_copy_instruction(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "canonwrit.toml").read_text(encoding="utf-8")
        self.assertNotIn("复制为 canonwrit.toml", text)

    def test_governance_hooks_do_not_receive_filenames(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        staged = text.split("id: governance-staged-fast")[1].split("- id:")[0]
        verify_block = text.split("id: governance-verify")[1]
        commit_msg_block = text.split("id: governance-commit-msg")[1].split("- id:")[0]
        self.assertIn("pass_filenames: false", staged)
        self.assertIn("pass_filenames: false", verify_block)
        self.assertNotIn("pass_filenames: false", commit_msg_block)

    def test_init_output_gives_actionable_next_step(self) -> None:
        output = io.StringIO()
        approvals: list[str] = []
        for path in sorted(pack.pending_authority_docs(self.root, "zh")):
            approvals.extend(["--approve-doc", path])
        with contextlib.redirect_stdout(output):
            self.assertEqual(
                cli_main(["--repo", str(self.root), "init", *approvals]), 0
            )
        emitted = output.getvalue()
        self.assertNotIn("把 `governance hooks` 的输出", emitted)
        self.assertIn("pre-commit install", emitted)
        self.assertIn("--hook-type pre-push", emitted)


class GuardHookBehaviorTest(BaseCase):
    """guard 钩子裁决（规格：docs/plans/spec/p5-full-generic-rules-spec.md §3.4/§4 AC-7）。"""

    def run_hook(self, command: str) -> str:
        pack.init_repo(self.root)
        payload = json.dumps(
            {"tool_name": "Bash", "tool_input": {"command": command}}, ensure_ascii=False
        )
        proc = subprocess.run(
            [sys.executable, str(self.root / pack.GUARD_HOOK_TARGET)],
            input=payload.encode("utf-8"),
            capture_output=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        return proc.stdout.decode("utf-8")

    def test_no_verify_asks(self) -> None:
        self.assertIn('"ask"', self.run_hook("git commit -m 'x' --no-verify"))

    def test_short_n_asks(self) -> None:
        self.assertIn('"ask"', self.run_hook("git commit -n -m 'x'"))

    def test_plain_commit_is_allowed(self) -> None:
        self.assertEqual(self.run_hook("git commit -m 'fix: 正常提交'"), "")

    def test_local_acceptance_merge_and_worktree_cleanup_are_allowed(self) -> None:
        for command in (
            "git merge --no-ff docs/adopt-acceptance",
            "git worktree remove .claude/worktree/adopt-acceptance",
            "git branch -d docs/adopt-acceptance",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), "")

    def test_remote_push_asks(self) -> None:
        self.assertIn('"ask"', self.run_hook("git push origin dev"))


class ManifestCompleteTest(BaseCase):
    """清单完备性检查（规格：docs/plans/spec/p0-transport-manifest-spec.md §4）。"""

    def packaged_repo(self) -> Repo:
        pack.init_repo(self.root)
        return Repo(self.root)

    def test_clean_repo_passes(self) -> None:
        self.assertEqual(repo_check(self.packaged_repo(), "manifest_complete"), [])

    def test_unregistered_block_fails(self) -> None:
        repo = self.packaged_repo()
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8")
            + "<!-- canonwrit:legacy begin -->\n旧块\n<!-- canonwrit:legacy end -->\n",
            encoding="utf-8",
        )
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(any("未登记主题块 legacy" in message for message in failures))

    def test_missing_registered_topic_fails(self) -> None:
        repo = self.packaged_repo()
        for name in pack.ENTRYPOINTS:
            path = self.root / name
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "<!-- canonwrit:doc-matrix begin -->", "<!-- removed -->\n"
                ),
                encoding="utf-8",
            )
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(any("缺少登记主题块 doc-matrix" in message for message in failures))

    def test_missing_section_host_doc_fails(self) -> None:
        repo = self.packaged_repo()
        (self.root / "docs/guides/development.md").unlink()
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(any("宿主文档" in message for message in failures))

    def test_retired_path_references_in_active_docs_and_config_fail(self) -> None:
        repo = self.packaged_repo()
        (self.root / "docs/guides/legacy.md").write_text(
            "See scripts/check_document_format.py for details.\n", encoding="utf-8"
        )
        (self.root / "package.json").write_text(
            '{"scripts": {"check": "python scripts/check_document_format.py"}}\n',
            encoding="utf-8",
        )
        (self.root / "docs/changelog.md").write_text(
            "Historical migration removed scripts/check_document_format.py.\n",
            encoding="utf-8",
        )
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(any("docs/guides/legacy.md" in item for item in failures))
        self.assertTrue(any("package.json" in item for item in failures))
        self.assertFalse(any("docs/changelog.md" in item for item in failures))

    def test_path_like_retirement_target_must_exist(self) -> None:
        from types import SimpleNamespace

        manifest = SimpleNamespace(
            retires=(
                SimpleNamespace(path="scripts/old.py", superseded_by="docs/guides/new.md"),
            )
        )
        failures: list[str] = []
        manifest_complete._check_migration_references(
            manifest, Repo(self.root), failures
        )
        self.assertTrue(any("承接路径 docs/guides/new.md" in item for item in failures))


class PlatformSourceTest(BaseCase):
    """平台内容源必须随目标仓解析：目标仓自身是平台检出（worktree）时，
    init/sync/adopt 不得使用其他检出的 policy 源覆盖本仓修改。"""

    def _init_with_local_policy(self) -> None:
        """目标仓自带平台清单与「本检出」的 policy 源（与模块默认内容不同）。"""
        policy = self.root / "policy" / "entry" / "zh"
        policy.mkdir(parents=True, exist_ok=True)
        (self.root / "policy" / "manifest.toml").write_text(
            (pack.PLATFORM_ROOT / "policy" / "manifest.toml").read_text(
                encoding="utf-8"
            ),
            encoding="utf-8",
        )
        marker = "LOCAL-MARKER 本检出的核心规范"
        (policy / "core.md").write_text(
            f"## 1. 核心规范\n\n- {marker}。\n", encoding="utf-8"
        )
        for name in (
            "intro.md",
            "hard-constraints.md",
            "doc-matrix.md",
            "review-common.md",
            "backend-review.md",
            "frontend-review.md",
            "doc-review.md",
        ):
            (policy / name).write_text(f"## 1. 占位\n\n- {name}\n", encoding="utf-8")
        pack.init_repo(self.root)
        self.marker = marker

    def test_sync_uses_target_repo_policy(self) -> None:
        self._init_with_local_policy()
        for name in pack.ENTRYPOINTS:
            text = (self.root / name).read_text(encoding="utf-8")
            self.assertIn(self.marker, text)

    def test_managed_docs_use_target_repo_policy(self) -> None:
        self._init_with_local_policy()
        # 本地检出缺失的受管文档回退到模块安装位置，不视为漂移。
        text = (self.root / pack.CONTRACT_DOC).read_text(encoding="utf-8")
        self.assertEqual(text, pack.contract_doc_text())
        for name in pack.ENTRYPOINTS:
            self.assertIn(self.marker, (self.root / name).read_text(encoding="utf-8"))


class RetireTest(BaseCase):
    """退役登记：sync 清理同源存量脚本，manifest_complete 拦截残留（ADR-0007）。"""

    SCRIPT = "scripts/check_env_example_keys.py"

    def packaged_repo(self) -> Repo:
        pack.init_repo(self.root)
        return Repo(self.root)

    def seed_retired(self) -> Path:
        path = self.root / self.SCRIPT
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# 旧环境键检查\n", encoding="utf-8")
        pre_commit = self.root / ".pre-commit-config.yaml"
        pre_commit.write_text(
            pre_commit.read_text(encoding="utf-8")
            + """  - repo: local
    hooks:
      - id: env-example-keys
        name: 环境键一致
        entry: python scripts/check_env_example_keys.py
        language: system
      - id: business-check
        name: 业务检查
        entry: python scripts/check_no_raw_sql.py
        language: system
""",
            encoding="utf-8",
        )
        return path

    def test_platform_manifest_declares_retire_entries(self) -> None:
        paths = {spec.path for spec in pack.manifest().retires}
        self.assertIn(self.SCRIPT, paths)
        for spec in pack.manifest().retires:
            self.assertTrue(spec.superseded_by.strip())

    def test_sync_retires_script_and_removes_hook(self) -> None:
        self.packaged_repo()
        path = self.seed_retired()
        actions = pack.sync_repo(self.root)
        self.assertFalse(path.exists())
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertNotIn("check_env_example_keys.py", text)
        # 未登记的业务钩子保留。
        self.assertIn("check_no_raw_sql.py", text)
        self.assertTrue(any("退役" in action for action in actions))

    def test_sync_retirement_is_idempotent(self) -> None:
        self.packaged_repo()
        self.seed_retired()
        pack.sync_repo(self.root)
        actions = pack.sync_repo(self.root)
        self.assertFalse(any("退役" in action for action in actions))

    def test_manifest_complete_flags_leftover_script_and_hook(self) -> None:
        repo = self.packaged_repo()
        self.seed_retired()
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(any(self.SCRIPT in message for message in failures))
        self.assertTrue(any("canonwrit sync" in message for message in failures))
        self.assertTrue(any(".pre-commit-config.yaml" in message for message in failures))

    def test_manifest_complete_passes_after_sync(self) -> None:
        repo = self.packaged_repo()
        self.seed_retired()
        pack.sync_repo(self.root)
        self.assertEqual(repo_check(repo, "manifest_complete"), [])

    def test_manifest_complete_flags_hook_reference_without_file(self) -> None:
        repo = self.packaged_repo()
        path = self.seed_retired()
        path.unlink()
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(any(".pre-commit-config.yaml" in message for message in failures))


class RetireExcludePruneTest(BaseCase):
    """退役路径在钩子 exclude 中的分支剪除（ADR-0007 与 ADR-0011 的边界）。"""

    PATH = "docs/contracts/governance-toml.md"
    ESCAPED = r"docs/contracts/governance-toml\.md"

    def prune(self, text: str):
        return pack.prune_retired_hook_excludes(text, (self.PATH,))

    def test_prunes_escaped_alternative_and_keeps_others(self) -> None:
        text = (
            "  - repo: local\n"
            "    hooks:\n"
            "      - id: end-of-file-fixer\n"
            f"        exclude: ^({self.ESCAPED}|vendor/keep\\.txt)$\n"
        )
        updated, pruned, warnings = self.prune(text)
        self.assertEqual(pruned, [self.PATH])
        self.assertEqual(warnings, [])
        self.assertIn(r"vendor/keep\.txt", updated)
        self.assertNotIn("governance-toml", updated)
        self.assertIn("exclude: ^(vendor/keep\\.txt)$", updated)

    def test_prunes_literal_alternative_and_preserves_quotes(self) -> None:
        text = f"        exclude: '^({self.PATH}|vendor/keep\\.txt)$'\n"
        updated, pruned, warnings = self.prune(text)
        self.assertEqual(pruned, [self.PATH])
        self.assertEqual(warnings, [])
        self.assertIn("exclude: '^(vendor/keep\\.txt)$'", updated)

    def test_removes_exclude_line_with_only_retired_path(self) -> None:
        text = f"        exclude: ^({self.ESCAPED})$\n"
        updated, pruned, warnings = self.prune(text)
        self.assertEqual(pruned, [self.PATH])
        self.assertEqual(warnings, [])
        self.assertNotIn("exclude:", updated)

    def test_keeps_prefix_similar_alternative(self) -> None:
        text = f"        exclude: ^({self.ESCAPED}\\.bak|vendor/keep\\.txt)$\n"
        updated, pruned, warnings = self.prune(text)
        self.assertEqual(pruned, [])
        self.assertEqual(warnings, [])
        self.assertEqual(updated, text)

    def test_warns_on_non_exact_reference(self) -> None:
        text = f"        exclude: ^({self.ESCAPED}x?|vendor/keep\\.txt)$\n"
        updated, pruned, warnings = self.prune(text)
        self.assertEqual(pruned, [])
        self.assertEqual(updated, text)
        self.assertTrue(warnings)

    def test_exclude_reference_does_not_remove_hook(self) -> None:
        text = (
            "      - id: end-of-file-fixer\n"
            f"        exclude: ^({self.PATH})$\n"
        )
        updated, removed = pack.remove_hook_entries(text, (self.PATH,))
        self.assertEqual(removed, 0)
        self.assertIn("end-of-file-fixer", updated)

    def test_non_exclude_reference_removes_hook(self) -> None:
        text = (
            "      - id: old-check\n"
            f"        entry: python {self.PATH}\n"
            "      - id: business-check\n"
            "        entry: python scripts/check_no_raw_sql.py\n"
        )
        updated, removed = pack.remove_hook_entries(text, (self.PATH,))
        self.assertEqual(removed, 1)
        self.assertNotIn("old-check", updated)
        self.assertIn("business-check", updated)


class RetireManifestTest(BaseCase):
    """退役登记的清单校验：重复、非法路径、空承接说明、与分发单元重叠。"""

    def load(self, body: str):
        path = self.root / "policy" / "manifest.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return pack.load_manifest(path)

    def test_duplicate_retire_path_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.load(
                '[[retire]]\npath = "scripts/a.py"\nsuperseded_by = "adr 检查"\n'
                '[[retire]]\npath = "scripts/a.py"\nsuperseded_by = "document_format 检查"\n'
            )

    def test_unsafe_retire_path_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.load('[[retire]]\npath = "../escape.py"\nsuperseded_by = "adr 检查"\n')

    def test_missing_superseded_by_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.load('[[retire]]\npath = "scripts/a.py"\nsuperseded_by = "  "\n')

    def test_retire_overlapping_distribution_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.load(
                '[[managed_doc]]\npath = "docs/guides/x.md"\nsource = "docs/guides/x.md"\n'
                '[[retire]]\npath = "docs/guides/x.md"\nsuperseded_by = "adr 检查"\n'
            )


class RepoFilesTest(unittest.TestCase):
    """文件遍历：Git 仓按 ignore 语义过滤，非 Git 回落硬编码跳过集。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _has_git(self) -> bool:
        try:
            subprocess.run(
                ["git", "--version"], capture_output=True, check=True, text=True
            )
            return True
        except (OSError, subprocess.CalledProcessError):
            return False

    def test_git_repo_excludes_ignored_files(self) -> None:
        if not self._has_git():
            self.skipTest("git 不可用")
        (self.root / ".gitignore").write_text("ignored/\n", encoding="utf-8")
        (self.root / "kept.py").write_text("x = 1\n", encoding="utf-8")
        (self.root / "ignored").mkdir()
        (self.root / "ignored" / "noise.py").write_text("y = 2\n", encoding="utf-8")
        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True)
        subprocess.run(
            ["git", "add", "-A"], cwd=self.root, check=True, capture_output=True
        )
        files = Repo(self.root).files()
        self.assertIn("kept.py", files)
        self.assertNotIn("ignored/noise.py", files)

    def test_non_git_fallback_skips_hardcoded_dirs(self) -> None:
        (self.root / "kept.py").write_text("x = 1\n", encoding="utf-8")
        (self.root / "__pycache__").mkdir()
        (self.root / "__pycache__" / "junk.py").write_text("y = 2\n", encoding="utf-8")
        files = Repo(self.root).files()
        self.assertIn("kept.py", files)
        self.assertNotIn("__pycache__/junk.py", files)


class Stage3NamingTest(BaseCase):
    """阶段三：旧配置名、旧标记与旧命令别名退役（ADR-0026）。"""

    def test_config_reads_new_name_when_both_exist(self) -> None:
        pack.init_repo(self.root)
        (self.root / "canonwrit.toml").write_text(
            '[repo]\nname = "preferred"\npack = "python-service"\n', encoding="utf-8"
        )
        (self.root / "governance.toml").write_text(
            '[repo]\nname = "legacy"\npack = "python-service"\n', encoding="utf-8"
        )
        config = load_config(self.root)
        self.assertEqual(config.name, "preferred")

    def test_config_ignores_legacy_name(self) -> None:
        (self.root / "governance.toml").write_text(
            '[repo]\nname = "legacy"\npack = "python-service"\n', encoding="utf-8"
        )
        self.assertNotEqual(load_config(self.root).name, "legacy")

    def test_init_generates_new_config_beside_legacy_file(self) -> None:
        legacy = self.root / "governance.toml"
        legacy.write_text(
            '[repo]\nname = "legacy"\npack = "python-service"\n', encoding="utf-8"
        )
        actions = pack.init_repo(self.root)
        self.assertIn("生成 canonwrit.toml", actions)
        self.assertTrue((self.root / "canonwrit.toml").is_file())
        self.assertEqual(
            legacy.read_text(encoding="utf-8"),
            '[repo]\nname = "legacy"\npack = "python-service"\n',
        )

    def test_sync_rejects_legacy_only_config(self) -> None:
        pack.init_repo(self.root)
        (self.root / "canonwrit.toml").rename(self.root / "governance.toml")
        stored = (self.root / "governance.toml").read_text(encoding="utf-8")
        with self.assertRaises(RuntimeError) as caught:
            pack.sync_repo(self.root)
        self.assertIn("未初始化", str(caught.exception))
        self.assertEqual(
            (self.root / "governance.toml").read_text(encoding="utf-8"), stored
        )
        self.assertFalse((self.root / "canonwrit.toml").exists())

    def test_legacy_marker_block_is_not_recognized(self) -> None:
        pack.init_repo(self.root)
        target = self.root / "AGENTS.md"
        target.write_text(
            target.read_text(encoding="utf-8")
            .replace("<!-- canonwrit:intro begin -->", "<!-- governance:intro begin -->")
            .replace("<!-- canonwrit:intro end -->", "<!-- governance:intro end -->"),
            encoding="utf-8",
        )
        text = target.read_text(encoding="utf-8")
        self.assertIsNone(pack.find_block(text, "intro"))
        self.assertEqual(
            pack.block_state(text, "intro", pack.render_block("intro")), "missing"
        )

    def test_legacy_section_marker_is_not_recognized(self) -> None:
        pack.init_repo(self.root)
        path = self.root / "docs/guides/development.md"
        path.write_text(
            path.read_text(encoding="utf-8")
            .replace("canonwrit:section:", "governance:section:"),
            encoding="utf-8",
        )
        text = path.read_text(encoding="utf-8")
        for spec in pack.sections_for("docs/guides/development.md"):
            key, _expected = pack.render_section(spec)
            self.assertIsNone(pack.find_block(text, key), key)

    def test_sync_rejects_retired_marker_namespace(self) -> None:
        pack.init_repo(self.root)
        target = self.root / "AGENTS.md"
        target.write_text(
            target.read_text(encoding="utf-8")
            .replace("<!-- canonwrit:intro begin -->", "<!-- governance:intro begin -->")
            .replace("<!-- canonwrit:intro end -->", "<!-- governance:intro end -->"),
            encoding="utf-8",
        )
        with self.assertRaises(RuntimeError) as caught:
            pack.sync_repo(self.root)
        self.assertIn("旧命名空间", str(caught.exception))
        self.assertIn(
            "<!-- governance:intro begin -->", target.read_text(encoding="utf-8")
        )

    def test_init_only_generates_new_config_name(self) -> None:
        actions = pack.init_repo(self.root)
        self.assertIn("生成 canonwrit.toml", actions)
        self.assertFalse((self.root / "governance.toml").exists())
        self.assertTrue((self.root / "canonwrit.toml").is_file())

    def test_canonwrit_prefix_adr_reference_passes(self) -> None:
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8") + "\n参照 canonwrit ADR-0007 的做法。\n",
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_governance_platform_prefix_adr_reference_passes(self) -> None:
        repo = self.clean_repo()
        doc = self.root / "docs/guides/development.md"
        doc.write_text(
            doc.read_text(encoding="utf-8") + "\n参照 governance-platform ADR-0007。\n",
            encoding="utf-8",
        )
        self.assertEqual(repo_check(repo, "document_format"), [])

    def test_manifest_complete_rejects_legacy_blocks(self) -> None:
        repo = self.clean_repo()
        for name in pack.ENTRYPOINTS:
            path = self.root / name
            path.write_text(
                path.read_text(encoding="utf-8")
                .replace("<!-- canonwrit:", "<!-- governance:"),
                encoding="utf-8",
            )
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(
            any("缺少登记主题块" in message for message in failures), failures
        )

    def test_manifest_retires_renamed_contract(self) -> None:
        retires = {spec.path: spec.superseded_by for spec in pack.manifest().retires}
        self.assertEqual(
            retires.get("docs/contracts/governance-toml.md"),
            "docs/contracts/canonwrit-toml.md",
        )

    def test_sync_retires_renamed_contract_doc(self) -> None:
        pack.init_repo(self.root)
        legacy = self.root / "docs/contracts/governance-toml.md"
        legacy.write_text("# 旧契约\n", encoding="utf-8")
        actions = pack.sync_repo(self.root)
        self.assertFalse(legacy.exists())
        self.assertTrue((self.root / pack.CONTRACT_DOC).is_file())
        self.assertTrue(
            any("退役 docs/contracts/governance-toml.md" in action for action in actions),
            actions,
        )

    def test_manifest_complete_flags_renamed_contract_residue(self) -> None:
        pack.init_repo(self.root)
        legacy = self.root / "docs/contracts/governance-toml.md"
        legacy.write_text("# 旧契约\n", encoding="utf-8")
        failures = repo_check(Repo(self.root), "manifest_complete")
        self.assertTrue(
            any("docs/contracts/governance-toml.md" in message for message in failures),
            failures,
        )

    def seed_contract_exclude(self) -> Path:
        """模拟阶段三前 sync 生成的 exclude：旧契约路径以正则转义形态残留。"""
        path = self.root / ".pre-commit-config.yaml"
        _append_eof_hook(
            path,
            r"^(docs/contracts/governance-toml\.md|vendor/keep\.txt)$",
        )
        return path

    def test_sync_prunes_retired_contract_from_hook_exclude(self) -> None:
        pack.init_repo(self.root)
        legacy = self.root / "docs/contracts/governance-toml.md"
        legacy.write_text("# 旧契约\n", encoding="utf-8")
        hook = self.seed_contract_exclude()
        actions = pack.sync_repo(self.root)
        text = hook.read_text(encoding="utf-8")
        self.assertNotIn("governance-toml", text)
        self.assertIn(r"vendor/keep\.txt", text)
        self.assertTrue(
            any("exclude 中已退役路径" in action for action in actions), actions
        )
        pattern = _exclude_pattern(text)
        self.assertIsNotNone(pattern.search(pack.CONTRACT_DOC))

    def test_sync_contract_exclude_prune_is_idempotent(self) -> None:
        pack.init_repo(self.root)
        (self.root / "docs/contracts/governance-toml.md").write_text(
            "# 旧契约\n", encoding="utf-8"
        )
        self.seed_contract_exclude()
        pack.sync_repo(self.root)
        actions = pack.sync_repo(self.root)
        self.assertFalse(
            any("exclude 中已退役路径" in action for action in actions), actions
        )

    def test_manifest_complete_flags_escaped_contract_reference(self) -> None:
        repo = Repo(self.root)
        pack.init_repo(self.root)
        self.seed_contract_exclude()
        failures = repo_check(repo, "manifest_complete")
        self.assertTrue(
            any(
                ".pre-commit-config.yaml" in message
                and "docs/contracts/governance-toml.md" in message
                for message in failures
            ),
            failures,
        )

    def test_manifest_complete_passes_after_escaped_residue_sync(self) -> None:
        repo = Repo(self.root)
        pack.init_repo(self.root)
        self.seed_contract_exclude()
        pack.sync_repo(self.root)
        self.assertEqual(repo_check(repo, "manifest_complete"), [])


class RobustnessCoverageTest(BaseCase):
    """防呆验收场景登记检查（规范：docs/guides/product-robustness.md §9）。"""

    REGISTRY = robustness_coverage.REGISTRY_PATH

    def _text(self) -> str:
        self.clean_repo()
        return (self.root / self.REGISTRY).read_text(encoding="utf-8")

    def _write(self, text: str) -> Repo:
        (self.root / self.REGISTRY).write_text(text, encoding="utf-8")
        return Repo(self.root)

    def _row_with(
        self,
        text: str,
        dim_id: str,
        *,
        entry: str | None = None,
        status: str | None = None,
        note: str | None = None,
    ) -> str:
        """改写某维度行的验收测试入口、状态与说明三列。"""
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if not line.startswith(f"| {dim_id} |"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if entry is not None:
                cells[5] = entry
            if status is not None:
                cells[6] = status
            if note is not None:
                cells[7] = note
            lines[index] = "| " + " | ".join(cells) + " |"
            return "\n".join(lines) + "\n"
        raise AssertionError(f"登记表中没有 {dim_id} 行")

    def test_clean_registry_passes(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "robustness_coverage"), [])

    def test_missing_registry_only_fails_on_final_verify(self) -> None:
        """骨架归 owner 所有：存量仓补入前不应阻断无关提交。"""
        repo = self.clean_repo()
        (self.root / self.REGISTRY).unlink()
        self.assertEqual(repo_check(repo, "robustness_coverage", staged=[]), [])
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any(self.REGISTRY in message for message in failures), failures)

    def test_missing_dimension_row_fails(self) -> None:
        text = self._text()
        trimmed = "\n".join(
            line for line in text.splitlines() if not line.startswith("| R10 |")
        )
        repo = self._write(trimmed + "\n")
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any("R10" in message for message in failures), failures)

    def test_duplicate_dimension_id_fails(self) -> None:
        text = self._text()
        lines = text.splitlines()
        first = next(line for line in lines if line.startswith("| R1 |"))
        end = lines.index(robustness_coverage.END_MARKER)
        lines.insert(end, first)
        repo = self._write("\n".join(lines) + "\n")
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any("重复" in message for message in failures), failures)

    def test_illegal_status_fails(self) -> None:
        text = self._row_with(self._text(), "R1", status="已完成")
        repo = self._write(text)
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any("非法" in message for message in failures), failures)

    def test_covered_with_existing_entry_passes(self) -> None:
        self.clean_repo()
        sample = self.root / "tests" / "test_sample.py"
        sample.write_text("def test_input():\n    pass\n", encoding="utf-8")
        text = self._row_with(
            self._text(),
            "R1",
            entry="tests/test_sample.py::test_input",
            status="已覆盖",
        )
        repo = self._write(text)
        self.assertEqual(repo_check(repo, "robustness_coverage"), [])

    def test_covered_with_missing_entry_fails(self) -> None:
        text = self._row_with(
            self._text(), "R1", entry="tests/test_absent.py", status="已覆盖"
        )
        repo = self._write(text)
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any("不存在" in message for message in failures), failures)

    def test_not_applicable_requires_reason(self) -> None:
        text = self._row_with(self._text(), "R1", status="不适用", note="-")
        repo = self._write(text)
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any("理由" in message for message in failures), failures)

    def test_not_applicable_rejects_entry(self) -> None:
        text = self._row_with(
            self._text(),
            "R1",
            entry="tests/test_sample.py",
            status="不适用",
            note="本仓无对外输入接口",
        )
        repo = self._write(text)
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any("矛盾" in message for message in failures), failures)

    def test_not_applicable_with_reason_passes(self) -> None:
        text = self._row_with(
            self._text(), "R1", status="不适用", note="本仓无对外输入接口"
        )
        repo = self._write(text)
        self.assertEqual(repo_check(repo, "robustness_coverage"), [])

    def test_marker_block_required(self) -> None:
        text = self._text()
        lines = [
            line
            for line in text.splitlines()
            if line.strip()
            not in (robustness_coverage.BEGIN_MARKER, robustness_coverage.END_MARKER)
        ]
        repo = self._write("\n".join(lines) + "\n")
        failures = repo_check(repo, "robustness_coverage")
        self.assertTrue(any("标记块" in message for message in failures), failures)

    def test_english_registry_passes_with_english_config(self) -> None:
        repo = self.clean_repo()
        (self.root / self.REGISTRY).write_text(
            scaffold.template_for(self.REGISTRY, "en"), encoding="utf-8"
        )
        config = Config(language="en")
        self.assertEqual(
            repo_check(Repo(self.root), "robustness_coverage", config=config), []
        )


class BrowserDialogsTest(BaseCase):
    """原生弹窗扫描（规范：docs/guides/frontend-interaction.md §2/§12）。"""

    def _write_source(self, relative: str, body: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def test_clean_repo_passes(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "browser_dialogs"), [])

    def test_native_dialog_calls_fail(self) -> None:
        repo = self.clean_repo()
        self._write_source(
            "web/src/dialog.ts", "window.alert('a')\nconfirm('b')\nprompt('c')\n"
        )
        failures = repo_check(repo, "browser_dialogs")
        self.assertEqual(len(failures), 3)
        self.assertTrue(all("FRONTEND_INTERACTION" in item for item in failures))

    def test_member_and_named_calls_pass(self) -> None:
        repo = self.clean_repo()
        self._write_source(
            "web/src/ok.ts", "toast.confirm('a')\nthis.alert('b')\nmyPrompt('c')\n"
        )
        self.assertEqual(repo_check(repo, "browser_dialogs"), [])

    def test_dialog_name_inside_string_is_ignored(self) -> None:
        repo = self.clean_repo()
        self._write_source("web/src/copy.ts", "const tip = \"window.alert('a')\"\n")
        self.assertEqual(repo_check(repo, "browser_dialogs"), [])

    def test_test_directories_are_exempt(self) -> None:
        repo = self.clean_repo()
        self._write_source("tests/support/dialog.ts", "window.alert('a')\n")
        self.assertEqual(repo_check(repo, "browser_dialogs"), [])

    def test_allow_marker_exempts_line(self) -> None:
        repo = self.clean_repo()
        self._write_source(
            "web/src/legacy.ts",
            "window.alert('a') // canonwrit-allow-dialog 理由见 docs/tech/architecture.md\n",
        )
        self.assertEqual(repo_check(repo, "browser_dialogs"), [])

    def test_excluded_prefix_is_skipped(self) -> None:
        repo = self.clean_repo()
        self._write_source("web/src/dialog.ts", "window.alert('a')\n")
        config = Config(excluded_prefixes=("web/",))
        self.assertEqual(repo_check(repo, "browser_dialogs", config=config), [])

    def test_staged_scan_only_covers_staged_files(self) -> None:
        repo = self.clean_repo()
        self._write_source("web/src/dialog.ts", "window.alert('a')\n")
        self.assertEqual(
            repo_check(repo, "browser_dialogs", staged=["src/service.py"]), []
        )
        self.assertEqual(
            len(repo_check(repo, "browser_dialogs", staged=["web/src/dialog.ts"])), 1
        )


class ScaffoldTemplateConsistencyTest(unittest.TestCase):
    """骨架模板、内置常量与检查器口径的一致性（守护下发内容不漂移）。"""

    PLATFORM_ROOT = Path(__file__).resolve().parents[1]

    def _template(self, language: str, relative: str) -> str:
        path = self.PLATFORM_ROOT / "policy" / "scaffold" / language / relative
        self.assertTrue(path.is_file(), path)
        return path.read_text(encoding="utf-8")

    def test_zh_template_files_match_builtin_constants(self) -> None:
        for relative, expected in scaffold.TEMPLATES.items():
            self.assertEqual(self._template("zh", relative), expected, relative)

    def test_en_template_files_exist_for_every_scaffold(self) -> None:
        for relative in scaffold.TEMPLATES:
            self._template("en", relative)

    def test_manifest_scaffolds_match_template_catalog(self) -> None:
        self.assertEqual(set(pack.scaffold_paths()), set(scaffold.TEMPLATES))

    def test_registry_template_matches_dimension_table(self) -> None:
        for language in ("zh", "en"):
            text = self._template(language, "tests/acceptance/robustness.md")
            vocab = robustness_coverage.VOCABULARY[language]
            for dim in robustness_coverage.DIMENSIONS:
                name = getattr(dim, language)
                batch = vocab.batches[dim.batch - 1]
                self.assertIn(f"| {dim.id} | {name} | {batch} |", text, f"{language} {dim.id}")

    def test_guides_index_lists_product_robustness(self) -> None:
        for language in ("zh", "en"):
            text = self._template(language, "docs/guides/README.md")
            self.assertIn("product-robustness.md", text, language)


def repo_check(
    repo: Repo,
    name: str,
    *,
    staged: list[str] | None = None,
    config: Config | None = None,
) -> list[str]:
    from governance_lib.checks import CHECK_REGISTRY, CheckContext

    check = next(item for item in CHECK_REGISTRY if item.name == name)
    context = CheckContext(repo=repo, config=config or Config(), staged=staged)
    failures: list[str] = []
    check.run(context, failures)
    return failures


class IntegrationBranchConfigTest(unittest.TestCase):
    """集成分支名由 canonwrit.toml 的 branches_integration 声明（ADR-0015 修订）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_default_is_dev(self) -> None:
        self.assertEqual(Config().branches_integration, "dev")

    def test_declared_branch_loaded(self) -> None:
        (self.root / "canonwrit.toml").write_text(
            'branches_integration = "mainline"\n', encoding="utf-8"
        )
        self.assertEqual(load_config(self.root).branches_integration, "mainline")

    def test_invalid_branch_rejected(self) -> None:
        for raw in ("", "  ", "my branch", "-x", "a..b", "/lead", "trail/"):
            (self.root / "canonwrit.toml").write_text(
                f'branches_integration = "{raw}"\n', encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "branches_integration"):
                load_config(self.root)

    def test_config_draft_carries_key(self) -> None:
        self.assertIn('branches_integration = "dev"', pack.config_draft("demo", "zh"))


if __name__ == "__main__":
    unittest.main()
