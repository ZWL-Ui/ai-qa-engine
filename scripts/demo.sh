#!/usr/bin/env bash
# 一键演示：健康场景 + 缺陷场景 + 验收检查
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
export PYTHONPATH="src${PYTHONPATH:+:$PYTHONPATH}"

echo "==> 场景 1：健康（无缺陷，预期 15/15 通过）"
"$PY" -m aitestlab demo --scenario healthy --out demo_out
echo
echo "==> 场景 2：缺陷（注入确认截止校验缺失，预期 14/15 + AI 根因命中）"
"$PY" -m aitestlab demo --scenario buggy --out demo_out
echo
echo "==> 验收检查"
"$PY" scripts/verify_demo.py
