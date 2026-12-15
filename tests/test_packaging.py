from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path, PurePosixPath

PLATFORM_ROOT = Path(__file__).resolve().parents[1]


def required_runtime_assets() -> set[str]:
    with (PLATFORM_ROOT / "policy" / "manifest.toml").open("rb") as handle:
        manifest = tomllib.load(handle)

    required = {"policy/manifest.toml", "canonwrit.toml.example", "hooks/guard-git-write.py"}
    for item in (
        manifest.get("entry", ())
        + manifest.get("managed_doc", ())
        + manifest.get("section", ())
    ):
        sources = item.get("sources")
        if isinstance(sources, dict):
            required.update(str(path) for path in sources.values())
        else:
            required.add(str(item["source"]))

    for item in manifest.get("scaffold", ()):
        for language in ("zh", "en"):
            required.add(f"policy/scaffold/{language}/{item['path']}")
    required.update(
        path.relative_to(PLATFORM_ROOT).as_posix()
        for path in (PLATFORM_ROOT / "packs").glob("*.toml")
    )
    return required


class WheelRuntimeAssetsTest(unittest.TestCase):
    def test_wheel_contains_every_runtime_asset(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory)
            source_dir = temp_root / "source"
            wheel_dir = temp_root / "wheel"
            shutil.copytree(
                PLATFORM_ROOT,
                source_dir,
                ignore=shutil.ignore_patterns(
                    ".git",
                    ".pytest_cache",
                    "__pycache__",
                    "build",
                    "*.egg-info",
                ),
            )
            wheel_dir.mkdir()
            environment = os.environ.copy()
            environment["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "wheel",
                    "--disable-pip-version-check",
                    "--no-build-isolation",
                    "--no-deps",
                    "--wheel-dir",
                    str(wheel_dir),
                    str(source_dir),
                ],
                cwd=source_dir,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            wheels = list(wheel_dir.glob("*.whl"))
            self.assertEqual(len(wheels), 1)

            with zipfile.ZipFile(wheels[0]) as archive:
                names = {
                    PurePosixPath(name.replace("\\", "/")).as_posix()
                    for name in archive.namelist()
                }

        for runtime_path in required_runtime_assets():
            suffix = f"share/canonwrit/{runtime_path}"
            self.assertTrue(
                any(name.endswith(suffix) for name in names),
                f"wheel 缺少运行时资源：{runtime_path}",
            )

    def test_resolver_falls_back_to_installed_assets(self) -> None:
        from governance_lib.resources import resolve_platform_root

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            installed = root / "share" / "canonwrit"
            (installed / "policy").mkdir(parents=True)
            (installed / "policy" / "manifest.toml").write_text(
                "version = 1\n", encoding="utf-8"
            )
            source = root / "source-without-assets"
            source.mkdir()
            self.assertEqual(
                resolve_platform_root(source_root=source, installed_roots=(installed,)),
                installed,
            )


if __name__ == "__main__":
    unittest.main()
