"""治理门禁验收测试（规格：docs/plans/P1-skeleton-spec.md）。

测试只通过公开接口驱动检查器：`Repo` + `Config` + 各 check 模块与 runner。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures import build_clean, build_violating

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
        config = Config(authority_docs=("docs/guides/DEVELOPMENT.md",))
        exit_code = verify(self.clean_repo(), config=config, quiet=True)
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
        config = Config(authority_docs=("docs/guides/DEVELOPMENT.md",))
        repo = self.clean_repo()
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