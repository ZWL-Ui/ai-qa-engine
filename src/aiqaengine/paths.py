"""仓库路径常量：代码、夹具与示例资产均以仓库根目录为锚点定位。"""
from __future__ import annotations

from pathlib import Path

# src/aiqaengine/paths.py -> parents[0]=aiqaengine, [1]=src, [2]=仓库根
ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = ROOT / "fixtures"
ASSETS_DIR = ROOT / "assets"
PROMPTS_DIR = ASSETS_DIR / "prompts"
REVIEW_DIR = ASSETS_DIR / "review"
REQUIREMENTS_DIR = ASSETS_DIR / "requirements"
