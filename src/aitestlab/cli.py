"""命令行入口：aitestlab demo --scenario healthy|buggy。"""
from __future__ import annotations

import argparse
import sys

from .llm.factory import get_provider
from .pipeline import run_pipeline


def _print_summary(s):
    print("=" * 64)
    print("AI 驱动测试演示 · 场景：%s · LLM：%s" % (s["scenario"], s["provider"]))
    print("-" * 64)
    print("AI 生成用例    : %d 条" % s["generated"])
    print("人工评审后执行  : %d 条（驳回 %d 条）" % (s["final"], s["generated"] - s["final"]))
    print("执行结果       : %d 通过 / %d 失败，通过率 %.2f%%" % (s["passed"], s["failed"], s["pass_rate"] * 100))
    print("失败聚类       : %s" % ("、".join(s["fail_features"]) or "无"))
    print("AI 根因命中率   : %.2f%%" % (s["root_cause_hit_rate"] * 100))
    print("产物目录       : %s" % s["out_dir"])
    print("=" * 64)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aitestlab", description="AI 驱动测试演示管线（离线可跑）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("demo", help="一键运行完整管线：生成 → 评审 → 执行 → 分析 → 报告")
    p.add_argument("--scenario", choices=["healthy", "buggy"], default="healthy",
                   help="healthy=无缺陷全绿；buggy=注入演示缺陷并展示 AI 根因分析")
    p.add_argument("--out", default="demo_out", help="产物输出目录（默认 demo_out）")
    p.add_argument("--provider", choices=["auto", "mock", "openai-compat"], default="auto",
                   help="LLM 供应商（默认 auto：读 AITEST_PROVIDER，缺省 mock）")
    args = ap.parse_args(argv)
    if args.cmd == "demo":
        s = run_pipeline(scenario=args.scenario, out_dir=args.out, provider=get_provider(args.provider))
        _print_summary(s)
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
