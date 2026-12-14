"""定位源码检出或已安装 wheel 中的平台运行时资源。"""

from __future__ import annotations

import sysconfig
from collections.abc import Iterable
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path, PurePosixPath

_DISTRIBUTION_NAME = "governance-platform"
_PACKAGE_SOURCE_ROOT = Path(__file__).resolve().parents[1]
_MANIFEST_PARTS = ("policy", "manifest.toml")


def _has_manifest(root: Path) -> bool:
    return root.joinpath(*_MANIFEST_PARTS).is_file()


def _distribution_roots() -> Iterable[Path]:
    try:
        installed = distribution(_DISTRIBUTION_NAME)
    except PackageNotFoundError:
        return ()

    roots: list[Path] = []
    for entry in installed.files or ():
        normalized = PurePosixPath(str(entry).replace("\\", "/"))
        if normalized.parts[-4:] != ("share", "canonwrit", "policy", "manifest.toml"):
            continue
        manifest = Path(installed.locate_file(entry)).resolve()
        roots.append(manifest.parent.parent)
    return tuple(roots)


def _installed_roots() -> Iterable[Path]:
    data_root = Path(sysconfig.get_path("data")).resolve() / "share" / "canonwrit"
    yield data_root
    yield from _distribution_roots()


def resolve_platform_root(
    *,
    source_root: Path = _PACKAGE_SOURCE_ROOT,
    installed_roots: Iterable[Path] | None = None,
) -> Path:
    """优先使用源码检出，否则使用 wheel 通过 data-files 安装的资源目录。"""
    source_root = source_root.resolve()
    if _has_manifest(source_root):
        return source_root
    for candidate in _installed_roots() if installed_roots is None else installed_roots:
        candidate = candidate.resolve()
        if _has_manifest(candidate):
            return candidate
    return source_root


PLATFORM_ROOT = resolve_platform_root()

__all__ = ["PLATFORM_ROOT", "resolve_platform_root"]
