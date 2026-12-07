"""语言变体分发验收测试（规格：ADR-0028 / docs/plans/spec/2026-12-03-language-variants-spec.md）。

覆盖语言解析、按语言渲染、清单双语源、`init`/`adopt` 的 `--lang`、`sync` 只读
声明、平台仓双语完备性与消费仓语言残留检测。只通过公开接口与检查器驱动。
"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from governance_lib import pack, scaffold
from governance_lib.checks import CHECK_REGISTRY, CheckContext
from governance_lib.checks import manifest_complete
from governance_lib.cli import main as cli_main
from governance_lib.config import Config, DocMatrixRow, load_config
from governance_lib.repo import Repo
from governance_lib.runner import verify


class BaseCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, relative: str, text: str, root: Path | None = None) -> Path:
        path = (root or self.root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    @contextlib.contextmanager
    def active_platform(self, root: Path):
        """把包级平台源切到临时平台检出，退出时恢复原检出。"""
        previous = pack.active_platform_root()
        pack.activate_platform_root(root)
        try:
            yield root
        finally:
            pack.activate_platform_root(previous)


class ConfigLanguageTest(BaseCase):
    """仓级 `language` 是语言唯一真源（ADR-0028 决策 4）。"""

    def test_default_language_is_zh(self) -> None:
        self.assertEqual(Config().language, "zh")

    def test_repo_declares_english(self) -> None:
        self.write("canonwrit.toml", 'language = "en"\n')
        self.assertEqual(load_config(self.root).language, "en")

    def test_unknown_language_rejected(self) -> None:
        self.write("canonwrit.toml", 'language = "fr"\n')
        with self.assertRaisesRegex(ValueError, "language"):
            load_config(self.root)

    def test_config_draft_carries_language(self) -> None:
        self.assertIn('language = "en"', pack.config_draft("demo", "en"))
        self.assertIn('language = "zh"', pack.config_draft("demo", "zh"))

    def test_verify_reports_invalid_config(self) -> None:
        self.write("canonwrit.toml", 'language = "fr"\n')
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = verify(Repo(self.root))
        self.assertEqual(exit_code, 1)
        self.assertIn("配置无法解析", stderr.getvalue())


class ManifestLanguageTest(BaseCase):
    """清单的 `sources` 映射与宿主语言化标题/职责（ADR-0028 决策 2）。"""

    MANIFEST = """\
[[entry]]
topic = "core"
sources = { zh = "policy/entry/zh/core.md", en = "policy/entry/en/core.md" }

[[entry]]
topic = "legacy"
source = "policy/entry/zh/legacy.md"

[[managed_doc]]
path = "docs/guides/X.md"
sources = { zh = "policy/docs/zh/X.md", en = "policy/docs/en/X.md" }

[[section]]
doc = "docs/guides/development.md"
topic = "verification"
sources = { zh = "policy/sections/zh/verification.md", en = "policy/sections/en/verification.md" }

[[host]]
path = ".claude/commands/backend-review.md"
topics = ["core"]
titles = { zh = "后端审查", en = "Backend review" }
intros = { zh = "职责说明", en = "Responsibilities" }
"""

    def test_sources_map_and_legacy_source(self) -> None:
        path = self.write("policy/manifest.toml", self.MANIFEST)
        manifest = pack.load_manifest(path)
        by_topic = {spec.topic: spec for spec in manifest.entries}
        self.assertEqual(
            set(by_topic["core"].sources.languages()), {"zh", "en"}
        )
        # 旧的单值 `source` 视为中文源，迁移窗口内保持可解析。
        self.assertEqual(by_topic["legacy"].sources.languages(), ("zh",))
        self.assertEqual(
            set(manifest.docs[0].sources.languages()), {"zh", "en"}
        )
        self.assertEqual(
            set(manifest.sections[0].sources.languages()), {"zh", "en"}
        )

    def test_host_locales_fall_back_to_zh(self) -> None:
        path = self.write("policy/manifest.toml", self.MANIFEST)
        host = pack.load_manifest(path).hosts[0]
        self.assertEqual(host.title_for("en"), "Backend review")
        self.assertEqual(host.intro_for("en"), "Responsibilities")
        self.assertEqual(host.title_for("fr"), "后端审查")

    def test_missing_language_source_reports_language(self) -> None:
        sources = pack.LocalizedSource({"zh": self.root / "a.md"})
        self.assertEqual(sources.languages(), ("zh",))
        with self.assertRaisesRegex(ValueError, "en"):
            sources.for_language("en")


class RenderLanguageTest(BaseCase):
    """入口主题与文档矩阵按 `Config.language` 渲染（ADR-0028 决策 2）。"""

    MANIFEST = """\
[[entry]]
topic = "core"
sources = { zh = "policy/entry/zh/core.md", en = "policy/entry/en/core.md" }

[[entry]]
topic = "doc-matrix"
sources = { zh = "policy/entry/zh/doc-matrix.md", en = "policy/entry/en/doc-matrix.md" }

[[host]]
path = "AGENTS.md"
topics = ["core", "doc-matrix"]

[[host]]
path = "CLAUDE.md"
topics = ["core", "doc-matrix"]
"""

    def build(self) -> Path:
        self.write("policy/manifest.toml", self.MANIFEST)
        self.write("policy/entry/zh/core.md", "## 1. 核心规范\n\n中文核心。")
        self.write("policy/entry/en/core.md", "## 1. Core rules\n\nEnglish core.")
        self.write(
            "policy/entry/zh/doc-matrix.md",
            "| 主题 | 唯一权威来源 |\n|---|---|\n| 核心 | `docs/core.md` |\n\n"
            f"{pack.DOC_MATRIX_OWNER_MARKER}\n",
        )
        self.write(
            "policy/entry/en/doc-matrix.md",
            "| Topic | Single source of truth |\n|---|---|\n"
            "| Core | `docs/core.md` |\n\n"
            f"{pack.DOC_MATRIX_OWNER_MARKER}\n",
        )
        return self.root

    def test_entry_block_follows_language(self) -> None:
        platform = self.build()
        with self.active_platform(platform):
            english = pack.render_block("core", Config(language="en"))
            chinese = pack.render_block("core")
        self.assertIn("English core.", english)
        self.assertNotIn("中文核心", english)
        self.assertIn("中文核心。", chinese)

    def test_doc_matrix_owner_section_follows_language(self) -> None:
        platform = self.build()
        rows = (DocMatrixRow("Topic A", "docs/a.md"),)
        with self.active_platform(platform):
            english = pack.render_block(
                "doc-matrix", Config(language="en", doc_matrix=rows)
            )
            chinese = pack.render_block(
                "doc-matrix", Config(language="zh", doc_matrix=rows)
            )
        self.assertIn("### Repository registrations", english)
        self.assertIn("| Topic | Single source of truth |", english)
        self.assertNotIn("### 本仓登记", english)
        self.assertIn("### 本仓登记", chinese)


class InitLanguageCliTest(BaseCase):
    """`init --lang` 定档语言；既有声明不得被静默切换（ADR-0028 决策 4）。"""

    def test_init_rejects_language_conflict(self) -> None:
        config = self.write("canonwrit.toml", 'language = "zh"\n')
        stored = config.read_text(encoding="utf-8")
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = cli_main(
                ["--repo", str(self.root), "init", "--lang", "en"]
            )
        self.assertEqual(exit_code, 1)
        output = stderr.getvalue()
        self.assertIn("已声明 language=zh", output)
        self.assertIn("--lang en", output)
        self.assertEqual(config.read_text(encoding="utf-8"), stored)
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_sync_rejects_language_argument(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = cli_main(
                ["--repo", str(self.root), "sync", "--lang", "en"]
            )
        self.assertEqual(exit_code, 2)
        self.assertIn("sync 不接受语言切换", stderr.getvalue())


class BilingualCompletenessTest(BaseCase):
    """平台仓要求双语齐备；消费仓只要求声明语言（ADR-0028 验收条件 3）。"""

    ZH_ONLY = """\
[[entry]]
topic = "core"
sources = { zh = "policy/entry/zh/core.md" }

[[host]]
path = ".claude/commands/backend-review.md"
topics = ["core"]
titles = { zh = "后端审查" }
intros = { zh = "职责说明" }
"""

    def test_platform_repo_reports_missing_english_variants(self) -> None:
        self.write("policy/entry/zh/core.md", "## 1. 核心\n\n中文。")
        manifest = pack.load_manifest(
            self.write("policy/manifest.toml", self.ZH_ONLY)
        )
        failures: list[str] = []
        manifest_complete._check_sources(manifest, ("zh", "en"), failures)
        self.assertTrue(
            any("入口主题 core" in item and "缺少 en 变体" in item for item in failures),
            failures,
        )
        manifest_complete._check_host_locales(manifest, ("zh", "en"), failures)
        self.assertTrue(any("缺少 en 标题" in item for item in failures), failures)
        self.assertTrue(any("缺少 en 职责说明" in item for item in failures), failures)

    def test_declared_language_only_is_complete(self) -> None:
        self.write("policy/entry/zh/core.md", "## 1. 核心\n\n中文。")
        manifest = pack.load_manifest(
            self.write("policy/manifest.toml", self.ZH_ONLY)
        )
        failures: list[str] = []
        manifest_complete._check_sources(manifest, ("zh",), failures)
        manifest_complete._check_host_locales(manifest, ("zh",), failures)
        self.assertEqual(failures, [])

    def test_platform_repo_detection(self) -> None:
        platform = self.write("policy/manifest.toml", self.ZH_ONLY)
        platform = platform.parent.parent
        consumer = self.root / "consumer"
        consumer.mkdir()
        config = Config()
        with self.active_platform(platform):
            self.assertTrue(
                manifest_complete._is_platform_repo(
                    CheckContext(repo=Repo(platform), config=config)
                )
            )
            self.assertFalse(
                manifest_complete._is_platform_repo(
                    CheckContext(repo=Repo(consumer), config=config)
                )
            )


class ResidueTest(BaseCase):
    """消费仓声明语言之外的变体不得残留（ADR-0028 决策 5）。"""

    MANIFEST = """\
[[entry]]
topic = "core"
sources = { zh = "policy/entry/zh/core.md", en = "policy/entry/en/core.md" }

[[host]]
path = "AGENTS.md"
topics = ["core"]

[[host]]
path = "CLAUDE.md"
topics = ["core"]
"""

    def test_english_block_in_zh_repo_is_reported(self) -> None:
        platform = self.root / "platform"
        self.write("policy/manifest.toml", self.MANIFEST, root=platform)
        self.write(
            "policy/entry/zh/core.md", "## 1. 核心规范\n\n中文核心。", root=platform
        )
        self.write(
            "policy/entry/en/core.md", "## 1. Core rules\n\nEnglish core.", root=platform
        )
        consumer = self.root / "consumer"
        self.write("canonwrit.toml", 'language = "zh"\n', root=consumer)

        with self.active_platform(platform):
            english = pack.render_block("core", Config(language="en"))
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.write(name, f"# Demo\n\n{english}\n", root=consumer)

        failures: list[str] = []
        with self.active_platform(platform):
            manifest_complete.run(
                CheckContext(repo=Repo(consumer), config=Config(language="zh")),
                failures,
            )
        self.assertTrue(
            any("语言残留" in item and "core" in item for item in failures), failures
        )

    def test_declared_language_block_is_not_residue(self) -> None:
        platform = self.root / "platform"
        self.write("policy/manifest.toml", self.MANIFEST, root=platform)
        self.write(
            "policy/entry/zh/core.md", "## 1. 核心规范\n\n中文核心。", root=platform
        )
        self.write(
            "policy/entry/en/core.md", "## 1. Core rules\n\nEnglish core.", root=platform
        )
        consumer = self.root / "consumer"
        self.write("canonwrit.toml", 'language = "zh"\n', root=consumer)

        with self.active_platform(platform):
            chinese = pack.render_block("core", Config(language="zh"))
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.write(name, f"# Demo\n\n{chinese}\n", root=consumer)

        failures: list[str] = []
        with self.active_platform(platform):
            manifest_complete.run(
                CheckContext(repo=Repo(consumer), config=Config(language="zh")),
                failures,
            )
        self.assertFalse(any("语言残留" in item for item in failures), failures)


class EnglishChecksTest(BaseCase):
    """检查器判据随语言切换（ADR-0028 决策 6）。"""

    def test_english_owner_heading_accepted(self) -> None:
        text = "# Demo Agent Guide\n\n## Repository-specific\n\n- Item.\n"
        self.write("AGENTS.md", text)
        self.write("CLAUDE.md", text)
        self.assertEqual(
            repo_check(
                Repo(self.root), "entry_budget", config=Config(language="en")
            ),
            [],
        )

    def test_chinese_owner_heading_rejected_in_english_repo(self) -> None:
        text = "# Demo Agent Guide\n\n## 本仓专属\n\n- 条目。\n"
        self.write("AGENTS.md", text)
        self.write("CLAUDE.md", text)
        failures = repo_check(
            Repo(self.root), "entry_budget", config=Config(language="en")
        )
        self.assertTrue(any("Repository-specific" in item for item in failures), failures)

    def test_english_authority_labels_accepted(self) -> None:
        self.write(
            "docs/guides/X.md",
            "# 指南\n\n| Scope | 本仓文档 |\n| Out of scope | 其他 |\n\n## 1. 入门\n\n内容。\n",
        )
        config = Config(
            language="en", authority_docs=("docs/guides/X.md",)
        )
        self.assertEqual(
            repo_check(Repo(self.root), "document_ownership", config=config), []
        )

    def test_missing_english_authority_label_reported(self) -> None:
        self.write(
            "docs/guides/X.md",
            "# Guide\n\n| Scope | 本仓文档 |\n\n## 1. Intro\n\n内容。\n",
        )
        config = Config(
            language="en", authority_docs=("docs/guides/X.md",)
        )
        failures = repo_check(
            Repo(self.root), "document_ownership", config=config
        )
        self.assertTrue(any("Out of scope" in item for item in failures), failures)

    def test_english_scaffold_owner_and_task_cards(self) -> None:
        entry = scaffold.entry_document("demo", (), language="en")
        self.assertTrue(entry.startswith("# demo Agent Guide"))
        self.assertIn("## Repository-specific", entry)
        command = scaffold.command_document(
            "Backend review", "Responsibilities", (), language="en"
        )
        self.assertIn("## Repository-specific checks", command)
        self.assertIn("### Modules and authoritative documents", command)

    def test_pre_commit_config_follows_language(self) -> None:
        english = scaffold.pre_commit_config("en")
        self.assertIn("Governance commit message (tier 1)", english)
        self.assertIn("Governance full verification (tier 3)", english)
        self.assertNotIn("治理", english)
        chinese = scaffold.pre_commit_config("zh")
        self.assertIn("治理提交信息（tier 1）", chinese)


def repo_check(
    repo: Repo,
    name: str,
    *,
    staged: list[str] | None = None,
    config: Config | None = None,
) -> list[str]:
    check = next(item for item in CHECK_REGISTRY if item.name == name)
    context = CheckContext(repo=repo, config=config or Config(), staged=staged)
    failures: list[str] = []
    check.run(context, failures)
    return failures


if __name__ == "__main__":
    unittest.main()