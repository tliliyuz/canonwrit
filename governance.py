#!/usr/bin/env python3
"""兼容脚本入口；正式入口为可编辑安装后的 `governance` 命令。"""

from __future__ import annotations

import sys

from governance_lib.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))