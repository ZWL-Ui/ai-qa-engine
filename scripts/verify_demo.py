#!/usr/bin/env python3
"""验收脚本：对 demo_out/ 下 healthy/buggy 两个场景产物做可验证验收。

用法：python3 scripts/verify_demo.py [输出目录]（默认 demo_out）
退出码：0 = 全部验收项通过；1 = 存在未通过项。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aitestlab.verification import run_checks  # noqa: E402

DEFAULT = Path(__file__).resolve().parents[1] / "demo_out"

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    sys.exit(run_checks(out))
