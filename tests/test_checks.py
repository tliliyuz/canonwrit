"""治理门禁验收测试（规格：docs/plans/P1-skeleton-spec.md）。

测试只通过公开接口驱动检查器：`Repo` + `Config` + 各 check 模块与 runner。
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.fixtures import build_clean, build_violating

from governance_lib import pack
from governance_lib.cli import main as cli_main
from governance_lib.config import Config, load_config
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
            self.clean_repo(), staged=["docs/guides/DEVELOPMENT.md"], quiet=True
        )
        self.assertEqual(exit_code, 0)

    def test_violating_repo_staged_fast_fails(self) -> None:
        exit_code = staged_fast(
            self.violating_repo(), staged=["docs/guides/DEVELOPMENT.md"], quiet=True
        )
        self.assertEqual(exit_code, 1)

    def test_clean_repo_verify_passes(self) -> None:
        self.assertEqual(verify(self.clean_repo(), quiet=True), 0)

    def test_violating_repo_verify_fails(self) -> None:
        self.assertEqual(verify(self.violating_repo(), quiet=True), 1)

    def test_authority_doc_missing_metadata_fails(self) -> None:
        repo = self.clean_repo()
        (self.root / "docs/guides/DEVELOPMENT.md").write_text(
            "# 开发指南\n\n## 1. 入门\n\n内容。\n", encoding="utf-8"
        )
        config = Config(authority_docs=("docs/guides/DEVELOPMENT.md",))
        exit_code = verify(repo, config=config, quiet=True)
        self.assertEqual(exit_code, 1)

    def test_disabled_check_is_skipped(self) -> None:
        config = Config(authority_docs=("docs/guides/DEVELOPMENT.md",), disabled_checks=("document_ownership",))
        exit_code = verify(self.clean_repo(), config=config, quiet=True)
        self.assertEqual(exit_code, 0)


class EntrypointsTest(BaseCase):
    def test_divergent_entrypoints_fail(self) -> None:
        repo = self.violating_repo()
        failures = repo_check(repo, "entrypoints")
        self.assertTrue(any("逐字节一致" in message for message in failures))

    def test_clean_entrypoints_pass(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "entrypoints"), [])


class ContractPackTest(BaseCase):
    """初始化与同步（规格：docs/plans/P3-init-packaging-spec.md）。"""

    def test_init_packages_empty_repo(self) -> None:
        pack.init_repo(self.root)
        self.assertTrue((self.root / "governance.toml").is_file())
        doc = self.root / pack.CONTRACT_DOC
        self.assertEqual(doc.read_text(encoding="utf-8"), pack.contract_doc_text())
        for name in pack.ENTRYPOINTS:
            text = (self.root / name).read_text(encoding="utf-8")
            self.assertIn(pack.CONTRACT_BEGIN, text)
            self.assertIn(pack.CONTRACT_END, text)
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
        self.assertEqual(text.count("<!-- governance:contract begin -->"), 1)
        self.assertEqual(
            (self.root / "AGENTS.md").read_bytes(),
            (self.root / "CLAUDE.md").read_bytes(),
        )

    def test_sync_repairs_drift(self) -> None:
        pack.init_repo(self.root)
        for name in pack.ENTRYPOINTS:
            path = self.root / name
            path.write_text(
                path.read_text(encoding="utf-8").replace("通用治理规范", "本仓自定义规范"),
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
            self.assertIn("<!-- governance:contract begin -->", text)
            self.assertNotIn("本仓自定义规范", text)

    def test_sync_requires_init(self) -> None:
        with self.assertRaises(RuntimeError):
            pack.sync_repo(self.root)

    def test_sync_rejects_dangling_block(self) -> None:
        pack.init_repo(self.root)
        target = self.root / "AGENTS.md"
        broken = target.read_text(encoding="utf-8").replace(pack.CONTRACT_END, "")
        target.write_text(broken, encoding="utf-8")
        with self.assertRaises(ValueError):
            pack.sync_repo(self.root)
        self.assertEqual(target.read_text(encoding="utf-8"), broken)

    def test_sync_leaves_config_and_surrounding_content(self) -> None:
        pack.init_repo(self.root)
        config = self.root / "governance.toml"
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
            self.assertIn("governance:sdd begin", text)
            self.assertNotIn("本地契约：", text)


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
        failures = repo_check(repo, "contract_pack")
        self.assertTrue(any("缺少治理主题块" in message for message in failures))

    def test_stale_block_fails(self) -> None:
        repo = self.packaged_repo()
        for name in pack.ENTRYPOINTS:
            path = self.root / name
            path.write_text(
                path.read_text(encoding="utf-8").replace("通用治理规范", "本地规范"),
                encoding="utf-8",
            )
        failures = repo_check(repo, "contract_pack")
        self.assertTrue(any("不一致" in message for message in failures))

    def test_dangling_block_fails(self) -> None:
        repo = self.packaged_repo()
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace(pack.CONTRACT_END, ""),
            encoding="utf-8",
        )
        failures = repo_check(repo, "contract_pack")
        self.assertTrue(any("结束标记" in message for message in failures))


class CliPackagingTest(BaseCase):
    def test_init_command_packages(self) -> None:
        self.assertEqual(cli_main(["--repo", str(self.root), "init"]), 0)
        self.assertTrue((self.root / "governance.toml").is_file())
        self.assertTrue((self.root / pack.CONTRACT_DOC).is_file())

    def test_sync_command_requires_init(self) -> None:
        self.assertEqual(cli_main(["--repo", str(self.root), "sync"]), 1)

    def test_sync_command_after_init(self) -> None:
        pack.init_repo(self.root)
        self.assertEqual(cli_main(["--repo", str(self.root), "sync"]), 0)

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

    def test_invalid_status_fails(self) -> None:
        repo = self.clean_repo()
        adr = repo.root / "docs" / "decisions" / "ADR-0001-governance-baseline.md"
        adr.write_text(
            "# ADR-0001：治理基线\n\n## 元数据\n\n| 状态 | pending |\n", encoding="utf-8"
        )
        failures = repo_check(repo, "adr")
        self.assertTrue(any("不合法" in message for message in failures))

    def test_duplicate_number_fails(self) -> None:
        repo = self.clean_repo()
        decisions = repo.root / "docs" / "decisions"
        (decisions / "ADR-0001-second.md").write_text(
            "# ADR-0001：重复\n\n| 状态 | accepted |\n", encoding="utf-8"
        )
        failures = repo_check(repo, "adr")
        self.assertTrue(any("重复使用" in message for message in failures))


class DocumentFormatTest(BaseCase):
    def test_control_character_fails(self) -> None:
        repo = self.violating_repo()
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("控制字符" in message for message in failures))

    def test_clean_document_passes(self) -> None:
        self.assertEqual(repo_check(self.clean_repo(), "document_format"), [])

    def test_two_h1_fails(self) -> None:
        repo = self.clean_repo()
        doc = repo.root / "docs" / "guides" / "DEVELOPMENT.md"
        doc.write_text("# 一\n\n# 二\n", encoding="utf-8")
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("H1" in message for message in failures))

    def test_broken_link_fails(self) -> None:
        repo = self.clean_repo()
        doc = repo.root / "docs" / "guides" / "DEVELOPMENT.md"
        doc.write_text("# 开发指南\n\n见 [不存在](missing.md)。\n", encoding="utf-8")
        failures = repo_check(repo, "document_format")
        self.assertTrue(any("不存在的相对路径" in message for message in failures))


class DocumentOwnershipTest(BaseCase):
    def test_secret_value_fails(self) -> None:
        repo = self.clean_repo()
        doc = repo.root / "docs" / "guides" / "DEVELOPMENT.md"
        doc.write_text(
            "# 开发指南\n\n## 1. 入门\n\npassword: hunter2secret\n", encoding="utf-8"
        )
        failures = repo_check(
            repo, "document_ownership", staged=["docs/guides/DEVELOPMENT.md"]
        )
        self.assertTrue(any("密钥" in message for message in failures))

    def test_missing_metadata_fails(self) -> None:
        repo = self.clean_repo()
        (self.root / "docs/guides/DEVELOPMENT.md").write_text(
            "# 开发指南\n\n## 1. 入门\n\n内容。\n", encoding="utf-8"
        )
        config = Config(authority_docs=("docs/guides/DEVELOPMENT.md",))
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
        (repo.root / "docs" / "tech" / "ENVIRONMENT.md").unlink()
        self.assertEqual(repo_check(repo, "env_keys"), [])

    def test_one_side_absent_fails(self) -> None:
        repo = self.clean_repo()
        (repo.root / ".env.example").unlink()
        failures = repo_check(repo, "env_keys")
        self.assertTrue(any("不存在" in message for message in failures))


class AtomicLayersTest(BaseCase):
    def test_single_layer_passes(self) -> None:
        failures = repo_check(
            self.clean_repo(), "atomic_layers", staged=["docs/guides/DEVELOPMENT.md"]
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
                staged=["docs/guides/DEVELOPMENT.md"],
                config=self.enabled(),
            ),
            [],
        )
        failures = repo_check(
            repo, "time_conventions", staged=["src/bad.py"], config=self.enabled()
        )
        self.assertTrue(failures)

    def test_repo_config_loads_time_section(self) -> None:
        (self.root / "governance.toml").write_text(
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
    """init 骨架（规格：docs/plans/P4-init-scaffold-spec.md §3.1/§4）。"""

    def test_init_empty_repo_then_verify_passes(self) -> None:
        pack.init_repo(self.root)
        self.assertEqual(verify(Repo(self.root), quiet=True), 0)

    def test_init_scaffolds_minimal_docs(self) -> None:
        pack.init_repo(self.root)
        for relative in (
            "docs/decisions/README.md",
            "docs/decisions/ADR-0001-governance-baseline.md",
            "docs/guides/DEVELOPMENT.md",
            "docs/architecture.md",
            "docs/CHANGELOG.md",
            ".pre-commit-config.yaml",
            ".claude/hooks/guard-git-write.py",
            ".claude/settings.json",
        ):
            self.assertTrue((self.root / relative).is_file(), relative)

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
        dev = self.root / "docs/guides/DEVELOPMENT.md"
        dev.write_text("# 开发指南\n\n本仓自定义内容。\n", encoding="utf-8")
        pack.sync_repo(self.root)
        self.assertEqual(
            dev.read_text(encoding="utf-8"), "# 开发指南\n\n本仓自定义内容。\n"
        )  # sync 不触碰骨架文档：owner 改写保留


class ManagedBlocksTest(BaseCase):
    """主题受管块（规格：docs/plans/P4-init-scaffold-spec.md §3.2/§4）。"""

    def test_init_installs_all_topics(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for topic in pack.ENTRY_TOPICS:
            self.assertIn(f"<!-- governance:{topic} begin -->", text)
            self.assertIn(f"<!-- governance:{topic} end -->", text)
        self.assertEqual(
            (self.root / "AGENTS.md").read_bytes(),
            (self.root / "CLAUDE.md").read_bytes(),
        )

    def test_blocks_render_from_l0(self) -> None:
        source = pack.L0_PATH.read_text(encoding="utf-8")
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for line in source.split("\n"):
            if line.startswith("## "):
                continue
            body = line.strip()
            if body and body in text:
                break
        else:
            self.fail("主题块内容没有来自 L0 渲染的痕迹")

    def test_stale_topic_block_fails_check(self) -> None:
        pack.init_repo(self.root)
        path = self.root / "AGENTS.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("第一性原理", "本地改写"), encoding="utf-8"
        )
        failures = repo_check(Repo(self.root), "contract_pack")
        self.assertTrue(any("attribution" in message for message in failures))

    def test_dangling_topic_block_fails_sync(self) -> None:
        pack.init_repo(self.root)
        target = self.root / "AGENTS.md"
        broken = target.read_text(encoding="utf-8").replace("governance:intent end", "")
        target.write_text(broken, encoding="utf-8")
        with self.assertRaises(ValueError):
            pack.sync_repo(self.root)
        self.assertEqual(target.read_text(encoding="utf-8"), broken)


class FullRulesEntryTest(BaseCase):
    """入口承载全部 L0 章节（规格：docs/plans/P5-full-generic-rules-spec.md §3.1/§4）。"""

    def test_entry_covers_every_l0_section(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        sections = [line for line in pack.L0_PATH.read_text(encoding="utf-8").split("\n") if line.startswith("## ")]
        self.assertGreaterEqual(len(sections), 15, sections)
        for topic in pack.ENTRY_TOPICS:
            self.assertEqual(
                pack.block_state(text, topic, pack.render_block(topic)),
                "ok",
                f"入口主题块 {topic} 缺失或未按 L0 渲染",
            )

    def test_entry_blocks_carry_full_l0_text(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for marker in ("ADR 检查与裁决", "为什么会出现", "先判断意图", "分支与 worktree",
                       "权威文档矩阵", "验收环境与资源"):
            self.assertIn(marker, text)

    def test_entry_has_owner_section(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("本仓专属", text)


class ReviewCommandTest(BaseCase):
    """审查命令受管（规格：docs/plans/P5-full-generic-rules-spec.md §3.3/§4）。"""

    def test_init_generates_review_command(self) -> None:
        pack.init_repo(self.root)
        path = self.root / pack.REVIEW_DOC
        self.assertTrue(path.is_file(), pack.REVIEW_DOC)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(
            pack.block_state(text, "review", pack.render_block("review")), "ok"
        )
        self.assertIn("本仓专属检查项", text)
        self.assertIn("不自行改设计迁就代码", text)

    def test_review_block_drift_fails(self) -> None:
        pack.init_repo(self.root)
        path = self.root / pack.REVIEW_DOC
        path.write_text(
            path.read_text(encoding="utf-8").replace("阻断 / 严重 / 建议", "阻断/建议"),
            encoding="utf-8",
        )
        failures = repo_check(Repo(self.root), "contract_pack")
        self.assertTrue(any("review" in message for message in failures))

    def test_sync_preserves_review_owner_content(self) -> None:
        pack.init_repo(self.root)
        path = self.root / pack.REVIEW_DOC
        owner = "\n## 本仓模块\n\n| 路径 | 模块 |\n|---|---|\n| app/ | 服务 |\n"
        path.write_text(path.read_text(encoding="utf-8") + owner, encoding="utf-8")
        pack.sync_repo(self.root)
        text = path.read_text(encoding="utf-8")
        self.assertIn("| app/ | 服务 |", text)

    def test_missing_review_command_is_not_an_error(self) -> None:
        pack.init_repo(self.root)
        (self.root / pack.REVIEW_DOC).unlink()
        self.assertEqual(repo_check(Repo(self.root), "contract_pack"), [])


class HookWiringTest(BaseCase):
    """hook_wiring 检查（规格：docs/plans/P4-init-scaffold-spec.md §3.4/§4）。"""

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


class GuardHookManagedTest(BaseCase):
    """guard 钩子托管（规格：docs/plans/P4-init-scaffold-spec.md §3.1/§4）。"""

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
    """初始化产物修复（规格：docs/plans/P5-full-generic-rules-spec.md §3.4/§4）。"""

    def test_config_backfills_repo_name(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "governance.toml").read_text(encoding="utf-8")
        expected = f'name = {json.dumps(self.root.name, ensure_ascii=False)}'
        self.assertIn(expected, text)
        self.assertNotIn('name = "example"', text)

    def test_config_declares_hook_wiring(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "governance.toml").read_text(encoding="utf-8")
        self.assertIn("hook_wiring = true", text)

    def test_generated_config_is_not_a_copy_instruction(self) -> None:
        pack.init_repo(self.root)
        text = (self.root / "governance.toml").read_text(encoding="utf-8")
        self.assertNotIn("复制为 governance.toml", text)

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
        with contextlib.redirect_stdout(output):
            self.assertEqual(cli_main(["--repo", str(self.root), "init"]), 0)
        emitted = output.getvalue()
        self.assertNotIn("把 `governance hooks` 的输出", emitted)
        self.assertIn("pre-commit install", emitted)
        self.assertIn("--hook-type pre-push", emitted)


class GuardHookBehaviorTest(BaseCase):
    """guard 钩子裁决（规格：docs/plans/P5-full-generic-rules-spec.md §3.4/§4 AC-7）。"""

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

    def test_remote_push_asks(self) -> None:
        self.assertIn('"ask"', self.run_hook("git push origin dev"))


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


if __name__ == "__main__":
    unittest.main()