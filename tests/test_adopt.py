"""adopt 存量仓接入自动化验收测试。"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from governance_lib import pack
from governance_lib.adopt import adopt_repo
from governance_lib.cli import main as cli_main

LEGACY_AGENTS = """# 旧仓 Agent 指南

本文件是 Agent 的入口索引：只保留核心规范、硬性约束和权威文档矩阵。

## 1. 核心规范

- 任何业务行为先有可审查的规范，再由测试转成可验收条件，最后才写实现。
- 修改任何 Markdown 前完整阅读 DOCUMENT_FORMAT 与 DOCUMENT_GOVERNANCE。

## 2. 硬性约束

- Git 本地写操作一律直接执行，仅远端操作需要明确授权。
- 评测执行面默认离线：用例与夹具一律走 Fake，禁止真实外部副作用。
- 指标口径以指标注册表为唯一权威。

## 3. 权威文档矩阵

| 主题 | 唯一权威来源 |
|---|---|
| 环境变量 | `docs/tech/environment.md` |
"""

LEGACY_PRE_COMMIT = """repos:
  - repo: local
    hooks:
      - id: document-format
        name: 文档格式检查
        entry: python scripts/check_document_format.py --staged
        language: system
        pass_filenames: false
      - id: commit-message
        name: 提交信息检查
        entry: python scripts/check_commit_message.py
        language: system
        stages: [commit-msg]
      - id: no-sync-io
        name: 禁止同步 I/O
        entry: python scripts/check_async_io.py
        language: system
        pass_filenames: false
        files: '^src/'
"""


def _write_legacy_repo(root: Path) -> None:
    """构造 eval 形态的存量仓：旧入口、旧钩子、重号 ADR、worktree 与 out 目录。"""
    (root / "AGENTS.md").write_text(LEGACY_AGENTS, encoding="utf-8")
    (root / "CLAUDE.md").write_text(LEGACY_AGENTS, encoding="utf-8")
    (root / ".pre-commit-config.yaml").write_text(LEGACY_PRE_COMMIT, encoding="utf-8")
    decisions = root / "docs" / "decisions"
    decisions.mkdir(parents=True, exist_ok=True)
    (root / "docs" / "tech").mkdir(parents=True, exist_ok=True)
    (decisions / "adr-0001-existing-decision.md").write_text(
        "# ADR-0001 — 存量决策\n\n## 决策\n\n已有取舍。\n", encoding="utf-8"
    )
    (root / "docs" / "tech" / "environment.md").write_text(
        "# ENVIRONMENT\n\n| 适用范围 | 键 |\n| 不负责 | 值 |\n\n## 1. 键清单\n",
        encoding="utf-8",
    )
    (root / ".env.example").write_text("KEY=\n", encoding="utf-8")
    (root / "docs" / "guides").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "guides" / "development.md").write_text(
        "# DEVELOPMENT\n\n| 适用范围 | 流程 |\n| 不负责 | 行为 |\n\n## 1. 入门\n",
        encoding="utf-8",
    )
    (root / ".claude" / "worktree" / "demo" / "docs").mkdir(parents=True, exist_ok=True)
    (root / ".claude" / "worktree" / "demo" / "docs" / "changelog.md").write_text(
        "# CHANGELOG\n\n- 通过 passed 2026-01-01\n", encoding="utf-8"
    )
    (root / "out").mkdir(parents=True, exist_ok=True)
    (root / "out" / "notes.md").write_text("# notes\n", encoding="utf-8")


class AdoptTest(unittest.TestCase):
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

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "repo"
        self.root.mkdir()
        _write_legacy_repo(self.root)

    def adopt_with_approvals(self) -> list[str]:
        approvals = tuple(sorted(pack.pending_authority_docs(self.root, "zh")))
        return adopt_repo(self.root, approve_doc=approvals)

    def approval_args(self) -> list[str]:
        args: list[str] = []
        for path in sorted(pack.pending_authority_docs(self.root, "zh")):
            args.extend(["--approve-doc", path])
        return args

    def test_init_cli_without_approval_refuses_authority_docs(self) -> None:
        pending = pack.pending_authority_docs(self.root, "zh")
        self.assertIn("docs/guides/sdd.md", pending)
        self.assertIn("tests/acceptance/robustness.md", pending)
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = cli_main(["init", "--repo", str(self.root)])
        self.assertEqual(code, 1)
        self.assertTrue((self.root / "canonwrit.toml").exists())
        for path in pending:
            self.assertFalse((self.root / path).exists(), path)
        self.assertIn("未经负责人批准", output.getvalue())

    def test_init_plan_writes_nothing(self) -> None:
        before = {path.relative_to(self.root) for path in self.root.rglob("*")}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = cli_main(["init", "--repo", str(self.root), "--plan"])
        self.assertEqual(code, 0)
        after = {path.relative_to(self.root) for path in self.root.rglob("*")}
        self.assertEqual(before, after)
        self.assertIn("docs/guides/sdd.md", output.getvalue())

    def test_adopt_plan_writes_nothing(self) -> None:
        before = {path.relative_to(self.root) for path in self.root.rglob("*")}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = cli_main(["adopt", "--repo", str(self.root), "--plan"])
        self.assertEqual(code, 0)
        after = {path.relative_to(self.root) for path in self.root.rglob("*")}
        self.assertEqual(before, after)
        self.assertIn("docs/guides/sdd.md", output.getvalue())

    def test_init_creates_only_approved_document(self) -> None:
        pending = pack.pending_authority_docs(self.root, "zh")
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = cli_main(
                [
                    "init",
                    "--repo",
                    str(self.root),
                    "--approve-doc",
                    "docs/guides/sdd.md",
                ]
            )
        self.assertEqual(code, 1)
        self.assertTrue((self.root / "docs" / "guides" / "sdd.md").exists())
        for path in pending - {"docs/guides/sdd.md"}:
            self.assertFalse((self.root / path).exists(), path)

    def test_adopt_cli_with_all_approvals_creates_all_documents(self) -> None:
        pending = pack.pending_authority_docs(self.root, "zh")
        self.assertTrue(pending)
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = cli_main(["adopt", "--repo", str(self.root), *self.approval_args()])
        self.assertEqual(code, 0, output.getvalue())
        for path in pending:
            self.assertTrue((self.root / path).exists(), path)

    def test_new_config_registers_exactly_created_authority_docs(self) -> None:
        pending = pack.pending_authority_docs(self.root, "zh")
        approved = {"docs/guides/sdd.md", "tests/acceptance/robustness.md"}
        self.assertTrue(approved <= pending)
        actions = adopt_repo(self.root, approve_doc=tuple(sorted(approved)))
        self.assertTrue(any("未经负责人批准" in action for action in actions))
        data = tomllib.loads((self.root / "canonwrit.toml").read_text(encoding="utf-8"))
        self.assertEqual(set(data["authority_docs"]), approved)

    def test_init_approval_accepts_windows_separator(self) -> None:
        pack.init_repo(self.root, "zh", approve_doc=(r"docs\guides\sdd.md",))
        self.assertTrue((self.root / "docs" / "guides" / "sdd.md").exists())

    def test_sync_does_not_recreate_unapproved_authority_document(self) -> None:
        pack.init_repo(self.root, "zh", approve_doc=("docs/guides/sdd.md",))
        data = tomllib.loads((self.root / "canonwrit.toml").read_text(encoding="utf-8"))
        unregistered = "docs/contracts/canonwrit-toml.md"
        self.assertNotIn(unregistered, data["authority_docs"])
        target = self.root / unregistered
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("临时删除样本\n", encoding="utf-8")
        target.unlink()
        actions = pack.sync_repo(self.root)
        self.assertFalse(target.exists())
        self.assertTrue(any(unregistered in action for action in actions))

    def test_adopt_creates_config_and_managed_docs(self) -> None:
        actions = self.adopt_with_approvals()
        self.assertTrue((self.root / "canonwrit.toml").exists())
        self.assertFalse((self.root / "governance.toml").exists())
        self.assertTrue((self.root / "docs" / "contracts" / "canonwrit-toml.md").exists())
        self.assertTrue((self.root / "docs" / "guides" / "sdd.md").exists())
        self.assertTrue(actions)

    def test_config_gets_repo_name_and_exclusions(self) -> None:
        self.adopt_with_approvals()
        data = tomllib.loads((self.root / "canonwrit.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["repo"]["name"], "repo")
        self.assertIn(".claude/worktree/", data["excluded_prefixes"])
        self.assertIn("out/", data["excluded_prefixes"])

    def test_pre_commit_merges_governance_hooks_and_removes_synonyms(self) -> None:
        self.adopt_with_approvals()
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertIn("governance-commit-msg", text)
        self.assertIn("governance-staged-fast", text)
        self.assertIn("governance-verify", text)
        self.assertNotIn("check_document_format.py", text)
        self.assertNotIn("check_commit_message.py", text)
        # 未登记为退役的业务钩子保留
        self.assertIn("check_async_io.py", text)

    def test_retires_superseded_script_and_hook(self) -> None:
        script = self.root / "scripts" / "check_document_format.py"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text("# 旧文档格式检查\n", encoding="utf-8")
        self.adopt_with_approvals()
        self.assertFalse(script.exists())
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertNotIn("check_document_format.py", text)

    def test_eof_fixer_gets_managed_exclude(self) -> None:
        (self.root / ".pre-commit-config.yaml").write_text(
            LEGACY_PRE_COMMIT
            + """
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: end-of-file-fixer
""",
            encoding="utf-8",
        )
        self.adopt_with_approvals()
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertIn("guard-git-write", text)
        self.assertIn("canonwrit-toml", text)

    def test_eof_fixer_merges_missing_managed_paths(self) -> None:
        (self.root / ".pre-commit-config.yaml").write_text(
            LEGACY_PRE_COMMIT
            + """
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: end-of-file-fixer
        exclude: ^(docs/contracts/canonwrit-toml\\.md|vendor/(.*)\\.txt)$
""",
            encoding="utf-8",
        )
        self.adopt_with_approvals()
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        # 已有 exclude 只追加缺失的受管路径，owner 分支保留。
        self.assertIn("vendor/(.*)\\.txt", text)
        self.assertIn("guard-git-write", text)
        self.assertIn(r"docs/guides/worktree\.md", text)

    def test_ruff_hooks_get_hooks_dir_exclude(self) -> None:
        (self.root / ".pre-commit-config.yaml").write_text(
            LEGACY_PRE_COMMIT
            + """
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
""",
            encoding="utf-8",
        )
        self.adopt_with_approvals()
        text = (self.root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertEqual(text.count(r"exclude: ^\.claude/hooks/"), 2)

    def test_atomic_layers_gain_governance_layer(self) -> None:
        self.adopt_with_approvals()
        data = tomllib.loads((self.root / "canonwrit.toml").read_text(encoding="utf-8"))
        layers = {layer["name"] for layer in data["atomic"]["layer"]}
        self.assertIn("governance", layers)

    def test_entry_rebuilt_with_owner_section(self) -> None:
        self.adopt_with_approvals()
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("<!-- canonwrit:intro begin -->", text)
        self.assertIn("## 本仓专属", text)
        # 本仓特有内容保留
        self.assertIn("评测执行面默认离线", text)
        # 与平台重复的通用内容被去重（相似度 >= 阈值）
        self.assertNotIn("本文件是 Agent 的入口索引", text)
        self.assertEqual(
            (self.root / "AGENTS.md").read_text(encoding="utf-8"),
            (self.root / "CLAUDE.md").read_text(encoding="utf-8"),
        )
        # 候选清单文件落盘
        self.assertTrue((self.root / ".governance-adopt-candidates.txt").exists())

    def test_conflicting_baseline_adr_renumbered(self) -> None:
        decisions = self.root / "docs" / "decisions"
        existing = decisions / "adr-0001-existing-decision.md"
        custom_name = decisions / "Policy_Decision.MD"
        existing.rename(custom_name)
        self.adopt_with_approvals()
        decisions = self.root / "docs" / "decisions"
        self.assertFalse((decisions / "adr-0001-governance-baseline.md").exists())
        self.assertTrue((decisions / "adr-0002-governance-baseline.md").exists())
        text = (decisions / "adr-0002-governance-baseline.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# ADR-0002"))
        # 存量 ADR 未被动过
        self.assertTrue((decisions / "Policy_Decision.MD").exists())

    def test_entry_has_single_h1_and_no_owner_h2(self) -> None:
        self.adopt_with_approvals()
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        h1_lines = [line for line in text.splitlines() if line.startswith("# ")]
        self.assertEqual(len(h1_lines), 1)
        self.assertTrue(text.startswith("# Agent 指南"))
        owner = text.split("## 本仓专属", 1)[1]
        # 本仓专属内不得出现二级标题（受管块之外只允许本仓专属一个 H2）。
        self.assertNotIn("\n## ", owner)
        # 旧 H1 标题不得作为内容残留。
        self.assertNotIn("旧仓 Agent 指南", owner)

    def test_repo_name_from_worktree_gitfile(self) -> None:
        # adopt 按工作流在 worktree 中执行，仓名必须取主仓目录而非工作副本名。
        (self.root / ".git").write_text(
            "gitdir: C:/work/main-repo/.git/worktrees/demo\n", encoding="utf-8"
        )
        self.adopt_with_approvals()
        data = tomllib.loads((self.root / "canonwrit.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["repo"]["name"], "main-repo")

    def test_entry_dedups_list_items_individually(self) -> None:
        (self.root / "AGENTS.md").write_text(
            LEGACY_AGENTS.replace(
                "- 指标口径以指标注册表为唯一权威。",
                "- 指标口径以指标注册表为唯一权威。\n- 评测执行面默认离线：用例与夹具一律走 Fake。",
            ),
            encoding="utf-8",
        )
        self.adopt_with_approvals()
        owner = (self.root / "AGENTS.md").read_text(encoding="utf-8").split(
            "## 本仓专属", 1
        )[1]
        # 平台已覆盖的条目按行去重，本仓特有条目保留。
        self.assertNotIn("任何业务行为先有可审查的规范", owner)
        self.assertIn("评测执行面默认离线", owner)
        self.assertIn("指标口径以指标注册表为唯一权威", owner)

    def test_ts_monorepo_pack_detected(self) -> None:
        (self.root / "pnpm-workspace.yaml").write_text(
            "packages:\n  - 'apps/*'\n", encoding="utf-8"
        )
        (self.root / "packages").mkdir()
        self.adopt_with_approvals()
        data = tomllib.loads((self.root / "canonwrit.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["repo"]["pack"], "ts-monorepo")
        layers = [layer["name"] for layer in data["atomic"]["layer"]]
        self.assertIn("web", layers)
        self.assertIn("governance", layers)

    def test_over_budget_owner_content_reported(self) -> None:
        extra = "\n\n## 4. 本仓专属约束\n\n" + "\n".join(
            f"- 本仓唯一约束 {index}：不可被平台通用规范覆盖的内容。" for index in range(45)
        )
        for name in ("AGENTS.md", "CLAUDE.md"):
            (self.root / name).write_text(LEGACY_AGENTS + extra, encoding="utf-8")
        self.adopt_with_approvals()
        candidates = (self.root / ".governance-adopt-candidates.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("超过上限", candidates)

    def test_worktree_adopt_detects_main_repo_local_dirs(self) -> None:
        # adopt 在 worktree 中执行时，未跟踪的 .claude/worktree/ 与 out/ 只存在于主仓；
        # 排除前缀必须按主仓目录探测，否则 verify 会扫到其他 worktree 与本地产物。
        import shutil

        shutil.rmtree(self.root / ".claude" / "worktree")
        shutil.rmtree(self.root / "out")
        main = Path(self._tmp.name) / "main-repo"
        (main / ".git" / "worktrees" / "demo").mkdir(parents=True)
        (main / ".claude" / "worktree" / "other").mkdir(parents=True)
        (main / "out").mkdir()
        (self.root / ".git").write_text(
            f"gitdir: {main}/.git/worktrees/demo\n", encoding="utf-8"
        )
        self.assertFalse((self.root / ".claude" / "worktree").exists())
        self.assertFalse((self.root / "out").exists())
        self.adopt_with_approvals()
        data = tomllib.loads((self.root / "canonwrit.toml").read_text(encoding="utf-8"))
        self.assertIn(".claude/worktree/", data["excluded_prefixes"])
        self.assertIn("out/", data["excluded_prefixes"])

    def test_candidates_file_is_gitignored(self) -> None:
        self.adopt_with_approvals()
        self.assertTrue((self.root / ".governance-adopt-candidates.txt").exists())
        gitignore = (self.root / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".governance-adopt-candidates.txt", gitignore.splitlines())
        self.adopt_with_approvals()
        lines = (self.root / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines.count(".governance-adopt-candidates.txt"), 1)

    def test_manual_candidates_cover_authority_and_environment_boundaries(self) -> None:
        self.adopt_with_approvals()
        candidates = (self.root / ".governance-adopt-candidates.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("docs/guides/development.md", candidates)
        self.assertIn(".env.example", candidates)
        self.assertIn("docs/tech/environment.md", candidates)
        self.assertIn("人工", candidates)

    def test_conflicting_managed_authority_doc_is_preserved_for_manual_merge(self) -> None:
        path = self.root / "docs/guides/sdd.md"
        original = (
            "# 旧规范\n\n| 适用范围 | 本仓业务规则 |\n"
            "| 不负责 | 平台通用规则 |\n\n本仓专有裁决。\n"
        )
        path.write_text(original, encoding="utf-8")
        self.adopt_with_approvals()
        self.assertEqual(path.read_text(encoding="utf-8"), original)
        candidates = (self.root / ".governance-adopt-candidates.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("旧权威文档 docs/guides/sdd.md", candidates)
        self.assertIn("已保留原文件", candidates)

    def test_additional_project_guard_has_manual_acceptance_candidate(self) -> None:
        settings = self.root / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(
            json.dumps(
                {
                    "hooks": {
                        "PreToolUse": [
                            {
                                "matcher": "Bash|PowerShell",
                                "hooks": [
                                    {
                                        "type": "command",
                                        "command": "python .claude/hooks/project-policy.py",
                                    }
                                ],
                            }
                        ]
                    }
                }
            ),
            encoding="utf-8",
        )
        self.adopt_with_approvals()
        candidates = (self.root / ".governance-adopt-candidates.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("项目附加或无法判定的 PreToolUse guard", candidates)
        self.assertIn("是否误拦正常提交", candidates)
        self.assertIn("验收合回 dev", candidates)
        self.assertIn("worktree 移除与分支清理", candidates)

    def test_adopt_cli_reports_zero_local_hooks_and_install_verification_steps(self) -> None:
        subprocess.run(
            ["git", "init", "--quiet", str(self.root)],
            check=True,
            capture_output=True,
        )
        output = io.StringIO()
        with patch.dict(os.environ, self.CI_ENV_FALSE), contextlib.redirect_stdout(output):
            self.assertEqual(
                cli_main(["adopt", "--repo", str(self.root), *self.approval_args()]),
                0,
            )
        emitted = output.getvalue()
        self.assertIn("本机治理 Git 钩子未安装", emitted)
        self.assertIn("接入尚未确认生效", emitted)
        self.assertIn("pre-commit install --hook-type pre-commit", emitted)
        self.assertIn("--hook-type commit-msg --hook-type pre-push", emitted)
        self.assertIn("随后运行 `canonwrit verify`", emitted)
        hooks = self.root / ".git" / "hooks"
        for name in ("pre-commit", "commit-msg", "pre-push"):
            self.assertFalse((hooks / name).exists())

    def test_adopt_is_idempotent(self) -> None:
        self.adopt_with_approvals()
        snapshot = {
            path: path.read_text(encoding="utf-8")
            for path in sorted(self.root.rglob("*"))
            if path.is_file() and ".governance-adopt-candidates" not in path.name
        }
        self.adopt_with_approvals()
        for path, before in snapshot.items():
            self.assertEqual(before, path.read_text(encoding="utf-8"), path.name)


if __name__ == "__main__":
    unittest.main()
